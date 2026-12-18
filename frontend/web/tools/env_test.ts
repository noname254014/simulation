/** Headless test of terrain + flood: mass balance, monotone response to rain, river overflow, no NaN.  `npx tsx tools/env_test.ts` */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { CityBundle } from "../src/lib/hanoiCity/types";
import { Flood } from "../src/lib/hanoiLive/environment/flood";
import { buildTerrain } from "../src/lib/hanoiLive/environment/terrain";
import { Rng } from "../src/lib/hanoiLive/rng";
import { World } from "../src/lib/hanoiLive/world";

const bundle = JSON.parse(readFileSync(resolve(import.meta.dirname, "../public/city/city.json"), "utf8")) as CityBundle;
const world = new World(bundle);
const terrain = buildTerrain(world, new Rng(1));
const g = terrain.grid;
console.log(`grid ${g.nx}x${g.ny} cells (${(g.n / 1000).toFixed(1)}k), z range ${Math.min(...terrain.z).toFixed(2)}..${Math.max(...terrain.z).toFixed(2)} m, bank cells ${terrain.bankCells.length}`);
let paved = 0;
let lowPhi = 0;
for (let k = 0; k < g.n; k++) {
  paved += terrain.paved[k]!;
  if (terrain.phi[k]! < 0.5) lowPhi++;
}
console.log(`paved cells ${paved}, cells with >50% building cover ${lowPhi}`);

function run(label: string, rain: (t: number) => number, q: (t: number) => number, seconds: number): Flood {
  const f = new Flood(terrain);
  const t0 = performance.now();
  for (let t = 0; t < seconds; t += 0.5) {
    f.overflowQ = q(t);
    f.step(0.5, rain(t));
    if (t % 600 === 0 && t > 0) {
      f.refreshStats();
      const s = f.stats;
      console.log(`  [${label}] t=${t}s vol=${s.volumeM3.toFixed(0)} m3 max=${s.maxDepth.toFixed(2)} m meanWet=${s.meanDepthWet.toFixed(2)} inund=${s.inundatedKm2.toFixed(3)} km2 massErr=${f.massError().toExponential(1)}`);
    }
  }
  for (let k = 0; k < g.n; k++) if (!Number.isFinite(f.h[k]!) || f.h[k]! < 0) throw new Error(`bad depth at ${k}`);
  console.log(`  [${label}] done in ${(performance.now() - t0).toFixed(0)} ms (${((performance.now() - t0) / (seconds * 2)).toFixed(2)} ms/step)`);
  return f;
}

console.log("1) rain 100 mm/h for 30 min then drain 30 min");
const a = run("rain100", (t) => (t < 1800 ? 100 : 0), () => 0, 7200);
console.log("2) rain 50 mm/h for 30 min");
const b = run("rain50", (t) => (t < 1800 ? 50 : 0), () => 0, 3600);
console.log(`monotone: max depth 100 mm/h (${a.stats.maxDepth.toFixed(2)}) >= 50 mm/h (${b.stats.maxDepth.toFixed(2)}): ${a.stats.maxDepth >= b.stats.maxDepth}`);
console.log("3) river overflow Q=400 m3/s for 1 h (no rain)");
const c = run("river400", () => 0, (t) => (t < 3600 ? 400 : 0), 5400);
console.log("4) dry control (no sources): volume must stay 0");
const d = run("dry", () => 0, () => 0, 600);
console.log(`dry volume ${d.stats.volumeM3.toFixed(3)} m3`);
// coarse ASCII depth map of the river scenario
const rows: string[] = [];
for (let j = g.ny - 1; j >= 0; j -= 3) {
  let r = "";
  for (let i = 0; i < g.nx; i += 3) {
    const k = g.idx(i, j);
    const hh = c.h[k]!;
    r += terrain.water[k] === 2 ? "~" : terrain.water[k] === 1 ? "o" : hh > 1 ? "#" : hh > 0.5 ? "X" : hh > 0.2 ? "x" : hh > 0.05 ? "." : " ";
  }
  rows.push(r);
}
console.log(rows.join("\n"));
void b;
