import { useCallback, useEffect, useMemo, useRef, useState, type ChangeEvent } from "react";
import "../hanoiCity.css";
import { CityScene, DEFAULT_OPTIONS, type CameraMode, type FrameInfo, type SceneOptions } from "../lib/hanoiCity/CityScene";
import { loadCity, loadIndex, loadReplay, parseReplay } from "../lib/hanoiCity/loader";
import type { CityBundle, CityIndex, IndexScenario, Replay, ScenarioEvent } from "../lib/hanoiCity/types";

/**
 * Hanoi city viewer.  It only REPLAYS what the solver produced (DOC-02 §18): vehicles come from the CTM cell
 * occupancy through the marker contract, flood depth from the flood field, trains/pedestrians from the solver
 * state.  Nothing in this file invents traffic, flow or depth.
 */

const EVENT_STYLE: Record<string, { label: string; colour: string }> = {
  rain: { label: "Mưa", colour: "#4aa3ff" },
  river_overflow: { label: "Sông tràn bờ", colour: "#1f6fd1" },
  blackout: { label: "Mất điện", colour: "#f4b400" },
  closure: { label: "Chặn đường", colour: "#ef5350" },
  trees: { label: "Cây đổ", colour: "#6fbf73" },
  metro: { label: "Metro sự cố", colour: "#b388ff" },
  surge: { label: "Nhu cầu tăng", colour: "#ff8a65" },
  ped: { label: "Người đi bộ", colour: "#9aa5b1" },
  wind: { label: "Gió", colour: "#8fd3d0" },
};

const SPEEDS = [1, 2, 4, 8, 16, 32] as const;
const CAMERAS: { id: CameraMode; label: string }[] = [
  { id: "orbit", label: "Quỹ đạo" },
  { id: "top", label: "Từ trên" },
  { id: "street", label: "Đường phố" },
  { id: "follow", label: "Theo tàu" },
];

const TOGGLES: { key: keyof Pick<SceneOptions, "buildings" | "flood" | "peds" | "vehicles" | "xray" | "labels" | "weatherFx">; label: string }[] = [
  { key: "vehicles", label: "Xe (từ mật độ ô CTM)" },
  { key: "peds", label: "Người đi bộ" },
  { key: "buildings", label: "Nhà" },
  { key: "flood", label: "Mặt nước ngập" },
  { key: "xray", label: "Nhìn xuyên (metro ngầm)" },
  { key: "labels", label: "Nhãn ga" },
  { key: "weatherFx", label: "Mưa / gió / sét" },
];

const clean = (name: string): string => name.replace(/ \(synthetic\)$/, "");

function fmtTime(s: number): string {
  const m = Math.floor(s / 60);
  const ss = Math.floor(s % 60);
  return `${String(m).padStart(2, "0")}:${String(ss).padStart(2, "0")}`;
}

function fmt(v: number | undefined, digits = 0): string {
  if (v === undefined || !Number.isFinite(v)) return "–";
  return v.toLocaleString("vi-VN", { maximumFractionDigits: digits, minimumFractionDigits: digits });
}

function eventEnd(e: ScenarioEvent, total: number): number {
  return Number.isFinite(e.t1_s) ? e.t1_s : total;
}

const STATUS_VI: Record<string, string> = {
  normal: "bình thường",
  degraded: "giảm chuyến",
  closed: "dừng",
  suspended: "tạm dừng",
};

interface Props {
  /** URL prefix that serves index.json / city.json / replay_*.json */
  base?: string;
  standalone?: boolean;
}

export function HanoiCityViewer({ base, standalone = false }: Props) {
  const dataBase = (base ?? `${import.meta.env.BASE_URL}city`).replace(/\/$/, "");
  const rootRef = useRef<HTMLDivElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const sceneRef = useRef<CityScene | null>(null);
  const cache = useRef(new Map<string, Replay>());
  const [index, setIndex] = useState<CityIndex | null>(null);
  const [city, setCity] = useState<CityBundle | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>("Đang tải bản đồ thành phố…");
  const [active, setActive] = useState<string | null>(null);
  const [replay, setReplay] = useState<Replay | null>(null);
  const [info, setInfo] = useState<FrameInfo | null>(null);
  const [playing, setPlaying] = useState(true);
  const [speed, setSpeed] = useState<number>(8);
  const [camera, setCamera] = useState<CameraMode>("orbit");
  const [opts, setOpts] = useState<SceneOptions>({ ...DEFAULT_OPTIONS });
  const [scrub, setScrub] = useState<number | null>(null);
  const [webgl, setWebgl] = useState(true);

  // ---- load index + city bundle
  useEffect(() => {
    let dead = false;
    (async () => {
      try {
        const idx = await loadIndex(dataBase);
        const c = await loadCity(dataBase, idx.city);
        if (dead) return;
        setIndex(idx);
        setCity(c);
        setBusy(null);
      } catch (e) {
        if (!dead) {
          setError(`Không tải được dữ liệu thành phố (${dataBase}): ${e instanceof Error ? e.message : String(e)}. Chạy "python city_cli.py all --synthetic --out-dir frontend/web/public/city" trong simulation-core.`);
          setBusy(null);
        }
      }
    })();
    return () => {
      dead = true;
    };
  }, [dataBase]);

  // ---- three.js scene lifetime
  useEffect(() => {
    const canvas = canvasRef.current;
    const root = rootRef.current;
    if (!city || !canvas || !root) return;
    let scene: CityScene;
    try {
      scene = new CityScene(canvas, city);
    } catch (e) {
      setWebgl(false);
      setError(`WebGL không khả dụng: ${e instanceof Error ? e.message : String(e)}`);
      return;
    }
    sceneRef.current = scene;
    scene.onFrame = (fi) => setInfo(fi);
    const fit = (): void => scene.resize(Math.max(1, root.clientWidth), Math.max(1, root.clientHeight));
    fit();
    const ro = new ResizeObserver(fit);
    ro.observe(root);
    scene.start();
    return () => {
      ro.disconnect();
      scene.dispose();
      sceneRef.current = null;
    };
  }, [city]);

  // ---- push UI state to the scene
  useEffect(() => sceneRef.current?.setOptions(opts), [opts, city]);
  useEffect(() => sceneRef.current?.setPlaying(playing), [playing, replay]);
  useEffect(() => sceneRef.current?.setSpeed(speed), [speed, city]);
  useEffect(() => sceneRef.current?.setCameraMode(camera), [camera, city]);

  const attach = useCallback((id: string, r: Replay) => {
    const scene = sceneRef.current;
    if (!scene) return;
    scene.setReplay(r);
    scene.setTime(0);
    scene.setOptions({});
    setReplay(r);
    setActive(id);
    setPlaying(true);
    setScrub(null);
  }, []);

  const runScenario = useCallback(
    async (sc: IndexScenario) => {
      try {
        setError(null);
        let r = cache.current.get(sc.id);
        if (!r) {
          setBusy(`Đang nạp kịch bản “${sc.name}”…`);
          r = await loadReplay(dataBase, sc.file);
          cache.current.set(sc.id, r);
        }
        attach(sc.id, r);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setBusy(null);
      }
    },
    [attach, dataBase],
  );

  // start the first scenario automatically
  const started = useRef(false);
  useEffect(() => {
    if (!started.current && index && city && sceneRef.current && index.scenarios[0]) {
      started.current = true;
      void runScenario(index.scenarios[0]);
    }
  }, [index, city, runScenario]);

  const onFile = async (ev: ChangeEvent<HTMLInputElement>): Promise<void> => {
    const f = ev.target.files?.[0];
    ev.target.value = "";
    if (!f) return;
    try {
      setBusy(`Đang đọc ${f.name}…`);
      const raw = JSON.parse(await f.text()) as Record<string, unknown>;
      const r = parseReplay(raw);
      cache.current.set(`file:${f.name}`, r);
      attach(`file:${f.name}`, r);
      setError(null);
    } catch (e) {
      setError(`File replay không hợp lệ: ${e instanceof Error ? e.message : String(e)}`);
    } finally {
      setBusy(null);
    }
  };

  const duration = replay ? (replay.frames.length - 1) * replay.static.frame_every_s : 0;
  const t = scrub ?? info?.t ?? 0;
  const frame = info?.frame ?? replay?.frames[0] ?? null;
  const total = replay?.scenario.duration_s ?? duration;

  const activeEvents = useMemo(() => {
    if (!replay) return [];
    return replay.scenario.events.filter((e) => t >= e.t0_s && t < eventEnd(e, total));
  }, [replay, t, total]);

  const kpi = frame?.kpi ?? {};
  const weather = frame?.weather;
  const raining = (weather?.rain_mm_h ?? 0) > 0.5;
  const windy = (weather?.wind_mps ?? 0) > 5;
  const maxDepthCm = (kpi.max_depth_m ?? 0) * 100;

  const toggle = (k: (typeof TOGGLES)[number]["key"]) => setOpts((o) => ({ ...o, [k]: !o[k] }));

  const seek = (v: number) => {
    setScrub(v);
    sceneRef.current?.setTime(v);
  };

  return (
    <div ref={rootRef} className={`hc-root ${standalone ? "hc-standalone" : ""}`}>
      <canvas ref={canvasRef} className="hc-canvas" aria-label="Bản đồ 3D thành phố" tabIndex={0} />

      {(raining || windy) && replay && (
        <div className="hc-panel hc-hud" role="status">
          <span className="hc-dot" aria-hidden="true" />
          {raining && <span>Mưa {fmt(weather?.rain_mm_h)} mm/h</span>}
          {windy && <span>Gió {fmt(weather?.wind_mps)} m/s</span>}
          {maxDepthCm >= 1 && <span>Ngập tối đa {fmt(maxDepthCm)} cm</span>}
        </div>
      )}

      <aside className="hc-panel hc-left" aria-label="Điều khiển">
        <h2 className="hc-title">Hà Nội · mô phỏng vận hành</h2>
        <p className="hc-sub">Giao thông · metro · người đi bộ · ngập · bão</p>

        {index?.synthetic ? (
          <div className="hc-banner" role="note">
            <b>DỮ LIỆU TỔNG HỢP.</b> Khu vực minh hoạ sinh bằng <code>synthetic_city.py</code>, không phải địa lý Hà Nội. Để vẽ phố thật (OSM): chạy <code>python city_cli.py fetch</code> rồi <code>all --osm</code> (cần mạng) và chép kết quả vào <code>public/city/</code>.
          </div>
        ) : (
          <div className="hc-banner hc-ok" role="note">
            Bản đồ từ OpenStreetMap ({index?.source}). © OpenStreetMap contributors (ODbL).
          </div>
        )}

        <div className="hc-h">Kịch bản — bấm để chạy mô phỏng</div>
        {index?.scenarios.map((sc) => (
          <button key={sc.id} type="button" className="hc-scn" aria-pressed={active === sc.id} onClick={() => void runScenario(sc)} title={sc.description}>
            <b>{sc.name}</b>
            <span>{sc.description}</span>
          </button>
        ))}
        <label className="hc-btn" style={{ display: "inline-block", cursor: "pointer", marginTop: 2 }}>
          Mở file replay riêng…
          <input type="file" accept="application/json,.json" onChange={(e) => void onFile(e)} style={{ display: "none" }} />
        </label>

        <div className="hc-h">Camera</div>
        <div className="hc-row" role="group" aria-label="Chế độ camera">
          {CAMERAS.map((c) => (
            <button key={c.id} type="button" className="hc-btn" aria-pressed={camera === c.id} onClick={() => setCamera(c.id)}>
              {c.label}
            </button>
          ))}
        </div>

        <div className="hc-h">Lớp hiển thị</div>
        {TOGGLES.map((tg) => (
          <label key={tg.key} className="hc-tog">
            <input type="checkbox" checked={opts[tg.key]} onChange={() => toggle(tg.key)} />
            {tg.label}
          </label>
        ))}
        <div className="hc-slider">
          <label htmlFor="hc-vd">Mật độ xe hiển thị</label>
          <span>×{opts.vehicleDensity.toFixed(1)}</span>
          <input id="hc-vd" type="range" min={0.5} max={3} step={0.25} value={opts.vehicleDensity} onChange={(e) => setOpts((o) => ({ ...o, vehicleDensity: Number(e.target.value) }))} />
          <span />
        </div>
        <div className="hc-slider">
          <label htmlFor="hc-fe">Phóng đại độ sâu nước (chỉ hình ảnh)</label>
          <span>×{opts.floodExaggeration}</span>
          <input id="hc-fe" type="range" min={1} max={40} step={1} value={opts.floodExaggeration} onChange={(e) => setOpts((o) => ({ ...o, floodExaggeration: Number(e.target.value) }))} />
          <span />
        </div>
        <p className="hc-note">
          Viewer chỉ phát lại kết quả solver (DOC-02 §18): xe = mật độ ô CTM qua hợp đồng marker (≤ {replay?.static.max_markers_per_cell ?? 6}/ô, mật độ hiển thị chỉ là hệ số nhìn), nước = trường ngập
          {replay ? " (PROXY, không DEM — chỉ độ sâu tương đối)" : ""}. Kịch bản tuỳ biến: chạy <code>python city_cli.py run --city city.json --scenario file.json --out replay.json</code> rồi mở file replay.
        </p>
      </aside>

      <aside className="hc-panel hc-right" aria-label="Chỉ số">
        <div className="hc-h" style={{ marginTop: 0 }}>Chỉ số mô phỏng đang phát</div>
        <div className="hc-kpis">
          <div className="hc-kpi"><small>Xe trên mạng</small><b>{fmt(kpi.vehicles)}<em>PCU</em></b></div>
          <div className={`hc-kpi ${(kpi.origin_queue ?? 0) > 3000 ? "hc-bad" : (kpi.origin_queue ?? 0) > 500 ? "hc-warn" : ""}`}><small>Hàng chờ vào mạng</small><b>{fmt(kpi.origin_queue)}<em>PCU</em></b></div>
          <div className="hc-kpi"><small>Tốc độ TB</small><b>{fmt(kpi.mean_speed_kmh, 1)}<em>km/h</em></b></div>
          <div className="hc-kpi"><small>Hoàn thành</small><b>{fmt(kpi.completed_pcu)}<em>PCU</em></b></div>
          <div className={`hc-kpi ${(kpi.closed_links ?? 0) > 0 ? "hc-warn" : ""}`}><small>Đường bị chặn</small><b>{fmt(kpi.closed_links)}</b></div>
          <div className={`hc-kpi ${(kpi.flooded_links ?? 0) > 0 ? "hc-warn" : ""}`}><small>Đường ngập</small><b>{fmt(kpi.flooded_links)}</b></div>
          <div className={`hc-kpi ${maxDepthCm > 30 ? "hc-bad" : maxDepthCm > 10 ? "hc-warn" : ""}`}><small>Ngập tối đa</small><b>{fmt(maxDepthCm, 1)}<em>cm</em></b></div>
          <div className={`hc-kpi ${(kpi.dark_signals ?? 0) > 0 ? "hc-warn" : ""}`}><small>Đèn tắt</small><b>{fmt(kpi.dark_signals)}</b></div>
          <div className="hc-kpi"><small>Khách trên tàu</small><b>{fmt(kpi.metro_onboard)}</b></div>
          <div className={`hc-kpi ${(kpi.metro_queue ?? 0) > 1500 ? "hc-warn" : ""}`}><small>Chờ ở ga</small><b>{fmt(kpi.metro_queue)}</b></div>
        </div>

        <div className="hc-h">Sự kiện đang diễn ra</div>
        {activeEvents.length === 0 && <div style={{ color: "#7d8795" }}>Không có</div>}
        {activeEvents.map((e, i) => {
          const st = EVENT_STYLE[e.type] ?? { label: e.type, colour: "#9aa5b1" };
          return (
            <span key={`${e.type}-${i}`} className="hc-chip" style={{ borderColor: st.colour, color: st.colour }}>
              {e.label ?? st.label}
            </span>
          );
        })}

        {frame && frame.metro.length > 0 && (
          <>
            <div className="hc-h">Metro</div>
            {frame.metro.map((m) => (
              <div key={m.line} style={{ marginBottom: 6 }}>
                <b>{m.line}</b> — {STATUS_VI[m.status] ?? m.status}, {m.trains.length} đoàn tàu
                {m.stations.some((s) => s.blocked) && <div style={{ color: "#ffb74d" }}>Ga đóng: {m.stations.filter((s) => s.blocked).map((s) => clean(s.name)).join(", ")}</div>}
                {m.stations.some((s) => s.overloaded) && <div style={{ color: "#ff6b6b" }}>Quá tải: {m.stations.filter((s) => s.overloaded).map((s) => clean(s.name)).join(", ")}</div>}
              </div>
            ))}
          </>
        )}
        {frame && frame.events.length > 0 && <p className="hc-note">Nhật ký solver: {frame.events.join(" · ")}</p>}
      </aside>

      <div className="hc-panel hc-bottom">
        <button type="button" className="hc-play" onClick={() => setPlaying((p) => !p)} aria-label={playing ? "Tạm dừng" : "Phát"} disabled={!replay}>
          {playing ? "❚❚" : "▶"}
        </button>
        <div className="hc-time" aria-live="off">
          {fmtTime(t)} / {fmtTime(duration)}
        </div>
        <div className="hc-track">
          <div className="hc-events" aria-hidden="true">
            {replay?.scenario.events
              .filter((e) => e.type !== "ped")
              .map((e, i) => {
                const st = EVENT_STYLE[e.type] ?? { label: e.type, colour: "#9aa5b1" };
                const a = (e.t0_s / Math.max(1, duration)) * 100;
                const b = (Math.min(eventEnd(e, total), duration) / Math.max(1, duration)) * 100;
                return (
                  <div key={i} className="hc-ev" style={{ left: `${a}%`, width: `${Math.max(0.8, b - a)}%`, top: (i % 2) * 11, background: st.colour }} title={e.label ?? st.label}>
                    <i style={{ display: b - a > 7 ? "block" : "none", top: 10 }}>{e.label ?? st.label}</i>
                  </div>
                );
              })}
          </div>
          <input type="range" min={0} max={Math.max(1, duration)} step={replay?.static.frame_every_s ?? 15} value={t} onChange={(e) => seek(Number(e.target.value))} onPointerUp={() => setScrub(null)} aria-label="Thời gian mô phỏng" disabled={!replay} />
        </div>
        <div className="hc-row" role="group" aria-label="Tốc độ phát">
          {SPEEDS.map((s) => (
            <button key={s} type="button" className="hc-btn" aria-pressed={speed === s} onClick={() => setSpeed(s)}>
              {s}×
            </button>
          ))}
        </div>
      </div>

      {busy && <div className="hc-loading">{busy}</div>}
      {error && (
        <div className="hc-panel" style={{ top: "40%", left: "50%", transform: "translateX(-50%)", maxWidth: 560, borderColor: "#ef5350" }} role="alert">
          {error}
          {!webgl && <p className="hc-note">Trình duyệt cần bật WebGL để xem bản đồ 3D.</p>}
        </div>
      )}
    </div>
  );
}
