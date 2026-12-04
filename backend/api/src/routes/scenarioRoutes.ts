import { Router } from "express";
import { Types } from "mongoose";
import { HttpError } from "../lib/errors.js";
import { requireAuth, requireRole } from "../middleware/auth.js";
import { ScenarioModel } from "../models/Scenario.js";
import { SimulationRunModel } from "../models/SimulationRun.js";
import { recordAudit } from "../services/auditService.js";
import { simulatorClient, type SimulatorClient } from "../services/simulatorClient.js";
import { validateScenarioInput } from "../services/scenarioValidation.js";

function requestObject(value: unknown): Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new HttpError(422, "VALIDATION_FAILED", "Request body must be an object.");
  }
  return value as Record<string, unknown>;
}

function scenarioName(value: unknown): string {
  if (typeof value !== "string" || value.trim().length < 2 || value.trim().length > 120) {
    throw new HttpError(422, "VALIDATION_FAILED", "Scenario name must contain 2 to 120 characters.");
  }
  return value.trim();
}

function scenarioDescription(value: unknown): string {
  if (value === undefined) return "";
  if (typeof value !== "string" || value.trim().length > 1000) {
    throw new HttpError(422, "VALIDATION_FAILED", "Description must be at most 1000 characters.");
  }
  return value.trim();
}

function serializeScenario(scenario: {
  id: string;
  name: string;
  description: string;
  ownerId: unknown;
  inputs: unknown;
  createdAt?: Date;
  updatedAt?: Date;
}) {
  return {
    id: scenario.id,
    name: scenario.name,
    description: scenario.description,
    ownerId: String(scenario.ownerId),
    inputs: scenario.inputs,
    createdAt: scenario.createdAt?.toISOString(),
    updatedAt: scenario.updatedAt?.toISOString(),
  };
}

async function findAccessibleScenario(id: string, userId: string, isAdmin: boolean) {
  const scenario = await ScenarioModel.findById(id);
  if (!scenario) {
    throw new HttpError(404, "NOT_FOUND", "Scenario not found.");
  }
  if (!isAdmin && scenario.ownerId.toString() !== userId) {
    throw new HttpError(404, "NOT_FOUND", "Scenario not found.");
  }
  return scenario;
}

function routeId(value: string | string[] | undefined): string {
  if (typeof value !== "string") {
    throw new HttpError(400, "INVALID_ID", "A valid scenario identifier is required.");
  }
  return value;
}

export function createScenarioRouter(engine: SimulatorClient = simulatorClient) {
  const router = Router();

  router.get("/", requireAuth, async (_req, res) => {
    const user = res.locals.user;
    if (!user) throw new HttpError(401, "AUTH_REQUIRED", "Please sign in.");
    const filter =
      user.role === "admin" ? {} : { ownerId: new Types.ObjectId(user.id) };
    const scenarios = await ScenarioModel.find(filter).sort({ updatedAt: -1 }).limit(100);
    res.status(200).json({ scenarios: scenarios.map(serializeScenario) });
  });

  router.post("/", requireAuth, requireRole("analyst", "admin"), async (req, res) => {
    const user = res.locals.user;
    if (!user) throw new HttpError(401, "AUTH_REQUIRED", "Please sign in.");
    const body = requestObject(req.body);
    const allowed = new Set(["name", "description", "inputs"]);
    if (Object.keys(body).some((key) => !allowed.has(key))) {
      throw new HttpError(422, "VALIDATION_FAILED", "Only name, description, and inputs may be supplied.");
    }
    const inputs = validateScenarioInput(body.inputs);
    await engine.validate(inputs);
    const scenario = await ScenarioModel.create({
      name: scenarioName(body.name),
      description: scenarioDescription(body.description),
      ownerId: new Types.ObjectId(user.id),
      inputs,
    });
    await recordAudit(user.id, "scenario.created", "Scenario", scenario._id);
    res.status(201).json({ scenario: serializeScenario(scenario) });
  });

  router.get("/:id", requireAuth, async (req, res) => {
    const user = res.locals.user;
    if (!user) throw new HttpError(401, "AUTH_REQUIRED", "Please sign in.");
    const scenario = await findAccessibleScenario(
      routeId(req.params.id),
      user.id,
      user.role === "admin",
    );
    res.status(200).json({ scenario: serializeScenario(scenario) });
  });

  router.patch("/:id", requireAuth, requireRole("analyst", "admin"), async (req, res) => {
    const user = res.locals.user;
    if (!user) throw new HttpError(401, "AUTH_REQUIRED", "Please sign in.");
    const body = requestObject(req.body);
    const allowed = new Set(["name", "description", "inputs"]);
    if (
      Object.keys(body).length === 0 ||
      Object.keys(body).some((key) => !allowed.has(key))
    ) {
      throw new HttpError(422, "VALIDATION_FAILED", "Supply only name, description, or inputs.");
    }
    const scenario = await findAccessibleScenario(
      routeId(req.params.id),
      user.id,
      user.role === "admin",
    );
    if ("name" in body) scenario.name = scenarioName(body.name);
    if ("description" in body) {
      scenario.description = scenarioDescription(body.description);
    }
    if ("inputs" in body) {
      const inputs = validateScenarioInput(body.inputs);
      await engine.validate(inputs);
      scenario.inputs = inputs;
    }
    await scenario.save();
    await recordAudit(user.id, "scenario.updated", "Scenario", scenario._id);
    res.status(200).json({ scenario: serializeScenario(scenario) });
  });

  router.delete("/:id", requireAuth, requireRole("analyst", "admin"), async (req, res) => {
    const user = res.locals.user;
    if (!user) throw new HttpError(401, "AUTH_REQUIRED", "Please sign in.");
    const scenario = await findAccessibleScenario(
      routeId(req.params.id),
      user.id,
      user.role === "admin",
    );
    if (await SimulationRunModel.exists({ scenarioId: scenario._id })) {
      throw new HttpError(
        409,
        "SCENARIO_IN_USE",
        "Scenario has simulation runs and cannot be deleted.",
      );
    }
    await scenario.deleteOne();
    await recordAudit(user.id, "scenario.deleted", "Scenario", scenario._id);
    res.status(204).end();
  });

  return router;
}
