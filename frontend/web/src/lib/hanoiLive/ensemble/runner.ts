/** Spreads the members of an ensemble over a few workers and aggregates their results as they arrive. */
import type { Terrain } from "../environment/terrain";
import { EnsembleAggregate } from "./aggregate";
import { factorsFor, sampleMembers, type Factor, type Member, type Storm } from "./design";
import type { Baseline } from "./member";
import { packTerrain, type FromWorker, type ToWorker } from "./protocol";

export interface WorkerLike {
  postMessage(m: ToWorker): void;
  onmessage: ((e: { data: FromWorker }) => void) | null;
  onerror: ((e: { message?: string }) => void) | null;
  terminate(): void;
}

export interface EnsembleConfig {
  storm: Storm;
  members: number;
  seed: number;
  base: Baseline;
}

export interface EnsembleRun {
  readonly config: EnsembleConfig;
  /** factors of each member */
  readonly members: Member[];
  /** the factors that vary in this ensemble */
  readonly factors: readonly Factor[];
  readonly aggregate: EnsembleAggregate;
  /** flooded area (km2) by member index at each threshold; NaN until that member is done */
  readonly areaByMember: [number[], number[]];
  readonly workers: number;
  status: "running" | "done" | "cancelled" | "error";
  completed: number;
  /** 0..1 over the whole ensemble */
  progress: number;
  maxMassError: number;
  error: string;
  seconds: number;
  cancel(): void;
}

const browserWorker = (): WorkerLike => new Worker(new URL("./worker.ts", import.meta.url), { type: "module" }) as unknown as WorkerLike;

/** Leave one core for drawing; more than four workers gains little for the memory they cost. */
export function defaultWorkers(): number {
  const cores = typeof navigator === "undefined" ? 2 : navigator.hardwareConcurrency || 2;
  return Math.max(1, Math.min(4, cores - 1));
}

export function startEnsemble(
  terrain: Terrain,
  config: EnsembleConfig,
  onChange: (run: EnsembleRun) => void = () => undefined,
  opts: { workers?: number; createWorker?: () => WorkerLike } = {},
): EnsembleRun {
  const factors = factorsFor(Boolean(terrain.freeRelief));
  const members = sampleMembers(config.members, config.seed, factors);
  const t0 = performance.now();
  const count = Math.max(1, Math.min(members.length, opts.workers ?? defaultWorkers()));
  const create = opts.createWorker ?? browserWorker;
  const pool: WorkerLike[] = [];
  const running = new Map<WorkerLike, { id: number; fraction: number }>();
  let next = 0;

  const run: EnsembleRun = {
    config,
    members,
    factors,
    aggregate: new EnsembleAggregate(terrain),
    areaByMember: [members.map(() => NaN), members.map(() => NaN)],
    workers: count,
    status: "running",
    completed: 0,
    progress: 0,
    maxMassError: 0,
    error: "",
    seconds: 0,
    cancel: () => finish("cancelled"),
  };

  function finish(status: "done" | "cancelled" | "error", error = ""): void {
    if (run.status !== "running") return;
    run.status = status;
    run.error = error;
    run.seconds = (performance.now() - t0) / 1000;
    for (const w of pool) w.terminate();
    running.clear();
    onChange(run);
  }

  function feed(w: WorkerLike): void {
    running.delete(w);
    if (next >= members.length) return;
    const id = next++;
    running.set(w, { id, fraction: 0 });
    w.postMessage({ type: "run", id, member: members[id]! });
  }

  function update(): void {
    let part = 0;
    for (const r of running.values()) part += r.fraction;
    run.progress = Math.min(1, (run.completed + part) / members.length);
    run.seconds = (performance.now() - t0) / 1000;
  }

  function receive(w: WorkerLike, msg: FromWorker): void {
    if (run.status !== "running") return;
    if (msg.type === "error") {
      finish("error", msg.message);
      return;
    }
    if (msg.type === "progress") {
      const r = running.get(w);
      if (r) r.fraction = msg.fraction;
      update();
    } else {
      run.aggregate.add(msg.peak);
      for (const t of [0, 1] as const) run.areaByMember[t][msg.id] = run.aggregate.areasKm2[t][run.aggregate.members - 1]!;
      run.maxMassError = Math.max(run.maxMassError, msg.massError);
      run.completed++;
      feed(w);
      update();
      if (run.completed === members.length) {
        finish("done");
        return;
      }
    }
    onChange(run);
  }

  const init: ToWorker = { type: "init", terrain: packTerrain(terrain), base: config.base, storm: config.storm };
  for (let i = 0; i < count; i++) {
    const w = create();
    w.onmessage = (e) => receive(w, e.data);
    w.onerror = (e) => finish("error", e.message || "worker dừng bất thường");
    pool.push(w);
  }
  for (const w of pool) {
    w.postMessage(init);
    feed(w);
  }
  return run;
}
