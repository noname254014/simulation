/**
 * Tests of the earthquake scenario: ground motion against values worked out by hand from the published coefficients, the ordering of
 * the fragility curves, and runs on the real-map city.  These check that the code does what the model says (verification); nothing here
 * compares the model with an observed earthquake in Hanoi (validation).  `npx tsx tools/quake_test.ts`
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { CityBundle } from "../src/lib/hanoiCity/types";
import { LiveEngine } from "../src/lib/hanoiLive/engine";
import { makeScenario, ScenarioRunner, type ScenarioDef } from "../src/lib/hanoiLive/events";
import type { QuakeState } from "../src/lib/hanoiLive/events/quake";
import { cloneParams, DEFAULT_PARAMS } from "../src/lib/hanoiLive/params";
import { classify, damageState, exceedance, FRAGILITY, medianPgaG, mmiFromPga, spectrumShapeFactor, type BuildingClass } from "../src/lib/hanoiLive/physics/seismic";
import type { MetroPlan } from "../src/lib/hanoiLive/render/metroPlan";
import { World } from "../src/lib/hanoiLive/world";

let n = 0;
const test = (name: string, f: () => void): void => {
  const t = Date.now();
  f();
  n++;
  console.log(`ok  ${name}  (${Date.now() - t} ms)`);
};

const load = <T>(file: string): T => JSON.parse(readFileSync(new URL(`../public/city/${file}`, import.meta.url), "utf8")) as T;
const bundle = load<CityBundle>("hanoi_real.json");
const line = load<MetroPlan>("hanoi_metro_line2.json").line;

const engine = (seed = 11, world?: World): LiveEngine => {
  const p = cloneParams(DEFAULT_PARAMS);
  p.population.count = 500;
  p.seed = seed;
  p.clockStartH = 9.5;
  return new LiveEngine(bundle, p, world);
};
/** one earthquake from t = 30 s to t = 630 s inside a 900 s scenario */
const quake = (over: Record<string, unknown> = {}): ScenarioDef => {
  const { def, warnings } = makeScenario("q", "động đất", "", 900, [{ type: "quake", t0: 30, t1: 630, magnitude: 6.5, distanceKm: 10, ...over }]);
  assert.deepEqual(warnings.filter((w) => !w.includes("ngắn hơn")), []);
  return def;
};
const until = (e: LiveEngine, r: ScenarioRunner, t: number): void => {
  while (r.running && r.t < t) {
    r.step(0.5);
    e.step(0.5);
  }
};
const started = (e: LiveEngine, def: ScenarioDef, t: number): ScenarioRunner => {
  const r = new ScenarioRunner(e);
  r.start(def);
  until(e, r, t);
  return r;
};
const stateOf = (r: ScenarioRunner): QuakeState => (r as unknown as { active: { state: QuakeState }[] }).active[0]!.state;
const debris = (e: LiveEngine): number => e.traffic.lv.reduce((s, l) => s + l.filter((v) => v.tag === "debris").length, 0);
const damaged = (e: LiveEngine): number => e.environment.structures.b.filter((b) => b.quake > 0).length;

test("median PGA matches a hand calculation of Akkar & Bommer (2010) and moves the right way", () => {
  // worked by hand from the coefficients: (Mw 6, 10 km, soft), (Mw 5.5, 10 km, soft), (Mw 6.5, 30 km, rock)
  assert.ok(Math.abs(medianPgaG(6, 10, "soft") - 0.2117) < 0.001);
  assert.ok(Math.abs(medianPgaG(5.5, 10, "soft") - 0.1541) < 0.001);
  assert.ok(Math.abs(medianPgaG(6.5, 30, "rock") - 0.0835) < 0.0005);
  for (const m of [5, 5.5, 6, 6.5]) assert.ok(medianPgaG(m + 0.5, 10, "soft") > medianPgaG(m, 10, "soft"), "larger magnitude, stronger shaking");
  for (const r of [1, 5, 10, 30, 60]) assert.ok(medianPgaG(6, r * 1.5, "soft") < medianPgaG(6, r, "soft"), "further away, weaker shaking");
  assert.ok(medianPgaG(6, 10, "rock") < medianPgaG(6, 10, "stiff") && medianPgaG(6, 10, "stiff") < medianPgaG(6, 10, "soft"));
  assert.ok(mmiFromPga(0.05) < mmiFromPga(0.2));
});

test("fragility curves are ordered and monotone, and the class rules are as documented", () => {
  for (const cls of Object.keys(FRAGILITY) as BuildingClass[]) {
    let prev = [0, 0, 0, 0];
    for (const pga of [0, 0.02, 0.05, 0.1, 0.2, 0.4, 0.8, 1.5]) {
      const p = exceedance(pga, cls);
      for (let k = 0; k < 4; k++) {
        assert.ok(p[k]! >= prev[k]! && p[k]! >= 0 && p[k]! <= 1, `${cls} is monotone in the shaking`);
        if (k) assert.ok(p[k]! <= p[k - 1]!, `${cls} states are ordered`);
      }
      prev = p;
    }
    assert.deepEqual(exceedance(0, cls), [0, 0, 0, 0]);
    assert.ok(damageState(exceedance(0.4, cls), 0.5) >= damageState(exceedance(0.1, cls), 0.5));
  }
  assert.equal(classify(10, 0.1, 0.6), "C1-H");
  assert.equal(classify(5, 0.1, 0.6), "C3-M");
  assert.equal(classify(2, 0.1, 0.6), "URM-L");
  assert.equal(classify(3, 0.1, 0.6), "URM-M");
  assert.equal(classify(2, 0.9, 0.6), "C3-L");
});

test("the HAZUS spectrum-shape correction follows its table and makes a small quake do less damage at the same PGA", () => {
  const near = (a: number, b: number): boolean => Math.abs(a - b) < 1e-9;
  assert.ok(near(spectrumShapeFactor(7, 10), 1)); // the shape the medians were made for
  assert.ok(near(spectrumShapeFactor(5, 10), 3.8 / 1.5) && near(spectrumShapeFactor(6, 20), 1.8 / 1.5) && near(spectrumShapeFactor(8, 80), 0.75 / 1.5));
  assert.ok(near(spectrumShapeFactor(5.5, 10), (3.8 + 2.1) / 2 / 1.5));
  assert.ok(near(spectrumShapeFactor(4, 3), spectrumShapeFactor(5, 10)) && near(spectrumShapeFactor(8.5, 200), spectrumShapeFactor(8, 80)), "held at the edges");
  assert.ok(spectrumShapeFactor(6, 14) < spectrumShapeFactor(6, 10) && spectrumShapeFactor(6, 14) > spectrumShapeFactor(6, 20));
  const p = (m: number): number => exceedance(0.15, "URM-L", spectrumShapeFactor(m, 10))[2];
  assert.ok(p(5.5) < 0.3 * exceedance(0.15, "URM-L")[2] && p(5.5) < p(6.5) && p(6.5) < p(7.5));
});

test("a strong quake: damage near expectation, masonry on the streets, people come out, then the streets are cleared", () => {
  const e = engine();
  const def = quake();
  const r = started(e, def, 29);
  assert.equal(damaged(e), 0);
  assert.equal(debris(e), 0);
  const outdoorsBefore = e.agents.counts.walking;

  until(e, r, 38);
  const s = stateOf(r);
  const early = damaged(e);
  assert.ok(e.scn.shake > 0.05, "the ground is moving");
  assert.ok(early > 0 && early < s.hits.length, "damage appears progressively");

  until(e, r, 52);
  assert.equal(damaged(e), s.hits.length);
  for (let i = 0; i < s.ds.length; i++) assert.equal(e.environment.structures.b[i]!.quake > 0, s.ds[i]! > 0);
  const heavy = s.ds.reduce((a, d) => a + (d >= 3 ? 1 : 0), 0);
  const fallen = s.hits.filter((h) => h.collapsed).length;
  assert.ok(Math.abs(heavy - s.expected.heavy) < 5 * Math.sqrt(s.expected.heavy) + 1, `heavy ${heavy} vs expected ${s.expected.heavy}`);
  assert.ok(Math.abs(fallen - s.expected.collapsed) < 5 * Math.sqrt(s.expected.collapsed) + 1, `collapsed ${fallen} vs expected ${s.expected.collapsed}`);
  assert.ok(s.obstacles.length > 0 && s.obstacles.length <= 800);
  assert.equal(debris(e), s.obstacles.length);
  console.log(`    PGA ${s.pga.toFixed(3)} g: ${s.ds.length} buildings, ${heavy} heavily damaged or worse, ${fallen} collapsed, ${debris(e)} street obstacles`);

  until(e, r, 400);
  const c = e.agents.counts;
  assert.ok(c.refuge > 20, `people wait outdoors (${c.refuge})`);
  assert.ok(c.refuge + c.walking > outdoorsBefore + 50);
  assert.ok(r.log.some((l) => l.msg.includes("cháy sau động đất")), "a fire broke out");
  const refuge = c.refuge;
  console.log(`    400 s: ${refuge} people in refuge, ${c.walking} walking (before the quake ${outdoorsBefore})`);

  until(e, r, 900);
  assert.equal(r.state, "finished");
  assert.equal(debris(e), 0, "streets cleared");
  assert.equal(e.scn.shake, 0);
  assert.ok(e.traffic.closed.every((x) => x === 0));
  assert.ok(e.agents.counts.refuge < refuge / 2, `people go back (${e.agents.counts.refuge} of ${refuge} still out)`);
  assert.equal(damaged(e), s.hits.length, "damage stays");
});

test("same seed, same damage; another seed, other damage; a small distant quake does very little", () => {
  const ds = (seed: number, over: Record<string, unknown> = {}): QuakeState => {
    const e = engine(seed);
    return stateOf(started(e, quake(over), 31));
  };
  const a = ds(11);
  assert.deepEqual(ds(11).ds, a.ds);
  assert.notDeepEqual(ds(12).ds, a.ds);
  const weak = ds(11, { magnitude: 4.5, distanceKm: 60 });
  assert.ok(weak.pga < 0.02 && weak.expected.heavy < 0.01 * a.expected.heavy);
  assert.equal(weak.hits.filter((h) => h.collapsed).length, 0);
});

test("stopping during the shaking restores the calm inputs", () => {
  const e = engine();
  const r = started(e, quake(), 42);
  assert.ok(debris(e) > 0 && e.scn.shake > 0);
  r.stop();
  assert.equal(debris(e), 0);
  assert.equal(e.scn.shake, 0);
  assert.equal(e.scn.demandMult, 1);
  assert.ok(e.traffic.closed.every((x) => x === 0));
  assert.ok(e.signals.dark.every((x) => x === 0 || x === false));
});

test("with metro line 2 in service (preview) the trains stop at a station and start again afterwards", () => {
  const e = engine(11, new World({ ...bundle, metro: [line] }));
  const r = started(e, quake(), 400);
  const L = e.metro.lines[0]!;
  assert.equal(L.status, "suspended");
  assert.ok(L.trains.length > 0 && L.trains.every((tr) => tr.state === "dwell"), "every train is held at a station");
  r.stop();
  assert.equal(L.status, "normal");
  // two trains on 2.3 km can both be at a platform at any one instant, so watch a window
  const at = L.trains.map((tr) => tr.s);
  let furthest = 0;
  for (let i = 0; i < 240; i++) {
    e.step(0.5);
    L.trains.forEach((tr, k) => (furthest = Math.max(furthest, Math.abs(tr.s - at[k]!))));
  }
  assert.ok(furthest > 200, `service resumes (a train moved ${furthest.toFixed(0)} m)`);
});

console.log(`\n${n} tests passed`);
