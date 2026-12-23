/** Viewer-side mapping formulas.  They replicate simulation-core/viz_contract.py (DOC-02 section 18) and are cross-checked by a test there. */

export const MAX_MARKERS_PER_CELL = 6;
export const VERTICAL_EXAGGERATION = 40;

/** 18.3: 0 if the count is ~0, else max(1, round(theta * max)) with JavaScript Math.round (half rounds up); a bounded visual encoding, not a vehicle count. */
export function markerCount(occupancyRatio: number, countPcu: number, maxMarkers = MAX_MARKERS_PER_CELL, eps = 1e-9): number {
  if (!Number.isFinite(occupancyRatio) || occupancyRatio < 0 || occupancyRatio > 1) throw new RangeError("occupancy_ratio must lie in [0, 1]");
  if (!Number.isFinite(countPcu) || countPcu < 0) throw new RangeError("count_pcu must be finite and >= 0");
  if (countPcu <= eps) return 0;
  return Math.min(maxMarkers, Math.max(1, Math.floor(occupancyRatio * maxMarkers + 0.5)));
}

/** 18.4: display height of the water surface. */
export function floodDisplayHeight(depthM: number, exaggeration = VERTICAL_EXAGGERATION): number {
  if (!Number.isFinite(depthM) || depthM < 0) throw new RangeError("depth must be finite and >= 0");
  return depthM * exaggeration;
}

/** Speed ratio -> colour (0 = jam red, 1 = free-flow green), returned as [r, g, b] in 0..1. */
export function congestionColour(ratio: number): [number, number, number] {
  const r = Math.max(0, Math.min(1, ratio));
  if (r < 0.5) {
    const u = r / 0.5;
    return [0.86, 0.18 + 0.62 * u, 0.15]; // red -> amber
  }
  const u = (r - 0.5) / 0.5;
  return [0.86 - 0.66 * u, 0.8 + 0.02 * u, 0.15 + 0.2 * u]; // amber -> green
}

const YELLOW: [number, number, number] = [0.95, 0.8, 0.18];
const ORANGE: [number, number, number] = [0.95, 0.48, 0.12];
const RED: [number, number, number] = [0.86, 0.12, 0.12];

/** Road paint from the speed ratio v / v_free: dark asphalt while flowing (>= 0.9), then yellow -> orange -> red as the road jams. */
export function congestionPaint(ratio: number, asphalt: [number, number, number]): [number, number, number] {
  const r = Math.max(0, Math.min(1, ratio));
  const t = Math.max(0, Math.min(1, (0.9 - r) / 0.7)); // 0 at 0.9, 1 at 0.2
  const mix = (a: [number, number, number], b: [number, number, number], u: number): [number, number, number] => [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u];
  if (t < 0.4) return mix(asphalt, YELLOW, t / 0.4);
  if (t < 0.7) return mix(YELLOW, ORANGE, (t - 0.4) / 0.3);
  return mix(ORANGE, RED, (t - 0.7) / 0.3);
}
