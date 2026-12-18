/**
 * Terrain and land cover of the living city on a regular grid (default 20 m cells), shared by the flood solver, the surface model and the
 * debris physics.  The elevation model is SYNTHETIC (label U): the synthetic city has no real DEM, so a plausible floodplain is generated:
 *   z(x, y) = plane falling towards the river (east) + a levee at the river bank + a central lake basin + seeded depressions + smooth noise.
 * Land cover rasterised from the world: `phi` (building-free fraction, integral porosity of Sanders et al. 2008, Adv. Water Resour. 31),
 * `paved` (road carriageway + pavement), `water` (lake / river cells).  When a real DEM becomes available only `buildTerrain()` changes.
 */
import type { Rng } from "../rng";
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
}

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

export function buildTerrain(world: World, rng: Rng): Terrain {
  const r = rng.fork("terrain");
  const [ex0, ey0, ex1, ey1] = world.extent;
  let rx0 = Infinity;
  let rx1 = -Infinity;
  for (const a of world.bundle.water.areas) {
    if (!/sông|river/i.test(a.name)) continue;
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
  // water bodies
  for (const a of world.bundle.water.areas) {
    const isRiver = /sông|river/i.test(a.name);
    for (let j = 0; j < grid.ny; j++) {
      for (let i = 0; i < grid.nx; i++) {
        if (!inPoly(a.xy, grid.cx(i), grid.cy(j))) continue;
        const k = grid.idx(i, j);
        water[k] = isRiver ? 2 : 1;
        z[k] = isRiver ? -1.0 : lakeSurface - 2.6;
      }
    }
  }
  // roads (paved) and buildings (porosity)
  const p = { x: 0, y: 0, dx: 0, dy: 0 };
  for (const l of world.links) {
    for (let s = 0; s <= l.len; s += 6) {
      l.poly.at(s, p);
      const c = grid.cellOf(p.x, p.y);
      if (c >= 0) paved[c] = 1;
    }
  }
  const cover = new Float32Array(n);
  for (const b of world.buildings) {
    let x0 = Infinity;
    let y0 = Infinity;
    let x1 = -Infinity;
    let y1 = -Infinity;
    for (const [x, y] of b.poly) {
      x0 = Math.min(x0, x);
      y0 = Math.min(y0, y);
      x1 = Math.max(x1, x);
      y1 = Math.max(y1, y);
    }
    const i0 = Math.max(0, Math.floor((x0 - grid.x0) / CELL));
    const i1 = Math.min(grid.nx - 1, Math.floor((x1 - grid.x0) / CELL));
    const j0 = Math.max(0, Math.floor((y0 - grid.y0) / CELL));
    const j1 = Math.min(grid.ny - 1, Math.floor((y1 - grid.y0) / CELL));
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        let inside = 0;
        for (let sy = 0; sy < 4; sy++) for (let sx = 0; sx < 4; sx++) if (inPoly(b.poly, grid.x0 + (i + (sx + 0.5) / 4) * CELL, grid.y0 + (j + (sy + 0.5) / 4) * CELL)) inside++;
        cover[grid.idx(i, j)]! += inside / 16;
      }
    }
  }
  for (let k = 0; k < n; k++) phi[k] = Math.max(0.08, 1 - Math.min(0.92, cover[k]!));
  // river-bank inflow band: the two columns of cells just west of the river (x < river edge)
  const bankCells: number[] = [];
  if (hasRiver) {
    const i = Math.floor((rx0 - 60 - grid.x0) / CELL);
    for (let j = 1; j < grid.ny - 1; j++) for (const ii of [i, i + 1]) if (water[grid.idx(ii, j)] === 0) bankCells.push(grid.idx(ii, j));
  }
  return { grid, z, phi, paved, water, lakeSurface, riverSurface, bankCells, leveeX };
}
