/**
 * User-editable parameters of the living city (the "pre-simulation parameter panel").
 *
 * The panel is generated from `PARAM_SPECS`, so adding a parameter means: add it to `Params`, to `DEFAULT_PARAMS`, to `PARAM_SPECS`
 * and read it where it is used.  Parameters are NOT scenario events: they describe the people / objects of the calm city and can only be
 * edited while no scenario is running.  All defaults are label **U** (plausible, not calibrated) except where a comment cites a source.
 */

export interface Params {
  seed: number;
  clockStartH: number;
  population: {
    count: number;
    ownMoto: number; // probability an agent owns a motorbike (Hanoi: very high)
    ownCar: number;
    meanDwellMin: number; // mean stay at a destination before the next trip
    walkSpeed: number; // m/s
    walkSd: number;
    maxWalkM: number; // longest acceptable walking access / whole walking trip
    shelterProp: number; // probability a pedestrian runs for cover when it rains hard
    tripRate: number; // multiplier of the time-of-day trip rate
  };
  modes: { walkAsc: number; motoAsc: number; carAsc: number; metroAsc: number };
  vehicles: {
    speedFactor: number; // multiplies every free-flow speed
    speedSd: number; // driver-to-driver spread of the desired speed
    carHeadwayS: number; // IDM time headway T of cars
    motoHeadwayS: number;
    redLightViolation: number; // probability that a driver (motorbikes 3x) runs a stale red
    busShare: number; // reserved (bus lines are a documented extension)
  };
  transit: { metroHeadwayS: number; metroDwellS: number; metroSpeedKmh: number; metroCapacity: number };
  signals: { cycleScale: number; adaptive: number };
  props: {
    treeDensity: number; // trees per 100 m of road side
    signDensity: number; // traffic / street signs per 100 m
    binDensity: number; // litter bins per 100 m
    litterCount: number; // loose litter items in the whole city
    lampSpacingM: number;
    billboardShare: number; // share of tall buildings with a billboard
    shopSignShare: number; // share of low buildings with a shop sign
  };
  world: {
    drainMmH: number; // storm drain capacity per cell, mm/h
    infiltrationMmH: number; // soil infiltration when dry, mm/h
    pumpM3s: number; // total capacity of the pumping stations, m3/s
    buildingResilience: number; // multiplies fragility medians of buildings
    treeResilience: number; // multiplies the critical wind speed of trees
    cleanupCrews: number; // crews removing debris / fallen trees after an event
  };
  nn: { enabled: number; controlPeriodS: number };
}

export const DEFAULT_PARAMS: Params = {
  seed: 20261217,
  clockStartH: 9.5,
  population: { count: 3500, ownMoto: 0.62, ownCar: 0.16, meanDwellMin: 20, walkSpeed: 1.34, walkSd: 0.22, maxWalkM: 900, shelterProp: 0.6, tripRate: 1 },
  modes: { walkAsc: 0.2, motoAsc: 1.1, carAsc: 0.1, metroAsc: 0.2 },
  vehicles: { speedFactor: 1, speedSd: 0.1, carHeadwayS: 1.3, motoHeadwayS: 0.8, redLightViolation: 0.03, busShare: 0 },
  transit: { metroHeadwayS: 300, metroDwellS: 25, metroSpeedKmh: 60, metroCapacity: 900 },
  signals: { cycleScale: 1, adaptive: 1 },
  props: { treeDensity: 4, signDensity: 3, binDensity: 2, litterCount: 700, lampSpacingM: 32, billboardShare: 0.15, shopSignShare: 0.5 },
  world: { drainMmH: 40, infiltrationMmH: 10, pumpM3s: 16, buildingResilience: 1, treeResilience: 1, cleanupCrews: 10 },
  nn: { enabled: 1, controlPeriodS: 15 },
};

export interface ParamSpec {
  path: string; // dotted path into Params
  label: string;
  group: string;
  min: number;
  max: number;
  step: number;
  unit?: string;
  help?: string;
  /** "rebuild": needs a city reset (population / objects are re-created); "live": takes effect immediately. */
  applies: "rebuild" | "live";
}

export const PARAM_SPECS: ParamSpec[] = [
  { path: "population.count", label: "Số cư dân (tác tử)", group: "Con người", min: 100, max: 6000, step: 50, applies: "rebuild", help: "Mỗi tác tử có nhà, thói quen, phương tiện riêng." },
  { path: "population.ownMoto", label: "Tỉ lệ sở hữu xe máy", group: "Con người", min: 0, max: 1, step: 0.02, applies: "rebuild" },
  { path: "population.ownCar", label: "Tỉ lệ sở hữu ô tô", group: "Con người", min: 0, max: 1, step: 0.02, applies: "rebuild" },
  { path: "population.meanDwellMin", label: "Thời gian lưu lại điểm đến", group: "Con người", min: 5, max: 180, step: 1, unit: "phút", applies: "live" },
  { path: "population.tripRate", label: "Hệ số mật độ chuyến đi", group: "Con người", min: 0.2, max: 3, step: 0.1, applies: "live" },
  { path: "population.walkSpeed", label: "Tốc độ đi bộ trung bình", group: "Con người", min: 0.8, max: 1.8, step: 0.02, unit: "m/s", applies: "rebuild" },
  { path: "population.walkSd", label: "Độ lệch tốc độ đi bộ", group: "Con người", min: 0, max: 0.5, step: 0.02, unit: "m/s", applies: "rebuild" },
  { path: "population.maxWalkM", label: "Quãng đi bộ tối đa chấp nhận", group: "Con người", min: 200, max: 3000, step: 50, unit: "m", applies: "live" },
  { path: "population.shelterProp", label: "Xác suất trú mưa", group: "Con người", min: 0, max: 1, step: 0.05, applies: "rebuild" },
  { path: "modes.walkAsc", label: "Ưu tiên đi bộ", group: "Chọn phương thức", min: -3, max: 3, step: 0.1, applies: "live" },
  { path: "modes.motoAsc", label: "Ưu tiên xe máy", group: "Chọn phương thức", min: -3, max: 3, step: 0.1, applies: "live" },
  { path: "modes.carAsc", label: "Ưu tiên ô tô", group: "Chọn phương thức", min: -3, max: 3, step: 0.1, applies: "live" },
  { path: "modes.metroAsc", label: "Ưu tiên metro", group: "Chọn phương thức", min: -3, max: 3, step: 0.1, applies: "live" },
  { path: "vehicles.speedFactor", label: "Hệ số tốc độ mong muốn", group: "Phương tiện", min: 0.6, max: 1.3, step: 0.02, applies: "live" },
  { path: "vehicles.speedSd", label: "Độ phân tán tốc độ tài xế", group: "Phương tiện", min: 0, max: 0.3, step: 0.01, applies: "rebuild" },
  { path: "vehicles.carHeadwayS", label: "Khoảng cách thời gian ô tô (T)", group: "Phương tiện", min: 0.6, max: 2.5, step: 0.1, unit: "s", applies: "live" },
  { path: "vehicles.motoHeadwayS", label: "Khoảng cách thời gian xe máy (T)", group: "Phương tiện", min: 0.4, max: 2, step: 0.1, unit: "s", applies: "live" },
  { path: "vehicles.redLightViolation", label: "Tỉ lệ vượt đèn đỏ", group: "Phương tiện", min: 0, max: 0.3, step: 0.01, applies: "live" },
  { path: "transit.metroHeadwayS", label: "Giãn cách tàu metro", group: "Metro", min: 120, max: 900, step: 10, unit: "s", applies: "rebuild" },
  { path: "transit.metroDwellS", label: "Thời gian dừng ga", group: "Metro", min: 10, max: 90, step: 1, unit: "s", applies: "rebuild" },
  { path: "transit.metroSpeedKmh", label: "Tốc độ tối đa tàu", group: "Metro", min: 30, max: 90, step: 5, unit: "km/h", applies: "rebuild" },
  { path: "transit.metroCapacity", label: "Sức chứa mỗi đoàn tàu", group: "Metro", min: 300, max: 1800, step: 50, unit: "người", applies: "rebuild" },
  { path: "signals.cycleScale", label: "Hệ số chu kỳ đèn", group: "Đèn giao thông", min: 0.6, max: 1.6, step: 0.05, applies: "live" },
  { path: "signals.adaptive", label: "Đèn thích ứng theo hàng đợi (0/1)", group: "Đèn giao thông", min: 0, max: 1, step: 1, applies: "live" },
  { path: "props.treeDensity", label: "Mật độ cây xanh", group: "Vật thể phố", min: 0, max: 10, step: 0.5, unit: "cây/100 m", applies: "rebuild" },
  { path: "props.signDensity", label: "Mật độ biển báo / biển phố", group: "Vật thể phố", min: 0, max: 8, step: 0.5, unit: "/100 m", applies: "rebuild" },
  { path: "props.binDensity", label: "Mật độ thùng rác", group: "Vật thể phố", min: 0, max: 6, step: 0.5, unit: "/100 m", applies: "rebuild" },
  { path: "props.litterCount", label: "Lượng rác vương vãi", group: "Vật thể phố", min: 0, max: 3000, step: 50, unit: "mẩu", applies: "rebuild" },
  { path: "props.lampSpacingM", label: "Khoảng cách cột đèn", group: "Vật thể phố", min: 15, max: 80, step: 1, unit: "m", applies: "rebuild" },
  { path: "props.billboardShare", label: "Tỉ lệ nhà có biển quảng cáo", group: "Vật thể phố", min: 0, max: 1, step: 0.05, applies: "rebuild" },
  { path: "props.shopSignShare", label: "Tỉ lệ nhà có biển hiệu cửa hàng", group: "Vật thể phố", min: 0, max: 1, step: 0.05, applies: "rebuild" },
  { path: "world.drainMmH", label: "Năng lực thoát nước (cống)", group: "Đất & công trình", min: 10, max: 120, step: 5, unit: "mm/h", applies: "live" },
  { path: "world.pumpM3s", label: "Công suất trạm bơm (tổng)", group: "Đất & công trình", min: 0, max: 60, step: 1, unit: "m³/s", applies: "live", help: "Giả định, chưa hiệu chỉnh theo trạm bơm thật. Bơm chỉ rút phần nước sâu hơn 5 cm." },
  { path: "world.infiltrationMmH", label: "Khả năng thấm của đất (khô)", group: "Đất & công trình", min: 0, max: 50, step: 1, unit: "mm/h", applies: "live" },
  { path: "world.buildingResilience", label: "Độ bền công trình (hệ số)", group: "Đất & công trình", min: 0.5, max: 1.5, step: 0.05, applies: "rebuild" },
  { path: "world.treeResilience", label: "Độ bám rễ của cây (hệ số)", group: "Đất & công trình", min: 0.6, max: 1.4, step: 0.05, applies: "rebuild" },
  { path: "world.cleanupCrews", label: "Đội dọn dẹp sau sự cố", group: "Đất & công trình", min: 0, max: 10, step: 1, applies: "live" },
  { path: "clockStartH", label: "Giờ bắt đầu trong ngày", group: "Chung", min: 0, max: 24, step: 0.5, unit: "giờ", applies: "rebuild" },
  { path: "seed", label: "Hạt giống ngẫu nhiên", group: "Chung", min: 1, max: 999999999, step: 1, applies: "rebuild" },
  { path: "nn.enabled", label: "Mạng nơ-ron điều phối (0/1)", group: "Chung", min: 0, max: 1, step: 1, applies: "live" },
];

export function getPath(obj: unknown, path: string): number {
  let cur: unknown = obj;
  for (const k of path.split(".")) cur = (cur as Record<string, unknown>)[k];
  return cur as number;
}

export function setPath(obj: unknown, path: string, value: number): void {
  const keys = path.split(".");
  let cur = obj as Record<string, unknown>;
  for (let i = 0; i < keys.length - 1; i++) cur = cur[keys[i]!] as Record<string, unknown>;
  cur[keys[keys.length - 1]!] = value;
}

export function cloneParams(p: Params): Params {
  return JSON.parse(JSON.stringify(p)) as Params;
}

/** Return a copy of `p` with every known parameter clamped to its range (unknown / non-finite values fall back to the default). */
export function sanitizeParams(p: unknown): Params {
  const out = cloneParams(DEFAULT_PARAMS);
  for (const s of PARAM_SPECS) {
    let v: unknown = p;
    for (const k of s.path.split(".")) v = v && typeof v === "object" ? (v as Record<string, unknown>)[k] : undefined;
    if (typeof v === "number" && Number.isFinite(v)) setPath(out, s.path, Math.min(s.max, Math.max(s.min, v)));
  }
  out.nn.controlPeriodS = DEFAULT_PARAMS.nn.controlPeriodS;
  return out;
}
