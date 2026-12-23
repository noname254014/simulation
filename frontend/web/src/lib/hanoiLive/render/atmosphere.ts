/**
 * Sky, light, fog, rain and lightning of the living city.
 *
 *   sun elevation   el = sin(pi (hour - 6) / 12): day factor smoothstep(-0.05, 0.35, el), night factor 1 - smoothstep(-0.12, 0.12, el) (lit windows),
 *                   dusk tint around el = 0.
 *   storm darkness  `Weather.storm` (0..1) dims the sun / hemisphere light and greys the sky; fog shortens the visibility range.
 *   rain            LineSegments whose positions are computed in the vertex shader (no per-frame CPU work): a box of streaks around the camera target
 *                   wraps in x / z / y; the streak direction follows (wind x 0.8, -9 m/s fall); the number of drawn streaks follows the intensity.
 *   lightning       random flash in heavy storms, decays with e^(-9 t).
 * Only visual: it reads the weather state, it never feeds anything back into the physics.
 */
import * as THREE from "three";
import type { CityScene } from "../../hanoiCity/CityScene";

const RAIN_N = 9000;

const smooth = (a: number, b: number, x: number): number => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

export interface AtmoInput {
  hour: number;
  storm: number;
  fog: number;
  rainMmH: number;
  windU: number;
  windV: number;
  heatC: number;
}

export class Atmosphere {
  night = 0;
  day = 1;
  flash = 0;
  private readonly cs: CityScene;
  private readonly rain: THREE.LineSegments;
  private readonly uni: { uTime: { value: number }; uCenter: { value: THREE.Vector3 }; uHalf: { value: number }; uVel: { value: THREE.Vector3 }; uLen: { value: number }; uAlpha: { value: number } };
  private readonly tmpA = new THREE.Color();
  private readonly tmpB = new THREE.Color();
  private clock = 0;

  constructor(cs: CityScene) {
    this.cs = cs;
    const seed = new Float32Array(RAIN_N * 2 * 3);
    const end = new Float32Array(RAIN_N * 2);
    const pos = new Float32Array(RAIN_N * 2 * 3);
    for (let i = 0; i < RAIN_N; i++) {
      const a = Math.random();
      const b = Math.random();
      const c = Math.random();
      for (let k = 0; k < 2; k++) {
        seed.set([a, b, c], (i * 2 + k) * 3);
        end[i * 2 + k] = k;
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.setAttribute("aSeed", new THREE.BufferAttribute(seed, 3));
    g.setAttribute("aEnd", new THREE.BufferAttribute(end, 1));
    this.uni = { uTime: { value: 0 }, uCenter: { value: new THREE.Vector3() }, uHalf: { value: 200 }, uVel: { value: new THREE.Vector3(0, -9, 0) }, uLen: { value: 2.2 }, uAlpha: { value: 0.4 } };
    const mat = new THREE.ShaderMaterial({
      uniforms: this.uni,
      transparent: true,
      depthWrite: false,
      vertexShader: /* glsl */ `
        attribute vec3 aSeed; attribute float aEnd;
        uniform float uTime; uniform vec3 uCenter; uniform float uHalf; uniform vec3 uVel; uniform float uLen;
        void main() {
          float box = uHalf * 2.0;
          vec3 p = aSeed * box + uVel * uTime;
          p.x = mod(p.x, box) - uHalf;
          p.z = mod(p.z, box) - uHalf;
          p.y = mod(p.y, box);
          p += vec3(uCenter.x, 0.0, uCenter.z);
          p -= normalize(uVel) * uLen * aEnd;
          gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        uniform float uAlpha;
        void main() { gl_FragColor = vec4(0.78, 0.86, 0.95, uAlpha); }`,
    });
    this.rain = new THREE.LineSegments(g, mat);
    this.rain.frustumCulled = false;
    this.rain.visible = false;
    cs.scene.add(this.rain);
  }

  update(inp: AtmoInput, dtWall: number): void {
    const cs = this.cs;
    this.clock += dtWall;
    const el = Math.sin((Math.PI * (inp.hour - 6)) / 12);
    this.day = smooth(-0.05, 0.35, el);
    this.night = 1 - smooth(-0.12, 0.12, el);
    const dusk = Math.exp(-((el / 0.16) ** 2));
    const storm = inp.storm;
    // lightning
    if (storm > 0.55 && inp.rainMmH > 25 && Math.random() < dtWall * 0.12 * storm) this.flash = 1;
    this.flash *= Math.exp(-9 * dtWall);
    // sky
    const sky = this.tmpA.setRGB(0.61, 0.78, 0.9).lerp(this.tmpB.setRGB(0.03, 0.045, 0.1), 1 - this.day);
    sky.r += 0.5 * dusk * 0.5;
    sky.g += 0.25 * dusk * 0.5;
    sky.b += 0.1 * dusk * 0.5;
    sky.lerp(this.tmpB.setRGB(0.38, 0.4, 0.43).multiplyScalar(0.25 + 0.75 * this.day), storm * 0.8);
    sky.lerp(this.tmpB.setRGB(0.72, 0.74, 0.76).multiplyScalar(0.2 + 0.8 * this.day), inp.fog * 0.7);
    if (inp.heatC > 0) sky.lerp(this.tmpB.setRGB(0.95, 0.85, 0.7), Math.min(0.3, inp.heatC / 40));
    sky.lerp(this.tmpB.setRGB(0.85, 0.9, 1), this.flash * 0.45);
    cs.bg.copy(sky);
    const fog = cs.scene.fog as THREE.Fog | null;
    if (fog) {
      fog.color.copy(sky);
      fog.near = Math.max(30, 1500 * (1 - 0.97 * inp.fog) * (1 - 0.35 * storm));
      fog.far = Math.max(380, 6500 * (1 - 0.82 * inp.fog) * (1 - 0.3 * storm));
    }
    cs.hemi.intensity = 0.2 + 0.8 * this.day * (1 - 0.45 * storm) + this.flash * 0.9;
    cs.sun.intensity = 1.2 * this.day * (1 - 0.75 * storm);
    const ang = (Math.PI * (inp.hour - 6)) / 12;
    cs.sun.position.set(-Math.cos(ang) * 900, Math.max(40, Math.sin(ang) * 900), 500);
    cs.sun.color.setRGB(1, 0.95 - 0.25 * dusk, 0.85 - 0.4 * dusk);

    // rain
    const r = inp.rainMmH;
    if (r > 0.25) {
      this.rain.visible = true;
      const tgt = cs.controls.target;
      const dist = cs.camera.position.distanceTo(tgt);
      const half = Math.min(650, Math.max(90, dist * 0.55));
      this.uni.uHalf.value = half;
      this.uni.uCenter.value.set(tgt.x, 0, tgt.z);
      this.uni.uTime.value = this.clock;
      this.uni.uVel.value.set(inp.windU * 0.8, -9.5, -inp.windV * 0.8);
      this.uni.uLen.value = 1.4 + half * 0.012;
      this.uni.uAlpha.value = Math.min(0.55, 0.16 + r / 140);
      const n = Math.floor(RAIN_N * Math.min(1, 0.08 + r / 70));
      this.rain.geometry.setDrawRange(0, n * 2);
    } else this.rain.visible = false;
  }

  dispose(): void {
    this.cs.scene.remove(this.rain);
    this.rain.geometry.dispose();
    (this.rain.material as THREE.Material).dispose();
  }
}
