"""DOC-02 section 15.4: Brandes betweenness, OD-weighted variant, pivot estimator, criticality screen (TST-UNIT-02)."""

from __future__ import annotations

import itertools
import math

import numpy as np
import pytest

import centrality as ct

TWO_TRIANGLES = [(0, 1), (1, 2), (0, 2), (2, 3), (3, 4), (4, 5), (5, 6), (4, 6)]  # DOC-02 15.4 "muc B"
CYCLE4 = [(0, 1), (1, 2), (2, 3), (3, 0)]


def _random_graph(n: int, m: int, seed: int, weighted: bool = False):
    rng = np.random.default_rng(seed)
    edges: set[tuple[int, int]] = set()
    perm = rng.permutation(n)
    for i in range(1, n):  # random spanning tree keeps it connected
        j = int(rng.integers(0, i))
        edges.add((min(perm[i], perm[j]), max(perm[i], perm[j])))
    while len(edges) < m:
        a, b = rng.choice(n, size=2, replace=False)
        edges.add((int(min(a, b)), int(max(a, b))))
    out = sorted((int(a), int(b)) for a, b in edges)
    if weighted:
        return [(a, b, float(rng.integers(1, 5))) for a, b in out]
    return out


# --------------------------------------------------------------------------- the worked examples
def test_two_triangles_raw_and_normalised_match_doc():
    g = ct.betweenness(7, TWO_TRIANGLES)
    assert g == pytest.approx([0, 0, 8, 9, 8, 0, 0], abs=1e-12)
    gn = ct.betweenness(7, TWO_TRIANGLES, normalized=True)
    assert gn == pytest.approx([0, 0, 0.5333333, 0.6, 0.5333333, 0, 0], abs=1e-6)
    assert gn == pytest.approx([x / 15.0 for x in g], abs=1e-15)  # (n-1)(n-2)/2 = 15


def test_single_source_zero_matches_doc():
    r = ct.brandes_single_source(7, TWO_TRIANGLES, 0)
    assert r["dist"] == [0, 1, 1, 2, 3, 4, 4] and r["sigma"] == [1] * 7
    assert r["delta"] == pytest.approx([6, 0, 4, 3, 2, 0, 0])  # node 2 carries the 4 targets {3,4,5,6}
    assert r["pred"][3] == [2] and r["pred"][2] == [0] and r["pred"][1] == [0]


def test_bridge_edges_separate_twelve_pairs_and_node_pair_counts():
    eb = ct.betweenness(7, TWO_TRIANGLES, edge=True)
    assert eb[(2, 3)] == pytest.approx(12.0) and eb[(3, 4)] == pytest.approx(12.0)  # 3 x 4 separated pairs
    assert eb[(0, 1)] == pytest.approx(1.0) and eb[(0, 2)] == pytest.approx(5.0)
    assert sum(eb.values()) == pytest.approx(sum(ct.betweenness_bruteforce(7, TWO_TRIANGLES)) + 21)  # edges carry every pair once more


def test_four_cycle_has_two_shortest_paths_for_opposite_pairs():
    assert ct.betweenness(4, CYCLE4) == pytest.approx([0.5] * 4)


def test_four_cycle_normalisation_is_divided_by_three():
    # raw 0.5, pairs (n-1)(n-2)/2 = 3 -> 1/6; the "0.5" quoted in the doc is the raw value
    assert ct.betweenness(4, CYCLE4, normalized=True) == pytest.approx([0.5 / 3.0] * 4)


def test_path_and_star_closed_forms():
    path = [(i, i + 1) for i in range(5)]  # n = 6: g(i) = i (n - 1 - i)
    assert ct.betweenness(6, path) == pytest.approx([i * (5 - i) for i in range(6)])
    star = [(0, i) for i in range(1, 8)]  # hub on every leaf pair: C(7,2)
    g = ct.betweenness(8, star)
    assert g[0] == pytest.approx(21.0) and g[1:] == pytest.approx([0.0] * 7)
    assert ct.betweenness(8, star, normalized=True)[0] == pytest.approx(1.0)  # the hub attains the maximum


def test_directed_path():
    g = ct.betweenness(3, [(0, 1), (1, 2)], directed=True)
    assert g == pytest.approx([0, 1, 0])


# --------------------------------------------------------------------------- exactness against exhaustive counting
def test_brandes_equals_enumeration_on_doc_examples():
    for n, e in ((7, TWO_TRIANGLES), (4, CYCLE4)):
        assert max(abs(a - b) for a, b in zip(ct.betweenness(n, e), ct.betweenness_bruteforce(n, e))) <= 1e-12


@pytest.mark.parametrize("seed", range(6))
def test_brandes_equals_bruteforce_random_graphs(seed):
    n, e = 14, _random_graph(14, 24, seed)
    a, b = ct.betweenness(n, e), ct.betweenness_bruteforce(n, e)  # explicit path enumeration
    assert max(abs(x - y) for x, y in zip(a, b)) <= 1e-12


def test_brandes_equals_counting_identity_40_nodes_70_edges():
    n, e = 40, _random_graph(40, 70, 3)
    a = ct.betweenness(n, e)
    assert max(abs(x - y) for x, y in zip(a, ct.betweenness_bruteforce(n, e, enumerate_paths=False))) <= 1e-12


@pytest.mark.parametrize("seed", range(4))
def test_weighted_brandes_equals_bruteforce(seed):
    n, e = 12, _random_graph(12, 20, seed, weighted=True)  # integer lengths 1..4 -> many ties
    a = ct.betweenness(n, e, weighted=True)
    b = ct.betweenness_bruteforce(n, e, weighted=True)
    assert max(abs(x - y) for x, y in zip(a, b)) <= 1e-12


def test_weighted_ties_are_detected_with_float_lengths():
    # 0-1-2 has length 0.1 + 0.2 and the direct edge 0-2 has length 0.3: a tie to 1 ulp
    g = ct.betweenness(3, [(0, 1, 0.1), (1, 2, 0.2), (0, 2, 0.3)], weighted=True)
    assert g == pytest.approx([0.0, 0.5, 0.0])
    # a clear gap is not a tie
    assert ct.betweenness(3, [(0, 1, 0.1), (1, 2, 0.2), (0, 2, 0.31)], weighted=True) == pytest.approx([0.0, 1.0, 0.0])


def test_disconnected_graph_counts_only_reachable_pairs():
    e = [(0, 1), (1, 2), (3, 4), (4, 5)]
    assert ct.betweenness(6, e) == pytest.approx([0, 1, 0, 0, 1, 0])
    assert max(abs(x - y) for x, y in zip(ct.betweenness(6, e), ct.betweenness_bruteforce(6, e))) <= 1e-12


# --------------------------------------------------------------------------- OD-weighted variant (muc J)
def _sym_demand(n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    d = rng.uniform(0.0, 3.0, size=(n, n))
    d = (d + d.T) / 2.0
    np.fill_diagonal(d, 0.0)
    return d


def test_unit_demand_reproduces_standard_brandes():
    n, e = 7, TWO_TRIANGLES
    ones = np.ones((n, n)) - np.eye(n)
    assert ct.betweenness(n, e, demand=ones) == pytest.approx(ct.betweenness(n, e), abs=1e-12)


def test_od_weighted_equals_bruteforce_on_7_nodes():
    d = _sym_demand(7, 1)
    a = ct.betweenness(7, TWO_TRIANGLES, demand=d)
    b = ct.betweenness_bruteforce(7, TWO_TRIANGLES, demand=d)
    assert max(abs(x - y) for x, y in zip(a, b)) <= 1e-12


def test_od_weighted_equals_bruteforce_on_40_nodes_70_edges():
    n, e = 40, _random_graph(40, 70, 5)
    d = _sym_demand(n, 2)
    a = ct.betweenness(n, e, demand=d)
    b = ct.betweenness_bruteforce(n, e, demand=d, enumerate_paths=False)
    assert max(abs(x - y) for x, y in zip(a, b)) <= 1e-10  # doc: 3.6e-14


def test_od_demand_validation():
    with pytest.raises(ValueError):
        ct.betweenness(3, [(0, 1), (1, 2)], demand=np.array([[0, 1, 0], [2, 0, 0], [0, 0, 0.0]]))  # asymmetric, undirected
    with pytest.raises(ValueError):
        ct.betweenness(3, [(0, 1), (1, 2)], demand=-np.ones((3, 3)))
    with pytest.raises(ValueError):
        ct.betweenness(3, [(0, 1), (1, 2)], demand=np.ones((2, 2)))
    # a directed graph accepts an asymmetric matrix: only the pair (0,2) carries demand 5 -> node 1 gets 5
    g = ct.betweenness(3, [(0, 1), (1, 2)], directed=True, demand=np.array([[0, 0, 5.0], [0, 0, 0], [0, 0, 0]]))
    assert g == pytest.approx([0, 5.0, 0])


# --------------------------------------------------------------------------- pivots and cost
def test_pivot_estimator_with_all_sources_is_exact():
    n, e = 7, TWO_TRIANGLES
    assert ct.betweenness_pivot_estimate(n, e, list(range(n))) == pytest.approx(ct.betweenness(n, e), abs=1e-12)


def test_pivot_estimator_is_unbiased_over_all_pivot_sets():
    n, e, k = 7, TWO_TRIANGLES, 3
    subsets = list(itertools.combinations(range(n), k))
    mean = np.mean([ct.betweenness_pivot_estimate(n, e, s) for s in subsets], axis=0)
    assert mean == pytest.approx(ct.betweenness(n, e), abs=1e-12)  # exact unbiasedness: average over the 35 subsets


def test_pivot_estimator_variance_shrinks_with_k():
    n, e = 40, _random_graph(40, 70, 9)
    exact = np.array(ct.betweenness(n, e))
    err = {}
    for k in (4, 20):
        errs = []
        for rep in range(25):
            piv = ct.choose_pivots(n, k, rep)
            errs.append(np.linalg.norm(np.array(ct.betweenness_pivot_estimate(n, e, piv)) - exact))
        err[k] = float(np.mean(errs))
    assert err[20] < 0.6 * err[4]


def test_choose_pivots_is_deterministic_distinct_and_validated():
    a, b = ct.choose_pivots(100, 10, 7), ct.choose_pivots(100, 10, 7)
    assert a == b and len(set(a)) == 10 and a == sorted(a) and ct.choose_pivots(100, 10, 8) != a
    with pytest.raises(ValueError):
        ct.choose_pivots(5, 6, 0)
    with pytest.raises(ValueError):
        ct.betweenness_pivot_estimate(7, TWO_TRIANGLES, [1, 1])


def test_cost_table_matches_doc():
    rows = {k: ct.brandes_cost(40_000, 100_000, k) for k in (64, 256, 1024)}
    assert ct.brandes_cost(40_000, 100_000)["exact"] == pytest.approx(4.0e9)
    assert [rows[k]["sampled"] for k in rows] == pytest.approx([6.4e6, 2.56e7, 1.024e8])
    assert [rows[k]["speedup"] for k in rows] == pytest.approx([625.0, 156.25, 39.0625])
    assert ct.brandes_cost(100, 300, weighted=True)["exact"] > ct.brandes_cost(100, 300)["exact"]


# --------------------------------------------------------------------------- input validation
@pytest.mark.parametrize(
    "n,edges",
    [(0, []), (3, [(0, 3)]), (3, [(1, 1)]), (3, [(0, 1), (1, 0)]), (3, [(0, 1, -1.0)]), (3, [(0,)]), (3, [(0, 1, float("inf"))])],
)
def test_invalid_graphs_rejected(n, edges):
    with pytest.raises(ValueError):
        ct.betweenness(n, edges, weighted=True)


def test_normalisation_needs_three_nodes():
    with pytest.raises(ValueError):
        ct.betweenness(2, [(0, 1)], normalized=True)


# --------------------------------------------------------------------------- criticality screen
def _toy_model(v: int, rng: np.random.Generator) -> float:
    alpha = rng.uniform(0.0, 0.5)  # an uncertain tolerance parameter
    return min(1.0, (v + 1) * 0.05 * (1.0 - alpha) + rng.normal(0.0, 0.01))


def test_criticality_screen_candidates_ranking_and_ci():
    g = [0, 0, 8, 9, 8, 0, 0]
    ratio = [0.1, 0.2, 0.3, 0.4, 0.5, 0.95, 0.9]  # heavy load with zero betweenness must not be missed
    out = ct.criticality_screen(g, _toy_model, K=2, N=50, seed=11, load_ratio=ratio)
    assert out["candidates"] == [2, 3, 5, 6] and out["cost_cascade_runs"] == 4 * 50  # {3,2} union {5,6}
    cs = [r["CS"] for r in out["ranking"]]
    assert cs == sorted(cs, reverse=True) and out["role_required"] == "ROLE-PLANNER" and "U" in out["note"]
    for r in out["ranking"]:
        assert r["ci"][0] == pytest.approx(r["CS"] - 1.96 * r["SE"]) and r["ci"][1] == pytest.approx(r["CS"] + 1.96 * r["SE"])
        losses = np.array([_toy_model(r["node"], np.random.default_rng(ct.stream_seed(11, "crit", r["node"], k))) for k in range(1, 51)])
        assert r["CS"] == pytest.approx(losses.mean()) and r["SE"] == pytest.approx(losses.std(ddof=1) / math.sqrt(50))
    assert out["ranking"][0]["node"] == 6  # largest (v + 1) among the candidates


def test_criticality_screen_is_bit_repeatable_and_streams_are_independent():
    g = [3, 1, 2, 0]
    a = ct.criticality_screen(g, _toy_model, K=2, N=20, seed=5)
    b = ct.criticality_screen(g, _toy_model, K=2, N=20, seed=5)
    assert a == b  # INV-13: bit-for-bit
    c = ct.criticality_screen(g, _toy_model, K=3, N=20, seed=5)  # one more candidate
    by_node = {r["node"]: r for r in c["ranking"]}
    for r in a["ranking"]:
        assert by_node[r["node"]]["CS"] == r["CS"] and by_node[r["node"]]["SE"] == r["SE"]  # adding a candidate shifts nobody
    assert ct.criticality_screen(g, _toy_model, K=2, N=20, seed=6) != a


def test_criticality_screen_validation_and_ties():
    with pytest.raises(ValueError):
        ct.criticality_screen([1, 2], _toy_model, K=3, N=10, seed=0)
    with pytest.raises(ValueError):
        ct.criticality_screen([1, 2], _toy_model, K=1, N=1, seed=0)
    with pytest.raises(ValueError):
        ct.criticality_screen([1, 2], _toy_model, K=1, N=5, seed=0, load_ratio=[1.0])
    with pytest.raises(ValueError):
        ct.criticality_screen([1, 2], lambda v, rng: float("nan"), K=1, N=5, seed=0)
    out = ct.criticality_screen([5, 5, 5], lambda v, rng: 0.25 + 0.0 * rng.random(), K=3, N=3, seed=0)
    assert [r["node"] for r in out["ranking"]] == [0, 1, 2]  # equal scores -> smaller node first
