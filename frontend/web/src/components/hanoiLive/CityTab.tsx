import { useState } from "react";
import type { CameraMode } from "../../lib/hanoiCity/CityScene";
import { isOsmBundle } from "../../lib/hanoiCity/types";
import type { LiveApp } from "../../lib/hanoiLive/app/LiveApp";
import { fmt, fmtClock, fmtDur } from "./common";
import { MetroSection } from "./MetroSection";

const SPEEDS = [1, 2, 4, 8, 16, 32, 64] as const;
const CAMERAS: { id: CameraMode; label: string }[] = [
  { id: "orbit", label: "Quỹ đạo" },
  { id: "top", label: "Từ trên" },
  { id: "street", label: "Đường phố" },
  { id: "follow", label: "Theo tàu" },
];

export type DatasetId = "osm" | "synthetic";
export const DATASETS: Record<DatasetId, { file: string; label: string }> = {
  osm: { file: "hanoi_real.json", label: "Phố thật quanh Hồ Gươm (OSM)" },
  synthetic: { file: "city.json", label: "Thành phố tổng hợp (thử nghiệm)" },
};

export function CityTab({ app, dataset, onDataset }: { app: LiveApp; dataset: DatasetId; onDataset: (d: DatasetId) => void }) {
  const [cam, setCam] = useState<CameraMode>("orbit");
  const [, force] = useState(0);
  const r = app.renderer;
  const e = app.engine;
  const s = app.stats;
  const c = e.world.buildings.length;
  const b = e.world.bundle;
  const heights = b.meta.height_sources ?? {};
  const assumed = Object.entries(heights).filter(([k]) => !k.startsWith("tag:")).reduce((n, [, v]) => n + v, 0);
  const date = b.meta.osm_timestamp ? new Date(b.meta.osm_timestamp).toLocaleDateString("vi-VN") : "";
  return (
    <div>
      <label className="hc-select">
        <span>Dữ liệu bản đồ</span>
        <select value={dataset} onChange={(ev) => onDataset(ev.target.value as DatasetId)}>
          {Object.entries(DATASETS).map(([id, d]) => (
            <option key={id} value={id}>{d.label}</option>
          ))}
        </select>
      </label>
      {isOsmBundle(b) ? (
        <p className="hc-banner">
          Phố, ngõ, nhà, hồ, sông và cầu lấy từ <b>{b.meta.attribution ?? "© OpenStreetMap contributors"}</b>{date && ` (dữ liệu ngày ${date})`}: {fmt(c, 0)} tòa nhà, {e.world.links.length} đoạn đường xe chạy. Chiều cao: {fmt(c - assumed, 0)} nhà theo thẻ OSM, {fmt(assumed, 0)} nhà <b>giả định</b>. <b>Không có dữ liệu độ cao mặt đất</b> (mặt phẳng và đê giả định). Mô hình địa danh là hình minh hoạ; người và xe là mô hình chưa hiệu chỉnh.
        </p>
      ) : (
        <p className="hc-banner">
          Bản đồ là <b>thành phố tổng hợp (synthetic)</b> {c} tòa nhà, {e.world.links.length} đoạn đường, {e.world.metro.length} tuyến metro — không phải Hà Nội thật; địa hình cũng là tổng hợp. Mọi hằng số vật lý / hành vi nhãn U (hợp lý, chưa hiệu chỉnh).
        </p>
      )}
      <div className="hc-kpis">
        <div className="hc-kpi"><small>Giờ trong ngày</small><b>{fmtClock(s.hour)}</b></div>
        <div className="hc-kpi"><small>Thời gian mô phỏng</small><b>{fmtDur(s.simTime)}</b></div>
        <div className="hc-kpi"><small>Khung hình</small><b>{fmt(s.fps)}<em>fps</em></b></div>
        <div className="hc-kpi"><small>Tốc độ đạt được</small><b>×{fmt(s.achievedSpeed, 1)}</b></div>
      </div>

      <div className="hc-h">Phát</div>
      <div className="hc-row">
        <button type="button" className="hc-btn" aria-pressed={r.playing} onClick={() => { r.playing = !r.playing; force((n) => n + 1); }}>
          {r.playing ? "❚❚ Tạm dừng" : "▶ Chạy"}
        </button>
        <button type="button" className="hc-btn" onClick={() => r.stepOnce()} disabled={r.playing}>Một bước (0,5 s)</button>
      </div>
      <div className="hc-row" style={{ marginTop: 6 }} role="group" aria-label="Tốc độ mô phỏng">
        {SPEEDS.map((v) => (
          <button key={v} type="button" className="hc-btn" aria-pressed={r.speed === v} onClick={() => { r.speed = v; force((n) => n + 1); }}>
            ×{v}
          </button>
        ))}
      </div>

      <div className="hc-h">Camera</div>
      <div className="hc-row" role="group" aria-label="Chế độ camera">
        {CAMERAS.map((m) => {
          const noTrain = m.id === "follow" && !r.hasTrain();
          const shown = cam === "follow" && !r.following ? "orbit" : cam;
          return (
            <button key={m.id} type="button" className="hc-btn" aria-pressed={shown === m.id} disabled={noTrain} title={noTrain ? "Chưa có tàu trong vùng bản đồ" : undefined} onClick={() => { setCam(m.id); app.renderer.setView(m.id); }}>
              {m.label}
            </button>
          );
        })}
      </div>

      <div className="hc-h">Hiển thị</div>
      <div className="hc-row" role="group" aria-label="Cách tô nước ngập">
        {([["real", "Nước thực cảnh"], ["depth", "Theo độ sâu"]] as const).map(([id, label]) => (
          <button key={id} type="button" className="hc-btn" aria-pressed={r.waterStyle === id} onClick={() => { r.setWaterStyle(id); force((n) => n + 1); }}>
            {label}
          </button>
        ))}
      </div>
      <div className="hc-row" role="group" aria-label="Đồ họa" style={{ marginTop: 6 }}>
        {([["high", "Đồ họa đẹp"], ["low", "Đồ họa nhẹ"]] as const).map(([id, label]) => (
          <button key={id} type="button" className="hc-btn" aria-pressed={r.quality === id} onClick={() => { r.setQuality(id); force((n) => n + 1); }}>
            {label}
          </button>
        ))}
        <button type="button" className="hc-btn" aria-pressed={r.autoRotate} onClick={() => { r.setAutoRotate(!r.autoRotate); force((n) => n + 1); }}>
          Bay quanh
        </button>
      </div>
      <div className="hc-slider">
        <label htmlFor="hl-fe">Phóng đại độ sâu nước (chỉ hình ảnh)</label>
        <span>×{r.floodScale}</span>
        <input id="hl-fe" type="range" min={1} max={30} step={1} value={r.floodScale} onChange={(ev) => { r.floodScale = Number(ev.target.value); force((n) => n + 1); }} />
        <span />
      </div>
      <MetroSection app={app} />

      <p className="hc-note">
        Thành phố vận hành tự do: cư dân chọn ngẫu nhiên một tòa nhà (mô hình hấp dẫn), chọn đi bộ / xe máy / ô tô / metro (logit đa thức), xe theo IDM, dừng đèn đỏ. Kéo chuột để xoay, cuộn để phóng to. Bảng bên phải theo dõi trạng thái mô phỏng theo thời gian thực.
      </p>
    </div>
  );
}
