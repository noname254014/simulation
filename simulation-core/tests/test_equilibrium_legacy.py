"""``equilibrium.py`` (MOD-EQUILIBRIUM legacy §4.5 helpers called by ``analysis.py``): behaviour pinned and the
documented gaps against DOC-02 §4.5.  The spec-complete implementations are ``cooperative_mfg.py`` (Shapley n <= 10,
core check, standard errors, HJB-FP mean-field game) and ``game_behavior.py`` (replicator, Stackelberg screen, two-class
equilibrium, chicken/QRE)."""

from __future__ import annotations

import itertools
import math

import pytest

import cooperative_mfg as coop
import equilibrium as eq


# --- Shapley (permutation enumeration, n <= 8) ------------------------------------------------------------------------
def _cost(S):
    base = {"A": 10.0, "B": 20.0, "C": 30.0}
    return sum(base[p] for p in S) + 5.0 * max(0, len(S) - 1)


def test_shapley_cost_sharing_example_values_and_efficiency():
    out = eq.shapley_cost_sharing_example()
    assert out["characteristic_total"] == 70.0
    assert out["shapley_values"] == {"A": pytest.approx(10 + 10 / 3), "B": pytest.approx(20 + 10 / 3), "C": pytest.approx(30 + 10 / 3)}
    assert out["efficiency_error"] < 1e-12


def test_legacy_shapley_agrees_with_the_subset_formula_implementation():
    players = ["A", "B", "C", "D", "E"]
    w = dict(zip(players, (3.0, 1.0, 4.0, 1.5, 9.0)))

    def v(s):
        return math.sqrt(sum(w[p] for p in s)) * len(s)

    legacy = eq.shapley_value(players, v)
    exact = coop.shapley_exact(players, v)
    for p in players:
        assert legacy[p] == pytest.approx(exact[p], rel=1e-12)


def test_legacy_cost_example_is_not_the_document_example_and_not_a_core_game():
    """The document's example (pair values 60/50/40, v(N) = 100) gives 38.33/33.33/28.33 (see test_cooperative_mfg).
    The legacy example is a cost game with a congestion PENALTY: cooperating is worse than going alone, so the
    Shapley allocation violates the stand-alone cost bound (not in the core)."""
    phi = eq.shapley_cost_sharing_example()["shapley_values"]
    chk = coop.core_check(["A", "B", "C"], _cost, phi, kind="cost")
    assert chk["efficient"] and not chk["in_core"]
    assert any(v["coalition"] == ("A",) for v in chk["violations"])


def test_legacy_shapley_limit_is_eight_players_while_the_spec_asks_for_ten_b58():
    assert eq.shapley_value(list("ABCDEFGH"), lambda s: float(len(s))) == {p: pytest.approx(1.0) for p in "ABCDEFGH"}
    with pytest.raises(ValueError, match="n <= 8"):
        eq.shapley_value(list("ABCDEFGHI"), lambda s: 0.0)
    assert coop.shapley_exact(list(range(10)), lambda s: float(len(s))) == {i: pytest.approx(1.0) for i in range(10)}


def test_shapley_empty_game_and_single_player():
    assert eq.shapley_value([], lambda s: 0.0) == {}
    assert eq.shapley_value(["x"], lambda s: 7.0 if s else 0.0) == {"x": 7.0}


def test_sampled_shapley_is_efficient_deterministic_and_validates_the_count():
    players = ["A", "B", "C"]
    a = eq.shapley_value_sampled(players, _cost, n_permutations=300, seed=4)
    b = eq.shapley_value_sampled(players, _cost, n_permutations=300, seed=4)
    assert a == b
    assert sum(a.values()) == pytest.approx(_cost(frozenset(players)), abs=1e-9)        # each permutation telescopes
    assert eq.shapley_value_sampled([], _cost) == {}
    for bad in (0, -3, True, 2.5):
        with pytest.raises(ValueError):
            eq.shapley_value_sampled(players, _cost, n_permutations=bad)


def test_sampled_shapley_returns_no_standard_error_unlike_the_new_estimator():
    legacy = eq.shapley_value_sampled(["A", "B", "C"], _cost, n_permutations=50)
    assert set(legacy) == {"A", "B", "C"} and all(isinstance(v, float) for v in legacy.values())
    new = coop.shapley_sampled(["A", "B", "C"], _cost, n_permutations=50)
    assert set(new["standard_error"]) == {"A", "B", "C"}


# --- pure Bayesian Nash 2x2 -------------------------------------------------------------------------------------------------
def _bayes_tables():
    low = {("T", "L"): (0, 0), ("T", "R"): (0, 0), ("B", "L"): (1, 0), ("B", "R"): (1, 0)}      # low type: B dominates
    high = {("T", "L"): (1, 0), ("T", "R"): (1, 0), ("B", "L"): (0, 0), ("B", "R"): (0, 0)}     # high type: T dominates
    col = {("T", "L"): (0, 2), ("T", "R"): (0, 0), ("B", "L"): (0, 0), ("B", "R"): (0, 1)}
    return {"low": low, "high": high}, col


@pytest.mark.parametrize("p,column", [(0.5, "L"), (0.8, "L"), (0.2, "R")])
def test_bayesian_nash_unique_pure_equilibrium_follows_the_column_best_response(p, column):
    row, col = _bayes_tables()
    out = eq.bayesian_nash_2x2(row, col, p, 0.0, 0.0)
    assert out["n_bne"] == 1
    assert out["bne"][0] == {"row_low": "B", "row_high": "T", "column": column, "prior_high": p}


def test_bayesian_nash_indifference_gives_both_actions():
    row, col = _bayes_tables()
    # exp payoff L = 2p, R = 1 - p  =>  indifferent at p = 1/3
    out = eq.bayesian_nash_2x2(row, col, 1 / 3, 0.0, 0.0)
    assert {b["column"] for b in out["bne"]} == {"L", "R"}


def test_bayesian_nash_ignores_its_type_arguments_and_needs_complete_tables():
    row, col = _bayes_tables()
    assert eq.bayesian_nash_2x2(row, col, 0.5, 0.3, 0.9)["bne"] == eq.bayesian_nash_2x2(row, col, 0.5, 0.0, 0.0)["bne"]
    with pytest.raises(KeyError):
        eq.bayesian_nash_2x2({"low": {}, "high": {}}, col, 0.5, 0.0, 0.0)


# --- linear-quadratic "mean-field game" -------------------------------------------------------------------------------------------
def test_lq_mfg_initial_condition_and_output_layout():
    out = eq.lq_mean_field_game(1.0, 1.0, t_span=0.1, dt=0.05)
    tail = out["series_tail"]
    assert tail[0] == {"t": 0.0, "x": 1.0, "v": 0.0, "m": 0.0}
    assert tail[1]["t"] == pytest.approx(0.05) and 0.99 < tail[1]["x"] < 1.0 and tail[1]["v"] < 0
    assert out["params"] == {"rho": 1.0, "theta": 1.0, "target": 0.0}


def test_lq_mfg_is_deterministic_and_validates():
    assert eq.lq_mean_field_game(2.0, 5.0) == eq.lq_mean_field_game(2.0, 5.0)
    for rho, theta in ((0.0, 1.0), (1.0, 0.0), (-1.0, 1.0)):
        with pytest.raises(ValueError):
            eq.lq_mean_field_game(rho, theta)


def test_lq_mfg_converged_flag_depends_on_the_horizon_and_the_tolerance_is_loose():
    short = eq.lq_mean_field_game(1.0, 1.0, t_span=20.0)
    long = eq.lq_mean_field_game(1.0, 1.0, t_span=200.0)
    assert not short["converged"] and abs(short["steady_state"]["x"]) < 0.1        # |x| ~ 0.075 after t = 20: not 'converged'
    assert long["converged"] and abs(long["steady_state"]["x"]) < 1e-9


def test_lq_mfg_mean_field_does_not_track_the_target_b60():
    """The docstring claims x* = m* = target.  The state x does converge to the target, but m relaxes towards v -> 0,
    so for target != 0 the 'converged' flag stays False even at t = 200 and there is no HJB/Fokker-Planck structure."""
    out = eq.lq_mean_field_game(1.0, 1.0, target=3.0, t_span=200.0)
    assert out["steady_state"]["x"] == pytest.approx(3.0, abs=1e-9)
    assert abs(out["steady_state"]["m"]) < 1e-9
    assert not out["converged"]


# --- corridor "MFG" (really a density transport demo) ------------------------------------------------------------------------------
def test_corridor_mfg_mass_balance_follows_the_boundary_flux_and_steps_is_off_by_one_b62():
    """No clamp is active for small steps: sum(rho) grows by dt/dx * (inflow - outflow) per update, and the loop does
    ``steps + 1`` updates (the initial profile is never reported)."""
    out = eq.corridor_mfg(n_cells=20, steps=3)
    dx = 2000.0 / 20
    expected = 7 * 60.0 + (5.0 / dx) * 2.0 * (3 + 1)
    assert sum(out["final_density_profile"]) == pytest.approx(expected, rel=1e-12)


def test_corridor_mfg_silently_clamps_unstable_steps_b61():
    """CFL = v dt / dx = 13.9 * 30 / 100 > 4: densities leave [0, jam] and are clamped to exactly 0 and 1.2 jam with no
    warning, i.e. mass is created and destroyed.  The new ``solve_mfg_1d`` raises on a CFL violation instead."""
    out = eq.corridor_mfg(dt=30.0, steps=20)
    prof = out["final_density_profile"]
    assert max(prof) == pytest.approx(1.2 * 150.0) and min(prof) == 0.0
    assert out["params"]["theta"] == 0.15                      # theta is only echoed, never used in the dynamics


def test_corridor_mfg_inflow_is_in_different_units_than_the_flux_b62():
    """demand_per_cell is added like a FLUX (veh/s) but compared with speed*density ~ 500: even 100x more demand
    changes the total by a negligible amount in the first update."""
    base = sum(eq.corridor_mfg(steps=1, demand_per_cell=2.0)["final_density_profile"])
    large = sum(eq.corridor_mfg(steps=1, demand_per_cell=200.0)["final_density_profile"])
    assert large - base == pytest.approx((5.0 / 100.0) * 198.0 * 2, rel=1e-12)         # linear in the number, not in the physics
    assert eq.corridor_mfg()["series"][-1]["step"] == 60


def test_corridor_mfg_validation_and_determinism():
    for kw in (dict(n_cells=1), dict(dt=0.0), dict(steps=0)):
        with pytest.raises(ValueError):
            eq.corridor_mfg(**kw)
    assert eq.corridor_mfg() == eq.corridor_mfg()
    assert len(list(itertools.chain(eq.corridor_mfg()["final_density_profile"]))) == 20
