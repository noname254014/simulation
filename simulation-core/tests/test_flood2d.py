"""Batch 21: ``flood2d.py`` - legacy diffusion-wave update (pinned) and the budgeted variant (defect B44).

Closed form (C): on the cell-centred Neumann grid the cosine mode cos(pi (j+1/2)/n) is an eigenvector of the
discrete Laplacian with eigenvalue -(2 - 2 cos(pi/n))/dx^2, so explicit Euler multiplies its amplitude by
(1 - D dt mu)^steps exactly.
"""

from __future__ import annotations

import math

import pytest

import flood2d as f

KW = dict(cell_size_m=10.0, diffusion_m2_per_s=2.0, time_step_s=10.0)


def _bump(rows: int = 4, cols: int = 5):
    g = [[0.0] * cols for _ in range(rows)]
    g[1][2] = 1.0
    return g


def _cos_mode(rows: int, cols: int, amp: float = 0.2):
    return [[1.0 + amp * math.cos(math.pi * (j + 0.5) / cols) for j in range(cols)] for _ in range(rows)]


@pytest.mark.parametrize("fn", [f.simulate_diffusion, f.simulate_diffusion_budgeted])
def test_pure_diffusion_conserves_volume(fn) -> None:
    run = fn(_bump(), duration_s=200.0, **KW)
    assert abs(run["volume_change_m3"]) < 1e-12
    assert min(min(r) for r in run["snapshots"][-1]["grid"]) >= 0.0


@pytest.mark.parametrize("fn", [f.simulate_diffusion, f.simulate_diffusion_budgeted])
def test_discrete_cosine_mode_decays_with_the_exact_amplification_factor(fn) -> None:
    rows, cols, steps = 3, 8, 12
    run = fn(_cos_mode(rows, cols), duration_s=steps * 10.0, **KW)
    mu = (2.0 - 2.0 * math.cos(math.pi / cols)) / 100.0
    factor = (1.0 - 2.0 * 10.0 * mu) ** steps
    final = run["snapshots"][-1]["grid"]
    for row in final:
        for j, value in enumerate(row):
            assert value == pytest.approx(1.0 + 0.2 * factor * math.cos(math.pi * (j + 0.5) / cols), abs=1e-12)


@pytest.mark.parametrize("fn", [f.simulate_diffusion, f.simulate_diffusion_budgeted])
def test_stability_limit_is_enforced(fn) -> None:
    ok = fn(_bump(), cell_size_m=10.0, diffusion_m2_per_s=2.0, time_step_s=12.5, duration_s=25.0)
    assert ok["steps"] == 2
    with pytest.raises(ValueError):
        fn(_bump(), cell_size_m=10.0, diffusion_m2_per_s=2.0, time_step_s=12.6, duration_s=25.0)


@pytest.mark.parametrize("fn", [f.simulate_diffusion, f.simulate_diffusion_budgeted])
@pytest.mark.parametrize(
    "kwargs",
    [
        {"initial_depth_m": []},
        {"initial_depth_m": [[1.0, 2.0], [1.0]]},
        {"cell_size_m": 0.0},
        {"diffusion_m2_per_s": -1.0},
        {"time_step_s": 0.0},
        {"duration_s": -1.0},
        {"infiltration_m_per_s": -1e-6},
        {"drainage_m_per_s": -1e-6},
        {"record_every": 0},
    ],
)
def test_invalid_input_is_rejected(fn, kwargs) -> None:
    args = dict(initial_depth_m=_bump(), duration_s=20.0, **KW)
    args.update(kwargs)
    with pytest.raises(ValueError):
        fn(**args)


def test_legacy_clamp_leaves_rain_on_dry_cell_ponded_b44() -> None:
    # Infiltration capacity (1e-2 m/s) exceeds rain (1e-3 m/s); a physical cell stays dry.
    args = dict(cell_size_m=10.0, diffusion_m2_per_s=0.0, time_step_s=1.0, duration_s=4.0,
                rainfall_m_per_s=1e-3, infiltration_m_per_s=1e-2)
    legacy = f.simulate_diffusion([[0.0]], **args)
    depths = [s["grid"][0][0] for s in legacy["snapshots"]]
    assert depths == [0.0, 1e-3, 0.0, 1e-3, 0.0]  # B44: ponds on every other step, loss hidden by the clamp
    budgeted = f.simulate_diffusion_budgeted([[0.0]], **args)
    assert [s["grid"][0][0] for s in budgeted["snapshots"]] == [0.0] * 5
    assert budgeted["budget"]["rain_m3"] == pytest.approx(4 * 1e-3 * 100.0)
    assert budgeted["budget"]["infiltration_m3"] == pytest.approx(budgeted["budget"]["rain_m3"])
    assert budgeted["budget"]["unmet_loss_m3"] > 0.0


def test_budget_closes_with_rain_infiltration_and_drainage() -> None:
    run = f.simulate_diffusion_budgeted(
        _bump(), duration_s=95.0, rainfall_m_per_s=1e-4, infiltration_m_per_s=5e-5, drainage_m_per_s=3e-3, **KW)
    b = run["budget"]
    assert run["steps"] == 10 and run["actual_end_s"] == pytest.approx(95.0)  # last step shortened to 5 s
    assert b["rain_m3"] == pytest.approx(1e-4 * 95.0 * 20 * 100.0)
    assert b["infiltration_m3"] == pytest.approx(5e-5 * 95.0 * 20 * 100.0)
    assert b["drainage_m3"] > 0.0
    assert abs(b["closure_error_m3"]) < 1e-9
    assert run["final_volume_m3"] - run["initial_volume_m3"] == pytest.approx(b["rain_m3"] - b["infiltration_m3"] - b["drainage_m3"], abs=1e-9)
    assert b["repaired_m3"] == 0.0
    assert all(v >= 0.0 for s in run["snapshots"] for r in s["grid"] for v in r)


def test_budgeted_matches_legacy_when_nothing_clips() -> None:
    wet = [[0.5 + 0.1 * ((i + j) % 3) for j in range(5)] for i in range(4)]
    args = dict(cell_size_m=10.0, diffusion_m2_per_s=2.0, time_step_s=10.0, duration_s=100.0,
                rainfall_m_per_s=1e-4, infiltration_m_per_s=1e-5, drainage_m_per_s=1e-4)
    a = f.simulate_diffusion(wet, **args)["snapshots"][-1]["grid"]
    b = f.simulate_diffusion_budgeted(wet, **args)["snapshots"][-1]["grid"]
    for ra, rb in zip(a, b):
        assert ra == pytest.approx(rb, abs=1e-12)


def test_rainfall_forms_and_validation() -> None:
    g = _bump()
    uniform = f.simulate_diffusion_budgeted(g, duration_s=30.0, rainfall_m_per_s=1e-4, **KW)
    static_grid = f.simulate_diffusion_budgeted(g, duration_s=30.0, rainfall_m_per_s=[[1e-4] * 5 for _ in range(4)], **KW)
    per_step = f.simulate_diffusion_budgeted(g, duration_s=30.0, rainfall_m_per_s=[[[1e-4] * 5 for _ in range(4)]] * 2, **KW)
    assert uniform["final_volume_m3"] == pytest.approx(static_grid["final_volume_m3"], rel=1e-12)
    assert uniform["final_volume_m3"] == pytest.approx(per_step["final_volume_m3"], rel=1e-12)  # last grid repeats
    for bad in (-1e-4, float("nan"), True, [[1e-4] * 4 for _ in range(4)], [[-1e-4] * 5 for _ in range(4)], []):
        with pytest.raises(ValueError):
            f.simulate_diffusion_budgeted(g, duration_s=30.0, rainfall_m_per_s=bad, **KW)


def test_budgeted_rejects_negative_or_non_finite_initial_depth() -> None:
    for bad in (-0.1, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            f.simulate_diffusion_budgeted([[bad, 0.0], [0.0, 0.0]], duration_s=10.0, **KW)


def test_unmet_loss_is_reported_when_drainage_demand_exceeds_supply() -> None:
    run = f.simulate_diffusion_budgeted([[0.001]], cell_size_m=10.0, diffusion_m2_per_s=0.0, time_step_s=1.0,
                                        duration_s=3.0, drainage_m_per_s=5.0)
    assert run["snapshots"][-1]["grid"][0][0] == 0.0
    assert run["budget"]["drainage_m3"] == pytest.approx(0.001 * 100.0)
    assert run["budget"]["unmet_loss_m3"] > 0.0
    assert abs(run["budget"]["closure_error_m3"]) < 1e-12


def test_steady_state_excess_check() -> None:
    out = f.steady_state_excess_check([[0.0, 0.5], [1.0, 0.0]])
    assert out["cells"] == 4 and out["total_depth_m"] == 1.5 and out["max_depth_m"] == 1.0 and out["wet_fraction"] == 0.5
    for bad in ([], [[-0.1]], [[float("nan")]]):
        with pytest.raises(ValueError):
            f.steady_state_excess_check(bad)
