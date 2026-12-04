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


def wmape(observed: Sequence[float], simulated: Sequence[float]) -> float:
    """Weighted MAPE = 100 * sum|y-yhat| / sum|y| (spec 12.3.1).

    Defined even when individual observed values are zero, unlike MAPE.
    """
    obs, sim = _paired(observed, simulated)
    denom = sum(abs(o) for o in obs)
    if denom == 0:
        raise ValueError("wMAPE is undefined: sum|observed| = 0.")
    return 100.0 * sum(abs(o - s) for o, s in zip(obs, sim)) / denom


def pbias(observed: Sequence[float], simulated: Sequence[float]) -> float:
    """Percent bias = 100 * sum(y - yhat) / sum(y) (Moriasi convention).

    Positive means model UNDER-predicts (opposite sign of mean_bias which
    is simulated - observed; spec 12.3.3 warning EV-033). Report formula.
    """
    obs, sim = _paired(observed, simulated)
    denom = sum(obs)
    if denom == 0:
        raise ValueError("PBIAS is undefined: sum(observed) = 0.")
    return 100.0 * sum(o - s for o, s in zip(obs, sim)) / denom


def rsr(observed: Sequence[float], simulated: Sequence[float]) -> float:
    """RMSE / stddev(observed) (spec 12.3.3); <0.5 very good per Moriasi."""
    obs, sim = _paired(observed, simulated)
    mean_o = sum(obs) / len(obs)
    var = sum((o - mean_o) ** 2 for o in obs)
    if var == 0:
        raise ValueError("RSR is undefined for a constant observed series.")
    sigma = math.sqrt(var / len(obs))  # population stddev (Moriasi STDEV_pop)
    return rmse(obs, sim) / sigma


def kge(observed: Sequence[float], simulated: Sequence[float]) -> float:
    """Kling-Gupta efficiency = 1 - sqrt((r-1)^2 + (alpha-1)^2 + (beta-1)^2).

    r = Pearson correlation, alpha = sigma_sim/sigma_obs, beta = mu_sim/mu_obs.
    """
    obs, sim = _paired(observed, simulated)
    n = len(obs)
    mo = sum(obs) / n
    ms = sum(sim) / n
    cov = sum((o - mo) * (s - ms) for o, s in zip(obs, sim))
    so = math.sqrt(sum((o - mo) ** 2 for o in obs))
    ss = math.sqrt(sum((s - ms) ** 2 for s in sim))
    if so == 0 or ss == 0:
        raise ValueError("KGE is undefined for zero-variance series.")
    r = cov / (so * ss)
    var_o = sum((o - mo) ** 2 for o in obs) / (n - 1) if n > 1 else 0.0
    var_s = sum((s - ms) ** 2 for s in sim) / (n - 1) if n > 1 else 0.0
    alpha = math.sqrt(var_s / var_o) if var_o > 0 else 0.0
    beta = ms / mo if mo != 0 else float("inf")
    return 1.0 - math.sqrt((r - 1.0) ** 2 + (alpha - 1.0) ** 2 + (beta - 1.0) ** 2)


def peak_errors(
    observed: Sequence[float],
    simulated: Sequence[float],
    dt: float,
) -> dict[str, Any]:
    """Peak magnitude and timing errors (spec 12.3.3): d_h_peak, d_t_peak.

    dt is the sampling interval in seconds; dt_peak reported in seconds and
    must be compared against k*Delta_tau by the caller (k is a project U).
    """
    obs, sim = _paired(observed, simulated)
    i_obs = max(range(len(obs)), key=lambda i: obs[i])
    i_sim = max(range(len(sim)), key=lambda i: sim[i])
    return {
        "observed_peak": obs[i_obs],
        "simulated_peak": sim[i_sim],
        "dh_peak": sim[i_sim] - obs[i_obs],
        "dt_peak_s": (i_sim - i_obs) * dt,
        "observed_peak_index": i_obs,
        "simulated_peak_index": i_sim,
        "note": "U: compare |dt_peak| against k*Delta_tau set by project.",
    }


def inundation_scores(
    observed_binary: Sequence[int],
    simulated_binary: Sequence[int],
) -> dict[str, Any]:
    """Binary inundation contingency scores (spec 12.3.3): POD, FAR, CSI.

    observed/simulated are 0/1 per location (or per time-step/location).
    POD = H/(H+Fn), FAR = Fp/(H+Fp), CSI = H/(H+Fn+Fp).
    Caveat (spec): citizen reports only exist where coverage exists, so FAR
    must be computed on the covered subset only.
    """
    obs = [int(v) for v in observed_binary]
    sim = [int(v) for v in simulated_binary]
    if len(obs) != len(sim) or any(v not in (0, 1) for v in obs + sim):
        raise ValueError("binary series of equal length with 0/1 values required.")
    H = sum(1 for o, s in zip(obs, sim) if o == 1 and s == 1)
    Fn = sum(1 for o, s in zip(obs, sim) if o == 1 and s == 0)
    Fp = sum(1 for o, s in zip(obs, sim) if o == 0 and s == 1)
    pod = H / (H + Fn) if (H + Fn) else 0.0
    far = Fp / (H + Fp) if (H + Fp) else 0.0
    csi = H / (H + Fn + Fp) if (H + Fn + Fp) else 0.0
    return {
        "hits": H, "misses": Fn, "false_alarms": Fp,
        "pod": pod, "far": far, "csi": csi,
        "note": "FAR biased high on citizen-report subsets (spec 12.3.3).",
    }


def harmonic_mean_speed(speeds: Sequence[float]) -> float:
    """Spatial mean speed = harmonic mean n / sum(1/v_i) (spec 12.3.2).

    Must match the observation definition; point-wise arithmetic mean is
    NOT interchangeable.
    """
    vals = [float(v) for v in speeds]
    if not vals or any(v <= 0 for v in vals):
        raise ValueError("speeds must be positive.")
    return len(vals) / sum(1.0 / v for v in vals)
