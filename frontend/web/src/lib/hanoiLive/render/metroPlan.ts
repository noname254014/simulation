/**
 * Metro line 2 through the old quarter (public/city/hanoi_metro_line2.json): a line that is under construction.
 *
 * By default only the project is shown: a dashed alignment and the planned station boxes, with no trains.  In the "preview" view the
 * engine runs the line (LiveApp rebuilds the city with it) and the trains drawn here are the engine's trains.  The tunnel lies under the
 * ground, so both views are drawn without depth testing (an "X-ray" overlay).
 */
import * as THREE from "three";
import { Polyline, ribbonGeometry } from "../../hanoiCity/geometry";
import type { MetroLineData } from "../../hanoiCity/types";
import type { LiveEngine } from "../engine";

export interface MetroPlan {
  status: "under_construction";
  groundbreaking: string;
  expected_opening: string;
  geometry_note: string;
  sources: { title: string; url: string }[];
  line: MetroLineData;
}

export interface PlanLabel {
  text: string;
  x: number;
  y: number;
  h: number;
  priority: number;
}

const STATION_LEN = 150;
const STATION_W = 22;
const CAR_LEN = 19;
const CARS = 4;
const MAX_CARS = 64;

export class MetroPlanLayer {
  readonly group = new THREE.Group();
  private readonly works = new THREE.Group();
  private readonly running = new THREE.Group();
  private readonly trains: THREE.InstancedMesh;
  /** dark rim under the cars so that they read against the coloured line and the station boxes */
  private readonly rims: THREE.InstancedMesh;
  private readonly path: Polyline;
  private readonly colour: THREE.Color;
  private readonly carColour = new THREE.Color("#fff6e4");
  private readonly frontColour = new THREE.Color("#ffc94d");
  private preview = false;
  private readonly m = new THREE.Matrix4();
  private readonly q = new THREE.Quaternion();
  private readonly v = new THREE.Vector3();
  private readonly sc = new THREE.Vector3();
  private readonly up = new THREE.Vector3(0, 1, 0);
  private readonly at = { x: 0, y: 0, dx: 0, dy: 0 };
  readonly plan: MetroPlan;

  constructor(plan: MetroPlan) {
    this.plan = plan;
    const line = plan.line;
    this.path = new Polyline(line.polyline);
    this.colour = new THREE.Color(line.colour);
    const xray = (color: THREE.ColorRepresentation, opacity: number): THREE.MeshBasicMaterial =>
      new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthTest: false, depthWrite: false, side: THREE.DoubleSide, fog: false });
    const add = (to: THREE.Group, mesh: THREE.Mesh, order: number): void => {
      mesh.renderOrder = order;
      to.add(mesh);
    };

    add(this.group, new THREE.Mesh(ribbonGeometry(line.polyline, 20, 0.5), xray(this.colour, 0.16)), 20);

    // under construction: dashes along the alignment
    const dashes: THREE.Matrix4[] = [];
    for (let s = 8; s < this.path.total - 8; s += 28) {
      this.path.at(s, this.at);
      this.q.setFromAxisAngle(this.up, Math.atan2(this.at.dy, this.at.dx));
      dashes.push(new THREE.Matrix4().compose(new THREE.Vector3(this.at.x, 0.8, -this.at.y), this.q, new THREE.Vector3(15, 0.2, 5)));
    }
    const dashMesh = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), xray(this.colour, 0.85), dashes.length);
    dashes.forEach((d, i) => dashMesh.setMatrixAt(i, d));
    add(this.works, dashMesh, 21);

    add(this.running, new THREE.Mesh(ribbonGeometry(line.polyline, 6, 0.8), xray(this.colour, 0.9)), 21);

    // stations: outline of the box (approximate size) and a ring at the published position
    const box = new THREE.BoxGeometry(1, 1, 1);
    for (const st of line.stations) {
      const c = Math.min(this.path.total - STATION_LEN / 2, Math.max(STATION_LEN / 2, st.s_m));
      this.path.at(c, this.at);
      const yaw = Math.atan2(this.at.dy, this.at.dx);
      const hall = new THREE.Group();
      hall.position.set(this.at.x, 0.8, -this.at.y);
      hall.rotation.y = yaw;
      for (const [x, z, w, d] of [
        [0, STATION_W / 2, STATION_LEN, 2.5], [0, -STATION_W / 2, STATION_LEN, 2.5], [STATION_LEN / 2, 0, 2.5, STATION_W], [-STATION_LEN / 2, 0, 2.5, STATION_W],
      ] as const) {
        const edge = new THREE.Mesh(box, xray("#fff1d6", 0.9));
        edge.position.set(x, 0, z);
        edge.scale.set(w, 0.2, d);
        edge.renderOrder = 22;
        hall.add(edge);
      }
      this.group.add(hall);
      const floor = new THREE.Mesh(box, xray(this.colour, 0.4));
      floor.position.copy(hall.position);
      floor.rotation.y = yaw;
      floor.scale.set(STATION_LEN, 0.1, STATION_W);
      add(this.running, floor, 21);
      const ring = new THREE.Mesh(new THREE.RingGeometry(13, 19, 36).rotateX(-Math.PI / 2), xray("#fff1d6", 0.95));
      ring.position.set(st.xy[0], 1, -st.xy[1]);
      add(this.group, ring, 23);
    }

    const cars = (color: THREE.ColorRepresentation, order: number): THREE.InstancedMesh => {
      const mesh = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), xray(color, 1), MAX_CARS);
      mesh.count = 0;
      mesh.renderOrder = order;
      mesh.frustumCulled = false;
      return mesh;
    };
    this.rims = cars("#2b0a16", 24);
    this.trains = cars("#ffffff", 25);
    this.group.add(this.works, this.running, this.rims, this.trains);
    this.setPreview(false);
  }

  setPreview(on: boolean): void {
    this.preview = on;
    this.works.visible = !on;
    this.running.visible = on;
    this.trains.visible = on;
    this.rims.visible = on;
  }

  /** Names drawn by the label layer; the wording always says that the line is not in service. */
  labels(): PlanLabel[] {
    const line = this.plan.line;
    this.path.at(this.path.total * 0.42, this.at);
    const head = this.preview ? "Metro số 2 — xem trước (giả định đã vận hành)" : "Metro số 2 — đang thi công";
    return [
      { text: head, x: this.at.x, y: this.at.y, h: 52, priority: 4.5 },
      // above the lake's name (C9 stands beside it), below the landmarks
      ...line.stations.map((st) => ({ text: this.preview ? st.name : `${st.name} (dự kiến)`, x: st.xy[0], y: st.xy[1], h: 34, priority: 4.2 })),
    ];
  }

  /** Draw the engine's trains of this line. `back` is the part of the last engine step not yet shown [s]. */
  draw(engine: LiveEngine, back: number): void {
    if (!this.preview) return;
    const li = engine.world.metro.findIndex((l) => l.id === this.plan.line.id);
    let n = 0;
    const half = ((CARS - 1) * (CAR_LEN + 1)) / 2 + CAR_LEN / 2;
    for (const tr of li < 0 ? [] : engine.metro.lines[li]!.trains) {
      const s = Math.min(this.path.total - half, Math.max(half, tr.s - tr.dir * tr.v * back));
      for (let k = 0; k < CARS && n < MAX_CARS; k++, n++) {
        this.path.at(s + (k - (CARS - 1) / 2) * (CAR_LEN + 1), this.at);
        this.q.setFromAxisAngle(this.up, Math.atan2(this.at.dy, this.at.dx));
        this.m.compose(this.v.set(this.at.x, 2, -this.at.y), this.q, this.sc.set(CAR_LEN, 3, 8));
        this.trains.setMatrixAt(n, this.m);
        this.m.compose(this.v, this.q, this.sc.set(CAR_LEN + 5, 2, 13));
        this.rims.setMatrixAt(n, this.m);
        const front = tr.dir === 1 ? k === CARS - 1 : k === 0;
        this.trains.setColorAt(n, front ? this.frontColour : this.carColour);
      }
    }
    this.trains.count = n;
    this.rims.count = n;
    this.rims.instanceMatrix.needsUpdate = true;
    this.trains.instanceMatrix.needsUpdate = true;
    if (this.trains.instanceColor) this.trains.instanceColor.needsUpdate = true;
  }

  dispose(): void {
    this.group.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      mesh.geometry.dispose();
      (mesh.material as THREE.Material).dispose();
    });
  }
}
