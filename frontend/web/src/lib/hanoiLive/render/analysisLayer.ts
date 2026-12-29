/**
 * The analysis view of the sand table: the map is dimmed and each land cell of the flood grid is painted by the share of ensemble
 * members in which it flooded (`PROB_CLASSES`, the same list the legend reads), with the buildings drawn as gilt wire frames.
 * It shows a computed result only; nothing here is part of the running city.
 */
import * as THREE from "three";
import type { Structures } from "../physics/structures";
import type { World } from "../world";
import type { MapBounds } from "./diorama";
import { PROB_CLASSES, SA_BAN } from "./theme";

const VEIL = 0.66;
const PAINT = 0.94;

export class AnalysisLayer {
  readonly group = new THREE.Group();
  private readonly data: Uint8Array;
  private readonly tex: THREE.DataTexture;
  private readonly plane: THREE.PlaneGeometry;
  private readonly veilMat: THREE.MeshBasicMaterial;
  private readonly paintMat: THREE.MeshBasicMaterial;
  private readonly edgeMat: THREE.LineBasicMaterial;
  private edges: THREE.LineSegments | null = null;
  private fade = 1;
  private readonly rgb: [number, number, number][];

  constructor(bounds: MapBounds, nx: number, ny: number) {
    // the texture is sRGB, so the bytes are the colours written in the legend
    this.rgb = PROB_CLASSES.map((c) => [1, 3, 5].map((i) => parseInt(c.colour.slice(i, i + 2), 16)) as [number, number, number]);
    this.data = new Uint8Array(nx * ny * 4);
    this.tex = new THREE.DataTexture(this.data, nx, ny, THREE.RGBAFormat);
    this.tex.colorSpace = THREE.SRGBColorSpace;
    this.tex.magFilter = THREE.NearestFilter; // crisp cells: the picture has the resolution of the model, no more
    this.tex.minFilter = THREE.NearestFilter;
    this.tex.needsUpdate = true;
    const w = bounds.x1 - bounds.x0;
    const d = bounds.y1 - bounds.y0;
    this.plane = new THREE.PlaneGeometry(w, d).rotateX(-Math.PI / 2);
    const flat = { transparent: true, depthWrite: false, fog: false, toneMapped: false } as const;
    this.veilMat = new THREE.MeshBasicMaterial({ ...flat, color: 0x0c0a08, opacity: VEIL });
    this.paintMat = new THREE.MeshBasicMaterial({ ...flat, map: this.tex, opacity: PAINT });
    this.edgeMat = new THREE.LineBasicMaterial({ ...flat, color: SA_BAN.gilt, opacity: 0.42 });
    for (const [mat, y, order] of [
      [this.veilMat, 0.3, 4],
      [this.paintMat, 0.36, 5],
    ] as const) {
      const m = new THREE.Mesh(this.plane, mat);
      m.position.set((bounds.x0 + bounds.x1) / 2, y, -(bounds.y0 + bounds.y1) / 2);
      m.renderOrder = order;
      this.group.add(m);
    }
    this.group.visible = false;
  }

  /** `share[k]` of cell k: 0..1 from the ensemble, negative on permanent water (left unpainted). */
  set(share: Float32Array): void {
    for (let k = 0; k < share.length; k++) {
      const s = share[k]!;
      if (!(s > 0)) {
        this.data[k * 4 + 3] = 0;
        continue;
      }
      let c = 0;
      while (c < PROB_CLASSES.length - 1 && s > PROB_CLASSES[c]!.upTo + 1e-6) c++;
      const [r, g, b] = this.rgb[c]!;
      this.data.set([r, g, b, 255], k * 4);
    }
    this.tex.needsUpdate = true;
  }

  /** Wire frames of the buildings that still stand (a collapsed one is left out rather than drawn upright). */
  outline(world: World, structures: Structures): void {
    this.removeOutline();
    const pos: number[] = [];
    world.buildings.forEach((b, i) => {
      if (b.poly.length < 3 || (structures.b[i]?.collapse ?? 0) > 0.55) return;
      const h = b.height;
      for (let k = 0; k < b.poly.length; k++) {
        const [x0, y0] = b.poly[k]!;
        const [x1, y1] = b.poly[(k + 1) % b.poly.length]!;
        pos.push(x0, h, -y0, x1, h, -y1, x0, 0.4, -y0, x0, h, -y0);
      }
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    this.edges = new THREE.LineSegments(g, this.edgeMat);
    this.edges.renderOrder = 7;
    this.group.add(this.edges);
  }

  get opacity(): number {
    return this.fade;
  }

  set opacity(v: number) {
    this.fade = v;
    this.veilMat.opacity = VEIL * v;
    this.paintMat.opacity = PAINT * v;
    this.edgeMat.opacity = 0.42 * v;
  }

  private removeOutline(): void {
    if (!this.edges) return;
    this.group.remove(this.edges);
    this.edges.geometry.dispose();
    this.edges = null;
  }

  dispose(): void {
    this.removeOutline();
    this.plane.dispose();
    this.tex.dispose();
    this.veilMat.dispose();
    this.paintMat.dispose();
    this.edgeMat.dispose();
  }
}
