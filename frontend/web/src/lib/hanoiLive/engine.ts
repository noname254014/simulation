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
import { Environment } from "./environment/environment";
import { makeScenarioInputs, type ScenarioInputs } from "./events/state";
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
  metroDwellMult: number; // [0.7, 1.5]
  riskAversion: number; // [0.5, 2]
  shelterBoost: number; // [0.5, 2]
}

export interface Env {
  rainMmH: number;
  windMps: number;
}

export const NEUTRAL_CONTROL: Control = { cycleMult: 1, adaptGain: 1, speedFactor: 1, demandThrottle: 1, metroBias: 0, metroDwellMult: 1, riskAversion: 1, shelterBoost: 1 };

export class LiveEngine {
  readonly params: Params;
  readonly world: World;
  readonly rng: Rng;
  readonly router: Router;
  readonly signals: Signals;
  readonly traffic: Traffic;
  readonly metro: Metro;
  readonly agents: Agents;
  readonly environment: Environment;
  readonly ctrl: Control = { ...NEUTRAL_CONTROL };
  readonly env: Env = { rainMmH: 0, windMps: 2 };
  /** inputs written by the scenario runner (events); neutral by default */
  readonly scn: ScenarioInputs;
  t = 0;
  /** stations kept closed by a scenario event, key = line * 1000 + station (the flood coupling must not re-open them) */
  readonly heldStations = new Set<number>();
  private metroAcc = 0;

  constructor(bundle: CityBundle, params: Params, world?: World) {
    this.params = cloneParams(params);
    this.world = world ?? new World(bundle);
    this.scn = makeScenarioInputs(this.world.links.length);
    this.rng = new Rng(this.params.seed);
    this.router = new Router(this.world);
    this.signals = new Signals(this.world, this.params, this.rng);
    this.traffic = new Traffic(this.world, this.params, this.signals, this.router, this.rng);
    this.metro = new Metro(this.world, this.params, this.rng);
    this.environment = new Environment(this.world, this.params, this.rng, this.signals, this.traffic);
    this.agents = new Agents(this.world, this.params, this.rng, this.router, this.traffic, this.metro, this.signals);
  }

  hour(): number {
    return (this.params.clockStartH + this.t / 3600) % 24;
  }

  setControl(c: Partial<Control>): void {
    Object.assign(this.ctrl, c);
    this.signals.cycleMult = this.ctrl.cycleMult;
    this.signals.adaptGain = this.ctrl.adaptGain;
    this.metro.dwellMult = this.ctrl.metroDwellMult;
  }

  step(dt = 0.5): void {
    const env = this.environment;
    env.step(dt, this.t);
    this.env.rainMmH = env.weather.rainMmH;
    this.env.windMps = env.weather.wind;
    const wet = 1 - 0.25 * Math.min(1, this.env.rainMmH / 40) - 0.2 * env.weather.fog;
    const sm = this.traffic.speedMul;
    for (let l = 0; l < sm.length; l++) sm[l] = this.ctrl.speedFactor * wet * env.surface.speedFactor(l) * this.scn.capMul[l]!;
    this.signals.update(this.t, (l) => this.traffic.queue[l]!);
    const ctx: StepCtx = {
      t: this.t, hour: this.hour(), rainMmH: this.env.rainMmH, demandThrottle: this.ctrl.demandThrottle, scnDemand: this.scn.demandMult, metroBias: this.ctrl.metroBias + this.scn.metroUtil, attractors: this.scn.attractors, riskAversion: this.ctrl.riskAversion, shelterBoost: this.ctrl.shelterBoost,
      walkSpeedFactor: 1, groundFactor: (x, y) => env.groundFactor(x, y), windMps: env.weather.wind,
    };
    this.agents.step(ctx, dt);
    this.traffic.step(this.t, dt);
    this.metro.step(this.t, dt);
    this.metroAcc += dt;
    if (this.metroAcc >= 2) {
      this.metroAcc = 0;
      this.floodMetro();
    }
    this.t += dt;
  }

  /** Underground stations flood: a station whose platform is under > 0.15 m of water closes (trains skip it); it re-opens below 0.05 m. */
  private floodMetro(): void {
    const w = this.world;
    for (let li = 0; li < w.metro.length; li++) {
      const L = w.metro[li]!;
      L.stations.forEach((st, si) => {
        if (st.mode !== "underground") return;
        const d = this.environment.depthAt(st.x, st.y);
        const closed = this.metro.lines[li]!.stationClosed[si]!;
        if (!closed && d > 0.15) this.metro.setStationClosed(li, si, true);
        else if (closed && d < 0.05 && !this.heldStations.has(li * 1000 + si)) this.metro.setStationClosed(li, si, false);
      });
    }
  }

  kpi(): Kpi {
    return computeKpi(this);
  }
}
