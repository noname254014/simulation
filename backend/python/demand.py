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
