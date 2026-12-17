"""CTM core verification: node model, conservation, contract (MATH_AND_PHYSICS §9.3, §16.1, §16.3)."""

from __future__ import annotations

import json
import math
import random

import pytest

import simulator as sim

BASE = {"seed": 7, "duration_minutes": 60, "demand_pcu_per_hour": 2600}


# ---------------------------------------------------------------- node model (property based)
def test_waterfill_is_weighted_max_min_fair() -> None:
    # caps (1, 10, 10), equal weights, total 12 -> user 1 saturates at 1, rest split 5.5 / 5.5
    assert sim._waterfill([1.0, 10.0, 10.0], [1.0, 1.0, 1.0], 12.0) == pytest.approx([1.0, 5.5, 5.5])
    # weights 1:3, no saturation
    assert sim._waterfill([10.0, 10.0], [1.0, 3.0], 8.0) == pytest.approx([2.0, 6.0])
    # total larger than demand -> everybody gets their cap
    assert sim._waterfill([1.0, 2.0], [1.0, 1.0], 100.0) == pytest.approx([1.0, 2.0])
    assert sim._waterfill([0.0, 2.0], [1.0, 1.0], 1.0) == pytest.approx([0.0, 1.0])


@pytest.mark.parametrize("seed", range(40))
def test_node_flows_respect_capacity_conservation_and_fifo(seed: int) -> None:
    rng = random.Random(seed)
    n_in, n_out = rng.randint(1, 4), rng.randint(1, 4)
    sending = [rng.choice([0.0, rng.random() * 5.0]) for _ in range(n_in)]
    receiving = [rng.choice([0.0, rng.random() * 5.0]) for _ in range(n_out)]
    prop = []
    for _ in range(n_in):
        w = [rng.random() for _ in range(n_out)]
        s = sum(w)
        prop.append([x / s for x in w])
    prio = [0.2 + rng.random() for _ in range(n_in)]
    inc, mov = sim._node_flows(sending, receiving, prop, prio)
    for i in range(n_in):
        assert -1e-12 <= inc[i] <= sending[i] + 1e-12  # cannot send more than demand
        assert math.fsum(mov[i]) == pytest.approx(inc[i], abs=1e-12)  # movements add up
        for o in range(n_out):  # FIFO: turning split identical to the demand split
            assert mov[i][o] == pytest.approx(prop[i][o] * inc[i], abs=1e-12)
    for o in range(n_out):  # receiving capacity never exceeded
        assert math.fsum(mov[i][o] for i in range(n_in)) <= receiving[o] + 1e-12


def test_node_flows_reject_bad_input() -> None:
    with pytest.raises(ValueError):
        sim._node_flows([1.0], [1.0, 1.0], [[0.7, 0.7]], [1.0])  # row does not sum to one
    with pytest.raises(ValueError):
        sim._node_flows([-1.0], [1.0], [[1.0]], [1.0])
    with pytest.raises(ValueError):
        sim._node_flows([1.0], [1.0], [[1.0]], [0.0])


# ---------------------------------------------------------------- CTM conservation / physics
def test_ctm_bottleneck_builds_a_queue_and_conserves_vehicles() -> None:
    cells = [
        {"capacity_per_step": 1.0, "storage": 4.0, "lambda": 0.5, "omega": 0.5, "capacity_factor": 1.0,
         "speed_factor": 1.0}
        for _ in range(4)
    ]
    steps = 120
    out = sim._simulate_ctm(cells, [0.9] * steps, [0.3] * steps, 5.0, 100.0, buffer_origin_demand=True)
    assert out["invariants"]["inv_09_min_cell_count_pcu"] >= -1e-10
    assert out["invariants"]["inv_06_max_storage_excess_pcu"] <= 1e-8
    assert out["invariants"]["inv_02_max_cfl"] <= 1.0
    assert abs(out["mass_balance_error"]) < 1e-9
    assert out["total_outflow"] == pytest.approx(0.3 * steps, rel=1e-9) or out["total_outflow"] <= 0.3 * steps + 1e-9
    assert out["origin_queue"] > 0.0  # demand 0.9 > exit 0.3: the queue spills back to the origin
    assert all(c <= 4.0 + 1e-8 for c in out["counts"])


def test_ctm_free_flow_passes_demand_through_without_queue() -> None:
    cells = [{"capacity_per_step": 1.0, "storage": 4.0, "lambda": 0.5, "omega": 0.5, "capacity_factor": 1.0,
              "speed_factor": 1.0} for _ in range(3)]
    steps = 200
    out = sim._simulate_ctm(cells, [0.2] * steps, [math.inf] * steps, 5.0, 100.0, buffer_origin_demand=True)
    assert out["origin_queue"] == pytest.approx(0.0, abs=1e-12)
    assert out["total_outflow"] == pytest.approx(out["total_inflow"] - sum(out["counts"]), abs=1e-9)
    assert out["total_inflow"] == pytest.approx(0.2 * steps, rel=1e-12)


def test_ctm_cfl_violation_and_bad_schedule_are_rejected() -> None:
    cell = {"capacity_per_step": 1.0, "storage": 4.0, "lambda": 1.2, "omega": 0.5}
    with pytest.raises(RuntimeError):
        sim._simulate_ctm([cell], [0.1], [1.0], 5.0, 100.0)
    ok = {"capacity_per_step": 1.0, "storage": 4.0, "lambda": 0.5, "omega": 0.5}
    with pytest.raises(ValueError):
        sim._simulate_ctm([ok], [0.1, 0.1], [1.0], 5.0, 100.0)  # misaligned schedules
    with pytest.raises(ValueError):
        sim._simulate_ctm([ok], [-0.1], [1.0], 5.0, 100.0)


# ---------------------------------------------------------------- scenario contract
def test_run_scenario_is_deterministic_and_seed_sensitive() -> None:
    a = sim.run_scenario(dict(BASE))
    b = sim.run_scenario(dict(BASE))
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    assert a["baseline"]["output_sha256"] == b["baseline"]["output_sha256"]
    c = sim.run_scenario({**BASE, "seed": 8})
    assert c["baseline"]["output_sha256"] != a["baseline"]["output_sha256"]


def test_cell_states_satisfy_the_viewer_contract() -> None:
    r = sim.run_scenario({**BASE, "demand_pcu_per_hour": 4200, "rainfall_intensity_mm_per_hour": 90,
                          "couple_flood_to_traffic": True})
    series = r["baseline"]["series"]
    assert [p["minute"] for p in series] == sorted(p["minute"] for p in series)
    for p in series:
        cells = p["cell_states"]
        assert math.fsum(c["count_pcu"] for c in cells) == pytest.approx(p["vehicles_in_network"], abs=1e-9)
        for c in cells:
            for key, value in c.items():
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    assert math.isfinite(value)
            assert 0.0 <= c["occupancy_ratio"] <= 1.0 + 1e-9
            assert c["count_pcu"] >= 0.0
        assert p["origin_queue_pcu"] >= 0.0  # reported separately from the in-network vehicles


def test_conservation_metrics_close() -> None:
    m = sim.run_scenario(dict(BASE))["baseline"]["metrics"]
    assert m["requested_pcu"] == pytest.approx(m["entered_pcu"] + m["origin_queue_pcu"], rel=1e-9)
    assert m["entered_pcu"] == pytest.approx(m["exited_pcu"] + m["remaining_pcu"], rel=1e-9)
    assert abs(m["mass_balance_error_pcu"]) < 1e-6


def test_closing_a_link_blocks_the_corridor_and_alternative_applies_the_demand_reduction() -> None:
    base = sim.run_scenario(dict(BASE))["baseline"]["metrics"]
    closed = sim.run_scenario({**BASE, "closed_link_id": "edge-02"})["baseline"]["metrics"]
    r20 = sim.run_scenario({**BASE, "demand_reduction_percent": 20})
    assert r20["baseline"]["metrics"] == base  # the baseline never includes the reduction
    reduced = r20["alternative"]["metrics"]
    assert closed["entered_pcu"] < base["entered_pcu"]
    assert closed["origin_queue_pcu"] > base["origin_queue_pcu"]
    assert reduced["requested_pcu"] == pytest.approx(0.8 * base["requested_pcu"], rel=1e-9)


@pytest.mark.parametrize(
    "bad",
    [
        {"closed_link_id": "edge-99"},
        {"duration_minutes": 0},
        {"demand_pcu_per_hour": -5},
        {"demand_reduction_percent": 101},
        {"unknown_field": 1},
        {"rainfall_intensity_mm_per_hour": 9999},
    ],
)
def test_invalid_scenarios_are_rejected(bad: dict) -> None:
    with pytest.raises((ValueError, KeyError, TypeError)):
        sim.run_scenario({**BASE, **bad})
