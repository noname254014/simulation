"""MOD-ASG static equilibrium solvers (DOC-02 §4.1, §4.3, §4.4): UE / SO by MSA and Frank-Wolfe.

Kept apart from ``assignment.py`` (which feeds ``analysis.py`` and must keep its outputs unchanged):
this module adds what the spec asks for and the older code lacks -

* exact-line-search **Frank-Wolfe** (bisection on the derivative of Z) next to MSA (lambda_k = 1/k);
* the spec's **relative gap** RG(x) = (sum x t(x) - sum y t(x)) / sum y t(x)  (>= 0, = 0 at UE);
* general latency functions (non-negative polynomials, e.g. Braess ``x/100``; BPR) and **marginal-cost SO**;
* **Pigou tolls** tau_a = x_a^SO t'_a(x_a^SO) that make UE coincide with SO;
* **path enumeration** on arbitrary small graphs (Braess needs s-A-B-t, not just parallel links).

Everything is deterministic (sorted ids, fixed tie-breaks) and pure python; parameters are unverified
placeholders, closed-form checks are in ``tests/test_traffic_equilibrium.py``.
"""

from __future__ import annotations

import math
from typing import Any, Sequence

Link = dict[str, Any]


# --------------------------------------------------------------------------- latency functions
def _kind(link: Link) -> str:
    if "coeffs" in link:
        return "poly"
    if "free_flow_s" in link:
        return "bpr"
    raise ValueError("link needs either 'coeffs' (polynomial) or 'free_flow_s'/'capacity_vph' (BPR).")


def validate_link(link: Link) -> None:
    kind = _kind(link)
    if kind == "poly":
        coeffs = link["coeffs"]
        if not coeffs or any((not math.isfinite(c)) or c < 0 for c in coeffs):
            raise ValueError("polynomial latency needs finite non-negative coefficients (convexity, PoA theorem).")
    else:
        t0, cap = link["free_flow_s"], link["capacity_vph"]
        a, b = link.get("alpha", 0.15), link.get("beta", 4.0)
        if not (t0 > 0 and cap > 0 and a >= 0 and b >= 1):
            raise ValueError("BPR needs t0 > 0, capacity > 0, alpha >= 0, beta >= 1 (convex).")


def link_time(link: Link, x: float) -> float:
    """t_a(x): polynomial sum c_k x^k, or BPR t0 (1 + alpha (x/c)^beta)."""
    if x < 0:
        raise ValueError("flow must be non-negative.")
    if _kind(link) == "poly":
        return math.fsum(c * x**k for k, c in enumerate(link["coeffs"]))
    return link["free_flow_s"] * (1.0 + link.get("alpha", 0.15) * (x / link["capacity_vph"]) ** link.get("beta", 4.0))


def link_time_derivative(link: Link, x: float) -> float:
    """t'_a(x) (exact, including beta = 1)."""
    if _kind(link) == "poly":
        return math.fsum(k * c * x ** (k - 1) for k, c in enumerate(link["coeffs"]) if k >= 1)
    a, b, cap = link.get("alpha", 0.15), link.get("beta", 4.0), link["capacity_vph"]
    return link["free_flow_s"] * a * b * (x / cap) ** (b - 1.0) / cap


def link_marginal_time(link: Link, x: float) -> float:
    """Marginal social cost t_a + x t'_a (BPR: t0 [1 + alpha (beta + 1) (x/c)^beta])."""
    return link_time(link, x) + x * link_time_derivative(link, x)


def link_beckmann_integral(link: Link, x: float) -> float:
    """int_0^x t_a(s) ds (Beckmann objective term)."""
    if _kind(link) == "poly":
        return math.fsum(c * x ** (k + 1) / (k + 1) for k, c in enumerate(link["coeffs"]))
    a, b, cap = link.get("alpha", 0.15), link.get("beta", 4.0), link["capacity_vph"]
    return link["free_flow_s"] * (x + a * cap / (b + 1.0) * (x / cap) ** (b + 1.0))


# --------------------------------------------------------------------------- paths
def enumerate_simple_paths(
    links: dict[str, Link], origin: str, destination: str, *, max_paths: int = 20
) -> list[list[str]]:
    """All simple (node-loop-free) origin->destination paths as lists of link ids, in deterministic order.

    Links are ``{id: {"from": node, "to": node, ...}}``.  At most ``max_paths`` are returned (spec K_max = 20).
    """
    if origin == destination:
        raise ValueError("origin and destination must differ.")
    out_by_node: dict[str, list[str]] = {}
    for lid in sorted(links):
        out_by_node.setdefault(links[lid]["from"], []).append(lid)
    paths: list[list[str]] = []

    def dfs(node: str, visited: set[str], trail: list[str]) -> None:
        if len(paths) >= max_paths:
            return
        if node == destination:
            paths.append(list(trail))
            return
        for lid in out_by_node.get(node, []):
            nxt = links[lid]["to"]
            if nxt in visited:
                continue
            visited.add(nxt)
            trail.append(lid)
            dfs(nxt, visited, trail)
            trail.pop()
            visited.discard(nxt)

    dfs(origin, {origin}, [])
    return paths


# --------------------------------------------------------------------------- objective helpers
def total_system_cost(links: dict[str, Link], flows: dict[str, float]) -> float:
    """C(x) = sum_a x_a t_a(x_a) (TSTT; PCU.s/h when t is in s and x in PCU/h)."""
    return math.fsum(flows.get(a, 0.0) * link_time(l, flows.get(a, 0.0)) for a, l in links.items())


def beckmann_objective(links: dict[str, Link], flows: dict[str, float]) -> float:
    """Z(x) = sum_a int_0^{x_a} t_a(s) ds (minimised by UE)."""
    return math.fsum(link_beckmann_integral(l, flows.get(a, 0.0)) for a, l in links.items())


def _validate_problem(links: dict[str, Link], demands: Sequence[dict[str, Any]]) -> None:
    if not links:
        raise ValueError("need at least one link.")
    for link in links.values():
        validate_link(link)
        if "from" not in link or "to" not in link:
            raise ValueError("every link needs 'from' and 'to'.")
    if not demands:
        raise ValueError("need at least one OD demand.")
    seen: set[str] = set()
    for od in demands:
        if od["id"] in seen:
            raise ValueError("duplicate OD id.")
        seen.add(od["id"])
        if not (math.isfinite(od["demand"]) and od["demand"] >= 0):
            raise ValueError("demand must be finite and non-negative.")


def solve_equilibrium(
    links: dict[str, Link],
    demands: Sequence[dict[str, Any]],
    *,
    objective: str = "ue",
    algorithm: str = "frank_wolfe",
    max_iterations: int = 200,
    rg_tol: float = 1e-4,
    tolls: dict[str, float] | None = None,
    max_paths: int = 20,
    line_search_iterations: int = 80,
) -> dict[str, Any]:
    """Static UE (Wardrop / Beckmann) or SO (marginal-cost) assignment over enumerated paths (§4.3-§4.4).

    ``links``: {id: {"from","to", "coeffs": [...]}} or {"from","to","free_flow_s","capacity_vph","alpha","beta"}.
    ``demands``: [{"id", "origin", "destination", "demand"}] (PCU/h).  ``tolls`` adds tau_a to the *user's* cost
    (not to the reported system cost).  Round 1 is AON on free-flow costs (x^0 = 0, §4.3).

    ``algorithm``: "msa" (lambda_k = 1/k), "frank_wolfe" (lambda_k = argmin_{[0,1]} Z by bisection on dZ/dlambda)
    or "path_equilibration" (gradient-projection style flow shifts towards the cheapest path of each OD; much
    faster near the optimum than the FW zig-zag, e.g. when the optimum lies on a boundary, and still checked by
    the same RG).  Stops when RG <= ``rg_tol`` or after ``max_iterations`` (then ``converged = False``: the
    caller raises E-SIM-005, nothing is silently accepted).  For SO the gap is measured with marginal costs.
    """
    if objective not in {"ue", "so"}:
        raise ValueError("objective must be 'ue' or 'so'.")
    if algorithm not in {"msa", "frank_wolfe", "path_equilibration"}:
        raise ValueError("algorithm must be 'msa', 'frank_wolfe' or 'path_equilibration'.")
    if max_iterations < 1 or rg_tol < 0:
        raise ValueError("max_iterations >= 1 and rg_tol >= 0 required.")
    _validate_problem(links, demands)
    tolls = dict(tolls or {})
    if any(k not in links or v < 0 for k, v in tolls.items()):
        raise ValueError("tolls must refer to existing links and be non-negative.")

    link_ids = sorted(links)
    od_paths: dict[str, list[list[str]]] = {}
    for od in demands:
        paths = enumerate_simple_paths(links, od["origin"], od["destination"], max_paths=max_paths)
        if not paths and od["demand"] > 0:
            raise ValueError(f"OD {od['id']} has no path.")
        od_paths[od["id"]] = paths

    def link_cost(a: str, x: float) -> float:
        base = link_marginal_time(links[a], x) if objective == "so" else link_time(links[a], x)
        return base + (tolls.get(a, 0.0) if objective == "ue" else 0.0)

    def path_cost(path: list[str], flows: dict[str, float]) -> float:
        return math.fsum(link_cost(a, flows[a]) for a in path)

    def aon(flows: dict[str, float]) -> dict[tuple[str, int], float]:
        target: dict[tuple[str, int], float] = {}
        for od in demands:
            if od["demand"] <= 0:
                continue
            costs = [path_cost(p, flows) for p in od_paths[od["id"]]]
            best = min(range(len(costs)), key=lambda i: (costs[i], i))  # deterministic tie-break
            target[(od["id"], best)] = float(od["demand"])
        return target

    def to_link_flows(path_flows: dict[tuple[str, int], float]) -> dict[str, float]:
        flows = {a: 0.0 for a in link_ids}
        for (od_id, i), v in path_flows.items():
            for a in od_paths[od_id][i]:
                flows[a] += v
        return flows

    def link_cost_slope(a: str, x: float) -> float:
        """d(cost)/dx used only to size path-equilibration steps (central difference; accuracy is not critical)."""
        h = 1e-6 * max(1.0, abs(x))
        lo = max(0.0, x - h)
        return max((link_cost(a, x + h) - link_cost(a, lo)) / (x + h - lo), 1e-12)

    def gap_of(flows: dict[str, float]) -> float:
        y_link_ = to_link_flows(aon(flows))
        cx = math.fsum(flows[a] * link_cost(a, flows[a]) for a in link_ids)
        cy = math.fsum(y_link_[a] * link_cost(a, flows[a]) for a in link_ids)
        return (cx - cy) / cy if cy > 0 else 0.0

    x_path: dict[tuple[str, int], float] = {}
    x_link = {a: 0.0 for a in link_ids}
    rg = math.inf
    converged = False
    iterations = 0
    if algorithm == "path_equilibration":
        x_path = aon(x_link)
        x_link = to_link_flows(x_path)
        for k in range(1, max_iterations + 1):
            iterations = k - 1
            rg = gap_of(x_link)
            if rg <= rg_tol:
                converged = True
                break
            iterations = k
            for od in demands:
                if od["demand"] <= 0:
                    continue
                paths = od_paths[od["id"]]
                costs = [path_cost(p, x_link) for p in paths]
                q = min(range(len(paths)), key=lambda i: (costs[i], i))
                for i, p in enumerate(paths):
                    f_p = x_path.get((od["id"], i), 0.0)
                    if i == q or f_p <= 0.0 or costs[i] <= costs[q]:
                        continue
                    sym = set(p) ^ set(paths[q])
                    slope = math.fsum(link_cost_slope(a, x_link[a]) for a in sym)
                    shift = min(f_p, (costs[i] - costs[q]) / slope)
                    x_path[(od["id"], i)] = f_p - shift
                    x_path[(od["id"], q)] = x_path.get((od["id"], q), 0.0) + shift
                    x_link = to_link_flows(x_path)
                    costs = [path_cost(pp, x_link) for pp in paths]
                    q = min(range(len(paths)), key=lambda j: (costs[j], j))
        else:
            rg = gap_of(x_link)
            converged = rg <= rg_tol
    else:  # MSA / Frank-Wolfe
        for k in range(1, max_iterations + 1):
            iterations = k
            y_path = aon(x_link)
            y_link = to_link_flows(y_path)
            cost_x = math.fsum(x_link[a] * link_cost(a, x_link[a]) for a in link_ids)
            cost_y = math.fsum(y_link[a] * link_cost(a, x_link[a]) for a in link_ids)
            if k > 1:
                rg = (cost_x - cost_y) / cost_y if cost_y > 0 else 0.0
                if rg <= rg_tol:
                    converged = True
                    iterations = k - 1
                    break
            if k == 1:
                lam = 1.0
            elif algorithm == "msa":
                lam = 1.0 / k
            else:
                def dz(lmb: float) -> float:
                    return math.fsum(
                        (y_link[a] - x_link[a]) * link_cost(a, x_link[a] + lmb * (y_link[a] - x_link[a]))
                        for a in link_ids
                    )
                if dz(1.0) <= 0.0:
                    lam = 1.0
                elif dz(0.0) >= 0.0:
                    lam = 0.0
                else:
                    lo, hi = 0.0, 1.0
                    for _ in range(line_search_iterations):
                        mid = 0.5 * (lo + hi)
                        if dz(mid) < 0.0:
                            lo = mid
                        else:
                            hi = mid
                    lam = 0.5 * (lo + hi)
            keys = set(x_path) | set(y_path)
            x_path = {key: x_path.get(key, 0.0) + lam * (y_path.get(key, 0.0) - x_path.get(key, 0.0)) for key in keys}
            x_link = to_link_flows(x_path)
        else:
            # loop ended without break: evaluate the gap of the final iterate once more
            y_link = to_link_flows(aon(x_link))
            cost_x = math.fsum(x_link[a] * link_cost(a, x_link[a]) for a in link_ids)
            cost_y = math.fsum(y_link[a] * link_cost(a, x_link[a]) for a in link_ids)
            rg = (cost_x - cost_y) / cost_y if cost_y > 0 else 0.0
            converged = rg <= rg_tol

    # per-OD reporting
    path_report: dict[str, list[dict[str, Any]]] = {}
    for od in demands:
        rows = []
        for i, p in enumerate(od_paths[od["id"]]):
            rows.append({
                "path_index": i,
                "links": list(p),
                "flow": x_path.get((od["id"], i), 0.0),
                "travel_time": math.fsum(link_time(links[a], x_link[a]) for a in p),
                "user_cost": math.fsum(link_time(links[a], x_link[a]) + tolls.get(a, 0.0) for a in p),
            })
        path_report[od["id"]] = rows
    total = total_system_cost(links, x_link)
    demand_total = math.fsum(od["demand"] for od in demands)
    return {
        "objective": objective,
        "algorithm": algorithm,
        "link_flows": x_link,
        "path_flows": path_report,
        "total_cost": total,
        "mean_travel_time": total / demand_total if demand_total > 0 else 0.0,
        "beckmann": beckmann_objective(links, x_link),
        "relative_gap": rg,
        "iterations": iterations,
        "converged": converged,
        "max_iterations": max_iterations,
        "rg_tol": rg_tol,
        "status": "converged" if converged else "E-SIM-005: iteration limit reached before RG tolerance",
    }


# --------------------------------------------------------------------------- PoA, tolls
def poa_upper_bound(p: int) -> float:
    """Roughgarden-Tardos bound for polynomial latencies of degree <= p: [1 - p/(p+1)^((p+1)/p)]^-1 (§4.4)."""
    if p < 1:
        raise ValueError("p must be >= 1.")
    return 1.0 / (1.0 - p / (p + 1) ** ((p + 1) / p))


def pigou_tolls(links: dict[str, Link], so_flows: dict[str, float]) -> dict[str, float]:
    """Marginal-cost (Pigou) tolls tau_a = x_a^SO t'_a(x_a^SO): UE with these tolls reproduces SO (§4.4)."""
    return {a: so_flows[a] * link_time_derivative(l, so_flows[a]) for a, l in links.items()}


def price_of_anarchy(
    links: dict[str, Link],
    demands: Sequence[dict[str, Any]],
    *,
    rg_tol: float = 1e-9,
    max_iterations: int = 5000,
    algorithm: str = "path_equilibration",
) -> dict[str, Any]:
    """Solve UE and SO and report PoA = C(x^UE) / C(x^SO) with both solutions."""
    ue = solve_equilibrium(links, demands, objective="ue", rg_tol=rg_tol, max_iterations=max_iterations,
                           algorithm=algorithm)
    so = solve_equilibrium(links, demands, objective="so", rg_tol=rg_tol, max_iterations=max_iterations,
                           algorithm=algorithm)
    return {
        "ue": ue,
        "so": so,
        "poa": ue["total_cost"] / so["total_cost"] if so["total_cost"] > 0 else float("nan"),
    }


# --------------------------------------------------------------------------- canonical networks (§4.4 table)
def pigou_network(total_flow: float = 1.0) -> tuple[dict[str, Link], list[dict[str, Any]]]:
    """Two parallel links s->t with latency x and constant 1."""
    links = {"var": {"from": "s", "to": "t", "coeffs": [0.0, 1.0]},
             "const": {"from": "s", "to": "t", "coeffs": [1.0]}}
    return links, [{"id": "w", "origin": "s", "destination": "t", "demand": total_flow}]


def braess_network(n_vehicles: float = 4000.0, *, with_shortcut: bool = True) -> tuple[dict[str, Link], list[dict[str, Any]]]:
    """Braess: s->A and B->t with latency x/100, A->t and s->B constant 45, optional A->B with cost 0."""
    links: dict[str, Link] = {
        "sA": {"from": "s", "to": "A", "coeffs": [0.0, 0.01]},
        "At": {"from": "A", "to": "t", "coeffs": [45.0]},
        "sB": {"from": "s", "to": "B", "coeffs": [45.0]},
        "Bt": {"from": "B", "to": "t", "coeffs": [0.0, 0.01]},
    }
    if with_shortcut:
        links["AB"] = {"from": "A", "to": "B", "coeffs": [0.0]}
    return links, [{"id": "w", "origin": "s", "destination": "t", "demand": n_vehicles}]


def two_route_bpr_network(
    demand: float = 4000.0,
    t0: tuple[float, float] = (10.0, 15.0),
    capacity: tuple[float, float] = (2000.0, 3000.0),
    alpha: float = 0.15,
    beta: float = 4.0,
) -> tuple[dict[str, Link], list[dict[str, Any]]]:
    """§4.3 two-path example: t0 = (10, 15) s, c = (2000, 3000) PCU/h, D = 4000 PCU/h, standard BPR."""
    links = {
        f"r{i + 1}": {"from": "s", "to": "t", "free_flow_s": t0[i], "capacity_vph": capacity[i],
                      "alpha": alpha, "beta": beta}
        for i in range(2)
    }
    return links, [{"id": "w", "origin": "s", "destination": "t", "demand": demand}]
