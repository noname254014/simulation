"""City runner: the solver that owns every number the 3-D viewer shows (DOC-02 §18: the renderer maps, it does not invent).

Closed loop per ``dt`` (5 s): scenario events -> (60 s sync) flood field + link impact filter + metro line status ->
ASG epoch (``asg_epoch.asg_step`` every ``epoch_steps`` from cell-speed travel times) -> turning ratios into ``network_ctm`` -> CTM step with
OD-derived origin rates -> metro and pedestrian steps.  Output = frames at ``frame_every_s`` in a replay format the viewer only plays.

All demand/ridership/pedestrian parameters are label U (see ``SimConfig``); the OD matrix is a gravity model driven by building floor area, not
observed Hanoi travel data.  The flood field is a PROXY (``city_flood.LABEL``).  ``bundle["source"] == "synthetic"`` is carried into the replay.
"""

from __future__ import annotations

import base64
import heapq
import json
import math
import random
from dataclasses import asdict, dataclass
from typing import Any, Callable, Mapping, Sequence

import numpy as np

import asg_epoch
import city_flood
import city_scenarios
import hanoi_osm as ho
import hazard_impact
import metro_sim
import network_ctm as nc
import viz_contract

__all__ = ["SimConfig", "PedSim", "CitySim", "farthest_points", "export_replay", "run_scenario"]

_CLOSE_DEPTH = {"underground": 0.30, "elevated": 0.60, "at-grade": 0.50}  # m, station-entrance flooding thresholds (U)


@dataclass(frozen=True)
class SimConfig:
    dt_s: float = 5.0
    frame_every_s: float = 15.0
    seed: int = 20261216
    cell_length_m: float = 150.0
    n_zones: int = 12
    total_demand_pcu_h: float = 16000.0    # network-wide trip generation (U)
    gravity_beta_per_min: float = 0.08     # exp(-beta * free-flow minutes) (U)
    epoch_steps: int = 5                   # §4.2
    ped_count: int = 300                   # simulated pedestrian agents (U)
    flood_cell_m: float = 50.0
    metro_pax_h_per_m2: float = 0.001      # boardings per hour per m2 of catchment floor area (U)
    catchment_m: float = 600.0
    pax_per_pcu: float = 1.3               # diverted metro passengers -> road PCU (U)
    ped_speed_mps: float = 1.3             # (U)
    train: metro_sim.TrainParams = metro_sim.TrainParams()

    def __post_init__(self) -> None:
        if not (self.dt_s > 0 and self.frame_every_s >= self.dt_s and self.epoch_steps >= 1 and self.n_zones >= 2 and self.total_demand_pcu_h >= 0):
            raise ValueError("invalid SimConfig")
        if abs(self.frame_every_s / self.dt_s - round(self.frame_every_s / self.dt_s)) > 1e-9 or abs(60.0 / self.dt_s - round(60.0 / self.dt_s)) > 1e-9:
            raise ValueError("frame_every_s and 60 s must be whole multiples of dt_s")


# ------------------------------------------------------------------------------------------------------ helpers
def farthest_points(xy: Mapping[str, Sequence[float]], k: int, start: str) -> list[str]:
    """Deterministic farthest-point sampling starting at ``start`` (ties: smaller id)."""
    ids = sorted(xy)
    chosen = [start]
    dist = {i: math.hypot(xy[i][0] - xy[start][0], xy[i][1] - xy[start][1]) for i in ids}
    while len(chosen) < min(k, len(ids)):
        nxt = max(ids, key=lambda i: (dist[i], -ids.index(i)))
        chosen.append(nxt)
        for i in ids:
            dist[i] = min(dist[i], math.hypot(xy[i][0] - xy[nxt][0], xy[i][1] - xy[nxt][1]))
    return chosen


class PedSim:
    """Solver-owned pedestrian agents walking the road graph (both directions) between random nodes.  Not calibrated; slowed by flood depth."""

    def __init__(self, roads: Mapping[str, Any], n: int, seed: int, speed_mps: float = 1.3) -> None:
        self.rng = random.Random(seed)
        self.speed = float(speed_mps)
        self.geom: dict[str, tuple[list[list[float]], list[float], float]] = {}
        self.adj: dict[str, list[tuple[str, str, bool, float]]] = {}
        for l in roads["links"]:
            pts = l["geometry"]
            cum = [0.0]
            for a, b in zip(pts, pts[1:]):
                cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
            self.geom[l["id"]] = (pts, cum, cum[-1])
            self.adj.setdefault(l["from_node"], []).append((l["to_node"], l["id"], False, cum[-1]))
            self.adj.setdefault(l["to_node"], []).append((l["from_node"], l["id"], True, cum[-1]))
        self.ends = {l["id"]: (l["from_node"], l["to_node"]) for l in roads["links"]}
        self.nodes = sorted(self.adj)
        self.n = int(n)
        self.agents: list[dict[str, Any]] = []
        for i in range(self.n):
            node = self.nodes[self.rng.randrange(len(self.nodes))]
            ag = {"node": node, "route": [], "seg": 0, "s": 0.0, "xy": (0.0, 0.0), "link": None, "rev": False}
            self._new_route(ag)
            self.agents.append(ag)

    def _route(self, a: str, b: str) -> list[tuple[str, bool]]:
        dist = {a: 0.0}
        pred: dict[str, tuple[str, str, bool]] = {}
        heap = [(0.0, a)]
        done: set[str] = set()
        while heap:
            d, u = heapq.heappop(heap)
            if u in done:
                continue
            done.add(u)
            if u == b:
                break
            for v, lid, rev, w in self.adj.get(u, ()):
                nd = d + w
                if v not in dist or nd < dist[v] - 1e-12:
                    dist[v], pred[v] = nd, (u, lid, rev)
                    heapq.heappush(heap, (nd, v))
        out: list[tuple[str, bool]] = []
        v = b
        while v != a and v in pred:
            u, lid, rev = pred[v]
            out.append((lid, rev))
            v = u
        return out[::-1]

    def _new_route(self, ag: dict[str, Any]) -> None:
        for _ in range(20):
            dest = self.nodes[self.rng.randrange(len(self.nodes))]
            if dest != ag["node"]:
                r = self._route(ag["node"], dest)
                if r:
                    ag.update(route=r, seg=0, s=0.0, dest=dest)
                    self._place(ag)
                    return
        ag["route"] = []

    def _place(self, ag: dict[str, Any]) -> None:
        if not ag["route"]:
            return
        lid, rev = ag["route"][ag["seg"]]
        pts, cum, total = self.geom[lid]
        s = total - ag["s"] if rev else ag["s"]
        s = min(max(s, 0.0), total)
        k = max(0, min(len(pts) - 2, next((i for i in range(len(cum) - 1) if cum[i + 1] >= s), len(pts) - 2)))
        u = (s - cum[k]) / (cum[k + 1] - cum[k]) if cum[k + 1] > cum[k] else 0.0
        ag["xy"] = (pts[k][0] + u * (pts[k + 1][0] - pts[k][0]), pts[k][1] + u * (pts[k + 1][1] - pts[k][1]))
        ag["link"], ag["rev"] = lid, rev

    def step(self, dt_s: float, activity: float, depth_of_link: Callable[[str], float] | None = None) -> None:
        active = int(round(max(0.0, min(1.0, activity)) * self.n))
        for i, ag in enumerate(self.agents):
            if i >= active or not ag["route"]:
                continue
            d = depth_of_link(ag["link"]) if (depth_of_link and ag["link"]) else 0.0
            v = self.speed * max(0.3, 1.0 - d / 0.6)
            ag["s"] += v * dt_s
            while ag["route"] and ag["s"] >= self.geom[ag["route"][ag["seg"]][0]][2]:
                ag["s"] -= self.geom[ag["route"][ag["seg"]][0]][2]
                lid, rev = ag["route"][ag["seg"]]
                ag["node"] = self.ends[lid][0] if rev else self.ends[lid][1]
                ag["seg"] += 1
                if ag["seg"] >= len(ag["route"]):
                    self._new_route(ag)
            self._place(ag)

    def positions(self, activity: float) -> np.ndarray:
        """Array ``(n, 3)`` float32: x, y, active flag."""
        active = int(round(max(0.0, min(1.0, activity)) * self.n))
        out = np.zeros((self.n, 3), dtype=np.float32)
        for i, ag in enumerate(self.agents):
            out[i] = (ag["xy"][0], ag["xy"][1], 1.0 if i < active else 0.0)
        return out


# --------------------------------------------------------------------------------------------------------- sim
class CitySim:
    def __init__(self, bundle: Mapping[str, Any], scenario: Mapping[str, Any] | None = None, config: SimConfig | None = None) -> None:
        self.cfg = cfg = config or SimConfig()
        self.bundle = bundle
        self.sc = city_scenarios.validate_scenario(scenario) if scenario is not None else city_scenarios.preset("baseline")
        roads = bundle["roads"]
        self.rng = random.Random(cfg.seed)
        links, nodes = ho.ctm_inputs(roads)
        self.links = links
        node_xy = {n["id"]: tuple(n["xy"]) for n in roads["nodes"]}
        self.node_xy = node_xy
        cx = math.fsum(p[0] for p in node_xy.values()) / len(node_xy)
        cy = math.fsum(p[1] for p in node_xy.values()) / len(node_xy)
        self.centre = (cx, cy)
        start = min(sorted(node_xy), key=lambda i: math.hypot(node_xy[i][0] - cx, node_xy[i][1] - cy))
        self.zones = farthest_points(node_xy, cfg.n_zones, start)
        zset = set(self.zones)
        for n in nodes:
            if n["id"] in zset:
                n["origin"] = n["sink"] = True
        self.net = nc.CtmNetwork(links, nodes, dt_s=cfg.dt_s, cell_length_m=cfg.cell_length_m)
        self.edges = {l["id"]: (l["from_node"], l["to_node"]) for l in links}
        self.link_ids = [l["id"] for l in links]
        self.signal_nodes = sorted(n["id"] for n in nodes if n["control"] == "signal")
        # ---- demand: gravity model on building floor area -------------------------------------------------------
        w = {z: 1.0 for z in self.zones}
        for b in bundle["buildings"]:
            bx = math.fsum(p[0] for p in b["xy"]) / len(b["xy"])
            by = math.fsum(p[1] for p in b["xy"]) / len(b["xy"])
            z = min(self.zones, key=lambda z: math.hypot(node_xy[z][0] - bx, node_xy[z][1] - by))
            w[z] += b["area_m2"] * b["height_m"] / 3.2
        self.zone_weight = w
        tau_free = {l["id"]: l["length_m"] / l["free_speed_mps"] for l in links}
        raw: dict[tuple[str, str], float] = {}
        for o in self.zones:
            tree = asg_epoch.shortest_path_tree(self.edges, tau_free, o)
            for d in self.zones:
                if d != o and d in tree["dist"]:
                    raw[(o, d)] = w[o] * w[d] * math.exp(-cfg.gravity_beta_per_min * tree["dist"][d] / 60.0)
        tot = math.fsum(raw.values())
        self.base_od = {od: cfg.total_demand_pcu_h * v / tot for od, v in raw.items()} if tot > 0 else {}
        self.base_origin = {z: math.fsum(v for (o, _), v in self.base_od.items() if o == z) for z in self.zones}
        self.asg = asg_epoch.AsgState()
        self.k = 0
        self.t = 0.0
        self.asg_log: list[dict[str, Any]] = []
        # ---- scenario resolution (deterministic) ---------------------------------------------------------------------
        by_mid = sorted(links, key=lambda l: (math.hypot(*(np.mean(l["geometry"], axis=0) - np.array(self.centre))), l["id"]))
        self._closure_sets: dict[int, set[str]] = {}
        for idx, ev in enumerate(self.sc["events"]):
            if ev["type"] == "closure":
                if "link_ids" in ev:
                    ids = set(ev["link_ids"])
                    if not ids <= set(self.link_ids):
                        raise ValueError("closure names unknown links")
                else:
                    cand = [l["id"] for l in by_mid if l["highway"] in ev["highway"]][: max(3 * ev["n"], 1)]
                    rr = random.Random(cfg.seed + 101 * (idx + 1))
                    ids = set(rr.sample(cand, min(ev["n"], len(cand)))) if cand else set()
                self._closure_sets[idx] = ids
            elif ev["type"] == "trees":
                rr = random.Random(cfg.seed + 977 * (idx + 1))
                self._closure_sets[idx] = {lid for lid in sorted(self.link_ids) if rr.random() < ev["prob"]}
        self._storms = {idx: city_flood.storm_minutes(ev["total_mm"], int(round((ev["t1_s"] - ev["t0_s"]) / 60.0))) for idx, ev in enumerate(self.sc["events"]) if ev["type"] == "rain"}
        self.target_zone = self.zones[0]
        # ---- flood, metro, pedestrians -----------------------------------------------------------------------------
        self.flood = city_flood.FloodField(bundle, cell_m=cfg.flood_cell_m)
        self.lines: list[metro_sim.MetroLine] = []
        self.station_meta: list[dict[str, Any]] = []
        for line in bundle["metro"]:
            if len(line["stations"]) < 2:
                continue
            ml = metro_sim.MetroLine(line, cfg.train)
            self.lines.append(ml)
            rates, zones, modes = [], [], []
            for st in line["stations"]:
                fl = math.fsum(b["area_m2"] * b["height_m"] / 3.2 for b in bundle["buildings"] if math.hypot(math.fsum(p[0] for p in b["xy"]) / len(b["xy"]) - st["xy"][0], math.fsum(p[1] for p in b["xy"]) / len(b["xy"]) - st["xy"][1]) <= cfg.catchment_m)
                rates.append(cfg.metro_pax_h_per_m2 * fl / 3600.0)
                zones.append(min(self.zones, key=lambda z: math.hypot(node_xy[z][0] - st["xy"][0], node_xy[z][1] - st["xy"][1])))
                mid = next((m for a, b, m in line["profile"] if a - 1.0 <= st["s_m"] <= b + 1.0), "underground")
                modes.append(mid)
            self.station_meta.append({"base_rate": rates, "zone": zones, "mode": modes, "flooded": [False] * len(rates), "xy": [st["xy"] for st in line["stations"]]})
        self.peds = PedSim(roads, cfg.ped_count, cfg.seed + 7, cfg.ped_speed_mps) if cfg.ped_count > 0 else None
        # ---- state ---------------------------------------------------------------------------------------------------
        self._applied: dict[str, tuple[float, float, bool]] = {}
        self._outage_set: set[str] = set()
        self.extra_origin_pcu_h = {z: 0.0 for z in self.zones}
        self._div_acc = {z: 0.0 for z in self.zones}
        self.metro_diverted_pax = 0.0
        self.tts_pcu_h = 0.0
        self.frames: list[dict[str, Any]] = []
        self.arr: dict[str, list[Any]] = {"cell_n": [], "cell_v": [], "flood_mm": [], "peds": []}
        self.last_weather = {"rain_mm_h": 0.0, "wind_mps": 0.0, "overflow_m3_s": 0.0}
        self._topology_pending = False
        self.contract_problems: list[dict[str, Any]] = []
        self.station_depth: dict[str, list[float]] = {}
        sig_perm = random.Random(cfg.seed + 55)
        self._signal_order = self.signal_nodes[:]
        sig_perm.shuffle(self._signal_order)

    # ------------------------------------------------------------------------------------------------- events
    def _active(self, t: float) -> list[tuple[int, dict[str, Any]]]:
        return [(i, e) for i, e in enumerate(self.sc["events"]) if e["t0_s"] <= t < e["t1_s"]]

    def _demand_now(self, act: list[tuple[int, dict[str, Any]]]) -> dict[tuple[str, str], float]:
        mult_to: dict[str, float] = {}
        for _, e in act:
            if e["type"] == "surge":
                z = self._surge_zone(e)
                mult_to[z] = mult_to.get(z, 1.0) * e["factor"]
        out = {}
        for (o, d), v in self.base_od.items():
            scale = 1.0 + (self.extra_origin_pcu_h[o] / self.base_origin[o] if self.base_origin[o] > 0 else 0.0)
            out[(o, d)] = v * mult_to.get(d, 1.0) * scale
        return out

    def _surge_zone(self, e: Mapping[str, Any]) -> str:
        tgt = e.get("target", "centre")
        if tgt == "centre":
            return self.target_zone
        if tgt.startswith("zone:") and tgt[5:] in self.zones:
            return tgt[5:]
        raise ValueError(f"surge target {tgt!r} is not 'centre' or 'zone:<zone node>'")

    # ------------------------------------------------------------------------------------------------- sync
    def _sync(self, act: list[tuple[int, dict[str, Any]]]) -> None:
        """60 s synchronisation: flood step, link impact filter, closures, signal outage, metro status."""
        t = self.t
        rain_mm = 0.0
        overflow = 0.0
        blackout_pumps = False
        wind = 0.0
        for i, e in act:
            if e["type"] == "rain":
                m = int((t - e["t0_s"]) // 60.0)
                storm = self._storms[i]
                rain_mm += storm[m] if 0 <= m < len(storm) else 0.0
            elif e["type"] == "river_overflow":
                ramp = min(1.0, (t - e["t0_s"]) / e["ramp_s"]) if e["ramp_s"] > 0 else 1.0
                overflow += e["q_m3_s"] * ramp
            elif e["type"] == "blackout" and e["pumps"]:
                blackout_pumps = True
            elif e["type"] == "wind":
                wind = max(wind, e["speed_mps"])
        wet = rain_mm > 0 or overflow > 0 or max(max(r) for r in self.flood.depth) > 0
        if wet:
            self.flood.step(rain_mm, overflow_m3_s=overflow, drain_on=not blackout_pumps)
            imp = self.flood.update_link_impacts()
        else:
            imp = {}
        self.last_weather = {"rain_mm_h": rain_mm * 3600.0 / self.flood.dt, "wind_mps": wind, "overflow_m3_s": overflow}
        # ---- links: min(event capacity factor, flood phi_q); closed = scn_closed OR NOT passable (INV-14) -------------
        cap_event: dict[str, float] = {}
        for i, e in act:
            if e["type"] == "closure":
                for lid in self._closure_sets[i]:
                    cap_event[lid] = min(cap_event.get(lid, 1.0), e["capacity_factor"])
            elif e["type"] == "trees":
                for lid in self._closure_sets[i]:
                    cap_event[lid] = 0.0
        changed_closed = False
        for lid in self.link_ids:
            f = imp.get(lid)
            phi_q, phi_v, passable = (f["phi_q"], f["phi_v"], f["passable"]) if f else (1.0, 1.0, True)
            ce = cap_event.get(lid, 1.0)
            closed = hazard_impact.net_closed(ce <= 0.0, passable)
            new = (phi_q * (ce if ce > 0.0 else 1.0), phi_v, closed)
            old = self._applied.get(lid, (1.0, 1.0, False))
            if new != old:
                self.net.set_factors(lid, capacity=new[0], speed=new[1])
                self.net.set_closed(lid, new[2])
                changed_closed = changed_closed or (new[2] != old[2])
                self._applied[lid] = new
        # ---- signals dark -----------------------------------------------------------------------------------------------
        dark: set[str] = set()
        for _, e in act:
            if e["type"] == "blackout" and e["signals"]:
                dark |= set(self._signal_order[: int(math.ceil(e["fraction"] * len(self._signal_order)))])
        if dark != self._outage_set:
            self.net.set_outage(sorted(dark))
            self._outage_set = dark
            changed_closed = True
        self._topology_pending = self._topology_pending or changed_closed
        # ---- metro ------------------------------------------------------------------------------------------------------
        for li, ml in enumerate(self.lines):
            meta = self.station_meta[li]
            surge = max([e["metro_factor"] for _, e in act if e["type"] == "surge"] + [1.0])
            status, eta, blocked = "normal", 1.0, set()
            for i, e in act:
                if e["type"] == "blackout" and e["metro"]:
                    ev = hazard_impact.traction_outage_event(e["t0_s"], e["t_ups_s"], 0.0, 60.0)
                    if t >= ev["t_k"]:
                        status = "closed"
                elif e["type"] == "metro" and e["line"] in ("*", ml.line["id"]):
                    if e["status"] == "closed":
                        status = "closed"
                    elif e["status"] == "suspended" and status != "closed":
                        status = "suspended"
                        blocked |= set(range(ml.n)) if e["blocked"] == "all" else set(e["blocked"])
                    elif e["status"] == "degraded" and status == "normal":
                        status, eta = "degraded", e["eta"]
            depths = []
            for si, xy in enumerate(meta["xy"]):
                d = self.flood.depth_at(xy[0], xy[1])
                depths.append(d)
                thr = _CLOSE_DEPTH.get(meta["mode"][si], 0.5)
                if d >= thr:
                    meta["flooded"][si] = True
                elif d < 0.5 * thr:
                    meta["flooded"][si] = False
            self.station_depth[ml.line["id"]] = depths
            fl = {si for si, f in enumerate(meta["flooded"]) if f}
            if fl and status in ("normal", "degraded"):
                status, blocked = "suspended", blocked | fl
            elif fl and status == "suspended":
                blocked |= fl
            key = (status, eta, tuple(sorted(blocked)))
            if key != getattr(ml, "_key", None):
                ml.set_status(status, eta=eta, blocked=sorted(blocked)) if status == "suspended" else ml.set_status(status, eta=eta)
                ml._key = key  # type: ignore[attr-defined]
            meta["surge"] = surge
        # ---- diverted metro passengers become road demand at the nearest zone (rate over the last window) ----------------
        for z in self.zones:
            self.extra_origin_pcu_h[z] = self._div_acc[z] / 60.0 * 3600.0
            self._div_acc[z] = 0.0

    # --------------------------------------------------------------------------------------------------- step
    def _tau(self) -> dict[str, float]:
        v = np.maximum(self.net.cell_speed_kmh() / 3.6, 0.5)
        tau = np.add.reduceat(self.net.dx / v, self.net.c_start)
        return {lid: float(x) for lid, x in zip(self.link_ids, tau)}

    def _install_routing(self, demand: dict[tuple[str, str], float], act: list[tuple[int, dict[str, Any]]], topology: bool) -> None:
        closed = [lid for lid, f in self._applied.items() if f[2]]
        res = asg_epoch.asg_step(self.asg, self.edges, demand, self._tau(), self.k, closed=closed, topology_event=topology,
                                 epoch_steps=self.cfg.epoch_steps, closed_full_shift=True)
        self.asg = res["state"]
        if res["epoch"]:
            split: dict[str, dict[str, float]] = {}
            for od, d in demand.items():
                if d <= 0 or od not in res["paths"] or not res["paths"][od]:
                    continue
                for p, s in zip(res["paths"][od], res["shares"][od]):
                    split.setdefault(od[0], {})
                    split[od[0]][p[0]] = split[od[0]].get(p[0], 0.0) + d * s
            for o, row in split.items():
                tot = math.fsum(row.values())
                split[o] = {k: v / tot for k, v in row.items()}
            self.net.set_routing(res["beta"], split)
            self.asg_log.append({"t": self.t, "gap": res["gap"], "gap_finite": res["gap_finite"], "blocked_flow": res["blocked_flow"],
                                 "dirty": len(res["dirty"]), "unrouted": len(res["unrouted"]), "unreachable": len(res["unreachable"])})

    def step(self) -> None:
        cfg = self.cfg
        act = self._active(self.t)
        per_min = int(round(60.0 / cfg.dt_s))
        if self.k % per_min == 0:
            self._sync(act)
        demand = self._demand_now(act)
        if self.k % cfg.epoch_steps == 0 or self._topology_pending:
            self._install_routing(demand, act, self._topology_pending)
            self._topology_pending = False
        lam = {o: math.fsum(v for (oo, _), v in demand.items() if oo == o) / 3600.0 for o in self.zones}
        rep = self.net.step(lam)
        del rep
        self.tts_pcu_h += (self.net.vehicles_in_network() + math.fsum(self.net.queue.values())) * cfg.dt_s / 3600.0
        # metro
        for li, ml in enumerate(self.lines):
            meta = self.station_meta[li]
            out = ml.step(cfg.dt_s, [r * meta.get("surge", 1.0) for r in meta["base_rate"]])
            if out["diverted_pax"] > 0:
                share = out["diverted_pax"] / max(1, len([1 for i in range(ml.n) if i in ml.blocked or not ml._service()]))
                for si in range(ml.n):
                    if si in ml.blocked or not ml._service():
                        self._div_acc[meta["zone"][si]] += share / cfg.pax_per_pcu
                self.metro_diverted_pax += out["diverted_pax"]
        activity = min([e["activity"] for _, e in act if e["type"] == "ped"] + [1.0])
        if self.peds:
            imp = self.flood.link_depths() if any(f for f in self._applied.values() if f[0] < 1.0) else {}
            self.peds.step(cfg.dt_s, activity, (lambda lid: imp.get(lid, 0.0)) if imp else None)
        self.k += 1
        self.t = self.k * cfg.dt_s
        if self.k % int(round(cfg.frame_every_s / cfg.dt_s)) == 0:
            self._record(activity, act)

    # ------------------------------------------------------------------------------------------------ frames
    def kpis(self) -> dict[str, float]:
        n = self.net.n
        v = self.net.cell_speed_kmh()
        tot = float(n.sum())
        return {"vehicles": tot, "origin_queue": math.fsum(self.net.queue.values()),
                "mean_speed_kmh": float((n * v).sum() / tot) if tot > 1e-9 else float(np.mean(v)),
                "tts_pcu_h": self.tts_pcu_h, "closed_links": int(self.net.closed.sum()),
                "flooded_links": sum(1 for d in self.flood.link_depths().values() if d > 0.05) if self.flood.rain_cum_mm > 0 or self.flood.ledger["overflow_m3"] > 0 else 0,
                "max_depth_m": max(max(r) for r in self.flood.depth), "dark_signals": len(self._outage_set),
                "metro_onboard": sum(ml.onboard() for ml in self.lines), "metro_queue": sum(ml.queued() for ml in self.lines),
                "metro_diverted_pax": self.metro_diverted_pax, "completed_pcu": self.net.cum_outflow}

    def _record(self, activity: float, act: list[tuple[int, dict[str, Any]]]) -> None:
        net = self.net
        self.arr["cell_n"].append(np.clip(np.rint(net.n * 100.0), 0, 65535).astype(np.uint16))
        self.arr["cell_v"].append(np.clip(np.rint(net.cell_speed_kmh() * 10.0), 0, 65535).astype(np.uint16))
        fidx = -1
        if max(max(r) for r in self.flood.depth) > 0:
            fidx = len(self.arr["flood_mm"])
            self.arr["flood_mm"].append(np.asarray(self.flood.frame_mm(), dtype=np.uint16))
        self.arr["peds"].append(self.peds.positions(activity)[:, :2].copy() if self.peds else np.zeros((0, 2), dtype=np.float32))
        self.frames.append({
            "t": self.t, "kpi": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in self.kpis().items()}, "flood": fidx,
            "closed": [lid for lid, f in self._applied.items() if f[2]], "dark": sorted(self._outage_set),
            "metro": [ml.frame() for ml in self.lines], "weather": dict(self.last_weather),
            "events": [e.get("label", e["type"]) for _, e in act],
            "ped_activity": activity,
        })
        if len(self.frames) in (1, 2) or len(self.frames) % 20 == 0:  # §18.2 executable contract on sampled frames
            probs = viz_contract.check_cell_states(net.cell_states(), net.vehicles_in_network())
            self.contract_problems += [{"t": self.t, **p} for p in probs]

    def run(self, duration_s: float | None = None) -> dict[str, Any]:
        dur = float(duration_s if duration_s is not None else self.sc["duration_s"])
        while self.t < dur - 1e-9:
            self.step()
        return self.result()

    # ------------------------------------------------------------------------------------------------ result
    def result(self) -> dict[str, Any]:
        net = self.net
        static_links = []
        for li, lid in enumerate(self.link_ids):
            static_links.append({"id": lid, "c0": int(net.c_start[li]), "n": int(net.c_n[li]), "length_m": float(net.dx[int(net.c_start[li])] * net.c_n[li]),
                                 "lanes": int(net.lanes[int(net.c_start[li])]), "storage_pcu": float(net.storage[int(net.c_start[li])]),
                                 "free_speed_kmh": float(net.vf[int(net.c_start[li])] * 3.6)})
        rep = net.report()
        return {
            "schema": "hanoi-city-replay/1", "scenario": self.sc, "config": {k: v for k, v in asdict(self.cfg).items() if k != "train"},
            "synthetic": self.bundle.get("source") == "synthetic", "city_source": self.bundle.get("source"),
            "labels": {"flood": city_flood.LABEL, "demand": "gravity model on building floor area, label-U parameters; not observed OD",
                       "pedestrians": "solver-simulated agents on the road graph, not calibrated", "signals": "default two-phase fixed-time plans (label U)",
                       "metro": "kinematic model, label-U fleet/headway/capacity", "encoding": "cell_n = PCU x 100 (uint16), cell_v = km/h x 10 (uint16), flood = mm (uint16, row-major y then x), peds = x,y metres (float32); pedestrian i is outdoors iff i < round(ped_activity x n_peds)"},
            "static": {"links": static_links, "zones": self.zones, "n_cells": int(net.n_cells),
                       "flood": {"rows": self.flood.rows, "cols": self.flood.cols, "x0": self.flood.x0, "y0": self.flood.y0, "cell_m": self.flood.cell},
                       "n_peds": self.peds.n if self.peds else 0, "frame_every_s": self.cfg.frame_every_s,
                       "max_markers_per_cell": viz_contract.MAX_MARKERS_PER_CELL},
            "frames": self.frames, "arrays": {k: (np.stack(v) if v else np.zeros((0, 0))) for k, v in self.arr.items()},
            "audit": {"ctm": rep, "flood_ledger": dict(self.flood.ledger), "metro_ledger_residual": [ml.ledger_residual() for ml in self.lines],
                      "metro_ledger": [dict(ml.ledger) for ml in self.lines], "contract_problems": self.contract_problems,
                      "asg_epochs": len(self.asg_log), "asg_last": self.asg_log[-1] if self.asg_log else None,
                      "asg_max_blocked_flow": max([a["blocked_flow"] for a in self.asg_log] + [0.0]),
                      "mass_balance_pcu": rep["cumulative_demand"] + net.initial_inventory - rep["cumulative_outflow"] - rep["vehicles_in_network"] - math.fsum(net.queue.values())},
        }


def export_replay(result: Mapping[str, Any], path: str) -> dict[str, int]:
    """Write ``result`` as JSON; numpy arrays become ``{"dtype", "shape", "b64"}`` (little endian)."""
    out = {k: v for k, v in result.items() if k != "arrays"}
    arrays = {}
    for k, a in result["arrays"].items():
        a = np.ascontiguousarray(a)
        arrays[k] = {"dtype": a.dtype.newbyteorder("<").str, "shape": list(a.shape), "b64": base64.b64encode(a.astype(a.dtype.newbyteorder("<")).tobytes()).decode("ascii")}
    out["arrays"] = arrays
    text = json.dumps(out, separators=(",", ":"), allow_nan=False)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return {"bytes": len(text.encode("utf-8")), "frames": len(result["frames"])}


def run_scenario(bundle: Mapping[str, Any], scenario: str | Mapping[str, Any] = "baseline", config: SimConfig | None = None, duration_s: float | None = None) -> dict[str, Any]:
    sc = city_scenarios.preset(scenario) if isinstance(scenario, str) else scenario
    return CitySim(bundle, sc, config).run(duration_s)
