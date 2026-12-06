import { useState } from "react";
import { Link } from "react-router";
import { useCreateRunMutation, useScenariosQuery } from "../api/api";
import { errorMessage } from "../lib/errors";
import { EmptyState, PageHeading } from "../components/Ui";

export function ScenariosPage() {
  const scenarios = useScenariosQuery();
  const [createRun, runState] = useCreateRunMutation();
  const [runError, setRunError] = useState("");

  async function runScenario(scenarioId: string) {
    setRunError("");
    try {
      await createRun({ scenarioId }).unwrap();
    } catch (error) {
      setRunError(errorMessage(error));
    }
  }

  return (
    <>
      <PageHeading
        eyebrow="THƯ VIỆN KỊCH BẢN"
        title="Kịch bản mô phỏng"
        description="Lưu bộ thông số đầu vào, chỉnh sửa và chạy lại cùng một kịch bản."
        action={<Link className="button button-primary" to="/scenarios/new">+ Tạo kịch bản</Link>}
      />
      {runError && <div className="notice notice-error" role="alert">{runError}</div>}
      {scenarios.isError && (
        <div className="notice notice-error">{errorMessage(scenarios.error)}</div>
      )}
      {scenarios.isLoading ? (
        <div className="panel panel-loading">Đang tải kịch bản…</div>
      ) : scenarios.data?.scenarios.length ? (
        <div className="scenario-grid">
          {scenarios.data.scenarios.map((scenario) => (
            <article className="scenario-card" key={scenario.id}>
              <div className="scenario-card-top">
                <span className="scenario-symbol">SC</span>
                <span className="status-tag">SYNTHETIC</span>
              </div>
              <Link to={`/scenarios/${scenario.id}`} className="scenario-title">
                {scenario.name}
              </Link>
              <p>{scenario.description || "Chưa có mô tả cho kịch bản này."}</p>
              <div className="scenario-tags">
                <span className="scenario-tag">{scenario.inputs.duration_minutes} phút</span>
                <span className="scenario-tag">{scenario.inputs.demand_pcu_per_hour} PCU/h</span>
                <span className="scenario-tag">{scenario.inputs.rainfall_intensity_mm_per_hour} mm/h</span>
              </div>
              <div className="scenario-card-footer">
                <small>Cập nhật {new Date(scenario.updatedAt).toLocaleDateString("vi-VN")}</small>
                <button
                  className="button button-small button-primary"
                  disabled={runState.isLoading}
                  onClick={() => void runScenario(scenario.id)}
                >
                  Chạy mô phỏng
                </button>
              </div>
            </article>
          ))}
        </div>
      ) : (
        <div className="panel">
          <EmptyState
            title="Chưa có kịch bản"
            detail="Tạo kịch bản đầu tiên để chạy mô hình giao thông và thủy văn."
            action={<Link className="button button-primary" to="/scenarios/new">Tạo kịch bản</Link>}
          />
        </div>
      )}
    </>
  );
}
