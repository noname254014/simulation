/**
 * Earthquake ground shaking and building damage for what-if scenarios.  A screening model, not a risk assessment of Hanoi:
 *
 *   ground motion  median PGA of Akkar & Bommer (2010, Seismol. Res. Lett. 81:195), fitted to Europe and the Middle East, for a
 *                  strike-slip source (the style of the Red River fault); coefficients as implemented in OpenQuake.  Valid for
 *                  Mw 5-7.6 and Joyner-Boore distance up to 100 km; smaller magnitudes are extrapolations.
 *   fragility      Hazus v5.1 "equivalent PGA" medians, pre-code (low-code for towers), beta = 0.4, and the Hazus share of
 *                  completely damaged buildings that collapse; values as distributed in NHERI SimCenter's DamageAndLossModelLibrary.
 *   spectrum shape those medians assume the spectrum of a large (about M7) western-US earthquake; `spectrumShapeFactor` converts
 *                  them for the scenario's magnitude and distance as HAZUS Earthquake Technical Manual 6.1 section 5.4.3 describes.
 *
 * Not modelled: local soil amplification beyond the site class, the spatial correlation of ground motion, cumulative damage by
 * aftershocks, casualties.  The building class of each house is an assumption (no inventory of the area is available).
 */

export type SiteClass = "soft" | "stiff" | "rock";

const AB = { b1: 1.43525, b2: 0.74866, b3: -0.0652, b4: -2.7295, b5: 0.25139, b6: 7.74959, b7: 0.0832, b8: 0.00766 };
/** standard deviations of log10(PGA): between earthquakes (tau) and within one earthquake (phi) */
export const TAU_LOG10 = 0.1056;
export const PHI_LOG10 = 0.2611;
const G = 9.80665;

/** Median peak ground acceleration [g] at Joyner-Boore distance `rjbKm`, strike-slip mechanism. */
export function medianPgaG(mw: number, rjbKm: number, site: SiteClass): number {
  const y = AB.b1 + AB.b2 * mw + AB.b3 * mw * mw + (AB.b4 + AB.b5 * mw) * Math.log10(Math.hypot(rjbKm, AB.b6)) + (site === "soft" ? AB.b7 : site === "stiff" ? AB.b8 : 0);
  return 10 ** (y - 2) / G; // the regression is in cm/s2
}

/** PGA of one event: `epsilon` between-event standard deviations above (or below) the median. */
export function eventPgaG(mw: number, rjbKm: number, site: SiteClass, epsilon: number): number {
  return medianPgaG(mw, rjbKm, site) * 10 ** (epsilon * TAU_LOG10);
}

/** Modified Mercalli intensity from PGA (Wald et al. 1999, California; meant for MMI V-VIII, clipped to I-X here). */
export function mmiFromPga(pgaG: number): number {
  return Math.min(10, Math.max(1, 3.66 * Math.log10(Math.max(1e-6, pgaG) * G * 100) - 1.66));
}

export type BuildingClass = "URM-L" | "URM-M" | "C3-L" | "C3-M" | "C1-H";

/** Hazus medians [g] for slight, moderate, extensive, complete damage; share of "complete" that collapses. */
export const FRAGILITY: Record<BuildingClass, { label: string; median: [number, number, number, number]; collapse: number }> = {
  "URM-L": { label: "nhà gạch không khung, 1-2 tầng (URML, pre-code)", median: [0.13, 0.17, 0.26, 0.37], collapse: 0.15 },
  "URM-M": { label: "nhà gạch không khung, từ 3 tầng (URMM, pre-code)", median: [0.09, 0.13, 0.21, 0.38], collapse: 0.15 },
  "C3-L": { label: "khung bê tông chèn gạch, thấp tầng (C3L, pre-code)", median: [0.1, 0.14, 0.21, 0.35], collapse: 0.15 },
  "C3-M": { label: "khung bê tông chèn gạch, 4-7 tầng (C3M, pre-code)", median: [0.09, 0.14, 0.25, 0.41], collapse: 0.13 },
  "C1-H": { label: "khung bê tông cao tầng (C1H, low-code)", median: [0.1, 0.15, 0.27, 0.44], collapse: 0.05 },
};
export const FRAGILITY_BETA = 0.4;

/** Assumed class from the number of floors; `u` in [0, 1) decides between unreinforced masonry and a frame for low houses. */
export function classify(floors: number, u: number, masonryShare: number): BuildingClass {
  if (floors >= 8) return "C1-H";
  if (floors >= 4) return "C3-M";
  if (u >= masonryShare) return "C3-L";
  return floors >= 3 ? "URM-M" : "URM-L";
}

function normCdf(x: number): number {
  const s = x < 0 ? -1 : 1;
  const a = Math.abs(x) / Math.SQRT2;
  const t = 1 / (1 + 0.3275911 * a);
  const y = 1 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-a * a);
  return 0.5 * (1 + s * y);
}

/**
 * P(damage state >= k), k = 1..4, for a building of class `cls` when the event's median shaking is `pgaG`.  The within-event scatter of
 * the ground motion is folded into the dispersion (each building draws its own shaking; neighbours are not correlated).
 */
export function exceedance(pgaG: number, cls: BuildingClass, shape = 1): [number, number, number, number] {
  const beta = Math.hypot(FRAGILITY_BETA, PHI_LOG10 * Math.LN10);
  const out = FRAGILITY[cls].median.map((m) => (pgaG > 0 ? normCdf(Math.log(pgaG / (m * shape)) / beta) : 0)) as [number, number, number, number];
  // published medians of neighbouring states are close: keep the probabilities ordered
  for (let k = 1; k < 4; k++) out[k] = Math.min(out[k]!, out[k - 1]!);
  return out;
}

/** HAZUS Table 5-35: ratio of PGA to 1-second spectral acceleration on western-US rock, rows 10/20/40/80 km, columns M5..M8. */
const SHAPE_KM = [10, 20, 40, 80];
const SHAPE_RATIO = [
  [3.8, 2.1, 1.5, 0.85],
  [3.3, 1.8, 1.2, 0.85],
  [2.9, 1.6, 1.05, 0.8],
  [3.2, 1.7, 1.0, 0.75],
];

/**
 * Factor on the fragility medians for a quake of magnitude `mw` at `rKm`: (PGA/SA1 s) of the scenario over 1.5, the value the medians
 * were made for.  A smaller quake carries less long-period motion, so the same damage needs a higher PGA.  Linear in magnitude and
 * log distance, held at the table's edges (below M5 this overstates the damage).  The manual's site-class correction is not applied.
 */
export function spectrumShapeFactor(mw: number, rKm: number): number {
  const m = Math.min(8, Math.max(5, mw)) - 5;
  const i = Math.min(2, Math.floor(m));
  const r = Math.min(80, Math.max(10, rKm));
  const j = r >= 40 ? 2 : r >= 20 ? 1 : 0;
  const w = Math.log(r / SHAPE_KM[j]!) / Math.log(2);
  const at = (row: number): number => SHAPE_RATIO[row]![i]! + (m - i) * (SHAPE_RATIO[row]![i + 1]! - SHAPE_RATIO[row]![i]!);
  return (at(j) + w * (at(j + 1) - at(j))) / 1.5;
}

/** Damage state 0..4 of one building for a uniform draw `u` (monotone in the shaking for a fixed draw). */
export function damageState(p: readonly number[], u: number): 0 | 1 | 2 | 3 | 4 {
  let ds = 0;
  while (ds < 4 && u < p[ds]!) ds++;
  return ds as 0 | 1 | 2 | 3 | 4;
}
