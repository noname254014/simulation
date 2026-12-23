/**
 * Dumps the machine-readable catalogues the report needs (event plugins, presets, user parameters, control specs, features) as JSON on stdout.
 *   cd frontend/web && ../../node_modules/.bin/tsx ../../scripts/report/dump_registry.ts > registry.json
 */
import { PRESETS, listPlugins } from "../../frontend/web/src/lib/hanoiLive/events";
import { DEFAULT_PARAMS, PARAM_SPECS, getPath } from "../../frontend/web/src/lib/hanoiLive/params";
import { CONTROL_SPECS, FEATURE_NAMES, LAYERS, WEIGHTS_SCHEMA } from "../../frontend/web/src/lib/hanoiLive/nn/specs";
import { DEFAULT_THETA } from "../../frontend/web/src/lib/hanoiLive/nn/teacher";

const out = {
  plugins: listPlugins().map((p) => ({
    type: p.type, title: p.title, category: p.category, blurb: p.blurb, defaultDurationS: p.defaultDurationS,
    fields: p.fields.map((f) => ({ key: f.key, label: f.label, min: f.min, max: f.max, def: f.def, unit: f.unit ?? "" })),
    selects: p.selects.map((s) => ({ key: s.key, label: s.label, def: s.def, options: s.options.map((o) => o.value) })),
  })),
  presets: PRESETS.map((p) => ({
    id: p.id, name: p.name, description: p.description, durationS: p.durationS,
    events: p.events.map((e) => ({ type: e.type, t0: e.t0, t1: e.t1, label: e.label })),
  })),
  params: PARAM_SPECS.map((s) => ({ path: s.path, label: s.label, group: s.group, min: s.min, max: s.max, step: s.step, unit: s.unit ?? "", applies: s.applies, def: getPath(DEFAULT_PARAMS, s.path) })),
  controls: CONTROL_SPECS.map((c) => ({ key: c.key, label: c.label, lo: c.lo, hi: c.hi, neutral: c.neutral, maxStep: c.maxStep })),
  features: [...FEATURE_NAMES],
  layers: [...LAYERS],
  schema: WEIGHTS_SCHEMA,
  theta: DEFAULT_THETA,
};
process.stdout.write(JSON.stringify(out));
