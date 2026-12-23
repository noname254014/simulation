"""DOC-02 §4.2: quasi-dynamic assignment step -- pseudocode behaviour, convergence on a two-route BPR network, events."""

from __future__ import annotations

import math

import pytest

import asg_epoch as A

OD = ("A", "B")
EDGES2 = {"e1": ("A", "B"), "e2": ("A", "B")}
PARAMS = {"e1": (600.0, 1500.0), "e2": (900.0, 3000.0)}  # (t0 s, capacity veh/h) -- test values


def _bpr(t0: float, c: float, x: float) -> float:
    return t0 * (1.0 + 0.15 * (x / c) ** 4)


def _ue_f1(d: float) -> float:
    lo, hi = 0.0, d
    for _ in range(200):
        f1 = 0.5 * (lo + hi)
        if _bpr(*PARAMS["e1"], f1) > _bpr(*PARAMS["e2"], d - f1):
            hi = f1
        else:
            lo = f1
    return f1


def _loop(d: float, n: int, **kw):
    st = A.AsgState()
    flows = {"e1": d / 2, "e2": d / 2}
    last = None
    for k in range(n):
        tau = {e: _bpr(*PARAMS[e], flows[e]) for e in EDGES2}
        last = A.asg_step(st, EDGES2, {OD: d}, tau, k, **kw)
        st = last["state"]
        sh = {p[0]: s for p, s in zip(st.paths[OD], st.shares[OD])}
        flows = {e: d * sh.get(e, 0.0) for e in EDGES2}
    return last, flows


def test_first_epoch_is_all_or_nothing_then_theta_halves() -> None:
    d = 6000.0
    st = A.AsgState()
    tau = {"e1": 600.0, "e2": 900.0}
    r = A.asg_step(st, EDGES2, {OD: d}, tau, 0)
    assert r["epoch"] and r["dirty"] == ["A"]
    assert r["shares"][OD] == [1.0] and r["paths"][OD] == [("e1",)]  # theta = 1/1
    assert r["gap"] == 0.0 and r["state"].n_od[OD] == 2
    assert st.paths == {} and st.cbar == {}  # input state untouched (pure function)
    # between epochs nothing changes except the turning ratios
    r1 = A.asg_step(r["state"], EDGES2, {OD: d}, {"e1": 5000.0, "e2": 900.0}, 1)
    assert not r1["epoch"] and r1["dirty"] == [] and r1["state"].cbar == r["state"].cbar
    assert r1["beta"]["e1"] == {None: 1.0}


def test_converges_to_user_equilibrium_within_the_asg_gap_budget() -> None:
    d = 6000.0
    r, flows = _loop(d, 120)
    f1 = _ue_f1(d)
    assert A.gap_within_budget(r["gap"])  # <= 0.5 %
    assert abs(flows["e1"] - f1) / d < 0.01  # shares within 1 % of the demand of the exact UE split
    assert r["gap"] >= 0.0 and r["gap_finite"]
    # the routes used have (nearly) equal cost: that is what the gap measures
    c = {e: _bpr(*PARAMS[e], flows[e]) for e in EDGES2}
    assert abs(c["e1"] - c["e2"]) / max(c.values()) < 0.02
    # shares are a probability vector at every step
    assert sum(r["shares"][OD]) == pytest.approx(1.0, abs=1e-12)


def test_gap_is_zero_iff_all_used_paths_are_shortest() -> None:
    st = A.AsgState()
    r = A.asg_step(st, EDGES2, {OD: 100.0}, {"e1": 10.0, "e2": 10.0}, 0)
    assert r["gap"] == 0.0
    # put 25 % on the worse path by hand: the tree edge e1 does not move, so by the document's dirty rule the shares stay
    s2 = r["state"]
    s2.paths[OD].append(("e2",))
    s2.shares[OD] = [0.75, 0.25]
    r2 = A.asg_step(s2, EDGES2, {OD: 100.0}, {"e1": 10.0, "e2": 30.0}, 5)
    assert r2["dirty"] == [] and r2["shares"][OD] == [0.75, 0.25]
    c1, c2 = r2["cbar"]["e1"], r2["cbar"]["e2"]
    assert (c1, c2) == (10.0, 20.0)  # eta = 0.5 smoothing of tau
    f1, f2 = 75.0, 25.0
    assert r2["gap"] == pytest.approx((f2 * (c2 - c1)) / (f1 * c1 + f2 * c2))  # = 0.2
    assert r2["gap"] == pytest.approx(0.2)


def test_dirty_origin_logic_uses_the_ten_percent_threshold() -> None:
    d = 100.0
    r = A.asg_step(A.AsgState(), EDGES2, {OD: d}, {"e1": 100.0, "e2": 200.0}, 0)
    st = r["state"]
    # +5 % on the tree edge (after smoothing eta=0.5 -> +2.5 %): origin stays clean at the next epoch
    r5 = A.asg_step(st, EDGES2, {OD: d}, {"e1": 105.0, "e2": 200.0}, 5)
    assert r5["epoch"] and r5["dirty"] == []
    # +60 % on the tree edge (smoothed +30 %): dirty
    r10 = A.asg_step(r5["state"], EDGES2, {OD: d}, {"e1": 160.0, "e2": 200.0}, 10)
    assert r10["dirty"] == ["A"]


def test_topology_event_closes_edges_restarts_theta_and_reports_blocked_flow() -> None:
    d = 1000.0
    r = A.asg_step(A.AsgState(), EDGES2, {OD: d}, {"e1": 100.0, "e2": 120.0}, 0)
    st = r["state"]
    # close e1 off-epoch: cbar = +inf, the route set gets e2, theta restarts, shares not repaired silently
    rc = A.asg_step(st, EDGES2, {OD: d}, {"e1": math.inf, "e2": 120.0}, 3, closed=["e1"], topology_event=True)
    assert rc["epoch"] and rc["cbar"]["e1"] == math.inf
    assert rc["state"].n_od[OD] == 2  # restart of the decreasing step
    paths = rc["paths"][OD]
    assert ("e2",) in paths
    sh = dict(zip(paths, rc["shares"][OD]))
    assert sh[("e1",)] == pytest.approx(0.5) and sh[("e2",)] == pytest.approx(0.5)  # n = 2 after the first update -> theta = 1/2
    assert rc["blocked_flow"] == pytest.approx(500.0) and not rc["gap_finite"]  # flow still routed over the closed edge
    # next epochs shift the flow away (geometric decay) and the blocked flow shrinks
    cur, blocked = rc, [rc["blocked_flow"]]
    for k in range(5, 40, 5):
        cur = A.asg_step(cur["state"], EDGES2, {OD: d}, {"e1": math.inf, "e2": 120.0}, k, closed=["e1"])
        blocked.append(cur["blocked_flow"])
    assert blocked == sorted(blocked, reverse=True) and blocked[0] == pytest.approx(500.0) and blocked[1] < blocked[0]
    assert all(b > 0.0 for b in blocked)  # MSA-type decay is geometric-like, never an instant repair
    # re-opening restarts the cost at tau instead of staying infinite
    ro = A.asg_step(cur["state"], EDGES2, {OD: d}, {"e1": 100.0, "e2": 120.0}, 40, topology_event=True)
    assert math.isfinite(ro["cbar"]["e1"]) and ro["cbar"]["e1"] == 100.0


def test_unreachable_destination_is_reported_not_hidden() -> None:
    edges = {"e1": ("A", "B")}
    r = A.asg_step(A.AsgState(), edges, {("A", "C"): 10.0, ("A", "B"): 5.0}, {"e1": 10.0}, 0)
    assert r["unreachable"] == [("A", "C")] and r["unrouted"] == [("A", "C")]
    assert ("A", "B") in r["paths"] and r["origin_loading"] == {"A": 5.0}


def test_k_max_eviction_moves_the_least_used_share_to_the_best_path() -> None:
    edges = {f"e{i}": ("A", "B") for i in range(4)}
    st = A.AsgState()
    cost = {f"e{i}": 100.0 + 50.0 * i for i in range(4)}
    r = A.asg_step(st, edges, {OD: 10.0}, cost, 0, k_max=2)  # only e0 is a shortest path at first
    s = r["state"]
    s.paths[OD] = [("e1",), ("e2",)]
    s.shares[OD] = [0.7, 0.3]
    r2 = A.asg_step(s, edges, {OD: 10.0}, cost, 5, topology_event=True, k_max=2)
    assert len(r2["paths"][OD]) == 2 and r2["evicted"]
    assert ("e0",) in r2["paths"][OD]
    assert sum(r2["shares"][OD]) == pytest.approx(1.0)
    assert r2["evicted"][0]["share"] == pytest.approx(0.3)  # the less used path was dropped


def test_determinism_and_tie_breaking() -> None:
    d = 6000.0
    a, fa = _loop(d, 60)
    b, fb = _loop(d, 60)
    assert fa == fb and a["gap"] == b["gap"] and a["shares"] == b["shares"]
    # equal costs: the lower edge id wins regardless of insertion order
    e_rev = {"e2": ("A", "B"), "e1": ("A", "B")}
    t = A.shortest_path_tree(e_rev, {"e1": 5.0, "e2": 5.0}, "A")
    assert t["pred"]["B"] == "e1"


def test_shortest_path_tree_on_a_small_graph_and_bad_input() -> None:
    edges = {"ab": ("A", "B"), "bc": ("B", "C"), "ac": ("A", "C"), "cd": ("C", "D")}
    t = A.shortest_path_tree(edges, {"ab": 1.0, "bc": 1.0, "ac": 3.0, "cd": 1.0}, "A")
    assert t["dist"] == {"A": 0.0, "B": 1.0, "C": 2.0, "D": 3.0} and t["pred"]["C"] == "bc"
    t2 = A.shortest_path_tree(edges, {"ab": 1.0, "bc": math.inf, "ac": 3.0, "cd": 1.0}, "A")
    assert t2["dist"]["C"] == 3.0  # an infinite edge is simply not traversable
    with pytest.raises(ValueError):
        A.shortest_path_tree(edges, {"ab": -1.0, "bc": 1.0, "ac": 3.0, "cd": 1.0}, "A")
    with pytest.raises(ValueError):
        A.shortest_path_tree({}, {}, "A")
    with pytest.raises(ValueError):
        A.shortest_path_tree({"x": ("A", "B"), 1: ("B", "C")}, {"x": 1.0, 1: 1.0}, "A")  # unsortable ids


@pytest.mark.parametrize("bad_tau", [float("nan"), -1.0])
def test_bad_inputs_fail_closed(bad_tau: float) -> None:
    with pytest.raises(ValueError):
        A.asg_step(A.AsgState(), EDGES2, {OD: 1.0}, {"e1": bad_tau, "e2": 1.0}, 0)
    with pytest.raises(ValueError):
        A.asg_step(A.AsgState(), EDGES2, {OD: 1.0}, {"e1": math.inf, "e2": 1.0}, 0)  # inf only for declared closed edges
    with pytest.raises(ValueError):
        A.asg_step(A.AsgState(), EDGES2, {OD: -5.0}, {"e1": 1.0, "e2": 1.0}, 0)
    with pytest.raises(ValueError):
        A.asg_step(A.AsgState(), EDGES2, {OD: 1.0}, {"e1": 1.0, "e2": 1.0}, 0, closed=["nope"])
    with pytest.raises(ValueError):
        A.asg_step(A.AsgState(), EDGES2, {OD: 1.0}, {"e1": 1.0, "e2": 1.0}, 0, eta=0.0)


def test_budget_stability_and_rollback_helpers() -> None:
    assert A.rollback_theta_min(0.1) == 0.05
    assert not A.gap_is_stable(2) and A.gap_is_stable(3)
    assert A.gap_within_budget(0.005) and not A.gap_within_budget(0.0051)
    with pytest.raises(ValueError):
        A.gap_within_budget(float("nan"))
    with pytest.raises(ValueError):
        A.rollback_theta_min(0.0)


def test_turning_ratios_follow_the_shares_on_a_branching_network() -> None:
    edges = {"in": ("O", "X"), "up": ("X", "D"), "dn": ("X", "D")}
    st = A.AsgState()
    cost = {"in": 10.0, "up": 20.0, "dn": 20.0}
    r = A.asg_step(st, edges, {("O", "D"): 300.0}, cost, 0)
    s = r["state"]
    s.paths[("O", "D")] = [("in", "up"), ("in", "dn")]
    s.shares[("O", "D")] = [0.25, 0.75]
    r2 = A.asg_step(s, edges, {("O", "D"): 300.0}, cost, 1)  # off-epoch: only beta refreshes
    assert not r2["epoch"]
    assert r2["beta"]["in"] == pytest.approx({"up": 0.25, "dn": 0.75})
    assert r2["beta"]["up"] == {None: 1.0} and r2["origin_loading"] == {"O": 300.0}


def test_closed_full_shift_moves_the_whole_share_off_a_closed_edge_in_one_epoch() -> None:
    d = 1000.0
    st = A.asg_step(A.AsgState(), EDGES2, {OD: d}, {"e1": 100.0, "e2": 120.0}, 0)["state"]
    lit = A.asg_step(st, EDGES2, {OD: d}, {"e1": math.inf, "e2": 120.0}, 3, closed=["e1"], topology_event=True)
    full = A.asg_step(st, EDGES2, {OD: d}, {"e1": math.inf, "e2": 120.0}, 3, closed=["e1"], topology_event=True, closed_full_shift=True)
    assert lit["blocked_flow"] == pytest.approx(500.0) and not lit["gap_finite"]  # default = literal §4.2: MSA tail stays on the closed edge
    assert full["blocked_flow"] == 0.0 and full["gap_finite"]
    sh = dict(zip(full["paths"][OD], full["shares"][OD]))
    assert sh[("e1",)] == 0.0 and sh[("e2",)] == pytest.approx(1.0) and math.fsum(full["shares"][OD]) == pytest.approx(1.0)
    assert full["beta"] and full["state"].n_od[OD] == 2  # theta restart is unchanged
    # without a closed edge the option changes nothing
    a = A.asg_step(st, EDGES2, {OD: d}, {"e1": 100.0, "e2": 120.0}, 5)
    b = A.asg_step(st, EDGES2, {OD: d}, {"e1": 100.0, "e2": 120.0}, 5, closed_full_shift=True)
    assert a["shares"] == b["shares"] and a["gap"] == b["gap"]
