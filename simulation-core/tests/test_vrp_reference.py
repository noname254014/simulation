"""DOC-02 §11.6 (reference, label Watch): the 4-node example, MTZ and the CVRP load potentials."""

from __future__ import annotations

import numpy as np
import pytest

import vrp_reference as vr


def _x_from_tour(tour, n):
    x = np.zeros((n, n), dtype=int)
    for i, j in zip(tour, tour[1:]):
        x[i, j] = 1
    return x


def test_document_example_has_six_tours_and_optimum_80() -> None:
    r = vr.tsp_bruteforce(vr.DOC_MATRIX)
    assert r["n_tours"] == 6  # "liet ke 6 chu trinh"
    assert r["cost"] == 80.0
    assert r["tour"] in ((0, 1, 3, 2, 0), (0, 2, 3, 1, 0))  # the cycle and its reverse have equal cost (symmetric costs)
    costs = sorted(c for c, _ in r["ranking"])
    assert costs == [80.0, 80.0, 95.0, 95.0, 95.0, 95.0]  # hand-checked: 10+25+30+15, 10+35+30+20, ... 


def test_mtz_milp_agrees_with_enumeration() -> None:
    r = vr.tsp_mtz_milp(vr.DOC_MATRIX)
    assert r["success"] and r["cost"] == pytest.approx(80.0)
    assert r["tour"] in ((0, 1, 3, 2, 0), (0, 2, 3, 1, 0))
    rng = np.random.default_rng(5)
    for n in (5, 6):
        pts = rng.random((n, 2))
        c = np.round(np.linalg.norm(pts[:, None] - pts[None], axis=2) * 100)
        assert vr.tsp_mtz_milp(c)["cost"] == pytest.approx(vr.tsp_bruteforce(c)["cost"])


def test_mtz_rejects_a_subtour_solution_that_satisfies_the_degree_constraints() -> None:
    # two cycles 0<->1 and 2<->3: in/out degree 1 everywhere, but the cycle (2,3) avoids the depot
    two = np.zeros((4, 4), dtype=int)
    two[0, 1] = two[1, 0] = two[2, 3] = two[3, 2] = 1
    assert two.sum(axis=0).tolist() == [1, 1, 1, 1] and two.sum(axis=1).tolist() == [1, 1, 1, 1]
    assert not vr.mtz_order_feasible(two)
    assert vr.mtz_order_feasible(_x_from_tour((0, 1, 3, 2, 0), 4))
    # every one of the 6 valid tours is feasible
    for _, tour in vr.tsp_bruteforce(vr.DOC_MATRIX)["ranking"]:
        assert vr.mtz_order_feasible(_x_from_tour(tour, 4))


def test_mtz_potentials_are_the_visiting_order() -> None:
    assert vr.mtz_potentials((0, 1, 3, 2, 0)) == {1: 1, 3: 2, 2: 3}
    for bad in ((1, 2, 0), (0, 1, 1, 0), (0, 1, 2)):
        with pytest.raises(ValueError):
            vr.mtz_potentials(bad)


def test_cvrp_load_potentials() -> None:
    q = [0.0, 4.0, 3.0, 5.0]
    route = _x_from_tour((0, 1, 2, 3, 0), 4)  # loads 4, 7, 12
    assert vr.cvrp_loads_feasible(route, q, 12.0)
    assert not vr.cvrp_loads_feasible(route, q, 11.0)
    assert not vr.cvrp_loads_feasible(route, [0.0, 4.0, 3.0, 13.0], 12.0)  # one customer above Q
    with pytest.raises(ValueError):
        vr.cvrp_loads_feasible(route, [1.0, 4.0, 3.0, 5.0], 12.0)


def test_input_validation() -> None:
    for bad in ([[0, 1], [1, 0]], [[0, 1, 2], [1, 0, float("nan")], [2, 1, 0]], [[0, -1, 2], [1, 0, 1], [2, 1, 0]]):
        with pytest.raises(ValueError):
            vr.tsp_bruteforce(bad)
    with pytest.raises(ValueError):
        vr.mtz_order_feasible([[0, 2], [0, 0]])
