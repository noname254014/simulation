"""SUP sector pack lite — essential-goods supply nodes (doc 20 §8, reduced).

Inventory dynamics per node (goods group x district), reduced:

- ``inventory_step``: S^{k+1} = S^k + dt*(F_in - F_out - L), clamped to
  [0, S_max]; shortage flag when unmet demand persists (INV-16 stock
  conservation)
- ``fill_rate``: delivered / required ratio — the pack's service level phi
  (doc 20 §1.2: SUP phi = quantity delivered / quantity needed)
- ``rationing_policy``: proportional vs priority allocation of scarce stock

All flows synthetic U.
"""

from __future__ import annotations

from typing import Any


def inventory_step(
    stock: float,
    inflow: float,
    outflow: float,
    demand: float,
    capacity: float,
    dt_hours: float,
) -> dict[str, Any]:
    """One inventory update (units). outflow is the *attempted* draw;
    actual served = min(outflow, available after inflow).

    stock_next = stock + dt*(inflow - served - spoilage_loss_rate*stock)
    spoilage included via loss = spoilage_rate * stock * dt.
    """
    if stock < 0 or capacity <= 0 or dt_hours <= 0:
        raise ValueError("bad inventory parameters.")
    inflow_u = inflow * dt_hours
    spoilage_u = stock * min(0.05, 0.01 * dt_hours)  # U: 1%/h spoilage cap
    available = max(0.0, stock + inflow_u - spoilage_u)
    served = min(outflow * dt_hours, available, demand * dt_hours)
    stock_next = min(capacity, available - served)
    unmet = max(0.0, demand * dt_hours - served)
    return {
        "stock_next": stock_next,
        "served": served,
        "unmet_demand": unmet,
        "inflow": inflow_u,
        "spoilage_loss": spoilage_u,
        "fill_rate": (served / (demand * dt_hours)) if demand > 0 else 1.0,
        "stock_ratio": stock_next / capacity,
        "conservation_residual":
            stock_next - (stock + inflow_u - spoilage_u - served),
        "note": "INV-16: mass conserved up to clamping at capacity.",
    }


def fill_rate_series(
    stock: float,
    inflow: float,
    demand: float,
    capacity: float,
    steps: int,
    dt_hours: float = 1.0,
) -> dict[str, Any]:
    """Roll inventory_step over time; returns fill-rate trajectory."""
    s = stock
    fr = []
    unmet_total = 0.0
    for _ in range(steps):
        r = inventory_step(s, inflow, demand, demand, capacity, dt_hours)
        s = r["stock_next"]
        fr.append(r["fill_rate"])
        unmet_total += r["unmet_demand"]
    return {"fill_rates": fr, "mean_fill_rate": sum(fr) / len(fr),
            "total_unmet": unmet_total, "final_stock": s}


def rationing_allocate(
    stock: float,
    demands: list[float],
    priorities: list[float] | None = None,
) -> dict[str, Any]:
    """Allocate scarce stock across nodes.

    proportional: each gets stock * d_i / sum(d)
    priority: sort by priority desc, fill greedily
    Returns allocations and unmet per node.
    """
    total_d = sum(demands)
    if total_d <= 0:
        return {"allocations": [0.0] * len(demands),
                "unmet": list(demands), "mode": "none"}
    if stock >= total_d:
        return {"allocations": list(demands), "unmet": [0.0] * len(demands),
                "mode": "full"}

    if priorities is None:
        alloc = [stock * d / total_d for d in demands]
        return {"allocations": alloc,
                "unmet": [d - a for d, a in zip(demands, alloc)],
                "mode": "proportional"}

    order = sorted(range(len(demands)),
                   key=lambda i: priorities[i], reverse=True)
    alloc = [0.0] * len(demands)
    remaining = stock
    for i in order:
        a = min(demands[i], remaining)
        alloc[i] = a
        remaining -= a
        if remaining <= 0:
            break
    return {"allocations": alloc,
            "unmet": [d - a for d, a in zip(demands, alloc)],
            "mode": "priority"}
