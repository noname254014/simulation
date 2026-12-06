import { useMemo, useState } from "react";
import {
  useRunAnalysisMutation,
  useScenariosQuery,
} from "../api/api";
import type { AnalysisModuleName, AnalysisResponse } from "../api/types";
import { errorMessage } from "../lib/errors";
import { useAuth } from "../auth/AuthContext";
import { Notice, PageHeading } from "../components/Ui";

const MODULE_LABELS: Record<AnalysisModuleName, string> = {
  invariants: "Bất biến (INV)",
  demand: "Nhu cầu Furness",
  assignment: "Gán lưu lượng UE/SO + PoA",
  signals: "Sóng xanh",
  flood2d: "Ngập 2-D",
  resilience: "Phục hồi Bruneau",
  monte_carlo: "Monte Carlo",
  metrics: "Chỉ số kiểm chứng",
  nsga2: "NSGA-II tối ưu",
  mms: "MMS nghiệm số",
  stackelberg: "Stackelberg",
  sir: "Dịch SIR",
  coupled_demand: "Metro→đường (coupled)",
  multirate: "Đa nhịp multirate",
  equilibrium: "Cân bằng game nâng cao",
  chemistry: "Hóa học NO/NO₂/O₃",
  assimilation: "Đồng hóa EnKF",
  shallowwater: "Nước nông 1-D",
  power_dispatch: "Kinh tế điện + pin",
  max_pressure: "Tín hiệu max-pressure",
  viability2d: "Viability 2-D",
  shield: "Shield + OOD",
  multirate_coupled: "Multirate↔CTM (thật)",
  shallowwater2d: "Dam-break SWE 2-D (benchmark)",
  urban_flood2d: "Ngập đô thị 2-D (Local Inertial / Diffusive)",
  swe2d: "Saint-Venant 2-D đầy đủ + địa hình + vỡ đê",
  identifiability: "Nhận dạng tham số",
  flood_assimilation: "EnKF→lũ (state)",
  safecontrol: "Shield verify + CMDP",
  airquality: "Không khí Briggs/AQI",
  pump_lp: "LP bơm trước mưa",
  si: "Nhận dạng cấu trúc SI",
  rgcn: "R-GCN truyền tin",
  sectorpack: "Khung gói ngành SPF",
  invariant_extras: "Bất biến mở rộng",
};

const ALL_MODULES = Object.keys(MODULE_LABELS) as AnalysisModuleName[];

export function AnalysisPage() {
  const { user } = useAuth();
  const scenarios = useScenariosQuery();
  const [runAnalysis, state] = useRunAnalysisMutation();
  const [scenarioId, setScenarioId] = useState("");
  const [selected, setSelected] = useState<Set<AnalysisModuleName>>(
    new Set(["invariants", "assignment", "resilience"]),
  );
  const [paramsText, setParamsText] = useState("");
  const [result, setResult] = useState<AnalysisResponse | null>(null);
  const [error, setError] = useState("");

  const scenarioList = scenarios.data?.scenarios ?? [];
  const chosen = useMemo(
    () => scenarioList.find((s) => s.id === scenarioId) ?? null,
    [scenarioList, scenarioId],
  );

  function toggle(module: AnalysisModuleName) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(module)) next.delete(module);
      else next.add(module);
      return next;
    });
  }

  async function submit() {
    setError("");
    setResult(null);
    if (!chosen) {
      setError("Hãy chọn một kịch bản đã lưu.");
      return;
    }
    if (selected.size === 0) {
      setError("Chọn ít nhất một module phân tích.");
      return;
    }
    let params: Record<string, unknown> | undefined;
    if (paramsText.trim()) {
      try {
        params = JSON.parse(paramsText) as Record<string, unknown>;
      } catch {
        setError("params không phải JSON hợp lệ.");
        return;
      }
    }
    try {
      const response = await runAnalysis({
        inputs: chosen.inputs,
        modules: [...selected],
        params,
      }).unwrap();
      setResult(response);
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  return (
    <div>
      <PageHeading
        eyebrow="PHÂN TÍCH MỞ RỘNG"
        title="Phòng thí nghiệm mô hình"
        description="Chạy một kịch bản đã lưu qua các module toán-lý (bất biến, gán lưu lượng, metro/điện proxy, tối ưu, UQ). Kết quả là synthetic/unverified, không lưu lại."
      />
      {error && <Notice tone="error">{error}</Notice>}
      {user && user.role === "viewer" && (
        <Notice tone="warning">
          Tài khoản viewer chỉ xem được — phân tích yêu cầu vai trò analyst hoặc admin.
        </Notice>
      )}

      <section className="panel">
        <div className="panel-heading">
          <div>
            <div className="eyebrow">ĐẦU VÀO</div>
            <h2>Kịch bản & module</h2>
          </div>
        </div>
        <div className="form-grid">
          <label className="field">
            <span>Kịch bản</span>
            <select
              value={scenarioId}
              onChange={(e) => setScenarioId(e.target.value)}
            >
              <option value="">— Chọn kịch bản —</option>
              {scenarioList.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
        </div>
        {scenarioList.length === 0 && !scenarios.isLoading && (
          <Notice tone="info">
            Chưa có kịch bản nào — tạo kịch bản ở mục Kịch bản trước.
          </Notice>
        )}
        <fieldset className="module-picker">
          <legend>Module phân tích</legend>
          {ALL_MODULES.map((m) => (
            <label key={m} className="module-check">
              <input
                type="checkbox"
                checked={selected.has(m)}
                onChange={() => toggle(m)}
              />
              <span>{MODULE_LABELS[m]}</span>
            </label>
          ))}
        </fieldset>
        <label className="field">
          <span>
            Tham số module (JSON, tùy chọn)
            <small className="field-unit">vd {"{\"monte_carlo\":{\"n_runs\":4}}"}</small>
          </span>
          <textarea
            rows={3}
            value={paramsText}
            onChange={(e) => setParamsText(e.target.value)}
            placeholder='{"monte_carlo":{"n_runs":4}}'
          />
        </label>
        <div className="button-row">
          <button
            className="button button-primary"
            onClick={() => void submit()}
            disabled={
              state.isLoading ||
              !chosen ||
              selected.size === 0 ||
              user?.role === "viewer"
            }
          >
            {state.isLoading ? "Đang chạy…" : "Chạy phân tích"}
          </button>
        </div>
      </section>

      {result && (
        <section className="panel panel-large">
          <div className="panel-heading">
            <div>
              <div className="eyebrow">KẾT QUẢ</div>
              <h2>
                Run {result.run_id} · {result.modules_run.length} module
              </h2>
            </div>
          </div>
          <Notice tone="warning">{result.validity.message}</Notice>
          {Object.keys(result.module_errors).length > 0 && (
            <Notice tone="error">
              Module lỗi: {Object.entries(result.module_errors)
                .map(([k, v]) => `${k}: ${v}`)
                .join(" · ")}
            </Notice>
          )}
          <div className="metric-grid">
            {Object.entries(result.baseline_metrics)
              .slice(0, 6)
              .map(([key, value]) => (
                <article key={key} className="metric-card metric-blue">
                  <div className="metric-label">{key}</div>
                  <div className="metric-value">
                    {typeof value === "number"
                      ? new Intl.NumberFormat("vi-VN", {
                          maximumFractionDigits: 2,
                        }).format(value)
                      : String(value)}
                  </div>
                </article>
              ))}
          </div>
          {result.modules_run.map((name) => (
            <details key={name} className="analysis-module" open={name === "assignment"}>
              <summary>
                <strong>{MODULE_LABELS[name]}</strong>
                {result.module_errors[name] && (
                  <span className="module-error-tag">lỗi</span>
                )}
              </summary>
              <pre className="analysis-json">
                {JSON.stringify(result.analyses[name], null, 2)}
              </pre>
            </details>
          ))}
        </section>
      )}
    </div>
  );
}
