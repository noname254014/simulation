import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { STLLoader } from "three/examples/jsm/loaders/STLLoader.js";
import {
  useBasinQuery,
  useCreateRunMutation,
  useCreateScenarioMutation,
  useNetworkQuery,
  useRunQuery,
  useRunsQuery,
} from "../api/api";
import type { EngineResult, ScenarioInput } from "../api/types";
import { animate, prefersReducedMotion } from "../lib/animate";
import { Notice, PageHeading } from "../components/Ui";

/**
 * 3-D simulation viewer: Hanoi terrain STL (decorative, not georeferenced)
 * + overlay driven by ANY stored run OR a live scenario run created from
 * the parameter form. Layers: corridor links, flood water sheet, basin
 * cells (per-cell depths), vehicle particles, plus SVG time-series charts.
 * All labels synthetic/unverified.
 */

const LINK_ORDER = ["edge-01", "edge-02", "edge-03", "edge-04"];
const PATH_POINTS = 24;
const FREE_SPEED_KMH = 50; // approx corridor free speed for congestion proxy

function congestionColor(ratio: number): THREE.Color {
  const c = new THREE.Color();
  const r = Math.min(1, Math.max(0, ratio));
  if (r < 0.5) c.lerpColors(new THREE.Color("#2563eb"), new THREE.Color("#f59e0b"), r * 2);
  else c.lerpColors(new THREE.Color("#f59e0b"), new THREE.Color("#dc2626"), (r - 0.5) * 2);
  return c;
}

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

export function Globe3DPage() {
  const runs = useRunsQuery(50);
  const basin = useBasinQuery();
  const network = useNetworkQuery();
  const [createScenario] = useCreateScenarioMutation();
  const [createRun, runState] = useCreateRunMutation();

  const [runId, setRunId] = useState("");
  const detail = useRunQuery(runId, { skip: !runId });
  const mountRef = useRef<HTMLDivElement>(null);
  const [minute, setMinute] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [stlState, setStlState] = useState<"loading" | "ok" | "fallback">("loading");
  const [inputs, setInputs] = useState<ScenarioInput>(DEFAULT_INPUTS);
  const [formError, setFormError] = useState("");
  const [showLinks, setShowLinks] = useState(true);
  const [showWater, setShowWater] = useState(true);
  const [showCells, setShowCells] = useState(true);
  const [showVehicles, setShowVehicles] = useState(true);

  const sceneRef = useRef<{
    renderer: THREE.WebGLRenderer;
    scene: THREE.Scene;
    camera: THREE.PerspectiveCamera;
    controls: OrbitControls;
    linkMeshes: Map<string, THREE.Mesh>;
    water: THREE.Mesh;
    vehicles: THREE.Points;
    cells: THREE.Mesh[];
    pathCurve: THREE.CatmullRomCurve3;
    dispose: () => void;
  } | null>(null);
  const resultRef = useRef<EngineResult | null>(null);
  const minuteRef = useRef(0);
  minuteRef.current = minute;
  const layerRef = useRef({ links: true, water: true, cells: true, vehicles: true });
  layerRef.current = { links: showLinks, water: showWater, cells: showCells, vehicles: showVehicles };
  const speedRef = useRef(1);
  speedRef.current = speed;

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

  // ---------- three.js scene ----------
  useEffect(() => {
    const mount = mountRef.current;
    if (!mount) return;
    let disposed = false;

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(mount.clientWidth, mount.clientHeight);
    mount.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#0b1220");
    scene.fog = new THREE.Fog("#0b1220", 400, 1600);

    const camera = new THREE.PerspectiveCamera(55, mount.clientWidth / mount.clientHeight, 0.1, 5000);
    camera.position.set(0, 280, 460);

    if (!prefersReducedMotion()) {
      const camFrom = new THREE.Vector3(0, 700, 1050);
      const camTo = new THREE.Vector3(0, 280, 460);
      const intro = { t: 0 };
      animate(intro, {
        t: 1,
        duration: 1800,
        ease: "out(3)",
        onUpdate: () => camera.position.lerpVectors(camFrom, camTo, intro.t),
      });
    }

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.maxPolarAngle = Math.PI / 2.05;
    controls.target.set(0, 0, 0);

    scene.add(new THREE.AmbientLight(0xffffff, 0.55));
    const sun = new THREE.DirectionalLight(0xffffff, 1.1);
    sun.position.set(200, 400, 150);
    scene.add(sun);

    const fallback = new THREE.Mesh(
      new THREE.BoxGeometry(600, 60, 600),
      new THREE.MeshStandardMaterial({ color: "#1e293b", roughness: 1 }),
    );
    fallback.position.y = -30;
    fallback.visible = false;
    scene.add(fallback);

    const pathPoints: THREE.Vector3[] = [];
    for (let i = 0; i <= PATH_POINTS; i++) {
      const t = i / PATH_POINTS;
      pathPoints.push(new THREE.Vector3(-300 + t * 600, 8 + Math.sin(t * Math.PI) * 4, 0));
    }
    const pathCurve = new THREE.CatmullRomCurve3(pathPoints);

    const guideGeo = new THREE.BufferGeometry().setFromPoints(pathCurve.getPoints(64));
    const guide = new THREE.Line(
      guideGeo,
      new THREE.LineDashedMaterial({ color: "#475569", dashSize: 6, gapSize: 6 }),
    );
    scene.add(guide);

    const linkMeshes = new Map<string, THREE.Mesh>();
    LINK_ORDER.forEach((id, idx) => {
      const t0 = idx / LINK_ORDER.length;
      const t1 = (idx + 1) / LINK_ORDER.length;
      const mid = pathCurve.getPoint((t0 + t1) / 2);
      const tan = pathCurve.getTangent((t0 + t1) / 2);
      const mesh = new THREE.Mesh(
        new THREE.BoxGeometry(70, 6, 10),
        new THREE.MeshStandardMaterial({
          color: "#2563eb",
          emissive: "#2563eb",
          emissiveIntensity: 0.35,
          roughness: 0.6,
        }),
      );
      mesh.position.copy(mid);
      mesh.lookAt(mid.clone().add(tan));
      mesh.userData.linkId = id;
      scene.add(mesh);
      linkMeshes.set(id, mesh);
    });

    const water = new THREE.Mesh(
      new THREE.PlaneGeometry(700, 500),
      new THREE.MeshStandardMaterial({
        color: "#0ea5e9",
        transparent: true,
        opacity: 0.45,
        roughness: 0.15,
        metalness: 0.1,
      }),
    );
    water.rotation.x = -Math.PI / 2;
    water.position.y = -20;
    water.visible = false;
    scene.add(water);

    // basin cells: 3 boxes beside the corridor, height ∝ depth
    const cellMeshes: THREE.Mesh[] = [];
    for (let i = 0; i < 3; i++) {
      const mesh = new THREE.Mesh(
        new THREE.BoxGeometry(46, 1, 46),
        new THREE.MeshStandardMaterial({
          color: "#0e7490",
          transparent: true,
          opacity: 0.85,
          roughness: 0.4,
        }),
      );
      mesh.position.set(-160 + i * 160, -10, 140);
      mesh.visible = false;
      scene.add(mesh);
      cellMeshes.push(mesh);
    }

    const vehicleCount = 240;
    const vehiclePos = new Float32Array(vehicleCount * 3);
    const vehicleSeed = new Float32Array(vehicleCount);
    for (let i = 0; i < vehicleCount; i++) {
      const seed = Math.random();
      vehicleSeed[i] = seed;
      const p = pathCurve.getPoint(seed);
      vehiclePos[i * 3] = p.x;
      vehiclePos[i * 3 + 1] = p.y + 4;
      vehiclePos[i * 3 + 2] = p.z;
    }
    const vGeo = new THREE.BufferGeometry();
    vGeo.setAttribute("position", new THREE.BufferAttribute(vehiclePos, 3));
    const vehicles = new THREE.Points(
      vGeo,
      new THREE.PointsMaterial({ color: "#fbbf24", size: 3.2, sizeAttenuation: true }),
    );
    vehicles.userData = { seed: vehicleSeed, count: vehicleCount };
    vehicles.visible = false;
    scene.add(vehicles);

    const loader = new STLLoader();
    loader.load(
      "/api/v1/assets/hanoi-terrain.stl",
      (geometry) => {
        if (disposed) return;
        geometry.computeVertexNormals();
        const material = new THREE.MeshStandardMaterial({
          color: "#334155",
          roughness: 0.95,
          metalness: 0.05,
          flatShading: true,
        });
        const mesh = new THREE.Mesh(geometry, material);
        geometry.computeBoundingBox();
        const box = geometry.boundingBox!;
        const size = new THREE.Vector3();
        box.getSize(size);
        const scale = 700 / Math.max(size.x, size.z);
        mesh.scale.setScalar(scale);
        const center = new THREE.Vector3();
        box.getCenter(center);
        mesh.position.sub(center.multiplyScalar(scale));
        mesh.position.y = -size.y * scale * 0.5 - 10;
        scene.add(mesh);
        setStlState("ok");
      },
      undefined,
      () => {
        if (!disposed) {
          fallback.visible = true;
          setStlState("fallback");
        }
      },
    );

    let raf = 0;
    const clock = new THREE.Clock();
    const animate = () => {
      raf = requestAnimationFrame(animate);
      clock.getDelta();
      controls.update();

      const res = resultRef.current;
      const lay = layerRef.current;
      guide.visible = lay.links;
      water.visible = lay.water && !!res;
      vehicles.visible = lay.vehicles && !!res;
      cellMeshes.forEach((m) => (m.visible = lay.cells && !!res));
      linkMeshes.forEach((m) => (m.visible = lay.links));

      if (vehicles.visible && res) {
        const series = res.baseline.series;
        const pt = series[Math.min(minuteRef.current, series.length - 1)];
        const speedKmh = pt?.average_speed_kmh ?? 50;
        const v = vehicles.userData as { seed: Float32Array; count: number };
        const posAttr = vehicles.geometry.getAttribute("position") as THREE.BufferAttribute;
        const arr = posAttr.array as Float32Array;
        const flow = Math.min(1, (pt?.vehicles_in_network ?? 0) / 800);
        const active = Math.floor(v.count * Math.max(0.05, flow));
        for (let i = 0; i < v.count; i++) {
          if (i >= active) {
            arr[i * 3 + 1] = -999;
            continue;
          }
          const s = ((v.seed[i] ?? 0) + clock.elapsedTime * (speedKmh / 50) * 0.02 * speedRef.current) % 1;
          const p = pathCurve.getPoint(s);
          arr[i * 3] = p.x + Math.sin(i * 12.9898) * 3;
          arr[i * 3 + 1] = p.y + 5 + Math.cos(i * 78.233) * 2;
          arr[i * 3 + 2] = p.z + Math.cos(i * 4.1414) * 3;
        }
        posAttr.needsUpdate = true;
      }
      renderer.render(scene, camera);
    };
    animate();

    const onResize = () => {
      camera.aspect = mount.clientWidth / mount.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(mount.clientWidth, mount.clientHeight);
    };
    window.addEventListener("resize", onResize);

    sceneRef.current = {
      renderer, scene, camera, controls, linkMeshes, water, vehicles,
      cells: cellMeshes, pathCurve,
      dispose: () => {
        cancelAnimationFrame(raf);
        window.removeEventListener("resize", onResize);
        controls.dispose();
        renderer.dispose();
        mount.removeChild(renderer.domElement);
      },
    };

    return () => {
      disposed = true;
      sceneRef.current?.dispose();
      sceneRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // ---------- apply run result ----------
  useEffect(() => {
    const res = detail.data?.run.result ?? null;
    resultRef.current = res;
    const s = sceneRef.current;
    if (!s) return;
    if (!res) {
      s.water.visible = false;
      s.vehicles.visible = false;
      s.cells.forEach((m) => (m.visible = false));
      return;
    }
    const links = res.baseline.links ?? [];
    for (const link of links) {
      const mesh = s.linkMeshes.get(link.id);
      if (!mesh) continue;
      const ratio = Math.min(1, Math.max(0, link.congestion_ratio ?? 0));
      const mat = mesh.material as THREE.MeshStandardMaterial;
      mat.color.copy(congestionColor(ratio));
      mat.emissive.copy(congestionColor(ratio));
    }
    const maxMinutes = Math.max(
      res.baseline.series.length - 1,
      res.flood_lite.series.length - 1,
      0,
    );
    setMinute((m) => Math.min(m, maxMinutes));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [detail.data]);

  // ---------- per-minute overlay updates ----------
  useEffect(() => {
    const res = resultRef.current;
    const s = sceneRef.current;
    if (!res || !s) return;

    // network congestion proxy from average speed at this minute
    const tSeries = res.baseline.series;
    const tIdx = Math.min(minute, tSeries.length - 1);
    const tPt = tSeries[tIdx];
    const netCong = tPt
      ? Math.min(1, Math.max(0, 1 - (tPt.average_speed_kmh ?? FREE_SPEED_KMH) / FREE_SPEED_KMH))
      : 0;
    for (const link of res.baseline.links ?? []) {
      const mesh = s.linkMeshes.get(link.id);
      if (!mesh) continue;
      const finalRatio = Math.min(1, Math.max(0, link.congestion_ratio ?? 0));
      const blend = 0.4 * finalRatio + 0.6 * netCong;
      const mat = mesh.material as THREE.MeshStandardMaterial;
      mat.color.copy(congestionColor(blend));
      mat.emissive.copy(congestionColor(blend));
    }

    // flood water + basin cell depths at this minute
    const floodSeries = res.flood_lite.series;
    const fIdx = Math.min(minute, floodSeries.length - 1);
    const fp = floodSeries[fIdx];
    const maxDepth = res.flood_lite.max_depth_m || 0.01;
    const depth = fp?.max_depth_m ?? 0;
    const k = Math.min(1, depth / maxDepth);
    s.water.position.y = -20 + k * 60;
    const wmat = s.water.material as THREE.MeshStandardMaterial;
    wmat.opacity = 0.15 + k * 0.5;

    // per-cell depths -> box heights (depths_m parallel to basin.cells)
    const cellDepths = fp?.depths_m ?? [];
    const basinCells = basin.data?.cells ?? [];
    s.cells.forEach((mesh, i) => {
      const d = cellDepths[i] ?? 0;
      const cellArea = basinCells[i]?.area_m2 ?? 1;
      // scale: 1 m depth -> ~30 units tall (illustrative)
      const h = Math.max(0.5, Math.min(60, (d / Math.max(maxDepth, 0.01)) * 60));
      mesh.scale.y = h;
      mesh.position.y = -10 + h / 2;
      void cellArea;
    });
  }, [minute, detail.data, basin.data]);

  // ---------- playback ----------
  useEffect(() => {
    if (!playing) return;
    const res = resultRef.current;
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

  return (
    <div>
      <PageHeading
        eyebrow="TRỰC QUAN 3-D"
        title="Địa hình & mô phỏng"
        description="Terrain STL trang trí (chưa georeference). Overlay: link theo tắc đường, nước theo độ sâu lũ, 3 ô lưu vực theo depths_m từng ô, xe theo vehicles_in_network/tốc độ. Tất cả tham số synthetic/chưa hiệu chuẩn."
      />
      {stlState === "fallback" && (
        <Notice tone="warning">Không tải được STL — đang dùng khối dự phòng.</Notice>
      )}
      {formError && <Notice tone="error">{formError}</Notice>}
      {runState.isError && <Notice tone="error">Tạo scenario/run thất bại.</Notice>}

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
          <button className="button" onClick={runLive} disabled={runState.isLoading}>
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
        </div>
        <div className="button-row" style={{ marginTop: 8, flexWrap: "wrap" }}>
          {(
            [
              ["links", "Link", showLinks, setShowLinks],
              ["water", "Nước lũ", showWater, setShowWater],
              ["cells", "Ô lưu vực", showCells, setShowCells],
              ["vehicles", "Xe", showVehicles, setShowVehicles],
            ] as const
          ).map(([key, label, val, setter]) => (
            <label key={key} className="field" style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
              <input type="checkbox" checked={val} onChange={(e) => setter(e.target.checked)} />
              <span>{label}</span>
            </label>
          ))}
        </div>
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
            height: "60vh",
            minHeight: 420,
            borderRadius: 10,
            overflow: "hidden",
            background: "#0b1220",
          }}
        />
        <div className="chart-caption" style={{ marginTop: 8 }}>
          <span>
            Link: xanh dương = thông thoáng · đỏ = tắc (màu pha trộn giữa
            congestion_ratio cuối run và proxy tốc độ từng phút). Mặt nước =
            max_depth_m. 3 khối xanh = depths_m từng ô lưu vực. Chấm vàng = xe.
          </span>
          <span>
            {stlState === "ok" ? "Terrain: STL" : "Terrain: fallback"}
            {network.data ? ` · ${network.data.links.length} links, ${basin.data?.cells.length ?? 0} ô` : ""}
          </span>
        </div>
      </section>
    </div>
  );
}
