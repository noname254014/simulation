"""MOD-AI extras: split conformal prediction for calibrated intervals (§14.8).

Conformalized quantile regression / split conformal:
- calibration scores s_i = |y_i - yhat_i| (or quantile loss)
- prediction interval: [yhat - q, yhat + q] where q = quantile of scores at
  level ceil((n+1)*(1-alpha))/n
Gives distribution-free marginal coverage >= 1-alpha under exchangeability.
"""

from __future__ import annotations

import math
from typing import Any


def quantile(values: list[float], q: float) -> float:
    """Linear-interpolation quantile (same convention as numpy default)."""
    if not values:
        raise ValueError("empty")
    s = sorted(values)
    if len(s) == 1:
        return s[0]
    pos = q * (len(s) - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return s[lo]
    frac = pos - lo
    return s[lo] * (1 - frac) + s[hi] * frac


def fit_conformal(
    scores: list[float],
    alpha: float = 0.1,
) -> dict[str, float]:
    """Compute conformal quantile q_hat from calibration nonconformity scores.

    q_hat = Quantile(ceil((n+1)*(1-alpha))/n ; scores). For finite-sample
    guarantee use the 'adjusted' index.
    """
    n = len(scores)
    if n == 0:
        raise ValueError("no calibration scores")
    if not (0 < alpha < 1):
        raise ValueError("alpha must be in (0,1)")
    level = math.ceil((n + 1) * (1 - alpha)) / n
    q_hat = quantile(scores, min(1.0, level))
    return {"q_hat": q_hat, "alpha": alpha, "n_calibration": n, "level": level}


def predict_interval(yhat: float, q_hat: float) -> tuple[float, float]:
    return (yhat - q_hat, yhat + q_hat)


def evaluate_coverage(
    intervals: list[tuple[float, float]],
    truths: list[float],
) -> dict[str, float]:
    """Empirical coverage and mean interval width."""
    if len(intervals) != len(truths) or not intervals:
        raise ValueError("mismatched or empty inputs")
    covered = sum(1 for (lo, hi), y in zip(intervals, truths) if lo <= y <= hi)
    widths = [hi - lo for lo, hi in intervals]
    return {
        "coverage": covered / len(intervals),
        "mean_width": sum(widths) / len(widths),
        "n": len(intervals),
    }


def aci_update(
    alpha_t: float,
    miscovered: bool,
    alpha_target: float = 0.1,
    gamma: float = 0.01,
) -> float:
    """Adaptive Conformal Inference step (Gibbs & Candes 2021, §15).

    alpha_{t+1} = alpha_t + gamma * (alpha_target - err_t), clipped to
    [1e-4, 0.5]; err_t = 1 when the observation fell outside the interval
    (miscoverage), else 0. Under distribution shift ACI keeps long-run
    miscoverage near alpha_target.
    """
    if not (0.0 < alpha_target < 1.0) or gamma <= 0:
        raise ValueError("bad ACI parameters.")
    err = 1.0 if miscovered else 0.0
    return min(0.5, max(1e-4, alpha_t + gamma * (alpha_target - err)))


def aci_trajectory(
    yhat: list[float],
    q_hat: list[float],
    truths: list[float],
    alpha0: float = 0.1,
    alpha_target: float = 0.1,
    gamma: float = 0.01,
) -> dict[str, Any]:
    """Roll ACI over a stream; returns alpha path and empirical coverage."""
    if not (len(yhat) == len(q_hat) == len(truths)) or not yhat:
        raise ValueError("mismatched or empty streams")
    alpha = alpha0
    alphas = []
    misses = 0
    for yh, q, y in zip(yhat, q_hat, truths):
        lo, hi = predict_interval(yh, q)
        miss = not (lo <= y <= hi)
        misses += int(miss)
        alphas.append(alpha)
        alpha = aci_update(alpha, miss, alpha_target, gamma)
    return {"alpha_path": alphas, "final_alpha": alpha,
            "empirical_miscoverage": misses / len(yhat),
            "target": alpha_target,
            "note": "ACI online adaptation; marginal coverage under shift U."}
