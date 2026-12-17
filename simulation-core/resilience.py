"""MOD-MET/VAL: resilience metrics (section 15.2, Bruneau et al.).

Two complementary measures, both dimensionless in [0, 1]:

- ``resilience_triangle``: normalized area under the functionality curve
  Q(t) relative to the pre-event level Q0 over the event horizon T.
  R = (1/T) * integral Q(t)/Q0 dt ; R = 1 means no loss at any time.
- ``bruneau_dimensions``: geometric mean of the four Bruneau dimensions
  (robustness, redundancy, resourcefulness, rapidity), each in [0, 1].
  This is a scoring aid, not a substitute for the curve measure.

DOC-02 section 15.2-15.3 (KPI-11/12/25) is implemented *additively* below the legacy functions:

- ``resilience_metrics``: the triple (R, rho_min, TTR_theta) against the paired baseline P_b, trapezoid rule, TTR
  right-censored ("> T") instead of silently reported as T; no clipping (R > 1 is valid).
- ``composite_kpi25``: weighted composite R_comp, per-sector component table, non-compensatory service-floor flags.
- ``kpi25_toy_profiles``: the DOC-02 15.3 toy example (label C).

The legacy ``resilience_triangle`` clips every sample at q0 and uses a rectangle sum; ``analysis.py`` still calls it
(its outputs feed ``run_id``-stable reports), so it is kept as is and documented as a clipped variant.
"""

from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import numpy as np


def resilience_triangle(
    functionality: Sequence[float],
    *,
    q0: float,
    dt: float,
) -> dict[str, Any]:
    """Resilience as normalized area under the functionality curve.

    ``functionality`` is the post-event service level sampled every ``dt``
    seconds (same units as ``q0``). The result is in [0, 1]; higher is more
    resilient. A perfectly maintained service gives R = 1.
    """
    if dt <= 0 or q0 <= 0:
        raise ValueError("dt and q0 must be positive.")
    q = [float(v) for v in functionality]
    if not q or any(not math.isfinite(v) or v < 0 for v in q):
        raise ValueError("functionality must be a non-empty finite non-negative series.")
    n = len(q)
    area = sum(min(v / q0, 1.0) for v in q) * dt
    horizon = n * dt
    r = area / horizon
    loss_area = horizon - area
    return {
        "resilience_r": r,
        "horizon_s": horizon,
        "functionality_area": area,
        "loss_area": loss_area,
        "min_functionality_ratio": min(v / q0 for v in q),
        "mean_functionality_ratio": sum(v / q0 for v in q) / n,
        "note": "R = mean normalized functionality over the horizon (Bruneau triangle).",
    }


def bruneau_dimensions(
    robustness: float,
    redundancy: float,
    resourcefulness: float,
    rapidity: float,
) -> dict[str, Any]:
    """Geometric mean of the four Bruneau resilience dimensions."""
    dims = {
        "robustness": float(robustness),
        "redundancy": float(redundancy),
        "resourcefulness": float(resourcefulness),
        "rapidity": float(rapidity),
    }
    if any(not math.isfinite(v) or v < 0 or v > 1 for v in dims.values()):
        raise ValueError("Each Bruneau dimension must lie in [0, 1].")
    product = dims["robustness"] * dims["redundancy"] * dims["resourcefulness"] * dims["rapidity"]
    score = product ** 0.25 if product > 0 else 0.0
    return {**dims, "bruneau_score": score}


# =============================================================================================================
# DOC-02 section 15.2: R, rho_min, TTR_theta (KPI-11, KPI-12)
# =============================================================================================================
THETA_TTR = 0.95  # label U (DOC-02 15.2)
_FLOOR_TOL = 1e-12  # relative tolerance for P < theta * Pb: guards float representation of grid values only


def _as_series(x: Sequence[float], name: str) -> np.ndarray:
    a = np.asarray(x, dtype=float)
    if a.ndim != 1 or a.size < 2 or not np.all(np.isfinite(a)):
        raise ValueError(f"{name} must be a finite 1-D series with at least 2 samples (indices 0..n, n >= 1)")
    return a


def resilience_metrics(
    P: Sequence[float],
    Pb: Sequence[float],
    dt: float,
    theta: float = THETA_TTR,
    *,
    baseline_status: str = "ok",
) -> dict[str, Any]:
    """RESILIENCE_METRICS of DOC-02 15.2 -- always the triple (R, rho_min, TTR).

    ``P``/``Pb`` are sampled on the same grid i = 0..n (n+1 samples) with step ``dt``; the window is T = n*dt.
        R      = trapz(P) / trapz(Pb)                       (not clipped: R > 1 is valid when P beats the baseline)
        rho_min = min_i P[i]/Pb[i]
        TTR    = 0 if no sample is below theta*Pb; CENSORED if the last sample is below; else (max(bad)+1)*dt
    A censored TTR is reported as ``ttr = None``, ``ttr_censored = True`` and ``ttr_label = "> T"`` (never as T).
    Inputs must be strictly positive baselines (a zero baseline has no ratio) and non-negative P; a ``degraded`` run
    cannot be a baseline (rule 5).
    """
    if baseline_status == "degraded":
        raise ValueError("a run in status 'degraded' cannot be used as the paired baseline (DOC-02 15.2 rule 5)")
    if not (dt > 0 and math.isfinite(dt)):
        raise ValueError("dt must be positive and finite")
    if not (0.0 < theta <= 1.0):
        raise ValueError("theta must be in (0, 1]")
    p = _as_series(P, "P")
    pb = _as_series(Pb, "Pb")
    if p.shape != pb.shape:
        raise ValueError("P and Pb must share the same grid")
    if np.any(pb <= 0.0):
        raise ValueError("Pb must be strictly positive (ratio P/Pb undefined otherwise)")
    if np.any(p < 0.0):
        raise ValueError("P must be non-negative")
    n = p.size - 1
    window = n * dt
    ratio = p / pb
    area_p = float(np.trapezoid(p, dx=dt)) if hasattr(np, "trapezoid") else float(np.trapz(p, dx=dt))
    area_b = float(np.trapezoid(pb, dx=dt)) if hasattr(np, "trapezoid") else float(np.trapz(pb, dx=dt))
    bad = np.flatnonzero(p < theta * pb * (1.0 - _FLOOR_TOL))
    if bad.size == 0:
        ttr: float | None = 0.0
        censored = False
    elif int(bad[-1]) == n:
        ttr, censored = None, True
    else:
        ttr, censored = (int(bad[-1]) + 1) * dt, False
    return {
        "R": area_p / area_b,
        "rho_min": float(ratio.min()),
        "ttr": ttr,
        "ttr_censored": censored,
        "ttr_label": "> T" if censored else None,
        "theta": float(theta),
        "window": window,
        "n_intervals": n,
        "note": "KPI-11/12; report the whole triple (R hides depth and slowness).",
    }


def rapidity(theta: float, rho_min: float, ttr: float | None) -> float | None:
    """(theta - rho_min)/TTR (label U); None when TTR is censored or zero (undefined)."""
    if ttr is None or ttr <= 0.0:
        return None
    return (theta - rho_min) / ttr


def recovery_closed_form(kind: str, T: float, depth: float, scale: float, theta: float = THETA_TTR) -> dict[str, float]:
    """Closed forms of the 15.2 example: P/Pb drops to 1-depth at t0, then
    ``linear``: 1 - depth (1 - t/scale) for t < scale;  ``exp``: 1 - depth exp(-t/scale).
        R_lin = 1 - depth*scale/(2T),  TTR_lin = scale (1 - (1-theta)/depth)   (needs scale <= T)
        R_exp = 1 - depth*scale (1 - exp(-T/scale))/T,  TTR_exp = scale ln(depth/(1-theta))
    """
    if T <= 0 or scale <= 0 or not 0.0 < depth < 1.0 or not 0.0 < theta < 1.0:
        raise ValueError("need T > 0, scale > 0, 0 < depth < 1, 0 < theta < 1")
    if kind == "linear":
        if scale > T:
            raise ValueError("linear recovery longer than the window")
        r = 1.0 - depth * scale / (2.0 * T)
        ttr = scale * (1.0 - (1.0 - theta) / depth) if (1.0 - depth) < theta else 0.0
    elif kind == "exp":
        r = 1.0 - depth * scale * (1.0 - math.exp(-T / scale)) / T
        ttr = scale * math.log(depth / (1.0 - theta)) if (1.0 - depth) < theta else 0.0
    else:
        raise ValueError("kind must be 'linear' or 'exp'")
    return {"R": r, "rho_min": 1.0 - depth, "ttr": ttr}


def recovery_profile(kind: str, t: Sequence[float], depth: float, scale: float) -> np.ndarray:
    """P/Pb(t) of the 15.2 example on the grid ``t`` (hours): see ``recovery_closed_form``."""
    tt = np.asarray(t, dtype=float)
    if kind == "linear":
        return np.where(tt < scale, 1.0 - depth * (1.0 - tt / scale), 1.0)
    if kind == "exp":
        return 1.0 - depth * np.exp(-tt / scale)
    raise ValueError("kind must be 'linear' or 'exp'")


def resilience_ensemble(
    P_runs: Sequence[Sequence[float]],
    Pb_runs: Sequence[Sequence[float]],
    dt: float,
    theta: float = THETA_TTR,
    *,
    confidence: float = 0.95,
) -> dict[str, Any]:
    """Ensemble report (rule 3): mean +- t confidence interval of R, rho_min and TTR over paired runs (CRN, same seed).

    Right-censored TTR values enter as the lower bound T and the result is flagged ``ttr_lower_bound``.
    """
    from scipy import stats

    if len(P_runs) != len(Pb_runs) or len(P_runs) < 2:
        raise ValueError("need >= 2 paired runs")
    rows = [resilience_metrics(p, pb, dt, theta) for p, pb in zip(P_runs, Pb_runs)]
    out: dict[str, Any] = {"n_runs": len(rows), "theta": theta, "confidence": confidence}
    tcrit = float(stats.t.ppf(0.5 + confidence / 2.0, len(rows) - 1))
    for key in ("R", "rho_min", "ttr"):
        vals = np.array([(r["window"] if r["ttr_censored"] else r[key]) if key == "ttr" else r[key] for r in rows], dtype=float)
        m, sd = float(vals.mean()), float(vals.std(ddof=1))
        half = tcrit * sd / math.sqrt(len(rows))
        out[key] = {"mean": m, "sd": sd, "ci": (m - half, m + half)}
    out["n_censored"] = sum(1 for r in rows if r["ttr_censored"])
    out["ttr_lower_bound"] = out["n_censored"] > 0
    return out


# =============================================================================================================
# DOC-02 section 15.3: composite KPI-25 and non-compensatory service floors
# =============================================================================================================
def composite_kpi25(
    phi: Mapping[str, Sequence[float]],
    weights: Mapping[str, float],
    dt: float,
    *,
    floors: Mapping[str, float] | None = None,
    weights_source: str,
    baseline: Mapping[str, Sequence[float]] | None = None,
    theta: float = THETA_TTR,
) -> dict[str, Any]:
    """R_comp = sum_s w_s R_s with the mandatory companions: component table, floor flags, weight provenance.

    ``phi[s]`` is the service level on a shared grid; the baseline defaults to 1 (full service).  Floors are checked on
    min_t phi_s (non compensatory); a flag is raised when min phi_s < floor_s, whatever R_s says.  KPI-25 alone must not
    rank alternatives -- compare the components on a Pareto front (11.5).
    """
    if not weights_source or not str(weights_source).strip():
        raise ValueError("weights_source is required: the weights are a planner policy (ADR-049)")
    sectors = list(phi)
    if set(weights) != set(sectors):
        raise ValueError("weights and phi must cover the same sectors")
    w = np.array([float(weights[s]) for s in sectors])
    if np.any(w < 0.0) or not np.all(np.isfinite(w)) or abs(float(w.sum()) - 1.0) > 1e-9:
        raise ValueError("weights must be non-negative and sum to 1")
    if floors is not None and not set(floors) <= set(sectors):
        raise ValueError("floors refer to an unknown sector")
    series = {s: _as_series(phi[s], f"phi[{s}]") for s in sectors}
    lengths = {a.size for a in series.values()}
    if len(lengths) != 1:
        raise ValueError("all sectors must share one grid")
    base = {s: (np.ones_like(series[s]) if baseline is None else _as_series(baseline[s], f"baseline[{s}]")) for s in sectors}
    comps = {s: resilience_metrics(series[s], base[s], dt, theta) for s in sectors}
    p_comp = sum(wi * series[s] for wi, s in zip(w, sectors))
    pb_comp = sum(wi * base[s] for wi, s in zip(w, sectors))
    comp = resilience_metrics(p_comp, pb_comp, dt, theta)
    r_comp = float(sum(wi * comps[s]["R"] for wi, s in zip(w, sectors)))
    flags: dict[str, dict[str, Any]] = {}
    for s in sectors:
        floor = None if floors is None else floors.get(s)
        mn = float(series[s].min())
        flags[s] = {"floor": floor, "min_phi": mn, "violated": (floor is not None and mn < floor)}
    return {
        "R_comp": r_comp,
        "composite": comp,
        "components": comps,
        "weights": {s: float(wi) for s, wi in zip(sectors, w)},
        "weights_source": str(weights_source),
        "floor_flags": flags,
        "floors_ok": not any(f["violated"] for f in flags.values()),
        "R_min_sector": min(c["R"] for c in comps.values()),
        "note": "KPI-25 is compensatory; floors are not. Do not rank on R_comp alone (Pareto of components, 11.5).",
    }


def kpi25_toy_profiles(dt: float = 1e-3, T: float = 8.0) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """DOC-02 15.3 toy example (C), time in hours.

    electricity: instant drop to 0.5, linear recovery to 1 in 4 h;
    water: tank buffer of 1 h, then follows electricity with that 1 h lag (phi_w = 1 for t<1, phi_e(t-1) after);
    telecom: battery of 3 h, then tracks the present electricity level (phi_t = 1 for t<3, phi_e(t) after).
    """
    n = int(round(T / dt))
    t = np.arange(n + 1) * dt
    phi_e = recovery_profile("linear", t, 0.5, 4.0)
    phi_w = np.where(t < 1.0, 1.0, recovery_profile("linear", np.maximum(t - 1.0, 0.0), 0.5, 4.0))
    phi_t = np.where(t < 3.0, 1.0, phi_e)
    return t, {"electricity": phi_e, "water": phi_w, "telecom": phi_t}
