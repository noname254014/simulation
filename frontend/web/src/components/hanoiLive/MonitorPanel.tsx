import type { LiveApp } from "../../lib/hanoiLive/app/LiveApp";
import { fmt, Spark } from "./common";

interface Row {
  label: string;
  value: string;
  unit?: string;
  level?: "ok" | "warn" | "bad";
}

function Group({ title, rows, spark }: { title: string; rows: Row[]; spark?: { values: number[]; color?: string; label: string; min?: number; max?: number } }) {
  return (
    <section className="hl-mgroup" aria-label={title}>
      <div className="hc-h" style={{ marginTop: 8 }}>{title}</div>
      {spark && <div className="hl-mspark"><Spark {...spark} /></div>}
      <dl className="hl-mlist">
        {rows.map((r) => (
          <div key={r.label} className={`hl-mrow ${r.level ? "hl-" + r.level : ""}`}>
            <dt>{r.label}</dt>
            <dd>{r.value}{r.unit && <em>{r.unit}</em>}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

const lvl = (v: number, warn: number, bad: number): Row["level"] => (v >= bad ? "bad" : v >= warn ? "warn" : undefined);

/** Real-time panel of "real-world parameters" of the simulated city (refreshes with the parent tick). */
export function MonitorPanel({ app }: { app: LiveApp }) {
  const e = app.engine;
  const env = e.environment.snapshot();
  const k = e.kpi();
  const m = app.monitor;
  const series = (f: (p: (typeof m)[number]) => number): number[] => m.map(f);
  const ds = env.buildings.ds;
  const damaged = ds[2]! + ds[3]! + ds[4]!;
  const orch = app.orch;
  const d = orch.last;
  return (
    <div className="hl-monitor">
      <Group
        title="Thời tiết"
        spark={{ values: series((p) => p.rain), color: "#4aa3ff", label: "Mưa mm/h", min: 0 }}
        rows={[
          { label: "Cường độ mưa", value: fmt(env.rainMmH, 1), unit: "mm/h", level: lvl(env.rainMmH, 30, 80) },
          { label: "Mưa tích lũy", value: fmt(env.cumRainMm, 1), unit: "mm" },
          { label: "Gió TB / giật đỉnh", value: `${fmt(env.windMps, 1)} / ${fmt(env.gustPeak, 0)}`, unit: "m/s", level: lvl(env.windMps, 14, 25) },
          { label: "Hướng gió", value: fmt(env.windDirDeg, 0), unit: "°" },
          { label: "Sương mù / nhiệt dị thường", value: `${fmt(env.fog, 2)} / ${fmt(env.heatC, 1)}`, unit: "·°C" },
          { label: "Điện lưới", value: fmt(app.engine.scn.power * 100, 0), unit: "%", level: app.engine.scn.power < 1 ? "bad" : undefined },
        ]}
      />
      <Group
        title="Nước & mặt đất"
        spark={{ values: series((p) => p.maxDepth), color: "#1f6fd1", label: "Độ sâu ngập lớn nhất m", min: 0 }}
        rows={[
          { label: "Ngập sâu nhất", value: fmt(env.flood.maxDepth, 2), unit: "m", level: lvl(env.flood.maxDepth, 0.15, 0.5) },
          { label: "Diện tích ngập", value: fmt(env.flood.inundatedKm2, 3), unit: "km²" },
          { label: "Thể tích nước", value: fmt(env.flood.volumeM3, 0), unit: "m³" },
          { label: "Lưu lượng sông tràn", value: fmt(env.flood.overflowQ, 0), unit: "m³/s" },
          { label: "Cống bị tắc", value: fmt(env.flood.drainClog * 100, 0), unit: "%" },
          { label: "Bùn phủ / đường hư", value: `${fmt(env.surface.mudKm2, 3)} km² / ${fmt(env.surface.damagedRoadKm, 2)} km` },
        ]}
      />
      <Group
        title="Công trình"
        spark={{ values: series((p) => p.damaged), color: "#ef5350", label: "Nhà hư hại", min: 0 }}
        rows={[
          { label: "Nhà hư hại (DS≥2)", value: fmt(damaged), unit: `/ ${e.world.buildings.length}`, level: lvl(damaged, 5, 40) },
          { label: "DS 1 · 2 · 3 · 4", value: `${ds[1]} · ${ds[2]} · ${ds[3]} · ${ds[4]}` },
          { label: "Kính vỡ TB", value: fmt(env.buildings.windowsBroken * 100, 1), unit: "%" },
          { label: "Mái bay TB", value: fmt(env.buildings.roofLost * 100, 1), unit: "%" },
          { label: "Sập một phần", value: fmt(env.buildings.collapsed), level: env.buildings.collapsed ? "bad" : undefined },
          { label: "Ngập tầng trệt", value: fmt(env.buildings.floodedFloors) },
        ]}
      />
      <Group
        title="Cây · vật thể · rác"
        rows={[
          { label: "Cây đổ / đã dọn", value: `${env.trees.fallen} / ${env.trees.cleared}`, level: env.trees.fallen > 0 ? "warn" : undefined },
          { label: "Cột đèn đổ", value: fmt(env.furniture.lampsDown) },
          { label: "Biển quảng cáo rơi", value: fmt(env.furniture.billboardsDown) },
          { label: "Mảnh vỡ: bay · nổi · dưới đất", value: `${env.debris.air} · ${env.debris.floating} · ${env.debris.ground}` },
          { label: "Rác trên đường", value: fmt(env.debris.litterGround) },
        ]}
      />
      <Group
        title="Giao thông"
        spark={{ values: series((p) => p.speedRatio), color: "#34c759", label: "Tốc độ dòng xe / tự do", min: 0, max: 1 }}
        rows={[
          { label: "Phương tiện", value: fmt(k.vehicles.total), unit: `(${k.vehicles.car} ô tô · ${k.vehicles.moto} xe máy)` },
          { label: "Tốc độ / tốc độ tự do", value: fmt(k.speedRatio * 100, 0), unit: "%", level: k.speedRatio < 0.35 ? "bad" : k.speedRatio < 0.6 ? "warn" : undefined },
          { label: "Hàng đợi · kẹt cứng", value: `${k.vehicles.queued} · ${k.vehicles.stalled}`, level: lvl(k.vehicles.stalled, 3, 15) },
          { label: "Đường đóng · ngập · bị chặn", value: `${env.roads.closed} · ${env.roads.flooded} · ${env.roads.blockedByObstacles}` },
          { label: "Đèn tín hiệu tắt", value: fmt(k.signalsDark), level: k.signalsDark ? "warn" : undefined },
          { label: "Mạng đường thông", value: fmt(env.flood.passableFraction * 100, 0), unit: "%" },
        ]}
      />
      <Group
        title="Con người & metro"
        spark={{ values: series((p) => p.pedsOut), color: "#ffca28", label: "Người ngoài trời", min: 0 }}
        rows={[
          { label: "Ngoài trời", value: fmt(k.pedsOut) },
          { label: "Mắc kẹt", value: fmt(k.stranded), level: k.stranded ? "bad" : undefined },
          { label: "Chuyến đi hoàn thành", value: fmt(k.trips.done), unit: `(huỷ ${k.trips.cancelled})` },
          { label: "Metro: chờ · trên tàu", value: `${k.metro.waiting} · ${k.metro.riding}` },
          { label: "Metro: trạng thái", value: e.metro.lines.map((l) => (l.status === "normal" ? "bình thường" : l.status === "reduced" ? "giảm tốc" : "dừng")).join(", ") || "–" },
        ]}
      />
      <Group
        title="Mạng nơ-ron điều phối"
        rows={[
          { label: "Chế độ", value: orch.mode === "nn" ? "mạng nơ-ron" : orch.mode === "teacher" ? "quy tắc (giáo viên)" : "tắt" },
          { label: "Chu kỳ quyết định", value: fmt(orch.intervalS), unit: "s" },
          { label: "Chu kỳ đèn × · thích ứng ×", value: d ? `${d.applied.cycleMult.toFixed(2)} · ${d.applied.adaptGain.toFixed(2)}` : "–" },
          { label: "Tốc độ khuyến cáo · nhu cầu", value: d ? `${d.applied.speedFactor.toFixed(2)} · ${d.applied.demandThrottle.toFixed(2)}` : "–" },
          { label: "Lá chắn an toàn kích hoạt", value: d && d.shield.length ? String(d.shield.length) : "0", level: d && d.shield.length ? "warn" : undefined },
          { label: "Gợi ý từ AI", value: orch.hint ? `${orch.hint.source} (w=${orch.hint.weight.toFixed(2)})` : "không" },
        ]}
      />
    </div>
  );
}
