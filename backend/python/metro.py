"""MOD-MTR: mesoscopic metro — dwell, batch queue, Erlang-C, logit mode choice (§6).

Mesoscopic fluid model (no per-passenger tracking). All capacities/headways
are illustrative U values pending real Hanoi data (EV-025/ASM-12).
"""

from __future__ import annotations

import heapq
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
    exps = {m: math.exp(-theta * c) for m, c in costs.items()}
    z = sum(exps.values())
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
        # any residual overflow beyond capacity goes to road
        overflow = sum(max(0.0, new_loads[i] - capacities[i]) for i in range(len(capacities)) if i != disrupted)
    return {
        "stranded_pax_per_hour": stranded,
        "to_road_pax_per_hour": to_road + overflow,
        "redistributed_pax_per_hour": phi * stranded,
        "overflow_pax_per_hour": overflow,
        "new_loads": new_loads,
        "note": "phi is a behavioural assumption (U, default 0.6).",
    }


def simulate_metro_line(
    n_stations: int,
    run_times: list[float],
    headway: float,
    capacity: float,
    arrival_rates: list[float],
    alight_per_train: list[float] | None = None,
    n_trains: int = 6,
    n_doors: int = 4,
    rho_door: float = 1.5,
    tau0: float = 15.0,
    tau_min: float = 15.0,
    tau_max: float = 90.0,
    suspension: tuple[float, float, int, int] | None = None,
) -> dict[str, Any]:
    """Event-driven mesoscopic simulation of one metro line (§6.1-6.4).

    Trains depart station 0 every `headway` seconds (n_trains total). Fluid
    platform queues Q_k grow at arrival_rates[k] (pax/s, constant - U);
    at each station visit a train alights up to `alight_per_train[k]` pax
    (clamped by onboard count) then boards FIFO up to residual capacity.
    Dwell = dwell_time(boarded, alighted); travel = run_times[k].

    suspension = (t_start, t_end, k_first, k_last): during [t_start, t_end)
    trains pass stations k_first..k_last without stopping (no alight,
    no board, no dwell); platform queues keep accumulating (§6.4).

    INV-11: sum_k Q_k + sum onboard + exited = entered (checked at end
    via invariants.check_metro_conservation semantics, inlined here to
    avoid a module dependency).

    Limitations (U): no OD matrix (alighting demand is a per-visit
    parameter), constant arrival rates, no crowd compression, dwell uses
    realised flows at the visit instant (spec approx). Event order is
    (time, train, station) - deterministic.
    """
    if n_stations < 2:
        raise ValueError("n_stations must be >= 2.")
    if len(run_times) != n_stations - 1:
        raise ValueError("run_times must have n_stations-1 entries.")
    if len(arrival_rates) != n_stations:
        raise ValueError("arrival_rates must have n_stations entries.")
    if headway <= 0 or capacity <= 0 or n_trains < 1:
        raise ValueError("headway, capacity, n_trains must be positive.")
    if any(r < 0 for r in run_times) or any(l < 0 for l in arrival_rates):
        raise ValueError("run_times and arrival_rates must be non-negative.")
    if alight_per_train is None:
        alight_per_train = [0.0] * n_stations
    if len(alight_per_train) != n_stations:
        raise ValueError("alight_per_train must have n_stations entries.")
    if suspension is not None:
        t0, t1, k1, k2 = suspension
        if not (0 <= t0 < t1) or not (0 <= k1 <= k2 < n_stations):
            raise ValueError("bad suspension tuple.")

    lam = list(arrival_rates)
    ali = list(alight_per_train)

    # Platform queues Q_k with lazy time integration: q[k] holds pax at
    # q_time[k]; arrivals accrue lambda_k * dt whenever the station is
    # touched. entered = cumulative arrivals A.
    q = [0.0] * n_stations
    q_time = [0.0] * n_stations
    entered = 0.0
    exited = 0.0
    per_station = [
        {"boarded": 0.0, "alighted": 0.0, "queue_max": 0.0, "visits": 0}
        for _ in range(n_stations)
    ]

    def accrue(k: int, t: float) -> None:
        nonlocal entered
        dt = t - q_time[k]
        if dt > 0:
            add = lam[k] * dt
            q[k] += add
            entered += add
            q_time[k] = t

    onboard = [0.0] * n_trains
    done = [False] * n_trains
    # events: (time, train_idx, station_idx); seq keeps order deterministic
    events: list[tuple[float, int, int]] = []
    seq = 0
    for i in range(n_trains):
        dep = i * headway
        # first arrival at station 1 after dwell at station 0 is handled
        # by pushing an arrival event at station 0 processed as a stop.
        heapq.heappush(events, (dep, seq, i, 0))
        seq += 1

    def suspended_at(t: float, k: int) -> bool:
        if suspension is None:
            return False
        t0, t1, k1, k2 = suspension
        return t0 <= t < t1 and k1 <= k <= k2

    last_t = 0.0
    while events:
        t, _, i, k = heapq.heappop(events)
        last_t = max(last_t, t)
        if done[i]:
            continue
        if k == n_stations - 1:
            # terminal: everyone alights
            accrue(k, t)
            exited += onboard[i]
            onboard[i] = 0.0
            per_station[k]["queue_max"] = max(per_station[k]["queue_max"], q[k])
            done[i] = True
            continue
        accrue(k, t)
        st = per_station[k]
        st["queue_max"] = max(st["queue_max"], q[k])
        if suspended_at(t, k):
            # pass-through: no dwell, no board/alight (§6.4)
            st["visits"] += 1
            heapq.heappush(events, (t + run_times[k], seq, i, k + 1))
            seq += 1
            continue
        # alight up to demand, clamped by onboard
        alighted = min(ali[k], onboard[i])
        onboard[i] -= alighted
        exited += alighted
        st["alighted"] += alighted
        # board FIFO up to residual capacity
        residual = capacity - onboard[i]
        boarded = min(q[k], max(0.0, residual))
        q[k] -= boarded
        onboard[i] += boarded
        st["boarded"] += boarded
        st["visits"] += 1
        tau = dwell_time(boarded, alighted, n_doors=n_doors, rho_door=rho_door,
                         tau0=tau0, tau_min=tau_min, tau_max=tau_max)
        heapq.heappush(events, (t + tau + run_times[k], seq, i, k + 1))
        seq += 1

    # flush remaining arrivals up to last event time for all stations
    for k in range(n_stations):
        accrue(k, last_t)
        per_station[k]["queue_max"] = max(per_station[k]["queue_max"], q[k])

    platform_waiting = sum(q)
    onboard_total = sum(onboard[i] for i in range(n_trains) if not done[i])
    lhs = platform_waiting + onboard_total + exited
    err = abs(lhs - entered)
    rel = err / max(abs(entered), 1e-12)
    inv11_ok = rel <= 1e-9 or err <= 1e-9

    station_out = []
    for k in range(n_stations):
        station_out.append({
            "station": k,
            "queue_final_pax": q[k],
            "queue_max_pax": per_station[k]["queue_max"],
            "boarded_pax": per_station[k]["boarded"],
            "alighted_pax": per_station[k]["alighted"],
            "visits": per_station[k]["visits"],
        })

    return {
        "n_stations": n_stations,
        "n_trains": n_trains,
        "headway_s": headway,
        "capacity_pax": capacity,
        "sim_end_s": last_t,
        "events_processed": seq,
        "platform_waiting_pax": platform_waiting,
        "onboard_pax": onboard_total,
        "exited_pax": exited,
        "entered_pax": entered,
        "inv11": {
            "ok": inv11_ok,
            "abs_error": err,
            "rel_error": rel,
            "lhs": lhs,
            "rhs": entered,
        },
        "per_station": station_out,
        "note": ("U: fluid queues, constant arrival rates, per-visit alighting "
                 "demand (no OD matrix), dwell from realised flows; suspension "
                 "is pass-through without dwell. INV-11 checked at end."),
    }




def station_kpi14(
    queue_pax: float,
    arrival_rate: float,
    area_m2: float | None = None,
    w_threshold_s: float = 7200.0,
    rho_pl_max: float = 3.0,
) -> dict[str, Any]:
    """KPI-14 station indicators (spec 6.4): delayed passengers, platform overload.

    delayed_pax ~ max(0, Q - lambda*W_thr): FIFO queue with constant arrival
    rate implies passengers older than W_thr number about the excess over
    one threshold-window of arrivals (Little-style estimate, U). Overload
    when Q/A > rho_pl_max (~3 pax/m2, U). Overload is an indicator only;
    no crowd compression or evacuation is modelled.
    """
    if queue_pax < 0 or arrival_rate < 0:
        raise ValueError("queue_pax and arrival_rate must be non-negative.")
    if w_threshold_s <= 0:
        raise ValueError("w_threshold_s must be positive.")
    delayed = max(0.0, queue_pax - arrival_rate * w_threshold_s)
    out: dict[str, Any] = {
        "queue_pax": queue_pax,
        "delayed_pax_est": delayed,
        "w_threshold_s": w_threshold_s,
        "delayed_fraction": (delayed / queue_pax) if queue_pax > 0 else 0.0,
        "note": "U: fluid FIFO estimate; real delay needs per-passenger tracking.",
    }
    if area_m2 is not None:
        if area_m2 <= 0:
            raise ValueError("area_m2 must be positive.")
        density = queue_pax / area_m2
        out["platform_density_pax_m2"] = density
        out["overload"] = density > rho_pl_max
        out["rho_pl_max"] = rho_pl_max
    return out


def dispatch_frequencies(
    periods_s: list[float],
    demands_pax_h: list[float],
    kappa_pax: float,
    f_min: int,
    f_max: int,
    fleet_total: int,
) -> dict[str, Any]:
    """MILP train-frequency allocation (spec 6.6): min sum_l d_l*T_l/(2 f_l)
    s.t. per-line capacity kappa*f_l*3600/T_l >= d_l, sum_l f_l <= F_tot,
    f_l integer in [f_min, f_max].

    Solved as a binary program over y[l,k] (k = candidate frequency) via
    scipy.optimize.milp (HiGHS); falls back to exhaustive enumeration
    (exact for small ranges, <=3 lines MVP) when scipy is unavailable.
    All demands/capacities synthetic U pending real data (EV-025). This
    is an intervention tool, not part of the simulation loop.
    """
    L = len(periods_s)
    if L == 0 or len(demands_pax_h) != L:
        raise ValueError("periods_s and demands_pax_h must be non-empty and equal length.")
    if any(t <= 0 for t in periods_s) or any(d < 0 for d in demands_pax_h):
        raise ValueError("periods must be positive, demands non-negative.")
    if kappa_pax <= 0 or f_min < 1 or f_max < f_min or fleet_total < L * f_min:
        raise ValueError("bad capacity/frequency/fleet parameters.")

    ks = list(range(f_min, f_max + 1))
    nvar = L * len(ks)

    def idx(l: int, ki: int) -> int:
        return l * len(ks) + ki

    # objective c[y] = d_l * T_l / (2k)
    c = [
        demands_pax_h[l] * periods_s[l] / (2.0 * ks[ki])
        for l in range(L) for ki in range(len(ks))
    ]
    # constraints (all as LinearConstraint rows):
    #   capacity per line: sum_k (kappa*3600*k/T_l) y[l,k] >= d_l
    #   fleet:             sum_l sum_k k * y[l,k] <= F_tot
    #   choice:            sum_k y[l,k] = 1  per line
    ncap = L
    A_rows = []
    lb_rows = []
    ub_rows = []
    for l in range(L):
        row = [0.0] * nvar
        for ki, k in enumerate(ks):
            row[idx(l, ki)] = kappa_pax * k * 3600.0 / periods_s[l]
        A_rows.append(row)
        lb_rows.append(demands_pax_h[l])
        ub_rows.append(math.inf)
    fleet_row = [0.0] * nvar
    for l in range(L):
        for ki, k in enumerate(ks):
            fleet_row[idx(l, ki)] = float(k)
    A_rows.append(fleet_row)
    lb_rows.append(-math.inf)
    ub_rows.append(float(fleet_total))
    for l in range(L):
        row = [0.0] * nvar
        for ki in range(len(ks)):
            row[idx(l, ki)] = 1.0
        A_rows.append(row)
        lb_rows.append(1.0)
        ub_rows.append(1.0)

    method = "scipy.optimize.milp (HiGHS)"
    freqs = None
    obj = None
    status = "unavailable"
    try:
        import numpy as np
        from scipy.optimize import Bounds, LinearConstraint, milp

        res = milp(
            c=np.array(c, dtype=float),
            integrality=np.ones(nvar, dtype=int),
            bounds=Bounds(np.zeros(nvar), np.ones(nvar)),
            constraints=LinearConstraint(
                np.array(A_rows, dtype=float),
                np.array(lb_rows, dtype=float),
                np.array(ub_rows, dtype=float),
            ),
        )
        if res.status == 0 and res.x is not None:
            freqs = []
            for l in range(L):
                pick = max(range(len(ks)), key=lambda ki: res.x[idx(l, ki)])
                freqs.append(ks[pick])
            obj = float(res.fun)
            status = "optimal"
    except Exception:
        freqs = None

    if freqs is None:
        # enumeration fallback (exact; <=3 lines, small ranges)
        method = "enumeration fallback (scipy unavailable or milp failed)"
        best = None
        import itertools
        for combo in itertools.product(ks, repeat=L):
            if sum(combo) > fleet_total:
                continue
            ok = True
            val = 0.0
            for l in range(L):
                cap = kappa_pax * combo[l] * 3600.0 / periods_s[l]
                if cap < demands_pax_h[l]:
                    ok = False
                    break
                val += demands_pax_h[l] * periods_s[l] / (2.0 * combo[l])
            if ok and (best is None or val < best[0] - 1e-9):
                best = (val, list(combo))
        if best is None:
            return {
                "status": "infeasible",
                "note": "no frequency assignment meets capacity+fleet constraints.",
            }
        obj, freqs = best
        status = "optimal"

    for l in range(L):
        cap = kappa_pax * freqs[l] * 3600.0 / periods_s[l]
        if cap + 1e-9 < demands_pax_h[l]:
            return {"status": "infeasible", "note": f"line {l} capacity violated."}
    if sum(freqs) > fleet_total:
        return {"status": "infeasible", "note": "fleet constraint violated."}

    return {
        "status": status,
        "frequencies_per_hour": freqs,
        "expected_wait_objective_pax_s_h": obj,
        "fleet_used": sum(freqs),
        "fleet_total": fleet_total,
        "capacity_check_pax_h": [
            kappa_pax * freqs[l] * 3600.0 / periods_s[l] for l in range(L)
        ],
        "demands_pax_h": list(demands_pax_h),
        "method": method,
        "note": ("MILP per spec 6.6: binary y[l,k] over candidate frequencies; "
                 "wait W_l = T_l/(2 f_l) linearized. Parameters synthetic U."),
    }
