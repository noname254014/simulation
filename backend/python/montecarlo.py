"""MOD-UQ extras: Monte Carlo ensemble statistics and Grid Convergence Index (§12).

GCI (Roache): for three grids with refinement ratio r,
    GCI_fine = Fs * |eps| / (r^p - 1),  Fs = 1.25 for 3+ grids.
Monte Carlo: ensemble mean/std/percentiles/CI over N runs.
"""

from __future__ import annotations

import math
import random
import statistics
from typing import Any


def grid_convergence_index(
    f_coarse: float,
    f_medium: float,
    f_fine: float,
    r: float = 2.0,
    safety_factor: float = 1.25,
) -> dict[str, float]:
    """Richardson/GCI estimate on three systematically refined grids.

    Returns observed order p, epsilon (relative error fine vs medium), and
    GCI for the fine grid.
    """
    if r <= 1:
        raise ValueError("refinement ratio r must be > 1")
    eps = abs(f_medium - f_fine) / max(abs(f_fine), 1e-12)
    # observed order p from (f_coarse - f_medium)/(f_medium - f_fine) = r^p
    denom = f_medium - f_fine
    if abs(denom) < 1e-15 or abs(f_coarse - f_medium) < 1e-15:
        p = float("nan")
    else:
        ratio = abs((f_coarse - f_medium) / denom)
        p = math.log(ratio) / math.log(r) if ratio > 0 else float("nan")
    gci = safety_factor * eps / abs(r**p - 1) if p == p and p > 0 else float("nan")
    return {
        "observed_order": p,
        "relative_error_fine": eps,
        "gci_fine": gci,
        "safety_factor": safety_factor,
    }


def monte_carlo_summary(
    samples: list[float],
    confidence: float = 0.95,
) -> dict[str, float]:
    """Mean, std, percentiles, and normal-approx confidence interval."""
    if not samples:
        raise ValueError("no samples")
    n = len(samples)
    mean = statistics.fmean(samples)
    std = statistics.stdev(samples) if n > 1 else 0.0
    # z for common confidence levels
    z = {0.90: 1.645, 0.95: 1.960, 0.99: 2.576}.get(round(confidence, 2), 1.960)
    half = z * std / math.sqrt(n)
    s = sorted(samples)
    def pct(q: float) -> float:
        if n == 1:
            return s[0]
        pos = q * (n - 1)
        lo = int(pos)
        hi = min(lo + 1, n - 1)
        frac = pos - lo
        return s[lo] * (1 - frac) + s[hi] * frac
    return {
        "n": n,
        "mean": mean,
        "std": std,
        "min": s[0],
        "max": s[-1],
        "p05": pct(0.05),
        "p50": pct(0.50),
        "p95": pct(0.95),
        "ci_low": mean - half,
        "ci_high": mean + half,
        "confidence": confidence,
    }


def run_ensemble(
    fn,
    n_runs: int,
    seed: int = 0,
    **kwargs,
) -> dict[str, Any]:
    """Run fn(seed_i, **kwargs) n times deterministically and summarize."""
    rng = random.Random(seed)
    samples = []
    for i in range(n_runs):
        samples.append(fn(i, rng, **kwargs))
    return {"samples": samples, "summary": monte_carlo_summary(samples)}
