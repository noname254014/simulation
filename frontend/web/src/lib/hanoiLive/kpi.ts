/**
 * Key performance indicators of the living city, sampled from the engine (used by the real-time monitoring panel, the neural orchestrator
 * features and the benchmark).  Everything is derived state: no field here feeds back into the simulation by itself.
 */
import type { LiveEngine } from "./engine";

export interface Kpi {
  t: number;
  hour: number;
  agents: Record<string, number>;
  vehicles: { total: number; moving: number; queued: number; stalled: number; abandoned: number; car: number; moto: number; obstacle: number };
  speedRatio: number; // mean v / free speed of moving traffic, [0, 1]
  meanSpeedKmh: number;
  queueDensity: number; // queued vehicles per km of road
  pedsOut: number; // pedestrians outside buildings
  pedDensity: number; // per km of sidewalk
  metro: { waiting: number; riding: number; trains: number };
  trips: { done: number; meanMin: number; walk: number; moto: number; car: number; metro: number; cancelled: number };
  signalsDark: number;
  stranded: number;
}

export function computeKpi(e: LiveEngine): Kpi {
  const s = e.traffic.stats;
  const roadKm = e.world.links.reduce((a, l) => a + l.len, 0) / 1000;
  const c = e.agents.counts;
  const out = c.walking + c.sheltering + c.waitMetro + c.stranded + c.refuge;
  let dark = 0;
  for (const d of e.signals.dark) dark += d;
  return {
    t: e.t,
    hour: e.hour(),
    agents: { ...c },
    vehicles: { total: s.n, moving: s.moving, queued: s.queued, stalled: s.stalled, abandoned: s.abandoned, car: s.byKind.car, moto: s.byKind.moto, obstacle: s.byKind.obstacle },
    speedRatio: s.speedRatio,
    meanSpeedKmh: s.meanSpeed * 3.6,
    queueDensity: s.queued / Math.max(0.1, roadKm),
    pedsOut: out,
    pedDensity: out / Math.max(0.1, roadKm),
    metro: e.metro.load(),
    trips: { done: e.agents.tripsDone, meanMin: e.agents.tripsDone ? e.agents.tripMinSum / e.agents.tripsDone : 0, ...e.agents.modeTrips, cancelled: e.agents.cancelled },
    signalsDark: dark,
    stranded: c.stranded,
  };
}
