import { useState } from "react";
import { Link } from "react-router";
import { useLazyCompareRunsQuery, useRunsQuery } from "../api/api";
import { DataState, EmptyState, formatNumber, PageHeading } from "../components/Ui";
import { errorMessage } from "../lib/errors";

export function RunsPage() {
  const runs = useRunsQuery(50);
  const [base, setBase] = useState("");
  const [alt, setAlt] = useState("");
  const [compareRuns, comparison] = useLazyCompareRunsQuery();
  const items = runs.data?.runs ?? [];

  return (
    <>
      <PageHeading
        eyebrow="LỊCH SỬ THỰC THI"
        title="Lượt mô phỏng"
        description="Kết quả được lưu cùng đầu vào, dấu băm và trạng thái kiểm tra để có thể replay."
        action={<Link className="button button-primary" to="/scenarios">Mở kịch bản</Link>}
      />
      <DataState
        loading={runs.isLoading}
        error={runs.error ? errorMessage(runs.error) : undefined}
        retry={() => void runs.refetch()}
      >
        {items.length === 0 ? (
          <div className="panel">
            <EmptyState title="Chưa có lượt mô phỏng" detail="Chạy một kịch bản để xem kết quả và kiểm tra khả năng tái lập." action={<Link className="button button-primary" to="/scenarios">Chọn kịch bản</Link>} />
          </div>
        ) : (
          <>
            <section className="panel compare-panel">
              <div className="panel-heading">
                <div><div className="eyebrow">PHÂN TÍCH SO SÁNH</div><h2>So sánh hai lượt chạy</h2></div>
                <button
                  className="button button-outline"
                  disabled={!base || !alt || base === alt || comparison.isLoading}
                  onClick={() => void compareRuns({ base, alt })}
                >
                  {comparison.isLoading ? "Đang so sánh…" : "So sánh"}
                </button>
              </div>
              <div className="compare-selects">
                <label className="field"><span>Baseline</span><select value={base} onChange={(event) => setBase(event.target.value)}><option value="">Chọn lượt chạy</option>{items.map((run) => <option value={run.id} key={run.id}>{run.id.slice(-8)} · {new Date(run.createdAt).toLocaleString("vi-VN")}</option>)}</select></label>
                <label className="field"><span>Phương án</span><select value={alt} onChange={(event) => setAlt(event.target.value)}><option value="">Chọn lượt chạy</option>{items.map((run) => <option value={run.id} key={run.id}>{run.id.slice(-8)} · {new Date(run.createdAt).toLocaleString("vi-VN")}</option>)}</select></label>
              </div>
              {comparison.isError && <div className="notice notice-error">{errorMessage(comparison.error)}</div>}
              {comparison.data && (
                <div className="comparison-result">
                  <div><span>Chênh lệch thời gian trễ</span><strong>{formatNumber(comparison.data.delay_pcu_hours.difference)} PCU·giờ</strong></div>
                  <div><span>Chênh lệch tốc độ TB</span><strong>{formatNumber(comparison.data.average_speed_kmh.difference)} km/h</strong></div>
                </div>
              )}
            </section>
            <section className="panel table-panel">
              <div className="panel-heading"><div><div className="eyebrow">ĐÃ LƯU TRÊN MONGODB</div><h2>{items.length} lượt gần nhất</h2></div></div>
              <div className="table-scroll">
                <table>
                  <thead><tr><th>Mã lượt chạy</th><th>Kịch bản</th><th>Ngày chạy</th><th>Tốc độ TB</th><th>Độ sâu ngập</th><th /></tr></thead>
                  <tbody>
                    {items.map((run) => (
                      <tr key={run.id}>
                        <td><span className="mono">{run.id.slice(-10)}</span></td>
                        <td>{run.scenarioSnapshot.duration_minutes} phút · {run.scenarioSnapshot.demand_pcu_per_hour} PCU/h</td>
                        <td>{new Date(run.createdAt).toLocaleString("vi-VN")}</td>
                        <td>{formatNumber(run.result.baseline.metrics.average_speed_kmh)} km/h</td>
                        <td>{formatNumber(run.result.flood_lite.max_depth_m, 3)} m</td>
                        <td><Link className="quiet-link" to={`/runs/${run.id}`}>Chi tiết ↗</Link></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        )}
      </DataState>
    </>
  );
}
