/** Data contract between the Python city runner (city_sim.py / hanoi_osm.py) and the viewer.  The viewer only maps these numbers. */

export interface RoadNode {
  id: string;
  xy: [number, number];
  control: "none" | "signal" | "stop";
}

export interface RoadLink {
  id: string;
  from_node: string;
  to_node: string;
  geometry: [number, number][];
  length_m: number;
  lanes: number;
  highway: string;
  name: string;
  free_speed_mps: number;
  /** OSM bridge: the deck is above the water, so flood depth underneath does not apply. */
  bridge?: boolean;
}

export interface SignalPlan {
  cycle_s: number;
  windows: Record<string, [number, number][]>;
  phases: Record<string, string>;
}

export interface MetroStation {
  id: number;
  name: string;
  xy: [number, number];
  s_m: number;
  snap_m: number;
}

export interface MetroLineData {
  id: string;
  name: string;
  ref: string;
  colour: string;
  polyline: [number, number][];
  length_m: number;
  stations: MetroStation[];
  profile: [number, number, "at-grade" | "elevated" | "underground"][];
}

export interface Building {
  id: number;
  xy: [number, number][];
  height_m: number;
  height_source: string;
  building: string;
  area_m2: number;
  name: string;
}

export interface CityBundle {
  schema: string;
  source: string;
  extent_m: [number, number, number, number];
  roads: { nodes: RoadNode[]; links: RoadLink[]; signal_plans: Record<string, SignalPlan> };
  metro: MetroLineData[];
  buildings: Building[];
  water: {
    areas: WaterArea[];
    lines: { id: number; xy: [number, number][]; name: string; kind: string }[];
  };
  /** Road ways as mapped (OSM bundles): drawn and rasterised in full even where the graph merges very short links. */
  streets?: Street[];
  /** Footways, paths, service alleys: picture only. */
  paths?: { id: number; xy: [number, number][]; kind: string }[];
  bridges?: { id: number; xy: [number, number][]; name: string; kind: "road" | "foot"; highway: string }[];
  meta: { counts: Record<string, number>; attribution?: string; osm_timestamp?: string; height_sources?: Record<string, number> };
}

export interface WaterArea {
  id: number;
  xy: [number, number][];
  name: string;
  /** Islands. */
  holes?: [number, number][][];
  /** river | lake | pond | basin | ... (absent in the synthetic fixture). */
  kind?: string;
}

export interface Street {
  id: number;
  xy: [number, number][]; // one-way streets are oriented in the direction of travel
  lanes: number; // per direction
  oneway: boolean;
  highway: string;
  name: string;
  bridge: boolean;
}

/** True for a bundle built from OpenStreetMap (real geography; elevation is still assumed). */
export function isOsmBundle(b: CityBundle): boolean {
  return b.source.startsWith("openstreetmap");
}

export interface TrainFrame {
  id: string;
  dir: number;
  s_m: number;
  v_mps: number;
  onboard: number;
  state: string;
}

export interface StationFrame {
  i: number;
  name: string;
  queue_pax: number;
  blocked: boolean;
  density_pax_m2: number;
  overloaded: boolean;
}

export interface MetroFrame {
  line: string;
  status: string;
  trains: TrainFrame[];
  stations: StationFrame[];
}

export interface ReplayFrame {
  t: number;
  kpi: Record<string, number>;
  flood: number;
  closed: string[];
  dark: string[];
  metro: MetroFrame[];
  weather: { rain_mm_h: number; wind_mps: number; overflow_m3_s: number };
  events: string[];
  ped_activity: number;
}

export interface ScenarioEvent {
  type: string;
  t0_s: number;
  t1_s: number;
  label?: string;
}

export interface ReplayLink {
  id: string;
  c0: number;
  n: number;
  length_m: number;
  lanes: number;
  storage_pcu: number;
  free_speed_kmh: number;
}

export interface Replay {
  schema: string;
  scenario: { id: string; name: string; description: string; duration_s: number; events: ScenarioEvent[] };
  synthetic: boolean;
  city_source: string;
  labels: Record<string, string>;
  static: {
    links: ReplayLink[];
    zones: string[];
    n_cells: number;
    flood: { rows: number; cols: number; x0: number; y0: number; cell_m: number };
    n_peds: number;
    frame_every_s: number;
    max_markers_per_cell: number;
  };
  frames: ReplayFrame[];
  cellN: Uint16Array; // PCU x 100, shape [frames, n_cells]
  cellV: Uint16Array; // km/h x 10
  floodMm: Uint16Array; // mm, shape [n_flood_frames, rows*cols]
  peds: Float32Array; // x, y metres, shape [frames, n_peds, 2]
  audit: Record<string, unknown>;
}

export interface IndexScenario {
  id: string;
  name: string;
  description: string;
  file: string;
  duration_s: number;
  frames: number;
  events: ScenarioEvent[];
}

export interface CityIndex {
  schema: string;
  city: string;
  synthetic: boolean;
  source: string;
  scenarios: IndexScenario[];
}
