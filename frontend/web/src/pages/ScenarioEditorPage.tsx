import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router";
import {
  useCreateScenarioMutation,
  useNetworkQuery,
  useScenarioQuery,
  useUpdateScenarioMutation,
} from "../api/api";
import type { ScenarioInput } from "../api/types";
import { errorMessage } from "../lib/errors";
import { useAppDispatch, useAppSelector } from "../store/hooks";
import { replaceDraft, resetDraft, updateDraft } from "../store/scenarioDraftSlice";
import { Notice, PageHeading } from "../components/Ui";

function NumericField({
  label,
  value,
  min,
  max,
  step = 1,
  suffix,
  onChange,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  step?: number;
  suffix?: string;
  onChange(value: number): void;
}) {
  return (
    <label className="field">
      <span>{label}{suffix && <small className="field-unit">{suffix}</small>}</span>
      <input
        type="number"
        value={value}
        min={min}
        max={max}
        step={step}
        required
        onChange={(event) => onChange(Number(event.target.value))}
      />
    </label>
  );
}

export function ScenarioEditorPage() {
  const { id } = useParams();
  const editing = Boolean(id);
  const navigate = useNavigate();
  const dispatch = useAppDispatch();
  const draft = useAppSelector((state) => state.scenarioDraft);
  const existing = useScenarioQuery(id ?? "", { skip: !id });
  const network = useNetworkQuery();
  const [createScenario, createState] = useCreateScenarioMutation();
  const [updateScenario, updateState] = useUpdateScenarioMutation();
  const [error, setError] = useState("");
  const pending = createState.isLoading || updateState.isLoading;

  useEffect(() => {
    if (existing.data?.scenario) {
      const { name, description, inputs } = existing.data.scenario;
      dispatch(replaceDraft({ name, description, inputs }));
    } else if (!editing) {
      dispatch(resetDraft());
    }
  }, [dispatch, editing, existing.data]);

  function updateInput<K extends keyof ScenarioInput>(
    key: K,
    value: ScenarioInput[K],
  ) {
    dispatch(
      updateDraft({
        inputs: { ...draft.inputs, [key]: value },
      }),
    );
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    try {
      if (id) {
        await updateScenario({ id, changes: draft }).unwrap();
        navigate(`/scenarios/${id}`);
      } else {
        const response = await createScenario(draft).unwrap();
        dispatch(resetDraft());
        navigate(`/scenarios/${response.scenario.id}`);
      }
    } catch (reason) {
      setError(errorMessage(reason));
    }
  }

  if (editing && existing.isLoading) {
    return <div className="panel panel-loading">Đang tải kịch bản…</div>;
  }
  if (editing && existing.isError) {
    return <Notice tone="error">{errorMessage(existing.error)}</Notice>;
  }

  return (
    <>
      <PageHeading
        eyebrow={editing ? "CHỈNH SỬA" : "THIẾT LẬP ĐẦU VÀO"}
        title={editing ? "Cập nhật kịch bản" : "Tạo kịch bản"}
        description="Các giá trị đầu vào được kiểm tra lại bởi lõi mô phỏng trước khi lưu."
        action={<Link className="button button-outline" to={editing && id ? `/scenarios/${id}` : "/scenarios"}>Hủy</Link>}
      />
      {error && <Notice tone="error">{error}</Notice>}
      <form className="scenario-editor" onSubmit={(event) => void submit(event)}>
        <div className="editor-main panel">
          <section className="form-section">
            <div className="form-section-heading">
              <span className="step-badge">01</span>
              <div><h2>Thông tin kịch bản</h2><p>Đặt tên để dễ tìm và so sánh sau này.</p></div>
            </div>
            <div className="form-grid">
              <label className="field field-span">
                <span>Tên kịch bản</span>
                <input
                  value={draft.name}
                  onChange={(event) => dispatch(updateDraft({ name: event.target.value }))}
                  minLength={2}
                  maxLength={120}
                  required
                />
              </label>
              <label className="field field-span">
                <span>Mô tả <small>(không bắt buộc)</small></span>
                <textarea
                  rows={3}
                  value={draft.description}
                  maxLength={1000}
                  onChange={(event) => dispatch(updateDraft({ description: event.target.value }))}
                />
              </label>
            </div>
          </section>

          <section className="form-section">
            <div className="form-section-heading">
              <span className="step-badge">02</span>
              <div><h2>Giao thông · CTM</h2><p>Mô hình vĩ mô theo bước thời gian 5 giây.</p></div>
            </div>
            <div className="form-grid">
              <NumericField label="Seed tái lập" value={draft.inputs.seed} min={0} max={2147483647} onChange={(value) => updateInput("seed", value)} />
              <NumericField label="Thời lượng" value={draft.inputs.duration_minutes} min={5} max={120} step={5} suffix="phút" onChange={(value) => updateInput("duration_minutes", value)} />
              <NumericField label="Nhu cầu giao thông" value={draft.inputs.demand_pcu_per_hour} min={0} max={5000} step={100} suffix="PCU/giờ" onChange={(value) => updateInput("demand_pcu_per_hour", value)} />
              <NumericField label="Giảm nhu cầu can thiệp" value={draft.inputs.demand_reduction_percent} min={0} max={30} suffix="%" onChange={(value) => updateInput("demand_reduction_percent", value)} />
              <label className="field field-span">
                <span>Đóng cạnh đường</span>
                <select
                  value={draft.inputs.closed_link_id ?? ""}
                  onChange={(event) => updateInput("closed_link_id", event.target.value || null)}
                >
                  <option value="">Không đóng cạnh</option>
                  {(network.data?.links ?? []).map((link) => (
                    <option key={link.id} value={link.id}>{link.name} · {link.id}</option>
                  ))}
                </select>
              </label>
            </div>
          </section>

          <section className="form-section">
            <div className="form-section-heading">
              <span className="step-badge">03</span>
              <div><h2>Mưa & thủy văn · Flood-lite</h2><p>SCS-CN và cân bằng thể tích trên lưu vực 3 ô tổng hợp.</p></div>
            </div>
            <div className="form-grid">
              <NumericField label="Cường độ mưa" value={draft.inputs.rainfall_intensity_mm_per_hour} min={0} max={500} step={10} suffix="mm/giờ" onChange={(value) => updateInput("rainfall_intensity_mm_per_hour", value)} />
              <NumericField label="Curve Number" value={draft.inputs.curve_number} min={30} max={100} onChange={(value) => updateInput("curve_number", value)} />
              <label className="field field-span">
                <span>Phân bố mưa</span>
                <select
                  value={draft.inputs.rainfall_profile}
                  onChange={(event) => {
                    const profile = event.target.value as ScenarioInput["rainfall_profile"];
                    dispatch(
                      updateDraft({
                        inputs: {
                          ...draft.inputs,
                          rainfall_profile: profile,
                          idf_parameters:
                            profile === "idf_alternating_block"
                              ? draft.inputs.idf_parameters ?? {
                                  a: 1500,
                                  b: 15,
                                  c: 0.75,
                                  block_minutes: 10,
                                }
                              : null,
                          rainfall_series:
                            profile === "custom_series"
                              ? draft.inputs.rainfall_series ?? null
                              : null,
                          rainfall_ingest_id:
                            profile === "custom_series"
                              ? draft.inputs.rainfall_ingest_id ?? null
                              : null,
                        },
                      }),
                    );
                  }}
                >
                  <option value="uniform">Mưa đều (mặc định)</option>
                  <option value="idf_alternating_block">IDF · khối xen kẽ</option>
                  <option value="custom_series">custom_series · chuỗi phút tự nhập</option>
                </select>
              </label>
              {draft.inputs.rainfall_profile === "custom_series" && (
                <label className="field field-span">
                  <span>Ingest ID (16 ký tự hex)</span>
                  <input
                    type="text"
                    maxLength={16}
                    placeholder="vd: 8703552b4733753e — từ POST /internal/v1/ingest"
                    value={draft.inputs.rainfall_ingest_id ?? ""}
                    onChange={(event) =>
                      updateInput(
                        "rainfall_ingest_id",
                        event.target.value === "" ? null : event.target.value,
                      )
                    }
                  />
                  <small className="field-hint">
                    Series mưa theo phút đã ingest (kind=precipitation_series). Dữ liệu unverified_local — chưa hiệu chuẩn.
                  </small>
                </label>
              )}
              {draft.inputs.rainfall_profile === "idf_alternating_block" && (
                <div className="idf-fields">
                  <Notice tone="warning">
                    Tham số IDF hiện là giá trị khởi điểm chưa xác minh cho Hà Nội; chỉ dùng để thử nghiệm mô hình tổng hợp.
                  </Notice>
                  <NumericField label="IDF a" value={draft.inputs.idf_parameters?.a ?? 1500} min={0.000001} max={1000000} step={10} onChange={(value) => updateInput("idf_parameters", { ...(draft.inputs.idf_parameters ?? { a: 1500, b: 15, c: 0.75, block_minutes: 10 }), a: value })} />
                  <NumericField label="IDF b" value={draft.inputs.idf_parameters?.b ?? 15} min={0} max={1000000} step={1} onChange={(value) => updateInput("idf_parameters", { ...(draft.inputs.idf_parameters ?? { a: 1500, b: 15, c: 0.75, block_minutes: 10 }), b: value })} />
                  <NumericField label="IDF c" value={draft.inputs.idf_parameters?.c ?? 0.75} min={0.000001} max={1000000} step={0.05} onChange={(value) => updateInput("idf_parameters", { ...(draft.inputs.idf_parameters ?? { a: 1500, b: 15, c: 0.75, block_minutes: 10 }), c: value })} />
                  <NumericField label="Độ dài block" value={draft.inputs.idf_parameters?.block_minutes ?? 10} min={1} max={draft.inputs.duration_minutes} step={1} suffix="phút" onChange={(value) => updateInput("idf_parameters", { ...(draft.inputs.idf_parameters ?? { a: 1500, b: 15, c: 0.75, block_minutes: 10 }), block_minutes: value })} />
                </div>
              )}
            </div>
          </section>

          <section className="form-section">
            <div className="form-section-heading">
              <span className="step-badge">04</span>
              <div><h2>Mô hình vi mô & ghép nối</h2><p>Đoạn vi mô dùng IDM/MOBIL cho xe CAR, mặc định tắt.</p></div>
            </div>
            <label className="field">
              <span>Đoạn tuyến chạy IDM/MOBIL</span>
              <select
                value={draft.inputs.micro_link_id ?? ""}
                onChange={(event) => updateInput("micro_link_id", event.target.value || null)}
              >
                <option value="">Tắt, toàn tuyến dùng CTM</option>
                <option value="edge-02">edge-02 · đoạn giữa tuyến</option>
                <option value="edge-03">edge-03 · đoạn giữa tuyến</option>
              </select>
              <small className="field-hint">Ghép flux gửi/nhận theo PCU; tham số IDM hiện là giả định và cần hiệu chuẩn.</small>
            </label>
            <div className="toggle-list">
              <label className="toggle-row">
                <input
                  type="checkbox"
                  checked={draft.inputs.couple_flood_to_traffic}
                  onChange={(event) => updateInput("couple_flood_to_traffic", event.target.checked)}
                />
                <span><strong>Ghép ngập → giao thông</strong><small>Ngưỡng tác động là placeholder chưa hiệu chuẩn.</small></span>
              </label>
              {draft.inputs.couple_flood_to_traffic && (
                <label className="field field-inline">
                  <span>Cách lấy độ sâu cạnh</span>
                  <select
                    value={draft.inputs.edge_depth_mode}
                    onChange={(event) => updateInput("edge_depth_mode", event.target.value as ScenarioInput["edge_depth_mode"])}
                  >
                    <option value="max">Độ sâu lớn nhất</option>
                    <option value="length_weighted">Trọng số theo chiều dài</option>
                  </select>
                </label>
              )}
              <label className="toggle-row">
                <input
                  type="checkbox"
                  checked={draft.inputs.enable_pumps}
                  onChange={(event) => updateInput("enable_pumps", event.target.checked)}
                />
                <span><strong>Bật mô hình bơm</strong><small>Điều khiển bơm demo, chưa đại diện cho hạ tầng thật.</small></span>
              </label>
            </div>
          </section>
          <div className="form-actions">
            <Link className="button button-outline" to={editing && id ? `/scenarios/${id}` : "/scenarios"}>Hủy</Link>
            <button className="button button-primary" disabled={pending}>
              {pending ? "Đang lưu…" : editing ? "Lưu thay đổi" : "Lưu kịch bản"}
            </button>
          </div>
        </div>

        <aside className="editor-aside">
          <div className="panel">
            <div className="eyebrow">KIỂM TRA ĐẦU VÀO</div>
            <h3>Miền giá trị</h3>
            <ul className="check-list">
              <li>Thời lượng 5–120 phút</li>
              <li>Nhu cầu 0–5.000 PCU/h</li>
              <li>Can thiệp tối đa 30%</li>
              <li>Mưa tối đa 500 mm/h</li>
              <li>Curve Number 30–100</li>
            </ul>
          </div>
          <Notice tone="warning">
            Các tham số và dữ liệu mạng hiện là giả lập tổng hợp, chưa hiệu chuẩn theo nguồn thực địa.
          </Notice>
          {network.isError && <Notice tone="error">Không tải được danh sách cạnh: {errorMessage(network.error)}</Notice>}
        </aside>
      </form>
    </>
  );
}
