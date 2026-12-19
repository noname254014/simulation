/**
 * Ground and flood water of the living city.
 *
 *   ground mesh  - one vertex per grid corner (values = mean of the adjacent cells), flat at y = -0.03, colour from land cover, elevation shade,
 *                  soil wetness (`Flood.wet`, darker) and mud (`Surface.mud`, brown); water cells (lake / river) are blue.
 *   flood mesh   - same grid, vertex height 0.10 + scale x d, d = water depth above the permanent water level (`Flood.h - h0`); vertices with
 *                  d < 4 mm are sunk under the ground so only the wet area is visible; vertex alpha ramps 0 -> 0.82 between 1 and 12 cm and
 *                  the tone goes from tan (shallow, sediment-laden) to dark brown (deep).
 * `update()` is called at ~2 Hz (the flood field itself changes on a seconds scale); nothing is allocated per call.
 */
import * as THREE from "three";
import type { Flood } from "../environment/flood";
import type { Terrain } from "../environment/terrain";
import type { Surface } from "../physics/surface";

export class LiveGround {
  readonly ground: THREE.Mesh;
  readonly flood: THREE.Mesh;
  /** visual multiplier of the water depth (1 = true scale) */
  scale = 1;
  private readonly terrain: Terrain;
  private readonly fl: Flood;
  private readonly surface: Surface;
  private readonly h0: Float32Array;
  private readonly gPos: Float32Array;
  private readonly gCol: Float32Array;
  private readonly wPos: Float32Array;
  private readonly wCol: Float32Array;
  private readonly nxv: number;
  private readonly nyv: number;
  private readonly zMin: number;
  private readonly zMax: number;
  private readonly wmat: THREE.MeshBasicMaterial;

  constructor(terrain: Terrain, flood: Flood, surface: Surface) {
    this.terrain = terrain;
    this.fl = flood;
    this.surface = surface;
    const g = terrain.grid;
    this.nxv = g.nx + 1;
    this.nyv = g.ny + 1;
    this.h0 = Float32Array.from(flood.h);
    let zmin = Infinity;
    let zmax = -Infinity;
    for (let i = 0; i < terrain.z.length; i++) {
      const z = terrain.z[i]!;
      if (z < zmin) zmin = z;
      if (z > zmax) zmax = z;
    }
    this.zMin = zmin;
    this.zMax = Math.max(zmax, zmin + 1);
    const nv = this.nxv * this.nyv;
    this.gPos = new Float32Array(nv * 3);
    this.gCol = new Float32Array(nv * 3);
    this.wPos = new Float32Array(nv * 3);
    this.wCol = new Float32Array(nv * 4);
    for (let j = 0; j < this.nyv; j++) {
      for (let i = 0; i < this.nxv; i++) {
        const k = j * this.nxv + i;
        const x = g.x0 + i * g.dx;
        const y = g.y0 + j * g.dx;
        this.gPos.set([x, -0.03, -y], k * 3);
        this.wPos.set([x, -0.6, -y], k * 3);
      }
    }
    const idx: number[] = [];
    for (let j = 0; j < g.ny; j++) {
      for (let i = 0; i < g.nx; i++) {
        const a = j * this.nxv + i;
        const b = a + 1;
        const c = a + this.nxv;
        const d = c + 1;
        // counter-clockwise seen from above (three: +y up, z = -north)
        idx.push(a, c, b, b, c, d);
      }
    }
    const mk = (pos: Float32Array, col: Float32Array, itemCol: number): THREE.BufferGeometry => {
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage));
      geo.setAttribute("color", new THREE.BufferAttribute(col, itemCol).setUsage(THREE.DynamicDrawUsage));
      geo.setIndex(idx);
      geo.computeBoundingSphere();
      return geo;
    };
    const gmat = new THREE.MeshLambertMaterial({ vertexColors: true });
    this.ground = new THREE.Mesh(mk(this.gPos, this.gCol, 3), gmat);
    this.ground.up.set(0, 1, 0);
    this.wmat = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, side: THREE.DoubleSide });
    this.flood = new THREE.Mesh(mk(this.wPos, this.wCol, 4), this.wmat);
    this.flood.renderOrder = 4;
    this.flood.frustumCulled = false;
    this.ground.frustumCulled = false;
    this.update();
  }

  /** Brightness of the water (night). */
  setLight(f: number): void {
    this.wmat.color.setScalar(f);
  }

  update(): void {
    const g = this.terrain.grid;
    const { nx, ny } = g;
    const paved = this.terrain.paved;
    const phi = this.terrain.phi;
    const water = this.terrain.water;
    const z = this.terrain.z;
    const wet = this.fl.wet;
    const mud = this.surface.mud;
    const h = this.fl.h;
    const dz = this.zMax - this.zMin;
    const sc = this.scale;
    for (let j = 0; j < this.nyv; j++) {
      for (let i = 0; i < this.nxv; i++) {
        let n = 0;
        let r = 0;
        let gg = 0;
        let b = 0;
        let depth = 0;
        for (let dj = -1; dj <= 0; dj++) {
          for (let di = -1; di <= 0; di++) {
            const ci = i + di;
            const cj = j + dj;
            if (ci < 0 || cj < 0 || ci >= nx || cj >= ny) continue;
            const c = cj * nx + ci;
            n++;
            let cr: number;
            let cg: number;
            let cb: number;
            if (water[c]) {
              cr = 0.16;
              cg = 0.4;
              cb = 0.6;
            } else {
              const grass = paved[c] ? 0 : Math.min(1, Math.max(0, (phi[c]! - 0.7) / 0.3));
              cr = 0.49 + (0.40 - 0.49) * grass;
              cg = 0.51 + (0.52 - 0.51) * grass;
              cb = 0.47 + (0.33 - 0.47) * grass;
              const shade = 0.93 + 0.07 * ((z[c]! - this.zMin) / dz);
              const dark = 1 - 0.28 * wet[c]!;
              const m = Math.min(1, mud[c]!) * 0.8;
              cr = (cr * shade * dark) * (1 - m) + 0.33 * m;
              cg = (cg * shade * dark) * (1 - m) + 0.25 * m;
              cb = (cb * shade * dark) * (1 - m) + 0.17 * m;
            }
            r += cr;
            gg += cg;
            b += cb;
            depth += Math.max(0, h[c]! - this.h0[c]!);
          }
        }
        const k = j * this.nxv + i;
        if (n > 0) {
          // colours above are written as display (sRGB-like) values; the renderer treats vertex colours as linear -> square (gamma ~2)
          this.gCol[k * 3] = (r / n) ** 2;
          this.gCol[k * 3 + 1] = (gg / n) ** 2;
          this.gCol[k * 3 + 2] = (b / n) ** 2;
          depth /= n;
        }
        if (depth < 0.004) {
          this.wPos[k * 3 + 1] = -0.6;
          this.wCol[k * 4 + 3] = 0;
        } else {
          this.wPos[k * 3 + 1] = 0.1 + sc * depth;
          const a = Math.min(1, Math.max(0, (depth - 0.01) / 0.11));
          const deep = Math.min(1, depth / 1.5);
          this.wCol[k * 4] = (0.42 - 0.2 * deep) ** 2;
          this.wCol[k * 4 + 1] = (0.35 - 0.17 * deep) ** 2;
          this.wCol[k * 4 + 2] = (0.25 - 0.12 * deep) ** 2;
          this.wCol[k * 4 + 3] = a * 0.82;
        }
      }
    }
    (this.ground.geometry.getAttribute("color") as THREE.BufferAttribute).needsUpdate = true;
    (this.flood.geometry.getAttribute("position") as THREE.BufferAttribute).needsUpdate = true;
    (this.flood.geometry.getAttribute("color") as THREE.BufferAttribute).needsUpdate = true;
  }

  dispose(): void {
    this.ground.geometry.dispose();
    (this.ground.material as THREE.Material).dispose();
    this.flood.geometry.dispose();
    this.wmat.dispose();
  }
}
