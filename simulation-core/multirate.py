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


# ---------------------------------------------------------------------------------------------------------------
# Additive (B56-B57).
#  * ``queue_to_ctm_example`` hands the fast layer an inflow RATE of min(q, demand*substeps)/h_slow while the slow
#    queue only loses min(q, demand) per slow step: the flux seen by the fast layer is ``substeps`` times the flux
#    that left the slow layer (flux matching is the whole point of a multirate coupling, DOC-02 section 2).  Its cells
#    are also first-order filters of a RATE, not stocks, so nothing is conserved.
#  * ``multirate_*`` use n_slow = round(t_span / h_slow): t_span = 10.4 with h_slow = 1 silently integrates to 10.
# ---------------------------------------------------------------------------------------------------------------
def slow_step_count(t_span: float, h_slow: float, tol: float = 1e-9) -> int:
    """Number of slow steps; raises unless t_span is an integer multiple of h_slow (no silent rounding of the horizon)."""
    if not (isinstance(t_span, (int, float)) and isinstance(h_slow, (int, float))) or isinstance(t_span, bool) or isinstance(h_slow, bool):
        raise ValueError("t_span and h_slow must be numbers.")
    if not (t_span > 0 and h_slow > 0 and t_span < float("inf") and h_slow < float("inf")):
        raise ValueError("t_span > 0 and h_slow > 0 required.")
    ratio = t_span / h_slow
    n = int(round(ratio))
    if n < 1 or abs(ratio - n) > tol * max(1.0, ratio):
        raise ValueError(f"t_span / h_slow = {ratio:.12g} is not an integer; the horizon would be silently truncated.")
    return n


def queue_to_ctm_conserving(
    demand_per_step: float,
    capacity_per_step: float,
    queue0: float = 0.0,
    cell0: float = 0.0,
    t_span: float = 10.0,
    h_slow: float = 1.0,
    substeps: int = 10,
    tau: float = 2.0,
) -> dict[str, Any]:
    """Flux-matched variant: stocks Q (slow) and c0, c1, E (fast) with Q + c0 + c1 + E conserved to round-off.

    The slow layer decides ``sent = min(Q, demand_per_step)`` at the start of a slow step and removes it at the end;
    the fast layer receives the constant rate ``sent / h_slow`` during that step (so the integral equals ``sent``).
    Cell outflows are ``min(c/tau, capacity_per_step / h_slow)``; E accumulates what leaves cell 1.
    Returns the series, the final state and ``mass_error`` = max |Q + c0 + c1 + E - (Q0 + c0_0)|.
    """
    for name, v in (("demand_per_step", demand_per_step), ("capacity_per_step", capacity_per_step), ("queue0", queue0),
                    ("cell0", cell0), ("tau", tau)):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or v in (float("inf"), float("-inf")):
            raise ValueError(f"{name} must be finite.")
    if demand_per_step < 0 or capacity_per_step <= 0 or queue0 < 0 or cell0 < 0 or tau <= 0:
        raise ValueError("need demand >= 0, capacity > 0, queue0 >= 0, cell0 >= 0, tau > 0.")
    n_slow = slow_step_count(t_span, h_slow)
    cap_rate = capacity_per_step / h_slow

    def fast_rhs(yf: list[float], ys: list[float], _t: float) -> list[float]:
        inflow = min(ys[0], demand_per_step) / h_slow
        out0 = min(yf[0] / tau, cap_rate)
        out1 = min(yf[1] / tau, cap_rate)
        return [inflow - out0, out0 - out1, out1]

    def slow_rhs(_yf: list[float], ys: list[float], _t: float) -> list[float]:
        return [-min(ys[0], demand_per_step) / h_slow]

    # advance one slow step at a time so that the slow update uses the queue at the START of the step
    total0 = queue0 + cell0
    state_fast, state_slow = [cell0, 0.0, 0.0], [queue0]
    series: list[dict[str, Any]] = []
    mass_error = 0.0
    for k in range(n_slow):
        out = multirate_rk2(fast_rhs, slow_rhs, state_fast, state_slow, h_slow, h_slow, substeps)
        last = out["series"][-1]
        state_fast, state_slow = last["fast"], last["slow"]
        total = state_slow[0] + sum(state_fast)
        mass_error = max(mass_error, abs(total - total0))
        series.append({"t": (k + 1) * h_slow, "queue": state_slow[0], "cell0": state_fast[0], "cell1": state_fast[1],
                       "exited": state_fast[2]})
    return {"series": series, "final": series[-1], "mass_error": mass_error, "total0": total0,
            "label": "flux-matched multirate demo; synthetic parameters U"}
