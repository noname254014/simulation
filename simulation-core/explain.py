"""Explanations of Cortex proposals (DOC-02 section 14.12, TST-AI-07, REQ-F-34, ADR-040).

Every proposal carries a reason and references to its evidence:

* LinUCB: the score is an exact, additive decomposition  theta_hat_a . x = sum_j theta_hat_{a,j} x_j  plus the confidence
  bonus  alpha sqrt(x' A_a^-1 x)  (label ``exact``: a pure function of the arm's sufficient statistics);
* GNC (gated, modulated graph cell): attributions are computed *after the fact* with integrated gradients or occlusion and are
  labelled ``post_hoc`` ("hau nghiem"): they describe the trained function, they are not causal claims (the attribution
  rule of 12.8 is what a causal statement needs);
* every ``evidence_ref`` must resolve to a registered payload whose SHA-256 still matches (tamper-evident), otherwise the
  decision record fails ``check_explanations``.

The decision record has the ADR-040 fields: decision_id, H(o_k), model_version, cands, rationale, evidence_refs.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any, Callable, Mapping, Sequence

import numpy as np

EXACT = "exact"
POST_HOC = "post_hoc"  # "hau nghiem"
_REF_RE = re.compile(r"^[a-z][a-z0-9_-]*:[A-Za-z0-9_.@/#-]+$")


def _canon(obj: Any) -> Any:
    if isinstance(obj, np.ndarray):
        return [_canon(v) for v in obj.tolist()]
    if isinstance(obj, (np.floating, np.integer)):
        return obj.item()
    if isinstance(obj, Mapping):
        return {str(k): _canon(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_canon(v) for v in obj]
    return obj


def canonical_hash(obj: Any) -> str:
    """SHA-256 of the canonical JSON (sorted keys, no NaN/Inf, no whitespace): the H(o_k) of ADR-040."""
    text = json.dumps(_canon(obj), sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(text.encode()).hexdigest()


# =============================================================================================================
# evidence references
# =============================================================================================================
class EvidenceRegistry:
    """Registry of evidence payloads addressed by ``kind:id`` references.  It keeps a *reference* to the registered object and its
    SHA-256; ``resolve`` re-hashes the object, so a reference to evidence that was altered after the decision does not resolve."""

    def __init__(self) -> None:
        self._payload: dict[str, Any] = {}
        self._hash: dict[str, str] = {}

    def register(self, ref: str, payload: Any) -> str:
        if not _REF_RE.match(ref):
            raise ValueError(f"evidence_ref {ref!r} must look like 'kind:id'")
        digest = canonical_hash(payload)
        if ref in self._hash:
            if self._hash[ref] != digest:
                raise ValueError(f"evidence_ref {ref!r} already registered with different content")
            return digest  # idempotent: the first stored object stays the evidence
        self._payload[ref], self._hash[ref] = payload, digest
        return digest

    def resolve(self, ref: str) -> dict[str, Any] | None:
        if ref not in self._payload or canonical_hash(self._payload[ref]) != self._hash[ref]:
            return None
        return {"ref": ref, "payload": self._payload[ref], "sha256": self._hash[ref]}

    def __contains__(self, ref: str) -> bool:
        return self.resolve(ref) is not None


# =============================================================================================================
# LinUCB: exact decomposition
# =============================================================================================================
def linucb_explanation(bandit: Any, arm: int, x: Sequence[float], feature_names: Sequence[str] | None = None,
                       top_k: int | None = None) -> dict[str, Any]:
    """score_a(x) = sum_j theta_hat_{a,j} x_j + alpha sqrt(x' A_a^-1 x).  ``terms`` lists the per-feature contributions
    theta_hat_{a,j} x_j (sorted by |contribution|, ties by feature index); ``mean`` is their exact sum (checked) and ``bonus`` the
    confidence term.  For Thompson sampling only the posterior-mean part is explained and ``sampling_scale`` = v sqrt(q)."""
    xv = bandit._check_x(x)
    sc = bandit.scores(xv, allowed=[arm])
    theta = bandit.theta_hat(arm)
    names = list(feature_names) if feature_names is not None else [f"x{j}" for j in range(bandit.dim)]
    if len(names) != bandit.dim:
        raise ValueError("feature_names must match the context dimension")
    contrib = theta * xv
    order = sorted(range(bandit.dim), key=lambda j: (-abs(contrib[j]), j))
    if top_k is not None:
        order = order[: max(0, int(top_k))]
    terms = [{"feature": names[j], "x": float(xv[j]), "theta": float(theta[j]), "contribution": float(contrib[j])} for j in order]
    mean, q = float(sc["mean"][0]), float(sc["q"][0])
    if not math.isclose(float(contrib.sum()), mean, rel_tol=1e-9, abs_tol=1e-12):
        raise AssertionError("decomposition does not add up")  # cannot happen: mean = theta . x by construction
    out: dict[str, Any] = {"label": EXACT, "policy": bandit.policy, "arm": int(arm), "mean": mean, "q": q, "terms": terms,
                           "terms_shown": len(terms), "step": bandit.step}
    if bandit.policy == "linucb":
        out.update(bonus=bandit.alpha * math.sqrt(max(0.0, q)), alpha=bandit.alpha, score=mean + bandit.alpha * math.sqrt(max(0.0, q)))
    else:
        out.update(bonus=None, sampling_scale=bandit.v * math.sqrt(max(0.0, q)), score=float(sc["score"][0]),
                   note="posterior-mean decomposition only; the sampled score adds a seeded Gaussian perturbation")
    return out


def render_rationale(expl: Mapping[str, Any], margin: float | None = None, top: int = 3) -> str:
    """Deterministic one-line text for the log (never empty)."""
    parts = [f"{t['feature']}={t['contribution']:+.4g}" for t in list(expl["terms"])[:top]]
    bonus = expl.get("bonus")
    head = f"arm {expl['arm']}: score {expl['score']:.4g} = mean {expl['mean']:.4g}"
    head += f" + bonus {bonus:.4g}" if bonus is not None else " (+ seeded sample)"
    tail = f"; main terms {', '.join(parts)}" if parts else ""
    return head + tail + (f"; margin to next {margin:.4g}" if margin is not None else "")


# =============================================================================================================
# GNC: post-hoc attribution
# =============================================================================================================
def _gradient(f: Callable[[np.ndarray], float], z: np.ndarray, h: float) -> np.ndarray:
    g = np.empty_like(z)
    for j in range(z.size):
        step = h * max(1.0, abs(z[j]))
        zp, zm = z.copy(), z.copy()
        zp[j] += step
        zm[j] -= step
        g[j] = (f(zp) - f(zm)) / (2.0 * step)
    return g


def post_hoc_attribution(f: Callable[[np.ndarray], float], x: Sequence[float], baseline: Sequence[float] | None = None, *,
                         method: str = "integrated_gradients", steps: int = 64, h: float = 1e-6,
                         feature_names: Sequence[str] | None = None) -> dict[str, Any]:
    """Attribution of a scalar score f(x) relative to a baseline, labelled ``post_hoc`` and ``causal = False``.

    integrated_gradients  (x_j - b_j) * mean over alpha of df/dx_j (midpoint rule, central differences); completeness
                          sum_j attr_j = f(x) - f(b) holds up to the reported ``completeness_gap``.
    occlusion             f(x) - f(x with feature j set to its baseline); no completeness guarantee (interactions)."""
    xv = np.asarray(x, float)
    bv = np.zeros_like(xv) if baseline is None else np.asarray(baseline, float)
    if xv.ndim != 1 or bv.shape != xv.shape or not (np.all(np.isfinite(xv)) and np.all(np.isfinite(bv))):
        raise ValueError("x and baseline must be finite vectors of the same length")
    names = list(feature_names) if feature_names is not None else [f"x{j}" for j in range(xv.size)]
    if len(names) != xv.size:
        raise ValueError("feature_names must match x")
    fx, fb = float(f(xv)), float(f(bv))
    if method == "integrated_gradients":
        if steps < 1:
            raise ValueError("steps must be >= 1")
        grads = np.zeros_like(xv)
        for k in range(steps):
            grads += _gradient(f, bv + (k + 0.5) / steps * (xv - bv), h)
        attr = (xv - bv) * grads / steps
    elif method == "occlusion":
        attr = np.empty_like(xv)
        for j in range(xv.size):
            z = xv.copy()
            z[j] = bv[j]
            attr[j] = fx - float(f(z))
    else:
        raise ValueError("method must be 'integrated_gradients' or 'occlusion'")
    return {"label": POST_HOC, "causal": False, "method": method, "attribution": {n: float(a) for n, a in zip(names, attr)},
            "f_x": fx, "f_baseline": fb, "completeness_gap": float(attr.sum() - (fx - fb)),
            "note": "a posteriori description of the trained function; not a causal statement"}


# =============================================================================================================
# ADR-040 decision record
# =============================================================================================================
def decision_record(decision_id: str, observation: Any, model_version: str, candidates: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Row of ``cortex_decisions``: (decision_id, H(o_k), model_version, cands, rationale, evidence_refs).  Each candidate is
    {'action', 'rationale' (str), 'evidence_refs' (list of 'kind:id'), optional 'explanation' (dict with a 'label')}; the rank is the
    position in the list (1 = best)."""
    cands = [{"rank": i + 1, "action": c["action"], "rationale": c.get("rationale", ""), "evidence_refs": list(c.get("evidence_refs", [])),
              "explanation": c.get("explanation")} for i, c in enumerate(candidates)]
    refs = sorted({r for c in cands for r in c["evidence_refs"]})
    return {"decision_id": decision_id, "H_ok": canonical_hash(observation), "model_version": model_version, "cands": cands,
            "rationale": [c["rationale"] for c in cands], "evidence_refs": refs}


def check_explanations(record: Mapping[str, Any], registry: EvidenceRegistry, observation: Any | None = None) -> dict[str, Any]:
    """TST-AI-07: every proposal has a non-empty reason, at least one evidence reference, every reference resolves (and the
    payload hash is intact), explanation labels are legal (``exact`` for LinUCB terms, ``post_hoc`` for GNC attributions, with
    ``causal`` False), ranks are 1..n, and H(o_k) matches the observation when given."""
    problems: list[str] = []
    for field in ("decision_id", "model_version"):
        if not record.get(field):
            problems.append(f"missing {field}")
    if observation is not None and record.get("H_ok") != canonical_hash(observation):
        problems.append("H_ok does not match the observation")
    cands = record.get("cands") or []
    if not cands:
        problems.append("no candidates")
    for i, c in enumerate(cands, 1):
        tag = f"cand {i}"
        if c.get("rank") != i:
            problems.append(f"{tag}: rank {c.get('rank')} != {i}")
        if not str(c.get("rationale", "")).strip():
            problems.append(f"{tag}: empty rationale")
        refs = c.get("evidence_refs") or []
        if not refs:
            problems.append(f"{tag}: no evidence_ref")
        for ref in refs:
            if ref not in registry:
                problems.append(f"{tag}: evidence_ref {ref!r} does not resolve")
        ex = c.get("explanation")
        if ex is not None:
            if ex.get("label") not in (EXACT, POST_HOC):
                problems.append(f"{tag}: explanation label must be 'exact' or 'post_hoc'")
            if ex.get("label") == POST_HOC and ex.get("causal") is not False:
                problems.append(f"{tag}: a post_hoc attribution must carry causal = False")
    flat = sorted({r for c in cands for r in (c.get("evidence_refs") or [])})
    if list(record.get("evidence_refs", [])) != flat:
        problems.append("record-level evidence_refs differ from the candidates' references")
    return {"passed": not problems, "problems": problems, "n_candidates": len(cands)}


def explain_top_n(bandit: Any, x: Sequence[float], *, allowed: Sequence[int] | None = None, n: int = 3, decision_id: str,
                  observation: Any, model_version: str, registry: EvidenceRegistry, feature_names: Sequence[str] | None = None,
                  top_terms: int = 3) -> dict[str, Any]:
    """POLICY_TOPN with reasons and evidence (REQ-F-34): ranks the arms, decomposes each score exactly, registers the arm's
    sufficient statistics (theta_hat, hash of A^-1, step) as ``bandit:arm<a>@step<k>`` and the observation as ``obs:<H>``,
    and returns the ADR-040 record."""
    ranked = bandit.top_n(x, n, allowed)
    scores = bandit.scores(x, allowed)
    by_arm = dict(zip(scores["arms"], scores["score"]))
    obs_hash = canonical_hash(observation)
    obs_ref = f"obs:{obs_hash[:16]}"
    registry.register(obs_ref, observation)
    cands = []
    for pos, arm in enumerate(ranked):
        expl = linucb_explanation(bandit, arm, x, feature_names, top_k=top_terms)
        margin = by_arm[arm] - by_arm[ranked[pos + 1]] if pos + 1 < len(ranked) else None
        ref = f"bandit:arm{arm}@step{bandit.step}"
        registry.register(ref, {"arm": arm, "step": bandit.step, "theta_hat": bandit.theta_hat(arm), "A_inv_sha256": canonical_hash(bandit.A_inv[arm]),
                                "alpha": bandit.alpha, "policy": bandit.policy})
        cands.append({"action": arm, "rationale": render_rationale(expl, margin), "evidence_refs": [ref, obs_ref], "explanation": expl})
    return decision_record(decision_id, observation, model_version, cands)
