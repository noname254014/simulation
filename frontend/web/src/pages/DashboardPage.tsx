import { Link } from "react-router";
import { useRunsQuery, useScenariosQuery } from "../api/api";
import { errorMessage } from "../lib/errors";
import { formatNumber, MetricCard } from "../components/Ui";
import { GateHero } from "../components/GateHero";

export function DashboardPage() {
  const scenarios = useScenariosQuery();
  const runs = useRunsQuery(8);
  const latestRun = runs.data?.runs[0];
  const isLoading = scenarios.isLoading || runs.isLoading;
  const error =
    scenarios.error || runs.error
      ? errorMessage(scenarios.error ?? runs.error)
      : "";

  return (
    <>
      <GateHero>
        <div className="eyebrow">Cổng thành</div>
        <h1>Sa bàn Thăng Long</h1>
        <p>Mô phỏng giao thông và ngập trên một đô thị tổng hợp: dựng kịch bản, chạy mô hình, so sánh kết quả.</p>
        <div className="gate-hero-actions">
          <Link className="button button-primary" to="/hanoi-live">Vào sa bàn sống</Link>
          <Link className="button button-outline" to="/scenarios/new">Tạo kịch bản</Link>
        </div>
        <small className="gate-hero-note">Dữ liệu tổng hợp, mô hình chưa hiệu chỉnh: không dùng để quyết định ngoài đời.</small>
      </GateHero>
      {error && <div className="notice notice-error">{error}</div>}
      <div className="metrics-grid">
        <MetricCard
          label="KỊCH BẢN CỦA TÔI"
          value={isLoading ? "…" : String(scenarios.data?.scenarios.length ?? 0)}
          note="Được lưu trong MongoDB"
          accent="blue"
        />
        <MetricCard
          label="LƯỢT ĐÃ CHẠY"
          value={isLoading ? "…" : String(runs.data?.runs.length ?? 0)}
          note="Lưu cùng kết quả và dấu băm"
          accent="green"
        />
        <MetricCard
          label="TỐC ĐỘ TRUNG BÌNH"
          value={formatNumber(latestRun?.result.baseline.metrics.average_speed_kmh)}
          unit="km/h"
          note="Lượt chạy gần nhất"
          accent="amber"
        />
        <MetricCard
          label="ĐỘ SÂU NGẬP ĐỈNH"
          value={formatNumber(latestRun?.result.flood_lite.max_depth_m, 3)}
          unit="m"
          note="Flood-lite · trung bình ô"
          accent="red"
        />
      </div>

      <div className="dashboard-grid">
        <section className="panel panel-large">
          <div className="panel-heading">
            <div>
              <div className="eyebrow">MÔ HÌNH HỆ THỐNG</div>
              <h2>Mạng hành lang tổng hợp</h2>
            </div>
            <Link className="quiet-link" to="/network">Mở dữ liệu mạng ↗</Link>
          </div>
          <div className="corridor-illustration" aria-label="Sơ đồ hành lang bốn đoạn">
            <div className="corridor-road">
              {["Nút nguồn", "Nút 01", "Nút 02", "Nút 03", "Nút thoát"].map((node, index) => (
                <div className="corridor-stop" key={node}>
                  <span className="node-dot" />
                  <small>{node}</small>
                  {index < 4 && <span className="road-segment"><i /></span>}
                </div>
              ))}
            </div>
            <div className="corridor-caption">
              <span>4 cạnh · 5 nút</span>
              <span>Độ dài mỗi cạnh: 600 m</span>
              <span>Không định vị địa lý</span>
            </div>
          </div>
          <div className="callout-line">
            <span className="callout-marker">i</span>
            Mạng giao thông và lưu vực là dữ liệu tổng hợp, chưa đại diện cho Hà Nội.
          </div>
        </section>

        <section className="panel">
          <div className="panel-heading">
            <div>
              <div className="eyebrow">LƯỢT MÔ PHỎNG</div>
              <h2>Gần đây</h2>
            </div>
            <Link className="quiet-link" to="/runs">Tất cả ↗</Link>
          </div>
          {runs.data?.runs.length ? (
            <div className="compact-list">
              {runs.data.runs.slice(0, 4).map((run) => (
                <Link className="compact-row" to={`/runs/${run.id}`} key={run.id}>
                  <span className="run-icon">R</span>
                  <span className="compact-copy">
                    <strong>Kịch bản {run.scenarioId.slice(-6)}</strong>
                    <small>{new Date(run.createdAt).toLocaleString("vi-VN")}</small>
                  </span>
                  <span className="row-arrow">↗</span>
                </Link>
              ))}
            </div>
          ) : (
            <div className="empty-compact">
              <p>Chưa có lượt chạy nào.</p>
              <Link to="/scenarios/new">Tạo kịch bản đầu tiên</Link>
            </div>
          )}
        </section>
      </div>

      <section className="panel workflow-panel">
        <div>
          <div className="eyebrow">QUY TRÌNH MÔ PHỎNG</div>
          <h2>Từ giả định đến kết quả có thể lặp lại</h2>
        </div>
        <div className="workflow-steps">
          <div><span>01</span><strong>Thiết lập đầu vào</strong><small>Giao thông · mưa · can thiệp</small></div>
          <div><span>02</span><strong>Chạy mô hình</strong><small>CTM · Flood-lite · tùy chọn ghép</small></div>
          <div><span>03</span><strong>Kiểm tra & so sánh</strong><small>Bất biến · replay · dấu băm</small></div>
        </div>
      </section>
    </>
  );
}
