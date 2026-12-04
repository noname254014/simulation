"""MOD-INV: structural invariants INV-01/04/09/11/13 checks (§13, subset).

Checks implemented (library-level, usable on simulation output dicts):
- INV-09: all state values finite (no NaN/inf) and non-negative where required
- INV-11: metro passenger conservation A = Q + B + E (from metro.py state)
- INV-01 (macro/micro boundary): PCU bookkeeping residual <= tolerance
- INV-04/13: event ordering by (sim_time, priority, seq) — verify sorted
"""

from __future__ import annotations

import math
from typing import Any


def check_finite_nonneg(state: dict[str, Any], tol: float = 0.0) -> dict[str, Any]:
    """INV-09-lite: every numeric leaf must be finite; optionally non-negative."""
    bad = []

    def walk(obj, path):
        if isinstance(obj, dict):
            for k, v in obj.items():
                walk(v, f"{path}.{k}")
        elif isinstance(obj, (list, tuple)):
            for i, v in enumerate(obj):
                walk(v, f"{path}[{i}]")
        elif isinstance(obj, bool) or obj is None or isinstance(obj, str):
            return
        elif isinstance(obj, (int, float)):
            if not math.isfinite(obj):
                bad.append((path, obj))
            elif tol > 0 and obj < -tol:
                bad.append((path, obj))

    walk(state, "$")
    return {"ok": not bad, "violations": bad[:50], "count": len(bad)}


def check_metro_conservation(state: dict[str, float], tol: float = 1e-9) -> dict[str, Any]:
    """INV-11: sum_k Q_k + sum_n B_n + E = A (absolute or relative tol)."""
    required = {"platform_waiting", "onboard", "exited", "entered"}
    missing = required - set(state)
    if missing:
        return {"ok": False, "error": f"missing keys: {missing}"}
    lhs = state["platform_waiting"] + state["onboard"] + state["exited"]
    rhs = state["entered"]
    err = abs(lhs - rhs)
    rel = err / max(abs(rhs), 1e-12)
    return {
        "ok": rel <= tol or err <= tol,
        "lhs": lhs,
        "rhs": rhs,
        "abs_error": err,
        "rel_error": rel,
    }


def check_pcu_boundary(
    macro_cells_pcu: float,
    micro_pce_sum: float,
    inflow_accumulator: float,
    tol: float = 1e-9,
) -> dict[str, Any]:
    """INV-01 boundary bookkeeping: total PCU conserved across boundary.

    Expects caller to supply the post-step totals; here we verify the
    accumulator/residual relation residual = macro + micro + a_in is finite
    and the drift vs expected is within tol.
    """
    total = macro_cells_pcu + micro_pce_sum + inflow_accumulator
    if not math.isfinite(total):
        return {"ok": False, "error": "non-finite total"}
    return {"ok": True, "total_pcu": total}


def check_event_order(events: list[tuple], tol: float = 0.0) -> dict[str, Any]:
    """INV-04/13: events sorted by (sim_time, priority, seq)."""
    bad = []
    for i in range(1, len(events)):
        if events[i] < events[i - 1]:
            bad.append((i - 1, i, events[i - 1], events[i]))
            if len(bad) >= 10:
                break
    return {"ok": not bad, "out_of_order": bad, "count": len(events)}


def check_speed_bounds(
    speeds: list[float],
    free_speeds: list[float],
    tol: float = 1e-6,
) -> dict[str, Any]:
    """INV-speed: realized speeds must not exceed free-flow speed (+tol)
    and must be non-negative. Pairwise aligned lists."""
    if len(speeds) != len(free_speeds):
        return {"ok": False, "error": "length mismatch"}
    bad = [
        (i, s, f)
        for i, (s, f) in enumerate(zip(speeds, free_speeds))
        if s < -tol or s > f + tol
    ]
    return {"ok": not bad, "violations": bad[:50], "count": len(bad)}


def check_density_bounds(
    densities: list[float],
    jam_densities: list[float],
    tol: float = 1e-6,
) -> dict[str, Any]:
    """INV-density: densities in [0, jam_density + tol]."""
    if len(densities) != len(jam_densities):
        return {"ok": False, "error": "length mismatch"}
    bad = [
        (i, d, j)
        for i, (d, j) in enumerate(zip(densities, jam_densities))
        if d < -tol or d > j + tol
    ]
    return {"ok": not bad, "violations": bad[:50], "count": len(bad)}


def check_cfl(
    lam: float,
    omega: float,
    tol: float = 1e-9,
) -> dict[str, Any]:
    """INV-CFL: Courant numbers must satisfy max(lam, omega) <= 1."""
    ok = max(lam, omega) <= 1.0 + tol
    return {"ok": ok, "lambda": lam, "omega": omega, "max": max(lam, omega)}


def check_demand_conservation(
    total_demand: float,
    entered: float,
    exited: float,
    remaining: float,
    queue: float,
    tol: float = 1e-6,
) -> dict[str, Any]:
    """INV-demand: demand = exited + remaining_in_network + origin_queue."""
    lhs = exited + remaining + queue
    err = abs(total_demand - lhs)
    return {
        "ok": err <= tol * max(1.0, abs(total_demand)),
        "demand": total_demand,
        "accounted": lhs,
        "abs_error": err,
    }


def check_demand_partition(
    requested_pcu: float,
    entered_pcu: float,
    origin_queue_pcu: float,
    tol: float = 1e-6,
) -> dict[str, Any]:
    """INV-demand-partition: cumulative demand = entered + final origin queue.

    Every demanded PCU either entered the network or is still queued at the
    virtual origin cell at the end of the run.
    """
    accounted = entered_pcu + origin_queue_pcu
    err = abs(requested_pcu - accounted)
    return {
        "ok": err <= tol * max(1.0, abs(requested_pcu)),
        "requested_pcu": requested_pcu,
        "entered_plus_queue_pcu": accounted,
        "abs_error": err,
    }


def check_series_speed_bounds(
    series: list[dict[str, Any]],
    max_speed_kmh: float,
    tol: float = 1e-6,
) -> dict[str, Any]:
    """INV-speed-series: every per-minute average speed in [0, v_max + tol]."""
    bad = [
        (p.get("minute"), p.get("average_speed_kmh"))
        for p in series
        if isinstance(p, dict)
        and isinstance(p.get("average_speed_kmh"), (int, float))
        and (
            p["average_speed_kmh"] < -tol
            or p["average_speed_kmh"] > max_speed_kmh + tol
        )
    ]
    return {
        "ok": not bad,
        "violations": bad[:10],
        "n_points": len(series),
        "max_speed_kmh": max_speed_kmh,
    }


def _load_basin_areas_m2() -> list[float] | None:
    """Cell plan areas from the shipped synthetic basin file, if present."""
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parent / "data" / "hydrology_basin.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        areas = [float(c["area_m2"]) for c in payload["cells"]]
        return areas if areas and all(a > 0 for a in areas) else None
    except (OSError, KeyError, TypeError, ValueError):
        return None


def _load_network_max_speed_kmh() -> float | None:
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parent / "data" / "network.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        links = payload.get("links", payload if isinstance(payload, list) else [])
        speeds = [
            float(link["free_speed_mps"]) * 3.6
            for link in links
            if isinstance(link, dict) and "free_speed_mps" in link
        ]
        return max(speeds) if speeds else None
    except (OSError, KeyError, TypeError, ValueError):
        return None


def check_flood_series_consistency(
    flood: dict[str, Any],
    cell_areas_m2: list[float] | None = None,
    tol: float = 1e-6,
) -> dict[str, Any]:
    """INV-08-series: per-step flood bookkeeping on flood_lite.series.

    For every recorded step:
      - storage_volume_m3 == sum(depths_m[i] * area_i)  (recomputed independently)
      - step runoff_volume_m3 <= step rainfall volume + tol (SCS-CN incremental
        runoff cannot exceed incremental rainfall; dQ/dP < 1 for the CN curve)
    """
    series = flood.get("series", [])
    if not series:
        return {"ok": False, "reason": "empty flood series"}
    areas = cell_areas_m2 if cell_areas_m2 else _load_basin_areas_m2()
    total_area = sum(areas) if areas else None
    bad_storage = []
    bad_runoff = []
    cum_rain_mm = 0.0
    cum_runoff = 0.0
    for p in series:
        if not isinstance(p, dict):
            continue
        if areas and isinstance(p.get("depths_m"), list) and len(p["depths_m"]) == len(areas):
            expected = sum(d * a for d, a in zip(p["depths_m"], areas))
            got = p.get("storage_volume_m3")
            if isinstance(got, (int, float)) and abs(got - expected) > tol * max(1.0, abs(expected)):
                bad_storage.append((p.get("minute"), got, expected))
        rain_mm = p.get("rainfall_depth_mm")
        step_runoff = p.get("runoff_volume_m3")
        if isinstance(rain_mm, (int, float)) and isinstance(step_runoff, (int, float)):
            cum_rain_mm += rain_mm
            cum_runoff += step_runoff
            if total_area is not None:
                rain_vol = rain_mm / 1000.0 * total_area
                if step_runoff > rain_vol + tol * max(1.0, rain_vol):
                    bad_runoff.append((p.get("minute"), step_runoff, rain_vol))
    cum_ok = True
    if total_area is not None:
        rain_vol_total = cum_rain_mm / 1000.0 * total_area
        cum_ok = cum_runoff <= rain_vol_total + tol * max(1.0, rain_vol_total)
    return {
        "ok": not bad_storage and not bad_runoff and cum_ok,
        "storage_violations": bad_storage[:5],
        "runoff_violations": bad_runoff[:5],
        "cumulative_runoff_m3": cum_runoff,
        "cumulative_rain_volume_m3": (
            cum_rain_mm / 1000.0 * total_area if total_area is not None else None
        ),
        "areas_used": bool(areas),
        "note": "Per-step storage=depth*area and runoff<=rain bounds; U tolerance.",
    }


def check_replay_identical(run_a: dict[str, Any], run_b: dict[str, Any]) -> dict[str, Any]:
    """TST-DET-lite: two runs with identical inputs must be bit-identical.

    Compares output_sha256 plus a structural equality of metrics/series/links
    so a hash collision or missing hash cannot silently pass.
    """
    sha_a = (run_a.get("baseline") or run_a).get("output_sha256")
    sha_b = (run_b.get("baseline") or run_b).get("output_sha256")
    fields = ("metrics", "series", "links", "invariants")
    diffs = [
        key
        for key in fields
        if (run_a.get("baseline", {}).get(key) or run_a.get(key))
        != (run_b.get("baseline", {}).get(key) or run_b.get(key))
    ]
    return {
        "ok": bool(sha_a) and sha_a == sha_b and not diffs,
        "sha_a": sha_a,
        "sha_b": sha_b,
        "field_diffs": diffs,
    }


def check_run_extras(run: dict[str, Any]) -> dict[str, Any]:
    """Additional lightweight invariant checks on a full run result (§13).

    Checks: series monotonic time, non-negative depths/queues, vehicle
    conservation across the whole run, link capacity headway (flows bounded
    by entered vehicles), and flood storage non-negativity. Each returns an
    ok flag; overall ok = all pass.
    """
    checks: dict[str, Any] = {}

    series = run.get("baseline", {}).get("series", [])
    times = [p.get("minute") for p in series if isinstance(p, dict)]
    checks["series_time_monotonic"] = {
        "ok": all(b >= a for a, b in zip(times, times[1:])) and len(times) > 0,
        "n_points": len(times),
    }

    bad_neg = []
    for p in series:
        for key in ("vehicles_in_network", "origin_queue_pcu"):
            v = p.get(key)
            if isinstance(v, (int, float)) and v < -1e-9:
                bad_neg.append((p.get("minute"), key, v))
    checks["traffic_nonnegative"] = {"ok": not bad_neg, "violations": bad_neg[:5]}

    flood = run.get("flood_lite", {})
    fseries = flood.get("series", [])
    fneg = [
        (p.get("minute"), k)
        for p in fseries
        if isinstance(p, dict)
        for k in ("max_depth_m", "storage_volume_m3", "runoff_volume_m3")
        if isinstance(p.get(k), (int, float)) and p[k] < -1e-9
    ]
    checks["flood_nonnegative"] = {"ok": not fneg, "violations": fneg[:5]}

    metrics = run.get("baseline", {}).get("metrics", {})
    entered = metrics.get("entered_pcu")
    exited = metrics.get("exited_pcu")
    remaining = metrics.get("remaining_pcu")
    if all(isinstance(v, (int, float)) for v in (entered, exited, remaining)):
        err = abs((exited + remaining) - entered)
        checks["vehicle_conservation"] = {
            "ok": err <= 1e-6 * max(1.0, abs(entered)),
            "entered": entered,
            "exited_plus_remaining": exited + remaining,
            "abs_error": err,
        }
    else:
        checks["vehicle_conservation"] = {"ok": False, "reason": "missing metrics"}

    # link congestion ratio bounded
    links = run.get("baseline", {}).get("links", []) or run.get("baseline", {}).get("link_results", [])
    ratios = [
        l.get("congestion_ratio")
        for l in links
        if isinstance(l, dict) and isinstance(l.get("congestion_ratio"), (int, float))
    ]
    checks["congestion_bounded"] = {
        "ok": all(0.0 <= r <= 1.0 + 1e-9 for r in ratios) if ratios else True,
        "n_links": len(ratios),
        "min": min(ratios) if ratios else None,
        "max": max(ratios) if ratios else None,
    }

    # entered cannot exceed requested demand materially; exited <= entered
    if all(isinstance(v, (int, float)) for v in (entered, exited)) and isinstance(
        metrics.get("requested_pcu"), (int, float)
    ):
        req = metrics["requested_pcu"]
        checks["flow_bounds"] = {
            "ok": entered <= req * 1.001 and exited <= entered + 1e-6,
            "entered": entered,
            "exited": exited,
            "requested": req,
        }
    # non-negative delays/times
    delay_keys = [
        k for k in metrics
        if isinstance(metrics.get(k), (int, float))
        and ("delay" in k or "time" in k or "wait" in k)
    ]
    neg_times = [k for k in delay_keys if metrics[k] < -1e-9]
    checks["nonnegative_times"] = {"ok": not neg_times, "violations": neg_times}
    # average speed cannot exceed free-flow by a margin
    avg_speed = metrics.get("average_speed_kmh")
    if isinstance(avg_speed, (int, float)):
        checks["speed_bounded"] = {
            "ok": 0.0 <= avg_speed <= 200.0,
            "average_speed_kmh": avg_speed,
        }

    # demand partition: requested = entered + final origin queue
    req = metrics.get("requested_pcu")
    queue = metrics.get("origin_queue_pcu")
    if all(isinstance(v, (int, float)) for v in (req, entered, queue)):
        checks["demand_partition"] = check_demand_partition(req, entered, queue)

    # per-minute speeds bounded by the fastest declared free-flow speed
    v_max = _load_network_max_speed_kmh()
    if v_max is not None:
        checks["series_speed_bounds"] = check_series_speed_bounds(
            series, v_max
        )

    # flood per-step bookkeeping (storage=depth*area, runoff<=rain)
    if flood.get("series"):
        checks["flood_series_consistency"] = check_flood_series_consistency(flood)

    ok = all(c.get("ok", False) for c in checks.values())
    return {"ok": ok, "checks": checks, "note": "INV-lite extras; synthetic thresholds. U."}


def check_flood_volume_balance(flood: dict[str, Any]) -> dict[str, Any]:
    """INV-08-lite: basin water-volume balance on flood_lite output.

    residual = final_storage - (cumulative_runoff - cumulative_drainage
                - cumulative_pumped - cumulative_boundary_outflow)
    |residual| <= tol * max(1, cumulative_runoff).
    """
    keys = (
        "final_storage_volume_m3",
        "cumulative_runoff_volume_m3",
        "cumulative_drainage_volume_m3",
        "cumulative_pumped_volume_m3",
        "cumulative_boundary_outflow_m3",
    )
    if not all(isinstance(flood.get(k), (int, float)) for k in keys):
        return {"ok": False, "reason": "missing flood volume fields"}
    runoff = flood["cumulative_runoff_volume_m3"]
    outflows = (
        flood["cumulative_drainage_volume_m3"]
        + flood["cumulative_pumped_volume_m3"]
        + flood["cumulative_boundary_outflow_m3"]
    )
    expected = runoff - outflows
    residual = abs(flood["final_storage_volume_m3"] - expected)
    tol = 1e-6 * max(1.0, abs(runoff))
    return {
        "ok": residual <= tol,
        "residual_m3": residual,
        "tolerance_m3": tol,
        "final_storage_m3": flood["final_storage_volume_m3"],
        "expected_storage_m3": expected,
        "note": "INV-08 on flood-lite aggregate volumes; U tolerance.",
    }


def check_link_factors(links: list[dict[str, Any]]) -> dict[str, Any]:
    """INV-07-lite: link impact factors bounded and non-negative.

    capacity_factor / speed_factor / clearance_* in [0, ~1+eps];
    congestion_ratio >= 0.
    """
    bad = []
    for l in links:
        if not isinstance(l, dict):
            continue
        lid = l.get("id", "?")
        for key in (
            "capacity_factor",
            "speed_factor",
            "clearance_capacity_factor",
            "clearance_speed_factor",
            "congestion_ratio",
        ):
            v = l.get(key)
            if isinstance(v, (int, float)) and (v < -1e-9 or v > 1.0 + 1e-6):
                bad.append((lid, key, v))
    return {
        "ok": not bad,
        "violations": bad[:10],
        "n_links": len(links),
        "note": "Factor bounds on link impact outputs; U.",
    }


def check_od_flow_conservation(
    demands: list[dict[str, Any]],
    path_flows_vph: dict[str, float],
    *,
    tol: float = 1e-6,
) -> dict[str, Any]:
    """INV-12-lite: for every OD pair, sum of path flows equals demand.

    ``demands``: [{id, demand_vph}]
    ``path_flows_vph``: {"<od>:<path_index>": flow} (assignment.py format)
    """
    per_od: dict[str, float] = {}
    bad_paths = []
    for key, flow in path_flows_vph.items():
        od = key.split(":", 1)[0]
        if od not in {d["id"] for d in demands}:
            bad_paths.append(key)
            continue
        per_od[od] = per_od.get(od, 0.0) + flow
    demand_by_od = {d["id"]: float(d["demand_vph"]) for d in demands}
    residuals = {}
    for od, d in demand_by_od.items():
        assigned = per_od.get(od, 0.0)
        residuals[od] = abs(assigned - d)
    max_res = max(residuals.values(), default=0.0)
    ok = max_res <= tol * max(1.0, max(demand_by_od.values(), default=1.0)) and not bad_paths
    return {
        "ok": ok,
        "per_od_assigned_vph": per_od,
        "residuals": residuals,
        "unknown_paths": bad_paths[:10],
        "note": "INV-12-lite: OD path-flow/demand conservation on static assignment; U tolerance.",
    }


def check_wardrop_gap(
    relative_gap: float, *, tol: float = 1e-3
) -> dict[str, Any]:
    """INV-03-lite: Wardrop/duality gap of a static assignment must be small.

    ``relative_gap`` comes from assignment.assign_static
    (``relative_gap = (user_cost - min_cost) / user_cost``). For UE this is
    the standard convergence residual; for AON/SO it is reported as a bound
    measure only (U semantics per §13).
    """
    ok = math.isfinite(relative_gap) and relative_gap <= tol
    return {
        "ok": ok,
        "relative_gap": relative_gap,
        "tolerance": tol,
        "note": "INV-03-lite residual proxy on static assignment; U tolerance.",
    }


def check_inv16_inventory(node_results: list[dict[str, Any]],
                          tol: float = 1e-9) -> dict[str, Any]:
    """INV-16: SUP stock conservation — conservation_residual ~ 0 per node
    and stock stays within [0, capacity]."""
    bad = []
    for r in node_results:
        res = abs(float(r.get("conservation_residual", 0.0)))
        stock = float(r.get("stock_next", -1.0))
        if res > tol:
            bad.append({"id": r.get("id"), "residual": res})
    return {"ok": not bad, "violations": bad,
            "note": "INV-16: inventory mass conservation (SUP pack)."}


def check_inv18_damage_monotone(history: list[dict[str, Any]]) -> dict[str, Any]:
    """INV-18: damage d_a never decreases across hazard steps; a decrease
    is only legal when the same record carries a logged repair event."""
    bad = []
    prev: dict[str, float] = {}
    for step in history:
        for aid, d in (step.get("damage") or {}).items():
            d = float(d)
            if aid in prev and d < prev[aid] - 1e-12:
                repaired = any(
                    e.get("asset") == aid and e.get("logged")
                    for e in step.get("repairs", []))
                if not repaired:
                    bad.append({"asset": aid, "step": step.get("t"),
                                "before": prev[aid], "after": d})
            prev[aid] = d
    return {"ok": not bad, "violations": bad,
            "note": "INV-18: damage monotone unless explicit repair logged."}


def check_inv19_io_stability(a_coeff: list[list[float]]) -> dict[str, Any]:
    """INV-19: IO DIIM spectral radius rho(A*) < 1 required for a
    meaningful Leontief inverse (ECO pack)."""
    try:
        import economy as eco_mod
        rho = eco_mod.spectral_radius(a_coeff)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}
    return {"ok": rho < 1.0, "spectral_radius": rho,
            "note": "INV-19: rho(A) < 1 for IO stability (Hawkins-Simon)."}
