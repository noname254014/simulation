"""MOD-OPT: discrete PID control and SPSA calibration (section 11).

- ``PIDController``: velocity-form discrete PID with anti-windup clamp,
  used e.g. for pump duty or gate control in later phases.
- ``spsa_calibrate``: simultaneous perturbation stochastic approximation
  for gradient-free calibration of simulator parameters (section 11.3),
  with the standard gain schedules a_k, c_k.
All gains are placeholders pending calibration evidence.
"""

from __future__ import annotations

import math
import random
from typing import Any, Callable, Sequence


class PIDController:
    """Discrete PID in velocity (incremental) form with output clamp."""

    def __init__(
        self,
        *,
        kp: float,
        ki: float = 0.0,
        kd: float = 0.0,
        setpoint: float = 0.0,
        output_min: float | None = None,
        output_max: float | None = None,
        integral_limit: float | None = None,
    ) -> None:
        if kp < 0 or ki < 0 or kd < 0:
            raise ValueError("PID gains must be non-negative.")
        if output_min is not None and output_max is not None and output_min > output_max:
            raise ValueError("output_min must be <= output_max.")
        self.kp, self.ki, self.kd = kp, ki, kd
        self.setpoint = float(setpoint)
        self.output_min = output_min
        self.output_max = output_max
        self.integral_limit = integral_limit
        self._prev_error: float | None = None
        self._prev2_error: float | None = None
        self._output = 0.0

    def reset(self) -> None:
        self._prev_error = None
        self._prev2_error = None
        self._output = 0.0

    def step(self, measurement: float, dt: float) -> float:
        """Advance one step (velocity form) and return clamped output."""
        if dt <= 0:
            raise ValueError("dt must be positive.")
        error = self.setpoint - float(measurement)
        if self._prev_error is None:
            delta_output = self.ki * error * dt
        else:
            e1 = self._prev_error
            e2 = self._prev2_error if self._prev2_error is not None else e1
            delta_output = (
                self.kp * (error - e1)
                + self.ki * error * dt
                + self.kd * (error - 2.0 * e1 + e2) / dt
            )
        self._prev2_error = self._prev_error
        self._prev_error = error
        self._output += delta_output
        if self.output_min is not None:
            self._output = max(self.output_min, self._output)
        if self.output_max is not None:
            self._output = min(self.output_max, self._output)
        return self._output


def spsa_calibrate(
    objective: Callable[[Sequence[float]], float],
    x0: Sequence[float],
    *,
    iterations: int = 100,
    a: float = 0.05,
    c: float = 0.05,
    alpha: float = 0.602,
    gamma: float = 0.101,
    A: float = 10.0,
    seed: int = 0,
) -> dict[str, Any]:
    """SPSA gradient-free minimization of ``objective(x)``.

    Standard gain schedules: a_k = a / (k + A)^alpha,
    c_k = c / (k + 1)^gamma. Returns the best parameters found, the best
    objective value, and the full trajectory for inspection.
    """
    if iterations < 1:
        raise ValueError("iterations must be >= 1.")
    x = [float(v) for v in x0]
    if not x or any(not math.isfinite(v) for v in x):
        raise ValueError("x0 must be a non-empty finite vector.")
    rng = random.Random(seed)
    n = len(x)
    best_x = list(x)
    best_f = float(objective(best_x))
    history: list[dict[str, float]] = [{"iteration": 0, "objective": best_f}]

    for k in range(1, iterations + 1):
        ak = a / ((k + A) ** alpha)
        ck = c / (k ** gamma)
        delta = [1.0 if rng.random() < 0.5 else -1.0 for _ in range(n)]
        x_plus = [xi + ck * di for xi, di in zip(x, delta)]
        x_minus = [xi - ck * di for xi, di in zip(x, delta)]
        f_plus = float(objective(x_plus))
        f_minus = float(objective(x_minus))
        g_hat = [
            (f_plus - f_minus) / (2.0 * ck * di) for di in delta
        ]
        x = [xi - ak * gi for xi, gi in zip(x, g_hat)]
        f_x = float(objective(x))
        if f_x < best_f:
            best_f = f_x
            best_x = list(x)
        history.append({"iteration": k, "objective": f_x})

    return {
        "x0": [float(v) for v in x0],
        "x_best": best_x,
        "f_best": best_f,
        "iterations": iterations,
        "history": history,
        "method": "spsa",
        "note": "Gradient-free stochastic approximation; gains are placeholders.",
    }


def weighted_sum_search(
    objectives: list,
    weights: list[float],
    candidates: list,
) -> dict:
    """Weighted-sum scalarization over a discrete candidate set (§11 multiobjective).

    objectives[i] is a callable candidate->float (minimize). Returns best
    candidate and per-objective values. U: discrete candidates only.
    """
    if not objectives or not candidates:
        raise ValueError("need objectives and candidates")
    if len(weights) != len(objectives):
        raise ValueError("weights length mismatch")
    best = None
    for cand in candidates:
        vals = [f(cand) for f in objectives]
        score = sum(w * v for w, v in zip(weights, vals))
        if best is None or score < best[0]:
            best = (score, cand, vals)
    return {"candidate": best[1], "objective_values": best[2], "scalarized": best[0],
            "note": "Weighted-sum only explores convex hull of Pareto front; U."}


def epsilon_constraint(
    primary,
    secondary,
    epsilon: float,
    candidates: list,
    secondary_tolerance: float = 1e-9,
) -> dict:
    """Epsilon-constraint: minimize primary s.t. secondary <= epsilon.

    Returns best feasible candidate or None. Discrete candidates; U.
    """
    best = None
    for cand in candidates:
        s = secondary(cand)
        if s <= epsilon + secondary_tolerance:
            p = primary(cand)
            if best is None or p < best[0]:
                best = (p, cand, s)
    if best is None:
        return {"feasible": False, "candidate": None}
    return {"feasible": True, "candidate": best[1], "primary": best[0], "secondary": best[2]}


def pump_ahead_lp(
    inflow_m3s: list[float],
    cost_per_m3: list[float],
    dt_s: float,
    v0_m3: float,
    vmax_m3: float,
    vtarget_m3: float,
    qmax_m3s: float,
) -> dict[str, Any]:
    """Pre-storm pump scheduling LP (spec 11.4, T).

    min sum_t c_t q_t dt  s.t.  0 <= V_t <= V_max for all t,
    V_{N-1} <= V_target,  q_t in [0, q_max],
    V_t = V0 + sum_{s<=t} (I_s - q_s) dt.

    Solved exactly with scipy linprog (HiGHS). Golden example (spec 11.4):
    N=8, dt=900, qmax=4, Vmax=12000, V0=Vtarget=8000,
    I=(0,0,0,2,8,9,4,0), c=(1,1,1,3,3,3,1,1) -> cost 31700,
    V peak 11600 < Vmax.
    """
    import numpy as np
    try:
        from scipy.optimize import linprog
    except ImportError:  # pragma: no cover
        return {"status": "unavailable", "note": "scipy not installed."}

    n = len(inflow_m3s)
    if n == 0 or len(cost_per_m3) != n:
        raise ValueError("inflow and cost arrays must be non-empty and equal length")

    # variables q_0..q_{n-1}; V_t = V0 + dt*(cumsum(I)_t - cumsum(q)_t)
    c = np.array(cost_per_m3) * dt_s
    A_ub, b_ub = [], []
    cumI = np.cumsum(inflow_m3s) * dt_s
    for t in range(n):
        base = v0_m3 + cumI[t]
        # V_t = base - dt*cumq_t
        # V_t >= 0   ->  dt*cumq_t <= base        ->  row=+dt, b=base
        row_pos = np.zeros(n)
        row_pos[: t + 1] = dt_s
        A_ub.append(row_pos)
        b_ub.append(base)
        # V_t <= Vmax ->  -dt*cumq_t <= Vmax - base ->  row=-dt, b=Vmax-base
        row_neg = np.zeros(n)
        row_neg[: t + 1] = -dt_s
        A_ub.append(row_neg)
        b_ub.append(vmax_m3 - base)
    # V_{n-1} <= vtarget -> base_last - dt*sum(q) <= vtarget
    #   -> dt*sum(q) >= base_last - vtarget -> -dt*sum(q) <= vtarget - base_last
    row = np.full(n, -dt_s)
    A_ub.append(row)
    b_ub.append(vtarget_m3 - (v0_m3 + cumI[-1]))

    res = linprog(
        c,
        A_ub=np.array(A_ub),
        b_ub=np.array(b_ub),
        bounds=[(0.0, qmax_m3s)] * n,
        method="highs",
    )
    if res.status != 0:
        return {"status": res.message, "note": "pump LP infeasible/unbounded."}
    q = res.x
    volumes = [
        v0_m3 + cumI[t] - dt_s * float(np.sum(q[: t + 1])) for t in range(n)
    ]
    return {
        "status": "optimal",
        "pump_m3s": [float(v) for v in q],
        "volumes_m3": volumes,
        "peak_volume_m3": max(volumes),
        "final_volume_m3": volumes[-1],
        "objective": float(res.fun),
        "method": "scipy.optimize.linprog (HiGHS)",
        "note": "Aggregate drainage LP; single reservoir; U.",
    }


def naive_threshold_pump(
    inflow_m3s: list[float],
    dt_s: float,
    v0_m3: float,
    threshold_frac: float,
    vmax_m3: float,
    qmax_m3s: float,
) -> dict[str, Any]:
    """Naive policy: pump at qmax only when V > threshold_frac * Vmax.

    Used as baseline comparison for pump_ahead_lp (spec 11.4 example shows
    it violates Vmax). Returns volumes and violation flag.
    """
    v = v0_m3
    vols = []
    qs = []
    for infl in inflow_m3s:
        if v > threshold_frac * vmax_m3:
            q = qmax_m3s
        else:
            q = 0.0
        v = v + (infl - q) * dt_s
        vols.append(v)
        qs.append(q)
    return {
        "pump_m3s": qs,
        "volumes_m3": vols,
        "peak_volume_m3": max(vols),
        "violates_vmax": max(vols) > vmax_m3 + 1e-9,
        "note": "Reactive threshold policy; may violate storage limit.",
    }


def nelder_mead(
    objective: Callable[[Sequence[float]], float],
    x0: Sequence[float],
    *,
    step: float = 0.05,
    max_iter: int = 200,
    tol: float = 1e-8,
) -> dict[str, Any]:
    """Nelder-Mead simplex minimization (spec 11.3), deterministic.

    Standard coefficients: reflection 1, expansion 2, contraction 0.5,
    shrink 0.5. Returns best point/value and iteration count. U: initial
    simplex built as x0 + step*e_i.
    """
    x0 = [float(v) for v in x0]
    n = len(x0)
    if n == 0 or max_iter < 1:
        raise ValueError("x0 must be non-empty and max_iter >= 1.")

    def f(x: Sequence[float]) -> float:
        return float(objective(x))

    simplex = [list(x0)] + [[x0[j] + (step if j == i else 0.0) for j in range(n)] for i in range(n)]
    vals = [f(x) for x in simplex]

    for it in range(1, max_iter + 1):
        order = sorted(range(n + 1), key=lambda i: vals[i])
        simplex = [simplex[i] for i in order]
        vals = [vals[i] for i in order]
        if max(abs(vals[i] - vals[0]) for i in range(1, n + 1)) <= tol:
            break
        centroid = [sum(simplex[i][j] for i in range(n)) / n for j in range(n)]
        worst = simplex[n]
        xr = [centroid[j] + (centroid[j] - worst[j]) for j in range(n)]
        fr = f(xr)
        if vals[0] <= fr < vals[n - 1]:
            simplex[n], vals[n] = xr, fr
            continue
        if fr < vals[0]:
            xe = [centroid[j] + 2.0 * (xr[j] - centroid[j]) for j in range(n)]
            fe = f(xe)
            simplex[n], vals[n] = (xe, fe) if fe < fr else (xr, fr)
            continue
        if fr < vals[n]:
            xc = [centroid[j] + 0.5 * (xr[j] - centroid[j]) for j in range(n)]
        else:
            xc = [centroid[j] + 0.5 * (worst[j] - centroid[j]) for j in range(n)]
        fc = f(xc)
        if fc < min(fr, vals[n]):
            simplex[n], vals[n] = xc, fc
            continue
        for i in range(1, n + 1):
            simplex[i] = [simplex[0][j] + 0.5 * (simplex[i][j] - simplex[0][j]) for j in range(n)]
            vals[i] = f(simplex[i])

    best_i = min(range(n + 1), key=lambda i: vals[i])
    return {
        "x_best": simplex[best_i],
        "f_best": vals[best_i],
        "iterations": it,
        "method": "nelder-mead",
        "note": "Deterministic derivative-free simplex (spec 11.3); U initial step.",
    }
