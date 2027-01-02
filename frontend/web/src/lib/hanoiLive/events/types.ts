/**
 * Scenario event model.
 *
 * A scenario is a list of timed events.  Every event type is a *plugin* (events/builtin.ts) registered in a registry, so a new kind of
 * disturbance is one object: a numeric parameter schema (which also drives the scenario-builder form and the AI prompt), optional per-instance
 * state created when the event starts, and an `apply` function called every engine step while the event is active.
 *
 * Composition rule: plugins never write the engine directly for continuous effects; they ADD to a `Contribution` that the runner resets
 * every step and commits once (rain adds, wind / fog take the maximum, demand multiplies, closures OR, capacity takes the minimum, ...).
 * Two overlapping events therefore combine deterministically and ending one event cannot undo the effect of another.
 * One-shot physical actions (an accident places obstacles, a tree is felled, a building burns) go through the physics hooks in `start` / `apply`.
 */
import type { LiveEngine } from "../engine";
import type { Rng } from "../rng";
import type { Attractor } from "./state";

export type ParamValue = number | string;

export interface EventField {
  key: string;
  label: string;
  min: number;
  max: number;
  step: number;
  def: number;
  unit?: string;
  help?: string;
}

export interface EventSelect {
  key: string;
  label: string;
  options: { value: string; label: string }[];
  def: string;
}

export type EventCategory = "weather" | "water" | "infrastructure" | "hazard" | "social";

/** A concrete, validated event instance (times in scenario seconds). */
export interface ScenarioEvent {
  type: string;
  t0: number;
  t1: number;
  label: string;
  p: Record<string, ParamValue>;
}

export interface Contribution {
  rain: number; // mm/h, added
  wind: number; // m/s, maximum of the mean wind
  windDir: number | null; // rad, last writer wins
  fog: number; // 0..1, maximum
  heat: number; // deg C anomaly, added
  overflowQ: number; // m3/s, added
  demandMult: number; // multiplied
  metroUtil: number; // added
  power: number; // 0..1, minimum
  shake: number; // ground shaking now, PGA in g, maximum
  pumpsOn: boolean; // AND
  closed: Uint8Array; // per link, OR
  cap: Float32Array; // per link, minimum (1 = unchanged)
  dark: Uint8Array; // per node, OR
  metro: Uint8Array; // per metro line: 0 normal, 1 reduced, 2 suspended (maximum)
  stationHeld: Set<number>; // line * 1000 + station, closed by an event
  attractors: Attractor[];
}

export function makeContribution(nLinks: number, nNodes: number, nLines: number): Contribution {
  return {
    rain: 0, wind: 0, windDir: null, fog: 0, heat: 0, overflowQ: 0, demandMult: 1, metroUtil: 0, power: 1, shake: 0, pumpsOn: true,
    closed: new Uint8Array(nLinks), cap: new Float32Array(nLinks).fill(1), dark: new Uint8Array(nNodes), metro: new Uint8Array(nLines), stationHeld: new Set(), attractors: [],
  };
}

export function resetContribution(k: Contribution): void {
  k.rain = 0;
  k.wind = 0;
  k.windDir = null;
  k.fog = 0;
  k.heat = 0;
  k.overflowQ = 0;
  k.demandMult = 1;
  k.metroUtil = 0;
  k.power = 1;
  k.shake = 0;
  k.pumpsOn = true;
  k.closed.fill(0);
  k.cap.fill(1);
  k.dark.fill(0);
  k.metro.fill(0);
  k.stationHeld.clear();
  k.attractors.length = 0;
}

export interface RunCtx {
  e: LiveEngine;
  /** random stream of this event instance (forked from the scenario seed), so a scenario is reproducible */
  rng: Rng;
  /** scenario time (s) */
  t: number;
  log(msg: string): void;
}

export interface EventPlugin<S = undefined> {
  type: string;
  title: string;
  icon: string;
  category: EventCategory;
  blurb: string;
  fields: EventField[];
  selects?: EventSelect[];
  defaultDurationS: number;
  /** seconds after t1 during which the event still acts (e.g. a river keeps flowing while it recedes) */
  tailS?(ev: ScenarioEvent): number;
  /** reshape a foreign record (replay-style keys, units) into canonical field keys before validation */
  normalize?(raw: Record<string, unknown>): Record<string, unknown>;
  start?(c: RunCtx, ev: ScenarioEvent): S;
  apply(c: RunCtx, ev: ScenarioEvent, s: S, k: Contribution, dt: number): void;
  end?(c: RunCtx, ev: ScenarioEvent, s: S): void;
}

/** Type-erased view stored in the registry. */
export interface AnyPlugin {
  type: string;
  title: string;
  icon: string;
  category: EventCategory;
  blurb: string;
  fields: EventField[];
  selects: EventSelect[];
  defaultDurationS: number;
  tailS(ev: ScenarioEvent): number;
  normalize(raw: Record<string, unknown>): Record<string, unknown>;
  start(c: RunCtx, ev: ScenarioEvent): unknown;
  apply(c: RunCtx, ev: ScenarioEvent, s: unknown, k: Contribution, dt: number): void;
  end(c: RunCtx, ev: ScenarioEvent, s: unknown): void;
}
