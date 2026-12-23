# Hanoi City OS

Prototype full-stack mô phỏng đô thị trên **dữ liệu tổng hợp**: giao thông CTM, ngập Flood-lite/SWE-2D, ~50 module phân tích toán–lý, và viewer 3-D (Three.js). Không phải hệ thống vận hành — kết quả chưa hiệu chuẩn, nhãn U.

## Cấu trúc

```
simulation/
├── backend/
│   └── api/            # Express 5 + TypeScript + Mongoose REST API + WebSocket /ws
├── frontend/
│   └── web/            # Vite + React 19 + TypeScript + RTK Query + Three.js
├── simulation-core/    # Python engine: simulator.py, analysis.py (~50 modules), server.py
├── docs/               # API.md, OPERATIONS.md, BAO_CAO_DO_AN.md, giải thích.md
└── scripts/dev.mjs     # launcher dev: chạy đồng thời 3 tiến trình
```

## Yêu cầu

| Thành phần | Phiên bản | Ghi chú |
|---|---|---|
| Node.js | ≥ 24 | npm workspaces |
| Python | ≥ 3.10 | engine `simulation-core/` |
| MongoDB | bất kỳ | **bắt buộc** cho auth/session/dữ liệu |
| pip packages | `numpy`, `scipy`, `sympy` | `analysis.py` import trực tiếp — thiếu sẽ crash engine |

```powershell
pip install numpy scipy sympy
```

## Chạy nhanh

```powershell
npm install
Copy-Item .env.example .env    # PowerShell; Linux/macOS: cp .env.example .env
npm run dev                    # khởi động cả 3 tiến trình
```

`npm run dev` tự động:

- Sinh `HCOS_SIMULATOR_TOKEN` ngẫu nhiên + cấp port ngẫu nhiên cho simulator
- Chạy `simulation-core/server.py` (chế độ `HCOS_SIMULATOR_ONLY` — chỉ endpoint nội bộ)
- Chạy API Express (`tsx watch`) tại `API_PORT`
- Chạy Vite dev server tại `VITE_PORT`

Mở **http://127.0.0.1:5173** và đăng ký qua UI. Tài khoản mới chỉ có quyền xem (`viewer`); để chạy mô phỏng, tạo admin (mục dưới) rồi cấp vai trò `analyst` cho tài khoản đó.

### Seed tài khoản admin (một lần)

```powershell
# thêm vào .env (mật khẩu riêng của bạn, 10–128 ký tự; không có tài khoản mặc định):
# ADMIN_EMAIL=admin@example.com
# ADMIN_PASSWORD=
# ADMIN_NAME=Admin
npm run db:seed-admin
```

### Kiểm tra sức khỏe

```powershell
curl http://127.0.0.1:4000/api/v1/health
# mong đợi: {"status":"ok","database":"connected","simulator":"ok",...}
```

## Chạy từng phần riêng

### Chỉ frontend + API (simulator tắt)

Không khả thi đầy đủ — API cần simulator cho `/api/v1/simulations/*`. Chạy simulator độc lập:

```powershell
cd simulation-core
$env:HCOS_SIMULATOR_ONLY="true"; $env:HCOS_SIMULATOR_TOKEN="<token>"; $env:HCOS_SIMULATOR_PORT="8000"
python server.py
# terminal khác:
cd ..; npm run dev --workspace @hcos/api   # set HCOS_SIMULATOR_URL=http://127.0.0.1:8000 trong .env
```

### Chỉ Python engine (prototype web cũ, port 8000)

```powershell
cd simulation-core
python server.py
# mở http://127.0.0.1:8000 — static UI nội bộ của engine
```

### Production-ish (Express phục vụ SPA tĩnh)

```powershell
npm run build                  # build api (tsc) + web (vite)
# .env: NODE_ENV=production, WEB_DIST=frontend/web/dist
npm run dev --workspace @hcos/api
```

## Biến môi trường chính

Xem đầy đủ trong `.env.example` và `docs/OPERATIONS.md`. Quan trọng:

| Biến | Ý nghĩa |
|---|---|
| `MONGODB_URI` | bắt buộc — MongoDB connection string |
| `API_PORT` / `VITE_PORT` | mặc định 4000 / 5173 |
| `ALLOWED_ORIGINS` | CSRF same-origin cho mutation |
| `HCOS_SIMULATOR_*` | chỉ set khi chạy API + simulator **riêng** (token, URL, port) |
| `REDIS_URL` | tùy chọn — fan-out WebSocket giữa nhiều instance API |

⚠️ `HCOS_SIMULATOR_TOKEN` là server-only — **không** đặt trong biến `VITE_*`.

## Lệnh khác

```powershell
npm run typecheck    # tsc --noEmit cả api + web
npm run build        # build production cả 2 workspace
```

Dừng dev: `Ctrl+C` (dừng cả 3 tiến trình). Chạy riêng: kill theo cổng.

## Sự cố thường gặp

| Triệu chứng | Nguyên nhân | Xử lý |
|---|---|---|
| `database:"error"` trong `/api/v1/health` | MongoDB chưa chạy / sai URI | bật MongoDB, kiểm `MONGODB_URI` |
| `simulator:"error"` | thiếu `numpy/scipy/sympy` hoặc sai token | `pip install numpy scipy sympy` |
| Login 403 / CSRF | `ALLOWED_ORIGINS` thiếu origin | thêm `http://127.0.0.1:5173` |
| Port bận | process cũ chưa chết | kill theo cổng hoặc đổi `API_PORT`/`VITE_PORT` |

Chi tiết vận hành: `docs/OPERATIONS.md`. API contract: `docs/API.md`.
