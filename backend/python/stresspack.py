"""STR sector pack lite — stress & black-swan scenarios (doc 20 §10, reduced).

STR is NOT a forecast layer: it generates stress scenarios outside the
simulated loop to test decision robustness under deep uncertainty
(ADR-047/NB-18). Reduced toolkit:

- ``extreme_quantile``: pull tail quantiles (e.g. 1-in-N-year) from a
  sample or parametric distribution
- ``compound_event``: superpose two hazard intensities with timing
  correlation (compound flooding: rain + tide)
- ``reverse_stress``: given a failure threshold on an output metric,
  solve for the input combination that just reaches it (grid/bisection)
- ``stress_scenario``: bundle = named scenario {intensities, timing,
  metadata} marked STRESS not forecast

All distributions/parameters synthetic U.
"""

from __future__ import annotations

import math
import random
from typing import Any


def _norm_ppf(p: float) -> float:
    """Inverse standard normal CDF (Acklam approximation)."""
    if not 0.0 < p < 1.0:
        raise ValueError("p must be in (0,1).")
    a = [-3.969683028665376e+01, 2.209460984245205e+02,
         -2.759285104469687e+02, 1.383577518672690e+02,
         -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02,
         -1.556989798598866e+02, 6.680131188771972e+01,
         -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01,
         -2.400758277161838e+00, -2.549732539343734e+00,
         4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01,
         2.445134137142996e+00, 3.754408661907416e+00]
    plow, phigh = 0.02425, 1 - 0.02425
    if p < plow:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
               ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > phigh:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
                ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / \
           (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


def extreme_quantile(
    mean: float, sigma: float, return_period_years: float,
    exceedances_per_year: float = 1.0,
) -> float:
    """Parametric extreme value: level exceeded on average once per
    return_period. Gaussian-tail approximation:
    T-year level = mean + sigma * Phi^-1(1 - 1/(T*exceedances_per_year)).
    U — replace with GEV/GEV-POT fit when data available.
    """
    if sigma <= 0 or return_period_years <= 0:
        raise ValueError("bad quantile parameters.")
    annual_p = 1.0 / (return_period_years * exceedances_per_year)
    return mean + sigma * _norm_ppf(1.0 - annual_p)


def compound_event(
    intensity_a: float, intensity_b: float,
    rho: float, sigma_a: float = 1.0, sigma_b: float = 1.0,
) -> dict[str, float]:
    """Compound hazard: correlated Gaussian-copula combination.

    Returns marginal-driven joint severity score = weighted sum plus a
    correlation bonus (same-direction extremes amplify). Reduced model:
    severity = w_a*a + w_b*b + rho*sqrt(w_a*w_b)*min(a,b) (U).
    """
    if not -1.0 <= rho <= 1.0:
        raise ValueError("rho must be in [-1,1].")
    if intensity_a < 0 or intensity_b < 0 or sigma_a <= 0 or sigma_b <= 0:
        raise ValueError("bad compound parameters.")
    za = intensity_a / sigma_a
    zb = intensity_b / sigma_b
    w_a = 1.0 / (1.0 + math.exp(-za))
    w_b = 1.0 / (1.0 + math.exp(-zb))
    bonus = rho * math.sqrt(max(0.0, w_a * w_b)) * min(w_a, w_b)
    severity = w_a + w_b + bonus
    return {"severity": severity, "weight_a": w_a, "weight_b": w_b,
            "correlation_bonus": bonus,
            "note": "Reduced copula-lite; full Gaussian copula U."}


def reverse_stress(
    model_fn,
    threshold: float,
    x_lo: float,
    x_hi: float,
    direction: str = "exceed",
    tol: float = 1e-6,
    max_iter: int = 100,
) -> dict[str, Any]:
    """Find input x in [x_lo,x_hi] where model_fn(x) just crosses
    threshold. model_fn must be monotone increasing in x (documented
    assumption). direction: 'exceed' (find smallest x with f>=thr) or
    'below' (largest x with f<=thr).
    """
    if x_lo >= x_hi:
        raise ValueError("bad bracket.")
    flo = model_fn(x_lo)
    fhi = model_fn(x_hi)

    def crosses(x: float) -> bool:
        f = model_fn(x)
        return f >= threshold if direction == "exceed" else f <= threshold

    if direction == "exceed":
        if fhi < threshold:
            return {"found": False, "note": "threshold unreachable in range."}
        if flo >= threshold:
            return {"found": True, "x": x_lo, "f": flo}
    else:
        if flo > threshold:
            return {"found": False, "note": "threshold unreachable in range."}
        if fhi <= threshold:
            return {"found": True, "x": x_hi, "f": fhi}

    lo, hi = x_lo, x_hi
    for _ in range(max_iter):
        mid = 0.5 * (lo + hi)
        fm = model_fn(mid)
        if direction == "exceed":
            if fm >= threshold:
                hi = mid
            else:
                lo = mid
        else:
            if fm <= threshold:
                lo = mid
            else:
                hi = mid
        if hi - lo < tol:
            break
    x = 0.5 * (lo + hi)
    return {"found": True, "x": x, "f": model_fn(x),
            "direction": direction,
            "note": "Bisection on monotone model; U."}


def stress_scenario(
    name: str,
    intensities: dict[str, float],
    timing: dict[str, Any] | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    """Bundle a STRESS scenario. Always tagged kind='stress' (never
    'forecast') per ADR-047/NB-18.
    """
    rng = random.Random(seed) if seed is not None else None
    jit = {}
    for k, v in intensities.items():
        jit[k] = v * (1.0 + (rng.uniform(-0.05, 0.05) if rng else 0.0))
    return {
        "name": name,
        "kind": "stress",
        "intensities": jit,
        "timing": timing or {},
        "seed": seed,
        "note": "STRESS scenario, not a forecast (ADR-047/NB-18). U.",
    }
