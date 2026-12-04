import mongoose from "mongoose";
import {
  HydratedDocument,
  Schema,
  Types,
  type Model,
} from "mongoose";

export interface IdpParameters {
  a: number;
  b: number;
  c: number;
  block_minutes: number;
}

export type NodeControl =
  | { mode: "stop"; stop_factor: number }
  | {
      mode: "signal";
      signal_mode: "average";
      green_ratio_by_link: Record<string, number>;
    }
  | {
      mode: "signal";
      signal_mode: "explicit";
      cycle_seconds: number;
      offset_seconds: number;
      green_windows_by_link: Record<string, [number, number][]>;
    };

export interface ScenarioInput {
  seed: number;
  duration_minutes: number;
  demand_pcu_per_hour: number;
  closed_link_id: string | null;
  micro_link_id: string | null;
  node_controls?: Record<string, NodeControl>;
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

export interface ScenarioFields {
  name: string;
  description: string;
  ownerId: Types.ObjectId;
  inputs: ScenarioInput;
  createdAt?: Date;
  updatedAt?: Date;
}

export type ScenarioDocument = HydratedDocument<ScenarioFields>;

const idfParametersSchema = new Schema<IdpParameters>(
  {
    a: { type: Number, required: true },
    b: { type: Number, required: true },
    c: { type: Number, required: true },
    block_minutes: { type: Number, required: true },
  },
  { _id: false, strict: true },
);

const scenarioInputSchema = new Schema<ScenarioInput>(
  {
    seed: { type: Number, required: true },
    duration_minutes: { type: Number, required: true },
    demand_pcu_per_hour: { type: Number, required: true },
    closed_link_id: { type: String, default: null },
    micro_link_id: { type: String, default: null, maxlength: 80 },
    node_controls: { type: Schema.Types.Mixed, default: {} },
    demand_reduction_percent: { type: Number, required: true },
    rainfall_intensity_mm_per_hour: { type: Number, required: true },
    curve_number: { type: Number, required: true },
    rainfall_profile: {
      type: String,
      enum: ["uniform", "idf_alternating_block", "custom_series"],
      required: true,
    },
    idf_parameters: { type: idfParametersSchema, default: null },
    rainfall_series: { type: [Number], default: null },
    rainfall_ingest_id: { type: String, default: null, maxlength: 64 },
    couple_flood_to_traffic: { type: Boolean, required: true },
    edge_depth_mode: {
      type: String,
      enum: ["max", "length_weighted"],
      required: true,
    },
    enable_pumps: { type: Boolean, required: true },
  },
  { _id: false, strict: true },
);

const scenarioSchema = new Schema<ScenarioFields>(
  {
    name: { type: String, required: true, trim: true, maxlength: 120 },
    description: { type: String, default: "", trim: true, maxlength: 1000 },
    ownerId: {
      type: Schema.Types.ObjectId,
      ref: "User",
      required: true,
      index: true,
    },
    inputs: { type: scenarioInputSchema, required: true },
  },
  { timestamps: true, strict: true },
);

scenarioSchema.index({ ownerId: 1, updatedAt: -1 });

export const ScenarioModel: Model<ScenarioFields> =
  (mongoose.models.Scenario as Model<ScenarioFields> | undefined) ??
  mongoose.model<ScenarioFields>("Scenario", scenarioSchema);
