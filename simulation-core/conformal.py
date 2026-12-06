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
