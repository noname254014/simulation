/**
 * Event registry and validation of untrusted event records (presets, files, the scenario builder form and the external AI all go through
 * `parseEvent`): known type, numeric fields clamped to the plugin schema, unknown keys dropped, selects restricted to their options, times
 * finite and ordered.  Nothing outside the schema reaches the simulation.
 */
import type { AnyPlugin, EventPlugin, ParamValue, ScenarioEvent } from "./types";

const plugins = new Map<string, AnyPlugin>();

export function registerEvent<S>(p: EventPlugin<S>): void {
  if (plugins.has(p.type)) throw new Error(`event type already registered: ${p.type}`);
  plugins.set(p.type, {
    type: p.type, title: p.title, icon: p.icon, category: p.category, blurb: p.blurb, fields: p.fields, selects: p.selects ?? [], defaultDurationS: p.defaultDurationS,
    tailS: (ev) => (p.tailS ? p.tailS(ev) : 0),
    normalize: (raw) => (p.normalize ? p.normalize(raw) : raw),
    start: (c, ev) => (p.start ? p.start(c, ev) : undefined),
    apply: (c, ev, s, k, dt) => p.apply(c, ev, s as S, k, dt),
    end: (c, ev, s) => p.end?.(c, ev, s as S),
  });
}

export function getPlugin(type: string): AnyPlugin | undefined {
  return plugins.get(type);
}

export function listPlugins(): AnyPlugin[] {
  return [...plugins.values()];
}

export const MAX_SCENARIO_S = 6 * 3600;
export const MAX_EVENTS_PER_SCENARIO = 60;

export type ParseResult = { ok: true; ev: ScenarioEvent; warnings: string[] } | { ok: false; error: string };

const num = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : typeof v === "string" && v.trim() !== "" && Number.isFinite(Number(v)) ? Number(v) : null);
const clampN = (x: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, x));
const cleanLabel = (v: unknown): string => (typeof v === "string" ? v.replace(/[\u0000-\u001f\u007f<>]/g, "").slice(0, 60) : "");

/** Time keys accepted in a raw record (seconds unless the key says otherwise). Returns [t0, t1 | null, durationS | null]. */
function readTimes(r: Record<string, unknown>): { t0: number | null; t1: number | null; dur: number | null } {
  const first = (...keys: string[]): number | null => {
    for (const k of keys) {
      const v = num(r[k]);
      if (v !== null) return v;
    }
    return null;
  };
  const t0s = first("t0", "t0_s", "t", "startS");
  const t0m = first("startMin", "atMin", "t0_min");
  const t1s = first("t1", "t1_s", "endS");
  const t1m = first("endMin", "t1_min");
  const ds = first("durationS", "duration_s", "duration");
  const dm = first("durationMin", "duration_min");
  return { t0: t0s ?? (t0m !== null ? t0m * 60 : null), t1: t1s ?? (t1m !== null ? t1m * 60 : null), dur: ds ?? (dm !== null ? dm * 60 : null) };
}

export function parseEvent(raw: unknown): ParseResult {
  if (raw === null || typeof raw !== "object" || Array.isArray(raw)) return { ok: false, error: "sự kiện không phải đối tượng" };
  const r0 = raw as Record<string, unknown>;
  const type = r0.type;
  if (typeof type !== "string") return { ok: false, error: "thiếu trường type" };
  const pl = plugins.get(type);
  if (!pl) return { ok: false, error: `loại sự kiện không biết: ${type.slice(0, 40)}` };
  const warnings: string[] = [];
  const r = pl.normalize(r0);
  const tm = readTimes(r);
  const t0 = clampN(tm.t0 ?? 0, 0, MAX_SCENARIO_S - 60);
  let t1 = tm.t1 ?? (tm.dur !== null ? t0 + tm.dur : t0 + pl.defaultDurationS);
  if (!(t1 > t0 + 1)) {
    warnings.push(`${type}: thời điểm kết thúc không hợp lệ, dùng thời lượng mặc định`);
    t1 = t0 + pl.defaultDurationS;
  }
  t1 = Math.min(t1, MAX_SCENARIO_S);
  const p: Record<string, ParamValue> = {};
  for (const f of pl.fields) {
    const v = num(r[f.key]);
    if (v === null) {
      if (r[f.key] !== undefined) warnings.push(`${type}.${f.key}: không phải số, dùng mặc định`);
      p[f.key] = f.def;
    } else {
      const c = clampN(v, f.min, f.max);
      if (c !== v) warnings.push(`${type}.${f.key}: ${v} nằm ngoài [${f.min}, ${f.max}], đã cắt`);
      p[f.key] = c;
    }
  }
  for (const s of pl.selects) {
    const v = r[s.key];
    if (typeof v === "string" && s.options.some((o) => o.value === v)) p[s.key] = v;
    else {
      if (v !== undefined) warnings.push(`${type}.${s.key}: giá trị không hợp lệ, dùng mặc định`);
      p[s.key] = s.def;
    }
  }
  const known = new Set<string>(["type", "label", "t0", "t0_s", "t", "startS", "startMin", "atMin", "t0_min", "t1", "t1_s", "endS", "endMin", "t1_min", "durationS", "duration_s", "duration", "durationMin", "duration_min", ...pl.fields.map((f) => f.key), ...pl.selects.map((s) => s.key)]);
  const extra = Object.keys(r).filter((k) => !known.has(k));
  if (extra.length) warnings.push(`${type}: bỏ qua khóa lạ ${extra.slice(0, 4).join(", ")}${extra.length > 4 ? "…" : ""}`);
  return { ok: true, ev: { type, t0, t1, label: cleanLabel(r.label) || pl.title, p }, warnings };
}

/** Validate a list of raw events; invalid ones are reported and skipped. */
export function parseEvents(raws: unknown[]): { events: ScenarioEvent[]; warnings: string[] } {
  const events: ScenarioEvent[] = [];
  const warnings: string[] = [];
  raws.slice(0, MAX_EVENTS_PER_SCENARIO).forEach((x, i) => {
    const r = parseEvent(x);
    if (r.ok) {
      events.push(r.ev);
      warnings.push(...r.warnings);
    } else warnings.push(`sự kiện #${i + 1}: ${r.error}`);
  });
  if (raws.length > MAX_EVENTS_PER_SCENARIO) warnings.push(`chỉ nhận ${MAX_EVENTS_PER_SCENARIO} sự kiện đầu tiên`);
  return { events, warnings };
}

/** One-line-per-type description of every event type, used in the AI system prompt (keeps the prompt in sync with the registry). */
export function describeEventsForPrompt(): string {
  return listPlugins()
    .map((p) => {
      const f = p.fields.map((x) => `${x.key} [${x.min}..${x.max}${x.unit ? " " + x.unit : ""}]`).join(", ");
      const s = p.selects.map((x) => `${x.key} ∈ {${x.options.map((o) => o.value).join("|")}}`).join(", ");
      return `- ${p.type}: ${p.blurb} Tham số: startMin, durationMin${f ? ", " + f : ""}${s ? ", " + s : ""}`;
    })
    .join("\n");
}
