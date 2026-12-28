/**
 * Moving things of the living city: cars, motorbikes (with rider), buses, pedestrians (with umbrellas in the rain), metro trains, accident /
 * barrier obstacles and, at night, head lamps, tail lamps and head-lamp light on the road, drawn as instanced meshes.
 *
 * The engine advances in fixed steps (0.5 s); the renderer runs at the display rate.  After every engine step `capture()` stores, per entity id,
 * the previous and the current pose; `draw(alpha)` interpolates (position linearly, heading along the shortest arc), so motion is smooth at any
 * speed-up and the engine stays free of rendering concerns.  Obstacles that represent fallen trees / street furniture are NOT drawn here: the
 * props layer draws those objects themselves (lying on the road), the obstacle record only blocks traffic.
 */
import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { hash01, metroHeightAt } from "../../hanoiCity/geometry";
import type { LiveEngine } from "../engine";
import type { VKind } from "../traffic";

const CAP = { car: 1400, moto: 4200, bus: 260, ped: 5200, train: 480, obstacle: 700 };
const TRAIN_CARS = 4;
const TRAIN_LEN = 19;
const CAR_COLOURS = [0xf2f2f2, 0x1b1d21, 0xb9bec6, 0xa3262a, 0x2c5aa0, 0x6a7077, 0xe0b23a, 0x2f6b4f];
const MOTO_COLOURS = [0x202225, 0x2b2f36, 0x7c1f1f, 0x1f3a5f, 0x3b3b3b, 0xd8d8d8, 0x2c5a3a];
const PED_COLOURS = [0xe8b04a, 0x6aa9ff, 0xe86a6a, 0x78d08b, 0xd8d8d8, 0xb084e8, 0xff9f6a, 0x37507a, 0x222222];
const UMBRELLAS = [0x2a2f3a, 0xd8453c, 0x2b6cb0, 0xe0b23a, 0x3a3a3a, 0x6b3fa0];
const PROP_TAGS = new Set(["tree", "billboard", "shopsign", "lamp", "sign", "bin", "signal"]);
const NIGHT_FIELD = 0.28;

interface Slot {
  x0: number;
  y0: number;
  a0: number;
  x1: number;
  y1: number;
  a1: number;
  z: number;
  id: number;
  kind: number; // 0 car 1 moto 2 bus 3 ped 4 obstacle 5 crash
  len: number;
  wid: number;
  tone: number; // colour index / flag
  dim: number; // 1 normal, < 1 stalled
  seen: number;
}

function colourBox(w: number, h: number, l: number, x: number, y: number, z: number, c: THREE.ColorRepresentation): THREE.BufferGeometry {
  const g = new THREE.BoxGeometry(l, h, w).translate(x, y, z); // x = along, z = across
  paint(g, c);
  return g;
}

function paint(g: THREE.BufferGeometry, c: THREE.ColorRepresentation): void {
  const col = new THREE.Color(c);
  const n = g.getAttribute("position").count;
  const a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) a.set([col.r, col.g, col.b], i * 3);
  g.setAttribute("color", new THREE.BufferAttribute(a, 3));
}

function wheel(r: number, w: number, x: number, z: number): THREE.BufferGeometry {
  const g = new THREE.CylinderGeometry(r, r, w, 10).rotateX(Math.PI / 2).translate(x, r, z);
  paint(g, 0x111111);
  return g;
}

function carGeometry(): THREE.BufferGeometry {
  return mergeGeometries([
    colourBox(1.8, 0.7, 4.3, 0, 0.7, 0, 0xffffff),
    colourBox(1.6, 0.62, 2.3, -0.25, 1.33, 0, 0x6f8294),
    wheel(0.32, 0.22, 1.35, 0.85),
    wheel(0.32, 0.22, 1.35, -0.85),
    wheel(0.32, 0.22, -1.35, 0.85),
    wheel(0.32, 0.22, -1.35, -0.85),
  ])!;
}

function busGeometry(): THREE.BufferGeometry {
  return mergeGeometries([
    colourBox(2.5, 2.6, 11, 0, 1.75, 0, 0xffffff),
    colourBox(2.56, 0.9, 10.4, 0, 2.15, 0, 0x33404c),
    wheel(0.5, 0.3, 3.4, 1.1),
    wheel(0.5, 0.3, 3.4, -1.1),
    wheel(0.5, 0.3, -3.4, 1.1),
    wheel(0.5, 0.3, -3.4, -1.1),
  ])!;
}

function motoGeometry(): THREE.BufferGeometry {
  const rider = new THREE.CapsuleGeometry(0.2, 0.55, 3, 6).translate(-0.1, 1.3, 0);
  paint(rider, 0xffffff);
  const head = new THREE.SphereGeometry(0.17, 8, 6).translate(-0.05, 1.86, 0);
  paint(head, 0xf2e9d0);
  return mergeGeometries([colourBox(0.35, 0.4, 1.7, 0, 0.62, 0, 0x2a2a2a), colourBox(0.5, 0.1, 0.9, 0.1, 0.88, 0, 0x555555), wheel(0.3, 0.12, 0.65, 0), wheel(0.3, 0.12, -0.65, 0), rider, head])!;
}

function trainGeometry(): THREE.BufferGeometry {
  return mergeGeometries([colourBox(1, 1, 1, 0, 0, 0, 0xffffff), colourBox(1.01, 0.3, 0.92, 0, 0.12, 0, 0x26323c)])!;
}

function obstacleGeometry(): THREE.BufferGeometry {
  const parts: THREE.BufferGeometry[] = [colourBox(0.9, 0.12, 1.0, 0, 0.55, 0, 0xffffff)];
  for (const z of [-0.45, 0, 0.45]) {
    const c = new THREE.ConeGeometry(0.2, 0.55, 8).translate(0, 0.28, z);
    paint(c, 0xff5a14);
    parts.push(c);
  }
  return mergeGeometries(parts)!;
}

const lamb = (): THREE.MeshLambertMaterial => new THREE.MeshLambertMaterial({ vertexColors: true });

export class AgentsLayer {
  readonly group = new THREE.Group();
  private readonly eng: LiveEngine;
  private readonly slots = new Map<number, Slot>();
  private readonly carM: THREE.InstancedMesh;
  private readonly motoM: THREE.InstancedMesh;
  private readonly busM: THREE.InstancedMesh;
  private readonly obsM: THREE.InstancedMesh;
  private readonly pedM: THREE.InstancedMesh;
  private readonly headM: THREE.InstancedMesh;
  private readonly umbM: THREE.InstancedMesh;
  private readonly lightM: THREE.InstancedMesh;
  private readonly beamM: THREE.InstancedMesh;
  private readonly beamTex = beamTexture();
  private beamN = 0;
  private readonly trainM: THREE.InstancedMesh;
  private readonly trainSlots = new Map<number, { s0: number; s1: number; line: number; dir: number; id: number; seen: number }>();
  private stamp = 0;
  private readonly m = new THREE.Matrix4();
  private readonly q = new THREE.Quaternion();
  private readonly e = new THREE.Vector3();
  private readonly sc = new THREE.Vector3();
  private readonly c = new THREE.Color();
  private readonly yAxis = new THREE.Vector3(0, 1, 0);
  private readonly P = { x: 0, y: 0, dx: 0, dy: 0 };

  constructor(engine: LiveEngine) {
    this.eng = engine;
    const mk = (g: THREE.BufferGeometry, mat: THREE.Material, cap: number): THREE.InstancedMesh => {
      const im = new THREE.InstancedMesh(g, mat, cap);
      im.count = 0;
      im.frustumCulled = false;
      im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      this.group.add(im);
      return im;
    };
    this.carM = mk(carGeometry(), lamb(), CAP.car);
    this.motoM = mk(motoGeometry(), lamb(), CAP.moto);
    this.busM = mk(busGeometry(), lamb(), CAP.bus);
    this.obsM = mk(obstacleGeometry(), lamb(), CAP.obstacle);
    this.trainM = mk(trainGeometry(), lamb(), CAP.train);
    const body = new THREE.CapsuleGeometry(0.22, 0.85, 3, 8).translate(0, 0.85, 0);
    this.pedM = mk(body, new THREE.MeshLambertMaterial(), CAP.ped);
    this.headM = mk(new THREE.SphereGeometry(0.14, 8, 6).translate(0, 1.62, 0), new THREE.MeshLambertMaterial({ color: 0xe9c9a5 }), CAP.ped);
    this.umbM = mk(new THREE.ConeGeometry(0.62, 0.32, 10).translate(0, 2.05, 0), new THREE.MeshLambertMaterial(), CAP.ped);
    this.lightM = mk(new THREE.SphereGeometry(0.2, 6, 4), new THREE.MeshBasicMaterial({ toneMapped: false }), ((CAP.car + CAP.bus) * 2 + CAP.moto) * 2);
    this.beamM = mk(
      new THREE.PlaneGeometry(13, 6).rotateX(-Math.PI / 2).translate(6.5, 0, 0),
      new THREE.MeshBasicMaterial({ map: this.beamTex, color: 0x6a5a36, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, fog: false }),
      CAP.car + CAP.bus + CAP.moto,
    );
    this.beamM.renderOrder = 3;
    for (const im of [this.carM, this.motoM, this.busM, this.trainM]) im.castShadow = true;
  }

  private slot(key: number): Slot {
    let s = this.slots.get(key);
    if (!s) {
      s = { x0: 0, y0: 0, a0: 0, x1: 0, y1: 0, a1: 0, z: 0, id: key, kind: 0, len: 4, wid: 1.8, tone: 0, dim: 1, seen: 0 };
      this.slots.set(key, s);
      s.seen = -1;
    }
    return s;
  }

  private put(key: number, x: number, y: number, ang: number, kind: number, len: number, wid: number, tone: number, dim: number): void {
    const s = this.slot(key);
    if (s.seen < 0) {
      s.x0 = x;
      s.y0 = y;
      s.a0 = ang;
    } else {
      s.x0 = s.x1;
      s.y0 = s.y1;
      s.a0 = s.a1;
    }
    s.x1 = x;
    s.y1 = y;
    s.a1 = ang;
    s.kind = kind;
    s.len = len;
    s.wid = wid;
    s.tone = tone;
    s.dim = dim;
    s.seen = this.stamp;
  }

  /** Call once after every `engine.step`. */
  capture(): void {
    this.stamp++;
    const E = this.eng;
    const P = this.P;
    const links = E.world.links;
    const kinds: Record<VKind, number> = { car: 0, moto: 1, bus: 2, obstacle: 4 };
    for (let li = 0; li < E.traffic.lv.length; li++) {
      const l = links[li]!;
      for (const v of E.traffic.lv[li]!) {
        if (v.kind === "obstacle" && PROP_TAGS.has(v.tag)) continue;
        const s = Math.max(0, Math.min(l.len, v.s - v.len / 2));
        l.poly.at(s, P);
        const x = P.x + P.dy * v.lat;
        const y = P.y - P.dx * v.lat;
        let kind = kinds[v.kind];
        let ang = Math.atan2(P.dy, P.dx);
        if (v.kind === "obstacle" && v.tag === "accident") {
          kind = 5;
          ang += 0.55;
        }
        this.put(v.id, x, y, ang, kind, v.len, v.wid, Math.floor(hash01(v.id * 31 + 7) * 997), v.state === "run" ? 1 : 0.55);
      }
    }
    for (const a of E.agents.list) {
      if (a.vis !== 1) continue;
      const w = a.walker;
      const ang = w ? Math.atan2(w.hy, w.hx) : 0;
      this.put(-1 - a.id, a.x, a.y, ang, 3, 0.5, 0.5, a.id, 1);
    }
    for (const [key, s] of this.slots) if (s.seen !== this.stamp) this.slots.delete(key);

    // trains
    E.metro.lines.forEach((ls, li) => {
      for (const tr of ls.trains) {
        const key = li * 1000 + tr.id;
        let t = this.trainSlots.get(key);
        if (!t) {
          t = { s0: tr.s, s1: tr.s, line: li, dir: tr.dir, id: key, seen: 0 };
          this.trainSlots.set(key, t);
        } else t.s0 = t.s1;
        t.s1 = tr.s;
        t.dir = tr.dir;
        t.seen = this.stamp;
      }
    });
    for (const [key, t] of this.trainSlots) if (t.seen !== this.stamp) this.trainSlots.delete(key);
  }

  /** alpha in [0, 1]: fraction of the current engine step already elapsed. night in [0, 1]. rain in mm/h. */
  draw(alpha: number, night: number, rainMmH: number, time: number): void {
    const cnt = { car: 0, moto: 0, bus: 0, obs: 0, ped: 0, light: 0 };
    const showLights = night > NIGHT_FIELD;
    const E = this.e;
    for (const s of this.slots.values()) {
      let x = s.x0 + (s.x1 - s.x0) * alpha;
      let y = s.y0 + (s.y1 - s.y0) * alpha;
      if ((s.x1 - s.x0) ** 2 + (s.y1 - s.y0) ** 2 > 900) {
        x = s.x1;
        y = s.y1;
      }
      let da = s.a1 - s.a0;
      while (da > Math.PI) da -= 2 * Math.PI;
      while (da < -Math.PI) da += 2 * Math.PI;
      const ang = s.a0 + da * alpha;
      this.q.setFromAxisAngle(this.yAxis, ang);
      switch (s.kind) {
        case 0:
        case 5: {
          if (cnt.car >= CAP.car) break;
          this.m.compose(E.set(x, 0, -y), this.q, this.sc.set(1, 1, 1));
          this.carM.setMatrixAt(cnt.car, this.m);
          const base = s.kind === 5 ? 0x9a2020 : CAR_COLOURS[s.tone % CAR_COLOURS.length]!;
          this.carM.setColorAt(cnt.car, this.c.setHex(base).multiplyScalar(s.dim));
          cnt.car++;
          if (showLights && s.kind === 0) this.vehicleLights(x, y, ang, 2.1, 0.62, 2);
          break;
        }
        case 1: {
          if (cnt.moto >= CAP.moto) break;
          this.m.compose(E.set(x, 0, -y), this.q, this.sc.set(1, 1, 1));
          this.motoM.setMatrixAt(cnt.moto, this.m);
          this.motoM.setColorAt(cnt.moto, this.c.setHex(s.tone % 3 === 0 ? PED_COLOURS[s.tone % PED_COLOURS.length]! : MOTO_COLOURS[s.tone % MOTO_COLOURS.length]!).multiplyScalar(s.dim));
          cnt.moto++;
          if (showLights) this.vehicleLights(x, y, ang, 0.95, 0, 1);
          break;
        }
        case 2: {
          if (cnt.bus >= CAP.bus) break;
          this.m.compose(E.set(x, 0, -y), this.q, this.sc.set(1, 1, 1));
          this.busM.setMatrixAt(cnt.bus, this.m);
          this.busM.setColorAt(cnt.bus, this.c.setHex(s.tone % 2 ? 0x2f9e6a : 0x2b6cb0).multiplyScalar(s.dim));
          cnt.bus++;
          if (showLights) this.vehicleLights(x, y, ang, 5.6, 0.9, 2);
          break;
        }
        case 4: {
          if (cnt.obs >= CAP.obstacle) break;
          this.m.compose(E.set(x, 0, -y), this.q, this.sc.set(1, 1, Math.max(0.8, s.wid)));
          this.obsM.setMatrixAt(cnt.obs, this.m);
          this.obsM.setColorAt(cnt.obs, this.c.setHex(0xffffff));
          cnt.obs++;
          break;
        }
        default: {
          if (cnt.ped >= CAP.ped) break;
          const bob = 1 + 0.035 * Math.sin(time * 7.5 + s.id * 1.7);
          this.m.compose(E.set(x, 0, -y), this.q, this.sc.set(1, bob, 1));
          this.pedM.setMatrixAt(cnt.ped, this.m);
          this.headM.setMatrixAt(cnt.ped, this.m);
          this.pedM.setColorAt(cnt.ped, this.c.setHex(PED_COLOURS[(s.tone * 7) % PED_COLOURS.length]!));
          if (rainMmH > 3 && hash01(s.tone * 11 + 5) < 0.65) {
            this.umbM.setMatrixAt(cnt.ped, this.m);
            this.umbM.setColorAt(cnt.ped, this.c.setHex(UMBRELLAS[(s.tone * 3) % UMBRELLAS.length]!));
          } else {
            this.umbM.setMatrixAt(cnt.ped, this.m.makeScale(0, 0, 0));
          }
          cnt.ped++;
        }
      }
    }
    this.finish(this.carM, cnt.car);
    this.finish(this.motoM, cnt.moto);
    this.finish(this.busM, cnt.bus);
    this.finish(this.obsM, cnt.obs);
    this.finish(this.pedM, cnt.ped);
    this.finish(this.headM, cnt.ped);
    this.finish(this.umbM, cnt.ped);
    this.finish(this.lightM, this.lightN);
    this.finish(this.beamM, this.beamN);
    this.lightN = 0;
    this.beamN = 0;
    this.drawTrains(alpha);
  }

  private lightN = 0;

  /** Head lamps (warm white) and tail lamps (red) of one vehicle, plus the light its head lamps throw on the road. */
  private vehicleLights(x: number, y: number, ang: number, fwd: number, half: number, n: number): void {
    const cs = Math.cos(ang);
    const sn = Math.sin(ang);
    for (const end of [1, -1]) {
      for (let k = 0; k < n; k++) {
        const side = n === 1 ? 0 : k === 0 ? half : -half;
        const lx = x + cs * fwd * end - sn * side;
        const ly = y + sn * fwd * end + cs * side;
        if (this.lightN >= this.lightM.instanceMatrix.count) return;
        const r = end > 0 ? 1 : 0.6;
        this.m.makeScale(r, r, r).setPosition(lx, 0.75, -ly);
        this.lightM.setMatrixAt(this.lightN, this.m);
        this.lightM.setColorAt(this.lightN++, end > 0 ? this.c.setRGB(1.0, 0.88, 0.55) : this.c.setRGB(0.9, 0.02, 0.01));
      }
    }
    if (this.beamN < this.beamM.instanceMatrix.count) {
      this.q.setFromAxisAngle(this.yAxis, ang);
      const wide = n === 1 ? 0.6 : 1;
      this.m.compose(this.e.set(x + cs * fwd, 0.13, -(y + sn * fwd)), this.q, this.sc.set(wide, 1, wide));
      this.beamM.setMatrixAt(this.beamN++, this.m);
    }
  }

  private finish(im: THREE.InstancedMesh, n: number): void {
    im.count = n;
    im.instanceMatrix.needsUpdate = true;
    if (im.instanceColor) im.instanceColor.needsUpdate = true;
  }

  private drawTrains(alpha: number): void {
    let n = 0;
    const P = this.P;
    for (const t of this.trainSlots.values()) {
      const wl = this.eng.world.metro[t.line]!;
      const s = t.s0 + (t.s1 - t.s0) * alpha;
      for (let k = 0; k < TRAIN_CARS && n < CAP.train; k++) {
        const sk = s - t.dir * k * (TRAIN_LEN + 1);
        if (sk < 0 || sk > wl.poly.total) continue;
        wl.poly.at(sk, P);
        const h = metroHeightAt(wl.data.profile, sk);
        this.q.setFromAxisAngle(this.yAxis, Math.atan2(P.dy * t.dir, P.dx * t.dir));
        this.m.compose(this.e.set(P.x, h + 2.1, -P.y), this.q, this.sc.set(TRAIN_LEN, 3.6, 3.2));
        this.trainM.setMatrixAt(n, this.m);
        this.trainM.setColorAt(n, this.c.set(wl.colour || "#c0392b").multiplyScalar(k === 0 ? 1.25 : 1));
        n++;
      }
    }
    this.finish(this.trainM, n);
  }

  /** Counts of drawn instances (for the diagnostics overlay). */
  drawn(): { cars: number; motos: number; buses: number; peds: number; trains: number } {
    return { cars: this.carM.count, motos: this.motoM.count, buses: this.busM.count, peds: this.pedM.count, trains: this.trainM.count };
  }

  dispose(): void {
    for (const ch of this.group.children) {
      const im = ch as THREE.InstancedMesh;
      im.geometry.dispose();
      (im.material as THREE.Material).dispose();
      im.dispose();
    }
    this.beamTex.dispose();
  }
}

/** Soft cone of light: bright next to the vehicle, fading forwards and to the sides (u = forwards). */
function beamTexture(): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 64;
  c.height = 32;
  const g = c.getContext("2d")!;
  const img = g.createImageData(c.width, c.height);
  for (let y = 0; y < c.height; y++) {
    for (let x = 0; x < c.width; x++) {
      const u = x / (c.width - 1);
      const v = Math.abs((y / (c.height - 1)) * 2 - 1);
      const spread = 0.3 + 0.7 * u;
      const a = Math.max(0, 1 - u) ** 1.6 * Math.max(0, 1 - (v / spread) ** 2);
      img.data.set([255, 255, 255, Math.round(255 * a)], (y * c.width + x) * 4);
    }
  }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
