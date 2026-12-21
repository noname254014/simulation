"""MOD-VAL: validation metrics for simulated vs observed series (section 12.3).

Implements the acceptance-oriented discrepancy measures defined in
02_MATH_AND_PHYSICS section 12.3: GEH for link flows, RMSE/MAPE/bias for
general series, plus one-at-a-time sensitivity analysis (section 12.5).
All inputs are synthetic; nothing here claims calibration to real data.
"""

from __future__ import annotations

import math
from typing import Any, Callable, Sequence


def _as_series(values: Sequence[float], name: str) -> list[float]:
    series = [float(v) for v in values]
    if not series or any(not math.isfinite(v) for v in series):
        raise ValueError(f"{name} must be a non-empty sequence of finite numbers.")
    return series


def _paired(
    observed: Sequence[float], simulated: Sequence[float]
) -> tuple[list[float], list[float]]:
    obs = _as_series(observed, "observed")
    sim = _as_series(simulated, "simulated")
    if len(obs) != len(sim):
        raise ValueError("observed and simulated series must have equal length.")
    return obs, sim


def rmse(observed: Sequence[float], simulated: Sequence[float]) -> float:
    """Root mean square error between paired series."""
    obs, sim = _paired(observed, simulated)
    return math.sqrt(sum((o - s) ** 2 for o, s in zip(obs, sim)) / len(obs))


def mae(observed: Sequence[float], simulated: Sequence[float]) -> float:
    """Mean absolute error between paired series."""
    obs, sim = _paired(observed, simulated)
    return sum(abs(o - s) for o, s in zip(obs, sim)) / len(obs)


def mean_bias(observed: Sequence[float], simulated: Sequence[float]) -> float:
    """Mean signed bias (simulated - observed); positive means over-prediction."""
    obs, sim = _paired(observed, simulated)
    return sum(s - o for o, s in zip(obs, sim)) / len(obs)


def mape(
    observed: Sequence[float],
    simulated: Sequence[float],
    *,
    min_reference: float = 1e-9,
) -> float:
    """Mean absolute percentage error.

    Pairs whose |observed| falls below ``min_reference`` are excluded because
    the relative error is undefined near zero (section 12.3.1 rule).
    """
    obs, sim = _paired(observed, simulated)
    usable = [(o, s) for o, s in zip(obs, sim) if abs(o) >= min_reference]
    if not usable:
        raise ValueError("MAPE is undefined: no observed value exceeds min_reference.")
    return sum(abs(s - o) / abs(o) for o, s in usable) / len(usable)


def nash_sutcliffe(observed: Sequence[float], simulated: Sequence[float]) -> float:
    """Nash-Sutcliffe efficiency in (-inf, 1]; 1 is a perfect fit."""
    obs, sim = _paired(observed, simulated)
    mean_obs = sum(obs) / len(obs)
    denom = sum((o - mean_obs) ** 2 for o in obs)
    if denom == 0:
        raise ValueError("Nash-Sutcliffe is undefined for a constant observed series.")
    return 1.0 - sum((o - s) ** 2 for o, s in zip(obs, sim)) / denom


def geh_link(observed: float, simulated: float) -> float:
    """Geoffrey E. Havers (GEH) statistic for one link/turn.

    GEH = sqrt( 2 (m - c)^2 / (m + c) ) where m = simulated, c = counted.
    Acceptance convention (section 12.3.5): GEH < 5 per link for >= 85% of
    calibration links; values near zero mean agreement.
    """
    m = float(simulated)
    c = float(observed)
    if m < 0 or c < 0:
        raise ValueError("GEH requires non-negative flows.")
    if m == 0 and c == 0:
        return 0.0
    if m + c == 0:
        raise ValueError("GEH denominator is zero.")
    return math.sqrt(2.0 * (m - c) ** 2 / (m + c))


def geh_report(
    observed: Sequence[float], simulated: Sequence[float], *, threshold: float = 5.0
) -> dict[str, Any]:
    """Aggregate GEH statistics over link flows plus the pass fraction."""
    obs, sim = _paired(observed, simulated)
    values = [geh_link(o, s) for o, s in zip(obs, sim)]
    passing = sum(1 for v in values if v < threshold)
    return {
        "count": len(values),
        "mean_geh": sum(values) / len(values),
        "max_geh": max(values),
        "threshold": threshold,
        "passing_links": passing,
        "passing_fraction": passing / len(values),
        "acceptance_rule": "GEH < threshold on >= 85% of links (section 12.3.5)",
        "meets_85_percent_rule": passing / len(values) >= 0.85,
    }


def sensitivity_analysis(
    base_params: dict[str, float],
    evaluate: Callable[[dict[str, float]], float],
    *,
    perturbation: float = 0.10,
) -> list[dict[str, Any]]:
    """One-at-a-time parameter sensitivity (section 12.5).

    Each parameter is perturbed by +/- ``perturbation`` (relative) while the
    others stay fixed; the normalized sensitivity is
    |f+ - f-| / (2 * perturbation * |f0|) guarded against f0 == 0.
    """
    if perturbation <= 0:
        raise ValueError("perturbation must be positive.")
    f0 = float(evaluate(dict(base_params)))
    rows: list[dict[str, Any]] = []
    for name, value in base_params.items():
        if value == 0:
            continue
        plus = dict(base_params)
        minus = dict(base_params)
        plus[name] = value * (1.0 + perturbation)
        minus[name] = value * (1.0 - perturbation)
        f_plus = float(evaluate(plus))
        f_minus = float(evaluate(minus))
        delta = (f_plus - f_minus) / 2.0
        norm = abs(delta) / (perturbation * abs(value))
        rel_output = abs(delta) / abs(f0) if f0 != 0 else float("inf")
        rows.append(
            {
                "parameter": name,
                "base_value": value,
                "f_plus": f_plus,
                "f_minus": f_minus,
                "absolute_sensitivity": norm,
                "relative_output_change": rel_output,
            }
        )
    rows.sort(key=lambda r: r["absolute_sensitivity"], reverse=True)
    return rows
