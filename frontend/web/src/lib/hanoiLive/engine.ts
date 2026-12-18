/**
 * LiveEngine: deterministic, DOM-free simulation of the calm living city.
 *
 *   step(dt):  signals.update -> agents.step (departures, spawns, walkers) -> traffic.step -> metro.step
 *
 * Inputs from outside the core loop (all clamped / validated by their producers):
 *   - `ctrl`: the neural orchestrator's current outputs (cycle multiplier, adaptive-split gain, speed factor, demand throttle, metro bias),
 *   - `env`: weather seen by the agents (rain intensity, wind); the environment / physics modules (M3) write it.
 * The same engine runs in the browser (viewer) and under `tsx` (tests, benchmark): nothing here touches the DOM or the wall clock.
 */
import type { CityBundle } from "../hanoiCity/types";
import { Agents, type StepCtx } from "./agents";
import { computeKpi, type Kpi } from "./kpi";
import { Metro } from "./metro";
import { cloneParams, type Params } from "./params";
import { Rng } from "./rng";
import { Router } from "./routing";
import { Signals } from "./signals";
import { Traffic } from "./traffic";
import { World } from "./world";

export interface Control {
  cycleMult: number; // [0.7, 1.5]
  adaptGain: number; // [0, 2]
  speedFactor: number; // [0.5, 1]
  demandThrottle: number; // [0, 1]
  metroBias: number; // [-1, 1]
}

export interface Env {
  rainMmH: number;
  windMps: number;
}

export const NEUTRAL_CONTROL: Control = { cycleMult: 1, adaptGain: 1, speedFactor: 1, demandThrottle: 1, metroBias: 0 };

export class LiveEngine {
  readonly params: Params;
  readonly world: World;
  readonly rng: Rng;
  readonly router: Router;
  readonly signals: Signals;
  readonly traffic: Traffic;
  readonly metro: Metro;
  readonly agents: Agents;
  readonly ctrl: Control = { ...NEUTRAL_CONTROL };
  readonly env: Env = { rainMmH: 0, windMps: 2 };
  t = 0;

  constructor(bundle: CityBundle, params: Params, world?: World) {
    this.params = cloneParams(params);
    this.world = world ?? new World(bundle);
    this.rng = new Rng(this.params.seed);
    this.router = new Router(this.world);
    this.signals = new Signals(this.world, this.params, this.rng);
    this.traffic = new Traffic(this.world, this.params, this.signals, this.router, this.rng);
    this.metro = new Metro(this.world, this.params, this.rng);
    this.agents = new Agents(this.world, this.params, this.rng, this.router, this.traffic, this.metro, this.signals);
  }

  hour(): number {
    return (this.params.clockStartH + this.t / 3600) % 24;
  }

  setControl(c: Partial<Control>): void {
    Object.assign(this.ctrl, c);
    this.signals.cycleMult = this.ctrl.cycleMult;
    this.signals.adaptGain = this.ctrl.adaptGain;
  }

  step(dt = 0.5): void {
    const rain = this.env.rainMmH;
    const wet = 1 - 0.25 * Math.min(1, rain / 40);
    this.traffic.speedMul.fill(this.ctrl.speedFactor * wet);
    this.signals.update(this.t, (l) => this.traffic.queue[l]!);
    const ctx: StepCtx = {
      t: this.t, hour: this.hour(), rainMmH: rain, demandThrottle: this.ctrl.demandThrottle, metroBias: this.ctrl.metroBias, walkSpeedFactor: 1 - 0.1 * Math.min(1, rain / 30),
    };
    this.agents.step(ctx, dt);
    this.traffic.step(this.t, dt);
    this.metro.step(this.t, dt);
    this.t += dt;
  }

  kpi(): Kpi {
    return computeKpi(this);
  }
}
