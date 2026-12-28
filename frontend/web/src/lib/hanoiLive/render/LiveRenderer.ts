/**
 * LiveRenderer: connects a `LiveEngine` to the existing `CityScene` (roads, pavement, water, metro structure, camera, controls) and draws the
 * living city on top of it.  The replay layers of `CityScene` are switched off (`setLiveMode(true)`); everything dynamic is drawn here:
 *
 *   LiveBuildings (damage shader) - LiveGround (ground colour + flood surface) - AgentsLayer (cars, motos, buses, people, trains)
 *   PropsLayer (trees, lamps, signs, signals, billboards, debris) - Atmosphere (sky, light, fog, rain, lightning)
 *   Diorama (sand-table plinth and parchment) - WaterLayer (lake / river)
 *
 * Presentation options (`setWaterStyle`, `setQuality`, `setAutoRotate`) only change how the state is drawn.
 *
 * Time stepping: wall time x speed accumulates into fixed 0.5 s engine steps; at most `budgetMs` of wall time is spent stepping per frame (if the
 * machine cannot keep up the surplus simulated time is dropped and `achievedSpeed` reports the real ratio) so the viewer never freezes.
 * Hooks (`beforeStep`, `afterStep`) let the scenario engine and the neural orchestrator act on the engine without the renderer knowing about them.
 */
import type { CityScene } from "../../hanoiCity/CityScene";
import * as THREE from "three";
import type { LiveEngine } from "../engine";
import { AgentsLayer } from "./agentsLayer";
import { Atmosphere } from "./atmosphere";
import { Diorama, type MapBounds } from "./diorama";
import { LiveBuildings } from "./liveBuildings";
import { LiveGround } from "./liveGround";
import { PropsLayer } from "./propsLayer";
import { makeSkyUniforms, type WaterStyle } from "./theme";
import { WaterLayer } from "./water";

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
  waterStyle: WaterStyle = "real";
  /** "high": shadows and lamp glow; "low": for weak machines */
  quality: "high" | "low" = "high";
  private readonly sky = makeSkyUniforms();
  private readonly diorama: Diorama;
  private readonly water: WaterLayer;
  private intro: { t: number; from: THREE.Vector3; to: THREE.Vector3 } | null = null;
  private readonly stopIntro = (): void => {
    this.intro = null;
  };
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
    const r = cs.renderer;
    r.shadowMap.enabled = true;
    r.shadowMap.type = THREE.PCFSoftShadowMap;
    r.toneMapping = THREE.NeutralToneMapping;
    r.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    cs.sun.castShadow = true;
    cs.enableShadows(true);
    this.atmo = new Atmosphere(cs, this.sky);
    const grid = engine.environment.terrain.grid;
    const bounds: MapBounds = { x0: grid.x0, y0: grid.y0, x1: grid.x0 + grid.nx * grid.dx, y1: grid.y0 + grid.ny * grid.dx };
    this.diorama = new Diorama(bounds);
    this.water = new WaterLayer(cs.waterData, bounds, this.sky);
    cs.scene.add(this.diorama.group, this.water.group);
    this.frameModel(bounds);
    this.build();
    cs.liveHook = (dt, now) => this.frame(dt, now);
  }

  private build(): void {
    const e = this.engine;
    const s = this.cs.scene;
    this.buildings = new LiveBuildings(e.world, e.environment.structures, e.environment.surface);
    this.ground = new LiveGround(e.environment.terrain, e.environment.flood, e.environment.surface, this.sky);
    this.agents = new AgentsLayer(e);
    this.props = new PropsLayer(e.environment.vegetation, e.environment.furniture, e.environment.debris, e.signals);
    s.add(this.buildings.mesh, this.buildings.rubble, this.ground.ground, this.ground.flood, this.agents.group, this.props.group);
    this.agents.capture();
    this.buildings.update();
    this.applyStyle();
    this.dirty = true;
  }

  /** Default view: the whole sand table, seen from the south; a short fly-in unless the user prefers reduced motion. */
  private frameModel(b: MapBounds): void {
    const cs = this.cs;
    const cx = (b.x0 + b.x1) / 2;
    const cz = -(b.y0 + b.y1) / 2;
    const w = b.x1 - b.x0;
    // the control panels cover the sides: stand far enough for the whole model to fit between them
    const el = cs.renderer.domElement; // not sized yet (resize() comes later): read the laid-out canvas
    const aspect = el.clientWidth && el.clientHeight ? Math.max(0.5, el.clientWidth / el.clientHeight) : 1.6;
    const fit = Math.max(1, 1.6 / aspect);
    const target = new THREE.Vector3(cx, 0, cz + 60);
    const to = target.clone().add(new THREE.Vector3(w * 0.17, w * 0.72, w * 0.9).multiplyScalar(fit));
    cs.controls.target.copy(target);
    cs.camera.position.copy(to);
    cs.controls.update();
    cs.controls.autoRotateSpeed = 0.35;
    if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      const from = target.clone().add(new THREE.Vector3(w * 0.02, w * 1.9, w * 0.7).multiplyScalar(fit));
      this.intro = { t: 0, from, to };
      cs.camera.position.copy(from);
      cs.controls.addEventListener("start", this.stopIntro);
    }
  }

  setWaterStyle(style: WaterStyle): void {
    this.waterStyle = style;
    this.applyStyle();
  }

  setQuality(q: "high" | "low"): void {
    this.quality = q;
    this.cs.sun.castShadow = q === "high";
    this.cs.renderer.setPixelRatio(q === "high" ? Math.min(window.devicePixelRatio || 1, 2) : 1);
    this.cs.resize(this.cs.renderer.domElement.clientWidth, this.cs.renderer.domElement.clientHeight);
  }

  get autoRotate(): boolean {
    return this.cs.controls.autoRotate;
  }

  setAutoRotate(on: boolean): void {
    this.intro = null;
    this.cs.controls.autoRotate = on;
  }

  private applyStyle(): void {
    this.ground.setStyle(this.waterStyle);
    this.buildings.setMute(this.waterStyle === "depth" ? 1 : 0);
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
    const power = e.scn.power;
    this.atmo.update({ hour: e.hour(), storm: w.storm, fog: w.fog, rainMmH: w.rainMmH, windU: w.windU, windV: w.windV, heatC: w.heatC, power }, dtw);
    const night = this.atmo.night;
    if (this.intro) {
      this.intro.t = Math.min(1, this.intro.t + dtWall / 2.8);
      const k = 1 - (1 - this.intro.t) ** 3;
      this.cs.camera.position.lerpVectors(this.intro.from, this.intro.to, k);
      this.cs.camera.lookAt(this.cs.controls.target);
      if (this.intro.t >= 1) this.intro = null;
    }
    this.buildings.setNight(night * (0.15 + 0.85 * power)); // blackout: building lights go out (a few stay lit: generators / candles)
    this.props.lampPower = this.lampPower * power;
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
    this.cs.controls.removeEventListener("start", this.stopIntro);
    this.cs.setLiveMode(false);
    this.disposeLayers();
    this.cs.scene.remove(this.diorama.group, this.water.group);
    this.diorama.dispose();
    this.water.dispose();
    this.cs.enableShadows(false);
    this.atmo.dispose();
    void this.lastNowMs;
  }
}
