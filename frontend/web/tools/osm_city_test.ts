/** Tests of the real-map (OpenStreetMap) city: terrain rules, dike, buildings on water, relief sampling, a dry run.  `npx tsx tools/osm_city_test.ts` */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { LiveEngine } from "../src/lib/hanoiLive/engine";
import { factorsFor, sampleMembers } from "../src/lib/hanoiLive/ensemble/design";
import { OSM_LEVELS, withRelief } from "../src/lib/hanoiLive/environment/terrain";
import { landCell } from "../src/lib/hanoiLive/physics/structures";
import { DEFAULT_PARAMS } from "../src/lib/hanoiLive/params";
import { isOsmBundle, type CityBundle } from "../src/lib/hanoiCity/types";

let n = 0;
const test = (name: string, f: () => void): void => {
  const t = Date.now();
  f();
  n++;
  console.log(`ok  ${name}  (${Date.now() - t} ms)`);
};

const bundle = JSON.parse(readFileSync(new URL("../public/city/hanoi_real.json", import.meta.url), "utf8")) as CityBundle;
const engine = new LiveEngine(bundle, DEFAULT_PARAMS);
const terrain = engine.environment.terrain;
const { grid, water, z } = terrain;

test("the bundle is the OpenStreetMap one, credited and dated", () => {
  assert.ok(isOsmBundle(bundle));
  assert.match(bundle.meta?.attribution ?? "", /OpenStreetMap contributors/);
  assert.ok(bundle.meta?.osm_timestamp);
  assert.ok(bundle.buildings.length > 10_000);
  assert.ok(bundle.buildings.some((b) => b.height_source === "assumed:2-5-floors"), "assumed heights are labelled as such");
});

test("the lake and the river are rasterised as water bodies", () => {
  let lake = 0;
  let river = 0;
  for (let c = 0; c < grid.n; c++) {
    if (water[c] === 1) lake++;
    else if (water[c] === 2) river++;
  }
  assert.ok(lake > 100, `lake cells ${lake}`);
  assert.ok(river > 1000, `river cells ${river}`);
});

test("the dike is unbroken: river water cannot reach the lake without overtopping it", () => {
  const crest = OSM_LEVELS.city + OSM_LEVELS.dikeRise;
  const seen = new Uint8Array(grid.n);
  const stack: number[] = [];
  for (let c = 0; c < grid.n; c++) {
    if (water[c] === 2) {
      seen[c] = 1;
      stack.push(c);
    }
  }
  while (stack.length) {
    const c = stack.pop()!;
    const i = c % grid.nx;
    const j = Math.floor(c / grid.nx);
    for (const [a, b] of [[i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]] as const) {
      if (a < 0 || b < 0 || a >= grid.nx || b >= grid.ny) continue;
      const k = grid.idx(a, b);
      if (seen[k] || z[k]! >= crest - 1e-6) continue;
      seen[k] = 1;
      stack.push(k);
    }
  }
  let reached = 0;
  for (let c = 0; c < grid.n; c++) if (water[c] === 1 && seen[c]) reached++;
  assert.equal(reached, 0, "a gap in the dike lets the river into the city");
});

test("buildings on water cells (islets, waterside houses) read the depth of land nearby", () => {
  let onWater = 0;
  for (const [i, bd] of engine.world.buildings.entries()) {
    const own = grid.cellOf(bd.cx, bd.cy);
    if (own >= 0 && water[own]) onWater++;
    for (const c of [engine.environment.structures.b[i]!.cell, engine.environment.structures.b[i]!.cell2]) assert.ok(c < 0 || water[c] === 0, `building ${i} reads a water cell`);
  }
  assert.ok(onWater > 0, "the map has buildings on water cells (Ngọc Sơn temple); otherwise this test checks nothing");
  const lakeCell = water.indexOf(1);
  const c = landCell(terrain, grid.cx(lakeCell % grid.nx), grid.cy(Math.floor(lakeCell / grid.nx)));
  assert.ok(c >= 0 && water[c] === 0);
});

test("assumed relief changes only free ground, is bounded and repeats with its seed", () => {
  const free = terrain.freeRelief!;
  assert.ok(free, "a real map has free-relief cells");
  const a = withRelief(terrain, 0.3, 7);
  assert.deepEqual(withRelief(terrain, 0.3, 7), a);
  assert.notDeepEqual(withRelief(terrain, 0.3, 8), a);
  for (let c = 0; c < grid.n; c++) {
    if (!free[c]) assert.equal(a[c], z[c], `cell ${c} is fixed (water, dike or floodplain) but moved`);
    else assert.ok(Math.abs(a[c]! - z[c]!) <= 0.3 + 1e-5);
    if (water[c]) assert.equal(free[c], 0);
  }
});

test("the ensemble samples the unknown relief only for a real map", () => {
  assert.ok(!factorsFor(false).some((f) => f.key === "relief"));
  const members = sampleMembers(16, 1, factorsFor(true));
  for (const m of members) {
    assert.ok(m.relief >= 0.05 && m.relief <= 0.4);
    assert.ok(Number.isInteger(m.reliefSeed));
  }
  assert.ok(new Set(members.map((m) => m.reliefSeed)).size > 1);
});

test("ten dry minutes: nothing floods, people and vehicles move, no number goes bad", () => {
  for (let i = 0; i < 1200; i++) engine.step(0.5);
  const s = engine.environment.snapshot();
  assert.equal(s.buildings.floodedFloors, 0);
  assert.ok(Number.isFinite(s.flood.volumeM3) && s.flood.maxDepth < 1e-6, `max depth ${s.flood.maxDepth}`);
  assert.ok(engine.traffic.stats.n > 0 && engine.traffic.stats.moving > 0, `vehicles ${JSON.stringify(engine.traffic.stats)}`);
});

console.log(`\n${n} tests passed`);
