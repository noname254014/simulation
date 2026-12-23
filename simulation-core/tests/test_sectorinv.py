"""DOC-02 section 13.8 around INV-15 ... INV-20: slow cadence, independent head law (F13), ledgers, load gate, attribution."""

from __future__ import annotations

import math

import pytest

import invariant_gate as g
import sectorinv as si

A_STAR = [[0.0, 0.2, 0.1], [0.3, 0.0, 0.2], [0.1, 0.1, 0.0]]
SLOTS = {"PWR": 5.0, "WTR": 5.3, "TEL": 5.6, "HLT": 14.3}
EDGES_NO_LAG = [("PWR", "WTR", 0), ("PWR", "TEL", 0), ("TEL", "PWR", 0), ("WTR", "HLT", 0), ("PWR", "HLT", 0),
                ("TEL", "HLT", 0)]
EDGES_LAG = [(u, v, 1 if (u, v) == ("TEL", "PWR") else lag) for u, v, lag in EDGES_NO_LAG]
PUMP = {"h_shutoff_m": 40.0, "k": 3000.0}
PIPE = {"length_m": 800.0, "diameter_m": 0.30, "c_hw": 130.0}


# --------------------------------------------------------------------------- slow cadence (ADR-051)
def test_cadence_table_and_non_multiples():
    assert {m: si.ModuleClock(m).every for m in si.SLOW_CADENCE_S} == {
        "MOD-WTR": 5, "MOD-EMG": 5, "MOD-HLT": 15, "MOD-ECO": 60, "MOD-SUP": 60}
    with pytest.raises(ValueError):
        si.ModuleClock("MOD-X", 100.0)  # 100 s is not a multiple of 60 s
    assert si.ModuleClock("MOD-TRF").every == 1  # unlisted module: every synchronisation step


def test_delta_tau_m_is_the_modules_own_interval_including_event_updates():
    wtr = si.ModuleClock("MOD-WTR")
    assert [k for k in range(0, 16) if wtr.due(k)] == [5, 10, 15]  # step 0 is the initial condition
    assert wtr.update(5) == 300.0
    wtr.request_event(7)
    assert wtr.due(7) and wtr.update(7) == 120.0  # event update: 2 steps after the previous one
    assert wtr.update(10) == 180.0  # next scheduled update measured from the event update
    with pytest.raises(ValueError):
        wtr.update(11)
    eco = si.ModuleClock("MOD-ECO")
    assert eco.update(60) == 3600.0 and eco.update(120) == 3600.0  # never dtau = 60 s
    with pytest.raises(ValueError):
        eco.update(120)  # must move forward


def test_a_skipped_step_is_not_evaluated_and_never_counts_as_green():
    clocks = {"MOD-WTR": si.ModuleClock("MOD-WTR"), "MOD-ECO": si.ModuleClock("MOD-ECO")}
    calls: list[tuple[str, float]] = []

    def make(name: str):
        def check(dt_m: float):
            calls.append((name, dt_m))
            return g.inv16_stock(100.0, 100.0, 0.0, 0.0, 0.0, dt_m, 1200.0)
        return check

    scan = si.CadenceScan()
    out = None
    for k in range(1, 121):
        out = scan.step(k, clocks, {n: make(n) for n in clocks})
    cov = scan.coverage()
    assert cov["MOD-WTR"] == {"evaluated": 24, "skipped": 96, "red": 0}
    assert cov["MOD-ECO"] == {"evaluated": 2, "skipped": 118, "red": 0}
    assert len([c for c in calls if c[0] == "MOD-ECO"]) == 2  # the check is *called* only when due
    assert scan.green_checks() == 26  # 24 + 2, not 240
    assert out["MOD-WTR"] == {"evaluated": False, "r": None} or out["MOD-WTR"]["evaluated"]
    assert all(r["r"] is None for r in scan.rows if not r["evaluated"])


def test_stock_balance_uses_the_owning_modules_interval():
    s0, f_in, f_out, s_max = 500.0, 0.05, 0.01, 1200.0
    dt_m = si.ModuleClock("MOD-ECO").update(60)  # 3600 s
    s1 = s0 + dt_m * (f_in - f_out)
    assert not g.inv16_stock(s0, s1, f_in, f_out, 0.0, dt_m, s_max)["red"]
    wrong = g.inv16_stock(s0, s1, f_in, f_out, 0.0, 60.0, s_max)  # synchronisation step used for a 3600 s module
    assert wrong["red"] and wrong["residual"] == pytest.approx((3600.0 - 60.0) * 0.04)


# --------------------------------------------------------------------------- INV-15: independent head law, F13
def test_pressure_demand_ratio():
    assert si.pressure_demand_ratio(-30.0) == 0.0 and si.pressure_demand_ratio(0.0) == 0.0
    assert si.pressure_demand_ratio(15.0) == 1.0 and si.pressure_demand_ratio(27.4) == 1.0
    assert si.pressure_demand_ratio(3.75) == pytest.approx(0.5)
    with pytest.raises(ValueError):
        si.pressure_demand_ratio(5.0, 10.0, 10.0)
    with pytest.raises(ValueError):
        si.pressure_demand_ratio(math.nan)


def test_edge_head_law_pipe_pump_valve():
    pipe = dict(PIPE, kind="pipe")
    assert si.edge_head_law(pipe, 0.08) == pytest.approx(g.hazen_williams_headloss(0.08, 800.0, 0.30, 130.0))
    assert si.edge_head_law(pipe, -0.08) == pytest.approx(-si.edge_head_law(pipe, 0.08))  # signed with Q
    pump = dict(PUMP, kind="pump")
    assert si.edge_head_law(pump, 0.0) == -40.0 and si.edge_head_law(pump, 0.08) == pytest.approx(-20.8)
    with pytest.raises(ValueError):
        si.edge_head_law(pump, -0.01)
    valve = {"kind": "valve", "k_minor": 5.0, "diameter_m": 0.3}
    v = 0.1 / (math.pi * 0.3**2 / 4)
    assert si.edge_head_law(valve, 0.1) == pytest.approx(5.0 * v * v / (2 * si.G_ACC))
    assert si.edge_head_law(valve, -0.1) == pytest.approx(-si.edge_head_law(valve, 0.1))
    with pytest.raises(ValueError):
        si.edge_head_law({"kind": "magic"}, 1.0)


def test_F13_chain_correct_solution_matches_the_document():
    sol = si.solve_series_chain(20.0, PIPE, 10.0, 0.080, pump=PUMP)
    assert sol["q"] == pytest.approx(0.080, abs=1e-12) and sol["xi"] == 1.0
    assert sol["h_node"] == pytest.approx(37.40, abs=5e-3)  # doc: H_2 = 37.40 m (C)
    assert sol["pressure_m"] == pytest.approx(27.40, abs=5e-3)
    scan = si.rescan_hydraulics(sol["edges"], sol["heads"], sol["flows"], node_balance=[("D", sol["q"], sol["q_act"], 0.0)],
                                q_req_total=0.080)
    assert not scan["red"] and scan["r"] < 1e-6


def test_F13_reversed_pump_loses_all_water_silently_and_only_the_head_law_notices():
    bad = si.solve_series_chain(20.0, PIPE, 10.0, 0.080, pump=PUMP, pump_sign=-1)
    assert bad["q"] == 0.0 and bad["xi"] == 0.0 and bad["pressure_m"] == pytest.approx(-30.0)  # doc: -30 m => xi = 0
    cont = g.inv15_hydraulics(node_continuity=[("D", bad["q"], bad["q_act"], 0.0)], q_req_total=0.080)
    assert not cont["red"]  # continuity is satisfied exactly: Q = q_act = 0
    scan = si.rescan_hydraulics(bad["edges"], bad["heads"], bad["flows"],
                                node_balance=[("D", bad["q"], bad["q_act"], 0.0)], q_req_total=0.080)
    assert scan["red"] and scan["code"] == "E-VAL-002"
    assert scan["r_head"] == pytest.approx(80.0 / 1e-4)  # error 2 H_p(0) = 80 m
    assert scan["offenders"][0][0] == ("b", "pump")
    # the stock and service-level books are internally consistent
    assert not g.inv16_stock(100.0, 100.0, 0.0, 0.0, 0.0, 300.0, 1200.0)["red"]


def test_pressure_driven_solution_satisfies_Q_equals_q_req_xi():
    weak = {"h_shutoff_m": 4.0, "k": 800.0}  # pressure falls inside the (0, 15) m window
    sol = si.solve_series_chain(20.0, PIPE, 10.0, 0.080, pump=weak)
    assert 0.0 < sol["xi"] < 1.0 and 0.0 < sol["q"] < 0.080
    assert sol["q"] == pytest.approx(0.080 * si.pressure_demand_ratio(sol["pressure_m"]), rel=1e-9)
    scan = si.rescan_hydraulics(sol["edges"], sol["heads"], sol["flows"], node_balance=[("D", sol["q"], sol["q_act"], 0.0)],
                                q_req_total=0.080)
    assert not scan["red"]


def test_chain_without_pump_and_rescan_detects_a_wrong_valve_loss():
    sol = si.solve_series_chain(60.0, PIPE, 10.0, 0.05)
    assert "pump" not in sol["edges"] and sol["edges"]["pipe"]["from"] == "R"
    assert not si.rescan_hydraulics(sol["edges"], sol["heads"], sol["flows"])["red"]
    edges = {"v": {"kind": "valve", "from": "A", "to": "B", "k_minor": 5.0, "diameter_m": 0.3}}
    h_loss = si.edge_head_law(edges["v"], 0.1)
    ok = si.rescan_hydraulics(edges, {"A": 30.0, "B": 30.0 - h_loss}, {"v": 0.1})
    assert not ok["red"]
    bad = si.rescan_hydraulics(edges, {"A": 30.0, "B": 30.0 - 2 * h_loss}, {"v": 0.1})  # loss counted twice
    assert bad["red"] and bad["code"] == "E-VAL-002"
    with pytest.raises(ValueError):
        si.solve_series_chain(20.0, PIPE, 10.0, 0.08, pump=PUMP, pump_sign=0)


# --------------------------------------------------------------------------- INV-16 ledger
def test_stock_ledger_balances_transfers_and_declared_losses():
    led = si.StockLedger({"T1": (600.0, 1200.0), "T2": (100.0, 1200.0)})
    res = led.step(300.0, f_in={"T1": 0.010}, f_out={"T2": 0.004}, loss={"T1": 0.002}, transfers=[("T1", "T2", 0.003)])
    assert res["accepted"] and not res["red_stocks"] and res["r_system"] <= 1.0
    assert led.s["T1"] == pytest.approx(600.0 + 300.0 * (0.010 - 0.002 - 0.003))
    assert led.s["T2"] == pytest.approx(100.0 + 300.0 * (0.003 - 0.004))
    # a transfer creates no goods: with no external flow the total moves only by the declared loss
    before = sum(led.s.values())
    led.step(300.0, loss={"T2": 0.001}, transfers=[("T1", "T2", 0.5)])
    assert sum(led.s.values()) == pytest.approx(before - 300.0 * 0.001)


def test_stock_ledger_rejects_out_of_range_atomically_without_clipping():
    led = si.StockLedger({"T": (10.0, 100.0)})
    res = led.step(10.0, f_out={"T": 5.0})  # would reach -40
    assert not res["accepted"] and res["red_stocks"] == ["T"] and led.s["T"] == 10.0
    assert res["records"]["T"]["r_bounds"] > 1.0
    over = led.step(10.0, f_in={"T": 50.0})  # would reach 510 > S_max
    assert not over["accepted"] and led.s["T"] == 10.0
    with pytest.raises(ValueError):
        led.step(1.0, loss={"T": -1.0})  # declared losses are >= 0
    with pytest.raises(ValueError):
        si.StockLedger({"T": (101.0, 100.0)})


def test_F12_leak_stock_ledger_vs_unbooked_loss():
    led = si.StockLedger({"tank": (600.0, 1200.0)})
    for _ in range(288):  # 24 h of 300 s updates with the leak booked: balanced
        assert led.step(300.0, f_in={"tank": 0.010}, f_out={"tank": 0.004}, loss={"tank": 0.002})["accepted"]
    ghost = 288 * 300.0 * 0.002 / 1200.0
    assert ghost == pytest.approx(0.144)  # doc: 172.8 m3 = 14.4 % of S_max would be ghost water without booking
    assert led.s["tank"] == pytest.approx(600.0 + 288 * 300.0 * 0.004)


# --------------------------------------------------------------------------- INV-17 ledgers
def _seir() -> si.CompartmentLedger:
    return si.CompartmentLedger({("p1", "S"): 900.0, ("p1", "I"): 100.0, ("p2", "S"): 500.0, ("p2", "I"): 0.0,
                                 ("p1", "R"): 0.0, ("p2", "R"): 0.0})


def test_compartment_ledger_conserves_with_transfers_births_and_migration():
    led = _seir()
    for _ in range(50):
        r = led.step(60.0, transfers=[(("p1", "S"), ("p1", "I"), 0.1), (("p1", "I"), ("p1", "R"), 0.05),
                                      (("p1", "S"), ("p2", "S"), 0.05), (("p2", "S"), ("p2", "I"), 0.02)],
                     births={("p1", "S"): 0.01}, migration={("p2", "S"): -0.003})
        assert r["accepted"]
        chk = led.check()
        assert not chk["red"] and chk["r"] < 1.0
    assert sum(led.n_p.values()) == pytest.approx(1500.0 + 50 * 60.0 * (0.01 - 0.003))


def test_compartment_ledger_rejects_negative_instead_of_clipping_and_detects_corruption():
    led = _seir()
    res = led.step(60.0, transfers=[(("p2", "I"), ("p2", "R"), 1.0)])  # p2/I is empty
    assert not res["accepted"] and res["negative"] == [("p2", "I")] and led.n[("p2", "I")] == 0.0
    led.step(10.0, transfers=[(("p1", "S"), ("p1", "I"), 0.5)])
    assert not led.check()["red"]
    led.n[("p1", "I")] += 5.0  # a compartment gains people from nowhere
    chk = led.check()
    assert chk["red"] and chk["code"] == "E-VAL-001"
    assert chk["offenders"][0][0] in (("a", "p1"), ("b", "system"))


def test_F14_evacuation_ledger_and_double_count():
    ev = si.EvacuationLedger()
    ev.order(10000.0)
    ev.move("origin", "transit", 7000.0)
    ev.move("transit", "shelter", 2500.0)
    ev.move("transit", "safe", 2000.0)
    assert ev.c == {"origin": 3000.0, "transit": 2500.0, "shelter": 2500.0, "safe": 2000.0}
    assert not ev.check()["red"]
    ev.c["transit"] += 1500.0  # the 1 500 who reached the shelter are *not* removed from transit
    res = ev.check()
    assert res["red"] and res["r"] == pytest.approx(1.5e8)
    with pytest.raises(ValueError):
        si.EvacuationLedger().move("origin", "transit", 1.0)
    with pytest.raises(ValueError):
        ev.move("origin", "origin", 1.0)
    with pytest.raises(ValueError):
        ev.order(-1.0)


# --------------------------------------------------------------------------- INV-18 ledger
def test_F15_damage_ledger_is_monotone_and_matches_the_document():
    led = si.DamageLedger({"pole": (35.0, 0.30)})
    out = []
    for w in (20.0, 30.0, 40.0, 30.0, 20.0):
        rec = led.update({"pole": w})
        assert not rec["red"]
        out.append(led.d["pole"])
    assert out == pytest.approx([0.031, 0.304, 0.672, 0.672, 0.672], abs=6e-4)


def test_damage_ledger_repair_is_an_explicit_event_and_flag_depends_only_on_d():
    led = si.DamageLedger({"a": (35.0, 0.30), "b": (35.0, 0.30)}, d0={"a": 0.8})
    assert not led.update({"a": 10.0, "b": 10.0})["red"] and led.d["a"] == 0.8
    rec = led.update({"a": 10.0, "b": 10.0}, repairs={"a": 0.1})  # completed work order
    assert not rec["red"] and led.d["a"] == 0.1
    assert si.activity_flag(0.1) and not si.activity_flag(0.8)
    assert si.activity_flag(0.5, d_fail=0.6) and not si.activity_flag(0.5, d_fail=0.5)
    # a decrease without a repair event is what INV-18 catches
    assert g.inv18_service_damage([1.0, 1.0], [0.8, 0.1], [0.1, 0.1])["red"]


# --------------------------------------------------------------------------- INV-19 / INV-20 loading
def test_load_check_green_with_the_lag_label_and_red_without_it():
    ok = si.load_check(A_STAR, SLOTS, EDGES_LAG)
    assert ok["starts_run"] and ok["code"] is None and ok["message"] == "ok" and ok["gate"]["accept"]
    assert ok["records"][1]["order"] == ["PWR", "WTR", "TEL", "HLT"]
    bad = si.load_check(A_STAR, SLOTS, EDGES_NO_LAG)  # F17
    assert not bad["starts_run"] and bad["code"] == "E-SIM-010" and bad["gate"]["fatal"]
    assert "('TEL', 'PWR')" in bad["message"] and "INV-20" in bad["message"] and "INV-19" not in bad["message"]
    assert bad["records"][1]["sccs"] == [["PWR", "TEL"]]


def test_load_check_F16_percent_read_as_fraction_names_rho():
    scaled = [[100.0 * v for v in row] for row in A_STAR]
    res = si.load_check(scaled, SLOTS, EDGES_LAG)
    assert not res["starts_run"] and res["code"] == "E-SIM-010" and "33.318" in res["message"]
    assert res["gate"]["dominant"] == "INV-19" and res["gate"]["event"]["refinable"] is False


def test_load_check_reports_negative_entries_and_runtime_q():
    neg = [[0.0, -0.1], [0.1, 0.0]]
    res = si.load_check(neg, {"A": 1.0, "B": 2.0}, [("A", "B", 0)])
    assert not res["starts_run"] and "negative entries" in res["message"]
    assert not si.load_check([[0.0, 0.1], [0.1, 0.0]], {"A": 1.0, "B": 2.0}, [("A", "B", 0)], q=[0.5, 1.0])["records"][0]["red"]
    assert si.load_check([[0.0, 0.1], [0.1, 0.0]], {"A": 1.0, "B": 2.0}, [("A", "B", 0)], q=[1.2])["records"][0]["code"] == "E-VAL-002"


def test_cross_read_labels_at_run_time():
    ok = si.check_cross_read("WTR", "PWR", SLOTS, lag=0, step=10)  # PWR(5) < WTR(5.3): staged read is legal
    assert not ok["red"] and not ok["fatal"]
    bad = si.check_cross_read("PWR", "TEL", SLOTS, lag=0, step=10)  # TEL(5.6) >= PWR(5): needs lag = 1
    assert bad["red"] and bad["fatal"] and bad["code"] == "E-SIM-010"
    assert not si.check_cross_read("PWR", "TEL", SLOTS, lag=1, step=10, reads_step=9)["red"]
    assert si.check_cross_read("PWR", "TEL", SLOTS, lag=1, step=10, reads_step=10)["red"]  # labelled lag 1 but reads staged k
    assert si.check_cross_read("WTR", "PWR", SLOTS, lag=0, step=10, reads_step=9)["red"] is False
    with pytest.raises(ValueError):
        si.check_cross_read("WTR", "XXX", SLOTS, lag=0, step=1)


def test_config_guard_rejects_atomically_a_scenario_event_that_makes_the_matrix_unstable():
    guard = si.ConfigGuard(A_STAR, SLOTS, EDGES_LAG)
    assert guard.version == 0
    mild = [[0.0, 0.25, 0.1], [0.3, 0.0, 0.2], [0.1, 0.1, 0.0]]
    assert guard.propose(a_star=mild)["accepted"] and guard.version == 1 and guard.a_star == mild
    boom = [[0.0, 0.6, 0.5], [0.7, 0.0, 0.4], [0.6, 0.5, 0.0]]  # row sums 1.1, rho = 1.1: red
    rej = guard.propose(a_star=boom)
    assert not rej["accepted"] and rej["code"] == "E-SIM-010" and guard.version == 1 and guard.a_star == mild
    cyc = guard.propose(edges=EDGES_NO_LAG)  # an event that adds the unlabelled back edge
    assert not cyc["accepted"] and guard.edges == [(u, v, int(lag)) for u, v, lag in EDGES_LAG]
    with pytest.raises(ValueError):
        si.ConfigGuard(boom, SLOTS, EDGES_LAG)  # an invalid initial configuration never starts


# --------------------------------------------------------------------------- 13.8.4 attribution and R1
def test_attribution_table():
    a15 = si.attribute_offender("INV-15")
    assert a15["module"] == "MOD-WTR" and a15["refinable"] and a15["max_r1"] == 3
    assert si.attribute_offender("INV-16", stock_kind="tank")["module"] == "MOD-WTR"
    assert si.attribute_offender("INV-16", stock_kind="fuel")["module"] == "MOD-SUP"
    assert si.attribute_offender("INV-16", stock_kind="essentials")["refinable"] is False
    assert si.attribute_offender("INV-16", stock_kind="x", stock_owner={"x": "MOD-ECO"})["module"] == "MOD-ECO"
    with pytest.raises(ValueError):
        si.attribute_offender("INV-16", stock_kind="gold")
    slots = {"MOD-HLT": 14.3, "MOD-EMG": 15.0, "MOD-POP": 3.0}
    big = si.attribute_offender("INV-17", residual_by_module={"MOD-HLT": 5.0, "MOD-EMG": 9.0, "MOD-POP": 2.0}, slots=slots)
    assert big["module"] == "MOD-EMG" and not big["refinable"]
    tie = si.attribute_offender("INV-17", residual_by_module={"MOD-HLT": 9.0, "MOD-EMG": 9.0, "MOD-POP": 1.0}, slots=slots)
    assert tie["module"] == "MOD-HLT" and tie["tied"] == ["MOD-HLT", "MOD-EMG"]  # tie -> smallest slot
    with pytest.raises(ValueError):
        si.attribute_offender("INV-17", residual_by_module={"MOD-WTR": 1.0}, slots={"MOD-WTR": 5.3})
    heal = g.inv18_service_damage([1.0], [0.8], [0.1])
    assert si.attribute_offender("INV-18", heal)["module"] == "MOD-VUL"
    bounds = g.inv18_service_damage([1.2], [0.1], [0.1])
    assert si.attribute_offender("INV-18", bounds, phi_owner="MOD-ECO")["module"] == "MOD-ECO"
    with pytest.raises(ValueError):
        si.attribute_offender("INV-18", bounds)
    for inv in ("INV-19", "INV-20"):
        a = si.attribute_offender(inv)
        assert a["module"] == "config-loader" and a["rollback"] is False and not a["refinable"]
    with pytest.raises(ValueError):
        si.attribute_offender("INV-01")


def test_inv15_r1_refinement_schedule_and_escalation():
    s = [si.inv15_refinement(a, 1e-6, 300.0) for a in (1, 2, 3)]
    assert [x["tol_conv"] for x in s] == pytest.approx([1e-7, 1e-8, 1e-9])
    assert [x["tank_dt_s"] for x in s] == [150.0, 75.0, 37.5] and [x["tank_substeps"] for x in s] == [2, 4, 8]
    assert not any(x["logic_error"] for x in s)
    esc = si.inv15_refinement(4, 1e-6, 300.0)
    assert esc["logic_error"] and esc["next"] == "R2 then E-SIM-003"
    with pytest.raises(ValueError):
        si.inv15_refinement(0, 1e-6, 300.0)


def test_gate_over_a_sector_step_accepts_clean_and_rejects_F13_with_attribution():
    good = si.solve_series_chain(20.0, PIPE, 10.0, 0.080, pump=PUMP)
    bad = si.solve_series_chain(20.0, PIPE, 10.0, 0.080, pump=PUMP, pump_sign=-1)

    def records(sol):
        return [si.rescan_hydraulics(sol["edges"], sol["heads"], sol["flows"], node_balance=[("D", sol["q"], sol["q_act"], 0.0)],
                                     q_req_total=0.080),
                g.inv16_stock(100.0, 100.0, 0.0, 0.0, 0.0, 300.0, 1200.0),
                g.inv18_service_damage([1.0, 0.0], [0.2, 0.3], [0.2, 0.3])]

    assert g.evaluate_gate(records(good))["accept"]
    rej = g.evaluate_gate(records(bad), step=77)
    assert not rej["accept"] and rej["dominant"] == "INV-15" and rej["event"]["offender_module"] == "MOD-WTR"
    assert rej["event"]["offender_module"] == si.attribute_offender("INV-15")["module"] and rej["event"]["refinable"]
