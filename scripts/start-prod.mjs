import { randomBytes } from "node:crypto";
import { spawn } from "node:child_process";
import { setTimeout as sleep } from "node:timers/promises";

const root = process.cwd();

const simulatorPort = Number(
  process.env.HCOS_SIMULATOR_PORT ?? 8000
);

// 32 bytes mã hóa Base64URL tạo chuỗi 43 ký tự.
// Phù hợp với kiểm tra token trong Python server.
const token =
  process.env.HCOS_SIMULATOR_TOKEN ??
  randomBytes(32).toString("base64url");

const env = {
  ...process.env,

  NODE_ENV: "production",

  // Express nhận request từ Render.
  NODE_ENV: "production",
  API_HOST: "0.0.0.0",

  // Express phục vụ React đã build.
  WEB_DIST:
    process.env.WEB_DIST ?? "frontend/web/dist",

  // Python chỉ phục vụ request nội bộ.
  HCOS_SIMULATOR_ONLY: "true",
  HCOS_SIMULATOR_HOST: "127.0.0.1",
  HCOS_SIMULATOR_PORT: String(simulatorPort),
  HCOS_SIMULATOR_URL:
    `http://127.0.0.1:${simulatorPort}`,

  HCOS_SIMULATOR_TOKEN: token,

  // SQLite legacy chỉ dùng nội bộ, không phải database chính.
  HCOS_DATABASE_PATH:
    process.env.HCOS_DATABASE_PATH ??
    "/tmp/hcos-simulator.sqlite3",
};

const children = [];
let stopping = false;

function stop(exitCode = 0) {
  if (stopping) return;

  stopping = true;
  process.exitCode = exitCode;

  for (const child of children) {
    if (
      child.exitCode === null &&
      child.signalCode === null
    ) {
      child.kill("SIGTERM");
    }
  }
}

process.once("SIGINT", () => stop(0));
process.once("SIGTERM", () => stop(0));

function start(name, command, args) {
  const child = spawn(command, args, {
    cwd: root,
    env,
    stdio: "inherit",
  });

  children.push(child);

  child.on("error", (error) => {
    console.error(
      `[${name}] failed to start: ${error.message}`
    );
    stop(1);
  });

  child.on("exit", (code, signal) => {
    if (!stopping) {
      console.error(
        `[${name}] exited unexpectedly: code=${code}, signal=${signal}`
      );

      stop(code === 0 ? 1 : code ?? 1);
    }
  });

  return child;
}

async function waitForSimulator(child) {
  const url =
    `http://127.0.0.1:${simulatorPort}/internal/v1/health`;

  const deadline = Date.now() + 30_000;

  while (Date.now() < deadline) {
    if (stopping || child.exitCode !== null) {
      throw new Error(
        "Python simulator exited before becoming healthy."
      );
    }

    try {
      const response = await fetch(url, {
        headers: {
          "X-HCOS-Simulator-Token": token,
        },
        signal: AbortSignal.timeout(1000),
      });

      if (response.ok) {
        console.log("Python simulator is healthy.");
        return;
      }
    } catch {
      // Simulator có thể vẫn đang khởi động.
    }

    await sleep(300);
  }

  throw new Error(
    "Python simulator did not become healthy within 30 seconds."
  );
}

try {
  // 1. Khởi động Python.
  const simulator = start(
    "simulator",
    process.env.PYTHON ?? "python3",
    ["-B", "simulation-core/server.py"]
  );

  // 2. Chờ Python sẵn sàng trước khi chạy API.
  await waitForSimulator(simulator);

  if (stopping) {
    throw new Error("Startup was interrupted.");
  }

  // 3. Khởi động Express API đã biên dịch.
  start(
    "api",
    process.execPath,
    ["backend/api/dist/index.js"]
  );

  console.log("Hanoi City OS production processes started.");
} catch (error) {
  console.error(
    "Production startup failed:",
    error instanceof Error ? error.message : error
  );

  stop(1);
}