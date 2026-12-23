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


# ---------------------------------------------------------------------------
# DOC-02 §12.3 completion: percentage metrics, hydrological scores, contingency scores, acceptance gates.
# The functions above keep their behaviour (they feed ``analysis.py``); everything below is additive.
# ---------------------------------------------------------------------------

def mape_percent(observed: Sequence[float], simulated: Sequence[float]) -> float:
    """MAPE in percent, 100/n sum |y - yhat| / |y| (§12.3.1).

    Undefined when any observed value is 0: raises instead of silently dropping the pair; use ``wmape`` then.
    (``mape`` above returns a *fraction* and skips near-zero references; kept for backward compatibility.)
    """
    obs, sim = _paired(observed, simulated)
    if any(o == 0.0 for o in obs):
        raise ValueError("MAPE is undefined when an observed value is 0; use wmape.")
    return 100.0 * math.fsum(abs(o - s) / abs(o) for o, s in zip(obs, sim)) / len(obs)


def wmape(observed: Sequence[float], simulated: Sequence[float]) -> float:
    """Weighted MAPE in percent, 100 sum |y - yhat| / sum |y| (§12.3.1; also the metro/volume metric of §12.3.4)."""
    obs, sim = _paired(observed, simulated)
    denom = math.fsum(abs(o) for o in obs)
    if denom == 0.0:
        raise ValueError("wMAPE is undefined when sum |observed| = 0.")
    return 100.0 * math.fsum(abs(o - s) for o, s in zip(obs, sim)) / denom


def pbias(observed: Sequence[float], simulated: Sequence[float]) -> float:
    """PBIAS = 100 sum(y - yhat) / sum(y) [%]; positive = the model UNDER-estimates (Moriasi; §12.3.3).

    Opposite sign to ``mean_bias`` (= MBE, model - observation): reports must state the formula.
    """
    obs, sim = _paired(observed, simulated)
    total = math.fsum(obs)
    if total == 0.0:
        raise ValueError("PBIAS is undefined when sum(observed) = 0.")
    return 100.0 * math.fsum(o - s for o, s in zip(obs, sim)) / total


def _std(values: Sequence[float]) -> float:
    mean = math.fsum(values) / len(values)
    return math.sqrt(math.fsum((v - mean) ** 2 for v in values) / len(values))


def rsr(observed: Sequence[float], simulated: Sequence[float]) -> float:
    """RSR = RMSE / sigma_y with the population standard deviation of the observations (§12.3.3)."""
    obs, sim = _paired(observed, simulated)
    sigma = _std(obs)
    if sigma == 0.0:
        raise ValueError("RSR is undefined for a constant observed series.")
    return rmse(obs, sim) / sigma


def pearson_r(observed: Sequence[float], simulated: Sequence[float]) -> float:
    """Pearson correlation coefficient of two paired series."""
    obs, sim = _paired(observed, simulated)
    so, ss = _std(obs), _std(sim)
    if so == 0.0 or ss == 0.0:
        raise ValueError("correlation is undefined for a constant series.")
    mo, ms = math.fsum(obs) / len(obs), math.fsum(sim) / len(sim)
    cov = math.fsum((o - mo) * (s - ms) for o, s in zip(obs, sim)) / len(obs)
    return cov / (so * ss)


def kge(observed: Sequence[float], simulated: Sequence[float]) -> dict[str, float]:
    """Kling-Gupta efficiency 1 - sqrt((r-1)^2 + (alpha-1)^2 + (beta-1)^2), alpha = sigma_yhat/sigma_y, beta = mu_yhat/mu_y."""
    obs, sim = _paired(observed, simulated)
    mu_o = math.fsum(obs) / len(obs)
    if mu_o == 0.0:
        raise ValueError("KGE is undefined when the observed mean is 0.")
    r = pearson_r(obs, sim)
    alpha = _std(sim) / _std(obs)
    beta = (math.fsum(sim) / len(sim)) / mu_o
    return {"kge": 1.0 - math.sqrt((r - 1.0) ** 2 + (alpha - 1.0) ** 2 + (beta - 1.0) ** 2),
            "r": r, "alpha": alpha, "beta": beta}


def peak_errors(times: Sequence[float], observed: Sequence[float], simulated: Sequence[float]) -> dict[str, float]:
    """Peak error dh_peak = max(sim) - max(obs) and peak-timing error dt_peak = t(max sim) - t(max obs) (§12.3.3).

    Ties take the first occurrence (deterministic).  Compare ``abs(dt_peak)`` with k * dt (k set by the project, U).
    """
    obs, sim = _paired(observed, simulated)
    t = _as_series(times, "times")
    if len(t) != len(obs):
        raise ValueError("times must have the same length as the series.")
    i_o = max(range(len(obs)), key=lambda i: (obs[i], -i))
    i_s = max(range(len(sim)), key=lambda i: (sim[i], -i))
    return {"dh_peak": sim[i_s] - obs[i_o], "dt_peak": t[i_s] - t[i_o],
            "observed_peak": obs[i_o], "simulated_peak": sim[i_s]}


def contingency_scores(hits: int, misses: int, false_alarms: int) -> dict[str, Any]:
    """POD = H/(H+Fn), FAR = Fp/(H+Fp), CSI = H/(H+Fn+Fp) for binary flood-point verification (§12.3.3).

    A score whose denominator is 0 is ``None`` (undefined), never 0 or 1.  FAR must only be computed on locations
    with known observation coverage (citizen reports are biased towards where people are).
    """
    h, fn, fp = int(hits), int(misses), int(false_alarms)
    if min(h, fn, fp) < 0:
        raise ValueError("counts must be non-negative.")

    def ratio(num: int, den: int) -> float | None:
        return num / den if den > 0 else None

    return {"POD": ratio(h, h + fn), "FAR": ratio(fp, h + fp), "CSI": ratio(h, h + fn + fp),
            "hits": h, "misses": fn, "false_alarms": fp}


def harmonic_mean_speed(speeds: Sequence[float]) -> float:
    """Space-mean speed n / sum(1/v_i) (§12.3.2); not the arithmetic mean of point speeds."""
    v = _as_series(speeds, "speeds")
    if any(x <= 0.0 for x in v):
        raise ValueError("speeds must be positive.")
    return len(v) / math.fsum(1.0 / x for x in v)


def hourly_flow(count: float, interval_minutes: float) -> float:
    """Convert a count over ``interval_minutes`` to veh/h (15-min counts x 4) BEFORE computing GEH (§12.3.1)."""
    if count < 0 or not interval_minutes > 0:
        raise ValueError("count must be >= 0 and the interval positive.")
    return float(count) * 60.0 / float(interval_minutes)


def link_flow_acceptance(
    observed_vph: Sequence[float],
    simulated_vph: Sequence[float],
    *,
    geh_threshold: float = 5.0,
    link_pass_fraction: float = 0.85,
    total_geh_limit: float = 4.0,
    total_relative_tolerance: float = 0.05,
) -> dict[str, Any]:
    """Gate G2 on link flows in veh/h (§12.3.5): GEH < 5 on >= 85 % of links AND network GEH < 4 AND total within +/-5 %.

    Per-link and aggregate criteria are reported separately: the aggregate can pass while the link criterion fails
    (document example: 70 % of links, total +2.81 %, GEH_total 3.25 -> NOT accepted).
    """
    obs, sim = _paired(observed_vph, simulated_vph)
    per_link = geh_report(obs, sim, threshold=geh_threshold)
    total_c, total_m = math.fsum(obs), math.fsum(sim)
    if total_c <= 0.0:
        raise ValueError("total observed flow must be positive.")
    total_rel = total_m / total_c - 1.0
    total_geh = geh_link(total_c, total_m)
    link_ok = per_link["passing_fraction"] >= link_pass_fraction
    total_geh_ok = total_geh < total_geh_limit
    total_ok = abs(total_rel) <= total_relative_tolerance
    return {
        "links": per_link["count"],
        "passing_links": per_link["passing_links"],
        "passing_fraction": per_link["passing_fraction"],
        "link_criterion_met": link_ok,
        "total_observed": total_c,
        "total_simulated": total_m,
        "total_relative_difference": total_rel,
        "total_within_tolerance": total_ok,
        "total_geh": total_geh,
        "total_geh_criterion_met": total_geh_ok,
        "accepted": bool(link_ok and total_geh_ok and total_ok),
    }


def flow_tolerance_band_check(
    observed_vph: Sequence[float], simulated_vph: Sequence[float], *, required_fraction: float = 0.85
) -> dict[str, Any]:
    """Secondary flow criterion (report only): |M - C| <= 100 veh/h if C < 700; 15 % of C if 700 <= C <= 2700; 400 if C > 2700."""
    obs, sim = _paired(observed_vph, simulated_vph)

    def allowed(c: float) -> float:
        if c < 700.0:
            return 100.0
        if c <= 2700.0:
            return 0.15 * c
        return 400.0

    flags = [abs(s - o) <= allowed(o) for o, s in zip(obs, sim)]
    frac = sum(flags) / len(flags)
    return {"within_band": flags, "fraction": frac, "required_fraction": required_fraction,
            "criterion_met": frac > required_fraction}


def travel_time_criterion(
    observed_s: Sequence[float], simulated_s: Sequence[float], *, rel_tol: float = 0.15, abs_tol_s: float = 60.0,
    required_fraction: float = 0.85,
) -> dict[str, Any]:
    """Travel-time criterion: |M - C| <= max(15 % of C, 1 min) for > 85 % of the cases (§12.3.5, EV-032)."""
    obs, sim = _paired(observed_s, simulated_s)
    if any(o <= 0.0 for o in obs):
        raise ValueError("observed travel times must be positive.")
    flags = [abs(s - o) <= max(rel_tol * o, abs_tol_s) for o, s in zip(obs, sim)]
    frac = sum(flags) / len(flags)
    return {"within": flags, "fraction": frac, "required_fraction": required_fraction,
            "criterion_met": frac > required_fraction}
