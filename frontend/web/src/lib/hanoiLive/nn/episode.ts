/**
 * Headless episode runner for training data, tuning and benchmarking the orchestrator.
 *
 *   J = 0 speed - 1.5 queued - 2 stalled - 6 exposure - 4 stranded + 0.3 throughput          (means over samples every 30 s after a 5-min warm-up)
 *   speed       mean speed / free speed of moving traffic            queued, stalled: share of vehicles
 *   exposure    (people outdoors / people) x storm level              stranded: share of people stuck outdoors
 *   throughput  completed trips per 100 people per minute / 4
 * The weights are engineering choices (label U); `parts` is returned so any other weighting can be recomputed.
 */
import type { CityBundle } from "../../hanoiCity/types";
import { LiveEngine } from "../engine";
import { cloneParams, DEFAULT_PARAMS, type Params } from "../params";
import { World } from "../world";
import { NeuralOrchestrator, type OrchMode } from "./orchestrator";
import { stormLevel } from "./features";
import type { WeatherScript } from "./scenarios";
import type { Theta } from "./teacher";
import type { Mlp } from "./mlp";

export interface EpisodeOptions {
  bundle: CityBundle;
  world?: World;
  script: WeatherScript;
  scale: number;
  seed: number;
  mode: OrchMode;
  theta?: Theta;
  mlp?: Mlp;
  params?: Partial<Params>;
  /** record (features, teacher action) pairs at every decision (behaviour cloning / DAgger labels) */
  record?: { rows: { f: number[]; u: number[] }[]; teacherTheta: Theta };
  /** DAgger mixing: probability that the executed proposal is the teacher's instead of the student's (mode "nn" only) */
  mixBeta?: number;
}

export interface EpisodeResult {
  J: number;
  parts: { speed: number; queued: number; stalled: number; exposure: number; stranded: number; throughput: number; trips: number };
  samples: number;
  simSeconds: number;
  wallMs: number;
}

export const W_J = { speed: 0, queued: -1.5, stalled: -2, exposure: -6, stranded: -4, throughput: 0.3 };

export function runEpisode(o: EpisodeOptions): EpisodeResult {
  const t0 = Date.now();
  const params = cloneParams({ ...DEFAULT_PARAMS, ...o.params, seed: o.seed, clockStartH: o.script.hour0 });
  const e = new LiveEngine(o.bundle, params, o.world);
  const orch = new NeuralOrchestrator();
  orch.mode = o.mode;
  if (o.theta) orch.theta = { ...o.theta };
  if (o.mlp) orch.mlp = o.mlp;
  if (o.mixBeta !== undefined && o.mixBeta > 0) orch.setMix(o.mixBeta, o.seed * 7919 + 13);
  const w = e.environment.weather;
  const nAg = Math.max(1, e.agents.list.length);
  const acc = { speed: 0, queued: 0, stalled: 0, exposure: 0, stranded: 0, n: 0 };
  let tripsAtWarm = 0;
  let nextSample = 300;
  let nextScript = 0;
  const dt = 0.5;
  const steps = Math.round(o.script.durationS / dt);
  for (let i = 0; i < steps; i++) {
    if (e.t >= nextScript) {
      nextScript = e.t + 10;
      const p = o.script.at(e.t, o.scale);
      w.target.rainMmH = p.rain;
      w.target.windMps = p.wind;
      w.target.windDir = p.windDir;
      w.target.fog = p.fog;
      w.target.heatC = p.heat;
      e.environment.flood.overflowQ = p.overflowQ;
    }
    orch.step(e);
    if (o.record && orch.last && orch.last.t === e.t) {
      const lab = orch.teacherLabel(orch.last.features, o.record.teacherTheta);
      o.record.rows.push({ f: orch.last.features, u: lab });
    }
    e.step(dt);
    if (e.t >= nextSample) {
      nextSample += 30;
      if (e.t <= 300 + 30) tripsAtWarm = e.agents.tripsDone;
      const k = e.kpi();
      const nVeh = Math.max(30, k.vehicles.total); // `total` already excludes obstacles; the floor keeps shares meaningful when the roads are nearly empty
      acc.speed += k.speedRatio;
      acc.queued += k.vehicles.queued / nVeh;
      acc.stalled += (k.vehicles.stalled + k.vehicles.abandoned) / nVeh;
      acc.exposure += (k.pedsOut / nAg) * stormLevel(w.rainMmH, w.wind);
      acc.stranded += k.stranded / nAg;
      acc.n++;
    }
  }
  const n = Math.max(1, acc.n);
  const minutes = Math.max(1, (o.script.durationS - 300) / 60);
  const trips = e.agents.tripsDone - tripsAtWarm;
  const parts = { speed: acc.speed / n, queued: acc.queued / n, stalled: acc.stalled / n, exposure: acc.exposure / n, stranded: acc.stranded / n, throughput: trips / (nAg / 100) / minutes / 4, trips };
  const J = W_J.speed * parts.speed + W_J.queued * parts.queued + W_J.stalled * parts.stalled + W_J.exposure * parts.exposure + W_J.stranded * parts.stranded + W_J.throughput * parts.throughput;
  return { J, parts, samples: acc.n, simSeconds: e.t, wallMs: Date.now() - t0 };
}
