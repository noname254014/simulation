/** Tests of the planned metro line 2, the timetable reading of the two lines in service, and the real-time clock.  `npx tsx tools/metro_test.ts` */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { CityBundle } from "../src/lib/hanoiCity/types";
import { Polyline } from "../src/lib/hanoiCity/geometry";
import { LiveEngine } from "../src/lib/hanoiLive/engine";
import { departures, LINES, nextDeparture, serviceOn, underWay } from "../src/lib/hanoiLive/metroTimetable";
import { DEFAULT_PARAMS } from "../src/lib/hanoiLive/params";
import { followsRealTime, vietnamNow } from "../src/lib/hanoiLive/realtime";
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
const plan = load<MetroPlan>("hanoi_metro_line2.json");
const line = plan.line;

test("the planned line is marked as under construction and cites its sources", () => {
  assert.equal(plan.status, "under_construction");
  assert.match(line.name, /đang thi công/);
  assert.ok(plan.sources.length >= 2 && plan.sources.every((s) => s.url.startsWith("https://")));
  assert.equal(bundle.metro.length, 0, "the city as it is today has no metro line");
});

test("the alignment is consistent: length, station order, stations on the line and inside the map", () => {
  const path = new Polyline(line.polyline);
  assert.ok(Math.abs(path.total - line.length_m) < 2, `length ${path.total} vs ${line.length_m}`);
  assert.deepEqual(line.stations.map((s) => s.name.slice(0, 6)), ["Ga C8 ", "Ga C9 ", "Ga C10"]);
  const at = { x: 0, y: 0, dx: 0, dy: 0 };
  let prev = -1;
  const [x0, y0, x1, y1] = bundle.extent_m;
  for (const st of line.stations) {
    assert.ok(st.s_m > prev, "stations in order along the line");
    prev = st.s_m;
    path.at(st.s_m, at);
    assert.ok(Math.hypot(at.x - st.xy[0], at.y - st.xy[1]) < 2, `${st.name} is on the line`);
    assert.ok(st.xy[0] > x0 && st.xy[0] < x1 && st.xy[1] > y0 && st.xy[1] < y1);
  }
  assert.deepEqual(line.profile, [[0, line.length_m, "underground"]]);
});

test("with the line in service (preview) trains run and residents ride them", () => {
  const world = new World({ ...bundle, metro: [line] });
  const engine = new LiveEngine(bundle, { ...DEFAULT_PARAMS, clockStartH: 8 }, world);
  assert.equal(engine.metro.lines.length, 1);
  assert.equal(world.metro[0]!.stations.filter((s) => s.mode === "underground").length, 3);
  let maxRiding = 0;
  const seen = new Set<number>();
  for (let i = 0; i < 2 * 60 * 25; i++) {
    engine.step(0.5);
    if (i % 20 === 0) {
      for (const tr of engine.metro.lines[0]!.trains) {
        assert.ok(tr.s >= -1 && tr.s <= line.length_m + 1 && Number.isFinite(tr.v));
        if (tr.state === "dwell") seen.add(tr.next);
      }
      maxRiding = Math.max(maxRiding, engine.metro.load().riding);
    }
  }
  assert.equal(seen.size, 3, "trains stop at every station");
  assert.ok(engine.agents.modeTrips.metro > 0, "somebody chose the metro");
  assert.ok(maxRiding > 0, "somebody was on board");
  console.log(`    25 simulated minutes from 08:00: ${engine.agents.modeTrips.metro} trips chose the metro, at most ${maxRiding} riders at once`);
});

test("the timetable of lines 2A and 3.1 is read as announced", () => {
  const monday = { year: 2027, month: 1, day: 4, weekday: 1, hour: 0 };
  const weekday = serviceOn(monday);
  assert.equal(weekday.label, "Ngày thường");
  const dep = departures(weekday);
  assert.equal(dep[0], 5 * 60 + 30);
  assert.equal(dep[dep.length - 1], 22 * 60);
  assert.equal(dep.length, 6 + 25 + 45 + 30 + 11);
  assert.deepEqual(dep, [...new Set(dep)].sort((a, b) => a - b));
  assert.equal(serviceOn({ ...monday, day: 1, weekday: 5 }).label, "Ngày lễ");
  assert.equal(serviceOn({ ...monday, day: 2, weekday: 6 }).label, "Cuối tuần");
  assert.equal(serviceOn({ ...monday, month: 2, day: 6, weekday: 6 }).label, "Lịch Tết 2027");
  assert.equal(departures(serviceOn({ ...monday, month: 2, day: 6 }))[0], 10 * 60);
  const [a] = LINES;
  assert.equal(a!.stations.length, 12);
  assert.equal(LINES[1]!.stations.length, 8);
  assert.deepEqual(underWay(weekday, a!, 5 * 60 + 29), []);
  assert.deepEqual(underWay(weekday, a!, 5 * 60 + 30), [0]);
  assert.equal(underWay(weekday, a!, 8 * 60).length, 4); // departures every 6 min, 22 min trip
  assert.equal(nextDeparture(weekday, 22 * 60), null);
});

test("the clock follows Hanoi time (UTC+7)", () => {
  const t = vietnamNow(Date.UTC(2027, 0, 1, 9, 55));
  assert.deepEqual([t.year, t.month, t.day, t.weekday], [2027, 1, 1, 5]);
  assert.ok(Math.abs(t.hour - (16 + 55 / 60)) < 1e-9);
  assert.equal(vietnamNow(Date.UTC(2026, 11, 31, 20, 0)).hour, 3);
  assert.ok(followsRealTime(23.99, 0.01));
  assert.ok(!followsRealTime(9.5, t.hour));
});

console.log(`\n${n} tests passed`);
