"""MOD-INV: structural invariants INV-01/04/09/11/13 checks (§13, subset).

Checks implemented (library-level, usable on simulation output dicts):
- INV-09: all state values finite (no NaN/inf) and non-negative where required
- INV-11: metro passenger conservation A = Q + B + E (from metro.py state)
- INV-01 (macro/micro boundary): PCU bookkeeping residual <= tolerance
- INV-04/13: event ordering by (sim_time, priority, seq) — verify sorted

Fail-closed rule (DOC-02 §13): a NaN/inf operand is a violation, never a pass.  Comparisons such as
``s < lo or s > hi`` are both False for NaN, so every bound check below tests ``math.isfinite`` explicitly
(B48-B53 in PROGRESS.md).  The complete INV-01 ... INV-20 gate with normalised residuals lives in
``invariant_gate.py``; this module is the lightweight library used by ``analysis.py``.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np


def check_finite_nonneg(state: dict[str, Any], tol: float = 0.0) -> dict[str, Any]:
    """INV-09-lite: every numeric leaf must be finite; optionally non-negative."""
    bad = []

    def walk(obj, path):
        if isinstance(obj, dict):
            for k, v in obj.items():
                walk(v, f"{path}.{k}")
        elif isinstance(obj, (list, tuple)):
            for i, v in enumerate(obj):
                walk(v, f"{path}[{i}]")
        elif isinstance(obj, bool) or obj is None or isinstance(obj, str):
            return
        elif isinstance(obj, np.ndarray):
            # numpy leaves used to be skipped silently, so a NaN field array passed INV-09 (B49)
            if obj.dtype.kind in "fiu":
                flat = obj.ravel()
                for idx in np.flatnonzero(~np.isfinite(flat.astype(float)))[:50]:
                    bad.append((f"{path}[{int(idx)}]", float(flat[idx])))
                if tol > 0:
                    for idx in np.flatnonzero(np.isfinite(flat.astype(float)) & (flat.astype(float) < -tol))[:50]:
                        bad.append((f"{path}[{int(idx)}]", float(flat[idx])))
            return
        elif isinstance(obj, (int, float)):
            if not math.isfinite(obj):
                bad.append((path, obj))
            elif tol > 0 and obj < -tol:
                bad.append((path, obj))

    walk(state, "$")
    return {"ok": not bad, "violations": bad[:50], "count": len(bad)}


def check_metro_conservation(state: dict[str, float], tol: float = 1e-9) -> dict[str, Any]:
    """INV-11: sum_k Q_k + sum_n B_n + E = A (absolute or relative tol)."""
    required = {"platform_waiting", "onboard", "exited", "entered"}
    missing = required - set(state)
    if missing:
        return {"ok": False, "error": f"missing keys: {missing}"}
    lhs = state["platform_waiting"] + state["onboard"] + state["exited"]
    rhs = state["entered"]
    err = abs(lhs - rhs)
    rel = err / max(abs(rhs), 1e-12)
    return {
        "ok": rel <= tol or err <= tol,
        "lhs": lhs,
        "rhs": rhs,
        "abs_error": err,
        "rel_error": rel,
    }


def check_pcu_boundary(
    macro_cells_pcu: float,
    micro_pce_sum: float,
    inflow_accumulator: float,
    tol: float = 1e-9,
) -> dict[str, Any]:
    """INV-01 boundary bookkeeping: total PCU conserved across boundary.

    Expects caller to supply the post-step totals; here we verify the
    accumulator/residual relation residual = macro + micro + a_in is finite
    and the drift vs expected is within tol.
    """
    total = macro_cells_pcu + micro_pce_sum + inflow_accumulator
    if not math.isfinite(total):
        return {"ok": False, "error": "non-finite total"}
    return {"ok": True, "total_pcu": total}


def check_pcu_boundary_balance(
    total_before: float,
    total_after: float,
    inflow: float,
    outflow: float,
    tol: float = 1e-9,
) -> dict[str, Any]:
    """INV-01 as an actual balance: |total_after - total_before - (inflow - outflow)| <= tol * max(1, total_before).

    ``check_pcu_boundary`` above only tests that a sum is finite (it passes any finite numbers, B50); this
    function is the real conservation test.  Non-finite operands fail.  Same convention as
    ``invariant_gate.inv01_conservation``.
    """
    vals = (total_before, total_after, inflow, outflow)
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in vals):
        return {"ok": False, "error": "non-finite or non-numeric operand"}
    residual = abs(total_after - total_before - (inflow - outflow))
    scale = max(1.0, abs(total_before))
    return {"ok": residual <= tol * scale, "residual": residual, "tolerance": tol * scale}


def check_event_order(events: list[tuple], tol: float = 0.0) -> dict[str, Any]:
    """INV-04/13: events sorted by (sim_time, priority, seq)."""
    bad = []
    for i in range(1, len(events)):
        if events[i] < events[i - 1]:
            bad.append((i - 1, i, events[i - 1], events[i]))
            if len(bad) >= 10:
                break
    return {"ok": not bad, "out_of_order": bad, "count": len(events)}


def check_speed_bounds(
    speeds: list[float],
    free_speeds: list[float],
    tol: float = 1e-6,
) -> dict[str, Any]:
    """INV-speed: realized speeds must not exceed free-flow speed (+tol)
    and must be non-negative. Pairwise aligned lists."""
    if len(speeds) != len(free_speeds):
        return {"ok": False, "error": "length mismatch"}
    bad = [
        (i, s, f)
        for i, (s, f) in enumerate(zip(speeds, free_speeds))
        if not (math.isfinite(s) and math.isfinite(f)) or s < -tol or s > f + tol
    ]
    return {"ok": not bad, "violations": bad[:50], "count": len(bad)}


def check_density_bounds(
    densities: list[float],
    jam_densities: list[float],
    tol: float = 1e-6,
) -> dict[str, Any]:
    """INV-density: densities in [0, jam_density + tol]."""
    if len(densities) != len(jam_densities):
        return {"ok": False, "error": "length mismatch"}
    bad = [
        (i, d, j)
        for i, (d, j) in enumerate(zip(densities, jam_densities))
        if not (math.isfinite(d) and math.isfinite(j)) or d < -tol or d > j + tol
    ]
    return {"ok": not bad, "violations": bad[:50], "count": len(bad)}


def check_cfl(
    lam: float,
    omega: float,
    tol: float = 1e-9,
) -> dict[str, Any]:
    """INV-CFL: Courant numbers must satisfy max(lam, omega) <= 1."""
    if not (math.isfinite(lam) and math.isfinite(omega)):
        # max(0.5, nan) == 0.5 in Python, so a NaN omega used to pass (B51)
        return {"ok": False, "lambda": lam, "omega": omega, "max": math.nan, "error": "non-finite Courant number"}
    ok = max(lam, omega) <= 1.0 + tol
    return {"ok": ok, "lambda": lam, "omega": omega, "max": max(lam, omega)}


def check_demand_conservation(
    total_demand: float,
    entered: float,
    exited: float,
    remaining: float,
    queue: float,
    tol: float = 1e-6,
) -> dict[str, Any]:
    """INV-demand: demand = exited + remaining_in_network + origin_queue."""
    lhs = exited + remaining + queue
    err = abs(total_demand - lhs)
    return {
        "ok": err <= tol * max(1.0, abs(total_demand)),
        "demand": total_demand,
        "accounted": lhs,
        "abs_error": err,
    }


def check_run_extras(run: dict[str, Any]) -> dict[str, Any]:
    """Additional lightweight invariant checks on a full run result (§13).

    Checks: series monotonic time, non-negative depths/queues, vehicle
    conservation across the whole run, link capacity headway (flows bounded
    by entered vehicles), and flood storage non-negativity. Each returns an
    ok flag; overall ok = all pass.
    """
    checks: dict[str, Any] = {}

    series = run.get("baseline", {}).get("series", [])
    times = [p.get("minute") for p in series if isinstance(p, dict)]
    checks["series_time_monotonic"] = {
        "ok": all(b >= a for a, b in zip(times, times[1:])) and len(times) > 0,
        "n_points": len(times),
    }

    bad_neg = []
    for p in series:
        for key in ("vehicles_in_network", "origin_queue_pcu"):
            v = p.get(key)
            if isinstance(v, (int, float)) and (not math.isfinite(v) or v < -1e-9):
                bad_neg.append((p.get("minute"), key, v))
    checks["traffic_nonnegative"] = {"ok": not bad_neg, "violations": bad_neg[:5]}

    flood = run.get("flood_lite", {})
    fseries = flood.get("series", [])
    fneg = [
        (p.get("minute"), k)
        for p in fseries
        if isinstance(p, dict)
        for k in ("max_depth_m", "storage_volume_m3", "runoff_volume_m3")
        if isinstance(p.get(k), (int, float)) and (not math.isfinite(p[k]) or p[k] < -1e-9)
    ]
    checks["flood_nonnegative"] = {"ok": not fneg, "violations": fneg[:5]}

    metrics = run.get("baseline", {}).get("metrics", {})
    entered = metrics.get("entered_pcu")
    exited = metrics.get("exited_pcu")
    remaining = metrics.get("remaining_pcu")
    if all(isinstance(v, (int, float)) for v in (entered, exited, remaining)):
        err = abs((exited + remaining) - entered)
        checks["vehicle_conservation"] = {
            "ok": err <= 1e-6 * max(1.0, abs(entered)),
            "entered": entered,
            "exited_plus_remaining": exited + remaining,
            "abs_error": err,
        }
    else:
        checks["vehicle_conservation"] = {"ok": False, "reason": "missing metrics"}

    # link congestion ratio bounded
    links = run.get("baseline", {}).get("links", []) or run.get("baseline", {}).get("link_results", [])
    ratios = [
        l.get("congestion_ratio")
        for l in links
        if isinstance(l, dict) and isinstance(l.get("congestion_ratio"), (int, float))
    ]
    checks["congestion_bounded"] = {
        "ok": all(0.0 <= r <= 1.0 + 1e-9 for r in ratios) if ratios else True,
        "n_links": len(ratios),
        "min": min(ratios) if ratios else None,
        "max": max(ratios) if ratios else None,
    }

    # entered cannot exceed requested demand materially; exited <= entered
    if all(isinstance(v, (int, float)) for v in (entered, exited)) and isinstance(
        metrics.get("requested_pcu"), (int, float)
    ):
        req = metrics["requested_pcu"]
        checks["flow_bounds"] = {
            "ok": entered <= req * 1.001 and exited <= entered + 1e-6,
            "entered": entered,
            "exited": exited,
            "requested": req,
        }
    # non-negative delays/times
    delay_keys = [
        k for k in metrics
        if isinstance(metrics.get(k), (int, float))
        and ("delay" in k or "time" in k or "wait" in k)
    ]
    neg_times = [k for k in delay_keys if metrics[k] < -1e-9]
    checks["nonnegative_times"] = {"ok": not neg_times, "violations": neg_times}
    # average speed cannot exceed free-flow by a margin
    avg_speed = metrics.get("average_speed_kmh")
    if isinstance(avg_speed, (int, float)):
        checks["speed_bounded"] = {
            "ok": 0.0 <= avg_speed <= 200.0,
            "average_speed_kmh": avg_speed,
        }

    ok = all(c.get("ok", False) for c in checks.values())
    return {"ok": ok, "checks": checks, "note": "INV-lite extras; synthetic thresholds. U."}


def check_flood_volume_balance(flood: dict[str, Any]) -> dict[str, Any]:
    """INV-08-lite: basin water-volume balance on flood_lite output.

    residual = final_storage - (cumulative_runoff - cumulative_drainage
                - cumulative_pumped - cumulative_boundary_outflow)
    |residual| <= tol * max(1, cumulative_runoff).
    """
    keys = (
        "final_storage_volume_m3",
        "cumulative_runoff_volume_m3",
        "cumulative_drainage_volume_m3",
        "cumulative_pumped_volume_m3",
        "cumulative_boundary_outflow_m3",
    )
    if not all(isinstance(flood.get(k), (int, float)) for k in keys):
        return {"ok": False, "reason": "missing flood volume fields"}
    runoff = flood["cumulative_runoff_volume_m3"]
    outflows = (
        flood["cumulative_drainage_volume_m3"]
        + flood["cumulative_pumped_volume_m3"]
        + flood["cumulative_boundary_outflow_m3"]
    )
    expected = runoff - outflows
    residual = abs(flood["final_storage_volume_m3"] - expected)
    tol = 1e-6 * max(1.0, abs(runoff))
    return {
        "ok": residual <= tol,
        "residual_m3": residual,
        "tolerance_m3": tol,
        "final_storage_m3": flood["final_storage_volume_m3"],
        "expected_storage_m3": expected,
        "note": "INV-08 on flood-lite aggregate volumes; U tolerance.",
    }


def check_link_factors(links: list[dict[str, Any]]) -> dict[str, Any]:
    """INV-07-lite: link impact factors bounded and non-negative.

    capacity_factor / speed_factor / clearance_* in [0, ~1+eps];
    congestion_ratio >= 0.
    """
    bad = []
    for l in links:
        if not isinstance(l, dict):
            continue
        lid = l.get("id", "?")
        for key in (
            "capacity_factor",
            "speed_factor",
            "clearance_capacity_factor",
            "clearance_speed_factor",
            "congestion_ratio",
        ):
            v = l.get(key)
            if isinstance(v, (int, float)) and (not math.isfinite(v) or v < -1e-9 or v > 1.0 + 1e-6):
                bad.append((lid, key, v))
    return {
        "ok": not bad,
        "violations": bad[:10],
        "n_links": len(links),
        "note": "Factor bounds on link impact outputs; U.",
    }
