import * as THREE from "three";
import type { Building, MetroLineData, RoadLink, RoadNode } from "./types";

/** Map metres (x east, y north) -> three.js (X east, Y up, Z south). */
export const toWorld = (x: number, y: number, h = 0): THREE.Vector3 => new THREE.Vector3(x, h, -y);

export function hash01(i: number): number {
  let h = Math.imul(i ^ 0x9e3779b9, 0x85ebca6b);
  h ^= h >>> 13;
  h = Math.imul(h, 0xc2b2ae35);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

// ------------------------------------------------------------------------------------------------ polyline helpers
export class Polyline {
  readonly pts: [number, number][];
  readonly cum: number[];
  readonly total: number;
  constructor(pts: [number, number][]) {
    this.pts = pts;
    this.cum = [0];
    for (let i = 1; i < pts.length; i++) {
      const a = pts[i - 1]!;
      const b = pts[i]!;
      this.cum.push(this.cum[i - 1]! + Math.hypot(b[0] - a[0], b[1] - a[1]));
    }
    this.total = this.cum[this.cum.length - 1] ?? 0;
  }

  /** Point and unit tangent at arc length s (clamped to the polyline). */
  at(s: number, out: { x: number; y: number; dx: number; dy: number }): void {
    const cum = this.cum;
    const ss = Math.max(0, Math.min(this.total, s));
    let lo = 0;
    let hi = cum.length - 1;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (cum[mid]! <= ss) lo = mid;
      else hi = mid;
    }
    const a = this.pts[lo]!;
    const b = this.pts[Math.min(lo + 1, this.pts.length - 1)]!;
    const seg = cum[Math.min(lo + 1, cum.length - 1)]! - cum[lo]!;
    const u = seg > 0 ? (ss - cum[lo]!) / seg : 0;
    out.x = a[0] + u * (b[0] - a[0]);
    out.y = a[1] + u * (b[1] - a[1]);
    const dx = b[0] - a[0];
    const dy = b[1] - a[1];
    const n = Math.hypot(dx, dy) || 1;
    out.dx = dx / n;
    out.dy = dy / n;
  }
}

/** Offset a polyline to its right (looking along the direction of travel) by `offset` metres; averaged vertex normals. */
export function offsetPolyline(pts: [number, number][], offset: number): [number, number][] {
  const out: [number, number][] = [];
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i]!;
    let nx = 0;
    let ny = 0;
    for (const [a, b] of [[pts[i - 1], p], [p, pts[i + 1]]] as const) {
      if (!a || !b) continue;
      const dx = b[0] - a[0];
      const dy = b[1] - a[1];
      const n = Math.hypot(dx, dy) || 1;
      nx += dy / n;
      ny += -dx / n;
    }
    const m = Math.hypot(nx, ny) || 1;
    out.push([p[0] + (nx / m) * offset, p[1] + (ny / m) * offset]);
  }
  return out;
}

// ------------------------------------------------------------------------------------------------------- roads
export interface RoadMesh {
  geometry: THREE.BufferGeometry;
  colour: THREE.BufferAttribute;
  ranges: { start: number; count: number }[]; // vertex ranges per link (same order as the links array)
}

export const LANE_W = 3.5;
/** Visual minimum width of one directed link ribbon (m): a 1-lane lane in real OSM data is narrower than a vehicle's visual footprint. */
export const MIN_LINK_W = 4.5;
export const PAVEMENT: [number, number, number] = [0.6, 0.6, 0.57];
export const ASPHALT: [number, number, number] = [0.2, 0.21, 0.235];

export function linkWidth(lanes: number): number {
  return Math.max(MIN_LINK_W, lanes * LANE_W);
}

/** Pavement strips under the carriageways (one merged mesh): from 1.6 m left of the centre line to 2 m beyond the right edge. */
export function buildPavement(links: RoadLink[]): THREE.BufferGeometry {
  const pos: number[] = [];
  const idx: number[] = [];
  for (const l of links) {
    const a = offsetPolyline(l.geometry, -1.6);
    const b = offsetPolyline(l.geometry, linkWidth(l.lanes) + 2.0);
    const start = pos.length / 3;
    for (let i = 0; i < a.length; i++) {
      pos.push(a[i]![0], 0.05, -a[i]![1], b[i]![0], 0.05, -b[i]![1]);
      if (i > 0) {
        const k = start + 2 * (i - 1);
        idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2);
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

/** One merged ribbon mesh for all links (each link a ribbon from its centreline to its right edge) plus junction discs. */
export function buildRoadMesh(links: RoadLink[], nodes: RoadNode[]): RoadMesh {
  const pos: number[] = [];
  const col: number[] = [];
  const idx: number[] = [];
  const ranges: { start: number; count: number }[] = [];
  const y = 0.1;
  for (const l of links) {
    const hw = linkWidth(l.lanes) / 2;
    const left = offsetPolyline(l.geometry, 0); // centreline
    const right = offsetPolyline(l.geometry, 2 * hw);
    const start = pos.length / 3;
    for (let i = 0; i < left.length; i++) {
      const a = left[i]!;
      const b = right[i]!;
      pos.push(a[0], y, -a[1], b[0], y, -b[1]);
      col.push(...ASPHALT, ...ASPHALT);
      if (i > 0) {
        const k = start + 2 * (i - 1);
        idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2);
      }
    }
    ranges.push({ start, count: left.length * 2 });
  }
  // junction discs hide the gaps between ribbons
  for (const n of nodes) {
    const base = pos.length / 3;
    const r = 7.5;
    pos.push(n.xy[0], y - 0.01, -n.xy[1]);
    col.push(...ASPHALT);
    for (let k = 0; k < 12; k++) {
      const a = (k / 12) * Math.PI * 2;
      pos.push(n.xy[0] + Math.cos(a) * r, y - 0.01, -n.xy[1] + Math.sin(a) * r);
      col.push(...ASPHALT);
      idx.push(base, base + 1 + k, base + 1 + ((k + 1) % 12));
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  const colour = new THREE.Float32BufferAttribute(col, 3);
  g.setAttribute("color", colour);
  g.setIndex(idx);
  g.computeVertexNormals();
  return { geometry: g, colour, ranges };
}

/** Thin centre lines (shared edge of the two directions) as one merged ribbon. */
export function buildCentreLines(links: RoadLink[]): THREE.BufferGeometry {
  const pos: number[] = [];
  const idx: number[] = [];
  for (const l of links) {
    const a = offsetPolyline(l.geometry, -0.12);
    const b = offsetPolyline(l.geometry, 0.12);
    const start = pos.length / 3;
    for (let i = 0; i < a.length; i++) {
      pos.push(a[i]![0], 0.13, -a[i]![1], b[i]![0], 0.13, -b[i]![1]);
      if (i > 0) {
        const k = start + 2 * (i - 1);
        idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2);
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

// ---------------------------------------------------------------------------------------------------- buildings
export const WALL_TINTS: [number, number, number][] = [
  [0.86, 0.8, 0.68],
  [0.78, 0.72, 0.62],
  [0.9, 0.86, 0.78],
  [0.7, 0.76, 0.8],
  [0.82, 0.66, 0.56],
  [0.74, 0.78, 0.7],
  [0.88, 0.82, 0.5],
];

/** All buildings as one non-indexed mesh: walls (darker at the foot), roofs triangulated with earcut; colour by id hash. */
export function buildBuildings(bs: Building[]): THREE.BufferGeometry {
  const pos: number[] = [];
  const col: number[] = [];
  for (const b of bs) {
    const ring = b.xy;
    if (ring.length < 3) continue;
    const tint = WALL_TINTS[Math.floor(hash01(b.id) * WALL_TINTS.length)]!;
    const k = 0.88 + 0.24 * hash01(b.id * 7 + 3);
    const hgt = b.height_m;
    for (let i = 0; i < ring.length; i++) {
      const a = ring[i]!;
      const c = ring[(i + 1) % ring.length]!;
      const quad: [number, number, number, number][] = [
        [a[0], 0, -a[1], 0.72],
        [c[0], 0, -c[1], 0.72],
        [c[0], hgt, -c[1], 1],
        [a[0], hgt, -a[1], 1],
      ];
      for (const q of [0, 1, 2, 0, 2, 3]) {
        const v = quad[q]!;
        pos.push(v[0], v[1], v[2]);
        col.push(tint[0] * k * v[3], tint[1] * k * v[3], tint[2] * k * v[3]);
      }
    }
    const contour = ring.map((p) => new THREE.Vector2(p[0], p[1]));
    const tris = THREE.ShapeUtils.triangulateShape(contour, []);
    for (const t of tris) {
      for (const vi of t) {
        const p = ring[vi]!;
        pos.push(p[0], hgt, -p[1]);
        col.push(tint[0] * k * 0.62, tint[1] * k * 0.62, tint[2] * k * 0.66);
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
  g.computeVertexNormals();
  return g;
}

// -------------------------------------------------------------------------------------------------------- water
export function waterAreaGeometry(xy: [number, number][], holes: [number, number][][] = []): THREE.BufferGeometry {
  const shape = new THREE.Shape(xy.map((p) => new THREE.Vector2(p[0], p[1])));
  for (const h of holes) if (h.length >= 3) shape.holes.push(new THREE.Path(h.map((p) => new THREE.Vector2(p[0], p[1]))));
  const g = new THREE.ShapeGeometry(shape);
  g.rotateX(-Math.PI / 2); // (x, y, 0) -> (x, 0, -y)
  return g;
}

export function ribbonGeometry(pts: [number, number][], width: number, y: number): THREE.BufferGeometry {
  const a = offsetPolyline(pts, -width / 2);
  const b = offsetPolyline(pts, width / 2);
  const pos: number[] = [];
  const idx: number[] = [];
  for (let i = 0; i < a.length; i++) {
    pos.push(a[i]![0], y, -a[i]![1], b[i]![0], y, -b[i]![1]);
    if (i > 0) idx.push(2 * (i - 1), 2 * (i - 1) + 1, 2 * i, 2 * (i - 1) + 1, 2 * i + 1, 2 * i);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

// --------------------------------------------------------------------------------------------------------- metro
export const METRO_HEIGHT = { elevated: 9.0, "at-grade": 0.3, underground: -7.0 } as const;

/** Track height at arc length s: the mode height with 80 m ramps across mode boundaries. */
export function metroHeightAt(profile: MetroLineData["profile"], s: number): number {
  const mode = (q: number): keyof typeof METRO_HEIGHT => {
    for (const [a, b, m] of profile) if (q >= a - 1e-6 && q <= b + 1e-6) return m;
    return "at-grade";
  };
  let h: number = METRO_HEIGHT[mode(s)];
  const ramp = 40;
  const bounds: number[] = [];
  for (let i = 0; i < profile.length - 1; i++) bounds.push(profile[i]![1]);
  for (const b of bounds) {
    if (Math.abs(s - b) < ramp) {
      const hA: number = METRO_HEIGHT[mode(b - 1)];
      const hB: number = METRO_HEIGHT[mode(b + 1)];
      h = hA + ((s - (b - ramp)) / (2 * ramp)) * (hB - hA);
    }
  }
  return h;
}

/** Metro track as a ribbon following `heightAt`; returns the geometry and the sample points used for beams/pillars. */
export function metroTrack(line: MetroLineData, width: number, step = 12): { geometry: THREE.BufferGeometry; samples: { s: number; x: number; y: number; h: number; dx: number; dy: number }[] } {
  const pl = new Polyline(line.polyline);
  const n = Math.max(2, Math.ceil(pl.total / step));
  const pos: number[] = [];
  const idx: number[] = [];
  const samples: { s: number; x: number; y: number; h: number; dx: number; dy: number }[] = [];
  const tmp = { x: 0, y: 0, dx: 0, dy: 0 };
  for (let i = 0; i <= n; i++) {
    const s = (pl.total * i) / n;
    pl.at(s, tmp);
    const h = metroHeightAt(line.profile, s);
    const nx = tmp.dy;
    const ny = -tmp.dx;
    pos.push(tmp.x - nx * (width / 2), h, -(tmp.y - ny * (width / 2)), tmp.x + nx * (width / 2), h, -(tmp.y + ny * (width / 2)));
    samples.push({ s, x: tmp.x, y: tmp.y, h, dx: tmp.dx, dy: tmp.dy });
    if (i > 0) idx.push(2 * (i - 1), 2 * (i - 1) + 1, 2 * i, 2 * (i - 1) + 1, 2 * i + 1, 2 * i);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return { geometry: g, samples };
}
