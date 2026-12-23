"""DOC-02 3.7.1-3.7.2: IDM car-following and MOBIL lane change (worked examples (C) of the doc)."""

from __future__ import annotations

import math

import pytest

import microscopic as mic

P = mic.DEFAULT_IDM


# --------------------------------------------------------------------------- 3.7.1 IDM table of the doc
@pytest.mark.parametrize(
    "v,dv,s,s_star,acc",
    [
        (10.0, 0.0, 30.0, 14.000, 0.6172),
        (10.0, 3.0, 20.0, 24.206, -0.8793),
    ],
)
def test_idm_table(v, dv, s, s_star, acc):
    assert mic.idm_s_star(v, v - dv) == pytest.approx(s_star, abs=5e-4)
    assert mic.idm_acceleration(v, v - dv, s) == pytest.approx(acc, abs=5e-5)


def test_idm_free_road_and_equilibrium_rows():
    assert mic.idm_acceleration(0.0, 0.0, math.inf) == pytest.approx(1.2)  # v = 0, empty road: a = a_max
    assert mic.idm_s_star(13.9, 0.0) == pytest.approx(2.0 + 13.9 * 1.2 + 13.9 * 13.9 / (2 * math.sqrt(1.2 * 1.8)), rel=1e-12)
    assert mic.idm_acceleration(13.9, 0.0, math.inf) == pytest.approx(0.0, abs=1e-12)  # v = v0, empty road
    assert mic.idm_s_star(13.9, 13.9) == pytest.approx(18.680, abs=5e-4)  # dv = 0
    se = mic.idm_equilibrium_spacing(10.0)
    assert se == pytest.approx(16.362, abs=5e-4)
    assert mic.idm_s_star(10.0, 10.0) == pytest.approx(14.0)
    assert mic.idm_acceleration(10.0, 10.0, se) == pytest.approx(0.0, abs=1e-12)  # the equilibrium gap really is an equilibrium


def test_idm_equilibrium_flow_capacity_and_jam_density():
    assert mic.idm_equilibrium_flow(10.0) == pytest.approx(1685.2, abs=0.05)
    cap = mic.idm_max_equilibrium_flow()
    assert cap["q_max_veh_h"] == pytest.approx(1698.1, abs=0.05) and cap["v_star"] == pytest.approx(9.27, abs=5e-3)
    grid = max(mic.idm_equilibrium_flow(0.001 * i * 13.9) for i in range(1, 1000))
    assert cap["q_max_veh_h"] >= grid - 1e-9 and cap["q_max_veh_h"] - grid < 0.01  # golden section = the grid maximum
    assert mic.idm_jam_density() == pytest.approx(142.9, abs=0.05)
    assert mic.idm_equilibrium_flow(0.0) == 0.0 and mic.idm_equilibrium_flow(13.9) == 0.0  # q_e -> 0 at both ends


def test_no_silent_clamp_at_or_above_the_desired_speed():
    assert math.isinf(mic.idm_equilibrium_spacing(13.9))  # the old max(1e-12, .) clamp returned 1.868e7
    for v in (13.9000001, 20.0):
        with pytest.raises(ValueError):
            mic.idm_equilibrium_spacing(v)
    for v in (-1.0, float("nan")):
        with pytest.raises(ValueError):
            mic.idm_equilibrium_spacing(v)


def test_equilibrium_speed_is_the_inverse_of_the_spacing():
    for v in (0.0, 0.5, 3.0, 9.27, 13.0, 13.89):
        assert mic.idm_equilibrium_speed(mic.idm_equilibrium_spacing(v)) == pytest.approx(v, abs=1e-9)
    assert mic.idm_equilibrium_speed(2.0) == 0.0 and mic.idm_equilibrium_speed(1.0) == 0.0  # at or below s0: standstill
    assert mic.idm_equilibrium_speed(math.inf) == 13.9
    with pytest.raises(ValueError):
        mic.idm_equilibrium_speed(0.0)


def test_idm_monotonicity_and_clamp():
    gaps = [2.0, 5.0, 10.0, 20.0, 50.0, 200.0]
    a = [mic.idm_acceleration(10.0, 10.0, s) for s in gaps]
    assert all(x < y for x, y in zip(a, a[1:]))  # more room, more acceleration
    assert mic.idm_acceleration(10.0, 5.0, 20.0) < mic.idm_acceleration(10.0, 10.0, 20.0) < mic.idm_acceleration(10.0, 15.0, 20.0)  # closing speed brakes
    assert mic.idm_acceleration(10.0, 0.0, 0.5) == pytest.approx(-9.0)  # emergency clamp a >= -b_max
    assert mic.idm_acceleration(10.0, 0.0, 0.0) == -9.0 and mic.idm_acceleration(10.0, 0.0, -1.0) == -9.0
    assert mic.idm_acceleration(10.0, 0.0, 0.5, {"b_max": 7.0}) == pytest.approx(-7.0)


def test_semi_implicit_euler_example():
    v, x = mic.idm_step(10.0, 100.0, 10.0, 30.0)
    assert v == pytest.approx(10.3086, abs=5e-5) and x == pytest.approx(105.1543, abs=5e-5)  # doc: v+ = 10.3086, x+ = 105.1543
    # position uses the NEW velocity (semi-implicit), speeds never go negative
    v2, x2 = mic.idm_step(0.2, 0.0, 0.0, 0.5)
    assert v2 == 0.0 and x2 == 0.0
    with pytest.raises(ValueError):
        mic.idm_step(10.0, 0.0, 10.0, 30.0, dt=0.0)


def test_follower_converges_to_the_equilibrium_gap():
    v, x, xl, vl = 10.0, 0.0, 45.0, 10.0
    for _ in range(2000):
        v, x = mic.idm_step(v, x, vl, xl - 5.0 - x)
        xl += vl * 0.5
    assert xl - 5.0 - x == pytest.approx(mic.idm_equilibrium_spacing(10.0), abs=1e-6) and v == pytest.approx(10.0, abs=1e-9)


def test_leader_braking_to_a_stop_leaves_a_gap_of_about_s0():
    v, x, xl, vl, gaps = 10.0, 0.0, 40.0, 10.0, []
    for _ in range(400):
        gap = xl - 5.0 - x
        gaps.append(gap)
        v, x = mic.idm_step(v, x, vl, gap)
        vl = max(0.0, vl - 1.0)  # 2 m/s^2 over 0.5 s
        xl += vl * 0.5
    assert min(gaps) > 1.9 and v == 0.0 and xl - 5.0 - x == pytest.approx(2.0, abs=0.01)  # no collision, standstill gap s0


def test_parameter_domains_dat_prm_01():
    assert mic.idm_param_violations() == []
    assert mic.idm_param_violations({"T": 0.5}) and mic.idm_param_violations({"a": 3.0}) and mic.idm_param_violations({"b": 0.5})
    assert mic.idm_param_violations({"s0": 0.5}) and mic.idm_param_violations({"l_veh": 2.0}) and mic.idm_param_violations({"b_max": 5.0})
    assert mic.idm_param_violations({"delta": 2.0})  # delta is fixed at 4
    assert mic.idm_param_violations({"v0": 3.0})  # the interval is open at 3
    assert mic.idm_param_violations({"v0": 20.0}, v_f_max=16.7) and not mic.idm_param_violations({"v0": 16.7}, v_f_max=16.7)


def test_macro_micro_consistency_preflight():
    r = mic.macro_consistency(None, 1800.0, 150.0)
    assert r["ok"] and r["rel_dev_q"] == pytest.approx(-0.057, abs=5e-4) and r["rel_dev_rho_j"] == pytest.approx(-0.048, abs=5e-4)
    bad = mic.macro_consistency(None, 1500.0, 150.0)  # +13 % capacity mismatch -> spurious bottleneck at the zone boundary
    assert not bad["ok"] and bad["code"] == "E-SIM-012"
    assert not mic.macro_consistency(None, 1800.0, 120.0)["ok"]
    assert mic.macro_consistency({"T": 1.0}, 1800.0, 150.0)["q_max_idm"] > mic.macro_consistency(None, 1800.0, 150.0)["q_max_idm"]  # shorter headway, more capacity
    with pytest.raises(ValueError):
        mic.macro_consistency(None, 0.0, 150.0)


# --------------------------------------------------------------------------- 3.7.2 MOBIL
DOC = dict(v=10.0, lead_v=8.0, lead_gap=15.0, follower_v=10.0, follower_gap=20.0, t_lead_v=11.0, t_lead_gap=40.0, t_follower_v=10.0, t_follower_gap=20.0)


def test_mobil_doc_example_all_six_accelerations():
    r = mic.mobil_lane_change(**DOC)
    a = r["accels"]
    assert a["a_c"] == pytest.approx(-1.4298, abs=5e-5) and a["a_c_target"] == pytest.approx(0.7943, abs=5e-5)
    assert a["a_n"] == pytest.approx(0.8466, abs=5e-5) and a["a_n_target"] == pytest.approx(0.2905, abs=5e-5)
    assert a["a_o"] == pytest.approx(0.2905, abs=5e-5) and a["a_o_target"] == pytest.approx(0.5539, abs=5e-5)
    assert r["safety_ok"] and r["change_lane"] and r["reason"] == "incentive"
    assert r["incentive"] == pytest.approx(2.1363, abs=5e-5)  # 2.2241 + 0.3 (-0.5561 + 0.2634)
    assert r["incentive"] != pytest.approx(2.2733, abs=1e-3)  # the value the pre-audit code returned (wrong a_n, a_o~)
    assert r["validity"]["code"] == "E-SIM-012"


def test_mobil_politeness_interpolates_between_selfish_and_full_accounting():
    selfish = mic.mobil_lane_change(**DOC, p=0.0)["incentive"]
    polite = mic.mobil_lane_change(**DOC, p=1.0)["incentive"]
    assert selfish == pytest.approx(2.2241, abs=5e-5) and polite == pytest.approx(2.2241 - 0.5561 + 0.2634, abs=1e-4)
    mid = mic.mobil_lane_change(**DOC, p=0.3)["incentive"]
    assert mid == pytest.approx(selfish + 0.3 * (polite - selfish), abs=1e-12)  # linear in p


def test_mobil_safety_criterion():
    bad = {**DOC, "t_follower_v": 16.0, "t_follower_gap": 6.0}  # a fast new follower right behind the cut-in point
    r = mic.mobil_lane_change(**bad)
    assert r["accels"]["a_n_target"] < -4.0 and not r["safety_ok"] and not r["change_lane"] and r["reason"] == "unsafe"
    loose = mic.mobil_lane_change(**bad, b_safe=50.0)  # the same situation passes a looser b_safe: the criterion is what blocks it
    assert loose["safety_ok"]


def test_mobil_no_room_and_lock_out():
    for key in ("t_lead_gap", "t_follower_gap"):
        r = mic.mobil_lane_change(**{**DOC, key: 0.0})
        assert not r["change_lane"] and r["reason"] == "no_room"
        assert not mic.mobil_lane_change(**{**DOC, key: -3.0})["change_lane"]
    locked = mic.mobil_lane_change(**DOC, time_since_last_change=1.0, t_lc=3.0)
    assert not locked["change_lane"] and locked["reason"] == "locked" and locked["incentive"] > 2.0  # incentive is reported, the change is not made
    assert mic.mobil_lane_change(**DOC, time_since_last_change=3.0, t_lc=3.0)["change_lane"]  # T_lc elapsed
    assert mic.mobil_lane_change(**DOC, time_since_last_change=None)["change_lane"]


def test_mobil_threshold_and_bias():
    assert mic.mobil_lane_change(**DOC, a_bias=2.0)["change_lane"]  # 2.1363 > 0.1 + 2.0
    r = mic.mobil_lane_change(**DOC, a_bias=2.1)
    assert not r["change_lane"] and r["reason"] == "no_gain" and r["threshold"] == pytest.approx(2.2)
    free = dict(v=10.0, lead_v=10.0, lead_gap=math.inf, follower_v=0.0, follower_gap=math.inf, t_lead_v=10.0, t_lead_gap=math.inf, t_follower_v=0.0, t_follower_gap=math.inf)
    r = mic.mobil_lane_change(**free)  # nothing to gain on an empty road
    assert r["incentive"] == pytest.approx(0.0, abs=1e-12) and not r["change_lane"]


def test_mobil_missing_neighbours_contribute_nothing():
    no_old = {**DOC, "follower_gap": math.inf}
    r = mic.mobil_lane_change(**no_old)
    assert r["accels"]["a_o"] == 0.0 and r["accels"]["a_o_target"] == 0.0
    assert r["incentive"] == pytest.approx(2.2241 + 0.3 * (0.2905 - 0.8466), abs=1e-4)
    no_new = {**DOC, "t_follower_gap": math.inf}
    r = mic.mobil_lane_change(**no_new)
    assert r["safety_ok"] and r["accels"]["a_n"] == 0.0  # nobody can be endangered
    assert r["incentive"] == pytest.approx(2.2241 + 0.3 * (0.5539 - 0.2905), abs=1e-4)
    no_target_lead = {**DOC, "t_lead_gap": math.inf}  # free road in the target lane: the new follower gains nothing from the cut-in
    assert mic.mobil_lane_change(**no_target_lead)["accels"]["a_n"] == pytest.approx(mic.idm_acceleration(10.0, 0.0, math.inf))


def test_mobil_uses_the_vehicle_length_when_chaining_gaps():
    short = mic.mobil_lane_change(**DOC, l_veh=3.0)["accels"]
    longer = mic.mobil_lane_change(**DOC, l_veh=9.0)["accels"]
    assert short["a_o_target"] < longer["a_o_target"] and short["a_n"] < longer["a_n"]  # a longer subject leaves more room to both followers
    assert mic.mobil_lane_change(**DOC, l_veh=5.0)["accels"] == mic.mobil_lane_change(**DOC)["accels"]
    custom = mic.mobil_lane_change(**DOC, idm_params={"T": 1.6})["accels"]
    assert custom["a_c"] != mic.mobil_lane_change(**DOC)["accels"]["a_c"]


def test_mobil_is_antisymmetric_in_the_two_lanes_for_mirror_situations():
    # exchanging the roles of the two lanes: a change that is attractive one way is not the other way
    mirror = dict(
        v=10.0, lead_v=11.0, lead_gap=40.0, follower_v=10.0, follower_gap=20.0,
        t_lead_v=8.0, t_lead_gap=15.0, t_follower_v=10.0, t_follower_gap=20.0,
    )
    assert mic.mobil_lane_change(**DOC)["change_lane"] and not mic.mobil_lane_change(**mirror)["change_lane"]
    assert mic.mobil_lane_change(**DOC, p=0.0)["incentive"] == pytest.approx(-mic.mobil_lane_change(**mirror, p=0.0)["incentive"], abs=1e-12)
