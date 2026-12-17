"""DOC-02 3.7.3: macro <-> micro flux matching, focus-zone budget, determinism (TST-UNIT-04 / TST-INV-01 on a focus-zone case)."""

from __future__ import annotations

import math
import random

import pytest

import metrics
import microscopic as mic
import microzone as mz

MIX = {"MC": 0.78, "CAR": 0.15, "BUS_L": 0.02, "TRK2": 0.03, "BIKE": 0.02}  # the (assumed, not Hanoi) mix of 3.6


# --------------------------------------------------------------------------- 3.6 PCE conversions used by the interface
def test_mean_pce_and_unit_conversions_of_the_doc():
    pbar = mz.mean_pce(MIX)
    assert pbar == pytest.approx(0.498, abs=5e-4)
    assert mz.pcu_to_veh(1000.0, MIX) == pytest.approx(2008.0, abs=0.5) and mz.pcu_to_veh(1800.0, MIX) == pytest.approx(3614.0, abs=0.5)
    # GEH trap: a wrong mix of +-10 % alone spoils the criterion (doc: 5.92 / 5.10 against 0.22 for the right mix)
    geh = lambda pce_bar: metrics.geh_link(3000.0, 1500.0 / pce_bar)  # noqa: E731
    assert geh(0.45) == pytest.approx(5.92, abs=5e-3) and geh(0.55) == pytest.approx(5.10, abs=5e-3) and geh(pbar) == pytest.approx(0.22, abs=5e-3)
    for bad in ({"CAR": 0.9}, {"CAR": 1.1}, {"CAR": 1.2, "MC": -0.2}):
        with pytest.raises(ValueError):
            mz.mean_pce(bad)


# --------------------------------------------------------------------------- construction, validity label, budget (E-SIM-007)
def test_validity_label_until_validated():
    z = mz.MicroZone(300.0, 1)
    assert z.validity()["label"] == "OUTSIDE_VALIDITY_DOMAIN" and z.validity()["code"] == "E-SIM-012"
    assert z.step(0.25, 0.25, 0.25, 10.0)["validity"]["code"] == "E-SIM-012"
    assert mz.MicroZone(300.0, 1, validated=True).validity()["label"] == "VALIDATED"


def test_micro_vehicle_cap_is_a_preflight():
    pf = mz.MicroZone(300.0, 2).preflight()
    assert pf["max_vehicles"] == 2 * int(300 // 7) and pf["ok"]  # jam capacity 2 x floor(L/(l+s0))
    with pytest.raises(mz.MicroBudgetError) as e:
        mz.MicroZone(1000.0, 3, micro_vehicle_cap=50)
    assert e.value.code == "E-SIM-007"
    z = mz.MicroZone(1000.0, 3, micro_vehicle_cap=50, strict_budget=False)
    assert not z.preflight()["ok"] and z.preflight()["code"] == "E-SIM-007"
    with pytest.raises(mz.MicroBudgetError):
        mz.MicroZone(30.0, 1, micro_vehicle_cap=2)  # 30 m holds floor(30/7) = 4 vehicles at jam: more than the cap
    assert mz.MicroZone(30.0, 1, micro_vehicle_cap=4).preflight()["max_vehicles"] == 4  # exactly at the cap is accepted


def test_construction_validation():
    with pytest.raises(ValueError):
        mz.MicroZone(0.0)
    with pytest.raises(ValueError):
        mz.MicroZone(100.0, n_lanes=0)
    with pytest.raises(ValueError):
        mz.MicroZone(100.0, dt_mu=1.5)  # Delta t_mu <= 1 s
    with pytest.raises(ValueError):
        mz.MicroZone(100.0, idm={"T": 0.3})  # outside DAT-PRM-01 -> E-SIM-012
    with pytest.raises(ValueError):
        mz.MicroZone(100.0, mobil={"p": 1.5})
    with pytest.raises(ValueError):
        mz.MicroZone(100.0, shares={"CAR": 0.5})
    with pytest.raises(ValueError):
        mz.MicroZone(100.0, shares={"CAR": 0.5, "SPACESHIP": 0.5})
    with pytest.raises(ValueError):
        mz.MicroZone(100.0, entry_formula="whatever")
    z = mz.MicroZone(100.0)
    for args in ((-1.0, 1.0, 1.0, 5.0), (1.0, -1.0, 1.0, 5.0), (1.0, 1.0, -1.0, 5.0), (1.0, 1.0, 1.0, 20.0), (1.0, 1.0, 1.0, -1.0)):
        with pytest.raises(ValueError):
            z.step(*args)


def test_macro_consistency_and_insertion_speed():
    z = mz.MicroZone(300.0)
    assert z.macro_consistency(1800.0, 150.0)["ok"] and z.macro_consistency(1800.0, 150.0)["rel_dev_q"] == pytest.approx(-0.057, abs=5e-4)
    assert not z.macro_consistency(1000.0, 150.0)["ok"]
    assert z.insertion_speed(0.0) == 13.9
    v = z.insertion_speed(50.0)  # 50 veh/km -> spacing 15 m
    assert mic.idm_equilibrium_spacing(v) == pytest.approx(15.0, abs=1e-9) and 0.0 < v < 13.9
    assert z.insertion_speed(142.9) == pytest.approx(0.0, abs=0.5) and z.insertion_speed(200.0) == 0.0  # at / above the IDM jam density
    with pytest.raises(ValueError):
        z.insertion_speed(-1.0)


# --------------------------------------------------------------------------- ENTRY
def _run(z, steps, Q=0.25, S=0.25, R=0.25, v_ins=13.0):
    last = None
    for _ in range(steps):
        last = z.step(Q, S, R, v_ins)
    return last


def test_doc_literal_entry_formula_deadlocks_and_the_stock_correction_does_not():
    lit = mz.MicroZone(500.0, seed=1, entry_formula="doc_literal")
    r = _run(lit, 400)
    assert sum(lit.inserted_by_class.values()) == 0 and lit.in_total == pytest.approx(0.25) and r["R_zone"] == 0.0  # a_in = 0.25 < 1 = PCE(car): stuck forever
    fix = mz.MicroZone(500.0, seed=1)
    _run(fix, 400)
    assert sum(fix.inserted_by_class.values()) >= 70 and fix.in_total >= 70.0  # about the capacity of one lane at 13 m/s inserts
    assert fix.in_total <= 0.25 * 400 + 1e-9  # never more than the per-step cap Q_entry allows


def test_entry_respects_all_three_limits():
    z = mz.MicroZone(500.0, seed=2)
    for _ in range(200):
        r = z.step(0.5, 0.1, 0.5, 13.0)
        assert r["y_in"] <= 0.1 + 1e-15 and r["y_in"] <= 0.5 and r["y_in"] <= r["R_zone"] + 1e-15  # y_in = min(S_up, R_zone)
        assert r["R_zone"] <= 0.5 + 1e-15  # <= Q_entry
    assert 15.0 < z.in_total <= 0.1 * 200 + 1e-9  # the supply cap binds, except right after an insertion when the free room is fractional


def test_entry_never_exceeds_the_free_room():
    z = mz.MicroZone(60.0, seed=3)  # tiny edge: only a handful of vehicles fit
    for _ in range(300):
        z.step(1.0, 1.0, 0.0, 10.0)  # exit closed: the zone fills and must refuse
    assert len(z.vehicles) <= z.preflight()["max_vehicles"] and z.degraded is False
    assert z.conservation_residual() < 1e-9
    r = z.step(1.0, 1.0, 0.0, 10.0)
    assert r["R_zone"] < 1.0 and r["y_in"] == pytest.approx(r["R_zone"])  # a full zone reports (almost) no acceptance upstream


def test_vehicles_enter_only_with_the_gap_s0_plus_v_ins_T():
    z = mz.MicroZone(300.0, seed=1)
    z.add_vehicle("CAR", x=10.0, v=0.0)  # rear at 5 m: gap 5 m < s0 + v_ins T = 2 + 12 = 14 m
    r = z.entry(1.0, 1.0, 10.0)
    assert r["inserted"] == [] and r["R_zone"] == pytest.approx((5.0 - 2.0) / (5.0 + 2.0 + 12.0))  # fractional room (g - s0)/(l + s0 + v_ins T) < 1 car
    z2 = mz.MicroZone(300.0, seed=1)
    z2.a_in = 3.0  # PCU already accepted but not yet vehicles
    z2.add_vehicle("CAR", x=10.0, v=0.0)
    z2.initial_pcu -= 3.0  # (a_in was set by hand: balance the ledger)
    assert z2.entry(1.0, 1.0, 10.0)["inserted"] == [] and z2.a_in == pytest.approx(3.0)  # the accumulator waits, nothing is lost
    z2.vehicles[0].x = 40.0
    assert len(z2.entry(0.0, 0.0, 10.0)["inserted"]) == 1  # gap 35 m >= 14 m now
    assert z2.a_in == pytest.approx(2.0)


def test_inserted_class_mix_follows_the_declared_shares_and_the_literal_reading_does_not():
    def counts(hold):
        z = mz.MicroZone(100000.0, seed=5, shares=MIX, hold_class=hold, micro_vehicle_cap=100000, strict_budget=False)
        for _ in range(20000):
            z.vehicles.clear()  # entry statistics only: keep the lane empty
            z.entry(0.25, 0.25, 10.0)
        return z.inserted_by_class, z.in_total
    held, pcu_held = counts(True)
    n = sum(held.values())
    for k, p in MIX.items():
        assert abs(held[k] / n - p) < 4.0 * math.sqrt(p * (1.0 - p) / n)  # multinomial within 4 SE
    assert abs(pcu_held - 5000.0) < 1e-6
    lit, pcu_lit = counts(False)
    n2 = sum(lit.values())
    assert lit["BUS_L"] == 0 and lit["TRK2"] == 0 and lit["CAR"] / n2 < 0.02  # a draw of PCE > a_in is lost, so big vehicles starve
    assert lit["MC"] / n2 > 0.9  # the mix collapses to motorcycles although the PCU flow is the same
    assert abs(pcu_lit - 5000.0) < 1e-6


# --------------------------------------------------------------------------- conservation across the boundary (TST-UNIT-04)
def test_conservation_every_step_with_mixed_classes_and_two_lanes():
    z = mz.MicroZone(300.0, 2, seed=7, shares={"CAR": 0.7, "MC": 0.2, "BUS_L": 0.1}, micro_vehicle_cap=200)
    worst = 0.0
    for k in range(900):
        R = 0.0 if 150 <= k < 400 else 0.5  # a blocked exit then a release: full, then emptying zone
        z.step(0.5, 0.5, R, 12.0)
        worst = max(worst, z.conservation_residual())
    assert worst <= 1e-9
    assert z.in_total > 100 and z.out_total > 100 and not z.degraded and z.incidents["overlap"] == 0
    assert 0.0 <= z.a_in < 4.0  # the accumulator holds less than the largest PCE


def test_initial_vehicles_drain_through_the_exit_and_the_zone_empties():
    z = mz.MicroZone(200.0, 1, seed=1)
    for i, x in enumerate((190.0, 150.0, 100.0, 40.0)):
        z.add_vehicle("CAR" if i % 2 else "BUS_L", x, 10.0)
    start = z.total_pcu()
    assert start == pytest.approx(2.5 + 1.0 + 2.5 + 1.0)
    for _ in range(400):
        z.step(0.0, 0.0, 1.0, 10.0)  # nothing enters; the downstream accepts freely
        assert z.conservation_residual() < 1e-9
    assert z.vehicles == [] and z.out_total == pytest.approx(start) and z.total_pcu() == pytest.approx(0.0, abs=1e-12)


def test_zone_empty_and_full_cases():
    empty = mz.MicroZone(200.0)
    r = empty.step(0.0, 0.0, 1.0, 10.0)
    assert r["y_in"] == 0.0 and r["out_pcu"] == 0.0 and r["n_vehicles"] == 0 and empty.conservation_residual() == 0.0
    full = mz.MicroZone(105.0, 1, seed=4)  # 15 vehicles at jam
    for _ in range(600):
        full.step(1.0, 1.0, 0.0, 10.0)
        assert full.conservation_residual() < 1e-9
    assert full.out_total == 0.0 and 12 <= len(full.vehicles) <= 15
    gaps = sorted(v.x for v in full.vehicles)
    assert all(b - a >= 5.0 + 1.99 for a, b in zip(gaps, gaps[1:]))  # standing queue: bumper gap >= s0 (2 m)


# --------------------------------------------------------------------------- EXIT budget
def test_exit_needs_budget_and_the_bucket_never_hoards():
    z = mz.MicroZone(200.0, seed=1)
    z.add_vehicle("CAR", 150.0, 10.0)
    for _ in range(100):
        z.step(0.0, 0.0, 0.0, 10.0)  # downstream accepts nothing
    assert len(z.vehicles) == 1 and z.out_total == 0.0  # the head waits at the boundary ...
    head = z.vehicles[0]
    assert head.v == 0.0 and 200.0 - head.x == pytest.approx(2.0, abs=0.05)  # ... as in front of a standing obstacle: stopped at about s0
    rng = random.Random(11)
    z = mz.MicroZone(300.0, 2, seed=2)
    tot_r = 0.0
    for _ in range(800):
        R = rng.choice([0.0, 0.1, 0.3, 1.0])
        tot_r += R
        z.step(0.5, 0.5, R, 12.0)
        assert 0.0 <= z.b_out <= R + z.pce_max + 1e-12  # token bucket cap
        assert z.out_total <= tot_r + z.pce_max + 1e-9  # the outflow never exceeds the downstream acceptance (+ one burst)


def test_boundary_is_never_crossed_without_budget():
    z = mz.MicroZone(100.0, seed=1)
    z.add_vehicle("CAR", 99.5, 10.0)  # 0.5 m before the exit, fast, and no permission
    r = z.step(0.0, 0.0, 0.0, 10.0)
    veh = z.vehicles[0]
    assert r["out_pcu"] == 0.0 and veh.x == pytest.approx(100.0) and veh.v == 0.0 and z.incidents["boundary_overrun"] == 1
    assert z.conservation_residual() < 1e-12
    r = z.step(0.0, 0.0, 1.0, 10.0)  # budget arrives: it leaves
    assert r["out_pcu"] == 1.0 and z.vehicles == []


def test_permission_is_granted_in_position_order_up_to_the_budget():
    z = mz.MicroZone(200.0, 2, seed=1, enable_lane_change=False)
    a = z.add_vehicle("CAR", 199.9, 10.0, lane=0)  # first to leave
    b = z.add_vehicle("BUS_L", 199.0, 10.0, lane=1)  # needs 2.5 PCU
    r = z.step(0.0, 0.0, 1.2, 10.0)  # bucket 1.2: enough for the car (1.0) only
    assert r["exited"] == [a.vid] and r["out_pcu"] == 1.0
    assert [v.vid for v in z.vehicles] == [b.vid] and z.b_out == pytest.approx(0.2)


# --------------------------------------------------------------------------- dynamics invariants
def test_speeds_stay_in_bounds_and_there_is_no_overlap_in_a_long_run():
    z = mz.MicroZone(400.0, 2, seed=9, shares={"CAR": 0.6, "MC": 0.3, "TRK2": 0.1})
    rng = random.Random(3)
    for k in range(1500):
        z.step(0.5, 0.5, rng.choice([0.0, 0.0, 0.3, 1.0]), 13.0)
        for v in z.vehicles:
            assert 0.0 <= v.v <= 13.9 + 1e-9 and 0.0 <= v.x <= 400.0
    assert z.degraded is False and z.incidents == {"overlap": 0, "boundary_overrun": 0, "exit_without_budget": z.incidents["exit_without_budget"]}
    for lane in z._by_lane():
        for lead, fol in zip(lane, lane[1:]):
            assert lead.x - 5.0 - fol.x > 0.0  # strictly positive bumper gaps


def test_overlap_is_a_counted_numerical_incident_and_is_repaired():
    z = mz.MicroZone(300.0, 1, seed=1)
    lead = z.add_vehicle("CAR", 100.0, 0.0)
    f = z.add_vehicle("CAR", 94.0, 13.9)  # gap 1 m at 13.9 m/s: even b_max = 9 m/s^2 cannot stop in time
    z.step(0.0, 0.0, 0.0, 10.0)
    assert z.incidents["overlap"] == 1 and z.degraded
    assert lead.x - 5.0 - f.x == pytest.approx(2.0)  # reset to s0 behind the leader's new position
    assert z.conservation_residual() < 1e-12


# --------------------------------------------------------------------------- MOBIL inside the zone
def test_a_fast_vehicle_behind_a_slow_one_overtakes_and_is_then_locked():
    z = mz.MicroZone(400.0, 2, mobil={"p": 0.0}, seed=1)  # selfish drivers: only the blocked vehicle moves
    slow = z.add_vehicle("CAR", 150.0, 3.0, lane=0)
    fast = z.add_vehicle("CAR", 110.0, 12.0, lane=0)  # 35 m behind a vehicle doing 3 m/s
    z.step(0.0, 0.0, 1.0, 10.0)
    assert fast.lane == 1 and slow.lane == 0 and z.lane_changes == 1
    assert fast.last_lc == pytest.approx(0.0) and slow.last_lc == -math.inf
    off = mz.MicroZone(400.0, 2, seed=1, enable_lane_change=False)
    off.add_vehicle("CAR", 150.0, 3.0, lane=0)
    f2 = off.add_vehicle("CAR", 110.0, 12.0, lane=0)
    off.step(0.0, 0.0, 1.0, 10.0)
    assert f2.lane == 0 and off.lane_changes == 0
    single = mz.MicroZone(400.0, 1, seed=1)
    single.add_vehicle("CAR", 150.0, 3.0)
    f3 = single.add_vehicle("CAR", 110.0, 12.0)
    single.step(0.0, 0.0, 1.0, 10.0)
    assert f3.lane == 0


def test_politeness_lets_the_slow_leader_step_aside():
    z = mz.MicroZone(400.0, 2, seed=1)  # p = 0.3: the leader's own gain is 0, but the follower behind it gains +2.77 m/s^2
    slow = z.add_vehicle("CAR", 150.0, 3.0, lane=0)
    fast = z.add_vehicle("CAR", 110.0, 12.0, lane=0)
    z.step(0.0, 0.0, 1.0, 10.0)
    assert slow.lane == 1 and fast.lane == 0 and z.lane_changes == 1  # MOBIL: 0 + 0.3 * 2.77 = 0.83 > a_th = 0.1


def test_no_cut_in_without_physical_room():
    z = mz.MicroZone(400.0, 2, seed=1)
    z.add_vehicle("CAR", 150.0, 3.0, lane=0)
    z.add_vehicle("CAR", 110.0, 12.0, lane=0)
    z.add_vehicle("CAR", 112.0, 12.0, lane=1)  # the target lane is occupied at the same place
    z.step(0.0, 0.0, 1.0, 10.0)
    assert all(v.lane in (0, 1) for v in z.vehicles) and z.lane_changes == 0
    assert z.incidents["overlap"] == 0


def test_inserted_vehicles_in_different_lanes_cannot_swap_into_each_other():
    z = mz.MicroZone(300.0, 2, seed=3, shares={"CAR": 0.7, "MC": 0.2, "BUS_L": 0.1})
    for _ in range(800):
        z.step(0.5, 0.5, 0.0 if _ < 300 else 0.5, 12.0)
    assert z.incidents["overlap"] == 0 and not z.degraded  # regression: a same-x tie once let two insertions land on top of each other


# --------------------------------------------------------------------------- determinism and checkpoint (INV-13)
def _scenario(z, steps):
    rng = random.Random(5)
    for _ in range(steps):
        z.step(0.4, 0.4, rng.choice([0.0, 0.5, 1.0]), 12.0)


def test_identical_seed_gives_bit_identical_state_and_other_seeds_differ():
    mk = lambda seed: mz.MicroZone(300.0, 2, seed=seed, shares=MIX)  # noqa: E731
    a, b, c = mk(1), mk(1), mk(2)
    for z in (a, b, c):
        _scenario(z, 300)
    assert a.state_hash() == b.state_hash() and a.state() == b.state()
    assert a.state_hash() != c.state_hash()
    assert mz.stream_seed(1, "trfm-insert") == mz.stream_seed(1, "trfm-insert") != mz.stream_seed(1, "other") and mz.stream_seed(1, "x") != mz.stream_seed(2, "x")


def test_checkpoint_restore_replays_bit_identically():
    full = mz.MicroZone(300.0, 2, seed=4, shares=MIX)
    part = mz.MicroZone(300.0, 2, seed=4, shares=MIX)
    rng_a, rng_b = random.Random(8), random.Random(8)
    for _ in range(120):
        full.step(0.4, 0.4, rng_a.choice([0.0, 0.5, 1.0]), 12.0)
        part.step(0.4, 0.4, rng_b.choice([0.0, 0.5, 1.0]), 12.0)
    snap = part.state()
    for _ in range(80):
        part.step(0.4, 0.4, rng_b.choice([0.0, 0.5, 1.0]), 12.0)
    fresh = mz.MicroZone(300.0, 2, seed=999, shares=MIX)  # a different seed: everything must come from the snapshot
    fresh.restore(snap)
    rng_c = random.Random(8)
    for _ in range(120):
        rng_c.choice([0.0, 0.5, 1.0])
    for _ in range(80):
        fresh.step(0.4, 0.4, rng_c.choice([0.0, 0.5, 1.0]), 12.0)
        full.step(0.4, 0.4, rng_a.choice([0.0, 0.5, 1.0]), 12.0)
    assert fresh.state_hash() == part.state_hash() == full.state_hash()
