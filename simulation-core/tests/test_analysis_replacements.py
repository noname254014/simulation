"""``/analysis`` must use the audited functions: each test is a case the earlier ones got wrong (B39-B56)."""

from __future__ import annotations

import math

import analysis

SCENARIO = {"seed": 3, "duration_minutes": 60, "demand_pcu_per_hour": 2200, "rainfall_intensity_mm_per_hour": 60}


def _run(module: str, params: dict | None = None, scenario: dict | None = None) -> dict:
    out = analysis.run_analysis(
        {"scenario": scenario or SCENARIO, "modules": [module], "params": {module: params or {}}}
    )
    assert out["module_errors"] == {}, out["module_errors"]
    assert out["analysis_version"] == 2
    return out["analyses"][module]


def test_flood2d_dry_cells_cannot_pond_when_losses_exceed_rain() -> None:
    out = _run("flood2d", {"infiltration_m_per_s": 1e-2})
    assert out["max_depth_m"] == 0.0 and out["flooded_cells_gt_1cm_final"] == 0
    budget = out["budget"]
    assert abs(budget["closure_error_m3"]) < 1e-9 and budget["repaired_m3"] == 0.0
    assert math.isclose(budget["infiltration_m3"], budget["rain_m3"], rel_tol=1e-9)


def test_shallowwater2d_keeps_still_water_still() -> None:
    out = _run("shallowwater2d", {"h_left": 1.0, "h_right": 1.0, "t_end": 5.0, "nx": 10, "ny": 10})
    assert max(abs(depth - 1.0) for depth in out["final_depths_m"]) < 1e-9


def test_monte_carlo_interval_uses_student_t() -> None:
    out = _run("monte_carlo", {"n_runs": 4})["delay_pcu_hours"]
    assert math.isclose(out["t"], 3.182446, rel_tol=1e-4)  # t(0.975, 3), not 1.96
    assert math.isclose(out["half_width"], out["t"] * out["std"] / 2.0, rel_tol=1e-9, abs_tol=1e-12)


def test_monte_carlo_never_reports_an_interval_from_one_run() -> None:
    assert _run("monte_carlo", {"n_runs": 1})["n_runs"] == 2


def test_multirate_conserves_vehicles() -> None:
    out = _run("multirate", {"demand_per_step": 2.0, "queue0": 20.0})
    assert out["mass_error"] < 1e-9
    last = out["final"]
    assert math.isclose(last["queue"] + last["cell0"] + last["cell1"] + last["exited"], out["total0"], rel_tol=1e-9)


def test_si_does_not_call_a_product_identifiable() -> None:
    out = _run("si", {"mode": "lie", "outputs": ["x1"], "states": ["x1"], "rhs": ["-a*b*x1"], "params": ["a", "b"]})
    assert out["parameter_identifiable"] == {"a": False, "b": False}
