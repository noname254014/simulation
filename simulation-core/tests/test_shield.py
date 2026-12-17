"""DOC-02 section 14.5: shield chi_1..chi_7, fallback ladder F1-F4, OOD."""

from __future__ import annotations

import pytest

import invariant_gate as ig
import shield as sh


# --------------------------------------------------------------------------- legacy shield_filter: unsafe "safe_action"
def test_shield_filter_flags_a_repair_that_is_still_unsafe():
    ok = sh.shield_filter({"occ": 8.0}, {"occ": 5.0}, [{"state_key": "occ", "limit": 10.0, "direction": "max"}], max_correction=5.0)
    assert ok["safe"] and ok["unresolved"] == [] and ok["safe_action"]["occ"] == pytest.approx(2.0) and ok["was_modified"]
    # needed correction is -8 but max_correction is 1: the clamp cannot restore the constraint -> must be reported, not returned as "safe"
    bad = sh.shield_filter({"occ": 10.0}, {"occ": 3.0}, [{"state_key": "occ", "limit": 2.0, "direction": "max"}], max_correction=1.0)
    assert not bad["safe"] and bad["unresolved"][0]["key"] == "occ" and bad["unresolved"][0]["post_value"] == pytest.approx(9.0)
    low = sh.shield_filter({"q": 1.0}, {"q": -4.0}, [{"state_key": "q", "limit": 5.0, "direction": "min"}], max_correction=1.0)
    assert not low["safe"] and low["unresolved"][0]["direction"] == "min"
    clean = sh.shield_filter({"occ": 1.0}, {"occ": 1.0}, [{"state_key": "occ", "limit": 10.0}])
    assert clean["safe"] and not clean["was_modified"]


# --------------------------------------------------------------------------- MOD_INT_SHIELD
def _ok(a, s):
    return True


def _no(a, s):
    return False


def test_all_checks_pass_and_the_unevaluated_ones_are_listed_not_silently_passed():
    v = sh.mod_int_shield({"x": 1}, {}, {1: _ok, 2: _ok, 3: _ok, 4: _ok, 7: _ok})
    assert v["verdict"] == "ACCEPT" and v["checked"] == [1, 2, 3, 4, 7] and v["not_evaluated"] == [5, 6] and v["events"] == []
    assert sh.mod_int_shield({}, {}, {})["not_evaluated"] == [1, 2, 3, 4, 5, 6, 7]


def test_first_failing_check_in_order_is_the_reason():
    v = sh.mod_int_shield({}, {}, {7: _no, 5: _no, 3: _no, 1: _ok})
    assert v["verdict"] == "REJECT" and v["reason"] == 3 and v["reason_name"] == "intervention_budget_conflicts"
    assert v["checked"] == [1, 3]  # later checks are not evaluated after the first failure
    assert [e["event"] for e in v["events"]] == ["EVT-INT-02", "EVT-CRT-02"] and all(e["reason"] == 3 for e in v["events"])


def test_shield_is_fail_closed():
    def boom(a, s):
        raise KeyError("missing field")

    r = sh.mod_int_shield({}, {}, {2: boom})
    assert r["verdict"] == "REJECT" and r["reason"] == 2 and "KeyError" in r["error"]
    r = sh.mod_int_shield({}, {}, {4: lambda a, s: 1})  # truthy but not a bool
    assert r["verdict"] == "REJECT" and r["reason"] == 4 and "non-bool" in r["error"]
    with pytest.raises(ValueError):
        sh.mod_int_shield({}, {}, {9: _ok})


def test_shield_is_deterministic():
    chk = {1: sh.check_schema_bounds({"u": (0.0, 1.0)}), 3: _ok}
    assert sh.mod_int_shield({"u": 0.4}, {}, chk) == sh.mod_int_shield({"u": 0.4}, {}, chk)


# --------------------------------------------------------------------------- chi_1 .. chi_7
def test_chi1_schema_bounds_and_mask():
    c = sh.check_schema_bounds({"u": (0.0, 1.0), "v": (-5.0, 5.0)}, allowed_ids={"a", "b"})
    assert c({"id": "a", "u": 0.5, "v": -5.0}, None) and c({"u": 1.0}, None)
    for bad in ({"id": "z", "u": 0.5}, {"u": 1.01}, {"w": 0.1}, {"u": float("nan")}, {"u": True}, {"u": "0.5"}, [("u", 0.5)]):
        assert not c(bad, None)


def test_chi2_topology_never_cuts_off_an_essential_node():
    nodes = ["src", "j1", "j2", "hosp", "iso"]
    edges = [("src", "j1"), ("j1", "hosp"), ("src", "j2"), ("j2", "hosp")]
    closed = lambda a: a["close"]  # noqa: E731
    chk = sh.check_topology(nodes, edges, ["src"], ["hosp"], closed)
    assert chk({"close": [("src", "j1")]}, None)  # a second route remains
    assert not chk({"close": [("src", "j1"), ("src", "j2")]}, None)  # hospital cut off
    assert not chk({"close": [("j1", "hosp"), ("hosp", "j2")]}, None)  # edge orientation is irrelevant
    cut = sh.check_topology(nodes, edges, ["src"], ["hosp", "iso"], closed)  # 'iso' was never reachable: not blamed on the action
    assert cut({"close": [("src", "j1")]}, None)
    assert sh.reachable(nodes, edges, ["src"]) == {"src", "j1", "j2", "hosp"}
    assert sh.reachable(nodes, edges, ["src"], closed=[("j1", "src")]) == {"src", "j2", "j1", "hosp"}  # still via j2 -> hosp -> j1


def test_chi3_budget_and_conflicts():
    log = sh.InterventionLog()
    log.record(0.0, "signal", 1.0, duration_s=600.0)
    log.record(100.0, "pump", 1.0, duration_s=None)
    chk = sh.check_intervention_budget(log, max_per_hour=3, conflicts={"gate": {"signal"}})
    assert chk({"lever": "ramp", "time_s": 200.0}, None)  # 2 used + this one = 3 <= 3
    log.record(150.0, "ramp", 1.0)
    assert not chk({"lever": "bus", "time_s": 200.0}, None)  # a fourth within the hour
    assert chk({"lever": "bus", "time_s": 3601.0}, None)  # the window slides
    log2 = sh.InterventionLog()
    log2.record(0.0, "signal", 1.0, duration_s=600.0)
    c2 = sh.check_intervention_budget(log2, 10, conflicts={"gate": {"signal"}})
    assert not c2({"lever": "gate", "time_s": 300.0}, None)  # conflicts with the ACTIVE signal plan
    assert c2({"lever": "gate", "time_s": 700.0}, None)  # signal plan expired
    c3 = sh.check_intervention_budget(log2, 10, conflicts={"signal": {"gate"}})  # conflict declared in the other direction
    assert not c3({"lever": "gate", "time_s": 300.0}, None) and c3({"lever": "gate", "time_s": 700.0}, None)
    with pytest.raises(ValueError):
        log2.record(-5.0, "x")  # times must not go backwards
    with pytest.raises(ValueError):
        log2.record(float("nan"), "x")


def test_chi4_role_policy():
    level = {"pump": "auto-with-shield", "signal": "suggest"}
    chk = sh.check_role_policy(lambda a, s: level[a["lever"]], approved=lambda a, s: a.get("approved", False))
    assert chk({"lever": "pump"}, None) and not chk({"lever": "signal"}, None) and chk({"lever": "signal", "approved": True}, None)


def test_chi5_service_floor():
    dry = lambda a, s: {"hosp": 0.95 - a["load"], "school": 0.9}  # noqa: E731
    chk = sh.check_service_floor(dry, {"hosp": 0.9, "school": 0.8})
    assert chk({"load": 0.04}, None) and not chk({"load": 0.06}, None)
    assert not sh.check_service_floor(dry, {"hosp": 0.9, "clinic": 0.5})({"load": 0.0}, None)  # node absent from the dry run: unverifiable


def test_chi6_dry_run_through_the_real_invariant_gate():
    gate = lambda a, s: ig.evaluate_gate([{"inv": "INV-01", "r": a["r"]}, {"inv": "INV-08", "r": 0.2}])  # noqa: E731
    chk = sh.check_dry_run_invariants(gate)
    assert chk({"r": 0.9}, None) and not chk({"r": 3.0}, None)


def test_chi7_cooldown_concurrency_reversal():
    log = sh.InterventionLog()
    log.record(0.0, "pump", +1.0, duration_s=900.0)
    log.record(10.0, "gate", +1.0, duration_s=900.0)
    chk = sh.check_cooldown_concurrency_reversal(log, cooldown_s=300.0, max_concurrent=3, min_reversal_s=1200.0)
    assert not chk({"lever": "pump", "time_s": 100.0, "value": 1.0}, None)  # cooldown
    assert chk({"lever": "signal", "time_s": 100.0, "value": 1.0}, None)  # third concurrent lever: allowed (<= 3)
    log.record(20.0, "signal", +1.0, duration_s=900.0)
    assert not chk({"lever": "bus", "time_s": 100.0, "value": 1.0}, None)  # four would be concurrent
    assert not chk({"lever": "pump", "time_s": 1000.0, "value": -1.0}, None)  # reversal 1000 s after the last push (< 1200 s)
    assert chk({"lever": "pump", "time_s": 1300.0, "value": -1.0}, None)  # reversal late enough, nothing active any more


# --------------------------------------------------------------------------- CORTEX_DECIDE, F1 / F2
def _shield(reject_ids):
    def fn(a):
        return sh.mod_int_shield(a, None, {i: (lambda act, s, i=i: act not in reject_ids.get(i, ())) for i in (1, 3, 5)})

    return fn


def test_f1_timeout_error_or_no_candidate_keeps_the_last_safe_plan_else_pi0():
    for kw, cause in (({"timed_out": True}, "timeout"), ({"error": True}, "error"), ({"candidates": []}, "no_candidate")):
        args = {"candidates": ["c1"], "shield": _shield({}), "pi0": "PI0", "last_safe_plan": "PLAN", **kw}
        d = sh.cortex_decide(**args)
        assert d["mode"] == "F1_last_safe_plan" and d["action"] == "PLAN" and d["events"] == [{"event": "EVT-CRT-03", "cause": cause}]
    expired = sh.cortex_decide(["c1"], _shield({}), "PI0", timed_out=True, last_safe_plan="PLAN", plan_expired=True)
    assert expired["mode"] == "F1_pi0" and expired["action"] == "PI0"
    none = sh.cortex_decide([], _shield({}), "PI0")
    assert none["action"] == "PI0" and none["mode"] == "F1_pi0"  # no plan at all: pi0, not a blind no-op


def test_f2_tries_the_next_ranked_candidate_up_to_n_try():
    shield = _shield({1: ("c1",), 5: ("c2",)})
    d = sh.cortex_decide(["c1", "c2", "c3", "c4"], shield, "PI0")
    assert d["mode"] == "accepted" and d["action"] == "c3"
    assert [(t["candidate"], t["verdict"], t["reason"]) for t in d["attempts"]] == [("c1", "REJECT", 1), ("c2", "REJECT", 5), ("c3", "ACCEPT", None)]
    assert [e["event"] for e in d["events"]] == ["EVT-INT-02", "EVT-CRT-02"] * 2  # one pair per rejection
    first = sh.cortex_decide(["c1", "c2"], _shield({}), "PI0")
    assert first["action"] == "c1" and len(first["attempts"]) == 1


def test_f2_exhaustion_falls_back_to_pi0_and_never_tries_a_fourth_candidate():
    shield = _shield({3: ("c1", "c2", "c3", "c4")})
    d = sh.cortex_decide(["c1", "c2", "c3", "c4"], shield, "PI0")
    assert d["mode"] == "F2_exhausted_pi0" and d["action"] == "PI0" and [t["candidate"] for t in d["attempts"]] == ["c1", "c2", "c3"]
    d2 = sh.cortex_decide(["c1", "c2", "c3", "c4"], shield, "PI0", n_try=4)
    assert len(d2["attempts"]) == 4
    short = sh.cortex_decide(["c1"], _shield({1: ("c1",)}), "PI0")  # fewer candidates than n_try
    assert short["mode"] == "F2_exhausted_pi0" and len(short["attempts"]) == 1
    for bad in (0, -1, 2.5):
        with pytest.raises(ValueError):
            sh.cortex_decide(["c1"], _shield({}), "PI0", n_try=bad)


# --------------------------------------------------------------------------- F3 / F4
def test_veto_monitor_needs_a_full_window_and_a_strict_excess():
    m = sh.VetoMonitor(window=20, rho_veto=0.10)
    assert not m.record(True)["tripped"]  # 1/1 = 100 % but the window is not full: no trip
    for _ in range(18):
        r = m.record(False)
    assert not r["full"]
    r = m.record(False)  # 20 decisions, 1 reject = 5 %
    assert r["full"] and r["rate"] == pytest.approx(0.05) and not r["tripped"]
    assert not m.record(True)["tripped"]  # the oldest (a reject) leaves, a reject enters: 1/20
    assert not m.record(True)["tripped"]  # 2/20 = 0.10 exactly: NOT above rho_veto
    assert m.record(True)["tripped"]  # 3/20 = 0.15 > 0.10
    m.clear()
    assert not m.record(False)["full"]
    for bad in ((0, 0.1), (5, -0.1), (5, 1.5)):
        with pytest.raises(ValueError):
            sh.VetoMonitor(*bad)


def test_f4_confidence_thresholds_and_w_up_hysteresis():
    c = sh.AutonomyController()
    assert c.update(T=0.9)["level"] == "auto-with-shield"
    r = c.update(T=0.45)
    assert r["level"] == "suggest" and r["events"] == ["E-VAL-006"]
    r = c.update(T=0.2)
    assert r["level"] == "off_high_risk" and r["events"] == ["EVT-VAL-02"]
    for k in range(4):  # four good steps are not enough ...
        assert c.update(T=0.7)["level"] == "off_high_risk", k
    assert c.update(T=0.55)["level"] == "off_high_risk"  # ... a dip below theta_up resets the run (0.55 < 0.6)
    for k in range(4):
        assert c.update(T=0.65)["level"] == "off_high_risk", k
    assert c.update(T=0.65)["level"] == "auto-with-shield"  # fifth consecutive T >= theta_up: restored
    assert c.update(T=None)["level"] == "auto-with-shield"  # no T this step: nothing changes


def test_f3_latch_needs_a_human_and_the_most_restrictive_level_wins():
    veto = sh.VetoMonitor(window=10, rho_veto=0.10)
    c = sh.AutonomyController(veto=veto)
    levels = [c.update(T=0.9, rejected=(k in (2, 5, 7)))["level"] for k in range(10)]
    assert levels[-1] == "suggest" and c.f3_latched  # 3/10 rejected over a full window
    for _ in range(12):
        r = c.update(T=0.95, rejected=False)
    assert r["level"] == "suggest" and r["f3_latched"]  # a clean window does NOT lift the latch by itself
    c.human_raise()
    assert c.update(T=0.95, rejected=False)["level"] == "auto-with-shield"
    c.update(T=0.1)  # F4 critical while F3 is clear
    assert c.update(T=0.1)["level"] == "off_high_risk"
    for _ in range(10):  # a full window of rejections trips F3 again
        c.update(rejected=True)
    assert c.f3_latched and c.f4_level == 2
    assert c.update()["level"] == "off_high_risk"  # most restrictive of F3 (suggest) and F4 (off_high_risk)


def test_autonomy_controller_validation():
    for kw in (dict(theta_low=0.2, theta_crit=0.3), dict(theta_up=0.4, theta_low=0.5), dict(w_up=0), dict(theta_up=1.5)):
        with pytest.raises(ValueError):
            sh.AutonomyController(**kw)
    with pytest.raises(ValueError):
        sh.AutonomyController().update(T=1.2)


# --------------------------------------------------------------------------- OOD
def test_ood_check_uses_the_full_covariance_and_the_chi_square_threshold():
    cov = [[1.0, 0.95], [0.95, 1.0]]
    x = [1.5, -1.5]  # unremarkable per coordinate, but against the strong positive correlation
    legacy = sh.ood_score(x, [0.0, 0.0], [1.0, 1.0])  # sqrt(d2) = 2.12 < 3: the diagonal rule misses it
    full = sh.ood_check(x, [0.0, 0.0], cov, level=0.99)
    assert not legacy["is_ood"] and full["is_ood"] and full["d2"] == pytest.approx(90.0, rel=1e-9)
    assert full["threshold"] == pytest.approx(9.210, abs=1e-3)
    inside = sh.ood_check([0.5, 0.4], [0.0, 0.0], cov)
    assert not inside["is_ood"] and inside["d2"] < inside["threshold"]
    with pytest.raises(ValueError):
        sh.ood_check([1.0], [0.0, 0.0], cov)
