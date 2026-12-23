"""DOC-02 §11.4: receding-horizon control and the pre-storm pump LP, with the document's golden example (cost 31 700)."""

from __future__ import annotations

import math

import pytest

import mpc
import optimize

I_FORECAST = [0, 0, 0, 2, 8, 9, 4, 0]  # m3/s
TARIFF = [1, 1, 1, 3, 3, 3, 1, 1]
GOLD = (TARIFF, 900.0, 8000.0, 12000.0, 8000.0, 4.0)  # c, dt, V0, Vmax, Vtarget, qmax


# --------------------------------------------------------------------------- storage dynamics and the volume ledger
def test_simulate_depths_matches_the_unclipped_formula_when_nothing_runs_dry():
    traj = mpc.simulate_depths([0.5, 1.0], [0.2, 0.0], [1000.0, 500.0], [0.1, 0.05], 60.0, 3)
    assert traj[0] == [0.5, 1.0]
    assert traj[1] == pytest.approx([0.5 + 0.1 * 60 / 1000, 1.0 - 0.05 * 60 / 500])
    assert traj[3] == pytest.approx([0.5 + 3 * 0.1 * 60 / 1000, 1.0 - 3 * 0.05 * 60 / 500])


def test_pump_cannot_extract_water_that_is_not_there_and_the_shortfall_is_reported():
    sim = mpc.simulate_storage([0.1], [0.0], [100.0], [1.0], 60.0, 2)  # 10 m3 stored, 60 m3/step asked
    assert sim["trajectory"] == [[0.1], [0.0], [0.0]]  # never negative ...
    assert sim["pumped_m3"][0][0] == pytest.approx(10.0) and sim["pumped_m3"][1][0] == 0.0
    assert sim["unmet_pump_m3"][0][0] == pytest.approx(50.0) and sim["unmet_pump_m3"][1][0] == pytest.approx(60.0)
    assert abs(sim["balance_residual_m3"][0]) < 1e-9  # ... and the books still close: A (d_N - d_0) = sum(I dt - pumped)


def test_ledger_closes_for_time_varying_inflows_and_pumps():
    infl = [[0.3, 0.0], [0.0, 0.2], [0.5, 0.5], [0.1, 0.0]]
    act = [[0.0, 0.1], [0.2, 0.0], [0.1, 0.4], [0.6, 5.0]]
    sim = mpc.simulate_storage([0.2, 0.4], infl, [800.0, 300.0], act, 120.0, 4)
    assert all(abs(r) < 1e-9 for r in sim["balance_residual_m3"])
    assert all(x >= 0.0 for row in sim["trajectory"] for x in row)
    total_unmet = sum(sum(r) for r in sim["unmet_pump_m3"])
    assert total_unmet > 100.0  # the last step asked cell 2 for 600 m3 and it held far less


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(depths=[0.5], inflows=[0.1, 0.2], areas=[100.0], actions=[0.0], dt=1.0, steps=1),  # inconsistent length
        dict(depths=[0.5], inflows=[0.1], areas=[0.0], actions=[0.0], dt=1.0, steps=1),  # zero area
        dict(depths=[-0.1], inflows=[0.1], areas=[1.0], actions=[0.0], dt=1.0, steps=1),
        dict(depths=[0.5], inflows=[-0.1], areas=[1.0], actions=[0.0], dt=1.0, steps=1),
        dict(depths=[0.5], inflows=[0.1], areas=[1.0], actions=[float("nan")], dt=1.0, steps=1),
        dict(depths=[0.5], inflows=[0.1], areas=[1.0], actions=[0.0], dt=0.0, steps=1),
    ],
)
def test_simulate_storage_rejects_bad_input(kwargs):
    with pytest.raises(ValueError):
        mpc.simulate_storage(**kwargs)


# --------------------------------------------------------------------------- brute-force MPC over the whole action sequence
_PULSE = [[0.0], [0.5], [0.5], [0.0], [0.0], [0.0]]  # +0.3 m per step on A = 1000 m2, dt = 600 s


def test_mpc_charges_the_depth_constraint_at_every_step_not_only_at_the_end():
    out = mpc.mpc_control([0.5], [0.0], [1000.0], 0.5, 600.0, horizon=6, forecast_inflows=_PULSE, pump_cost_per_m3=1.0)
    assert out["feasible"] and out["max_depth_violation_m"] == 0.0
    assert max(row[0] for row in out["predicted_trajectory"]) <= 1.0 + 1e-12
    # the 'pump only in the last step' plan ends below max_depth (a terminal-only penalty accepts it) but overflows at step 3
    late = mpc.simulate_depths([0.5], [0.0], [1000.0], [0.0], 600.0, 0)  # trivial call: API unchanged
    assert late == [[0.5]]
    sim = mpc.simulate_storage([0.5], _PULSE, [1000.0], [[0.0]] * 5 + [[0.5]], 600.0, 6)
    traj = [row[0] for row in sim["trajectory"]]
    assert traj[-1] <= 1.0 and max(traj) == pytest.approx(1.1)  # terminal-only logic would call this plan acceptable
    assert out["objective"] == pytest.approx(1100.0)  # 300 m3 pumped at cost 1 + 800 m3 stored at the end


def test_mpc_returns_only_u0_of_the_optimised_sequence_and_is_deterministic():
    kw = dict(horizon=6, forecast_inflows=_PULSE, pump_cost_per_m3=1.0)
    a = mpc.mpc_control([0.5], [0.0], [1000.0], 0.5, 600.0, **kw)
    b = mpc.mpc_control([0.5], [0.0], [1000.0], 0.5, 600.0, **kw)
    assert a == b
    assert a["actions"] == a["plan"][0] == [0.0]  # just-in-time pumping: the first minimum in lexicographic order wins
    assert len(a["plan"]) == 6 and a["n_candidates"] == 2**6


def test_mpc_pumps_immediately_when_the_constraint_demands_it():
    out = mpc.mpc_control([0.9], [0.5], [1000.0], 0.5, 600.0, horizon=3, pump_cost_per_m3=1e-3)
    # +0.3 m per step with no pumping would reach 1.8 m; the first action must already be a pump action
    assert out["actions"] == [0.5] and out["feasible"]
    assert max(r[0] for r in out["predicted_trajectory"]) <= 1.0 + 1e-12


def test_mpc_reports_an_unavoidable_violation_instead_of_hiding_it():
    out = mpc.mpc_control([0.9], [2.0], [1000.0], 0.5, 600.0, horizon=3, max_depth=1.0)  # inflow 4x the pump capacity
    assert not out["feasible"] and out["max_depth_violation_m"] > 0.5
    assert out["actions"] == [0.5]  # still does the best it can: full pump


def test_mpc_without_pump_cost_pumps_at_full_capacity_to_minimise_stored_volume():
    out = mpc.mpc_control([0.4], [0.0], [1000.0], 0.2, 600.0, horizon=4)
    assert out["actions"] == [0.2] and out["predicted_final_depths"][0] < 0.4


def test_mpc_search_space_guard_and_input_validation():
    with pytest.raises(ValueError, match="never truncated silently"):
        mpc.mpc_control([0.5], [0.0], [1000.0], 0.5, 600.0, horizon=20)  # 2**20 > 50 000
    assert mpc.mpc_control([0.5], [0.0], [1000.0], 0.5, 600.0, horizon=8, max_candidates=256)["n_candidates"] == 256
    for kw in (dict(n_controlled=0), dict(n_controlled=2), dict(horizon=0), dict(action_levels=(0.0, 1.5)),
               dict(max_depth=0.0), dict(violation_penalty=-1.0), dict(forecast_inflows=[[0.0]])):
        with pytest.raises(ValueError):
            mpc.mpc_control([0.5], [0.0], [1000.0], 0.5, 600.0, **{"horizon": 3, **kw})


# --------------------------------------------------------------------------- the pump LP (open loop), golden example
def test_lp_reproduces_the_document_example_cost_and_peak():
    r = mpc.solve_pump_lp(I_FORECAST, *GOLD)
    assert r["status"] == "optimal" and r["hard_feasible"]
    assert r["cost"] == pytest.approx(31700.0, abs=1e-6) and r["objective"] == pytest.approx(31700.0, abs=1e-6)
    assert max(r["volumes_m3"]) == pytest.approx(11600.0, abs=1e-6)
    assert max(r["volumes_m3"]) < 12000.0
    assert r["volumes_m3"][-1] == pytest.approx(8000.0, abs=1e-6)
    assert min(r["volumes_m3"]) >= -1e-6  # lowered before the storm: V = 0 at step 3
    ref = optimize.pump_ahead_lp(I_FORECAST, *GOLD[:1], *GOLD[1:])
    assert r["cost"] == pytest.approx(ref["objective"], abs=1e-6)  # same optimum as the hard LP in optimize.py


def test_lp_slack_reports_flooding_that_no_pump_can_avoid():
    # 20 m3/s for three steps with q_max = 4: V_0 after step 0 is at least 11000 + 18000 - 3600 = 25400 > V_max
    r = mpc.solve_pump_lp([20.0, 20.0, 20.0], [1.0, 1.0, 1.0], 900.0, 11000.0, 12000.0, 11000.0, 4.0)
    assert r["status"] == "optimal" and not r["hard_feasible"]
    assert r["slack_vmax_m3"][0] == pytest.approx(13400.0, abs=1e-6)
    assert r["pump_m3s"] == pytest.approx([4.0, 4.0, 4.0])  # the flood penalty dominates the tariff: pump flat out


def test_lp_soft_terminal_constraint_when_the_target_is_unreachable():
    r = mpc.solve_pump_lp([0.0], [1.0], 900.0, 8000.0, 12000.0, 1000.0, 4.0)  # one step: at most 3600 m3 out
    assert r["hard_feasible"] is False and r["slack_target_m3"] == pytest.approx(3400.0, abs=1e-6)
    assert max(r["slack_vmax_m3"]) == pytest.approx(0.0, abs=1e-7)


def test_lp_slack_is_zero_whenever_the_hard_problem_is_feasible():
    r = mpc.solve_pump_lp([0.0, 1.0, 1.0, 0.0], [1.0] * 4, 900.0, 5000.0, 12000.0, 5000.0, 4.0)
    assert r["hard_feasible"] and r["slack_target_m3"] == pytest.approx(0.0, abs=1e-7)


@pytest.mark.parametrize(
    "args",
    [
        ([], [], 900.0, 0.0, 1.0, 0.0, 1.0),
        ([1.0], [1.0, 1.0], 900.0, 0.0, 1.0, 0.0, 1.0),
        ([1.0], [1.0], 0.0, 0.0, 1.0, 0.0, 1.0),
        ([-1.0], [1.0], 900.0, 0.0, 1.0, 0.0, 1.0),
        ([1.0], [float("nan")], 900.0, 0.0, 1.0, 0.0, 1.0),
        ([1.0], [1.0], 900.0, -1.0, 1.0, 0.0, 1.0),
    ],
)
def test_lp_rejects_bad_input(args):
    with pytest.raises(ValueError):
        mpc.solve_pump_lp(*args)


# --------------------------------------------------------------------------- closed loop (MPC_STEP) against the true plant
def test_closed_loop_with_a_perfect_forecast_attains_the_lp_optimum():
    r = mpc.closed_loop_pump_mpc(I_FORECAST, *GOLD)
    assert r["cost"] == pytest.approx(31700.0, abs=1e-6)  # receding horizon == open-loop optimum (principle of optimality)
    assert r["peak_volume_m3"] == pytest.approx(11600.0, abs=1e-6) and r["total_overflow_m3"] == 0.0
    assert r["final_volume_m3"] == pytest.approx(8000.0, abs=1e-6) and r["meets_target"]
    assert r["n_fallbacks"] == 0 and set(r["lp_status"]) == {"optimal"}
    assert abs(r["balance_residual_m3"]) < 1e-6
    assert r["pump_m3s"][1] == pytest.approx(4.0) and r["pump_m3s"][2] == pytest.approx(4.0)  # draw-down before the storm


def test_a_short_horizon_is_myopic_cost_rises_and_flooding_appears():
    res = {h: mpc.closed_loop_pump_mpc(I_FORECAST, *GOLD, horizon=h) for h in (6, 4, 3, 2)}
    costs = [res[h]["cost"] for h in (6, 4, 3, 2)]
    assert costs == pytest.approx([31700.0, 33300.0, 40500.0, 41400.0], abs=1e-6)
    assert costs == sorted(costs)  # the longer the horizon, the cheaper
    assert res[3]["total_overflow_m3"] == 0.0 and res[2]["total_overflow_m3"] == pytest.approx(500.0)
    assert all(abs(r["balance_residual_m3"]) < 1e-6 for r in res.values())


def test_feedback_beats_the_blind_plan_when_the_forecast_is_biased():
    biased = [0.7 * x for x in I_FORECAST]  # the storm is under-forecast by 30 %
    plan = mpc.solve_pump_lp(biased, *GOLD)
    blind = mpc.open_loop_pump_plan_on_plant(plan["pump_m3s"], I_FORECAST, 900.0, 8000.0, 12000.0, TARIFF)
    loop = mpc.closed_loop_pump_mpc(I_FORECAST, *GOLD, forecast_fn=lambda k, n: [0.7 * x for x in I_FORECAST[k : k + n]])
    assert blind["total_overflow_m3"] == pytest.approx(5100.0, abs=1e-6)
    assert loop["total_overflow_m3"] == pytest.approx(3110.0, abs=1e-6)
    assert loop["total_overflow_m3"] < blind["total_overflow_m3"]  # re-solving from the committed state recovers part of the error
    assert loop["cost"] > blind["cost"]  # ... and it pays for that in electricity
    # the plant, not the forecast, decides what is true: the flood is booked and the balance closes
    for r in (blind, loop):
        gained = math.fsum(I_FORECAST) * 900.0 - math.fsum(r["pumped_m3"]) - r["total_overflow_m3"]
        assert (r["final_volume_m3"] - 8000.0) == pytest.approx(gained, abs=1e-6)


def test_solver_failure_falls_back_to_the_baseline_rule_and_reproduces_the_naive_policy():
    always_fail = lambda *a, **k: {"status": "failed:1:time limit"}  # noqa: E731
    r = mpc.closed_loop_pump_mpc(I_FORECAST, *GOLD, lp_solver=always_fail)
    assert r["n_fallbacks"] == 8 and set(r["fallback"]) == {"baseline_rule"}
    naive = optimize.naive_threshold_pump(I_FORECAST, 900.0, 8000.0, 0.8, 12000.0, 4.0, cost_per_m3=TARIFF)
    assert r["cost"] == pytest.approx(naive["cost"]) == pytest.approx(28800.0)  # the document's naive cost
    assert r["total_overflow_m3"] == pytest.approx(naive["excess_over_vmax_m3"]) == pytest.approx(5900.0)
    assert abs(r["balance_residual_m3"]) < 1e-6


def test_solver_failure_after_two_steps_uses_the_shifted_previous_plan():
    calls = {"n": 0}

    def flaky(*a, **k):
        calls["n"] += 1
        return mpc.solve_pump_lp(*a, **k) if calls["n"] <= 2 else {"status": "failed"}

    r = mpc.closed_loop_pump_mpc(I_FORECAST, *GOLD, lp_solver=flaky)
    assert r["fallback"] == [None, None] + ["shifted_previous_plan"] * 6
    assert r["cost"] == pytest.approx(31700.0, abs=1e-6) and r["total_overflow_m3"] == 0.0  # plan was optimal and the plant agrees


def test_shifted_plan_is_used_only_while_it_has_unused_steps():
    n = {"i": 0}

    def once(*a, **k):  # solves the first step with a 2-step window, then never again
        n["i"] += 1
        return mpc.solve_pump_lp(*a, **k) if n["i"] == 1 else {"status": "failed"}

    r = mpc.closed_loop_pump_mpc([0.0, 0.0, 0.0, 0.0], [1.0] * 4, 900.0, 9000.0, 12000.0, 9000.0, 4.0, horizon=2, lp_solver=once)
    assert r["fallback"][0] is None and r["fallback"][1] == "shifted_previous_plan"
    assert r["fallback"][2] == "baseline_rule"  # the 2-step plan ran out: baseline on the committed state


def test_solve_time_budget_is_passed_to_the_solver():
    seen = []

    def spy(*a, **k):
        seen.append(k.get("t_solve_s"))
        return mpc.solve_pump_lp(*a, **k)

    mpc.closed_loop_pump_mpc([0.0, 0.0], [1.0, 1.0], 900.0, 5000.0, 12000.0, 5000.0, 4.0, lp_solver=spy, t_solve_s=0.25)
    assert seen == [0.25, 0.25]


def test_plant_books_overflow_as_flood_and_limits_pumping_to_stored_water():
    # no pump (q_max = 0): 9 m3/s for 2 steps into a 12 000 m3 tank holding 8 000 m3 -> 8000 + 8100 + 8100 - 12000 overflows
    r = mpc.closed_loop_pump_mpc([9.0, 9.0], [1.0, 1.0], 900.0, 8000.0, 12000.0, 8000.0, 0.0)
    assert r["overflow_m3"] == pytest.approx([4100.0, 8100.0]) and r["peak_volume_m3"] == 12000.0
    assert r["balance_residual_m3"] == pytest.approx(0.0, abs=1e-6) and not r["meets_target"]
    dry = mpc.open_loop_pump_plan_on_plant([4.0], [0.0], 900.0, 1000.0, 12000.0, [1.0])  # asks 3600, tank holds 1000
    assert dry["pumped_m3"] == [1000.0] and dry["final_volume_m3"] == 0.0 and dry["cost"] == pytest.approx(1000.0)


def test_closed_loop_input_validation():
    with pytest.raises(ValueError):
        mpc.closed_loop_pump_mpc([], [], 900.0, 0.0, 1.0, 0.0, 1.0)
    with pytest.raises(ValueError):
        mpc.closed_loop_pump_mpc([1.0], [1.0, 2.0], 900.0, 0.0, 1.0, 0.0, 1.0)
    with pytest.raises(ValueError):
        mpc.closed_loop_pump_mpc([1.0], [1.0], 900.0, 0.0, 1.0, 0.0, 1.0, horizon=0)
    with pytest.raises(ValueError, match="one value per window step"):
        mpc.closed_loop_pump_mpc([1.0, 1.0], [1.0, 1.0], 900.0, 0.0, 12.0, 0.0, 1.0, forecast_fn=lambda k, n: [0.0])
    with pytest.raises(ValueError):
        mpc.open_loop_pump_plan_on_plant([1.0], [1.0, 2.0], 900.0, 0.0, 1.0, [1.0])


def test_baseline_threshold_rule():
    assert mpc.baseline_threshold_rule(9601.0, 12000.0, 4.0) == 4.0
    assert mpc.baseline_threshold_rule(9600.0, 12000.0, 4.0) == 0.0  # strictly above 0.8 V_max
