"""MOD-SIG: fixed-time signal timing with Webster's method (section 5).

Implements the classic Webster (1958) capacity-based green split:
g_i = C * y_i / sum(y), y_i = q_i / s_i, guarded by the sum-of-saturated-
flows rule (sum y <= ~0.85 for a feasible fixed plan) and the uniform
control delay approximation. Parameters are synthetic placeholders.
"""

from __future__ import annotations

from typing import Any, Sequence


def flow_ratio(q_vph: float, saturation_vph: float) -> float:
    """Degree of saturation y = q / s used by Webster's method."""
    if q_vph < 0:
        raise ValueError("flow must be non-negative.")
    if saturation_vph <= 0:
        raise ValueError("saturation flow must be positive.")
    return q_vph / saturation_vph


def webster_plan(
    approaches: Sequence[dict[str, Any]],
    *,
    cycle_s: float,
    lost_time_s: float,
    max_sum_y: float = 0.85,
) -> dict[str, Any]:
    """Compute Webster green splits for a two-phase fixed-time plan.

    ``approaches``: [{id, flow_vph, saturation_vph}]
    Returns green seconds per approach and feasibility diagnostics.
    """
    if cycle_s <= 0 or lost_time_s < 0 or lost_time_s >= cycle_s:
        raise ValueError("Require cycle_s > 0 and 0 <= lost_time_s < cycle_s.")
    if not approaches:
        raise ValueError("approaches must be non-empty.")
    usable = cycle_s - lost_time_s
    ys = [flow_ratio(a["flow_vph"], a["saturation_vph"]) for a in approaches]
    sum_y = sum(ys)
    feasible = sum_y <= max_sum_y
    greens = [usable * y / sum_y if sum_y > 0 else usable / len(ys) for y in ys]
    return {
        "cycle_s": cycle_s,
        "lost_time_s": lost_time_s,
        "usable_green_s": usable,
        "flow_ratios": ys,
        "sum_y": sum_y,
        "max_sum_y": max_sum_y,
        "feasible": feasible,
        "greens_s": [
            {"id": a["id"], "green_s": g} for a, g in zip(approaches, greens)
        ],
        "warning": (
            None
            if feasible
            else "sum(y) exceeds 0.85: fixed-time plan likely oversaturated; "
            "consider actuated control or demand management (section 5.7)."
        ),
    }


def webster_uniform_delay(
    flow_vph: float,
    saturation_vph: float,
    green_s: float,
    cycle_s: float,
    *,
    lost_time_s: float = 0.0,
) -> float:
    """Webster uniform control delay per vehicle (seconds).

    d1 = 0.5 * C * (1 - g/C)^2 / (1 - min(1, X) * g/C)
    with X the degree of saturation v/c = q / (s * g/C).
    This is the first (uniform) term only; it does not model random or
    oversaturation delay, matching the prototype's simplified scope.
    """
    if cycle_s <= 0 or green_s < 0 or green_s > cycle_s:
        raise ValueError("Require 0 <= green_s <= cycle_s and cycle_s > 0.")
    if lost_time_s < 0 or lost_time_s >= cycle_s:
        raise ValueError("Invalid lost time.")
    if flow_vph < 0 or saturation_vph <= 0:
        raise ValueError("Invalid flow/saturation values.")
    g_c = green_s / cycle_s
    capacity_vph = saturation_vph * g_c
    if capacity_vph <= 0:
        return float("inf")
    x = flow_vph / capacity_vph
    denom = 1.0 - min(1.0, x) * g_c
    if denom <= 0:
        return float("inf")
    return 0.5 * cycle_s * (1.0 - g_c) ** 2 / denom


def evaluate_plan(
    approaches: Sequence[dict[str, Any]],
    plan: dict[str, Any],
) -> list[dict[str, Any]]:
    """Attach uniform delay and degree of saturation to each approach."""
    rows = []
    for approach, green in zip(approaches, plan["greens_s"]):
        g = green["green_s"]
        delay = webster_uniform_delay(
            approach["flow_vph"],
            approach["saturation_vph"],
            g,
            plan["cycle_s"],
            lost_time_s=plan["lost_time_s"],
        )
        cap = approach["saturation_vph"] * (g / plan["cycle_s"])
        rows.append(
            {
                "id": approach["id"],
                "green_s": g,
                "degree_of_saturation": (
                    approach["flow_vph"] / cap if cap > 0 else float("inf")
                ),
                "uniform_delay_s": delay,
            }
        )
    return rows


def green_wave_offsets(
    distances_m: list[float],
    speed_mps: float,
    cycle_s: float,
    weights: list[float] | None = None,
) -> dict:
    """Closed-form green-wave offsets (§5.6 simplified, MVP).

    Travel time tau_i = d_i / v between consecutive junctions. Ideal offset
    aligns greens: theta_{i+1} = theta_i + tau_i (mod C). We report offsets
    modulo cycle and the two-way imbalance (min distance of tau+tau' to a
    multiple of C), which the spec shows cannot be fully removed by C alone.
    """
    if speed_mps <= 0 or cycle_s <= 0:
        raise ValueError("speed and cycle must be positive.")
    if not distances_m:
        return {"offsets_s": [], "note": "no links"}
    if weights is None:
        weights = [1.0] * len(distances_m)
    if len(weights) != len(distances_m):
        raise ValueError("weights length mismatch")
    taus = [d / speed_mps for d in distances_m]
    offsets = []
    acc = 0.0
    for tau in taus:
        offsets.append(acc % cycle_s)
        acc += tau
    # two-way imbalance per link: residual of tau to nearest multiple of C
    imbalance = []
    for tau, w in zip(taus, weights):
        k = round(tau / cycle_s)
        resid = abs(tau - k * cycle_s)
        imbalance.append({"tau_s": tau, "weight": w, "min_deviation_s": resid})
    total_dev = sum(w * i["min_deviation_s"] for w, i in zip(weights, imbalance))
    return {
        "offsets_s": offsets,
        "link_travel_times_s": taus,
        "two_way_imbalance": imbalance,
        "weighted_total_deviation_s": total_dev,
        "note": "U: closed-form only; full MAXBAND MILP deferred (P5).",
    }


def max_pressure_step(
    node_occupancy: dict[str, float],
    link_occupancy: dict[str, float],
    movements: list[dict],
    capacity_per_step: dict[str, float] | None = None,
) -> dict:
    """One max-pressure (Varaiya) signal phase selection (§5, MBP-lite).

    For each permitted movement (from_link -> to_link at node), pressure =
    occupancy(from_link) - occupancy(to_link). Greedily activate movements
    with positive pressure difference, respecting per-link outflow capacity.
    movements: [{"id", "from", "to", "node"}].
    Returns chosen movements and per-movement pressures (U/simplified — no
    queue spillback dynamics, no minimum green).
    """
    cap = capacity_per_step or {}
    scored = []
    for mv in movements:
        frm, to = mv["from"], mv["to"]
        p_from = link_occupancy.get(frm, 0.0)
        p_to = link_occupancy.get(to, 0.0)
        pressure = p_from - p_to
        scored.append({**mv, "pressure": pressure})
    scored.sort(key=lambda m: m["pressure"], reverse=True)
    used_from: dict[str, float] = {}
    chosen = []
    for mv in scored:
        if mv["pressure"] <= 0:
            break
        frm = mv["from"]
        remaining = cap.get(frm, float("inf")) - used_from.get(frm, 0.0)
        if remaining <= 0:
            continue
        flow = min(mv["pressure"], remaining)
        chosen.append({"id": mv["id"], "flow": flow, "pressure": mv["pressure"]})
        used_from[frm] = used_from.get(frm, 0.0) + flow
    return {
        "chosen": chosen,
        "all_pressures": scored,
        "note": (
            "Max-pressure greedy phase; ignores spillback coupling and "
            "minimum-green constraints (MBP deferred). U."
        ),
    }


def max_pressure_schedule(
    movements: list[dict],
    link_storage: dict[str, float],
    capacity_per_step: dict[str, float],
    n_steps: int,
    min_green_steps: int = 2,
    demand_inflow: dict[str, float] | None = None,
) -> dict:
    """Multi-step max-pressure (Varaiya) with spillback + min green (§5, MBP-lite).

    Each step: occupancy evolves as occ' = occ + inflow - outflow.
    Spillback: a movement can only send into a downstream link while that
    link's occupancy < storage (receiving constraint).
    Min green: the active movement set is held for min_green_steps before
    re-optimizing.

    movements: [{"id","from","to","node"}]
    Returns per-step chosen flows + occupancy trace.
    """
    if n_steps < 1 or min_green_steps < 1:
        raise ValueError("n_steps, min_green_steps >= 1")
    demand = demand_inflow or {}
    occ = {lid: 0.0 for lid in set(link_storage) | {m["from"] for m in movements} | {m["to"] for m in movements}}
    active_ids: set[str] = set()
    green_left = 0
    trace = []

    for step in range(n_steps):
        # natural inflow at origin links
        for lid, d in demand.items():
            occ[lid] = occ.get(lid, 0.0) + d

        # candidate pressures
        scored = []
        for mv in movements:
            frm, to = mv["from"], mv["to"]
            # spillback: downstream must have receiving room
            room = link_storage.get(to, float("inf")) - occ.get(to, 0.0)
            if room <= 0:
                continue
            pressure = occ.get(frm, 0.0) - occ.get(to, 0.0)
            scored.append((pressure, mv))
        scored.sort(key=lambda x: x[0], reverse=True)

        # greedy candidate set under spillback + per-from capacity
        cand_ids: set[str] = set()
        used_from: dict[str, float] = {}
        for pressure, mv in scored:
            if pressure <= 0:
                break
            frm = mv["from"]
            if used_from.get(frm, 0.0) >= capacity_per_step.get(frm, float("inf")):
                continue
            cand_ids.add(mv["id"])
            used_from[frm] = used_from.get(frm, 0.0) + 1.0

        if green_left > 0:
            chosen_ids = active_ids  # hold phase
            green_left -= 1
        else:
            chosen_ids = cand_ids
            active_ids = cand_ids
            green_left = min_green_steps - 1

        # execute flows for chosen movements
        outflow: dict[str, float] = {}
        for mv in movements:
            if mv["id"] not in chosen_ids:
                continue
            frm, to = mv["from"], mv["to"]
            room = max(0.0, link_storage.get(to, float("inf")) - occ.get(to, 0.0))
            supply = max(0.0, occ.get(frm, 0.0))
            cap = capacity_per_step.get(frm, float("inf"))
            flow = min(supply, room, cap)
            if flow > 0:
                occ[frm] = occ.get(frm, 0.0) - flow
                occ[to] = occ.get(to, 0.0) + flow
                outflow[mv["id"]] = flow

        trace.append(
            {
                "step": step,
                "active": sorted(chosen_ids),
                "flows": outflow,
                "occupancy": dict(occ),
            }
        )
    return {
        "trace": trace,
        "final_occupancy": dict(occ),
        "note": (
            "Max-pressure with spillback (downstream storage limit) and "
            "min-green hold. Still no route-choice/turning costs. U."
        ),
    }
