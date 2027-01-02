/**
 * Buildings as physical objects: wind and flood fragility with progressive, monotone damage.
 *
 * Per building (keyed random strength factor f_b ~ lognormal(0, 0.25), fixed at start so a seed reproduces the same weak houses):
 *   P_w = Phi( ln(V_h / (m_w f_b)) / beta )   fraction of window glass broken      (m_w = 38 m/s, label U)
 *   P_r = Phi( ln(V_h / (m_r f_b)) / beta )   roof covering lost                     (m_r by building class: 40 ... 56 m/s)
 *   P_c = Phi( ln(V_h / (m_c f_b)) / beta )   partial structural failure (collapse)   (m_c by class: 62 ... 85 m/s)
 *   P_f = Phi( ln(d / (0.7 f_b)) / 0.6 )      flood damage from depth d at the footprint (m)
 * with Phi the standard normal CDF, beta = 0.3 and V_h = V10 (h/10)^0.16 (clipped).  Each damage state moves towards its target
 * with a time constant (20 / 30 / 120 / 600 s) and NEVER decreases (cummax, as in the vulnerability convention of doc 20: damage is
 * monotone; repair is an explicit event handled by `repair()`).  Crossing thresholds emits debris (glass, roofing sheets, rubble).
 * `resilience` (params.world.buildingResilience) multiplies all wind medians.  Constants are label U (generic fragility shapes of the
 * HAZUS / Eurocode family, not a calibration for Hanoi building stock).
 */
import type { Params } from "../params";
import type { Rng } from "../rng";
import type { BuildKind, World } from "../world";
import type { Debris } from "./debris";
import type { Flood } from "../environment/flood";
import type { Terrain } from "../environment/terrain";

export function normCdf(x: number): number {
  // Abramowitz-Stegun 7.1.26 via erf
  const s = x < 0 ? -1 : 1;
  const a = Math.abs(x) / Math.SQRT2;
  const t = 1 / (1 + 0.3275911 * a);
  const y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-a * a);
  return 0.5 * (1 + s * y);
}

const ROOF_M: Record<BuildKind, number> = { residential: 40, apartments: 52, commercial: 48, office: 56, other: 42 };
/** median 10-m gust (m/s) that breaks half of a building's glazing (label U) */
const WINDOW_M = 38;
const COLLAPSE_M: Record<BuildKind, number> = { residential: 62, apartments: 85, commercial: 72, office: 85, other: 64 };

/**
 * The land cell whose water depth a building at (x, y) feels.  A house on a small island (Tháp Rùa) or at the water's edge can fall in a
 * cell that is rasterised as lake or river; the depth of that water body says nothing about the house, so the nearest land cell within
 * `rings` cells stands in for it (-1 when there is none: no flooding is computed).
 */
export function landCell(terrain: Pick<Terrain, "grid" | "water">, x: number, y: number, rings = 5): number {
  const { grid, water } = terrain;
  const c = grid.cellOf(x, y);
  if (c < 0 || water[c] === 0) return c;
  const i0 = c % grid.nx;
  const j0 = Math.floor(c / grid.nx);
  for (let r = 1; r <= rings; r++) {
    let best = -1;
    let bestD = Infinity;
    for (let j = Math.max(0, j0 - r); j <= Math.min(grid.ny - 1, j0 + r); j++) {
      for (let i = Math.max(0, i0 - r); i <= Math.min(grid.nx - 1, i0 + r); i++) {
        if (Math.max(Math.abs(i - i0), Math.abs(j - j0)) !== r || water[grid.idx(i, j)] !== 0) continue;
        const d = (grid.cx(i) - x) ** 2 + (grid.cy(j) - y) ** 2;
        if (d < bestD) {
          bestD = d;
          best = grid.idx(i, j);
        }
      }
    }
    if (best >= 0) return best;
  }
  return -1;
}

export interface BuildingState {
  windows: number; // 0..1 broken fraction
  roof: number; // 0..1 roof covering lost
  collapse: number; // 0..1 partial structural failure
  flood: number; // 0..1 flood damage index
  waterMark: number; // peak water depth at the footprint (m)
  quake: number; // 0..1 damage by ground shaking (the damage state of the fragility model)
  mud: number; // 0..1 mud line / deposit on the ground floor (set by surface model)
  damage: number; // overall 0..1
  ds: 0 | 1 | 2 | 3 | 4; // damage state: none, slight, moderate, extensive, complete
  fm: number; // strength factor
  cell: number; // grid cell of the door
  cell2: number; // grid cell of the centroid
  nextGlass: number;
  nextRoof: number;
  rubbled: boolean;
}

export class Structures {
  readonly b: BuildingState[] = [];
  readonly counts = [0, 0, 0, 0, 0]; // buildings per damage state
  /** buildings whose collapse crossed 0.55 this run (rubble on the street) */
  readonly collapsedIdx: number[] = [];
  private readonly world: World;
  private readonly params: Params;
  private readonly debris: Debris;
  private readonly rng: Rng;

  constructor(world: World, params: Params, rng: Rng, terrain: Terrain, debris: Debris) {
    this.world = world;
    this.params = params;
    this.debris = debris;
    this.rng = rng.fork("structures");
    world.buildings.forEach((bd, i) => {
      const r = this.rng.fork(i);
      this.b.push({
        windows: 0, roof: 0, collapse: 0, flood: 0, waterMark: 0, quake: 0, mud: 0, damage: 0, ds: 0, fm: r.lognormal(0, 0.25),
        cell: landCell(terrain, bd.door.x, bd.door.y), cell2: landCell(terrain, bd.cx, bd.cy), nextGlass: 0.12, nextRoof: 0.25, rubbled: false,
      });
    });
    this.counts[0] = this.b.length;
  }

  step(dt: number, v10: number, windDir: number, flood: Flood, t: number): void {
    const res = this.params.world.buildingResilience;
    void t;
    const wc = Math.cos(windDir);
    const ws = Math.sin(windDir);
    this.counts.fill(0);
    for (let i = 0; i < this.b.length; i++) {
      const s = this.b[i]!;
      const bd = this.world.buildings[i]!;
      const vh = v10 * Math.min(1.4, Math.max(0.9, Math.pow(Math.max(3, bd.height) / 10, 0.16)));
      const f = s.fm * res;
      if (vh > 10) {
        const pw = normCdf(Math.log(vh / (WINDOW_M * f)) / 0.3);
        const pr = normCdf(Math.log(vh / (ROOF_M[bd.kind] * f)) / 0.3);
        const pc = normCdf(Math.log(vh / (COLLAPSE_M[bd.kind] * f)) / 0.3);
        if (pw > s.windows) s.windows = Math.min(1, s.windows + (pw - s.windows) * Math.min(1, dt / 20));
        if (pr > s.roof) s.roof = Math.min(1, s.roof + (pr - s.roof) * Math.min(1, dt / 30));
        if (pc > s.collapse) s.collapse = Math.min(1, s.collapse + (pc - s.collapse) * Math.min(1, dt / 120));
        while (s.windows >= s.nextGlass && s.nextGlass <= 1) {
          s.nextGlass += 0.12;
          this.debris.spawn("glass", bd.cx + this.rng.range(-4, 4), bd.cy + this.rng.range(-4, 4), Math.min(bd.height, 9), wc * 2, ws * 2, 0.5, 0.15);
        }
        while (s.roof >= s.nextRoof && s.nextRoof <= 1) {
          s.nextRoof += 0.25;
          this.debris.spawn("sheet", bd.cx, bd.cy, bd.height, wc * vh * 0.6, ws * vh * 0.6, 3, 1.2);
        }
      }
      // flood
      const d = Math.max(s.cell >= 0 ? flood.h[s.cell]! : 0, s.cell2 >= 0 ? flood.h[s.cell2]! : 0);
      if (d > s.waterMark) s.waterMark = d;
      if (d > 0.05) {
        const pf = normCdf(Math.log(d / (0.7 * s.fm)) / 0.6);
        if (pf > s.flood) s.flood = Math.min(1, s.flood + (pf - s.flood) * Math.min(1, dt / 600));
        if (d > 2.2 / s.fm) {
          const pc2 = Math.min(1, (d - 2.2 / s.fm) / 2);
          if (pc2 > s.collapse) s.collapse = Math.min(1, s.collapse + (pc2 - s.collapse) * Math.min(1, dt / 300));
        }
      }
      const dm = Math.max(s.collapse, s.quake, Math.min(1, 0.45 * s.roof + 0.25 * s.windows + 0.4 * s.flood));
      if (dm > s.damage) s.damage = dm;
      s.ds = s.damage < 0.05 ? 0 : s.damage < 0.2 ? 1 : s.damage < 0.45 ? 2 : s.damage < 0.75 ? 3 : 4;
      if (s.collapse > 0.55 && !s.rubbled) {
        s.rubbled = true;
        this.collapsedIdx.push(i);
        for (let k = 0; k < 14; k++) this.debris.spawn(k % 3 ? "brick" : "rubble", bd.cx + this.rng.range(-8, 8), bd.cy + this.rng.range(-8, 8), 1, this.rng.range(-3, 3), this.rng.range(-3, 3), 2, 0.5);
      }
      this.counts[s.ds]!++;
    }
  }

  /**
   * Fire damage (scenario hook): burning for `dt` seconds at `intensity` (0..1) raises the damage states monotonically.
   * Glass breaks first (time constant ~40 s at intensity 1), the roof covering is lost next (~90 s), a long fire ends in partial collapse (~600 s).
   * Debris is emitted at the same thresholds as for wind damage, so the renderer shows the same broken-window / roof-loss / rubble states.
   */
  burn(i: number, dt: number, intensity: number): void {
    const s = this.b[i];
    const bd = this.world.buildings[i];
    if (!s || !bd) return;
    const k = Math.min(1, Math.max(0, intensity));
    s.windows = Math.min(1, s.windows + (1 - s.windows) * Math.min(1, (k * dt) / 40));
    s.roof = Math.min(1, s.roof + (1 - s.roof) * Math.min(1, (k * k * dt) / 90));
    s.collapse = Math.min(1, s.collapse + (1 - s.collapse) * Math.min(1, (k * k * k * dt) / 600));
    while (s.windows >= s.nextGlass && s.nextGlass <= 1) {
      s.nextGlass += 0.12;
      this.debris.spawn("glass", bd.cx + this.rng.range(-4, 4), bd.cy + this.rng.range(-4, 4), Math.min(bd.height, 9), this.rng.range(-1, 1), this.rng.range(-1, 1), 0.5, 0.15);
    }
    while (s.roof >= s.nextRoof && s.nextRoof <= 1) {
      s.nextRoof += 0.25;
      this.debris.spawn("sheet", bd.cx, bd.cy, bd.height, this.rng.range(-2, 2), this.rng.range(-2, 2), 3, 1.2);
    }
  }

  /**
   * Earthquake damage (scenario hook): damage state 1..4 drawn from the fragility curves; `collapsed` for the share of complete damage
   * that falls down.  Monotone like all damage; glass and masonry debris is thrown out for the heavier states.
   */
  shake(i: number, ds: 1 | 2 | 3 | 4, collapsed: boolean): void {
    const s = this.b[i];
    const bd = this.world.buildings[i];
    if (!s || !bd) return;
    s.quake = Math.max(s.quake, [0, 0.12, 0.32, 0.6, 0.9][ds]!);
    s.windows = Math.max(s.windows, [0, 0.15, 0.4, 0.65, 0.9][ds]!);
    if (ds >= 3) s.roof = Math.max(s.roof, ds === 4 ? 0.5 : 0.2);
    if (collapsed) s.collapse = Math.max(s.collapse, 0.9);
    else if (ds === 4) s.collapse = Math.max(s.collapse, 0.45); // leaning, still standing
    const pieces = ds >= 3 ? (collapsed ? 6 : 2) : 0;
    for (let k = 0; k < pieces; k++) this.debris.spawn(k % 2 ? "brick" : "rubble", bd.cx + this.rng.range(-7, 7), bd.cy + this.rng.range(-7, 7), 2, this.rng.range(-2, 2), this.rng.range(-2, 2), 1, 0.45);
    if (ds >= 2) this.debris.spawn("glass", bd.cx + this.rng.range(-5, 5), bd.cy + this.rng.range(-5, 5), Math.min(bd.height, 9), 0, 0, 0.5, 0.15);
  }

  /** Explicit repair (monotone rule exception): clears a fraction of window/roof damage, e.g. by crews. */
  repair(i: number, amount: number): void {
    const s = this.b[i]!;
    s.windows = Math.max(0, s.windows - amount);
    s.roof = Math.max(0, s.roof - amount);
    s.nextGlass = Math.max(0.12, Math.ceil(s.windows / 0.12) * 0.12 + 0.12);
    s.nextRoof = Math.max(0.25, Math.ceil(s.roof / 0.25) * 0.25 + 0.25);
  }
}
