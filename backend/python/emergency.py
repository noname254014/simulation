"""EMG sector pack lite — emergency response & evacuation (doc 20 §9, reduced).

- ``response_coverage``: fraction of requests answered within a time
  threshold, given dispatch capacity and travel-time model (the pack's
  service level phi = fraction responded within threshold)
- ``evacuation_capacity``: flow through exits with bottleneck (fundamental
  diagram style), clearance-time estimate
- ``shelter_allocation``: assign displaced population to shelters with
  capacity caps

All travel times and capacities synthetic U.
"""

from __future__ import annotations

import math
from typing import Any


def response_coverage(
    requests: list[dict[str, Any]],
    responders: int,
    service_time_min: float,
    threshold_min: float,
) -> dict[str, Any]:
    """Estimate fraction of requests served within threshold.

    requests: [{"id", "travel_min"}] — deterministic FIFO queue.
    responders: concurrent units; each serves one request taking
    service_time_min + travel_min (round trip simplified to one-way +
    service). Returns coverage and mean response time.
    """
    if responders <= 0:
        return {"coverage": 0.0, "served_within": 0,
                "total": len(requests), "note": "no responders."}
    # Simulate responder availability timeline.
    avail = [0.0] * responders
    served = 0
    response_times = []
    for r in sorted(requests, key=lambda x: x["travel_min"]):
        i = min(range(responders), key=lambda k: avail[k])
        start = avail[i]
        done = start + float(r["travel_min"]) + service_time_min
        rt = done - 0.0  # response complete time
        avail[i] = done
        response_times.append(done)
        if done <= threshold_min:
            served += 1
    total = len(requests)
    return {
        "coverage": served / total if total else 1.0,
        "served_within": served,
        "total": total,
        "mean_completion_min": sum(response_times) / total if total else 0.0,
        "threshold_min": threshold_min,
        "note": "FIFO deterministic approx; stochastic dispatch is U.",
    }


def evacuation_capacity(
    exits: list[dict[str, Any]],
    population: int,
) -> dict[str, Any]:
    """Bottleneck evacuation: each exit has width_m and specific flow
    (persons/s/m, U ~1.3). Returns clearance time and per-exit loads
    allocated proportional to capacity.
    """
    caps = []
    for e in exits:
        w = float(e.get("width_m", 1.0))
        sf = float(e.get("specific_flow_p_s_m", 1.3))
        caps.append({"id": e.get("id"), "capacity_p_s": w * sf})
    total_cap = sum(c["capacity_p_s"] for c in caps)
    if total_cap <= 0:
        return {"clearance_min": math.inf, "note": "no exit capacity."}
    t_s = population / total_cap
    for c in caps:
        c["assigned"] = population * c["capacity_p_s"] / total_cap
        c["clearance_min"] = c["assigned"] / c["capacity_p_s"] / 60.0
    return {"clearance_min": t_s / 60.0,
            "total_capacity_p_s": total_cap,
            "exits": caps,
            "note": "Uniform specific-flow model; queuing dynamics U."}


def shelter_allocation(
    displaced: list[dict[str, Any]],
    shelters: list[dict[str, Any]],
) -> dict[str, Any]:
    """Greedy shelter assignment: displaced [{"id","count","priority"}]
    to shelters [{"id","capacity","distance_km"}]. Higher priority first,
    nearest shelter with room. Returns unassigned overflow."""
    remaining = {s["id"]: float(s.get("capacity", 0)) for s in shelters}
    smap = {s["id"]: s for s in shelters}
    assignments = []
    unassigned = 0
    for d in sorted(displaced, key=lambda x: -x.get("priority", 0)):
        need = float(d.get("count", 0))
        # nearest-first
        order = sorted(shelters,
                       key=lambda s: s.get("distance_km", 1e9))
        for s in order:
            if need <= 0:
                break
            room = remaining[s["id"]]
            take = min(room, need)
            if take > 0:
                remaining[s["id"]] -= take
                need -= take
                assignments.append({"displaced": d["id"],
                                    "shelter": s["id"], "count": take})
        unassigned += need
    return {"assignments": assignments, "unassigned": unassigned,
            "remaining_capacity": remaining,
            "note": "Greedy nearest-fit; no family-group constraints. U."}
