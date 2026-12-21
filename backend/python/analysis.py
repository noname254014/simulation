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
import gated_ctm
import games
import hydrology as hydro_mod
import identifiability
import impact as impact_mod  # noqa: F401 (used indirectly via multirate_coupling)
import invariants
import junction_control
import metro as metro_mod
import metrics as metrics_mod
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
import simulator as sim_mod
import stepgate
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
    "multirate",
    "equilibrium",
    "chemistry",
    "assimilation",
    "shallowwater",
    "power_dispatch",
    "max_pressure",
    "viability2d",
    "shield",
    "multirate_coupled",
    "shallowwater2d",
    "urban_flood2d",
    "identifiability",
    "flood_assimilation",
    "safecontrol",
    "airquality",
    "pump_lp",
    "si",
    "rgcn",
    "sectorpack",
    "invariant_extras",
    "step_gate",
    "junction_control",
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
    return {
        "demands_vph": demands,
        "paths": [{"od": p["od"], "path_index": p["path_index"], "links": p["links"]} for p in paths],
        "results": results,
        "price_of_anarchy": poa,
        "poa_bound_degree4": games.poa_bound(4),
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
    )
    out["series"] = out["series"][:: max(1, len(out["series"]) // 30)]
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
        t_end=float(sp.get("t_end", 10.0)),
        cfl=float(sp.get("cfl", 0.4)),
        sample_every=int(sp.get("sample_every", 25)),
    )


def _analysis_urban_flood2d(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    """Run the terrain-aware 2-D flood core independently of Flood-lite.

    Scenario rainfall/CN/duration provide defaults; a DEM and hydraulic
    parameters must be explicitly supplied for a geophysical interpretation.
    """
    from urban_flood2d import simulate_urban_flood_2d

    fp = params.get("urban_flood2d", {}) if isinstance(params.get("urban_flood2d"), dict) else {}
    t_end_s = float(fp.get("t_end_s", scenario["duration_minutes"] * 60.0))
    rainfall_series = fp.get("rainfall_time_series_mm_per_hour")
    if rainfall_series is None and scenario["rainfall_profile"] == "idf_alternating_block":
        expected_duration_s = scenario["duration_minutes"] * 60.0
        if not math.isclose(t_end_s, expected_duration_s, rel_tol=0.0, abs_tol=1e-8):
            raise ValueError("IDF urban_flood2d requires t_end_s to match scenario duration_minutes × 60.")
        idf = scenario["idf_parameters"]
        rainfall_depths_mm_per_minute = hydro_mod.alternating_block_storm(
            a=float(idf["a"]),
            b=float(idf["b"]),
            c=float(idf["c"]),
            total_minutes=scenario["duration_minutes"],
            block_minutes=int(idf["block_minutes"]),
        )
        # alternating_block_storm returns rainfall depth per minute; convert
        # to the piecewise-constant intensity consumed by the SWE substeps.
        rainfall_series = [depth_mm * 60.0 for depth_mm in rainfall_depths_mm_per_minute]
    return simulate_urban_flood_2d(
        nx=int(fp.get("nx", 24)),
        ny=int(fp.get("ny", 24)),
        dx_m=float(fp.get("dx_m", 30.0)),
        dy_m=float(fp.get("dy_m", 30.0)),
        bed_elevation_m=fp.get("bed_elevation_m", 0.0),
        initial_depth_m=fp.get("initial_depth_m", 0.0),
        rainfall_mm_per_hour=fp.get(
            "rainfall_mm_per_hour",
            0.0 if rainfall_series is not None else scenario["rainfall_intensity_mm_per_hour"],
        ),
        rainfall_time_series_mm_per_hour=rainfall_series,
        curve_number=fp.get("curve_number", scenario["curve_number"]),
        manning_n=fp.get("manning_n", 0.03),
        drainage_capacity_m3_s=fp.get("drainage_capacity_m3_s", 0.0),
        drainage_pipes=fp.get("drainage_pipes"),
        post_rain_infiltration_mm_per_hour=fp.get("post_rain_infiltration_mm_per_hour", 0.0),
        pump_stations=fp.get("pump_stations"),
        t_end_s=t_end_s,
        cfl=float(fp.get("cfl", 0.7)),
        method=str(fp.get("method", "local_inertial")),
        wet_depth_m=float(fp.get("wet_depth_m", 1.0e-3)),
        min_slope=float(fp.get("min_slope", 1.0e-4)),
        sample_every_steps=int(fp.get("sample_every_steps", 10)),
        max_steps=int(fp.get("max_steps", 200_000)),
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


def _thin(rows: list[Any], limit: int = 60) -> list[Any]:
    return rows if len(rows) <= limit else rows[:: math.ceil(len(rows) / limit)] + [rows[-1]]


def _analysis_step_gate(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    """MOD-VAL (02 §2.6, §13): CTM thật chạy qua cổng chấp nhận bước INV-01/02/04/06/07/09 với rollback R1/R2.

    `base_m` = số bước con trên mỗi bước đồng bộ 60 s (mặc định 12 ⇒ Δt' = 5 s, khớp run gốc). Chọn `base_m` quá
    nhỏ (ví dụ 5 ⇒ Δt' = 12 s, CFL = 1.11) cho thấy INV-02 đỏ và R1 nhân đôi m. Không ghép ngập → giao thông.
    """
    sp = params.get("step_gate", {}) if isinstance(params.get("step_gate"), dict) else {}
    per = 60 // sim_mod.STEP_SECONDS
    base_m = int(sp.get("base_m", per))
    if not 1 <= base_m <= 120:
        raise ValueError("step_gate.base_m phải thuộc [1, 120].")
    cells = sim_mod._build_cells()
    topology = sim_mod._network_ctm_topology(cells)
    rate = gated_ctm.keyed_rate_fn(scenario["demand_pcu_per_hour"], scenario["seed"])
    closed = scenario.get("closed_link_id")
    schedules_fn = None
    if closed is not None:
        open_row = [not (bool(c["is_link_entry"]) and sim_mod._LINKS[int(c["link_index"])]["id"] == closed) for c in cells]
        schedules_fn = lambda k, m, dt: {"receiving_enabled_schedule": [open_row] * m}  # noqa: E731
    n_steps = int(scenario["duration_minutes"])
    res = gated_ctm.run_gated_ctm(topology, rate, n_steps, base_m=base_m, schedules_fn=schedules_fn)

    vf_max = max(float(c["free_speed"]) for c in cells)
    out: dict[str, Any] = {
        "status": res["status"], "error_code": res["error_code"], "steps_committed": res["steps_committed"],
        "sync_step_s": res["sync_step_s"], "substeps": res["substeps"],
        "substep_plan_spec_2_6": stepgate.ctm_substep_plan(60.0, sim_mod.CELL_LENGTH_M, vf_max),
        "r1_sequence": stepgate.r1_substep_sequence(60.0, res["substeps"]["base_m"]),
        "final": {k: v for k, v in res["final"].items() if k != "counts"},
        "series": _thin(res["series"]), "manifest": res["manifest"], "events": res["events"][:20],
        "events_truncated": res["events_truncated"] or len(res["events"]) > 20, "ewma": res["ewma"],
        "note": res["note"],
    }
    base_series = run["baseline"]["series"]
    comparable = base_m == per and not scenario.get("couple_flood_to_traffic") and res["status"] == "completed"
    out["baseline_check"] = {
        "comparable": comparable,
        "vehicles_abs_diff": abs(res["final"]["vehicles_in_network"] - base_series[-1]["vehicles_in_network"])
        if comparable else None,
        "origin_queue_abs_diff": abs(res["final"]["origin_queue_pcu"] - base_series[-1]["origin_queue_pcu"])
        if comparable else None,
        "note": "Khớp tới sai số làm tròn khi base_m = 12 và không ghép ngập; couple_flood_to_traffic bị bỏ qua.",
    }
    if bool(sp.get("convergence", True)) and res["status"] == "completed":
        fine = gated_ctm.run_gated_ctm(topology, rate, n_steps, base_m=res["substeps"]["max_m_used"] * 2,
                                       schedules_fn=schedules_fn)
        if fine["status"] == "completed":
            q = lambda r_: math.fsum(p["vehicles_in_network"] for p in r_["series"]) / max(1, len(r_["series"]))  # noqa: E731
            q_h, q_h2 = q(res), q(fine)
            e_trf = stepgate.richardson_error(q_h, q_h2, p=1) if q_h2 else None
            inv3 = stepgate.inv03_error_bound({"TRF": e_trf}, {"TRF": "richardson"})
            out["convergence_offline"] = {
                "qoi": "mean_vehicles_in_network", "q_h": q_h, "q_h_half": q_h2, "E_TRF_richardson_p1": e_trf,
                "inv03": inv3.as_dict(),
                "note": "Chỉ TRF có ước lượng ngoại tuyến; HYD/PWR/POP/ghép chưa có ⇒ KHÔNG tuyên bố E < 5 %.",
            }
    out["validity"] = ("synthetic network; tolerances DAT-PRM-13 are U; green invariants are necessary, not sufficient "
                       "(02 §13.5).")
    return out


_DEMO_PTT_PATHS = [
    {"edges": ["a1", "a2", "a4"], "flow": 30.0},
    {"edges": ["a1", "a3", "a4"], "flow": 10.0},
    {"edges": ["a1"], "flow": 5.0},
]


def _analysis_junction_control(scenario: dict[str, Any], run: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    """§3.4.2–3.4.3: điều khiển nút (none/stop/signal average|explicit) và nạp luồng theo tuyến (PTT)."""
    jp = params.get("junction_control", {}) if isinstance(params.get("junction_control"), dict) else {}
    n_cycles = int(jp.get("n_cycles", 10))
    if not 1 <= n_cycles <= 60:
        raise ValueError("junction_control.n_cycles phải thuộc [1, 60].")
    cmp_ = junction_control.run_signal_comparison(
        cycle_s=float(jp.get("cycle_s", 90.0)), green_s=float(jp.get("green_s", 27.0)), n_cycles=n_cycles,
        kappa_stop=float(jp.get("kappa_stop", junction_control.KAPPA_STOP_DEFAULT)))
    paths = jp.get("paths") or _DEMO_PTT_PATHS
    if not isinstance(paths, list) or len(paths) > 50:
        raise ValueError("junction_control.paths phải là danh sách ≤ 50 tuyến.")
    ptt = junction_control.path_to_turning(paths)
    return {
        "signal_comparison": cmp_, "ptt": junction_control.ptt_to_json(ptt),
        "gamma_example_explicit_25_30": junction_control.green_fraction_explicit(90.0, 27.0, 25.0, 5.0),
        "note": "average cho năng lực trung bình g/C đúng nhưng không có pha/offset; explicit cần cho làn sóng xanh.",
        "validity": "synthetic corridor and demo paths; parameters U.",
    }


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
    "multirate": _analysis_multirate,
    "equilibrium": _analysis_equilibrium,
    "chemistry": _analysis_chemistry,
    "assimilation": _analysis_assimilation,
    "shallowwater": _analysis_shallowwater,
    "power_dispatch": _analysis_power_dispatch,
    "max_pressure": _analysis_max_pressure,
    "viability2d": _analysis_viability2d,
    "shield": _analysis_shield,
    "multirate_coupled": _analysis_multirate_coupled,
    "shallowwater2d": _analysis_shallowwater2d,
    "urban_flood2d": _analysis_urban_flood2d,
    "identifiability": _analysis_identifiability,
    "flood_assimilation": _analysis_flood_assimilation,
    "safecontrol": _analysis_safecontrol,
    "airquality": _analysis_airquality,
    "pump_lp": _analysis_pump_lp,
    "si": _analysis_si,
    "rgcn": _analysis_rgcn,
    "sectorpack": _analysis_sectorpack,
    "invariant_extras": _analysis_invariant_extras,
    "step_gate": _analysis_step_gate,
    "junction_control": _analysis_junction_control,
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
