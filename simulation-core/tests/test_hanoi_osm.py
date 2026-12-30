"""OSM (Overpass JSON) -> city bundle: projection, parsing audit, road graph, buildings, water, metro; synthetic fixture end to end."""

from __future__ import annotations

import json
import math

import pytest

import hanoi_osm as ho
import network_ctm as nc
import synthetic_city as sc

PROJ = ho.LocalProjection(21.0285, 105.8542)


def pt(x, y):
    lat, lon = PROJ.inverse(x, y)
    return {"lat": round(lat, 9), "lon": round(lon, 9)}


def way(wid, pts, tags, ids=None):
    return {"type": "way", "id": wid, "nodes": ids if ids is not None else list(range(wid * 100, wid * 100 + len(pts))), "geometry": [pt(*p) for p in pts], "tags": tags}


def doc(*els):
    return {"elements": list(els)}


def graph(*els, **kw):
    return ho.build_road_graph(ho.parse_overpass(doc(*els), PROJ), **kw)


def lk(g):
    return {l["id"]: l for l in g["links"]}


# ------------------------------------------------------------------------------------------------ projection
def test_projection_matches_haversine_and_round_trips() -> None:
    for dx, dy in [(5000, 0), (0, 5000), (-5000, 3000), (4000, -4000), (9000, 9000)]:
        lat, lon = PROJ.inverse(dx, dy)
        true = ho.haversine_m(PROJ.lat0, PROJ.lon0, lat, lon)
        assert true == pytest.approx(math.hypot(dx, dy), rel=5e-4)
        assert PROJ.forward(lat, lon) == pytest.approx((dx, dy), abs=1e-6)
    # two off-centre points: the projected distance is the local great-circle distance (< 0.1 % at 10 km)
    a, b = PROJ.inverse(-5000, -5000), PROJ.inverse(5000, 5000)
    assert math.dist(PROJ.forward(*a), PROJ.forward(*b)) == pytest.approx(ho.haversine_m(*a, *b), rel=1e-3)
    with pytest.raises(ValueError):
        ho.LocalProjection(95.0, 0.0)
    assert PROJ.to_dict()["method"] == "equirectangular"


def test_overpass_query_contents_and_validation() -> None:
    q = ho.overpass_query()
    assert "21.000000,105.800000,21.050000,105.865000" in q and q.rstrip().endswith("out geom;") and "[out:json]" in q
    assert 'way["building"]' in q and "traffic_signals" in q and "subway|light_rail" in q and "motorway" in q
    q2 = ho.overpass_query((21.0, 105.8, 21.1, 105.9), roads=False, buildings=False, metro=False)
    assert "highway" not in q2 and "building" not in q2 and "waterway" in q2
    for bad in [(21.05, 105.8, 21.0, 105.9), (21.0, 105.9, 21.05, 105.8), (95.0, 0.0, 96.0, 1.0)]:
        with pytest.raises(ValueError):
            ho.overpass_query(bad)


# -------------------------------------------------------------------------------------------------- parsing
def test_parse_counts_every_skipped_element_by_reason() -> None:
    good = way(1, [(0, 0), (200, 0)], {"highway": "residential"})
    bad = [
        "not-an-object",
        {"type": "way", "id": "x", "tags": {}},
        {"type": "node", "id": 5, "lat": float("nan"), "lon": 105.0, "tags": {}},
        {"type": "way", "id": 6, "geometry": [pt(0, 0)], "tags": {}},
        {"type": "way", "id": 7, "geometry": [pt(0, 0), {"lat": 123.0, "lon": 0.0}], "tags": {}},
        {"type": "way", "id": 8, "tags": {}},
    ]
    raw = ho.parse_overpass(doc(good, *bad), PROJ)
    assert set(raw["ways"]) == {1}
    assert raw["skipped"] == {"element-not-object": 1, "bad-id-or-tags": 1, "node-bad-coordinates": 1, "way-no-geometry": 2, "way-bad-coordinates": 1}
    with pytest.raises(ValueError):
        ho.parse_overpass({"foo": 1})
    with pytest.raises(ValueError):
        ho.parse_overpass({"elements": []})  # nothing to centre a projection on


def test_parse_without_node_ids_uses_projected_coordinates() -> None:
    w = {"type": "way", "id": 3, "geometry": [pt(0, 0), pt(100, 0)], "tags": {"highway": "residential"}}
    raw = ho.parse_overpass(doc(w), PROJ)
    assert raw["ways"][3]["nodes"] == [None, None]
    assert raw["ways"][3]["xy"][1] == pytest.approx((100.0, 0.0), abs=1e-3)


# ------------------------------------------------------------------------------------------- road class table
def test_road_class_params_from_tags_and_defaults() -> None:
    p = ho.road_class_params("primary", {"lanes": "4", "maxspeed": "50"}, oneway=False)
    assert (p["lanes"], p["lanes_source"], p["speed_source"]) == (2, "tag:lanes", "tag:maxspeed")
    assert p["free_speed_mps"] == pytest.approx(50 / 3.6)
    p = ho.road_class_params("primary", {"lanes": "3"}, oneway=True)
    assert p["lanes"] == 3
    p = ho.road_class_params("residential", {"maxspeed": "30 mph", "lanes": "garbage"})
    assert p["free_speed_mps"] == pytest.approx(30 * 1.609344 / 3.6) and p["lanes"] == 1 and p["lanes_source"] == "class-default"
    p = ho.road_class_params("residential", {"maxspeed": "walk"})
    assert p["speed_source"] == "class-default" and p["free_speed_mps"] == pytest.approx(25 / 3.6)
    for hw in ho.ROAD_CLASSES:  # every class is a valid triangular FD: critical density below jam density
        lanes, vf, cap, rj = ho.ROAD_CLASSES[hw]
        assert cap / 3600.0 / (vf / 3.6) < rj / 1000.0
    with pytest.raises(ValueError):
        ho.road_class_params("footway")


# ------------------------------------------------------------------------------------------------ road graph
def test_t_junction_splits_ways_at_the_shared_node_and_keeps_lengths() -> None:
    g = graph(way(1, [(0, 0), (200, 0), (400, 0)], {"highway": "residential"}, [1, 2, 3]),
              way(2, [(200, 0), (200, 200)], {"highway": "residential"}, [2, 4]))
    assert sorted(n["id"] for n in g["nodes"]) == ["n1", "n2", "n3", "n4"]
    assert len(g["links"]) == 6
    assert {(l["from_node"], l["to_node"]) for l in g["links"]} == {("n1", "n2"), ("n2", "n1"), ("n2", "n3"), ("n3", "n2"), ("n2", "n4"), ("n4", "n2")}
    assert all(l["length_m"] == pytest.approx(200.0, abs=1e-3) for l in g["links"])
    assert g["report"]["contracted_short_links"] == 0 and g["report"]["dropped_outside_largest_scc"] == 0


def test_curved_way_length_is_the_polyline_length() -> None:
    pts = [(0, 0), (60, 80), (160, 80), (160, 200)]
    g = graph(way(1, pts, {"highway": "tertiary"}))
    assert len(g["links"]) == 2
    expect = 100.0 + 100.0 + 120.0
    assert g["links"][0]["length_m"] == pytest.approx(expect, abs=1e-2)
    rev = [l for l in g["links"] if l["id"].endswith("r")][0]
    assert rev["geometry"][0] == pytest.approx(g["links"][0]["geometry"][-1])


def test_oneway_forms_and_roundabout_direction() -> None:
    f = graph(way(1, [(0, 0), (200, 0)], {"highway": "residential", "oneway": "yes"}), keep_largest_scc=False)
    assert [l["id"] for l in f["links"]] == ["w1_0f"]
    r = graph(way(1, [(0, 0), (200, 0)], {"highway": "residential", "oneway": "-1"}), keep_largest_scc=False)
    assert [l["id"] for l in r["links"]] == ["w1_0r"] and r["links"][0]["geometry"][0] == pytest.approx(list(r["links"][0]["geometry"][0]))
    assert r["links"][0]["geometry"][0][0] > r["links"][0]["geometry"][-1][0]  # runs from east to west
    b = graph(way(1, [(0, 0), (200, 0)], {"highway": "residential", "oneway": "no", "junction": "roundabout"}), keep_largest_scc=False)
    assert len(b["links"]) == 2
    # a square roundabout (side 60 m) with four bidirectional approaches: ring links are forward only
    ring = [(0, 0), (60, 0), (60, 60), (0, 60), (0, 0)]
    ids = [11, 12, 13, 14, 11]
    ways = [way(1, ring, {"highway": "residential", "junction": "roundabout"}, ids)]
    ends = [(-200, -140), (260, -140), (260, 200), (-200, 200)]
    for k, (a, e) in enumerate(zip(ids[:4], ends)):
        ways.append(way(10 + k, [ring[k], e], {"highway": "residential"}, [a, 20 + k]))
    g = graph(*ways)
    ring_links = [l for l in g["links"] if l["osm_way"] == 1]
    assert len(ring_links) == 4 and all(l["id"].endswith("f") for l in ring_links)
    assert len(g["links"]) == 4 + 8 and len(g["nodes"]) == 8


def test_signals_cut_a_way_and_mark_the_node() -> None:
    w = way(1, [(0, 0), (200, 0), (400, 0)], {"highway": "tertiary"}, [1, 2, 3])
    sig = {"type": "node", "id": 2, **pt(200, 0), "tags": {"highway": "traffic_signals"}}
    g = graph(w, sig)
    assert len(g["links"]) == 4
    assert {n["id"]: n["control"] for n in g["nodes"]} == {"n1": "none", "n2": "signal", "n3": "none"}


def test_lane_and_speed_sources_and_directional_lane_tags() -> None:
    g = graph(way(1, [(0, 0), (300, 0)], {"highway": "primary", "lanes": "4", "maxspeed": "50", "lanes:forward": "3"}))
    L = lk(g)
    assert (L["w1_0f"]["lanes"], L["w1_0f"]["lanes_source"]) == (3, "tag:lanes:forward")
    assert (L["w1_0r"]["lanes"], L["w1_0r"]["lanes_source"]) == (2, "tag:lanes")
    assert L["w1_0f"]["speed_source"] == "tag:maxspeed" and L["w1_0f"]["free_speed_mps"] == pytest.approx(50 / 3.6)


def test_short_links_are_contracted_and_reported_not_hidden() -> None:
    g = graph(way(1, [(0, 0), (200, 0)], {"highway": "residential"}, [1, 2]),
              way(2, [(200, 0), (205, 0)], {"highway": "residential"}, [2, 3]),
              way(3, [(205, 0), (405, 0)], {"highway": "residential"}, [3, 4]))
    rep = g["report"]
    assert rep["contracted_short_links"] == 2 and rep["contracted_length_m"] == pytest.approx(10.0, abs=1e-2) and rep["dropped_self_loops"] == 0
    assert len(g["links"]) == 4 and len(g["nodes"]) == 3
    merged = [n for n in g["nodes"] if n["id"] not in ("n1", "n4")]
    assert len(merged) == 1 and merged[0]["xy"][0] == pytest.approx(202.5, abs=0.01)
    # every remaining link satisfies the CFL rule the contraction is based on
    assert all(l["length_m"] >= l["free_speed_mps"] * rep["dt_s"] for l in g["links"])
    g2 = graph(way(1, [(0, 0), (200, 0)], {"highway": "residential"}, [1, 2]), dt_s=0.01)  # nothing to contract at a tiny dt
    assert g2["report"]["contracted_short_links"] == 0
    with pytest.raises(ValueError):
        graph(way(1, [(0, 0), (200, 0)], {"highway": "residential"}), dt_s=0.0)


def test_keeps_only_the_largest_strongly_connected_component() -> None:
    els = [way(1, [(0, 0), (200, 0), (400, 0)], {"highway": "residential"}, [1, 2, 3]),
           way(2, [(200, 0), (200, 200)], {"highway": "residential"}, [2, 4]),
           way(3, [(200, 0), (200, -200)], {"highway": "residential", "oneway": "yes"}, [2, 5]),  # dead-end stub
           way(4, [(2000, 2000), (2200, 2000)], {"highway": "residential"}, [8, 9])]               # a separate pair
    g = graph(*els)
    assert g["report"]["dropped_outside_largest_scc"] == 3 and len(g["links"]) == 6
    assert {n["id"] for n in g["nodes"]} == {"n1", "n2", "n3", "n4"}
    g_all = graph(*els, keep_largest_scc=False)
    assert len(g_all["links"]) == 9 and len(g_all["nodes"]) == 7  # n1..n5 + the separate pair n8, n9
    # the helper itself on a known graph: 0<->1<->2 cycle, 3 hangs off, 4<->5 separate
    assert ho._scc_largest(6, [(0, 1), (1, 2), (2, 0), (2, 3), (4, 5), (5, 4)]) == {0, 1, 2}


def test_unsupported_highways_are_ignored() -> None:
    g = graph(way(1, [(0, 0), (200, 0)], {"highway": "residential"}), way(2, [(0, 0), (0, 200)], {"highway": "footway"}))
    assert {l["osm_way"] for l in g["links"]} == {1}


# ------------------------------------------------------------------------------------- buildings and water
def rect(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]


def test_building_heights_sources_and_area() -> None:
    els = [way(1, rect(0, 0, 20, 10), {"building": "yes", "height": "12.5 m"}),
           way(2, rect(50, 0, 20, 10), {"building": "residential", "building:levels": "5"}),
           way(3, rect(100, 0, 20, 10), {"building": "apartments"}),
           way(4, rect(150, 0, 20, 10), {"building": "house", "height": "-3", "building:levels": "x"}),
           way(5, [(200, 0), (220, 0), (220, 10), (200, 10)], {"building": "yes"}),      # not closed
           way(6, rect(300, 0, 0.5, 0.5), {"building": "yes"})]                           # below 1 m2
    b = {x["id"]: x for x in ho.extract_buildings(ho.parse_overpass(doc(*els), PROJ))}
    assert set(b) == {1, 2, 3, 4}
    assert b[1]["area_m2"] == pytest.approx(200.0, rel=1e-4)
    assert (b[1]["height_m"], b[1]["height_source"]) == (12.5, "tag:height")
    assert b[2]["height_m"] == pytest.approx(16.0) and b[2]["height_source"] == "tag:building:levels"
    assert (b[3]["height_m"], b[3]["height_source"]) == (30.0, "class-default")
    assert b[4]["height_source"] == "class-default"  # invalid tags fall back, they are not repaired silently
    assert len(ho.extract_buildings(ho.parse_overpass(doc(*els), PROJ), max_buildings=2)) == 2


def test_water_areas_and_lines() -> None:
    lake = way(1, [(0, 0), (100, 0), (100, 100), (0, 100), (0, 0)], {"natural": "water", "name": "Hồ"})
    river = way(2, [(0, 500), (800, 520)], {"waterway": "river", "name": "Sông"})
    open_water = way(3, [(0, 0), (100, 0), (100, 100)], {"natural": "water"})
    w = ho.extract_water(ho.parse_overpass(doc(lake, river, open_water), PROJ))
    assert [a["name"] for a in w["areas"]] == ["Hồ"] and [l["kind"] for l in w["lines"]] == ["river"]


# ------------------------------------------------------------------------------------------------ real maps: merge, clip
def box_ll(x0, y0, x1, y1):
    """(south, west, north, east) of a box given in the test projection's metres."""
    (s, w), (n, e) = PROJ.inverse(x0, y0), PROJ.inverse(x1, y1)
    return (s, w, n, e)


def test_merge_overpass_keeps_each_element_once_and_the_newest_stamp() -> None:
    a = {"elements": [way(1, [(0, 0), (10, 0)], {"highway": "primary"})], "osm3s": {"timestamp_osm_base": "2026-01-02T00:00:00Z"}}
    b = {"elements": [way(1, [(0, 0), (99, 0)], {"highway": "primary"}), way(2, [(0, 1), (10, 1)], {})], "osm3s": {"timestamp_osm_base": "2026-03-04T00:00:00Z"}}
    m = ho.merge_overpass([a, b])
    assert [e["id"] for e in m["elements"]] == [1, 2]
    assert m["elements"][0] is a["elements"][0]  # first occurrence wins
    assert m["osm3s"]["timestamp_osm_base"] == "2026-03-04T00:00:00Z"
    with pytest.raises(ValueError):
        ho.merge_overpass([a, {"nope": 1}])


def test_clip_way_splits_runs_and_marks_cut_points() -> None:
    box = (0.0, 0.0, 100.0, 100.0)
    # leaves on the right and comes back: two runs; points on the boundary have no node id
    xy = [(10.0, 10.0), (150.0, 10.0), (150.0, 50.0), (10.0, 50.0)]
    runs = ho._clip_way(xy, [1, 2, 3, 4], box)
    assert [r[1] for r in runs] == [[1, None], [None, 4]]
    assert runs[0][0] == [(10.0, 10.0), pytest.approx((100.0, 10.0))]
    assert runs[1][0] == [pytest.approx((100.0, 50.0)), (10.0, 50.0)]
    assert ho._clip_way([(200.0, 0.0), (300.0, 0.0)], [1, 2], box) == []
    ring = ho._clip_ring([(-50, -50), (50, -50), (50, 50), (-50, 50)], box)
    assert ho._ring_area(ring) == pytest.approx(2500.0)


def test_road_graph_clip_box_and_bridge_flag() -> None:
    els = [way(1, [(-300, 0), (300, 0)], {"highway": "primary"}),
           way(2, [(0, 0), (0, 200)], {"highway": "primary", "bridge": "yes"}, ids=[5000, 5001]),
           way(3, [(0, -200), (0, 0)], {"highway": "primary"}, ids=[5002, 5000])]
    g = graph(*els, dt_s=1.0, keep_largest_scc=False, clip_box=(-100.0, -100.0, 100.0, 100.0))
    xy = [p for l in g["links"] for p in l["geometry"]]
    assert xy and all(-100.5 <= x <= 100.5 and -100.5 <= y <= 100.5 for x, y in xy)
    assert any(l.get("bridge") for l in g["links"]) and not all(l.get("bridge") for l in g["links"])


def test_assumed_floors_only_fill_untagged_houses_and_are_stable() -> None:
    els = [way(i, rect(30 * i, 0, 10, 10), {"building": "yes"}) for i in range(1, 41)]
    els += [way(41, rect(0, 100, 10, 10), {"building": "apartments"}),
            way(42, rect(30, 100, 10, 10), {"building": "yes", "building:levels": "7"})]
    raw = ho.parse_overpass(doc(*els), PROJ)
    a = {x["id"]: x for x in ho.extract_buildings(raw, assume_floors=True)}
    assert a == {x["id"]: x for x in ho.extract_buildings(raw, assume_floors=True)}
    storeys = {round(a[i]["height_m"] / 3.2) for i in range(1, 41)}
    assert storeys <= {2, 3, 4, 5} and len(storeys) > 1
    assert all(a[i]["height_source"] == "assumed:2-5-floors" for i in range(1, 41))
    assert a[41]["height_source"] == "class-default" and a[42]["height_source"] == "tag:building:levels"


def relation(rid, members, tags):
    return {"type": "relation", "id": rid, "tags": tags,
            "members": [{"type": "way", "ref": rid * 10 + k, "role": role, "geometry": [pt(*p) for p in pts]} for k, (role, pts) in enumerate(members)]}


def test_multipolygon_water_with_an_island_and_unclosed_chains_are_reported() -> None:
    lake = relation(7, [("outer", [(0, 0), (100, 0), (100, 100)]), ("outer", [(100, 100), (0, 100), (0, 0)]),
                        ("inner", rect(40, 40, 10, 10))], {"type": "multipolygon", "natural": "water", "name": "Hồ Gươm"})
    broken = relation(8, [("outer", [(300, 0), (400, 0), (400, 90)])], {"type": "multipolygon", "natural": "water"})
    fountain = way(9, rect(500, 0, 5, 5), {"natural": "water", "amenity": "fountain"})
    report: dict[str, int] = {}
    w = ho.extract_water(ho.parse_overpass(doc(lake, broken, fountain), PROJ), report=report)
    assert [(a["name"], a["kind"], len(a["holes"])) for a in w["areas"]] == [("Hồ Gươm", "lake", 1)]
    assert ho._ring_area(w["areas"][0]["xy"]) == pytest.approx(10000.0, rel=1e-3)
    assert report == {"unclosed-water-chains": 1}
    clipped = ho.extract_water(ho.parse_overpass(doc(lake), PROJ), clip_box=(0.0, 0.0, 50.0, 100.0))
    assert ho._ring_area(clipped["areas"][0]["xy"]) == pytest.approx(5000.0, rel=1e-3)


def test_streets_point_in_the_direction_of_travel_and_paths_stay_out_of_the_graph() -> None:
    els = [way(1, [(0, 0), (90, 0)], {"highway": "residential", "oneway": "-1", "name": "Ngược"}),
           way(2, [(0, 10), (90, 10)], {"highway": "footway"}),
           way(3, [(0, 20), (90, 20)], {"highway": "primary", "bridge": "yes", "name": "Cầu"})]
    raw = ho.parse_overpass(doc(*els), PROJ)
    streets = {s["name"]: s for s in ho.extract_streets(raw)}
    assert streets["Ngược"]["oneway"] and streets["Ngược"]["xy"][0][0] == pytest.approx(90.0, abs=1e-3)
    assert streets["Cầu"]["bridge"] and set(streets) == {"Ngược", "Cầu"}
    assert [p["kind"] for p in ho.extract_paths(raw)] == ["footway"]
    assert [(b["name"], b["kind"]) for b in ho.extract_bridges(raw)] == [("Cầu", "road")]


def test_build_city_clips_to_the_bbox_and_credits_openstreetmap() -> None:
    els = [way(1, [(-500, 0), (500, 0)], {"highway": "primary"}), way(2, rect(0, 10, 10, 10), {"building": "yes"}),
           way(3, rect(900, 900, 10, 10), {"building": "yes"})]
    data = {**doc(*els), "osm3s": {"timestamp_osm_base": "2026-12-29T18:31:17Z"}}
    bbox = box_ll(-200, -200, 200, 200)
    b = ho.build_city(data, bbox=bbox, dt_s=1.0, source="openstreetmap-test", clip=True, assume_floors=True, digits=1)
    x0, y0, x1, y1 = b["extent_m"]
    assert (x1 - x0, y1 - y0) == (pytest.approx(400, abs=1), pytest.approx(400, abs=1))
    assert b["meta"]["attribution"] == ho.OSM_ATTRIBUTION and b["meta"]["osm_timestamp"] == "2026-12-29T18:31:17Z"
    assert [x["id"] for x in b["buildings"]] == [2]  # the far building is outside the box
    assert all(abs(v * 10 - round(v * 10)) < 1e-6 for p in b["buildings"][0]["xy"] for v in p)
    json.dumps(b)
    with pytest.raises(ValueError):
        ho.build_city(data, clip=True)


# ----------------------------------------------------------------------------------------------------- metro
def metro_fixture(order=(0, 1), *, relation=True, far_way=False):
    a = way(1, [(-600, 0), (-300, 0), (0, 0)], {"railway": "light_rail", "bridge": "yes", "layer": "1", "ref": "S"})
    b = way(2, [(0, 0), (300, 0), (600, 0)], {"railway": "subway", "tunnel": "yes", "layer": "-1", "ref": "S"})
    mem = [a, b]
    els = [a, b]
    if far_way:
        c = way(3, [(5000, 5000), (5300, 5000)], {"railway": "subway", "ref": "S"})
        els.append(c)
        mem.append(c)
    stations = [("C", 300, -15), ("A", -400, 20), ("B", -100, 10), ("Far", 0, 400)]
    for k, (nm, x, y) in enumerate(stations):
        els.append({"type": "node", "id": 900 + k, **pt(x, y), "tags": {"railway": "station", "station": "subway", "name": nm}})
    if relation:
        members = [{"type": "way", "ref": mem[i]["id"], "role": "", "geometry": mem[i]["geometry"]} for i in order] + \
                  [{"type": "way", "ref": m["id"], "role": "", "geometry": m["geometry"]} for m in mem[2:]]
        els.append({"type": "relation", "id": 77, "members": members, "tags": {"type": "route", "route": "subway", "ref": "S", "name": "Tuyến S", "colour": "#123456"}})
    return ho.parse_overpass(doc(*els), PROJ)


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_metro_line_chain_stations_and_profile(order) -> None:
    (line,) = ho.extract_metro(metro_fixture(order))
    assert line["id"] == "S" and line["colour"] == "#123456" and line["length_m"] == pytest.approx(1200.0, abs=0.05)
    assert [s["name"] for s in line["stations"]] == ["A", "B", "C"]  # ordered along the line, "Far" (400 m away) rejected
    assert [s["s_m"] for s in line["stations"]] == pytest.approx([200.0, 500.0, 900.0], abs=0.05)
    assert [p[2] for p in line["profile"]] == ["elevated", "underground"]
    assert line["profile"][0][:2] == pytest.approx([0.0, 600.0], abs=0.05) and line["profile"][1][:2] == pytest.approx([600.0, 1200.0], abs=0.05)
    assert line["chain_gaps"] == 0


def test_metro_without_relation_and_with_disconnected_way() -> None:
    (line,) = ho.extract_metro(metro_fixture(relation=False))
    assert line["length_m"] == pytest.approx(1200.0, abs=0.05) and len(line["stations"]) == 3
    (line,) = ho.extract_metro(metro_fixture(far_way=True))
    assert line["chain_gaps"] == 1 and line["length_m"] == pytest.approx(1200.0, abs=0.05)  # the gap is reported and the far way is not chained
    assert len(line["profile"]) == 2
    assert ho.extract_metro(ho.parse_overpass(doc(way(1, [(0, 0), (200, 0)], {"highway": "residential"})), PROJ)) == []


# ------------------------------------------------------------------------------- synthetic city, end to end
@pytest.fixture(scope="module")
def city():
    d = sc.synthetic_overpass()
    return d, ho.build_city(d, bbox=(21.0085, 105.8342, 21.0485, 105.8742), source="synthetic")


def test_synthetic_bundle_structure(city) -> None:
    d, b = city
    assert d["synthetic"] is True and "SYNTHETIC" in d["note"] and b["source"] == "synthetic" and b["schema"] == "hanoi-city-bundle/1"
    c = b["meta"]["counts"]
    assert c["metro_lines"] == 1 and c["water_areas"] == 2 and c["water_lines"] == 1 and c["buildings"] == 8 * 7 * 16 - 16
    assert c["links"] == len(b["roads"]["links"]) > 150 and c["nodes"] == 72
    assert b["meta"]["skipped_elements"] == {}
    json.dumps(b)  # the bundle is JSON-serialisable as is
    ids = {n["id"] for n in b["roads"]["nodes"]}
    assert all(l["from_node"] in ids and l["to_node"] in ids and l["from_node"] != l["to_node"] for l in b["roads"]["links"])
    assert len({l["id"] for l in b["roads"]["links"]}) == c["links"]
    x0, y0, x1, y1 = b["extent_m"]
    assert x1 - x0 == pytest.approx(2000.0, abs=1.0) and y1 - y0 == pytest.approx(1750.0, abs=1.0)


def test_synthetic_graph_is_strongly_connected_and_cfl_feasible(city) -> None:
    _, b = city
    ids = [n["id"] for n in b["roads"]["nodes"]]
    ix = {n: i for i, n in enumerate(ids)}
    assert ho._scc_largest(len(ids), [(ix[l["from_node"]], ix[l["to_node"]]) for l in b["roads"]["links"]]) == set(range(len(ids)))
    rep = b["roads"]["report"]
    assert rep["dropped_outside_largest_scc"] == 0 and rep["contracted_short_links"] == 0
    for l in b["roads"]["links"]:
        assert l["length_m"] >= l["free_speed_mps"] * 5.0 and l["lanes"] >= 1
        poly = sum(math.dist(p, q) for p, q in zip(l["geometry"], l["geometry"][1:]))
        assert poly == pytest.approx(l["length_m"], rel=1e-9)
    # without contraction the node coordinates are the geometry end points
    nxy = {n["id"]: n["xy"] for n in b["roads"]["nodes"]}
    for l in b["roads"]["links"]:
        assert nxy[l["from_node"]] == pytest.approx(l["geometry"][0], abs=1e-6) and nxy[l["to_node"]] == pytest.approx(l["geometry"][-1], abs=1e-6)
    # signals: primary column (rows 0,2,4,6 = 4) + primary row (columns 0,2,4,6,8 = 5) - the shared centre crossing = 8
    assert sum(1 for n in b["roads"]["nodes"] if n["control"] == "signal") == 4 + 5 - 1 == b["meta"]["counts"]["signals"] == len(b["roads"]["signal_plans"])


def test_synthetic_one_way_pairs_and_classes(city) -> None:
    _, b = city
    by_hw = {}
    for l in b["roads"]["links"]:
        by_hw.setdefault(l["highway"], []).append(l)
    assert set(by_hw) == {"secondary", "primary", "tertiary", "residential"}
    assert all(l["lanes"] == 3 and l["speed_source"] == "tag:maxspeed" for l in by_hw["primary"])
    one_way = [l for l in by_hw["residential"] if l["name"].startswith("Phố một chiều")]
    assert one_way and all(l["id"].endswith(("f", "r")) for l in one_way)
    pairs = {(l["from_node"], l["to_node"]) for l in one_way}
    assert all((b_, a) not in pairs for a, b_ in pairs)  # no opposite link on a one-way street


def test_synthetic_metro_and_buildings(city) -> None:
    _, b = city
    (m,) = b["metro"]
    assert m["ref"] == "S1" and len(m["stations"]) == 6 and [p[2] for p in m["profile"]] == ["elevated", "underground"]
    s = [st["s_m"] for st in m["stations"]]
    assert s == sorted(s) and 0 < s[0] and s[-1] < m["length_m"] and all(st["snap_m"] < 20 for st in m["stations"])
    srcs = {x["height_source"] for x in b["buildings"]}
    assert srcs == {"tag:building:levels", "tag:height", "class-default"}
    assert all(x["height_m"] > 0 and x["area_m2"] > 1 for x in b["buildings"])
    assert max(x["height_m"] for x in b["buildings"]) > 30.0  # the centre is taller


def test_bundle_is_deterministic_and_seed_changes_it() -> None:
    a = ho.build_city(sc.synthetic_overpass(seed=7), bbox=(21.0085, 105.8342, 21.0485, 105.8742))
    b = ho.build_city(sc.synthetic_overpass(seed=7), bbox=(21.0085, 105.8342, 21.0485, 105.8742))
    c = ho.build_city(sc.synthetic_overpass(seed=8), bbox=(21.0085, 105.8342, 21.0485, 105.8742))
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True) and json.dumps(a, sort_keys=True) != json.dumps(c, sort_keys=True)
    with pytest.raises(ValueError):
        sc.synthetic_overpass(nx=3)


def test_road_graph_builds_a_ctm_network_with_conserved_ledger(city) -> None:
    _, b = city
    links, nodes = ho.ctm_inputs(b["roads"])
    net = nc.CtmNetwork(links, nodes, dt_s=5.0)
    assert net.n_cells >= len(b["roads"]["links"])
    for _ in range(5):
        r = net.step({})
        assert abs(r["mass_residual"]) < 1e-9 and r["max_cfl"] <= 1.0 + 1e-12
    assert net.vehicles_in_network() == 0.0


def test_signal_plans_two_phases_by_approach_axis() -> None:
    # a four-way crossing at the centre with signals: E-W approaches form one phase, N-S the other
    sig = {"type": "node", "id": 2, **pt(0, 0), "tags": {"highway": "traffic_signals"}}
    ways = [way(1, [(-200, 0), (0, 0), (200, 0)], {"highway": "tertiary"}, [1, 2, 3]), way(2, [(0, -200), (0, 0), (0, 200)], {"highway": "tertiary"}, [4, 2, 5])]
    g = graph(*ways, sig)
    plans = ho.signal_plans(g, cycle_s=90.0, lost_s=3.0)
    assert set(plans) == {"n2"}
    p = plans["n2"]
    inc = {l["id"]: l for l in g["links"] if l["to_node"] == "n2"}
    assert len(inc) == 4 and sorted(p["phases"].values()) == ["A", "A", "B", "B"]
    ew = {lid for lid, l in inc.items() if abs(l["geometry"][-1][1] - l["geometry"][0][1]) < 1.0}
    assert len({p["phases"][lid] for lid in ew}) == 1 and len({p["phases"][lid] for lid in inc if lid not in ew}) == 1
    wa = next(w for lid, w in p["windows"].items() if p["phases"][lid] == "A")
    wb = next(w for lid, w in p["windows"].items() if p["phases"][lid] == "B")
    assert wa == [[0.0, 42.0]] and wb == [[45.0, 87.0]]  # g = (90 - 6) / 2, lost 3 s after each phase: the phases never overlap
    # the plan drives the CTM: gamma = 42/90 for phase A, 42/90 for B, and the plan passes the fail-closed validation
    links, nodes = ho.ctm_inputs(g, plans)
    net = nc.CtmNetwork(links, nodes)
    lid = next(iter(ew))
    assert sum(net._gamma(net.nodes["n2"], lid, 5.0 * k) for k in range(18)) * 5.0 == pytest.approx(42.0)
    # a single-axis signal gets a continuous window; invalid timing is rejected
    one = graph(way(1, [(0, 0), (200, 0), (400, 0)], {"highway": "tertiary"}, [1, 2, 3]), {"type": "node", "id": 2, **pt(200, 0), "tags": {"highway": "traffic_signals"}})
    assert set(w for ws in ho.signal_plans(one)["n2"]["windows"].values() for w in map(tuple, ws)) == {(0.0, 90.0)}
    with pytest.raises(ValueError):
        ho.signal_plans(g, cycle_s=5.0, lost_s=3.0)
