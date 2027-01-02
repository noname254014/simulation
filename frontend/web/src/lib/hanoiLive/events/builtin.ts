/**
 * Built-in scenario events (15 types; the earthquake has its own module, quake.ts).  Each is a plugin of the registry (see types.ts);
 * labels U = plausible, not calibrated.
 *
 *   weather   rain · wind · fog · heat
 *   water     river_overflow
 *   infra     blackout · closure · metro
 *   hazard    accident · trees · fire · quake
 *   social    surge · crowd · ped
 *
 * Intensity envelope of the continuous effects: trapezoid with ramps of 20 % of the duration on each side (>= 30 s): `edge(t)`.
 */
import type { LiveEngine } from "../engine";
import type { Rng } from "../rng";
import type { Vehicle } from "../traffic";
import "./quake";
import { registerEvent } from "./registry";
import type { Contribution, ScenarioEvent } from "./types";

/** Move foreign keys (replay-style names) to the canonical field names; the foreign key is dropped. */
function rename(r: Record<string, unknown>, map: Record<string, string>): Record<string, unknown> {
  const out = { ...r };
  for (const [from, to] of Object.entries(map)) {
    if (!(from in out)) continue;
    if (out[to] === undefined) out[to] = out[from];
    delete out[from];
  }
  return out;
}
const bool01 = (v: unknown): unknown => (v === true ? 1 : v === false ? 0 : v);

const P = (ev: ScenarioEvent, k: string): number => Number(ev.p[k]);
const S = (ev: ScenarioEvent, k: string): string => String(ev.p[k]);

/** trapezoid envelope in [0, 1]: ramps up / down over `rho` of the duration (at least 30 s, at most half) */
export function edge(t: number, ev: ScenarioEvent, rho = 0.2): number {
  const D = ev.t1 - ev.t0;
  if (D <= 0 || t < ev.t0 || t > ev.t1) return 0;
  const r = Math.max(30, Math.min(0.5 * D, rho * D));
  return Math.max(0, Math.min(1, (t - ev.t0) / r, (ev.t1 - t) / r));
}

function pickLinks(e: LiveEngine, rng: Rng, highway: string, n: number): number[] {
  const W = e.world;
  let cand = W.links.filter((l) => l.len >= 60 && (highway === "any" || l.highway === highway)).map((l) => l.idx);
  if (!cand.length) cand = W.links.filter((l) => l.len >= 40).map((l) => l.idx);
  const out: number[] = [];
  const used = new Set<number>();
  for (let k = 0; k < n && cand.length; k++) {
    const i = rng.int(cand.length);
    const li = cand[i]!;
    cand.splice(i, 1);
    if (used.has(li)) continue;
    used.add(li);
    const rv = W.links[li]!.rev;
    if (rv >= 0) used.add(rv);
    out.push(li);
  }
  return out;
}

const withRev = (e: LiveEngine, links: number[]): number[] => {
  const s = new Set<number>();
  for (const l of links) {
    s.add(l);
    const r = e.world.links[l]!.rev;
    if (r >= 0) s.add(r);
  }
  return [...s];
};

const HIGHWAYS = [
  { value: "any", label: "Bất kỳ" },
  { value: "primary", label: "Trục chính" },
  { value: "secondary", label: "Đường phụ" },
  { value: "tertiary", label: "Đường nhánh" },
  { value: "residential", label: "Đường khu dân cư" },
];

function cityCentre(e: LiveEngine): { x: number; y: number } {
  let x = 0;
  let y = 0;
  const n = Math.max(1, e.world.buildings.length);
  for (const b of e.world.buildings) {
    x += b.cx;
    y += b.cy;
  }
  return { x: x / n, y: y / n };
}

/* ------------------------------------------------------------------------------------------------------------------------ weather */

registerEvent({
  type: "rain", title: "Mưa", icon: "rain", category: "weather", defaultDurationS: 3600,
  blurb: "Mưa với tổng lượng cho trước trong khoảng thời gian (đỉnh ≈ tổng/(thời lượng×0,8), tối đa 250 mm/h).",
  fields: [{ key: "totalMm", label: "Tổng lượng mưa", min: 5, max: 600, step: 5, def: 100, unit: "mm" }],
  normalize: (r) => rename(r, { total_mm: "totalMm" }),
  apply(c, ev, _s, k) {
    const D = ev.t1 - ev.t0;
    const ramp = Math.max(30, Math.min(0.5 * D, 0.2 * D));
    const peak = Math.min(250, (P(ev, "totalMm") * 3600) / Math.max(60, D - ramp));
    k.rain += peak * edge(c.t, ev);
  },
});

registerEvent({
  type: "wind", title: "Gió mạnh / bão", icon: "wind", category: "weather", defaultDurationS: 3600,
  blurb: "Gió trung bình 10 m (kèm giật OU) tăng tới tốc độ cho trước; hướng tùy chọn.",
  fields: [
    { key: "speedMps", label: "Gió trung bình", min: 4, max: 70, step: 1, def: 25, unit: "m/s" },
    { key: "dirDeg", label: "Hướng gió thổi tới (-1 = giữ)", min: -1, max: 359, step: 1, def: -1, unit: "°" },
  ],
  normalize: (r) => rename(r, { speed_mps: "speedMps" }),
  apply(c, ev, _s, k) {
    const a = edge(c.t, ev);
    k.wind = Math.max(k.wind, 2 + (P(ev, "speedMps") - 2) * a);
    if (P(ev, "dirDeg") >= 0 && a > 0) k.windDir = (P(ev, "dirDeg") * Math.PI) / 180;
  },
});

registerEvent({
  type: "fog", title: "Sương mù", icon: "fog", category: "weather", defaultDurationS: 3600,
  blurb: "Sương mù dày làm giảm tầm nhìn (giảm tốc độ xe, sương che bầu trời).",
  fields: [{ key: "density", label: "Mật độ sương", min: 0.1, max: 1, step: 0.05, def: 0.8 }],
  apply(c, ev, _s, k) {
    k.fog = Math.max(k.fog, P(ev, "density") * edge(c.t, ev, 0.1));
  },
});

registerEvent({
  type: "heat", title: "Nắng nóng", icon: "heat", category: "weather", defaultDurationS: 5400,
  blurb: "Dị thường nhiệt độ: người dân giảm đi ra ngoài (−3 %/°C, tối đa −30 %).",
  fields: [{ key: "anomalyC", label: "Nhiệt độ cao hơn bình thường", min: 1, max: 12, step: 0.5, def: 6, unit: "°C" }],
  apply(c, ev, _s, k) {
    const a = edge(c.t, ev, 0.25);
    k.heat += P(ev, "anomalyC") * a;
    k.demandMult *= 1 - Math.min(0.3, 0.03 * P(ev, "anomalyC")) * a;
  },
});

/* ------------------------------------------------------------------------------------------------------------------------ water */

registerEvent({
  type: "river_overflow", title: "Lũ sông tràn bờ", icon: "flood", category: "water", defaultDurationS: 4000,
  blurb: "Lưu lượng nước tràn qua bờ sông (m³/s) tăng dần rồi rút dần; nước lan vào đô thị theo địa hình.",
  fields: [
    { key: "qM3s", label: "Lưu lượng tràn bờ đỉnh", min: 5, max: 800, step: 5, def: 80, unit: "m³/s" },
    { key: "rampS", label: "Thời gian tăng / rút", min: 60, max: 3600, step: 60, def: 900, unit: "s" },
  ],
  normalize: (r) => rename(r, { q_m3_s: "qM3s", ramp_s: "rampS" }),
  tailS: (ev) => P(ev, "rampS"),
  apply(c, ev, _s, k) {
    const ramp = Math.max(30, P(ev, "rampS"));
    const up = Math.min(1, Math.max(0, (c.t - ev.t0) / ramp));
    const down = Math.min(1, Math.max(0, (ev.t1 + ramp - c.t) / ramp));
    k.overflowQ += P(ev, "qM3s") * up * down;
  },
});

/* ------------------------------------------------------------------------------------------------------------------------ infrastructure */

registerEvent<{ nodes: number[]; metroCut: boolean }>({
  type: "blackout", title: "Mất điện", icon: "power", category: "infrastructure", defaultDurationS: 3000,
  blurb: "Đèn tín hiệu tắt (ngã tư theo luật nhường), đèn đường tắt, bơm thoát nước dừng, tàu metro dừng sau thời gian UPS.",
  fields: [
    { key: "fraction", label: "Tỉ lệ khu vực mất điện", min: 0.05, max: 1, step: 0.05, def: 1 },
    { key: "upsS", label: "Thời gian UPS của metro", min: 0, max: 3600, step: 30, def: 300, unit: "s" },
    { key: "signals", label: "Đèn tín hiệu tắt (0/1)", min: 0, max: 1, step: 1, def: 1 },
    { key: "pumps", label: "Bơm thoát nước dừng (0/1)", min: 0, max: 1, step: 1, def: 1 },
    { key: "metro", label: "Metro dừng (0/1)", min: 0, max: 1, step: 1, def: 1 },
  ],
  normalize: (r) => {
    const o = rename(r, { t_ups_s: "upsS" });
    for (const k of ["signals", "pumps", "metro"]) if (k in o) o[k] = bool01(o[k]);
    return o;
  },
  start(c, ev) {
    const sig = c.e.world.nodes.filter((n) => n.control === "signal").map((n) => n.idx);
    for (let i = sig.length - 1; i > 0; i--) {
      const j = c.rng.int(i + 1);
      [sig[i], sig[j]] = [sig[j]!, sig[i]!];
    }
    const nodes = sig.slice(0, Math.round(P(ev, "fraction") * sig.length));
    c.log(`mất điện: ${nodes.length}/${sig.length} ngã tư tín hiệu`);
    return { nodes, metroCut: false };
  },
  apply(c, ev, s, k) {
    k.power = Math.min(k.power, 1 - P(ev, "fraction"));
    if (P(ev, "signals") >= 0.5) for (const n of s.nodes) k.dark[n] = 1;
    if (P(ev, "pumps") >= 0.5) k.pumpsOn = false;
    if (P(ev, "metro") >= 0.5 && c.t - ev.t0 >= P(ev, "upsS")) {
      if (!s.metroCut) {
        s.metroCut = true;
        c.log("metro hết UPS: tàu dừng");
      }
      k.metro.fill(2);
    }
  },
});

registerEvent<{ links: number[] }>({
  type: "closure", title: "Đóng / hạn chế đường", icon: "road", category: "infrastructure", defaultDurationS: 1800,
  blurb: "Đóng hoàn toàn (hệ số 0) hoặc giảm năng lực (tốc độ × hệ số) một số đoạn đường cả hai chiều.",
  fields: [
    { key: "n", label: "Số đoạn đường", min: 1, max: 20, step: 1, def: 1 },
    { key: "capacityFactor", label: "Hệ số năng lực còn lại (0 = đóng)", min: 0, max: 1, step: 0.05, def: 0 },
  ],
  selects: [{ key: "highway", label: "Loại đường", options: HIGHWAYS, def: "primary" }],
  normalize: (r) => {
    const o = rename(r, { capacity_factor: "capacityFactor" });
    if (Array.isArray(o.highway)) o.highway = o.highway[0];
    return o;
  },
  start(c, ev) {
    const links = withRev(c.e, pickLinks(c.e, c.rng, S(ev, "highway"), Math.round(P(ev, "n"))));
    c.log(`đóng/hạn chế ${links.length} chiều đường: ${links.slice(0, 4).map((l) => c.e.world.links[l]!.name).join("; ")}`);
    return { links };
  },
  apply(_c, ev, s, k) {
    const f = P(ev, "capacityFactor");
    for (const l of s.links) {
      if (f < 0.01) k.closed[l] = 1;
      else k.cap[l] = Math.min(k.cap[l]!, f);
    }
  },
});

registerEvent<{ lines: number[]; stations: number[] }>({
  type: "metro", title: "Sự cố metro", icon: "metro", category: "infrastructure", defaultDurationS: 1500,
  blurb: "Tuyến metro dừng hẳn hoặc chạy giảm tốc (nửa tốc độ, dừng ga gấp đôi); có thể đóng thêm một số ga.",
  fields: [
    { key: "line", label: "Tuyến (-1 = tất cả)", min: -1, max: 9, step: 1, def: -1 },
    { key: "stationsClosed", label: "Số ga đóng thêm", min: 0, max: 8, step: 1, def: 0 },
  ],
  selects: [{ key: "status", label: "Trạng thái tuyến", options: [{ value: "suspended", label: "Dừng hẳn" }, { value: "reduced", label: "Giảm tốc" }], def: "suspended" }],
  normalize: (r) => {
    const o = { ...r };
    if (o.line === "*") o.line = -1;
    if (o.status === "closed") o.status = "suspended";
    delete o.eta;
    delete o.blocked;
    return o;
  },
  start(c, ev) {
    const n = c.e.world.metro.length;
    const li = Math.round(P(ev, "line"));
    const lines = li < 0 || li >= n ? c.e.world.metro.map((_, i) => i) : [li];
    const stations: number[] = [];
    let want = Math.round(P(ev, "stationsClosed"));
    const pool: number[] = [];
    for (const l of lines) c.e.world.metro[l]!.stations.forEach((_, si) => pool.push(l * 1000 + si));
    while (want-- > 0 && pool.length) stations.push(pool.splice(c.rng.int(pool.length), 1)[0]!);
    return { lines, stations };
  },
  apply(_c, ev, s, k) {
    const code = S(ev, "status") === "suspended" ? 2 : 1;
    for (const l of s.lines) k.metro[l] = Math.max(k.metro[l]!, code);
    for (const st of s.stations) k.stationHeld.add(st);
  },
});

/* ------------------------------------------------------------------------------------------------------------------------ hazards */

registerEvent<{ link: number; obstacles: Vehicle[] }>({
  type: "accident", title: "Tai nạn giao thông", icon: "accident", category: "hazard", defaultDurationS: 1800,
  blurb: "Hai phương tiện chắn ngang một đoạn đường (vật cản vật lý), năng lực đoạn đó giảm; hết sự kiện thì dọn hiện trường.",
  fields: [{ key: "capacityFactor", label: "Hệ số tốc độ đoạn lân cận", min: 0.2, max: 1, step: 0.05, def: 0.6 }],
  selects: [{ key: "highway", label: "Loại đường", options: HIGHWAYS, def: "primary" }],
  start(c, ev) {
    const li = pickLinks(c.e, c.rng, S(ev, "highway"), 1)[0]!;
    const l = c.e.world.links[li]!;
    const obstacles: Vehicle[] = [];
    const w = Math.min(l.width * 0.75, 4.2);
    obstacles.push(c.e.traffic.addObstacle(li, l.len * 0.5, w / 2 + 0.3, 4.5, w, "accident", c.e.t));
    obstacles.push(c.e.traffic.addObstacle(li, Math.min(l.len - 4, l.len * 0.5 + 6), l.width - w / 2 - 0.3, 4.5, Math.min(w, l.width - w), "accident", c.e.t));
    c.log(`tai nạn trên ${l.name || l.id}`);
    return { link: li, obstacles };
  },
  apply(_c, ev, s, k) {
    k.cap[s.link] = Math.min(k.cap[s.link]!, P(ev, "capacityFactor"));
  },
  end(c, _ev, s) {
    for (const o of s.obstacles) c.e.traffic.removeVehicle(o);
    c.log("đã dọn hiện trường tai nạn");
  },
});

registerEvent({
  type: "trees", title: "Cây đổ", icon: "tree", category: "hazard", defaultDurationS: 3000,
  blurb: "Một tỉ lệ cây bị đổ cưỡng bức rải đều theo thời gian (chắn đường nếu đổ về phía lòng đường), ngoài cây đổ do gió.",
  fields: [{ key: "prob", label: "Tỉ lệ cây đổ", min: 0.005, max: 0.5, step: 0.005, def: 0.04 }],
  apply(c, ev, _s, _k, dt) {
    const veg = c.e.environment.vegetation;
    const n = veg.trees.length;
    if (!n) return;
    const exp = (P(ev, "prob") * n * dt) / Math.max(1, ev.t1 - ev.t0);
    let m = Math.floor(exp) + (c.rng.next() < exp - Math.floor(exp) ? 1 : 0);
    for (let tries = 0; m > 0 && tries < 20; tries++) {
      const tr = veg.trees[c.rng.int(n)]!;
      if (veg.fell(tr, c.e.t)) m--;
    }
  },
});

registerEvent<{ idx: number; x: number; y: number; links: number[]; neigh: number[] }>({
  type: "fire", title: "Hỏa hoạn", icon: "fire", category: "hazard", defaultDurationS: 2400,
  blurb: "Một tòa nhà cháy: kính vỡ, mất mái, cháy lâu có thể sập một phần; đóng đường quanh hiện trường, người dân tránh khu vực; lan sang nhà lân cận.",
  fields: [
    { key: "radiusM", label: "Bán kính phong tỏa", min: 40, max: 400, step: 10, def: 120, unit: "m" },
    { key: "intensity", label: "Cường độ cháy", min: 0.2, max: 1, step: 0.05, def: 0.8 },
    { key: "spread", label: "Mức lan sang nhà bên", min: 0, max: 1, step: 0.05, def: 0.3 },
  ],
  selects: [{ key: "kind", label: "Loại nhà", options: [{ value: "any", label: "Bất kỳ" }, { value: "commercial", label: "Thương mại" }, { value: "residential", label: "Nhà ở" }, { value: "apartments", label: "Chung cư" }, { value: "office", label: "Văn phòng" }], def: "any" }],
  start(c, ev) {
    const W = c.e.world;
    const kind = S(ev, "kind");
    let cand = W.buildings.filter((b) => kind === "any" || b.kind === kind);
    if (!cand.length) cand = W.buildings;
    const b = cand[c.rng.int(cand.length)]!;
    const R = P(ev, "radiusM");
    const links = withRev(c.e, W.links.filter((l) => Math.hypot(l.mx - b.cx, l.my - b.cy) < R).map((l) => l.idx));
    const neigh = W.buildings.filter((o) => o.idx !== b.idx && Math.hypot(o.cx - b.cx, o.cy - b.cy) < Math.min(R, 60)).map((o) => o.idx);
    c.log(`cháy ${b.name || "tòa nhà #" + b.idx} (${b.kind}); phong tỏa ${links.length} chiều đường, ${neigh.length} nhà lân cận có nguy cơ`);
    return { idx: b.idx, x: b.cx, y: b.cy, links, neigh };
  },
  apply(c, ev, s, k, dt) {
    const a = edge(c.t, ev, 0.1);
    const I = P(ev, "intensity") * a;
    c.e.environment.structures.burn(s.idx, dt, I);
    const sp = P(ev, "spread") * I;
    if (sp > 0.02) for (const o of s.neigh) c.e.environment.structures.burn(o, dt, sp * 0.6);
    for (const l of s.links) k.closed[l] = 1;
    k.attractors.push({ x: s.x, y: s.y, r: P(ev, "radiusM") + 80, weight: 0.05 });
  },
});

/* ------------------------------------------------------------------------------------------------------------------------ social */

interface SurgeState {
  x: number;
  y: number;
}

function surgeApply(c: { t: number }, ev: ScenarioEvent, s: SurgeState | null, k: Contribution): void {
  const a = edge(c.t, ev, 0.25);
  const f = P(ev, "factor");
  if (s) k.attractors.push({ x: s.x, y: s.y, r: P(ev, "radiusM"), weight: 1 + (f - 1) * a });
  k.demandMult *= Math.min(2, 1 + 0.2 * (f - 1) * a);
  k.metroUtil += Math.log(Math.max(0.1, P(ev, "metroFactor"))) * a;
}

registerEvent<SurgeState | null>({
  type: "surge", title: "Nhu cầu tăng đột biến", icon: "crowd", category: "social", defaultDurationS: 1800,
  blurb: "Nhu cầu đi tới một khu vực (trung tâm hoặc một tòa nhà ngẫu nhiên) tăng theo hệ số; lượng khách metro tăng theo hệ số riêng.",
  fields: [
    { key: "factor", label: "Hệ số sức hút điểm đến", min: 0.3, max: 10, step: 0.1, def: 3 },
    { key: "metroFactor", label: "Hệ số khách metro", min: 0.3, max: 5, step: 0.1, def: 1.5 },
    { key: "radiusM", label: "Bán kính khu vực", min: 100, max: 4000, step: 50, def: 900, unit: "m" },
  ],
  selects: [{ key: "target", label: "Khu vực", options: [{ value: "centre", label: "Trung tâm" }, { value: "building", label: "Một tòa nhà ngẫu nhiên" }, { value: "all", label: "Toàn thành phố" }], def: "centre" }],
  normalize: (r) => {
    const o = rename(r, { metro_factor: "metroFactor" });
    if (o.target === "centre" || o.target === "building" || o.target === "all") return o;
    delete o.target;
    return o;
  },
  start(c, ev) {
    const t = S(ev, "target");
    if (t === "all") return null;
    if (t === "building") {
      const b = c.e.world.buildings[c.rng.int(c.e.world.buildings.length)]!;
      return { x: b.cx, y: b.cy };
    }
    return cityCentre(c.e);
  },
  apply(c, ev, s, k) {
    surgeApply(c, ev, s, k);
  },
});

registerEvent<SurgeState>({
  type: "crowd", title: "Đám đông tụ tập", icon: "crowd", category: "social", defaultDurationS: 1800,
  blurb: "Một sự kiện nhỏ tại một tòa nhà ngẫu nhiên: sức hút rất mạnh trong bán kính ngắn.",
  fields: [
    { key: "factor", label: "Hệ số sức hút", min: 1, max: 20, step: 0.5, def: 8 },
    { key: "metroFactor", label: "Hệ số khách metro", min: 0.3, max: 5, step: 0.1, def: 1.3 },
    { key: "radiusM", label: "Bán kính", min: 50, max: 600, step: 10, def: 160, unit: "m" },
  ],
  start(c) {
    const b = c.e.world.buildings[c.rng.int(c.e.world.buildings.length)]!;
    c.log(`đám đông tại ${b.name || "tòa nhà #" + b.idx}`);
    return { x: b.cx, y: b.cy };
  },
  apply(c, ev, s, k) {
    surgeApply(c, ev, s, k);
  },
});

registerEvent({
  type: "ped", title: "Mức hoạt động của người dân", icon: "walk", category: "social", defaultDurationS: 3600,
  blurb: "Hệ số nhân tần suất ra đường của người dân (0 = ở trong nhà, 1 = bình thường, >1 = đông hơn).",
  fields: [{ key: "activity", label: "Mức hoạt động", min: 0, max: 1.5, step: 0.05, def: 0.5 }],
  apply(c, ev, _s, k) {
    k.demandMult *= 1 + (P(ev, "activity") - 1) * edge(c.t, ev, 0.1);
  },
});
