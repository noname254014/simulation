"""DOC-02 §7 worked examples (labels C): rainfall, SCS-CN, Flood-lite golden case, Manning/pump, Streeter-Phelps."""

from __future__ import annotations

import math

import pytest

import hydrology as hy
import rainfall as rf
import waterquality as wq


# ---------------------------------------------------------------- §7.2 IDF, IDW
def test_idf_alternating_block_example() -> None:
    assert rf.idf_depth_mm(1500.0, 15.0, 0.75, 60.0) == pytest.approx(58.86, abs=5e-3)
    rain = hy.alternating_block_storm(1500.0, 15.0, 0.75, 60, 10)
    blocks = [sum(rain[10 * k: 10 * k + 10]) for k in range(6)]
    assert blocks == pytest.approx([5.09, 8.42, 22.36, 12.39, 6.35, 4.25], abs=5e-3)
    assert sum(rain) == pytest.approx(rf.idf_depth_mm(1500.0, 15.0, 0.75, 60.0), rel=1e-12)
    # incremental blocks of the IDF depth curve: [22.36, 12.39, 8.42, 6.35, 5.09, 4.25]
    cum = [rf.idf_depth_mm(1500.0, 15.0, 0.75, 10.0 * (k + 1)) for k in range(6)]
    inc = [cum[0]] + [cum[k] - cum[k - 1] for k in range(1, 6)]
    assert inc == pytest.approx([22.36, 12.39, 8.42, 6.35, 5.09, 4.25], abs=5e-3)


def test_idw_doc_example_and_properties() -> None:
    sts = [{"x_m": 1000.0, "y_m": 0.0, "value_mm_per_h": 20.0}, {"x_m": -2000.0, "y_m": 0.0, "value_mm_per_h": 40.0}]
    out = rf.idw_interpolate(sts, (0.0, 0.0), min_stations=2)
    assert out["value_mm_per_h"] == pytest.approx(24.0)  # w = (1, 0.25)
    assert out["interpolated"] and out["quality_flag"] == "interpolated"
    # bounded by the station extremes, exact at a station
    assert 20.0 <= rf.idw_interpolate(sts, (300.0, 400.0), min_stations=2)["value_mm_per_h"] <= 40.0
    assert rf.idw_interpolate(sts, (1000.0, 0.0), min_stations=2)["value_mm_per_h"] == 20.0


def test_idw_falls_back_to_uniform_rain_with_a_quality_flag() -> None:
    sts = [{"x_m": 0.0, "y_m": 0.0, "value_mm_per_h": 20.0}, {"x_m": 10_000.0, "y_m": 0.0, "value_mm_per_h": 40.0}]
    out = rf.idw_interpolate(sts, (100.0, 0.0), r_max_m=5_000.0, fallback_mm_per_h=33.0)  # needs >= 3 stations
    assert out["value_mm_per_h"] == 33.0 and not out["interpolated"] and out["quality_flag"] == "fallback_uniform"
    with pytest.raises(ValueError):
        rf.idw_interpolate(sts, (100.0, 0.0), r_max_m=5_000.0)
    with pytest.raises(ValueError):
        rf.idw_interpolate([{"x_m": 0.0, "y_m": 0.0, "value_mm_per_h": -1.0}], (0.0, 0.0), min_stations=1)


# ---------------------------------------------------------------- §7.3 SCS-CN
@pytest.mark.parametrize(
    "cn,s,ia,q",
    [(98, 5.18, 1.04, 94.04), (90, 28.22, 5.64, 72.63), (70, 108.86, 21.77, 32.71), (55, 207.82, 41.56, 12.83)],
)
def test_scs_cn_doc_table(cn: float, s: float, ia: float, q: float) -> None:
    s_calc = 25400.0 / cn - 254.0
    assert s_calc == pytest.approx(s, abs=5e-3) and 0.2 * s_calc == pytest.approx(ia, abs=5e-3)
    assert hy.scs_cn_runoff_mm(100.0, cn) == pytest.approx(q, abs=5e-3)


def test_scs_cn_extra_examples_and_sensitivity() -> None:
    assert hy.scs_cn_runoff_mm(310.0, 95.0) == pytest.approx(294.5, abs=0.05)
    ratio = hy.scs_cn_runoff_mm(100.0, 90.0) / hy.scs_cn_runoff_mm(100.0, 70.0)
    assert ratio == pytest.approx(2.2, abs=0.05)


def test_scs_cn_derivative_is_in_zero_one() -> None:
    """Doc proof: 0 <= Q'(P) < 1, so an incremental runoff never exceeds the incremental rain."""
    for cn in (40.0, 70.0, 98.0):
        prev = 0.0
        for p in [0.5 * k for k in range(1, 800)]:
            dq = hy.scs_cn_runoff_mm(p, cn) - hy.scs_cn_runoff_mm(p - 0.5, cn)
            assert -1e-12 <= dq < 0.5
            prev = dq
        assert prev > 0.0


def test_amc_classes_doc_examples() -> None:
    for cn2, (c1, c3) in {70: (49.5, 84.3), 80: (62.7, 90.2), 90: (79.1, 95.4)}.items():
        out = rf.scs_cn_amc(cn2)
        assert out["CN_I"] == pytest.approx(c1, abs=0.05) and out["CN_III"] == pytest.approx(c3, abs=0.05)
        assert out["CN_I"] < cn2 < out["CN_III"]
    with pytest.raises(ValueError):
        rf.scs_cn_amc(20.0)


def test_mixed_cell_area_weights_runoff_instead_of_averaging_cn() -> None:
    q = hy.mixed_scs_cn_runoff_increment_mm(0.0, 100.0, 0.7, 98.0, 70.0)
    assert q == pytest.approx(75.64, abs=5e-3)
    q_avg_cn = hy.scs_cn_runoff_mm(100.0, 0.7 * 98.0 + 0.3 * 70.0)  # CN = 89.6
    assert q_avg_cn == pytest.approx(71.65, abs=5e-3)
    assert (q - q_avg_cn) / q == pytest.approx(0.053, abs=1e-3)  # averaging CN under-predicts by 5.3 %
    assert hy.mixed_scs_cn_runoff_increment_mm(0.0, 100.0, 0.0, 98.0, 70.0) == pytest.approx(hy.scs_cn_runoff_mm(100.0, 70.0))
    assert hy.mixed_scs_cn_runoff_increment_mm(0.0, 100.0, 1.0, 98.0, 70.0) == pytest.approx(hy.scs_cn_runoff_mm(100.0, 98.0))


# ---------------------------------------------------------------- §7.4 Flood-lite golden case (TST-GOLD-03 candidate)
def test_flood_lite_golden_three_cell_case_reproduces_the_doc_table() -> None:
    storm = hy.golden_three_cell_storm()
    assert len(storm) == 90 and sum(storm) == pytest.approx(58.856619, abs=1e-6)  # 60 min of rain + 30 dry
    r = hy.run_flood_lite(0.0, len(storm), rainfall_depths_mm_per_step=storm, time_step_seconds=60, enable_pumps=False)
    by_minute = {s["minute"]: s for s in r["series"]}
    table = {
        10: ([0.000, 0.000, 0.000], 0.0000),
        30: ([10.199, 11.279, 12.845], 0.0143),
        60: ([8.573, 11.175, 47.964], 0.0533),
        90: ([2.814, 3.986, 40.871], 0.0454),
    }
    for minute, (volumes, h3) in table.items():
        row = by_minute[float(minute)]
        assert [d * 900.0 for d in row["depths_m"]] == pytest.approx(volumes, abs=6e-4)
        assert row["depths_m"][2] == pytest.approx(h3, abs=6e-5)
    assert r["cumulative_runoff_volume_m3"] == pytest.approx(93.8810, abs=5e-5)
    assert r["cumulative_drainage_volume_m3"] == pytest.approx(34.8818, abs=5e-5)
    assert r["cumulative_boundary_outflow_m3"] == pytest.approx(11.3274, abs=5e-5)
    assert r["final_storage_volume_m3"] == pytest.approx(47.6718, abs=5e-5)
    assert abs(r["mass_balance_error_m3"]) < 1e-9
    assert r["max_depth_m"] == pytest.approx(0.0533, abs=5e-5)  # peak at minute 60, above h_cap = 0.045 m


def test_steady_state_excess_depth_is_the_manning_normal_depth() -> None:
    """Doc property (d): h_ex = (n Q / (w sqrt(S)))^(3/5); check it inverts Manning's wide-channel discharge."""
    n, q, w, s = 0.03, 1.0, 30.0, 0.001
    h = hy.steady_state_excess_depth_m(q, w, n, s)
    assert (w / n) * h ** (5.0 / 3.0) * math.sqrt(s) == pytest.approx(q, rel=1e-12)
    # stability example: h_ex = 0.05 m, S = 0.001, n = 0.03 -> c = 0.238 m/s, dt_h <= 0.9 l / c = 113 s for l = 30 m
    c = (5.0 / 3.0) * math.sqrt(0.001) * 0.05 ** (2.0 / 3.0) / 0.03
    assert c == pytest.approx(0.238, abs=5e-4) and 0.9 * 30.0 / c == pytest.approx(113.0, abs=0.5)


# ---------------------------------------------------------------- §7.6 Manning pipes, pump
def test_pipe_capacity_coefficient_and_equivalent_rain_intensity() -> None:
    v, q = hy.full_pipe_manning_flow(1.0, 0.013, 0.002)
    assert (v, q) == pytest.approx((1.365, 1.0722), abs=5e-4)
    assert q == pytest.approx(0.31169 / 0.013 * 1.0 ** (8.0 / 3.0) * math.sqrt(0.002), rel=1e-4)
    assert q * 3.6e6 / 0.5e6 == pytest.approx(7.72, abs=5e-3)  # 0.5 km2 -> mm/h
    assert q * 3.6e6 / 0.1e6 == pytest.approx(38.60, abs=5e-3)  # 0.1 km2 -> mm/h


def test_pump_electric_power_doc_example() -> None:
    assert hy.pump_power_w(0.5, 5.0, 0.6) / 1000.0 == pytest.approx(40.9, abs=0.05)


# ---------------------------------------------------------------- §7.8 Streeter-Phelps
def test_streeter_phelps_doc_example() -> None:
    kd, kr, l0, d0 = 0.35, 0.7, 20.0, 1.0
    assert [wq.streeter_phelps(t, l0, kd, kr, d0) for t in (1.0, 3.0, 5.0)] == pytest.approx([4.659, 4.672, 2.902], abs=5e-4)
    out = wq.critical_deficit(l0, kd, kr, d0)
    assert out["t_c_days"] == pytest.approx(1.8339, abs=5e-5) and out["D_c_mg_L"] == pytest.approx(5.2632, abs=5e-5)


def test_streeter_phelps_equal_rate_case() -> None:
    out = wq.critical_deficit(20.0, 0.5, 0.5, 1.0)
    assert out["t_c_days"] == pytest.approx(1.9) and out["D_c_mg_L"] == pytest.approx(7.7348, abs=5e-5)
    # the limit k_r -> k_d of the general formula must agree with the special case (no cancellation blow-up)
    for eps in (1e-6, 1e-9, 1e-12):
        assert wq.streeter_phelps(1.9, 20.0, 0.5, 0.5 + eps, 1.0) == pytest.approx(7.7348, abs=1e-3)
        assert wq.critical_time(20.0, 0.5, 0.5 + eps, 1.0) == pytest.approx(1.9, abs=1e-3)


@pytest.mark.parametrize("kd,kr,d0", [(0.35, 0.7, 0.0), (0.7, 0.35, 0.0), (0.35, 0.7, 1.0), (0.7, 0.35, 1.0), (0.4, 0.4, 0.0), (0.2, 0.9, 3.0)])
def test_critical_time_is_the_deficit_maximum_for_any_ordering(kd: float, kr: float, d0: float) -> None:
    l0 = 20.0
    t_c = wq.critical_time(l0, kd, kr, d0)
    assert t_c > 0.0
    d_c = wq.streeter_phelps(t_c, l0, kd, kr, d0)
    for dt in (-0.05, 0.05):
        assert wq.streeter_phelps(t_c + dt, l0, kd, kr, d0) < d_c
    # dD/dt = 0 at t_c  <=>  K2 D_c = K1 L(t_c)
    assert kr * d_c == pytest.approx(kd * l0 * math.exp(-kd * t_c), rel=1e-9)


def test_critical_time_is_zero_when_the_deficit_only_decreases() -> None:
    kd, kr, l0 = 0.35, 0.7, 20.0
    d0 = kd * l0 / kr  # boundary: dD/dt(0) = 0
    assert wq.critical_time(l0, kd, kr, d0 * 1.01) == 0.0
    ts = [0.0, 0.5, 1.0, 2.0, 4.0, 8.0]
    ds = [wq.streeter_phelps(t, l0, kd, kr, d0 * 1.5) for t in ts]
    assert all(a > b for a, b in zip(ds, ds[1:]))


def test_temperature_correction_doc_example_and_validation() -> None:
    assert wq.temperature_corrected_rate(0.35, 25.0, 1.047) == pytest.approx(0.4404, abs=5e-5)
    assert wq.temperature_corrected_rate(0.7, 25.0, 1.024) == pytest.approx(0.7881, abs=5e-5)
    assert wq.temperature_corrected_rate(0.35, 20.0, 1.047) == 0.35
    with pytest.raises(ValueError):
        wq.temperature_corrected_rate(-0.1, 25.0, 1.047)
    with pytest.raises(ValueError):
        wq.streeter_phelps(-1.0, 20.0, 0.35, 0.7)
    with pytest.raises(ValueError):
        wq.streeter_phelps(1.0, 20.0, 0.0, 0.7)
