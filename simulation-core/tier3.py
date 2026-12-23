"""DOC-02 section 16.6-16.7: Tier-3 appendix (worked examples, label C) and complexity sizing (label T).

Nothing here is wired into the simulator: v2 part XIV is an *appendix* showing that each idea can be
formalised, not a proposal to build it (NB-01).  The code exists so the doc's worked examples are
reproducible and so a future T3 phase starts from tested oracles.  Every output of the aviation/maritime
items must carry ``OPERATIONAL_USE_LABEL`` (life-safety domain, section 16.6 rule iv).

Contents
  16.6.1  ``cpa``                         closest point of approach with both degenerate cases
  16.6.2  ``vo_cone_deg`` ...             velocity-obstacle cone, clearance and minimal escape rotation
  16.6.3  ``lpt_schedule``                LPT list scheduling, exhaustive optimum, Graham bound 4/3 - 1/(3m)
  16.6.4  ``rk4_kepler`` ...              two-body RK4, energy drift, exact RK4 rotation gain 1 - t^6/72 + t^8/576
  16.6.5  ``min_cost_flow``               successive shortest paths (integral for integral data)
          ``jackson_analysis``            open Jackson network, product form, Erlang-C stations, acuity heap
  16.6    ``t3_open_check``               the five conditions for opening a T3 item
  16.7.3  ``cost_sizing``                 Dijkstra / Brandes / k-core / dense LU / Sobol operation counts
"""

from __future__ import annotations

import heapq
import itertools
import math
from typing import Any, Sequence

import numpy as np

import metro

OPERATIONAL_USE_LABEL = "KHONG_DUNG_CHO_VAN_HANH"


def _finite_vec(name: str, v: Sequence[float]) -> list[float]:
    out = [float(x) for x in v]
    if not out or any(not math.isfinite(x) for x in out):
        raise ValueError(f"{name} must be a non-empty vector of finite numbers.")
    return out


def _norm(v: Sequence[float]) -> float:
    return math.sqrt(math.fsum(x * x for x in v))


# ---------------------------------------------------------------------------------------------- 16.6.1
def cpa(r1: Sequence[float], v1: Sequence[float], r2: Sequence[float], v2: Sequence[float],
        d_sep: float, eps: float = 1e-12) -> dict[str, Any]:
    """Closest point of approach.

    t_CPA = -(dr . dv)/|dv|^2, d_CPA = |dr + t_CPA dv| with dr = r1 - r2, dv = v1 - v2.
    Degenerate cases: (a) t_CPA <= 0 -> closest point is in the past, use the current distance;
    (b) |dv|^2 < eps -> distance is constant, conflict iff |dr| < d_sep.
    ``conflict`` is the forecast flag (t_CPA > 0 and d_CPA < d_sep, or case b); ``violated_now`` is
    the instantaneous separation breach.  Label: not for operational use.
    """
    a, b, c, d = (_finite_vec(n, x) for n, x in (("r1", r1), ("v1", v1), ("r2", r2), ("v2", v2)))
    if not (len(a) == len(b) == len(c) == len(d)):
        raise ValueError("r1, v1, r2, v2 must have the same dimension.")
    sep = float(d_sep)
    if not math.isfinite(sep) or sep < 0 or not math.isfinite(eps) or eps <= 0:
        raise ValueError("d_sep must be finite and >= 0, eps > 0.")
    dr = [x - y for x, y in zip(a, c)]
    dv = [x - y for x, y in zip(b, d)]
    d_now = _norm(dr)
    vv = math.fsum(x * x for x in dv)
    base = {"d_now": d_now, "violated_now": d_now < sep, "label": OPERATIONAL_USE_LABEL}
    if vv < eps:
        return {**base, "case": "parallel", "t_cpa": None, "d_cpa": d_now, "conflict": d_now < sep}
    t = -math.fsum(x * y for x, y in zip(dr, dv)) / vv
    if t <= 0.0:
        return {**base, "case": "separating", "t_cpa": t, "d_cpa": d_now, "conflict": False}
    d_cpa = _norm([x + t * y for x, y in zip(dr, dv)])
    return {**base, "case": "approaching", "t_cpa": t, "d_cpa": d_cpa, "conflict": d_cpa < sep}


# ---------------------------------------------------------------------------------------------- 16.6.2
def min_clearance(u: Sequence[float], p: Sequence[float], tau: float | None = None) -> float:
    """inf over 0 < t <= tau of |t u - p| (tau=None: no horizon).  u relative velocity, p relative position."""
    uu, pp = _finite_vec("u", u), _finite_vec("p", p)
    if len(uu) != len(pp):
        raise ValueError("u and p must have the same dimension.")
    if tau is not None and (not math.isfinite(tau) or tau <= 0):
        raise ValueError("tau must be positive and finite.")
    speed2 = math.fsum(x * x for x in uu)
    dist = _norm(pp)
    if speed2 < 1e-300:
        return dist
    t_star = math.fsum(x * y for x, y in zip(uu, pp)) / speed2
    if t_star <= 0.0:
        return dist
    if tau is not None:
        t_star = min(t_star, tau)
    return _norm([t_star * x - y for x, y in zip(uu, pp)])


def in_velocity_obstacle(u: Sequence[float], p: Sequence[float], radius: float, tau: float | None = None) -> bool:
    """VO = {u : exists t > 0, |t u - p| < R} (horizon tau truncates the cone)."""
    if not math.isfinite(radius) or radius <= 0:
        raise ValueError("radius must be positive and finite.")
    return min_clearance(u, p, tau) < radius


def vo_cone_deg(p: Sequence[float], radius: float) -> dict[str, float]:
    """2-D cone: half angle asin(R/|p|) about the direction of p; returns axis, half, lo, hi in degrees."""
    pp = _finite_vec("p", p)
    if len(pp) != 2:
        raise ValueError("vo_cone_deg is two-dimensional.")
    dist = _norm(pp)
    if not math.isfinite(radius) or radius <= 0 or dist <= radius:
        raise ValueError("Need 0 < R < |p| (agents already overlap otherwise).")
    axis = math.degrees(math.atan2(pp[1], pp[0]))
    half = math.degrees(math.asin(radius / dist))
    return {"axis_deg": axis, "half_angle_deg": half, "lo_deg": axis - half, "hi_deg": axis + half}


def escape_rotation_deg(u: Sequence[float], p: Sequence[float], radius: float) -> float:
    """Signed smallest rotation (deg, CCW positive) that takes direction u out of the untruncated cone; 0 if outside."""
    cone = vo_cone_deg(p, radius)
    uu = _finite_vec("u", u)
    if len(uu) != 2 or _norm(uu) == 0.0:
        raise ValueError("u must be a non-zero 2-D vector.")
    rel = (math.degrees(math.atan2(uu[1], uu[0])) - cone["axis_deg"] + 180.0) % 360.0 - 180.0
    half = cone["half_angle_deg"]
    if abs(rel) >= half:
        return 0.0
    return half - rel if rel >= 0 else -(half + rel)


# ---------------------------------------------------------------------------------------------- 16.6.3
def _jobs(jobs: Sequence[float], m: int) -> list[float]:
    if isinstance(m, bool) or not isinstance(m, int) or m < 1:
        raise ValueError("m must be an integer >= 1.")
    out = [float(x) for x in jobs]
    if any((not math.isfinite(x)) or x < 0 for x in out):
        raise ValueError("job times must be finite and >= 0.")
    return out


def lpt_schedule(jobs: Sequence[float], m: int) -> dict[str, Any]:
    """Longest-processing-time list scheduling on m identical machines (ties: lowest machine index)."""
    p = _jobs(jobs, m)
    loads = [0.0] * m
    assign = [-1] * len(p)
    for j in sorted(range(len(p)), key=lambda i: (-p[i], i)):
        k = min(range(m), key=lambda i: (loads[i], i))
        assign[j] = k
        loads[k] += p[j]
    return {"assignment": assign, "loads": loads, "makespan": max(loads) if p else 0.0}


def optimal_makespan(jobs: Sequence[float], m: int) -> float:
    """Exact P||C_max by branch and bound over assignments (jobs sorted descending, symmetric machines pruned)."""
    p = sorted(_jobs(jobs, m), reverse=True)
    if not p:
        return 0.0
    best = lpt_schedule(p, m)["makespan"]
    lower = max(p[0], math.fsum(p) / m)
    loads = [0.0] * m

    def dfs(i: int) -> None:
        nonlocal best
        if best <= lower + 1e-12:
            return
        if i == len(p):
            best = min(best, max(loads))
            return
        seen: set[float] = set()
        for k in range(m):
            if loads[k] in seen or loads[k] + p[i] >= best - 1e-12:
                continue
            seen.add(loads[k])
            loads[k] += p[i]
            dfs(i + 1)
            loads[k] -= p[i]

    dfs(0)
    return best


def lpt_ratio_bound(m: int) -> float:
    """Graham (1969): C_LPT / C* <= 4/3 - 1/(3m)."""
    if isinstance(m, bool) or not isinstance(m, int) or m < 1:
        raise ValueError("m must be an integer >= 1.")
    return 4.0 / 3.0 - 1.0 / (3.0 * m)


def brute_force_makespan(jobs: Sequence[float], m: int) -> float:
    """Enumerate all m^n assignments (oracle for the branch and bound; use n <= 9)."""
    p = _jobs(jobs, m)
    if len(p) > 10:
        raise ValueError("brute force is limited to 10 jobs.")
    best = math.inf
    for combo in itertools.product(range(m), repeat=len(p)):
        loads = [0.0] * m
        for job, machine in zip(p, combo):
            loads[machine] += job
        best = min(best, max(loads))
    return best if p else 0.0


# ---------------------------------------------------------------------------------------------- 16.6.4
def kepler_energy(r: Sequence[float], v: Sequence[float], gm: float = 1.0) -> float:
    return 0.5 * math.fsum(x * x for x in v) - gm / _norm(r)


def _kepler_rhs(y: tuple[float, float, float, float], gm: float) -> tuple[float, float, float, float]:
    x, yy, vx, vy = y
    r3 = (x * x + yy * yy) ** 1.5
    return vx, vy, -gm * x / r3, -gm * yy / r3


def rk4_kepler(r0: Sequence[float], v0: Sequence[float], dt: float, t_end: float, gm: float = 1.0) -> dict[str, Any]:
    """Classical RK4 on the planar two-body problem; reports max |E - E0| over the steps."""
    r, v = _finite_vec("r0", r0), _finite_vec("v0", v0)
    if len(r) != 2 or len(v) != 2:
        raise ValueError("planar problem: r0 and v0 need two components.")
    if not (math.isfinite(dt) and math.isfinite(t_end) and math.isfinite(gm)) or dt <= 0 or t_end <= 0 or gm <= 0:
        raise ValueError("dt, t_end, gm must be positive and finite.")
    if _norm(r) == 0.0:
        raise ValueError("r0 must be non-zero.")
    steps = int(math.floor(t_end / dt + 1e-9))
    y = (r[0], r[1], v[0], v[1])
    e0 = kepler_energy(r, v, gm)
    worst = 0.0
    for _ in range(steps):
        k1 = _kepler_rhs(y, gm)
        k2 = _kepler_rhs(tuple(a + 0.5 * dt * b for a, b in zip(y, k1)), gm)  # type: ignore[arg-type]
        k3 = _kepler_rhs(tuple(a + 0.5 * dt * b for a, b in zip(y, k2)), gm)  # type: ignore[arg-type]
        k4 = _kepler_rhs(tuple(a + dt * b for a, b in zip(y, k3)), gm)  # type: ignore[arg-type]
        y = tuple(a + dt / 6.0 * (b + 2 * c + 2 * d + e) for a, b, c, d, e in zip(y, k1, k2, k3, k4))  # type: ignore[assignment]
        worst = max(worst, abs(kepler_energy(y[:2], y[2:], gm) - e0))
    return {"steps": steps, "t_reached": steps * dt, "max_abs_dE": worst, "final_r": y[:2], "final_v": y[2:], "label": OPERATIONAL_USE_LABEL}


def kepler_initial_state(e: float, gm: float = 1.0, a: float = 1.0) -> tuple[tuple[float, float], tuple[float, float]]:
    """Pericentre start: r = (a(1-e), 0), v = (0, sqrt(gm (1+e) / (a (1-e)))); e = 0 is the circular orbit."""
    if not 0.0 <= e < 1.0 or a <= 0 or gm <= 0:
        raise ValueError("Need 0 <= e < 1, a > 0, gm > 0.")
    return (a * (1.0 - e), 0.0), (0.0, math.sqrt(gm * (1.0 + e) / (a * (1.0 - e))))


def rk4_rotation_gain_sq(theta: float) -> float:
    """|R(i theta)|^2 for classical RK4 on y' = i y: 1 - theta^6/72 + theta^8/576 (exact polynomial)."""
    return 1.0 - theta ** 6 / 72.0 + theta ** 8 / 576.0


def rk4_circular_energy_loss(theta: float, periods: float = 10.0) -> float:
    """Leading-order amplitude^2 loss after `periods` revolutions: (2 pi periods / theta)(theta^6/72) = 0.8727 theta^5 for 10."""
    if theta <= 0 or periods <= 0:
        raise ValueError("theta and periods must be positive.")
    return 2.0 * math.pi * periods / theta * theta ** 6 / 72.0


def observed_order(errors: Sequence[float], ratio: float = 2.0) -> list[float]:
    """log_ratio of successive error ratios (the doc's 'about 30x per halving' is order ~ 4.9)."""
    return [math.log(a / b) / math.log(ratio) for a, b in zip(errors, errors[1:]) if a > 0 and b > 0]


# ---------------------------------------------------------------------------------------------- 16.6.5
def min_cost_flow(supply: Sequence[float], arcs: Sequence[tuple[int, int, float, float]], tol: float = 1e-12) -> dict[str, Any]:
    """min sum c_ij x_ij  s.t. sum_j x_ij - sum_j x_ji = b_i, 0 <= x_ij <= u_ij (successive shortest paths).

    ``supply`` b_i (>0 source, <0 sink, sum = 0), ``arcs`` (i, j, cost, capacity).  Integral b, u give an
    integral optimum (total unimodularity).  Returns status ``optimal`` or ``infeasible`` (flow then partial).
    A negative-cost cycle raises ValueError (unbounded/ill-posed for the SSP method).
    """
    b = [float(x) for x in supply]
    n = len(b)
    if n == 0 or any(not math.isfinite(x) for x in b):
        raise ValueError("supply must be a non-empty vector of finite numbers.")
    if abs(math.fsum(b)) > 1e-9 * max(1.0, math.fsum(abs(x) for x in b)):
        raise ValueError("supplies must sum to zero.")
    graph: list[list[int]] = [[] for _ in range(n + 2)]
    to: list[int] = []
    cap: list[float] = []
    cost: list[float] = []

    def add(u: int, v: int, c: float, w: float) -> int:
        graph[u].append(len(to)); to.append(v); cap.append(w); cost.append(c)
        graph[v].append(len(to)); to.append(u); cap.append(0.0); cost.append(-c)
        return len(to) - 2

    ids = []
    for a in arcs:
        if len(a) != 4:
            raise ValueError("arc must be (i, j, cost, capacity).")
        i, j, c, w = a
        if isinstance(i, bool) or isinstance(j, bool) or not (0 <= i < n and 0 <= j < n) or i == j:
            raise ValueError("arc endpoints must be distinct valid node indices.")
        if not (math.isfinite(c) and math.isfinite(w)) or w < 0:
            raise ValueError("arc cost must be finite and capacity finite and >= 0.")
        ids.append(add(i, j, float(c), float(w)))
    # negative cycle check on the original arcs (Bellman-Ford from a virtual source)
    dist0 = [0.0] * n
    for round_ in range(n + 1):
        changed = False
        for e in ids:
            u, v = to[e ^ 1], to[e]
            if cap[e] > tol and dist0[u] + cost[e] < dist0[v] - 1e-12:
                dist0[v] = dist0[u] + cost[e]
                changed = True
        if not changed:
            break
        if round_ == n:
            raise ValueError("negative-cost cycle with positive capacity.")
    source, sink = n, n + 1
    required = 0.0
    for i, bi in enumerate(b):
        if bi > 0:
            add(source, i, 0.0, bi)
            required += bi
        elif bi < 0:
            add(i, sink, 0.0, -bi)
    shipped = 0.0
    while shipped < required - tol:
        dist = [math.inf] * (n + 2)
        prev = [-1] * (n + 2)
        dist[source] = 0.0
        for _ in range(n + 2):
            changed = False
            for u in range(n + 2):
                if dist[u] == math.inf:
                    continue
                for e in graph[u]:
                    if cap[e] > tol and dist[u] + cost[e] < dist[to[e]] - 1e-12:
                        dist[to[e]] = dist[u] + cost[e]
                        prev[to[e]] = e
                        changed = True
            if not changed:
                break
        if dist[sink] == math.inf:
            break
        push = required - shipped
        v = sink
        while v != source:
            e = prev[v]
            push = min(push, cap[e])
            v = to[e ^ 1]
        v = sink
        while v != source:
            e = prev[v]
            cap[e] -= push
            cap[e ^ 1] += push
            v = to[e ^ 1]
        shipped += push
    flows = [cap[e ^ 1] for e in ids]
    total = math.fsum(f * a[2] for f, a in zip(flows, arcs))
    return {"status": "optimal" if shipped >= required - tol else "infeasible", "flow": flows, "cost": total,
            "shipped": shipped, "required": required}


def mmc_state_probability(n: int, lam: float, mu: float, c: int) -> float:
    """Stationary P(N = n) of an M/M/c queue (rho < 1)."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be an integer >= 0.")
    if lam < 0 or mu <= 0 or c < 1 or lam >= c * mu:
        raise ValueError("Need lam >= 0, mu > 0, c >= 1 and rho = lam/(c mu) < 1.")
    a = lam / mu
    rho = a / c
    p0 = 1.0 / (math.fsum(a ** k / math.factorial(k) for k in range(c)) + a ** c / (math.factorial(c) * (1.0 - rho)))
    if n <= c:
        return p0 * a ** n / math.factorial(n)
    return p0 * a ** c / math.factorial(c) * rho ** (n - c)  # p_c * rho^(n-c): no overflow for large n


def jackson_flows(gamma: Sequence[float], routing: Sequence[Sequence[float]]) -> list[float]:
    """Traffic equations lambda = gamma + P^T lambda, i.e. lambda = (I - P^T)^{-1} gamma (open network)."""
    g = np.array([float(x) for x in gamma], dtype=float)
    p = np.array([[float(x) for x in row] for row in routing], dtype=float)
    n = g.size
    if n == 0 or p.shape != (n, n) or not np.all(np.isfinite(g)) or not np.all(np.isfinite(p)):
        raise ValueError("gamma must be finite with a finite square routing matrix of the same size.")
    if np.any(g < 0) or np.any(p < 0) or np.any(p.sum(axis=1) > 1.0 + 1e-12):
        raise ValueError("gamma >= 0, routing entries >= 0 and row sums <= 1 are required.")
    if max(abs(np.linalg.eigvals(p))) >= 1.0 - 1e-12:
        raise ValueError("routing matrix is not transient (closed or non-leaking network).")
    return [float(x) for x in np.linalg.solve(np.eye(n) - p.T, g)]


def jackson_analysis(gamma: Sequence[float], routing: Sequence[Sequence[float]], mu: Sequence[float], servers: Sequence[int]) -> dict[str, Any]:
    """Open Jackson network of M/M/c stations: flows, rho_i, Erlang-C metrics, Little's law for the network."""
    lam = jackson_flows(gamma, routing)
    n = len(lam)
    if len(mu) != n or len(servers) != n:
        raise ValueError("mu and servers must have one entry per station.")
    if any((not math.isfinite(x)) or x <= 0 for x in mu) or any(isinstance(c, bool) or not isinstance(c, int) or c < 1 for c in servers):
        raise ValueError("mu must be positive and servers integers >= 1.")
    rho = [lam[i] / (servers[i] * mu[i]) for i in range(n)]
    unstable = [i for i, r in enumerate(rho) if r >= 1.0]
    out: dict[str, Any] = {"lambda": lam, "rho": rho, "stable": not unstable, "unstable_stations": unstable}
    if unstable:
        return out
    stations = []
    for i in range(n):
        if lam[i] == 0.0:
            stations.append({"p_wait": 0.0, "w_q": 0.0, "l_q": 0.0, "l": 0.0, "w": 1.0 / mu[i]})
            continue
        q = metro.erlang_c(lam[i], mu[i], servers[i])
        l_total = q["l_q"] + lam[i] / mu[i]
        stations.append({"p_wait": q["p_wait"], "w_q": q["w_q_seconds"], "l_q": q["l_q"], "l": l_total, "w": l_total / lam[i]})
    total_l = math.fsum(s["l"] for s in stations)
    arrivals = math.fsum(float(x) for x in gamma)
    out.update({"stations": stations, "mean_number": total_l,
                "mean_sojourn": total_l / arrivals if arrivals > 0 else 0.0})
    return out


def jackson_state_probability(state: Sequence[int], lam: Sequence[float], mu: Sequence[float], servers: Sequence[int]) -> float:
    """Product form: P(n_1..n_K) = prod_i P_i(n_i) with M/M/c_i marginals at the traffic-equation flows."""
    if not (len(state) == len(lam) == len(mu) == len(servers)):
        raise ValueError("state, lam, mu and servers must have equal length.")
    return math.prod(mmc_state_probability(int(n), l, m_, c) for n, l, m_, c in zip(state, lam, mu, servers))


class AcuityQueue:
    """Station queue served by severity score (max first), FIFO among equal scores (binary heap, O(log n))."""

    def __init__(self) -> None:
        self._heap: list[tuple[float, int, Any]] = []
        self._seq = 0

    def push(self, item: Any, score: float) -> None:
        if isinstance(score, bool) or not math.isfinite(float(score)):
            raise ValueError("score must be a finite number.")
        heapq.heappush(self._heap, (-float(score), self._seq, item))
        self._seq += 1

    def pop(self) -> Any:
        if not self._heap:
            raise IndexError("pop from an empty AcuityQueue.")
        return heapq.heappop(self._heap)[2]

    def __len__(self) -> int:
        return len(self._heap)


# ---------------------------------------------------------------------------------------------- 16.6 rule
T3_OPEN_CONDITIONS = ("adr_amends_nb01", "own_phase_and_gate", "synthetic_or_open_data", "safety_and_legal_review", "no_reverse_dependency_from_t0_t2")


def t3_open_check(conditions: dict[str, bool]) -> dict[str, Any]:
    """A T3 item may open only if all five conditions hold; unknown/missing keys count as not met."""
    unknown = sorted(set(conditions) - set(T3_OPEN_CONDITIONS))
    if unknown:
        raise ValueError(f"Unknown condition(s): {', '.join(unknown)}.")
    missing = [k for k in T3_OPEN_CONDITIONS if conditions.get(k) is not True]
    return {"may_open": not missing, "missing": missing}


# ---------------------------------------------------------------------------------------------- 16.7.3
def cost_sizing(n_nodes: int, n_edges: int, n_buses: int, k_params: int, n_samples: int) -> dict[str, float]:
    """Theoretical operation counts (label T): Dijkstra (m+n)log2 n, Brandes n m, BFS/k-core m, dense LU nb^3/3, Sobol N(k+2)."""
    for name, v in (("n_nodes", n_nodes), ("n_edges", n_edges), ("n_buses", n_buses), ("k_params", k_params), ("n_samples", n_samples)):
        if isinstance(v, bool) or not isinstance(v, int) or v < 1:
            raise ValueError(f"{name} must be an integer >= 1.")
    if n_nodes < 2:
        raise ValueError("n_nodes must be >= 2.")
    return {
        "dijkstra_single_source": (n_edges + n_nodes) * math.log2(n_nodes),
        "brandes_exact": float(n_nodes) * n_edges,
        "bfs_pass": float(n_edges),
        "k_core": float(n_edges),
        "dc_power_flow_dense_lu_flops": n_buses ** 3 / 3.0,
        "sobol_saltelli_runs": float(n_samples * (k_params + 2)),
    }
