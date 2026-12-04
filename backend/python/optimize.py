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
