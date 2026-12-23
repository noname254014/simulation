/**
 * Buildings of the living city as ONE draw call with per-building damage read from a data texture.
 *
 * Geometry = walls + triangulated roofs like `hanoiCity/geometry.buildBuildings`, plus per-vertex attributes
 *   aB  building index        aA  (u along the wall edge [m], y above ground [m], roof flag, 0)        aC  footprint centre (x, z)
 * Damage lives in two RGBA8 textures (one texel per building, refreshed at ~1 Hz from `Structures` / `Surface`):
 *   tDmg  = (windows broken, roof lost, collapse, water mark / 4 m)      tMud = (mud on the ground floor, flood damage, overall damage, 0)
 * The material is a `MeshLambertMaterial` patched with `onBeforeCompile`:
 *   vertex   - collapse flattens and shears the building about its footprint centre (pancake / lean, per-building random direction),
 *   fragment - procedural window grid (intact glass / broken glass with shards / lit windows at night), roof covering vs. exposed deck
 *              where it was lost, brown tide line at the recorded peak water depth, mud on the ground floor, dust grey when collapsing.
 * Rubble piles (instanced boxes) are added around every building whose collapse crossed 0.55.
 * Nothing here advances physics: it only visualises `Structures.b[]` (so the picture is exactly what the monitoring panel counts).
 */
import * as THREE from "three";
import { WALL_TINTS, hash01 } from "../../hanoiCity/geometry";
import type { Structures } from "../physics/structures";
import type { Surface } from "../physics/surface";
import type { World } from "../world";

const TEX_W = 256;

const VERT_HEAD = /* glsl */ `
attribute float aB;
attribute vec4 aA;
attribute vec2 aC;
uniform sampler2D tDmg;
uniform vec2 uTexSize;
varying vec4 vDmg;
varying vec4 vA;
varying float vBid;
varying vec2 vWp;
`;

const VERT_BEGIN = /* glsl */ `
vec2 duv = (vec2(mod(aB, uTexSize.x), floor(aB / uTexSize.x)) + 0.5) / uTexSize;
vDmg = texture2D(tDmg, duv);
vA = aA;
vBid = aB;
vWp = vec2(position.x, position.z);
vec3 transformed = vec3(position);
float cl = smoothstep(0.35, 0.95, vDmg.b);
if (cl > 0.0) {
  float ang = fract(sin(aB * 12.9898) * 43758.5453) * 6.2831853;
  vec2 dir = vec2(cos(ang), sin(ang));
  float h0 = transformed.y;
  vec2 rel = transformed.xz - aC;
  rel *= 1.0 + 0.30 * cl;                       // debris spreads beyond the footprint
  rel += dir * h0 * 0.45 * cl;                  // shear: the upper part falls sideways
  transformed.xz = aC + rel;
  transformed.y = h0 * mix(1.0, 0.16, cl);      // pancake
}
`;

const FRAG_HEAD = /* glsl */ `
uniform sampler2D tMud;
uniform vec2 uTexSize;
uniform float uNight;
varying vec4 vDmg;
varying vec4 vA;
varying float vBid;
varying vec2 vWp;
float h21(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
`;

const FRAG_COLOR = /* glsl */ `
#include <color_fragment>
vec3 emitWin = vec3(0.0);
{
  float bid = floor(vBid + 0.5); // varyings are interpolated: round to the exact integer before hashing
  float wm = vDmg.a * 4.0;
  float dmgW = vDmg.r;
  float dmgR = vDmg.g;
  float col = vDmg.b;
  if (vA.z < 0.5) {
    // ---- wall: window grid
    vec2 g = vec2(vA.x / 3.0, vA.y / 3.2);
    vec2 cell = floor(g);
    vec2 f = fract(g);
    float inWin = step(0.2, f.x) * step(f.x, 0.8) * step(0.26, f.y) * step(f.y, 0.78);
    float hh = h21(cell + vec2(bid * 1.73, bid * 0.37));
    float hb = h21(cell * 1.31 + vec2(bid * 0.51, 7.7));
    float broken = step(hb, dmgW) * step(0.0005, dmgW);
    vec3 glass = vec3(0.26, 0.38, 0.48) * (0.8 + 0.4 * f.y);
    vec3 shard = vec3(0.04, 0.05, 0.06) + vec3(0.30) * step(0.82, fract((f.x + f.y * 1.4) * 2.6)) * step(0.5, h21(cell + 3.1));
    vec3 win = mix(glass, shard, broken);
    diffuseColor.rgb = mix(diffuseColor.rgb, win, inWin * 0.9);
    float lit = step(hh, 0.38) * (1.0 - broken) * inWin;
    emitWin = vec3(1.0, 0.82, 0.48) * lit * uNight * 0.95;
    // ---- flood: brown tide line at the recorded peak depth, mud near the ground
    vec4 mud = texture2D(tMud, (vec2(mod(bid, uTexSize.x), floor(bid / uTexSize.x)) + 0.5) / uTexSize);
    float under = 1.0 - smoothstep(wm - 0.05, wm + 0.05, vA.y);
    float line = 1.0 - smoothstep(0.0, 0.18, abs(vA.y - wm - 0.1));
    float on = step(0.12, wm);
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.37, 0.27, 0.17), on * under * 0.62);
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.20, 0.14, 0.09), on * line * 0.55);
    float gm = mud.r * (1.0 - smoothstep(0.5, 1.9, vA.y));
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.30, 0.22, 0.15), gm * 0.75);
    diffuseColor.rgb *= 1.0 - 0.25 * mud.g * (1.0 - smoothstep(0.0, 6.0, vA.y)); // damp stain climbing the wall
  } else {
    // ---- roof: covering lost in patches, exposed deck underneath
    vec2 pc = floor(vWp * 0.33 + vec2(bid * 3.1, bid * 1.3));
    float lost = step(h21(pc), dmgR);
    float rafter = step(0.55, fract((vWp.x + vWp.y) * 0.28));
    vec3 deck = mix(vec3(0.30, 0.24, 0.19), vec3(0.52, 0.45, 0.36), rafter);
    diffuseColor.rgb = mix(diffuseColor.rgb, deck, lost);
  }
  // dust / soot as a building fails
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.45, 0.43, 0.41), smoothstep(0.2, 1.0, col) * 0.55);
}
`;

const FRAG_EMISSIVE = /* glsl */ `
#include <emissivemap_fragment>
totalEmissiveRadiance += emitWin;
`;

export class LiveBuildings {
  readonly mesh: THREE.Mesh;
  readonly rubble: THREE.InstancedMesh;
  private readonly world: World;
  private readonly structures: Structures;
  private readonly surface: Surface;
  private readonly dmg: Uint8Array;
  private readonly mud: Uint8Array;
  private readonly texA: THREE.DataTexture;
  private readonly texB: THREE.DataTexture;
  private readonly uniforms: { tDmg: { value: THREE.Texture }; tMud: { value: THREE.Texture }; uTexSize: { value: THREE.Vector2 }; uNight: { value: number } };
  private rubbleDone = 0;
  private rubbleN = 0;

  constructor(world: World, structures: Structures, surface: Surface) {
    this.world = world;
    this.structures = structures;
    this.surface = surface;
    const n = world.buildings.length;
    const rows = Math.max(1, Math.ceil(n / TEX_W));
    this.dmg = new Uint8Array(TEX_W * rows * 4);
    this.mud = new Uint8Array(TEX_W * rows * 4);
    this.texA = this.makeTex(this.dmg, rows);
    this.texB = this.makeTex(this.mud, rows);
    this.uniforms = { tDmg: { value: this.texA }, tMud: { value: this.texB }, uTexSize: { value: new THREE.Vector2(TEX_W, rows) }, uNight: { value: 0 } };

    const mat = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
    mat.onBeforeCompile = (sh): void => {
      Object.assign(sh.uniforms, this.uniforms);
      sh.vertexShader = VERT_HEAD + sh.vertexShader.replace("#include <begin_vertex>", VERT_BEGIN);
      sh.fragmentShader = FRAG_HEAD + sh.fragmentShader.replace("#include <color_fragment>", FRAG_COLOR).replace("#include <emissivemap_fragment>", FRAG_EMISSIVE);
    };
    this.mesh = new THREE.Mesh(this.buildGeometry(), mat);
    this.mesh.frustumCulled = false; // collapse moves vertices outside the static bounding box

    const rg = new THREE.BoxGeometry(1, 1, 1);
    const rm = new THREE.MeshLambertMaterial({ color: 0x8a7f72 });
    this.rubble = new THREE.InstancedMesh(rg, rm, 2400);
    this.rubble.count = 0;
    this.rubble.frustumCulled = false;
  }

  private makeTex(data: Uint8Array, rows: number): THREE.DataTexture {
    const t = new THREE.DataTexture(data, TEX_W, rows, THREE.RGBAFormat, THREE.UnsignedByteType);
    t.minFilter = THREE.NearestFilter;
    t.magFilter = THREE.NearestFilter;
    t.generateMipmaps = false;
    t.needsUpdate = true;
    return t;
  }

  private buildGeometry(): THREE.BufferGeometry {
    const pos: number[] = [];
    const col: number[] = [];
    const aB: number[] = [];
    const aA: number[] = [];
    const aC: number[] = [];
    this.world.buildings.forEach((b, bi) => {
      const ring = b.poly;
      if (ring.length < 3) return;
      const tint = WALL_TINTS[Math.floor(hash01(b.id) * WALL_TINTS.length)]!;
      const k = 0.88 + 0.24 * hash01(b.id * 7 + 3);
      const hgt = b.height;
      const cz = -b.cy;
      const push = (x: number, y: number, z: number, shade: number, u: number, roof: number): void => {
        pos.push(x, y, z);
        col.push(tint[0] * k * shade, tint[1] * k * shade, tint[2] * k * shade);
        aB.push(bi);
        aA.push(u, y, roof, 0);
        aC.push(b.cx, cz);
      };
      for (let i = 0; i < ring.length; i++) {
        const a = ring[i]!;
        const c = ring[(i + 1) % ring.length]!;
        const el = Math.hypot(c[0] - a[0], c[1] - a[1]);
        const seq: [number, number, number, number, number][] = [
          [a[0], 0, -a[1], 0.72, 0],
          [c[0], 0, -c[1], 0.72, el],
          [c[0], hgt, -c[1], 1, el],
          [a[0], hgt, -a[1], 1, 0],
        ];
        for (const q of [0, 1, 2, 0, 2, 3]) {
          const v = seq[q]!;
          push(v[0], v[1], v[2], v[3], v[4] + 17.0 * i, 0);
        }
      }
      const contour = ring.map((p) => new THREE.Vector2(p[0], p[1]));
      for (const t of THREE.ShapeUtils.triangulateShape(contour, [])) {
        for (const vi of t) {
          const p = ring[vi]!;
          push(p[0], hgt, -p[1], 0.62, 0, 1);
        }
      }
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
    g.setAttribute("aB", new THREE.Float32BufferAttribute(aB, 1));
    g.setAttribute("aA", new THREE.Float32BufferAttribute(aA, 4));
    g.setAttribute("aC", new THREE.Float32BufferAttribute(aC, 2));
    g.computeVertexNormals();
    return g;
  }

  /** 0 (day) .. 1 (night): lit windows. */
  setNight(n: number): void {
    this.uniforms.uNight.value = n;
  }

  /** Copy the damage state of every building into the textures (call at ~1 Hz) and add rubble for newly collapsed buildings. */
  update(): void {
    const b = this.structures.b;
    const q = (v: number): number => Math.max(0, Math.min(255, Math.round(v * 255)));
    for (let i = 0; i < b.length; i++) {
      const s = b[i]!;
      const o = i * 4;
      this.dmg[o] = q(s.windows);
      this.dmg[o + 1] = q(s.roof);
      this.dmg[o + 2] = q(s.collapse);
      this.dmg[o + 3] = q(s.waterMark / 4);
      const mudCell = s.cell >= 0 ? this.surface.mud[s.cell]! : 0;
      this.mud[o] = q(mudCell);
      this.mud[o + 1] = q(s.flood);
      this.mud[o + 2] = q(s.damage);
    }
    this.texA.needsUpdate = true;
    this.texB.needsUpdate = true;
    this.addRubble();
  }

  private addRubble(): void {
    const list = this.structures.collapsedIdx;
    if (list.length === this.rubbleDone) return;
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    const e = new THREE.Euler();
    const sc = new THREE.Vector3();
    const p = new THREE.Vector3();
    const c = new THREE.Color();
    for (; this.rubbleDone < list.length; this.rubbleDone++) {
      const bi = list[this.rubbleDone]!;
      const bd = this.world.buildings[bi]!;
      const r = Math.max(4, Math.sqrt(bd.area) * 0.5);
      for (let k = 0; k < 14 && this.rubbleN < 2400; k++) {
        const h1 = hash01(bi * 97 + k * 13 + 1);
        const h2 = hash01(bi * 53 + k * 29 + 2);
        const h3 = hash01(bi * 31 + k * 7 + 3);
        const ang = h1 * Math.PI * 2;
        const rad = r * (0.2 + 1.1 * h2);
        const sz = 0.6 + 2.2 * h3 * (k < 4 ? 1.6 : 1);
        p.set(bd.cx + Math.cos(ang) * rad, sz * 0.3, -(bd.cy + Math.sin(ang) * rad));
        e.set(h2 * 0.9, h1 * 6.28, h3 * 0.9);
        q.setFromEuler(e);
        sc.set(sz * (1 + h1), sz * 0.6, sz * (1 + h2));
        m.compose(p, q, sc);
        this.rubble.setMatrixAt(this.rubbleN, m);
        c.setHSL(0.07 + 0.04 * h3, 0.12, 0.34 + 0.2 * h1);
        this.rubble.setColorAt(this.rubbleN, c);
        this.rubbleN++;
      }
    }
    this.rubble.count = this.rubbleN;
    this.rubble.instanceMatrix.needsUpdate = true;
    if (this.rubble.instanceColor) this.rubble.instanceColor.needsUpdate = true;
  }

  dispose(): void {
    this.mesh.geometry.dispose();
    (this.mesh.material as THREE.Material).dispose();
    this.texA.dispose();
    this.texB.dispose();
    this.rubble.geometry.dispose();
    (this.rubble.material as THREE.Material).dispose();
    this.rubble.dispose();
  }
}
