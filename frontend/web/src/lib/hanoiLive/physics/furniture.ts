/**
 * Street furniture and signage as physical objects: lamp posts, traffic / street signs, litter bins, signal poles (cantilevered),
 * rooftop billboards and shop signs.  Each item has a critical 10-m gust speed (label U, typical order of magnitude for the class):
 *   lamp 34 +- 5 m/s, sign 29 +- 5, bin 22 +- 4, signal pole 40 +- 5, billboard 30 +- 5, shop sign 26 +- 5  (m/s)
 * and the same progressive-tilt law as trees:  tilt += (V/Vc - 0.85) dt / 8 s when V/Vc > 0.9;  at tilt = 1 the item falls.
 * Billboards and shop signs detach: the panel becomes airborne debris (class "sheet") and the frame stays broken; poles / signs / lamps
 * fall to the side they lean to and, when they fall towards the road, become small obstacle "vehicles" until cleared by a crew.
 * A rooftop billboard also fails when its building has lost its roof (`Structures.b[i].roof > 0.5`).
 */
import type { Params } from "../params";
import type { Rng } from "../rng";
import type { Traffic, Vehicle } from "../traffic";
import type { World } from "../world";
import type { Signals } from "../signals";
import type { Structures } from "./structures";
import type { Debris } from "./debris";

export type FurnitureType = "lamp" | "sign" | "bin" | "signal" | "billboard" | "shopsign";
const VC: Record<FurnitureType, [number, number]> = { lamp: [34, 5], sign: [29, 5], bin: [22, 4], signal: [40, 5], billboard: [30, 5], shopsign: [26, 5] };

export interface Item {
  type: FurnitureType;
  x: number;
  y: number;
  z: number; // base height (rooftop / facade items)
  rot: number; // facing (rad)
  w: number;
  h: number;
  vc: number;
  tilt: number;
  state: 0 | 1 | 2; // 0 intact, 1 tilting, 2 fallen / detached
  link: number;
  s: number;
  building: number;
  fall: number;
  obstacle: Vehicle | null;
  node: number; // signal poles: the node they belong to (for blackout lamps)
}

export class Furniture {
  readonly items: Item[] = [];
  readonly stats = { total: 0, intact: 0, tilting: 0, fallen: 0, billboardsDown: 0, lampsDown: 0 };
  private readonly rng: Rng;
  private crewAcc = 0;
  private readonly world: World;
  private readonly params: Params;
  private readonly traffic: Traffic;
  private readonly debris: Debris;
  private readonly structures: Structures;

  constructor(world: World, params: Params, rng: Rng, signals: Signals, traffic: Traffic, debris: Debris, structures: Structures) {
    this.world = world;
    this.params = params;
    this.traffic = traffic;
    this.debris = debris;
    this.structures = structures;
    this.rng = rng.fork("furniture");
    this.place(signals);
  }

  private add(type: FurnitureType, x: number, y: number, z: number, rot: number, w: number, h: number, link: number, s: number, building: number, node = -1): void {
    const [m, sd] = VC[type];
    this.items.push({ type, x, y, z, rot, w, h, vc: m + sd * this.rng.normalClamped(0, 1, -2, 2), tilt: 0, state: 0, link, s, building, fall: 0, obstacle: null, node });
  }

  place(signals: Signals): void {
    const pr = this.params.props;
    const p = { x: 0, y: 0, dx: 0, dy: 0 };
    const along = (li: number, spacing: number, lat: number, type: FurnitureType, w: number, h: number): void => {
      if (spacing <= 0 || spacing > 1000) return;
      const l = this.world.links[li]!;
      for (let s = 8 + this.rng.range(0, spacing); s < l.len - 8; s += spacing * this.rng.range(0.85, 1.15)) {
        l.poly.at(s, p);
        this.add(type, p.x + p.dy * lat, p.y - p.dx * lat, 0, Math.atan2(p.dy, p.dx), w, h, li, s, -1);
      }
    };
    for (const l of this.world.links) {
      along(l.idx, pr.lampSpacingM, l.width + 1.9, "lamp", 0.2, 8);
      along(l.idx, pr.signDensity > 0 ? 100 / pr.signDensity : 0, l.width + 1.5, "sign", 0.7, 2.6);
      along(l.idx, pr.binDensity > 0 ? 100 / pr.binDensity : 0, l.width + 1.4, "bin", 0.5, 0.9);
    }
    for (const st of signals.states) {
      const n = this.world.nodes[st.node]!;
      for (const li of n.ins) {
        const l = this.world.links[li]!;
        l.poly.at(l.len - 2.5, p);
        this.add("signal", p.x + p.dy * (l.width + 1.3), p.y - p.dx * (l.width + 1.3), 0, Math.atan2(p.dy, p.dx), 0.3, 6, li, l.len - 2.5, -1, st.node);
      }
    }
    this.world.buildings.forEach((b, i) => {
      if (b.height > 18 && this.rng.chance(pr.billboardShare)) this.add("billboard", b.cx, b.cy, b.height, this.rng.range(0, Math.PI * 2), 6, 3, b.door.link, b.door.sw, i);
      else if (b.height <= 12 && this.rng.chance(pr.shopSignShare)) this.add("shopsign", b.door.x, b.door.y, 3.6, this.rng.range(0, Math.PI * 2), 1.6, 0.7, b.door.link, b.door.sw, i);
    });
    this.stats.total = this.items.length;
  }

  step(dt: number, t: number, v10: number, windDir: number): void {
    const st = this.stats;
    st.intact = st.tilting = st.fallen = st.billboardsDown = st.lampsDown = 0;
    for (const it of this.items) {
      if (it.state < 2) {
        let vc = it.vc;
        if (it.building >= 0 && this.structures.b[it.building]!.roof > 0.5 && it.type === "billboard") vc *= 0.6;
        const r = v10 / vc;
        if (r > 0.9) {
          it.state = 1;
          it.fall = windDir + this.rng.range(-0.4, 0.4);
          it.tilt = Math.min(1, it.tilt + ((r - 0.85) / 8) * dt);
          if (it.tilt >= 1) this.fall(it, t, v10, windDir);
        } else if (it.state === 1 && r < 0.75) {
          it.tilt = Math.max(0, it.tilt - dt / 90);
          if (it.tilt <= 0.02) it.state = 0;
        }
      }
      if (it.state === 0) st.intact++;
      else if (it.state === 1) st.tilting++;
      else {
        st.fallen++;
        if (it.type === "billboard") st.billboardsDown++;
        if (it.type === "lamp") st.lampsDown++;
      }
    }
    if (v10 < 15 && this.params.world.cleanupCrews > 0) {
      this.crewAcc += (this.params.world.cleanupCrews * dt) / 120;
      while (this.crewAcc >= 1) {
        this.crewAcc -= 1;
        const it = this.items.find((q) => q.obstacle !== null);
        if (!it) break;
        this.traffic.removeVehicle(it.obstacle!);
        it.obstacle = null;
      }
    }
  }

  private fall(it: Item, t: number, v10: number, windDir: number): void {
    it.state = 2;
    it.tilt = 1;
    if (it.type === "billboard" || it.type === "shopsign") {
      this.debris.spawn("sheet", it.x, it.y, it.z + it.h, Math.cos(windDir) * v10 * 0.6, Math.sin(windDir) * v10 * 0.6, 3, 1.5);
      return;
    }
    const l = this.world.links[it.link]!;
    const p = { x: 0, y: 0, dx: 0, dy: 0 };
    l.poly.at(it.s, p);
    const nx = p.dy;
    const ny = -p.dx; // right normal: the item stands on the right pavement; the road lies towards -n
    const towards = -(Math.cos(it.fall) * nx + Math.sin(it.fall) * ny);
    if (towards > 0.3 && it.h > 2) {
      const reach = Math.min(l.width, it.h * towards);
      it.obstacle = this.traffic.addObstacle(it.link, it.s, Math.max(reach / 2, l.width - reach / 2), 1.2, Math.max(0.4, reach), it.type, t);
    }
  }
}
