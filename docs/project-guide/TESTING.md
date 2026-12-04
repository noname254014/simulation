# TESTING — Chiến lược kiểm thử (hiện trạng thực tế)

## 1. Mục tiêu

Kiểm tra các yêu cầu đã xác nhận, giảm lỗi hồi quy, tạo bằng chứng trình bày trong báo cáo. Không ghi "pass" khi lệnh chưa chạy.

## 2. Loại kiểm thử hiện có

- **Unit/integration Python** (`backend/python/tests/`): engine CTM, hydrology, impact, server, internal API, source inventory, analysis endpoint, và các module toán–lý theo batch (nhiều test khớp golden values của đặc tả).
- **Integration Node** (`backend/api/test/api.integration.test.ts`): auth, RBAC, ownership, scenario/run/replay/compare trên MongoDB thật.
- **Build/typecheck**: `npm run build`, `npm run typecheck`.
- **Smoke test thủ công**: `npm run dev` + `curl /api/v1/health`, WS end-to-end.
- **Chưa có**: E2E browser test tự động, coverage report, CI pipeline.

## 3. Lệnh kiểm thử thật

Chạy tại repository root (Windows PowerShell):

| Mục đích | Lệnh | Trạng thái gần nhất |
|---|---|---|
| Install | `npm install` | pass |
| Build | `npm run build` | pass |
| Typecheck | `npm run typecheck` | pass |
| API integration test | `npm test` | pass (cần MongoDB; DB `*_test` ngẫu nhiên) |
| Python full suite | `cd backend/python; python -m unittest discover -s tests -p "test_*.py"` | pass — 318 tests |
| Python suite cốt lõi (nhanh) | `python -m unittest tests.test_auth_database tests.test_simulator tests.test_hydrology tests.test_impact tests.test_server tests.test_source_inventory tests.test_internal_simulator -v` | pass |
| Dev smoke | `npm run dev` rồi `curl http://127.0.0.1:4000/api/v1/health` | pass (`database=connected, simulator=ok`) |
| WS smoke | đăng ký → `ws://127.0.0.1:4000/ws` → chạy simulation | pass (nhận `run.started/completed`) |
| Lint | — (chưa cấu hình ESLint) | chưa có |

## 4. Môi trường kiểm thử

- OS: Windows 11; Node 24+; Python 3.14; MongoDB local.
- `npm test` cần MongoDB reachable theo `MONGODB_URI`; tự tạo/xóa DB `*_test` ngẫu nhiên.
- Python suite chạy độc lập, không cần MongoDB cho phần lớn test; `test_auth_database` cần MongoDB.

## 5. Quy tắc báo cáo

Ghi OS, runtime/version, lệnh đầy đủ, thời điểm, pass/fail/skip, lỗi còn lại. Không ghi pass khi chưa chạy. Không đưa secrets vào log. Khi sửa công thức/đơn vị phải đọc `MATH_AND_PHYSICS.md` + `02_MATH_AND_PHYSICS.md` trước.
