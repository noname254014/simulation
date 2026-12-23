#!/usr/bin/env node
/**
 * Resumable training pipeline of the neural orchestrator (behaviour cloning + DAgger + held-out evaluation).
 *
 *   cd frontend/web && node tools/nn_pipeline.mjs [--procs 2] [--out tools/out/nn]
 *
 * Steps (each skipped when its output file already exists, so a sandbox restart only costs the step that was running):
 *   0. teacher rollouts on the training scales            -> bc0_*.json   (rows: 16 features, 8 normalised teacher actions)
 *   1. train w0 (Python, numpy Adam)                      -> w0.json
 *   2. DAgger i=1: the student drives (mixBeta 0.5) while the teacher labels   -> bc1_*.json -> train w1 (init w0, all data)
 *   3. DAgger i=2: mixBeta 0.25                           -> bc2_*.json -> train w2
 *   4. held-out evaluation (scales 0.8 / 1.0, seeds never used for training): off vs teacher vs nn   -> eval_*.json, eval_summary.json
 * The final weights are copied to public/city/orchestrator_weights.json by the caller after the evaluation has been read (never before).
 */
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync, appendFileSync } from "node:fs";
import { resolve } from "node:path";

const arg = (k, d) => {
  const i = process.argv.indexOf(`--${k}`);
  return i >= 0 ? process.argv[i + 1] : d;
};
const here = import.meta.dirname;
const procs = Number(arg("procs", "2"));
const out = resolve(arg("out", resolve(here, "out/nn")));
mkdirSync(out, { recursive: true });
const tsx = resolve(here, "../../../node_modules/.bin/tsx");
const job = resolve(here, "nn_job.ts");
const evalTs = resolve(here, "nn_eval.ts");
const py = resolve(here, "../../../simulation-core/neural_orchestrator.py");
const logFile = resolve(out, "pipeline.log");
const log = (m) => {
  const line = `[${new Date().toISOString().slice(11, 19)}] ${m}`;
  console.log(line);
  appendFileSync(logFile, line + "\n");
};

const STORMY = ["rain_heavy", "typhoon", "storm_night", "light_rain"];
const CALM = ["calm_am", "calm_pm", "fog_am"];
const TRAIN_SCALES = [0.7, 0.9, 1.1];

function run(cmd, args) {
  return new Promise((res, rej) => {
    const p = spawn(cmd, args, { stdio: ["ignore", "pipe", "pipe"] });
    let o = "";
    let e = "";
    p.stdout.on("data", (d) => (o += d));
    p.stderr.on("data", (d) => (e += d));
    p.on("close", (c) => (c === 0 ? res(o) : rej(new Error(`${cmd} ${args.slice(0, 2).join(" ")} failed (${c}): ${e.slice(-600)}`))));
  });
}
async function pool(items, n, f) {
  let next = 0;
  await Promise.all(Array.from({ length: n }, async () => {
    while (next < items.length) await f(items[next++]);
  }));
}
const episodes = (seeds) => {
  const l = [];
  for (const s of seeds) {
    for (const id of CALM) l.push({ id, scale: 1, seed: s });
    for (const id of STORMY) for (const sc of TRAIN_SCALES) l.push({ id, scale: sc, seed: s });
  }
  return l;
};

async function collect(tag, seeds, mode, weights, mixBeta) {
  const todo = episodes(seeds).map((e) => ({ ...e, file: resolve(out, `${tag}_${e.id}_${e.scale}_${e.seed}.json`) })).filter((e) => !existsSync(e.file));
  log(`collect ${tag}: ${todo.length} episodes to run (mode ${mode}${mixBeta !== undefined ? `, beta ${mixBeta}` : ""})`);
  await pool(todo, procs, async (e) => {
    const j = { mode, scripts: [e.id], scale: e.scale, seed: e.seed, record: e.file };
    if (weights) j.weights = weights;
    if (mixBeta !== undefined) j.mixBeta = mixBeta;
    await run(tsx, [job, JSON.stringify(j)]);
  });
  return episodes(seeds).map((e) => resolve(out, `${tag}_${e.id}_${e.scale}_${e.seed}.json`));
}

async function train(files, outW, init) {
  if (existsSync(outW)) return;
  const args = [py, "train", "--data", ...files, "--out", outW, "--epochs", "800"];
  if (init) args.push("--init", init);
  const o = await run("python3", args);
  log(`train -> ${outW}\n${o.trim().split("\n").slice(-4).join("\n")}`);
}

async function main() {
  const f0 = await collect("bc0", [1, 2, 3], "teacher");
  const w0 = resolve(out, "w0.json");
  await train(f0, w0);
  const f1 = await collect("bc1", [4, 5], "nn", w0, 0.5);
  const w1 = resolve(out, "w1.json");
  await train([...f0, ...f1], w1, w0);
  const f2 = await collect("bc2", [6, 7], "nn", w1, 0.25);
  const w2 = resolve(out, "w2.json");
  await train([...f0, ...f1, ...f2], w2, w1);

  // held-out evaluation (two processes, disjoint script sets)
  const groups = [["calm_am", "calm_pm", "fog_am", "light_rain"], ["rain_heavy", "typhoon", "storm_night"]];
  await Promise.all(groups.map(async (g, i) => {
    const o = resolve(out, `eval_${i}.json`);
    if (existsSync(o)) return;
    log(`eval group ${i}: ${g.join(",")}`);
    await run(tsx, [evalTs, "--weights", w2, "--scripts", g.join(","), "--seeds", "101,102", "--out", o]);
  }));
  const rows = groups.flatMap((_, i) => JSON.parse(readFileSync(resolve(out, `eval_${i}.json`), "utf8")).rows);
  const summary = {};
  for (const m of ["off", "teacher", "nn"]) {
    const mine = rows.filter((r) => r.mode === m);
    let d = 0;
    let wins = 0;
    const per = {};
    for (const r of mine) {
      const base = rows.find((b) => b.mode === "off" && b.script === r.script && b.scale === r.scale && b.seed === r.seed);
      if (!base) continue;
      d += r.J - base.J;
      if (r.J > base.J) wins++;
      (per[r.script] ??= []).push(r.J - base.J);
    }
    summary[m] = {
      n: mine.length, meanJ: mine.reduce((a, r) => a + r.J, 0) / Math.max(1, mine.length), meanDeltaVsOff: d / Math.max(1, mine.length), winsVsOff: wins,
      perScriptDelta: Object.fromEntries(Object.entries(per).map(([k, v]) => [k, v.reduce((a, b) => a + b, 0) / v.length])),
    };
  }
  writeFileSync(resolve(out, "eval_summary.json"), JSON.stringify({ rows, summary }, null, 1));
  log("SUMMARY " + JSON.stringify(summary));
  log("DONE");
}

main().catch((e) => {
  log("FAILED " + e.message);
  process.exit(1);
});
