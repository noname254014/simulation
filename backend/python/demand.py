"""MOD-DEM: travel demand — gravity model with doubly-constrained Furness IPF (§3.8).

T_ij = a_i * b_j * O_i * D_j * f(c_ij), iterated until row/column margins
match to <=1e-9 relative error (max 100 iterations).

Deterrence functions: exp(-beta c), c^-gamma, Tanner c^n exp(-beta c).
"""

from __future__ import annotations

import math
from typing import Callable


def deterrence(kind: str, beta: float = 0.1, gamma: float = 1.0, n: float = 1.0):
    """Return f(c) >= 0 for generalized cost c (minutes)."""
    if kind == "exp":
        return lambda c: math.exp(-beta * c)
    if kind == "power":
        return lambda c: c ** (-gamma) if c > 0 else 0.0
    if kind == "tanner":
        return lambda c: (c ** n) * math.exp(-beta * c) if c > 0 else 0.0
    raise ValueError(f"unknown deterrence kind {kind!r}")


def furness(
    origins: list[float],
    destinations: list[float],
    costs: list[list[float]],
    kind: str = "exp",
    beta: float = 0.1,
    gamma: float = 1.0,
    n: float = 1.0,
    tol: float = 1e-9,
    max_iter: int = 100,
) -> dict:
    """Doubly-constrained gravity model via Furness (IPF).

    origins[i] = O_i (productions), destinations[j] = D_j (attractions),
    costs[i][j] = generalized cost in minutes. Returns the trip matrix plus
    diagnostics. Sum(O) must equal sum(D) within 5%; otherwise raises ValueError
    (spec: E-DAT-004 analogue). If off by <=5%, destinations are rescaled to
    match and `destinations_rescaled` is flagged.
    """
    O = [float(x) for x in origins]
    D = [float(x) for x in destinations]
    if not O or not D or len(costs) != len(O) or any(len(r) != len(D) for r in costs):
        raise ValueError("inconsistent dimensions.")
    sum_o, sum_d = sum(O), sum(D)
    if sum_o <= 0:
        raise ValueError("sum of origins must be positive.")
    if abs(sum_o - sum_d) / sum_o > 0.05:
        raise ValueError(f"origin/destination imbalance {(sum_o - sum_d) / sum_o:.2%} > 5%.")
    rescaled = False
    if abs(sum_o - sum_d) / sum_o > tol:
        scale = sum_o / sum_d
        D = [d * scale for d in D]
        rescaled = True

    f = deterrence(kind, beta, gamma, n)
    F = [[f(c) for c in row] for row in costs]

    a = [1.0] * len(O)
    b = [1.0] * len(D)
    T = [[0.0] * len(D) for _ in O]
    converged = False
    for it in range(max_iter):
        # row step: enforce origin margins
        for i in range(len(O)):
            denom = sum(b[j] * D[j] * F[i][j] for j in range(len(D)))
            a[i] = 1.0 / denom if denom > 0 else 0.0
        # column step: enforce destination margins
        for j in range(len(D)):
            denom = sum(a[i] * O[i] * F[i][j] for i in range(len(O)))
            b[j] = 1.0 / denom if denom > 0 else 0.0
        for i in range(len(O)):
            for j in range(len(D)):
                T[i][j] = a[i] * b[j] * O[i] * D[j] * F[i][j]
        # check margins
        max_err = 0.0
        for i in range(len(O)):
            row_sum = sum(T[i])
            max_err = max(max_err, abs(row_sum - O[i]) / max(O[i], 1e-12))
        for j in range(len(D)):
            col_sum = sum(T[i][j] for i in range(len(O)))
            max_err = max(max_err, abs(col_sum - D[j]) / max(D[j], 1e-12))
        if max_err <= tol:
            converged = True
            break

    # mean generalized cost per trip (minutes), weighted by trips
    tot_trips = sum(sum(r) for r in T)
    mean_cost = (
        sum(T[i][j] * costs[i][j] for i in range(len(O)) for j in range(len(D))) / tot_trips
        if tot_trips > 0 else 0.0
    )
    return {
        "trips": T,
        "iterations": it + 1,
        "converged": converged,
        "max_relative_margin_error": max_err,
        "mean_cost_minutes": mean_cost,
        "destinations_rescaled": rescaled,
        "total_trips": tot_trips,
    }


def apply_scenario_factors(
    trips: list[list[float]],
    zone_factors: list[float] | None = None,
    global_factor: float = 1.0,
) -> list[list[float]]:
    """m_ij(t) = m_glob(t) * m_zone(i,t) * m_zone(j,t); clipped to [0,3]."""
    out = [row[:] for row in trips]
    n = len(out)
    m = len(out[0]) if out else 0
    for i in range(n):
        for j in range(m):
            v = out[i][j] * global_factor
            if zone_factors is not None:
                v *= zone_factors[i] * zone_factors[j]
            out[i][j] = min(3.0, max(0.0, v))
    return out


def default_time_profile() -> list[float]:
    """Synthetic two-peak daily profile lambda(t), 24 hourly values (spec 3.8.1).

    Morning peak ~8h, evening peak ~18h, night floor. Normalized so that
    sum(lambda)*1h = 1 (integral over the day = 1). U / VERIFY-BEFORE-USE:
    placeholder until pipe-count data replaces it (DAT-DEM-04).
    """
    raw = [
        0.35, 0.30, 0.28, 0.30, 0.45, 0.90,   # 0-5h
        1.60, 2.20, 2.00, 1.50, 1.20, 1.10,   # 6-11h (AM peak 7-8h)
        1.05, 1.00, 1.05, 1.15, 1.40, 2.10,   # 12-17h (PM peak 17-18h)
        1.90, 1.50, 1.00, 0.70, 0.55, 0.45,   # 18-23h
    ]
    total = sum(raw)
    return [v / total for v in raw]


def profile_at(profile24: list[float], hour: float) -> float:
    """Linear interpolation of the 24-value hourly profile; hour in [0,24)."""
    if len(profile24) != 24:
        raise ValueError("profile must have 24 hourly values.")
    if not (0.0 <= hour < 24.0):
        raise ValueError("hour must be in [0,24).")
    h = hour % 24.0
    i = int(math.floor(h)) % 24
    frac = h - math.floor(h)
    j = (i + 1) % 24
    return profile24[i] * (1.0 - frac) + profile24[j] * frac


def demand_over_time(
    trips: list[list[float]],
    profile24: list[float] | None = None,
    zone_factors: list[float] | None = None,
    global_factor: float = 1.0,
    pce_bar: float = 1.0,
    hours: int = 24,
) -> dict:
    """d_ij(t) = T_ij * lambda(t) * m_ij(t) [veh/h]; D_ij = PCE_bar * d_ij [PCU/h].

    `trips` is the daily T_ij matrix (trips/day); lambda integrates to 1
    over 24h so hourly values are veh/h. Internal trips T_ii are kept in
    the matrix but flagged `internal_excluded_from_vkt` per spec 3.8.3.
    Returns per-hour matrices plus totals. All scenario factors clipped
    to [0,3] (E-SIM-001 analogue).
    """
    if profile24 is None:
        profile24 = default_time_profile()
    n = len(trips)
    m = len(trips[0]) if trips else 0
    if zone_factors is not None and len(zone_factors) != max(n, m):
        raise ValueError("zone_factors length must cover rows and columns.")
    out_hours = []
    total_veh = []
    total_pcu = []
    for h in range(hours):
        # profile24 sums to 1 over the day: hourly share = profile value,
        # so veh/h in hour h = T_ij * lambda_h with lambda_h = profile[h].
        share = profile_at(profile24, h + 0.5)
        mat = []
        for i in range(n):
            row = []
            for j in range(m):
                mult = share * global_factor
                if zone_factors is not None:
                    mult *= zone_factors[i] * zone_factors[j]
                mult = min(3.0, max(0.0, mult))
                row.append(trips[i][j] * mult)
            mat.append(row)
        out_hours.append({"hour": h, "veh_per_hour": mat})
        total_veh.append(sum(sum(r) for r in mat))
        total_pcu.append(sum(sum(r) for r in mat) * pce_bar)
    return {
        "hours": out_hours,
        "total_veh_per_hour": total_veh,
        "total_pcu_per_hour": total_pcu,
        "mean_pcu_per_hour": sum(total_pcu) / len(total_pcu) if total_pcu else 0.0,
        "pce_bar": pce_bar,
        "internal_trips_excluded_from_vkt": True,
        "note": ("U: lambda(t) synthetic two-peak profile (VERIFY-BEFORE-USE); "
                 "scenario factors clipped to [0,3]; T_ii kept but excluded from VKT."),
    }


def calibrate_beta(
    origins: list[float],
    destinations: list[float],
    costs: list[list[float]],
    target_mean_cost: float,
    kind: str = "exp",
    lo: float = 1e-4,
    hi: float = 10.0,
    tol: float = 1e-6,
    max_iter: int = 60,
) -> dict:
    """Bisect deterrence beta so mean trip cost matches target (spec 3.8.2).

    Mean generalized cost is monotonically decreasing in beta for
    f = exp(-beta c); bisection converges linearly. Returns beta, achieved
    mean cost and diagnostics. U: requires observed mean cost input.
    """
    if kind != "exp":
        return {"status": "unsupported", "note": "calibration implemented for kind='exp' only."}
    if target_mean_cost <= 0:
        raise ValueError("target_mean_cost must be positive.")

    def mean_cost(beta: float) -> float:
        r = furness(origins, destinations, costs, kind="exp", beta=beta)
        return r["mean_cost_minutes"]

    # mean cost decreases as beta increases; ensure bracket
    c_lo, c_hi = mean_cost(lo), mean_cost(hi)
    if not (c_hi <= target_mean_cost <= c_lo):
        return {
            "status": "out_of_range",
            "note": f"target {target_mean_cost} outside [{c_hi:.4f}, {c_lo:.4f}].",
        }
    a, b = lo, hi
    for _ in range(max_iter):
        mid = 0.5 * (a + b)
        cm = mean_cost(mid)
        if abs(cm - target_mean_cost) <= tol * max(target_mean_cost, 1e-12):
            a = b = mid
            break
        if cm > target_mean_cost:
            a = mid  # need stronger deterrence -> larger beta
        else:
            b = mid
    beta = 0.5 * (a + b)
    r = furness(origins, destinations, costs, kind="exp", beta=beta)
    return {
        "status": "ok",
        "beta": beta,
        "mean_cost_minutes": r["mean_cost_minutes"],
        "target_mean_cost": target_mean_cost,
        "iterations": max_iter,
        "note": "U: calibrated against user-supplied target mean cost.",
    }
