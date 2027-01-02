/**
 * Population of the living city: every agent alternates between *dwelling inside a building* and *trips* to a randomly chosen building.
 *
 * Trip generation (all random draws from forked `Rng` streams, so a seed fully determines the city):
 *   1. dwell time ~ Exp(meanDwell / rate(hour)) with a time-of-day profile (peaks 7-9 h and 17-19 h, quiet at night);
 *   2. destination: 40 buildings are sampled proportionally to their attractiveness weight, then one is chosen with a gravity kernel
 *      P(j) ~ w_j * exp(-d_ij / 1200 m)   (singly-constrained gravity model, label U);
 *   3. mode: multinomial logit with Gumbel noise over the feasible itineraries
 *        [walk], [moto], [car], [walk -> metro -> walk]      (Ben-Akiva & Lerman 1985),
 *      V_m = ASC_m + beta_t * T_m + penalties (rain for walking, orchestrator metro bias), argmax(V + Gumbel).
 *   4. legs: walk legs follow the sidewalk graph (`routeWalk`), drive legs spawn a vehicle on the door's link and follow an A* route
 *      (`routeDrive`), metro legs queue on the platform and ride individually.
 * Agents are NOT created or destroyed: dwelling agents are simply invisible inside their building.
 */
import type { Attractor } from "./events/state";
import type { Metro } from "./metro";
import type { Params } from "./params";
import { makeWalker, stepWalker, type Walker } from "./pedestrians";
import type { Rng } from "./rng";
import type { Router, WalkPlan } from "./routing";
import type { Signals } from "./signals";
import type { Traffic, Vehicle } from "./traffic";
import type { Door, World } from "./world";

export type AState = "inside" | "walking" | "sheltering" | "waitDrive" | "driving" | "waitMetro" | "riding" | "stranded" | "refuge";
export type Mode = "walk" | "moto" | "car" | "metro";

export type Leg =
  | { kind: "walk"; plan: WalkPlan }
  | { kind: "drive"; vehicle: "moto" | "car"; route: number[]; s: number; destS: number }
  | { kind: "metro"; line: number; from: number; to: number };

export interface Agent {
  id: number;
  home: number;
  building: number; // current / last building
  ownsMoto: boolean;
  ownsCar: boolean;
  walkSpeed: number;
  side: number;
  state: AState;
  nextT: number; // departure time while inside
  dest: number;
  mode: Mode;
  legs: Leg[];
  li: number;
  walker: Walker | null;
  vehicle: Vehicle | null;
  waitSince: number;
  tripStart: number;
  x: number;
  y: number;
  hx: number;
  hy: number;
  vis: 0 | 1; // 1 = drawn as a pedestrian
  trips: number;
  stationLine: number;
  stationIdx: number;
  /** earthquake: 0 no, 1 leaving the building for a refuge, 2 waiting outdoors */
  evac: 0 | 1 | 2;
  holdUntil: number;
  refuge: Door | null;
}

export interface StepCtx {
  t: number;
  hour: number; // clock hour in [0, 24)
  rainMmH: number;
  demandThrottle: number; // 0..1 multiplies departure rate (orchestrator)
  metroBias: number; // utility bonus for metro (orchestrator)
  walkSpeedFactor: number; // global factor
  groundFactor?: (x: number, y: number) => number; // local factor from water / mud / wind (environment)
  windMps?: number;
  riskAversion?: number; // orchestrator: multiplies the probability of staying indoors in bad weather (1 = neutral)
  shelterBoost?: number; // orchestrator: multiplies the sheltering rate of pedestrians in bad weather (1 = neutral)
  attractors?: Attractor[]; // scenario: spatial attraction / repulsion of destinations
  scnDemand?: number; // scenario: activity multiplier (< 1 postpones scheduled departures, > 1 shortens the dwell after a trip); 1 = calm
}

/** Relative trip rate by hour (label U): morning and evening peaks. */
export function hourProfile(h: number): number {
  const g = (c: number, w: number, a: number): number => a * Math.exp(-((h - c) * (h - c)) / (2 * w * w));
  return 0.25 + g(8, 1.3, 1.1) + g(12.3, 1.2, 0.5) + g(17.8, 1.5, 1.0) + g(21, 1.5, 0.15) - (h < 5 ? 0.15 : 0);
}

export class Agents {
  readonly list: Agent[] = [];
  readonly counts: Record<AState, number> = { inside: 0, walking: 0, sheltering: 0, waitDrive: 0, driving: 0, waitMetro: 0, riding: 0, stranded: 0, refuge: 0 };
  /** open places people walk to after an earthquake (set by the event) */
  private refuges: Door[] = [];
  readonly modeTrips: Record<Mode, number> = { walk: 0, moto: 0, car: 0, metro: 0 };
  tripsDone = 0;
  tripMinSum = 0;
  cancelled = 0;
  private readonly cum: Float64Array;
  private readonly rng: Rng;
  private readonly byId = new Map<number, Agent>();
  private readonly world: World;
  private readonly params: Params;
  private readonly router: Router;
  private readonly traffic: Traffic;
  private readonly metro: Metro;
  private readonly signals: Signals;

  constructor(world: World, params: Params, rng: Rng, router: Router, traffic: Traffic, metro: Metro, signals: Signals) {
    this.world = world;
    this.params = params;
    this.router = router;
    this.traffic = traffic;
    this.metro = metro;
    this.signals = signals;
    this.rng = rng.fork("agents");
    this.cum = new Float64Array(world.buildings.length);
    let acc = 0;
    world.buildings.forEach((b, i) => {
      acc += b.weight;
      this.cum[i] = acc;
    });
    const homeCum = new Float64Array(world.buildings.length);
    let h = 0;
    world.buildings.forEach((b, i) => {
      h += b.kind === "residential" ? 3 : b.kind === "apartments" ? 5 * Math.sqrt(b.floors) : 0.4;
      homeCum[i] = h;
    });
    const p = params.population;
    for (let i = 0; i < p.count; i++) {
      const r = this.rng.fork(i);
      const home = this.sample(homeCum, r);
      const door = world.buildings[home]!.door;
      const a: Agent = {
        id: i, home, building: home, ownsMoto: r.chance(p.ownMoto), ownsCar: r.chance(p.ownCar), walkSpeed: r.normalClamped(p.walkSpeed, p.walkSd, 0.8, 1.9),
        side: r.range(0.1, 0.9), state: "inside", nextT: 0, dest: -1, mode: "walk", legs: [], li: 0, walker: null, vehicle: null, waitSince: 0, tripStart: 0,
        x: door.x, y: door.y, hx: 1, hy: 0, vis: 0, trips: 0, stationLine: -1, stationIdx: -1, evac: 0, holdUntil: 0, refuge: null,
      };
      a.nextT = r.range(0, 2 * p.meanDwellMin * 60) / Math.max(0.2, hourProfile(params.clockStartH));
      this.list.push(a);
      this.byId.set(i, a);
    }
    traffic.onArrive = (v) => this.vehicleArrived(v);
    metro.onAlight = (id, line, st) => this.alighted(id, line, st);
    metro.onBoard = (id) => {
      const a = this.byId.get(id);
      if (a) {
        a.state = "riding";
        a.vis = 0;
      }
    };
  }

  private sample(cum: Float64Array, r: Rng): number {
    const x = r.next() * cum[cum.length - 1]!;
    let lo = 0;
    let hi = cum.length - 1;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (cum[mid]! < x) lo = mid + 1;
      else hi = mid;
    }
    return lo;
  }

  /** Gravity destination choice for agent `a`. */
  private chooseDest(a: Agent, r: Rng, att?: Attractor[]): number {
    const A = this.world.buildings[a.building]!;
    let best = -1;
    let bestScore = -Infinity;
    for (let k = 0; k < 40; k++) {
      const j = this.sample(this.cum, r);
      if (j === a.building) continue;
      const B = this.world.buildings[j]!;
      const d = Math.hypot(A.cx - B.cx, A.cy - B.cy);
      if (d < 40) continue;
      // Gumbel-max trick: argmax(log P + Gumbel) samples from P ~ exp(-d / 1200)
      let score = -d / 1200 + r.gumbel();
      if (att) for (const q of att) if (Math.hypot(B.cx - q.x, B.cy - q.y) < q.r) score += Math.log(Math.max(1e-3, q.weight)); // reweights P by q.weight (Gumbel-max)
      if (score > bestScore) {
        bestScore = score;
        best = j;
      }
    }
    return best;
  }

  private driveTime(from: Door, to: Door): { route: number[]; s: number; destS: number; time: number } | null {
    const w = this.world;
    const A = w.links[from.link]!;
    const B = w.links[to.link]!;
    const s = Math.min(A.stopS - 1, (from.sw / Math.max(1, A.walk.total)) * A.len);
    const destS = Math.max(4, Math.min(B.len - 3, (to.sw / Math.max(1, B.walk.total)) * B.len));
    const plan = this.router.routeDrive(from.link, s, to.link, destS, this.traffic.linkCost);
    return plan ? { route: plan.links, s, destS, time: plan.time } : null;
  }

  /** Decide where / how agent `a` goes; returns false when no feasible trip exists. */
  private plan(a: Agent, ctx: StepCtx): boolean {
    const r = this.rng.fork(a.id * 7919 + a.trips);
    const dest = this.chooseDest(a, r, ctx.attractors);
    if (dest < 0) return false;
    const w = this.world;
    const A = w.buildings[a.building]!;
    const B = w.buildings[dest]!;
    const pop = this.params.population;
    const modes = this.params.modes;
    const rainPen = 2.2 * Math.min(1, ctx.rainMmH / 20);
    const cand: { mode: Mode; v: number; legs: Leg[] }[] = [];
    // walk
    const wp = this.router.routeWalk(A.door, B.door, pop.maxWalkM * 3);
    if (wp) {
      const tMin = wp.length / a.walkSpeed / 60;
      cand.push({ mode: "walk", v: modes.walkAsc + 0.7 - 0.055 * tMin - rainPen, legs: [{ kind: "walk", plan: wp }] });
    }
    // drive
    for (const m of ["moto", "car"] as const) {
      if (m === "moto" ? !a.ownsMoto : !a.ownsCar) continue;
      const dp = this.driveTime(A.door, B.door);
      if (!dp) continue;
      const tMin = dp.time / 60 + (m === "moto" ? 1.5 : 3.5);
      cand.push({ mode: m, v: (m === "moto" ? modes.motoAsc : modes.carAsc) - 0.06 * tMin - 0.5 * Math.min(1, ctx.rainMmH / 30) * (m === "moto" ? 1 : 0), legs: [{ kind: "drive", vehicle: m, route: dp.route, s: dp.s, destS: dp.destS }] });
    }
    // metro: nearest station at each end (Euclidean pre-selection, walking distance verified by routing)
    if (w.metro.length) {
      const ln = 0;
      const sts = w.metro[ln]!.stations;
      const near = (b: typeof A): number => {
        let bi = 0;
        let bd = Infinity;
        sts.forEach((s, i) => {
          const d = (s.x - b.cx) ** 2 + (s.y - b.cy) ** 2;
          if (d < bd) {
            bd = d;
            bi = i;
          }
        });
        return bi;
      };
      const sa = near(A);
      const sb = near(B);
      if (sa !== sb && !this.metro.lines[ln]!.stationClosed[sa] && !this.metro.lines[ln]!.stationClosed[sb] && this.metro.lines[ln]!.status !== "suspended") {
        const acc = this.router.routeWalk(A.door, sts[sa]!.door, pop.maxWalkM);
        const egr = this.router.routeWalk(sts[sb]!.door, B.door, pop.maxWalkM);
        if (acc && egr) {
          const ride = Math.abs(sts[sa]!.s - sts[sb]!.s) / 11 + Math.abs(this.metro.orderOf(ln, sa) - this.metro.orderOf(ln, sb)) * this.params.transit.metroDwellS;
          const tMin = (acc.length + egr.length) / a.walkSpeed / 60 + (this.params.transit.metroHeadwayS / 2 + ride) / 60;
          cand.push({
            mode: "metro", v: modes.metroAsc + ctx.metroBias + 0.35 - 0.05 * tMin - 0.5 * rainPen,
            legs: [{ kind: "walk", plan: acc }, { kind: "metro", line: ln, from: sa, to: sb }, { kind: "walk", plan: egr }],
          });
        }
      }
    }
    if (!cand.length) return false;
    let best = cand[0]!;
    let bv = -Infinity;
    for (const c of cand) {
      const u = c.v + r.gumbel();
      if (u > bv) {
        bv = u;
        best = c;
      }
    }
    a.dest = dest;
    a.mode = best.mode;
    a.legs = best.legs;
    a.li = -1;
    a.tripStart = ctx.t;
    this.modeTrips[best.mode]++;
    return true;
  }

  /** Start the next leg of the current trip or finish it. */
  private nextLeg(a: Agent, ctx: StepCtx): void {
    a.li++;
    a.walker = null;
    a.vehicle = null;
    const leg = a.legs[a.li];
    if (!leg) {
      if (a.evac === 1) this.waitOutside(a, a.refuge);
      else this.finishTrip(a, ctx);
      return;
    }
    if (leg.kind === "walk") {
      a.walker = makeWalker(this.world, leg.plan.segs, a.walkSpeed, a.side);
      a.state = "walking";
      a.vis = 1;
      a.x = a.walker.x;
      a.y = a.walker.y;
    } else if (leg.kind === "drive") {
      a.state = "waitDrive";
      a.waitSince = ctx.t;
      a.vis = 0;
      const door = this.world.buildings[a.building]!.door;
      a.x = door.x;
      a.y = door.y;
    } else {
      a.state = "waitMetro";
      a.waitSince = ctx.t;
      a.vis = 1;
      const st = this.world.metro[leg.line]!.stations[leg.from]!;
      a.stationLine = leg.line;
      a.stationIdx = leg.from;
      a.x = st.door.x + ((a.id * 37) % 9) * 0.4 - 1.6;
      a.y = st.door.y + ((a.id * 53) % 9) * 0.4 - 1.6;
      this.metro.enqueue(leg.line, leg.from, leg.to, a.id);
    }
  }

  private finishTrip(a: Agent, ctx: StepCtx): void {
    a.state = "inside";
    a.vis = 0;
    a.building = a.dest;
    a.trips++;
    this.tripsDone++;
    this.tripMinSum += (ctx.t - a.tripStart) / 60;
    const door = this.world.buildings[a.building]!.door;
    a.x = door.x;
    a.y = door.y;
    const rate = Math.max(0.15, hourProfile(ctx.hour) * this.params.population.tripRate * ctx.demandThrottle * Math.max(1, ctx.scnDemand ?? 1));
    a.nextT = ctx.t + 120 + this.rng.exp((this.params.population.meanDwellMin * 60) / rate);
  }

  /* ------------------------------------------------------------------------------------------------ earthquake */

  /**
   * Residents leave their buildings with probability `leave(building)`, each after a short delay, walk to the nearest of the `refuges`
   * (or just step into the street) and wait outdoors until `until`.  Those who stay make no new trip before then.  Returns the number
   * who leave.  The probabilities are behavioural assumptions, not observations.
   */
  evacuate(t: number, leave: (building: number) => number, refuges: Door[], until: number, r: Rng): number {
    this.refuges = refuges;
    let n = 0;
    for (const a of this.list) {
      if (a.state !== "inside") continue;
      if (r.next() >= leave(a.building)) {
        a.nextT = Math.max(a.nextT, until);
        continue;
      }
      a.evac = 1;
      a.holdUntil = until;
      a.nextT = t + r.range(2, 90);
      n++;
    }
    return n;
  }

  /** The emergency is over: everybody outdoors may go back. */
  release(t: number): void {
    for (const a of this.list) {
      if (a.evac === 1 && a.state === "inside") a.evac = 0;
      a.holdUntil = Math.min(a.holdUntil, t);
    }
  }

  private leaveForRefuge(a: Agent, ctx: StepCtx): void {
    const from = this.world.buildings[a.building]!.door;
    let best: Door | null = null;
    let bd = 600 * 600;
    for (const q of this.refuges) {
      const d = (q.x - from.x) ** 2 + (q.y - from.y) ** 2;
      if (d < bd) {
        bd = d;
        best = q;
      }
    }
    const plan = best ? this.router.routeWalk(from, best, 900) : null;
    if (!plan) {
      this.waitOutside(a, null);
      return;
    }
    a.refuge = best;
    a.dest = a.building;
    a.legs = [{ kind: "walk", plan }];
    a.li = -1;
    a.tripStart = ctx.t;
    this.nextLeg(a, ctx);
  }

  /** Stand outdoors: at the refuge, or in front of the own door when there is none within reach. */
  private waitOutside(a: Agent, at: Door | null): void {
    const p = at ?? this.world.buildings[a.building]!.door;
    a.evac = 2;
    a.refuge = at;
    a.state = "refuge";
    a.vis = 1;
    a.walker = null;
    const spread = at ? 14 : 3;
    a.x = p.x + (((a.id * 61) % 97) / 97 - 0.5) * spread;
    a.y = p.y + (((a.id * 89) % 97) / 97 - 0.5) * spread;
  }

  private goHome(a: Agent, ctx: StepCtx): void {
    const home = this.world.buildings[a.building]!.door;
    const plan = a.refuge ? this.router.routeWalk(a.refuge, home, 900) : null;
    a.evac = 0;
    a.refuge = null;
    a.dest = a.building;
    a.legs = plan ? [{ kind: "walk", plan }] : [];
    a.li = -1;
    a.tripStart = ctx.t;
    this.nextLeg(a, ctx);
  }

  private lastCtx: StepCtx | null = null;

  private vehicleArrived(v: Vehicle): void {
    const a = v.agent >= 0 ? this.byId.get(v.agent) : undefined;
    if (!a || !this.lastCtx) return;
    this.nextLeg(a, this.lastCtx);
  }

  private alighted(id: number, line: number, st: number): void {
    const a = this.byId.get(id);
    if (!a || !this.lastCtx) return;
    void line;
    void st;
    this.nextLeg(a, this.lastCtx);
  }

  step(ctx: StepCtx, dt: number): void {
    this.lastCtx = ctx;
    const t = ctx.t;
    const c = this.counts;
    for (const k of Object.keys(c) as AState[]) c[k] = 0;
    for (const a of this.list) {
      switch (a.state) {
        case "inside":
          if (t >= a.nextT) {
            if (a.evac === 1) {
              this.leaveForRefuge(a, ctx);
              break;
            }
            // in a storm most people stay indoors: the departure is postponed with probability stormStay
            const stormStay = Math.min(0.95, Math.max(ctx.rainMmH / 60, ((ctx.windMps ?? 0) - 15) / 20) * (ctx.riskAversion ?? 1));
            if (stormStay > 0.1 && this.rng.next() < stormStay) {
              a.nextT = t + 120;
              break;
            }
            const sd = ctx.scnDemand ?? 1;
            if (sd < 1 && this.rng.next() > sd) {
              // scenario "people stay home / heat": thin the scheduled departures (the calm schedule was drawn before the event started)
              a.nextT = t + 60 + this.rng.range(0, 120);
              break;
            }
            if (this.plan(a, ctx)) this.nextLeg(a, ctx);
            else a.nextT = t + 300;
          }
          break;
        case "walking": {
          const w = a.walker!;
          const gf = ctx.groundFactor ? ctx.groundFactor(w.x, w.y) : 1;
          // heavy rain / storm wind: some pedestrians run for cover and wait it out (probability per second scales with params.population.shelterProp)
          const bad = ctx.rainMmH > 15 || (ctx.windMps ?? 0) > 22;
          if (bad && this.rng.next() < this.params.population.shelterProp * (ctx.shelterBoost ?? 1) * Math.min(1, Math.max(ctx.rainMmH / 40, ((ctx.windMps ?? 0) - 15) / 20)) * dt / 30) {
            a.state = "sheltering";
            a.vis = 0;
            a.waitSince = t;
            break;
          }
          const done = stepWalker(this.world, this.signals, w, t, dt, ctx.walkSpeedFactor * gf);
          a.x = w.x;
          a.y = w.y;
          a.hx = w.hx;
          a.hy = w.hy;
          if (done) this.nextLeg(a, ctx);
          break;
        }
        case "sheltering":
          if ((ctx.rainMmH < 5 && (ctx.windMps ?? 0) < 16) || t - a.waitSince > 1500) {
            a.state = "walking";
            a.vis = 1;
          }
          break;
        case "waitDrive": {
          const leg = a.legs[a.li] as Extract<Leg, { kind: "drive" }>;
          const v = this.traffic.spawn(leg.vehicle, leg.route, leg.s, leg.destS, a.id, t);
          if (v) {
            a.vehicle = v;
            a.state = "driving";
          } else if (t - a.waitSince > 40) {
            a.state = "inside";
            a.nextT = t + 120;
            this.cancelled++;
          }
          break;
        }
        case "driving": {
          const v = a.vehicle;
          if (v) {
            const L = this.world.links[v.link]!;
            const p = { x: 0, y: 0, dx: 0, dy: 0 };
            this.world.pointOnLink(v.link, Math.min(v.s, L.len), v.lat, p);
            a.x = p.x;
            a.y = p.y;
            if (v.state === "abandoned") {
              a.state = "stranded";
              a.waitSince = t;
              a.vis = 1;
              this.traffic.removeVehicle(v);
              a.vehicle = null;
            }
          }
          break;
        }
        case "waitMetro":
          if (t - a.waitSince > 1500) {
            this.metro.dequeue(a.stationLine, a.stationIdx, a.id);
            a.state = "inside";
            a.vis = 0;
            a.nextT = t + 300;
            this.cancelled++;
          }
          break;
        case "riding":
          break;
        case "refuge":
          if (t >= a.holdUntil) this.goHome(a, ctx);
          break;
        case "stranded":
          if (t - a.waitSince > 900) {
            a.state = "inside";
            a.vis = 0;
            a.nextT = t + 60;
          }
          break;
      }
      c[a.state]++;
    }
  }

  byIdx(id: number): Agent | undefined {
    return this.byId.get(id);
  }
}
