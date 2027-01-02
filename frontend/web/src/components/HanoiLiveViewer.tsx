import { useEffect, useRef, useState } from "react";
import "../hanoiCity.css";
import "../hanoiLive.css";
import { isOsmBundle, type CityBundle } from "../lib/hanoiCity/types";
import { LiveApp } from "../lib/hanoiLive/app/LiveApp";
import type { ViewInsets } from "../lib/hanoiLive/render/LiveRenderer";
import { THRESHOLDS_M } from "../lib/hanoiLive/ensemble/aggregate";
import { DEFAULT_PARAMS } from "../lib/hanoiLive/params";
import { vietnamNow } from "../lib/hanoiLive/realtime";
import type { MetroPlan } from "../lib/hanoiLive/render/metroPlan";
import { DEPTH_CLASSES, PROB_CLASSES } from "../lib/hanoiLive/render/theme";
import { AiTab } from "./hanoiLive/AiTab";
import { CityTab, DATASETS, type DatasetId } from "./hanoiLive/CityTab";
import { fmt, fmtClock, fmtDur, useTick } from "./hanoiLive/common";
import { EnsembleTab } from "./hanoiLive/EnsembleTab";
import { MonitorPanel } from "./hanoiLive/MonitorPanel";
import { ParamsTab } from "./hanoiLive/ParamsTab";
import { ResultTab } from "./hanoiLive/ResultTab";
import { ScenarioTab } from "./hanoiLive/ScenarioTab";

/**
 * Living Hanoi: a continuously running city (people choose buildings and modes, vehicles obey signals, metro runs) that scenarios disturb.
 * The component is a thin view over `LiveApp` (lib/hanoiLive/app/LiveApp.ts): it owns no simulation state.
 */

type Tab = "city" | "params" | "scenario" | "ensemble" | "ai" | "result" | "monitor";
const TABS: { id: Tab; label: string; narrow?: boolean }[] = [
  { id: "city", label: "Thành phố" },
  { id: "params", label: "Thông số" },
  { id: "scenario", label: "Kịch bản" },
  { id: "ensemble", label: "Xác suất" },
  { id: "ai", label: "AI & NN" },
  { id: "result", label: "Kết quả" },
  { id: "monitor", label: "Giám sát", narrow: true },
];

/** Canvas area covered by the side panels (or by a full-width sheet on phones). */
function panelInsets(root: HTMLElement, canvas: HTMLCanvasElement): ViewInsets {
  const c = canvas.getBoundingClientRect();
  const out: ViewInsets = { left: 0, right: 0, top: 0, bottom: 0 };
  for (const panel of root.querySelectorAll<HTMLElement>(".hl-left, .hl-right")) {
    const r = panel.getBoundingClientRect();
    if (!r.width || !r.height) continue; // hidden by the narrow-screen layout
    if (r.width > c.width * 0.7) {
      if (r.top + r.height / 2 < c.top + c.height / 2) out.top = Math.max(out.top, r.bottom - c.top);
      else out.bottom = Math.max(out.bottom, c.bottom - r.top);
    } else if (r.left + r.width / 2 < c.left + c.width / 2) out.left = Math.max(out.left, r.right - c.left);
    else out.right = Math.max(out.right, c.right - r.left);
  }
  return out;
}

/** The city starts at the present time in Hanoi; `?clock=9.5` fixes the hour (used by tests). */
function startHour(): number {
  const q = new URLSearchParams(location.search).get("clock");
  const h = q === null ? NaN : Number(q);
  return Number.isFinite(h) && h >= 0 && h < 24 ? h : vietnamNow().hour;
}

/** `?city=synthetic` keeps the synthetic test city; the default is the city built from OpenStreetMap. */
const initialDataset = (): DatasetId => (new URLSearchParams(location.search).get("city") === "synthetic" ? "synthetic" : "osm");

interface Props {
  /** URL prefix that serves city.json, hanoi_real.json and orchestrator_weights.json */
  base?: string;
  standalone?: boolean;
}

export function HanoiLiveViewer({ base, standalone = false }: Props) {
  const dataBase = (base ?? `${import.meta.env.BASE_URL}city`).replace(/\/$/, "");
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [app, setApp] = useState<LiveApp | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("city");
  const [hidden, setHidden] = useState(false);
  const [dataset, setDataset] = useState<DatasetId>(initialDataset);
  useTick(250);

  useEffect(() => {
    let cancelled = false;
    let created: LiveApp | null = null;
    (async () => {
      try {
        const file = DATASETS[dataset].file;
        const res = await fetch(`${dataBase}/${file}`);
        if (!res.ok) throw new Error(`Không tải được ${file} (HTTP ${res.status})`);
        const bundle = (await res.json()) as CityBundle;
        if (cancelled || !canvasRef.current) return;
        created = new LiveApp(canvasRef.current, bundle, { ...DEFAULT_PARAMS, clockStartH: startHour() });
        const rs = (): void => created?.scene.resize(canvasRef.current?.clientWidth ?? 800, canvasRef.current?.clientHeight ?? 600);
        window.addEventListener("resize", rs);
        rs();
        (created as unknown as { _rs: () => void })._rs = rs;
        if (dataset === "osm") {
          // the planned line is an overlay: the city works without it
          const plan = await fetch(`${dataBase}/hanoi_metro_line2.json`).then((r) => (r.ok ? (r.json() as Promise<MetroPlan>) : null)).catch(() => null);
          if (plan && !cancelled) created.setMetroPlan(plan);
        }
        await created.loadWeights(`${dataBase}/orchestrator_weights.json`);
        if (new URLSearchParams(location.search).has("debug")) (window as unknown as Record<string, unknown>).__liveApp = created; // test hook (headless browser)
        if (cancelled) {
          window.removeEventListener("resize", rs);
          created.dispose();
          return;
        }
        setApp(created);
      } catch (e) {
        if (!cancelled) setError(String((e as Error).message ?? e));
      }
    })();
    return () => {
      cancelled = true;
      if (created) {
        const rs = (created as unknown as { _rs?: () => void })._rs;
        if (rs) window.removeEventListener("resize", rs);
        created.dispose();
      }
      setApp(null);
    };
  }, [dataBase, dataset]);

  // centre the 3D view in the part of the canvas that the panels leave free
  useEffect(() => {
    const canvas = canvasRef.current;
    const root = canvas?.parentElement;
    if (!app || !canvas || !root) return;
    const measure = (): void => app.renderer.setInsets(panelInsets(root, canvas));
    const observer = new ResizeObserver(measure);
    observer.observe(canvas);
    root.querySelectorAll(".hl-left, .hl-right").forEach((panel) => observer.observe(panel));
    measure();
    return () => observer.disconnect();
  }, [app, hidden]);

  // jump to the results tab when a scenario finishes
  const lastRes = useRef<unknown>(null);
  useEffect(() => {
    if (app && app.lastResult && app.lastResult !== lastRes.current) {
      lastRes.current = app.lastResult;
      setTab("result");
    }
  });

  const rn = app?.runner;
  const running = rn?.state === "running";
  const real = app ? isOsmBundle(app.engine.world.bundle) : dataset === "osm";
  return (
    <div className={`hc-root hl-root ${standalone ? "hc-standalone" : ""} ${hidden ? "hl-nopanels" : ""}`}>
      {/* a new canvas for every dataset: a disposed WebGL context cannot be used again */}
      <canvas key={dataset} ref={canvasRef} className="hc-canvas" tabIndex={0} aria-label="Hà Nội 3D đang vận hành" />

      {app && (
        <div className="hc-panel hc-hud hl-hud" role="status">
          <b>{fmtClock(app.stats.hour)}</b>
          {app.followingRealTime() ? (
            <span className="hl-hud-real">giờ Hà Nội</span>
          ) : (
            <button type="button" className="hl-hud-sync" onClick={() => app.syncClock()} disabled={app.locked} title="Khởi tạo lại thành phố ở giờ Hà Nội hiện tại">
              ⟳ giờ thật
            </button>
          )}
          <span className="hl-hud-t">t = {fmtDur(app.stats.simTime)}</span>
          {running && rn?.def ? (
            <>
              <span className="hc-dot" aria-hidden="true" />
              <span>{rn.def.name} — {fmtDur(rn.t)} / {fmtDur(rn.def.durationS)}</span>
            </>
          ) : (
            <span style={{ color: "#8fc9a8" }}>Thành phố bình thường</span>
          )}
          <span className="hl-provenance">
            {real ? (
              <>
                © OpenStreetMap<span className="hl-prov-more"> contributors · độ cao giả định</span> · chưa hiệu chỉnh
              </>
            ) : (
              "Dữ liệu tổng hợp · chưa hiệu chỉnh"
            )}
          </span>
        </div>
      )}

      {app && (app.engine.scn.shake > 0.01 || app.engine.agents.counts.refuge > 0) && (
        <div className={`hc-panel hl-quake ${app.engine.scn.shake > 0.01 ? "hl-quake-on" : ""}`} role="alert">
          {app.engine.scn.shake > 0.01 ? (
            <>
              <b>Động đất (giả định)</b> mặt đất đang rung · PGA {fmt(app.engine.scn.shake, 2)} g
            </>
          ) : (
            <>
              <b>Sau động đất (giả định)</b> {fmt(app.engine.agents.counts.refuge, 0)} người đang đứng ngoài trời
            </>
          )}
        </div>
      )}

      {app && app.renderer.showingAnalysis && app.ensemble && (
        <div className="hc-panel hl-legend" role="note" aria-label="Chú giải bản đồ xác suất">
          <b>Tỉ lệ kịch bản bị ngập từ {Math.round(THRESHOLDS_M[app.ensembleThreshold] * 100)} cm</b>
          {PROB_CLASSES.map((c) => (
            <span key={c.label}>
              <i style={{ background: c.colour }} />
              {c.label}
            </span>
          ))}
          <small>
            {app.ensemble.aggregate.members} kịch bản giả định {real ? "trên phố thật nhưng độ cao mặt đất giả định (mỗi kịch bản một mặt đất khác)" : "trên thành phố tổng hợp"}, chưa hiệu chỉnh: không phải xác suất thực tế, không phải dự báo. Đang ẩn nước, xe và vật thể của thành phố đang chạy.
          </small>
        </div>
      )}

      {app && !app.renderer.showingAnalysis && app.renderer.waterStyle === "depth" && (
        <div className="hc-panel hl-legend" role="note" aria-label="Chú giải độ sâu nước">
          <b>Độ sâu nước trên mặt đất</b>
          {DEPTH_CLASSES.map((c) => (
            <span key={c.label}>
              <i style={{ background: c.colour }} />
              {c.label}
            </span>
          ))}
          <small>Kết quả mô hình trên địa hình giả định, không dùng để quyết định đi lại. Bảng bên tính diện tích ngập từ 10 cm.</small>
        </div>
      )}

      {app && !hidden && (
        <aside className="hc-panel hc-left hl-left" aria-label="Điều khiển">
          <h2 className="hc-title">Hà Nội sống</h2>
          <div role="tablist" aria-label="Mục điều khiển" className="hl-tabs">
            {TABS.map((t) => (
              <button key={t.id} type="button" role="tab" aria-selected={tab === t.id} className={`hl-tab ${t.narrow ? "hl-narrow-only" : ""}`} onClick={() => setTab(t.id)}>
                {t.label}
                {t.id === "scenario" && running ? " ●" : ""}
              </button>
            ))}
          </div>
          <div role="tabpanel" className="hl-tabpanel">
            {tab === "city" && <CityTab app={app} dataset={dataset} onDataset={setDataset} />}
            {tab === "params" && <ParamsTab app={app} />}
            {tab === "scenario" && <ScenarioTab app={app} />}
            {tab === "ensemble" && <EnsembleTab app={app} />}
            {tab === "ai" && <AiTab app={app} />}
            {tab === "result" && <ResultTab app={app} />}
            {tab === "monitor" && <MonitorPanel app={app} />}
          </div>
        </aside>
      )}

      {app && !hidden && (
        <aside className="hc-panel hc-right hl-right" aria-label="Trạng thái mô phỏng theo thời gian thực">
          <div className="hc-h" style={{ marginTop: 0 }}>Trạng thái mô phỏng</div>
          <MonitorPanel app={app} />
        </aside>
      )}

      {app && (
        <button type="button" className="hc-btn hl-hide" onClick={() => setHidden((h) => !h)} aria-pressed={hidden}>
          {hidden ? "Hiện bảng" : "Ẩn bảng"}
        </button>
      )}

      {!app && !error && <div className="hc-loading">Đang dựng thành phố…</div>}
      {error && (
        <div className="hc-panel" style={{ top: "40%", left: "50%", transform: "translateX(-50%)", maxWidth: 560, borderColor: "#ef5350" }} role="alert">
          {error}
          <p className="hc-note">Trình duyệt cần bật WebGL để xem bản đồ 3D.</p>
        </div>
      )}
    </div>
  );
}
