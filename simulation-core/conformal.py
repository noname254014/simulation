"""MOD-AI / MOD-VAL: conformal prediction, ACI, OOD distances, confidence score T and CUSUM (DOC-02 sections 14.8-14.9).

Section 14.8 -- split conformal
  * ``conformal_rank``      k = ceil((n+1)(1-alpha));  q_hat = s_(k) (k-th SMALLEST score), +inf when k > n.
  * ``fit_conformal``       the legacy API, now exact: the order statistic (no interpolation) and **no silent clipping** of the level
                            to 1 -- an under-sized calibration set yields q_hat = +inf and ``infinite=True`` (REQ-N-23).
  * ``coverage_distribution`` / ``coverage_sd_total`` / ``coverage_gate``   Beta(n+1-l, l) conditional coverage, sd_tot and the
                            one-sided TST-VAL-07 acceptance rule  c_hat >= 1 - alpha - z*sd_tot  (z = 2, U).
  * ``stratified_conformal`` per-class calibration; a class with n_b < ceil(1/alpha - 1) gets NO interval (REQ-N-23).
  * ``weighted_conformal_quantile`` covariate-shift weights (Tibshirani et al. 2019); equal weights = split conformal.
  * ``max_normalized_score`` / ``bonferroni_alpha``  vector outputs.
  * ``aci_step`` / ``aci_run`` / ``aci_guarantee_bound``  adaptive conformal inference (Gibbs-Candes 2021).  alpha_t is NOT clamped;
                            alpha_t < 1/(n+1) => the interval is the whole line (INF flag), alpha_t >= 1 => empty.  The ``clip_infinite``
                            variant is provided ONLY to reproduce the doc's counter-example; it breaks the guarantee and must not
                            feed a safety/confidence gate.
  * ``inf_rate_monitor``    operating rule: INF fraction > f_inf = 10 % in the window => conformal component red.
  * ``conformal_decision_gate``  auto-with-shield only if the LOWER bound of the benefit >= delta_act.

Section 14.9 -- confidence score, OOD, NIS, regime change
  * ``mahalanobis_d2``, ``chi2_quantile``, ``ood_detection_power``, ``hotelling_threshold``, ``hotelling_false_alarm_rate``.
  * ``confidence_score`` T = min_k (1 - b_k), absent components are dropped from the min and listed; ``ConfidenceMonitor`` (hysteresis).
  * ``cusum`` (Page 1954), ``siegmund_arl`` (Siegmund approximation), ``design_cusum_threshold``, AR(1) whitening helpers.

Everything except the distribution functions is plain stdlib; scipy is imported lazily (like ``assimilation``).
Status labels follow the spec: T = theory, C = reproduced by code, U = unvalidated default.
"""

from __future__ import annotations

import math
from typing import Any, Iterable, Sequence

_EPS = 1e-12

# --------------------------------------------------------------------------------------------- helpers


def _ceil(v: float) -> int:
    """ceil with a round-off guard: (n+1)(1-alpha) that is an integer up to 1e-12 must not be pushed up by float error."""
    return math.ceil(v - _EPS)


def _floor(v: float) -> int:
    return math.floor(v + _EPS)


def _check_alpha(alpha: float) -> float:
    a = float(alpha)
    if not (math.isfinite(a) and 0.0 < a < 1.0):
        raise ValueError("alpha must be in (0, 1)")
    return a


def _check_n(n: int) -> int:
    if int(n) != n or n < 1:
        raise ValueError("n must be a positive integer")
    return int(n)


def _finite_list(name: str, values: Iterable[float]) -> list[float]:
    out = [float(v) for v in values]
    if any(not math.isfinite(v) for v in out):
        raise ValueError(f"{name} must be finite")
    return out


# --------------------------------------------------------------------------------------------- split conformal (14.8.2)


def quantile(values: list[float], q: float) -> float:
    """Linear-interpolation quantile (numpy default).  NOT used by the conformal fit (which needs an order statistic)."""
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


def conformal_rank(n: int, alpha: float) -> int:
    """k = ceil((n+1)(1-alpha)); k > n means the interval is infinite."""
    return _ceil((_check_n(n) + 1) * (1.0 - _check_alpha(alpha)))


def min_calibration_size(alpha: float) -> int:
    """Smallest n with a finite interval: ceil(1/alpha - 1) = 9 (alpha .10), 19 (.05), 99 (.01)."""
    return max(1, _ceil(1.0 / _check_alpha(alpha) - 1.0))


def nonconformity_scores(y: Sequence[float], mu: Sequence[float], sigma: Sequence[float] | None = None) -> list[float]:
    """s_i = |y_i - mu_i| / sigma_i  (sigma = 1 when not normalised)."""
    if len(y) != len(mu) or (sigma is not None and len(sigma) != len(y)):
        raise ValueError("length mismatch")
    ys, ms = _finite_list("y", y), _finite_list("mu", mu)
    if sigma is None:
        return [abs(a - b) for a, b in zip(ys, ms)]
    ss = _finite_list("sigma", sigma)
    if any(s <= 0.0 for s in ss):
        raise ValueError("sigma must be positive")
    return [abs(a - b) / s for a, b, s in zip(ys, ms, ss)]


def fit_conformal(scores: list[float], alpha: float = 0.1) -> dict[str, Any]:
    """q_hat = s_(k), k = ceil((n+1)(1-alpha)); q_hat = +inf (``infinite=True``) when k > n.

    Legacy fix: the old code interpolated linearly at level k/n and clipped that level to 1 (a silent clip: an interval claiming
    1-alpha coverage with too few calibration points).  Keys q_hat, alpha, n_calibration, level are kept; ``level`` = k/n and may exceed 1.
    """
    s = sorted(_finite_list("scores", scores))
    n = len(s)
    if n == 0:
        raise ValueError("no calibration scores")
    a = _check_alpha(alpha)
    k = conformal_rank(n, a)
    infinite = k > n
    return {
        "q_hat": math.inf if infinite else s[k - 1],
        "alpha": a,
        "n_calibration": n,
        "k": k,
        "level": k / n,
        "infinite": infinite,
        "min_calibration_size": min_calibration_size(a),
    }


def predict_interval(yhat: float, q_hat: float, sigma: float = 1.0) -> tuple[float, float]:
    """[yhat - q*sigma, yhat + q*sigma]; q = +inf gives the whole line (flag INF, never a clipped number)."""
    if not (math.isfinite(sigma) and sigma > 0.0):
        raise ValueError("sigma must be positive and finite")
    if math.isinf(q_hat):
        return (-math.inf, math.inf)
    return (yhat - q_hat * sigma, yhat + q_hat * sigma)


def evaluate_coverage(intervals: list[tuple[float, float]], truths: list[float]) -> dict[str, Any]:
    """Empirical coverage and mean width.  Infinite intervals count as covering and are reported separately."""
    if len(intervals) != len(truths) or not intervals:
        raise ValueError("mismatched or empty inputs")
    covered = sum(1 for (lo, hi), y in zip(intervals, truths) if lo <= y <= hi)
    widths = [hi - lo for lo, hi in intervals]
    finite = [w for w in widths if math.isfinite(w)]
    return {
        "coverage": covered / len(intervals),
        "mean_width": sum(widths) / len(widths),
        "n": len(intervals),
        "n_infinite": len(widths) - len(finite),
        "finite_mean_width": (sum(finite) / len(finite)) if finite else None,
    }


# --------------------------------------------------------------------------------------------- coverage theory (14.8.2-14.8.3)


def coverage_distribution(n: int, alpha: float, quantiles: Sequence[float] = (0.05, 0.95)) -> dict[str, Any]:
    """Conditional coverage given the calibration set ~ Beta(n+1-l, l), l = floor((n+1) alpha)  (T: Vovk 2012; Lei et al. 2018)."""
    n = _check_n(n)
    a_ = _check_alpha(alpha)
    k = conformal_rank(n, a_)
    out: dict[str, Any] = {
        "n": n,
        "alpha": a_,
        "k": k,
        "lower_bound": 1.0 - a_,
        "upper_bound": 1.0 - a_ + 1.0 / (n + 1),
    }
    if k > n:
        out.update(finite=False, l=0, a=None, b=None, mean=1.0, sd=0.0, quantiles={q: 1.0 for q in quantiles})
        return out
    l = _floor((n + 1) * a_)
    a, b = n + 1 - l, l
    from scipy.stats import beta

    out.update(
        finite=True,
        l=l,
        a=a,
        b=b,
        mean=a / (a + b),
        sd=math.sqrt(a * b / ((a + b) ** 2 * (a + b + 1))),
        quantiles={q: float(beta.ppf(q, a, b)) for q in quantiles},
    )
    return out


def coverage_sd_total(n: int, m: int, alpha: float) -> dict[str, float]:
    """sd_tot = sqrt( (n+1-l) l / ((n+1)^2 (n+2)) + alpha(1-alpha)/m ): Beta (calibration set) + binomial (m test points)."""
    n = _check_n(n)
    m = _check_n(m)
    a_ = _check_alpha(alpha)
    l = _floor((n + 1) * a_)
    var_beta = (n + 1 - l) * l / ((n + 1) ** 2 * (n + 2))
    var_binom = a_ * (1.0 - a_) / m
    return {"sd_beta": math.sqrt(var_beta), "sd_binom": math.sqrt(var_binom), "sd_total": math.sqrt(var_beta + var_binom)}


def coverage_gate(c_hat: float, n: int, m: int, alpha: float, z: float = 2.0) -> dict[str, Any]:
    """TST-VAL-07 (proposed, z is U): pass iff c_hat >= 1 - alpha - z * sd_tot (one-sided: under-coverage is the failure).

    Over-coverage is not a failure of validity; it is reported through ``conservative`` (width must be checked instead).
    """
    c = float(c_hat)
    if not (math.isfinite(c) and 0.0 <= c <= 1.0):
        raise ValueError("c_hat must be in [0, 1]")
    if not (math.isfinite(z) and z >= 0.0):
        raise ValueError("z must be non-negative")
    n = _check_n(n)
    a_ = _check_alpha(alpha)
    n_min = min_calibration_size(a_)
    sd = coverage_sd_total(n, m, a_)
    lower = 1.0 - a_ - z * sd["sd_total"]
    if n < n_min:
        return {"passed": False, "status": "insufficient_calibration_data", "n_min": n_min, "lower_limit": lower, **sd}
    return {
        "passed": c >= lower,
        "status": "pass" if c >= lower else "undercoverage",
        "lower_limit": lower,
        "conservative": c > 1.0 - a_ + z * sd["sd_total"],
        "n_min": n_min,
        "z": z,
        **sd,
    }


def stratified_conformal(scores_by_stratum: dict[str, Sequence[float]], alpha: float = 0.1) -> dict[str, dict[str, Any]]:
    """Per-class calibration (14.8.4).  A class with n_b < ceil(1/alpha - 1) gets no interval (REQ-N-23), not an infinite one."""
    a_ = _check_alpha(alpha)
    n_min = min_calibration_size(a_)
    out: dict[str, dict[str, Any]] = {}
    for name, sc in scores_by_stratum.items():
        n_b = len(sc)
        if n_b < n_min:
            out[name] = {
                "status": "insufficient_calibration_data",
                "n": n_b,
                "n_min": n_min,
                "message": "không đủ dữ liệu hiệu chuẩn cho lớp này",
            }
        else:
            out[name] = {"status": "ok", "n": n_b, "n_min": n_min, **fit_conformal(list(sc), a_)}
    return out


def thin_one_per_run(records: Sequence[tuple[Any, Any, float]]) -> list[float]:
    """One residual per (scenario, seed) to keep calibration scores exchangeable (14.8.3 c / 14.8.4): the FIRST record of each run
    in input order -- a rule fixed before looking at the values, so the selection cannot bias the scores."""
    seen: set[tuple[Any, Any]] = set()
    out: list[float] = []
    for scenario, seed, score in records:
        key = (scenario, seed)
        if key not in seen:
            seen.add(key)
            out.append(float(score))
    return out


def weighted_conformal_quantile(scores: Sequence[float], weights: Sequence[float], test_weight: float, alpha: float) -> float:
    """Covariate-shift conformal (T: Tibshirani et al. 2019): (1-alpha)-quantile of  sum p_i delta_{s_i} + p_{n+1} delta_{+inf},
    p_i = w_i / (sum w + w_test).  Equal weights reproduce split conformal exactly."""
    if len(scores) != len(weights) or not scores:
        raise ValueError("scores and weights must have the same non-zero length")
    a_ = _check_alpha(alpha)
    s = _finite_list("scores", scores)
    w = _finite_list("weights", weights)
    tw = float(test_weight)
    if any(v < 0.0 for v in w) or not (math.isfinite(tw) and tw >= 0.0) or sum(w) + tw <= 0.0:
        raise ValueError("weights must be non-negative with a positive total")
    total = sum(w) + tw
    cum = 0.0
    for score, wi in sorted(zip(s, w)):
        cum += wi / total
        if cum >= 1.0 - a_ - _EPS:
            return score
    return math.inf


def max_normalized_score(residuals: Sequence[float], sigmas: Sequence[float]) -> float:
    """Vector output (14.8.4): s = max_j |r_j| / sigma_j."""
    return max(nonconformity_scores(list(residuals), [0.0] * len(residuals), list(sigmas)))


def bonferroni_alpha(alpha: float, m: int) -> float:
    """Per-coordinate level alpha/m (conservative joint coverage 1 - alpha)."""
    return _check_alpha(alpha) / _check_n(m)


# --------------------------------------------------------------------------------------------- ACI (14.8.5)


def aci_guarantee_bound(alpha1: float, gamma: float, T: int) -> float:
    """|mean err - alpha| <= (max(alpha_1, 1 - alpha_1) + gamma) / (gamma T)  for ANY sequence (Gibbs-Candes 2021)."""
    if not (math.isfinite(gamma) and gamma > 0.0):
        raise ValueError("gamma must be positive")
    return (max(alpha1, 1.0 - alpha1) + gamma) / (gamma * _check_n(T))


def aci_step(alpha_t: float, err: int, alpha: float, gamma: float) -> float:
    """alpha_{t+1} = alpha_t + gamma (alpha - err_t); alpha_t is deliberately NOT clamped to [0, 1]."""
    if err not in (0, 1):
        raise ValueError("err must be 0 or 1")
    return alpha_t + gamma * (alpha - err)


def aci_interval_status(alpha_t: float, n: int) -> str:
    """'empty' (alpha_t >= 1), 'infinite' (alpha_t < 1/(n+1), flag INF) or 'finite'."""
    n = _check_n(n)
    if alpha_t >= 1.0:
        return "empty"
    if alpha_t <= 0.0:
        return "infinite"
    return "infinite" if conformal_rank(n, alpha_t) > n else "finite"


def aci_run(
    calibration_scores: Sequence[float],
    test_scores: Sequence[float],
    alpha: float = 0.1,
    gamma: float = 0.005,
    alpha1: float | None = None,
    clip_infinite: bool = False,
) -> dict[str, Any]:
    """Run ACI on a stream of test nonconformity scores (the calibration set stays fixed, as in the doc's experiment G).

    err_t = 1 iff the score exceeds the half-width q_t of C_t(alpha_t); an infinite interval never errs, an empty one always does.
    ``clip_infinite=True`` replaces +inf by the largest calibration score (the popular "clipped" variant): it violates the
    guarantee and is available only to reproduce the counter-example of 14.8.5 -- NEVER use it for a safety or confidence gate.
    """
    a_ = _check_alpha(alpha)
    if not (math.isfinite(gamma) and gamma > 0.0):
        raise ValueError("gamma must be positive")
    cal = sorted(_finite_list("calibration_scores", calibration_scores))
    ts = _finite_list("test_scores", test_scores)
    n, T = len(cal), len(ts)
    if n == 0 or T == 0:
        raise ValueError("empty input")
    at = a_ if alpha1 is None else float(alpha1)
    first = at
    errs: list[int] = []
    alphas: list[float] = []
    widths: list[float] = []
    n_inf = n_empty = 0
    for s in ts:
        alphas.append(at)
        if at >= 1.0:
            n_empty += 1
            err = 1
        else:
            k = max(1, conformal_rank(n, at)) if at > 0.0 else n + 1
            if k > n:
                if clip_infinite:
                    q = cal[-1]
                    err = int(s > q)
                    widths.append(2.0 * q)
                else:
                    n_inf += 1
                    err = 0
            else:
                q = cal[k - 1]
                err = int(s > q)
                widths.append(2.0 * q)
        errs.append(err)
        at = aci_step(at, err, a_, gamma)
    miscoverage = sum(errs) / T
    return {
        "err": errs,
        "alpha_path": alphas,
        "miscoverage": miscoverage,
        "n_infinite": n_inf,
        "n_empty": n_empty,
        "infinite_fraction": n_inf / T,
        "finite_mean_width": (sum(widths) / len(widths)) if widths else None,
        "deviation": abs(miscoverage - a_),
        "bound": aci_guarantee_bound(first, gamma, T),
        "clip_infinite": clip_infinite,
    }


def inf_rate_monitor(inf_flags: Sequence[bool], f_inf: float = 0.10) -> dict[str, Any]:
    """Operating rule (U for f_inf): INF fraction in the window > f_inf => conformal component red + recalibration request.
    The UI shows 'không thể định lượng — ngoài miền hiệu chuẩn', never '+-inf' or a clipped number (REQ-N-23)."""
    if not inf_flags:
        raise ValueError("empty window")
    rate = sum(1 for f in inf_flags if f) / len(inf_flags)
    red = rate > f_inf
    return {
        "inf_rate": rate,
        "red": red,
        "actions": ["conformal_component_red", "request_recalibration", "ui_cannot_quantify_out_of_calibration_domain"] if red else [],
    }


def conformal_decision_gate(delta_hat: float, q_hat: float, delta_act: float) -> dict[str, Any]:
    """14.8.6: auto-with-shield only if the LOWER bound delta_hat - q_hat >= delta_act (U); otherwise degrade to 'suggest'."""
    lower = -math.inf if math.isinf(q_hat) else delta_hat - q_hat
    ok = lower >= delta_act
    return {
        "mode": "auto-with-shield" if ok else "suggest",
        "lower_bound": lower,
        "label": None if ok else "lợi ích chưa chắc chắn",
    }


# --------------------------------------------------------------------------------------------- Mahalanobis / chi2 / Hotelling (14.9.2)


def mahalanobis_d2(x: Sequence[float], mu: Sequence[float], cov: Sequence[Sequence[float]]) -> float:
    """d^2 = (x - mu)' Sigma^{-1} (x - mu), via a Cholesky factor (Sigma must be symmetric positive definite)."""
    import numpy as np

    xv, mv, c = np.asarray(x, float), np.asarray(mu, float), np.asarray(cov, float)
    d = xv.size
    if mv.shape != xv.shape or c.shape != (d, d):
        raise ValueError("dimension mismatch")
    if not (np.all(np.isfinite(xv)) and np.all(np.isfinite(mv)) and np.all(np.isfinite(c))):
        raise ValueError("inputs must be finite")
    if not np.allclose(c, c.T, rtol=1e-9, atol=1e-12):
        raise ValueError("covariance must be symmetric")
    try:
        chol = np.linalg.cholesky(c)
    except np.linalg.LinAlgError as exc:
        raise ValueError("covariance must be positive definite") from exc
    y = np.linalg.solve(chol, xv - mv)
    return float(y @ y)


def chi2_quantile(p: float, d: int) -> float:
    if not (0.0 < p < 1.0):
        raise ValueError("p must be in (0, 1)")
    from scipy.stats import chi2

    return float(chi2.ppf(p, _check_n(d)))


def ood_detection_power(d: int, noncentrality: float, level: float = 0.95) -> float:
    """P(d^2 > chi2_d(level)) when the context is shifted: d^2 ~ noncentral chi2_d(lambda), lambda = sum (shift_i/sigma_i)^2."""
    if not (math.isfinite(noncentrality) and noncentrality >= 0.0):
        raise ValueError("noncentrality must be non-negative")
    from scipy.stats import ncx2

    return float(ncx2.sf(chi2_quantile(level, d), _check_n(d), noncentrality))


def hotelling_threshold(n: int, d: int, alpha: float = 0.05) -> float:
    """Exact (1-alpha) threshold of d^2 for a NEW point when mu, Sigma are estimated from n samples:
    n(n-d)/(d(n^2-1)) d^2 ~ F_{d, n-d}  (T: Hotelling)."""
    d = _check_n(d)
    if int(n) != n or n <= d:
        raise ValueError("need n > d")
    from scipy.stats import f

    return float(f.ppf(1.0 - _check_alpha(alpha), d, n - d)) * d * (n * n - 1) / (n * (n - d))


def hotelling_false_alarm_rate(n: int, d: int, threshold: float) -> float:
    """P(d^2 > threshold) for a new in-distribution point when mu, Sigma are estimated from n samples
    (the false-alarm rate incurred by wrongly using the chi2_d quantile as `threshold`)."""
    d = _check_n(d)
    if int(n) != n or n <= d:
        raise ValueError("need n > d")
    if not (math.isfinite(threshold) and threshold >= 0.0):
        raise ValueError("threshold must be non-negative")
    from scipy.stats import f

    return float(f.sf(threshold * n * (n - d) / (d * (n * n - 1)), d, n - d))


# --------------------------------------------------------------------------------------------- confidence score T (14.9.1)

COMPONENT_ORDER = (
    "ensemble_cv",
    "mahalanobis_d2",
    "nis_ratio",
    "conservation",
    "shield_reject_rate",
    "conformal_inf_rate",
    "regime_change",
)
# green -> red starting points (U, stored in DAT-PRM-16); the Mahalanobis pair depends on the context dimension d.
_FIXED_THRESHOLDS: dict[str, tuple[float, float]] = {
    "ensemble_cv": (0.05, 0.15),
    "nis_ratio": (1.0, 2.0),
    "conservation": (0.1, 1.0),
    "shield_reject_rate": (0.01, 0.10),
    "conformal_inf_rate": (0.02, 0.10),
    "regime_change": (0.0, 1.0),
}


def default_thresholds(d_context: int | None = None) -> dict[str, tuple[float, float]]:
    out = dict(_FIXED_THRESHOLDS)
    if d_context is not None:
        out["mahalanobis_d2"] = (chi2_quantile(0.95, d_context), chi2_quantile(0.99, d_context))
    return {k: out[k] for k in COMPONENT_ORDER if k in out}


def ensemble_cv(values: Sequence[float], eps: float = 1e-9) -> float:
    """CV = s_ens / (|mean| + eps) of the ensemble KPI forecast; needs >= 5 members (otherwise the component is absent)."""
    v = _finite_list("values", values)
    if len(v) < 5:
        raise ValueError("ensemble CV needs at least 5 members")
    mean = sum(v) / len(v)
    s = math.sqrt(sum((x - mean) ** 2 for x in v) / (len(v) - 1))
    return s / (abs(mean) + eps)


def confidence_score(
    values: dict[str, float | None],
    thresholds: dict[str, tuple[float, float]] | None = None,
    d_context: int | None = None,
) -> dict[str, Any]:
    """T = min over available components of (1 - b_k), b_k = clip((x_k - g_k)/(rho_k - g_k), 0, 1)  ("weakest link", 14.9.1).

    Absent components (value None / missing) are excluded from the min -- never counted as 0 -- and listed in ``absent``.
    A non-finite value is a broken component: b = 1 (T = 0) and it is listed in ``nonfinite`` (conservative, not silent).
    T is an advisory heuristic indicator, not a probability (ADR-020).
    """
    unknown = sorted(set(values) - set(COMPONENT_ORDER))
    if unknown:
        raise ValueError(f"unknown components: {unknown}")
    thr = dict(thresholds) if thresholds is not None else default_thresholds(d_context)
    b: dict[str, float] = {}
    nonfinite: list[str] = []
    for name in COMPONENT_ORDER:
        x = values.get(name)
        if x is None:
            continue
        if name not in thr:
            raise ValueError(f"no thresholds for {name} (pass d_context for mahalanobis_d2)")
        g, rho = thr[name]
        if not rho > g:
            raise ValueError(f"{name}: red threshold must exceed green threshold")
        if not math.isfinite(x):
            b[name] = 1.0
            nonfinite.append(name)
            continue
        b[name] = min(1.0, max(0.0, (x - g) / (rho - g)))
    absent = [n for n in COMPONENT_ORDER if n not in b]
    if not b:
        return {"T": None, "status": "no_components", "b": {}, "dominant": None, "absent": absent, "nonfinite": []}
    dominant = max(b, key=lambda k: (b[k], -COMPONENT_ORDER.index(k)))  # largest b; ties -> earliest in table order
    return {"T": 1.0 - b[dominant], "status": "ok", "b": b, "dominant": dominant, "absent": absent, "nonfinite": nonfinite}


class ConfidenceMonitor:
    """Autonomy gating with hysteresis (theta_low = 0.5, theta_crit = 0.3, theta_up = 0.6; all U).

    ok -> low when T < theta_low (event E-VAL-006, advisory: the run is NOT stopped); low -> ok only when T >= theta_up;
    critical when T < theta_crit, left again only at T >= theta_low (-> low, or -> ok if T >= theta_up) (U).  KPI-15 = fraction of steps with T >= theta_low.
    """

    def __init__(self, theta_low: float = 0.5, theta_crit: float = 0.3, theta_up: float = 0.6) -> None:
        if not (0.0 <= theta_crit <= theta_low <= theta_up <= 1.0):
            raise ValueError("need 0 <= theta_crit <= theta_low <= theta_up <= 1")
        self.theta_low, self.theta_crit, self.theta_up = theta_low, theta_crit, theta_up
        self.state = "ok"
        self.history: list[float] = []

    def update(self, T: float | None) -> dict[str, Any]:
        prev = self.state
        if T is not None:
            if not (math.isfinite(T) and 0.0 <= T <= 1.0):
                raise ValueError("T must be in [0, 1]")
            self.history.append(T)
            if T < self.theta_crit:
                self.state = "critical"
            elif self.state == "critical":
                if T >= self.theta_up:
                    self.state = "ok"
                elif T >= self.theta_low:
                    self.state = "low"
            elif self.state == "ok":
                if T < self.theta_low:
                    self.state = "low"
            elif T >= self.theta_up:  # state == "low"
                self.state = "ok"
        event = "E-VAL-006" if (prev == "ok" and self.state != "ok") else None
        return {"state": self.state, "event": event, "advisory": self.state != "ok"}

    def kpi15(self) -> float | None:
        if not self.history:
            return None
        return sum(1 for t in self.history if t >= self.theta_low) / len(self.history)


# --------------------------------------------------------------------------------------------- CUSUM (14.9.4)

SIEGMUND_SHIFT = 1.166


def cusum(z: Sequence[float], kappa: float = 0.5, h: float = 5.0, stop_at_alarm: bool = False) -> dict[str, Any]:
    """Page (1954) one-sided CUSUM: S_k = max(0, S_{k-1} + z_k - kappa), alarm when S_k >= h.  Detects an INCREASE of the mean;
    run it on -z as well to detect a decrease.  ``alarm_index`` is the 0-based index of the first alarm (None if none)."""
    if not (math.isfinite(kappa) and kappa >= 0.0 and math.isfinite(h) and h > 0.0):
        raise ValueError("need kappa >= 0 and h > 0")
    s = 0.0
    path: list[float] = []
    alarms: list[int] = []
    for i, v in enumerate(_finite_list("z", z)):
        s = max(0.0, s + v - kappa)
        path.append(s)
        if s >= h:
            alarms.append(i)
            if stop_at_alarm:
                break
    return {"S": path, "alarm_index": alarms[0] if alarms else None, "alarms": alarms, "alarm": bool(alarms)}


def cusum_two_sided(z: Sequence[float], kappa: float = 0.5, h: float = 5.0) -> dict[str, Any]:
    up, down = cusum(z, kappa, h), cusum([-v for v in z], kappa, h)
    firsts = [a for a in (up["alarm_index"], down["alarm_index"]) if a is not None]
    return {"up": up, "down": down, "alarm_index": min(firsts) if firsts else None, "alarm": bool(firsts)}


def siegmund_arl(delta: float, kappa: float, h: float) -> float:
    """ARL(delta) ~ (exp(-2Db) + 2Db - 1) / (2 D^2),  D = delta - kappa,  b = h + 1.166  (T: Siegmund).  delta = 0 gives ARL_0.
    D -> 0 gives b^2 (the limit)."""
    if not (math.isfinite(kappa) and kappa >= 0.0 and math.isfinite(h) and h > 0.0 and math.isfinite(delta)):
        raise ValueError("need finite delta and kappa >= 0, h > 0")
    b = h + SIEGMUND_SHIFT
    D = delta - kappa
    if D == 0.0:
        return b * b
    x = 2.0 * D * b
    # e^{-x} + x - 1 suffers catastrophic cancellation for small |x| (D -> 0): use the series there, expm1 elsewhere
    if abs(x) < 1e-3:
        num = x * x * (0.5 - x / 6.0 + x * x / 24.0 - x**3 / 120.0)
    else:
        num = math.expm1(-x) + x
    return num / (2.0 * D * D)


def design_cusum_threshold(arl0: float, kappa: float = 0.5, two_sided: bool = False) -> float:
    """Solve ARL_0(h) = arl0 for h (monotone in h).  ``two_sided=True`` designs each side for 2*arl0 (two-sided ARL_0 ~ half)."""
    if not (math.isfinite(arl0) and arl0 > 1.0 and math.isfinite(kappa) and kappa > 0.0):
        raise ValueError("need arl0 > 1 and kappa > 0")
    target = 2.0 * arl0 if two_sided else arl0
    lo, hi = 1e-9, 1.0
    while siegmund_arl(0.0, kappa, hi) < target:
        hi *= 2.0
        if hi > 1e6:
            raise ValueError("target ARL_0 unreachable")
    if siegmund_arl(0.0, kappa, lo) > target:
        raise ValueError("ARL_0 too small for this kappa")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if siegmund_arl(0.0, kappa, mid) < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def lag1_autocorrelation(z: Sequence[float]) -> float:
    v = _finite_list("z", z)
    if len(v) < 3:
        raise ValueError("need at least 3 values")
    m = sum(v) / len(v)
    den = sum((x - m) ** 2 for x in v)
    if den == 0.0:
        raise ValueError("constant series")
    return sum((v[i] - m) * (v[i + 1] - m) for i in range(len(v) - 1)) / den


def whiten_ar1(z: Sequence[float], phi: float | None = None) -> list[float]:
    """Standardised AR(1) innovations e_k = (z_k - phi z_{k-1}) / sqrt(1 - phi^2); e_1 = z_1.  Autocorrelated residuals make
    the true ARL_0 much smaller than the formula (clustered false alarms): whiten (or sub-sample) before CUSUM."""
    v = _finite_list("z", z)
    p = lag1_autocorrelation(v) if phi is None else float(phi)
    if not (-1.0 < p < 1.0):
        raise ValueError("|phi| must be < 1")
    scale = math.sqrt(1.0 - p * p)
    return v[:1] + [(v[i] - p * v[i - 1]) / scale for i in range(1, len(v))]
