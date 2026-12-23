import { Router } from "express";
import rateLimit from "express-rate-limit";
import { HttpError } from "../lib/errors.js";
import { requireAuth, requireRole } from "../middleware/auth.js";
import { validateScenarioInput } from "../services/scenarioValidation.js";
import {
  simulatorClient,
  type SimulatorClient,
} from "../services/simulatorClient.js";

const VALID_MODULES = new Set([
  "invariants",
  "demand",
  "assignment",
  "signals",
  "flood2d",
  "resilience",
  "monte_carlo",
  "metrics",
  "nsga2",
  "mms",
  "stackelberg",
  "sir",
  "coupled_demand",
  "multirate",
  "equilibrium",
  "chemistry",
  "assimilation",
  "shallowwater",
  "power_dispatch",
  "max_pressure",
  "viability2d",
  "shield",
  "multirate_coupled",
  "shallowwater2d",
  "urban_flood2d",
  "swe2d",
  "identifiability",
  "flood_assimilation",
  "safecontrol",
  "airquality",
  "pump_lp",
  "si",
  "rgcn",
  "sectorpack",
  "invariant_extras",
]);

function validateModules(value: unknown): string[] {
  if (
    !Array.isArray(value) ||
    value.length === 0 ||
    value.length > VALID_MODULES.size ||
    value.some((m) => typeof m !== "string" || !VALID_MODULES.has(m)) ||
    new Set(value).size !== value.length
  ) {
    throw new HttpError(
      422,
      "VALIDATION_FAILED",
      `modules must be a non-empty list of unique names from: ${[...VALID_MODULES].join(", ")}.`,
    );
  }
  return value as string[];
}

function validateParams(value: unknown): Record<string, unknown> {
  if (value === undefined || value === null) return {};
  if (typeof value !== "object" || Array.isArray(value)) {
    throw new HttpError(422, "VALIDATION_FAILED", "params must be an object.");
  }
  return value as Record<string, unknown>;
}

export function createAnalysisRouter(engine: SimulatorClient = simulatorClient) {
  const router = Router();
  const analysisLimiter = rateLimit({
    windowMs: 60 * 1000,
    limit: 10,
    standardHeaders: true,
    legacyHeaders: false,
    keyGenerator: (_req, res) => res.locals.user!.id, // per user (mounted after requireAuth)
    handler: (_req, _res, next) => {
      next(new HttpError(429, "ANALYSIS_RATE_LIMITED", "Too many analysis requests. Try again later."));
    },
  });

  router.post("/", requireAuth, requireRole("analyst", "admin"), analysisLimiter, async (req, res) => {
    const user = res.locals.user;
    if (!user) throw new HttpError(401, "AUTH_REQUIRED", "Please sign in.");
    const body = req.body;
    if (typeof body !== "object" || body === null || Array.isArray(body)) {
      throw new HttpError(422, "VALIDATION_FAILED", "Request body must be an object.");
    }
    const allowed = new Set(["inputs", "modules", "params"]);
    const unknown = Object.keys(body).filter((key) => !allowed.has(key));
    if (unknown.length > 0) {
      throw new HttpError(422, "VALIDATION_FAILED", `Unknown field(s): ${unknown.join(", ")}.`);
    }
    const inputs = validateScenarioInput(body.inputs);
    const modules = validateModules(body.modules);
    const params = validateParams(body.params);
    const result = await engine.analysis({ scenario: inputs, modules, params });
    res.status(200).json(result);
  });

  return router;
}
