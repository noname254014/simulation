# OPERATIONS — Vận hành Hanoi City OS local prototype

Tài liệu này mô tả cách chạy, cấu hình, kiểm tra sức khỏe và xử lý sự cố cho bản prototype local. Đây **không** phải hướng dẫn deploy production.

## 1. Thành phần và cổng

| Thành phần | Tiến trình | Cổng mặc định | Ghi chú |
|---|---|---|---|
| SPA (Vite) | `frontend/web` | `127.0.0.1:5173` | proxy `/api` → API |
| REST API (Express) | `backend/api` | `127.0.0.1:4000` | phục vụ cả `frontend/web/dist` khi `NODE_ENV=production` |
| Simulator (Python) | `simulation-core/server.py` | loopback ngẫu nhiên | chỉ `npm run dev` tự cấp; standalone mặc định `8000` |
| MongoDB | ngoài repo | `27017` | bắt buộc cho auth/session/data |
| Redis (tùy chọn) | ngoài repo | `6379` | chỉ fan-out WS giữa nhiều instance API |

## 2. Biến môi trường (`.env`)

Sao chép `.env.example` → `.env`. `scripts/dev.mjs` tự `loadEnvFile`.

| Biến | Bắt buộc | Mặc định | Ý nghĩa |
|---|---|---|---|
| `MONGODB_URI` | có | `mongodb://127.0.0.1:27017/hanoi_city_os_local` | kết nối MongoDB |
| `API_HOST` / `API_PORT` | không | `127.0.0.1` / `4000` | bind API |
| `VITE_PORT` | không | `5173` | cổng Vite (`strictPort`) |
| `ALLOWED_ORIGINS` | khuyến nghị | `http://127.0.0.1:5173,http://localhost:5173` | CSRF same-origin (phân tách dấu phẩy) |
| `REDIS_URL` | không | — | `redis://...`; bật pub/sub `hcos:run-events`, health báo `redis:"ok"` |
| `HCOS_SIMULATOR_TOKEN` | khi chạy API+sim riêng | random mỗi lần `npm run dev` | token loopback server-only; **không** đưa vào `VITE_*` |
| `HCOS_SIMULATOR_URL` / `HCOS_SIMULATOR_PORT` | khi chạy riêng | do launcher cấp | URL/port simulator |
| `HCOS_SIMULATOR_ONLY` | không | `true` trong dev | `true` = chỉ endpoint nội bộ `/internal/v1/*` |
| `WEB_DIST` | khi production | `frontend/web/dist` | thư mục SPA tĩnh cho Express |
| `NODE_ENV` | không | — | `production` bật serve SPA + secure cookie |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` / `ADMIN_NAME` | khi cần admin | — | đặt đủ email và mật khẩu (10–128 ký tự) thì admin được tạo lúc API khởi động hoặc bằng `npm run db:seed-admin`; đổi mật khẩu sẽ huỷ các phiên cũ. Không có tài khoản mặc định. Bản triển khai đã chạy mã cũ có thể còn tài khoản `admin@hanoi-city.local` với mật khẩu công khai: xoá, hoặc đặt `ADMIN_EMAIL` bằng địa chỉ đó kèm mật khẩu mới |

## 3. Khởi động

```powershell
npm install
npm run dev          # 3 tiến trình: Vite + API + simulator
```

Kiểm tra nhanh:

```powershell
curl http://127.0.0.1:4000/api/v1/health
# mong đợi: {"status":"ok","database":"connected","simulator":"ok","redis":"disabled"|"ok"}
```

Đăng ký user đầu tiên qua UI hoặc `POST /api/v1/auth/register` (role `viewer`, chỉ xem). Để chạy mô phỏng, admin cấp vai trò `analyst` ở trang quản trị. Admin: `npm run db:seed-admin` với `ADMIN_*` env.

Chạy simulator độc lập (legacy prototype web cũ, port 8000):

```powershell
cd simulation-core; python server.py
```

## 4. Dừng / restart

- `npm run dev`: Ctrl+C dừng cả 3 tiến trình con.
- Chạy riêng: kill tiến trình theo cổng (`API_PORT`, `VITE_PORT`, simulator port).

## 5. WebSocket `/ws`

- Endpoint: `ws://127.0.0.1:4000/ws` (cùng origin API; Vite dev proxy `/ws` với `ws:true` nên SPA dùng same-origin `/ws`).
- Auth: cookie `hcos_session` HttpOnly (giống REST).
- Event: `simulation.run.started|completed|failed` chỉ gửi cho người khởi chạy và admin (vai trò tính lúc kết nối).
- `REDIS_URL` đặt → API pub/sub channel `hcos:run-events` (mỗi instance có `instance-id` chống echo). Không đặt → chỉ trong một process.

SPA **đã consume** `/ws`: `frontend/web/src/lib/runEvents.ts` là client same-origin (cookie tự gửi), tự reconnect backoff khi mất kết nối. `AppShell` đăng ký khi user đăng nhập; mỗi event `simulation.run.*` gọi `api.util.invalidateTags(["Run"])` để RTK Query refetch danh sách/chi tiết run — không cần reload thủ công.

## 6. Log & chẩn đoán

- API/simulator log ra stdout của `npm run dev` (không ghi file).
- Lỗi mô phỏng Python: `simulatorClient` trả problem+json; chi tiết solver chỉ nằm trong log server (cố ý không lộ client).
- `/api/v1/health` là điểm kiểm tra tổng hợp (database + simulator + redis).

## 7. Sự cố thường gặp

| Triệu chứng | Nguyên nhân thường | Xử lý |
|---|---|---|
| `database:"error"` | MongoDB chưa chạy/sai URI | bật MongoDB, kiểm `MONGODB_URI` |
| `simulator:"error"` | Python chưa cài dep / sai token | `pip install -r` nếu có, kiểm `HCOS_SIMULATOR_*` |
| 403 CSRF | `ALLOWED_ORIGINS` thiếu origin | thêm origin vào `.env` |
| `/ws` không kết nối qua Vite | thiếu proxy `ws:true` hoặc API chưa chạy | kiểm `vite.config.ts` mục `/ws`; health check `ws://127.0.0.1:4000/ws` |
| Viewer 3-D không hiện layer giao thông | run cũ thiếu `cell_states`, hoặc số/ID cell không khớp network | chạy lại mô phỏng với engine hiện tại; kiểm tra network API và console trình duyệt |
| Viewer 3-D không hiện layer nước | độ dài `depths_m` khác số ô lưu vực, hoặc depth bằng 0 | kiểm tra kết quả Flood-lite và thứ tự `basin.cells`; ô khô được ẩn có chủ đích |
| Viewer 3-D không tải STL | endpoint asset STL tùy chọn trả 404 | không ảnh hưởng viewer hiện tại; scene procedural không phụ thuộc STL |
| Login fail sau restart | session MongoDB TTL/mất DB | đăng nhập lại; session là MongoDB-backed |

## 8. Dữ liệu & backup (thủ công)

- MongoDB: `mongodump`/`mongorestore` database trong `MONGODB_URI`. Không có migration tự động — schema Mongoose hiện tại khớp collection `User/AuthSession/Scenario/SimulationRun/AuditEvent`.
- File dữ liệu mô phỏng: `simulation-core/data/*.json` (trong Git). SQLite legacy `hanoi_city_os.sqlite3` chỉ cho standalone prototype — không backup nếu không dùng.
- Không có PITR/backup tự động; đây là prototype local.

## 9. Deploy production — chưa hỗ trợ

Cố ý chưa có: TLS/reverse proxy, CI/CD, migration pipeline, email verification, horizontal scaling. Nếu đưa lên server thật cần tối thiểu: reverse proxy TLS (Caddy/nginx), `NODE_ENV=production`, `WEB_DIST` trỏ `frontend/web/dist`, `ALLOWED_ORIGINS` đúng domain, `REDIS_URL` nếu chạy nhiều replica, và **không** expose `HCOS_SIMULATOR_*` ra ngoài.
