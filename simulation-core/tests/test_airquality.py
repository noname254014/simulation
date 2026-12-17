"""MOD-AIR against the worked examples of DOC-02 §10 (labels C) and the policies it states."""

from __future__ import annotations

import math

import pytest

import airquality as aq
import chemistry as chem


# ---------------------------------------------------------------- §10.3 Briggs urban sigmas
@pytest.mark.parametrize(
    "group,expected",
    [
        ("AB", [(31.38, 25.17), (146.06, 146.97), (270.45, 339.41)]),
        ("C", [(21.57, 20.00), (100.42, 100.00), (185.93, 200.00)]),
        ("D", [(15.69, 13.79), (73.03, 65.28), (135.22, 122.79)]),
    ],
)
def test_briggs_urban_table(group: str, expected: list[tuple[float, float]]) -> None:
    for x, (sy, sz) in zip((100.0, 500.0, 1000.0), expected):
        assert aq.brigg_urban_sigma(x, group, "y") == pytest.approx(sy, abs=5e-3)
        assert aq.brigg_urban_sigma(x, group, "z") == pytest.approx(sz, abs=5e-3)


def test_sigmas_grow_with_distance_and_are_ordered_by_stability() -> None:
    for comp in ("y", "z"):
        for g in ("AB", "C", "D"):
            vals = [aq.brigg_urban_sigma(x, g, comp) for x in (50.0, 100.0, 300.0, 1000.0, 5000.0)]
            assert all(a < b for a, b in zip(vals, vals[1:]))
        assert aq.brigg_urban_sigma(500.0, "AB", comp) > aq.brigg_urban_sigma(500.0, "C", comp) > aq.brigg_urban_sigma(500.0, "D", comp)
    with pytest.raises(ValueError):
        aq.brigg_urban_sigma(100.0, "E", "y")  # E-F are not closed (policy)


def test_point_source_doc_examples() -> None:
    c = lambda **kw: aq.gauss_ground_conc(1.0, 3.0, kw.pop("x", 200.0), **kw)  # noqa: E731
    assert c(H=0.0, stability_group="C") == pytest.approx(62.7, abs=0.05)
    assert c(H=0.0, stability_group="D") == pytest.approx(126.7, abs=0.05)
    d0, d20 = c(H=0.0, stability_group="D"), c(H=20.0, stability_group="D")
    assert d20 == pytest.approx(96.7, abs=0.05) and d20 / d0 == pytest.approx(0.7631, abs=5e-5)
    assert c(y=40.0, H=0.0, stability_group="D") == pytest.approx(54.5, abs=0.05)


def test_line_source_doc_examples() -> None:
    d = [aq.line_source_conc(1e-3, 3.0, x, 0.0, "D") for x in (100.0, 200.0, 500.0)]
    c = [aq.line_source_conc(1e-3, 3.0, x, 0.0, "C") for x in (100.0, 200.0, 500.0)]
    assert d == pytest.approx([19.28, 9.78, 4.07], abs=5e-3)
    assert c == pytest.approx([13.30, 6.65, 2.66], abs=5e-3)


def test_plume_properties_linear_in_q_inverse_in_u_and_calm_wind_rejected() -> None:
    base = aq.gauss_ground_conc(1.0, 3.0, 300.0, 0.0, 10.0, "C")
    assert aq.gauss_ground_conc(2.5, 3.0, 300.0, 0.0, 10.0, "C") == pytest.approx(2.5 * base)
    assert aq.gauss_ground_conc(1.0, 6.0, 300.0, 0.0, 10.0, "C") == pytest.approx(base / 2.0)
    assert aq.gauss_ground_conc(1.0, 3.0, 300.0, 50.0, 10.0, "C") < base
    with pytest.raises(ValueError):
        aq.gauss_ground_conc(1.0, 0.5, 300.0)  # u < 1 m/s: E-SIM-012


def test_crosswind_integral_of_the_point_plume_equals_the_infinite_line_source() -> None:
    """Integrating the point-source plume over y reproduces the line-source formula (consistency of §10.3)."""
    x, u, h, g = 400.0, 3.0, 5.0, "D"
    sy = aq.brigg_urban_sigma(x, g, "y")
    n, half = 4000, 12.0 * sy
    dy = 2.0 * half / n
    total = sum(aq.gauss_ground_conc(1.0, u, x, -half + (i + 0.5) * dy, h, g) for i in range(n)) * dy
    assert total == pytest.approx(aq.line_source_conc(1.0, u, x, h, g), rel=1e-6)


def test_plume_domain_flags() -> None:
    assert aq.plume_domain_flags(500.0, 3.0) == []
    assert aq.plume_domain_flags(50.0, 3.0) == ["x_below_100m"]
    assert set(aq.plume_domain_flags(20_000.0, 0.5)) == {"x_above_10km", "calm_wind"}


# ---------------------------------------------------------------- §10.4 meteorology
@pytest.mark.parametrize(
    "wind,kwargs,expected",
    [
        (1.0, dict(daytime=True, insolation="strong"), "A"),
        (1.0, dict(daytime=True, insolation="moderate"), "A-B"),
        (2.5, dict(daytime=True, insolation="slight"), "C"),
        (2.5, dict(daytime=False, night_cloud="cloudy"), "E"),
        (2.5, dict(daytime=False, night_cloud="clear"), "F"),
        (4.0, dict(daytime=False, night_cloud="clear"), "E"),
        (5.5, dict(daytime=True, insolation="moderate"), "C-D"),
        (7.0, dict(daytime=True, insolation="strong"), "C"),
        (7.0, dict(daytime=False, night_cloud="clear"), "D"),
        (1.0, dict(daytime=False, night_cloud="clear"), None),  # no entry: AIR must not run
    ],
)
def test_pasquill_table(wind: float, kwargs: dict, expected: str | None) -> None:
    assert aq.pasquill_class(wind, **kwargs) == expected


def test_pasquill_band_edges_and_validation() -> None:
    assert aq.pasquill_class(2.0, daytime=True, insolation="strong") == "A-B"  # [2, 3)
    assert aq.pasquill_class(6.0, daytime=True, insolation="strong") == "C"  # (> 6) row starts at 6
    with pytest.raises(ValueError):
        aq.pasquill_class(3.0, daytime=True)
    with pytest.raises(ValueError):
        aq.pasquill_class(-1.0, daytime=True, insolation="strong")


def test_stability_policy_maps_e_f_to_d_with_a_flag() -> None:
    assert aq.resolve_stability_group("E") == {"group": "D", "stability_unverified": True}
    assert aq.resolve_stability_group("F") == {"group": "D", "stability_unverified": True}
    assert aq.resolve_stability_group("B") == {"group": "AB", "stability_unverified": False}
    assert aq.resolve_stability_group("C-D")["group"] == "D"
    with pytest.raises(ValueError):
        aq.resolve_stability_group("Z")


def test_power_law_wind_profile() -> None:
    assert aq.wind_at_height(3.0, 10.0, 10.0, "D") == 3.0
    assert aq.wind_at_height(3.0, 20.0, 10.0, "D") == pytest.approx(3.0 * 2.0 ** 0.25)
    assert aq.wind_at_height(3.0, 20.0, 10.0, "AB") == pytest.approx(3.0 * 2.0 ** 0.15)
    assert aq.wind_at_height(3.0, 20.0, 10.0, "C") < aq.wind_at_height(3.0, 20.0, 10.0, "D")
    with pytest.raises(ValueError):
        aq.wind_at_height(3.0, 0.0, 10.0, "D")


# ---------------------------------------------------------------- §10.2 emission bridge
def test_road_emission_bridge_units_and_scaling() -> None:
    shares = {"2W": 0.8, "CAR": 0.15, "HV": 0.05}
    ef = {"2W": 0.05, "CAR": 0.02, "HV": 0.30}  # g/(veh km), placeholder values
    pce_mean = 0.49
    q = aq.road_emission_g_per_m_s(0.49, shares, ef, pce_mean)  # 0.49 PCU/s = 1 veh/s
    assert q == pytest.approx((0.8 * 0.05 + 0.15 * 0.02 + 0.05 * 0.30) / 1000.0)
    assert aq.road_emission_g_per_m_s(0.98, shares, ef, pce_mean) == pytest.approx(2.0 * q)
    assert aq.road_emission_g_per_m_s(0.0, shares, ef, pce_mean) == 0.0
    with pytest.raises(ValueError):
        aq.road_emission_g_per_m_s(1.0, {"2W": 0.5}, ef, pce_mean)
    with pytest.raises(ValueError):
        aq.road_emission_g_per_m_s(1.0, shares, {"2W": 0.05}, pce_mean)


# ---------------------------------------------------------------- §10.5 Leighton
def test_leighton_doc_example() -> None:
    out = aq.leighton_no_no2_o3(40.0, 60.0, 298.15)
    assert out["K_ppb"] == pytest.approx(16.59, abs=0.011)
    assert out["no2_ppb"] == pytest.approx(26.70, abs=0.01)
    assert out["no_ppb"] == pytest.approx(13.30, abs=0.01) and out["o3_ppb"] == pytest.approx(33.30, abs=0.01)
    k_molec = 8.0e-3 / (3.0e-12 * math.exp(-1500.0 / 298.15))
    assert k_molec == pytest.approx(4.082e11, rel=5e-4)
    assert 3.0e-12 * math.exp(-1500.0 / 298.15) == pytest.approx(1.960e-14, rel=5e-4)


@pytest.mark.parametrize("temp,k", [(288.15, 19.09), (298.15, 16.59), (308.15, 14.56)])
def test_leighton_k_depends_on_temperature_as_in_the_doc(temp: float, k: float) -> None:
    assert aq.leighton_no_no2_o3(40.0, 60.0, temp)["K_ppb"] == pytest.approx(k, abs=0.015)


def test_leighton_satisfies_the_equilibrium_and_conservation() -> None:
    for n, x, t in [(40, 60, 298.15), (5, 80, 288.15), (120, 30, 308.15), (0.0, 50, 298.15)]:
        out = aq.leighton_no_no2_o3(n, x, t)
        assert out["no_ppb"] + out["no2_ppb"] == pytest.approx(n)
        assert out["o3_ppb"] + out["no2_ppb"] == pytest.approx(x)
        assert min(out["no_ppb"], out["no2_ppb"], out["o3_ppb"]) >= -1e-12
        if n > 0 and out["no2_ppb"] > 0:
            assert out["no_ppb"] * out["o3_ppb"] / out["no2_ppb"] == pytest.approx(out["K_ppb"], rel=1e-9)


def test_leighton_night_is_flagged_as_an_upper_bound_and_inputs_validated() -> None:
    night = aq.leighton_no_no2_o3(40.0, 60.0, j_no2=0.0)
    assert night["night_upper_bound"] and night["no2_ppb"] == pytest.approx(40.0)  # all NOx as NO2, limited by Ox
    assert not aq.leighton_no_no2_o3(40.0, 60.0)["night_upper_bound"]
    with pytest.raises(ValueError):
        aq.leighton_no_no2_o3(-1.0, 60.0)
    with pytest.raises(ValueError):
        aq.leighton_no_no2_o3(40.0, 60.0, j_no2=-1e-3)


# ---------------------------------------------------------------- §10.6 AQI and NowCast
@pytest.mark.parametrize("c,aqi", [(12, 24), (25, 50), (40, 80), (60, 117), (100, 164), (200, 250)])
def test_vietnam_aqi_pm25_doc_examples(c: float, aqi: int) -> None:
    assert aq.aqi_vn("PM2.5", c)["aqi"] == aqi


def test_vietnam_aqi_labels_breakpoints_and_cap() -> None:
    # (concentration, AQI, label): index <= 50 Tot, <= 100 Trung binh, <= 150 Kem, <= 200 Xau, <= 300 Rat xau, else Nguy hai
    for c, idx, label in [(25, 50, "Tốt"), (50, 100, "Trung bình"), (80, 150, "Kém"), (150, 200, "Xấu"),
                          (250, 300, "Rất xấu"), (350, 400, "Nguy hại"), (500, 500, "Nguy hại")]:
        out = aq.aqi_vn("PM2.5", c)
        assert out["aqi"] == idx and out["label_vi"] == label
    assert aq.aqi_vn("PM2.5", 5000)["aqi"] == 500
    assert aq.aqi_vn("NO2", 100)["aqi"] == 50 and aq.aqi_vn("NO2", 700)["aqi"] == 150
    vals = [aq.aqi_vn("PM2.5", c)["aqi"] for c in range(0, 520, 5)]
    assert all(a <= b for a, b in zip(vals, vals[1:]))  # monotone
    with pytest.raises(ValueError):
        aq.aqi_vn("O3", 10)


def test_overall_aqi_is_the_maximum_sub_index() -> None:
    out = aq.aqi_overall(pm25_ugm3=60.0, no2_ugm3=150.0)  # 117 vs 75
    assert out["aqi"] == 117 and out["dominant"] == "PM2.5"
    assert aq.aqi_overall(pm25_ugm3=10.0, no2_ugm3=500.0)["dominant"] == "NO2"
    with pytest.raises(ValueError):
        aq.aqi_overall()


def test_nowcast_doc_examples() -> None:
    steady = [48, 52, 60, 75, 90, 85, 70, 66, 60, 58, 55, 50]
    out = aq.nowcast_pm25(steady)
    assert out["weight_w"] == pytest.approx(0.5333, abs=5e-5)
    assert out["nowcast_ugm3"] == pytest.approx(55.234, abs=5e-4) and out["flat_mean_ugm3"] == pytest.approx(64.083, abs=5e-4)
    assert aq.aqi_vn("PM2.5", 55.234)["aqi"] == 109 and aq.aqi_vn("PM2.5", 55.234)["label_vi"] == "Kém"
    rising = [120, 90, 60, 40, 30, 25, 22, 20, 20, 18, 18, 15]
    out = aq.nowcast_pm25(rising)
    assert out["weight_w"] == 0.5 and out["nowcast_ugm3"] == pytest.approx(94.17, abs=5e-3)
    assert out["flat_mean_ugm3"] == pytest.approx(39.83, abs=5e-3)  # NowCast reacts faster than the flat mean


def test_nowcast_missing_data_rule_and_properties() -> None:
    series = [48, 52, 60, 75, 90, 85, 70, 66, 60, 58, 55, 50]
    # one of the three most recent hours missing is allowed, two missing is not
    ok = aq.nowcast_pm25([None, 52, 60] + series[3:])
    assert ok["n_missing"] == 1 and ok["n_hours"] == 11
    with pytest.raises(ValueError):
        aq.nowcast_pm25([None, None, 60] + series[3:])
    with pytest.raises(ValueError):
        aq.nowcast_pm25([-1.0, 5.0, 6.0])
    # constant series -> NowCast equals the constant; result stays inside [min, max]
    assert aq.nowcast_pm25([30.0] * 12)["nowcast_ugm3"] == pytest.approx(30.0)
    out = aq.nowcast_pm25(series)["nowcast_ugm3"]
    assert min(series) <= out <= max(series)
    assert aq.nowcast_pm25([0.0] * 12)["nowcast_ugm3"] == 0.0  # all-zero window: no division by zero


# ---------------------------------------------------------------- US AQI helper regression (gap between bands)
@pytest.mark.parametrize("c,aqi", [(0.0, 0.0), (12.0, 50.0), (12.05, 50.0), (12.1, 51.0), (35.45, 100.0), (55.46, 150.0), (500.4, 500.0)])
def test_us_aqi_has_no_gap_between_bands(c: float, aqi: float) -> None:
    assert aq.aqi_pm25(c)["aqi"] == pytest.approx(aqi, abs=0.05)


def test_us_aqi_caps_above_the_table_and_rejects_bad_input() -> None:
    top = aq.aqi_pm25(900.0)
    assert top["aqi"] == 500 and top["capped"] and top["category"] == "Hazardous"
    assert aq.aqi_pm10(54.7)["aqi"] == pytest.approx(50.0, abs=0.05)  # truncated to 54
    with pytest.raises(ValueError):
        aq.aqi_pm25(-1.0)
    with pytest.raises(ValueError):
        aq.aqi_pm25(float("nan"))


# ---------------------------------------------------------------- reduced NO/NO2/O3 ODE (not in the doc; conservation checks)
def test_reduced_chemistry_conserves_nox_and_ox_without_sources() -> None:
    out = chem.simulate_no_no2_o3(t_end_min=60.0, dt_min=0.5)
    first, last = out["series"][0], out["series"][-1]
    assert last["NO"] + last["NO2"] == pytest.approx(first["NO"] + first["NO2"], rel=1e-9)
    assert last["O3"] + last["NO2"] == pytest.approx(first["O3"] + first["NO2"], rel=1e-9)
    assert out["negative_clipped_ppb"] == 0.0


def test_reduced_chemistry_source_adds_exactly_the_emitted_nox() -> None:
    s, t = 0.4, 30.0
    out = chem.simulate_no_no2_o3(t_end_min=t, dt_min=0.5, nox_source_ppb_per_min=s)
    first, last = out["series"][0], out["series"][-1]
    assert (last["NO"] + last["NO2"]) - (first["NO"] + first["NO2"]) == pytest.approx(s * t, rel=1e-9)
    with pytest.raises(ValueError):
        chem.simulate_no_no2_o3(primary_no2_fraction=1.5)


def test_reduced_chemistry_reaches_the_pss_ratio() -> None:
    k1, k2 = 0.05, 0.02
    out = chem.simulate_no_no2_o3(t_end_min=2000.0, dt_min=0.5, k1=k1, k2=k2)
    fin = out["final_ppb"]
    assert fin["NO2"] / fin["NO"] == pytest.approx(k1 * fin["O3"] / k2, rel=1e-6)
