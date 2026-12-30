/**
 * Design of a flood ensemble: one design storm, many plausible versions of what we do not know about the city.
 *
 * Every range below is an ASSUMPTION (label U), not a fitted distribution: the model is uncalibrated and the city and its DEM are
 * synthetic.  A "probability" from this ensemble is therefore the share of these assumed scenarios in which a cell floods, not the
 * chance that a real street floods.  Samples are drawn by Latin hypercube (McKay, Beckman & Conover 1979, Technometrics 21): each
 * factor's range is cut into N equal strata and every stratum is used exactly once, so even a small N covers every range.
 */
import { Rng } from "../rng";

export interface Storm {
  totalMm: number; // rain depth of the design storm, before the ensemble's rain multiplier
  durationMin: number;
}

/** Simulated time after the rain stops, so that water can still run into the low spots. */
export const RECESSION_MIN = 15;
/** Same shape and cap as the "rain" scenario event: ramps of 20 % of the duration, peak intensity at most 250 mm/h. */
export const PEAK_CAP_MMH = 250;

const rampS = (s: Storm): number => Math.max(30, 0.2 * s.durationMin * 60);

export function peakMmH(s: Storm): number {
  return Math.min(PEAK_CAP_MMH, (s.totalMm * 3600) / Math.max(60, s.durationMin * 60 - rampS(s)));
}

/** Rain depth actually delivered (less than asked for when the peak cap applies). */
export function deliveredMm(s: Storm): number {
  return (peakMmH(s) * (s.durationMin * 60 - rampS(s))) / 3600;
}

/** Rain intensity (mm/h) `t` seconds after the storm starts. */
export function rainAt(t: number, s: Storm): number {
  const d = s.durationMin * 60;
  if (t < 0 || t > d) return 0;
  return peakMmH(s) * Math.max(0, Math.min(1, t / rampS(s), (d - t) / rampS(s)));
}

export type FactorKey = "rain" | "drain" | "infiltration" | "roughness" | "pump" | "wetness" | "relief";

export interface Factor {
  key: FactorKey;
  label: string;
  lo: number;
  hi: number;
  /** "x": multiplies the value the city uses now; "abs": the share itself (0..1); "m": metres */
  kind: "x" | "abs" | "m";
}

export const FACTORS: readonly Factor[] = [
  { key: "rain", label: "Lượng mưa", lo: 0.75, hi: 1.25, kind: "x" },
  { key: "drain", label: "Năng lực cống", lo: 0.5, hi: 1.1, kind: "x" },
  { key: "infiltration", label: "Thấm của đất", lo: 0.5, hi: 1.5, kind: "x" },
  { key: "roughness", label: "Độ nhám mặt đất", lo: 0.7, hi: 1.4, kind: "x" },
  { key: "pump", label: "Công suất bơm", lo: 0.5, hi: 1, kind: "x" },
  { key: "wetness", label: "Đất ẩm sẵn", lo: 0.1, hi: 0.7, kind: "abs" },
];

/** Only for a city without elevation data: how uneven the unknown ground may be (amplitude, label U). */
export const RELIEF_FACTOR: Factor = { key: "relief", label: "Gồ ghề mặt đất", lo: 0.05, hi: 0.4, kind: "m" };

export function factorsFor(unknownRelief: boolean): readonly Factor[] {
  return unknownRelief ? [...FACTORS, RELIEF_FACTOR] : FACTORS;
}

/** One value per factor plus the seed of the member's relief pattern (used when `relief` > 0). */
export type Member = Record<FactorKey, number> & { reliefSeed: number };

/** The city exactly as configured (0.25 is the flood solver's initial soil saturation). */
export const NOMINAL: Readonly<Member> = { rain: 1, drain: 1, infiltration: 1, roughness: 1, pump: 1, wetness: 0.25, relief: 0, reliefSeed: 1 };

export function sampleMembers(n: number, seed: number, factors: readonly Factor[] = FACTORS): Member[] {
  if (!Number.isInteger(n) || n < 1) throw new RangeError(`sampleMembers: n must be a positive integer, got ${n}`);
  const root = new Rng(seed).fork("ensemble");
  const out: Member[] = Array.from({ length: n }, () => ({ ...NOMINAL }));
  const reliefSeeds = root.fork("relief-seed");
  for (const m of out) m.reliefSeed = 1 + reliefSeeds.int(0x7ffffffe);
  for (const f of factors) {
    const r = root.fork(f.key);
    const strata = Array.from({ length: n }, (_, i) => i);
    for (let i = n - 1; i > 0; i--) {
      const j = r.int(i + 1);
      [strata[i], strata[j]] = [strata[j]!, strata[i]!];
    }
    for (let m = 0; m < n; m++) out[m]![f.key] = f.lo + ((strata[m]! + r.next()) / n) * (f.hi - f.lo);
  }
  return out;
}
