/**
 * Strict parser / validator of the external AI's answer (`hanoi-ai-directive/1`).
 *
 * The model is asked for ONE JSON object `{ "narrative": string, "directive": {...} | null }`.  Whatever comes back is untrusted text:
 *   - the JSON is extracted without `eval`, size-limited and copied key by key into a fresh object (no prototype pollution),
 *   - control hints are clamped to the declared ranges, the blend weight is capped at MAX_AI_WEIGHT (the AI can never take full control),
 *   - parameter changes must name a known `PARAM_SPECS` path and are clamped to its range, at most MAX_PARAMS of them,
 *   - scenario events are only structurally checked here (`type` string, numeric fields); the scenario engine validates each against its own schema,
 *   - free text is length-limited and stripped of control characters; the UI renders it as text, never as HTML.
 * Nothing in this file applies anything: it returns a value the human may accept (RUL-16/47/48).
 */
import type { Control } from "../engine";
import { PARAM_SPECS } from "../params";
import { CONTROL_SPECS, clamp } from "../nn/specs";

export const DIRECTIVE_SCHEMA = "hanoi-ai-directive/1";
export const MAX_AI_WEIGHT = 0.8;
export const MAX_PARAMS = 12;
export const MAX_EVENTS = 40;
export const MAX_REPLY_CHARS = 24000;

export interface DirectiveEvent {
  type: string;
  [k: string]: string | number | boolean;
}

export interface Directive {
  schema: typeof DIRECTIVE_SCHEMA;
  summary: string;
  control: Partial<Control>;
  weight: number;
  durationMin: number;
  params: { path: string; value: number }[];
  events: DirectiveEvent[];
}

export interface ParsedReply {
  narrative: string;
  directive: Directive | null;
  warnings: string[];
}

const clean = (s: unknown, max: number): string =>
  typeof s === "string" ? s.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g, "").slice(0, max).trim() : "";

/** Pull the first balanced top-level JSON object out of free text (handles ```json fences and chatter around it). */
export function extractJson(text: string): unknown | null {
  const t = text.slice(0, MAX_REPLY_CHARS);
  const candidates: string[] = [];
  const fence = /```(?:json)?\s*([\s\S]*?)```/i.exec(t);
  if (fence?.[1]) candidates.push(fence[1]);
  candidates.push(t);
  for (const c of candidates) {
    const start = c.indexOf("{");
    if (start < 0) continue;
    let depth = 0;
    let inStr = false;
    let esc = false;
    for (let i = start; i < c.length; i++) {
      const ch = c[i]!;
      if (inStr) {
        if (esc) esc = false;
        else if (ch === "\\") esc = true;
        else if (ch === '"') inStr = false;
      } else if (ch === '"') inStr = true;
      else if (ch === "{") depth++;
      else if (ch === "}" && --depth === 0) {
        try {
          return JSON.parse(c.slice(start, i + 1));
        } catch {
          break;
        }
      }
    }
  }
  return null;
}

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null && !Array.isArray(v);

export function validateDirective(raw: unknown, warnings: string[]): Directive | null {
  if (!isObj(raw)) return null;
  const known = new Set(["schema", "summary", "control", "weight", "durationMin", "params", "events"]);
  for (const k of Object.keys(raw)) if (!known.has(k)) warnings.push(`khoá lạ bị bỏ qua: ${clean(k, 40)}`);
  const control: Partial<Control> = {};
  if (isObj(raw.control)) {
    for (const s of CONTROL_SPECS) {
      const v = raw.control[s.key];
      if (v === undefined) continue;
      if (typeof v !== "number" || !Number.isFinite(v)) {
        warnings.push(`control.${s.key}: không phải số hữu hạn, bỏ qua`);
        continue;
      }
      const c = clamp(v, s.lo, s.hi);
      if (c !== v) warnings.push(`control.${s.key}: ${v} bị cắt về [${s.lo}, ${s.hi}]`);
      control[s.key] = c;
    }
    for (const k of Object.keys(raw.control)) if (!CONTROL_SPECS.some((s) => s.key === k)) warnings.push(`control.${clean(k, 40)}: không có trong danh sách núm điều khiển`);
  } else if (raw.control !== undefined) warnings.push("control phải là object");
  let weight = typeof raw.weight === "number" && Number.isFinite(raw.weight) ? raw.weight : 0.5;
  if (weight > MAX_AI_WEIGHT) {
    warnings.push(`weight ${weight} bị cắt về ${MAX_AI_WEIGHT} (AI không được nắm toàn quyền)`);
    weight = MAX_AI_WEIGHT;
  }
  weight = clamp(weight, 0, MAX_AI_WEIGHT);
  const durationMin = clamp(typeof raw.durationMin === "number" && Number.isFinite(raw.durationMin) ? raw.durationMin : 30, 1, 240);
  const params: { path: string; value: number }[] = [];
  if (Array.isArray(raw.params)) {
    for (const p of raw.params.slice(0, MAX_PARAMS)) {
      if (!isObj(p) || typeof p.path !== "string" || typeof p.value !== "number" || !Number.isFinite(p.value)) {
        warnings.push("một mục params sai định dạng, bỏ qua");
        continue;
      }
      const spec = PARAM_SPECS.find((s) => s.path === p.path);
      if (!spec) {
        warnings.push(`params: ${clean(p.path, 60)} không phải thông số hợp lệ`);
        continue;
      }
      const v = clamp(Math.round(p.value / spec.step) * spec.step, spec.min, spec.max);
      params.push({ path: spec.path, value: Number(v.toFixed(6)) });
    }
    if (raw.params.length > MAX_PARAMS) warnings.push(`chỉ nhận ${MAX_PARAMS} thông số đầu tiên`);
  }
  const events: DirectiveEvent[] = [];
  if (Array.isArray(raw.events)) {
    for (const e of raw.events.slice(0, MAX_EVENTS)) {
      if (!isObj(e) || typeof e.type !== "string" || !/^[a-z_]{2,40}$/.test(e.type)) {
        warnings.push("một sự kiện kịch bản sai định dạng, bỏ qua");
        continue;
      }
      const ev: DirectiveEvent = { type: e.type };
      for (const [k, v] of Object.entries(e)) {
        if (k === "type" || !/^[A-Za-z_][A-Za-z0-9_]{0,30}$/.test(k) || k === "__proto__") continue;
        if (typeof v === "number" && Number.isFinite(v)) ev[k] = v;
        else if (typeof v === "boolean") ev[k] = v;
        else if (typeof v === "string") ev[k] = clean(v, 80);
      }
      events.push(ev);
    }
    if (raw.events.length > MAX_EVENTS) warnings.push(`chỉ nhận ${MAX_EVENTS} sự kiện đầu tiên`);
  }
  if (raw.schema !== undefined && raw.schema !== DIRECTIVE_SCHEMA) warnings.push(`schema ${clean(raw.schema, 40)} khác ${DIRECTIVE_SCHEMA}`);
  return { schema: DIRECTIVE_SCHEMA, summary: clean(raw.summary, 600), control, weight, durationMin, params, events };
}

export function parseReply(text: string): ParsedReply {
  const warnings: string[] = [];
  if (text.length > MAX_REPLY_CHARS) warnings.push("câu trả lời quá dài, đã cắt");
  const j = extractJson(text);
  if (!isObj(j)) {
    warnings.push("không tìm thấy JSON hợp lệ trong câu trả lời; chỉ hiển thị dạng văn bản, không áp dụng gì");
    return { narrative: clean(text, 4000), directive: null, warnings };
  }
  const narrative = clean(j.narrative, 4000) || clean(text.replace(/```[\s\S]*?```/g, ""), 1200);
  const d = j.directive === null || j.directive === undefined ? null : validateDirective(j.directive, warnings);
  if (d && !Object.keys(d.control).length && !d.params.length && !d.events.length) warnings.push("chỉ thị rỗng (không có núm điều khiển / thông số / sự kiện hợp lệ)");
  return { narrative, directive: d, warnings };
}
