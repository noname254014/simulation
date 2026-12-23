"""MOD-UQ extras: Monte Carlo ensemble statistics and Grid Convergence Index (§12).

GCI (Roache): for three grids with refinement ratio r,
    GCI_fine = Fs * |eps| / (r^p - 1),  Fs = 1.25 for 3+ grids.
Monte Carlo: ensemble mean/std/percentiles/CI over N runs.
"""

from __future__ import annotations

import math
import random
import statistics
from typing import Any, Sequence


def grid_convergence_index(
    f_coarse: float,
    f_medium: float,
    f_fine: float,
    r: float = 2.0,
    safety_factor: float = 1.25,
    *,
    rounding_rtol: float = 1e-6,
) -> dict[str, Any]:
    """Richardson/GCI estimate on three systematically refined grids (DOC-02 §12.2.3, Roache; ASME V&V 20).

    p = ln[(f3 - f2)/(f2 - f1)] / ln r,  f_inf = f1 + (f1 - f2)/(r^p - 1),
    GCI_fine = Fs |(f1 - f2)/f1| / (r^p - 1)  with Fs = 1.25 for >= 3 grids.

    Spec trap rule: if the QoI is not monotone in the grid size, or |f_h - f_h/2| <= 1e-6 |f| (differences
    near round-off), the observed order is meaningless: the result is ``valid = False``, ``p``/GCI/f_inf
    are NaN, and only the measured grid sensitivity (max - min over the three values) is reported.
    Worked example (C): 28.4950 / 29.2015 / 29.5801 -> p = 0.900, f_inf = 30.017, GCI = 1.846 %.
    """
    if not (r > 1.0) or not math.isfinite(r):
        raise ValueError("refinement ratio r must be finite and > 1")
    if safety_factor <= 0 or rounding_rtol < 0:
        raise ValueError("safety_factor must be positive and rounding_rtol non-negative")
    vals = (f_coarse, f_medium, f_fine)
    if any(not math.isfinite(float(v)) for v in vals):
        raise ValueError("grid values must be finite")
    f3, f2, f1 = (float(v) for v in vals)
    scale = max(abs(f1), abs(f2), abs(f3), 1e-300)
    d_cm = f3 - f2  # coarse -> medium
    d_mf = f2 - f1  # medium -> fine
    eps = abs(d_mf) / max(abs(f1), 1e-12)
    out: dict[str, Any] = {
        "observed_order": float("nan"),
        "relative_error_fine": eps,
        "gci_fine": float("nan"),
        "richardson_extrapolated": float("nan"),
        "safety_factor": safety_factor,
        "grid_sensitivity": max(vals) - min(vals),
        "valid": False,
        "status": "",
    }
    if abs(d_mf) <= rounding_rtol * scale or abs(d_cm) <= rounding_rtol * scale:
        out["status"] = "near_roundoff: grid sensitivity <= measured range; no p/GCI reported"
        return out
    ratio = d_cm / d_mf
    if ratio <= 0.0:
        out["status"] = "non_monotone: grid sensitivity <= measured range; no p/GCI reported"
        return out
    p = math.log(ratio) / math.log(r)
    if p <= 0.0:  # error growing under refinement: diverging, not convergent
        out["observed_order"] = p
        out["status"] = "non_convergent: observed order <= 0; no GCI reported"
        return out
    denom = r**p - 1.0
    out.update(
        observed_order=p,
        gci_fine=safety_factor * abs((f1 - f2) / f1) / denom if f1 != 0.0 else float("nan"),
        richardson_extrapolated=f1 + (f1 - f2) / denom,
        valid=True,
        status="ok",
    )
    return out


def grid_convergence_index_two_grids(
    f_coarse: float, f_fine: float, p_formal: float, r: float = 2.0, safety_factor: float = 3.0
) -> dict[str, Any]:
    """Two-grid GCI with the formal order and Fs = 3.0 (DOC-02 §12.2.3).

    GCI = Fs |(f_fine - f_coarse)/f_fine| / (r^p - 1);  f_inf = f_fine + (f_fine - f_coarse)/(r^p - 1).
    """
    if not (r > 1.0) or p_formal <= 0 or safety_factor <= 0:
        raise ValueError("Require r > 1, p_formal > 0 and safety_factor > 0.")
    if not (math.isfinite(f_coarse) and math.isfinite(f_fine)):
        raise ValueError("grid values must be finite")
    denom = r**p_formal - 1.0
    return {
        "gci_fine": safety_factor * abs((f_fine - f_coarse) / f_fine) / denom if f_fine != 0.0 else float("nan"),
        "richardson_extrapolated": f_fine + (f_fine - f_coarse) / denom,
        "observed_order": float(p_formal),
        "safety_factor": safety_factor,
        "valid": True,
        "status": "two_grid_formal_order",
    }


def observed_orders(errors: Sequence[float], r: float = 2.0) -> list[float]:
    """Successive observed orders p_obs = log_r(E_h / E_{h/r}) for errors ordered coarse -> fine (§12.2.2)."""
    if not (r > 1.0):
        raise ValueError("r must be > 1")
    if len(errors) < 2 or any(not (e > 0.0 and math.isfinite(e)) for e in errors):
        raise ValueError("need >= 2 positive finite errors")
    return [math.log(errors[i] / errors[i + 1]) / math.log(r) for i in range(len(errors) - 1)]


def p_fit(h: Sequence[float], errors: Sequence[float]) -> float:
    """Least-squares slope of ln E against ln h (§12.2.2); needs >= 4 grid levels for a gate verdict."""
    if len(h) != len(errors) or len(h) < 2:
        raise ValueError("h and errors must have the same length >= 2")
    if any(not (v > 0.0 and math.isfinite(v)) for v in list(h) + list(errors)):
        raise ValueError("h and errors must be positive and finite")
    x = [math.log(v) for v in h]
    y = [math.log(v) for v in errors]
    xm, ym = math.fsum(x) / len(x), math.fsum(y) / len(y)
    sxx = math.fsum((xi - xm) ** 2 for xi in x)
    if sxx == 0.0:
        raise ValueError("grid sizes must not all be equal")
    return math.fsum((xi - xm) * (yi - ym) for xi, yi in zip(x, y)) / sxx


def convergence_gate(
    h: Sequence[float], errors: Sequence[float], p_formal: float, *, tol: float = 0.15, min_levels: int = 4
) -> dict[str, Any]:
    """MMS pass/fail: PASS iff |p_fit - p_formal| <= tol with >= ``min_levels`` levels (§12.2.1 step 5).

    A FAIL means a code defect (never "retune parameters").
    """
    if len(h) < min_levels:
        raise ValueError(f"need at least {min_levels} grid levels")
    pf = p_fit(h, errors)
    return {"p_fit": pf, "p_formal": p_formal, "deviation": pf - p_formal, "passed": abs(pf - p_formal) <= tol,
            "tolerance": tol, "levels": len(h)}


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
