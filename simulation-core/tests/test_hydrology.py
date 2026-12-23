"""Flood-lite / hydrology verification (DOC-02 §7.3-§7.6; MATH_AND_PHYSICS §9.3).

Every reference value is computed here from the textbook formula, independently of ``hydrology.py``.
"""

from __future__ import annotations

import math

import pytest

import hydrology as hy


# ---------------------------------------------------------------- SCS-CN
def _scs_reference(p_mm: float, cn: float, lam: float = 0.2) -> float:
    s = 25.4 * (1000.0 / cn - 10.0)
    ia = lam * s
    return 0.0 if p_mm <= ia else (p_mm - ia) ** 2 / (p_mm - ia + s)


@pytest.mark.parametrize("p,cn", [(0.0, 90.0), (5.0, 90.0), (50.0, 90.0), (100.0, 85.0), (250.0, 98.0), (80.0, 30.0)])
def test_scs_cn_matches_textbook_formula(p: float, cn: float) -> None:
    assert hy.scs_cn_runoff_mm(p, cn) == pytest.approx(_scs_reference(p, cn), rel=1e-12, abs=1e-12)


def test_scs_cn_no_runoff_below_initial_abstraction_and_bounded_by_rain() -> None:
    assert hy.scs_cn_runoff_mm(1.0, 70.0) == 0.0
    for p in (10.0, 60.0, 400.0):
        assert 0.0 <= hy.scs_cn_runoff_mm(p, 95.0) <= p


def test_incremental_runoff_sums_to_event_cumulative_runoff() -> None:
    rain = [0.0, 3.0, 12.0, 25.0, 9.0, 0.0, 4.0]
    total, cum = 0.0, 0.0
    for r in rain:
        total += hy.scs_cn_runoff_increment_mm(cum, cum + r, 88.0)
        cum += r
    assert total == pytest.approx(_scs_reference(sum(rain), 88.0), rel=1e-12)


@pytest.mark.parametrize("bad", [(-1.0, 90.0), (10.0, 20.0), (10.0, 101.0), (float("nan"), 90.0)])
def test_scs_cn_rejects_invalid_input(bad: tuple[float, float]) -> None:
    with pytest.raises(ValueError):
        hy.scs_cn_runoff_mm(*bad)


# ---------------------------------------------------------------- IDF alternating block
def test_alternating_block_storm_conserves_depth_and_peaks_in_the_middle() -> None:
    a, b, c, total, block = 1500.0, 15.0, 0.75, 60, 10
    rain = hy.alternating_block_storm(a, b, c, total, block)
    assert len(rain) == total  # one value per minute (mm per minute-step)
    # IDF: i(t) = a / (t + b)^c  [mm/h]  ->  total depth = i(T) * T / 60  [mm]
    assert sum(rain) == pytest.approx(a / (total + b) ** c * total / 60.0, rel=1e-9)
    assert min(rain) >= 0.0
    peak_minute = max(range(total), key=lambda k: rain[k])
    assert 15 <= peak_minute <= 45  # alternating-block centres the peak


# ---------------------------------------------------------------- pipe and pump (§7.6)
def test_full_pipe_manning_hand_calculation() -> None:
    d, n, s = 1.0, 0.013, 0.002
    v, q = hy.full_pipe_manning_flow(d, n, s)
    v_ref = (1.0 / n) * (d / 4.0) ** (2.0 / 3.0) * math.sqrt(s)
    assert v == pytest.approx(v_ref, rel=1e-12)
    assert q == pytest.approx(v_ref * math.pi * d**2 / 4.0, rel=1e-12)
    assert v == pytest.approx(1.365, abs=1e-3) and q == pytest.approx(1.072, abs=1e-3)


def test_pump_power_is_rho_g_q_h_over_efficiency() -> None:
    assert hy.pump_power_w(0.5, 5.0, 0.6) == pytest.approx(1000.0 * 9.81 * 0.5 * 5.0 / 0.6, rel=1e-12)
    assert hy.pump_power_w(0.0, 5.0, 0.6) == 0.0
    with pytest.raises(ValueError):
        hy.pump_power_w(0.5, 5.0, 0.0)


# ---------------------------------------------------------------- Flood-lite run
def test_flood_lite_golden_storm_closes_the_volume_budget_with_and_without_pumps() -> None:
    storm = hy.golden_three_cell_storm()
    for pumps in (False, True):
        r = hy.run_flood_lite(0.0, len(storm), rainfall_depths_mm_per_step=storm, time_step_seconds=60, enable_pumps=pumps)
        lhs = r["final_storage_volume_m3"]
        rhs = (r["cumulative_runoff_volume_m3"] - r["cumulative_drainage_volume_m3"] - r["cumulative_pumped_volume_m3"]
               - r["cumulative_boundary_outflow_m3"])
        assert lhs == pytest.approx(rhs, abs=1e-9)
        assert abs(r["mass_balance_error_m3"]) < 1e-9
        assert all(min(s["depths_m"]) >= 0.0 for s in r["series"])
        assert len(r["series"][0]["depths_m"]) == 3  # one depth per basin cell, in basin order
    with_pump = hy.run_flood_lite(0.0, len(storm), rainfall_depths_mm_per_step=storm, enable_pumps=True)
    without = hy.run_flood_lite(0.0, len(storm), rainfall_depths_mm_per_step=storm, enable_pumps=False)
    assert with_pump["cumulative_pumped_volume_m3"] > 0.0 >= without["cumulative_pumped_volume_m3"]
    assert with_pump["pump_energy_kwh"] > 0.0


def test_flood_lite_dry_and_stateful_continuation() -> None:
    dry = hy.run_flood_lite(0.0, 10)
    assert dry["max_depth_m"] == 0.0 and dry["cumulative_runoff_volume_m3"] == 0.0
    whole = hy.run_flood_lite(90.0, 20, curve_number=92.0)
    first = hy.run_flood_lite(90.0, 10, curve_number=92.0)
    second = hy.run_flood_lite(90.0, 10, curve_number=92.0, initial_state=first["final_state"])
    assert second["final_storage_volume_m3"] == pytest.approx(whole["final_storage_volume_m3"], rel=1e-9)
    assert first["cumulative_runoff_volume_m3"] + second["cumulative_runoff_volume_m3"] == pytest.approx(
        whole["cumulative_runoff_volume_m3"], rel=1e-9)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"rainfall_intensity_mm_per_hour": -1.0, "duration_minutes": 10},
        {"rainfall_intensity_mm_per_hour": 501.0, "duration_minutes": 10},
        {"rainfall_intensity_mm_per_hour": 10.0, "duration_minutes": 0},
        {"rainfall_intensity_mm_per_hour": 10.0, "duration_minutes": 121},
        {"rainfall_intensity_mm_per_hour": 10.0, "duration_minutes": 10, "curve_number": 29.0},
        {"rainfall_intensity_mm_per_hour": 10.0, "duration_minutes": 10, "time_step_seconds": 7},
        {"rainfall_intensity_mm_per_hour": 10.0, "duration_minutes": 10, "rainfall_depths_mm_per_step": [1.0]},
    ],
)
def test_flood_lite_rejects_invalid_input(kwargs: dict) -> None:
    with pytest.raises(ValueError):
        hy.run_flood_lite(**kwargs)
