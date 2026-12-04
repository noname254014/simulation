import { existsSync } from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("..", import.meta.url));
const envPath = path.join(root, ".env");
if (existsSync(envPath)) process.loadEnvFile(envPath);

const viteCli = path.join(root, "node_modules", "vite", "bin", "vite.js");
const child = spawn(
  process.execPath,
  [viteCli, "frontend/web", "--config", "frontend/web/vite.config.ts", "--host", "127.0.0.1"],
  { cwd: root, env: process.env, stdio: "inherit" },
);

let stopping = false;
function stop(exitCode = 0) {
  if (stopping) return;
  stopping = true;
  if (child.exitCode === null) child.kill();
  process.exitCode = exitCode;
}

child.on("error", (error) => {
  console.error(`Could not start the web dev server: ${error.message}`);
  stop(1);
});
child.on("exit", (code) => {
  if (!stopping) stop(code ?? 1);
});

process.on("SIGINT", () => stop(0));
process.on("SIGTERM", () => stop(0));
