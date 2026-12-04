# Express API và dữ liệu

API local có prefix `/api/v1`; JSON lỗi dùng `application/problem+json` với `status`, `detail`, `code`. Body JSON tối đa 64 KiB. Các yêu cầu `POST`, `PATCH`, `PUT`, `DELETE` phải có `Origin` hoặc `Referer` thuộc `ALLOWED_ORIGINS`.

## Xác thực và vai trò

- Đăng ký tạo vai trò `analyst`; `role` gửi từ client bị từ chối.
- Đăng nhập tạo cookie `hcos_session` HttpOnly, SameSite=Strict; MongoDB chỉ lưu SHA-256 của token và tự hết hạn phiên bằng TTL index.
- `viewer`: đọc dữ liệu được phép; `analyst`: tạo/sửa/xóa kịch bản và chạy/replay mô phỏng; `admin`: quyền analyst cùng quản lý người dùng/toàn bộ dữ liệu.
- Admin đầu tiên được tạo qua `npm run db:seed-admin` với `ADMIN_EMAIL` và `ADMIN_PASSWORD` truyền bằng biến môi trường.
- Không có Redis trong cấu hình local hiện tại; MongoDB lưu phiên. Không có Docker.

## Điểm cuối

| Method | Path | Quyền | Thành công | Mã lỗi quan trọng |
|---|---|---|---:|---|
| GET | `/health` | Công khai | 200 | 503 khi MongoDB hoặc simulator chưa sẵn sàng |
| POST | `/auth/register` | Công khai | 201 | 403, 409, 422, 429 |
| POST | `/auth/login` | Công khai | 200 | 401, 403, 422, 429 |
| GET | `/auth/me` | Đã đăng nhập | 200 | 401 |
| POST | `/auth/logout` | Đã đăng nhập | 204 | 401, 403 |
| GET | `/network`, `/basin`, `/contracts` | Đã đăng nhập | 200 | 401, 503 |
| GET | `/scenarios` | Đã đăng nhập | 200 | 401 |
| POST | `/scenarios` | analyst/admin | 201 | 401, 403, 422, 503 |
| GET | `/scenarios/:id` | Chủ sở hữu/admin | 200 | 400, 401, 404 |
| PATCH | `/scenarios/:id` | analyst/admin, chủ sở hữu hoặc admin | 200 | 400, 401, 403, 404, 422 |
| DELETE | `/scenarios/:id` | analyst/admin, chủ sở hữu hoặc admin | 204 | 400, 401, 403, 404, 409 |
| POST | `/simulations/validate` | analyst/admin | 200 | 401, 403, 422, 503 |
| POST | `/simulations` | analyst/admin | 201 | 401, 403, 404, 422, 429, 503 |
| GET | `/simulations?limit=20` | Đã đăng nhập | 200 | 400, 401 |
| GET | `/simulations/:id` | Chủ sở hữu/admin | 200 | 400, 401, 404 |
| GET | `/simulations/compare?base=:id&alt=:id` | Chủ sở hữu/admin | 200 | 400, 401, 404 |
| POST | `/simulations/:id/replay` | analyst/admin, chủ sở hữu hoặc admin | 200 | 400, 401, 403, 404, 429, 503 |
| GET | `/admin/users`, `/admin/audit` | admin | 200 | 401, 403 |
| PATCH | `/admin/users/:id/role` | admin | 200 | 400, 401, 403, 409, 422 |

`POST /scenarios` nhận `{ "name", "description", "inputs" }`. `POST /simulations` nhận `{ "scenarioId" }`; kết quả chạy được lưu thành resource và trả `Location`. Dùng `PATCH` để cập nhật một phần và `DELETE` để xóa; kịch bản có lượt chạy bị từ chối xóa bằng 409.

## MongoDB collections và quan hệ

```text
User 1 ── * AuthSession
User 1 ── * Scenario
User 1 ── * SimulationRun
Scenario 1 ── * SimulationRun
User 1 ── * AuditEvent (actor)
```

Schema bật `strict`; lọc Mongoose bật `sanitizeFilter`. Mọi truy vấn chủ sở hữu được giới hạn ở service/controller, không dựa vào ObjectId như một biện pháp phân quyền. Test API tạo database ngẫu nhiên có hậu tố `_test`, kiểm tra `populate` cho quan hệ lượt chạy → user/kịch bản, sau đó chỉ xóa database test riêng đó.

## Biên lõi mô phỏng

Python vẫn là nguồn thực thi CTM, SCS-CN, Flood-lite, IDF, bơm, replay và ghép IMP. Chạy stack bằng `npm run dev` sẽ tạo token ngẫu nhiên theo tiến trình, truyền cho API/Python và bật `HCOS_SIMULATOR_ONLY`; các route nội bộ chỉ bind trên loopback. Không đưa token nội bộ ra `VITE_*` hoặc trình duyệt. Nếu simulator lỗi, API trả 503/422 tường minh, không tạo kết quả giả.

Các màn hình có thể lưu/chạy kịch bản với bộ đầu vào hiện có: nhu cầu, seed, thời lượng, cạnh đóng, giảm nhu cầu, mưa đều/IDF khối xen kẽ, Curve Number, bật bơm và tùy chọn ghép ngập–giao thông. Mọi dữ liệu/giá trị vẫn là tổng hợp hoặc placeholder chưa hiệu chuẩn như đã nêu trong tài liệu mô hình.
