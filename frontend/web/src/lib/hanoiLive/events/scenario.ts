/**
 * ScenarioRunner: plays a scenario (a list of validated timed events) on a `LiveEngine`.
 *
 *   runner.start(def)        snapshot "before", clear the calm state
 *   runner.step(dt)          call once per engine step, BEFORE `engine.step(dt)` (the live viewer registers it as a `beforeStep` hook)
 *   runner.stop()            abort: ends all events, restores the calm inputs, produces the result so far
 *   runner.result            filled when the scenario ends (duration reached) or is stopped
 *
 * Per step: events whose window opens are started (plugin.start), events whose window (+ tail) has closed are ended, every active event adds to
 * the `Contribution`, which is committed to the engine once (weather targets, flood inflow, pumps, closures, capacity, signals, metro, demand).
 * When no scenario is active the runner leaves the engine alone, so the calm city (and the orchestrator benchmarks) are unaffected.
 */
import type { LiveEngine } from "../engine";
import { Rng } from "../rng";
import { makeContribution, resetContribution, type AnyPlugin, type Contribution, type RunCtx, type ScenarioEvent } from "./types";
import { getPlugin, parseEvents } from "./registry";
import { buildResult, takeSample, type ScenarioResult, type SeriesPoint, type Snap } from "./results";

export interface ScenarioDef {
  id: string;
  name: string;
  description: string;
  durationS: number;
  events: ScenarioEvent[];
  /** shown in the UI when the scenario was proposed by the AI or built by the user */
  origin?: "preset" | "user" | "ai";
}

export interface LogEntry {
  t: number;
  msg: string;
}

interface Active {
  ev: ScenarioEvent;
  pl: AnyPlugin;
  index: number;
  started: boolean;
  ended: boolean;
  state: unknown;
  rng: Rng;
}

export type RunnerState = "idle" | "running" | "finished";

const BASE_WIND = 2;
const BASE_DIR = 0.6;
const SAMPLE_S = 10;
const METRO_STATUS = ["normal", "reduced", "suspended"] as const;

/** Make a ScenarioDef from raw (untrusted) event records; invalid events are dropped and reported in `warnings`. */
export function makeScenario(id: string, name: string, description: string, durationS: number, rawEvents: unknown[], origin: ScenarioDef["origin"] = "user"): { def: ScenarioDef; warnings: string[] } {
  const { events, warnings } = parseEvents(rawEvents);
  const end = events.reduce((m, ev) => Math.max(m, ev.t1 + (getPlugin(ev.type)?.tailS(ev) ?? 0)), 0);
  const D = Math.min(6 * 3600, Math.max(60, Number.isFinite(durationS) ? durationS : end + 600));
  if (end > D) warnings.push(`thời lượng kịch bản ${Math.round(D)} s ngắn hơn sự kiện cuối (${Math.round(end)} s)`);
  return { def: { id, name: name.slice(0, 80), description: description.slice(0, 400), durationS: D, events: events.sort((a, b) => a.t0 - b.t0), origin }, warnings };
}

export class ScenarioRunner {
  state: RunnerState = "idle";
  def: ScenarioDef | null = null;
  /** scenario time (s) */
  t = 0;
  result: ScenarioResult | null = null;
  readonly series: SeriesPoint[] = [];
  readonly log: LogEntry[] = [];
  /** called when an event starts / ends and when the scenario finishes (the UI and the AI bridge listen) */
  onEvent: (kind: "start" | "end", ev: ScenarioEvent) => void = () => undefined;
  onFinish: (r: ScenarioResult, aborted: boolean) => void = () => undefined;
  private readonly e: LiveEngine;
  private readonly k: Contribution;
  private readonly basePump: number;
  private active: Active[] = [];
  private before: Snap | null = null;
  private sinceSample = 0;
  private prevStations = new Set<number>();
  private readonly ctx: RunCtx;
  private t0Engine = 0;

  constructor(engine: LiveEngine) {
    this.e = engine;
    this.k = makeContribution(engine.world.links.length, engine.world.nodes.length, engine.world.metro.length);
    this.basePump = engine.environment.flood.pumpQ;
    this.ctx = { e: engine, rng: new Rng(1), t: 0, log: (m) => this.addLog(m) };
  }

  private addLog(msg: string): void {
    this.log.push({ t: this.t, msg });
    if (this.log.length > 400) this.log.shift();
  }

  get running(): boolean {
    return this.state === "running";
  }

  /** Events currently inside their window. */
  activeEvents(): ScenarioEvent[] {
    return this.active.filter((a) => a.started && !a.ended).map((a) => a.ev);
  }

  start(def: ScenarioDef): void {
    if (this.state === "running") this.stop();
    this.def = def;
    this.t = 0;
    this.t0Engine = this.e.t;
    this.result = null;
    this.series.length = 0;
    this.log.length = 0;
    this.sinceSample = SAMPLE_S; // sample immediately
    this.prevStations.clear();
    const seed = this.e.params.seed;
    this.active = def.events.map((ev, i) => ({ ev, pl: getPlugin(ev.type)!, index: i, started: false, ended: false, state: undefined, rng: new Rng(seed).fork(`event:${i}:${ev.type}`) }));
    this.before = takeSample(this.e, 0).snap;
    this.state = "running";
    this.addLog(`bắt đầu kịch bản "${def.name}" (${def.events.length} sự kiện, ${Math.round(def.durationS / 60)} phút)`);
  }

  step(dt: number): void {
    if (this.state !== "running" || !this.def) return;
    const c = this.ctx;
    c.t = this.t;
    // open / close windows
    for (const a of this.active) {
      if (a.ended) continue;
      const tail = a.pl.tailS(a.ev);
      if (!a.started && this.t >= a.ev.t0) {
        c.rng = a.rng;
        a.state = a.pl.start(c, a.ev);
        a.started = true;
        this.addLog(`bắt đầu: ${a.ev.label}`);
        this.onEvent("start", a.ev);
      }
      if (a.started && this.t > a.ev.t1 + tail) {
        c.rng = a.rng;
        a.pl.end(c, a.ev, a.state);
        a.ended = true;
        this.addLog(`kết thúc: ${a.ev.label}`);
        this.onEvent("end", a.ev);
      }
    }
    // contributions
    resetContribution(this.k);
    for (const a of this.active) {
      if (!a.started || a.ended) continue;
      c.rng = a.rng;
      a.pl.apply(c, a.ev, a.state, this.k, dt);
    }
    this.commit();
    this.t += dt;
    this.sinceSample += dt;
    if (this.sinceSample >= SAMPLE_S) {
      this.sinceSample = 0;
      this.series.push(takeSample(this.e, this.t).point);
    }
    if (this.t >= this.def.durationS) this.finish(false);
  }

  /** Abort the scenario (ends events, restores calm inputs, builds the result of what ran). */
  stop(): void {
    if (this.state === "running") this.finish(true);
  }

  private finish(aborted: boolean): void {
    const def = this.def!;
    for (const a of this.active) {
      if (a.started && !a.ended) {
        this.ctx.rng = a.rng;
        a.pl.end(this.ctx, a.ev, a.state);
        a.ended = true;
        this.onEvent("end", a.ev);
      }
    }
    resetContribution(this.k); // calm inputs
    this.commit();
    const last = takeSample(this.e, this.t);
    this.series.push(last.point);
    this.state = "finished";
    this.addLog(aborted ? "kịch bản bị dừng" : "kịch bản kết thúc");
    this.result = buildResult(def, this.before!, last.snap, this.series, this.log, this.e, this.t0Engine, aborted);
    this.onFinish(this.result, aborted);
  }

  /** Write the aggregated contribution into the engine. */
  private commit(): void {
    const e = this.e;
    const k = this.k;
    const w = e.environment.weather.target;
    w.rainMmH = k.rain;
    w.windMps = Math.max(BASE_WIND, k.wind);
    w.windDir = k.windDir ?? BASE_DIR;
    w.fog = Math.min(1, k.fog);
    w.heatC = k.heat;
    e.environment.flood.overflowQ = k.overflowQ;
    e.environment.flood.pumpQ = k.pumpsOn ? this.basePump : 0;
    const s = e.scn;
    s.demandMult = k.demandMult;
    s.metroUtil = k.metroUtil;
    s.power = k.power;
    s.capMul.set(k.cap);
    s.attractors.length = 0;
    for (const a of k.attractors) s.attractors.push(a);
    e.traffic.closed.set(k.closed);
    const dark = e.signals.dark;
    for (let n = 0; n < dark.length; n++) if (dark[n] !== k.dark[n]) e.signals.setDark(n, k.dark[n] === 1);
    for (let li = 0; li < e.metro.lines.length; li++) {
      const want = METRO_STATUS[k.metro[li] ?? 0]!;
      if (e.metro.lines[li]!.status !== want) e.metro.setStatus(li, want);
    }
    for (const key of k.stationHeld) {
      if (!this.prevStations.has(key)) e.metro.setStationClosed(Math.floor(key / 1000), key % 1000, true);
      e.heldStations.add(key);
    }
    for (const key of this.prevStations) {
      if (k.stationHeld.has(key)) continue;
      e.heldStations.delete(key);
      e.metro.setStationClosed(Math.floor(key / 1000), key % 1000, false); // released; the flood coupling re-closes an underground station that is wet
    }
    this.prevStations = new Set(k.stationHeld);
  }
}
