"""MOD-UQ: intervention comparison, common random numbers, MDE, multiple comparisons, attribution (DOC-02 section 12.7).

* ``compare`` = procedure COMPARE: the same spawned seed drives the no-intervention run and the branch (common random numbers,
  CRN) -> paired differences d_r, mean(d) +- t s_d / sqrt(R), effect size mean(d)/s_d, MDE.  R is an *input*: a comparison claim
  needs a pre-registered R (sequential stopping, ``uq.ensemble``, is refused for comparisons).
* ``crn_variance`` / ``mde`` / ``pairs_for_half_width``: Var(dbar) = 2 sigma^2 (1 - rho) / R and the sample-size arithmetic
  (doc example: rho = 0.9173, Var(d) = 17.79 vs 213.38, 69 vs 820 pairs, MDE(30) = 2.157 vs 7.472).
* ``entity_rng``: one stream per (module, entity kind, entity id) so that adding an intervention does not shift the draws of
  unaffected entities (DAT-PRM-15); with a single shared stream rho collapses towards 0 and CRN is lost (tested).
* ``holm_bonferroni`` and ``attribution_check`` (the three conditions for "A causes B").
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Any, Callable, Sequence

import numpy as np
from scipy import stats

import uq

_PATHWAY = re.compile(r"^C(1[0-4]|[1-9])$")  # coupling-map edges C1..C14 of [01 3.4]


# --------------------------------------------------------------------------- common random numbers
def entity_seed(master: int, module: str, kind: str, entity_id: Any) -> int:
    """64-bit seed of the stream keyed by (module, entity kind, entity id) under ``master`` (SHA-256, prefix "crn")."""
    text = "|".join(["crn", str(int(master)), str(module), str(kind), str(entity_id)])
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


def entity_rng(master: int, module: str, kind: str, entity_id: Any) -> np.random.Generator:
    return np.random.default_rng(entity_seed(master, module, kind, entity_id))


def crn_variance(sigma2: float, rho: float, R: int) -> float:
    """Var(dbar) = 2 sigma^2 (1 - rho) / R for two branches of equal variance sigma^2 and correlation rho."""
    if not (sigma2 >= 0.0 and -1.0 <= rho <= 1.0 and R >= 1):
        raise ValueError("need sigma^2 >= 0, |rho| <= 1, R >= 1")
    return 2.0 * sigma2 * (1.0 - rho) / R


def crn_gain(rho: float) -> float:
    """Variance reduction factor 1/(1 - rho) of the paired difference against independent branches."""
    if not (-1.0 <= rho < 1.0):
        raise ValueError("rho must be in [-1, 1)")
    return 1.0 / (1.0 - rho)


def pairs_for_half_width(s_d: float, h: float, conf: float = 0.95, normal: bool = False) -> int:
    """Pairs R with half-width h on the mean difference.  ``normal=True`` uses z (the doc: 69 CRN vs 820 independent);
    the default uses the t quantile (``uq.runs_for_half_width``)."""
    if normal:
        if not (s_d >= 0.0 and h > 0.0):
            raise ValueError("need s_d >= 0 and h > 0")
        z = float(stats.norm.ppf(0.5 + conf / 2.0))
        return max(2, math.ceil((z * s_d / h) ** 2))
    return uq.runs_for_half_width(s_d, h, conf)


def mde(s_d: float, R: int, alpha: float = 0.05, power: float = 0.80) -> float:
    """Minimum detectable effect (z_{1-alpha/2} + z_{power}) s_d / sqrt(R)  (R = 30: 2.157 under CRN, 7.472 independent)."""
    if not (s_d >= 0.0 and R >= 1 and 0.0 < alpha < 1.0 and 0.0 < power < 1.0):
        raise ValueError("need s_d >= 0, R >= 1 and alpha, power in (0, 1)")
    return float((stats.norm.ppf(1.0 - alpha / 2.0) + stats.norm.ppf(power)) * s_d / math.sqrt(R))


# --------------------------------------------------------------------------- COMPARE
def paired_stats(y0: Sequence[float], y1: Sequence[float], conf: float = 0.95) -> dict[str, Any]:
    """d_r = Y1_r - Y0_r;  mean(d) +- t_{1-alpha/2,R-1} s_d/sqrt(R);  effect size mean(d)/s_d;  rho = corr(Y0, Y1)."""
    a, b = np.asarray(y0, dtype=float), np.asarray(y1, dtype=float)
    if a.shape != b.shape or a.ndim != 1 or a.size < 2 or not (np.all(np.isfinite(a)) and np.all(np.isfinite(b))):
        raise ValueError("need two equally long finite vectors with R >= 2 pairs")
    d = b - a
    ci = uq.mean_ci(d, conf)
    s_d = ci["s"]
    rho = float(np.corrcoef(a, b)[0, 1]) if a.std() > 0.0 and b.std() > 0.0 else float("nan")
    return {
        "R": int(d.size), "mean_diff": ci["mean"], "s_d": s_d, "se": ci["se"], "ci_low": ci["ci_low"], "ci_high": ci["ci_high"], "conf": conf,
        "effect_size": ci["mean"] / s_d if s_d > 0.0 else math.copysign(math.inf, ci["mean"]) if ci["mean"] != 0.0 else 0.0,
        "ci_excludes_zero": bool(ci["ci_low"] > 0.0 or ci["ci_high"] < 0.0), "rho": rho, "diffs": d,
    }


def compare(
    run_control: Callable[[np.random.SeedSequence], float],
    run_treated: Callable[[np.random.SeedSequence], float],
    master_seed: int,
    R: int,
    *,
    crn: bool = True,
    conf: float = 0.95,
    alpha: float = 0.05,
    power: float = 0.80,
) -> dict[str, Any]:
    """COMPARE(scn, int_set, master, R): R pairs with a fixed, pre-registered R.

    ``run_control(seed)`` is the no-intervention run, ``run_treated(seed)`` the branch from the checkpoint at the intervention time
    (REQ-F-22).  CRN: both receive the *same* child of ``SeedSequence(master).spawn(R)``; ``crn=False`` gives the branch an
    independent child (used to measure the variance reduction).
    """
    if int(R) != R or R < 2:
        raise ValueError("R must be a fixed integer >= 2 chosen before the runs")
    kids = np.random.SeedSequence(int(master_seed)).spawn(2 * R)
    y0 = [float(run_control(kids[r])) for r in range(R)]
    y1 = [float(run_treated(kids[r] if crn else kids[R + r])) for r in range(R)]
    st = paired_stats(y0, y1, conf)
    st.update({"y0": y0, "y1": y1, "crn": crn, "mde": mde(st["s_d"], R, alpha, power), "R_preregistered": True})
    return st


# --------------------------------------------------------------------------- multiple comparisons and attribution
def holm_bonferroni(pvalues: Sequence[float], alpha: float = 0.05) -> dict[str, Any]:
    """Holm-Bonferroni: sorted p_(i) is compared with alpha/(K - i + 1) (i = 1..K); stop at the first failure.

    K = 4: thresholds 0.0125, 0.0167, 0.025, 0.05; p = (0.004, 0.018, 0.030, 0.20) rejects only the first hypothesis.
    """
    p = np.asarray(pvalues, dtype=float)
    if p.ndim != 1 or p.size < 1 or np.any(p < 0.0) or np.any(p > 1.0) or not np.all(np.isfinite(p)):
        raise ValueError("p-values must be a non-empty finite vector in [0, 1]")
    K = p.size
    order = np.argsort(p, kind="stable")
    thr = np.array([alpha / (K - i) for i in range(K)])  # i is 0-based: alpha/(K-i0)
    rejected = np.zeros(K, dtype=bool)
    for rank, idx in enumerate(order):
        if p[idx] <= thr[rank]:
            rejected[idx] = True
        else:
            break
    return {"thresholds": thr.tolist(), "rejected": rejected.tolist(), "n_rejected": int(rejected.sum()), "order": order.tolist(), "alpha": alpha}


def attribution_check(
    *,
    ci_low: float,
    ci_high: float,
    R_preregistered: bool,
    effect: float,
    noise_floor: float,
    sigma_delta: float,
    pathway: Sequence[str] = (),
    v3_passed: bool = False,
) -> dict[str, Any]:
    """"A causes B" may be reported only if ALL hold: (i) the paired CI excludes 0 with R fixed in advance, (ii) |effect| exceeds
    the numerical noise floor (error budget 2.5) AND the model-error band sigma_delta, (iii) a propagation path in the coupling
    map (C1..C14) explains it.  The conclusion is conditional on the validity domain and is about reality only after V3."""
    if ci_low > ci_high or noise_floor < 0.0 or sigma_delta < 0.0:
        raise ValueError("invalid interval or negative noise floor / sigma_delta")
    bad = [c for c in pathway if not _PATHWAY.match(str(c))]
    if bad:
        raise ValueError(f"unknown coupling edges {bad}; expected C1..C14")
    c1 = bool(R_preregistered and (ci_low > 0.0 or ci_high < 0.0))
    c2 = bool(abs(effect) > noise_floor and abs(effect) > sigma_delta)
    c3 = len(pathway) > 0
    reasons = []
    if not R_preregistered:
        reasons.append("R was not fixed in advance (sequential stopping inflates false positives)")
    elif not c1:
        reasons.append("paired CI contains 0")
    if not c2:
        reasons.append("effect does not exceed the numerical noise floor and the model-error band")
    if not c3:
        reasons.append("no propagation path in the coupling map")
    allowed = c1 and c2 and c3
    return {
        "causal_claim_allowed": allowed, "conditions": {"ci_excludes_zero_prereg": c1, "above_noise_and_model_error": c2, "pathway_in_coupling_map": c3},
        "reasons": reasons, "conditional_on_validity_domain": True, "valid_for_reality": bool(allowed and v3_passed),
    }
