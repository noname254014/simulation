"""MOD-MTR: mesoscopic metro — dwell, batch queue, Erlang-C, logit mode choice (§6).

Mesoscopic fluid model (no per-passenger tracking). All capacities/headways
are illustrative U values pending real Hanoi data (EV-025/ASM-12).
"""

from __future__ import annotations

import math
from typing import Any


def dwell_time(
    boardings: float,
    alightings: float,
    n_doors: int = 4,
    rho_door: float = 1.5,  # pax/s/door, U
    tau0: float = 15.0,     # s, U
    tau_min: float = 15.0,
    tau_max: float = 90.0,
) -> float:
    """Station dwell time clamped to [tau_min, tau_max]."""
    if n_doors <= 0 or rho_door <= 0:
        raise ValueError("n_doors and rho_door must be positive.")
    rate = rho_door * n_doors
    tau = tau0 + max(boardings, alightings) / rate
    return min(tau_max, max(tau_min, tau))


def batch_queue(
    arrival_rate: float,   # pax/s
    headway: float,        # s
    residual_capacity: float,  # pax per train
    n_trains: int = 6,
) -> dict[str, Any]:
    """FIFO platform queue across successive trains.

    Q^(n) = max(0, Q^(n-1) + lambda*h - kappa_res); stable iff lambda*h < kappa_res.
    """
    lam_h = arrival_rate * headway
    rho = lam_h / residual_capacity if residual_capacity > 0 else float("inf")
    q = 0.0
    queues = []
    denied_total = 0.0
    for _ in range(n_trains):
        q = max(0.0, q + lam_h - residual_capacity)
        queues.append(q)
        # passengers denied boarding remain on platform; cumulative waiting
        # grows when unstable. denied_n approximated as residual queue after boarding.
        denied_total = max(denied_total, q)
    return {
        "queues": queues,
        "stable": rho < 1.0,
        "rho": rho,
        "load_per_headway": lam_h,
        "capacity_per_headway": residual_capacity,
        "final_queue": queues[-1] if queues else 0.0,
        "note": "U: fluid queue; no crowd compression modelled.",
    }


def line_capacity_pax_per_hour(kappa: float, headway: float) -> float:
    """One-way line capacity = kappa * 3600 / h [pax/h]."""
    if headway <= 0:
        raise ValueError("headway must be positive.")
    return kappa * 3600.0 / headway


def erlang_c(lam: float, mu: float, c: int) -> dict[str, float]:
    """M/M/c queue: wait probability, mean queue wait W_q and length L_q.

    Requires rho = lam/(c*mu) < 1.
    """
    if lam < 0 or mu <= 0 or c < 1:
        raise ValueError("invalid parameters.")
    rho = lam / (c * mu)
    if rho >= 1:
        raise ValueError("unstable: rho >= 1.")
    a = lam / mu
    # sum_{k=0}^{c-1} a^k/k!  +  a^c/(c! (1-rho))
    s = sum(a**k / math.factorial(k) for k in range(c))
    last = a**c / (math.factorial(c) * (1 - rho))
    p_wait = last / (s + last)
    w_q = p_wait / (c * mu - lam)
    l_q = lam * w_q
    return {
        "rho": rho,
        "p_wait": p_wait,
        "w_q_seconds": w_q,
        "l_q": l_q,
        "a_erlangs": a,
    }


def logit_mode_shares(
    costs: dict[str, float],
    theta: float,
    wait_weight: float = 2.0,
    fares: dict[str, float] | None = None,
    vot: float = 1.0,   # value of time (cost units per fare unit)
    fixed_penalty: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Multinomial logit mode shares P_m = exp(-theta*C_m)/sum.

    costs[m] is in-vehicle time (minutes); wait time is folded in via
    wait_weight * wait already included by caller — here costs are the total
    generalized cost components; we apply C_m = cost + omega*wait + fare/VOT + pi.
    Simpler: pass generalized costs directly in `costs`; wait/fare helpers kept
    for callers that compute them.
    """
    # costs already generalized (minutes-equivalent); fare/vot folded by caller.
    if not costs:
        raise ValueError("costs must be non-empty.")
    if not math.isfinite(theta) or theta < 0.0:
        raise ValueError("theta must be a finite, non-negative number.")
    if any(not math.isfinite(c) for c in costs.values()):
        raise ValueError("costs must be finite.")
    # Shift by the cheapest cost: P_m is invariant to a common shift but exp(-theta*C) would
    # otherwise underflow to 0 (ZeroDivisionError) or overflow for large theta*C.
    c_min = min(costs.values())
    exps = {m: math.exp(-theta * (c - c_min)) for m, c in costs.items()}
    z = math.fsum(exps.values())
    shares = {m: e / z for m, e in exps.items()}
    return {"shares": shares, "theta": theta}


def generalized_cost(
    t_in_vehicle: float,
    t_wait: float = 0.0,
    fare: float = 0.0,
    vot: float = 1.0,
    omega: float = 2.0,
    penalty: float = 0.0,
) -> float:
    """C_m = t_inveh + omega*t_wait + fare/VOT + pi  (minutes-equivalent)."""
    return t_in_vehicle + omega * t_wait + fare / vot + penalty


def metro_to_road_shift(
    pax_demand: float,
    base_shares: dict[str, float],
    disrupted_shares: dict[str, float],
    occupancy: dict[str, float],
    road_modes: tuple[str, ...] = ("motorcycle", "car"),
) -> dict[str, Any]:
    """Delta road vehicles when metro share drops (§6.5).

    Returns added veh/h per road mode and the pax/h leaving metro.
    """
    pax_left_metro = pax_demand * (base_shares.get("metro", 0.0) - disrupted_shares.get("metro", 0.0))
    added = {}
    for m in road_modes:
        dp = disrupted_shares.get(m, 0.0) - base_shares.get(m, 0.0)
        occ = occupancy.get(m, 1.0)
        added[m] = pax_demand * dp / occ if occ > 0 else 0.0
    return {
        "pax_left_metro_per_hour": pax_left_metro,
        "added_vehicles_per_hour": added,
        "total_added_vehicles": sum(added.values()),
        "note": "trip conservation holds by construction (shares sum to 1).",
    }


def line_cascade(
    capacities: list[float],
    loads: list[float],
    disrupted: int,
    phi: float = 0.6,
) -> dict[str, Any]:
    """Redistribute stranded passengers of a disrupted line (§6.6).

    phi fraction of U_l is reassigned to other lines proportional to residual
    capacity R_l' = cap - load; overflow and (1-phi) go to road.
    """
    if not (0 <= disrupted < len(capacities)) or len(loads) != len(capacities):
        raise ValueError("bad line indices.")
    if not (0.0 <= phi <= 1.0):
        raise ValueError("phi must be in [0,1].")
    stranded = loads[disrupted]
    residual = [max(0.0, capacities[i] - loads[i]) for i in range(len(capacities))]
    residual[disrupted] = 0.0
    total_res = sum(residual)
    to_road = (1.0 - phi) * stranded
    overflow = 0.0
    new_loads = list(loads)
    new_loads[disrupted] = 0.0
    if total_res > 0:
        for i in range(len(capacities)):
            if i == disrupted:
                continue
            add = phi * stranded * residual[i] / total_res
            new_loads[i] += add
        # §6.6: the part above capacity, max{0, load' - cap}, is sent to the road and removed
        # from the line, so that sum(new_loads) + to_road = sum(loads) (passengers conserved).
        for i in range(len(capacities)):
            if i != disrupted and new_loads[i] > capacities[i]:
                overflow += new_loads[i] - capacities[i]
                new_loads[i] = capacities[i]
    else:
        overflow = phi * stranded  # no residual capacity anywhere: the reassigned share also goes to road
    return {
        "stranded_pax_per_hour": stranded,
        "to_road_pax_per_hour": to_road + overflow,
        "redistributed_pax_per_hour": phi * stranded - overflow,
        "overflow_pax_per_hour": overflow,
        "new_loads": new_loads,
        "note": "phi is a behavioural assumption (U, default 0.6).",
    }
