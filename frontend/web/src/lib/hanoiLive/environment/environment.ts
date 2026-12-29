/**
 * Environment: the physical world around the agents.  One object owns terrain, weather, flood solver and every physical object class,
 * advances them in a fixed order and reports the result to traffic (depth per link, road damage) and to the monitoring panel.
 *
 *   step order:  weather -> flood -> surface -> structures -> vegetation -> furniture -> debris -> link coupling (every 2 s)
 * Inputs (set by scenario events or the UI): `weather.target`, `flood.overflowQ`.  Nothing here reads the DOM or the wall clock.
 */
import type { Params } from "../params";
import type { Rng } from "../rng";
import type { Signals } from "../signals";
import type { Traffic } from "../traffic";
import type { World } from "../world";
import { Debris } from "../physics/debris";
import { Furniture } from "../physics/furniture";
import { Structures } from "../physics/structures";
import { Surface } from "../physics/surface";
import { Vegetation } from "../physics/vegetation";
import { Flood } from "./flood";
import { buildTerrain, type Terrain } from "./terrain";
import { Weather } from "./weather";

export interface EnvKpi {
  rainMmH: number;
  cumRainMm: number;
  windMps: number;
  gustPeak: number;
  windDirDeg: number;
  fog: number;
  heatC: number;
  flood: { volumeM3: number; maxDepth: number; meanDepthWet: number; inundatedKm2: number; overflowQ: number; drainClog: number; passableFraction: number };
  buildings: { ds: number[]; windowsBroken: number; roofLost: number; collapsed: number; floodedFloors: number };
  trees: { standing: number; leaning: number; fallen: number; cleared: number };
  furniture: { total: number; fallen: number; billboardsDown: number; lampsDown: number };
  debris: { air: number; floating: number; lodged: number; ground: number; litterGround: number; total: number };
  surface: { mudKm2: number; damagedRoadKm: number; meanRoadDamage: number };
  roads: { closed: number; flooded: number; blockedByObstacles: number };
}

export class Environment {
  readonly terrain: Terrain;
  readonly weather: Weather;
  readonly flood: Flood;
  readonly debris: Debris;
  readonly structures: Structures;
  readonly vegetation: Vegetation;
  readonly furniture: Furniture;
  readonly surface: Surface;
  private acc = 2;
  private slow = 1;
  private readonly world: World;
  private readonly traffic: Traffic;
  private readonly params: Params;
  /** Pumping stations running (a blackout scenario switches them off). */
  pumpsOn = true;

  constructor(world: World, params: Params, rng: Rng, signals: Signals, traffic: Traffic) {
    this.world = world;
    this.traffic = traffic;
    this.terrain = buildTerrain(world, rng);
    this.weather = new Weather(rng);
    this.flood = new Flood(this.terrain);
    this.params = params;
    this.applyParams();
    this.debris = new Debris(world, params, this.terrain, rng);
    this.structures = new Structures(world, params, rng, this.terrain.grid, this.debris);
    this.vegetation = new Vegetation(world, params, rng, this.terrain, this.debris, traffic);
    this.furniture = new Furniture(world, params, rng, signals, traffic, this.debris, this.structures);
    this.surface = new Surface(world, this.terrain, params);
  }

  /**
   * Copy the world parameters that may be edited while the city runs into the flood solver.  Pump capacity is its own
   * figure [m3/s] (label U: assumed, not surveyed); it is not derived from the storm-drain figure, which is a depth rate [mm/h].
   */
  applyParams(): void {
    const p = this.params.world;
    this.flood.drainMmH = p.drainMmH;
    this.flood.infiltrationMmH = p.infiltrationMmH;
    this.flood.pumpQ = this.pumpsOn ? p.pumpM3s : 0;
  }

  step(dt: number, t: number): void {
    this.applyParams();
    const w = this.weather;
    w.step(dt);
    this.flood.step(dt, w.rainMmH);
    this.surface.step(dt, this.flood);
    // slow objects: 1 s cadence (their time constants are 8 s and longer)
    this.slow += dt;
    if (this.slow >= 1) {
      const d = this.slow;
      this.slow = 0;
      this.structures.step(d, w.wind, w.windDir, this.flood, t);
      this.vegetation.step(d, t, w.wind, w.windDir, this.flood);
      this.furniture.step(d, t, w.wind, w.windDir);
    }
    this.debris.step(dt, w.windU, w.windV, w.wind, w.rainMmH, this.flood);
    this.acc += dt;
    if (this.acc >= 2) {
      this.acc = 0;
      this.couple();
    }
  }

  /** Flood depth / road damage -> traffic arrays. */
  private couple(): void {
    const tr = this.traffic;
    for (const l of this.world.links) {
      let d = 0;
      for (const c of this.surface.cellsOf(l.idx)) d = Math.max(d, this.flood.h[c]!);
      tr.depth[l.idx] = d;
    }
  }

  /** Depth at a world position (m). */
  depthAt(x: number, y: number): number {
    return this.flood.depthAt(x, y);
  }

  /** Walking-speed factor on the ground at (x, y): water, mud and storm wind slow people down. */
  groundFactor(x: number, y: number): number {
    const c = this.terrain.grid.cellOf(x, y);
    if (c < 0) return 1;
    const d = this.flood.h[c]!;
    const mud = this.surface.mud[c]!;
    const wind = Math.max(0, this.weather.wind - 12) / 40;
    return Math.max(0.2, (d > 0.05 ? Math.max(0.25, 1 - d / 0.9) : 1) * (1 - 0.25 * mud) * (1 - Math.min(0.5, wind)));
  }

  snapshot(): EnvKpi {
    const w = this.weather;
    const f = this.flood;
    f.refreshStats();
    const s = this.structures;
    let win = 0;
    let roof = 0;
    let coll = 0;
    let ff = 0;
    for (const b of s.b) {
      win += b.windows;
      roof += b.roof;
      if (b.collapse > 0.55) coll++;
      if (b.waterMark > 0.4) ff++;
    }
    const nb = Math.max(1, s.b.length);
    let flooded = 0;
    let closed = 0;
    let blocked = 0;
    for (const l of this.world.links) {
      if (this.traffic.depth[l.idx]! > 0.3) flooded++;
      if (this.traffic.closed[l.idx]) closed++;
      if (this.traffic.lv[l.idx]!.some((v) => v.kind === "obstacle")) blocked++;
    }
    const L = Math.max(1, this.world.links.length);
    return {
      rainMmH: w.rainMmH, cumRainMm: w.cumRainMm, windMps: w.wind, gustPeak: w.peakWind, windDirDeg: ((w.windDir * 180) / Math.PI + 360) % 360, fog: w.fog, heatC: w.heatC,
      flood: { volumeM3: f.stats.volumeM3, maxDepth: f.stats.maxDepth, meanDepthWet: f.stats.meanDepthWet, inundatedKm2: f.stats.inundatedKm2, overflowQ: f.overflowQ, drainClog: this.debris.stats.meanClog, passableFraction: 1 - flooded / L },
      buildings: { ds: [...s.counts], windowsBroken: win / nb, roofLost: roof / nb, collapsed: coll, floodedFloors: ff },
      trees: { ...this.vegetation.stats },
      furniture: { total: this.furniture.stats.total, fallen: this.furniture.stats.fallen, billboardsDown: this.furniture.stats.billboardsDown, lampsDown: this.furniture.stats.lampsDown },
      debris: { air: this.debris.stats.air, floating: this.debris.stats.floating, lodged: this.debris.stats.lodged, ground: this.debris.stats.ground, litterGround: this.debris.stats.litterGround, total: this.debris.stats.total },
      surface: { mudKm2: this.surface.stats.mudCoverKm2, damagedRoadKm: this.surface.stats.damagedRoadKm, meanRoadDamage: this.surface.stats.meanRoadDamage },
      roads: { closed, flooded, blockedByObstacles: blocked },
    };
  }
}
