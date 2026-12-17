"""Verification of ``swe2d.py`` (MATH_AND_PHYSICS §9.3, §16.3; DOC-02 §7.5).

Analytical references: lake-at-rest, Ritter (dry bed) and Stoker (wet bed) dam breaks.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy.optimize import brentq

import swe2d

G = swe2d.G


# ---------------------------------------------------------------- helpers
def _bump_bed(ny: int, nx: int) -> np.ndarray:
    x = np.linspace(0.0, 1.0, nx)
    y = np.linspace(0.0, 1.0, ny)
    xx, yy = np.meshgrid(x, y)
    return 1.0 * np.exp(-(((xx - 0.5) ** 2 + (yy - 0.5) ** 2) / 0.02)) + 0.2 * xx


def _channel(nx: int, hl: float, hr: float, ny: int = 4) -> tuple[np.ndarray, np.ndarray]:
    z = np.zeros((ny, nx))
    h0 = np.where(np.arange(nx) < nx // 2, hl, hr)[None, :] * np.ones((ny, 1))
    return z, h0


# ---------------------------------------------------------------- well-balancing
@pytest.mark.parametrize("ny,nx", [(24, 32), (32, 24), (9, 40)])  # non-square: catches axis swaps
def test_lake_at_rest_over_partly_dry_bump_is_preserved(ny: int, nx: int) -> None:
    z = _bump_bed(ny, nx)
    eta = 0.6
    h0 = np.maximum(0.0, eta - z)
    assert (h0 == 0.0).any() and (h0 > 0.0).any()  # genuinely partly dry
    res = swe2d.simulate(z, 10.0, 10.0, 200.0, h0=h0, manning_n=0.03, bc=("wall",) * 4)
    assert np.abs(res["qx"]).max() < 1e-12
    assert np.abs(res["qy"]).max() < 1e-12
    assert np.abs(res["h"] - h0).max() < 1e-12
    assert res["mass_balance_rel_error"] < 1e-12


# ---------------------------------------------------------------- analytical dam breaks
def test_ritter_dry_bed_dam_break_matches_analytical_profile() -> None:
    nx, dx, hl, t_end = 400, 1.0, 2.0, 8.0
    z, h0 = _channel(nx, hl, 0.0)
    res = swe2d.simulate(z, dx, dx, t_end, h0=h0, manning_n=0.0, bc=("wall",) * 4, cfl=0.45)
    x = (np.arange(nx) + 0.5) * dx - (nx // 2) * dx
    c0 = math.sqrt(G * hl)
    ritter = np.where(x < -c0 * t_end, hl, np.where(x > 2.0 * c0 * t_end, 0.0, (2.0 * c0 - x / t_end) ** 2 / (9.0 * G)))
    numeric = res["h"][1]
    l1 = float(np.abs(numeric - ritter).sum() * dx / (hl * nx * dx))
    assert l1 < 0.01  # first-order scheme: <1 % normalised L1 error
    assert res["mass_balance_rel_error"] < 1e-12
    assert numeric.min() >= 0.0


def test_stoker_wet_bed_dam_break_plateau_depth() -> None:
    hl, hr, t_end, nx, dx = 2.0, 0.5, 8.0, 400, 1.0
    cl, cr = math.sqrt(G * hl), math.sqrt(G * hr)

    def residual(cm: float) -> float:  # Stoker (1957) intermediate-state equation
        return -8.0 * G * hr * cm**2 * (cl - cm) ** 2 + (cm**2 - G * hr) ** 2 * (cm**2 + G * hr)

    cm = brentq(residual, cr, cl)
    hm = cm**2 / G
    z, h0 = _channel(nx, hl, hr)
    res = swe2d.simulate(z, dx, dx, t_end, h0=h0, manning_n=0.0, bc=("wall",) * 4)
    mid = res["h"][1, nx // 2 : nx // 2 + 20]  # plateau between rarefaction tail and shock
    assert abs(float(mid.mean()) - hm) / hm < 0.03
    assert res["mass_balance_rel_error"] < 1e-12


# ---------------------------------------------------------------- symmetry / axis order
def test_transposed_problem_gives_transposed_solution() -> None:
    ny, nx = 12, 20
    rng = np.random.default_rng(7)
    z = rng.random((ny, nx)) * 0.3
    h0 = np.maximum(0.0, 0.5 - z)
    a = swe2d.simulate(z, 10.0, 25.0, 30.0, h0=h0, manning_n=0.03, bc=("wall",) * 4)
    b = swe2d.simulate(z.T.copy(), 25.0, 10.0, 30.0, h0=h0.T.copy(), manning_n=0.03, bc=("wall",) * 4)
    assert np.abs(a["h"] - b["h"].T).max() < 1e-10
    assert np.abs(a["qx"] - b["qy"].T).max() < 1e-10


# ---------------------------------------------------------------- volume ledger
def test_ledger_closes_with_rain_infiltration_inflow_and_open_boundary() -> None:
    z = np.fromfunction(lambda j, i: 0.02 * (30 - i), (16, 30))  # drains towards the east (open) side
    res = swe2d.simulate(
        z, 5.0, 8.0, 600.0, rain_mm_h=80.0, infiltration_mm_h=10.0, manning_n=0.03,
        bc=("wall", "open", "wall", "wall"), inflows=[(8, 3, 0.4)],
    )
    led = res["ledger"]
    assert led["rain_m3"] > 0 and led["inflow_m3"] > 0 and led["infiltration_m3"] > 0
    assert led["boundary_outflow_m3"] > 0
    assert res["mass_balance_rel_error"] < 1e-12


def test_rain_series_is_cut_at_minute_boundaries() -> None:
    z = np.zeros((8, 8))
    series = [0.0, 120.0, 0.0]  # mm/h per minute
    res = swe2d.simulate(z, 10.0, 10.0, 180.0, rain_series_mm_h=series, rain_dt_s=60.0, manning_n=0.03, bc=("wall",) * 4)
    expected = 120.0 / 3.6e6 * 60.0 * 64 * 100.0  # one wet minute over the whole grid
    assert res["ledger"]["rain_m3"] == pytest.approx(expected, rel=1e-9)
    assert res["mass_balance_rel_error"] < 1e-12


def test_round_off_clip_adds_to_ledger_with_the_right_sign() -> None:
    h = np.array([[0.5, -1e-13], [0.0, 0.2]])
    clipped, created = swe2d.clip_round_off_negatives(h, area=100.0)
    assert clipped.min() == 0.0
    assert created == pytest.approx(1e-11)  # volume the clip *creates* (>= 0)
    # ledger identity: V_after = V_before + created
    assert clipped.sum() * 100.0 == pytest.approx(h.sum() * 100.0 + created)


def test_depth_is_never_negative_during_a_violent_wet_dry_collapse() -> None:
    z, h0 = _channel(120, 5.0, 0.0)
    res = swe2d.simulate(z, 1.0, 1.0, 6.0, h0=h0, manning_n=0.02, bc=("wall", "open", "wall", "wall"),
                         frame_times=[0.0, 2.0, 4.0, 6.0])
    for fr in res["frames"]:
        assert fr["h"].min() >= 0.0
        assert np.isfinite(fr["qx"]).all()
    assert res["max_courant"] <= 0.45 + 1e-9


def test_open_boundary_never_imports_water() -> None:
    z = np.zeros((6, 6))
    res = swe2d.simulate(z, 10.0, 10.0, 60.0, h0=np.zeros((6, 6)), bc=("open",) * 4)
    assert res["volume_final_m3"] == 0.0


# ---------------------------------------------------------------- input validation
@pytest.mark.parametrize(
    "kwargs",
    [
        {"dx": 0.0},
        {"t_end": -1.0},
        {"cfl": 0.9},
        {"bc": ("wall", "wall", "wall")},
        {"bc": ("wall", "wall", "wall", "periodic")},
        {"h0": -np.ones((5, 5))},
        {"inflows": [(9, 9, 1.0)]},
        {"rain_series_mm_h": [1.0, -1.0]},
    ],
)
def test_invalid_input_is_rejected(kwargs: dict) -> None:
    base = {"z": np.zeros((5, 5)), "dx": 10.0, "dy": 10.0, "t_end": 10.0}
    base.update(kwargs)
    with pytest.raises(swe2d.SWE2DError):
        swe2d.simulate(base.pop("z"), base.pop("dx"), base.pop("dy"), base.pop("t_end"), **base)


# ---------------------------------------------------------------- viewer payload contract (§16)
def test_flood_scene_payload_contract_and_determinism() -> None:
    kw = dict(nx=24, ny=16, cell_m=40.0, t_end_s=300.0, n_frames=5, breach_at_s=100.0)
    a = swe2d.run_flood_scene(**kw)
    b = swe2d.run_flood_scene(**kw)
    assert a == b  # deterministic
    g = a["grid"]
    assert (g["nx"], g["ny"], g["dx_m"], g["dy_m"], g["cell_order"]) == (24, 16, 40.0, 40.0, "row-major-yx")
    assert len(a["bed_elevation_m"]) == len(a["final_depths_m"]) == 24 * 16
    times = [s["t_s"] for s in a["snapshots"]]
    assert times == sorted(times) and times[0] == 0.0 and times[-1] == pytest.approx(300.0)
    for s in a["snapshots"]:
        assert len(s["depths_m"]) == len(s["velocity_x_mps"]) == len(s["velocity_y_mps"]) == 24 * 16
        assert min(s["depths_m"]) >= 0.0 and all(math.isfinite(v) for v in s["depths_m"])
    assert all(a["invariants"].values())
    assert a["validity"]["status"] == "synthetic_unverified"


def test_flood_scene_custom_dem_keeps_row_major_order_on_non_square_grid() -> None:
    nx, ny = 14, 8  # API minimum is 8 cells per axis
    bed = [0.5 * j for j in range(ny) for _ in range(nx)]  # rises with the row index j only
    j0 = 5
    depth = [0.4 if (j == j0 and i == 2) else 0.0 for j in range(ny) for i in range(nx)]
    out = swe2d.run_flood_scene(nx=nx, ny=ny, cell_m=20.0, t_end_s=90.0, n_frames=2,
                                bed_elevation_m=bed, initial_depth_m=depth)
    assert out["scene"] == "custom_dem"
    z = np.array(out["bed_elevation_m"]).reshape(ny, nx)
    assert np.allclose(z[:, 0], [0.5 * j for j in range(ny)])  # k = j*nx + i
    final = np.array(out["final_depths_m"]).reshape(ny, nx)
    assert final[:j0].sum() > 0.0  # water ran downhill (towards row 0) ...
    assert final[j0 + 1 :].sum() == pytest.approx(0.0, abs=1e-9)  # ... and never above its initial surface
    assert out["mass_balance_rel_error"] < 1e-12
    with pytest.raises(swe2d.SWE2DError):
        swe2d.run_flood_scene(nx=nx, ny=ny, bed_elevation_m=bed[:-1])
