# Hanoi City OS

Prototype web full-stack chạy local để mô phỏng giao thông và ngập tổng hợp một cách tái lập được. Dự án **không** phải hệ thống City OS hoàn chỉnh và **không** dùng cho vận hành thực tế — toàn bộ dữ liệu mạng/lưu vực và tham số mô hình đều là synthetic hoặc chưa kiểm chứng (nhãn U/placeholder).

## Cấu trúc thư mục

```text
backend/
  api/          Express 5 + TypeScript REST API (MongoDB/Mongoose, auth, RBAC)
  python/       Engine mô phỏng Python (CTM, SCS-CN, Flood-lite, impact) + dữ liệu + test
frontend/
  web/          SPA Vite + React + TypeScript (AuthContext, Redux Toolkit/RTK Query)
docs/           Tài liệu đặc tả và hướng dẫn (xem docs/project-guide/)
scripts/        dev.mjs — chạy đồng thời 3 tiến trình dev
```

## Chạy local

Yêu cầu: Node.js 24+, Python 3.10+, MongoDB đang chạy. Không dùng Docker.

```powershell
npm install
Copy-Item .env.example .env   # rồi sửa MONGODB_URI, ALLOWED_ORIGINS nếu cần
npm run dev
```

Mở `http://127.0.0.1:5173`. `npm run dev` khởi động 3 tiến trình: Vite (5173), Express API (4000), Python simulator (cổng loopback ngẫu nhiên, token nội bộ theo tiến trình). Dừng tất cả bằng Ctrl+C.

Tạo admin đầu tiên:

```powershell
$env:ADMIN_EMAIL="admin@example.com"; $env:ADMIN_PASSWORD="<mat-khau-manh>"
npm run db:seed-admin
```

Đăng ký công khai luôn gán vai `analyst`; không nhận role từ client.

## Kiểm thử

```powershell
npm run build     # build API + SPA
npm test          # integration test API (cần MongoDB; chỉ tạo/xóa DB *_test ngẫu nhiên)

cd backend/python
python -m unittest tests.test_auth_database tests.test_simulator tests.test_hydrology tests.test_impact tests.test_server tests.test_source_inventory tests.test_internal_simulator -v
```

## Tài liệu

- [HANDOFF.md](HANDOFF.md) — hướng dẫn chạy, bản đồ mã nguồn, ranh giới mô hình
- [docs/API.md](docs/API.md) — REST API, vai trò, quan hệ collection MongoDB
- [docs/PROGRESS.md](docs/PROGRESS.md) — tiến độ triển khai và trạng thái toán-học/vật lý
- [docs/project-guide/STATUS.md](docs/project-guide/STATUS.md) — trạng thái chi tiết gần nhất
- [docs/project-guide/MATH_AND_PHYSICS.md](docs/project-guide/MATH_AND_PHYSICS.md) và [02_MATH_AND_PHYSICS.md](docs/project-guide/02_MATH_AND_PHYSICS.md) — quy tắc và đặc tả mô hình; **đọc trước khi sửa công thức/đơn vị**

## Giới hạn

- Mạng giao thông, lưu vực và mưa là dữ liệu tổng hợp; kết quả mô phỏng chỉ để minh họa.
- Chưa triển khai Redis, WebSocket, TLS/reverse proxy, deploy production, migration/backup, email verification.
- Viewer OBJ/STL của prototype cũ chưa được chuyển vào SPA; asset STL/OBJ không nằm trong Git vì vấn đề bản quyền phân phối.
