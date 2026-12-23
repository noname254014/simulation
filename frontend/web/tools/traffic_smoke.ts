/** Headless smoke test of signals + traffic: random trips on the synthetic city; checks invariants (no NaN, no lateral-overlap collisions, flow). */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { CityBundle } from "../src/lib/hanoiCity/types";
import { DEFAULT_PARAMS, cloneParams } from "../src/lib/hanoiLive/params";
import { Rng } from "../src/lib/hanoiLive/rng";
import { Router } from "../src/lib/hanoiLive/routing";
import { Signals } from "../src/lib/hanoiLive/signals";
import { Traffic } from "../src/lib/hanoiLive/traffic";
import { World } from "../src/lib/hanoiLive/world";

const bundle = JSON.parse(readFileSync(resolve(import.meta.dirname, "../public/city/city.json"), "utf8")) as CityBundle;
const params = cloneParams(DEFAULT_PARAMS);
const world = new World(bundle);
const rng = new Rng(params.seed);
const router = new Router(world);
const signals = new Signals(world, params, rng);
const traffic = new Traffic(world, params, signals, router, rng);
const N = Number(process.argv[2] ?? 500);
const T = Number(process.argv[3] ?? 900);
const dt = 0.5;
const r = rng.fork("smoke");
let spawned = 0;
let failed = 0;
let collisions = 0;
const spawnOne = (t: number): void => {
  const a = r.int(world.links.length);
  const b = r.int(world.links.length);
  const kind = r.chance(0.75) ? "moto" : "car";
  const plan = router.routeDrive(a, r.range(0, world.links[a]!.len * 0.5), b, world.links[b]!.len * 0.6, traffic.linkCost);
  if (!plan) return failed++ && undefined;
  const v = traffic.spawn(kind, plan.links, r.range(0, world.links[a]!.len * 0.4), world.links[b]!.len * 0.6, -1, t);
  if (v) spawned++;
};
const t0 = performance.now();
for (let t = 0; t < T; t += dt) {
  if (traffic.stats.n < N && Math.round(t / dt) % 2 === 0) for (let k = 0; k < 3; k++) spawnOne(t);
  signals.update(t, (l) => traffic.queue[l]!);
  traffic.step(t, dt);
  for (const a of traffic.lv) {
    for (let k = 1; k < a.length; k++) {
      const f = a[k - 1]!;
      const g = a[k]!;
      if (!Number.isFinite(g.s) || !Number.isFinite(g.v) || !Number.isFinite(g.lat)) throw new Error(`NaN vehicle ${g.id}`);
      if (Math.abs(f.lat - g.lat) < (f.wid + g.wid) / 2 - 0.15 && f.s - f.len < g.s - 0.3 && g.s - g.len < f.s) collisions++;
    }
  }
  if (Math.round(t) % 150 === 0 && Math.abs(t - Math.round(t)) < 1e-9 && t > 0) {
    const s = traffic.stats;
    console.log(`t=${t}s n=${s.n} moving=${s.moving} queued=${s.queued} vmean=${s.meanSpeed.toFixed(2)} ratio=${s.speedRatio.toFixed(2)} arrived=${s.arrived} meanTrip=${s.meanTripS.toFixed(0)}s collisions=${collisions}`);
  }
}
const ms = performance.now() - t0;
console.log(`spawned=${spawned} noRoute=${failed} arrived=${traffic.stats.arrived} steps=${T / dt} wall=${ms.toFixed(0)}ms (${(ms / (T / dt)).toFixed(2)} ms/step)`);
