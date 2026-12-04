"""HLT sector pack lite — health facilities & disease (doc 20 §6, reduced).

- ``admission_rate``: fraction of arriving cases admitted given bed
  capacity, queue, and service rate (the pack's phi = share of cases
  received without blocking/refusal)
- ``bed_occupancy``: queueing (M/M/c-like deterministic fluid approx)
- ``epidemic_step``: SIR-style compartment step for outbreak pressure
  feeding admission demand

All rates synthetic U.
"""

from __future__ import annotations

import math
from typing import Any


def admission_rate(
    arrivals_per_hour: float,
    beds: int,
    service_hours_per_case: float,
) -> dict[str, Any]:
    """Deterministic fluid approx: service capacity = beds/service_hours.
    Returns admitted fraction, queue buildup, and occupancy.
    """
    if beds < 0 or service_hours_per_case <= 0 or arrivals_per_hour < 0:
        raise ValueError("bad admission parameters.")
    cap = beds / service_hours_per_case if beds else 0.0
    admitted = min(arrivals_per_hour, cap)
    queue_growth = arrivals_per_hour - admitted
    occupancy = admitted / cap if cap > 0 else (1.0 if arrivals_per_hour > 0 else 0.0)
    return {
        "admitted_per_hour": admitted,
        "refused_per_hour": max(0.0, arrivals_per_hour - admitted),
        "service_fraction": (admitted / arrivals_per_hour
                             if arrivals_per_hour > 0 else 1.0),
        "queue_growth_per_hour": queue_growth,
        "occupancy": min(1.0, occupancy),
        "beds": beds,
        "capacity_per_hour": cap,
        "note": "Fluid approximation; stochastic loss/priority U.",
    }


def epidemic_step(
    s: float, i: float, r: float,
    beta: float, gamma: float, dt_days: float,
) -> dict[str, Any]:
    """One SIR step (Kermack-McKendrick deterministic). Fractions sum to 1.

    ds/dt = -beta*s*i ; di/dt = beta*s*i - gamma*i ; dr/dt = gamma*i
    """
    if not (0 <= s <= 1 and 0 <= i <= 1 and 0 <= r <= 1):
        raise ValueError("compartments must be in [0,1].")
    if beta < 0 or gamma < 0 or dt_days <= 0:
        raise ValueError("bad epidemic parameters.")
    inf = beta * s * i
    rec = gamma * i
    s2 = max(0.0, s - inf * dt_days)
    i2 = max(0.0, min(1.0, i + (inf - rec) * dt_days))
    r2 = max(0.0, min(1.0, r + rec * dt_days))
    total = s2 + i2 + r2
    if total > 0:
        s2, i2, r2 = s2 / total, i2 / total, r2 / total
    return {"s": s2, "i": i2, "r": r2,
            "new_infections": inf * dt_days,
            "note": "Deterministic SIR; U parameters."}


def epidemic_trajectory(
    s0: float, i0: float, r0: float,
    beta: float, gamma: float,
    days: int, dt_days: float = 0.25,
) -> dict[str, Any]:
    """Roll epidemic_step; returns time series + peak prevalence."""
    s, i, r = s0, i0, r0
    traj = []
    peak_i = i
    steps = max(1, int(days / dt_days))
    for k in range(steps):
        out = epidemic_step(s, i, r, beta, gamma, dt_days)
        s, i, r = out["s"], out["i"], out["r"]
        peak_i = max(peak_i, i)
        traj.append({"day": (k + 1) * dt_days, "i": i})
    return {"trajectory": traj, "peak_prevalence": peak_i,
            "final": {"s": s, "i": i, "r": r},
            "basic_repro": beta / gamma if gamma > 0 else math.inf,
            "note": "R0 = beta/gamma (U)."}
