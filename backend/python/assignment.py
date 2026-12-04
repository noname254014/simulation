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


def _path_cost_from_link_costs(
    links_in_path: Sequence[str],
    link_cost_s: dict[str, float],
) -> float:
    return sum(float(link_cost_s.get(l, 0.0)) for l in links_in_path)


def dynamic_asg_epoch(
    demands: Sequence[dict[str, Any]],
    paths: Sequence[dict[str, Any]],
    link_cost_s: dict[str, float],
    state: dict[str, Any],
    *,
    eta: float = 0.5,
    theta_min: float = 0.1,
    max_paths_per_od: int = 20,
) -> dict[str, Any]:
    """One epoch of near-dynamic assignment (spec §4.2, MOD-ASG pos 9).

    state carries across epochs:
      shares: {od_id: {path_index: share s_p}}  (path-choice distribution)
      smooth_cost: {link_id: smoothed cost c̄_a}
      n_od: {od_id: count} for step-size floor theta = max(1/n, theta_min)

    Per epoch: smooth link costs (closed -> inf), shortest-path choice per
    OD via current shares' path costs, replicate step-size update of shares
    toward the best path, excess-cost gap (DAT-ASG-03), then turning ratios
    are refreshed separately via ``turning_ratios``.

    Simplifications (U): path set is fixed (no shortest-path-tree
    re-enumeration, no dirty-origin detection, no K_max eviction).
    """
    if not (0.0 < eta <= 1.0):
        raise ValueError("eta must be in (0,1].")
    if theta_min <= 0:
        raise ValueError("theta_min must be positive.")

    smooth = dict(state.get("smooth_cost", {}))
    for lid, c in link_cost_s.items():
        smooth[lid] = (1.0 - eta) * smooth.get(lid, float(c)) + eta * float(c)
    # closed links -> infinite cost
    for lid, c in link_cost_s.items():
        if c == float("inf"):
            smooth[lid] = float("inf")

    shares = {od: dict(ps) for od, ps in state.get("shares", {}).items()}
    n_od = dict(state.get("n_od", {}))
    gap_num = 0.0
    gap_den = 0.0

    for od in demands:
        od_id = od["id"]
        demand = float(od["demand_vph"])
        od_paths = [p for p in paths if p["od"] == od_id]
        if not od_paths:
            continue
        # cost of each candidate path under smoothed link costs
        pcost = {}
        for p in od_paths:
            pcost[p["path_index"]] = _path_cost_from_link_costs(
                p["links"], smooth)
        finite = {k: v for k, v in pcost.items() if v < float("inf")}
        if not finite:
            # all paths broken: keep shares, gap contribution 0
            continue
        best_idx = min(finite, key=finite.get)
        # replicate update toward best path
        n_od[od_id] = n_od.get(od_id, 0) + 1
        theta = max(1.0 / n_od[od_id], theta_min)
        od_shares = shares.setdefault(od_id, {})
        # ensure all candidate paths have a share entry
        for p in od_paths:
            od_shares.setdefault(p["path_index"], 0.0)
        for pidx in list(od_shares):
            target = 1.0 if pidx == best_idx else 0.0
            od_shares[pidx] = (1.0 - theta) * od_shares[pidx] + theta * target
        # excess-cost gap contribution: sum s_p*(C_p - pi_w)
        pi_w = finite[best_idx]
        for p in od_paths:
            pidx = p["path_index"]
            if pidx in finite:
                c_p = pcost[pidx]
                f_p = demand * od_shares.get(pidx, 0.0)
                gap_num += f_p * (c_p - pi_w)
                gap_den += f_p * c_p

    gap = gap_num / gap_den if gap_den > 0 else 0.0
    new_state = {"smooth_cost": smooth, "shares": shares, "n_od": n_od}
    return {
        "state": new_state,
        "smooth_cost": smooth,
        "shares": shares,
        "excess_cost_gap": gap,
        "n_od": n_od,
        "note": ("ASG epoch §4.2: cost smoothing + replicate share update; "
                 "path set fixed (no tree re-enumeration). U."),
    }


def turning_ratios(
    shares: dict[str, dict[int, float]],
    demands: dict[str, float],
    node_out_edges: dict[str, list[str]],
    node_end_edges: dict[str, list[str]],
    path_links: dict[tuple[str, int], list[str]],
) -> dict[str, dict[str, float]]:
    """Turning ratios beta_{a->b} and beta_{a->sink} (spec §4.2).

    x_turn[a][b] = sum_od d_od * sum_p s_p * 1[(a,b) in path p]
    x_end[a]     = sum_od d_od * sum_p s_p * 1[last(p) = a]
    beta = x_turn / (sum_b' x_turn + x_end); empty denominator -> split
    by out-capacity placeholder (uniform here, deterministic).
    """
    x_turn: dict[str, dict[str, float]] = {}
    x_end: dict[str, float] = {}
    for (od_id, pidx), links in path_links.items():
        d = float(demands.get(od_id, 0.0))
        s = float(shares.get(od_id, {}).get(pidx, 0.0))
        flow = d * s
        if flow <= 0:
            continue
        for i, a in enumerate(links[:-1]):
            b = links[i + 1]
            x_turn.setdefault(a, {}).setdefault(b, 0.0)
            x_turn[a][b] += flow
        if links:
            last = links[-1]
            x_end[last] = x_end.get(last, 0.0) + flow
    beta: dict[str, dict[str, float]] = {}
    for a, outs in node_out_edges.items():
        denom = sum(x_turn.get(a, {}).values()) + x_end.get(a, 0.0)
        row: dict[str, float] = {}
        if denom <= 0:
            # no flow: uniform over valid out-edges + sink option (U)
            n_out = len(outs) + len(node_end_edges.get(a, []))
            share = 1.0 / n_out if n_out else 0.0
            for b in outs:
                row[b] = share
            for b in node_end_edges.get(a, []):
                row[b] = share
        else:
            for b in outs:
                row[b] = x_turn.get(a, {}).get(b, 0.0) / denom
            for b in node_end_edges.get(a, []):
                row[b] = x_end.get(a, 0.0) / denom
        if row:
            beta[a] = row
    return beta
