/**
 * Colours of the 3D sand table ("sa bàn") and the depth classes of the flood layer.  Purely visual: nothing here feeds back into the simulation.
 * The UI legend reads `DEPTH_CLASSES` from here, so the legend and the water shader cannot disagree.
 */
import * as THREE from "three";

/**
 * Water depth classes (above the permanent water level): reversed viridis, shallow = yellow, deep = violet; readable with colour-vision deficiency.
 * Films thinner than `DEPTH_MIN` are not painted; the 10 cm limit matches the flooded-area statistic (`FloodStats.inundatedKm2`).
 */
export const DEPTH_MIN = 0.05;
export const DEPTH_CLASSES = [
  { upTo: 0.1, colour: "#fde725", label: "5–10 cm" },
  { upTo: 0.3, colour: "#5ec962", label: "10–30 cm" },
  { upTo: 0.6, colour: "#21918c", label: "30–60 cm" },
  { upTo: 1.0, colour: "#3b528b", label: "60–100 cm" },
  { upTo: Infinity, colour: "#440154", label: "trên 100 cm" },
] as const;

/** Share of ensemble members in which a cell floods: one warm hue, brighter = more often (an ordinal ramp on the dimmed map). */
export const PROB_CLASSES = [
  { upTo: 0.25, colour: "#9c4a24", label: "tới 25 %" },
  { upTo: 0.5, colour: "#cc6a33", label: "26–50 %" },
  { upTo: 0.75, colour: "#ef9a5c", label: "51–75 %" },
  { upTo: 1, colour: "#ffd2ad", label: "trên 75 %" },
] as const;

/** `flood` = muddy water as it might look; `depth` = water coloured by depth class over a muted base map. */
export type WaterStyle = "real" | "depth";

export const SA_BAN = {
  lacquer: "#5b1a16",
  lacquerDeep: "#35100e",
  gilt: "#c9a14a",
  parchment: "#d9c9a3",
  ink: "#4a3a28",
} as const;

/** Uniforms shared by every water surface (one object, mutated by the atmosphere each frame). */
export type SkyUniforms = {
  uTime: { value: number };
  uSunDir: { value: THREE.Vector3 };
  uSunColor: { value: THREE.Color };
  uSkyColor: { value: THREE.Color };
  uLight: { value: number };
};

export function makeSkyUniforms(): SkyUniforms {
  return {
    uTime: { value: 0 },
    uSunDir: { value: new THREE.Vector3(0.3, 0.8, 0.5).normalize() },
    uSunColor: { value: new THREE.Color(1, 0.95, 0.85) },
    uSkyColor: { value: new THREE.Color(0.55, 0.7, 0.85) },
    uLight: { value: 1 },
  };
}

/** Soft round gradient (white centre, transparent edge) used for lamp halos and light pools. */
export function radialTexture(inner = 0.05): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = c.height = 128;
  const g = c.getContext("2d")!;
  const grd = g.createRadialGradient(64, 64, 64 * inner, 64, 64, 64);
  grd.addColorStop(0, "rgba(255,255,255,1)");
  grd.addColorStop(0.35, "rgba(255,255,255,0.45)");
  grd.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = grd;
  g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

/** GLSL: two crossing wave trains, returns a perturbed up-normal; shared by the lake/river and flood shaders. */
export const WAVE_GLSL = /* glsl */ `
vec3 waveNormal(vec2 p, float t, float amp) {
  vec2 g = vec2(0.0);
  g += vec2(0.94, 0.34) * cos(dot(p, vec2(0.94, 0.34)) * 0.21 + t * 1.3);
  g += vec2(-0.45, 0.89) * cos(dot(p, vec2(-0.45, 0.89)) * 0.33 - t * 1.7) * 0.7;
  g += vec2(0.2, -0.98) * cos(dot(p, vec2(0.2, -0.98)) * 0.57 + t * 2.3) * 0.45;
  return normalize(vec3(-g.x * amp, 1.0, -g.y * amp));
}
`;
