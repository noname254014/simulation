import type { IncomingMessage } from "node:http";
import type { Server } from "node:http";
import { WebSocketServer, WebSocket } from "ws";
import type { PublicUser } from "./models/User.js";
import { isAllowedOrigin } from "./middleware/csrf.js";
import {
  authenticateSession,
  SESSION_COOKIE,
} from "./services/authService.js";
import { onRunEvent, type RunEvent } from "./lib/events.js";

/**
 * WebSocket hub on /ws. Clients authenticate with the same HttpOnly
 * session cookie used by REST. Run events are delivered only to the owner of
 * the run (and to administrators); a viewer must never receive another
 * user's run ids. A ping/pong heartbeat drops half-open connections.
 */

const HEARTBEAT_INTERVAL_MS = 30_000;
const MAX_CLIENT_PAYLOAD_BYTES = 4 * 1024;

interface ClientState {
  user: PublicUser;
  alive: boolean;
}

function sessionTokenFromUpgrade(request: IncomingMessage): string | undefined {
  const cookieHeader = request.headers.cookie;
  if (!cookieHeader) return undefined;
  for (const part of cookieHeader.split(";")) {
    const [name, ...rest] = part.trim().split("=");
    if (name === SESSION_COOKIE) return rest.join("=");
  }
  return undefined;
}

export function runEventVisibleTo(
  user: Pick<PublicUser, "id" | "role">,
  event: RunEvent,
): boolean {
  if (user.role === "admin") return true;
  return typeof event.ownerId === "string" && event.ownerId === user.id;
}

export function attachWebSocket(server: Server): WebSocketServer {
  const wss = new WebSocketServer({
    noServer: true,
    maxPayload: MAX_CLIENT_PAYLOAD_BYTES,
  });
  const clients = new Map<WebSocket, ClientState>();

  onRunEvent((event: RunEvent) => {
    const message = JSON.stringify(event);
    for (const [socket, state] of clients) {
      if (
        socket.readyState === WebSocket.OPEN &&
        runEventVisibleTo(state.user, event)
      ) {
        socket.send(message);
      }
    }
  });

  server.on("upgrade", (request, socket, head) => {
    const url = new URL(request.url ?? "/", "http://localhost");
    if (url.pathname !== "/ws") {
      socket.destroy();
      return;
    }
    const origin = request.headers.origin;
    if (origin && !isAllowedOrigin(origin)) {
      socket.write("HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n");
      socket.destroy();
      return;
    }
    void authenticateSession(sessionTokenFromUpgrade(request))
      .then((user) => {
        if (!user) {
          socket.write("HTTP/1.1 401 Unauthorized\r\nConnection: close\r\n\r\n");
          socket.destroy();
          return;
        }
        wss.handleUpgrade(request, socket, head, (ws) => {
          const state: ClientState = { user, alive: true };
          clients.set(ws, state);
          ws.on("pong", () => {
            state.alive = true;
          });
          ws.on("close", () => clients.delete(ws));
          ws.on("error", () => clients.delete(ws));
          ws.send(
            JSON.stringify({
              type: "connection.ready",
              at: new Date().toISOString(),
            }),
          );
        });
      })
      .catch((error: unknown) => {
        console.error(
          JSON.stringify({
            level: "error",
            msg: "ws_auth_failed",
            error: error instanceof Error ? error.message : String(error),
          }),
        );
        if (socket.writable) {
          socket.write(
            "HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\n\r\n",
          );
        }
        socket.destroy();
      });
  });

  const heartbeat = setInterval(() => {
    for (const [socket, state] of clients) {
      if (!state.alive) {
        clients.delete(socket);
        socket.terminate();
        continue;
      }
      state.alive = false;
      try {
        socket.ping();
      } catch {
        clients.delete(socket);
        socket.terminate();
      }
    }
  }, HEARTBEAT_INTERVAL_MS);
  heartbeat.unref();

  wss.on("close", () => {
    clearInterval(heartbeat);
    for (const socket of clients.keys()) socket.terminate();
    clients.clear();
  });

  return wss;
}
