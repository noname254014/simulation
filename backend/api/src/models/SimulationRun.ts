import mongoose from "mongoose";
import {
  HydratedDocument,
  Schema,
  Types,
  type Model,
} from "mongoose";
import type { ScenarioInput } from "./Scenario.js";

export interface EngineMetrics {
  total_system_time_pcu_hours: number;
  delay_pcu_hours: number;
  average_speed_kmh: number;
  entered_pcu: number;
  exited_pcu: number;
  remaining_pcu: number;
  mass_balance_error_pcu: number;
  [key: string]: number;
}

export interface TrafficCellState {
  id: string;
  link_id: string;
  cell_index: number;
  position_m: number;
  length_m: number;
  count_pcu: number;
  density_pcu_per_km_per_lane: number;
  critical_density_pcu_per_km_per_lane: number;
  jam_density_pcu_per_km_per_lane: number;
  speed_kmh: number;
  capacity_factor: number;
  speed_factor: number;
  storage_pcu: number;
  occupancy_ratio: number;
}

export interface TrafficSeriesPoint {
  minute: number;
  vehicles_in_network: number;
  origin_queue_pcu: number;
  average_speed_kmh: number;
  cell_states?: TrafficCellState[];
  [key: string]: unknown;
}

export interface TrafficResult {
  metrics: EngineMetrics;
  series: TrafficSeriesPoint[];
  output_sha256: string;
  [key: string]: unknown;
}

export interface EngineResult {
  run_id: string;
  scenario: ScenarioInput;
  baseline: TrafficResult;
  alternative: TrafficResult | null;
  flood_lite: Record<string, unknown>;
  intervention: Record<string, unknown>;
  [key: string]: unknown;
}

export interface SimulationRunFields {
  ownerId: Types.ObjectId;
  scenarioId: Types.ObjectId;
  scenarioSnapshot: ScenarioInput;
  result: EngineResult;
  createdAt?: Date;
}

export type SimulationRunDocument = HydratedDocument<SimulationRunFields>;

const simulationRunSchema = new Schema<SimulationRunFields>(
  {
    ownerId: {
      type: Schema.Types.ObjectId,
      ref: "User",
      required: true,
      index: true,
    },
    scenarioId: {
      type: Schema.Types.ObjectId,
      ref: "Scenario",
      required: true,
      index: true,
    },
    scenarioSnapshot: { type: Schema.Types.Mixed, required: true },
    result: { type: Schema.Types.Mixed, required: true },
  },
  { timestamps: true, strict: true },
);

simulationRunSchema.index({ ownerId: 1, createdAt: -1 });

export const SimulationRunModel: Model<SimulationRunFields> =
  (mongoose.models.SimulationRun as Model<SimulationRunFields> | undefined) ??
  mongoose.model<SimulationRunFields>("SimulationRun", simulationRunSchema);
