import type { LiveApp } from "../../lib/hanoiLive/app/LiveApp";
import { buildComparison, summarize, type SeriesPoint } from "../../lib/hanoiLive/events";
import { downloadJson, fmt } from "./common";

const LINES: { key: keyof SeriesPoint; label: string; color: string; scale: (p: SeriesPoint) => number }[] = [
  { key: "speedRatio", label: "Tốc độ dòng xe (tỉ lệ)", color: "#34c759", scale: (p) => p.speedRatio },
  { key: "maxDepth", label: "Ngập sâu nhất (/ 2 m)", color: "#4aa3ff", scale: (p) => Math.min(1, p.maxDepth / 2) },
  { key: "queued", label: "Xe xếp hàng (/ xe tối đa)", color: "#ffb74d", scale: (p) => p.queued / Math.max(1, p.vehicles + p.queued) },
  { key: "damaged", label: "Nhà hư hại (/ 880)", color: "#ef5350", scale: (p) => Math.min(1, p.damaged / 880) },
  { key: "pedsOut", label: "Người ngoài trời (/ 1000)", color: "#ffca28", scale: (p) => Math.min(1, p.pedsOut / 1000) },
];

function Chart({ series }: { series: SeriesPoint[] }) {
  const W = 300;
  const H = 110;
  if (series.length < 2) return null;
  const T = series[series.length - 1]!.t || 1;
  return (
    <figure style={{ margin: "6px 0" }}>
      <svg viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label="Diễn biến theo thời gian của kịch bản">
        <rect x="0" y="0" width={W} height={H} fill="rgb(22 27 37 / 70%)" rx="6" />
        {[0.25, 0.5, 0.75].map((g) => <line key={g} x1="0" x2={W} y1={H - g * (H - 8) - 4} y2={H - g * (H - 8) - 4} stroke="rgb(226 232 240 / 8%)" />)}
        {LINES.map((l) => (
          <polyline key={l.key} fill="none" stroke={l.color} strokeWidth="1.4" points={series.map((p) => `${((p.t / T) * W).toFixed(1)},${(H - 4 - Math.min(1, Math.max(0, l.scale(p))) * (H - 8)).toFixed(1)}`).join(" ")} />
        ))}
      </svg>
      <figcaption className="hc-note">{LINES.map((l) => <span key={l.key} style={{ color: l.color, marginRight: 8 }}>■ {l.label}</span>)}</figcaption>
    </figure>
  );
}

export function ResultTab({ app }: { app: LiveApp }) {
  const r = app.lastResult;
  const endAi = app.ai.find((e) => e.phase === "end" && e.outcome?.ok);
  if (!r) {
    return <p className="hc-note">Chưa có kết quả. Chạy một kịch bản ở tab “Kịch bản”; khi kết thúc (hoặc bấm Dừng) bảng so sánh trước / sau, các đỉnh và diễn biến sẽ hiện ở đây.</p>;
  }
  const rows = buildComparison(r.before, r.after);
  const groups = [...new Set(rows.map((x) => x.group))];
  return (
    <div>
      <div className="hc-h" style={{ marginTop: 0 }}>Tổng kết: {r.name}{r.aborted ? " (dừng sớm)" : ""}</div>
      <ul className="hl-sum">{summarize(r).map((s, i) => <li key={i}>{s}</li>)}</ul>
      <Chart series={r.series} />
      {groups.map((g) => (
        <table key={g} className="hl-table" aria-label={g}>
          <thead><tr><th>{g}</th><th>Trước</th><th>Sau</th></tr></thead>
          <tbody>
            {rows.filter((x) => x.group === g).map((x) => {
              const worse = x.bad === "up" ? x.after > x.before : x.bad === "down" ? x.after < x.before : false;
              return (
                <tr key={x.label} className={worse ? "hl-worse" : ""}>
                  <td>{x.label}</td>
                  <td>{fmt(x.before, x.digits)}</td>
                  <td>{fmt(x.after, x.digits)} <em>{x.unit}</em></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      ))}
      {endAi?.outcome && (
        <div className="hl-ai">
          <b>AI nhận xét khi kết thúc</b> <span className="hc-note">({endAi.outcome.isLLM ? endAi.outcome.model : "bộ phân tích cục bộ, không phải LLM"})</span>
          <p className="hl-narr">{endAi.outcome.narrative}</p>
        </div>
      )}
      <div className="hc-row" style={{ marginTop: 8 }}>
        <button type="button" className="hc-btn" onClick={() => downloadJson(`ket_qua_${r.id}.json`, r)}>Tải kết quả (JSON)</button>
      </div>
    </div>
  );
}
