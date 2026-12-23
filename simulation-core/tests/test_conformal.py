"""DOC-02 sections 14.8-14.9: split conformal, coverage theory, ACI, Mahalanobis/Hotelling, confidence score T, CUSUM-Siegmund."""

from __future__ import annotations

import math
import random

import numpy as np
import pytest

import conformal as cf


def _phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


# --------------------------------------------------------------------------- split conformal (14.8.2)
def test_rank_and_minimum_calibration_size_match_the_document():
    assert cf.conformal_rank(99, 0.10) == 90 and cf.conformal_rank(19, 0.10) == 18 and cf.conformal_rank(49, 0.05) == 48  # 47.5 -> 48
    assert [cf.min_calibration_size(a) for a in (0.10, 0.05, 0.01)] == [9, 19, 99]
    assert cf.conformal_rank(9, 0.10) == 9 and cf.conformal_rank(8, 0.10) == 9  # n = 9: finite (k = n); n = 8: k = 9 > n
    for n in range(1, 400):  # the round-off guard: an exactly-integer (n+1)(1-alpha) must not be pushed up by float error
        for a in (0.05, 0.1, 0.2, 0.25, 0.5):
            assert cf.conformal_rank(n, a) == math.ceil(round((n + 1) * (1 - a), 9))
    for bad in (0.0, 1.0, -0.1, float("nan")):
        with pytest.raises(ValueError):
            cf.conformal_rank(10, bad)
    with pytest.raises(ValueError):
        cf.conformal_rank(0, 0.1)


def test_fit_is_the_exact_order_statistic_not_an_interpolation():
    scores = [float(i) for i in range(1, 100)]  # n = 99, k = 90
    fit = cf.fit_conformal(scores, 0.10)
    assert fit["q_hat"] == 90.0 and fit["k"] == 90 and not fit["infinite"] and fit["n_calibration"] == 99
    assert fit["level"] == pytest.approx(90 / 99)
    assert cf.quantile(scores, fit["level"]) > 90.0  # the legacy interpolation at level k/n would have returned 90.09...
    shuffled = scores[:]
    random.Random(1).shuffle(shuffled)
    assert cf.fit_conformal(shuffled, 0.10)["q_hat"] == 90.0  # order of the input is irrelevant


def test_too_few_calibration_points_give_an_infinite_interval_never_a_clipped_one():
    fit = cf.fit_conformal([0.3, 0.1, 0.9, 0.5, 0.2, 0.7, 0.4, 0.6], 0.10)  # n = 8 < 9
    assert fit["infinite"] and math.isinf(fit["q_hat"]) and fit["k"] == 9 and fit["level"] > 1.0
    assert cf.predict_interval(1.0, fit["q_hat"]) == (-math.inf, math.inf)
    assert cf.predict_interval(1.0, fit["q_hat"], sigma=2.0) == (-math.inf, math.inf)
    nine = cf.fit_conformal([float(i) for i in range(1, 10)], 0.10)
    assert nine["q_hat"] == 9.0 and not nine["infinite"]  # n = 9: the largest score IS the (1-alpha) bound
    for bad in ([], [float("nan")], [1.0, float("inf")]):
        with pytest.raises(ValueError):
            cf.fit_conformal(bad)
    with pytest.raises(ValueError):
        cf.fit_conformal([1.0, 2.0], alpha=1.5)


def test_scores_and_intervals():
    assert cf.nonconformity_scores([1.0, 2.0, 5.0], [1.5, 2.0, 3.0]) == [0.5, 0.0, 2.0]
    assert cf.nonconformity_scores([1.0, 2.0], [0.0, 0.0], [0.5, 4.0]) == [2.0, 0.5]  # normalised by sigma(x)
    assert cf.predict_interval(10.0, 2.0) == (8.0, 12.0) and cf.predict_interval(10.0, 2.0, sigma=3.0) == (4.0, 16.0)
    for bad in (0.0, -1.0, float("nan")):
        with pytest.raises(ValueError):
            cf.predict_interval(0.0, 1.0, sigma=bad)
    with pytest.raises(ValueError):
        cf.nonconformity_scores([1.0], [1.0, 2.0])
    with pytest.raises(ValueError):
        cf.nonconformity_scores([1.0], [1.0], [0.0])


def test_evaluate_coverage_reports_infinite_intervals_separately():
    ev = cf.evaluate_coverage([(0.0, 2.0), (-math.inf, math.inf), (5.0, 6.0)], [1.0, 99.0, 0.0])
    assert ev["coverage"] == pytest.approx(2 / 3) and ev["n_infinite"] == 1 and ev["finite_mean_width"] == pytest.approx(1.5)
    assert math.isinf(ev["mean_width"])
    with pytest.raises(ValueError):
        cf.evaluate_coverage([], [])


def test_split_conformal_marginal_coverage_is_k_over_n_plus_1():
    # exact finite-sample property: with n exchangeable scores P(covered) = k/(n+1)  (distinct scores)
    rng = random.Random(7)
    n, alpha, trials = 19, 0.10, 20000
    hit = 0
    for _ in range(trials):
        cal = [abs(rng.gauss(0, 1)) for _ in range(n)]
        hit += abs(rng.gauss(0, 1)) <= cf.fit_conformal(cal, alpha)["q_hat"]
    assert hit / trials == pytest.approx(18 / 20, abs=4 * math.sqrt(0.9 * 0.1 / trials))


# --------------------------------------------------------------------------- coverage theory (14.8.2-14.8.3)
@pytest.mark.parametrize(
    "n,alpha,k,a,b,mean,sd,q05,q95",
    [
        (99, 0.10, 90, 90, 10, 0.9000, 0.0299, 0.8467, 0.9442),
        (19, 0.10, 18, 18, 2, 0.9000, 0.0655, 0.7736, 0.9810),
        (49, 0.05, 48, 48, 2, 0.9600, 0.0274, 0.9068, 0.9927),
    ],
)
def test_beta_coverage_table_of_the_document(n, alpha, k, a, b, mean, sd, q05, q95):
    d = cf.coverage_distribution(n, alpha)
    assert (d["k"], d["a"], d["b"]) == (k, a, b)
    assert d["mean"] == pytest.approx(mean, abs=5e-5) and d["sd"] == pytest.approx(sd, abs=5e-5)
    assert d["quantiles"][0.05] == pytest.approx(q05, abs=5e-5) and d["quantiles"][0.95] == pytest.approx(q95, abs=5e-5)
    assert d["mean"] >= 1 - alpha and d["mean"] <= 1 - alpha + 1 / (n + 1)  # 1-alpha <= P <= 1-alpha+1/(n+1)


def test_discretisation_makes_the_interval_conservative_and_small_n_undercovers_often():
    mean49 = cf.coverage_distribution(49, 0.05)["mean"]  # (n+1)(1-alpha) = 47.5 -> 48
    assert mean49 == pytest.approx(48 / 50) and mean49 > 0.95
    small = cf.coverage_distribution(19, 0.10)
    from scipy.stats import beta

    assert beta.cdf(0.9, small["a"], small["b"]) > 0.3  # a "90 %" interval covers LESS than 90 % for a third of calibration sets
    inf = cf.coverage_distribution(8, 0.10)
    assert not inf["finite"] and inf["mean"] == 1.0


def test_conditional_coverage_monte_carlo_matches_the_beta_law():
    rng = random.Random(11)
    n, alpha, sims = 19, 0.10, 6000
    covs = []
    for _ in range(sims):
        q = cf.fit_conformal([abs(rng.gauss(0, 1)) for _ in range(n)], alpha)["q_hat"]
        covs.append(2.0 * _phi(q) - 1.0)  # exact conditional coverage of |N(0,1)| scores given the calibration set
    mean = sum(covs) / sims
    sd = math.sqrt(sum((c - mean) ** 2 for c in covs) / (sims - 1))
    d = cf.coverage_distribution(n, alpha)
    assert mean == pytest.approx(d["mean"], abs=0.004) and sd == pytest.approx(d["sd"], abs=0.004)


@pytest.mark.parametrize(
    "n,m,alpha,sd_beta,sd_binom,sd_tot,lower",
    [
        (99, 500, 0.10, 0.0299, 0.0134, 0.0327, 0.8345),
        (499, 2000, 0.10, 0.0134, 0.0067, 0.0150, 0.8700),
        (49, 200, 0.05, 0.0274, 0.0154, 0.0315, 0.8871),
    ],
)
def test_total_coverage_sd_table_of_the_document(n, m, alpha, sd_beta, sd_binom, sd_tot, lower):
    s = cf.coverage_sd_total(n, m, alpha)
    assert s["sd_beta"] == pytest.approx(sd_beta, abs=6e-5) and s["sd_binom"] == pytest.approx(sd_binom, abs=6e-5)
    assert s["sd_total"] == pytest.approx(sd_tot, abs=6e-5)
    gate = cf.coverage_gate(1.0 - alpha, n, m, alpha, z=2.0)
    assert gate["lower_limit"] == pytest.approx(lower, abs=2e-4)


def test_total_sd_is_confirmed_by_monte_carlo_with_both_sources_of_variation():
    rng = random.Random(5)
    n, m, alpha, sims = 99, 500, 0.10, 1500
    covs = []
    for _ in range(sims):
        q = cf.fit_conformal([abs(rng.gauss(0, 1)) for _ in range(n)], alpha)["q_hat"]
        covs.append(sum(abs(rng.gauss(0, 1)) <= q for _ in range(m)) / m)
    mean = sum(covs) / sims
    sd = math.sqrt(sum((c - mean) ** 2 for c in covs) / (sims - 1))
    assert sd == pytest.approx(cf.coverage_sd_total(n, m, alpha)["sd_total"], abs=0.003)  # doc: 0.0327 vs 0.0326


def test_coverage_gate_is_one_sided_and_requires_enough_calibration_data():
    ok = cf.coverage_gate(0.88, 99, 500, 0.10)
    assert ok["passed"] and ok["status"] == "pass"
    bad = cf.coverage_gate(0.80, 99, 500, 0.10)
    assert not bad["passed"] and bad["status"] == "undercoverage"
    over = cf.coverage_gate(0.999, 99, 500, 0.10)  # over-coverage is not a validity failure, only a width question
    assert over["passed"] and over["conservative"] and not ok["conservative"]
    short = cf.coverage_gate(0.95, 8, 500, 0.10)
    assert not short["passed"] and short["status"] == "insufficient_calibration_data" and short["n_min"] == 9
    with pytest.raises(ValueError):
        cf.coverage_gate(1.2, 99, 500, 0.1)
    with pytest.raises(ValueError):
        cf.coverage_gate(0.9, 99, 500, 0.1, z=-1.0)


def test_stratified_calibration_refuses_to_issue_intervals_for_thin_classes():
    out = cf.stratified_conformal({"normal": [float(i) for i in range(1, 101)], "storm": [1.0, 2.0, 3.0, 4.0, 5.0], "dual": [float(i) for i in range(9)]}, 0.10)
    assert out["normal"]["status"] == "ok" and out["normal"]["q_hat"] == 91.0 and out["normal"]["k"] == 91
    assert out["storm"]["status"] == "insufficient_calibration_data" and "q_hat" not in out["storm"] and out["storm"]["n"] == 5
    assert "không đủ dữ liệu hiệu chuẩn" in out["storm"]["message"]
    assert out["dual"]["status"] == "ok" and out["dual"]["q_hat"] == 8.0  # n = 9 = n_min: largest score


def test_one_residual_per_scenario_and_seed_keeps_the_first():
    recs = [("rain", 1, 0.5), ("rain", 1, 9.9), ("rain", 2, 0.7), ("jam", 1, 0.2), ("jam", 1, 7.0)]
    assert cf.thin_one_per_run(recs) == [0.5, 0.7, 0.2]


def test_weighted_conformal_reduces_to_split_conformal_and_reacts_to_shift():
    rng = random.Random(2)
    for n in (9, 19, 50, 99):
        s = [rng.random() for _ in range(n)]
        for a in (0.05, 0.1, 0.2):
            assert cf.weighted_conformal_quantile(s, [1.0] * n, 1.0, a) == cf.fit_conformal(s, a)["q_hat"]
    s = [float(i) for i in range(1, 51)]
    base = cf.weighted_conformal_quantile(s, [1.0] * 50, 1.0, 0.1)
    heavy_tail = cf.weighted_conformal_quantile(s, [1.0] * 25 + [5.0] * 25, 1.0, 0.1)  # test region looks like the large-score points
    light_tail = cf.weighted_conformal_quantile(s, [5.0] * 25 + [1.0] * 25, 1.0, 0.1)
    assert light_tail < base <= heavy_tail
    assert math.isinf(cf.weighted_conformal_quantile(s, [1.0] * 50, 1000.0, 0.1))  # test point dominates: only +inf is safe
    for args in (([], [], 1.0, 0.1), ([1.0], [1.0, 2.0], 1.0, 0.1), ([1.0], [-1.0], 1.0, 0.1), ([1.0], [0.0], 0.0, 0.1)):
        with pytest.raises(ValueError):
            cf.weighted_conformal_quantile(*args)


def test_vector_outputs_use_the_max_normalised_score_or_bonferroni():
    assert cf.max_normalized_score([1.0, -4.0, 2.0], [1.0, 2.0, 4.0]) == 2.0
    assert cf.bonferroni_alpha(0.10, 5) == pytest.approx(0.02)
    # joint coverage of the max score at level alpha equals the Bonferroni-free construction: check by simulation (iid coordinates)
    rng = random.Random(3)
    m, n, trials = 4, 99, 6000
    cal = [max(abs(rng.gauss(0, 1)) for _ in range(m)) for _ in range(n)]
    q = cf.fit_conformal(cal, 0.10)["q_hat"]
    joint = sum(max(abs(rng.gauss(0, 1)) for _ in range(m)) <= q for _ in range(trials)) / trials
    assert joint == pytest.approx(0.90, abs=0.04)


# --------------------------------------------------------------------------- ACI (14.8.5)
def test_aci_guarantee_bound_values():
    assert cf.aci_guarantee_bound(0.1, 0.005, 5000) == pytest.approx(0.0362)
    assert cf.aci_guarantee_bound(0.1, 0.02, 5000) == pytest.approx(0.0092)
    with pytest.raises(ValueError):
        cf.aci_guarantee_bound(0.1, 0.0, 10)


def test_aci_update_is_not_clamped_and_interval_status_follows_the_conventions():
    a = 0.1
    for _ in range(10):  # successive misses drive alpha_t NEGATIVE: the update must keep going (no clamp to [0, 1])
        a = cf.aci_step(a, 1, 0.1, 0.05)
    assert a == pytest.approx(0.1 - 10 * 0.05 * 0.9) and a < 0.0
    assert cf.aci_step(0.5, 0, 0.1, 0.1) == pytest.approx(0.51)  # alpha_t grows when covered
    assert cf.aci_interval_status(0.5, 500) == "finite" and cf.aci_interval_status(0.002, 500) == "finite"  # = 1/(n+1)
    assert cf.aci_interval_status(0.0019, 500) == "infinite" and cf.aci_interval_status(-0.3, 500) == "infinite"
    assert cf.aci_interval_status(1.0, 500) == "empty" and cf.aci_interval_status(1.7, 500) == "empty"
    with pytest.raises(ValueError):
        cf.aci_step(0.1, 2, 0.1, 0.1)


def _stream(seed: int, shift_at: int = 1000, factor: float = 2.0, n_cal: int = 500, T: int = 5000):
    rng = random.Random(seed)
    cal = [abs(rng.gauss(0, 1)) for _ in range(n_cal)]
    test = [abs(rng.gauss(0, 1.0 if t < shift_at else factor)) for t in range(T)]
    return cal, test


def test_static_conformal_collapses_after_variance_doubling_exactly_as_in_the_document():
    pre, post = [], []
    for seed in range(15):
        cal, test = _stream(seed)
        q = cf.fit_conformal(cal, 0.10)["q_hat"]
        err = [int(s > q) for s in test]
        pre.append(sum(err[:1000]) / 1000)
        post.append(sum(err[1000:]) / 4000)
    theory = 1.0 - (2.0 * _phi(1.6449 / 2.0) - 1.0)
    assert theory == pytest.approx(0.4108, abs=1e-3)  # doc: P(|N(0,1)| <= q90/2) = 0.5892
    # seed-to-seed sd of the realised coverage is ~0.016 (Beta + binomial), so 15 seeds give a standard error of ~0.004
    assert sum(post) / len(post) == pytest.approx(theory, abs=0.015)
    assert sum(pre) / len(pre) == pytest.approx(0.10, abs=0.02)


def test_aci_without_clipping_meets_the_guarantee_for_every_seed_and_pays_with_infinite_intervals():
    for gamma, frac_lo, frac_hi in ((0.005, 0.18, 0.30), (0.02, 0.28, 0.45)):
        fracs, widths = [], []
        for seed in range(12):
            cal, test = _stream(seed)
            r = cf.aci_run(cal, test, alpha=0.10, gamma=gamma)
            assert r["deviation"] <= r["bound"]  # deterministic guarantee: holds for EVERY run
            assert r["miscoverage"] == pytest.approx(0.10, abs=0.01)
            fracs.append(r["infinite_fraction"])
            widths.append(r["finite_mean_width"])
        assert frac_lo < sum(fracs) / len(fracs) < frac_hi  # doc: 24.6 % (gamma .005), 36.1 % (gamma .02)
    cal, test = _stream(0)
    r = cf.aci_run(cal, test, 0.10, 0.005)
    assert r["bound"] == pytest.approx(0.0362) and r["n_empty"] == 0 and r["clip_infinite"] is False
    assert r["finite_mean_width"] > 2 * cf.fit_conformal(cal, 0.10)["q_hat"]  # wider than the static interval (doc 5.1 vs 3.3)
    assert min(r["alpha_path"]) < 1 / 501  # alpha_t really dips below 1/(n+1) -> INF steps exist


def test_aci_guarantee_holds_on_adversarial_sequences():
    cal = [abs(random.Random(1).gauss(0, 1)) for _ in range(200)]
    for test in ([1e9] * 4000, [0.0] * 4000, [1e9, 0.0] * 2000, [1e9] * 2000 + [0.0] * 2000):  # "any sequence"
        for gamma in (0.005, 0.02):
            r = cf.aci_run(cal, test, 0.10, gamma)
            assert r["deviation"] <= r["bound"] + 1e-12


def test_clipping_the_infinite_interval_breaks_the_guarantee():
    devs_clip, devs_free = [], []
    over = 0
    for seed in range(12):
        cal, test = _stream(seed)
        c = cf.aci_run(cal, test, 0.10, 0.005, clip_infinite=True)
        f = cf.aci_run(cal, test, 0.10, 0.005)
        assert c["n_infinite"] == 0  # the popular variant never emits an infinite interval ...
        devs_clip.append(c["deviation"])
        devs_free.append(f["deviation"])
        over += c["deviation"] > c["bound"]
    # ... and violates the bound on some runs (doc: worst seed 0.0906 > 0.0362), while the unclipped version never does
    assert over >= 1 and max(devs_clip) > 0.0362 and max(devs_free) < 0.0362
    assert sum(devs_clip) / 12 > sum(devs_free) / 12 + 0.01  # doc: overall miscoverage 0.1233 vs 0.1039
    assert sum(devs_clip) / 12 == pytest.approx(0.0208, abs=0.008)


def test_why_the_intervals_become_infinite_after_the_shift():
    needed_cov = 2.0 * _phi(2.0 * 1.6449) - 1.0  # the doubled sigma needs half-width 2 z_{0.95} = 3.2897
    assert 2.0 * 1.6449 == pytest.approx(3.2898, abs=2e-4)
    assert needed_cov == pytest.approx(0.99900, abs=2e-5) and 1.0 - needed_cov == pytest.approx(0.00100, abs=2e-5)
    assert 1.0 / 501 == pytest.approx(0.001996, abs=1e-6)
    assert 1.0 - needed_cov < 1.0 / 501  # alpha needed < 1/(n+1): beyond what 500 calibration points can represent


def test_aci_input_validation_and_empty_intervals():
    cal = [float(i) for i in range(1, 51)]
    with pytest.raises(ValueError):
        cf.aci_run([], [1.0], 0.1, 0.01)
    with pytest.raises(ValueError):
        cf.aci_run(cal, [], 0.1, 0.01)
    with pytest.raises(ValueError):
        cf.aci_run(cal, [1.0], 0.1, 0.0)
    r = cf.aci_run(cal, [1e9] * 30, alpha=0.1, gamma=0.5, alpha1=1.0)  # alpha_1 = 1 -> empty interval: always an error
    assert r["n_empty"] >= 1 and r["err"][0] == 1


def test_inf_rate_monitor_and_decision_gate():
    green = cf.inf_rate_monitor([False] * 95 + [True] * 5)
    assert green["inf_rate"] == pytest.approx(0.05) and not green["red"] and green["actions"] == []
    red = cf.inf_rate_monitor([True] * 12 + [False] * 88)
    assert red["red"] and "request_recalibration" in red["actions"] and "conformal_component_red" in red["actions"]
    assert not cf.inf_rate_monitor([True] * 10 + [False] * 90)["red"]  # exactly f_inf = 10 %: not above
    with pytest.raises(ValueError):
        cf.inf_rate_monitor([])
    assert cf.conformal_decision_gate(10.0, 3.0, 5.0)["mode"] == "auto-with-shield"  # lower bound 7 >= 5
    g = cf.conformal_decision_gate(10.0, 6.0, 5.0)  # lower bound 4 < 5
    assert g["mode"] == "suggest" and g["label"] == "lợi ích chưa chắc chắn"
    assert cf.conformal_decision_gate(1e9, math.inf, 5.0)["mode"] == "suggest"  # infinite interval never auto-applies


# --------------------------------------------------------------------------- Mahalanobis, chi2, Hotelling (14.9.2)
def test_mahalanobis_distance():
    assert cf.mahalanobis_d2([1.0, 2.0], [0.0, 0.0], [[4.0, 0.0], [0.0, 1.0]]) == pytest.approx(1 / 4 + 4)
    cov = np.array([[2.0, 0.6, 0.1], [0.6, 1.0, 0.2], [0.1, 0.2, 0.5]])
    x, mu = np.array([1.0, -0.5, 2.0]), np.array([0.2, 0.1, 0.3])
    assert cf.mahalanobis_d2(x, mu, cov) == pytest.approx(float((x - mu) @ np.linalg.inv(cov) @ (x - mu)))
    assert cf.mahalanobis_d2(mu, mu, cov) == 0.0
    for args in (
        ([1.0, 2.0], [0.0], [[1.0, 0.0], [0.0, 1.0]]),
        ([1.0, 2.0], [0.0, 0.0], [[1.0, 0.5], [0.4, 1.0]]),  # not symmetric
        ([1.0, 2.0], [0.0, 0.0], [[1.0, 2.0], [2.0, 1.0]]),  # not positive definite
        ([1.0, float("nan")], [0.0, 0.0], [[1.0, 0.0], [0.0, 1.0]]),
    ):
        with pytest.raises(ValueError):
            cf.mahalanobis_d2(*args)


def test_chi2_quantile_table_of_the_document():
    table = {
        2: (4.605, 5.991, 9.210, 13.816),
        3: (6.251, 7.815, 11.345, 16.266),
        5: (9.236, 11.070, 15.086, 20.515),
        10: (15.987, 18.307, 23.209, 29.588),
        20: (28.412, 31.410, 37.566, 45.315),
    }
    for d, row in table.items():
        for p, ref in zip((0.90, 0.95, 0.99, 0.999), row):
            assert cf.chi2_quantile(p, d) == pytest.approx(ref, abs=6e-4)
    with pytest.raises(ValueError):
        cf.chi2_quantile(1.0, 3)


def test_ood_detection_power_is_low_for_moderate_shifts():
    assert cf.ood_detection_power(3, 4.0) == pytest.approx(0.3585, abs=5e-5)  # 2 sigma shift
    assert cf.ood_detection_power(3, 9.0) == pytest.approx(0.7113, abs=5e-5)  # 3 sigma shift
    assert cf.ood_detection_power(3, 0.0) == pytest.approx(0.05)  # no shift: the nominal false-alarm rate
    with pytest.raises(ValueError):
        cf.ood_detection_power(3, -1.0)


def test_hotelling_threshold_and_false_alarm_rate_table_of_the_document():
    for n, thr, far in ((50, 8.940, 0.0752), (100, 8.345, 0.0619), (200, 8.072, 0.0558), (1000, 7.865, 0.0511)):
        assert cf.hotelling_threshold(n, 3, 0.05) == pytest.approx(thr, abs=6e-4)
        assert cf.hotelling_false_alarm_rate(n, 3, 7.815) == pytest.approx(far, abs=6e-5)
        assert cf.hotelling_false_alarm_rate(n, 3, cf.hotelling_threshold(n, 3, 0.05)) == pytest.approx(0.05)
        assert cf.hotelling_threshold(n, 3, 0.05) > cf.chi2_quantile(0.95, 3)  # estimating mu, Sigma inflates d^2
    for bad in ((3, 3), (2, 3)):
        with pytest.raises(ValueError):
            cf.hotelling_threshold(*bad)


def test_hotelling_correction_is_confirmed_by_simulation():
    rng = np.random.default_rng(4)
    n, d, sims = 50, 3, 6000
    hits_chi, hits_hot = 0, 0
    thr_hot = cf.hotelling_threshold(n, d, 0.05)
    for _ in range(sims):
        sample = rng.standard_normal((n, d))
        mu = sample.mean(axis=0)
        cov = np.cov(sample, rowvar=False)
        d2 = cf.mahalanobis_d2(rng.standard_normal(d), mu, cov)
        hits_chi += d2 > 7.815
        hits_hot += d2 > thr_hot
    assert hits_chi / sims == pytest.approx(0.0752, abs=0.012)  # naive chi2 threshold: 7.5 % false alarms
    assert hits_hot / sims == pytest.approx(0.05, abs=0.01)


# --------------------------------------------------------------------------- confidence score T (14.9.1)
DOC_EXAMPLE = {"ensemble_cv": 0.090, "mahalanobis_d2": 9.0, "nis_ratio": 1.3, "conservation": 0.25, "shield_reject_rate": 0.02}


def test_confidence_score_document_example():
    r = cf.confidence_score(DOC_EXAMPLE, d_context=3)
    assert r["b"]["ensemble_cv"] == pytest.approx(0.400) and r["b"]["mahalanobis_d2"] == pytest.approx(0.336, abs=5e-4)
    assert r["b"]["nis_ratio"] == pytest.approx(0.300) and r["b"]["conservation"] == pytest.approx(0.167, abs=5e-4)
    assert r["b"]["shield_reject_rate"] == pytest.approx(0.111, abs=5e-4)
    assert r["T"] == pytest.approx(0.600) and r["dominant"] == "ensemble_cv"
    assert r["absent"] == ["conformal_inf_rate", "regime_change"] and r["status"] == "ok"


def test_absent_components_are_dropped_from_the_min_not_counted_as_zero():
    only_two = cf.confidence_score({"ensemble_cv": 0.05, "conservation": 0.1})
    assert only_two["T"] == 1.0 and set(only_two["absent"]) == set(cf.COMPONENT_ORDER) - {"ensemble_cv", "conservation"}
    with_none = cf.confidence_score({"ensemble_cv": 0.05, "nis_ratio": None, "conservation": 0.1})
    assert with_none["T"] == 1.0 and "nis_ratio" in with_none["absent"]
    nothing = cf.confidence_score({})
    assert nothing["T"] is None and nothing["status"] == "no_components"


def test_confidence_score_is_monotone_clipped_and_reports_the_weakest_link():
    base = {"ensemble_cv": 0.06, "nis_ratio": 1.2, "conservation": 0.3}
    t0 = cf.confidence_score(base)["T"]
    worse = dict(base, ensemble_cv=0.12)
    assert cf.confidence_score(worse)["T"] < t0  # monotone in each component
    extreme = cf.confidence_score({"ensemble_cv": 50.0, "conservation": 0.0})
    assert extreme["T"] == 0.0 and extreme["dominant"] == "ensemble_cv"  # b is clipped to [0, 1]
    tie = cf.confidence_score({"ensemble_cv": 0.10, "nis_ratio": 1.5})  # both b = 0.5 -> earliest in the table order
    assert tie["T"] == pytest.approx(0.5) and tie["dominant"] == "ensemble_cv"
    assert cf.confidence_score({"regime_change": 1.0})["T"] == 0.0 and cf.confidence_score({"regime_change": 0.0})["T"] == 1.0
    assert cf.confidence_score({"conformal_inf_rate": 0.06})["T"] == pytest.approx(0.5)  # (0.06-0.02)/(0.10-0.02) = 0.5


def test_non_finite_component_forces_t_to_zero_and_is_reported():
    r = cf.confidence_score({"ensemble_cv": 0.05, "conservation": float("nan")})
    assert r["T"] == 0.0 and r["nonfinite"] == ["conservation"] and r["dominant"] == "conservation"


def test_confidence_score_validation():
    with pytest.raises(ValueError):
        cf.confidence_score({"made_up": 1.0})
    with pytest.raises(ValueError):
        cf.confidence_score({"mahalanobis_d2": 9.0})  # thresholds depend on d: refuse to guess
    with pytest.raises(ValueError):
        cf.confidence_score({"ensemble_cv": 0.1}, thresholds={"ensemble_cv": (0.2, 0.1)})
    th = cf.default_thresholds(3)
    assert th["mahalanobis_d2"] == pytest.approx((7.815, 11.345), abs=1e-3) and th["ensemble_cv"] == (0.05, 0.15)
    assert list(th) == list(cf.COMPONENT_ORDER)


def test_ensemble_cv():
    vals = [10.0, 11.0, 9.0, 10.5, 9.5]
    assert cf.ensemble_cv(vals, eps=0.0) == pytest.approx(float(np.std(vals, ddof=1)) / 10.0)
    with pytest.raises(ValueError):
        cf.ensemble_cv([1.0, 2.0, 3.0, 4.0])  # < 5 members: the component is absent, not a number
    assert cf.ensemble_cv([0.0] * 5) == 0.0  # eps keeps the zero-mean case defined


def test_confidence_monitor_hysteresis_event_and_kpi15():
    m = cf.ConfidenceMonitor()
    seq = [0.9, 0.55, 0.49, 0.55, 0.59, 0.61, 0.2, 0.4, 0.55, 0.65]
    out = [m.update(t) for t in seq]
    assert [o["state"] for o in out] == ["ok", "ok", "low", "low", "low", "ok", "critical", "critical", "low", "ok"]
    assert [i for i, o in enumerate(out) if o["event"] == "E-VAL-006"] == [2, 6]  # entering 'low' / 'critical' from ok; run not stopped
    assert out[2]["advisory"] and not out[0]["advisory"]
    assert m.kpi15() == pytest.approx(sum(t >= 0.5 for t in seq) / len(seq))
    assert cf.ConfidenceMonitor().kpi15() is None
    assert m.update(None)["state"] == "ok"  # no components this step: state unchanged, nothing recorded
    assert len(m.history) == len(seq)
    for bad in ((0.6, 0.5, 0.6), (0.3, 0.5, 0.4)):
        with pytest.raises(ValueError):
            cf.ConfidenceMonitor(theta_crit=bad[0], theta_low=bad[1], theta_up=bad[2])
    with pytest.raises(ValueError):
        cf.ConfidenceMonitor().update(1.5)


# --------------------------------------------------------------------------- CUSUM / Siegmund (14.9.4)
def test_cusum_recursion_and_alarm():
    r = cf.cusum([0.0, 1.0, 2.0, 2.0, -3.0, 0.2], kappa=0.5, h=2.0)
    assert r["S"] == pytest.approx([0.0, 0.5, 2.0, 3.5, 0.0, 0.0]) and r["alarms"] == [2, 3] and r["alarm_index"] == 2
    assert cf.cusum([0.0] * 50, 0.5, 5.0)["alarm"] is False
    stop = cf.cusum([3.0] * 10, 0.5, 5.0, stop_at_alarm=True)
    assert stop["alarm_index"] == 1 and len(stop["S"]) == 2  # 2.5, 5.0
    down = cf.cusum_two_sided([-1.5] * 10, 0.5, 5.0)  # a decrease needs the mirrored run
    assert down["up"]["alarm"] is False and down["down"]["alarm"] and down["alarm"] and down["alarm_index"] == down["down"]["alarm_index"]
    for args in (([1.0], -0.1, 1.0), ([1.0], 0.5, 0.0), ([float("nan")], 0.5, 1.0)):
        with pytest.raises(ValueError):
            cf.cusum(*args)


@pytest.mark.parametrize(
    "kappa,h,arl0,arl1,arl2",
    [(0.5, 5.0, 938.2, 10.34, 3.89), (0.5, 4.0, 338.1, 8.34, 3.22), (0.25, 8.0, 737.8, 11.33, 5.07)],
)
def test_siegmund_arl_table_of_the_document(kappa, h, arl0, arl1, arl2):
    assert cf.siegmund_arl(0.0, kappa, h) == pytest.approx(arl0, abs=0.06)
    assert cf.siegmund_arl(1.0, kappa, h) == pytest.approx(arl1, abs=0.006)
    assert cf.siegmund_arl(2.0, kappa, h) == pytest.approx(arl2, abs=0.006)


def test_siegmund_limit_and_monotonicity():
    assert cf.siegmund_arl(0.5, 0.5, 4.0) == pytest.approx((4.0 + cf.SIEGMUND_SHIFT) ** 2)  # D -> 0: b^2 (NOT ARL_0)
    import mpmath

    mpmath.mp.dps = 50

    def exact(delta, kappa, h):  # the same formula in 50-digit arithmetic
        b, D = mpmath.mpf(h) + mpmath.mpf("1.166"), mpmath.mpf(delta) - mpmath.mpf(kappa)
        return float((mpmath.e ** (-2 * D * b) + 2 * D * b - 1) / (2 * D * D))

    for eps in (1e-9, 1e-7, 1e-5, -1e-5, 5e-4, -5e-4, 2e-3, -2e-3, 0.3):  # series branch, expm1 branch, and the switch between them
        assert cf.siegmund_arl(0.5 + eps, 0.5, 4.0) == pytest.approx(exact(0.5 + eps, 0.5, 4.0), rel=1e-9)
    arls = [cf.siegmund_arl(d, 0.5, 5.0) for d in (0.0, 0.5, 1.0, 1.5, 2.0, 3.0)]
    assert all(a > b for a, b in zip(arls, arls[1:]))  # larger shifts are detected sooner
    assert cf.siegmund_arl(0.0, 0.5, 6.0) > cf.siegmund_arl(0.0, 0.5, 5.0)  # larger h -> fewer false alarms
    with pytest.raises(ValueError):
        cf.siegmund_arl(0.0, 0.5, 0.0)


def test_threshold_design_matches_the_document():
    h_day = cf.design_cusum_threshold(1440.0, 0.5)  # ~ 1 false alarm per day at 60 s steps
    h_week = cf.design_cusum_threshold(10080.0, 0.5)
    assert h_day == pytest.approx(5.424, abs=5e-4) and h_week == pytest.approx(7.361, abs=5e-4)
    assert cf.siegmund_arl(0.0, 0.5, h_day) == pytest.approx(1440.0, rel=1e-9)
    assert cf.siegmund_arl(1.0, 0.5, h_day) == pytest.approx(11.18, abs=0.006) and cf.siegmund_arl(2.0, 0.5, h_day) == pytest.approx(4.17, abs=0.006)
    assert cf.siegmund_arl(1.0, 0.5, h_week) == pytest.approx(15.05, abs=0.006) and cf.siegmund_arl(2.0, 0.5, h_week) == pytest.approx(5.46, abs=0.006)
    two = cf.design_cusum_threshold(1440.0, 0.5, two_sided=True)  # each side designed for twice the ARL_0
    assert two > h_day and cf.siegmund_arl(0.0, 0.5, two) == pytest.approx(2880.0, rel=1e-9)
    for bad in ((1.0, 0.5), (100.0, 0.0), (float("inf"), 0.5)):
        with pytest.raises(ValueError):
            cf.design_cusum_threshold(*bad)


def _run_length(stream, kappa, h, cap=200000):
    s = 0.0
    for k in range(1, cap):
        s = max(0.0, s + next(stream) - kappa)
        if s >= h:
            return k
    return cap


def _iid(rng, delta=0.0):
    while True:
        yield rng.gauss(delta, 1.0)


def test_siegmund_arl_is_confirmed_by_monte_carlo():
    rng = random.Random(11)
    n = 3000
    arl0 = sum(_run_length(_iid(rng), 0.5, 4.0) for _ in range(n)) / n
    arl1 = sum(_run_length(_iid(rng, 1.0), 0.5, 4.0) for _ in range(n)) / n
    arl2 = sum(_run_length(_iid(rng, 2.0), 0.5, 4.0) for _ in range(n)) / n
    assert arl0 == pytest.approx(cf.siegmund_arl(0.0, 0.5, 4.0), rel=0.06)  # doc simulation 331.8 +- 4.1 vs 338.1
    assert arl1 == pytest.approx(cf.siegmund_arl(1.0, 0.5, 4.0), rel=0.06)  # 8.39 vs 8.34
    assert arl2 == pytest.approx(cf.siegmund_arl(2.0, 0.5, 4.0), rel=0.08)  # 3.34 vs 3.22


def test_autocorrelated_residuals_ruin_arl0_and_whitening_restores_it():
    phi = 0.7

    def ar1(rng):
        x = rng.gauss(0, 1)
        while True:
            yield x
            x = phi * x + math.sqrt(1 - phi * phi) * rng.gauss(0, 1)

    def whitened(stream):
        prev = None
        for z in stream:
            yield z if prev is None else (z - phi * prev) / math.sqrt(1 - phi * phi)
            prev = z

    rng = random.Random(21)
    n = 1500
    raw = sum(_run_length(ar1(rng), 0.5, 4.0) for _ in range(n)) / n
    white = sum(_run_length(whitened(ar1(rng)), 0.5, 4.0) for _ in range(n)) / n
    nominal = cf.siegmund_arl(0.0, 0.5, 4.0)
    assert raw < 0.25 * nominal  # "ARL_0 thuc nho hon nhieu": false alarms cluster (measured ~ 55 vs 338)
    assert white == pytest.approx(nominal, rel=0.10)


def test_ar1_helpers():
    rng = random.Random(3)
    x, xs = rng.gauss(0, 1), []
    for _ in range(20000):
        xs.append(x)
        x = 0.7 * x + math.sqrt(1 - 0.49) * rng.gauss(0, 1)
    assert cf.lag1_autocorrelation(xs) == pytest.approx(0.7, abs=0.02)
    w = cf.whiten_ar1(xs, 0.7)
    assert len(w) == len(xs) and w[0] == xs[0] and abs(cf.lag1_autocorrelation(w)) < 0.02
    assert sum(v * v for v in w) / len(w) == pytest.approx(1.0, abs=0.03)
    assert cf.whiten_ar1(xs)[1:5] != w[1:5]  # phi estimated from the data when not given
    for bad in ([1.0, 2.0], [3.0, 3.0, 3.0]):
        with pytest.raises(ValueError):
            cf.lag1_autocorrelation(bad)
    with pytest.raises(ValueError):
        cf.whiten_ar1(xs, 1.0)
