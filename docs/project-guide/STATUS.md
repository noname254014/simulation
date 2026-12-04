# STATUS — Trạng thái dự án

- Cập nhật lần cuối: 2026-12-04
- Phạm vi hiện tại: local full-stack prototype Hanoi City OS; MongoDB local + dữ liệu mô phỏng tổng hợp; 40 module phân tích toán–lý; viewer 3-D CesiumJS trên nền bản đồ OSM thật + lớp mô phỏng synthetic georeferenced; WebSocket + Redis tùy chọn.
- Quyết định công nghệ: `DEC-003` trong `DECISIONS.md`; Express/Vite làm ứng dụng chính, Python làm simulator + thư viện phân tích nội bộ.

## Đã triển khai

- Workspace npm: Express 5/TypeScript API, Vite/React 19/TypeScript SPA, React Router, AuthContext, RTK Query; không Docker.
- MongoDB/Mongoose: `User`, `AuthSession`, `Scenario`, `SimulationRun`, `AuditEvent`; phiên opaque hash + TTL, cookie HttpOnly, CSRF, RBAC 3 vai trò, rate limit, problem+json, audit log.
- Web: 12 màn hình — auth, dashboard, network/basin, scenarios (list/editor/detail), runs (list/detail/replay/compare), **phân tích 40 module**, **viewer 3-D `/globe3d`** (CesiumJS + OSM basemap; overlay từ run: link_speeds_kmh, link_cells_counts, depths_m, rainfall), admin; dark theme + anime.js (reduced-motion aware), responsive.
- Python engine: CTM, SCS-CN, Flood-lite, IDF alternating-block, bơm/hysteresis, IMP coupling, multirate-coupled 2-chiều, replay/hash, 40 module phân tích (xem `docs/PROGRESS.md`).
- API mở rộng: `POST /api/v1/analysis` (40 module whitelist), `GET /api/v1/assets/hanoi-terrain.stl`, WebSocket `/ws` broadcast run events, Redis tùy chọn (`REDIS_URL`) cho fan-out đa instance; ingest-lite `POST/GET /internal/v1/ingest(s)` (CSV → provenance `data/inbox/`).
- `docs/API.md` mô tả REST API; `docs/OPERATIONS.md` mô tả vận hành; `HANDOFF.md` là bản đồ mã nguồn.

## Giới hạn và việc chưa hoàn tất

- **Không tuyên bố hoàn tất P0–P13, City OS MVP, production hardening, hoặc xác minh dữ liệu thật.** Mọi đầu vào/ tham số không kiểm chứng giữ nhãn U.
- Chưa có: TLS/reverse proxy, deploy production, migration/backup tự động, email verification/password reset, sector-pack modules đầy đủ (mới có khung SPF-lite), shield synthesis liên tục, SI chứng minh toàn cục.
- Viewer 3-D dùng **CesiumJS** (`CityGlobePage`) trên nền bản đồ OpenStreetMap raster thật; lớp mô phỏng (link/ô ngập/xe/lớp mưa) map theo lat/lon từ `viewer_map.json` — layout synthetic neo Hà Nội, **hình học hành lang chưa phải đường OSM/DEM thật**; ellipsoid không có địa hình 3-D; cần mạng để tải tile OSM. File STL không nằm trong Git và viewer không dùng nó.
- SPA đã consume WebSocket `/ws` (`lib/runEvents.ts` + `AppShell`): invalidate tag `Run` khi có `simulation.run.*` event; tự reconnect backoff.
- Phiên bản Python/SQLite cũ vẫn chạy độc lập qua `python backend/python/server.py`.

## Bằng chứng kiểm tra

```powershell
npm run build
npm run typecheck
npm test
cd backend/python
python -m unittest discover -s tests -p "test_*.py"
```

- `npm run build` / `typecheck`: pass cho API và SPA.
- `npm test`: integration suite pass trên MongoDB (DB `*_test` ngẫu nhiên).
- Python suite: **318 tests pass** (auth, simulator, hydrology, impact, server, source inventory, internal API, analysis + các batch module toán–lý với golden values).
- Smoke test local trước đó: `/api/v1/health` → `database=connected, simulator=ok`; WS end-to-end nhận `run.started/completed`.
- Browser check responsive 360/768/1280 px đã thực hiện ở các phiên trước; theme mới cần kiểm tra trực quan lại.

Test API dùng database MongoDB ngẫu nhiên hậu tố `_test`; không xóa database ứng dụng.
