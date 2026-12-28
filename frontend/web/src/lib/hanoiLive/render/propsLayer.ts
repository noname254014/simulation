/**
 * Objects of the street scene that the physics modules can damage: trees, lamps, traffic signs, litter bins, traffic-light poles (with live aspect),
 * roof billboards, shop signs and loose debris / litter.  Everything is instanced; poses are recomputed every frame from the physical state:
 *
 *   tree        standing: sway about the wind axis (amplitude grows with V / Vc);  leaning: tilt = lean x 0.5 rad towards the fall direction;
 *               fallen: eased down to 90 deg over ~2.5 s and then lies across the pavement / road (the traffic obstacle is the same tree);
 *               cleared: cut logs on the ground;  crown shrinks and turns brown with `branch` loss.
 *   furniture   tilt about the base towards the fall direction, then lies down; billboard plates / shop signs vanish when detached (frames stay).
 *   signal head colour = `Signals.aspect` of the pole's own approach link (dark during a blackout).
 *   night       standing, powered lamps get a halo and a pool of light on the ground (none once fallen, dimmed to nothing in a blackout).
 *   debris      one instanced box per live particle, size / colour per kind, tumbling while airborne, riding on the flood surface when floating.
 */
import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { hash01 } from "../../hanoiCity/geometry";
import { AIR, FLOAT, LODGED, MAX as DEBRIS_MAX, type Debris } from "../physics/debris";
import type { Furniture, FurnitureType, Item } from "../physics/furniture";
import type { Vegetation } from "../physics/vegetation";
import { GREEN, NO_SIGNAL, RED, YELLOW, type Signals } from "../signals";
import { radialTexture } from "./theme";

function paint(g: THREE.BufferGeometry, c: THREE.ColorRepresentation): THREE.BufferGeometry {
  const col = new THREE.Color(c);
  const n = g.getAttribute("position").count;
  const a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) a.set([col.r, col.g, col.b], i * 3);
  g.setAttribute("color", new THREE.BufferAttribute(a, 3));
  return g;
}

const cyl = (r: number, h: number, x: number, y: number, z: number, c: THREE.ColorRepresentation): THREE.BufferGeometry => paint(new THREE.CylinderGeometry(r, r, h, 8).translate(x, y + h / 2, z), c);
const box = (w: number, h: number, d: number, x: number, y: number, z: number, c: THREE.ColorRepresentation): THREE.BufferGeometry => paint(new THREE.BoxGeometry(w, h, d).translate(x, y, z), c);
const lamb = (): THREE.MeshLambertMaterial => new THREE.MeshLambertMaterial({ vertexColors: true });

const DEB_COL: number[] = [0xe8e8e0, 0x5a8ccc, 0xb4b4b8, 0x40905a, 0x6b8a3a, 0x5a4028, 0xcfe6ee, 0x9a9ea6, 0x8c4030, 0x807a72];
const DEB_DIM: [number, number, number][] = [[0.3, 0.02, 0.21], [0.26, 0.04, 0.2], [0.12, 0.12, 0.12], [0.1, 0.1, 0.28], [0.18, 0.02, 0.12], [1.2, 0.08, 0.08], [0.12, 0.02, 0.1], [2.0, 0.03, 1.2], [0.28, 0.14, 0.14], [0.6, 0.35, 0.5]];
const DEB_NOM = [0.2, 0.2, 0.2, 0.2, 0.2, 0.8, 0.15, 1.2, 0.5, 0.5];
const PLATE = [0xd8453c, 0x2b6cb0, 0xe0b23a, 0x2f9e6a, 0xeeeeee, 0x6b3fa0, 0xe8742a];
const SIGN_COL = [0x1d63b8, 0xd8453c, 0xeeeeee, 0xe0b23a];
const ASPECT_COL: Record<number, number> = { [RED]: 0xff2a1a, [YELLOW]: 0xffc61a, [GREEN]: 0x22e060, [NO_SIGNAL]: 0x2a2a2a };

export class PropsLayer {
  readonly group = new THREE.Group();
  /** 0..1: brightness of the street lamps (blackouts lower it) */
  lampPower = 1;
  private readonly veg: Vegetation;
  private readonly furn: Furniture;
  private readonly deb: Debris;
  private readonly sig: Signals;
  private readonly trunk: THREE.InstancedMesh;
  private readonly crowns: THREE.InstancedMesh[] = [];
  private readonly treeAnim: Float32Array;
  private readonly types = new Map<FurnitureType, { body: THREE.InstancedMesh; extra: THREE.InstancedMesh | null; items: number[] }>();
  private readonly itemAnim: Float32Array;
  private readonly debris: THREE.InstancedMesh;
  private readonly m = new THREE.Matrix4();
  private readonly q = new THREE.Quaternion();
  private readonly q2 = new THREE.Quaternion();
  private readonly v = new THREE.Vector3();
  private readonly v2 = new THREE.Vector3();
  private readonly sc = new THREE.Vector3();
  private readonly c = new THREE.Color();
  private readonly axis = new THREE.Vector3();
  private readonly eul = new THREE.Euler();
  private readonly yAxis = new THREE.Vector3(0, 1, 0);
  private readonly glow = radialTexture();
  private pools: THREE.InstancedMesh | null = null;
  private halos: THREE.Points | null = null;
  private night = 0;

  constructor(veg: Vegetation, furn: Furniture, deb: Debris, sig: Signals) {
    this.veg = veg;
    this.furn = furn;
    this.deb = deb;
    this.sig = sig;
    const add = (im: THREE.InstancedMesh): THREE.InstancedMesh => {
      im.frustumCulled = false;
      im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      this.group.add(im);
      return im;
    };
    // ---- trees
    const nt = Math.max(1, veg.trees.length);
    this.treeAnim = new Float32Array(nt);
    this.trunk = add(new THREE.InstancedMesh(new THREE.CylinderGeometry(1, 1.25, 1, 7).translate(0, 0.5, 0), new THREE.MeshLambertMaterial({ color: 0x5b4332 }), nt));
    const crownGeo = [lumpyCrown(0), lumpyCrown(1), new THREE.ConeGeometry(1, 2.2, 8)];
    for (let k = 0; k < 3; k++) {
      const mat = new THREE.MeshLambertMaterial({ flatShading: true });
      const im = add(new THREE.InstancedMesh(crownGeo[k]!, mat, nt));
      this.crowns.push(im);
    }

    // ---- furniture
    const nf = Math.max(1, furn.items.length);
    this.itemAnim = new Float32Array(nf);
    const defs: Record<FurnitureType, { geo: THREE.BufferGeometry; extra?: THREE.BufferGeometry; extraMat?: THREE.Material }> = {
      lamp: {
        geo: mergeGeometries([cyl(0.08, 8, 0, 0, 0, 0x6c7078), box(1.3, 0.08, 0.08, 0.6, 7.9, 0, 0x6c7078)])!,
        extra: box(0.55, 0.12, 0.28, 1.2, 7.82, 0, 0xffffff),
        extraMat: new THREE.MeshBasicMaterial({ vertexColors: true, toneMapped: false }),
      },
      sign: { geo: mergeGeometries([cyl(0.045, 2.6, 0, 0, 0, 0x888d94)])!, extra: box(0.06, 0.6, 0.6, 0, 2.45, 0, 0xffffff), extraMat: lamb() },
      bin: { geo: mergeGeometries([box(0.5, 0.9, 0.5, 0, 0.45, 0, 0x2f6b4f), box(0.56, 0.08, 0.56, 0, 0.92, 0, 0x244f3b)])! },
      signal: {
        geo: mergeGeometries([cyl(0.07, 5.4, 0, 0, 0, 0x4d5158), box(0.34, 1.0, 0.3, -0.12, 5.4, 0, 0x1c1e22)])!,
        extra: new THREE.SphereGeometry(0.2, 8, 6).translate(-0.3, 5.7, 0),
        extraMat: new THREE.MeshBasicMaterial({ toneMapped: false }),
      },
      billboard: {
        geo: mergeGeometries([cyl(0.12, 3.4, -2.2, 0, 0, 0x595d63), cyl(0.12, 3.4, 2.2, 0, 0, 0x595d63), box(6.2, 0.2, 0.25, 0, 3.4, 0, 0x595d63)])!,
        extra: box(6, 3, 0.16, 0, 5.0, 0, 0xffffff),
        extraMat: lamb(),
      },
      shopsign: { geo: box(0.05, 0.05, 0.05, 0, 0, 0, 0x888888), extra: box(1.6, 0.7, 0.1, 0, 0, 0, 0xffffff), extraMat: lamb() },
    };
    const counts = new Map<FurnitureType, number[]>();
    furn.items.forEach((it, i) => {
      const a = counts.get(it.type) ?? [];
      a.push(i);
      counts.set(it.type, a);
    });
    for (const [type, items] of counts) {
      const d = defs[type];
      const body = add(new THREE.InstancedMesh(d.geo, type === "bin" ? lamb() : lamb(), items.length));
      let extra: THREE.InstancedMesh | null = null;
      if (d.extra) extra = add(new THREE.InstancedMesh(d.extra, d.extraMat ?? lamb(), items.length));
      this.types.set(type, { body, extra, items });
    }

    for (const ch of this.group.children) {
      ch.castShadow = true;
      ch.receiveShadow = true;
    }

    // ---- street lighting at night
    const lamps = counts.get("lamp")?.length ?? 0;
    if (lamps) {
      const poolMat = new THREE.MeshBasicMaterial({ map: this.glow, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, fog: false });
      this.pools = add(new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), poolMat, lamps));
      this.pools.renderOrder = 3;
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(lamps * 3), 3).setUsage(THREE.DynamicDrawUsage));
      geo.setAttribute("color", new THREE.BufferAttribute(new Float32Array(lamps * 3), 3).setUsage(THREE.DynamicDrawUsage));
      this.halos = new THREE.Points(geo, new THREE.PointsMaterial({ map: this.glow, size: 8, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, fog: false }));
      this.halos.frustumCulled = false;
      this.group.add(this.halos);
    }

    // ---- debris
    this.debris = add(new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshLambertMaterial(), DEBRIS_MAX));
    this.debris.count = 0;
  }

  /** Tilt of the pose about the base: rotate about the horizontal axis perpendicular to direction `dirMap` (map angle) by `phi`. */
  private tiltQ(out: THREE.Quaternion, dirMap: number, phi: number): void {
    const dx = Math.cos(dirMap);
    const dz = -Math.sin(dirMap);
    this.axis.set(dz, 0, -dx);
    out.setFromAxisAngle(this.axis, phi);
  }

  draw(dtWall: number, time: number, engineT: number, wind: number, windDir: number, night: number): void {
    this.drawTrees(dtWall, time, wind, windDir);
    this.drawFurniture(dtWall, time, engineT, wind, windDir, night);
    this.drawDebris(time);
  }

  // ------------------------------------------------------------------------------------------------------ trees
  private drawTrees(dtWall: number, time: number, wind: number, windDir: number): void {
    const trees = this.veg.trees;
    const cn = [0, 0, 0];
    let nTrunk = 0;
    for (let i = 0; i < trees.length; i++) {
      const t = trees[i]!;
      const hh = hash01(i * 17 + 3);
      let phi: number;
      let dir = t.fall;
      let hide = false;
      if (t.state === 0) {
        const amp = 0.015 + 0.16 * Math.min(1, wind / Math.max(10, t.vc));
        phi = amp * Math.sin(time * (1.4 + wind * 0.05) + hh * 20) * 0.7 + amp * 0.5;
        dir = windDir;
        this.treeAnim[i] = 0;
      } else if (t.state === 1) {
        phi = t.lean * 0.5 + 0.03 * Math.sin(time * 3 + hh * 9);
        this.treeAnim[i] = 0;
      } else {
        this.treeAnim[i] = Math.min(1, this.treeAnim[i]! + dtWall / 2.5);
        const e = this.treeAnim[i]!;
        phi = 0.5 + (Math.PI / 2 - 0.5) * (e * e * (3 - 2 * e));
        if (t.state === 3) hide = true;
      }
      this.tiltQ(this.q, dir, phi);
      const trunkH = t.h * (t.species === 1 ? 0.85 : 0.55);
      const r = 0.16 + t.h * 0.012;
      if (t.state === 3) {
        // cut logs lying on the ground
        this.tiltQ(this.q, dir, Math.PI / 2 - 0.02);
        this.v.set(t.x, 0.18, -t.y);
        this.sc.set(r * 0.9, Math.min(4.5, t.h * 0.3), r * 0.9);
        this.m.compose(this.v, this.q, this.sc);
        this.trunk.setMatrixAt(nTrunk++, this.m);
        continue;
      }
      this.v.set(t.x, 0, -t.y);
      this.sc.set(r, trunkH, r);
      this.m.compose(this.v, this.q, this.sc);
      this.trunk.setMatrixAt(nTrunk++, this.m);
      if (!hide) {
        const sp = Math.min(2, t.species);
        const k = cn[sp]!++;
        const shrink = 1 - 0.45 * t.branch;
        const yoff = trunkH + t.crown * (t.species === 2 ? 1.0 : 0.55);
        this.v2.set(0, yoff, 0).applyQuaternion(this.q);
        this.v.set(t.x + this.v2.x, this.v2.y, -t.y + this.v2.z);
        const cs = t.crown * shrink;
        if (t.species === 1) this.sc.set(cs * 1.3, cs * 0.35, cs * 1.3);
        else if (t.species === 2) this.sc.set(cs * 0.75, cs * 1.1, cs * 0.75);
        else this.sc.set(cs, cs * 0.82, cs);
        this.m.compose(this.v, this.q, this.sc);
        const im = this.crowns[sp]!;
        im.setMatrixAt(k, this.m);
        const g = 0.35 + 0.18 * hh;
        const gr = t.species === 1 ? 0.3 : 0.18 + 0.2 * hh;
        this.c.setRGB(gr * (1 - t.branch) + 0.36 * t.branch, g * (1 - t.branch) + 0.28 * t.branch, 0.15 * (1 - t.branch) + 0.18 * t.branch);
        im.setColorAt(k, this.c);
      }
    }
    this.trunk.count = nTrunk;
    this.trunk.instanceMatrix.needsUpdate = true;
    for (let sp = 0; sp < 3; sp++) {
      const im = this.crowns[sp]!;
      im.count = cn[sp]!;
      im.instanceMatrix.needsUpdate = true;
      if (im.instanceColor) im.instanceColor.needsUpdate = true;
    }
  }

  private drawFurniture(dtWall: number, time: number, engineT: number, wind: number, windDir: number, night: number): void {
    const items = this.furn.items;
    this.night = night;
    let nPool = 0;
    for (const [type, rec] of this.types) {
      let n = 0;
      for (const idx of rec.items) {
        const it = items[idx]!;
        const hh = hash01(idx * 13 + 5);
        let phi = 0;
        let dir = it.fall;
        if (it.state === 0) {
          phi = type === "billboard" ? 0.004 * wind * Math.sin(time * 3 + hh * 9) : 0.0015 * wind * Math.sin(time * 2.2 + hh * 9);
          dir = windDir;
          this.itemAnim[idx] = 0;
        } else if (it.state === 1) phi = it.tilt * 0.7 + 0.02 * Math.sin(time * 4 + hh * 9);
        else {
          this.itemAnim[idx] = Math.min(1, this.itemAnim[idx]! + dtWall / 1.4);
          const e = this.itemAnim[idx]!;
          phi = 0.7 + (Math.PI / 2 - 0.7) * (e * e * (3 - 2 * e));
          if (type === "billboard" || type === "shopsign") phi = 0.1;
        }
        this.tiltQ(this.q, dir, phi);
        this.q2.setFromAxisAngle(this.yAxis, type === "lamp" || type === "bin" || type === "sign" ? it.rot + Math.PI / 2 : it.rot);
        this.q.multiply(this.q2);
        this.v.set(it.x, it.z, -it.y);
        this.sc.set(1, 1, 1);
        this.m.compose(this.v, this.q, this.sc);
        rec.body.setMatrixAt(n, this.m);
        if (rec.extra) {
          const detached = (type === "billboard" || type === "shopsign") && it.state === 2;
          this.m.compose(this.v, this.q, detached ? this.sc.set(0, 0, 0) : this.sc.set(1, 1, 1));
          rec.extra.setMatrixAt(n, this.m);
          this.extraColour(rec.extra, n, type, it, idx, night, engineT);
        }
        if (type === "lamp" && this.pools && this.halos) this.lampLight(nPool++, it);
        n++;
      }
      rec.body.count = n;
      rec.body.instanceMatrix.needsUpdate = true;
      if (rec.extra) {
        rec.extra.count = n;
        rec.extra.instanceMatrix.needsUpdate = true;
        if (rec.extra.instanceColor) rec.extra.instanceColor.needsUpdate = true;
      }
    }
    this.finishLights();
  }

  /** Halo at the lamp head and a pool of light under it (`this.q` / `this.v` hold the pose of the lamp). */
  private lampLight(i: number, it: Item): void {
    const power = it.state === 2 ? 0 : this.lampPower;
    const k = this.night * this.night * power;
    this.v2.set(1.2, 7.7, 0).applyQuaternion(this.q).add(this.v);
    const pos = this.halos!.geometry.getAttribute("position") as THREE.BufferAttribute;
    const col = this.halos!.geometry.getAttribute("color") as THREE.BufferAttribute;
    pos.setXYZ(i, this.v2.x, this.v2.y, this.v2.z);
    col.setXYZ(i, 0.9 * k, 0.62 * k, 0.3 * k);
    const size = k > 0.01 ? 24 : 0;
    this.m.makeScale(size, 1, size).setPosition(this.v2.x, 0.14, this.v2.z);
    this.pools!.setMatrixAt(i, this.m);
    this.pools!.setColorAt(i, this.c.setRGB(0.75 * k, 0.48 * k, 0.2 * k));
  }

  /** Lamp halos keep a visible size when the whole table is seen from far away. */
  setViewDistance(d: number): void {
    if (this.halos) (this.halos.material as THREE.PointsMaterial).size = 8 * Math.min(2.2, Math.max(1, d / 1400));
  }

  private finishLights(): void {
    if (!this.pools || !this.halos) return;
    const on = this.night > 0.02;
    this.pools.visible = on;
    this.halos.visible = on;
    this.pools.instanceMatrix.needsUpdate = true;
    if (this.pools.instanceColor) this.pools.instanceColor.needsUpdate = true;
    this.halos.geometry.getAttribute("position").needsUpdate = true;
    this.halos.geometry.getAttribute("color").needsUpdate = true;
  }

  private extraColour(im: THREE.InstancedMesh, n: number, type: FurnitureType, it: Item, idx: number, night: number, t: number): void {
    const c = this.c;
    switch (type) {
      case "lamp": {
        const lit = it.state === 2 ? 0 : this.lampPower;
        const base = 0.42 + 0.58 * night * lit;
        c.setRGB(1.0 * base, 0.86 * base, 0.58 * base * (0.8 + 0.2 * night));
        if (lit === 0 || (night < 0.05 && lit > 0)) c.setRGB(0.42, 0.42, 0.4);
        break;
      }
      case "signal": {
        const a = this.sig.aspect(it.node, it.link, t);
        c.setHex(it.state === 2 ? 0x222222 : ASPECT_COL[a] ?? 0x2a2a2a);
        break;
      }
      case "sign":
        c.setHex(SIGN_COL[Math.floor(hash01(idx * 3 + 1) * SIGN_COL.length)]!);
        break;
      default:
        c.setHex(PLATE[Math.floor(hash01(idx * 5 + 2) * PLATE.length)]!);
    }
    im.setColorAt(n, c);
  }

  // ---------------------------------------------------------------------------------------------------- debris
  private drawDebris(time: number): void {
    const d = this.deb;
    let n = 0;
    for (let i = 0; i < DEBRIS_MAX; i++) {
      const st = d.state[i]!;
      if (st === 0) continue;
      const k = d.kind[i]!;
      const dim = DEB_DIM[k]!;
      const f = Math.min(2.5, Math.max(0.6, d.size[i]! / DEB_NOM[k]!));
      const h1 = hash01(i * 7 + 1);
      let y = dim[1]! * f * 0.5 + 0.02;
      let rx = 0;
      let rz = 0;
      if (st === AIR) {
        y = d.z[i]!;
        rx = time * (2 + h1 * 4);
        rz = time * (1 + h1 * 3);
      } else if (st === FLOAT) {
        y = 0.1 + d.z[i]! + 0.02 * Math.sin(time * 2 + i);
      } else if (st === LODGED) {
        y += 0.1 + d.z[i]!;
      }
      this.q.setFromEuler(this.eul.set(rx, h1 * 6.283, rz));
      this.v.set(d.x[i]!, y, -d.y[i]!);
      this.sc.set(dim[0]! * f, dim[1]! * f, dim[2]! * f);
      this.m.compose(this.v, this.q, this.sc);
      this.debris.setMatrixAt(n, this.m);
      this.debris.setColorAt(n, this.c.setHex(DEB_COL[k]!));
      n++;
    }
    this.debris.count = n;
    this.debris.instanceMatrix.needsUpdate = true;
    if (this.debris.instanceColor) this.debris.instanceColor.needsUpdate = true;
  }

  dispose(): void {
    for (const ch of this.group.children) {
      const im = ch as THREE.InstancedMesh;
      im.geometry.dispose();
      (im.material as THREE.Material).dispose();
      if (im.isInstancedMesh) im.dispose();
    }
    this.glow.dispose();
  }
}

/** A tree crown made of a few overlapping lumps (deterministic), about unit radius. */
function lumpyCrown(kind: number): THREE.BufferGeometry {
  const lumps: [number, number, number, number][] = kind === 0
    ? [[0, 0, 0, 0.82], [0.48, -0.12, 0.2, 0.55], [-0.42, 0.05, -0.3, 0.6], [0.05, 0.45, -0.1, 0.55], [-0.15, -0.15, 0.5, 0.5]]
    : [[0, 0, 0, 0.9], [0.55, 0, -0.2, 0.55], [-0.55, -0.05, 0.15, 0.55], [0.1, 0.25, 0.55, 0.5]];
  return mergeGeometries(lumps.map(([x, y, z, r]) => new THREE.IcosahedronGeometry(r, 1).translate(x, y, z)))!;
}
