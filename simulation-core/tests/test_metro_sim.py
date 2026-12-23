"""metro_sim: kinematics against the closed-form trapezoid, moving-block gap, dwell, platform queues, ledger, disruption behaviour."""

from __future__ import annotations

import math

import pytest

import metro
import metro_sim as ms


def line(positions=(0.0, 1200.0, 2400.0, 3600.0), lid="L"):
    return {"id": lid, "stations": [{"name": f"S{i}", "s_m": s} for i, s in enumerate(positions)]}


def run(m, seconds, rate=0.0, dt=1.0):
    ev = []
    for _ in range(int(seconds / dt)):
        ev += m.step(dt, [rate] * m.n)["events"]
    return ev


def test_trapezoid_time_closed_form_and_triangular_case() -> None:
    assert ms.trapezoid_time(1200.0, 22.0, 1.0, 1.0) == pytest.approx(22.0 + 22.0 + (1200.0 - 484.0) / 22.0)
    # a 300 m hop never reaches v_max: triangular profile, t = 2 sqrt(d)
    assert ms.trapezoid_time(300.0, 22.0, 1.0, 1.0) == pytest.approx(2.0 * math.sqrt(300.0))
    assert ms.trapezoid_time(1000.0, 20.0, 1.0, 2.0) == pytest.approx(20.0 + 10.0 + (1000.0 - 200.0 - 100.0) / 20.0)
    with pytest.raises(ValueError):
        ms.trapezoid_time(-1.0, 1.0, 1.0, 1.0)


def test_simulated_run_time_between_stations_matches_the_trapezoid() -> None:
    m = ms.MetroLine(line((0.0, 1200.0)), ms.TrainParams(headway_s=3600.0))
    ev = run(m, 200)
    arr = [e for e in ev if e["station"] == 1 and e["train"].startswith("L-U")]
    assert len(arr) == 1
    # find the arrival time: replay with a fresh line and record the first step with an arrival
    m2 = ms.MetroLine(line((0.0, 1200.0)), ms.TrainParams(headway_s=3600.0))
    t_arr = None
    for k in range(200):
        out = m2.step(1.0, [0.0, 0.0])
        if any(e["station"] == 1 and e["train"].startswith("L-U") for e in out["events"]):
            t_arr = m2.t
            break
    dwell0 = metro.dwell_time(0.0, 0.0)  # the spawn arrival at station 0 has an empty platform: 15 s
    expect = dwell0 + ms.trapezoid_time(1200.0, 22.0, 1.0, 1.0)
    assert t_arr == pytest.approx(expect, abs=2.5)


def test_headway_and_moving_block_gap() -> None:
    m = ms.MetroLine(line(), ms.TrainParams(headway_s=120.0, min_gap_m=300.0))
    gaps = []
    for _ in range(1500):
        m.step(1.0, [0.0] * 4)
        ups = sorted((t for t in m.trains if t.direction > 0), key=lambda t: t.s)
        gaps += [b.s - a.s for a, b in zip(ups, ups[1:])]
    assert min(gaps) >= 300.0 - 1.0  # never closer than the block gap
    ups_spawned = m._serial
    assert 1500 / 120 * 2 - 3 <= ups_spawned <= 1500 / 120 * 2 + 3  # both directions dispatch every headway
    assert all(t.v <= 22.0 + 1e-9 for t in m.trains)


def test_trains_stop_at_every_station_and_reach_the_far_terminal() -> None:
    m = ms.MetroLine(line(), ms.TrainParams(headway_s=3600.0))
    m._next_spawn[-1] = 0.0  # dispatch the opposite direction at once instead of half a headway later
    ev = run(m, 400)
    assert [e["station"] for e in ev if e["train"].startswith("L-U")] == [0, 1, 2, 3]
    down = [e["station"] for e in ev if e["train"].startswith("L-D")]
    assert down == [3, 2, 1, 0]
    assert m.trains == []  # both trains finished and left the line


def test_passenger_ledger_closes_and_capacity_is_respected() -> None:
    m = ms.MetroLine(line(), ms.TrainParams(headway_s=150.0, capacity_pax=200.0))
    for k in range(2400):
        m.step(1.0, [1.5, 0.8, 0.8, 1.5])  # heavier than the line can carry
        assert abs(m.ledger_residual()) < 1e-6
        assert all(t.onboard <= 200.0 + 1e-9 for t in m.trains)
    assert m.ledger["boarded"] > 0 and m.queued() > 0  # a standing queue builds
    fr = m.frame()
    assert any(s["overloaded"] for s in fr["stations"]) and all("density_pax_m2" in s for s in fr["stations"])


def test_dwell_grows_with_boardings() -> None:
    m = ms.MetroLine(line((0.0, 1200.0)), ms.TrainParams(headway_s=3600.0))
    m.q[0][0] = 600.0
    ev = m.step(1.0, [0.0, 0.0])["events"] + run(m, 3)
    first = [e for e in ev if e["station"] == 0][0]
    assert first["boarded"] == pytest.approx(600.0) and first["dwell_s"] == pytest.approx(metro.dwell_time(600.0, 0.0))
    assert first["dwell_s"] == 90.0  # clamped by tau_max


def test_suspension_stops_dispatch_unloads_and_diverts_then_recovers() -> None:
    m = ms.MetroLine(line(), ms.TrainParams(headway_s=100.0, divert_share=0.4))
    run(m, 300, rate=1.0)
    eff = m.set_status("suspended", blocked=[1, 2])
    assert eff["blocked"] == [1, 2] and m.status == "suspended"
    served = m.ledger["boarded"]
    spawned = m._serial
    div0 = m.ledger["diverted"]
    run(m, 600, rate=1.0)
    assert m._serial == spawned  # nothing is dispatched during the suspension
    assert m.ledger["diverted"] - div0 == pytest.approx(0.4 * 1.0 * 600 * 2)  # 40 % of the arrivals at the two blocked stations
    assert abs(m.ledger_residual()) < 1e-6
    # blocked platforms keep accumulating at the undiverted share of lambda (metro_ops.suspended_accumulation)
    assert m.q[1][0] + m.q[1][1] > 0
    m.set_status("normal")
    run(m, 900, rate=1.0)
    assert m._serial > spawned and m.ledger["boarded"] > served
    assert abs(m.ledger_residual()) < 1e-6
    m.set_status("closed")
    assert not m._service() and m.blocked == set(range(4))
    m.set_status("degraded", eta=2.0)
    assert m._headway() == pytest.approx(200.0)


def test_validation_errors() -> None:
    with pytest.raises(ValueError):
        ms.MetroLine(line((0.0,)))
    with pytest.raises(ValueError):
        ms.MetroLine(line((0.0, 500.0, 400.0)))
    with pytest.raises(ValueError):
        ms.TrainParams(v_max_mps=-1.0)
    with pytest.raises(ValueError):
        ms.TrainParams(divert_share=1.5)
    m = ms.MetroLine(line())
    with pytest.raises(ValueError):
        m.step(0.0, [0.0] * 4)
    with pytest.raises(ValueError):
        m.step(1.0, [0.0] * 3)
    with pytest.raises(ValueError):
        m.step(1.0, [0.0, 0.0, float("nan"), 0.0])
    with pytest.raises(ValueError):
        m.set_status("suspended")
    with pytest.raises(ValueError):
        m.set_status("exploded")
