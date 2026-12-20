/**
 * Observation of the city seen by the orchestrator: 16 numbers, each scaled to roughly [-1, 1] / [0, 1.5] with fixed constants (no learned
 * standardisation, so the TypeScript and Python sides cannot drift apart).  Everything is read from derived state (`Kpi`, `EnvKpi`).
 */
import type { LiveEngine } from "../engine";
import { hourProfile } from "../agents";
import { clamp, N_FEATURES } from "./specs";

export function extractFeatures(e: LiveEngine, out: Float64Array = new Float64Array(N_FEATURES)): Float64Array {
  const k = e.kpi();
  const env = e.environment.snapshot();
  const w = e.environment.weather;
  const h = e.hour();
  const nAg = Math.max(1, e.agents.list.length);
  const nB = Math.max(1, e.environment.structures.b.length);
  const ds = env.buildings.ds;
  const nVeh = Math.max(30, k.vehicles.total); // `total` already excludes obstacles; the floor keeps shares meaningful when the roads are nearly empty
  const nLinks = Math.max(1, e.world.links.length);
  out[0] = Math.sin((2 * Math.PI * h) / 24);
  out[1] = Math.cos((2 * Math.PI * h) / 24);
  out[2] = clamp(w.rainMmH / 100, 0, 1.5);
  out[3] = clamp(w.wind / 40, 0, 1.5);
  out[4] = clamp(w.fog, 0, 1);
  out[5] = clamp(k.speedRatio, 0, 1);
  out[6] = clamp(k.queueDensity / 40, 0, 2);
  out[7] = clamp((k.vehicles.stalled + k.vehicles.abandoned) / nVeh, 0, 1);
  out[8] = clamp(env.flood.passableFraction, 0, 1);
  out[9] = clamp(env.flood.inundatedKm2 / 2, 0, 1.5);
  out[10] = clamp(k.metro.waiting / 150, 0, 2);
  out[11] = clamp(k.pedsOut / nAg, 0, 1);
  out[12] = clamp(hourProfile(h) / 1.5, 0, 1.5);
  out[13] = clamp(((ds[2] ?? 0) + (ds[3] ?? 0) + (ds[4] ?? 0)) / nB, 0, 1);
  out[14] = clamp(k.signalsDark / Math.max(1, e.signals.dark.length), 0, 1);
  out[15] = clamp((k.stranded / nAg) * 10, 0, 1);
  void nLinks;
  return out;
}

/** 0..1 "how bad is the weather for people outdoors" used by the teacher and the exposure metric */
export function stormLevel(rainMmH: number, windMps: number): number {
  return clamp(Math.max(rainMmH / 60, (windMps - 15) / 20), 0, 1);
}
