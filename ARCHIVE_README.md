# Archive — snapshot `backend/python/` (phiên Claude 06–22/12/2026)

> Nhánh lưu trữ, **không merge**. Bố cục cũ (`backend/python/`) của gói `simulation-main-math-physics-implemented.zip`
> cộng phần bổ sung của phiên làm việc. Dòng phát triển hiện hành là `feat/hanoi-live-city` (thư mục `simulation-core/`).

## Đã thêm so với zip (đều có test)

| File | Nội dung | Ghi chú |
|---|---|---|
| `stepgate.py` | MOD-VAL §13: INV-01…14, EWMA trôi, thang degrade, `run_gated` (R1/R2/E-SIM-003/004) | trùng chức năng với `invariant_gate.py` + `coupling.py` của `simulation-core/` |
| `gated_ctm.py` | CTM thật (`simulator._simulate_ctm`) chạy dưới cổng, quét độc lập INV-01/02/04/06/07/09 | **phần chưa có** ở `simulation-core/` → port thành `gated_network_ctm.py` |
| `junction_control.py` | §3.4.2–3.4.3: γ trung bình/tường minh, PTT, so sánh tín hiệu | trùng với `node_model.py` |
| `tests/test_stepgate.py` | 62 test (ma trận lỗi F1–F6, EWMA golden j=14, thang R1/R2, CTM thật, node-model) | |
| `simulator.py`, `analysis.py` (sửa) | `_build_cells`, `collect_flows`, `sending_gate_schedule`; module phân tích `step_gate`, `junction_control` | file thuộc `CODE_SHA256` ở repo mới ⇒ **không** đưa sang (đổi `run_id`) |

Kiểm chứng tại thời điểm lưu: `python3 -m unittest discover -s tests` trong `backend/python/` → 295 test OK
(233 gốc + 62 mới; cần `numpy scipy sympy`). Mọi tham số nhãn U/synthetic, không phải dữ liệu hay hiệu chuẩn thật.
