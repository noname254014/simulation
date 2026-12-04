# BACKEND MIDDLEWARE & API HARDENING

Tài liệu này mô tả lớp middleware, bảo vệ API và kết nối realtime của backend Express trong prototype local. Đây là mô tả **hiện trạng mã nguồn**, không phải tuyên bố production hardening hay thay thế đặc tả City OS trong `docs/project-guide/03_TECHNICAL_SPECS.md`.

## 1. Thứ tự xử lý một request

`backend/api/src/app.ts` gắn các lớp theo thứ tự:

```text
requestContext          → X-Request-Id + access log khi response kết thúc
helmet()                → security headers
express.json(64 KiB)    → parse JSON, từ chối body quá lớn
cookieParser()          → đọc cookie phiên
/api/v1
  apiNoStore            → Cache-Control: no-store (trừ asset STL)
  corsAllowlist         → CORS chính xác cho origin trong ALLOWED_ORIGINS + preflight
  sameOrigin            → kiểm Origin/Referer cho POST/PUT/PATCH/DELETE
  requireJsonBody       → body phải là application/json, nếu không 415
  globalLimiter         → 300 request/phút/IP
  createApiRouter()
    /health, /auth, /assets, /network, /basin, /contracts,
    /scenarios, /simulations, /analysis, /admin
    notFound            → problem+json 404
errorHandler            → problem+json thống nhất (app-level)
```

Các route nội bộ `/internal/v1/*` chỉ tồn tại trong Python simulator và không đi qua Express.

## 2. Request id và access log

`backend/api/src/middleware/requestContext.ts`:

- Nhận `X-Request-Id` từ client nếu khớp `^[A-Za-z0-9][A-Za-z0-9._:-]{7,127}$`; nếu không, sinh UUID.
- Gắn id vào `res.locals.requestId` và trả lại header `X-Request-Id`.
- Khi response `finish`, ghi một dòng JSON ra stdout:

```json
{"level":"info","msg":"http_request","requestId":"...","method":"GET","path":"/api/v1/health","status":200,"duration_ms":12.5}
```

- Lỗi 5xx ghi level `error`; không ghi body, cookie, token hay query string.
- Đặt `HCOS_HTTP_LOG=0` để tắt access log (dùng khi chạy test hoặc khi log quá nhiều).

Mọi problem+json đều có `requestId` khi middleware đã chạy, nhờ đó có thể đối chiếu lỗi trên trình duyệt với log server.

## 3. Cache và header

`backend/api/src/middleware/apiHeaders.ts` đặt `Cache-Control: no-store` và `Pragma: no-cache` cho toàn bộ `/api/v1/*` vì response chứa dữ liệu theo phiên/người dùng. Ngoại lệ duy nhất là `/api/v1/assets/hanoi-terrain.stl` — asset tĩnh có `Cache-Control: public, max-age=3600` riêng.

`helmet()` bổ sung các header mặc định (CSP, `X-Content-Type-Options`, `Referrer-Policy`, …). Đây là mức local prototype; CSP/reverse proxy production vẫn nằm ngoài phạm vi.

## 4. CSRF / Origin

- `sameOrigin` chỉ kiểm các phương thức thay đổi trạng thái: `POST`, `PUT`, `PATCH`, `DELETE`.
- Origin lấy từ `Origin`, fallback `Referer`; phải khớp **chính xác** một mục trong `ALLOWED_ORIGINS` (mặc định `http://127.0.0.1:5173,http://localhost:5173`).
- Thiếu, sai định dạng hoặc origin lạ → `403 CSRF_ORIGIN` dạng problem+json.
- `isAllowedOrigin()` được dùng lại cho bắt tay WebSocket: nếu request nâng cấp có header `Origin` thì phải nằm trong allowlist; client không phải trình duyệt (không gửi Origin) vẫn được phép, nhưng vẫn phải có cookie phiên hợp lệ.

Đây là kiểm Origin, **chưa** phải double-submit CSRF token như đặc tả City OS §8.3.

### 4.1. CORS và Content-Type

- `corsAllowlist` chỉ gắn `Access-Control-Allow-Origin` khi Origin khớp allowlist; kèm `Access-Control-Allow-Credentials: true`, methods/headers cần thiết. Preflight `OPTIONS` trả `204`; origin lạ không nhận header CORS (trình duyệt tự chặn).
- `requireJsonBody` yêu cầu `Content-Type: application/json` cho request `POST/PUT/PATCH/DELETE` **có body**; request không body (replay, logout) vẫn hợp lệ. Sai kiểu → `415 UNSUPPORTED_MEDIA_TYPE`.

## 5. Xác thực và phiên

- Phiên opaque 32 byte, cookie `hcos_session` HttpOnly, SameSite=Strict, `Secure` khi `NODE_ENV=production`, TTL 8 giờ.
- MongoDB lưu SHA-256 của token; TTL index xoá phiên hết hạn.
- `requireAuth` xác thực lại user từ DB mỗi request, nên đổi vai trò có hiệu lực ngay.
- `POST /auth/logout` **idempotent**: không cần phiên hợp lệ, luôn xoá cookie và trả `204`. Nhờ vậy phiên đã hết hạn vẫn đăng xuất được ở client.
- Chưa có refresh token/JWT/JWKS; đây là lựa chọn của DEC-003 cho prototype local.

## 6. Giới hạn tốc độ

`backend/api/src/middleware/rateLimit.ts` cung cấp factory dùng chung, trả `429` problem+json và vẫn phát header chuẩn `RateLimit-*`/`Retry-After` của `express-rate-limit`.

| Nhóm | Cửa sổ | Giới hạn | Mã lỗi |
|---|---:|---:|---|
| Toàn bộ API `/api/v1` | 1 phút | 300 request / IP | `API_RATE_LIMITED` |
| Đăng ký + đăng nhập | 15 phút | 10 request / IP | `AUTH_RATE_LIMITED` |
| Tạo run (`POST /simulations`) | 1 phút | 10 request / IP | `SIMULATION_RATE_LIMITED` |
| Phân tích (`POST /analysis`) | 1 phút | 10 request / IP | `ANALYSIS_RATE_LIMITED` |

Bộ đếm nằm trong bộ nhớ từng process. Khi chạy nhiều instance API, giới hạn không được chia sẻ; muốn chia sẻ cần store Redis (ngoài phạm vi hiện tại).

## 7. WebSocket `/ws`

`backend/api/src/ws.ts`:

- Nâng cấp tại `/ws`, xác thực bằng cookie `hcos_session`; thiếu/sai phiên → `401` trước khi nâng cấp.
- Origin (nếu có) phải nằm trong `ALLOWED_ORIGINS`; sai → `403`.
- Sau khi nâng cấp, server gửi `{"type":"connection.ready","at":"..."}`.
- Sự kiện vòng đời run (`simulation.run.started|completed|failed`) **chỉ** được gửi tới:
  - chủ sở hữu run (`event.ownerId === user.id`), hoặc
  - tài khoản `admin`.
- Event thiếu `ownerId` bị coi là không được phép với non-admin (fail closed).
- Heartbeat ping mỗi 30 giây; connection không phản hồi pong sẽ bị terminate. Payload client tối đa 4 KiB.
- Khi Redis được cấu hình, event vẫn được fan-out qua `hcos:run-events`; việc lọc owner/admin diễn ra tại từng instance trước khi gửi client.

SPA dùng `frontend/web/src/lib/runEvents.ts` (same-origin, cookie tự gửi, reconnect backoff). `AppShell` invalidate tag `Run` khi nhận event để RTK Query refetch.

## 8. Admin audit API

`GET /api/v1/admin/audit` (chỉ `admin`):

| Query | Kiểu | Mặc định | Ghi chú |
|---|---|---|---|
| `limit` | integer 1–200 | 50 | số sự kiện mới nhất |
| `action` | string `^[a-z0-9._-]{1,80}$` | — | lọc chính xác, ví dụ `scenario.created` |

Response:

```json
{
  "events": [
    {
      "id": "…",
      "action": "scenario.created",
      "resourceType": "Scenario",
      "resourceId": "…",
      "actor": {"id": "…", "name": "…", "email": "…", "role": "admin"},
      "createdAt": "2026-12-04T13:00:00.000Z"
    }
  ],
  "count": 12,
  "limit": 50
}
```

- `actor` là `null` nếu user đã bị xoá.
- Sắp xếp `createdAt` giảm dần; không có cursor/page offset (chỉ lấy N mới nhất).
- Audit được ghi khi tạo/sửa/xoá scenario, tạo run, đổi vai trò user (xem `recordAudit`). Đăng nhập/đăng xuất chưa ghi audit.
- Admin UI (`frontend/web/src/pages/AdminPage.tsx`) hiển thị 25 sự kiện gần nhất qua `useAdminAuditQuery`.

## 9. Định dạng lỗi

Mọi lỗi API dùng `application/problem+json`:

```json
{
  "type": "about:blank",
  "title": "Request Error",
  "status": 422,
  "detail": "duration_minutes must be a whole number from 5 to 120.",
  "code": "VALIDATION_FAILED",
  "requestId": "…"
}
```

`errorHandler` ánh xạ `HttpError`, lỗi validation/cast của Mongoose, duplicate key (`11000`), JSON hỏng và body quá lớn. Lỗi không mong đợi trả `500 INTERNAL`, chi tiết stack chỉ nằm trong log server.

## 10. Kiểm thử

```powershell
npm run typecheck
npm run build
npm test
```

`backend/api/test/middleware.integration.test.ts` kiểm tra:

- `X-Request-Id` hợp lệ được giữ, id sai được thay bằng UUID; problem+json có `requestId`.
- `Cache-Control: no-store` trên API và lỗi CSRF.
- Preflight CORS đúng origin có header, origin lạ không có; body `text/plain` trả `415`.
- `/auth/me`, logout idempotent không cần phiên.
- Audit API: serialize, lọc `action`, `limit`, RBAC `403`, query sai `400`.
- Hàm `runEventVisibleTo` và allowlist origin.
- WebSocket thật: owner nhận event của mình, user khác **không** nhận, admin nhận tất cả.

## 11. Giới hạn đã biết

- Không có JWT/refresh/JWKS, không có double-submit CSRF token; chỉ cookie phiên + kiểm Origin.
- Rate limit trong bộ nhớ, không chia sẻ giữa nhiều instance; chưa có giới hạn message/phút cho WebSocket. Giới hạn toàn cục 300/phút có thể cần nâng khi chạy tải thật.
- WebSocket chưa yêu cầu subprotocol `hcos.v1`, chưa có close code 4401/4429 theo đặc tả City OS.
- Audit log chưa có retention/immutability policy, chưa ghi login/logout.
- Chưa có `traceparent`/OTLP; `requestId` là mã tương quan nội bộ, không phải distributed trace.
- Đây vẫn là phần mềm local; không expose ra Internet tin cậy.
