"""DOC-02 §12.3: GEH / RMSE / MAPE / MBE, NSE / PBIAS / RSR / KGE, POD-FAR-CSI, acceptance gate G2."""

from __future__ import annotations

import math

import pytest

import metrics as m

_Y = [10.0, 12.0, 15.0, 20.0]
_YH = [11.0, 11.0, 17.0, 18.0]
_C = [1200, 850, 2300, 640, 1500, 980, 1750, 420, 3100, 760]
_M = [1260, 910, 2050, 700, 1480, 1190, 1790, 330, 3400, 770]
_SENSOR = [0.12, 0.30, 0.45, 0.20, 0.55, 0.08, 0.38, 0.25]
_SENSOR_HAT = [0.15, 0.26, 0.50, 0.22, 0.42, 0.10, 0.35, 0.31]


# --------------------------------------------------------------------------- §12.3.1 flows
def test_rmse_mape_mbe_document_example():
    assert m.rmse(_Y, _YH) == pytest.approx(1.5811, abs=5e-5)
    assert m.mape_percent(_Y, _YH) == pytest.approx(10.4167, abs=5e-5)
    assert m.mape(_Y, _YH) * 100.0 == pytest.approx(10.4167, abs=5e-5)  # legacy helper returns a fraction
    assert m.mean_bias(_Y, _YH) == pytest.approx(sum(h - y for y, h in zip(_Y, _YH)) / 4)  # MBE = model - observed
    assert m.mean_bias(_Y, _YH) == pytest.approx(0.0)  # +1 -1 +2 -2


def test_geh_is_not_a_relative_error():
    # the same +10 % deviation gives GEH 0.976 / 3.086 / 9.759 at 100 / 1000 / 10000 veh/h
    assert m.geh_link(100.0, 110.0) == pytest.approx(0.976, abs=5e-4)
    assert m.geh_link(1000.0, 1100.0) == pytest.approx(3.086, abs=5e-4)
    assert m.geh_link(10000.0, 11000.0) == pytest.approx(9.759, abs=5e-4)
    assert m.geh_link(0.0, 0.0) == 0.0
    assert m.geh_link(500.0, 700.0) == pytest.approx(m.geh_link(700.0, 500.0))  # symmetric
    with pytest.raises(ValueError):
        m.geh_link(-1.0, 3.0)


def test_geh_acceptance_example_fails_although_total_passes():
    expected = [1.71, 2.02, 5.36, 2.32, 0.52, 6.38, 0.95, 4.65, 5.26, 0.36]
    got = [m.geh_link(c, mm) for c, mm in zip(_C, _M)]
    assert [round(g, 2) for g in got] == pytest.approx(expected, abs=0.0051)
    gate = m.link_flow_acceptance(_C, _M)
    assert gate["passing_links"] == 7 and gate["passing_fraction"] == pytest.approx(0.7)
    assert gate["total_observed"] == 13500 and gate["total_simulated"] == 13880
    assert gate["total_relative_difference"] * 100.0 == pytest.approx(2.81, abs=0.005)
    assert gate["total_geh"] == pytest.approx(3.25, abs=0.005)
    assert gate["total_within_tolerance"] and gate["total_geh_criterion_met"]  # aggregate criteria pass ...
    assert not gate["link_criterion_met"] and not gate["accepted"]  # ... the per-link gate G2 does not
    assert m.geh_report(_C, _M)["meets_85_percent_rule"] is False


def test_gate_accepts_a_good_fit_and_rejects_biased_total():
    obs = [1000.0] * 20
    assert m.link_flow_acceptance(obs, [1010.0] * 20)["accepted"]
    biased = m.link_flow_acceptance(obs, [1080.0] * 20)  # every link GEH 2.4 (<5), but total +8 % > 5 %
    assert biased["link_criterion_met"] and not biased["total_within_tolerance"] and not biased["accepted"]
    with pytest.raises(ValueError):
        m.link_flow_acceptance([0.0, 0.0], [1.0, 1.0])


def test_counts_must_be_converted_to_hourly_before_geh():
    assert m.hourly_flow(300, 15) == 1200.0  # 15-min counts x 4
    raw = m.geh_link(300.0, 330.0)  # GEH on 15-min counts understates the discrepancy ...
    hourly = m.geh_link(m.hourly_flow(300, 15), m.hourly_flow(330, 15))
    assert hourly == pytest.approx(2.0 * raw)  # ... by exactly sqrt(4)
    with pytest.raises(ValueError):
        m.hourly_flow(10, 0)


def test_secondary_flow_bands():
    band = m.flow_tolerance_band_check(_C, _M)
    assert band["within_band"] == [True, True, True, True, True, False, True, True, True, True]
    assert band["fraction"] == pytest.approx(0.9) and band["criterion_met"]
    edge = m.flow_tolerance_band_check([700.0, 2700.0, 3000.0], [800.0, 2700.0 * 1.15, 3400.0])
    assert edge["within_band"] == [True, True, True]  # +100 at <700 excluded boundary 700 uses 15 %: 105 ok
    assert m.flow_tolerance_band_check([699.0], [799.1])["within_band"] == [False]


def test_wmape_handles_zero_references_mape_does_not():
    obs = [0.0, 10.0, 20.0]
    sim = [1.0, 12.0, 18.0]
    assert m.wmape(obs, sim) == pytest.approx(100.0 * 5.0 / 30.0)
    with pytest.raises(ValueError):
        m.mape_percent(obs, sim)  # undefined: no silent dropping of the pair
    with pytest.raises(ValueError):
        m.wmape([0.0, 0.0], [1.0, 1.0])
    assert m.wmape(_Y, _YH) == pytest.approx(100.0 * 6.0 / 57.0)


# --------------------------------------------------------------------------- §12.3.2 speeds
def test_space_mean_speed_is_harmonic():
    assert m.harmonic_mean_speed([10.0, 10.0, 40.0]) == pytest.approx(13.3333333)
    assert m.harmonic_mean_speed([10.0, 10.0, 40.0]) < sum([10.0, 10.0, 40.0]) / 3
    assert m.harmonic_mean_speed([7.0] * 5) == pytest.approx(7.0)
    with pytest.raises(ValueError):
        m.harmonic_mean_speed([5.0, 0.0])


def test_travel_time_criterion():
    obs = [600.0, 300.0, 100.0, 900.0, 1200.0, 60.0, 400.0]
    sim = [660.0, 340.0, 150.0, 900.0, 1100.0, 100.0, 440.0]
    r = m.travel_time_criterion(obs, sim)
    # 100 s with 50 s error: 15 % = 15 s, but the 60 s floor applies -> within; 300 s +40 s: 45 s allowed -> within
    assert r["within"] == [True, True, True, True, True, True, True]
    assert r["fraction"] == 1.0 and r["criterion_met"]
    bad = m.travel_time_criterion([600.0, 600.0], [700.0, 600.0])  # +100 s > max(90, 60)
    assert bad["within"] == [False, True] and not bad["criterion_met"]
    with pytest.raises(ValueError):
        m.travel_time_criterion([0.0], [1.0])


# --------------------------------------------------------------------------- §12.3.3 depth series
def test_depth_series_example():
    assert m.nash_sutcliffe(_SENSOR, _SENSOR_HAT) == pytest.approx(0.8522, abs=5e-5)
    assert m.pbias(_SENSOR, _SENSOR_HAT) == pytest.approx(0.86, abs=0.005)
    assert m.rmse(_SENSOR, _SENSOR_HAT) == pytest.approx(0.0583, abs=5e-5)
    assert m.mae(_SENSOR, _SENSOR_HAT) == pytest.approx(0.0475, abs=5e-5)
    assert m.rsr(_SENSOR, _SENSOR_HAT) == pytest.approx(0.3844, abs=5e-5)
    # relations the definitions imply
    assert m.rsr(_SENSOR, _SENSOR_HAT) ** 2 == pytest.approx(1.0 - m.nash_sutcliffe(_SENSOR, _SENSOR_HAT), rel=1e-12)


def test_pbias_sign_is_opposite_to_mbe():
    # PBIAS > 0 means the model UNDER-estimates; MBE = model - observed is then negative
    obs = [10.0, 20.0, 30.0]
    low = [8.0, 18.0, 28.0]
    assert m.pbias(obs, low) > 0 and m.mean_bias(obs, low) < 0
    assert m.pbias(obs, low) == pytest.approx(-100.0 * m.mean_bias(obs, low) * 3 / 60.0)


def test_kge_perfect_and_components():
    y = [1.0, 2.0, 4.0, 3.0]
    perfect = m.kge(y, y)
    assert perfect["kge"] == pytest.approx(1.0) and perfect["r"] == pytest.approx(1.0)
    assert perfect["alpha"] == pytest.approx(1.0) and perfect["beta"] == pytest.approx(1.0)
    scaled = m.kge(y, [2.0 * v for v in y])  # r = 1, alpha = beta = 2
    assert scaled["kge"] == pytest.approx(1.0 - math.sqrt(2.0))
    ex = m.kge(_SENSOR, _SENSOR_HAT)
    assert ex["beta"] == pytest.approx(sum(_SENSOR_HAT) / sum(_SENSOR))
    assert ex["kge"] == pytest.approx(1.0 - math.sqrt((ex["r"] - 1) ** 2 + (ex["alpha"] - 1) ** 2 + (ex["beta"] - 1) ** 2))
    assert -1.0 < ex["kge"] < 1.0
    with pytest.raises(ValueError):
        m.kge([1.0, 1.0], [1.0, 2.0])


def test_peak_errors_and_ties():
    t = list(range(8))
    r = m.peak_errors(t, _SENSOR, _SENSOR_HAT)
    assert r["dh_peak"] == pytest.approx(-0.05)  # 0.50 vs 0.55
    assert r["dt_peak"] == -2.0  # simulated peak at t=2, observed at t=4
    tie = m.peak_errors([0.0, 60.0, 120.0], [1.0, 3.0, 3.0], [3.0, 3.0, 1.0])
    assert tie["dt_peak"] == pytest.approx(-60.0)  # first occurrence on both sides
    with pytest.raises(ValueError):
        m.peak_errors([0.0], [1.0, 2.0], [1.0, 2.0])


def test_pearson_r_known_values():
    assert m.pearson_r([1, 2, 3, 4], [2, 4, 6, 8]) == pytest.approx(1.0)
    assert m.pearson_r([1, 2, 3, 4], [8, 6, 4, 2]) == pytest.approx(-1.0)
    with pytest.raises(ValueError):
        m.pearson_r([1, 1, 1], [1, 2, 3])


# --------------------------------------------------------------------------- flood points
def test_contingency_scores_document_example():
    s = m.contingency_scores(9, 3, 4)
    assert s["POD"] == pytest.approx(0.7500, abs=5e-5)
    assert s["FAR"] == pytest.approx(0.3077, abs=5e-5)
    assert s["CSI"] == pytest.approx(0.5625, abs=5e-5)


def test_contingency_undefined_scores_are_none_not_zero():
    s = m.contingency_scores(0, 0, 0)
    assert s["POD"] is None and s["FAR"] is None and s["CSI"] is None
    s2 = m.contingency_scores(0, 5, 0)  # missed everything, no false alarms
    assert s2["POD"] == 0.0 and s2["FAR"] is None and s2["CSI"] == 0.0
    with pytest.raises(ValueError):
        m.contingency_scores(-1, 0, 0)


# --------------------------------------------------------------------------- validation of inputs
@pytest.mark.parametrize("fn", [m.rmse, m.mae, m.mean_bias, m.mape_percent, m.wmape, m.pbias, m.nash_sutcliffe])
def test_all_paired_metrics_reject_bad_input(fn):
    with pytest.raises(ValueError):
        fn([1.0, 2.0], [1.0])
    with pytest.raises(ValueError):
        fn([], [])
    with pytest.raises(ValueError):
        fn([1.0, float("nan")], [1.0, 2.0])


def test_constant_observation_makes_nse_rsr_undefined():
    with pytest.raises(ValueError):
        m.nash_sutcliffe([2.0, 2.0, 2.0], [1.0, 2.0, 3.0])
    with pytest.raises(ValueError):
        m.rsr([2.0, 2.0, 2.0], [1.0, 2.0, 3.0])
