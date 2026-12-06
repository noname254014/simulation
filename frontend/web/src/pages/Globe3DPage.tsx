import { useEffect, useMemo, useRef, useState, type ChangeEvent } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import {
  useBasinQuery,
  useCreateRunMutation,
  useCreateScenarioMutation,
  useNetworkQuery,
  useRunAnalysisMutation,
  useRunQuery,
  useRunsQuery,
} from "../api/api";
import type {
  EngineResult,
  ScenarioInput,
  TrafficCellState,
} from "../api/types";
import { animate, prefersReducedMotion } from "../lib/animate";
import { Notice, PageHeading } from "../components/Ui";

/**
 * 3-D view of the actual synthetic CTM and Flood-lite states.
 * The network has no geographic coordinates, so its geometry is a stable
 * local corridor layout, not a georeferenced map of Hanoi.
 */

const LINK_ORDER = ["edge-01", "edge-02", "edge-03", "edge-04"];
const DEFAULT_CELL_LENGTH_M = 150;
const WORLD_UNITS_PER_CTM_CELL = 30;
const VEHICLE_MARKERS_PER_CELL = 6;
const WATER_VERTICAL_EXAGGERATION = 40;
// Full SWE on terrain: bed and depth share ONE vertical scale so the water surface z + h stays geometrically consistent.
const TERRAIN_VERTICAL_SCALE = 1.4;

const DEFAULT_INPUTS: ScenarioInput = {
  seed: 7,
  duration_minutes: 30,
  demand_pcu_per_hour: 1500,
  closed_link_id: null,
  demand_reduction_percent: 10,
  rainfall_intensity_mm_per_hour: 20,
  curve_number: 90,
  rainfall_profile: "uniform",
  idf_parameters: null,
  couple_flood_to_traffic: true,
  edge_depth_mode: "max",
  enable_pumps: false,
};

interface VisualCell {
  id: string;
  linkId: string;
  cellIndex: number;
  instanceIndex: number;
  x: number;
  worldLength: number;
  freeSpeedKmh: number;
}

interface BasinVisualCell {
  ground: THREE.Mesh<THREE.BoxGeometry, THREE.MeshStandardMaterial>;
  water: THREE.Mesh<THREE.BoxGeometry, THREE.MeshStandardMaterial>;
  groundTopY: number;
}


interface UrbanFloodFrame {
  step: number;
  t_s: number;
  max_depth_m: number;
  total_volume_m3: number;
  flooded_area_ha?: number;
  max_speed_mps?: number;
  depths_m: number[];
  velocity_x_mps: number[];
  velocity_y_mps: number[];
}

interface UrbanFlood2DResult {
  model: string;
  method: "local_inertial" | "diffusive_wave" | "shallow_water";
  scene?: string;
  bed_elevation_final_m?: number[];
  breach?: { time_s: number; cell_indices: number[] } | null;
  grid: { nx: number; ny: number; dx_m: number; dy_m: number; cell_order: "row-major-yx"; georeferenced: boolean };
  time: { requested_end_s: number; actual_end_s: number; steps: number };
  bed_elevation_m: number[];
  final_depths_m: number[];
  max_depth_final_m: number;
  mass_balance_error_m3: number;
  snapshots: UrbanFloodFrame[];
  validity: { status: string; message: string; max_froude_observed?: number; subcritical_check?: boolean };
}

interface SceneState {
  renderer: THREE.WebGLRenderer;
  camera: THREE.PerspectiveCamera;
  controls: OrbitControls;
  trafficGroup: THREE.Group;
  trafficCellMeshes: Map<string, THREE.Mesh<THREE.BoxGeometry, THREE.MeshStandardMaterial>>;
  visualCells: Map<string, VisualCell>;
  vehicleMesh: THREE.InstancedMesh<THREE.BoxGeometry, THREE.MeshStandardMaterial> | null;
  basinGroup: THREE.Group;
  basinCells: BasinVisualCell[];
  urbanFloodGroup: THREE.Group;
  urbanFloodGroundMesh: THREE.InstancedMesh<THREE.BoxGeometry, THREE.MeshStandardMaterial> | null;
  urbanFloodWaterMesh: THREE.InstancedMesh<THREE.BoxGeometry, THREE.MeshStandardMaterial> | null;
  floodSheet: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshStandardMaterial> | null;
  dispose: () => void;
}

function clamp(value: number, lower = 0, upper = 1): number {
  return Math.min(upper, Math.max(lower, value));
}

function congestionColor(ratio: number): THREE.Color {
  const color = new THREE.Color();
  const level = clamp(ratio);
  if (level < 0.5) {
    color.lerpColors(new THREE.Color("#2563eb"), new THREE.Color("#f59e0b"), level * 2);
  } else {
    color.lerpColors(new THREE.Color("#f59e0b"), new THREE.Color("#dc2626"), (level - 0.5) * 2);
  }
  return color;
}

function makeStandardMaterial(
  color: string,
  options: Partial<THREE.MeshStandardMaterialParameters> = {},
): THREE.MeshStandardMaterial {
  return new THREE.MeshStandardMaterial({ color, roughness: 0.85, ...options });
}

function Sparkline({
  data,
  color,
  height = 56,
  label,
}: {
  data: number[];
  color: string;
  height?: number;
  label: string;
}) {
  const width = 260;
  const max = Math.max(...data, 1e-9);
  const min = Math.min(...data, 0);
  const range = max - min || 1;
  const points = data
    .map((value, index) => {
      const x = (index / Math.max(1, data.length - 1)) * width;
      const y = height - 4 - ((value - min) / range) * (height - 8);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  const lineRef = useRef<SVGPolylineElement>(null);
  const dataKey = data.join(",");

  useEffect(() => {
    const line = lineRef.current;
    if (!line || prefersReducedMotion() || data.length < 2) return;
    const length = line.getTotalLength();
    line.style.strokeDasharray = `${length}`;
    line.style.strokeDashoffset = `${length}`;
    animate(line, {
      strokeDashoffset: [length, 0],
      duration: 700,
      ease: "out(3)",
    });
  }, [dataKey, data.length]);

  return (
    <div className="sparkline">
      <div className="sparkline-label">{label}</div>
      <svg width={width} height={height}>
        <polyline ref={lineRef} points={points} fill="none" stroke={color} strokeWidth="1.5" />
      </svg>
    </div>
  );
}

function clearGroup(group: THREE.Group) {
  for (const child of [...group.children]) {
    group.remove(child);
    if (child instanceof THREE.Mesh) {
      child.geometry.dispose();
      const materials = Array.isArray(child.material) ? child.material : [child.material];
      materials.forEach((material) => material.dispose());
    }
  }
}

function buildBaseGround(scene: THREE.Scene) {
  // Bare stage: just the ground plane and grid. All city/river/flood
  // geometry is built from simulation results — nothing shows by default.
  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(860, 920),
    makeStandardMaterial("#1b2735", { roughness: 1 }),
  );
  ground.rotation.x = -Math.PI / 2;
  ground.position.set(0, -4, 40);
  scene.add(ground);

  const grid = new THREE.GridHelper(860, 44, "#3b4a5c", "#2b3a4d");
  grid.position.set(0, -3.85, 40);
  scene.add(grid);
}

function buildTrafficLayout(
  state: SceneState,
  links: Array<{
    id: string;
    name: string;
    length_m: number;
    lanes: number;
    free_speed_mps: number;
  }>,
  cellLengthM: number,
) {
  clearGroup(state.trafficGroup);
  state.trafficCellMeshes.clear();
  state.visualCells.clear();
  state.vehicleMesh = null;

  const normalizedLinks = links.length
    ? links
    : LINK_ORDER.map((id) => ({
        id,
        name: id,
        length_m: 600,
        lanes: 2,
        free_speed_mps: 13.9,
      }));
  const cellsPerLink = normalizedLinks.map((link) =>
    Math.max(1, Math.round(link.length_m / Math.max(cellLengthM, 1))),
  );
  const totalCells = cellsPerLink.reduce((sum, count) => sum + count, 0);
  const worldCellLength = WORLD_UNITS_PER_CTM_CELL;
  const totalWorldLength = totalCells * worldCellLength;
  const xStart = -totalWorldLength / 2;

  const asphalt = new THREE.Mesh(
    new THREE.BoxGeometry(totalWorldLength + 8, 1.5, 26),
    makeStandardMaterial("#182432", { roughness: 0.98 }),
  );
  asphalt.position.set(0, -0.8, 0);
  state.trafficGroup.add(asphalt);

  // Dashed centreline and lane separators.
  for (let x = xStart + 8; x < xStart + totalWorldLength; x += 18) {
    const dash = new THREE.Mesh(
      new THREE.BoxGeometry(9, 0.12, 0.45),
      makeStandardMaterial("#cbd5e1", { roughness: 0.8 }),
    );
    dash.position.set(x, 0.03, 0);
    state.trafficGroup.add(dash);
  }
  for (const laneZ of [-4.5, 4.5]) {
    const laneLine = new THREE.Mesh(
      new THREE.BoxGeometry(totalWorldLength, 0.1, 0.25),
      makeStandardMaterial("#94a3b8"),
    );
    laneLine.position.set(0, 0.04, laneZ);
    state.trafficGroup.add(laneLine);
  }

  const vehicleGeometry = new THREE.BoxGeometry(3.7, 1.5, 1.75);
  const vehicleMaterial = makeStandardMaterial("#fbbf24", {
    roughness: 0.55,
    metalness: 0.1,
  });
  const markers = new THREE.InstancedMesh(
    vehicleGeometry,
    vehicleMaterial,
    totalCells * VEHICLE_MARKERS_PER_CELL,
  );
  markers.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  markers.count = totalCells * VEHICLE_MARKERS_PER_CELL;
  markers.frustumCulled = false;
  state.trafficGroup.add(markers);
  state.vehicleMesh = markers;

  let globalCellIndex = 0;
  normalizedLinks.forEach((link, linkIndex) => {
    const count = cellsPerLink[linkIndex] ?? 1;
    for (let cellIndex = 0; cellIndex < count; cellIndex++) {
      const x = xStart + (globalCellIndex + 0.5) * worldCellLength;
      const id = `${link.id}:${String(cellIndex + 1).padStart(2, "0")}`;
      const mesh = new THREE.Mesh(
        new THREE.BoxGeometry(worldCellLength - 0.55, 0.78, 25),
        makeStandardMaterial("#2563eb", {
          transparent: true,
          opacity: 0.55,
          roughness: 0.65,
          emissive: "#0f172a",
          emissiveIntensity: 0.12,
        }),
      );
      mesh.position.set(x, 0.15, 0);
      mesh.userData = { cellId: id, linkId: link.id };
      state.trafficGroup.add(mesh);
      state.trafficCellMeshes.set(id, mesh);
      state.visualCells.set(id, {
        id,
        linkId: link.id,
        cellIndex,
        instanceIndex: globalCellIndex,
        x,
        worldLength: worldCellLength,
        freeSpeedKmh: link.free_speed_mps * 3.6,
      });
      globalCellIndex += 1;
    }
  });
  markers.visible = false;
}

function buildBasinLayout(
  state: SceneState,
  cells: Array<{
    id: string;
    area_m2: number;
    ground_elevation_m?: number;
  }>,
) {
  clearGroup(state.basinGroup);
  state.basinCells = [];
  if (!cells.length) return;

  const elevations = cells.map((cell) => cell.ground_elevation_m ?? 0);
  const minimumElevation = Math.min(...elevations);
  const spacing = cells.length > 1 ? 70 : 0;
  const startX = -((cells.length - 1) * spacing) / 2;

  cells.forEach((cell, index) => {
    const side = clamp(Math.sqrt(Math.max(cell.area_m2, 1)) * 1.4, 34, 58);
    const groundY = ((elevations[index] ?? 0) - minimumElevation) * 20 - 1.1;
    const ground = new THREE.Mesh(
      new THREE.BoxGeometry(side, 0.8, side),
      makeStandardMaterial("#64748b", { roughness: 1 }),
    );
    ground.position.set(startX + index * spacing, groundY, 430);
    ground.userData = { basinCellId: cell.id };
    state.basinGroup.add(ground);

    const water = new THREE.Mesh(
      new THREE.BoxGeometry(side - 2, 1, side - 2),
      makeStandardMaterial("#0ea5e9", {
        transparent: true,
        opacity: 0.68,
        roughness: 0.18,
        metalness: 0.08,
        depthWrite: false,
      }),
    );
    water.position.set(startX + index * spacing, groundY + 0.5, 430);
    water.visible = false;
    state.basinGroup.add(water);
    state.basinCells.push({ ground, water, groundTopY: groundY + 0.4 });

    const labelAnchor = new THREE.Mesh(
      new THREE.BoxGeometry(1, 6, 1),
      makeStandardMaterial("#94a3b8"),
    );
    labelAnchor.position.set(startX + index * spacing, groundY + 3, 430 + side / 2 + 3);
    state.basinGroup.add(labelAnchor);
  });
}

function buildUrbanFloodLayout(state: SceneState, result: UrbanFlood2DResult) {
  clearGroup(state.urbanFloodGroup);
  state.urbanFloodGroundMesh = null;
  state.urbanFloodWaterMesh = null;
  const { nx, ny } = result.grid;
  const count = nx * ny;
  if (result.grid.cell_order !== "row-major-yx" ||
      result.bed_elevation_m.length !== count ||
      result.final_depths_m.length !== count) return;

  const physicalSpanX = nx * result.grid.dx_m;
  const physicalSpanZ = ny * result.grid.dy_m;
  const worldUnitsPerMeter = 400 / Math.max(physicalSpanX, physicalSpanZ);
  const tileWorldX = result.grid.dx_m * worldUnitsPerMeter;
  const tileWorldZ = result.grid.dy_m * worldUnitsPerMeter;
  const spanX = nx * tileWorldX;
  const spanZ = ny * tileWorldZ;
  const xStart = -spanX / 2;
  const zStart = 160 - spanZ / 2;
  const bedMin = result.bed_elevation_m.reduce((minimum, value) => Math.min(minimum, value), Number.POSITIVE_INFINITY);
  const terrain = result.method === "shallow_water";
  const groundVerticalScale = terrain ? TERRAIN_VERTICAL_SCALE : 5;
  const bedMax = result.bed_elevation_m.reduce((maximum, value) => Math.max(maximum, value), Number.NEGATIVE_INFINITY);
  // Flat base tiles (not raised blocks) in water tones: the simulated
  // terrain reads as the map's ground/floodplain rather than a separate
  // yellow model popping up on top.
  const groundGeometry = new THREE.BoxGeometry(tileWorldX * 0.995, terrain ? 0.35 : 0.3, tileWorldZ * 0.995);
  const groundMaterial = makeStandardMaterial(terrain ? "#155e75" : "#164e63", { roughness: 1 });
  const lowColor = new THREE.Color("#0c4a6e");
  const midColor = new THREE.Color("#0284c7");
  const highColor = new THREE.Color("#7dd3fc");
  const rampColor = new THREE.Color();
  const ground = new THREE.InstancedMesh(groundGeometry, groundMaterial, count);
  ground.instanceMatrix.setUsage(THREE.StaticDrawUsage);
  const waterGeometry = new THREE.BoxGeometry(tileWorldX * 0.9, 1, tileWorldZ * 0.9);
  const waterMaterial = makeStandardMaterial("#0ea5e9", {
    transparent: true, opacity: 0.72, roughness: 0.2, metalness: 0.05, depthWrite: false,
  });
  const water = new THREE.InstancedMesh(waterGeometry, waterMaterial, count);
  water.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  water.frustumCulled = false;

  const dummy = new THREE.Object3D();
  const invisible = new THREE.Vector3(0, 0, 0);
  const groundTop: number[] = [];
  for (let index = 0; index < count; index++) {
    const i = index % nx;
    const j = Math.floor(index / nx);
    const bedY = -3.2 + ((result.bed_elevation_m[index] ?? 0) - bedMin) * groundVerticalScale;
    dummy.position.set(xStart + (i + 0.5) * tileWorldX, bedY - 0.18, zStart + (j + 0.5) * tileWorldZ);
    dummy.scale.set(1, 1, 1);
    dummy.updateMatrix();
    ground.setMatrixAt(index, dummy.matrix);
    if (terrain) {
      const ratio = clamp(((result.bed_elevation_m[index] ?? 0) - bedMin) / Math.max(1e-9, bedMax - bedMin));
      if (ratio < 0.5) rampColor.lerpColors(lowColor, midColor, ratio * 2);
      else rampColor.lerpColors(midColor, highColor, (ratio - 0.5) * 2);
      ground.setColorAt(index, rampColor);
    }
    groundTop.push(bedY);
    dummy.position.set(0, -1000, 0);
    dummy.scale.copy(invisible);
    dummy.updateMatrix();
    water.setMatrixAt(index, dummy.matrix);
  }
  ground.instanceMatrix.needsUpdate = true;
  if (ground.instanceColor) ground.instanceColor.needsUpdate = true;
  water.instanceMatrix.needsUpdate = true;
  state.urbanFloodGroup.add(ground, water);
  state.urbanFloodGroundMesh = ground;
  state.urbanFloodWaterMesh = water;

  // City blocks scattered over the higher ground of the floodplain —
  // deterministic placement so every run shows the same town being flooded.
  // They sit on the simulated bed, so rising water visibly surrounds them.
  const buildingPalette = ["#475569", "#64748b", "#3f4c63", "#52637a"];
  let placed = 0;
  for (let index = 0; index < count && placed < 42; index++) {
    const i = index % nx;
    const j = Math.floor(index / nx);
    const bed = result.bed_elevation_m[index] ?? 0;
    // Skip the river channel and the lowest polder floor.
    if (bed < bedMin + 0.3 * (bedMax - bedMin)) continue;
    if ((i * 31 + j * 17) % 89 !== 0) continue;
    const h = 4 + ((i * 13 + j * 7) % 9);
    const w = tileWorldX * (1.1 + ((i + j) % 3) * 0.35);
    const d = tileWorldZ * (0.9 + ((i * 3 + j) % 3) * 0.3);
    const building = new THREE.Mesh(
      new THREE.BoxGeometry(w, h, d),
      makeStandardMaterial(buildingPalette[(i + j) % buildingPalette.length] ?? "#475569", { roughness: 0.95 }),
    );
    building.position.set(
      xStart + (i + 0.5) * tileWorldX,
      (groundTop[index] ?? 0) + h / 2 - 0.15,
      zStart + (j + 0.5) * tileWorldZ,
    );
    state.urbanFloodGroup.add(building);
    placed += 1;
  }

  // Travelling wave crests riding the meandering river channel. Only the
  // synthetic river-plain scene has a channel; custom DEMs get none.
  const waves: Array<{ mesh: THREE.Mesh; j: number; speed: number; phase: number }> = [];
  const channelX: number[] = [];
  const channelZ: number[] = [];
  let waveSurfaceY = -3;
  if (terrain && result.scene === "river_plain_breach") {
    const lx = nx * result.grid.dx_m;
    const stage = 6.4;
    for (let j = 0; j < ny; j++) {
      const xc = (0.32 * lx + 0.04 * lx * Math.sin((2 * Math.PI * 1.2 * (j + 0.5)) / ny));
      channelX.push(xStart + (xc / result.grid.dx_m) * tileWorldX);
      channelZ.push(zStart + (j + 0.5) * tileWorldZ);
      const ci = Math.max(0, Math.min(nx - 1, Math.round(xc / result.grid.dx_m - 0.5)));
      const channelBed = result.bed_elevation_m[j * nx + ci] ?? bedMin;
      waveSurfaceY = Math.max(waveSurfaceY,
        -3.2 + (stage - channelBed) * groundVerticalScale + 0.4);
    }
    const waveGeo = new THREE.BoxGeometry(tileWorldX * 1.5, 0.45, tileWorldZ * 2.6);
    for (let w = 0; w < 12; w++) {
      const mesh = new THREE.Mesh(
        waveGeo,
        makeStandardMaterial("#bae6fd", {
          transparent: true, opacity: 0.4, roughness: 0.3, metalness: 0.05, depthWrite: false,
        }),
      );
      mesh.visible = false;
      state.urbanFloodGroup.add(mesh);
      waves.push({
        mesh,
        j: (w / 12) * (ny - 1),
        speed: ny / 55 + (w % 3) * 0.04,
        phase: (w * Math.PI) / 6,
      });
    }
  }

  state.urbanFloodGroup.userData = {
    nx, ny, tileWorldX, tileWorldZ, xStart, zStart, groundTop, bedMin,
    groundVerticalScale,
    waterScale: terrain ? 2.4 : WATER_VERTICAL_EXAGGERATION,
    wetThreshold: terrain ? 0.02 : 1e-6,
    breached: false,
    waves,
    channelX,
    channelZ,
    waveSurfaceY,
    waveBoost: 1,
  };
}

function applyUrbanFloodFrame(
  state: SceneState,
  result: UrbanFlood2DResult | null,
  frameIndex: number,
  visible: boolean,
) {
  const mesh = state.urbanFloodWaterMesh;
  if (!mesh || !result) {
    state.urbanFloodGroup.visible = false;
    return;
  }
  const frame = result.snapshots[Math.min(frameIndex, Math.max(0, result.snapshots.length - 1))];
  const count = result.grid.nx * result.grid.ny;
  if (!frame || frame.depths_m.length !== count || result.bed_elevation_m.length !== count) {
    state.urbanFloodGroup.visible = false;
    return;
  }
  const metadata = state.urbanFloodGroup.userData as {
    nx: number; ny: number; tileWorldX: number; tileWorldZ: number; xStart: number; zStart: number;
    groundTop: number[]; bedMin: number; groundVerticalScale: number; waterScale: number;
    wetThreshold: number; breached: boolean;
    waves?: Array<{ mesh: THREE.Mesh; j: number; speed: number; phase: number }>;
    channelX?: number[]; channelZ?: number[]; waveSurfaceY?: number; waveBoost?: number;
  };
  // After the dike fails, surge waves run harder — bigger, faster, brighter.
  metadata.waveBoost = result.breach && frame.t_s >= result.breach.time_s ? 1.8 : 1;
  const dummy = new THREE.Object3D();
  const hiddenScale = new THREE.Vector3(0, 0, 0);
  // Dike breach: the crest cells drop to their post-breach bed level once t >= breach time.
  const ground = state.urbanFloodGroundMesh;
  if (ground && result.breach && result.bed_elevation_final_m?.length === count) {
    const nowBroken = frame.t_s >= result.breach.time_s;
    if (nowBroken !== metadata.breached) {
      const source = nowBroken ? result.bed_elevation_final_m : result.bed_elevation_m;
      for (const index of result.breach.cell_indices) {
        const i = index % metadata.nx;
        const j = Math.floor(index / metadata.nx);
        const bedY = -3.2 + ((source[index] ?? 0) - metadata.bedMin) * metadata.groundVerticalScale;
        dummy.position.set(metadata.xStart + (i + 0.5) * metadata.tileWorldX, bedY - 0.18, metadata.zStart + (j + 0.5) * metadata.tileWorldZ);
        dummy.scale.set(1, 1, 1);
        dummy.updateMatrix();
        ground.setMatrixAt(index, dummy.matrix);
        metadata.groundTop[index] = bedY;
      }
      ground.instanceMatrix.needsUpdate = true;
      metadata.breached = nowBroken;
    }
  }
  for (let index = 0; index < count; index++) {
    const depth = frame.depths_m[index] ?? 0;
    const i = index % metadata.nx;
    const j = Math.floor(index / metadata.nx);
    if (depth > metadata.wetThreshold) {
      const displayHeight = depth * metadata.waterScale;
      dummy.position.set(
        metadata.xStart + (i + 0.5) * metadata.tileWorldX,
        (metadata.groundTop[index] ?? 0) + displayHeight / 2,
        metadata.zStart + (j + 0.5) * metadata.tileWorldZ,
      );
      dummy.scale.set(1, Math.max(0.015, displayHeight), 1);
    } else {
      dummy.position.set(0, -1000, 0);
      dummy.scale.copy(hiddenScale);
    }
    dummy.updateMatrix();
    mesh.setMatrixAt(index, dummy.matrix);
    const shade = clamp(depth / Math.max(frame.max_depth_m, 1e-9));
    mesh.setColorAt(index, new THREE.Color().lerpColors(new THREE.Color("#38bdf8"), new THREE.Color("#075985"), shade));
  }
  mesh.instanceMatrix.needsUpdate = true;
  if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  state.urbanFloodGroup.visible = visible;
}

function applyTrafficSnapshot(
  state: SceneState,
  point: EngineResult["baseline"]["series"][number] | undefined,
) {
  const cellStates = point?.cell_states ?? [];
  const byId = new Map<string, TrafficCellState>(cellStates.map((cell) => [cell.id, cell]));
  const dummy = new THREE.Object3D();
  const hiddenScale = new THREE.Vector3(0, 0, 0);
  const visibleScale = new THREE.Vector3(1, 1, 1);
  const snapshotComplete =
    cellStates.length === state.visualCells.size &&
    [...state.visualCells.keys()].every((id) => byId.has(id));

  if (!snapshotComplete) {
    for (const mesh of state.trafficCellMeshes.values()) {
      (mesh.material as THREE.MeshStandardMaterial).color.set("#334155");
    }
    if (state.vehicleMesh) state.vehicleMesh.visible = false;
    return;
  }

  for (const [id, visual] of state.visualCells) {
    const sample = byId.get(id);
    const mesh = state.trafficCellMeshes.get(id);
    if (!mesh) continue;
    if (!sample) {
      (mesh.material as THREE.MeshStandardMaterial).color.set("#334155");
      continue;
    }
    const speedRatio = visual.freeSpeedKmh > 0 ? sample.speed_kmh / visual.freeSpeedKmh : 0;
    const color = congestionColor(1 - clamp(speedRatio));
    const material = mesh.material as THREE.MeshStandardMaterial;
    material.color.copy(color);
    material.emissive.copy(color).multiplyScalar(0.12);
  }

  const vehicleMesh = state.vehicleMesh;
  if (!vehicleMesh) return;
  let visibleCount = 0;
  for (const visual of state.visualCells.values()) {
    const sample = byId.get(visual.id);
    const occupancy = sample?.occupancy_ratio ?? 0;
    const markersInCell = sample && sample.count_pcu > 1e-9
      ? Math.max(1, Math.round(clamp(occupancy) * VEHICLE_MARKERS_PER_CELL))
      : 0;

    for (let slot = 0; slot < VEHICLE_MARKERS_PER_CELL; slot++) {
      if (slot < markersInCell) {
        const lane = slot % 2;
        const longitudinalOffset = (Math.floor(slot / 2) - 1) * 7;
        dummy.position.set(
          visual.x + longitudinalOffset,
          1.55,
          lane === 0 ? -4.5 : 4.5,
        );
        dummy.scale.copy(visibleScale);
        visibleCount += 1;
      } else {
        dummy.position.set(0, -1000, 0);
        dummy.scale.copy(hiddenScale);
      }
      dummy.quaternion.identity();
      dummy.updateMatrix();
      vehicleMesh.setMatrixAt(
        visual.instanceIndex * VEHICLE_MARKERS_PER_CELL + slot,
        dummy.matrix,
      );
    }
  }
  vehicleMesh.instanceMatrix.needsUpdate = true;
  vehicleMesh.visible = visibleCount > 0;
}

export function Globe3DPage() {
  const runs = useRunsQuery(50);
  const basin = useBasinQuery();
  const network = useNetworkQuery();
  const [createScenario] = useCreateScenarioMutation();
  const [createRun, runState] = useCreateRunMutation();
  const [runAnalysis, sweRunState] = useRunAnalysisMutation();

  const [runId, setRunId] = useState("");
  const detail = useRunQuery(runId, { skip: !runId });
  const mountRef = useRef<HTMLDivElement>(null);
  const [minuteIndex, setMinuteIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [inputs, setInputs] = useState<ScenarioInput>(DEFAULT_INPUTS);
  const [formError, setFormError] = useState("");
  const [showLinks, setShowLinks] = useState(true);
  const [showWater, setShowWater] = useState(true);
  const [showCells, setShowCells] = useState(true);
  const [showVehicles, setShowVehicles] = useState(true);
  const [sceneReady, setSceneReady] = useState(false);
  const [showSweWater, setShowSweWater] = useState(true);
  const [showFloodSheet, setShowFloodSheet] = useState(true);
  const [sweMethod, setSweMethod] = useState<"local_inertial" | "diffusive_wave">("local_inertial");
  const [breachSpan, setBreachSpan] = useState<1 | 2 | 3>(1);
  const [sweResult, setSweResult] = useState<UrbanFlood2DResult | null>(null);
  const [sweFrameIndex, setSweFrameIndex] = useState(0);
  const [swePlaying, setSwePlaying] = useState(false);
  const [sweError, setSweError] = useState("");

  const sceneRef = useRef<SceneState | null>(null);
  const layerRef = useRef({ links: true, water: true, cells: true, vehicles: true, swe: true, sheet: true });
  layerRef.current = {
    links: showLinks,
    water: showWater,
    cells: showCells,
    vehicles: showVehicles,
    swe: showSweWater,
    sheet: showFloodSheet,
  };
  // Target level for the rising flood sheet, driven by the Flood-lite
  // max-depth series of the currently scrubbed simulation minute.
  const floodSheetGoal = useRef({ y: -1000, opacity: 0 });

  const result = detail.data?.run.result;
  const trafficSeries = result?.baseline.series ?? [];
  const floodSeries = result?.flood_lite.series ?? [];
  const seriesLength = Math.max(trafficSeries.length, floodSeries.length);
  const currentTrafficPoint = trafficSeries[Math.min(minuteIndex, Math.max(0, trafficSeries.length - 1))];
  const currentFloodPoint = floodSeries[Math.min(minuteIndex, Math.max(0, floodSeries.length - 1))];
  // Nothing simulation-derived is visible until a run produces results.
  const simActiveRef = useRef(false);
  simActiveRef.current = !!result || !!sweResult;

  const runLive = async () => {
    setFormError("");
    try {
      const createdScenario = await createScenario({
        name: `3D-live-${Date.now()}`,
        description: "Chạy trực tiếp từ trang mô phỏng 3D",
        inputs,
      }).unwrap();
      const createdRun = await createRun({ scenarioId: createdScenario.scenario.id }).unwrap();
      setRunId(createdRun.run.id);
      setMinuteIndex(0);
      setPlaying(true);
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Không chạy được mô phỏng.");
    }
  };

  const runUrbanFlood2D = async (moduleName: "urban_flood2d" | "swe2d" = "urban_flood2d") => {
    setSweError("");
    setSweResult(null);
    try {
      const horizonSeconds = inputs.duration_minutes * 60;
      const response = await runAnalysis({
        inputs,
        modules: [moduleName],
        params:
          moduleName === "swe2d"
            ? {
                swe2d: {
                  nx: 56,
                  ny: 56,
                  cell_m: 50,
                  t_end_s: horizonSeconds,
                  breach_at_s: Math.round(Math.min(480, 0.3 * horizonSeconds)),
                  manning_n: 0.04,
                  n_frames: 31,
                  breach_span: breachSpan,
                },
              }
            : {
                urban_flood2d: {
                  nx: 24,
                  ny: 24,
                  dx_m: 30,
                  dy_m: 30,
                  t_end_s: horizonSeconds,
                  rainfall_mm_per_hour: inputs.rainfall_intensity_mm_per_hour,
                  curve_number: inputs.curve_number,
                  method: sweMethod,
                  sample_every_steps: 5,
                },
              },
      }).unwrap();
      const value = response.analyses[moduleName] as UrbanFlood2DResult | { error?: string } | undefined;
      if (!value || "error" in value) {
        const message = value && "error" in value && value.error ? value.error : "Không có kết quả SWE-2D.";
        throw new Error(message);
      }
      setSweResult(value as UrbanFlood2DResult);
      setSweFrameIndex(0);
      setSwePlaying(true);
      setShowSweWater(true);
    } catch (error) {
      setSweError(error instanceof Error ? error.message : "Không chạy được SWE-2D.");
    }
  };

  const setNumber = (key: keyof ScenarioInput) =>
    (event: ChangeEvent<HTMLInputElement>) =>
      setInputs((previous) => ({ ...previous, [key]: Number(event.target.value) }));

  // Create a complete local 3-D stage. This is intentionally procedural:
  // the checked-in network/basin data has no geographic transform or Hanoi DEM.
  useEffect(() => {
    const mount = mountRef.current;
    if (!mount) return;
    let disposed = false;
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(mount.clientWidth, mount.clientHeight);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    mount.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#0b1220");
    scene.fog = new THREE.Fog("#0b1220", 420, 1350);
    const camera = new THREE.PerspectiveCamera(
      52,
      Math.max(1, mount.clientWidth) / Math.max(1, mount.clientHeight),
      0.1,
      4000,
    );
    camera.position.set(0, 300, 540);
    if (!prefersReducedMotion()) {
      const intro = { t: 0 };
      animate(intro, {
        t: 1,
        duration: 1500,
        ease: "out(3)",
        onUpdate: () => camera.position.lerpVectors(
          new THREE.Vector3(0, 620, 900),
          new THREE.Vector3(0, 270, 430),
          intro.t,
        ),
      });
    }

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.maxPolarAngle = Math.PI / 2.02;
    controls.minDistance = 70;
    controls.maxDistance = 1300;
    controls.target.set(0, 0, 35);

    scene.add(new THREE.HemisphereLight("#dbeafe", "#1e293b", 1.35));
    const sunlight = new THREE.DirectionalLight("#ffffff", 1.7);
    sunlight.position.set(-220, 430, 230);
    scene.add(sunlight);
    const fillLight = new THREE.DirectionalLight("#60a5fa", 0.55);
    fillLight.position.set(260, 180, -250);
    scene.add(fillLight);

    buildBaseGround(scene);
    const trafficGroup = new THREE.Group();
    const basinGroup = new THREE.Group();
    const urbanFloodGroup = new THREE.Group();
    scene.add(trafficGroup, basinGroup, urbanFloodGroup);

    // Rising flood sheet: a translucent water plane covering the whole
    // scene whose level is driven by the simulated max depth per minute.
    const floodSheet = new THREE.Mesh(
      new THREE.PlaneGeometry(860, 920),
      new THREE.MeshStandardMaterial({
        color: "#0ea5e9",
        transparent: true,
        opacity: 0,
        roughness: 0.15,
        metalness: 0.05,
        depthWrite: false,
        side: THREE.DoubleSide,
      }),
    );
    floodSheet.rotation.x = -Math.PI / 2;
    floodSheet.position.set(0, -1000, 40);
    scene.add(floodSheet);

    const state: SceneState = {
      renderer,
      camera,
      controls,
      trafficGroup,
      trafficCellMeshes: new Map(),
      visualCells: new Map(),
      vehicleMesh: null,
      basinGroup,
      basinCells: [],
      urbanFloodGroup,
      urbanFloodGroundMesh: null,
      urbanFloodWaterMesh: null,
      floodSheet,
      dispose: () => {
        controls.dispose();
        renderer.dispose();
        if (renderer.domElement.parentElement === mount) {
          mount.removeChild(renderer.domElement);
        }
      },
    };
    sceneRef.current = state;
    setSceneReady(true);

    let animationFrame = 0;
    let lastFrameMs = performance.now();
    const render = () => {
      if (disposed) return;
      animationFrame = window.requestAnimationFrame(render);
      const nowMs = performance.now();
      const dt = Math.min(0.05, (nowMs - lastFrameMs) / 1000);
      lastFrameMs = nowMs;
      const layers = layerRef.current;
      const simActive = simActiveRef.current;
      trafficGroup.visible = simActive && (layers.links || layers.vehicles);
      urbanFloodGroup.visible = layers.swe && urbanFloodGroup.visible;
      state.trafficCellMeshes.forEach((mesh) => { mesh.visible = layers.links; });
      if (state.vehicleMesh) state.vehicleMesh.visible = layers.vehicles && state.vehicleMesh.visible;
      state.basinCells.forEach((cell) => {
        cell.ground.visible = simActive && layers.cells;
        cell.water.visible = simActive && layers.water && cell.water.visible;
      });
      // Gentle opacity breathing on the SWE water sheet so the flood
      // surface reads as living water rather than a static overlay.
      const floodWater = state.urbanFloodWaterMesh;
      if (floodWater && state.urbanFloodGroup.visible) {
        floodWater.material.opacity =
          0.72 * (0.9 + 0.1 * Math.sin(performance.now() / 1200));
      }
      // River surge waves: crests travel downstream along the meandering
      // channel and surge harder once the dike has breached.
      const floodGroup = state.urbanFloodGroup;
      const waveMeta = floodGroup.userData as {
        waves?: Array<{ mesh: THREE.Mesh; j: number; speed: number; phase: number }>;
        channelX?: number[]; channelZ?: number[]; waveSurfaceY?: number; waveBoost?: number; ny?: number;
      };
      if (waveMeta.waves?.length && floodGroup.visible && waveMeta.channelX && waveMeta.channelZ) {
        const boost = waveMeta.waveBoost ?? 1;
        const ny = waveMeta.ny ?? waveMeta.channelX.length;
        const pulse = 0.55 + 0.45 * Math.sin(nowMs / 350);
        for (const wave of waveMeta.waves) {
          wave.j += wave.speed * dt * boost;
          if (wave.j >= ny - 1) wave.j -= ny - 1;
          const j0 = Math.floor(wave.j);
          const j1 = Math.min(ny - 1, j0 + 1);
          const f = wave.j - j0;
          const x = (waveMeta.channelX[j0] ?? 0) * (1 - f) + (waveMeta.channelX[j1] ?? 0) * f;
          const z = (waveMeta.channelZ[j0] ?? 0) * (1 - f) + (waveMeta.channelZ[j1] ?? 0) * f;
          wave.mesh.position.set(x, (waveMeta.waveSurfaceY ?? 0) + 0.3 * Math.sin(nowMs / 300 + wave.phase), z);
          const material = wave.mesh.material as THREE.MeshStandardMaterial;
          material.opacity = 0.55 * pulse * Math.min(1, boost);
          material.color.set(boost > 1 ? "#e0f2fe" : "#bae6fd");
          wave.mesh.visible = true;
        }
      } else if (waveMeta.waves) {
        waveMeta.waves.forEach((wave) => { wave.mesh.visible = false; });
      }
      // Ease the flood sheet toward its target level so the rise reads
      // as gradual inundation rather than a step change per snapshot.
      const sheet = state.floodSheet;
      if (sheet) {
        const goal = floodSheetGoal.current;
        sheet.visible = layers.sheet && goal.opacity > 0.01;
        if (sheet.visible) {
          sheet.position.y += (goal.y - sheet.position.y) * 0.07;
          sheet.material.opacity += (goal.opacity - sheet.material.opacity) * 0.07;
        }
      }
      controls.update();
      renderer.render(scene, camera);
    };
    render();

    const resizeObserver = new ResizeObserver(() => {
      if (!mount.clientWidth || !mount.clientHeight) return;
      camera.aspect = mount.clientWidth / mount.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(mount.clientWidth, mount.clientHeight);
    });
    resizeObserver.observe(mount);

    return () => {
      disposed = true;
      window.cancelAnimationFrame(animationFrame);
      resizeObserver.disconnect();
      state.dispose();
      scene.traverse((object) => {
        if (object instanceof THREE.Mesh) {
          object.geometry.dispose();
          const materials = Array.isArray(object.material) ? object.material : [object.material];
          materials.forEach((material) => material.dispose());
        }
      });
      sceneRef.current = null;
      setSceneReady(false);
    };
  }, []);

  // The API exposes the corridor's ordered synthetic links and CTM cell size.
  // Rebuild only the 3-D presentation layer when these dimensions arrive.
  useEffect(() => {
    const state = sceneRef.current;
    if (!state) return;
    const links = network.data?.links ?? [];
    const cellLength = network.data?.cell_length_m ?? DEFAULT_CELL_LENGTH_M;
    buildTrafficLayout(state, links, cellLength);
  }, [network.data, sceneReady]);

  // Each Flood-lite depth is rendered on its matching basin tile. There is no
  // artificial global water plane: dry cells remain dry independently.
  useEffect(() => {
    const state = sceneRef.current;
    if (!state) return;
    buildBasinLayout(state, basin.data?.cells ?? []);
  }, [basin.data, sceneReady]);

  useEffect(() => {
    const state = sceneRef.current;
    if (!state) return;
    const depths = currentFloodPoint?.depths_m ?? [];
    if (depths.length !== state.basinCells.length) {
      state.basinCells.forEach((cell) => { cell.water.visible = false; });
      return;
    }
    state.basinCells.forEach((cell, index) => {
      const depth = Math.max(0, depths[index] ?? 0);
      const displayHeight = depth * WATER_VERTICAL_EXAGGERATION;
      cell.water.visible = depth > 1e-6 && showWater;
      cell.water.scale.y = Math.max(0.02, displayHeight);
      cell.water.position.y = cell.groundTopY + displayHeight / 2;
      cell.water.material.opacity = 0.35 + 0.45 * clamp(depth / 0.2);
    });
  }, [basin.data, currentFloodPoint, showWater, sceneReady]);

  // Map the simulated max depth of the current minute onto the flood
  // sheet target. Depth is physical (metres from the solver); the world
  // height uses a display exaggeration so even centimetre floods read.
  useEffect(() => {
    const depth = result ? (currentFloodPoint?.max_depth_m ?? 0) : 0;
    if (!result || depth <= 1e-4) {
      floodSheetGoal.current = { y: -1000, opacity: 0 };
      return;
    }
    floodSheetGoal.current = {
      y: -3.6 + Math.min(depth, 1.5) * 70,
      opacity: clamp(depth / 0.12) * 0.5,
    };
  }, [result, currentFloodPoint, sceneReady]);

  useEffect(() => {
    const state = sceneRef.current;
    if (!state || !sweResult) return;
    buildUrbanFloodLayout(state, sweResult);
    applyUrbanFloodFrame(state, sweResult, sweFrameIndex, showSweWater);
    // Frame the new 2-D flood grid (centred at z = 160): glide the camera
    // over with animejs instead of snapping, so the reveal reads as a shot.
    const camTo = new THREE.Vector3(0, 210, 580);
    const tgtTo = new THREE.Vector3(0, 4, 160);
    if (prefersReducedMotion()) {
      state.camera.position.copy(camTo);
      state.controls.target.copy(tgtTo);
      state.controls.update();
    } else {
      const camFrom = state.camera.position.clone();
      const tgtFrom = state.controls.target.clone();
      const tween = { t: 0 };
      animate(tween, {
        t: 1,
        duration: 1200,
        ease: "out(3)",
        onUpdate: () => {
          state.camera.position.lerpVectors(camFrom, camTo, tween.t);
          state.controls.target.lerpVectors(tgtFrom, tgtTo, tween.t);
          state.controls.update();
        },
      });
    }
  }, [sweResult, sceneReady]);

  useEffect(() => {
    const state = sceneRef.current;
    if (!state || !sweResult) return;
    applyUrbanFloodFrame(state, sweResult, sweFrameIndex, showSweWater);
  }, [sweResult, sweFrameIndex, showSweWater, sceneReady]);

  // Auto-play the SWE snapshots so the flood visibly evolves over the
  // simulated horizon instead of appearing as one static final state.
  useEffect(() => {
    if (!swePlaying || !sweResult) return;
    const timer = window.setInterval(() => {
      setSweFrameIndex((index) => {
        if (index >= sweResult.snapshots.length - 1) {
          setSwePlaying(false);
          return index;
        }
        return index + 1;
      });
    }, 550);
    return () => window.clearInterval(timer);
  }, [swePlaying, sweResult]);

  // Drive road-cell colours and vehicle markers from the stored CTM state.
  useEffect(() => {
    const state = sceneRef.current;
    if (!state) return;
    if (currentTrafficPoint) applyTrafficSnapshot(state, currentTrafficPoint);
    if (state.vehicleMesh) state.vehicleMesh.visible = showVehicles && state.vehicleMesh.visible;
  }, [currentTrafficPoint, showVehicles, sceneReady, network.data]);

  useEffect(() => {
    if (!result) {
      setPlaying(false);
      return;
    }
    const maxIndex = Math.max(0, seriesLength - 1);
    setMinuteIndex((index) => Math.min(index, maxIndex));
  }, [result, seriesLength]);

  // Playback advances through the saved one-minute snapshots, not an
  // unrelated animation clock; every frame therefore corresponds to solver output.
  useEffect(() => {
    if (!playing || !result) return;
    const timer = window.setInterval(() => {
      setMinuteIndex((index) => {
        if (index >= seriesLength - 1) {
          setPlaying(false);
          return index;
        }
        return index + 1;
      });
    }, Math.max(100, 850 / speed));
    return () => window.clearInterval(timer);
  }, [playing, result, seriesLength, speed]);

  const runList = runs.data?.runs ?? [];
  const vehicleSeries = useMemo(
    () => trafficSeries.map((point) => point.vehicles_in_network),
    [trafficSeries],
  );
  const speedSeries = useMemo(
    () => trafficSeries.map((point) => point.average_speed_kmh),
    [trafficSeries],
  );
  const depthSeries = useMemo(
    () => floodSeries.map((point) => point.max_depth_m),
    [floodSeries],
  );
  const renderedCells = currentTrafficPoint?.cell_states?.length ?? 0;
  const sceneCellIds = sceneRef.current?.visualCells;
  const snapshotCellIds = new Set(currentTrafficPoint?.cell_states?.map((cell) => cell.id) ?? []);
  const trafficCellMismatch = Boolean(
    result && currentTrafficPoint && sceneReady && renderedCells > 0 &&
    (renderedCells !== (sceneCellIds?.size ?? 0) ||
      [...(sceneCellIds?.keys() ?? [])].some((id) => !snapshotCellIds.has(id))),
  );
  const floodCellMismatch = Boolean(
    result && basin.data && floodSeries.some((point) => point.depths_m.length !== basin.data?.cells.length),
  );
  const renderedPcu = currentTrafficPoint?.cell_states?.reduce(
    (sum, cell) => sum + cell.count_pcu,
    0,
  ) ?? 0;
  const displayMinute = currentTrafficPoint?.minute ?? currentFloodPoint?.minute ?? 0;
  const currentSweFrame = sweResult?.snapshots[Math.min(sweFrameIndex, Math.max(0, (sweResult?.snapshots.length ?? 1) - 1))];

  return (
    <div>
      <PageHeading
        eyebrow="TRỰC QUAN 3-D"
        title="Địa hình & mô phỏng"
        description="Một bản đồ thống nhất: đô thị và hành lang CTM phía bắc, sông và đê ở giữa, đồng bằng ngập SWE-2D và lưu vực Flood-lite phía nam. Dữ liệu mô phỏng là thật; bố cục không gian là tổng hợp, chưa phải bản đồ địa lý Hà Nội hoặc DEM đã khảo sát."
      />
      {formError && <Notice tone="error">{formError}</Notice>}
      {runState.isError && <Notice tone="error">Tạo scenario/run thất bại.</Notice>}
      {network.isError && <Notice tone="warning">Không tải được cấu hình mạng mô phỏng.</Notice>}
      {basin.isError && <Notice tone="warning">Không tải được cấu hình lưu vực mô phỏng.</Notice>}

      <section className="panel">
        <h3 style={{ marginTop: 0 }}>Chạy mô phỏng trực tiếp</h3>
        <div className="form-grid">
          <label className="field"><span>Seed</span>
            <input type="number" value={inputs.seed} onChange={setNumber("seed")} /></label>
          <label className="field"><span>Thời lượng (phút)</span>
            <input type="number" min={5} max={120} value={inputs.duration_minutes} onChange={setNumber("duration_minutes")} /></label>
          <label className="field"><span>Nhu cầu (PCU/h)</span>
            <input type="number" value={inputs.demand_pcu_per_hour} onChange={setNumber("demand_pcu_per_hour")} /></label>
          <label className="field"><span>Giảm cầu (%)</span>
            <input type="number" min={0} max={100} value={inputs.demand_reduction_percent} onChange={setNumber("demand_reduction_percent")} /></label>
          <label className="field"><span>Mưa (mm/h)</span>
            <input type="number" min={0} max={500} value={inputs.rainfall_intensity_mm_per_hour} onChange={setNumber("rainfall_intensity_mm_per_hour")} /></label>
          <label className="field"><span>Curve number</span>
            <input type="number" min={30} max={100} value={inputs.curve_number} onChange={setNumber("curve_number")} /></label>
          <label className="field"><span>Link đóng</span>
            <select
              value={inputs.closed_link_id ?? ""}
              onChange={(event) => setInputs((previous) => ({
                ...previous,
                closed_link_id: event.target.value || null,
              }))}
            >
              <option value="">— không —</option>
              {LINK_ORDER.map((id) => <option key={id} value={id}>{id}</option>)}
            </select>
          </label>
          <label className="field"><span>Hồ sơ mưa</span>
            <select
              value={inputs.rainfall_profile}
              onChange={(event) => setInputs((previous) => ({
                ...previous,
                rainfall_profile: event.target.value as ScenarioInput["rainfall_profile"],
              }))}
            >
              <option value="uniform">uniform</option>
              <option value="idf_alternating_block">idf_alternating_block</option>
            </select>
          </label>
          <label className="field"><span>Edge depth</span>
            <select
              value={inputs.edge_depth_mode}
              onChange={(event) => setInputs((previous) => ({
                ...previous,
                edge_depth_mode: event.target.value as ScenarioInput["edge_depth_mode"],
              }))}
            >
              <option value="max">max</option>
              <option value="length_weighted">length_weighted</option>
            </select>
          </label>
          <label className="field" style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
            <input
              type="checkbox"
              checked={inputs.couple_flood_to_traffic}
              onChange={(event) => setInputs((previous) => ({
                ...previous,
                couple_flood_to_traffic: event.target.checked,
              }))}
            />
            <span>Couple flood→traffic</span>
          </label>
          <label className="field" style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
            <input
              type="checkbox"
              checked={inputs.enable_pumps}
              onChange={(event) => setInputs((previous) => ({
                ...previous,
                enable_pumps: event.target.checked,
              }))}
            />
            <span>Bật bơm</span>
          </label>
        </div>
        {inputs.rainfall_profile === "idf_alternating_block" && (
          <div className="form-grid" style={{ marginTop: 8 }}>
            <label className="field"><span>IDF a</span>
              <input type="number" step="0.01" value={inputs.idf_parameters?.a ?? 300}
                onChange={(event) => setInputs((previous) => ({ ...previous, idf_parameters: {
                  a: Number(event.target.value), b: previous.idf_parameters?.b ?? 0.2,
                  c: previous.idf_parameters?.c ?? 0.9,
                  block_minutes: previous.idf_parameters?.block_minutes ?? 6,
                } }))} /></label>
            <label className="field"><span>IDF b</span>
              <input type="number" step="0.01" value={inputs.idf_parameters?.b ?? 0.2}
                onChange={(event) => setInputs((previous) => ({ ...previous, idf_parameters: {
                  a: previous.idf_parameters?.a ?? 300, b: Number(event.target.value),
                  c: previous.idf_parameters?.c ?? 0.9,
                  block_minutes: previous.idf_parameters?.block_minutes ?? 6,
                } }))} /></label>
            <label className="field"><span>IDF c</span>
              <input type="number" step="0.01" value={inputs.idf_parameters?.c ?? 0.9}
                onChange={(event) => setInputs((previous) => ({ ...previous, idf_parameters: {
                  a: previous.idf_parameters?.a ?? 300, b: previous.idf_parameters?.b ?? 0.2,
                  c: Number(event.target.value),
                  block_minutes: previous.idf_parameters?.block_minutes ?? 6,
                } }))} /></label>
            <label className="field"><span>Block (phút)</span>
              <input type="number" value={inputs.idf_parameters?.block_minutes ?? 6}
                onChange={(event) => setInputs((previous) => ({ ...previous, idf_parameters: {
                  a: previous.idf_parameters?.a ?? 300, b: previous.idf_parameters?.b ?? 0.2,
                  c: previous.idf_parameters?.c ?? 0.9,
                  block_minutes: Number(event.target.value),
                } }))} /></label>
          </div>
        )}
        <div className="button-row" style={{ marginTop: 10, flexWrap: "wrap" }}>
          <button className="button" onClick={runLive} disabled={runState.isLoading}>
            {runState.isLoading ? "Đang chạy…" : "Chạy CTM + Flood-lite"}
          </button>
          <label className="field" style={{ minWidth: 210 }}>
            <span>Phương pháp ngập 2-D</span>
            <select value={sweMethod} onChange={(event) => setSweMethod(event.target.value as "local_inertial" | "diffusive_wave")}>
              <option value="local_inertial">Local inertial</option>
              <option value="diffusive_wave">Diffusive wave</option>
            </select>
          </label>
          <label className="field" style={{ minWidth: 170 }}>
            <span>Cấp độ vỡ đê</span>
            <select value={breachSpan} onChange={(event) => setBreachSpan(Number(event.target.value) as 1 | 2 | 3)}>
              <option value={1}>Nhỏ — 1 đoạn ngắn</option>
              <option value={2}>Vừa — 1 đoạn dài</option>
              <option value={3}>Lớn — 1 đoạn rất dài</option>
            </select>
          </label>
          <button className="button button-outline" onClick={() => void runUrbanFlood2D("urban_flood2d")} disabled={sweRunState.isLoading}>
            {sweRunState.isLoading ? "Đang giải ngập 2-D…" : "Chạy lõi ngập 2-D"}
          </button>
          <button className="button button-primary" onClick={() => void runUrbanFlood2D("swe2d")} disabled={sweRunState.isLoading}>
            {sweRunState.isLoading ? "Đang giải Saint-Venant…" : "Chạy Saint-Venant 2-D (địa hình + vỡ đê)"}
          </button>
        </div>
        {sweError && <Notice tone="error">{sweError}</Notice>}
      </section>

      <section className="panel">
        <div className="form-grid">
          <label className="field">
            <span>Run đã lưu / vừa chạy</span>
            <select value={runId} onChange={(event) => {
              setRunId(event.target.value);
              setMinuteIndex(0);
              setPlaying(false);
            }}>
              <option value="">— Chọn run —</option>
              {runList.map((run) => (
                <option key={run.id} value={run.id}>
                  {run.id} · {run.createdAt?.slice(0, 10)}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Phút mô phỏng: {displayMinute}</span>
            <input
              type="range"
              min={0}
              max={Math.max(0, seriesLength - 1)}
              value={Math.min(minuteIndex, Math.max(0, seriesLength - 1))}
              onChange={(event) => setMinuteIndex(Number(event.target.value))}
              disabled={!result || seriesLength === 0}
            />
          </label>
          <label className="field">
            <span>Tốc độ phát: {speed}×</span>
            <input type="range" min={1} max={8} value={speed}
              onChange={(event) => setSpeed(Number(event.target.value))} />
          </label>
          <div className="button-row">
            <button className="button button-outline" onClick={() => setPlaying((value) => !value)} disabled={!result}>
              {playing ? "Tạm dừng" : "Phát"}
            </button>
          </div>
        </div>
        <div className="button-row" style={{ marginTop: 8, flexWrap: "wrap" }}>
          {(
            [
              ["links", "Ô CTM / tuyến", showLinks, setShowLinks],
              ["water", "Nước theo ô", showWater, setShowWater],
              ["cells", "Ô lưu vực", showCells, setShowCells],
              ["vehicles", "Xe đại diện", showVehicles, setShowVehicles],
              ["sheet", "Mặt nước dâng theo phút", showFloodSheet, setShowFloodSheet],
            ] as const
          ).map(([key, label, checked, setter]) => (
            <label key={key} className="field" style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
              <input type="checkbox" checked={checked} onChange={(event) => setter(event.target.checked)} />
              <span>{label}</span>
            </label>
          ))}
        </div>
      </section>

      {sweResult && (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <div className="eyebrow">MOD-HYD · SWE-2D</div>
              <h2>Ngập 2-D trên lưới tính toán</h2>
            </div>
            <span className="unit-tag">{sweResult.method}</span>
          </div>
          <div className="form-grid">
            <label className="field">
              <span>Snapshot · t = {currentSweFrame?.t_s.toFixed(2) ?? "0"} s · frame {sweFrameIndex + 1}/{sweResult.snapshots.length}</span>
              <input type="range" min={0} max={Math.max(0, sweResult.snapshots.length - 1)}
                value={Math.min(sweFrameIndex, Math.max(0, sweResult.snapshots.length - 1))}
                onChange={(event) => {
                  setSweFrameIndex(Number(event.target.value));
                  setSwePlaying(false);
                }} />
            </label>
            <div className="button-row" style={{ alignItems: "flex-end" }}>
              <button
                className="button button-outline button-small"
                onClick={() => setSwePlaying((value) => !value)}
              >
                {swePlaying ? "Tạm dừng lũ" : "Phát theo thời gian"}
              </button>
            </div>
            <label className="field" style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
              <input type="checkbox" checked={showSweWater} onChange={(event) => setShowSweWater(event.target.checked)} />
              <span>Hiển thị lớp nước SWE-2D</span>
            </label>
          </div>
          <div className="chart-caption">
            <span>{sweResult.grid.nx}×{sweResult.grid.ny} ô · {sweResult.grid.dx_m}×{sweResult.grid.dy_m} m · row-major-yx{currentSweFrame?.flooded_area_ha !== undefined ? ` · ngập ${currentSweFrame.flooded_area_ha.toFixed(1)} ha · |u|max ${(currentSweFrame.max_speed_mps ?? 0).toFixed(2)} m/s` : ""}{sweResult.breach ? (currentSweFrame && currentSweFrame.t_s >= sweResult.breach.time_s ? " · ĐÊ ĐÃ VỠ" : " · đê còn nguyên") : ""}</span>
            <span>Độ sâu cực đại {currentSweFrame?.max_depth_m.toFixed(4) ?? "0"} m · thể tích {currentSweFrame?.total_volume_m3.toFixed(2) ?? "0"} m³ · sai số cân bằng {sweResult.mass_balance_error_m3.toExponential(2)} m³ · Fr cực đại {sweResult.validity.max_froude_observed?.toFixed(3) ?? "—"}</span>
          </div>
          {sweResult.method === "shallow_water" ? (
            <Notice tone="warning">
              Saint-Venant 2-D đầy đủ (tái dựng thủy tĩnh + Rusanov, Manning bán ẩn) trên địa hình tổng hợp: sông giữ giữa hai đê, đê phía đông vỡ ở t = {sweResult.breach?.time_s ?? "—"} s. Cao độ đáy và độ sâu nước dùng chung một hệ số đứng ({TERRAIN_VERTICAL_SCALE} đơn vị/m), nên mặt nước z + h đúng hình học. Dữ liệu là tổng hợp (nhãn U), chưa phải DEM Hà Nội; solver đã đối chiếu nghiệm giải tích Ritter/Stoker và lake-at-rest.
            </Notice>
          ) : (
            <Notice tone="warning">Lưới SWE-2D hiện là synthetic / chưa georeference. Đáy mặc định bằng phẳng nếu không truyền DEM; chiều cao nước phóng đại 40× chỉ để hiển thị, không thay đổi dữ liệu vật lý. Nếu Fr cực đại ≥ 1, kết quả vượt miền hợp lệ subcritical của §7.5. Đây là kết quả solver 2-D riêng, chưa thay thế Flood-lite trong run chính.</Notice>
          )}
        </section>
      )}

      {result && (
        <section className="panel">
          <h3 style={{ marginTop: 0 }}>Chuỗi thời gian mô phỏng</h3>
          <div style={{ display: "flex", gap: 18, flexWrap: "wrap" }}>
            <Sparkline data={vehicleSeries} color="#fbbf24" label="PCU trong mạng" />
            <Sparkline data={speedSeries} color="#34d399" label="Tốc độ trung bình (km/h)" />
            <Sparkline data={depthSeries} color="#38bdf8" label="Độ sâu lũ cực đại (m)" />
          </div>
          <div className="chart-caption" style={{ marginTop: 8 }}>
            <span>
              Delay {result.baseline.metrics.delay_pcu_hours.toFixed(3)} PCU·h ·
              speed {result.baseline.metrics.average_speed_kmh.toFixed(1)} km/h ·
              exited {result.baseline.metrics.exited_pcu.toFixed(1)} PCU
            </span>
            <span>{result.baseline.validity?.status ?? ""}</span>
          </div>
        </section>
      )}

      <section className="panel panel-large">
        <div
          ref={mountRef}
          className="viewer-mount"
          style={{
            width: "100%",
            height: "62vh",
            minHeight: 460,
            borderRadius: 10,
            overflow: "hidden",
            background: "#0b1220",
          }}
        />
        <div className="chart-caption" style={{ marginTop: 8 }}>
          <span>
            3D hiển thị {renderedCells} cell CTM · {renderedPcu.toFixed(2)} PCU (tổng cell) ·
            {currentFloodPoint?.depths_m?.length ?? 0} ô Flood-lite · độ sâu cực đại{' '}
            {currentFloodPoint ? `${currentFloodPoint.max_depth_m.toFixed(3)} m` : "—"}. Màu cell: xanh = gần tốc độ tự do, vàng = giảm tốc, đỏ = chậm;
            nước phóng đại đứng 40× (chỉ để hiển thị). Xe là marker occupancy, không phải trajectory từng xe.
          </span>
          <span>
            {network.data ? `${network.data.links.length} tuyến · ` : ""}
            {basin.data?.cells.length ?? 0} ô lưu vực · địa hình procedural / chưa georeference
          </span>
        </div>
        {result && renderedCells === 0 && (
          <Notice tone="warning">
            Run này được lưu từ phiên bản cũ nên chưa có cell_states; hãy chạy lại mô phỏng để xem giao thông chi tiết trên 3D.
          </Notice>
        )}
        {trafficCellMismatch && (
          <Notice tone="warning">Số cell trạng thái không khớp cấu hình mạng; lớp giao thông chi tiết đã được ẩn để tránh hiển thị sai.</Notice>
        )}
        {floodCellMismatch && (
          <Notice tone="warning">Số độ sâu Flood-lite không khớp số ô lưu vực; lớp nước đã được ẩn để tránh gán sai ô.</Notice>
        )}
      </section>
    </div>
  );
}
