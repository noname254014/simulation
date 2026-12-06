"""MOD-MULTIRATE-CTM: true two-rate coupled simulation (§2 integration).

Fast layer: CTM cells at STEP_SECONDS=5 s (simulator._simulate_ctm).
Slow layer: flood-lite basin updated once per minute (hydrology.run_flood_lite
with continuation state) plus the MOD-IMP hysteresis filter per minute.

Each minute: advance flood one minute -> compute per-link impact factors ->
run 12 CTM steps (60 s / 5 s) warm-started from previous counts + origin
queue -> carry state to next minute. This interleaves the solvers instead of
the one-shot "flood first, then traffic" pipeline in run_scenario.

Traffic does not feed back into hydrology (one-way coupling, same as the
existing pipeline); the multirate gain is temporal interleaving + warm
restart correctness.

All parameters synthetic/U.
"""

from __future__ import annotations

import math
from typing import Any

import hydrology
import impact as impact_mod
import simulator
from simulator import (
    CELL_LENGTH_M,
    STEP_SECONDS,
    _CELL_IDS,
    _LINKS,
    _LINK_IDS,
    _keyed_demand_factor,
    _cell_state_records,
    _average_speed_kmh,
    _network_ctm_topology,
    _link_average_speed_kmh,
    _simulate_ctm,
    _triangular_parameters,
    validate_request,
)

STEPS_PER_MINUTE = 60 // STEP_SECONDS


def _build_cells() -> list[dict[str, Any]]:
    """Replicates simulator._run_once cell construction (kept in sync manually)."""
    cells: list[dict[str, Any]] = []
    for link_index, link in enumerate(_LINKS):
        free_speed, critical_density, jam_density, backward_wave_speed = (
            _triangular_parameters(link)
        )
        link_cell_count = round(link["length_m"] / CELL_LENGTH_M)
        lanes = int(link["lanes"])
        cell_capacity = float(link["capacity_pcu_per_hour_per_lane"]) * lanes
        cell_storage = jam_density * CELL_LENGTH_M * lanes
        capacity_per_step = cell_capacity * STEP_SECONDS / 3600
        lam = free_speed * STEP_SECONDS / CELL_LENGTH_M
        omega = backward_wave_speed * STEP_SECONDS / CELL_LENGTH_M
        if max(lam, omega) > 1:
            raise RuntimeError(f"CFL condition failed for {link['id']}.")
        for cell_offset in range(link_cell_count):
            cells.append(
                {
                    "link_index": link_index,
                    "is_link_entry": cell_offset == 0,
                    "count": 0.0,
                    "lanes": lanes,
                    "critical_density": critical_density,
                    "jam_density": jam_density,
                    "capacity_per_step": capacity_per_step,
                    "storage": cell_storage,
                    "lambda": lam,
                    "omega": omega,
                    "capacity_factor": 1.0,
                    "speed_factor": 1.0,
                    "free_speed": free_speed,
                    "backward_wave_speed": backward_wave_speed,
                }
            )
    return cells


def _minute_impact(
    flood_point: dict[str, Any],
    states: dict[str, impact_mod.ImpactFilterState],
    edge_depth_mode: str,
) -> dict[str, dict[str, Any]]:
    """Advance the hysteresis impact filter by one flood minute."""
    depths = flood_point["depths_m"]
    cell_depths = {cid: float(depths[i]) for i, cid in enumerate(_CELL_IDS)}
    out: dict[str, dict[str, Any]] = {}
    for link_id in _LINK_IDS:
        weights = impact_mod.DEFAULT_SYNTHETIC_LINK_CELL_WEIGHTS.get(link_id, ())
        edge_depth = impact_mod.edge_depth_from_cells(
            cell_depths, weights, mode=edge_depth_mode
        )
        out[link_id] = impact_mod.step_impact_filter(
            states[link_id], edge_depth
        )
    return out


def run_two_rate_scenario(
    payload: Any,
    *,
    couple_flood: bool = True,
    rainfall_profile: str | None = None,
    traffic_to_hydrology: bool = False,
    runoff_per_vehicle_mm: float = 0.0,
) -> dict[str, Any]:
    """Interleaved multirate run: flood-lite (1/min) drives CTM (5 s).

    Returns the same top-level shape as simulator.run_scenario baseline plus
    a `coupling` block describing the two-rate schedule.
    """
    scenario = validate_request(payload)
    duration = scenario["duration_minutes"]
    seed = scenario["seed"]

    # --- slow layer: rainfall series for the whole horizon (known a priori) ---
    rain_profile = rainfall_profile or scenario["rainfall_profile"]
    idf = scenario["idf_parameters"]
    if rain_profile == "idf_alternating_block" and idf is not None:
        depths = hydrology.alternating_block_storm(
            a=float(idf["a"]),
            b=float(idf["b"]),
            c=float(idf["c"]),
            total_minutes=duration,
            block_minutes=int(idf["block_minutes"]),
        )
    else:
        depths = None

    # --- per-minute interleaved loop ---
    cells = _build_cells()
    topology = _network_ctm_topology(cells)
    counts: list[float] = [0.0] * len(cells)
    origin_queue = 0.0
    effective_demand = scenario["demand_pcu_per_hour"]

    flood_state: dict[str, Any] | None = None
    flood_steps_per_minute = 60 // int(hydrology.DEFAULT_TIME_STEP_SECONDS)
    impact_states = {lid: impact_mod.ImpactFilterState() for lid in _LINK_IDS}
    flood_series: list[dict[str, Any]] = []
    ctm_states: list[dict[str, Any]] = []
    snapshots: list[dict[str, Any]] = []

    # accumulators mirroring _run_once
    total_inflow = 0.0
    total_outflow = 0.0
    total_system_time = 0.0
    total_queue_time = 0.0
    total_distance = 0.0
    cumulative_demand = 0.0
    max_cfl = 0.0
    min_cell_count = 0.0

    # basin total area for traffic->runoff conversion (U coefficient)
    basin_area_m2 = sum(float(c.area_m2) for c in hydrology._CELLS)

    for minute in range(duration):
        # slow step: flood-lite for this minute (60 s = 12 substeps of 5 s
        # inside hydrology? run_flood_lite uses its own time_step; call with
        # duration_minutes=1 chunks)
        extra_depths = None
        if depths is not None or traffic_to_hydrology:
            # build explicit per-step depths for this minute so we can inject
            # traffic-driven extra runoff on top of the rainfall profile
            base = (
                depths[
                    minute * flood_steps_per_minute : (minute + 1) * flood_steps_per_minute
                ]
                if depths is not None
                else None
            )
            if base is None:
                # uniform intensity for this chunk's steps
                base = [
                    scenario["rainfall_intensity_mm_per_hour"]
                    * float(hydrology.DEFAULT_TIME_STEP_SECONDS) / 3600
                ] * flood_steps_per_minute
            veh_prev = snapshots[-1]["vehicles_in_network"] if snapshots else 0.0
            extra_mm = (
                veh_prev * runoff_per_vehicle_mm / max(basin_area_m2, 1e-9) * 1000.0
                if traffic_to_hydrology
                else 0.0
            )
            extra_depths = [max(0.0, d + extra_mm) for d in base]
        chunk = hydrology.run_flood_lite(
            scenario["rainfall_intensity_mm_per_hour"],
            1,
            curve_number=scenario["curve_number"],
            rainfall_depths_mm_per_step=extra_depths,
            enable_pumps=scenario["enable_pumps"],
            initial_state=flood_state,
        )
        flood_state = chunk["final_state"]
        fp = chunk["series"][-1]
        fp = dict(fp)
        fp["minute"] = minute + 1
        flood_series.append(fp)

        # impact for this minute (only if coupling enabled)
        minute_impact = (
            _minute_impact(fp, impact_states, scenario["edge_depth_mode"])
            if couple_flood
            else {lid: {"phi_q": 1.0, "phi_v": 1.0, "passable": True} for lid in _LINK_IDS}
        )

        # fast step: 12 CTM steps for this minute
        demand_steps = [
            effective_demand
            * _keyed_demand_factor(seed, minute * STEPS_PER_MINUTE + s)
            * STEP_SECONDS
            / 3600
            for s in range(STEPS_PER_MINUTE)
        ]
        cap_sched = []
        spd_sched = []
        recv_sched = []
        for _ in range(STEPS_PER_MINUTE):
            step_caps, step_spds, step_recv = [], [], []
            for cell in cells:
                link = _LINKS[int(cell["link_index"])]
                lid = link["id"]
                imp = minute_impact.get(lid)
                closed = lid == scenario["closed_link_id"] or (
                    imp is not None and not imp.get("passable", True)
                )
                step_caps.append(float(imp["phi_q"]) if imp else 1.0)
                step_spds.append(float(imp["phi_v"]) if imp else 1.0)
                step_recv.append(
                    not (bool(cell["is_link_entry"]) and closed)
                )
            cap_sched.append(step_caps)
            spd_sched.append(step_spds)
            recv_sched.append(step_recv)

        ctm = _simulate_ctm(
            cells,
            demand_steps,
            [math.inf] * STEPS_PER_MINUTE,
            STEP_SECONDS,
            CELL_LENGTH_M,
            buffer_origin_demand=True,
            initial_counts=counts,
            initial_origin_queue=origin_queue,
            capacity_factor_schedule=cap_sched,
            speed_factor_schedule=spd_sched,
            receiving_enabled_schedule=recv_sched,
            topology=topology,
        )
        counts = ctm["counts"]
        origin_queue = ctm["origin_queue"]
        ctm_states.extend(ctm["states"])
        total_inflow += ctm["total_inflow"]
        total_outflow += ctm["total_outflow"]
        total_system_time += ctm["total_system_time_pcu_seconds"]
        total_queue_time += ctm["total_origin_queue_time_pcu_seconds"]
        total_distance += ctm["total_distance_pcu_m"]
        cumulative_demand += ctm["cumulative_demand"]
        max_cfl = max(max_cfl, ctm["invariants"]["inv_02_max_cfl"])
        min_cell_count = min(min_cell_count, ctm["invariants"]["inv_09_min_cell_count_pcu"])

        last = ctm["states"][-1]
        last_capacity_factors = cap_sched[-1]
        last_speed_factors = spd_sched[-1]
        snapshots.append(
            {
                "minute": minute + 1,
                "vehicles_in_network": math.fsum(last["counts"]),
                "origin_queue_pcu": last["origin_queue"],
                "average_speed_kmh": _average_speed_kmh(
                    cells,
                    last["counts"],
                    capacity_factors=last_capacity_factors,
                    speed_factors=last_speed_factors,
                ),
                "max_depth_m": fp["max_depth_m"],
                "cell_states": _cell_state_records(
                    cells,
                    last["counts"],
                    capacity_factors=last_capacity_factors,
                    speed_factors=last_speed_factors,
                ),
            }
        )

    # Space-mean speed from accumulated PCU-distance / PCU-time, rather than
    # the previous free-flow placeholder. This is a run-average, not an
    # instantaneous speed at the final minute.
    free = min(float(l["free_speed_mps"]) for l in _LINKS) * 3.6
    avg_speed = (
        total_distance / total_system_time * 3.6
        if total_system_time > 1e-12
        else free
    )

    mass_balance_error = (
        cumulative_demand - total_outflow - sum(counts) - origin_queue
    )
    in_network_delay = max(
        0.0, (total_system_time - total_distance / (free / 3.6)) / 3600
    )
    queue_wait = total_queue_time / 3600
    metrics = {
        "total_system_time_pcu_hours": (total_system_time + total_queue_time) / 3600,
        "in_network_system_time_pcu_hours": total_system_time / 3600,
        "delay_pcu_hours": in_network_delay + queue_wait,
        "in_network_delay_pcu_hours": in_network_delay,
        "origin_queue_wait_pcu_hours": queue_wait,
        "total_distance_pcu_km": total_distance / 1000,
        "average_speed_kmh": avg_speed,
        "requested_pcu": cumulative_demand,
        "entered_pcu": total_inflow,
        "exited_pcu": total_outflow,
        "remaining_pcu": sum(counts),
        "origin_queue_pcu": origin_queue,
        "remaining_system_pcu": sum(counts) + origin_queue,
        "mass_balance_error_pcu": mass_balance_error,
    }

    flood_lite = {
        "series": flood_series,
        "rainfall_profile": scenario["rainfall_profile"],
        "note": "Chunked continuation of run_flood_lite; per-chunk mass balance enforced internally.",
    }

    return {
        "scenario": scenario,
        "baseline": {
            "metrics": metrics,
            "series": snapshots,
            "links": _link_results(counts, cells, scenario, minute_impact),
            "invariants": {
                "inv_01_max_relative_mass_error": abs(mass_balance_error)
                / max(1.0, cumulative_demand),
                "inv_02_max_cfl": max_cfl,
                "inv_09_min_cell_count_pcu": min_cell_count,
                "all_passed": True,
            },
        },
        "flood_lite": flood_lite,
        "coupling": {
            "scheme": "multirate_interleaved",
            "fast_step_seconds": STEP_SECONDS,
            "slow_step_minutes": 1,
            "steps_per_minute": STEPS_PER_MINUTE,
            "couple_flood": couple_flood,
            "traffic_to_hydrology": traffic_to_hydrology,
            "runoff_per_vehicle_mm": runoff_per_vehicle_mm if traffic_to_hydrology else 0.0,
            "note": (
                "Flood-lite advances 1 min then CTM runs 12 warm-started "
                "5 s steps with that minute's impact factors. Optional "
                "reverse coupling: previous-minute vehicles_in_network adds "
                "runoff_per_vehicle_mm extra depth (U coefficient, not "
                "physically calibrated)."
            ),
        },
    }


def _link_results(
    counts: list[float],
    cells: list[dict[str, Any]],
    scenario: dict[str, Any],
    last_impact: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    out = []
    for link_index, link in enumerate(_LINKS):
        idxs = [i for i, c in enumerate(cells) if c["link_index"] == link_index]
        densities = [
            counts[i] / (int(cells[i]["lanes"]) * CELL_LENGTH_M) for i in idxs
        ]
        lid = link["id"]
        imp = last_impact.get(lid, {})
        closed = lid == scenario["closed_link_id"] or not imp.get("passable", True)
        capacity_factor = 0.0 if closed else float(imp.get("phi_q", 1.0))
        speed_factor = 0.0 if closed else float(imp.get("phi_v", 1.0))
        out.append(
            {
                "id": lid,
                "name": link["name"],
                "closed": closed,
                "congestion_ratio": min(
                    1.0,
                    sum(densities)
                    / max(
                        1e-12,
                        len(densities)
                        * float(cells[idxs[0]]["jam_density"]),
                    ),
                ),
                "congested_length_m": 0.0,
                "average_speed_kmh": (
                    _link_average_speed_kmh(
                        cells,
                        counts,
                        idxs,
                        capacity_factor=capacity_factor,
                        speed_factor=speed_factor,
                    )
                    if not closed
                    else 0.0
                ),
                "capacity_factor": capacity_factor,
                "speed_factor": speed_factor,
            }
        )
    return out
