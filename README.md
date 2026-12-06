# Hanoi City OS

Prototype full-stack mô phỏng đô thị trên **dữ liệu tổng hợp**: giao thông CTM, ngập Flood-lite, 35 module phân tích toán–lý, và viewer 3-D (Three.js). Không phải hệ thống vận hành — kết quả chưa hiệu chuẩn, nhãn U.

## Stack

| Tầng | Công nghệ |
|---|---|
| Web | Vite + React 19 + TS + RTK Query + Three.js |
| API | Express 5 + TypeScript + Mongoose (MongoDB) |
| Engine | Python 3.10+ (NumPy/SciPy), HTTP loopback nội bộ |

## Chạy

Yêu cầu: Node.js 24+, Python 3.10+, MongoDB đang chạy.

```powershell
npm install
Copy-Item .env.example .env   # sửa MONGODB_URI nếu cần
npm run dev                   # Vite :5173 · API :4000 · Python simulator
```

Mở http://127.0.0.1:5173 → đăng ký (vai `analyst`) hoặc seed admin:

```powershell
$env:ADMIN_EMAIL="admin@example.com"; $env:ADMIN_PASSWORD="<mat-khau-manh>"
npm run db:seed-admin
```

## Kiểm tra

```powershell
npm run build && npm run typecheck
python -m compileall -q simulation-core
```

> Test suite (Python 254 tests + API integration) đã được di chuyển ra `../_hanoi-city-os-archive/backend/` — không còn trong source.

## Tài liệu

- [docs/BAO_CAO_DO_AN.md](docs/BAO_CAO_DO_AN.md) — báo cáo đồ án (kiến trúc, toán–lý, kiểm thử, kết quả)
- [docs/giải thích.md](docs/giải%20th%C3%ADch.md) — giải thích chi tiết từng file/hàm/module
- [docs/API.md](docs/API.md) — REST API, vai trò, quan hệ MongoDB
- [docs/OPERATIONS.md](docs/OPERATIONS.md) — biến môi trường, vận hành, sự cố

## Giới hạn

Mạng/lưu vực/mưa là synthetic; viewer 3-D chưa georeference; lõi mô phỏng mặc định (CTM + Flood-lite) và các solver 2-D (`urban_flood2d`, `swe2d`) **chưa ghép thành một vòng lặp thống nhất** — `swe2d`/`urban_flood2d` hiện chạy như module Analysis riêng.
