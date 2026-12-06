/**
 * WebSocket client for /ws run-lifecycle events.
 * Same-origin; the HttpOnly session cookie authenticates the upgrade.
 * Auto-reconnects with backoff while the tab is visible.
 */

export type RunEventMessage = {
  type:
    | "connection.ready"
    | "simulation.run.started"
    | "simulation.run.completed"
    | "simulation.run.failed";
  runId?: string;
  scenarioId?: string;
  at?: string;
  detail?: string;
};

type Listener = (event: RunEventMessage) => void;

let socket: WebSocket | null = null;
let started = false;
let reconnectTimer: number | null = null;
let attempt = 0;
const listeners = new Set<Listener>();

function wsUrl(): string {
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}/ws`;
}

function connect() {
  if (socket && (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING)) {
    return;
  }
  try {
    socket = new WebSocket(wsUrl());
  } catch {
    scheduleReconnect();
    return;
  }
  socket.onopen = () => {
    attempt = 0;
  };
  socket.onmessage = (msg) => {
    try {
      const event = JSON.parse(msg.data as string) as RunEventMessage;
      for (const listener of listeners) listener(event);
    } catch {
      // ignore malformed frames
    }
  };
  socket.onclose = () => {
    socket = null;
    scheduleReconnect();
  };
  socket.onerror = () => {
    socket?.close();
  };
}

function scheduleReconnect() {
  if (reconnectTimer !== null || listeners.size === 0) return;
  const delay = Math.min(15000, 1000 * 2 ** attempt);
  attempt += 1;
  reconnectTimer = window.setTimeout(() => {
    reconnectTimer = null;
    connect();
  }, delay);
}

/** Subscribe to run events; returns unsubscribe. Connects lazily on first subscriber. */
export function subscribeRunEvents(listener: Listener): () => void {
  listeners.add(listener);
  if (!started) {
    started = true;
    connect();
  }
  return () => {
    listeners.delete(listener);
    if (listeners.size === 0) {
      started = false;
      if (reconnectTimer !== null) {
        window.clearTimeout(reconnectTimer);
        reconnectTimer = null;
      }
      socket?.close();
      socket = null;
      attempt = 0;
    }
  };
}
