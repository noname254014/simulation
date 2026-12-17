"""DOC-02 §6.4 and §6.6: disruption states, KPI-14, platform overload and the train-frequency MILP (doc example)."""

from __future__ import annotations

import math

import pytest

import metro
import metro_ops as mo


# ------------------------------------------------------------------------------------------------- §6.6 (C)
def test_frequency_milp_reproduces_the_document_example() -> None:
    r = mo.frequency_milp([3600.0, 4500.0], [9000.0, 6000.0], 1200.0, 20)
    assert r["feasible"] and r["f"] == (10, 10)
    assert r["objective"] == pytest.approx(2_970_000.0)
    assert r["agree"] is True and r["milp"]["f"] == (10, 10)
    top = dict(r["neighbours"])
    assert top[(11, 9)] == pytest.approx(2_972_727.0, abs=0.5)
    assert top[(9, 11)] == pytest.approx(3_027_273.0, abs=0.5)
    assert top[(12, 8)] == pytest.approx(3_037_500.0)
    assert [f for f, _ in r["neighbours"][:4]] == [(10, 10), (11, 9), (9, 11), (12, 8)]
    assert r["wait_s"] == pytest.approx([180.0, 225.0])


def test_frequency_milp_respects_the_capacity_and_fleet_constraints() -> None:
    # line 1 needs f >= 7.5 -> 8, line 2 needs f >= 6.25 -> 7: total 15 <= 20; with F_tot = 15 only (8,7) survives
    r = mo.frequency_milp([3600.0, 4500.0], [9000.0, 6000.0], 1200.0, 15)
    assert r["f"] == (8, 7) and r["agree"] is True
    # every neighbour satisfies the constraints
    for f, _ in mo.frequency_milp([3600.0, 4500.0], [9000.0, 6000.0], 1200.0, 20)["neighbours"]:
        assert sum(f) <= 20 and 1200.0 * f[0] >= 9000.0 and 1200.0 * f[1] * 3600.0 / 4500.0 >= 6000.0


def test_infeasible_instance_is_a_result_not_a_repair() -> None:
    r = mo.frequency_milp([3600.0, 4500.0], [9000.0, 6000.0], 1200.0, 14)  # needs 15 trains
    assert r["feasible"] is False and r["f"] is None and r["agree"] is True and r["milp"]["f"] is None
    r2 = mo.frequency_milp([3600.0], [9000.0], 100.0, 5)  # one train carries 100 pax: f >= 90 impossible within f_max = 5
    assert r2["feasible"] is False


def test_milp_and_enumeration_agree_on_random_instances() -> None:
    import random

    rng = random.Random(3)
    for _ in range(25):
        L = rng.randint(1, 3)
        T = [rng.uniform(2400, 5400) for _ in range(L)]
        d = [rng.uniform(1000, 8000) for _ in range(L)]
        kap = rng.uniform(900, 1600)
        F = rng.randint(L * 3, 24)
        r = mo.frequency_milp(T, d, kap, F, f_max=F)
        assert r["agree"] is True, (T, d, kap, F)


def test_frequency_milp_validation() -> None:
    bad = [
        dict(T_s=[], d_pax_h=[], kappa=1.0, f_total=1),
        dict(T_s=[3600.0], d_pax_h=[1.0, 2.0], kappa=1.0, f_total=1),
        dict(T_s=[float("nan")], d_pax_h=[1.0], kappa=1.0, f_total=1),
        dict(T_s=[3600.0], d_pax_h=[1.0], kappa=0.0, f_total=1),
        dict(T_s=[3600.0], d_pax_h=[1.0], kappa=1.0, f_total=0),
        dict(T_s=[3600.0], d_pax_h=[1.0], kappa=1.0, f_total=5, f_min=6, f_max=5),
    ]
    for kw in bad:
        with pytest.raises(ValueError):
            mo.frequency_milp(**kw)


# ------------------------------------------------------------------------------------------------- §6.4
def test_line_status_effects() -> None:
    assert mo.line_status_effect("normal", 180.0, 10) == {"headway_s": 180.0, "blocked": [], "service": True}
    assert mo.line_status_effect("degraded", 180.0, 10, eta=1.5)["headway_s"] == 270.0
    s = mo.line_status_effect("suspended", 180.0, 10, k1=3, k2=5)
    assert s["blocked"] == [3, 4, 5] and s["headway_s"] == 180.0
    c = mo.line_status_effect("closed", 180.0, 4)
    assert c["blocked"] == [0, 1, 2, 3] and not c["service"] and math.isinf(c["headway_s"])
    for kw in (dict(status="degraded", eta=0.8), dict(status="suspended"), dict(status="suspended", k1=5, k2=3), dict(status="suspended", k1=0, k2=10), dict(status="flooded")):
        with pytest.raises(ValueError):
            mo.line_status_effect(headway_s=180.0, n_stations=10, **kw)


def test_suspension_accumulates_linearly_and_overload_is_a_strict_indicator() -> None:
    q = mo.suspended_accumulation(100.0, 2.0, 60.0, 5)
    assert q == [220.0, 340.0, 460.0, 580.0, 700.0]
    assert mo.suspended_accumulation(0.0, 1.0, 60.0, 0) == []
    r = mo.platform_overload(1200.0, 400.0)  # exactly 3 pax/m2 -> not above the threshold
    assert r["density_pax_m2"] == 3.0 and r["overloaded"] is False
    assert mo.platform_overload(1201.0, 400.0)["overloaded"] is True
    with pytest.raises(ValueError):
        mo.platform_overload(10.0, 0.0)
    with pytest.raises(ValueError):
        mo.suspended_accumulation(0.0, float("inf"), 60.0, 3)


def test_kpi14_cohort_rule() -> None:
    cohorts = [
        {"pax": 100.0, "wait_s": 100.0, "denied": 0},  # waited < 2h and boarded the first train: on time
        {"pax": 50.0, "wait_s": 400.0, "denied": 0},  # > 2h = 360 s
        {"pax": 30.0, "wait_s": 120.0, "denied": 1},  # denied one train
    ]
    r = mo.kpi14_cohorts(cohorts, 180.0)
    assert r["delayed_pax"] == 80.0 and r["total_pax"] == 180.0 and r["w_thr_s"] == 360.0
    assert r["fraction"] == pytest.approx(80.0 / 180.0)
    assert mo.kpi14_cohorts([], 180.0)["fraction"] == 0.0
    with pytest.raises(ValueError):
        mo.kpi14_cohorts([{"pax": 1.0, "wait_s": 1.0, "denied": -1}], 180.0)
    with pytest.raises(ValueError):
        mo.kpi14_cohorts([{"pax": float("nan"), "wait_s": 1.0, "denied": 0}], 180.0)


def test_kpi14_batch_on_the_unstable_document_queue() -> None:
    # lambda = 7 pax/s, h = 180 s, kappa_res = 1200: queues grow by 60 per train (metro.batch_queue)
    r = mo.kpi14_batch(7.0, 180.0, 1200.0, 6)
    assert r["queues"] == pytest.approx([60.0, 120.0, 180.0, 240.0, 300.0, 360.0])
    assert r["queues"] == pytest.approx(metro.batch_queue(7.0, 180.0, 1200.0, 6)["queues"])
    assert r["new_denied"] == pytest.approx(r["queues"])  # every leftover is a newly denied arrival while queue < lambda h
    assert r["delayed_pax"] == pytest.approx(1260.0) and r["arrivals"] == pytest.approx(7560.0)
    assert r["fraction"] == pytest.approx(1260.0 / 7560.0) and not r["stable"]


def test_kpi14_batch_is_zero_when_stable_and_saturates_when_overloaded() -> None:
    s = mo.kpi14_batch(5.0, 180.0, 1200.0, 10)  # lambda h = 900 < 1200
    assert s["stable"] and s["delayed_pax"] == 0.0 and s["fraction"] == 0.0
    o = mo.kpi14_batch(7.0, 180.0, 400.0, 6)  # backlog exceeds one headway of arrivals: leftovers include already-counted pax
    assert o["new_denied"] == pytest.approx([860.0, 1260.0, 1260.0, 1260.0, 1260.0, 1260.0])
    assert o["fraction"] <= 1.0
    with pytest.raises(ValueError):
        mo.kpi14_batch(7.0, 180.0, 1200.0, 0)
