import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import {
  useCreateRunMutation,
  useDeleteScenarioMutation,
  useScenarioQuery,
} from "../api/api";
import { useAuth } from "../auth/AuthContext";
import { Notice, PageHeading } from "../components/Ui";
import { errorMessage } from "../lib/errors";

export function ScenarioDetailPage() {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const scenario = useScenarioQuery(id);
  const [createRun, runState] = useCreateRunMutation();
  const [deleteScenario, deleteState] = useDeleteScenarioMutation();
  const [error, setError] = useState("");

  async function runNow() {
    setError("");
    try {
      const response = await createRun({ scenarioId: id }).unwrap();
      navigate(`/runs/${response.run.id}`);
    } catch (reason) {
      setError(errorMessage(reason));
    }
  }

  async function remove() {
    if (!window.confirm("Xóa kịch bản này?")) return;
    setError("");
    try {
      await deleteScenario(id).unwrap();
      navigate("/scenarios");
    } catch (reason) {
      setError(errorMessage(reason));
    }
  }

  if (scenario.isLoading) return <div className="panel panel-loading">Đang tải kịch bản…</div>;
  if (scenario.isError || !scenario.data) {
    return <Notice tone="error">{errorMessage(scenario.error)}</Notice>;
  }
  const item = scenario.data.scenario;

  return (
    <>
      <PageHeading
        eyebrow="CHI TIẾT KỊCH BẢN"
        title={item.name}
        description={item.description || "Chưa có mô tả."}
        action={
          user?.role === "analyst" || user?.role === "admin" ? (
            <div className="button-row">
              <Link className="button button-outline" to={`/scenarios/${id}/edit`}>Chỉnh sửa</Link>
              <button className="button button-primary" disabled={runState.isLoading} onClick={() => void runNow()}>
                {runState.isLoading ? "Đang chạy…" : "Chạy mô phỏng"}
              </button>
            </div>
          ) : undefined
        }
      />
      {error && <Notice tone="error">{error}</Notice>}
      <div className="detail-grid">
        <section className="panel">
          <div className="panel-heading"><div><div className="eyebrow">ĐẦU VÀO</div><h2>Thông số kịch bản</h2></div></div>
          <div className="detail-table">
            <div><span>Seed</span><strong>{item.inputs.seed}</strong></div>
            <div><span>Thời lượng</span><strong>{item.inputs.duration_minutes} phút</strong></div>
            <div><span>Nhu cầu</span><strong>{item.inputs.demand_pcu_per_hour} PCU/giờ</strong></div>
            <div><span>Giảm nhu cầu</span><strong>{item.inputs.demand_reduction_percent}%</strong></div>
            <div><span>Cạnh đóng</span><strong>{item.inputs.closed_link_id ?? "Không"}</strong></div>
            <div><span>Cường độ mưa</span><strong>{item.inputs.rainfall_intensity_mm_per_hour} mm/giờ</strong></div>
            <div><span>Curve Number</span><strong>{item.inputs.curve_number}</strong></div>
            <div><span>Phân bố mưa</span><strong>{item.inputs.rainfall_profile}</strong></div>
            <div><span>Ghép ngập → giao thông</span><strong>{item.inputs.couple_flood_to_traffic ? "Bật" : "Tắt"}</strong></div>
            <div><span>Mô hình bơm</span><strong>{item.inputs.enable_pumps ? "Bật" : "Tắt"}</strong></div>
          </div>
        </section>
        <aside className="detail-side">
          <div className="panel">
            <div className="eyebrow">QUẢN LÝ</div>
            <h3>Lưu trong MongoDB</h3>
            <p className="muted-copy">Lượt chạy sẽ tham chiếu tới kịch bản và lưu ảnh chụp đầu vào để phát lại.</p>
            <div className="detail-meta">
              <span>Ngày tạo</span>
              <strong>{new Date(item.createdAt).toLocaleString("vi-VN")}</strong>
            </div>
            <div className="detail-meta">
              <span>Cập nhật</span>
              <strong>{new Date(item.updatedAt).toLocaleString("vi-VN")}</strong>
            </div>
            {(user?.role === "analyst" || user?.role === "admin") && (
              <button className="button button-danger button-wide" disabled={deleteState.isLoading} onClick={() => void remove()}>
                Xóa kịch bản
              </button>
            )}
          </div>
          <Notice tone="warning">Các giá trị là giả định demo, không được hiệu chuẩn với số liệu thực địa.</Notice>
        </aside>
      </div>
    </>
  );
}
