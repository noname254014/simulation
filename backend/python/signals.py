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
