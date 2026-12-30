/**
 * Ground surface state of the city: soil wetness is carried by `Flood.wet`; this module adds
 *   - mud deposited when flood water recedes:  mud_i = max(mud_i, 0.8 min(1, peak_i) (1 - h_i / peak_i))  for cells that have been
 *     flooded to more than 0.12 m (sediment settles where the water retreats; monotone until a cleanup crew washes it away),
 *   - road damage per link (potholes, scouring): D += dt/3600 clamp((depth - 0.15)/0.6, 0, 1) while flooded, never decreasing except by
 *     repair crews; D slows traffic through `speedFactor(link) = 1 - 0.35 D` and mud lowers it by a further 10 %.
 * Evaluated every 2 s on the grid / link samples.
 */
import type { Params } from "../params";
import type { Flood } from "../environment/flood";
import type { Terrain } from "../environment/terrain";
import type { World } from "../world";

export class Surface {
  readonly mud: Float32Array;
  readonly roadDamage: Float32Array;
  readonly linkMud: Float32Array;
  readonly stats = { mudCoverKm2: 0, damagedRoadKm: 0, meanRoadDamage: 0 };
  private acc = 0;
  private readonly samples: Int32Array[] = [];
  private readonly terrain: Terrain;
  private readonly world: World;
  private readonly params: Params;

  constructor(world: World, terrain: Terrain, params: Params) {
    this.world = world;
    this.terrain = terrain;
    this.params = params;
    this.mud = new Float32Array(terrain.grid.n);
    this.roadDamage = new Float32Array(world.links.length);
    this.linkMud = new Float32Array(world.links.length);
    const p = { x: 0, y: 0, dx: 0, dy: 0 };
    for (const l of world.links) {
      const cells = new Set<number>();
      // a bridge deck is above the water: it takes no flood depth, mud or damage from the ground under it
      for (let s = 0; !l.bridge && s <= l.len; s += 12) {
        l.poly.at(s, p);
        const c = terrain.grid.cellOf(p.x, p.y);
        if (c >= 0) cells.add(c);
      }
      this.samples.push(Int32Array.from(cells));
    }
  }

  /** Link cells (grid indices) sampled along each link; shared with the environment for depth lookup. */
  cellsOf(li: number): Int32Array {
    return this.samples[li]!;
  }

  speedFactor(li: number): number {
    return Math.max(0.5, 1 - 0.35 * this.roadDamage[li]! - 0.1 * this.linkMud[li]!);
  }

  step(dt: number, flood: Flood): void {
    this.acc += dt;
    if (this.acc < 2) return;
    const d = this.acc;
    this.acc = 0;
    const { grid, phi, water } = this.terrain;
    let cover = 0;
    for (let c = 0; c < grid.n; c++) {
      const pk = flood.peak[c]!;
      if (pk > 0.12 && !water[c]) {
        const target = 0.8 * Math.min(1, pk) * (1 - Math.min(1, flood.h[c]! / pk));
        if (target > this.mud[c]!) this.mud[c] = target;
      }
      if (this.mud[c]! > 0.1) cover += grid.dx * grid.dx * phi[c]!;
    }
    this.stats.mudCoverKm2 = cover / 1e6;
    let km = 0;
    let sum = 0;
    for (const l of this.world.links) {
      const cs = this.samples[l.idx]!;
      let depth = 0;
      let mud = 0;
      for (const c of cs) {
        depth = Math.max(depth, flood.h[c]!);
        mud = Math.max(mud, this.mud[c]!);
      }
      this.linkMud[l.idx] = mud;
      const dm = d / 3600 * Math.min(1, Math.max(0, (depth - 0.15) / 0.6));
      if (dm > 0) this.roadDamage[l.idx] = Math.min(1, this.roadDamage[l.idx]! + dm);
      if (this.roadDamage[l.idx]! > 0.25) km += l.len / 1000;
      sum += this.roadDamage[l.idx]!;
    }
    this.stats.damagedRoadKm = km;
    this.stats.meanRoadDamage = sum / Math.max(1, this.world.links.length);
    // crews wash mud away and patch roads slowly (calm weather only is handled by the caller)
    const crews = this.params.world.cleanupCrews;
    if (crews > 0) {
      const wash = (crews * d * 0.00004) % 1;
      for (let c = 0; c < grid.n; c++) if (this.mud[c]! > 0 && flood.h[c]! < 0.02) this.mud[c] = Math.max(0, this.mud[c]! - wash);
    }
  }
}
