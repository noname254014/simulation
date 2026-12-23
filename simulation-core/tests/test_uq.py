"""DOC-02 12.4-12.5: Monte Carlo / ensemble statistics and sampling designs (worked examples (C) of the doc)."""

from __future__ import annotations

import math

import numpy as np
import pytest

import montecarlo
import uq

RUNS12 = [412, 398, 431, 405, 420, 389, 417, 402, 426, 395, 410, 418]  # KPI-01, 12 independent runs


# --------------------------------------------------------------------------- 12.4 estimation
def test_t_quantiles_and_validation():
    assert uq.t_quantile(0.95, 11) == pytest.approx(2.2010, abs=5e-5) and uq.t_quantile(0.95, 40) == pytest.approx(2.0211, abs=5e-5)
    assert uq.t_quantile(0.90, 5) < uq.t_quantile(0.95, 5) < uq.t_quantile(0.99, 5)  # no silent fallback to 1.96 for other levels
    assert uq.t_quantile(0.95, 10**6) == pytest.approx(uq.Z975, abs=1e-5)
    for bad in ((0.0, 5), (1.0, 5), (0.95, 0), (0.95, 2.5)):
        with pytest.raises(ValueError):
            uq.t_quantile(*bad)


def test_doc_example_twelve_runs():
    r = uq.mean_ci(RUNS12)
    assert r["mean"] == pytest.approx(410.25) and r["s"] == pytest.approx(12.835, abs=5e-4) and r["se"] == pytest.approx(3.705, abs=5e-4)
    assert r["t"] == pytest.approx(2.201, abs=5e-4)
    assert r["ci_low"] == pytest.approx(402.09, abs=5e-3) and r["ci_high"] == pytest.approx(418.41, abs=5e-3)
    assert r["rel_half_width"] == pytest.approx(0.0199, abs=5e-5)  # 1.99 % of the mean
    for bad in ([1.0], [], [1.0, float("nan")], [[1.0, 2.0], [3.0, 4.0]]):
        with pytest.raises(ValueError):
            uq.mean_ci(bad)


def test_legacy_summary_uses_z_and_hides_the_small_sample_correction():
    """Characterisation of the legacy ``montecarlo.monte_carlo_summary`` (kept untouched: ``analysis`` calls it) -- B39 in PROGRESS."""
    leg = montecarlo.monte_carlo_summary([float(v) for v in RUNS12])
    new = uq.mean_ci(RUNS12)
    assert leg["ci_high"] - leg["ci_low"] < new["ci_high"] - new["ci_low"]  # z = 1.96 < t = 2.201: too narrow for R = 12
    assert leg["ci_low"] == pytest.approx(410.25 - 1.96 * new["se"], abs=1e-9)
    odd = montecarlo.monte_carlo_summary([float(v) for v in RUNS12], confidence=0.97)
    assert odd["ci_low"] == pytest.approx(leg["ci_low"])  # an unknown level silently falls back to 95 %
    one = montecarlo.monte_carlo_summary([5.0])
    assert one["ci_low"] == one["ci_high"] == 5.0  # a single run yields a zero-width "interval"
    with pytest.raises(ValueError):
        uq.mean_ci([5.0])


def test_run_counts_of_the_doc():
    assert uq.runs_for_half_width(12.84, 0.01 * 410.25) == 41 and uq.runs_for_half_width(12.84, 0.005 * 410.25) == 153
    assert [uq.runs_for_se(12.0, se) for se in (1.0, 0.5, 0.25)] == [144.0, 576.0, 2304.0]  # halving the SE costs 4x the runs
    assert {cv: (uq.runs_for_cv(cv, 0.05), uq.runs_for_cv(cv, 0.02)) for cv in (0.05, 0.10)} == {0.05: (7, 27), 0.10: (18, 99)}
    assert uq.runs_for_cv(0.03, 0.02) == 12
    # doc table says 5 for CV = 0.03 / 5 %; the minimal R satisfying R >= (t_{R-1} s/h)^2 is 4 (3.64 <= 4): recorded discrepancy
    assert uq.runs_for_cv(0.03, 0.05) == 4 and 4 >= (uq.t_quantile(0.95, 3) * 0.6) ** 2 and 3 < (uq.t_quantile(0.95, 2) * 0.6) ** 2
    assert uq.runs_for_half_width(0.0, 1.0) == 2
    for bad in ((-1.0, 1.0), (1.0, 0.0), (float("nan"), 1.0)):
        with pytest.raises(ValueError):
            uq.runs_for_half_width(*bad)
    with pytest.raises(ValueError):
        uq.runs_for_half_width(1000.0, 1.0, r_max=100)


def test_proportions_wilson_not_wald():
    lo, hi = uq.wilson_interval(17, 20)
    assert (lo, hi) == pytest.approx((0.6396, 0.9476), abs=5e-5)
    w = uq.wald_interval(17, 20)
    assert w["low"] == pytest.approx(0.6935, abs=5e-5) and w["high"] == pytest.approx(1.0065, abs=5e-5) and not w["valid"]  # leaves [0, 1]
    z = uq.wilson_interval(0, 20)
    assert z[0] == 0.0 and z[1] == pytest.approx(0.1611, abs=5e-5)
    assert uq.rule_of_three(20) == pytest.approx(0.15)
    assert uq.wald_interval(0, 20)["degenerate"]  # Wald says [0, 0]: certainty from 20 runs
    assert uq.wilson_interval(20, 20)[1] == 1.0
    for k, n in ((-1, 5), (6, 5), (0, 0)):
        with pytest.raises(ValueError):
            uq.wilson_interval(k, n)
    with pytest.raises(ValueError):
        uq.rule_of_three(0)


def test_percentile_bootstrap_of_the_median():
    r = uq.bootstrap_percentile_ci(RUNS12, B=10_000, seed=20261021)
    assert r["estimate"] == 411.0 and (r["ci_low"], r["ci_high"]) == (400.0, 419.0)
    assert uq.bootstrap_percentile_ci(RUNS12, B=10_000, seed=20261021) == r  # deterministic
    m = uq.bootstrap_percentile_ci(RUNS12, np.mean, B=10_000, seed=1)
    assert m["ci_low"] < 410.25 < m["ci_high"]
    with pytest.raises(ValueError):
        uq.bootstrap_percentile_ci(RUNS12, B=999)
    with pytest.raises(ValueError):
        uq.bootstrap_percentile_ci([1.0])


# --------------------------------------------------------------------------- seeds, ensemble, warm-up
def test_spawned_streams_are_independent_and_prefix_stable():
    a, b = uq.spawn_seeds(5, 30), uq.spawn_seeds(5, 200)
    assert [s.generate_state(2).tolist() for s in a] == [s.generate_state(2).tolist() for s in b[:30]]  # run r never depends on R_max
    firsts = {s.generate_state(1)[0] for s in b}
    assert len(firsts) == 200
    assert uq.spawn_seeds(6, 3)[0].generate_state(1)[0] != a[0].generate_state(1)[0]
    with pytest.raises(ValueError):
        uq.spawn_seeds(1, 0)


def _kpi_run(ss):
    r = np.random.default_rng(ss)
    return {"a": 100.0 + 10.0 * r.normal(), "b": 50.0 + 2.0 * r.normal()}


def test_ensemble_stops_when_every_kpi_is_precise_enough():
    e = uq.ensemble(_kpi_run, 11, eps_rel=0.05)
    assert e["converged"] and e["flags"] == [] and e["R"] % 10 == 0 and e["R"] >= 10
    assert e["worst_rel_half_width"] <= 0.05 and set(e["kpis"]) == {"a", "b"}
    assert e["kpis"]["a"]["rel_half_width"] > e["kpis"]["b"]["rel_half_width"]  # the noisier KPI is the binding one
    assert e["R"] == len(e["samples"])
    again = uq.ensemble(_kpi_run, 11, eps_rel=0.05)
    assert again["samples"] == e["samples"]  # same master seed, same runs
    assert uq.ensemble(_kpi_run, 12, eps_rel=0.05)["samples"] != e["samples"]


def test_ensemble_flags_non_convergence_and_reports_the_interval_as_measured():
    e = uq.ensemble(_kpi_run, 11, eps_rel=0.001, R_max=40)
    assert e["R"] == 40 and not e["converged"] and e["flags"] == ["UQ_NOT_CONVERGED"]
    assert e["kpis"]["a"]["R"] == 40 and e["kpis"]["a"]["half_width"] > 0.001 * abs(e["kpis"]["a"]["mean"])
    single = uq.ensemble(lambda ss: 100.0 + np.random.default_rng(ss).normal(), 3, eps_rel=0.05)  # scalar runs are allowed
    assert set(single["kpis"]) == {"value"} and single["converged"]
    zero = uq.ensemble(lambda ss: 0.0, 3, R_max=20)  # a zero mean has an infinite relative half-width: never "converged"
    assert not zero["converged"] and zero["flags"] == ["UQ_NOT_CONVERGED"]


def test_ensemble_guards():
    with pytest.raises(ValueError):
        uq.ensemble(_kpi_run, 1, for_comparison=True)  # sequential stopping inflates false positives: fixed R for comparisons
    for kw in ({"R_min": 0}, {"R_min": 50, "R_max": 20}, {"batch": 0}, {"eps_rel": 0.0}, {"alpha": 1.0}):
        with pytest.raises(ValueError):
            uq.ensemble(_kpi_run, 1, **kw)
    flip = iter(range(10**6))
    with pytest.raises(ValueError):
        uq.ensemble(lambda ss: {"a": 1.0} if next(flip) % 2 else {"b": 1.0}, 1)  # every run must report the same KPIs


def test_warmup_truncation_and_batch_means():
    rng = np.random.default_rng(1)
    y = np.concatenate([np.linspace(0.0, 100.0, 100) + rng.normal(0, 2, 100), 100.0 + rng.normal(0, 2, 900)])  # empty network filling up
    m = uq.mser_truncation(y)
    assert m["truncate_steps"] == 100 and m["kept"] == 900
    assert uq.mser_truncation(100.0 + rng.normal(0, 2, 1000))["truncate_steps"] <= 500  # never beyond n/2
    assert uq.warmup_min_length([300.0, 1200.0, 640.0]) == 1200.0
    x = np.zeros(4000)
    for i in range(1, 4000):
        x[i] = 0.9 * x[i - 1] + rng.normal()
    bm = uq.batch_means(x, 20)
    naive = x.std(ddof=1) / math.sqrt(x.size) * uq.Z975
    assert bm["half_width"] > 3.0 * naive  # steps of one run are autocorrelated: treating each as a sample is far too optimistic
    assert bm["R"] == 20 and bm["batch_size"] == 200
    for bad in (lambda: uq.mser_truncation([1.0] * 10), lambda: uq.warmup_min_length([]), lambda: uq.warmup_min_length([-1.0]),
                lambda: uq.batch_means(x, 10), lambda: uq.batch_means([1.0] * 30, 20)):
        with pytest.raises(ValueError):
            bad()


# --------------------------------------------------------------------------- rare events
def test_rare_event_run_counts_and_importance_sampling():
    assert uq.rare_event_runs(0.05, 0.10) == pytest.approx(1900.0) and uq.rare_event_runs(1e-3, 0.10) == pytest.approx(99_900.0)
    p4 = 3.167124183311986e-05
    assert uq.rare_event_runs(p4, 0.10) == pytest.approx(3.16e6, rel=2e-3)  # plain MC for 10 % error
    assert 1e4 * p4 == pytest.approx(0.317, abs=1e-3)  # expected hits of plain MC with 1e4 samples
    r = uq.importance_normal_tail(4.0, 4.0, 10_000, seed=1)
    assert r["exact"] == pytest.approx(p4, rel=1e-12) and abs(r["rel_error"]) < 3.0 * r["rel_se"]  # within 3 SE of the truth
    assert r["rel_se"] == pytest.approx(0.0212, abs=0.001) and 1000 < r["ess_hits"] < 2500
    assert uq.importance_normal_tail_rel_se(4.0, 4.0, 10_000) == pytest.approx(0.0212, abs=5e-4)  # analytic; the doc quotes 2.09 %
    assert uq.importance_normal_tail(4.0, 4.0, 10_000, seed=1) == r
    with pytest.raises(ValueError):
        uq.importance_normal_tail_rel_se(4.0, 3.0, 100)
    with pytest.raises(ValueError):
        uq.importance_normal_tail(4.0, 4.0, 1, seed=0)


def test_effective_sample_size_and_splitting():
    assert uq.effective_sample_size([1.0] * 50) == pytest.approx(50.0)
    assert uq.effective_sample_size([1.0, 1.0, 1.0, 1000.0]) < 1.1  # one dominant weight: ESS collapses to ~1
    assert uq.effective_sample_size([0.0, 0.0]) == 0.0
    for bad in ([], [-1.0, 1.0], [float("inf")]):
        with pytest.raises(ValueError):
            uq.effective_sample_size(bad)
    assert uq.splitting_probability([0.1, 0.2, 0.05]) == pytest.approx(1e-3)
    for bad in ([], [0.0], [1.2]):
        with pytest.raises(ValueError):
            uq.splitting_probability(bad)
    est = uq.importance_estimate([1, 0, 1, 0], [0.5, 9.0, 0.5, 9.0])
    assert est["p_hat"] == pytest.approx(0.25) and est["ess_hits"] == pytest.approx(2.0)


# --------------------------------------------------------------------------- 12.5 designs
def test_designs_have_their_defining_properties():
    N, k = 64, 3
    for name, fn in (("mc", uq.mc_points), ("lhs", uq.lhs_points), ("sobol", uq.sobol_points)):
        u = fn(N, k, 5)
        assert u.shape == (N, k) and u.min() >= 0.0 and u.max() < 1.0, name
        assert np.array_equal(u, fn(N, k, 5)) and not np.array_equal(u, fn(N, k, 6))  # seeded
    lhs = uq.lhs_points(N, k, 5)
    for j in range(k):
        assert sorted(np.floor(lhs[:, j] * N).astype(int).tolist()) == list(range(N))  # exactly one point in every stratum
    sob = uq.sobol_points(N, k, 5)
    for j in range(k):
        assert sorted(np.floor(sob[:, j] * N).astype(int).tolist()) == list(range(N))  # (0, m, 1)-net projections
    for bad in (lambda: uq.sobol_points(100, 2, 0), lambda: uq.sobol_points(0, 2, 0), lambda: uq.mc_points(0, 2, 0), lambda: uq.lhs_points(4, 0, 0)):
        with pytest.raises(ValueError):
            bad()


def test_rmse_study_reproduces_the_doc_table_orders_of_magnitude():
    f = lambda u: np.exp(u.sum(axis=1))  # noqa: E731
    truth = (math.e - 1.0) ** 4
    res = uq.design_rmse_study(f, truth, 4, [64, 256, 1024], reps=200, seed=7)
    mc, lhs, sob = res["rmse"]["mc"], res["rmse"]["lhs"], res["rmse"]["sobol"]
    assert mc == pytest.approx([0.645, 0.323, 0.165], rel=0.15)  # doc: 0.64501 / 0.32328 / 0.16536
    assert lhs == pytest.approx([0.216, 0.118, 0.058], rel=0.2)
    assert all(m > l > s for m, l, s in zip(mc, lhs, sob))
    assert 2.0 < mc[0] / lhs[0] < 4.5 and mc[2] / sob[2] > 50.0  # LHS ~3x, scrambled Sobol >> 16x and growing with N
    assert res["slope"]["mc"] == pytest.approx(-0.5, abs=0.1) and res["slope"]["lhs"] == pytest.approx(-0.5, abs=0.1) and res["slope"]["sobol"] < -1.0


def test_convergence_slope_gate_tst_conv_04():
    Ns = [64 * 2**i for i in range(7)]
    res = uq.design_rmse_study(lambda u: np.exp(u.sum(axis=1)), (math.e - 1.0) ** 4, 4, Ns, reps=400, seed=3, designs=("mc",))
    gate = uq.convergence_slope_gate(res["slope"]["mc"])
    assert gate["passed"] and -0.55 <= gate["slope"] <= -0.45
    assert not uq.convergence_slope_gate(-1.28)["passed"]  # a Sobol-like slope is not the MC slope the gate certifies
    assert uq.loglog_slope([1, 10, 100], [1.0, 10**-0.5, 10**-1.0]) == pytest.approx(-0.5)
    for bad in (([1], [1.0]), ([1, 2], [1.0]), ([0, 2], [1.0, 1.0]), ([1, 2], [1.0, -1.0])):
        with pytest.raises(ValueError):
            uq.loglog_slope(*bad)


def test_morris_trajectories_are_one_at_a_time_on_the_grid():
    rng = np.random.default_rng(3)
    delta = 4 / (2 * 3)
    for pts, order, signs in uq.morris_design(5, 10, 4, rng):
        assert pts.shape == (6, 5) and sorted(order.tolist()) == list(range(5))
        assert pts.min() >= -1e-12 and pts.max() <= 1.0 + 1e-12
        grid = np.arange(4) / 3
        assert all(np.isclose(grid, v).any() for v in pts.ravel())
        for step, i in enumerate(order):
            diff = pts[step + 1] - pts[step]
            assert np.isclose(diff[i], signs[step] * delta) and np.allclose(np.delete(diff, i), 0.0)
    for bad in ((0, 5, 4), (3, 0, 4), (3, 5, 3), (3, 5, 1)):
        with pytest.raises(ValueError):
            uq.morris_design(bad[0], bad[1], bad[2], rng)


def test_morris_recovers_exact_effects_of_a_linear_model():
    m = uq.morris(lambda x: 3.0 * x[0] + 0.5 * x[1] - 2.0 * x[2] + 0.0 * x[3], 4, r=10, p=4, seed=2)
    assert m["mu_star"] == pytest.approx([3.0, 0.5, 2.0, 0.0]) and m["mu"] == pytest.approx([3.0, 0.5, -2.0, 0.0]) and m["sigma"] == pytest.approx([0.0] * 4, abs=1e-9)
    assert m["runs"] == 10 * 5 and m["delta"] == pytest.approx(2 / 3)
    assert uq.morris_screen(m["mu_star"], 0.05) == [0, 1, 2] and uq.morris_screen([100.0, 4.0, 5.0, 5.0], 0.05) == [0, 2, 3]  # 5 % of the max
    assert uq.morris_screen([0.0, 0.0]) == []
    with pytest.raises(ValueError):
        uq.morris_screen([-1.0, 2.0])


def test_morris_on_ishigami_matches_the_doc():
    g = lambda x: float(uq.ishigami(np.asarray(x).reshape(1, -1))[0])  # noqa: E731
    m = uq.morris(g, 3, r=30, p=4, seed=1)
    assert m["runs"] == 120 and m["mu_star"] == pytest.approx([8.12, 7.88, 6.25], abs=0.06)  # doc: (8.12, 7.88, 6.25)
    assert m["sigma"][0] == pytest.approx(6.34, abs=0.06) and m["sigma"][2] > m["sigma"][1] > m["sigma"][0]  # interaction / non-linearity grows with the index
    s = uq.sobol_indices(lambda u: uq.ishigami(u), 3, 2**12, seed=1)
    assert list(np.argsort(-m["mu_star"])) == [0, 1, 2] and list(np.argsort(-s["ST"])) == [0, 1, 2]  # same ordering as the analytic S_T


def test_ishigami_function_and_closed_forms():
    assert float(uq.ishigami(np.array([[0.75, 0.75, 0.5]]))[0]) == pytest.approx(8.0)  # z = (pi/2, pi/2, 0)
    an = uq.ishigami_analytic()
    assert an["V"] == pytest.approx(13.8446, abs=5e-5)
    assert an["S"] == pytest.approx([0.3139, 0.4424, 0.0], abs=5e-5) and an["ST"] == pytest.approx([0.5576, 0.4424, 0.2437], abs=5e-5)
    u = np.random.default_rng(0).random((400_000, 3))
    assert float(np.var(uq.ishigami(u))) == pytest.approx(an["V"], rel=0.02)


def test_sobol_indices_on_ishigami_n_2_17():
    an = uq.ishigami_analytic()
    s = uq.sobol_indices(lambda u: uq.ishigami(u), 3, 2**17, seed=3)
    assert s["evaluations"] == 2**17 * 5 == 655_360  # N (k + 2)
    assert s["S"] == pytest.approx(an["S"], abs=0.005) and s["ST"] == pytest.approx(an["ST"], abs=0.005)  # doc: S-hat (0.3180, 0.4395, 0.0011)
    assert s["ST"][2] - s["S"][2] > 0.2  # x3 acts only through its interaction with x1
    assert s["V"] == pytest.approx(an["V"], rel=0.02)


def test_sobol_indices_additive_model_and_options():
    a = np.array([1.0, 2.0, 3.0])
    f = lambda u: u @ a  # noqa: E731
    s = uq.sobol_indices(f, 3, 2**13, seed=0)
    assert s["S"] == pytest.approx(a**2 / np.sum(a**2), abs=0.01) and s["ST"] == pytest.approx(s["S"], abs=0.01)  # additive: S_i = ST_i
    assert float(s["S"].sum()) == pytest.approx(1.0, abs=0.02)
    mc = uq.sobol_indices(f, 3, 3000, seed=0, sampler="mc")  # plain MC is allowed for any N, just noisier
    assert mc["S"] == pytest.approx(a**2 / np.sum(a**2), abs=0.08)
    with pytest.raises(ValueError):
        uq.sobol_indices(f, 3, 3000, seed=0)  # Sobol needs N = 2^m
    with pytest.raises(ValueError):
        uq.sobol_indices(f, 3, 64, sampler="bogus")
    with pytest.raises(ValueError):
        uq.sobol_indices(lambda u: np.ones(len(u)), 3, 64)  # zero variance


def test_rank_stability_tst_val_05():
    lin = lambda x: float(1.0 * x[0] + 3.0 * x[1] + 9.0 * x[2])  # noqa: E731  well-separated factors
    a, b = uq.morris(lin, 3, r=30, p=4, seed=1)["mu_star"], uq.morris(lin, 3, r=30, p=4, seed=2)["mu_star"]
    assert uq.spearman_rank_stability(a, b)["passed"]
    assert uq.spearman_rank_stability([1, 2, 3, 4], [1, 2, 3, 4])["rho"] == pytest.approx(1.0)
    bad = uq.spearman_rank_stability([1, 2, 3, 4], [4, 3, 2, 1])
    assert bad["rho"] == pytest.approx(-1.0) and not bad["passed"]
    with pytest.raises(ValueError):
        uq.spearman_rank_stability([1, 2], [1, 2])
    with pytest.raises(ValueError):
        uq.spearman_rank_stability([1, 2, 3], [1, 2])


def test_morris_ranking_of_near_tied_factors_is_not_stable_across_sample_sets():
    """Observation (not a bug): Ishigami mu*_1 and mu*_2 are close, so r = 30, p = 4 can swap them between independent sample sets;
    TST-VAL-05 (Spearman >= 0.8) then fails -- the gate does its job and the doc's 'same ranking as S_T' holds only for some seeds."""
    g = lambda x: float(uq.ishigami(np.asarray(x).reshape(1, -1))[0])  # noqa: E731
    mu = {sd: uq.morris(g, 3, r=30, p=4, seed=sd)["mu_star"] for sd in (1, 4, 5)}
    assert uq.spearman_rank_stability(mu[1], mu[5])["passed"]
    swapped = uq.spearman_rank_stability(mu[1], mu[4])
    assert not swapped["passed"] and swapped["rho"] < 0.0


def test_computation_budget_table_of_the_doc():
    rows = {"ensemble 30x2": 60, "morris": uq.design_cost("morris", 10, r=30), "lhs": 200, "sobol 2^10": uq.design_cost("sobol", 10, N=2**10), "sobol 2^12": uq.design_cost("sobol", 10, N=2**12)}
    assert rows == {"ensemble 30x2": 60, "morris": 330, "lhs": 200, "sobol 2^10": 12_288, "sobol 2^12": 49_152}
    b = {k: uq.computation_budget(v) for k, v in rows.items()}
    assert b["ensemble 30x2"]["minutes"] == pytest.approx(385.7, abs=0.05) and b["ensemble 30x2"]["hours"] == pytest.approx(6.4, abs=0.05)
    assert b["morris"]["hours"] == pytest.approx(35.4, abs=0.05) and b["lhs"]["hours"] == pytest.approx(21.4, abs=0.05)
    assert b["sobol 2^10"]["hours"] == pytest.approx(1316.6, abs=0.05) and b["sobol 2^10"]["days"] == pytest.approx(54.9, abs=0.05)
    assert b["sobol 2^12"]["hours"] == pytest.approx(5266.3, abs=0.05) and b["sobol 2^12"]["days"] == pytest.approx(219.4, abs=0.05)
    assert uq.design_cost("lhs", 3, n=200) == 200
    for bad in (lambda: uq.design_cost("bogus", 3), lambda: uq.design_cost("sobol", 3), lambda: uq.computation_budget(0), lambda: uq.computation_budget(5, efficiency=1.5)):
        with pytest.raises(ValueError):
            bad()
