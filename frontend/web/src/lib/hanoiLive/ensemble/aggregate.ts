/** Turns the peak depths of the members into exceedance shares per cell and area statistics. */
import type { Terrain } from "../environment/terrain";

/** Depth limits of the two maps (m); 10 cm is also the flooded-area limit of the live statistics. */
export const THRESHOLDS_M = [0.1, 0.3] as const;
export type ThresholdIndex = 0 | 1;

export interface AreaSummary {
  members: number;
  /** flooded area (land cells whose peak depth exceeds the limit) across the members, km2 */
  minKm2: number;
  medianKm2: number;
  maxKm2: number;
  /** area of the cells that flood in at least 90 / 50 / 10 % of the members, km2 */
  p90Km2: number;
  p50Km2: number;
  p10Km2: number;
}

export function median(values: readonly number[]): number {
  if (!values.length) return NaN;
  const s = [...values].sort((a, b) => a - b);
  const h = s.length >> 1;
  return s.length % 2 ? s[h]! : (s[h - 1]! + s[h]!) / 2;
}

function ranks(v: readonly number[]): number[] {
  const order = v.map((_, i) => i).sort((a, b) => v[a]! - v[b]!);
  const out = new Array<number>(v.length);
  for (let i = 0; i < order.length; ) {
    let j = i;
    while (j + 1 < order.length && v[order[j + 1]!] === v[order[i]!]) j++;
    for (let k = i; k <= j; k++) out[order[k]!] = (i + j) / 2; // ties share the mean rank
    i = j + 1;
  }
  return out;
}

/** Spearman rank correlation; 0 when either side is constant. */
export function rankCorrelation(x: readonly number[], y: readonly number[]): number {
  const n = Math.min(x.length, y.length);
  if (n < 2) return 0;
  const rx = ranks(x.slice(0, n));
  const ry = ranks(y.slice(0, n));
  const mean = (n - 1) / 2;
  let sxy = 0;
  let sxx = 0;
  let syy = 0;
  for (let i = 0; i < n; i++) {
    sxy += (rx[i]! - mean) * (ry[i]! - mean);
    sxx += (rx[i]! - mean) ** 2;
    syy += (ry[i]! - mean) ** 2;
  }
  return sxx > 0 && syy > 0 ? sxy / Math.sqrt(sxx * syy) : 0;
}

/** |rho| above which n samples differ from "no relation" at about the 5 % level (t approximation; meant for n >= 8). */
export function criticalRho(n: number): number {
  const dof = n - 2;
  if (dof < 2) return 1;
  const t = 1.96 + 2.4 / dof + 2.5 / (dof * dof);
  return t / Math.sqrt(dof + t * t);
}

export class EnsembleAggregate {
  members = 0;
  /** flooded area of each member in the order added, km2, per threshold */
  readonly areasKm2: [number[], number[]] = [[], []];
  private readonly counts: [Uint16Array, Uint16Array];
  private readonly terrain: Terrain;

  constructor(terrain: Terrain) {
    this.terrain = terrain;
    this.counts = [new Uint16Array(terrain.grid.n), new Uint16Array(terrain.grid.n)];
  }

  add(peak: Float32Array): void {
    const { grid, water } = this.terrain;
    if (peak.length !== grid.n) throw new RangeError(`EnsembleAggregate.add: ${peak.length} cells, expected ${grid.n}`);
    const wet: [number, number] = [0, 0];
    for (let k = 0; k < grid.n; k++) {
      if (water[k]) continue;
      for (const t of [0, 1] as const) {
        if (peak[k]! > THRESHOLDS_M[t]) {
          this.counts[t][k]!++;
          wet[t]++;
        }
      }
    }
    const cellKm2 = (grid.dx * grid.dx) / 1e6;
    this.areasKm2[0].push(wet[0] * cellKm2);
    this.areasKm2[1].push(wet[1] * cellKm2);
    this.members++;
  }

  /** Share of the members in which each cell exceeds the limit (0..1); -1 on permanent water. */
  probability(t: ThresholdIndex): Float32Array {
    const { grid, water } = this.terrain;
    const out = new Float32Array(grid.n);
    for (let k = 0; k < grid.n; k++) out[k] = water[k] ? -1 : this.members ? this.counts[t][k]! / this.members : 0;
    return out;
  }

  summary(t: ThresholdIndex): AreaSummary {
    const areas = this.areasKm2[t];
    const p = this.probability(t);
    const cellKm2 = (this.terrain.grid.dx * this.terrain.grid.dx) / 1e6;
    const atLeast = (share: number): number => {
      let n = 0;
      for (const v of p) if (v >= share - 1e-6) n++;
      return n * cellKm2;
    };
    return {
      members: this.members,
      minKm2: areas.length ? Math.min(...areas) : NaN,
      medianKm2: median(areas),
      maxKm2: areas.length ? Math.max(...areas) : NaN,
      p90Km2: atLeast(0.9),
      p50Km2: atLeast(0.5),
      p10Km2: atLeast(0.1),
    };
  }
}
