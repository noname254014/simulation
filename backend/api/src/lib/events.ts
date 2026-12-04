import { randomUUID } from "node:crypto";
import { EventEmitter } from "node:events";
import { publishRunEvent, subscribeRunEvents } from "./redis.js";

/**
 * In-process + optional Redis-backed event bus for simulation run
 * lifecycle events consumed by the WebSocket hub. When REDIS_URL is set,
 * events are also published on the shared channel so multiple API
 * instances stay in sync; an instance id prevents self-echo.
 */

export type RunEvent = {
  type: "simulation.run.started" | "simulation.run.completed" | "simulation.run.failed";
  runId?: string;
  scenarioId?: string;
  ownerId?: string;
  at: string;
  origin?: string;
  detail?: string;
};

const INSTANCE_ID = randomUUID();
const emitter = new EventEmitter();
emitter.setMaxListeners(0);

let redisBridgeStarted = false;

export function emitRunEvent(event: Omit<RunEvent, "at" | "origin">): void {
  const full: RunEvent = { ...event, at: new Date().toISOString(), origin: INSTANCE_ID };
  emitter.emit("run", full);
  void publishRunEvent(JSON.stringify(full));
}

export function onRunEvent(handler: (event: RunEvent) => void): void {
  emitter.on("run", handler);
  if (!redisBridgeStarted) {
    redisBridgeStarted = true;
    void subscribeRunEvents((payload) => {
      try {
        const event = JSON.parse(payload) as RunEvent;
        if (event.origin === INSTANCE_ID) return;
        emitter.emit("run", event);
      } catch {
        // ignore malformed payloads
      }
    });
  }
}
