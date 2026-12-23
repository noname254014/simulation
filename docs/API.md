# Express API và dữ liệu

API local có prefix `/api/v1`; JSON lỗi dùng `application/problem+json` với `status`, `detail`, `code`. Body JSON tối đa 64 KiB. Các yêu cầu `POST`, `PATCH`, `PUT`, `DELETE` phải có `Origin` hoặc `Referer` thuộc `ALLOWED_ORIGINS`.

## Xác thực và vai trò

- Đăng ký tạo vai trò `viewer`; `role` gửi từ client bị từ chối. Admin cấp `analyst` qua `PATCH /admin/users/:id/role`.
- Hạn mức chạy mô phỏng/replay và `/analysis` (10/phút mỗi loại) tính theo người dùng; đăng ký/đăng nhập tính theo IP.
- Đăng nhập tạo cookie `hcos_session` HttpOnly, SameSite=Strict; MongoDB chỉ lưu SHA-256 của token và tự hết hạn phiên bằng TTL index.
- `viewer`: đọc dữ liệu được phép; `analyst`: tạo/sửa/xóa kịch bản và chạy/replay mô phỏng; `admin`: quyền analyst cùng quản lý người dùng/toàn bộ dữ liệu.
- Không có tài khoản mặc định. Admin được tạo khi API khởi động, hoặc qua `npm run db:seed-admin`, và chỉ khi có đủ biến môi trường `ADMIN_EMAIL`, `ADMIN_PASSWORD`.
- Phiên vẫn lưu trong MongoDB (TTL index). Redis là **tùy chọn**: đặt `REDIS_URL` để bật pub/sub đồng bộ sự kiện WebSocket giữa nhiều instance API và báo `redis:"ok"` trong `/health`; không đặt thì API chạy hoàn toàn trên MongoDB.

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
| POST | `/analysis` | analyst/admin | 200 | 401, 403, 422, 429, 503 |
| GET | `/admin/users`, `/admin/audit` | admin | 200 | 401, 403 |
| PATCH | `/admin/users/:id/role` | admin | 200 | 400, 401, 403, 409, 422 |

## WebSocket `/ws`

Endpoint realtime ngoài prefix REST, dùng chung HTTP server của API. Client kết nối `ws://<host>:4000/ws` kèm cookie `hcos_session` (trình duyệt tự gửi cookie same-origin). Sau khi xác thực server gửi `{"type":"connection.ready"}` rồi gửi sự kiện vòng đời lượt chạy cho đúng người khởi chạy và cho admin:

| type | Ý nghĩa |
|---|---|
| `simulation.run.started` | Run bắt đầu (trường `detail:"replay"` khi là replay) |
| `simulation.run.completed` | Run hoàn tất, có `runId` |
| `simulation.run.failed` | Run lỗi, `detail` chứa thông báo lỗi |

Khi `REDIS_URL` được cấu hình, các sự kiện được publish qua channel `hcos:run-events` để nhiều instance API nhận cùng sự kiện; mỗi event có `origin` (instance id) để tránh echo.

`POST /scenarios` nhận `{ "name", "description", "inputs" }`. `POST /simulations` nhận `{ "scenarioId" }`; kết quả chạy được lưu thành resource và trả `Location`. Dùng `PATCH` để cập nhật một phần và `DELETE` để xóa; kịch bản có lượt chạy bị từ chối xóa bằng 409.

## Phân tích `/analysis`

`POST /api/v1/analysis` (analyst/admin, rate-limit 10/phút) chạy một kịch bản rồi áp các module toán-lý mở rộng. Body:

```json
{
  "inputs": { "...các trường ScenarioRequest như /scenarios..." },
  "modules": ["invariants", "demand", "assignment", "signals", "flood2d", "resilience", "monte_carlo", "metrics", "nsga2", "mms", "stackelberg", "sir", "coupled_demand", "multirate", "equilibrium", "chemistry", "assimilation", "shallowwater", "power_dispatch", "max_pressure", "viability2d", "shield", "multirate_coupled", "shallowwater2d", "identifiability", "flood_assimilation", "safecontrol", "airquality", "pump_lp", "si", "rgcn", "sectorpack", "invariant_extras"],
  "params": { "monte_carlo": {"n_runs": 4}, "metrics": {"observed": [...], "simulated": [...]} }
}
```

Engine Python expose cùng chức năng ở `POST /internal/v1/analysis` (token `X-HCOS-Simulator-Token`). Kết quả **không lưu** vào MongoDB — chỉ trả về trực tiếp: `{ run_id, scenario, modules_run, module_errors, baseline_metrics, analyses, validity }`. Mỗi module lỗi được ghi trong `module_errors` mà không làm hỏng các module khác. Tất cả đầu ra mang nhãn synthetic/unverified. Engine Python standalone cũng phục vụ `POST /api/v1/analysis` (yêu cầu đăng nhập). SPA có trang **Phân tích** (`/analysis`) gọi endpoint này.

Module `shallowwater2d` (§7.5, benchmark T2): `params.shallowwater2d` hỗ trợ `nx`, `ny`, `dx`, `dy`, `h_left`, `h_right`, `split_x`, `t_end`, `cfl`, `sample_every`. Kết quả có `grid` (kích thước, cell spacing, `row-major-yx`), `time.actual_end_s`/CFL thực tế, `final_depths_m` và `snapshots[].depths_m` để client dựng depth-grid theo từng thời điểm. Đây là benchmark dam-break Saint-Venant 2-D flat-bed, biên kín; chưa phải flood model đô thị và chưa được nối thành layer trong `/globe3d`.

Module `coupled_demand` (§6.5, rút gọn): tính logit mode-shift metro→đường từ `params.coupled_demand` (`pax_demand_per_hour`, `base_costs`, `disrupted_costs`, `theta`, `occupancy`, `pce_per_vehicle`), cộng PCU/h vào `demand_pcu_per_hour` rồi **chạy lại toàn bộ `run_scenario`** — trả `baseline_metrics`, `coupled_metrics` và delta. Đây là module đầu tiên nối metro vào pipeline run thật.

## Asset tĩnh

`GET /api/v1/assets/hanoi-terrain.stl` vẫn được giữ như endpoint asset tùy chọn (stream qua `sendFile`, cache 1 giờ); file không commit vào Git vì quyền phân phối chưa xác nhận. Viewer `/globe3d` hiện không gọi endpoint này: Three.js dựng cảnh procedural, mạng CTM theo cell và mặt nước theo từng ô Flood-lite từ dữ liệu run. Client khác gọi endpoint vẫn nhận 404 nếu asset không được cài.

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

Kết quả traffic hiện chứa `series[].cell_states[]` ở từng snapshot phút: ID cell/link/index, vị trí và chiều dài cell, PCU, mật độ, tốc độ, capacity/speed factors, storage và occupancy. API bridge kiểm tra kiểu, miền và đối soát tổng PCU cell với `vehicles_in_network` trước khi lưu run. Các run cũ không có trường này vẫn có thể được mở nhưng không thể tái dựng lớp CTM cell chi tiết. Flood-lite giữ `depths_m[]` theo thứ tự cell lưu vực.

Các màn hình có thể lưu/chạy kịch bản với bộ đầu vào hiện có: nhu cầu, seed, thời lượng, cạnh đóng, giảm nhu cầu, mưa đều/IDF khối xen kẽ, Curve Number, bật bơm và tùy chọn ghép ngập–giao thông. Mọi dữ liệu/giá trị vẫn là tổng hợp hoặc placeholder chưa hiệu chuẩn như đã nêu trong tài liệu mô hình.
