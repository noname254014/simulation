"""MOD-ASG: static traffic assignment (section 4 of 02_MATH_AND_PHYSICS).

Implements the BPR volume-delay function, all-or-nothing (AON) loading,
Method of Successive Averages (MSA) for the user-equilibrium (Wardrop)
solution, marginal-cost Frank-Wolfe style loading for the system optimum,
and the UE/SO gap measures. Paths are enumerated per OD pair; the network
is small and synthetic. All parameters are unverified placeholders.
"""

from __future__ import annotations

from typing import Any, Sequence


def bpr_time(
    free_flow_s: float,
    capacity_vph: float,
    flow_vph: float,
    *,
    alpha: float = 0.15,
    beta: float = 4.0,
) -> float:
    """BPR volume-delay: t(x) = t0 * (1 + alpha * (x/c)^beta)."""
    t0 = float(free_flow_s)
    c = float(capacity_vph)
    x = float(flow_vph)
    if t0 <= 0 or c <= 0 or x < 0:
        raise ValueError("BPR requires positive t0/capacity and non-negative flow.")
    if alpha < 0 or beta <= 0:
        raise ValueError("BPR alpha must be >= 0 and beta > 0.")
    return t0 * (1.0 + alpha * (x / c) ** beta)


def _link_flows(
    path_flows: dict[tuple[str, int], float],
    paths: Sequence[dict[str, Any]],
) -> dict[str, float]:
    by_key = {(p["od"], p["path_index"]): p for p in paths}
    flows: dict[str, float] = {}
    for key, volume in path_flows.items():
        path = by_key[key]
        for link_id in path["links"]:
            flows[link_id] = flows.get(link_id, 0.0) + volume
    return flows


def _path_costs(
    path_flows: dict[tuple[str, int], float],
    paths: Sequence[dict[str, Any]],
    links: dict[str, dict[str, float]],
    *,
    marginal: bool = False,
) -> dict[tuple[str, int], float]:
    flows = _link_flows(path_flows, paths)
    costs: dict[tuple[str, int], float] = {}
    for od, path in enumerate(paths):
        total = 0.0
        for link_id in path["links"]:
            link = links[link_id]
            x = flows.get(link_id, 0.0)
            if marginal:
                # Marginal social cost: d(x*t(x))/dx = t(x) + x*t'(x)
                t = bpr_time(
                    link["free_flow_s"], link["capacity_vph"], x,
                    alpha=link.get("alpha", 0.15), beta=link.get("beta", 4.0),
                )
                t0, c = link["free_flow_s"], link["capacity_vph"]
                a, b = link.get("alpha", 0.15), link.get("beta", 4.0)
                dt = t0 * a * b * (x ** (b - 1.0)) / (c**b) if b != 1 else 0.0
                total += t + x * dt
            else:
                total += bpr_time(
                    link["free_flow_s"], link["capacity_vph"], x,
                    alpha=link.get("alpha", 0.15), beta=link.get("beta", 4.0),
                )
        costs[(path["od"], path["path_index"])] = total
    return costs


def _aon_direction(
    demands: Sequence[dict[str, Any]],
    paths: Sequence[dict[str, Any]],
    links: dict[str, dict[str, float]],
    costs: dict[tuple[str, int], float],
) -> dict[tuple[str, int], float]:
    direction: dict[tuple[str, int], float] = {}
    for od in demands:
        candidates = [
            (p["path_index"], costs[(od["id"], p["path_index"])])
            for p in paths
            if p["od"] == od["id"]
        ]
        if not candidates:
            raise ValueError(f"OD pair {od['id']} has no candidate paths.")
        best = min(candidates, key=lambda item: item[1])[0]
        direction[(od["id"], best)] = float(od["demand_vph"])
    return direction


def assign_static(
    demands: Sequence[dict[str, Any]],
    paths: Sequence[dict[str, Any]],
    links: dict[str, dict[str, float]],
    *,
    method: str = "ue",
    iterations: int = 100,
    tolerance: float = 1e-6,
) -> dict[str, Any]:
    """Static traffic assignment over enumerated paths.

    ``demands``: [{id, demand_vph}]
    ``paths``:   [{od, path_index, links: [link_id, ...]}]
    ``links``:   {link_id: {free_flow_s, capacity_vph, alpha?, beta?}}
    ``method``:  "aon" | "ue" (Wardrop, Beckmann via MSA) | "so" (system optimum)

    Returns link flows, path flows, total system cost, and the UE/SO gap.
    """
    if method not in {"aon", "ue", "so"}:
        raise ValueError("method must be 'aon', 'ue' or 'so'.")
    if iterations < 1:
        raise ValueError("iterations must be >= 1.")

    path_flows: dict[tuple[str, int], float] = {}
    marginal = method == "so"
    for iteration in range(1, iterations + 1):
        costs = _path_costs(path_flows, paths, links, marginal=marginal)
        direction = _aon_direction(demands, paths, links, costs)
        # First iteration is pure AON; later iterations average with 1/n (MSA).
        step = 1.0 if method == "aon" or iteration == 1 else 1.0 / iteration
        new_flows: dict[tuple[str, int], float] = {}
        keys = set(path_flows) | set(direction)
        for key in keys:
            new_flows[key] = path_flows.get(key, 0.0) + step * (
                direction.get(key, 0.0) - path_flows.get(key, 0.0)
            )
        change = sum(
            abs(new_flows[k] - path_flows.get(k, 0.0)) for k in new_flows
        )
        path_flows = new_flows
        if method == "aon":
            break
        if change < tolerance:
            break

    link_flow_map = _link_flows(path_flows, paths)
    user_costs = _path_costs(path_flows, paths, links)
    total_user_cost = sum(
        volume * user_costs[(od_id, pidx)]
        for (od_id, pidx), volume in path_flows.items()
    )

    # UE gap: sum x*t(x) - sum_od d_od * min_path_cost_od (Wardrop gap)
    min_cost_by_od: dict[str, float] = {}
    for od in demands:
        od_costs = [
            user_costs[(od["id"], p["path_index"])]
            for p in paths
            if p["od"] == od["id"]
        ]
        min_cost_by_od[od["id"]] = min(od_costs) if od_costs else 0.0
    min_total = sum(
        float(od["demand_vph"]) * min_cost_by_od[od["id"]] for od in demands
    )
    gap = total_user_cost - min_total
    relative_gap = gap / total_user_cost if total_user_cost else 0.0

    return {
        "method": method,
        "iterations_run": iteration,
        "link_flows_vph": link_flow_map,
        "path_flows_vph": {f"{od}:{idx}": v for (od, idx), v in path_flows.items()},
        "total_user_cost_s_vph": total_user_cost,
        "wardrop_gap": gap,
        "relative_gap": relative_gap,
        "converged": relative_gap < 1e-3,
        "note": "Synthetic enumerated-path assignment; not calibrated to Hanoi.",
    }
