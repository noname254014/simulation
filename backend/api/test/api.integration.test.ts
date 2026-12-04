import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { after, before, test } from "node:test";
import mongoose from "mongoose";
import request from "supertest";
import type { Response } from "supertest";
import { createApp } from "../src/app.js";
import { ScenarioModel } from "../src/models/Scenario.js";
import { SimulationRunModel } from "../src/models/SimulationRun.js";
import { UserModel } from "../src/models/User.js";
import type { ScenarioInput } from "../src/models/Scenario.js";
import type { EngineResult } from "../src/models/SimulationRun.js";
import type { SimulatorClient } from "../src/services/simulatorClient.js";

const databaseName = `hcos_test_${Date.now()}_${randomBytes(4).toString("hex")}`;
const origin = "http://127.0.0.1:5173";

// Keep test output focused; request logging is covered by the middleware suite.
process.env.HCOS_HTTP_LOG = "0";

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
    },
    alternative: null,
    flood_lite: { series: [] },
    intervention: { type: "demand_reduction", value_percent: 10 },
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
  async get() {
    return { links: [], nodes: [] };
  },
};

const app = createApp(testEngine);

function cookieFrom(response: Response): string {
  const header = response.headers["set-cookie"];
  assert.ok(header);
  const value = Array.isArray(header) ? header[0] : header;
  assert.ok(value);
  return value.split(";")[0] ?? "";
}

before(async () => {
  await mongoose.connect(`mongodb://127.0.0.1:27017/${databaseName}`, {
    serverSelectionTimeoutMS: 5000,
  });
});

after(async () => {
  if (mongoose.connection.readyState === 1) {
    await mongoose.connection.dropDatabase();
    await mongoose.disconnect();
  }
});

test("auth, RBAC, related Mongo records, ownership, replay, and REST statuses", async () => {
  const health = await request(app).get("/api/v1/health");
  assert.equal(health.status, 200);
  assert.equal(health.body.database, "connected");
  assert.equal(health.body.simulator, "ok");

  const missingOrigin = await request(app)
    .post("/api/v1/auth/register")
    .send({ name: "Test User", email: "origin@example.test", password: "passphrase-123" });
  assert.equal(missingOrigin.status, 403);
  assert.equal(missingOrigin.body.code, "CSRF_ORIGIN");

  const registration = await request(app)
    .post("/api/v1/auth/register")
    .set("Origin", origin)
    .send({ name: "Analyst One", email: "analyst@example.test", password: "passphrase-123" });
  assert.equal(registration.status, 201);
  assert.equal(registration.body.user.role, "analyst");
  const analystCookie = cookieFrom(registration);

  const currentUser = await request(app)
    .get("/api/v1/auth/me")
    .set("Cookie", analystCookie);
  assert.equal(currentUser.status, 200, JSON.stringify(currentUser.body));
  assert.equal(currentUser.body.user.email, "analyst@example.test");

  const invalidScenario = await request(app)
    .post("/api/v1/scenarios")
    .set("Origin", origin)
    .set("Cookie", analystCookie)
    .send({
      name: "Invalid duration",
      inputs: { ...sampleInput, duration_minutes: 2 },
    });
  assert.equal(invalidScenario.status, 422);

  const createdScenario = await request(app)
    .post("/api/v1/scenarios")
    .set("Origin", origin)
    .set("Cookie", analystCookie)
    .send({ name: "Rainy commute", description: "Synthetic baseline", inputs: sampleInput });
  assert.equal(createdScenario.status, 201);
  const scenarioId = createdScenario.body.scenario.id as string;

  const createdRun = await request(app)
    .post("/api/v1/simulations")
    .set("Origin", origin)
    .set("Cookie", analystCookie)
    .send({ scenarioId });
  assert.equal(createdRun.status, 201);
  const runId = createdRun.body.run.id as string;

  const storedRun = await SimulationRunModel.findById(runId)
    .populate("ownerId")
    .populate("scenarioId");
  assert.ok(storedRun);
  assert.ok(storedRun.populated("ownerId"));
  assert.ok(storedRun.populated("scenarioId"));
  assert.equal(await ScenarioModel.countDocuments(), 1);

  const replay = await request(app)
    .post(`/api/v1/simulations/${runId}/replay`)
    .set("Origin", origin)
    .set("Cookie", analystCookie);
  assert.equal(replay.status, 200);
  assert.equal(replay.body.replay_match, true);

  const otherRegistration = await request(app)
    .post("/api/v1/auth/register")
    .set("Origin", origin)
    .send({ name: "Analyst Two", email: "other@example.test", password: "passphrase-456" });
  const otherCookie = cookieFrom(otherRegistration);
  const hiddenScenario = await request(app)
    .get(`/api/v1/scenarios/${scenarioId}`)
    .set("Cookie", otherCookie);
  assert.equal(hiddenScenario.status, 404);

  const invalidRoleAssignment = await request(app)
    .post("/api/v1/auth/register")
    .set("Origin", origin)
    .send({
      name: "Escalation",
      email: "escalation@example.test",
      password: "passphrase-789",
      role: "admin",
    });
  assert.equal(invalidRoleAssignment.status, 422);

  const analystRecord = await UserModel.findOne({ email: "analyst@example.test" });
  assert.ok(analystRecord);
  analystRecord.role = "viewer";
  await analystRecord.save();
  const viewerWrite = await request(app)
    .post("/api/v1/scenarios")
    .set("Origin", origin)
    .set("Cookie", analystCookie)
    .send({ name: "Viewer write", inputs: sampleInput });
  assert.equal(viewerWrite.status, 403);
  const viewerRead = await request(app)
    .get("/api/v1/network")
    .set("Cookie", analystCookie);
  assert.equal(viewerRead.status, 200);

  analystRecord.role = "admin";
  await analystRecord.save();
  const adminUsers = await request(app)
    .get("/api/v1/admin/users")
    .set("Cookie", analystCookie);
  assert.equal(adminUsers.status, 200);
  assert.equal(adminUsers.body.users.length, 2);
  const otherUserId = adminUsers.body.users.find(
    (user: { email: string }) => user.email === "other@example.test",
  )?.id as string;
  assert.ok(otherUserId);
  const changedRole = await request(app)
    .patch(`/api/v1/admin/users/${otherUserId}/role`)
    .set("Origin", origin)
    .set("Cookie", analystCookie)
    .send({ role: "viewer" });
  assert.equal(changedRole.status, 200);
  assert.equal(changedRole.body.user.role, "viewer");
  const selfRoleChange = await request(app)
    .patch(`/api/v1/admin/users/${analystRecord.id}/role`)
    .set("Origin", origin)
    .set("Cookie", analystCookie)
    .send({ role: "viewer" });
  assert.equal(selfRoleChange.status, 409);

  const unsupportedMethod = await request(app)
    .put("/api/v1/scenarios")
    .set("Origin", origin)
    .set("Cookie", analystCookie);
  assert.equal(unsupportedMethod.status, 404);
  assert.equal(unsupportedMethod.headers["content-type"], "application/problem+json; charset=utf-8");

  const logout = await request(app)
    .post("/api/v1/auth/logout")
    .set("Origin", origin)
    .set("Cookie", analystCookie);
  assert.equal(logout.status, 204);
  const expiredSession = await request(app)
    .get("/api/v1/auth/me")
    .set("Cookie", analystCookie);
  assert.equal(expiredSession.status, 401);
});
