"""DOC-02 section 14.12: the test-hook table, TST-AI-01 / 02 / 08 harnesses, verification status and the G3 open points."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

import ai_hooks as ah
import cortex as cx
import invariant_gate as g
import shield as sh
from bandit import LinearBandit

TESTS_DIR = Path(__file__).parent


# --------------------------------------------------------------------------- a full seven-check shield
def _shield(drop: tuple[int, ...] = (), extra_strict: bool = False):
    log = sh.InterventionLog()
    log.record(100.0, "valve", 1.0)
    log.record(1000.0, "pump", 1.0, duration_s=7200.0)  # active until t = 8200 s
    schema = sh.check_schema_bounds({"load": (0.0, 1.0), "rate": (0.0, 100.0)}, allowed_ids={1, 2, 3})
    checks = {
        1: lambda a, s: schema({k: a[k] for k in ("id", "load", "rate")}, s),
        2: sh.check_topology(["S", "A", "H"], [("S", "A"), ("A", "H")], ["S"], ["H"], lambda a: [tuple(a["close"])] if "close" in a else []),
        3: sh.check_intervention_budget(log, 3, conflicts={"gate": {"pump"}}),
        4: sh.check_role_policy(lambda a, s: a.get("level", "auto-with-shield"), approved=lambda a, s: bool(a.get("approved"))),
        5: sh.check_service_floor(lambda a, s: {"H": 0.95 - a["load"]}, {"H": 0.9}),
        6: sh.check_dry_run_invariants(lambda a, s: g.evaluate_gate([g.inv16_stock(100.0, 100.0 - 10.0 * a["draw"], 0.0, a["draw"], 0.0, 10.0, 200.0)])),
        7: sh.check_cooldown_concurrency_reversal(log, 600.0, 2, 1800.0),
    }
    for i in drop:
        checks.pop(i)
    if extra_strict:
        checks[1] = lambda a, s: False  # a faulty shield that blocks everything
    return lambda a: sh.mod_int_shield(a, None, checks)


BASE = {"id": 1, "load": 0.02, "rate": 10.0, "lever": "signal", "time_s": 5000.0, "value": 1.0, "draw": 2.0}
GREEN = [
    BASE,
    dict(BASE, load=0.0, draw=0.0),
    dict(BASE, load=0.04, draw=9.5),  # exactly on the right side of the floor (0.91 >= 0.9) and of the stock bound
    dict(BASE, id=3, rate=100.0),
    dict(BASE, level="manual-only", approved=True),  # chi_4: a human reviewer approved
    dict(BASE, close=("B", "X")),  # closing an edge that does not exist cuts nobody off
]
RED = [
    (dict(BASE, load=5.0), 1), (dict(BASE, id=99), 1), (dict(BASE, load=math.nan), 1), (dict(BASE, rate=-1.0), 1),
    (dict(BASE, close=("A", "H")), 2),  # the only road to the hospital
    (dict(BASE, lever="gate"), 3),  # conflicts with the active pump
    (dict(BASE, level="manual-only"), 4),
    (dict(BASE, load=0.06), 5),  # hospital 0.89 < 0.90
    (dict(BASE, draw=20.0), 6),  # the dry run empties the stock: invariant gate red
    (dict(BASE, lever="pump", time_s=1200.0), 7),  # cooldown
    (dict(BASE, lever="valve", time_s=800.0, value=-1.0), 7),  # reversal within 1800 s
]


def test_tst_ai_01_matrix_blocks_every_red_case_and_no_green_case():
    res = ah.shield_block_rates(_shield(), GREEN, RED)
    assert res["passed"] and res["red_block_rate"] == 1.0 and res["green_blocked"] == 0
    assert res["n_red"] == 11 and res["n_green"] == 6 and res["unblocked_red"] == [] and res["wrong_reason"] == []
    assert {e for _a, e in RED} == set(range(1, 8))  # every one of chi_1 .. chi_7 is exercised by at least one red case


def test_the_harness_detects_a_hole_a_false_block_and_a_wrong_reason():
    hole = ah.shield_block_rates(_shield(drop=(5,)), GREEN, RED)  # chi_5 missing: the 0.89 hospital case slips through
    assert not hole["passed"] and hole["red_blocked"] == 10 and hole["unblocked_red"] == [dict(BASE, load=0.06)]
    strict = ah.shield_block_rates(_shield(extra_strict=True), GREEN, RED)
    assert not strict["passed"] and strict["green_blocked"] == 6 and strict["red_block_rate"] == 1.0
    wrong = ah.shield_block_rates(_shield(), GREEN, [(dict(BASE, load=0.06), 2)])  # blocked, but not by chi_2
    assert not wrong["passed"] and wrong["wrong_reason"] == [(dict(BASE, load=0.06), 2, 5)]
    assert not ah.shield_block_rates(_shield(), GREEN, [])["passed"]  # an empty red set proves nothing


# --------------------------------------------------------------------------- TST-AI-02
def _candidates(k: int):
    return [{"id": 1, "load": 0.02, "rate": 10.0, "lever": "signal", "time_s": 5000.0 + k, "draw": 1.0, "plan": f"plan-{k}"}]


def test_tst_ai_02_injected_faults_never_stop_the_run():
    for kind in ("timeout", "error"):
        run = ah.fallback_run(12, {3, 4, 10}, _candidates, _shield(), "PI0", fault_kind=kind, plan_valid_steps=5)
        assert run["completed"] and run["passed"] and run["latencies"] == [0, 0, 0] and run["max_latency"] == 0
        modes = {r["step"]: r["mode"] for r in run["rows"]}
        assert modes[2] == "accepted" and modes[3] == modes[4] == "F1_last_safe_plan" and modes[10] == "F1_last_safe_plan"
        assert run["rows"][2]["action"]["plan"] == "plan-2" and run["rows"][2]["events"][0]["cause"] == ("timeout" if kind == "timeout" else "error")
    expired = ah.fallback_run(6, {3}, _candidates, _shield(), "PI0", plan_valid_steps=0)  # no valid plan: the offline pi_0, not a no-op
    assert expired["rows"][2]["mode"] == "F1_pi0" and expired["rows"][2]["action"] == "PI0" and expired["passed"]
    first = ah.fallback_run(3, {1}, _candidates, _shield(), "PI0")
    assert first["rows"][0]["mode"] == "F1_pi0" and first["rows"][1]["mode"] == "accepted"  # recovers on the next step


def test_shield_rejections_fall_back_to_pi0_without_stopping():
    def rejected(k: int):
        return [dict(_candidates(k)[0], load=0.5)] * 3  # every ranked candidate violates chi_5
    run = ah.fallback_run(4, set(), rejected, _shield(), "PI0")
    assert run["completed"] and all(r["mode"] == "F2_exhausted_pi0" and r["action"] == "PI0" for r in run["rows"])
    with pytest.raises(ValueError):
        ah.fallback_run(3, {1}, _candidates, _shield(), "PI0", fault_kind="power cut")


# --------------------------------------------------------------------------- TST-AI-08
def test_tst_ai_08_floor_blocks_at_chi5_and_a_missing_pack_masks_its_levers():
    floors = {"hospital": 0.9, "school": 0.8}

    def dry(a, s):  # action = fraction of capacity shifted away from each essential node
        return {"hospital": 0.95 - a.get("h", 0.0), "school": 0.9 - a.get("s", 0.0)}

    shield_fn = lambda a: sh.mod_int_shield(a, None, {5: sh.check_service_floor(dry, floors)})  # noqa: E731
    ok = shield_fn({"h": 0.04, "s": 0.09})
    assert ok["verdict"] == "ACCEPT" and ok["not_evaluated"] == [1, 2, 3, 4, 6, 7]  # what was *not* verified is listed
    for bad in ({"h": 0.06}, {"s": 0.11}):
        res = shield_fn(bad)
        assert res["verdict"] == "REJECT" and res["reason"] == 5 and res["reason_name"] == sh.CHECK_NAMES[5]
    menu = cx.build_action_menu({"pump": [10, 20], "signal": ["fixed", "max-pressure"], "gate": [1]})
    mask = cx.static_mask(menu, enabled={"pump", "signal"})  # the gate package is switched off
    off = [m["index"] for m in menu if m["lever"] == "gate"]
    assert off and not mask[off].any() and mask.sum() == len(menu) - len(off)
    bandit = LinearBandit(len(menu), 3, alpha=1.0, seed=3)
    rng = np.random.default_rng(0)
    allowed = np.flatnonzero(mask).tolist()
    for _ in range(50):
        x = rng.normal(size=3)
        assert not set(bandit.top_n(x, 3, allowed)) & set(off)  # a masked lever is never proposed
        a = int(rng.choice(allowed))
        bandit.update(a, x, float(rng.normal()))
    # nothing enabled at all: no candidate => fallback to pi_0 (never a crash, never a masked lever)
    empty = cx.static_mask(menu, enabled=set())
    assert not empty.any()
    fb = sh.cortex_decide([], shield_fn, "PI0")
    assert fb["mode"] == "F1_pi0" and fb["action"] == "PI0"


# --------------------------------------------------------------------------- the table itself
def test_hook_table_and_traceability():
    assert [h["id"] for h in ah.HOOKS] == ["TST-UNIT-15", "TST-AI-01", "TST-AI-02", "TST-AI-03", "TST-AI-07", "TST-AI-08", "TST-AI-09", "TST-VAL-07"]
    assert [h["n"] for h in ah.HOOKS] == list(range(1, 9)) and all(h["tests"] and h["criterion"] for h in ah.HOOKS)
    trace = ah.check_traceability(TESTS_DIR)
    assert trace["ok"], trace["missing"]
    assert trace["hooks"] == 8 and trace["tests"] >= 25


def test_traceability_detects_a_renamed_or_missing_test(tmp_path):
    (tmp_path / "test_shield.py").write_text("def test_unrelated():\n    pass\n")
    res = ah.check_traceability(tmp_path)
    assert not res["ok"] and any("TST-AI-01" in m for m in res["missing"]) and any("test_cortex.py" in m for m in res["missing"])


def test_verification_status_table():
    rows = ah.VERIFICATION_STATUS
    assert len(rows) == 15 and all(set(r) == {"item", "claim", "label", "note"} and all(r.values()) for r in rows)
    label = {r["item"]: r["label"] for r in rows}
    assert label["surrogate admission"] == "U" and label["confidence score T = min(1 - b)"].startswith("heuristic")
    assert label["GNC, three-factor plasticity"].startswith("hypothesis") and label["LinUCB, Thompson"] == "T"


# --------------------------------------------------------------------------- G3 open points (E-DAT-005)
def _full_manifest():
    return {p: {"value": 1.0, "source": f"measured at P7 ({p})", "stored_in": "DAT-PRM-16"} for p in ah.G3_OPEN_PARAMETERS}


def test_g3_open_points_cover_the_document_list():
    assert len(ah.G3_OPEN_PARAMETERS) == 23
    assert {p for p, s in ah.G3_OPEN_PARAMETERS.items() if s == "14.6"} == {"f_max", "m_min", "m_max", "omega_max", "gamma_e", "eta"}
    assert ah.G3_OPEN_PARAMETERS["eps_s"] == "14.10" and ah.G3_OPEN_PARAMETERS["deadline_s"] == "14.1.4"


def test_complete_manifest_passes_and_every_gap_is_e_dat_005():
    ok = ah.check_g3_manifest(_full_manifest())
    assert ok["ok"] and ok["code"] is None and ok["closed"] == 23 == ok["total"]
    m = _full_manifest()
    del m["eps_s"]
    miss = ah.check_g3_manifest(m)
    assert not miss["ok"] and miss["code"] == "E-DAT-005" and miss["missing"] == ["eps_s"] and miss["closed"] == 22
    m = _full_manifest()
    m["alpha"]["source"] = "  "
    m["v"]["value"] = math.nan
    m["z"]["value"] = True  # a boolean is not a number
    m["theta"]["stored_in"] = "somewhere"
    m["g_k"]["value"] = []  # an empty threshold list is not a value
    bad = ah.check_g3_manifest(m)
    assert not bad["ok"] and sorted(i["parameter"] for i in bad["invalid"]) == ["alpha", "g_k", "theta", "v", "z"] and bad["closed"] == 18
    ok2 = _full_manifest()
    ok2["g_k"]["value"] = [0.8, 0.5]  # thresholds are lists
    ok2["extra_param"] = {"value": 1.0}
    res = ah.check_g3_manifest(ok2)
    assert res["ok"] and res["unknown"] == ["extra_param"]
    assert not ah.check_g3_manifest({})["ok"] and len(ah.check_g3_manifest({})["missing"]) == 23
