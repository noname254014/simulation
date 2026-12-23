"""DOC-02 section 14.11: dual decomposition, Jain / min-share, shortage rules, investment game."""

from __future__ import annotations

import math

import pytest

import coordination as co


# --------------------------------------------------------------------------- dual decomposition (document table, C)
def test_document_table_rows():
    res = co.dual_decomposition([6.0, 4.0], 8.0, eta=0.5)
    rows = {h[0]: h for h in res["history"]}
    expect = {1: (0.0, (6.0, 4.0), 10.0, 1.0), 2: (1.0, (5.5, 3.5), 9.0, 1.5), 3: (1.5, (5.25, 3.25), 8.5, 1.75),
              4: (1.75, (5.125, 3.125), 8.25, 1.875), 8: (1.984375, (5.0078125, 3.0078125), 8.015625, 1.9921875)}
    for k, (lam, x, total, nxt) in expect.items():
        assert rows[k][1] == pytest.approx(lam) and rows[k][2] == pytest.approx(x)
        assert rows[k][3] == pytest.approx(total) and rows[k][4] == pytest.approx(nxt)
    assert round(rows[8][1], 4) == 1.9844 and round(rows[8][3], 4) == 8.0156  # as printed in the document


def test_converges_to_the_exact_solution_with_cost_2():
    res = co.dual_decomposition([6.0, 4.0], 8.0)
    assert res["converged"] and res["lam"] == pytest.approx(2.0, abs=1e-9)
    assert res["x"] == pytest.approx([5.0, 3.0], abs=1e-9) and res["cost"] == pytest.approx(2.0, abs=1e-8)
    exact = co.solve_resource_qp([6.0, 4.0], 8.0)
    assert exact["lam"] == 2.0 and exact["x"] == [5.0, 3.0] and exact["cost"] == 2.0 and exact["binding"]


def test_error_halves_every_round_and_closed_form():
    res = co.dual_decomposition([6.0, 4.0], 8.0, iters=12, tol=0.0)
    errs = [abs(h[1] - 2.0) for h in res["history"]]
    assert all(errs[i + 1] / errs[i] == pytest.approx(0.5) for i in range(len(errs) - 1))
    assert co.dual_contraction_factor(0.5, n=2) == 0.5
    for k in (1, 2, 3, 4, 8):  # 1-based: lambda_k = 2 (1 - 2^-(k-1)); the document's 2(1 - 2^-k) counts k from 0
        assert co.lambda_closed_form(k, [6.0, 4.0], 8.0, 0.5) == pytest.approx(2.0 * (1.0 - 2.0 ** (-(k - 1))))
        assert res["history"][k - 1][1] == pytest.approx(co.lambda_closed_form(k, [6.0, 4.0], 8.0, 0.5))


def test_shadow_price_is_the_marginal_value_of_one_more_unit():
    assert co.marginal_value([6.0, 4.0], 8.0) == pytest.approx(2.0, rel=1e-6)
    assert co.solve_resource_qp([6.0, 4.0], 7.0)["cost"] == pytest.approx(4.5)  # lam = 3: x = (4.5, 2.5)
    assert co.solve_resource_qp([6.0, 4.0], 9.0)["cost"] == pytest.approx(0.5)


def test_slack_constraint_has_zero_price_and_clipped_sector():
    slack = co.solve_resource_qp([6.0, 4.0], 12.0)
    assert slack["lam"] == 0.0 and slack["x"] == [6.0, 4.0] and not slack["binding"]
    assert co.dual_decomposition([6.0, 4.0], 12.0)["lam"] == 0.0  # projected on [0, inf): the price never goes negative
    clipped = co.solve_resource_qp([10.0, 1.0], 6.0)  # sector 2 is switched off: x_2 = max(0, 1 - lam/2) = 0
    assert clipped["x"] == pytest.approx([6.0, 0.0]) and clipped["lam"] == pytest.approx(8.0) and clipped["active"] == [True, False]
    dual = co.dual_decomposition([10.0, 1.0], 6.0, eta=0.5, iters=400)
    assert dual["converged"] and dual["x"] == pytest.approx([6.0, 0.0], abs=1e-8)


def test_waterfilling_kkt_and_agreement_with_dual_ascent_on_random_problems():
    import random

    rng = random.Random(11)
    for _ in range(40):
        n = rng.randint(2, 6)
        a = [rng.uniform(0.0, 10.0) for _ in range(n)]
        w = [rng.uniform(0.5, 3.0) for _ in range(n)]
        B = rng.uniform(0.1, 0.9) * sum(a)
        sol = co.solve_resource_qp(a, B, w)
        assert sum(sol["x"]) == pytest.approx(B, rel=1e-10)
        assert sol["x"] == pytest.approx(co.sector_response(sol["lam"], a, w))  # best responses at the shadow price
        eta = 0.9 * 4.0 / sum(1.0 / c for c in w)  # inside the convergence range 0 < eta < 4 / sum(1/c)
        dual = co.dual_decomposition(a, B, eta=eta, iters=20000, tol=1e-13, weights=w)
        assert dual["converged"] and dual["x"] == pytest.approx(sol["x"], abs=1e-6)


def test_step_size_range_and_divergence_is_reported():
    assert co.dual_contraction_factor(1.0, n=2) == 0.0 and co.dual_contraction_factor(2.0, n=2) == -1.0
    bad = co.dual_decomposition([6.0, 4.0], 8.0, eta=2.5, iters=60)  # |rho| = 1.5 > 1
    assert not bad["converged"] and bad["iterations"] == 60


def test_zero_budget_returns_the_smallest_price_and_validation():
    z = co.solve_resource_qp([6.0, 4.0], 0.0)
    assert z["x"] == [0.0, 0.0] and z["lam"] == 12.0
    for bad in (dict(a=[], B=1.0), dict(a=[1.0, -1.0], B=1.0), dict(a=[1.0], B=-1.0), dict(a=[1.0], B=math.nan)):
        with pytest.raises(ValueError):
            co.solve_resource_qp(bad["a"], bad["B"])
    with pytest.raises(ValueError):
        co.dual_decomposition([1.0], 1.0, eta=0.0)
    with pytest.raises(ValueError):
        co.solve_resource_qp([1.0, 2.0], 1.0, weights=[1.0, 0.0])
    with pytest.raises(ValueError):
        co.sector_response(-1.0, [1.0])


# --------------------------------------------------------------------------- fairness
def test_jain_and_min_share_document_example():
    rep = co.fairness_report([0.9, 0.8, 0.4], ["north", "centre", "south"])
    assert rep["sum"] == pytest.approx(2.10) and rep["sum_sq"] == pytest.approx(1.61)
    assert rep["jain"] == pytest.approx(0.9130, abs=5e-5) and rep["min_share"] == 0.4 and rep["worst"] == "south"
    assert rep["jain"] > 0.9 and rep["min_share"] < 0.5  # high J hides the worst-off zone: both numbers are reported


def test_jain_limits_and_scale_invariance():
    assert co.jain_index([3.0, 3.0, 3.0]) == pytest.approx(1.0)
    assert co.jain_index([1.0, 0.0, 0.0, 0.0]) == pytest.approx(0.25)  # 1/n
    assert co.jain_index([0.9, 0.8, 0.4]) == pytest.approx(co.jain_index([9.0, 8.0, 4.0]))
    for bad in ([], [0.0, 0.0], [-1.0, 1.0], [math.nan]):
        with pytest.raises(ValueError):
            co.jain_index(bad)
    with pytest.raises(ValueError):
        co.fairness_report([1.0, 2.0], ["only one"])


def test_shortage_rules():
    d = [6.0, 4.0]
    assert co.allocate_shortage(d, 8.0, "proportional") == pytest.approx([4.8, 3.2])
    assert co.allocate_shortage(d, 8.0, "equal_share_capped") == pytest.approx([4.0, 4.0])
    assert co.allocate_shortage(d, 8.0, "equal_loss_capped") == pytest.approx([5.0, 3.0])  # = the resource-QP optimum
    for rule in ("proportional", "equal_share_capped", "equal_loss_capped"):
        x = co.allocate_shortage([6.0, 1.0, 3.0], 5.0, rule)
        assert sum(x) == pytest.approx(5.0) and all(0.0 <= xi <= di + 1e-12 for xi, di in zip(x, [6.0, 1.0, 3.0]))
        assert co.allocate_shortage([6.0, 1.0, 3.0], 20.0, rule) == [6.0, 1.0, 3.0]  # no shortage: everybody served in full
    capped = co.allocate_shortage([6.0, 1.0, 3.0], 5.0, "equal_share_capped")
    assert capped == pytest.approx([2.0, 1.0, 2.0])  # the small demand is met in full, the rest share equally
    loss = co.allocate_shortage([6.0, 1.0, 3.0], 5.0, "equal_loss_capped")
    assert loss == pytest.approx([4.0, 0.0, 1.0], abs=1e-9)  # equal loss mu = 2 (9 - 2 mu = 5); the small sector loses at most its demand
    # the equal-share rule maximises the smallest allocation
    assert min(capped) >= min(co.allocate_shortage([6.0, 1.0, 3.0], 5.0, "proportional")) - 1e-12
    with pytest.raises(ValueError):
        co.allocate_shortage([1.0], 1.0, "lottery")
    with pytest.raises(ValueError):
        co.allocate_shortage([1.0, -1.0], 1.0)


# --------------------------------------------------------------------------- investment game
def test_investment_game_document_numbers():
    g = co.investment_game(10.0, 5.0, 0.5)
    assert g["b_nash"] == 2.0 and g["b_social"] == 3.0 and g["ratio"] == pytest.approx(1.0 / 1.5)
    assert g["welfare_nash"] == pytest.approx(40.0) and g["welfare_social"] == pytest.approx(45.0)
    assert g["loss_pct"] == pytest.approx(11.11, abs=5e-3) and g["subsidy"] == 5.0 and g["b_with_subsidy"] == 3.0
    assert g["under_investment"]


def test_nash_and_social_optimum_by_brute_force():
    beta, c, eps = 10.0, 5.0, 0.5
    grid = [i * 0.001 for i in range(0, 6001)]
    # Nash: for every opponent level the best response is beta/c (dominant strategy)
    for other in (0.0, 1.0, 5.0):
        br = max(grid, key=lambda b: co.operator_benefit(0, [b, other], beta, c, eps))
        assert br == pytest.approx(2.0, abs=1e-3) and co.best_response(other, beta, c, eps) == 2.0
    # social optimum: maximise W over the symmetric diagonal
    soc = max(grid, key=lambda b: co.welfare([b, b], beta, c, eps))
    assert soc == pytest.approx(3.0, abs=1e-3)
    # the subsidised game's equilibrium is the social optimum
    br_sub = max(grid, key=lambda b: co.operator_benefit(0, [b, 3.0], beta, c, eps, subsidy=5.0))
    assert br_sub == pytest.approx(3.0, abs=1e-3)


def test_externality_scaling_and_n_player_generalisation():
    for eps in (0.0, 0.25, 0.5, 1.0):
        g = co.investment_game(10.0, 5.0, eps)
        assert g["ratio"] == pytest.approx(1.0 / (1.0 + eps))
    flat = co.investment_game(10.0, 5.0, 0.0)
    assert flat["b_nash"] == flat["b_social"] and flat["loss_pct"] == 0.0 and not flat["under_investment"]
    g4 = co.investment_game(10.0, 5.0, 0.5, n=4)
    assert g4["b_social"] == pytest.approx(10.0 * (1 + 3 * 0.5) / 5.0) and g4["subsidy"] == pytest.approx(15.0)
    assert g4["b_with_subsidy"] == pytest.approx(g4["b_social"]) and g4["loss_pct"] > co.investment_game(10.0, 5.0, 0.5)["loss_pct"]
    for bad in (dict(beta=0.0, c=5.0, eps=0.5), dict(beta=10.0, c=-1.0, eps=0.5), dict(beta=10.0, c=5.0, eps=1.5)):
        with pytest.raises(ValueError):
            co.investment_game(**bad)
    with pytest.raises(ValueError):
        co.investment_game(10.0, 5.0, 0.5, n=1)
