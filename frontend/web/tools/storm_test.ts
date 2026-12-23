/** Headless storm test: calm city -> typhoon + river overflow -> aftermath.  Prints before / after environment KPIs.  `npx tsx tools/storm_test.ts [seed]` */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { CityBundle } from "../src/lib/hanoiCity/types";
import { LiveEngine } from "../src/lib/hanoiLive/engine";
import { DEFAULT_PARAMS, cloneParams } from "../src/lib/hanoiLive/params";

const params = cloneParams(DEFAULT_PARAMS);
if (process.argv[2]) params.seed = Number(process.argv[2]);
const bundle = JSON.parse(readFileSync(resolve(import.meta.dirname, "../public/city/city.json"), "utf8")) as CityBundle;
const e = new LiveEngine(bundle, params);
const dt = 0.5;
const run = (sec: number): void => {
  for (let k = 0; k < sec / dt; k++) e.step(dt);
};
const show = (label: string): void => {
  const s = e.environment.snapshot();
  const q = e.kpi();
  console.log(`--- ${label} (t=${(e.t / 60).toFixed(0)} min)`);
  console.log(`  weather: rain ${s.rainMmH.toFixed(0)} mm/h (cum ${s.cumRainMm.toFixed(0)} mm), wind ${s.windMps.toFixed(0)} m/s (peak ${s.gustPeak.toFixed(0)})`);
  console.log(`  flood: max ${s.flood.maxDepth.toFixed(2)} m, inundated ${s.flood.inundatedKm2.toFixed(2)} km2, passable roads ${(100 * s.flood.passableFraction).toFixed(0)} %, drain clog ${(100 * s.flood.drainClog).toFixed(1)} %`);
  console.log(`  buildings DS0-4: ${s.buildings.ds.join("/")} | windows broken ${(100 * s.buildings.windowsBroken).toFixed(1)} % roofs lost ${(100 * s.buildings.roofLost).toFixed(1)} % collapsed ${s.buildings.collapsed} flooded>0.4m ${s.buildings.floodedFloors}`);
  console.log(`  trees standing/leaning/fallen/cleared: ${s.trees.standing}/${s.trees.leaning}/${s.trees.fallen}/${s.trees.cleared} | furniture fallen ${s.furniture.fallen}/${s.furniture.total} (billboards ${s.furniture.billboardsDown}, lamps ${s.furniture.lampsDown})`);
  console.log(`  debris air/float/lodged/ground: ${s.debris.air}/${s.debris.floating}/${s.debris.lodged}/${s.debris.ground} | mud ${s.surface.mudKm2.toFixed(2)} km2, damaged road ${s.surface.damagedRoadKm.toFixed(1)} km | roads flooded ${s.roads.flooded}, blocked ${s.roads.blockedByObstacles}`);
  console.log(`  traffic: veh ${q.vehicles.total} v=${q.meanSpeedKmh.toFixed(0)} km/h stalled ${q.vehicles.stalled} abandoned ${q.vehicles.abandoned} | peds out ${q.pedsOut} shelter ${q.agents.sheltering} stranded ${q.stranded} | trips ${q.trips.done}`);
};
const t0 = performance.now();
run(1200);
show("calm city");
const w = e.environment.weather;
w.target.rainMmH = 110;
w.target.windMps = 26;
w.target.windDir = 0.4;
e.environment.flood.overflowQ = 250;
run(2400);
show("typhoon + river overflow (40 min)");
w.target.rainMmH = 0;
w.target.windMps = 3;
e.environment.flood.overflowQ = 0;
run(3600);
show("1 h after the storm");
run(7200);
show("3 h after the storm");
console.log(`wall ${((performance.now() - t0) / 1000).toFixed(1)} s for ${(e.t / 3600).toFixed(1)} h simulated`);
