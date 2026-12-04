# STATUS — Trạng thái dự án

- Cập nhật lần cuối: 2026-12-04
- Phạm vi hiện tại: local full-stack prototype Hanoi City OS; dùng MongoDB local và dữ liệu mô phỏng tổng hợp.
- Quyết định công nghệ mới: `DEC-003` trong `DECISIONS.md`; thay stack Python/SQLite làm ứng dụng chính bằng Express/Vite, giữ Python làm simulator nội bộ.

## Đã triển khai

- Workspace npm với Express 5/TypeScript API, Vite/React/TypeScript SPA, React Router, AuthContext và Redux Toolkit/RTK Query; không sử dụng Docker.
- MongoDB/Mongoose models: `User`, `AuthSession`, `Scenario`, `SimulationRun`, `AuditEvent`; các quan hệ dùng ObjectId references và được kiểm qua integration test.
- Đăng ký/đăng nhập/đăng xuất với cookie HttpOnly, phiên opaque lưu hash + TTL trong MongoDB, CSRF same-origin, rate limit, RFC 9457 error handler và RBAC `viewer`/`analyst`/`admin`.
- Các màn hình: đăng nhập, đăng ký, dashboard, network/basin, scenarios, tạo/sửa/chi tiết kịch bản, lịch sử/chi tiết lượt chạy và admin users/audit; shell có bố cục responsive.
- Express kết nối simulator Python qua loopback/token nội bộ; Python vẫn thực thi CTM, SCS-CN, Flood-lite, IDF alternating-block, bơm/hysteresis, IMP coupling, replay và đối chiếu kết quả.
- `docs/API.md` mô tả REST API, trạng thái, phân quyền và quan hệ collection. Hướng dẫn chạy tại `HANDOFF.md`.

## Giới hạn và việc chưa hoàn tất

- **Không tuyên bố hoàn tất P0–P13, City OS MVP, production hardening, hoặc xác minh dữ liệu thật.** Prototype chạy bằng mạng/lưu vực tổng hợp; các tham số đánh dấu U/placeholder trong `MATH_AND_PHYSICS.md` và `02_MATH_AND_PHYSICS.md` vẫn cần hiệu chuẩn/xác minh trước khi dùng cho vận hành.
- Redis chưa tích hợp: Redis không chạy trong môi trường; phiên đăng nhập được lưu trong MongoDB với TTL. Docker bị loại khỏi giải pháp theo yêu cầu.
- Chưa có triển khai production, TLS/reverse proxy, schema migration/backup policy, email verification/password reset, WebSocket, nhiều dịch vụ City OS hay dữ liệu giao thông/thủy văn Hà Nội đã xác minh.
- Model viewer OBJ/STL có trong prototype web cũ chưa được chuyển thành màn hình của SPA mới. UI hiện tại tập trung vào kịch bản/mô phỏng API.
- Phiên bản Python/SQLite cũ vẫn tồn tại để bảo toàn kiểm thử và khả năng chạy độc lập; `npm run dev` khởi động Python ở simulator-only, không phục vụ API prototype cũ.

## Bằng chứng kiểm tra

Chạy tại repository root:

```powershell
npm run build
npm test
cd backend/python
python -m unittest tests.test_auth_database tests.test_simulator tests.test_hydrology tests.test_impact tests.test_server tests.test_source_inventory tests.test_internal_simulator -v
```

- `npm run build`: pass cho API và SPA; `npm test`: 1 integration suite pass trên MongoDB.
- Python suite: 59 tests pass, gồm auth prototype, CTM, SCS-CN/Flood-lite, IMP, legacy HTTP, source inventory và simulator internal API.
- Smoke test local: `/api/v1/health` trả `database=connected`, `simulator=ok`; đăng ký/đăng nhập, lưu kịch bản, chạy mô phỏng Python, hiển thị kết quả và replay hash khớp.
- Browser responsive check tại 360, 768, 1280 px: không tràn ngang; deep link chi tiết lượt chạy được xác nhận sau khi sửa trạng thái khôi phục AuthContext.

Test API dùng database MongoDB ngẫu nhiên có hậu tố `_test`; không xóa database ứng dụng local.
