/**
 * Permanent water (lake, river) of the living city: the map polygons clipped to the terrain grid, with small moving waves, a sky reflection and a
 * sun glint.  Flood water is drawn by `liveGround.ts`; this layer never changes with the simulation.
 */
import * as THREE from "three";
import { ribbonGeometry, waterAreaGeometry } from "../../hanoiCity/geometry";
import type { CityBundle } from "../../hanoiCity/types";
import type { MapBounds } from "./diorama";
import { WAVE_GLSL, type SkyUniforms } from "./theme";

type Ring = [number, number][];

/** Sutherland-Hodgman clip of a polygon to the rectangle `b` (map coordinates). */
export function clipToBounds(ring: Ring, b: MapBounds): Ring {
  const planes: ((p: [number, number]) => number)[] = [(p) => p[0] - b.x0, (p) => b.x1 - p[0], (p) => p[1] - b.y0, (p) => b.y1 - p[1]];
  let out = ring;
  for (const side of planes) {
    const inp = out;
    out = [];
    for (let i = 0; i < inp.length; i++) {
      const a = inp[i]!;
      const c = inp[(i + 1) % inp.length]!;
      const da = side(a);
      const dc = side(c);
      if (da >= 0) out.push(a);
      if (da >= 0 !== dc >= 0) {
        const t = da / (da - dc);
        out.push([a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t]);
      }
    }
    if (!out.length) break;
  }
  return out;
}

export class WaterLayer {
  readonly group = new THREE.Group();
  private readonly mat: THREE.ShaderMaterial;

  constructor(water: CityBundle["water"], bounds: MapBounds, sky: SkyUniforms) {
    const uniforms = Object.assign(THREE.UniformsUtils.clone(THREE.UniformsLib.fog), sky);
    this.mat = new THREE.ShaderMaterial({
      uniforms,
      fog: true,
      vertexShader: /* glsl */ `
        #include <fog_pars_vertex>
        varying vec3 vW;
        void main() {
          vec4 w = modelMatrix * vec4(position, 1.0);
          vW = w.xyz;
          vec4 mvPosition = viewMatrix * w;
          gl_Position = projectionMatrix * mvPosition;
          #include <fog_vertex>
        }`,
      fragmentShader: /* glsl */ `
        uniform float uTime; uniform vec3 uSunDir; uniform vec3 uSunColor; uniform vec3 uSkyColor; uniform float uLight;
        varying vec3 vW;
        #include <fog_pars_fragment>
        ${WAVE_GLSL}
        void main() {
          vec3 n = waveNormal(vW.xz, uTime, 0.09);
          vec3 v = normalize(cameraPosition - vW);
          float fres = pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 4.0);
          vec3 deep = vec3(0.016, 0.085, 0.12) * (0.25 + 0.75 * uLight);
          vec3 col = mix(deep, uSkyColor, 0.18 + 0.7 * fres);
          float spec = pow(max(dot(reflect(-uSunDir, n), v), 0.0), 120.0);
          col += uSunColor * spec * 0.8;
          gl_FragColor = vec4(col, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
          #include <fog_fragment>
        }`,
    });
    for (const a of water.areas) {
      const ring = clipToBounds(a.xy as Ring, bounds);
      const holes = (a.holes ?? []).map((h) => clipToBounds(h as Ring, bounds));
      if (ring.length >= 3) this.add(new THREE.Mesh(waterAreaGeometry(ring, holes), this.mat), 0.05);
    }
    // a river that has its own polygon needs no centre-line ribbon on top
    const mappedRiver = water.areas.some((a) => a.kind === "river");
    for (const l of water.lines) {
      if (l.kind !== "river" && l.kind !== "canal") continue;
      if (l.kind === "river" && mappedRiver) continue;
      // lines are thin ribbons; only the part inside the model is drawn
      const pts = (l.xy as Ring).map(([x, y]): [number, number] => [Math.min(bounds.x1, Math.max(bounds.x0, x)), Math.min(bounds.y1, Math.max(bounds.y0, y))]);
      this.add(new THREE.Mesh(ribbonGeometry(pts, l.kind === "river" ? 24 : 8, 0.05), this.mat), 0);
    }
  }

  private add(m: THREE.Mesh, y: number): void {
    m.position.y = y;
    this.group.add(m);
  }

  dispose(): void {
    for (const ch of this.group.children) (ch as THREE.Mesh).geometry.dispose();
    this.mat.dispose();
  }
}
