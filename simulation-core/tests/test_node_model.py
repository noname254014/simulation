"""DOC-02 §3.4: junction model worked examples (labels C), control rules and path-to-turning."""

from __future__ import annotations

import math
import random

import pytest

import node_model as nm
import signals
import simulator as sim


# --------------------------------------------------------------------------------------------- §3.4.1 table
def test_doc_table_merge_cases() -> None:
    one = [[1.0], [1.0]]
    r = nm.node_flows([2.0, 2.0], [2.5], one, [0.5, 0.5])
    assert r["y_in"] == pytest.approx([1.25, 1.25])
    r = nm.node_flows([2.0, 2.0], [2.5], one, [0.7, 0.3])  # p1 = 0.7
    assert r["y_in"] == pytest.approx([1.75, 0.75])
    r = nm.node_flows([0.6, 2.0], [2.5], one, [0.5, 0.5])
    assert r["y_in"] == pytest.approx([0.6, 1.9])


def test_doc_table_diverge_fifo_blocks_the_whole_incoming_edge() -> None:
    r = nm.node_flows([2.5], [2.0, 0.6], [[0.7, 0.3]], [1.0])
    assert r["y_in"][0] == pytest.approx(2.0)
    assert r["out_flow"] == pytest.approx([1.4, 0.6])
    assert r["phi"][0] == pytest.approx(0.8)  # min{1, 0.6/0.75}


def test_doc_table_two_in_two_out() -> None:
    r = nm.node_flows([2.5, 2.0], [1.5, 2.0], [[0.6, 0.4], [0.3, 0.7]], [0.5, 0.5])
    assert r["y_in"] == pytest.approx([1.5, 1.4286], abs=5e-5)
    assert r["out_flow"] == pytest.approx([1.3286, 1.6], abs=5e-5)
    assert r["spare"][0] == pytest.approx(0.1714, abs=5e-5)  # FIFO leaves capacity unused


# ---------------------------------------------------------------------------------------------- properties
def test_median_formula_equals_waterfill_for_one_outgoing_edge() -> None:
    rng = random.Random(7)
    for _ in range(300):
        s1, s2 = rng.uniform(0, 3), rng.uniform(0, 3)
        r = rng.uniform(0.1, 4)
        p1 = rng.uniform(0.05, 0.95)
        y_med = nm.merge_median(s1, s2, r, p1)
        y_wf = nm.node_flows([s1, s2], [r], [[1.0], [1.0]], [p1, 1 - p1])["y_in"]
        assert y_med == pytest.approx(y_wf, abs=1e-12)
        assert sum(y_med) <= r + 1e-12


def test_node_flows_match_the_production_simulator_routine() -> None:
    rng = random.Random(11)
    for _ in range(200):
        n_in, n_out = rng.randint(1, 4), rng.randint(1, 4)
        S = [rng.uniform(0, 3) for _ in range(n_in)]
        R = [rng.uniform(0, 3) for _ in range(n_out)]
        beta = []
        for _ in range(n_in):
            w = [rng.random() for _ in range(n_out)]
            t = sum(w)
            beta.append([x / t for x in w])
        P = [rng.uniform(0.2, 2) for _ in range(n_in)]
        a = nm.node_flows(S, R, beta, P)
        inc, mov = sim._node_flows(S, R, beta, P)
        assert a["y_in"] == pytest.approx(inc, abs=1e-12)
        for ra, rb in zip(a["y_move"], mov):
            assert ra == pytest.approx(rb, abs=1e-12)
        # feasibility: y_i <= S_i, arrivals <= R_j
        assert all(y <= s + 1e-12 for y, s in zip(a["y_in"], S))
        assert all(o <= r + 1e-12 for o, r in zip(a["out_flow"], R))


def test_waterfill_is_weighted_max_min_and_terminates() -> None:
    a = nm.waterfill([1.0, 5.0, 5.0], [1.0, 1.0, 3.0], 6.0)
    assert sum(a) == pytest.approx(6.0)
    assert a[0] == pytest.approx(1.0)  # the small ceiling saturates first
    assert a[1] / a[2] == pytest.approx(1.0 / 3.0)  # the rest is shared by weight
    assert nm.waterfill([1.0, 1.0], [1.0, 1.0], 10.0) == [1.0, 1.0]  # total above the ceilings
    assert nm.waterfill([0.0, 2.0], [1.0, 1.0], 1.5) == pytest.approx([0.0, 1.5])


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1.0])
def test_inputs_fail_closed(bad: float) -> None:
    with pytest.raises(ValueError):
        nm.node_flows([bad], [1.0], [[1.0]], [1.0])
    with pytest.raises(ValueError):
        nm.waterfill([1.0], [1.0], bad)


def test_bad_rows_and_weights_are_rejected() -> None:
    with pytest.raises(ValueError):
        nm.node_flows([1.0], [1.0, 1.0], [[0.7, 0.7]], [1.0])
    with pytest.raises(ValueError):
        nm.node_flows([1.0], [1.0], [[1.0]], [0.0])
    with pytest.raises(ValueError):
        nm.merge_median(1.0, 1.0, 1.0, 1.0)
    with pytest.raises(ValueError):
        nm.waterfill([1.0], [1.0, 2.0], 1.0)


def test_sink_column_with_infinite_receiving_never_blocks() -> None:
    r = nm.node_flows([1.5], [math.inf, 0.0], [[1.0, 0.0]], [1.0])
    assert r["y_in"] == [1.5] and r["out_flow"][0] == pytest.approx(1.5)


# ------------------------------------------------------------------------------------------------ §3.4.2
def test_control_rules_and_the_explicit_green_example() -> None:
    assert nm.apply_control(1800.0, "none") == 1800.0
    assert nm.apply_control(1000.0, "stop", kappa_stop=0.5) == 500.0
    g = nm.signal_gamma_average(27.0, 90.0)
    assert g == pytest.approx(0.3)
    assert nm.apply_control(1800.0, "signal", gamma=g) == pytest.approx(540.0)  # doc: 540 PCU/h/lane
    # C = 90 s, g = 27 s: the sub-step [25, 30) overlaps the green [0, 27) by 2 s -> gamma = 0.40
    assert nm.signal_gamma_explicit([(0.0, 27.0)], 25.0, 5.0) == pytest.approx(0.4)
    # agrees with the production-side helper and conserves g/C over a cycle
    ours = [nm.signal_gamma_explicit([(0.0, 27.0)], 5.0 * k, 5.0) for k in range(18)]
    theirs = signals.green_fractions(90.0, 27.0, n_steps=18, dt_s=5.0)
    assert ours == pytest.approx(theirs)
    assert sum(ours) * 5.0 == pytest.approx(27.0)


def test_priority_weights_and_control_validation() -> None:
    assert nm.priority_weights([2.0, 1.0], [1500.0, 900.0]) == [3000.0, 900.0]
    with pytest.raises(ValueError):
        nm.apply_control(1.0, "roundabout")
    with pytest.raises(ValueError):
        nm.apply_control(1.0, "signal")
    with pytest.raises(ValueError):
        nm.apply_control(1.0, "stop", kappa_stop=1.5)
    with pytest.raises(ValueError):
        nm.signal_gamma_explicit([(0.0, 10.0), (5.0, 12.0)], 0.0, 5.0)


# ------------------------------------------------------------------------------------------------ §3.4.3
def test_path_to_turning_ratios_and_sink() -> None:
    # route A: e1 -> e2 -> e4 (60), route B: e1 -> e3 -> e4 (40), route C: e3 -> e4 (20)
    flows = [(["e1", "e2", "e4"], 60.0), (["e1", "e3", "e4"], 40.0), (["e3", "e4"], 20.0)]
    out = nm.path_to_turning(flows)
    b = out["beta"]
    assert b["e1"] == pytest.approx({"e2": 0.6, "e3": 0.4})
    assert b["e3"] == pytest.approx({"e4": 1.0})
    assert b["e4"] == pytest.approx({None: 1.0})  # all flow ends at e4
    assert out["through"]["e3"] == pytest.approx(60.0)
    for a_, row in b.items():
        assert sum(row.values()) == pytest.approx(1.0), a_


def test_path_to_turning_with_trips_ending_mid_network() -> None:
    out = nm.path_to_turning([(["a", "b"], 30.0), (["a"], 10.0)])
    assert out["beta"]["a"] == pytest.approx({"b": 0.75, None: 0.25})


def test_zero_flow_edges_use_the_capacity_default_or_are_reported() -> None:
    flows = [(["a", "b"], 0.0)]
    rep = nm.path_to_turning(flows)
    assert sorted(rep["no_flow"]) == ["a", "b"] and rep["beta"] == {}
    d = nm.path_to_turning(flows, default_split={"a": {"b": 1.0, "c": 3.0}})
    assert d["beta"]["a"] == pytest.approx({"b": 0.25, "c": 0.75})
    assert d["no_flow"] == ["b"]


def test_repeated_edge_routes_and_empty_routes_are_rejected() -> None:
    with pytest.raises(ValueError):
        nm.path_to_turning([(["a", "b", "a"], 1.0)])
    with pytest.raises(ValueError):
        nm.path_to_turning([([], 1.0)])
    with pytest.raises(ValueError):
        nm.path_to_turning([(["a"], -1.0)])


def test_turning_from_shares_and_origin_loading() -> None:
    od = {("o", "d1"): 100.0, ("o", "d2"): 50.0}
    paths = {("o", "d1"): [["e1", "e2"], ["e1", "e3"]], ("o", "d2"): [["e1", "e3"]]}
    shares = {("o", "d1"): [0.7, 0.3], ("o", "d2"): [1.0]}
    out = nm.turning_from_shares(od, paths, shares)
    assert out["origin_loading"] == {"o": 150.0}  # D_o = sum_d d_od
    assert out["beta"]["e1"] == pytest.approx({"e2": 70.0 / 150.0, "e3": 80.0 / 150.0})
    with pytest.raises(ValueError):
        nm.turning_from_shares(od, paths, {**shares, ("o", "d1"): [0.7, 0.4]})
    with pytest.raises(ValueError):
        nm.turning_from_shares(od, {("o", "d1"): paths[("o", "d1")]}, shares)


def test_turning_rows_from_ptt_are_valid_node_inputs() -> None:
    out = nm.path_to_turning([(["in", "x"], 30.0), (["in", "y"], 10.0)])
    row = out["beta"]["in"]
    res = nm.node_flows([1.0], [10.0, 10.0], [[row["x"], row["y"]]], [1.0])
    assert res["out_flow"] == pytest.approx([0.75, 0.25])
