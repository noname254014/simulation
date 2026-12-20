/** One evaluation job (separate process so several run in parallel): `tsx tools/nn_job.ts '<json>'`, prints one JSON line {J:{script:value}}. */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { CityBundle } from "../src/lib/hanoiCity/types";
import { Mlp } from "../src/lib/hanoiLive/nn/mlp";
import { runEpisode } from "../src/lib/hanoiLive/nn/episode";
import { SCRIPTS } from "../src/lib/hanoiLive/nn/scenarios";
import { DEFAULT_THETA, type Theta } from "../src/lib/hanoiLive/nn/teacher";
import type { OrchMode } from "../src/lib/hanoiLive/nn/orchestrator";
import { World } from "../src/lib/hanoiLive/world";

interface Job {
  mode: OrchMode;
  theta?: Theta;
  weights?: string;
  scripts: string[];
  scale: number;
  seed: number;
  /** also dump (feature, teacher-label) rows to this file (behaviour-cloning data) */
  record?: string;
  mixBeta?: number;
}

const job = JSON.parse(process.argv[2]!) as Job;
const bundle = JSON.parse(readFileSync(resolve(import.meta.dirname, "../public/city/city.json"), "utf8")) as CityBundle;
const world = new World(bundle);
const mlp = job.weights ? Mlp.fromJSON(JSON.parse(readFileSync(job.weights, "utf8"))) : undefined;
const J: Record<string, number> = {};
const rows: { f: number[]; u: number[] }[] = [];
for (const id of job.scripts) {
  const script = SCRIPTS.find((s) => s.id === id)!;
  const r = runEpisode({ bundle, world, script, scale: job.scale, seed: job.seed, mode: job.mode, theta: job.theta, mlp, record: job.record ? { rows, teacherTheta: job.theta ?? DEFAULT_THETA } : undefined, mixBeta: job.mixBeta });
  J[id] = r.J;
}
if (job.record) (await import("node:fs")).writeFileSync(job.record, JSON.stringify(rows));
console.log(JSON.stringify({ J, rows: rows.length }));
