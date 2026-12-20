/**
 * Scenario measurements: a time series sampled every 10 s, before / after snapshots, peaks and damage totals, plus helpers to turn them into a
 * comparison table (monitoring panel, report) and a compact text for the external AI.
 */
import type { LiveEngine } from "../engine";
import type { EnvKpi } from "../environment/environment";
import type { Kpi } from "../kpi";
import type { ScenarioDef, LogEntry } from "./scenario";
import type { ScenarioEvent } from "./types";

export interface Snap {
  env: EnvKpi;
  kpi: Kpi;
  power: number;
}

/** One sample of the monitoring time series (all plain numbers so it serialises to JSON and to the AI prompt). */
export interface SeriesPoint {
  t: number; // scenario seconds
  rain: number;
  wind: number;
  maxDepth: number;
  inundatedKm2: number;
  roadsClosed: number;
  roadsFlooded: number;
  roadsBlocked: number;
  passable: number;
  vehicles: number;
  speedRatio: number;
  queued: number;
  stalled: number;
  pedsOut: number;
  stranded: number;
  metroWaiting: number;
  damaged: number; // buildings with damage state >= 2
  collapsed: number;
  windows: number; // mean broken fraction
  roofs: number; // mean roof loss fraction
  treesFallen: number;
  lampsDown: number;
  billboardsDown: number;
  litter: number;
  mudKm2: number;
  roadDamageKm: number;
  power: number;
  signalsDark: number;
  trips: number;
}

export interface ScenarioResult {
  id: string;
  name: string;
  aborted: boolean;
  durationS: number;
  events: { type: string; label: string; t0: number; t1: number }[];
  log: LogEntry[];
  before: Snap;
  after: Snap;
  peaks: {
    rainMmH: number;
    windMps: number;
    gustPeak: number;
    maxDepth: number;
    inundatedKm2: number;
    roadsClosed: number;
    roadsFlooded: number;
    queued: number;
    stalled: number;
    stranded: number;
    pedsOut: number;
    signalsDark: number;
    minSpeedRatio: number;
    minPassable: number;
  };
  totals: { cumRainMm: number; tripsDone: number; tripsCancelled: number };
  /** time (scenario s) from which road passability stayed >= 0.98 until the end, or null */
  recoveredAtS: number | null;
  series: SeriesPoint[];
}

export function takeSample(e: LiveEngine, t: number): { point: SeriesPoint; snap: Snap } {
  const k = e.kpi();
  const env = e.environment.snapshot();
  const point: SeriesPoint = {
    t,
    rain: env.rainMmH,
    wind: env.windMps,
    maxDepth: env.flood.maxDepth,
    inundatedKm2: env.flood.inundatedKm2,
    roadsClosed: env.roads.closed,
    roadsFlooded: env.roads.flooded,
    roadsBlocked: env.roads.blockedByObstacles,
    passable: env.flood.passableFraction,
    vehicles: k.vehicles.total,
    speedRatio: k.speedRatio,
    queued: k.vehicles.queued,
    stalled: k.vehicles.stalled,
    pedsOut: k.pedsOut,
    stranded: k.stranded,
    metroWaiting: k.metro.waiting,
    damaged: env.buildings.ds[2]! + env.buildings.ds[3]! + env.buildings.ds[4]!,
    collapsed: env.buildings.collapsed,
    windows: env.buildings.windowsBroken,
    roofs: env.buildings.roofLost,
    treesFallen: env.trees.fallen,
    lampsDown: env.furniture.lampsDown,
    billboardsDown: env.furniture.billboardsDown,
    litter: env.debris.litterGround,
    mudKm2: env.surface.mudKm2,
    roadDamageKm: env.surface.damagedRoadKm,
    power: e.scn.power,
    signalsDark: k.signalsDark,
    trips: k.trips.done,
  };
  return { point, snap: { env, kpi: k, power: e.scn.power } };
}

export function buildResult(def: ScenarioDef, before: Snap, after: Snap, series: SeriesPoint[], log: LogEntry[], e: LiveEngine, t0Engine: number, aborted: boolean): ScenarioResult {
  void t0Engine;
  const mx = (f: (p: SeriesPoint) => number): number => series.reduce((m, p) => Math.max(m, f(p)), 0);
  const mn = (f: (p: SeriesPoint) => number): number => series.reduce((m, p) => Math.min(m, f(p)), Infinity);
  const w = e.environment.weather;
  let rec: number | null = null;
  for (let i = series.length - 1; i >= 0; i--) {
    if (series[i]!.passable >= 0.98) rec = series[i]!.t;
    else break;
  }
  const last = series[series.length - 1];
  const everBad = series.some((p) => p.passable < 0.98);
  return {
    id: def.id, name: def.name, aborted, durationS: last ? last.t : 0,
    events: def.events.map((ev: ScenarioEvent) => ({ type: ev.type, label: ev.label, t0: ev.t0, t1: ev.t1 })),
    log: [...log], before, after,
    peaks: {
      rainMmH: w.peakRain, windMps: mx((p) => p.wind), gustPeak: w.peakWind, maxDepth: mx((p) => p.maxDepth), inundatedKm2: mx((p) => p.inundatedKm2), roadsClosed: mx((p) => p.roadsClosed),
      roadsFlooded: mx((p) => p.roadsFlooded), queued: mx((p) => p.queued), stalled: mx((p) => p.stalled), stranded: mx((p) => p.stranded), pedsOut: mx((p) => p.pedsOut),
      signalsDark: mx((p) => p.signalsDark), minSpeedRatio: series.length ? mn((p) => p.speedRatio) : 1, minPassable: series.length ? mn((p) => p.passable) : 1,
    },
    totals: { cumRainMm: after.env.cumRainMm - before.env.cumRainMm, tripsDone: after.kpi.trips.done - before.kpi.trips.done, tripsCancelled: after.kpi.trips.cancelled - before.kpi.trips.cancelled },
    recoveredAtS: everBad ? rec : 0,
    series: series.slice(),
  };
}

export interface CompareRow {
  group: string;
  label: string;
  before: number;
  after: number;
  unit: string;
  /** "worse" when `after` is higher is bad ("up"), or lower is bad ("down"); used to colour the cell */
  bad: "up" | "down" | "none";
  digits: number;
}

/** Before / after table of the city (the "what changed" panel). */
export function buildComparison(b: Snap, a: Snap): CompareRow[] {
  const R = (group: string, label: string, bf: number, af: number, unit: string, bad: CompareRow["bad"], digits = 0): CompareRow => ({ group, label, before: bf, after: af, unit, bad, digits });
  const dsBad = (s: Snap): number => s.env.buildings.ds[2]! + s.env.buildings.ds[3]! + s.env.buildings.ds[4]!;
  return [
    R("Công trình", "Nhà hư hại từ mức vừa (DS≥2)", dsBad(b), dsBad(a), "nhà", "up"),
    R("Công trình", "Nhà sập một phần", b.env.buildings.collapsed, a.env.buildings.collapsed, "nhà", "up"),
    R("Công trình", "Kính vỡ trung bình", b.env.buildings.windowsBroken * 100, a.env.buildings.windowsBroken * 100, "%", "up", 1),
    R("Công trình", "Mái bị bay trung bình", b.env.buildings.roofLost * 100, a.env.buildings.roofLost * 100, "%", "up", 1),
    R("Công trình", "Nhà bị ngập tầng trệt", b.env.buildings.floodedFloors, a.env.buildings.floodedFloors, "nhà", "up"),
    R("Cây & vật thể", "Cây đổ chắn đường", b.env.trees.fallen, a.env.trees.fallen, "cây", "up"),
    R("Cây & vật thể", "Cây đã được dọn", b.env.trees.cleared, a.env.trees.cleared, "cây", "none"),
    R("Cây & vật thể", "Cột đèn đổ", b.env.furniture.lampsDown, a.env.furniture.lampsDown, "cột", "up"),
    R("Cây & vật thể", "Biển quảng cáo rơi", b.env.furniture.billboardsDown, a.env.furniture.billboardsDown, "biển", "up"),
    R("Cây & vật thể", "Rác / mảnh vỡ trên mặt đất", b.env.debris.ground, a.env.debris.ground, "vật", "up"),
    R("Nước & mặt đất", "Diện tích ngập", b.env.flood.inundatedKm2, a.env.flood.inundatedKm2, "km²", "up", 3),
    R("Nước & mặt đất", "Độ sâu ngập lớn nhất", b.env.flood.maxDepth, a.env.flood.maxDepth, "m", "up", 2),
    R("Nước & mặt đất", "Diện tích bùn phủ", b.env.surface.mudKm2, a.env.surface.mudKm2, "km²", "up", 3),
    R("Nước & mặt đất", "Mặt đường hư hỏng", b.env.surface.damagedRoadKm, a.env.surface.damagedRoadKm, "km", "up", 2),
    R("Giao thông", "Đoạn đường đóng", b.env.roads.closed, a.env.roads.closed, "đoạn", "up"),
    R("Giao thông", "Đoạn đường ngập > 0,3 m", b.env.roads.flooded, a.env.roads.flooded, "đoạn", "up"),
    R("Giao thông", "Đoạn đường bị vật cản chặn", b.env.roads.blockedByObstacles, a.env.roads.blockedByObstacles, "đoạn", "up"),
    R("Giao thông", "Đèn tín hiệu tắt", b.kpi.signalsDark, a.kpi.signalsDark, "ngã tư", "up"),
    R("Giao thông", "Tốc độ dòng xe / tốc độ tự do", b.kpi.speedRatio * 100, a.kpi.speedRatio * 100, "%", "down"),
    R("Con người", "Người đang ở ngoài trời", b.kpi.pedsOut, a.kpi.pedsOut, "người", "none"),
    R("Con người", "Người mắc kẹt", b.kpi.stranded, a.kpi.stranded, "người", "up"),
    R("Con người", "Chuyến đi hoàn thành (tích lũy)", b.kpi.trips.done, a.kpi.trips.done, "chuyến", "none"),
  ];
}

/** Short Vietnamese summary lines of a result (used by the report and as input of the end-of-run AI call). */
export function summarize(r: ScenarioResult): string[] {
  const p = r.peaks;
  const out: string[] = [];
  out.push(`Kịch bản "${r.name}" chạy ${Math.round(r.durationS / 60)} phút${r.aborted ? " (bị dừng sớm)" : ""}, ${r.events.length} sự kiện.`);
  if (p.rainMmH > 1) out.push(`Mưa đỉnh ${p.rainMmH.toFixed(0)} mm/h, tổng ${r.totals.cumRainMm.toFixed(0)} mm.`);
  if (p.gustPeak > 12) out.push(`Gió giật đỉnh ${p.gustPeak.toFixed(0)} m/s.`);
  if (p.maxDepth > 0.05) out.push(`Ngập sâu nhất ${p.maxDepth.toFixed(2)} m, diện tích ngập lớn nhất ${p.inundatedKm2.toFixed(2)} km², tối đa ${p.roadsFlooded} đoạn đường ngập > 0,3 m.`);
  const a = r.after.env;
  const dmg = a.buildings.ds[2]! + a.buildings.ds[3]! + a.buildings.ds[4]!;
  if (dmg > 0) out.push(`${dmg} nhà hư hại từ mức vừa, ${a.buildings.collapsed} nhà sập một phần.`);
  if (a.trees.fallen + a.trees.cleared > 0) out.push(`${a.trees.fallen + a.trees.cleared} cây đổ (${a.trees.cleared} đã dọn).`);
  if (p.roadsClosed > 0) out.push(`Tối đa ${p.roadsClosed} đoạn đường bị đóng.`);
  if (p.signalsDark > 0) out.push(`Tối đa ${p.signalsDark} ngã tư mất đèn tín hiệu.`);
  out.push(`Tốc độ dòng xe thấp nhất ${(p.minSpeedRatio * 100).toFixed(0)} % tốc độ tự do; hàng đợi tối đa ${p.queued} xe, kẹt cứng tối đa ${p.stalled} xe; người mắc kẹt tối đa ${p.stranded}.`);
  out.push(r.recoveredAtS === null ? "Đường chưa thông trở lại bình thường khi kết thúc." : r.recoveredAtS === 0 ? "Mạng đường luôn thông." : `Mạng đường thông trở lại (≥ 98 %) từ phút ${(r.recoveredAtS / 60).toFixed(0)}.`);
  return out;
}

/** Coarse series for the AI end-of-run prompt: [t_min, speedRatio, queued, stalled, maxDepth_m, pedsOut], at most `n` rows. */
export function aiSeries(r: ScenarioResult, n = 24): number[][] {
  const s = r.series;
  if (!s.length) return [];
  const step = Math.max(1, Math.ceil(s.length / n));
  const rows: number[][] = [];
  for (let i = 0; i < s.length; i += step) {
    const p = s[i]!;
    rows.push([Math.round(p.t / 6) / 10, Math.round(p.speedRatio * 1000) / 1000, p.queued, p.stalled, Math.round(p.maxDepth * 100) / 100, p.pedsOut]);
  }
  return rows;
}
