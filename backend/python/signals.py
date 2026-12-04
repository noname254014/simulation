"""MOD-SIG: fixed-time signal timing with Webster's method (section 5).

Implements the classic Webster (1958) capacity-based green split:
g_i = C * y_i / sum(y), y_i = q_i / s_i, guarded by the sum-of-saturated-
flows rule (sum y <= ~0.85 for a feasible fixed plan) and the uniform
control delay approximation. Parameters are synthetic placeholders.
"""

from __future__ import annotations

import math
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


def round_greens_largest_remainder(
    greens_float: Sequence[float], ids: Sequence[str] | None = None
) -> list[dict[str, Any]]:
    """Round green seconds to integers keeping sum exact (spec 5.4).

    Floor each green, then hand out remaining seconds to the largest
    fractional parts (ties by index order, deterministic). Spec example:
    (26.83, 19.17) -> floor (26,19), remainders (0.83,0.17) -> (27,19).
    """
    if not greens_float:
        return []
    vals = [float(g) for g in greens_float]
    if any(v < 0 or not math.isfinite(v) for v in vals):
        raise ValueError("greens must be finite and non-negative.")
    total_target = int(round(math.fsum(vals)))
    floors = [math.floor(v) for v in vals]
    fracs = [v - math.floor(v) for v in vals]
    remaining = total_target - sum(floors)
    order = sorted(range(len(vals)), key=lambda i: (-fracs[i], i))
    out = list(floors)
    for i in order[: max(0, remaining)]:
        out[i] += 1
    if ids is None:
        ids = [str(i) for i in range(len(vals))]
    if len(ids) != len(vals):
        raise ValueError("ids length mismatch.")
    return [{"id": ids[i], "green_s": out[i]} for i in range(len(vals))]


def adaptive_webster_segments(
    flow_windows: Sequence[Sequence[dict[str, Any]]],
    *,
    cycle_s: float,
    lost_time_s: float,
    t_plan_s: float = 900.0,
    delta_c_min_s: float = 5.0,
    max_sum_y: float = 0.85,
) -> list[dict[str, Any]]:
    """Light adaptation (spec 5.4, optional P5): recompute Webster per
    T_plan window from window flows; a new plan is emitted only when the
    optimal cycle changes by more than delta_c_min_s (anti-chatter deadband).

    flow_windows: list of windows, each a list of {id, flow_vph,
    saturation_vph}. Cycle is chosen per window as C = L + sum(critical
    delays) approximated by scanning [C_min, C_max] is out of scope; here we
    use a fixed candidate cycle per window supplied via 'cycle_s' key or the
    function argument. Plans are merged while |dC| <= deadband.
    Returns segments [{start_window, cycle_s, greens_s, sum_y}].
    """
    segments: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for w, approaches in enumerate(flow_windows):
        c = cycle_s
        plan = webster_plan(
            approaches, cycle_s=c, lost_time_s=lost_time_s, max_sum_y=max_sum_y
        )
        if current is None or abs(plan["cycle_s"] - current["cycle_s"]) > delta_c_min_s:
            if current is not None:
                segments.append(current)
            current = {
                "start_window": w,
                "cycle_s": plan["cycle_s"],
                "lost_time_s": lost_time_s,
                "greens_s": plan["greens_s"],
                "sum_y": plan["sum_y"],
                "feasible": plan["feasible"],
            }
        # else: hold previous plan (deadband)
    if current is not None:
        segments.append(current)
    return {
        "segments": segments,
        "t_plan_s": t_plan_s,
        "delta_c_min_s": delta_c_min_s,
        "note": ("U: fixed candidate cycle per window; Webster recomputed on "
                 "smoothed flows; plan changes gated by |dC| deadband."),
    }


def phase_pressures_mp(
    occupancy: dict[str, float],
    phases: Sequence[Sequence[dict[str, str]]],
    turning: dict[str, dict[str, float]] | None = None,
) -> list[dict[str, Any]]:
    """Max-pressure phase pressures Pi_phi = sum_(i,j) w_ij (spec 5.5).

    w_ij = x_i - sum_k beta_jk * x_k, where (i,j) is a movement from link i
    to link j and beta_jk are turning proportions at the end of j
    (x_k = 0 for exit links). `phases` is a list of phases; each phase is a
    list of movement dicts {"from","to"}. Returns per-phase pressure and
    argmax. s_ij weights default to 1 (lane-group saturation, U).
    """
    turn = turning or {}

    def downstream_sum(link: str) -> float:
        props = turn.get(link, {})
        return sum(beta * occupancy.get(k, 0.0) for k, beta in props.items())

    out = []
    for pi, phase in enumerate(phases):
        pi_val = 0.0
        for mv in phase:
            i, j = mv["from"], mv["to"]
            x_i = occupancy.get(i, 0.0)
            w = x_i - downstream_sum(j)
            pi_val += w  # s_ij = 1 placeholder
        out.append({"phase": pi, "pressure": pi_val, "movements": len(phase)})
    best = max(range(len(out)), key=lambda i: out[i]["pressure"]) if out else None
    return {
        "phases": out,
        "argmax_phase": best,
        "note": "Pi_phi per spec 5.5; s_ij=1 (U); occupancies in PCU.",
    }


def mp60_decide(
    current_phase: int | None,
    phase_pressures: Sequence[float],
    *,
    min_green_met: bool,
    delta: float = 0.1,
) -> dict[str, Any]:
    """MP-60 decision rule (spec 5.5): keep current phase unless the best
    alternative pressure exceeds (1+delta) * current pressure AND minimum
    green has elapsed. Deterministic, evaluated once per sync step.
    """
    if not phase_pressures:
        raise ValueError("phase_pressures must be non-empty.")
    best = max(range(len(phase_pressures)), key=lambda i: phase_pressures[i])
    pi_star = phase_pressures[best]
    if current_phase is None:
        return {"switch": True, "phase": best, "reason": "no current phase"}
    pi_cur = phase_pressures[current_phase]
    if not min_green_met:
        return {"switch": False, "phase": current_phase, "reason": "min green"}
    if pi_star > (1.0 + delta) * pi_cur:
        return {"switch": True, "phase": best, "reason": "pressure gain", "delta": delta}
    return {"switch": False, "phase": current_phase, "reason": "below deadband"}


def green_wave_two_way(
    distances_m: Sequence[float],
    speed_mps: float,
    c_min_s: float,
    c_max_s: float,
    weights: Sequence[float] | None = None,
    n_scan: int = 200,
) -> dict[str, Any]:
    """Two-way green-wave closed form + cycle scan (spec 5.6, MVP).

    Per link i with one-way travel time tau_i = d_i/v, the two-way
    round-trip mismatch is the distance from 2*tau_i to the nearest
    multiple of C: dev_i(C) = min_k |2 tau_i - k C|. Scans C in
    [c_min_s, c_max_s] and returns the minimizer of the weighted total.
    Spec consequence (C): for d=(400,600) m, v=13.9 m/s, C=60 s the
    deviations are (2.44, 26.34) s and the weighted total is invariant
    (~28.78 s) over C in [57.6, 86.3] s.
    """
    if speed_mps <= 0 or c_min_s <= 0 or c_max_s < c_min_s:
        raise ValueError("bad speed/cycle range.")
    if not distances_m:
        return {"best_cycle_s": None, "note": "no links"}
    if weights is None:
        weights = [1.0] * len(distances_m)
    if len(weights) != len(distances_m):
        raise ValueError("weights length mismatch.")
    taus = [d / speed_mps for d in distances_m]

    def dev(tau: float, c: float) -> float:
        k = round(2.0 * tau / c)
        return abs(2.0 * tau - k * c)

    best = None
    for s in range(n_scan + 1):
        c = c_min_s + (c_max_s - c_min_s) * s / n_scan
        total = sum(w * dev(t, c) for w, t in zip(weights, taus))
        if best is None or total < best[0]:
            best = (total, c)
    c_best = best[1]
    deviations = [dev(t, c_best) for t in taus]
    return {
        "best_cycle_s": c_best,
        "weighted_total_deviation_s": best[0],
        "per_link": [
            {"tau_s": t, "round_trip_s": 2 * t, "deviation_s": dv}
            for t, dv in zip(taus, deviations)
        ],
        "note": ("Closed-form two-way scan (spec 5.6); full MAXBAND MILP "
                 "deferred to P5; U: progression speed assumed steady."),
    }
