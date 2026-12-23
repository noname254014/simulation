import { Router } from "express";
import rateLimit from "express-rate-limit";
import { Types } from "mongoose";
import { HttpError } from "../lib/errors.js";
import { requireAuth, requireRole } from "../middleware/auth.js";
import { ScenarioModel } from "../models/Scenario.js";
import { SimulationRunModel } from "../models/SimulationRun.js";
import { recordAudit } from "../services/auditService.js";
import { emitRunEvent } from "../lib/events.js";
import { validateScenarioInput } from "../services/scenarioValidation.js";
import {
  simulatorClient,
  type SimulatorClient,
} from "../services/simulatorClient.js";

function runSummary(run: {
  id: string;
  ownerId: unknown;
  scenarioId: unknown;
  scenarioSnapshot: unknown;
  result: unknown;
  createdAt?: Date;
}) {
  return {
    id: run.id,
    scenarioId: String(run.scenarioId),
    scenarioSnapshot: run.scenarioSnapshot,
    result: run.result,
    createdAt: run.createdAt?.toISOString(),
  };
}

function queryString(value: unknown): string | undefined {
  return typeof value === "string" ? value : undefined;
}

async function findAccessibleRun(id: string, userId: string, isAdmin: boolean) {
  const run = await SimulationRunModel.findById(id);
  if (!run || (!isAdmin && run.ownerId.toString() !== userId)) {
    throw new HttpError(404, "NOT_FOUND", "Simulation run not found.");
  }
  return run;
}

function routeId(value: string | string[] | undefined): string {
  if (typeof value !== "string") {
    throw new HttpError(400, "INVALID_ID", "A valid run identifier is required.");
  }
  return value;
}

export function createSimulationRouter(engine: SimulatorClient = simulatorClient) {
  const router = Router();
  const runLimiter = rateLimit({
    windowMs: 60 * 1000,
    limit: 10,
    standardHeaders: true,
    legacyHeaders: false,
    // Mounted after requireAuth: the quota belongs to the user, shared by runs and replays.
    keyGenerator: (_req, res) => res.locals.user!.id,
    handler: (_req, _res, next) => {
      next(new HttpError(429, "SIMULATION_RATE_LIMITED", "Too many simulation runs. Try again later."));
    },
  });

  router.post("/validate", requireAuth, requireRole("analyst", "admin"), async (req, res) => {
    const input = req.body?.inputs;
    if (!input) {
      throw new HttpError(422, "VALIDATION_FAILED", "Supply scenario inputs.");
    }
    const normalized = await engine.validate(validateScenarioInput(input));
    res.status(200).json({ valid: true, normalized });
  });

  router.get("/compare", requireAuth, async (req, res) => {
    const user = res.locals.user;
    if (!user) throw new HttpError(401, "AUTH_REQUIRED", "Please sign in.");
    const baseId = queryString(req.query.base);
    const alternativeId = queryString(req.query.alt);
    if (!baseId || !alternativeId) {
      throw new HttpError(400, "INVALID_QUERY", "Both base and alt run identifiers are required.");
    }
    const isAdmin = user.role === "admin";
    const [base, alternative] = await Promise.all([
      findAccessibleRun(baseId, user.id, isAdmin),
      findAccessibleRun(alternativeId, user.id, isAdmin),
    ]);
    const baseMetrics = base.result.baseline.metrics;
    const alternativeMetrics = alternative.result.baseline.metrics;
    res.status(200).json({
      base_run_id: base.id,
      alternative_run_id: alternative.id,
      delay_pcu_hours: {
        base: baseMetrics.delay_pcu_hours,
        alternative: alternativeMetrics.delay_pcu_hours,
        difference: alternativeMetrics.delay_pcu_hours - baseMetrics.delay_pcu_hours,
      },
      average_speed_kmh: {
        base: baseMetrics.average_speed_kmh,
        alternative: alternativeMetrics.average_speed_kmh,
        difference: alternativeMetrics.average_speed_kmh - baseMetrics.average_speed_kmh,
      },
    });
  });

  router.get("/", requireAuth, async (req, res) => {
    const user = res.locals.user;
    if (!user) throw new HttpError(401, "AUTH_REQUIRED", "Please sign in.");
    const rawLimit = queryString(req.query.limit);
    const limit = rawLimit === undefined ? 20 : Number(rawLimit);
    if (!Number.isInteger(limit) || limit < 1 || limit > 100) {
      throw new HttpError(400, "INVALID_QUERY", "limit must be an integer from 1 to 100.");
    }
    const filter =
      user.role === "admin" ? {} : { ownerId: new Types.ObjectId(user.id) };
    const runs = await SimulationRunModel.find(filter)
      .sort({ createdAt: -1 })
      .limit(limit);
    res.status(200).json({ runs: runs.map(runSummary) });
  });

  router.post("/", requireAuth, requireRole("analyst", "admin"), runLimiter, async (req, res) => {
    const user = res.locals.user;
    if (!user) throw new HttpError(401, "AUTH_REQUIRED", "Please sign in.");
    const body = req.body;
    if (
      typeof body !== "object" ||
      body === null ||
      Array.isArray(body) ||
      Object.keys(body).length !== 1 ||
      typeof body.scenarioId !== "string"
    ) {
      throw new HttpError(422, "VALIDATION_FAILED", "Supply only a scenarioId.");
    }
    const scenario = await ScenarioModel.findById(body.scenarioId);
    if (!scenario || (user.role !== "admin" && scenario.ownerId.toString() !== user.id)) {
      throw new HttpError(404, "NOT_FOUND", "Scenario not found.");
    }
    emitRunEvent({
      type: "simulation.run.started",
      scenarioId: scenario.id,
      ownerId: user.id,
    });
    let result;
    try {
      result = await engine.run(scenario.inputs);
    } catch (error) {
      emitRunEvent({
        type: "simulation.run.failed",
        scenarioId: scenario.id,
        ownerId: user.id,
        detail: error instanceof Error ? error.message : "unknown",
      });
      throw error;
    }
    const run = await SimulationRunModel.create({
      ownerId: new Types.ObjectId(user.id),
      scenarioId: scenario._id,
      scenarioSnapshot: scenario.inputs,
      result,
    });
    await recordAudit(user.id, "simulation.created", "SimulationRun", run._id);
    emitRunEvent({
      type: "simulation.run.completed",
      runId: run.id,
      scenarioId: String(run.scenarioId),
      ownerId: user.id,
    });
    res
      .status(201)
      .location(`/api/v1/simulations/${run.id}`)
      .json({ run: runSummary(run) });
  });

  router.post("/:id/replay", requireAuth, requireRole("analyst", "admin"), runLimiter, async (req, res) => {
    const user = res.locals.user;
    if (!user) throw new HttpError(401, "AUTH_REQUIRED", "Please sign in.");
    const run = await findAccessibleRun(
      routeId(req.params.id),
      user.id,
      user.role === "admin",
    );
    emitRunEvent({
      type: "simulation.run.started",
      runId: run.id,
      ownerId: user.id,
      detail: "replay",
    });
    let result;
    try {
      result = await engine.run(run.scenarioSnapshot);
    } catch (error) {
      emitRunEvent({
        type: "simulation.run.failed",
        runId: run.id,
        ownerId: user.id,
        detail: error instanceof Error ? error.message : "unknown",
      });
      throw error;
    }
    emitRunEvent({
      type: "simulation.run.completed",
      runId: run.id,
      ownerId: user.id,
      detail: "replay",
    });
    const originalHash = run.result.baseline.output_sha256;
    const replayedHash = result.baseline.output_sha256;
    res.status(200).json({
      run_id: run.id,
      replay_match: originalHash === replayedHash,
      original_output_sha256: originalHash,
      replayed_output_sha256: replayedHash,
      result,
    });
  });

  router.get("/:id", requireAuth, async (req, res) => {
    const user = res.locals.user;
    if (!user) throw new HttpError(401, "AUTH_REQUIRED", "Please sign in.");
    const run = await findAccessibleRun(
      routeId(req.params.id),
      user.id,
      user.role === "admin",
    );
    res.status(200).json({ run: runSummary(run) });
  });

  return router;
}
