/** Headless benchmark / smoke run of the whole living city: `npx tsx tools/live_bench.ts [simulatedMinutes] [agents] [seed]`. */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { CityBundle } from "../src/lib/hanoiCity/types";
import { LiveEngine } from "../src/lib/hanoiLive/engine";
import { DEFAULT_PARAMS, cloneParams } from "../src/lib/hanoiLive/params";

const minutes = Number(process.argv[2] ?? 60);
const params = cloneParams(DEFAULT_PARAMS);
if (process.argv[3]) params.population.count = Number(process.argv[3]);
if (process.argv[4]) params.seed = Number(process.argv[4]);
const bundle = JSON.parse(readFileSync(resolve(import.meta.dirname, "../public/city/city.json"), "utf8")) as CityBundle;
const t0 = performance.now();
const e = new LiveEngine(bundle, params);
console.log(`built world+engine in ${(performance.now() - t0).toFixed(0)} ms: ${e.agents.list.length} agents, ${e.world.links.length} links, ${e.world.buildings.length} buildings`);
const dt = 0.5;
const t1 = performance.now();
for (let k = 0; k * dt < minutes * 60; k++) {
  e.step(dt);
  if (k % 1200 === 0 && k > 0) {
    const q = e.kpi();
    console.log(
      `t=${(q.t / 60).toFixed(0)}min h=${q.hour.toFixed(1)} inside=${q.agents.inside} walk=${q.agents.walking} drive=${q.agents.driving} wMetro=${q.agents.waitMetro} ride=${q.agents.riding} | veh=${q.vehicles.total} v=${q.meanSpeedKmh.toFixed(1)}km/h ratio=${q.speedRatio.toFixed(2)} q=${q.vehicles.queued} | trips=${q.trips.done} mean=${q.trips.meanMin.toFixed(1)}min w/m/c/t=${q.trips.walk}/${q.trips.moto}/${q.trips.car}/${q.trips.metro} canc=${q.trips.cancelled}`,
    );
  }
}
const ms = performance.now() - t1;
console.log(`simulated ${minutes} min in ${(ms / 1000).toFixed(1)} s wall (${(ms / (minutes * 120)).toFixed(2)} ms/step, ${((minutes * 60) / (ms / 1000)).toFixed(0)}x real time)`);
