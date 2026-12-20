/**
 * Metro of the living city: ping-pong trains on the synthetic line(s) with individual passengers.
 *
 * Kinematics: each train accelerates at 1.0 m/s2 up to the line speed, brakes at 1.1 m/s2 to stop exactly at the next station
 * (v <= sqrt(2 b d)), dwells `metroDwellS` and then continues; at a terminus it dwells and reverses.  A moving-block rule keeps trains
 * of the same direction at least `MIN_BLOCK` m apart.  Passengers are agents: the planner calls `enqueue()` when an agent reaches a
 * platform, boarding happens during dwell (capacity-limited), alighting when the train stops at the passenger's destination.
 * Status: "normal" | "reduced" (half speed, double dwell) | "suspended" (trains hold at the next station); closed stations are skipped.
 * Constants are label U (not calibrated to Hanoi Metro operations).
 */
import type { Params } from "./params";
import type { Rng } from "./rng";
import type { World, WMetro } from "./world";

export type MetroStatus = "normal" | "reduced" | "suspended";
export type TrainState = "dwell" | "run";

export interface Rider {
  agent: number;
  to: number; // destination station index
}

export interface Train {
  id: number;
  line: number;
  dir: 1 | -1;
  s: number;
  v: number;
  state: TrainState;
  next: number; // station index being approached / currently dwelling at
  dwellLeft: number;
  riders: Rider[];
}

export interface LineState {
  line: WMetro;
  trains: Train[];
  platform: Rider[][][]; // [station][direction index (0: +1, 1: -1)] waiting passengers
  status: MetroStatus;
  stationClosed: boolean[];
  stations: number[]; // station arc positions, ascending
  stationIdx: number[]; // map ascending position -> index into line.stations
}

const ACC = 1.0;
const DEC = 1.1;
const MIN_BLOCK = 180;

export class Metro {
  /** orchestrator output: multiplies the platform dwell time (shorter = more throughput, but less boarding time) */
  dwellMult = 1;
  readonly lines: LineState[] = [];
  /** called when a passenger leaves a train at station `station` of `line` */
  onAlight: (agent: number, line: number, station: number) => void = () => undefined;
  /** called when a waiting passenger boards a train */
  onBoard: (agent: number, line: number) => void = () => undefined;
  private readonly params: Params;
  private nextTrain = 1;

  constructor(world: World, params: Params, rng: Rng) {
    this.params = params;
    const r = rng.fork("metro");
    world.metro.forEach((line, li) => {
      const order = line.stations.map((st, i) => ({ s: st.s, i })).sort((a, b) => a.s - b.s);
      const st: LineState = {
        line, trains: [], platform: line.stations.map(() => [[], []]), status: "normal", stationClosed: line.stations.map(() => false),
        stations: order.map((o) => o.s), stationIdx: order.map((o) => o.i),
      };
      this.lines.push(st);
      const oneWay = line.len / (params.transit.metroSpeedKmh / 3.6) * 1.25 + st.stations.length * params.transit.metroDwellS;
      const n = Math.max(2, Math.round((2 * oneWay) / params.transit.metroHeadwayS));
      for (let k = 0; k < n; k++) {
        const pos = ((k + r.range(0, 0.2)) / n) * 2 * st.stations.length; // unfolded position, in stations
        const fold = pos % (2 * st.stations.length);
        const dir: 1 | -1 = fold < st.stations.length ? 1 : -1;
        const idx = Math.max(0, Math.min(st.stations.length - 1, Math.floor(dir === 1 ? fold : 2 * st.stations.length - fold - 1e-6)));
        st.trains.push({ id: this.nextTrain++, line: li, dir, s: st.stations[idx]!, v: 0, state: "dwell", next: idx, dwellLeft: r.range(2, params.transit.metroDwellS), riders: [] });
      }
    });
  }

  setStatus(line: number, status: MetroStatus): void {
    const l = this.lines[line];
    if (l) l.status = status;
  }

  setStationClosed(line: number, station: number, closed: boolean): void {
    const l = this.lines[line];
    if (l) l.stationClosed[station] = closed;
  }

  /** Station (index into `line.stations`) of ascending order position `k`. */
  stationAt(line: number, k: number): number {
    return this.lines[line]!.stationIdx[k]!;
  }

  /** Position (ascending order) of a station index. */
  orderOf(line: number, station: number): number {
    return this.lines[line]!.stationIdx.indexOf(station);
  }

  enqueue(line: number, station: number, to: number, agent: number): void {
    const L = this.lines[line]!;
    const dirIdx = this.orderOf(line, to) > this.orderOf(line, station) ? 0 : 1;
    L.platform[station]![dirIdx]!.push({ agent, to });
  }

  /** Remove a waiting passenger (agent gave up). */
  dequeue(line: number, station: number, agent: number): void {
    for (const q of this.lines[line]!.platform[station]!) {
      const i = q.findIndex((r) => r.agent === agent);
      if (i >= 0) q.splice(i, 1);
    }
  }

  step(t: number, dt: number): void {
    void t;
    const p = this.params.transit;
    for (const L of this.lines) {
      const vmaxBase = p.metroSpeedKmh / 3.6;
      const vmax = L.status === "reduced" ? vmaxBase * 0.5 : vmaxBase;
      const nst = L.stations.length;
      for (const tr of L.trains) {
        if (tr.state === "dwell") {
          const k = tr.next;
          const stIdx = L.stationIdx[k]!;
          if (tr.dwellLeft === Infinity || tr.dwellLeft > 0) {
            // exchange passengers once at the start of the dwell and again as dwell proceeds (boarding is capacity limited)
            this.exchange(L, tr, k, stIdx);
          }
          tr.dwellLeft -= dt;
          if (tr.dwellLeft <= 0 && L.status !== "suspended") {
            if (k === nst - 1 && tr.dir === 1) tr.dir = -1;
            else if (k === 0 && tr.dir === -1) tr.dir = 1;
            let nk = k + tr.dir;
            while (nk >= 0 && nk < nst && L.stationClosed[L.stationIdx[nk]!] && nk !== 0 && nk !== nst - 1) nk += tr.dir;
            tr.next = Math.max(0, Math.min(nst - 1, nk));
            tr.state = "run";
          }
          continue;
        }
        // running
        const target = L.stations[tr.next]!;
        const dist = (target - tr.s) * tr.dir;
        let vLim = Math.min(vmax, Math.sqrt(2 * DEC * Math.max(0, dist)));
        for (const o of L.trains) {
          if (o === tr || o.dir !== tr.dir) continue;
          const gap = (o.s - tr.s) * tr.dir;
          if (gap > 0 && gap < MIN_BLOCK + 400) vLim = Math.min(vLim, Math.sqrt(2 * DEC * Math.max(0, gap - MIN_BLOCK)));
        }
        tr.v = tr.v < vLim ? Math.min(vLim, tr.v + ACC * dt) : Math.max(vLim, tr.v - DEC * 1.5 * dt);
        tr.s += tr.dir * tr.v * dt;
        if (dist < 0.4 && tr.v < 1.2 || dist <= 0) {
          tr.s = target;
          tr.v = 0;
          tr.state = "dwell";
          tr.dwellLeft = p.metroDwellS * (L.status === "reduced" ? 2 : 1) * this.dwellMult;
        }
      }
    }
  }

  private exchange(L: LineState, tr: Train, k: number, stIdx: number): void {
    // alight
    for (let i = tr.riders.length - 1; i >= 0; i--) {
      const r = tr.riders[i]!;
      if (r.to === stIdx) {
        tr.riders.splice(i, 1);
        this.onAlight(r.agent, tr.line, stIdx);
      }
    }
    // end of line: everybody leaves (train turns around)
    if ((k === 0 && tr.dir === -1) || (k === L.stations.length - 1 && tr.dir === 1)) {
      while (tr.riders.length) this.onAlight(tr.riders.pop()!.agent, tr.line, stIdx);
    }
    // board (direction the train will leave in)
    const leave = (k === L.stations.length - 1 ? -1 : k === 0 ? 1 : tr.dir) as 1 | -1;
    const q = L.platform[stIdx]![leave === 1 ? 0 : 1]!;
    const cap = this.params.transit.metroCapacity;
    let moved = 0;
    while (q.length && tr.riders.length < cap && moved < 40) {
      const r = q.shift()!;
      tr.riders.push(r);
      this.onBoard(r.agent, tr.line);
      moved++;
    }
  }

  /** Number of waiting passengers and riders (for KPI). */
  load(): { waiting: number; riding: number; trains: number } {
    let waiting = 0;
    let riding = 0;
    let trains = 0;
    for (const L of this.lines) {
      for (const p of L.platform) for (const q of p) waiting += q.length;
      for (const tr of L.trains) {
        riding += tr.riders.length;
        trains++;
      }
    }
    return { waiting, riding, trains };
  }
}
