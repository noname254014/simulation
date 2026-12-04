import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { createServer } from "node:http";
import { after, before, test } from "node:test";
import mongoose from "mongoose";
import request from "supertest";
import type { Response } from "supertest";
import { WebSocket } from "ws";
import type { RawData } from "ws";
import { createApp } from "../src/app.js";
import { attachWebSocket, runEventVisibleTo } from "../src/ws.js";
import { isAllowedOrigin } from "../src/middleware/csrf.js";
import { emitRunEvent, type RunEvent } from "../src/lib/events.js";
import { UserModel } from "../src/models/User.js";
import type { ScenarioInput } from "../src/models/Scenario.js";
import type { EngineResult } from "../src/models/SimulationRun.js";
import type { SimulatorClient } from "../src/services/simulatorClient.js";

process.env.HCOS_HTTP_LOG = "0";

const databaseName = `hcos_test_middleware_${Date.now()}_${randomBytes(4).toString("hex")}`;
const origin = "http://127.0.0.1:5173";

const sampleInput: ScenarioInput = {
  seed: 2026,
  duration_minutes: 5,
  demand_pcu_per_hour: 1200,
  closed_link_id: null,
  micro_link_id: null,
  demand_reduction_percent: 10,
  rainfall_intensity_mm_per_hour: 60,
  curve_number: 90,
  rainfall_profile: "uniform",
  idf_parameters: null,
  couple_flood_to_traffic: false,
  edge_depth_mode: "max",
  enable_pumps: false,
};

function engineResult(input: ScenarioInput): EngineResult {
  const metrics = {
    total_system_time_pcu_hours: 1.2,
    delay_pcu_hours: 0.3,
    average_speed_kmh: 42,
    entered_pcu: 20,
    exited_pcu: 18,
    remaining_pcu: 2,
    mass_balance_error_pcu: 0,
  };
  return {
    run_id: "engine-run-1",
    scenario: input,
    baseline: {
      metrics,
      series: [{ time_seconds: 300, total_pcu: 2 }],
      output_sha256: "baseline-hash",
      validity: { status: "ok", message: "synthetic" },
    },
    alternative: null,
    flood_lite: {
      series: [],
      max_depth_m: 0,
      cumulative_runoff_volume_m3: 0,
      cumulative_pumped_volume_m3: 0,
      mass_balance_error_m3: 0,
      validity: { status: "ok", message: "synthetic" },
    },
    intervention: { type: "none", value_percent: 0, description: "none" },
  };
}

const testEngine: SimulatorClient = {
  async health() {
    return { status: "ok", service: "test-simulator" };
  },
  async validate(input) {
    return input;
  },
  async run(input) {
    return engineResult(input);
  },
  async analysis() {
    return { analyses: {}, baseline_metrics: {} };
  },
  async get() {
    return { links: [], nodes: [] };
  },
};

const app = createApp(testEngine);
const server = createServer(app);
const sockets = new Set<WebSocket>();
let wss: ReturnType<typeof attachWebSocket>;
let baseUrl = "";

function cookieFrom(response: Response): string {
  const header = response.headers["set-cookie"];
  assert.ok(header);
  const value = Array.isArray(header) ? header[0] : header;
  assert.ok(value);
  return value.split(";")[0] ?? "";
}

function header(response: Response, name: string): string {
  const value = response.headers[name];
  assert.equal(typeof value, "string", `missing response header ${name}`);
  return value as string;
}

async function registerUser(
  name: string,
  email: string,
): Promise<{ cookie: string; user: { id: string; role: string } }> {
  const response = await request(server)
    .post("/api/v1/auth/register")
    .set("Origin", origin)
    .send({ name, email, password: "passphrase-123" });
  assert.equal(response.status, 201, JSON.stringify(response.body));
  return {
    cookie: cookieFrom(response),
    user: response.body.user as { id: string; role: string },
  };
}

type WsMessage = Record<string, unknown>;
type Predicate = (message: WsMessage) => boolean;

/** Collects WebSocket frames so a message is never lost between assertions. */
class Inbox {
  private readonly queue: WsMessage[] = [];
  private waiters: Array<{
    predicate: Predicate;
    resolve: (message: WsMessage) => void;
    reject: (error: Error) => void;
    timer: ReturnType<typeof setTimeout>;
  }> = [];

  constructor(socket: WebSocket) {
    socket.on("message", (data: RawData) => {
      let message: WsMessage;
      try {
        message = JSON.parse(data.toString()) as WsMessage;
      } catch {
        return;
      }
      const index = this.waiters.findIndex((waiter) => waiter.predicate(message));
      if (index >= 0) {
        const [waiter] = this.waiters.splice(index, 1);
        if (!waiter) return;
        clearTimeout(waiter.timer);
        waiter.resolve(message);
        return;
      }
      this.queue.push(message);
    });
  }

  next(predicate: Predicate = () => true, timeoutMs = 2000): Promise<WsMessage> {
    const index = this.queue.findIndex(predicate);
    if (index >= 0) {
      const [message] = this.queue.splice(index, 1);
      if (message) return Promise.resolve(message);
    }
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.waiters = this.waiters.filter((waiter) => waiter.timer !== timer);
        reject(new Error("Timed out waiting for WebSocket message."));
      }, timeoutMs);
      this.waiters.push({ predicate, resolve, reject, timer });
    });
  }

  async expectNone(predicate: Predicate = () => true, timeoutMs = 250): Promise<void> {
    const queued = this.queue.findIndex(predicate);
    if (queued >= 0) {
      const [message] = this.queue.splice(queued, 1);
      throw new Error(`Unexpected WebSocket message: ${JSON.stringify(message)}`);
    }
    try {
      const message = await this.next(predicate, timeoutMs);
      throw new Error(`Unexpected WebSocket message: ${JSON.stringify(message)}`);
    } catch (error) {
      if (
        error instanceof Error &&
        error.message === "Timed out waiting for WebSocket message."
      ) {
        return;
      }
      throw error;
    }
  }
}

function openSocket(cookie: string): { socket: WebSocket; inbox: Inbox } {
  const socket = new WebSocket(`${baseUrl.replace(/^http/, "ws")}/ws`, {
    headers: { Cookie: cookie },
  });
  socket.on("error", () => {
    // The assertion timeout reports connection failures with more context.
  });
  sockets.add(socket);
  socket.on("close", () => sockets.delete(socket));
  return { socket, inbox: new Inbox(socket) };
}

before(async () => {
  await mongoose.connect(`mongodb://127.0.0.1:27017/${databaseName}`, {
    serverSelectionTimeoutMS: 5000,
  });
  wss = attachWebSocket(server);
  await new Promise<void>((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", () => resolve());
  });
  const address = server.address();
  assert.ok(address && typeof address === "object");
  baseUrl = `http://127.0.0.1:${address.port}`;
});

after(async () => {
  for (const socket of sockets) socket.close();
  await new Promise<void>((resolve) => {
    wss.close(() => resolve());
  });
  await new Promise<void>((resolve) => {
    if (!server.listening) {
      resolve();
      return;
    }
    server.close(() => resolve());
  });
  if (mongoose.connection.readyState === 1) {
    await mongoose.connection.dropDatabase();
    await mongoose.disconnect();
  }
});

test("request id, no-store and problem+json headers are applied", async () => {
  const response = await request(server)
    .get("/api/v1/does-not-exist")
    .set("X-Request-Id", "test-request-0001");
  assert.equal(response.status, 404);
  assert.equal(
    response.headers["content-type"],
    "application/problem+json; charset=utf-8",
  );
  assert.equal(header(response, "x-request-id"), "test-request-0001");
  assert.equal(header(response, "cache-control"), "no-store");
  assert.equal(response.body.code, "NOT_FOUND");
  assert.equal(response.body.requestId, "test-request-0001");

  const invalidRequestId = await request(server)
    .get("/api/v1/does-not-exist")
    .set("X-Request-Id", "bad id");
  assert.match(header(invalidRequestId, "x-request-id"), /^[0-9a-f-]{36}$/);

  const missingOrigin = await request(server)
    .post("/api/v1/auth/register")
    .send({
      name: "No Origin",
      email: "no-origin@example.test",
      password: "passphrase-123",
    });
  assert.equal(missingOrigin.status, 403);
  assert.equal(missingOrigin.body.code, "CSRF_ORIGIN");
  assert.equal(header(missingOrigin, "cache-control"), "no-store");
  assert.equal(missingOrigin.body.requestId, header(missingOrigin, "x-request-id"));

  const preflight = await request(server)
    .options("/api/v1/scenarios")
    .set("Origin", origin)
    .set("Access-Control-Request-Method", "POST");
  assert.equal(preflight.status, 204);
  assert.equal(header(preflight, "access-control-allow-origin"), origin);
  assert.equal(header(preflight, "access-control-allow-credentials"), "true");

  const deniedPreflight = await request(server)
    .options("/api/v1/scenarios")
    .set("Origin", "http://evil.example")
    .set("Access-Control-Request-Method", "POST");
  assert.equal(deniedPreflight.status, 204);
  assert.equal(
    deniedPreflight.headers["access-control-allow-origin"],
    undefined,
  );

  const unsupportedType = await request(server)
    .post("/api/v1/auth/register")
    .set("Origin", origin)
    .set("Content-Type", "text/plain")
    .send(
      JSON.stringify({
        name: "Plain Text",
        email: "plain@example.test",
        password: "passphrase-123",
      }),
    );
  assert.equal(unsupportedType.status, 415);
  assert.equal(unsupportedType.body.code, "UNSUPPORTED_MEDIA_TYPE");
});

test("session lifecycle is explicit and logout is idempotent", async () => {
  const account = await registerUser("Header User", "header@example.test");

  const me = await request(server)
    .get("/api/v1/auth/me")
    .set("Cookie", account.cookie);
  assert.equal(me.status, 200);
  assert.equal(me.body.user.email, "header@example.test");
  assert.equal(header(me, "cache-control"), "no-store");

  const logout = await request(server)
    .post("/api/v1/auth/logout")
    .set("Origin", origin)
    .set("Cookie", account.cookie);
  assert.equal(logout.status, 204);

  const afterLogout = await request(server)
    .get("/api/v1/auth/me")
    .set("Cookie", account.cookie);
  assert.equal(afterLogout.status, 401);

  const logoutWithoutSession = await request(server)
    .post("/api/v1/auth/logout")
    .set("Origin", origin);
  assert.equal(logoutWithoutSession.status, 204);
});

test("admin audit API is serialized, filterable and RBAC-protected", async () => {
  const admin = await registerUser("Audit Admin", "audit-admin@example.test");
  const analyst = await registerUser("Audit Analyst", "audit-analyst@example.test");
  await UserModel.updateOne(
    { email: "audit-admin@example.test" },
    { role: "admin" },
  );

  const scenario = await request(server)
    .post("/api/v1/scenarios")
    .set("Origin", origin)
    .set("Cookie", admin.cookie)
    .send({ name: "Audit scenario", inputs: sampleInput });
  assert.equal(scenario.status, 201, JSON.stringify(scenario.body));

  const audit = await request(server)
    .get("/api/v1/admin/audit?limit=10&action=scenario.created")
    .set("Cookie", admin.cookie);
  assert.equal(audit.status, 200);
  assert.equal(audit.body.limit, 10);
  assert.ok(audit.body.count >= 1);
  const event = audit.body.events[0] as {
    id: string;
    action: string;
    resourceType: string;
    resourceId: string;
    createdAt: string;
    actor: { email: string; role: string };
  };
  assert.equal(event.action, "scenario.created");
  assert.equal(event.resourceType, "Scenario");
  assert.equal(event.resourceId, scenario.body.scenario.id);
  assert.equal(event.actor.email, "audit-admin@example.test");
  assert.equal(event.actor.role, "admin");
  assert.equal(event.id.length, 24);
  assert.match(event.createdAt, /^\d{4}-\d{2}-\d{2}T/);

  const forbidden = await request(server)
    .get("/api/v1/admin/audit")
    .set("Cookie", analyst.cookie);
  assert.equal(forbidden.status, 403);
  assert.equal(forbidden.body.code, "FORBIDDEN");

  const invalidLimit = await request(server)
    .get("/api/v1/admin/audit?limit=0")
    .set("Cookie", admin.cookie);
  assert.equal(invalidLimit.status, 400);
  assert.equal(invalidLimit.body.code, "INVALID_QUERY");
});

test("run event visibility is owner-or-admin only", () => {
  const event: RunEvent = {
    type: "simulation.run.completed",
    at: new Date().toISOString(),
    ownerId: "owner-1",
  };
  assert.equal(
    runEventVisibleTo({ id: "owner-1", role: "analyst" }, event),
    true,
  );
  assert.equal(
    runEventVisibleTo({ id: "other-1", role: "analyst" }, event),
    false,
  );
  assert.equal(runEventVisibleTo({ id: "admin-1", role: "admin" }, event), true);
  assert.equal(
    runEventVisibleTo(
      { id: "owner-1", role: "viewer" },
      { ...event, ownerId: undefined },
    ),
    false,
  );
});

test("origin allowlist is exact and fails closed", () => {
  assert.equal(isAllowedOrigin("http://127.0.0.1:5173"), true);
  assert.equal(isAllowedOrigin("http://127.0.0.1:5173/"), true);
  assert.equal(isAllowedOrigin("http://localhost:5173"), true);
  assert.equal(isAllowedOrigin("http://evil.example"), false);
  assert.equal(isAllowedOrigin("null"), false);
  assert.equal(isAllowedOrigin(undefined), false);
});

test("WebSocket delivers run events only to the run owner and admins", async () => {
  const owner = await registerUser("WS Owner", "ws-owner@example.test");
  const other = await registerUser("WS Other", "ws-other@example.test");
  const admin = await registerUser("WS Admin", "ws-admin@example.test");
  await UserModel.updateOne(
    { email: "ws-admin@example.test" },
    { role: "admin" },
  );

  const ownerSocket = openSocket(owner.cookie);
  const otherSocket = openSocket(other.cookie);
  const adminSocket = openSocket(admin.cookie);
  await Promise.all([
    ownerSocket.inbox.next((message) => message.type === "connection.ready"),
    otherSocket.inbox.next((message) => message.type === "connection.ready"),
    adminSocket.inbox.next((message) => message.type === "connection.ready"),
  ]);

  emitRunEvent({
    type: "simulation.run.completed",
    runId: "run-owner",
    ownerId: owner.user.id,
  });
  assert.equal(
    (await ownerSocket.inbox.next((message) => message.runId === "run-owner")).type,
    "simulation.run.completed",
  );
  await otherSocket.inbox.expectNone((message) => message.runId === "run-owner");
  assert.equal(
    (await adminSocket.inbox.next((message) => message.runId === "run-owner")).type,
    "simulation.run.completed",
  );

  emitRunEvent({
    type: "simulation.run.completed",
    runId: "run-other",
    ownerId: other.user.id,
  });
  assert.equal(
    (await otherSocket.inbox.next((message) => message.runId === "run-other")).type,
    "simulation.run.completed",
  );
  await ownerSocket.inbox.expectNone((message) => message.runId === "run-other");
  assert.equal(
    (await adminSocket.inbox.next((message) => message.runId === "run-other")).type,
    "simulation.run.completed",
  );

  ownerSocket.socket.close();
  otherSocket.socket.close();
  adminSocket.socket.close();
});
