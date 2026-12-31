"""Multiclass Frank-Wolfe: closed-form checks and the Sioux Falls benchmark.

The Sioux Falls files come from github.com/bstabler/TransportationNetworks ("academic research purposes only"), so they
are not copied into this repository; ``scripts/fetch_benchmarks.sh`` downloads them and that test skips without them.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from mc_assignment import Network, assign

BENCH = Path(__file__).parent / "data" / "external" / "SiouxFalls"


def _demand(n_origins: int, n_nodes: int, entries) -> np.ndarray:
    d = np.zeros((n_origins, n_nodes))
    for row, node, q in entries:
        d[row, node] = q
    return d


def test_two_parallel_links_equalise_times():
    # t1 = 10 (1 + (v/100)), t2 = 15 (1 + (v/100)); 200 veh: 10 + v1/10 = 15 + 0.15 (200 - v1)  =>  v1 = 140
    net = Network(2, [0, 0], [1, 1], t0=[10, 15], cap=[100, 100], alpha=1.0, beta=1.0)
    r = assign(net, [(np.ones(2, bool), _demand(1, 2, [(0, 1, 200)]))], [0], gap=1e-8)
    assert r["v"][0] == pytest.approx(140, rel=1e-4)
    assert r["t"][0] == pytest.approx(r["t"][1], rel=1e-4)


def test_banned_class_keeps_off_the_forbidden_link_and_the_other_compensates():
    net = Network(2, [0, 0], [1, 1], t0=[10, 15], cap=[100, 100], alpha=1.0, beta=1.0)
    free = (np.array([True, True]), _demand(1, 2, [(0, 1, 100)]))
    banned = (np.array([False, True]), _demand(1, 2, [(0, 1, 100)]))  # may not use link 0
    r = assign(net, [free, banned], [0], gap=1e-8)
    assert r["class_flows"][1][0] == 0.0
    assert r["class_flows"][1][1] == pytest.approx(100, rel=1e-6)
    # free users fill link 0 until 10 + v1/10 = 15 + 0.15 (200 - v1), still v1 = 100 < 140
    assert r["v"][0] == pytest.approx(100, rel=1e-4)


def _read_net(path: Path):
    rows = []
    for line in path.read_text().split("<END OF METADATA>")[1].splitlines():
        parts = line.split()
        if len(parts) >= 8 and parts[0].isdigit():
            rows.append([float(p) for p in parts[:8]])
    a = np.array(rows)
    return a[:, 0].astype(int) - 1, a[:, 1].astype(int) - 1, a[:, 2], a[:, 4], a[:, 5], a[:, 6]


def _read_trips(path: Path, n: int) -> np.ndarray:
    d = np.zeros((n, n))
    origin = None
    for chunk in path.read_text().split("<END OF METADATA>")[1].replace(";", "\n").splitlines():
        chunk = chunk.strip()
        if chunk.startswith("Origin"):
            head, _, rest = chunk.partition("\n")
            origin = int(head.split()[1]) - 1
        elif ":" in chunk and origin is not None:
            dest, q = chunk.split(":")
            d[origin, int(dest) - 1] = float(q)
    return d


@pytest.mark.skipif(not BENCH.exists(), reason="run scripts/fetch_benchmarks.sh to verify against Sioux Falls")
def test_sioux_falls_matches_the_published_equilibrium():
    tail, head, cap, fft, b, power = _read_net(BENCH / "SiouxFalls_net.tntp")
    demand = _read_trips(BENCH / "SiouxFalls_trips.tntp", 24)
    assert demand.sum() == pytest.approx(360600.0)
    published = {}
    for line in (BENCH / "SiouxFalls_flow.tntp").read_text().splitlines()[1:]:
        p = line.split()
        if len(p) >= 3:
            published[(int(p[0]) - 1, int(p[1]) - 1)] = float(p[2])
    net = Network(24, tail, head, t0=fft, cap=cap, alpha=b, beta=power)
    r = assign(net, [(np.ones(net.m, bool), demand)], np.arange(24), gap=1e-4, max_iter=3000)
    best = np.array([published[(t, h)] for t, h in zip(tail, head)])
    assert r["relative_gap"] < 1e-4
    error = np.abs(r["v"] - best)
    assert error.max() / best.mean() < 0.02, f"worst link off by {error.max():.0f} veh"
    assert np.sum(r["v"] * r["t"]) == pytest.approx(np.sum(best * net.time(best)), rel=1e-3)
