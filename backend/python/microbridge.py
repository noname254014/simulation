"""MOD-TRFM: microscopic IDM car-following and MOBIL lane change (§3.7).

IDM (Treiber-Hennecke-Helbing): exact formulas from the spec, including the
s* gap, equilibrium spacing/density, semi-implicit Euler integration with
dt_mu = 0.5 s and emergency deceleration clamp b_max.

MOBIL: safety criterion a_tilde_n >= -b_safe and incentive
(a_tilde_c - a_c) + p * [(a_tilde_n - a_n) + (a_tilde_o - a_o)] > a_th + a_bias.

All parameters are U/placeholder pending calibration (ASM-13).
"""

from __future__ import annotations

import math
from typing import Any


DEFAULT_IDM = {
    "v0": 13.9,      # m/s desired speed
    "T": 1.2,        # s safe time headway
    "a": 1.2,        # m/s^2 max accel
    "b": 1.8,        # m/s^2 comfortable decel
    "s0": 2.0,       # m min gap at standstill
    "delta": 4.0,    # accel exponent
    "l_veh": 5.0,    # m vehicle length
    "b_max": 9.0,    # m/s^2 emergency decel clamp
}


def idm_acceleration(
    v: float,
    v_lead: float,
    gap: float,
    params: dict[str, float] | None = None,
) -> float:
    """IDM acceleration for follower at speed v behind leader at v_lead.

    gap is the front-to-rear spacing s in metres (inf = free road).
    Returns acceleration clamped below by -b_max.
    """
    p = {**DEFAULT_IDM, **(params or {})}
    dv = v - v_lead
    if math.isinf(gap):
        s_star = p["s0"] + max(0.0, v * p["T"])
        s_term = 0.0
    else:
        s_star = p["s0"] + max(
            0.0, v * p["T"] + v * dv / (2.0 * math.sqrt(p["a"] * p["b"]))
        )
        s_term = (s_star / gap) ** 2 if gap > 0 else float("inf")
    accel = p["a"] * (1.0 - (v / p["v0"]) ** p["delta"] - s_term)
    return max(-p["b_max"], accel)


def idm_equilibrium_spacing(v: float, params: dict[str, float] | None = None) -> float:
    """Equilibrium gap s_e(v) where IDM acceleration is zero."""
    p = {**DEFAULT_IDM, **(params or {})}
    denom = math.sqrt(max(1e-12, 1.0 - (v / p["v0"]) ** p["delta"]))
    return (p["s0"] + v * p["T"]) / denom


def idm_equilibrium_flow(v: float, params: dict[str, float] | None = None) -> float:
    """Equilibrium flow per lane in veh/h at speed v."""
    p = {**DEFAULT_IDM, **(params or {})}
    s_e = idm_equilibrium_spacing(v, p)
    return v / (s_e + p["l_veh"]) * 3600.0


def idm_jam_density(params: dict[str, float] | None = None) -> float:
    """Jam density in veh/km: 1/(s0 + l_veh)."""
    p = {**DEFAULT_IDM, **(params or {})}
    return 1000.0 / (p["s0"] + p["l_veh"])


def idm_equilibrium_capacity(
    params: dict[str, float] | None = None,
) -> tuple[float, float]:
    """Return the IDM equilibrium capacity (veh/h/lane) and its speed (m/s)."""
    p = {**DEFAULT_IDM, **(params or {})}
    lo = max(1e-6, p["v0"] * 1e-5)
    hi = p["v0"] * (1.0 - 1e-7)
    # IDM's equilibrium flow curve is unimodal on (0, v0); golden-section
    # search avoids making the macro/micro compatibility check grid-dependent.
    ratio = (math.sqrt(5.0) - 1.0) / 2.0
    left = hi - ratio * (hi - lo)
    right = lo + ratio * (hi - lo)
    for _ in range(80):
        if idm_equilibrium_flow(left, p) < idm_equilibrium_flow(right, p):
            lo, left = left, right
            right = lo + ratio * (hi - lo)
        else:
            hi, right = right, left
            left = hi - ratio * (hi - lo)
    speed = (lo + hi) / 2.0
    return idm_equilibrium_flow(speed, p), speed


def idm_step(
    v: float,
    x: float,
    v_lead: float,
    gap: float,
    dt: float = 0.5,
    params: dict[str, float] | None = None,
) -> tuple[float, float]:
    """One semi-implicit Euler step; returns (v_new, x_new)."""
    if dt <= 0:
        raise ValueError("dt must be positive.")
    a = idm_acceleration(v, v_lead, gap, params)
    v_new = max(0.0, v + a * dt)
    return v_new, x + v_new * dt


def _idm_for_mobil(v: float, v_lead: float, gap: float) -> float:
    return idm_acceleration(v, v_lead, gap)


def mobil_lane_change(
    *,
    v: float,
    # current lane
    lead_v: float,
    lead_gap: float,
    follower_v: float,
    follower_gap: float,
    # target lane
    t_lead_v: float,
    t_lead_gap: float,
    t_follower_v: float,
    t_follower_gap: float,
    p: float = 0.3,
    b_safe: float = 4.0,
    a_th: float = 0.1,
    a_bias: float = 0.0,
    params: dict[str, float] | None = None,
    follower_present: bool = True,
    target_follower_present: bool = True,
) -> dict[str, Any]:
    """MOBIL incentive/safety check; returns decision plus diagnostics."""
    # Accelerations before the change (current lane)
    a_c = idm_acceleration(v, lead_v, lead_gap, params)
    a_n = (
        idm_acceleration(follower_v, v, follower_gap, params)
        if follower_present else 0.0
    )  # old follower behind us
    a_o = (
        idm_acceleration(t_follower_v, v, t_follower_gap, params)
        if target_follower_present else 0.0
    )  # new follower behind us
    # Hypothetical accelerations after moving to target lane
    a_c_t = idm_acceleration(v, t_lead_v, t_lead_gap, params)
    # The target-lane follower's leader becomes this vehicle after the change.
    a_n_t = (
        idm_acceleration(t_follower_v, v, t_follower_gap, params)
        if target_follower_present else 0.0
    )
    # old follower loses its leader: leader becomes old lead at gap+follower_gap approx
    old_lead_gap_after = lead_gap + follower_gap if not (math.isinf(lead_gap) or math.isinf(follower_gap)) else float("inf")
    a_o_t = (
        idm_acceleration(follower_v, lead_v, old_lead_gap_after, params)
        if follower_present else 0.0
    )

    safety = a_n_t >= -b_safe
    incentive = (a_c_t - a_c) + p * ((a_n_t - a_n) + (a_o_t - a_o))
    change = safety and incentive > a_th + a_bias
    return {
        "change_lane": change,
        "safety_ok": safety,
        "incentive": incentive,
        "threshold": a_th + a_bias,
        "accels": {
            "a_c": a_c, "a_c_target": a_c_t,
            "a_n": a_n, "a_n_target": a_n_t,
            "a_o": a_o, "a_o_target": a_o_t,
        },
        "note": "MOBIL simplified: instant lane change, no mandatory cooldown T_lc.",
    }


def _lane_neighbors(
    vehicles: list[dict[str, float | int]], lane: int, x: float
) -> tuple[dict[str, float | int] | None, dict[str, float | int] | None]:
    ahead = [v for v in vehicles if int(v["lane"]) == lane and float(v["x"]) > x]
    behind = [v for v in vehicles if int(v["lane"]) == lane and float(v["x"]) < x]
    leader = min(ahead, key=lambda v: float(v["x"])) if ahead else None
    follower = max(behind, key=lambda v: float(v["x"])) if behind else None
    return leader, follower


def _front_gap(
    leader: dict[str, float | int] | None,
    x: float,
    params: dict[str, float],
) -> float:
    return (
        max(0.0, float(leader["x"]) - x - params["l_veh"])
        if leader is not None
        else float("inf")
    )


def advance_micro_bridge(
    state: dict[str, Any],
    *,
    length_m: float,
    lanes: int,
    step_seconds: float,
    entry_offer_pcu: float,
    entry_capacity_pcu: float,
    exit_limit: int,
    params: dict[str, float] | None = None,
    allow_entry: bool = True,
    allow_exit: bool = True,
    pause_vehicles: bool = False,
    enable_mobil: bool = True,
) -> dict[str, float | int]:
    """Advance a deterministic car-only IDM/MOBIL bridge for one CTM step.

    A bounded fractional-PCU inlet accumulator converts macro flow to whole cars;
    each car is one PCU (CAR PCE=1). Exits are whole cars gated by macro receiving.
    Sub-stepping remains bounded by IDM's 0.5 s.
    """
    if (
        not math.isfinite(length_m)
        or length_m <= 0
        or lanes < 1
        or not math.isfinite(step_seconds)
        or step_seconds <= 0
        or not math.isfinite(entry_offer_pcu)
        or entry_offer_pcu < 0
        or not math.isfinite(entry_capacity_pcu)
        or entry_capacity_pcu < 0
        or exit_limit < 0
    ):
        raise ValueError("Invalid microscopic bridge geometry or boundary flow.")
    p = {**DEFAULT_IDM, **(params or {})}
    vehicles: list[dict[str, float | int]] = state["vehicles"]
    if pause_vehicles:
        for vehicle in vehicles:
            vehicle["v"] = 0.0
        return {
            "entries": 0,
            "entry_flow_pcu": 0.0,
            "entry_queue_pcu": float(state.get("entry_queue_pcu", 0.0)),
            "exits": 0,
            "distance_m": 0.0,
            "vehicle_count": len(vehicles),
            "average_speed_mps": 0.0,
            "max_speed_mps": 0.0,
        }
    entries = 0
    exits = 0
    distance_m = 0.0
    entry_flow_pcu = 0.0
    remaining = step_seconds
    number_of_substeps = math.ceil(step_seconds / 0.5)
    substep_seconds = step_seconds / number_of_substeps

    def insert_waiting_vehicle() -> bool:
        nonlocal entries
        if float(state["entry_queue_pcu"]) < 1.0 - 1e-12:
            return False
        choices: list[tuple[float, int]] = []
        for lane in range(lanes):
            leader, _ = _lane_neighbors(vehicles, lane, 0.0)
            gap = _front_gap(leader, 0.0, p)
            if gap >= p["s0"]:
                choices.append((gap, lane))
        if not choices:
            return False
        _, lane = max(choices, key=lambda item: (item[0], -item[1]))
        vehicles.append(
            {
                "id": int(state["next_id"]),
                "lane": lane,
                "x": 0.0,
                "v": 0.0,
                "lane_change_cooldown_s": 0.0,
            }
        )
        state["next_id"] = int(state["next_id"]) + 1
        state["entry_queue_pcu"] = max(0.0, float(state["entry_queue_pcu"]) - 1.0)
        entries += 1
        return True

    while remaining > 1e-12:
        dt = min(substep_seconds, remaining)
        if allow_entry:
            insert_waiting_vehicle()
            offered = entry_offer_pcu * dt / step_seconds
            service = entry_capacity_pcu * dt / step_seconds
            accepted = min(
                offered,
                service,
                max(0.0, 1.0 - float(state["entry_queue_pcu"])),
            )
            state["entry_queue_pcu"] = float(state["entry_queue_pcu"]) + accepted
            entry_flow_pcu += accepted
            insert_waiting_vehicle()

        if enable_mobil and lanes > 1 and len(vehicles) > 1:
            for vehicle in sorted(vehicles, key=lambda v: float(v["x"]), reverse=True):
                cooldown = max(0.0, float(vehicle["lane_change_cooldown_s"]) - dt)
                vehicle["lane_change_cooldown_s"] = cooldown
                if cooldown > 0:
                    continue
                lane = int(vehicle["lane"])
                best: tuple[float, int] | None = None
                for target_lane in range(lanes):
                    if target_lane == lane:
                        continue
                    lead, follower = _lane_neighbors(vehicles, lane, float(vehicle["x"]))
                    target_lead, target_follower = _lane_neighbors(
                        vehicles, target_lane, float(vehicle["x"])
                    )
                    target_lead_gap = _front_gap(target_lead, float(vehicle["x"]), p)
                    target_follower_gap = (
                        float(vehicle["x"]) - float(target_follower["x"]) - p["l_veh"]
                        if target_follower else float("inf")
                    )
                    if min(target_lead_gap, target_follower_gap) < p["s0"]:
                        continue
                    decision = mobil_lane_change(
                        v=float(vehicle["v"]),
                        lead_v=float(lead["v"]) if lead else float(vehicle["v"]),
                        lead_gap=_front_gap(lead, float(vehicle["x"]), p),
                        follower_v=float(follower["v"]) if follower else float(vehicle["v"]),
                        follower_gap=(
                            float(vehicle["x"]) - float(follower["x"]) - p["l_veh"]
                            if follower else float("inf")
                        ),
                        t_lead_v=(float(target_lead["v"]) if target_lead else float(vehicle["v"])),
                        t_lead_gap=target_lead_gap,
                        t_follower_v=(
                            float(target_follower["v"])
                            if target_follower else float(vehicle["v"])
                        ),
                        t_follower_gap=target_follower_gap,
                        params=p,
                        follower_present=follower is not None,
                        target_follower_present=target_follower is not None,
                    )
                    incentive = float(decision["incentive"])
                    if decision["change_lane"] and (best is None or incentive > best[0]):
                        best = (incentive, target_lane)
                if best is not None:
                    vehicle["lane"] = best[1]
                    vehicle["lane_change_cooldown_s"] = 2.0

        moved: list[dict[str, float | int]] = []
        for lane in range(lanes):
            lane_vehicles = sorted(
                (v for v in vehicles if int(v["lane"]) == lane),
                key=lambda v: float(v["x"]),
                reverse=True,
            )
            leader_x: float | None = None
            leader_v = 0.0
            for vehicle in lane_vehicles:
                x = float(vehicle["x"])
                v = float(vehicle["v"])
                gap = (
                    max(0.0, leader_x - x - p["l_veh"])
                    if leader_x is not None else float("inf")
                )
                acceleration = idm_acceleration(
                    v, leader_v if leader_x is not None else v, gap, p
                )
                new_v = min(p["v0"], max(0.0, v + acceleration * dt))
                new_x = min(length_m, x + new_v * dt)
                if leader_x is not None:
                    safe_front = leader_x - p["l_veh"] - p["s0"] - 1e-6
                    if new_x > safe_front:
                        new_x = max(x, safe_front)
                        new_v = min(new_v, max(0.0, (new_x - x) / dt))
                reached_exit = new_x >= length_m - 1e-9
                if reached_exit and allow_exit and exits < exit_limit:
                    distance_m += max(0.0, length_m - x)
                    exits += 1
                    continue
                if reached_exit:
                    new_x = max(x, length_m - 1e-6)
                    new_v = 0.0
                distance_m += max(0.0, new_x - x)
                vehicle["x"] = new_x
                vehicle["v"] = new_v
                moved.append(vehicle)
                leader_x = new_x
                leader_v = new_v
        vehicles[:] = moved
        remaining -= dt

    min_spacing = float("inf")
    for lane in range(lanes):
        lane_vehicles = sorted(
            (vehicle for vehicle in vehicles if int(vehicle["lane"]) == lane),
            key=lambda vehicle: float(vehicle["x"]),
        )
        for vehicle in lane_vehicles:
            x = float(vehicle["x"])
            speed = float(vehicle["v"])
            if (
                not math.isfinite(x)
                or not math.isfinite(speed)
                or x < -1e-9
                or x >= length_m
                or speed < -1e-12
                or speed > p["v0"] + 1e-9
            ):
                raise RuntimeError("IDM bridge vehicle state violated its physical bounds.")
        for lead, follow in zip(lane_vehicles[1:], lane_vehicles):
            spacing = float(lead["x"]) - float(follow["x"]) - p["l_veh"]
            min_spacing = min(min_spacing, spacing)
            if spacing < p["s0"] - 1e-6:
                raise RuntimeError("IDM bridge spacing fell below the standstill gap.")

    return {
        "entries": entries,
        "entry_flow_pcu": entry_flow_pcu,
        "entry_queue_pcu": float(state["entry_queue_pcu"]),
        "exits": exits,
        "distance_m": distance_m,
        "vehicle_count": len(vehicles),
        "average_speed_mps": (
            sum(float(v["v"]) for v in vehicles) / len(vehicles)
            if vehicles else p["v0"]
        ),
        "max_speed_mps": max((float(v["v"]) for v in vehicles), default=0.0),
        "min_spacing_m": 0.0 if math.isinf(min_spacing) else min_spacing,
    }
