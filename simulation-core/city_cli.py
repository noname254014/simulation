"""Command line for the Hanoi city pipeline:  fetch OSM -> build city bundle -> run scenarios -> replay files for the 3-D viewer.

    python city_cli.py fetch  --out hanoi_overpass.json [--bbox S,W,N,E]            (needs Internet; the development sandbox has none)
    python city_cli.py build  --osm hanoi_overpass.json [more.json ...] --out city.json [--bbox S,W,N,E] [--clip] [--assume-floors] [--compact]
    python city_cli.py build  --synthetic --out city.json                            (SYNTHETIC fixture, not Hanoi)
    python city_cli.py run    --city city.json --scenario typhoon --out replay_typhoon.json [--duration 3600]
    python city_cli.py all    (--osm FILE | --synthetic) --out-dir DIR              (city.json + one replay per preset + index.json)
    python city_cli.py list

The 3-D page loads ``index.json``, ``city.json`` and ``replay_<scenario>.json`` from ``frontend/web/public/city/``.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Sequence

import city_scenarios
import city_sim
import hanoi_osm
import synthetic_city

ENDPOINTS = ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter", "https://overpass.private.coffee/api/interpreter")


def fetch_overpass(bbox: Sequence[float] = hanoi_osm.HANOI_BBOX, *, endpoints: Sequence[str] = ENDPOINTS, retries: int = 2, timeout_s: float = 300.0,
                   opener: Any = None, sleep: Any = time.sleep) -> dict[str, Any]:
    """POST the Overpass QL for ``bbox`` to each endpoint in turn; returns the parsed JSON or raises ``RuntimeError`` listing every failure."""
    query = hanoi_osm.overpass_query(bbox)
    data = urllib.parse.urlencode({"data": query}).encode("utf-8")
    errors: list[str] = []
    opener = opener or urllib.request.urlopen
    for url in endpoints:
        for attempt in range(retries + 1):
            try:
                req = urllib.request.Request(url, data=data, headers={"User-Agent": "hanoi-city-os/1.0 (education)"})
                with opener(req, timeout=timeout_s) as resp:
                    doc = json.loads(resp.read().decode("utf-8"))
                if not isinstance(doc.get("elements"), list):
                    raise ValueError("response has no 'elements' list")
                return doc
            except (urllib.error.URLError, OSError, ValueError, json.JSONDecodeError) as exc:
                errors.append(f"{url} attempt {attempt + 1}: {exc}")
                sleep(2.0 * (attempt + 1))
    raise RuntimeError("Overpass request failed:\n  " + "\n  ".join(errors))


def _bbox(text: str | None) -> tuple[float, float, float, float]:
    if not text:
        return hanoi_osm.HANOI_BBOX
    parts = [float(x) for x in text.split(",")]
    if len(parts) != 4:
        raise SystemExit("--bbox needs S,W,N,E")
    return (parts[0], parts[1], parts[2], parts[3])


def _load_city(args: argparse.Namespace) -> dict[str, Any]:
    if getattr(args, "synthetic", False):
        d = synthetic_city.synthetic_overpass()
        c = (synthetic_city.SYNTHETIC_LAT0, synthetic_city.SYNTHETIC_LON0)
        return hanoi_osm.build_city(d, bbox=(c[0] - 0.02, c[1] - 0.02, c[0] + 0.02, c[1] + 0.02), source="synthetic")
    if getattr(args, "city", None):
        with open(args.city, encoding="utf-8") as f:
            return json.load(f)
    docs = []
    for path in args.osm:
        with open(path, encoding="utf-8") as f:
            docs.append(json.load(f))
    doc = docs[0] if len(docs) == 1 else hanoi_osm.merge_overpass(docs)
    return hanoi_osm.build_city(doc, bbox=_bbox(args.bbox), source="openstreetmap-overpass", clip=getattr(args, "clip", False), dt_s=getattr(args, "dt", 5.0),
                                assume_floors=getattr(args, "assume_floors", False), digits=1 if getattr(args, "compact", False) else None)


def _write(path: str, obj: Any) -> int:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    text = json.dumps(obj, separators=(",", ":"), allow_nan=False)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return len(text.encode("utf-8"))


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--out", required=True)
    f.add_argument("--bbox")
    b = sub.add_parser("build")
    b.add_argument("--osm", nargs="+", help="one or more Overpass JSON files (merged by element id)")
    b.add_argument("--synthetic", action="store_true")
    b.add_argument("--bbox")
    b.add_argument("--clip", action="store_true", help="cut roads, buildings and water to --bbox")
    b.add_argument("--assume-floors", action="store_true", help="give untagged houses an assumed 2-5 storeys (labelled in height_source)")
    b.add_argument("--compact", action="store_true", help="round coordinates to 0.1 m")
    b.add_argument("--dt", type=float, default=5.0, help="time step the link length must hold (s); the Python CTM needs its own dt (5), the live viewer can use 1")
    b.add_argument("--out", required=True)
    r = sub.add_parser("run")
    r.add_argument("--city", required=True)
    r.add_argument("--scenario", required=True, help="preset id or a JSON file with a scenario object")
    r.add_argument("--duration", type=float)
    r.add_argument("--out", required=True)
    a = sub.add_parser("all")
    a.add_argument("--osm", nargs="+")
    a.add_argument("--synthetic", action="store_true")
    a.add_argument("--bbox")
    a.add_argument("--out-dir", required=True)
    a.add_argument("--duration", type=float)
    sub.add_parser("list")
    args = ap.parse_args(argv)

    if args.cmd == "list":
        for p in city_scenarios.list_presets():
            print(f"{p['id']:14s} {p['name']} - {p['description']}")
        return 0
    if args.cmd == "fetch":
        doc = fetch_overpass(_bbox(args.bbox))
        print(f"{len(doc['elements'])} elements, {_write(args.out, doc)} bytes -> {args.out}")
        return 0
    if args.cmd in ("build", "all") and not (args.synthetic or args.osm):
        raise SystemExit("give --osm FILE or --synthetic")
    if args.cmd == "build":
        city = _load_city(args)
        print(json.dumps(city["meta"]["counts"]), f"{_write(args.out, city)} bytes -> {args.out}")
        return 0
    if args.cmd == "run":
        city = _load_city(args)
        sc: Any = args.scenario
        if os.path.exists(sc):
            with open(sc, encoding="utf-8") as fh:
                sc = json.load(fh)
        res = city_sim.run_scenario(city, sc, None, args.duration)
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        info = city_sim.export_replay(res, args.out)
        print(f"{info['frames']} frames, {info['bytes']} bytes -> {args.out}; audit mass balance {res['audit']['mass_balance_pcu']:.2e}")
        return 0
    # all
    city = _load_city(args)
    out = args.out_dir
    sizes = {"city.json": _write(os.path.join(out, "city.json"), city)}
    index = []
    for p in city_scenarios.list_presets():
        res = city_sim.run_scenario(city, p["id"], None, args.duration)
        name = f"replay_{p['id']}.json"
        sizes[name] = city_sim.export_replay(res, os.path.join(out, name))["bytes"]
        index.append({**p, "file": name, "duration_s": res["scenario"]["duration_s"], "frames": len(res["frames"]), "events": res["scenario"]["events"]})
        print(f"{p['id']:14s} {len(res['frames'])} frames {sizes[name] / 1e6:.2f} MB  mass {res['audit']['mass_balance_pcu']:.1e}")
    _write(os.path.join(out, "index.json"), {"schema": "hanoi-city-index/1", "city": "city.json", "synthetic": city["source"] == "synthetic", "source": city["source"],
                                              "scenarios": index})
    return 0


if __name__ == "__main__":
    sys.exit(main())
