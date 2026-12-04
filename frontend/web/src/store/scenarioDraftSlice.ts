import { createSlice, type PayloadAction } from "@reduxjs/toolkit";
import type { ScenarioInput } from "../api/types";

export interface ScenarioDraftState {
  name: string;
  description: string;
  inputs: ScenarioInput;
}

const initialState: ScenarioDraftState = {
  name: "Kịch bản mưa giờ cao điểm",
  description: "",
  inputs: {
    seed: 2026,
    duration_minutes: 30,
    demand_pcu_per_hour: 2400,
    closed_link_id: null,
    micro_link_id: null,
    demand_reduction_percent: 15,
    rainfall_intensity_mm_per_hour: 60,
    curve_number: 90,
    rainfall_profile: "uniform",
    idf_parameters: null,
    couple_flood_to_traffic: false,
    edge_depth_mode: "max",
    enable_pumps: false,
  },
};

const scenarioDraftSlice = createSlice({
  name: "scenarioDraft",
  initialState,
  reducers: {
    updateDraft(state, action: PayloadAction<Partial<ScenarioDraftState>>) {
      Object.assign(state, action.payload);
    },
    replaceDraft(_state, action: PayloadAction<ScenarioDraftState>) {
      return action.payload;
    },
    resetDraft() {
      return initialState;
    },
  },
});

export const { updateDraft, replaceDraft, resetDraft } =
  scenarioDraftSlice.actions;
export default scenarioDraftSlice.reducer;
