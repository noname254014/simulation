"""MOD-SIG verification against the worked examples of DOC-02 §5 (labels C) and the invariants they imply."""

from __future__ import annotations

import math

import pytest

import signals as sg

PHASES = [
    {"id": "NS", "flow_vph": 0.35 * 1800.0, "saturation_vph": 1800.0},
    {"id": "EW", "flow_vph": 0.25 * 1800.0, "saturation_vph": 1800.0},
]


# ---------------------------------------------------------------- §5.2 Webster plan
def test_webster_optimal_cycle_and_greens_match_the_doc_example() -> None:
    plan = sg.webster_fixed_time_plan([{"id": "a", "y": 0.35}, {"id": "b", "y": 0.25}], 12.0)
    assert plan["critical_sum_y"] == pytest.approx(0.60)
    assert plan["optimal_cycle_s"] == pytest.approx(57.5, abs=1e-12)  # (1.5*12+5)/0.4
    assert plan["cycle_s"] == pytest.approx(57.5)
    g = [p["green_s"] for p in plan["phases"]]
    assert g == pytest.approx([26.54, 18.96], abs=5e-3)
    assert sum(g) == pytest.approx(45.5)  # C_o - L
    assert [p["lambda"] for p in plan["phases"]] == pytest.approx([0.4616, 0.3297], abs=5e-5)
    # X is identical on every critical phase and equals Y C / (C - L)
    xs = [p["degree_of_saturation"] for p in plan["phases"]]
    assert xs == pytest.approx([0.7582, 0.7582], abs=5e-5)
    assert xs[0] == pytest.approx(0.6 * 57.5 / 45.5, rel=1e-12)
    assert not plan["oversaturated"]


def test_webster_validity_domain_and_oversaturation_flag() -> None:
    # doc: L = 12, C_max = 120  =>  Y < 0.808
    lim = sg.webster_optimal_cycle(0.5, 12.0)["y_limit"]
    assert lim == pytest.approx(0.8083, abs=1e-4)
    ok = sg.webster_optimal_cycle(0.80, 12.0)
    assert not ok["oversaturated"] and ok["cycle_s"] == pytest.approx(ok["optimal_cycle_s"])
    over = sg.webster_optimal_cycle(0.82, 12.0)
    assert over["oversaturated"] and over["cycle_s"] == 120.0
    assert sg.webster_optimal_cycle(1.3, 12.0)["cycle_s"] == 120.0  # Y >= 1: pinned, no division by zero
    # oversaturated plan: greens proportional to y_i over C_max - L
    plan = sg.webster_fixed_time_plan([{"id": "a", "y": 0.5}, {"id": "b", "y": 0.4}], 12.0)
    assert plan["oversaturated"] and plan["cycle_s"] == 120.0
    assert [p["green_s"] for p in plan["phases"]] == pytest.approx([108.0 * 5 / 9, 108.0 * 4 / 9])
    # light demand: C_o < C_min is raised to C_min and flagged
    light = sg.webster_optimal_cycle(0.05, 6.0)
    assert light["clamped_to_c_min"] and light["cycle_s"] == 40.0


def test_critical_flow_ratio_takes_the_maximum_group_of_each_phase() -> None:
    out = sg.critical_flow_ratio([
        {"id": 1, "groups": [{"flow_vph": 360.0, "saturation_vph": 1800.0}, {"flow_vph": 540.0, "saturation_vph": 1800.0}]},
        {"id": 2, "y": 0.25},
    ])
    assert out["phase_y"] == pytest.approx([0.3, 0.25]) and out["critical_sum_y"] == pytest.approx(0.55)
    with pytest.raises(ValueError):
        sg.critical_flow_ratio([])
    with pytest.raises(ValueError):
        sg.critical_flow_ratio([{"id": 1}])


# ---------------------------------------------------------------- §5.4 rounding
def test_integer_rounding_matches_the_doc_example_and_keeps_the_sum() -> None:
    # doc: C = 58, g = (26.83, 19.17) -> floor (26, 19), remainders (0.83, 0.17) -> (27, 19)
    assert sg.round_largest_remainder([26.8333, 19.1667], 46) == [27, 19]
    plan = sg.webster_fixed_time_plan([{"id": "a", "y": 0.35}, {"id": "b", "y": 0.25}], 12.0, integer_seconds=True)
    assert plan["cycle_s"] == 58.0  # 57.5 rounds half up
    assert [p["green_s"] for p in plan["phases"]] == [27.0, 19.0]
    assert sum(p["green_s"] for p in plan["phases"]) == 58.0 - 12.0


@pytest.mark.parametrize("seed", range(25))
def test_largest_remainder_sums_exactly_and_moves_each_value_by_less_than_one(seed: int) -> None:
    import random

    rng = random.Random(seed)
    n = rng.randint(1, 6)
    raw = [rng.random() + 0.01 for _ in range(n)]
    total = rng.randint(n, 120)
    vals = [total * v / sum(raw) for v in raw]
    out = sg.round_largest_remainder(vals, total)
    assert sum(out) == total
    assert all(abs(o - v) < 1.0 + 1e-9 for o, v in zip(out, vals))


def test_largest_remainder_is_deterministic_on_ties_and_validates() -> None:
    assert sg.round_largest_remainder([0.5, 0.5, 1.0], 2) == [1, 0, 1]
    with pytest.raises(ValueError):
        sg.round_largest_remainder([1.0, 1.0], 3)
    with pytest.raises(ValueError):
        sg.round_largest_remainder([-1.0, 3.0], 2)


# ---------------------------------------------------------------- §5.3 delay components and TST-MMS-08
def test_two_component_delay_matches_the_doc_example() -> None:
    # the doc rounds g to 26.54 / 18.96 for display; the delays are computed with the exact greens
    plan = sg.webster_fixed_time_plan([{"id": "a", "y": 0.35}, {"id": "b", "y": 0.25}], 12.0)
    g_ns, g_ew = (p["green_s"] for p in plan["phases"])
    d_ns = sg.webster_delay_components(0.175 * 3600.0, 1800.0, g_ns, 57.5)
    d_ew = sg.webster_delay_components(0.125 * 3600.0, 1800.0, g_ew, 57.5)
    assert (d_ns["d1_s"], d_ns["d2_s"], d_ns["total_s"]) == pytest.approx((12.82, 6.80, 19.62), abs=6e-3)
    assert (d_ew["d1_s"], d_ew["d2_s"], d_ew["total_s"]) == pytest.approx((17.22, 9.51, 26.74), abs=6e-3)
    # oversaturated group: random delay diverges (it is never added in the simulation)
    assert sg.webster_delay_components(2000.0, 1800.0, 20.0, 60.0)["d2_s"] == math.inf


@pytest.mark.parametrize(
    "cycle,expected",
    [(35.0, 43.06), (40.0, 29.00), (45.0, 24.91), (50.0, 23.31), (57.5, 22.58), (65.0, 22.72),
     (80.0, 24.04), (100.0, 26.64), (150.0, 34.37)],
)
def test_delay_sweep_matches_the_doc_table(cycle: float, expected: float) -> None:
    assert sg.webster_mean_delay(PHASES, 12.0, cycle) == pytest.approx(expected, abs=6e-3)


def test_webster_cycle_is_within_one_percent_of_the_numeric_optimum() -> None:
    """TST-MMS-08: C_o must be within 1 % of the numerical minimum of d1 + d2 (doc: 0.09 %)."""
    star = sg.webster_numeric_optimal_cycle(PHASES, 12.0)
    assert star["cycle_s"] == pytest.approx(59.28, abs=0.02)
    assert star["mean_delay_s"] == pytest.approx(22.563, abs=1e-3)
    d_webster = sg.webster_mean_delay(PHASES, 12.0, 57.5)
    gap = (d_webster - star["mean_delay_s"]) / star["mean_delay_s"]
    assert 0.0 < gap <= 0.01
    assert gap == pytest.approx(0.0009, abs=2e-4)


# ---------------------------------------------------------------- §5.4 explicit green windows
def test_green_fraction_substep_example_from_the_doc() -> None:
    # C = 90, g = 27: the sub-step [25, 30) s sees 2 s of green out of 5 -> gamma = 0.40
    gamma = sg.green_fractions(90.0, 27.0, n_steps=18, dt_s=5.0)
    assert gamma[5] == pytest.approx(0.40)
    assert gamma[:5] == pytest.approx([1.0] * 5) and gamma[6:] == pytest.approx([0.0] * 12)


@pytest.mark.parametrize("offset", [0.0, 3.0, 17.3, 41.0, 89.9, -12.0])
@pytest.mark.parametrize("dt", [1.0, 2.5, 5.0])
def test_green_fractions_preserve_the_cycle_capacity_invariant(offset: float, dt: float) -> None:
    """TST-UNIT-06: sum_k gamma_k dt = g_i to 1e-9, whatever the offset (including wrap-around)."""
    c, g = 90.0, 27.0
    n = int(round(c / dt))
    gamma = sg.green_fractions(c, g, n_steps=n, dt_s=dt, offset_s=offset, start_time_s=13.0)
    assert sum(gamma) * dt == pytest.approx(g, abs=1e-9)
    assert all(0.0 <= x <= 1.0 for x in gamma)


def test_green_fractions_edge_cases_and_validation() -> None:
    assert sg.green_fractions(60.0, 0.0, n_steps=4, dt_s=5.0) == [0.0] * 4
    assert sg.green_fractions(60.0, 60.0, n_steps=4, dt_s=5.0) == [1.0] * 4
    with pytest.raises(ValueError):
        sg.green_fractions(60.0, 61.0, n_steps=1)
    with pytest.raises(ValueError):
        sg.green_fractions(0.0, 0.0, n_steps=1)
    # shifting the offset by a whole cycle changes nothing
    a = sg.green_fractions(60.0, 20.0, n_steps=12, dt_s=5.0, offset_s=7.0)
    b = sg.green_fractions(60.0, 20.0, n_steps=12, dt_s=5.0, offset_s=7.0 + 60.0)
    assert a == pytest.approx(b)


# ---------------------------------------------------------------- §5.5 max-pressure (phase level)
MP_PHASES = {
    "NS": [{"from": "N", "to": "yN"}, {"from": "S", "to": "yS"}],
    "EW": [{"from": "E", "to": "yE"}, {"from": "W", "to": "yW"}],
}
MP_QUEUES = {"N": 12, "S": 8, "yN": 3, "yS": 2, "E": 20, "W": 5, "yE": 10, "yW": 4}


def test_max_pressure_phase_matches_the_doc_example() -> None:
    out = sg.max_pressure_phase(MP_PHASES, MP_QUEUES)
    assert out["pressures"] == {"EW": 11.0, "NS": 15.0}  # (20-10)+(5-4) vs (12-3)+(8-2)
    assert out["selected_phase"] == "NS"  # despite East having the longest queue: downstream is full


def test_max_pressure_uses_turn_ratios_and_saturation_weights() -> None:
    queues = {"a": 10.0, "x": 4.0, "y": 8.0}
    ph = {"p": [{"from": "a", "to": "j", "s": 2.0}]}
    out = sg.max_pressure_phase(ph, queues, turn_ratios={"j": {"x": 0.25, "y": 0.75}})
    assert out["pressures"]["p"] == pytest.approx(2.0 * (10.0 - (0.25 * 4.0 + 0.75 * 8.0)))
    exit_ph = {"p": [{"from": "a", "to": None}]}
    assert sg.max_pressure_phase(exit_ph, queues)["pressures"]["p"] == 10.0  # exit link: x_j = 0
    with pytest.raises(ValueError):
        sg.max_pressure_phase(ph, queues, turn_ratios={"j": {"x": 0.7, "y": 0.7}})


def test_mp60_hysteresis_and_min_green() -> None:
    cur = "EW"  # Pi_EW = 11, Pi_NS = 15 < 1.1 * 11 ? no: 15 > 12.1 -> switches
    assert sg.max_pressure_phase(MP_PHASES, MP_QUEUES, current_phase=cur)["selected_phase"] == "NS"
    held = sg.max_pressure_phase(MP_PHASES, MP_QUEUES, current_phase=cur, hysteresis=0.5)  # 15 < 16.5
    assert held["selected_phase"] == "EW" and held["held_reason"] == "hysteresis" and not held["switched"]
    locked = sg.max_pressure_phase(MP_PHASES, MP_QUEUES, current_phase=cur, min_green_met=False)
    assert locked["selected_phase"] == "EW" and locked["held_reason"] == "min_green"
    assert sg.max_pressure_phase(MP_PHASES, MP_QUEUES, current_phase="NS")["switched"] is False


def test_max_pressure_is_deterministic_on_ties() -> None:
    ph = {"b": [{"from": "q", "to": None}], "a": [{"from": "q", "to": None}]}
    assert sg.max_pressure_phase(ph, {"q": 3.0})["selected_phase"] == "a"


# ---------------------------------------------------------------- §5.6 green wave
def test_two_way_residual_matches_the_doc_example() -> None:
    """d = (400, 600) m, v = 13.9 m/s: tau = (28.78, 43.17) s; C = 60 -> minimum mismatch (2.45, 26.33) s."""
    out = sg.green_wave_offsets([400.0, 600.0], 13.9, 60.0)
    assert out["link_travel_times_s"] == pytest.approx([28.78, 43.17], abs=5e-3)
    dev = [row["min_deviation_s"] for row in out["two_way_imbalance"]]
    assert dev == pytest.approx([2.45, 26.33], abs=5e-3)
    assert out["weighted_total_deviation_s"] == pytest.approx(28.78, abs=5e-3)


@pytest.mark.parametrize("cycle", [57.6, 60.0, 70.0, 80.0, 86.3])
def test_total_two_way_deviation_is_constant_for_cycles_between_57_6_and_86_3(cycle: float) -> None:
    """Doc: for every C in [57.6, 86.3] s the total stays 28.78 s, so changing C cannot save two-way progression."""
    out = sg.green_wave_offsets([400.0, 600.0], 13.9, cycle)
    assert out["weighted_total_deviation_s"] == pytest.approx(28.78, abs=1e-2)
    sweep = sg.green_wave_cycle_sweep([400.0, 600.0], 13.9, [cycle])
    assert sweep["best"]["weighted_total_deviation_s"] == pytest.approx(out["weighted_total_deviation_s"])


def test_one_way_offsets_follow_the_travel_time_and_split_the_error_by_priority() -> None:
    out = sg.green_wave_offsets([400.0, 600.0], 13.9, 90.0)
    assert out["node_offsets_s"][0] == 0.0 and len(out["node_offsets_s"]) == 3  # n junctions, not n links
    assert out["node_offsets_s"][1] == pytest.approx(400.0 / 13.9 % 90.0)
    assert out["node_offsets_s"][2] == pytest.approx((400.0 + 600.0) / 13.9 % 90.0)
    assert out["offsets_s"] == out["node_offsets_s"][:-1]
    for row in out["two_way_imbalance"]:
        assert row["forward_error_s"] == 0.0  # forward_priority = 1: perfect forward wave
        assert row["forward_error_s"] + row["reverse_error_s"] == pytest.approx(-(row["round_trip_s"] - round(row["round_trip_s"] / 90.0) * 90.0))
    back = sg.green_wave_offsets([400.0], 13.9, 60.0, forward_priority=0.0)
    row = back["two_way_imbalance"][0]
    assert row["reverse_error_s"] == 0.0 and row["forward_error_s"] == pytest.approx(2.45, abs=5e-3)
    # the forward error is applied to the progression offset
    assert back["node_offsets_s"][1] == pytest.approx((400.0 / 13.9 + row["forward_error_s"]) % 60.0)


def test_green_wave_validation() -> None:
    with pytest.raises(ValueError):
        sg.green_wave_offsets([100.0], 0.0, 60.0)
    with pytest.raises(ValueError):
        sg.green_wave_offsets([100.0], 10.0, 60.0, forward_priority=1.5)
    with pytest.raises(ValueError):
        sg.green_wave_offsets([-5.0], 10.0, 60.0)
    with pytest.raises(ValueError):
        sg.green_wave_offsets([100.0, 200.0], 10.0, 60.0, weights=[1.0])


# ---------------------------------------------------------------- existing plan helper stays consistent
def test_webster_plan_with_given_cycle_still_matches_closed_form() -> None:
    r = sg.webster_plan(PHASES, cycle_s=57.5, lost_time_s=12.0)
    assert [g["green_s"] for g in r["greens_s"]] == pytest.approx([26.5417, 18.9583], abs=1e-4)
    rows = sg.evaluate_plan(PHASES, r)
    assert [x["degree_of_saturation"] for x in rows] == pytest.approx([0.7582, 0.7582], abs=1e-4)
