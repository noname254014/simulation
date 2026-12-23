"""``invariants.py`` (INV-lite library used by ``analysis.py``): fail-closed behaviour on NaN/inf and array leaves.

The complete INV-01 ... INV-20 gate is ``invariant_gate.py`` (tested in ``test_invariant_gate.py``)."""

from __future__ import annotations

import math

import numpy as np
import pytest

import invariant_gate as gate
import invariants as inv

NAN = float("nan")
INF = float("inf")


# --- INV-09 finite / non-negative ------------------------------------------------------------------------------
def test_finite_nonneg_passes_clean_nested_state():
    out = inv.check_finite_nonneg({"a": 1.0, "b": [0.0, 2, {"c": 3.5}], "s": "text", "n": None, "flag": True}, tol=1e-9)
    assert out["ok"] and out["count"] == 0


@pytest.mark.parametrize("bad", [NAN, INF, -INF])
def test_finite_nonneg_flags_nonfinite_leaves_with_their_path(bad):
    out = inv.check_finite_nonneg({"links": [{"q": 1.0}, {"q": bad}]})
    assert not out["ok"] and out["violations"][0][0] == "$.links[1].q"


def test_finite_nonneg_negative_only_checked_when_a_tolerance_is_given():
    assert inv.check_finite_nonneg({"h": -1.0})["ok"]
    out = inv.check_finite_nonneg({"h": -1.0}, tol=1e-9)
    assert not out["ok"] and out["count"] == 1
    assert inv.check_finite_nonneg({"h": -1e-12}, tol=1e-9)["ok"]


def test_finite_nonneg_inspects_numpy_arrays_b49():
    """Before the fix a NaN inside an ndarray leaf passed INV-09 because arrays were neither dict nor list."""
    out = inv.check_finite_nonneg({"h": np.array([1.0, NAN, 3.0]), "u": np.array([[0.0, INF]])})
    assert not out["ok"] and out["count"] == 2
    paths = {p for p, _ in out["violations"]}
    assert paths == {"$.h[1]", "$.u[1]"}
    neg = inv.check_finite_nonneg({"h": np.array([1.0, -2.0])}, tol=1e-9)
    assert not neg["ok"] and neg["violations"][0] == ("$.h[1]", -2.0)
    assert inv.check_finite_nonneg({"h": np.array([1, 2, 3]), "m": np.zeros((2, 2))}, tol=1e-9)["ok"]


def test_finite_nonneg_limits_the_violation_list_to_fifty():
    out = inv.check_finite_nonneg({"x": [NAN] * 80})
    assert out["count"] == 80 and len(out["violations"]) == 50


# --- INV-11 / INV-demand ----------------------------------------------------------------------------------------
def test_metro_conservation_balance_and_missing_keys():
    ok = inv.check_metro_conservation({"platform_waiting": 10, "onboard": 30, "exited": 60, "entered": 100})
    assert ok["ok"] and ok["abs_error"] == 0
    bad = inv.check_metro_conservation({"platform_waiting": 10, "onboard": 30, "exited": 61, "entered": 100})
    assert not bad["ok"] and bad["abs_error"] == 1
    assert not inv.check_metro_conservation({"onboard": 1})["ok"]
    assert not inv.check_metro_conservation({"platform_waiting": NAN, "onboard": 0, "exited": 0, "entered": 1})["ok"]


def test_demand_conservation_uses_a_relative_tolerance():
    assert inv.check_demand_conservation(1000.0, 900.0, 600.0, 300.0, 100.0)["ok"]
    assert not inv.check_demand_conservation(1000.0, 900.0, 600.0, 300.0, 120.0)["ok"]
    assert not inv.check_demand_conservation(1000.0, 900.0, NAN, 300.0, 100.0)["ok"]


# --- INV-01 boundary bookkeeping ----------------------------------------------------------------------------------
def test_legacy_pcu_boundary_check_only_tests_finiteness_b50():
    """Documented limitation: it returns ok for ANY finite numbers, so it is not a conservation test."""
    assert inv.check_pcu_boundary(10.0, 5.0, 3.0)["ok"]
    assert inv.check_pcu_boundary(1e9, -7.0, 3.0)["ok"]
    assert not inv.check_pcu_boundary(NAN, 1.0, 1.0)["ok"]


def test_pcu_boundary_balance_detects_nonconservation_and_agrees_with_the_gate():
    good = inv.check_pcu_boundary_balance(100.0, 112.0, 15.0, 3.0)
    assert good["ok"] and good["residual"] == 0
    bad = inv.check_pcu_boundary_balance(100.0, 113.0, 15.0, 3.0)
    assert not bad["ok"] and bad["residual"] == pytest.approx(1.0)
    assert gate.inv01_conservation(100.0, 113.0, 15.0, 3.0)["red"] is True
    assert gate.inv01_conservation(100.0, 112.0, 15.0, 3.0)["red"] is False
    for args in ((NAN, 1, 1, 1), (1, INF, 1, 1), (1, 1, "x", 1), (1, 1, True, 1)):
        assert not inv.check_pcu_boundary_balance(*args)["ok"]


def test_pcu_boundary_balance_tolerance_scales_with_the_total():
    assert inv.check_pcu_boundary_balance(1e6, 1e6 + 5e-4, 0.0, 0.0, tol=1e-9)["ok"]
    assert not inv.check_pcu_boundary_balance(1.0, 1.0 + 5e-4, 0.0, 0.0, tol=1e-9)["ok"]


# --- INV-04/13 ordering ---------------------------------------------------------------------------------------------
def test_event_order_detects_inversions():
    assert inv.check_event_order([(0, 0, 0), (0, 0, 1), (1, 0, 0)])["ok"]
    out = inv.check_event_order([(0, 0, 0), (2, 0, 0), (1, 0, 0)])
    assert not out["ok"] and out["out_of_order"][0][:2] == (1, 2)
    assert inv.check_event_order([])["ok"]


# --- bounds: speeds, densities, CFL, factors (B48, B51, B53) ----------------------------------------------------------
def test_speed_and_density_bounds_with_tolerance():
    assert inv.check_speed_bounds([0.0, 10.0], [10.0, 10.0])["ok"]
    out = inv.check_speed_bounds([11.0, 5.0, -1.0], [10.0, 10.0, 10.0])
    assert not out["ok"] and out["count"] == 2
    assert inv.check_density_bounds([0.0, 100.0], [100.0, 100.0])["ok"]
    assert not inv.check_density_bounds([101.0], [100.0])["ok"]
    assert not inv.check_speed_bounds([1.0], [1.0, 2.0])["ok"]               # length mismatch is a failure, not a pass
    assert not inv.check_density_bounds([1.0, 2.0], [1.0])["ok"]


@pytest.mark.parametrize("value", [NAN, INF, -INF])
def test_speed_and_density_bounds_are_fail_closed_on_nonfinite_b48(value):
    """``s < lo or s > hi`` is False for NaN, so a NaN speed or density used to pass."""
    assert not inv.check_speed_bounds([value], [10.0])["ok"]
    assert not inv.check_speed_bounds([5.0], [value])["ok"]
    assert not inv.check_density_bounds([value], [100.0])["ok"]
    assert not inv.check_density_bounds([5.0], [value])["ok"]


def test_cfl_check_and_nan_in_either_slot_b51():
    assert inv.check_cfl(0.9, 0.5)["ok"] and inv.check_cfl(1.0, 1.0)["ok"]
    assert not inv.check_cfl(0.5, 1.2)["ok"]
    for lam, omega in ((0.5, NAN), (NAN, 0.5), (INF, 0.1)):
        out = inv.check_cfl(lam, omega)
        assert not out["ok"], (lam, omega)                       # max(0.5, nan) == 0.5 used to let (0.5, nan) pass


def test_link_factor_bounds_and_nan_b53():
    good = [{"id": "a", "capacity_factor": 0.4, "speed_factor": 1.0, "congestion_ratio": 0.0}]
    assert inv.check_link_factors(good)["ok"]
    assert not inv.check_link_factors([{"id": "b", "capacity_factor": 1.2}])["ok"]
    assert not inv.check_link_factors([{"id": "b", "speed_factor": -0.1}])["ok"]
    assert not inv.check_link_factors([{"id": "c", "capacity_factor": NAN}])["ok"]
    assert inv.check_link_factors(["not a dict", {"id": "d"}])["ok"]


# --- INV-08 flood volume ---------------------------------------------------------------------------------------------
def _flood(storage=700.0):
    return {"final_storage_volume_m3": storage, "cumulative_runoff_volume_m3": 1000.0, "cumulative_drainage_volume_m3": 200.0,
            "cumulative_pumped_volume_m3": 60.0, "cumulative_boundary_outflow_m3": 40.0}


def test_flood_volume_balance():
    assert inv.check_flood_volume_balance(_flood())["ok"]
    out = inv.check_flood_volume_balance(_flood(710.0))
    assert not out["ok"] and out["residual_m3"] == pytest.approx(10.0)
    assert not inv.check_flood_volume_balance({"final_storage_volume_m3": 1.0})["ok"]
    assert not inv.check_flood_volume_balance(_flood(NAN))["ok"]


# --- run extras --------------------------------------------------------------------------------------------------------
def _run(**over):
    run = {
        "baseline": {
            "series": [{"minute": 0, "vehicles_in_network": 5.0, "origin_queue_pcu": 0.0},
                       {"minute": 1, "vehicles_in_network": 6.0, "origin_queue_pcu": 1.0}],
            "metrics": {"entered_pcu": 100.0, "exited_pcu": 60.0, "remaining_pcu": 40.0, "requested_pcu": 100.0,
                        "average_speed_kmh": 30.0, "total_delay_s": 12.0},
            "links": [{"congestion_ratio": 0.3}, {"congestion_ratio": 1.0}],
        },
        "flood_lite": {"series": [{"minute": 0, "max_depth_m": 0.0, "storage_volume_m3": 1.0, "runoff_volume_m3": 2.0}]},
    }
    for k, v in over.items():
        run[k] = v
    return run


def test_run_extras_pass_on_a_consistent_run():
    out = inv.check_run_extras(_run())
    assert out["ok"], out["checks"]


def test_run_extras_catch_each_failure_mode():
    r = _run()
    r["baseline"]["metrics"]["exited_pcu"] = 70.0
    assert not inv.check_run_extras(r)["checks"]["vehicle_conservation"]["ok"]
    r = _run()
    r["baseline"]["series"][1]["minute"] = -1
    assert not inv.check_run_extras(r)["checks"]["series_time_monotonic"]["ok"]
    r = _run()
    r["baseline"]["links"][0]["congestion_ratio"] = 1.5
    assert not inv.check_run_extras(r)["checks"]["congestion_bounded"]["ok"]
    r = _run()
    r["baseline"]["metrics"]["total_delay_s"] = -3.0
    assert not inv.check_run_extras(r)["checks"]["nonnegative_times"]["ok"]
    r = _run()
    r["baseline"]["metrics"]["entered_pcu"] = 150.0
    r["baseline"]["metrics"]["exited_pcu"] = 110.0
    assert not inv.check_run_extras(r)["checks"]["flow_bounds"]["ok"]
    r = _run()
    r["baseline"]["metrics"]["average_speed_kmh"] = 500.0
    assert not inv.check_run_extras(r)["checks"]["speed_bounded"]["ok"]


def test_run_extras_missing_metrics_fail_closed_and_nan_depths_fail_b52():
    assert not inv.check_run_extras({"baseline": {"series": [], "metrics": {}}})["ok"]
    r = _run()
    r["baseline"]["series"][0]["vehicles_in_network"] = NAN
    assert not inv.check_run_extras(r)["checks"]["traffic_nonnegative"]["ok"]
    r = _run()
    r["flood_lite"]["series"][0]["max_depth_m"] = NAN
    assert not inv.check_run_extras(r)["checks"]["flood_nonnegative"]["ok"]
    assert not math.isnan(0.0)
