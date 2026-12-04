# Hanoi City OS

Prototype web full-stack chạy local: mô phỏng giao thông (CTM) và ngập (Flood-lite) trên dữ liệu **tổng hợp**, kèm 33 module phân tích toán–lý và viewer 3-D minh họa.

> **Đây là đồ án/bài tập lớn, không phải hệ thống vận hành.** Toàn bộ mạng đường, lưu vực, tham số mô hình đều synthetic hoặc chưa kiểm chứng (nhãn U). Không dùng kết quả cho quyết định thực tế.

## Tính năng

- **Xác thực & phân quyền**: đăng ký/đăng nhập, phiên cookie HttpOnly + CSRF, RBAC `viewer`/`analyst`/`admin`, rate limit, audit log.
- **Kịch bản mô phỏng**: demand, thời lượng, seed, cầu giảm, mưa (uniform/IDF), curve number, link đóng, bơm, coupling ngập→giao thông.
- **Lượt mô phỏng**: chạy, replay tất định (SHA-256), so sánh hai lượt, biểu đồ chuỗi thời gian.
- **Phân tích** (`/analysis`): 33 module toán–lý — CTM/đa nhịp, nhu cầu Furness, gán lưu lượng UE/SO + PoA, tín hiệu Webster/max-pressure, ngập 2-D khuếch tán, nước nông 1-D/2-D, metro + chuyển phương thức, hóa học NO–NO₂–O₃, lưới điện DC (PTDF/LODF/N−1/LP-OPF), không khí Briggs/AQI-NowCast, LP bơm trước mưa, EnKF đồng hóa, NSGA-II/MMS, game theory (PoA/Stackelberg/Shapley/MFG), SIR, bất biến INV, shield/CMDP, nhận dạng tham số, viability, SPF-lite.
- **Viewer 3-D** (`/globe3d`): địa hình STL + overlay mô phỏng (tắc đường, mực nước, ô lưu vực, xe) + form chạy mô phỏng trực tiếp; hiệu ứng anime.js.
- **WebSocket** `/ws`: broadcast sự kiện run (started/completed/failed); tùy chọn fan-out qua Redis.
- **Giao diện**: dark theme "mission control", font Be Vietnam Pro, responsive.

## Cấu trúc

```text
backend/
  api/          Express 5 + TypeScript + Mongoose (REST, auth, RBAC, WS, Redis opt)
  python/       Engine mô phỏng Python + 30+ module phân tích + dữ liệu + tests
frontend/
  web/          SPA Vite + React 19 + TS + RTK Query (12 màn hình)
docs/           Đặc tả, API, tiến độ, hướng dẫn vận hành
scripts/        dev.mjs — launcher 3 tiến trình
```

## Chạy local

Yêu cầu: Node.js 24+, Python 3.10+, MongoDB đang chạy. Không Docker.

```powershell
npm install
Copy-Item .env.example .env   # sửa MONGODB_URI / ALLOWED_ORIGINS nếu cần
npm run dev
```

Mở `http://127.0.0.1:5173`. `npm run dev` chạy đồng thời: Vite (5173), Express API (4000), Python simulator (cổng loopback ngẫu nhiên, token nội bộ). Ctrl+C dừng tất cả.

Tạo admin đầu tiên:

```powershell
$env:ADMIN_EMAIL="admin@example.com"; $env:ADMIN_PASSWORD="<mat-khau-manh>"
npm run db:seed-admin
```

Đăng ký công khai luôn gán vai `analyst`.

## Kiểm thử

```powershell
npm run build        # build API + SPA
npm run typecheck    # typecheck cả hai
npm test             # integration test API (cần MongoDB; DB *_test ngẫu nhiên)

cd backend/python
python -m unittest discover -s tests -p "test_*.py"   # toàn bộ ~211 test
```

Chi tiết lệnh và kết quả: [docs/project-guide/TESTING.md](docs/project-guide/TESTING.md).

## Vận hành

Xem [docs/OPERATIONS.md](docs/OPERATIONS.md): biến môi trường, health check, log, Redis/WebSocket, sự cố thường gặp, ghi chú deploy.

## Tài liệu

- [HANDOFF.md](HANDOFF.md) — bản đồ mã nguồn, ranh giới mô hình
- [docs/API.md](docs/API.md) — REST API, vai trò, quan hệ MongoDB
- [docs/PROGRESS.md](docs/PROGRESS.md) — tiến độ triển khai + trạng thái toán–lý
- [docs/OPERATIONS.md](docs/OPERATIONS.md) — vận hành, env, sự cố
- [docs/project-guide/](docs/project-guide/) — đặc tả gốc; đọc `MATH_AND_PHYSICS.md` + `02_MATH_AND_PHYSICS.md` **trước khi sửa công thức/đơn vị**

## Giới hạn đã biết

- Mạng/lưu vực/mưa là synthetic; kết quả không đại diện Hà Nội thật.
- Viewer 3-D là **minh họa trên địa hình trang trí**, chưa georeference mạng.
- Reverse coupling xe→dòng chảy dùng hệ số tự đặt (U); EnKF feedback chỉ trên 3 ô lũ.
- Chưa có: TLS/reverse proxy production, deploy, migration/backup tự động, email verification, sector-pack modules đầy đủ, shield synthesis liên tục, SI chứng minh toàn cục.
- Asset STL (`backend/python/data/hanoi-terraprinter.com.stl`) **không nằm trong Git** vì bản quyền phân phối chưa xác nhận — viewer tự fallback khi thiếu file.
