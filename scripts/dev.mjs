import { existsSync } from "node:fs";
import path from "node:path";
import { randomBytes } from "node:crypto";
import { createServer } from "node:net";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("..", import.meta.url));
const envPath = path.join(root, ".env");
if (existsSync(envPath)) process.loadEnvFile(envPath);

function findAvailablePort() {
  return new Promise((resolve, reject) => {
    const probe = createServer();
    probe.once("error", reject);
    probe.listen(0, "127.0.0.1", () => {
      const address = probe.address();
      if (!address || typeof address === "string") {
        probe.close();
        reject(new Error("Could not allocate a local simulator port."));
        return;
      }
      probe.close((error) => {
        if (error) reject(error);
        else resolve(address.port);
      });
    });
  });
}

const simulatorPort =
  Number(process.env.HCOS_SIMULATOR_PORT) || await findAvailablePort();
const env = {
  ...process.env,
  HCOS_SIMULATOR_ONLY: "true",
  HCOS_SIMULATOR_HOST: "127.0.0.1",
  HCOS_SIMULATOR_PORT: String(simulatorPort),
  HCOS_SIMULATOR_URL: `http://127.0.0.1:${simulatorPort}`,
  HCOS_SIMULATOR_TOKEN:
    process.env.HCOS_SIMULATOR_TOKEN ?? randomBytes(32).toString("base64url"),
};
const tsxCli = path.join(root, "node_modules", "tsx", "dist", "cli.mjs");
const viteCli = path.join(root, "node_modules", "vite", "bin", "vite.js");
const commands = [
  [process.env.PYTHON ?? "python", ["-B", "simulation-core/server.py"]],
  [process.execPath, [tsxCli, "watch", "backend/api/src/index.ts"]],
  [
    process.execPath,
    [viteCli, "frontend/web", "--config", "frontend/web/vite.config.ts", "--host", "127.0.0.1"],
  ],
];

const children = commands.map(([command, args]) =>
  spawn(command, args, {
    cwd: root,
    env,
    stdio: "inherit",
  }),
);
let stopping = false;

function stop(exitCode = 0) {
  if (stopping) return;
  stopping = true;
  for (const child of children) {
    if (child.exitCode === null) child.kill();
  }
  process.exitCode = exitCode;
}

for (const child of children) {
  child.on("error", (error) => {
    console.error(`Could not start a development service: ${error.message}`);
    stop(1);
  });
  child.on("exit", (code) => {
    if (!stopping) stop(code ?? 1);
  });
}

process.on("SIGINT", () => stop(0));
process.on("SIGTERM", () => stop(0));
