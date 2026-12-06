import { useState } from "react";
import { Link, useParams } from "react-router";
import { useReplayMutation, useRunQuery } from "../api/api";
import { useAuth } from "../auth/AuthContext";
import { LineChart, MetricCard, Notice, PageHeading, formatNumber } from "../components/Ui";
import { errorMessage } from "../lib/errors";

export function RunDetailPage() {
  const { id = "" } = useParams();
  const { user } = useAuth();
  const run = useRunQuery(id);
  const [replay, replayState] = useReplayMutation();
  const [replayError, setReplayError] = useState("");
  const item = run.data?.run;
  const result = item?.result;
  const metrics = result?.baseline.metrics;

  async function verifyReplay() {
    setReplayError("");
    try {
      await replay(id).unwrap();
    } catch (error) {
      setReplayError(errorMessage(error));
    }
  }

  function downloadResult() {
    if (!result) return;
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `hcos-run-${id}.json`;
    anchor.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  if (run.isLoading) return <div className="panel panel-loading">Đang tải kết quả…</div>;
  if (run.isError || !item || !result || !metrics) {
    return <Notice tone="error">{errorMessage(run.error)}</Notice>;
  }

  const replayResult = replayState.data;
  const canRun = user?.role === "analyst" || user?.role === "admin";
  return (
    <>
      <PageHeading
        eyebrow="BÁO CÁO MÔ PHỎNG"
        title={`Kết quả · ${id.slice(-8)}`}
        description={`Thực thi ${new Date(item.createdAt).toLocaleString("vi-VN")} · ${item.scenarioSnapshot.duration_minutes} phút`}
        action={<div className="button-row"><button className="button button-outline" onClick={downloadResult}>Tải JSON</button>{canRun && <button className="button button-primary" disabled={replayState.isLoading} onClick={() => void verifyReplay()}>{replayState.isLoading ? "Đang replay…" : "Kiểm tra replay"}</button>}</div>}
      />
      {replayError && <Notice tone="error">{replayError}</Notice>}
      {replayResult && (
        <Notice tone={replayResult.replay_match ? "success" : "error"}>
          {replayResult.replay_match
            ? "Replay khớp: dấu băm đầu ra giống với lần chạy đã lưu."
            : "Replay không khớp: dấu băm đầu ra đã thay đổi."}
          <span className="mono notice-hash">{replayResult.replayed_output_sha256}</span>
        </Notice>
      )}
      <div className="metrics-grid metrics-grid-three">
        <MetricCard label="TỐC ĐỘ TRUNG BÌNH" value={formatNumber(metrics.average_speed_kmh)} unit="km/h" accent="blue" />
        <MetricCard label="THỜI GIAN TRỄ" value={formatNumber(metrics.delay_pcu_hours)} unit="PCU·giờ" accent="amber" />
        <MetricCard label="ĐỈNH ĐỘ SÂU FLOOD-LITE" value={formatNumber(result.flood_lite.max_depth_m, 3)} unit="m" note="Độ sâu trung bình ô tổng hợp" accent="red" />
      </div>

      <div className="results-grid">
        <section className="panel">
          <div className="panel-heading"><div><div className="eyebrow">CTM · GIAO THÔNG</div><h2>Phương tiện trong mạng</h2></div><span className="unit-tag">PCU</span></div>
          <LineChart points={result.baseline.series} valueKey="vehicles_in_network" label="Số PCU trong mạng theo thời gian" />
          <div className="result-stat-grid">
            <div><span>Đã vào mạng</span><strong>{formatNumber(metrics.entered_pcu)}</strong></div>
            <div><span>Đã thoát mạng</span><strong>{formatNumber(metrics.exited_pcu)}</strong></div>
            <div><span>Còn lại</span><strong>{formatNumber(metrics.remaining_pcu)}</strong></div>
            <div><span>Sai số bảo toàn</span><strong>{formatNumber(metrics.mass_balance_error_pcu, 8)}</strong></div>
          </div>
        </section>
        <section className="panel">
          <div className="panel-heading"><div><div className="eyebrow">HYD · FLOOD-LITE</div><h2>Độ sâu nước cực đại</h2></div><span className="unit-tag">m</span></div>
          <LineChart points={result.flood_lite.series} valueKey="max_depth_m" color="#0b9a91" label="Độ sâu cực đại theo thời gian" />
          <div className="result-stat-grid">
            <div><span>Dòng chảy tích lũy</span><strong>{formatNumber(result.flood_lite.cumulative_runoff_volume_m3)} m³</strong></div>
            <div><span>Nước được bơm</span><strong>{formatNumber(result.flood_lite.cumulative_pumped_volume_m3)} m³</strong></div>
            <div><span>Sai số thể tích</span><strong>{formatNumber(result.flood_lite.mass_balance_error_m3, 8)} m³</strong></div>
            <div><span>Profile mưa</span><strong>{item.scenarioSnapshot.rainfall_profile}</strong></div>
          </div>
        </section>
      </div>

      {result.alternative && (
        <section className="panel">
          <div className="panel-heading"><div><div className="eyebrow">BASELINE · PHƯƠNG ÁN</div><h2>Can thiệp giảm nhu cầu {result.intervention.value_percent}%</h2></div></div>
          <div className="comparison-result">
            <div><span>Thời gian trễ baseline</span><strong>{formatNumber(metrics.delay_pcu_hours)} PCU·giờ</strong></div>
            <div><span>Thời gian trễ phương án</span><strong>{formatNumber(result.alternative.metrics.delay_pcu_hours)} PCU·giờ</strong></div>
            <div><span>Tốc độ phương án</span><strong>{formatNumber(result.alternative.metrics.average_speed_kmh)} km/h</strong></div>
          </div>
          <p className="muted-copy">{result.intervention.description}</p>
        </section>
      )}

      {result.impact && (
        <Notice tone="warning">
          Đã bật ghép ngập → giao thông. Tham số tác động mang nhãn chưa kiểm chứng; không diễn giải như ngưỡng đóng đường thật.
        </Notice>
      )}
      <div className="report-footer">
        <div><span className="eyebrow">ĐẦU VÀO</span><p><Link to={`/scenarios/${item.scenarioId}`}>Mở kịch bản liên quan ↗</Link></p></div>
        <div><span className="eyebrow">SHA-256</span><p className="mono">{result.baseline.output_sha256}</p></div>
        <div><span className="eyebrow">GIỚI HẠN</span><p className="validity-copy">{result.baseline.validity.message} {result.flood_lite.validity.message}</p></div>
      </div>
    </>
  );
}
