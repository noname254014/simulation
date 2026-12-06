import { createServer } from "node:http";
import { connectDatabase, disconnectDatabase } from "./db.js";
import { ensureAdminAccount } from "./seedAdmin.js";
import { createApp } from "./app.js";
import { attachWebSocket } from "./ws.js";
import { closeRedis } from "./lib/redis.js";

/*const host = process.env.API_HOST ?? "127.0.0.1";
const port = Number(process.env.API_PORT ?? 4000);*/

const host =
  process.env.API_HOST ??
  (process.env.NODE_ENV === "production" ? "0.0.0.0" : "127.0.0.1");

const port = Number(
  process.env.PORT ?? process.env.API_PORT ?? 4000
);

if (!Number.isInteger(port) || port < 1 || port > 65535) {
  throw new Error("API_PORT must be an integer from 1 to 65535.");
}

await connectDatabase();
await ensureAdminAccount();
const server = createServer(createApp());
attachWebSocket(server);

server.listen(port, host, () => {
  console.log(`Hanoi City OS API ready at http://${host}:${port}`);
});

async function shutdown(): Promise<void> {
  server.close(async (error) => {
    if (error) {
      console.error("API shutdown failed:", error.message);
      process.exitCode = 1;
    }
    await disconnectDatabase();
    await closeRedis();
  });
}

process.once("SIGINT", () => void shutdown());
process.once("SIGTERM", () => void shutdown());
