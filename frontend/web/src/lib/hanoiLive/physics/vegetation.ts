/**
 * Street trees as physical objects.
 *
 * Placement: both sides of the road every 100/treeDensity m (jittered), 2.6 m beyond the pavement edge, outside building footprints
 * (porosity test on the grid) and away from junctions.  Each tree has height, crown radius, a critical 10-m gust speed
 *   Vc = 28 + 14 u  (u ~ U(0,1)) x treeResilience x (1 - 0.25 soilWetness) x (1 - 0.25 [flooded > 0.2 m])
 * (soil saturation weakens the root anchorage; windthrow models in the spirit of the critical-wind-speed approach of Gardiner et al. 2000,
 * Forestry 73 / ForestGALES, label U).  State machine:  stress r = V / Vc;  r > 0.6 sheds branches;  r > 0.95 leans progressively
 * (dlean/dt = (r - 0.9) / 6 s) and falls at lean = 1: a fallen tree becomes an obstacle vehicle on its link (blocks the lanes it lies
 * across) until a cleanup crew clears it (240 s per tree per crew, only when the wind is below 15 m/s).  Fallen / cleared trees stay on the
 * ground as logs, so the city after the storm looks different.
 */
import type { Params } from "../params";
import type { Rng } from "../rng";
import type { Flood } from "../environment/flood";
import type { Grid, Terrain } from "../environment/terrain";
import type { Traffic, Vehicle } from "../traffic";
import type { World } from "../world";
import type { Debris } from "./debris";

export interface Tree {
  x: number;
  y: number;
  h: number; // m
  crown: number; // crown radius (m)
  vc: number;
  lean: number; // 0..1
  fall: number; // fall direction (rad)
  state: 0 | 1 | 2 | 3; // 0 standing, 1 leaning, 2 fallen (blocking), 3 cleared (logs on the ground)
  branch: number; // 0..1 branches lost
  link: number;
  s: number;
  side: number; // +1 right side of the link, -1 left
  cell: number;
  obstacle: Vehicle | null;
  fellAt: number;
  species: number; // 0 broadleaf, 1 palm, 2 conifer (render variety)
}

export class Vegetation {
  readonly trees: Tree[] = [];
  readonly stats = { standing: 0, leaning: 0, fallen: 0, cleared: 0, branchLoss: 0 };
  private readonly rng: Rng;
  private crewAcc = 0;
  private readonly params: Params;
  private readonly grid: Grid;
  private readonly terrain: Terrain;
  private readonly world: World;
  private readonly debris: Debris;
  private readonly traffic: Traffic;

  constructor(world: World, params: Params, rng: Rng, terrain: Terrain, debris: Debris, traffic: Traffic) {
    this.world = world;
    this.params = params;
    this.terrain = terrain;
    this.grid = terrain.grid;
    this.debris = debris;
    this.traffic = traffic;
    this.rng = rng.fork("trees");
    this.plant();
  }

  plant(): void {
    const dens = this.params.props.treeDensity;
    if (dens <= 0) return;
    const spacing = 100 / dens;
    const p = { x: 0, y: 0, dx: 0, dy: 0 };
    for (const l of this.world.links) {
      if (l.rev >= 0 && l.rev < l.idx) continue; // one carriageway of a two-way pair; trees on both sides below
      for (const side of [1, -1] as const) {
        for (let s = 14 + this.rng.range(0, spacing); s < l.len - 14; s += spacing * this.rng.range(0.7, 1.3)) {
          l.poly.at(s, p);
          const lat = side > 0 ? l.width + 2.6 : -(l.rev >= 0 ? l.width : 0) - 2.6;
          const x = p.x + p.dy * lat;
          const y = p.y - p.dx * lat;
          const c = this.grid.cellOf(x, y);
          if (c < 0 || this.terrain.phi[c]! < 0.55 || this.terrain.water[c]) continue;
          this.trees.push({
            x, y, h: this.rng.range(6, 17), crown: this.rng.range(2, 4.8), vc: 28 + 14 * this.rng.next(), lean: 0, fall: 0, state: 0, branch: 0, link: l.idx, s, side, cell: c,
            obstacle: null, fellAt: -1, species: this.rng.chance(0.12) ? 1 : this.rng.chance(0.15) ? 2 : 0,
          });
        }
      }
    }
  }

  step(dt: number, t: number, v10: number, windDir: number, flood: Flood): void {
    const res = this.params.world.treeResilience;
    const st = this.stats;
    st.standing = st.leaning = st.fallen = st.cleared = 0;
    let bl = 0;
    for (const tr of this.trees) {
      if (tr.state < 2) {
        const vc = tr.vc * res * (1 - 0.25 * flood.wet[tr.cell]!) * (flood.h[tr.cell]! > 0.2 ? 0.75 : 1);
        const r = v10 / vc;
        if (r > 0.6 && tr.branch < 1) {
          const lose = ((r - 0.6) / 0.4) * dt * 0.01;
          const before = tr.branch;
          tr.branch = Math.min(1, tr.branch + lose);
          if (Math.floor(tr.branch * 8) > Math.floor(before * 8)) this.debris.spawn("branch", tr.x, tr.y, tr.h * 0.7, Math.cos(windDir) * 3, Math.sin(windDir) * 3, 1, 0.5);
          if (this.rng.next() < lose * 20) this.debris.spawn("leaf", tr.x + this.rng.range(-2, 2), tr.y + this.rng.range(-2, 2), tr.h * 0.6, Math.cos(windDir) * 5, Math.sin(windDir) * 5, 1, 0.12);
        }
        if (r > 0.95) {
          tr.state = 1;
          tr.fall = windDir + this.rng.range(-0.3, 0.3);
          tr.lean = Math.min(1, tr.lean + ((r - 0.9) / 6) * dt);
          if (tr.lean >= 1) this.topple(tr, t);
        } else if (tr.state === 1 && r < 0.8) tr.lean = Math.max(0, tr.lean - dt / 60), (tr.state = tr.lean > 0.02 ? 1 : 0);
      }
      bl += tr.branch;
      if (tr.state === 0) st.standing++;
      else if (tr.state === 1) st.leaning++;
      else if (tr.state === 2) st.fallen++;
      else st.cleared++;
    }
    st.branchLoss = this.trees.length ? bl / this.trees.length : 0;
    // crews clear trees blocking roads
    if (v10 < 15 && this.params.world.cleanupCrews > 0) {
      this.crewAcc += (this.params.world.cleanupCrews * dt) / 240;
      while (this.crewAcc >= 1) {
        this.crewAcc -= 1;
        // crews clear major roads first (higher free-flow speed), oldest obstruction first within a class
        let oldest: Tree | null = null;
        let best = -Infinity;
        for (const tr of this.trees) {
          if (tr.state !== 2) continue;
          const sc = this.world.links[tr.link]!.v0 * 1e4 - tr.fellAt;
          if (sc > best) {
            best = sc;
            oldest = tr;
          }
        }
        if (!oldest) break;
        if (oldest.obstacle) this.traffic.removeVehicle(oldest.obstacle);
        oldest.obstacle = null;
        oldest.state = 3;
      }
    }
  }

  /** Scenario hook: fell a standing tree now (e.g. a "trees" event), direction `dir` (rad) or random. Returns false if it was not standing. */
  fell(tr: Tree, t: number, dir?: number): boolean {
    if (tr.state >= 2) return false;
    tr.fall = dir ?? this.rng.range(0, 2 * Math.PI);
    tr.branch = Math.max(tr.branch, 0.5);
    this.topple(tr, t);
    return true;
  }

  private topple(tr: Tree, t: number): void {
    tr.state = 2;
    tr.fellAt = t;
    tr.lean = 1;
    const l = this.world.links[tr.link]!;
    // falls across the road when the fall direction points towards the carriageway centre line (component along the right normal)
    const p = { x: 0, y: 0, dx: 0, dy: 0 };
    l.poly.at(tr.s, p);
    const nx = p.dy * tr.side;
    const ny = -p.dx * tr.side;
    const towards = -(Math.cos(tr.fall) * nx + Math.sin(tr.fall) * ny); // > 0: towards the road
    if (towards > 0.15) {
      const reach = tr.h * towards;
      const lat0 = tr.side > 0 ? l.width + 2.6 : -2.6;
      const wid = Math.min(l.width, reach);
      const center = tr.side > 0 ? Math.max(wid / 2, l.width + 2.6 - reach + wid / 2 - 2.6) : Math.min(l.width - wid / 2, wid / 2);
      void lat0;
      tr.obstacle = this.traffic.addObstacle(tr.link, tr.s, Math.min(l.width - wid / 2, Math.max(wid / 2, center)), tr.crown * 1.4, wid, "tree", t);
    }
    for (let k = 0; k < 6; k++) this.debris.spawn(k < 4 ? "branch" : "leaf", tr.x + Math.cos(tr.fall) * k * 1.2, tr.y + Math.sin(tr.fall) * k * 1.2, 0.5, 0, 0, 0, 0.5, 1);
  }
}
