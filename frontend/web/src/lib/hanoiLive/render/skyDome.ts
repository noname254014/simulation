/**
 * Sky dome: horizon-to-zenith gradient, sun (or moon) disc and halo, stars on clear nights.  Drawn behind everything, always centred on the camera.
 * The horizon colour is also used as the fog colour, so distant geometry dissolves into the sky (the shader is not tone mapped for that reason).
 */
import * as THREE from "three";

export class SkyDome {
  readonly mesh: THREE.Mesh;
  private readonly u = {
    uZenith: { value: new THREE.Color() },
    uHorizon: { value: new THREE.Color() },
    uSunDir: { value: new THREE.Vector3(0, 1, 0) },
    uSunColor: { value: new THREE.Color() },
    uStars: { value: 0 },
  };

  constructor() {
    const mat = new THREE.ShaderMaterial({
      uniforms: this.u,
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
      vertexShader: /* glsl */ `
        varying vec3 vDir;
        void main() {
          vDir = position;
          vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0);
          gl_Position = p.xyww;
        }`,
      fragmentShader: /* glsl */ `
        uniform vec3 uZenith; uniform vec3 uHorizon; uniform vec3 uSunDir; uniform vec3 uSunColor; uniform float uStars;
        varying vec3 vDir;
        float h31(vec3 p) { return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453); }
        void main() {
          vec3 d = normalize(vDir);
          vec3 col = mix(uHorizon, uZenith, pow(clamp(d.y, 0.0, 1.0), 0.5));
          float s = max(dot(d, uSunDir), 0.0);
          col += uSunColor * (smoothstep(0.99935, 0.99965, s) * 1.6 + pow(s, 24.0) * 0.16);
          if (uStars > 0.01 && d.y > 0.0) {
            vec3 cell = floor(d * 190.0);
            float star = step(0.9972, h31(cell)) * smoothstep(0.02, 0.25, d.y);
            col += vec3(0.85, 0.9, 1.0) * star * uStars * (0.35 + 0.65 * h31(cell + 7.0));
          }
          gl_FragColor = vec4(col, 1.0);
          #include <colorspace_fragment>
        }`,
    });
    this.mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), mat);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = -10;
  }

  update(zenith: THREE.Color, horizon: THREE.Color, sunDir: THREE.Vector3, sunColor: THREE.Color, stars: number): void {
    this.u.uZenith.value.copy(zenith);
    this.u.uHorizon.value.copy(horizon);
    this.u.uSunDir.value.copy(sunDir);
    this.u.uSunColor.value.copy(sunColor);
    this.u.uStars.value = stars;
  }

  dispose(): void {
    this.mesh.geometry.dispose();
    (this.mesh.material as THREE.Material).dispose();
  }
}
