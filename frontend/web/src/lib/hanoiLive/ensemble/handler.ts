/** What a worker does with each message; separate from `worker.ts` so the headless test can drive the same code. */
import type { Terrain } from "../environment/terrain";
import type { Storm } from "./design";
import { runMember, type Baseline } from "./member";
import { reviveTerrain, type FromWorker, type ToWorker } from "./protocol";

export function createHandler(post: (m: FromWorker, transfer?: ArrayBuffer[]) => void): (msg: ToWorker) => void {
  let setup: { terrain: Terrain; base: Baseline; storm: Storm } | null = null;
  return (msg) => {
    if (msg.type === "init") {
      setup = { terrain: reviveTerrain(msg.terrain), base: msg.base, storm: msg.storm };
      return;
    }
    try {
      if (!setup) throw new Error("worker chưa được khởi tạo");
      let sent = 0;
      const res = runMember(setup.terrain, setup.base, setup.storm, msg.member, (f) => {
        if (f - sent < 0.04) return;
        sent = f;
        post({ type: "progress", id: msg.id, fraction: f });
      });
      post({ type: "done", id: msg.id, peak: res.peak, massError: res.massError }, [res.peak.buffer as ArrayBuffer]);
    } catch (err) {
      post({ type: "error", id: msg.id, message: err instanceof Error ? err.message : String(err) });
    }
  };
}
