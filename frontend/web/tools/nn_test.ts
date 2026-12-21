/** Unit tests of the neural orchestrator (no test framework: `npx tsx tools/nn_test.ts`, exit code 1 on failure). */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { CityBundle } from "../src/lib/hanoiCity/types";
import { LiveEngine, NEUTRAL_CONTROL, type Control } from "../src/lib/hanoiLive/engine";
import { extractFeatures } from "../src/lib/hanoiLive/nn/features";
import { Mlp } from "../src/lib/hanoiLive/nn/mlp";
import { NeuralOrchestrator, shield } from "../src/lib/hanoiLive/nn/orchestrator";
import { CONTROL_SPECS, N_FEATURES, N_OUTPUTS, fromU, toU } from "../src/lib/hanoiLive/nn/specs";
import { DEFAULT_THETA, teacherControl } from "../src/lib/hanoiLive/nn/teacher";
import { DEFAULT_PARAMS, cloneParams } from "../src/lib/hanoiLive/params";
import { Rng } from "../src/lib/hanoiLive/rng";

let n = 0;
const t = (name: string, f: () => void): void => {
  f();
  n++;
  console.log(`ok  ${name}`);
};
const ctx = (over: Partial<Parameters<typeof shield>[1]> = {}): Parameters<typeof shield>[1] => ({ prev: { ...NEUTRAL_CONTROL }, storm: 0, rain: 0, signalsDark: 0, ...over });

t("toU/fromU round trip and NaN guard", () => {
  const c: Control = { ...NEUTRAL_CONTROL, cycleMult: 0.9, demandThrottle: 0.4 };
  const back = fromU(toU(c));
  for (const s of CONTROL_SPECS) assert.ok(Math.abs(back[s.key] - c[s.key]) < 1e-12, s.key);
  const nan = fromU(new Array(N_OUTPUTS).fill(NaN));
  for (const s of CONTROL_SPECS) assert.equal(nan[s.key], s.neutral);
});

t("shield: ranges, rate limit, floors", () => {
  const wild = { cycleMult: 99, adaptGain: -5, speedFactor: 0, demandThrottle: -1, metroBias: 50, metroDwellMult: NaN, riskAversion: 99, shelterBoost: 99 } as Control;
  const { control, fired } = shield(wild, ctx({ storm: 0.5, rain: 30 }));
  for (const s of CONTROL_SPECS) {
    assert.ok(control[s.key] >= s.lo && control[s.key] <= s.hi, s.key);
    assert.ok(Math.abs(control[s.key] - s.neutral) <= s.maxStep * (s.hi - s.lo) + 1e-12, `${s.key} rate limit`);
  }
  assert.ok(fired.some((x) => x.includes("rate-limit")));
  assert.ok(fired.some((x) => x.includes("non-finite")));
  assert.ok(control.demandThrottle >= 0.15 - 1e-12);
});

t("shield: blackout freezes the signal knobs, clear weather forbids restrictions", () => {
  const p = { ...NEUTRAL_CONTROL, cycleMult: 1.3, adaptGain: 1.5 } as Control;
  const b = shield(p, ctx({ prev: p, signalsDark: 0.5 }));
  assert.equal(b.control.cycleMult, 1);
  assert.equal(b.control.adaptGain, 1);
  const c = shield({ ...NEUTRAL_CONTROL, demandThrottle: 0.3, riskAversion: 1.8 } as Control, ctx({ prev: { ...NEUTRAL_CONTROL, demandThrottle: 0.3, riskAversion: 1.8 } as Control }));
  assert.ok(c.control.demandThrottle >= 0.9 && c.control.riskAversion <= 1.1);
});

t("MLP: deterministic, finite, in (0,1), rejects bad files", () => {
  const r = new Rng(1);
  const m = new Mlp();
  m.initGlorot(() => r.next());
  const x = Array.from({ length: N_FEATURES }, (_, i) => Math.sin(i));
  const y1 = Array.from(m.forward(x));
  const y2 = Array.from(m.forward(x));
  assert.deepEqual(y1, y2);
  assert.ok(y1.every((v) => v > 0 && v < 1));
  const j = m.toJSON();
  assert.deepEqual(Array.from(Mlp.fromJSON(j).forward(x)), y1);
  assert.throws(() => Mlp.fromJSON({ ...j, schema: "x" }));
  assert.throws(() => Mlp.fromJSON({ ...j, W: [[1], ...j.W.slice(1)] }));
  const bad = JSON.parse(JSON.stringify(j)) as typeof j;
  bad.W[0]![0] = Number.NaN;
  assert.throws(() => Mlp.fromJSON(bad));
});

t("teacher: calm -> near neutral, storm -> restrictive", () => {
  const calm = new Float64Array(N_FEATURES);
  calm[5] = 0.9;
  calm[8] = 1;
  const c0 = teacherControl(calm);
  assert.ok(Math.abs(c0.speedFactor - 1) < 1e-9 && c0.demandThrottle > 0.99 && c0.riskAversion === 1);
  const storm = new Float64Array(calm);
  storm[2] = 1;
  storm[3] = 0.8;
  const c1 = teacherControl(storm);
  assert.ok(c1.demandThrottle < c0.demandThrottle && c1.riskAversion > 1 && c1.shelterBoost > 1);
  // metroBias in rain follows the sign of the CEM-tuned theta.metroRain (negative on the synthetic city: wet underground stations) ...
  assert.ok(Math.sign(c1.metroBias - c0.metroBias) === Math.sign(DEFAULT_THETA.metroRain));
  // ... and blocked roads always push people towards the metro
  const blocked = new Float64Array(calm);
  blocked[8] = 0.3;
  assert.ok(teacherControl(blocked).metroBias > c0.metroBias);
});

const bundle = JSON.parse(readFileSync(resolve(import.meta.dirname, "../public/city/city.json"), "utf8")) as CityBundle;
const mk = (): LiveEngine => {
  const p = cloneParams(DEFAULT_PARAMS);
  p.population.count = 600;
  return new LiveEngine(bundle, p);
};

t("features: finite, bounded, same engine state -> same vector", () => {
  const e = mk();
  for (let i = 0; i < 400; i++) e.step(0.5);
  const f = Array.from(extractFeatures(e));
  assert.equal(f.length, N_FEATURES);
  assert.ok(f.every(Number.isFinite));
  assert.ok(f.every((v) => v >= -1.0001 && v <= 2.0001));
  assert.deepEqual(Array.from(extractFeatures(e)), f);
});

t("orchestrator: off = neutral, teacher acts every 15 s, hints blend then expire", () => {
  const e = mk();
  const o = new NeuralOrchestrator();
  o.mode = "off";
  for (let i = 0; i < 200; i++) {
    o.step(e);
    e.step(0.5);
  }
  assert.deepEqual(e.ctrl, NEUTRAL_CONTROL);
  const e2 = mk();
  const o2 = new NeuralOrchestrator();
  o2.mode = "teacher";
  e2.environment.weather.target.rainMmH = 80;
  e2.environment.weather.target.windMps = 18;
  let decisions = 0;
  let last: object | null = null;
  for (let i = 0; i < 800; i++) {
    o2.step(e2);
    if (o2.last !== last) {
      last = o2.last;
      decisions++;
    }
    e2.step(0.5);
  }
  assert.ok(decisions >= 800 * 0.5 / 15 - 1 && decisions <= 800 * 0.5 / 15 + 1, `decisions=${decisions}`);
  assert.ok(e2.ctrl.riskAversion > 1 && e2.ctrl.demandThrottle < 1);
  o2.setHint({ control: { speedFactor: 0.5 }, weight: 1, until: e2.t + 60, source: "test" });
  for (let i = 0; i < 400; i++) {
    o2.step(e2);
    e2.step(0.5);
  }
  assert.ok(o2.hint === null, "hint expired");
});

t("orchestrator: loads trained weights and the network drives the engine", () => {
  const e = mk();
  const o = new NeuralOrchestrator();
  const r = new Rng(9);
  const m = new Mlp();
  m.initGlorot(() => r.next());
  o.loadWeights(m.toJSON({ note: "random" }));
  o.mode = "nn";
  for (let i = 0; i < 100; i++) {
    o.step(e);
    e.step(0.5);
  }
  assert.ok(o.last && o.last.mode === "nn" && o.last.features.length === N_FEATURES);
});

console.log(`${n} tests passed`);
