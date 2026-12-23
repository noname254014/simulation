/** Damage-vs-wind sweep (calibration aid, label U): constant mean wind for 25 min, no rain.  `npx tsx tools/wind_sweep.ts [speeds...]` */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { CityBundle } from "../src/lib/hanoiCity/types";
import { LiveEngine } from "../src/lib/hanoiLive/engine";
import { ScenarioRunner, makeScenario } from "../src/lib/hanoiLive/events";
import { DEFAULT_PARAMS, cloneParams } from "../src/lib/hanoiLive/params";

const bundle = JSON.parse(readFileSync(resolve(import.meta.dirname, "../public/city/city.json"), "utf8")) as CityBundle;
const speeds = process.argv.slice(2).map(Number);
console.log("wind  gustPeak  trees%  lamps%  billboards  DS2+%  DS3+%  collapsed  windows%  roofs%");
for (const v of speeds.length ? speeds : [14, 18, 22, 26, 30]) {
  const p = cloneParams(DEFAULT_PARAMS);
  p.population.count = 300;
  const e = new LiveEngine(bundle, p);
  const r = new ScenarioRunner(e);
  r.start(makeScenario("w", "w", "", 1800, [{ type: "wind", t0: 0, t1: 1500, speedMps: v }]).def);
  for (let t = 0; t < 1800; t += 0.5) {
    r.step(0.5);
    e.step(0.5);
  }
  const s = e.environment.snapshot();
  const nT = Math.max(1, e.environment.vegetation.trees.length);
  const nB = s.buildings.ds.reduce((a, b) => a + b, 0);
  const ds2 = s.buildings.ds[2]! + s.buildings.ds[3]! + s.buildings.ds[4]!;
  const ds3 = s.buildings.ds[3]! + s.buildings.ds[4]!;
  console.log(`${String(v).padStart(4)}  ${s.gustPeak.toFixed(1).padStart(8)}  ${((100 * (s.trees.fallen + s.trees.cleared)) / nT).toFixed(1).padStart(6)}  ${((100 * s.furniture.lampsDown) / Math.max(1, s.furniture.total)).toFixed(1).padStart(6)}  ${String(s.furniture.billboardsDown).padStart(10)}  ${((100 * ds2) / nB).toFixed(1).padStart(5)}  ${((100 * ds3) / nB).toFixed(1).padStart(5)}  ${String(s.buildings.collapsed).padStart(9)}  ${(s.buildings.windowsBroken * 100).toFixed(1).padStart(8)}  ${(s.buildings.roofLost * 100).toFixed(1).padStart(6)}`);
}
process.exit(0);
