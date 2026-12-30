/**
 * Sky, light, fog, rain and lightning of the living city.
 *
 *   sun elevation   el = sin(pi (hour - 6) / 12): day factor smoothstep(-0.05, 0.35, el), night factor 1 - smoothstep(-0.12, 0.12, el) (lit windows),
 *                   dusk tint around el = 0.  Below the horizon the same directional light becomes a dim blue moon on the opposite side.
 *   storm darkness  `Weather.storm` (0..1) dims the sun / hemisphere light and greys the sky; fog shortens the visibility range.
 *   city glow       warm light from below at night, scaled by grid power: a blackout leaves only the moon.
 *   shadows         one directional shadow map fitted around the camera target (follows the view).
 *   rain            LineSegments whose positions are computed in the vertex shader (no per-frame CPU work): a flat box of streaks around the camera
 *                   target that widens with the viewing distance and fades a little when seen from far away
 *                   wraps in x / z / y; the streak direction follows (wind x 0.8, -9 m/s fall); the number of drawn streaks follows the intensity.
 *   lightning       random flash in heavy storms, decays with e^(-9 t).
 * Only visual: it reads the weather state, it never feeds anything back into the physics.
 */
import * as THREE from "three";
import type { CityScene } from "../../hanoiCity/CityScene";
import { SkyDome } from "./skyDome";
import type { SkyUniforms } from "./theme";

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
  /** grid power 0..1 (city glow at night) */
  power: number;
}

export class Atmosphere {
  night = 0;
  day = 1;
  flash = 0;
  /** extra camera distance [m] of the default view; the clear-weather haze starts that much farther out */
  viewPull = 0;
  private readonly cs: CityScene;
  private readonly sky = new SkyDome();
  private readonly uniforms: SkyUniforms;
  private readonly rain: THREE.LineSegments;
  /** off in views that show a computed map rather than the weather of the city */
  showRain = true;
  private readonly uni: { uTime: { value: number }; uCenter: { value: THREE.Vector3 }; uHalf: { value: number }; uTop: { value: number }; uVel: { value: THREE.Vector3 }; uLen: { value: number }; uAlpha: { value: number } };
  private readonly zenith = new THREE.Color();
  private readonly horizon = new THREE.Color();
  private readonly sunColor = new THREE.Color();
  private readonly sunDir = new THREE.Vector3();
  private readonly tmp = new THREE.Color();
  private clock = 0;

  constructor(cs: CityScene, uniforms: SkyUniforms) {
    this.cs = cs;
    this.uniforms = uniforms;
    cs.scene.add(this.sky.mesh);
    const sh = cs.sun.shadow;
    sh.mapSize.set(2048, 2048);
    sh.bias = -0.0003;
    sh.normalBias = 0.6;
    cs.scene.add(cs.sun.target);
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
    this.uni = { uTime: { value: 0 }, uCenter: { value: new THREE.Vector3() }, uHalf: { value: 200 }, uTop: { value: 200 }, uVel: { value: new THREE.Vector3(0, -9, 0) }, uLen: { value: 2.2 }, uAlpha: { value: 0.4 } };
    const mat = new THREE.ShaderMaterial({
      uniforms: this.uni,
      transparent: true,
      depthWrite: false,
      vertexShader: /* glsl */ `
        attribute vec3 aSeed; attribute float aEnd;
        uniform float uTime; uniform vec3 uCenter; uniform float uHalf; uniform float uTop; uniform vec3 uVel; uniform float uLen;
        void main() {
          float box = uHalf * 2.0;
          vec3 p = aSeed * vec3(box, uTop, box) + uVel * uTime;
          p.x = mod(p.x, box) - uHalf;
          p.z = mod(p.z, box) - uHalf;
          p.y = mod(p.y, uTop);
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
    this.day = smooth(-0.1, 0.28, el);
    this.night = 1 - smooth(-0.12, 0.12, el);
    const dusk = Math.exp(-((el / 0.2) ** 2));
    const storm = inp.storm;
    // lightning
    if (storm > 0.55 && inp.rainMmH > 25 && Math.random() < dtWall * 0.12 * storm) this.flash = 1;
    this.flash *= Math.exp(-9 * dtWall);

    // sky colours (sRGB values, converted by setStyle-like calls)
    const night = 1 - this.day;
    this.zenith.set("#4f86c9").lerp(this.tmp.set("#070d1f"), night);
    this.horizon.set("#cfdde6").lerp(this.tmp.set("#1b2440"), night);
    this.zenith.lerp(this.tmp.set("#4a4f86"), dusk * 0.55 * (1 - storm));
    this.horizon.lerp(this.tmp.set("#f0a064"), dusk * 0.75 * (1 - storm));
    if (inp.heatC > 0) this.horizon.lerp(this.tmp.set("#f3dcb4"), Math.min(0.5, inp.heatC / 20) * this.day);
    const grey = this.tmp.set("#5f666f").multiplyScalar(0.2 + 0.8 * this.day);
    this.zenith.lerp(grey.clone().multiplyScalar(0.75), storm * 0.85);
    this.horizon.lerp(grey, storm * 0.85);
    const mist = this.tmp.set("#c3c7ca").multiplyScalar(0.2 + 0.8 * this.day);
    this.zenith.lerp(mist, inp.fog * 0.75);
    this.horizon.lerp(mist, inp.fog * 0.85);
    if (this.flash > 0.01) {
      this.zenith.lerp(this.tmp.set("#dfe6ff"), this.flash * 0.45);
      this.horizon.lerp(this.tmp.set("#dfe6ff"), this.flash * 0.45);
    }

    // sun or moon
    const ang = (Math.PI * (inp.hour - 6)) / 12;
    const up = el > -0.02;
    const az = up ? ang : ang + Math.PI;
    this.sunDir.set(-Math.cos(az), Math.max(0.12, Math.abs(Math.sin(az))), 0.55).normalize();
    if (up) this.sunColor.set("#fff2da").lerp(this.tmp.set("#ff9b4a"), dusk * 0.9);
    else this.sunColor.set("#9db4ff");
    const clear = (1 - storm * 0.85) * (1 - inp.fog * 0.7);
    cs.sun.color.copy(this.sunColor);
    cs.sun.intensity = (up ? 0.35 + 2.1 * this.day : 0.4 * this.night) * (1 - 0.7 * storm) * (1 - 0.4 * inp.fog) + this.flash * 1.5;

    // shadow camera fitted around the view target
    const target = cs.controls.target;
    const dist = cs.camera.position.distanceTo(target);
    const half = Math.min(1500, Math.max(90, dist * 0.6));
    const cam = cs.sun.shadow.camera;
    if (Math.abs(cam.right - half) > half * 0.05) {
      cam.left = -half;
      cam.right = half;
      cam.top = half;
      cam.bottom = -half;
      cam.near = 100;
      cam.far = 5000;
      cam.updateProjectionMatrix();
    }
    cs.sun.target.position.set(target.x, 0, target.z);
    cs.sun.position.copy(this.sunDir).multiplyScalar(2200).add(cs.sun.target.position);
    cs.sun.shadow.normalBias = half / 900;

    // ambient: sky above, ground bounce by day, city glow by night (only with power)
    const power = inp.power;
    cs.hemi.color.set("#cfe2ff").lerp(this.tmp.set("#e7cfc4"), dusk * 0.6).lerp(this.tmp.set("#4d5f9c"), this.night);
    cs.hemi.groundColor.set("#8a7a5c").lerp(this.tmp.set("#10131f").lerp(new THREE.Color("#7a4c22"), power * 0.85), this.night);
    cs.hemi.intensity = (0.78 + 0.62 * this.day) * (1 - 0.35 * storm) + this.flash * 1.4;

    cs.bg.copy(this.horizon);
    const fog = cs.scene.fog as THREE.Fog | null;
    if (fog) {
      fog.color.copy(this.horizon);
      fog.near = Math.max(30, 2400 * (1 - 0.985 * inp.fog) * (1 - 0.4 * storm)) + this.viewPull * (1 - inp.fog);
      fog.far = Math.max(380, 9500 * (1 - 0.9 * inp.fog) * (1 - 0.3 * storm)) + this.viewPull;
    }
    this.sky.update(this.zenith, this.horizon, this.sunDir, this.tmp.copy(this.sunColor).multiplyScalar(clear), this.night * clear);

    // shared water uniforms
    this.uniforms.uTime.value = this.clock;
    this.uniforms.uSunDir.value.copy(this.sunDir);
    this.uniforms.uSunColor.value.copy(this.sunColor).multiplyScalar(clear * (up ? 0.3 + 0.7 * this.day : 0.25));
    this.uniforms.uSkyColor.value.copy(this.horizon).lerp(this.zenith, 0.35);
    this.uniforms.uLight.value = 0.22 + 0.78 * this.day * (1 - 0.45 * storm);

    // rain
    const r = inp.rainMmH;
    if (r > 0.25 && this.showRain) {
      this.rain.visible = true;
      const h = Math.min(1500, Math.max(90, dist * 0.55));
      this.uni.uHalf.value = h;
      this.uni.uTop.value = Math.min(320, Math.max(120, h * 2));
      this.uni.uCenter.value.set(target.x, 0, target.z);
      this.uni.uTime.value = this.clock;
      this.uni.uVel.value.set(inp.windU * 0.8, -9.5, -inp.windV * 0.8);
      this.uni.uLen.value = 1.4 + h * 0.012;
      this.uni.uAlpha.value = Math.min(0.55, 0.16 + r / 140) * Math.min(1, Math.max(0.45, 1100 / dist));
      const n = Math.floor(RAIN_N * Math.min(1, 0.08 + r / 70));
      this.rain.geometry.setDrawRange(0, n * 2);
    } else this.rain.visible = false;
  }

  dispose(): void {
    this.cs.scene.remove(this.rain, this.sky.mesh, this.cs.sun.target);
    this.sky.dispose();
    this.rain.geometry.dispose();
    (this.rain.material as THREE.Material).dispose();
    this.cs.sun.shadow.dispose();
  }
}
