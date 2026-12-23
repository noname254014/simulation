"""DOC-02 sections 15.2-15.3: R / rho_min / TTR (KPI-11/12) and the composite KPI-25 with non-compensatory floors."""

from __future__ import annotations

import math

import numpy as np
import pytest

import resilience as rs

DT = 1e-4  # hours; the TTR grid error is <= dt, far below the documented 1e-4 relative tolerance
T_GRID = np.arange(int(round(8.0 / DT)) + 1) * DT


def _triple(kind: str, scale: float, theta: float = 0.95):
    p = rs.recovery_profile(kind, T_GRID, 0.5, scale)
    return rs.resilience_metrics(p, np.ones_like(p), DT, theta)


# --------------------------------------------------------------------------- 15.2 the worked example
def test_linear_recovery_example_matches_doc():
    m = _triple("linear", 4.0)
    assert m["R"] == pytest.approx(0.8750, rel=1e-4) and m["rho_min"] == pytest.approx(0.50)
    assert m["ttr"] == pytest.approx(3.600, rel=1e-4) and not m["ttr_censored"]


def test_exponential_recovery_example_matches_doc():
    m = _triple("exp", 2.0)
    assert m["R"] == pytest.approx(0.8773, rel=1e-4) and m["rho_min"] == pytest.approx(0.50)
    assert m["ttr"] == pytest.approx(4.605, rel=1e-4)
    assert m["ttr"] == pytest.approx(2.0 * math.log(10.0), abs=DT)  # TTR = tau ln 10


def test_closed_forms_and_lesson_of_the_triple():
    lin, ex = rs.recovery_closed_form("linear", 8.0, 0.5, 4.0), rs.recovery_closed_form("exp", 8.0, 0.5, 2.0)
    assert lin["R"] == pytest.approx(0.875) and lin["ttr"] == pytest.approx(3.6)
    assert ex["R"] == pytest.approx(1.0 - 0.5 * 2.0 * (1.0 - math.exp(-4.0)) / 8.0) and ex["ttr"] == pytest.approx(2.0 * math.log(10.0))
    # R differs by 0.3 % between the two paths while TTR differs by 28 %: R alone hides the slowness
    assert abs(ex["R"] - lin["R"]) / lin["R"] == pytest.approx(0.0026, abs=2e-4)
    assert ex["ttr"] / lin["ttr"] - 1.0 == pytest.approx(0.279, abs=2e-3)


def test_numeric_matches_closed_form_for_other_parameters():
    for kind, scale, depth, theta in (("linear", 3.0, 0.7, 0.9), ("exp", 1.0, 0.3, 0.99), ("exp", 2.5, 0.8, 0.5)):
        p = rs.recovery_profile(kind, T_GRID, depth, scale)
        m = rs.resilience_metrics(p, np.ones_like(p), DT, theta)
        cf = rs.recovery_closed_form(kind, 8.0, depth, scale, theta)
        assert m["R"] == pytest.approx(cf["R"], rel=2e-5) and m["rho_min"] == pytest.approx(cf["rho_min"])
        assert m["ttr"] == pytest.approx(cf["ttr"], abs=2 * DT)


# --------------------------------------------------------------------------- TTR semantics
def test_ttr_zero_when_never_below_theta():
    p = np.full(11, 0.97)
    assert rs.resilience_metrics(p, np.ones(11), 1.0, 0.95)["ttr"] == 0.0


def test_ttr_censored_is_not_reported_as_T():
    p = np.array([1.0, 0.5, 0.6, 0.7, 0.8, 0.9])  # still below theta at the last sample
    m = rs.resilience_metrics(p, np.ones(6), 2.0, 0.95)
    assert m["ttr"] is None and m["ttr_censored"] and m["ttr_label"] == "> T" and m["window"] == 10.0


def test_ttr_is_sustained_recovery_not_first_touch():
    # touches the threshold at i=2, falls again at i=3, recovers for good at i=5 -> TTR = (max(bad)+1) dt = 5
    p = np.array([0.5, 0.6, 0.96, 0.7, 0.8, 0.97, 0.98, 1.0])
    m = rs.resilience_metrics(p, np.ones(8), 1.0, 0.95)
    assert m["ttr"] == 5.0


def test_r_above_one_is_valid_and_not_clipped():
    p = np.array([1.2, 1.2, 1.2])
    m = rs.resilience_metrics(p, np.ones(3), 1.0)
    assert m["R"] == pytest.approx(1.2) and m["rho_min"] == pytest.approx(1.2)
    # the legacy triangle clips at q0 (kept for analysis.py) -- the new metric must not
    assert rs.resilience_triangle([1.2, 1.2, 1.2], q0=1.0, dt=1.0)["resilience_r"] == pytest.approx(1.0)


def test_baseline_with_daily_cycle_is_used_pointwise():
    t = np.linspace(0.0, 24.0, 2401)
    pb = 1.0 + 0.3 * np.sin(2.0 * math.pi * t / 24.0)
    p = 0.8 * pb  # constant 20 % loss relative to the paired baseline, whatever the cycle
    m = rs.resilience_metrics(p, pb, t[1] - t[0])
    assert m["R"] == pytest.approx(0.8) and m["rho_min"] == pytest.approx(0.8)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"dt": 0.0},
        {"dt": 1.0, "theta": 0.0},
        {"dt": 1.0, "theta": 1.1},
        {"dt": 1.0, "baseline_status": "degraded"},
    ],
)
def test_resilience_metrics_rejects_bad_arguments(kwargs):
    with pytest.raises(ValueError):
        rs.resilience_metrics([1.0, 1.0, 1.0], [1.0, 1.0, 1.0], **kwargs)


def test_resilience_metrics_rejects_bad_series():
    ok = [1.0, 1.0, 1.0]
    for p, pb in (([1.0], [1.0]), ([1.0, 1.0], ok), (ok, [1.0, 0.0, 1.0]), ([1.0, -0.1, 1.0], ok), ([1.0, float("nan"), 1.0], ok)):
        with pytest.raises(ValueError):
            rs.resilience_metrics(p, pb, 1.0)


def test_floor_tolerance_does_not_flip_the_exact_crossing():
    # P/Pb is exactly theta at i=360 on a grid whose float value can be 1 ulp off; TTR must still be 3.6 h
    p = rs.recovery_profile("linear", T_GRID, 0.5, 4.0)
    i = int(round(3.6 / DT))
    assert p[i] == pytest.approx(0.95, abs=1e-12)
    assert rs.resilience_metrics(p, np.ones_like(p), DT)["ttr"] == pytest.approx(3.6, abs=1e-9)


def test_rapidity():
    assert rs.rapidity(0.95, 0.5, 3.6) == pytest.approx(0.45 / 3.6)
    assert rs.rapidity(0.95, 0.5, None) is None and rs.rapidity(0.95, 0.5, 0.0) is None


def test_ensemble_report_with_censoring():
    p_ok = rs.recovery_profile("linear", np.arange(0, 11.0), 0.5, 4.0)
    p_slow = rs.recovery_profile("linear", np.arange(0, 11.0), 0.5, 40.0)  # never recovers inside the window
    pb = np.ones(11)
    ens = rs.resilience_ensemble([p_ok, p_ok * 0.99, p_slow], [pb, pb, pb], 1.0)
    assert ens["n_runs"] == 3 and ens["n_censored"] == 1 and ens["ttr_lower_bound"]
    for key in ("R", "rho_min", "ttr"):
        lo, hi = ens[key]["ci"]
        assert lo < ens[key]["mean"] < hi
    with pytest.raises(ValueError):
        rs.resilience_ensemble([p_ok], [pb], 1.0)


# --------------------------------------------------------------------------- 15.3 KPI-25
W = {"electricity": 0.5, "water": 0.3, "telecom": 0.2}
DT25 = 1e-3


def _kpi25(**kw):
    _, phi = rs.kpi25_toy_profiles(DT25)
    return rs.composite_kpi25(phi, W, DT25, weights_source="planner policy (demo)", **kw)


def test_kpi25_component_table_matches_doc():
    out = _kpi25(floors={"water": 0.6})
    rows = {s: (c["R"], c["rho_min"], c["ttr"]) for s, c in out["components"].items()}
    assert rows["electricity"] == pytest.approx((0.8750, 0.500, 3.600), rel=1e-4)
    assert rows["water"] == pytest.approx((0.8750, 0.500, 4.600), rel=1e-4)
    assert rows["telecom"] == pytest.approx((0.9922, 0.875, 3.600), rel=1e-4)
    comp = out["composite"]
    assert (comp["rho_min"], comp["ttr"]) == pytest.approx((0.6625, 3.900), rel=1e-4)


def test_kpi25_composite_value_and_compensation():
    out = _kpi25()
    assert out["R_comp"] == pytest.approx(0.898437, rel=1e-4)
    # linearity: R of the composite curve equals the weighted R_s (trapezoid is linear, baseline = 1)
    assert out["composite"]["R"] == pytest.approx(out["R_comp"], rel=1e-12)
    assert out["R_min_sector"] == pytest.approx(0.875, rel=1e-4) and out["R_comp"] > out["R_min_sector"]  # compensation


def test_kpi25_floor_is_not_compensable():
    out = _kpi25(floors={"water": 0.6, "electricity": 0.4})
    water = out["floor_flags"]["water"]
    assert water["violated"] and water["min_phi"] == pytest.approx(0.5) and not out["floor_flags"]["electricity"]["violated"]
    assert not out["floors_ok"]
    assert out["components"]["water"]["R"] == pytest.approx(0.875, rel=1e-4)  # R looks fine while the floor is violated
    assert _kpi25(floors={"water": 0.5})["floors_ok"]  # the floor itself is attained, not violated
    assert _kpi25()["floors_ok"]  # no floors given


def test_kpi25_requires_provenance_and_valid_weights():
    _, phi = rs.kpi25_toy_profiles(DT25)
    with pytest.raises(ValueError):
        rs.composite_kpi25(phi, W, DT25, weights_source="  ")
    for bad in ({"electricity": 0.5, "water": 0.3, "telecom": 0.3}, {"electricity": 0.5, "water": 0.5}, {"electricity": 1.5, "water": -0.3, "telecom": -0.2}):
        with pytest.raises(ValueError):
            rs.composite_kpi25(phi, bad, DT25, weights_source="x")
    with pytest.raises(ValueError):
        rs.composite_kpi25(phi, W, DT25, weights_source="x", floors={"gas": 0.5})
    phi_short = dict(phi)
    phi_short["water"] = phi["water"][:-1]
    with pytest.raises(ValueError):
        rs.composite_kpi25(phi_short, W, DT25, weights_source="x")


def test_kpi25_toy_profiles_follow_the_description():
    t, phi = rs.kpi25_toy_profiles(0.01)
    assert phi["electricity"][0] == pytest.approx(0.5) and phi["electricity"][int(4 / 0.01)] == pytest.approx(1.0)
    assert np.all(phi["water"][t < 1.0] == 1.0) and phi["water"][int(1 / 0.01)] == pytest.approx(0.5)  # tank buffer then lagged by 1 h
    assert np.all(phi["telecom"][t < 3.0] == 1.0) and phi["telecom"][int(3 / 0.01)] == pytest.approx(0.875)  # battery then present level


def test_legacy_triangle_and_bruneau_unchanged():
    tri = rs.resilience_triangle([1.0, 0.5, 0.5, 1.0], q0=1.0, dt=60.0)
    assert tri["resilience_r"] == pytest.approx(0.75) and tri["horizon_s"] == 240.0
    assert rs.bruneau_dimensions(1, 1, 1, 1)["bruneau_score"] == pytest.approx(1.0)
