"""Analysis endpoint: run a scenario plus selected math/physics modules.

Request payload:
    {
      "scenario": { ...same fields as the scenario contract... },
      "modules": ["invariants", "demand", "assignment", "signals",
                  "flood2d", "resilience", "monte_carlo", "metrics"],
      "params": { ...optional per-module overrides... }
    }

Every module output carries synthetic/unverified labels; nothing here is
calibrated to Hanoi observations.
"""

from __future__ import annotations

import copy
import json
import math
from typing import Any

import airquality
import assignment
import assimilation
import cascade
import chemistry
import demand as demand_mod
import equilibrium
import flood2d
import games
import hydrology as hydro_mod
import identifiability
import impact as impact_mod  # noqa: F401 (used indirectly via multirate_coupling)
import invariants
import metro as metro_mod
import metrics as metrics_mod
import microscopic
import mms
import multirate
import multirate_coupling
import montecarlo
import nsga2
import optimize
import powergrid
import resilience
import rgcn
import sectorpack
import shallowwater
import shield
import si
import signals
from simulator import NETWORK, _LINKS, run_scenario, validate_request


VALID_MODULES = (
    "invariants",
    "demand",
    "assignment",
    "signals",
    "flood2d",
    "resilience",
    "monte_carlo",
    "metrics",
    "nsga2",
    "mms",
    "stackelberg",
    "sir",
    "coupled_demand",
    "metro",
    "microscopic",
    "micro_macro",
    "multirate",
    "equilibrium",
    "chemistry",
    "assimilation",
    "shallowwater",
    "power_dispatch",
    "liion_battery",
    "max_pressure",
    "viability2d",
    "shield",
    "multirate_coupled",
    "shallowwater2d",
    "identifiability",
    "flood_assimilation",
    "safecontrol",
    "airquality",
    "pump_lp",
    "si",
    "rgcn",
    "sectorpack",
    "invariant_extras",
    "probe_check",
    "waternet",
    "hazard",
    "vulnerability",
    "economy",
    "supply",
    "emergency",
    "telecom",
    "health",
    "stresspack",
    "bandit",
    "conformal",
    "mpc",
    "waterquality",
    "monitoring",
)

MAX_MODULES = len(VALID_MODULES)
MAX_PARAMS_BYTES = 16 * 1024
MAX_MC_RUNS = 8
MC_RUNS_DEFAULT = 4
MAX_NSGA2_EVALS = 400  # pop_size * generations cap for surrogate problems


def _assignment_links() -> dict[str, dict[str, float]]:
    links: dict[str, dict[str, float]] = {}
    corridor_tt = 0.0
    min_capacity = float("inf")
    for link in _LINKS:
        t0 = float(link["length_m"]) / float(link["free_speed_mps"])
        cap = float(link["capacity_pcu_per_hour_per_lane"]) * int(link["lanes"])
        corridor_tt += t0
        min_capacity = min(min_capacity, cap)
        links[link["id"]] = {
            "free_flow_s": t0,
            "capacity_vph": cap,
            "alpha": 0.15,
            "beta": 4.0,
        }
    # Synthetic bypass used ONLY for assignment analysis (U, not in CTM sim).
    links["analysis-bypass"] = {
        "free_flow_s": corridor_tt * 1.4,
        "capacity_vph": min_capacity,
        "alpha": 0.15,
        "beta": 4.0,
    }
    return links


def _analysis_assignment(scenario: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    links = _assignment_links()
    corridor_path = [link["id"] for link in _LINKS]
    closed = scenario.get("closed_link_id")
    paths = []
    if closed is None or closed not in corridor_path:
        paths.append({"od": "od-main", "path_index": 0, "links": corridor_path})
    else:
        # corridor broken by closure: remaining segments become separate OD paths
        seg: list[str] = []
        for lid in corridor_path:
            if lid == closed:
                if seg:
                    paths.append({"od": "od-main", "path_index": len(paths), "links": seg})
                    seg = []
            else:
                seg.append(lid)
        if seg:
            paths.append({"od": "od-main", "path_index": len(paths), "links": seg})
    paths.append({"od": "od-main", "path_index": len(paths), "links": ["analysis-bypass"]})
    demands = [{"id": "od-main", "demand_vph": float(scenario["demand_pcu_per_hour"])}]

    iterations = int(params.get("assignment_iterations", 100))
    results = {}
    for method in ("aon", "ue", "so"):
        results[method] = assignment.assign_static(
            demands, paths, links, method=method, iterations=iterations
        )
    ue_cost = results["ue"]["total_user_cost_s_vph"]
    so_cost = results["so"]["total_user_cost_s_vph"]
    poa = games.price_of_anarchy(ue_cost, so_cost) if so_cost > 0 else None
    inv = {}
    for method in ("aon", "ue", "so"):
        r = results[method]
        inv[method] = {
            "od_conservation": invariants.check_od_flow_conservation(
                demands, r["path_flows_vph"]
            ),
            "wardrop_gap": invariants.check_wardrop_gap(
                float(r.get("relative_gap", float("nan")))
            ),
        }
    # §4.2 near-dynamic epochs: BPR cost feedback on share-implied flows
    dyn_state: dict[str, Any] = {}
    dyn_epochs = int(params.get("asg_epochs", 5))
    dyn_trace = []
    closed_id = scenario.get("closed_link_id")
    for _ in range(dyn_epochs):
        flows_now: dict[str, float] = {}
        for od in demands:
            for p in paths:
                if p["od"] != od["id"]:
                    continue
                s = dyn_state.get("shares", {}).get(od["id"], {}).get(
                    p["path_index"], 0.0)
                for lid in p["links"]:
                    flows_now[lid] = flows_now.get(lid, 0.0) + \
                        float(od["demand_vph"]) * s
        cost_map = {}
        for lid, link in links.items():
            if lid == closed_id:
                cost_map[lid] = float("inf")
            else:
                cost_map[lid] = assignment.bpr_time(
                    link["free_flow_s"], link["capacity_vph"],
                    flows_now.get(lid, 0.0),
                    alpha=link.get("alpha", 0.15), beta=link.get("beta", 4.0))
        out = assignment.dynamic_asg_epoch(demands, paths, cost_map, dyn_state)
        dyn_state = out["state"]
        dyn_trace.append({"excess_cost_gap": out["excess_cost_gap"],
                          "shares": out["shares"]})
    return {
        "demands_vph": demands,
        "paths": [{"od": p["od"], "path_index": p["path_index"], "links": p["links"]} for p in paths],
        "results": results,
        "invariants": inv,
        "price_of_anarchy": poa,
        "poa_bound_degree4": games.poa_bound(4),
        "dynamic_asg": {
            "epochs": dyn_epochs,
            "trace": dyn_trace,
            "final_gap": dyn_trace[-1]["excess_cost_gap"] if dyn_trace else None,
            "note": ("§4.2 epoch ASG: BPR cost feedback + replicate share "
                     "update; path set fixed (no tree re-enumeration). U."),
        },
        "note": (
            "Static assignment on corridor + synthetic bypass (U). "
            "PoA bound applies to static splittable games only, not the CTM run."
        ),
    }


def _analysis_demand(params: dict[str, Any]) -> dict[str, Any]:
    dp = params.get("demand", {}) if isinstance(params.get("demand"), dict) else {}
    origins = dp.get("origins", [400.0, 600.0, 500.0])
    destinations = dp.get("destinations", [500.0, 500.0, 500.0])
    costs = dp.get(
        "costs",
        [[5.0, 15.0, 25.0], [15.0, 5.0, 20.0], [25.0, 20.0, 5.0]],
    )
    result = demand_mod.furness(
        origins,
        destinations,
        costs,
        kind=dp.get("deterrence", "exp"),
        beta=float(dp.get("beta", 0.1)),
        gamma=float(dp.get("gamma", 1.0)),
        n=float(dp.get("n", 1.0)),
        tol=1e-9,
        max_iter=100,
    )
    result["note"] = (
        "Doubly-constrained gravity model (Furness IPF); zones/costs are "
        "synthetic placeholders pending real OD data (U)."
    )
    return result


def _analysis_signals(scenario: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    sp = params.get("signals", {}) if isinstance(params.get("signals"), dict) else {}
    distances = sp.get("distances_m", [float(link["length_m"]) for link in _LINKS])
    speed = float(sp.get("speed_mps", min(float(l["free_speed_mps"]) for l in _LINKS)))
    cycle = float(sp.get("cycle_s", 90.0))
    weights = sp.get("weights")
    result = signals.green_wave_offsets(distances, speed, cycle, weights)
    result["note"] = (
        "Closed-form green-wave offsets for the corridor links (U). "
        "Full MAXBAND MILP and actuated/max-pressure control are not implemented."
    )
    return result


def _analysis_flood2d(scenario: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    fp = params.get("flood2d", {}) if isinstance(params.get("flood2d"), dict) else {}
    rows = int(fp.get("rows", 6))
    cols = int(fp.get("cols", 6))
    cell_m = float(fp.get("cell_size_m", 150.0))
    diffusion = float(fp.get("diffusion_m2_per_s", 0.5))
    dt = float(fp.get("time_step_s", 300.0))
    duration_s = float(scenario["duration_minutes"]) * 60.0
    rain_mm_h = float(scenario["rainfall_intensity_mm_per_hour"])
    rain_m_s = rain_mm_h / 3.6e6
    if rain_m_s > 0 and dt > cell_m * cell_m / (4.0 * max(diffusion, 1e-9)):
        # keep stability even if user picks large dt
        dt = cell_m * cell_m / (4.0 * diffusion) * 0.9
    initial = [[0.0] * cols for _ in range(rows)]
    result = flood2d.simulate_diffusion(
        initial,
        cell_size_m=cell_m,
        diffusion_m2_per_s=diffusion,
        time_step_s=dt,
        duration_s=duration_s,
        rainfall_m_per_s=rain_m_s,
        infiltration_m_per_s=float(fp.get("infiltration_m_per_s", 0.0)),
        drainage_m_per_s=float(fp.get("drainage_m_per_s", 0.0)),
        record_every=max(1, int(duration_s / dt) // 24 or 1),
    )
    snaps = result.get("snapshots", [])
    max_depth = max((float(s.get("max_depth_m", 0.0)) for s in snaps), default=0.0)
    final_grid = snaps[-1].get("grid", []) if snaps else []
    flooded_cells = sum(1 for row in final_grid for v in row if v > 0.01)
    last = snaps[-1] if snaps else None
    return {
        "grid_rows": rows,
        "grid_cols": cols,
        "cell_size_m": cell_m,
        "rainfall_m_per_s": rain_m_s,
        "duration_s": duration_s,
        "steps": result.get("steps"),
        "max_depth_m": max_depth,
        "flooded_cells_gt_1cm_final": flooded_cells,
        "final_volume_m3": result.get("final_volume_m3"),
        "final_snapshot": last,
        "note": (
            "Linear 2-D diffusion (reduced model); no momentum, no terrain. "
            "Grid/rainfall synthetic (U)."
        ),
    }


def _analysis_resilience(run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    series = run.get("baseline", {}).get("series", [])
    free_kmh = min(float(l["free_speed_mps"]) for l in _LINKS) * 3.6
    functionality = []
    for point in series:
        speed = float(point.get("average_speed_kmh", 0.0))
        functionality.append(min(1.0, speed / free_kmh) if free_kmh > 0 else 0.0)
    if functionality:
        tri = resilience.resilience_triangle(functionality, q0=1.0, dt=60.0)
    else:
        tri = {"resilience_r": None, "note": "no series"}
    metrics = run.get("baseline", {}).get("metrics", {})
    requested = float(metrics.get("requested_pcu", 0.0)) or 1.0
    delay_ratio = min(1.0, float(metrics.get("delay_pcu_hours", 0.0)) / max(requested, 1.0))
    congested = float(metrics.get("congested_length_m", 0.0))
    network_len = sum(float(l["length_m"]) for l in _LINKS)
    robustness = tri.get("min_functionality_ratio", 0.0)
    redundancy = max(0.0, 1.0 - congested / max(network_len, 1.0))
    resourcefulness = max(0.0, 1.0 - delay_ratio)
    rapidity = tri.get("mean_functionality_ratio", 0.0)
    dims = resilience.bruneau_dimensions(robustness, redundancy, resourcefulness, rapidity)
    return {
        "functionality_curve": functionality,
        "resilience_triangle": tri,
        "bruneau_dimensions": dims,
        "note": (
            "Bruneau scoring mapped from run metrics (simplified, U): "
            "robustness=min speed ratio, redundancy=1-congested fraction, "
            "resourcefulness=1-delay/requested, rapidity=mean speed ratio."
        ),
    }


def _analysis_monte_carlo(
    scenario: dict[str, Any], params: dict[str, Any]
) -> dict[str, Any]:
    mp = params.get("monte_carlo", {}) if isinstance(params.get("monte_carlo"), dict) else {}
    n = int(mp.get("n_runs", MC_RUNS_DEFAULT))
    n = max(1, min(MAX_MC_RUNS, n))
    delay_samples = []
    speed_samples = []
    balance_samples = []
    for i in range(n):
        s = copy.deepcopy(scenario)
        s["seed"] = (int(scenario["seed"]) + i) % (2**31)
        run = run_scenario(s)
        m = run["baseline"]["metrics"]
        delay_samples.append(float(m["delay_pcu_hours"]))
        speed_samples.append(float(m["average_speed_kmh"]))
        balance_samples.append(float(m["mass_balance_error_pcu"]))
    return {
        "n_runs": n,
        "seed_base": int(scenario["seed"]),
        "delay_pcu_hours": montecarlo.monte_carlo_summary(delay_samples),
        "average_speed_kmh": montecarlo.monte_carlo_summary(speed_samples),
        "mass_balance_error_pcu": montecarlo.monte_carlo_summary(balance_samples),
        "note": "Seed-perturbed ensemble over the full scenario pipeline (U).",
    }


def _analysis_invariants(run: dict[str, Any]) -> dict[str, Any]:
    baseline = run.get("baseline", {})
    metrics = baseline.get("metrics", {})
    finite = invariants.check_finite_nonneg(metrics)
    mass_err = float(metrics.get("mass_balance_error_pcu", float("nan")))
    mass_ok = abs(mass_err) <= 1e-6 if mass_err == mass_err else False
    series = baseline.get("series", [])
    events = [(float(p.get("minute", 0.0)), 0, i) for i, p in enumerate(series)]
    order = invariants.check_event_order(events)
    ctm_invariants = baseline.get("invariants", {})
    return {
        "finite_nonneg_metrics": finite,
        "mass_balance_ok": mass_ok,
        "mass_balance_error_pcu": mass_err,
        "series_order_ok": order["ok"],
        "ctm_invariants": ctm_invariants,
        "run_extras": invariants.check_run_extras(run),
        "metro_conservation": "not_applicable_no_metro_in_scenario",
        "note": "Subset of INV checks (INV-09/INV-01-lite/INV-04-lite); full INV-01..20 suite not wired.",
    }


def _analysis_metrics(params: dict[str, Any]) -> dict[str, Any]:
    mp = params.get("metrics", {}) if isinstance(params.get("metrics"), dict) else {}
    out: dict[str, Any] = {}
    if "observed" in mp and "simulated" in mp:
        obs = [float(v) for v in mp["observed"]]
        sim = [float(v) for v in mp["simulated"]]
        out["series"] = {
            "rmse": metrics_mod.rmse(obs, sim),
            "mae": metrics_mod.mae(obs, sim),
            "mean_bias": metrics_mod.mean_bias(obs, sim),
            "mape": metrics_mod.mape(obs, sim),
            "nash_sutcliffe": metrics_mod.nash_sutcliffe(obs, sim),
        }
    if "observed_link_flows" in mp and "simulated_link_flows" in mp:
        out["link_flows_geh"] = metrics_mod.geh_report(
            mp["observed_link_flows"], mp["simulated_link_flows"]
        )
    if not out:
        out["skipped"] = (
            "Provide params.metrics.observed/simulated series or "
            "observed_link_flows/simulated_link_flows to compute validation metrics."
        )
    return out


def _analysis_nsga2(scenario: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    np_ = params.get("nsga2", {}) if isinstance(params.get("nsga2"), dict) else {}
    pop_size = int(np_.get("pop_size", 20))
    generations = int(np_.get("generations", 15))
    if pop_size * generations > MAX_NSGA2_EVALS:
        raise ValueError(
            f"pop_size*generations exceeds {MAX_NSGA2_EVALS} evaluation budget."
        )
    # Surrogate multiobjective problem (U): choose demand reduction r in
    # [0,30]% and pump share p in [0,1]; objectives = analytic travel cost
    # proxy and unmet-demand proxy over the corridor BPR links.
    links = _assignment_links()
    corridor = [l["id"] for l in _LINKS if l["id"] != "analysis-bypass"]
    cap = min(links[lid]["capacity_vph"] for lid in corridor)
    tt = sum(links[lid]["free_flow_s"] for lid in corridor)

    def evaluate(x: list[float]) -> list[float]:
        r, p = x[0], x[1]
        demand = float(scenario["demand_pcu_per_hour"]) * (1 - r / 100.0)
        # BPR congestion on bottleneck + pump offset reduces effective demand
        effective = max(0.0, demand - p * 0.1 * demand)
        ratio = effective / cap
        cost = effective * tt * (1 + 0.15 * ratio**4)
        unmet = max(0.0, demand - cap)
        energy = p * 500.0  # arbitrary pump energy proxy (U)
        return [cost, unmet + energy]

    result = nsga2.nsga2(
        evaluate,
        [(0.0, 30.0), (0.0, 1.0)],
        pop_size=pop_size,
        generations=generations,
        seed=int(scenario["seed"]),
    )
    result["note"] = (
        "NSGA-II on an analytic surrogate (travel-cost vs unmet-demand+energy "
        "proxy); NOT coupled to the CTM run. U parameters."
    )
    return result


def _assignment_for_closure(closed: str | None, scenario: dict[str, Any]):
    """Helper: UE assignment cost for a given closure (for Stackelberg)."""
    links = _assignment_links()
    corridor_path = [link["id"] for link in _LINKS]
    paths = []
    seg: list[str] = []
    for lid in corridor_path:
        if lid == closed:
            if seg:
                paths.append({"od": "od-main", "path_index": len(paths), "links": seg})
                seg = []
        else:
            seg.append(lid)
    if seg:
        paths.append({"od": "od-main", "path_index": len(paths), "links": seg})
    paths.append({"od": "od-main", "path_index": len(paths), "links": ["analysis-bypass"]})
    demands = [{"id": "od-main", "demand_vph": float(scenario["demand_pcu_per_hour"])}]
    return assignment.assign_static(demands, paths, links, method="ue", iterations=100)


def _analysis_stackelberg(scenario: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    sp = params.get("stackelberg", {}) if isinstance(params.get("stackelberg"), dict) else {}
    penalty = float(sp.get("closure_penalty", 0.0))
    actions = [None] + [link["id"] for link in _LINKS]

    def follower(action):
        return _assignment_for_closure(action, scenario)["total_user_cost_s_vph"]

    def leader_obj(action, fv):
        return fv + (penalty if action is not None else 0.0)

    result = games.stackelberg_enumerate(actions, follower, leader_obj)
    # annotate action ids
    for c in result["candidates"]:
        c["closed_link_id"] = c["action"]
    result["note"] = (
        "Leader chooses which corridor link to close (or none); follower "
        "responds with Wardrop UE on corridor + bypass. Penalty is a policy "
        "weight (U)."
    )
    return result


def _analysis_sir(params: dict[str, Any]) -> dict[str, Any]:
    sp = params.get("sir", {}) if isinstance(params.get("sir"), dict) else {}
    beta = float(sp.get("beta", 0.4))
    gamma = float(sp.get("gamma", 0.1))
    i0 = float(sp.get("i0", 5.0))
    dt = float(sp.get("dt", 0.5))
    steps = int(sp.get("steps", 200))
    steps = max(1, min(2000, steps))
    result = cascade.simulate_sir(
        n=int(sp.get("n", 1000)),
        beta=beta,
        gamma=gamma,
        i0=i0,
        dt=dt,
        steps=steps,
    )
    # trim series for payload size
    stride = max(1, steps // 200)
    result["series"] = result["series"][::stride]
    result["note"] = (
        "Mean-field SIR on a fully mixed population; parameters synthetic (U). "
        "Not coupled to the road network."
    )
    return result


def _analysis_mms(params: dict[str, Any]) -> dict[str, Any]:
    mp = params.get("mms", {}) if isinstance(params.get("mms"), dict) else {}
    result = mms.mms_convergence(
        D=float(mp.get("D", 0.01)),
        L=float(mp.get("L", 1.0)),
        t_final=float(mp.get("t_final", 0.05)),
        grid_sizes=tuple(mp.get("grid_sizes", [20, 40, 80])),
    )
    result["note"] = "Method of Manufactured Solutions for 1-D heat equation (verification only)."
    return result


def _analysis_coupled_demand(
    scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]
) -> dict[str, Any]:
    """Metro disruption -> road demand shift -> rerun scenario (§6.5 coupling).

    Computes added road vehicles from logit mode shares, converts to PCU/h
    using a PCE factor, adds to scenario demand, and reruns the full
    scenario. Returns both runs' metrics for comparison.
    """
    cp = params.get("coupled_demand", {}) if isinstance(params.get("coupled_demand"), dict) else {}
    pax = float(cp.get("pax_demand_per_hour", 5000.0))
    base_costs = cp.get(
        "base_costs",
        {"metro": 30.0, "motorcycle": 28.0, "car": 40.0},
    )
    dis_costs = cp.get(
        "disrupted_costs",
        {"metro": 55.0, "motorcycle": 28.0, "car": 40.0},
    )
    theta = float(cp.get("theta", 0.1))
    occupancy = cp.get("occupancy", {"motorcycle": 1.3, "car": 1.5})
    pce = float(cp.get("pce_per_vehicle", 1.0))
    road_modes = ("motorcycle", "car")

    base = metro_mod.logit_mode_shares(base_costs, theta)["shares"]
    dis = metro_mod.logit_mode_shares(dis_costs, theta)["shares"]
    shift = metro_mod.metro_to_road_shift(pax, base, dis, occupancy, road_modes)
    added_pcu = shift["total_added_vehicles"] * pce

    scenario2 = copy.deepcopy(scenario)
    scenario2["demand_pcu_per_hour"] = float(scenario["demand_pcu_per_hour"]) + added_pcu
    # clamp to contract max by validating; if exceeds, scale note
    try:
        scenario2 = validate_request(scenario2)
    except ValueError:
        return {
            "skipped": "added demand exceeds DEMAND_MAX_PCU_PER_HOUR; reduce pax_demand",
            "added_pcu_per_hour": added_pcu,
            "mode_shares": {"base": base, "disrupted": dis},
        }
    run2 = run_scenario(scenario2)
    m1 = run["baseline"]["metrics"]
    m2 = run2["baseline"]["metrics"]
    return {
        "pax_demand_per_hour": pax,
        "mode_shares": {"base": base, "disrupted": dis},
        "metro_to_road": shift,
        "pce_per_vehicle": pce,
        "added_demand_pcu_per_hour": added_pcu,
        "baseline_metrics": {
            "delay_pcu_hours": m1["delay_pcu_hours"],
            "average_speed_kmh": m1["average_speed_kmh"],
            "requested_pcu": m1["requested_pcu"],
        },
        "coupled_metrics": {
            "delay_pcu_hours": m2["delay_pcu_hours"],
            "average_speed_kmh": m2["average_speed_kmh"],
            "requested_pcu": m2["requested_pcu"],
        },
        "delta_delay_pcu_hours": m2["delay_pcu_hours"] - m1["delay_pcu_hours"],
        "delta_average_speed_kmh": m2["average_speed_kmh"] - m1["average_speed_kmh"],
        "run2_id": run2["baseline"]["run_id"],
        "note": (
            "Metro->road logit shift adds PCU/h to the scenario demand and "
            "reruns the full CTM+flood pipeline (coupling C8 analogue, U)."
        ),
    }


def _analysis_multirate(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    mp = params.get("multirate", {}) if isinstance(params.get("multirate"), dict) else {}
    out = multirate.queue_to_ctm_example(
        demand_per_step=float(mp.get("demand_per_step", 5.0)),
        capacity_per_step=float(mp.get("capacity_per_step", 8.0)),
        queue0=float(mp.get("queue0", 20.0)),
        t_span=float(mp.get("t_span", 10.0)),
        h_slow=float(mp.get("h_slow", 1.0)),
        substeps=int(mp.get("substeps", 10)),
    )
    # trim series for payload size
    out["series"] = out["series"][-5:]
    return out


def _analysis_equilibrium(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    ep = params.get("equilibrium", {}) if isinstance(params.get("equilibrium"), dict) else {}
    return {
        "shapley_example": equilibrium.shapley_cost_sharing_example(),
        "lq_mfg": equilibrium.lq_mean_field_game(
            rho=float(ep.get("rho", 0.5)),
            theta=float(ep.get("theta", 2.0)),
            target=float(ep.get("target", 0.0)),
            t_span=float(ep.get("t_span", 30.0)),
        ),
        "shapley_sampled_10p": equilibrium.shapley_value_sampled(
            [f"z{i}" for i in range(10)],
            lambda S: float(len(S)) ** 1.5,
            n_permutations=int(ep.get("n_permutations", 200)),
            seed=0,
        ),
        "corridor_mfg": equilibrium.corridor_mfg(
            n_cells=int(ep.get("n_cells", 20)),
            steps=int(ep.get("mfg_steps", 40)),
        ),
        "note": "Shapley exact+sampled, LQ-MFG + corridor MFG-lite; U.",
    }


def _analysis_chemistry(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    cp = params.get("chemistry", {}) if isinstance(params.get("chemistry"), dict) else {}
    out = chemistry.simulate_no_no2_o3(
        t_end_min=float(cp.get("t_end_min", 120.0)),
        dt_min=float(cp.get("dt_min", 2.0)),
        no0=float(cp.get("no0", 20.0)),
        no20=float(cp.get("no20", 10.0)),
        o30=float(cp.get("o30", 30.0)),
        k1=float(cp.get("k1", 0.05)),
        k2=float(cp.get("k2", 0.02)),
        nox_source_ppb_per_min=float(cp.get("nox_source_ppb_per_min", 0.0)),
        o3_deposition_per_min=float(cp.get("o3_deposition_per_min", 0.0)),
        voc_ppb=float(cp.get("voc_ppb", 0.0)),
        k3_voc_per_ppb_min=float(cp.get("k3_voc_per_ppb_min", 0.02)),
    )
    out["series"] = out["series"][:: max(1, len(out["series"]) // 30)]
    if cp.get("isopleth", False):
        voc_levels = cp.get("isopleth_voc_levels", [0.0, 50.0, 100.0, 200.0])
        nox_levels = cp.get("isopleth_nox_levels", [0.0, 0.5, 1.0, 2.0])
        out["isopleth"] = chemistry.o3_isopleth(
            [float(v) for v in voc_levels],
            [float(v) for v in nox_levels],
            t_end_min=float(cp.get("isopleth_t_end_min", 360.0)),
            dt_min=float(cp.get("isopleth_dt_min", 0.2)),
        )
    return out


def _analysis_assimilation(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    ap = params.get("assimilation", {}) if isinstance(params.get("assimilation"), dict) else {}
    n = int(ap.get("n_steps", 15))
    drift = float(ap.get("drift_per_step", 0.1))
    obs_noise = float(ap.get("obs_noise", 0.2))
    # scalar random-walk truth with noisy observations
    import random as _random

    rng = _random.Random(int(ap.get("seed", 0)))
    truth = 0.0
    observations = []
    for _ in range(n):
        truth += drift
        observations.append([truth + rng.gauss(0.0, obs_noise)])
    out = assimilation.enkf_run(
        F=[[1.0]], H=[[1.0]], Q=[[0.01]], R=[[obs_noise ** 2]],
        x0_mean=[0.0], x0_cov_diag=[10.0],
        observations=observations,
        n_ensemble=int(ap.get("n_ensemble", 60)),
        seed=int(ap.get("seed", 0)),
    )
    out["truth_final"] = truth
    out["final_estimate"] = out["filtered_means"][-1][0]
    out["final_error"] = abs(out["final_estimate"] - truth)
    return out


def _analysis_shallowwater(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    sp = params.get("shallowwater", {}) if isinstance(params.get("shallowwater"), dict) else {}
    out = shallowwater.simulate_dam_break(
        length_m=float(sp.get("length_m", 200.0)),
        nx=int(sp.get("nx", 40)),
        h_left=float(sp.get("h_left", 1.0)),
        h_right=float(sp.get("h_right", 0.2)),
        t_end=float(sp.get("t_end", 5.0)),
    )
    # keep only first/last snapshots to bound payload
    snaps = out["snapshots"]
    out["snapshots"] = [snaps[0], snaps[len(snaps) // 2], snaps[-1]] if len(snaps) > 2 else snaps
    return out


def _analysis_power_dispatch(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    pp = params.get("power_dispatch", {}) if isinstance(params.get("power_dispatch"), dict) else {}
    gens = pp.get("generators") or [
        {"id": "g1", "pmin_mw": 0, "pmax_mw": 80, "cost_per_mwh": 30},
        {"id": "g2", "pmin_mw": 0, "pmax_mw": 80, "cost_per_mwh": 55},
    ]
    dispatch = powergrid.economic_dispatch(float(pp.get("demand_mw", 100.0)), gens)
    prices = pp.get("prices") or [20, 25, 60, 70, 30, 20]
    battery = powergrid.battery_arbitrage(
        [float(p) for p in prices],
        capacity_mwh=float(pp.get("battery_capacity_mwh", 10.0)),
        power_mw=float(pp.get("battery_power_mw", 5.0)),
    )
    out = {"economic_dispatch": dispatch, "battery_arbitrage": battery}
    if pp.get("wind"):
        out["wind"] = powergrid.wind_power_fraction(float(pp.get("wind_speed", 8.0)))
    if pp.get("pv"):
        out["pv"] = powergrid.pv_power_kw(
            float(pp.get("irradiance", 800.0)), float(pp.get("pv_area_m2", 1000.0))
        )
    if pp.get("n1"):
        out["n1_security"] = powergrid.n1_security(
            int(pp.get("n_bus", 4)),
            [tuple(b) for b in pp.get("branches", [(0, 1, 0.1), (1, 2, 0.1), (2, 3, 0.1), (3, 0, 0.1), (0, 2, 0.2)])],
            {int(k): float(v) for k, v in (pp.get("injections") or {1: -0.8, 2: 0.5, 3: 0.3}).items()},
            [float(v) for v in pp.get("ratings", [1.0] * 5)],
            ref=int(pp.get("ref", 0)),
        )
    if pp.get("opf"):
        out["dc_opf_lp"] = powergrid.dc_opf_lp(
            int(pp.get("n_bus", 4)),
            [tuple(b) for b in pp.get("branches", [(0, 1, 0.1), (1, 2, 0.1), (2, 3, 0.1), (3, 0, 0.1), (0, 2, 0.2)])],
            pp.get("opf_generators") or [
                {"id": "g1", "bus": 1, "pmin_mw": 0, "pmax_mw": 100, "cost_per_mwh": 30},
                {"id": "g2", "bus": 2, "pmin_mw": 0, "pmax_mw": 100, "cost_per_mwh": 55},
            ],
            {int(k): float(v) for k, v in (pp.get("loads") or {3: 80.0}).items()},
            [float(v) for v in pp.get("ratings", [1.0] * 5)],
            ref=int(pp.get("ref", 0)),
        )
    return out


def _analysis_max_pressure(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    mp = params.get("max_pressure", {}) if isinstance(params.get("max_pressure"), dict) else {}
    occupancy = mp.get("link_occupancy", {"in": 10.0, "out": 3.0})
    movements = mp.get("movements") or [
        {"id": "m1", "from": "in", "to": "out", "node": "n1"},
    ]
    single = signals.max_pressure_step(
        node_occupancy={},
        link_occupancy={k: float(v) for k, v in occupancy.items()},
        movements=movements,
        capacity_per_step=mp.get("capacity_per_step"),
    )
    sched = signals.max_pressure_schedule(
        movements=movements,
        link_storage={k: float(v) for k, v in (mp.get("link_storage") or {"in": 60.0, "out": 60.0}).items()},
        capacity_per_step={k: float(v) for k, v in (mp.get("capacity_per_step") or {"in": 5.0}).items()},
        n_steps=int(mp.get("n_steps", 8)),
        min_green_steps=int(mp.get("min_green_steps", 2)),
        demand_inflow={k: float(v) for k, v in (mp.get("demand_inflow") or {"in": 3.0}).items()},
    )
    sched["trace"] = sched["trace"][:: max(1, len(sched["trace"]) // 12)]
    return {"single_step": single, "schedule": sched}


def _analysis_viability2d(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    vp = params.get("viability2d", {}) if isinstance(params.get("viability2d"), dict) else {}
    # default: stable linear system x'=-x+u inside unit disc safe set
    out = cascade.viability_2d_kernel(
        x_bounds=tuple(vp.get("x_bounds", [-1.0, 1.0])),
        y_bounds=tuple(vp.get("y_bounds", [-1.0, 1.0])),
        f=lambda x, y, ux, uy: (-x + ux, -y + uy),
        safe_set=lambda x, y: x * x + y * y <= float(vp.get("safe_radius_sq", 0.81)),
        controls=[tuple(c) for c in vp.get("controls", [(0.0, 0.0)])],
        dt=float(vp.get("dt", 0.5)),
        steps=int(vp.get("steps", 10)),
        grid=int(vp.get("grid", 9)),
    )
    return out


def _analysis_shield(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    sp = params.get("shield", {}) if isinstance(params.get("shield"), dict) else {}
    state = {k: float(v) for k, v in (sp.get("state") or {"queue": 8.0}).items()}
    action = {k: float(v) for k, v in (sp.get("proposed_action") or {"queue": 5.0}).items()}
    constraints = sp.get("constraints") or [
        {"state_key": "queue", "limit": 10.0, "direction": "max"},
    ]
    filt = shield.shield_filter(state, action, constraints)
    ref_mean = sp.get("reference_mean") or [0.0]
    ref_std = sp.get("reference_std") or [1.0]
    x = sp.get("sample") or [state.get(k, 0.0) for k in ("queue",)]
    ood = shield.ood_score([float(v) for v in x], [float(v) for v in ref_mean], [float(v) for v in ref_std])
    return {"shield_filter": filt, "ood_score": ood}


def _analysis_multirate_coupled(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    mp = params.get("multirate_coupled", {}) if isinstance(params.get("multirate_coupled"), dict) else {}
    out = multirate_coupling.run_two_rate_scenario(
        scenario,
        couple_flood=bool(mp.get("couple_flood", True)),
        traffic_to_hydrology=bool(mp.get("traffic_to_hydrology", False)),
        runoff_per_vehicle_mm=float(mp.get("runoff_per_vehicle_mm", 0.5)),
    )
    # trim snapshots to bound payload
    snaps = out["baseline"]["series"]
    out["baseline"]["series"] = snaps[:: max(1, len(snaps) // 30)]
    out["flood_lite"]["series"] = out["flood_lite"]["series"][:: max(1, len(out["flood_lite"]["series"]) // 30)]
    return out


def _analysis_shallowwater2d(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    import shallowwater2d

    sp = params.get("shallowwater2d", {}) if isinstance(params.get("shallowwater2d"), dict) else {}
    return shallowwater2d.simulate_dam_break_2d(
        nx=int(sp.get("nx", 16)),
        ny=int(sp.get("ny", 16)),
        dx=float(sp.get("dx", 25.0)),
        dy=float(sp.get("dy", 25.0)),
        h_left=float(sp.get("h_left", 1.5)),
        h_right=float(sp.get("h_right", 0.3)),
        split_x=float(sp.get("split_x", 0.5)),
        t_end=float(sp.get("t_end", 10.0)),
        cfl=float(sp.get("cfl", 0.4)),
        sample_every=int(sp.get("sample_every", 25)),
        bed_elevation_m=sp.get("bed_elevation_m"),
        include_depth_snapshots=sp.get("include_depth_snapshots", False),
        manning_n=sp.get("manning_n"),
        rainfall_mm_per_hour=sp.get("rainfall_mm_per_hour", 0.0),
        infiltration_mm_per_hour=sp.get("infiltration_mm_per_hour", 0.0),
        rainfall_schedule=sp.get("rainfall_schedule"),
        infiltration_schedule=sp.get("infiltration_schedule"),
        initial_surface_elevation_m=(
            float(sp["initial_surface_elevation_m"])
            if sp.get("initial_surface_elevation_m") is not None
            else None
        ),
    )


def _analysis_identifiability(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    ip = params.get("identifiability", {}) if isinstance(params.get("identifiability"), dict) else {}
    # demo model: exponential approach y(t)=A*(1-exp(-k*t)) sampled at times
    kind = ip.get("model", "exp_approach")
    times = [float(t) for t in ip.get("times", [1, 2, 4, 8, 16])]
    if kind == "exp_approach":
        def model(theta: list[float]) -> list[float]:
            A, k = theta
            return [A * (1 - math.exp(-k * t)) for t in times]
        theta0 = [float(ip.get("A", 10.0)), float(ip.get("k", 0.2))]
        names = ["A", "k"]
    else:
        # linear combo: outputs only see sum -> one param unidentifiable
        def model(theta: list[float]) -> list[float]:
            a, b = theta
            return [(a + b) * t for t in times]
        theta0 = [float(ip.get("a", 1.0)), float(ip.get("b", 2.0))]
        names = ["a", "b"]
    return identifiability.identifiability_report(model, theta0, names)


def _analysis_flood_assimilation(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    """EnKF on flood-lite cell volumes, chunked per minute (§12 into sim state).

    Generates a synthetic 'truth' run, observes noisy cell depths each
    minute, and assimilates volumes via ensemble Kalman updates. Compares
    open-loop vs assimilated final storage error.
    """
    import random as _random

    ap = params.get("flood_assimilation", {}) if isinstance(params.get("flood_assimilation"), dict) else {}
    minutes = int(ap.get("minutes", min(10, scenario["duration_minutes"])))
    n_ens = int(ap.get("n_ensemble", 40))
    obs_noise = float(ap.get("obs_noise_m", 0.05))
    seed = int(ap.get("seed", 0))
    rng = _random.Random(seed)

    rain = scenario["rainfall_intensity_mm_per_hour"]
    cn = scenario["curve_number"]
    pumps = scenario["enable_pumps"]

    # truth run (open loop, chunked to get per-minute states)
    truth_state = None
    truth_vols = []
    for m in range(minutes):
        chunk = hydro_mod.run_flood_lite(rain, 1, curve_number=cn, enable_pumps=pumps, initial_state=truth_state)
        truth_state = chunk["final_state"]
        truth_vols.append(list(truth_state["volumes"]))

    # ensemble initialized around zero volumes
    cells_n = len(hydro_mod._CELLS)
    areas = [c.area_m2 for c in hydro_mod._CELLS]
    ensemble = [
        [rng.gauss(0.0, 50.0) for _ in range(cells_n)] for _ in range(n_ens)
    ]
    # simpler: deterministic propagation per member would need n_ens flood runs;
    # use identity dynamics + process noise (volumes persist minute-to-minute)
    open_loop_err = []
    assim_err = []
    H = [[1.0 if i == j else 0.0 for j in range(cells_n)] for i in range(cells_n)]
    R = [[obs_noise ** 2 if i == j else 0.0 for j in range(cells_n)] for i in range(cells_n)]
    Q = [[1.0 if i == j else 0.0 for j in range(cells_n)] for i in range(cells_n)]

    open_loop_err = []
    assim_err = []
    corrected_err = []
    correct_solver = bool(ap.get("correct_solver", False))
    corr_state = None
    H = [[1.0 if i == j else 0.0 for j in range(cells_n)] for i in range(cells_n)]
    R = [[obs_noise ** 2 if i == j else 0.0 for j in range(cells_n)] for i in range(cells_n)]
    Q = [[1.0 if i == j else 0.0 for j in range(cells_n)] for i in range(cells_n)]

    ol_state = None
    ol_volumes = None
    for m in range(minutes):
        obs_vols = [v + rng.gauss(0.0, obs_noise * areas[i]) for i, v in enumerate(truth_vols[m])]
        # forecast: identity + process noise
        q_std = [math.sqrt(Q[i][i]) for i in range(cells_n)]
        forecast = [[max(0.0, e[i] + rng.gauss(0.0, q_std[i])) for i in range(cells_n)] for e in ensemble]
        ensemble = assimilation.enkf_update(forecast, obs_vols, H, R, rng)
        mean_vols = [sum(e[i] for e in ensemble) / n_ens for i in range(cells_n)]
        # open-loop comparison: run flood without assimilation
        ol_chunk = hydro_mod.run_flood_lite(rain, 1, curve_number=cn, enable_pumps=pumps, initial_state=ol_state)
        ol_state = ol_chunk["final_state"]
        ol_volumes = ol_state["volumes"]
        open_loop_err.append(
            math.sqrt(sum((ol_volumes[i] - truth_vols[m][i]) ** 2 for i in range(cells_n)))
        )
        assim_err.append(
            math.sqrt(sum((mean_vols[i] - truth_vols[m][i]) ** 2 for i in range(cells_n)))
        )
        if correct_solver:
            # feedback: corrected solver continues from posterior-mean volumes
            corr_chunk = hydro_mod.run_flood_lite(
                rain, 1, curve_number=cn, enable_pumps=pumps,
                initial_state=(
                    {"volumes": [max(0.0, v) for v in mean_vols],
                     "cumulative_rain": list(corr_state["cumulative_rain"]) if corr_state else [0.0] * cells_n,
                     "pump_states": list(corr_state["pump_states"]) if corr_state else None}
                    if corr_state is not None
                    else {"volumes": [max(0.0, v) for v in mean_vols],
                          "cumulative_rain": [0.0] * cells_n,
                          "pump_states": None}
                ),
            )
            corr_state = corr_chunk["final_state"]
            corrected_err.append(
                math.sqrt(sum((corr_state["volumes"][i] - truth_vols[m][i]) ** 2 for i in range(cells_n)))
            )
    return {
        "minutes": minutes,
        "n_ensemble": n_ens,
        "obs_noise_m": obs_noise,
        "open_loop_rmse_series": open_loop_err,
        "assimilated_rmse_series": assim_err,
        "corrected_rmse_series": corrected_err if correct_solver else None,
        "correct_solver": correct_solver,
        "final_open_loop_rmse": open_loop_err[-1] if open_loop_err else None,
        "final_assimilated_rmse": assim_err[-1] if assim_err else None,
        "final_corrected_rmse": corrected_err[-1] if corrected_err else None,
        "note": (
            "EnKF on 3 flood-cell volumes with identity forecast + process "
            "noise; obs = truth depths + noise. With correct_solver=true the "
            "posterior-mean volumes are fed back as the next chunk's "
            "initial_state (real state correction, not just diagnostic). U."
        ),
    }


def _analysis_safecontrol(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    sp = params.get("safecontrol", {}) if isinstance(params.get("safecontrol"), dict) else {}
    state = {k: float(v) for k, v in (sp.get("state") or {"queue": 8.0}).items()}
    proposed = {k: float(v) for k, v in (sp.get("proposed_action") or {"queue": 5.0}).items()}
    backup = {k: float(v) for k, v in (sp.get("backup_action") or {"queue": -2.0}).items()}
    constraints = sp.get("constraints") or [
        {"state_key": "queue", "limit": 10.0, "direction": "max"},
    ]
    verified = shield.shield_with_backup(state, proposed, backup, constraints)
    # tiny CMDP demo: safe vs risky action under cost budget
    cmdp = shield.cmdp_value_iteration(
        states=["safe", "risky"],
        actions=["slow", "fast"],
        transitions={
            ("safe", "slow"): [("safe", 1.0)],
            ("safe", "fast"): [("risky", 0.3), ("safe", 0.7)],
            ("risky", "slow"): [("safe", 1.0)],
            ("risky", "fast"): [("risky", 1.0)],
        },
        reward={("safe", "slow", "safe"): 1.0, ("safe", "fast", "safe"): 2.0,
                ("safe", "fast", "risky"): 4.0, ("risky", "slow", "safe"): 0.5,
                ("risky", "fast", "risky"): 3.0},
        cost={("safe", "slow", "safe"): 0.1, ("safe", "fast", "safe"): 0.4,
              ("safe", "fast", "risky"): 1.0, ("risky", "slow", "safe"): 0.2,
              ("risky", "fast", "risky"): 0.8},
        cost_budget=float(sp.get("cost_budget", 1.0)),
        gamma=0.9,
    )
    # maximal controlled invariant set on a tiny MDP (spec 14.5, fixpoint)
    inv = shield.maximal_invariant_set(
        states=["s0", "s1", "s2"],
        actions=["safe", "risky"],
        transitions={
            ("s0", "safe"): ["s0"],
            ("s0", "risky"): ["s1", "s2"],
            ("s1", "safe"): ["s0"],
            ("s1", "risky"): ["s2"],
            ("s2", "safe"): ["s0"],
            ("s2", "risky"): ["s2"],
        },
        safe_states={"s0", "s1"},
    )
    return {"verified_shield": verified, "cmdp_demo": cmdp, "invariant_set": inv}


def _analysis_airquality(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    ap = params.get("airquality", {}) if isinstance(params.get("airquality"), dict) else {}
    group = ap.get("stability_group", "D")
    x = float(ap.get("x_m", 200.0))
    u = float(ap.get("u", 3.0))
    Q = float(ap.get("Q_g_s", 1.0))
    H = float(ap.get("H_m", 0.0))
    y = float(ap.get("y_m", 0.0))
    out = {
        "point_conc_ugm3": airquality.gauss_ground_conc(Q, u, x, y, H, group),
        "sigmas": {
            "y": airquality.brigg_urban_sigma(x, group, "y"),
            "z": airquality.brigg_urban_sigma(x, group, "z"),
        },
    }
    if ap.get("line_source"):
        out["line_conc_ugm3"] = airquality.line_source_conc(
            float(ap.get("q_l_gms", 1e-3)), u, x, H, group
        )
    if ap.get("leighton"):
        out["leighton"] = airquality.leighton_no_no2_o3(
            float(ap.get("nox_ppb", 40.0)),
            float(ap.get("ox_ppb", 60.0)),
            temp_k=float(ap.get("temp_k", 298.15)),
        )
    if ap.get("aqi"):
        sub = ap.get("aqi_sub_index", "PM2.5")
        conc = float(ap.get("aqi_concentration", 60.0))
        out["aqi_vn"] = airquality.aqi_vn(sub, conc)
    if ap.get("nowcast"):
        out["nowcast"] = airquality.nowcast_pm25(
            [float(v) for v in ap.get("hourly", [48, 52, 60, 75, 90, 85, 70, 66, 60, 58, 55, 50])]
        )
    out["note"] = "Urban Briggs A-D only; E-F prohibited (stability_unverified flag applies upstream). U."
    return out


def _analysis_pump_lp(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    pp = params.get("pump_lp", {}) if isinstance(params.get("pump_lp"), dict) else {}
    inflow = [float(v) for v in pp.get("inflow_m3s", [0, 0, 0, 2, 8, 9, 4, 0])]
    cost = [float(v) for v in pp.get("cost_per_m3", [1, 1, 1, 3, 3, 3, 1, 1])]
    dt = float(pp.get("dt_s", 900))
    v0 = float(pp.get("v0_m3", 8000))
    vmax = float(pp.get("vmax_m3", 12000))
    vt = float(pp.get("vtarget_m3", v0))
    qmax = float(pp.get("qmax_m3s", 4))
    lp = optimize.pump_ahead_lp(inflow, cost, dt, v0, vmax, vt, qmax)
    naive = optimize.naive_threshold_pump(inflow, dt, v0, 0.8, vmax, qmax)
    return {"lp": lp, "naive_threshold": naive}


def _analysis_si(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    sp = params.get("si", {}) if isinstance(params.get("si"), dict) else {}
    if sp.get("mode", "executable") == "lie":
        return si.structural_identifiability_check(
            output_exprs=sp.get("outputs", ["x1"]),
            state_names=sp.get("states", ["x1"]),
            rhs_exprs=sp.get("rhs", ["-k*x1"]),
            param_names=sp.get("params", ["k"]),
            order=int(sp.get("order", 3)),
        )
    # executable-model fallback: reuse identifiability machinery
    return identifiability.identifiability_report(
        sp.get("model_fn"),
        [float(v) for v in sp.get("theta0", [1.0])],
        [str(v) for v in sp.get("names", ["theta0"])],
    ) if sp.get("model_fn") else {
        "status": "need_params",
        "note": "Provide si.mode='lie' with sympy exprs, or si.model_fn for numeric path.",
    }


def _analysis_rgcn(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    rp = params.get("rgcn", {}) if isinstance(params.get("rgcn"), dict) else {}
    rng = __import__("random").Random(int(rp.get("seed", 7)))
    n = int(rp.get("n_nodes", 6))
    d = int(rp.get("d_in", 4))
    dout = int(rp.get("d_out", 3))
    X = [[round(rng.uniform(-1, 1), 4) for _ in range(d)] for _ in range(n)]
    relations = rp.get("relations") or {
        "flows_to": [(i, (i + 1) % n) for i in range(n)],
        "same_basin": [(i, j) for i in range(n) for j in range(n) if i != j and (i + j) % 2 == 0],
    }
    Ws = [[round(rng.uniform(-0.5, 0.5), 4) for _ in range(d)] for _ in range(dout)]
    Wr = {
        r: [[round(rng.uniform(-0.5, 0.5), 4) for _ in range(d)] for _ in range(dout)]
        for r in relations
    }
    return rgcn.rgcn_forward(X, relations, Ws, Wr, activation=rp.get("activation", "relu"))


def _analysis_sectorpack(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    sp = params.get("sectorpack", {}) if isinstance(params.get("sectorpack"), dict) else {}
    phi0 = {k: float(v) for k, v in (sp.get("phi0") or {"power": 1.0, "water": 0.6, "comms": 0.9, "health": 1.0}).items()}
    edges = sp.get("edges") or [
        {"from": "power", "to": "water", "type": "requires"},
        {"from": "power", "to": "comms", "type": "requires"},
        {"from": "water", "to": "health", "type": "supports", "weight": 0.5},
        {"from": "comms", "to": "health", "type": "supports", "weight": 0.4},
    ]
    cascade = sectorpack.cascade_to_fixpoint(phi0, edges)
    ladder = sectorpack.degrade_ladder_step(
        level=int(sp.get("level", 0)),
        median_wall_s=float(sp.get("median_wall_s", 5.0)),
        budget_s=float(sp.get("budget_s", 6.0)),
        spike_wall_s=float(sp.get("spike_wall_s", 7.0)),
        steps_over_budget=int(sp.get("steps_over_budget", 0)),
    )
    return {"cascade": cascade, "degrade_step": ladder}


def _analysis_invariant_extras(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    flood = run.get("flood_lite", {})
    traffic = run.get("baseline", {})
    return {
        "flood_volume_balance": invariants.check_flood_volume_balance(flood),
        "link_factors": invariants.check_link_factors(traffic.get("links", []) or []),
        "note": "INV-08 water balance + INV-07-lite link factor bounds on stored run.",
    }


def _analysis_metro(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    mp = params.get("metro", {}) if isinstance(params.get("metro"), dict) else {}
    dwell = metro_mod.dwell_time(
        float(mp.get("boardings", 120.0)),
        float(mp.get("alightings", 100.0)),
        n_doors=int(mp.get("n_doors", 4)),
    )
    bq = metro_mod.batch_queue(
        arrival_rate=float(mp.get("arrival_rate_pax_s", 0.05)),
        headway=float(mp.get("headway_s", 300.0)),
        residual_capacity=float(mp.get("residual_capacity_pax", 200.0)),
        n_trains=int(mp.get("n_trains", 6)),
    )
    erlang = metro_mod.erlang_c(
        lam=float(mp.get("erlang_lam", 0.2)),
        mu=float(mp.get("erlang_mu", 0.25)),
        c=int(mp.get("erlang_c", 2)),
    )
    costs = mp.get("mode_costs") or {"metro": 20.0, "bus": 30.0, "motorcycle": 25.0}
    logit = metro_mod.logit_mode_shares(
        {m: float(c) for m, c in costs.items()},
        theta=float(mp.get("logit_theta", 0.08)),
    )
    shift = metro_mod.metro_to_road_shift(
        pax_demand=float(mp.get("pax_demand_per_hour", 2000.0)),
        base_shares=mp.get("base_shares") or {"metro": 0.4, "bus": 0.2, "motorcycle": 0.4},
        disrupted_shares=mp.get("disrupted_shares") or {"metro": 0.1, "bus": 0.25, "motorcycle": 0.65},
        occupancy=mp.get("occupancy") or {"bus": 40.0, "motorcycle": 1.3},
    )
    cascade = metro_mod.line_cascade(
        capacities=[float(v) for v in (mp.get("line_capacities") or [1200.0, 1500.0, 900.0])],
        loads=[float(v) for v in (mp.get("line_loads") or [800.0, 1000.0, 950.0])],
        disrupted=int(mp.get("disrupted_line", 2)),
        phi=float(mp.get("cascade_phi", 0.6)),
    )
    return {
        "dwell_time_s": dwell,
        "batch_queue": bq,
        "erlang_c": erlang,
        "logit_mode_shares": logit,
        "metro_to_road_shift": shift,
        "line_cascade": cascade,
        "note": "Mesoscopic metro primitives; capacities/headways synthetic U (EV-025).",
    }


def _analysis_microscopic(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    mp = params.get("microscopic", {}) if isinstance(params.get("microscopic"), dict) else {}
    leader = mp.get("leader_speed_profile") or mp.get("leader_speed_mps", 10.0)
    sim = microscopic.simulate_platoon(
        n_vehicles=int(mp.get("n_vehicles", 20)),
        link_length_m=float(mp.get("link_length_m", 500.0)),
        duration_s=float(mp.get("duration_s", 60.0)),
        leader_speed_mps=leader,
        dt=float(mp.get("dt_s", 0.5)),
        spacing_m=mp.get("spacing_m"),
        params=mp.get("idm_params"),
        detector_x_m=mp.get("detector_x_m"),
    )
    # cross-check: IDM equilibrium flow at free speed vs CTM link capacity
    v_free = float(mp.get("equilibrium_speed_mps", 10.0))
    eq_flow = microscopic.idm_equilibrium_flow(v_free)
    jam = microscopic.idm_jam_density()
    return {
        "platoon": {
            k: v for k, v in sim.items() if k != "series"
        } | {"series_head": sim["series"][:5], "series_tail": sim["series"][-5:]},
        "equilibrium_flow_veh_per_h": eq_flow,
        "equilibrium_speed_mps": v_free,
        "jam_density_veh_per_km": jam,
        "note": "IDM platoon + equilibrium FD probe; parameters synthetic U (ASM-13).",
    }


def _analysis_micro_macro(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    mp = params.get("micro_macro", {}) if isinstance(params.get("micro_macro"), dict) else {}
    link_ids = mp.get("link_ids")
    links = [l for l in _LINKS if link_ids is None or l["id"] in link_ids]
    if not links:
        raise ValueError("micro_macro.link_ids matched no network links.")
    idm_params = mp.get("idm_params") if isinstance(mp.get("idm_params"), dict) else None
    n_points = int(mp.get("n_points", 9))
    comparisons = [
        microscopic.compare_fundamental_diagrams(l, n_points=n_points, idm_params=idm_params)
        for l in links
    ]

    # Optional platoon verification: run simulate_platoon at one matched
    # density on the link with the largest FD discrepancy and compare the
    # measured mean speed against the IDM analytic prediction.
    platoon_check = None
    if mp.get("platoon_check", True):
        worst = max(comparisons, key=lambda c: c["mean_abs_diff_mps"] or 0.0)
        link = next(l for l in links if l["id"] == worst["link_id"])
        k_jam = min(
            float(link["jam_density_pcu_per_km_per_lane"]) / 1000.0,
            microscopic.idm_jam_density(idm_params) / 1000.0,
        )
        k_check = 0.6 * k_jam
        spacing = 1.0 / k_check - float(microscopic.DEFAULT_IDM["l_veh"])
        v_pred = microscopic.idm_equilibrium_speed_at_density(k_check, idm_params)
        if v_pred is not None and v_pred > 0.5:
            n_veh = 12
            pitch = spacing + float(microscopic.DEFAULT_IDM["l_veh"])
            link_len = pitch * (n_veh - 1) + 4.0 * float(microscopic.DEFAULT_IDM["l_veh"])
            sim = microscopic.simulate_platoon(
                n_vehicles=n_veh,
                link_length_m=link_len,
                duration_s=60.0,
                leader_speed_mps=v_pred,
                spacing_m=spacing,
                params=idm_params,
            )
            # use the second half of the series to skip the initial transient
            pts = [p for p in sim["series"] if p["n_on_link"] > 0]
            tail = pts[len(pts) // 2 :] or pts
            measured = sum(p["mean_speed_mps"] for p in tail) / len(tail)
            platoon_check = {
                "link_id": link["id"],
                "density_pcu_per_km_per_lane": round(k_check * 1000.0, 3),
                "predicted_speed_mps": round(v_pred, 4),
                "measured_mean_speed_mps": round(measured, 4),
                "speed_ratio": round(measured / v_pred, 4),
                "overlap_steps": sim["overlap_steps"],
            }

    return {
        "links": comparisons,
        "worst_link": max(comparisons, key=lambda c: c["mean_abs_diff_mps"] or 0.0)["link_id"],
        "platoon_check": platoon_check,
        "note": "CTM triangular FD vs IDM equilibrium FD per link, plus an "
        "optional simulate_platoon verification at one density. Diagnostic "
        "only — no flux matching into run_scenario yet; U parameters.",
    }


def _analysis_liion(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    lp = params.get("liion", {}) if isinstance(params.get("liion"), dict) else {}
    profile = lp.get("current_profile_a")
    if profile is None:
        # default synthetic duty cycle: 10 steps discharge + 10 steps charge at 0.2C
        profile = [1.0] * 10 + [-1.0] * 10
    sim = powergrid.liion_battery_simulate(
        [float(i) for i in profile],
        capacity_ah=float(lp.get("capacity_ah", 5.0)),
        r0_ohm=float(lp.get("r0_ohm", 0.05)),
        v_min_v=float(lp.get("v_min_v", 2.5)),
        v_max_v=float(lp.get("v_max_v", 4.25)),
        c_rate_max=float(lp.get("c_rate_max", 1.0)),
        soc0=float(lp.get("soc0", 0.8)),
        dt_h=float(lp.get("dt_h", 0.25)),
        eta_coulombic=float(lp.get("eta_coulombic", 0.999)),
    )
    return {
        "ocv_table": [list(p) for p in powergrid.LION_OCV_SOC],
        "simulation": sim,
        "n_steps": len(sim["steps"]),
        "final_soc": sim["final_soc"],
        "discharge_energy_wh": sim["discharge_energy_wh"],
        "charge_energy_wh": sim["charge_energy_wh"],
        "roundtrip_efficiency": sim["roundtrip_efficiency"],
        "cutoff": {"at": sim["cutoff_at"], "reason": sim["cutoff_reason"]},
        "note": sim["note"],
    }


def _analysis_probe_check(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    """Compare an ingested ``link_probe`` series against the stored run.

    Two comparisons are reported:
    - ``per_link``: probe mean speed per link vs the run's final-state link
      ``average_speed_kmh`` (always available).
    - ``temporal``: per-minute probe speeds vs ``series[].link_speeds_kmh``
      when the run stores per-minute per-link speeds; probe minute ``m``
      (0-based interval) is matched to the snapshot at end-of-minute
      ``m + 1`` (U semantics — probe interval alignment is approximate).
    """
    import ingest as ingest_mod

    pp = params.get("probe", {}) if isinstance(params.get("probe"), dict) else {}
    ingest_id = pp.get("ingest_id")
    if not isinstance(ingest_id, str) or not ingest_id:
        return {
            "skipped": True,
            "reason": "params.probe.ingest_id not provided; nothing to compare.",
        }
    record = ingest_mod.load_ingest(ingest_id)
    if record is None:
        raise ValueError(f"probe_check: ingest {ingest_id!r} not found in inbox.")
    if record.get("kind") != "link_probe":
        raise ValueError(
            f"probe_check: ingest kind is {record.get('kind')!r}, expected 'link_probe'."
        )
    series_pts = (record.get("normalized") or {}).get("series") or []
    if not series_pts:
        raise ValueError("probe_check: link_probe series is empty.")

    duration_min = float(scenario.get("duration_minutes", 0) or 0)
    traffic = run.get("baseline", run) if isinstance(run, dict) else {}
    sim_links = {
        l["id"]: l for l in (traffic.get("links") or []) if isinstance(l, dict)
    }

    by_link: dict[str, list[float]] = {}
    out_of_range = 0
    for p in series_pts:
        minute = float(p["minute"])
        if duration_min and (minute < 0 or minute >= duration_min):
            out_of_range += 1
            continue
        by_link.setdefault(p["link_id"], []).append(float(p["speed_kmh"]))

    rows = []
    for link_id in sorted(by_link):
        speeds = by_link[link_id]
        probe_mean = sum(speeds) / len(speeds)
        sim = sim_links.get(link_id)
        sim_speed = (
            float(sim["average_speed_kmh"])
            if sim is not None and isinstance(sim.get("average_speed_kmh"), (int, float))
            else None
        )
        rows.append(
            {
                "link_id": link_id,
                "n_observations": len(speeds),
                "probe_mean_speed_kmh": round(probe_mean, 3),
                "sim_mean_speed_kmh": round(sim_speed, 3) if sim_speed is not None else None,
                "abs_error_kmh": (
                    round(abs(probe_mean - sim_speed), 3)
                    if sim_speed is not None
                    else None
                ),
            }
        )
    compared = [r for r in rows if r["abs_error_kmh"] is not None]
    errors = [r["abs_error_kmh"] for r in compared]
    mae = sum(errors) / len(errors) if errors else None
    rmse = (
        math.sqrt(sum(e * e for e in errors) / len(errors)) if errors else None
    )

    # Temporal comparison against per-minute per-link speeds, when present.
    temporal = None
    run_series = traffic.get("series") or []
    speed_by_minute: dict[int, dict[str, float]] = {}
    for snap in run_series:
        if not isinstance(snap, dict):
            continue
        ls = snap.get("link_speeds_kmh")
        if isinstance(ls, dict):
            try:
                speed_by_minute[int(round(float(snap["minute"])))] = {
                    str(k): float(v) for k, v in ls.items()
                }
            except (KeyError, TypeError, ValueError):
                continue
    if speed_by_minute:
        t_errors: dict[str, list[float]] = {}
        t_unmatched = 0
        t_out_of_range = 0
        for p in series_pts:
            minute = float(p["minute"])
            if duration_min and (minute < 0 or minute >= duration_min):
                continue
            snap = speed_by_minute.get(int(round(minute)) + 1)
            if snap is None:
                if 0 <= minute < duration_min:
                    t_unmatched += 1
                else:
                    t_out_of_range += 1
                continue
            sim_v = snap.get(p["link_id"])
            if sim_v is None:
                t_unmatched += 1
                continue
            t_errors.setdefault(p["link_id"], []).append(
                abs(float(p["speed_kmh"]) - sim_v)
            )
        t_rows = []
        all_t_errors = []
        for link_id in sorted(t_errors):
            es = t_errors[link_id]
            all_t_errors.extend(es)
            t_rows.append(
                {
                    "link_id": link_id,
                    "n_matched": len(es),
                    "mae_kmh": round(sum(es) / len(es), 3),
                    "rmse_kmh": round(
                        math.sqrt(sum(e * e for e in es) / len(es)), 3
                    ),
                }
            )
        temporal = {
            "per_link": t_rows,
            "mae_kmh": (
                round(sum(all_t_errors) / len(all_t_errors), 3)
                if all_t_errors
                else None
            ),
            "n_matched": sum(len(v) for v in t_errors.values()),
            "n_unmatched": t_unmatched,
            "note": (
                "Probe minute m (0-based) matched to end-of-minute snapshot "
                "m+1; interval alignment is approximate (U semantics)."
            ),
        }

    return {
        "ingest_id": ingest_id,
        "n_probe_points": len(series_pts),
        "n_out_of_range": out_of_range,
        "per_link": rows,
        "mae_kmh": round(mae, 3) if mae is not None else None,
        "rmse_kmh": round(rmse, 3) if rmse is not None else None,
        "n_links_compared": len(compared),
        "n_links_missing_in_run": len(rows) - len(compared),
        "temporal": temporal,
        "note": (
            "per_link: probe mean speed vs simulated final-state link speed. "
            "temporal: per-minute probe vs series link_speeds_kmh when "
            "available. Diagnostic only — probe data is unverified (U); "
            "not a calibration result."
        ),
    }


def _analysis_waternet(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    """WTR sector-pack lite: solve a Hazen-Williams water network.

    ``params.waternet`` may carry ``nodes``/``links`` overrides; defaults to
    the built-in synthetic Hanoi-lite trunk network.
    """
    import waternet as waternet_mod

    wp = params.get("waternet", {}) if isinstance(params.get("waternet"), dict) else {}
    if isinstance(wp.get("nodes"), list) and isinstance(wp.get("links"), list):
        nodes, links = wp["nodes"], wp["links"]
    else:
        nodes, links = waternet_mod.default_hanoi_lite_network()
    result = waternet_mod.solve_network(nodes, links)
    result["source"] = "params.waternet" if wp.get("nodes") else "default_hanoi_lite"
    return result


def _analysis_hazard(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    """HAZ-lite: fragility/depth-damage on flood_lite output.

    ``params.hazard.assets`` may override the synthetic inventory.
    """
    import hazard as hazard_mod

    flood = run.get("flood_lite") or {}
    if not flood.get("series") and not flood.get("peak_depths_by_cell_m"):
        raise ValueError("hazard: run has no flood_lite depth data.")
    hp = params.get("hazard", {}) if isinstance(params.get("hazard"), dict) else {}
    assets = hp.get("assets")
    return hazard_mod.hazard_assessment(
        flood, assets if isinstance(assets, list) else None
    )


def _analysis_vulnerability(scenario, run, params):
    """VUL-lite: damage states, activity flags, repair queue."""
    import vulnerability as vuln_mod
    vp = params.get("vulnerability", {}) if isinstance(params.get("vulnerability"), dict) else {}
    assets = vp.get("assets") if isinstance(vp.get("assets"), list) else [
        {"id": "pump_station", "damage": 0.4, "repair_hours": 8,
         "hazard_intensity": 2.0, "fragility_theta": 1.5, "fragility_beta": 0.5},
        {"id": "substation", "damage": 0.1, "repair_hours": 12,
         "hazard_intensity": 1.0, "fragility_theta": 2.0, "fragility_beta": 0.6},
    ]
    rows = []
    for a in assets:
        hz = vuln_mod.apply_hazard(
            float(a.get("damage", 0.0)), float(a.get("hazard_intensity", 0.0)),
            float(a.get("fragility_theta", 1.0)), float(a.get("fragility_beta", 0.5)))
        rows.append({"id": a.get("id"), "damage_before": hz["damage_before"],
                     "damage_after": hz["damage_after"],
                     "activity_flag": hz["activity_flag_after"]})
    queue = vuln_mod.repair_queue(assets, int(vp.get("crews", 2)))
    return {"assets": rows, "repair_queue": queue,
            "note": "VUL-lite: INV-18 monotone damage, U parameters."}


def _analysis_economy(scenario, run, params):
    """ECO-lite: IO Leontief inverse + un-operability (INV-19 rho<1)."""
    import economy as eco_mod
    ep = params.get("economy", {}) if isinstance(params.get("economy"), dict) else {}
    a_coeff = ep.get("a_coeff")
    if not (isinstance(a_coeff, list) and a_coeff):
        a_coeff = [[0.2, 0.1, 0.0], [0.1, 0.2, 0.1], [0.0, 0.1, 0.2]]
    demand = ep.get("final_demand") or [10.0] * len(a_coeff)
    base = eco_mod.io_diim(a_coeff, demand)
    shocked = None
    shock_d = ep.get("shocked_demand")
    if isinstance(shock_d, list) and len(shock_d) == len(demand):
        shocked = eco_mod.shock_propagation(a_coeff, demand, shock_d)
    sectors = ep.get("sectors") or ["agri", "ind", "serv"]
    sl = ep.get("service_level") or {s: 1.0 for s in sectors[:len(a_coeff)]}
    unop = eco_mod.unoperability(sectors[:len(a_coeff)], sl)
    return {"io_diim": base, "shock_propagation": shocked,
            "unoperability": unop,
            "note": "ECO-lite: Leontief IO, INV-19 spectral check; U."}


def _analysis_supply(scenario, run, params):
    """SUP-lite: inventory conservation + rationing (INV-16)."""
    import supply as sup_mod
    sp = params.get("supply", {}) if isinstance(params.get("supply"), dict) else {}
    nodes = sp.get("nodes") if isinstance(sp.get("nodes"), list) else [
        {"id": "market_a", "stock": 50.0, "inflow": 20.0,
         "demand": 30.0, "capacity": 200.0},
        {"id": "market_b", "stock": 10.0, "inflow": 5.0,
         "demand": 15.0, "capacity": 100.0},
    ]
    steps = int(sp.get("steps", 6))
    rows = []
    for nd in nodes:
        traj = sup_mod.fill_rate_series(
            float(nd.get("stock", 0.0)), float(nd.get("inflow", 0.0)),
            float(nd.get("demand", 0.0)), float(nd.get("capacity", 100.0)),
            steps)
        rows.append({"id": nd.get("id"), "mean_fill_rate": traj["mean_fill_rate"],
                     "final_stock": traj["final_stock"]})
    demands = [float(n.get("demand", 0.0)) for n in nodes]
    ration = sup_mod.rationing_allocate(
        float(sp.get("scarce_stock", sum(demands) * 0.5)), demands,
        sp.get("priorities"))
    return {"nodes": rows, "rationing": ration,
            "note": "SUP-lite: INV-16 conservation, U flows."}


def _analysis_emergency(scenario, run, params):
    """EMG-lite: response coverage, evacuation, shelter allocation."""
    import emergency as emg_mod
    ep = params.get("emergency", {}) if isinstance(params.get("emergency"), dict) else {}
    requests = ep.get("requests") if isinstance(ep.get("requests"), list) else [
        {"id": "r1", "travel_min": 8}, {"id": "r2", "travel_min": 25},
        {"id": "r3", "travel_min": 45}, {"id": "r4", "travel_min": 60},
    ]
    cov = emg_mod.response_coverage(
        requests, int(ep.get("responders", 2)),
        float(ep.get("service_time_min", 15)),
        float(ep.get("threshold_min", 90)))
    evac = emg_mod.evacuation_capacity(
        ep.get("exits") if isinstance(ep.get("exits"), list) else [
            {"id": "main_gate", "width_m": 6.0},
            {"id": "side_gate", "width_m": 3.0}],
        int(ep.get("population", 2000)))
    shelter = emg_mod.shelter_allocation(
        ep.get("displaced") if isinstance(ep.get("displaced"), list) else [
            {"id": "zone_n", "count": 800, "priority": 2},
            {"id": "zone_s", "count": 600, "priority": 1}],
        ep.get("shelters") if isinstance(ep.get("shelters"), list) else [
            {"id": "school_1", "capacity": 500, "distance_km": 1.5},
            {"id": "hall_2", "capacity": 700, "distance_km": 3.0}])
    return {"response_coverage": cov, "evacuation": evac,
            "shelter_allocation": shelter,
            "note": "EMG-lite: deterministic FIFO approx; U."}


def _analysis_telecom(scenario, run, params):
    """TEL-lite: Erlang-B coverage x (1-blocking) + battery autonomy."""
    import telecom as tel_mod
    tp = params.get("telecom", {}) if isinstance(params.get("telecom"), dict) else {}
    batt = tel_mod.battery_backup(
        float(tp.get("battery_wh", 300.0)), float(tp.get("load_w", 100.0)),
        float(tp.get("elapsed_min", 60.0)),
        float(tp.get("damage_flag", 1.0)))
    site = tel_mod.site_service_level(
        float(tp.get("coverage_fraction", 0.95)),
        float(tp.get("offered_erlangs", 4.0)),
        int(tp.get("channels", 6)), battery=batt,
        damage_flag=float(tp.get("damage_flag", 1.0)))
    return {"battery": batt, "site": site,
            "note": "TEL-lite: phi = coverage*(1-B)*power; U."}


def _analysis_health(scenario, run, params):
    """HLT-lite: admission rate + SIR epidemic trajectory."""
    import health as hlt_mod
    hp = params.get("health", {}) if isinstance(params.get("health"), dict) else {}
    adm = hlt_mod.admission_rate(
        float(hp.get("arrivals_per_hour", 25.0)), int(hp.get("beds", 10)),
        float(hp.get("service_hours_per_case", 2.0)))
    epi = None
    if hp.get("epidemic"):
        e = hp["epidemic"]
        epi = hlt_mod.epidemic_trajectory(
            float(e.get("s0", 0.99)), float(e.get("i0", 0.01)),
            float(e.get("r0", 0.0)), float(e.get("beta", 0.4)),
            float(e.get("gamma", 0.1)), int(e.get("days", 60)))
    return {"admission": adm, "epidemic": epi,
            "note": "HLT-lite: fluid-approx admission + deterministic SIR; U."}


def _analysis_stresspack(scenario, run, params):
    """STR-lite: extreme quantile, compound event, reverse stress."""
    import stresspack as str_mod
    sp = params.get("stresspack", {}) if isinstance(params.get("stresspack"), dict) else {}
    quant = str_mod.extreme_quantile(
        float(sp.get("mean", 100.0)), float(sp.get("sigma", 20.0)),
        float(sp.get("return_period_years", 100.0)))
    compound = str_mod.compound_event(
        float(sp.get("intensity_a", 2.0)), float(sp.get("intensity_b", 1.0)),
        float(sp.get("rho", 0.5)))
    rs = None
    if sp.get("reverse_stress"):
        rs_cfg = sp["reverse_stress"]
        rs = str_mod.reverse_stress(
            lambda x: x * float(rs_cfg.get("slope", 2.0)),
            float(rs_cfg.get("threshold", 10.0)),
            float(rs_cfg.get("x_lo", 0.0)), float(rs_cfg.get("x_hi", 20.0)))
    scen = str_mod.stress_scenario(
        str(sp.get("name", "default_stress")),
        sp.get("intensities") if isinstance(sp.get("intensities"), dict)
        else {"rain": 1.5, "wind": 1.2}, seed=sp.get("seed"))
    return {"extreme_quantile": quant, "compound_event": compound,
            "reverse_stress": rs, "scenario": scen,
            "note": "STR-lite: STRESS scenarios not forecasts (ADR-047); U."}


def _analysis_bandit(scenario, run, params):
    """LinUCB contextual bandit demo episode (§14 control/AI)."""
    import bandit as bandit_mod
    bp = params.get("bandit", {}) if isinstance(params.get("bandit"), dict) else {}
    n_arms = int(bp.get("n_arms", 3))
    dim = int(bp.get("dim", 2))
    n_steps = int(bp.get("n_steps", 60))
    seed = int(bp.get("seed", 0))
    import random
    rng = random.Random(seed)
    # synthetic: arm reward = x . theta_arm + noise; theta unknown to bandit
    thetas = bp.get("thetas") or [[1.0, 0.0], [0.0, 1.0], [0.5, 0.5]][:n_arms]
    thetas = [list(map(float, t))[:dim] for t in thetas]
    while len(thetas) < n_arms:
        thetas.append([0.0] * dim)

    def ctx(t):
        return [rng.gauss(0, 1) for _ in range(dim)]

    def rew(arm, x):
        th = thetas[arm] if arm < len(thetas) else [0.0] * dim
        return sum(th[i] * x[i] for i in range(dim)) + rng.gauss(0, 0.1)

    b = bandit_mod.LinUCB(n_arms, dim, alpha=float(bp.get("alpha", 1.0)))
    return bandit_mod.run_bandit_episode(b, ctx, rew, n_steps, seed=seed)


def _analysis_conformal(scenario, run, params):
    """Split conformal + ACI stream (§14.8/§15)."""
    import conformal as conf_mod
    cp = params.get("conformal", {}) if isinstance(params.get("conformal"), dict) else {}
    n_cal = int(cp.get("n_calibration", 40))
    n_test = int(cp.get("n_test", 60))
    alpha = float(cp.get("alpha", 0.1))
    import random
    rng = random.Random(int(cp.get("seed", 1)))
    # synthetic: yhat ~ N(y, 1); scores |y - yhat|
    scores, intervals, truths = [], [], []
    for _ in range(n_cal):
        y = rng.gauss(0, 1)
        scores.append(abs(y - (y + rng.gauss(0, 0.5))))
    fit = conf_mod.fit_conformal(scores, alpha)
    for _ in range(n_test):
        y = rng.gauss(0, 1)
        yh = y + rng.gauss(0, 0.5)
        lo, hi = conf_mod.predict_interval(yh, fit["q_hat"])
        intervals.append((lo, hi))
        truths.append(y)
    cov = conf_mod.evaluate_coverage(intervals, truths)
    aci = None
    if cp.get("aci"):
        yhat_s = [rng.gauss(0, 1) + rng.gauss(0, 0.5) for _ in range(50)]
        truth_s = [v - rng.gauss(0, 0.5) for v in yhat_s]
        aci = conf_mod.aci_trajectory(yhat_s, [fit["q_hat"]] * len(yhat_s),
                                      truth_s, alpha0=alpha)
    return {"fit": fit, "coverage": cov, "aci": aci,
            "note": "Conformal intervals distribution-free under exchangeability; ACI for shift. U."}


def _analysis_mpc(scenario, run, params):
    """Pump MPC receding-horizon demo on synthetic depths (§11.4)."""
    import mpc as mpc_mod
    mp = params.get("mpc", {}) if isinstance(params.get("mpc"), dict) else {}
    n_cells = int(mp.get("n_cells", 3))
    dt = float(mp.get("dt", 60.0))
    depths = mp.get("depths") or [0.2, 0.5, 0.1]
    depths = [float(d) for d in depths[:n_cells]]
    while len(depths) < n_cells:
        depths.append(0.2)
    areas = [float(a) for a in (mp.get("areas") or [500.0] * n_cells)][:n_cells]
    while len(areas) < n_cells:
        areas.append(500.0)
    inflow = float(mp.get("inflow", 0.05))
    n_steps = int(mp.get("steps", 6))
    inflows_schedule = [[inflow] * n_cells for _ in range(n_steps)]
    capacity = float(mp.get("pump_capacity", 0.08))
    res = mpc_mod.mpc_receding_horizon(
        depths, inflows_schedule, areas, capacity, dt,
        horizon=int(mp.get("horizon", 4)),
        n_controlled=int(mp.get("n_controlled", 1)),
    )
    return res


def _analysis_waterquality(scenario, run, params):
    """Streeter-Phelps DO sag + critical time (§7.8)."""
    import waterquality as wq_mod
    wp = params.get("waterquality", {}) if isinstance(params.get("waterquality"), dict) else {}
    L0 = float(wp.get("L0", 20.0))
    K1 = float(wp.get("K1", 0.35))
    K2 = float(wp.get("K2", 0.7))
    D0 = float(wp.get("D0", 0.0))
    tc = wq_mod.critical_time(L0, K1, K2, D0)
    Dc = wq_mod.streeter_phelps(tc, L0, K1, K2, D0) if tc is not None else None
    series = [
        {"day": d, "deficit_mg_l": wq_mod.streeter_phelps(d, L0, K1, K2, D0)}
        for d in [x / 4 for x in range(0, 25)]
    ]
    return {"critical_time_days": tc, "max_deficit_mg_l": Dc,
            "series": series,
            "note": "Streeter-Phelps first-order BOD/DO; U coefficients."}


def _analysis_monitoring(scenario, run, params):
    """MON-lite: OOD/NIS/CUSUM/early-warning on synthetic streams (§15)."""
    import random
    import monitoring as mon_mod
    mp = params.get("monitoring", {}) if isinstance(params.get("monitoring"), dict) else {}
    rng = random.Random(int(mp.get("seed", 7)))
    n_ref = int(mp.get("n_reference", 60))
    dim = int(mp.get("dim", 3))
    # synthetic Gaussian reference cloud
    ref = [[rng.gauss(0, 1) for _ in range(dim)] for _ in range(n_ref)]
    obs = mp.get("observation")
    if not (isinstance(obs, list) and len(obs) == dim):
        obs = [rng.gauss(0, 1) for _ in range(dim)]
    ood = mon_mod.mahalanobis_ood(ref, [float(v) for v in obs])
    # scalar stream: baseline then regime shift
    n = int(mp.get("n_steps", 120))
    shift_at = int(mp.get("shift_at", 80))
    stream = [rng.gauss(5.0, 0.5) for _ in range(shift_at)] +              [rng.gauss(6.5, 0.5) for _ in range(n - shift_at)]
    cus = mon_mod.cusum(stream, reference_mean=5.0,
                        slack=float(mp.get("cusum_slack", 0.2)),
                        threshold=float(mp.get("cusum_threshold", 8.0)))
    ew = mon_mod.early_warning(stream, window=int(mp.get("ew_window", 20)))
    return {"ood": ood, "cusum": {"alarm_index": cus["alarm_index"],
                                 "final": cus["final"]},
            "early_warning": ew,
            "note": "Monitoring-lite: Gaussian reference, synthetic streams; U."}


_MODULE_FUNCS = {
    "invariants": lambda scenario, run, params: _analysis_invariants(run),
    "demand": lambda scenario, run, params: _analysis_demand(params),
    "assignment": lambda scenario, run, params: _analysis_assignment(scenario, params),
    "signals": lambda scenario, run, params: _analysis_signals(scenario, params),
    "flood2d": lambda scenario, run, params: _analysis_flood2d(scenario, params),
    "resilience": lambda scenario, run, params: _analysis_resilience(run, params),
    "monte_carlo": lambda scenario, run, params: _analysis_monte_carlo(scenario, params),
    "metrics": lambda scenario, run, params: _analysis_metrics(params),
    "nsga2": lambda scenario, run, params: _analysis_nsga2(scenario, params),
    "mms": lambda scenario, run, params: _analysis_mms(params),
    "stackelberg": lambda scenario, run, params: _analysis_stackelberg(scenario, params),
    "sir": lambda scenario, run, params: _analysis_sir(params),
    "coupled_demand": lambda scenario, run, params: _analysis_coupled_demand(scenario, run, params),
    "metro": _analysis_metro,
    "microscopic": _analysis_microscopic,
    "micro_macro": _analysis_micro_macro,
    "multirate": _analysis_multirate,
    "equilibrium": _analysis_equilibrium,
    "chemistry": _analysis_chemistry,
    "assimilation": _analysis_assimilation,
    "shallowwater": _analysis_shallowwater,
    "power_dispatch": _analysis_power_dispatch,
    "liion_battery": _analysis_liion,
    "max_pressure": _analysis_max_pressure,
    "viability2d": _analysis_viability2d,
    "shield": _analysis_shield,
    "multirate_coupled": _analysis_multirate_coupled,
    "shallowwater2d": _analysis_shallowwater2d,
    "identifiability": _analysis_identifiability,
    "flood_assimilation": _analysis_flood_assimilation,
    "safecontrol": _analysis_safecontrol,
    "airquality": _analysis_airquality,
    "pump_lp": _analysis_pump_lp,
    "si": _analysis_si,
    "rgcn": _analysis_rgcn,
    "sectorpack": _analysis_sectorpack,
    "invariant_extras": _analysis_invariant_extras,
    "probe_check": _analysis_probe_check,
    "waternet": _analysis_waternet,
    "hazard": _analysis_hazard,
    "vulnerability": _analysis_vulnerability,
    "economy": _analysis_economy,
    "supply": _analysis_supply,
    "emergency": _analysis_emergency,
    "telecom": _analysis_telecom,
    "health": _analysis_health,
    "stresspack": _analysis_stresspack,
    "bandit": _analysis_bandit,
    "conformal": _analysis_conformal,
    "mpc": _analysis_mpc,
    "waterquality": _analysis_waterquality,
    "monitoring": _analysis_monitoring,
}


def validate_analysis_request(payload: Any) -> dict[str, Any]:
    """Validate the analysis request envelope (scenario + modules + params)."""
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object.")
    allowed = {"scenario", "modules", "params"}
    unknown = set(payload) - allowed
    if unknown:
        raise ValueError(f"Unknown field(s): {', '.join(sorted(unknown))}.")
    if "scenario" not in payload:
        raise ValueError("scenario is required.")
    scenario = validate_request(payload["scenario"])
    modules = payload.get("modules")
    if (
        not isinstance(modules, list)
        or not modules
        or len(modules) > MAX_MODULES
        or any(not isinstance(m, str) or m not in VALID_MODULES for m in modules)
        or len(set(modules)) != len(modules)
    ):
        raise ValueError(
            f"modules must be a non-empty list of unique names from: "
            f"{', '.join(VALID_MODULES)}."
        )
    if scenario.get("micro_link_id") is not None and "multirate_coupled" in modules:
        raise ValueError(
            "micro_link_id cannot be combined with multirate_coupled until the micro state is carried across slow-step checkpoints."
        )
    params = payload.get("params", {})
    if not isinstance(params, dict):
        raise ValueError("params must be a JSON object.")
    try:
        size = len(json.dumps(params).encode("utf-8"))
    except (TypeError, ValueError) as exc:
        raise ValueError("params must be JSON-serializable.") from exc
    if size > MAX_PARAMS_BYTES:
        raise ValueError("params exceeds the 16 KiB limit.")
    return {"scenario": scenario, "modules": list(modules), "params": params}


def run_analysis(payload: Any) -> dict[str, Any]:
    """Run the scenario once, then each requested analysis module."""
    req = validate_analysis_request(payload)
    scenario = req["scenario"]
    params = req["params"]

    run = run_scenario(scenario)
    analyses: dict[str, Any] = {}
    errors: dict[str, str] = {}
    for module in req["modules"]:
        try:
            analyses[module] = _MODULE_FUNCS[module](scenario, run, params)
        except Exception as exc:  # keep one module failure from killing the run
            analyses[module] = {"error": str(exc)}
            errors[module] = str(exc)

    return {
        "run_id": run["baseline"]["run_id"],
        "scenario": scenario,
        "modules_run": req["modules"],
        "module_errors": errors,
        "baseline_metrics": run["baseline"]["metrics"],
        "analyses": analyses,
        "validity": {
            "status": "synthetic_unverified",
            "message": (
                "Analysis modules run on synthetic/unverified parameters; "
                "not calibrated to Hanoi observations."
            ),
        },
    }
