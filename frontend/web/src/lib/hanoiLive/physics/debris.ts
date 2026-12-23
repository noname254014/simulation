/**
 * Litter and storm debris as physical particles (pool of 4000):
 *   ground -> airborne  when the 10-m wind exceeds the lift-off speed of the item class (paper 8 m/s ... brick never) with probability
 *                       rate (V - V_lift) / 10 per second;  airborne items relax towards 0.8 x wind with tau = 1.5 s and fall back with a
 *                       class-dependent sink rate (light items drift far, sheets glide);
 *   ground -> floating  when the local flood depth exceeds the float depth of the class; floating items move with the flood velocity
 *                       field of `Flood.velocity` (x0.85) and settle when the water drains (leaving the "tide line" of litter after a flood);
 *   floating -> lodged  against building-dense cells (porosity < 0.5) or on a storm drain; a lodged item on a paved cell raises the drain
 *                       clogging `Flood.clog` (capacity of the drain falls), the feedback that makes street flooding last longer;
 *   cleanup crews       remove lodged / storm debris and reduce clogging when the weather is calm (rate: 1 item per 8 s per crew).
 * Ambient litter (params.props.litterCount) lies on the pavement of the calm city and is blown around only by strong wind.
 */
import type { Params } from "../params";
import type { Rng } from "../rng";
import type { Flood } from "../environment/flood";
import type { Terrain } from "../environment/terrain";
import type { World } from "../world";

export const DEBRIS_KINDS = ["paper", "plastic", "can", "bottle", "leaf", "branch", "glass", "sheet", "brick", "rubble"] as const;
export type DebrisKind = (typeof DEBRIS_KINDS)[number];
const KIND_ID: Record<DebrisKind, number> = { paper: 0, plastic: 1, can: 2, bottle: 3, leaf: 4, branch: 5, glass: 6, sheet: 7, brick: 8, rubble: 9 };
const LIFT = [8, 10, 17, 22, 7, 24, 35, 16, 99, 99];
const FLOAT_DEPTH = [0.04, 0.05, 0.06, 0.08, 0.04, 0.2, 99, 0.25, 99, 99];
const SINK = [0.25, 0.3, 0.6, 0.7, 0.2, 0.7, 0.8, 0.35, 1, 1];
export const MAX = 4000;
export const GROUND = 1;
export const AIR = 2;
export const FLOAT = 3;
export const LODGED = 4;

export class Debris {
  readonly x = new Float32Array(MAX);
  readonly y = new Float32Array(MAX);
  readonly z = new Float32Array(MAX);
  readonly vx = new Float32Array(MAX);
  readonly vy = new Float32Array(MAX);
  readonly vz = new Float32Array(MAX);
  readonly size = new Float32Array(MAX);
  readonly kind = new Uint8Array(MAX);
  readonly state = new Uint8Array(MAX); // 0 free
  readonly stats = { ground: 0, air: 0, floating: 0, lodged: 0, total: 0, litterGround: 0, meanClog: 0, removed: 0 };
  private head = 0;
  private readonly rng: Rng;
  private readonly v = { u: 0, v: 0 };
  private crewAcc = 0;
  private readonly world: World;
  private readonly params: Params;
  private readonly terrain: Terrain;

  constructor(world: World, params: Params, terrain: Terrain, rng: Rng) {
    this.world = world;
    this.params = params;
    this.terrain = terrain;
    this.rng = rng.fork("debris");
    this.seedLitter();
  }

  /** (Re)create the ambient litter of the calm city. */
  seedLitter(): void {
    const n = Math.min(MAX - 800, this.params.props.litterCount);
    const p = { x: 0, y: 0, dx: 0, dy: 0 };
    for (let k = 0; k < n; k++) {
      const l = this.world.links[this.rng.int(this.world.links.length)]!;
      l.poly.at(this.rng.range(2, Math.max(3, l.len - 2)), p);
      const lat = l.width + this.rng.range(0.15, 1.9);
      const kinds: DebrisKind[] = ["paper", "plastic", "can", "bottle", "leaf"];
      this.spawn(kinds[this.rng.int(kinds.length)]!, p.x + p.dy * lat, p.y - p.dx * lat, 0, 0, 0, 0, this.rng.range(0.1, 0.35), GROUND);
    }
  }

  spawn(kind: DebrisKind, x: number, y: number, z: number, vx: number, vy: number, vz: number, size = 0.3, state: number = AIR): number {
    const i = this.head;
    this.head = (this.head + 1) % MAX;
    this.x[i] = x;
    this.y[i] = y;
    this.z[i] = z;
    this.vx[i] = vx;
    this.vy[i] = vy;
    this.vz[i] = vz;
    this.size[i] = size;
    this.kind[i] = KIND_ID[kind];
    this.state[i] = z <= 0.01 && state === AIR ? GROUND : state;
    return i;
  }

  step(dt: number, windU: number, windV: number, wind: number, rainMmH: number, flood: Flood): void {
    const g = this.terrain.grid;
    const st = this.stats;
    st.ground = st.air = st.floating = st.lodged = st.litterGround = 0;
    const calm = wind < 12 && rainMmH < 10;
    for (let i = 0; i < MAX; i++) {
      const s = this.state[i]!;
      if (!s) continue;
      const k = this.kind[i]!;
      const c = g.cellOf(this.x[i]!, this.y[i]!);
      if (c < 0) {
        this.state[i] = 0;
        continue;
      }
      const depth = flood.h[c]!;
      if (s === GROUND) {
        if (depth > FLOAT_DEPTH[k]! && !this.terrain.water[c]) this.state[i] = FLOAT;
        else if (wind > LIFT[k]! && this.rng.next() < ((wind - LIFT[k]!) / 10) * dt * 0.5) {
          this.state[i] = AIR;
          this.vz[i] = 1.2 + this.rng.next() * 2;
          this.vx[i] = windU * 0.6;
          this.vy[i] = windV * 0.6;
          this.z[i] = 0.1;
        }
      } else if (s === AIR) {
        const a = Math.min(1, dt / 1.5);
        this.vx[i] = this.vx[i]! + (windU * 0.8 - this.vx[i]!) * a;
        this.vy[i] = this.vy[i]! + (windV * 0.8 - this.vy[i]!) * a;
        this.vz[i] = this.vz[i]! - 9.81 * SINK[k]! * dt;
        this.x[i] = this.x[i]! + this.vx[i]! * dt;
        this.y[i] = this.y[i]! + this.vy[i]! * dt;
        this.z[i] = this.z[i]! + this.vz[i]! * dt;
        if (this.z[i]! <= 0) {
          this.z[i] = 0;
          this.vx[i] = this.vy[i] = this.vz[i] = 0;
          this.state[i] = GROUND;
        }
      } else if (s === FLOAT) {
        if (depth < 0.025) {
          this.state[i] = GROUND;
          this.z[i] = 0;
        } else {
          flood.velocity(c, this.v);
          this.x[i] = this.x[i]! + this.v.u * 0.85 * dt;
          this.y[i] = this.y[i]! + this.v.v * 0.85 * dt;
          this.z[i] = depth;
          const phi = this.terrain.phi[c]!;
          if (phi < 0.5 && this.rng.next() < 0.15 * dt) this.state[i] = LODGED;
          else if (this.terrain.paved[c] && this.rng.next() < 0.03 * dt) {
            this.state[i] = LODGED;
            flood.clog[c] = Math.min(0.92, flood.clog[c]! + 0.012 * (0.5 + this.size[i]!));
          }
        }
      } else if (s === LODGED) {
        if (depth < 0.02) this.state[i] = GROUND;
      }
      const s2 = this.state[i]!;
      if (s2 === GROUND) {
        st.ground++;
        if (k < 5) st.litterGround++;
      } else if (s2 === AIR) st.air++;
      else if (s2 === FLOAT) st.floating++;
      else if (s2 === LODGED) st.lodged++;
    }
    st.total = st.ground + st.air + st.floating + st.lodged;
    // cleanup crews: remove lodged / storm debris, unclog drains
    if (calm && this.params.world.cleanupCrews > 0) {
      this.crewAcc += (this.params.world.cleanupCrews * dt) / 8;
      while (this.crewAcc >= 1) {
        this.crewAcc -= 1;
        for (let tries = 0; tries < 40; tries++) {
          const i = this.rng.int(MAX);
          const s = this.state[i]!;
          if ((s === LODGED || s === GROUND) && this.kind[i]! >= 5) {
            this.state[i] = 0;
            st.removed++;
            const c = g.cellOf(this.x[i]!, this.y[i]!);
            if (c >= 0) flood.clog[c] = Math.max(0, flood.clog[c]! - 0.02);
            break;
          }
        }
      }
    }
    // global drain clog (mean over paved cells), refreshed cheaply
    let sum = 0;
    let n = 0;
    for (let c = 0; c < g.n; c += 7) {
      if (this.terrain.paved[c]) {
        sum += flood.clog[c]!;
        n++;
      }
    }
    st.meanClog = n ? sum / n : 0;
  }
}
