# ARCHITECTURE — Kiến trúc dự án

> Kiến trúc đích City OS được người dùng xác nhận ngày 2026-12-04. Đây là kiến trúc mục tiêu; mã hiện tại vẫn là prototype Python/SQLite và chưa được chuyển đổi.

## 1. Nguyên tắc

- Dùng kiến trúc nhỏ nhất vẫn tách bạch trách nhiệm.
- Không dùng microservices, message broker hoặc nhiều tầng chỉ để tăng độ phức tạp.
- Tách UI, xử lý nghiệp vụ và truy cập dữ liệu khi điều đó giúp dễ hiểu/test.
- Mọi lựa chọn công nghệ cần có lý do thực tế.

## 2. Stack đã chốt

| Thành phần | Công nghệ/phiên bản | Lý do | Trạng thái |
|---|---|---|---|
| Ngôn ngữ | TypeScript/Node.js và Python | Web/API/ingest bằng TypeScript; mô phỏng và Cortex bằng Python | Đã chọn; khóa phiên bản theo `03_TECHNICAL_SPECS.md` |
| UI | Next.js/React | Web OS shell và ops console | Đã chọn theo kiến trúc City OS |
| Backend | NestJS, Express và Python services | API, ingest, mô phỏng và Cortex tách theo ranh giới dịch vụ | Đã chọn theo `HANOI_CITY_OS_BACKEND.md` |
| Database | MySQL, MongoDB và Redis | Dữ liệu lõi, time-series/artifacts và event bus theo quyền sở hữu dữ liệu | Đã chọn theo kiến trúc City OS |
| Chạy local | Docker Compose | Mạng front/back/data, health checks và volume theo đặc tả | Đích; Docker chưa khả dụng trên máy kiểm tra |

## 3. Sơ đồ tổng quan

```mermaid
flowchart TD
    U[Người dùng] --> WEB[apps/web · Next.js]
    WEB --> API[services/svc-api · NestJS]
    API --> CORE[(MySQL)]
    API --> BUS[(Redis Streams)]
    API --> ING[services/svc-ingest · Express]
    API --> SIM[services/svc-sim · Python]
    SIM --> TS[(MongoDB)]
    SIM --> BUS
    CORTEX[services/svc-cortex · Python] --> SIM
```

Đây là sơ đồ kiến trúc đích đã chọn; triển khai và kiểm chứng theo các pha/gate trong `PLAN.md`.

## 4. Thành phần

| Thành phần | Trách nhiệm | Đầu vào | Đầu ra |
|---|---|---|---|
| `apps/web` | Web OS, scenario editor, map, dashboard, 3D | Người dùng và API `/api/v1` | UI và thao tác mô phỏng |
| `apps/ops-console` | Quan sát dịch vụ, queue, audit và feature flags | Người vận hành và API | Trạng thái vận hành |
| `services/svc-api` | REST API, auth/RBAC, lưu trữ lõi và điều phối | HTTP/JSON, MySQL, Redis | REST `/api/v1`, WebSocket `/ws` |
| `services/svc-ingest` | Nạp, kiểm tra và chuẩn hóa dữ liệu | Connector được allowlist | Dataset/observation có provenance |
| `services/svc-sim` | Mô phỏng và kiểm tra bất biến | Job, manifest, Redis, MongoDB | Run, KPI, artifact |
| `services/svc-cortex` | Đề xuất hành động an toàn; không điều khiển tài sản thật | Trạng thái mô phỏng | Đề xuất qua shield |

## 5. Luồng dữ liệu/chức năng chính

1. [Người dùng thực hiện hành động]
2. [Hệ thống kiểm tra đầu vào/quyền]
3. [Xử lý nghiệp vụ]
4. [Đọc/ghi dữ liệu nếu có]
5. [Trả kết quả và xử lý lỗi]

## 6. API và giao tiếp

| Method | Endpoint | Mục đích | Input | Output | Auth |
|---|---|---|---|---|---|
| REST | `/api/v1` | Hợp đồng HTTP có phiên bản | JSON theo OpenAPI | JSON/problem+json | Có, theo route/role |
| WebSocket | `/ws` | Cập nhật run theo thời gian | `hcos.v1` | Delta trạng thái | Có |

## 7. Cấu trúc thư mục

```text
apps/web/
apps/ops-console/
services/svc-api/
services/svc-ingest/
services/svc-sim/
services/svc-cortex/
packages/contracts/
infra/compose/
legacy/                 # prototype hiện có, chỉ di chuyển sau khi có kiểm thử hồi quy
```

Thư mục trên là cấu trúc đích trong tài liệu kiến trúc, chưa phải cấu trúc mã nguồn hiện tại. Giữ prototype cũ cho tới khi các luồng thay thế có kiểm thử hồi quy.

## 8. Quyết định và đánh đổi

Liên kết đến `DECISIONS.md`. Ghi rõ lý do chọn, phương án khác đã cân nhắc và hạn chế còn lại.
