"""TST-AI-07 (REQ-F-34, ADR-040): reasons + evidence for every proposal."""

from __future__ import annotations

import math

import numpy as np
import pytest

import explain as ex
from bandit import LinearBandit

NAMES = ["queue", "rain", "load", "hour"]


def _trained(policy: str = "linucb", seed: int = 5) -> LinearBandit:
    b = LinearBandit(3, 4, policy=policy, alpha=0.8, v=0.4, seed=seed)
    rng = np.random.default_rng(seed)
    theta = np.array([[1.0, -0.5, 0.2, 0.0], [0.1, 0.9, -0.3, 0.4], [-0.2, 0.1, 0.8, 0.5]])
    for _ in range(60):
        x = rng.normal(size=4)
        a = int(rng.integers(0, 3))
        b.update(a, x, float(theta[a] @ x + 0.05 * rng.normal()))
    return b


# --------------------------------------------------------------------------- LinUCB decomposition
def test_linucb_terms_add_up_to_the_mean_and_the_score_is_mean_plus_bonus():
    b = _trained()
    x = np.array([0.5, -1.0, 2.0, 0.3])
    for arm in range(3):
        e = ex.linucb_explanation(b, arm, x, NAMES)
        assert e["label"] == ex.EXACT and e["policy"] == "linucb"
        assert sum(t["contribution"] for t in e["terms"]) == pytest.approx(e["mean"], abs=1e-12)  # theta_hat (.) x sums to the mean
        for t in e["terms"]:
            assert t["contribution"] == pytest.approx(t["theta"] * t["x"])
        q = float(x @ b.A_inv[arm] @ x)
        assert e["bonus"] == pytest.approx(0.8 * math.sqrt(q)) and e["score"] == pytest.approx(e["mean"] + e["bonus"])
        assert e["score"] == pytest.approx(b.scores(x)["score"][arm])  # identical to the score the policy actually used
        mags = [abs(t["contribution"]) for t in e["terms"]]
        assert mags == sorted(mags, reverse=True)


def test_top_k_truncates_the_listing_but_not_the_mean():
    b = _trained()
    x = np.array([0.5, -1.0, 2.0, 0.3])
    full, short = ex.linucb_explanation(b, 0, x), ex.linucb_explanation(b, 0, x, top_k=2)
    assert short["terms_shown"] == 2 and full["terms_shown"] == 4 and short["mean"] == full["mean"]
    assert [t["feature"] for t in short["terms"]] == [t["feature"] for t in full["terms"][:2]]
    with pytest.raises(ValueError):
        ex.linucb_explanation(b, 0, x, ["only", "three", "names"])
    with pytest.raises(ValueError):
        ex.linucb_explanation(b, 7, x)
    with pytest.raises(ValueError):
        ex.linucb_explanation(b, 0, [1.0, 2.0])


def test_thompson_explanation_is_mean_only_and_says_so():
    b = _trained("thompson")
    x = np.array([0.5, -1.0, 2.0, 0.3])
    e = ex.linucb_explanation(b, 1, x)
    assert e["bonus"] is None and "posterior-mean" in e["note"] and e["sampling_scale"] == pytest.approx(0.4 * math.sqrt(e["q"]))
    assert sum(t["contribution"] for t in e["terms"]) == pytest.approx(e["mean"], abs=1e-12)


def test_render_rationale_is_deterministic_and_never_empty():
    b = _trained()
    e = ex.linucb_explanation(b, 0, np.array([0.5, -1.0, 2.0, 0.3]), NAMES, top_k=3)
    text = ex.render_rationale(e, margin=0.125)
    assert text == ex.render_rationale(e, margin=0.125) and text.startswith("arm 0: score") and "margin to next 0.125" in text
    assert "bonus" in text and "main terms" in text
    assert ex.render_rationale(dict(e, terms=[]), None).startswith("arm 0")


# --------------------------------------------------------------------------- GNC: post-hoc attribution
def _f(z: np.ndarray) -> float:
    return float(2.0 * z[0] + z[0] * z[1] - 0.5 * z[2] ** 2)


def test_integrated_gradients_is_complete_and_labelled_post_hoc():
    x = [1.0, 2.0, 3.0]
    res = ex.post_hoc_attribution(_f, x, [0.0, 0.0, 0.0], feature_names=["a", "b", "c"])
    assert res["label"] == ex.POST_HOC and res["causal"] is False and "not a causal statement" in res["note"]
    assert res["f_x"] - res["f_baseline"] == pytest.approx(2.0 + 2.0 - 4.5)
    assert sum(res["attribution"].values()) == pytest.approx(res["f_x"] - res["f_baseline"], abs=1e-7)
    assert abs(res["completeness_gap"]) < 1e-7
    assert res["attribution"]["c"] == pytest.approx(-4.5, abs=1e-7)  # only z[2] enters through -0.5 z^2: all of it is c's
    assert res["attribution"]["a"] == pytest.approx(2.0 + 1.0, abs=1e-6)  # 2a + half of the a*b interaction (1.0)
    assert res["attribution"]["b"] == pytest.approx(1.0, abs=1e-6)  # the other half of the interaction


def test_occlusion_has_no_completeness_guarantee_when_features_interact():
    res = ex.post_hoc_attribution(_f, [1.0, 2.0, 3.0], method="occlusion", feature_names=["a", "b", "c"])
    assert res["label"] == ex.POST_HOC and res["causal"] is False
    assert res["attribution"]["a"] == pytest.approx(2.0 + 2.0) and res["attribution"]["b"] == pytest.approx(2.0)
    assert abs(res["completeness_gap"]) > 0.5  # interaction counted twice


def test_attribution_validation():
    with pytest.raises(ValueError):
        ex.post_hoc_attribution(_f, [1.0, 2.0, 3.0], method="shap")
    with pytest.raises(ValueError):
        ex.post_hoc_attribution(_f, [1.0, 2.0, math.nan])
    with pytest.raises(ValueError):
        ex.post_hoc_attribution(_f, [1.0, 2.0, 3.0], [0.0, 0.0])
    with pytest.raises(ValueError):
        ex.post_hoc_attribution(_f, [1.0, 2.0, 3.0], steps=0)
    with pytest.raises(ValueError):
        ex.post_hoc_attribution(_f, [1.0, 2.0, 3.0], feature_names=["a"])


# --------------------------------------------------------------------------- evidence registry
def test_registry_resolves_registered_refs_and_detects_tampering():
    reg = ex.EvidenceRegistry()
    payload = {"kpi": "KPI-03", "values": [1.0, 2.0]}
    digest = reg.register("kpi:KPI-03@step12", payload)
    res = reg.resolve("kpi:KPI-03@step12")
    assert res["sha256"] == digest and res["payload"] == payload and "kpi:KPI-03@step12" in reg
    assert reg.resolve("kpi:other") is None and "kpi:other" not in reg
    assert reg.register("kpi:KPI-03@step12", {"kpi": "KPI-03", "values": [1.0, 2.0]}) == digest  # idempotent for identical content
    with pytest.raises(ValueError):
        reg.register("kpi:KPI-03@step12", {"kpi": "changed"})
    payload["values"].append(99.0)  # the stored object is mutated after registration
    assert reg.resolve("kpi:KPI-03@step12") is None  # hash no longer matches: the reference does not resolve
    for bad in ("nokind", "Bad:x", "kpi:", "kpi: spaced"):
        with pytest.raises(ValueError):
            reg.register(bad, {})


def test_canonical_hash_is_order_and_type_stable():
    assert ex.canonical_hash({"b": 1, "a": [1.5, 2]}) == ex.canonical_hash({"a": [1.5, 2], "b": 1})
    assert ex.canonical_hash(np.array([1.0, 2.0])) == ex.canonical_hash([1.0, 2.0])
    assert ex.canonical_hash({"x": np.float64(0.5)}) == ex.canonical_hash({"x": 0.5})
    assert ex.canonical_hash([1.0]) != ex.canonical_hash([1.0000001])
    with pytest.raises(ValueError):
        ex.canonical_hash({"x": math.nan})


# --------------------------------------------------------------------------- TST-AI-07: the whole decision record
def test_explain_top_n_produces_a_complete_resolvable_record():
    b = _trained()
    x = np.array([0.5, -1.0, 2.0, 0.3])
    obs = {"k": 41, "x": x, "kpi": {"flood_depth_max": 0.42}}
    reg = ex.EvidenceRegistry()
    rec = ex.explain_top_n(b, x, allowed=[0, 1, 2], n=3, decision_id="D-0041", observation=obs, model_version="linucb-v1",
                           registry=reg, feature_names=NAMES)
    assert [c["action"] for c in rec["cands"]] == b.top_n(x, 3, [0, 1, 2]) and [c["rank"] for c in rec["cands"]] == [1, 2, 3]
    assert rec["H_ok"] == ex.canonical_hash(obs) and rec["model_version"] == "linucb-v1"
    assert all(c["rationale"] for c in rec["cands"]) and rec["rationale"] == [c["rationale"] for c in rec["cands"]]
    assert "margin to next" in rec["cands"][0]["rationale"] and "margin to next" not in rec["cands"][-1]["rationale"]
    report = ex.check_explanations(rec, reg, observation=obs)
    assert report["passed"] and report["problems"] == [] and report["n_candidates"] == 3
    assert all(reg.resolve(r) is not None for r in rec["evidence_refs"])  # every evidence_ref resolves
    # deterministic: the same inputs give the same record
    reg2 = ex.EvidenceRegistry()
    rec2 = ex.explain_top_n(b, x, allowed=[0, 1, 2], n=3, decision_id="D-0041", observation=obs, model_version="linucb-v1", registry=reg2,
                            feature_names=NAMES)
    assert rec2 == rec


def test_check_explanations_catches_each_defect():
    b = _trained()
    x = np.array([0.5, -1.0, 2.0, 0.3])
    obs = {"k": 1}
    reg = ex.EvidenceRegistry()
    good = ex.explain_top_n(b, x, n=2, decision_id="D", observation=obs, model_version="v", registry=reg)
    assert ex.check_explanations(good, reg, obs)["passed"]

    def broken(mutate):
        rec = {k: (list(v) if isinstance(v, list) else v) for k, v in good.items()}
        rec["cands"] = [dict(c) for c in good["cands"]]
        mutate(rec)
        return ex.check_explanations(rec, reg, obs)

    r = broken(lambda rec: rec["cands"][0].update(rationale="  "))
    assert not r["passed"] and any("empty rationale" in p for p in r["problems"])
    r = broken(lambda rec: rec["cands"][1].update(evidence_refs=[]))
    assert any("no evidence_ref" in p for p in r["problems"])
    r = broken(lambda rec: rec["cands"][0].update(evidence_refs=["bandit:arm9@step999"]))
    assert any("does not resolve" in p for p in r["problems"])
    r = broken(lambda rec: rec.update(H_ok="0" * 64))
    assert any("H_ok" in p for p in r["problems"])
    r = broken(lambda rec: rec.update(model_version=""))
    assert any("model_version" in p for p in r["problems"])
    r = broken(lambda rec: rec["cands"][1].update(rank=5))
    assert any("rank" in p for p in r["problems"])
    r = broken(lambda rec: rec["cands"][0].update(explanation={"label": "magic"}))
    assert any("label" in p for p in r["problems"])
    r = broken(lambda rec: rec["cands"][0].update(explanation={"label": ex.POST_HOC, "causal": True}))
    assert any("causal = False" in p for p in r["problems"])
    r = broken(lambda rec: rec.update(evidence_refs=[]))
    assert any("record-level" in p for p in r["problems"])
    assert not ex.check_explanations({"decision_id": "D", "model_version": "v", "cands": []}, reg)["passed"]


def test_tampered_evidence_breaks_the_record():
    b = _trained()
    x = np.array([0.5, -1.0, 2.0, 0.3])
    obs = {"k": 7, "x": [0.5, -1.0, 2.0, 0.3]}
    reg = ex.EvidenceRegistry()
    rec = ex.explain_top_n(b, x, n=1, decision_id="D", observation=obs, model_version="v", registry=reg)
    assert ex.check_explanations(rec, reg, obs)["passed"]
    obs["x"][0] = 99.0  # the observation object is altered after the decision was logged
    report = ex.check_explanations(rec, reg)
    assert not report["passed"] and any("does not resolve" in p for p in report["problems"])


def test_gnc_candidate_with_post_hoc_attribution_passes_the_check():
    reg = ex.EvidenceRegistry()
    reg.register("gnc:run7@k41", {"weights_sha": "abc"})
    attr = ex.post_hoc_attribution(_f, [1.0, 2.0, 3.0])
    rec = ex.decision_record("D", {"k": 41}, "gnc-v2", [{"action": "open_valve_3", "rationale": "highest predicted benefit",
                                                         "evidence_refs": ["gnc:run7@k41"], "explanation": attr}])
    assert ex.check_explanations(rec, reg)["passed"]
