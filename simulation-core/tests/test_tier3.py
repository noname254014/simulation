"""DOC-02 section 16.6-16.7 worked examples (label C) and complexity sizing (label T): ``tier3.py``."""

from __future__ import annotations

import math
import random

import numpy as np
import pytest
from scipy.optimize import linprog

import tier3 as t


# --- 16.6.1 CPA -------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "r2,v2,d_sep,t_cpa,d_cpa,conflict",
    [
        ((10, 5), (-1, 0), 4, 5.0, 5.0, False),
        ((10, 5), (-1, 0), 6, 5.0, 5.0, True),
        ((-10, 5), (-1, 0), 4, -5.0, 11.1803, False),
        ((5, -5), (0, 1), 2, 5.0, 0.0, True),
        ((3, 1), (1, 0), 4, None, 3.1623, True),
    ],
    ids=["head-on-offset-4", "head-on-offset-6", "opening", "crossing", "same-velocity"],
)
def test_cpa_table(r2, v2, d_sep, t_cpa, d_cpa, conflict) -> None:
    out = t.cpa((0, 0), (1, 0), r2, v2, d_sep)
    assert out["conflict"] is conflict
    assert out["d_cpa"] == pytest.approx(d_cpa, abs=5e-5)
    if t_cpa is None:
        assert out["t_cpa"] is None and out["case"] == "parallel" and out["violated_now"] is True
    else:
        assert out["t_cpa"] == pytest.approx(t_cpa, abs=5e-5)
    assert out["label"] == t.OPERATIONAL_USE_LABEL


def test_cpa_degenerate_cases_and_validation() -> None:
    assert t.cpa((0, 0), (0, 0), (10, 0), (0, 0), 4)["conflict"] is False  # parallel and far apart
    far_but_past = t.cpa((0, 0), (1, 0), (-10, 5), (-1, 0), 20)  # separating though currently inside d_sep
    assert far_but_past["conflict"] is False and far_but_past["violated_now"] is True
    assert t.cpa((0, 0, 0), (1, 0, 0), (10, 0, 0), (-1, 0, 0), 1)["conflict"] is True  # collision course in 3-D
    for bad in (dict(r1=(0,), v1=(1, 0)), dict(r1=(float("nan"), 0), v1=(1, 0))):
        with pytest.raises(ValueError):
            t.cpa(bad["r1"], bad["v1"], (1, 1), (0, 0), 1)
    with pytest.raises(ValueError):
        t.cpa((0, 0), (1, 0), (1, 1), (0, 0), -1.0)


# --- 16.6.2 Velocity obstacle -----------------------------------------------------------------------------
P = (10.0, 0.5)


def test_vo_cone_example() -> None:
    cone = t.vo_cone_deg(P, 1.0)
    assert cone["half_angle_deg"] == pytest.approx(5.7320, abs=5e-5)
    assert cone["axis_deg"] == pytest.approx(2.8624, abs=5e-5)
    assert cone["lo_deg"] == pytest.approx(-2.8696, abs=5e-5)
    assert cone["hi_deg"] == pytest.approx(8.5944, abs=5e-5)
    assert t.min_clearance((2.0, 0.0), P) == pytest.approx(0.5)
    assert t.escape_rotation_deg((2.0, 0.0), P, 1.0) == pytest.approx(-2.8696, abs=5e-5)


@pytest.mark.parametrize("angle,clearance,inside", [(-2.0, 0.8487, True), (8.0, 0.8966, True), (-2.9, 1.0053, False), (8.7, 1.0184, False)])
def test_vo_direct_checks_match_cone(angle, clearance, inside) -> None:
    u = (2.0 * math.cos(math.radians(angle)), 2.0 * math.sin(math.radians(angle)))
    assert t.min_clearance(u, P) == pytest.approx(clearance, abs=5e-5)
    assert t.in_velocity_obstacle(u, P, 1.0) is inside


def test_vo_cone_membership_equals_angle_test_for_random_directions() -> None:
    rng = random.Random(11)
    cone = t.vo_cone_deg(P, 1.0)
    for _ in range(300):
        ang = rng.uniform(-40, 40)
        speed = rng.uniform(0.5, 5.0)
        u = (speed * math.cos(math.radians(ang)), speed * math.sin(math.radians(ang)))
        in_cone = cone["lo_deg"] < ang < cone["hi_deg"]
        assert t.in_velocity_obstacle(u, P, 1.0) is in_cone
        shift = t.escape_rotation_deg(u, P, 1.0)
        if in_cone:
            assert shift != 0.0 and abs(shift) <= cone["half_angle_deg"]
            rotated = ang + shift + math.copysign(1e-6, shift)
            assert not t.in_velocity_obstacle((speed * math.cos(math.radians(rotated)), speed * math.sin(math.radians(rotated))), P, 1.0)
        else:
            assert shift == 0.0


def test_vo_horizon_truncates_the_cone_and_moving_away_is_safe() -> None:
    assert t.in_velocity_obstacle((2.0, 0.0), P, 1.0) is True
    assert t.in_velocity_obstacle((2.0, 0.0), P, 1.0, tau=2.0) is False  # reaches only x = 4 within the horizon
    assert t.in_velocity_obstacle((-2.0, 0.0), P, 1.0) is False
    assert t.min_clearance((0.0, 0.0), P) == pytest.approx(math.hypot(*P))


def test_vo_validation() -> None:
    with pytest.raises(ValueError):
        t.vo_cone_deg((0.5, 0.0), 1.0)  # already overlapping
    with pytest.raises(ValueError):
        t.vo_cone_deg((1.0, 2.0, 3.0), 1.0)
    with pytest.raises(ValueError):
        t.in_velocity_obstacle((1, 0), P, 0.0)
    with pytest.raises(ValueError):
        t.min_clearance((1, 0), P, tau=0.0)
    with pytest.raises(ValueError):
        t.escape_rotation_deg((0.0, 0.0), P, 1.0)


# --- 16.6.3 LPT -------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "m,jobs,lpt,opt",
    [(2, [3, 3, 2, 2, 2], 7, 6), (3, [5, 5, 4, 4, 3, 3, 3], 11, 9), (4, [7, 7, 6, 6, 5, 5, 4, 4, 4], 15, 12)],
)
def test_lpt_worst_cases_attain_graham_bound(m, jobs, lpt, opt) -> None:
    assert t.lpt_schedule(jobs, m)["makespan"] == lpt
    assert t.optimal_makespan(jobs, m) == opt
    assert t.brute_force_makespan(jobs, m) == opt
    assert lpt / opt == pytest.approx(t.lpt_ratio_bound(m), rel=1e-12)


def test_lpt_bound_and_branch_and_bound_on_random_instances() -> None:
    rng = random.Random(5)
    for _ in range(60):
        m = rng.randint(2, 4)
        jobs = [rng.randint(1, 9) for _ in range(rng.randint(2, 8))]
        opt = t.optimal_makespan(jobs, m)
        assert opt == t.brute_force_makespan(jobs, m)
        assert t.lpt_schedule(jobs, m)["makespan"] <= t.lpt_ratio_bound(m) * opt + 1e-12
        assert opt >= max(max(jobs), sum(jobs) / m) - 1e-12


def test_lpt_assignment_is_a_valid_partition_and_validation() -> None:
    res = t.lpt_schedule([4, 1, 3, 2], 2)
    assert sorted(res["assignment"]) == [0, 0, 1, 1] and sum(res["loads"]) == 10
    assert t.lpt_schedule([], 3)["makespan"] == 0.0 and t.optimal_makespan([], 3) == 0.0
    for bad in (([1, -1], 2), ([1, float("nan")], 2), ([1], 0), ([1], True)):
        with pytest.raises(ValueError):
            t.lpt_schedule(*bad)
    with pytest.raises(ValueError):
        t.brute_force_makespan([1] * 11, 2)


# --- 16.6.4 Kepler + RK4 ----------------------------------------------------------------------------------
def test_rk4_rotation_gain_is_the_exact_polynomial() -> None:
    for theta in (0.01, 0.1, 0.5, 1.0):
        z = 1j * theta
        gain = abs(1 + z + z ** 2 / 2 + z ** 3 / 6 + z ** 4 / 24) ** 2
        assert t.rk4_rotation_gain_sq(theta) == pytest.approx(gain, rel=1e-13, abs=1e-15)


@pytest.mark.parametrize("dt,circ,ecc", [(0.1, 8.74e-6, 1.53e-3), (0.05, 2.73e-7, 4.85e-5), (0.025, 8.52e-9, 1.63e-6)])
def test_kepler_energy_drift_matches_the_doc_table(dt, circ, ecc) -> None:
    c = t.rk4_kepler(*t.kepler_initial_state(0.0), dt, 20 * math.pi)
    e = t.rk4_kepler(*t.kepler_initial_state(0.5), dt, 20 * math.pi)
    assert c["max_abs_dE"] == pytest.approx(circ, rel=5e-3)
    assert e["max_abs_dE"] == pytest.approx(ecc, rel=5e-3)
    assert c["label"] == t.OPERATIONAL_USE_LABEL
    # the analytic prediction 0.8727 theta^5 agrees within 0.2 % for the circular orbit
    assert c["max_abs_dE"] == pytest.approx(t.rk4_circular_energy_loss(dt), rel=3e-3)


def test_kepler_order_is_at_least_four() -> None:
    errs = [t.rk4_kepler(*t.kepler_initial_state(0.5), dt, 20 * math.pi)["max_abs_dE"] for dt in (0.1, 0.05, 0.025)]
    ratios = [a / b for a, b in zip(errs, errs[1:])]
    assert ratios[0] == pytest.approx(31.6, abs=0.3) and ratios[1] == pytest.approx(29.7, abs=0.3)
    assert min(t.observed_order(errs)) > 4.5
    assert t.rk4_circular_energy_loss(0.1) == pytest.approx(0.8727e-5, rel=1e-3)


def test_kepler_initial_state_and_validation() -> None:
    r, v = t.kepler_initial_state(0.5)
    assert r == (0.5, 0.0) and v[1] == pytest.approx(math.sqrt(3.0))
    assert t.kepler_energy(r, v) == pytest.approx(-0.5)  # E = -GM/(2a)
    for bad in ((1.0,), (-0.1,)):
        with pytest.raises(ValueError):
            t.kepler_initial_state(*bad)
    for args in (((1.0, 0.0), (0.0, 1.0), 0.0, 1.0), ((1.0, 0.0), (0.0, 1.0), 0.1, -1.0), ((0.0, 0.0), (0.0, 1.0), 0.1, 1.0), ((1.0,), (0.0, 1.0), 0.1, 1.0)):
        with pytest.raises(ValueError):
            t.rk4_kepler(*args)
    with pytest.raises(ValueError):
        t.rk4_circular_energy_loss(0.0)


# --- 16.6.5 minimum-cost flow -----------------------------------------------------------------------------
def test_min_cost_flow_small_example_and_conservation() -> None:
    #  0 -> 1 (cost 1, cap 2), 0 -> 2 (cost 4, cap 5), 1 -> 2 (cost 1, cap 2), 1 -> 3 (cost 5, cap 1), 2 -> 3 (cost 1, cap 5)
    arcs = [(0, 1, 1, 2), (0, 2, 4, 5), (1, 2, 1, 2), (1, 3, 5, 1), (2, 3, 1, 5)]
    res = t.min_cost_flow([4, 0, 0, -4], arcs)
    assert res["status"] == "optimal" and res["shipped"] == 4
    x = res["flow"]
    net = [0.0] * 4
    for f, (i, j, _c, _u) in zip(x, arcs):
        net[i] += f
        net[j] -= f
    assert net == pytest.approx([4, 0, 0, -4])
    assert res["cost"] == pytest.approx(sum(f * a[2] for f, a in zip(x, arcs)))
    assert res["cost"] == pytest.approx(16.0)  # 2 units on 0-1-2-3 (cost 3 each) + 2 units on 0-2-3 (cost 5 each)
    assert x == pytest.approx([2, 2, 2, 0, 4])
    ref = linprog([a[2] for a in arcs], A_eq=_incidence(4, arcs), b_eq=[4, 0, 0, -4], bounds=[(0, a[3]) for a in arcs], method="highs")
    assert res["cost"] == pytest.approx(ref.fun, abs=1e-9)


def _incidence(n, arcs):
    a = np.zeros((n, len(arcs)))
    for k, (i, j, _c, _u) in enumerate(arcs):
        a[i, k] += 1.0
        a[j, k] -= 1.0
    return a


def test_min_cost_flow_matches_linprog_and_is_integral_on_random_instances() -> None:
    rng = random.Random(3)
    checked = 0
    for _ in range(40):
        n = rng.randint(4, 7)
        arcs = [(i, j, rng.randint(0, 9), rng.randint(1, 6)) for i in range(n) for j in range(n) if i != j and rng.random() < 0.45]
        b = [0] * n
        src, snk = rng.sample(range(n), 2)
        amount = rng.randint(1, 5)
        b[src], b[snk] = amount, -amount
        ref = linprog([a[2] for a in arcs], A_eq=_incidence(n, arcs), b_eq=b, bounds=[(0, a[3]) for a in arcs], method="highs") if arcs else None
        res = t.min_cost_flow(b, arcs)
        if ref is None or ref.status == 2:
            assert res["status"] == "infeasible"
            continue
        checked += 1
        assert res["status"] == "optimal"
        assert res["cost"] == pytest.approx(ref.fun, abs=1e-8)
        assert all(abs(f - round(f)) < 1e-9 for f in res["flow"])  # total unimodularity
        assert all(-1e-12 <= f <= a[3] + 1e-12 for f, a in zip(res["flow"], arcs))
    assert checked >= 15


def test_min_cost_flow_infeasible_and_validation() -> None:
    res = t.min_cost_flow([5, -5], [(0, 1, 1, 3)])
    assert res["status"] == "infeasible" and res["shipped"] == 3 and res["required"] == 5
    with pytest.raises(ValueError):
        t.min_cost_flow([1, 0], [(0, 1, 1, 1)])  # does not sum to zero
    with pytest.raises(ValueError):
        t.min_cost_flow([0, 0, 0], [(0, 1, -1, 1), (1, 2, -1, 1), (2, 0, -1, 1)])  # negative cycle
    for arc in ((0, 0, 1, 1), (0, 5, 1, 1), (0, 1, 1, -1), (0, 1, float("nan"), 1), (0, 1, 1)):
        with pytest.raises(ValueError):
            t.min_cost_flow([1, -1], [arc])
    with pytest.raises(ValueError):
        t.min_cost_flow([], [])


# --- 16.6.5 Jackson network -------------------------------------------------------------------------------
def test_jackson_tandem_matches_mm1_closed_forms() -> None:
    gamma, mu = 2.0, (5.0, 4.0)
    out = t.jackson_analysis([gamma, 0.0], [[0, 1], [0, 0]], mu, [1, 1])
    assert out["lambda"] == pytest.approx([2.0, 2.0])
    assert out["rho"] == pytest.approx([0.4, 0.5])
    assert [s["l"] for s in out["stations"]] == pytest.approx([0.4 / 0.6, 0.5 / 0.5])
    assert out["mean_sojourn"] == pytest.approx(1 / (mu[0] - gamma) + 1 / (mu[1] - gamma))
    assert out["mean_number"] == pytest.approx(gamma * out["mean_sojourn"])  # Little
    joint00 = t.jackson_state_probability([0, 0], out["lambda"], mu, [1, 1])
    assert joint00 == pytest.approx((1 - 0.4) * (1 - 0.5))


def test_jackson_feedback_flows_and_visit_ratio_little_consistency() -> None:
    gamma = [1.0, 0.5]
    routing = [[0.0, 0.6], [0.2, 0.0]]
    lam = t.jackson_flows(gamma, routing)
    assert lam[0] == pytest.approx(gamma[0] + routing[1][0] * lam[1]) and lam[1] == pytest.approx(gamma[1] + routing[0][1] * lam[0])
    out = t.jackson_analysis(gamma, routing, [3.0, 2.0], [2, 2])
    assert out["stable"] is True
    visits = sum(l_i * s["w"] for l_i, s in zip(out["lambda"], out["stations"]))
    assert out["mean_sojourn"] == pytest.approx(visits / sum(gamma))  # W = sum_i (lambda_i/gamma) W_i
    for i, s in enumerate(out["stations"]):
        assert 0.0 <= s["p_wait"] <= 1.0 and s["l"] == pytest.approx(out["lambda"][i] * s["w"])


@pytest.mark.parametrize("lam,mu,c", [(2.0, 5.0, 1), (7.0, 3.0, 3), (3.9, 1.0, 5)])
def test_mmc_marginal_is_a_distribution_with_the_erlang_mean(lam, mu, c) -> None:
    probs = [t.mmc_state_probability(n, lam, mu, c) for n in range(600)]
    assert sum(probs) == pytest.approx(1.0, abs=1e-12)
    mean = sum(n * p for n, p in enumerate(probs))
    import metro
    q = metro.erlang_c(lam, mu, c)
    assert mean == pytest.approx(q["l_q"] + lam / mu, rel=1e-9)
    wait = sum(p for n, p in enumerate(probs) if n >= c)
    assert wait == pytest.approx(q["p_wait"], rel=1e-9)


def test_jackson_instability_and_validation() -> None:
    out = t.jackson_analysis([4.0, 0.0], [[0, 1], [0, 0]], [5.0, 3.0], [1, 1])
    assert out["stable"] is False and out["unstable_stations"] == [1] and "stations" not in out
    with pytest.raises(ValueError):
        t.jackson_flows([1.0, 0.0], [[0.0, 1.0], [1.0, 0.0]])  # closed loop, not transient
    for gamma, routing in (([-1.0, 0.0], [[0, 0], [0, 0]]), ([1.0], [[0, 0], [0, 0]]), ([1.0, 0.0], [[0, 1.2], [0, 0]]), ([1.0, 0.0], [[0, -0.1], [0, 0]])):
        with pytest.raises(ValueError):
            t.jackson_flows(gamma, routing)
    with pytest.raises(ValueError):
        t.jackson_analysis([1.0], [[0.0]], [0.0], [1])
    with pytest.raises(ValueError):
        t.mmc_state_probability(0, 5.0, 1.0, 2)  # rho >= 1


def test_acuity_queue_serves_by_severity_then_arrival() -> None:
    q = t.AcuityQueue()
    for item, score in (("a", 2), ("b", 5), ("c", 5), ("d", 1), ("e", 3.5)):
        q.push(item, score)
    assert len(q) == 5
    assert [q.pop() for _ in range(5)] == ["b", "c", "e", "a", "d"]
    with pytest.raises(IndexError):
        q.pop()
    with pytest.raises(ValueError):
        q.push("x", float("nan"))


# --- 16.6 opening rule and 16.7.3 sizing ------------------------------------------------------------------
def test_t3_open_rule_needs_all_five_conditions() -> None:
    ok = {k: True for k in t.T3_OPEN_CONDITIONS}
    assert t.t3_open_check(ok) == {"may_open": True, "missing": []}
    assert t.t3_open_check({})["may_open"] is False and len(t.t3_open_check({})["missing"]) == 5
    partial = dict(ok, safety_and_legal_review=False)
    assert t.t3_open_check(partial)["missing"] == ["safety_and_legal_review"]
    assert t.t3_open_check(dict(ok, adr_amends_nb01=1))["may_open"] is False  # truthy is not True
    with pytest.raises(ValueError):
        t.t3_open_check({"made_up": True})


def test_cost_sizing_matches_the_doc_table() -> None:
    s = t.cost_sizing(40_000, 100_000, 300, 12, 1024)
    assert s["dijkstra_single_source"] == pytest.approx(2.14e6, rel=2e-3)
    assert s["brandes_exact"] == 4.0e9 and s["bfs_pass"] == 1e5 and s["k_core"] == 1e5
    assert s["dc_power_flow_dense_lu_flops"] == pytest.approx(9.0e6)
    assert s["sobol_saltelli_runs"] == 14_336
    for bad in ((1, 1, 1, 1, 1), (0, 1, 1, 1, 1), (10, 10, 10, 10, True), (10.0, 10, 10, 10, 10)):
        with pytest.raises(ValueError):
            t.cost_sizing(*bad)
