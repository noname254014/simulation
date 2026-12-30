"""OpenStreetMap (Overpass JSON, ``out geom``) -> city dataset for the simulation and the 3-D viewer.

Why this module exists: the sandbox that develops the core cannot reach Overpass/OSM, so the loader is written against the
*documented Overpass JSON format* and tested on a small synthetic fixture (``tests/test_hanoi_osm.py``).  On a machine with
Internet, ``tools/fetch_hanoi_osm.py`` downloads the real data for any bounding box (Hanoi centre by default) and
:func:`build_city` turns it into the bundle the solver and the viewer read.  Nothing is invented: every number that does not come
from a tag is taken from a *named default table* (label U) and the source of each value is kept (``*_source`` fields).

Pipeline
    ``overpass_query``    QL string for roads, buildings, metro, water inside a bbox
    ``LocalProjection``   WGS-84 -> local tangent plane [m] (equirectangular, error < 0.1 % over 20 km; checked against haversine)
    ``parse_overpass``    elements -> projected ways/nodes/relations; malformed elements are *counted*, not hidden
    ``build_road_graph``  directed links between key nodes (way ends, shared nodes, signals), lanes/speed/capacity from tags or the
                          class table, short links (< v_f dt: CFL) contracted and *reported*, largest strongly connected component
    ``extract_metro``     metro / light-rail lines: ordered polyline, stations with arc-length, elevated / underground profile
    ``extract_buildings`` footprints with height from ``height`` / ``building:levels`` / class default (source recorded)
    ``extract_water``     lake / river polygons (closed ways and ``multipolygon`` relations, with islands as holes) and waterway lines
    ``extract_bridges``   bridge ways, drawn by the viewer above the water (road bridges are also links, marked ``bridge``)
    ``extract_paths``     footways / paths / service alleys, for the picture only (not part of the traffic graph)
    ``extract_streets``   the road ways as mapped, for the picture (the traffic graph merges very short links)
    ``merge_overpass``    union of several exports of the same area by ``(type, id)``
    ``build_city``        everything in one JSON-serialisable bundle; ``clip=True`` cuts everything to the bbox

Simplifications are listed in ``bundle["meta"]["simplifications"]``; they change geometry by at most the contracted length.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import defaultdict
from typing import Any, Iterable, Mapping, Sequence

__all__ = [
    "R_EARTH_M",
    "HANOI_BBOX",
    "ROAD_CLASSES",
    "LocalProjection",
    "overpass_query",
    "parse_overpass",
    "road_class_params",
    "build_road_graph",
    "signal_plans",
    "ctm_inputs",
    "extract_buildings",
    "extract_metro",
    "extract_water",
    "extract_bridges",
    "extract_paths",
    "extract_streets",
    "merge_overpass",
    "build_city",
    "haversine_m",
]

R_EARTH_M = 6371008.8
# (south, west, north, east): inner Hanoi around Hoan Kiem / Ba Dinh / Dong Da / Hai Ba Trung (about 6 km x 5 km)
HANOI_BBOX = (21.0000, 105.8000, 21.0500, 105.8650)

# highway class -> (lanes per direction, v_free km/h, capacity PCU/h/lane, jam density PCU/km/lane)   -- all label U
ROAD_CLASSES: dict[str, tuple[int, float, float, float]] = {
    "motorway": (2, 80.0, 2000.0, 150.0),
    "motorway_link": (1, 50.0, 1800.0, 150.0),
    "trunk": (2, 60.0, 1900.0, 150.0),
    "trunk_link": (1, 40.0, 1700.0, 150.0),
    "primary": (2, 50.0, 1800.0, 150.0),
    "primary_link": (1, 35.0, 1600.0, 150.0),
    "secondary": (2, 40.0, 1700.0, 150.0),
    "secondary_link": (1, 30.0, 1500.0, 150.0),
    "tertiary": (1, 35.0, 1500.0, 150.0),
    "tertiary_link": (1, 25.0, 1400.0, 150.0),
    "unclassified": (1, 30.0, 1300.0, 150.0),
    "residential": (1, 25.0, 1200.0, 150.0),
    "living_street": (1, 15.0, 900.0, 150.0),
}
_ONEWAY_BY_DEFAULT = {"motorway", "motorway_link"}
_BUILDING_DEFAULT_HEIGHT_M = {
    "house": 10.0, "residential": 12.0, "apartments": 30.0, "commercial": 18.0, "retail": 9.0, "industrial": 9.0,
    "office": 30.0, "hotel": 30.0, "school": 12.0, "hospital": 20.0, "church": 14.0, "temple": 9.0, "yes": 10.0,
}  # label U
_FLOOR_HEIGHT_M = 3.2  # label U
_METRO_ROUTES = {"subway", "light_rail"}
_NOT_OPERATING = {"proposed", "construction", "planned", "abandoned", "disused", "razed", "demolished"}
_PATH_CLASSES = {"footway", "path", "steps", "pedestrian", "service", "cycleway", "track"}
# water kinds the flood model treats as open water; anything else tagged natural=water is kept as "water" unless it is decorative
_WATER_KINDS = {"river", "canal", "lake", "pond", "basin", "reservoir", "moat", "oxbow", "lagoon"}
# assumed storey counts (and their weights) for buildings without any height tag, used only when ``assume_floors`` is asked for
_ASSUMED_FLOORS = ((2, 0.20), (3, 0.35), (4, 0.30), (5, 0.15))  # label U: typical Hanoi tube houses, not surveyed
OSM_ATTRIBUTION = "© OpenStreetMap contributors (ODbL 1.0)"


# ------------------------------------------------------------------------------------------------ projection
def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_EARTH_M * math.asin(math.sqrt(a))


class LocalProjection:
    """Equirectangular projection about ``(lat0, lon0)``: ``x`` east, ``y`` north, metres."""

    def __init__(self, lat0: float, lon0: float) -> None:
        if not (-90.0 < float(lat0) < 90.0) or not (-180.0 <= float(lon0) <= 180.0):
            raise ValueError("origin latitude/longitude out of range")
        self.lat0, self.lon0 = float(lat0), float(lon0)
        self._kx = R_EARTH_M * math.cos(math.radians(self.lat0)) * math.pi / 180.0
        self._ky = R_EARTH_M * math.pi / 180.0

    def forward(self, lat: float, lon: float) -> tuple[float, float]:
        return ((lon - self.lon0) * self._kx, (lat - self.lat0) * self._ky)

    def inverse(self, x: float, y: float) -> tuple[float, float]:
        return (self.lat0 + y / self._ky, self.lon0 + x / self._kx)

    def to_dict(self) -> dict[str, Any]:
        return {"method": "equirectangular", "lat0": self.lat0, "lon0": self.lon0, "radius_m": R_EARTH_M, "axes": "x east, y north [m]"}


# ----------------------------------------------------------------------------------------------- Overpass QL
def overpass_query(bbox: Sequence[float] = HANOI_BBOX, *, roads: bool = True, buildings: bool = True, metro: bool = True, water: bool = True, timeout_s: int = 240) -> str:
    """Overpass QL for the bbox ``(south, west, north, east)``.  ``out geom`` returns node coordinates inline."""
    s, w, n, e = (float(v) for v in bbox)
    if not (-90 <= s < n <= 90 and -180 <= w < e <= 180):
        raise ValueError("bbox must be (south, west, north, east) with south < north and west < east")
    bb = f"{s:.6f},{w:.6f},{n:.6f},{e:.6f}"
    parts: list[str] = []
    if roads:
        hw = "|".join(ROAD_CLASSES)
        parts.append(f'way["highway"~"^({hw})$"]({bb});')
    if buildings:
        parts.append(f'way["building"]({bb});')
    if metro:
        parts += [f'way["railway"~"^(subway|light_rail)$"]({bb});', f'node["railway"="station"]["station"~"^(subway|light_rail)$"]({bb});',
                  f'node["station"~"^(subway|light_rail)$"]({bb});', f'rel["route"~"^(subway|light_rail)$"]({bb});']
    if water:
        parts += [f'way["natural"="water"]({bb});', f'way["waterway"~"^(river|canal|riverbank)$"]({bb});']
    if roads:
        parts.append(f'node["highway"="traffic_signals"]({bb});')
    return f"[out:json][timeout:{int(timeout_s)}];\n(\n  " + "\n  ".join(parts) + "\n);\nout geom;"


# ----------------------------------------------------------------------------------------------------- parsing
def _finite_ll(lat: Any, lon: Any) -> bool:
    return (isinstance(lat, (int, float)) and isinstance(lon, (int, float)) and not isinstance(lat, bool) and not isinstance(lon, bool)
            and math.isfinite(lat) and math.isfinite(lon) and -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0)


def parse_overpass(data: Mapping[str, Any], projection: LocalProjection | None = None, bbox: Sequence[float] | None = None) -> dict[str, Any]:
    """Overpass JSON -> ``{"projection", "ways", "nodes", "relations", "skipped"}`` with projected coordinates.

    A way needs ``geometry`` (``out geom``); ways, nodes or members without usable coordinates are counted in ``skipped`` by reason.
    """
    if not isinstance(data, Mapping) or not isinstance(data.get("elements"), list):
        raise ValueError("not an Overpass JSON document (missing 'elements' list)")
    els = data["elements"]
    if projection is None:
        pts = [(g["lat"], g["lon"]) for e in els if isinstance(e, Mapping) for g in (e.get("geometry") or []) if isinstance(g, Mapping) and _finite_ll(g.get("lat"), g.get("lon"))]
        pts += [(e["lat"], e["lon"]) for e in els if isinstance(e, Mapping) and _finite_ll(e.get("lat"), e.get("lon"))]
        if bbox is not None:
            lat0, lon0 = (bbox[0] + bbox[2]) / 2.0, (bbox[1] + bbox[3]) / 2.0
        elif pts:
            lat0, lon0 = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        else:
            raise ValueError("no coordinates found")
        projection = LocalProjection(lat0, lon0)
    skipped: dict[str, int] = defaultdict(int)
    ways: dict[int, dict[str, Any]] = {}
    nodes: dict[int, dict[str, Any]] = {}
    relations: list[dict[str, Any]] = []
    for e in els:
        if not isinstance(e, Mapping):
            skipped["element-not-object"] += 1
            continue
        kind, eid, tags = e.get("type"), e.get("id"), e.get("tags") or {}
        if not isinstance(eid, int) or not isinstance(tags, Mapping):
            skipped["bad-id-or-tags"] += 1
            continue
        if kind == "node":
            if not _finite_ll(e.get("lat"), e.get("lon")):
                skipped["node-bad-coordinates"] += 1
                continue
            nodes[eid] = {"xy": projection.forward(e["lat"], e["lon"]), "tags": dict(tags)}
        elif kind == "way":
            geom = e.get("geometry")
            if not isinstance(geom, list) or len(geom) < 2:
                skipped["way-no-geometry"] += 1
                continue
            if not all(isinstance(g, Mapping) and _finite_ll(g.get("lat"), g.get("lon")) for g in geom):
                skipped["way-bad-coordinates"] += 1
                continue
            node_ids = e.get("nodes")
            if not (isinstance(node_ids, list) and len(node_ids) == len(geom) and all(isinstance(n, int) for n in node_ids)):
                node_ids = [None] * len(geom)
            ways[eid] = {"tags": dict(tags), "nodes": node_ids, "xy": [projection.forward(g["lat"], g["lon"]) for g in geom]}
        elif kind == "relation":
            members = []
            for m in e.get("members") or []:
                if not isinstance(m, Mapping):
                    continue
                g = m.get("geometry")
                xy = [projection.forward(p["lat"], p["lon"]) for p in g if isinstance(p, Mapping) and _finite_ll(p.get("lat"), p.get("lon"))] if isinstance(g, list) else None
                members.append({"type": m.get("type"), "ref": m.get("ref"), "role": m.get("role", ""), "xy": xy if xy and len(xy) >= 2 else None,
                                "point": projection.forward(m["lat"], m["lon"]) if _finite_ll(m.get("lat"), m.get("lon")) else None})
            relations.append({"id": eid, "tags": dict(tags), "members": members})
    return {"projection": projection, "ways": ways, "nodes": nodes, "relations": relations, "skipped": dict(skipped)}


def _length(xy: Sequence[Sequence[float]]) -> float:
    return math.fsum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(xy, xy[1:]))


# ------------------------------------------------------------------------------------------------ merge, clip
Box = tuple[float, float, float, float]  # x0, y0, x1, y1 [m]


def merge_overpass(docs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Union of Overpass documents by ``(type, id)`` (first occurrence wins); the newest ``timestamp_osm_base`` is kept."""
    seen: set[tuple[Any, Any]] = set()
    elements: list[Any] = []
    stamps: list[str] = []
    for d in docs:
        if not isinstance(d, Mapping) or not isinstance(d.get("elements"), list):
            raise ValueError("not an Overpass JSON document (missing 'elements' list)")
        stamp = (d.get("osm3s") or {}).get("timestamp_osm_base") if isinstance(d.get("osm3s"), Mapping) else None
        if isinstance(stamp, str):
            stamps.append(stamp)
        for e in d["elements"]:
            key = (e.get("type"), e.get("id")) if isinstance(e, Mapping) else (None, id(e))
            if key in seen:
                continue
            seen.add(key)
            elements.append(e)
    out: dict[str, Any] = {"elements": elements}
    if stamps:
        out["osm3s"] = {"timestamp_osm_base": max(stamps)}
    return out


def _clip_segment(a: Sequence[float], b: Sequence[float], box: Box) -> tuple[float, float] | None:
    """Liang-Barsky: parameters ``(t0, t1)`` of the part of segment a->b inside ``box``, or ``None``."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, a[0] - box[0]), (dx, box[2] - a[0]), (-dy, a[1] - box[1]), (dy, box[3] - a[1])):
        if p == 0.0:
            if q < 0.0:
                return None
            continue
        r = q / p
        if p < 0.0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
        if t0 > t1:
            return None
    return t0, t1


def _clip_way(xy: Sequence[Sequence[float]], ids: Sequence[Any], box: Box) -> list[tuple[list[tuple[float, float]], list[Any]]]:
    """Split a polyline into its runs inside ``box``.  Points created on the boundary get node id ``None``."""
    runs: list[tuple[list[tuple[float, float]], list[Any]]] = []
    cur: list[tuple[float, float]] = []
    cur_ids: list[Any] = []

    def flush() -> None:
        nonlocal cur, cur_ids
        if len(cur) > 1:
            runs.append((cur, cur_ids))
        cur, cur_ids = [], []

    for i in range(len(xy) - 1):
        a, b = xy[i], xy[i + 1]
        r = _clip_segment(a, b, box)
        if r is None:
            flush()
            continue
        t0, t1 = r
        p0 = tuple(a) if t0 == 0.0 else (a[0] + t0 * (b[0] - a[0]), a[1] + t0 * (b[1] - a[1]))
        p1 = tuple(b) if t1 == 1.0 else (a[0] + t1 * (b[0] - a[0]), a[1] + t1 * (b[1] - a[1]))
        if not cur or t0 > 0.0:
            flush()
            cur, cur_ids = [p0], [ids[i] if t0 == 0.0 else None]
        cur.append(p1)
        cur_ids.append(ids[i + 1] if t1 == 1.0 else None)
        if t1 < 1.0:
            flush()
    flush()
    return runs


def _clip_ring(ring: Sequence[Sequence[float]], box: Box) -> list[tuple[float, float]]:
    """Sutherland-Hodgman clip of a polygon (no closing duplicate) to ``box``."""
    out: list[tuple[float, float]] = [(p[0], p[1]) for p in ring]
    for axis, value, sign in ((0, box[0], 1.0), (0, box[2], -1.0), (1, box[1], 1.0), (1, box[3], -1.0)):
        inp, out = out, []
        for i, a in enumerate(inp):
            c = inp[(i + 1) % len(inp)]
            da, dc = sign * (a[axis] - value), sign * (c[axis] - value)
            if da >= 0:
                out.append(a)
            if (da >= 0) != (dc >= 0):
                t = da / (da - dc)
                out.append((a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t))
        if not out:
            break
    return out


def _ring_area(ring: Sequence[Sequence[float]]) -> float:
    return 0.5 * abs(math.fsum(a[0] * c[1] - c[0] * a[1] for a, c in zip(ring, list(ring[1:]) + [ring[0]])))


def _in_ring(p: Sequence[float], ring: Sequence[Sequence[float]]) -> bool:
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        a, b = ring[i], ring[j]
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]:
            inside = not inside
        j = i
    return inside


# ------------------------------------------------------------------------------------------------------ roads
def _first_int(value: Any) -> int | None:
    m = re.search(r"\d+", str(value))
    return int(m.group()) if m else None


def _parse_speed_mps(value: Any) -> float | None:
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(km/h|kmh|mph)?\s*", str(value))
    if not m:
        return None
    v = float(m.group(1)) * (1.609344 if m.group(2) == "mph" else 1.0)
    return v / 3.6 if v > 0 else None


def road_class_params(highway: str, tags: Mapping[str, Any] | None = None, *, oneway: bool = True) -> dict[str, Any]:
    """Per-direction lanes, free speed [m/s], capacity [PCU/h/lane], jam density [PCU/km/lane] with the source of each value."""
    if highway not in ROAD_CLASSES:
        raise ValueError(f"unsupported highway class {highway!r}")
    tags = tags or {}
    lanes_d, vf_kmh, cap, rj = ROAD_CLASSES[highway]
    lanes, lsrc = lanes_d, "class-default"
    tot = _first_int(tags.get("lanes")) if "lanes" in tags else None
    if tot is not None and tot >= 1:
        lanes, lsrc = (tot if oneway else max(1, int(round(tot / 2.0)))), "tag:lanes"
    spd, ssrc = vf_kmh / 3.6, "class-default"
    if "maxspeed" in tags:
        v = _parse_speed_mps(tags["maxspeed"])
        if v is not None:
            spd, ssrc = v, "tag:maxspeed"
    return {"lanes": lanes, "lanes_source": lsrc, "free_speed_mps": spd, "speed_source": ssrc,
            "capacity_pcu_per_hour_per_lane": cap, "jam_density_pcu_per_km_per_lane": rj}


def _direction(tags: Mapping[str, Any], highway: str) -> str:
    ow = str(tags.get("oneway", "")).lower()
    if ow in ("yes", "true", "1"):
        return "forward"
    if ow == "-1":
        return "reverse"
    if ow in ("no", "false", "0"):
        return "both"
    if str(tags.get("junction", "")).lower() == "roundabout" or highway in _ONEWAY_BY_DEFAULT:
        return "forward"
    return "both"


def _scc_largest(n: int, edges: Iterable[tuple[int, int]]) -> set[int]:
    """Largest strongly connected component (iterative Tarjan); returns node indices."""
    adj: list[list[int]] = [[] for _ in range(n)]
    for a, b in edges:
        adj[a].append(b)
    index = [-1] * n
    low = [0] * n
    on = [False] * n
    stack: list[int] = []
    best: list[int] = []
    counter = 0
    for root in range(n):
        if index[root] != -1:
            continue
        work = [(root, 0)]
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on[root] = True
        while work:
            v, i = work[-1]
            if i < len(adj[v]):
                work[-1] = (v, i + 1)
                w = adj[v][i]
                if index[w] == -1:
                    index[w] = low[w] = counter
                    counter += 1
                    stack.append(w)
                    on[w] = True
                    work.append((w, 0))
                elif on[w]:
                    low[v] = min(low[v], index[w])
            else:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[v])
                if low[v] == index[v]:
                    comp = []
                    while True:
                        w = stack.pop()
                        on[w] = False
                        comp.append(w)
                        if w == v:
                            break
                    if len(comp) > len(best):
                        best = comp
    return set(best)


def build_road_graph(raw: Mapping[str, Any], *, dt_s: float = 5.0, keep_largest_scc: bool = True, clip_box: Box | None = None) -> dict[str, Any]:
    """Directed link graph from the parsed ways.

    Key nodes = way ends, nodes shared by two ways (or visited twice) and ``highway=traffic_signals`` nodes.  Ways without node ids
    (no ``nodes`` list) are keyed by rounded coordinates (1 cm).  Links shorter than ``v_f dt`` (cannot hold one CFL-feasible cell) are
    contracted into their end nodes; links that become self-loops are dropped; both counts and lengths are reported.
    With ``clip_box`` every way is first cut to the box (a way leaving and re-entering gives several pieces).
    """
    if dt_s <= 0 or not math.isfinite(dt_s):
        raise ValueError("dt_s must be positive")
    way_items: list[tuple[int, str, Mapping[str, Any]]] = []
    for wid, w in raw["ways"].items():
        if w["tags"].get("highway") not in ROAD_CLASSES:
            continue
        if clip_box is None:
            way_items.append((wid, f"{wid}", w))
        else:
            for k, (xy, ids) in enumerate(_clip_way(w["xy"], w["nodes"], clip_box)):
                way_items.append((wid, f"{wid}" if k == 0 else f"{wid}.{k}", {"tags": w["tags"], "xy": xy, "nodes": ids}))

    def key(w: Mapping[str, Any], i: int) -> Any:
        nid = w["nodes"][i]
        return nid if nid is not None else (round(w["xy"][i][0], 2), round(w["xy"][i][1], 2))

    use: dict[Any, int] = defaultdict(int)
    for _, _, w in way_items:
        seen_here: set[Any] = set()
        for i in range(len(w["xy"])):
            k = key(w, i)
            use[k] += 1 if k not in seen_here else 2
            seen_here.add(k)
    signals = {nid for nid, n in raw["nodes"].items() if n["tags"].get("highway") == "traffic_signals"}

    node_xy: dict[Any, tuple[float, float]] = {}
    links: list[dict[str, Any]] = []
    for wid, tag, w in way_items:
        hw = w["tags"]["highway"]
        direction = _direction(w["tags"], hw)
        n = len(w["xy"])
        cuts = [0] + [i for i in range(1, n - 1) if use[key(w, i)] >= 2 or key(w, i) in signals] + [n - 1]
        for seg, (a, b) in enumerate(zip(cuts, cuts[1:])):
            xy = w["xy"][a : b + 1]
            length = _length(xy)
            if length <= 0.0:
                continue
            ka, kb = key(w, a), key(w, b)
            node_xy.setdefault(ka, w["xy"][a])
            node_xy.setdefault(kb, w["xy"][b])
            for d in ("forward", "reverse"):
                if direction not in (d, "both"):
                    continue
                oneway = direction != "both"
                p = road_class_params(hw, w["tags"], oneway=oneway)
                if d == "forward":
                    f, t, geom, lanes_tag = ka, kb, xy, "lanes:forward"
                else:
                    f, t, geom, lanes_tag = kb, ka, xy[::-1], "lanes:backward"
                if lanes_tag in w["tags"] and _first_int(w["tags"][lanes_tag]):
                    p["lanes"], p["lanes_source"] = max(1, _first_int(w["tags"][lanes_tag]) or 1), f"tag:{lanes_tag}"
                extra = {"bridge": True} if w["tags"].get("bridge") not in (None, "no") else {}
                links.append({**extra, "id": f"w{tag}_{seg}{'f' if d == 'forward' else 'r'}", "from_key": f, "to_key": t, "geometry": [list(q) for q in geom],
                              "length_m": length, "highway": hw, "name": str(w["tags"].get("name", "")), "osm_way": wid,
                              "lanes": p["lanes"], "lanes_source": p["lanes_source"], "free_speed_mps": p["free_speed_mps"], "speed_source": p["speed_source"],
                              "capacity_pcu_per_hour_per_lane": p["capacity_pcu_per_hour_per_lane"],
                              "jam_density_pcu_per_km_per_lane": p["jam_density_pcu_per_km_per_lane"]})
    sig_keys = {k for k in node_xy if isinstance(k, int) and k in signals}

    # ---- contract links that cannot host one CFL-feasible cell -------------------------------------------------------
    parent: dict[Any, Any] = {k: k for k in node_xy}

    def find(x: Any) -> Any:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    contracted = 0
    contracted_len = 0.0
    for l in sorted(links, key=lambda l: l["length_m"]):
        if l["length_m"] < l["free_speed_mps"] * dt_s:
            ra, rb = find(l["from_key"]), find(l["to_key"])
            if ra != rb:
                parent[rb] = ra
            contracted += 1
            contracted_len += l["length_m"]
    kept = []
    selfloops = 0
    for l in links:
        a, b = find(l["from_key"]), find(l["to_key"])
        if l["length_m"] < l["free_speed_mps"] * dt_s:
            continue
        if a == b:
            selfloops += 1
            continue
        kept.append({**l, "from_key": a, "to_key": b})
    groups: dict[Any, list[Any]] = defaultdict(list)
    for k in node_xy:
        groups[find(k)].append(k)
    members = {r: ks for r, ks in groups.items()}

    # ---- largest strongly connected component --------------------------------------------------------------------------
    used = sorted({l["from_key"] for l in kept} | {l["to_key"] for l in kept}, key=repr)
    idx = {k: i for i, k in enumerate(used)}
    dropped_scc = 0
    if keep_largest_scc and kept:
        keep_nodes = _scc_largest(len(used), [(idx[l["from_key"]], idx[l["to_key"]]) for l in kept])
        before = len(kept)
        kept = [l for l in kept if idx[l["from_key"]] in keep_nodes and idx[l["to_key"]] in keep_nodes]
        dropped_scc = before - len(kept)
        used = [k for k in used if idx[k] in keep_nodes]

    names = {k: f"n{k}" if isinstance(k, int) else f"n{i}" for i, k in enumerate(used)}
    if len(set(names.values())) != len(names):  # coordinate keys can collide with int keys only through the enumerate fallback
        names = {k: f"n{i}" for i, k in enumerate(used)}
    out_nodes = []
    for k in used:
        ms = members[k]
        x = math.fsum(node_xy[m][0] for m in ms) / len(ms)
        y = math.fsum(node_xy[m][1] for m in ms) / len(ms)
        out_nodes.append({"id": names[k], "xy": [x, y], "control": "signal" if any(m in sig_keys for m in ms) else "none"})
    out_links = []
    for l in kept:
        out_links.append({**{k: v for k, v in l.items() if k not in ("from_key", "to_key")}, "from_node": names[l["from_key"]], "to_node": names[l["to_key"]]})
    return {"nodes": out_nodes, "links": out_links,
            "report": {"links_before_simplification": len(links), "contracted_short_links": contracted, "contracted_length_m": contracted_len,
                       "dropped_self_loops": selfloops, "dropped_outside_largest_scc": dropped_scc, "dt_s": dt_s,
                       "contraction_rule": "link shorter than free_speed_mps*dt_s (one cell would violate CFL)"}}


# ------------------------------------------------------------------------------------------------ signal plans
def _approach_axis(link: Mapping[str, Any]) -> float:
    """Axis angle (mod pi) of the last non-degenerate segment of the link geometry, i.e. the direction in which it enters its end node."""
    g = link["geometry"]
    for a, b in zip(reversed(g[:-1]), reversed(g[1:])):
        if math.hypot(b[0] - a[0], b[1] - a[1]) >= 1.0:
            return math.atan2(b[1] - a[1], b[0] - a[0]) % math.pi
    return 0.0


def signal_plans(roads: Mapping[str, Any], *, cycle_s: float = 90.0, lost_s: float = 3.0) -> dict[str, dict[str, Any]]:
    """Default fixed-time plans (label U) for every node with ``control == "signal"``: two phases A/B, ``cycle_s`` long, ``lost_s`` all-red
    after each phase, green ``g = (cycle_s - 2 lost_s) / 2`` each.  Approaches whose axis (mod 180 deg) is within 45 deg of the first
    approach's axis form phase A, the rest phase B; a node with one axis only gets a continuous window (gamma = 1: no control effect).
    OSM has no timing data, so these plans are labelled as defaults, never as observed Hanoi signal timing."""
    if not (cycle_s > 0 and lost_s >= 0 and cycle_s > 2 * lost_s + 1.0):
        raise ValueError("need cycle_s > 2*lost_s + 1")
    g = (cycle_s - 2.0 * lost_s) / 2.0
    incoming: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for l in roads["links"]:
        incoming[l["to_node"]].append(l)
    out: dict[str, dict[str, Any]] = {}
    for n in roads["nodes"]:
        if n.get("control") != "signal":
            continue
        ls = sorted(incoming.get(n["id"], []), key=lambda l: l["id"])
        if not ls:
            continue
        ref = _approach_axis(ls[0])
        phase = {}
        for l in ls:
            d = abs(_approach_axis(l) - ref)
            phase[l["id"]] = "A" if min(d, math.pi - d) < math.pi / 4.0 else "B"
        two = "B" in phase.values()
        wa = [[0.0, g if two else cycle_s]]
        wb = [[g + lost_s, 2.0 * g + lost_s]]
        out[n["id"]] = {"cycle_s": float(cycle_s), "windows": {lid: (wa if ph == "A" else wb) for lid, ph in phase.items()}, "phases": phase,
                        "source": "default two-phase fixed-time plan (label U); OSM carries no signal timing"}
    return out


def ctm_inputs(roads: Mapping[str, Any], plans: Mapping[str, Any] | None = None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """``(links, nodes)`` for :class:`network_ctm.CtmNetwork`: signalised nodes carry their plan; a signal node that has no plan
    (no incoming links) is demoted to ``none`` and the demotion is the caller's to see in the returned node's ``control``."""
    plans = plans if plans is not None else signal_plans(roads)
    nodes = []
    for n in roads["nodes"]:
        d: dict[str, Any] = {"id": n["id"], "control": n.get("control", "none")}
        if d["control"] == "signal":
            if n["id"] in plans:
                d["signal"] = {"cycle_s": plans[n["id"]]["cycle_s"], "windows": plans[n["id"]]["windows"]}
            else:
                d["control"] = "none"
        nodes.append(d)
    return [dict(l) for l in roads["links"]], nodes


# --------------------------------------------------------------------------------------------------- buildings
def _assumed_floors(wid: int) -> int:
    """A storey count drawn from ``_ASSUMED_FLOORS`` by a hash of the OSM id: the same building always gets the same value."""
    u = ((int(wid) * 2654435761) & 0xFFFFFFFF) / 2**32
    acc = 0.0
    for floors, share in _ASSUMED_FLOORS:
        acc += share
        if u < acc:
            return floors
    return _ASSUMED_FLOORS[-1][0]


def extract_buildings(raw: Mapping[str, Any], *, max_buildings: int | None = None, clip_box: Box | None = None, assume_floors: bool = False) -> list[dict[str, Any]]:
    """Footprints (closed ways with ``building``): ``height_m`` from ``height``, else ``building:levels`` x 3.2 m, else the class default
    (or, with ``assume_floors``, an assumed 2-5 storeys for untagged ``yes`` / ``house`` / ``residential`` footprints);
    the source is recorded in ``height_source``.  With ``clip_box`` only footprints whose centroid lies inside are kept."""
    out: list[dict[str, Any]] = []
    for wid, w in sorted(raw["ways"].items()):
        b = w["tags"].get("building")
        if not b:
            continue
        xy = w["xy"]
        if len(xy) < 4 or math.hypot(xy[0][0] - xy[-1][0], xy[0][1] - xy[-1][1]) > 0.5:
            continue
        poly = [list(p) for p in xy[:-1]]
        area = _ring_area(poly)
        if area < 1.0:
            continue
        if clip_box is not None:
            cx, cy = math.fsum(p[0] for p in poly) / len(poly), math.fsum(p[1] for p in poly) / len(poly)
            if not (clip_box[0] <= cx <= clip_box[2] and clip_box[1] <= cy <= clip_box[3]):
                continue
        h, src = None, ""
        if "height" in w["tags"]:
            m = re.match(r"\s*(\d+(?:\.\d+)?)", str(w["tags"]["height"]))
            if m and float(m.group(1)) > 0:
                h, src = float(m.group(1)), "tag:height"
        if h is None and "building:levels" in w["tags"]:
            lv = _first_int(w["tags"]["building:levels"])
            if lv and lv > 0:
                h, src = lv * _FLOOR_HEIGHT_M, "tag:building:levels"
        if h is None and assume_floors and str(b) in ("yes", "house", "residential"):
            h, src = _assumed_floors(wid) * _FLOOR_HEIGHT_M, "assumed:2-5-floors"
        if h is None:
            h, src = _BUILDING_DEFAULT_HEIGHT_M.get(str(b), _BUILDING_DEFAULT_HEIGHT_M["yes"]), "class-default"
        out.append({"id": wid, "xy": poly, "height_m": h, "height_source": src, "building": str(b), "area_m2": area, "name": str(w["tags"].get("name", ""))})
        if max_buildings is not None and len(out) >= max_buildings:
            break
    return out


# ------------------------------------------------------------------------------------------------------- water
def _water_kind(tags: Mapping[str, Any]) -> str:
    w = str(tags.get("water", "")).lower()
    if w in _WATER_KINDS:
        return w
    if tags.get("waterway") == "riverbank":
        return "river"
    if tags.get("landuse") == "reservoir":
        return "reservoir"
    name = unicodedata.normalize("NFC", str(tags.get("name", "")))
    if re.search(r"(?i)\bsông\b|\briver\b", name):
        return "river"
    if re.search(r"(?i)\bhồ\b|\blake\b", name):
        return "lake"
    return "water"


def _decorative_water(tags: Mapping[str, Any]) -> bool:
    return tags.get("amenity") == "fountain" or str(tags.get("water", "")) in ("fountain", "swimming_pool") or "fountain" in tags


def _is_water_area(tags: Mapping[str, Any]) -> bool:
    return (tags.get("natural") == "water" or tags.get("waterway") == "riverbank" or tags.get("landuse") == "reservoir") and not _decorative_water(tags)


def _assemble_rings(segments: Sequence[Sequence[Sequence[float]]], tol_m: float = 0.5) -> tuple[list[list[tuple[float, float]]], int]:
    """Join open polylines end to end into closed rings; returns ``(rings without the closing duplicate, number of unclosed chains)``."""
    def same(a: Sequence[float], b: Sequence[float]) -> bool:
        return math.hypot(a[0] - b[0], a[1] - b[1]) <= tol_m

    rest = [[(p[0], p[1]) for p in seg] for seg in segments if len(seg) >= 2]
    rings: list[list[tuple[float, float]]] = []
    unclosed = 0
    while rest:
        ring = rest.pop(0)
        grown = True
        while grown and not (len(ring) >= 4 and same(ring[0], ring[-1])):
            grown = False
            for i, seg in enumerate(rest):
                if same(ring[-1], seg[0]):
                    ring = ring + seg[1:]
                elif same(ring[-1], seg[-1]):
                    ring = ring + seg[::-1][1:]
                elif same(ring[0], seg[-1]):
                    ring = seg[:-1] + ring
                elif same(ring[0], seg[0]):
                    ring = seg[::-1][:-1] + ring
                else:
                    continue
                rest.pop(i)
                grown = True
                break
        if len(ring) >= 4 and same(ring[0], ring[-1]):
            rings.append(ring[:-1])
        else:
            unclosed += 1
    return rings, unclosed


def extract_water(raw: Mapping[str, Any], *, clip_box: Box | None = None, report: dict[str, int] | None = None) -> dict[str, list[Any]]:
    """Water polygons (closed ways and ``multipolygon`` relations; inner rings become ``holes``, i.e. islands) and waterway lines.

    Every area has a ``kind`` (river / lake / pond / basin / ... / water).  Decorative water (fountains, pools) is left out.  Unclosed
    relation chains are counted in ``report``, never closed by guessing.  With ``clip_box`` polygons and lines are cut to the box.
    """
    report = report if report is not None else {}
    areas: list[dict[str, Any]] = []
    lines: list[dict[str, Any]] = []

    def add(oid: int, outer: list[tuple[float, float]], holes: list[list[tuple[float, float]]], tags: Mapping[str, Any]) -> None:
        if clip_box is not None:
            outer = _clip_ring(outer, clip_box)
            holes = [h for h in (_clip_ring(h, clip_box) for h in holes) if len(h) >= 3 and _ring_area(h) >= 1.0]
        if len(outer) < 3 or _ring_area(outer) < 1.0:
            return
        areas.append({"id": oid, "xy": [list(p) for p in outer], "holes": [[list(p) for p in h] for h in holes],
                      "name": str(tags.get("name", "")), "kind": _water_kind(tags)})

    for r in sorted(raw["relations"], key=lambda r: r["id"]):
        t = r["tags"]
        if t.get("type") != "multipolygon" or not _is_water_area(t):
            continue
        ways = [m for m in r["members"] if m["type"] == "way" and m["xy"]]
        outers, bad_o = _assemble_rings([m["xy"] for m in ways if m["role"] in ("outer", "")])
        inners, bad_i = _assemble_rings([m["xy"] for m in ways if m["role"] == "inner"])
        if bad_o + bad_i:
            report["unclosed-water-chains"] = report.get("unclosed-water-chains", 0) + bad_o + bad_i
        for k, outer in enumerate(outers):
            add(r["id"] * 100 + k, outer, [h for h in inners if _in_ring(h[0], outer)], t)

    for wid, w in sorted(raw["ways"].items()):
        t = w["tags"]
        xy = w["xy"]
        closed = len(xy) >= 4 and math.hypot(xy[0][0] - xy[-1][0], xy[0][1] - xy[-1][1]) < 0.5
        if _is_water_area(t) and closed:
            add(wid, [(p[0], p[1]) for p in xy[:-1]], [], t)
        elif t.get("waterway") in ("river", "canal", "stream"):
            parts = [list(xy)] if clip_box is None else [part for part, _ in _clip_way(xy, [None] * len(xy), clip_box)]
            for k, part in enumerate(parts):
                lines.append({"id": wid if k == 0 else wid * 100 + k, "xy": [list(p) for p in part], "name": str(t.get("name", "")), "kind": t["waterway"]})
    return {"areas": areas, "lines": lines}


# ------------------------------------------------------------------------------------------------ bridges, paths
def extract_bridges(raw: Mapping[str, Any], *, clip_box: Box | None = None) -> list[dict[str, Any]]:
    """Road and foot bridges (``bridge`` tag) as polylines, for the viewer to draw above the water."""
    out: list[dict[str, Any]] = []
    for wid, w in sorted(raw["ways"].items()):
        t = w["tags"]
        hw = t.get("highway")
        if t.get("bridge") in (None, "no") or not hw:
            continue
        kind = "road" if hw in ROAD_CLASSES else "foot"
        parts = [list(w["xy"])] if clip_box is None else [part for part, _ in _clip_way(w["xy"], [None] * len(w["xy"]), clip_box)]
        for k, part in enumerate(parts):
            out.append({"id": wid if k == 0 else wid * 100 + k, "xy": [list(p) for p in part], "name": str(t.get("name", "")), "kind": kind, "highway": str(hw)})
    return out


def extract_streets(raw: Mapping[str, Any], *, clip_box: Box | None = None) -> list[dict[str, Any]]:
    """Road ways as mapped (``lanes`` per direction, ``oneway``), so the picture keeps streets whose short links were merged in the graph.
    One-way geometry is oriented in the direction of travel."""
    out: list[dict[str, Any]] = []
    for wid, w in sorted(raw["ways"].items()):
        t = w["tags"]
        hw = t.get("highway")
        if hw not in ROAD_CLASSES or t.get("tunnel") not in (None, "no"):
            continue
        direction = _direction(t, hw)
        oneway = direction != "both"
        lanes = road_class_params(hw, t, oneway=oneway)["lanes"]
        xy = list(w["xy"])[::-1] if direction == "reverse" else list(w["xy"])
        parts = [xy] if clip_box is None else [part for part, _ in _clip_way(xy, [None] * len(xy), clip_box)]
        for k, part in enumerate(parts):
            out.append({"id": wid if k == 0 else wid * 100 + k, "xy": [list(p) for p in part], "lanes": lanes, "oneway": oneway, "highway": str(hw),
                        "name": str(t.get("name", "")), "bridge": t.get("bridge") not in (None, "no")})
    return out


def extract_paths(raw: Mapping[str, Any], *, clip_box: Box | None = None) -> list[dict[str, Any]]:
    """Footways, paths, steps and service alleys: drawn by the viewer, not part of the traffic graph."""
    out: list[dict[str, Any]] = []
    for wid, w in sorted(raw["ways"].items()):
        t = w["tags"]
        hw = t.get("highway")
        if hw not in _PATH_CLASSES or t.get("bridge") not in (None, "no") or t.get("tunnel") not in (None, "no"):
            continue
        parts = [list(w["xy"])] if clip_box is None else [part for part, _ in _clip_way(w["xy"], [None] * len(w["xy"]), clip_box)]
        for k, part in enumerate(parts):
            out.append({"id": wid if k == 0 else wid * 100 + k, "xy": [list(p) for p in part], "kind": str(hw)})
    return out


# -------------------------------------------------------------------------------------------------------- metro
def _chain(polys: list[list[tuple[float, float]]], tol_m: float = 40.0) -> tuple[list[tuple[float, float]], int]:
    """Join polylines end-to-end (greedy nearest end); returns the chain and the number of gaps > tol that were bridged/skipped."""
    if not polys:
        return [], 0
    rest = [list(p) for p in polys[1:]]
    chain = list(polys[0])
    gaps = 0
    while rest:
        end, start = chain[-1], chain[0]
        best = None
        for i, p in enumerate(rest):
            for rev in (False, True):
                q = p[::-1] if rev else p
                d_tail, d_head = math.hypot(q[0][0] - end[0], q[0][1] - end[1]), math.hypot(q[-1][0] - start[0], q[-1][1] - start[1])
                for cand, where in ((d_tail, "tail"), (d_head, "head")):
                    if best is None or cand < best[0]:
                        best = (cand, i, q, where)
        d, i, q, where = best  # type: ignore[misc]
        if d > tol_m:
            gaps += 1
            rest.pop(i)
            continue
        chain = chain + q if where == "tail" else q + chain
        rest.pop(i)
    return chain, gaps


def _project_s(poly: Sequence[Sequence[float]], pt: Sequence[float]) -> tuple[float, float]:
    """Arc length of the closest point of ``poly`` to ``pt`` and the distance to it."""
    best = (math.inf, 0.0)
    acc = 0.0
    for a, b in zip(poly, poly[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        seg = math.hypot(dx, dy)
        if seg == 0.0:
            continue
        u = max(0.0, min(1.0, ((pt[0] - a[0]) * dx + (pt[1] - a[1]) * dy) / (seg * seg)))
        d = math.hypot(pt[0] - (a[0] + u * dx), pt[1] - (a[1] + u * dy))
        if d < best[0]:
            best = (d, acc + u * seg)
        acc += seg
    return best[1], best[0]


def extract_metro(raw: Mapping[str, Any], *, station_snap_m: float = 80.0) -> list[dict[str, Any]]:
    """Metro / light-rail lines.  Relations (``route=subway|light_rail``) are used first; without them ways are grouped by ``ref`` / ``name``.

    Each line: ``{"id", "name", "ref", "colour", "polyline", "length_m", "stations": [{"name", "xy", "s_m", "snap_m"}], "profile": [(s0, s1, mode)]}``
    with ``mode`` in ``at-grade | elevated | underground``.  Stations farther than ``station_snap_m`` from the line are rejected.
    """
    ways = raw["ways"]
    station_nodes = [(nid, n) for nid, n in raw["nodes"].items() if n["tags"].get("railway") == "station" or n["tags"].get("station") in _METRO_ROUTES]
    groups: dict[str, dict[str, Any]] = {}
    for r in raw["relations"]:
        t = r["tags"]
        if t.get("route") not in _METRO_ROUTES:
            continue
        if {str(t.get("railway")), str(t.get("state")), str(t.get("construction:route")), str(t.get("proposed:route"))} & _NOT_OPERATING:
            continue  # not built yet (or closed): never run trains on it
        polys = [m["xy"] for m in r["members"] if m["type"] == "way" and m["xy"] and m["role"] in ("", "forward", "backward")]
        refs = [m["ref"] for m in r["members"] if m["type"] == "way" and m["xy"] and m["role"] in ("", "forward", "backward")]
        key = str(r["tags"].get("ref") or r["tags"].get("name") or r["id"])
        g = groups.setdefault(key, {"polys": [], "way_ids": [], "tags": r["tags"], "stops": []})
        g["polys"] += polys
        g["way_ids"] += [x for x in refs if isinstance(x, int)]
        g["stops"] += [m["point"] for m in r["members"] if m["type"] == "node" and m["point"] and m["role"].startswith("stop")]
    if not groups:
        for wid, w in sorted(ways.items()):
            if w["tags"].get("railway") in _METRO_ROUTES:
                key = str(w["tags"].get("ref") or w["tags"].get("name") or w["tags"].get("railway"))
                g = groups.setdefault(key, {"polys": [], "way_ids": [], "tags": w["tags"], "stops": []})
                g["polys"].append(w["xy"])
                g["way_ids"].append(wid)
    lines = []
    for key, g in sorted(groups.items()):
        poly, gaps = _chain([list(p) for p in g["polys"]])
        if len(poly) < 2:
            continue
        total = _length(poly)
        stations = []
        seen_names: set[str] = set()
        for nid, n in sorted(station_nodes):
            s, d = _project_s(poly, n["xy"])
            nm = str(n["tags"].get("name", nid))
            if d <= station_snap_m and nm not in seen_names:
                seen_names.add(nm)
                stations.append({"id": nid, "name": nm, "xy": list(n["xy"]), "s_m": s, "snap_m": d})
        stations.sort(key=lambda st: st["s_m"])
        profile: list[list[Any]] = []
        for wid in g["way_ids"]:
            w = ways.get(wid)
            if not w:
                continue
            t = w["tags"]
            layer = _first_int(t.get("layer", 0)) or 0
            neg = str(t.get("layer", "")).startswith("-")
            mode = "underground" if (t.get("tunnel") in ("yes", "building_passage") or (neg and layer > 0)) else "elevated" if (t.get("bridge") in ("yes", "viaduct") or layer > 0) else "at-grade"
            s0, d0 = _project_s(poly, w["xy"][0])
            s1, d1 = _project_s(poly, w["xy"][-1])
            if max(d0, d1) > 5.0:  # a way that was skipped while chaining (gap) is not on the chain: no profile entry
                continue
            profile.append([min(s0, s1), max(s0, s1), mode])
        profile.sort()
        lines.append({"id": key, "name": str(g["tags"].get("name", key)), "ref": str(g["tags"].get("ref", "")), "colour": str(g["tags"].get("colour", "")),
                      "polyline": [list(p) for p in poly], "length_m": total, "stations": stations, "profile": profile, "chain_gaps": gaps})
    return lines


# ------------------------------------------------------------------------------------------------------ bundle
def _rounded(obj: Any, digits: int) -> Any:
    if isinstance(obj, float):
        return round(obj, digits)
    if isinstance(obj, dict):
        return {k: _rounded(v, digits) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_rounded(v, digits) for v in obj]
    return obj


def build_city(data: Mapping[str, Any], *, bbox: Sequence[float] | None = None, dt_s: float = 5.0, max_buildings: int | None = None, source: str = "overpass-api",
               clip: bool = False, assume_floors: bool = False, digits: int | None = None) -> dict[str, Any]:
    """One JSON-serialisable bundle: projection, road graph, metro, buildings, water, and an audit of what was skipped/simplified.

    ``clip`` cuts roads, buildings and water to ``bbox`` and makes the bbox the model extent.  ``assume_floors`` gives untagged houses an
    assumed height (see ``extract_buildings``).  ``digits`` rounds every coordinate / number to that many decimals to shrink the file.
    """
    raw = parse_overpass(data, bbox=bbox)
    box: Box | None = None
    if clip:
        if bbox is None:
            raise ValueError("clip needs a bbox (south, west, north, east)")
        x0, y0 = raw["projection"].forward(bbox[0], bbox[1])
        x1, y1 = raw["projection"].forward(bbox[2], bbox[3])
        box = (x0, y0, x1, y1)
    roads = build_road_graph(raw, dt_s=dt_s, clip_box=box)
    roads["signal_plans"] = signal_plans(roads)
    metro = extract_metro(raw)
    buildings = extract_buildings(raw, max_buildings=max_buildings, clip_box=box, assume_floors=assume_floors)
    water_report: dict[str, int] = {}
    water = extract_water(raw, clip_box=box, report=water_report)
    bridges = extract_bridges(raw, clip_box=box)
    paths = extract_paths(raw, clip_box=box)
    streets = extract_streets(raw, clip_box=box)
    if box is not None:
        extent = list(box)
    else:
        xs = [n["xy"][0] for n in roads["nodes"]] or [0.0]
        ys = [n["xy"][1] for n in roads["nodes"]] or [0.0]
        extent = [min(xs), min(ys), max(xs), max(ys)]
    height_sources: dict[str, int] = defaultdict(int)
    for b in buildings:
        height_sources[b["height_source"]] += 1
    meta: dict[str, Any] = {
        "skipped_elements": {**raw["skipped"], **water_report},
        "simplifications": roads["report"],
        "counts": {"nodes": len(roads["nodes"]), "links": len(roads["links"]), "signals": len(roads["signal_plans"]), "metro_lines": len(metro), "buildings": len(buildings),
                   "water_areas": len(water["areas"]), "water_lines": len(water["lines"]), "bridges": len(bridges), "paths": len(paths), "streets": len(streets)},
        "height_sources": dict(sorted(height_sources.items())),
        "defaults": "lanes/speed/capacity/jam density/building heights not given by tags come from the named class tables (label U); see *_source fields",
    }
    stamp = (data.get("osm3s") or {}).get("timestamp_osm_base") if isinstance(data.get("osm3s"), Mapping) else None
    if source.startswith("openstreetmap"):
        meta["attribution"] = OSM_ATTRIBUTION
    if isinstance(stamp, str):
        meta["osm_timestamp"] = stamp
    bundle = {
        "schema": "hanoi-city-bundle/1",
        "source": source,
        "projection": raw["projection"].to_dict(),
        "bbox_ll": list(bbox) if bbox is not None else None,
        "extent_m": extent,
        "roads": roads,
        "metro": metro,
        "buildings": buildings,
        "water": water,
        "bridges": bridges,
        "paths": paths,
        "streets": streets,
        "meta": meta,
    }
    if digits is not None:
        keep = {"projection": bundle["projection"], "bbox_ll": bundle["bbox_ll"]}  # geographic numbers stay exact
        bundle = {**_rounded(bundle, digits), **keep}
    return bundle
