"""MOD-NET offline: percolation, k-core and SIR on networks (DOC-02 sections 15.5, 15.6, 15.8).

Network theory here is *screening and counter-evidence*, not a forecast: closed forms hold for uncorrelated random
(configuration) networks; a road network is a spatial graph with many short cycles and bounded degree, so the numbers
reported for a city must come from ``percolation_scan`` on the real graph (15.5).  Labels: W (sourced) / T (textbook) /
C (reproduced by code, see tests) / U (parameter choice).

15.5  Molloy-Reed kappa = <k^2>/<k> > 2 (giant component); random node removal fraction f:
          f_c = 1 - 1/(kappa_0 - 1),  Poisson: kappa = z + 1, f_c = 1 - 1/z;
      ER giant: S(f) = (1-f) g,  g = 1 - exp(-z (1-f) g).
15.6  k-core by Batagelj-Zaversnik peeling, O(m).
15.8  SIR on a network = bond percolation: T = 1 - E[exp(-r tau)] (= beta/(beta+gamma) for a constant contact rate and an
      exponential infectious period), epidemic iff T > T_c = <k>/(<k^2> - <k>); R0 = T kappa';
      Poisson final size S = 1 - exp(-z T S); configuration model through u = 1 - T + T G1(u), S = 1 - G0(u).
"""

from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np

from centrality import stream_seed


# =============================================================================================================
# degree distributions and moments
# =============================================================================================================
def poisson_pmf(z: float, k_max: int | None = None) -> np.ndarray:
    """Poisson(z) pmf on 0..k_max (default: far enough that the neglected tail is < 1e-17)."""
    if z <= 0:
        raise ValueError("z must be positive")
    if k_max is None:
        k_max = int(z + 12 * math.sqrt(z) + 40)
    k = np.arange(k_max + 1)
    logp = -z + k * math.log(z) - np.array([math.lgamma(i + 1) for i in k])
    return np.exp(logp)


def powerlaw_pmf(gamma: float, k_min: int, k_max: int) -> np.ndarray:
    """P(k) proportional to k^-gamma on k_min..k_max, normalised; index = degree (zeros below k_min)."""
    if gamma <= 0 or k_min < 1 or k_max < k_min:
        raise ValueError("need gamma > 0 and 1 <= k_min <= k_max")
    p = np.zeros(k_max + 1)
    k = np.arange(k_min, k_max + 1, dtype=float)
    p[k_min:] = k ** (-gamma)
    return p / p.sum()


def degree_moments(pmf: Sequence[float]) -> dict[str, float]:
    """<k>, <k^2> and kappa = <k^2>/<k> of a degree pmf (index = degree)."""
    p = np.asarray(pmf, dtype=float)
    if p.ndim != 1 or np.any(p < 0) or not np.all(np.isfinite(p)) or abs(p.sum() - 1.0) > 1e-9:
        raise ValueError("pmf must be a finite non-negative vector summing to 1")
    k = np.arange(p.size, dtype=float)
    k1, k2 = float((k * p).sum()), float((k * k * p).sum())
    if k1 <= 0:
        raise ValueError("mean degree must be positive")
    return {"k1": k1, "k2": k2, "kappa": k2 / k1}


def degree_moments_from_degrees(degrees: Sequence[int]) -> dict[str, float]:
    d = np.asarray(degrees, dtype=float)
    if d.size == 0 or np.any(d < 0):
        raise ValueError("need a non-empty vector of non-negative degrees")
    k1, k2 = float(d.mean()), float((d * d).mean())
    if k1 <= 0:
        raise ValueError("mean degree must be positive")
    return {"k1": k1, "k2": k2, "kappa": k2 / k1}


# =============================================================================================================
# 15.5 percolation: closed forms
# =============================================================================================================
def molloy_reed(kappa: float) -> bool:
    """A giant component exists in the configuration model iff kappa = <k^2>/<k> > 2."""
    return kappa > 2.0


def critical_removal_fraction(kappa0: float) -> float:
    """f_c = 1 - 1/(kappa_0 - 1) for random node removal; kappa_0 from the *initial* degree distribution.

    kappa_0 <= 2 has no giant component to destroy, so there is no f_c (ValueError rather than a negative fraction).
    """
    if not molloy_reed(kappa0):
        raise ValueError("kappa_0 <= 2: no giant component initially (Molloy-Reed)")
    return 1.0 - 1.0 / (kappa0 - 1.0)


def poisson_critical_fraction(z: float) -> float:
    """Poisson (ER): kappa = z + 1, so f_c = 1 - 1/z."""
    if z <= 1.0:
        raise ValueError("mean degree must exceed 1")
    return 1.0 - 1.0 / z


def er_giant_fraction(z: float, f: float = 0.0, *, tol: float = 1e-14) -> float:
    """Theory S(f) = (1-f) g with g = 1 - exp(-z (1-f) g) (fraction of the *original* N); 0 at/below the threshold."""
    if z <= 0 or not 0.0 <= f <= 1.0:
        raise ValueError("need z > 0 and 0 <= f <= 1")
    c = z * (1.0 - f)
    if c <= 1.0:
        return 0.0
    g = 1.0  # Newton from the right is monotone: h(g) = g - 1 + exp(-c g) is convex with h(1) > 0
    for _ in range(200):
        h = g - 1.0 + math.exp(-c * g)
        step = h / (1.0 - c * math.exp(-c * g))
        g -= step
        if abs(step) < tol:
            break
    return (1.0 - f) * g


# =============================================================================================================
# random graphs, simulation helpers (scipy imported lazily)
# =============================================================================================================
def erdos_renyi_edges(N: int, z: float, rng: np.random.Generator) -> np.ndarray:
    """~G(N, z/N): m ~ Poisson(zN/2) uniform pairs, self-loops and duplicates dropped (a negligible O(z^2/N) change)."""
    if N < 2 or z <= 0:
        raise ValueError("need N >= 2 and z > 0")
    m = int(rng.poisson(z * N / 2.0))
    a = rng.integers(0, N, size=m)
    b = rng.integers(0, N, size=m)
    keep = a != b
    lo, hi = np.minimum(a[keep], b[keep]), np.maximum(a[keep], b[keep])
    if lo.size == 0:
        return np.zeros((0, 2), dtype=np.int64)
    return np.unique(np.stack([lo, hi], axis=1), axis=0)


def _components(n: int, edges: np.ndarray, alive: np.ndarray):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    e = np.asarray(edges, dtype=np.int64).reshape(-1, 2)
    keep = alive[e[:, 0]] & alive[e[:, 1]] if e.size else np.zeros(0, dtype=bool)
    e = e[keep]
    g = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n))
    _, labels = connected_components(g, directed=False)
    return labels


def component_sizes(n: int, edges: Sequence[Sequence[int]], alive: Sequence[bool] | None = None) -> dict[str, Any]:
    """Labels and sizes of the connected components of the subgraph induced by ``alive`` nodes (default all)."""
    mask = np.ones(n, dtype=bool) if alive is None else np.asarray(alive, dtype=bool)
    if mask.shape != (n,):
        raise ValueError("alive must have one flag per node")
    labels = _components(n, np.asarray(edges, dtype=np.int64).reshape(-1, 2), mask)
    sizes = np.bincount(labels[mask], minlength=int(labels.max()) + 1) if mask.any() else np.zeros(1, dtype=np.int64)
    return {"labels": labels, "sizes": sizes, "largest": int(sizes.max()) if mask.any() else 0, "alive": mask}


def giant_fraction_after_removal(n: int, edges: np.ndarray, removed: Sequence[int]) -> float:
    """|largest component| / n (n = the ORIGINAL node count, as in the DOC-02 table) after deleting ``removed`` nodes."""
    mask = np.ones(n, dtype=bool)
    mask[np.asarray(list(removed), dtype=np.int64)] = False
    return component_sizes(n, edges, mask)["largest"] / n


def er_site_removal_simulation(N: int, z: float, f: float, reps: int, seed: int) -> dict[str, Any]:
    """Monte Carlo S(f) on ER graphs; the graph and the removal set come from the named stream ("er", N, z, f, r)."""
    if reps < 1 or not 0.0 <= f < 1.0:
        raise ValueError("need reps >= 1 and 0 <= f < 1")
    vals = []
    for r in range(reps):
        rng = np.random.default_rng(stream_seed(seed, "er", N, z, f, r))
        edges = erdos_renyi_edges(N, z, rng)
        removed = rng.choice(N, size=int(math.floor(f * N + 0.5)), replace=False)
        vals.append(giant_fraction_after_removal(N, edges, removed))
    a = np.array(vals)
    return {"mean": float(a.mean()), "se": float(a.std(ddof=1) / math.sqrt(reps)) if reps > 1 else float("nan"), "runs": a, "theory": er_giant_fraction(z, f)}


# --------------------------------------------------------------------- lattice site percolation (road-like graph)
def grid_spans(L: int, p: float, rng: np.random.Generator) -> bool:
    """True if an L x L square lattice with each site open w.p. p has an open 4-connected cluster joining top and bottom."""
    from scipy import ndimage

    if L < 2 or not 0.0 <= p <= 1.0:
        raise ValueError("need L >= 2 and 0 <= p <= 1")
    open_sites = rng.random((L, L)) < p
    labels, _ = ndimage.label(open_sites)  # default structure = 4-neighbourhood
    top, bottom = set(labels[0][labels[0] > 0].tolist()), set(labels[-1][labels[-1] > 0].tolist())
    return bool(top & bottom)


def spanning_probability(L: int, p: float, reps: int, seed: int) -> dict[str, float]:
    """P(top-bottom connection) over ``reps`` runs, stream ("grid", L, p, r); SE = sqrt(P(1-P)/reps)."""
    if reps < 1:
        raise ValueError("reps >= 1")
    hits = sum(grid_spans(L, p, np.random.default_rng(stream_seed(seed, "grid", L, p, r))) for r in range(reps))
    pr = hits / reps
    return {"p": p, "P": pr, "se": math.sqrt(pr * (1.0 - pr) / reps), "reps": reps}


def interpolate_level(xs: Sequence[float], ys: Sequence[float], level: float = 0.5) -> float:
    """First linear-interpolation crossing of ``level`` by the (increasing in x) curve ys(xs)."""
    x, y = list(map(float, xs)), list(map(float, ys))
    if len(x) != len(y) or len(x) < 2:
        raise ValueError("need matching series of length >= 2")
    for i in range(1, len(x)):
        if (y[i - 1] - level) * (y[i] - level) <= 0 and y[i] != y[i - 1]:
            return x[i - 1] + (x[i] - x[i - 1]) * (level - y[i - 1]) / (y[i] - y[i - 1])
    raise ValueError("level not crossed")


def tree_overestimate(f_c_tree: float, f_c_true: float) -> float:
    """Relative overestimate of robustness by the tree-like (configuration) prediction: (f_tree - f_true)/f_true."""
    if f_c_true <= 0:
        raise ValueError("f_c_true must be positive")
    return (f_c_tree - f_c_true) / f_c_true


# --------------------------------------------------------------------- PERCOLATION_SCAN on a given graph
STRATEGIES = ("random", "flood_prone_first", "betweenness_targeted")


def _t_ci(vals: np.ndarray, confidence: float = 0.95) -> tuple[float, float, float]:
    from scipy import stats

    m = float(vals.mean())
    if vals.size < 2:
        return m, m, m
    half = float(stats.t.ppf(0.5 + confidence / 2.0, vals.size - 1)) * float(vals.std(ddof=1)) / math.sqrt(vals.size)
    return m, m - half, m + half


def percolation_scan(
    n: int,
    edges: Sequence[Sequence[int]],
    strategy: str,
    f_grid: Sequence[float],
    R: int,
    seed: int,
    *,
    score: Sequence[float] | None = None,
    od_pairs: Sequence[tuple[int, int]] | None = None,
    crn: bool = True,
) -> dict[float, dict[str, Any]]:
    """PERCOLATION_SCAN(G, strategy, f_grid, R, seed): S[f][r] (largest component / n) and KPI-08 (share of OD pairs connected).

    strategy: ``random`` | ``flood_prone_first`` (``score`` = flood risk, remove the highest first) |
    ``betweenness_targeted`` (``score`` = betweenness).  ``round(f n)`` nodes (half up) are removed; the random numbers of run
    r at level f come from the named stream ("perc", f, r) -- the same for every strategy when ``crn`` (paired comparison of
    strategies: the stream breaks ties of a targeted strategy and *is* the order of the random one) -- or from
    ("perc", strategy, f, r) when ``crn`` is False.  OD pairs default to all unordered node pairs; a removed endpoint counts
    as disconnected.  Reports mean and 95 % t-interval over the R runs.
    """
    if strategy not in STRATEGIES:
        raise ValueError(f"strategy must be one of {STRATEGIES}")
    if strategy != "random" and (score is None or len(score) != n):
        raise ValueError("a targeted strategy needs one score per node")
    if R < 1 or any(not 0.0 <= f <= 1.0 for f in f_grid):
        raise ValueError("need R >= 1 and f in [0, 1]")
    e = np.asarray(edges, dtype=np.int64).reshape(-1, 2)
    pairs = None if od_pairs is None else np.asarray(od_pairs, dtype=np.int64).reshape(-1, 2)
    total_pairs = n * (n - 1) / 2.0 if pairs is None else float(len(pairs))
    if total_pairs <= 0:
        raise ValueError("no OD pairs")
    sc = None if score is None else np.asarray(score, dtype=float)
    out: dict[float, dict[str, Any]] = {}
    for f in f_grid:
        k_rem = int(math.floor(f * n + 0.5))
        s_runs, k_runs = [], []
        for r in range(R):
            key = ("perc", f, r) if crn else ("perc", strategy, f, r)
            u = np.random.default_rng(stream_seed(seed, *key)).random(n)
            if strategy == "random":
                order = np.argsort(u, kind="stable")
            else:
                order = np.lexsort((u, -sc))  # primary: highest score first, ties by the shared random numbers
            alive = np.ones(n, dtype=bool)
            alive[order[:k_rem]] = False
            comp = component_sizes(n, e, alive)
            s_runs.append(comp["largest"] / n)
            if pairs is None:
                connected = float((comp["sizes"] * (comp["sizes"] - 1) / 2.0).sum()) if alive.any() else 0.0
            else:
                a, b = pairs[:, 0], pairs[:, 1]
                connected = float(np.count_nonzero(alive[a] & alive[b] & (comp["labels"][a] == comp["labels"][b])))
            k_runs.append(connected / total_pairs)
        sm, slo, shi = _t_ci(np.array(s_runs))
        km, klo, khi = _t_ci(np.array(k_runs))
        out[float(f)] = {
            "removed": k_rem,
            "S_mean": sm, "S_ci": (slo, shi), "S_runs": s_runs,
            "KPI08_mean": km, "KPI08_ci": (klo, khi), "KPI08_runs": k_runs,
            "strategy": strategy, "crn": crn,
        }
    return out


# =============================================================================================================
# 15.6 k-core (Batagelj-Zaversnik)
# =============================================================================================================
def _simple_adjacency(n: int, edges: Sequence[Sequence[int]], removed: set[int]):
    if n < 1:
        raise ValueError("n must be positive")
    adj: list[set[int]] = [set() for _ in range(n)]
    for e in edges:
        u, v = int(e[0]), int(e[1])
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError("edge endpoint out of range")
        if u == v:
            raise ValueError("self-loops are not allowed (simple graph)")
        if v in adj[u]:
            raise ValueError(f"parallel edge ({u}, {v})")
        if u in removed or v in removed:
            continue
        adj[u].add(v)
        adj[v].add(u)
    return adj


def core_numbers(n: int, edges: Sequence[Sequence[int]], removed: Sequence[int] = ()) -> list[int | None]:
    """c(v) = largest k such that v lies in the k-core, in O(m) by bucket peeling; ``None`` for removed nodes."""
    rem = {int(v) for v in removed}
    if any(not 0 <= v < n for v in rem):
        raise ValueError("removed node out of range")
    adj = _simple_adjacency(n, edges, rem)
    alive = [v for v in range(n) if v not in rem]
    if not alive:
        return [None] * n
    deg = {v: len(adj[v]) for v in alive}
    max_d = max(deg.values())
    bins = [0] * (max_d + 1)
    for v in alive:
        bins[deg[v]] += 1
    start, acc = [0] * (max_d + 1), 0
    for d in range(max_d + 1):
        start[d], acc = acc, acc + bins[d]
    vert, pos = [0] * len(alive), {}
    cursor = list(start)
    for v in alive:
        pos[v] = cursor[deg[v]]
        vert[pos[v]] = v
        cursor[deg[v]] += 1
    for i in range(len(alive)):
        v = vert[i]
        for u in adj[v]:
            if deg[u] > deg[v]:
                du, pu = deg[u], pos[u]
                pw = start[du]
                w = vert[pw]
                if u != w:  # swap u with the first node of its bin
                    pos[u], pos[w] = pw, pu
                    vert[pu], vert[pw] = w, u
                start[du] += 1
                deg[u] -= 1
    out: list[int | None] = [None] * n
    for v in alive:
        out[v] = deg[v]
    return out


def k_core_nodes(n: int, edges: Sequence[Sequence[int]], k: int, removed: Sequence[int] = ()) -> list[int]:
    """Nodes of the k-core (maximal subgraph with minimum degree >= k)."""
    if k < 0:
        raise ValueError("k must be non-negative")
    return [v for v, c in enumerate(core_numbers(n, edges, removed)) if c is not None and c >= k]


def core_collapse(n: int, edges: Sequence[Sequence[int]], k: int, removed: Sequence[int]) -> dict[str, Any]:
    """Effect of deleting ``removed`` on the k-core: sizes before/after and the fraction of nodes deleted."""
    before = k_core_nodes(n, edges, k)
    after = k_core_nodes(n, edges, k, removed)
    return {"k": k, "before": len(before), "after": len(after), "removed_fraction": len(set(removed)) / n, "vanished": bool(before) and not after}


# =============================================================================================================
# 15.8 SIR on networks
# =============================================================================================================
def transmissibility_exponential(beta: float, gamma: float) -> float:
    """T = beta/(beta + gamma): constant contact rate beta, exponential infectious period of rate gamma (T)."""
    if beta < 0 or gamma <= 0:
        raise ValueError("need beta >= 0 and gamma > 0")
    return beta / (beta + gamma)


def transmissibility_from_period(rate: float, periods: Sequence[float]) -> float:
    """T = 1 - E[exp(-r tau)] estimated from sampled infectious periods tau (W; EV-064)."""
    tau = np.asarray(periods, dtype=float)
    if rate < 0 or tau.size == 0 or np.any(tau < 0):
        raise ValueError("need rate >= 0 and non-negative periods")
    return float(1.0 - np.exp(-rate * tau).mean())


def epidemic_threshold(k1: float, k2: float) -> dict[str, float]:
    """T_c = <k>/(<k^2> - <k>) = 1/kappa' with kappa' = (<k^2> - <k>)/<k>; critical beta/gamma = T_c/(1 - T_c)."""
    if k1 <= 0 or k2 <= k1:
        raise ValueError("need <k> > 0 and <k^2> > <k> (kappa' > 0)")
    kp = (k2 - k1) / k1
    tc = 1.0 / kp
    return {"kappa_prime": kp, "T_c": tc, "beta_over_gamma_c": (tc / (1.0 - tc)) if tc < 1.0 else math.inf}


def basic_reproduction_number(T: float, k1: float, k2: float) -> float:
    """R_0 = T kappa'."""
    if not 0.0 <= T <= 1.0:
        raise ValueError("T must lie in [0, 1]")
    return T * (k2 - k1) / k1


def sir_final_size_poisson(z: float, T: float) -> float:
    """Epidemic size S solving S = 1 - exp(-z T S) (0 below threshold z T <= 1)."""
    if z <= 0 or not 0.0 <= T <= 1.0:
        raise ValueError("need z > 0 and T in [0, 1]")
    c = z * T
    if c <= 1.0:
        return 0.0
    s = 1.0
    for _ in range(200):
        h = s - 1.0 + math.exp(-c * s)
        step = h / (1.0 - c * math.exp(-c * s))
        s -= step
        if abs(step) < 1e-14:
            break
    return s


def sir_final_size_config(pmf: Sequence[float], T: float) -> float:
    """Epidemic size on a configuration model: u = 1 - T + T G1(u), S = 1 - G0(u) (Newman 2002; T label).

    G0(x) = sum p_k x^k, G1(x) = G0'(x)/<k>.  Solved by monotone fixed-point iteration from u = 0, which converges to the
    smallest root (the epidemic branch); the epidemic exists iff T G1'(1) > 1, i.e. T > T_c.
    """
    p = np.asarray(pmf, dtype=float)
    m = degree_moments(p)
    if not 0.0 <= T <= 1.0:
        raise ValueError("T must lie in [0, 1]")
    if T * (m["k2"] - m["k1"]) / m["k1"] <= 1.0:
        return 0.0
    k = np.arange(p.size, dtype=float)

    def g0(x: float) -> float:
        return float((p * np.power(x, k)).sum())

    def g1(x: float) -> float:
        return float((k[1:] * p[1:] * np.power(x, k[1:] - 1)).sum() / m["k1"])

    u = 0.0
    for _ in range(100000):
        un = 1.0 - T + T * g1(u)
        if abs(un - u) < 1e-15:
            u = un
            break
        u = un
    return 1.0 - g0(u)


def sir_bond_percolation_simulation(N: int, z: float, T: float, reps: int, seed: int) -> dict[str, Any]:
    """SIR on an ER graph by the bond-percolation mapping: keep each edge w.p. T, take the largest cluster / N."""
    if reps < 1 or not 0.0 <= T <= 1.0:
        raise ValueError("need reps >= 1 and T in [0, 1]")
    vals = []
    for r in range(reps):
        rng = np.random.default_rng(stream_seed(seed, "sir", N, z, T, r))
        e = erdos_renyi_edges(N, z, rng)
        kept = e[rng.random(len(e)) < T]
        vals.append(component_sizes(N, kept)["largest"] / N)
    a = np.array(vals)
    return {"mean": float(a.mean()), "se": float(a.std(ddof=1) / math.sqrt(reps)) if reps > 1 else float("nan"), "runs": a, "theory": sir_final_size_poisson(z, T)}
