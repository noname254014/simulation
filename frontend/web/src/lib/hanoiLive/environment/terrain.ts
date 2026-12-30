/**
 * Terrain and land cover of the living city on a regular grid (default 20 m cells), shared by the flood solver, the surface model and the
 * debris physics.  There is no real DEM, so every elevation here is ASSUMED (label U):
 *   synthetic city  - plane falling towards the river (east) + levee at the bank + central lake basin + seeded depressions + noise,
 *   OSM city        - FLAT ground (the data gives no elevation, and random bumps would put puddles where nothing is known), a dike along
 *                     the real dike streets (Yên Phụ, Trần Nhật Duật, Trần Quang Khải, Trần Khánh Dư), a lower floodplain between the dike
 *                     and the river, lakes and islands from the map.  The ensemble samples the unknown relief itself (see ensemble/).
 * So flood patterns of the OSM city follow building cover, drainage and the dike; they do not identify which real streets are low.
 * Land cover rasterised from the world: `phi` (building-free fraction, integral porosity of Sanders et al. 2008, Adv. Water Resour. 31),
 * `paved` (road carriageway + pavement), `water` (lake / river cells).  When a real DEM becomes available only `buildTerrain()` changes.
 */
import { isOsmBundle, type WaterArea } from "../../hanoiCity/types";
import { Rng } from "../rng";
import type { World } from "../world";

export const CELL = 20;

export class Grid {
  readonly nx: number;
  readonly ny: number;
  readonly x0: number;
  readonly y0: number;
  readonly dx: number;
  constructor(x0: number, y0: number, x1: number, y1: number, dx = CELL) {
    this.dx = dx;
    this.x0 = x0;
    this.y0 = y0;
    this.nx = Math.ceil((x1 - x0) / dx);
    this.ny = Math.ceil((y1 - y0) / dx);
  }
  get n(): number {
    return this.nx * this.ny;
  }
  idx(i: number, j: number): number {
    return j * this.nx + i;
  }
  cx(i: number): number {
    return this.x0 + (i + 0.5) * this.dx;
  }
  cy(j: number): number {
    return this.y0 + (j + 0.5) * this.dx;
  }
  /** Cell index containing (x, y), or -1 outside the grid. */
  cellOf(x: number, y: number): number {
    const i = Math.floor((x - this.x0) / this.dx);
    const j = Math.floor((y - this.y0) / this.dx);
    return i < 0 || j < 0 || i >= this.nx || j >= this.ny ? -1 : j * this.nx + i;
  }
}

export interface Terrain {
  grid: Grid;
  z: Float32Array; // ground elevation (m a.s.l., label U)
  phi: Float32Array; // open (building-free) area fraction, [0.08, 1]
  paved: Uint8Array;
  water: Uint8Array; // 1 lake, 2 river
  /** surface of the permanently wet cells (m) used for the initial / Dirichlet water level */
  lakeSurface: number;
  riverSurface: number;
  bankCells: number[]; // cells receiving river-overflow inflow
  leveeX: number;
  /** Set when the ground is flat because no elevation data exists: the cells (land, not the dike) whose relief the ensemble samples. */
  freeRelief?: Uint8Array;
}

/** Streets that run along the Red River dike of central Hanoi. */
export const DIKE_STREETS = /Yên Phụ|Trần Nhật Duật|Trần Quang Khải|Trần Khánh Dư/;
/** Assumed heights of the OSM terrain [m] (label U). */
export const OSM_LEVELS = { city: 5.0, floodplain: 4.2, dikeRise: 2.5, lakeSurface: 4.3, lakeDepth: 1.5, riverSurface: 2.4, riverBed: -1.0 } as const;

const RIVER_NAME = /sông|river/i;
export const isRiver = (a: WaterArea): boolean => (a.kind ? a.kind === "river" : RIVER_NAME.test(a.name));

function valueNoise(rng: Rng, nx: number, ny: number, scaleCells: number): (i: number, j: number) => number {
  const gw = Math.ceil(nx / scaleCells) + 2;
  const gh = Math.ceil(ny / scaleCells) + 2;
  const lat = new Float32Array(gw * gh);
  for (let k = 0; k < lat.length; k++) lat[k] = rng.range(-1, 1);
  return (i, j) => {
    const u = i / scaleCells;
    const v = j / scaleCells;
    const a = Math.floor(u);
    const b = Math.floor(v);
    const fu = u - a;
    const fv = v - b;
    const su = fu * fu * (3 - 2 * fu);
    const sv = fv * fv * (3 - 2 * fv);
    const g = (p: number, q: number): number => lat[q * gw + p]!;
    return (g(a, b) * (1 - su) + g(a + 1, b) * su) * (1 - sv) + (g(a, b + 1) * (1 - su) + g(a + 1, b + 1) * su) * sv;
  };
}

function inPoly(poly: [number, number][], x: number, y: number): boolean {
  let c = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const a = poly[i]!;
    const b = poly[j]!;
    if (a[1] > y !== b[1] > y && x < ((b[0] - a[0]) * (y - a[1])) / (b[1] - a[1]) + a[0]) c = !c;
  }
  return c;
}

/** Grid index ranges covered by the bounding box of a polygon. */
function cellRange(grid: Grid, poly: [number, number][]): [number, number, number, number] {
  let x0 = Infinity;
  let y0 = Infinity;
  let x1 = -Infinity;
  let y1 = -Infinity;
  for (const [x, y] of poly) {
    x0 = Math.min(x0, x);
    y0 = Math.min(y0, y);
    x1 = Math.max(x1, x);
    y1 = Math.max(y1, y);
  }
  return [
    Math.max(0, Math.floor((x0 - grid.x0) / grid.dx)),
    Math.min(grid.nx - 1, Math.floor((x1 - grid.x0) / grid.dx)),
    Math.max(0, Math.floor((y0 - grid.y0) / grid.dx)),
    Math.min(grid.ny - 1, Math.floor((y1 - grid.y0) / grid.dx)),
  ];
}

/** Mark lake (1) / river (2) cells; a cell whose centre falls on an island stays land. */
function rasterWater(world: World, grid: Grid, water: Uint8Array, z: Float32Array, lakeBed: number, riverBed: number): void {
  for (const a of world.bundle.water.areas) {
    const river = isRiver(a);
    const [i0, i1, j0, j1] = cellRange(grid, a.xy);
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const x = grid.cx(i);
        const y = grid.cy(j);
        if (!inPoly(a.xy, x, y) || a.holes?.some((h) => inPoly(h, x, y))) continue;
        const k = grid.idx(i, j);
        water[k] = river ? 2 : 1;
        z[k] = river ? riverBed : lakeBed;
      }
    }
  }
}

/** Road cells from the mapped streets (OSM) or from the graph links, and porosity from the building footprints. */
function rasterCity(world: World, grid: Grid, paved: Uint8Array, phi: Float32Array): void {
  const mark = (ax: number, ay: number, bx: number, by: number): void => {
    const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, by - ay) / 6));
    for (let k = 0; k <= n; k++) {
      const c = grid.cellOf(ax + ((bx - ax) * k) / n, ay + ((by - ay) * k) / n);
      if (c >= 0) paved[c] = 1;
    }
  };
  const streets = world.bundle.streets;
  if (streets) {
    for (const s of streets) for (let i = 1; i < s.xy.length; i++) mark(...s.xy[i - 1]!, ...s.xy[i]!);
  } else {
    const p = { x: 0, y: 0, dx: 0, dy: 0 };
    for (const l of world.links) {
      for (let s = 0; s <= l.len; s += 6) {
        l.poly.at(s, p);
        const c = grid.cellOf(p.x, p.y);
        if (c >= 0) paved[c] = 1;
      }
    }
  }
  const cover = new Float32Array(grid.n);
  for (const b of world.buildings) {
    const [i0, i1, j0, j1] = cellRange(grid, b.poly);
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        let inside = 0;
        for (let sy = 0; sy < 4; sy++) for (let sx = 0; sx < 4; sx++) if (inPoly(b.poly, grid.x0 + (i + (sx + 0.5) / 4) * grid.dx, grid.y0 + (j + (sy + 0.5) / 4) * grid.dx)) inside++;
        cover[grid.idx(i, j)]! += inside / 16;
      }
    }
  }
  for (let k = 0; k < grid.n; k++) phi[k] = Math.max(0.08, 1 - Math.min(0.92, cover[k]!));
}

export function buildTerrain(world: World, rng: Rng): Terrain {
  return isOsmBundle(world.bundle) ? buildOsmTerrain(world) : buildSyntheticTerrain(world, rng);
}

function buildSyntheticTerrain(world: World, rng: Rng): Terrain {
  const r = rng.fork("terrain");
  const [ex0, ey0, ex1, ey1] = world.extent;
  let rx0 = Infinity;
  let rx1 = -Infinity;
  for (const a of world.bundle.water.areas) {
    if (!isRiver(a)) continue;
    for (const [x] of a.xy) {
      rx0 = Math.min(rx0, x);
      rx1 = Math.max(rx1, x);
    }
  }
  const hasRiver = Number.isFinite(rx0);
  const grid = new Grid(ex0 - 40, ey0 - 25, hasRiver ? rx1 + 40 : ex1 + 40, ey1 + 25);
  const n = grid.n;
  const z = new Float32Array(n);
  const phi = new Float32Array(n).fill(1);
  const paved = new Uint8Array(n);
  const water = new Uint8Array(n);
  const noiseA = valueNoise(r, grid.nx, grid.ny, 9);
  const noiseB = valueNoise(r, grid.nx, grid.ny, 3);
  const basins = Array.from({ length: 7 }, () => ({ x: r.range(ex0 + 150, ex1 - 150), y: r.range(ey0 + 100, ey1 - 100), rad: r.range(60, 150), d: r.range(0.35, 1.0) }));
  const xFar = hasRiver ? rx0 - 40 : ex1;
  const leveeX = hasRiver ? rx0 - 10 : ex1 + 20;
  const lakeSurface = 3.2;
  const riverSurface = 2.4;
  for (let j = 0; j < grid.ny; j++) {
    for (let i = 0; i < grid.nx; i++) {
      const x = grid.cx(i);
      const y = grid.cy(j);
      const t = Math.min(1, Math.max(0, (x - (ex0 - 40)) / (xFar - (ex0 - 40))));
      let h = 7.0 - 3.6 * (t * t * (3 - 2 * t)) + 0.5 * Math.sin((y - ey0) / 700); // plane falling towards the river
      h += 0.55 * noiseA(i, j) + 0.18 * noiseB(i, j);
      for (const b of basins) h -= b.d * Math.exp(-(((x - b.x) ** 2 + (y - b.y) ** 2) / (2 * (b.rad / 1.6) ** 2)));
      h += 3.0 * Math.exp(-(((x - leveeX) / 22) ** 2)); // levee
      z[grid.idx(i, j)] = h;
    }
  }
  rasterWater(world, grid, water, z, lakeSurface - 2.6, -1.0);
  rasterCity(world, grid, paved, phi);
  // river-bank inflow band: the two columns of cells just west of the river (x < river edge)
  const bankCells: number[] = [];
  if (hasRiver) {
    const i = Math.floor((rx0 - 60 - grid.x0) / CELL);
    for (let j = 1; j < grid.ny - 1; j++) for (const ii of [i, i + 1]) if (water[grid.idx(ii, j)] === 0) bankCells.push(grid.idx(ii, j));
  }
  return { grid, z, phi, paved, water, lakeSurface, riverSurface, bankCells, leveeX };
}

/** Segments of the dike streets. */
function dikeSegments(world: World): [number, number, number, number][] {
  const out: [number, number, number, number][] = [];
  const lines = world.bundle.streets ?? world.links.map((l) => ({ name: l.name, xy: l.poly.pts }));
  for (const s of lines) {
    if (!DIKE_STREETS.test(s.name.normalize("NFC"))) continue;
    for (let i = 1; i < s.xy.length; i++) out.push([s.xy[i - 1]![0], s.xy[i - 1]![1], s.xy[i]![0], s.xy[i]![1]]);
  }
  return out;
}

/** For every grid row, the outermost (eastern) x of the dike; rows without a crossing copy the nearest row that has one. */
function dikeByRow(grid: Grid, segs: [number, number, number, number][]): Float64Array | null {
  if (!segs.length) return null;
  const xs = new Float64Array(grid.ny).fill(NaN);
  for (let j = 0; j < grid.ny; j++) {
    const y = grid.cy(j);
    for (const [ax, ay, bx, by] of segs) {
      if (ay === by || (ay > y && by > y) || (ay < y && by < y)) continue;
      const x = ax + ((y - ay) * (bx - ax)) / (by - ay);
      if (!(x <= xs[j]!)) xs[j] = x; // keeps the first value over NaN, then the maximum
    }
  }
  if (xs.every((v) => Number.isNaN(v))) return null;
  for (let j = 0; j < grid.ny; j++) {
    for (let d = 1; Number.isNaN(xs[j]!); d++) {
      const below = xs[j - d];
      const above = xs[j + d];
      if (below !== undefined && !Number.isNaN(below)) xs[j] = below;
      else if (above !== undefined && !Number.isNaN(above)) xs[j] = above;
    }
  }
  return xs;
}

/** One unbroken (4-connected) wall along the outermost dike crossing of every row, so parallel carriageways cannot trap water between them. */
function dikeCells(grid: Grid, dikeX: Float64Array | null): number[] {
  if (!dikeX) return [];
  const out: number[] = [];
  let prev = -1;
  for (let j = 0; j < grid.ny; j++) {
    const i = Math.min(grid.nx - 1, Math.max(0, Math.floor((dikeX[j]! - grid.x0) / grid.dx)));
    const from = prev < 0 ? i : prev;
    for (let k = Math.min(from, i); k <= Math.max(from, i); k++) out.push(grid.idx(k, j));
    prev = i;
  }
  return out;
}

function buildOsmTerrain(world: World): Terrain {
  const [ex0, ey0, ex1, ey1] = world.extent;
  const grid = new Grid(ex0, ey0, ex1, ey1);
  const n = grid.n;
  const z = new Float32Array(n);
  const phi = new Float32Array(n).fill(1);
  const paved = new Uint8Array(n);
  const water = new Uint8Array(n);
  const L = OSM_LEVELS;
  const dikeX = dikeByRow(grid, dikeSegments(world));
  for (let j = 0; j < grid.ny; j++) {
    for (let i = 0; i < grid.nx; i++) z[grid.idx(i, j)] = dikeX !== null && grid.cx(i) > dikeX[j]! ? L.floodplain : L.city;
  }
  for (const c of dikeCells(grid, dikeX)) z[c] = L.city + L.dikeRise;
  rasterWater(world, grid, water, z, L.lakeSurface - L.lakeDepth, L.riverBed);
  rasterCity(world, grid, paved, phi);
  const bankCells = floodplainBank(grid, water, dikeX);
  const mid = dikeX ? [...dikeX].sort((a, b) => a - b)[Math.floor(grid.ny / 2)]! : ex1;
  const freeRelief = Uint8Array.from(water, (w) => (w ? 0 : 1));
  for (const c of dikeCells(grid, dikeX)) freeRelief[c] = 0;
  return { grid, z, phi, paved, water, lakeSurface: L.lakeSurface, riverSurface: L.riverSurface, bankCells, leveeX: mid, freeRelief };
}

/**
 * The flat ground with one random relief: amplitude `ampM` (m), bumps of about 160 m and 60 m.  Water and the dike keep their height.
 * This is how the ensemble carries the missing elevation data: each member gets another relief, so a puddle that exists only because of
 * one random bump does not show up as likely.
 */
export function withRelief(t: Terrain, ampM: number, seed: number): Float32Array {
  const rng = new Rng(seed).fork("relief");
  const { nx, ny } = t.grid;
  const coarse = valueNoise(rng.fork("coarse"), nx, ny, 8);
  const fine = valueNoise(rng.fork("fine"), nx, ny, 3);
  const z = Float32Array.from(t.z);
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) {
      const k = j * nx + i;
      if (t.freeRelief?.[k]) z[k] = z[k]! + ampM * (0.75 * coarse(i, j) + 0.25 * fine(i, j));
    }
  }
  return z;
}

/** River-overflow inflow: floodplain cells two to three cells away from the river (outside the dike). */
function floodplainBank(grid: Grid, water: Uint8Array, dikeX: Float64Array | null): number[] {
  const dist = new Int8Array(grid.n).fill(-1);
  let front: number[] = [];
  for (let c = 0; c < grid.n; c++) {
    if (water[c] === 2) {
      dist[c] = 0;
      front.push(c);
    }
  }
  for (let d = 1; d <= 3; d++) {
    const next: number[] = [];
    for (const c of front) {
      const i = c % grid.nx;
      const j = (c / grid.nx) | 0;
      for (const [a, b] of [[i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]] as const) {
        if (a < 0 || b < 0 || a >= grid.nx || b >= grid.ny) continue;
        const k = grid.idx(a, b);
        if (dist[k] !== -1 || water[k]) continue;
        dist[k] = d;
        next.push(k);
      }
    }
    front = next;
  }
  const out: number[] = [];
  for (let c = 0; c < grid.n; c++) {
    if (dist[c]! < 2) continue;
    if (dikeX !== null && grid.cx(c % grid.nx) <= dikeX[(c / grid.nx) | 0]!) continue;
    out.push(c);
  }
  return out;
}
