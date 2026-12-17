"""MOD-CAS: infrastructure cascade (Motter-Lai style) and network resilience (§8.4-8.6).

Motter-Lai 2002 cascade on a weighted network:
    node i fails when load L_i = sum_j w_ij * theta_j exceeds capacity
    C_i = 1 - alpha * (b_i - b_min)/(b_max - b_min), where b_i is betweenness.
Iterate: remove failed nodes, redistribute flow, repeat until stable.

Also provides k-core decomposition and a simple bond-percolation threshold
estimate. All are structural/synthetic analyses (U).

DOC-02 section 15 audit (Batch 15): the betweenness here was wrong (path counts were accumulated against the BFS
direction, so every node got 0 and no Motter-Lai cascade ever propagated); it now delegates to ``centrality.betweenness``
(Brandes).  ``motter_lai_cascade`` uses C_i = (1 + alpha) L_i(0) of DOC-02 8.4 with the load being the weighted node
betweenness, an explicit initial failure and a ``converged`` flag.  ``k_core`` delegates to ``percolation`` (O(m) peeling,
simple graphs only).  ``sir_final_size`` follows 15.8 (T = beta/(beta+gamma), Poisson S = 1 - exp(-z T S)); the previous
mean-field mix of beta/gamma and <k>-1 was not that model.  ``simulate_sir`` / ``viability_2d_kernel`` are unchanged because
``analysis.py`` still calls them; exact 1-D viability and SIR thresholds live in ``viability`` and ``percolation``.
"""

from __future__ import annotations

import heapq
import math
from typing import Any, Callable

import numpy as np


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
    """Weighted (length) node betweenness, unordered pairs (Brandes); see ``centrality.betweenness``."""
    import centrality

    return centrality.betweenness(n, edges, weighted=True)


def motter_lai_cascade(
    n: int,
    edges: list[tuple[int, int, float]],
    alpha: float,
    max_rounds: int = 50,
    initial_failures: tuple[int, ...] | list[int] = (),
) -> dict[str, Any]:
    """Motter-Lai (2002) overload cascade (DOC-02 8.4): load = node betweenness, capacity C_i = (1 + alpha) L_i(0).

    The initial failures are removed first; then, round by round, loads are recomputed on the surviving graph and every node
    with L_i > C_i is removed (synchronous update) until none is overloaded or ``max_rounds`` is hit (``converged`` False).
    With no initial failure nothing can fail (L_i(0) <= C_i).  A relative 1e-12 guard keeps float noise from failing a node
    whose load is unchanged.  Label U: alpha is a synthetic tolerance and the outcome is sensitive to it (report a range).
    """
    import centrality

    if alpha < 0 or not math.isfinite(alpha) or max_rounds < 1:
        raise ValueError("need alpha >= 0 and max_rounds >= 1")
    init = sorted({int(v) for v in initial_failures})
    if any(not 0 <= v < n for v in init):
        raise ValueError("initial failure out of range")
    load0 = centrality.betweenness(n, edges, weighted=True)
    capacity = [(1.0 + alpha) * x for x in load0]
    active = set(range(n)) - set(init)
    rounds: list[list[int]] = []
    converged = False
    for _ in range(max_rounds):
        rem = sorted(active)
        idx = {node: i for i, node in enumerate(rem)}
        sub = [(idx[u], idx[v], w) for u, v, w in edges if u in active and v in active]
        loads = centrality.betweenness(len(rem), sub, weighted=True) if rem else []
        failed_now = [node for i, node in enumerate(rem) if loads[i] > capacity[node] * (1.0 + 1e-12) + 1e-12]
        if not failed_now:
            converged = True
            break
        active.difference_update(failed_now)
        rounds.append(failed_now)
    total_failed = n - len(active)
    return {
        "initial_failures": init,
        "failed_per_round": rounds,
        "total_failed": total_failed,
        "survivors": len(active),
        "cascade_size": total_failed / n,
        "converged": converged,
        "note": "Motter-Lai 2002 overload cascade, C=(1+alpha)L(0); alpha U/synthetic.",
    }


def make_motter_lai_model(
    n: int,
    edges: list[tuple[int, int, float]],
    alpha_range: tuple[float, float] = (0.0, 0.5),
    max_rounds: int = 50,
) -> Callable[[int, np.random.Generator], float]:
    """cascade_model(v, rng) -> cascade size for ``centrality.criticality_screen``: alpha ~ U(alpha_range) from the stream."""
    lo, hi = alpha_range
    if not 0.0 <= lo <= hi:
        raise ValueError("need 0 <= alpha_lo <= alpha_hi")

    def model(v: int, rng: np.random.Generator) -> float:
        alpha = float(rng.uniform(lo, hi))
        return float(motter_lai_cascade(n, edges, alpha, max_rounds, initial_failures=(v,))["cascade_size"])

    return model


def k_core(n: int, edges: list[tuple[int, int, float]], k: int) -> list[int]:
    """Nodes in the k-core (unweighted degree); Batagelj-Zaversnik peeling in ``percolation``; simple graphs only."""
    import percolation

    return percolation.k_core_nodes(n, [(e[0], e[1]) for e in edges], k)


def percolation_threshold_er(avg_degree: float) -> float:
    """Bond/site percolation threshold estimate for ER-like networks.

    For configuration model: p_c = <k> / (<k^2> - <k>). For Poisson (ER):
    <k^2>-<k> = <k>^2 => p_c = 1/<k>. Returns None if avg_degree <= 1.
    """
    if avg_degree <= 1:
        return None
    return 1.0 / avg_degree


def sir_final_size(avg_degree: float, beta: float, gamma: float) -> dict[str, float]:
    """SIR final size on a Poisson (ER) network (DOC-02 15.8).

    T = beta/(beta + gamma) (constant contact rate, exponential infectious period); epidemic iff T z > 1 (R0 = T z with
    kappa' = z for Poisson); S = 1 - exp(-z T S).  Heterogeneous degree distributions: ``percolation.sir_final_size_config``.
    """
    import percolation

    if avg_degree <= 0:
        raise ValueError("avg_degree must be positive")
    t = percolation.transmissibility_exponential(beta, gamma)
    return {"T": t, "R0": t * avg_degree, "final_fraction": percolation.sir_final_size_poisson(avg_degree, t)}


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
    Returns surviving interval endpoints approximation. U/simplified.  Grid-limited (nearest-cell rule, fixed control grid);
    the exact interval recursion of DOC-02 15.10 is ``viability.viability_interval_1d``.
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
