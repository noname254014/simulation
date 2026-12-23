"""DOC-02 section 15.9: critical-slowing-down early-warning indicators (advisory; TST-UNIT-09 hooks)."""

from __future__ import annotations

import math

import numpy as np
import pytest

import ews


# --------------------------------------------------------------------------- AR(1) theory table
@pytest.mark.parametrize(
    "rho,var_factor,time_scale",
    [(0.5, 1.333, 1.44), (0.8, 2.778, 4.48), (0.9, 5.263, 9.49), (0.95, 10.256, 19.50), (0.99, 50.251, 99.50)],
)
def test_ar1_theory_table(rho, var_factor, time_scale):
    assert ews.ar1_variance_factor(rho) == pytest.approx(var_factor, abs=6e-4)
    assert ews.recovery_time_scale(rho) == pytest.approx(time_scale, abs=6e-3)


def test_theory_validation():
    for rho in (1.0, -1.0, 1.5):
        with pytest.raises(ValueError):
            ews.ar1_variance_factor(rho)
    for rho in (0.0, 1.0, -0.2):
        with pytest.raises(ValueError):
            ews.recovery_time_scale(rho)


def test_simulated_ar1_matches_stationary_variance_and_acf():
    x = ews.simulate_ar1(0.8, 200_000, 1.0, np.random.default_rng(0))
    assert x.var() == pytest.approx(ews.ar1_variance_factor(0.8), rel=0.03)
    assert np.corrcoef(x[:-1], x[1:])[0, 1] == pytest.approx(0.8, abs=0.01)
    with pytest.raises(ValueError):
        ews.simulate_ar1(1.0, 10, 1.0, np.random.default_rng(0))
    with pytest.raises(ValueError):
        ews.simulate_ar1(0.5, 10, 0.0, np.random.default_rng(0))
    with pytest.raises(ValueError):
        ews.simulate_ar1(np.full(5, 0.5), 10, 1.0, np.random.default_rng(0))  # path must have n - 1 entries


# --------------------------------------------------------------------------- estimators
def test_window_count_matches_doc():
    assert ews.rolling_windows(np.zeros(3000), 200, 10).shape == (281, 200)  # (3000 - 200)/10 + 1
    with pytest.raises(ValueError):
        ews.rolling_windows(np.zeros(50), 200, 10)


def test_ac1_window_estimator_is_biased_low_as_in_doc():
    # E[acf1] ~ rho - (1 + 4 rho)/w = 0.485 for rho = 0.5, w = 200; the doc quotes 0.485
    vals = [ews.rolling_indicators(ews.simulate_ar1(0.5, 200, 1.0, np.random.default_rng(i)), 200, 1)["ac1"][0] for i in range(2500)]
    se = np.std(vals) / math.sqrt(len(vals))
    assert np.mean(vals) == pytest.approx(0.485, abs=max(4 * se, 0.004)) and np.mean(vals) < 0.5 - 3 * se


def test_lag1_autocorrelation_exact_small_case():
    win = np.array([[1.0, -1.0, 1.0, -1.0, 1.0]])  # strictly alternating: sum d_t d_{t+1} = -4, sum d^2 = 5 (mean 0.2)
    d = win - win.mean()
    assert ews.lag1_autocorrelation_windows(win)[0] == pytest.approx(float((d[0, :-1] * d[0, 1:]).sum() / (d**2).sum()))
    with pytest.raises(ValueError):
        ews.lag1_autocorrelation_windows(np.ones((1, 10)))  # zero variance


def test_kendall_tau_against_scipy_and_extremes():
    from scipy import stats

    rng = np.random.default_rng(1)
    y = rng.normal(size=60)
    assert ews.kendall_tau(y) == pytest.approx(stats.kendalltau(np.arange(60), y)[0], abs=1e-12)
    ties = np.round(rng.normal(size=60), 1)  # tau-b with ties in y
    assert ews.kendall_tau(ties) == pytest.approx(stats.kendalltau(np.arange(60), ties)[0], abs=1e-12)
    assert ews.kendall_tau(np.arange(10.0)) == pytest.approx(1.0) and ews.kendall_tau(-np.arange(10.0)) == pytest.approx(-1.0)
    with pytest.raises(ValueError):
        ews.kendall_tau(np.ones(10))
    with pytest.raises(ValueError):
        ews.kendall_tau([1.0, 2.0])


def test_fit_ar1_recovers_parameters():
    x = ews.simulate_ar1(0.7, 50_000, 2.0, np.random.default_rng(3))
    fit = ews.fit_ar1(x)
    assert fit["rho"] == pytest.approx(0.7, abs=0.01) and fit["sigma"] == pytest.approx(2.0, rel=0.02)
    with pytest.raises(ValueError):
        ews.fit_ar1(np.ones(20))


def test_gaussian_detrend_removes_a_slow_trend_and_reports_the_choice():
    t = np.arange(3000.0)
    noise = ews.simulate_ar1(0.5, 3000, 1.0, np.random.default_rng(4))
    out = ews.gaussian_detrend(noise + 0.01 * t + 5.0 * np.sin(2 * math.pi * t / 2000.0), bandwidth=100.0)
    assert out["method"] == "gaussian" and out["bandwidth"] == 100.0
    core = out["residual"][300:-300]
    assert abs(core.mean()) < 0.3 and core.std() == pytest.approx(noise.std(), rel=0.25)
    with pytest.raises(ValueError):
        ews.gaussian_detrend(noise, 0.0)


# --------------------------------------------------------------------------- the idealised experiment (muc G)
def test_idealised_experiment_matches_doc_ranges():
    out = ews.ews_experiment(reps=150, seed=11)
    assert out["n_windows"] == 281
    assert out["ac1"]["median_tau_rise"] == pytest.approx(0.795, abs=0.04) and out["var"]["median_tau_rise"] == pytest.approx(0.759, abs=0.04)
    assert out["ac1"]["median_tau_rise"] >= 0.7 and out["var"]["median_tau_rise"] >= 0.7  # TST hook: tau >= 0.7 when rho rises
    for name in ("ac1", "var"):
        assert abs(out[name]["median_tau_null"]) < 0.06  # constant rho: tau ~ 0 (doc 0.027 / 0.025)
        assert 0.25 <= out[name]["null_quantile"] <= 0.36  # null 95th percentile about 0.3 +- 0.05
        assert out[name]["detection_rate"] >= 0.99  # idealised: exact AR(1), known noise, slow steady drift
        assert out[name]["null_exceeds_half"] <= 0.02  # a constant-rho series almost never looks like tau > 0.5
    assert out["mean_ac1_window_at_rho0"] == pytest.approx(0.485, abs=0.02)


def test_experiment_is_deterministic():
    assert ews.ews_experiment(reps=5, seed=3) == ews.ews_experiment(reps=5, seed=3)
    with pytest.raises(ValueError):
        ews.ews_experiment(reps=1)


# --------------------------------------------------------------------------- EWS_SCAN with the AR(1) bootstrap null
def test_scan_flags_a_series_with_rising_rho_but_not_a_constant_one():
    rising = ews.simulate_ar1(np.linspace(0.5, 0.98, 2999), 3000, 1.0, np.random.default_rng(6))
    flat = ews.simulate_ar1(0.5, 3000, 1.0, np.random.default_rng(5))
    a = ews.ews_scan(rising, 200, 10, B=120, seed=1)
    b = ews.ews_scan(flat, 200, 10, B=120, seed=1)
    assert a["flag_ac"] and a["flag_var"] and a["p_ac"] < 0.05 and a["tau_ac"] > 0.7
    assert not b["flag_ac"] and not b["flag_var"] and b["p_ac"] > 0.05 and b["n_windows"] == 281
    assert a["advisory"] and "never the sole reason" in a["note"] and a["detrend"]["bandwidth"] is None
    assert 0.2 < a["null_quantile_ac"] < 0.4  # the null is NOT a fixed tau threshold: it comes from the fitted bootstrap


def test_scan_with_detrending_records_the_choice_and_is_deterministic():
    t = np.arange(3000.0)
    x = ews.simulate_ar1(np.linspace(0.5, 0.98, 2999), 3000, 1.0, np.random.default_rng(8)) + 0.002 * t
    a = ews.ews_scan(x, 200, 10, B=40, seed=2, detrend_bandwidth=300.0)
    assert a["detrend"] == {"method": "gaussian", "bandwidth": 300.0}
    assert a == ews.ews_scan(x, 200, 10, B=40, seed=2, detrend_bandwidth=300.0)
    assert a != ews.ews_scan(x, 200, 10, B=40, seed=3, detrend_bandwidth=300.0)


def test_scan_enforces_the_validity_domain():
    x = ews.simulate_ar1(0.5, 1000, 1.0, np.random.default_rng(0))
    with pytest.raises(ValueError):
        ews.ews_scan(x, 50, 5, B=10, seed=0)  # window < 100 points
    ews.ews_scan(x, 50, 5, B=10, seed=0, allow_small_window=True)  # explicit override
    for kwargs in ({"B": 0}, {"level": 1.0}):
        with pytest.raises(ValueError):
            ews.ews_scan(x, 200, 10, **{"B": 10, "seed": 0, **kwargs})


def test_false_positive_rate_of_the_scan_is_near_the_nominal_level():
    flags = [ews.ews_scan(ews.simulate_ar1(0.5, 1500, 1.0, np.random.default_rng(100 + i)), 200, 20, B=60, seed=i)["flag_ac"] for i in range(40)]
    assert sum(flags) <= 8  # nominal 5 % (2 of 40); generous bound keeps the test stable


# --------------------------------------------------------------------------- advisory only
def test_ews_alone_never_justifies_action():
    alone = ews.combine_with_model_indicators(True)
    assert alone["ews_flag"] and not alone["corroborated"] and not alone["ews_may_support_action"] and not alone["sole_reason_allowed"]
    for kw in ({"rc_near_one": True}, {"aci_infinite_rate_high": True}, {"cusum_alarm": True}):
        both = ews.combine_with_model_indicators(True, **kw)
        assert both["corroborated"] and both["ews_may_support_action"] and both["advisory"] and not both["sole_reason_allowed"]
    assert not ews.combine_with_model_indicators(False, cusum_alarm=True)["ews_may_support_action"]  # no EWS flag: nothing for the EWS to support
