"""city_flood: storm shape, SCS-CN source, volume ledger, river overflow, link depth mapping and impact filter, validation."""

from __future__ import annotations

import math

import pytest

import city_flood as cf
import hanoi_osm as ho
import hydrology
import synthetic_city as sc


@pytest.fixture(scope="module")
def bundle():
    return ho.build_city(sc.synthetic_overpass(), bbox=(21.0085, 105.8342, 21.0485, 105.8742), source="synthetic")


def test_storm_minutes_totals_and_validation() -> None:
    s = cf.storm_minutes(120.0, 180)
    assert len(s) == 180 and math.fsum(s) == pytest.approx(120.0, rel=1e-12) and min(s) > 0
    shape = hydrology.alternating_block_storm(1500.0, 10.0, 0.75, 180, 10)
    assert s.index(max(s)) == shape.index(max(shape)) and s[5] / s[80] == pytest.approx(shape[5] / shape[80])  # same shape, rescaled
    assert cf.storm_minutes(0.0, 30) == [0.0] * 30
    with pytest.raises(ValueError):
        cf.storm_minutes(-1.0, 30)


def test_point_in_polygon() -> None:
    sq = [(0, 0), (10, 0), (10, 10), (0, 10)]
    assert cf.point_in_polygon(5, 5, sq) and not cf.point_in_polygon(11, 5, sq) and not cf.point_in_polygon(5, -1, sq)


def test_land_cover_and_curve_numbers(bundle) -> None:
    f = cf.FloodField(bundle, cell_m=50.0)
    assert "PROXY" in f.label and f.rows > 20 and f.cols > 20
    wcells = [(i, j) for i in range(f.rows) for j in range(f.cols) if f.water[i][j]]
    assert wcells and all(f.cn[i][j] == 100.0 for i, j in wcells)
    # the river band and the lake were both found; bank cells exist and are not water
    assert any(f.bank[i][j] and not f.water[i][j] for i in range(f.rows) for j in range(f.cols))
    land = [f.cn[i][j] for i in range(f.rows) for j in range(f.cols) if not f.water[i][j]]
    assert min(land) >= 75.0 + 0.15 * (98.0 - 75.0) - 1e-9 and max(land) <= 98.0 + 1e-9  # built-up cells are less pervious
    assert max(land) > min(land) + 3.0
    # the lake / river never hold a depth in the initial state
    assert f.volume_m3() == 0.0 and f.depth_at(1e9, 0.0) == 0.0


def test_no_rain_no_water_and_rain_volume_ledger_closes(bundle) -> None:
    f = cf.FloodField(bundle, cell_m=50.0)
    for _ in range(5):
        r = f.step(0.0)
    assert r["max_depth_m"] == 0.0
    # 40 minutes of 3 mm/min: the ledger V_end - V_0 = rain excess - drained closes to round-off
    for _ in range(40):
        f.step(3.0)
    assert min(min(r) for r in f.depth) >= 0.0
    led = f.ledger
    assert abs(led["closure_error_m3"]) < 1e-6 * max(1.0, led["rain_excess_m3"])
    assert f.volume_m3() == pytest.approx(led["rain_excess_m3"] + led["overflow_m3"] - led["drained_m3"], rel=1e-9)
    assert led["rain_excess_m3"] > 0
    # the SCS-CN excess equals the closed form on every cell: sum over cells of Q(P) * area
    area = f.cell ** 2
    expect = sum(hydrology.scs_cn_runoff_mm(120.0, f.cn[i][j]) / 1000.0 * area for i in range(f.rows) for j in range(f.cols))
    assert led["rain_excess_m3"] == pytest.approx(expect, rel=1e-9)
    # dense built-up cells produce deeper water than water-cells' neighbours without diffusion would suggest: depth is non-uniform
    assert max(max(r) for r in f.depth) > 1.05 * (min(min(r) for r in f.depth) + 1e-9)


def test_drainage_pumps_off_keeps_the_water(bundle) -> None:
    a, b = cf.FloodField(bundle, cell_m=50.0), cf.FloodField(bundle, cell_m=50.0)
    for _ in range(30):
        a.step(3.0, drain_on=True)
        b.step(3.0, drain_on=False)
    for _ in range(60):
        a.step(0.0, drain_on=True)
        b.step(0.0, drain_on=False)
    assert b.ledger["drained_m3"] == 0.0 and a.ledger["drained_m3"] > 0.0
    assert b.volume_m3() > a.volume_m3() and b.volume_m3() == pytest.approx(b.ledger["rain_excess_m3"], rel=1e-9)


def test_river_overflow_enters_over_the_bank_band_and_spreads_inland(bundle) -> None:
    f = cf.FloodField(bundle, cell_m=50.0)
    for _ in range(30):
        f.step(0.0, overflow_m3_s=40.0)
    assert f.ledger["overflow_m3"] == pytest.approx(40.0 * 60.0 * 30)
    assert f.volume_m3() == pytest.approx(f.ledger["overflow_m3"] - f.ledger["drained_m3"], rel=1e-9)
    bank_depth = max(f.depth[i][j] for i in range(f.rows) for j in range(f.cols) if f.bank[i][j])
    west = max(f.depth[i][j] for i in range(f.rows) for j in range(5))  # far from the east-side river
    assert bank_depth > 0.05 and west < 0.05 * bank_depth  # the water reaches the interior late and thinly
    with pytest.raises(ValueError):
        f.step(-1.0)
    with pytest.raises(ValueError):
        f.step(0.0, overflow_m3_s=float("nan"))


def test_link_depth_mapping_and_hysteretic_closure(bundle) -> None:
    f = cf.FloodField(bundle, cell_m=50.0)
    for _ in range(60):
        f.step(4.0)
    ld = f.link_depths()
    assert set(ld) == {l["id"] for l in bundle["roads"]["links"]}
    # a link's depth is the maximum over the cells it crosses
    lid = max(ld, key=ld.get)
    assert ld[lid] == max(f.depth[i][j] for i, j in f.link_cells[lid]) > 0.0
    imp = f.update_link_impacts()
    assert imp[lid]["phi_q"] <= 1.0 and 0.0 <= imp[lid]["phi_v"] <= 1.0 and imp[lid]["depth_m"] == ld[lid]
    assert any(v["phi_q"] < 1.0 for v in imp.values())
    # drain the field: the filter recovers only after the dwell time (hysteresis), not instantly
    worst = min(imp, key=lambda k: imp[k]["phi_q"])
    q0 = imp[worst]["phi_q"]
    f.depth = [[0.0] * f.cols for _ in range(f.rows)]
    nxt = f.update_link_impacts()[worst]
    assert nxt["phi_q"] <= 1.0 and nxt["phi_q"] >= q0 - 1e-12
    for _ in range(40):
        last = f.update_link_impacts()[worst]
    assert last["phi_q"] == pytest.approx(1.0) and last["passable"]


def test_frame_mm_and_validation(bundle) -> None:
    f = cf.FloodField(bundle, cell_m=50.0)
    f.depth[3][4] = 0.1234
    fr = f.frame_mm()
    assert len(fr) == f.rows * f.cols and fr[3 * f.cols + 4] == 123 and sum(fr) == 123
    for kw in ({"cell_m": 0.0}, {"diffusion_m2_s": -1.0}, {"cn_pervious": 20.0}, {"dt_s": float("inf")}):
        with pytest.raises(ValueError):
            cf.FloodField(bundle, **kw)
