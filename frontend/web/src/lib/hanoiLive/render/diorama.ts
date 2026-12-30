/**
 * The "sa bàn" (sand table) frame around the city: a lacquered plinth with gilt rim holding the terrain grid, standing on a sheet of
 * hand-drawn parchment (ink contour rings after Đông Sơn bronze drums, north arrow, scale bar).  It replaces the endless grey plane and states on
 * the model itself where the city comes from and that the simulation is uncalibrated.  Decoration only; all artwork is drawn here.
 */
import * as THREE from "three";
import { SA_BAN } from "./theme";

/** Height of the plinth [m]. */
const TH = 46;
/** Width of the gilt rim [m]. */
const RIM = 7;

export interface MapBounds {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

export class Diorama {
  readonly group = new THREE.Group();
  private readonly disposables: { dispose(): void }[] = [];

  constructor(b: MapBounds, caption = "SA BÀN · THÀNH PHỐ TỔNG HỢP · MÔ PHỎNG CHƯA HIỆU CHỈNH") {
    const w = b.x1 - b.x0;
    const d = b.y1 - b.y0;
    const cx = (b.x0 + b.x1) / 2;
    const cz = -(b.y0 + b.y1) / 2;

    // parchment table
    const span = Math.max(w, d) * 3.6;
    const tex = this.keep(parchment(span, w, d));
    const table = new THREE.Mesh(
      this.keep(new THREE.PlaneGeometry(span, span).rotateX(-Math.PI / 2)),
      this.keep(new THREE.MeshLambertMaterial({ map: tex })),
    );
    table.position.set(cx, -TH - 0.5, cz);
    table.receiveShadow = true;
    this.group.add(table);

    // plinth
    const side = this.keep(new THREE.MeshLambertMaterial({ color: SA_BAN.lacquer }));
    const under = this.keep(new THREE.MeshLambertMaterial({ color: SA_BAN.lacquerDeep }));
    const slab = new THREE.Mesh(this.keep(new THREE.BoxGeometry(w + 2 * RIM, TH - 0.4, d + 2 * RIM)), [side, side, under, under, side, side]);
    slab.position.set(cx, -TH / 2 - 0.3, cz);
    slab.castShadow = true;
    this.group.add(slab);

    // gilt rim (top) and foot moulding, corner bosses
    const gilt = this.keep(new THREE.MeshPhongMaterial({ color: SA_BAN.gilt, specular: 0x665533, shininess: 60 }));
    const bar = (lx: number, lz: number, x: number, y: number, z: number, h: number): void => {
      const m = new THREE.Mesh(this.keep(new THREE.BoxGeometry(lx, h, lz)), gilt);
      m.position.set(x, y, z);
      m.castShadow = true;
      this.group.add(m);
    };
    const hx = w / 2 + RIM / 2;
    const hz = d / 2 + RIM / 2;
    for (const [y, h, out] of [
      [0.6, 2.4, 0],
      [-TH + 2, 3.4, 3],
    ] as const) {
      bar(w + 2 * RIM + 2 * out, RIM, cx, y, cz - hz - out, h);
      bar(w + 2 * RIM + 2 * out, RIM, cx, y, cz + hz + out, h);
      bar(RIM, d, cx - hx - out, y, cz, h);
      bar(RIM, d, cx + hx + out, y, cz, h);
    }
    const boss = this.keep(new THREE.SphereGeometry(RIM * 1.1, 16, 10));
    for (const sx of [-1, 1]) {
      for (const sz of [-1, 1]) {
        const m = new THREE.Mesh(boss, gilt);
        m.position.set(cx + sx * hx, 3, cz + sz * hz);
        m.castShadow = true;
        this.group.add(m);
      }
    }

    // engraved plate on the south face (the one seen from the default camera)
    const plate = this.keep(engraving(caption));
    const pw = Math.min(w * 0.62, 1500);
    const ph = pw / (2048 / 80);
    const pm = new THREE.Mesh(this.keep(new THREE.PlaneGeometry(pw, Math.min(ph, TH * 0.66))), this.keep(new THREE.MeshBasicMaterial({ map: plate, transparent: true })));
    pm.position.set(cx, -TH / 2, cz + d / 2 + RIM + 0.4);
    this.group.add(pm);
  }

  private keep<T extends { dispose(): void }>(x: T): T {
    this.disposables.push(x);
    return x;
  }

  dispose(): void {
    for (const x of this.disposables) x.dispose();
  }
}

function engraving(text: string): THREE.CanvasTexture {
  const c = document.createElement("canvas");
  c.width = 2048;
  c.height = 80;
  const g = c.getContext("2d")!;
  g.fillStyle = "#e7c46b";
  g.font = "600 50px 'EB Garamond', 'Be Vietnam Pro', serif";
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.fillText(text, 1024, 42, 2000);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

/** Parchment sheet of `span` metres centred on the city (w x d metres): paper grain, drum rings, contour lines, north arrow, scale bar. */
function parchment(span: number, w: number, d: number): THREE.CanvasTexture {
  const S = 2048;
  const px = S / span; // pixels per metre
  const c = document.createElement("canvas");
  c.width = c.height = S;
  const g = c.getContext("2d")!;
  g.fillStyle = SA_BAN.parchment;
  g.fillRect(0, 0, S, S);
  // paper grain and stains (deterministic)
  let s = 12345;
  const rnd = (): number => ((s = (s * 48271) % 2147483647) / 2147483647);
  for (let i = 0; i < 9000; i++) {
    g.fillStyle = rnd() < 0.5 ? "rgba(120,90,50,0.07)" : "rgba(255,248,225,0.09)";
    g.fillRect(rnd() * S, rnd() * S, 1 + rnd() * 3, 1 + rnd() * 3);
  }
  for (let i = 0; i < 40; i++) {
    const x = rnd() * S;
    const y = rnd() * S;
    const r = 40 + rnd() * 160;
    const grd = g.createRadialGradient(x, y, 0, x, y, r);
    grd.addColorStop(0, "rgba(140,105,60,0.10)");
    grd.addColorStop(1, "rgba(140,105,60,0)");
    g.fillStyle = grd;
    g.fillRect(x - r, y - r, 2 * r, 2 * r);
  }
  const mid = S / 2;
  const hw = (w / 2) * px;
  const hd = (d / 2) * px;
  // concentric rings with ticks (bronze-drum rhythm), very faint
  g.strokeStyle = "rgba(90,66,36,0.28)";
  const r0 = Math.hypot(hw, hd) + 40;
  [0, 34, 46, 104, 118].forEach((dr, k) => {
    g.lineWidth = k === 1 || k === 3 ? 4 : 1.5;
    g.beginPath();
    g.arc(mid, mid, r0 + dr, 0, Math.PI * 2);
    g.stroke();
  });
  g.lineWidth = 2;
  for (let i = 0; i < 180; i++) {
    const a = (i / 180) * Math.PI * 2;
    g.beginPath();
    g.moveTo(mid + Math.cos(a) * (r0 + 48), mid + Math.sin(a) * (r0 + 48));
    g.lineTo(mid + Math.cos(a + 0.012) * (r0 + 102), mid + Math.sin(a + 0.012) * (r0 + 102));
    g.stroke();
  }
  // wandering ink contour lines far from the model
  g.strokeStyle = "rgba(90,66,36,0.22)";
  g.lineWidth = 2;
  for (let k = 0; k < 16; k++) {
    const base = r0 + 190 + k * 42;
    const ph = rnd() * 6;
    g.beginPath();
    for (let i = 0; i <= 240; i++) {
      const a = (i / 240) * Math.PI * 2;
      const r = base + Math.sin(a * 3 + ph) * 16 + Math.sin(a * 7 + ph * 2) * 7;
      const x = mid + Math.cos(a) * r;
      const y = mid + Math.sin(a) * r;
      if (i === 0) g.moveTo(x, y);
      else g.lineTo(x, y);
    }
    g.stroke();
  }
  // north arrow and 500 m scale bar, south of the plinth (map north = up on the sheet)
  const baseY = mid + hd + 26;
  g.fillStyle = SA_BAN.ink;
  g.strokeStyle = SA_BAN.ink;
  const L = 500 * px;
  const sx = mid + hw - 90 - L; // next to the north arrow: the control panel hides the western end of the sheet
  g.lineWidth = 3;
  g.beginPath();
  g.moveTo(sx, baseY);
  g.lineTo(sx + L, baseY);
  for (const t of [0, 0.5, 1]) {
    g.moveTo(sx + L * t, baseY - 9);
    g.lineTo(sx + L * t, baseY + 3);
  }
  g.stroke();
  g.font = "600 22px 'Be Vietnam Pro', sans-serif";
  g.textBaseline = "top";
  g.textAlign = "left";
  g.fillText("0", sx - 5, baseY + 8);
  g.textAlign = "right";
  g.fillText("500 m", sx + L + 10, baseY + 8);
  const nx = mid + hw - 30;
  const ny = baseY + 14;
  g.beginPath();
  g.moveTo(nx, ny - 24);
  g.lineTo(nx + 12, ny + 14);
  g.lineTo(nx, ny + 6);
  g.lineTo(nx - 12, ny + 14);
  g.closePath();
  g.fill();
  g.textAlign = "center";
  g.fillText("B", nx, ny + 18);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}
