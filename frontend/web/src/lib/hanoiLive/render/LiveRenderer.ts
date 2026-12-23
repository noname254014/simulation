/**
 * LiveRenderer: connects a `LiveEngine` to the existing `CityScene` (roads, pavement, water, metro structure, camera, controls) and draws the
 * living city on top of it.  The replay layers of `CityScene` are switched off (`setLiveMode(true)`); everything dynamic is drawn here:
 *
 *   LiveBuildings (damage shader) - LiveGround (ground colour + flood surface) - AgentsLayer (cars, motos, buses, people, trains)
 *   PropsLayer (trees, lamps, signs, signals, billboards, debris) - Atmosphere (sky, light, fog, rain, lightning)
 *
 * Time stepping: wall time x speed accumulates into fixed 0.5 s engine steps; at most `budgetMs` of wall time is spent stepping per frame (if the
 * machine cannot keep up the surplus simulated time is dropped and `achievedSpeed` reports the real ratio) so the viewer never freezes.
 * Hooks (`beforeStep`, `afterStep`) let the scenario engine and the neural orchestrator act on the engine without the renderer knowing about them.
 */
import type { CityScene } from "../../hanoiCity/CityScene";
import type { LiveEngine } from "../engine";
import { AgentsLayer } from "./agentsLayer";
import { Atmosphere } from "./atmosphere";
import { LiveBuildings } from "./liveBuildings";
import { LiveGround } from "./liveGround";
import { PropsLayer } from "./propsLayer";

export const STEP_DT = 0.5;

export interface LiveStats {
  fps: number;
  achievedSpeed: number;
  simTime: number;
  hour: number;
  night: number;
  drawn: { cars: number; motos: number; buses: number; peds: number; trains: number };
}

export class LiveRenderer {
  engine: LiveEngine;
  playing = true;
  speed = 1;
  budgetMs = 12;
  floodScale = 1;
  beforeStep: ((e: LiveEngine) => void)[] = [];
  afterStep: ((e: LiveEngine) => void)[] = [];
  onStats: ((s: LiveStats) => void) | null = null;
  achievedSpeed = 0;
  private readonly cs: CityScene;
  private buildings!: LiveBuildings;
  private ground!: LiveGround;
  private agents!: AgentsLayer;
  private props!: PropsLayer;
  private atmo: Atmosphere;
  private acc = 0;
  private wall = 0;
  private sinceB = 0;
  private sinceG = 0;
  private sinceS = 0;
  private frames = 0;
  private simAtLast = 0;
  private lastNowMs = 0;
  private dirty = true;

  constructor(cs: CityScene, engine: LiveEngine) {
    this.cs = cs;
    this.engine = engine;
    cs.setLiveMode(true);
    this.atmo = new Atmosphere(cs);
    this.build();
    cs.liveHook = (dt, now) => this.frame(dt, now);
  }

  private build(): void {
    const e = this.engine;
    const s = this.cs.scene;
    this.buildings = new LiveBuildings(e.world, e.environment.structures, e.environment.surface);
    this.ground = new LiveGround(e.environment.terrain, e.environment.flood, e.environment.surface);
    this.agents = new AgentsLayer(e);
    this.props = new PropsLayer(e.environment.vegetation, e.environment.furniture, e.environment.debris, e.signals);
    s.add(this.buildings.mesh, this.buildings.rubble, this.ground.ground, this.ground.flood, this.agents.group, this.props.group);
    this.agents.capture();
    this.buildings.update();
    this.dirty = true;
  }

  private disposeLayers(): void {
    const s = this.cs.scene;
    s.remove(this.buildings.mesh, this.buildings.rubble, this.ground.ground, this.ground.flood, this.agents.group, this.props.group);
    this.buildings.dispose();
    this.ground.dispose();
    this.agents.dispose();
    this.props.dispose();
  }

  /** Replace the engine (after the parameters changed or a scenario was reset); the camera stays where it is. */
  setEngine(engine: LiveEngine): void {
    this.disposeLayers();
    this.engine = engine;
    this.acc = 0;
    this.build();
  }

  /** One engine step now (used by headless tests and the "step" button). */
  stepOnce(): void {
    for (const h of this.beforeStep) h(this.engine);
    this.engine.step(STEP_DT);
    for (const h of this.afterStep) h(this.engine);
    this.agents.capture();
    this.dirty = true;
  }

  private frame(dtWall: number, nowMs: number): void {
    const e = this.engine;
    const dtw = Math.min(0.25, dtWall);
    this.wall += dtw;
    this.frames++;
    if (this.playing) {
      this.acc += dtw * this.speed;
      const t0 = performance.now();
      let steps = 0;
      while (this.acc >= STEP_DT) {
        this.stepOnce();
        this.acc -= STEP_DT;
        steps++;
        if (performance.now() - t0 > this.budgetMs) {
          this.acc = Math.min(this.acc, STEP_DT * 0.99);
          break;
        }
      }
      void steps;
    }
    const w = e.environment.weather;
    this.atmo.update({ hour: e.hour(), storm: w.storm, fog: w.fog, rainMmH: w.rainMmH, windU: w.windU, windV: w.windV, heatC: w.heatC }, dtw);
    const night = this.atmo.night;
    const power = e.scn.power;
    this.buildings.setNight(night * (0.15 + 0.85 * power)); // blackout: building lights go out (a few stay lit: generators / candles)
    this.props.lampPower = this.lampPower * power;
    this.ground.setLight(0.3 + 0.7 * this.atmo.day * (1 - 0.5 * w.storm));
    this.sinceB += dtw;
    this.sinceG += dtw;
    if (this.sinceB > 1 && this.dirty) {
      this.sinceB = 0;
      this.buildings.update();
    }
    if (this.sinceG > 0.5 && this.dirty) {
      this.sinceG = 0;
      this.ground.scale = this.floodScale;
      this.ground.update();
      this.dirty = false;
    }
    const alpha = this.playing ? Math.min(1, this.acc / STEP_DT) : 1;
    this.agents.draw(alpha, night, w.rainMmH, nowMs / 1000);
    this.props.draw(dtw, nowMs / 1000, e.t, w.wind, w.windDir, night);
    // stats
    this.sinceS += dtw;
    if (this.sinceS >= 0.5) {
      const dsim = e.t - this.simAtLast;
      this.achievedSpeed = dsim / this.sinceS;
      this.simAtLast = e.t;
      this.lastNowMs = nowMs;
      const fps = this.frames / this.sinceS;
      this.frames = 0;
      this.sinceS = 0;
      this.onStats?.({ fps, achievedSpeed: this.achievedSpeed, simTime: e.t, hour: e.hour(), night, drawn: this.agents.drawn() });
    }
  }

  /** 0..1 brightness of the street lighting (scenario "blackout" lowers it). */
  lampPower = 1;

  dispose(): void {
    this.cs.liveHook = null;
    this.cs.setLiveMode(false);
    this.disposeLayers();
    this.atmo.dispose();
    void this.lastNowMs;
  }
}
