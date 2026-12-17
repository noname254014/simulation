"""Metro line kinematics, dwell and platform queues for the city runner (DOC-02 §9 / §11.6, label U for every default below).

One line = ordered stations at arc lengths ``s_i`` along a polyline (from ``hanoi_osm.extract_metro``).  Trains are dispatched from both
terminals every ``headway`` seconds (``metro_ops.line_status_effect`` gives the headway in force), accelerate/brake with a trapezoidal
speed profile, keep a moving-block gap to the train ahead, stop at every station, and spend ``metro.dwell_time(boardings, alightings)``
there.  Passengers arrive per station at a rate supplied by the caller; they wait on the platform (queue per direction), board up to the
free capacity and alight with a fixed share.  A suspended or closed line dispatches nothing, held trains open doors at the next station
and unload (counted), the queues grow by ``lambda dt`` (``metro_ops.suspended_accumulation``) and a share of the arrivals is diverted
to the road network (reported, never silently dropped).

Ledger (checked by the tests):  arrived = queued + onboard + alighted   (diverted passengers are not in ``arrived``).
The platform density indicator is ``metro_ops.platform_overload`` (3 pax/m2, strict) and is only an indicator.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

import metro
import metro_ops

__all__ = ["TrainParams", "Train", "MetroLine", "trapezoid_time"]


@dataclass(frozen=True)
class TrainParams:
    v_max_mps: float = 22.0          # 79 km/h                     (U)
    accel_mps2: float = 1.0          #                              (U)
    decel_mps2: float = 1.0          #                              (U)
    capacity_pax: float = 900.0      # per train                    (U)
    headway_s: float = 300.0         # peak headway                 (U)
    min_gap_m: float = 300.0         # moving-block gap behind the train ahead (U)
    alight_share: float = 0.3        # of the onboard load at an intermediate station (U)
    n_doors: int = 4
    divert_share: float = 0.4        # share of arrivals that leave for the road while the line cannot serve (U)

    def __post_init__(self) -> None:
        for name in ("v_max_mps", "accel_mps2", "decel_mps2", "capacity_pax", "headway_s", "min_gap_m"):
            v = getattr(self, name)
            if not (isinstance(v, (int, float)) and math.isfinite(v) and v > 0):
                raise ValueError(f"{name} must be positive and finite")
        if not 0.0 <= self.alight_share <= 1.0 or not 0.0 <= self.divert_share <= 1.0:
            raise ValueError("alight_share and divert_share must be in [0, 1]")


def trapezoid_time(distance_m: float, v_max: float, accel: float, decel: float) -> float:
    """Time to cover ``distance_m`` from rest to rest with a trapezoidal (or, if too short, triangular) speed profile."""
    if distance_m < 0 or v_max <= 0 or accel <= 0 or decel <= 0:
        raise ValueError("invalid trapezoid parameters")
    d_acc, d_dec = v_max * v_max / (2 * accel), v_max * v_max / (2 * decel)
    if distance_m >= d_acc + d_dec:
        return v_max / accel + v_max / decel + (distance_m - d_acc - d_dec) / v_max
    vp = math.sqrt(2.0 * distance_m * accel * decel / (accel + decel))
    return vp / accel + vp / decel


@dataclass
class Train:
    tid: str
    direction: int            # +1: station 0 -> last, -1: last -> 0
    s: float
    k: int = 0                # position in the travel order: the next/current station is order[k]
    v: float = 0.0
    onboard: float = 0.0
    state: str = "dwell"      # run | dwell | held | done
    dwell_left: float = 0.0
    at: int | None = None     # station index while stopped at a station


@dataclass
class MetroLine:
    line: Mapping[str, Any]
    params: TrainParams = field(default_factory=TrainParams)
    platform_area_m2: float = 600.0
    status: str = "normal"    # normal | degraded | suspended | closed  (DAT-MTR-06)
    eta: float = 1.0          # degraded headway factor (metro_ops.degraded_headway)

    def __post_init__(self) -> None:
        st = self.line["stations"]
        if len(st) < 2:
            raise ValueError("a line needs at least two stations")
        self.names = [s["name"] for s in st]
        self.s_st = [float(s["s_m"]) for s in st]
        if any(b <= a for a, b in zip(self.s_st, self.s_st[1:])):
            raise ValueError("stations must be strictly ordered along the line")
        self.n = len(st)
        self.q = [[0.0, 0.0] for _ in range(self.n)]      # waiting pax per station and direction (0: +1, 1: -1)
        self.trains: list[Train] = []
        self.t = 0.0
        self._serial = 0
        self._next_spawn = {1: 0.0, -1: self.params.headway_s / 2.0}
        self.blocked: set[int] = set()
        self._effect = metro_ops.line_status_effect("normal", self.params.headway_s, self.n)
        self.ledger = {"arrived": 0.0, "boarded": 0.0, "alighted": 0.0, "diverted": 0.0, "stranded_unloaded": 0.0}

    # ------------------------------------------------------------------------------------------------ helpers
    def order(self, direction: int) -> list[int]:
        return list(range(self.n)) if direction > 0 else list(range(self.n - 1, -1, -1))

    def set_status(self, status: str, *, eta: float = 1.0, blocked: Sequence[int] = ()) -> dict[str, Any]:
        """Apply ``line.status``; the effect (headway, blocked stations, service) comes from ``metro_ops.line_status_effect``."""
        if status == "suspended" and not blocked:
            raise ValueError("suspended needs the blocked station indices")
        k1, k2 = (min(blocked), max(blocked)) if blocked else (None, None)
        eff = metro_ops.line_status_effect(status, self.params.headway_s, self.n, eta=eta, k1=k1, k2=k2)
        self.status, self.eta, self._effect = status, eta, eff
        self.blocked = set(eff["blocked"])
        return eff

    def _service(self) -> bool:
        return bool(self._effect["service"])

    def _headway(self) -> float:
        return float(self._effect["headway_s"])

    def _spawn(self, direction: int) -> list[dict[str, Any]]:
        first = self.order(direction)[0]
        if any(t.direction == direction and abs(t.s - self.s_st[first]) < self.params.min_gap_m and t.state != "done" for t in self.trains):
            return []
        self._serial += 1
        tr = Train(tid=f"{self.line['id']}-{'U' if direction > 0 else 'D'}{self._serial}", direction=direction, s=self.s_st[first], k=0)
        self.trains.append(tr)
        return [self._arrive(tr, first)]

    def _arrive(self, tr: Train, i: int) -> dict[str, Any]:
        p = self.params
        last = tr.k == self.n - 1
        d = 0 if tr.direction > 0 else 1
        if i in self.blocked or not self._service():
            alight = tr.onboard                      # a disrupted station: everybody on board is unloaded, nobody boards
            board = 0.0
            self.ledger["stranded_unloaded"] += alight
            tr.state = "held"
        else:
            alight = tr.onboard if last else p.alight_share * tr.onboard
            board = 0.0 if last else min(self.q[i][d], p.capacity_pax - (tr.onboard - alight))
            tr.state = "dwell"
        board = max(0.0, board)
        self.q[i][d] -= board
        tr.onboard += board - alight
        self.ledger["boarded"] += board
        self.ledger["alighted"] += alight
        tr.dwell_left = metro.dwell_time(board, alight, p.n_doors)
        tr.at, tr.v, tr.s = i, 0.0, self.s_st[i]
        return {"train": tr.tid, "station": i, "boarded": board, "alighted": alight, "dwell_s": tr.dwell_left}

    # ---------------------------------------------------------------------------------------------------- step
    def step(self, dt_s: float, arrival_pax_s: Sequence[float]) -> dict[str, Any]:
        if not (dt_s > 0 and math.isfinite(dt_s)):
            raise ValueError("dt_s must be positive")
        if len(arrival_pax_s) != self.n or any((not math.isfinite(x)) or x < 0 for x in arrival_pax_s):
            raise ValueError("arrival_pax_s must hold one finite non-negative rate per station")
        p = self.params
        events: list[dict[str, Any]] = []
        diverted = 0.0
        for i, lam in enumerate(arrival_pax_s):
            if i in self.blocked or not self._service():
                gone = p.divert_share * lam * dt_s
                diverted += gone
                lam = lam - gone / dt_s
            self.q[i][0] += lam * dt_s / 2.0
            self.q[i][1] += lam * dt_s / 2.0
            self.ledger["arrived"] += lam * dt_s
        self.ledger["diverted"] += diverted
        n_sub = max(1, int(math.ceil(dt_s - 1e-9)))
        h = dt_s / n_sub
        for _ in range(n_sub):
            self.t += h
            if self._service() and not self.blocked:
                for dr in (1, -1):
                    if self.t >= self._next_spawn[dr] - 1e-9:
                        events.extend(self._spawn(dr))
                        self._next_spawn[dr] = max(self._next_spawn[dr], self.t - h) + self._headway()
            for tr in sorted(self.trains, key=lambda x: -x.direction * x.s):  # leaders first
                if tr.state == "done":
                    continue
                if tr.state in ("dwell", "held"):
                    if tr.state == "held" and (self._service() and tr.at not in self.blocked):
                        tr.state = "dwell"
                        tr.dwell_left = 0.0
                    if tr.state == "dwell":
                        tr.dwell_left -= h
                        if tr.dwell_left <= 0.0:
                            if tr.k == self.n - 1:
                                tr.state = "done"
                            else:
                                tr.k += 1
                                tr.state, tr.at = "run", None
                    continue
                events.extend(self._run(tr, h))
            self.trains = [t for t in self.trains if t.state != "done"]
        return {"events": events, "diverted_pax": diverted}

    def _run(self, tr: Train, h: float) -> list[dict[str, Any]]:
        p, dr = self.params, tr.direction
        tgt_i = self.order(dr)[tr.k]
        target = self.s_st[tgt_i]
        eff, at_station = target, True
        leaders = [x for x in self.trains if x is not tr and x.direction == dr and x.state != "done" and (x.s - tr.s) * dr > 1e-9]
        if leaders:
            lead = min(leaders, key=lambda x: (x.s - tr.s) * dr)
            limit = lead.s - dr * p.min_gap_m
            if (limit - tr.s) * dr < (target - tr.s) * dr:
                eff, at_station = limit, False
        d = max(0.0, (eff - tr.s) * dr)
        # largest end-of-step speed from which the train can still stop in the distance left after this step (exact for the discrete step)
        b, room = p.decel_mps2, d - 0.5 * tr.v * h
        v_allowed = 0.0 if room <= 0.0 else 0.5 * (-b * h + math.sqrt(b * b * h * h + 8.0 * b * room))
        v_new = min(tr.v + p.accel_mps2 * h, p.v_max_mps, v_allowed)
        move = 0.5 * (tr.v + v_new) * h
        if move >= d - 1e-9:
            move, v_new = d, 0.0
        tr.s += dr * move
        tr.v = v_new
        if at_station and (target - tr.s) * dr <= 1e-6 and tr.v <= 0.05:
            return [self._arrive(tr, tgt_i)]
        return []

    # ------------------------------------------------------------------------------------------------- reporting
    def queued(self) -> float:
        return math.fsum(x for row in self.q for x in row)

    def onboard(self) -> float:
        return math.fsum(t.onboard for t in self.trains)

    def ledger_residual(self) -> float:
        return self.ledger["arrived"] - self.queued() - self.onboard() - self.ledger["alighted"]

    def frame(self) -> dict[str, Any]:
        return {
            "line": self.line["id"], "status": self.status,
            "trains": [{"id": t.tid, "dir": t.direction, "s_m": t.s, "v_mps": t.v, "onboard": t.onboard, "state": t.state} for t in self.trains],
            "stations": [{"i": i, "name": self.names[i], "queue_pax": self.q[i][0] + self.q[i][1], "blocked": i in self.blocked,
                          **{k: v for k, v in metro_ops.platform_overload(self.q[i][0] + self.q[i][1], self.platform_area_m2).items() if k in ("density_pax_m2", "overloaded")}}
                         for i in range(self.n)],
        }
