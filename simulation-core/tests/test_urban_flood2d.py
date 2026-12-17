"""Verification of ``urban_flood2d.py`` (DOC-02 §7.5-§7.6; MATH_AND_PHYSICS §7.1, §9.3).

Regression tests for three defects fixed on 2026-12-06:
  * local-inertial y-faces read the x-face discharge array (IndexError for nx < ny, axis asymmetry);
  * diffusive-wave flux was ``h^(5/3)/n * sqrt(S_min)`` below the slope floor, so a lake at rest
    chattered instead of settling;
  * cell velocity / Froude used ``q / depth_of_cell`` instead of the face velocity ``q / h_flow``.
"""

from __future__ import annotations

import math
import random

import pytest

import urban_flood2d as uf

METHODS = ("local_inertial", "diffusive_wave")


def _eta_spread(bed: list[float], depths: list[float], min_depth: float = 0.05) -> float:
    eta = [b + d for b, d in zip(bed, depths) if d > min_depth]
    return max(eta) - min(eta)


# ---------------------------------------------------------------- axis order / symmetry
@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("nx,ny", [(10, 4), (4, 10), (7, 7), (3, 12)])
def test_non_square_grids_run_and_conserve_volume(method: str, nx: int, ny: int) -> None:
    bed = [0.05 * j + 0.02 * i for j in range(ny) for i in range(nx)]
    h0 = [0.5 if (i < 2 and j < 2) else 0.0 for j in range(ny) for i in range(nx)]
    res = uf.simulate_urban_flood_2d(nx=nx, ny=ny, dx_m=20.0, dy_m=30.0, bed_elevation_m=bed,
                                     initial_depth_m=h0, t_end_s=200.0, method=method)
    assert res["grid"]["nx"] == nx and res["grid"]["ny"] == ny
    assert len(res["final_depths_m"]) == nx * ny
    assert res["mass_balance_error_rel"] < 1e-12
    assert min(res["final_depths_m"]) >= 0.0


@pytest.mark.parametrize("method", METHODS)
def test_transposed_problem_gives_transposed_solution(method: str) -> None:
    n = 8

    def pond(i: int, j: int) -> float:
        return 0.6 if (i in (2, 3) and j in (2, 3, 4)) else 0.0

    h0 = [pond(i, j) for j in range(n) for i in range(n)]
    h0_t = [pond(j, i) for j in range(n) for i in range(n)]
    bed_a = [0.01 * i for j in range(n) for i in range(n)]
    bed_b = [0.01 * j for j in range(n) for i in range(n)]
    a = uf.simulate_urban_flood_2d(nx=n, ny=n, dx_m=10.0, dy_m=10.0, bed_elevation_m=bed_a,
                                   initial_depth_m=h0, t_end_s=90.0, method=method)
    b = uf.simulate_urban_flood_2d(nx=n, ny=n, dx_m=10.0, dy_m=10.0, bed_elevation_m=bed_b,
                                   initial_depth_m=h0_t, t_end_s=90.0, method=method)
    worst = max(abs(a["final_depths_m"][j * n + i] - b["final_depths_m"][i * n + j])
                for j in range(n) for i in range(n))
    assert worst < 1e-9


# ---------------------------------------------------------------- lake at rest
@pytest.mark.parametrize("method", METHODS)
def test_lake_at_rest_on_varying_bed_has_no_flow(method: str) -> None:
    nx, ny = 12, 10
    bed = [0.3 * math.sin(0.5 * i) + 0.2 * math.cos(0.4 * j) for j in range(ny) for i in range(nx)]
    h0 = [max(0.0, 1.0 - b) for b in bed]
    res = uf.simulate_urban_flood_2d(nx=nx, ny=ny, dx_m=20.0, dy_m=20.0, bed_elevation_m=bed,
                                     initial_depth_m=h0, t_end_s=120.0, method=method)
    assert max(abs(v) for v in res["velocity_mps"]) < 1e-6
    assert max(abs(a - b) for a, b in zip(res["final_depths_m"], h0)) < 1e-6


def test_diffusive_wave_lake_relaxes_instead_of_chattering() -> None:
    """Regression: a 1e-6 m perturbation used to grow ~400x to the S_min noise floor."""
    rng = random.Random(1)
    nx, ny = 12, 10
    bed = [0.3 * math.sin(0.5 * i) + 0.2 * math.cos(0.4 * j) for j in range(ny) for i in range(nx)]
    h0 = [max(0.0, 1.0 - b) + (rng.uniform(-1e-6, 1e-6) if 1.0 - b > 0.05 else 0.0) for b in bed]
    h0 = [max(0.0, v) for v in h0]
    res = uf.simulate_urban_flood_2d(nx=nx, ny=ny, dx_m=20.0, dy_m=20.0, bed_elevation_m=bed,
                                     initial_depth_m=h0, t_end_s=120.0, method="diffusive_wave", sample_every_steps=1)
    spreads = [_eta_spread(bed, sn["depths_m"]) for sn in res["snapshots"]]
    assert spreads[0] > 1e-6
    assert spreads[-1] < 0.05 * spreads[0]


def test_diffusive_flux_is_linear_below_the_slope_floor() -> None:
    """q = D * d(eta)/dx with D = h^(5/3)/(n sqrt(S)) and S = max(|grad|, S_min) (DOC-02 §7.5)."""
    nx, ny, dx, n_man, s_min = 2, 2, 10.0, 0.03, 1e-4
    bed = [0.0] * 4
    h_wet = 0.5
    for delta in (1e-7, 1e-6, 5e-6):  # |grad| = delta/dx << S_min
        depth = [h_wet + delta, h_wet, h_wet + delta, h_wet]
        qx, _, dmax = uf._face_flow_diffusive(depth, bed, nx, ny, dx, dx, [n_man] * 4, 1e-3, s_min)
        d_expected = (h_wet + delta) ** (5 / 3) / (n_man * math.sqrt(s_min))
        assert qx[0] == pytest.approx(d_expected * delta / dx, rel=1e-6)
        assert dmax == pytest.approx(d_expected, rel=1e-6)
    # above the floor it reduces to h^(5/3)/n * sqrt(|grad|)
    depth = [h_wet + 0.5, h_wet, h_wet + 0.5, h_wet]
    qx, _, _ = uf._face_flow_diffusive(depth, bed, nx, ny, dx, dx, [n_man] * 4, 1e-3, s_min)
    h_flow = h_wet + 0.5
    assert qx[0] == pytest.approx(h_flow ** (5 / 3) / n_man * math.sqrt(0.5 / dx), rel=1e-9)


# ---------------------------------------------------------------- volume ledger and sinks
@pytest.mark.parametrize("method", METHODS)
def test_volume_ledger_with_rain_series_pump_pipe_and_post_infiltration(method: str) -> None:
    nx, ny = 14, 9
    bed = [2.0 - 0.01 * i - 0.02 * j + (0.4 if (i == 7 and 2 <= j <= 6) else 0.0) for j in range(ny) for i in range(nx)]
    series = [0.0] * 2 + [450.0] * 5 + [200.0] * 5 + [0.0] * 2
    res = uf.simulate_urban_flood_2d(
        nx=nx, ny=ny, dx_m=25.0, dy_m=40.0, bed_elevation_m=bed, rainfall_time_series_mm_per_hour=series,
        t_end_s=len(series) * 60.0, method=method, curve_number=98.0, post_rain_infiltration_mm_per_hour=5.0,
        pump_stations=[{"id": "p1", "cell_index": 0, "max_flow_m3_s": 0.3, "h_on_m": 0.15, "h_off_m": 0.05,
                        "head_m": 4.0, "efficiency": 0.6}],
        drainage_pipes=[{"cell_index": nx * ny - 1, "diameter_m": 0.6, "manning_n": 0.013, "slope": 0.004}],
    )
    expected = (res["initial_volume_m3"] + res["cumulative_runoff_m3"] - res["cumulative_infiltration_m3"]
                - res["cumulative_drainage_m3"] - res["cumulative_pumped_m3"])
    assert res["final_volume_m3"] == pytest.approx(expected, abs=1e-8)
    assert res["cumulative_runoff_m3"] > 0 and res["cumulative_drainage_m3"] > 0
    assert min(res["final_depths_m"]) >= 0.0
    assert res["time"]["actual_end_s"] == pytest.approx(len(series) * 60.0)
    assert res["time"]["max_cfl_observed"] <= res["time"]["cfl"] + 1e-9
    snap_t = [s["t_s"] for s in res["snapshots"]]
    assert snap_t == sorted(snap_t)


def test_runoff_is_scs_cn_excess_not_raw_rain() -> None:
    from hydrology import scs_cn_runoff_mm

    nx = ny = 4
    area = 20.0 * 20.0
    res = uf.simulate_urban_flood_2d(nx=nx, ny=ny, dx_m=20.0, dy_m=20.0, rainfall_mm_per_hour=60.0, curve_number=85.0,
                                     t_end_s=1800.0, method="diffusive_wave")
    runoff_mm = scs_cn_runoff_mm(30.0, 85.0)  # 60 mm/h for 0.5 h -> 30 mm cumulative
    assert res["cumulative_runoff_m3"] == pytest.approx(nx * ny * area * runoff_mm / 1000.0, rel=1e-9)
    assert res["cumulative_infiltration_m3"] == 0.0  # post-rain infiltration defaults to 0: no double count


def test_rain_series_survives_minute_boundary_round_off() -> None:
    """Dt values from the adaptive CFL leave elapsed ~ 1e-14 s from a minute mark; must not abort."""
    rng = random.Random(0)
    for trial in range(25):
        n = 10
        bed = [rng.random() * 0.5 for _ in range(n * n)]
        series = [rng.choice([0.0, 30.0, 90.0, 150.0]) for _ in range(5)]
        res = uf.simulate_urban_flood_2d(
            nx=n, ny=n, dx_m=7.3 + 0.1 * trial, dy_m=9.1, bed_elevation_m=bed, rainfall_time_series_mm_per_hour=series,
            t_end_s=300.0, method=METHODS[trial % 2])
        assert res["time"]["actual_end_s"] == pytest.approx(300.0)
        assert res["mass_balance_error_rel"] < 1e-9


# ---------------------------------------------------------------- velocity definition (DAT-HYD-06)
def test_face_velocity_is_discharge_over_flow_depth() -> None:
    hx, hy = uf._face_depths([0.5, 0.0, 0.2, 0.2], [0.0, 0.0, 0.0, 0.0], 2, 2)
    assert hx == [0.5, 0.2] and hy == [0.5, 0.2]  # k = j*nx + i; hy joins (i,0)-(i,1)
    assert uf._face_velocity([0.25, 0.1], hx, 1e-3) == [0.5, 0.5]
    assert uf._face_velocity([0.25, 0.1], [0.0, 0.2], 1e-3) == [0.0, 0.5]  # dry face -> 0
    assert uf._max_face_froude([0.5], [0.5], 1e-3) == pytest.approx(0.5 / math.sqrt(9.81 * 0.5))


def test_thin_film_cell_does_not_get_an_unphysical_velocity() -> None:
    """Old code divided the face discharge by the *cell* depth (>= 1 mm) -> hundreds of m/s."""
    res = uf.simulate_urban_flood_2d(
        nx=6, ny=6, dx_m=10.0, dy_m=10.0, bed_elevation_m=[0.0] * 36,
        initial_depth_m=[1.0 if i == 0 else 0.0 for i in range(36)], t_end_s=30.0, method="local_inertial")
    assert max(abs(v) for v in res["velocity_mps"]) < 5.0 * math.sqrt(9.81 * 1.0)
    for sn in res["snapshots"]:
        assert all(math.isfinite(v) for v in sn["velocity_x_mps"] + sn["velocity_y_mps"])


# ---------------------------------------------------------------- validation
@pytest.mark.parametrize(
    "kwargs",
    [
        {"nx": 1},
        {"dx_m": 0.0},
        {"cfl": 0.9},
        {"method": "full_swe"},
        {"bed_elevation_m": [0.0, 1.0]},
        {"initial_depth_m": -0.1},
        {"rainfall_time_series_mm_per_hour": [10.0]},  # needs ceil(t_end/60) entries
        {"pump_stations": [{"id": "p", "cell_index": 99, "max_flow_m3_s": 1, "h_on_m": 0.2, "h_off_m": 0.1}]},
        {"pump_stations": [{"id": "p", "cell_index": 0, "max_flow_m3_s": 1, "h_on_m": 0.1, "h_off_m": 0.2}]},
    ],
)
def test_invalid_input_is_rejected(kwargs: dict) -> None:
    base = {"nx": 4, "ny": 4, "t_end_s": 120.0}
    base.update(kwargs)
    with pytest.raises(ValueError):
        uf.simulate_urban_flood_2d(**base)
