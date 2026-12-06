import type { IncomingMessage } from "node:http";
import type { Server } from "node:http";
import { WebSocketServer, WebSocket } from "ws";
import {
  authenticateSession,
  SESSION_COOKIE,
} from "./services/authService.js";
import { onRunEvent, type RunEvent } from "./lib/events.js";

/**
 * WebSocket hub on /ws. Clients authenticate with the same HttpOnly
 * session cookie used by REST; events are simulation run lifecycle
 * notifications broadcast to every authenticated connection.
 */

function sessionTokenFromUpgrade(request: IncomingMessage): string | undefined {
  const cookieHeader = request.headers.cookie;
  if (!cookieHeader) return undefined;
  for (const part of cookieHeader.split(";")) {
    const [name, ...rest] = part.trim().split("=");
    if (name === SESSION_COOKIE) return rest.join("=");
  }
  return undefined;
}

export function attachWebSocket(server: Server): WebSocketServer {
  const wss = new WebSocketServer({ noServer: true });
  const clients = new Set<WebSocket>();

  onRunEvent((event: RunEvent) => {
    const message = JSON.stringify(event);
    for (const client of clients) {
      if (client.readyState === WebSocket.OPEN) client.send(message);
    }
  });

  server.on("upgrade", (request, socket, head) => {
    const url = new URL(request.url ?? "/", "http://localhost");
    if (url.pathname !== "/ws") {
      socket.destroy();
      return;
    }
    void authenticateSession(sessionTokenFromUpgrade(request)).then((user) => {
      if (!user) {
        socket.write("HTTP/1.1 401 Unauthorized\r\nConnection: close\r\n\r\n");
        socket.destroy();
        return;
      }
      wss.handleUpgrade(request, socket, head, (ws) => {
        clients.add(ws);
        ws.on("close", () => clients.delete(ws));
        ws.on("error", () => clients.delete(ws));
        ws.send(
          JSON.stringify({
            type: "connection.ready",
            at: new Date().toISOString(),
          }),
        );
      });
    });
  });

  return wss;
}
