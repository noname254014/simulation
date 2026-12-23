"""DOC-02 §3.4 -- junction model of MOD-TRF as a public, tested API.

* ``waterfill``       weighted max-min allocation with ceilings (§3.4.1 WATERFILL; ties by ascending index)
* ``node_flows``      NODE_FLOWS: one allocation pass per outgoing edge + FIFO restriction on each incoming edge
* ``merge_median``    Daganzo's two-branch merge ``y1 = mid{S1, R - S2, p1 R}`` (must agree with WATERFILL)
* control             ``apply_control`` (none/stop/signal-average/signal-explicit, §3.4.2) and ``priority_weights``
* PTT                 ``path_to_turning`` / ``turning_from_shares`` -- turning ratios and origin loading from route flows
                      (§3.4.3 and the identical formula of §4.2)

``simulator._node_flows`` (the hashed production routine) implements the same procedure privately; the tests assert that
both agree on random nodes, so this module is the documented reference for the doc's worked examples and for the PTT step
the production simulator does not need (its networks carry fixed turning rows).

Fail-closed: non-finite/negative flows, rows that do not sum to one, non-positive weights raise ``ValueError``; nothing is
clipped.  Labels: the allocation rules are C/T (closed forms); ``kappa_stop``, ``pi_class`` are U parameters.
"""

from __future__ import annotations

import math
from typing import Hashable, Mapping, Sequence

__all__ = [
    "waterfill",
    "node_flows",
    "merge_median",
    "priority_weights",
    "apply_control",
    "signal_gamma_average",
    "signal_gamma_explicit",
    "path_to_turning",
    "turning_from_shares",
]


def _num(x: float, name: str, *, positive: bool = False, allow_inf: bool = False) -> float:
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError(f"{name} must be a real number")
    v = float(x)
    if math.isnan(v) or (math.isinf(v) and not allow_inf):
        raise ValueError(f"{name} must be finite")
    if positive and not v > 0:
        raise ValueError(f"{name} must be > 0")
    if not positive and v < 0:
        raise ValueError(f"{name} must be >= 0")
    return v


def waterfill(caps: Sequence[float], weights: Sequence[float], total: float) -> list[float]:
    """WATERFILL(c, p, T): weighted max-min fair share of ``total`` with ceilings ``caps`` (§3.4.1).

    ``a_k = min(c_k, lambda p_k)`` with lambda chosen so that ``sum a = min(T, sum c)``.  Terminates in <= m rounds.
    """
    if len(caps) != len(weights) or not caps:
        raise ValueError("caps and weights must be non-empty and aligned")
    c = [_num(x, "cap") for x in caps]
    p = [_num(x, "weight", positive=True) for x in weights]
    rem = _num(total, "total")
    a = [0.0] * len(c)
    active = [k for k, ck in enumerate(c) if ck > 0.0]
    while active:
        wsum = math.fsum(p[k] for k in active)
        share = {k: rem * p[k] / wsum for k in active}
        sat = [k for k in active if c[k] <= share[k]]
        if not sat:
            for k in active:
                a[k] = share[k]
            break
        for k in sat:  # ascending index == the document's tie rule
            a[k] = c[k]
            rem -= c[k]
        rem = max(0.0, rem)
        active = [k for k in active if k not in sat]
    return a


def node_flows(
    sending: Sequence[float],
    receiving: Sequence[float],
    turning: Sequence[Sequence[float]],
    priorities: Sequence[float],
) -> dict[str, object]:
    """NODE_FLOWS (§3.4.1).  ``turning[i][j]`` = beta_ij (rows sum to 1, the sink is a column with infinite ``receiving``).

    Returns ``y_in`` (flow leaving each incoming edge), ``y_move`` (movement matrix), ``out_flow`` (arriving at each outgoing
    edge), ``phi`` (FIFO factor of each incoming edge), ``spare`` (``R_j - out_j``; may be > 0 because of FIFO blocking) and
    ``allocation`` (a_ij before the FIFO restriction).  ``receiving`` may contain ``math.inf`` (a sink).
    """
    n_in, n_out = len(sending), len(receiving)
    if n_in == 0 or n_out == 0 or len(turning) != n_in or len(priorities) != n_in:
        raise ValueError("sending, receiving, turning and priorities must be aligned and non-empty")
    S = [_num(x, "sending") for x in sending]
    R = [_num(x, "receiving", allow_inf=True) for x in receiving]
    P = [_num(x, "priority", positive=True) for x in priorities]
    beta: list[list[float]] = []
    for row in turning:
        if len(row) != n_out:
            raise ValueError("each turning row must have one entry per outgoing edge")
        r = [_num(x, "turning proportion") for x in row]
        if abs(math.fsum(r) - 1.0) > 1e-12:
            raise ValueError("each turning row must sum to one")
        beta.append(r)

    d = [[beta[i][j] * S[i] for j in range(n_out)] for i in range(n_in)]
    a = [[0.0] * n_out for _ in range(n_in)]
    for j in range(n_out):
        col = [d[i][j] for i in range(n_in)]
        if math.fsum(col) <= R[j]:
            for i in range(n_in):
                a[i][j] = col[i]
        else:
            share = waterfill(col, P, R[j])
            for i in range(n_in):
                a[i][j] = share[i]

    phi: list[float] = []
    y_in: list[float] = []
    for i in range(n_in):
        if S[i] == 0.0:
            phi.append(1.0)
            y_in.append(0.0)
            continue
        f = min(a[i][j] / d[i][j] for j in range(n_out) if beta[i][j] > 0.0)
        phi.append(f)
        y_in.append(f * S[i])
    y_move = [[beta[i][j] * y_in[i] for j in range(n_out)] for i in range(n_in)]
    out_flow = [math.fsum(y_move[i][j] for i in range(n_in)) for j in range(n_out)]
    spare = [R[j] - out_flow[j] for j in range(n_out)]
    return {"y_in": y_in, "y_move": y_move, "out_flow": out_flow, "phi": phi, "spare": spare, "allocation": a}


def merge_median(s1: float, s2: float, r: float, p1: float) -> tuple[float, float]:
    """Daganzo (1995) two-branch merge: ``y1 = mid{S1, R - S2, p1 R}``, ``y2 = min{S2, R - y1}`` with ``p1 in (0,1)`` the
    priority share of branch 1 (``p1 = p_1/(p_1+p_2)``).  Equals WATERFILL for one outgoing edge (tested)."""
    s1, s2, r = _num(s1, "s1"), _num(s2, "s2"), _num(r, "r")
    if isinstance(p1, bool) or not isinstance(p1, (int, float)) or not 0.0 < float(p1) < 1.0:
        raise ValueError("p1 must lie strictly between 0 and 1")
    if s1 + s2 <= r:
        return s1, s2
    mid = sorted([s1, r - s2, float(p1) * r])[1]
    y1 = mid
    y2 = min(s2, r - y1)
    return y1, y2


# ------------------------------------------------------------------------------------------------- §3.4.2 control
def priority_weights(pi_class: Sequence[float], q_cap: Sequence[float]) -> list[float]:
    """``p_i = pi_class(i) * Q_i`` for ``control = none`` (pi larger for higher-class roads; U)."""
    if len(pi_class) != len(q_cap):
        raise ValueError("pi_class and q_cap must have the same length")
    out = []
    for pi, q in zip(pi_class, q_cap):
        w = _num(pi, "pi_class", positive=True) * _num(q, "Q", positive=True)
        out.append(w)
    return out


def signal_gamma_average(green_s: float, cycle_s: float) -> float:
    """``gamma = g / C`` (average mode, DAT-SIG-03)."""
    g, c = _num(green_s, "green_s"), _num(cycle_s, "cycle_s", positive=True)
    if g > c:
        raise ValueError("green_s must not exceed cycle_s")
    return g / c


def signal_gamma_explicit(windows: Sequence[tuple[float, float]], t_k: float, dt_c: float) -> float:
    """``gamma(t_k) = |G intersect [t_k, t_k + dt_c)| / dt_c`` for explicit green windows ``[(start, end), ...]`` (§3.4.2)."""
    t0, dt = _num(t_k, "t_k"), _num(dt_c, "dt_c", positive=True)
    total = 0.0
    last_end = -math.inf
    for a, b in sorted(windows):
        if not (math.isfinite(a) and math.isfinite(b)) or b < a:
            raise ValueError("green windows must be finite (start <= end)")
        if a < last_end:
            raise ValueError("green windows must not overlap")
        last_end = b
        lo, hi = max(a, t0), min(b, t0 + dt)
        if hi > lo:
            total += hi - lo
    return min(1.0, total / dt)


def apply_control(
    q_cap: float,
    kind: str,
    *,
    kappa_stop: float = 0.55,
    gamma: float | None = None,
) -> float:
    """Effective capacity of an incoming edge under ``node.control`` (§3.4.2): ``none`` -> ``Q``; ``stop`` -> ``kappa_stop Q``
    (U, 0.5..0.6); ``signal`` -> ``gamma Q`` with ``gamma`` from :func:`signal_gamma_average` or ``_explicit``."""
    q = _num(q_cap, "Q")
    if kind == "none":
        return q
    if kind == "stop":
        k = _num(kappa_stop, "kappa_stop")
        if k > 1.0:
            raise ValueError("kappa_stop must lie in [0, 1]")
        return k * q
    if kind in ("signal", "signal-average", "signal-explicit"):
        if gamma is None:
            raise ValueError("signal control needs gamma")
        g = _num(gamma, "gamma")
        if g > 1.0:
            raise ValueError("gamma must lie in [0, 1]")
        return g * q
    raise ValueError(f"unknown node.control {kind!r}")


# --------------------------------------------------------------------------------------------- §3.4.3 / §4.2 PTT
def path_to_turning(
    path_flows: Sequence[tuple[Sequence[Hashable], float]],
    *,
    default_split: Mapping[Hashable, Mapping[Hashable, float]] | None = None,
) -> dict[str, object]:
    """Turning ratios from route flows ``f_p`` (§3.4.3).

    ``path_flows`` = ``[(edge_sequence, f_p), ...]``.  For an edge ``a``::

        beta[a, b]    = sum_{p: (a,b) in p} f_p / sum_{p: a in p} f_p
        beta[a, sink] = sum_{p: last(p) = a} f_p / sum_{p: a in p} f_p

    Returns ``{"beta": {a: {b|None: ratio}}, "no_flow": [a, ...], "through": {a: sum f_p over p containing a}}`` where the sink
    key is ``None``.  Edges with zero through-flow get ``default_split[a]`` (normalised capacities of the valid outgoing edges,
    the doc's deterministic convention) when given and are otherwise listed in ``no_flow`` with no entry.  A route must visit
    each edge at most once (simple path); anything else raises.
    """
    through: dict[Hashable, float] = {}
    turn: dict[Hashable, dict[Hashable | None, float]] = {}
    seen_edges: list[Hashable] = []
    for seq, f in path_flows:
        edges = list(seq)
        flow = _num(f, "path flow")
        if not edges:
            raise ValueError("empty route")
        if len(set(edges)) != len(edges):
            raise ValueError("a route must visit each edge at most once")
        for e in edges:
            if e not in through:
                through[e] = 0.0
                turn[e] = {}
                seen_edges.append(e)
            through[e] += flow
        for a, b in zip(edges, edges[1:]):
            turn[a][b] = turn[a].get(b, 0.0) + flow
        turn[edges[-1]][None] = turn[edges[-1]].get(None, 0.0) + flow
    beta: dict[Hashable, dict[Hashable | None, float]] = {}
    no_flow: list[Hashable] = []
    for a in seen_edges:
        den = through[a]
        if den > 0.0:
            beta[a] = {b: v / den for b, v in turn[a].items()}
        elif default_split is not None and a in default_split:
            caps = {b: _num(c, "default split capacity") for b, c in default_split[a].items()}
            tot = math.fsum(caps.values())
            if tot <= 0.0:
                no_flow.append(a)
            else:
                beta[a] = {b: c / tot for b, c in caps.items()}
        else:
            no_flow.append(a)
    return {"beta": beta, "no_flow": no_flow, "through": through}


def turning_from_shares(
    od_demand: Mapping[tuple[Hashable, Hashable], float],
    paths: Mapping[tuple[Hashable, Hashable], Sequence[Sequence[Hashable]]],
    shares: Mapping[tuple[Hashable, Hashable], Sequence[float]],
    *,
    default_split: Mapping[Hashable, Mapping[Hashable, float]] | None = None,
) -> dict[str, object]:
    """§4.2: ``f_p = d_od s_p`` then :func:`path_to_turning`; also the origin loading ``D_o = sum_d d_od`` (§3.4.3).

    ``shares[od]`` must be non-negative and sum to one for every OD pair that has demand (checked, never renormalised).
    """
    flows: list[tuple[Sequence[Hashable], float]] = []
    loading: dict[Hashable, float] = {}
    for od, d in od_demand.items():
        d = _num(d, "demand")
        loading[od[0]] = loading.get(od[0], 0.0) + d
        if d == 0.0:
            continue
        ps, ss = paths.get(od), shares.get(od)
        if ps is None or ss is None or len(ps) != len(ss) or not ps:
            raise ValueError(f"OD {od!r} has demand but no aligned paths/shares")
        sv = [_num(s, "share") for s in ss]
        if abs(math.fsum(sv) - 1.0) > 1e-9:
            raise ValueError(f"shares of OD {od!r} must sum to one")
        for p, s in zip(ps, sv):
            flows.append((p, d * s))
    out = path_to_turning(flows, default_split=default_split)
    out["origin_loading"] = loading
    return out
