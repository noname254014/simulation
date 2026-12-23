"""Scenario library for the city runner: validated event lists, preset scenarios (Vietnamese labels) and the custom-scenario format.

A scenario is ``{"id", "name", "description", "duration_s", "events": [event, ...]}``; an event is a dict with ``type`` and a time window
``t0_s`` .. ``t1_s`` (``rain`` uses ``duration_s``).  Event types (all numbers are label U scenario inputs, not forecasts):

    rain            total_mm, duration_s                      IDF alternating-block storm (city_flood.storm_minutes) -> SCS-CN -> flood grid
    river_overflow  q_m3_s [, ramp_s]                         inflow over the river-bank band
    blackout        [signals, pumps, metro, t_ups_s, fraction] signals -> all-way stop (kappa), pumps off, traction lost after t_ups
    closure         n | link_ids, [highway], capacity_factor  road closed (factor 0) or throttled (0 < factor < 1): accident / roadworks
    trees           prob                                       storm damage: every link closed independently with this probability
    metro           line, status, [blocked, eta]               suspended | closed | degraded (metro_ops.line_status_effect)
    surge           factor, [metro_factor, target]             demand towards the centre (or ``zone:<node>``) multiplied; metro arrivals scaled
    ped             activity                                   share of pedestrians outdoors (rain, heat, curfew)
    wind            speed_mps                                  reported to the viewer; drives ``trees`` only through the scenario author

Validation is strict (fail closed): unknown types/keys, non-finite numbers and inverted windows raise ``ValueError``.
"""

from __future__ import annotations

import math
from typing import Any, Mapping

__all__ = ["EVENT_TYPES", "validate_scenario", "PRESETS", "preset", "list_presets"]

_COMMON = {"type", "t0_s", "t1_s", "label"}
EVENT_TYPES: dict[str, set[str]] = {
    "rain": {"duration_s", "total_mm"},
    "river_overflow": {"q_m3_s", "ramp_s"},
    "blackout": {"signals", "pumps", "metro", "t_ups_s", "fraction"},
    "closure": {"n", "link_ids", "highway", "capacity_factor"},
    "trees": {"prob"},
    "metro": {"line", "status", "blocked", "eta"},
    "surge": {"factor", "metro_factor", "target"},
    "ped": {"activity"},
    "wind": {"speed_mps"},
}
_REQUIRED = {"rain": {"total_mm", "duration_s"}, "river_overflow": {"q_m3_s"}, "blackout": set(), "closure": set(), "trees": {"prob"},
             "metro": {"status"}, "surge": {"factor"}, "ped": {"activity"}, "wind": {"speed_mps"}}
_STATUS = ("suspended", "closed", "degraded")


def _num(x: Any, name: str, lo: float = -math.inf, hi: float = math.inf) -> float:
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or not lo <= x <= hi:
        raise ValueError(f"{name} must be a finite number in [{lo}, {hi}]")
    return float(x)


def validate_scenario(sc: Mapping[str, Any]) -> dict[str, Any]:
    """Return a normalised copy of ``sc`` or raise ``ValueError``."""
    if not isinstance(sc, Mapping):
        raise ValueError("scenario must be an object")
    unknown = set(sc) - {"id", "name", "description", "duration_s", "events"}
    if unknown:
        raise ValueError(f"unknown scenario keys {sorted(unknown)}")
    dur = _num(sc.get("duration_s"), "duration_s", 60.0, 86400.0)
    events = []
    for k, ev in enumerate(sc.get("events", [])):
        if not isinstance(ev, Mapping) or ev.get("type") not in EVENT_TYPES:
            raise ValueError(f"event {k}: unknown type {ev.get('type') if isinstance(ev, Mapping) else ev!r}")
        typ = ev["type"]
        bad = set(ev) - _COMMON - EVENT_TYPES[typ]
        if bad:
            raise ValueError(f"event {k} ({typ}): unknown keys {sorted(bad)}")
        missing = _REQUIRED[typ] - set(ev)
        if missing:
            raise ValueError(f"event {k} ({typ}): missing {sorted(missing)}")
        e = dict(ev)
        e["t0_s"] = _num(e.get("t0_s", 0.0), "t0_s", 0.0, dur)
        if typ == "rain":
            e["t1_s"] = e["t0_s"] + _num(e["duration_s"], "duration_s", 60.0)
            _num(e["total_mm"], "total_mm", 0.0, 2000.0)
        else:
            e["t1_s"] = _num(e.get("t1_s", dur), "t1_s")
        if not e["t1_s"] > e["t0_s"]:
            raise ValueError(f"event {k} ({typ}): t1_s must exceed t0_s")
        if typ == "river_overflow":
            _num(e["q_m3_s"], "q_m3_s", 0.0, 5000.0)
            e["ramp_s"] = _num(e.get("ramp_s", 0.0), "ramp_s", 0.0)
        elif typ == "blackout":
            for f in ("signals", "pumps", "metro"):
                e[f] = bool(e.get(f, True))
            e["t_ups_s"] = _num(e.get("t_ups_s", 300.0), "t_ups_s", 0.0)
            e["fraction"] = _num(e.get("fraction", 1.0), "fraction", 0.0, 1.0)
        elif typ == "closure":
            e["capacity_factor"] = _num(e.get("capacity_factor", 0.0), "capacity_factor", 0.0, 0.999)
            if "link_ids" not in e:
                e["n"] = int(_num(e.get("n", 1), "n", 1, 1000))
                e["highway"] = list(e.get("highway", ["primary", "secondary"]))
        elif typ == "trees":
            _num(e["prob"], "prob", 0.0, 1.0)
        elif typ == "metro":
            if e["status"] not in _STATUS:
                raise ValueError(f"event {k} (metro): status must be one of {_STATUS}")
            e["line"] = str(e.get("line", "*"))
            e["eta"] = _num(e.get("eta", 2.0), "eta", 1.0)
            e["blocked"] = e.get("blocked", "all")
            if e["blocked"] != "all" and not (isinstance(e["blocked"], list) and all(isinstance(i, int) and i >= 0 for i in e["blocked"])):
                raise ValueError(f"event {k} (metro): blocked must be 'all' or a list of station indices")
        elif typ == "surge":
            _num(e["factor"], "factor", 0.0, 50.0)
            e["metro_factor"] = _num(e.get("metro_factor", 1.0), "metro_factor", 0.0, 50.0)
            e["target"] = str(e.get("target", "centre"))
        elif typ == "ped":
            _num(e["activity"], "activity", 0.0, 1.0)
        elif typ == "wind":
            _num(e["speed_mps"], "speed_mps", 0.0, 100.0)
        events.append(e)
    out = {"id": str(sc.get("id", "custom")), "name": str(sc.get("name", sc.get("id", "custom"))), "description": str(sc.get("description", "")),
           "duration_s": dur, "events": events}
    return out


PRESETS: dict[str, dict[str, Any]] = {
    "baseline": {"name": "Ngày bình thường", "description": "Không sự kiện: nhu cầu giờ cao điểm vừa phải, tàu chạy đúng giãn cách.", "duration_s": 3600, "events": []},
    "heavy_rain": {"name": "Mưa lớn gây ngập úng", "description": "200 mm trong 70 phút; ngập lan từ phần mưa vượt thấm (SCS-CN), đường ngập giảm tốc/đóng, ga ngầm ngập thì tuyến dừng.",
                   "duration_s": 5400, "events": [
                       {"type": "rain", "t0_s": 300, "duration_s": 4200, "total_mm": 200.0, "label": "Mưa lớn"},
                       {"type": "ped", "t0_s": 300, "t1_s": 5400, "activity": 0.5}]},
    "typhoon": {"name": "Bão + mất điện + cây đổ", "description": "Mưa 220 mm, gió 30 m/s, cây đổ chặn đường, mất điện: đèn thành dừng toàn hướng, bơm thoát nước tắt, tàu mất lực kéo sau UPS.",
                "duration_s": 5400, "events": [
                    {"type": "wind", "t0_s": 300, "t1_s": 5400, "speed_mps": 30.0},
                    {"type": "rain", "t0_s": 300, "duration_s": 4500, "total_mm": 220.0, "label": "Mưa bão"},
                    {"type": "trees", "t0_s": 900, "t1_s": 4200, "prob": 0.04, "label": "Cây đổ"},
                    {"type": "blackout", "t0_s": 1200, "t1_s": 4200, "t_ups_s": 300, "label": "Mất điện diện rộng"},
                    {"type": "ped", "t0_s": 300, "t1_s": 5400, "activity": 0.1}]},
    "river_flood": {"name": "Lũ sông tràn bờ", "description": "Nước sông tràn qua dải bờ 60 m, lan vào nội đô theo khuếch tán (địa hình phẳng PROXY).",
                    "duration_s": 5400, "events": [
                        {"type": "river_overflow", "t0_s": 600, "t1_s": 5000, "q_m3_s": 60.0, "ramp_s": 900, "label": "Tràn bờ"},
                        {"type": "ped", "t0_s": 900, "t1_s": 5400, "activity": 0.6}]},
    "accident": {"name": "Tai nạn giữa giờ cao điểm", "description": "Một trục chính đóng hoàn toàn 30 phút, một trục phụ giảm một nửa năng lực.",
                 "duration_s": 3600, "events": [
                     {"type": "closure", "t0_s": 600, "t1_s": 2400, "n": 1, "highway": ["primary"], "capacity_factor": 0.0, "label": "Tai nạn"},
                     {"type": "closure", "t0_s": 600, "t1_s": 2400, "n": 1, "highway": ["secondary"], "capacity_factor": 0.5, "label": "Hiện trường lấn làn"}]},
    "metro_outage": {"name": "Sự cố metro", "description": "Tuyến dừng 25 phút: hàng đợi sân ga tăng, 40 % khách chuyển sang đường bộ.",
                     "duration_s": 3600, "events": [{"type": "metro", "t0_s": 600, "t1_s": 2100, "line": "*", "status": "closed", "label": "Dừng tuyến"}]},
    "big_event": {"name": "Sự kiện đông người", "description": "Nhu cầu về khu trung tâm gấp 3, lượng khách ga gấp 2.",
                  "duration_s": 3600, "events": [{"type": "surge", "t0_s": 900, "t1_s": 2700, "factor": 3.0, "metro_factor": 2.0, "target": "centre", "label": "Sự kiện lớn"}]},
    "compound": {"name": "Tổng hợp thảm hoạ", "description": "Bão, mưa, lũ sông, mất điện, cây đổ, tai nạn và sự kiện cùng lúc.",
                 "duration_s": 5400, "events": [
                     {"type": "wind", "t0_s": 300, "t1_s": 5400, "speed_mps": 28.0},
                     {"type": "rain", "t0_s": 300, "duration_s": 4500, "total_mm": 260.0},
                     {"type": "river_overflow", "t0_s": 1200, "t1_s": 5000, "q_m3_s": 80.0, "ramp_s": 900},
                     {"type": "trees", "t0_s": 900, "t1_s": 4200, "prob": 0.03},
                     {"type": "blackout", "t0_s": 1500, "t1_s": 4500, "t_ups_s": 300},
                     {"type": "closure", "t0_s": 1000, "t1_s": 3000, "n": 1, "highway": ["primary"], "capacity_factor": 0.0},
                     {"type": "surge", "t0_s": 600, "t1_s": 2400, "factor": 2.0, "metro_factor": 1.5},
                     {"type": "ped", "t0_s": 300, "t1_s": 5400, "activity": 0.15}]},
}


def preset(key: str) -> dict[str, Any]:
    if key not in PRESETS:
        raise ValueError(f"unknown preset {key!r}; available: {sorted(PRESETS)}")
    return validate_scenario({"id": key, **PRESETS[key]})


def list_presets() -> list[dict[str, str]]:
    return [{"id": k, "name": v["name"], "description": v["description"]} for k, v in PRESETS.items()]
