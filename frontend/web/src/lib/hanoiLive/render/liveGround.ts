/**
 * Ground and flood water of the living city.
 *
 *   ground mesh  - one vertex per grid corner (values = mean of the adjacent cells), flat at y = -0.03, colour from land cover, elevation shade,
 *                  soil wetness (`Flood.wet`, darker and slightly glossy tone) and mud (`Surface.mud`, brown); water cells (lake / river) are blue.
 *   flood mesh   - same grid, vertex height 0.10 + scale x d, d = water depth above the permanent water level (`Flood.h - h0`); vertices with
 *                  d < 1 cm are sunk under the ground so only the wet area is visible.  A lake or the river counts only once it has risen
 *                  by `BODY_RISE_SHOWN` (rain lifting a lake by a few cm is not flooding, and the KPIs leave water bodies out too).
 *                  Two styles of the same data:
 *                    "real"  silt-laden water (tan when shallow, dark brown when deep) with small waves and a sky reflection,
 *                    "depth" flat colour per depth class (`DEPTH_CLASSES`, also used by the legend) over a muted base map, with contour lines
 *                            at the class limits.  The depth is the true one; the exaggeration only raises the surface.
 * `update()` is called at ~2 Hz (the flood field itself changes on a seconds scale); nothing is allocated per call.
 */
import * as THREE from "three";
import type { Flood } from "../environment/flood";
import type { Terrain } from "../environment/terrain";
import type { Surface } from "../physics/surface";
import { DEPTH_CLASSES, DEPTH_MIN, WAVE_GLSL, type SkyUniforms, type WaterStyle } from "./theme";

const lin = (hex: string): [number, number, number] => {
  const c = new THREE.Color(hex);
  return [c.r, c.g, c.b];
};
const LAND = lin("#aaa28f"); // paved block ground
const GRASS = lin("#6f9150");
const WATER = lin("#2e6f8e");
const MUD = lin("#6b4f33");
/** Rise of a lake or river [m] from which it is drawn as flood water. */
export const BODY_RISE_SHOWN = 0.3;

const classGlsl = (): string => {
  const parts = DEPTH_CLASSES.map((c) => {
    const [r, g, b] = lin(c.colour);
    return `vec3(${r.toFixed(4)}, ${g.toFixed(4)}, ${b.toFixed(4)})`;
  });
  const limits = DEPTH_CLASSES.slice(0, -1).map((c) => c.upTo.toFixed(3));
  return `
vec3 depthColour(float d) {
  vec3 c = ${parts[0]};
  ${limits.map((l, i) => `c = mix(c, ${parts[i + 1]}, step(${l}, d));`).join("\n  ")}
  return c;
}
float depthLine(float d) {
  float w = max(fwidth(d), 0.004);
  return max(max(1.0 - smoothstep(0.0, w * 1.2, abs(d - ${limits[0]})), 1.0 - smoothstep(0.0, w * 1.2, abs(d - ${limits[1]}))),
             max(1.0 - smoothstep(0.0, w * 1.2, abs(d - ${limits[2]})), 1.0 - smoothstep(0.0, w * 1.2, abs(d - ${limits[3]}))));
}
`;
};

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
  private readonly wDepth: Float32Array;
  private readonly nxv: number;
  private readonly nyv: number;
  private readonly zMin: number;
  private readonly zMax: number;
  private readonly gmat: THREE.MeshLambertMaterial;
  private readonly wmat: THREE.ShaderMaterial;
  private mute = 0;

  constructor(terrain: Terrain, flood: Flood, surface: Surface, sky: SkyUniforms) {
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
    this.wDepth = new Float32Array(nv);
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
        idx.push(a, b, c, b, d, c);
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(this.gPos, 3));
    geo.setAttribute("color", new THREE.BufferAttribute(this.gCol, 3).setUsage(THREE.DynamicDrawUsage));
    geo.setIndex(idx);
    geo.computeVertexNormals();
    geo.computeBoundingSphere();
    this.gmat = new THREE.MeshLambertMaterial({ vertexColors: true });
    this.ground = new THREE.Mesh(geo, this.gmat);
    this.ground.receiveShadow = true;
    this.ground.frustumCulled = false;

    const wgeo = new THREE.BufferGeometry();
    wgeo.setAttribute("position", new THREE.BufferAttribute(this.wPos, 3).setUsage(THREE.DynamicDrawUsage));
    wgeo.setAttribute("aDepth", new THREE.BufferAttribute(this.wDepth, 1).setUsage(THREE.DynamicDrawUsage));
    wgeo.setIndex(idx);
    const uniforms = Object.assign(THREE.UniformsUtils.clone(THREE.UniformsLib.fog), sky, { uData: { value: 0 } });
    this.wmat = new THREE.ShaderMaterial({
      uniforms,
      fog: true,
      transparent: true,
      depthWrite: false,
      side: THREE.DoubleSide,
      vertexShader: /* glsl */ `
        attribute float aDepth;
        varying float vD;
        varying vec3 vW;
        #include <fog_pars_vertex>
        void main() {
          vD = aDepth;
          vec4 w = modelMatrix * vec4(position, 1.0);
          vW = w.xyz;
          vec4 mvPosition = viewMatrix * w;
          gl_Position = projectionMatrix * mvPosition;
          #include <fog_vertex>
        }`,
      fragmentShader: /* glsl */ `
        uniform float uTime; uniform vec3 uSunDir; uniform vec3 uSunColor; uniform vec3 uSkyColor; uniform float uLight; uniform float uData;
        varying float vD;
        varying vec3 vW;
        #include <fog_pars_fragment>
        ${WAVE_GLSL}
        ${classGlsl()}
        void main() {
          if (vD < (uData > 0.5 ? ${DEPTH_MIN.toFixed(3)} : 0.01)) discard;
          float cover = smoothstep(0.01, 0.1, vD);
          vec3 n = waveNormal(vW.xz * 2.3, uTime * 1.4, 0.07);
          vec3 v = normalize(cameraPosition - vW);
          float spec = pow(max(dot(reflect(-uSunDir, n), v), 0.0), 90.0);
          vec3 col;
          float a;
          if (uData > 0.5) {
            col = depthColour(vD) * (0.55 + 0.45 * uLight);
            col = mix(col, vec3(0.93), depthLine(vD) * 0.55);
            col += uSunColor * spec * 0.2;
            a = mix(0.6, 0.92, smoothstep(0.08, 0.14, vD));
          } else {
            float deep = clamp(vD / 1.5, 0.0, 1.0);
            vec3 mud = mix(vec3(0.23, 0.14, 0.062), vec3(0.06, 0.038, 0.018), deep) * (0.2 + 0.8 * uLight);
            float fres = pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 3.0);
            float ripple = smoothstep(0.35, 0.9, n.x * 14.0 + n.z * 9.0) * 0.12;
            col = mix(mud, uSkyColor, 0.12 + 0.45 * fres + ripple) + uSunColor * spec * 0.7;
            // thin foam line along the water's edge
            col += vec3(0.25, 0.23, 0.2) * uLight * (1.0 - smoothstep(0.015, 0.06, vD));
            a = cover * 0.88;
          }
          gl_FragColor = vec4(col, a);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
          #include <fog_fragment>
        }`,
    });
    this.flood = new THREE.Mesh(wgeo, this.wmat);
    this.flood.renderOrder = 4;
    this.flood.frustumCulled = false;
    this.update();
  }

  setStyle(style: WaterStyle): void {
    this.wmat.uniforms.uData!.value = style === "depth" ? 1 : 0;
    const m = style === "depth" ? 1 : 0;
    if (m !== this.mute) {
      this.mute = m;
      this.update();
    }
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
    const mute = this.mute * 0.85;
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
              [cr, cg, cb] = WATER;
            } else {
              const grass = paved[c] ? 0 : Math.min(1, Math.max(0, (phi[c]! - 0.7) / 0.3));
              // a little field-to-field variation on unpaved land (decorative)
              const patch = 1 + grass * 0.22 * (((Math.imul((ci >> 2) * 73856093 ^ (cj >> 1) * 19349663, 83492791) >>> 24) / 255) - 0.5);
              const shade = (0.82 + 0.18 * ((z[c]! - this.zMin) / dz)) * (1 - 0.42 * wet[c]!) * patch;
              const m = Math.min(1, mud[c]!) * 0.85;
              cr = (LAND[0] + (GRASS[0] - LAND[0]) * grass) * shade * (1 - m) + MUD[0] * m;
              cg = (LAND[1] + (GRASS[1] - LAND[1]) * grass) * shade * (1 - m) + MUD[1] * m;
              cb = (LAND[2] + (GRASS[2] - LAND[2]) * grass) * shade * (1 - m) + MUD[2] * m;
            }
            r += cr;
            gg += cg;
            b += cb;
            const rise = Math.max(0, h[c]! - this.h0[c]!);
            depth += water[c] && rise < BODY_RISE_SHOWN ? 0 : rise;
          }
        }
        const k = j * this.nxv + i;
        if (n > 0) {
          r /= n;
          gg /= n;
          b /= n;
          const grey = 0.3 * r + 0.6 * gg + 0.1 * b;
          this.gCol[k * 3] = r + (grey - r) * mute;
          this.gCol[k * 3 + 1] = gg + (grey - gg) * mute;
          this.gCol[k * 3 + 2] = b + (grey - b) * mute;
          depth /= n;
        }
        this.wDepth[k] = depth;
        this.wPos[k * 3 + 1] = depth < 0.01 ? -0.6 : 0.1 + sc * depth;
      }
    }
    (this.ground.geometry.getAttribute("color") as THREE.BufferAttribute).needsUpdate = true;
    (this.flood.geometry.getAttribute("position") as THREE.BufferAttribute).needsUpdate = true;
    (this.flood.geometry.getAttribute("aDepth") as THREE.BufferAttribute).needsUpdate = true;
  }

  dispose(): void {
    this.ground.geometry.dispose();
    this.gmat.dispose();
    this.flood.geometry.dispose();
    this.wmat.dispose();
  }
}
