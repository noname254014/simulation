import { HttpError } from "../lib/errors.js";
import type { ScenarioInput } from "../models/Scenario.js";
import type {
  EngineResult,
  TrafficResult,
} from "../models/SimulationRun.js";

const simulatorBaseUrl =
  process.env.HCOS_SIMULATOR_URL ?? "http://127.0.0.1:8000";
const simulatorToken = process.env.HCOS_SIMULATOR_TOKEN;

async function readJson(response: Response): Promise<unknown> {
  const contentType = response.headers.get("content-type") ?? "";
  if (!contentType.includes("application/json")) {
    throw new HttpError(503, "SIMULATOR_UNAVAILABLE", "Simulator returned an invalid response.");
  }
  try {
    return await response.json();
  } catch {
    throw new HttpError(503, "SIMULATOR_UNAVAILABLE", "Simulator returned invalid JSON.");
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function isTrafficCellState(value: unknown): boolean {
  if (!isRecord(value)) return false;
  return (
    typeof value.id === "string" && value.id.length > 0 &&
    typeof value.link_id === "string" && value.link_id.length > 0 &&
    [
      "cell_index",
      "position_m",
      "length_m",
      "count_pcu",
      "density_pcu_per_km_per_lane",
      "critical_density_pcu_per_km_per_lane",
      "jam_density_pcu_per_km_per_lane",
      "speed_kmh",
      "capacity_factor",
      "speed_factor",
      "storage_pcu",
      "occupancy_ratio",
    ].every((key) => isFiniteNumber(value[key])) &&
    Number.isInteger(value.cell_index as number) &&
    (value.cell_index as number) >= 0 &&
    (value.position_m as number) >= 0 &&
    (value.length_m as number) > 0 &&
    (value.count_pcu as number) >= 0 &&
    (value.density_pcu_per_km_per_lane as number) >= 0 &&
    (value.critical_density_pcu_per_km_per_lane as number) > 0 &&
    (value.jam_density_pcu_per_km_per_lane as number) > 0 &&
    (value.speed_kmh as number) >= 0 &&
    (value.capacity_factor as number) >= 0 &&
    (value.speed_factor as number) >= 0 &&
    (value.storage_pcu as number) > 0 &&
    (value.occupancy_ratio as number) >= 0 &&
    (value.occupancy_ratio as number) <= 1 + 1e-8 &&
    Math.abs(
      (value.occupancy_ratio as number) -
      Math.min(1, (value.count_pcu as number) / (value.storage_pcu as number)),
    ) <= 1e-8
  );
}

function isTrafficSeriesPoint(value: unknown): boolean {
  if (!isRecord(value)) return false;
  const minute = value.minute;
  const vehicles = value.vehicles_in_network;
  const queue = value.origin_queue_pcu;
  const speed = value.average_speed_kmh;
  if (
    !isFiniteNumber(minute) ||
    !isFiniteNumber(vehicles) ||
    !isFiniteNumber(queue) ||
    !isFiniteNumber(speed) ||
    minute < 0 || vehicles < 0 || queue < 0 || speed < 0
  ) return false;

  // Current simulator runs must carry a complete nested per-cell snapshot.
  // Historical documents are read from MongoDB through a separate path and
  // remain displayable with an explicit UI warning when this field is absent.
  if (!Array.isArray(value.cell_states) || value.cell_states.length === 0) return false;
  if (!value.cell_states.every(isTrafficCellState)) return false;
  const cells = value.cell_states as Array<Record<string, unknown>>;
  const ids = cells.map((cell) => cell.id);
  if (new Set(ids).size !== ids.length) return false;
  const cellTotal = cells.reduce((sum, cell) => sum + (cell.count_pcu as number), 0);
  return Math.abs(cellTotal - vehicles) <= 1e-9 * Math.max(1, vehicles);
}

function isTrafficResult(value: unknown): value is TrafficResult {
  if (!isRecord(value) || !isRecord(value.metrics)) return false;
  return (
    typeof value.output_sha256 === "string" &&
    Object.values(value.metrics).every(isFiniteNumber) &&
    Array.isArray(value.series) &&
    value.series.every(isTrafficSeriesPoint) &&
    isRecord(value.validity) &&
    typeof value.validity.status === "string" &&
    typeof value.validity.message === "string"
  );
}

function isScenarioInput(value: unknown): value is ScenarioInput {
  if (!isRecord(value)) return false;
  return (
    typeof value.seed === "number" &&
    typeof value.duration_minutes === "number" &&
    typeof value.demand_pcu_per_hour === "number" &&
    (value.closed_link_id === null || typeof value.closed_link_id === "string") &&
    typeof value.demand_reduction_percent === "number" &&
    typeof value.rainfall_intensity_mm_per_hour === "number" &&
    typeof value.curve_number === "number" &&
    (value.rainfall_profile === "uniform" ||
      value.rainfall_profile === "idf_alternating_block") &&
    (value.idf_parameters === null || isRecord(value.idf_parameters)) &&
    typeof value.couple_flood_to_traffic === "boolean" &&
    (value.edge_depth_mode === "max" ||
      value.edge_depth_mode === "length_weighted") &&
    typeof value.enable_pumps === "boolean"
  );
}

function isEngineResult(value: unknown): value is EngineResult {
  if (!isRecord(value) || !isRecord(value.flood_lite)) return false;
  return (
    typeof value.run_id === "string" &&
    isScenarioInput(value.scenario) &&
    isTrafficResult(value.baseline) &&
    (value.alternative === null || isTrafficResult(value.alternative)) &&
    Array.isArray(value.flood_lite.series) &&
    value.flood_lite.series.every(
      (point) =>
        isRecord(point) &&
        isFiniteNumber(point.minute) &&
        isFiniteNumber(point.max_depth_m) &&
        point.max_depth_m >= 0 &&
        Array.isArray(point.depths_m) &&
        point.depths_m.every((depth) => isFiniteNumber(depth) && depth >= 0),
    ) &&
    isFiniteNumber(value.flood_lite.max_depth_m) &&
    value.flood_lite.max_depth_m >= 0 &&
    isFiniteNumber(value.flood_lite.cumulative_runoff_volume_m3) &&
    value.flood_lite.cumulative_runoff_volume_m3 >= 0 &&
    isFiniteNumber(value.flood_lite.cumulative_pumped_volume_m3) &&
    value.flood_lite.cumulative_pumped_volume_m3 >= 0 &&
    isFiniteNumber(value.flood_lite.mass_balance_error_m3) &&
    isRecord(value.flood_lite.validity) &&
    typeof value.flood_lite.validity.status === "string" &&
    typeof value.flood_lite.validity.message === "string" &&
    isRecord(value.intervention) &&
    typeof value.intervention.type === "string" &&
    typeof value.intervention.value_percent === "number" &&
    typeof value.intervention.description === "string"
  );
}

function parseEngineResult(value: unknown): EngineResult {
  if (
    !isEngineResult(value)
  ) {
    throw new HttpError(
      503,
      "SIMULATOR_UNAVAILABLE",
      "Simulator returned an incomplete result.",
    );
  }
  return value;
}

async function request(
  path: string,
  options: RequestInit = {},
  internal = false,
): Promise<unknown> {
  if (internal && !simulatorToken) {
    throw new HttpError(
      503,
      "SIMULATOR_UNAVAILABLE",
      "Internal simulator access is not configured.",
    );
  }

  let response: Response;
  try {
    response = await fetch(new URL(path, simulatorBaseUrl), {
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...(internal ? { "X-HCOS-Simulator-Token": simulatorToken ?? "" } : {}),
        ...options.headers,
      },
      signal: AbortSignal.timeout(120_000),
    });
  } catch {
    throw new HttpError(
      503,
      "SIMULATOR_UNAVAILABLE",
      "The simulation engine is unavailable. Check that the local simulator service is running.",
    );
  }

  const body = await readJson(response);
  if (!response.ok) {
    const problem =
      typeof body === "object" && body !== null
        ? (body as { detail?: unknown; code?: unknown })
        : {};
    const detail =
      typeof problem.detail === "string"
        ? problem.detail
        : "Simulator rejected the request.";
    const code = typeof problem.code === "string" ? problem.code : "SIMULATOR_ERROR";
    throw new HttpError(response.status, code, detail);
  }
  return body;
}

export class SimulatorClient {
  async health(): Promise<{ status: string; service: string }> {
    const result = await request("/internal/v1/health", {}, true);
    if (
      !isRecord(result) ||
      typeof result.status !== "string" ||
      typeof result.service !== "string"
    ) {
      throw new HttpError(503, "SIMULATOR_UNAVAILABLE", "Simulator health response is invalid.");
    }
    return { status: result.status, service: result.service };
  }

  async validate(input: ScenarioInput): Promise<ScenarioInput> {
    await request(
      "/internal/v1/simulations/validate",
      { method: "POST", body: JSON.stringify(input) },
      true,
    );
    return input;
  }

  async run(input: ScenarioInput): Promise<EngineResult> {
    return parseEngineResult(await request(
      "/internal/v1/simulations/run",
      { method: "POST", body: JSON.stringify(input) },
      true,
    ));
  }

  async analysis(input: {
    scenario: ScenarioInput;
    modules: string[];
    params?: Record<string, unknown>;
  }): Promise<unknown> {
    const result = await request(
      "/internal/v1/analysis",
      { method: "POST", body: JSON.stringify(input) },
      true,
    );
    if (!isRecord(result) || !isRecord(result.analyses) || !isRecord(result.baseline_metrics)) {
      throw new HttpError(
        503,
        "SIMULATOR_UNAVAILABLE",
        "Simulator returned an incomplete analysis result.",
      );
    }
    return result;
  }

  async get(path: "/api/v1/network" | "/api/v1/basin" | "/api/v1/contracts"): Promise<unknown> {
    const internalPath = path.replace("/api/v1/", "/internal/v1/");
    return request(internalPath, {}, true);
  }
}

export const simulatorClient = new SimulatorClient();
