/**
 * Expert policy ("teacher"): a smooth, hand-structured feature -> control rule with 10 tunable coefficients `theta`.
 * It plays three roles:
 *   1. the safe fallback when no trained weights are loaded (mode "teacher"),
 *   2. the demonstrator for behaviour cloning / DAgger (the MLP is trained to reproduce it, see `tools/nn_dataset.ts`),
 *   3. the thing the cross-entropy-method tuner optimises (`tools/nn_tune.ts`, in the spirit of Salimans et al. 2017 black-box policy search).
 * All formulas are label-U engineering heuristics, not claims about real Hanoi traffic.
 */
import type { Control } from "../engine";
import { clamp } from "./specs";

export interface Theta {
  cycleLoad: number; // cycleMult  = 1 + a (load - 0.35)
  adaptLoad: number; // adaptGain  = 1 + a load
  speedStorm: number; // speedFactor = 1 - a storm - 0.25 fog
  demandStorm: number; // demandThrottle = 1 - a storm^1.5 - 0.2 (1 - passable)
  metroRain: number; // metroBias = a min(1, rain/40) + 0.4 (1 - passable)
  dwellCrowd: number; // metroDwellMult = 1 - a crowd
  riskStorm: number; // riskAversion = 1 + a storm
  shelterStorm: number; // shelterBoost = 1 + a storm
  floodDemand: number; // extra demand cut per unit of flooded-area feature
  nightRelax: number; // cycleMult reduction at night (light traffic): -a * night
}

/** coefficients tuned by CEM (tools/nn_tune.ts) against benchmark J; label U — tuned on the synthetic city, not on measured data */
export const DEFAULT_THETA: Theta = {
  cycleLoad: 0.8502, adaptLoad: 1.1372, speedStorm: 0.3627, demandStorm: 0.3926, metroRain: -0.2000,
  dwellCrowd: 0.3663, riskStorm: 0.4725, shelterStorm: 0.6319, floodDemand: 0.0834, nightRelax: 0.1444,
};

export const THETA_KEYS = Object.keys(DEFAULT_THETA) as (keyof Theta)[];

/** features (see features.ts) -> control values */
export function teacherControl(f: ArrayLike<number>, th: Theta = DEFAULT_THETA): Control {
  const rain = f[2]! * 100;
  const wind = f[3]! * 40;
  const storm = clamp(Math.max(rain / 60, (wind - 15) / 20), 0, 1);
  const load = clamp(f[6]!, 0, 1.5);
  const passable = f[8]!;
  const night = clamp(-f[0]! * 0.8 - f[1]! * 0.2, 0, 1); // crude: late evening / small hours -> sin(hour) < 0
  return {
    cycleMult: clamp(1 + th.cycleLoad * (load - 0.35) - th.nightRelax * night, 0.7, 1.5),
    adaptGain: clamp(1 + th.adaptLoad * load, 0, 2),
    speedFactor: clamp(1 - th.speedStorm * storm - 0.25 * f[4]!, 0.5, 1),
    demandThrottle: clamp(1 - th.demandStorm * Math.pow(storm, 1.5) - th.floodDemand * f[9]! - 0.2 * (1 - passable), 0, 1),
    metroBias: clamp(th.metroRain * Math.min(1, rain / 40) + 0.4 * (1 - passable), -1, 1),
    metroDwellMult: clamp(1 - th.dwellCrowd * Math.min(1, f[10]!), 0.7, 1.5),
    riskAversion: clamp(1 + th.riskStorm * storm, 0.5, 2),
    shelterBoost: clamp(1 + th.shelterStorm * storm, 0.5, 2),
  };
}
