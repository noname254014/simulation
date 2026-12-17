"""SYNTHETIC city in true Overpass-JSON format - fixture for tests, demos and screenshots.  It is NOT Hanoi geography.

DOC-02 §18 forbids presenting a synthetic layout as Hanoi.  This generator exists so that the *same* pipeline
(``hanoi_osm.build_city`` -> city runner -> viewer) can be exercised without Internet access; the output carries
``"synthetic": true`` and ``build_city(..., source="synthetic")`` copies that into the bundle.  With Internet access run
``tools/fetch_hanoi_osm.py`` and the identical pipeline processes real OpenStreetMap data.

Layout (all deterministic from ``seed``): a rectangular street grid (boundary ring secondary, one primary axis in each direction, interior
residential one-way pairs, signals on the primary crossings), a lake in one block, a river band east of the grid, 4x4 building plots per
block (heights from ``building:levels`` / ``height`` tags or class defaults, taller in the centre), and one diagonal metro line that is
elevated in its western half and underground in its eastern half with six stations.
"""

from __future__ import annotations

import math
import random
from typing import Any

from hanoi_osm import LocalProjection

__all__ = ["synthetic_overpass", "SYNTHETIC_LAT0", "SYNTHETIC_LON0"]

SYNTHETIC_LAT0 = 21.0285
SYNTHETIC_LON0 = 105.8542


def synthetic_overpass(*, lat0: float = SYNTHETIC_LAT0, lon0: float = SYNTHETIC_LON0, nx: int = 9, ny: int = 8, spacing_m: float = 250.0, seed: int = 7) -> dict[str, Any]:
    if nx < 4 or ny < 4 or spacing_m < 120.0:
        raise ValueError("need nx, ny >= 4 and spacing_m >= 120")
    proj = LocalProjection(lat0, lon0)
    rng = random.Random(seed)
    elements: list[dict[str, Any]] = []
    next_id = [100000]

    def nid() -> int:
        next_id[0] += 1
        return next_id[0]

    def ll(x: float, y: float) -> dict[str, float]:
        lat, lon = proj.inverse(x, y)
        return {"lat": round(lat, 7), "lon": round(lon, 7)}

    cx, cy = (nx - 1) / 2.0, (ny - 1) / 2.0
    grid: dict[tuple[int, int], tuple[int, float, float]] = {}
    for i in range(nx):
        for j in range(ny):
            jit = 0.0 if i in (0, nx - 1) or j in (0, ny - 1) else rng.uniform(-8.0, 8.0)
            grid[(i, j)] = (nid(), (i - cx) * spacing_m + jit, (j - cy) * spacing_m + (rng.uniform(-8.0, 8.0) if jit else 0.0))
    mid_ci, mid_cj = nx // 2, ny // 2
    signal_nodes: set[int] = set()
    for i in range(nx):
        for j in range(ny):
            if (i == mid_ci and j % 2 == 0) or (j == mid_cj and i % 2 == 0):
                signal_nodes.add(grid[(i, j)][0])

    def make_way(points: list[tuple[int | None, float, float]], tags: dict[str, str]) -> None:
        elements.append({"type": "way", "id": nid(), "nodes": [p[0] if p[0] is not None else nid() for p in points],
                         "geometry": [ll(p[1], p[2]) for p in points], "tags": tags})

    def with_mids(chain: list[tuple[int, float, float]]) -> list[tuple[int | None, float, float]]:
        pts: list[tuple[int | None, float, float]] = []
        for a, b in zip(chain, chain[1:]):
            pts.append(a)
            mx, my = (a[1] + b[1]) / 2.0, (a[2] + b[2]) / 2.0
            dx, dy = b[1] - a[1], b[2] - a[2]
            n = math.hypot(dx, dy) or 1.0
            off = rng.uniform(-5.0, 5.0)
            pts.append((None, mx - dy / n * off, my + dx / n * off))
        pts.append(chain[-1])
        return pts

    for j in range(ny):  # rows
        tags = {"highway": "secondary", "lanes": "4", "name": f"Phố ngang {j} (synthetic)"} if j in (0, ny - 1) else \
            {"highway": "primary", "lanes": "6", "maxspeed": "50", "name": "Trục ngang (synthetic)"} if j == mid_cj else \
            {"highway": "tertiary", "name": f"Phố ngang {j} (synthetic)"} if j % 2 else {"highway": "residential", "name": f"Ngõ ngang {j} (synthetic)"}
        make_way(with_mids([grid[(i, j)] for i in range(nx)]), tags)
    for i in range(nx):  # columns
        chain = [grid[(i, j)] for j in range(ny)]
        if i in (0, nx - 1):
            make_way(with_mids(chain), {"highway": "secondary", "lanes": "4", "name": f"Phố dọc {i} (synthetic)"})
        elif i == mid_ci:
            make_way(with_mids(chain), {"highway": "primary", "lanes": "6", "maxspeed": "50", "name": "Trục dọc (synthetic)"})
        else:
            make_way(with_mids(chain), {"highway": "residential", "oneway": "yes" if i % 2 else "-1", "name": f"Phố một chiều {i} (synthetic)"})
    for node_id in sorted(signal_nodes):
        x, y = next((x, y) for (nid_, x, y) in grid.values() if nid_ == node_id)
        elements.append({"type": "node", "id": node_id, **ll(x, y), "tags": {"highway": "traffic_signals"}})

    # lake in the block right of the centre column, above the primary row
    lcx, lcy = (mid_ci + 0.5 - cx) * spacing_m, (mid_cj + 0.5 - cy) * spacing_m
    lake_block = (mid_ci, mid_cj)
    r = 0.30 * spacing_m
    ring = [(lcx + r * 1.15 * math.cos(a), lcy + r * math.sin(a)) for a in (2 * math.pi * k / 20 for k in range(20))]
    ring.append(ring[0])
    elements.append({"type": "way", "id": nid(), "nodes": [nid() for _ in ring], "geometry": [ll(x, y) for x, y in ring],
                     "tags": {"natural": "water", "water": "lake", "name": "Hồ trung tâm (synthetic)"}})
    # river band east of the grid
    x0, x1 = (nx - 1 - cx) * spacing_m + 380.0, (nx - 1 - cx) * spacing_m + 680.0
    ymin, ymax = (-cy - 1.5) * spacing_m, (ny - 1 - cy + 1.5) * spacing_m
    band = [(x0, ymin), (x1, ymin), (x1, ymax), (x0, ymax), (x0, ymin)]
    elements.append({"type": "way", "id": nid(), "nodes": [nid() for _ in band], "geometry": [ll(x, y) for x, y in band],
                     "tags": {"natural": "water", "waterway": "riverbank", "name": "Sông (synthetic)"}})
    elements.append({"type": "way", "id": nid(), "nodes": [nid(), nid()], "geometry": [ll((x0 + x1) / 2, ymin), ll((x0 + x1) / 2, ymax)],
                     "tags": {"waterway": "river", "name": "Sông (synthetic)"}})

    # buildings: 4x4 plots per block
    for bi in range(nx - 1):
        for bj in range(ny - 1):
            if (bi, bj) == lake_block:
                continue
            ox = (bi + 0.5 - cx) * spacing_m
            oy = (bj + 0.5 - cy) * spacing_m
            plot = (spacing_m - 2 * 22.0 - 3 * 4.0) / 4.0
            dist_c = math.hypot(bi + 0.5 - cx, bj + 0.5 - cy)
            for pi in range(4):
                for pj in range(4):
                    sx = rng.uniform(0.55, 0.95) * plot
                    sy = rng.uniform(0.55, 0.95) * plot
                    px = ox - spacing_m / 2 + 22.0 + pi * (plot + 4.0) + (plot - sx) / 2
                    py = oy - spacing_m / 2 + 22.0 + pj * (plot + 4.0) + (plot - sy) / 2
                    rect = [(px, py), (px + sx, py), (px + sx, py + sy), (px, py + sy), (px, py)]
                    u = rng.random()
                    tags: dict[str, str] = {"building": "residential" if u < 0.5 else "apartments" if u < 0.75 else "commercial" if u < 0.9 else "yes"}
                    if u < 0.45:
                        tags["building:levels"] = str(rng.randint(3, 8) + (int(10 * max(0.0, 2.5 - dist_c)) if dist_c < 2.5 else 0))
                    elif u < 0.6:
                        tags["height"] = f"{rng.uniform(8.0, 40.0):.1f}"
                    elements.append({"type": "way", "id": nid(), "nodes": [nid() for _ in rect], "geometry": [ll(x, y) for x, y in rect], "tags": tags})

    # metro line S1 (synthetic): diagonal across the grid, elevated in the west half, underground in the east half
    span = (nx - 1) * spacing_m / 2.0 + 300.0
    pts = [(-span, -0.55 * span / 2), (-0.35 * span, -0.18 * span / 2), (0.0, 0.0), (0.45 * span, 0.22 * span), (span, 0.6 * span)]
    way_a, way_b = nid(), nid()
    ga = [ll(x, y) for x, y in pts[:3]]
    gb = [ll(x, y) for x, y in pts[2:]]
    elements.append({"type": "way", "id": way_a, "nodes": [nid() for _ in ga], "geometry": ga, "tags": {"railway": "light_rail", "bridge": "yes", "layer": "1", "name": "Tuyến S1 (synthetic)"}})
    elements.append({"type": "way", "id": way_b, "nodes": [nid() for _ in gb], "geometry": gb, "tags": {"railway": "subway", "tunnel": "yes", "layer": "-1", "name": "Tuyến S1 (synthetic)"}})
    total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))

    def at(s: float) -> tuple[float, float]:
        for k in range(len(pts) - 1):
            if s <= cum[k + 1] or k == len(pts) - 2:
                u = (s - cum[k]) / (cum[k + 1] - cum[k])
                return (pts[k][0] + u * (pts[k + 1][0] - pts[k][0]), pts[k][1] + u * (pts[k + 1][1] - pts[k][1]))
        raise AssertionError("unreachable")

    members: list[dict[str, Any]] = [{"type": "way", "ref": way_a, "role": "", "geometry": ga}, {"type": "way", "ref": way_b, "role": "", "geometry": gb}]
    for k in range(6):
        s = total * (0.06 + 0.88 * k / 5)
        x, y = at(s)
        sid = nid()
        pos = ll(x + 9.0, y - 7.0)
        elements.append({"type": "node", "id": sid, **pos, "tags": {"railway": "station", "station": "subway", "name": f"Ga S1-{k + 1} (synthetic)"}})
        members.append({"type": "node", "ref": sid, "role": "stop", **pos})
    elements.append({"type": "relation", "id": nid(), "members": members,
                     "tags": {"type": "route", "route": "subway", "ref": "S1", "name": "Tuyến S1 (synthetic)", "colour": "#c0392b"}})
    return {"version": 0.6, "generator": "synthetic_city.py", "synthetic": True,
            "note": "SYNTHETIC fixture in Overpass JSON format; not Hanoi geography (DOC-02 §18)", "elements": elements}
