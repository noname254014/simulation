"""Hanoi metro line 2 (Nam Thang Long - Tran Hung Dao) through the study area, traced along the mapped streets.

The line is under construction (ground broken 9 October 2025; opening announced for 2029 or 2031), so the app draws it as a
construction site and only runs trains on it in a clearly labelled preview.  The alignment follows the streets named in the
project coverage; station positions are approximate.

    python metro_plan.py ../frontend/web/public/city/hanoi_real.json ../frontend/web/public/city/hanoi_metro_line2.json
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

# north to south, as announced: under Hang Giay, Dong Xuan, Hang Duong, Hang Ngang, Hang Dao, past Hoan Kiem lake on
# Dinh Tien Hoang, then Hang Bai to Tran Hung Dao
STREETS = ["Phố Hàng Giấy", "Phố Đồng Xuân", "Phố Hàng Đường", "Phố Hàng Ngang", "Phố Hàng Đào", "Phố Đinh Tiên Hoàng", "Phố Hàng Bài"]
SOURCES = [
    {"title": "ENR: Hanoi breaks ground on metro line 2 segment through historic core",
     "url": "https://www.enr.com/articles/61577-hanoi-breaks-ground-on-13b-metro-line-2-segment-through-historic-core"},
    {"title": "VTC News: Hà Nội phê duyệt đoạn tuyến metro xuyên qua phố cổ và hồ Hoàn Kiếm",
     "url": "https://vtcnews.vn/ha-noi-phe-duyet-doan-tuyen-metro-xuyen-qua-pho-co-va-ho-hoan-kiem-ar962135.html"},
]
# station C9 sits under Dinh Tien Hoang by the city People's Committee building
C9_LAT = 21.0285


def _street_points(bundle: dict, name: str) -> list[tuple[float, float]]:
    pts = [tuple(p) for s in bundle["streets"] if s.get("name") == name for p in s["xy"]]
    if not pts:
        raise ValueError(f"street not found in the bundle: {name}")
    return pts


def build_line(bundle: dict) -> dict:
    lat0 = bundle["projection"]["lat0"]
    radius = bundle["projection"]["radius_m"]

    path: list[tuple[float, float]] = []
    for name in STREETS:
        for p in sorted(_street_points(bundle, name), key=lambda q: -q[1]):
            if not path or (p[1] < path[-1][1] - 12.0 and math.dist(p, path[-1]) < 400.0):
                path.append(p)
    # parallel carriageways make x jitter: average each inner point with its neighbours
    for _ in range(2):
        path = [path[0]] + [((a[0] + 2 * b[0] + c[0]) / 4, (a[1] + 2 * b[1] + c[1]) / 4) for a, b, c in zip(path, path[1:], path[2:])] + [path[-1]]

    c8 = path[0]
    west = sorted((p for p in _street_points(bundle, "Phố Phan Đình Phùng") if c8[0] - 260.0 < p[0] < c8[0] - 20.0), key=lambda q: q[0])
    path = west[:: max(1, len(west) // 4)] + path

    cum = [0.0]
    for a, b in zip(path, path[1:]):
        cum.append(cum[-1] + math.dist(a, b))

    def station(sid: int, name: str, i: int) -> dict:
        return {"id": sid, "name": name, "xy": [round(path[i][0], 1), round(path[i][1], 1)], "s_m": round(cum[i], 1), "snap_m": 0.0}

    i8 = path.index(c8)
    y9 = (C9_LAT - lat0) * math.pi / 180.0 * radius
    near_lake = [i for i, p in enumerate(path) if p[1] < c8[1] - 600.0]
    i9 = min(near_lake, key=lambda i: abs(path[i][1] - y9))
    thd = _street_points(bundle, "Phố Trần Hưng Đạo") if any(s.get("name") == "Phố Trần Hưng Đạo" for s in bundle["streets"]) else _street_points(bundle, "Trần Hưng Đạo")
    junction_y = max(p[1] for p in thd)
    i10 = min(range(len(path)), key=lambda i: abs(path[i][1] - junction_y) + (0 if i > i9 else 1e9))
    path, cum = path[: i10 + 1], cum[: i10 + 1]
    return {
        "id": "hn-line2",
        "name": "Metro số 2 (đang thi công)",
        "ref": "2",
        "colour": "#e0457b",
        "polyline": [[round(x, 1), round(y, 1)] for x, y in path],
        "length_m": round(cum[-1], 1),
        "stations": [
            station(1, "Ga C8 · Hàng Đậu", i8),
            station(2, "Ga C9 · Hồ Hoàn Kiếm", i9),
            station(3, "Ga C10 · Trần Hưng Đạo", i10),
        ],
        "profile": [[0.0, round(cum[-1], 1), "underground"]],
    }


def main(argv: list[str]) -> None:
    bundle = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    out = {
        "status": "under_construction",
        "groundbreaking": "2025-10-09",
        "expected_opening": "2029-2031 (các nguồn công bố khác nhau)",
        "geometry_note": "Vẽ theo đường phố trong OSM mà hướng tuyến đã công bố đi qua; vị trí ga là xấp xỉ.",
        "sources": SOURCES,
        "line": build_line(bundle),
    }
    Path(argv[1]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    line = out["line"]
    print(f"line 2: {line['length_m']:.0f} m, " + ", ".join(f"{s['name']} at {s['s_m']:.0f} m {s['xy']}" for s in line["stations"]))


if __name__ == "__main__":
    main(sys.argv[1:])
