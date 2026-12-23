"""DOC-02 §13: INV-01 ... INV-20, normalised residuals, step gate, drift monitor, degrade ladder and the
fault-injection matrices F1-F17 (every row = one mandatory red case, §13.5 and §13.8.6)."""

from __future__ import annotations

import math

import numpy as np
import pytest

import invariant_gate as g
import lwr

# --------------------------------------------------------------------------- convoy case of §13.5 (calc11_inv)
VF, QMAX, RHO_J, DX = 13.9, 2000.0, 180.0, 100.0
FD = lwr.triangular_fd(VF, QMAX, RHO_J)
NCELL = 100
CONVOY = [0.0] * NCELL
for _i in range(10, 20):  # 10 cells at 30 PCU/km: the platoon whose free travel is 41.7 cells in 300 s
    CONVOY[_i] = 0.030


def _fluxes(rho, ghost_l, ghost_r):
    ext = [ghost_l, *rho, ghost_r]
    sending = [lwr.demand(FD, ext[i]) for i in range(len(ext) - 1)]
    receiving = [lwr.supply(FD, ext[i + 1]) for i in range(len(ext) - 1)]
    return [min(s, r) for s, r in zip(sending, receiving)], sending, receiving


def _run_convoy(dt, steps, *, loss=0.0, clip=False):
    """Godunov convoy run with the injectable faults of F1 (leaky interfaces) and F2 (clipping)."""
    rho = list(CONVOY)
    m0 = math.fsum(rho) * DX
    lo, hi = min(rho), max(rho)
    for _ in range(steps):
        gl, gr = rho[0], rho[-1]
        if clip or loss:
            y, _s, _r = _fluxes(rho, gl, gr)
            rr = dt / DX
            rho = [rho[i] - rr * (y[i + 1] - (1.0 - loss) * y[i]) for i in range(len(rho))]
        else:
            rho = lwr._step_unvalidated(FD, rho, DX, dt, gl, gr)
        if clip:
            rho = [max(0.0, v) for v in rho]
        lo, hi = min(lo, min(rho)), max(hi, max(rho))
    m1 = math.fsum(rho) * DX
    return {"rho": rho, "m0": m0, "m1": m1, "rel": (m1 - m0) / m0, "lo": lo, "hi": hi, "cfl": VF * dt / DX}


def _convoy_gate(run):
    """INV-01, 02, 06, 07, 09 for a convoy run (counts n_i = rho_i dx, capacity N_i = rho_j dx)."""
    rho = run["rho"]
    y, s, r = _fluxes(rho, rho[0], rho[-1]) if run["lo"] >= 0 and run["hi"] <= FD["rho_j"] else (None, None, None)
    out = {
        "INV-01": g.inv01_conservation(run["m0"], run["m1"], 0.0, 0.0),
        "INV-02": g.inv02_cfl([run["cfl"]], [run["cfl"]]),
        # the unclipped trajectory leaves [0, rho_j] in F3: the state series is checked at its extremes
        "INV-06": g.inv06_density([run["lo"] * DX, run["hi"] * DX], [RHO_J / 1000.0 * DX] * 2),
        "INV-09": g.inv09_finite_nonneg({"rho": [run["lo"], run["hi"]]}, nonnegative=["rho"]),
    }
    if y is not None:
        out["INV-07"] = g.inv07_flux(y, s, r, [FD["qmax"]] * len(y))
    else:
        out["INV-07"] = g._record("INV-07", math.inf, "E-VAL-002")  # an interface state outside the FD domain
    return out


def _red(results):
    return {k for k, v in results.items() if v["red"]}


# --------------------------------------------------------------------------- normalised residual
def test_normalized_residual_formula():
    assert g.normalized_residual(1e-8, 1e-9, 100.0) == pytest.approx(0.1)
    assert g.normalized_residual(-5e-9, 1e-9, 0.5) == pytest.approx(5.0)  # scale below 1 uses max(1, scale) = 1
    assert g.normalized_residual(0.0, 1e-9, 1e6) == 0.0
    assert g.normalized_residual(float("nan"), 1e-9, 1.0) == math.inf
    assert g.normalized_residual(1.0, 1e-9, float("inf")) == math.inf
    with pytest.raises(ValueError):
        g.normalized_residual(1.0, 0.0, 1.0)


# --------------------------------------------------------------------------- class G
def test_inv01_conservation_threshold_is_relative():
    ok = g.inv01_conservation(1000.0, 1100.0, 150.0, 50.0)  # +100 = 150 - 50
    assert not ok["red"] and ok["r"] == 0.0
    small = g.inv01_conservation(1000.0, 1000.0 + 5e-7, 0.0, 0.0)  # 5e-10 relative -> r = 0.5
    assert small["r"] == pytest.approx(0.5, rel=1e-6) and not small["red"]
    big = g.inv01_conservation(1000.0, 1000.0 + 5e-6, 0.0, 0.0)  # 5e-9 relative -> r = 5
    assert big["red"] and big["r"] == pytest.approx(5.0, rel=1e-6) and big["code"] == "E-VAL-001"
    assert g.inv01_conservation(1.0, float("nan"), 0.0, 0.0)["r"] == math.inf


def test_inv01_island_power_balance():
    ok = g.inv01_island_power({"A": 0.0, "B": 5e-10})
    assert not ok["red"]
    bad = g.inv01_island_power({"A": 0.0, "B": 3e-9, "C": -1e-6})
    assert bad["red"] and bad["offenders"][0][0] == "C"  # largest offender first


def test_inv02_cfl_hard_and_design_limits():
    assert not g.inv02_cfl([0.9], [0.5])["red"] and g.inv02_cfl([0.9], [0.5])["within_design"]
    edge = g.inv02_cfl([0.95], [0.1])
    assert not edge["red"] and not edge["within_design"]  # between design 0.9 and hard 1.0: green but flagged
    bad = g.inv02_cfl([1.112], [0.2])
    assert bad["red"] and bad["r"] == pytest.approx(1.112) and bad["code"] == "E-VAL-002"
    assert g.inv02_cfl([1.0], [1.0])["r"] == pytest.approx(1.0) and not g.inv02_cfl([1.0], [1.0])["red"]
    assert g.inv02_cfl([0.6], [0.6], cfl_max=0.5)["red"]
    for args in (([], []), ([0.5], [0.5, 0.5])):
        with pytest.raises(ValueError):
            g.inv02_cfl(*args)
    with pytest.raises(ValueError):
        g.inv02_cfl([0.5], [0.5], cfl_max=1.5)


def test_inv03_component_budgets_and_total():
    ok = g.inv03_error_bounds({"HYD": 0.9, "TRF": 1.2, "PWR": 0.4, "POP": 0.8, "COUPLING": 0.5},
                              modes={c: "offline" for c in ("HYD", "TRF", "PWR", "POP", "COUPLING")})
    assert ok["total_pct"] == pytest.approx(3.8) and not ok["red"] and ok["claim_allowed"]
    over_component = g.inv03_error_bounds({"HYD": 1.2, "TRF": 0.1})  # 1.2 % > 1.0 %
    assert over_component["red"] and over_component["offenders"][0][0] == "HYD"
    # every component inside its own budget (1.0 + 1.5 + 0.5 + 1.0 + 1.0 = 5.0) but a hair over in total
    each = {"HYD": 1.0, "TRF": 1.5, "PWR": 0.5, "POP": 1.0, "COUPLING": 1.0}
    assert not g.inv03_error_bounds(each)["red"]
    tot = g.inv03_error_bounds({"HYD": 1.0, "TRF": 1.5, "PWR": 0.5, "POP": 1.0, "COUPLING": 1.0}, eps_total_pct=4.0)
    assert tot["red"] and tot["offenders"][0][0] == "TOTAL"
    with pytest.raises(ValueError):
        g.inv03_error_bounds({"XYZ": 1.0})
    with pytest.raises(ValueError):
        g.inv03_error_bounds({"HYD": -0.1})


def test_inv03_proxies_never_license_the_claim_error_below_5_percent():
    r = g.inv03_error_bounds({"HYD": 0.5, "TRF": 0.5}, modes={"HYD": "offline", "TRF": "proxy"})
    assert not r["red"] and not r["claim_allowed"] and r["proxy_only"] == ["TRF"]
    assert not g.inv03_error_bounds({"HYD": 0.5})["claim_allowed"]  # no mode given = proxy


def test_inv04_causality_clauses():
    events = [(0.0, 1, 0), (0.0, 1, 1), (0.0, 2, 0), (60.0, 0, 0)]
    assert not g.inv04_causality(events, clock_at_emission=[0, 0, 0, 0], staged_reads=[(3, 1), (5, 3.5)],
                                 feedback_lags=[1, 1], t_prev=60.0, t_next=120.0, dt=60.0)["red"]
    swapped = g.inv04_causality([(0.0, 1, 1), (0.0, 1, 0)])
    assert swapped["red"] and swapped["violations"][0][0] == "(i) order"
    dup = g.inv04_causality([(1.0, 1, 0), (1.0, 1, 0)])  # equal keys are not strictly increasing
    assert dup["red"]
    past = g.inv04_causality([(5.0, 0, 0)], clock_at_emission=[10.0])  # F8
    assert past["red"] and past["violations"][0][0] == "(ii) past event"
    assert g.inv04_causality([(10.0, 0, 0)], clock_at_emission=[10.0])["red"] is False
    assert g.inv04_causality([], staged_reads=[(3, 3)])["violations"][0][0] == "(iii) staged read"
    assert g.inv04_causality([], staged_reads=[(3, 4)])["red"]
    assert g.inv04_causality([], feedback_lags=[0])["red"] and g.inv04_causality([], feedback_lags=[2])["red"]
    assert g.inv04_causality([], t_prev=0.0, t_next=61.0, dt=60.0)["red"]
    with pytest.raises(ValueError):
        g.inv04_causality([(0, 0, 0)], clock_at_emission=[0, 1])


# --------------------------------------------------------------------------- INV-05
def test_inv05_document_example_is_level_1():
    r = g.degrade_level([5.2, 5.8, 6.4, 6.9, 7.3])
    assert r["median_s"] == 6.4 and r["max_s"] == 7.3 and r["level"] == 1 and r["red"]
    assert r["r"] == pytest.approx(6.4 / 6.0, rel=1e-12)  # dominant ratio: median / budget (spike ratio 7.3/18 < 1)
    assert r["rollback_applicable"] is False  # R1 does not help a compute budget


def test_inv05_green_spike_and_memory_levels():
    assert g.degrade_level([5.0, 5.5, 5.9, 5.0, 4.0])["level"] == 0
    assert g.degrade_level([1.0, 1.0, 1.0, 1.0, 18.5])["level"] == 1  # median fine, one step > 3 * 6 s
    assert g.degrade_level([1.0, 1.0, 1.0, 1.0, 18.0])["level"] == 0  # exactly kappa * budget is allowed
    assert g.degrade_level([1.0], rss_bytes=5 * 1024**3)["level"] == 4
    assert g.degrade_level([1.0], disk_exhausted=True)["level"] == 4
    assert g.degrade_level([1.0], rss_bytes=4 * 1024**3)["level"] == 0
    even = g.degrade_level([5.0, 7.0])  # median of 2 samples = 6.0 -> not above the budget
    assert even["median_s"] == 6.0 and even["level"] == 0
    with pytest.raises(ValueError):
        g.degrade_level([])
    with pytest.raises(ValueError):
        g.degrade_level([1.0], t_budget_s=0.0)


def test_degrade_ladder_escalates_one_level_per_ten_steps_and_never_recovers():
    lad = g.DegradeLadder()
    levels = [lad.update(7.0) for _ in range(1 + 10 + 10 + 5)]
    assert levels[0] == 1  # first exceedance
    assert levels[9] == 1 and levels[10] == 2  # still over budget after 10 further steps -> level 2
    assert levels[19] == 2 and levels[20] == 3  # 10 more -> paused (waits for the user, never changes the model)
    assert levels[-1] == 3 and lad.degraded
    for _ in range(10):  # compute recovers: the ladder does not walk back (results already changed)
        lad.update(1.0)
    assert lad.level == 3 and lad.degraded
    mem = g.DegradeLadder()
    mem.update(1.0)
    assert mem.update(1.0, rss_bytes=9 * 1024**3) == 4


def test_degrade_ladder_recovery_before_patience_resets_the_counter():
    lad = g.DegradeLadder(patience_steps=4)
    for t in (7.0, 7.0, 1.0, 1.0):  # raise to 1, one more slow step, then two fast steps: med5 = 4.0 <= budget
        lad.update(t)
    assert lad.level == 1
    for t in (7.0, 7.0, 7.0):  # three over-budget steps since the reset: 3 < 4, no escalation
        lad.update(t)
    assert lad.level == 1
    lad.update(7.0)  # the fourth consecutive over-budget step
    assert lad.level == 2 and lad.degraded


# --------------------------------------------------------------------------- class D
def test_inv06_density_is_relative_to_capacity_and_origin_queues_are_unbounded():
    ok = g.inv06_density([0.0, 9.0, 18.0], [18.0, 18.0, 18.0], origin_queues=[0.0, 1e9])
    assert not ok["red"]
    over = g.inv06_density([0.0, 18.0 + 1e-6], [18.0, 18.0])
    assert over["red"] and over["offenders"][0][0] == ("cell", 1)
    negative = g.inv06_density([-1e-6], [18.0])
    assert negative["red"]
    assert g.inv06_density([1.0], [18.0], origin_queues=[-1e-3])["red"]
    assert g.inv06_density([float("nan")], [18.0])["r"] == math.inf
    with pytest.raises(ValueError):
        g.inv06_density([1.0], [1.0, 2.0])


def test_inv07_link_and_node_flux_bounds():
    ok = g.inv07_flux([0.3, 0.5], [0.4, 0.6], [0.5, 0.5], [0.6, 0.6], node_inflow=[0.8], node_receiving=[1.0])
    assert not ok["red"]
    assert g.inv07_flux([0.7], [0.7], [0.9], [0.6])["red"]  # S above Q dt
    assert g.inv07_flux([0.45], [0.4], [0.5], [0.6])["red"]  # y above min(S, R)
    assert g.inv07_flux([-0.1], [0.4], [0.5], [0.6])["red"]
    node = g.inv07_flux([0.1], [0.1], [0.1], [0.6], node_inflow=[1.2], node_receiving=[1.0])
    assert node["red"] and node["offenders"][0][0] == ("node", 0)
    with pytest.raises(ValueError):
        g.inv07_flux([0.1], [0.1], [0.1], [0.6, 0.6])


def test_inv08_water_volume_with_pumps_and_boundary_outflow():
    ok = g.inv08_water_volume(1000.0, 1180.0, 250.0, 50.0, 20.0)  # +180 = 250 - 50 - 20
    assert not ok["red"]
    assert g.inv08_water_volume(1000.0, 1200.0, 250.0, 50.0, 20.0)["red"]  # pumps counted as inflow
    assert g.inv08_water_volume(0.0, 0.0, 0.0, 0.0, 0.0)["r"] == 0.0


def test_inv09_finite_nonneg_bounds_and_reported_clipping():
    assert not g.inv09_finite_nonneg({"h": [0.0, 1.0], "soc": [0.2, 0.9]}, nonnegative=["h"],
                                     bounded={"soc": (0.1, 0.95)})["red"]
    assert g.inv09_finite_nonneg({"h": [1.0, float("nan")]})["r"] == math.inf  # zero tolerance for NaN
    assert g.inv09_finite_nonneg({"h": [1.0, float("inf")]})["red"]
    tiny = g.inv09_finite_nonneg({"h": [-1e-14, 1.0]}, nonnegative=["h"])  # within tol_neg * scale
    assert not tiny["red"]
    real = g.inv09_finite_nonneg({"h": [-1e-6, 1.0]}, nonnegative=["h"])
    assert real["red"] and real["offenders"][0][0] == "h"
    assert g.inv09_finite_nonneg({"soc": [0.05]}, bounded={"soc": (0.1, 0.95)})["red"]
    assert g.inv09_finite_nonneg({"h": [1.0]}, nonnegative=["h"], clipped_amounts={"h": 0.0})["red"] is False
    clipped = g.inv09_finite_nonneg({"h": [0.0, 1.0]}, nonnegative=["h"], clipped_amounts={"h": 3.2})
    assert clipped["red"] and clipped["offenders"][0][0] == "clip:h"  # a silent repair is a violation by itself


def test_inv10_units_label_dimension_and_scale():
    dictionary = {"vf": "m/s", "length": "m", "demand": "PCU/h", "ratio": "1"}
    assert not g.inv10_units({"vf": "m/s", "length": "m"}, dictionary)["red"]
    r = g.inv10_units({"vf": "km/h", "length": "km", "demand": "PCU/s", "ratio": "%"}, dictionary)
    kinds = {v[0]: v[1] for v in r["violations"]}
    assert r["red"] and kinds["vf"] == "scale_mismatch" and kinds["length"] == "scale_mismatch"
    assert kinds["demand"] == "scale_mismatch" and kinds["ratio"] == "scale_mismatch"
    dim = g.inv10_units({"vf": "m"}, dictionary)
    assert dim["violations"][0][1] == "dimension_mismatch"
    assert g.inv10_units({"mystery": "m"}, dictionary)["violations"][0][1] == "missing_in_dictionary"
    assert g.inv10_units({"vf": "furlong/fortnight"}, dictionary)["violations"][0][1] == "label_mismatch"
    assert g.inv10_units({"vf": "m/s"}, {"vf": "m/s"})["r"] == 0.0


def test_inv11_passenger_conservation():
    assert not g.inv11_passengers([100.0, 50.0], [400.0, 250.0], 1200.0, 2000.0)["red"]
    dbl = g.inv11_passengers([100.0, 50.0], [400.0, 250.0], 1200.0, 1900.0)  # F10: 100 boarded but still on platform
    assert dbl["red"] and dbl["residual"] == pytest.approx(100.0)
    assert g.inv11_passengers([], [], 0.0, 0.0)["r"] == 0.0


def test_inv12_assignment_od_sum_nodes_and_nonnegativity():
    demands = {"1-2": 100.0, "1-3": 40.0}
    assert not g.inv12_assignment(demands, {"1-2": [60.0, 40.0], "1-3": [40.0]},
                                  node_balances=[("origin 1", 140.0, 140.0), ("node 2", 0.0, 0.0)])["red"]
    pruned = g.inv12_assignment(demands, {"1-2": [60.0, 30.0], "1-3": [40.0]})  # F11: a pruned path loses 10
    assert pruned["red"] and pruned["offenders"][0][0] == ("(a) sum", "1-2")
    neg = g.inv12_assignment({"w": 10.0}, {"w": [12.0, -2.0]})  # sums right, negative flow
    assert neg["red"] and neg["offenders"][0][0] == ("(c) nonneg", "w")
    assert g.inv12_assignment({"w": 10.0}, {"w": [5.0]}, node_balances=[("n", 1.0, 0.0)])["red"]


# --------------------------------------------------------------------------- class S
def test_hash_chain_is_deterministic_order_sensitive_and_rejects_sets():
    states = [{"t": 0, "n": [1.0, 2.0]}, {"t": 1, "n": [1.5, 2.5]}, {"t": 2, "n": [2.0, 3.0]}]
    a, b = g.hash_chain(states), g.hash_chain([dict(reversed(list(s.items()))) for s in states])
    assert a == b and len(set(a)) == 3 and all(len(h) == 64 for h in a)  # key order is canonicalised
    assert g.hash_chain(states, seed="x") != a
    with pytest.raises(TypeError):
        g.hash_chain([{"ids": {3, 1, 2}}])  # F6 at the source: sets have no canonical form
    with pytest.raises(ValueError):
        g.hash_chain([{"v": float("nan")}])


def test_inv13_bit_exact_first_divergent_step_and_cross_platform_kpis():
    s = [{"k": i, "x": 0.1 * i} for i in range(5)]
    assert not g.inv13_determinism(g.hash_chain(s), g.hash_chain(s))["red"]
    s2 = [dict(v) for v in s]
    s2[3]["x"] += 1e-15  # F6-like silent difference from step 3 on
    bad = g.inv13_determinism(g.hash_chain(s), g.hash_chain(s2))
    assert bad["red"] and ("first_divergent_step", 3) in bad["violations"]
    assert g.inv13_determinism(g.hash_chain(s), g.hash_chain(s[:3]))["red"]
    ok = g.inv13_determinism([], [], rtol_cross_platform=1e-9, kpi_a={"tts": 1000.0}, kpi_b={"tts": 1000.0 + 5e-7})
    assert not ok["red"] and ok["mode"] == "cross_platform_kpi"
    off = g.inv13_determinism([], [], rtol_cross_platform=1e-9, kpi_a={"tts": 1000.0}, kpi_b={"tts": 1000.1})
    assert off["red"]
    assert g.inv13_determinism([], [], rtol_cross_platform=1e-9, kpi_a={"a": 1.0}, kpi_b={})["red"]


def test_inv14_single_writer():
    owners = {"edge.status": "MOD-NET", "n": "MOD-TRF", "h": "MOD-HYD"}
    assert not g.inv14_single_writer([("MOD-NET", "edge.status"), ("MOD-TRF", "n")], owners)["red"]
    foreign = g.inv14_single_writer([("MOD-IMP", "edge.status"), ("MOD-NET", "edge.status")], owners)  # F7
    assert foreign["red"] and foreign["violations"][0][:2] == ("edge.status", "foreign_writer")
    assert foreign["violations"][0][3] == ["MOD-IMP"]
    unreg = g.inv14_single_writer([("MOD-X", "new_field")], owners)
    assert unreg["violations"][0][1] == "not_in_ownership_ledger"
    assert g.inv14_single_writer([("MOD-HYD", "n")], owners)["red"]  # one writer, but not the owner


# --------------------------------------------------------------------------- sector pack
def test_hazen_williams_headloss_independent_implementation():
    h = g.hazen_williams_headloss(0.080, 800.0, 0.30, 130.0)
    assert h == pytest.approx(3.398, abs=2e-3)
    assert g.hazen_williams_headloss(-0.080, 800.0, 0.30, 130.0) == pytest.approx(-h)
    assert g.hazen_williams_headloss(0.0, 800.0, 0.30, 130.0) == 0.0
    assert g.hazen_williams_headloss(0.16, 800.0, 0.30, 130.0) == pytest.approx(h * 2**1.852)
    with pytest.raises(ValueError):
        g.hazen_williams_headloss(0.1, 800.0, 0.0, 130.0)


def test_inv15_continuity_and_head_consistency():
    ok = g.inv15_hydraulics(node_continuity=[("N1", 0.080, 0.080, 0.0)], edge_heads=[("E1", 41.0, 37.6, 0.08, 3.4)],
                            q_req_total=0.08)
    assert not ok["red"]
    leak = g.inv15_hydraulics(node_continuity=[("N1", 0.08001, 0.080, 0.0)], q_req_total=0.08)  # 1e-5 m3/s too much
    assert leak["red"] and leak["r_continuity"] == pytest.approx(1e-5 / 1e-6, rel=1e-6) and leak["code"] == "E-VAL-001"
    head = g.inv15_hydraulics(edge_heads=[("E1", 41.0, 37.6, 0.08, 3.5)])  # 0.1 m off, tol_H = 1e-4 m
    assert head["red"] and head["r_head"] == pytest.approx(1e3, rel=1e-6) and head["code"] == "E-VAL-002"
    assert g.inv15_hydraulics()["r"] == 0.0


def test_inv16_stock_balance_and_bounds():
    ok = g.inv16_stock(600.0, 600.0 + 300.0 * (0.010 - 0.004 - 0.002), 0.010, 0.004, 0.002, 300.0, 1200.0)
    assert not ok["red"]
    over = g.inv16_stock(1190.0, 1210.0, 0.1, 0.0, 0.0, 300.0, 1200.0)  # balance wrong *and* above S_max
    assert over["red"] and over["r_bounds"] > 1.0
    below = g.inv16_stock(10.0, -1.0, 0.0, 11.0 / 300.0, 0.0, 300.0, 1200.0)  # balance exact (-11), but S < 0
    assert below["r_balance"] < 1e-6 and below["red"] and below["code"] == "E-VAL-002"
    for kwargs in ({"loss": -1.0}, {"dt_s": 0.0}, {"s_max": 0.0}):
        args = dict(s_before=1.0, s_after=1.0, f_in=0.0, f_out=0.0, loss=0.0, dt_s=1.0, s_max=2.0)
        args.update(kwargs)
        with pytest.raises(ValueError):
            g.inv16_stock(**args)


def test_inv17_compartments_system_balance_and_evacuation():
    ok = g.inv17_compartments([("cell1", 1000.0, 1000.0), ("cell2", 500.0, 500.0)], total_change=12.0,
                              births_plus_migration=2.0, dt_s=6.0,
                              evacuation={"origin": 4000.0, "transit": 3000.0, "shelter": 2000.0, "safe": 1000.0,
                                          "ordered": 10000.0})
    assert not ok["red"]
    assert g.inv17_compartments([("cell1", 999.0, 1000.0)])["red"]  # (a)
    assert g.inv17_compartments([], total_change=13.0, births_plus_migration=2.0, dt_s=6.0)["red"]  # (b)
    assert g.inv17_compartments(evacuation={"origin": 1.0, "transit": 1.0, "shelter": 1.0, "safe": 1.0,
                                            "ordered": 5.0})["red"]  # (c)


def test_lognormal_fragility_and_inv18_monotone_damage():
    d = [g.lognormal_fragility(x, 35.0, 0.30) for x in (20, 30, 40, 30, 20)]
    assert d == pytest.approx([0.031, 0.304, 0.672, 0.304, 0.031], abs=6e-4)
    assert g.lognormal_fragility(35.0, 35.0, 0.3) == pytest.approx(0.5)
    assert g.lognormal_fragility(0.0, 35.0, 0.3) == 0.0
    ok = g.inv18_service_damage([0.0, 0.5, 1.0], [0.1, 0.2], [0.1, 0.4])
    assert not ok["red"]
    assert g.inv18_service_damage([1.0 + 1e-6], [0.0], [0.0])["red"]
    assert g.inv18_service_damage([-1e-6], [0.0], [0.0])["red"]
    assert g.inv18_service_damage([float("nan")], [0.0], [0.0])["red"]
    healing = g.inv18_service_damage([0.5], [0.8], [0.7])
    assert healing["red"] and healing["max_decrease"] == pytest.approx(0.1)
    assert not g.inv18_service_damage([0.5], [0.8], [0.7], repairs=[0])["red"]  # explicit repair event
    with pytest.raises(ValueError):
        g.inv18_service_damage([0.5], [0.8], [0.7, 0.6])


_A_STAR = [[0.0, 0.2, 0.1], [0.3, 0.0, 0.2], [0.1, 0.1, 0.0]]


def test_inv19_document_table():
    base = g.inv19_io_stability(_A_STAR)
    assert base["rho"] == pytest.approx(0.33318, abs=5e-6) and not base["red"] and base["starts_run"]
    assert base["amplification_inf_norm"] == pytest.approx(1.7054, abs=5e-5)
    assert base["amplification_inf_norm"] >= base["amplification_lower_bound"] >= 1.0
    assert base["amplification_inf_norm"] <= 1.0 / (1.0 - 0.5)  # ||A*||_inf = 0.5 -> bound 2.0000 >= 1.7054
    k = 0.95 / base["rho"]
    edge = g.inv19_io_stability((np.array(_A_STAR) * k).tolist())
    assert edge["rho"] == pytest.approx(0.95, abs=1e-9) and not edge["red"]  # design boundary is green
    assert edge["amplification_inf_norm"] == pytest.approx(25.943, abs=3e-3)
    assert edge["amplification_lower_bound"] == pytest.approx(20.0, abs=2e-3)
    row_sum_11 = g.inv19_io_stability([[0, 0.6, 0.5], [0.7, 0, 0.4], [0.6, 0.5, 0]])
    assert row_sum_11["rho"] == pytest.approx(1.1, abs=1e-9) and row_sum_11["red"] and not row_sum_11["starts_run"]
    assert "amplification_inf_norm" not in row_sum_11  # no non-negative inverse exists
    half = g.inv19_io_stability([[0 if i == j else 0.5 for j in range(3)] for i in range(3)])
    assert half["rho"] == pytest.approx(1.0, abs=1e-12) and half["red"] and half["code"] == "E-SIM-010"


def test_inv19_validation_negative_entries_and_operating_levels():
    assert g.inv19_io_stability([[0.0, -0.1], [0.1, 0.0]])["red"]  # A* >= 0 is required
    assert g.inv19_io_stability(_A_STAR, q=[0.0, 0.5, 1.0])["red"] is False
    q = g.inv19_io_stability(_A_STAR, q=[0.5, 1.2, 1.0])
    assert q["red"] and q["code"] == "E-VAL-002" and q["starts_run"] is False
    with pytest.raises(ValueError):
        g.inv19_io_stability([])
    with pytest.raises(ValueError):
        g.inv19_io_stability([[0.0, 0.1]])
    with pytest.raises(ValueError):
        g.inv19_io_stability(_A_STAR, rho_max=1.0)
    with pytest.raises(ValueError):
        g.inv19_io_stability([[0.0] * 65 for _ in range(65)])
    with pytest.raises(ValueError):
        g.leontief_amplification([[1.0]])


_SLOTS = {"PWR": 5.0, "WTR": 5.3, "TEL": 5.6, "HLT": 14.3}
_EDGES = [("PWR", "WTR", 0), ("PWR", "TEL", 0), ("TEL", "PWR", 0), ("WTR", "HLT", 0), ("PWR", "HLT", 0),
          ("TEL", "HLT", 0)]


def test_inv20_document_cases():
    red = g.inv20_same_step_graph(_SLOTS, _EDGES)
    assert red["red"] and red["order"] == [] and red["remaining"] == ["HLT", "PWR", "TEL", "WTR"]  # all four left over
    assert red["back_edges"] == [("TEL", "PWR")] and red["sccs"] == [["PWR", "TEL"]] and not red["starts_run"]
    labelled = [(u, v, 1 if (u, v) == ("TEL", "PWR") else lag) for u, v, lag in _EDGES]
    green = g.inv20_same_step_graph(_SLOTS, labelled)
    assert not green["red"] and green["order"] == ["PWR", "WTR", "TEL", "HLT"]  # same as the slot order
    assert green["remaining"] == [] and green["back_edges"] == [] and green["starts_run"]


def test_inv20_back_edge_without_cycle_is_still_red_and_validation():
    r = g.inv20_same_step_graph({"A": 2.0, "B": 1.0}, [("A", "B", 0)])  # reads a later module's staged value
    assert r["red"] and r["back_edges"] == [("A", "B")] and r["remaining"] == [] and r["sccs"] == []
    assert not g.inv20_same_step_graph({"A": 2.0, "B": 1.0}, [("A", "B", 1)])["red"]
    assert g.inv20_same_step_graph({"A": 1.0}, [("A", "A", 0)])["sccs"] == [["A"]]  # self-dependency is a cycle
    with pytest.raises(ValueError):
        g.inv20_same_step_graph({"A": 1.0}, [("A", "Z", 0)])
    with pytest.raises(ValueError):
        g.inv20_same_step_graph({"A": 1.0, "B": 2.0}, [("A", "B", 2)])


def test_strongly_connected_components_known_graph():
    nodes = list("ABCDEFGH")
    edges = [("A", "B"), ("B", "C"), ("C", "A"), ("C", "D"), ("D", "E"), ("E", "F"), ("F", "D"), ("G", "H")]
    assert g.strongly_connected_components(nodes, edges) == [["A", "B", "C"], ["D", "E", "F"], ["G"], ["H"]]
    assert g.strongly_connected_components(["X"], []) == [["X"]]


# --------------------------------------------------------------------------- the gate and EVT-VAL-01
def _rec(inv, r, **kw):
    return {"inv": inv, "r": r, "red": r > 1.0, "code": kw.pop("code", None), **kw}


def test_gate_accept_iff_all_r_at_most_one():
    ok = g.evaluate_gate([_rec("INV-01", 0.2), _rec("INV-02", 1.0), _rec("INV-06", 0.0)], step=7)
    assert ok["accept"] and ok["event"] is None and ok["red"] == [] and ok["max_r"] == 1.0
    assert list(ok["r_vector"]) == ["INV-01", "INV-02", "INV-06"]  # DAT-VAL-01 in INV order
    rej = g.evaluate_gate([_rec("INV-01", 4.1e8, code="E-VAL-001"), _rec("INV-02", 1.2, code="E-VAL-002")], step=9)
    assert not rej["accept"] and rej["dominant"] == "INV-01" and rej["red"] == ["INV-01", "INV-02"]
    ev = rej["event"]
    assert ev["event"] == "EVT-VAL-01" and ev["step"] == 9 and ev["inv"] == "INV-01" and ev["code"] == "E-VAL-001"
    assert ev["offender_module"] == "MOD-TRF" and ev["r1_action"] == "halve dt_c (m <- 2m)" and ev["refinable"]
    assert not rej["fatal"]


def test_gate_infinite_residual_dominates_and_logic_faults_are_not_refinable():
    rej = g.evaluate_gate([_rec("INV-09", math.inf, code="E-VAL-002"), _rec("INV-01", 5.0)])
    assert rej["dominant"] == "INV-09" and rej["max_r"] == math.inf and rej["event"]["refinable"]
    fatal = g.evaluate_gate([_rec("INV-14", math.inf, code="E-SIM-010"), _rec("INV-01", 5.0)])
    assert fatal["fatal"] and fatal["dominant"] == "INV-14" and not fatal["event"]["refinable"]
    book = g.evaluate_gate([_rec("INV-16", 5e5, code="E-VAL-001")])  # bookkeeping fault: no refinement exists
    assert not book["accept"] and book["event"]["r1_action"] is None and not book["event"]["refinable"]


def test_gate_event_lists_at_most_k_largest_offenders_in_deterministic_order():
    pairs = [(("cell", i), 2.0 + i) for i in range(30)]
    r, top = g._worst(pairs)
    assert r == 31.0 and len(top) == 20 and top[0][0] == ("cell", 29) and top[-1][0] == ("cell", 10)
    tie = g._worst([(("a", 1), 3.0), (("a", 0), 3.0), (("a", 2), 0.5)])[1]
    assert [k for k, _ in tie] == [("a", 0), ("a", 1)]  # ties broken by key, never by insertion order
    rec = g.inv06_density([-1.0] * 30, [1.0] * 30)
    rej = g.evaluate_gate([rec])
    assert len(rej["event"]["offenders"]) == 20


# --------------------------------------------------------------------------- drift monitor
def test_ewma_drift_document_example():
    mon = g.DriftMonitor()
    first, ewma14 = None, None
    for j in range(1, 40):
        out = mon.update(0.05 * j)  # rho_j = 0.05 j: a slow, monotone loss of margin
        if j == 14:
            ewma14 = out["ewma"]
        if out["drift"] and first is None:
            first = j
    assert first == 14 and ewma14 == pytest.approx(0.5088, abs=5e-5)


def test_ewma_needs_a_full_window_and_respects_the_threshold():
    mon = g.DriftMonitor(window=10)
    for _ in range(9):
        assert not mon.update(0.9)["drift"]  # EWMA is already high, but fewer than W steps have passed
    assert mon.ewma > mon.theta and mon.update(0.9)["drift"]  # the 10th step completes the window
    calm = g.DriftMonitor()
    assert not any(calm.update(0.1)["drift"] for _ in range(50))
    calm.reset()
    assert calm.ewma == 0.0 and calm.steps == 0
    with pytest.raises(ValueError):
        calm.update(float("inf"))  # a red step is rejected before it can enter the EWMA
    with pytest.raises(ValueError):
        g.DriftMonitor(lam=0.0)


def test_ewma_recursion_is_exact():
    mon, e = g.DriftMonitor(lam=0.2), 0.0
    for r in (0.3, 0.9, 0.0, 0.5):
        e = 0.2 * r + 0.8 * e
        assert mon.update(r)["ewma"] == pytest.approx(e, rel=1e-15)


# --------------------------------------------------------------------------- fault-injection matrix, §13.5 (F1-F11)
def test_convoy_reference_case_is_green_and_free_travel_is_41_7_cells():
    run = _run_convoy(5.0, 60)
    assert run["cfl"] == pytest.approx(0.695) and run["lo"] >= 0.0 and run["hi"] <= 0.030 + 1e-12
    assert abs(run["rel"]) < 1e-14
    assert _red(_convoy_gate(run)) == set()
    assert VF * 300.0 / DX == pytest.approx(41.7)


def test_F1_leaky_interfaces_only_inv01_red():
    run = _run_convoy(5.0, 60, loss=0.001)
    assert run["rel"] == pytest.approx(-4.09e-2, abs=1e-4)  # doc: -4.09e-2 after 60 steps
    gate = _convoy_gate(run)
    assert _red(gate) == {"INV-01"}  # INV-02, 06, 07, 09 stay green
    assert gate["INV-01"]["r"] == pytest.approx(4.09e-2 / 1e-9, rel=3e-3)


def test_F2_clipping_negative_density_hides_the_fault_from_inv06_and_inv09():
    run = _run_convoy(8.0, 38, clip=True)
    assert run["lo"] == 0.0 and run["rel"] == pytest.approx(0.4255, abs=1e-4)  # doc: mass +42.55 %
    gate = _convoy_gate(run)
    assert _red(gate) == {"INV-01", "INV-02"}  # INV-06 and INV-09 are green *because* of the clip
    # ... which is why a module that reports its repairs is red in INV-09 (no clip allowed):
    reported = g.inv09_finite_nonneg({"rho": run["rho"]}, nonnegative=["rho"], clipped_amounts={"rho": 1.0})
    assert reported["red"]


def test_F3_cfl_violation_conserves_mass_but_breaks_stability_invariants():
    run = lwr.godunov_run(FD, CONVOY, DX, 8.0, 38, enforce_cfl=False)
    assert run["cfl"] == pytest.approx(1.112)
    assert run["rho_min"] * 1000 == pytest.approx(-1664.5, abs=0.1) and run["rho_max"] * 1000 == pytest.approx(211.7, abs=0.1)
    m0 = math.fsum(CONVOY) * DX
    shaped = {"rho": run["rho"], "m0": m0, "m1": run["mass_pcu"], "lo": run["rho_min"], "hi": run["rho_max"],
              "cfl": run["cfl"]}
    gate = _convoy_gate(shaped)
    assert abs(shaped["m1"] - m0) / m0 < 1e-14  # doc: residual -7e-16 (round-off level)
    assert "INV-01" not in _red(gate) and {"INV-02", "INV-06", "INV-09"} <= _red(gate)


def test_F4_self_consistent_unit_error_is_caught_only_by_inv10():
    # vf = 50 km/h read as 50 m/s, dt = 0.9 dx / vf -> CFL still 0.90, but 1 km takes 20 s instead of 72 s
    vf_wrong, dx = 50.0, 100.0
    dt = 0.9 * dx / vf_wrong
    cfl = vf_wrong * dt / dx
    assert cfl == pytest.approx(0.90) and 1000.0 / vf_wrong == 20.0 and 1000.0 / (50.0 / 3.6) == pytest.approx(72.0)
    results = {
        "INV-01": g.inv01_conservation(100.0, 100.0, 0.0, 0.0),
        "INV-02": g.inv02_cfl([cfl], [cfl]),
        "INV-06": g.inv06_density([0.0, 5.0], [18.0, 18.0]),
        "INV-07": g.inv07_flux([0.1], [0.1], [0.2], [0.5]),
        "INV-09": g.inv09_finite_nonneg({"n": [0.0, 5.0]}, nonnegative=["n"]),
        "INV-10": g.inv10_units({"vf": "km/h"}, {"vf": "m/s"}),  # the label says km/h, the model reads m/s
    }
    assert _red(results) == {"INV-10"}
    assert results["INV-10"]["violations"][0][1] == "scale_mismatch" and results["INV-10"]["code"] == "E-SIM-010"


def test_F5_nan_propagation_is_rooted_in_inv09_and_does_not_touch_the_logic_invariants():
    n = [1.0, float("nan"), 2.0]
    results = {
        "INV-01": g.inv01_conservation(3.0, math.fsum(n), 0.0, 0.0),
        "INV-02": g.inv02_cfl([float("nan")], [0.5]),
        "INV-06": g.inv06_density(n, [18.0] * 3),
        "INV-07": g.inv07_flux([float("nan")], [0.1], [0.2], [0.5]),
        "INV-09": g.inv09_finite_nonneg({"n": n}, nonnegative=["n"]),
        "INV-10": g.inv10_units({"n": "PCU"}, {"n": "PCU"}),
        "INV-13": g.inv13_determinism(["a"], ["a"]),
        "INV-14": g.inv14_single_writer([("MOD-TRF", "n")], {"n": "MOD-TRF"}),
    }
    assert _red(results) == {"INV-01", "INV-02", "INV-06", "INV-07", "INV-09"}
    assert all(results[k]["r"] == math.inf for k in ("INV-01", "INV-02", "INV-06", "INV-07", "INV-09"))
    gate = g.evaluate_gate(results.values())
    assert not gate["accept"] and gate["max_r"] == math.inf


def test_F6_set_iteration_is_invisible_to_single_run_invariants_but_inv13_flags_it():
    ids = ["e3", "e1", "e2"]
    run_a = g.hash_chain([{"order": sorted(ids)}])
    run_b = g.hash_chain([{"order": ids}])  # a second process iterated in another order
    assert g.inv13_determinism(run_a, run_b)["red"]
    single = [g.inv01_conservation(10.0, 10.0, 0.0, 0.0), g.inv06_density([1.0, 2.0], [5.0, 5.0])]
    assert not any(r["red"] for r in single)  # every INV-01...12 is green on either run alone


def test_F7_foreign_writer_only_inv14():
    results = {"INV-01": g.inv01_conservation(1.0, 1.0, 0.0, 0.0), "INV-09": g.inv09_finite_nonneg({"s": [1.0]}),
               "INV-14": g.inv14_single_writer([("MOD-IMP", "edge.status")], {"edge.status": "MOD-NET"})}
    assert _red(results) == {"INV-14"} and g.evaluate_gate(results.values())["fatal"]
    assert results["INV-14"]["code"] == "E-SIM-010"


def test_F8_past_event_only_inv04():
    results = {"INV-04": g.inv04_causality([(55.0, 0, 0)], clock_at_emission=[60.0]),
               "INV-01": g.inv01_conservation(1.0, 1.0, 0.0, 0.0), "INV-02": g.inv02_cfl([0.5], [0.5]),
               "INV-03": g.inv03_error_bounds({"HYD": 0.5})}
    assert _red(results) == {"INV-04"}


def test_F9_water_volume_leak_is_invisible_to_the_vehicle_balance():
    leaky = g.inv08_water_volume(1000.0, 1100.0, 150.0, 0.0, 0.0)  # the update forgot to add 50 m3 to the receiving cell
    assert leaky["red"] and leaky["residual"] == pytest.approx(-50.0)
    veh = g.inv01_conservation(500.0, 500.0, 0.0, 0.0)  # INV-01 counts vehicles only
    assert _red({"INV-08": leaky, "INV-01": veh}) == {"INV-08"}
    assert not g.inv08_water_volume(1000.0, 1150.0, 150.0, 0.0, 0.0)["red"]


def test_F10_double_counted_boarding_only_inv11():
    ok = g.inv11_passengers([90.0], [410.0], 1500.0, 2000.0)
    bad = g.inv11_passengers([100.0], [410.0], 1500.0, 2000.0)  # 10 boarded but never removed from the platform
    assert not ok["red"] and bad["red"] and bad["residual"] == pytest.approx(10.0)
    assert not g.inv01_conservation(120.0, 120.0, 0.0, 0.0)["red"]


def test_F11_lost_od_bridge_only_inv12():
    bad = g.inv12_assignment({"w": 100.0}, {"w": [45.0, 40.0]})  # sum h = 85 < d = 100
    assert bad["red"] and bad["offenders"][0][0] == ("(a) sum", "w")
    assert bad["offenders"][0][1] == pytest.approx(15.0 / 1e-9 / 100.0)
    assert not g.inv01_conservation(300.0, 300.0, 0.0, 0.0)["red"]  # the CTM conserves whatever it receives


# --------------------------------------------------------------------------- fault-injection matrix, §13.8.6 (F12-F17)
def test_F12_tank_leak_only_inv16():
    s_max, dt, leak = 1200.0, 300.0, 0.002  # tank A_s = 200 m2, S_max = 1200 m3
    s0, f_in, f_out = 600.0, 0.010, 0.004
    s1_buggy = s0 + dt * (f_in - f_out)  # the leak flow is declared but not subtracted from the stock
    res = g.inv16_stock(s0, s1_buggy, f_in, f_out, leak, dt, s_max)
    assert res["residual"] == pytest.approx(0.6) and res["relative_residual"] == pytest.approx(5.0e-4)
    assert res["red"] and res["r"] == pytest.approx(5e5)  # doc: r = 5e5
    assert 288 * 0.6 == pytest.approx(172.8) and 288 * 0.6 / s_max == pytest.approx(0.144)  # 24 h of ghost water
    # INV-15(a) (steady continuity at the solve time) and INV-17 (people) cannot see it
    assert not g.inv15_hydraulics(node_continuity=[("T", 0.006, 0.006, 0.0)], q_req_total=0.006)["red"]
    assert not g.inv17_compartments([("c", 10.0, 10.0)])["red"]
    fixed = g.inv16_stock(s0, s0 + dt * (f_in - f_out - leak), f_in, f_out, leak, dt, s_max)
    assert not fixed["red"]


def test_F13_reversed_pump_is_caught_by_the_independent_head_law_only():
    h0, qd = 20.0, 0.080
    hp = lambda q: 40.0 - 3000.0 * q * q  # noqa: E731
    assert hp(qd) == pytest.approx(20.8)
    loss = g.hazen_williams_headloss(qd, 800.0, 0.30, 130.0)
    h_node = h0 + hp(qd) - loss
    assert h_node == pytest.approx(37.402, abs=2e-3)  # the correct solution: Q = 0.080, H2 = 37.40 m
    pressure_head_wrong = (h0 - hp(0.0)) - 10.0
    assert pressure_head_wrong == pytest.approx(-30.0)  # pump added as a loss at Q = 0 -> pressure -30 m -> xi = 0
    # exact continuity at Q = q_act = 0: INV-15(a) green; head across the pump edge: H_i - H_j - h_a(Q)
    h_j_buggy = h0 - hp(0.0)
    cont = g.inv15_hydraulics(node_continuity=[("D", 0.0, 0.0, 0.0)], q_req_total=0.080)
    assert not cont["red"]
    head = g.inv15_hydraulics(edge_heads=[("pump", h0, h_j_buggy, 0.0, -hp(0.0))], q_req_total=0.080)
    assert head["red"] and head["r_head"] == pytest.approx(80.0 / 1e-4)  # error 2 H_p(0) = 80 m
    right = g.inv15_hydraulics(edge_heads=[("pump", h0, h0 + hp(0.0), 0.0, -hp(0.0))])
    assert not right["red"]
    # nothing else notices: stock and service levels are internally consistent
    assert not g.inv16_stock(100.0, 100.0, 0.0, 0.0, 0.0, 300.0, 1200.0)["red"]


def test_F14_double_counted_evacuees_only_inv17c():
    buggy = {"origin": 3000.0, "transit": 4000.0, "shelter": 2500.0, "safe": 2000.0, "ordered": 10000.0}
    assert math.fsum(v for k, v in buggy.items() if k != "ordered") == 11500.0
    res = g.inv17_compartments(evacuation=buggy)
    assert res["red"] and res["r"] == pytest.approx(1.5e8)  # doc: 15 %, r = 1.5e8
    good = dict(buggy, transit=2500.0)  # the 1 500 who reached the shelter are removed from transit
    assert not g.inv17_compartments(evacuation=good)["red"]
    assert not g.inv01_conservation(100.0, 100.0, 0.0, 0.0)["red"]  # INV-01 counts vehicles only
    assert not g.inv11_passengers([0.0], [0.0], 0.0, 0.0)["red"]  # INV-11 counts metro passengers only


def test_F15_self_healing_damage_only_inv18():
    wind = [20.0, 30.0, 40.0, 30.0, 20.0]
    inst = [g.lognormal_fragility(w, 35.0, 0.30) for w in wind]  # damage recomputed from the instantaneous wind: bug
    assert inst == pytest.approx([0.031, 0.304, 0.672, 0.304, 0.031], abs=6e-4)
    right = []
    for v in inst:
        right.append(max(right[-1], v) if right else v)  # running maximum of the cumulative intensity
    assert right == pytest.approx([0.031, 0.304, 0.672, 0.672, 0.672], abs=6e-4)
    pairs = lambda series: [g.inv18_service_damage([1.0], [series[k]], [series[k + 1]]) for k in range(4)]  # noqa: E731
    assert not any(r["red"] for r in pairs(right))
    bug = pairs(inst)
    assert [r["red"] for r in bug] == [False, False, True, True]  # damage falls at the 4th and 5th sample
    assert bug[2]["max_decrease"] == pytest.approx(0.368, abs=1e-3)  # doc: drop of 0.368 at the 4th sample
    clamped = [min(1.0, max(0.0, v)) for v in inst]  # clamping d into [0, 1] hides nothing from INV-09 either
    assert not g.inv09_finite_nonneg({"d": clamped}, nonnegative=["d"], bounded={"d": (0.0, 1.0)})["red"]


def test_F16_percent_read_as_fraction_inv19_red_and_inv10_when_labelled():
    scaled = [[100.0 * v for v in row] for row in _A_STAR]
    res = g.inv19_io_stability(scaled)
    assert res["rho"] == pytest.approx(33.318, abs=5e-4) and res["red"] and not res["starts_run"]
    assert res["code"] == "E-SIM-010"
    lab = g.inv10_units({"A_star": "%"}, {"A_star": "1"})
    assert lab["red"] and lab["violations"][0][1] == "scale_mismatch"


def test_F17_missing_lag_label_only_inv20_and_inv04_still_holds():
    res = g.inv20_same_step_graph(_SLOTS, _EDGES)
    assert res["red"] and res["back_edges"] == [("TEL", "PWR")] and len(res["remaining"]) == 4
    assert not g.inv04_causality([(0.0, 5, 0), (0.0, 5.3, 0)], staged_reads=[(5.3, 5.0)], feedback_lags=[1])["red"]


# --------------------------------------------------------------------------- the whole gate over a clean convoy run
def test_gate_over_a_clean_run_accepts_and_over_f1_rejects_with_trf_offender():
    run = _run_convoy(5.0, 60)
    ok = g.evaluate_gate(_convoy_gate(run).values(), step=60)
    assert ok["accept"] and ok["max_r"] <= 1.0
    leaky = g.evaluate_gate(_convoy_gate(_run_convoy(5.0, 60, loss=0.001)).values(), step=60)
    assert not leaky["accept"] and leaky["dominant"] == "INV-01"
    assert leaky["event"]["offender_module"] == "MOD-TRF" and leaky["event"]["r"] > 1e7
