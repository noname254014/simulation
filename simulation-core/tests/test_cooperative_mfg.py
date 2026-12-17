"""DOC-02 section 4.5.4-4.5.5: Shapley value (exact, sampled, core check) and the 1-D mean-field game (``cooperative_mfg.py``)."""

from __future__ import annotations

import math

import numpy as np
import pytest

import cooperative_mfg as c


# --- 4.5.5 Shapley ------------------------------------------------------------------------------------------
def _doc_game():
    """Three agencies: v(pair) = 60 / 50 / 40, v(N) = 100, singletons 0 (the document's cost-sharing example)."""
    table = {frozenset(): 0.0, frozenset({1}): 0.0, frozenset({2}): 0.0, frozenset({3}): 0.0,
             frozenset({1, 2}): 60.0, frozenset({1, 3}): 50.0, frozenset({2, 3}): 40.0, frozenset({1, 2, 3}): 100.0}
    return table.__getitem__


def test_shapley_doc_example():
    phi = c.shapley_exact([1, 2, 3], _doc_game())
    assert phi[1] == pytest.approx(115 / 3, rel=1e-12)       # 38.333
    assert phi[2] == pytest.approx(100 / 3, rel=1e-12)       # 33.333
    assert phi[3] == pytest.approx(85 / 3, rel=1e-12)        # 28.333
    assert sum(phi.values()) == pytest.approx(100.0, abs=1e-12)


def test_shapley_doc_example_is_in_the_core():
    phi = c.shapley_exact([1, 2, 3], _doc_game())
    chk = c.core_check([1, 2, 3], _doc_game(), phi, kind="benefit")
    assert chk["efficient"] and chk["in_core"] and chk["violations"] == []


def test_core_check_detects_a_blocking_coalition():
    bad = {1: 10.0, 2: 10.0, 3: 80.0}                         # players 1 and 2 get 20 < v({1,2}) = 60 and would walk away
    chk = c.core_check([1, 2, 3], _doc_game(), bad, kind="benefit")
    assert chk["efficient"] and not chk["in_core"]
    assert any(set(v["coalition"]) == {1, 2} and v["slack"] == pytest.approx(-40.0) for v in chk["violations"])


def test_core_check_cost_game_direction():
    cost = {frozenset(): 0.0, frozenset({"a"}): 6.0, frozenset({"b"}): 6.0, frozenset({"a", "b"}): 8.0}
    phi = c.shapley_exact(["a", "b"], cost.__getitem__)
    assert phi == {"a": pytest.approx(4.0), "b": pytest.approx(4.0)}
    assert c.core_check(["a", "b"], cost.__getitem__, phi, kind="cost")["in_core"]
    assert not c.core_check(["a", "b"], cost.__getitem__, {"a": 7.0, "b": 1.0}, kind="cost")["in_core"]


def test_core_check_inefficient_allocation_is_not_in_the_core():
    chk = c.core_check([1, 2, 3], _doc_game(), {1: 30.0, 2: 30.0, 3: 30.0})
    assert not chk["efficient"] and not chk["in_core"] and chk["efficiency_error"] == pytest.approx(10.0)


def test_shapley_axioms_symmetry_dummy_additivity():
    def v(s):
        return 3.0 * len(s & {"a", "b"}) + (5.0 if {"a", "b"} <= s else 0.0)      # "z" is a dummy, a and b are symmetric

    phi = c.shapley_exact(["a", "b", "z"], v)
    assert phi["a"] == pytest.approx(phi["b"], rel=1e-12)
    assert phi["z"] == pytest.approx(0.0, abs=1e-12)

    def v1(s):
        return float(len(s)) ** 2

    def v2(s):
        return 7.0 * ("a" in s)

    p1, p2 = c.shapley_exact(["a", "b", "z"], v1), c.shapley_exact(["a", "b", "z"], v2)
    p12 = c.shapley_exact(["a", "b", "z"], lambda s: v1(s) + v2(s))
    for k in p12:
        assert p12[k] == pytest.approx(p1[k] + p2[k], rel=1e-12)


def test_shapley_matches_permutation_definition_for_five_players():
    import itertools

    names = list(range(5))
    weights = [3.0, 1.0, 4.0, 1.5, 9.0]

    def v(s):
        return math.sqrt(sum(weights[i] for i in s)) * len(s)

    expected = {i: 0.0 for i in names}
    perms = list(itertools.permutations(names))
    for p in perms:
        s = frozenset()
        for i in p:
            expected[i] += (v(s | {i}) - v(s)) / len(perms)
            s = s | {i}
    phi = c.shapley_exact(names, v)
    for i in names:
        assert phi[i] == pytest.approx(expected[i], rel=1e-12)


def test_shapley_evaluates_each_coalition_once():
    calls = []

    def v(s):
        calls.append(s)
        return float(len(s))

    c.shapley_exact(list(range(6)), v)
    assert len(calls) == 2 ** 6 == len(set(calls))


def test_shapley_exact_reaches_ten_players_and_refuses_eleven():
    phi = c.shapley_exact(list(range(10)), lambda s: float(len(s)) ** 2)
    assert all(v == pytest.approx(10.0, rel=1e-12) for v in phi.values())     # v(N)=100 shared equally
    with pytest.raises(ValueError, match="n <= 10"):
        c.shapley_exact(list(range(11)), lambda s: 0.0)


def test_shapley_sampled_is_efficient_and_close_with_standard_errors():
    out = c.shapley_sampled([1, 2, 3], _doc_game(), n_permutations=4000, seed=1)
    assert out["efficiency_gap"] < 1e-9                       # every permutation telescopes to v(N) - v(empty)
    exact = c.shapley_exact([1, 2, 3], _doc_game())
    for p in exact:
        assert abs(out["values"][p] - exact[p]) < 4.0 * out["standard_error"][p]
        assert out["standard_error"][p] > 0.0


def test_shapley_sampled_standard_error_shrinks_like_inverse_sqrt_m():
    small = c.shapley_sampled([1, 2, 3], _doc_game(), 400, seed=3)["standard_error"][1]
    large = c.shapley_sampled([1, 2, 3], _doc_game(), 6400, seed=3)["standard_error"][1]
    assert large / small == pytest.approx(0.25, rel=0.25)


def test_shapley_sampled_is_deterministic_for_a_seed():
    a = c.shapley_sampled([1, 2, 3], _doc_game(), 200, seed=9)
    b = c.shapley_sampled([1, 2, 3], _doc_game(), 200, seed=9)
    assert a == b


@pytest.mark.parametrize("bad", [[], [1, 1], ])
def test_shapley_player_validation(bad):
    with pytest.raises(ValueError):
        c.shapley_exact(bad, lambda s: 0.0)
    with pytest.raises(ValueError):
        c.shapley_sampled(bad, lambda s: 0.0)


def test_shapley_rejects_non_finite_values_and_bad_sample_counts():
    with pytest.raises(ValueError):
        c.shapley_exact([1, 2], lambda s: math.nan)
    with pytest.raises(ValueError):
        c.shapley_exact([1, 2], lambda s: "x")
    with pytest.raises(ValueError):
        c.shapley_sampled([1, 2], lambda s: 0.0, n_permutations=1)
    with pytest.raises(ValueError):
        c.core_check([1, 2], lambda s: 0.0, {1: 0.0}, kind="benefit")
    with pytest.raises(ValueError):
        c.core_check([1, 2], lambda s: 0.0, {1: 0.0, 2: 0.0}, kind="neither")


# --- 4.5.4 mean-field game ---------------------------------------------------------------------------------------
def _setup(n=40, centre=0.3, width=0.08, slope=5.0, target=0.7):
    x = (np.arange(n) + 0.5) / n
    m0 = np.exp(-(((x - centre) / width) ** 2))
    m0 = m0 / (m0.sum() / n)
    return x, m0, slope * (x - target) ** 2


def test_mfg_mass_is_conserved_at_every_time_step():
    _, m0, v = _setup()
    out = c.solve_mfg_1d(m0, v, coupling=1.0, max_iterations=20)
    assert out["max_mass_error"] <= 1e-9                      # acceptance of section 4.5.4
    mass = out["m"].sum(axis=1) / m0.size
    assert np.max(np.abs(mass - 1.0)) <= 1e-9
    assert out["m"].min() >= 0.0


def test_mfg_fictitious_play_residual_decreases_monotonically():
    _, m0, v = _setup()
    out = c.solve_mfg_1d(m0, v, coupling=1.0, max_iterations=80)
    h = out["residual_history"]
    assert all(b <= a * (1 + 1e-12) for a, b in zip(h, h[1:]))
    assert h[-1] < 0.01 * h[0]
    assert not out["converged"]                               # O(1/k): 80 iterations are far from tol = 1e-6, and we say so


def test_mfg_damped_iteration_converges_to_a_fixed_point():
    _, m0, v = _setup()
    out = c.solve_mfg_1d(m0, v, coupling=1.0, max_iterations=80, tol=1e-8, damping=0.3)
    assert out["converged"] and out["residual_history"][-1] <= 1e-8
    again = c.solve_mfg_1d(m0, v, coupling=1.0, max_iterations=out["iterations"] + 10, tol=1e-8, damping=0.3)
    assert np.array_equal(out["m"], again["m"])               # deterministic


def test_mfg_too_large_a_step_is_reported_not_hidden():
    """damping 0.5 overshoots for this coupling; the residual is not monotone and ``converged`` stays False."""
    _, m0, v = _setup()
    out = c.solve_mfg_1d(m0, v, coupling=1.0, max_iterations=40, tol=1e-8, damping=0.5)
    h = out["residual_history"]
    assert not out["converged"]
    assert not all(b <= a for a, b in zip(h, h[1:]))
    assert out["max_mass_error"] <= 1e-9                      # mass is still conserved: it is the iteration that fails


def test_mfg_without_coupling_is_a_single_best_response():
    _, m0, v = _setup()
    out = c.solve_mfg_1d(m0, v, coupling=0.0, max_iterations=5)
    assert out["converged"] and out["iterations"] == 1 and out["residual_history"] == [0.0]


def test_mfg_agents_move_towards_the_cheap_region():
    x, m0, v = _setup()
    out = c.solve_mfg_1d(m0, v, coupling=0.2, max_iterations=60, damping=0.3)
    mean0 = float((out["m"][0] * x).sum() / x.size)
    mean_t = float((out["m"][-1] * x).sum() / x.size)
    assert mean0 == pytest.approx(0.3, abs=1e-3)
    assert mean_t > mean0 + 0.1                               # the potential V is minimal at x = 0.7


def test_mfg_congestion_term_spreads_the_crowd():
    x, m0, v = _setup()
    free = c.solve_mfg_1d(m0, v, coupling=0.0, max_iterations=5)
    crowded = c.solve_mfg_1d(m0, v, coupling=1.0, max_iterations=80, damping=0.3, tol=1e-8)
    assert crowded["m"][-1].max() < free["m"][-1].max()       # congestion cost F = V + c m lowers the peak density


def test_mfg_uniform_density_without_potential_is_stationary():
    n = 20
    m0 = np.ones(n)
    out = c.solve_mfg_1d(m0, None, coupling=1.0, max_iterations=5, tol=1e-12)
    assert np.allclose(out["m"], 1.0, atol=1e-12)
    assert np.allclose(out["u"][0], out["u"][0][0], atol=1e-12)    # flat value function away from the terminal time


def test_mfg_is_mirror_symmetric():
    n = 40
    x = (np.arange(n) + 0.5) / n
    m0 = np.exp(-(((x - 0.3) / 0.08) ** 2)); m0 /= m0.sum() / n
    v = 5 * (x - 0.7) ** 2
    a = c.solve_mfg_1d(m0, v, coupling=0.5, max_iterations=30, damping=0.3)
    b = c.solve_mfg_1d(m0[::-1].copy(), v[::-1].copy(), coupling=0.5, max_iterations=30, damping=0.3)
    assert np.allclose(a["m"], b["m"][:, ::-1], atol=1e-10)


def test_mfg_cfl_violation_raises():
    _, m0, v = _setup()
    with pytest.raises(RuntimeError, match="CFL"):
        c.solve_mfg_1d(m0, v, coupling=3.0, n_steps=200, max_iterations=3)


@pytest.mark.parametrize(
    "kwargs",
    [dict(nu=0.0), dict(nu=-1.0), dict(coupling=-0.1), dict(horizon=0.0), dict(tol=0.0), dict(length=0.0), dict(n_steps=1),
     dict(max_iterations=0), dict(damping=0.0), dict(damping=1.5), dict(nu=float("nan"))],
)
def test_mfg_parameter_validation(kwargs):
    _, m0, v = _setup()
    with pytest.raises(ValueError):
        c.solve_mfg_1d(m0, v, **kwargs)


def test_mfg_initial_density_validation():
    _, m0, v = _setup()
    with pytest.raises(ValueError):
        c.solve_mfg_1d(m0 * 1.1, v)                            # does not integrate to 1
    with pytest.raises(ValueError):
        c.solve_mfg_1d(np.array([1.0, 1.0, 1.0]), None)        # too few cells
    bad = m0.copy(); bad[0] = -0.1
    with pytest.raises(ValueError):
        c.solve_mfg_1d(bad, v)
    with pytest.raises(ValueError):
        c.solve_mfg_1d(m0, v[:-1])
