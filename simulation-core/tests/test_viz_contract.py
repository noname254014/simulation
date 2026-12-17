"""DOC-02 section 18: the simulation-state -> 3-D contract, checked against real solver payloads."""

from __future__ import annotations

import copy
import math

import pytest

import hydrology
import multirate_coupling as mr
import simulator
import urban_flood2d
import viz_contract as v

BASE = {"seed": 7, "duration_minutes": 5, "demand_pcu_per_hour": 3000, "rainfall_intensity_mm_per_hour": 40, "closed_link_id": None}


@pytest.fixture(scope="module")
def run():
    return simulator.run_scenario(BASE)


@pytest.fixture(scope="module")
def series(run):
    return run["baseline"]["series"]


def codes(problems) -> set[str]:
    return {p["code"] for p in problems}


# --- real payloads satisfy the contract ----------------------------------------------------------------
def test_simulator_series_satisfies_the_contract(series) -> None:
    assert v.check_series(series) == []
    assert len(series) == 5 and len(series[0]["cell_states"]) == 16  # 4 links x 4 cells (section 18.2)
    first = series[0]["cell_states"][0]
    assert first["id"] == "edge-01:01" and first["position_m"] == 75.0 and first["length_m"] == 150.0


def test_multirate_series_satisfies_the_contract() -> None:
    assert v.check_series(mr.run_two_rate_scenario(BASE)["baseline"]["series"]) == []


def test_closed_link_and_heavy_rain_payloads_still_satisfy_the_contract() -> None:
    payload = dict(BASE, closed_link_id=simulator._LINK_IDS[0], rainfall_intensity_mm_per_hour=90, duration_minutes=8)
    assert v.check_series(simulator.run_scenario(payload)["baseline"]["series"]) == []


def test_origin_queue_is_outside_the_sum(series) -> None:
    snap = series[0]
    total = sum(c["count_pcu"] for c in snap["cell_states"])
    assert total == pytest.approx(snap["vehicles_in_network"], rel=1e-9)
    broken = copy.deepcopy(snap)
    broken["vehicles_in_network"] += broken["origin_queue_pcu"] + 5.0
    assert "VIZ-SUM" in codes(v.check_cell_states(broken["cell_states"], broken["vehicles_in_network"]))


def test_cell_fill_formula_reproduces_the_solver_fields(series) -> None:
    for cell in series[-1]["cell_states"]:
        fill = v.cell_fill(cell["count_pcu"], 2, cell["length_m"], cell["jam_density_pcu_per_km_per_lane"])
        assert fill["density_pcu_per_km_per_lane"] == pytest.approx(cell["density_pcu_per_km_per_lane"], rel=1e-12)
        assert fill["storage_pcu"] == pytest.approx(cell["storage_pcu"], rel=1e-12)
        assert fill["occupancy_ratio"] == pytest.approx(cell["occupancy_ratio"], rel=1e-12)


# --- corrupted payloads are rejected with the right code -------------------------------------------------
@pytest.mark.parametrize(
    "mutate,expected",
    [
        (lambda c: c.__setitem__("count_pcu", c["count_pcu"] + 1.0), "VIZ-OCCUPANCY"),
        (lambda c: c.__setitem__("occupancy_ratio", 1.5), "VIZ-DOMAIN"),
        (lambda c: c.__setitem__("position_m", 80.0), "VIZ-GEOMETRY"),
        (lambda c: c.__setitem__("id", "edge-01:99"), "VIZ-ID"),
        (lambda c: c.__setitem__("cell_index", 2), "VIZ-ORDER"),
        (lambda c: c.__setitem__("storage_pcu", 50.0), "VIZ-STORAGE"),
        (lambda c: c.__setitem__("density_pcu_per_km_per_lane", 0.0), "VIZ-DENSITY"),
        (lambda c: c.__setitem__("critical_density_pcu_per_km_per_lane", 999.0), "VIZ-FD"),
        (lambda c: c.__setitem__("speed_kmh", float("nan")), "VIZ-TYPE"),
        (lambda c: c.__setitem__("speed_kmh", 500.0), "VIZ-SPEED"),
        (lambda c: c.pop("speed_factor"), "VIZ-FIELDS"),
        (lambda c: c.__setitem__("capacity_factor", -0.1), "VIZ-DOMAIN"),
    ],
)
def test_corrupted_cell_state_is_rejected(series, mutate, expected) -> None:
    snap = copy.deepcopy(series[1])
    mutate(snap["cell_states"][0])
    problems = v.check_cell_states(snap["cell_states"], None, free_speed_kmh={"edge-01": 50.04})
    assert expected in codes(problems)


def test_missing_cell_states_are_reported_not_reconstructed(series) -> None:
    legacy = copy.deepcopy(series)
    for snap in legacy:
        snap.pop("cell_states")
    problems = v.check_series(legacy)
    assert codes(problems) == {"VIZ-MISSING-CELL-STATES"} and len(problems) == len(legacy)
    assert codes(v.check_cell_states([])) == {"VIZ-EMPTY"}
    assert codes(v.check_cell_states("nope")) == {"VIZ-MISSING-CELL-STATES"}


def test_duplicate_ids_and_reordered_links_are_rejected(series) -> None:
    cells = copy.deepcopy(series[0]["cell_states"])
    cells[1] = copy.deepcopy(cells[0])
    assert "VIZ-DUPLICATE-ID" in codes(v.check_cell_states(cells))
    swapped = copy.deepcopy(series[0]["cell_states"])
    swapped[3], swapped[4] = swapped[4], swapped[3]
    assert "VIZ-ORDER" in codes(v.check_cell_states(swapped))
    interleaved = copy.deepcopy(series[0]["cell_states"])
    interleaved.append(copy.deepcopy(interleaved[0]))
    interleaved[-1]["id"] = "edge-01:05"
    interleaved[-1]["cell_index"] = 4
    assert "VIZ-ORDER" in codes(v.check_cell_states(interleaved))


def test_series_time_queue_and_id_sequence_rules(series) -> None:
    bad = copy.deepcopy(series)
    bad[2]["minute"] = bad[1]["minute"]
    assert "VIZ-TIME" in codes(v.check_series(bad))
    bad = copy.deepcopy(series)
    bad[0]["origin_queue_pcu"] = -1.0
    assert "VIZ-QUEUE" in codes(v.check_series(bad))
    bad = copy.deepcopy(series)
    bad[3]["cell_states"] = bad[3]["cell_states"][:-1]
    bad[3]["vehicles_in_network"] = sum(c["count_pcu"] for c in bad[3]["cell_states"])
    assert "VIZ-IDS" in codes(v.check_series(bad))
    assert codes(v.check_series([])) == {"VIZ-EMPTY"}
    assert "VIZ-TYPE" in codes(v.check_series([1]))


def test_cell_fill_validation() -> None:
    assert v.cell_fill(0.0, 2, 150.0, 150.0)["occupancy_ratio"] == 0.0
    assert v.cell_fill(100.0, 2, 150.0, 150.0)["occupancy_ratio"] == 1.0  # clipped at the storage
    for bad in ((-1.0, 2, 150.0, 150.0), (1.0, 0, 150.0, 150.0), (1.0, True, 150.0, 150.0), (1.0, 2, 0.0, 150.0), (1.0, 2, 150.0, float("nan"))):
        with pytest.raises(ValueError):
            v.cell_fill(*bad)


# --- 18.3 geometry and colour ---------------------------------------------------------------------------
def test_corridor_centres_are_symmetric_and_evenly_spaced() -> None:
    xs = v.corridor_centres(16)
    assert len(xs) == 16 and xs[0] == pytest.approx(-225.0) and xs[-1] == pytest.approx(225.0)
    assert sum(xs) == pytest.approx(0.0, abs=1e-12)
    assert all(b - a == pytest.approx(30.0) for a, b in zip(xs, xs[1:]))
    assert v.corridor_centres(1, 10.0) == [0.0]
    for bad in ((0,), (True,), (4, 0.0), (4, float("nan"))):
        with pytest.raises(ValueError):
            v.corridor_centres(*bad)


def test_congestion_index_and_marker_count() -> None:
    assert v.congestion_index(50.0, 50.0) == 0.0 and v.congestion_index(0.0, 50.0) == 1.0
    assert v.congestion_index(25.0, 50.0) == pytest.approx(0.5)
    assert v.congestion_index(60.0, 50.0) == 0.0  # clip, speed above free speed
    # same rule as Globe3DPage.tsx: 0 when empty, else max(1, Math.round(theta * 6)) (half rounds up)
    assert [v.marker_count(t, 1.0) for t in (0.0, 0.01, 1 / 12, 0.25, 0.5, 0.99, 1.0)] == [1, 1, 1, 2, 3, 6, 6]
    assert v.marker_count(0.0, 0.0) == 0 and v.marker_count(0.5, 1e-9) == 0 and v.marker_count(0.5, 2e-9) == 3
    assert max(v.marker_count(i / 1000, 1.0) for i in range(1001)) == 6
    for bad in ((-1.0, 50.0), (10.0, 0.0), (float("nan"), 50.0)):
        with pytest.raises(ValueError):
            v.congestion_index(*bad)
    for bad in ((-0.1, 1.0), (1.1, 1.0), (float("nan"), 1.0), (0.5, -1.0), (0.5, float("nan"))):
        with pytest.raises(ValueError):
            v.marker_count(*bad)
    with pytest.raises(ValueError):
        v.marker_count(0.5, 1.0, 0)


def test_congestion_index_of_real_snapshots_is_in_unit_interval(series) -> None:
    for cell in series[-1]["cell_states"]:
        assert 0.0 <= v.congestion_index(cell["speed_kmh"], 50.04) <= 1.0


# --- 18.4 flood-lite mapping ------------------------------------------------------------------------------
def test_basin_mapping_keeps_order_and_hides_dry_cells(run) -> None:
    depths = [0.0, 0.0125, 0.05]
    mapped = v.map_basin_depths(depths, hydrology.BASIN["cells"])
    assert [m["id"] for m in mapped] == [c["id"] for c in hydrology.BASIN["cells"]]
    assert [m["visible"] for m in mapped] == [False, True, True]
    assert mapped[1]["display_height"] == pytest.approx(0.5) and mapped[1]["water_centre_offset"] == pytest.approx(0.25)
    assert mapped[2]["depth_m"] == 0.05  # the physical depth is untouched by s_h
    final = run["flood_lite"]["series"][-1]["depths_m"]
    assert len(v.map_basin_depths(final, hydrology.BASIN["cells"])) == 3


def test_water_centre_formula_and_validation() -> None:
    assert v.flood_display_height(0.1) == pytest.approx(4.0)
    assert v.water_centre_y(10.0, 0.1) == pytest.approx(12.0)
    assert v.water_centre_y(10.0, 0.0) == 10.0
    with pytest.raises(ValueError):
        v.map_basin_depths([0.0, 0.1], hydrology.BASIN["cells"])  # size mismatch is an error, not padded
    with pytest.raises(ValueError):
        v.map_basin_depths([0.0, -0.1, 0.0], hydrology.BASIN["cells"])
    with pytest.raises(ValueError):
        v.map_basin_depths([0.0, float("nan"), 0.0], hydrology.BASIN["cells"])
    with pytest.raises(ValueError):
        v.map_basin_depths([0.0], [{"id": "x"}])
    for bad in ((-0.1, 40.0), (0.1, 0.0), (float("inf"), 40.0)):
        with pytest.raises(ValueError):
            v.flood_display_height(*bad)
    with pytest.raises(ValueError):
        v.water_centre_y(float("nan"), 0.1)


# --- 18.6 urban_flood2d -----------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def flood2d():
    return urban_flood2d.simulate_urban_flood_2d(nx=6, ny=5, t_end_s=120, sample_every_steps=1, rainfall_mm_per_hour=60)


def test_real_flood2d_payload_satisfies_the_contract(flood2d) -> None:
    assert v.check_flood2d_payload(flood2d) == []
    assert flood2d["grid"]["cell_order"] == "row-major-yx" and len(flood2d["snapshots"][0]["depths_m"]) == 30


@pytest.mark.parametrize(
    "mutate,expected",
    [
        (lambda p: p["grid"].__setitem__("cell_order", "row-major-xy"), "VIZ-GRID"),
        (lambda p: p["grid"].__setitem__("nx", 0), "VIZ-GRID"),
        (lambda p: p["grid"].__setitem__("dx_m", -1.0), "VIZ-GRID"),
        (lambda p: p.__setitem__("bed_elevation_m", p["bed_elevation_m"][:-1]), "VIZ-SIZE"),
        (lambda p: p["snapshots"][1].__setitem__("depths_m", p["snapshots"][1]["depths_m"][:-1]), "VIZ-SIZE"),
        (lambda p: p["snapshots"][1]["depths_m"].__setitem__(0, -0.001), "VIZ-DOMAIN"),
        (lambda p: p["snapshots"][1]["depths_m"].__setitem__(0, float("nan")), "VIZ-DOMAIN"),
        (lambda p: p["snapshots"][1].__setitem__("t_s", p["snapshots"][0]["t_s"]), "VIZ-TIME"),
        (lambda p: p["snapshots"][1]["velocity_x_mps"].__setitem__(0, float("inf")), "VIZ-DOMAIN"),
        (lambda p: p["validity"].__setitem__("status", "verified"), "VIZ-LABEL"),
        (lambda p: p["grid"].update(georeferenced=True, crs=None), "VIZ-CRS"),
        (lambda p: p.__setitem__("snapshots", []), "VIZ-EMPTY"),
    ],
)
def test_corrupted_flood2d_payload_is_rejected(flood2d, mutate, expected) -> None:
    payload = copy.deepcopy(flood2d)
    mutate(payload)
    assert expected in codes(v.check_flood2d_payload(payload))


def test_flood2d_payload_type_errors() -> None:
    assert codes(v.check_flood2d_payload(None)) == {"VIZ-TYPE"}
    assert codes(v.check_flood2d_payload({})) == {"VIZ-GRID"}


def test_flood2d_snapshots_expose_solver_time_not_a_fabricated_clock(flood2d) -> None:
    times = [s["t_s"] for s in flood2d["snapshots"]]
    assert times[0] == 0.0 and times[-1] == pytest.approx(flood2d["time"]["actual_end_s"])
    assert all(b > a for a, b in zip(times, times[1:])) and all(math.isfinite(t) for t in times)


def test_constants_agree_with_the_viewer_and_api_sources() -> None:
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[2]
    page = root / "frontend/web/src/pages/Globe3DPage.tsx"
    client = root / "backend/api/src/services/simulatorClient.ts"
    if not page.exists() or not client.exists():
        pytest.skip("frontend/backend sources are not in this checkout")
    text = page.read_text(encoding="utf-8")
    assert f"VEHICLE_MARKERS_PER_CELL = {v.MAX_MARKERS_PER_CELL};" in text
    assert f"WATER_VERTICAL_EXAGGERATION = {int(v.VERTICAL_EXAGGERATION)};" in text
    assert f"WORLD_UNITS_PER_CTM_CELL = {int(v.CELL_SPACING_WORLD)};" in text
    api = client.read_text(encoding="utf-8")
    assert "1e-9 * Math.max(1, vehicles)" in api and "new Set(ids).size !== ids.length" in api
