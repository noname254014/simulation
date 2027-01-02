/**
 * LiveRenderer: connects a `LiveEngine` to the existing `CityScene` (roads, pavement, water, metro structure, camera, controls) and draws the
 * living city on top of it.  The replay layers of `CityScene` are switched off (`setLiveMode(true)`); everything dynamic is drawn here:
 *
 *   LiveBuildings (damage shader) - LiveGround (ground colour + flood surface) - AgentsLayer (cars, motos, buses, people, trains)
 *   PropsLayer (trees, lamps, signs, signals, billboards, debris) - Atmosphere (sky, light, fog, rain, lightning)
 *   Diorama (sand-table plinth and parchment) - WaterLayer (lake / river) - AnalysisLayer (ensemble map, on request)
 *
 * Presentation options (`setWaterStyle`, `setQuality`, `setAutoRotate`) only change how the state is drawn.
 *
 * Time stepping: wall time x speed accumulates into fixed 0.5 s engine steps; at most `budgetMs` of wall time is spent stepping per frame (if the
 * machine cannot keep up the surplus simulated time is dropped and `achievedSpeed` reports the real ratio) so the viewer never freezes.
 * Hooks (`beforeStep`, `afterStep`) let the scenario engine and the neural orchestrator act on the engine without the renderer knowing about them.
 */
import type { CameraMode, CityScene } from "../../hanoiCity/CityScene";
import * as THREE from "three";
import { isOsmBundle } from "../../hanoiCity/types";
import { metroHeightAt } from "../../hanoiCity/geometry";
import { animate, prefersReducedMotion } from "../../animate";
import type { LiveEngine } from "../engine";
import { AgentsLayer } from "./agentsLayer";
import { AnalysisLayer } from "./analysisLayer";
import { Atmosphere } from "./atmosphere";
import { Diorama, type MapBounds } from "./diorama";
import { LiveBuildings } from "./liveBuildings";
import { LiveGround } from "./liveGround";
import { MetroPlanLayer, type MetroPlan } from "./metroPlan";
import { PropsLayer } from "./propsLayer";
import { landmarkBuildings, RealCityLayer } from "./realCity";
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

/** Parts of the canvas covered by panels [CSS px]. */
export interface ViewInsets {
  left: number;
  right: number;
  top: number;
  bottom: number;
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
  private readonly analysis: AnalysisLayer;
  private analysisOn = false;
  private outlinedCollapsed = 0;
  private intro: { t: number; from: THREE.Vector3; to: THREE.Vector3 } | null = null;
  private insets: ViewInsets = { left: 0, right: 0, top: 0, bottom: 0 };
  private viewKey = "";
  private framedMode: "orbit" | "top" = "orbit";
  /** the "follow" camera rides behind the first train */
  following = false;
  private readonly rail = { x: 0, y: 0, dx: 0, dy: 0 };
  private readonly eye = new THREE.Vector3();
  private readonly ahead = new THREE.Vector3();
  /** Once the user has moved the camera, panel or window changes re-centre the view but no longer move the camera. */
  private userMoved = false;
  private readonly bounds: MapBounds;
  private readonly onUserStart = (): void => {
    this.intro = null;
    this.userMoved = true;
  };
  private readonly cs: CityScene;
  private buildings!: LiveBuildings;
  private ground!: LiveGround;
  private agents!: AgentsLayer;
  private props!: PropsLayer;
  /** streets, bridges, landmarks and labels of a city built from OpenStreetMap; null for the synthetic one */
  private realCity: RealCityLayer | null = null;
  /** the metro line under construction (real city only) */
  private metroPlan: MetroPlanLayer | null = null;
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
    this.diorama = new Diorama(bounds, isOsmBundle(engine.world.bundle) ? "SA BÀN · HÀ NỘI QUANH HỒ GƯƠM · © OPENSTREETMAP · MÔ PHỎNG CHƯA HIỆU CHỈNH" : undefined);
    this.water = new WaterLayer(cs.waterData, bounds, this.sky);
    this.analysis = new AnalysisLayer(bounds, grid.nx, grid.ny);
    cs.scene.add(this.diorama.group, this.water.group, this.analysis.group);
    this.bounds = bounds;
    this.frameModel();
    this.build();
    cs.liveHook = (dt, now) => this.frame(dt, now);
  }

  private build(): void {
    const e = this.engine;
    const s = this.cs.scene;
    const real = isOsmBundle(e.world.bundle);
    this.realCity = real ? new RealCityLayer(e.world) : null;
    this.buildings = new LiveBuildings(e.world, e.environment.structures, e.environment.surface, real ? { skip: landmarkBuildings(e.world), tankShare: 0.18 } : {});
    this.ground = new LiveGround(e.environment.terrain, e.environment.flood, e.environment.surface, this.sky);
    this.agents = new AgentsLayer(e);
    this.props = new PropsLayer(e.environment.vegetation, e.environment.furniture, e.environment.debris, e.signals);
    s.add(this.buildings.mesh, this.buildings.rubble, this.ground.ground, this.ground.flood, this.agents.group, this.props.group);
    if (this.realCity) s.add(this.realCity.group);
    this.labelMetroPlan();
    this.agents.capture();
    this.buildings.update();
    this.applyStyle();
    this.applyAnalysis();
    this.dirty = true;
  }

  /** Add the planned metro line to the map (it survives engine rebuilds). */
  setMetroPlan(plan: MetroPlan): void {
    this.metroPlan = new MetroPlanLayer(plan);
    this.cs.scene.add(this.metroPlan.group);
    this.labelMetroPlan();
  }

  /** Preview of the line in service; call before `setEngine` so the names are drawn for the new view. */
  setMetroPreview(on: boolean): void {
    this.metroPlan?.setPreview(on);
  }

  private labelMetroPlan(): void {
    for (const l of this.metroPlan?.labels() ?? []) this.realCity?.addPlaceLabel(l.text, l.x, l.y, l.h, l.priority);
  }

  /**
   * Show the ensemble map (`share` per flood-grid cell, see AnalysisLayer) instead of the live water, vehicles and street objects;
   * `null` returns to the running city.
   */
  setAnalysis(share: Float32Array | null): void {
    const on = share !== null;
    if (share) this.analysis.set(share);
    if (on === this.analysisOn) return;
    this.analysisOn = on;
    this.applyAnalysis();
    if (on && !prefersReducedMotion()) {
      this.analysis.opacity = 0;
      animate(this.analysis, { opacity: 1, duration: 900, ease: "out(2)" });
    } else this.analysis.opacity = 1;
  }

  get showingAnalysis(): boolean {
    return this.analysisOn;
  }

  private applyAnalysis(): void {
    const on = this.analysisOn;
    this.analysis.group.visible = on;
    if (on) this.outline();
    this.agents.group.visible = !on;
    this.props.group.visible = !on;
    if (this.metroPlan) this.metroPlan.group.visible = !on;
    this.ground.flood.visible = !on;
    this.buildings.setGhost(on);
    this.realCity?.setGhost(on);
    this.atmo.showRain = !on;
  }

  /** Default view: the whole sand table, seen from the south; a short fly-in unless the user prefers reduced motion. */
  private frameModel(): void {
    const cs = this.cs;
    const { target, position } = this.framedView("orbit");
    cs.controls.target.copy(target);
    cs.camera.position.copy(position);
    cs.controls.update();
    cs.controls.autoRotateSpeed = 0.35;
    cs.controls.addEventListener("start", this.onUserStart);
    if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      const from = this.flyInFrom(target, position);
      this.intro = { t: 0, from, to: position };
      cs.camera.position.copy(from);
    }
  }

  private flyInFrom(target: THREE.Vector3, to: THREE.Vector3): THREE.Vector3 {
    return target.clone().add(new THREE.Vector3(0.02, 1.9, 0.7).multiplyScalar(to.distanceTo(target) / 1.165));
  }

  /** Camera that shows the whole model inside the part of the screen the control panels leave free. */
  private framedView(mode: "orbit" | "top"): { target: THREE.Vector3; position: THREE.Vector3 } {
    const b = this.bounds;
    const cs = this.cs;
    const el = cs.renderer.domElement; // may not be sized yet (resize() comes later)
    const W = el.clientWidth || 1600;
    const H = el.clientHeight || 1000;
    const { left, right, top, bottom } = this.insets;
    const tanV = Math.tan(THREE.MathUtils.degToRad(cs.camera.fov) / 2);
    const tanH = tanV * (W / H);
    const ax = Math.max(0.3, (W - left - right) / W);
    const ay = Math.max(0.3, (H - top - bottom) / H) * 0.94;
    const target = new THREE.Vector3((b.x0 + b.x1) / 2, 0, -(b.y0 + b.y1) / 2 + (mode === "orbit" ? 60 : 0));
    const back = (mode === "orbit" ? new THREE.Vector3(0.17, 0.72, 0.9) : new THREE.Vector3(0, 1, 0.001)).normalize();
    const side = new THREE.Vector3(0, 1, 0).cross(back).normalize();
    const up = back.clone().cross(side);
    const m = (b.x1 - b.x0) * 0.02;
    const v = new THREE.Vector3();
    let dist = 0;
    for (const x of [b.x0 - m, b.x1 + m])
      for (const z of [-b.y1 - m, -b.y0 + m])
        for (const y of [-40, 80]) {
          v.set(x, y, z).sub(target);
          const near = v.dot(back);
          dist = Math.max(dist, Math.abs(v.dot(side)) / (ax * tanH) + near, Math.abs(v.dot(up)) / (ay * tanV) + near);
        }
    // a camera that has to stand farther back must not lose the model in the clear-weather haze
    this.atmo.viewPull = Math.max(0, dist - (b.x1 - b.x0) * 1.17);
    return { target, position: target.clone().addScaledVector(back, dist) };
  }

  /**
   * Depth precision: at a distance d a 24-bit depth buffer resolves about d²/(near·2^24) m.  With a fixed near plane of 2 m the flat
   * layers a few cm apart (water over ground, streets over pavement) flicker into each other once the whole model is in view, so the near
   * plane rises with the height of the camera; nothing stands close to a camera that is high up.
   */
  private fitDepthRange(): void {
    const cam = this.cs.camera;
    const near = THREE.MathUtils.clamp(cam.position.y * 0.06, 2, 40);
    if (Math.abs(cam.near - near) <= near * 0.1) return;
    cam.near = near;
    cam.updateProjectionMatrix();
  }

  /** Screen space the panels cover [CSS px]: the view is centred in what stays free and, until the user moves the camera, sized to fit it. */
  setInsets(insets: ViewInsets): void {
    const el = this.cs.renderer.domElement;
    const key = [el.clientWidth, el.clientHeight, insets.left, insets.right, insets.top, insets.bottom].map(Math.round).join();
    if (key === this.viewKey) return;
    this.viewKey = key;
    this.insets = insets;
    const W = el.clientWidth;
    const H = el.clientHeight;
    if (!W || !H) this.cs.camera.clearViewOffset();
    else this.cs.camera.setViewOffset(W, H, (insets.right - insets.left) / 2, (insets.bottom - insets.top) / 2, W, H);
    if (this.userMoved) return;
    const { target, position } = this.framedView(this.framedMode);
    this.cs.controls.target.copy(target);
    if (this.intro) {
      this.intro.from = this.flyInFrom(target, position);
      this.intro.to = position;
    } else this.cs.camera.position.copy(position);
    this.cs.controls.update();
  }

  /** Camera buttons of the live view: "orbit" and "top" frame the whole table; "street" and "follow" are the scene's own views. */
  setView(m: CameraMode): void {
    this.intro = null;
    if (m === "follow" && !this.hasTrain()) return;
    this.following = m === "follow";
    this.cs.setCameraMode(m);
    this.userMoved = m === "street" || m === "follow";
    if (m === "street" || m === "follow") return;
    this.framedMode = m;
    const { target, position } = this.framedView(m);
    this.cs.controls.target.copy(target);
    this.cs.camera.position.copy(position);
    this.cs.controls.update();
  }

  hasTrain(): boolean {
    return this.engine.metro.lines.some((l) => l.trains.length > 0);
  }

  /** Ride behind and above the first train of the engine (an X-ray view when the line is in tunnel). */
  private followTrain(dt: number): void {
    const li = this.engine.metro.lines.findIndex((l) => l.trains.length > 0);
    if (li < 0) {
      this.setView("orbit"); // the line went away (preview switched off, another city)
      return;
    }
    const tr = this.engine.metro.lines[li]!.trains[0]!;
    const line = this.engine.world.metro[li]!;
    line.poly.at(tr.s, this.rail);
    const h = Math.max(0, metroHeightAt(line.data.profile, tr.s));
    const fx = this.rail.dx * tr.dir;
    const fy = this.rail.dy * tr.dir;
    this.eye.set(this.rail.x - fx * 150, h + 120, -(this.rail.y - fy * 150));
    this.ahead.set(this.rail.x + fx * 40, h, -(this.rail.y + fy * 40));
    const k = 1 - Math.exp(-dt * 2.5); // smooth: the train turns around at the terminus
    this.cs.camera.position.lerp(this.eye, k);
    this.cs.controls.target.lerp(this.ahead, k);
    this.cs.camera.lookAt(this.cs.controls.target);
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
    if (on) this.userMoved = true;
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
    if (this.realCity) {
      s.remove(this.realCity.group);
      this.realCity.dispose();
      this.realCity = null;
    }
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

  private outline(): void {
    const s = this.engine.environment.structures;
    this.outlinedCollapsed = s.collapsedIdx.length;
    this.analysis.outline(this.engine.world, s);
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
    if (this.following) this.followTrain(dtw);
    this.fitDepthRange();
    this.props.setViewDistance(this.cs.camera.position.distanceTo(this.cs.controls.target));
    this.realCity?.update(this.cs.camera, e.environment.structures);
    this.buildings.setNight(night * (0.15 + 0.85 * power)); // blackout: building lights go out (a few stay lit: generators / candles)
    this.props.lampPower = this.lampPower * power;
    this.sinceB += dtw;
    this.sinceG += dtw;
    if (this.sinceB > 1 && this.dirty) {
      this.sinceB = 0;
      this.buildings.update();
      if (this.analysisOn && this.engine.environment.structures.collapsedIdx.length !== this.outlinedCollapsed) this.outline();
    }
    if (this.sinceG > 0.5 && this.dirty) {
      this.sinceG = 0;
      this.ground.scale = this.floodScale;
      this.ground.update();
      this.dirty = false;
    }
    const alpha = this.playing ? Math.min(1, this.acc / STEP_DT) : 1;
    this.agents.draw(alpha, night, w.rainMmH, nowMs / 1000);
    this.metroPlan?.draw(e, (1 - alpha) * STEP_DT);
    this.props.draw(dtw, nowMs / 1000, e.t, w.wind, w.windDir, night);
    // earthquake: the whole table trembles with the model's ground motion (not with reduced motion, not under the analysis map)
    const quake = this.playing && !this.analysisOn && !prefersReducedMotion() ? e.scn.shake : 0;
    const amp = quake > 0.005 ? Math.min(4, quake * 12) : 0;
    this.cs.scene.position.set(amp && amp * (Math.random() * 2 - 1), amp && amp * 0.25 * (Math.random() * 2 - 1), amp && amp * (Math.random() * 2 - 1));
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
    this.cs.controls.removeEventListener("start", this.onUserStart);
    this.cs.camera.clearViewOffset();
    this.cs.setLiveMode(false);
    this.disposeLayers();
    this.cs.scene.remove(this.diorama.group, this.water.group, this.analysis.group);
    if (this.metroPlan) {
      this.cs.scene.remove(this.metroPlan.group);
      this.metroPlan.dispose();
    }
    this.diorama.dispose();
    this.water.dispose();
    this.analysis.dispose();
    this.cs.enableShadows(false);
    this.atmo.dispose();
    void this.lastNowMs;
  }
}
