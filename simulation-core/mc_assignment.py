"""Multiclass static user equilibrium on a directed road graph (Frank-Wolfe).

All vehicle classes share one BPR travel time per link, t(v) = t0 (1 + a (v/c)^b) + fixed, with v the total PCU flow,
and each class may use only a subset of the links (for example vehicles banned from a zone).  With one separable,
increasing cost function this is the convex Beckmann programme, so Frank-Wolfe with an exact line search converges.
Shortest paths are scipy's Dijkstra; loading runs down each origin's shortest-path tree.

Verified against the published Sioux Falls solution (tests/test_mc_assignment.py).  ``traffic_equilibrium.py`` solves
the same problem on enumerated paths for small teaching networks; this module is for city-sized graphs.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra


class Network:
    def __init__(self, n_nodes: int, tail, head, t0, cap, alpha=0.15, beta=4.0, fixed=0.0):
        self.n = int(n_nodes)
        self.tail = np.asarray(tail, dtype=np.int64)
        self.head = np.asarray(head, dtype=np.int64)
        self.m = len(self.tail)
        self.t0 = np.asarray(t0, dtype=float)
        self.cap = np.asarray(cap, dtype=float)
        self.alpha = np.broadcast_to(np.asarray(alpha, dtype=float), (self.m,))
        self.beta = np.broadcast_to(np.asarray(beta, dtype=float), (self.m,))
        self.fixed = np.broadcast_to(np.asarray(fixed, dtype=float), (self.m,))
        if not (np.all(self.t0 > 0) and np.all(self.cap > 0) and np.all(self.alpha >= 0) and np.all(self.beta >= 1)):
            raise ValueError("links need t0 > 0, capacity > 0, alpha >= 0 and beta >= 1.")

    def time(self, v: np.ndarray) -> np.ndarray:
        return self.t0 * (1.0 + self.alpha * (np.maximum(v, 0.0) / self.cap) ** self.beta) + self.fixed


class Paths:
    """Shortest paths from ``origins`` using the links allowed by ``mask`` at link times ``t``."""

    def __init__(self, net: Network, mask: np.ndarray, t: np.ndarray, origins: np.ndarray):
        idx = np.flatnonzero(mask)
        key = net.tail[idx] * net.n + net.head[idx]
        order = np.lexsort((t[idx], key))
        first = np.ones(len(order), dtype=bool)
        first[1:] = key[order][1:] != key[order][:-1]
        best = idx[order][first]  # the fastest link of every (tail, head) pair
        graph = csr_matrix((t[best], (net.tail[best], net.head[best])), shape=(net.n, net.n))
        self.dist, self.pred = dijkstra(graph, indices=origins, return_predecessors=True)
        self.link_of = np.full((net.n, net.n), -1, dtype=np.int64)
        self.link_of[net.tail[best], net.head[best]] = best
        self.m = net.m
        reach = np.where(np.isfinite(self.dist), self.dist, -1.0)
        self.order = np.argsort(-reach, axis=1, kind="stable")  # farthest first: children before parents

    def load(self, demand: np.ndarray) -> np.ndarray:
        """Link flows for ``demand[origin_row, node]``.  Demand to unreachable nodes is dropped by the caller's choice."""
        loads = np.where(np.isfinite(self.dist), demand, 0.0)
        rows = np.arange(loads.shape[0])
        for r in range(loads.shape[1]):
            node = self.order[:, r]
            parent = self.pred[rows, node]
            ok = parent >= 0
            np.add.at(loads, (rows[ok], parent[ok]), loads[rows[ok], node[ok]])
        flow = np.zeros(self.m)
        origin_row, node = np.nonzero(self.pred >= 0)
        np.add.at(flow, self.link_of[self.pred[origin_row, node], node], loads[origin_row, node])
        return flow


def assign(net: Network, classes: Sequence[tuple[np.ndarray, np.ndarray]], origins, *, max_iter: int = 500,
           gap: float = 1e-4, start: np.ndarray | None = None) -> dict:
    """User equilibrium for ``classes`` = [(link mask, demand[origin_row, node] in PCU/h), ...].

    Returns total flow ``v``, per-class flows, link times, the relative gap (t.v - t.y)/t.v and iterations used.
    """
    origins = np.asarray(origins, dtype=np.int64)

    def all_or_nothing(t: np.ndarray) -> np.ndarray:
        return np.array([Paths(net, mask, t, origins).load(d) for mask, d in classes])

    x = all_or_nothing(net.time(np.zeros(net.m))) if start is None else np.array(start, dtype=float)
    rgap, it = np.inf, 0
    for it in range(1, max_iter + 1):
        v = x.sum(axis=0)
        t = net.time(v)
        y = all_or_nothing(t)
        yv = y.sum(axis=0)
        rgap = float((t @ v - t @ yv) / max(t @ v, 1e-12))
        if rgap < gap:
            break
        d = yv - v
        if net.time(v + d) @ d <= 0.0:
            step = 1.0
        else:
            lo, hi = 0.0, 1.0
            for _ in range(30):
                mid = 0.5 * (lo + hi)
                if net.time(v + mid * d) @ d > 0.0:
                    hi = mid
                else:
                    lo = mid
            step = 0.5 * (lo + hi)
        x = x + step * (y - x)
    v = x.sum(axis=0)
    return {"v": v, "class_flows": x, "t": net.time(v), "relative_gap": rgap, "iterations": it}
