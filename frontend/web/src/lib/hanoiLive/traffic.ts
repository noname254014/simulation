/**
 * Road traffic of the living city: microscopic, mixed car / motorbike / bus flow on the directed link graph.
 *
 * Longitudinal: Intelligent Driver Model (Treiber, Hennecke, Helbing 2000, Phys. Rev. E 62, 1805), evaluated against the most
 * constraining of: the leader (same or next link), a virtual obstacle at a closed gate (stop line), the destination (stop there) and a
 * speed cap for the turn ahead.  Integration: ballistic Euler, dt = 0.5 s (two-phase: all accelerations first, then all moves).
 * Lateral (Hanoi-style mixed traffic): vehicles have a continuous lateral offset `lat` (m to the right of the centre line).
 * Two vehicles interact when |dlat| < (w_i + w_j)/2 + 0.1, so motorbikes filter through gaps (gap-seeking lateral target, 1.2 m/s)
 * while cars keep lanes and change lane by a gap-advantage rule (a MOBIL-lite incentive/safety check, Kesting et al. 2007).
 * Intersections: signalised -> aspect from `Signals` (yellow: go only if comfortable braking, b = 3 m/s2, is impossible; stale-red
 * violation by "violator" drivers for the first 4 s of red); unsignalised / dark -> FIFO ticket + box exclusion (same-approach platoons may
 * share the box); every gate checks spill-back on the next link.  Nothing here uses Math.random: all draws come from a forked `Rng`.
 * All numeric constants are label U (plausible, not calibrated against Hanoi counts).
 */
import type { Params } from "./params";
import type { Rng } from "./rng";
import type { Router } from "./routing";
import { GREEN, NO_SIGNAL, RED, YELLOW, type Signals } from "./signals";
import type { World } from "./world";

export type VKind = "car" | "moto" | "bus" | "obstacle";
export type VState = "run" | "stalled" | "abandoned";

export interface Vehicle {
  id: number;
  kind: VKind;
  link: number;
  s: number; // front bumper, metres from the link start
  v: number;
  lat: number;
  latTarget: number;
  route: number[];
  ri: number;
  destS: number;
  v0f: number;
  len: number;
  wid: number;
  a: number;
  b: number;
  T: number;
  s0: number;
  agent: number; // owner (agent index) or -1
  state: VState;
  stallT: number; // seconds the vehicle has been stalled
  violator: boolean;
  decided: number; // link for which `violator` was drawn
  ticket: number;
  boxNode: number;
  boxIn: number;
  acc: number;
  born: number;
  waited: number; // seconds with v < 0.5 m/s
  dist: number;
  lcCool: number; // lane-change cool-down (s)
  tag: string; // obstacle cause: "accident" | "tree" | "debris" | "" ...
  vuln: number; // personal flood vulnerability factor ~ 1
  replanT: number; // last time a re-route was attempted
  stamp: number; // integration stamp (a vehicle that changed link this step is not moved twice)
}

const KIND = {
  car: { len: 4.5, wid: 1.8, a: 1.5, b: 2.0, s0: 2.0 },
  moto: { len: 1.9, wid: 0.7, a: 2.5, b: 3.0, s0: 1.0 },
  bus: { len: 11, wid: 2.5, a: 1.0, b: 2.0, s0: 3.0 },
  obstacle: { len: 2, wid: 1, a: 1, b: 1, s0: 1 },
};
const COMF_B = 3.0;
const LAT_SPEED = 1.2;
const HORIZON = 70;

export interface TrafficStats {
  n: number;
  moving: number;
  queued: number;
  stalled: number;
  abandoned: number;
  meanSpeed: number; // m/s over all non-obstacle vehicles
  speedRatio: number; // mean v / desired free speed, in [0, 1]
  arrived: number;
  meanTripS: number;
  byKind: Record<VKind, number>;
}

export class Traffic {
  readonly lv: Vehicle[][];
  readonly closed: Uint8Array;
  readonly speedMul: Float32Array;
  readonly depth: Float32Array; // flood depth on the carriageway (m), written by the environment
  readonly blockW: Float32Array; // lateral width (m) occupied by obstacles on each link
  readonly queue: Int16Array; // queued vehicles per link (v < 1 m/s within 45 m of the stop line)
  readonly boxes: Vehicle[][];
  readonly stats: TrafficStats = { n: 0, moving: 0, queued: 0, stalled: 0, abandoned: 0, meanSpeed: 0, speedRatio: 1, arrived: 0, meanTripS: 0, byKind: { car: 0, moto: 0, bus: 0, obstacle: 0 } };
  onArrive: (v: Vehicle) => void = () => undefined;
  private nextId = 1;
  private tick = 0;
  private winner: Int32Array;
  private tripSum = 0;
  private readonly rng: Rng;
  private removed: Vehicle[] = [];
  private readonly world: World;
  private readonly params: Params;
  private readonly signals: Signals;
  private readonly router: Router;

  constructor(world: World, params: Params, signals: Signals, router: Router, rng: Rng) {
    this.world = world;
    this.params = params;
    this.signals = signals;
    this.router = router;
    this.rng = rng.fork("traffic");
    const L = world.links.length;
    this.lv = Array.from({ length: L }, () => []);
    this.closed = new Uint8Array(L);
    this.speedMul = new Float32Array(L).fill(1);
    this.depth = new Float32Array(L);
    this.queue = new Int16Array(L);
    this.blockW = new Float32Array(L);
    this.boxes = Array.from({ length: world.nodes.length }, () => []);
    this.winner = new Int32Array(world.nodes.length).fill(-1);
  }

  /** Cost (s) of a link for routing: free-flow time inflated by current queue / depth; Infinity when closed or flooded beyond passability. */
  linkCost = (li: number): number => {
    if (this.closed[li]) return Infinity;
    const l = this.world.links[li]!;
    if (this.blockW[li]! >= l.width * 0.85) return Infinity;
    const d = this.depth[li]!;
    if (d > 0.6) return Infinity;
    const q = this.queue[li]!;
    return l.len / (l.v0 * Math.max(0.2, this.speedMul[li]! * (1 - d / 0.8))) + q * 1.6;
  };

  vehiclesOn(li: number): Vehicle[] {
    return this.lv[li]!;
  }

  /** Create a vehicle on `route[0]` at `s`.  Returns null when there is no room right now. */
  spawn(kind: Exclude<VKind, "obstacle">, route: number[], s: number, destS: number, agent: number, t: number): Vehicle | null {
    const li = route[0]!;
    const l = this.world.links[li]!;
    const k = KIND[kind];
    const sp = Math.min(Math.max(0, s), Math.max(0, l.stopS - 1.0));
    const lat = this.pickLat(kind, l.width, l.lanes);
    for (const o of this.lv[li]!) {
      if (Math.abs(o.s - sp) < o.len + k.len + 3 && Math.abs(o.lat - lat) < (o.wid + k.wid) / 2 + 0.3) return null;
    }
    // vehicles about to enter this link from upstream links must not be run over by a vehicle appearing here
    for (const pl of this.world.nodes[l.from]!.ins) {
      const pL = this.world.links[pl]!;
      for (const o of this.lv[pl]!) if (pL.len - o.s + sp < o.v * 2 + k.len + 8 + o.len) return null;
    }
    const sd = this.params.vehicles.speedSd;
    const v: Vehicle = {
      id: this.nextId++, kind, link: li, s: sp, v: 0, lat, latTarget: lat, route, ri: 0, destS, v0f: this.rng.normalClamped(1, sd, 0.7, 1.35) * this.params.vehicles.speedFactor,
      ...k, T: kind === "moto" ? this.params.vehicles.motoHeadwayS : kind === "car" ? this.params.vehicles.carHeadwayS : 1.5,
      agent, state: "run", stallT: 0, violator: false, decided: -1, ticket: -1, boxNode: -1, boxIn: -1, acc: 0, born: t, waited: 0, dist: 0, lcCool: 0, tag: "", vuln: this.rng.range(0.8, 1.25), replanT: -99, stamp: -1,
    };
    v.v = Math.min(l.v0 * 0.5, 4);
    this.insert(li, v);
    return v;
  }

  /** Static obstacle (accident, fallen tree, lodged debris ...) occupying part of a link.  Remove with `removeVehicle`. */
  addObstacle(link: number, s: number, lat: number, len: number, wid: number, tag: string, t: number): Vehicle {
    const v: Vehicle = {
      id: this.nextId++, kind: "obstacle", link, s, v: 0, lat, latTarget: lat, route: [link], ri: 0, destS: -1, v0f: 1, len, wid, a: 1, b: 1, T: 1, s0: 1, agent: -1,
      state: "stalled", stallT: 0, violator: false, decided: -1, ticket: -1, boxNode: -1, boxIn: -1, acc: 0, born: t, waited: 0, dist: 0, lcCool: 0, tag, vuln: 1, replanT: -99, stamp: -1,
    };
    this.insert(link, v);
    this.recountBlock(link);
    return v;
  }

  private recountBlock(li: number): void {
    let w = 0;
    for (const o of this.lv[li]!) if (o.kind === "obstacle") w += o.wid;
    this.blockW[li] = w;
  }

  removeVehicle(v: Vehicle): void {
    const a = this.lv[v.link]!;
    const i = a.indexOf(v);
    if (i >= 0) a.splice(i, 1);
    this.releaseBox(v);
    this.removed.push(v);
    if (v.kind === "obstacle") this.recountBlock(v.link);
  }

  private pickLat(kind: VKind, width: number, lanes: number): number {
    if (kind === "moto") return this.rng.range(0.6, Math.max(0.7, width - 0.6));
    const lane = this.rng.int(lanes);
    return ((lane + 0.5) * width) / lanes;
  }

  private insert(li: number, v: Vehicle): void {
    const a = this.lv[li]!;
    let i = a.length;
    a.push(v);
    while (i > 0 && a[i - 1]!.s < v.s) {
      a[i] = a[i - 1]!;
      i--;
    }
    a[i] = v;
  }

  private releaseBox(v: Vehicle): void {
    if (v.boxNode < 0) return;
    const b = this.boxes[v.boxNode]!;
    const i = b.indexOf(v);
    if (i >= 0) b.splice(i, 1);
    v.boxNode = -1;
    v.boxIn = -1;
  }

  /** Nearest vehicle ahead of `v` (same link, then next link) that overlaps it laterally; returns [gap, speed] or null. */
  private leader(v: Vehicle, k: number, lat: number, a: Vehicle[]): [number, number] | null {
    for (let j = k - 1, n = 0; j >= 0 && n < 12; j--, n++) {
      const o = a[j]!;
      if (Math.abs(o.lat - lat) < (o.wid + v.wid) / 2 + 0.1) return [o.s - o.len - v.s, o.v];
    }
    const nl = v.route[v.ri + 1];
    if (nl === undefined) return null;
    const L = this.world.links[v.link]!;
    const rem = L.len - v.s;
    if (rem > HORIZON) return null;
    const na = this.lv[nl]!;
    const nw = this.world.links[nl]!.width;
    for (let j = na.length - 1, n = 0; j >= 0 && n < 6; j--, n++) {
      const o = na[j]!;
      const ol = Math.min(Math.max(lat, 0.4), nw - 0.4);
      if (Math.abs(o.lat - ol) < (o.wid + v.wid) / 2 + 0.1) return [rem + o.s - o.len, o.v];
    }
    return null;
  }

  private idm(v: Vehicle, v0: number, gap: number, vl: number): number {
    const dv = v.v - vl;
    const sStar = v.s0 + Math.max(0, v.v * v.T + (v.v * dv) / (2 * Math.sqrt(v.a * v.b)));
    const g = Math.max(0.05, gap);
    return v.a * (1 - Math.pow(v.v / v0, 4) - (sStar / g) * (sStar / g));
  }

  private turnCap(v: Vehicle): number {
    const nl = v.route[v.ri + 1];
    if (nl === undefined) return 40;
    const l = this.world.links[v.link]!;
    const m = this.world.links[nl]!;
    const p0 = { x: 0, y: 0, dx: 0, dy: 0 };
    const p1 = { x: 0, y: 0, dx: 0, dy: 0 };
    l.poly.at(l.len, p0);
    m.poly.at(0, p1);
    const cos = p0.dx * p1.dx + p0.dy * p1.dy;
    return v.kind === "moto" ? 4.5 + 7 * Math.max(0, (cos + 1) / 2) : 3.5 + 8 * Math.max(0, (cos + 1) / 2);
  }

  /** Next link of `v` can take it now (space at its entrance, not closed / flooded, not near capacity). */
  private hasRoom(v: Vehicle): boolean {
    const nl = v.route[v.ri + 1];
    if (nl === undefined) return true;
    if (this.closed[nl] || this.depth[nl]! > 0.6 || this.blockW[nl]! >= this.world.links[nl]!.width * 0.85) return false;
    const na = this.lv[nl]!;
    const rear = na[na.length - 1];
    if (rear && rear.s - rear.len < v.len + (v.kind === "moto" ? 0.5 : 1.5)) return false;
    return na.length <= this.world.links[nl]!.len / 5 + 6;
  }

  /** Right-of-way / signal decision for the stop line of `v.link`.  True = may pass. */
  private gate(v: Vehicle, dStop: number, t: number): boolean {
    const l = this.world.links[v.link]!;
    const node = l.to;
    if (!this.hasRoom(v)) return false;
    if (v.boxNode === node) return true; // already holds the reservation of the box
    const asp = this.signals.aspect(node, v.link, t);
    if (asp === NO_SIGNAL) {
      const nd = this.world.nodes[node]!;
      if (nd.ins.length <= 2) return true;
      const box = this.boxes[node]!;
      const w = this.winner[node]!;
      if (w >= 0 && w !== v.link) return false;
      if (nd.control === "stop" && (v.v > 1 || dStop > 3)) return false;
      for (const o of box) if (o.boxIn !== v.link && o.state === "run") return false;
      return box.length < 8;
    }
    if (asp === GREEN) return true;
    if (v.decided !== v.link) {
      v.decided = v.link;
      v.violator = this.rng.chance(this.params.vehicles.redLightViolation * (v.kind === "moto" ? 3 : 1));
    }
    if (asp === YELLOW) return (v.v * v.v) / (2 * COMF_B) > dStop - 0.5 || (v.violator && dStop < 25);
    return asp === RED && v.violator && this.signals.redAge(node, v.link, t) < 4 && dStop < 30;
  }

  step(t: number, dt: number): void {
    const world = this.world;
    const links = world.links;
    this.tick++;
    // --- unsignalised winners (oldest ticket among approach heads) -------------------------------------------------------------
    this.winner.fill(-1);
    for (const nd of world.nodes) {
      if (nd.ins.length <= 2 || this.signals.isSignalised(nd.idx)) continue;
      let best = Infinity;
      for (const li of nd.ins) {
        const a = this.lv[li]!;
        const head = a[0];
        if (!head || head.kind === "obstacle" || head.boxNode >= 0 || links[li]!.len - head.s > 28 || !this.hasRoom(head)) continue;
        if (head.ticket < 0) head.ticket = t;
        const key = head.ticket + head.id * 1e-6;
        if (key < best) {
          best = key;
          this.winner[nd.idx] = li;
        }
      }
    }
    // --- accelerations -----------------------------------------------------------------------------------------------------------
    for (let li = 0; li < this.lv.length; li++) {
      const a = this.lv[li]!;
      if (!a.length) continue;
      const L = links[li]!;
      const depth = this.depth[li]!;
      let q = 0;
      for (let k = 0; k < a.length; k++) {
        const v = a[k]!;
        if (v.kind === "obstacle") continue;
        if (v.state !== "run") {
          v.acc = -9;
          continue;
        }
        // desired speed
        let v0 = L.v0 * v.v0f * this.speedMul[li]!;
        if (depth > 0.03) v0 *= Math.max(0.15, 1 - depth / (v.kind === "moto" ? 0.3 : 0.5));
        if (v.kind === "moto") v0 = Math.min(v0, 16.5);
        const toEnd = L.len - v.s;
        if (toEnd < 40) v0 = Math.min(v0, Math.sqrt(Math.pow(this.turnCap(v), 2) + 5 * Math.max(0, toEnd)));
        v0 = Math.max(0.8, v0);
        let acc = v.a * (1 - Math.pow(v.v / v0, 4));
        // lateral adaptation + leader
        let ld = this.leader(v, k, v.lat, a);
        if (v.lcCool > 0) v.lcCool -= dt;
        if (ld && ld[0] < (v.kind === "moto" ? 6 : 12) && v.v > ld[1] + 0.4) this.lateral(v, k, a, L.width, L.lanes, ld[0]);
        else if (v.kind === "moto" && (!ld || ld[0] > 14)) v.latTarget = this.driftTarget(v, L.width);
        ld = this.leader(v, k, v.lat, a) ?? ld;
        if (ld) acc = Math.min(acc, this.idm(v, v0, ld[0], ld[1]));
        // gate (stop line)
        const dStop = L.stopS - v.s;
        if (dStop > -0.5 && dStop < 90 && v.route[v.ri + 1] !== undefined) {
          const go = this.gate(v, dStop, t);
          if (!go) acc = Math.min(acc, this.idm(v, v0, dStop - 0.3, 0));
          else if (dStop < Math.max(3, 2 * v.v * dt + 1) && v.boxNode < 0 && !this.signals.isSignalised(L.to)) {
            const nd = world.nodes[L.to]!;
            if (nd.ins.length > 2) {
              v.boxNode = L.to;
              v.boxIn = li;
              this.boxes[L.to]!.push(v);
            }
          }
        }
        // destination
        if (v.ri === v.route.length - 1 && v.destS >= 0) acc = Math.min(acc, this.idm(v, v0, v.destS - v.s + v.s0 - 0.3, 0));
        v.acc = Math.max(-9, Math.min(v.a, acc));
        if (v.v < 1 && toEnd < 45 && v.s > L.stopS - 45) q++;
      }
      this.queue[li] = q;
    }
    // --- integrate + transitions ---------------------------------------------------------------------------------------------------
    const arrivals: Vehicle[] = [];
    for (let li = 0; li < this.lv.length; li++) {
      const a = this.lv[li]!;
      if (!a.length) continue;
      const L = links[li]!;
      const trans: Vehicle[] = [];
      for (let k = 0; k < a.length; k++) {
        const v = a[k]!;
        if (v.kind === "obstacle" || v.stamp === this.tick) continue;
        v.stamp = this.tick;
        const nv = Math.max(0, v.v + v.acc * dt);
        const ds = Math.max(0, 0.5 * (v.v + nv) * dt);
        v.v = nv;
        v.s += ds;
        v.dist += ds;
        if (nv < 0.5) v.waited += dt;
        const dl = v.latTarget - v.lat;
        const mv = LAT_SPEED * dt * (v.kind === "moto" ? 1 : 0.8);
        const nlat = v.lat + (Math.abs(dl) < mv ? dl : Math.sign(dl) * mv);
        if (Math.abs(nlat - v.lat) > 1e-9) {
          if (this.alongside(v, k, a, nlat, 0.3)) v.latTarget = v.lat; // never slide into a neighbour
          else v.lat = nlat;
        }
        if (v.state === "run" && v.ri === v.route.length - 1 && v.destS >= 0 && v.s >= v.destS - 1.5 && v.v < 0.8) arrivals.push(v);
        else if (v.s >= L.len && v.route[v.ri + 1] !== undefined) trans.push(v);
        else if (v.s > L.len + 5) v.s = L.len + 5; // dead end guard
      }
      for (const v of trans) this.transit(v, li);
      for (let k = 1; k < a.length; k++) {
        const x = a[k]!;
        let j = k;
        while (j > 0 && a[j - 1]!.s < x.s) {
          a[j] = a[j - 1]!;
          j--;
        }
        a[j] = x;
      }
    }
    for (const v of arrivals) {
      this.removeVehicle(v);
      this.stats.arrived++;
      this.tripSum += t - v.born;
      this.onArrive(v);
    }
    this.afterStep(t, dt);
  }

  private transit(v: Vehicle, li: number): void {
    const a = this.lv[li]!;
    const i = a.indexOf(v);
    if (i >= 0) a.splice(i, 1);
    const L = this.world.links[li]!;
    v.s -= L.len;
    v.ri++;
    v.link = v.route[v.ri]!;
    v.stamp = this.tick;
    v.ticket = -1;
    v.decided = -1;
    v.violator = false;
    const nl = this.world.links[v.link]!;
    v.lat = Math.min(Math.max(v.lat, v.wid / 2 + 0.2), nl.width - v.wid / 2 - 0.2);
    v.latTarget = v.kind === "moto" ? this.driftTarget(v, nl.width) : this.laneFor(v, nl);
    this.insert(v.link, v);
  }

  /** Lane for a car entering link `nl`: rightmost for a right turn at the next node, leftmost for a left turn, random for straight. */
  private laneFor(v: Vehicle, nl: { lanes: number; width: number; to: number; poly: { at(s: number, o: { x: number; y: number; dx: number; dy: number }): void }; len: number }): number {
    const nxt = v.route[v.ri + 1];
    let lane = this.rng.int(nl.lanes);
    if (nxt !== undefined && nl.lanes > 1) {
      const m = this.world.links[nxt]!;
      const p0 = { x: 0, y: 0, dx: 0, dy: 0 };
      const p1 = { x: 0, y: 0, dx: 0, dy: 0 };
      nl.poly.at(nl.len, p0);
      m.poly.at(0, p1);
      const cross = p0.dx * p1.dy - p0.dy * p1.dx; // > 0: turn left (counter-clockwise)
      if (cross < -0.45) lane = nl.lanes - 1;
      else if (cross > 0.45) lane = 0;
    }
    return ((lane + 0.5) * nl.width) / nl.lanes;
  }

  private driftTarget(v: Vehicle, width: number): number {
    const pref = Math.min(width - v.wid / 2 - 0.3, 0.72 * width);
    return Math.max(v.wid / 2 + 0.2, pref + ((v.id * 2654435761) % 1000) / 1000 * 0.8 - 0.4);
  }

  private lateral(v: Vehicle, k: number, a: Vehicle[], width: number, lanes: number, gap: number): void {
    const lo = v.wid / 2 + 0.2;
    const hi = width - v.wid / 2 - 0.2;
    if (v.kind === "moto") {
      let best = v.latTarget;
      let bestGap = gap;
      for (const off of [-0.9, 0.9, -1.8, 1.8, -2.7, 2.7]) {
        const c = v.lat + off;
        if (c < lo || c > hi) continue;
        if (this.alongside(v, k, a, c)) continue;
        const g = this.leader(v, k, c, a);
        const gg = g ? g[0] : 60;
        if (gg > bestGap + 3) {
          bestGap = gg;
          best = c;
        }
      }
      v.latTarget = best;
      return;
    }
    if (lanes < 2 || v.lcCool > 0 || v.kind === "bus") return;
    const lw = width / lanes;
    const cur = Math.min(lanes - 1, Math.max(0, Math.floor(v.lat / lw)));
    for (const ln of [cur - 1, cur + 1]) {
      if (ln < 0 || ln >= lanes) continue;
      const c = (ln + 0.5) * lw;
      if (this.alongside(v, k, a, c, 6)) continue;
      const g = this.leader(v, k, c, a);
      if ((g ? g[0] : 60) > gap + 10) {
        v.latTarget = c;
        v.lcCool = 6;
        return;
      }
    }
  }

  /** True when another vehicle occupies the lateral band [c +- w/2] within +-(len+margin) metres of v along the link. */
  private alongside(v: Vehicle, k: number, a: Vehicle[], c: number, margin = 1.5): boolean {
    for (let j = 0; j < a.length; j++) {
      if (j === k) continue;
      const o = a[j]!;
      if (Math.abs(o.lat - c) < (o.wid + v.wid) / 2 + 0.15 && o.s - o.len < v.s + margin && v.s - v.len < o.s + margin) return true;
    }
    return false;
  }

  /** Re-plan vehicles whose remaining route crosses a closed / flooded link and stall those standing in deep water. */
  private afterStep(t: number, dt: number): void {
    for (const b of this.boxes) {
      for (let i = b.length - 1; i >= 0; i--) {
        const o = b[i]!;
        if ((o.link !== o.boxIn && o.s > o.len + 3) || o.state !== "run") {
          o.boxNode = -1;
          o.boxIn = -1;
          b.splice(i, 1);
        }
      }
    }
    const st = this.stats;
    let n = 0;
    let moving = 0;
    let queued = 0;
    let stalled = 0;
    let abandoned = 0;
    let sv = 0;
    let sr = 0;
    st.byKind = { car: 0, moto: 0, bus: 0, obstacle: 0 };
    for (let li = 0; li < this.lv.length; li++) {
      const a = this.lv[li]!;
      const L = this.world.links[li]!;
      const d = this.depth[li]!;
      for (const v of a) {
        st.byKind[v.kind]++;
        if (v.kind === "obstacle") continue;
        n++;
        if (v.state === "run") {
          const thr = (v.kind === "moto" ? 0.28 : v.kind === "bus" ? 0.7 : 0.42) * v.vuln;
          if (d > thr && v.v < 3) {
            v.state = "stalled";
            v.stallT = 0;
          } else if (v.waited > 900 && v.v < 0.3) v.state = "abandoned"; // hopelessly stuck: the driver leaves the vehicle
          if (v.route[v.ri + 1] !== undefined && L.len - v.s < 50 && v.s > 3) this.checkRoute(v, t);
          if (v.v > 0.5) moving++;
          else if (v.waited > 3) queued++;
          sv += v.v;
          sr += Math.min(1, v.v / Math.max(1, L.v0 * v.v0f));
        } else {
          stalled++;
          v.stallT += dt;
          const thr = (v.kind === "moto" ? 0.28 : 0.42) * v.vuln;
          if (v.state === "stalled" && d < 0.6 * thr && v.stallT > 60) v.state = "run";
          else if (v.state === "stalled" && v.stallT > 600 && d > 0.3 * thr) v.state = "abandoned";
          if (v.state === "abandoned") abandoned++;
          sr += 0;
        }
      }
    }
    st.n = n;
    st.moving = moving;
    st.queued = queued;
    st.stalled = stalled;
    st.abandoned = abandoned;
    st.meanSpeed = n ? sv / n : 0;
    st.speedRatio = n ? sr / n : 1;
    st.meanTripS = st.arrived ? this.tripSum / st.arrived : 0;
  }

  private checkRoute(v: Vehicle, t: number): void {
    const nl = v.route[v.ri + 1]!;
    if (!this.closed[nl] && this.depth[nl]! <= 0.6 && this.blockW[nl]! < this.world.links[nl]!.width * 0.85) return;
    if (t - v.replanT < 4) return;
    v.replanT = t;
    const goal = v.route[v.route.length - 1]!;
    const plan = this.router.routeDrive(v.link, v.s, goal, Math.max(0, v.destS), this.linkCost);
    if (plan && plan.links.length > 1) {
      v.route = plan.links;
      v.ri = 0;
    }
  }

  /** Remove everything (used when the city is rebuilt). */
  clear(): void {
    for (const a of this.lv) a.length = 0;
    for (const b of this.boxes) b.length = 0;
  }
}
