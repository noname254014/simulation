"""DOC-02 sections 14.1, 14.6, 14.7: reward and menu, gated modulated cell + three-factor plasticity, ablation protocol."""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy import stats

import bandit
import cortex as cx


# --------------------------------------------------------------------------- 14.1 reward and action menu
def test_multi_sector_reward_and_validation():
    r = cx.multi_sector_reward({"traffic": 20.0, "flood": 5.0}, {"traffic": 100.0, "flood": 50.0}, {"traffic": 0.6, "flood": 0.4})
    assert r["reward"] == pytest.approx(-(0.6 * 0.2 + 0.4 * 0.1)) and r["components"] == pytest.approx({"flood": -0.04, "traffic": -0.12})
    assert cx.multi_sector_reward({"a": -4.0}, {"a": 2.0}, {"a": 1.0})["reward"] == pytest.approx(2.0)  # an improvement is a positive reward
    base = ({"a": 1.0, "b": 1.0}, {"a": 1.0, "b": 1.0})
    for w in ({"a": 0.7, "b": 0.7}, {"a": 1.5, "b": -0.5}, {"a": 1.0}, {"a": 0.5, "c": 0.5}):
        with pytest.raises(ValueError):
            cx.multi_sector_reward(base[0], base[1], w)
    with pytest.raises(ValueError):
        cx.multi_sector_reward({"a": 1.0}, {"a": 0.0}, {"a": 1.0})  # J_ref must be positive (it is the baseline run's scale)
    with pytest.raises(ValueError):
        cx.multi_sector_reward({"a": float("nan")}, {"a": 1.0}, {"a": 1.0})


def test_action_menu_and_static_mask():
    menu = cx.build_action_menu({"pump": [10, 20], "signal": ["fixed", "max-pressure", "offset"], "gate": [1]})
    assert [m["lever"] for m in menu] == ["gate", "pump", "pump", "signal", "signal", "signal"] and [m["index"] for m in menu] == list(range(6))
    assert cx.build_action_menu({"gate": [1], "signal": ["a"], "pump": [1]}) == cx.build_action_menu({"pump": [1], "signal": ["a"], "gate": [1]})  # stable arm ids
    mask = cx.static_mask(menu, enabled={"pump", "signal"}, cooldown={"signal"}, exhausted=set())
    assert mask.tolist() == [False, True, True, False, False, False]  # package off (gate) / cooling down (signal)
    assert not cx.static_mask(menu, {"pump"}, exhausted={"pump"}).any()
    with pytest.raises(ValueError):
        cx.build_action_menu({"x": list(range(65))})
    assert len(cx.build_action_menu({"x": list(range(64))})) == 64
    with pytest.raises(ValueError):
        cx.build_action_menu({"x": []})


# --------------------------------------------------------------------------- 14.6 cell and plasticity
def test_scalar_cell_example_of_the_document():
    f, i, ct = 1 / (1 + math.exp(-0.4)), 1 / (1 + math.exp(0.2)), math.tanh(0.8)
    assert (f, i, ct) == pytest.approx((0.5987, 0.4502, 0.6640), abs=5e-5)
    assert float(cx.cell_update(0.5, f, i, ct, 0.8)) == pytest.approx(0.5385, abs=5e-5)


def test_three_factor_plasticity_table_of_the_document():
    e, omega = 0.0, 0.0
    rows = []
    for pre, post, M in ((1, 1, 0.0), (0, 1, 0.5), (1, 0, 1.0)):
        e = cx.eligibility_update(e, pre, post, gamma_e=0.9)
        omega = cx.plasticity_update(omega, M, e, eta=0.1, lam_omega=0.0)
        rows.append((e, 0.1 * M * e, omega))
    flat = [v for row in rows for v in row]
    assert flat == pytest.approx([1.0, 0.0, 0.0, 0.9, 0.045, 0.045, 0.81, 0.081, 0.126], abs=1e-12)
    # step 2: simultaneous correlation pre * post = 1 * 0 = 0, yet the trace (0.81) lets the late reward reinforce the edge -- pure Hebb cannot
    hebb_step2 = 1 * 0
    assert hebb_step2 == 0 and rows[2][1] > 0.0


def test_plasticity_is_clipped_decays_and_validates():
    assert cx.plasticity_update(0.49, 1.0, 1.0, eta=0.5, lam_omega=0.0) == 0.5  # clip at omega_max
    assert cx.plasticity_update(-0.49, -1.0, 1.0, eta=0.5, lam_omega=0.0) == -0.5
    assert cx.plasticity_update(0.4, 0.0, 0.0, eta=0.1, lam_omega=0.25) == pytest.approx(0.3)  # (1 - lambda) omega
    with pytest.raises(ValueError):
        cx.plasticity_update(0.0, 0.0, 0.0, 0.1, 0.0, omega_max=1.0)  # omega_max < 1 is required
    assert cx.third_factor(5.0, 2.0) == 1.0 and cx.third_factor(-5.0, 2.0) == -1.0 and cx.third_factor(1.0, 4.0) == 0.25
    for bad in ((1.0, 0.0), (float("nan"), 1.0)):
        with pytest.raises(ValueError):
            cx.third_factor(*bad)


def test_modulation_gain_is_bounded_and_monotone():
    w = [1.0, 1.0, 1.0]
    lo = cx.modulation_gain([-50.0, -50.0, -50.0], w, 0.0)
    hi = cx.modulation_gain([50.0, 50.0, 50.0], w, 0.0)
    assert lo == pytest.approx(0.5, abs=1e-12) and hi == pytest.approx(1.5, abs=1e-12)
    assert cx.modulation_gain([0.0, 0.0, 0.0], w, 0.0) == pytest.approx(1.0)  # sigma(0) = 1/2
    gains = [cx.modulation_gain([0.0, 1.0 - T, 0.0], w, 0.0) for T in (1.0, 0.7, 0.4, 0.1)]
    assert all(a < b for a, b in zip(gains, gains[1:]))  # lower confidence -> larger gain (faster adaptation)
    with pytest.raises(ValueError):
        cx.modulation_gain([0.0], [1.0, 1.0], 0.0)
    with pytest.raises(ValueError):
        cx.modulation_gain([0.0], [1.0], 0.0, m_min=2.0, m_max=1.0)


def test_cell_state_bound_and_parameter_count():
    assert cx.cell_bound() == pytest.approx(15.0) and cx.n_parameters(32, 32, 32) == {"weights": 12288, "biases": 128}
    c = 0.0
    for k in range(1, 400):  # worst case: f = f_max, i = c~ = 1, m = m_max  ->  c_k = 15 (1 - 0.9^k)
        c = float(cx.cell_update(c, 0.9, 1.0, 1.0, 1.5))
        assert c < 15.0 + 1e-12
    assert c == pytest.approx(15.0, abs=1e-9)
    with pytest.raises(ValueError):
        cx.cell_bound(1.0, 1.5)


REL = {"power": [(0, 1), (0, 2)], "water": [(1, 2)]}


def _run(cell, steps=12, seed=0, third=0.5):
    rng = np.random.default_rng(seed)
    outs = []
    for k in range(steps):
        outs.append(cell.step(rng.standard_normal((3, 2)), u=0.3, T=0.6, rho=0.2, third=third)["h"])
    return np.array(outs)


def test_graph_cell_is_bounded_even_under_adversarial_inputs():
    g = cx.GatedModulatedGraphCell(3, REL, d_x=2, d_a=3, d_h=4, seed=1)
    rng = np.random.default_rng(0)
    peak_c = peak_h = peak_w = 0.0
    for k in range(400):
        out = g.step(rng.standard_normal((3, 2)) * 1e4, u=5.0, T=0.0, rho=5.0, third=1.0, m_override=1.5)
        peak_c, peak_h = max(peak_c, np.abs(out["c"]).max()), max(peak_h, np.abs(out["h"]).max())
        peak_w = max(peak_w, max(abs(v) for v in g.omega.values()))
    assert peak_c < cx.cell_bound() and peak_h < 1.0 and peak_w <= 0.5  # |c| < 15, h in (-1, 1), omega in [-0.5, 0.5]
    assert np.all(np.isfinite(out["h"]))


def test_fast_weights_reset_every_run_so_runs_are_reproducible():
    g = cx.GatedModulatedGraphCell(3, REL, 2, 3, 4, seed=2)
    first = _run(g)
    assert any(abs(v) > 0.0 for v in g.omega.values())  # plasticity did something
    g.reset_run()
    assert all(v == 0.0 for v in g.omega.values()) and all(v == 0.0 for v in g.trace.values()) and not g.c.any() and not g.h.any()
    assert _run(g) == pytest.approx(first, abs=0.0)  # identical after the reset: nothing leaks between runs
    assert _run(cx.GatedModulatedGraphCell(3, REL, 2, 3, 4, seed=2)) == pytest.approx(first, abs=0.0)  # and across instances (named RNG streams)
    assert not np.allclose(_run(cx.GatedModulatedGraphCell(3, REL, 2, 3, 4, seed=3)), first)


def test_ablation_switches_isolate_the_two_mechanisms():
    a5 = cx.GatedModulatedGraphCell(3, REL, 2, 3, 4, seed=4)
    no_mod = cx.GatedModulatedGraphCell(3, REL, 2, 3, 4, seed=4, modulate=False)  # A3: m == 1
    no_plast = cx.GatedModulatedGraphCell(3, REL, 2, 3, 4, seed=4, plastic=False)  # A4: omega stays 0
    eta0 = cx.GatedModulatedGraphCell(3, REL, 2, 3, 4, seed=4, eta=0.0)  # A4 via eta = 0
    base = cx.GatedModulatedGraphCell(3, REL, 2, 3, 4, seed=4, modulate=False, plastic=False)  # A2
    X = np.ones((3, 2))
    assert no_mod.step(X, u=3.0, T=0.0, rho=1.0)["m"] == 1.0 and base.step(X)["m"] == 1.0
    assert a5.step(X, u=3.0, T=0.0, rho=1.0)["m"] != 1.0
    for cell in (no_plast, eta0, base):
        for _ in range(5):
            cell.step(X, third=1.0)
        assert all(v == 0.0 for v in cell.omega.values())  # no fast-weight learning
    for _ in range(5):
        a5.step(X, third=1.0)
        no_mod.step(X, third=1.0)
    assert any(v != 0.0 for v in a5.omega.values()) and any(v != 0.0 for v in no_mod.omega.values())
    still = cx.GatedModulatedGraphCell(3, REL, 2, 3, 4, seed=4)
    for _ in range(5):
        still.step(X)  # no third factor (no reward signal yet): no plasticity either
    assert all(v == 0.0 for v in still.omega.values())


def test_graph_cell_is_permutation_equivariant_and_drops_empty_relation_terms():
    g = cx.GatedModulatedGraphCell(3, REL, 2, 3, 4, seed=5)
    X = np.random.default_rng(6).standard_normal((3, 2))
    h = g.step(X)["h"]
    perm = np.array([2, 0, 1])  # old node i -> new index perm[i]
    relp = {r: [(int(perm[u]), int(perm[v])) for u, v in e] for r, e in REL.items()}
    gp = cx.GatedModulatedGraphCell(3, relp, 2, 3, 4, seed=5)
    gp.U, gp.b, gp.W, gp.w_m, gp.b_m = g.U, g.b, g.W, g.w_m, g.b_m  # same weights, relabelled graph
    Xp = np.empty_like(X)
    Xp[perm] = X
    assert gp.step(Xp)["h"][perm] == pytest.approx(h, abs=1e-12)
    lone = cx.GatedModulatedGraphCell(3, {"power": []}, 2, 3, 4, seed=5)  # no neighbours anywhere: a = 0, no division by zero
    assert np.all(np.isfinite(lone.step(X)["h"]))


def test_graph_cell_validation():
    with pytest.raises(ValueError):
        cx.GatedModulatedGraphCell(3, {"r": [(0, 3)]}, 2, 3, 4)
    with pytest.raises(ValueError):
        cx.GatedModulatedGraphCell(3, REL, 2, 3, 4, f_max=1.0)
    with pytest.raises(ValueError):
        cx.GatedModulatedGraphCell(3, REL, 2, 3, 4, omega_max=1.0)
    g = cx.GatedModulatedGraphCell(3, REL, 2, 3, 4)
    for bad in (np.ones((2, 2)), np.full((3, 2), np.nan)):
        with pytest.raises(ValueError):
            g.step(bad)


# --------------------------------------------------------------------------- 14.7 ablation protocol
def test_sample_size_table_of_the_document():
    table = {0.2: (199, 265, 296), 0.3: (90, 119, 134), 0.5: (34, 44, 51), 0.8: (15, 19, 22)}
    for dz, row in table.items():
        assert (cx.paired_sample_size(dz, 0.05, 0.80), cx.paired_sample_size(dz, 0.05, 0.90), cx.paired_sample_size(dz, 0.01, 0.80)) == row
    assert cx.normal_approx_sample_size(0.5) == pytest.approx(31.4, abs=0.05) and cx.normal_approx_sample_size(0.5) < 34  # optimistic
    n = cx.paired_sample_size(0.5)
    assert cx.paired_t_power(n, 0.5) >= 0.80 > cx.paired_t_power(n - 1, 0.5)  # exactly the smallest n
    assert cx.paired_t_power(34, 0.0) == pytest.approx(0.05)  # no effect: the nominal level
    for bad in ((0.0,), (0.5, 1.5), (0.5, 0.05, 1.0)):
        with pytest.raises(ValueError):
            cx.paired_sample_size(*bad)


def test_time_budget_table_of_the_document():
    for hours, n, cpu, wall in ((2, 34, 13.6, 4.9), (2, 90, 36.0, 12.9), (2, 199, 79.6, 28.4), (24, 34, 163.2, 58.3), (24, 90, 432.0, 154.3), (24, 199, 955.2, 341.1)):
        b = cx.rtf_budget(n, hours)
        assert b["runs"] == 2 * n and b["cpu_hours"] == pytest.approx(cpu) and b["wall_hours"] == pytest.approx(wall, abs=0.05)
    with pytest.raises(ValueError):
        cx.rtf_budget(0, 2)


def test_paired_statistics_agree_with_scipy_and_are_deterministic():
    rng = np.random.default_rng(0)
    a, b = rng.normal(10.0, 1.0, 40), rng.normal(9.5, 1.0, 40)
    D = cx.paired_differences(a, b)
    assert D == pytest.approx(a - b)
    s = cx.paired_t_summary(D, alpha=0.05)
    ref = stats.ttest_rel(a, b)
    assert s["t"] == pytest.approx(ref.statistic) and s["p"] == pytest.approx(ref.pvalue) and s["dz"] == pytest.approx(D.mean() / D.std(ddof=1))
    ci = ref.confidence_interval(0.95)
    assert (s["ci_low"], s["ci_high"]) == pytest.approx((ci.low, ci.high))
    lo, hi = cx.bootstrap_percentile_ci(D, B=4000, seed=1)
    assert lo < D.mean() < hi and (lo, hi) == cx.bootstrap_percentile_ci(D, B=4000, seed=1) and (lo, hi) != cx.bootstrap_percentile_ci(D, B=4000, seed=2)
    assert hi - lo == pytest.approx(s["ci_high"] - s["ci_low"], rel=0.15)
    assert cx.lower_confidence_bound(D, 0.99) < D.mean() < cx.upper_confidence_bound(D, 0.99)
    for bad in ([1.0], [1.0, float("nan")]):
        with pytest.raises(ValueError):
            cx.paired_t_summary(bad)
    with pytest.raises(ValueError):
        cx.paired_differences([1.0, 2.0], [1.0])
    with pytest.raises(ValueError):
        cx.paired_t_summary([1.0, 1.0, 1.0])


def test_common_random_numbers_make_epsilon_greedy_vs_linucb_a_huge_paired_effect():
    D = [bandit.simulate_pseudo_regret(env, "eps_greedy")[-1] - bandit.simulate_pseudo_regret(env, "linucb")[-1] for env in (bandit.crn_environment(s) for s in range(25))]
    s = cx.paired_t_summary(D)
    assert 6.0 < s["dz"] < 12.0  # document: d_z = 8.46 (measured 8.9 with 60 seeds)
    assert cx.paired_sample_size(s["dz"], 0.05, 0.80) <= 5  # "a handful of pairs is enough"
    assert s["p"] < 1e-10


def _dataset(rng, n_per_class=25, gain=0.08, viol=0.0, bad_class=None, classes=("rain", "heat", "outage", "dual", "metro")):
    """Synthetic paired costs: baseline J ~ 100; the candidate improves it by `gain` (relative) except in `bad_class`."""
    D, J0, V, K = [], [], [], []
    for c in classes:
        g = -0.05 if c == bad_class else gain
        j0 = rng.normal(100.0, 4.0, n_per_class)
        D.extend(j0 * g + rng.normal(0.0, 1.5, n_per_class))
        J0.extend(j0)
        V.extend(rng.normal(viol, 0.004, n_per_class))
        K.extend([c] * n_per_class)
    return np.array(D), np.array(J0), np.array(V), K


def _loo(rng, gain=0.08, classes=("rain", "heat", "outage")):
    return {c: rng.normal(100.0 * gain, 1.5, 25) for c in classes}


KW = dict(noninferiority_margin=0.01, loo_margin=1.0)


def test_each_condition_of_the_decision_rule_can_fail_independently():
    rng = np.random.default_rng(1)
    D, J0, V, K = _dataset(rng)
    ok = cx.branch_conditions(D, J0, V, K, _loo(rng), **KW)
    assert ok["c1"] and ok["c2"] and ok["c3"] and ok["c4"] and ok["passes"]
    assert ok["details"]["lcb"] > ok["details"]["c1_bound"] == pytest.approx(0.02 * J0.mean())
    D1, J1, V1, K1 = _dataset(rng, gain=0.015)  # (1) a 1.5 % gain is below delta_min = 2 %
    r1 = cx.branch_conditions(D1, J1, V1, K1, _loo(rng), **KW)
    assert not r1["c1"] and not r1["passes"]
    D2, J2, V2, K2 = _dataset(rng, viol=0.03)  # (2) more service-floor violations than the margin allows
    r2 = cx.branch_conditions(D2, J2, V2, K2, _loo(rng), **KW)
    assert r2["c1"] and not r2["c2"] and not r2["passes"]
    rng3 = np.random.default_rng(3)
    D3, J3, V3, K3 = _dataset(rng3, gain=0.03)  # (3) Simpson: a good average can hide harmful classes
    D3b = D3.copy()
    for c in ("heat", "outage"):  # make 2 of 5 classes harmful -> only 60 % of classes positive
        D3b[np.array([k == c for k in K3])] = -3.0 + rng3.normal(0, 1.0, 25)
    r3 = cx.branch_conditions(D3b, J3, V3, K3, _loo(rng3), **KW)
    assert r3["details"]["class_fraction_positive"] == pytest.approx(0.6) and not r3["c3"] and not r3["passes"]
    loo_bad = {"rain": rng.normal(8.0, 1.5, 25), "heat": rng.normal(-6.0, 1.5, 25)}  # (4) fails on the held-out hazard class
    r4 = cx.branch_conditions(D, J0, V, K, loo_bad, **KW)
    assert not r4["c4"] and r4["details"]["loo_lcb"]["heat"] < -1.0 and not r4["passes"]
    assert not cx.branch_conditions(D, J0, V, K, {}, **KW)["c4"]  # no leave-one-class-out evidence: the condition cannot pass
    with pytest.raises(ValueError):
        cx.branch_conditions(D, J0, V, K[:-1], _loo(rng), **KW)


def test_ablation_decision_keeps_a5_then_a2_then_a0():
    rng = np.random.default_rng(2)
    D, J0, V, K = _dataset(rng)
    strong = cx.branch_conditions(D, J0, V, K, _loo(rng), **KW)
    weak = cx.branch_conditions(*_dataset(rng, gain=0.01), _loo(rng), **KW)
    J2 = rng.normal(92.0, 4.0, 125)
    beats_a2 = rng.normal(5.0, 1.5, 125)  # J^{A2} - J^{A5} > 2 % of J^{A2}
    ties_a2 = rng.normal(0.2, 1.5, 125)
    d = cx.ablation_decision(strong, strong, beats_a2, J2)
    assert d["keep"] == "A5" and d["c5"]
    d = cx.ablation_decision(strong, strong, ties_a2, J2)  # A5 passes vs A0 but does not beat A2: modulation / plasticity have no value of their own
    assert d["keep"] == "A2" and not d["c5"]
    d = cx.ablation_decision(weak, weak, beats_a2, J2)
    assert d["keep"] == "A0" and "LinUCB" in d["reason"]
    d = cx.ablation_decision(weak, strong, ties_a2, J2)  # A5 fails but A2 passes
    assert d["keep"] == "A2"
