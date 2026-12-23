"""Batch 21: read-only audit of the hashed ``multirate_coupling.py`` plus ``multirate_checked.py`` (B45-B47).

The legacy runner is only *called* here; nothing in it is modified (it is covered by CODE_SHA256).
"""

from __future__ import annotations

import copy
import json
import math

import pytest

import multirate_checked as mc
import multirate_coupling as mr
import simulator

BASE = {"seed": 7, "duration_minutes": 10, "demand_pcu_per_hour": 3000, "rainfall_intensity_mm_per_hour": 0, "closed_link_id": None}
HEAVY = dict(BASE, rainfall_intensity_mm_per_hour=80, duration_minutes=30, curve_number=95)
ADDITIVE = ("requested_pcu", "entered_pcu", "exited_pcu", "remaining_pcu", "origin_queue_pcu", "total_distance_pcu_km",
            "in_network_system_time_pcu_hours", "total_system_time_pcu_hours", "delay_pcu_hours")


def _max_depth(result) -> float:
    return max(p["max_depth_m"] for p in result["flood_lite"]["series"])


def test_warm_restart_two_rate_run_matches_the_one_shot_ctm() -> None:
    one = simulator.run_scenario(BASE)["baseline"]["metrics"]
    two = mr.run_two_rate_scenario(BASE, couple_flood=False)["baseline"]["metrics"]
    for key in ADDITIVE:
        assert two[key] == pytest.approx(one[key], rel=1e-9, abs=1e-9), key
    assert abs(two["mass_balance_error_pcu"]) < 1e-9


def test_flood_coupled_run_tracks_the_one_shot_pipeline() -> None:
    one = simulator.run_scenario(dict(HEAVY, couple_flood_to_traffic=True))
    two = mr.run_two_rate_scenario(HEAVY, couple_flood=True)
    assert _max_depth(two) == pytest.approx(max(p["max_depth_m"] for p in one["flood_lite"]["series"]), rel=1e-9)
    assert two["baseline"]["metrics"]["delay_pcu_hours"] == pytest.approx(one["baseline"]["metrics"]["delay_pcu_hours"], rel=1e-6)
    assert abs(two["baseline"]["metrics"]["mass_balance_error_pcu"]) < 1e-9


def test_closed_link_keeps_the_vehicle_balance() -> None:
    result = mr.run_two_rate_scenario(dict(BASE, closed_link_id=simulator._LINK_IDS[0]), couple_flood=False)
    assert abs(result["baseline"]["metrics"]["mass_balance_error_pcu"]) < 1e-9
    assert result["baseline"]["links"][0]["closed"] is True


def test_legacy_negative_runoff_silently_erases_the_rain_b46() -> None:
    kept = mr.run_two_rate_scenario(HEAVY, traffic_to_hydrology=True, runoff_per_vehicle_mm=0.0)
    erased = mr.run_two_rate_scenario(HEAVY, traffic_to_hydrology=True, runoff_per_vehicle_mm=-5.0)
    assert _max_depth(kept) > 0.0
    assert _max_depth(erased) == 0.0  # B46: clamp max(0, rain + negative extra) removes all rain, no error
    assert erased["coupling"]["runoff_per_vehicle_mm"] == -5.0


def test_checked_wrapper_rejects_what_the_legacy_runner_swallows() -> None:
    for kwargs in ({"runoff_per_vehicle_mm": -1.0}, {"runoff_per_vehicle_mm": float("nan")}, {"runoff_per_vehicle_mm": True},
                   {"runoff_per_vehicle_mm": "1"}, {"couple_flood": 1}, {"traffic_to_hydrology": "yes"},
                   {"rainfall_profile": "nonsense"}, {"rainfall_profile": "idf_alternating_block"}):
        with pytest.raises(ValueError):
            mc.run_two_rate_checked(BASE, **kwargs)


def test_legacy_profile_override_without_idf_is_ignored_silently_b47() -> None:
    plain = mr.run_two_rate_scenario(dict(BASE, rainfall_intensity_mm_per_hour=20), couple_flood=False)
    forced = mr.run_two_rate_scenario(dict(BASE, rainfall_intensity_mm_per_hour=20), couple_flood=False,
                                      rainfall_profile="idf_alternating_block")
    assert [p["max_depth_m"] for p in forced["flood_lite"]["series"]] == [p["max_depth_m"] for p in plain["flood_lite"]["series"]]
    assert forced["flood_lite"]["rainfall_profile"] == "uniform"  # label says uniform although idf was requested


def test_checked_run_adds_the_missing_fields_and_computed_verdict() -> None:
    result = mc.run_two_rate_checked(BASE, couple_flood=False)
    metrics, inv = result["baseline"]["metrics"], result["baseline"]["invariants"]
    assert metrics["congested_length_m"] is None and metrics["congested_length_status"] == "U_not_computed"
    assert inv["all_passed_legacy_constant"] is True and inv["all_passed"] is True
    assert set(inv["checks"]) == {"inv_01_mass_balance", "inv_02_cfl", "inv_09_non_negative", "state_non_negative"}
    assert result["flood_lite"]["rainfall_profile_applied"] == "uniform"


def test_checked_run_with_idf_reports_the_applied_profile() -> None:
    payload = dict(BASE, duration_minutes=30, rainfall_profile="idf_alternating_block", rainfall_intensity_mm_per_hour=0)
    result = mc.run_two_rate_checked(payload, couple_flood=False)
    assert result["flood_lite"]["rainfall_profile_applied"] == "idf_alternating_block"
    assert _max_depth(result) >= 0.0
    forced_uniform = mc.run_two_rate_checked(payload, couple_flood=False, rainfall_profile="uniform")
    assert forced_uniform["flood_lite"]["rainfall_profile_applied"] == "uniform"


def test_checked_run_equals_legacy_numbers_on_valid_input() -> None:
    legacy = mr.run_two_rate_scenario(HEAVY, couple_flood=True, traffic_to_hydrology=True, runoff_per_vehicle_mm=0.5)
    checked = mc.run_two_rate_checked(HEAVY, couple_flood=True, traffic_to_hydrology=True, runoff_per_vehicle_mm=0.5)
    assert legacy["flood_lite"]["series"] == checked["flood_lite"]["series"]
    for key in ADDITIVE:
        assert legacy["baseline"]["metrics"][key] == checked["baseline"]["metrics"][key]
    assert "runoff_unit_note" in checked["coupling"]


def test_depth_grows_with_the_traffic_runoff_coefficient() -> None:
    depths = [_max_depth(mc.run_two_rate_checked(HEAVY, traffic_to_hydrology=True, runoff_per_vehicle_mm=r)) for r in (0.0, 0.5, 1.0)]
    assert depths[0] < depths[1] < depths[2]


def test_traffic_runoff_depth_formula_and_validation() -> None:
    assert mc.traffic_runoff_depth_mm(100.0, 0.5, 1.0e6) == pytest.approx(0.05)
    assert mc.traffic_runoff_depth_mm(0.0, 0.5, 1.0e6) == 0.0
    for args in ((-1.0, 0.5, 1e6), (1.0, -0.5, 1e6), (1.0, 0.5, 0.0), (float("nan"), 0.5, 1e6), (True, 0.5, 1e6)):
        with pytest.raises(ValueError):
            mc.traffic_runoff_depth_mm(*args)


def test_recompute_invariants_is_fail_closed() -> None:
    good = mc.run_two_rate_checked(BASE, couple_flood=False)
    assert mc.recompute_invariants(good)["all_passed"] is True

    def broken(mutate):
        r = copy.deepcopy(good)
        mutate(r)
        return mc.recompute_invariants(r)

    assert broken(lambda r: r["baseline"]["metrics"].update(mass_balance_error_pcu=5.0))["all_passed"] is False
    assert broken(lambda r: r["baseline"]["invariants"].update(inv_02_max_cfl=1.2))["all_passed"] is False
    assert broken(lambda r: r["baseline"]["invariants"].update(inv_09_min_cell_count_pcu=-0.5))["all_passed"] is False
    assert broken(lambda r: r["baseline"]["metrics"].update(remaining_pcu=-1.0))["all_passed"] is False
    assert broken(lambda r: r["baseline"]["metrics"].update(mass_balance_error_pcu=float("nan")))["all_passed"] is False
    assert broken(lambda r: r["baseline"]["metrics"].pop("requested_pcu"))["all_passed"] is False
    assert mc.recompute_invariants({})["all_passed"] is False


def test_runs_are_deterministic() -> None:
    a = mc.run_two_rate_checked(HEAVY, couple_flood=True)
    b = mc.run_two_rate_checked(HEAVY, couple_flood=True)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    assert math.isfinite(a["baseline"]["metrics"]["average_speed_kmh"])
