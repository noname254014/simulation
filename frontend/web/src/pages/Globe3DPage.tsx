import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { STLLoader } from "three/examples/jsm/loaders/STLLoader.js";
import { useRunQuery, useRunsQuery } from "../api/api";
import type { EngineResult } from "../api/types";
import { Notice, PageHeading } from "../components/Ui";

/**
 * Illustrative 3-D view: Hanoi terrain STL (decorative, not georeferenced
 * to the synthetic network) + simulation overlay driven by a stored run.
 * Corridor links are placed at the terrain centroid — NOT real geography.
 */

const LINK_ORDER = ["edge-01", "edge-02", "edge-03", "edge-04"];
const PATH_POINTS = 24;

function congestionColor(ratio: number): THREE.Color {
  // blue (free) -> amber -> red (jammed)
  const c = new THREE.Color();
  if (ratio < 0.5) c.lerpColors(new THREE.Color("#2563eb"), new THREE.Color("#f59e0b"), ratio * 2);
  else c.lerpColors(new THREE.Color("#f59e0b"), new THREE.Color("#dc2626"), (ratio - 0.5) * 2);
  return c;
}

export function Globe3DPage() {
  const runs = useRunsQuery(50);
  const [runId, setRunId] = useState("");
  const detail = useRunQuery(runId, { skip: !runId });
  const mountRef = useRef<HTMLDivElement>(null);
  const [minute, setMinute] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [stlState, setStlState] = useState<"loading" | "ok" | "fallback">("loading");

  const sceneRef = useRef<{
    renderer: THREE.WebGLRenderer;
    scene: THREE.Scene;
    camera: THREE.PerspectiveCamera;
    controls: OrbitControls;
    linkMeshes: Map<string, THREE.Mesh>;
    water: THREE.Mesh;
    vehicles: THREE.Points;
    pathCurve: THREE.CatmullRomCurve3;
    dispose: () => void;
  } | null>(null);
  const resultRef = useRef<EngineResult | null>(null);
  const minuteRef = useRef(0);
  minuteRef.current = minute;

  // init scene once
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

    const camera = new THREE.PerspectiveCamera(
      55,
      mount.clientWidth / mount.clientHeight,
      0.1,
      5000,
    );
    camera.position.set(0, 260, 420);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.maxPolarAngle = Math.PI / 2.05;
    controls.target.set(0, 0, 0);

    scene.add(new THREE.AmbientLight(0xffffff, 0.55));
    const sun = new THREE.DirectionalLight(0xffffff, 1.1);
    sun.position.set(200, 400, 150);
    scene.add(sun);

    // fallback terrain block if STL missing
    const fallback = new THREE.Mesh(
      new THREE.BoxGeometry(600, 60, 600),
      new THREE.MeshStandardMaterial({ color: "#1e293b", roughness: 1 }),
    );
    fallback.position.y = -30;
    fallback.visible = false;
    scene.add(fallback);

    // corridor path along X axis at terrain centre (illustrative placement)
    const pathPoints: THREE.Vector3[] = [];
    for (let i = 0; i <= PATH_POINTS; i++) {
      const t = i / PATH_POINTS;
      pathPoints.push(
        new THREE.Vector3(-300 + t * 600, 8 + Math.sin(t * Math.PI) * 4, 0),
      );
    }
    const pathCurve = new THREE.CatmullRomCurve3(pathPoints);

    // guide line (subtle)
    const guideGeo = new THREE.BufferGeometry().setFromPoints(pathCurve.getPoints(64));
    scene.add(
      new THREE.Line(
        guideGeo,
        new THREE.LineDashedMaterial({ color: "#475569", dashSize: 6, gapSize: 6 }),
      ),
    );

    // link boxes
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

    // water sheet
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

    // vehicles: instanced-ish points moving along path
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

    // load terrain STL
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
        // center + normalize scale to ~700 units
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

    // animation loop
    let raf = 0;
    const clock = new THREE.Clock();
    const animate = () => {
      raf = requestAnimationFrame(animate);
      clock.getDelta();
      controls.update();

      // advance vehicles along path; speed scaled by current avg speed
      const res = resultRef.current;
      if (vehicles.visible && res) {
        const series = res.baseline.series;
        const pt = series[Math.min(minuteRef.current, series.length - 1)];
        const speedKmh = pt?.average_speed_kmh ?? 50;
        const v = vehicles.userData as {
          seed: Float32Array;
          count: number;
        };
        const posAttr = vehicles.geometry.getAttribute(
          "position",
        ) as THREE.BufferAttribute;
        const arr = posAttr.array as Float32Array;
        const flow = Math.min(1, (pt?.vehicles_in_network ?? 0) / 800);
        const active = Math.floor(v.count * Math.max(0.05, flow));
        for (let i = 0; i < v.count; i++) {
          if (i >= active) {
            arr[i * 3 + 1] = -999;
            continue;
          }
          const s =
            ((v.seed[i] ?? 0) + clock.elapsedTime * (speedKmh / 50) * 0.02) % 1;
          const p = pathCurve.getPoint(s);
          arr[i * 3] = p.x + Math.sin(i * 12.9898) * 3;
          arr[i * 3 + 1] = p.y + 5 + Math.cos(i * 78.233) * 2;
          arr[i * 3 + 2] = p.z + Math.cos(i * 4.1414) * 3;
        }
        posAttr.needsUpdate = true;
        vehicles.geometry.setDrawRange(0, v.count);
      }
      renderer.render(scene, camera);
    };
    animate();

    const onResize = () => {
      if (!mount) return;
      camera.aspect = mount.clientWidth / mount.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(mount.clientWidth, mount.clientHeight);
    };
    window.addEventListener("resize", onResize);

    sceneRef.current = {
      renderer,
      scene,
      camera,
      controls,
      linkMeshes,
      water,
      vehicles,
      pathCurve,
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
  }, []);

  // apply run result to overlay
  useEffect(() => {
    const res = detail.data?.run.result ?? null;
    resultRef.current = res;
    const s = sceneRef.current;
    if (!s) return;
    if (!res) {
      s.water.visible = false;
      s.vehicles.visible = false;
      return;
    }
    s.vehicles.visible = true;
    s.water.visible = true;

    // link colors from congestion_ratio at end of run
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

  // per-minute updates (water depth + vehicle flow speed handled in loop)
  useEffect(() => {
    const res = resultRef.current;
    const s = sceneRef.current;
    if (!res || !s) return;
    const floodSeries = res.flood_lite.series;
    const idx = Math.min(
      minute,
      floodSeries.length - 1,
    );
    const point = floodSeries[idx];
    const maxDepth = res.flood_lite.max_depth_m || 0.01;
    const depth = point?.max_depth_m ?? 0;
    // water level: base -20 plus up to +60 for max depth
    s.water.position.y = -20 + Math.min(1, depth / maxDepth) * 60;
    const op = (s.water.material as THREE.MeshStandardMaterial);
    op.opacity = 0.15 + Math.min(1, depth / maxDepth) * 0.5;
  }, [minute, detail.data]);

  // playback
  useEffect(() => {
    if (!playing) return;
    const res = resultRef.current;
    if (!res) return;
    const maxMinute = Math.max(
      res.baseline.series.length - 1,
      res.flood_lite.series.length - 1,
      0,
    );
    const id = window.setInterval(() => {
      setMinute((m) => {
        if (m >= maxMinute) {
          setPlaying(false);
          return m;
        }
        return m + 1;
      });
    }, 500);
    return () => window.clearInterval(id);
  }, [playing, detail.data]);

  const runList = runs.data?.runs ?? [];
  const res = detail.data?.run.result;
  const seriesLen = res
    ? Math.max(res.baseline.series.length, res.flood_lite.series.length)
    : 0;

  return (
    <div>
      <PageHeading
        eyebrow="TRỰC QUAN 3-D"
        title="Địa hình & mô phỏng"
        description="Terrain STL trang trí (chưa đối chiếu địa lý với mạng synthetic). Hành lang và lớp ngập là minh họa từ kết quả run đã lưu — không phải bản đồ thật."
      />
      {stlState === "fallback" && (
        <Notice tone="warning">
          Không tải được file STL — đang hiển thị khối địa hình dự phòng.
        </Notice>
      )}

      <section className="panel">
        <div className="form-grid">
          <label className="field">
            <span>Run đã lưu</span>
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
          <div className="button-row">
            <button
              className="button button-outline"
              onClick={() => setPlaying((p) => !p)}
              disabled={!res}
            >
              {playing ? "Tạm dừng" : "Phát"}
            </button>
          </div>
        </div>
      </section>

      <section className="panel panel-large">
        <div
          ref={mountRef}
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
            Link: xanh dương = thông thoáng · đỏ = tắc. Mặt nước xanh = độ sâu
            ngập tại phút đang chọn. Chấm vàng = xe trong mạng.
          </span>
          <span>{stlState === "ok" ? "Terrain: STL" : "Terrain: fallback"}</span>
        </div>
      </section>
    </div>
  );
}
