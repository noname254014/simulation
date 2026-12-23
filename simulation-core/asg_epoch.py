"""DOC-02 §4.2 -- quasi-dynamic assignment inside the loop (MOD-ASG, pos 9): ``ASG_STEP`` as a pure, deterministic function.

Two time scales: the *route update* (heavy) runs once per epoch (every ``epoch_steps`` = 5 synchronous steps = 300 s), or when a
topology / demand-jump event arrives; the *turning-ratio refresh* (light) runs on every call.  Edge costs come from the
already committed ``tau_a`` (one step late, C6).

``asg_step`` implements the document's pseudocode line by line::

    if k mod 5 == 0 or topology_event or demand_jump:
        cbar_a <- (1-eta) cbar_a + eta tau_a   (closed edge -> +inf)               eta = 0.5 (U)
        dirty  <- {o : an edge of o's current tree moved by > delta_c (10 %, U), or a topology event}
        for o in dirty: tree <- Dijkstra(o, cbar)
            for d with d_od > 0:
                p* <- tree path;  add to P_od if new (|P_od| <= K_max = 20, drop the least used)
                theta <- max(1/n_od, theta_min);  n_od += 1                         theta_min = 0.1 (U)
                s_p <- (1-theta) s_p + theta 1[p = p*]
            on a topology event: n_od <- 2
        gap <- sum f_p (C_p - pi_w) / sum f_p C_p
    beta <- turning ratios from {s_p, d_od}

Choices where the document is silent (all reported, never silent):
* ``n_od`` starts at 1 (so the first update is theta = 1: all-or-nothing on the first shortest path).
* An edge that re-opens (cbar = +inf before) restarts at ``tau`` instead of staying +inf.
* Evicting a path for ``K_max`` moves its share to ``p*`` (``evicted`` lists it) so shares keep summing to 1.
* A used path containing a closed edge has infinite cost: it is excluded from ``gap`` and its flow is reported as
  ``blocked_flow`` (``gap_finite`` is False while that is non-zero); shares are *not* repaired behind the user's back.
* An origin whose used path contains a closed (infinite-cost) edge is *dirty* too -- otherwise a closure that does not change
  the cost of the tree edges would leave that flow on the closed edge for ever.
* The gap uses fresh shortest-path costs ``pi_w`` for every origin (not only the dirty trees) so it is never stale.

``gap >= 0`` and equals 0 iff every used path is shortest.  Labels: algorithm C/T; ``eta, delta_c, theta_min, K_max`` U.
"""

from __future__ import annotations

import copy
import heapq
import math
from dataclasses import dataclass, field
from typing import Any, Hashable, Mapping, Sequence

from node_model import turning_from_shares

__all__ = [
    "AsgState",
    "shortest_path_tree",
    "asg_step",
    "rollback_theta_min",
    "gap_within_budget",
    "gap_is_stable",
]

Edge = Hashable
OD = tuple[Hashable, Hashable]
GAP_BUDGET = 0.005  # 0.5 % of the 1.5 % traffic budget (U split: CTM 1.0 %, ASG 0.5 %)
STABLE_EPOCHS = 3


@dataclass
class AsgState:
    cbar: dict[Edge, float] = field(default_factory=dict)
    paths: dict[OD, list[tuple[Edge, ...]]] = field(default_factory=dict)
    shares: dict[OD, list[float]] = field(default_factory=dict)
    n_od: dict[OD, int] = field(default_factory=dict)
    tree_cost: dict[Hashable, dict[Edge, float]] = field(default_factory=dict)  # origin -> {tree edge: cbar when built}
    theta_min: float = 0.1
    gap: float | None = None


def _check_edges(edges: Mapping[Edge, tuple[Hashable, Hashable]]) -> list[Edge]:
    if not edges:
        raise ValueError("empty network")
    try:
        return sorted(edges)
    except TypeError as exc:  # unorderable ids would make tie-breaking depend on dict order
        raise ValueError("edge ids must be sortable (deterministic tie-breaking)") from exc


def shortest_path_tree(
    edges: Mapping[Edge, tuple[Hashable, Hashable]],
    cost: Mapping[Edge, float],
    origin: Hashable,
) -> dict[str, dict]:
    """Dijkstra from ``origin``; edges with infinite cost are not traversable.  Ties: the lower edge id wins (strict ``<``
    relaxation in sorted edge order, nodes popped by ``(distance, repr)``) -- identical results for identical inputs."""
    order = _check_edges(edges)
    out_edges: dict[Hashable, list[Edge]] = {}
    for e in order:
        out_edges.setdefault(edges[e][0], []).append(e)
    dist: dict[Hashable, float] = {origin: 0.0}
    pred: dict[Hashable, Edge] = {}
    heap: list[tuple[float, str, Hashable]] = [(0.0, repr(origin), origin)]
    done: set[Hashable] = set()
    while heap:
        d, _, u = heapq.heappop(heap)
        if u in done:
            continue
        done.add(u)
        for e in out_edges.get(u, ()):
            c = float(cost[e])
            if math.isnan(c) or c < 0.0:
                raise ValueError(f"edge {e!r} has an invalid cost")
            if math.isinf(c):
                continue
            v = edges[e][1]
            nd = d + c
            if v not in dist or nd < dist[v] - 1e-15 * max(1.0, abs(nd)):
                dist[v] = nd
                pred[v] = e
                heapq.heappush(heap, (nd, repr(v), v))
    return {"dist": dist, "pred": pred}


def _path_to(edges: Mapping[Edge, tuple[Hashable, Hashable]], pred: Mapping[Hashable, Edge], origin: Hashable, dest: Hashable) -> tuple[Edge, ...] | None:
    if dest == origin:
        return None  # a zero-length trip has no route
    if dest not in pred:
        return None
    seq: list[Edge] = []
    v = dest
    guard = 0
    while v != origin:
        e = pred[v]
        seq.append(e)
        v = edges[e][0]
        guard += 1
        if guard > len(edges) + 1:
            raise RuntimeError("predecessor cycle")  # unreachable for non-negative costs
    seq.reverse()
    return tuple(seq)


def _path_cost(path: Sequence[Edge], cbar: Mapping[Edge, float]) -> float:
    return math.fsum(cbar[e] for e in path) if all(math.isfinite(cbar[e]) for e in path) else math.inf


def asg_step(
    state: AsgState,
    edges: Mapping[Edge, tuple[Hashable, Hashable]],
    demand: Mapping[OD, float],
    tau: Mapping[Edge, float],
    k: int,
    *,
    closed: Sequence[Edge] = (),
    topology_event: bool = False,
    demand_jump: bool = False,
    epoch_steps: int = 5,
    eta: float = 0.5,
    delta_c: float = 0.1,
    theta_min: float | None = None,
    k_max: int = 20,
    closed_full_shift: bool = False,
) -> dict[str, Any]:
    """One ASG step (pure: ``state`` is not modified; the new state is returned under ``"state"``).

    ``closed_full_shift`` (default False = the literal §4.2 rule): when True, the whole share of every path that contains a closed edge is moved
    to the new shortest path ``p*`` in the same epoch instead of decaying with the MSA step ``theta = 1/n``.  A closed edge is physically
    blocked, so keeping a 1/n tail of flow on it only builds a queue at the closure; the city runner enables it (decision recorded in PROGRESS).
    """
    if k < 0 or epoch_steps < 1 or k_max < 1:
        raise ValueError("need k >= 0, epoch_steps >= 1, k_max >= 1")
    if not 0.0 < eta <= 1.0 or delta_c < 0.0:
        raise ValueError("eta must lie in (0, 1] and delta_c must be >= 0")
    order = _check_edges(edges)
    closed_set = set(closed)
    for a in closed_set:
        if a not in edges:
            raise ValueError(f"unknown closed edge {a!r}")
    for e in order:
        t = tau[e]
        if isinstance(t, bool) or not isinstance(t, (int, float)) or math.isnan(float(t)) or float(t) < 0.0 or (math.isinf(float(t)) and e not in closed_set):
            raise ValueError(f"tau of edge {e!r} must be finite and non-negative")
    for od, d in demand.items():
        if isinstance(d, bool) or not isinstance(d, (int, float)) or not math.isfinite(float(d)) or float(d) < 0.0:
            raise ValueError(f"demand of {od!r} must be finite and non-negative")

    st = copy.deepcopy(state)
    if theta_min is not None:
        if not 0.0 < theta_min <= 1.0:
            raise ValueError("theta_min must lie in (0, 1]")
        st.theta_min = float(theta_min)
    is_epoch = (k % epoch_steps == 0) or topology_event or demand_jump
    dirty: list[Hashable] = []
    unreachable: list[OD] = []
    evicted: list[dict[str, Any]] = []
    active = sorted((od for od, d in demand.items() if float(d) > 0.0), key=repr)

    if is_epoch:
        for e in order:
            if e in closed_set:
                st.cbar[e] = math.inf
            elif e not in st.cbar or math.isinf(st.cbar[e]):
                st.cbar[e] = float(tau[e])  # first sight or re-opened edge
            else:
                st.cbar[e] = (1.0 - eta) * st.cbar[e] + eta * float(tau[e])
        origins = sorted({od[0] for od in active}, key=repr)
        for o in origins:
            if topology_event or o not in st.tree_cost:
                dirty.append(o)
                continue
            if any(od[0] == o and od not in st.paths for od in active):
                dirty.append(o)  # a new OD pair has no route set yet
                continue
            if any(
                math.isinf(_path_cost(p, st.cbar)) and sh > 0.0
                for od in active
                if od[0] == o and od in st.paths
                for p, sh in zip(st.paths[od], st.shares[od])
            ):
                dirty.append(o)  # flow is still routed over a closed edge
                continue
            moved = False
            for a, c_then in st.tree_cost[o].items():
                c_now = st.cbar[a]
                if math.isinf(c_now) != math.isinf(c_then) or (math.isfinite(c_now) and abs(c_now - c_then) > delta_c * c_then):
                    moved = True
                    break
            if moved:
                dirty.append(o)
        for o in dirty:
            tree = shortest_path_tree(edges, st.cbar, o)
            st.tree_cost[o] = {e: st.cbar[e] for e in tree["pred"].values()}
            for od in (x for x in active if x[0] == o):
                p_star = _path_to(edges, tree["pred"], o, od[1])
                if p_star is None:
                    unreachable.append(od)
                    continue
                plist = st.paths.setdefault(od, [])
                sl = st.shares.setdefault(od, [])
                if p_star not in plist:
                    plist.append(p_star)
                    sl.append(0.0)
                    if len(plist) > k_max:
                        victims = [i for i in range(len(plist)) if plist[i] != p_star]
                        v = min(victims, key=lambda i: (sl[i], i))  # least used; earliest on ties
                        evicted.append({"od": od, "path": plist[v], "share": sl[v]})
                        moved_share = sl.pop(v)
                        plist.pop(v)
                        sl[plist.index(p_star)] += moved_share
                if closed_full_shift:
                    i0 = plist.index(p_star)
                    for i in range(len(sl)):
                        if i != i0 and sl[i] > 0.0 and math.isinf(_path_cost(plist[i], st.cbar)):
                            sl[i0] += sl[i]
                            sl[i] = 0.0
                n = st.n_od.get(od, 1)
                theta = max(1.0 / n, st.theta_min)
                st.n_od[od] = n + 1
                i_star = plist.index(p_star)
                for i in range(len(sl)):
                    sl[i] = (1.0 - theta) * sl[i] + (theta if i == i_star else 0.0)
                if topology_event:
                    st.n_od[od] = 2
    # --- gap (fresh pi_w for every origin) ------------------------------------------------------------------------------
    gap = None
    blocked = 0.0
    if is_epoch:
        pi: dict[OD, float] = {}
        trees: dict[Hashable, dict] = {}
        num = den = 0.0
        for od in active:
            if od not in st.paths:
                continue
            o = od[0]
            if o not in trees:
                trees[o] = shortest_path_tree(edges, st.cbar, o)
            pi[od] = trees[o]["dist"].get(od[1], math.inf)
            for p, s in zip(st.paths[od], st.shares[od]):
                f = float(demand[od]) * s
                c = _path_cost(p, st.cbar)
                if math.isinf(c):
                    blocked += f
                    continue
                num += f * (c - pi[od])
                den += f * c
        gap = max(0.0, num / den) if den > 0.0 else 0.0  # tiny negatives are round-off of c - pi
        st.gap = gap
    # --- turning-ratio refresh (every call) -----------------------------------------------------------------------------
    routed = {od: demand[od] for od in active if od in st.paths and st.paths[od]}
    unrouted = [od for od in active if od not in routed]
    ptt = turning_from_shares(
        routed,
        {od: st.paths[od] for od in routed},
        {od: st.shares[od] for od in routed},
    ) if routed else {"beta": {}, "no_flow": [], "through": {}, "origin_loading": {}}
    return {
        "state": st,
        "epoch": is_epoch,
        "dirty": dirty,
        "gap": gap if is_epoch else st.gap,
        "gap_finite": blocked <= 1e-12,
        "blocked_flow": blocked,
        "unreachable": unreachable,
        "unrouted": unrouted,
        "evicted": evicted,
        "beta": ptt["beta"],
        "origin_loading": ptt["origin_loading"],
        "paths": st.paths,
        "shares": st.shares,
        "cbar": st.cbar,
    }


def rollback_theta_min(theta_min: float) -> float:
    """R1 rollback after INV-03 turns red: ``theta_min <- theta_min / 2`` (the ASG-specific action of §4.2)."""
    if not 0.0 < theta_min <= 1.0:
        raise ValueError("theta_min must lie in (0, 1]")
    return theta_min / 2.0


def gap_is_stable(epochs_since_last_event: int) -> bool:
    """The gap is used as an error proxy only once it is stable: >= 3 epochs after the last event."""
    if epochs_since_last_event < 0:
        raise ValueError("epochs_since_last_event must be >= 0")
    return epochs_since_last_event >= STABLE_EPOCHS


def gap_within_budget(gap: float, budget: float = GAP_BUDGET) -> bool:
    """ASG share of the traffic error budget: gap <= 0.5 % (U)."""
    if isinstance(gap, bool) or not isinstance(gap, (int, float)) or not math.isfinite(gap) or gap < 0.0:
        raise ValueError("gap must be finite and >= 0")
    return gap <= budget
