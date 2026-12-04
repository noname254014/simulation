"""MOD-MON: run-time monitoring — OOD detection, NIS, CUSUM, early warning
(spec §15, reduced).

- ``mahalanobis_ood`` / ``nis_score``: normalized innovation squared for
  detecting out-of-distribution observations vs a reference covariance
- ``cusum``: one-sided cumulative sum change detector on a scalar series
- ``early_warning``: critical-slowing-down indicators (lag-1 autocorrelation,
  variance) on a scalar series — precursor metrics for regime shifts

All thresholds synthetic U; no calibrated Hanoi baselines.
"""

from __future__ import annotations

import math
from typing import Any


def _covariance(xs: list[list[float]]) -> list[list[float]]:
    n = len(xs)
    d = len(xs[0])
    means = [sum(x[j] for x in xs) / n for j in range(d)]
    cov = [[0.0] * d for _ in range(d)]
    for x in xs:
        for i in range(d):
            for j in range(d):
                cov[i][j] += (x[i] - means[i]) * (x[j] - means[j])
    return [[c / max(n - 1, 1) for c in row] for row in cov], means


def _solve_spd(a: list[list[float]], b: list[float]) -> list[float]:
    """Gaussian elimination for symmetric positive-definite-ish system."""
    n = len(a)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(m[r][c]))
        if abs(m[piv][c]) < 1e-12:
            raise ValueError("singular covariance")
        m[c], m[piv] = m[piv], m[c]
        for r in range(c + 1, n):
            f = m[r][c] / m[c][c]
            for k in range(c, n + 1):
                m[r][k] -= f * m[c][k]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return x


def mahalanobis_ood(
    reference: list[list[float]],
    observation: list[float],
) -> dict[str, Any]:
    """Squared Mahalanobis distance of observation vs reference cloud.

    OOD heuristic: distance >> chi2_d,0.99 threshold (approx via d + 3*sqrt(2d)).
    """
    if not reference or len(reference[0]) != len(observation):
        raise ValueError("bad reference/observation shape.")
    cov, means = _covariance(reference)
    d = len(observation)
    diff = [observation[i] - means[i] for i in range(d)]
    sol = _solve_spd([row[:] for row in cov], diff)
    md2 = sum(diff[i] * sol[i] for i in range(d))
    threshold = d + 3.0 * math.sqrt(2.0 * d)  # chi2 upper-tail approx (U)
    return {"mahalanobis_sq": md2, "dimension": d,
            "ood_threshold": threshold, "is_ood": md2 > threshold,
            "note": "Gaussian reference; threshold approx chi2_0.99. U."}


def nis_score(
    innovation: list[float],
    innovation_cov: list[list[float]],
) -> float:
    """Normalized Innovation Squared = v^T S^-1 v (filter consistency)."""
    n = len(innovation)
    if len(innovation_cov) != n or any(len(r) != n for r in innovation_cov):
        raise ValueError("innovation/covariance shape mismatch.")
    sol = _solve_spd([row[:] for row in innovation_cov], innovation)
    return sum(innovation[i] * sol[i] for i in range(n))


def cusum(
    series: list[float],
    reference_mean: float,
    slack: float = 0.0,
    threshold: float = 5.0,
) -> dict[str, Any]:
    """One-sided CUSUM: S_t = max(0, S_{t-1} + (x_t - ref - slack)).

    Alarm when S_t > threshold. Detects upward mean shifts.
    """
    if not series:
        raise ValueError("empty series")
    s = 0.0
    path = []
    alarm_at = None
    for i, x in enumerate(series):
        s = max(0.0, s + (x - reference_mean - slack))
        path.append(s)
        if alarm_at is None and s > threshold:
            alarm_at = i
    return {"cusum_path": path, "final": s, "alarm_index": alarm_at,
            "threshold": threshold,
            "note": "Upward-shift detector; tune slack/threshold per signal. U."}


def early_warning(series: list[float], window: int = 10) -> dict[str, Any]:
    """Critical-slowing-down indicators on the last `window` points:
    lag-1 autocorrelation and variance vs the full-series baseline.

    Rising autocorrelation + variance precedes regime shifts (Scheffer).
    Returns ratios >1 suggesting slowing down.
    """
    if len(series) < window * 2:
        raise ValueError("series too short for early-warning stats.")
    tail = series[-window:]
    base = series[:-window]

    def stats(xs):
        m = sum(xs) / len(xs)
        var = sum((x - m) ** 2 for x in xs) / len(xs)
        ac = (sum((xs[i] - m) * (xs[i - 1] - m) for i in range(1, len(xs)))
              / max(len(xs) - 1, 1))
        denom = var * len(xs) / max(len(xs) - 1, 1)
        return var, (ac / denom if denom > 0 else 0.0)

    bv, ba = stats(base)
    tv, ta = stats(tail)
    return {
        "variance_ratio": tv / bv if bv > 0 else None,
        "autocorr_tail": ta,
        "autocorr_base": ba,
        "autocorr_delta": ta - ba,
        "window": window,
        "note": ("Critical slowing down heuristics; needs baseline context "
                 "and is not a calibrated predictor. U."),
    }
