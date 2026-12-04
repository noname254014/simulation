import { useEffect, useMemo, useRef, useState } from "react";
import {
  Cartesian2,
  Cartesian3,
  ConstantProperty,
  ColorMaterialProperty,
  CallbackProperty,
  Color,
  Math as CesiumMath,
  Rectangle,
  UrlTemplateImageryProvider,
  Viewer,
  type Entity,
  type PolylineGraphics,
} from "cesium";
import "cesium/Build/Cesium/Widgets/widgets.css";
import {
  useCreateRunMutation,
  useCreateScenarioMutation,
  useNetworkQuery,
  useRunQuery,
  useRunsQuery,
} from "../api/api";
import type { ScenarioInput, TrafficPoint } from "../api/types";
import { animate, prefersReducedMotion } from "../lib/animate";
import { Notice, PageHeading } from "../components/Ui";
import {
  readSwe2DOverlay,
  SWE_OVERLAY_STORAGE_KEY,
  type Swe2DOverlay,
} from "../lib/sweOverlay";

/**
 * Cesium city viewer: real OSM raster basemap (no ion token) + simulation
 * layers mapped by lat/lon from viewer_map.json. Engine returns states;
 * this page only renders them. All inputs synthetic/U — corridor geometry
 * is NOT real Hanoi roads.
 */

const LINK_ORDER = ["edge-01", "edge-02", "edge-03", "edge-04"];
const VEHICLES_PER_PCU = 0.12;
const MAX_VEHICLES = 160;

function cssColor(hex: string): Color {
  return Color.fromCssColorString(hex);
}

function congestionColor(ratio: number): Color {
  const r = Math.min(1, Math.max(0, ratio));
  if (r < 0.5) {
    return Color.lerp(cssColor("#2563eb"), cssColor("#f59e0b"), r * 2, new Color());
  }
  return Color.lerp(cssColor("#f59e0b"), cssColor("#dc2626"), (r - 0.5) * 2, new Color());
}

function depthColor(k: number): Color {
  // xanh nuoc -> vang -> do theo ti le do sau max
  const c = new Color();
  if (k < 0.5) Color.lerp(cssColor("#0e7490"), cssColor("#f59e0b"), k * 2, c);
  else Color.lerp(cssColor("#f59e0b"), cssColor("#dc2626"), (k - 0.5) * 2, c);
  c.alpha = 0.75;
  return c;
}

const DEFAULT_INPUTS: ScenarioInput = {
  seed: 7,
  duration_minutes: 30,
  demand_pcu_per_hour: 1500,
  closed_link_id: null,
  micro_link_id: null,
  demand_reduction_percent: 10,
  rainfall_intensity_mm_per_hour: 20,
  curve_number: 90,
  rainfall_profile: "uniform",
  idf_parameters: null,
  couple_flood_to_traffic: true,
  edge_depth_mode: "max",
  enable_pumps: false,
};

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
  const w = 260;
  const max = Math.max(...data, 1e-9);
  const min = Math.min(...data, 0);
  const range = max - min || 1;
  const pts = data
    .map((v, i) => {
      const x = (i / Math.max(1, data.length - 1)) * w;
      const y = height - 4 - ((v - min) / range) * (height - 8);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  const lineRef = useRef<SVGPolylineElement>(null);
  const dataKey = data.join(",");

  useEffect(() => {
    const line = lineRef.current;
    if (!line || prefersReducedMotion()) return;
    const length = line.getTotalLength();
    line.style.strokeDasharray = `${length}`;
    line.style.strokeDashoffset = `${length}`;
    animate(line, {
      strokeDashoffset: [length, 0],
      duration: 700,
      ease: "out(3)",
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dataKey]);

  return (
    <div className="sparkline">
      <div className="sparkline-label">{label}</div>
      <svg width={w} height={height}>
        <polyline ref={lineRef} points={pts} fill="none" stroke={color} strokeWidth="1.5" />
      </svg>
    </div>
  );
}

// ---------- link geometry in lat/lon (local tangent meters -> degrees) ----------

interface LinkGeom {
  id: string;
  lons: number[];
  lats: number[];
  cum: number[]; // cumulative meters at each vertex (from polyline_m)
  length: number;
  entity: Entity;
}

interface VehicleAgent {
  linkId: string;
  dist: number;
  lane: number;
}

interface SweDisplayCell {
  entity: Entity;
  sourceIndices: number[];
}

export function CityGlobePage() {
  const runs = useRunsQuery(50);
  const network = useNetworkQuery();
  const [createScenario] = useCreateScenarioMutation();
  const [createRun, runState] = useCreateRunMutation();

  const [runId, setRunId] = useState("");
  const detail = useRunQuery(runId, { skip: !runId });
  const mountRef = useRef<HTMLDivElement>(null);
  const [minute, setMinute] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [inputs, setInputs] = useState<ScenarioInput>(DEFAULT_INPUTS);
  const [formError, setFormError] = useState("");
  const [showLinks, setShowLinks] = useState(true);
  const [showWater, setShowWater] = useState(true);
  const [showCells, setShowCells] = useState(true);
  const [showVehicles, setShowVehicles] = useState(true);
  const [showRain, setShowRain] = useState(true);
  const [sweOverlay, setSweOverlay] = useState<Swe2DOverlay | null>(readSwe2DOverlay);
  const [sweFrame, setSweFrame] = useState(0);
  const [showSwe, setShowSwe] = useState(Boolean(sweOverlay));
  const [viewerState, setViewerState] = useState<"loading" | "ok" | "error">("loading");

  const viewerMap = network.data?.viewer_map;
  const linkMeta = useMemo(() => {
    const m = new Map<string, { lanes: number; freeSpeedKmh: number; lengthM: number }>();
    for (const l of network.data?.links ?? []) {
      m.set(l.id, {
        lanes: l.lanes,
        freeSpeedKmh: l.free_speed_mps * 3.6,
        lengthM: l.length_m,
      });
    }
    return m;
  }, [network.data]);

  const cesiumRef = useRef<{
    viewer: Viewer;
    linkGeoms: Map<string, LinkGeom>;
    linkNext: Map<string, string | null>;
    cellEntities: Entity[];
    sweCellEntities: SweDisplayCell[];
    nodeEntities: Entity[];
    vehicleEntities: Entity[];
    rainEntity: Entity | null;
    extent: Rectangle | null;
    dispose: () => void;
  } | null>(null);
  const agentsRef = useRef<VehicleAgent[]>([]);
  const livePointRef = useRef<TrafficPoint | null>(null);

  // local tangent -> degrees (same formulas as viewer_map generator)
  const toDeg = useMemo(() => {
    if (!viewerMap) return null;
    const lat0 = viewerMap.anchor.lat;
    const lon0 = viewerMap.anchor.lon;
    const mPerDegLat = 111320.0;
    const mPerDegLon = 111320.0 * Math.cos((lat0 * Math.PI) / 180);
    return (x: number, y: number): [number, number] => [
      lon0 + x / mPerDegLon,
      lat0 + y / mPerDegLat,
    ];
  }, [viewerMap]);

  // ---------- live scenario run ----------
  const runLive = async () => {
    setFormError("");
    try {
      const sc = await createScenario({
        name: `3D-live-${Date.now()}`,
        description: "Chạy trực tiếp từ trang 3D",
        inputs,
      }).unwrap();
      const run = await createRun({ scenarioId: sc.scenario.id }).unwrap();
      setRunId(run.run.id);
      setMinute(0);
      setPlaying(true);
    } catch (e) {
      setFormError(e instanceof Error ? e.message : "Không chạy được mô phỏng.");
    }
  };

  const setNum = (key: keyof ScenarioInput) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setInputs((p) => ({ ...p, [key]: Number(e.target.value) }));

  // ---------- cesium viewer + simulation layers ----------
  useEffect(() => {
    const mount = mountRef.current;
    const map = viewerMap;
    if (!mount || !map || !toDeg) return;

    const viewer = new Viewer(mount, {
      baseLayer: false,
      baseLayerPicker: false,
      animation: false,
      timeline: false,
      geocoder: false,
      homeButton: false,
      sceneModePicker: false,
      navigationHelpButton: false,
      fullscreenButton: false,
      infoBox: false,
      selectionIndicator: false,
      requestRenderMode: false,
    });

    // real OSM raster basemap (no ion token required)
    viewer.imageryLayers.addImageryProvider(
      new UrlTemplateImageryProvider({
        url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        credit: "© OpenStreetMap contributors",
        maximumLevel: 19,
      }),
    );

    // ellipsoid basemap only: no terrain mesh — corridor is synthetic anyway
    // and world-terrain tiles need extra providers; documented limitation.

    const linkGeoms = new Map<string, LinkGeom>();
    const linkEntities = new Map<string, Entity>();

    // extent for camera + rain overlay
    let west = 180, east = -180, south = 90, north = -90;
    const eat = (lon: number, lat: number) => {
      west = Math.min(west, lon); east = Math.max(east, lon);
      south = Math.min(south, lat); north = Math.max(north, lat);
    };

    // links: polyline entities colored per minute from run output
    for (const lm of map.links) {
      const positions = lm.points.map((p) => Cartesian3.fromDegrees(p.lon, p.lat, 2));
      positions.forEach((_, i) => eat(lm.points[i]!.lon, lm.points[i]!.lat));
      const meta = linkMeta.get(lm.id);
      const widthM = Math.max(6, (meta?.lanes ?? 2) * 3.5);
      const entity = viewer.entities.add({
        id: `link-${lm.id}`,
        polyline: {
          positions,
          width: widthM,
          material: Color.fromCssColorString("#2563eb").withAlpha(0.9),
          clampToGround: true,
        },
      });
      // local-frame cumulative lengths from polyline_m
      const xs = lm.polyline_m.map((p) => p[0]);
      const ys = lm.polyline_m.map((p) => p[1]);
      const cum = [0];
      for (let i = 1; i < xs.length; i++) {
        cum.push(cum[i - 1]! + Math.hypot(xs[i]! - xs[i - 1]!, ys[i]! - ys[i - 1]!));
      }
      linkGeoms.set(lm.id, {
        id: lm.id,
        lons: lm.polyline_m.map((p) => toDeg(p[0], p[1])[0]),
        lats: lm.polyline_m.map((p) => toDeg(p[0], p[1])[1]),
        cum,
        length: cum[cum.length - 1] ?? 0,
        entity,
      });
      linkEntities.set(lm.id, entity);
    }

    // node markers + labels
    const nodeEntities: Entity[] = [];
    for (const [nid, n] of Object.entries(map.nodes)) {
      eat(n.lon, n.lat);
      nodeEntities.push(
        viewer.entities.add({
          position: Cartesian3.fromDegrees(n.lon, n.lat, 8),
          point: { pixelSize: 7, color: Color.fromCssColorString("#94a3b8"), outlineColor: Color.BLACK, outlineWidth: 1 },
          label: {
            text: nid,
            font: "11px sans-serif",
            fillColor: Color.fromCssColorString("#cbd5e1"),
            style: 2, // FILL_AND_OUTLINE
            pixelOffset: new Cartesian2(0, -22),
          },
        }),
      );
    }

    // basin cells: rectangle heatmap by depth class
    const cellEntities: Entity[] = [];
    for (const c of map.cells) {
      eat(c.lon, c.lat);
      const dLon = c.footprint_m / (111320 * Math.cos((c.lat * Math.PI) / 180));
      const dLat = c.footprint_m / 111320;
      cellEntities.push(
        viewer.entities.add({
          rectangle: {
            coordinates: Rectangle.fromDegrees(
              c.lon - dLon / 2, c.lat - dLat / 2, c.lon + dLon / 2, c.lat + dLat / 2,
            ),
            height: 4,
            material: Color.fromCssColorString("#0e7490").withAlpha(0.0),
            outline: true,
            outlineColor: Color.fromCssColorString("#22d3ee").withAlpha(0.5),
          },
        }),
      );
    }

    // Optional local SWE grid. Its center is placed at the declared synthetic
    // viewer anchor for display only; it is not a georeferenced flood product.
    const sweCellEntities: SweDisplayCell[] = [];
    if (sweOverlay) {
      const { nx, ny, dx_m, dy_m } = sweOverlay.grid;
      const strideX = Math.max(1, Math.ceil(nx / 50));
      const strideY = Math.max(1, Math.ceil(ny / 50));
      for (let j = 0; j < ny; j += strideY) {
        const rows = Math.min(strideY, ny - j);
        for (let i = 0; i < nx; i += strideX) {
          const columns = Math.min(strideX, nx - i);
          const sourceIndices: number[] = [];
          for (let y = j; y < j + rows; y++) {
            for (let x = i; x < i + columns; x++) sourceIndices.push(y * nx + x);
          }
          const widthM = columns * dx_m;
          const heightM = rows * dy_m;
          const xCenter = (i + columns / 2 - nx / 2) * dx_m;
          const yCenter = (j + rows / 2 - ny / 2) * dy_m;
          const [lon, lat] = toDeg(xCenter, yCenter);
          const dLon = widthM / (111320 * Math.cos((lat * Math.PI) / 180));
          const dLat = heightM / 111320;
          const entity = viewer.entities.add({
            show: true,
            rectangle: {
              coordinates: Rectangle.fromDegrees(
                lon - dLon / 2,
                lat - dLat / 2,
                lon + dLon / 2,
                lat + dLat / 2,
              ),
              height: 8,
              material: Color.fromCssColorString("#0e7490").withAlpha(0),
              outline: true,
              outlineColor: Color.fromCssColorString("#67e8f9").withAlpha(0.45),
            },
          });
          sweCellEntities.push({ entity, sourceIndices });
        }
      }
    }

    // rain overlay rectangle (intensity per minute)
    const pad = 0.01;
    const rainEntity = viewer.entities.add({
      rectangle: {
        coordinates: Rectangle.fromDegrees(west - pad, south - pad, east + pad, north + pad),
        height: 60,
        material: Color.fromCssColorString("#38bdf8").withAlpha(0.0),
      },
    });

    // vehicle entities: short polyline showing heading, position via callback
    const vehicleEntities: Entity[] = [];

    // local polylines kept for interpolation
    const localPolys = new Map<string, { xs: number[]; ys: number[]; cum: number[] }>();
    for (const lm of map.links) {
      const xs = lm.polyline_m.map((p) => p[0]);
      const ys = lm.polyline_m.map((p) => p[1]);
      const cum = [0];
      for (let i = 1; i < xs.length; i++) {
        cum.push(cum[i - 1]! + Math.hypot(xs[i]! - xs[i - 1]!, ys[i]! - ys[i - 1]!));
      }
      localPolys.set(lm.id, { xs, ys, cum });
    }
    const interpolateLocal = (linkId: string, dist: number) => {
      const g = localPolys.get(linkId)!;
      const d = Math.min(Math.max(dist, 0), (g.cum[g.cum.length - 1] ?? 0) - 1e-6);
      let i = 1;
      while (i < g.cum.length - 1 && (g.cum[i] ?? 0) < d) i++;
      const t = (d - (g.cum[i - 1] ?? 0)) / Math.max(1e-6, (g.cum[i] ?? 0) - (g.cum[i - 1] ?? 0));
      const x = (g.xs[i - 1] ?? 0) + ((g.xs[i] ?? 0) - (g.xs[i - 1] ?? 0)) * t;
      const y = (g.ys[i - 1] ?? 0) + ((g.ys[i] ?? 0) - (g.ys[i - 1] ?? 0)) * t;
      const dx = (g.xs[i] ?? 0) - (g.xs[i - 1] ?? 0);
      const dy = (g.ys[i] ?? 0) - (g.ys[i - 1] ?? 0);
      const [lon, lat] = toDeg(x, y);
      // heading clockwise from north, degrees
      const heading = CesiumMath.toDegrees(Math.atan2(dx, dy));
      return { lon, lat, heading };
    };
    // link topology for vehicle chaining
    const linkNext = new Map<string, string | null>();
    const byFrom = new Map(map.links.map((l) => [l.from_node, l.id]));
    for (const lm of map.links) {
      const nxt = byFrom.get(lm.to_node) ?? null;
      linkNext.set(lm.id, nxt === lm.id ? null : nxt);
    }

    // shared mutable state read by entity CallbackProperties
    const vehicleState: VehicleAgent[] = [];

    // vehicle kinematics loop: advance agents at simulated link speed
    let lastTick = performance.now();
    const vehTick = window.setInterval(() => {
      const now = performance.now();
      const dt = Math.min(0.25, (now - lastTick) / 1000);
      lastTick = now;
      const pt = livePointRef.current;
      const agents = agentsRef.current;
      // advance
      const alive: VehicleAgent[] = [];
      for (const a of agents) {
        const g = linkGeoms.get(a.linkId);
        if (!g) continue;
        const meta = linkMeta.get(a.linkId);
        const speedKmh = pt?.link_speeds_kmh?.[a.linkId] ?? meta?.freeSpeedKmh ?? 0;
        a.dist += (speedKmh / 3.6) * dt;
        let guard = 0;
        while (a.dist >= g.length && guard++ < 8) {
          const nxt = linkNext.get(a.linkId);
          if (!nxt) { a.dist = -1; break; }
          a.dist -= g.length;
          a.linkId = nxt;
          if (!linkGeoms.has(nxt)) break;
        }
        if (a.dist >= 0) alive.push(a);
      }
      agentsRef.current = alive;
      // write positions into entity callbacks via shared state array
      vehicleState.length = 0;
      for (const a of alive) vehicleState.push(a);
    }, 50);

    for (let i = 0; i < MAX_VEHICLES; i++) {
      const idx = i;
      const getAgent = () => vehicleState[idx];
      const ent = viewer.entities.add({
        show: false,
        polyline: {
          positions: new CallbackProperty(() => {
            const a = getAgent();
            if (!a) return [];
            const g = linkGeoms.get(a.linkId);
            if (!g) return [];
            const p = interpolateLocal(a.linkId, a.dist);
            const p2 = interpolateLocal(a.linkId, Math.min(g.length - 0.5, a.dist + 7));
            const h = 6;
            return [
              Cartesian3.fromDegrees(p.lon, p.lat, h),
              Cartesian3.fromDegrees(p2.lon, p2.lat, h),
            ];
          }, false),
          width: 3,
          material: Color.fromCssColorString("#fbbf24"),
          clampToGround: false,
        },
      });
      vehicleEntities.push(ent);
    }

    // camera: frame whole extent
    const rect = Rectangle.fromDegrees(west - pad, south - pad, east + pad, north + pad);
    viewer.camera.flyTo({
      destination: rect,
      duration: prefersReducedMotion() ? 0 : 1.6,
    });

    setViewerState("ok");

    cesiumRef.current = {
      viewer,
      linkGeoms,
      linkNext,
      cellEntities,
      sweCellEntities,
      nodeEntities,
      vehicleEntities,
      rainEntity,
      extent: rect,
      dispose: () => {
        window.clearInterval(vehTick);
        viewer.destroy();
      },
    };

    return () => {
      cesiumRef.current?.dispose();
      cesiumRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [viewerMap, toDeg, sweOverlay]);

  // ---------- imported SWE analysis overlay ----------
  useEffect(() => {
    const c = cesiumRef.current;
    const frame = sweOverlay?.snapshots[Math.min(sweFrame, (sweOverlay?.snapshots.length ?? 1) - 1)];
    if (!c || !sweOverlay || !frame) return;
    let maxDepth = 0;
    for (const depth of frame.depths_m) maxDepth = Math.max(maxDepth, depth);
    const exaggeration = viewerMap?.vertical_exaggeration?.water_depth_m_to_scene ?? 40;
    for (const displayCell of c.sweCellEntities) {
      let depth = 0;
      for (const sourceIndex of displayCell.sourceIndices) {
        depth = Math.max(depth, frame.depths_m[sourceIndex] ?? 0);
      }
      displayCell.entity.show = showSwe;
      const rectangle = displayCell.entity.rectangle;
      if (!rectangle) continue;
      rectangle.height = new ConstantProperty(8 + Math.min(120, depth * exaggeration));
      rectangle.material = new ColorMaterialProperty(
        depth > 0.005 ? depthColor(depth / Math.max(maxDepth, 1e-6)) : cssColor("#0e7490").withAlpha(0),
      );
    }
  }, [showSwe, sweFrame, sweOverlay, viewerMap, viewerState]);

  // ---------- apply run result ----------
  useEffect(() => {
    agentsRef.current = [];
    livePointRef.current = null;
    const c = cesiumRef.current;
    if (!c) return;
    // vehicle entity visibility follows layer + population
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [detail.data]);

  // ---------- per-minute overlay updates ----------
  useEffect(() => {
    const res = detail.data?.run.result;
    const c = cesiumRef.current;
    const map = viewerMap;
    if (!res || !c || !map) return;

    const tSeries = res.baseline.series;
    const tPt: TrafficPoint | undefined = tSeries[Math.min(minute, tSeries.length - 1)];
    livePointRef.current = tPt ?? null;

    // link colors from per-minute speeds
    const closedIds = new Set(
      (res.baseline.links ?? []).filter((l) => l.closed).map((l) => l.id),
    );
    for (const [id, g] of c.linkGeoms) {
      const meta = linkMeta.get(id);
      const speedKmh = tPt?.link_speeds_kmh?.[id];
      let ratio: number;
      if (closedIds.has(id)) ratio = 1;
      else if (speedKmh !== undefined && meta && meta.freeSpeedKmh > 0)
        ratio = Math.min(1, Math.max(0, 1 - speedKmh / meta.freeSpeedKmh));
      else {
        const link = (res.baseline.links ?? []).find((l) => l.id === id);
        ratio = Math.min(1, Math.max(0, link?.congestion_ratio ?? 0));
      }
      const mat = closedIds.has(id)
        ? Color.fromCssColorString("#7f1d1d")
        : congestionColor(ratio);
      const poly = g.entity.polyline as PolylineGraphics | undefined;
      if (poly) poly.material = new ColorMaterialProperty(mat.withAlpha(0.9));
    }

    // basin cells heatmap by depth
    const floodSeries = res.flood_lite.series;
    const fp = floodSeries[Math.min(minute, floodSeries.length - 1)];
    const maxDepth = Math.max(res.flood_lite.max_depth_m || 0.01, 1e-6);
    const exaggeration = map.vertical_exaggeration?.water_depth_m_to_scene ?? 40;
    const cellDepths = fp?.depths_m ?? [];
    c.cellEntities.forEach((ent, i) => {
      const d = cellDepths[i] ?? 0;
      const rectG = ent.rectangle;
      if (!rectG) return;
      rectG.height = new ConstantProperty(4 + Math.min(120, d * exaggeration));
      const k = Math.min(1, d / maxDepth);
      rectG.material = new ColorMaterialProperty(
        d > 0.005 ? depthColor(k) : cssColor("#0e7490").withAlpha(0),
      );
    });

    // reconcile vehicle agents to simulated occupancy
    const countsMap = tPt?.link_cells_counts;
    const agents = agentsRef.current;
    if (countsMap) {
      const desired = new Map<string, number>();
      for (const [id, counts] of Object.entries(countsMap)) {
        const pcu = counts.reduce((a, b) => a + b, 0);
        desired.set(id, Math.min(80, Math.round(pcu * VEHICLES_PER_PCU)));
      }
      for (const [id, g] of c.linkGeoms) {
        const target = desired.get(id) ?? 0;
        const onLink = agents.filter((a) => a.linkId === id);
        const diff = target - onLink.length;
        if (diff > 0) {
          const counts = countsMap[id] ?? [];
          const total = counts.reduce((a, b) => a + b, 0);
          const cellLen = g.length / Math.max(1, counts.length);
          for (let k = 0; k < diff; k++) {
            let r = Math.random() * Math.max(total, 1e-9);
            let cellIdx = counts.length - 1;
            for (let ci = 0; ci < counts.length; ci++) {
              r -= counts[ci] ?? 0;
              if (r <= 0) { cellIdx = ci; break; }
            }
            agents.push({
              linkId: id,
              dist: Math.min(g.length - 1, (cellIdx + Math.random()) * cellLen),
              lane: agents.length % 2,
            });
          }
        } else if (diff < 0) {
          const sorted = onLink.sort((a, b) => b.dist - a.dist);
          for (let k = 0; k < -diff; k++) {
            const idx = agents.indexOf(sorted[k]!);
            if (idx >= 0) agents.splice(idx, 1);
          }
        }
      }
    }

    // vehicle entity show flags: first N visible
    const n = Math.min(agents.length, MAX_VEHICLES);
    c.vehicleEntities.forEach((ent, i) => {
      ent.show = i < n;
    });

    // rain overlay intensity
    const rainMm = fp?.rainfall_depth_mm ?? 0;
    if (c.rainEntity?.rectangle) {
      c.rainEntity.rectangle.material = new ColorMaterialProperty(
        cssColor("#38bdf8").withAlpha(Math.min(0.35, rainMm / 30)),
      );
      c.rainEntity.show = showRain && rainMm > 0.01;
    }

    // layer toggles
    for (const g of c.linkGeoms.values()) g.entity.show = showLinks;
    c.cellEntities.forEach((e) => (e.show = showCells));
    void showWater; void showVehicles; void showRain;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [minute, detail.data, viewerMap, showLinks, showCells, showRain]);

  // ---------- playback ----------
  useEffect(() => {
    if (!playing) return;
    const res = detail.data?.run.result;
    if (!res) return;
    const maxMinute = Math.max(
      res.baseline.series.length - 1,
      res.flood_lite.series.length - 1,
      0,
    );
    const id = window.setInterval(
      () => {
        setMinute((m) => {
          if (m >= maxMinute) {
            setPlaying(false);
            return m;
          }
          return m + 1;
        });
      },
      Math.max(60, 500 / speed),
    );
    return () => window.clearInterval(id);
  }, [playing, speed, detail.data]);

  const runList = runs.data?.runs ?? [];
  const res = detail.data?.run.result;
  const seriesLen = res
    ? Math.max(res.baseline.series.length, res.flood_lite.series.length)
    : 0;

  const vehSeries = useMemo(
    () => (res ? res.baseline.series.map((p) => p.vehicles_in_network) : []),
    [res],
  );
  const speedSeries = useMemo(
    () => (res ? res.baseline.series.map((p) => p.average_speed_kmh) : []),
    [res],
  );
  const depthSeries = useMemo(
    () => (res ? res.flood_lite.series.map((p) => p.max_depth_m) : []),
    [res],
  );
  const sweSnapshotCount = sweOverlay?.snapshots.length ?? 0;
  const currentSweTime = sweOverlay?.snapshots[Math.min(sweFrame, Math.max(0, sweSnapshotCount - 1))]?.t;

  return (
    <div>
      <PageHeading
        eyebrow="THÀNH PHỐ 3-D"
        title="Hanoi City OS trên bản đồ thật"
        description="CesiumJS + nền bản đồ OpenStreetMap. Lớp SWE 2-D có thể nhập từ Phòng thí nghiệm; lưới được đặt quanh neo synthetic để xem hình thái, không phải georeference hay dự báo thực địa."
      />
      {formError && <Notice tone="error">{formError}</Notice>}
      {runState.isError && <Notice tone="error">Tạo scenario/run thất bại.</Notice>}
      {viewerState === "error" && <Notice tone="warning">Không khởi tạo được viewer Cesium.</Notice>}
      {sweOverlay && (
        <Notice tone="warning">
          SWE 2-D · t = {currentSweTime?.toFixed(3) ?? "—"} s · tọa độ lưới cục bộ, đặt giữa neo viewer synthetic · hiển thị tối đa 50×50 ô (gộp theo độ sâu cực đại).
        </Notice>
      )}

      <section className="panel">
        <h3 style={{ marginTop: 0 }}>Chạy mô phỏng trực tiếp</h3>
        <div className="form-grid">
          <label className="field"><span>Seed</span>
            <input type="number" value={inputs.seed} onChange={setNum("seed")} /></label>
          <label className="field"><span>Thời lượng (phút)</span>
            <input type="number" min={5} max={120} value={inputs.duration_minutes} onChange={setNum("duration_minutes")} /></label>
          <label className="field"><span>Nhu cầu (PCU/h)</span>
            <input type="number" value={inputs.demand_pcu_per_hour} onChange={setNum("demand_pcu_per_hour")} /></label>
          <label className="field"><span>Giảm cầu (%)</span>
            <input type="number" min={0} max={100} value={inputs.demand_reduction_percent} onChange={setNum("demand_reduction_percent")} /></label>
          <label className="field"><span>Mưa (mm/h)</span>
            <input type="number" min={0} max={500} value={inputs.rainfall_intensity_mm_per_hour} onChange={setNum("rainfall_intensity_mm_per_hour")} /></label>
          <label className="field"><span>Curve number</span>
            <input type="number" min={30} max={100} value={inputs.curve_number} onChange={setNum("curve_number")} /></label>
          <label className="field"><span>Link đóng</span>
            <select
              value={inputs.closed_link_id ?? ""}
              onChange={(e) =>
                setInputs((p) => ({ ...p, closed_link_id: e.target.value || null }))
              }
            >
              <option value="">— không —</option>
              {LINK_ORDER.map((id) => (
                <option key={id} value={id}>{id}</option>
              ))}
            </select>
          </label>
          <label className="field"><span>Focus zone IDM/MOBIL (CAR)</span>
            <select
              value={inputs.micro_link_id ?? ""}
              onChange={(e) => setInputs((p) => ({ ...p, micro_link_id: e.target.value || null }))}
            >
              <option value="">Tắt · toàn tuyến CTM</option>
              <option value="edge-02">edge-02 · đoạn giữa tuyến</option>
              <option value="edge-03">edge-03 · đoạn giữa tuyến</option>
            </select>
          </label>
          <label className="field"><span>Hồ sơ mưa</span>
            <select
              value={inputs.rainfall_profile}
              onChange={(e) =>
                setInputs((p) => ({
                  ...p,
                  rainfall_profile: e.target.value as ScenarioInput["rainfall_profile"],
                }))
              }
            >
              <option value="uniform">uniform</option>
              <option value="idf_alternating_block">idf_alternating_block</option>
            </select>
          </label>
          <label className="field"><span>Edge depth</span>
            <select
              value={inputs.edge_depth_mode}
              onChange={(e) =>
                setInputs((p) => ({
                  ...p,
                  edge_depth_mode: e.target.value as ScenarioInput["edge_depth_mode"],
                }))
              }
            >
              <option value="max">max</option>
              <option value="length_weighted">length_weighted</option>
            </select>
          </label>
          <label className="field" style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
            <input
              type="checkbox"
              checked={inputs.couple_flood_to_traffic}
              onChange={(e) => setInputs((p) => ({ ...p, couple_flood_to_traffic: e.target.checked }))}
            />
            <span>Couple flood→traffic</span>
          </label>
          <label className="field" style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
            <input
              type="checkbox"
              checked={inputs.enable_pumps}
              onChange={(e) => setInputs((p) => ({ ...p, enable_pumps: e.target.checked }))}
            />
            <span>Bật bơm</span>
          </label>
        </div>
        {inputs.rainfall_profile === "idf_alternating_block" && (
          <div className="form-grid" style={{ marginTop: 8 }}>
            <label className="field"><span>IDF a</span>
              <input type="number" step="0.01" defaultValue={inputs.idf_parameters?.a ?? 300}
                onChange={(e) => setInputs((p) => ({ ...p, idf_parameters: { a: Number(e.target.value), b: p.idf_parameters?.b ?? 0.2, c: p.idf_parameters?.c ?? 0.9, block_minutes: p.idf_parameters?.block_minutes ?? 6 } }))} /></label>
            <label className="field"><span>IDF b</span>
              <input type="number" step="0.01" defaultValue={inputs.idf_parameters?.b ?? 0.2}
                onChange={(e) => setInputs((p) => ({ ...p, idf_parameters: { a: p.idf_parameters?.a ?? 300, b: Number(e.target.value), c: p.idf_parameters?.c ?? 0.9, block_minutes: p.idf_parameters?.block_minutes ?? 6 } }))} /></label>
            <label className="field"><span>IDF c</span>
              <input type="number" step="0.01" defaultValue={inputs.idf_parameters?.c ?? 0.9}
                onChange={(e) => setInputs((p) => ({ ...p, idf_parameters: { a: p.idf_parameters?.a ?? 300, b: p.idf_parameters?.b ?? 0.2, c: Number(e.target.value), block_minutes: p.idf_parameters?.block_minutes ?? 6 } }))} /></label>
            <label className="field"><span>Block (phút)</span>
              <input type="number" defaultValue={inputs.idf_parameters?.block_minutes ?? 6}
                onChange={(e) => setInputs((p) => ({ ...p, idf_parameters: { a: p.idf_parameters?.a ?? 300, b: p.idf_parameters?.b ?? 0.2, c: p.idf_parameters?.c ?? 0.9, block_minutes: Number(e.target.value) } }))} /></label>
          </div>
        )}
        <div className="button-row" style={{ marginTop: 10 }}>
          <button className="button" onClick={runLive} disabled={runState.isLoading || !viewerMap}>
            {runState.isLoading ? "Đang chạy…" : "Chạy mô phỏng"}
          </button>
        </div>
      </section>

      <section className="panel">
        <div className="form-grid">
          <label className="field">
            <span>Run đã lưu / vừa chạy</span>
            <select value={runId} onChange={(e) => setRunId(e.target.value)}>
              <option value="">— Chọn run —</option>
              {runList.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.id} · {r.createdAt?.slice(0, 10)}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Phút mô phỏng: {minute}</span>
            <input
              type="range"
              min={0}
              max={Math.max(0, seriesLen - 1)}
              value={minute}
              onChange={(e) => setMinute(Number(e.target.value))}
              disabled={!res}
            />
          </label>
          <label className="field">
            <span>Tốc độ phát: {speed}×</span>
            <input
              type="range"
              min={1}
              max={8}
              value={speed}
              onChange={(e) => setSpeed(Number(e.target.value))}
            />
          </label>
          <div className="button-row">
            <button className="button button-outline" onClick={() => setPlaying((p) => !p)} disabled={!res}>
              {playing ? "Tạm dừng" : "Phát"}
            </button>
          </div>
          {sweOverlay && (
            <label className="field">
              <span>Snapshot SWE: {sweFrame + 1}/{sweSnapshotCount} · t={currentSweTime?.toFixed(3) ?? "—"} s</span>
              <input
                type="range"
                min={0}
                max={Math.max(0, sweSnapshotCount - 1)}
                value={Math.min(sweFrame, Math.max(0, sweSnapshotCount - 1))}
                onChange={(e) => setSweFrame(Number(e.target.value))}
              />
            </label>
          )}
        </div>
        <div className="button-row" style={{ marginTop: 8, flexWrap: "wrap" }}>
          {(
            [
              ["links", "Link", showLinks, setShowLinks],
              ["water", "Ô ngập", showWater, setShowWater],
              ["cells", "Heatmap ô", showCells, setShowCells],
              ["vehicles", "Xe", showVehicles, setShowVehicles],
              ["rain", "Lớp mưa", showRain, setShowRain],
            ] as const
          ).map(([key, label, val, setter]) => (
            <label key={key} className="field" style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
              <input type="checkbox" checked={val} onChange={(e) => setter(e.target.checked)} />
              <span>{label}</span>
            </label>
          ))}
          {sweOverlay && (
            <>
              <label className="field" style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
                <input type="checkbox" checked={showSwe} onChange={(e) => setShowSwe(e.target.checked)} />
                <span>SWE 2-D (lưới cục bộ)</span>
              </label>
              <button
                className="button button-outline"
                onClick={() => {
                  sessionStorage.removeItem(SWE_OVERLAY_STORAGE_KEY);
                  setSweOverlay(null);
                  setShowSwe(false);
                  setSweFrame(0);
                }}
              >
                Xóa lớp SWE
              </button>
            </>
          )}
        </div>
        {sweOverlay && (
          <p className="chart-caption" style={{ marginBottom: 0 }}>
            Lưới SWE được gộp theo khối, giữ độ sâu lớn nhất trong mỗi khối. Viewer chỉ đặt lưới cục bộ quanh neo synthetic; cần DEM/CRS thật trước khi dùng để định vị ngập.
          </p>
        )}
      </section>

      {res && (
        <section className="panel">
          <h3 style={{ marginTop: 0 }}>Chuỗi thời gian mô phỏng</h3>
          <div style={{ display: "flex", gap: 18, flexWrap: "wrap" }}>
            <Sparkline data={vehSeries} color="#fbbf24" label="Xe trong mạng (PCU)" />
            <Sparkline data={speedSeries} color="#34d399" label="Tốc độ TB (km/h)" />
            <Sparkline data={depthSeries} color="#38bdf8" label="Độ sâu lũ max (m)" />
          </div>
          <div className="chart-caption" style={{ marginTop: 8 }}>
            <span>Metrics: delay {res.baseline.metrics.delay_pcu_hours.toFixed(3)} PCU·h · speed {res.baseline.metrics.average_speed_kmh.toFixed(1)} km/h · exited {res.baseline.metrics.exited_pcu.toFixed(0)} PCU</span>
            <span>{res.baseline.validity?.status ?? ""}</span>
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
            Nền: bản đồ OpenStreetMap thật · neo {viewerMap?.anchor.lat.toFixed(4)}, {viewerMap?.anchor.lon.toFixed(4)} (synthetic).
          </span>
          <span>
            Link màu theo 1 − link_speeds_kmh/free_speed · ô ngập = heatmap depths_m · xe = polyline động học theo tốc độ mô phỏng · lớp mưa theo rainfall_depth_mm.
          </span>
        </div>
      </section>
    </div>
  );
}
