"""MOD-TRFM focus zone: vehicles with IDM/MOBIL inside an edge, and the macro <-> micro flux matching (DOC-02 3.7.1-3.7.3).

Scope and honesty
-----------------
* The zone is an *isolated* component: it is NOT wired into ``simulator.py`` (a hashed file) -- it exposes the interface that the
  macro cells need: ``step(Q_entry, S_up, R_down, v_ins)`` returns the PCU actually taken from the upstream cell (``y_in``), the
  acceptance ``R_zone`` it reports upstream and the PCU handed to the downstream cell (``out_pcu``).
* Every result is labelled ``OUTSIDE_VALIDITY_DOMAIN`` / E-SIM-012 until ``validated=True`` (ASM-13: IDM/MOBIL is not valid for
  mixed motorcycle flow).
* Conservation is in **PCU** (3.7.3 / INV-01):  sum PCE(micro) + a_in  changes only by  y_in - out_pcu  (residual <= 1e-9).
  ``b_out`` is a *permission budget*, not vehicles, so it is not in the total.

Interpretation choices (marked U; recorded in PROGRESS)
-------------------------------------------------------
1. ENTRY samples the vehicle class once and **holds** it until the accumulator ``a_in`` reaches its PCE (``hold_class=True``).
   The doc's pseudo-code re-samples at every ``while a_in >= PCE(k)`` test; with ``hold_class=False`` that literal reading is
   available, but it starves the large classes (a bus needs a_in >= 2.5, which a car/motorcycle draw empties first), so the
   inserted class mix is no longer the declared shares (tested).
2. With several lanes the entry demand uses the number of vehicles that fit, summed over the lanes
   (reduces to the doc's formula for one lane); a vehicle is inserted in the lane with the largest free gap.
3. Exit permission is granted to the head vehicle of each lane, in order of position, while the cumulative PCE does not exceed
   ``b_out``; a head vehicle without permission sees the boundary as a standing obstacle (v_lead = 0, gap = L - x).
4. MOBIL ``a_bias`` is added to the threshold for moves to the left (lane + 1) and subtracted for moves to the right.
5. **Spec defect in the ENTRY demand.** 3.7.3 writes R_zone = max{0, min{Q_entry, room} - a_in}.  Q_entry is a per-step flow cap
   (e.g. 1800 PCU/h x 0.5 s = 0.25 PCU/step) while a_in is a stock that must reach PCE(k) (>= 0.2, a car 1.0) before a vehicle appears;
   subtracting the stock from the flow cap makes R_zone = 0 as soon as a_in >= Q_entry, so no vehicle is ever inserted when
   Q_entry < PCE (reproduced with ``entry_formula="doc_literal"``).  The default ``"stock_corrected"`` subtracts the stock from the
   *room* term only: R_zone = min{Q_entry, max{0, PCE-bar (g - s0)/(l + s0 + v_ins T) - a_in}}.
6. Overlap (gap <= 0) is a numerical incident: counted, the follower is reset to gap s0, the run is flagged ``degraded``.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
from typing import Any, Mapping, Sequence

import numpy as np

import microscopic as mic

PCE_DEFAULT = {"BIKE": 0.2, "MC": 0.3, "CAR": 1.0, "TRK2": 2.0, "BUS_L": 2.5, "TRAILER": 4.0}  # TCVN 4054 Table 2 starting values (W)
DEFAULT_SHARES = {"CAR": 1.0}


class MicroBudgetError(RuntimeError):
    """More micro vehicles than ``micro_vehicle_cap`` could exist (E-SIM-007: refuse to enable / shrink the zone)."""

    code = "E-SIM-007"


def stream_seed(master: int, *key: Any) -> int:
    """64-bit seed of the named RNG stream ``key`` under ``master`` (DAT-PRM-15; SHA-256; module prefix "trfm")."""
    text = "|".join(["trfm", str(int(master)), *(str(k) for k in key)])
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


def mean_pce(shares: Mapping[str, float], pce: Mapping[str, float] | None = None) -> float:
    """PCE-bar = sum_k s_k PCE_k for shares by vehicle count (sum 1)  (3.6; doc example 0.498)."""
    table = {**PCE_DEFAULT, **(pce or {})}
    unknown = [k for k in shares if k not in table]
    if unknown:
        raise ValueError(f"unknown vehicle classes {unknown}")
    tot = sum(shares.values())
    if not math.isclose(tot, 1.0, rel_tol=0.0, abs_tol=1e-9) or any(s < 0 for s in shares.values()):
        raise ValueError("shares must be non-negative and sum to 1")
    return sum(s * table[k] for k, s in shares.items())


def pcu_to_veh(q_pcu: float, shares: Mapping[str, float], pce: Mapping[str, float] | None = None) -> float:
    """q_veh = q_PCU / PCE-bar  (DAT-DEM-03)."""
    return q_pcu / mean_pce(shares, pce)


class Vehicle:
    __slots__ = ("vid", "cls", "pce", "x", "v", "lane", "last_lc")

    def __init__(self, vid: int, cls: str, pce: float, x: float, v: float, lane: int, last_lc: float = -math.inf) -> None:
        self.vid, self.cls, self.pce, self.x, self.v, self.lane, self.last_lc = vid, cls, pce, x, v, lane, last_lc

    def as_dict(self) -> dict[str, Any]:
        return {"vid": self.vid, "cls": self.cls, "pce": self.pce, "x": self.x, "v": self.v, "lane": self.lane, "last_lc": self.last_lc if math.isfinite(self.last_lc) else None}


class MicroZone:
    """One edge of length ``length_m`` and ``n_lanes`` lanes; x = front bumper, entry at x = 0, exit at x = length_m."""

    def __init__(
        self,
        length_m: float,
        n_lanes: int = 1,
        *,
        idm: Mapping[str, float] | None = None,
        mobil: Mapping[str, float] | None = None,
        dt_mu: float = 0.5,
        shares: Mapping[str, float] | None = None,
        pce: Mapping[str, float] | None = None,
        seed: int = 0,
        micro_vehicle_cap: int = 200,
        enable_lane_change: bool = True,
        hold_class: bool = True,
        validated: bool = False,
        v_f_max: float | None = None,
        t0: float = 0.0,
        strict_budget: bool = True,
        entry_formula: str = "stock_corrected",
    ) -> None:
        if not (length_m > 0.0 and math.isfinite(length_m)):
            raise ValueError("length_m must be positive")
        if int(n_lanes) != n_lanes or n_lanes < 1:
            raise ValueError("n_lanes must be a positive integer")
        if not (0.0 < dt_mu <= mic.DT_MU_MAX_S):
            raise ValueError("E-SIM-012: dt_mu must be in (0, 1] s")
        self.idm = {**mic.DEFAULT_IDM, **(idm or {})}
        bad = mic.idm_param_violations(self.idm, v_f_max)
        if bad:
            raise ValueError("E-SIM-012: IDM parameters outside DAT-PRM-01: " + "; ".join(bad))
        self.mobil = {**mic.DEFAULT_MOBIL, **(mobil or {})}
        if not (0.0 <= self.mobil["p"] <= 1.0 and self.mobil["b_safe"] > 0.0 and self.mobil["a_th"] >= 0.0 and self.mobil["t_lc"] >= 0.0):
            raise ValueError("MOBIL parameters outside their domain (p in [0,1], b_safe > 0, a_th >= 0, T_lc >= 0)")
        self.length, self.n_lanes, self.dt = float(length_m), int(n_lanes), float(dt_mu)
        self.shares = dict(shares or DEFAULT_SHARES)
        self.pce = {**PCE_DEFAULT, **(pce or {})}
        mean_pce(self.shares, self.pce)  # validates the shares
        unknown = [k for k in self.shares if k not in self.pce]
        if unknown:
            raise ValueError(f"unknown vehicle classes {unknown}")
        self._classes = sorted(k for k, s in self.shares.items() if s > 0)  # deterministic order (INV-13)
        self.pce_max = max(self.pce.values())
        self.cap, self.enable_lc, self.hold_class, self.validated = int(micro_vehicle_cap), bool(enable_lane_change), bool(hold_class), bool(validated)
        if entry_formula not in ("stock_corrected", "doc_literal"):
            raise ValueError("entry_formula must be 'stock_corrected' or 'doc_literal'")
        self.entry_formula = entry_formula
        self.seed = int(seed)
        self.rng = np.random.default_rng(stream_seed(self.seed, "trfm-insert"))
        pf = self.preflight()
        if strict_budget and not pf["ok"]:
            raise MicroBudgetError(f"E-SIM-007: the zone can hold {pf['max_vehicles']} vehicles > micro_vehicle_cap = {self.cap}")
        # state
        self.t, self.k = float(t0), 0
        self.vehicles: list[Vehicle] = []
        self.next_vid = 0
        self.a_in = 0.0
        self.b_out = 0.0
        self.pending_cls: str | None = None
        self.in_total = 0.0
        self.out_total = 0.0
        self.initial_pcu = 0.0
        self.degraded = False
        self.incidents = {"overlap": 0, "boundary_overrun": 0, "exit_without_budget": 0}
        self.lane_changes = 0
        self.inserted_by_class: dict[str, int] = {k: 0 for k in self._classes}
        self._perm: set[int] = set()

    # ------------------------------------------------------------------ budget / validity / preflight
    def preflight(self) -> dict[str, Any]:
        """E-SIM-007: the jam capacity n_lanes * floor(L / (l_veh + s0)) bounds the vehicle count and must be <= micro_vehicle_cap."""
        n_max = self.n_lanes * int(math.floor(self.length / (self.idm["l_veh"] + self.idm["s0"])))
        return {"ok": n_max <= self.cap, "max_vehicles": n_max, "cap": self.cap, "code": None if n_max <= self.cap else "E-SIM-007"}

    def macro_consistency(self, q_max_macro_h: float, rho_j_macro_km: float, tol: float = 0.10) -> dict[str, Any]:
        """The +-10 % macro/micro fundamental-diagram check of 3.7.1 (violation => E-SIM-012)."""
        return mic.macro_consistency(self.idm, q_max_macro_h, rho_j_macro_km, tol)

    def validity(self) -> dict[str, Any]:
        return {"label": "VALIDATED", "code": None} if self.validated else dict(mic.VALIDITY_LABEL)

    # ------------------------------------------------------------------ state helpers
    def add_vehicle(self, cls: str, x: float, v: float, lane: int = 0) -> Vehicle:
        """Seed an initial vehicle (counted in ``initial_pcu``).  The gap to its neighbours in the lane must be positive."""
        if cls not in self.pce:
            raise ValueError(f"unknown class {cls}")
        if not (0 <= lane < self.n_lanes and 0.0 <= x <= self.length and v >= 0.0):
            raise ValueError("vehicle outside the zone")
        veh = Vehicle(self.next_vid, cls, self.pce[cls], float(x), float(v), int(lane))
        for o in self.vehicles:
            if o.lane == lane and abs(o.x - x) < self.idm["l_veh"]:
                raise ValueError("overlapping initial vehicles")
        self.next_vid += 1
        self.vehicles.append(veh)
        self.initial_pcu += veh.pce
        if len(self.vehicles) > self.cap:
            raise MicroBudgetError("E-SIM-007: micro_vehicle_cap exceeded")
        return veh

    def total_pcu(self) -> float:
        """sum PCE(micro) + a_in (the part of the macro->micro transfer that is not yet a vehicle)."""
        return sum(v.pce for v in self.vehicles) + self.a_in

    def conservation_residual(self) -> float:
        """|total - (initial + y_in_cumulative - out_cumulative)|; must be <= 1e-9 PCU (TST-UNIT-04 / INV-01)."""
        return abs(self.total_pcu() - (self.initial_pcu + self.in_total - self.out_total))

    def _by_lane(self) -> list[list[Vehicle]]:
        lanes: list[list[Vehicle]] = [[] for _ in range(self.n_lanes)]
        for v in self.vehicles:
            lanes[v.lane].append(v)
        for ln in lanes:
            ln.sort(key=lambda u: (-u.x, u.vid))
        return lanes

    def _g_entry(self, lane_list: Sequence[Vehicle]) -> float:
        """Distance from the entry to the rear of the last micro vehicle of a lane (the whole edge for an empty lane)."""
        if not lane_list:
            return self.length
        return min(u.x - self.idm["l_veh"] for u in lane_list)

    # ------------------------------------------------------------------ ENTRY (macro -> micro)
    def _sample_class(self) -> str:
        r = float(self.rng.random())
        total = sum(self.shares[k] for k in self._classes)
        acc = 0.0
        for k in self._classes:
            acc += self.shares[k] / total
            if r < acc:
                return k
        return self._classes[-1]

    def entry(self, Q_entry: float, S_up: float, v_ins: float) -> dict[str, Any]:
        """R_zone = max{0, min{Q_entry, PCE-bar (g - s0)/(l + s0 + v_ins T)} - a_in};  y_in = min{S_up, R_zone};  a_in += y_in;
        then insert vehicles (x = 0, v = v_ins) while a_in >= PCE(k) and the gap of some lane is >= s0 + v_ins T."""
        if Q_entry < 0.0 or S_up < 0.0 or not (0.0 <= v_ins <= self.idm["v0"] + 1e-12):
            raise ValueError("Q_entry, S_up >= 0 and 0 <= v_ins <= v0 are required")
        l, s0, T = self.idm["l_veh"], self.idm["s0"], self.idm["T"]
        need = s0 + v_ins * T
        lanes = self._by_lane()
        gaps = [self._g_entry(ln) for ln in lanes]
        fit = sum(max(0.0, g - s0) / (l + s0 + v_ins * T) for g in gaps)
        pbar = mean_pce(self.shares, self.pce)
        if self.entry_formula == "doc_literal":
            r_zone = max(0.0, min(Q_entry, pbar * fit) - self.a_in)  # as written in 3.7.3 -- deadlocks when Q_entry < PCE (see module doc)
        else:
            r_zone = min(Q_entry, max(0.0, pbar * fit - self.a_in))  # a_in is a STOCK: it reduces the room, not the per-step flow cap
        y_in = min(S_up, r_zone)
        self.a_in += y_in
        self.in_total += y_in
        inserted: list[int] = []
        while True:
            if self.pending_cls is None:
                self.pending_cls = self._sample_class()
            k = self.pending_cls
            if self.a_in < self.pce[k]:
                if not self.hold_class:
                    self.pending_cls = None  # literal reading of the doc: a fresh draw at the next test
                break
            lane_idx = max(range(self.n_lanes), key=lambda i: (self._g_entry(lanes[i]), -i))
            if self._g_entry(lanes[lane_idx]) < need:
                break  # no room: the PCU stays in the accumulator (it is part of the state)
            if len(self.vehicles) >= self.cap:
                raise MicroBudgetError("E-SIM-007: micro_vehicle_cap reached")
            veh = Vehicle(self.next_vid, k, self.pce[k], 0.0, float(v_ins), lane_idx)
            self.next_vid += 1
            self.vehicles.append(veh)
            lanes[lane_idx].append(veh)  # the entry is the rear of the lane
            self.a_in -= self.pce[k]
            self.inserted_by_class[k] += 1
            inserted.append(veh.vid)
            self.pending_cls = None
        return {"R_zone": r_zone, "y_in": y_in, "inserted": inserted, "a_in": self.a_in}

    def insertion_speed(self, rho_last_cell_veh_km: float) -> float:
        """v_ins: the IDM equilibrium speed of the last macro cell's density (<= v0), 3.7.3."""
        if rho_last_cell_veh_km < 0.0:
            raise ValueError("density must be >= 0")
        if rho_last_cell_veh_km == 0.0:
            return self.idm["v0"]
        spacing = 1000.0 / rho_last_cell_veh_km - self.idm["l_veh"]  # front-to-rear gap of the macro cell
        return 0.0 if spacing <= self.idm["s0"] else mic.idm_equilibrium_speed(spacing, self.idm)  # at/above the IDM jam density: standstill

    # ------------------------------------------------------------------ EXIT bookkeeping (micro -> macro)
    def _refill(self, R_down: float) -> None:
        if R_down < 0.0:
            raise ValueError("R_down must be >= 0")
        self.b_out = min(self.b_out + R_down, R_down + self.pce_max)  # token bucket: no unbounded hoarding

    def _permissions(self, lanes: list[list[Vehicle]]) -> set[int]:
        heads = sorted((ln[0] for ln in lanes if ln), key=lambda u: (-u.x, u.vid))
        avail, perm = self.b_out, set()
        for h in heads:
            if avail >= h.pce:
                perm.add(h.vid)
                avail -= h.pce
        return perm

    # ------------------------------------------------------------------ dynamics
    def _lead_info(self, lane_list: Sequence[Vehicle], x: float, vid: int, pce: float) -> tuple[float, float]:
        """(v_lead, gap) of a vehicle at x in the given lane: nearest vehicle ahead, else the exit boundary rule."""
        best = None
        for u in lane_list:
            if u.vid != vid and (u.x > x or (u.x == x and vid < 0)) and (best is None or u.x < best.x):
                best = u  # a hypothetical subject (vid < 0) at the same x as a vehicle sees it as a leader with gap -l: no room
        if best is not None:
            return best.v, best.x - self.idm["l_veh"] - x
        free = (vid in self._perm) if vid >= 0 else (self.b_out >= pce)  # a hypothetical new head needs budget for its own PCE
        return (0.0, math.inf) if free else (0.0, self.length - x)  # no permission: standing obstacle at the exit

    def _follower_info(self, lane_list: Sequence[Vehicle], x: float, vid: int) -> tuple[float, float]:
        best = None
        for u in lane_list:
            if u.vid != vid and u.x < x and (best is None or u.x > best.x):
                best = u
        if best is None:
            return 0.0, math.inf
        return best.v, x - self.idm["l_veh"] - best.x

    def _accel(self, veh: Vehicle, lane_list: Sequence[Vehicle]) -> float:
        v_lead, gap = self._lead_info(lane_list, veh.x, veh.vid, veh.pce)
        if math.isinf(gap):
            return mic.idm_acceleration(veh.v, 0.0, math.inf, self.idm)
        return mic.idm_acceleration(veh.v, v_lead, gap, self.idm)

    def _lane_changes(self) -> None:
        if not self.enable_lc or self.n_lanes < 2:
            return
        for veh in sorted(self.vehicles, key=lambda u: (-u.x, u.vid)):
            lanes = self._by_lane()
            cur = lanes[veh.lane]
            lead_v, lead_gap = self._lead_info(cur, veh.x, veh.vid, veh.pce)
            fol_v, fol_gap = self._follower_info(cur, veh.x, veh.vid)
            best: tuple[float, int] | None = None
            for tgt in (veh.lane - 1, veh.lane + 1):
                if not (0 <= tgt < self.n_lanes):
                    continue
                tl = lanes[tgt]
                t_lead_v, t_lead_gap = self._lead_info(tl, veh.x, -1, veh.pce)
                t_fol_v, t_fol_gap = self._follower_info(tl, veh.x, -1)
                bias = self.mobil["a_bias"] if tgt > veh.lane else -self.mobil["a_bias"]
                res = mic.mobil_lane_change(
                    v=veh.v, lead_v=lead_v, lead_gap=lead_gap, follower_v=fol_v, follower_gap=fol_gap,
                    t_lead_v=t_lead_v, t_lead_gap=t_lead_gap, t_follower_v=t_fol_v, t_follower_gap=t_fol_gap,
                    p=self.mobil["p"], b_safe=self.mobil["b_safe"], a_th=self.mobil["a_th"], a_bias=bias,
                    idm_params=self.idm, time_since_last_change=self.t - veh.last_lc, t_lc=self.mobil["t_lc"],
                )
                if res["change_lane"]:
                    gain = res["incentive"] - res["threshold"]
                    if best is None or gain > best[0] + 1e-15:
                        best = (gain, tgt)
            if best is not None:
                veh.lane, veh.last_lc = best[1], self.t
                self.lane_changes += 1

    def step(self, Q_entry: float, S_up: float, R_down: float, v_ins: float) -> dict[str, Any]:
        """One micro-step dt_mu: ENTRY, token refill, MOBIL, IDM + semi-implicit Euler, overlap repair, EXIT."""
        ent = self.entry(Q_entry, S_up, v_ins)
        self._refill(R_down)
        self._perm = self._permissions(self._by_lane())  # for the MOBIL look-ahead
        self._lane_changes()
        lanes = self._by_lane()
        self._perm = self._permissions(lanes)  # heads may have changed
        acc = {veh.vid: self._accel(veh, lanes[veh.lane]) for veh in self.vehicles}  # parallel update from the start-of-step state
        for veh in self.vehicles:
            veh.v = max(0.0, veh.v + acc[veh.vid] * self.dt)  # a >= -b_max already enforced by the IDM
            veh.x += veh.v * self.dt
        self._repair_overlaps()
        out_pcu, out_ids = self._exits()
        self.t += self.dt
        self.k += 1
        if len(self.vehicles) > self.cap:
            raise MicroBudgetError("E-SIM-007: micro_vehicle_cap exceeded")
        return {**ent, "out_pcu": out_pcu, "exited": out_ids, "b_out": self.b_out, "n_vehicles": len(self.vehicles), "residual": self.conservation_residual(), "validity": self.validity()}

    def _repair_overlaps(self) -> None:
        """Gap <= 0 is a numerical incident: count it, reset the follower to gap s0, flag the run degraded (3.7.1)."""
        l, s0 = self.idm["l_veh"], self.idm["s0"]
        for ln in self._by_lane():
            for lead, fol in zip(ln, ln[1:]):
                if lead.x - l - fol.x <= 0.0:
                    fol.x = lead.x - l - s0
                    self.incidents["overlap"] += 1
                    self.degraded = True

    def _exits(self) -> tuple[float, list[int]]:
        out, ids = 0.0, []
        changed = True
        while changed:
            changed = False
            for ln in self._by_lane():
                if not ln:
                    continue
                head = ln[0]
                if head.x < self.length:
                    continue
                if self.b_out >= head.pce:
                    self.b_out -= head.pce
                    self.vehicles.remove(head)
                    self.out_total += head.pce
                    out += head.pce
                    ids.append(head.vid)
                    if head.vid not in self._perm:
                        self.incidents["exit_without_budget"] += 1  # permission was reserved for another lane; budget was still there
                    changed = True
                else:
                    head.x, head.v = self.length, 0.0  # the boundary is an obstacle: no crossing without budget
                    self.incidents["boundary_overrun"] += 1
        return out, ids

    # ------------------------------------------------------------------ state / determinism (INV-13)
    def state(self) -> dict[str, Any]:
        return {
            "k": self.k, "t": self.t, "a_in": self.a_in, "b_out": self.b_out, "pending_cls": self.pending_cls,
            "in_total": self.in_total, "out_total": self.out_total, "initial_pcu": self.initial_pcu, "next_vid": self.next_vid,
            "degraded": self.degraded, "incidents": dict(self.incidents), "lane_changes": self.lane_changes,
            "inserted_by_class": dict(self.inserted_by_class),
            "vehicles": [v.as_dict() for v in sorted(self.vehicles, key=lambda u: u.vid)],
            "rng": copy.deepcopy(self.rng.bit_generator.state),
        }

    def state_hash(self) -> str:
        return hashlib.sha256(json.dumps(self.state(), sort_keys=True).encode()).hexdigest()

    def restore(self, st: Mapping[str, Any]) -> None:
        """Restore a checkpoint taken with ``state()`` (replays bit-identically)."""
        self.k, self.t, self.a_in, self.b_out, self.pending_cls = st["k"], st["t"], st["a_in"], st["b_out"], st["pending_cls"]
        self.in_total, self.out_total, self.initial_pcu, self.next_vid = st["in_total"], st["out_total"], st["initial_pcu"], st["next_vid"]
        self.degraded, self.incidents, self.lane_changes = st["degraded"], dict(st["incidents"]), st["lane_changes"]
        self.inserted_by_class = dict(st["inserted_by_class"])
        self.vehicles = [Vehicle(d["vid"], d["cls"], d["pce"], d["x"], d["v"], d["lane"], -math.inf if d["last_lc"] is None else d["last_lc"]) for d in st["vehicles"]]
        self.rng.bit_generator.state = copy.deepcopy(st["rng"])
        self._perm = set()
