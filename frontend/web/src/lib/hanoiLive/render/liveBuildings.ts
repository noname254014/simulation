/**
 * Buildings of the living city as ONE draw call with per-building damage read from a data texture.
 *
 * Geometry = walls + triangulated roofs like `hanoiCity/geometry.buildBuildings`, plus per-vertex attributes
 *   aB  building index        aA  (u along the wall edge [m], y above ground [m], roof flag, 0)        aC  footprint centre (x, z)
 * Damage lives in two RGBA8 textures (one texel per building, refreshed at ~1 Hz from `Structures` / `Surface`):
 *   tDmg  = (windows broken, roof lost, collapse, water mark / 4 m)      tMud = (mud on the ground floor, flood damage, overall damage, 0)
 * The material is a `MeshLambertMaterial` patched with `onBeforeCompile`:
 *   vertex   - collapse flattens and shears the building about its footprint centre (pancake / lean, per-building random direction),
 *   fragment - ground-floor shopfronts, procedural window grid (intact glass / broken glass with shards / lit windows at night), roof covering vs.
 *              exposed deck where it was lost, brown tide line at the recorded peak water depth, mud on the ground floor, dust grey when collapsing.
 *              The window grid fades to its average colour when a cell gets smaller than a few pixels (no shimmering from far away).
 *   roofs      - colour by height (tile / sheet metal on low houses, concrete on towers) and stainless water tanks on some flat roofs.  Tanks are part
 *              of the building mesh, so they collapse with it.
 * Rubble piles (instanced boxes) are added around every building whose collapse crossed 0.55.
 * Nothing here advances physics: it only visualises `Structures.b[]` (so the picture is exactly what the monitoring panel counts).
 */
import * as THREE from "three";
import { hash01 } from "../../hanoiCity/geometry";
import type { Structures } from "../physics/structures";
import type { Surface } from "../physics/surface";
import type { World } from "../world";

const TEX_W = 256;

// wall and roof paints (sRGB), after the ochre, lime-wash and tile colours common on Hanoi house fronts
const WALLS = ["#e2bd73", "#ecd596", "#efe6cf", "#c2d6c0", "#bccbda", "#d69a7a", "#cfcabd", "#f0ede4", "#b7795a", "#e7c99a"].map((c) => new THREE.Color(c));
const ROOFS_LOW = ["#a4452e", "#b85a38", "#8f3b2a", "#6f7f78", "#4f6a86", "#9a9488"].map((c) => new THREE.Color(c));
const ROOFS_HIGH = ["#8d8a82", "#a19d93", "#767a7e", "#b3ada0"].map((c) => new THREE.Color(c));
const TANK = new THREE.Color("#c7ced4");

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
uniform float uMute;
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
    vec2 g = vec2(vA.x / 3.0, vA.y / 3.2);
    float detail = 1.0 - smoothstep(0.3, 0.9, max(fwidth(g.x), fwidth(g.y)));
    if (vA.y < 3.4) {
      // ---- ground floor: shopfronts with coloured awnings
      float bay = floor(vA.x / 4.2);
      float sh = h21(vec2(bay + 3.0, bid * 0.77));
      float fx = fract(vA.x / 4.2);
      float door = step(0.1, fx) * step(fx, 0.9) * step(vA.y, 2.55) * detail;
      float awn = step(2.62, vA.y) * step(vA.y, 3.25) * step(0.45, sh);
      vec3 awnCol = sh > 0.86 ? vec3(0.50, 0.04, 0.03) : sh > 0.72 ? vec3(0.04, 0.16, 0.36) : sh > 0.58 ? vec3(0.62, 0.42, 0.05) : vec3(0.05, 0.22, 0.12);
      diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.035, 0.03, 0.028), door * 0.85);
      diffuseColor.rgb = mix(diffuseColor.rgb, awnCol, awn * 0.9);
      float open = step(0.4, h21(vec2(bay, bid * 1.9 + 5.0)));
      vec3 lamp = sh > 0.8 ? vec3(1.0, 0.55, 0.35) : vec3(1.0, 0.78, 0.5);
      emitWin = lamp * mix(0.12, door * open, detail) * uNight * 1.1;
    } else {
      // ---- upper floors: window grid
      vec2 cell = floor(g);
      vec2 f = fract(g);
      float inWin = step(0.2, f.x) * step(f.x, 0.8) * step(0.26, f.y) * step(f.y, 0.8);
      float hh = h21(cell + vec2(bid * 1.73, bid * 0.37));
      float hb = h21(cell * 1.31 + vec2(bid * 0.51, 7.7));
      float broken = step(hb, dmgW) * step(0.0005, dmgW);
      vec3 glass = vec3(0.07, 0.12, 0.18) * (0.7 + 0.9 * f.y);
      vec3 shard = vec3(0.004, 0.005, 0.006) + vec3(0.09) * step(0.82, fract((f.x + f.y * 1.4) * 2.6)) * step(0.5, h21(cell + 3.1));
      vec3 win = mix(glass, shard, broken);
      // frames and floor slabs
      float slab = step(f.y, 0.06) * detail;
      diffuseColor.rgb *= 1.0 - 0.22 * slab;
      diffuseColor.rgb = mix(diffuseColor.rgb, mix(diffuseColor.rgb * 0.55, win, detail), mix(0.33, inWin * 0.95, detail));
      float lit = step(hh, 0.34) * (1.0 - broken);
      float tone = h21(cell * 2.7 + bid);
      vec3 lamp = tone > 0.8 ? vec3(0.62, 0.74, 1.0) : mix(vec3(1.0, 0.62, 0.28), vec3(1.0, 0.86, 0.6), tone);
      // from afar, single windows are unresolved: show lit groups of 2 x 2 windows, then their average
      vec2 big = g * 0.5;
      float coarse = 1.0 - smoothstep(0.35, 1.0, max(fwidth(big.x), fwidth(big.y)));
      vec2 bc = floor(big);
      float litBig = step(h21(bc + vec2(bid * 2.11, bid * 0.73)), 0.26) * step(0.12, fract(big.x)) * step(fract(big.x), 0.88) * step(0.2, fract(big.y)) * step(fract(big.y), 0.8);
      vec3 far = mix(vec3(1.0, 0.68, 0.36) * 0.17, vec3(1.0, 0.74, 0.42) * litBig * 1.45, coarse) * (1.0 - dmgW);
      emitWin = mix(far, lamp * lit * inWin * (0.6 + 0.8 * h21(cell + 9.0)), detail) * uNight;
    }
    // ---- flood: brown tide line at the recorded peak depth, mud near the ground
    vec4 mud = texture2D(tMud, (vec2(mod(bid, uTexSize.x), floor(bid / uTexSize.x)) + 0.5) / uTexSize);
    float under = 1.0 - smoothstep(wm - 0.05, wm + 0.05, vA.y);
    float line = 1.0 - smoothstep(0.0, 0.18, abs(vA.y - wm - 0.1));
    float on = step(0.12, wm);
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.11, 0.06, 0.025), on * under * 0.62);
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.033, 0.017, 0.008), on * line * 0.55);
    float gm = mud.r * (1.0 - smoothstep(0.5, 1.9, vA.y));
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.073, 0.04, 0.019), gm * 0.75);
    diffuseColor.rgb *= 1.0 - 0.25 * mud.g * (1.0 - smoothstep(0.0, 6.0, vA.y)); // damp stain climbing the wall
    emitWin *= 1.0 - on * under;
  } else if (vA.z < 1.5) {
    // ---- roof: covering lost in patches, exposed deck underneath
    vec2 pc = floor(vWp * 0.33 + vec2(bid * 3.1, bid * 1.3));
    float lost = step(h21(pc), dmgR);
    float rafter = step(0.55, fract((vWp.x + vWp.y) * 0.28));
    vec3 deck = mix(vec3(0.073, 0.047, 0.03), vec3(0.23, 0.17, 0.11), rafter);
    diffuseColor.rgb = mix(diffuseColor.rgb, deck, lost);
  }
  // dust / soot as a building fails
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.17, 0.155, 0.14), smoothstep(0.2, 1.0, col) * 0.55);
  // muted base map while the water is coloured by depth
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1))), uMute * 0.85);
}
`;

const FRAG_EMISSIVE = /* glsl */ `
#include <emissivemap_fragment>
totalEmissiveRadiance += emitWin;
`;

const RUBBLE_MAX = 6000;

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
  private readonly uniforms: { tDmg: { value: THREE.Texture }; tMud: { value: THREE.Texture }; uTexSize: { value: THREE.Vector2 }; uNight: { value: number }; uMute: { value: number } };
  private readonly depthMat: THREE.MeshDepthMaterial;
  private rubbleDone = 0;
  private rubbleN = 0;

  /** `skip`: buildings drawn elsewhere (landmark models); `tankShare`: share of low roofs with a water tank. */
  private readonly skip: ReadonlySet<number>;
  private readonly tankShare: number;

  constructor(world: World, structures: Structures, surface: Surface, opts: { skip?: ReadonlySet<number>; tankShare?: number } = {}) {
    this.skip = opts.skip ?? new Set();
    this.tankShare = opts.tankShare ?? 0.45;
    this.world = world;
    this.structures = structures;
    this.surface = surface;
    const n = world.buildings.length;
    const rows = Math.max(1, Math.ceil(n / TEX_W));
    this.dmg = new Uint8Array(TEX_W * rows * 4);
    this.mud = new Uint8Array(TEX_W * rows * 4);
    this.texA = this.makeTex(this.dmg, rows);
    this.texB = this.makeTex(this.mud, rows);
    this.uniforms = { tDmg: { value: this.texA }, tMud: { value: this.texB }, uTexSize: { value: new THREE.Vector2(TEX_W, rows) }, uNight: { value: 0 }, uMute: { value: 0 } };

    const mat = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
    mat.onBeforeCompile = (sh): void => {
      Object.assign(sh.uniforms, this.uniforms);
      sh.vertexShader = VERT_HEAD + sh.vertexShader.replace("#include <begin_vertex>", VERT_BEGIN);
      sh.fragmentShader = FRAG_HEAD + sh.fragmentShader.replace("#include <color_fragment>", FRAG_COLOR).replace("#include <emissivemap_fragment>", FRAG_EMISSIVE);
    };
    this.mesh = new THREE.Mesh(this.buildGeometry(), mat);
    this.mesh.frustumCulled = false; // collapse moves vertices outside the static bounding box
    // the shadow pass must apply the same collapse, or a pancaked building would still cast a tall shadow
    this.depthMat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide });
    this.depthMat.onBeforeCompile = (sh): void => {
      Object.assign(sh.uniforms, this.uniforms);
      sh.vertexShader = VERT_HEAD + sh.vertexShader.replace("#include <begin_vertex>", VERT_BEGIN);
    };
    this.mesh.customDepthMaterial = this.depthMat;
    this.mesh.castShadow = true;
    this.mesh.receiveShadow = true;

    const rg = new THREE.BoxGeometry(1, 1, 1);
    const rm = new THREE.MeshLambertMaterial({ color: 0x8a7f72 });
    this.rubble = new THREE.InstancedMesh(rg, rm, RUBBLE_MAX);
    this.rubble.count = 0;
    this.rubble.frustumCulled = false;
    this.rubble.castShadow = true;
    this.rubble.receiveShadow = true;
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
    const tankGeo = new THREE.CylinderGeometry(0.9, 0.9, 2.1, 8).toNonIndexed();
    const tankPos = tankGeo.getAttribute("position");
    this.world.buildings.forEach((b, bi) => {
      const ring = b.poly;
      if (ring.length < 3 || this.skip.has(bi)) return;
      const hgt = b.height;
      const tint = WALLS[Math.floor(hash01(b.id) * WALLS.length)]!;
      const low = hgt < 17;
      const roofs = low ? ROOFS_LOW : ROOFS_HIGH;
      const roofTint = roofs[Math.floor(hash01(b.id * 11 + 5) * roofs.length)]!;
      const k = 0.86 + 0.26 * hash01(b.id * 7 + 3);
      const cz = -b.cy;
      const push = (x: number, y: number, z: number, c: THREE.Color, shade: number, u: number, part: number): void => {
        pos.push(x, y, z);
        col.push(c.r * k * shade, c.g * k * shade, c.b * k * shade);
        aB.push(bi);
        aA.push(u, y, part, 0);
        aC.push(b.cx, cz);
      };
      for (let i = 0; i < ring.length; i++) {
        const a = ring[i]!;
        const c = ring[(i + 1) % ring.length]!;
        const el = Math.hypot(c[0] - a[0], c[1] - a[1]);
        const seq: [number, number, number, number, number][] = [
          [a[0], 0, -a[1], 0.6, 0],
          [c[0], 0, -c[1], 0.6, el],
          [c[0], hgt, -c[1], 1, el],
          [a[0], hgt, -a[1], 1, 0],
        ];
        for (const q of [0, 1, 2, 0, 2, 3]) {
          const v = seq[q]!;
          push(v[0], v[1], v[2], tint, v[3], v[4] + 17.0 * i, 0);
        }
      }
      const contour = ring.map((p) => new THREE.Vector2(p[0], p[1]));
      for (const t of THREE.ShapeUtils.triangulateShape(contour, [])) {
        for (const vi of t) {
          const p = ring[vi]!;
          push(p[0], hgt, -p[1], roofTint, 1, 0, 1);
        }
      }
      // water tank, off the centre of a flat roof
      if (hgt < 40 && hash01(b.id * 5 + 9) < this.tankShare) {
        const p0 = ring[0]!;
        const tx = b.cx + (p0[0] - b.cx) * 0.45;
        const tz = -(b.cy + (p0[1] - b.cy) * 0.45);
        for (let v = 0; v < tankPos.count; v++) {
          push(tx + tankPos.getX(v), hgt + 1.3 + tankPos.getY(v), tz + tankPos.getZ(v), TANK, tankPos.getY(v) > 1 ? 1.15 : 0.85, 0, 2);
        }
      }
    });
    tankGeo.dispose();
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

  /** Analysis view: the city turns to faint glass (the caller draws outlines) so the map on the ground can be read. */
  setGhost(on: boolean): void {
    const m = this.mesh.material as THREE.MeshLambertMaterial;
    if (m.transparent !== on) {
      m.transparent = on;
      m.opacity = on ? 0.1 : 1;
      m.depthWrite = !on;
      m.needsUpdate = true;
    }
    this.mesh.renderOrder = on ? 6 : 0;
    this.mesh.castShadow = !on;
    this.rubble.visible = !on;
  }

  /** 0..1: desaturate (data view of the flood). */
  setMute(m: number): void {
    this.uniforms.uMute.value = m;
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
      // thinner piles when very many buildings are down (an earthquake), so that every one of them gets some
      for (let k = 0; k < (list.length > 150 ? 6 : 14) && this.rubbleN < RUBBLE_MAX; k++) {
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
    this.depthMat.dispose();
    this.texA.dispose();
    this.texB.dispose();
    this.rubble.geometry.dispose();
    (this.rubble.material as THREE.Material).dispose();
    this.rubble.dispose();
  }
}
