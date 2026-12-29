/** Tests of the flood ensemble (design storm, sampling, members, aggregation, worker protocol, scheduling). `npx tsx tools/ensemble_test.ts` */
import assert from "node:assert/strict";
import { Flood } from "../src/lib/hanoiLive/environment/flood";
import { Grid, type Terrain } from "../src/lib/hanoiLive/environment/terrain";
import { EnsembleAggregate, criticalRho, median, rankCorrelation } from "../src/lib/hanoiLive/ensemble/aggregate";
import { FACTORS, NOMINAL, RECESSION_MIN, deliveredMm, peakMmH, rainAt, sampleMembers, type Storm } from "../src/lib/hanoiLive/ensemble/design";
import { createHandler } from "../src/lib/hanoiLive/ensemble/handler";
import { runMember, type Baseline } from "../src/lib/hanoiLive/ensemble/member";
import { packTerrain, reviveTerrain } from "../src/lib/hanoiLive/ensemble/protocol";
import { startEnsemble, type EnsembleRun, type WorkerLike } from "../src/lib/hanoiLive/ensemble/runner";
import { edge } from "../src/lib/hanoiLive/events/builtin";
import { DEFAULT_PARAMS } from "../src/lib/hanoiLive/params";

let n = 0;
const test = async (name: string, f: () => void | Promise<void>): Promise<void> => {
  const t = Date.now();
  await f();
  n++;
  console.log(`ok  ${name}  (${Date.now() - t} ms)`);
};

/** 480 m x 360 m: land falling to the east, a bowl in the middle, two streets, a built-up block and a small lake. */
function smallTerrain(): Terrain {
  const grid = new Grid(0, 0, 480, 360);
  const z = new Float32Array(grid.n);
  const phi = new Float32Array(grid.n).fill(1);
  const paved = new Uint8Array(grid.n);
  const water = new Uint8Array(grid.n);
  for (let j = 0; j < grid.ny; j++) {
    for (let i = 0; i < grid.nx; i++) {
      const k = grid.idx(i, j);
      const x = grid.cx(i);
      const y = grid.cy(j);
      z[k] = 6 - 0.004 * x - 0.9 * Math.exp(-((x - 260) ** 2 + (y - 180) ** 2) / (2 * 60 ** 2));
      if (j === 9 || i === 12) paved[k] = 1;
      if (i > 14 && i < 20 && j > 10 && j < 15) phi[k] = 0.4;
      if (i < 3 && j < 3) {
        water[k] = 1;
        z[k] = 0.6;
      }
    }
  }
  return { grid, z, phi, paved, water, lakeSurface: 3.2, riverSurface: 2.4, bankCells: [], leveeX: 1e9 };
}

const terrain = smallTerrain();
const base: Baseline = { drainMmH: DEFAULT_PARAMS.world.drainMmH, infiltrationMmH: DEFAULT_PARAMS.world.infiltrationMmH, pumpM3s: 0.5 };
const storm: Storm = { totalMm: 80, durationMin: 20 };
const wetArea = (peak: Float32Array, limit = 0.1): number => {
  let c = 0;
  for (let k = 0; k < peak.length; k++) if (!terrain.water[k] && peak[k]! > limit) c++;
  return c;
};

await test("design storm: the trapezoid of the rain scenario event, total depth kept, peak capped at 250 mm/h", () => {
  for (const s of [storm, { totalMm: 100, durationMin: 60 }, { totalMm: 300, durationMin: 30 }]) {
    const d = s.durationMin * 60;
    let sum = 0;
    for (let t = 0; t < d; t += 1) sum += rainAt(t + 0.5, s) / 3600;
    assert.ok(Math.abs(sum - deliveredMm(s)) < 1e-6 * sum, `integral ${sum} vs ${deliveredMm(s)}`);
    const ev = { t0: 0, t1: d } as Parameters<typeof edge>[1];
    for (const t of [0, 30, d * 0.1, d * 0.2, d / 2, d * 0.8, d * 0.93, d]) assert.ok(Math.abs(rainAt(t, s) - peakMmH(s) * edge(t, ev)) < 1e-9, `t = ${t}`);
    assert.equal(rainAt(-1, s), 0);
    assert.equal(rainAt(d + 1, s), 0);
  }
  assert.ok(Math.abs(deliveredMm({ totalMm: 100, durationMin: 60 }) - 100) < 1e-9);
  assert.equal(peakMmH({ totalMm: 300, durationMin: 30 }), 250);
  assert.ok(deliveredMm({ totalMm: 300, durationMin: 30 }) < 300);
});

await test("Latin hypercube: every factor uses each of its n strata once, inside the range, reproducibly", () => {
  for (const count of [1, 8, 32]) {
    const m = sampleMembers(count, 20261217);
    for (const f of FACTORS) {
      const strata = m.map((x) => Math.floor(((x[f.key] - f.lo) / (f.hi - f.lo)) * count)).sort((a, b) => a - b);
      assert.deepEqual(strata, Array.from({ length: count }, (_, i) => i), `${f.key} n=${count}`);
    }
    assert.deepEqual(sampleMembers(count, 20261217), m);
    assert.notDeepEqual(sampleMembers(count, 7), m);
  }
  assert.throws(() => sampleMembers(0, 1), RangeError);
});

await test("a nominal member is the city's flood solver: same peak depths, bit for bit", () => {
  const f = new Flood(terrain);
  f.drainMmH = base.drainMmH;
  f.infiltrationMmH = base.infiltrationMmH;
  f.pumpQ = base.pumpM3s;
  const end = (storm.durationMin + RECESSION_MIN) * 60;
  for (let t = 0; t < end; t += 30) f.step(30, rainAt(t + 15, storm));
  const m = runMember(terrain, base, storm, { ...NOMINAL });
  assert.deepEqual(m.peak, f.peak);
  assert.ok(wetArea(m.peak) > 0, "the storm floods something on this terrain");
});

await test("every member closes its water balance, and progress ends at 1", () => {
  for (const m of sampleMembers(6, 3)) {
    let last = 0;
    const r = runMember(terrain, base, storm, m, (p) => {
      assert.ok(p > last);
      last = p;
    });
    assert.ok(r.massError < 1e-9, `mass error ${r.massError}`);
    assert.ok(Math.abs(last - 1) < 1e-9);
  }
});

await test("more rain, less drainage or less pumping never floods a smaller area here", () => {
  const area = (patch: Partial<typeof NOMINAL>): number => wetArea(runMember(terrain, base, storm, { ...NOMINAL, ...patch }).peak);
  assert.ok(area({ rain: 1.25 }) >= area({ rain: 1 }) && area({ rain: 1 }) >= area({ rain: 0.75 }));
  assert.ok(area({ rain: 1.25 }) > area({ rain: 0.75 }), "rain has an effect");
  assert.ok(area({ drain: 0.5 }) >= area({ drain: 1.1 }));
  assert.ok(area({ pump: 0.5 }) >= area({ pump: 1 }));
});

await test("aggregate: exceedance shares, permanent water left out, area statistics", () => {
  const a = new EnsembleAggregate(terrain);
  const land = (i: number): number => terrain.grid.idx(5 + i, 5);
  const lake = terrain.grid.idx(0, 0);
  const peaks = [
    [0.5, 0.2, 0.05],
    [0.4, 0.2, 0.0],
    [0.35, 0.05, 0.0],
    [0.2, 0.0, 0.0],
  ];
  for (const row of peaks) {
    const p = new Float32Array(terrain.grid.n);
    row.forEach((v, i) => (p[land(i)] = v));
    p[lake] = 3;
    a.add(p);
  }
  const p10 = a.probability(0);
  const p30 = a.probability(1);
  assert.deepEqual([p10[land(0)], p10[land(1)], p10[land(2)]], [1, 0.5, 0]);
  assert.deepEqual([p30[land(0)], p30[land(1)]], [0.75, 0]);
  assert.equal(p10[lake], -1);
  const s = a.summary(0);
  const cell = 0.0004; // km2
  assert.deepEqual([s.members, s.minKm2, s.maxKm2], [4, cell, 2 * cell]);
  assert.ok(Math.abs(s.medianKm2 - 1.5 * cell) < 1e-12);
  assert.ok(Math.abs(s.p90Km2 - cell) < 1e-12 && Math.abs(s.p50Km2 - 2 * cell) < 1e-12 && Math.abs(s.p10Km2 - 2 * cell) < 1e-12);
  assert.ok(a.summary(1).medianKm2 <= s.medianKm2);
  assert.throws(() => a.add(new Float32Array(3)), RangeError);
});

await test("median, rank correlation and the noise floor shown next to it", () => {
  assert.equal(median([3, 1, 2]), 2);
  assert.equal(median([4, 1, 3, 2]), 2.5);
  assert.equal(rankCorrelation([1, 2, 3, 4], [10, 20, 40, 90]), 1);
  assert.equal(rankCorrelation([1, 2, 3, 4], [9, 7, 5, 1]), -1);
  assert.equal(rankCorrelation([1, 2, 3], [5, 5, 5]), 0);
  assert.ok(Math.abs(rankCorrelation([1, 2, 3, 4], [1, 1, 2, 2]) - 2 / Math.sqrt(5)) < 1e-12);
  // two-sided 5 % critical values of Spearman's rho: 0.738 (n = 8), 0.503 (n = 16), 0.350 (n = 32)
  for (const [count, ref] of [[8, 0.738], [16, 0.503], [32, 0.35]] as const) assert.ok(Math.abs(criticalRho(count) - ref) < 0.04, `n=${count}: ${criticalRho(count)}`);
});

await test("terrain survives structured cloning to a worker", () => {
  const t = reviveTerrain(structuredClone(packTerrain(terrain)));
  assert.equal(t.grid.n, terrain.grid.n);
  assert.equal(t.grid.cellOf(250, 190), terrain.grid.cellOf(250, 190));
  assert.deepEqual(runMember(t, base, storm, { ...NOMINAL }).peak, runMember(terrain, base, storm, { ...NOMINAL }).peak);
});

/** Stands in for a Web Worker: the same handler, messages copied and delivered later as `postMessage` does. */
function fakeWorkers(): { create: () => WorkerLike; made: number; terminated: number } {
  const tally = { made: 0, terminated: 0, create: (): WorkerLike => {
    let dead = false;
    tally.made++;
    const later = (f: () => void): void => void setImmediate(() => !dead && f());
    const w: WorkerLike = {
      onmessage: null,
      onerror: null,
      postMessage: (m) => {
        const copy = structuredClone(m);
        later(() => handle(copy));
      },
      terminate: () => {
        dead = true;
        tally.terminated++;
      },
    };
    const handle = createHandler((msg) => {
      const copy = structuredClone(msg);
      later(() => w.onmessage?.({ data: copy }));
    });
    return w;
  } };
  return tally;
}
const settle = (start: (done: (r: EnsembleRun) => void) => EnsembleRun): Promise<EnsembleRun> =>
  new Promise((resolve) => {
    start((r) => {
      if (r.status !== "running") resolve(r);
    });
  });

await test("runner: every member is run once and filed under its own index", async () => {
  const f = fakeWorkers();
  const config = { storm, members: 5, seed: 11, base };
  let lastProgress = 0;
  const run = await settle((done) =>
    startEnsemble(terrain, config, (r) => {
      assert.ok(r.progress >= lastProgress - 1e-9, "progress does not go back");
      lastProgress = r.progress;
      done(r);
    }, { workers: 2, createWorker: f.create }),
  );
  assert.equal(run.status, "done", run.error);
  assert.deepEqual([run.completed, run.aggregate.members, run.progress, run.workers, f.made, f.terminated], [5, 5, 1, 2, 2, 2]);
  run.members.forEach((m, i) => {
    const peak = runMember(terrain, base, storm, m).peak;
    assert.ok(Math.abs(run.areaByMember[0][i]! - wetArea(peak) * 0.0004) < 1e-12, `member ${i}`);
  });
  assert.ok(run.maxMassError < 1e-9);
});

await test("runner: cancelling stops the workers; a failing member stops the run with its message", async () => {
  const f = fakeWorkers();
  let changes = 0;
  const run = startEnsemble(terrain, { storm, members: 8, seed: 11, base }, () => changes++, { workers: 3, createWorker: f.create });
  run.cancel();
  await new Promise((r) => setTimeout(r, 20));
  assert.deepEqual([run.status, run.completed, f.terminated, changes], ["cancelled", 0, 3, 1]);

  const g = fakeWorkers();
  const bad = await settle((done) => startEnsemble(terrain, { storm: { totalMm: -5, durationMin: 20 }, members: 4, seed: 1, base }, done, { workers: 2, createWorker: g.create }));
  assert.equal(bad.status, "error");
  assert.match(bad.error, /rain/);
  assert.equal(g.terminated, 2);
});

console.log(`\n${n} ensemble tests passed`);
