/**
 * Earthquake: ground shaking, building damage from published fragility curves, masonry on the streets, fires, power loss, the metro
 * stopping, and people coming out of their houses.  The ground-motion and fragility models are cited in physics/seismic.ts; everything
 * about behaviour, fires, power and street debris is an assumption.  A what-if scenario, not a forecast or a risk assessment.
 */
import type { LiveEngine } from "../engine";
import { classify, damageState, eventPgaG, exceedance, FRAGILITY, mmiFromPga, spectrumShapeFactor, type SiteClass } from "../physics/seismic";
import type { Rng } from "../rng";
import type { Vehicle } from "../traffic";
import { project, type Door, type WLink } from "../world";
import { registerEvent } from "./registry";
import type { ScenarioEvent } from "./types";

const P = (ev: ScenarioEvent, k: string): number => Number(ev.p[k]);

/** buildings that shed masonry onto the street beyond the collapsed ones (assumption), and the most street obstacles kept */
const FACADE_FALL = 0.15;
const MAX_OBSTACLES = 800;

interface Hit {
  i: number;
  ds: 1 | 2 | 3 | 4;
  collapsed: boolean;
  /** seconds after the onset at which the damage appears */
  at: number;
}

interface Aftershock {
  at: number;
  mw: number;
  pga: number;
  dur: number;
  logged: boolean;
}

export interface QuakeState {
  pga: number;
  ds: Uint8Array;
  hits: Hit[];
  next: number;
  fires: { i: number; at: number; lit: boolean }[];
  closed: number[];
  dark: number[];
  obstacles: Vehicle[];
  aftershocks: Aftershock[];
  evacuated: boolean;
  /** expected number of buildings at least extensively damaged / collapsed (before drawing) */
  expected: { heavy: number; collapsed: number };
}

const ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"];
export function intensityText(pga: number): string {
  const m = mmiFromPga(pga);
  return m >= 5 ? `cường độ khoảng cấp ${ROMAN[Math.round(m) - 1]} (MMI)` : "rung nhẹ (dưới cấp V MMI)";
}

/** Open places on land: points at least `clear` m from every building corner, spread at least `spacing` m apart. */
export function openSpaces(e: LiveEngine, clear = 25, spacing = 150): Door[] {
  const cell = 40;
  const corners = new Map<string, [number, number][]>();
  for (const b of e.world.buildings) {
    for (const p of b.poly) {
      const key = `${Math.floor(p[0] / cell)},${Math.floor(p[1] / cell)}`;
      const list = corners.get(key);
      if (list) list.push(p);
      else corners.set(key, [p]);
    }
  }
  const { grid, water } = e.environment.terrain;
  const found: { x: number; y: number; d: number }[] = [];
  for (let x = grid.x0 + cell; x < grid.x0 + grid.nx * grid.dx; x += cell) {
    for (let y = grid.y0 + cell; y < grid.y0 + grid.ny * grid.dx; y += cell) {
      const c = grid.cellOf(x, y);
      if (c < 0 || water[c] !== 0) continue;
      let d = 60;
      const i = Math.floor(x / cell);
      const j = Math.floor(y / cell);
      for (let a = i - 2; a <= i + 2; a++) for (let b = j - 2; b <= j + 2; b++) for (const p of corners.get(`${a},${b}`) ?? []) d = Math.min(d, Math.hypot(p[0] - x, p[1] - y));
      if (d >= clear) found.push({ x, y, d });
    }
  }
  found.sort((a, b) => b.d - a.d);
  const picked: { x: number; y: number }[] = [];
  for (const q of found) {
    if (picked.length >= 80) break;
    if (picked.every((o) => Math.hypot(o.x - q.x, o.y - q.y) >= spacing)) picked.push(q);
  }
  return picked.map((q) => e.world.makeDoor(q.x, q.y));
}

/** Masonry from building `i` on the nearest lane beside it (null when the building does not front a street). */
function debrisOnStreet(e: LiveEngine, i: number, collapsed: boolean): Vehicle | null {
  const W = e.world;
  let best: { l: WLink; s: number; dist: number; right: boolean } | null = null;
  for (const p of W.buildings[i]!.poly) {
    for (const li of W.linksNear(p[0], p[1], 1)) {
      const l = W.links[li]!;
      const q = project(l.poly, p[0], p[1]);
      const right = q.signed > 0;
      if (!right && l.rev >= 0) continue; // the other direction of a two-way street is the near one
      if (q.dist < (best?.dist ?? Infinity)) best = { l, s: q.s, dist: q.dist, right };
    }
  }
  if (!best || best.dist > best.l.width + 4) return null;
  const wid = collapsed ? Math.min(4.5, best.l.width * 0.9) : Math.min(1.2, best.l.width * 0.4);
  const lat = best.right ? best.l.width - wid / 2 : wid / 2;
  return e.traffic.addObstacle(best.l.idx, Math.max(1, Math.min(best.l.len - 1, best.s)), lat, collapsed ? 7 : 3, wid, "debris", e.t);
}

/** Strength of the motion `u` seconds into a shaking phase of length `d`: fast rise, plateau, decay. */
function envelope(u: number, d: number): number {
  if (u < 0 || u > d) return 0;
  if (u < 0.15 * d) return 0.3 + (0.7 * u) / (0.15 * d);
  return u > 0.6 * d ? Math.max(0.1, (d - u) / (0.4 * d)) : 1;
}

/** Share of the people of a building who go outside, by its damage state (assumption). */
function leaveShare(ds: number, pga: number): number {
  if (pga < 0.02) return ds > 0 ? 0.3 : 0.05;
  return [pga < 0.05 ? 0.2 : 0.45, 0.7, 0.9, 1, 1][ds]!;
}

function shuffle<T>(a: T[], r: Rng): T[] {
  for (let i = a.length - 1; i > 0; i--) {
    const j = r.int(i + 1);
    [a[i], a[j]] = [a[j]!, a[i]!];
  }
  return a;
}

registerEvent<QuakeState>({
  type: "quake", title: "Động đất", icon: "quake", category: "hazard", defaultDurationS: 3600,
  blurb: "Rung chấn theo công thức công bố (Akkar & Bommer 2010), nhà hư hại theo đường cong HAZUS (phân loại nhà là giả định); gạch đá chắn đường, cháy, mất điện, metro dừng, người ra ngoài. Kịch bản giả định, không phải dự báo hay đánh giá rủi ro.",
  fields: [
    { key: "magnitude", label: "Độ lớn (Mw)", min: 4, max: 7, step: 0.1, def: 5.5, help: "công thức được lập cho Mw 5–7,6" },
    { key: "distanceKm", label: "Khoảng cách tới đứt gãy", min: 1, max: 100, step: 1, def: 10, unit: "km" },
    { key: "epsilon", label: "Trận mạnh hơn trung bình (độ lệch chuẩn)", min: -2, max: 2, step: 0.5, def: 0 },
    { key: "shakeS", label: "Thời gian rung mạnh", min: 5, max: 60, step: 5, def: 20, unit: "s" },
    { key: "masonry", label: "Tỉ lệ nhà thấp xây gạch không khung (giả định)", min: 0, max: 1, step: 0.05, def: 0.6 },
    { key: "aftershocks", label: "Số dư chấn", min: 0, max: 6, step: 1, def: 2 },
    { key: "fires", label: "Số đám cháy phát sinh", min: 0, max: 6, step: 1, def: 1 },
    { key: "powerLoss", label: "Tỉ lệ ngã tư mất đèn", min: 0, max: 1, step: 0.1, def: 0.5 },
  ],
  selects: [{ key: "site", label: "Nền đất", options: [{ value: "soft", label: "Đất yếu (phần lớn trung tâm Hà Nội)" }, { value: "stiff", label: "Đất cứng" }, { value: "rock", label: "Đá" }], def: "soft" }],

  start(c, ev) {
    const e = c.e;
    const mw = P(ev, "magnitude");
    const rjb = P(ev, "distanceKm");
    const site = String(ev.p.site) as SiteClass;
    const pga = eventPgaG(mw, rjb, site, P(ev, "epsilon"));
    const shakeS = P(ev, "shakeS");
    const draw = c.rng.fork("buildings");
    const ds = new Uint8Array(e.world.buildings.length);
    const hits: Hit[] = [];
    const expected = { heavy: 0, collapsed: 0 };
    const shape = spectrumShapeFactor(mw, rjb);
    e.world.buildings.forEach((b, i) => {
      const r = draw.fork(i);
      const cls = classify(b.floors, r.next(), P(ev, "masonry"));
      const p = exceedance(pga, cls, shape);
      expected.heavy += p[2];
      expected.collapsed += p[3] * FRAGILITY[cls].collapse;
      const state = damageState(p, r.next());
      const falls = r.next() < FRAGILITY[cls].collapse;
      ds[i] = state;
      if (state) hits.push({ i, ds: state, collapsed: state === 4 && falls, at: r.range(0.05, 0.75) * shakeS });
    });
    hits.sort((a, b) => a.at - b.at);

    const fireRng = c.rng.fork("fires");
    const burnable = shuffle(hits.filter((h) => h.ds >= 2).map((h) => h.i), fireRng);
    const fires = burnable.slice(0, Math.round(P(ev, "fires"))).map((i) => ({ i, at: shakeS + fireRng.range(30, 420), lit: false }));

    const sig = shuffle(e.world.nodes.filter((n) => n.control === "signal").map((n) => n.idx), c.rng.fork("power"));
    const dark = pga >= 0.05 ? sig.slice(0, Math.round(P(ev, "powerLoss") * sig.length)) : [];

    // aftershocks: the largest about 1.2 magnitudes below the main shock (Båth), times thinning out as 1/t (Omori)
    const after = c.rng.fork("aftershocks");
    const span = Math.max(120, ev.t1 - ev.t0 - shakeS - 60);
    const aftershocks: Aftershock[] = [];
    for (let k = 0; k < Math.round(P(ev, "aftershocks")); k++) {
      const m = mw - 1.2 - (k === 0 ? 0 : after.range(0, 0.8));
      aftershocks.push({ at: shakeS + 60 * (span / 60) ** after.next(), mw: m, pga: eventPgaG(m, rjb, site, 0), dur: shakeS * 0.5, logged: false });
    }
    aftershocks.sort((a, b) => a.at - b.at);

    c.log(`động đất Mw ${mw.toFixed(1)} cách ${rjb} km: PGA ≈ ${pga.toFixed(2)} g, ${intensityText(pga)}`);
    c.log(`kỳ vọng khoảng ${Math.round(expected.heavy)} nhà hư hại nặng trở lên, ${Math.round(expected.collapsed)} nhà sập (loại nhà giả định)`);
    c.log(`ngưỡng hư hại HAZUS (lập cho trận M≈7) nhân ${shape.toFixed(2)} cho Mw ${mw.toFixed(1)} ở ${rjb} km`);
    return { pga, ds, hits, next: 0, fires, closed: [], dark, obstacles: [], aftershocks, evacuated: false, expected };
  },

  apply(c, ev, s, k, dt) {
    const e = c.e;
    const tau = c.t - ev.t0;
    const shakeS = P(ev, "shakeS");
    const structures = e.environment.structures;
    // damage appears while the ground moves
    while (s.next < s.hits.length && s.hits[s.next]!.at <= tau) {
      const h = s.hits[s.next++]!;
      structures.shake(h.i, h.ds, h.collapsed);
      if (s.obstacles.length < MAX_OBSTACLES && (h.collapsed || (h.ds >= 3 && c.rng.chance(FACADE_FALL)))) {
        const o = debrisOnStreet(e, h.i, h.collapsed);
        if (o) s.obstacles.push(o);
      }
    }
    let shake = s.pga * envelope(tau, shakeS);
    for (const a of s.aftershocks) {
      const u = tau - a.at;
      if (u < 0 || u >= a.dur) continue;
      shake = Math.max(shake, a.pga * envelope(u, a.dur));
      if (!a.logged) {
        a.logged = true;
        c.log(`dư chấn Mw ${a.mw.toFixed(1)} (PGA ≈ ${a.pga.toFixed(2)} g); mô hình không cộng dồn hư hại`);
      }
    }
    k.shake = Math.max(k.shake, shake);
    // drivers slow down and pull over while the ground moves
    if (shake > 0.02) for (let l = 0; l < k.cap.length; l++) k.cap[l] = Math.min(k.cap[l]!, 0.15);
    // trains stop for inspection (assumed trigger 0.04 g)
    if (s.pga >= 0.04) k.metro.fill(2);
    if (s.dark.length) {
      k.power = Math.min(k.power, 1 - P(ev, "powerLoss"));
      for (const n of s.dark) k.dark[n] = 1;
    }
    for (const f of s.fires) {
      if (tau < f.at) continue;
      const b = e.world.buildings[f.i]!;
      if (!f.lit) {
        f.lit = true;
        for (const l of e.world.links) if (Math.hypot(l.mx - b.cx, l.my - b.cy) < 50) s.closed.push(l.idx);
        c.log(`cháy sau động đất tại ${b.name || "tòa nhà #" + b.idx}`);
      }
      structures.burn(f.i, dt, 0.8);
      k.attractors.push({ x: b.cx, y: b.cy, r: 130, weight: 0.05 });
    }
    for (const l of s.closed) k.closed[l] = 1;
    k.demandMult *= 1 - Math.min(0.75, s.pga * 5);
    if (!s.evacuated && tau >= shakeS) {
      s.evacuated = true;
      const n = e.agents.evacuate(e.t, (b) => leaveShare(s.ds[b]!, s.pga), openSpaces(e), e.t + Math.max(0, ev.t1 - c.t), c.rng.fork("people"));
      c.log(`${n} người ra khỏi nhà, đi tới chỗ trống gần nhất hoặc đứng ngoài đường`);
      c.log(`${s.obstacles.length} chỗ gạch đá rơi xuống đường`);
    }
  },

  end(c, _ev, s) {
    for (const o of s.obstacles) c.e.traffic.removeVehicle(o);
    c.e.agents.release(c.e.t);
    c.log("đã dọn đường; nhà hư hại vẫn giữ nguyên cho tới khi khởi tạo lại thành phố");
  },
});
