"""MOD-OPT: receding-horizon control (DOC-02 section 11.4).

Two controllers share one rule: **the controller proposes, the plant disposes, and every volume is on the books.**

* ``mpc_control`` -- brute-force MPC for pump actions on a set of storage cells.  It optimises a *sequence*
  u_0..u_{N-1} (not one constant action), charges the soft depth constraint at **every** step of the horizon plus a
  terminal cost, takes forecast inflows per step, and returns only u_0 (receding horizon).  The search space is
  enumerated, so it is refused (``ValueError``) when it exceeds ``max_candidates`` instead of being truncated silently.
* ``solve_pump_lp`` / ``closed_loop_pump_mpc`` -- the aggregated-storage pump LP of section 11.4 as an MPC: soft upper
  bound and soft terminal constraint with penalised slack (so the LP is always feasible), re-solve every step, apply
  u_0, FALLBACK = shifted previous plan or the baseline threshold rule when the solver fails or times out, and a plant
  run with the *true* inflow (a plan made on a surrogate must be re-run in the real object before any benefit is claimed).

``simulate_depths`` no longer repairs the state silently: a pump can only extract the water that exists, that limit is
reported (``unmet_pump_m3``) and the volume balance of every cell is closed exactly (INV-08 style ledger).
Status label: T (algorithm) / U (parameters); the surrogate is a linear storage, not the full hydraulic model.
"""

from __future__ import annotations

import itertools
import math
from typing import Any, Callable, Sequence

_BALANCE_TOL = 1e-9


# --------------------------------------------------------------------------- storage dynamics with a volume ledger
def simulate_storage(
    depths: Sequence[float],
    inflows: Sequence[float] | Sequence[Sequence[float]],
    areas: Sequence[float],
    actions: Sequence[float] | Sequence[Sequence[float]],
    dt: float,
    steps: int,
) -> dict[str, Any]:
    """Roll n independent storage cells forward and keep the books.

    ``inflows`` / ``actions`` are m3/s: either one value per cell (held for all steps) or one list per step.
    Per step and cell: avail = A d + I dt;  pumped = min(q dt, avail);  d+ = (avail - pumped)/A.
    The pump cannot extract water that is not there; the shortfall is reported, never hidden:
    ``unmet_pump_m3[k][i] = q dt - pumped`` and the balance A (d_N - d_0) = sum (I dt - pumped) holds to round-off.
    """
    n = len(depths)
    if not (n > 0 and dt > 0 and steps >= 0 and math.isfinite(dt)):
        raise ValueError("need cells, dt > 0 and steps >= 0.")
    if len(areas) != n or any(not (a > 0 and math.isfinite(a)) for a in areas):
        raise ValueError("inconsistent dimensions or non-positive area.")
    if any(d < 0 or not math.isfinite(d) for d in depths):
        raise ValueError("initial depths must be finite and non-negative.")

    def per_step(series: Sequence[Any], name: str) -> list[list[float]]:
        if len(series) == n and all(not isinstance(v, (list, tuple)) for v in series):
            return [[float(v) for v in series] for _ in range(steps)]
        if len(series) != steps or any(len(row) != n for row in series):
            raise ValueError(f"{name}: inconsistent dimensions (per-cell list or steps x cells).")
        return [[float(v) for v in row] for row in series]

    infl, act = per_step(inflows, "inflows"), per_step(actions, "actions")
    if any(v < 0 or not math.isfinite(v) for row in infl + act for v in row):
        raise ValueError("inflows and pump flows must be finite and non-negative.")
    d = [float(x) for x in depths]
    traj, pumped_all, unmet_all = [list(d)], [], []
    for k in range(steps):
        new_d, pumped_k, unmet_k = [], [], []
        for i in range(n):
            avail = areas[i] * d[i] + infl[k][i] * dt
            want = act[k][i] * dt
            pumped = min(want, avail)
            new_d.append((avail - pumped) / areas[i])
            pumped_k.append(pumped)
            unmet_k.append(want - pumped)
        d = new_d  # pumped <= avail  =>  avail - pumped >= 0 exactly: no repair of the state is needed or made
        traj.append(list(d))
        pumped_all.append(pumped_k)
        unmet_all.append(unmet_k)
    residual = [
        areas[i] * (traj[-1][i] - traj[0][i])
        - math.fsum(infl[k][i] * dt - pumped_all[k][i] for k in range(steps))
        for i in range(n)
    ]
    return {"trajectory": traj, "pumped_m3": pumped_all, "unmet_pump_m3": unmet_all, "balance_residual_m3": residual}


def simulate_depths(
    depths: list[float],
    inflows: list[float],  # per-cell inflow m^3/s, len = n_cells
    areas: list[float],  # m^2
    actions: list[float],  # pump flow per cell (m^3/s), already includes on/off
    dt: float,
    steps: int,
) -> list[list[float]]:
    """Roll forward depths; returns the trajectory including the initial state (see ``simulate_storage`` for the ledger)."""
    if not (len(depths) == len(inflows) == len(areas) == len(actions)):
        raise ValueError("inconsistent dimensions")
    return simulate_storage(depths, inflows, areas, actions, dt, steps)["trajectory"]


# --------------------------------------------------------------------------- brute-force MPC on storage cells
def mpc_control(
    depths: list[float],
    inflows: list[float],
    areas: list[float],
    pump_capacity: float,  # m^3/s max per controlled cell
    dt: float,
    horizon: int = 6,
    n_controlled: int = 1,
    action_levels: tuple[float, ...] = (0.0, 1.0),
    max_depth: float = 1.0,
    *,
    forecast_inflows: Sequence[Sequence[float]] | None = None,
    pump_cost_per_m3: float = 0.0,
    violation_penalty: float = 1e6,
    terminal_weight: float = 1.0,
    max_candidates: int = 50_000,
) -> dict[str, Any]:
    """One receding-horizon step: optimise the whole sequence u_{0:N-1}, return u_0 (section 11.4).

    cost = sum_k [ pump_cost q_k dt + violation_penalty * sum_i max(0, d_{k,i} - max_depth)^2 A_i ]   (soft constraint, EVERY step)
           + terminal_weight * sum_i d_{N,i} A_i                                                    (terminal stored volume)
    ``forecast_inflows[k]`` is the per-cell inflow forecast for step k (defaults to ``inflows`` held constant).
    Candidates are enumerated in lexicographic order of ``action_levels``; the first minimum wins (deterministic).
    ``feasible`` is True iff the chosen plan keeps every depth <= max_depth over the horizon; otherwise the soft constraint
    is active and the violation is reported (recursive feasibility is not guaranteed without a terminal set).
    """
    n = len(depths)
    if not 1 <= n_controlled <= n:
        raise ValueError("n_controlled must lie in 1..n_cells")
    if horizon < 1 or not action_levels or any(not 0.0 <= lv <= 1.0 for lv in action_levels):
        raise ValueError("horizon >= 1 and action_levels in [0, 1] required.")
    if min(pump_cost_per_m3, violation_penalty, terminal_weight) < 0 or not (max_depth > 0 and pump_capacity >= 0):
        raise ValueError("weights must be non-negative, max_depth > 0, pump_capacity >= 0.")
    n_candidates = len(action_levels) ** (n_controlled * horizon)
    if n_candidates > max_candidates:
        raise ValueError(
            f"{n_candidates} candidate plans exceed max_candidates={max_candidates}: reduce horizon/levels or use the LP "
            "(solve_pump_lp); the search is never truncated silently."
        )
    forecast = [list(inflows) for _ in range(horizon)] if forecast_inflows is None else [list(r) for r in forecast_inflows]
    if len(forecast) != horizon or any(len(r) != n for r in forecast):
        raise ValueError("forecast_inflows must be horizon x n_cells.")
    best: tuple[float, list[list[float]], dict[str, Any], float] | None = None
    for combo in itertools.product(action_levels, repeat=n_controlled * horizon):
        plan = [[0.0] * n for _ in range(horizon)]
        for k in range(horizon):
            for i in range(n_controlled):
                plan[k][i] = combo[k * n_controlled + i] * pump_capacity
        sim = simulate_storage(depths, forecast, areas, plan, dt, horizon)
        traj = sim["trajectory"]
        excess = [max(0.0, traj[k][i] - max_depth) for k in range(1, horizon + 1) for i in range(n)]
        cost = math.fsum(
            pump_cost_per_m3 * math.fsum(sim["pumped_m3"][k]) for k in range(horizon)
        )
        cost += violation_penalty * math.fsum(
            max(0.0, traj[k][i] - max_depth) ** 2 * areas[i] for k in range(1, horizon + 1) for i in range(n)
        )
        cost += terminal_weight * math.fsum(traj[-1][i] * areas[i] for i in range(n))
        if best is None or cost < best[0]:
            best = (cost, plan, sim, max(excess))
    assert best is not None
    cost, plan, sim, worst = best
    return {
        "actions": plan[0],
        "plan": plan,
        "predicted_final_depths": sim["trajectory"][-1],
        "predicted_trajectory": sim["trajectory"],
        "objective": cost,
        "feasible": worst <= 1e-12,
        "max_depth_violation_m": worst,
        "n_candidates": n_candidates,
        "note": "Brute-force MPC over the action sequence; only u_0 is applied (receding horizon); surrogate must be re-run "
        "in the real hydraulic model before claiming a benefit (section 11.4). U.",
    }


# --------------------------------------------------------------------------- aggregated-storage pump LP as MPC
def solve_pump_lp(
    inflow_m3s: Sequence[float],
    cost_per_m3: Sequence[float],
    dt_s: float,
    v0_m3: float,
    vmax_m3: float,
    vtarget_m3: float,
    qmax_m3s: float,
    *,
    slack_penalty_max: float | None = None,
    slack_penalty_target: float | None = None,
    t_solve_s: float = 1.0,
) -> dict[str, Any]:
    """Section 11.4 LP with soft V_max and soft terminal constraints.

    min sum_t c_t q_t dt + lam_max sum_t s_t + lam_tgt s_N
    s.t. 0 <= V_t,   V_t - s_t <= V_max,   V_{N-1} - s_N <= V_target,   0 <= q_t <= q_max,   s >= 0,
         V_t = V_0 + dt sum_{s<=t} (I_s - q_s).
    Default penalties: 1000 max(c) per m3 above V_max (a flood) and 10 max(c) per m3 above the target, so the slack is zero
    whenever the hard problem (the golden example of the document) is feasible.  Never raises on infeasibility of the hard
    problem: that is exactly what the slack reports.  ``status`` is "optimal" or the solver message (=> caller falls back).
    """
    import numpy as np
    from scipy.optimize import linprog

    n = len(inflow_m3s)
    if n == 0 or len(cost_per_m3) != n:
        raise ValueError("inflow and cost arrays must be non-empty and equal length.")
    if not (dt_s > 0 and qmax_m3s >= 0 and vmax_m3 > 0 and 0 <= v0_m3 and 0 <= vtarget_m3 and t_solve_s > 0):
        raise ValueError("invalid LP parameters.")
    if any(i < 0 or not math.isfinite(i) for i in inflow_m3s) or any(c < 0 or not math.isfinite(c) for c in cost_per_m3):
        raise ValueError("inflows and tariffs must be finite and non-negative.")
    cmax = max(max(cost_per_m3), 1e-12)
    lam_max = 1000.0 * cmax if slack_penalty_max is None else slack_penalty_max
    lam_tgt = 10.0 * cmax if slack_penalty_target is None else slack_penalty_target
    cum_i = np.cumsum(np.asarray(inflow_m3s, dtype=float)) * dt_s
    nv = 2 * n + 1  # q_0..q_{n-1}, s_0..s_{n-1}, s_N
    c = np.zeros(nv)
    c[:n] = np.asarray(cost_per_m3, dtype=float) * dt_s
    c[n : 2 * n] = lam_max
    c[2 * n] = lam_tgt
    rows, rhs = [], []
    for t in range(n):
        base = v0_m3 + cum_i[t]
        lower = np.zeros(nv)
        lower[: t + 1] = dt_s  # V_t >= 0  <=>  dt cumq_t <= base
        rows.append(lower)
        rhs.append(base)
        upper = np.zeros(nv)
        upper[: t + 1] = -dt_s  # V_t - s_t <= V_max
        upper[n + t] = -1.0
        rows.append(upper)
        rhs.append(vmax_m3 - base)
    term = np.zeros(nv)
    term[:n] = -dt_s
    term[2 * n] = -1.0
    rows.append(term)
    rhs.append(vtarget_m3 - (v0_m3 + cum_i[-1]))
    bounds = [(0.0, qmax_m3s)] * n + [(0.0, None)] * (n + 1)
    res = linprog(c, A_ub=np.array(rows), b_ub=np.array(rhs), bounds=bounds, method="highs",
                  options={"time_limit": float(t_solve_s)})
    if res.status != 0:
        return {"status": f"failed:{res.status}:{res.message}"}
    q = [float(v) for v in res.x[:n]]
    vols, v = [], v0_m3
    for t in range(n):
        v += (inflow_m3s[t] - q[t]) * dt_s
        vols.append(v)
    slack_max = [float(s) for s in res.x[n : 2 * n]]
    slack_target = float(res.x[2 * n])
    tol = 1e-7 * max(1.0, vmax_m3)
    return {
        "status": "optimal",
        "pump_m3s": q,
        "volumes_m3": vols,
        "cost": math.fsum(cost_per_m3[t] * q[t] * dt_s for t in range(n)),
        "objective": float(res.fun),
        "slack_vmax_m3": slack_max,
        "slack_target_m3": slack_target,
        "hard_feasible": max(slack_max, default=0.0) <= tol and slack_target <= tol,
    }


def baseline_threshold_rule(v_m3: float, vmax_m3: float, qmax_m3s: float, threshold_frac: float = 0.8) -> float:
    """Baseline rule of section 11.2 / 11.4 fallback: pump at q_max only when V > threshold * V_max."""
    return qmax_m3s if v_m3 > threshold_frac * vmax_m3 else 0.0


def closed_loop_pump_mpc(
    true_inflow_m3s: Sequence[float],
    cost_per_m3: Sequence[float],
    dt_s: float,
    v0_m3: float,
    vmax_m3: float,
    vtarget_m3: float,
    qmax_m3s: float,
    *,
    horizon: int | None = None,
    forecast_fn: Callable[[int, int], Sequence[float]] | None = None,
    lp_solver: Callable[..., dict[str, Any]] = solve_pump_lp,
    t_solve_s: float = 1.0,
    threshold_frac: float = 0.8,
) -> dict[str, Any]:
    """MPC_STEP of section 11.4 in closed loop against the true plant.

    At step k: x0 = committed volume; d = ``forecast_fn(k, n_window)`` (default: the true inflows = perfect forecast);
    plan = LP over the window [k, k + N); if the LP fails/times out FALLBACK to the previous LP plan shifted by one step while it has
    unused steps, otherwise to the baseline threshold rule evaluated on the current state.  Only u_0 is applied to the plant, which runs on the TRUE inflow:
        pumped = min(q dt, V + I dt),   V+ = V + I dt - pumped - overflow,   overflow = max(0, V + I dt - pumped - V_max)
    The overflow is the flood volume: it is booked (``overflow_m3``) and the balance residual is returned, never absorbed.
    """
    n_total = len(true_inflow_m3s)
    if n_total == 0 or len(cost_per_m3) != n_total:
        raise ValueError("inflow and cost arrays must be non-empty and equal length.")
    if horizon is not None and horizon < 1:
        raise ValueError("horizon must be >= 1.")
    v = float(v0_m3)
    prev_plan: list[float] | None = None
    vols, applied, pumped_log, overflow_log, status_log, fallback_log = [], [], [], [], [], []
    for k in range(n_total):
        window = n_total - k if horizon is None else min(horizon, n_total - k)
        forecast = list(true_inflow_m3s[k : k + window]) if forecast_fn is None else list(forecast_fn(k, window))
        if len(forecast) != window:
            raise ValueError("forecast_fn must return one value per window step.")
        res = lp_solver(forecast, list(cost_per_m3[k : k + window]), dt_s, v, vmax_m3, vtarget_m3, qmax_m3s,
                        t_solve_s=t_solve_s)
        fallback = None
        if res.get("status") == "optimal":
            plan = list(res["pump_m3s"])
            prev_plan = plan
        elif prev_plan is not None and len(prev_plan) > 1:  # a real plan still has unused steps: shift it by one
            plan, fallback = prev_plan[1:], "shifted_previous_plan"
            prev_plan = plan
        else:  # no usable plan: the baseline rule, re-evaluated on the current committed state every time
            plan, fallback = [baseline_threshold_rule(v, vmax_m3, qmax_m3s, threshold_frac)], "baseline_rule"
            prev_plan = None
        u0 = min(max(plan[0], 0.0), qmax_m3s)  # shield: pump limits
        avail = v + true_inflow_m3s[k] * dt_s
        pumped = min(u0 * dt_s, avail)
        after = avail - pumped
        overflow = max(0.0, after - vmax_m3)
        v = after - overflow
        vols.append(v)
        applied.append(u0)
        pumped_log.append(pumped)
        overflow_log.append(overflow)
        status_log.append(res.get("status"))
        fallback_log.append(fallback)
    balance = (vols[-1] - v0_m3) - (math.fsum(true_inflow_m3s) * dt_s - math.fsum(pumped_log) - math.fsum(overflow_log))
    return {
        "pump_m3s": applied,
        "volumes_m3": vols,
        "pumped_m3": pumped_log,
        "overflow_m3": overflow_log,
        "total_overflow_m3": math.fsum(overflow_log),
        "peak_volume_m3": max(vols),
        "final_volume_m3": vols[-1],
        "cost": math.fsum(c * p for c, p in zip(cost_per_m3, pumped_log)),
        "lp_status": status_log,
        "fallback": fallback_log,
        "n_fallbacks": sum(f is not None for f in fallback_log),
        "balance_residual_m3": balance,
        "meets_target": vols[-1] <= vtarget_m3 + 1e-6,
    }


def open_loop_pump_plan_on_plant(
    plan_m3s: Sequence[float],
    true_inflow_m3s: Sequence[float],
    dt_s: float,
    v0_m3: float,
    vmax_m3: float,
    cost_per_m3: Sequence[float],
) -> dict[str, Any]:
    """Execute a fixed plan blind on the true plant (same books as ``closed_loop_pump_mpc``): the no-feedback comparator."""
    if len(plan_m3s) != len(true_inflow_m3s) or len(cost_per_m3) != len(plan_m3s):
        raise ValueError("plan, inflow and tariff must have equal length.")
    v, vols, pumped_log, overflow_log = float(v0_m3), [], [], []
    for q, inflow in zip(plan_m3s, true_inflow_m3s):
        avail = v + inflow * dt_s
        pumped = min(max(q, 0.0) * dt_s, avail)
        after = avail - pumped
        overflow = max(0.0, after - vmax_m3)
        v = after - overflow
        vols.append(v)
        pumped_log.append(pumped)
        overflow_log.append(overflow)
    return {"volumes_m3": vols, "pumped_m3": pumped_log, "overflow_m3": overflow_log,
            "total_overflow_m3": math.fsum(overflow_log), "peak_volume_m3": max(vols), "final_volume_m3": vols[-1],
            "cost": math.fsum(c * p for c, p in zip(cost_per_m3, pumped_log))}
