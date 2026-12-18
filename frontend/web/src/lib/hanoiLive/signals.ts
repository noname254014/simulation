/**
 * Traffic-signal controller of the living city.
 *
 * Model: two-phase fixed-time plans from `roads.signal_plans` (label U: OSM carries no signal timing), with
 *   - a per-node random cycle offset (no artificial green wave),
 *   - an adaptive green split recomputed once per cycle from the queue imbalance between the two phases
 *     (a cycle-level proportional controller in the spirit of max-pressure / queue-balancing controllers,
 *      Varaiya 2013, Transp. Res. C 36), scaled by `adaptGain` supplied by the neural orchestrator,
 *   - a cycle multiplier (also from the orchestrator),
 *   - blackout: a dark node has no aspect and the traffic module falls back to the all-way yield rule.
 *
 * Cycle layout (seconds from the cycle start):  [0, gA) phase A | R all-red | [gA+R, gA+R+gB) phase B | R all-red
 * with gA + gB = C - 2R.  The last Y seconds of each green window are yellow.
 */
import type { Params } from "./params";
import type { Rng } from "./rng";
import type { World } from "./world";

export const RED = 0;
export const YELLOW = 1;
export const GREEN = 2;
export const NO_SIGNAL = 3;
export type Aspect = 0 | 1 | 2 | 3;

export const ALL_RED_S = 3;
export const YELLOW_S = 3;
const MIN_GREEN = 8;

export interface SignalState {
  node: number;
  baseCycle: number;
  cycle: number;
  start: number; // absolute time the current cycle began (may be negative)
  gA: number;
  gB: number;
  split: number; // fraction of the usable green given to phase A
  inA: number[];
  inB: number[];
  cycles: number; // completed cycles
}

export class Signals {
  readonly states: SignalState[] = [];
  readonly byNode: (SignalState | undefined)[];
  readonly dark: Uint8Array;
  readonly linkPhase: Int8Array; // 0 = A, 1 = B, -1 = no window (yield)
  cycleMult = 1;
  adaptGain = 1;
  private readonly params: Params;

  constructor(world: World, params: Params, rng: Rng) {
    this.params = params;
    this.byNode = new Array<SignalState | undefined>(world.nodes.length).fill(undefined);
    this.dark = new Uint8Array(world.nodes.length);
    this.linkPhase = new Int8Array(world.links.length).fill(-1);
    const plans = world.bundle.roads.signal_plans;
    for (const [nid, plan] of Object.entries(plans)) {
      const ni = world.nodeById.get(nid);
      if (ni === undefined) continue;
      const inA: number[] = [];
      const inB: number[] = [];
      for (const [lid, ph] of Object.entries(plan.phases)) {
        const li = world.linkById.get(lid);
        if (li === undefined) continue;
        if (ph === "A") {
          inA.push(li);
          this.linkPhase[li] = 0;
        } else {
          inB.push(li);
          this.linkPhase[li] = 1;
        }
      }
      const base = Math.max(30, plan.cycle_s);
      const cycle = this.cycleLength(base);
      const r = rng.fork(`signal:${nid}`);
      const st: SignalState = { node: ni, baseCycle: base, cycle, start: -r.range(0, cycle), gA: 0, gB: 0, split: 0.5, inA, inB, cycles: 0 };
      this.layout(st);
      this.states.push(st);
      this.byNode[ni] = st;
    }
  }

  private cycleLength(base: number): number {
    return Math.round(Math.min(160, Math.max(40, base * this.params.signals.cycleScale * this.cycleMult)));
  }

  private layout(st: SignalState): void {
    const usable = st.cycle - 2 * ALL_RED_S;
    const gA = Math.min(usable - MIN_GREEN, Math.max(MIN_GREEN, Math.round(usable * st.split)));
    st.gA = gA;
    st.gB = usable - gA;
  }

  setDark(node: number, dark: boolean): void {
    this.dark[node] = dark ? 1 : 0;
  }

  isSignalised(node: number): boolean {
    return this.byNode[node] !== undefined && this.dark[node] === 0;
  }

  /** Advance cycles; `queueOf(link)` = number of queued vehicles on an approach (sampled only at cycle boundaries). */
  update(t: number, queueOf: (link: number) => number): void {
    for (const st of this.states) {
      while (t >= st.start + st.cycle) {
        st.start += st.cycle;
        st.cycles++;
        st.cycle = this.cycleLength(st.baseCycle);
        if (this.params.signals.adaptive && this.adaptGain > 0) {
          let qa = 0;
          let qb = 0;
          for (const l of st.inA) qa += queueOf(l);
          for (const l of st.inB) qb += queueOf(l);
          const imb = (qa - qb) / (qa + qb + 3);
          const target = 0.5 + 0.22 * Math.min(2, this.adaptGain) * imb;
          st.split = Math.min(0.7, Math.max(0.3, 0.6 * st.split + 0.4 * target));
        } else st.split = 0.5;
        this.layout(st);
      }
    }
  }

  /** Aspect shown to traffic that approaches `node` on directed link `link`. */
  aspect(node: number, link: number, t: number): Aspect {
    const st = this.byNode[node];
    if (!st || this.dark[node]) return NO_SIGNAL;
    const ph = this.linkPhase[link]!;
    if (ph < 0) return NO_SIGNAL;
    const tau = t - st.start;
    const a0 = ph === 0 ? 0 : st.gA + ALL_RED_S;
    const a1 = a0 + (ph === 0 ? st.gA : st.gB);
    if (tau < a0 || tau >= a1) return RED;
    return tau >= a1 - YELLOW_S ? YELLOW : GREEN;
  }

  /** Seconds since the approach turned red (0 if not red; large when the red has lasted since before the cycle start). */
  redAge(node: number, link: number, t: number): number {
    const st = this.byNode[node];
    if (!st || this.dark[node]) return 0;
    const ph = this.linkPhase[link]!;
    if (ph < 0) return 0;
    const tau = t - st.start;
    const a1 = (ph === 0 ? 0 : st.gA + ALL_RED_S) + (ph === 0 ? st.gA : st.gB);
    return tau >= a1 ? tau - a1 : tau < (ph === 0 ? 0 : st.gA + ALL_RED_S) ? 30 : 0;
  }

  /** Pedestrian may cross the street *crossing* the sidewalk of `link` at its end node (cross traffic is red). */
  pedMayCross(node: number, link: number, t: number): boolean {
    const a = this.aspect(node, link, t);
    return a === NO_SIGNAL || a === GREEN;
  }

  /** Phase label for monitoring: current aspect of phase A and B at a node. */
  phaseAspects(node: number, t: number): [Aspect, Aspect] | null {
    const st = this.byNode[node];
    if (!st) return null;
    if (this.dark[node]) return [NO_SIGNAL, NO_SIGNAL];
    const a = st.inA[0];
    const b = st.inB[0];
    return [a === undefined ? NO_SIGNAL : this.aspect(node, a, t), b === undefined ? NO_SIGNAL : this.aspect(node, b, t)];
  }
}
