# PROGRESS — Tiến độ triển khai Hanoi City OS

> Cập nhật: 2026-12-04. Tài liệu này tổng hợp trạng thái thực tế của mã nguồn so với bộ đặc tả trong `docs/project-guide/`. Nguyên tắc: chỉ ghi "đã làm" những gì có code và test chứng minh; mọi tham số U/placeholder giữ nguyên nhãn chưa kiểm chứng.

## 1. Bối cảnh quyết định

- **DEC-003 (Accepted):** thay lớp ứng dụng bằng Express/Vite + MongoDB/Mongoose, **giữ lõi mô phỏng Python** hiện có. Không Docker, không Redis.
- Kiến trúc City OS đầy đủ (đa dịch vụ, P0–P13 trong `PLAN.md`) là **kiến trúc đích**, chưa phải hiện trạng. Prototype hiện tại là "local full-stack" mô phỏng dữ liệu tổng hợp.

## 2. Đã triển khai (có code + test)

### 2.1. Ứng dụng web (`frontend/web`)

- SPA Vite + React 19 + TypeScript + React Router 8; đăng nhập/đăng ký; `AuthContext` giữ phiên; Redux Toolkit/RTK Query cho dữ liệu máy chủ.
- Các màn hình: đăng nhập, đăng ký, dashboard, network/basin, danh sách/tạo/sửa/chi tiết kịch bản, lịch sử và chi tiết lượt chạy (replay, so sánh), admin users/audit. Responsive (đã kiểm 360/768/1280 px).

### 2.2. API (`backend/api`)

- Express 5 + TypeScript; MongoDB/Mongoose với 5 collection có quan hệ ObjectId: `User`, `AuthSession`, `Scenario`, `SimulationRun`, `AuditEvent`.
- Phiên opaque (token ngẫu nhiên, lưu SHA-256 hash, TTL index), cookie HttpOnly, CSRF same-origin, rate limit, RBAC `viewer`/`analyst`/`admin`, lỗi problem+json.
- Cầu nối loopback có token tới Python simulator (`simulatorClient.ts`); không lộ token ra frontend.

### 2.3. Engine mô phỏng (`backend/python`)

| Thành phần | Trạng thái |
|---|---|
| CTM (Cell Transmission Model, Godunov) cho hành lang giao thông tổng hợp | Đã có, có test |
| Topology mạng lưới CTM (không chỉ tuyến tính), capacity/speed factor schedule, receiving gate | Đã có |
| SCS-CN runoff (mưa → dòng chảy mặt), kể cả hỗn hợp CN | Đã có, có test |
| Mưa IDF alternating-block | Đã có, có test |
| Flood-lite: lưu vực D8 tổng hợp, kho chứa–tràn, định tuyến Manning có CFL, cân bằng khối lượng | Đã có, có test |
| Manning ống đầy, công suất bơm `P = ρgHQ/η`, trạm bơm hysteresis on/off | Đã có, có test |
| MOD-IMP: đường cong độ sâu → hệ số tác động theo nhóm xe (PCU), lọc hysteresis bất đối xứng, ánh xạ ô thủy văn → cạnh đường | Đã có, có test; **tham số unverified_placeholder** |
| Replay tất định (dataset hash + code hash), so sánh hai run | Đã có, có test |
| Prototype cũ: HTTP server + auth SQLite/InMemory (chế độ standalone `python backend/python/server.py`) | Giữ lại để bảo toàn test |

### 2.4. Kiểm thử hiện có

- `npm run build`: pass (API + SPA). `npm test`: 1 integration suite pass trên MongoDB (DB `*_test` ngẫu nhiên).
- Python: **59 tests pass** (`backend/python/tests/`).

## 3. Chưa làm / không làm (theo đặc tả)

### 3.1. Hạ tầng và vận hành

- Chưa: Redis, WebSocket `/ws`, TLS/reverse proxy, deploy Internet, migration/backup policy, email verification/password reset, Docker Compose, CI pipeline.
- Chưa: các service City OS đích (`svc-api` NestJS, `svc-ingest`, `svc-sim`, `svc-cortex`), MySQL `hcos_core`/`hcos_ingest`, event bus Redis Streams, OS shell Next.js.

### 3.2. Dữ liệu

- Toàn bộ mạng đường, lưu vực, mưa là **synthetic**; `data/source_inventory.json` ghi các nguồn thật (OSM, thời tiết, DEM, dân số, mưa thiết kế, quan trắc) ở trạng thái `U / VERIFY-BEFORE-USE` — chưa tải dữ liệu thật.
- Asset địa hình STL/OBJ không commit vì bản quyền phân phối; viewer 3D chưa có trong SPA.

### 3.3. Pha P0–P13 (`PLAN.md`)

| Pha | Trạng thái |
|---|---|
| P0 Khởi động/đo đạc | Một phần: `docs/spec/toolchain-environment-probe.md` (P0-DEV-01) và `docs/spec/data/source-inventory.md` (P0-DAT-01) đã có; còn P0-ARC, P0-DEV-02/03/04, P0-QA |
| P1 Nền tảng (G0) | Chưa theo đặc tả (không compose, không bus, không CI); prototype Express/Mongo hiện tại là hướng khác theo DEC-003 |
| P2–P13 | Chưa triển khai theo task matrix; lõi mô phỏng hiện có chỉ tương đương **một phần nhỏ** của P2/P3 |

## 4. Tiến độ phần toán học và vật lý

Đối chiếu `docs/project-guide/02_MATH_AND_PHYSICS.md` (đặc tả) với code trong `backend/python/`:

| § | Mô hình theo đặc tả | Trong code | Ghi chú |
|---|---|---|---|
| §1 | Ký hiệu, đơn vị SI, quy ước số | Một phần | Đơn vị nhất quán trong code; chưa có bảng ký hiệu toàn cục như đặc tả |
| §2 | Hệ động lực hỗn hợp, multirate, ngân sách sai số | **Chưa** | Prototype dùng bước cố định 5 s, không có multirate/RK |
| §3.3 | CTM Godunov + ổn định CFL | **Đã** | `simulator.py`; có kiểm tra CFL/topology |
| §3.4 | Nút giao: hợp lưu/phân lưu/điều khiển | Một phần | Topology mạng có; chưa đầy đủ mô hình nút giao tín hiệu |
| §3.6 | PCU, xe máy | **Đã (một phần)** | Nhóm xe 2W/CAR/HV với PCU trong `impact.py` |
| §3.7 | Vi mô IDM + MOBIL | **Chưa** | – |
| §3.8 | Mô hình nhu cầu đi lại | **Chưa** | Chỉ có demand đơn giản + hệ số keyed theo seed |
| §3.9 | Đại lượng dẫn xuất (vận tốc, lưu lượng) | **Đã (một phần)** | Tốc độ trung bình theo cell/link, flow |
| §4 | Wardrop, BPR, UE vs SO, Price of Anarchy, bộ trò chơi | **Chưa** | – |
| §5 | Tín hiệu: Webster, max-pressure, sóng xanh | **Chưa** | – |
| §6 | Metro: dwell, M/M/c, logit chuyển phương thức, MILP | **Chưa** | – |
| §7.2 | Cưỡng bức mưa | **Đã (một phần)** | IDF alternating-block; chưa có các dạng mưa khác của MOD-WX |
| §7.3 | SCS-CN mưa → dòng chảy | **Đã** | `hydrology.py`, có mixed CN |
| §7.4 | Flood-lite kho chứa–tràn–chuyển động học | **Đã** | `run_flood_lite`, cân bằng khối lượng, CFL |
| §7.5 | Ngập khuếch tán 2D, thích nghi Δt | **Chưa** | – |
| §7.6 | Manning thoát nước + trạm bơm | **Đã** | `full_pipe_manning_flow`, `pump_power_w`, hysteresis |
| §7.7 | Ánh xạ ô thủy văn → cạnh mạng | **Đã (synthetic)** | `impact.py` trọng số tổng hợp |
| §7.8 | Streeter–Phelps chất lượng nước | **Chưa** | – |
| §8.2–8.3 | Đường cong độ sâu → hệ số, hysteresis | **Đã** | `impact.py`; **unverified placeholder** |
| §8.4–8.6 | Cascade Motter–Lai, chỉ số Rc, hazard→impact | **Chưa** | – |
| §9 | Lưới điện DC, PTDF/LODF, pin Li-ion | **Chưa** (T2/P10) | – |
| §10 | Chất lượng không khí (plume Gauss, NO–NO₂–O₃, AQI) | **Chưa** (T2/P10) | – |
| §11 | Tối ưu hóa: PID, SPSA/Nelder–Mead, MPC, ε-constraint, NSGA-II | **Chưa** | – |
| §12 | VVUQ, kiểm chứng/nghiệm số, GEH/RMSE, Monte Carlo, đồng hóa | **Chưa** | Hiện chỉ có replay hash + so sánh run, chưa phải bộ validation |
| §13 | Bất biến INV-01…20 và cổng chấp nhận | **Chưa** | – |
| §14 | Toán Cortex/AI: R-GCN, LinUCB, CMDP/CPO, shield, conformal, OOD | **Chưa** (P7) | – |
| §15 | Phục hồi Bruneau, percolation, k-core, SI/SIR, viability | **Chưa** | – |
| §16 | Danh mục thuật toán / bài toán mở | Tham chiếu | – |

**Kết luận toán-lý:** khoảng **10/26 mục mô hình** của đặc tả đã có triển khai ở mức prototype (CTM, SCS-CN, IDF, Flood-lite, Manning/bơm, impact hysteresis). Tất cả đều trên **dữ liệu và tham số synthetic**, chưa hiệu chuẩn, chưa có bất biến INV-* hay bộ kiểm chứng VVUQ của đặc tả. Phần lớn đặc tả (game theory, tín hiệu, metro, điện, không khí, tối ưu, AI, resilience, sector packs P11–P13) **chưa bắt đầu triển khai**.

## 5. Việc tiếp theo hợp lý

1. Chốt phạm vi: tiếp tục prototype theo DEC-003 hay quay lại lộ trình P0–P13 của `PLAN.md`.
2. Nếu giữ prototype: hiệu chuẩn/ghi nhãn tham số U, bổ sung kiểm thử bất biến tối thiểu (bảo toàn khối lượng CTM/Flood-lite đã có một phần), viewer bản đồ.
3. Nếu đi theo đặc tả: bắt đầu P0 (SPEC_LOCK, đo máy tham chiếu, CI khung) rồi P1/G0.
