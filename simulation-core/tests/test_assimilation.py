"""DOC-02 §12.6 / §14.9.3: data fusion, scalar and matrix Kalman filter, NIS window, EnKF inflation/localization, model discrepancy."""

from __future__ import annotations

import math
import random

import numpy as np
import pytest

import assimilation as da

Z = [0.9, 1.1, 1.0, 0.8]


# --------------------------------------------------------------------------- inverse-variance fusion
def test_fusion_document_example():
    r = da.inverse_variance_fusion([0.30, 0.36], [0.10, 0.05])
    assert r["weights_normalised"] == pytest.approx([0.2, 0.8])
    assert r["estimate"] == pytest.approx(0.3480, abs=5e-5) and r["sigma"] == pytest.approx(0.0447, abs=5e-5)
    assert r["sigma"] < min(0.10, 0.05)  # fusing can only add information


def test_fusion_special_cases_and_validation():
    assert da.inverse_variance_fusion([1.0, 3.0], [2.0, 2.0])["estimate"] == pytest.approx(2.0)  # equal sigmas: plain mean
    one = da.inverse_variance_fusion([5.0], [0.3])
    assert one["estimate"] == 5.0 and one["sigma"] == pytest.approx(0.3)
    n = da.inverse_variance_fusion([1.0] * 4, [0.4] * 4)
    assert n["sigma"] == pytest.approx(0.4 / 2.0)  # sigma / sqrt(n)
    for args in (([], []), ([1.0], [1.0, 2.0]), ([1.0], [0.0]), ([1.0], [-1.0]), ([float("nan")], [1.0]), ([1.0], [float("inf")])):
        with pytest.raises(ValueError):
            da.inverse_variance_fusion(*args)


def test_covariance_fusion_reduces_to_inverse_variance_when_independent():
    cov = [[0.01, 0.0], [0.0, 0.0025]]
    r = da.covariance_fusion([0.30, 0.36], cov)
    ref = da.inverse_variance_fusion([0.30, 0.36], [0.10, 0.05])
    assert r["estimate"] == pytest.approx(ref["estimate"], abs=1e-12) and r["sigma"] == pytest.approx(ref["sigma"], abs=1e-12)


def test_covariance_fusion_correlated_two_source_closed_form():
    s1, s2, rho = 0.10, 0.05, 0.4
    cov = [[s1 * s1, rho * s1 * s2], [rho * s1 * s2, s2 * s2]]
    r = da.covariance_fusion([0.30, 0.36], cov)
    w1 = (s2 * s2 - rho * s1 * s2) / (s1 * s1 + s2 * s2 - 2 * rho * s1 * s2)
    assert r["weights"] == pytest.approx([w1, 1.0 - w1]) and sum(r["weights"]) == pytest.approx(1.0)
    var = (1 - rho * rho) * s1 * s1 * s2 * s2 / (s1 * s1 + s2 * s2 - 2 * rho * s1 * s2)
    assert r["sigma"] ** 2 == pytest.approx(var)
    assert r["sigma"] > da.inverse_variance_fusion([0.30, 0.36], [s1, s2])["sigma"]  # correlated errors help less
    strong = da.covariance_fusion([0.30, 0.36], [[s1 * s1, 0.9 * s1 * s2], [0.9 * s1 * s2, s2 * s2]])
    assert strong["weights"][0] < 0  # rho > s2/s1: the worse source enters with a negative weight (extrapolation)
    for bad in ([[1.0, 0.5], [0.4, 1.0]], [[-1.0, 0.0], [0.0, 1.0]], [[1.0]]):
        with pytest.raises(ValueError):
            da.covariance_fusion([1.0, 2.0], bad)


# --------------------------------------------------------------------------- scalar Kalman filter
def test_scalar_kalman_document_example():
    r = da.scalar_kalman_filter(Z, x0=0.0, P0=1.0, Q=0.01, R=0.25)
    assert r["K"] == pytest.approx([0.8016, 0.4570, 0.3320, 0.2711], abs=5e-5)
    assert r["x"] == pytest.approx([0.7214, 0.8944, 0.9295, 0.8944], abs=5e-5)
    assert r["P"] == pytest.approx([0.2004, 0.1142, 0.0830, 0.0678], abs=5e-5)
    assert r["P_pred"][0] == pytest.approx(1.01) and r["S"][0] == pytest.approx(1.26)  # P- = P0 + Q, S = P- + R
    assert r["nu"][0] == pytest.approx(0.9) and r["nis"][0] == pytest.approx(0.9**2 / 1.26)


def test_scalar_filter_recursions_match_the_textbook_formulas():
    r = da.scalar_kalman_filter(Z, 0.0, 1.0, 0.01, 0.25)
    x, p = 0.0, 1.0
    for k, z in enumerate(Z):
        pm = p + 0.01
        gain = pm / (pm + 0.25)
        x = x + gain * (z - x)
        p = (1 - gain) * pm
        assert r["K"][k] == pytest.approx(gain, rel=1e-12) and r["x"][k] == pytest.approx(x, rel=1e-12)
        assert r["P"][k] == pytest.approx(p, rel=1e-12)  # the Joseph form equals (1 - K) P- for the optimal gain


def test_diffuse_prior_with_no_process_noise_gives_the_running_mean():
    r = da.scalar_kalman_filter([2.0, 4.0, 9.0, 1.0], 0.0, 1e12, 0.0, 1.0)
    assert r["x"] == pytest.approx([2.0, 3.0, 5.0, 4.0], abs=1e-5)  # sample mean after k observations
    assert r["P"] == pytest.approx([1.0, 0.5, 1 / 3, 0.25], abs=1e-6)  # R / k


def test_covariance_converges_to_the_riccati_fixed_point():
    q, rn = 0.01, 0.25
    r = da.scalar_kalman_filter([0.0] * 80, 0.0, 1.0, q, rn)
    p_pred = 0.5 * (q + math.sqrt(q * q + 4 * q * rn))  # P- = P- Q ... : P-^2 - Q P- - Q R = 0
    assert r["P_pred"][-1] == pytest.approx(p_pred, rel=1e-9)
    assert r["K"][-1] == pytest.approx(p_pred / (p_pred + rn), rel=1e-9)


def test_sequential_sensors_equal_one_fusion_with_the_prior():
    # one step, F = I, Q = 0: posterior = inverse-variance fusion of (prior, z1, z2) -- ties Kalman and section 12.6 together
    res = da.kalman_filter([[1.0]], [[1.0], [1.0]], [[0.0]], [[0.04, 0.0], [0.0, 0.09]], [0.5], [[0.25]], [[0.9, 1.2]])
    fused = da.inverse_variance_fusion([0.5, 0.9, 1.2], [0.5, 0.2, 0.3])
    assert res["x"][0][0] == pytest.approx(fused["estimate"], abs=1e-12)
    assert res["P"][0][0][0] == pytest.approx(fused["sigma"] ** 2, abs=1e-12)
    two = da.kalman_filter([[1.0]], [[1.0]], [[0.0]], [[0.04]], [0.5], [[0.25]], [[0.9]])
    seq = da.kalman_filter([[1.0]], [[1.0]], [[0.0]], [[0.09]], two["x"][0], two["P"][0], [[1.2]])
    assert seq["x"][0][0] == pytest.approx(fused["estimate"], abs=1e-12)  # order of independent updates is irrelevant


def test_matrix_filter_constant_velocity_tracking_keeps_a_symmetric_psd_covariance():
    F, H = [[1.0, 1.0], [0.0, 1.0]], [[1.0, 0.0]]
    Q, R = [[0.01, 0.0], [0.0, 0.001]], [[0.5]]
    zs = [[float(k) + 0.3 * math.sin(k)] for k in range(1, 40)]  # truth moves at speed 1
    res = da.kalman_filter(F, H, Q, R, [0.0, 0.0], [[10.0, 0.0], [0.0, 10.0]], zs)
    for p in res["P"]:
        assert abs(p[0][1] - p[1][0]) < 1e-14 and min(np.linalg.eigvalsh(np.array(p))) > 0.0
    assert res["x"][-1][1] == pytest.approx(1.0, abs=0.1)  # the velocity (never observed) is recovered
    # Joseph form == the short form (I - K H) P- for the optimal gain
    k, pp = res["K"][5], res["P_pred"][5]
    short = np.array(pp) - np.array(k) @ np.array(H) @ np.array(pp)
    assert np.array(res["P"][5]) == pytest.approx(short, abs=1e-12)


def test_missing_observation_is_a_pure_prediction():
    r = da.kalman_filter([[1.0]], [[1.0]], [[0.02]], [[0.25]], [1.0], [[0.5]], [[1.2], None, None, [0.9]])
    assert r["nu"][1] is None and r["nis"][2] is None and r["K"][1] is None
    assert r["x"][1] == r["x"][2] == r["x"][0]  # F = 1: the mean does not move without data
    assert r["P"][1][0][0] == pytest.approx(r["P"][0][0][0] + 0.02) and r["P"][2][0][0] == pytest.approx(r["P"][0][0][0] + 0.04)


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(F=[[1.0, 0.0]], H=[[1.0]], Q=[[0.0]], R=[[1.0]], x0=[0.0], P0=[[1.0]], observations=[[0.0]]),
        dict(F=[[1.0]], H=[[1.0, 0.0]], Q=[[0.0]], R=[[1.0]], x0=[0.0], P0=[[1.0]], observations=[[0.0]]),
        dict(F=[[1.0]], H=[[1.0]], Q=[[-1.0]], R=[[1.0]], x0=[0.0], P0=[[1.0]], observations=[[0.0]]),
        dict(F=[[1.0]], H=[[1.0]], Q=[[0.0]], R=[[1.0]], x0=[0.0], P0=[[1.0]], observations=[[float("nan")]]),
        dict(F=[[1.0]], H=[[1.0]], Q=[[0.0]], R=[[1.0]], x0=[0.0], P0=[[1.0]], observations=[[1.0, 2.0]]),
        dict(F=[[1.0]], H=[[1.0]], Q=[[0.0]], R=[[1.0]], x0=[], P0=[[1.0]], observations=[[0.0]]),
    ],
)
def test_kalman_filter_input_validation(kwargs):
    with pytest.raises(ValueError):
        da.kalman_filter(**kwargs)


# --------------------------------------------------------------------------- NIS consistency (section 14.9.3)
def test_nis_window_matches_the_document_bounds():
    w = da.nis_window_check([1.0] * 10, m=2)
    assert w["dof"] == 20 and w["lower"] == pytest.approx(9.591, abs=1e-3) and w["upper"] == pytest.approx(34.170, abs=1e-3)
    assert w["consistent"] and w["verdict"] == "consistent"
    assert da.nis_window_check([4.0] * 10, 2)["verdict"] == "overconfident"  # sum 40 > 34.170
    assert da.nis_window_check([0.4] * 10, 2)["verdict"] == "overcautious"  # sum 4 < 9.591
    assert da.nis_window_check([9.591 / 10 + 1e-3] * 10, 2)["consistent"]
    wide = da.nis_window_check([1.0] * 10, 2, confidence=0.99)
    assert wide["lower"] < w["lower"] and wide["upper"] > w["upper"]
    for args in (([], 2), ([1.0], 0), ([-1.0], 1), ([float("nan")], 1)):
        with pytest.raises(ValueError):
            da.nis_window_check(*args)


def _window_verdicts(r_true, q_true, r_filter, q_filter, trials=800, n=10, seed=3):
    rng = random.Random(seed)
    eye = [[1.0, 0.0], [0.0, 1.0]]
    counts = {"consistent": 0, "overconfident": 0, "overcautious": 0}
    for _ in range(trials):
        x = [rng.gauss(0, 1), rng.gauss(0, 1)]
        zs = []
        for _k in range(n):
            x = [v + rng.gauss(0, math.sqrt(q_true)) for v in x]
            zs.append([v + rng.gauss(0, math.sqrt(r_true)) for v in x])
        res = da.kalman_filter(eye, eye, [[q_filter, 0.0], [0.0, q_filter]], [[r_filter, 0.0], [0.0, r_filter]], [0.0, 0.0], eye, zs)
        counts[da.nis_window_check(res["nis"], 2)["verdict"]] += 1
    return {k: v / trials for k, v in counts.items()}


def test_a_matched_filter_sits_inside_the_95_percent_window_about_95_percent_of_the_time():
    v = _window_verdicts(0.25, 0.01, 0.25, 0.01)
    assert v["consistent"] == pytest.approx(0.95, abs=0.03)  # 0.945 measured
    assert v["overconfident"] < 0.06 and v["overcautious"] < 0.06  # each tail ~ 2.5 %


def test_nis_window_flags_over_and_under_confident_filters():
    over = _window_verdicts(0.25, 0.01, 0.0625, 0.0025)  # R and Q four times too small
    assert over["overconfident"] > 0.9 and over["consistent"] < 0.1
    under = _window_verdicts(0.25, 0.01, 1.0, 0.04)  # four times too large
    assert under["overcautious"] > 0.85 and under["overconfident"] == 0.0


# --------------------------------------------------------------------------- EnKF baseline, inflation, localization
def test_legacy_enkf_with_a_large_ensemble_reproduces_the_kalman_filter():
    kf = da.scalar_kalman_filter(Z, 0.0, 1.0, 0.01, 0.25)
    en = da.enkf_run([[1.0]], [[1.0]], [[0.01]], [[0.25]], [0.0], [1.0], [[z] for z in Z], n_ensemble=20000, seed=1)
    means = [m[0] for m in en["filtered_means"]]
    assert means == pytest.approx(kf["x"], abs=0.015)  # sampling error ~ sqrt(P / N)
    assert en["spread_rms"] == pytest.approx([math.sqrt(p) for p in kf["P"]], rel=0.02)


def test_localized_update_without_inflation_or_taper_equals_the_plain_enkf():
    rng0 = random.Random(5)
    ens = [[rng0.gauss(0, 1), rng0.gauss(0, 2), rng0.gauss(1, 1)] for _ in range(12)]
    H, R = [[1.0, 0.0, 0.0], [0.0, 0.0, 1.0]], [[0.3, 0.0], [0.0, 0.2]]
    plain = da.enkf_update(ens, [0.5, 1.5], H, R, random.Random(9))
    new = da.enkf_update_localized(ens, [0.5, 1.5], H, R, random.Random(9))
    assert np.array(new) == pytest.approx(np.array(plain), abs=1e-12)


def test_localization_removes_spurious_corrections_far_from_the_observation():
    rng0 = random.Random(2)
    ens = [[rng0.gauss(0, 1), rng0.gauss(0, 1)] for _ in range(10)]  # two INDEPENDENT variables, small ensemble
    H, R = [[1.0, 0.0]], [[0.2]]
    plain = da.enkf_update_localized(ens, [1.0], H, R, random.Random(4))
    assert any(abs(p[1] - e[1]) > 1e-3 for p, e in zip(plain, ens))  # spurious sample correlation moves variable 2
    loc = da.enkf_update_localized(ens, [1.0], H, R, random.Random(4), loc_xy=[[1.0], [0.0]], loc_yy=[[1.0]])
    assert [m[1] for m in loc] == [e[1] for e in ens]  # taper 0: variable 2 untouched, exactly
    assert [m[0] for m in loc] == pytest.approx([m[0] for m in plain], abs=1e-12)  # taper 1: variable 1 identical


def test_inflation_scales_the_spread_and_keeps_the_mean():
    ens = [[1.0, 10.0], [2.0, 14.0], [4.0, 12.0], [5.0, 16.0]]
    out = da.inflate_ensemble(ens, 1.3)
    for i in range(2):
        m0, m1 = sum(e[i] for e in ens) / 4, sum(e[i] for e in out) / 4
        assert m1 == pytest.approx(m0)
        sd0 = math.sqrt(sum((e[i] - m0) ** 2 for e in ens) / 3)
        sd1 = math.sqrt(sum((e[i] - m1) ** 2 for e in out) / 3)
        assert sd1 == pytest.approx(1.3 * sd0)
    assert da.inflate_ensemble(ens, 1.0) == pytest.approx(np.array(ens))
    for bad in (0.9, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            da.inflate_ensemble(ens, bad)
    with pytest.raises(ValueError):
        da.inflate_ensemble([], 1.1)


def test_inflation_in_the_update_widens_the_posterior_spread():
    rng0 = random.Random(8)
    ens = [[rng0.gauss(0, 1)] for _ in range(30)]
    spread = lambda e: math.sqrt(sum((v[0] - sum(w[0] for w in e) / len(e)) ** 2 for v in e) / (len(e) - 1))  # noqa: E731
    a = da.enkf_update_localized(ens, [0.0], [[1.0]], [[0.5]], random.Random(1))
    b = da.enkf_update_localized(ens, [0.0], [[1.0]], [[0.5]], random.Random(1), inflation=1.5)
    assert spread(b) > spread(a)


def test_gaspari_cohn_values_support_and_smoothness():
    assert da.gaspari_cohn(0.0, 3.0) == 1.0 and da.gaspari_cohn(6.0, 3.0) == 0.0 and da.gaspari_cohn(100.0, 3.0) == 0.0
    assert da.gaspari_cohn(1.0, 1.0) == pytest.approx(5.0 / 24.0)  # both branches meet at r = 1
    assert da.gaspari_cohn(0.5, 1.0) == pytest.approx(0.684896, abs=1e-6) and da.gaspari_cohn(1.5, 1.0) == pytest.approx(0.016493, abs=1e-6)
    vals = [da.gaspari_cohn(d / 50.0, 1.0) for d in range(0, 101)]
    assert all(a >= b for a, b in zip(vals, vals[1:])) and min(vals) >= 0.0
    eps = 1e-6  # C^1 at the branch point
    left = (da.gaspari_cohn(1.0, 1.0) - da.gaspari_cohn(1.0 - eps, 1.0)) / eps
    right = (da.gaspari_cohn(1.0 + eps, 1.0) - da.gaspari_cohn(1.0, 1.0)) / eps
    assert left == pytest.approx(right, abs=1e-4)
    assert da.gaspari_cohn(40.0, 20.0) == da.gaspari_cohn(2.0, 1.0) == 0.0
    with pytest.raises(ValueError):
        da.gaspari_cohn(1.0, 0.0)
    with pytest.raises(ValueError):
        da.gaspari_cohn(-1.0, 1.0)


def test_gaspari_cohn_matrix_is_positive_semidefinite_so_localization_keeps_the_covariance_valid():
    pts = [0.7 * i for i in range(25)]
    mat = np.array([[da.gaspari_cohn(abs(a - b), 2.0) for b in pts] for a in pts])
    assert mat == pytest.approx(mat.T) and min(np.linalg.eigvalsh(mat)) > -1e-12
    rho = da.localization_matrix([0.0, 1.0, 5.0], [0.5], 1.0)
    assert len(rho) == 3 and len(rho[0]) == 1
    assert rho[0][0] == pytest.approx(da.gaspari_cohn(0.5, 1.0)) and rho[2][0] == 0.0


def test_localized_update_input_validation():
    ens = [[0.0, 0.0], [1.0, 1.0], [2.0, 0.5]]
    with pytest.raises(ValueError):
        da.enkf_update_localized(ens[:1], [0.0], [[1.0, 0.0]], [[1.0]], random.Random(0))
    with pytest.raises(ValueError):
        da.enkf_update_localized(ens, [0.0], [[1.0]], [[1.0]], random.Random(0))
    with pytest.raises(ValueError):
        da.enkf_update_localized(ens, [0.0], [[1.0, 0.0]], [[1.0]], random.Random(0), loc_xy=[[1.0]])


# --------------------------------------------------------------------------- Kennedy-O'Hagan structural discrepancy
def test_ignoring_the_discrepancy_biases_theta_by_the_projection_of_delta():
    x = [1.0, 2.0, 3.0]
    delta = [0.3 * math.sin(v) for v in x]
    r = da.structural_bias(x, delta, 2.0)
    assert r["bias"] == pytest.approx(sum(a * d for a, d in zip(x, delta)) / sum(a * a for a in x), rel=1e-12)
    assert r["theta_hat"] == pytest.approx(2.0661, abs=5e-5) and r["relative_bias"] == pytest.approx(0.033, abs=1e-3)  # doc: +3.2 %
    assert sum(a * e for a, e in zip(x, r["residuals"])) == pytest.approx(0.0, abs=1e-12)  # LS normal equation
    signs = [e > 0 for e in r["residuals"]]
    assert len(set(signs)) == 2  # the residual keeps the structure of delta: it is not white noise
    clean = da.structural_bias(x, [0.0] * 3, 2.0)
    assert clean["theta_hat"] == pytest.approx(2.0) and max(abs(e) for e in clean["residuals"]) < 1e-12


def test_noise_averages_out_but_the_structural_bias_does_not():
    x = [1.0, 2.0, 3.0]
    delta = [0.3 * math.sin(v) for v in x]
    rng = random.Random(1)
    mean_bias = sum(da.structural_bias(x, delta, 2.0, [rng.gauss(0.0, 0.05) for _ in x])["bias"] for _ in range(2000)) / 2000
    assert mean_bias == pytest.approx(0.06607, abs=0.004)  # noise has zero mean, delta does not
    assert abs(mean_bias) > 10 * 0.05 / math.sqrt(2000 * 14.0)  # far beyond the noise-only standard error of theta_hat


def test_structural_bias_validation():
    with pytest.raises(ValueError):
        da.structural_bias([1.0, 2.0], [0.1], 2.0)
    with pytest.raises(ValueError):
        da.structural_bias([1.0], [0.1], 2.0, noise=[0.0, 0.0])
    with pytest.raises(ValueError):
        da.least_squares_slope([0.0, 0.0], [1.0, 1.0])
