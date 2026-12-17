"""DOC-02 §11 (PID, SPSA, pump LP, epsilon-constraint, hypervolume) and §12.2 (p_fit, Richardson, GCI)."""

from __future__ import annotations

import math
import random

import pytest

import montecarlo as mc
import optimize as opt


# =========================================================================== §11.2 PID
def _step_response(*, anti_windup: bool, integrate_current: bool = False, n: int = 400):
    """First-order plant y+ = y + dt/tau (-y + K u), K=2, tau=10 s, dt=1 s, r=1, u in [0, 0.6], PI (1, 0.2)."""
    pid = opt.PositionalPID(kp=1.0, ki=0.2, setpoint=1.0, u_min=0.0, u_max=0.6, anti_windup=anti_windup,
                            integrate_current=integrate_current)
    y, ys, us = 0.0, [], []
    for _ in range(n):
        u = pid.step(y, 1.0)
        y = y + 1.0 / 10.0 * (-y + 2.0 * u)
        ys.append(y)
        us.append(u)
    return ys, us


def _overshoot_and_settling(ys, band=0.02):
    overshoot = (max(ys) - 1.0) * 100.0
    bad = [k for k, v in enumerate(ys) if abs(v - 1.0) > band]
    return overshoot, (bad[-1] + 2 if bad else 0)  # settling time in seconds (sample k is at t = k + 1)


def test_pid_without_antiwindup_matches_spec_table():
    ys, _ = _step_response(anti_windup=False)
    over, settle = _overshoot_and_settling(ys)
    assert max(ys) == pytest.approx(1.1823, abs=5e-5)
    assert over == pytest.approx(18.23, abs=0.005)
    assert settle == 53
    assert ys[-1] == pytest.approx(1.0, abs=1e-9)  # both variants return to y = 1 in steady state


def test_pid_with_clamping_matches_spec_table():
    ys, us = _step_response(anti_windup=True)
    over, settle = _overshoot_and_settling(ys)
    assert over == pytest.approx(1.84, abs=0.005)
    assert settle == 18
    assert ys[-1] == pytest.approx(1.0, abs=1e-9)
    assert all(0.0 <= u <= 0.6 for u in us)  # actuator limits are never exceeded


def test_clamping_strictly_reduces_overshoot_and_settling():
    over_w, settle_w = _overshoot_and_settling(_step_response(anti_windup=False)[0])
    over_c, settle_c = _overshoot_and_settling(_step_response(anti_windup=True)[0])
    assert over_c < over_w / 5 and settle_c < settle_w / 2


def test_pid_integral_frozen_only_while_pushing_into_the_limit():
    pid = opt.PositionalPID(kp=0.2, ki=1.0, setpoint=10.0, u_min=0.0, u_max=1.0, anti_windup=True)
    for _ in range(5):
        pid.step(0.0, 1.0)  # saturated at u_max with e > 0 => integral must not grow
    assert pid.saturated and pid.integral == 0.0
    # saturated high but the error flips sign (e < 0 pulls the output back): integrating is allowed again
    pid.integral = 30.0
    pid.setpoint = -1.0
    assert pid.step(0.0, 1.0) == 1.0 and pid.saturated
    assert pid.integral == pytest.approx(29.0)
    # same story at the lower limit
    low = opt.PositionalPID(kp=1.0, ki=1.0, setpoint=-10.0, u_min=0.0, u_max=1.0, anti_windup=True)
    for _ in range(3):
        low.step(0.0, 1.0)
    assert low.saturated and low.integral == 0.0
    free = opt.PositionalPID(kp=0.2, ki=1.0, setpoint=10.0, u_min=0.0, u_max=1.0, anti_windup=False)
    for _ in range(5):
        free.step(0.0, 1.0)
    assert free.integral == pytest.approx(50.0)  # wind-up without clamping


def test_pid_derivative_and_filter():
    pid = opt.PositionalPID(kp=0.0, ki=0.0, kd=2.0, setpoint=0.0)
    assert pid.step(0.0, 0.5) == 0.0  # no derivative on the first sample
    assert pid.step(1.0, 0.5) == pytest.approx(2.0 * (-1.0 - 0.0) / 0.5)
    filt = opt.PositionalPID(kp=0.0, ki=0.0, kd=2.0, setpoint=0.0, derivative_tau=1.0)
    filt.step(0.0, 0.5)
    raw = 2.0 * (-1.0) / 0.5
    out = filt.step(1.0, 0.5)
    assert abs(out) < abs(raw)  # first-order filter attenuates the kick
    assert out == pytest.approx(2.0 * (0.5 / 1.5) * (-1.0 / 0.5))


def test_pid_current_error_variant_and_reset():
    a = opt.PositionalPID(kp=1.0, ki=0.5, setpoint=1.0, integrate_current=True)
    b = opt.PositionalPID(kp=1.0, ki=0.5, setpoint=1.0, integrate_current=False)
    assert a.step(0.0, 1.0) == pytest.approx(1.5)  # sum_{j<=k}
    assert b.step(0.0, 1.0) == pytest.approx(1.0)  # integral of previous errors only
    a.reset()
    assert a.integral == 0.0 and a.step(0.0, 1.0) == pytest.approx(1.5)


def test_pid_validation():
    with pytest.raises(ValueError):
        opt.PositionalPID(kp=-1.0)
    with pytest.raises(ValueError):
        opt.PositionalPID(kp=1.0, u_min=1.0, u_max=0.0)
    with pytest.raises(ValueError):
        opt.PositionalPID(kp=1.0).step(0.0, 0.0)


@pytest.mark.parametrize(
    "kind, kp, ti, td",
    [("PI", 0.45 * 8.0, 5.0 / 1.2, 0.0), ("PID", 0.6 * 8.0, 2.5, 5.0 / 8.0)],
)
def test_ziegler_nichols_rules(kind, kp, ti, td):
    z = opt.ziegler_nichols(8.0, 5.0, kind)
    assert z["kp"] == pytest.approx(kp) and z["ti"] == pytest.approx(ti) and z["td"] == pytest.approx(td)
    assert z["ki"] == pytest.approx(kp / ti) and z["kd"] == pytest.approx(kp * td)
    assert opt.ziegler_nichols(8.0, 5.0, "p")["kp"] == pytest.approx(4.0)
    with pytest.raises(ValueError):
        opt.ziegler_nichols(0.0, 5.0)
    with pytest.raises(ValueError):
        opt.ziegler_nichols(1.0, 5.0, "PIDD")


# =========================================================================== §11.4 pump LP
_I = [0, 0, 0, 2, 8, 9, 4, 0]
_C = [1, 1, 1, 3, 3, 3, 1, 1]


def test_pump_lp_golden_example():
    r = opt.pump_ahead_lp(_I, _C, 900.0, 8000.0, 12000.0, 8000.0, 4.0)
    assert r["status"] == "optimal"
    assert r["objective"] == pytest.approx(31700.0, rel=1e-9)
    v = r["volumes_m3"]
    assert max(v) <= 12000.0 + 1e-6 and min(v) >= -1e-6
    assert v[-1] <= 8000.0 + 1e-6
    q = r["pump_m3s"]
    assert all(-1e-9 <= qi <= 4.0 + 1e-9 for qi in q)
    # LP solution is not unique in cost-equal steps 1-3, but the high-tariff steps are forced
    assert q[4] == pytest.approx(4.0) and q[3] == pytest.approx(2.0)
    # volume balance recomputed independently
    vol = 8000.0
    for k in range(8):
        vol += (_I[k] - q[k]) * 900.0
        assert vol == pytest.approx(v[k], abs=1e-6)
    # the documented vertex is feasible and has the same cost
    q_doc = [0.889, 4, 4, 2, 4, 0.111, 4, 4]
    assert sum(c * qi * 900.0 for c, qi in zip(_C, q_doc)) == pytest.approx(31700.0, abs=1.0)


def test_naive_threshold_policy_violates_vmax():
    r = opt.naive_threshold_pump(_I, 900.0, 8000.0, 0.8, 12000.0, 4.0, _C)
    assert r["peak_volume_m3"] == pytest.approx(17900.0)
    assert r["violates_vmax"] and r["excess_over_vmax_m3"] == pytest.approx(5900.0)
    assert r["cost"] == pytest.approx(28800.0)
    lp = opt.pump_ahead_lp(_I, _C, 900.0, 8000.0, 12000.0, 8000.0, 4.0)
    assert lp["objective"] - r["cost"] == pytest.approx(2900.0)  # the price of feasibility
    assert r["volumes_m3"][-1] == pytest.approx(14300.0)  # not clipped, not hidden


def test_pump_lp_infeasible_is_reported():
    r = opt.pump_ahead_lp([20.0, 20.0], [1.0, 1.0], 900.0, 0.0, 1000.0, 0.0, 1.0)
    assert r["status"] != "optimal"
    with pytest.raises(ValueError):
        opt.pump_ahead_lp([], [], 900.0, 0.0, 1.0, 0.0, 1.0)
    with pytest.raises(ValueError):
        opt.naive_threshold_pump([1.0], 900.0, 0.0, 0.8, 1.0, 1.0, [1.0, 2.0])


# =========================================================================== §11.5 multiobjective
def _schaffer_candidates(n=20001):
    return [2.0 * i / (n - 1) for i in range(n)]


def test_epsilon_constraint_schaffer_n1():
    f1 = lambda x: x * x  # noqa: E731
    f2 = lambda x: (x - 2.0) ** 2  # noqa: E731
    cands = _schaffer_candidates()
    for eps, expected in ((0.25, (2.25, 0.25)), (1.0, (1.0, 1.0)), (2.25, (0.25, 2.25))):
        r = opt.epsilon_constraint(f1, f2, eps, cands)
        assert r["feasible"]
        x = r["candidate"]
        assert x == pytest.approx(2.0 - math.sqrt(eps), abs=2e-4)  # x = 2 - sqrt(eps)
        assert (f1(x), f2(x)) == pytest.approx(expected, abs=2e-3)
    assert not opt.epsilon_constraint(f1, f2, -1.0, cands)["feasible"]


def test_hypervolume_schaffer_examples():
    ref = (4.0, 4.0)
    three = [(2.25, 0.25), (1.0, 1.0), (0.25, 2.25)]
    assert opt.hypervolume_2d(three, ref) == pytest.approx(11.6250, abs=1e-12)
    # whole front: 16 - int_0^2 (x-2)^2 d(x^2) = 40/3
    front = [(x * x, (x - 2.0) ** 2) for x in (2.0 * i / 20000 for i in range(20001))]
    assert opt.hypervolume_2d(front, ref) == pytest.approx(40.0 / 3.0, abs=2e-3)


def test_hypervolume_properties():
    ref = (4.0, 4.0)
    base = [(2.25, 0.25), (1.0, 1.0), (0.25, 2.25)]
    hv = opt.hypervolume_2d(base, ref)
    assert opt.hypervolume_2d(list(reversed(base)), ref) == pytest.approx(hv, abs=1e-12)  # order-free
    assert opt.hypervolume_2d(base + [(3.0, 3.0)], ref) == pytest.approx(hv)  # dominated point adds nothing
    assert opt.hypervolume_2d(base + [(1.0, 1.0)], ref) == pytest.approx(hv)  # duplicate adds nothing
    assert opt.hypervolume_2d(base + [(5.0, 0.0)], ref) == pytest.approx(hv)  # outside the reference box
    assert opt.hypervolume_2d(base + [(0.5, 0.5)], ref) > hv  # a better point grows it (monotone)
    assert opt.hypervolume_2d([], ref) == 0.0
    assert opt.hypervolume_2d([(1.0, 1.0)], (3.0, 5.0)) == pytest.approx(2.0 * 4.0)
    with pytest.raises(ValueError):
        opt.hypervolume_2d(base, (1.0, 2.0, 3.0))


def test_weighted_sum_finds_only_convex_hull_points():
    f1 = lambda x: x * x  # noqa: E731
    f2 = lambda x: (x - 2.0) ** 2  # noqa: E731
    r = opt.weighted_sum_search([f1, f2], [1.0, 1.0], _schaffer_candidates(2001))
    assert r["candidate"] == pytest.approx(1.0, abs=1e-3)  # minimiser of x^2 + (x-2)^2
    with pytest.raises(ValueError):
        opt.weighted_sum_search([f1], [1.0, 2.0], [0.0])


# =========================================================================== §11.3 SPSA
def _noisy_quadratic(p=10, sigma=0.05, noise_seed=7):
    rng = random.Random(noise_seed)
    theta_star = [0.0] * p

    def f(x):
        return sum((a - b) ** 2 for a, b in zip(x, theta_star)) + rng.gauss(0.0, sigma)

    return f, theta_star


def _true_loss(x, star):
    return sum((a - b) ** 2 for a, b in zip(x, star))


def test_spsa_noisy_quadratic_p10_behaves_as_documented():
    n = 10
    th0 = [math.sqrt(4.0741 / n)] * n  # L(theta_0) = 4.0741
    for seed in (0, 1, 2):
        f, star = _noisy_quadratic(noise_seed=100 + seed)
        res = opt.spsa_calibrate(f, th0, iterations=300, a=0.5, c=0.2, A=20, seed=seed)
        assert _true_loss(th0, star) == pytest.approx(4.0741, abs=1e-9)
        assert _true_loss(res["x_final"], star) < 0.05  # doc: 0.0032 ... 0.024 after 50-300 iterations
        assert _true_loss(res["x_final"], star) < 0.02 * _true_loss(th0, star)
        # exactly 2 simulations per iteration regardless of p (+1 at x0, +1 at the end): 300 it -> 602, not 6000
        assert res["n_evaluations"] == 2 * 300 + 2
        assert res["iterations"] == 300 and not res["stopped_early"]


def test_spsa_cost_is_independent_of_dimension():
    for p in (2, 10, 40):
        f, _ = _noisy_quadratic(p=p, sigma=0.0)
        res = opt.spsa_calibrate(f, [1.0] * p, iterations=20, a=0.5, c=0.2, A=20, seed=3)
        assert res["n_evaluations"] == 2 * 20 + 2


def test_spsa_is_deterministic_per_seed():
    f1, _ = _noisy_quadratic(sigma=0.0)
    f2, _ = _noisy_quadratic(sigma=0.0)
    r1 = opt.spsa_calibrate(f1, [1.0] * 10, iterations=40, a=0.5, c=0.2, A=20, seed=5)
    r2 = opt.spsa_calibrate(f2, [1.0] * 10, iterations=40, a=0.5, c=0.2, A=20, seed=5)
    r3 = opt.spsa_calibrate(f2, [1.0] * 10, iterations=40, a=0.5, c=0.2, A=20, seed=6)
    assert r1["x_final"] == r2["x_final"]
    assert r1["x_final"] != r3["x_final"]


def test_spsa_track_iterates_returns_best_point():
    f, star = _noisy_quadratic(sigma=0.0)
    res = opt.spsa_calibrate(f, [1.0] * 10, iterations=60, a=0.5, c=0.2, A=20, seed=1, track_iterates=True)
    assert res["n_evaluations"] == 3 * 60 + 1
    assert res["f_best"] <= min(h["objective"] for h in res["history"]) + 1e-12
    assert _true_loss(res["x_best"], star) == pytest.approx(res["f_best"], abs=1e-12)


def test_spsa_projects_onto_parameter_box():
    # unconstrained minimum at 5 lies outside the box [0, 2]^3: the iterate must stop on the boundary
    f = lambda x: sum((xi - 5.0) ** 2 for xi in x)  # noqa: E731
    seen = []

    def spy(x):
        seen.append(list(x))
        return f(x)

    res = opt.spsa_calibrate(spy, [1.0, 1.0, 1.0], iterations=200, a=0.5, c=0.2, A=20, seed=0,
                             bounds=[(0.0, 2.0)] * 3)
    assert all(0.0 <= v <= 2.0 for point in seen for v in point)  # no evaluation outside Theta
    # SPSA's noisy gradient estimate keeps the iterate jittering a little inside the boundary, never outside
    assert all(1.5 <= v <= 2.0 for v in res["x_final"])


def test_spsa_relative_change_stopping_rule():
    res = opt.spsa_calibrate(lambda x: 3.0, [0.0, 0.0], iterations=100, rel_tol=0.01, patience=10, seed=0)
    assert res["stopped_early"] and res["iterations"] == 10  # <1 % change over 10 iterations
    f, _ = _noisy_quadratic(sigma=0.0)
    res2 = opt.spsa_calibrate(f, [1.0] * 10, iterations=15, rel_tol=1e-12, seed=0)
    assert not res2["stopped_early"] and res2["iterations"] == 15


def test_spsa_validation():
    f = lambda x: 0.0  # noqa: E731
    with pytest.raises(ValueError):
        opt.spsa_calibrate(f, [0.0], iterations=0)
    with pytest.raises(ValueError):
        opt.spsa_calibrate(f, [], iterations=1)
    with pytest.raises(ValueError):
        opt.spsa_calibrate(f, [float("nan")], iterations=1)
    with pytest.raises(ValueError):
        opt.spsa_calibrate(f, [3.0], iterations=1, bounds=[(0.0, 1.0)])  # x0 outside the box
    with pytest.raises(ValueError):
        opt.spsa_calibrate(f, [0.5, 0.5], iterations=1, bounds=[(0.0, 1.0)])
    with pytest.raises(ValueError):
        opt.spsa_calibrate(f, [0.5], iterations=1, rel_tol=-1.0)


# =========================================================================== §12.2.3 Richardson / GCI
_CELL = [27.1909, 28.4950, 29.2015, 29.5801, 29.7881]  # dx = 100, 50, 25, 12.5, 6.25 m (true value 30)


def test_gci_gauss_hill_matches_spec():
    r = mc.grid_convergence_index(*_CELL[1:4])  # 50 / 25 / 12.5 m
    assert r["valid"] and r["status"] == "ok"
    assert r["observed_order"] == pytest.approx(0.900, abs=5e-4)
    assert r["richardson_extrapolated"] == pytest.approx(30.0170, abs=5e-4)
    assert abs(r["richardson_extrapolated"] - 30.0) / 30.0 * 100.0 == pytest.approx(0.057, abs=0.002)
    assert r["gci_fine"] * 100.0 == pytest.approx(1.846, abs=0.002)
    true_error_fine = abs(_CELL[3] - 30.0) / 30.0 * 100.0
    assert true_error_fine == pytest.approx(1.40, abs=0.005)
    assert r["gci_fine"] * 100.0 > true_error_fine  # the GCI bound brackets the real error


def test_gci_p_and_extrapolation_formulae_are_self_consistent():
    # synthetic f(h) = f_inf + C h^p is recovered exactly
    f_inf, c, p = 10.0, 3.0, 2.0
    h = [4.0, 2.0, 1.0]
    f = [f_inf + c * hi**p for hi in h]
    r = mc.grid_convergence_index(*f, r=2.0)
    assert r["observed_order"] == pytest.approx(p, rel=1e-12)
    assert r["richardson_extrapolated"] == pytest.approx(f_inf, rel=1e-12)
    assert r["gci_fine"] == pytest.approx(1.25 * abs((f[2] - f[1]) / f[2]) / 3.0, rel=1e-12)
    r3 = mc.grid_convergence_index(*[f_inf + c * (hi * 1.5) ** p for hi in (2.25, 1.5, 1.0)], r=1.5)
    assert r3["observed_order"] == pytest.approx(p, rel=1e-12)


def test_gci_trap_non_monotone_tts_case():
    tts = [11438.33, 11448.81, 11448.29, 11448.29, 11448.42, 11448.42]  # dx = 200 ... 6.25 m
    r = mc.grid_convergence_index(tts[0], tts[1], tts[2])  # 200/100/50: non-monotone
    assert not r["valid"] and "non_monotone" in r["status"]
    assert math.isnan(r["observed_order"]) and math.isnan(r["gci_fine"]) and math.isnan(r["richardson_extrapolated"])
    r2 = mc.grid_convergence_index(tts[1], tts[2], tts[3])  # 100/50/25: differences at round-off level
    assert not r2["valid"] and math.isnan(r2["observed_order"]) and math.isnan(r2["gci_fine"])
    assert r2["grid_sensitivity"] == pytest.approx(0.52, abs=1e-9)  # "sensitivity <= measured range" is reported
    # variation from 100 m downwards is <= 0.0045 %
    spread = (max(tts[1:]) - min(tts[1:])) / tts[-1] * 100.0
    assert spread == pytest.approx(0.0045, abs=5e-5)
    r3 = mc.grid_convergence_index(tts[3], tts[4], tts[5])  # 25/12.5/6.25: |f_h - f_h/2| = 0
    assert not r3["valid"]


def test_gci_roundoff_rule_uses_relative_threshold():
    f = 100.0
    near = mc.grid_convergence_index(f + 2e-5, f + 1e-5, f)  # differences 1e-5 > 1e-6 * f: valid, p = 0
    assert near["observed_order"] == pytest.approx(0.0, abs=1e-9) or not near["valid"]
    tiny = mc.grid_convergence_index(f + 2e-8, f + 1e-8, f)  # differences below 1e-6 |f|
    assert not tiny["valid"] and "near_roundoff" in tiny["status"]


def test_gci_divergent_sequence_is_not_reported_as_convergence():
    r = mc.grid_convergence_index(1.0, 1.1, 1.5)  # error grows under refinement (monotone, p < 0)
    assert not r["valid"] and "non_convergent" in r["status"]
    assert math.isnan(r["gci_fine"])


def test_gci_two_grid_variant_uses_formal_order_and_fs3():
    r = mc.grid_convergence_index_two_grids(29.2015, 29.5801, 1.0)
    assert r["safety_factor"] == 3.0
    assert r["gci_fine"] == pytest.approx(3.0 * abs((29.5801 - 29.2015) / 29.5801) / (2.0 - 1.0))
    assert r["richardson_extrapolated"] == pytest.approx(29.5801 + (29.5801 - 29.2015) / 1.0)
    with pytest.raises(ValueError):
        mc.grid_convergence_index_two_grids(1.0, 1.1, 0.0)


def test_gci_validation():
    with pytest.raises(ValueError):
        mc.grid_convergence_index(1.0, 2.0, 3.0, r=1.0)
    with pytest.raises(ValueError):
        mc.grid_convergence_index(1.0, float("nan"), 3.0)
    with pytest.raises(ValueError):
        mc.grid_convergence_index(1.0, 2.0, 3.0, safety_factor=0.0)


# =========================================================================== §12.2.2 p_obs / p_fit gate
_H = [100.0, 50.0, 25.0, 12.5, 6.25]
_CASES = {  # name -> (L1 errors, p_fit of the document table, successive p_obs)
    "gauss_hill": ([0.9649, 0.5143, 0.2799, 0.1451, 0.0732], 0.927, [0.91, 0.88, 0.95, 0.99]),
    "contact_unaligned": ([1.7020, 1.1103, 0.7443, 0.6194, 0.4224], 0.486, [0.62, 0.58, 0.27, 0.55]),
    "contact_aligned": ([1.8505, 1.2700, 0.9089, 0.6448, 0.4541], 0.503, [0.54, 0.48, 0.50, 0.51]),
    "shock_unaligned": ([1.9094, 1.5939, 0.7501, 0.3125, 0.2886], 0.780, [0.26, 1.09, 1.26, 0.12]),
    "shock_aligned": ([5.4039, 2.8135, 1.4156, 0.7110, 0.3536], 0.985, [0.94, 0.99, 0.99, 1.01]),
}


@pytest.mark.parametrize("name", list(_CASES))
def test_p_fit_and_p_obs_match_document_table(name):
    errors, pfit_doc, pobs_doc = _CASES[name]
    assert mc.p_fit(_H, errors) == pytest.approx(pfit_doc, abs=5e-4)
    # the document rounds p_obs from unrounded errors: allow the 4-digit rounding of the tabulated errors
    assert mc.observed_orders(errors) == pytest.approx(pobs_doc, abs=0.006)


def test_p_obs_oscillates_for_discontinuities_but_p_fit_is_stable():
    errors = _CASES["shock_unaligned"][0]
    pobs = mc.observed_orders(errors)
    assert max(pobs) - min(pobs) > 1.0  # 0.12 ... 1.26: pair-wise orders are meaningless here
    aligned = _CASES["shock_aligned"][0]
    pobs_a = mc.observed_orders(aligned)
    assert max(pobs_a) - min(pobs_a) < 0.1


def test_convergence_gate_pass_fail_rule():
    errors = [0.5 * (h / 100.0) ** 2 for h in _H]  # exact second order
    ok = mc.convergence_gate(_H, errors, 2.0)
    assert ok["passed"] and ok["p_fit"] == pytest.approx(2.0, abs=1e-12) and ok["levels"] == 5
    bad = mc.convergence_gate(_H, errors, 1.0)  # formal order 1 expected but code converges at 2 => FAIL
    assert not bad["passed"] and bad["deviation"] == pytest.approx(1.0, abs=1e-12)
    edge = mc.convergence_gate(_H, [h**1.15 for h in _H], 1.0, tol=0.15)
    assert edge["passed"] or edge["deviation"] > 0.15 - 1e-9
    assert mc.convergence_gate(_H, [h**1.14 for h in _H], 1.0)["passed"]
    assert not mc.convergence_gate(_H, [h**1.16 for h in _H], 1.0)["passed"]
    with pytest.raises(ValueError):
        mc.convergence_gate(_H[:3], errors[:3], 2.0)  # needs >= 4 levels


def test_p_fit_validation():
    with pytest.raises(ValueError):
        mc.p_fit([1.0, 2.0], [1.0])
    with pytest.raises(ValueError):
        mc.p_fit([1.0, 1.0], [1.0, 2.0])
    with pytest.raises(ValueError):
        mc.p_fit([1.0, 2.0], [0.0, 1.0])
    with pytest.raises(ValueError):
        mc.observed_orders([1.0])
    with pytest.raises(ValueError):
        mc.observed_orders([1.0, 0.5], r=1.0)
