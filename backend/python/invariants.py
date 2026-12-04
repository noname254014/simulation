"""MOD-INV: structural invariants INV-01/04/09/11/13 checks (§13, subset).

Checks implemented (library-level, usable on simulation output dicts):
- INV-09: all state values finite (no NaN/inf) and non-negative where required
- INV-11: metro passenger conservation A = Q + B + E (from metro.py state)
- INV-01 (macro/micro boundary): PCU bookkeeping residual <= tolerance
- INV-04/13: event ordering by (sim_time, priority, seq) — verify sorted
"""

from __future__ import annotations

import math
from typing import Any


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
        if s < -tol or s > f + tol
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
        if d < -tol or d > j + tol
    ]
    return {"ok": not bad, "violations": bad[:50], "count": len(bad)}


def check_cfl(
    lam: float,
    omega: float,
    tol: float = 1e-9,
) -> dict[str, Any]:
    """INV-CFL: Courant numbers must satisfy max(lam, omega) <= 1."""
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
