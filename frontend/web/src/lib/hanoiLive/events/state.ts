/**
 * Scenario inputs of the engine: everything an event may change that is not already a physical state of the environment.
 *
 * These are plain data owned by `LiveEngine.scn`; the scenario runner (events/scenario.ts) is the only writer.  With the defaults below the
 * engine behaves exactly as the calm city (so every benchmark / training run that never touches them is unchanged).
 */

/** A spatial attraction (weight > 1) or repulsion (weight < 1) on destination choice: candidate buildings within `r` metres of (x, y). */
export interface Attractor {
  x: number;
  y: number;
  r: number;
  weight: number;
}

export interface ScenarioInputs {
  /** multiplies the departure rate of agents (pedestrian activity, surge, heat); 1 = calm */
  demandMult: number;
  /** additive utility of the metro mode (log of the metro demand factor) */
  metroUtil: number;
  /** spatial attractors for destination choice */
  attractors: Attractor[];
  /** per-link multiplier of the free-flow speed (capacity reduction of lane closures); 1 = unchanged */
  capMul: Float32Array;
  /** electric power available to street lighting / building lights, 0..1 */
  power: number;
  /** strength of the ground shaking right now, peak ground acceleration in g (0 = still) */
  shake: number;
}

export function makeScenarioInputs(nLinks: number): ScenarioInputs {
  return { demandMult: 1, metroUtil: 0, attractors: [], capMul: new Float32Array(nLinks).fill(1), power: 1, shake: 0 };
}

export function resetScenarioInputs(s: ScenarioInputs): void {
  s.demandMult = 1;
  s.metroUtil = 0;
  s.attractors.length = 0;
  s.capMul.fill(1);
  s.power = 1;
  s.shake = 0;
}
