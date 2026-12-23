"""DOC-02 section 15 audit of ``cascade.py``: Brandes load, Motter-Lai capacity C = (1+alpha) L(0), k-core, SIR, screen hook."""

from __future__ import annotations

import numpy as np
import pytest

import cascade
import centrality as ct

RING8 = [(i, (i + 1) % 8, 1.0) for i in range(8)]
TWO_TRIANGLES = [(0, 1, 1.0), (1, 2, 1.0), (0, 2, 1.0), (2, 3, 1.0), (3, 4, 1.0), (4, 5, 1.0), (5, 6, 1.0), (4, 6, 1.0)]


def test_legacy_betweenness_is_no_longer_all_zero():
    g = cascade.betweenness_centrality(7, TWO_TRIANGLES)
    assert g == pytest.approx([0, 0, 8, 9, 8, 0, 0])  # it returned [0]*7: path counts accumulated against the BFS direction
    assert cascade.betweenness_centrality(8, RING8) == pytest.approx([4.5] * 8)  # (n-1)(n-3)/8 for a cycle


def test_weighted_lengths_change_the_shortest_paths():
    # triangle with a long edge 0-2 (length 5): all 0-2 traffic goes through node 1
    g = cascade.betweenness_centrality(3, [(0, 1, 1.0), (1, 2, 1.0), (0, 2, 5.0)])
    assert g == pytest.approx([0.0, 1.0, 0.0])


def test_motter_lai_without_a_trigger_never_fails():
    for alpha in (0.0, 0.3):
        out = cascade.motter_lai_cascade(8, RING8, alpha)
        assert out["total_failed"] == 0 and out["converged"] and out["failed_per_round"] == []


@pytest.mark.parametrize(
    "alpha,rounds,total",
    [
        (0.05, [[2, 3, 4, 5, 6]], 6),  # C = 4.725 < 5: every path node but the two ends of each side is overloaded
        (0.2, [[3, 4, 5]], 4),  # C = 5.4: only the loads 8, 9, 8 of the middle fail
        (0.5, [[3, 4, 5]], 4),  # C = 6.75
        (1.0, [], 1),  # C = 9.0 >= max load 9 of the path left after node 0 fails: the cascade stops at the trigger
    ],
)
def test_motter_lai_ring_cascade_depends_on_alpha(alpha, rounds, total):
    out = cascade.motter_lai_cascade(8, RING8, alpha, initial_failures=[0])
    assert out["failed_per_round"] == rounds and out["total_failed"] == total and out["converged"]
    assert out["survivors"] == 8 - total and out["cascade_size"] == pytest.approx(total / 8)


def test_cascade_size_is_monotone_non_increasing_in_alpha():
    sizes = [cascade.motter_lai_cascade(8, RING8, a, initial_failures=[0])["cascade_size"] for a in (0.0, 0.05, 0.2, 0.5, 1.0, 3.0)]
    assert sizes == sorted(sizes, reverse=True) and sizes[0] > sizes[-1]


def test_cascade_reports_truncation_instead_of_hiding_it():
    out = cascade.motter_lai_cascade(8, RING8, 0.05, max_rounds=1, initial_failures=[0])
    assert not out["converged"] and out["failed_per_round"] == [[2, 3, 4, 5, 6]]
    assert cascade.motter_lai_cascade(8, RING8, 0.05, max_rounds=5, initial_failures=[0])["converged"]


def test_cascade_validation():
    for kwargs in ({"alpha": -0.1}, {"alpha": float("nan")}, {"alpha": 0.1, "max_rounds": 0}, {"alpha": 0.1, "initial_failures": [9]}):
        a = kwargs.pop("alpha")
        with pytest.raises(ValueError):
            cascade.motter_lai_cascade(8, RING8, a, **kwargs)


def test_cascade_is_deterministic_bit_for_bit():  # TST-UNIT-08 / INV-13
    runs = [cascade.motter_lai_cascade(8, RING8, 0.1, initial_failures=[3]) for _ in range(3)]
    assert runs[0] == runs[1] == runs[2]


def test_motter_lai_model_feeds_the_criticality_screen():
    model = cascade.make_motter_lai_model(8, RING8, (0.0, 0.3))
    g = ct.betweenness(8, RING8)
    a = ct.criticality_screen(g, model, K=3, N=12, seed=21)
    b = ct.criticality_screen(g, model, K=3, N=12, seed=21)
    assert a == b  # same streams ("crit", v, r) -> identical rankings
    assert all(0.0 <= r["CS"] <= 1.0 for r in a["ranking"]) and a["candidates"] == [0, 1, 2]  # ring: all g tie, ties -> smallest ids
    with pytest.raises(ValueError):
        cascade.make_motter_lai_model(8, RING8, (0.5, 0.1))


def test_k_core_legacy_signature_and_validation():
    edges = [(0, 1, 1.0), (0, 2, 1.0), (0, 3, 1.0), (1, 2, 1.0), (1, 3, 1.0), (2, 3, 1.0), (3, 4, 1.0), (4, 5, 1.0), (5, 6, 1.0), (4, 6, 1.0), (6, 7, 1.0), (0, 8, 1.0)]
    assert cascade.k_core(9, edges, 3) == [0, 1, 2, 3] and cascade.k_core(9, edges, 2) == list(range(7)) and cascade.k_core(9, edges, 4) == []
    with pytest.raises(ValueError):
        cascade.k_core(3, [(0, 0, 1.0)], 1)  # a self-loop used to inflate the degree silently


def test_sir_final_size_follows_the_network_formula():
    out = cascade.sir_final_size(4.0, 1.0, 1.0)  # T = 1/2 -> S = 0.7968 (the old beta/gamma, <k>-1 mix gave 0.940)
    assert out["T"] == pytest.approx(0.5) and out["R0"] == pytest.approx(2.0) and out["final_fraction"] == pytest.approx(0.7968, abs=5e-5)
    assert cascade.sir_final_size(4.0, 1.0 / 3.0, 1.0)["final_fraction"] == 0.0  # T = 0.25 = T_c: critical, no epidemic
    assert cascade.sir_final_size(4.0, 3.0, 7.0)["final_fraction"] == pytest.approx(0.3137, abs=5e-5)  # T = 0.3
    with pytest.raises(ValueError):
        cascade.sir_final_size(0.0, 1.0, 1.0)
    with pytest.raises(ValueError):
        cascade.sir_final_size(4.0, 1.0, 0.0)


def test_untouched_legacy_functions_still_behave():
    sir = cascade.simulate_sir(100, 0.5, 0.25, 0.01, 0.1, 50)
    assert sir["R0"] == pytest.approx(2.0) and len(sir["series"]) == 51
    assert cascade.percolation_threshold_er(4.0) == pytest.approx(0.25) and cascade.percolation_threshold_er(1.0) is None
    assert np.isfinite(cascade.viability_2d_kernel((0, 1), (0, 1), lambda x, y, ux, uy: (ux, uy), lambda x, y: True, [(0.0, 0.0)], steps=2, grid=5)["n_viable"])
