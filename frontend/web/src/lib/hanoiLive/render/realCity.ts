/**
 * The picture of the real (OpenStreetMap) city: streets and alleys as mapped, lake and river edges, bridges with their steel trusses, stylised
 * models of well-known landmarks and name labels.  Everything sits on real footprints and lines from the map; the model shapes (towers, domes,
 * roofs) are original drawings that only illustrate the building and are not surveyed.  A landmark disappears when the structure model says
 * its building has collapsed (the rubble of LiveBuildings stays), so it never contradicts the engine.
 */
import * as THREE from "three";
import { ASPHALT, PAVEMENT, linkWidth, offsetPolyline } from "../../hanoiCity/geometry";
import type { CityBundle, Street } from "../../hanoiCity/types";
import type { Structures } from "../physics/structures";
import type { World, WBuilding } from "../world";

type Pt = [number, number];

type LandmarkKind = "cathedral" | "opera" | "turtle" | "temple" | "watertower" | "market";
/** `facing`: map direction of the main front (towards the street or square the building looks at). */
const LANDMARKS: Record<string, { kind: LandmarkKind; facing?: Pt; label: string }> = {
  "Nhà thờ Lớn": { kind: "cathedral", facing: [1, 0], label: "Nhà thờ Lớn" },
  "Nhà hát Lớn": { kind: "opera", facing: [-1, 0], label: "Nhà hát Lớn" },
  "Tháp Rùa": { kind: "turtle", facing: [0, -1], label: "Tháp Rùa" },
  "Đền Ngọc Sơn": { kind: "temple", facing: [1, 0], label: "Đền Ngọc Sơn" },
  "Tháp nước Hàng Đậu": { kind: "watertower", label: "Tháp nước Hàng Đậu" },
  "Chợ Đồng Xuân": { kind: "market", facing: [-1, 0], label: "Chợ Đồng Xuân" },
};
/** Buildings that only get a name tag. */
const NAMED_ONLY: Record<string, string> = {
  "Nhà tù Hỏa Lò": "Nhà tù Hỏa Lò",
  "Tòa nhà trung tâm Bưu điện Hà Nội": "Bưu điện Hà Nội",
  "Ngân hàng Nhà nước Việt Nam": "Ngân hàng Nhà nước",
};

const nfc = (s: string): string => s.normalize("NFC");

/** Indices of the buildings that a landmark model replaces (LiveBuildings must not extrude them). */
export function landmarkBuildings(world: World): Set<number> {
  const out = new Set<number>();
  for (const b of world.buildings) if (LANDMARKS[nfc(b.name)]) out.add(b.idx);
  return out;
}

/* ------------------------------------------------------------------------------------------------ flat layers */

function ribbon(pos: number[], idx: number[], left: Pt[], right: Pt[], y: number): void {
  const base = pos.length / 3;
  for (let i = 0; i < left.length; i++) {
    pos.push(left[i]![0], y, -left[i]![1], right[i]![0], y, -right[i]![1]);
    if (i > 0) {
      const k = base + 2 * (i - 1);
      idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2);
    }
  }
}

function disc(pos: number[], idx: number[], c: Pt, r: number, y: number): void {
  const base = pos.length / 3;
  pos.push(c[0], y, -c[1]);
  const N = 10;
  for (let k = 0; k < N; k++) {
    const a = (k / N) * Math.PI * 2;
    pos.push(c[0] + Math.cos(a) * r, y, -(c[1] + Math.sin(a) * r));
  }
  for (let k = 0; k < N; k++) idx.push(base, base + 1 + k, base + 1 + ((k + 1) % N));
}

function flatMesh(pos: number[], idx: number[], colour: THREE.ColorRepresentation): THREE.Mesh {
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  // double sided: a ribbon that doubles back on itself must not show holes
  const m = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ color: colour, side: THREE.DoubleSide }));
  m.receiveShadow = true;
  return m;
}

/** Offsets of the carriageway edges, right of the way (one-way streets: traffic drives on the right of the line). */
function streetEdges(s: Street): [number, number] {
  const w = linkWidth(s.lanes);
  return s.oneway ? [-0.8, w] : [-w, w];
}

function streetLayers(streets: Street[]): THREE.Mesh[] {
  const aPos: number[] = [];
  const aIdx: number[] = [];
  const pPos: number[] = [];
  const pIdx: number[] = [];
  for (const s of streets) {
    if (s.xy.length < 2) continue;
    const [l, r] = streetEdges(s);
    ribbon(aPos, aIdx, offsetPolyline(s.xy, l), offsetPolyline(s.xy, r), 0.085);
    ribbon(pPos, pIdx, offsetPolyline(s.xy, l - 1.8), offsetPolyline(s.xy, r + 1.8), 0.05);
    const mid = (l + r) / 2;
    const half = (r - l) / 2;
    for (const end of [0, s.xy.length - 1]) {
      const c = offsetPolyline(s.xy, mid)[end]!;
      disc(aPos, aIdx, c, half, 0.084);
      disc(pPos, pIdx, c, half + 1.8, 0.049);
    }
  }
  const tint = (c: [number, number, number]): THREE.Color => new THREE.Color(c[0], c[1], c[2]);
  return [flatMesh(pPos, pIdx, tint(PAVEMENT)), flatMesh(aPos, aIdx, tint(ASPHALT))];
}

const PATH_WIDTH: Record<string, number> = { footway: 1.8, path: 1.4, steps: 1.8, pedestrian: 5, service: 3, cycleway: 1.8, track: 2.2 };

function pathLayers(paths: NonNullable<CityBundle["paths"]>): THREE.Mesh[] {
  const pos: number[] = [];
  const idx: number[] = [];
  const sPos: number[] = [];
  const sIdx: number[] = [];
  for (const p of paths) {
    if (p.xy.length < 2) continue;
    const w = PATH_WIDTH[p.kind] ?? 1.8;
    const [dp, di] = p.kind === "service" ? [sPos, sIdx] : [pos, idx];
    ribbon(dp, di, offsetPolyline(p.xy, -w / 2), offsetPolyline(p.xy, w / 2), p.kind === "service" ? 0.04 : 0.045);
  }
  return [flatMesh(pos, idx, "#c9b990"), flatMesh(sPos, sIdx, "#8f8a7e")];
}

/** Stone edging along lake and river banks (not along the edge of the model where a polygon was cut). */
function shoreLines(water: CityBundle["water"], bounds: { x0: number; y0: number; x1: number; y1: number }): THREE.Mesh {
  const pos: number[] = [];
  const idx: number[] = [];
  const onCut = (a: Pt, b: Pt): boolean =>
    [bounds.x0, bounds.x1].some((x) => Math.abs(a[0] - x) < 0.6 && Math.abs(b[0] - x) < 0.6) ||
    [bounds.y0, bounds.y1].some((y) => Math.abs(a[1] - y) < 0.6 && Math.abs(b[1] - y) < 0.6);
  for (const area of water.areas) {
    for (const ring of [area.xy, ...(area.holes ?? [])]) {
      for (let i = 0; i < ring.length; i++) {
        const a = ring[i]!;
        const b = ring[(i + 1) % ring.length]!;
        if (onCut(a, b) || Math.hypot(b[0] - a[0], b[1] - a[1]) < 0.05) continue;
        ribbon(pos, idx, offsetPolyline([a, b], -1.3), offsetPolyline([a, b], 1.3), 0.09);
      }
    }
  }
  return flatMesh(pos, idx, "#a7977a");
}

/* ------------------------------------------------------------------------------------------------ bridges */

/** Points every `step` metres along a polyline, with the unit direction. */
function sample(pts: Pt[], step: number): { x: number; y: number; dx: number; dy: number; s: number }[] {
  const out: { x: number; y: number; dx: number; dy: number; s: number }[] = [];
  let acc = 0;
  let next = 0;
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1]!;
    const b = pts[i]!;
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (len === 0) continue;
    const dx = (b[0] - a[0]) / len;
    const dy = (b[1] - a[1]) / len;
    while (next <= acc + len) {
      const t = next - acc;
      out.push({ x: a[0] + dx * t, y: a[1] + dy * t, dx, dy, s: next });
      next += step;
    }
    acc += len;
  }
  return out;
}

const lengthOf = (pts: Pt[]): number => pts.reduce((n, p, i) => (i ? n + Math.hypot(p[0] - pts[i - 1]![0], p[1] - pts[i - 1]![1]) : 0), 0);

/** The centre line of a named bridge: the longest way, averaged with a parallel twin if there is one (separate carriageways). */
function bridgeAxis(ways: Pt[][]): Pt[] {
  const sorted = [...ways].sort((a, b) => lengthOf(b) - lengthOf(a));
  const main = sorted[0]!;
  const n = Math.max(2, Math.round(lengthOf(main) / 10));
  const a = sample(main, lengthOf(main) / n);
  for (const other of sorted.slice(1)) {
    if (lengthOf(other) < 0.8 * lengthOf(main)) break;
    let b = sample(other, lengthOf(other) / n);
    if (Math.hypot(b[0]!.x - a[0]!.x, b[0]!.y - a[0]!.y) > Math.hypot(b.at(-1)!.x - a[0]!.x, b.at(-1)!.y - a[0]!.y)) b = b.reverse();
    const mid = a[Math.floor(a.length / 2)]!;
    const off = b[Math.floor(b.length / 2)]!;
    if (Math.hypot(mid.x - off.x, mid.y - off.y) > 30) continue;
    return a.map((p, i): Pt => {
      const q = b[Math.min(i, b.length - 1)]!;
      return [(p.x + q.x) / 2, (p.y + q.y) / 2];
    });
  }
  return a.map((p): Pt => [p.x, p.y]);
}

/** Collects thin beams and builds one instanced mesh per colour. */
class Beams {
  private readonly list: { a: THREE.Vector3; b: THREE.Vector3; t: number }[] = [];

  add(a: THREE.Vector3, b: THREE.Vector3, t: number): void {
    this.list.push({ a, b, t });
  }

  mesh(colour: THREE.ColorRepresentation): THREE.InstancedMesh {
    const geo = new THREE.BoxGeometry(1, 1, 1);
    const m = new THREE.InstancedMesh(geo, new THREE.MeshLambertMaterial({ color: colour }), Math.max(1, this.list.length));
    const mat = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    const x = new THREE.Vector3(1, 0, 0);
    this.list.forEach((e, i) => {
      const d = e.b.clone().sub(e.a);
      const len = d.length();
      q.setFromUnitVectors(x, d.normalize());
      mat.compose(e.a.clone().add(e.b).multiplyScalar(0.5), q, new THREE.Vector3(len, e.t, e.t));
      m.setMatrixAt(i, mat);
    });
    m.count = this.list.length;
    m.castShadow = true;
    m.instanceMatrix.needsUpdate = true;
    return m;
  }
}

/** Steel truss superstructure.  "cantilever": tall over the piers, low between them (Long Biên); "flat": parallel chords (Chương Dương). */
function truss(beams: Beams, piers: Beams, axis: Pt[], shape: "cantilever" | "flat", halfWidth: number, span: number, skip: number): void {
  const total = lengthOf(axis);
  const pts = sample(axis, span / 8);
  if (pts.length < 9) return;
  const height = (s: number): number => (shape === "flat" ? 7.5 : 4 + 10 * (1 - Math.sin((Math.PI * ((s - skip) % span)) / span)));
  const at = (p: (typeof pts)[number], side: number, h: number): THREE.Vector3 => new THREE.Vector3(p.x + p.dy * side, h, -(p.y - p.dx * side));
  for (const side of [-halfWidth, halfWidth]) {
    for (let i = 1; i < pts.length; i++) {
      const a = pts[i - 1]!;
      const b = pts[i]!;
      if (a.s < skip || b.s > total) continue;
      beams.add(at(a, side, height(a.s)), at(b, side, height(b.s)), 0.9); // top chord
      beams.add(at(a, side, 0.6), at(b, side, 0.6), 0.7); // bottom chord
      beams.add(at(a, side, 0.6), at(a, side, height(a.s)), 0.45); // post
      beams.add(at(a, side, i % 2 ? 0.6 : height(a.s)), at(b, side, i % 2 ? height(b.s) : 0.6), 0.45); // diagonal
    }
  }
  // masonry piers and, above the deck, portal frames at every support
  for (const p of sample(axis, span)) {
    const s = p.s + skip;
    if (s > total - 1) break;
    const q = pts.find((v) => v.s >= s);
    if (!q) break;
    piers.add(at(q, -halfWidth - 2.5, 0.2), at(q, halfWidth + 2.5, 0.2), 4.5);
    beams.add(at(q, -halfWidth, height(q.s)), at(q, halfWidth, height(q.s)), 0.6);
  }
}

function bridgeLayers(bridges: NonNullable<CityBundle["bridges"]>): THREE.Object3D[] {
  const byName = new Map<string, Pt[][]>();
  for (const b of bridges) {
    const name = nfc(b.name);
    if (!byName.has(name)) byName.set(name, []);
    byName.get(name)!.push(b.xy);
  }
  const rust = new Beams();
  const steel = new Beams();
  const stone = new Beams();
  const red = new Beams();
  const rail = new Beams();
  const decks: number[] = [];
  const deckIdx: number[] = [];
  for (const [name, ways] of byName) {
    if (name === "Cầu Long Biên") truss(rust, stone, bridgeAxis(ways), "cantilever", 8, 75, 60);
    else if (name === "Cầu Chương Dương") truss(steel, stone, bridgeAxis(ways), "flat", 9, 65, 90);
    else if (name === "Cầu Thê Húc") thehuc(red, ways[0]!, decks, deckIdx);
    if (name === "Cầu Thê Húc") continue;
    for (const way of ways) {
      // railings on both sides of every road bridge
      const w = 3.2;
      for (const side of [-w, w]) {
        const edge = offsetPolyline(way, side);
        for (let i = 1; i < edge.length; i++) {
          rail.add(new THREE.Vector3(edge[i - 1]![0], 1.1, -edge[i - 1]![1]), new THREE.Vector3(edge[i]![0], 1.1, -edge[i]![1]), 0.3);
        }
      }
    }
  }
  const out: THREE.Object3D[] = [rust.mesh("#6e4a35"), steel.mesh("#5f7a70"), stone.mesh("#8d836f"), red.mesh("#b3261e"), rail.mesh("#77736a")];
  if (decks.length) out.push(flatMesh(decks, deckIdx, "#c0392b"));
  return out;
}

/** The red wooden footbridge to Ngọc Sơn temple: an arched deck with railings. */
function thehuc(beams: Beams, way: Pt[], pos: number[], idx: number[]): void {
  const total = lengthOf(way);
  const pts = sample(way, total / 14);
  const rise = (s: number): number => 0.35 + 2.4 * Math.sin((Math.PI * s) / total);
  const at = (p: (typeof pts)[number], side: number, h: number): THREE.Vector3 => new THREE.Vector3(p.x + p.dy * side, h, -(p.y - p.dx * side));
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1]!;
    const b = pts[i]!;
    const base = pos.length / 3;
    for (const [p, side] of [[a, -2], [a, 2], [b, -2], [b, 2]] as const) {
      const v = at(p, side, rise(p.s));
      pos.push(v.x, v.y, v.z);
    }
    idx.push(base, base + 1, base + 2, base + 1, base + 3, base + 2);
    for (const side of [-2, 2]) {
      beams.add(at(a, side, rise(a.s) + 1.3), at(b, side, rise(b.s) + 1.3), 0.28);
      beams.add(at(a, side, rise(a.s)), at(a, side, rise(a.s) + 1.3), 0.22);
      beams.add(at(a, side, 0.05), at(a, side, rise(a.s)), 0.35);
    }
  }
}

/* ------------------------------------------------------------------------------------------------ landmarks */

interface Frame {
  cx: number;
  cy: number;
  /** unit vector of the front direction */
  ux: number;
  uy: number;
  depth: number; // along the front direction
  width: number; // across
}

/** Smallest rectangle around the footprint, turned so that its `u` axis is the edge direction closest to `facing`. */
function frameOf(poly: Pt[], facing: Pt = [1, 0]): Frame {
  let best: Frame | null = null;
  let area = Infinity;
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i]!;
    const b = poly[(i + 1) % poly.length]!;
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (len < 1) continue;
    const ex = (b[0] - a[0]) / len;
    const ey = (b[1] - a[1]) / len;
    let u0 = Infinity;
    let u1 = -Infinity;
    let v0 = Infinity;
    let v1 = -Infinity;
    for (const [x, y] of poly) {
      const u = x * ex + y * ey;
      const v = -x * ey + y * ex;
      u0 = Math.min(u0, u);
      u1 = Math.max(u1, u);
      v0 = Math.min(v0, v);
      v1 = Math.max(v1, v);
    }
    const ar = (u1 - u0) * (v1 - v0);
    if (ar >= area) continue;
    area = ar;
    const um = (u0 + u1) / 2;
    const vm = (v0 + v1) / 2;
    const cx = um * ex - vm * ey;
    const cy = um * ey + vm * ex;
    const sides: [number, number, number, number][] = [
      [ex, ey, u1 - u0, v1 - v0],
      [-ex, -ey, u1 - u0, v1 - v0],
      [-ey, ex, v1 - v0, u1 - u0],
      [ey, -ex, v1 - v0, u1 - u0],
    ];
    const [ux, uy, depth, width] = sides.sort((p, q) => q[0] * facing[0] + q[1] * facing[1] - (p[0] * facing[0] + p[1] * facing[1]))[0]!;
    best = { cx, cy, ux, uy, depth, width };
  }
  return best ?? { cx: poly[0]![0], cy: poly[0]![1], ux: 1, uy: 0, depth: 10, width: 10 };
}

class Kit {
  private readonly mats = new Map<string, THREE.MeshLambertMaterial>();
  private readonly geos: THREE.BufferGeometry[] = [];

  mat(c: string): THREE.MeshLambertMaterial {
    let m = this.mats.get(c);
    if (!m) this.mats.set(c, (m = new THREE.MeshLambertMaterial({ color: c })));
    return m;
  }

  add(g: THREE.Group, geo: THREE.BufferGeometry, colour: string, x: number, y: number, z: number): THREE.Mesh {
    this.geos.push(geo);
    const m = new THREE.Mesh(geo, this.mat(colour));
    m.position.set(x, y, z);
    m.castShadow = true;
    m.receiveShadow = true;
    g.add(m);
    return m;
  }

  /** Box of size sx (front-back) x sy x sz (across), its base at height y. */
  box(g: THREE.Group, sx: number, sy: number, sz: number, colour: string, x = 0, y = 0, z = 0): THREE.Mesh {
    return this.add(g, new THREE.BoxGeometry(sx, sy, sz), colour, x, y + sy / 2, z);
  }

  /** Gable roof: ridge along x (front-back) when `along` is "x", along z otherwise. */
  gable(g: THREE.Group, sx: number, rise: number, sz: number, colour: string, x: number, y: number, z: number, along: "x" | "z" = "x"): void {
    const [len, half] = along === "x" ? [sx, sz / 2] : [sz, sx / 2];
    const shape = new THREE.Shape([new THREE.Vector2(-half, 0), new THREE.Vector2(half, 0), new THREE.Vector2(0, rise)]);
    const geo = new THREE.ExtrudeGeometry(shape, { depth: len, bevelEnabled: false });
    geo.translate(0, 0, -len / 2);
    if (along === "x") geo.rotateY(Math.PI / 2);
    this.add(g, geo, colour, x, y, z);
  }

  /** Four-sided (hip) roof over sx x sz; `top` is the fraction of the base kept at the top (0 = point). */
  hip(g: THREE.Group, sx: number, rise: number, sz: number, colour: string, x: number, y: number, z: number, top = 0): void {
    const geo = new THREE.CylinderGeometry((top * Math.SQRT2) / 2, Math.SQRT2 / 2, rise, 4, 1);
    geo.rotateY(Math.PI / 4);
    geo.scale(sx, 1, sz);
    this.add(g, geo, colour, x, y + rise / 2, z);
  }

  cylinder(g: THREE.Group, r0: number, r1: number, h: number, colour: string, x: number, y: number, z: number, seg = 16): void {
    this.add(g, new THREE.CylinderGeometry(r0, r1, h, seg), colour, x, y + h / 2, z);
  }

  dome(g: THREE.Group, r: number, colour: string, x: number, y: number, z: number): void {
    this.add(g, new THREE.SphereGeometry(r, 18, 9, 0, Math.PI * 2, 0, Math.PI / 2), colour, x, y, z);
  }

  dispose(): void {
    for (const g of this.geos) g.dispose();
    for (const m of this.mats.values()) m.dispose();
  }
}

function landmarkModel(kit: Kit, kind: LandmarkKind, f: Frame): THREE.Group {
  const g = new THREE.Group();
  const d = f.depth;
  const w = f.width;
  const front = d / 2;
  if (kind === "cathedral") {
    const nave = w * 0.52;
    kit.box(g, d, 17, nave, "#b9b3a6");
    kit.gable(g, d, 8, nave + 1, "#8d5a47", 0, 17, 0, "x");
    kit.box(g, d * 0.2, 14, w, "#b9b3a6", -d * 0.12);
    kit.gable(g, d * 0.22, 6, w + 1, "#8d5a47", -d * 0.12, 14, 0, "z");
    const t = Math.min(11, nave * 0.36);
    for (const side of [-1, 1]) {
      const z = side * (nave / 2 - t / 2 + 1);
      kit.box(g, t, 31, t, "#aaa396", front - t / 2, 0, z);
      kit.box(g, t + 1.2, 1.4, t + 1.2, "#6f685b", front - t / 2, 31, z);
      kit.box(g, t + 0.8, 1, t + 0.8, "#6f685b", front - t / 2, 19, z);
      kit.hip(g, t, 5, t, "#6f685b", front - t / 2, 32.4, z);
      kit.box(g, 0.4, 3.4, 0.4, "#4c463d", front - t / 2, 37, z);
      kit.box(g, 0.4, 0.4, 1.8, "#4c463d", front - t / 2, 39, z);
      for (const y of [9, 23]) kit.box(g, 0.4, 5.5, t * 0.34, "#2e2a26", front + 0.1, y, z);
    }
    kit.gable(g, 3, 9, nave - t, "#b9b3a6", front - 1.6, 17, 0, "x");
    const rose = kit.add(g, new THREE.CylinderGeometry(2.7, 2.7, 0.4, 20), "#2b3550", front + 0.25, 13.5, 0);
    rose.rotation.z = Math.PI / 2;
    kit.box(g, 0.5, 6.5, 4.6, "#3a2a1e", front + 0.15, 0, 0);
  } else if (kind === "opera") {
    kit.box(g, d, 1.6, w + 2, "#b9ab8b");
    kit.box(g, d - 2, 14, w, "#e6d09a", -1, 1.6);
    kit.box(g, d - 0.8, 1.2, w + 1.4, "#f3ecd9", -1, 15.6);
    kit.box(g, d * 0.72, 5, w * 0.8, "#e6d09a", -d * 0.1, 16.8);
    kit.hip(g, d * 0.6, 9, w * 0.66, "#55616c", -d * 0.14, 21.8, 0, 0.45);
    kit.cylinder(g, 7.5, 7.5, 3, "#f3ecd9", -d * 0.04, 29.5, 0);
    kit.dome(g, 7.2, "#4a5661", -d * 0.04, 32.5, 0);
    kit.cylinder(g, 1, 1.3, 3.5, "#c9a14a", -d * 0.04, 39.2, 0, 8);
    for (const side of [-1, 1]) {
      kit.cylinder(g, 4.6, 4.6, 4, "#f3ecd9", front - 6, 16.8, side * (w / 2 - 6));
      kit.dome(g, 4.4, "#4a5661", front - 6, 20.8, side * (w / 2 - 6));
    }
    const cols = 8;
    for (let i = 0; i < cols; i++) kit.cylinder(g, 0.8, 0.95, 11, "#f6f1e3", front + 0.6, 1.6, -w * 0.32 + (i * (w * 0.64)) / (cols - 1), 10);
    kit.box(g, 3.4, 1.4, w * 0.7, "#f3ecd9", front + 0.2, 12.6);
    kit.gable(g, 3, 4.5, w * 0.68, "#e6d09a", front + 0.2, 14, 0, "x");
    for (let i = 0; i < 3; i++) kit.box(g, 3, 0.5, w * 0.74, "#cbbd9c", front + 3 + i * 1.6, 1.1 - i * 0.5);
    for (let i = 0; i < 7; i++) kit.box(g, 0.3, 5.2, 2.4, "#4b3a2a", front - 1.9, 2.4, -w * 0.3 + (i * w * 0.6) / 6);
  } else if (kind === "turtle") {
    const tiers: [number, number, number][] = [[6.6, 3.4, 5.6], [5, 2.8, 4.2], [3.4, 2.2, 2.8]];
    let y = 0;
    kit.cylinder(g, 5.4, 6, 0.8, "#8f8a78", 0, 0, 0, 12);
    y = 0.8;
    for (const [sx, sy, sz] of tiers) {
      kit.box(g, sx, sy, sz, "#c3b89e", 0, y);
      kit.box(g, sx + 0.7, 0.35, sz + 0.7, "#8c8470", 0, y + sy);
      for (const side of [-1, 1]) {
        kit.box(g, 0.15, sy * 0.55, sz * 0.22, "#2f2a22", side * (sx / 2 + 0.02), y + 0.3);
        kit.box(g, sx * 0.2, sy * 0.55, 0.15, "#2f2a22", 0, y + 0.3, side * (sz / 2 + 0.02));
      }
      y += sy + 0.35;
    }
    kit.hip(g, 3, 1.8, 2.6, "#6f4a36", 0, y, 0);
  } else if (kind === "temple") {
    kit.box(g, d, 0.9, w, "#9b9177");
    const bx = d * 0.62;
    const bz = w * 0.62;
    kit.box(g, bx, 5, bz, "#8e3326", 0, 0.9);
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) kit.cylinder(g, 0.55, 0.55, 5, "#b3261e", (sx * d * 0.36), 0.9, (sz * w * 0.36), 8);
    const roof = (scale: number, y: number, rise: number): void => {
      kit.hip(g, d * scale, rise, w * scale, "#4f382c", 0, y, 0, 0.4);
      for (const sx of [-1, 1]) {
        for (const sz of [-1, 1]) {
          const tip = kit.box(g, 3.2, 0.45, 0.45, "#c9a14a", (sx * d * scale) / 2, y + 0.4, (sz * w * scale) / 2);
          tip.rotation.set(0, Math.atan2(-sz * w, sx * d), 0.55); // upturned eave corner
        }
      }
    };
    roof(0.98, 5.9, 3);
    kit.box(g, bx * 0.55, 2.4, bz * 0.55, "#8e3326", 0, 8.6);
    roof(0.62, 11, 2.8);
  } else if (kind === "watertower") {
    const r = Math.min(d, w) / 2;
    kit.cylinder(g, r * 0.98, r, 15, "#b0a48c", 0, 0, 0, 24);
    kit.cylinder(g, r * 1.08, r * 1.08, 1.1, "#8b8170", 0, 15, 0, 24);
    kit.cylinder(g, r * 0.9, r * 0.92, 5, "#a2967e", 0, 16.1, 0, 24);
    kit.cylinder(g, r * 1.02, r * 1.02, 0.8, "#8b8170", 0, 21.1, 0, 24);
    kit.cylinder(g, 0.4, r, 6, "#6d5b4a", 0, 21.9, 0, 24);
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2;
      for (const [y, rr] of [[5, r], [17, r * 0.91]] as const) {
        const win = kit.box(g, 0.3, 2.6, 1.2, "#332c24", Math.cos(a) * rr, y, Math.sin(a) * rr);
        win.rotation.y = -a;
      }
    }
  } else {
    // market hall: the long front with its row of gables
    kit.box(g, d, 9, w, "#d9c089");
    const bays = 5;
    const bw = w / bays;
    for (let i = 0; i < bays; i++) {
      const z = -w / 2 + bw * (i + 0.5);
      const tall = 6.5 - Math.abs(i - (bays - 1) / 2) * 1.1;
      kit.gable(g, d, tall, bw * 0.96, "#8a4a38", 0, 9, z, "x");
      kit.gable(g, 1.2, tall + 1, bw, "#e7d3a4", front - 0.5, 9, z, "x");
      kit.box(g, 0.3, 4.6, bw * 0.55, "#3f3123", front + 0.15, 0.2, z);
      kit.box(g, 0.3, 2.4, bw * 0.3, "#3f3123", front + 0.15, 9.6, z);
    }
  }
  g.position.set(f.cx, 0, -f.cy);
  g.rotation.y = Math.atan2(f.uy, f.ux);
  return g;
}

/* ------------------------------------------------------------------------------------------------ labels */

type LabelStyle = "place" | "water" | "district";
interface Label {
  text: string;
  x: number;
  y: number;
  h: number;
  style: LabelStyle;
  /** which name stays when two would overlap on screen (higher wins) */
  priority: number;
}

/** Priorities: landmarks with a model, then water, bridges, districts, other named buildings. */
const PRIORITY = { landmark: 5, water: 4, bridge: 3, district: 2, named: 1 } as const;

function labelTexture(text: string, style: LabelStyle): THREE.CanvasTexture {
  const H = 72;
  const c = document.createElement("canvas");
  const font = style === "district" ? "700 40px 'Be Vietnam Pro', sans-serif" : style === "water" ? "italic 600 42px 'EB Garamond', serif" : "600 38px 'Be Vietnam Pro', sans-serif";
  const probe = c.getContext("2d")!;
  probe.font = font;
  const shown = style === "district" ? text.toUpperCase() : text;
  c.width = Math.ceil(probe.measureText(shown).width + (style === "district" ? shown.length * 6 : 0) + 44);
  c.height = H;
  const g = c.getContext("2d")!;
  g.font = font;
  g.textBaseline = "middle";
  g.textAlign = "center";
  if (style === "place") {
    g.fillStyle = "rgba(239,227,198,0.93)";
    g.beginPath();
    g.roundRect(3, 8, c.width - 6, H - 16, 12);
    g.fill();
    g.strokeStyle = "#b8923a";
    g.lineWidth = 3;
    g.stroke();
    g.fillStyle = "#1b1714";
  } else {
    if (style === "district") (g as CanvasRenderingContext2D & { letterSpacing: string }).letterSpacing = "6px";
    g.lineWidth = 7;
    g.lineJoin = "round";
    g.strokeStyle = style === "water" ? "rgba(10,30,50,0.75)" : "rgba(30,20,12,0.78)";
    g.strokeText(shown, c.width / 2, H / 2 + 2);
    g.fillStyle = style === "water" ? "#d5ecf7" : "#f3d998";
  }
  g.fillText(shown, c.width / 2, H / 2 + 2);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

/* ------------------------------------------------------------------------------------------------ the layer */

export class RealCityLayer {
  readonly group = new THREE.Group();
  private readonly kit = new Kit();
  private readonly landmarks: { building: number; model: THREE.Group }[] = [];
  private readonly labels: { sprite: THREE.Sprite; aspect: number; size: number; priority: number; wanted: boolean; label: Label }[] = [];
  private readonly view = new THREE.Vector3();
  private readonly labelGroup = new THREE.Group();
  private disposed = false;

  constructor(world: World) {
    const b = world.bundle;
    const [x0, y0, x1, y1] = b.extent_m;
    for (const m of pathLayers(b.paths ?? [])) this.group.add(m);
    for (const m of streetLayers(b.streets ?? [])) this.group.add(m);
    this.group.add(shoreLines(b.water, { x0, y0, x1, y1 }));
    for (const m of bridgeLayers(b.bridges ?? [])) this.group.add(m);
    const labels: Label[] = [];
    const named = new Set<string>();
    for (const bd of world.buildings) {
      const name = nfc(bd.name);
      const mark = LANDMARKS[name];
      if (mark) {
        const model = landmarkModel(this.kit, mark.kind, frameOf(bd.poly, mark.facing));
        this.landmarks.push({ building: bd.idx, model });
        this.group.add(model);
        const top = new THREE.Box3().setFromObject(model).max.y;
        labels.push({ text: mark.label, x: bd.cx, y: bd.cy, h: top + 14, style: "place", priority: PRIORITY.landmark });
      } else if (NAMED_ONLY[name] && !named.has(name)) {
        named.add(name);
        labels.push({ text: NAMED_ONLY[name]!, x: bd.cx, y: bd.cy, h: bd.height + 18, style: "place", priority: PRIORITY.named });
      }
    }
    labels.push(...this.placeLabels(world, labels));
    for (const l of labels) this.addLabel(l);
    this.group.add(this.labelGroup);
    // the web fonts may arrive after the first textures were drawn: draw them again once they are there
    void document.fonts?.ready.then(() => this.redraw());
  }

  /** A name from another layer (a planned metro station, say), decluttered together with the map's own names. */
  addPlaceLabel(text: string, x: number, y: number, h: number, priority: number): void {
    this.addLabel({ text, x, y, h, priority, style: "place" });
  }

  /** Lake, river, bridges and the two old districts, placed from the map data. */
  private placeLabels(world: World, existing: Label[]): Label[] {
    const out: Label[] = [];
    const b = world.bundle;
    const centre = (pts: Pt[]): Pt => [pts.reduce((n, p) => n + p[0], 0) / pts.length, pts.reduce((n, p) => n + p[1], 0) / pts.length];
    const lake = b.water.areas.find((a) => nfc(a.name) === "Hồ Hoàn Kiếm");
    if (lake) {
      const c = centre(lake.xy);
      out.push({ text: "Hồ Hoàn Kiếm", x: c[0], y: c[1] - 60, h: 8, style: "water", priority: PRIORITY.water });
    }
    if (b.water.areas.some((a) => a.kind === "river")) {
      const [, y0, x1, y1] = b.extent_m;
      out.push({ text: "Sông Hồng", x: x1 - 190, y: (y0 + y1) / 2 - 150, h: 8, style: "water", priority: PRIORITY.water });
    }
    for (const name of ["Cầu Long Biên", "Cầu Chương Dương"]) {
      const ways = (b.bridges ?? []).filter((x) => nfc(x.name) === name).map((x) => x.xy);
      if (!ways.length) continue;
      const axis = bridgeAxis(ways);
      const p = axis[Math.floor(axis.length * 0.45)]!;
      out.push({ text: name, x: p[0], y: p[1], h: 34, style: "place", priority: PRIORITY.bridge });
    }
    const marked = (n: string): boolean => existing.some((l) => l.text === n);
    if (marked("Chợ Đồng Xuân")) out.push({ text: "Phố cổ", x: -470, y: 190, h: 45, style: "district", priority: PRIORITY.district });
    if (marked("Nhà hát Lớn")) out.push({ text: "Khu phố Pháp", x: 40, y: -960, h: 45, style: "district", priority: PRIORITY.district });
    return out;
  }

  private addLabel(l: Label): void {
    const tex = labelTexture(l.text, l.style);
    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false, depthWrite: false, fog: false }));
    sprite.position.set(l.x, l.h, -l.y);
    sprite.renderOrder = 30;
    const img = tex.image as HTMLCanvasElement;
    this.labels.push({ sprite, aspect: img.width / img.height, size: l.style === "district" ? 1.25 : 1, priority: l.priority, wanted: true, label: l });
    this.labelGroup.add(sprite);
  }

  private redraw(): void {
    if (this.disposed) return;
    this.labels.forEach((e) => {
      const old = e.sprite.material.map;
      const tex = labelTexture(e.label.text, e.label.style);
      e.sprite.material.map = tex;
      const img = tex.image as HTMLCanvasElement;
      e.aspect = img.width / img.height;
      old?.dispose();
    });
  }

  /** Keep labels a constant size on screen, drop overlapping ones and hide models whose building has fallen. */
  update(camera: THREE.PerspectiveCamera, structures: Structures): void {
    for (const e of this.labels) {
      const h = THREE.MathUtils.clamp(camera.position.distanceTo(e.sprite.position) * 0.026, 5, 110) * e.size;
      e.sprite.scale.set(h * e.aspect, h, 1);
    }
    this.declutter(camera);
    for (const l of this.landmarks) l.model.visible = (structures.b[l.building]?.collapse ?? 0) <= 0.55;
  }

  /**
   * Greedy screen-space layout: names are placed by priority and one that would cover an already placed name fades out.  A name that is
   * already shown wins a tie, so names do not flicker while the camera turns.
   */
  private declutter(camera: THREE.PerspectiveCamera): void {
    camera.updateMatrixWorld();
    const tan = Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2);
    const placed: [number, number, number, number][] = [];
    const order = [...this.labels].sort((a, b) => b.priority - a.priority || Number(b.wanted) - Number(a.wanted));
    for (const e of order) {
      const depth = -this.view.copy(e.sprite.position).applyMatrix4(camera.matrixWorldInverse).z;
      if (depth <= 1) {
        e.wanted = false;
        continue;
      }
      // half sizes in normalised device units (the drawn plate is a little smaller than its texture)
      const hh = (e.sprite.scale.y * 0.4) / (depth * tan);
      const hw = (e.sprite.scale.x * 0.5) / (depth * tan * camera.aspect);
      this.view.copy(e.sprite.position).project(camera);
      const r: [number, number, number, number] = [this.view.x - hw, this.view.y - hh, this.view.x + hw, this.view.y + hh];
      e.wanted = !placed.some((q) => r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1]);
      if (e.wanted) placed.push(r);
    }
    for (const e of this.labels) {
      const m = e.sprite.material;
      m.opacity += ((e.wanted ? 1 : 0) - m.opacity) * 0.3;
      e.sprite.visible = m.opacity > 0.03;
    }
  }

  /** Analysis view: models turn to faint glass so the map on the ground can be read; names stay. */
  setGhost(on: boolean): void {
    this.group.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      const m = mesh.material as THREE.MeshLambertMaterial;
      const model = this.landmarks.some((l) => l.model === mesh.parent);
      if (!model) return;
      m.transparent = on;
      m.opacity = on ? 0.2 : 1;
      m.depthWrite = !on;
      mesh.castShadow = !on;
      m.needsUpdate = true;
    });
  }

  dispose(): void {
    this.disposed = true;
    this.group.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (o instanceof THREE.Sprite) {
        o.material.map?.dispose();
        o.material.dispose();
      } else if (mesh.isMesh && !this.landmarks.some((l) => l.model === mesh.parent)) {
        mesh.geometry.dispose();
        (mesh.material as THREE.Material).dispose();
      }
    });
    this.kit.dispose();
  }
}

export type { WBuilding };
