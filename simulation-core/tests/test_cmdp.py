"""DOC-02 section 14.4: constrained MDP -- occupancy LP, Lagrangian duality, primal-dual (average vs last iterate)."""

from __future__ import annotations

import itertools

import pytest

import cmdp
import shield

R3, C3, D = [10.0, 5.0, 3.0], [2.0, 1.0, 0.5], 1.2


# --------------------------------------------------------------------------- one state, three actions (the document example)
def test_constrained_bandit_example_of_the_document():
    o = cmdp.constrained_bandit_lp(R3, C3, D)
    assert o["p"] == pytest.approx([7 / 15, 0.0, 8 / 15], abs=1e-9) and o["support"] == [0, 2]
    assert o["reward"] == pytest.approx(94 / 15) and o["cost"] == pytest.approx(1.2) and o["binding"]
    assert o["lambda_star"] == pytest.approx(14 / 3) and o["dual_value"] == pytest.approx(o["reward"])  # strong duality
    assert o["lagrangian"] == pytest.approx([6.2667, 5.9333, 6.2667], abs=5e-5)  # a0 and a2 tie at lam*: that is why p mixes them
    assert o["best_deterministic"] == 1 and o["best_deterministic_reward"] == 5.0
    assert o["randomisation_gain"] == pytest.approx(94 / 15 - 5.0)  # 1.2667 more than any deterministic policy


def test_weak_duality_and_dual_minimum():
    o = cmdp.constrained_bandit_lp(R3, C3, D)
    for lam in [0.0, 0.5, 1.0, 2.0, 4.0, 4.6, 4.7, 5.0, 8.0, 20.0]:
        assert cmdp.dual_function(R3, C3, D, lam) >= o["reward"] - 1e-12  # g(lam) is an upper bound for every lam >= 0
    g_star = cmdp.dual_function(R3, C3, D, o["lambda_star"])
    assert all(cmdp.dual_function(R3, C3, D, 14 / 3 + e) >= g_star - 1e-12 for e in (-1.0, -0.1, 0.1, 1.0))


def test_budget_regimes():
    loose = cmdp.constrained_bandit_lp(R3, C3, 3.0)  # constraint inactive: take the best reward, lam* = 0
    assert loose["p"] == pytest.approx([1.0, 0.0, 0.0]) and loose["lambda_star"] == 0.0 and not loose["binding"]
    tight = cmdp.constrained_bandit_lp(R3, C3, 0.5)  # only the cheapest action is feasible
    assert tight["p"] == pytest.approx([0.0, 0.0, 1.0], abs=1e-9) and tight["reward"] == pytest.approx(3.0)
    infeasible = cmdp.constrained_bandit_lp(R3, C3, 0.4)
    assert infeasible["status"] == "infeasible"
    for bad in (([], [], 1.0), ([1.0], [1.0, 2.0], 1.0), ([1.0, float("nan")], [1.0, 2.0], 1.0), ([1.0], [1.0], float("inf"))):
        with pytest.raises(ValueError):
            cmdp.constrained_bandit_lp(*bad)


# --------------------------------------------------------------------------- primal-dual
def test_primal_dual_table_of_the_document_is_reproduced_exactly():
    pd = cmdp.primal_dual(R3, C3, D, eta=0.5, T=5000)
    rows = {100: ([0.530, 0.0, 0.470], 6.7100, 1.2950, 4.750), 1000: ([0.473, 0.0, 0.527], 6.3110, 1.2095, 4.750), 5000: ([0.468, 0.0, 0.532], 6.2760, 1.2020, 5.000)}
    for t, (p, rew, cost, lam) in rows.items():
        s = pd["checkpoints"][t]
        assert s["p"] == pytest.approx(p, abs=5e-4) and s["reward"] == pytest.approx(rew, abs=5e-5)
        assert s["cost"] == pytest.approx(cost, abs=5e-5) and s["lambda"] == pytest.approx(lam, abs=1e-9)
    assert pd["p_bar"] == pytest.approx(pd["checkpoints"][5000]["p"])


def test_average_policy_is_near_optimal_but_the_last_iterate_oscillates():
    opt = cmdp.constrained_bandit_lp(R3, C3, D)
    pd = cmdp.primal_dual(R3, C3, D, eta=0.5, T=5000)
    assert pd["p_bar"] == pytest.approx(opt["p"], abs=0.01) and pd["reward_bar"] == pytest.approx(opt["reward"], abs=0.02)
    assert pd["constraint_violation"] < 0.005  # the average only satisfies the budget asymptotically (1.2020 vs 1.2)
    assert not pd["last_iterate_deployable"] and sorted(pd["last_iterate_policy"]) == [0.0, 0.0, 1.0]  # deterministic
    last_actions = {cmdp.primal_dual(R3, C3, D, 0.5, T)["last_action"] for T in range(4990, 5030)}
    assert last_actions == {0, 2}  # flips between the two tied actions, never the interior a1: not a policy one can deploy


def test_primal_dual_is_robust_to_the_step_size_and_uses_the_smallest_index_on_ties():
    opt = cmdp.constrained_bandit_lp(R3, C3, D)["reward"]
    for eta in (0.05, 0.5, 2.5):
        pd = cmdp.primal_dual(R3, C3, D, eta=eta, T=20000)
        assert pd["reward_bar"] == pytest.approx(opt, abs=0.1)
    tie = cmdp.primal_dual([1.0, 1.0], [1.0, 1.0], 5.0, eta=0.1, T=10)  # identical actions, loose budget
    assert tie["p_bar"] == [1.0, 0.0]
    for bad in (dict(eta=0.0), dict(eta=float("nan")), dict(T=0)):
        with pytest.raises(ValueError):
            cmdp.primal_dual(R3, C3, D, **{"eta": 0.5, "T": 100, **bad})


# --------------------------------------------------------------------------- tabular discounted CMDP
def _one_step_mdp():
    states, actions = ["s0", "end"], [0, 1, 2]
    trans = {("s0", a): [("end", 1.0)] for a in actions} | {("end", a): [("end", 1.0)] for a in actions}
    return states, actions, trans, {("s0", a): R3[a] for a in actions}, {("s0", a): C3[a] for a in actions}


def test_occupancy_lp_reduces_to_the_bandit_example():
    s, a, tr, r, c = _one_step_mdp()
    res = cmdp.cmdp_occupancy_lp(s, a, tr, r, c, "s0", 0.9, D)
    assert res["status"] == "ok" and res["J_reward"] == pytest.approx(94 / 15) and res["J_cost"] == pytest.approx(1.2)
    assert [res["policy"]["s0"][i] for i in a] == pytest.approx([7 / 15, 0.0, 8 / 15], abs=1e-9)
    assert res["lambda_star"] == pytest.approx(14 / 3, abs=1e-6) and res["slater"] and res["min_expected_cost"] == pytest.approx(0.5)
    assert res["n_randomised_states"] == 1 and res["unvisited_states"] == []
    ev = cmdp.evaluate_policy(s, a, tr, r, c, "s0", 0.9, res["policy"])
    assert ev["J_reward"] == pytest.approx(res["J_reward"]) and ev["J_cost"] == pytest.approx(res["J_cost"])


def _chain():
    """Three states; 'fast' pays more but costs more and drifts to a worse state; 'slow' is cheap."""
    states, actions = ["A", "B", "C"], ["fast", "slow"]
    trans = {
        ("A", "fast"): [("B", 0.7), ("C", 0.3)], ("A", "slow"): [("A", 0.6), ("B", 0.4)],
        ("B", "fast"): [("C", 0.8), ("B", 0.2)], ("B", "slow"): [("A", 0.5), ("B", 0.5)],
        ("C", "fast"): [("C", 1.0)], ("C", "slow"): [("A", 0.9), ("C", 0.1)],
    }
    reward = {("A", "fast"): 4.0, ("A", "slow"): 1.0, ("B", "fast"): 5.0, ("B", "slow"): 2.0, ("C", "fast"): 0.5, ("C", "slow"): 1.5}
    cost = {("A", "fast"): 3.0, ("A", "slow"): 0.5, ("B", "fast"): 4.0, ("B", "slow"): 0.5, ("C", "fast"): 2.0, ("C", "slow"): 1.0}
    return states, actions, trans, reward, cost


def test_lp_optimum_equals_the_best_mixture_of_deterministic_policies():
    states, actions, trans, rew, cost = _chain()
    gamma = 0.9
    pts = []
    for combo in itertools.product(actions, repeat=len(states)):
        pol = {s: {a: 1.0 if a == ac else 0.0 for a in actions} for s, ac in zip(states, combo)}
        ev = cmdp.evaluate_policy(states, actions, trans, rew, cost, "A", gamma, pol)
        pts.append((ev["J_cost"], ev["J_reward"]))
    for budget in (8.0, 14.0, 20.0, 26.0, 40.0):
        best = max([r for c, r in pts if c <= budget + 1e-9], default=None)
        # the achievable (J_c, J_r) set is the convex hull of the deterministic policies' points (occupancy polytope)
        hull = best
        for (c1, r1), (c2, r2) in itertools.combinations(pts, 2):
            if min(c1, c2) <= budget <= max(c1, c2) and c1 != c2:
                w = (budget - c1) / (c2 - c1)
                hull = max(hull if hull is not None else -1e18, r1 + w * (r2 - r1))
        res = cmdp.cmdp_occupancy_lp(states, actions, trans, rew, cost, "A", gamma, budget)
        if hull is None:
            assert res["status"] == "infeasible"
            continue
        assert res["status"] == "ok" and res["J_reward"] == pytest.approx(hull, abs=1e-6), budget
        assert res["J_reward"] >= (best if best is not None else -1e18) - 1e-9  # never worse than a deterministic policy
        ev = cmdp.evaluate_policy(states, actions, trans, rew, cost, "A", gamma, res["policy"])  # the extracted pi(a|s) realises it
        assert ev["J_reward"] == pytest.approx(res["J_reward"], abs=1e-6) and ev["J_cost"] == pytest.approx(res["J_cost"], abs=1e-6)
        assert res["J_cost"] <= budget + 1e-7 and res["n_randomised_states"] <= 1  # one constraint: at most one randomised state


def test_value_is_monotone_in_the_budget_and_concave():
    states, actions, trans, rew, cost = _chain()
    vals = [cmdp.cmdp_occupancy_lp(states, actions, trans, rew, cost, "A", 0.9, b)["J_reward"] for b in (10.0, 14.0, 18.0, 22.0, 26.0, 30.0)]
    assert all(b >= a - 1e-9 for a, b in zip(vals, vals[1:]))
    slopes = [(vals[i + 1] - vals[i]) for i in range(len(vals) - 1)]
    assert all(s2 <= s1 + 1e-7 for s1, s2 in zip(slopes, slopes[1:]))  # concave perturbation function: diminishing returns of budget


def test_infeasible_and_validation():
    states, actions, trans, rew, cost = _chain()
    res = cmdp.cmdp_occupancy_lp(states, actions, trans, rew, cost, "A", 0.9, 0.5)
    assert res["status"] == "infeasible" and res["min_expected_cost"] > 0.5
    s, a, tr, r, c = _one_step_mdp()
    with pytest.raises(ValueError):
        cmdp.cmdp_occupancy_lp(s, a, {k: v for k, v in tr.items() if k != ("s0", 1)}, r, c, "s0", 0.9, D)  # missing transition
    bad = dict(tr)
    bad[("s0", 0)] = [("end", 0.6)]
    with pytest.raises(ValueError):
        cmdp.cmdp_occupancy_lp(s, a, bad, r, c, "s0", 0.9, D)  # probabilities do not sum to 1
    with pytest.raises(ValueError):
        cmdp.cmdp_occupancy_lp(s, a, tr, r, c, {"s0": 0.5}, 0.9, D)  # mu0 not a distribution
    for g in (1.0, -0.1, float("nan")):
        with pytest.raises(ValueError):
            cmdp.cmdp_occupancy_lp(s, a, tr, r, c, "s0", g, D)
    with pytest.raises(ValueError):
        cmdp.evaluate_policy(s, a, tr, r, c, "s0", 0.9, {"s0": {0: 0.5, 1: 0.2, 2: 0.2}, "end": {0: 1.0}})


def test_expected_sa_converts_the_legacy_layout():
    tr = {("s", "a"): [("x", 0.25), ("y", 0.75)]}
    assert cmdp.expected_sa(tr, {("s", "a", "x"): 4.0, ("s", "a", "y"): 8.0}) == {("s", "a"): 7.0}


def test_legacy_lagrangian_sweep_is_deterministic_and_grid_limited_on_the_same_problem():
    s, a, tr, _r, _c = _one_step_mdp()
    rew3 = {("s0", x, "end"): R3[x] for x in a}
    cost3 = {("s0", x, "end"): C3[x] for x in a}
    legacy = shield.cmdp_value_iteration(s, a, tr, rew3, cost3, D, gamma=0.9)
    lp = cmdp.cmdp_occupancy_lp(s, a, tr, cmdp.expected_sa(tr, rew3), cmdp.expected_sa(tr, cost3), "s0", 0.9, D)
    assert legacy["selected"]["feasible"] and legacy["selected"]["expected_reward"] <= 5.0 + 1e-9  # a deterministic policy, <= 5
    assert lp["J_reward"] > legacy["selected"]["expected_reward"] + 1.2  # the LP policy (6.2667) is far better
