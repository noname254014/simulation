/**
 * Numerical tests of the browser flood solver (lib/hanoiLive/environment/flood.ts) on small synthetic grids.  `npx tsx tools/flood_numerics_test.ts`
 * Exits with code 1 if any check fails.
 *
 *   1-2  lake at rest (still water stays still), for any caller step size and pattern
 *   3    step(dt) covers exactly dt and rejects bad input
 *   4-6  volume conservation: wetting / drying, exchange with the river stage, point inflows
 *   7    analytic linear seiche: observed order of convergence
 *   8    agreement with the independently written Python reference solver (fixture from tools/make_flood_reference.py)
 *   9    pumping stations remove capacity [m3/s] x time, and only the water above 5 cm
 *
 * These are code verification checks.  They say nothing about how well the model represents real flooding in Hanoi (no validation data).
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { Flood } from "../src/lib/hanoiLive/environment/flood";
import { Grid, type Terrain } from "../src/lib/hanoiLive/environment/terrain";

let failures = 0;
function check(name: string, ok: boolean, detail: string): void {
  if (!ok) failures++;
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}: ${detail}`);
}

/** Closed rectangular basin of land cells (open, unpaved) with bed elevation z(x, y); no drains, no infiltration. */
function basin(nx: number, ny: number, dx: number, z: (x: number, y: number) => number, water: (i: number, j: number) => number = () => 0): { t: Terrain; f: Flood } {
  const grid = new Grid(0, 0, nx * dx, ny * dx, dx);
  const t: Terrain = { grid, z: new Float32Array(grid.n), phi: new Float32Array(grid.n).fill(1), paved: new Uint8Array(grid.n), water: new Uint8Array(grid.n), lakeSurface: 0, riverSurface: 0, bankCells: [], leveeX: 0 };
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) {
      t.z[grid.idx(i, j)] = z(grid.cx(i), grid.cy(j));
      t.water[grid.idx(i, j)] = water(i, j);
    }
  }
  const f = new Flood(t);
  f.drainMmH = 0;
  f.infiltrationMmH = 0;
  return { t, f };
}

const volume = (t: Terrain, f: Flood): number => f.h.reduce((s, h, k) => s + h * t.phi[k]! * t.grid.dx * t.grid.dx, 0);
const uneven = (x: number, y: number): number => 0.6 * Math.sin(x / 60) * Math.cos(y / 80);

// ------------------------------------------------------------------------------------------------ 1-2 lake at rest
/** Still water at level 3 m plus a 1 mm bump; returns the largest surface error after 600 s of the given caller steps. */
function restError(water: number, steps: () => number): number {
  const { t, f } = basin(30, 30, 20, uneven, () => water);
  for (let k = 0; k < t.grid.n; k++) f.h[k] = 3 - t.z[k]!;
  f.h[t.grid.idx(15, 15)]! += 0.001;
  for (let done = 0; done < 600 - 1e-9; ) {
    const dt = Math.min(steps(), 600 - done);
    f.step(dt, 0);
    done += dt;
  }
  let e = 0;
  for (let k = 0; k < t.grid.n; k++) e = Math.max(e, Math.abs(t.z[k]! + f.h[k]! - 3));
  return e;
}
const cycle = (seq: number[]): (() => number) => {
  let i = 0;
  return () => seq[i++ % seq.length]!;
};
const rnd = (lo: number, hi: number, seed: number): (() => number) => {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return lo + (hi - lo) * (s / 4294967296);
  };
};
for (const [kind, water] of [["land", 0], ["lake", 1]] as const) {
  const e = [0.5, 5, 7, 30, 100].map((dt) => restError(water, () => dt));
  check(`1 lake at rest, ${kind} cells, constant step`, Math.max(...e) < 2e-3, `dt = 0.5, 5, 7, 30, 100 s -> max |eta - eta0| = ${e.map((v) => v.toExponential(1)).join(", ")} m`);
}
{
  const cases: [string, () => number][] = [
    ["5/0.5", cycle([5, 0.5])], ["1.6,1.6,1.6,0.4", cycle([1.6, 1.6, 1.6, 0.4])], ["2.4x5,0.1", cycle([2.4, 2.4, 2.4, 2.4, 2.4, 0.1])],
    ["random 0.05-10 (a)", rnd(0.05, 10, 1)], ["random 0.05-10 (b)", rnd(0.05, 10, 2)], ["random 0.05-0.6", rnd(0.05, 0.6, 3)],
  ];
  const e = cases.map(([, s]) => restError(0, s));
  check("2 lake at rest, uneven caller steps", Math.max(...e) < 2e-3, cases.map(([n], i) => `${n}: ${e[i]!.toExponential(1)}`).join(", "));
}

{
  // perfectly still water (no bump) must stay still to round-off, also over one hour
  const { t, f } = basin(30, 30, 20, uneven);
  for (let k = 0; k < t.grid.n; k++) f.h[k] = 3 - t.z[k]!;
  for (let s = 0; s < 3600; s += 0.5) f.step(0.5, 0);
  let e = 0;
  for (let k = 0; k < t.grid.n; k++) e = Math.max(e, Math.abs(t.z[k]! + f.h[k]! - 3), Math.abs(f.qx[k]!), Math.abs(f.qy[k]!));
  check("1 perfectly still water stays still for 1 h", e < 1e-10, `max of |eta - eta0| (m) and |q| (m2/s) = ${e.toExponential(1)}`);
}

// ------------------------------------------------------------------------------------------------ 3 time is never skipped
{
  const { t, f } = basin(30, 30, 20, () => 0);
  f.h.fill(3);
  f.step(600, 36);
  const expected = (36 / 3.6e6) * 600 * t.grid.n * 400;
  check("3 step(600) applies the whole 600 s of rain", Math.abs(f.stats.rainVolM3 - expected) < 1e-9 * expected, `booked ${f.stats.rainVolM3.toFixed(3)} m3, expected ${expected.toFixed(3)} m3`);
  const throwsFor = [() => f.step(Number.NaN, 0), () => f.step(-1, 0), () => f.step(Infinity, 0), () => f.step(1, Number.NaN), () => f.step(1, -5)];
  const thrown = throwsFor.filter((g) => {
    try {
      g();
      return false;
    } catch (err) {
      return err instanceof RangeError;
    }
  }).length;
  check("3 invalid dt / rain are rejected", thrown === throwsFor.length, `${thrown}/${throwsFor.length} raised RangeError`);
}

// ------------------------------------------------------------------------------------------------ 4-6 conservation
{
  const { t, f } = basin(40, 30, 10, (x, y) => 0.4 * Math.sin(x / 25) * Math.cos(y / 30) + 0.004 * x);
  for (let j = 10; j < 20; j++) for (let i = 4; i < 14; i++) f.h[t.grid.idx(i, j)] = 1.5; // water released on dry uneven ground
  const v0 = volume(t, f);
  let hmin = 0;
  for (let k = 0; k < 1200; k++) {
    f.step(0.5, 0);
    if (k % 50 === 0) for (const h of f.h) hmin = Math.min(hmin, h);
  }
  const drift = Math.abs(volume(t, f) - v0) / v0;
  check("4 wetting and drying keep the volume", drift < 1e-10 && hmin >= 0, `relative drift ${drift.toExponential(1)}, min depth ${hmin}`);
}
for (const dt of [0.5, 100]) {
  // one river cell (1 m deep, held at stage 0) above a dry pit: every cubic metre in the pit must be booked as coming from the river
  const { t, f } = basin(5, 5, 20, () => -10, (i, j) => (i === 2 && j === 2 ? 2 : 0));
  t.z[t.grid.idx(2, 2)] = -1;
  f.h[t.grid.idx(2, 2)] = 1;
  for (let s = 0; s < 200; s += dt) f.step(dt, 0);
  f.refreshStats();
  const got = f.stats.volumeM3;
  const booked = -f.stats.riverSinkM3;
  check(`5 river exchange is booked exactly, step(${dt})`, Math.abs(got - booked) < 1e-9 * got, `pit ${got.toFixed(1)} m3, booked from river ${booked.toFixed(1)} m3`);
}
{
  const { t, f } = basin(5, 5, 20, () => 0);
  f.sources.push({ cell: t.grid.idx(2, 2), q: 2 });
  for (let s = 0; s < 100; s += 0.5) f.step(0.5, 0);
  const err = f.massError();
  check("6 point inflow appears in the mass balance", err < 1e-9, `standing ${f.standingVolume().toFixed(3)} m3 of 200 m3, massError ${err.toExponential(1)}`);
}

// ------------------------------------------------------------------------------------------------ 7 analytic seiche
{
  // closed flat basin, first mode: eta = A cos(pi x / L) cos(w t), w = c pi / L, c = sqrt(g H) (linear shallow water)
  const L = 400;
  const H = 2;
  const A = 1e-6; // tiny: friction and the non-linear terms are negligible (double precision resolves it)
  const T = 67; // an arbitrary instant, about 3/8 of the period
  const c = Math.sqrt(9.81 * H);
  const k = Math.PI / L;
  const errors: number[] = [];
  for (const dx of [20, 10, 5]) {
    const { t, f } = basin(L / dx, 3, dx, () => 0);
    const n = Math.ceil(T / Math.min(0.4, (0.25 * dx) / c)); // below the solver's sub-step cap, so each call is one sub-step
    const tau = T / n;
    for (let j = 0; j < 3; j++) {
      for (let i = 0; i < L / dx; i++) {
        f.h[t.grid.idx(i, j)] = H + A * Math.cos(k * t.grid.cx(i));
        // face discharge half a step before t = 0 (the scheme staggers q and h in time)
        if (i < L / dx - 1) f.qx[t.grid.idx(i, j)] = -((A * c * k) / k) * Math.sin(k * (i + 1) * dx) * Math.sin((c * k * tau) / 2);
      }
    }
    for (let s = 0; s < n; s++) f.step(tau, 0);
    let sum = 0;
    for (let i = 0; i < L / dx; i++) sum += (f.h[t.grid.idx(i, 1)]! - H - A * Math.cos(k * t.grid.cx(i)) * Math.cos(c * k * T)) ** 2;
    errors.push(Math.sqrt(sum / (L / dx)) / A);
  }
  const order = [Math.log2(errors[0]! / errors[1]!), Math.log2(errors[1]! / errors[2]!)];
  check("7 analytic seiche converges at second order", order.every((p) => p > 1.8) && errors[2]! < 1e-3, `relative L2 error ${errors.map((e) => e.toExponential(2)).join(" -> ")} at dx = 20, 10, 5 m; observed order ${order.map((p) => p.toFixed(2)).join(", ")}`);
}

// ------------------------------------------------------------------------------------------------ 8 independent reference solver
{
  const ref = JSON.parse(readFileSync(resolve(import.meta.dirname, "fixtures/flood_reference_python.json"), "utf8")) as {
    nx: number; ny: number; dx_m: number; t_end_s: number; manning_n: number; bed_m: number[]; initial_depth_m: number[]; depth_m: number[];
  };
  const { t, f } = basin(ref.nx, ref.ny, ref.dx_m, () => 0);
  if (ref.manning_n !== 0.06) throw new Error("fixture must use the unpaved-land roughness of the TypeScript solver");
  ref.bed_m.forEach((z, k) => (t.z[k] = z));
  ref.initial_depth_m.forEach((h, k) => (f.h[k] = h));
  const v0 = volume(t, f);
  for (let s = 0; s < ref.t_end_s - 1e-9; s += 0.5) f.step(0.5, 0);
  let sq = 0;
  let worst = 0;
  for (let k = 0; k < t.grid.n; k++) {
    const d = f.h[k]! - ref.depth_m[k]!;
    sq += d * d;
    worst = Math.max(worst, Math.abs(d));
  }
  const rmse = Math.sqrt(sq / t.grid.n);
  const maxRef = Math.max(...ref.depth_m);
  check("8 agrees with the Python reference solver", rmse < 0.002 && worst < 0.01, `mound on still water over uneven ground, ${ref.t_end_s} s: RMSE ${(rmse * 1000).toFixed(2)} mm, max ${(worst * 1000).toFixed(1)} mm (peak depth ${maxRef.toFixed(2)} m), volume drift ${(Math.abs(volume(t, f) - v0) / v0).toExponential(1)}`);
}

// ------------------------------------------------------------------------------------------------ 9 pumping stations
{
  const pumped = (depth: number, q: number, seconds: number): { removed: number; counted: number; min: number } => {
    const { t, f } = basin(10, 10, 20, () => 0);
    f.h.fill(depth);
    f.pumpQ = q;
    const v0 = volume(t, f);
    f.step(seconds, 0);
    return { removed: v0 - volume(t, f), counted: f.stats.drainedVolM3, min: Math.min(...f.h) };
  };
  const deep = pumped(1, 5, 100); // 38 000 m3 stand above 5 cm, the pumps move 5 m3/s for 100 s
  check("9 pumps move capacity x time", Math.abs(deep.removed - 500) < 1e-6 && Math.abs(deep.counted - 500) < 1e-6, `removed ${deep.removed.toFixed(6)} m3, counted ${deep.counted.toFixed(6)} m3, expected 500`);
  const shallow = pumped(0.07, 20, 100); // only 800 m3 stand above 5 cm
  check("9 pumps leave the last 5 cm", Math.abs(shallow.removed - 800) < 1e-6 && Math.abs(shallow.min - 0.05) < 1e-12, `removed ${shallow.removed.toFixed(6)} m3, lowest depth ${shallow.min.toFixed(6)} m`);
}

console.log(failures === 0 ? "all flood numerics checks passed" : `${failures} check(s) FAILED`);
process.exit(failures === 0 ? 0 : 1);
