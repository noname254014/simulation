/**
 * Contract between the engine, the neural orchestrator and the Python trainer (`simulation-core/neural_orchestrator.py`).
 * Changing the order or the ranges here changes the meaning of every saved weight file: bump `WEIGHTS_SCHEMA` when you do.
 */
import type { Control } from "../engine";

export const WEIGHTS_SCHEMA = "hanoi-orchestrator-weights/1";
export const N_FEATURES = 16;
export const N_OUTPUTS = 8;
export const LAYERS = [N_FEATURES, 32, 16, N_OUTPUTS] as const;

export const FEATURE_NAMES = [
  "sin_hour", "cos_hour", "rain", "wind", "fog", "speed_ratio", "queue_density", "stalled_share",
  "road_passable", "flooded_area", "metro_waiting", "peds_outdoors", "demand_level", "building_damage", "signals_dark", "stranded",
] as const;

export interface ControlSpec {
  key: keyof Control;
  label: string;
  lo: number;
  hi: number;
  neutral: number;
  /** maximum change per decision (fraction of the range) used by the safety shield */
  maxStep: number;
}

export const CONTROL_SPECS: readonly ControlSpec[] = [
  { key: "cycleMult", label: "Hệ số chu kỳ đèn", lo: 0.7, hi: 1.5, neutral: 1, maxStep: 0.25 },
  { key: "adaptGain", label: "Độ lợi chia pha thích nghi", lo: 0, hi: 2, neutral: 1, maxStep: 0.3 },
  { key: "speedFactor", label: "Hệ số tốc độ khuyến nghị", lo: 0.5, hi: 1, neutral: 1, maxStep: 0.25 },
  { key: "demandThrottle", label: "Điều tiết nhu cầu đi lại", lo: 0, hi: 1, neutral: 1, maxStep: 0.3 },
  { key: "metroBias", label: "Thiên hướng đi metro", lo: -1, hi: 1, neutral: 0, maxStep: 0.3 },
  { key: "metroDwellMult", label: "Hệ số thời gian dừng ga", lo: 0.7, hi: 1.5, neutral: 1, maxStep: 0.25 },
  { key: "riskAversion", label: "Mức tránh rủi ro (ở trong nhà)", lo: 0.5, hi: 2, neutral: 1, maxStep: 0.3 },
  { key: "shelterBoost", label: "Tốc độ trú ẩn", lo: 0.5, hi: 2, neutral: 1, maxStep: 0.3 },
] as const;

export const clamp = (x: number, lo: number, hi: number): number => (x < lo ? lo : x > hi ? hi : x);

/** control value -> normalised [0, 1] (the network's output space) */
export function toU(c: Control): number[] {
  return CONTROL_SPECS.map((s) => clamp((c[s.key] - s.lo) / (s.hi - s.lo), 0, 1));
}

/** normalised [0, 1] -> control values (clamped to the declared ranges) */
export function fromU(u: ArrayLike<number>): Control {
  const c = {} as Record<string, number>;
  CONTROL_SPECS.forEach((s, i) => {
    const v = Number.isFinite(u[i]!) ? u[i]! : (s.neutral - s.lo) / (s.hi - s.lo);
    c[s.key] = s.lo + clamp(v, 0, 1) * (s.hi - s.lo);
  });
  return c as unknown as Control;
}
