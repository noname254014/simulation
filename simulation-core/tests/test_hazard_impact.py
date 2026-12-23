"""DOC-02 §8.6: hazard -> impact mapping and its timing rules."""

from __future__ import annotations

import pytest

import hazard_impact as hz
import impact


def test_net_closed_truth_table_and_single_writer_types() -> None:
    table = {(False, True): False, (True, True): True, (False, False): True, (True, False): True}
    for (scn, ok), expected in table.items():
        assert hz.net_closed(scn, ok) is expected
    for bad in (1, 0, None, "yes"):
        with pytest.raises(ValueError):
            hz.net_closed(bad, True)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            hz.net_closed(False, bad)  # type: ignore[arg-type]


def test_signal_outage_becomes_an_all_way_stop_and_keeps_the_depth_speed_factor() -> None:
    r = hz.signal_outage_node_factors(0.15, True, kappa_stop=0.55)
    assert r["control"] == "stop" and r["phi_q_node"] == 0.55
    assert r["phi_v"] == impact.raw_depth_impact_factors(0.15)[1]
    ok = hz.signal_outage_node_factors(0.15, False)
    assert ok["control"] == "signal" and ok["phi_q_node"] is None and ok["phi_v"] == r["phi_v"]
    for bad_k in (-0.1, 1.2, True):
        with pytest.raises(ValueError):
            hz.signal_outage_node_factors(0.0, True, kappa_stop=bad_k)
    with pytest.raises(ValueError):
        hz.signal_outage_node_factors(-0.1, True)  # negative depth
    with pytest.raises(ValueError):
        hz.signal_outage_node_factors(0.0, 1)  # type: ignore[arg-type]


def test_traction_outage_waits_for_the_ups_then_snaps_to_the_next_boundary() -> None:
    e = hz.traction_outage_event(1000.0, 900.0, 0.0, 60.0)  # disruption at 1900 s -> boundary k = 32 (1920 s)
    assert e["id"] == "EVT-MTR-01" and e["t_e"] == 1900.0
    assert e["k"] == 32 and e["t_k"] == 1920.0 and e["delay"] == pytest.approx(20.0)
    on_boundary = hz.traction_outage_event(1020.0, 900.0, 0.0, 60.0)  # exactly 1920 s
    assert on_boundary["k"] == 32 and on_boundary["delay"] == 0.0
    assert 0.0 <= e["delay"] < 60.0
    for bad in (dict(t_outage_s=-1.0, t_ups_s=1.0), dict(t_outage_s=1.0, t_ups_s=float("nan"))):
        with pytest.raises(ValueError):
            hz.traction_outage_event(t0_s=0.0, **bad)


def test_pump_outage_acts_one_step_late() -> None:
    q = [5.0, 5.0, 5.0, 5.0, 5.0, 5.0]
    flags = [False, True, True, False, False, False]
    # outage seen at steps 1 and 2 -> q = 0 at steps 2 and 3; back to nominal at step 4
    assert hz.pump_flow_series(q, flags) == [5.0, 5.0, 0.0, 0.0, 5.0, 5.0]
    assert hz.pump_flow_series([3.0], [True]) == [3.0]  # the first step cannot be affected
    with pytest.raises(ValueError):
        hz.pump_flow_series([1.0, 2.0], [True])
    with pytest.raises(ValueError):
        hz.pump_flow_series([1.0, -2.0], [False, False])
    with pytest.raises(ValueError):
        hz.pump_flow_series([1.0, 2.0], [0, 1])  # type: ignore[list-item]


def test_hazard_table_has_the_five_documented_sources_with_unique_final_writers_per_field() -> None:
    assert [r["source"] for r in hz.HAZARD_TABLE] == ["flood_depth", "power_loss_area", "power_loss_traction", "power_loss_pump", "scn_road_closure"]
    tiers = {r["source"]: r["tier"] for r in hz.HAZARD_TABLE}
    assert tiers["flood_depth"] == "T1" and tiers["scn_road_closure"] == "T1" and tiers["power_loss_pump"] == "T2"
    assert all(set(r) == {"source", "tier", "mechanism", "writes", "final_writer"} for r in hz.HAZARD_TABLE)
