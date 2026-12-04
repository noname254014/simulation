import { HttpError } from "../lib/errors.js";
import type { IdpParameters, NodeControl, ScenarioInput } from "../models/Scenario.js";

const allowedFields = new Set([
  "seed",
  "duration_minutes",
  "demand_pcu_per_hour",
  "closed_link_id",
  "micro_link_id",
  "node_controls",
  "demand_reduction_percent",
  "rainfall_intensity_mm_per_hour",
  "curve_number",
  "rainfall_profile",
  "idf_parameters",
  "rainfall_series",
  "rainfall_ingest_id",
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

const incomingLinksByNode: Record<string, string[]> = {
  "junction-01": ["edge-01"],
  "junction-02": ["edge-02"],
  "junction-03": ["edge-03"],
};
const microBoundaryNodes: Record<string, string[]> = {
  "edge-02": ["junction-01", "junction-02"],
  "edge-03": ["junction-02", "junction-03"],
};

function exactFields(
  raw: Record<string, unknown>,
  allowed: string[],
  name: string,
): void {
  const unknown = Object.keys(raw).filter((key) => !allowed.includes(key));
  if (unknown.length > 0) {
    throw new HttpError(422, "VALIDATION_FAILED", `${name} contains unknown field(s): ${unknown.join(", ")}.`);
  }
}

function nodeControlsValue(
  value: unknown,
  microLinkId: string | null,
): Record<string, NodeControl> {
  if (value === undefined || value === null) return {};
  const raw = objectValue(value, "node_controls");
  const result: Record<string, NodeControl> = {};
  for (const [nodeId, valueAtNode] of Object.entries(raw)) {
    const incomingLinks = incomingLinksByNode[nodeId];
    if (!incomingLinks) {
      throw new HttpError(422, "VALIDATION_FAILED", `Unknown node_controls junction: ${nodeId}.`);
    }
    if (microLinkId && (microBoundaryNodes[microLinkId] ?? []).includes(nodeId)) {
      throw new HttpError(422, "VALIDATION_FAILED", `node_controls.${nodeId} cannot control a micro_link_id boundary.`);
    }
    const control = objectValue(valueAtNode, `node_controls.${nodeId}`);
    if (control.mode === "stop") {
      exactFields(control, ["mode", "stop_factor"], `node_controls.${nodeId}`);
      result[nodeId] = {
        mode: "stop",
        stop_factor: numberValue(
          control.stop_factor === undefined ? 0.55 : control.stop_factor,
          `node_controls.${nodeId}.stop_factor`,
          0,
          1,
        ),
      };
      continue;
    }
    if (control.mode !== "signal") {
      throw new HttpError(422, "VALIDATION_FAILED", `node_controls.${nodeId}.mode must be stop or signal.`);
    }
    if (control.signal_mode === "average") {
      exactFields(
        control,
        ["mode", "signal_mode", "green_ratio_by_link"],
        `node_controls.${nodeId}`,
      );
      const ratios = objectValue(
        control.green_ratio_by_link,
        `node_controls.${nodeId}.green_ratio_by_link`,
      );
      if (
        Object.keys(ratios).length !== incomingLinks.length ||
        incomingLinks.some((linkId) => !(linkId in ratios))
      ) {
        throw new HttpError(422, "VALIDATION_FAILED", `node_controls.${nodeId}.green_ratio_by_link must cover every incoming link.`);
      }
      const normalized: Record<string, number> = {};
      for (const linkId of incomingLinks) {
        normalized[linkId] = numberValue(
          ratios[linkId],
          `node_controls.${nodeId}.green_ratio_by_link.${linkId}`,
          0,
          1,
        );
      }
      result[nodeId] = {
        mode: "signal",
        signal_mode: "average",
        green_ratio_by_link: normalized,
      };
      continue;
    }
    if (control.signal_mode !== "explicit") {
      throw new HttpError(422, "VALIDATION_FAILED", `node_controls.${nodeId}.signal_mode must be average or explicit.`);
    }
    exactFields(
      control,
      ["mode", "signal_mode", "cycle_seconds", "offset_seconds", "green_windows_by_link"],
      `node_controls.${nodeId}`,
    );
    const cycle = numberValue(
      control.cycle_seconds,
      `node_controls.${nodeId}.cycle_seconds`,
      1,
      3600,
    );
    const offset = numberValue(
      control.offset_seconds === undefined ? 0 : control.offset_seconds,
      `node_controls.${nodeId}.offset_seconds`,
      0,
      cycle,
    );
    const windowsRaw = objectValue(
      control.green_windows_by_link,
      `node_controls.${nodeId}.green_windows_by_link`,
    );
    if (
      Object.keys(windowsRaw).length !== incomingLinks.length ||
      incomingLinks.some((linkId) => !(linkId in windowsRaw))
    ) {
      throw new HttpError(422, "VALIDATION_FAILED", `node_controls.${nodeId}.green_windows_by_link must cover every incoming link.`);
    }
    const windows: Record<string, [number, number][]> = {};
    for (const linkId of incomingLinks) {
      const rawIntervals = windowsRaw[linkId];
      if (!Array.isArray(rawIntervals) || rawIntervals.length > 64) {
        throw new HttpError(422, "VALIDATION_FAILED", `node_controls.${nodeId}.green_windows_by_link.${linkId} must contain at most 64 intervals.`);
      }
      let previousEnd = 0;
      windows[linkId] = rawIntervals.map((interval, index) => {
        if (!Array.isArray(interval) || interval.length !== 2) {
          throw new HttpError(422, "VALIDATION_FAILED", `node_controls.${nodeId}.green_windows_by_link.${linkId}[${index}] must be [start,end].`);
        }
        const start = numberValue(interval[0], `node_controls.${nodeId}.green_windows_by_link.${linkId}[${index}][0]`, 0, cycle);
        const end = numberValue(interval[1], `node_controls.${nodeId}.green_windows_by_link.${linkId}[${index}][1]`, 0, cycle);
        if (start < previousEnd || end <= start) {
          throw new HttpError(422, "VALIDATION_FAILED", `node_controls.${nodeId} green intervals must be sorted, disjoint, and within the cycle.`);
        }
        previousEnd = end;
        return [start, end] as [number, number];
      });
    }
    result[nodeId] = {
      mode: "signal",
      signal_mode: "explicit",
      cycle_seconds: cycle,
      offset_seconds: offset,
      green_windows_by_link: windows,
    };
  }
  return result;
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
  if (
    profile !== "uniform" &&
    profile !== "idf_alternating_block" &&
    profile !== "custom_series"
  ) {
    throw new HttpError(
      422,
      "VALIDATION_FAILED",
      "rainfall_profile must be uniform, idf_alternating_block or custom_series.",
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

  const microLinkId = raw.micro_link_id === undefined ? null : raw.micro_link_id;
  if (microLinkId !== null && (typeof microLinkId !== "string" || microLinkId.length > 80)) {
    throw new HttpError(
      422,
      "VALIDATION_FAILED",
      "micro_link_id must be an interior network link identifier or null.",
    );
  }
  if (microLinkId !== null && microLinkId !== "edge-02" && microLinkId !== "edge-03") {
    throw new HttpError(
      422,
      "VALIDATION_FAILED",
      "micro_link_id must identify an interior link in the current demo network.",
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

  const rainfallSeries =
    raw.rainfall_series === undefined || raw.rainfall_series === null
      ? null
      : raw.rainfall_series;
  const rainfallIngestId =
    raw.rainfall_ingest_id === undefined || raw.rainfall_ingest_id === null
      ? null
      : raw.rainfall_ingest_id;
  if (profile === "custom_series") {
    const hasSeries = rainfallSeries !== null;
    const hasIngest = rainfallIngestId !== null;
    if (hasSeries === hasIngest) {
      throw new HttpError(
        422,
        "VALIDATION_FAILED",
        "custom_series requires exactly one of rainfall_series or rainfall_ingest_id.",
      );
    }
    if (hasSeries) {
      if (
        !Array.isArray(rainfallSeries) ||
        rainfallSeries.length !== durationMinutes ||
        rainfallSeries.some(
          (v) =>
            typeof v !== "number" ||
            !Number.isFinite(v) ||
            v < 0 ||
            v > 50,
        )
      ) {
        throw new HttpError(
          422,
          "VALIDATION_FAILED",
          `rainfall_series must be ${durationMinutes} finite depths in [0, 50] mm/min.`,
        );
      }
    } else if (
      typeof rainfallIngestId !== "string" ||
      !/^[0-9a-f]{16}$/.test(rainfallIngestId)
    ) {
      throw new HttpError(
        422,
        "VALIDATION_FAILED",
        "rainfall_ingest_id must be a 16-char hex ingest_id from POST /internal/v1/ingest.",
      );
    }
  } else if (rainfallSeries !== null || rainfallIngestId !== null) {
    throw new HttpError(
      422,
      "VALIDATION_FAILED",
      "rainfall_series/rainfall_ingest_id are only accepted for custom_series.",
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
    micro_link_id: microLinkId,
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
    rainfall_series: rainfallSeries as number[] | null,
    rainfall_ingest_id: rainfallIngestId as string | null,
    couple_flood_to_traffic: booleanValue(
      raw.couple_flood_to_traffic,
      "couple_flood_to_traffic",
      false,
    ),
    edge_depth_mode: edgeDepthMode,
    enable_pumps: booleanValue(raw.enable_pumps, "enable_pumps", false),
    node_controls: nodeControlsValue(raw.node_controls, microLinkId),
  };
}
