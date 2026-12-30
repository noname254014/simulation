/**
 * Static world model of the living city: a thin, index-based view of the `hanoi-city-bundle/1` JSON (road graph, buildings, metro, water).
 * Nothing here changes while the simulation runs; dynamic state lives in the engine modules.  All coordinates are metres (x east, y north).
 */
import { Polyline, linkWidth, offsetPolyline } from "../hanoiCity/geometry";
import type { CityBundle, MetroLineData } from "../hanoiCity/types";

export type BuildKind = "residential" | "apartments" | "commercial" | "office" | "other";

export interface WNode {
  idx: number;
  id: string;
  x: number;
  y: number;
  control: "none" | "signal" | "stop";
  ins: number[];
  outs: number[];
}

export interface WLink {
  idx: number;
  id: string;
  from: number;
  to: number;
  poly: Polyline; // centre line (direction of travel)
  walk: Polyline; // right-hand sidewalk
  len: number;
  lanes: number;
  width: number; // carriageway width to the right of the centre line
  v0: number; // free flow speed (m/s)
  highway: string;
  name: string;
  rev: number; // opposite directed link or -1
  bridge: boolean;
  mx: number;
  my: number;
  stopS: number; // stop line position (m from the start of the link)
}

export interface Door {
  link: number; // sidewalk of this directed link
  sw: number; // arc length along that sidewalk (m)
  x: number;
  y: number;
}

export interface WBuilding {
  idx: number;
  id: number;
  poly: [number, number][];
  cx: number;
  cy: number;
  area: number;
  height: number;
  floors: number;
  kind: BuildKind;
  weight: number;
  door: Door;
  name: string;
}

export interface WStation {
  idx: number;
  name: string;
  x: number;
  y: number;
  s: number; // arc length along the metro line
  door: Door;
  mode: "at-grade" | "elevated" | "underground";
}

export interface WMetro {
  id: string;
  name: string;
  colour: string;
  poly: Polyline;
  len: number;
  stations: WStation[];
  data: MetroLineData;
}

export interface Projection {
  s: number; // arc length of the foot point
  dist: number; // unsigned distance
  signed: number; // > 0 when the query point lies to the right of the direction of travel
  x: number;
  y: number;
}

export function project(poly: Polyline, x: number, y: number): Projection {
  let best: Projection = { s: 0, dist: Infinity, signed: 0, x: 0, y: 0 };
  const pts = poly.pts;
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1]!;
    const b = pts[i]!;
    const dx = b[0] - a[0];
    const dy = b[1] - a[1];
    const l2 = dx * dx + dy * dy;
    let t = l2 > 0 ? ((x - a[0]) * dx + (y - a[1]) * dy) / l2 : 0;
    t = Math.max(0, Math.min(1, t));
    const px = a[0] + t * dx;
    const py = a[1] + t * dy;
    const d = Math.hypot(x - px, y - py);
    if (d < best.dist) {
      const n = Math.sqrt(l2) || 1;
      best = { s: poly.cum[i - 1]! + t * n, dist: d, signed: ((x - px) * dy - (y - py) * dx) / n, x: px, y: py };
    }
  }
  return best;
}

function kindOf(tag: string): BuildKind {
  if (tag === "commercial" || tag === "retail" || tag === "supermarket") return "commercial";
  if (tag === "office" || tag === "public" || tag === "civic") return "office";
  if (tag === "apartments") return "apartments";
  if (tag === "residential" || tag === "house" || tag === "detached") return "residential";
  return "other";
}

const KIND_WEIGHT: Record<BuildKind, number> = { commercial: 3, office: 2, apartments: 1.2, residential: 0.8, other: 0.5 };
const CELL = 120;

export class World {
  readonly bundle: CityBundle;
  readonly nodes: WNode[] = [];
  readonly links: WLink[] = [];
  readonly buildings: WBuilding[] = [];
  readonly metro: WMetro[] = [];
  readonly extent: [number, number, number, number];
  readonly nodeById = new Map<string, number>();
  readonly linkById = new Map<string, number>();
  private pair = new Map<number, number>();
  private grid = new Map<number, number[]>();
  private gx0: number;
  private gy0: number;
  private gnx: number;

  constructor(bundle: CityBundle) {
    this.bundle = bundle;
    this.extent = bundle.extent_m;
    this.gx0 = this.extent[0] - 50;
    this.gy0 = this.extent[1] - 50;
    this.gnx = Math.ceil((this.extent[2] - this.extent[0] + 100) / CELL) + 1;
    bundle.roads.nodes.forEach((n, i) => {
      this.nodes.push({ idx: i, id: n.id, x: n.xy[0], y: n.xy[1], control: n.control, ins: [], outs: [] });
      this.nodeById.set(n.id, i);
    });
    const N = this.nodes.length;
    bundle.roads.links.forEach((l, i) => {
      const from = this.nodeById.get(l.from_node);
      const to = this.nodeById.get(l.to_node);
      if (from === undefined || to === undefined) throw new Error(`link ${l.id}: unknown node`);
      const poly = new Polyline(l.geometry);
      const width = linkWidth(l.lanes);
      const walk = new Polyline(offsetPolyline(l.geometry, width + 1.0));
      const len = Math.max(1, poly.total);
      const mid = { x: 0, y: 0, dx: 0, dy: 0 };
      poly.at(len / 2, mid);
      this.links.push({
        idx: i, id: l.id, from, to, poly, walk, len, lanes: l.lanes, width, v0: Math.max(3, l.free_speed_mps), highway: l.highway, name: l.name,
        rev: -1, bridge: l.bridge === true, mx: mid.x, my: mid.y, stopS: Math.max(0.55 * len, len - 9),
      });
      this.linkById.set(l.id, i);
      this.nodes[from]!.outs.push(i);
      this.nodes[to]!.ins.push(i);
      this.pair.set(from * N + to, i);
    });
    for (const l of this.links) l.rev = this.pair.get(l.to * N + l.from) ?? -1;
    this.links.forEach((l) => this.insertLink(l));
    bundle.buildings.forEach((b, i) => this.addBuilding(b, i));
    for (const m of bundle.metro) this.addMetro(m);
  }

  linkBetween(a: number, b: number): number {
    return this.pair.get(a * this.nodes.length + b) ?? -1;
  }

  private cellKey(x: number, y: number): number {
    return Math.floor((y - this.gy0) / CELL) * this.gnx + Math.floor((x - this.gx0) / CELL);
  }

  private insertLink(l: WLink): void {
    const seen = new Set<number>();
    for (let s = 0; s <= l.len + 20; s += 20) {
      const p = { x: 0, y: 0, dx: 0, dy: 0 };
      l.poly.at(Math.min(s, l.len), p);
      const k = this.cellKey(p.x, p.y);
      if (!seen.has(k)) {
        seen.add(k);
        const a = this.grid.get(k);
        if (a) a.push(l.idx);
        else this.grid.set(k, [l.idx]);
      }
    }
  }

  /** Links whose sampled points lie in the 3x3 cells around (x, y), grown ring by ring until at least one is found. */
  linksNear(x: number, y: number, maxRing = 6): number[] {
    const cx = Math.floor((x - this.gx0) / CELL);
    const cy = Math.floor((y - this.gy0) / CELL);
    for (let r = 1; r <= maxRing; r++) {
      const out = new Set<number>();
      for (let j = cy - r; j <= cy + r; j++) for (let i = cx - r; i <= cx + r; i++) for (const l of this.grid.get(j * this.gnx + i) ?? []) out.add(l);
      if (out.size) return [...out];
    }
    return [];
  }

  /** Best directed link to attach a door at (x, y): the nearest one that has the point on its right (sidewalk) side when possible. */
  makeDoor(x: number, y: number): Door {
    let bestScore = Infinity;
    let best: { l: WLink; p: Projection } | null = null;
    for (const li of this.linksNear(x, y)) {
      const l = this.links[li]!;
      const p = project(l.poly, x, y);
      const score = p.dist + (p.signed > 0 ? 0 : 14);
      if (score < bestScore) {
        bestScore = score;
        best = { l, p };
      }
    }
    if (!best) {
      // Fallback (empty neighbourhood): attach to the globally nearest link.
      for (const l of this.links) {
        const p = project(l.poly, x, y);
        if (p.dist < bestScore) {
          bestScore = p.dist;
          best = { l, p };
        }
      }
    }
    const { l, p } = best!;
    const sw = Math.min(l.walk.total, Math.max(0, (p.s / l.len) * l.walk.total));
    const q = { x: 0, y: 0, dx: 0, dy: 0 };
    l.walk.at(sw, q);
    return { link: l.idx, sw, x: q.x, y: q.y };
  }

  private addBuilding(b: CityBundle["buildings"][number], idx: number): void {
    let cx = 0;
    let cy = 0;
    for (const [x, y] of b.xy) {
      cx += x;
      cy += y;
    }
    cx /= b.xy.length;
    cy /= b.xy.length;
    const kind = kindOf(b.building);
    const floors = Math.max(1, Math.round(b.height_m / 3.2));
    this.buildings.push({
      idx, id: b.id, poly: b.xy, cx, cy, area: b.area_m2, height: b.height_m, floors, kind,
      weight: KIND_WEIGHT[kind] * Math.sqrt(Math.max(30, b.area_m2)) / 30, door: this.makeDoor(cx, cy), name: b.name,
    });
  }

  private addMetro(m: MetroLineData): void {
    const poly = new Polyline(m.polyline);
    const stations: WStation[] = m.stations.map((s, i) => {
      const mode = m.profile.find(([a, b]) => s.s_m >= a && s.s_m <= b)?.[2] ?? "elevated";
      return { idx: i, name: s.name.replace(/ \(synthetic\)/, ""), x: s.xy[0], y: s.xy[1], s: s.s_m, door: this.makeDoor(s.xy[0], s.xy[1]), mode };
    });
    this.metro.push({ id: m.id, name: m.name.replace(/ \(synthetic\)/, ""), colour: m.colour, poly, len: poly.total, stations, data: m });
  }

  nearestNode(x: number, y: number): number {
    let best = 0;
    let bd = Infinity;
    for (const n of this.nodes) {
      const d = (n.x - x) ** 2 + (n.y - y) ** 2;
      if (d < bd) {
        bd = d;
        best = n.idx;
      }
    }
    return best;
  }

  /** World position of `s` metres along the centre line of `link`, shifted `lat` metres to the right. */
  pointOnLink(link: number, s: number, lat: number, out: { x: number; y: number; dx: number; dy: number }): void {
    const l = this.links[link]!;
    l.poly.at(s, out);
    out.x += out.dy * lat;
    out.y -= out.dx * lat;
  }
}
