import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { MAX_MARKERS_PER_CELL, congestionPaint, floodDisplayHeight, markerCount } from "./contract";
import {
  ASPHALT,
  LANE_W,
  PAVEMENT,
  Polyline,
  buildBuildings,
  buildCentreLines,
  buildPavement,
  buildRoadMesh,
  linkWidth,
  hash01,
  metroHeightAt,
  metroTrack,
  ribbonGeometry,
  waterAreaGeometry,
  type RoadMesh,
} from "./geometry";
import { isOsmBundle } from "./types";
import type { CityBundle, MetroLineData, Replay, ReplayFrame, RoadLink } from "./types";

export interface SceneOptions {
  buildings: boolean;
  flood: boolean;
  peds: boolean;
  vehicles: boolean;
  xray: boolean;
  labels: boolean;
  weatherFx: boolean;
  vehicleDensity: number; // visual multiplier of the marker cap (1 = the contract's 6 markers per cell)
  floodExaggeration: number; // visual only
}

export type CameraMode = "orbit" | "top" | "street" | "follow";

export interface FrameInfo {
  index: number;
  t: number;
  frame: ReplayFrame;
}

export const DEFAULT_OPTIONS: SceneOptions = {
  buildings: true,
  flood: true,
  peds: true,
  vehicles: true,
  xray: false,
  labels: true,
  weatherFx: true,
  vehicleDensity: 1.5,
  floodExaggeration: 10,
};

interface LinkView {
  poly: Polyline;
  lanes: number;
  n: number;
  cellLen: number;
  c0: number;
  storage: number;
  freeKmh: number;
  floodCells: number[];
}

interface LampInfo {
  nodeId: string;
  windows: [number, number][];
  cycle: number;
}

interface MetroView {
  data: MetroLineData;
  poly: Polyline;
  colour: THREE.Color;
}

const CAR_LEN = 20;
const TRAIN_CARS = 3;
const PALETTE_CARS = [0xf2f2f2, 0x1b1d21, 0xb9bec6, 0xa3262a, 0x2c5aa0, 0x6a7077, 0xe0b23a];
const PALETTE_BIKES = [0x202225, 0x2b2f36, 0x7c1f1f, 0x1f3a5f, 0x3b3b3b];
const PALETTE_PEOPLE = [0xe8b04a, 0x6aa9ff, 0xe86a6a, 0x78d08b, 0xd8d8d8, 0xb084e8, 0xff9f6a];

export class CityScene {
  readonly renderer: THREE.WebGLRenderer;
  readonly scene = new THREE.Scene();
  readonly camera: THREE.PerspectiveCamera;
  readonly controls: OrbitControls;
  onFrame: ((info: FrameInfo) => void) | null = null;
  /** Live-city hook: called every animation frame before rendering (see lib/hanoiLive/render/LiveRenderer). */
  liveHook: ((dtWall: number, nowMs: number) => void) | null = null;
  /** When true the replay-driven layers (agents, flood, rain, lamps) and the static buildings are hidden: the live layers draw them instead. */
  private liveMode = false;

  private city: CityBundle;
  private opts: SceneOptions = { ...DEFAULT_OPTIONS };
  private replay: Replay | null = null;
  private links: LinkView[] = [];
  private linkIndex = new Map<string, number>();
  private road: RoadMesh;
  private ground: THREE.Mesh;
  private buildingMesh: THREE.Mesh;
  private labelGroup = new THREE.Group();
  private waterGroup = new THREE.Group();
  private metroGroup = new THREE.Group();
  private tunnelGroup = new THREE.Group();
  private metros: MetroView[] = [];
  readonly hemi = new THREE.HemisphereLight(0xdfeeff, 0x5c6b55, 1.0);
  readonly sun = new THREE.DirectionalLight(0xfff2d8, 1.1);
  readonly bg = new THREE.Color(0x9cc7e6);

  private bikeMesh!: THREE.InstancedMesh;
  private carMesh!: THREE.InstancedMesh;
  private busMesh!: THREE.InstancedMesh;
  private pedMesh!: THREE.InstancedMesh;
  private trainMesh!: THREE.InstancedMesh;
  private queueMesh!: THREE.InstancedMesh;
  private lampMesh: THREE.InstancedMesh | null = null;
  private lampInfo: LampInfo[] = [];
  private barrierMesh!: THREE.InstancedMesh;
  private beaconMesh!: THREE.InstancedMesh;
  private floodMesh: THREE.Mesh | null = null;
  private floodGrid = { rows: 0, cols: 0 };
  private rain!: THREE.LineSegments;
  private rainPos!: Float32Array;
  private rainSeed!: Float32Array;
  private phase = new Float32Array(0);

  private time = 0;
  private playing = false;
  private speed = 1;
  private lastWall = 0;
  private lastIndex = -1;
  private lastEmit = 0;
  private raf = 0;
  private cameraMode: CameraMode = "orbit";
  private followId: string | null = null;
  private tmp = { x: 0, y: 0, dx: 0, dy: 0 };
  private m4 = new THREE.Matrix4();
  private q = new THREE.Quaternion();
  private v3 = new THREE.Vector3();
  private s3 = new THREE.Vector3();
  private col = new THREE.Color();
  private yAxis = new THREE.Vector3(0, 1, 0);
  private extent: [number, number, number, number];
  private flash = 0;

  constructor(canvas: HTMLCanvasElement, city: CityBundle) {
    this.city = city;
    this.extent = city.extent_m;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.scene.background = this.bg;
    this.scene.fog = new THREE.Fog(this.bg, 1500, 6500);
    const [x0, y0, x1, y1] = this.extent;
    const size = Math.max(x1 - x0, y1 - y0);
    this.camera = new THREE.PerspectiveCamera(55, 1, 2, 30000);
    this.camera.position.set((x0 + x1) / 2 + size * 0.55, size * 0.62, -(y0 + y1) / 2 + size * 0.85);
    this.controls = new OrbitControls(this.camera, canvas);
    this.controls.target.set((x0 + x1) / 2, 0, -(y0 + y1) / 2);
    this.controls.maxPolarAngle = Math.PI * 0.495;
    this.controls.minDistance = 15;
    this.controls.maxDistance = size * 4;
    this.controls.enableDamping = true;
    this.controls.update();

    this.sun.position.set(-600, 900, 500);
    this.scene.add(this.hemi, this.sun);

    // ground (opaque; made translucent in x-ray mode)
    this.ground = new THREE.Mesh(
      new THREE.PlaneGeometry(size * 5, size * 5).rotateX(-Math.PI / 2),
      new THREE.MeshLambertMaterial({ color: 0x7d8379, transparent: true, opacity: 1 }),
    );
    this.ground.position.set((x0 + x1) / 2, -0.05, -(y0 + y1) / 2);
    this.scene.add(this.ground);

    // pavement under the carriageways, then roads
    this.scene.add(new THREE.Mesh(buildPavement(city.roads.links), new THREE.MeshLambertMaterial({ color: new THREE.Color(PAVEMENT[0], PAVEMENT[1], PAVEMENT[2]) })));
    // an OSM bundle draws its junctions from the streets as mapped (lib/hanoiLive/render/realCity.ts): merged graph nodes would sit off them
    const osm = isOsmBundle(city);
    this.road = buildRoadMesh(city.roads.links, osm ? [] : city.roads.nodes);
    const roadMesh = new THREE.Mesh(this.road.geometry, new THREE.MeshLambertMaterial({ vertexColors: true }));
    this.scene.add(roadMesh);
    if (!osm) {
      const centre = new THREE.Mesh(buildCentreLines(city.roads.links), new THREE.MeshBasicMaterial({ color: 0xe9e6c8, transparent: true, opacity: 0.55 }));
      this.scene.add(centre);
    }

    // buildings (replay mode only; a large OSM city is only ever shown live, so it skips this second copy)
    this.buildingMesh = new THREE.Mesh(osm ? new THREE.BufferGeometry() : buildBuildings(city.buildings), new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide }));
    this.scene.add(this.buildingMesh);

    // water bodies
    const water = new THREE.MeshPhongMaterial({ color: 0x2f7fb8, shininess: 90, specular: 0x88bbdd, transparent: true, opacity: 0.9 });
    for (const a of city.water.areas) {
      const m = new THREE.Mesh(waterAreaGeometry(a.xy, a.holes), water);
      m.position.y = 0.04;
      this.waterGroup.add(m);
    }
    for (const l of city.water.lines) {
      if (l.kind === "canal" || (l.kind === "river" && !city.water.areas.some((a) => a.kind === "river"))) {
        const m = new THREE.Mesh(ribbonGeometry(l.xy, l.kind === "river" ? 24 : 8, 0.03), water);
        this.waterGroup.add(m);
      }
    }
    this.scene.add(this.waterGroup);

    this.buildMetro();
    this.buildDynamicMeshes();
    this.scene.add(this.labelGroup, this.metroGroup, this.tunnelGroup);
    this.applyOptions();
  }

  // ------------------------------------------------------------------------------------------------------ build
  private buildMetro(): void {
    const railMat = new THREE.MeshLambertMaterial({ color: 0x3a3d44 });
    const beamMat = new THREE.MeshLambertMaterial({ color: 0xb9bcc2 });
    const slabMat = new THREE.MeshLambertMaterial({ color: 0xcfd2d6 });
    const tunnelMat = new THREE.MeshBasicMaterial({ color: 0x59d4ff, transparent: true, opacity: 0.55 });
    const box = new THREE.BoxGeometry(1, 1, 1);
    const cyl = new THREE.CylinderGeometry(1, 1, 1, 10);
    for (const line of this.city.metro) {
      const colour = new THREE.Color(line.colour || "#c0392b");
      this.metros.push({ data: line, poly: new Polyline(line.polyline), colour });
      const { geometry, samples } = metroTrack(line, 3.4);
      const under = new THREE.Mesh(geometry.clone(), tunnelMat);
      this.tunnelGroup.add(under);
      this.metroGroup.add(new THREE.Mesh(geometry, railMat));
      // viaduct beams and pillars for elevated stretches
      const beams: THREE.Matrix4[] = [];
      const pillars: THREE.Matrix4[] = [];
      samples.forEach((sp, i) => {
        if (sp.h < 3) return;
        const next = samples[i + 1];
        if (!next) return;
        const len = Math.hypot(next.x - sp.x, next.y - sp.y) + 0.4;
        const yaw = Math.atan2(sp.dy, sp.dx);
        this.q.setFromAxisAngle(this.yAxis, yaw);
        beams.push(new THREE.Matrix4().compose(new THREE.Vector3((sp.x + next.x) / 2, (sp.h + next.h) / 2 - 0.9, -(sp.y + next.y) / 2), this.q.clone(), new THREE.Vector3(len, 1.3, 5.2)));
        if (i % 3 === 0 && sp.h > 6) pillars.push(new THREE.Matrix4().compose(new THREE.Vector3(sp.x, (sp.h - 1.6) / 2, -sp.y), new THREE.Quaternion(), new THREE.Vector3(0.9, sp.h - 1.6, 0.9)));
      });
      const beamMesh = new THREE.InstancedMesh(box, beamMat, Math.max(1, beams.length));
      beams.forEach((m, i) => beamMesh.setMatrixAt(i, m));
      beamMesh.count = beams.length;
      const pillarMesh = new THREE.InstancedMesh(cyl, beamMat, Math.max(1, pillars.length));
      pillars.forEach((m, i) => pillarMesh.setMatrixAt(i, m));
      pillarMesh.count = pillars.length;
      this.metroGroup.add(beamMesh, pillarMesh);
      // stations
      const pl = this.metros[this.metros.length - 1]!.poly;
      for (const st of line.stations) {
        pl.at(st.s_m, this.tmp);
        const h = metroHeightAt(line.profile, st.s_m);
        const yaw = Math.atan2(this.tmp.dy, this.tmp.dx);
        const nx = this.tmp.dy;
        const ny = -this.tmp.dx;
        const slab = new THREE.Mesh(box, slabMat);
        slab.scale.set(66, 0.8, 11);
        slab.position.set(this.tmp.x + nx * 5.5, h - 0.5, -(this.tmp.y + ny * 5.5));
        slab.rotation.y = yaw;
        (h < 0 ? this.tunnelGroup : this.metroGroup).add(slab);
        if (h >= 0) {
          const roof = new THREE.Mesh(box, new THREE.MeshLambertMaterial({ color: colour }));
          roof.scale.set(62, 0.5, 12);
          roof.position.set(this.tmp.x + nx * 5.5, h + 4.6, -(this.tmp.y + ny * 5.5));
          roof.rotation.y = yaw;
          this.metroGroup.add(roof);
        } else {
          const kiosk = new THREE.Mesh(box, new THREE.MeshLambertMaterial({ color: 0x41454d }));
          kiosk.scale.set(16, 4.5, 12);
          kiosk.position.set(st.xy[0], 2.25, -st.xy[1]);
          const sign = new THREE.Mesh(box, new THREE.MeshBasicMaterial({ color: colour }));
          sign.scale.set(6, 2.2, 0.6);
          sign.position.set(st.xy[0], 6.0, -st.xy[1]);
          this.metroGroup.add(kiosk, sign);
        }
        const label = this.makeLabel(st.name.replace(" (synthetic)", ""), colour);
        label.position.set(st.xy[0], Math.max(h, 0) + 24, -st.xy[1]);
        this.labelGroup.add(label);
      }
    }
  }

  private makeLabel(text: string, colour: THREE.Color): THREE.Sprite {
    const c = document.createElement("canvas");
    c.width = 384;
    c.height = 72;
    const g = c.getContext("2d");
    if (g) {
      g.fillStyle = "rgba(46,16,14,0.86)";
      g.fillRect(0, 0, c.width, c.height);
      g.strokeStyle = "#c9a14a";
      g.lineWidth = 4;
      g.strokeRect(2, 2, c.width - 4, c.height - 4);
      g.fillStyle = `#${colour.getHexString()}`;
      g.fillRect(8, 8, 9, c.height - 16);
      g.fillStyle = "#f3e6c4";
      g.font = "600 30px 'Be Vietnam Pro', system-ui, sans-serif";
      g.textBaseline = "middle";
      g.fillText(text, 24, 38, 350);
    }
    const tex = new THREE.CanvasTexture(c);
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, transparent: true }));
    sp.scale.set(60, 11.2, 1);
    sp.renderOrder = 20;
    return sp;
  }

  private buildDynamicMeshes(): void {
    const box = new THREE.BoxGeometry(1, 1, 1);
    const mk = (cap: number, mat: THREE.Material, g: THREE.BufferGeometry = box): THREE.InstancedMesh => {
      const m = new THREE.InstancedMesh(g, mat, Math.max(1, cap));
      m.count = 0;
      m.frustumCulled = false;
      this.scene.add(m);
      return m;
    };
    const lambert = () => new THREE.MeshLambertMaterial();
    // unit-box-sized silhouettes (instance scale = length, height, width): body + cabin / rider
    const part = (sx: number, sy: number, sz: number, px: number, py: number, pz: number): THREE.BufferGeometry => {
      const g = new THREE.BoxGeometry(sx, sy, sz);
      g.translate(px, py, pz);
      return g;
    };
    const carGeo = mergeGeometries([part(1, 0.55, 1, 0, -0.225, 0), part(0.5, 0.45, 0.86, -0.06, 0.275, 0)]);
    const bikeGeo = mergeGeometries([part(1, 0.35, 0.5, 0, -0.325, 0), part(0.32, 0.65, 1, -0.05, 0.175, 0)]);
    const busGeo = mergeGeometries([part(1, 0.82, 1, 0, -0.09, 0), part(0.96, 0.18, 0.98, 0, 0.41, 0)]);
    this.bikeMesh = mk(1, lambert(), bikeGeo);
    this.carMesh = mk(1, lambert(), carGeo);
    this.busMesh = mk(1, lambert(), busGeo);
    this.pedMesh = mk(1, lambert(), new THREE.CapsuleGeometry(0.28, 1.1, 2, 6));
    this.trainMesh = mk(TRAIN_CARS * 80, new THREE.MeshLambertMaterial());
    this.queueMesh = mk(600, lambert(), new THREE.CapsuleGeometry(0.28, 1.1, 2, 6));
    this.barrierMesh = mk(2000, new THREE.MeshLambertMaterial({ color: 0xd63a3a }));
    this.beaconMesh = mk(2000, new THREE.MeshBasicMaterial({ color: 0xffa31a }), new THREE.SphereGeometry(1.4, 10, 8));
    // rain streaks
    const n = 7000;
    this.rainPos = new Float32Array(n * 6);
    this.rainSeed = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      this.rainSeed[i * 3] = hash01(i * 3 + 1);
      this.rainSeed[i * 3 + 1] = hash01(i * 3 + 2);
      this.rainSeed[i * 3 + 2] = hash01(i * 3 + 3);
    }
    const rg = new THREE.BufferGeometry();
    rg.setAttribute("position", new THREE.BufferAttribute(this.rainPos, 3));
    this.rain = new THREE.LineSegments(rg, new THREE.LineBasicMaterial({ color: 0xbcd6f0, transparent: true, opacity: 0.5 }));
    this.rain.frustumCulled = false;
    this.rain.visible = false;
    this.scene.add(this.rain);
  }

  // ---------------------------------------------------------------------------------------------------- replay
  setReplay(r: Replay): void {
    this.replay = r;
    this.links = [];
    this.linkIndex.clear();
    const byId = new Map<string, RoadLink>(this.city.roads.links.map((l) => [l.id, l]));
    const { rows, cols, x0, y0, cell_m } = r.static.flood;
    r.static.links.forEach((L, i) => {
      const geo = byId.get(L.id);
      if (!geo) throw new Error(`replay link ${L.id} is not in the city bundle`);
      const poly = new Polyline(geo.geometry);
      const samples = [0.15, 0.5, 0.85].map((u) => {
        poly.at(poly.total * u, this.tmp);
        const cj = Math.floor((this.tmp.x - x0) / cell_m);
        const ci = Math.floor((this.tmp.y - y0) / cell_m);
        return ci >= 0 && ci < rows && cj >= 0 && cj < cols ? ci * cols + cj : -1;
      });
      this.links.push({ poly, lanes: L.lanes, n: L.n, cellLen: L.length_m / L.n, c0: L.c0, storage: L.storage_pcu, freeKmh: L.free_speed_kmh, floodCells: samples.filter((k) => k >= 0) });
      this.linkIndex.set(L.id, i);
    });
    this.phase = new Float32Array(r.static.n_cells);
    const cap = Math.min(60000, r.static.n_cells * Math.ceil(MAX_MARKERS_PER_CELL * 3));
    for (const [mesh, mat] of [[this.bikeMesh, 0], [this.carMesh, 1], [this.busMesh, 2]] as const) {
      const fresh = new THREE.InstancedMesh(mesh.geometry, mesh.material, cap);
      fresh.count = 0;
      fresh.frustumCulled = false;
      this.scene.remove(mesh);
      mesh.dispose();
      this.scene.add(fresh);
      if (mat === 0) this.bikeMesh = fresh;
      else if (mat === 1) this.carMesh = fresh;
      else this.busMesh = fresh;
    }
    const pm = new THREE.InstancedMesh(this.pedMesh.geometry, this.pedMesh.material, Math.max(1, r.static.n_peds));
    pm.frustumCulled = false;
    this.scene.remove(this.pedMesh);
    this.pedMesh.dispose();
    this.pedMesh = pm;
    this.scene.add(pm);
    this.buildLamps();
    this.buildFlood();
    this.lastIndex = -1;
    this.time = 0;
    this.refresh(0);
    this.applyOptions();
  }

  private buildLamps(): void {
    if (this.lampMesh) {
      this.scene.remove(this.lampMesh);
      this.lampMesh.dispose();
    }
    const plans = this.city.roads.signal_plans;
    const byId = new Map<string, RoadLink>(this.city.roads.links.map((l) => [l.id, l]));
    const items: { pos: THREE.Vector3; info: LampInfo }[] = [];
    for (const [nodeId, plan] of Object.entries(plans)) {
      for (const [lid, windows] of Object.entries(plan.windows)) {
        const l = byId.get(lid);
        if (!l) continue;
        const pl = new Polyline(l.geometry);
        pl.at(Math.max(0, pl.total - 9), this.tmp);
        const off = linkWidth(l.lanes) + 1.6;
        items.push({ pos: new THREE.Vector3(this.tmp.x + this.tmp.dy * off, 5.2, -(this.tmp.y - this.tmp.dx * off)), info: { nodeId, windows, cycle: plan.cycle_s } });
      }
    }
    const lamp = new THREE.InstancedMesh(new THREE.SphereGeometry(0.9, 10, 8), new THREE.MeshBasicMaterial(), Math.max(1, items.length));
    const pole = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.18, 0.18, 5, 6), new THREE.MeshLambertMaterial({ color: 0x555a63 }), Math.max(1, items.length));
    items.forEach((it, i) => {
      this.m4.makeTranslation(it.pos.x, it.pos.y, it.pos.z);
      lamp.setMatrixAt(i, this.m4);
      this.m4.makeTranslation(it.pos.x, 2.5, it.pos.z);
      pole.setMatrixAt(i, this.m4);
      lamp.setColorAt(i, this.col.set(0x22cc55));
    });
    lamp.count = items.length;
    pole.count = items.length;
    lamp.frustumCulled = false;
    pole.frustumCulled = false;
    this.lampMesh = lamp;
    this.lampInfo = items.map((i) => i.info);
    this.scene.add(lamp, pole);
  }

  private buildFlood(): void {
    if (this.floodMesh) {
      this.scene.remove(this.floodMesh);
      this.floodMesh.geometry.dispose();
    }
    const r = this.replay;
    if (!r) return;
    const { rows, cols, x0, y0, cell_m } = r.static.flood;
    this.floodGrid = { rows, cols };
    const pos = new Float32Array((rows + 1) * (cols + 1) * 3);
    for (let i = 0; i <= rows; i++) {
      for (let j = 0; j <= cols; j++) {
        const k = (i * (cols + 1) + j) * 3;
        pos[k] = x0 + j * cell_m;
        pos[k + 1] = -2;
        pos[k + 2] = -(y0 + i * cell_m);
      }
    }
    const idx: number[] = [];
    for (let i = 0; i < rows; i++) {
      for (let j = 0; j < cols; j++) {
        const a = i * (cols + 1) + j;
        idx.push(a, a + 1, a + cols + 1, a + 1, a + cols + 2, a + cols + 1);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.setAttribute("color", new THREE.BufferAttribute(new Float32Array((rows + 1) * (cols + 1) * 4), 4));
    g.setIndex(idx);
    this.floodMesh = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, side: THREE.DoubleSide }));
    this.floodMesh.renderOrder = 5;
    this.floodMesh.frustumCulled = false;
    this.scene.add(this.floodMesh);
  }

  // ---------------------------------------------------------------------------------------------------- control
  setOptions(o: Partial<SceneOptions>): void {
    const floodChanged = o.floodExaggeration !== undefined && o.floodExaggeration !== this.opts.floodExaggeration;
    this.opts = { ...this.opts, ...o };
    this.applyOptions();
    if (floodChanged) this.lastIndex = -1;
  }

  /** Switch between replay mode (default) and live mode (replay layers + static buildings hidden). */
  setLiveMode(on: boolean): void {
    this.liveMode = on;
    this.applyOptions();
  }

  get isLive(): boolean {
    return this.liveMode;
  }

  /** The ground plane (live layers lower its opacity in x-ray mode just like the replay mode does). */
  get groundMesh(): THREE.Mesh {
    return this.ground;
  }

  /** Map data of the permanent water (the live layer draws its own, clipped to the model). */
  get waterData(): CityBundle["water"] {
    return this.city.water;
  }

  /** Let the roads, pavement and metro structure receive (and the metro cast) the sun's shadow. */
  enableShadows(on: boolean): void {
    this.scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.isMesh && (m.material as THREE.Material).type === "MeshLambertMaterial" && m !== this.ground) m.receiveShadow = on;
    });
    this.metroGroup.traverse((o) => {
      if ((o as THREE.Mesh).isMesh) o.castShadow = on;
    });
  }

  private applyOptions(): void {
    const live = this.liveMode;
    // in live mode the ground plane and water are replaced by the sand table and the live water layer
    this.ground.visible = !live || this.opts.xray;
    this.waterGroup.visible = !live;
    this.buildingMesh.visible = this.opts.buildings && !live;
    for (const m of [this.trainMesh, this.queueMesh, this.barrierMesh, this.beaconMesh]) m.visible = !live;
    if (live) this.rain.visible = false; // in replay mode the rain layer is switched by the replay refresh itself
    if (this.lampMesh) this.lampMesh.visible = !live;
    if (this.floodMesh) this.floodMesh.visible = this.opts.flood && !live;
    this.pedMesh.visible = this.opts.peds && !live;
    for (const m of [this.bikeMesh, this.carMesh, this.busMesh]) m.visible = this.opts.vehicles && !live;
    this.labelGroup.visible = this.opts.labels;
    this.tunnelGroup.visible = this.opts.xray;
    const gm = this.ground.material as THREE.MeshLambertMaterial;
    gm.opacity = this.opts.xray ? 0.2 : 1;
    gm.depthWrite = !this.opts.xray;
    gm.needsUpdate = true;
    (this.buildingMesh.material as THREE.MeshLambertMaterial).opacity = this.opts.xray ? 0.5 : 1;
    (this.buildingMesh.material as THREE.MeshLambertMaterial).transparent = this.opts.xray;
  }

  setPlaying(p: boolean): void {
    this.playing = p;
  }

  setSpeed(s: number): void {
    this.speed = s;
  }

  setTime(t: number): void {
    this.time = Math.max(0, Math.min(this.duration(), t));
    this.lastIndex = -1;
    this.refresh(0);
  }

  getTime(): number {
    return this.time;
  }

  duration(): number {
    const r = this.replay;
    return r && r.frames.length ? (r.frames.length - 1) * r.static.frame_every_s : 0;
  }

  setCameraMode(m: CameraMode): void {
    this.cameraMode = m;
    const [x0, y0, x1, y1] = this.extent;
    const cx = (x0 + x1) / 2;
    const cz = -(y0 + y1) / 2;
    const size = Math.max(x1 - x0, y1 - y0);
    this.controls.enabled = m !== "follow";
    if (m === "orbit") {
      this.camera.position.set(cx + size * 0.55, size * 0.62, cz + size * 0.85);
      this.controls.target.set(cx, 0, cz);
    } else if (m === "top") {
      this.camera.position.set(cx, size * 1.0, cz + 1);
      this.controls.target.set(cx, 0, cz);
    } else if (m === "street") {
      this.placeStreetCamera(cx, -cz);
    }
    this.controls.update();
  }

  /** Eye-level camera on the carriageway of a long link near the centre of the map (never inside a building). */
  private placeStreetCamera(cx: number, cy: number): void {
    let best = -1;
    let bestScore = Infinity;
    this.links.forEach((lv, i) => {
      if (lv.poly.total < 120) return;
      lv.poly.at(lv.poly.total / 2, this.tmp);
      const d = Math.hypot(this.tmp.x - cx, this.tmp.y - cy) - 0.2 * lv.lanes * lv.poly.total;
      if (d < bestScore) {
        bestScore = d;
        best = i;
      }
    });
    if (best < 0) {
      this.camera.position.set(cx, 4, -cy + 30);
      this.controls.target.set(cx, 3, -cy - 60);
      return;
    }
    const lv = this.links[best]!;
    const s0 = Math.min(lv.poly.total * 0.25, Math.max(0, lv.poly.total - 120));
    const lat = linkWidth(lv.lanes) * 0.5;
    lv.poly.at(s0, this.tmp);
    const px = this.tmp.x + this.tmp.dy * lat;
    const py = this.tmp.y - this.tmp.dx * lat;
    const dx = this.tmp.dx;
    const dy = this.tmp.dy;
    this.camera.position.set(px - dx * 6, 3.4, -(py - dy * 6));
    this.controls.target.set(px + dx * 70, 2.2, -(py + dy * 70));
  }

  resize(w: number, h: number): void {
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / Math.max(1, h);
    this.camera.updateProjectionMatrix();
  }

  start(): void {
    this.lastWall = performance.now();
    const loop = (now: number): void => {
      this.raf = requestAnimationFrame(loop);
      const dtWall = Math.min(0.1, (now - this.lastWall) / 1000);
      this.lastWall = now;
      this.tick(dtWall, now);
    };
    this.raf = requestAnimationFrame(loop);
  }

  dispose(): void {
    cancelAnimationFrame(this.raf);
    this.controls.dispose();
    this.renderer.dispose();
  }

  // -------------------------------------------------------------------------------------------------------- tick
  private tick(dtWall: number, nowMs: number): void {
    const r = this.replay;
    let dtSim = 0;
    if (r && this.playing) {
      dtSim = dtWall * this.speed;
      this.time += dtSim;
      if (this.time >= this.duration()) {
        this.time = this.duration();
        this.playing = false;
        this.onFrame?.({ index: r.frames.length - 1, t: this.time, frame: r.frames[r.frames.length - 1]! });
      }
    }
    if (r) this.refresh(dtSim, dtWall);
    if (r && nowMs - this.lastEmit > 100) {
      this.lastEmit = nowMs;
      const fi = Math.min(r.frames.length - 1, Math.floor(this.time / r.static.frame_every_s));
      this.onFrame?.({ index: fi, t: this.time, frame: r.frames[fi]! });
    }
    if (this.cameraMode === "follow") this.followTrain();
    else this.controls.update();
    this.liveHook?.(dtWall, nowMs);
    this.renderer.render(this.scene, this.camera);
  }

  private refresh(dtSim: number, dtWall = 0): void {
    const r = this.replay;
    if (!r || !r.frames.length) return;
    const every = r.static.frame_every_s;
    const last = r.frames.length - 1;
    const fi = Math.min(last, Math.floor(this.time / every));
    const fj = Math.min(last, fi + 1);
    const frac = fi === fj ? 0 : (this.time - fi * every) / every;
    const fa = r.frames[fi]!;
    const fb = r.frames[fj]!;
    if (fi !== this.lastIndex) {
      this.lastIndex = fi;
      this.updateRoadColours(fi, fa);
      this.updateBarriers(fa);
      this.updateStationQueues(fa);
    }
    this.updateFlood(fi, fj, frac);
    if (this.opts.vehicles) this.updateVehicles(fi, dtSim);
    if (this.opts.peds) this.updatePeds(fi, fj, frac, fa);
    this.updateTrains(fa, fb, frac);
    this.updateLamps(fa);
    this.updateWeather(fa, dtWall);
  }

  // ---------------------------------------------------------------------------------------------------- updaters
  private updateRoadColours(fi: number, fa: ReplayFrame): void {
    const r = this.replay!;
    const nC = r.static.n_cells;
    const base = fi * nC;
    const closed = new Set(fa.closed);
    const floodOff = fa.flood >= 0 ? fa.flood * r.static.flood.rows * r.static.flood.cols : -1;
    const arr = this.road.colour.array as Float32Array;
    r.static.links.forEach((L, li) => {
      const lv = this.links[li]!;
      let ratio = 1;
      if (closed.has(L.id)) {
        this.paintLink(arr, li, [0.55, 0.07, 0.07]);
        return;
      }
      let sum = 0;
      for (let j = 0; j < L.n; j++) sum += r.cellV[base + L.c0 + j]! / 10;
      ratio = Math.min(1, sum / L.n / Math.max(1, lv.freeKmh));
      let rgb = congestionPaint(ratio, ASPHALT);
      if (floodOff >= 0) {
        let d = 0;
        for (const c of lv.floodCells) d = Math.max(d, r.floodMm[floodOff + c]! / 1000);
        const w = Math.min(0.75, d * 5);
        rgb = [rgb[0] * (1 - w) + 0.15 * w, rgb[1] * (1 - w) + 0.45 * w, rgb[2] * (1 - w) + 0.85 * w];
      }
      this.paintLink(arr, li, rgb);
    });
    this.road.colour.needsUpdate = true;
  }

  private paintLink(arr: Float32Array, li: number, rgb: [number, number, number]): void {
    const rg = this.road.ranges[li]!;
    for (let v = 0; v < rg.count; v++) {
      const k = (rg.start + v) * 3;
      arr[k] = rgb[0];
      arr[k + 1] = rgb[1];
      arr[k + 2] = rgb[2];
    }
  }

  private updateBarriers(fa: ReplayFrame): void {
    let n = 0;
    for (const lid of fa.closed) {
      const li = this.linkIndex.get(lid);
      if (li === undefined || n >= 2000) continue;
      const lv = this.links[li]!;
      lv.poly.at(6, this.tmp);
      const w = linkWidth(lv.lanes);
      const off = w;
      const x = this.tmp.x + this.tmp.dy * off;
      const y = this.tmp.y - this.tmp.dx * off;
      this.q.setFromAxisAngle(this.yAxis, Math.atan2(this.tmp.dy, this.tmp.dx) + Math.PI / 2);
      this.m4.compose(this.v3.set(x, 1.0, -y), this.q, this.s3.set(w, 1.0, 0.5));
      this.barrierMesh.setMatrixAt(n, this.m4);
      this.m4.compose(this.v3.set(x, 3.2, -y), this.q.identity(), this.s3.set(1, 1, 1));
      this.beaconMesh.setMatrixAt(n, this.m4);
      n++;
    }
    this.barrierMesh.count = n;
    this.beaconMesh.count = n;
    this.barrierMesh.instanceMatrix.needsUpdate = true;
    this.beaconMesh.instanceMatrix.needsUpdate = true;
  }

  private updateStationQueues(fa: ReplayFrame): void {
    let n = 0;
    this.metros.forEach((mv, mi) => {
      const mf = fa.metro[mi];
      if (!mf) return;
      for (const st of mf.stations) {
        const sd = mv.data.stations[st.i];
        if (!sd) continue;
        const count = Math.min(40, Math.round(st.queue_pax / 4));
        mv.poly.at(sd.s_m, this.tmp);
        const h = metroHeightAt(mv.data.profile, sd.s_m);
        const nx = this.tmp.dy;
        const ny = -this.tmp.dx;
        for (let k = 0; k < count && n < 600; k++) {
          const along = ((k % 20) - 9.5) * 1.5;
          const across = 3.2 + Math.floor(k / 20) * 1.3 + hash01(k + st.i * 91) * 0.5;
          const x = this.tmp.x + this.tmp.dx * along + nx * across;
          const y = this.tmp.y + this.tmp.dy * along + ny * across;
          this.m4.makeTranslation(x, h + 0.75, -y);
          this.queueMesh.setMatrixAt(n, this.m4);
          this.queueMesh.setColorAt(n, this.col.setHex(PALETTE_PEOPLE[(k + st.i) % PALETTE_PEOPLE.length]!));
          n++;
        }
      }
    });
    this.queueMesh.count = n;
    this.queueMesh.instanceMatrix.needsUpdate = true;
    if (this.queueMesh.instanceColor) this.queueMesh.instanceColor.needsUpdate = true;
  }

  private updateFlood(fi: number, fj: number, frac: number): void {
    const r = this.replay!;
    const mesh = this.floodMesh;
    if (!mesh || !this.opts.flood) return;
    const { rows, cols } = this.floodGrid;
    const fa = r.frames[fi]!;
    const fb = r.frames[fj]!;
    const size = rows * cols;
    const pos = mesh.geometry.getAttribute("position") as THREE.BufferAttribute;
    const col = mesh.geometry.getAttribute("color") as THREE.BufferAttribute;
    if (fa.flood < 0 && fb.flood < 0) {
      if (mesh.userData.empty) return;
      for (let i = 0; i < pos.count; i++) {
        pos.setY(i, -2);
        col.setW(i, 0);
      }
      pos.needsUpdate = true;
      col.needsUpdate = true;
      mesh.userData.empty = true;
      return;
    }
    mesh.userData.empty = false;
    const offA = fa.flood >= 0 ? fa.flood * size : -1;
    const offB = fb.flood >= 0 ? fb.flood * size : -1;
    const depth = (ci: number, cj: number): number => {
      if (ci < 0 || cj < 0 || ci >= rows || cj >= cols) return -1;
      const k = ci * cols + cj;
      const a = offA >= 0 ? r.floodMm[offA + k]! : 0;
      const b = offB >= 0 ? r.floodMm[offB + k]! : 0;
      return (a + (b - a) * frac) / 1000;
    };
    for (let i = 0; i <= rows; i++) {
      for (let j = 0; j <= cols; j++) {
        let s = 0;
        let n = 0;
        for (const [di, dj] of [[-1, -1], [-1, 0], [0, -1], [0, 0]] as const) {
          const d = depth(i + di, j + dj);
          if (d >= 0) {
            s += d;
            n++;
          }
        }
        const d = n ? s / n : 0;
        const v = i * (cols + 1) + j;
        if (d < 0.004) {
          pos.setY(v, -2);
          col.setXYZW(v, 0.3, 0.6, 0.9, 0);
        } else {
          pos.setY(v, 0.2 + floodDisplayHeight(d, this.opts.floodExaggeration));
          const u = Math.min(1, d / 0.5);
          col.setXYZW(v, 0.45 - 0.35 * u, 0.8 - 0.5 * u, 0.95 - 0.25 * u, Math.min(0.8, 0.08 + d * 2.2));
        }
      }
    }
    pos.needsUpdate = true;
    col.needsUpdate = true;
  }

  private updateVehicles(fi: number, dtSim: number): void {
    const r = this.replay!;
    const nC = r.static.n_cells;
    const base = fi * nC;
    const maxM = Math.max(1, Math.round(MAX_MARKERS_PER_CELL * this.opts.vehicleDensity));
    let nb = 0;
    let nc = 0;
    let nbus = 0;
    const capB = this.bikeMesh.instanceMatrix.count;
    const capC = this.carMesh.instanceMatrix.count;
    const capU = this.busMesh.instanceMatrix.count;
    const tmp = this.tmp;
    for (let li = 0; li < this.links.length; li++) {
      const lv = this.links[li]!;
      for (let j = 0; j < lv.n; j++) {
        const c = lv.c0 + j;
        const count = r.cellN[base + c]! / 100;
        if (count <= 1e-9) continue;
        const theta = Math.min(1, Math.max(0, count / lv.storage));
        const m = markerCount(theta, count, maxM);
        const v = r.cellV[base + c]! / 36; // km/h x 10 -> m/s
        this.phase[c] = (this.phase[c]! + (v * dtSim) / lv.cellLen) % 1;
        const ph = this.phase[c]!;
        for (let k = 0; k < m; k++) {
          const u = (((k + 0.5) / m + ph) % 1) * lv.cellLen + j * lv.cellLen;
          lv.poly.at(u, tmp);
          const h = hash01(c * 31 + k * 7 + li);
          const lane = (k + Math.floor(h * 3)) % lv.lanes;
          const kind = h < 0.68 ? 0 : h < 0.93 || lv.lanes < 2 ? 1 : 2;
          const lat = (lane + 0.5) * LANE_W * (kind === 0 ? 0.55 + 0.45 * hash01(k * 13 + c) : 1) + (kind === 0 ? (hash01(c * 5 + k) - 0.5) * 1.2 : 0);
          const px = tmp.x + tmp.dy * lat;
          const py = tmp.y - tmp.dx * lat;
          this.q.setFromAxisAngle(this.yAxis, Math.atan2(tmp.dy, tmp.dx));
          if (kind === 0 && nb < capB) {
            this.m4.compose(this.v3.set(px, 0.65, -py), this.q, this.s3.set(1.8, 1.1, 0.6));
            this.bikeMesh.setMatrixAt(nb, this.m4);
            this.bikeMesh.setColorAt(nb, this.col.setHex(PALETTE_BIKES[Math.floor(hash01(c + k * 3) * PALETTE_BIKES.length)]!));
            nb++;
          } else if (kind === 1 && nc < capC) {
            this.m4.compose(this.v3.set(px, 0.8, -py), this.q, this.s3.set(4.2, 1.4, 1.8));
            this.carMesh.setMatrixAt(nc, this.m4);
            this.carMesh.setColorAt(nc, this.col.setHex(PALETTE_CARS[Math.floor(hash01(c * 3 + k) * PALETTE_CARS.length)]!));
            nc++;
          } else if (kind === 2 && nbus < capU) {
            this.m4.compose(this.v3.set(px, 1.7, -py), this.q, this.s3.set(10.5, 3.2, 2.5));
            this.busMesh.setMatrixAt(nbus, this.m4);
            this.busMesh.setColorAt(nbus, this.col.setHex(0x2f9d57));
            nbus++;
          }
        }
      }
    }
    for (const [mesh, n] of [[this.bikeMesh, nb], [this.carMesh, nc], [this.busMesh, nbus]] as const) {
      mesh.count = n;
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    }
  }

  private updatePeds(fi: number, fj: number, frac: number, fa: ReplayFrame): void {
    const r = this.replay!;
    const n = r.static.n_peds;
    if (!n) return;
    const active = Math.round(fa.ped_activity * n);
    const a = fi * n * 2;
    const b = fj * n * 2;
    const bob = this.time * 7;
    for (let i = 0; i < n; i++) {
      if (i >= active) {
        this.m4.makeScale(0, 0, 0);
      } else {
        const x = r.peds[a + i * 2]! + (r.peds[b + i * 2]! - r.peds[a + i * 2]!) * frac;
        const y = r.peds[a + i * 2 + 1]! + (r.peds[b + i * 2 + 1]! - r.peds[a + i * 2 + 1]!) * frac;
        this.m4.makeTranslation(x, 1.05 + 0.04 * Math.sin(bob + i), -y);
      }
      this.pedMesh.setMatrixAt(i, this.m4);
      if (fi === this.lastIndex && frac === 0 && this.pedMesh.instanceColor === null) this.pedMesh.setColorAt(i, this.col.setHex(PALETTE_PEOPLE[i % PALETTE_PEOPLE.length]!));
    }
    if (this.pedMesh.instanceColor === null) for (let i = 0; i < n; i++) this.pedMesh.setColorAt(i, this.col.setHex(PALETTE_PEOPLE[i % PALETTE_PEOPLE.length]!));
    this.pedMesh.count = n;
    this.pedMesh.instanceMatrix.needsUpdate = true;
    if (this.pedMesh.instanceColor) this.pedMesh.instanceColor.needsUpdate = true;
  }

  private trainPose(mv: MetroView, s: number, dir: number, out: { x: number; y: number; h: number; yaw: number }): void {
    mv.poly.at(s, this.tmp);
    out.x = this.tmp.x;
    out.y = this.tmp.y;
    out.h = metroHeightAt(mv.data.profile, s);
    out.yaw = Math.atan2(this.tmp.dy * dir, this.tmp.dx * dir);
  }

  private updateTrains(fa: ReplayFrame, fb: ReplayFrame, frac: number): void {
    const pose = { x: 0, y: 0, h: 0, yaw: 0 };
    let n = 0;
    this.followId = null;
    this.metros.forEach((mv, mi) => {
      const ma = fa.metro[mi];
      const mb = fb.metro[mi];
      if (!ma) return;
      for (const tr of ma.trains) {
        if (tr.state === "done") continue;
        const nxt = mb?.trains.find((x) => x.id === tr.id);
        const s = nxt ? tr.s_m + (nxt.s_m - tr.s_m) * frac : tr.s_m + tr.dir * tr.v_mps * frac * this.replay!.static.frame_every_s * 0;
        if (this.followId === null) this.followId = tr.id;
        for (let k = 0; k < TRAIN_CARS && n < TRAIN_CARS * 80; k++) {
          const sk = s - tr.dir * k * (CAR_LEN + 1);
          if (sk < 0 || sk > mv.poly.total) continue;
          this.trainPose(mv, sk, tr.dir, pose);
          this.q.setFromAxisAngle(this.yAxis, pose.yaw);
          this.m4.compose(this.v3.set(pose.x, pose.h + 2.1, -pose.y), this.q, this.s3.set(CAR_LEN, 3.6, 3.2));
          this.trainMesh.setMatrixAt(n, this.m4);
          this.trainMesh.setColorAt(n, this.col.copy(mv.colour).multiplyScalar(k === 0 ? 1.25 : 1));
          n++;
        }
      }
    });
    this.trainMesh.count = n;
    this.trainMesh.instanceMatrix.needsUpdate = true;
    if (this.trainMesh.instanceColor) this.trainMesh.instanceColor.needsUpdate = true;
    this.lastTrainFrame = { fa, fb, frac };
  }

  private lastTrainFrame: { fa: ReplayFrame; fb: ReplayFrame; frac: number } | null = null;

  private followTrain(): void {
    const mv = this.metros[0];
    const tf = this.lastTrainFrame;
    if (!mv || !tf) return;
    const tr = tf.fa.metro[0]?.trains[0];
    if (!tr) return;
    const nxt = tf.fb.metro[0]?.trains.find((x) => x.id === tr.id);
    const s = nxt ? tr.s_m + (nxt.s_m - tr.s_m) * tf.frac : tr.s_m;
    const pose = { x: 0, y: 0, h: 0, yaw: 0 };
    this.trainPose(mv, s, tr.dir, pose);
    const dx = Math.cos(pose.yaw);
    const dz = -Math.sin(pose.yaw);
    this.camera.position.set(pose.x - dx * 70, pose.h + 26, -pose.y - dz * 70);
    this.camera.lookAt(pose.x + dx * 30, pose.h + 2, -pose.y + dz * 30);
  }

  private updateLamps(fa: ReplayFrame): void {
    const lamp = this.lampMesh;
    if (!lamp) return;
    const dark = new Set(fa.dark);
    const blink = Math.floor(this.time * 2) % 2 === 0;
    this.lampInfo.forEach((info, i) => {
      let c: number;
      if (dark.has(info.nodeId)) c = blink ? 0xffb300 : 0x2a2a2a;
      else {
        const tau = this.time % info.cycle;
        c = info.windows.some(([a, b]) => tau >= a && tau < b) ? 0x22cc55 : 0xe53935;
      }
      lamp.setColorAt(i, this.col.setHex(c));
    });
    if (lamp.instanceColor) lamp.instanceColor.needsUpdate = true;
  }

  private updateWeather(fa: ReplayFrame, dtWall: number): void {
    const rain = fa.weather.rain_mm_h;
    const wind = fa.weather.wind_mps;
    const storm = Math.min(1, rain / 140 + wind / 45);
    const clear = new THREE.Color(0x9cc7e6);
    const dark = new THREE.Color(0x3c4552);
    this.bg.copy(clear).lerp(dark, storm);
    (this.scene.fog as THREE.Fog).color.copy(this.bg);
    (this.scene.fog as THREE.Fog).near = 1500 - 1100 * storm;
    this.hemi.intensity = 1.0 - 0.45 * storm;
    this.sun.intensity = 1.1 - 0.8 * storm;
    // lightning: deterministic from the simulation time, only in a storm with strong wind
    const ph = (this.time / 9.7) % 1;
    this.flash = wind >= 20 && rain > 20 && ph < 0.02 ? 1 - ph / 0.02 : 0;
    if (this.flash > 0) this.hemi.intensity += 1.6 * this.flash;
    const on = this.opts.weatherFx && rain > 0.5;
    this.rain.visible = on;
    if (!on) return;
    const n = this.rainSeed.length / 3;
    const shown = Math.min(n, Math.floor(600 + (rain / 160) * (n - 600)));
    const t = this.controls.target;
    const slant = Math.min(8, wind * 0.25);
    const fall = 55 + rain * 0.2;
    for (let i = 0; i < n; i++) {
      const sx = this.rainSeed[i * 3]!;
      const sz = this.rainSeed[i * 3 + 1]!;
      let sy = this.rainSeed[i * 3 + 2]!;
      sy = (sy - (this.time * fall + dtWall * 0) / 400) % 1;
      if (sy < 0) sy += 1;
      const x = t.x + (sx - 0.5) * 1400;
      const z = t.z + (sz - 0.5) * 1400;
      const y = sy * 320;
      const o = i * 6;
      this.rainPos[o] = x;
      this.rainPos[o + 1] = y;
      this.rainPos[o + 2] = z;
      this.rainPos[o + 3] = x + slant;
      this.rainPos[o + 4] = y + 7;
      this.rainPos[o + 5] = z;
    }
    this.rain.geometry.setDrawRange(0, shown * 2);
    (this.rain.geometry.getAttribute("position") as THREE.BufferAttribute).needsUpdate = true;
  }
}
