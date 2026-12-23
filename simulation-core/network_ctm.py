"""DOC-02 §3.2-§3.4, §3.9, §18 -- general-network Cell Transmission Model (many origins, many destinations, any graph).

The production routine ``simulator._simulate_ctm`` (hashed, therefore read-only) handles one origin node and one exit
capacity.  This module is the same count-based CTM, written for an arbitrary graph so that a city network can be run:

* cell state ``n_i`` [PCU]; ``lambda = vf dt/dx``, ``omega = w dt/dx``, ``Q = q_cap lanes dt/3600``, ``N = lanes rho_j dx/1000``
* sending ``S_i = min(lambda_eff n_i, Q phi_q)``; receiving ``R_i = min(Q phi_q, omega_eff (N_i - n_i))`` (``_effective_cell_waves``
  of the simulator, reproduced exactly)
* interior interface flow ``y = min(S_i, R_{i+1})``; every node runs :func:`node_model.node_flows` (WATERFILL + FIFO restriction)
* control per incoming link (§3.4.2): ``none`` / ``stop`` (``kappa_stop Q``) / ``signal`` (``gamma(t) Q`` from explicit green windows);
  a node in ``outage`` falls back to an all-way stop (§8.6)
* a *closed* link blocks **entry** only (its entry cell receives nothing) -- vehicles already on it can still leave, as in the simulator
* origin nodes feed a virtual queue (outside the cell sum, §18.2); destination nodes (``sink``) absorb without limit
* routing is given by turning ratios ``beta[link][next_link | None]`` and origin splits (from :func:`node_model.turning_from_shares`)
  -- the CTM never invents a route

Fail-closed invariants (raise ``RuntimeError``/``ValueError``, nothing is clipped silently): CFL <= 1 (INV-02), counts >= -1e-10
(INV-09), cell storage not exceeded (INV-06), vehicle balance ``initial + inflow - outflow - stored - queue`` <= 1e-8 max(1, input)
per step (INV-01).  Round-off below zero (>= -1e-10) is set to 0 and **reported** (``roundoff_clipped_pcu``).
"""

from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import numpy as np

import node_model

__all__ = ["CtmNetwork", "routing_from_paths"]

_EPS_NEG = 1e-10
_EPS_STORAGE = 1e-8
_ORIGIN = "__origin__"


def _pos(x: Any, name: str) -> float:
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(float(x)) or float(x) <= 0.0:
        raise ValueError(f"{name} must be a finite number > 0")
    return float(x)


class CtmNetwork:
    """Network of links (each a chain of equal cells) joined by nodes.

    ``links``: ``{id, from_node, to_node, lanes, length_m, free_speed_mps, capacity_pcu_per_hour_per_lane,
    jam_density_pcu_per_km_per_lane[, name, geometry]}``.  ``nodes``: ``{id[, origin: bool, sink: bool, control: "none"|"stop"|"signal",
    kappa_stop, signal: {"cycle_s", "windows": {link_id: [[start, end], ...]}}, priorities: {link_id: weight}}]``.
    Nodes referenced only by links are created as plain junctions.
    """

    def __init__(
        self,
        links: Sequence[Mapping[str, Any]],
        nodes: Sequence[Mapping[str, Any]] = (),
        *,
        dt_s: float = 5.0,
        cell_length_m: float = 150.0,
    ) -> None:
        self.dt = _pos(dt_s, "dt_s")
        target = _pos(cell_length_m, "cell_length_m")
        if not links:
            raise ValueError("network has no links")
        self.links: list[dict[str, Any]] = [dict(l) for l in links]
        self.link_ids = [str(l["id"]) for l in self.links]
        if len(set(self.link_ids)) != len(self.link_ids):
            raise ValueError("duplicate link ids")
        self.link_index = {lid: i for i, lid in enumerate(self.link_ids)}
        node_in: dict[str, dict[str, Any]] = {str(n["id"]): dict(n) for n in nodes}
        for l in self.links:
            for end in ("from_node", "to_node"):
                node_in.setdefault(str(l[end]), {"id": str(l[end])})
        self.nodes = node_in
        for nid, n in self.nodes.items():
            n["origin"] = bool(n.get("origin", False))
            n["sink"] = bool(n.get("sink", False))
            if n.get("control", "none") not in ("none", "stop", "signal"):
                raise ValueError(f"node {nid!r}: unknown control {n.get('control')!r}")
            if n.get("control") == "signal":  # fail closed: a signalised node without a valid plan is rejected, not defaulted
                sig = n.get("signal")
                try:
                    cyc = float(sig["cycle_s"])  # type: ignore[index]
                    wins = sig["windows"]  # type: ignore[index]
                    ok = math.isfinite(cyc) and cyc > 0.0 and isinstance(wins, Mapping)
                except (TypeError, KeyError, ValueError):
                    ok = False
                if not ok:
                    raise ValueError(f"node {nid!r}: control 'signal' needs signal={{'cycle_s': > 0, 'windows': {{link_id: [[start, end], ...]}}}}")
                for lid, ws in wins.items():
                    if lid not in self.link_ids:
                        raise ValueError(f"node {nid!r}: signal window for unknown link {lid!r}")
                    for a, b in ws:
                        if not (math.isfinite(a) and math.isfinite(b) and 0.0 <= a < b <= cyc + 1e-9):
                            raise ValueError(f"node {nid!r}: signal window [{a}, {b}] of {lid!r} must satisfy 0 <= start < end <= cycle_s")

        # ---- cells ------------------------------------------------------------------------------------------
        c_start: list[int] = []
        c_n: list[int] = []
        lam, omg, qstep, stor, dxs, lane, rho_c, rho_j, vf, ww = ([] for _ in range(10))
        link_of: list[int] = []
        for li, l in enumerate(self.links):
            lanes = int(l["lanes"])
            if lanes < 1 or int(l["lanes"]) != l["lanes"]:
                raise ValueError(f"link {l['id']!r}: lanes must be a positive integer")
            length = _pos(l["length_m"], f"link {l['id']!r} length_m")
            v = _pos(l["free_speed_mps"], f"link {l['id']!r} free_speed_mps")
            cap = _pos(l["capacity_pcu_per_hour_per_lane"], f"link {l['id']!r} capacity")
            rj = _pos(l["jam_density_pcu_per_km_per_lane"], f"link {l['id']!r} jam density") / 1000.0
            rc = (cap / 3600.0) / v
            if rc >= rj:
                raise ValueError(f"link {l['id']!r}: critical density must be below jam density")
            w = (cap / 3600.0) / (rj - rc)
            n_cells = max(1, int(round(length / target)))
            dx = length / n_cells
            la, om = v * self.dt / dx, w * self.dt / dx
            if max(la, om) > 1.0 + 1e-12:
                raise ValueError(f"link {l['id']!r}: CFL {max(la, om):.3f} > 1 (dx = {dx:.1f} m); shorten dt_s or merge/lengthen the link (E-SIM-004)")
            c_start.append(len(lam))
            c_n.append(n_cells)
            for _ in range(n_cells):
                lam.append(la)
                omg.append(om)
                qstep.append(cap * lanes * self.dt / 3600.0)
                stor.append(lanes * rj * dx)
                dxs.append(dx)
                lane.append(lanes)
                rho_c.append(rc)
                rho_j.append(rj)
                vf.append(v)
                ww.append(w)
                link_of.append(li)
        self.c_start = np.array(c_start)
        self.c_n = np.array(c_n)
        self.n_cells = len(lam)
        self.lam, self.omega, self.qstep, self.storage = map(np.array, (lam, omg, qstep, stor))
        self.dx, self.lanes, self.rho_c, self.rho_j, self.vf, self.w = map(np.array, (dxs, lane, rho_c, rho_j, vf, ww))
        self.link_of = np.array(link_of)
        self.cap_f = np.ones(self.n_cells)
        self.spd_f = np.ones(self.n_cells)
        self.closed = np.zeros(len(self.links), dtype=bool)
        last = (self.c_start + self.c_n - 1)
        first = self.c_start
        self.last_cell = last
        self.first_cell = first
        interior_up = np.array([c for li in range(len(self.links)) for c in range(int(first[li]), int(last[li]))], dtype=int)
        self.int_up = interior_up
        self.int_down = interior_up + 1

        # ---- topology -----------------------------------------------------------------------------------------
        self.inc: dict[str, list[int]] = {nid: [] for nid in self.nodes}
        self.out: dict[str, list[int]] = {nid: [] for nid in self.nodes}
        for li, l in enumerate(self.links):
            self.out[str(l["from_node"])].append(li)
            self.inc[str(l["to_node"])].append(li)
        for nid, n in self.nodes.items():
            if self.inc[nid] and not self.out[nid] and not n["sink"]:
                raise ValueError(f"node {nid!r} is a dead end (incoming links, no outgoing link and not a sink)")
            if n["origin"] and not self.out[nid]:
                raise ValueError(f"origin node {nid!r} has no outgoing link")
        self.beta: dict[int, dict[str, Any]] = {}
        self.origin_split: dict[str, list[float]] = {}
        self.outage: set[str] = set()
        self._default_routing()

        # ---- state --------------------------------------------------------------------------------------------
        self.n = np.zeros(self.n_cells)
        self.queue: dict[str, float] = {nid: 0.0 for nid, nd in self.nodes.items() if nd["origin"]}
        self.t = 0.0
        self.k = 0
        self.cum_demand = 0.0
        self.cum_inflow = 0.0
        self.cum_outflow = 0.0
        self.initial_inventory = 0.0
        self.max_rel_mass_error = 0.0
        self.max_cfl = 0.0
        self.roundoff_clipped = 0.0
        self.min_count = 0.0
        self.link_outflow = np.zeros(len(self.links))  # cumulative PCU leaving each link's last cell
        self.link_inflow = np.zeros(len(self.links))

    # ------------------------------------------------------------------------------------------------ set-up
    def _default_routing(self) -> None:
        """Default turning: split over outgoing links by capacity; sink-only nodes end the trip."""
        self.beta.clear()
        for li, l in enumerate(self.links):
            nid = str(l["to_node"])
            outs = self.out[nid]
            if outs:
                caps = [self._link_cap(o) for o in outs]
                tot = sum(caps)
                self.beta[li] = {"next": outs, "ratio": [c / tot for c in caps], "sink": 0.0}
            else:
                self.beta[li] = {"next": [], "ratio": [], "sink": 1.0}
        for nid, nd in self.nodes.items():
            if nd["origin"]:
                outs = self.out[nid]
                caps = [self._link_cap(o) for o in outs]
                tot = sum(caps)
                self.origin_split[nid] = [c / tot for c in caps]

    def _link_cap(self, li: int) -> float:
        l = self.links[li]
        return float(l["capacity_pcu_per_hour_per_lane"]) * int(l["lanes"])

    def set_routing(
        self,
        beta: Mapping[str, Mapping[str | None, float]],
        origin_split: Mapping[str, Mapping[str, float]] | None = None,
    ) -> None:
        """Install turning ratios ``beta[link_id][next_link_id | None]`` (``None`` = trip ends at the link's end node, which must be a
        sink) and origin splits ``origin_split[node_id][first_link_id]``.  Rows must sum to 1; links not listed keep the default."""
        new: dict[int, dict[str, Any]] = {}
        for lid, row in beta.items():
            if lid not in self.link_index:
                raise ValueError(f"unknown link {lid!r} in routing")
            li = self.link_index[lid]
            end = str(self.links[li]["to_node"])
            nxt: list[int] = []
            ratio: list[float] = []
            sink = 0.0
            for k, v in row.items():
                v = float(v)
                if not math.isfinite(v) or v < 0.0:
                    raise ValueError(f"routing of {lid!r}: ratios must be finite and >= 0")
                if k is None:
                    if not self.nodes[end]["sink"]:
                        raise ValueError(f"routing of {lid!r}: trip cannot end at non-sink node {end!r}")
                    sink += v
                else:
                    if k not in self.link_index or str(self.links[self.link_index[k]]["from_node"]) != end:
                        raise ValueError(f"routing of {lid!r}: {k!r} does not leave node {end!r}")
                    nxt.append(self.link_index[k])
                    ratio.append(v)
            if abs(sum(ratio) + sink - 1.0) > 1e-9:
                raise ValueError(f"routing of {lid!r}: ratios must sum to one")
            tot = sum(ratio) + sink
            new[li] = {"next": nxt, "ratio": [r / tot for r in ratio], "sink": sink / tot}  # exact unit row sum for the node model
        self.beta.update(new)
        for nid, row in (origin_split or {}).items():
            if nid not in self.nodes or not self.nodes[nid]["origin"]:
                raise ValueError(f"{nid!r} is not an origin node")
            vec = [0.0] * len(self.out[nid])
            for lid, v in row.items():
                li = self.link_index.get(lid)
                if li is None or li not in self.out[nid]:
                    raise ValueError(f"origin split of {nid!r}: {lid!r} does not leave it")
                if not math.isfinite(float(v)) or float(v) < 0.0:
                    raise ValueError("origin split ratios must be finite and >= 0")
                vec[self.out[nid].index(li)] = float(v)
            if abs(sum(vec) - 1.0) > 1e-9:
                raise ValueError(f"origin split of {nid!r} must sum to one")
            tot = sum(vec)
            self.origin_split[nid] = [v / tot for v in vec]

    def set_factors(self, link_id: str, *, capacity: float | Sequence[float] | None = None, speed: float | Sequence[float] | None = None) -> None:
        """Impact factors ``phi_q`` / ``phi_v`` (§8.2-§8.3) for a link: a scalar for every cell or one value per cell."""
        li = self.link_index[link_id]
        a, b = int(self.c_start[li]), int(self.c_start[li] + self.c_n[li])
        for arr, val, name in ((self.cap_f, capacity, "capacity"), (self.spd_f, speed, "speed")):
            if val is None:
                continue
            v = np.broadcast_to(np.asarray(val, dtype=float), (b - a,)).copy()
            if not np.all(np.isfinite(v)) or np.any(v < 0.0):
                raise ValueError(f"{name} factor must be finite and >= 0")
            arr[a:b] = v

    def set_closed(self, link_id: str, closed: bool) -> None:
        self.closed[self.link_index[link_id]] = bool(closed)

    def set_outage(self, node_ids: Sequence[str]) -> None:
        """Nodes whose signal is dark: control falls back to an all-way stop (§8.6)."""
        for nid in node_ids:
            if nid not in self.nodes:
                raise ValueError(f"unknown node {nid!r}")
        self.outage = set(node_ids)

    def load(self, counts: Mapping[str, Sequence[float]]) -> None:
        """Initial cell counts per link (before the first step only)."""
        if self.k != 0:
            raise RuntimeError("initial counts can only be set before the first step")
        for lid, vec in counts.items():
            li = self.link_index[lid]
            a, b = int(self.c_start[li]), int(self.c_start[li] + self.c_n[li])
            v = np.asarray(vec, dtype=float)
            if v.shape != (b - a,) or not np.all(np.isfinite(v)) or np.any(v < 0.0) or np.any(v > self.storage[a:b] * (1 + 1e-12)):
                raise ValueError(f"initial counts of {lid!r} must be one value per cell within [0, storage]")
            self.n[a:b] = v
        self.initial_inventory = float(self.n.sum())

    # ------------------------------------------------------------------------------------------------ physics
    def _waves(self) -> tuple[np.ndarray, np.ndarray]:
        cf, sf = self.cap_f, self.spd_f
        eff_lam = self.lam * sf
        jam, crit = self.rho_j, self.rho_c
        eff_crit = (cf / np.maximum(sf, 1e-12)) * crit
        omega = np.where(
            cf <= 0.0,
            0.0,
            np.where((cf == 1.0) & (sf == 1.0), self.omega, self.omega * cf * (jam - crit) / np.maximum(1e-12, jam - eff_crit)),
        )
        return eff_lam, omega

    def _gamma(self, node: Mapping[str, Any], link_id: str, t: float) -> float:
        sig = node["signal"]
        cyc = float(sig["cycle_s"])
        wins = sig["windows"].get(link_id, [])
        base = math.floor(t / cyc) * cyc
        tot = 0.0
        for shift in (base - cyc, base, base + cyc):  # a step may straddle a cycle boundary
            tot += node_model.signal_gamma_explicit([(a + shift, b + shift) for a, b in wins], t, self.dt) * self.dt
        return min(1.0, tot / self.dt)

    def step(self, demand_pcu_s: Mapping[str, float] | None = None) -> dict[str, float]:
        """Advance one ``dt``; ``demand_pcu_s[origin_node]`` is the arrival rate [PCU/s].  Returns the step totals."""
        demand = dict(demand_pcu_s or {})
        for nid, d in demand.items():
            if nid not in self.queue:
                raise ValueError(f"{nid!r} is not an origin node")
            if not math.isfinite(float(d)) or float(d) < 0.0:
                raise ValueError(f"demand at {nid!r} must be finite and >= 0")
        eff_lam, eff_omg = self._waves()
        cfl = float(np.max(np.maximum(eff_lam, eff_omg)))
        self.max_cfl = max(self.max_cfl, cfl)
        if cfl > 1.0 + 1e-12:
            raise RuntimeError(f"CFL condition violated at step {self.k} (max {cfl:.6f})")
        Qc = self.qstep * self.cap_f
        S = np.minimum(eff_lam * self.n, Qc)
        R = np.minimum(Qc, eff_omg * np.maximum(0.0, self.storage - self.n))
        # a closed link accepts nothing at its entry cell
        for li in np.nonzero(self.closed)[0]:
            R[self.first_cell[li]] = 0.0

        inflow = np.zeros(self.n_cells)
        outflow = np.zeros(self.n_cells)
        y = np.minimum(S[self.int_up], R[self.int_down])
        outflow[self.int_up] += y
        inflow[self.int_down] += y

        step_inflow = 0.0
        step_outflow = 0.0
        new_queue = dict(self.queue)
        for nid, nd in self.nodes.items():
            inc, out = self.inc[nid], self.out[nid]
            is_origin = nd["origin"]
            if not inc and not is_origin:
                continue
            s_in: list[float] = []
            prio: list[float] = []
            rows: list[list[float]] = []
            for li in inc:
                s = float(S[self.last_cell[li]])
                ctrl = nd.get("control", "none")
                if nid in self.outage and ctrl == "signal":
                    ctrl = "stop"
                if ctrl != "none":
                    q_eff = float(Qc[self.last_cell[li]])
                    if ctrl == "stop":
                        s = min(s, node_model.apply_control(q_eff, "stop", kappa_stop=float(nd.get("kappa_stop", 0.55))))
                    else:
                        s = min(s, node_model.apply_control(q_eff, "signal", gamma=self._gamma(nd, self.link_ids[li], self.t)))
                s_in.append(s)
                w = nd.get("priorities", {}).get(self.link_ids[li])
                prio.append(float(w) if w is not None else max(float(self.qstep[self.last_cell[li]]), 1e-12))
                b = self.beta[li]
                row = [0.0] * len(out)
                for nxt, r in zip(b["next"], b["ratio"]):
                    row[out.index(nxt)] = r
                rows.append(row + ([b["sink"]] if nd["sink"] else []))
            if is_origin:
                avail = float(demand.get(nid, 0.0)) * self.dt + self.queue[nid]
                s_in.append(avail)
                prio.append(max(sum(float(self.qstep[self.first_cell[o]]) for o in out), 1e-12) * float(nd.get("origin_priority", 1.0)))
                rows.append(list(self.origin_split[nid]) + ([0.0] if nd["sink"] else []))
            r_out = [float(R[self.first_cell[o]]) for o in out] + ([math.inf] if nd["sink"] else [])
            if not r_out:
                continue
            res = node_model.node_flows(s_in, r_out, rows, prio)
            for k_in, li in enumerate(inc):
                yv = res["y_in"][k_in]
                outflow[self.last_cell[li]] += yv
                self.link_outflow[li] += yv
            for k_out, o in enumerate(out):
                tot = float(sum(res["y_move"][i][k_out] for i in range(len(s_in))))
                inflow[self.first_cell[o]] += tot
                self.link_inflow[o] += tot
            if nd["sink"]:
                k_s = len(out)
                for i, li in enumerate(inc):
                    step_outflow += res["y_move"][i][k_s]
            if is_origin:
                moved = float(sum(res["y_move"][len(inc)][k] for k in range(len(out))))
                step_inflow += moved
                new_queue[nid] = max(0.0, s_in[-1] - moved)

        # trips ending at a sink leave the network: they are in y_in of the last cell but not in any inflow
        new_n = self.n + inflow - outflow
        if not np.all(np.isfinite(new_n)):
            raise RuntimeError(f"non-finite vehicle count at step {self.k}")
        low = float(new_n.min())
        self.min_count = min(self.min_count, low)
        if low < -_EPS_NEG:
            raise RuntimeError(f"negative vehicle count ({low:.3e}) at step {self.k}")
        neg = new_n < 0.0
        if neg.any():
            self.roundoff_clipped += float(-new_n[neg].sum())
            new_n[neg] = 0.0
        if float((new_n - self.storage).max()) > _EPS_STORAGE:
            raise RuntimeError(f"cell storage exceeded at step {self.k}")
        self.n = new_n
        self.queue = new_queue
        self.cum_demand += sum(float(d) for d in demand.values()) * self.dt
        self.cum_inflow += step_inflow
        self.cum_outflow += step_outflow
        qsum = float(sum(self.queue.values()))
        total_input = self.cum_demand  # all demand is buffered in the origin queue
        resid = self.initial_inventory + total_input - self.cum_outflow - float(self.n.sum()) - qsum
        rel = abs(resid) / max(1.0, total_input)
        self.max_rel_mass_error = max(self.max_rel_mass_error, rel)
        if abs(resid) > 1e-8 * max(1.0, total_input):
            raise RuntimeError(f"vehicle conservation invariant failed at step {self.k} (residual {resid:.3e})")
        self.t += self.dt
        self.k += 1
        return {"inflow": step_inflow, "outflow": step_outflow, "mass_residual": resid, "max_cfl": cfl}

    # ------------------------------------------------------------------------------------------------ output
    def vehicles_in_network(self) -> float:
        """Sum of cell counts (origin queues are outside the sum, §18.2)."""
        return float(self.n.sum())

    def cell_speed_kmh(self) -> np.ndarray:
        """Cell speed [km/h] (§3.9 with the simulator's convention: free speed up to the effective critical density, then the
        congested wave speed, never below 0.5 m/s; 0 when the capacity factor is 0)."""
        cf, sf = self.cap_f, self.spd_f
        rho = self.n / (self.lanes * self.dx)
        eff_free = self.vf * sf
        eff_crit = self.rho_c * (cf / np.maximum(sf, 1e-12))
        eff_wave = self.w * cf * (self.rho_j - self.rho_c) / np.maximum(1e-12, self.rho_j - eff_crit)
        cong = np.maximum(0.5, eff_wave * (self.rho_j - rho) / np.maximum(rho, 1e-12))
        v = np.where(rho <= eff_crit, eff_free, cong)
        return np.where(cf <= 0.0, 0.0, v) * 3.6

    def cell_states(self) -> list[dict[str, Any]]:
        """Snapshot in the §18.2 contract (:func:`viz_contract.check_cell_states` accepts it): link by link, cell by cell."""
        spd = self.cell_speed_kmh()
        out: list[dict[str, Any]] = []
        for li, lid in enumerate(self.link_ids):
            a = int(self.c_start[li])
            for j in range(int(self.c_n[li])):
                c = a + j
                n = float(self.n[c])
                out.append(
                    {
                        "id": f"{lid}:{j + 1:02d}",
                        "link_id": lid,
                        "cell_index": j,
                        "position_m": (j + 0.5) * float(self.dx[c]),
                        "length_m": float(self.dx[c]),
                        "count_pcu": n,
                        "storage_pcu": float(self.storage[c]),
                        "density_pcu_per_km_per_lane": n * 1000.0 / (float(self.lanes[c]) * float(self.dx[c])),
                        "critical_density_pcu_per_km_per_lane": float(self.rho_c[c]) * 1000.0,
                        "jam_density_pcu_per_km_per_lane": float(self.rho_j[c]) * 1000.0,
                        "speed_kmh": float(spd[c]),
                        "capacity_factor": float(self.cap_f[c]),
                        "speed_factor": float(self.spd_f[c]),
                        "occupancy_ratio": min(1.0, max(0.0, n / float(self.storage[c]))),
                    }
                )
        return out

    def report(self) -> dict[str, Any]:
        return {
            "steps": self.k,
            "time_s": self.t,
            "vehicles_in_network": self.vehicles_in_network(),
            "origin_queue": dict(self.queue),
            "cumulative_demand": self.cum_demand,
            "cumulative_inflow": self.cum_inflow,
            "cumulative_outflow": self.cum_outflow,
            "invariants": {
                "inv_01_max_relative_mass_error": self.max_rel_mass_error,
                "inv_02_max_cfl": self.max_cfl,
                "inv_09_min_cell_count_pcu": self.min_count,
                "roundoff_clipped_pcu": self.roundoff_clipped,
            },
        }


def routing_from_paths(
    network: CtmNetwork,
    od_demand: Mapping[tuple[str, str], float],
    paths: Mapping[tuple[str, str], Sequence[Sequence[str]]],
    shares: Mapping[tuple[str, str], Sequence[float]],
) -> dict[str, Any]:
    """Turning ratios and origin splits from route shares (§3.4.3).  ``paths[(origin_node, dest_node)]`` are link-id sequences; the
    result is what :meth:`CtmNetwork.set_routing` accepts (``beta`` rows keyed by link, ``None`` = trip ends)."""
    flows: list[tuple[Sequence[str], float]] = []
    split: dict[str, dict[str, float]] = {}
    for od, d in od_demand.items():
        d = float(d)
        if d == 0.0:
            continue
        ps, ss = paths[od], shares[od]
        if len(ps) != len(ss) or abs(sum(ss) - 1.0) > 1e-9:
            raise ValueError(f"OD {od!r}: shares must align with paths and sum to one")
        for p, s in zip(ps, ss):
            if not p or str(network.links[network.link_index[p[0]]]["from_node"]) != od[0]:
                raise ValueError(f"OD {od!r}: a path does not start at the origin node")
            if str(network.links[network.link_index[p[-1]]]["to_node"]) != od[1]:
                raise ValueError(f"OD {od!r}: a path does not end at the destination node")
            flows.append((p, d * s))
            split.setdefault(od[0], {})
            split[od[0]][p[0]] = split[od[0]].get(p[0], 0.0) + d * s
    ptt = node_model.path_to_turning(flows)
    for nid, row in split.items():
        tot = sum(row.values())
        split[nid] = {k: v / tot for k, v in row.items()}
    return {"beta": ptt["beta"], "origin_split": split, "no_flow": ptt["no_flow"]}
