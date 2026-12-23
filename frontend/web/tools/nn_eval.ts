/**
 * Benchmark of control policies on the weather scripts:  `npx tsx tools/nn_eval.ts [--weights file.json] [--theta theta.json] [--scales 0.8,1] [--seeds 101,102] [--scripts id,id] [--modes off,teacher,nn] [--out result.json]`
 * Prints J (see nn/episode.ts) per script / mode with the difference to the "off" baseline, and a paired summary.
 */
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import type { CityBundle } from "../src/lib/hanoiCity/types";
import { Mlp } from "../src/lib/hanoiLive/nn/mlp";
import { runEpisode } from "../src/lib/hanoiLive/nn/episode";
import { HELDOUT_SCALES, SCRIPTS } from "../src/lib/hanoiLive/nn/scenarios";
import { DEFAULT_THETA, type Theta } from "../src/lib/hanoiLive/nn/teacher";
import type { OrchMode } from "../src/lib/hanoiLive/nn/orchestrator";
import { World } from "../src/lib/hanoiLive/world";

const arg = (k: string, d: string): string => {
  const i = process.argv.indexOf(`--${k}`);
  return i >= 0 ? process.argv[i + 1]! : d;
};
const bundle = JSON.parse(readFileSync(resolve(import.meta.dirname, "../public/city/city.json"), "utf8")) as CityBundle;
const world = new World(bundle);
const wf = arg("weights", "");
const mlp = wf ? Mlp.fromJSON(JSON.parse(readFileSync(wf, "utf8"))) : undefined;
const tf = arg("theta", "");
const theta: Theta = tf ? (JSON.parse(readFileSync(tf, "utf8")) as Theta) : DEFAULT_THETA;
const scales = arg("scales", HELDOUT_SCALES.join(",")).split(",").map(Number);
const seeds = arg("seeds", "101,102").split(",").map(Number);
const ids = arg("scripts", SCRIPTS.map((s) => s.id).join(",")).split(",");
const modes = arg("modes", mlp ? "off,teacher,nn" : "off,teacher").split(",") as OrchMode[];
const rows: { script: string; scale: number; seed: number; mode: string; J: number; parts: Record<string, number> }[] = [];
for (const id of ids) {
  const script = SCRIPTS.find((s) => s.id === id)!;
  const calm = id.startsWith("calm") || id.startsWith("fog");
  for (const scale of calm ? [1] : scales) {
    for (const seed of seeds) {
      for (const mode of modes) {
        const r = runEpisode({ bundle, world, script, scale, seed, mode, theta, mlp });
        rows.push({ script: id, scale, seed, mode, J: r.J, parts: r.parts });
        console.log(`${id.padEnd(12)} x${scale} seed ${seed} ${mode.padEnd(7)} J=${r.J.toFixed(4)} speed=${r.parts.speed.toFixed(3)} q=${r.parts.queued.toFixed(3)} st=${r.parts.stalled.toFixed(3)} exp=${r.parts.exposure.toFixed(4)} str=${r.parts.stranded.toFixed(4)} thr=${r.parts.throughput.toFixed(3)} trips=${r.parts.trips} (${(r.wallMs / 1000).toFixed(1)} s)`);
      }
    }
  }
}
const summary: Record<string, { mean: number; dMean: number; wins: number; n: number }> = {};
for (const m of modes) {
  const mine = rows.filter((r) => r.mode === m);
  let d = 0;
  let wins = 0;
  for (const r of mine) {
    const base = rows.find((b) => b.mode === "off" && b.script === r.script && b.scale === r.scale && b.seed === r.seed);
    if (base) {
      d += r.J - base.J;
      if (r.J > base.J) wins++;
    }
  }
  summary[m] = { mean: mine.reduce((a, r) => a + r.J, 0) / Math.max(1, mine.length), dMean: d / Math.max(1, mine.length), wins, n: mine.length };
}
console.log("SUMMARY (dMean = mean J difference to off; wins = episodes better than off):", JSON.stringify(summary));
const out = arg("out", "");
if (out) writeFileSync(out, JSON.stringify({ rows, summary }, null, 1));
