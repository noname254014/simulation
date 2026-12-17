"""General-network CTM (DOC-02 §3.2-§3.4, §3.9, §18): equivalence with the production CTM, junction/control/impact behaviour, ledger."""

from __future__ import annotations

import math
import random

import numpy as np
import pytest

import network_ctm as nc
import node_model
import simulator as sim
import viz_contract


def L(i, a, b, lanes=2, length=600.0, vf=13.9, cap=1800.0, rj=150.0, **kw):
    return {"id": i, "from_node": a, "to_node": b, "lanes": lanes, "length_m": length, "free_speed_mps": vf,
            "capacity_pcu_per_hour_per_lane": cap, "jam_density_pcu_per_km_per_lane": rj, **kw}


def chain(n=3, **kw):
    links = [L(f"e{i}", f"n{i}", f"n{i + 1}", **kw) for i in range(n)]
    return nc.CtmNetwork(links, [{"id": "n0", "origin": True}, {"id": f"n{n}", "sink": True}])


# ------------------------------------------------------------------------------ equivalence with production
def test_reproduces_the_production_ctm_on_the_demo_corridor() -> None:
    links = sim.NETWORK["links"]
    net = nc.CtmNetwork(links, [{"id": "origin", "origin": True}, {"id": "sink", "sink": True}], dt_s=float(sim.STEP_SECONDS), cell_length_m=float(sim.CELL_LENGTH_M))
    cells = []
    for li, link in enumerate(links):
        fs, cd, jd, bw = sim._triangular_parameters(link)
        lanes = int(link["lanes"])
        for off in range(round(link["length_m"] / sim.CELL_LENGTH_M)):
            cells.append({"link_index": li, "is_link_entry": off == 0, "count": 0.0, "lanes": lanes, "critical_density": cd, "jam_density": jd,
                          "capacity_per_step": float(link["capacity_pcu_per_hour_per_lane"]) * lanes * sim.STEP_SECONDS / 3600,
                          "storage": jd * sim.CELL_LENGTH_M * lanes, "lambda": fs * sim.STEP_SECONDS / sim.CELL_LENGTH_M,
                          "omega": bw * sim.STEP_SECONDS / sim.CELL_LENGTH_M, "capacity_factor": 1.0, "speed_factor": 1.0,
                          "free_speed": fs, "backward_wave_speed": bw})
    steps = 120
    rate_h = [4200.0 * (0.9 + 0.2 * ((s * 37) % 11) / 10) for s in range(steps)]  # an over-capacity, uneven demand
    ref = sim._simulate_ctm(cells, [r * sim.STEP_SECONDS / 3600 for r in rate_h], [math.inf] * steps, float(sim.STEP_SECONDS),
                            float(sim.CELL_LENGTH_M), buffer_origin_demand=True, topology=sim._network_ctm_topology(cells))
    for r in rate_h:
        net.step({"origin": r / 3600.0})
    assert net.n.tolist() == pytest.approx(ref["counts"], abs=1e-10)
    assert net.queue["origin"] == pytest.approx(ref["origin_queue"], abs=1e-9)
    assert net.cum_outflow == pytest.approx(ref["total_outflow"], abs=1e-9)
    assert net.cum_inflow == pytest.approx(ref["total_inflow"], abs=1e-9)
    assert ref["origin_queue"] > 0.0  # the comparison includes the congested, spilled-back regime


def test_cell_speed_matches_the_production_formula() -> None:
    links = sim.NETWORK["links"]
    net = nc.CtmNetwork(links, [{"id": "origin", "origin": True}, {"id": "sink", "sink": True}], dt_s=float(sim.STEP_SECONDS), cell_length_m=float(sim.CELL_LENGTH_M))
    for _ in range(80):
        net.step({"origin": 5000.0 / 3600.0})
    net.set_factors("edge-02", capacity=0.5, speed=0.8)
    for _ in range(20):
        net.step({"origin": 5000.0 / 3600.0})
    fs, cd, jd, bw = sim._triangular_parameters(links[0])
    for c in range(net.n_cells):
        cell = {"lanes": int(net.lanes[c]), "critical_density": cd, "jam_density": jd, "free_speed": fs, "backward_wave_speed": bw,
                "capacity_factor": 1.0}
        ref = sim._cell_speed_kmh(cell, float(net.n[c]), capacity_factor=float(net.cap_f[c]), speed_factor=float(net.spd_f[c]))
        assert net.cell_speed_kmh()[c] == pytest.approx(ref, rel=1e-12)


# --------------------------------------------------------------------------------------------------- physics
def test_free_flow_throughput_equals_demand_and_density_is_q_over_vf() -> None:
    net = chain(3)
    q = 1000.0 / 3600.0  # PCU/s, far below capacity (2 lanes x 1800 /h)
    for _ in range(200):
        net.step({"n0": q})
    last = net.step({"n0": q})
    assert last["outflow"] == pytest.approx(q * net.dt, rel=1e-9)
    rho_per_lane = q / 2 / 13.9  # PCU/m/lane
    for c in range(net.n_cells):
        assert net.n[c] / (net.lanes[c] * net.dx[c]) == pytest.approx(rho_per_lane, rel=1e-6)
    assert net.queue["n0"] == 0.0


def test_lane_drop_bottleneck_queues_upstream_and_discharges_at_capacity() -> None:
    links = [L("a", "n0", "n1", lanes=3), L("b", "n1", "n2", lanes=1), L("c", "n2", "n3", lanes=3)]
    net = nc.CtmNetwork(links, [{"id": "n0", "origin": True}, {"id": "n3", "sink": True}])
    for _ in range(300):
        net.step({"n0": 3000.0 / 3600.0})  # more than the 1 x 1800 /h bottleneck
    out = [net.step({"n0": 3000.0 / 3600.0})["outflow"] for _ in range(30)]
    assert np.mean(out) == pytest.approx(1800.0 * net.dt / 3600.0, rel=0.02)  # bottleneck capacity per step
    assert net.queue["n0"] > 0.0  # the queue reached the origin (spillback)
    occ = [c["occupancy_ratio"] for c in net.cell_states() if c["link_id"] == "a"]
    assert min(occ) > 0.5  # every cell of the 3-lane approach is congested (critical occupancy is 0.24)


def test_merge_shares_the_receiving_capacity_by_priority_weights() -> None:
    links = [L("a", "o1", "m", lanes=1), L("b", "o2", "m", lanes=1), L("c", "m", "s", lanes=1)]
    nodes = [{"id": "o1", "origin": True}, {"id": "o2", "origin": True}, {"id": "s", "sink": True}, {"id": "m", "priorities": {"a": 3.0, "b": 1.0}}]
    net = nc.CtmNetwork(links, nodes)
    for _ in range(600):
        net.step({"o1": 1800.0 / 3600.0, "o2": 1800.0 / 3600.0})
    a0, b0 = net.link_outflow[0], net.link_outflow[1]
    for _ in range(100):
        net.step({"o1": 1800.0 / 3600.0, "o2": 1800.0 / 3600.0})
    da, db = net.link_outflow[0] - a0, net.link_outflow[1] - b0
    assert da / db == pytest.approx(3.0, rel=0.05)  # priority ratio when the merge saturates
    assert (da + db) / 100 == pytest.approx(1800.0 * net.dt / 3600.0, rel=0.02)


def test_diverge_splits_by_turning_ratios_and_counts_both_sinks() -> None:
    links = [L("in", "o", "d", lanes=2), L("up", "d", "s1", lanes=2), L("dn", "d", "s2", lanes=2)]
    net = nc.CtmNetwork(links, [{"id": "o", "origin": True}, {"id": "s1", "sink": True}, {"id": "s2", "sink": True}])
    net.set_routing({"in": {"up": 0.7, "dn": 0.3}, "up": {None: 1.0}, "dn": {None: 1.0}})
    for _ in range(400):
        net.step({"o": 1500.0 / 3600.0})
    assert net.link_inflow[1] / net.link_inflow[2] == pytest.approx(7.0 / 3.0, rel=1e-6)
    rep = net.report()
    assert rep["invariants"]["inv_01_max_relative_mass_error"] < 1e-12


def test_routing_from_paths_two_od_pairs_share_a_link() -> None:
    links = [L("x", "o1", "j"), L("y", "o2", "j"), L("z", "j", "d1"), L("w", "j", "d2")]
    net = nc.CtmNetwork(links, [{"id": "o1", "origin": True}, {"id": "o2", "origin": True}, {"id": "d1", "sink": True}, {"id": "d2", "sink": True}])
    od = {("o1", "d1"): 1000.0, ("o1", "d2"): 500.0, ("o2", "d2"): 500.0}
    paths = {("o1", "d1"): [["x", "z"]], ("o1", "d2"): [["x", "w"]], ("o2", "d2"): [["y", "w"]]}
    shares = {k: [1.0] for k in od}
    r = nc.routing_from_paths(net, od, paths, shares)
    assert r["origin_split"] == {"o1": {"x": 1.0}, "o2": {"y": 1.0}}
    net.set_routing(r["beta"], r["origin_split"])
    for _ in range(300):
        net.step({"o1": 1500.0 / 3600.0, "o2": 500.0 / 3600.0})
    zin, win = net.link_inflow[2], net.link_inflow[3]
    # steady split of the merged flow x -> (z: 2/3 of o1's 1500 = 1000, w: 500 + o2's 500)
    assert zin / (zin + win) == pytest.approx(1000.0 / 2000.0, abs=0.02)
    with pytest.raises(ValueError):
        nc.routing_from_paths(net, od, {**paths, ("o1", "d1"): [["y", "z"]]}, shares)  # does not start at the origin


def test_closed_link_blocks_entry_but_lets_loaded_vehicles_leave() -> None:
    net = chain(3)
    for _ in range(120):
        net.step({"n0": 2500.0 / 3600.0})
    before = float(net.n[int(net.c_start[1]) : int(net.c_start[1] + net.c_n[1])].sum())
    assert before > 0.0
    net.set_closed("e1", True)
    for _ in range(200):
        net.step({"n0": 2500.0 / 3600.0})
    mid = float(net.n[int(net.c_start[1]) : int(net.c_start[1] + net.c_n[1])].sum())
    assert mid < 1e-6  # emptied: nothing enters, everything leaves
    assert net.queue["n0"] > 100.0  # demand waits upstream
    assert net.cum_outflow < net.cum_demand


def test_flood_factors_cut_throughput_and_speed() -> None:
    net = chain(3)
    net.set_factors("e1", capacity=0.4, speed=0.5)
    for _ in range(300):
        net.step({"n0": 3500.0 / 3600.0})
    out = [net.step({"n0": 3500.0 / 3600.0})["outflow"] for _ in range(20)]
    assert np.mean(out) == pytest.approx(0.4 * 3600.0 * net.dt / 3600.0, rel=0.03)
    sp = net.cell_speed_kmh()[int(net.c_start[1]) : int(net.c_start[1] + net.c_n[1])]
    assert float(sp.max()) <= 13.9 * 0.5 * 3.6 + 1e-9
    with pytest.raises(ValueError):
        net.set_factors("e1", capacity=-0.1)


def test_signal_gives_gamma_capacity_and_outage_falls_back_to_all_way_stop() -> None:
    links = [L("in", "o", "t", lanes=2), L("out", "t", "s", lanes=2)]
    plan = {"cycle_s": 60.0, "windows": {"in": [[0.0, 24.0]]}}  # gamma = 0.4
    node = {"id": "t", "control": "signal", "signal": plan, "kappa_stop": 0.5}
    net = nc.CtmNetwork(links, [{"id": "o", "origin": True}, {"id": "s", "sink": True}, node])
    for _ in range(240):
        net.step({"o": 4000.0 / 3600.0})
    o0 = net.cum_outflow
    for _ in range(120):  # 600 s = ten whole cycles
        net.step({"o": 4000.0 / 3600.0})
    thr = (net.cum_outflow - o0) / 600.0 * 3600.0
    assert thr == pytest.approx(0.4 * 3600.0, rel=0.03)  # gamma * Q (2 lanes x 1800)
    net.set_outage(["t"])
    for _ in range(24):  # let the downstream link flush the signalised flow (travel time + CTM diffusion)
        net.step({"o": 4000.0 / 3600.0})
    o1 = net.cum_outflow
    for _ in range(120):
        net.step({"o": 4000.0 / 3600.0})
    thr2 = (net.cum_outflow - o1) / 600.0 * 3600.0
    assert thr2 == pytest.approx(0.5 * 3600.0, rel=0.03)  # kappa_stop * Q
    with pytest.raises(ValueError):
        net.set_outage(["nope"])


def test_gamma_agrees_with_the_signal_module_and_wraps_cycles() -> None:
    links = [L("in", "o", "t"), L("out", "t", "s")]
    node = {"id": "t", "control": "signal", "signal": {"cycle_s": 90.0, "windows": {"in": [[0.0, 27.0]]}}}
    net = nc.CtmNetwork(links, [{"id": "o", "origin": True}, {"id": "s", "sink": True}, node])
    nd = net.nodes["t"]
    assert net._gamma(nd, "in", 25.0) == pytest.approx(0.4)  # doc example: [25, 30) overlaps green by 2 s of 5
    assert sum(net._gamma(nd, "in", 5.0 * k) for k in range(18)) * 5.0 == pytest.approx(27.0)
    assert net._gamma(nd, "in", 90.0 + 25.0) == pytest.approx(0.4)  # next cycle


# ------------------------------------------------------------------------------------- contract and ledger
def test_cell_states_pass_the_section_18_contract_and_sum_rule() -> None:
    net = chain(4, length=450.0)
    for _ in range(150):
        net.step({"n0": 3800.0 / 3600.0})
    rec = net.cell_states()
    fs = {l["id"]: l["free_speed_mps"] * 3.6 for l in net.links}
    assert viz_contract.check_cell_states(rec, net.vehicles_in_network(), free_speed_kmh=fs) == []
    assert net.queue["n0"] > 0 and viz_contract.check_cell_states(rec, net.vehicles_in_network() + 1.0)  # the sum rule is real


def test_random_grid_conserves_vehicles_and_respects_invariants() -> None:
    rng = random.Random(4)
    nodes = [[f"{r}{c}" for c in range(4)] for r in range(4)]
    links = []
    for r in range(4):
        for c in range(4):
            if c < 3:
                links += [L(f"h{r}{c}", nodes[r][c], nodes[r][c + 1], lanes=rng.choice([1, 2]), length=rng.choice([300.0, 450.0, 600.0])),
                          L(f"H{r}{c}", nodes[r][c + 1], nodes[r][c], lanes=rng.choice([1, 2]), length=rng.choice([300.0, 450.0, 600.0]))]
            if r < 3:
                links += [L(f"v{r}{c}", nodes[r][c], nodes[r + 1][c], lanes=rng.choice([1, 2]), length=rng.choice([300.0, 450.0])),
                          L(f"V{r}{c}", nodes[r + 1][c], nodes[r][c], lanes=rng.choice([1, 2]), length=rng.choice([300.0, 450.0]))]
    nds = [{"id": "00", "origin": True}, {"id": "33", "sink": True}, {"id": "03", "origin": True}, {"id": "30", "sink": True}]
    net = nc.CtmNetwork(links, nds)
    for s in range(400):
        net.step({"00": 2500.0 / 3600.0 * (1 + 0.3 * math.sin(s / 20)), "03": 1800.0 / 3600.0})
    rep = net.report()
    assert rep["invariants"]["inv_01_max_relative_mass_error"] < 1e-12
    assert rep["invariants"]["inv_09_min_cell_count_pcu"] > -1e-10 and rep["invariants"]["inv_02_max_cfl"] <= 1.0
    assert (net.n <= net.storage * (1 + 1e-9)).all()
    assert rep["cumulative_demand"] > 0 and rep["vehicles_in_network"] + sum(rep["origin_queue"].values()) + rep["cumulative_outflow"] == pytest.approx(rep["cumulative_demand"], rel=1e-9)


def test_initial_inventory_is_part_of_the_ledger() -> None:
    net = chain(2)
    net.load({"e0": [10.0, 10.0, 10.0, 10.0]})
    for _ in range(100):
        net.step({})
    assert net.cum_outflow == pytest.approx(40.0, rel=1e-9) and net.vehicles_in_network() == pytest.approx(0.0, abs=1e-9)
    with pytest.raises(RuntimeError):
        net.load({"e0": [1.0] * 4})
    with pytest.raises(ValueError):
        chain(2).load({"e0": [1.0, 2.0]})


def test_determinism() -> None:
    a, b = chain(3), chain(3)
    for s in range(150):
        d = {"n0": (2000 + 30 * (s % 7)) / 3600.0}
        a.step(d)
        b.step(d)
    assert a.n.tobytes() == b.n.tobytes() and a.cum_outflow == b.cum_outflow


# ------------------------------------------------------------------------------------------- fail-closed input
def test_construction_errors() -> None:
    with pytest.raises(ValueError, match="CFL"):
        nc.CtmNetwork([L("a", "x", "y", length=40.0)], dt_s=5.0)  # 13.9 m/s * 5 s = 70 m > one 40 m cell
    with pytest.raises(ValueError, match="dead end"):
        nc.CtmNetwork([L("a", "x", "y")], [{"id": "x", "origin": True}])
    with pytest.raises(ValueError, match="duplicate"):
        nc.CtmNetwork([L("a", "x", "y"), L("a", "y", "z")])
    with pytest.raises(ValueError):
        nc.CtmNetwork([L("a", "x", "y", lanes=0)])
    with pytest.raises(ValueError):
        nc.CtmNetwork([L("a", "x", "y", cap=float("nan"))])
    with pytest.raises(ValueError):
        nc.CtmNetwork([L("a", "x", "y")], [{"id": "x", "control": "roundabout"}])
    with pytest.raises(ValueError):
        nc.CtmNetwork([])


def test_routing_and_step_validation() -> None:
    net = chain(2)
    with pytest.raises(ValueError):
        net.set_routing({"nope": {None: 1.0}})
    with pytest.raises(ValueError, match="non-sink"):
        net.set_routing({"e0": {None: 1.0}})
    with pytest.raises(ValueError, match="sum to one"):
        net.set_routing({"e0": {"e1": 0.5}})
    with pytest.raises(ValueError, match="does not leave"):
        net.set_routing({"e1": {"e0": 1.0}})
    with pytest.raises(ValueError):
        net.set_routing({}, {"n1": {"e1": 1.0}})  # n1 is not an origin
    with pytest.raises(ValueError):
        net.step({"n1": 1.0})
    with pytest.raises(ValueError):
        net.step({"n0": float("nan")})
    with pytest.raises(ValueError):
        net.step({"n0": -1.0})


def test_node_model_agreement_on_a_single_step_junction() -> None:
    links = [L("a", "o1", "m", lanes=1), L("b", "o2", "m", lanes=1), L("c", "m", "s", lanes=1)]
    net = nc.CtmNetwork(links, [{"id": "o1", "origin": True}, {"id": "o2", "origin": True}, {"id": "s", "sink": True}])
    net.load({"a": [0.0] * 4 + [0.0] * 0 if False else [0.0, 0.0, 0.0, 12.0], "b": [0.0, 0.0, 0.0, 12.0]})
    S = np.minimum(net.lam * net.n, net.qstep)
    last = net.last_cell
    ref = node_model.node_flows([S[last[0]], S[last[1]]], [min(net.qstep[net.first_cell[2]], net.omega[net.first_cell[2]] * net.storage[net.first_cell[2]])], [[1.0], [1.0]], [net.qstep[last[0]], net.qstep[last[1]]])
    before = net.link_outflow.copy()
    net.step({})
    got = (net.link_outflow - before)[:2]
    assert got.tolist() == pytest.approx(ref["y_in"], abs=1e-12)


def test_signal_node_without_a_valid_plan_is_rejected() -> None:
    links = [L("in", "o", "t"), L("out", "t", "s")]
    base = [{"id": "o", "origin": True}, {"id": "s", "sink": True}]
    for bad in (None, {}, {"cycle_s": 0.0, "windows": {}}, {"cycle_s": 60.0}, {"cycle_s": 60.0, "windows": {"nope": [[0.0, 10.0]]}},
                {"cycle_s": 60.0, "windows": {"in": [[10.0, 70.0]]}}, {"cycle_s": 60.0, "windows": {"in": [[20.0, 10.0]]}},
                {"cycle_s": float("nan"), "windows": {}}):
        with pytest.raises(ValueError, match="signal"):
            nc.CtmNetwork(links, base + [{"id": "t", "control": "signal", **({"signal": bad} if bad is not None else {})}])
