"""DOC-02 sections 15.5, 15.6, 15.8: percolation, k-core, SIR on networks (TST-CONV-04, TST-UNIT-02)."""

from __future__ import annotations

import math

import numpy as np
import pytest

import centrality as ct
import percolation as pc


# --------------------------------------------------------------------------- 15.5 closed forms
@pytest.mark.parametrize("kappa,fc", [(3, 0.5), (4, 2 / 3), (5, 0.75), (20, 18 / 19)])
def test_critical_fraction_table(kappa, fc):
    assert pc.critical_removal_fraction(kappa) == pytest.approx(fc, abs=1e-4)
    assert pc.molloy_reed(kappa)


def test_poisson_row_and_poisson_moments():
    for z in (2.0, 4.0, 7.5):
        m = pc.degree_moments(pc.poisson_pmf(z))
        assert m["k1"] == pytest.approx(z) and m["kappa"] == pytest.approx(z + 1.0, rel=1e-12)
        assert pc.critical_removal_fraction(m["kappa"]) == pytest.approx(pc.poisson_critical_fraction(z))
        assert pc.poisson_critical_fraction(z) == pytest.approx(1.0 - 1.0 / z)


@pytest.mark.parametrize(
    "gamma,K,kappa,fc",
    [
        (2.5, 10**2, 12.45, 0.9127),
        (2.5, 10**3, 39.25, 0.9739),
        (2.5, 10**4, 124.06, 0.9919),
        (2.5, 10**5, 392.26, 0.9974),
        (3.5, 10**2, 4.15, 0.6821),
        (3.5, 10**5, 4.70, 0.7300),
    ],
)
def test_power_law_rows_of_the_table(gamma, K, kappa, fc):
    m = pc.degree_moments(pc.powerlaw_pmf(gamma, 2, K))
    assert m["kappa"] == pytest.approx(kappa, abs=6e-3, rel=2e-4)
    assert pc.critical_removal_fraction(m["kappa"]) == pytest.approx(fc, abs=1.5e-4)


def test_power_law_with_gamma_below_three_tends_to_one():
    fcs = [pc.critical_removal_fraction(pc.degree_moments(pc.powerlaw_pmf(2.5, 2, K))["kappa"]) for K in (10**2, 10**3, 10**4, 10**5)]
    assert fcs == sorted(fcs) and fcs[-1] > 0.997  # kappa diverges with the largest degree -> f_c -> 1


def test_no_critical_fraction_without_a_giant_component():
    for kappa in (2.0, 1.5):
        assert not pc.molloy_reed(kappa)
        with pytest.raises(ValueError):
            pc.critical_removal_fraction(kappa)
    with pytest.raises(ValueError):
        pc.poisson_critical_fraction(1.0)


def test_degree_moment_validation():
    with pytest.raises(ValueError):
        pc.degree_moments([0.5, 0.2])  # does not sum to 1
    with pytest.raises(ValueError):
        pc.degree_moments([1.0])  # zero mean degree
    with pytest.raises(ValueError):
        pc.powerlaw_pmf(2.5, 0, 10)
    assert pc.degree_moments_from_degrees([1, 2, 3, 4])["k1"] == pytest.approx(2.5)


def test_er_theory_table_and_threshold():
    assert [pc.er_giant_fraction(4.0, f) for f in (0.5, 0.6, 0.7)] == pytest.approx([0.3984, 0.2568, 0.0941], abs=5e-5)
    assert pc.er_giant_fraction(4.0, 0.75) == 0.0 and pc.er_giant_fraction(4.0, 0.8) == 0.0  # at and above f_c = 1 - 1/z
    s = pc.er_giant_fraction(4.0, 0.0)
    assert s == pytest.approx(1.0 - math.exp(-4.0 * s), abs=1e-12)  # fixed point
    xs = [pc.er_giant_fraction(4.0, f) for f in np.linspace(0, 0.74, 12)]
    assert xs == sorted(xs, reverse=True)
    with pytest.raises(ValueError):
        pc.er_giant_fraction(4.0, 1.2)


# --------------------------------------------------------------------------- 15.5 simulations (muc C)
@pytest.mark.parametrize("f", [0.5, 0.6])
def test_er_site_removal_simulation_matches_theory(f):
    sim = pc.er_site_removal_simulation(30_000, 4.0, f, reps=6, seed=3)
    assert abs(sim["mean"] - sim["theory"]) <= max(3.0 * sim["se"], 0.008)  # doc: 0.3973 vs 0.3984, 0.2553 vs 0.2568


def test_er_simulation_vanishes_above_the_threshold():
    assert pc.er_site_removal_simulation(30_000, 4.0, 0.85, reps=3, seed=1)["mean"] < 0.01  # doc: 0.0006 at f = 0.8


def test_er_simulation_is_deterministic():
    a = pc.er_site_removal_simulation(2000, 4.0, 0.3, reps=3, seed=9)
    b = pc.er_site_removal_simulation(2000, 4.0, 0.3, reps=3, seed=9)
    assert np.array_equal(a["runs"], b["runs"])


def test_square_lattice_site_percolation_and_the_tree_error():
    L, reps = 96, 60
    low = pc.spanning_probability(L, 0.55, reps, 1)["P"]
    mid = pc.spanning_probability(L, 0.60, reps, 1)["P"]
    high = pc.spanning_probability(L, 0.63, reps, 1)["P"]
    assert low < 0.1 and 0.45 < mid < 0.9 and high > 0.9  # doc (L = 128): 0.000 / 0.695 / 0.995
    # the doc's own table interpolates to p = 0.5930, i.e. f_c = 0.407, 64 % below the tree-like value 2/3
    ps = [0.55, 0.57, 0.58, 0.59, 0.60, 0.61, 0.63]
    probs = [0.000, 0.065, 0.182, 0.415, 0.695, 0.868, 0.995]
    p50 = pc.interpolate_level(ps, probs)
    assert p50 == pytest.approx(0.5930, abs=5e-4) and 1.0 - p50 == pytest.approx(0.407, abs=5e-4)
    assert pc.tree_overestimate(2.0 / 3.0, 1.0 - p50) == pytest.approx(0.64, abs=0.01)
    assert pc.interpolate_level([0, 1], [0.0, 1.0], 0.25) == pytest.approx(0.25)
    with pytest.raises(ValueError):
        pc.interpolate_level([0, 1], [0.0, 0.2])


def test_grid_spans_extremes_and_validation():
    rng = np.random.default_rng(0)
    assert pc.grid_spans(20, 1.0, rng) and not pc.grid_spans(20, 0.0, rng)
    with pytest.raises(ValueError):
        pc.grid_spans(1, 0.5, rng)


# --------------------------------------------------------------------------- PERCOLATION_SCAN
def _ba_graph(n: int, m: int, seed: int) -> list[tuple[int, int]]:
    rng = np.random.default_rng(seed)
    edges: set[tuple[int, int]] = {(i, j) for i in range(m + 1) for j in range(i)}
    targets = [v for e in edges for v in e]
    for v in range(m + 1, n):
        chosen: set[int] = set()
        while len(chosen) < m:
            chosen.add(int(targets[int(rng.integers(0, len(targets)))]))
        for u in chosen:
            edges.add((u, v))
            targets += [u, v]
    return sorted((min(a, b), max(a, b)) for a, b in edges)


def test_scan_zero_removal_is_the_graph_itself():
    edges = [(0, 1), (1, 2), (3, 4)]  # components 3, 2
    out = pc.percolation_scan(5, edges, "random", [0.0], R=2, seed=0)[0.0]
    assert out["removed"] == 0 and out["S_mean"] == pytest.approx(3 / 5)
    assert out["KPI08_mean"] == pytest.approx((3 + 1) / 10)  # connected pairs C(3,2) + C(2,2) over C(5,2)


def test_scan_targeted_removal_and_od_pairs():
    path = [(0, 1), (1, 2), (2, 3), (3, 4)]
    out = pc.percolation_scan(5, path, "betweenness_targeted", [0.2], R=3, seed=0, score=[0, 0, 1, 0, 0], od_pairs=[(0, 1), (0, 4), (3, 4), (2, 3)])[0.2]
    assert out["removed"] == 1 and out["S_mean"] == pytest.approx(2 / 5)
    assert out["KPI08_mean"] == pytest.approx(2 / 4)  # (0,1) and (3,4) survive; (0,4) is cut; (2,3) has a removed endpoint


def test_scan_crn_pairs_strategies_through_the_same_random_numbers():
    edges = _ba_graph(60, 2, 0)
    grid = [0.1, 0.3]
    rnd = pc.percolation_scan(60, edges, "random", grid, R=5, seed=4)
    tie = pc.percolation_scan(60, edges, "flood_prone_first", grid, R=5, seed=4, score=[1.0] * 60)  # all scores tied
    for f in grid:  # ties are broken by the shared stream, so the removal sets (and S) coincide run by run
        assert tie[f]["S_runs"] == rnd[f]["S_runs"] and tie[f]["KPI08_runs"] == rnd[f]["KPI08_runs"]
    own = pc.percolation_scan(60, edges, "random", grid, R=5, seed=4, crn=False)
    assert own[0.3]["S_runs"] != rnd[0.3]["S_runs"]  # strategy-keyed streams differ from the shared ones


def test_scan_is_deterministic_and_has_valid_intervals():
    edges = _ba_graph(80, 2, 1)
    a = pc.percolation_scan(80, edges, "random", [0.2, 0.4], R=6, seed=2)
    b = pc.percolation_scan(80, edges, "random", [0.2, 0.4], R=6, seed=2)
    assert a == b
    for f in (0.2, 0.4):
        lo, hi = a[f]["S_ci"]
        assert lo <= a[f]["S_mean"] <= hi and 0.0 <= a[f]["KPI08_mean"] <= 1.0
    assert a[0.4]["S_mean"] < a[0.2]["S_mean"]


def test_betweenness_targeted_attack_is_worse_than_random_failure_on_a_hub_network():
    n = 300
    edges = _ba_graph(n, 1, 5)  # preferential-attachment tree: hubs hold it together
    g = ct.betweenness(n, edges)
    grid = [0.05]
    rnd = pc.percolation_scan(n, edges, "random", grid, R=10, seed=1)[0.05]["S_mean"]
    tgt = pc.percolation_scan(n, edges, "betweenness_targeted", grid, R=10, seed=1, score=g)[0.05]["S_mean"]
    assert tgt < 0.5 * rnd  # robust to random failure, fragile to attack on the hubs (T; Albert-Jeong-Barabasi)


def test_scan_validation():
    e = [(0, 1), (1, 2)]
    with pytest.raises(ValueError):
        pc.percolation_scan(3, e, "nonsense", [0.1], 2, 0)
    with pytest.raises(ValueError):
        pc.percolation_scan(3, e, "betweenness_targeted", [0.1], 2, 0)  # no score
    with pytest.raises(ValueError):
        pc.percolation_scan(3, e, "random", [1.5], 2, 0)
    with pytest.raises(ValueError):
        pc.percolation_scan(3, e, "random", [0.1], 0, 0)


# --------------------------------------------------------------------------- 15.6 k-core
DOC_CORE_EDGES = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3), (3, 4), (4, 5), (5, 6), (4, 6), (6, 7), (0, 8)]


def test_core_numbers_example_d():
    assert pc.core_numbers(9, DOC_CORE_EDGES) == [3, 3, 3, 3, 2, 2, 2, 1, 1]
    assert pc.core_numbers(9, DOC_CORE_EDGES, removed=[0]) == [None, 2, 2, 2, 2, 2, 2, 1, 0]


def test_removing_one_node_collapses_the_three_core():
    out = pc.core_collapse(9, DOC_CORE_EDGES, 3, [0])
    assert out["before"] == 4 and out["after"] == 0 and out["vanished"] and out["removed_fraction"] == pytest.approx(1 / 9, abs=1e-3)  # 11.1 %
    assert pc.k_core_nodes(9, DOC_CORE_EDGES, 3) == [0, 1, 2, 3] and pc.k_core_nodes(9, DOC_CORE_EDGES, 2) == list(range(7))


def _naive_core_numbers(n, edges):
    adj = {v: set() for v in range(n)}
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    core = [0] * n
    for k in range(1, n + 1):
        alive = set(range(n))
        changed = True
        while changed:
            changed = False
            for v in list(alive):
                if len(adj[v] & alive) < k:
                    alive.discard(v)
                    changed = True
        for v in alive:
            core[v] = k
        if not alive:
            break
    return core


@pytest.mark.parametrize("seed", range(5))
def test_core_numbers_match_naive_peeling_on_random_graphs(seed):
    rng = np.random.default_rng(seed)
    n = 40
    edges = set()
    while len(edges) < 90:
        a, b = rng.choice(n, size=2, replace=False)
        edges.add((int(min(a, b)), int(max(a, b))))
    edges = sorted(edges)
    assert pc.core_numbers(n, edges) == _naive_core_numbers(n, edges)


def test_core_numbers_special_graphs_and_planar_bound():
    k5 = [(i, j) for i in range(5) for j in range(i)]
    assert pc.core_numbers(5, [(j, i) for (i, j) in k5]) == [4] * 5
    assert pc.core_numbers(4, [(0, 1), (1, 2), (2, 3)]) == [1, 1, 1, 1] and pc.core_numbers(3, []) == [0, 0, 0]
    n = 10  # a street grid (planar): the degeneracy is far below the planar bound 5
    grid = [(r * n + c, r * n + c + 1) for r in range(n) for c in range(n - 1)] + [(r * n + c, (r + 1) * n + c) for r in range(n - 1) for c in range(n)]
    cores = pc.core_numbers(n * n, grid)
    assert max(cores) == 2 <= 5
    assert pc.core_numbers(2, [(0, 1)], removed=[0, 1]) == [None, None]


def test_core_numbers_validation():
    for edges in ([(0, 0)], [(0, 1), (1, 0)], [(0, 5)]):
        with pytest.raises(ValueError):
            pc.core_numbers(3, edges)
    with pytest.raises(ValueError):
        pc.core_numbers(3, [(0, 1)], removed=[7])
    with pytest.raises(ValueError):
        pc.k_core_nodes(3, [(0, 1)], -1)


# --------------------------------------------------------------------------- 15.8 SIR on networks
def test_threshold_table():
    mp = pc.degree_moments(pc.poisson_pmf(4.0))
    t = pc.epidemic_threshold(mp["k1"], mp["k2"])
    assert (mp["k1"], mp["k2"]) == pytest.approx((4.0, 20.0)) and t["T_c"] == pytest.approx(0.25) and t["beta_over_gamma_c"] == pytest.approx(1 / 3, abs=1e-4)
    m = pc.degree_moments(pc.powerlaw_pmf(2.5, 2, 1000))
    tp = pc.epidemic_threshold(m["k1"], m["k2"])
    assert (m["k1"], m["k2"]) == pytest.approx((4.537, 178.1), abs=0.01, rel=1e-3)
    assert tp["T_c"] == pytest.approx(0.0261, abs=5e-5) and tp["beta_over_gamma_c"] == pytest.approx(0.0268, abs=5e-5)
    assert t["T_c"] / tp["T_c"] == pytest.approx(9.6, abs=0.1)  # hubs lower the threshold by nearly a factor of 10


def test_transmissibility_and_r0():
    assert pc.transmissibility_exponential(1.0, 1.0) == pytest.approx(0.5) and pc.transmissibility_exponential(0.0, 2.0) == 0.0
    rng = np.random.default_rng(0)
    tau = rng.exponential(1.0 / 2.0, size=400_000)  # gamma = 2, contact rate r = 1  ->  T = 1/3
    assert pc.transmissibility_from_period(1.0, tau) == pytest.approx(pc.transmissibility_exponential(1.0, 2.0), abs=2e-3)
    assert pc.basic_reproduction_number(0.25, 4.0, 20.0) == pytest.approx(1.0)  # R0 = 1 exactly at the threshold
    assert pc.basic_reproduction_number(0.5, 4.0, 20.0) == pytest.approx(2.0)
    with pytest.raises(ValueError):
        pc.transmissibility_exponential(1.0, 0.0)
    with pytest.raises(ValueError):
        pc.epidemic_threshold(4.0, 3.0)


def test_final_size_poisson_table():
    assert [pc.sir_final_size_poisson(4.0, T) for T in (0.3, 0.5, 0.7)] == pytest.approx([0.3137, 0.7968, 0.9250], abs=5e-5)
    assert pc.sir_final_size_poisson(4.0, 0.25) == 0.0 and pc.sir_final_size_poisson(4.0, 0.2) == 0.0


def test_configuration_model_formula_reduces_to_poisson():
    for T in (0.3, 0.5, 0.7):
        assert pc.sir_final_size_config(pc.poisson_pmf(4.0), T) == pytest.approx(pc.sir_final_size_poisson(4.0, T), abs=1e-10)
    pl = pc.powerlaw_pmf(2.5, 2, 1000)
    assert pc.sir_final_size_config(pl, 0.02) == 0.0  # below T_c = 0.0261
    assert 0.0 < pc.sir_final_size_config(pl, 0.05) < pc.sir_final_size_config(pl, 0.2)  # a tiny T already spreads on a hubby network
    assert pc.sir_final_size_config(pc.poisson_pmf(4.0), 0.05) == 0.0  # the same T cannot spread on Poisson


def test_sir_bond_percolation_simulation_matches_the_final_size():
    sim = pc.sir_bond_percolation_simulation(30_000, 4.0, 0.5, reps=6, seed=2)
    assert sim["theory"] == pytest.approx(0.7968, abs=5e-5)
    assert abs(sim["mean"] - sim["theory"]) <= max(3.0 * sim["se"], 0.008)  # doc: 0.7961 at N = 1e5
