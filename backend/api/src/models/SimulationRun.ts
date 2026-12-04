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

export interface TrafficLinkState {
  id: string;
  closed: boolean;
  density_pcu_per_km_per_lane: number;
  congestion_ratio: number;
  congested_length_m: number;
  average_speed_kmh: number;
  flow_pcu_per_hour: number;
  capacity_factor: number;
  speed_factor: number;
  model?: string;
}

export interface TrafficLinkFrame {
  minute: number;
  links: TrafficLinkState[];
}

export interface TrafficResult {
  metrics: EngineMetrics;
  series: Array<Record<string, unknown>>;
  link_series?: TrafficLinkFrame[];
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
