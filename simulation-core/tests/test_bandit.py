"""DOC-02 section 14.3: LinUCB / Thompson baseline, masks, discounting, reset, pseudo-regret table (CRN)."""

from __future__ import annotations

import math

import numpy as np
import pytest

import bandit as bd


def _phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _hand_example(policy: str = "linucb", **kw) -> bd.LinearBandit:
    b = bd.LinearBandit(2, 2, policy, **kw)
    for x, r in (((1, 0), 1.0), ((0, 1), 0.0), ((1, 1), 1.0)):
        b.update(0, x, r)
    for x, r in (((1, 0), 0.2), ((0, 1), 0.8)):
        b.update(1, x, r)
    return b


def test_hand_example_of_the_document():
    b = _hand_example(alpha=1.0)
    assert b.A[0] == pytest.approx(np.array([[3.0, 1.0], [1.0, 3.0]])) and b.b[0] == pytest.approx([2.0, 1.0])
    assert b.A[1] == pytest.approx(2 * np.eye(2)) and b.b[1] == pytest.approx([0.2, 0.8])
    assert b.theta_hat(0) == pytest.approx([0.625, 0.125]) and b.theta_hat(1) == pytest.approx([0.1, 0.4])
    sc = b.scores([1.0, 0.5])
    assert sc["mean"] == pytest.approx([0.6875, 0.3000]) and sc["q"] == pytest.approx([0.34375, 0.625])
    assert sc["score"] == pytest.approx([1.2738, 1.0906], abs=5e-5)
    assert b.select([1.0, 0.5]) == 0


def test_thompson_probability_of_choosing_arm_1_matches_phi_of_the_document():
    b = _hand_example("thompson", v=0.5, seed=3)
    p_theory = _phi((0.6875 - 0.3) / (0.5 * math.sqrt(0.34375 + 0.625)))
    assert p_theory == pytest.approx(0.7845, abs=5e-5)  # Phi(0.7874)
    n = 8000
    wins = sum(b.select([1.0, 0.5], step=s) == 0 for s in range(n))
    assert wins / n == pytest.approx(p_theory, abs=0.015)


def test_theory_backed_alpha():
    assert bd.linucb_alpha(0.05) == pytest.approx(2.358, abs=5e-4)
    for bad in (0.0, 1.0, float("nan")):
        with pytest.raises(ValueError):
            bd.linucb_alpha(bad)


def test_sherman_morrison_keeps_the_inverse_exact():
    rng = np.random.default_rng(0)
    b = bd.LinearBandit(3, 4, lam=2.0)
    ref_a = [2.0 * np.eye(4) for _ in range(3)]
    for _ in range(200):
        arm, x = int(rng.integers(0, 3)), rng.standard_normal(4)
        b.update(arm, x, float(rng.standard_normal()))
        ref_a[arm] += np.outer(x, x)
    for k in range(3):
        assert b.A[k] == pytest.approx(ref_a[k], rel=1e-12)
        assert b.A_inv[k] == pytest.approx(np.linalg.inv(ref_a[k]), rel=1e-9, abs=1e-12)
    assert sum(b.counts) == 200 and b.step == 200


def test_matches_the_legacy_direct_solve_class_decision_for_decision():
    rng = np.random.default_rng(5)
    new, old = bd.LinearBandit(4, 3, alpha=1.0), bd.LinUCB(4, 3, alpha=1.0)
    theta = rng.standard_normal((4, 3))
    for _ in range(150):
        x = rng.standard_normal(3)
        a_new, a_old = new.select(x), old.select(list(x))
        assert a_new == a_old
        r = float(theta[a_new] @ x + 0.1 * rng.standard_normal())
        new.update(a_new, x, r)
        old.update(a_old, list(x), r)


def test_mask_ties_and_ranking():
    b = bd.LinearBandit(4, 2)
    assert b.select([1.0, 0.0]) == 0  # all scores equal: smallest index
    assert b.select([1.0, 0.0], allowed=[3, 2]) == 2  # ... among the allowed arms
    for _ in range(30):
        b.update(0, [1.0, 0.0], 5.0)  # arm 0 becomes clearly the best
    assert b.select([1.0, 0.0]) == 0 and b.select([1.0, 0.0], allowed=[1, 2, 3]) == 1  # a masked arm never wins
    assert b.top_n([1.0, 0.0], 3) == [0, 1, 2] and b.top_n([1.0, 0.0], 10) == [0, 1, 2, 3] and b.top_n([1.0, 0.0], 0) == []
    assert b.top_n([1.0, 0.0], 2, allowed=[3, 2]) == [2, 3]
    for bad in ([], [7], [-1]):
        with pytest.raises(ValueError):
            b.select([1.0, 0.0], allowed=bad)


def test_thompson_streams_are_keyed_by_cortex_arm_and_step():
    a = _hand_example("thompson", seed=1)
    x = [1.0, 0.5]
    s0 = a.scores(x, step=5)["score"]
    assert a.scores(x, step=5)["score"] == s0 and a.scores(x, step=6)["score"] != s0
    assert a.scores(x, allowed=[1], step=5)["score"][0] == s0[1]  # removing arm 0 does not move arm 1's draw (CRN property)
    other = _hand_example("thompson", seed=1, cortex="cortex1")
    assert other.scores(x, step=5)["score"] != s0 and _hand_example("thompson", seed=2).scores(x, step=5)["score"] != s0
    assert bd.stream_seed(1, "c", 0, 3) == bd.stream_seed(1, "c", 0, 3) != bd.stream_seed(1, "c", 1, 3)


def test_discounted_update_formula_and_bounded_memory():
    g, lam = 0.9, 1.0
    b = bd.LinearBandit(1, 2, gamma_d=g, lam=lam)
    x1, x2 = np.array([1.0, 0.0]), np.array([0.0, 2.0])
    b.update(0, x1, 1.0)
    a1 = g * np.eye(2) + np.outer(x1, x1) + (1 - g) * np.eye(2)
    assert b.A[0] == pytest.approx(a1) and b.b[0] == pytest.approx([1.0, 0.0])
    b.update(0, x2, 3.0)
    assert b.A[0] == pytest.approx(g * a1 + np.outer(x2, x2) + (1 - g) * np.eye(2)) and b.b[0] == pytest.approx([g * 1.0, 6.0])
    assert b.A_inv[0] == pytest.approx(np.linalg.inv(b.A[0]))
    for _ in range(500):
        b.update(0, [1.0, 0.0], 0.0)
    assert b.A[0][0, 0] == pytest.approx(1.0 / (1 - g) + 1.0, abs=1e-6)  # fixed point of A <- g A + 1 + (1-g): bounded, no unbounded growth
    assert b.b[0][1] < 1e-6  # old reward evidence decays geometrically


def test_discounting_and_reset_recover_from_a_regime_change():
    def post_change_regret(gamma: float, reset: bool, seed: int, flip: int = 1000, horizon: int = 2000) -> float:
        env = bd.crn_environment(seed, horizon=horizon)
        th, ctx, noise = env["theta"].copy(), env["contexts"], env["noise"]
        b = bd.LinearBandit(5, 5, alpha=1.0, gamma_d=gamma, seed=seed)
        reg = 0.0
        for t in range(horizon):
            if t == flip:
                th = th[::-1].copy()  # arms swap parameters: a hard change of regime
                if reset:
                    b.reset()  # what the CUSUM alarm (section 14.9.4) triggers
            m = th @ ctx[t]
            a = b.select(ctx[t])
            reg += (m.max() - m[a]) if t >= flip else 0.0
            b.update(a, ctx[t], float(m[a] + noise[t, a]))
        return reg

    seeds = range(6)
    stationary = np.mean([post_change_regret(1.0, False, s) for s in seeds])
    discounted = np.mean([post_change_regret(0.98, False, s) for s in seeds])
    reset = np.mean([post_change_regret(1.0, True, s) for s in seeds])
    assert discounted < 0.6 * stationary  # forgetting helps when the world moves (measured ~ 134 vs 466)
    assert reset < 0.1 * stationary  # a reset at a known change point is best (measured ~ 11)


def test_reset_restores_the_prior_and_keeps_the_step_counter():
    b = _hand_example()
    b.reset(0)
    assert b.A[0] == pytest.approx(np.eye(2)) and b.b[0] == pytest.approx([0.0, 0.0]) and b.counts[0] == 0
    assert b.b[1] == pytest.approx([0.2, 0.8]) and b.step == 5  # arm 1 untouched, step kept (RNG keys stay unique)
    b.reset()
    assert b.b == pytest.approx(np.zeros((2, 2))) and b.A_inv[1] == pytest.approx(np.eye(2))
    with pytest.raises(ValueError):
        b.reset(2)


def test_validation():
    for kw in (dict(n_arms=0, dim=2), dict(n_arms=2, dim=0), dict(n_arms=2, dim=2, policy="ucb2"), dict(n_arms=2, dim=2, alpha=-1.0),
               dict(n_arms=2, dim=2, v=float("nan")), dict(n_arms=2, dim=2, lam=0.0), dict(n_arms=2, dim=2, gamma_d=0.0), dict(n_arms=2, dim=2, gamma_d=1.5)):
        with pytest.raises(ValueError):
            bd.LinearBandit(**kw)
    b = bd.LinearBandit(2, 2)
    for x in ([1.0], [1.0, float("nan")], [1.0, 2.0, 3.0]):
        with pytest.raises(ValueError):
            b.select(x)
    with pytest.raises(ValueError):
        b.update(0, [1.0, 1.0], float("inf"))
    with pytest.raises(ValueError):
        b.update(5, [1.0, 1.0], 1.0)


# --------------------------------------------------------------------------- pseudo-regret table (CRN)
def test_crn_environment_is_reproducible_and_unit_norm():
    a, b = bd.crn_environment(3), bd.crn_environment(3)
    assert all(np.array_equal(a[k], b[k]) for k in ("theta", "contexts", "noise", "u", "explore_arm", "random_arm"))
    assert np.linalg.norm(a["theta"], axis=1) == pytest.approx(1.0) and np.linalg.norm(a["contexts"], axis=1) == pytest.approx(1.0)
    assert not np.array_equal(a["theta"], bd.crn_environment(4)["theta"])
    raw = bd.crn_environment(3, unit_norm=False)
    assert abs(np.linalg.norm(raw["theta"][0]) - 1.0) > 1e-3
    c1 = bd.simulate_pseudo_regret(a, "linucb")
    assert np.array_equal(c1, bd.simulate_pseudo_regret(a, "linucb")) and np.all(np.diff(c1) >= -1e-12)  # deterministic, non-decreasing
    with pytest.raises(ValueError):
        bd.simulate_pseudo_regret(a, "softmax")


def test_pseudo_regret_table_of_the_document():
    marks = (249, 499, 999, 1999)
    doc = {
        "linucb": (10.9, 11.6, 12.2, 12.9),
        "thompson": (32.9, 39.6, 46.2, 53.1),
        "eps_greedy": (26.1, 40.4, 67.0, 120.0),
        "random": (130.1, 261.7, 523.5, 1045.6),
    }
    seeds = range(12)
    mean = {}
    for alg in doc:
        curves = np.array([bd.simulate_pseudo_regret(bd.crn_environment(s), alg) for s in seeds])
        mean[alg] = curves.mean(axis=0)[list(marks)]
    tol = {"linucb": 2.0, "thompson": 5.0, "eps_greedy": 6.0, "random": 80.0}  # ~ 4 standard errors with 12 seeds
    for alg, row in doc.items():
        assert all(abs(m - d) < tol[alg] for m, d in zip(mean[alg], row)), (alg, mean[alg], row)
    assert mean["linucb"][3] < mean["thompson"][3] < mean["eps_greedy"][3] < mean["random"][3]
    ratio = {a: mean[a][3] / mean[a][1] for a in mean}  # t = 2000 over t = 500: sqrt(T) -> 2.0, linear -> 4.0
    assert ratio["linucb"] < 1.3 and 1.1 < ratio["thompson"] < 1.6  # sub-linear (doc 1.11 and 1.34)
    assert ratio["eps_greedy"] > 2.4 and ratio["random"] == pytest.approx(4.0, rel=0.05)
