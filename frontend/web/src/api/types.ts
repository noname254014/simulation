export type UserRole = "viewer" | "analyst" | "admin";

export interface AppUser {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  createdAt: string;
}

export interface IdpParameters {
  a: number;
  b: number;
  c: number;
  block_minutes: number;
}

export interface ScenarioInput {
  seed: number;
  duration_minutes: number;
  demand_pcu_per_hour: number;
  closed_link_id: string | null;
  micro_link_id: string | null;
  demand_reduction_percent: number;
  rainfall_intensity_mm_per_hour: number;
  curve_number: number;
  rainfall_profile: "uniform" | "idf_alternating_block" | "custom_series";
  idf_parameters: IdpParameters | null;
  rainfall_series?: number[] | null;
  rainfall_ingest_id?: string | null;
  couple_flood_to_traffic: boolean;
  edge_depth_mode: "max" | "length_weighted";
  enable_pumps: boolean;
}

export interface Scenario {
  id: string;
  name: string;
  description: string;
  ownerId: string;
  inputs: ScenarioInput;
  createdAt: string;
  updatedAt: string;
}

export interface TrafficPoint {
  minute: number;
  vehicles_in_network: number;
  origin_queue_pcu: number;
  average_speed_kmh: number;
  link_speeds_kmh?: Record<string, number>;
  link_cells_counts?: Record<string, number[]>;
}

export interface TrafficMetrics {
  total_system_time_pcu_hours: number;
  delay_pcu_hours: number;
  average_speed_kmh: number;
  entered_pcu: number;
  exited_pcu: number;
  remaining_pcu: number;
  mass_balance_error_pcu: number;
  [key: string]: number;
}

export interface TrafficLinkResult {
  id: string;
  name?: string;
  closed?: boolean;
  congestion_ratio?: number;
  congested_length_m?: number;
  average_speed_kmh?: number;
  capacity_factor?: number;
  speed_factor?: number;
  model?: string;
  [key: string]: unknown;
}

export interface TrafficLinkState extends TrafficLinkResult {
  id: string;
  closed: boolean;
  density_pcu_per_km_per_lane: number;
  congestion_ratio: number;
  congested_length_m: number;
  average_speed_kmh: number;
  flow_pcu_per_hour: number;
  capacity_factor: number;
  speed_factor: number;
}

export interface TrafficLinkFrame {
  minute: number;
  links: TrafficLinkState[];
}

export interface TrafficResult {
  metrics: TrafficMetrics;
  series: TrafficPoint[];
  links?: TrafficLinkResult[];
  link_series?: TrafficLinkFrame[];
  output_sha256: string;
  validity: { status: string; message: string };
}

export interface FloodPoint {
  minute: number;
  rainfall_depth_mm: number;
  runoff_volume_m3: number;
  storage_volume_m3: number;
  max_depth_m: number;
  depths_m: number[];
}

export interface EngineResult {
  run_id: string;
  scenario: ScenarioInput;
  baseline: TrafficResult;
  alternative: TrafficResult | null;
  flood_lite: {
    max_depth_m: number;
    cumulative_runoff_volume_m3: number;
    cumulative_pumped_volume_m3: number;
    mass_balance_error_m3: number;
    series: FloodPoint[];
    validity: { status: string; message: string };
  };
  intervention: { type: string; value_percent: number; description: string };
  impact?: Record<string, unknown>;
}

export interface SimulationRun {
  id: string;
  scenarioId: string;
  scenarioSnapshot: ScenarioInput;
  result: EngineResult;
  createdAt: string;
}

export interface ViewerMapPoint {
  x_m: number;
  y_m: number;
  lat: number;
  lon: number;
}

export interface ViewerMapData {
  map_id: string;
  description: string;
  crs: string;
  anchor: { lat: number; lon: number; label: string };
  nodes: Record<string, ViewerMapPoint>;
  links: Array<{
    id: string;
    from_node: string;
    to_node: string;
    polyline_m: Array<[number, number]>;
    points: ViewerMapPoint[];
  }>;
  cells: Array<ViewerMapPoint & { footprint_m: number }>;
  vertical_exaggeration?: { water_depth_m_to_scene: number; note: string };
  provenance?: string;
}

export interface NetworkData {
  dataset_id: string;
  dataset_sha256: string;
  description: string;
  links: Array<{
    id: string;
    name: string;
    length_m: number;
    lanes: number;
    capacity_pcu_per_hour_per_lane: number;
    free_speed_mps: number;
  }>;
  nodes: Array<{ id: string; type: string }>;
  viewer_map?: ViewerMapData;
}

export interface BasinData {
  basin_id: string;
  description?: string;
  cells: Array<{ id: string; area_m2: number; downstream?: string | null }>;
}

export interface ProblemResponse {
  type: string;
  title: string;
  status: number;
  detail: string;
  code: string;
}

export type AnalysisModuleName =
  | "invariants"
  | "demand"
  | "assignment"
  | "signals"
  | "flood2d"
  | "resilience"
  | "monte_carlo"
  | "metrics"
  | "nsga2"
  | "mms"
  | "stackelberg"
  | "sir"
  | "coupled_demand"
  | "metro"
  | "microscopic"
  | "micro_macro"
  | "multirate"
  | "equilibrium"
  | "chemistry"
  | "assimilation"
  | "shallowwater"
  | "power_dispatch"
  | "liion_battery"
  | "max_pressure"
  | "viability2d"
  | "shield"
  | "multirate_coupled"
  | "shallowwater2d"
  | "identifiability"
  | "flood_assimilation"
  | "safecontrol"
  | "airquality"
  | "pump_lp"
  | "si"
  | "rgcn"
  | "sectorpack"
  | "invariant_extras"
  | "probe_check"
  | "waternet"
  | "hazard";

export interface AnalysisResponse {
  run_id: string;
  scenario: ScenarioInput;
  modules_run: AnalysisModuleName[];
  module_errors: Record<string, string>;
  baseline_metrics: Record<string, number>;
  analyses: Record<string, unknown>;
  validity: { status: string; message: string };
}
