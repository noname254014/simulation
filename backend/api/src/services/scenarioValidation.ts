import { HttpError } from "../lib/errors.js";
import type { IdpParameters, ScenarioInput } from "../models/Scenario.js";

const allowedFields = new Set([
  "seed",
  "duration_minutes",
  "demand_pcu_per_hour",
  "closed_link_id",
  "demand_reduction_percent",
  "rainfall_intensity_mm_per_hour",
  "curve_number",
  "rainfall_profile",
  "idf_parameters",
  "couple_flood_to_traffic",
  "edge_depth_mode",
  "enable_pumps",
]);

function objectValue(value: unknown, name: string): Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new HttpError(422, "VALIDATION_FAILED", `${name} must be an object.`);
  }
  return value as Record<string, unknown>;
}

function numberValue(
  value: unknown,
  name: string,
  minimum: number,
  maximum: number,
  integer = false,
): number {
  if (
    typeof value !== "number" ||
    !Number.isFinite(value) ||
    value < minimum ||
    value > maximum ||
    (integer && !Number.isInteger(value))
  ) {
    throw new HttpError(
      422,
      "VALIDATION_FAILED",
      `${name} must be a ${integer ? "whole number" : "finite number"} from ${minimum} to ${maximum}.`,
    );
  }
  return value;
}

function booleanValue(value: unknown, name: string, defaultValue: boolean): boolean {
  if (value === undefined) return defaultValue;
  if (typeof value !== "boolean") {
    throw new HttpError(422, "VALIDATION_FAILED", `${name} must be a boolean.`);
  }
  return value;
}

function idfParameters(
  value: unknown,
  durationMinutes: number,
  profile: ScenarioInput["rainfall_profile"],
): IdpParameters | null {
  if (profile !== "idf_alternating_block") {
    if (value !== undefined && value !== null) {
      throw new HttpError(
        422,
        "VALIDATION_FAILED",
        "idf_parameters are only accepted for the IDF alternating-block profile.",
      );
    }
    return null;
  }

  const raw =
    value === undefined || value === null
      ? { a: 1500, b: 15, c: 0.75, block_minutes: 10 }
      : objectValue(value, "idf_parameters");
  const parameters = {
    a: numberValue(raw.a, "idf_parameters.a", Number.MIN_VALUE, Number.MAX_VALUE),
    b: numberValue(raw.b, "idf_parameters.b", 0, Number.MAX_VALUE),
    c: numberValue(raw.c, "idf_parameters.c", Number.MIN_VALUE, Number.MAX_VALUE),
    block_minutes: numberValue(
      raw.block_minutes,
      "idf_parameters.block_minutes",
      1,
      durationMinutes,
      true,
    ),
  };
  if (durationMinutes % parameters.block_minutes !== 0) {
    throw new HttpError(
      422,
      "VALIDATION_FAILED",
      "idf_parameters.block_minutes must divide duration_minutes.",
    );
  }
  return parameters;
}

export function validateScenarioInput(value: unknown): ScenarioInput {
  const raw = objectValue(value, "inputs");
  const unknownFields = Object.keys(raw).filter((key) => !allowedFields.has(key));
  if (unknownFields.length > 0) {
    throw new HttpError(
      422,
      "VALIDATION_FAILED",
      `Unknown scenario field(s): ${unknownFields.join(", ")}.`,
    );
  }

  const durationMinutes = numberValue(
    raw.duration_minutes,
    "duration_minutes",
    5,
    120,
    true,
  );
  const profile =
    raw.rainfall_profile === undefined ? "uniform" : raw.rainfall_profile;
  if (profile !== "uniform" && profile !== "idf_alternating_block") {
    throw new HttpError(
      422,
      "VALIDATION_FAILED",
      "rainfall_profile must be uniform or idf_alternating_block.",
    );
  }

  const closedLinkId =
    raw.closed_link_id === undefined ? null : raw.closed_link_id;
  if (
    closedLinkId !== null &&
    (typeof closedLinkId !== "string" || closedLinkId.length > 80)
  ) {
    throw new HttpError(
      422,
      "VALIDATION_FAILED",
      "closed_link_id must be a link identifier or null.",
    );
  }

  const edgeDepthMode =
    raw.edge_depth_mode === undefined ? "max" : raw.edge_depth_mode;
  if (edgeDepthMode !== "max" && edgeDepthMode !== "length_weighted") {
    throw new HttpError(
      422,
      "VALIDATION_FAILED",
      "edge_depth_mode must be max or length_weighted.",
    );
  }

  return {
    seed: numberValue(raw.seed, "seed", 0, 2 ** 31 - 1, true),
    duration_minutes: durationMinutes,
    demand_pcu_per_hour: numberValue(
      raw.demand_pcu_per_hour,
      "demand_pcu_per_hour",
      0,
      5000,
    ),
    closed_link_id: closedLinkId,
    demand_reduction_percent: numberValue(
      raw.demand_reduction_percent ?? 0,
      "demand_reduction_percent",
      0,
      30,
    ),
    rainfall_intensity_mm_per_hour: numberValue(
      raw.rainfall_intensity_mm_per_hour ?? 0,
      "rainfall_intensity_mm_per_hour",
      0,
      500,
    ),
    curve_number: numberValue(raw.curve_number ?? 90, "curve_number", 30, 100),
    rainfall_profile: profile,
    idf_parameters: idfParameters(
      raw.idf_parameters,
      durationMinutes,
      profile,
    ),
    couple_flood_to_traffic: booleanValue(
      raw.couple_flood_to_traffic,
      "couple_flood_to_traffic",
      false,
    ),
    edge_depth_mode: edgeDepthMode,
    enable_pumps: booleanValue(raw.enable_pumps, "enable_pumps", false),
  };
}
