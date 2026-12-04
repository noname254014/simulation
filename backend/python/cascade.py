"""MOD-CAS: infrastructure cascade (Motter-Lai style) and network resilience (§8.4-8.6).

Motter-Lai 2002 cascade on a weighted network:
    node i fails when load L_i = sum_j w_ij * theta_j exceeds capacity
    C_i = 1 - alpha * (b_i - b_min)/(b_max - b_min), where b_i is betweenness.
Iterate: remove failed nodes, redistribute flow, repeat until stable.

Also provides k-core decomposition and a simple bond-percolation threshold
estimate. All are structural/synthetic analyses (U).
"""

from __future__ import annotations

import heapq
import math
from collections import defaultdict
from typing import Any


def _dijkstra(n: int, adj: dict[int, dict[int, float]], src: int):
    dist = [float("inf")] * n
    prev = [-1] * n
    dist[src] = 0.0
    pq = [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in adj.get(u, {}).items():
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))
    return dist, prev


def betweenness_centrality(n: int, edges: list[tuple[int, int, float]]) -> list[float]:
    """Approximate weighted betweenness via Dijkstra + path counting."""
    adj: dict[int, dict[int, float]] = defaultdict(dict)
    for u, v, w in edges:
        adj[u][v] = w
        adj[v][u] = w
    bc = [0.0] * n
    for s in range(n):
        dist, prev = _dijkstra(n, adj, s)
        # count shortest paths and accumulate
        # dependency accumulation (Brandes) — simplified: count via predecessors
        sigma = [0.0] * n
        sigma[s] = 1.0
        order = sorted(range(n), key=lambda x: dist[x])
        for v in reversed(order):
            if math.isinf(dist[v]):
                continue
            # predecessors: nodes u with dist[u]+w(u,v)==dist[v]
            for u, w in adj.get(v, {}).items():
                if abs(dist[u] + w - dist[v]) < 1e-9:
                    sigma[u] += sigma[v]
        delta = [0.0] * n
        for v in reversed(order):
            if math.isinf(dist[v]) or v == s:
                continue
            for u, w in adj.get(v, {}).items():
                if abs(dist[u] + w - dist[v]) < 1e-9 and sigma[v] > 0:
                    delta[u] += (sigma[u] / sigma[v]) * (1 + delta[v])
            bc[v] += delta[v] if v != s else 0.0
    # normalize: undirected -> divide by 2
    return [x / 2.0 for x in bc]


def motter_lai_cascade(
    n: int,
    edges: list[tuple[int, int, float]],
    alpha: float,
    max_rounds: int = 50,
) -> dict[str, Any]:
    """Run the Motter-Lai cascade; returns failed set per round.

    alpha in [0,1]: higher alpha => more capacity heterogeneity => larger cascades.
    """
    adj_edges = [e for e in edges]
    active = set(range(n))
    # capacities from betweenness on the full network
    bc = betweenness_centrality(n, adj_edges)
    bmin, bmax = min(bc), max(bc)
    capacity = [1.0 - alpha * ((b - bmin) / (bmax - bmin) if bmax > bmin else 0.0) for b in bc]
    rounds = []
    for _ in range(max_rounds):
        sub_edges = [e for e in adj_edges if e[0] in active and e[1] in active]
        # loads: recompute betweenness on remaining network
        rem = sorted(active)
        idx = {node: i for i, node in enumerate(rem)}
        sub = [(idx[u], idx[v], w) for u, v, w in sub_edges]
        if not rem:
            failed_now = []
        else:
            bc_sub = betweenness_centrality(len(rem), sub) if sub else [0.0] * len(rem)
            loads = {rem[i]: bc_sub[i] for i in range(len(rem))}
            failed_now = [node for node in rem if loads.get(node, 0.0) > capacity[node]]
        if not failed_now:
            break
        for node in failed_now:
            active.discard(node)
        rounds.append(sorted(failed_now))
    total_failed = n - len(active)
    return {
        "failed_per_round": rounds,
        "total_failed": total_failed,
        "survivors": len(active),
        "cascade_size": total_failed / n,
        "note": "Motter-Lai 2002 overload cascade; capacities U/synthetic.",
    }


def k_core(n: int, edges: list[tuple[int, int, float]], k: int) -> list[int]:
    """Return nodes in the k-core (unweighted degree)."""
    adj: dict[int, set[int]] = defaultdict(set)
    for u, v, _ in edges:
        adj[u].add(v)
        adj[v].add(u)
    degree = {i: len(adj.get(i, ())) for i in range(n)}
    removed = set()
    stack = [i for i in range(n) if degree[i] < k]
    while stack:
        u = stack.pop()
        if u in removed:
            continue
        removed.add(u)
        for v in adj.get(u, ()):
            if v not in removed:
                degree[v] -= 1
                if degree[v] < k:
                    stack.append(v)
    return sorted(set(range(n)) - removed)


def percolation_threshold_er(avg_degree: float) -> float:
    """Bond/site percolation threshold estimate for ER-like networks.

    For configuration model: p_c = <k> / (<k^2> - <k>). For Poisson (ER):
    <k^2>-<k> = <k>^2 => p_c = 1/<k>. Returns None if avg_degree <= 1.
    """
    if avg_degree <= 1:
        return None
    return 1.0 / avg_degree


def sir_final_size(avg_degree: float, beta: float, gamma: float) -> dict[str, float]:
    """SIR epidemic final-size estimate via message-passing for ER networks.

    R0 = beta/gamma * (avg_degree - 1) approx for configuration model;
    final fraction r solves r = 1 - exp(-R0 * r) (Poisson approx).
    """
    if gamma <= 0:
        raise ValueError("gamma must be positive.")
    R0 = (beta / gamma) * max(0.0, avg_degree - 1.0)
    if R0 <= 1:
        return {"R0": R0, "final_fraction": 0.0}
    # solve r = 1 - exp(-R0 r) by fixed point
    r = 0.5
    for _ in range(1000):
        r_new = 1.0 - math.exp(-R0 * r)
        if abs(r_new - r) < 1e-12:
            break
        r = r_new
    return {"R0": R0, "final_fraction": r}


def viability_1d_interval(
    lo: float,
    hi: float,
    f,
    safe_set,
    dt: float = 1.0,
    steps: int = 100,
    n_grid: int = 200,
) -> dict:
    """Approximate viability kernel for a 1-D controlled system (§15 viability).

    Discretize [lo,hi] into n_grid states; a state is viable if there EXISTS a
    control keeping it inside safe_set for `steps` steps under dynamics
    x' = x + f(x, u)*dt with u sampled from a small grid. Backward induction.
    Returns surviving interval endpoints approximation. U/simplified.
    """
    if not (lo < hi) or dt <= 0 or steps < 1 or n_grid < 2:
        raise ValueError("bad parameters")
    controls = [i / 10.0 for i in range(-10, 11)]  # u in [-1,1]
    states = [lo + (hi - lo) * i / (n_grid - 1) for i in range(n_grid)]
    viable = set(range(n_grid))
    for _ in range(steps):
        new_viable = set()
        for idx in viable:
            x = states[idx]
            if not safe_set(x):
                continue
            # exists control keeping successor viable or safe boundary
            ok = False
            for u in controls:
                xn = x + f(x, u) * dt
                if not safe_set(xn):
                    continue
                # successor must be in viable set or on boundary grid
                j = min(range(n_grid), key=lambda k: abs(states[k] - xn))
                if j in viable or abs(states[j] - xn) < (hi - lo) / n_grid:
                    ok = True
                    break
            if ok:
                new_viable.add(idx)
        viable = new_viable
        if not viable:
            break
    if not viable:
        return {"viable": False, "interval": None}
    vs = [states[i] for i in sorted(viable)]
    return {
        "viable": True,
        "interval": (min(vs), max(vs)),
        "n_viable_states": len(vs),
        "note": "Grid-approximate viability kernel; U simplification of §15.",
    }


def simulate_sir(
    n: int,
    beta: float,
    gamma: float,
    i0: float,
    dt: float,
    steps: int,
) -> dict:
    """SIR ODE simulation (well-mixed, mean-field).

    dS/dt = -beta S I / N ; dI/dt = beta S I / N - gamma I ; dR/dt = gamma I.
    Fractions in [0,1]. Returns time series. U/simplified.
    """
    if n <= 0 or beta < 0 or gamma <= 0 or i0 <= 0 or dt <= 0 or steps < 1:
        raise ValueError("invalid parameters")
    if i0 > 1:
        i0 /= n
    S, I, R = 1.0 - i0, i0, 0.0
    series = [{"step": 0, "t": 0.0, "S": S, "I": I, "R": R}]
    for k in range(1, steps + 1):
        dS = -beta * S * I
        dI = beta * S * I - gamma * I
        dR = gamma * I
        S += dS * dt
        I += dI * dt
        R += dR * dt
        # clamp tiny negative drift
        S = max(0.0, S); I = max(0.0, I); R = max(0.0, R)
        series.append({"step": k, "t": k * dt, "S": S, "I": I, "R": R})
    return {
        "series": series,
        "final": {"S": S, "I": I, "R": R},
        "R0": beta / gamma,
        "note": "Mean-field SIR; ignores network structure (see message-passing final size).",
    }


def viability_2d_kernel(
    x_bounds: tuple[float, float],
    y_bounds: tuple[float, float],
    f,
    safe_set,
    controls: list[tuple[float, float]],
    dt: float = 1.0,
    steps: int = 30,
    grid: int = 15,
) -> dict:
    """Grid-approximate viability kernel for a 2-D controlled system (§15).

    State (x,y); dynamics x' = x + f(x,y,u)*dt with u in controls.
    Backward induction over a grid; returns count and bounding box of the
    viable region. U/simplified — coarse grid, no interpolation.
    """
    if grid < 3 or dt <= 0 or steps < 1:
        raise ValueError("bad parameters")
    xs = [x_bounds[0] + (x_bounds[1] - x_bounds[0]) * i / (grid - 1) for i in range(grid)]
    ys = [y_bounds[0] + (y_bounds[1] - y_bounds[0]) * j / (grid - 1) for j in range(grid)]
    viable = {(i, j) for i in range(grid) for j in range(grid)
              if safe_set(xs[i], ys[j])}
    for _ in range(steps):
        new_viable = set()
        for (i, j) in viable:
            x, y = xs[i], ys[j]
            for (ux, uy) in controls:
                dx, dy = f(x, y, ux, uy)
                xn, yn = x + dx * dt, y + dy * dt
                if not (x_bounds[0] <= xn <= x_bounds[1] and y_bounds[0] <= yn <= y_bounds[1]):
                    continue
                if not safe_set(xn, yn):
                    continue
                # nearest grid cell must be viable or boundary-close
                ii = min(range(grid), key=lambda k: abs(xs[k] - xn))
                jj = min(range(grid), key=lambda k: abs(ys[k] - yn))
                if (ii, jj) in viable:
                    new_viable.add((i, j))
                    break
        viable = new_viable
        if not viable:
            break
    if not viable:
        return {"viable": False, "n_viable": 0}
    iv = [i for i, _ in viable]
    jv = [j for _, j in viable]
    return {
        "viable": True,
        "n_viable": len(viable),
        "n_grid": grid * grid,
        "bounding_box": {
            "x": [xs[min(iv)], xs[max(iv)]],
            "y": [ys[min(jv)], ys[max(jv)]],
        },
        "note": "2-D grid viability kernel, nearest-cell approximation. U.",
    }


def _spectral_radius_square(mat: list[list[float]], iters: int = 500,
                            tol: float = 1e-10) -> float:
    """Perron root of a non-negative square matrix via power iteration."""
    n = len(mat)
    if n == 0:
        return 0.0
    v = [1.0 / math.sqrt(n)] * n
    lam = 0.0
    for _ in range(iters):
        w = [sum(mat[i][j] * v[j] for j in range(n)) for i in range(n)]
        norm = math.sqrt(sum(x * x for x in w))
        if norm == 0.0:
            return 0.0
        v = [x / norm for x in w]
        lam_new = sum(v[i] * sum(mat[i][j] * v[j] for j in range(n))
                      for i in range(n))
        if abs(lam_new - lam) < tol:
            return abs(lam_new)
        lam = lam_new
    return abs(lam)


def resilience_rc_index(
    n_bus: int,
    branches: list[tuple[int, int, float]],
    flows: list[float],
    ratings: list[float],
    ref: int = 0,
) -> dict[str, Any]:
    """Dynamic cascade number R_c(t) = rho(M(t)) (spec §8.5, heuristic).

    M[l][k] = 1 iff outage of branch k overloads branch l under the DC
    LODF approximation: |f_l + LODF[l,k]*f_k| > rating_l.

    Screening index only — NOT a phase threshold (spec §8.5 limits: ignores
    accumulation, ordering, islanding; cost O(m n^2), m <= few hundred).
    """
    m = len(branches)
    if m == 0:
        return {"R_c": 0.0, "note": "empty network."}
    if len(flows) != m or len(ratings) != m:
        raise ValueError("flows and ratings must match branch count.")
    if any(r <= 0 for r in ratings):
        raise ValueError("ratings must be positive.")

    from powergrid import lodf
    L = lodf(n_bus, branches, ref)

    M = [[0.0] * m for _ in range(m)]
    for k in range(m):
        if abs(flows[k]) < 1e-12:
            continue  # zero-flow outage cannot propagate via LODF
        for l in range(m):
            if l == k:
                continue
            post = flows[l] + L[l][k] * flows[k]
            if abs(post) > ratings[l]:
                M[l][k] = 1.0
    children = [sum(M[l][k] for l in range(m)) for k in range(m)]
    rc = _spectral_radius_square(M)
    return {
        "R_c": rc,
        "M": M,
        "children_per_branch": children,
        "interpretation": ("vulnerable (branching >1)" if rc > 1.0
                           else "subcritical" if rc > 0 else "no coupling"),
        "note": ("LODF-based screening index, not a phase threshold; "
                 "ignores accumulation/order/islanding (spec §8.5). U."),
    }
