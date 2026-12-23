"""DOC-02 12.7: COMPARE, common random numbers, MDE, Holm-Bonferroni, attribution rule (worked examples (C) of the doc)."""

from __future__ import annotations

import math

import numpy as np
import pytest

import causal as ca


# --------------------------------------------------------------------------- toy simulator with a shared and a branch-specific noise
def _run(treat: bool):
    def run(ss: np.random.SeedSequence) -> float:
        common = 10.0 * np.random.default_rng(ss).normal()  # demand / weather draw shared by both branches under CRN
        own = np.random.SeedSequence(entropy=ss.entropy, spawn_key=ss.spawn_key + ((1 if treat else 2),))
        return 100.0 + common + 3.0 * np.random.default_rng(own).normal() + (-8.0 if treat else 0.0)

    return run


# --------------------------------------------------------------------------- CRN arithmetic of the doc
def test_crn_variance_and_gain_of_the_doc_example():
    sigma2 = 100.0 + 9.0  # shared 10^2 + own 3^2
    rho = 100.0 / sigma2
    assert rho == pytest.approx(0.9174, abs=5e-5)
    assert ca.crn_variance(sigma2, rho, 1) == pytest.approx(18.0)  # 2 * 3^2: only the branch-specific noise survives
    assert ca.crn_variance(sigma2, 0.0, 1) == pytest.approx(218.0)  # independent branches: 2 (100 + 9)
    assert ca.crn_gain(rho) == pytest.approx(12.11, abs=5e-3) and ca.crn_variance(sigma2, rho, 9) == pytest.approx(2.0)
    assert ca.crn_gain(0.0) == 1.0 and ca.crn_gain(-1.0) == 0.5  # anti-correlated branches would be even worse than independent
    for bad in ((-1.0, 0.5, 1), (1.0, 1.5, 1), (1.0, 0.5, 0)):
        with pytest.raises(ValueError):
            ca.crn_variance(*bad)
    with pytest.raises(ValueError):
        ca.crn_gain(1.0)


def test_sample_size_and_mde_of_the_doc_example():
    assert ca.pairs_for_half_width(math.sqrt(17.79), 1.0, normal=True) == 69  # CRN
    assert ca.pairs_for_half_width(math.sqrt(213.38), 1.0, normal=True) == 820  # independent: ~12x more runs
    assert ca.pairs_for_half_width(math.sqrt(17.79), 1.0) in (70, 71)  # with the t quantile
    assert ca.mde(math.sqrt(17.79), 30) == pytest.approx(2.157, abs=5e-4) and ca.mde(math.sqrt(213.38), 30) == pytest.approx(7.472, abs=5e-4)
    assert ca.mde(4.0, 100) == pytest.approx((1.959964 + 0.841621) * 0.4, abs=1e-5)
    assert ca.mde(4.0, 100, power=0.9) > ca.mde(4.0, 100)  # more power, larger detectable effect
    for bad in (lambda: ca.mde(-1.0, 10), lambda: ca.mde(1.0, 0), lambda: ca.mde(1.0, 10, alpha=1.0), lambda: ca.pairs_for_half_width(1.0, 0.0, normal=True)):
        with pytest.raises(ValueError):
            bad()


# --------------------------------------------------------------------------- named streams (DAT-PRM-15)
def test_entity_streams_are_stable_and_independent_of_other_entities():
    assert ca.entity_seed(1, "TRF", "link", 17) == ca.entity_seed(1, "TRF", "link", 17)
    seeds = {ca.entity_seed(1, m, k, i) for m in ("TRF", "DEM") for k in ("link", "node") for i in range(50)}
    assert len(seeds) == 200 and ca.entity_seed(2, "TRF", "link", 17) != ca.entity_seed(1, "TRF", "link", 17)
    a = ca.entity_rng(1, "TRF", "link", 17).random(4)
    assert np.array_equal(a, ca.entity_rng(1, "TRF", "link", 17).random(4))


def test_keyed_streams_keep_crn_alive_when_an_intervention_changes_the_number_of_draws():
    """Entity B is untouched by the intervention on entity A.  With keyed streams B's draws are identical in both runs; with one
    shared stream A's extra draws shift every later draw of B (the CRN-breaking trap of 12.7)."""

    def simulate(extra_draws_in_a: int, keyed: bool) -> float:
        if keyed:
            ra, rb = ca.entity_rng(9, "DEM", "zone", "A"), ca.entity_rng(9, "DEM", "zone", "B")
        else:
            ra = rb = np.random.default_rng(9)
        ra.random(5 + extra_draws_in_a)  # entity A consumes 5 draws (+ extra when the intervention adds events)
        return float(rb.random(3).sum())  # entity B's outcome

    assert simulate(0, True) == simulate(7, True)  # synchronised
    assert simulate(0, False) != simulate(7, False)  # desynchronised


def test_crn_correlation_is_high_with_keyed_noise_and_collapses_with_independent_seeds():
    crn = ca.compare(_run(False), _run(True), 5, 3000, crn=True)
    ind = ca.compare(_run(False), _run(True), 5, 3000, crn=False)
    assert crn["rho"] == pytest.approx(0.9174, abs=0.03) and abs(ind["rho"]) < 0.06
    assert crn["s_d"] ** 2 == pytest.approx(18.0, rel=0.1) and ind["s_d"] ** 2 == pytest.approx(218.0, rel=0.1)  # doc: 17.79 and 213.38
    assert ind["s_d"] ** 2 / crn["s_d"] ** 2 == pytest.approx(12.1, rel=0.2)  # variance reduction 1/(1 - rho)
    assert crn["mean_diff"] == pytest.approx(-8.0, abs=0.35) and crn["ci_low"] < -8.0 < crn["ci_high"]  # the true effect is inside the CI
    assert crn["mde"] < ind["mde"] and crn["R_preregistered"] and crn["crn"] and not ind["crn"]


# --------------------------------------------------------------------------- COMPARE
def test_compare_uses_the_same_child_seed_for_both_branches_under_crn():
    seen = {"c": [], "t": []}
    rec = lambda tag: (lambda ss: seen[tag].append(ss.spawn_key) or 1.0)  # noqa: E731
    ca.compare(rec("c"), rec("t"), 1, 6, crn=True)
    assert seen["c"] == seen["t"] and len(set(seen["c"])) == 6
    seen = {"c": [], "t": []}
    ca.compare(rec("c"), rec("t"), 1, 6, crn=False)
    assert not set(seen["c"]) & set(seen["t"])  # independent children


def test_compare_is_deterministic_and_validates_its_inputs():
    a = ca.compare(_run(False), _run(True), 3, 20)
    b = ca.compare(_run(False), _run(True), 3, 20)
    assert a["diffs"].tolist() == b["diffs"].tolist() and a["mean_diff"] == b["mean_diff"] and a["R"] == 20
    assert ca.compare(_run(False), _run(True), 4, 20)["mean_diff"] != a["mean_diff"]
    for R in (1, 0, 2.5):
        with pytest.raises(ValueError):
            ca.compare(_run(False), _run(True), 3, R)  # R is a fixed integer >= 2


def test_paired_statistics_on_known_data():
    y0 = [10.0, 12.0, 11.0, 13.0, 9.0]
    y1 = [8.0, 11.0, 9.0, 12.0, 6.0]  # d = (-2, -1, -2, -1, -3)
    s = ca.paired_stats(y0, y1)
    assert s["mean_diff"] == pytest.approx(-1.8) and s["s_d"] == pytest.approx(math.sqrt(0.7)) and s["R"] == 5
    t = 2.7764451
    assert s["ci_low"] == pytest.approx(-1.8 - t * math.sqrt(0.7) / math.sqrt(5), abs=1e-4) and s["ci_excludes_zero"]
    assert s["effect_size"] == pytest.approx(-1.8 / math.sqrt(0.7))
    flat = ca.paired_stats([1.0, 2.0, 3.0], [2.0, 3.0, 4.0])  # constant shift: s_d = 0
    assert flat["s_d"] == 0.0 and flat["effect_size"] == math.inf and flat["ci_excludes_zero"]
    null = ca.paired_stats([1.0, 2.0, 3.0], [1.0, 2.0, 3.0])
    assert null["effect_size"] == 0.0 and not null["ci_excludes_zero"]
    for bad in (([1.0], [2.0]), ([1.0, 2.0], [1.0]), ([1.0, float("nan")], [1.0, 2.0])):
        with pytest.raises(ValueError):
            ca.paired_stats(*bad)


# --------------------------------------------------------------------------- multiple comparisons
def test_holm_bonferroni_example_of_the_doc():
    r = ca.holm_bonferroni([0.004, 0.018, 0.030, 0.20])
    assert r["thresholds"] == pytest.approx([0.0125, 0.0167, 0.025, 0.05], abs=5e-5)
    assert r["rejected"] == [True, False, False, False] and r["n_rejected"] == 1  # 0.018 > 0.0167: stop


def test_holm_is_permutation_invariant_and_stops_at_the_first_failure():
    p = [0.0001, 0.001, 0.5]
    r = ca.holm_bonferroni(p)
    assert r["rejected"] == [True, True, False]
    shuffled = ca.holm_bonferroni([0.5, 0.0001, 0.001])
    assert shuffled["rejected"] == [False, True, True] and shuffled["n_rejected"] == 2
    assert ca.holm_bonferroni([0.001, 0.5, 0.0001])["rejected"] == [True, False, True]  # the later small p is rejected only if the chain survives
    assert ca.holm_bonferroni([0.04])["rejected"] == [True] and ca.holm_bonferroni([0.06])["rejected"] == [False]
    assert ca.holm_bonferroni([0.01, 0.011, 0.012, 0.013])["n_rejected"] == 4
    assert ca.holm_bonferroni([0.2, 0.3, 0.4])["n_rejected"] == 0
    # Holm is never less powerful than plain Bonferroni (alpha/K for all)
    ps = [0.012, 0.02, 0.04]
    assert ca.holm_bonferroni(ps)["n_rejected"] >= sum(v <= 0.05 / 3 for v in ps)
    for bad in ([], [-0.1], [1.2], [float("nan")], [[0.1, 0.2]]):
        with pytest.raises(ValueError):
            ca.holm_bonferroni(bad)


# --------------------------------------------------------------------------- attribution
OK = dict(ci_low=-9.0, ci_high=-6.0, R_preregistered=True, effect=-7.5, noise_floor=0.5, sigma_delta=2.0, pathway=["C3", "C7"])


def test_attribution_allowed_only_when_all_three_conditions_hold():
    r = ca.attribution_check(**OK)
    assert r["causal_claim_allowed"] and all(r["conditions"].values()) and r["reasons"] == [] and r["conditional_on_validity_domain"]
    assert not r["valid_for_reality"] and ca.attribution_check(**OK, v3_passed=True)["valid_for_reality"]  # reality only after V3


@pytest.mark.parametrize(
    "change,key",
    [
        ({"ci_low": -3.0, "ci_high": 1.0}, "ci_excludes_zero_prereg"),  # CI contains 0
        ({"R_preregistered": False}, "ci_excludes_zero_prereg"),  # sequential stopping
        ({"effect": -0.3}, "above_noise_and_model_error"),  # below the numerical noise floor
        ({"effect": -1.5}, "above_noise_and_model_error"),  # inside the model-error band sigma_delta
        ({"pathway": []}, "pathway_in_coupling_map"),  # no coupling edge explains it
    ],
)
def test_each_failed_condition_blocks_the_claim(change, key):
    r = ca.attribution_check(**{**OK, **change})
    assert not r["causal_claim_allowed"] and not r["conditions"][key] and r["reasons"] and not r["valid_for_reality"]


def test_attribution_validation():
    for bad in ({"pathway": ["C15"]}, {"pathway": ["C0"]}, {"pathway": ["X1"]}, {"ci_low": 1.0, "ci_high": -1.0}, {"noise_floor": -1.0}, {"sigma_delta": -1.0}):
        with pytest.raises(ValueError):
            ca.attribution_check(**{**OK, **bad})
    assert ca.attribution_check(**{**OK, "pathway": ["C1", "C14"]})["causal_claim_allowed"]  # C1..C14 are the coupling-map edges
