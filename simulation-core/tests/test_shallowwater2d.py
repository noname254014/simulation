"""Batch 21: legacy ``shallowwater2d.simulate_dam_break_2d`` (pinned, defect B43) vs the corrected
``simulate_dam_break_2d_closed`` (DOC-02 section 7.5: flat-bed dam-break benchmark, row-major k=j*nx+i)."""

from __future__ import annotations

import math

import pytest

import shallowwater as sw
import shallowwater2d as s2


def _lake(fn, **kw):
    return fn(h_left=1.0, h_right=1.0, sample_every=10**9, **kw)


# --- legacy function: behaviour pinned, defect documented -----------------------------------------

def test_legacy_conserves_volume_but_fails_lake_at_rest_b43() -> None:
    run = _lake(s2.simulate_dam_break_2d, nx=10, ny=10, dx=10.0, dy=10.0, t_end=5.0)
    assert run["mass_error_rel"] < 1e-14
    # B43: the closed walls carry no pressure flux, so a still lake of 1 m piles up at the walls.
    assert run["max_depth_final"] > 1.2
    assert min(run["final_depths_m"]) < 0.9


def test_legacy_result_shape_is_stable() -> None:
    run = s2.simulate_dam_break_2d(nx=8, ny=6, dx=10.0, dy=10.0, t_end=3.0, sample_every=1)
    assert run["grid"]["cell_order"] == "row-major-yx"
    assert len(run["final_depths_m"]) == 8 * 6
    assert run["snapshots"][0]["step"] == 0 and run["snapshots"][-1]["t_s"] == pytest.approx(3.0)
    assert run["boundary_condition"] == "closed_no_flux"


# --- corrected variant -----------------------------------------------------------------------------

@pytest.mark.parametrize(
    "kw",
    [
        {"nx": 10, "ny": 10, "dx": 10.0, "dy": 10.0},
        {"nx": 12, "ny": 7, "dx": 5.0, "dy": 5.0},
        {"nx": 8, "ny": 9, "dx": 10.0, "dy": 25.0},
    ],
    ids=["square", "non-square", "anisotropic"],
)
def test_closed_variant_keeps_lake_at_rest(kw) -> None:
    run = _lake(s2.simulate_dam_break_2d_closed, t_end=20.0, **kw)
    assert max(abs(v - 1.0) for v in run["final_depths_m"]) < 1e-12
    assert max(abs(v) for v in run["final_hu_m2_s"]) < 1e-12
    assert max(abs(v) for v in run["final_hv_m2_s"]) < 1e-12


def test_closed_variant_conserves_volume_and_reports_no_repairs() -> None:
    run = s2.simulate_dam_break_2d_closed(sample_every=1)
    assert run["mass_error_rel"] < 1e-14
    assert run["positivity"]["repaired_cells"] == 0 and run["positivity"]["repaired_volume_m3"] == 0.0
    assert run["positivity"]["min_depth_seen_m"] >= 0.3 - 1e-12
    assert run["time"]["actual_end_s"] == pytest.approx(10.0)
    assert run["time"]["max_cfl_observed"] <= 0.4 + 1e-12
    volumes = [s["total_volume_m3"] for s in run["snapshots"]]
    assert max(volumes) - min(volumes) < 1e-9 * volumes[0]


def test_y_uniform_dam_break_equals_the_1d_solver_row_by_row() -> None:
    nx, ny, dx = 40, 4, 10.0
    two = s2.simulate_dam_break_2d_closed(nx=nx, ny=ny, dx=dx, dy=dx, h_left=2.0, h_right=0.5, t_end=20.0, cfl=0.4, sample_every=10**9)
    one = sw.simulate_dam_break(length_m=nx * dx, nx=nx, h_left=2.0, h_right=0.5, t_end=20.0, cfl=0.4, sample_every=10**9)
    assert two["n_steps"] == one["time"]["steps"]
    for j in range(ny):
        row = two["final_depths_m"][j * nx:(j + 1) * nx]
        assert max(abs(a - b) for a, b in zip(row, one["final_depths_m"])) < 1e-7
    assert max(abs(v) for v in two["final_hv_m2_s"]) < 1e-12
    mom = two["final_hu_m2_s"][:nx]
    assert max(abs(a - b) for a, b in zip(mom, one["final_discharge_m2_s"])) < 1e-7


def test_row_major_index_and_mirror_symmetry_in_y() -> None:
    nx, ny = 14, 9
    run = s2.simulate_dam_break_2d_closed(nx=nx, ny=ny, dx=10.0, dy=10.0, t_end=8.0, sample_every=10**9)
    d = run["final_depths_m"]
    assert len(d) == nx * ny
    for j in range(ny):
        for i in range(nx):
            assert d[j * nx + i] == pytest.approx(d[(ny - 1 - j) * nx + i], abs=1e-9)
            assert d[j * nx + i] == pytest.approx(d[i], abs=1e-9)  # no y dependence either


def test_extreme_depth_ratio_stays_positive_without_clipping() -> None:
    run = s2.simulate_dam_break_2d_closed(nx=16, ny=4, dx=10.0, dy=10.0, h_left=2.0, h_right=1e-3, t_end=10.0, cfl=0.5, sample_every=10**9)
    assert min(run["final_depths_m"]) >= 0.0
    assert run["positivity"]["min_depth_seen_m"] >= 0.0
    assert run["mass_error_rel"] < 1e-13


def test_negative_depth_raises_instead_of_being_repaired(monkeypatch) -> None:
    real = s2._sweep_closed

    def poisoned(h, m, t, *args):
        real(h, m, t, *args)
        h[0] = -1e-12

    monkeypatch.setattr(s2, "_sweep_closed", poisoned)
    with pytest.raises(RuntimeError):
        s2.simulate_dam_break_2d_closed(nx=6, ny=6, t_end=1.0)


def test_closed_variant_is_deterministic() -> None:
    a = s2.simulate_dam_break_2d_closed(nx=9, ny=7, dx=10.0, dy=10.0, t_end=6.0)
    b = s2.simulate_dam_break_2d_closed(nx=9, ny=7, dx=10.0, dy=10.0, t_end=6.0)
    assert a == b


@pytest.mark.parametrize(
    "kwargs",
    [
        {"nx": 3},
        {"ny": 3},
        {"nx": True},
        {"nx": 10.5},
        {"dx": 0.0},
        {"dy": float("nan")},
        {"h_left": 0.0},
        {"h_right": float("inf")},
        {"split_x": 0.0},
        {"split_x": 1.0},
        {"cfl": 0.6},
        {"cfl": 0.0},
        {"t_end": -1.0},
        {"sample_every": 0},
    ],
)
@pytest.mark.parametrize("fn", [s2.simulate_dam_break_2d, s2.simulate_dam_break_2d_closed])
def test_both_variants_reject_invalid_input(fn, kwargs) -> None:
    with pytest.raises(ValueError):
        fn(**kwargs)


def test_wave_ordering_left_to_right_for_the_dam_break() -> None:
    run = s2.simulate_dam_break_2d_closed(nx=40, ny=4, dx=10.0, dy=10.0, h_left=2.0, h_right=0.5, t_end=10.0, sample_every=10**9)
    row = run["final_depths_m"][:40]
    # monotone non-increasing from the deep side to the shallow side (no spurious oscillation)
    assert all(a >= b - 1e-9 for a, b in zip(row, row[1:]))
    assert math.isclose(sum(row), sum(([2.0] * 20 + [0.5] * 20)), rel_tol=1e-8)  # outputs are rounded to 8 decimals
