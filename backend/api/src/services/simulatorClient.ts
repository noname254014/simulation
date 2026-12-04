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

function isLinkSeries(value: unknown): boolean {
  return (
    Array.isArray(value) &&
    value.every(
      (point) =>
        isRecord(point) &&
        typeof point.minute === "number" &&
        Number.isFinite(point.minute) &&
        Array.isArray(point.links) &&
        point.links.every(
          (link) =>
            isRecord(link) &&
            typeof link.id === "string" &&
            typeof link.closed === "boolean" &&
            [
              "density_pcu_per_km_per_lane",
              "congestion_ratio",
              "congested_length_m",
              "average_speed_kmh",
              "flow_pcu_per_hour",
              "capacity_factor",
              "speed_factor",
            ].every(
              (field) =>
                typeof link[field] === "number" &&
                Number.isFinite(link[field]),
            ),
        ),
    )
  );
}

function isSeriesPoint(value: unknown): boolean {
  if (!isRecord(value)) return false;
  const scalars = [
    "minute",
    "vehicles_in_network",
    "origin_queue_pcu",
    "average_speed_kmh",
  ];
  if (
    !scalars.every(
      (field) => typeof value[field] === "number" && Number.isFinite(value[field]),
    )
  ) {
    return false;
  }
  // Optional per-link telemetry added by the engine (batch-15/16):
  // link_speeds_kmh / link_cells_counts are objects, not scalars.
  for (const field of ["link_speeds_kmh", "link_cells_counts"] as const) {
    const nested = value[field];
    if (
      nested !== undefined &&
      (!isRecord(nested) ||
        !Object.values(nested).every(
          (entry) =>
            typeof entry === "number" ||
            (Array.isArray(entry) &&
              entry.every((v) => typeof v === "number" && Number.isFinite(v))),
        ))
    ) {
      return false;
    }
  }
  return true;
}

function isTrafficResult(value: unknown): value is TrafficResult {
  if (!isRecord(value) || !isRecord(value.metrics)) return false;
  return (
    typeof value.output_sha256 === "string" &&
    Object.values(value.metrics).every(
      (metric) => typeof metric === "number" && Number.isFinite(metric),
    ) &&
    Array.isArray(value.series) &&
    value.series.every(isSeriesPoint) &&
    (value.link_series === undefined || isLinkSeries(value.link_series)) &&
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
    (value.micro_link_id === null || typeof value.micro_link_id === "string") &&
    typeof value.demand_reduction_percent === "number" &&
    typeof value.rainfall_intensity_mm_per_hour === "number" &&
    typeof value.curve_number === "number" &&
    (value.rainfall_profile === "uniform" ||
      value.rainfall_profile === "idf_alternating_block" ||
      value.rainfall_profile === "custom_series") &&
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
    typeof value.flood_lite.max_depth_m === "number" &&
    typeof value.flood_lite.cumulative_runoff_volume_m3 === "number" &&
    typeof value.flood_lite.cumulative_pumped_volume_m3 === "number" &&
    typeof value.flood_lite.mass_balance_error_m3 === "number" &&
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
