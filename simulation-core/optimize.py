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
    bounds: Sequence[tuple[float, float]] | None = None,
    rel_tol: float | None = None,
    patience: int = 10,
    track_iterates: bool = False,
) -> dict[str, Any]:
    """SPSA gradient-free minimization of ``objective(x)`` (spec §11.3).

    Gains a_k = a / (A + k + 1)^alpha, c_k = c / (k + 1)^gamma (k from 0; recommended alpha = 0.602,
    gamma = 0.101); Rademacher perturbations; two objective evaluations per iteration whatever the
    dimension.  ``bounds`` projects every iterate (and both probe points) onto the parameter box
    (Pi_Theta).  ``rel_tol`` stops when the relative change of the loss estimate over ``patience``
    iterations falls below it (spec: 1 % over 10 iterations).  By default exactly 2 evaluations are
    spent per iteration (+1 at x0, +1 at the end; the loss estimate is the mean of the two probes);
    ``track_iterates=True`` adds one evaluation at each new iterate and returns the best point seen.
    Use common random numbers inside ``objective`` for the two probes (same seeds) to cut variance.
    """
    if iterations < 1:
        raise ValueError("iterations must be >= 1.")
    if rel_tol is not None and (rel_tol <= 0 or patience < 1):
        raise ValueError("rel_tol must be positive and patience >= 1.")
    x = [float(v) for v in x0]
    if not x or any(not math.isfinite(v) for v in x):
        raise ValueError("x0 must be a non-empty finite vector.")
    if bounds is not None:
        if len(bounds) != len(x) or any(lo > hi for lo, hi in bounds):
            raise ValueError("bounds needs one (lo, hi) pair per parameter with lo <= hi.")
        if any(not lo <= xi <= hi for xi, (lo, hi) in zip(x, bounds)):
            raise ValueError("x0 must lie inside the bounds.")

    def project(vec: list[float]) -> list[float]:
        if bounds is None:
            return vec
        return [min(hi, max(lo, v)) for v, (lo, hi) in zip(vec, bounds)]

    rng = random.Random(seed)
    n = len(x)
    n_eval = 0
    f0 = float(objective(list(x)))
    n_eval += 1
    best_x, best_f = list(x), f0
    history: list[dict[str, float]] = [{"iteration": 0, "objective": f0}]
    losses = [f0]
    stopped_early = False
    done = 0
    for k in range(iterations):
        ak = a / ((A + k + 1) ** alpha)
        ck = c / ((k + 1) ** gamma)
        delta = [1.0 if rng.random() < 0.5 else -1.0 for _ in range(n)]
        x_plus = project([xi + ck * di for xi, di in zip(x, delta)])
        x_minus = project([xi - ck * di for xi, di in zip(x, delta)])
        f_plus = float(objective(x_plus))
        f_minus = float(objective(x_minus))
        n_eval += 2
        # with projection the actual probe spacing can be shorter than 2 c_k: use the real one
        g_hat = [(f_plus - f_minus) / (xp - xm) if xp != xm else 0.0 for xp, xm in zip(x_plus, x_minus)]
        x = project([xi - ak * gi for xi, gi in zip(x, g_hat)])
        done = k + 1
        if track_iterates:
            f_x = float(objective(list(x)))
            n_eval += 1
            if f_x < best_f:
                best_f, best_x = f_x, list(x)
        else:
            f_x = 0.5 * (f_plus + f_minus)
        history.append({"iteration": done, "objective": f_x})
        losses.append(f_x)
        if rel_tol is not None and done >= patience:
            ref = losses[done - patience]
            if abs(f_x - ref) / max(abs(ref), 1e-12) < rel_tol:
                stopped_early = True
                break
    if not track_iterates:
        best_x = list(x)
        best_f = float(objective(list(x)))
        n_eval += 1

    return {
        "x0": [float(v) for v in x0],
        "x_best": best_x,
        "x_final": list(x),
        "f_best": best_f,
        "iterations": done,
        "n_evaluations": n_eval,
        "stopped_early": stopped_early,
        "history": history,
        "method": "spsa",
        "note": "Gradient-free stochastic approximation; gains are placeholders.",
    }


class PositionalPID:
    """Positional discrete PID with clamping anti-windup (spec §11.2).

    u_k = sat(Kp e_k + Ki I + Kd (e_k - e_{k-1}) / dt),  e_k = r - y_k.  With ``anti_windup`` the integral
    is not accumulated while the output is saturated and the error would push it further into the limit.
    ``integrate_current`` False (default) uses the integral of the *previous* errors in u_k (the usual
    order: compute the output, then update I); this reproduces the §11.2 table (18.23 % overshoot / 53 s
    without, 1.84 % / 18 s with clamping).  True adds the current error first (the formula's sum j <= k).
    ``derivative_tau`` > 0 applies a first-order filter to the derivative term.
    """

    def __init__(
        self,
        *,
        kp: float,
        ki: float = 0.0,
        kd: float = 0.0,
        setpoint: float = 0.0,
        u_min: float | None = None,
        u_max: float | None = None,
        anti_windup: bool = True,
        integrate_current: bool = False,
        derivative_tau: float = 0.0,
    ) -> None:
        if kp < 0 or ki < 0 or kd < 0 or derivative_tau < 0:
            raise ValueError("PID gains and filter constant must be non-negative.")
        if u_min is not None and u_max is not None and u_min > u_max:
            raise ValueError("u_min must be <= u_max.")
        self.kp, self.ki, self.kd = kp, ki, kd
        self.setpoint = float(setpoint)
        self.u_min, self.u_max = u_min, u_max
        self.anti_windup = anti_windup
        self.integrate_current = integrate_current
        self.derivative_tau = derivative_tau
        self.reset()

    def reset(self) -> None:
        self.integral = 0.0
        self.saturated = False
        self._prev_error: float | None = None
        self._d_filtered = 0.0

    def step(self, measurement: float, dt: float) -> float:
        if dt <= 0:
            raise ValueError("dt must be positive.")
        e = self.setpoint - float(measurement)
        d_raw = 0.0 if self._prev_error is None else (e - self._prev_error) / dt
        if self.derivative_tau > 0.0:
            self._d_filtered += dt / (self.derivative_tau + dt) * (d_raw - self._d_filtered)
            d = self._d_filtered
        else:
            d = d_raw
        self._prev_error = e
        i_new = self.integral + e * dt
        i_use = i_new if self.integrate_current else self.integral
        u_unsat = self.kp * e + self.ki * i_use + self.kd * d
        u = u_unsat
        if self.u_max is not None:
            u = min(self.u_max, u)
        if self.u_min is not None:
            u = max(self.u_min, u)
        self.saturated = u != u_unsat
        push_out = (self.u_max is not None and u_unsat > self.u_max and e > 0) or (
            self.u_min is not None and u_unsat < self.u_min and e < 0)
        if self.anti_windup and push_out:
            if self.integrate_current:  # recompute with the frozen integral
                u_unsat = self.kp * e + self.ki * self.integral + self.kd * d
                u = u_unsat
                if self.u_max is not None:
                    u = min(self.u_max, u)
                if self.u_min is not None:
                    u = max(self.u_min, u)
                self.saturated = u != u_unsat
        else:
            self.integral = i_new
        return u


def ziegler_nichols(ku: float, tu: float, kind: str = "PID") -> dict[str, float]:
    """Ziegler-Nichols closed-loop tuning from ultimate gain K_u and period T_u (spec §11.2; a starting point only).

    P: Kp = 0.5 Ku;  PI: Kp = 0.45 Ku, Ti = Tu / 1.2;  PID: Kp = 0.6 Ku, Ti = Tu / 2, Td = Tu / 8.
    Returns kp, ki = kp / Ti, kd = kp Td as well as Ti and Td.
    """
    if ku <= 0 or tu <= 0:
        raise ValueError("Ku and Tu must be positive.")
    kind = kind.upper()
    if kind == "P":
        return {"kp": 0.5 * ku, "ki": 0.0, "kd": 0.0, "ti": math.inf, "td": 0.0}
    if kind == "PI":
        kp, ti, td = 0.45 * ku, tu / 1.2, 0.0
    elif kind == "PID":
        kp, ti, td = 0.6 * ku, tu / 2.0, tu / 8.0
    else:
        raise ValueError("kind must be 'P', 'PI' or 'PID'.")
    return {"kp": kp, "ki": kp / ti, "kd": kp * td, "ti": ti, "td": td}


def hypervolume_2d(points: Sequence[Sequence[float]], ref: Sequence[float]) -> float:
    """Hypervolume (area) dominated by ``points`` w.r.t. reference ``ref`` for two minimised objectives (§11.5).

    Points that do not strictly dominate the reference in both coordinates, and dominated points, add nothing.
    """
    if len(ref) != 2:
        raise ValueError("ref must have two coordinates.")
    r1, r2 = float(ref[0]), float(ref[1])
    pts = sorted({(float(p[0]), float(p[1])) for p in points if len(p) == 2 and p[0] < r1 and p[1] < r2})
    front: list[tuple[float, float]] = []
    for f1, f2 in pts:  # sweep by increasing f1; keep points that lower f2 (non-dominated staircase)
        if not front or f2 < front[-1][1]:
            front.append((f1, f2))
    parts = []
    for i, (f1, f2) in enumerate(front):
        right = front[i + 1][0] if i + 1 < len(front) else r1
        parts.append((right - f1) * (r2 - f2))
    return math.fsum(parts)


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
    cost_per_m3: list[float] | None = None,
) -> dict[str, Any]:
    """Naive policy: pump at qmax only when V > threshold_frac * Vmax.

    Used as baseline comparison for pump_ahead_lp (spec 11.4 example shows
    it violates Vmax: peak 17900 m3, pumping cost 28800 with the example tariff).
    Returns volumes, the violation flag, the excess over Vmax and (when ``cost_per_m3`` is given)
    the pumping cost sum_t c_t q_t dt.  The volume is NOT clipped: an exceedance is reported, not hidden.
    """
    if cost_per_m3 is not None and len(cost_per_m3) != len(inflow_m3s):
        raise ValueError("cost_per_m3 must have one entry per step")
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
    result: dict[str, Any] = {
        "pump_m3s": qs,
        "volumes_m3": vols,
        "peak_volume_m3": max(vols),
        "violates_vmax": max(vols) > vmax_m3 + 1e-9,
        "excess_over_vmax_m3": max(0.0, max(vols) - vmax_m3),
        "note": "Reactive threshold policy; may violate storage limit.",
    }
    if cost_per_m3 is not None:
        result["cost"] = math.fsum(c * q * dt_s for c, q in zip(cost_per_m3, qs))
    return result
