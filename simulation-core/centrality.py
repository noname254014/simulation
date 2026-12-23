"""MOD-NET offline: betweenness (Brandes), OD-weighted variant, pivot sampling, criticality screen (DOC-02 section 15.4).

Definition (T; Freeman 1977):  g(v) = sum_{s != v != t} sigma_st(v)/sigma_st; for undirected graphs unordered pairs are
counted (the ordered sum is halved) and the normalisation is (n-1)(n-2)/2.  Edge betweenness is defined likewise.

Brandes (W; EV-065): for a source s the dependency is
    delta_s(v) = sum_{w : v in Pred_s(w)} sigma_sv/sigma_sw (D_sw + delta_s(w)),      g(v) = sum_{s != v} delta_s(v)
with D_sw = 1 for the standard measure and D_sw = OD demand for the pair-weighted variant (proposed, label U for
practical value, C for correctness).  O(n+m) memory, O(nm) time (BFS, unweighted) and O(nm + n^2 log n) (Dijkstra).

Weighted graphs: weights are lengths (positive, finite).  Two path lengths are tied when they agree to a relative
1e-12 (documented float tolerance; a decision, not a silent repair).  Self-loops and parallel edges are rejected.
"""

from __future__ import annotations

import hashlib
import heapq
import itertools
import math
from collections import deque
from typing import Any, Callable, Sequence

import numpy as np

TIE_RTOL = 1e-12
CRITICALITY_NOTE = "structural model, parameters U -- not a forecast (ADR-047); ranking visible to ROLE-PLANNER and above (ADR-050)"


def stream_seed(master: int, *key: Any) -> int:
    """64-bit seed of the named RNG stream ``key`` under ``master`` (DAT-PRM-15; SHA-256, platform independent)."""
    text = "|".join(["net15", str(int(master)), *(str(k) for k in key)])
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


# --------------------------------------------------------------------------------------------------------------
# graph input
# --------------------------------------------------------------------------------------------------------------
def _build(n: int, edges: Sequence[Sequence[float]], weighted: bool, directed: bool):
    """Adjacency lists [(neighbour, length, edge_key)] and the canonical edge list; validates the input."""
    if n < 1 or int(n) != n:
        raise ValueError("n must be a positive integer")
    n = int(n)
    adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    seen: set[Any] = set()
    canon: list[tuple[int, int, float]] = []
    for e in edges:
        if len(e) not in (2, 3):
            raise ValueError("edges are (u, v) or (u, v, w)")
        u, v = int(e[0]), int(e[1])
        w = float(e[2]) if len(e) == 3 and weighted else 1.0
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"edge ({u}, {v}) has an endpoint outside 0..{n - 1}")
        if u == v:
            raise ValueError("self-loops are not allowed")
        if not (w > 0.0 and math.isfinite(w)):
            raise ValueError("edge lengths must be positive and finite")
        key = (u, v) if directed else (min(u, v), max(u, v))
        if key in seen:
            raise ValueError(f"parallel edge {key}")
        seen.add(key)
        adj[u].append((v, w))
        if not directed:
            adj[v].append((u, w))
        canon.append((key[0], key[1], w))
    return n, adj, canon


def _tied(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=TIE_RTOL, abs_tol=1e-15)


def _shortest_path_dag(n: int, adj, s: int, weighted: bool):
    """order (non-decreasing distance), dist (inf = unreachable), sigma, Pred lists -- Brandes forward phase."""
    dist = [math.inf] * n
    sigma = [0.0] * n
    pred: list[list[int]] = [[] for _ in range(n)]
    dist[s], sigma[s] = 0.0, 1.0
    order: list[int] = []
    if not weighted:
        queue = deque([s])
        while queue:
            v = queue.popleft()
            order.append(v)
            for w, _ in adj[v]:
                if math.isinf(dist[w]):
                    dist[w] = dist[v] + 1.0
                    queue.append(w)
                if dist[w] == dist[v] + 1.0:
                    sigma[w] += sigma[v]
                    pred[w].append(v)
        return order, dist, sigma, pred
    heap = [(0.0, s)]
    done = [False] * n
    while heap:
        d, v = heapq.heappop(heap)
        if done[v] or d > dist[v]:
            continue
        done[v] = True
        for w, wt in adj[v]:
            nd = d + wt
            if nd < dist[w] and not _tied(nd, dist[w]):
                dist[w] = nd
                heapq.heappush(heap, (nd, w))
    order = sorted((v for v in range(n) if not math.isinf(dist[v])), key=lambda v: (dist[v], v))
    for v in order:  # forward in distance order: every predecessor of v is already final (weights > 0)
        for w, wt in adj[v]:
            if not math.isinf(dist[w]) and _tied(dist[v] + wt, dist[w]) and dist[v] < dist[w] and not _tied(dist[v], dist[w]):
                sigma[w] += sigma[v]
                pred[w].append(v)
    return order, dist, sigma, pred


def brandes_single_source(
    n: int,
    edges: Sequence[Sequence[float]],
    s: int,
    *,
    weighted: bool = False,
    directed: bool = False,
    demand: Sequence[Sequence[float]] | None = None,
) -> dict[str, Any]:
    """Distances, path counts and dependencies ``delta_s`` of one source (the 15.4 worked example uses s = 0)."""
    n, adj, _ = _build(n, edges, weighted, directed)
    if not 0 <= s < n:
        raise ValueError("source out of range")
    d_mat = _demand_matrix(n, demand, directed)
    order, dist, sigma, pred, delta, _ = _accumulate(n, adj, s, weighted, d_mat)
    return {"order": order, "dist": dist, "sigma": sigma, "delta": delta, "pred": pred}


def _demand_matrix(n: int, demand, directed: bool):
    if demand is None:
        return None
    d = np.asarray(demand, dtype=float)
    if d.shape != (n, n) or not np.all(np.isfinite(d)) or np.any(d < 0.0):
        raise ValueError("demand must be a finite non-negative n x n matrix")
    if not directed and not np.allclose(d, d.T, rtol=0.0, atol=0.0):
        raise ValueError("demand must be symmetric for an undirected graph")
    return d


def _accumulate(n: int, adj, s: int, weighted: bool, d_mat):
    order, dist, sigma, pred = _shortest_path_dag(n, adj, s, weighted)
    delta = [0.0] * n
    edge_dep: dict[tuple[int, int], float] = {}
    for w in reversed(order):
        pair = 1.0 if d_mat is None else float(d_mat[s, w])
        for v in pred[w]:
            c = sigma[v] / sigma[w] * (pair + delta[w])
            delta[v] += c
            edge_dep[(v, w)] = edge_dep.get((v, w), 0.0) + c
    return order, dist, sigma, pred, delta, edge_dep


# --------------------------------------------------------------------------------------------------------------
# betweenness
# --------------------------------------------------------------------------------------------------------------
def betweenness(
    n: int,
    edges: Sequence[Sequence[float]],
    *,
    weighted: bool = False,
    directed: bool = False,
    demand: Sequence[Sequence[float]] | None = None,
    normalized: bool = False,
    edge: bool = False,
    sources: Sequence[int] | None = None,
) -> list[float] | dict[tuple[int, int], float]:
    """BRANDES(G): node (default) or edge betweenness.

    ``demand`` replaces the unit pair weight by D_sw (OD-weighted variant: sum_{s,t} D_st sigma_st(v)/sigma_st).
    ``normalized`` divides by (n-1)(n-2)/2 (undirected) or (n-1)(n-2) (directed); with ``demand`` the raw pair-weighted sum
    is normalised by the same pair count (not by total demand).  ``sources`` restricts the sum to a subset of sources
    (used by the pivot estimator; the result is then the partial sum, not scaled).
    """
    n, adj, canon = _build(n, edges, weighted, directed)
    d_mat = _demand_matrix(n, demand, directed)
    src = range(n) if sources is None else [int(s) for s in sources]
    if any(not 0 <= s < n for s in src):
        raise ValueError("source out of range")
    g = [0.0] * n
    eb: dict[tuple[int, int], float] = {}
    for s in src:
        order, _, _, _, delta, edep = _accumulate(n, adj, s, weighted, d_mat)
        for w in order:
            if w != s:
                g[w] += delta[w]
        for (v, w), c in edep.items():
            key = (v, w) if directed else (min(v, w), max(v, w))
            eb[key] = eb.get(key, 0.0) + c
    scale = 1.0 if directed else 0.5
    if normalized:
        if n < 3 and not edge:
            raise ValueError("normalisation needs n >= 3")
        if edge:  # an edge lies on at most n(n-1)/2 unordered (n(n-1) ordered) pairs
            denom = float(n * (n - 1)) * (1.0 if directed else 0.5)
        else:
            denom = float((n - 1) * (n - 2)) * (1.0 if directed else 0.5)
        scale /= denom
    if edge:
        keys = {(u, v) if directed else (min(u, v), max(u, v)) for u, v, _ in canon}
        return {k: eb.get(k, 0.0) * scale for k in sorted(keys)}
    return [x * scale for x in g]


def betweenness_bruteforce(
    n: int,
    edges: Sequence[Sequence[float]],
    *,
    weighted: bool = False,
    demand: Sequence[Sequence[float]] | None = None,
    enumerate_paths: bool = True,
) -> list[float]:
    """Reference implementation by exhaustive shortest-path enumeration (undirected, raw, unordered pairs).

    Independent of Brandes: Floyd-Warshall distances, then for every pair (s,t) every shortest path is enumerated and each
    interior node is credited 1/sigma_st (times D_st).  With ``enumerate_paths=False`` the counting identity
    sigma_st(v) = sigma_sv sigma_vt [d_sv + d_vt = d_st] is used instead (for larger test graphs).
    """
    n, _, canon = _build(n, edges, weighted, False)
    d_mat = _demand_matrix(n, demand, False)
    inf = math.inf
    dist = [[inf] * n for _ in range(n)]
    for i in range(n):
        dist[i][i] = 0.0
    for u, v, w in canon:
        dist[u][v] = dist[v][u] = min(dist[u][v], w)
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if dist[i][k] + dist[k][j] < dist[i][j] and not _tied(dist[i][k] + dist[k][j], dist[i][j]):
                    dist[i][j] = dist[i][k] + dist[k][j]
    nbr = [[(v, w) for (a, b, w) in canon for v in ((b,) if a == u else (a,) if b == u else ())] for u in range(n)]
    g = [0.0] * n

    def paths(s: int, t: int):
        if s == t:
            yield [s]
            return
        for v, w in nbr[t]:
            if not math.isinf(dist[s][v]) and _tied(dist[s][v] + w, dist[s][t]):
                for p in paths(s, v):
                    yield p + [t]

    if enumerate_paths:
        for s, t in itertools.combinations(range(n), 2):
            if math.isinf(dist[s][t]):
                continue
            allp = list(paths(s, t))
            weight = 1.0 if d_mat is None else float(d_mat[s, t])
            for p in allp:
                for v in p[1:-1]:
                    g[v] += weight / len(allp)
        return g
    sig = [[0.0] * n for _ in range(n)]
    for s in range(n):
        sig[s][s] = 1.0
        for t in sorted(range(n), key=lambda x: dist[s][x]):
            if t == s or math.isinf(dist[s][t]):
                continue
            sig[s][t] = sum(sig[s][v] for v, w in nbr[t] if _tied(dist[s][v] + w, dist[s][t]) and dist[s][v] < dist[s][t])
    for s, t in itertools.combinations(range(n), 2):
        if math.isinf(dist[s][t]):
            continue
        weight = 1.0 if d_mat is None else float(d_mat[s, t])
        for v in range(n):
            if v not in (s, t) and _tied(dist[s][v] + dist[v][t], dist[s][t]):
                g[v] += weight * sig[s][v] * sig[v][t] / sig[s][t]
    return g


# --------------------------------------------------------------------------------------------------------------
# pivot sampling and cost
# --------------------------------------------------------------------------------------------------------------
def choose_pivots(n: int, k: int, seed: int) -> list[int]:
    """k distinct pivot sources without replacement, named stream ("pivots", n, k); sorted for reproducible reports."""
    if not 1 <= k <= n:
        raise ValueError("need 1 <= k <= n")
    rng = np.random.default_rng(stream_seed(seed, "pivots", n, k))
    return sorted(int(x) for x in rng.choice(n, size=k, replace=False))


def betweenness_pivot_estimate(
    n: int,
    edges: Sequence[Sequence[float]],
    pivots: Sequence[int],
    *,
    weighted: bool = False,
    demand: Sequence[Sequence[float]] | None = None,
) -> list[float]:
    """g_hat(v) = (n/k) sum_{s in pivots} delta_s(v), halved for the unordered-pair convention (unbiased over uniform pivots)."""
    k = len(pivots)
    if k < 1 or len(set(pivots)) != k:
        raise ValueError("pivots must be a non-empty set of distinct sources")
    partial = betweenness(n, edges, weighted=weighted, demand=demand, sources=list(pivots))
    return [x * n / k for x in partial]


def brandes_cost(n: int, m: int, k: int | None = None, *, weighted: bool = False) -> dict[str, float]:
    """Edge scans of exact Brandes (n m) versus k pivots (k m); the cheaper-by factor is n/k.  Weighted adds n^2 log n."""
    if n < 1 or m < 0 or (k is not None and not 1 <= k <= n):
        raise ValueError("invalid sizes")
    exact = float(n) * m + (float(n) * n * math.log(max(n, 2)) if weighted else 0.0)
    out: dict[str, float] = {"exact": exact}
    if k is not None:
        sampled = float(k) * m + (float(k) * n * math.log(max(n, 2)) if weighted else 0.0)
        out.update({"sampled": sampled, "speedup": exact / sampled})
    return out


# --------------------------------------------------------------------------------------------------------------
# criticality screen (systemic risk score)
# --------------------------------------------------------------------------------------------------------------
def _top_k(values: Sequence[float], k: int) -> list[int]:
    return sorted(range(len(values)), key=lambda i: (-values[i], i))[:k]


def criticality_screen(
    g: Sequence[float],
    cascade_model: Callable[[int, np.random.Generator], float],
    K: int,
    N: int,
    seed: int,
    *,
    load_ratio: Sequence[float] | None = None,
    z: float = 1.96,
) -> dict[str, Any]:
    """CRITICALITY_SCREEN: CS(v) = E[loss | v fails first], Monte Carlo over the uncertain parameters (label U).

    Candidates C = top-K nodes by betweenness g  union  top-K by load/capacity ratio (so that heavily loaded nodes with low
    betweenness are not missed).  For each v in C and r = 1..N the model parameters are drawn from the named stream
    ("crit", v, r) -- deterministic, bit-repeatable (INV-13) and independent of the other candidates (adding one never shifts
    another).  ``cascade_model(v, rng)`` returns the scalar loss L_r.  Ranking by CS with CS +- z*SE, SE = s/sqrt(N).
    """
    n = len(g)
    if not 1 <= K <= n or N < 2 or z <= 0:
        raise ValueError("need 1 <= K <= n, N >= 2, z > 0")
    cand = set(_top_k(g, K))
    if load_ratio is not None:
        if len(load_ratio) != n:
            raise ValueError("load_ratio must have one entry per node")
        cand |= set(_top_k(load_ratio, K))
    rows = []
    for v in sorted(cand):
        losses = np.empty(N)
        for r in range(1, N + 1):
            losses[r - 1] = float(cascade_model(v, np.random.default_rng(stream_seed(seed, "crit", v, r))))
        if not np.all(np.isfinite(losses)):
            raise ValueError("cascade_model must return finite losses")
        cs, se = float(losses.mean()), float(losses.std(ddof=1)) / math.sqrt(N)
        rows.append({"node": v, "CS": cs, "SE": se, "ci": (cs - z * se, cs + z * se), "n_runs": N})
    rows.sort(key=lambda r: (-r["CS"], r["node"]))
    return {
        "ranking": rows,
        "candidates": sorted(cand),
        "cost_cascade_runs": len(cand) * N,
        "role_required": "ROLE-PLANNER",
        "note": CRITICALITY_NOTE,
    }
