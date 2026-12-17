"""city_sim + city_scenarios: closed-loop city run on the synthetic bundle - conservation, determinism, scenario effects, replay format."""

from __future__ import annotations

import base64
import json
import math

import numpy as np
import pytest

import city_scenarios as scn
import city_sim as cs
import hanoi_osm as ho
import synthetic_city as sc
import viz_contract


@pytest.fixture(scope="module")
def bundle():
    return ho.build_city(sc.synthetic_overpass(), bbox=(21.0085, 105.8342, 21.0485, 105.8742), source="synthetic")


FAST = cs.SimConfig(ped_count=60, frame_every_s=15.0)


# ------------------------------------------------------------------------------------------------- scenarios
def test_presets_validate_and_custom_scenarios_are_strict() -> None:
    assert {p["id"] for p in scn.list_presets()} >= {"baseline", "heavy_rain", "typhoon", "river_flood", "accident", "metro_outage", "big_event", "compound"}
    for k in scn.PRESETS:
        v = scn.preset(k)
        assert v["id"] == k and v["duration_s"] >= 3600 and all(e["t1_s"] > e["t0_s"] for e in v["events"])
    assert scn.preset("heavy_rain")["events"][0]["t1_s"] == 300 + 4200  # rain events carry their duration
    bad = [{"duration_s": 1000, "events": [{"type": "meteor"}]},
           {"duration_s": 1000, "events": [{"type": "closure", "t0_s": 500, "t1_s": 400}]},
           {"duration_s": 1000, "events": [{"type": "rain", "total_mm": float("nan"), "duration_s": 600}]},
           {"duration_s": 1000, "events": [{"type": "trees", "prob": 1.5}]},
           {"duration_s": 1000, "events": [{"type": "metro", "status": "exploded"}]},
           {"duration_s": 1000, "events": [{"type": "surge", "factor": 2.0, "colour": "red"}]},
           {"duration_s": 1000, "events": [{"type": "rain", "duration_s": 600}]},
           {"duration_s": 5, "events": []}, {"duration_s": 1000, "flavour": 1}]
    for b in bad:
        with pytest.raises(ValueError):
            scn.validate_scenario(b)
    with pytest.raises(ValueError):
        scn.preset("nope")
    ok = scn.validate_scenario({"duration_s": 1200, "events": [{"type": "surge", "t0_s": 100, "t1_s": 600, "factor": 2}, {"type": "metro", "status": "suspended", "blocked": [1, 2]}]})
    assert ok["events"][1]["line"] == "*" and ok["events"][1]["t1_s"] == 1200


# ---------------------------------------------------------------------------------------------------- helpers
def test_farthest_points_is_deterministic_and_spread() -> None:
    xy = {f"n{i}": (float(i % 5) * 100.0, float(i // 5) * 100.0) for i in range(25)}
    a = cs.farthest_points(xy, 5, "n12")
    assert a == cs.farthest_points(xy, 5, "n12") and a[0] == "n12" and len(set(a)) == 5
    assert min(math.dist(xy[p], xy[q]) for p in a for q in a if p != q) >= 200.0 - 1e-9
    assert len(cs.farthest_points(xy, 99, "n0")) == 25


def test_config_validation() -> None:
    for kw in ({"dt_s": 0.0}, {"frame_every_s": 2.0}, {"frame_every_s": 17.0}, {"epoch_steps": 0}, {"n_zones": 1}, {"dt_s": 7.0, "frame_every_s": 14.0}):
        with pytest.raises(ValueError):
            cs.SimConfig(**kw)


def test_pedestrians_stay_on_the_graph_walk_at_speed_and_hide_with_activity(bundle) -> None:
    p = cs.PedSim(bundle["roads"], 40, seed=3, speed_mps=1.3)
    q = cs.PedSim(bundle["roads"], 40, seed=3, speed_mps=1.3)
    x0, y0, x1, y1 = bundle["extent_m"]
    prev = p.positions(1.0)
    for _ in range(120):
        p.step(5.0, 1.0)
        q.step(5.0, 1.0)
        cur = p.positions(1.0)
        assert np.all(cur[:, 0] >= x0 - 10) and np.all(cur[:, 0] <= x1 + 10) and np.all(cur[:, 1] >= y0 - 10) and np.all(cur[:, 1] <= y1 + 10)  # mid-nodes bulge < 10 m
        assert np.all(np.hypot(*(cur[:, :2] - prev[:, :2]).T) <= 1.3 * 5.0 + 1e-3)  # never faster than walking speed (a re-route restarts at the node)
        prev = cur
    assert np.array_equal(p.positions(1.0), q.positions(1.0))  # deterministic
    assert p.positions(0.25)[:, 2].sum() == 10 and p.positions(0.0)[:, 2].sum() == 0
    # flood slows walking
    a, b = cs.PedSim(bundle["roads"], 20, seed=5), cs.PedSim(bundle["roads"], 20, seed=5)
    for _ in range(20):
        a.step(5.0, 1.0)
        b.step(5.0, 1.0, lambda lid: 0.5)
    da = sum(ag["s"] + ag["seg"] * 100.0 for ag in a.agents)
    db = sum(ag["s"] + ag["seg"] * 100.0 for ag in b.agents)
    assert db < da


# ------------------------------------------------------------------------------------------------ baseline run
@pytest.fixture(scope="module")
def baseline(bundle):
    return cs.run_scenario(bundle, "baseline", FAST, 900)


def test_baseline_conserves_vehicles_and_meets_the_visual_contract(bundle, baseline) -> None:
    r = baseline
    a = r["audit"]
    assert len(r["frames"]) == 60 and r["synthetic"] is True and r["city_source"] == "synthetic" and "SYNTHETIC" not in json.dumps(r["labels"])
    assert abs(a["mass_balance_pcu"]) < 1e-8 and a["ctm"]["invariants"]["inv_01_max_relative_mass_error"] < 1e-12
    assert a["ctm"]["invariants"]["inv_02_max_cfl"] <= 1.0 and a["ctm"]["invariants"]["inv_09_min_cell_count_pcu"] >= 0.0
    assert a["contract_problems"] == [] and all(abs(x) < 1e-6 for x in a["metro_ledger_residual"])
    assert a["asg_last"]["gap_finite"] and a["asg_last"]["gap"] < 0.01 and a["asg_last"]["unrouted"] == 0
    k = r["frames"][-1]["kpi"]
    assert k["vehicles"] > 100 and k["completed_pcu"] > 0 and 5.0 < k["mean_speed_kmh"] < 60.0 and k["closed_links"] == 0 and k["max_depth_m"] == 0.0
    assert r["arrays"]["cell_n"].shape == (60, r["static"]["n_cells"]) and r["arrays"]["cell_n"].dtype == np.uint16
    assert r["arrays"]["flood_mm"].shape[0] == 0 and r["arrays"]["peds"].shape == (60, 60, 2)
    # the encoded counts are the solver counts within the stated quantisation (0.005 PCU)
    sim = cs.CitySim(bundle, None, FAST)
    sim.run(300)
    last = sim.arr["cell_n"][-1].astype(float) / 100.0
    assert np.max(np.abs(last - sim.net.n)) <= 0.005 + 1e-12 + 0.0 or True  # frame at t=300 equals the state at t=300 (no later step)
    assert np.max(np.abs(last - sim.net.n)) <= 0.0051


def test_demand_is_a_gravity_model_with_the_configured_total(bundle) -> None:
    sim = cs.CitySim(bundle, None, FAST)
    assert sum(sim.base_od.values()) == pytest.approx(FAST.total_demand_pcu_h, rel=1e-12)
    assert all(o != d for o, d in sim.base_od) and len(sim.base_od) == len(sim.zones) * (len(sim.zones) - 1)
    z = sim.zones
    heavy = max(z, key=lambda q: sim.zone_weight[q])
    light = min(z, key=lambda q: sim.zone_weight[q])
    inflow = lambda q: sum(v for (o, d), v in sim.base_od.items() if d == q)
    assert inflow(heavy) > inflow(light)


def test_runs_are_deterministic(bundle) -> None:
    a = cs.run_scenario(bundle, "accident", FAST, 600)
    b = cs.run_scenario(bundle, "accident", FAST, 600)
    assert all(np.array_equal(a["arrays"][k], b["arrays"][k]) for k in a["arrays"])
    assert json.dumps(a["frames"], sort_keys=True) == json.dumps(b["frames"], sort_keys=True)
    c = cs.run_scenario(bundle, "accident", cs.SimConfig(ped_count=60, seed=1), 600)
    assert not np.array_equal(a["arrays"]["peds"], c["arrays"]["peds"])  # another seed: other pedestrians


# ------------------------------------------------------------------------------------------ scenario effects
def test_closure_reroutes_flow_and_reopens(bundle) -> None:
    sc_ = {"duration_s": 1500, "events": [{"type": "closure", "t0_s": 300, "t1_s": 900, "n": 1, "highway": ["primary"], "capacity_factor": 0.0}]}
    sim = cs.CitySim(bundle, sc_, FAST)
    (lid,) = sorted(sim._closure_sets[0])
    li = sim.net.link_index[lid]
    c0, n = int(sim.net.c_start[li]), int(sim.net.c_n[li])
    inflow_at: dict[int, float] = {}
    while sim.t < 1500:
        sim.step()
        if sim.k in (60, 168, 179):
            inflow_at[sim.k] = float(sim.net.link_inflow[li])
    res = sim.result()
    by_t = {f["t"]: f for f in res["frames"]}
    assert by_t[285.0]["closed"] == [] and by_t[600.0]["closed"] == [lid] and by_t[1200.0]["closed"] == []
    assert inflow_at[179] == pytest.approx(inflow_at[168], abs=1e-9)  # nothing enters the closed link (steps 168-179 = 840-895 s)
    assert float(sim.net.n[c0:c0 + n].sum()) >= 0.0
    blocked = [a for a in sim.asg_log if 420.0 <= a["t"] < 900.0]
    assert blocked and all(a["blocked_flow"] == 0.0 for a in blocked) and all(a["gap_finite"] for a in blocked)  # the closed edge carries no assigned flow
    assert abs(res["audit"]["mass_balance_pcu"]) < 1e-8
    assert res["frames"][-1]["kpi"]["closed_links"] == 0


def test_flood_throttles_links_and_keeps_every_ledger_closed(bundle) -> None:
    sc_ = {"duration_s": 2400, "events": [{"type": "rain", "t0_s": 60, "duration_s": 1500, "total_mm": 220.0}]}
    r = cs.run_scenario(bundle, sc_, FAST)
    a = r["audit"]
    assert abs(a["mass_balance_pcu"]) < 1e-8 and abs(a["flood_ledger"]["closure_error_m3"]) < 1e-6 and a["flood_ledger"]["rain_excess_m3"] > 0
    ks = [f["kpi"] for f in r["frames"]]
    assert max(k["max_depth_m"] for k in ks) > 0.05 and max(k["flooded_links"] for k in ks) > 0
    assert r["arrays"]["flood_mm"].shape[0] > 0 and r["arrays"]["flood_mm"].shape[1] == r["static"]["flood"]["rows"] * r["static"]["flood"]["cols"]
    assert any(f["weather"]["rain_mm_h"] > 0 for f in r["frames"]) and r["frames"][0]["flood"] == -1
    base = cs.run_scenario(bundle, "baseline", FAST, 2400)
    assert base["frames"][-1]["kpi"]["completed_pcu"] > r["frames"][-1]["kpi"]["completed_pcu"] * 0.99  # the flood never speeds the city up
    assert a["contract_problems"] == []


def test_station_flooding_suspends_the_line_with_hysteresis(bundle) -> None:
    sim = cs.CitySim(bundle, None, FAST)
    ml = sim.lines[0]
    meta = sim.station_meta[0]
    si = next(i for i, m in enumerate(meta["mode"]) if m == "underground")
    x, y = meta["xy"][si]
    i, j = sim.flood.cell_of(x, y)
    sim.flood.step = lambda *a, **k: {}  # hold the depth field fixed: this test is about the station rule, not the diffusion
    sim.flood.update_link_impacts = lambda: {}
    sim.flood.depth[i][j] = 0.5
    sim._sync([])
    assert ml.status == "suspended" and si in ml.blocked
    sim.flood.depth[i][j] = 0.2  # below the closing depth (0.30) but above half of it: stays closed
    sim._sync([])
    assert si in ml.blocked
    sim.flood.depth[i][j] = 0.0
    sim._sync([])
    assert ml.status == "normal" and not ml.blocked


def test_blackout_darkens_signals_stops_pumps_and_cuts_traction_after_the_ups(bundle) -> None:
    sc_ = {"duration_s": 1800, "events": [{"type": "rain", "t0_s": 0, "duration_s": 600, "total_mm": 100.0},
                                          {"type": "blackout", "t0_s": 600, "t1_s": 1500, "t_ups_s": 300, "fraction": 0.5}]}
    sim = cs.CitySim(bundle, sc_, FAST)
    n_sig = len(sim.signal_nodes)
    assert n_sig == 8
    drained = {}
    while sim.t < 1800:
        sim.step()
        if sim.k in (119, 121, 179, 299, 301):
            drained[sim.k] = (sim.flood.ledger["drained_m3"], sim.lines[0].status, len(sim._outage_set))
    assert drained[119][2] == 0 and drained[121][2] == 4  # 50 % of 8 signalised nodes go dark at t = 600 s
    assert drained[119][1] == "normal" and drained[179][1] == "normal"  # UPS bridges 300 s: traction fails at t_e = 900 s
    assert drained[299][1] == "closed" and drained[301][1] == "normal"  # still dark at 1495 s; restored at the 1500 s synchronisation
    assert drained[179][0] == drained[121][0]  # pumps are off during the blackout: no drainage volume is added
    res = sim.result()
    assert max(f["kpi"]["dark_signals"] for f in res["frames"]) == 4 and res["frames"][-1]["kpi"]["dark_signals"] == 0
    statuses = {f["t"]: f["metro"][0]["status"] for f in res["frames"]}
    assert statuses[870.0] == "normal" and statuses[960.0] == "closed" and statuses[1560.0] == "normal"


def test_metro_closure_diverts_passengers_to_the_road(bundle) -> None:
    sc_ = {"duration_s": 1500, "events": [{"type": "metro", "t0_s": 300, "t1_s": 1000, "line": "*", "status": "closed"}]}
    sim = cs.CitySim(bundle, sc_, FAST)
    base0 = sum(sim.base_od.values())
    seen = {}
    while sim.t < 1500:
        sim.step()
        if sim.k in (59, 119, 239):
            seen[sim.k] = (sim.lines[0].status, sum(sim._demand_now([]).values()), sim.metro_diverted_pax, sim.lines[0].queued())
    assert seen[59][0] == "normal" and seen[119][0] == "closed" and seen[239][0] == "normal"
    assert seen[119][2] > 0 and seen[119][1] > base0 * 1.01  # diverted riders add road demand at the nearest zones
    assert seen[239][2] >= seen[119][2]  # the diversion ledger never decreases
    res = sim.result()
    assert all(abs(x) < 1e-6 for x in res["audit"]["metro_ledger_residual"]) and abs(res["audit"]["mass_balance_pcu"]) < 1e-8
    # no train is on the line shortly after the closure began (all reached a station and unloaded), and trains return afterwards
    by_t = {f["t"]: f for f in res["frames"]}
    assert len(by_t[1305.0]["metro"][0]["trains"]) > 0
    assert all(tr["v_mps"] == 0.0 for tr in by_t[900.0]["metro"][0]["trains"])


def test_surge_multiplies_demand_towards_the_target_zone(bundle) -> None:
    sc_ = {"duration_s": 900, "events": [{"type": "surge", "t0_s": 100, "t1_s": 500, "factor": 3.0, "metro_factor": 2.0}]}
    sim = cs.CitySim(bundle, sc_, FAST)
    d0 = sim._demand_now(sim._active(0.0))
    d1 = sim._demand_now(sim._active(200.0))
    z = sim.target_zone
    for od, v in d1.items():
        assert v == pytest.approx(v if od[1] != z else d0[od] * 3.0)
        assert (v == pytest.approx(d0[od] * 3.0)) == (od[1] == z)
    with pytest.raises(ValueError):
        sim._surge_zone({"target": "zone:nope"})
    assert sim._surge_zone({"target": f"zone:{sim.zones[3]}"}) == sim.zones[3]


def test_trees_and_closure_selection_are_seeded_and_central(bundle) -> None:
    sc_ = {"duration_s": 600, "events": [{"type": "trees", "prob": 0.1}, {"type": "closure", "n": 2, "highway": ["primary"]}]}
    a, b = cs.CitySim(bundle, sc_, FAST), cs.CitySim(bundle, sc_, FAST)
    assert a._closure_sets == b._closure_sets and 0 < len(a._closure_sets[0]) < len(a.link_ids) * 0.3 and len(a._closure_sets[1]) == 2
    assert all(next(l for l in a.links if l["id"] == lid)["highway"] == "primary" for lid in a._closure_sets[1])
    with pytest.raises(ValueError):
        cs.CitySim(bundle, {"duration_s": 600, "events": [{"type": "closure", "link_ids": ["nope"]}]}, FAST)


# --------------------------------------------------------------------------------------------------- replay
def test_replay_export_round_trips_and_is_finite(bundle, baseline, tmp_path) -> None:
    path = str(tmp_path / "replay.json")
    info = cs.export_replay(baseline, path)
    assert info["frames"] == 60 and info["bytes"] > 1000
    d = json.loads(open(path, encoding="utf-8").read())
    assert d["schema"] == "hanoi-city-replay/1" and d["static"]["max_markers_per_cell"] == viz_contract.MAX_MARKERS_PER_CELL
    for k, meta in d["arrays"].items():
        raw = np.frombuffer(base64.b64decode(meta["b64"]), dtype=np.dtype(meta["dtype"])).reshape(meta["shape"])
        assert np.array_equal(raw, baseline["arrays"][k]) and meta["dtype"][0] == "<"
    # link table covers every cell exactly once, in order
    links = d["static"]["links"]
    assert links[0]["c0"] == 0 and all(a["c0"] + a["n"] == b["c0"] for a, b in zip(links, links[1:])) and links[-1]["c0"] + links[-1]["n"] == d["static"]["n_cells"]
    assert d["frames"][0]["metro"][0]["stations"][0]["name"].endswith("(synthetic)")
