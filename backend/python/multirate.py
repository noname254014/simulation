"""MOD-MULTIRATE: multirate time integration for coupled fast/slow layers (§2).

Traffic/flood models mix fast dynamics (CTM cells, seconds) with slow ones
(demand generation, signal plans, minutes). This module provides a generic
multirate integrator: a fast inner integrator takes `substeps` of size
h_fast inside each slow step h_slow, while slow variables update once per
outer step. Includes a worked traffic-flavoured example: origin queue
(slow demand) feeding a 2-cell CTM-like fast layer.

All parameters synthetic/U — this is an integration scheme, not a model.
"""

from __future__ import annotations

from typing import Any, Callable


def multirate_euler(
    fast_rhs: Callable[[list[float], float, float], list[float]],
    slow_rhs: Callable[[list[float], list[float], float], list[float]],
    y_fast0: list[float],
    y_slow0: list[float],
    t_span: float,
    h_slow: float,
    substeps: int,
) -> dict[str, Any]:
    """Multirate forward Euler.

    fast_rhs(y_fast, y_slow, t) -> dy_fast/dt
    slow_rhs(y_fast, y_slow, t) -> dy_slow/dt   (evaluated once per slow step)
    """
    if h_slow <= 0 or substeps < 1:
        raise ValueError("h_slow > 0 and substeps >= 1 required.")
    h_fast = h_slow / substeps
    y_fast = list(y_fast0)
    y_slow = list(y_slow0)
    n_slow = int(round(t_span / h_slow))
    series: list[dict[str, float]] = []
    t = 0.0
    for _ in range(n_slow):
        for _ in range(substeps):
            d_fast = fast_rhs(y_fast, y_slow, t)
            y_fast = [yf + h_fast * df for yf, df in zip(y_fast, d_fast)]
            t += h_fast
        d_slow = slow_rhs(y_fast, y_slow, t)
        y_slow = [ys + h_slow * ds for ys, ds in zip(y_slow, d_slow)]
        series.append({"t": t, "fast": list(y_fast), "slow": list(y_slow)})
    return {"series": series, "h_slow": h_slow, "h_fast": h_fast, "substeps": substeps}


def multirate_rk2(
    fast_rhs: Callable[[list[float], list[float], float], list[float]],
    slow_rhs: Callable[[list[float], list[float], float], list[float]],
    y_fast0: list[float],
    y_slow0: list[float],
    t_span: float,
    h_slow: float,
    substeps: int,
) -> dict[str, Any]:
    """Multirate midpoint (RK2) on the fast layer, Euler on the slow layer."""
    if h_slow <= 0 or substeps < 1:
        raise ValueError("h_slow > 0 and substeps >= 1 required.")
    h_fast = h_slow / substeps
    y_fast = list(y_fast0)
    y_slow = list(y_slow0)
    n_slow = int(round(t_span / h_slow))
    series: list[dict[str, float]] = []
    t = 0.0
    for _ in range(n_slow):
        for _ in range(substeps):
            k1 = fast_rhs(y_fast, y_slow, t)
            mid = [yf + 0.5 * h_fast * k for yf, k in zip(y_fast, k1)]
            k2 = fast_rhs(mid, y_slow, t + 0.5 * h_fast)
            y_fast = [yf + h_fast * k for yf, k in zip(y_fast, k2)]
            t += h_fast
        d_slow = slow_rhs(y_fast, y_slow, t)
        y_slow = [ys + h_slow * ds for ys, ds in zip(y_slow, d_slow)]
        series.append({"t": t, "fast": list(y_fast), "slow": list(y_slow)})
    return {"series": series, "h_slow": h_slow, "h_fast": h_fast, "substeps": substeps}


def queue_to_ctm_example(
    demand_per_step: float,
    capacity_per_step: float,
    queue0: float = 0.0,
    cell0: float = 0.0,
    t_span: float = 10.0,
    h_slow: float = 1.0,
    substeps: int = 10,
) -> dict[str, Any]:
    """Slow origin queue -> fast 2-cell linear reservoir chain (CTM analogue).

    Queue loses min(queue, demand_rate) per slow step; cells discharge at
    capacity with first-order relaxation (dtau scaled by h_fast).
    Synthetic demo of the multirate pattern, not a traffic model.
    """
    tau = 2.0  # fast relaxation time constant

    # slow state = [queue]; fast state = [cell0, cell1]
    def fast_rhs(yf: list[float], ys: list[float], _t: float) -> list[float]:
        q = ys[0]
        inflow = min(q, demand_per_step * substeps) / (h_slow)  # avg rate into cell0
        c0, c1 = yf
        return [(inflow - c0) / tau, (c0 - c1) / tau]

    def slow_rhs(yf: list[float], ys: list[float], _t: float) -> list[float]:
        q = ys[0]
        sent = min(q, demand_per_step)
        return [-sent / h_slow]

    out = multirate_rk2(
        fast_rhs,
        slow_rhs,
        [cell0, 0.0],
        [queue0],
        t_span,
        h_slow,
        substeps,
    )
    return {
        "scheme": "multirate_rk2",
        "note": "Slow queue drains at demand_per_step/h_slow; fast cells relax with tau=2. Synthetic U.",
        "series": out["series"],
        "final": out["series"][-1] if out["series"] else None,
        "capacity_per_step": capacity_per_step,
    }
