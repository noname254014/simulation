/**
 * NeuralOrchestrator: the "brain behind the city".  Every `intervalS` simulated seconds it
 *   1. observes the city (16 features),
 *   2. asks the policy (trained MLP, or the expert rule as fallback, or nothing) for 8 control values in [0, 1],
 *   3. optionally blends in a hint from the external AI (already validated, see ai/directive.ts),
 *   4. passes the result through a SAFETY SHIELD (range clamp, rate limit, hard rules) and
 *   5. writes it into the engine with `setControl`.
 * Mode "off" applies the neutral control (the baseline every benchmark compares against).
 * The shield is the only path to the engine, so neither a bad network nor a bad external hint can push the city outside the documented envelope
 * (shielded RL, Alshiekh et al. 2018, in its simplest static form).
 */
import type { Control, LiveEngine } from "../engine";
import { NEUTRAL_CONTROL } from "../engine";
import { extractFeatures, stormLevel } from "./features";
import { Mlp, type WeightsFile } from "./mlp";
import { CONTROL_SPECS, clamp, fromU, toU } from "./specs";
import { DEFAULT_THETA, teacherControl, type Theta } from "./teacher";

export type OrchMode = "off" | "teacher" | "nn";

export interface Hint {
  /** desired values in control units (only the keys present are blended) */
  control: Partial<Control>;
  /** blend weight in [0, 1]: 0 = ignore, 1 = take the hint */
  weight: number;
  /** simulated time at which the hint expires */
  until: number;
  source: string;
}

export interface Decision {
  t: number;
  mode: OrchMode;
  features: number[];
  proposed: Control;
  applied: Control;
  shield: string[];
  hint: string | null;
}

export interface ShieldContext {
  prev: Control;
  storm: number;
  rain: number;
  signalsDark: number;
}

/** The static safety layer.  Returns the control to apply and the list of rules that fired (for the monitoring panel). */
export function shield(proposed: Control, ctx: ShieldContext): { control: Control; fired: string[] } {
  const fired: string[] = [];
  const c = { ...NEUTRAL_CONTROL } as Control;
  for (const s of CONTROL_SPECS) {
    let v = proposed[s.key];
    if (!Number.isFinite(v)) {
      v = s.neutral;
      fired.push(`${s.key}:non-finite`);
    }
    v = clamp(v, s.lo, s.hi);
    const step = s.maxStep * (s.hi - s.lo);
    const p = ctx.prev[s.key];
    if (Math.abs(v - p) > step) {
      v = p + Math.sign(v - p) * step;
      fired.push(`${s.key}:rate-limit`);
    }
    c[s.key] = v;
  }
  if (ctx.signalsDark > 0.2 && (c.cycleMult !== 1 || c.adaptGain !== 1)) {
    c.cycleMult = 1;
    c.adaptGain = 1;
    fired.push("blackout:signals-dark");
  }
  if (ctx.storm < 0.9 && c.demandThrottle < 0.15) {
    c.demandThrottle = 0.15;
    fired.push("demand:floor");
  }
  if (ctx.storm < 0.05 && ctx.rain < 1) {
    if (c.demandThrottle < 0.9) {
      c.demandThrottle = 0.9;
      fired.push("clear-weather:no-throttle");
    }
    if (c.riskAversion > 1.1) {
      c.riskAversion = 1.1;
      fired.push("clear-weather:no-risk-aversion");
    }
    if (c.shelterBoost > 1.1) {
      c.shelterBoost = 1.1;
      fired.push("clear-weather:no-shelter");
    }
  }
  return { control: c, fired };
}

export class NeuralOrchestrator {
  mode: OrchMode = "off";
  intervalS = 15;
  theta: Theta = { ...DEFAULT_THETA };
  mlp: Mlp | null = null;
  weightsMeta: Record<string, unknown> | null = null;
  last: Decision | null = null;
  readonly history: Decision[] = [];
  hint: Hint | null = null;
  private nextT = 0;
  private prev: Control = { ...NEUTRAL_CONTROL };
  private readonly f = new Float64Array(16);
  private mix: { beta: number; state: number } | null = null;

  /** DAgger-style mixing for data collection: with probability `beta` the teacher's proposal is executed instead of the student's. */
  setMix(beta: number, seed: number): void {
    this.mix = { beta, state: (seed >>> 0) || 1 };
  }

  private rand(): number {
    const m = this.mix!;
    m.state = (Math.imul(m.state, 1664525) + 1013904223) >>> 0;
    return m.state / 4294967296;
  }

  /** The teacher's normalised action for a feature vector (the regression target of behaviour cloning). */
  teacherLabel(f: ArrayLike<number>, theta: Theta = this.theta): number[] {
    return toU(teacherControl(f, theta));
  }

  loadWeights(j: WeightsFile): void {
    this.mlp = Mlp.fromJSON(j);
    this.weightsMeta = j.meta ?? null;
  }

  setHint(h: Hint | null): void {
    this.hint = h;
  }

  reset(): void {
    this.nextT = 0;
    this.prev = { ...NEUTRAL_CONTROL };
    this.last = null;
    this.history.length = 0;
  }

  /** Proposal of the active policy for the given features (control units), before hints and shield. */
  propose(f: ArrayLike<number>): Control {
    if (this.mode === "nn" && this.mlp) {
      if (this.mix && this.rand() < this.mix.beta) return teacherControl(f, this.theta);
      return fromU(this.mlp.forward(f));
    }
    if (this.mode === "teacher" || this.mode === "nn") return teacherControl(f, this.theta);
    return { ...NEUTRAL_CONTROL };
  }

  /** Call once per engine step (cheap: it only acts every `intervalS`). */
  step(e: LiveEngine): void {
    if (e.t < this.nextT) return;
    this.nextT = e.t + this.intervalS;
    extractFeatures(e, this.f);
    const w = e.environment.weather;
    const storm = stormLevel(w.rainMmH, w.wind);
    let proposed = this.propose(this.f);
    let hintSrc: string | null = null;
    if (this.mode !== "off" && this.hint && e.t < this.hint.until && this.hint.weight > 0) {
      const wgt = clamp(this.hint.weight, 0, 1);
      const u = toU(proposed);
      const uh = toU({ ...proposed, ...this.hint.control } as Control);
      const mixed = u.map((x, i) => (1 - wgt) * x + wgt * uh[i]!);
      proposed = fromU(mixed);
      hintSrc = this.hint.source;
    } else if (this.hint && e.t >= this.hint.until) this.hint = null;
    const { control, fired } = this.mode === "off" ? { control: { ...NEUTRAL_CONTROL } as Control, fired: [] as string[] } : shield(proposed, { prev: this.prev, storm, rain: w.rainMmH, signalsDark: this.f[14]! });
    this.prev = control;
    e.setControl(control);
    const d: Decision = { t: e.t, mode: this.mode, features: Array.from(this.f), proposed, applied: control, shield: fired, hint: hintSrc };
    this.last = d;
    this.history.push(d);
    if (this.history.length > 240) this.history.shift();
  }
}
