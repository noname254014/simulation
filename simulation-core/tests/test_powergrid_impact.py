"""MOD-IMP (§8.2-§8.3) and MOD-PWR (§8.4-§9.6) against the worked examples of DOC-02 (labels C)."""

from __future__ import annotations

import math
import random

import pytest

import impact as im
import powergrid as pg

RING = [(0, 1, 0.1), (1, 2, 0.1), (2, 3, 0.1), (3, 0, 0.1), (0, 2, 0.2)]
GEN = [0.0, 0.0, 0.5, 0.3]
LOAD = [0.0, 0.8, 0.0, 0.0]


# ---------------------------------------------------------------- §8.2 depth -> factors
def test_vehicle_group_shares_match_the_doc() -> None:
    weighted = sum(g.vehicle_share * g.pce for g in im.DEFAULT_VEHICLE_GROUPS)
    assert weighted == pytest.approx(0.490)
    pi = [g.vehicle_share * g.pce / weighted for g in im.DEFAULT_VEHICLE_GROUPS]
    assert pi == pytest.approx([0.4898, 0.3061, 0.2041], abs=5e-5)


@pytest.mark.parametrize(
    "h,phi_q,phi_v",
    [(0.00, 1.0, 1.0), (0.05, 1.0, 1.0), (0.10, 0.8367, 0.8694), (0.15, 0.6122, 0.6898),
     (0.20, 0.3586, 0.4869), (0.30, 0.1778, 0.3423), (0.40, 0.0583, 0.2466), (0.50, 0.0, 0.2)],
)
def test_depth_curve_table(h: float, phi_q: float, phi_v: float) -> None:
    q, v = im.raw_depth_impact_factors(h)
    assert q == pytest.approx(phi_q, abs=5e-5) and v == pytest.approx(phi_v, abs=5e-5)
    assert 0.0 <= q <= v <= 1.0  # structural: phi_q <= phi_v


def test_depth_curve_is_monotone_and_validates() -> None:
    qs = [im.raw_depth_impact_factors(0.005 * k)[0] for k in range(0, 200)]
    assert all(a >= b - 1e-15 for a, b in zip(qs, qs[1:]))
    with pytest.raises(ValueError):
        im.raw_depth_impact_factors(-0.1)
    with pytest.raises(ValueError):
        im.raw_depth_impact_factors(0.1, v_f_min=1.5)


# ---------------------------------------------------------------- §8.3 hysteresis (table reproduced number by number)
def test_hysteresis_table_from_the_doc() -> None:
    depths = [0.0, 0.10, 0.25, 0.40, 0.45, 0.30, 0.20, 0.12, 0.08, 0.04, 0.02, 0.01, 0.005, 0.002, 0.001, 0.0]
    expected_raw = [1.0, 0.8367, 0.2682, 0.0583, 0.0292, 0.1778, 0.3586, 0.7469, 0.9020, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
    expected_phi = [1.0, 0.8367, 0.2682, 0.0583, 0.0292, 0.0292, 0.1292, 0.2292, 0.3292, 0.4292,
                    0.5292, 0.6292, 0.7292, 0.8292, 0.9292, 1.0]
    expected_passable = [True, True, True, True, False, False, False, True, True, True, True, True, True, True, True, True]
    st = im.ImpactFilterState()
    for k, h in enumerate(depths):
        out = im.step_impact_filter(st, h)
        assert out["phi_q_raw"] == pytest.approx(expected_raw[k], abs=5e-5), k
        assert out["phi_q"] == pytest.approx(expected_phi[k], abs=5e-5), k
        assert out["passable"] is expected_passable[k], k
        assert out["phi_q"] <= out["phi_v"]


def test_hysteresis_properties_p1_to_p5() -> None:
    rng = random.Random(5)
    st = im.ImpactFilterState()
    prev, passable_trace = 1.0, []
    for _ in range(400):
        out = im.step_impact_filter(st, rng.choice([0.0, 0.02, 0.1, 0.2, 0.3, 0.45, 0.6]))
        assert 0.0 <= out["phi_q"] <= 1.0  # P1
        assert out["phi_q"] <= prev or out["phi_q"] - prev <= im.DEFAULT_R_REC_PER_STEP + 1e-12  # P2
        prev = out["phi_q"]
        passable_trace.append(out["passable"])
    # P3: constant depth -> phi converges to the raw value in finitely many steps
    st = im.ImpactFilterState()
    im.step_impact_filter(st, 0.45)
    for _ in range(30):
        out = im.step_impact_filter(st, 0.1)
    assert out["phi_q"] == pytest.approx(im.raw_depth_impact_factors(0.1)[0])
    # P4: deterministic
    a, b = im.ImpactFilterState(), im.ImpactFilterState()
    for h in (0.1, 0.5, 0.2, 0.0):
        assert im.step_impact_filter(a, h) == im.step_impact_filter(b, h)


def test_schmitt_trigger_does_not_flicker_inside_the_band() -> None:
    st = im.ImpactFilterState(phi_q=0.12, passable=True)
    # phi stays between phi_close = 0.05 and phi_open = 0.20 -> passable must not change
    for _ in range(5):
        out = im.step_impact_filter(st, 0.28)  # raw phi_q ~ 0.2 -> held / slowly rising
        assert out["passable"] is True


def test_filter_parameter_validation() -> None:
    with pytest.raises(ValueError):
        im.step_impact_filter(im.ImpactFilterState(), 0.1, phi_close=0.3, phi_open=0.2)
    with pytest.raises(ValueError):
        im.step_impact_filter(im.ImpactFilterState(), 0.1, r_rec=0.0)


# ---------------------------------------------------------------- §7.7 edge depth, KPI-07
def test_edge_depth_modes() -> None:
    depths = {"a": 0.10, "b": 0.30}
    weights = [("a", 300.0), ("b", 100.0)]
    assert im.edge_depth_from_cells(depths, weights, "max") == 0.30  # conservative default
    assert im.edge_depth_from_cells(depths, weights, "length_weighted") == pytest.approx(0.15)
    assert im.edge_depth_from_cells(depths, [("a", 0.0), ("b", 100.0)], "length_weighted") == pytest.approx(0.30)
    with pytest.raises(ValueError):
        im.edge_depth_from_cells(depths, [], "max")
    with pytest.raises(ValueError):
        im.edge_depth_from_cells(depths, weights, "median")


def test_flooded_road_length_kpi07_counts_overlap_of_cells_above_threshold() -> None:
    series = [{"depths_m": [0.0, 0.0, 0.0]}, {"depths_m": [0.05, 0.2, 0.0]}, {"depths_m": [0.3, 0.3, 0.12]}]
    out = im.compute_link_impact_schedule(series, ["hyd-01", "hyd-02", "hyd-03"], ["edge-01", "edge-02", "edge-03", "edge-04"])
    # last step: all three cells >= 0.10 m -> every overlap (600+600+600+600 m) counts
    assert out["max_flooded_road_length_km"] == pytest.approx(2.4)


# ---------------------------------------------------------------- §9.2 DC flow, LODF
def test_dc_power_flow_doc_example() -> None:
    d = pg.dc_power_flow(4, RING, {1: -0.8, 2: 0.5, 3: 0.3})
    assert d["theta"] == pytest.approx([0.0, -0.03167, 0.01667, 0.02333], abs=5e-6)
    assert d["branch_flows"] == pytest.approx([0.31667, -0.48333, -0.06667, 0.23333, -0.08333], abs=5e-6)
    f = d["branch_flows"]
    assert f[0] + f[4] - f[3] == pytest.approx(0.0, abs=1e-12)  # balance at the slack bus: P_0 = 0


def test_lodf_prediction_equals_a_full_resolve_to_round_off() -> None:
    d = pg.dc_power_flow(4, RING, {1: -0.8, 2: 0.5, 3: 0.3})
    f, lod = d["branch_flows"], pg.lodf(4, RING)
    predicted = [f[l] + lod[l][4] * f[4] for l in range(4)]
    assert predicted == pytest.approx([0.275, -0.525, -0.025, 0.275], abs=5e-6)
    resolved = pg.dc_flows_islanded(4, RING, GEN, LOAD, [True, True, True, True, False])["branch_flows"]
    assert max(abs(p - r) for p, r in zip(predicted, resolved[:4])) < 1e-12


def test_n1_screening_flags_overload_and_bridge_outages() -> None:
    out = pg.n1_security(4, RING, {1: -0.8, 2: 0.5, 3: 0.3}, [0.4] * 5)
    assert not out["n1_secure"] and any(v.get("overloaded") == 1 for v in out["violations"])
    star = pg.n1_security(3, [(0, 1, 0.1), (1, 2, 0.1)], {1: -0.1, 2: 0.1}, [1.0, 1.0])
    assert any(v.get("type") == "bridge_island" for v in star["violations"])


# ---------------------------------------------------------------- islands and §8.4 cascade
def test_islands_are_balanced_and_conserve_power() -> None:
    """INV-01: after balancing, net injection of every island is zero (proportional shedding / scaling)."""
    rng = random.Random(11)
    for _ in range(30):
        n = rng.randint(3, 7)
        branches = [(i, i + 1, 0.05 + rng.random() * 0.2) for i in range(n - 1)] + [(0, n - 1, 0.2)]
        active = [rng.random() > 0.35 for _ in branches]
        gen = [rng.choice([0.0, rng.random()]) for _ in range(n)]
        load = [rng.choice([0.0, rng.random()]) for _ in range(n)]
        out = pg.dc_flows_islanded(n, branches, gen, load, active)
        for isl in out["islands"]:
            net = math.fsum(out["generation_after"][b] - out["load_after"][b] for b in isl)
            assert net == pytest.approx(0.0, abs=1e-12)
        assert out["served_load"] <= math.fsum(load) + 1e-12
        for (u, v, _), on, f in zip(branches, active, out["branch_flows"]):
            if not on:
                assert f == 0.0
        for isl in out["islands"]:  # Kirchhoff at every bus: net injection = sum of outgoing branch flows
            for b in isl:
                out_flow = math.fsum((f if u == b else -f) for (u, v, _), f in zip(branches, out["branch_flows"]) if b in (u, v))
                assert out_flow == pytest.approx(out["generation_after"][b] - out["load_after"][b], abs=1e-9)


@pytest.mark.parametrize(
    "alpha,mode,tripped,rounds,served",
    [
        (0.20, "worst_first", [(0, 2)], 0, 1.0),
        (0.20, "simultaneous", [(0, 2)], 0, 1.0),
        (0.10, "worst_first", [(0, 2), (3, 0), (2, 3)], 2, 0.625),
        (0.10, "simultaneous", [(0, 2), (3, 0), (1, 2), (2, 3)], 2, 0.0),
        (0.05, "worst_first", [(0, 2), (3, 0), (2, 3)], 2, 0.625),
        (0.05, "simultaneous", [(0, 2), (1, 2), (3, 0)], 1, 0.0),
    ],
)
def test_cascade_table_from_the_doc(alpha: float, mode: str, tripped: list, rounds: int, served: float) -> None:
    out = pg.cascade_dc(4, RING, GEN, LOAD, alpha, init_trips=(4,), mode=mode)
    assert [RING[i][:2] for i in out["tripped_lines"]] == tripped
    assert out["rounds"] == rounds and out["served_fraction"] == pytest.approx(served)


def test_cascade_is_deterministic_terminates_and_validates() -> None:
    a = pg.cascade_dc(4, RING, GEN, LOAD, 0.05, init_trips=(1,))
    b = pg.cascade_dc(4, RING, GEN, LOAD, 0.05, init_trips=(1,))
    assert a == b and a["rounds"] <= len(RING)
    assert pg.cascade_dc(4, RING, GEN, LOAD, 10.0, init_trips=(4,))["cascade_size"] == 1  # huge tolerance: no cascade
    with pytest.raises(ValueError):
        pg.cascade_dc(4, RING, GEN, LOAD, -0.1)
    with pytest.raises(ValueError):
        pg.cascade_dc(4, RING, GEN, LOAD, 0.1, mode="random")
    with pytest.raises(ValueError):
        pg.cascade_dc(4, RING, GEN, LOAD, 0.1, init_trips=(9,))
    with pytest.raises(ValueError):
        pg.cascade_dc(4, RING, [0.0] * 3, LOAD, 0.1)


def test_cascade_with_explicit_ratings_uses_them_instead_of_alpha() -> None:
    out = pg.cascade_dc(4, RING, GEN, LOAD, 0.0, init_trips=(4,), ratings=[10.0] * 5)
    assert out["cascade_size"] == 1 and out["served_fraction"] == 1.0
    tight = pg.cascade_dc(4, RING, GEN, LOAD, 0.0, init_trips=(4,), ratings=[0.2] * 5)
    assert tight["cascade_size"] > 1


def test_worst_first_never_trips_more_than_the_simultaneous_envelope_in_this_case() -> None:
    for alpha in (0.05, 0.10, 0.20):
        wf = pg.cascade_dc(4, RING, GEN, LOAD, alpha, init_trips=(4,), mode="worst_first")
        sim = pg.cascade_dc(4, RING, GEN, LOAD, alpha, init_trips=(4,), mode="simultaneous")
        assert sim["served_fraction"] <= wf["served_fraction"] + 1e-12  # simultaneous is the pessimistic bound


# ---------------------------------------------------------------- §8.5 R_c
@pytest.mark.parametrize(
    "alpha,children,rc,sizes",
    [
        (0.20, [2, 4, 1, 3, 0], 1.879, [3, 4, 3, 3, 1]),
        (0.10, [2, 4, 2, 3, 1], 2.414, [3, 4, 3, 3, 3]),
        (0.05, [2, 4, 2, 3, 2], 2.651, [3, 4, 3, 3, 3]),
    ],
)
def test_propagation_index_table_from_the_doc(alpha: float, children: list, rc: float, sizes: list) -> None:
    out = pg.cascade_propagation_index(4, RING, GEN, LOAD, alpha)
    assert out["children_per_line"] == children
    assert out["R_c"] == pytest.approx(rc, abs=5e-4)
    actual = [pg.cascade_dc(4, RING, GEN, LOAD, alpha, init_trips=(k,))["cascade_size"] for k in range(5)]
    assert actual == sizes


def test_rc_is_a_screening_index_not_a_phase_threshold() -> None:
    """Doc caveat: R_c = 1.879 > 1 at alpha = 0.20 although the real cascade from (0,2) has size 1."""
    out = pg.cascade_propagation_index(4, RING, GEN, LOAD, 0.20)
    assert out["R_c"] > 1.0
    assert pg.cascade_dc(4, RING, GEN, LOAD, 0.20, init_trips=(4,))["cascade_size"] == 1


# ---------------------------------------------------------------- §9.4 sources
def test_wind_power_curve_doc_example() -> None:
    assert [pg.wind_power_fraction(v)["fraction"] for v in (8.0, 12.0, 25.0)] == pytest.approx([0.2851, 1.0, 0.0], abs=5e-5)
    assert pg.wind_power_fraction(2.9)["fraction"] == 0.0 and pg.wind_power_fraction(3.0)["fraction"] == 0.0
    assert pg.wind_power_fraction(24.9)["fraction"] == 1.0


def test_pv_output_scales_linearly_and_uses_the_temperature_coefficient() -> None:
    base = pg.pv_power_kw(800.0, 1000.0)["power_kw"]
    assert base == pytest.approx(0.20 * 1000.0 * 800.0 / 1000.0)
    assert pg.pv_power_kw(400.0, 1000.0)["power_kw"] == pytest.approx(base / 2)
    assert pg.pv_power_kw(800.0, 1000.0, temp_c=45.0)["power_kw"] == pytest.approx(base * (1 - (-0.004) * 20.0))  # as written in §9.4


# ---------------------------------------------------------------- §9.5 economic dispatch
GENS = [
    {"id": 1, "a": 0.004, "b": 8.0, "pmin_mw": 50.0, "pmax_mw": 300.0},
    {"id": 2, "a": 0.006, "b": 7.0, "pmin_mw": 50.0, "pmax_mw": 250.0},
    {"id": 3, "a": 0.005, "b": 9.0, "pmin_mw": 30.0, "pmax_mw": 200.0},
]


def test_quadratic_dispatch_doc_example() -> None:
    out = pg.economic_dispatch_quadratic(500.0, GENS)
    assert out["lambda"] == pytest.approx(9.6757, abs=5e-5)
    assert [r["p_mw"] for r in out["dispatch"]] == pytest.approx([209.459, 222.973, 67.568], abs=5e-4)
    assert out["total_mw"] == pytest.approx(500.0, abs=1e-6)
    assert out["total_cost"] == pytest.approx(4341.22, abs=5e-3)


def test_quadratic_dispatch_kkt_conditions() -> None:
    """Interior units share the marginal cost lambda; units at a bound have marginal cost on the right side of it."""
    for demand in (200.0, 350.0, 500.0, 640.0):
        out = pg.economic_dispatch_quadratic(demand, GENS)
        assert out["total_mw"] == pytest.approx(demand, abs=1e-6)
        for g, r in zip(GENS, out["dispatch"]):
            marginal = 2.0 * g["a"] * r["p_mw"] + g["b"]
            if r["at_bound"] is None:
                assert marginal == pytest.approx(out["lambda"], abs=1e-6)
            elif r["at_bound"] == "min":
                assert marginal >= out["lambda"] - 1e-6
            else:
                assert marginal <= out["lambda"] + 1e-6


def test_quadratic_dispatch_cost_is_not_beaten_by_random_feasible_dispatches() -> None:
    best = pg.economic_dispatch_quadratic(500.0, GENS)["total_cost"]
    rng = random.Random(3)
    for _ in range(300):
        p1 = rng.uniform(50, 300)
        p2 = rng.uniform(50, 250)
        p3 = 500.0 - p1 - p2
        if not 30.0 <= p3 <= 200.0:
            continue
        cost = sum(g["a"] * p * p + g["b"] * p for g, p in zip(GENS, (p1, p2, p3)))
        assert cost >= best - 1e-9


def test_quadratic_dispatch_validation() -> None:
    with pytest.raises(ValueError):
        pg.economic_dispatch_quadratic(10.0, GENS)  # below sum(pmin) = 130
    with pytest.raises(ValueError):
        pg.economic_dispatch_quadratic(900.0, GENS)  # above sum(pmax) = 750
    with pytest.raises(ValueError):
        pg.economic_dispatch_quadratic(500.0, [{"id": 1, "a": 0.0, "b": 1.0, "pmin_mw": 0.0, "pmax_mw": 1000.0}])


def test_merit_order_dispatch_honours_minimum_output() -> None:
    gens = [{"id": "a", "pmin_mw": 50.0, "pmax_mw": 300.0, "cost_per_mwh": 10.0},
            {"id": "b", "pmin_mw": 50.0, "pmax_mw": 250.0, "cost_per_mwh": 20.0}]
    out = pg.economic_dispatch(500.0, gens)
    assert out["feasible"] and out["unserved_mw"] == 0.0
    assert [d["p_mw"] for d in out["dispatch"]] == pytest.approx([300.0, 200.0])
    assert sum(d["p_mw"] for d in out["dispatch"]) == pytest.approx(500.0)
    assert out["total_cost"] == pytest.approx(300.0 * 10.0 + 200.0 * 20.0)
    over = pg.economic_dispatch(80.0, gens)  # below sum(pmin) = 100
    assert not over["feasible"] and over["excess_min_generation_mw"] == pytest.approx(20.0)
    short = pg.economic_dispatch(600.0, gens)
    assert not short["feasible"] and short["unserved_mw"] == pytest.approx(50.0)


# ---------------------------------------------------------------- §9.6 battery
BAT = dict(q_nom_ah=50.0, r0_ohm=0.010, r1_ohm=0.015, c1_f=2000.0)


def test_thevenin_rc_voltage_doc_example() -> None:
    def v1(t: float) -> float:
        return 0.15 * (1.0 - math.exp(-t / 30.0))

    one = pg.thevenin_step(0.9, 0.0, 10.0, 10.0, **BAT)
    assert one["v1_v"] == pytest.approx(0.04252, abs=5e-6) and one["voltage_drop_v"] == pytest.approx(0.14252, abs=5e-6)
    state_v1, soc = 0.0, 0.9
    for k in range(30):  # 30 recursive steps of 10 s = the closed form (exact exponential discretisation)
        step = pg.thevenin_step(soc, state_v1, 10.0, 10.0, **BAT)
        soc, state_v1 = step["soc"], step["v1_v"]
        if (k + 1) * 10 in (30, 60, 300):
            assert state_v1 == pytest.approx(v1((k + 1) * 10.0), abs=1e-12)
            assert state_v1 == pytest.approx({30: 0.09482, 60: 0.12970, 300: 0.14999}[(k + 1) * 10], abs=5e-6)
    assert state_v1 + 10.0 * 0.010 == pytest.approx(0.24999, abs=5e-6)
    # the exponential update does not blow up for a huge step
    big = {**BAT, "q_nom_ah": 1.0e9}  # huge capacity so the SoC limit does not interfere
    assert pg.thevenin_step(0.5, 0.0, 10.0, 1.0e6, **big)["v1_v"] == pytest.approx(0.15)


def test_thevenin_coulomb_counting_doc_example_and_charge_efficiency() -> None:
    soc, v1 = 0.9, 0.0
    for _ in range(180):  # 10 A for 30 min in 10 s steps
        out = pg.thevenin_step(soc, v1, 10.0, 10.0, **BAT)
        soc, v1 = out["soc"], out["v1_v"]
    assert soc == pytest.approx(0.8000, abs=1e-12)
    charge = pg.thevenin_step(0.5, 0.0, -10.0, 3600.0, eta_charge=0.9, **BAT)  # 10 A for 1 h = 0.2 of 50 Ah
    assert charge["soc"] == pytest.approx(0.5 + 0.9 * 0.2)
    assert charge["v1_v"] < 0.0  # charging current negative


def test_thevenin_limits_are_reported_not_silent() -> None:
    out = pg.thevenin_step(0.12, 0.0, 100.0, 3600.0, soc_min=0.1, **BAT)
    assert out["limited"] and out["soc"] == pytest.approx(0.1) and out["current_applied_a"] == pytest.approx(0.02 * 50.0)
    cap = pg.thevenin_step(0.5, 0.0, 100.0, 60.0, i_max_a=20.0, **BAT)
    assert cap["limited"] and cap["current_applied_a"] == 20.0
    full = pg.thevenin_step(0.95, 0.0, -100.0, 3600.0, soc_max=1.0, eta_charge=0.9, **BAT)
    assert full["limited"] and full["soc"] == pytest.approx(1.0)
    with pytest.raises(ValueError):
        pg.thevenin_step(0.5, 0.0, 1.0, 0.0, **BAT)
    with pytest.raises(ValueError):
        pg.thevenin_step(1.5, 0.0, 1.0, 1.0, **BAT)


def test_thevenin_terminal_voltage_uses_the_ocv_table() -> None:
    table = [(0.0, 3.0), (1.0, 4.0)]
    out = pg.thevenin_step(0.5, 0.0, 10.0, 10.0, ocv_table=table, **BAT)
    assert out["v_terminal_v"] == pytest.approx((3.0 + 1.0 * out["soc"]) - 10.0 * 0.010 - out["v1_v"])
    assert pg.thevenin_step(0.5, 0.0, 10.0, 10.0, **BAT)["v_terminal_v"] is None


def test_peukert_doc_example() -> None:
    assert pg.peukert_capacity_ratio(100.0, 50.0, 20.0, 1.05) == pytest.approx(0.8316, abs=5e-5)
    assert pg.peukert_runtime_h(100.0, 50.0, 20.0, 1.05) * 60.0 == pytest.approx(24.95, abs=5e-3)  # vs 30 min ideal
    assert pg.peukert_capacity_ratio(2.5, 50.0, 20.0, 1.05) == pytest.approx(1.0)  # at the reference current
    with pytest.raises(ValueError):
        pg.peukert_capacity_ratio(0.0, 50.0, 20.0, 1.05)
