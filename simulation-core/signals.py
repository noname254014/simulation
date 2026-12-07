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
    *,
    reverse_speed_mps: float | None = None,
    forward_priority: float = 1.0,
) -> dict:
    """Closed-form green-wave offsets (§5.6, MVP closed form).

    Travel time tau_i = d_i / v between consecutive junctions; the ideal one-way offset is
    theta_{i+1} = theta_i + tau_i (mod C).  For two-way progression the forward/reverse
    errors satisfy eps_f + eps_r = -r_i (mod C), with r_i the signed residual of the
    round trip tau_i + tau'_i to the nearest multiple of C, so the pair mismatch is at least
    |r_i| and C alone cannot remove it (§5.6).  ``forward_priority`` p in [0, 1] splits the
    unavoidable error: eps_f = -(1-p) r, eps_r = -p r (p = 1: perfect forward wave).

    ``offsets_s`` keeps one entry per link (offset at its upstream junction);
    ``node_offsets_s`` has n_links + 1 entries (all junctions).
    """
    if speed_mps <= 0 or cycle_s <= 0:
        raise ValueError("speed and cycle must be positive.")
    if not 0.0 <= forward_priority <= 1.0:
        raise ValueError("forward_priority must be in [0, 1].")
    v_back = speed_mps if reverse_speed_mps is None else reverse_speed_mps
    if v_back <= 0:
        raise ValueError("reverse speed must be positive.")
    if not distances_m:
        return {"offsets_s": [], "node_offsets_s": [0.0], "note": "no links"}
    if any(d <= 0 for d in distances_m):
        raise ValueError("distances must be positive.")
    if weights is None:
        weights = [1.0] * len(distances_m)
    if len(weights) != len(distances_m):
        raise ValueError("weights length mismatch")
    taus = [d / speed_mps for d in distances_m]
    taus_back = [d / v_back for d in distances_m]
    imbalance = []
    node_offsets = [0.0]
    acc = 0.0
    for tau, tau_b, w in zip(taus, taus_back, weights):
        res = two_way_residual(tau + tau_b, cycle_s)
        r = res["residual_s"]
        eps_f = -(1.0 - forward_priority) * r
        eps_r = -forward_priority * r
        acc += tau + eps_f
        node_offsets.append(acc % cycle_s)
        imbalance.append({
            "tau_s": tau,
            "tau_reverse_s": tau_b,
            "round_trip_s": tau + tau_b,
            "weight": w,
            "min_deviation_s": res["min_deviation_s"],
            "forward_error_s": eps_f,
            "reverse_error_s": eps_r,
        })
    total_dev = sum(w * i["min_deviation_s"] for w, i in zip(weights, imbalance))
    return {
        "offsets_s": node_offsets[:-1],
        "node_offsets_s": node_offsets,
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


# ======================================================================================
# DOC-02 §5 completion: Webster C_o, integer rounding, two-component delay, explicit
# green windows, phase-based max-pressure (MP-60) and round-trip green-wave imbalance.
# ======================================================================================
_ROUND_EPS = 1.0e-9


def critical_flow_ratio(phases: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Y = sum over phases of max_{i in phase} y_i  (§5.1).

    ``phases``: [{"id", "y"}] or [{"id", "groups": [{"flow_vph", "saturation_vph"}, ...]}].
    """
    if not phases:
        raise ValueError("phases must be non-empty.")
    ys: list[float] = []
    for ph in phases:
        if "y" in ph:
            y = float(ph["y"])
            if y < 0.0 or y != y:
                raise ValueError("phase y must be a non-negative number.")
        else:
            groups = ph.get("groups") or []
            if not groups:
                raise ValueError("phase needs 'y' or non-empty 'groups'.")
            y = max(flow_ratio(g["flow_vph"], g["saturation_vph"]) for g in groups)
        ys.append(y)
    return {"phase_y": ys, "critical_sum_y": sum(ys)}


def webster_optimal_cycle(
    sum_y: float,
    lost_time_s: float,
    *,
    c_min_s: float = 40.0,
    c_max_s: float = 120.0,
) -> dict[str, Any]:
    """Webster (1958) optimal cycle C_o = (1.5 L + 5) / (1 - Y)  (§5.2).

    Valid for Y < 1 - (1.5 L + 5) / C_max.  Outside that domain C_o > C_max, the cycle
    is pinned to C_max and ``oversaturated`` is set (C_o must then not be read as optimal).
    A C_o below C_min is raised to C_min (flag ``clamped_to_c_min``).
    """
    if not (0.0 < c_min_s <= c_max_s):
        raise ValueError("Require 0 < c_min_s <= c_max_s.")
    if lost_time_s < 0.0 or lost_time_s >= c_min_s:
        raise ValueError("Require 0 <= lost_time_s < c_min_s.")
    if sum_y < 0.0 or sum_y != sum_y:
        raise ValueError("sum_y must be a non-negative number.")
    y_limit = 1.0 - (1.5 * lost_time_s + 5.0) / c_max_s
    c_o = float("inf") if sum_y >= 1.0 else (1.5 * lost_time_s + 5.0) / (1.0 - sum_y)
    oversaturated = sum_y >= y_limit  # equivalent to C_o >= C_max
    clamped_min = (not oversaturated) and c_o < c_min_s
    if oversaturated:
        cycle = c_max_s
    elif clamped_min:
        cycle = c_min_s
    else:
        cycle = c_o
    return {
        "optimal_cycle_s": c_o,
        "cycle_s": cycle,
        "y_limit": y_limit,
        "oversaturated": oversaturated,
        "clamped_to_c_min": clamped_min,
    }


def round_largest_remainder(values: Sequence[float], total: int) -> list[int]:
    """Round non-negative ``values`` to integers that sum exactly to ``total`` (§5.4).

    Floor everything, then give the missing units to the largest fractional remainders
    (ties: lower index first, so the result is deterministic).
    """
    if int(total) != total or total < 0:
        raise ValueError("total must be a non-negative integer.")
    if any(v < 0.0 or v != v for v in values):
        raise ValueError("values must be non-negative numbers.")
    if abs(sum(values) - total) > 1.0e-6 * max(1.0, float(total)):
        raise ValueError("values must sum to total before rounding.")
    floors = [int(v // 1.0) for v in values]
    missing = int(total) - sum(floors)
    order = sorted(range(len(values)), key=lambda i: (-(values[i] - floors[i]), i))
    out = list(floors)
    for i in order[:missing]:
        out[i] += 1
    return out


def webster_fixed_time_plan(
    phases: Sequence[dict[str, Any]],
    lost_time_s: float,
    *,
    c_min_s: float = 40.0,
    c_max_s: float = 120.0,
    g_min_s: float = 0.0,
    integer_seconds: bool = False,
) -> dict[str, Any]:
    """Fixed-time plan from the critical flow ratios (§5.2, §5.4).

    C = C_o (or C_max when oversaturated); g_i = y_i/Y (C - L) per critical phase;
    lambda_i = g_i / C; X_i = y_i / lambda_i (equal for every critical phase when C = C_o).
    ``integer_seconds`` rounds C half-up and the greens by largest remainder so that
    sum g_i = C - L holds exactly.
    """
    crit = critical_flow_ratio(phases)
    ys, big_y = crit["phase_y"], crit["critical_sum_y"]
    cyc = webster_optimal_cycle(big_y, lost_time_s, c_min_s=c_min_s, c_max_s=c_max_s)
    cycle = cyc["cycle_s"]
    if integer_seconds:
        cycle = float(min(max(int(cycle + 0.5), int(-(-c_min_s // 1))), int(c_max_s // 1)))
        if lost_time_s >= cycle:
            raise ValueError("lost time must stay below the rounded cycle.")
    usable = cycle - lost_time_s
    raw = [usable * y / big_y if big_y > 0.0 else usable / len(ys) for y in ys]
    if integer_seconds:
        total = int(usable + 0.5)
        if abs(usable - total) > 1.0e-9:
            raise ValueError("integer_seconds requires an integer lost time.")
        greens = [float(g) for g in round_largest_remainder(raw, total)]
    else:
        greens = raw
    rows = []
    for ph, y, g in zip(phases, ys, greens):
        lam = g / cycle
        rows.append({
            "id": ph.get("id"),
            "y": y,
            "green_s": g,
            "lambda": lam,
            "degree_of_saturation": (y / lam) if lam > 0.0 else float("inf"),
            "below_g_min": g < g_min_s - _ROUND_EPS,
        })
    return {
        "cycle_s": cycle,
        "lost_time_s": lost_time_s,
        "usable_green_s": usable,
        "critical_sum_y": big_y,
        "optimal_cycle_s": cyc["optimal_cycle_s"],
        "oversaturated": cyc["oversaturated"],
        "clamped_to_c_min": cyc["clamped_to_c_min"],
        "y_limit": cyc["y_limit"],
        "phases": rows,
        "integer_seconds": integer_seconds,
    }


def webster_delay_components(
    flow_vph: float, saturation_vph: float, green_s: float, cycle_s: float
) -> dict[str, float]:
    """Webster (1958) delay per PCU: uniform d1 and random d2 (§5.3, q in PCU/s).

    d1 = C (1-lambda)^2 / (2 (1 - min(1,X) lambda));  d2 = X^2 / (2 q (1-X)), X < 1.
    d2 is analytic-test-only: the simulation never adds it (CTM already carries it).
    """
    d1 = webster_uniform_delay(flow_vph, saturation_vph, green_s, cycle_s)
    lam = green_s / cycle_s
    cap = saturation_vph * lam
    x = flow_vph / cap if cap > 0.0 else float("inf")
    q_s = flow_vph / 3600.0
    d2 = x * x / (2.0 * q_s * (1.0 - x)) if (x < 1.0 and q_s > 0.0) else (0.0 if q_s == 0.0 else float("inf"))
    return {"d1_s": d1, "d2_s": d2, "total_s": d1 + d2, "degree_of_saturation": x, "lambda": lam}


def webster_mean_delay(
    phases: Sequence[dict[str, Any]], lost_time_s: float, cycle_s: float
) -> float:
    """Flow-weighted mean of d1 + d2 over the critical phases, greens g_i = y_i/Y (C-L).

    ``phases``: [{"id", "flow_vph", "saturation_vph"}].  Returns inf when any X >= 1.
    """
    ys = [flow_ratio(p["flow_vph"], p["saturation_vph"]) for p in phases]
    big_y = sum(ys)
    usable = cycle_s - lost_time_s
    if usable <= 0.0 or big_y <= 0.0:
        raise ValueError("Require cycle_s > lost_time_s and positive flow.")
    num = den = 0.0
    for p, y in zip(phases, ys):
        g = usable * y / big_y
        comp = webster_delay_components(p["flow_vph"], p["saturation_vph"], g, cycle_s)
        if comp["total_s"] == float("inf"):
            return float("inf")
        num += p["flow_vph"] * comp["total_s"]
        den += p["flow_vph"]
    return num / den


def webster_numeric_optimal_cycle(
    phases: Sequence[dict[str, Any]], lost_time_s: float, *, c_hi_s: float = 200.0
) -> dict[str, float]:
    """Cycle minimising the mean two-component delay (reference for TST-MMS-08).

    Dense scan (0.01 s) over the stable range C > L/(1-Y), then golden-section refinement.
    """
    ys = [flow_ratio(p["flow_vph"], p["saturation_vph"]) for p in phases]
    big_y = sum(ys)
    if big_y >= 1.0:
        raise ValueError("No stable cycle exists for Y >= 1.")
    lo = lost_time_s / (1.0 - big_y) + 1.0e-3
    n = int((c_hi_s - lo) / 0.01)
    best_c, best_d = lo, float("inf")
    for k in range(n + 1):
        c = lo + 0.01 * k
        d = webster_mean_delay(phases, lost_time_s, c)
        if d < best_d:
            best_c, best_d = c, d
    a, b = max(lo, best_c - 0.01), min(c_hi_s, best_c + 0.01)
    inv_phi = (5.0 ** 0.5 - 1.0) / 2.0
    for _ in range(60):
        c1, c2 = b - inv_phi * (b - a), a + inv_phi * (b - a)
        if webster_mean_delay(phases, lost_time_s, c1) < webster_mean_delay(phases, lost_time_s, c2):
            b = c2
        else:
            a = c1
    c_star = 0.5 * (a + b)
    return {"cycle_s": c_star, "mean_delay_s": webster_mean_delay(phases, lost_time_s, c_star)}


def green_fractions(
    cycle_s: float,
    green_s: float,
    *,
    n_steps: int,
    dt_s: float = 5.0,
    start_time_s: float = 0.0,
    t0_s: float = 0.0,
    offset_s: float = 0.0,
    phase_start_s: float = 0.0,
) -> list[float]:
    """Explicit green windows: gamma_i(t_k) = |G_eff ∩ [t_k, t_k+dt)| / dt  (§5.4).

    G_eff = { t : ((t - t0 - offset - phase_start) mod C) in [0, g) }.  The overlap is exact,
    so sum_k gamma_k * dt = g over any whole cycle aligned to the steps (TST-UNIT-06).
    """
    if cycle_s <= 0.0 or dt_s <= 0.0 or n_steps < 0:
        raise ValueError("Require cycle_s > 0, dt_s > 0, n_steps >= 0.")
    if not (0.0 <= green_s <= cycle_s):
        raise ValueError("Require 0 <= green_s <= cycle_s.")
    origin = t0_s + offset_s + phase_start_s
    out: list[float] = []
    for k in range(n_steps):
        a = start_time_s + k * dt_s
        b = a + dt_s
        m_lo = int((a - origin - green_s) // cycle_s)
        m_hi = int((b - origin) // cycle_s)
        overlap = 0.0
        for m in range(m_lo, m_hi + 1):
            w0 = origin + m * cycle_s
            lo, hi = max(a, w0), min(b, w0 + green_s)
            if hi > lo:
                overlap += hi - lo
        out.append(min(1.0, overlap / dt_s))
    return out


def max_pressure_phase(
    phases: dict[str, Sequence[dict[str, Any]]],
    queues: dict[str, float],
    *,
    turn_ratios: dict[str, dict[str, float]] | None = None,
    current_phase: str | None = None,
    hysteresis: float = 0.1,
    min_green_met: bool = True,
) -> dict[str, Any]:
    """Phase-level max-pressure, MP-60 variant (§5.5).

    w_ij = x_i - sum_k beta_jk x_k,  Pi_phi = sum_{(i,j) in phi} s_ij w_ij,  phi* = argmax Pi.
    A movement is {"from": i, "to": j | None, "s": s_ij (default 1)}.  If ``j`` has an entry in
    ``turn_ratios`` the downstream term is sum_k beta_jk x_k; otherwise it is x_j (beta = 1);
    ``to`` = None is an exit link (x = 0).  MP-60: with ``current_phase`` set, switch only when
    Pi* > (1 + hysteresis) Pi_current and the minimum green is met.  Ties go to the lowest id.
    """
    if not phases:
        raise ValueError("phases must be non-empty.")
    if hysteresis < 0.0:
        raise ValueError("hysteresis must be >= 0.")
    if current_phase is not None and current_phase not in phases:
        raise ValueError("current_phase is not one of the phases.")
    betas = turn_ratios or {}
    for j, split in betas.items():
        if any(b < 0.0 for b in split.values()) or sum(split.values()) > 1.0 + 1.0e-9:
            raise ValueError(f"turn ratios of link {j!r} must be >= 0 and sum to <= 1.")
    pressures: dict[str, float] = {}
    detail: dict[str, list[dict[str, Any]]] = {}
    for pid in sorted(phases):
        total = 0.0
        rows = []
        for mv in phases[pid]:
            x_i = float(queues.get(mv["from"], 0.0))
            j = mv.get("to")
            if j is None:
                downstream = 0.0
            elif j in betas:
                downstream = sum(b * float(queues.get(k, 0.0)) for k, b in betas[j].items())
            else:
                downstream = float(queues.get(j, 0.0))
            s_ij = float(mv.get("s", 1.0))
            w = x_i - downstream
            total += s_ij * w
            rows.append({"from": mv["from"], "to": j, "s": s_ij, "w": w})
        pressures[pid] = total
        detail[pid] = rows
    argmax = max(sorted(pressures), key=lambda p: pressures[p])
    selected, held = argmax, None
    if current_phase is not None and argmax != current_phase:
        if not min_green_met:
            selected, held = current_phase, "min_green"
        elif not pressures[argmax] > (1.0 + hysteresis) * pressures[current_phase]:
            selected, held = current_phase, "hysteresis"
    return {
        "selected_phase": selected,
        "argmax_phase": argmax,
        "pressures": pressures,
        "movements": detail,
        "switched": current_phase is not None and selected != current_phase,
        "held_reason": held,
    }


def two_way_residual(round_trip_s: float, cycle_s: float) -> dict[str, float]:
    """Signed residual of the round-trip time to the nearest multiple of C (§5.6).

    eps_f + eps_r = -r  (mod C), so the two-way mismatch of a node pair is at least |r|.
    """
    if cycle_s <= 0.0:
        raise ValueError("cycle_s must be positive.")
    m = int(round_trip_s / cycle_s + 0.5)
    r = round_trip_s - m * cycle_s
    return {"nearest_multiple": float(m), "residual_s": r, "min_deviation_s": abs(r)}


def green_wave_cycle_sweep(
    distances_m: Sequence[float],
    speed_mps: float,
    cycles_s: Sequence[float],
    weights: Sequence[float] | None = None,
    *,
    reverse_speed_mps: float | None = None,
) -> dict[str, Any]:
    """Weighted two-way deviation  sum_i w_i |r_i(C)|  for each candidate cycle (§5.6)."""
    if speed_mps <= 0.0 or not cycles_s:
        raise ValueError("Require positive speed and a non-empty cycle list.")
    v_back = speed_mps if reverse_speed_mps is None else reverse_speed_mps
    if v_back <= 0.0:
        raise ValueError("reverse speed must be positive.")
    w = list(weights) if weights is not None else [1.0] * len(distances_m)
    if len(w) != len(distances_m):
        raise ValueError("weights length mismatch")
    rows = []
    for c in cycles_s:
        total = sum(
            wi * two_way_residual(d / speed_mps + d / v_back, c)["min_deviation_s"]
            for d, wi in zip(distances_m, w)
        )
        rows.append({"cycle_s": float(c), "weighted_total_deviation_s": total})
    best = min(rows, key=lambda r: (r["weighted_total_deviation_s"], r["cycle_s"]))
    return {"sweep": rows, "best": best}
