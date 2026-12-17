"""DOC-02 §11.6 -- TSP/VRP with Miller-Tucker-Zemlin subtour elimination: **reference only** (label Watch; not a dependency of
the core or of any sector pack).  Kept small and exact so that the document's 4-node example is machine-checked.

* ``tsp_bruteforce``      exhaustive enumeration of the ``(n-1)!`` tours from the depot (node 0) -- the doc's "6 cycles" for n=4
* ``tsp_mtz_milp``        the arc formulation ``min sum c_ij x_ij``, in/out degree 1, MTZ ``u_i - u_j + (n-1) x_ij <= n-2``
                          (``1 <= u_i <= n-1``) solved with ``scipy.optimize.milp`` (n <= 10)
* ``mtz_order_feasible``  whether *some* ``u`` satisfies the MTZ rows for a given 0/1 matrix ``x`` (LP feasibility); a solution
                          with a subtour that avoids the depot is infeasible, a single tour is feasible
* ``mtz_potentials``      the visiting order ``u`` of a tour
* ``cvrp_loads_feasible`` capacity version: ``q_i <= u_i <= Q`` and ``u_j >= u_i + q_j`` whenever ``x_ij = 1``

The MTZ LP relaxation is weak (the document says so); bigger instances need branch-and-cut and are out of scope.
"""

from __future__ import annotations

import itertools
import math
from typing import Sequence

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp

__all__ = ["tsp_bruteforce", "tsp_mtz_milp", "mtz_order_feasible", "mtz_potentials", "cvrp_loads_feasible", "DOC_MATRIX"]

DOC_MATRIX = ((0, 10, 15, 20), (10, 0, 35, 25), (15, 35, 0, 30), (20, 25, 30, 0))


def _matrix(c: Sequence[Sequence[float]]) -> np.ndarray:
    a = np.array(c, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1] or a.shape[0] < 3:
        raise ValueError("cost matrix must be square with n >= 3")
    if not np.all(np.isfinite(a)) or np.any(a < 0):
        raise ValueError("costs must be finite and non-negative")
    return a


def tsp_bruteforce(c: Sequence[Sequence[float]]) -> dict[str, object]:
    """All tours ``0 -> ... -> 0``; returns the cheapest (lexicographically first on ties) and the full ranking."""
    a = _matrix(c)
    n = a.shape[0]
    if n > 10:
        raise ValueError("brute force is limited to n <= 10")
    tours = []
    for perm in itertools.permutations(range(1, n)):
        route = (0, *perm, 0)
        tours.append((math.fsum(a[i, j] for i, j in zip(route, route[1:])), route))
    tours.sort()
    return {"cost": tours[0][0], "tour": tours[0][1], "n_tours": len(tours), "ranking": tours}


def tsp_mtz_milp(c: Sequence[Sequence[float]]) -> dict[str, object]:
    """Arc formulation with MTZ constraints (nodes 1..n-1 carry ``u``; node 0 is the depot)."""
    a = _matrix(c)
    n = a.shape[0]
    if n > 10:
        raise ValueError("MTZ MILP reference is limited to n <= 10")
    arcs = [(i, j) for i in range(n) for j in range(n) if i != j]
    na = len(arcs)
    nvar = na + (n - 1)  # x_ij then u_1..u_{n-1}
    cost = np.concatenate([[a[i, j] for i, j in arcs], np.zeros(n - 1)])
    rows, lo, hi = [], [], []
    for v in range(n):
        out_row = np.zeros(nvar)
        in_row = np.zeros(nvar)
        for k, (i, j) in enumerate(arcs):
            if i == v:
                out_row[k] = 1.0
            if j == v:
                in_row[k] = 1.0
        rows += [out_row, in_row]
        lo += [1.0, 1.0]
        hi += [1.0, 1.0]
    for k, (i, j) in enumerate(arcs):
        if i >= 1 and j >= 1:
            r = np.zeros(nvar)
            r[k] = n - 1
            r[na + i - 1] += 1.0
            r[na + j - 1] -= 1.0
            rows.append(r)
            lo.append(-np.inf)
            hi.append(n - 2.0)
    integrality = np.concatenate([np.ones(na), np.zeros(n - 1)])
    lb = np.concatenate([np.zeros(na), np.ones(n - 1)])
    ub = np.concatenate([np.ones(na), np.full(n - 1, n - 1.0)])
    res = milp(cost, constraints=LinearConstraint(np.array(rows), lo, hi), integrality=integrality, bounds=Bounds(lb, ub))
    if not res.success:
        return {"success": False, "cost": None, "tour": None}
    x = np.round(res.x[:na]).astype(int)
    nxt = {i: j for (i, j), v in zip(arcs, x) if v}
    tour, cur = [0], 0
    for _ in range(n):
        cur = nxt[cur]
        tour.append(cur)
        if cur == 0:
            break
    return {"success": True, "cost": float(res.fun), "tour": tuple(tour)}


def mtz_potentials(tour: Sequence[int]) -> dict[int, int]:
    """Visiting order ``u_i`` (1..n-1) of a closed tour that starts and ends at the depot 0."""
    t = list(tour)
    if len(t) < 4 or t[0] != 0 or t[-1] != 0 or len(set(t[:-1])) != len(t) - 1:
        raise ValueError("tour must be a closed simple tour 0 -> ... -> 0")
    return {node: pos for pos, node in enumerate(t[1:-1], start=1)}


def mtz_order_feasible(x: Sequence[Sequence[int]]) -> bool:
    """Does some ``u in [1, n-1]^(n-1)`` satisfy ``u_i - u_j + (n-1) x_ij <= n-2`` for all non-depot ``i != j``?"""
    m = np.array(x, dtype=int)
    n = m.shape[0]
    if m.ndim != 2 or m.shape[1] != n or n < 3 or set(np.unique(m)) - {0, 1}:
        raise ValueError("x must be a square 0/1 matrix with n >= 3")
    rows, rhs = [], []
    for i in range(1, n):
        for j in range(1, n):
            if i != j:
                r = np.zeros(n - 1)
                r[i - 1] += 1.0
                r[j - 1] -= 1.0
                rows.append(r)
                rhs.append(n - 2.0 - (n - 1.0) * m[i, j])
    res = linprog(np.zeros(n - 1), A_ub=np.array(rows), b_ub=np.array(rhs), bounds=[(1.0, n - 1.0)] * (n - 1), method="highs")
    return bool(res.success)


def cvrp_loads_feasible(x: Sequence[Sequence[int]], q: Sequence[float], capacity: float) -> bool:
    """CVRP load potentials: exists ``u`` with ``q_i <= u_i <= Q`` and ``u_j >= u_i + q_j`` for every used non-depot arc."""
    m = np.array(x, dtype=int)
    n = m.shape[0]
    if len(q) != n or q[0] != 0 or any((not math.isfinite(v)) or v < 0 for v in q) or not math.isfinite(capacity) or capacity <= 0:
        raise ValueError("need q[0] = 0, q >= 0 finite and a finite positive capacity")
    if any(q[i] > capacity for i in range(1, n)):
        return False
    rows, rhs = [], []
    for i in range(1, n):
        for j in range(1, n):
            if i != j and m[i, j] == 1:
                r = np.zeros(n - 1)
                r[i - 1] += 1.0
                r[j - 1] -= 1.0
                rows.append(r)
                rhs.append(-float(q[j]))  # u_i - u_j <= -q_j
    bounds = [(float(q[i]), float(capacity)) for i in range(1, n)]
    if not rows:
        return True
    res = linprog(np.zeros(n - 1), A_ub=np.array(rows), b_ub=np.array(rhs), bounds=bounds, method="highs")
    return bool(res.success)
