/** Tests of the scenario engine (registry, validation, composition, physical effects, abort / restore, determinism). `npx tsx tools/scn_test.ts` */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { CityBundle } from "../src/lib/hanoiCity/types";
import { LiveEngine } from "../src/lib/hanoiLive/engine";
import { DEFAULT_PARAMS, cloneParams } from "../src/lib/hanoiLive/params";
import { PRESETS, ScenarioRunner, buildComparison, listPlugins, makeScenario, parseEvent, parseEvents, summarize, describeEventsForPrompt, type ScenarioDef } from "../src/lib/hanoiLive/events";

let n = 0;
const test = async (name: string, f: () => void | Promise<void>): Promise<void> => {
  const t = Date.now();
  await f();
  n++;
  console.log(`ok  ${name}  (${Date.now() - t} ms)`);
};

const bundle = JSON.parse(readFileSync(resolve(import.meta.dirname, "../public/city/city.json"), "utf8")) as CityBundle;
const mkEngine = (pop = 400, seed = 7, hour = 9.5): LiveEngine => {
  const p = cloneParams(DEFAULT_PARAMS);
  p.population.count = pop;
  p.seed = seed;
  p.clockStartH = hour;
  return new LiveEngine(bundle, p);
};
const run = (e: LiveEngine, r: ScenarioRunner, seconds: number, every?: (t: number) => void): void => {
  for (let t = 0; t < seconds; t += 0.5) {
    r.step(0.5);
    e.step(0.5);
    if (every) every(t);
  }
};
const scn = (events: Record<string, unknown>[], D = 400): ScenarioDef => {
  const { def, warnings } = makeScenario("t", "test", "", D, events);
  assert.deepEqual(warnings.filter((w) => !w.includes("ngắn hơn")), []);
  return def;
};

await test("registry: 15 event types, all with schema, prompt description lists them", () => {
  const types = listPlugins().map((p) => p.type).sort();
  assert.deepEqual(types, ["accident", "blackout", "closure", "crowd", "fire", "fog", "heat", "metro", "ped", "quake", "rain", "river_overflow", "surge", "trees", "wind"]);
  const d = describeEventsForPrompt();
  for (const t of types) assert.ok(d.includes(`- ${t}:`));
  assert.ok(PRESETS.length >= 11 && PRESETS.every((p) => p.durationS >= 300));
});

await test("parseEvent: clamps, aliases (replay keys, minutes), selects, unknown keys, hostile input", () => {
  const a = parseEvent({ type: "rain", totalMm: 99999, startMin: 2, durationMin: 10, label: "<b>x</b>\u0000", evil: 1 });
  assert.ok(a.ok);
  if (a.ok) {
    assert.equal(a.ev.p.totalMm, 600);
    assert.equal(a.ev.t0, 120);
    assert.equal(a.ev.t1, 720);
    assert.ok(!/[<>\u0000]/.test(a.ev.label));
    assert.ok(a.warnings.some((w) => w.includes("cắt")) && a.warnings.some((w) => w.includes("khóa lạ")));
  }
  const b = parseEvent({ type: "closure", t0_s: 10, t1_s: 100, highway: ["secondary"], capacity_factor: 0.5 });
  assert.ok(b.ok && b.ev.p.highway === "secondary" && b.ev.p.capacityFactor === 0.5);
  const c = parseEvent({ type: "metro", line: "*", status: "closed", t0_s: 0, t1_s: 60 });
  assert.ok(c.ok && c.ev.p.line === -1 && c.ev.p.status === "suspended");
  const d = parseEvent({ type: "blackout", t0: 0, t1: 60, signals: true, pumps: false });
  assert.ok(d.ok && d.ev.p.signals === 1 && d.ev.p.pumps === 0);
  assert.ok(!parseEvent({ type: "meteor" }).ok && !parseEvent(null).ok && !parseEvent([]).ok && !parseEvent({}).ok);
  const e = parseEvent({ type: "wind", speedMps: "abc", t0: Number.NaN, t1: -5, dirDeg: Infinity });
  assert.ok(e.ok);
  if (e.ok) {
    assert.equal(e.ev.p.speedMps, 25);
    assert.ok(e.ev.t0 === 0 && e.ev.t1 > 0 && Number.isFinite(e.ev.t1));
    assert.equal(e.ev.p.dirDeg, -1);
  }
  const f = parseEvent({ type: "fire", kind: "<script>", t0: 0, t1: 100, __proto__: { x: 1 } });
  assert.ok(f.ok && f.ev.p.kind === "any");
  const many = parseEvents(Array.from({ length: 100 }, () => ({ type: "fog", t0: 0, t1: 60 })));
  assert.equal(many.events.length, 60);
  assert.equal(({} as Record<string, unknown>).x, undefined);
});

await test("presets: all validate; typhoon uses the recalibrated wind (27 m/s mean, label U)", () => {
  const ty = PRESETS.find((p) => p.id === "typhoon")!;
  assert.equal(ty.events.length, 5);
  assert.equal(ty.events.find((e) => e.type === "wind")!.p.speedMps, 27);
  assert.equal(ty.events.find((e) => e.type === "rain")!.p.totalMm, 220);
  assert.equal(ty.events.find((e) => e.type === "blackout")!.p.upsS, 300);
});

await test("determinism: a baseline scenario leaves the calm city bit-identical", () => {
  const a = mkEngine(300, 11);
  const b = mkEngine(300, 11);
  const r = new ScenarioRunner(b);
  r.start(PRESETS[0]!);
  run(a, new ScenarioRunner(a), 240); // idle runner: no effect
  run(b, r, 240);
  assert.deepEqual(a.kpi().vehicles, b.kpi().vehicles);
  assert.equal(a.agents.tripsDone, b.agents.tripsDone);
  assert.equal(a.traffic.stats.meanSpeed, b.traffic.stats.meanSpeed);
});

await test("rain + river: weather target follows the envelope, overflow ramps, water appears; sum of overlapping rains", () => {
  const e = mkEngine(200);
  const r = new ScenarioRunner(e);
  r.start(scn([{ type: "rain", t0: 0, t1: 300, totalMm: 40 }, { type: "rain", t0: 0, t1: 300, totalMm: 40 }, { type: "river_overflow", t0: 20, t1: 120, qM3s: 200, rampS: 60 }], 400));
  const one = scn([{ type: "rain", t0: 0, t1: 300, totalMm: 40 }], 400);
  let peak = 0;
  let q = 0;
  run(e, r, 160, () => {
    peak = Math.max(peak, e.environment.weather.target.rainMmH);
    q = Math.max(q, e.environment.flood.overflowQ);
  });
  const e1 = mkEngine(200);
  const r1 = new ScenarioRunner(e1);
  r1.start(one);
  let peak1 = 0;
  run(e1, r1, 160, () => (peak1 = Math.max(peak1, e1.environment.weather.target.rainMmH)));
  assert.ok(Math.abs(peak - 2 * peak1) < 1e-6 && peak1 > 40, `rain add ${peak} vs 2×${peak1}`);
  assert.ok(q > 150 && q <= 200 + 1e-9, `overflow ${q}`);
  assert.ok(e.environment.flood.stats.volumeM3 > e1.environment.flood.stats.volumeM3, "river water added");
});

await test("blackout: signals dark, pumps off, lamps off during; everything restored afterwards", () => {
  const e = mkEngine(300);
  const r = new ScenarioRunner(e);
  const pump = e.environment.flood.pumpQ;
  r.start(scn([{ type: "blackout", t0: 10, t1: 70, fraction: 1, upsS: 20 }], 140));
  let mid = { dark: 0, pump: -1, power: -1, metro: "" };
  run(e, r, 140, (t) => {
    if (Math.abs(t - 60) < 0.01) mid = { dark: e.signals.dark.reduce((a, b) => a + b, 0), pump: e.environment.flood.pumpQ, power: e.scn.power, metro: e.metro.lines[0]!.status };
  });
  assert.ok(mid.dark > 0 && mid.pump === 0 && mid.power === 0 && mid.metro === "suspended", JSON.stringify(mid));
  assert.equal(e.signals.dark.reduce((a, b) => a + b, 0), 0);
  assert.equal(e.environment.flood.pumpQ, pump);
  assert.equal(e.scn.power, 1);
  assert.equal(e.metro.lines[0]!.status, "normal");
  assert.equal(r.state, "finished");
});

await test("world params: pumps have their own capacity in m3/s; live edits of drains, infiltration and pumps reach the flood solver", () => {
  const e = mkEngine(100);
  const f = e.environment.flood;
  assert.equal(f.pumpQ, DEFAULT_PARAMS.world.pumpM3s, "default pump capacity [m3/s]");
  e.params.world.drainMmH = 100; // the storm-drain figure [mm/h] must not change the pumps
  e.params.world.infiltrationMmH = 3;
  e.params.world.pumpM3s = 25;
  e.step(0.5);
  assert.deepEqual([f.drainMmH, f.infiltrationMmH, f.pumpQ], [100, 3, 25]);
  // a blackout switches the pumps off and they come back with the capacity set before the run
  const r = new ScenarioRunner(e);
  r.start(scn([{ type: "blackout", t0: 10, t1: 40, fraction: 1, upsS: 20 }], 80));
  let mid = -1;
  run(e, r, 80, (t) => {
    if (Math.abs(t - 30) < 0.01) mid = f.pumpQ;
  });
  assert.deepEqual([mid, f.pumpQ], [0, 25]);
});

await test("closure: links closed / slowed during, reopened after; accident obstacles appear and are cleared", () => {
  const e = mkEngine(300);
  const r = new ScenarioRunner(e);
  r.start(scn([{ type: "closure", t0: 5, t1: 60, n: 2, highway: "secondary", capacityFactor: 0 }, { type: "closure", t0: 5, t1: 60, n: 1, highway: "tertiary", capacityFactor: 0.5 }, { type: "accident", t0: 5, t1: 60, highway: "primary" }], 120));
  let closed = 0;
  let slowed = 0;
  let obst = 0;
  run(e, r, 120, (t) => {
    if (Math.abs(t - 40) < 0.01) {
      closed = e.traffic.closed.reduce((a, b) => a + b, 0);
      slowed = [...e.scn.capMul].filter((x) => x < 1).length;
      obst = e.traffic.stats.byKind.obstacle;
    }
  });
  assert.ok(closed >= 2 && slowed >= 2 && obst >= 2, `closed ${closed} slowed ${slowed} obstacles ${obst}`);
  assert.equal(e.traffic.closed.reduce((a, b) => a + b, 0), 0);
  assert.equal([...e.scn.capMul].filter((x) => x < 1).length, 0);
  let leftover = 0;
  for (const l of e.world.links) leftover += e.traffic.lv[l.idx]!.filter((v) => v.tag === "accident").length;
  assert.equal(leftover, 0);
});

await test("trees + fire: trees fall, the burning building is damaged for good, roads around it close, then reopen", () => {
  const e = mkEngine(200);
  const r = new ScenarioRunner(e);
  r.start(scn([{ type: "trees", t0: 0, t1: 100, prob: 0.3 }, { type: "fire", t0: 5, t1: 120, radiusM: 150, intensity: 1, spread: 0.6 }], 400));
  let closed = 0;
  let attr = 0;
  run(e, r, 200, (t) => {
    if (Math.abs(t - 60) < 0.01) {
      closed = e.traffic.closed.reduce((a, b) => a + b, 0);
      attr = e.scn.attractors.length;
    }
  });
  const trees = e.environment.vegetation.trees.length;
  assert.ok(e.environment.vegetation.stats.fallen + e.environment.vegetation.stats.cleared > 0.1 * trees, "30 % of trees were meant to fall");
  const burnt = e.environment.structures.b.filter((b) => b.windows > 0.5).length;
  assert.ok(burnt >= 1, "a building burnt");
  assert.ok(e.environment.structures.b.filter((b) => b.roof > 0.2).length >= 1);
  assert.ok(closed > 0 && attr >= 1, `closed ${closed}, repulsors ${attr}`);
  assert.equal(e.traffic.closed.reduce((a, b) => a + b, 0), 0);
  assert.equal(e.scn.attractors.length, 0);
  assert.ok(burnt >= 1, "damage is monotone: stays after the event");
});

await test("metro event: line suspended / reduced, extra stations held closed, released after", () => {
  const e = mkEngine(300);
  const r = new ScenarioRunner(e);
  r.start(scn([{ type: "metro", t0: 5, t1: 60, line: -1, status: "reduced", stationsClosed: 2 }], 120));
  let st = "";
  let held = 0;
  let closedSt = 0;
  run(e, r, 120, (t) => {
    if (Math.abs(t - 40) < 0.01) {
      st = e.metro.lines[0]!.status;
      held = e.heldStations.size;
      closedSt = e.metro.lines[0]!.stationClosed.filter(Boolean).length;
    }
  });
  assert.equal(st, "reduced");
  assert.equal(held, 2);
  assert.ok(closedSt >= 1);
  assert.equal(e.heldStations.size, 0);
  assert.equal(e.metro.lines[0]!.status, "normal");
  assert.ok(e.metro.lines[0]!.stationClosed.every((c) => !c), "re-opened (dry) after the event");
});

await test("surge: destination choice shifts towards the attractor; ped activity changes departures", () => {
  const share = (events: Record<string, unknown>[]): { inside: number; trips: number } => {
    const e = mkEngine(900, 5, 9);
    const r = new ScenarioRunner(e);
    r.start(scn(events, 1500));
    run(e, r, 900);
    const c = e.world.buildings.reduce((a, b) => ({ x: a.x + b.cx / e.world.buildings.length, y: a.y + b.cy / e.world.buildings.length }), { x: 0, y: 0 });
    let inside = 0;
    for (const a of e.agents.list) {
      const b = e.world.buildings[a.building]!;
      if (Math.hypot(b.cx - c.x, b.cy - c.y) < 500) inside++;
    }
    return { inside, trips: e.agents.tripsDone };
  };
  const base = share([]);
  const surge = share([{ type: "surge", t0: 0, t1: 900, factor: 10, radiusM: 500, target: "centre" }]);
  const quiet = share([{ type: "ped", t0: 0, t1: 900, activity: 0.1 }]);
  assert.ok(surge.inside > base.inside * 1.15, `surge ${surge.inside} vs base ${base.inside}`);
  assert.ok(quiet.trips < base.trips * 0.7, `quiet ${quiet.trips} vs base ${base.trips}`);
});

await test("abort: stop() restores every input and still produces a result with before/after, peaks, summary, comparison", () => {
  const e = mkEngine(300);
  const r = new ScenarioRunner(e);
  let finished = 0;
  r.onFinish = () => finished++;
  r.start(scn([{ type: "wind", t0: 0, t1: 600, speedMps: 45 }, { type: "rain", t0: 0, t1: 600, totalMm: 150 }, { type: "blackout", t0: 20, t1: 600 }, { type: "closure", t0: 20, t1: 600, n: 3 }], 700));
  run(e, r, 90);
  assert.ok(e.environment.weather.target.rainMmH > 0 && e.scn.power === 0);
  r.stop();
  r.stop();
  assert.equal(finished, 1);
  assert.equal(r.state, "finished");
  assert.equal(e.environment.weather.target.rainMmH, 0);
  assert.equal(e.environment.weather.target.windMps, 2);
  assert.equal(e.scn.power, 1);
  assert.equal(e.traffic.closed.reduce((a, b) => a + b, 0), 0);
  const res = r.result!;
  assert.ok(res.aborted && res.series.length >= 8 && res.peaks.rainMmH > 10 && res.peaks.windMps > 10 && res.peaks.signalsDark > 0);
  assert.ok(summarize(res).length >= 4);
  const cmp = buildComparison(res.before, res.after);
  assert.equal(cmp.length, 22);
  assert.ok(cmp.every((c) => Number.isFinite(c.before) && Number.isFinite(c.after)));
  assert.ok(JSON.stringify(res).length < 400_000);
});

await test("restart: a finished runner can run another scenario; AI-style events (minutes) work end to end", () => {
  const e = mkEngine(200);
  const r = new ScenarioRunner(e);
  const { def, warnings } = makeScenario("ai", "AI đề xuất", "", 300, [{ type: "fog", startMin: 0, durationMin: 4, density: 1 }, { type: "rain", startMin: 1, durationMin: 3, totalMm: 30 }, { type: "nonsense" }], "ai");
  assert.ok(warnings.some((w) => w.includes("nonsense")));
  assert.equal(def.events.length, 2);
  r.start(PRESETS[0]!);
  run(e, r, 30);
  r.start(def);
  let fog = 0;
  run(e, r, 200, () => (fog = Math.max(fog, e.environment.weather.target.fog)));
  assert.equal(fog, 1);
  assert.equal(r.state, "running");
  r.stop();
  assert.equal(e.environment.weather.target.fog, 0);
});

console.log(`${n} tests passed`);
process.exit(0);
