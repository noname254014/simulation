# Express API và dữ liệu

API local có prefix `/api/v1`; JSON lỗi dùng `application/problem+json` với `status`, `detail`, `code`. Body JSON tối đa 64 KiB. Các yêu cầu `POST`, `PATCH`, `PUT`, `DELETE` phải có `Origin` hoặc `Referer` thuộc `ALLOWED_ORIGINS`.

## Xác thực và vai trò

- Đăng ký tạo vai trò `analyst`; `role` gửi từ client bị từ chối.
- Đăng nhập tạo cookie `hcos_session` HttpOnly, SameSite=Strict; MongoDB chỉ lưu SHA-256 của token và tự hết hạn phiên bằng TTL index.
- `viewer`: đọc dữ liệu được phép; `analyst`: tạo/sửa/xóa kịch bản và chạy/replay mô phỏng; `admin`: quyền analyst cùng quản lý người dùng/toàn bộ dữ liệu.
- Admin đầu tiên được tạo qua `npm run db:seed-admin` với `ADMIN_EMAIL` và `ADMIN_PASSWORD` truyền bằng biến môi trường.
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

Mọi response `/api/v1` đi qua pipeline middleware (batch-21): `requestContext` gắn `X-Request-Id` (echo lại + access log JSON, tắt bằng `HCOS_HTTP_LOG=0`), `apiNoStore` (`Cache-Control: no-store` trừ `/assets/`), `corsAllowlist` (exact-origin + credentials), `sameOrigin` CSRF, `requireJsonBody` (body phải `application/json`, sai → 415), rate limit problem+json (auth 10/15 phút, simulation run 10/phút, global 300/phút). WebSocket `/ws` kiểm origin khi upgrade, heartbeat 30 s, `maxPayload` 4 KB và **chỉ gửi run event cho owner của run hoặc admin**. `POST /auth/logout` idempotent (không cần session hợp lệ, luôn clear cookie). `GET /admin/audit` nhận `?limit=` (1–200, mặc định 50) và `?action=` (regex `[a-z0-9._-]{1,80}`), trả `{events, count, limit}` với actor đã populate.

`GET /api/v1/network` trả thêm trường `viewer_map` (từ `backend/python/data/viewer_map.json`): layout georeferenced synthetic cho viewer 3-D (CesiumJS) — `anchor {lat,lon}`, `nodes`/`links[].polyline_m`/`cells` với `x_m,y_m` (mét địa phương, gốc = anchor) và `lat/lon` suy ra equirectangular, `vertical_exaggeration`. Hình học mạng **không phải** dữ liệu OSM/DEM thật (nhãn U). Snapshot `series[]` của run traffic giờ gồm `link_speeds_kmh` (tốc độ TB/phút theo link) và `link_cells_counts` (PCU theo từng cell CTM dọc link, thứ tự cell theo chiều chạy). `viewer_map.links[]` có `from_node`/`to_node` để viewer truy vết chuỗi chuyển node của xe. `baseline`/`alternative` của run có thêm `link_series`: mảng frame theo phút, mỗi frame `links[]` gồm telemetry từng link — `id`, `closed`, `density_pcu_per_km_per_lane`, `congestion_ratio` ∈[0,1], `congested_length_m`, `average_speed_kmh`, `flow_pcu_per_hour`, `capacity_factor`, `speed_factor` (0 khi link đóng).
Khi chạy focus zone, `link_cells_counts[micro_link_id]` là một phần tử occupancy tổng hợp của vùng vi mô (xe CAR + buffer PCU), không phải phân bố theo các ô CTM; `link_series.links[]` của cạnh đó có `model:"IDM-MOBIL"`.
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

Endpoint realtime ngoài prefix REST, dùng chung HTTP server của API. Client kết nối `ws://<host>:4000/ws` kèm cookie `hcos_session` (trình duyệt tự gửi cookie same-origin). Sau khi xác thực server gửi `{"type":"connection.ready"}` rồi broadcast các sự kiện vòng đời lượt chạy tới mọi client đã đăng nhập:

| type | Ý nghĩa |
|---|---|
| `simulation.run.started` | Run bắt đầu (trường `detail:"replay"` khi là replay) |
| `simulation.run.completed` | Run hoàn tất, có `runId` |
| `simulation.run.failed` | Run lỗi, `detail` chứa thông báo lỗi |

Khi `REDIS_URL` được cấu hình, các sự kiện được publish qua channel `hcos:run-events` để nhiều instance API nhận cùng sự kiện; mỗi event có `origin` (instance id) để tránh echo.

`POST /scenarios` nhận `{ "name", "description", "inputs" }`. Scenario input tùy chọn node_controls theo junction nhận stop với stop_factor, signal/average với green_ratio_by_link hoặc signal/explicit với cycle_seconds, offset_seconds và green_windows_by_link (các khoảng [đầu,cuối] giây, tối đa 64 khoảng/cạnh vào). Tỉ lệ xanh explicit được tích phân trên bước 5 s. Hợp đồng giới hạn ở ba junction một approach của mạng demo và từ chối điều khiển tại hai đầu link vi mô. Scenario inputs hỗ trợ `micro_link_id: null | "edge-02" | "edge-03"` để thay một cạnh giữa tuyến bằng mô hình CAR-only IDM/MOBIL; mặc định `null` giữ nguyên CTM. Cầu nối giới hạn luồng tại mỗi biên bởi cung/nhận CTM và `min(capacity_CTM, capacity_IDM)`, tích lũy phần PCU phân số ở cửa vào, và ghi `micro_coupling` cùng sai lệch năng lực và sai số bảo toàn trong kết quả. Kết quả CTM còn ghi `invariants.inv_02_dynamic_fd_adjusted_cell_steps`; nếu FD phải giới hạn phòng thủ thì `invariants.warning_codes` chứa `E-SIM-012`. Cặp hệ số ngoài miền hoặc `capacity_factor > speed_factor` bị từ chối với `E-SIM-012`. Đây là tham số synthetic chưa hiệu chuẩn; không đại diện mọi loại xe hoặc một luồng giao thông thực. Khi gọi `/analysis`, không kết hợp `micro_link_id` với module `multirate_coupled`: module này chưa mang trạng thái xe vi mô qua checkpoint slow-step nên server từ chối tổ hợp đó thay vì chạy lệch kịch bản. `POST /simulations` nhận `{ "scenarioId" }`; kết quả chạy được lưu thành resource và trả `Location`. Dùng `PATCH` để cập nhật một phần và `DELETE` để xóa; kịch bản có lượt chạy bị từ chối xóa bằng 409.

## Phân tích `/analysis`

`POST /api/v1/analysis` (analyst/admin, rate-limit 10/phút) chạy một kịch bản rồi áp các module toán-lý mở rộng. Body:

```json
{
  "inputs": { "...các trường ScenarioRequest như /scenarios..." },
  "modules": ["invariants", "demand", "assignment", "signals", "flood2d", "resilience", "monte_carlo", "metrics", "nsga2", "mms", "stackelberg", "sir", "coupled_demand", "metro", "microscopic", "micro_macro", "multirate", "equilibrium", "chemistry", "assimilation", "shallowwater", "power_dispatch", "liion_battery", "max_pressure", "viability2d", "shield", "multirate_coupled", "shallowwater2d", "identifiability", "flood_assimilation", "safecontrol", "airquality", "pump_lp", "si", "rgcn", "sectorpack", "invariant_extras", "probe_check", "waternet", "hazard"],
  "params": { "monte_carlo": {"n_runs": 4}, "metrics": {"observed": [...], "simulated": [...]} }
}
```

Engine Python expose cùng chức năng ở `POST /internal/v1/analysis` (token `X-HCOS-Simulator-Token`). Kết quả **không lưu** vào MongoDB — chỉ trả về trực tiếp: `{ run_id, scenario, modules_run, module_errors, baseline_metrics, analyses, validity }`. Mỗi module lỗi được ghi trong `module_errors` mà không làm hỏng các module khác. Tất cả đầu ra mang nhãn synthetic/unverified. Engine Python standalone cũng phục vụ `POST /api/v1/analysis` (yêu cầu đăng nhập). SPA có trang **Phân tích** (`/analysis`) gọi endpoint này.

Module `coupled_demand` (§6.5, rút gọn): tính logit mode-shift metro→đường từ `params.coupled_demand` (`pax_demand_per_hour`, `base_costs`, `disrupted_costs`, `theta`, `occupancy`, `pce_per_vehicle`), cộng PCU/h vào `demand_pcu_per_hour` rồi **chạy lại toàn bộ `run_scenario`** — trả `baseline_metrics`, `coupled_metrics` và delta. Đây là module đầu tiên nối metro vào pipeline run thật.

Module `micro_macro` (§3.7↔§2, diagnostic): so sánh fundamental diagram CTM tam giác với quan hệ cân bằng IDM trên từng link (`params.micro_macro`: `link_ids`, `n_points`, `idm_params`, `platoon_check`). Trả bảng `v_ctm`/`v_idm` theo mật độ + `platoon_check` chạy `simulate_platoon` kiểm chứng phân tích (đo/dự đoán). Ngoài diagnostic này, `run_scenario` hỗ trợ focus zone một cạnh bằng `micro_link_id`; đây là coupling CAR-only có cân bằng PCU và giới hạn năng lực theo capacity IDM/CTM, vẫn ở trạng thái chưa hiệu chuẩn.

Module `waternet` (sector pack WTR-lite, batch-16): giải mạng cấp nước trọng lực Hazen–Williams — `params.waternet.nodes`/`links` tùy chọn, mặc định mạng synthetic `default_hanoi_lite_network`. Trả head/áp suất nút, Q/headloss/vận tốc ống, `continuity_max_error`, `low_pressure_nodes`. Newton–Raphson fixed-demand; không phải EPANET/WNTR, tham số U.

Module `hazard` (sector pack HAZ-lite, batch-17): đánh giá ngập & tổn thất trên `flood_lite` của run — fragility lognormal `P(depth>θ)` + depth–damage piecewise trên inventory synthetic (`params.hazard.assets` tùy chọn). Trả `max_depth_m`, `damage` per-asset (peak depth, damage ratio, expected loss) + `portfolio_loss_ratio`. Event-based, không phải EAL annualized; tham số U.

Module `probe_check` (ingest→consumer cho `link_probe`): `params.probe.ingest_id` trỏ bản ghi `link_probe` trong inbox; module trả 2 so sánh — `per_link`: tốc độ probe trung bình theo link vs `average_speed_kmh` trạng thái cuối của run (+ `mae_kmh`/`rmse_kmh`); `temporal`: từng điểm probe theo phút vs `series[].link_speeds_kmh` (tốc độ TB theo phút theo link, batch-15 — probe minute `m` khớp snapshot cuối phút `m+1`, semantics U) với MAE/RMSE theo link. Dữ liệu probe là unverified (U), không phải calibration.

## Ingest-lite (`/internal/v1`, token-protected)

`svc-ingest-lite` (P1-ING seed, local-only — không fetch mạng, không Docker):

- `POST /internal/v1/ingest` — body `{kind, filename, content, note?}`; `kind` ∈ `precipitation_series` (cột `minute,depth_mm`), `link_probe` (`link_id,minute,speed_kmh`, link_id phải có trong `network.json`), `generic_table` (CSV bất kỳ). Validate schema/giá trị, chuẩn hóa JSON, trả record provenance `{ingest_id, sha256, stats, normalized, status:"unverified_local", license:"U…"}` và lưu `backend/python/data/inbox/<ingest_id>.json` (idempotent — cùng input cùng id). Lỗi → 422 `INVALID_REQUEST`.
- `GET /internal/v1/ingests` — danh sách metadata các bản ingest đã lưu.

Mọi record đều `status: unverified_local` — chưa qua license/provenance review, chưa được simulator/analysis đọc. Giới hạn: content ≤ 512 KiB, ≤ 100k dòng.

## Asset tĩnh

`GET /api/v1/assets/hanoi-terrain.stl` phục vụ file địa hình STL (stream qua `sendFile`, cache 1 giờ). File không commit vào Git vì quyền phân phối chưa xác nhận — chỉ có trên máy deploy. **Lưu ý:** viewer 3-D (`CityGlobePage`, CesiumJS) render `viewer_map` kèm trong response `GET /api/v1/network` + nền bản đồ OSM raster; STL endpoint không còn được viewer dùng.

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

**`rainfall_profile: "custom_series"`** (batch-11): chuỗi mưa tự nhập theo phút, đúng một trong hai nguồn — `rainfall_series`: mảng `duration_minutes` số (depth mm/phút, mỗi phần tử ∈ [0, 50]); hoặc `rainfall_ingest_id`: id 16-hex từ `POST /internal/v1/ingest` (kind `precipitation_series`, nội suy tuyến tính theo phút, 0 ngoài miền quan sát). Hai field chỉ hợp lệ khi profile là `custom_series`; `idf_parameters` bị từ chối với profile này. `flood_lite.rainfall_series_source` trong kết quả ghi `"inline"` hoặc `"ingest:<id>`.
