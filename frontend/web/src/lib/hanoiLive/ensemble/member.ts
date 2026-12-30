/** One member of the ensemble: a fresh flood solver on the city's terrain, the design storm, one set of factors. */
import { Flood } from "../environment/flood";
import { withRelief, type Terrain } from "../environment/terrain";
import { RECESSION_MIN, rainAt, type Member, type Storm } from "./design";

/** The values the running city uses now; the ensemble varies around them. */
export interface Baseline {
  drainMmH: number;
  infiltrationMmH: number;
  pumpM3s: number;
}

export interface MemberResult {
  /** largest water depth each cell reached (m, depth on the open part of the cell) */
  peak: Float32Array;
  /** relative mass-balance error of the run (round-off level in a healthy run) */
  massError: number;
}

const CHUNK_S = 30;

export function runMember(terrain: Terrain, base: Baseline, storm: Storm, m: Member, onProgress?: (fraction: number) => void): MemberResult {
  const ground = m.relief > 0 && terrain.freeRelief ? { ...terrain, z: withRelief(terrain, m.relief, m.reliefSeed) } : terrain;
  const flood = new Flood(ground, { roughness: m.roughness });
  flood.drainMmH = base.drainMmH * m.drain;
  flood.infiltrationMmH = base.infiltrationMmH * m.infiltration;
  flood.pumpQ = base.pumpM3s * m.pump;
  flood.wet.fill(m.wetness);
  const end = (storm.durationMin + RECESSION_MIN) * 60;
  for (let t = 0; t < end; t += CHUNK_S) {
    const dt = Math.min(CHUNK_S, end - t);
    // midpoint value: exact for the straight pieces of the storm, whose corners fall on chunk ends
    flood.step(dt, rainAt(t + dt / 2, storm) * m.rain);
    onProgress?.((t + dt) / end);
  }
  return { peak: flood.peak, massError: flood.massError() };
}
