/**
 * Shortest-path search for the living city.
 *
 *  - `routeDrive`: A* (Hart, Nilsson, Raphael 1968) on the *link graph* (state = directed link, no U-turn unless the node is a dead end).
 *    The edge cost is supplied by the caller (expected travel time, closures = Infinity), so every driver can see congestion, floods and
 *    closures through its own risk aversion and noise.  The heuristic is straight-line distance / vmax, admissible because the cost of a
 *    link is floored at len / vmax.
 *  - `routeWalk`: Dijkstra on the *node graph* of sidewalks with multi-source / multi-target ends so that doors in the middle of a block work.
 */
import type { Door, World } from "./world";

class MinHeap {
  private k: number[] = [];
  private v: number[] = [];
  get size(): number {
    return this.k.length;
  }
  clear(): void {
    this.k.length = 0;
    this.v.length = 0;
  }
  push(key: number, val: number): void {
    const k = this.k;
    const v = this.v;
    let i = k.length;
    k.push(key);
    v.push(val);
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (k[p]! <= key) break;
      k[i] = k[p]!;
      v[i] = v[p]!;
      i = p;
    }
    k[i] = key;
    v[i] = val;
  }
  pop(): number {
    const k = this.k;
    const v = this.v;
    const top = v[0]!;
    const lk = k.pop()!;
    const lv = v.pop()!;
    const n = k.length;
    if (n > 0) {
      let i = 0;
      for (;;) {
        let c = 2 * i + 1;
        if (c >= n) break;
        if (c + 1 < n && k[c + 1]! < k[c]!) c++;
        if (k[c]! >= lk) break;
        k[i] = k[c]!;
        v[i] = v[c]!;
        i = c;
      }
      k[i] = lk;
      v[i] = lv;
    }
    return top;
  }
}

export type LinkCost = (link: number) => number;

export interface DrivePlan {
  links: number[];
  time: number; // expected travel time (s) under the given cost function
}

export interface WalkSeg {
  link: number; // sidewalk of this directed link
  s0: number;
  s1: number; // walk from s0 to s1 along link.walk (s1 may be < s0)
}

export interface WalkPlan {
  segs: WalkSeg[];
  length: number;
}

interface WalkEdge {
  to: number;
  link: number;
  fwd: boolean;
  len: number;
}

export const V_MAX = 28;

export class Router {
  readonly world: World;
  private g: Float64Array;
  private prev: Int32Array;
  private stamp: Int32Array;
  private gen = 0;
  private heap = new MinHeap();
  private walkAdj: WalkEdge[][] = [];

  constructor(world: World) {
    this.world = world;
    const L = world.links.length;
    this.g = new Float64Array(L);
    this.prev = new Int32Array(L);
    this.stamp = new Int32Array(L);
    for (let i = 0; i < world.nodes.length; i++) this.walkAdj.push([]);
    for (const l of world.links) {
      this.walkAdj[l.from]!.push({ to: l.to, link: l.idx, fwd: true, len: l.walk.total });
      if (l.rev < 0) this.walkAdj[l.to]!.push({ to: l.from, link: l.idx, fwd: false, len: l.walk.total });
    }
  }

  routeDrive(startLink: number, startS: number, goalLink: number, goalS: number, cost: LinkCost): DrivePlan | null {
    const w = this.world;
    if (startLink === goalLink && goalS > startS + 3) return { links: [startLink], time: ((goalS - startS) / w.links[startLink]!.v0) };
    const gen = ++this.gen;
    const heap = this.heap;
    heap.clear();
    const goal = w.links[goalLink]!;
    const gn = w.nodes[goal.from]!;
    const hOf = (li: number): number => {
      const n = w.nodes[w.links[li]!.to]!;
      return Math.hypot(n.x - gn.x, n.y - gn.y) / V_MAX;
    };
    const start = w.links[startLink]!;
    const g0 = cost(startLink) * Math.max(0.05, 1 - startS / start.len);
    if (!Number.isFinite(g0)) return null;
    const relax = (from: number, f: number, gf: number): void => {
      if (this.stamp[f] !== gen || gf < this.g[f]!) {
        this.stamp[f] = gen;
        this.g[f] = gf;
        this.prev[f] = from;
        heap.push(gf + hOf(f), f);
      }
    };
    const expand = (e: number, ge: number): void => {
      const le = w.links[e]!;
      const outs = w.nodes[le.to]!.outs;
      for (const f of outs) {
        if (f === le.rev && outs.length > 1) continue;
        const lf = w.links[f]!;
        const c = Math.max(lf.len / V_MAX, cost(f));
        if (Number.isFinite(c)) relax(e, f, ge + c);
      }
    };
    this.stamp[startLink] = gen;
    this.g[startLink] = g0;
    this.prev[startLink] = -1;
    expand(startLink, g0);
    let guard = 0;
    while (heap.size && guard++ < 200000) {
      const e = heap.pop();
      if (e === goalLink) {
        const links: number[] = [];
        for (let c = e; c !== -1 && links.length < 5000; c = c === startLink && links.length > 0 ? -1 : this.prev[c]!) links.push(c);
        links.reverse();
        const lastCost = Math.max(goal.len / V_MAX, cost(goalLink));
        return { links, time: this.g[e]! - lastCost * (1 - Math.min(1, goalS / goal.len)) };
      }
      expand(e, this.g[e]!);
    }
    return null;
  }

  routeWalk(from: Door, to: Door, maxLength = Infinity): WalkPlan | null {
    const w = this.world;
    const N = w.nodes.length;
    const A = w.links[from.link]!;
    const B = w.links[to.link]!;
    if (from.link === to.link) {
      const d = Math.abs(to.sw - from.sw);
      return { segs: [{ link: from.link, s0: from.sw, s1: to.sw }], length: d };
    }
    const dist = new Float64Array(N).fill(Infinity);
    const prevNode = new Int32Array(N).fill(-1);
    const prevEdge: (WalkEdge | null)[] = new Array(N).fill(null);
    const heap = new MinHeap();
    const startVia = new Map<number, number>(); // node -> 0 backward / 1 forward start
    const seed = (n: number, c: number, fwd: number): void => {
      if (c < dist[n]!) {
        dist[n] = c;
        startVia.set(n, fwd);
        heap.push(c, n);
      }
    };
    seed(A.to, A.walk.total - from.sw, 1);
    seed(A.from, from.sw, 0);
    const endCost = new Map<number, { c: number; viaFrom: boolean }>();
    endCost.set(B.from, { c: to.sw, viaFrom: true });
    const cTo = B.walk.total - to.sw;
    const prevEnd = endCost.get(B.to);
    if (!prevEnd || cTo < prevEnd.c) endCost.set(B.to, { c: cTo, viaFrom: false });
    let bestTot = Infinity;
    let bestNode = -1;
    const settled = new Uint8Array(N);
    while (heap.size) {
      const n = heap.pop();
      if (settled[n]) continue;
      settled[n] = 1;
      const d = dist[n]!;
      if (d >= bestTot) break;
      const e = endCost.get(n);
      if (e && d + e.c < bestTot) {
        bestTot = d + e.c;
        bestNode = n;
      }
      for (const ed of this.walkAdj[n]!) {
        const nd = d + ed.len;
        if (nd < dist[ed.to]! && nd < maxLength) {
          dist[ed.to] = nd;
          prevNode[ed.to] = n;
          prevEdge[ed.to] = ed;
          heap.push(nd, ed.to);
        }
      }
    }
    if (bestNode < 0 || bestTot > maxLength) return null;
    const mid: WalkSeg[] = [];
    let n = bestNode;
    while (prevNode[n]! >= 0) {
      const ed = prevEdge[n]!;
      const l = w.links[ed.link]!;
      mid.push(ed.fwd ? { link: ed.link, s0: 0, s1: l.walk.total } : { link: ed.link, s0: l.walk.total, s1: 0 });
      n = prevNode[n]!;
    }
    mid.reverse();
    const segs: WalkSeg[] = [];
    segs.push(startVia.get(n) === 1 ? { link: from.link, s0: from.sw, s1: A.walk.total } : { link: from.link, s0: from.sw, s1: 0 });
    segs.push(...mid);
    const ec = endCost.get(bestNode)!;
    segs.push(ec.viaFrom ? { link: to.link, s0: 0, s1: to.sw } : { link: to.link, s0: B.walk.total, s1: to.sw });
    return { segs: segs.filter((s) => Math.abs(s.s1 - s.s0) > 0.01 || segs.length === 1), length: bestTot };
  }
}
