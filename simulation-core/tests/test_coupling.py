"""DOC-02 section 2: hybrid dynamics, splitting/coupling, error budget, rollback ladder, SYNC_STEP contract."""

from __future__ import annotations

import math

import numpy as np
import pytest

import coupling as cp
import invariant_gate as ig
import lwr


# --------------------------------------------------------------------------- 2.1 normalised norm and the honest report
def test_weighted_norm_hand_example_and_unit_invariance():
    assert cp.weighted_norm([2.0, 3.0], [1.0, 3.0], [1.0, 4.0]) == pytest.approx(math.sqrt(1.0 * 4.0 + 4.0 * 1.0))
    # a component re-expressed in other units (x1000, sigma x1000) leaves the criterion unchanged; a raw norm would be dominated by it
    a = cp.weighted_norm([0.002, 3.0], [0.001, 3.0])
    b = cp.weighted_norm([2.0, 3.0], [1.0, 3.0])
    assert a == pytest.approx(b) and np.linalg.norm([2.0, 3.0]) != pytest.approx(np.linalg.norm([0.002, 3.0]))


def test_convergence_is_strict_and_normalised():
    sigma = [10.0, 0.5]
    assert cp.is_converged([100.0, 1.0], [100.04, 1.002], sigma, eps=0.01)  # both changes are tiny relative to sigma
    assert not cp.is_converged([100.0, 1.0], [100.0, 1.01], sigma, eps=0.01)  # 0.01/0.5 = 0.02 > 0.01 although |dS| is small
    assert not cp.is_converged([0.0], [1.0], [1.0], eps=1.0)  # ||dS|| < eps is strict


@pytest.mark.parametrize("args", [([1.0], [0.0]), ([1.0], [-1.0]), ([1.0, 2.0], [1.0]), ([float("nan")], [1.0])])
def test_weighted_norm_validation(args):
    with pytest.raises(ValueError):
        cp.weighted_norm(*args)
    with pytest.raises(ValueError):
        cp.weighted_norm([1.0], [1.0], [-1.0])
    with pytest.raises(ValueError):
        cp.is_converged([0.0], [1.0], [1.0], eps=0.0)


def test_stable_does_not_mean_good():
    bad = cp.final_report(True, J=80.0, J_baseline=60.0)  # a stable but poor equilibrium (Braess-like)
    assert bad["stable"] and bad["worse_than_baseline"] and bad["stable_but_worse"] and bad["relative_change"] == pytest.approx(1 / 3)
    good = cp.final_report(True, J=50.0, J_baseline=60.0)
    assert not good["worse_than_baseline"] and not good["stable_but_worse"]
    assert cp.final_report(False, J=50.0, J_baseline=60.0)["stable"] is False
    assert cp.final_report(True, J=0.9, J_baseline=0.8, lower_is_better=False)["worse_than_baseline"] is False  # a higher-is-better KPI
    for kwargs in ({"J_baseline": None}, {"J_baseline": float("nan")}):
        with pytest.raises(ValueError):
            cp.final_report(True, J=1.0, **kwargs)


# --------------------------------------------------------------------------- 2.3 cadence, event quantisation, ordering
@pytest.mark.parametrize("cadence,steps", [(60, 1), (300, 5), (900, 15), (3600, 60)])
def test_cadence_is_an_integer_multiple_of_dtau(cadence, steps):
    assert cp.cadence_steps(cadence, 60.0) == steps


@pytest.mark.parametrize("cadence", [30.0, 90.0, 0.0, -60.0])
def test_non_multiple_cadence_rejected(cadence):
    with pytest.raises(ValueError):
        cp.cadence_steps(cadence, 60.0)


def test_slow_modules_update_only_when_due():
    assert [k for k in range(0, 16) if cp.module_due(k, 5)] == [0, 5, 10, 15]
    with pytest.raises(ValueError):
        cp.module_due(3, 0)


def test_event_quantisation_to_the_first_boundary():
    q = cp.quantize_event(65.0, 0.0, 60.0)
    assert q["k"] == 2 and q["t_k"] == 120.0 and q["delay"] == pytest.approx(55.0)  # applied at the first boundary >= t_e
    assert cp.quantize_event(60.0, 0.0, 60.0)["delay"] == 0.0 and cp.quantize_event(60.0, 0.0, 60.0)["k"] == 1
    for te in np.linspace(0.0, 600.0, 97):
        q = cp.quantize_event(float(te), 0.0, 60.0)
        assert 0.0 <= q["delay"] < 60.0 and q["t_k"] >= te - 1e-9  # timing error <= dtau (60 s)
    with pytest.raises(ValueError):
        cp.quantize_event(-120.0, 0.0, 60.0)


def test_event_ordering_by_time_priority_seq():
    evs = [
        {"sim_time": 60, "priority": 1, "seq": 2, "id": "c"},
        {"sim_time": 60, "priority": 0, "seq": 5, "id": "b"},
        {"sim_time": 30, "priority": 9, "seq": 9, "id": "a"},
        {"sim_time": 60, "priority": 1, "seq": 1, "id": "d"},
    ]
    assert [e["id"] for e in cp.order_events(evs)] == ["a", "b", "d", "c"]
    with pytest.raises(ValueError):
        cp.order_events(evs + [{"sim_time": 60, "priority": 1, "seq": 1, "id": "dup"}])
    assert [e["id"] for e in cp.events_for_step(evs, 1, 0.0, 60.0)] == ["a", "b", "d", "c"]  # all in the window (0, 60]
    assert cp.events_for_step(evs, 2, 0.0, 60.0) == []


# --------------------------------------------------------------------------- 2.4 splitting and fixed-point coupling
A = np.array([[0.0, 1.0], [-1.0, 0.0]])
B = np.array([[-0.5, 0.0], [0.0, 0.3]])  # [A, B] != 0


def test_lie_is_first_order_and_strang_second_order():
    lie = [cp.splitting_error(A, B, [1.0, 0.5], 2.0, n, "lie") for n in (8, 16, 32, 64)]
    strang = [cp.splitting_error(A, B, [1.0, 0.5], 2.0, n, "strang") for n in (8, 16, 32, 64)]
    assert cp.observed_order(lie) == pytest.approx([1.0, 1.0, 1.0], abs=0.03)  # global O(dtau)
    assert cp.observed_order(strang) == pytest.approx([2.0, 2.0, 2.0], abs=0.01)  # global O(dtau^2)
    assert all(s < l for s, l in zip(strang, lie))


def test_lie_local_error_is_half_the_commutator():
    x = np.array([1.0, 0.5])
    for dt in (0.02, 0.01, 0.005):
        exact = cp._expm((A + B) * dt) @ x
        err = cp._expm(B * dt) @ cp._expm(A * dt) @ x - exact
        lead = cp.lie_local_error_leading(A, B, x, dt)
        assert np.linalg.norm(err - lead) < 0.1 * np.linalg.norm(lead)  # O(dtau^2) leading term, next term O(dtau^3)
    # local error scales as dt^2 (global as dt)
    e1 = np.linalg.norm(cp._expm(B * 0.02) @ cp._expm(A * 0.02) @ x - cp._expm((A + B) * 0.02) @ x)
    e2 = np.linalg.norm(cp._expm(B * 0.01) @ cp._expm(A * 0.01) @ x - cp._expm((A + B) * 0.01) @ x)
    assert e1 / e2 == pytest.approx(4.0, rel=0.05)


def test_commuting_operators_split_without_error():
    c = np.diag([-0.3, 0.2])
    d = np.diag([0.1, -0.4])
    assert cp.splitting_error(c, d, [1.0, 2.0], 3.0, 3, "lie") < 1e-12 and cp.splitting_error(c, d, [1.0, 2.0], 3.0, 3, "strang") < 1e-12
    assert np.linalg.norm(cp.lie_local_error_leading(c, d, [1.0, 2.0], 0.5)) == 0.0


def test_splitting_validation():
    with pytest.raises(ValueError):
        cp.splitting_error(A, B, [1.0, 0.0], 1.0, 0, "lie")
    with pytest.raises(ValueError):
        cp.splitting_error(A, B, [1.0, 0.0], 1.0, 4, "bogus")
    with pytest.raises(ValueError):
        cp.observed_order([1.0])


def test_contraction_converges_and_relaxation_rescues_a_non_contraction():
    r = cp.relaxed_fixed_point(lambda x: np.cos(x), [1.0])  # |Phi'| = sin(0.739) = 0.673 < 1
    assert r["converged"] and r["x"][0] == pytest.approx(0.7390851332151607, abs=1e-10) and r["rate"] == pytest.approx(0.6736, abs=2e-3)
    assert not r["diverging"] and not r["trigger_r1"]
    phi = lambda x: -1.5 * x  # |Phi'| = 1.5: not a contraction, fixed point 0
    bad = cp.relaxed_fixed_point(phi, [1.0], omega=1.0)
    assert bad["diverging"] and bad["trigger_r1"] and not bad["converged"]  # growing residuals raise R1
    lo, hi = cp.relaxation_range(-1.5)
    assert (lo, hi) == (0.0, pytest.approx(0.8))
    assert cp.relaxed_fixed_point(phi, [1.0], omega=0.5)["converged"]  # 0.5 inside (0, 0.8): factor |1 - 0.5*2.5| = 0.25
    assert not cp.relaxed_fixed_point(phi, [1.0], omega=0.9)["converged"]  # 0.9 outside: factor |1 - 0.9*2.5| = 1.25


def test_msa_relaxation_converges_where_the_plain_iteration_diverges():
    r = cp.relaxed_fixed_point(lambda x: -1.5 * x, [1.0], msa=True)  # w_k = 1/k eventually enters (0, 0.8)
    assert r["converged"] and abs(r["x"][0]) < 1e-8  # default tol
    with pytest.raises(ValueError):
        cp.relaxed_fixed_point(lambda x: x, [1.0], omega=0.0)
    with pytest.raises(ValueError):
        cp.relaxation_range(1.0)


# --------------------------------------------------------------------------- 2.5 error budget
def test_error_budget_totals_match_doc():
    t = cp.budget_totals()
    assert t["linear"] == pytest.approx(5.0) and t["rss"] == pytest.approx(math.sqrt(5.5)) and t["rss"] == pytest.approx(2.35, abs=5e-3)
    with pytest.raises(ValueError):
        cp.budget_totals({"TRF": -1.0})


def test_richardson_error_formula():
    assert cp.richardson_relative_error(10.0, 9.0, p=1.0) == pytest.approx(1.0 / 9.0)
    assert cp.richardson_relative_error(10.0, 9.0, p=2.0) == pytest.approx(1.0 / 27.0)
    # a first-order scheme: q_h = q + c h, q_{h/2} = q + c h/2  =>  E equals the true relative error of q_{h/2}
    q, c, h = 100.0, 8.0, 0.5
    q_h, q_h2 = q + c * h, q + c * h / 2
    assert cp.richardson_relative_error(q_h, q_h2, 1.0) == pytest.approx(abs(q_h2 - q) / abs(q_h2))
    for args in ((1.0, 0.0, 1.0), (1.0, 2.0, 0.0), (float("nan"), 1.0, 1.0)):
        with pytest.raises(ValueError):
            cp.richardson_relative_error(*args)


def test_budget_claim_needs_offline_estimates_via_the_gate():
    r = ig.inv03_error_bounds({"HYD": 0.8, "TRF": 1.2}, modes={"HYD": "offline", "TRF": "proxy"})
    assert not r["claim_allowed"] and r["proxy_only"] == ["TRF"]  # "E < 5 %" cannot be claimed from a proxy alone


# --------------------------------------------------------------------------- 2.6 rollback ladder and sub-step rule
def test_substep_examples_of_the_doc():
    a = lwr.ctm_substeps(60.0, [100.0], [20.0])
    assert (a["dt_star_s"], a["n_sub"], a["dt_c_s"]) == pytest.approx((4.5, 14, 60.0 / 14))
    assert lwr.ctm_substeps(60.0, [100.0], [20.0], rollbacks=3)["dt_c_s"] == pytest.approx(0.5357, abs=5e-5)  # dtau/(8 m)
    b = lwr.ctm_substeps(60.0, [100.0], [13.9])
    assert (b["dt_star_s"], b["n_sub"]) == (5.0, 12) and 13.9 * b["dt_c_s"] / 100.0 == pytest.approx(0.695)


def test_r1_halves_the_step_at_most_three_times():
    lad = cp.RollbackLadder()
    red = {"accept": False, "fatal": False, "event": {"inv": "INV-02", "refinable": True}}
    steps = [5.0 / lad.m_factor]
    for _ in range(3):
        assert lad.on_reject(red)["action"] == "R1"
        steps.append(5.0 / lad.m_factor)
    assert steps == [5.0, 2.5, 1.25, 0.625]  # m = 12: 5 -> 2.5 -> 1.25 -> 0.625 s (EVT-RUN-08)
    assert lad.on_reject(red)["action"] == "R2" and lad.m_factor == 2  # R2: restore + refine, R1 count restarts
    lad.on_accept()
    assert lad.m_factor == 2  # the refinement persists inside the window
    lad.new_window()
    assert lad.m_factor == 1


def test_failure_codes_and_unrecoverable_cases():
    lad = cp.RollbackLadder(max_r1=1, r2_per_window=1)
    cfl = {"accept": False, "fatal": False, "event": {"inv": "INV-02", "refinable": True}}
    assert [lad.on_reject(cfl)["action"] for _ in range(3)] == ["R1", "R2", "R1"]  # R2 restarts the R1 count (restore + refine, then retry)
    out = lad.on_reject(cfl)
    assert out["action"] == "FAIL" and out["code"] == "E-SIM-004"  # CFL not met at the smallest sub-step
    lad2 = cp.RollbackLadder(max_r1=0, r2_per_window=0)
    assert lad2.on_reject({"accept": False, "fatal": False, "event": {"inv": "INV-08", "refinable": True}})["code"] == "E-SIM-003"
    for gate in ({"accept": False, "fatal": True, "event": {"inv": "INV-19", "refinable": False}}, {"accept": False, "fatal": False, "event": {"inv": "INV-04", "refinable": False}}):
        assert cp.RollbackLadder().on_reject(gate)["action"] == "FAIL"  # refining cannot cure a contract error / causality bug
    assert cp.RollbackLadder(r2_per_window=0).request_r2()["action"] == "NONE"
    with pytest.raises(ValueError):
        cp.RollbackLadder(max_r1=-1)


# --------------------------------------------------------------------------- 2.2 / 2.7 SYNC_STEP executor
def _modules(cfl0: float = 0.5):
    return [
        cp.ModuleSpec("WX", ["rain"], lambda v, t, d, m: {"rain": 10.0 if 120.0 <= t < 300.0 else 0.0}),
        cp.ModuleSpec("HYD", ["depth"], lambda v, t, d, m: {"depth": v["depth"] + v["rain"] * d * 1e-3}),
        cp.ModuleSpec("TRF", ["seen", "cfl"], lambda v, t, d, m: {"seen": v["signal"], "cfl": cfl0 / m}),
        cp.ModuleSpec("SIG", ["signal", "echo"], lambda v, t, d, m: {"signal": v["signal"] + 1, "echo": v["seen"]}),
    ]


INITIAL = {"rain": 0.0, "depth": 0.0, "seen": 0, "cfl": 0.0, "signal": 0, "echo": 0, "capacity": 1.0}


def _cfl_validator(prev, staged, ctx):
    return [ig.inv02_cfl([staged["cfl"]], [staged["cfl"]])]


def test_feedback_is_delayed_by_exactly_one_step_and_earlier_modules_are_visible():
    eng = cp.SyncEngine(_modules(), INITIAL)
    out = eng.run(6)
    assert out["status"] == "completed" and out["k"] == 6
    assert out["state"]["signal"] == 6 and out["state"]["seen"] == 5  # TRF (before SIG) saw the step k-1 commit: lag of one step (ADR-041)
    assert out["state"]["echo"] == 5  # SIG (after TRF) sees TRF's *staged* value of the same step
    # WX -> HYD in the same step: rain 10 mm/h during t in [120, 300) feeds depth immediately (steps t = 120, 180, 240)
    assert out["state"]["depth"] == pytest.approx(10.0 * 60.0 * 1e-3 * 3)


def test_events_are_applied_at_the_quantised_boundary_in_priority_order():
    mods = [cp.ModuleSpec("TRF", ["flow"], lambda v, t, d, m: {"flow": v["capacity"] * 100.0})]
    init = {"flow": 100.0, "capacity": 1.0, "label": "x"}
    ev = [
        {"sim_time": 65.0, "priority": 1, "seq": 1, "field": "capacity", "value": 0.0},  # closes a link at t = 65 -> applied at t = 120
        {"sim_time": 70.0, "priority": 0, "seq": 2, "field": "label", "value": "first"},
        {"sim_time": 70.0, "priority": 1, "seq": 3, "field": "label", "value": "second"},
    ]
    eng = cp.SyncEngine(mods, init, events=ev)
    eng.step()
    assert eng.state["capacity"] == 1.0 and eng.state["flow"] == 100.0  # step 1 (window (0, 60]): nothing yet
    eng.step()
    assert eng.state["capacity"] == 0.0 and eng.state["flow"] == 0.0 and eng.state["label"] == "second"  # (priority, seq) order: last wins


def test_slow_module_updates_only_at_its_cadence():
    mods = [cp.ModuleSpec("DEM", ["fast"], lambda v, t, d, m: {"fast": v["fast"] + 1}), cp.ModuleSpec("ECO", ["slow"], lambda v, t, d, m: {"slow": v["slow"] + 1}, every=5)]
    eng = cp.SyncEngine(mods, {"fast": 0, "slow": 0})
    recs = [eng.step() for _ in range(12)]
    assert eng.state["fast"] == 12 and eng.state["slow"] == 2  # ECO ran at k = 5 and 10 only
    assert [r["k"] for r in recs if any(m == "ECO" for m, _ in r["writes"])] == [5, 10]


def test_single_writer_is_enforced():
    bad = [cp.ModuleSpec("A", ["x"], lambda v, t, d, m: {"x": 1, "y": 2})]
    with pytest.raises(cp.OwnershipError):
        cp.SyncEngine(bad, {"x": 0, "y": 0}).step()
    with pytest.raises(ValueError):
        cp.SyncEngine([cp.ModuleSpec("A", ["x"], lambda *a: {}), cp.ModuleSpec("B", ["x"], lambda *a: {})], {"x": 0})
    with pytest.raises(ValueError):
        cp.SyncEngine([cp.ModuleSpec("A", ["x"], lambda *a: {})], {"y": 0})


def test_modules_cannot_mutate_the_engine_state_through_the_view():
    def sneaky(view, t, d, m):
        local = view["data"]
        local.append(99)  # the view hands out copies: this mutates only the module's own list
        return {"out": len(local) + len(view["data"])}  # 3 (mutated copy) + 2 (fresh copy of the untouched committed list)

    eng = cp.SyncEngine([cp.ModuleSpec("A", ["out"], sneaky)], {"out": 0, "data": [1, 2]})
    eng.run(3)
    assert eng.state["data"] == [1, 2] and eng.state["out"] == 5


def test_r1_retries_the_same_step_with_doubled_substeps():
    eng = cp.SyncEngine(_modules(cfl0=3.2), INITIAL, validator=_cfl_validator)  # CFL = 3.2/m: red at m = 1, 2; green at m = 4
    rec = eng.step()
    assert rec["action"] == "ACCEPT" and rec["k"] == 1 and rec["m_factor"] == 4
    assert [e["action"] for e in eng.log] == ["R1", "R1"] and eng.status == "running"
    rec2 = eng.step()  # the doubling is a property of the step, not of the run: the next step starts again at m = 1 and pays two more R1
    assert rec2["k"] == 2 and rec2["m_factor"] == 4 and [e["action"] for e in eng.log].count("R1") == 4


def test_r2_restores_the_checkpoint_and_reruns_refined():
    eng = cp.SyncEngine(_modules(cfl0=12.0), INITIAL, validator=_cfl_validator)  # needs m = 16: beyond the 3 R1 doublings (m = 8)
    out = eng.run(2)
    assert out["status"] == "completed" and out["k"] == 2
    actions = [e["action"] for e in out["log"]]
    assert actions[:4] == ["R1", "R1", "R1", "R2"] and "RESTORE" in actions  # R1 x3, then R2 restores the checkpoint (step 0)
    assert out["state"]["cfl"] == pytest.approx(12.0 / 16.0)  # rerun at base factor 2 (x R1 doublings up to 8) = 16 sub-steps


def test_run_fails_when_r1_and_r2_are_exhausted():
    eng = cp.SyncEngine(_modules(cfl0=100.0), INITIAL, validator=_cfl_validator)
    out = eng.run(3)
    assert out["status"] == "failed" and eng.status == "failed"
    last = out["log"][-1]
    assert last["action"] == "FAIL" and last["code"] == "E-SIM-004" and out["k"] == 0  # last committed checkpoint is kept
    with pytest.raises(RuntimeError):
        eng.step()


def test_drift_requests_r2_once_per_window():
    def validator(prev, staged, ctx):
        return [ig.inv03_error_bounds({"TRF": 1.2})]  # r = 0.8: green, but the EWMA of r climbs above 0.5

    drift = ig.DriftMonitor(lam=1.0, theta=0.5, window=2)
    eng = cp.SyncEngine(_modules(), INITIAL, validator=validator, drift=drift)
    out = eng.run(5)
    assert out["status"] == "completed" and out["k"] == 5
    assert [e["action"] for e in out["log"]].count("RESTORE") == 1  # one R2 for the window; a second request returns NONE


def test_checkpoints_start_a_new_window():
    eng = cp.SyncEngine(_modules(), INITIAL, checkpoint_every=3)
    eng.run(7)
    assert eng.checkpoint[0] == 6 and eng.checkpoint[1]["signal"] == 6


def test_engine_is_deterministic_and_hash_chained():
    mk = lambda: cp.SyncEngine(_modules(), INITIAL, events=[{"sim_time": 100.0, "priority": 0, "seq": 1, "field": "capacity", "value": 0.5}])
    a, b = mk().run(8), mk().run(8)
    assert a["hash_chain"] == b["hash_chain"] and len(a["hash_chain"]) == 9  # INV-13: bit-identical committed states
    c = cp.SyncEngine(_modules(), INITIAL, events=[{"sim_time": 100.0, "priority": 0, "seq": 1, "field": "capacity", "value": 0.4}]).run(8)
    assert c["hash_chain"] != a["hash_chain"]


def test_engine_validation():
    with pytest.raises(ValueError):
        cp.SyncEngine(_modules(), INITIAL, dtau=0.0)
    with pytest.raises(ValueError):
        cp.SyncEngine(_modules(), INITIAL, checkpoint_every=0)
    with pytest.raises(ValueError):
        cp.ModuleSpec("A", [], lambda *a: {})
    with pytest.raises(ValueError):
        cp.SyncEngine(_modules(), INITIAL).run(-1)
