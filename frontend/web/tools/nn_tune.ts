/**
 * Cross-entropy-method tuning of the teacher coefficients `Theta` against the benchmark J (see nn/episode.ts).
 *   npx tsx tools/nn_tune.ts [--iters 3] [--pop 8] [--procs 2] [--scripts calm_pm,rain_heavy,typhoon,storm_night] [--scale 0.9] [--seed 11]
 * Candidate score = mean over scripts of J(candidate) - J(off).  Writes tools/out/theta_best.json and tools/out/tune_log.json.
 * (CEM is a derivative-free search over a policy's parameters, cf. Salimans et al. 2017 / Mannor et al. 2003; the policy class here is only 10 numbers.)
 */
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { DEFAULT_THETA, THETA_KEYS, type Theta } from "../src/lib/hanoiLive/nn/teacher";
import { Rng } from "../src/lib/hanoiLive/rng";

const arg = (k: string, d: string): string => {
  const i = process.argv.indexOf(`--${k}`);
  return i >= 0 ? process.argv[i + 1]! : d;
};
const iters = Number(arg("iters", "3"));
const pop = Number(arg("pop", "8"));
const procs = Number(arg("procs", "2"));
const scripts = arg("scripts", "calm_pm,rain_heavy,typhoon,storm_night").split(",");
const scale = Number(arg("scale", "0.9"));
const seed = Number(arg("seed", "11"));
const outDir = resolve(import.meta.dirname, "out");
mkdirSync(outDir, { recursive: true });
const tsx = resolve(import.meta.dirname, "../../../node_modules/.bin/tsx");
const job = resolve(import.meta.dirname, "nn_job.ts");

function runJob(j: object): Promise<Record<string, number>> {
  return new Promise((res, rej) => {
    const p = spawn(tsx, [job, JSON.stringify(j)], { stdio: ["ignore", "pipe", "inherit"] });
    let out = "";
    p.stdout.on("data", (d: Buffer) => (out += d.toString()));
    p.on("close", (code) => {
      if (code !== 0) return rej(new Error(`job failed ${code}`));
      const line = out.trim().split("\n").pop()!;
      res((JSON.parse(line) as { J: Record<string, number> }).J);
    });
  });
}

async function pool<T, R>(items: T[], n: number, f: (x: T) => Promise<R>): Promise<R[]> {
  const res = new Array<R>(items.length);
  let next = 0;
  await Promise.all(Array.from({ length: n }, async () => {
    while (next < items.length) {
      const i = next++;
      res[i] = await f(items[i]!);
    }
  }));
  return res;
}

const mean = (a: number[]): number => a.reduce((x, y) => x + y, 0) / Math.max(1, a.length);

async function main(): Promise<void> {
  const rng = new Rng(777);
  // baseline: one job per script (parallel)
  const offJ = (await pool(scripts, procs, (s) => runJob({ mode: "off", scripts: [s], scale, seed }))).reduce((a, b) => ({ ...a, ...b }), {});
  console.log("baseline J(off):", JSON.stringify(offJ));
  const score = async (th: Theta): Promise<{ score: number; per: Record<string, number> }> => {
    const parts = await pool(scripts, 1, (s) => runJob({ mode: "teacher", theta: th, scripts: [s], scale, seed }));
    const per: Record<string, number> = {};
    for (const p of parts) for (const [k, v] of Object.entries(p)) per[k] = v - offJ[k]!;
    return { score: mean(Object.values(per)), per };
  };
  let mu = THETA_KEYS.map((k) => DEFAULT_THETA[k]);
  let sd = mu.map((m) => 0.4 * Math.abs(m) + 0.12);
  const log: unknown[] = [];
  let best = { th: { ...DEFAULT_THETA }, score: -Infinity, per: {} as Record<string, number> };
  let startIt = 0;
  // --init <theta.json>: start the search distribution at a previous best (the sandbox can be restarted, runs must be resumable)
  const init = arg("init", "");
  if (init) {
    const th = JSON.parse(readFileSync(resolve(init), "utf8")) as Theta;
    mu = THETA_KEYS.map((k) => th[k] ?? DEFAULT_THETA[k]);
    sd = mu.map((m) => 0.15 * Math.abs(m) + 0.08);
    best = { th, score: -Infinity, per: {} };
    startIt = 1; // do not re-inject the default candidate
    console.log("init from", init);
  }
  for (let it = startIt; it < startIt + iters; it++) {
    const cands: Theta[] = [];
    if (it === 0) cands.push({ ...DEFAULT_THETA });
    else cands.push(Object.fromEntries(THETA_KEYS.map((k, i) => [k, mu[i]!])) as unknown as Theta);
    while (cands.length < pop) cands.push(Object.fromEntries(THETA_KEYS.map((k, i) => [k, Math.min(1.6, Math.max(-0.2, mu[i]! + sd[i]! * rng.normal()))])) as unknown as Theta);
    // each candidate = scripts.length jobs; run `procs` candidates' scripts in parallel by flattening
    const flat = cands.flatMap((th, ci) => scripts.map((s) => ({ th, ci, s })));
    const results = await pool(flat, procs, async (x) => ({ ...x, J: (await runJob({ mode: "teacher", theta: x.th, scripts: [x.s], scale, seed }))[x.s]! }));
    const scored = cands.map((th, ci) => {
      const per: Record<string, number> = {};
      for (const r of results) if (r.ci === ci) per[r.s] = r.J - offJ[r.s]!;
      return { th, per, score: mean(Object.values(per)) };
    });
    scored.sort((a, b) => b.score - a.score);
    const elite = scored.slice(0, Math.max(2, Math.floor(pop / 3)));
    mu = THETA_KEYS.map((k, i) => mean(elite.map((e) => e.th[k] ?? mu[i]!)));
    sd = THETA_KEYS.map((k, i) => {
      const m = mu[i]!;
      return Math.max(0.03, Math.sqrt(mean(elite.map((e) => (e.th[k] - m) ** 2))));
    });
    if (scored[0]!.score > best.score) best = { th: scored[0]!.th, score: scored[0]!.score, per: scored[0]!.per };
    console.log(`iter ${it}: best ${scored[0]!.score.toFixed(4)} mean ${mean(scored.map((s) => s.score)).toFixed(4)} (default-theta candidate scored ${it === 0 ? scored.find((s) => s.th.cycleLoad === DEFAULT_THETA.cycleLoad && s.th.adaptLoad === DEFAULT_THETA.adaptLoad)?.score.toFixed(4) : "-"})`);
    log.push({ it, scores: scored.map((s) => s.score), best: scored[0]!.th, per: scored[0]!.per });
    writeFileSync(resolve(outDir, "theta_best.json"), JSON.stringify(best.th, null, 1));
    writeFileSync(resolve(outDir, "tune_log.json"), JSON.stringify({ scripts, scale, seed, offJ, log, best }, null, 1));
  }
  console.log("BEST", JSON.stringify(best));
  void score;
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
