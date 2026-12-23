# GIẢI THÍCH DỰ ÁN HANOI CITY OS — TỪ A ĐẾN Z

> **Mục tiêu tài liệu:** giúp người mới tiếp cận hiểu được khoảng 90–100% cấu trúc, luồng chạy, trách nhiệm của từng tầng, từng file nguồn và các hàm được khai báo trong codebase snapshot ngày **06/12/2026**. Đây là bản đồ đọc mã và giải thích kiến trúc; nó không thay thế việc đọc implementation của từng hàm khi cần sửa thuật toán hoặc điều tra bug.
>
> **Nguồn sự thật:** thư mục code trong repository, `README.md`, `docs/API.md`, `docs/OPERATIONS.md`, `docs/BAO_CAO_DO_AN.md` và chính tài liệu này.
>
> **Cập nhật 07/12/2026:** tài liệu đã được đồng bộ với tiến độ mới nhất — (a) merge bản sửa lỗi đã audit từ `simulation-core/temp/` vào core: `urban_flood2d.py` (4 bug), `swe2d.py` (B5 volume ledger + `breach_span`), `signals.py` (sóng xanh hai chiều, `cycle_sweep`), `metro.py` (logit shares, line cascade), `waterquality.py`, module mới `rainfall.py` (IDF/IDW/SCS-CN helpers); `_analysis_signals` nhận thêm `reverse_speed_mps`/`forward_priority`/`cycle_sweep_s`. (b) `Globe3DPage.tsx` viết lại scene: bản đồ thống nhất (đô thị–sông/đê–đồng bằng ngập), stage trống tới khi chạy mô phỏng, thành phố trên đồng bằng, sóng sông, chọn cấp độ vỡ đê (`breach_span` 3/5/7), phát snapshot theo thời gian, mặt nước dâng theo `max_depth_m`, dark/light theme. (c) Backend: CSRF chấp nhận same-origin theo Host header, `ensureAdminAccount` tự seed admin mặc định khi boot (username `admin`), login nhận email hoặc username. (d) `BAO_CAO_DO_AN.md` có mục 6.12 kiểm kê độ phủ lõi toán–lý (~70% spec §2–§15) kèm sơ đồ trong `docs/assets/`. Các đặc tả gốc (`docs/project-guide/*`), `HANDOFF.md`, `docs/PROGRESS.md`, `CHANGES_2026-12-06.md`, `docs/archive/*`, `docs/spec/*` và các bản trùng/lưu trữ đã được **di chuyển ra ngoài dự án** tại `../_hanoi-city-os-archive/` (giữ nguyên cấu trúc thư mục) — chỉ dùng làm tài liệu tham khảo lịch sử. Khi tài liệu mô tả khác code, ưu tiên code đang chạy và test hiện hành; khi code không đủ bằng chứng, tài liệu ghi rõ prototype/assumption/unknown.

## Mục lục nhanh

1. [Dự án là gì?](#1-dự-án-là-gì)
2. [Cách đọc dự án theo đúng thứ tự](#2-cách-đọc-dự-án-theo-đúng-thứ-tự)
3. [Kiến trúc tổng thể](#3-kiến-trúc-tổng-thể)
4. [Cách cài và khởi động](#4-cách-cài-và-khởi-động)
5. [Các luồng hoạt động đầu-cuối](#5-các-luồng-hoạt-động-đầu-cuối)
6. [Lõi mô phỏng toán–lý](#6-lõi-mô-phỏng-toánlý)
7. [Analysis API và 35 module](#7-analysis-api-và-35-module)
8. [SWE-2D và cách lên 3D](#8-swe-2d-và-cách-lên-3d)
9. [API, dữ liệu và bảo mật](#9-api-dữ-liệu-và-bảo-mật)
10. [Frontend: từng màn hình và component](#10-frontend-từng-màn-hình-và-component)
11. [Backend Express: từng file và hàm](#11-backend-express-từng-file-và-hàm)
12. [Python engine: từng file và từng hàm](#12-python-engine-từng-file-và-từng-hàm)
13. [Dữ liệu, test và tài liệu](#13-dữ-liệu-test-và-tài-liệu)
14. [Sửa một tính năng ở đâu?](#14-sửa-một-tính-năng-ở-đâu)
15. [Giới hạn và những điều không được suy diễn](#15-giới-hạn-và-những-điều-không-được-suy-diễn)
16. [Thuật ngữ](#16-thuật-ngữ)
17. [Sơ đồ chi tiết](#17-sơ-đồ-chi-tiết)

---

## 1. Dự án là gì?

**Hanoi City OS** là prototype web full-stack mô phỏng và phân tích một số hệ thống đô thị: dòng xe trên mạng đường tổng hợp, mưa–dòng chảy mặt–ngập trên các lưới mô hình, cùng các module phân tích giao thông, metro, năng lượng, không khí, chất lượng nước, resilience và tối ưu hóa.

Đây **không phải** hệ thống điều khiển đô thị thật, không phải digital twin đã hiệu chuẩn và không phải bản đồ Hà Nội được georeference. Input mạng đường/lưu vực/cảnh demo là synthetic; nhiều tham số còn nhãn U (unverified/uncalibrated). Viewer 3D là cách nhìn trạng thái solver, không phải một solver vật lý độc lập.

### 1.1. Sản phẩm có bốn nhóm năng lực

| Nhóm | Người dùng làm gì | Code chính |
|---|---|---|
| Quản lý kịch bản | Tạo/sửa kịch bản: nhu cầu, thời lượng, seed, đóng đường, mưa, CN, bơm, lựa chọn coupling | `ScenarioEditorPage.tsx`, `scenarioRoutes.ts`, `contracts.py` |
| Mô phỏng chuẩn | Chạy CTM và Flood-lite, nhận KPI/time series/per-cell snapshots, lưu/replay/compare | `simulator.py`, `hydrology.py`, `simulationRoutes.ts` |
| Phân tích mở rộng | Chọn module toán–lý riêng và tham số để phân tích | `AnalysisPage.tsx`, `analysisRoutes.ts`, `analysis.py` |
| Trực quan 3D | Một bản đồ thống nhất: đô thị–CTM phía bắc, sông+đê giữa, đồng bằng ngập SWE-2D phía nam; stage trống tới khi chạy; vỡ đê theo cấp độ, sóng sông, playback theo thời gian, flood sheet dâng theo `max_depth_m` | `Globe3DPage.tsx`, Three.js |

### 1.2. Ba ý cần nhớ ngay

1. **Python là nơi tính toán.** Express không tự tính CTM/SWE; nó xác thực, phân quyền, gọi Python và lưu kết quả.
2. **Mô phỏng mặc định khác Analysis.** `run_scenario()` chạy CTM + Flood-lite. `run_analysis()` chạy baseline scenario trước rồi dispatch module; chọn `swe2d` không có nghĩa SWE-2D đã được ghép vào CTM.
3. **Hiển thị 3D không đồng nghĩa địa lý thật.** Grid được vẽ theo kích thước/đơn vị/row-major index; nếu chưa có DEM/CRS thì đó là cảnh tổng hợp.

---

## 2. Cách đọc dự án theo đúng thứ tự

Đừng bắt đầu bằng việc đọc toàn bộ 45 module Python theo alphabet. Hãy đọc theo dependency và luồng runtime:

| Thứ tự | File | Vì sao cần đọc |
|---:|---|---|
| 1 | `README.md`, `docs/BAO_CAO_DO_AN.md` | Phạm vi hiện tại, lệnh chạy, các giới hạn được xác nhận |
| 2 | `../_hanoi-city-os-archive/docs/project-guide/DECISIONS.md` *(đã lưu trữ)* | Vì sao stack hiện tại là Express + React + Python + MongoDB |
| 3 | `scripts/dev.mjs` | Hiểu ba tiến trình khởi chạy, loopback port và token nội bộ |
| 4 | `backend/api/src/index.ts`, `app.ts` | Cách Express khởi động và gắn route/middleware |
| 5 | `backend/api/src/services/simulatorClient.ts` | Hiểu API gọi Python như thế nào và kiểm tra response ra sao |
| 6 | `simulation-core/server.py` | Hiểu internal HTTP contract nhận request và dispatch mô phỏng |
| 7 | `simulation-core/contracts.py`, `simulator.py` | Hiểu validate input và luồng run mặc định |
| 8 | `simulation-core/hydrology.py`, `impact.py` | Hiểu mưa, runoff, basin, drainage, pump và tác động lên link |
| 9 | `simulation-core/analysis.py` | Hiểu 35 module analysis và các nhánh solver tách riêng |
| 10 | `simulation-core/swe2d.py`, `urban_flood2d.py` | Hiểu hai solver ngập 2D và ranh giới validity |
| 11 | `frontend/web/src/App.tsx`, `api.ts`, `Globe3DPage.tsx` | Hiểu UI và cách kết quả được đưa lên 3D |
| 12 | `../_hanoi-city-os-archive/docs/project-guide/02_MATH_AND_PHYSICS.md`, `MATH_AND_PHYSICS.md` *(đã lưu trữ)* | Đọc đặc tả toán–lý trước khi sửa công thức/đơn vị |
| 13 | `../_hanoi-city-os-archive/backend/python/tests/`, `../_hanoi-city-os-archive/backend/api/test/` *(đã lưu trữ)* | Bằng chứng kiểm chứng lịch sử — test không còn trong source |

### 2.1. Đọc theo câu hỏi

- “Web chạy ở đâu?” → `scripts/dev.mjs`, `frontend/web/vite.config.ts`, `backend/api/src/index.ts`.
- “Bấm Run thì xảy ra gì?” → `ScenarioDetailPage` → RTK Query `createRun` → `simulationRoutes` → `simulatorClient` → `server.py` → `simulator.run_scenario`.
- “Xe chạy theo công thức nào?” → `simulator.py` + `02_MATH_AND_PHYSICS.md` §2–3.
- “Ngập chạy theo công thức nào?” → mô phỏng chính: `hydrology.py`; analysis terrain-aware: `urban_flood2d.py` hoặc `swe2d.py`.
- “Tại sao nước/xe hiển thị như vậy?” → `Globe3DPage.tsx`, kiểm tra mapping và timestamp.
- “Tham số có đáng tin không?” → `source_inventory.json`, output `validity` và nhãn U (bảng trạng thái chi tiết xem `BAO_CAO_DO_AN.md` Ch. 7–8).

---

## 3. Kiến trúc tổng thể

```mermaid
flowchart TB
    subgraph BROWSER["Browser — frontend/web (Vite + React 19)"]
        SPA["SPA 12 trang<br/>RTK Query + Redux Toolkit"]
        GL["Globe3DPage.tsx<br/>Three.js viewer"]
        WSC["runEvents.ts<br/>WebSocket client"]
    end
    subgraph API["backend/api — Express 5 + TS"]
        MW["middleware: sameOrigin · auth · RBAC · rateLimit"]
        RTR["routes: auth · scenario · simulation · analysis · data · admin"]
        SVC["services: authService · simulatorClient · auditService"]
    end
    subgraph ENG["simulation-core — engine"]
        SRV["server.py — internal HTTP + token"]
        CORE["simulator.py · hydrology.py · impact.py"]
        ANA["analysis.py — 35 module"]
    end
    DB[("MongoDB<br/>User · AuthSession · Scenario<br/>SimulationRun · AuditEvent")]
    RD[("Redis pub/sub<br/>tùy chọn")]
    SPA & GL & WSC --> MW --> RTR --> SVC
    SVC --> DB
    SVC -->|"loopback HTTP + Bearer token"| SRV
    SRV --> CORE & ANA
    SVC -.->|"REDIS_URL"| RD
```

### 3.1. Tầng trình duyệt — `frontend/web`

React SPA chạy bằng Vite. React Router chọn trang; AuthContext giữ user/session; RTK Query gọi REST và quản lý cache; Redux Toolkit giữ store và scenario draft; Three.js dựng viewer 3D. Browser **không gọi trực tiếp** Python engine và không biết token nội bộ.

### 3.2. Tầng API — `backend/api`

Express 5 + TypeScript làm cổng ứng dụng. Công việc của nó:
- xác thực cookie/session;
- RBAC và ownership check;
- validate request một lần ở biên web;
- gọi Python qua simulator client nội bộ;
- lưu Scenario/SimulationRun/AuditEvent trong MongoDB;
- phát lifecycle event qua WebSocket;
- trả JSON và lỗi chuẩn hóa.

### 3.3. Tầng tính toán — `simulation-core`

Python là computational source of truth. Nhóm mô-đun:
- `simulator.py`: core CTM và baseline/alternative run;
- `hydrology.py`: SCS-CN và Flood-lite;
- `impact.py`: mapping depth → road capacity/speed factor;
- `analysis.py`: module registry và Analysis handlers;
- `swe2d.py`, `urban_flood2d.py`, `shallowwater.py`, `shallowwater2d.py`, `flood2d.py`, `rainfall.py`: các solver/benchmark nước và helper mưa (IDF/IDW/SCS-CN);
- các module phân tích thêm: demand, assignment, metro, signals, power, air quality, chemistry, games, optimization, resilience, UQ, AI/safety.

### 3.4. Persistence

MongoDB/Mongoose giữ user, auth session, scenario, simulation run và audit event. Redis không phải database mô phỏng: nó chỉ là lựa chọn pub/sub để nhân bản run events nếu có nhiều Express instance. Không có Redis thì API vẫn chạy với event bus trong process.

### 3.5. Quyết định kiến trúc

`DEC-003` giữ lõi Python nhưng thay lớp ứng dụng bằng Express/Vite + MongoDB. Kiến trúc nhiều service P0–P13 ở bộ đặc tả là kiến trúc đích, không được suy ra rằng tất cả đã được xây dựng trong prototype hiện hành.

---

## 4. Cách cài và khởi động

### 4.1. Yêu cầu

- Node.js `>=24` theo `package.json`.
- Python `>=3.10`.
- MongoDB chạy và truy cập được qua `MONGODB_URI`.
- npm dependencies được cài tại root workspaces.

### 4.2. Cài đặt

```powershell
npm install
Copy-Item .env.example .env
# Mở .env, cấu hình MONGODB_URI và ALLOWED_ORIGINS
npm run dev
```

Mở `http://127.0.0.1:5173`.

### 4.3. Launcher làm gì?

`scripts/dev.mjs`:
1. xác định root repo;
2. nạp `.env` nếu tồn tại;
3. chọn cổng loopback cho Python simulator (hoặc `HCOS_SIMULATOR_PORT`); 
4. tạo `HCOS_SIMULATOR_TOKEN` ngẫu nhiên nếu chưa cấu hình;
5. truyền cùng URL/token cho API và Python;
6. bật `HCOS_SIMULATOR_ONLY=true` để Python chỉ cung cấp internal endpoints;
7. spawn ba child processes: Python server, Express (`tsx watch`) và Vite;
8. nếu một tiến trình lỗi hoặc user Ctrl+C/SIGTERM, dừng các tiến trình còn lại.

Mặc định: Vite `5173`, Express `4000`, Python simulator cổng loopback được cấp động. MongoDB phải chạy sẵn, không được launcher tự khởi động.

### 4.4. Tạo admin đầu tiên

```powershell
$env:ADMIN_EMAIL="admin@example.com"
$env:ADMIN_PASSWORD="<strong-password>"
npm run db:seed-admin
```

Đăng ký public luôn được gán role `viewer` (chỉ xem); admin cấp `analyst`. Client không thể tự gửi role.

### 4.5. Các lệnh kiểm tra

```powershell
npm run build
npm run typecheck
python -m compileall -q simulation-core
```

> **Cập nhật:** toàn bộ test suite (`backend/python/tests/` — 254 tests, `backend/api/test/` — API integration) đã được **di chuyển ra ngoài dự án** tại `../_hanoi-city-os-archive/backend/` và gỡ khỏi `package.json` scripts. Để chạy lại test, copy thư mục test về vị trí cũ hoặc chạy trực tiếp trong archive. Kết quả "254/254 pass" trong tài liệu là bằng chứng của snapshot trước khi dọn dẹp.

---

## 5. Các luồng hoạt động đầu-cuối

### 5.1. Luồng đăng nhập

1. `AuthPage.tsx` thu email/password.
2. `AuthContext` gọi RTK Query mutation `login` hoặc `register`.
3. Browser gửi request same-origin tới Express `/api/v1/auth/...`, cookie được nhận qua `credentials: include`.
4. Express `authRoutes.ts` áp rate limiter và gọi `authService.ts`.
5. `authService.ts` kiểm tra credentials; password hash bằng bcrypt; session token là chuỗi opaque ngẫu nhiên.
6. Mongo lưu SHA-256 hash của session token, không lưu token nguyên bản; API trả cookie `HttpOnly`, `SameSite=Strict` theo cấu hình.
7. `AuthContext` gọi `/auth/me` ở các lần khởi tạo để khôi phục user.

### 5.2. Luồng tạo scenario

1. Người dùng nhập demand, duration, seed, rainfall, Curve Number, option bơm/coupling… trong `ScenarioEditorPage`.
2. `scenarioDraftSlice` giữ bản nháp (đặc biệt khi điều hướng trong editor).
3. `api.ts` gọi `POST /scenarios`.
4. `scenarioRoutes.ts` kiểm tra role analyst/admin, body chỉ chứa field cho phép và owner.
5. `scenarioValidation.ts` normalize `ScenarioInput` ở Express.
6. API gọi `engine.validate(inputs)` để Python `contracts.py` kiểm tra lần nữa.
7. `ScenarioModel` ghi vào MongoDB và `recordAudit()` ghi hành động.

### 5.3. Luồng chạy mô phỏng mặc định

```mermaid
sequenceDiagram
    actor U as Analyst (Browser)
    participant FE as SPA / RTK Query
    participant API as Express API
    participant PY as Python engine
    participant DB as MongoDB
    participant WS as WS hub /ws

    U->>FE: bấm "Chạy" trên Scenario
    FE->>API: POST /api/v1/simulations {scenarioId}
    API->>API: sameOrigin + requireAuth + requireRole(analyst+)
    API->>PY: POST /internal/v1/simulations/run (Bearer token)
    PY->>PY: validate → run_scenario()<br/>CTM 5s + Flood-lite 60s + impact?
    PY-->>API: EngineResult JSON
    API->>DB: insert SimulationRun + AuditEvent
    API->>WS: emitRunEvent(completed)
    WS-->>FE: simulation.run.completed (chủ lượt chạy, admin)
    API-->>FE: 201 + run document
    FE->>FE: invalidateTags(["Run"]) → refetch → biểu đồ
```

1. User chọn Run từ trang chi tiết/list scenario.
2. Browser gọi `POST /api/v1/simulations` với `{scenarioId}`.
3. `simulationRoutes.ts` xác thực analyst/admin và tìm scenario. Non-admin chỉ được chạy scenario của mình.
4. API phát `simulation.run.started`.
5. API gọi `SimulatorClient.run(scenario.inputs)`; request đi qua loopback kèm `X-HCOS-Simulator-Token`.
6. Python `server.py` chấp nhận internal route chỉ khi token nội bộ đúng.
7. `run_scenario()` validate đầu vào và chạy baseline + intervention theo cùng scenario/seed. Baseline CTM/Flood-lite là mô hình mặc định.
8. Python trả `EngineResult`; TypeScript bridge kiểm tra cấu trúc, finite numbers, từng cell snapshot và tổng PCU.
9. Express ghi `SimulationRun` cùng `scenarioSnapshot`, ghi audit, phát `simulation.run.completed`.
10. Browser nhận response 201 và WebSocket event. WS client thường invalidate RTK Query `Run` tags để refetch dữ liệu mới.

### 5.4. CTM chạy như thế nào?

```mermaid
flowchart LR
    D["Demand theo phút<br/>(origin queue)"] --> SEND["sending_i<br/>từ density/count hiện tại"]
    RECV["receiving_{i+1}<br/>giới hạn bởi downstream"] --> XFER{"min(sending,<br/>receiving, capacity)"}
    SEND --> XFER
    XFER --> CONS["Cập nhật count PCU<br/>(bảo toàn khối lượng)"]
    CONS --> SNAP["Ghi series + cell_states<br/>mỗi phút"]
    SNAP --> CFL{"Kiểm tra CFL<br/>dx/(v+ω·Δt)"}
    CFL -->|vi phạm| ERR["Giảm Δt / báo lỗi"]
    CFL -->|OK| NEXT["Bước tiếp theo"]
    NEXT --> SEND
```

- Mạng synthetic từ `simulation-core/data/network.json` được biến thành cell; chiều dài cell theo `CELL_LENGTH_M` (150 m trong viewer spec hiện tại), bước CTM mặc định 5 giây.
- Fundamental Diagram tam giác tạo free-flow speed, critical density, jam density, backward wave speed.
- Mỗi cell có `count` PCU, storage, lanes, λ và ω.
- `sending` của upstream và `receiving` của downstream giới hạn dòng qua mặt cell. Ở node hợp lưu/phân lưu có turning proportions/priorities và FIFO/water-filling.
- Update PCU theo conservation. Origin queue chứa nhu cầu chưa vào mạng.
- Mỗi phút ghi `series` + `cell_states[]`, nên 3D viewer dùng trạng thái thật của solver tại thời điểm đó.
- Kết thúc tính KPI, kiểm tra mass balance, provenance (code/dataset hash) và `output_sha256` để replay deterministic.

### 5.5. Flood-lite trong run mặc định

Flood-lite mô tả lưu vực nhỏ dạng graph/cell storage:
1. Rainfall profile là uniform hoặc IDF alternating-block.
2. SCS-CN chuyển rainfall thành runoff excess.
3. Nước vào các cell basin storage.
4. D8 hướng dòng xuống các cell downstream.
5. Overflow/routing sử dụng quan hệ hydraulic/Manning simplified và timestep substep.
6. Drainage/pump (nếu bật) rút thể tích; pump có trạng thái/hysteresis và công suất.
7. Mỗi phút trả `depths_m[]`, `max_depth_m`, volume terms và mass-balance error.

Không đồng nhất Flood-lite với 2D SWE solver. Flood-lite là reduced hydrology/runoff-routing; nó là flood model dùng trong `run_scenario()` mặc định.

### 5.6. Coupling Flood-lite → CTM

```mermaid
flowchart LR
    subgraph DEFAULT["run_scenario() — mặc định"]
        RAIN["Rain uniform/IDF"] --> CN["SCS-CN → runoff"]
        CN --> FL["Flood-lite<br/>storage + D8 routing + pump"]
        FL --> IMP{"couple_flood_to_traffic?"}
        IMP -->|Bật| FAC["impact.py:<br/>depth → φq, φv, passability"]
        IMP -->|Tắt| ID["factor = 1"]
        FAC --> CTM["CTM (capacity/speed<br/>điều chỉnh theo link)"]
        ID --> CTM
    end
    subgraph SEPARATE["Module Analysis riêng — không nằm trong run mặc định"]
        MR["multirate_coupling.py<br/>Flood-lite 60s ↔ CTM 12×5s xen kẽ"]
        REV["traffic→runoff proxy<br/>runoff_per_vehicle_mm (U)"]
    end
    MR -.->|"2 chiều, tùy chọn"| CTM
    REV -.-> CN
```

Khi cấu hình `couple_flood_to_traffic` bật, chuỗi độ sâu Flood-lite được đổi thành tác động link qua `impact.py` (độ sâu → `phi_q`, `phi_v`, passability, hysteresis). `simulator.py` áp các hệ số này vào capacity/speed/receiving gate của CTM. Link-cell mapping trong demo là synthetic, và các đường cong depth-impact có nhãn chưa hiệu chuẩn.

`multirate_coupling.py` là module riêng: xen kẽ Flood-lite từng 60s và CTM các bước 5s. Đây không phải chính `run_scenario()` mặc định. Chiều reverse traffic→runoff dùng proxy `runoff_per_vehicle_mm`, không có cơ sở hiệu chuẩn để coi là hiệu ứng thực.

### 5.7. Analysis hoạt động ra sao?

```mermaid
flowchart LR
    UI["/analysis page<br/>chọn modules + params"] --> API["POST /api/v1/analysis"]
    API --> VAL["validate: analyst+ · rate-limit<br/>whitelist 35 module · params ≤16KiB"]
    VAL --> RUN["run_scenario() baseline<br/>(1 lần duy nhất)"]
    RUN --> DISP{"_MODULE_FUNCS[module]<br/>dispatch từng module"}
    DISP --> OK["analyses[module] = kết quả"]
    DISP --> ERR["module_errors[module]<br/>(lỗi cô lập, không kill cả request)"]
    OK & ERR --> RESP["AnalysisResponse<br/>+ validity: synthetic_unverified"]
```

- UI `/analysis` gửi `{inputs, modules, params}`.
- Express kiểm tra analyst/admin, rate-limit 10 request/phút, whitelist module (35 tên), validate scenario và params.
- Python `run_analysis()` validate envelope, gọi `run_scenario()` baseline một lần, rồi gọi từng handler được chọn trong `_MODULE_FUNCS`.
- Mỗi module error được bắt riêng và trả trong `module_errors`, không nhất thiết làm các module khác thất bại.
- Analysis response không mặc định tạo `SimulationRun` document trong MongoDB; đây là request/response phân tích, không giống endpoint lưu run.

**Điểm dễ nhầm:** dù chỉ chọn module `swe2d`, `run_analysis()` hiện vẫn chạy baseline scenario trước khi gọi handler SWE-2D. Solver SWE-2D riêng vẫn chưa được ghép vào vòng CTM–Flood-lite của run mặc định.

---

## 6. Lõi mô phỏng toán–lý

### 6.1. Mô hình giao thông CTM/LWR

CTM là rời rạc hóa theo cell của phương trình bảo toàn lưu lượng giao thông LWR:

\[
\frac{\partial \rho}{\partial t}+\frac{\partial q(\rho)}{\partial x}=0
\]

Trong Fundamental Diagram tam giác:
- nhánh tự do: flow tăng theo density, slope tương ứng free-flow speed;
- nhánh nghẽn: flow giảm khi density vượt critical density;
- jam density đặt giới hạn storage.

Ở mặt giữa hai cell, Godunov/CTM lấy dòng thực tế theo min(sending, receiving). Vì vậy một cell không thể gửi nhiều hơn lượng xe có thể rời nó và cell sau không nhận nhiều hơn sức chứa cho phép. Điều kiện CFL đảm bảo đặc trưng không truyền qua quá một cell trong một bước rời rạc theo cấu hình.

Nguồn code: `simulator.py` → `_triangular_parameters`, `_node_flows`, `_simulate_ctm`, `_cell_state_records`, `run_scenario`.

### 6.2. Assignment và demand

- `demand.py`: gravity model tạo OD demand và Furness/IPF cân bằng tổng hàng/cột.
- `assignment.py`: BPR volume-delay, AON và MSA theo các path đã liệt kê; output UE/SO/gap tùy method.
- `games.py`, `equilibrium.py`: các khái niệm PoA, equilibrium, Stackelberg/MFG/Shapley ở các mức giản lược khác nhau.

Những module này có thể được gọi từ Analysis; không mặc định thay thế flow CTM time-step trong `run_scenario()`.

### 6.3. Mưa và runoff SCS-CN

SCS-CN dùng Curve Number để ước tính abstraction/runoff tích lũy. Với rainfall depth `P` (mm), abstraction ratio λ và retention `S` (phụ thuộc CN), cấu trúc công thức tiêu chuẩn là:

\[
S=\frac{25400}{CN}-254,\qquad I_a=\lambda S
\]

\[
Q=\begin{cases}0,&P\le I_a\\\frac{(P-I_a)^2}{P-I_a+S},&P>I_a\end{cases}
\]

Code cũng có mixed CN và phân bố rainfall IDF alternating-block theo phút. Đơn vị phải luôn kiểm tra: mưa thường mm hoặc mm/h; thể tích nước m³; cell depth m; flow m³/s.

### 6.4. Flood-lite

Flood-lite coi basin là một số cell/compartment có volume/depth, D8 route, storage/overflow. Dòng qua ống đầy và bơm là các cơ chế rút nước đơn giản. Đây là mô hình một chiều/graph theo basin cell, không phải full 2D momentum PDE.

### 6.5. MOD-IMP — độ sâu tác động lên đường

`impact.py` gom depth cell theo trọng số link-cell, dùng depth-impact curves theo nhóm xe để tính factor capacity/speed. Hysteresis và thời gian dwell tránh link bật/tắt quá nhanh quanh ngưỡng. Các parameters nhóm xe hiện vẫn unverified placeholder.

### 6.6. Urban flood 2D reduced models

`urban_flood2d.py` cung cấp local-inertial và diffusive-wave trên grid có bed elevation. Mặt nước là:

\[
\eta=z+h
\]

với `z` bed elevation, `h` water depth. Dòng qua faces phụ thuộc chênh cao mặt nước, Manning roughness, độ sâu ướt; face flux được áp theo cặp đối xứng và donor-cell limiter để không rút thể tích âm. Solver có runoff SCS-CN theo chuỗi, infiltration, drain/pipes, pumps/hysteresis và validity gate theo Froude. Đây vẫn là reduced models, không có full advective SWE momentum.

### 6.7. SWE-2D Saint-Venant depth-averaged

Trạng thái mỗi cell:

\[
U=(h,q_x,q_y)^T,\qquad q_x=hu,\quad q_y=hv
\]

Phương trình bảo toàn 2D dạng shallow-water gồm khối lượng và hai thành phần động lượng; bed source được xử lý qua hydrostatic reconstruction để giữ lake-at-rest trên địa hình không phẳng. Solver `swe2d.py` sử dụng finite-volume trên lưới chữ nhật đều, hydrostatic reconstruction (Audusse) và Rusanov flux; ma sát Manning xử lý bán ẩn; thời gian thích nghi theo CFL, có mưa, thấm, point inflow, wall/open outflow boundary và breach event. `breach_span` (số ô theo mỗi phía, mặc định 3) điều khiển độ rộng vết vỡ đê — UI cho chọn cấp độ nhỏ/vừa/lớn (3/5/7).

**Đầu ra chính:** `grid {nx, ny, dx_m, dy_m, cell_order}`, `bed_elevation_m`, `final_depths_m`, `snapshots[]` với `t_s/depths_m/velocity_x_mps/velocity_y_mps`, `ledger_m3`, `mass_balance_error`, solver diagnostics và `validity`.

`row-major-yx`: index tăng theo x trước, sau đó y; row 0 là phía nam. Nếu client đổi cách flatten/reshape (ví dụ column-major hoặc đảo trục) thì terrain và water sẽ bị đảo vị trí dù mảng vẫn đúng kích thước.

### 6.8. Khác nhau giữa năm solver nước

| File | Mô hình | Dùng cho | Không được nhầm với |
|---|---|---|---|
| `hydrology.py` | SCS-CN + D8 + storage/Manning | Run mặc định Flood-lite | SWE-2D |
| `flood2d.py` | Diffusion 2D tuyến tính | Baseline reduced | SWE Saint-Venant |
| `shallowwater.py` | Saint-Venant 1D | Benchmark/analysis | 2D terrain grid |
| `shallowwater2d.py` | Saint-Venant 2D flat-bed dam-break | Benchmark cũ | Urban flood terrain model |
| `urban_flood2d.py` | Local-inertial/diffusive-wave terrain grid | Analysis prototype | Full SWE momentum solver |
| `swe2d.py` | Saint-Venant 2D depth-averaged | Analysis terrain-aware | Full 3D Navier–Stokes hoặc đã hiệu chuẩn Hà Nội |

### 6.9. Invariants và validation

`invariants.py` kiểm tra một phần invariant: numeric finite/nonnegative, PCU boundary, event order, speed/density bounds, CFL, demand balance, run extras, Flood-lite volume balance và link factors. Không nên khẳng định đủ INV-01…20 nếu chưa kiểm tra registry/test matrix.

`metrics.py` có RMSE, MAE, bias, MAPE, NSE, GEH và OAT sensitivity. `montecarlo.py` có ensemble summaries và GCI; `mms.py` hiện áp vào bài toán nhiệt 1D, không được gọi nhầm là MMS cho SWE-2D. Test lake-at-rest/dam-break/volume balance là kiểm chứng số của SWE hiện tại, nhưng không thay validation thực địa.

---

## 7. Analysis API và 35 module

`simulation-core/analysis.py` có dictionary `_MODULE_FUNCS`; Express `analysisRoutes.ts` có whitelist độc lập. Hiện snapshot có **35 tên**, hai whitelist phải luôn đồng bộ.

### 7.1. Danh sách module theo nhóm

| Nhóm | Module name | Python file | Nội dung |
|---|---|---|---|
| Core / validation | `invariants`, `invariant_extras` | `invariants.py` | Kiểm tra các điều kiện/invariant có sẵn |
| Demand & traffic | `demand`, `assignment`, `signals`, `max_pressure`, `stackelberg`, `equilibrium`, `coupled_demand` | `demand.py`, `assignment.py`, `signals.py`, `games.py`, `equilibrium.py`, `metro.py` | OD, gán lưu lượng, tín hiệu (sóng xanh 2 chiều, `cycle_sweep`, residual 2 chiều), equilibrium và chuyển demand từ metro |
| Hydrology/flood | `flood2d`, `shallowwater`, `shallowwater2d`, `urban_flood2d`, `swe2d`, `flood_assimilation`, `pump_lp`, `multirate_coupled` | `flood2d.py`, `shallowwater.py`, `shallowwater2d.py`, `urban_flood2d.py`, `swe2d.py`, `assimilation.py`, `optimize.py`, `multirate_coupling.py` | Solver/analysis nước và điều khiển bơm/ghép hai nhịp |
| UQ/optimization | `metrics`, `monte_carlo`, `mms`, `nsga2`, `identifiability` | `metrics.py`, `montecarlo.py`, `mms.py`, `nsga2.py`, `identifiability.py`, `si.py` | Sai số, ensemble, convergence, tối ưu, nhận dạng |
| Resilience/safety | `resilience`, `sir`, `si`, `viability2d`, `shield`, `safecontrol` | `resilience.py`, `cascade.py`, `shield.py`, `si.py` | Resilience, epidemic, viability, safety logic |
| Multi-domain | `chemistry`, `power_dispatch`, `airquality`, `rgcn`, `sectorpack` | `chemistry.py`, `powergrid.py`, `airquality.py`, `rgcn.py`, `sectorpack.py` | Hóa học, điện, chất lượng khí, graph neural forward pass, SPF-lite |
| Dynamics | `assimilation`, `multirate` | `assimilation.py`, `multirate.py` | EnKF và tích phân nhiều nhịp |

> Tên module là tên endpoint/registry chứ không phải tên file. Có module chia sẻ nhiều file; một file có thể phục vụ nhiều module. `VALID_MODULES` trong Express phải khớp `_MODULE_FUNCS` trong Python.

### 7.2. Request/response

```json
{
  "inputs": { "seed": 7, "duration_minutes": 30 },
  "modules": ["swe2d", "metrics"],
  "params": { "swe2d": { "nx": 56, "ny": 56 } }
}
```

Đây chỉ là khung minh họa; actual request cần đủ trường scenario theo `ScenarioInput`/`contracts.py`. `params` có schema riêng theo từng module, do đó phải đọc handler tương ứng trong `analysis.py` trước khi tạo UI.

### 7.3. Vì sao Analysis có thể trả một phần thành công?

`run_analysis()` lặp qua list handler và bọc lỗi cho từng module. Kết quả có `modules_run`, `module_errors`, `baseline_metrics`, `analyses`, `validity`. Nếu một handler lỗi, những module khác vẫn có thể đã hoàn thành. UI phải hiển thị module-level error, không giả định toàn payload đều thành công hoặc toàn bộ thất bại.

---

## 8. SWE-2D và cách lên 3D

```mermaid
flowchart LR
    SC["Scenario inputs<br/>+ params (terrain, breach, rain…)"] --> EX["_scs_cn_excess_series_mm_per_hour<br/>→ mưa excess theo phút"]
    EX --> SIM["swe2d.run_flood_scene()<br/>Saint-Venant 2-D finite-volume"]
    SIM --> WB["Tái dựng thủy tĩnh Audusse<br/>+ thông lượng Rusanov (well-balanced)"]
    WB --> STEP["Mỗi bước: pad biên → flux 2 trục<br/>→ ma sát Manning → nguồn/mưa → CFL thích nghi"]
    STEP --> SNAP["snapshots: h, qx, qy, velocity<br/>+ sổ thể tích + breach.time_s"]
    SNAP --> OUT["grid metadata + bed_elevation<br/>+ depths theo snapshot"]
    OUT --> VIEW["Globe3DPage → InstancedMesh<br/>terrain + mặt nước"]
```

### 8.1. Từ Analysis đến Three.js

```mermaid
flowchart LR
    ANA["AnalysisResponse<br/>(module swe2d / urban_flood2d)"] --> CHK["Globe3DPage kiểm tra:<br/>nx·ny · row-major yx ·<br/>độ dài mảng depth/bed"]
    CHK --> GEO["buildUrbanFloodLayout:<br/>InstancedMesh đáy theo bed_elevation<br/>+ mesh nước theo depths_m[k]"]
    GEO --> SYNC["Đồng bộ bắt buộc:<br/>dx:dy · row-major · cùng hệ số đứng<br/>terrain 2.4 đv/m · water exaggeration 40×"]
    SYNC --> SLIDER["Snapshot slider → applyUrbanFloodFrame()<br/>chọn depths_m[k] theo thời gian"]
```

1. `analysis.py::_analysis_swe2d` lấy input scenario và params, sinh rainfall excess per-minute qua helper SCS-CN.
2. Handler gọi `swe2d.run_flood_scene(...)`.
3. `swe2d.py` trả lưới physical coordinates metadata, bed, depth cuối, snapshots, velocity, ledger và validity.
4. `analysisRoutes.ts` chỉ cho phép module name trong whitelist, Express `SimulatorClient.analysis()` chuyển request internal.
5. Frontend `Globe3DPage.tsx` nhận `AnalysisResponse`; `buildUrbanFloodLayout()` xác nhận `nx*ny`, cell order, chiều dài mảng và dựng `InstancedMesh` terrain/water.
6. `applyUrbanFloodFrame()` áp `depths_m` của snapshot được chọn theo thời gian và dùng bed elevation để xác định cao độ mặt nước.

### 8.2. Những yếu tố bắt buộc đồng bộ

| Trường | Ý nghĩa | Bug nếu sai |
|---|---|---|
| `nx`, `ny` | Kích thước lưới | Index vượt phạm vi hoặc thiếu ô |
| `dx_m`, `dy_m` | Kích thước cell theo mét | Tỉ lệ hình học 3D sai |
| `cell_order` | `row-major-yx` | Terrain/water bị xoay/đảo |
| `bed_elevation_m[i]` | Cao độ nền ô i | Mặt đất sai độ cao |
| `depths_m[i]` | Độ sâu nước ô i | Nước không nằm đúng terrain |
| `t_s` | Thời gian snapshot | Timeline bị lệch |
| vertical scale | Chuyển mét thành world units | Mặt nước bị phóng đại/sụt sai |

### 8.3. Hiểu `Globe3DPage.tsx`

- `buildBaseGround()` chỉ tạo mặt đất trống + lưới — scene mặc định không còn model thành phố/sông/đê thủ công; mọi nội dung chỉ xuất hiện sau khi chạy mô phỏng.
- `buildTrafficLayout()` tạo corridor CTM phía bắc và một mesh cho từng cell; marker dùng occupancy, không đại diện trajectory từng xe. Group này chỉ hiện sau `runLive()`.
- `applyTrafficSnapshot()` lấy `cell_states` đúng timestamp để set màu/số marker theo density/speed/occupancy.
- `buildBasinLayout()` tạo nền/nước từng ô Flood-lite phía nam; chỉ hiện sau run.
- `buildUrbanFloodLayout()` tạo **một bản đồ thống nhất**: mặt đất ~920 đơn vị, lưới SWE-2D trải ~400 đơn vị ở giữa, sông+đê solver (ẩn river/dike thủ công khi SWE hiển thị — chỉ 1 con sông), **thành phố procedural ~42 tòa nhà** đặt theo `bed_elevation`, đợt **sóng sông** chạy dọc lòng sông uốn lượn và tăng cường sau breach (`waveBoost`).
- `applyUrbanFloodFrame()` cập nhật chiều cao/visibility từ `depths_m` snapshot và metadata loại ô (terrain/water/building/river wave).
- `runLive()` gọi run mặc định CTM + Flood-lite (không còn tự chạy khi mở trang).
- `runUrbanFlood2D()` gọi Analysis riêng cho `urban_flood2d` hoặc `swe2d`, kèm tham số `breach_span` chọn qua UI "Cấp độ vỡ đê".
- Playback: snapshot tự phát theo `t_s` (có nút phát/tạm dừng), camera glide bằng animejs, **flood sheet** toàn cảnh dâng/rút theo `max_depth_m` từng phút, opacity "thở" trong render loop.

**Điều không được suy diễn:** cảnh procedural không có tọa độ địa lý thực; nó không phải 3D model Hà Nội. Phần đất có thể dùng synthetic terrain; nếu `bed_elevation_m` phẳng hoặc không có DEM thì không thể hiện địa hình thực. Viewer chỉ diễn họa output solver đã trả về.

---

## 9. API, dữ liệu và bảo mật

### 9.1. REST endpoint quan trọng

| Method | Endpoint | Công việc |
|---|---|---|
| GET | `/api/v1/health` | Health MongoDB + simulator + optional Redis |
| POST | `/api/v1/auth/register` | Tạo viewer + session |
| POST | `/api/v1/auth/login` | Đăng nhập |
| GET | `/api/v1/auth/me` | Lấy user hiện tại |
| POST | `/api/v1/auth/logout` | Revoke session và clear cookie |
| GET | `/api/v1/network`, `/basin`, `/contracts` | Dữ liệu cấu hình từ Python |
| GET/POST | `/api/v1/scenarios` | List/create scenario |
| GET/PATCH/DELETE | `/api/v1/scenarios/:id` | Detail/update/delete scenario |
| POST | `/api/v1/simulations/validate` | Validate đầu vào trước run |
| POST | `/api/v1/simulations` | Chạy scenario và lưu run |
| GET | `/api/v1/simulations` | List run |
| GET | `/api/v1/simulations/:id` | Chi tiết run |
| GET | `/api/v1/simulations/compare?base=&alt=` | So sánh run |
| POST | `/api/v1/simulations/:id/replay` | Chạy lại scenario snapshot và so hash |
| POST | `/api/v1/analysis` | Chạy module analysis không tạo SimulationRun record |
| GET/PATCH | `/api/v1/admin/...` | User role/audit cho admin |
| WS | `/ws` | Event lifecycle simulation |

### 9.2. Mongo collections

- `User`: email, password hash, role, profile/meta.
- `AuthSession`: hash token, user reference, TTL expiry.
- `Scenario`: name/description, ownerId, normalized inputs.
- `SimulationRun`: ownerId, scenarioId, scenario snapshot, EngineResult.
- `AuditEvent`: actor/action/target/timestamp.

Quan hệ chính: User 1–* AuthSession, Scenario, SimulationRun, AuditEvent; Scenario 1–* SimulationRun.

### 9.3. Security boundary

- Cookie auth dùng HttpOnly/SameSite; token không được giữ trong localStorage và không gửi frontend.
- Session DB lưu SHA-256 token digest, không lưu raw token.
- Same-origin/CSRF gate áp mutation request.
- Server-side `requireAuth`/`requireRole`; UI route guard chỉ là UX, không phải cơ chế bảo mật đủ.
- Ownership kiểm tra bởi query/service; biết ObjectId không đồng nghĩa có quyền.
- Simulator nội bộ chỉ loopback + token header; không expose token trong biến `VITE_*`.
- Redis chỉ optional event fan-out.

---

## 10. Frontend: từng màn hình và component

### 10.1. Route map

| Path | Component | Chức năng |
|---|---|---|
| `/login`, `/register` | `AuthPage` | Đăng nhập/đăng ký |
| `/` | `DashboardPage` | Tổng quan |
| `/network` | `NetworkPage` | Mạng/basin |
| `/scenarios` | `ScenariosPage` | Danh sách scenario |
| `/scenarios/new` | `ScenarioEditorPage` | Tạo scenario |
| `/scenarios/:id` | `ScenarioDetailPage` | Chi tiết và Run/Delete |
| `/scenarios/:id/edit` | `ScenarioEditorPage` | Sửa scenario |
| `/runs` | `RunsPage` | Lịch sử run |
| `/runs/:id` | `RunDetailPage` | KPI, replay, tải kết quả |
| `/analysis` | `AnalysisPage` | Chạy module toán–lý |
| `/globe3d` | `Globe3DPage` | Viewer 3D |
| `/admin/users` | `AdminPage` | Quản trị user/role |
| `*` | `NotFoundPage` | Fallback |

### 10.2. State management

- RTK Query `api.ts` lưu server state/caching; tagTypes Auth, Scenario, Run, Admin.
- `AuthContext` lưu user/session state phía React.
- `scenarioDraftSlice` giữ form draft, không thay thế dữ liệu đã persisted trong Mongo.
- `runEvents.ts` nhận WS event; AppShell invalidate run cache thay vì copy một bản server state khác.
- `Ui.tsx` cung cấp building blocks trực quan và formatting.

### 10.3. Frontend function catalogue

Bảng này liệt kê component, declaration có tên và callback quan trọng được dùng trong luồng chính. Các anonymous closure/inline JSX callback không được tách thành từng dòng riêng; khi sửa chúng, lần theo component ở file nguồn.

| File | Hàm/component | Vai trò |
|---|---|---|
| `App.tsx` | `ProtectedRoutes` | Chờ auth load, redirect nếu chưa login |
| `App.tsx` | `AdminOnly` | Guard giao diện admin |
| `App.tsx` | `App` | Router cho mọi trang |
| `AuthContext.tsx` | `AuthProvider` | Lấy `/auth/me`, cung cấp `signIn/signUp/signOut` |
| `AuthContext.tsx` | `useAuth` | Hook truy cập auth context |
| `AppShell.tsx` | `AppShell` | Navigation, layout, subscribe run events |
| `AppShell.tsx` | `logout` | Gọi logout mutation và kết thúc phiên ở UI |
| `Ui.tsx` | `parseViNumber` | Parse chuỗi số có format Việt Nam |
| `Ui.tsx` | `PageHeading` | Heading thống nhất |
| `Ui.tsx` | `MetricCard` | KPI card |
| `Ui.tsx` | `Notice` | Notice/error/status block |
| `Ui.tsx` | `LoadingScreen` | Loading state |
| `Ui.tsx` | `EmptyState` | Empty state |
| `Ui.tsx` | `DataState` | Trạng thái data/error/empty |
| `Ui.tsx` | `LineChart` | SVG line chart cho series theo phút |
| `Ui.tsx` | `formatNumber` | Format number theo locale/digits |
| `animate.ts` | `prefersReducedMotion` | Kiểm tra setting giảm chuyển động |
| `animate.ts` | `pageTimeline`, `revealOnScroll`, `headingReveal`, `navSettle` | Hiệu ứng xuất hiện khi tải trang/scroll |
| `animate.ts` | `scrollProgress` | Cập nhật thanh tiến độ cuộn |
| `animate.ts` | `springIn`, `staggerEntrance`, `popIn` | Hiệu ứng vào màn hình |
| `animate.ts` | `drawLine`, `countUp` | Vẽ line chart và đếm số KPI |
| `animate.ts` | `floatLoop`, `pulseLoop` | Hiệu ứng lặp nhẹ cho illustration |
| `errors.ts` | `errorMessage` | Parse lỗi backend thân thiện |
| `runEvents.ts` | `wsUrl` | Tạo URL WebSocket từ location |
| `runEvents.ts` | `connect` | Mở socket và dispatch message |
| `runEvents.ts` | `scheduleReconnect` | Lên lịch reconnect |
| `runEvents.ts` | `subscribeRunEvents` | Subscribe listener, trả unsubscribe |
| `AdminPage.tsx` | `AdminPage`, `changeRole` | Quản trị users và cập nhật role |
| `AnalysisPage.tsx` | `AnalysisPage`, `toggle`, `submit` | Chọn module/params và gửi Analysis request |
| `AuthPage.tsx` | `AuthPage`, `submit` | Form login/register |
| `DashboardPage.tsx` | `DashboardPage` | Tổng quan API/metrics |
| `Globe3DPage.tsx` | `clamp` | Clamp giá trị |
| `Globe3DPage.tsx` | `congestionColor` | Đổi congestion ratio sang màu |
| `Globe3DPage.tsx` | `makeStandardMaterial` | Factory Three.js material |
| `Globe3DPage.tsx` | `Sparkline` | Mini chart |
| `Globe3DPage.tsx` | `clearGroup` | Dispose/remove children khỏi Three.js group |
| `Globe3DPage.tsx` | `buildBaseGround` | Dựng mặt đất trống + lưới (stage mặc định) |
| `Globe3DPage.tsx` | `buildTrafficLayout` | Dựng corridor, cells và vehicle instances |
| `Globe3DPage.tsx` | `buildBasinLayout` | Dựng cell nền/nước Flood-lite |
| `Globe3DPage.tsx` | `buildUrbanFloodLayout` | Dựng bản đồ thống nhất: terrain/water + thành phố + sóng sông + đê |
| `Globe3DPage.tsx` | `applyUrbanFloodFrame` | Áp snapshot depth lên mesh |
| `Globe3DPage.tsx` | `applyTrafficSnapshot` | Áp trạng thái CTM lên road/vehicle meshes |
| `Globe3DPage.tsx` | `Globe3DPage` | Main page, scene lifecycle, state và render |
| `Globe3DPage.tsx` | `runLive` | Chạy simulation mặc định |
| `Globe3DPage.tsx` | `runUrbanFlood2D` | Gọi `urban_flood2d`/`swe2d` Analysis (kèm `breach_span`) |
| `Globe3DPage.tsx` | `setNumber` | Tạo handler update numeric scenario field |
| `Globe3DPage.tsx` | `render` | Render frame/camera/renderer |
| `NetworkPage.tsx` | `NetworkPage` | Xem network/basin data |
| `NotFoundPage.tsx` | `NotFoundPage` | Route fallback |
| `RunDetailPage.tsx` | `RunDetailPage`, `verifyReplay`, `downloadResult` | Hiển thị run, chạy replay, xuất JSON |
| `RunsPage.tsx` | `RunsPage` | List các run |
| `ScenarioDetailPage.tsx` | `ScenarioDetailPage`, `runNow`, `remove` | Detail, chạy và xóa scenario |
| `ScenarioEditorPage.tsx` | `NumericField`, `ScenarioEditorPage`, `updateInput`, `submit` | Reusable number field + form create/edit |
| `ScenariosPage.tsx` | `ScenariosPage`, `runScenario` | Danh sách và quick run |
| `store/scenarioDraftSlice.ts` | `updateDraft`, `replaceDraft`, `resetDraft` | Update/replace/reset local draft state |

---

## 11. Backend Express: từng file và hàm

### 11.1. Bootstrap

- `index.ts`: import `.env` đã load từ process/launcher, connect DB, tạo app/server, gắn WebSocket, lắng nghe host/port và shutdown.
- `app.ts::createApp()`: lắp Helmet, cookie parser, JSON body parser, same-origin protection, API router, production static files và error handler.
- `db.ts::connectDatabase()/disconnectDatabase()`: mở và đóng Mongoose.
- `seedAdmin.ts::ensureAdminAccount()`: tự chạy khi API boot — tạo/nâng cấp admin từ `ADMIN_EMAIL`/`ADMIN_PASSWORD`/`ADMIN_USERNAME`, không làm gì nếu thiếu cả hai (không có admin mặc định); đồng bộ lại password hash nếu env thay đổi và huỷ các phiên cũ.

### 11.2. Middleware và services

- `middleware/auth.ts`: lấy session từ cookie, xác thực và role guard.
- `middleware/csrf.ts`: xác thực mutation request có origin hợp lệ; chấp nhận same-origin theo Host header (fix lỗi 403 trên Render single-domain) ngoài `ALLOWED_ORIGINS`.
- `middleware/errorHandler.ts`: chuẩn hóa error response.
- `authService.ts`: `hashToken`, `bodyObject`, `validateCredentials`, `createSession`, `register`, `login`, `authenticateSession`, `revokeSession`, `sessionTokenFromRequest`. `login` nhận **email hoặc username** (username chỉ hợp lệ với role admin).
- `scenarioValidation.ts`: `objectValue`, `numberValue`, `booleanValue`, `idfParameters`, `validateScenarioInput`.
- `simulatorClient.ts`: `readJson`, type predicates (`isRecord`, `isFiniteNumber`, `isTrafficCellState`, `isTrafficSeriesPoint`, `isTrafficResult`, `isScenarioInput`, `isEngineResult`), `parseEngineResult`, `request`, class `SimulatorClient` (`health`, `validate`, `run`, `analysis`, `get`).
- `auditService.ts::recordAudit()`: ghi actor/action/entity.

### 11.3. Routes

- `authRoutes.ts`: `/register`, `/login`, `/me`, `/logout`.
- `dataRoutes.ts::createDataRouter()`: `/network`, `/basin`, `/contracts`.
- `scenarioRoutes.ts::createScenarioRouter()`: GET/POST collection, GET/PATCH/DELETE item.
- `simulationRoutes.ts::createSimulationRouter()`: validate, compare, list, create run, replay, get run.
- `analysisRoutes.ts::createAnalysisRouter()`: POST Analysis và giới hạn 10 request/phút.
- `adminRoutes.ts`: quản trị role/audit.
- `apiRouter.ts::createApiRouter()`: lắp router và health check.

### 11.4. Models

Các file trong `models/` định nghĩa Mongoose schema/interface, indexes và relation refs. Mongoose document không nên trả trực tiếp cho browser; route dùng serializer/DTO để không làm lộ field nội bộ.

### 11.5. WebSocket events

`lib/events.ts` cung cấp in-process pub/sub. `ws.ts` xác thực session trong handshake và chỉ chuyển event cho người khởi chạy lượt đó và admin. `lib/redis.ts` có thể chuyển event qua Redis nếu cấu hình; nếu không, event chỉ đi giữa client của cùng API process.

### 11.6. API function catalogue

Bảng tập trung vào function/class có tên và helper ảnh hưởng đến contract. Các callback route viết inline được giải thích trong mục Routes, không được đặt tên giả để tạo inventory.

| File | Function/class | Vai trò |
|---|---|---|
| `app.ts` | `createApp` | Tạo Express application |
| `db.ts` | `connectDatabase`, `disconnectDatabase` | DB lifecycle |
| `index.ts` | `shutdown` | Graceful shutdown |
| `lib/errors.ts` | `HttpError` | Typed HTTP exception |
| `lib/events.ts` | `emitRunEvent`, `onRunEvent` | Emit/subscribe lifecycle events |
| `lib/redis.ts` | `redisConfigured`, `lazyClient`, `eventsChannel`, `publishRunEvent`, `subscribeRunEvents`, `redisStatus`, `closeRedis` | Redis optional event transport |
| `middleware/auth.ts` | `requireRole` (kèm requireAuth) | Route protection |
| `routes/analysisRoutes.ts` | `validateModules`, `validateParams`, `createAnalysisRouter` | Validate Analysis request |
| `routes/apiRouter.ts` | `createApiRouter` | Route composition |
| `routes/dataRoutes.ts` | `createDataRouter` | Network/basin/contracts proxy |
| `routes/scenarioRoutes.ts` | `requestObject`, `scenarioName`, `scenarioDescription`, `serializeScenario`, `findAccessibleScenario`, `routeId`, `createScenarioRouter` | Scenario input, owner, serializer và route |
| `routes/simulationRoutes.ts` | `runSummary`, `queryString`, `findAccessibleRun`, `routeId`, `createSimulationRouter` | Run query/ownership/route |
| `services/auditService.ts` | `recordAudit` | Audit writer |
| `services/authService.ts` | `hashToken`, `bodyObject`, `validateCredentials`, `createSession`, `register`, `login`, `authenticateSession`, `revokeSession`, `sessionTokenFromRequest` | Authentication lifecycle |
| `services/scenarioValidation.ts` | `objectValue`, `numberValue`, `booleanValue`, `idfParameters`, `validateScenarioInput` | Scenario validator |
| `services/simulatorClient.ts` | `readJson`, `isRecord`, `isFiniteNumber`, `isTrafficCellState`, `isTrafficSeriesPoint`, `isTrafficResult`, `isScenarioInput`, `isEngineResult`, `parseEngineResult`, `request`, `SimulatorClient` | Bridge/schema guard |
| `ws.ts` | `sessionTokenFromUpgrade`, `attachWebSocket` | Secure WS connection and event forwarding |

---

## 12. Python engine: từng file và từng hàm

### 12.1. Module-level map

| Python file | Trách nhiệm | Điểm vào/chú ý |
|---|---|---|
| [airquality.py](simulation-core/airquality.py) | Phân tán khí quyển Gaussian/Briggs và AQI PM; một số công thức AQI/chemistry còn reduced hoặc nhãn U. | Analysis/helper/legacy |
| [analysis.py](simulation-core/analysis.py) | Điều phối Analysis API: kiểm tra request, chạy baseline một lần rồi dispatch các handler module độc lập. | Core |
| [assignment.py](simulation-core/assignment.py) | Gán lưu lượng tĩnh trên các path liệt kê sẵn bằng BPR/AON/MSA; không phải route choice vi mô. | Analysis/helper/legacy |
| [assimilation.py](simulation-core/assimilation.py) | Ensemble Kalman Filter đơn giản cho cập nhật trạng thái từ quan trắc. | Analysis/helper/legacy |
| [auth.py](simulation-core/auth.py) | Xác thực legacy nếu chạy Python standalone; stack chính auth ở Express/Mongo. | Analysis/helper/legacy |
| [bandit.py](simulation-core/bandit.py) | LinUCB contextual bandit baseline để chọn một action theo context/reward. | Analysis/helper/legacy |
| [cascade.py](simulation-core/cascade.py) | Các mô hình cascade mạng, centrality, percolation, SIR và viability grid. | Analysis/helper/legacy |
| [chemistry.py](simulation-core/chemistry.py) | Cân bằng quang hóa NO–NO2–O3 dạng đơn giản. | Analysis/helper/legacy |
| [conformal.py](simulation-core/conformal.py) | Split conformal prediction tạo khoảng dự báo từ calibration residuals. | Analysis/helper/legacy |
| [contracts.py](simulation-core/contracts.py) | Kiểm tra/chuẩn hóa request và response; giữ contract_version nhất quán. | Analysis/helper/legacy |
| [database.py](simulation-core/database.py) | SQLite cho server standalone cũ. | Analysis/helper/legacy |
| [demand.py](simulation-core/demand.py) | Gravity model và Furness/IPF cân bằng hai chiều OD. | Analysis/helper/legacy |
| [equilibrium.py](simulation-core/equilibrium.py) | Khái niệm cân bằng game/mean-field, PoA/Shapley/MFG ở mức rút gọn. | Analysis/helper/legacy |
| [flood2d.py](simulation-core/flood2d.py) | Bài toán diffusion 2D tuyến tính, baseline so sánh. | Analysis/helper/legacy |
| [games.py](simulation-core/games.py) | PoA bound và ví dụ Pigou/Braess kinh điển. | Analysis/helper/legacy |
| [hydrology.py](simulation-core/hydrology.py) | IDF alternating-block, SCS-CN, routing D8, storage, Manning và pump. | Core |
| [identifiability.py](simulation-core/identifiability.py) | Jacobian độ nhạy, singular values và chẩn đoán nhận dạng tham số. | Analysis/helper/legacy |
| [impact.py](simulation-core/impact.py) | Depth-to-impact cho đường, ánh xạ catchment cell tới link và hysteresis. | Analysis/helper/legacy |
| [invariants.py](simulation-core/invariants.py) | Kiểm tra một tập con bất biến vật lý/kế toán của mô hình. | Analysis/helper/legacy |
| [metrics.py](simulation-core/metrics.py) | RMSE/MAE/BIAS/MAPE/NSE/GEH và sensitivity OAT. | Analysis/helper/legacy |
| [metro.py](simulation-core/metro.py) | Mô hình metro mức mesoscopic: dwell, queue, Erlang-C, logit và cascade. | Analysis/helper/legacy |
| [microscopic.py](simulation-core/microscopic.py) | IDM car-following và MOBIL lane change; chưa được nối vào CTM run mặc định. | Analysis/helper/legacy |
| [middleware.py](simulation-core/middleware.py) | Cookie, session và same-origin helpers cho Python legacy HTTP. | Analysis/helper/legacy |
| [mms.py](simulation-core/mms.py) | Method of Manufactured Solutions cho phương trình nhiệt 1D; không phải MMS SWE2D. | Analysis/helper/legacy |
| [montecarlo.py](simulation-core/montecarlo.py) | Ensemble sampling, thống kê confidence interval và Grid Convergence Index. | Analysis/helper/legacy |
| [mpc.py](simulation-core/mpc.py) | MPC rời rạc rất gọn cho một cell bơm/cổng. | Analysis/helper/legacy |
| [multirate.py](simulation-core/multirate.py) | Ví dụ tích phân fast/slow Euler/RK2, minh họa ghép thời gian. | Analysis/helper/legacy |
| [multirate_coupling.py](simulation-core/multirate_coupling.py) | Ghép Flood-lite 60s và CTM 5s trong một module analysis riêng. | Analysis/helper/legacy |
| [nsga2.py](simulation-core/nsga2.py) | NSGA-II multi-objective optimizer (phiên bản rút gọn). | Analysis/helper/legacy |
| [optimize.py](simulation-core/optimize.py) | PID, SPSA, weighted-sum, epsilon constraint, pre-pump LP và threshold policy. | Analysis/helper/legacy |
| [powergrid.py](simulation-core/powergrid.py) | DC power flow, PTDF/LODF, N-1 screen và một số dispatch/OPF reduced. | Analysis/helper/legacy |
| [resilience.py](simulation-core/resilience.py) | Resilience triangle và bốn chiều Bruneau rút gọn. | Analysis/helper/legacy |
| [rgcn.py](simulation-core/rgcn.py) | Forward pass R-GCN theo quan hệ; không có pipeline train model đầy đủ. | Analysis/helper/legacy |
| [sectorpack.py](simulation-core/sectorpack.py) | SPF-lite: service level, cascade, degrade ladder; không phải các sector pack đầy đủ. | Analysis/helper/legacy |
| [server.py](simulation-core/server.py) | Python HTTP service nội bộ + legacy standalone pages. | Analysis/helper/legacy |
| [shallowwater.py](simulation-core/shallowwater.py) | Saint-Venant 1D Rusanov/hydrostatic reconstruction benchmark. | Analysis/helper/legacy |
| [shallowwater2d.py](simulation-core/shallowwater2d.py) | Saint-Venant 2D flat-bed dam-break benchmark lịch sử. | Analysis/helper/legacy |
| [shield.py](simulation-core/shield.py) | Runtime safety shield/OOD logic ở mức reduced finite-state. | Analysis/helper/legacy |
| [si.py](simulation-core/si.py) | Structural identifiability/rank diagnostic, không phải chứng minh nhận dạng toàn cục. | Analysis/helper/legacy |
| [signals.py](simulation-core/signals.py) | Webster fixed-time splits, green wave và max-pressure reduced helper. | Analysis/helper/legacy |
| [simulator.py](simulation-core/simulator.py) | Core CTM deterministic simulation, baseline/intervention, per-cell snapshots và digest. | Core |
| [store.py](simulation-core/store.py) | In-memory bounded storage cho standalone cũ; không thay MongoDB của API mới. | Analysis/helper/legacy |
| [swe2d.py](simulation-core/swe2d.py) | Saint-Venant 2D depth-averaged trên terrain; hydrostatic reconstruction/Rusanov + Manning + nguồn/biên/sự kiện. | Core |
| [urban_flood2d.py](simulation-core/urban_flood2d.py) | Local-inertial và diffusive-wave 2D reduced models trên bed grid. | Core |
| [waterquality.py](simulation-core/waterquality.py) | Streeter–Phelps dissolved oxygen sag model rút gọn. | Analysis/helper/legacy |

### 12.2. Cách đọc function catalogue

Mỗi hàm được liệt kê theo **tên và dòng nguồn** để có thể mở đúng vị trí trong editor. Dòng mô tả ưu tiên docstring trong source; nếu code không có docstring, tài liệu mô tả theo vai trò đặt tên/usage của helper và đánh dấu đó là giải thích nội bộ, không phải hợp đồng API. Hàm bắt đầu `_` là helper nội bộ, không nên gọi từ module ngoài trừ khi code đã thiết kế rõ.

### 12.3. Danh mục class/hàm trong từng module Python

#### `airquality.py` — Phân tán khí quyển Gaussian/Briggs và AQI PM; một số công thức AQI/chemistry còn reduced hoặc nhãn U.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 30 | [`sigma_pg`](simulation-core/airquality.py#L30) | `x_m, stability, component` → `float` | Pasquill-Gifford/Briggs sigma (m) at downwind distance x (m). |
| 43 | [`gaussian_plume`](simulation-core/airquality.py#L43) | `Q, u, x, y, z, H, stability, unit_scale` → `float` | Ground-level/height concentration at receptor (Q/u-consistent units). |
| 67 | [`aqi_pm25`](simulation-core/airquality.py#L67) | `c_ugm3` → `dict[str, Any]` | US EPA AQI for PM2.5 (24h) — simplified linear segments. |
| 82 | [`aqi_pm10`](simulation-core/airquality.py#L82) | `c_ugm3` → `dict[str, Any]` | Hàm `aqi_pm10` của module `airquality.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 94 | [`_aqi_from_breakpoints`](simulation-core/airquality.py#L94) | `c, bp, name` → `dict[str, Any]` | Hàm `_aqi_from_breakpoints` của module `airquality.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 128 | [`brigg_urban_sigma`](simulation-core/airquality.py#L128) | `x_m, stability_group, component` → `float` | Urban Briggs dispersion coefficient (m) at downwind distance x (m). |
| 143 | [`gauss_ground_conc`](simulation-core/airquality.py#L143) | `Q_g_s, u, x, y, H, stability_group` → `float` | Ground-level concentration (ug/m^3) from elevated point source. |
| 174 | [`line_source_conc`](simulation-core/airquality.py#L174) | `q_l_gms, u, x, H, stability_group` → `float` | Infinite line source perpendicular to wind (spec 10.3, T). |
| 198 | [`leighton_no_no2_o3`](simulation-core/airquality.py#L198) | `nox_ppb, ox_ppb, temp_k, j_no2` → `dict[str, Any]` | Leighton photostationary NO-NO2-O3 equilibrium (spec 10.5, T). |
| 251 | [`aqi_vn`](simulation-core/airquality.py#L251) | `sub_index, concentration` → `dict[str, Any]` | Vietnam AQI sub-index interpolation (EV-026, secondary source, U). |
| 276 | [`nowcast_pm25`](simulation-core/airquality.py#L276) | `hourly_ugm3, hours` → `dict[str, Any]` | US EPA NowCast for PM2.5 (spec 10.6, T). |

#### `analysis.py` — Điều phối Analysis API: kiểm tra request, chạy baseline một lần rồi dispatch các handler module độc lập.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 99 | [`_assignment_links`](simulation-core/analysis.py#L99) | `` → `dict[str, dict[str, float]]` | Hàm `_assignment_links` của module `analysis.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 124 | [`_analysis_assignment`](simulation-core/analysis.py#L124) | `scenario, params` → `dict[str, Any]` | Handler Analysis cho module `assignment`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 168 | [`_analysis_demand`](simulation-core/analysis.py#L168) | `params` → `dict[str, Any]` | Handler Analysis cho module `demand`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 194 | [`_analysis_signals`](simulation-core/analysis.py#L194) | `scenario, params` → `dict[str, Any]` | Handler Analysis cho module `signals`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 208 | [`_analysis_flood2d`](simulation-core/analysis.py#L208) | `scenario, params` → `dict[str, Any]` | Handler Analysis cho module `flood2d`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 256 | [`_analysis_resilience`](simulation-core/analysis.py#L256) | `run, params` → `dict[str, Any]` | Handler Analysis cho module `resilience`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 289 | [`_analysis_monte_carlo`](simulation-core/analysis.py#L289) | `scenario, params` → `dict[str, Any]` | Handler Analysis cho module `monte_carlo`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 316 | [`_analysis_invariants`](simulation-core/analysis.py#L316) | `run` → `dict[str, Any]` | Handler Analysis cho module `invariants`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 338 | [`_analysis_metrics`](simulation-core/analysis.py#L338) | `params` → `dict[str, Any]` | Handler Analysis cho module `metrics`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 363 | [`_analysis_nsga2`](simulation-core/analysis.py#L363) | `scenario, params` → `dict[str, Any]` | Handler Analysis cho module `nsga2`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 379 | [`_analysis_nsga2.evaluate`](simulation-core/analysis.py#L379) | `x` → `list[float]` | Hàm `evaluate` của module `analysis.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 404 | [`_assignment_for_closure`](simulation-core/analysis.py#L404) | `closed, scenario` | Helper: UE assignment cost for a given closure (for Stackelberg). |
| 424 | [`_analysis_stackelberg`](simulation-core/analysis.py#L424) | `scenario, params` → `dict[str, Any]` | Handler Analysis cho module `stackelberg`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 429 | [`_analysis_stackelberg.follower`](simulation-core/analysis.py#L429) | `action` | Hàm `follower` của module `analysis.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 432 | [`_analysis_stackelberg.leader_obj`](simulation-core/analysis.py#L432) | `action, fv` | Hàm `leader_obj` của module `analysis.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 447 | [`_analysis_sir`](simulation-core/analysis.py#L447) | `params` → `dict[str, Any]` | Handler Analysis cho module `sir`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 473 | [`_analysis_mms`](simulation-core/analysis.py#L473) | `params` → `dict[str, Any]` | Handler Analysis cho module `mms`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 485 | [`_analysis_coupled_demand`](simulation-core/analysis.py#L485) | `scenario, run, params` → `dict[str, Any]` | Metro disruption -> road demand shift -> rerun scenario (§6.5 coupling). |
| 554 | [`_analysis_multirate`](simulation-core/analysis.py#L554) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `multirate`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 569 | [`_analysis_equilibrium`](simulation-core/analysis.py#L569) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `equilibrium`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 593 | [`_analysis_chemistry`](simulation-core/analysis.py#L593) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `chemistry`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 610 | [`_analysis_assimilation`](simulation-core/analysis.py#L610) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `assimilation`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 637 | [`_analysis_shallowwater`](simulation-core/analysis.py#L637) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `shallowwater`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 652 | [`_analysis_power_dispatch`](simulation-core/analysis.py#L652) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `power_dispatch`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 695 | [`_analysis_max_pressure`](simulation-core/analysis.py#L695) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `max_pressure`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 719 | [`_analysis_viability2d`](simulation-core/analysis.py#L719) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `viability2d`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 735 | [`_analysis_shield`](simulation-core/analysis.py#L735) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `shield`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 750 | [`_analysis_multirate_coupled`](simulation-core/analysis.py#L750) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `multirate_coupled`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 765 | [`_analysis_shallowwater2d`](simulation-core/analysis.py#L765) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `shallowwater2d`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 782 | [`_analysis_urban_flood2d`](simulation-core/analysis.py#L782) | `scenario, run, params` → `dict[str, Any]` | Run the terrain-aware 2-D flood core independently of Flood-lite. |
| 836 | [`_scs_cn_excess_series_mm_per_hour`](simulation-core/analysis.py#L836) | `scenario, fp, minutes` → `list[float]` | Per-minute SCS-CN *excess* intensity [mm/h] from uniform or IDF alternating-block rain (§7.2-7.3). |
| 858 | [`_analysis_swe2d`](simulation-core/analysis.py#L858) | `scenario, run, params` → `dict[str, Any]` | Full 2-D Saint-Venant (hydrostatic reconstruction + Rusanov) on terrain, §7.5. |
| 891 | [`_analysis_identifiability`](simulation-core/analysis.py#L891) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `identifiability`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 912 | [`_analysis_flood_assimilation`](simulation-core/analysis.py#L912) | `scenario, run, params` → `dict[str, Any]` | EnKF on flood-lite cell volumes, chunked per minute (§12 into sim state). |
| 1020 | [`_analysis_safecontrol`](simulation-core/analysis.py#L1020) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `safecontrol`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 1065 | [`_analysis_airquality`](simulation-core/analysis.py#L1065) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `airquality`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 1102 | [`_analysis_pump_lp`](simulation-core/analysis.py#L1102) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `pump_lp`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 1116 | [`_analysis_si`](simulation-core/analysis.py#L1116) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `si`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 1137 | [`_analysis_rgcn`](simulation-core/analysis.py#L1137) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `rgcn`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 1156 | [`_analysis_sectorpack`](simulation-core/analysis.py#L1156) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `sectorpack`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 1176 | [`_analysis_invariant_extras`](simulation-core/analysis.py#L1176) | `scenario, run, params` → `dict[str, Any]` | Handler Analysis cho module `invariant_extras`; chuyển scenario/params tới solver phù hợp và đóng gói output. |
| 1225 | [`validate_analysis_request`](simulation-core/analysis.py#L1225) | `payload` → `dict[str, Any]` | Validate the analysis request envelope (scenario + modules + params). |
| 1260 | [`run_analysis`](simulation-core/analysis.py#L1260) | `payload` → `dict[str, Any]` | Run the scenario once, then each requested analysis module. |

#### `assignment.py` — Gán lưu lượng tĩnh trên các path liệt kê sẵn bằng BPR/AON/MSA; không phải route choice vi mô.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 15 | [`bpr_time`](simulation-core/assignment.py#L15) | `free_flow_s, capacity_vph, flow_vph, alpha, beta` → `float` | BPR volume-delay: t(x) = t0 * (1 + alpha * (x/c)^beta). |
| 34 | [`_link_flows`](simulation-core/assignment.py#L34) | `path_flows, paths` → `dict[str, float]` | Hàm `_link_flows` của module `assignment.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 47 | [`_path_costs`](simulation-core/assignment.py#L47) | `path_flows, paths, links, marginal` → `dict[tuple[str, int], float]` | Hàm `_path_costs` của module `assignment.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 80 | [`_aon_direction`](simulation-core/assignment.py#L80) | `demands, paths, links, costs` → `dict[tuple[str, int], float]` | Hàm `_aon_direction` của module `assignment.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 100 | [`assign_static`](simulation-core/assignment.py#L100) | `demands, paths, links, method, iterations, tolerance` → `dict[str, Any]` | Static traffic assignment over enumerated paths. |

#### `assimilation.py` — Ensemble Kalman Filter đơn giản cho cập nhật trạng thái từ quan trắc.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 19 | [`_matvec`](simulation-core/assimilation.py#L19) | `F, x` → `list[float]` | Hàm `_matvec` của module `assimilation.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 23 | [`enkf_update`](simulation-core/assimilation.py#L23) | `ensemble, observations, H, R, rng` → `list[list[float]]` | One perturbed-observation EnKF analysis step. |
| 68 | [`_solve`](simulation-core/assimilation.py#L68) | `A, B` → `list[list[float]]` | Solve A X = B for X (A square n x n, B n x m) via Gauss-Jordan. |
| 87 | [`enkf_run`](simulation-core/assimilation.py#L87) | `F, H, Q, R, x0_mean, x0_cov_diag, observations, n_ensemble, seed` → `dict[str, Any]` | Run EnKF over a sequence of observation vectors. |

#### `auth.py` — Xác thực legacy nếu chạy Python standalone; stack chính auth ở Express/Mongo.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 29 | [`class AuthValidationError`](simulation-core/auth.py#L29) | `` | Request fields for registration or login are invalid. |
| 33 | [`class InvalidCredentials`](simulation-core/auth.py#L33) | `` | Credentials were rejected without revealing account existence. |
| 37 | [`class LoginRateLimited`](simulation-core/auth.py#L37) | `` | Class gom trạng thái và hành vi có cùng trách nhiệm. |
| 38 | [`LoginRateLimited.__init__`](simulation-core/auth.py#L38) | `retry_after` → `None` | Hàm `__init__` của module `auth.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 43 | [`_normalize_email`](simulation-core/auth.py#L43) | `value` → `str` | Hàm `_normalize_email` của module `auth.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 47 | [`_validate_email`](simulation-core/auth.py#L47) | `value` → `str` | Kiểm tra kiểu, miền giá trị và chuẩn hóa dữ liệu đầu vào. |
| 56 | [`_password_hash`](simulation-core/auth.py#L56) | `password` → `str` | Hàm `_password_hash` của module `auth.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 71 | [`_verify_password`](simulation-core/auth.py#L71) | `password, encoded_hash` → `bool` | Hàm `_verify_password` của module `auth.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 107 | [`_utc_now`](simulation-core/auth.py#L107) | `` → `str` | Hàm `_utc_now` của module `auth.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 113 | [`class AuthService`](simulation-core/auth.py#L113) | `` | Class gom trạng thái và hành vi có cùng trách nhiệm. |
| 114 | [`AuthService.__init__`](simulation-core/auth.py#L114) | `database` → `None` | Hàm `__init__` của module `auth.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 117 | [`AuthService.register`](simulation-core/auth.py#L117) | `payload` → `dict[str, Any]` | Hàm `register` của module `auth.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 144 | [`AuthService.login`](simulation-core/auth.py#L144) | `payload, client_ip` → `tuple[str, dict[str, Any]]` | Hàm `login` của module `auth.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 207 | [`AuthService.current_user`](simulation-core/auth.py#L207) | `token` → `dict[str, Any] \| None` | Hàm `current_user` của module `auth.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 214 | [`AuthService.logout`](simulation-core/auth.py#L214) | `token` → `None` | Hàm `logout` của module `auth.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |

#### `bandit.py` — LinUCB contextual bandit baseline để chọn một action theo context/reward.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 17 | [`_solve`](simulation-core/bandit.py#L17) | `A, b` → `list[float]` | Hàm `_solve` của module `bandit.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 35 | [`class LinUCB`](simulation-core/bandit.py#L35) | `` | Contextual bandit with ridge regression + UCB bonus. |
| 38 | [`LinUCB.__init__`](simulation-core/bandit.py#L38) | `n_arms, dim, alpha, lam` | Hàm `__init__` của module `bandit.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 52 | [`LinUCB._ucb`](simulation-core/bandit.py#L52) | `arm, x` → `float` | Hàm `_ucb` của module `bandit.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 60 | [`LinUCB.select`](simulation-core/bandit.py#L60) | `x` → `int` | Hàm `select` của module `bandit.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 65 | [`LinUCB.update`](simulation-core/bandit.py#L65) | `arm, x, reward` → `None` | Cập nhật trạng thái/bộ ước lượng từ dữ liệu mới. |
| 73 | [`run_bandit_episode`](simulation-core/bandit.py#L73) | `bandit, context_fn, reward_fn, n_steps, seed` → `dict[str, Any]` | Run a synthetic episode; context_fn(t)->x, reward_fn(arm,x)->r. |

#### `cascade.py` — Các mô hình cascade mạng, centrality, percolation, SIR và viability grid.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 20 | [`_dijkstra`](simulation-core/cascade.py#L20) | `n, adj, src` | Hàm `_dijkstra` của module `cascade.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 38 | [`betweenness_centrality`](simulation-core/cascade.py#L38) | `n, edges` → `list[float]` | Approximate weighted betweenness via Dijkstra + path counting. |
| 71 | [`motter_lai_cascade`](simulation-core/cascade.py#L71) | `n, edges, alpha, max_rounds` → `dict[str, Any]` | Run the Motter-Lai cascade; returns failed set per round. |
| 115 | [`k_core`](simulation-core/cascade.py#L115) | `n, edges, k` → `list[int]` | Return nodes in the k-core (unweighted degree). |
| 137 | [`percolation_threshold_er`](simulation-core/cascade.py#L137) | `avg_degree` → `float` | Bond/site percolation threshold estimate for ER-like networks. |
| 148 | [`sir_final_size`](simulation-core/cascade.py#L148) | `avg_degree, beta, gamma` → `dict[str, float]` | SIR epidemic final-size estimate via message-passing for ER networks. |
| 169 | [`viability_1d_interval`](simulation-core/cascade.py#L169) | `lo, hi, f, safe_set, dt, steps, n_grid` → `dict` | Approximate viability kernel for a 1-D controlled system (§15 viability). |
| 223 | [`simulate_sir`](simulation-core/cascade.py#L223) | `n, beta, gamma, i0, dt, steps` → `dict` | SIR ODE simulation (well-mixed, mean-field). |
| 260 | [`viability_2d_kernel`](simulation-core/cascade.py#L260) | `x_bounds, y_bounds, f, safe_set, controls, dt, steps, grid` → `dict` | Grid-approximate viability kernel for a 2-D controlled system (§15). |

#### `chemistry.py` — Cân bằng quang hóa NO–NO2–O3 dạng đơn giản.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 19 | [`pss_steady_state`](simulation-core/chemistry.py#L19) | `nox_source_ppb_per_min, k1, k2, o3_background` → `dict[str, float]` | Photostationary steady state for the 2-species NO/NO2 subsystem. |
| 49 | [`simulate_no_no2_o3`](simulation-core/chemistry.py#L49) | `t_end_min, dt_min, no0, no20, o30, k1, k2, nox_source_ppb_per_min, o3_dep…` → `dict[str, Any]` | Integrate the reduced NO/NO2/O3 system with RK4. |
| 70 | [`simulate_no_no2_o3.rhs`](simulation-core/chemistry.py#L70) | `y` → `list[float]` | Hàm `rhs` của module `chemistry.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |

#### `conformal.py` — Split conformal prediction tạo khoảng dự báo từ calibration residuals.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 16 | [`quantile`](simulation-core/conformal.py#L16) | `values, q` → `float` | Linear-interpolation quantile (same convention as numpy default). |
| 32 | [`fit_conformal`](simulation-core/conformal.py#L32) | `scores, alpha` → `dict[str, float]` | Compute conformal quantile q_hat from calibration nonconformity scores. |
| 51 | [`predict_interval`](simulation-core/conformal.py#L51) | `yhat, q_hat` → `tuple[float, float]` | Hàm `predict_interval` của module `conformal.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 55 | [`evaluate_coverage`](simulation-core/conformal.py#L55) | `intervals, truths` → `dict[str, float]` | Empirical coverage and mean interval width. |

#### `contracts.py` — Kiểm tra/chuẩn hóa request và response; giữ contract_version nhất quán.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 47 | [`_require_finite_number`](simulation-core/contracts.py#L47) | `value, field_name` → `float` | Hàm `_require_finite_number` của module `contracts.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 56 | [`_require_int`](simulation-core/contracts.py#L56) | `value, field_name` → `int` | Hàm `_require_int` của module `contracts.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 62 | [`_validate_idf_parameters`](simulation-core/contracts.py#L62) | `raw, duration_minutes` → `dict[str, float \| int]` | Kiểm tra kiểu, miền giá trị và chuẩn hóa dữ liệu đầu vào. |
| 107 | [`validate_scenario_request`](simulation-core/contracts.py#L107) | `payload, valid_link_ids` → `dict[str, Any]` | Validate and normalize a simulation request payload against the shared contract. |
| 213 | [`get_contracts_document`](simulation-core/contracts.py#L213) | `valid_link_ids` → `dict[str, Any]` | Return machine-readable JSON Schema contracts for API endpoints. |

#### `database.py` — SQLite cho server standalone cũ.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 21 | [`class SQLiteDatabase`](simulation-core/database.py#L21) | `` | Small local database shared by auth and the persistent run-store API. |
| 24 | [`SQLiteDatabase.__init__`](simulation-core/database.py#L24) | `path, max_runs` → `None` | Hàm `__init__` của module `database.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 41 | [`SQLiteDatabase._connection`](simulation-core/database.py#L41) | `` → `Iterator[sqlite3.Connection]` | Hàm `_connection` của module `database.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 55 | [`SQLiteDatabase._initialize`](simulation-core/database.py#L55) | `` → `None` | Hàm `_initialize` của module `database.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 104 | [`SQLiteDatabase._user_record`](simulation-core/database.py#L104) | `row` → `dict[str, Any] \| None` | Hàm `_user_record` của module `database.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 114 | [`SQLiteDatabase.create_user`](simulation-core/database.py#L114) | `user_id, email, display_name, password_hash, created_at_utc` → `dict[str, Any]` | Hàm `create_user` của module `database.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 146 | [`SQLiteDatabase.get_user_by_email`](simulation-core/database.py#L146) | `email` → `dict[str, Any] \| None` | Tìm hoặc lấy một bản ghi/giá trị từ cấu trúc dữ liệu. |
| 166 | [`SQLiteDatabase.update_last_login`](simulation-core/database.py#L166) | `user_id, logged_in_at_utc` → `None` | Cập nhật trạng thái/bộ ước lượng từ dữ liệu mới. |
| 173 | [`SQLiteDatabase.create_session`](simulation-core/database.py#L173) | `token_hash, user_id, created_at, expires_at` → `None` | Hàm `create_session` của module `database.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 185 | [`SQLiteDatabase.get_user_for_session`](simulation-core/database.py#L185) | `token_hash, now` → `dict[str, Any] \| None` | Tìm hoặc lấy một bản ghi/giá trị từ cấu trúc dữ liệu. |
| 202 | [`SQLiteDatabase.revoke_session`](simulation-core/database.py#L202) | `token_hash` → `None` | Hàm `revoke_session` của module `database.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 208 | [`SQLiteDatabase.login_retry_after`](simulation-core/database.py#L208) | `subject_hashes, now, window_seconds, max_failures` → `int` | Hàm `login_retry_after` của module `database.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 237 | [`SQLiteDatabase.reserve_login_attempt`](simulation-core/database.py#L237) | `subject_hashes, now, window_seconds, max_failures` → `int` | Hàm `reserve_login_attempt` của module `database.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 295 | [`SQLiteDatabase.clear_login_failures`](simulation-core/database.py#L295) | `subject_hashes` → `None` | Hàm `clear_login_failures` của module `database.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 305 | [`SQLiteDatabase.save`](simulation-core/database.py#L305) | `simulation_result, owner_user_id` → `dict[str, Any]` | Lưu trạng thái/kết quả vào storage. |
| 352 | [`SQLiteDatabase.get`](simulation-core/database.py#L352) | `run_id, owner_user_id` → `dict[str, Any] \| None` | Tìm hoặc lấy một bản ghi/giá trị từ cấu trúc dữ liệu. |
| 372 | [`SQLiteDatabase.list_summaries`](simulation-core/database.py#L372) | `limit, owner_user_id` → `list[dict[str, Any]]` | Hàm `list_summaries` của module `database.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 409 | [`SQLiteDatabase.count`](simulation-core/database.py#L409) | `owner_user_id` → `int` | Hàm `count` của module `database.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 423 | [`SQLiteDatabase.token_hash`](simulation-core/database.py#L423) | `token` → `str` | Hàm `token_hash` của module `database.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |

#### `demand.py` — Gravity model và Furness/IPF cân bằng hai chiều OD.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 15 | [`deterrence`](simulation-core/demand.py#L15) | `kind, beta, gamma, n` | Return f(c) >= 0 for generalized cost c (minutes). |
| 26 | [`furness`](simulation-core/demand.py#L26) | `origins, destinations, costs, kind, beta, gamma, n, tol, max_iter` → `dict` | Doubly-constrained gravity model via Furness (IPF). |
| 108 | [`apply_scenario_factors`](simulation-core/demand.py#L108) | `trips, zone_factors, global_factor` → `list[list[float]]` | m_ij(t) = m_glob(t) * m_zone(i,t) * m_zone(j,t); clipped to [0,3]. |

#### `equilibrium.py` — Khái niệm cân bằng game/mean-field, PoA/Shapley/MFG ở mức rút gọn.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 18 | [`shapley_value`](simulation-core/equilibrium.py#L18) | `players, characteristic` → `dict[str, float]` | Exact Shapley values by permutation enumeration. |
| 47 | [`shapley_cost_sharing_example`](simulation-core/equilibrium.py#L47) | `` → `dict[str, Any]` | Spec-style example: 3 zones sharing a corridor capacity cost. |
| 49 | [`shapley_cost_sharing_example.cost`](simulation-core/equilibrium.py#L49) | `S` → `float` | Hàm `cost` của module `equilibrium.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 68 | [`bayesian_nash_2x2`](simulation-core/equilibrium.py#L68) | `payoffs_row, payoffs_col, prior_row_high, type_row_high, type_col_high` → `dict[str, Any]` | Pure-strategy Bayesian Nash for a 2x2 game, row player has 2 types. |
| 127 | [`lq_mean_field_game`](simulation-core/equilibrium.py#L127) | `rho, theta, target, t_span, dt` → `dict[str, Any]` | Linear-quadratic MFG: continuum of agents tracking a target. |
| 147 | [`lq_mean_field_game.rhs`](simulation-core/equilibrium.py#L147) | `state` → `list[float]` | Hàm `rhs` của module `equilibrium.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 180 | [`shapley_value_sampled`](simulation-core/equilibrium.py#L180) | `players, characteristic, n_permutations, seed` → `dict[str, float]` | Monte-Carlo Shapley via random permutation sampling (n > 8 feasible). |
| 207 | [`corridor_mfg`](simulation-core/equilibrium.py#L207) | `n_cells, corridor_length_m, v_free, jam_density, demand_per_cell, dt, ste…` → `dict[str, Any]` | Mean-field game on a 1-D corridor (§4.5, MFG-lite spatial). |
| 237 | [`corridor_mfg.speed`](simulation-core/equilibrium.py#L237) | `r` → `float` | Hàm `speed` của module `equilibrium.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |

#### `flood2d.py` — Bài toán diffusion 2D tuyến tính, baseline so sánh.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 21 | [`simulate_diffusion`](simulation-core/flood2d.py#L21) | `initial_depth_m, cell_size_m, diffusion_m2_per_s, time_step_s, duration_s…` → `dict[str, Any]` | Run the simplified 2-D diffusion model and return depth snapshots. |
| 66 | [`simulate_diffusion.rain_at`](simulation-core/flood2d.py#L66) | `step_index` → `float \| list[list[float]]` | Hàm `rain_at` của module `flood2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 75 | [`simulate_diffusion.snapshot`](simulation-core/flood2d.py#L75) | `step, h` → `None` | Hàm `snapshot` của module `flood2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 133 | [`steady_state_excess_check`](simulation-core/flood2d.py#L133) | `grid` → `dict[str, Any]` | Sanity metrics for a depth grid: non-negativity and mass stats. |

#### `games.py` — PoA bound và ví dụ Pigou/Braess kinh điển.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 16 | [`poa_bound`](simulation-core/games.py#L16) | `p` → `float` | Theoretical PoA upper bound for latency polynomials of degree p. |
| 23 | [`price_of_anarchy`](simulation-core/games.py#L23) | `total_cost_ue, total_cost_so` → `float` | Empirical PoA = C(x^UE) / C(x^SO) >= 1. |
| 30 | [`pigou_example`](simulation-core/games.py#L30) | `` → `dict[str, Any]` | Two parallel links: latency x and constant 1; total flow 1. |
| 50 | [`braess_example`](simulation-core/games.py#L50) | `N` → `dict[str, Any]` | Classic Braess network (§4.4). |
| 87 | [`stackelberg_price_of_anarchy_bound`](simulation-core/games.py#L87) | `` → `float` | PoA bound differs for Stackelberg games; return documented value for |
| 93 | [`stackelberg_enumerate`](simulation-core/games.py#L93) | `leader_actions, follower_cost_fn, leader_objective_fn, follower_objective_fn` → `dict` | Bilevel Stackelberg by enumeration (§4.5.2 simplified). |

#### `hydrology.py` — IDF alternating-block, SCS-CN, routing D8, storage, Manning và pump.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 23 | [`class HydrologyCell`](simulation-core/hydrology.py#L23) | `` | Class gom trạng thái và hành vi có cùng trách nhiệm. |
| 37 | [`class PumpStation`](simulation-core/hydrology.py#L37) | `` | Synthetic pump station controlled by water-depth hysteresis (section 7.6). |
| 66 | [`_finite_number`](simulation-core/hydrology.py#L66) | `value, name` → `float` | Hàm `_finite_number` của module `hydrology.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 75 | [`scs_cn_runoff_mm`](simulation-core/hydrology.py#L75) | `cumulative_rain_mm, curve_number, initial_abstraction_ratio` → `float` | Return event-cumulative SCS-CN runoff in mm. |
| 101 | [`scs_cn_runoff_increment_mm`](simulation-core/hydrology.py#L101) | `previous_rain_mm, current_rain_mm, curve_number, initial_abstraction_ratio` → `float` | Convert cumulative SCS-CN runoff to an incremental, mass-bounded source. |
| 121 | [`mixed_scs_cn_runoff_increment_mm`](simulation-core/hydrology.py#L121) | `previous_rain_mm, current_rain_mm, impervious_fraction, impervious_curve_…` → `float` | Area-weight runoff from impervious/pervious surfaces; do not average CN. |
| 151 | [`alternating_block_storm`](simulation-core/hydrology.py#L151) | `a, b, c, total_minutes, block_minutes` → `list[float]` | Return per-minute rainfall depths from an IDF alternating-block storm. |
| 177 | [`alternating_block_storm.cumulative_depth`](simulation-core/hydrology.py#L177) | `duration` → `float` | Hàm `cumulative_depth` của module `hydrology.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 213 | [`full_pipe_manning_flow`](simulation-core/hydrology.py#L213) | `diameter_m, roughness, slope` → `tuple[float, float]` | Return full-flow velocity (m/s) and discharge (m3/s) for a circular pipe. |
| 235 | [`pump_power_w`](simulation-core/hydrology.py#L235) | `flow_m3_per_s, head_m, efficiency, density_kg_per_m3, gravity_mps2` → `float` | Return electrical pump power in Watts from P_el = rho * g * H * Q / eta. |
| 256 | [`steady_state_excess_depth_m`](simulation-core/hydrology.py#L256) | `discharge_m3_per_s, flow_width_m, manning_roughness, slope` → `float` | Return steady-state kinematic Manning excess depth h_ex = (n*Q / (w*sqrt(S)))^(3/5). |
| 276 | [`_load_cells`](simulation-core/hydrology.py#L276) | `` → `tuple[HydrologyCell, ...]` | Đọc dữ liệu/configuration từ nguồn được chỉ định. |
| 335 | [`_validate_drainage_graph`](simulation-core/hydrology.py#L335) | `cells` → `None` | Kiểm tra kiểu, miền giá trị và chuẩn hóa dữ liệu đầu vào. |
| 338 | [`_validate_drainage_graph.visit`](simulation-core/hydrology.py#L338) | `index` → `None` | Hàm `visit` của module `hydrology.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 356 | [`_substep_count`](simulation-core/hydrology.py#L356) | `volumes, time_step_seconds` → `int` | Hàm `_substep_count` của module `hydrology.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 379 | [`_route_excess`](simulation-core/hydrology.py#L379) | `start_volumes, time_step_seconds` → `tuple[list[float], float, int]` | Hàm `_route_excess` của module `hydrology.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 426 | [`_validate_pumps`](simulation-core/hydrology.py#L426) | `pumps` → `tuple[PumpStation, ...]` | Kiểm tra kiểu, miền giá trị và chuẩn hóa dữ liệu đầu vào. |
| 463 | [`run_flood_lite`](simulation-core/hydrology.py#L463) | `rainfall_intensity_mm_per_hour, duration_minutes, curve_number, initial_a…` → `dict[str, Any]` | Run the synthetic D8 basin and return a mass-balanced depth time series. |
| 709 | [`golden_three_cell_storm`](simulation-core/hydrology.py#L709) | `` → `list[float]` | Return the documented 60-minute example plus 30 dry minutes. |

#### `identifiability.py` — Jacobian độ nhạy, singular values và chẩn đoán nhận dạng tham số.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 18 | [`sensitivity_matrix`](simulation-core/identifiability.py#L18) | `model, theta, rel_step` → `list[list[float]]` | Numerical Jacobian dy/dtheta via central differences. |
| 44 | [`_svd_2x2`](simulation-core/identifiability.py#L44) | `A` → `tuple[float, float]` | Singular values of a small matrix via eigen of A^T A (Jacobi, 2x2/3x3 ok). |
| 50 | [`_svd_2x2.matvec`](simulation-core/identifiability.py#L50) | `M, v` | Hàm `matvec` của module `identifiability.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 62 | [`identifiability_report`](simulation-core/identifiability.py#L62) | `model, theta, param_names, rel_step` → `dict[str, Any]` | Diagnose which parameters the outputs can identify. |

#### `impact.py` — Depth-to-impact cho đường, ánh xạ catchment cell tới link và hysteresis.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 21 | [`class VehicleImpactGroup`](simulation-core/impact.py#L21) | `` | Vehicle class depth-impact parameters (unverified placeholder values). |
| 54 | [`_finite_non_negative`](simulation-core/impact.py#L54) | `value, name` → `float` | Hàm `_finite_non_negative` của module `impact.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 63 | [`raw_depth_impact_factors`](simulation-core/impact.py#L63) | `depth_m, groups, v_f_min` → `tuple[float, float]` | Return raw (phi_q_star, phi_v_star) in [0, 1] for a given water depth (m). |
| 102 | [`class ImpactFilterState`](simulation-core/impact.py#L102) | `` | Asymmetric hysteresis + Schmitt-trigger passability state for one road link. |
| 110 | [`step_impact_filter`](simulation-core/impact.py#L110) | `state, depth_m, groups, v_f_min, t_dwell, r_rec, phi_close, phi_open, del…` → `dict[str, Any]` | Advance the asymmetric hysteresis filter by one sync step (60 s). |
| 180 | [`edge_depth_from_cells`](simulation-core/impact.py#L180) | `cell_depths_by_id, overlap_weights, mode` → `float` | Compute road-edge water depth (m) from overlapping hydrology cells (section 7.7). |
| 212 | [`compute_link_impact_schedule`](simulation-core/impact.py#L212) | `flood_series, cell_ids, link_ids, edge_depth_mode, link_cell_weights, flo…` → `dict[str, Any]` | Compute per-sync-step MOD-IMP factors and KPI-07 flooded road length. |

#### `invariants.py` — Kiểm tra một tập con bất biến vật lý/kế toán của mô hình.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 16 | [`check_finite_nonneg`](simulation-core/invariants.py#L16) | `state, tol` → `dict[str, Any]` | INV-09-lite: every numeric leaf must be finite; optionally non-negative. |
| 20 | [`check_finite_nonneg.walk`](simulation-core/invariants.py#L20) | `obj, path` | Hàm `walk` của module `invariants.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 39 | [`check_metro_conservation`](simulation-core/invariants.py#L39) | `state, tol` → `dict[str, Any]` | INV-11: sum_k Q_k + sum_n B_n + E = A (absolute or relative tol). |
| 58 | [`check_pcu_boundary`](simulation-core/invariants.py#L58) | `macro_cells_pcu, micro_pce_sum, inflow_accumulator, tol` → `dict[str, Any]` | INV-01 boundary bookkeeping: total PCU conserved across boundary. |
| 76 | [`check_event_order`](simulation-core/invariants.py#L76) | `events, tol` → `dict[str, Any]` | INV-04/13: events sorted by (sim_time, priority, seq). |
| 87 | [`check_speed_bounds`](simulation-core/invariants.py#L87) | `speeds, free_speeds, tol` → `dict[str, Any]` | INV-speed: realized speeds must not exceed free-flow speed (+tol) |
| 104 | [`check_density_bounds`](simulation-core/invariants.py#L104) | `densities, jam_densities, tol` → `dict[str, Any]` | INV-density: densities in [0, jam_density + tol]. |
| 120 | [`check_cfl`](simulation-core/invariants.py#L120) | `lam, omega, tol` → `dict[str, Any]` | INV-CFL: Courant numbers must satisfy max(lam, omega) <= 1. |
| 130 | [`check_demand_conservation`](simulation-core/invariants.py#L130) | `total_demand, entered, exited, remaining, queue, tol` → `dict[str, Any]` | INV-demand: demand = exited + remaining_in_network + origin_queue. |
| 149 | [`check_run_extras`](simulation-core/invariants.py#L149) | `run` → `dict[str, Any]` | Additional lightweight invariant checks on a full run result (§13). |
| 245 | [`check_flood_volume_balance`](simulation-core/invariants.py#L245) | `flood` → `dict[str, Any]` | INV-08-lite: basin water-volume balance on flood_lite output. |
| 280 | [`check_link_factors`](simulation-core/invariants.py#L280) | `links` → `dict[str, Any]` | INV-07-lite: link impact factors bounded and non-negative. |

#### `metrics.py` — RMSE/MAE/BIAS/MAPE/NSE/GEH và sensitivity OAT.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 15 | [`_as_series`](simulation-core/metrics.py#L15) | `values, name` → `list[float]` | Hàm `_as_series` của module `metrics.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 22 | [`_paired`](simulation-core/metrics.py#L22) | `observed, simulated` → `tuple[list[float], list[float]]` | Hàm `_paired` của module `metrics.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 32 | [`rmse`](simulation-core/metrics.py#L32) | `observed, simulated` → `float` | Root mean square error between paired series. |
| 38 | [`mae`](simulation-core/metrics.py#L38) | `observed, simulated` → `float` | Mean absolute error between paired series. |
| 44 | [`mean_bias`](simulation-core/metrics.py#L44) | `observed, simulated` → `float` | Mean signed bias (simulated - observed); positive means over-prediction. |
| 50 | [`mape`](simulation-core/metrics.py#L50) | `observed, simulated, min_reference` → `float` | Mean absolute percentage error. |
| 68 | [`nash_sutcliffe`](simulation-core/metrics.py#L68) | `observed, simulated` → `float` | Nash-Sutcliffe efficiency in (-inf, 1]; 1 is a perfect fit. |
| 78 | [`geh_link`](simulation-core/metrics.py#L78) | `observed, simulated` → `float` | Geoffrey E. Havers (GEH) statistic for one link/turn. |
| 96 | [`geh_report`](simulation-core/metrics.py#L96) | `observed, simulated, threshold` → `dict[str, Any]` | Aggregate GEH statistics over link flows plus the pass fraction. |
| 115 | [`sensitivity_analysis`](simulation-core/metrics.py#L115) | `base_params, evaluate, perturbation` → `list[dict[str, Any]]` | One-at-a-time parameter sensitivity (section 12.5). |

#### `metro.py` — Mô hình metro mức mesoscopic: dwell, queue, Erlang-C, logit và cascade.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 13 | [`dwell_time`](simulation-core/metro.py#L13) | `boardings, alightings, n_doors, rho_door, tau0, tau_min, tau_max` → `float` | Station dwell time clamped to [tau_min, tau_max]. |
| 30 | [`batch_queue`](simulation-core/metro.py#L30) | `arrival_rate, headway, residual_capacity, n_trains` → `dict[str, Any]` | FIFO platform queue across successive trains. |
| 62 | [`line_capacity_pax_per_hour`](simulation-core/metro.py#L62) | `kappa, headway` → `float` | One-way line capacity = kappa * 3600 / h [pax/h]. |
| 69 | [`erlang_c`](simulation-core/metro.py#L69) | `lam, mu, c` → `dict[str, float]` | M/M/c queue: wait probability, mean queue wait W_q and length L_q. |
| 95 | [`logit_mode_shares`](simulation-core/metro.py#L95) | `costs, theta, wait_weight, fares, vot, fixed_penalty` → `dict[str, Any]` | Multinomial logit mode shares P_m = exp(-theta*C_m)/sum. |
| 118 | [`generalized_cost`](simulation-core/metro.py#L118) | `t_in_vehicle, t_wait, fare, vot, omega, penalty` → `float` | C_m = t_inveh + omega*t_wait + fare/VOT + pi  (minutes-equivalent). |
| 130 | [`metro_to_road_shift`](simulation-core/metro.py#L130) | `pax_demand, base_shares, disrupted_shares, occupancy, road_modes` → `dict[str, Any]` | Delta road vehicles when metro share drops (§6.5). |
| 155 | [`line_cascade`](simulation-core/metro.py#L155) | `capacities, loads, disrupted, phi` → `dict[str, Any]` | Redistribute stranded passengers of a disrupted line (§6.6). |

#### `microscopic.py` — IDM car-following và MOBIL lane change; chưa được nối vào CTM run mặc định.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 31 | [`idm_acceleration`](simulation-core/microscopic.py#L31) | `v, v_lead, gap, params` → `float` | IDM acceleration for follower at speed v behind leader at v_lead. |
| 56 | [`idm_equilibrium_spacing`](simulation-core/microscopic.py#L56) | `v, params` → `float` | Equilibrium gap s_e(v) where IDM acceleration is zero. |
| 63 | [`idm_equilibrium_flow`](simulation-core/microscopic.py#L63) | `v, params` → `float` | Equilibrium flow per lane in veh/h at speed v. |
| 70 | [`idm_jam_density`](simulation-core/microscopic.py#L70) | `params` → `float` | Jam density in veh/km: 1/(s0 + l_veh). |
| 76 | [`idm_step`](simulation-core/microscopic.py#L76) | `v, x, v_lead, gap, dt, params` → `tuple[float, float]` | One semi-implicit Euler step; returns (v_new, x_new). |
| 92 | [`_idm_for_mobil`](simulation-core/microscopic.py#L92) | `v, v_lead, gap` → `float` | Hàm `_idm_for_mobil` của module `microscopic.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 96 | [`mobil_lane_change`](simulation-core/microscopic.py#L96) | `v, lead_v, lead_gap, follower_v, follower_gap, t_lead_v, t_lead_gap, t_fo…` → `dict[str, Any]` | MOBIL incentive/safety check; returns decision plus diagnostics. |

#### `middleware.py` — Cookie, session và same-origin helpers cho Python legacy HTTP.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 15 | [`class AuthenticationMiddleware`](simulation-core/middleware.py#L15) | `` | Resolve server-side cookie sessions and guard the simulation application. |
| 19 | [`AuthenticationMiddleware.requires_authentication`](simulation-core/middleware.py#L19) | `method, path` → `bool` | Hàm `requires_authentication` của module `middleware.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 30 | [`AuthenticationMiddleware.session_token`](simulation-core/middleware.py#L30) | `cookie_header` → `str \| None` | Hàm `session_token` của module `middleware.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 46 | [`AuthenticationMiddleware.same_origin_request`](simulation-core/middleware.py#L46) | `origin, referer, host` → `bool` | Hàm `same_origin_request` của module `middleware.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 72 | [`AuthenticationMiddleware.session_cookie`](simulation-core/middleware.py#L72) | `token, secure` → `str` | Hàm `session_cookie` của module `middleware.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 80 | [`AuthenticationMiddleware.cleared_session_cookie`](simulation-core/middleware.py#L80) | `secure` → `str` | Hàm `cleared_session_cookie` của module `middleware.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |

#### `mms.py` — Method of Manufactured Solutions cho phương trình nhiệt 1D; không phải MMS SWE2D.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 17 | [`exact_solution`](simulation-core/mms.py#L17) | `x, t, D, L` → `float` | Hàm `exact_solution` của module `mms.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 21 | [`ftcs_heat`](simulation-core/mms.py#L21) | `nx, D, L, t_final, dt` → `tuple[list[float], float]` | Solve u_t = D u_xx, u(0)=u(L)=0, u(x,0)=sin(pi x/L). |
| 49 | [`mms_convergence`](simulation-core/mms.py#L49) | `D, L, t_final, grid_sizes` → `dict[str, Any]` | Run MMS on three grids; return L2 errors and observed order. |

#### `montecarlo.py` — Ensemble sampling, thống kê confidence interval và Grid Convergence Index.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 16 | [`grid_convergence_index`](simulation-core/montecarlo.py#L16) | `f_coarse, f_medium, f_fine, r, safety_factor` → `dict[str, float]` | Richardson/GCI estimate on three systematically refined grids. |
| 47 | [`monte_carlo_summary`](simulation-core/montecarlo.py#L47) | `samples, confidence` → `dict[str, float]` | Mean, std, percentiles, and normal-approx confidence interval. |
| 61 | [`monte_carlo_summary.pct`](simulation-core/montecarlo.py#L61) | `q` → `float` | Hàm `pct` của module `montecarlo.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 84 | [`run_ensemble`](simulation-core/montecarlo.py#L84) | `fn, n_runs, seed, **kwargs` → `dict[str, Any]` | Run fn(seed_i, **kwargs) n times deterministically and summarize. |

#### `mpc.py` — MPC rời rạc rất gọn cho một cell bơm/cổng.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 18 | [`simulate_depths`](simulation-core/mpc.py#L18) | `depths, inflows, areas, actions, dt, steps` → `list[list[float]]` | Roll forward depths; returns trajectory including initial state. |
| 40 | [`mpc_control`](simulation-core/mpc.py#L40) | `depths, inflows, areas, pump_capacity, dt, horizon, n_controlled, action_…` → `dict[str, Any]` | One MPC step: choose actions for the first `n_controlled` cells. |

#### `multirate.py` — Ví dụ tích phân fast/slow Euler/RK2, minh họa ghép thời gian.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 18 | [`multirate_euler`](simulation-core/multirate.py#L18) | `fast_rhs, slow_rhs, y_fast0, y_slow0, t_span, h_slow, substeps` → `dict[str, Any]` | Multirate forward Euler. |
| 51 | [`multirate_rk2`](simulation-core/multirate.py#L51) | `fast_rhs, slow_rhs, y_fast0, y_slow0, t_span, h_slow, substeps` → `dict[str, Any]` | Multirate midpoint (RK2) on the fast layer, Euler on the slow layer. |
| 82 | [`queue_to_ctm_example`](simulation-core/multirate.py#L82) | `demand_per_step, capacity_per_step, queue0, cell0, t_span, h_slow, substeps` → `dict[str, Any]` | Slow origin queue -> fast 2-cell linear reservoir chain (CTM analogue). |
| 100 | [`queue_to_ctm_example.fast_rhs`](simulation-core/multirate.py#L100) | `yf, ys, _t` → `list[float]` | Hàm `fast_rhs` của module `multirate.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 106 | [`queue_to_ctm_example.slow_rhs`](simulation-core/multirate.py#L106) | `yf, ys, _t` → `list[float]` | Hàm `slow_rhs` của module `multirate.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |

#### `multirate_coupling.py` — Ghép Flood-lite 60s và CTM 5s trong một module analysis riêng.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 46 | [`_build_cells`](simulation-core/multirate_coupling.py#L46) | `` → `list[dict[str, Any]]` | Replicates simulator._run_once cell construction (kept in sync manually). |
| 84 | [`_minute_impact`](simulation-core/multirate_coupling.py#L84) | `flood_point, states, edge_depth_mode` → `dict[str, dict[str, Any]]` | Advance the hysteresis impact filter by one flood minute. |
| 104 | [`run_two_rate_scenario`](simulation-core/multirate_coupling.py#L104) | `payload, couple_flood, rainfall_profile, traffic_to_hydrology, runoff_per…` → `dict[str, Any]` | Interleaved multirate run: flood-lite (1/min) drives CTM (5 s). |
| 364 | [`_link_results`](simulation-core/multirate_coupling.py#L364) | `counts, cells, scenario, last_impact` → `list[dict[str, Any]]` | Hàm `_link_results` của module `multirate_coupling.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |

#### `nsga2.py` — NSGA-II multi-objective optimizer (phiên bản rút gọn).

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 16 | [`_dominates`](simulation-core/nsga2.py#L16) | `a, b` → `bool` | Hàm `_dominates` của module `nsga2.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 20 | [`non_dominated_sort`](simulation-core/nsga2.py#L20) | `objectives` → `list[list[int]]` | Return fronts: front 0 = Pareto front. |
| 41 | [`crowding_distance`](simulation-core/nsga2.py#L41) | `front, objectives` → `dict[int, float]` | Crowding distance per individual in a front (boundary = inf). |
| 61 | [`nsga2`](simulation-core/nsga2.py#L61) | `evaluate, bounds, pop_size, generations, seed, eta_c, eta_m, mutation_prob` → `dict[str, Any]` | Run NSGA-II; evaluate(x) returns list of objective values (minimize). |
| 84 | [`nsga2.rand_individual`](simulation-core/nsga2.py#L84) | `` → `list[float]` | Hàm `rand_individual` của module `nsga2.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 87 | [`nsga2.sbx`](simulation-core/nsga2.py#L87) | `p1, p2` → `list[float]` | Hàm `sbx` của module `nsga2.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 110 | [`nsga2.mutate`](simulation-core/nsga2.py#L110) | `x` → `list[float]` | Hàm `mutate` của module `nsga2.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |

#### `optimize.py` — PID, SPSA, weighted-sum, epsilon constraint, pre-pump LP và threshold policy.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 18 | [`class PIDController`](simulation-core/optimize.py#L18) | `` | Discrete PID in velocity (incremental) form with output clamp. |
| 21 | [`PIDController.__init__`](simulation-core/optimize.py#L21) | `kp, ki, kd, setpoint, output_min, output_max, integral_limit` → `None` | Hàm `__init__` của module `optimize.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 45 | [`PIDController.reset`](simulation-core/optimize.py#L45) | `` → `None` | Hàm `reset` của module `optimize.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 50 | [`PIDController.step`](simulation-core/optimize.py#L50) | `measurement, dt` → `float` | Advance one step (velocity form) and return clamped output. |
| 75 | [`spsa_calibrate`](simulation-core/optimize.py#L75) | `objective, x0, iterations, a, c, alpha, gamma, A, seed` → `dict[str, Any]` | SPSA gradient-free minimization of ``objective(x)``. |
| 133 | [`weighted_sum_search`](simulation-core/optimize.py#L133) | `objectives, weights, candidates` → `dict` | Weighted-sum scalarization over a discrete candidate set (§11 multiobjective). |
| 157 | [`epsilon_constraint`](simulation-core/optimize.py#L157) | `primary, secondary, epsilon, candidates, secondary_tolerance` → `dict` | Epsilon-constraint: minimize primary s.t. secondary <= epsilon. |
| 180 | [`pump_ahead_lp`](simulation-core/optimize.py#L180) | `inflow_m3s, cost_per_m3, dt_s, v0_m3, vmax_m3, vtarget_m3, qmax_m3s` → `dict[str, Any]` | Pre-storm pump scheduling LP (spec 11.4, T). |
| 258 | [`naive_threshold_pump`](simulation-core/optimize.py#L258) | `inflow_m3s, dt_s, v0_m3, threshold_frac, vmax_m3, qmax_m3s` → `dict[str, Any]` | Naive policy: pump at qmax only when V > threshold_frac * Vmax. |

#### `powergrid.py` — DC power flow, PTDF/LODF, N-1 screen và một số dispatch/OPF reduced.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 19 | [`build_B_bus`](simulation-core/powergrid.py#L19) | `n_bus, branches, ref` → `list[list[float]]` | DC susceptance matrix B (n x n), reference bus grounded. |
| 42 | [`_solve_linear`](simulation-core/powergrid.py#L42) | `A, b` → `list[float]` | Gaussian elimination with partial pivoting. |
| 59 | [`ptdf`](simulation-core/powergrid.py#L59) | `n_bus, branches, ref` → `dict[str, Any]` | PTDF matrix: rows = branches (u->v), cols = buses (excl. ref). |
| 98 | [`lodf`](simulation-core/powergrid.py#L98) | `n_bus, branches, ref` → `list[list[float]]` | LODF[l][k] = loading of branch l after outage of branch k. |
| 112 | [`lodf.ptdf_between`](simulation-core/powergrid.py#L112) | `l_idx, inj, wdr` → `float` | Hàm `ptdf_between` của module `powergrid.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 115 | [`lodf.ptdf_between.X`](simulation-core/powergrid.py#L115) | `bus` | Hàm `X` của module `powergrid.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 127 | [`lodf.ptdf_bus`](simulation-core/powergrid.py#L127) | `l, bus` → `float` | Hàm `ptdf_bus` của module `powergrid.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 147 | [`dc_power_flow`](simulation-core/powergrid.py#L147) | `n_bus, branches, injections, ref` → `dict[str, Any]` | Solve DC power flow; returns bus angles and branch flows. |
| 174 | [`economic_dispatch`](simulation-core/powergrid.py#L174) | `demand_mw, generators` → `dict` | Merit-order economic dispatch ignoring network constraints (§9-lite). |
| 213 | [`battery_arbitrage`](simulation-core/powergrid.py#L213) | `prices, capacity_mwh, power_mw, eta_charge, eta_discharge, soc0` → `dict` | Greedy battery arbitrage: charge at local minima, discharge at maxima. |
| 262 | [`wind_power_fraction`](simulation-core/powergrid.py#L262) | `v, v_ci, v_r, v_co, pr_mw` → `dict[str, Any]` | Wind turbine power curve (spec 9.4, T). |
| 292 | [`pv_power_kw`](simulation-core/powergrid.py#L292) | `irradiance_wm2, area_m2, eta, temp_c, gamma` → `dict[str, Any]` | PV array output (spec 9.4, T): P = eta*A*G*(1 - gamma*(Tc-25)). |
| 313 | [`n1_security`](simulation-core/powergrid.py#L313) | `n_bus, branches, injections, ratings_mw, ref` → `dict[str, Any]` | N-1 security screening via LODF (spec 9.3, T). |
| 370 | [`dc_opf_lp`](simulation-core/powergrid.py#L370) | `n_bus, branches, generators, loads, ratings_mw, ref` → `dict[str, Any]` | DC-OPF approximated as LP via scipy HiGHS (spec 9.5, reduced). |

#### `resilience.py` — Resilience triangle và bốn chiều Bruneau rút gọn.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 19 | [`resilience_triangle`](simulation-core/resilience.py#L19) | `functionality, q0, dt` → `dict[str, Any]` | Resilience as normalized area under the functionality curve. |
| 52 | [`bruneau_dimensions`](simulation-core/resilience.py#L52) | `robustness, redundancy, resourcefulness, rapidity` → `dict[str, Any]` | Geometric mean of the four Bruneau resilience dimensions. |

#### `rgcn.py` — Forward pass R-GCN theo quan hệ; không có pipeline train model đầy đủ.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 18 | [`rgcn_forward`](simulation-core/rgcn.py#L18) | `node_features, relations, weights_self, weights_rel, activation` → `dict[str, Any]` | One R-GCN propagation step. |
| 78 | [`rgcn_multi_layer`](simulation-core/rgcn.py#L78) | `node_features, relations, layer_params, activation` → `dict[str, Any]` | Stack several R-GCN layers (each with self + per-relation weights). |

#### `sectorpack.py` — SPF-lite: service level, cascade, degrade ladder; không phải các sector pack đầy đủ.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 22 | [`service_level`](simulation-core/sectorpack.py#L22) | `phi` → `dict[str, Any]` | Classify a service level phi into SPF bands (spec 1.2, reduced). |
| 39 | [`cascade_step`](simulation-core/sectorpack.py#L39) | `phi, edges` → `dict[str, Any]` | One synchronous RSM propagation round (spec 1.5, reduced). |
| 80 | [`cascade_to_fixpoint`](simulation-core/sectorpack.py#L80) | `phi0, edges, max_rounds, tol` → `dict[str, Any]` | Iterate cascade_step until phi stabilizes. |
| 104 | [`degrade_ladder_step`](simulation-core/sectorpack.py#L104) | `level, median_wall_s, budget_s, spike_wall_s, kappa_spike, steps_over_budget` → `dict[str, Any]` | SPF/degrade ladder transition (spec 1.12 + inv 13.3.5, reduced). |

#### `server.py` — Python HTTP service nội bộ + legacy standalone pages.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 49 | [`class HanoiCityHTTPServer`](simulation-core/server.py#L49) | `` | Threaded local-only HTTP server holding an in-memory run store. |
| 55 | [`HanoiCityHTTPServer.__init__`](simulation-core/server.py#L55) | `server_address, run_store, database_path` → `None` | Hàm `__init__` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 72 | [`class HanoiCityHandler`](simulation-core/server.py#L72) | `` | Class gom trạng thái và hành vi có cùng trách nhiệm. |
| 76 | [`HanoiCityHandler._store`](simulation-core/server.py#L76) | `` → `InMemoryRunStore \| SQLiteDatabase` | Hàm `_store` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 83 | [`HanoiCityHandler._auth`](simulation-core/server.py#L83) | `` → `AuthService` | Hàm `_auth` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 90 | [`HanoiCityHandler._auth_middleware`](simulation-core/server.py#L90) | `` → `AuthenticationMiddleware` | Hàm `_auth_middleware` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 97 | [`HanoiCityHandler._cookie_secure`](simulation-core/server.py#L97) | `` → `bool` | Hàm `_cookie_secure` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 103 | [`HanoiCityHandler._session_token`](simulation-core/server.py#L103) | `` → `str \| None` | Hàm `_session_token` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 106 | [`HanoiCityHandler._current_user`](simulation-core/server.py#L106) | `` → `dict[str, Any] \| None` | Hàm `_current_user` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 109 | [`HanoiCityHandler.do_GET`](simulation-core/server.py#L109) | `` → `None` | Hàm `do_GET` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 274 | [`HanoiCityHandler.do_POST`](simulation-core/server.py#L274) | `` → `None` | Hàm `do_POST` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 461 | [`HanoiCityHandler._handle_internal_simulation`](simulation-core/server.py#L461) | `path` → `None` | Hàm `_handle_internal_simulation` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 502 | [`HanoiCityHandler._internal_access_allowed`](simulation-core/server.py#L502) | `` → `bool` | Hàm `_internal_access_allowed` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 518 | [`HanoiCityHandler._handle_list_simulations`](simulation-core/server.py#L518) | `query` → `None` | Hàm `_handle_list_simulations` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 547 | [`HanoiCityHandler._handle_compare_simulations`](simulation-core/server.py#L547) | `query` → `None` | Hàm `_handle_compare_simulations` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 578 | [`HanoiCityHandler._handle_replay_simulation`](simulation-core/server.py#L578) | `run_id` → `None` | Hàm `_handle_replay_simulation` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 607 | [`HanoiCityHandler._read_json_body`](simulation-core/server.py#L607) | `` → `tuple[bool, Any]` | Đọc dữ liệu/configuration từ nguồn được chỉ định. |
| 646 | [`HanoiCityHandler.log_message`](simulation-core/server.py#L646) | `format, *args` → `None` | Hàm `log_message` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 651 | [`HanoiCityHandler._send_problem`](simulation-core/server.py#L651) | `status, title, detail, type_uri, code, headers` → `None` | Hàm `_send_problem` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 676 | [`HanoiCityHandler._send_redirect`](simulation-core/server.py#L676) | `location` → `None` | Hàm `_send_redirect` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 684 | [`HanoiCityHandler._send_json`](simulation-core/server.py#L684) | `status, payload, content_type, headers` → `None` | Hàm `_send_json` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 696 | [`HanoiCityHandler._send_bytes`](simulation-core/server.py#L696) | `status, body, content_type, cache_control, headers` → `None` | Hàm `_send_bytes` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 724 | [`create_server`](simulation-core/server.py#L724) | `host, port, run_store, database_path` → `HanoiCityHTTPServer` | Create a configured local-only HTTP server instance. |
| 736 | [`main`](simulation-core/server.py#L736) | `` → `None` | Hàm `main` của module `server.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |

#### `shallowwater.py` — Saint-Venant 1D Rusanov/hydrostatic reconstruction benchmark.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 20 | [`_finite`](simulation-core/shallowwater.py#L20) | `value, name` → `float` | Hàm `_finite` của module `shallowwater.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 29 | [`_physical_flux`](simulation-core/shallowwater.py#L29) | `h, q` → `tuple[float, float]` | Homogeneous Saint-Venant flux; bed source is handled well-balanced. |
| 37 | [`_wavespeed`](simulation-core/shallowwater.py#L37) | `h, q` → `float` | Hàm `_wavespeed` của module `shallowwater.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 43 | [`_rusanov_hydrostatic_interface`](simulation-core/shallowwater.py#L43) | `h_left, q_left, z_left, h_right, q_right, z_right` → `tuple[float, float, float]` | Return mass flux, left momentum flux, right momentum flux. |
| 72 | [`rusanov_step`](simulation-core/shallowwater.py#L72) | `h, q, dx, dt, bed, friction_manning` → `tuple[list[float], list[float]]` | Advance one conservative finite-volume step. |
| 151 | [`simulate_dam_break`](simulation-core/shallowwater.py#L151) | `length_m, nx, h_left, h_right, t_end, cfl, sample_every` → `dict[str, Any]` | Flat-bed 1-D dam-break verification case with adaptive CFL stepping. |
| 184 | [`simulate_dam_break.record`](simulation-core/shallowwater.py#L184) | `` → `dict[str, Any]` | Hàm `record` của module `shallowwater.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |

#### `shallowwater2d.py` — Saint-Venant 2D flat-bed dam-break benchmark lịch sử.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 22 | [`_finite_positive`](simulation-core/shallowwater2d.py#L22) | `name, value` → `float` | Hàm `_finite_positive` của module `shallowwater2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 29 | [`simulate_dam_break_2d`](simulation-core/shallowwater2d.py#L29) | `nx, ny, dx, dy, h_left, h_right, split_x, t_end, cfl, sample_every` → `dict[str, Any]` | Run a 2-D dam-break with adaptive CFL stepping and closed boundaries. |
| 66 | [`simulate_dam_break_2d.idx`](simulation-core/shallowwater2d.py#L66) | `i, j` → `int` | Hàm `idx` của module `shallowwater2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 69 | [`simulate_dam_break_2d.snapshot`](simulation-core/shallowwater2d.py#L69) | `step, elapsed` → `dict[str, Any]` | Hàm `snapshot` của module `shallowwater2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |

#### `shield.py` — Runtime safety shield/OOD logic ở mức reduced finite-state.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 19 | [`shield_filter`](simulation-core/shield.py#L19) | `state, proposed_action, constraints, max_correction` → `dict[str, Any]` | Repair proposed_action so post-action state satisfies constraints. |
| 61 | [`ood_score`](simulation-core/shield.py#L61) | `x, reference_mean, reference_std, threshold` → `dict[str, Any]` | Mahalanobis-style OOD score using diagonal covariance. |
| 85 | [`shield_with_backup`](simulation-core/shield.py#L85) | `state, proposed_action, backup_action, constraints, apply_fn` → `dict[str, Any]` | One-step-ahead shield with verified backup (§14, lite synthesis). |
| 102 | [`shield_with_backup.default_apply`](simulation-core/shield.py#L102) | `s, a` | Hàm `default_apply` của module `shield.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 110 | [`shield_with_backup.satisfies`](simulation-core/shield.py#L110) | `s` → `bool` | Hàm `satisfies` của module `shield.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 144 | [`cmdp_value_iteration`](simulation-core/shield.py#L144) | `states, actions, transitions, reward, cost, cost_budget, gamma, lam_grid,…` → `dict[str, Any]` | Constrained MDP via Lagrangian penalized value iteration (§14-lite). |
| 241 | [`maximal_invariant_set`](simulation-core/shield.py#L241) | `states, actions, transitions, safe_states, max_iter` → `dict[str, Any]` | Maximal controlled invariant subset of safe_states (spec 14.5, reduced). |

#### `si.py` — Structural identifiability/rank diagnostic, không phải chứng minh nhận dạng toàn cục.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 26 | [`_state_vars`](simulation-core/si.py#L26) | `state_names` | Hàm `_state_vars` của module `si.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 32 | [`lie_derivative_series`](simulation-core/si.py#L32) | `output_exprs, state_names, rhs_exprs, param_names, order` → `dict[str, Any]` | Compute Lie derivatives L_f^k h of outputs along the vector field. |
| 55 | [`lie_derivative_series.parse`](simulation-core/si.py#L55) | `s` | Hàm `parse` của module `si.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 78 | [`structural_identifiability_check`](simulation-core/si.py#L78) | `output_exprs, state_names, rhs_exprs, param_names, order, tol` → `dict[str, Any]` | Rank-based structural identifiability diagnostic (reduced, U). |

#### `signals.py` — Webster fixed-time splits, green wave và max-pressure reduced helper.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 14 | [`flow_ratio`](simulation-core/signals.py#L14) | `q_vph, saturation_vph` → `float` | Degree of saturation y = q / s used by Webster's method. |
| 23 | [`webster_plan`](simulation-core/signals.py#L23) | `approaches, cycle_s, lost_time_s, max_sum_y` → `dict[str, Any]` | Compute Webster green splits for a two-phase fixed-time plan. |
| 64 | [`webster_uniform_delay`](simulation-core/signals.py#L64) | `flow_vph, saturation_vph, green_s, cycle_s, lost_time_s` → `float` | Webster uniform control delay per vehicle (seconds). |
| 96 | [`evaluate_plan`](simulation-core/signals.py#L96) | `approaches, plan` → `list[dict[str, Any]]` | Attach uniform delay and degree of saturation to each approach. |
| 125 | [`green_wave_offsets`](simulation-core/signals.py#L125) | `distances_m, speed_mps, cycle_s, weights` → `dict` | Closed-form green-wave offsets (§5.6 simplified, MVP). |
| 168 | [`max_pressure_step`](simulation-core/signals.py#L168) | `node_occupancy, link_occupancy, movements, capacity_per_step` → `dict` | One max-pressure (Varaiya) signal phase selection (§5, MBP-lite). |
| 214 | [`max_pressure_schedule`](simulation-core/signals.py#L214) | `movements, link_storage, capacity_per_step, n_steps, min_green_steps, dem…` → `dict` | Multi-step max-pressure (Varaiya) with spillback + min green (§5, MBP-lite). |

#### `simulator.py` — Core CTM deterministic simulation, baseline/intervention, per-cell snapshots và digest.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 62 | [`validate_request`](simulation-core/simulator.py#L62) | `payload` → `dict[str, Any]` | Validate the public simulation request and return its normalized form. |
| 67 | [`_triangular_parameters`](simulation-core/simulator.py#L67) | `link` → `tuple[float, float, float, float]` | Hàm `_triangular_parameters` của module `simulator.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 76 | [`_keyed_demand_factor`](simulation-core/simulator.py#L76) | `seed, step` → `float` | A small, repeatable demand pulse without runtime-dependent random state. |
| 82 | [`_effective_cell_waves`](simulation-core/simulator.py#L82) | `cell, capacity_factor, speed_factor` → `tuple[float, float]` | Hàm `_effective_cell_waves` của module `simulator.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 105 | [`_waterfill`](simulation-core/simulator.py#L105) | `caps, weights, total` → `list[float]` | Allocate a constrained node capacity with weighted max-min water-filling. |
| 156 | [`_node_flows`](simulation-core/simulator.py#L156) | `sending, receiving, turning_proportions, priorities` → `tuple[list[float], list[list[float]]]` | Return FIFO-constrained incoming and movement flows for one node. |
| 263 | [`_linear_ctm_topology`](simulation-core/simulator.py#L263) | `cell_count` → `dict[str, Any]` | Hàm `_linear_ctm_topology` của module `simulator.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 273 | [`_validate_ctm_topology`](simulation-core/simulator.py#L273) | `topology, cell_count` → `dict[str, Any]` | Validate cell-to-cell routing so each cell has one upstream and downstream node. |
| 291 | [`_validate_ctm_topology.checked_indexes`](simulation-core/simulator.py#L291) | `raw, label` → `list[int]` | Kiểm tra một bất biến/điều kiện hợp lệ và trả kết quả hoặc lỗi rõ ràng. |
| 380 | [`_network_ctm_topology`](simulation-core/simulator.py#L380) | `cells` → `dict[str, Any]` | Hàm `_network_ctm_topology` của module `simulator.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 441 | [`_simulate_ctm`](simulation-core/simulator.py#L441) | `cells, demand_per_step, exit_capacity_per_step, step_seconds, cell_length…` → `dict[str, Any]` | Tích phân trạng thái mô phỏng qua các bước thời gian. |
| 664 | [`_digest`](simulation-core/simulator.py#L664) | `value` → `str` | Hàm `_digest` của module `simulator.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 669 | [`_run_once`](simulation-core/simulator.py#L669) | `scenario, reduction_percent, impact_steps` → `dict[str, Any]` | Điều phối một lần chạy/episode/ensemble và tổng hợp kết quả. |
| 945 | [`_free_speed_mps`](simulation-core/simulator.py#L945) | `` → `float` | Hàm `_free_speed_mps` của module `simulator.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 949 | [`_cell_speed_kmh`](simulation-core/simulator.py#L949) | `cell, count, capacity_factor, speed_factor` → `float` | Hàm `_cell_speed_kmh` của module `simulator.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 984 | [`_cell_state_records`](simulation-core/simulator.py#L984) | `cells, counts, capacity_factors, speed_factors` → `list[dict[str, Any]]` | Serialize CTM state per physical cell for API and 3-D presentation. |
| 1067 | [`_average_speed_kmh`](simulation-core/simulator.py#L1067) | `cells, counts, capacity_factors, speed_factors` → `float` | Hàm `_average_speed_kmh` của module `simulator.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 1100 | [`_link_average_speed_kmh`](simulation-core/simulator.py#L1100) | `cells, counts, indexes, capacity_factor, speed_factor` → `float` | Hàm `_link_average_speed_kmh` của module `simulator.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 1122 | [`run_scenario`](simulation-core/simulator.py#L1122) | `payload` → `dict[str, Any]` | Run baseline and intervention with the same deterministic scenario inputs. |

#### `store.py` — In-memory bounded storage cho standalone cũ; không thay MongoDB của API mới.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 14 | [`class InMemoryRunStore`](simulation-core/store.py#L14) | `` | Bounded FIFO/LRU in-memory store keyed by baseline run_id. |
| 20 | [`InMemoryRunStore.__init__`](simulation-core/store.py#L20) | `max_runs` → `None` | Hàm `__init__` của module `store.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 27 | [`InMemoryRunStore.save`](simulation-core/store.py#L27) | `simulation_result, owner_user_id` → `dict[str, Any]` | Store a complete simulation response and return its summary record. |
| 52 | [`InMemoryRunStore.get`](simulation-core/store.py#L52) | `run_id, owner_user_id` → `dict[str, Any] \| None` | Return stored record (including result and created_at_utc) or None. |
| 66 | [`InMemoryRunStore.list_summaries`](simulation-core/store.py#L66) | `limit, owner_user_id` → `list[dict[str, Any]]` | Return most recent run summaries, newest first. |
| 79 | [`InMemoryRunStore.count`](simulation-core/store.py#L79) | `owner_user_id` → `int` | Hàm `count` của module `store.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 89 | [`InMemoryRunStore._summarize`](simulation-core/store.py#L89) | `record` → `dict[str, Any]` | Chuyển kết quả sang dạng tóm tắt/trao đổi dữ liệu. |
| 117 | [`compare_stored_runs`](simulation-core/store.py#L117) | `base_record, alt_record` → `dict[str, Any]` | Compare two stored simulation runs on the same provenance/KPI frame. |

#### `swe2d.py` — Saint-Venant 2D depth-averaged trên terrain; hydrostatic reconstruction/Rusanov + Manning + nguồn/biên/sự kiện.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 31 | [`class SWE2DError`](simulation-core/swe2d.py#L31) | `` | Invalid solver input or a failed run. |
| 35 | [`_velocity`](simulation-core/swe2d.py#L35) | `q, h, h_dry` → `np.ndarray` | Hàm `_velocity` của module `swe2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 39 | [`_pad`](simulation-core/swe2d.py#L39) | `h, qx, qy, z, bc` | Hàm `_pad` của module `swe2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 66 | [`_directional_fluxes`](simulation-core/swe2d.py#L66) | `hp, qn, qt, zp, h_dry` | Fluxes through the faces normal to axis 1 for the interior rows of padded arrays. |
| 90 | [`apply_manning_friction`](simulation-core/swe2d.py#L90) | `h, qx, qy, dt, n_manning, h_dry` | Semi-implicit Manning friction: q <- q / (1 + dt g n^2 /u/ / h^(4/3)); zero below h_dry. |
| 99 | [`simulate`](simulation-core/swe2d.py#L99) | `z, dx, dy, t_end, h0, rain_mm_h, infiltration_mm_h, manning_n, bc, inflow…` → `dict[str, Any]` | Run the solver; ``z`` and ``h0`` are arrays of shape ``(ny, nx)`` (row 0 = south). |
| 160 | [`simulate.snap`](simulation-core/swe2d.py#L160) | `time` → `None` | Hàm `snap` của module `swe2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 246 | [`synthetic_river_plain`](simulation-core/swe2d.py#L246) | `nx, ny, dx, dy` → `dict[str, Any]` | Synthetic river corridor between two levees, with a polder (flood plain) behind the east levee. |
| 284 | [`_speed_fields`](simulation-core/swe2d.py#L284) | `frame` → `tuple[np.ndarray, np.ndarray]` | Hàm `_speed_fields` của module `swe2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 289 | [`run_flood_scene`](simulation-core/swe2d.py#L289) | `nx, ny, cell_m, t_end_s, rain_excess_mm_h, infiltration_mm_h, manning_n, …` → `dict[str, Any]` | Run the full SWE on a synthetic or user-supplied terrain and package it for the viewer. |

#### `urban_flood2d.py` — Local-inertial và diffusive-wave 2D reduced models trên bed grid.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 30 | [`_number`](simulation-core/urban_flood2d.py#L30) | `value, name` → `float` | Hàm `_number` của module `urban_flood2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 39 | [`_grid_values`](simulation-core/urban_flood2d.py#L39) | `value, count, name, minimum, maximum, strictly_positive` → `list[float]` | Hàm `_grid_values` của module `urban_flood2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 59 | [`_pump_stations`](simulation-core/urban_flood2d.py#L59) | `raw, count` → `list[dict[str, Any]]` | Hàm `_pump_stations` của module `urban_flood2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 104 | [`_drainage_pipes`](simulation-core/urban_flood2d.py#L104) | `raw, count` → `list[dict[str, Any]]` | Normalize full-pipe Manning outlets and compute their nominal capacity. |
| 140 | [`_face_flow_local_inertial`](simulation-core/urban_flood2d.py#L140) | `h, bed, q_old, nx, ny, dx, dy, dt, manning, wet_depth` → `tuple[list[float], list[float]]` | Hàm `_face_flow_local_inertial` của module `urban_flood2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 182 | [`_face_flow_diffusive`](simulation-core/urban_flood2d.py#L182) | `h, bed, nx, ny, dx, dy, manning, wet_depth, min_slope` → `tuple[list[float], list[float], float]` | Hàm `_face_flow_diffusive` của module `urban_flood2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 221 | [`_limit_and_apply_fluxes`](simulation-core/urban_flood2d.py#L221) | `volumes, qx, qy, nx, ny, dx, dy, dt` → `tuple[list[float], list[float], list[float]]` | Apply antisymmetric face fluxes with a donor-cell positivity limiter. |
| 281 | [`simulate_urban_flood_2d`](simulation-core/urban_flood2d.py#L281) | `nx, ny, dx_m, dy_m, bed_elevation_m, initial_depth_m, rainfall_mm_per_hou…` → `dict[str, Any]` | Simulate a DEM-backed (or explicitly synthetic) 2-D flood grid. |
| 385 | [`simulate_urban_flood_2d.depths_now`](simulation-core/urban_flood2d.py#L385) | `` → `list[float]` | Hàm `depths_now` của module `urban_flood2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 388 | [`simulate_urban_flood_2d.snapshot`](simulation-core/urban_flood2d.py#L388) | `` → `dict[str, Any]` | Hàm `snapshot` của module `urban_flood2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 631 | [`_cell_velocity_x`](simulation-core/urban_flood2d.py#L631) | `qx, nx, ny, depth` → `list[float]` | Hàm `_cell_velocity_x` của module `urban_flood2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |
| 645 | [`_cell_velocity_y`](simulation-core/urban_flood2d.py#L645) | `qy, nx, ny, depth` → `list[float]` | Hàm `_cell_velocity_y` của module `urban_flood2d.py`; xem mô tả và implementation tại dòng nguồn được dẫn. |

#### `waterquality.py` — Streeter–Phelps dissolved oxygen sag model rút gọn.

| Dòng | Tên | Tham số chính | Ý nghĩa |
|---:|---|---|---|
| 20 | [`streeter_phelps`](simulation-core/waterquality.py#L20) | `t, L0, K1, K2, D0` → `float` | Dissolved-oxygen deficit D(t) [mg/L]. |
| 38 | [`critical_time`](simulation-core/waterquality.py#L38) | `L0, K1, K2, D0` → `float \| None` | Time of minimum dissolved oxygen (maximum deficit). |
| 71 | [`do_profile`](simulation-core/waterquality.py#L71) | `t_values, L0, K1, K2, DO_sat, D0` → `list[dict]` | Return DO (mg/L) and deficit along a reach for each time. |

### 12.4. Các module nên đọc sâu nhất

**`simulator.py`**
- `_triangular_parameters()` chuyển thông số link thành tham số FD tam giác.
- `_waterfill()` phân bổ capacity có trọng số mà không vượt cap.
- `_node_flows()` giải ràng buộc dòng vào/ra tại junction, bao gồm FIFO/movements.
- `_simulate_ctm()` là vòng time-step: sending/receiving → flux → state update → queue/mass balance.
- `_run_once()` tạo cell network, lập schedules, gọi CTM, ghi snapshot và tính link metrics.
- `_cell_state_records()` serialize state từng cell cho API/viewer.
- `run_scenario()` chạy baseline và intervention trên cùng scenario/provenance để so sánh.

**`hydrology.py`**
- IDF generator tạo rainfall block theo phút.
- SCS-CN biến rainfall thành excess runoff.
- D8 graph/routing truyền thể tích giữa catchment cells.
- Manning/overflow/drainage/pump là các quy tắc rút nước.
- `run_flood_lite()` điều phối thời gian, substeps và volume ledger.

**`analysis.py`**
- Các `_analysis_*` là adapters: lấy scenario/params và gọi module chuyên biệt.
- `_scs_cn_excess_series_mm_per_hour()` tạo chuỗi excess cho solver lưới.
- `_analysis_swe2d()` / `_analysis_urban_flood2d()` là hai handler riêng.
- `validate_analysis_request()` validate envelope.
- `run_analysis()` gọi baseline once rồi dispatch từng module.

**`swe2d.py`**
- `_velocity()` suy ra u/q từ discharge và depth, chặn chia cho vùng khô.
- `_pad()` tạo ghost cells cho biên wall/open.
- `_directional_fluxes()` tính face flux theo hướng đang sweep.
- `apply_manning_friction()` áp ma sát Manning bán ẩn.
- `simulate()` là solver chính: kiểm tra grid/BC, bước dt theo CFL, cập nhật flux + nguồn, tạo frames và ledger.
- `synthetic_river_plain()` tạo terrain thử nghiệm sông/đê/polder.
- `_speed_fields()` tính velocity diagnostic.
- `run_flood_scene()` gọi solver trên terrain synthetic hoặc đầu vào truyền vào, rồi đóng gói cho viewer.

**`urban_flood2d.py`**
- Normalize scalar/grid input, pump station và drainage pipes.
- Local-inertial và diffusive face-flow là hai luật dòng riêng.
- `_limit_and_apply_fluxes()` áp flux phản đối xứng với donor-cell positivity limiter.
- `simulate_urban_flood_2d()` điều khiển grid, nguồn mưa, thấm, cống, bơm, thời gian thích nghi và output.
- velocity helpers chuyển face discharge thành cell velocity diagnostics.

### 12.5. Legacy Python server — đừng nhầm với Express

`simulation-core/server.py`, `auth.py`, `database.py`, `middleware.py`, `store.py`, `static/*` giữ đường chạy standalone cũ để tương thích và test. Khi chạy stack hiện tại bằng `npm run dev`, `server.py` được bật ở chế độ simulator-only và chỉ phục vụ internal API. Web/API chính không sử dụng SQLite auth store cũ; nó dùng Express/MongoDB.

---

## 13. Dữ liệu, test và tài liệu

### 13.1. Data files

- `network.json`: nodes/links, lanes, length, free speed, capacity, density; dữ liệu tổng hợp.
- `hydrology_basin.json`: cells, area/elevation/downstream/roughness; dữ liệu tổng hợp.
- `source_inventory.json`: provenance và verification labels.
- Input scenario được normalize bởi `contracts.py` và `scenarioValidation.ts`.
- Engine result được validate trong `simulatorClient.ts` trước khi lưu Mongo.

### 13.2. Test suites Python *(đã chuyển vào `../_hanoi-city-os-archive/backend/python/tests/`)*

| Test file | Nội dung kiểm tra |
|---|---|
| [`test_analysis.py`](../_hanoi-city-os-archive/backend/python/tests/test_analysis.py) | Analysis registry, request validation, handler outputs/error isolation. |
| [`test_analysis_swe2d.py`](../_hanoi-city-os-archive/backend/python/tests/test_analysis_swe2d.py) | Analysis handler SWE-2D và payload lưới/snapshot. |
| [`test_assignment.py`](../_hanoi-city-os-archive/backend/python/tests/test_assignment.py) | BPR, AON/MSA, UE/SO và gap. |
| [`test_auth_database.py`](../_hanoi-city-os-archive/backend/python/tests/test_auth_database.py) | Auth/session/SQLite legacy helpers. |
| [`test_flood2d.py`](../_hanoi-city-os-archive/backend/python/tests/test_flood2d.py) | Diffusion flood baseline. |
| [`test_hydrology.py`](../_hanoi-city-os-archive/backend/python/tests/test_hydrology.py) | IDF, SCS-CN, routing, pump và volume balance. |
| [`test_impact.py`](../_hanoi-city-os-archive/backend/python/tests/test_impact.py) | Depth-impact mapping/hysteresis. |
| [`test_internal_simulator.py`](../_hanoi-city-os-archive/backend/python/tests/test_internal_simulator.py) | Token-protected internal HTTP routes. |
| [`test_math_modules_batch2.py`](../_hanoi-city-os-archive/backend/python/tests/test_math_modules_batch2.py) | Nhóm module toán bổ sung batch 2. |
| [`test_math_modules_batch3.py`](../_hanoi-city-os-archive/backend/python/tests/test_math_modules_batch3.py) | Nhóm module toán bổ sung batch 3. |
| [`test_math_modules_batch4.py`](../_hanoi-city-os-archive/backend/python/tests/test_math_modules_batch4.py) | Nhóm module toán bổ sung batch 4. |
| [`test_math_modules_batch5.py`](../_hanoi-city-os-archive/backend/python/tests/test_math_modules_batch5.py) | Nhóm module toán bổ sung batch 5. |
| [`test_math_modules_batch6.py`](../_hanoi-city-os-archive/backend/python/tests/test_math_modules_batch6.py) | Nhóm module toán bổ sung batch 6. |
| [`test_metrics.py`](../_hanoi-city-os-archive/backend/python/tests/test_metrics.py) | Validation metrics. |
| [`test_optimize.py`](../_hanoi-city-os-archive/backend/python/tests/test_optimize.py) | PID/SPSA/LP và optimization utilities. |
| [`test_resilience.py`](../_hanoi-city-os-archive/backend/python/tests/test_resilience.py) | Resilience metrics. |
| [`test_server.py`](../_hanoi-city-os-archive/backend/python/tests/test_server.py) | Legacy standalone server routes. |
| [`test_signals.py`](../_hanoi-city-os-archive/backend/python/tests/test_signals.py) | Webster/green wave/max-pressure helpers. |
| [`test_simulator.py`](../_hanoi-city-os-archive/backend/python/tests/test_simulator.py) | CTM conservation/CFL/network/snapshots/replay. |
| [`test_source_inventory.py`](../_hanoi-city-os-archive/backend/python/tests/test_source_inventory.py) | Kiểm tra provenance/source inventory. |
| [`test_swe2d.py`](../_hanoi-city-os-archive/backend/python/tests/test_swe2d.py) | SWE-2D analytical checks, lake-at-rest, dam-break, boundaries, mass balance. |
| [`test_urban_flood2d.py`](../_hanoi-city-os-archive/backend/python/tests/test_urban_flood2d.py) | Terrain-aware reduced flood solvers, wet/dry, rainfall/drainage/pump/volume. |

### 13.3. Python tests chứng minh điều gì?

Lịch sử: 254 tests (snapshot 06/12) → sau merge fix từ `temp/` là **289 tests pass** trước khi suite được gỡ khỏi source theo yêu cầu dọn dẹp (bản archive giữ bộ 254 cũ). Kết quả gần nhất chứng minh các ca đã viết và assertion tương ứng đang pass khi chạy trong môi trường kiểm thử. Nó **không** chứng minh:
- mô hình đã hiệu chuẩn Hà Nội;
- tất cả 26 section của math spec đã hiện thực đầy đủ;
- kết quả đúng cho mọi kích thước lưới/thời tiết/biên;
- Node API + Mongo + browser đã chạy trong mọi máy;
- SWE-2D đã coupling với CTM.

### 13.4. Bản đồ tài liệu

- `README.md`: quickstart.
- `../_hanoi-city-os-archive/HANDOFF.md` *(đã lưu trữ)*: tình hình bàn giao và ranh giới hiện thực.
- `../_hanoi-city-os-archive/docs/PROGRESS.md` *(đã lưu trữ)*: bảng so sánh spec–implementation; xem ngày cập nhật.
- `docs/API.md`: endpoint, roles, data contracts và websocket.
- `docs/OPERATIONS.md`: vận hành và môi trường.
- `docs/BAO_CAO_DO_AN.md` §6.12: kiểm kê độ phủ lõi toán–lý ~70% spec §2–§15, bảng trạng thái từng nhóm mô hình và danh sách module chưa expose.
- `docs/assets/arch-hanoi-city-os.svg`, `docs/assets/math-coverage.svg`: sơ đồ kiến trúc và độ phủ (nguồn HTML chỉnh sửa được cùng thư mục).
- `../_hanoi-city-os-archive/docs/project-guide/01_SYSTEM_ARCHITECTURE.md` *(đã lưu trữ)*: kiến trúc đích.
- `../_hanoi-city-os-archive/docs/project-guide/02_MATH_AND_PHYSICS.md` *(đã lưu trữ)*: đặc tả toán-lý chi tiết.
- `../_hanoi-city-os-archive/docs/project-guide/MATH_AND_PHYSICS.md` *(đã lưu trữ)*: tổng hợp toán-lý.
- `../_hanoi-city-os-archive/docs/project-guide/03_TECHNICAL_SPECS.md` *(đã lưu trữ)*: API/contracts/spec kỹ thuật.
- `../_hanoi-city-os-archive/docs/project-guide/DECISIONS.md` *(đã lưu trữ)*: quyết định kiến trúc.
- `../_hanoi-city-os-archive/docs/project-guide/TESTING.md` *(đã lưu trữ)*: validation/testing criteria.
- `../_hanoi-city-os-archive/docs/archive/*` *(đã lưu trữ)*: phiên bản lịch sử, không phải nguồn runtime.

---

## 14. Sửa một tính năng ở đâu?

| Muốn thay đổi | File nên sửa | File cần kiểm tra kèm |
|---|---|---|
| Thêm input scenario | `contracts.py` | `scenarioValidation.ts`, `types.ts`, editor, tests, docs/API |
| Đổi CTM FD/CFL/flow | `simulator.py` | `invariants.py`, `test_simulator.py`, `02_MATH_AND_PHYSICS.md` |
| Đổi rainfall/IDF/CN | `hydrology.py` | `analysis.py`, tests hydrology, units docs |
| Đổi depth→traffic | `impact.py` | `simulator.py`, `multirate_coupling.py`, test impact; provenance U |
| Thay mô hình ngập 2D reduced | `urban_flood2d.py` | `analysis.py`, Express whitelist, API types, Globe3DPage, tests |
| Thay Saint-Venant solver | `swe2d.py` | `analysis.py`, `test_swe2d.py`, `Globe3DPage`, formula docs |
| Thêm Analysis module | `analysis.py` registry + handler | Express `analysisRoutes.ts` whitelist, frontend `types.ts`/AnalysisPage, tests |
| Thêm API route | `backend/api/src/routes` | `apiRouter.ts`, `docs/API.md`, integration tests |
| Thêm Mongo field | `models/*.ts` | serializer, `types.ts`, migrations/compatibility, tests |
| Thêm trang UI | `frontend/web/src/pages` | `App.tsx`, `api.ts`, types, AppShell nav |
| Sửa viewer cell/water mapping | `Globe3DPage.tsx` | API response, row-major order, units and snapshot times |
| Sửa event realtime | `lib/events.ts`, `ws.ts` | `lib/redis.ts`, `runEvents.ts`, AppShell |
| Sửa vận hành | `scripts/dev.mjs`, `.env.example` | `docs/OPERATIONS.md`, `../_hanoi-city-os-archive/HANDOFF.md` *(đã lưu trữ)* |

### 14.1. Checklist trước một thay đổi toán–lý

1. Đọc đúng section trong `02_MATH_AND_PHYSICS.md` và `MATH_AND_PHYSICS.md`.
2. Viết rõ state vector, units, coordinates, sign convention, boundary conditions.
3. Xác định module sở hữu state; tránh tạo một copy không đồng bộ.
4. Viết invariant/analytical benchmark trước hoặc cùng thay đổi.
5. Chọn step size/CFL theo công thức đúng; log observed maximum.
6. Kiểm tra volume/mass balance trước khi làm viewer.
7. Đảm bảo API trả grid metadata + timestamp + row-major order.
8. Cập nhật frontend/contract/whitelist nếu có thay đổi payload.
9. Chạy test relevant rồi full test suite.
10. Cập nhật báo cáo (`docs/BAO_CAO_DO_AN.md`), ghi rõ prototype vs validated.

---

## 15. Giới hạn và những điều không được suy diễn

| Đang có | Chưa có / Không được tuyên bố |
|---|---|
| Synthetic traffic network | Không phải mạng OSM/Hà Nội georeferenced |
| CTM cell snapshots | Marker 3D không phải trajectory từng xe |
| Synthetic Flood-lite catchment | Không phải DEM/lưu vực Hà Nội đo đạc |
| `urban_flood2d` reduced local-inertial/diffusive-wave | Không phải full SWE momentum solver |
| `swe2d.py` 2D depth-averaged Saint-Venant prototype | Không phải Navier–Stokes 3D hoặc validation thực địa |
| Terrain/water mesh Three.js | Không phải solver; chỉ trực quan hóa payload |
| 35 analysis names | Không có nghĩa 35 module đều production-ready; 9 module toán (`bandit`, `cascade`, `conformal`, `games`, `microscopic`, `mpc`, `optimize`, `waterquality`, `rainfall`) có code nhưng chưa expose qua API/UI |
| ~289 Python tests (đã gỡ khỏi source, lưu ở archive) | Không chứng minh độ chính xác ngoài miền test |
| MongoDB persistence | Không có đầy đủ production ops/migrations/backup |
| Optional Redis pub/sub | Không phải bắt buộc và không lưu dữ liệu chính |
| Replay hash | Determinism trong cùng snapshot/code/data; không khẳng định reproducibility giữa mọi môi trường/nền tảng |

Các khoảng trống chính: DEM + CRS thực; hiệu chuẩn và validation; biên sông/thủy triều; mạng cống động lực học; wet-dry/SWE benchmark độc lập và GCI/MMS cho SWE; ghép SWE-2D ↔ CTM có mapping không gian/vật lý; telemetry ingestion; security/deployment production; schema migrations/backup; các sector pack/Cortex đầy đủ.

---

## 16. Thuật ngữ

| Thuật ngữ | Nghĩa |
|---|---|
| CTM | Cell Transmission Model: mô hình dòng xe vĩ mô rời rạc theo cell |
| LWR | Lighthill–Whitham–Richards conservation law cho traffic flow |
| PCU | Passenger Car Unit, đơn vị xe con quy đổi |
| FD | Fundamental Diagram: quan hệ flow–density–speed |
| CFL | Courant–Friedrichs–Lewy: giới hạn bước thời gian rời rạc |
| SCS-CN | Phương pháp Curve Number chuyển mưa thành runoff |
| IDF | Intensity–Duration–Frequency: cường độ–thời đoạn–tần suất mưa |
| D8 | Routing nước xuống một trong tám hướng lân cận theo địa hình |
| SWE | Shallow Water Equations, phương trình nước nông depth-averaged |
| Rusanov | Local Lax–Friedrichs numerical flux |
| Hydrostatic reconstruction | Tái dựng trạng thái mặt ô để giữ cân bằng nước đứng trên bed step |
| Manning n | Hệ số nhám thủy lực |
| Wet-dry | Phân loại cell ướt/khô và tránh chia cho depth gần 0 |
| EnKF | Ensemble Kalman Filter |
| UQ/VVUQ | Uncertainty Quantification / Verification, Validation, Uncertainty Quantification |
| RBAC | Role-Based Access Control |
| RTK Query | Data fetching/cache layer trong Redux Toolkit |
| Synthetic | Dữ liệu được tạo để thử nghiệm, không đại diện đo đạc thực tế |
| U | Unverified/uncalibrated theo provenance trong tài liệu dự án |

---

## 17. Sơ đồ chi tiết (Mermaid)

Tất cả sơ đồ dưới đây là Mermaid — render trực tiếp trên GitHub/GitLab/VS Code, không phụ thuộc file ảnh ngoài. Quy ước: hình chữ nhật = thành phần/hàm, hình thoi = quyết định, hình tròn = điểm bắt đầu/kết thúc, mũi tên đứt = luồng tùy chọn hoặc bất đồng bộ.

### 17.1. Kiến trúc vận hành và phân tầng code

```mermaid
flowchart TB
    subgraph CLIENT["Tầng 1 — Client"]
        direction LR
        A1["AuthPage · DashboardPage"] & A2["Scenarios*/Runs* pages"] & A3["AnalysisPage"] & A4["Globe3DPage (Three.js)"]
    end
    subgraph EDGE["Tầng 2 — API edge (Express)"]
        direction LR
        B1["middleware sameOrigin/auth/RBAC"] --> B2["apiRouter /api/v1"] --> B3["simulatorClient (token loopback)"]
    end
    subgraph CORE["Tầng 3 — Compute (Python)"]
        direction LR
        C1["contracts.py validate"] --> C2["simulator.run_scenario<br/>CTM + Flood-lite + impact"]
        C3["analysis.run_analysis<br/>35 module dispatch"]
    end
    subgraph STATE["Tầng 4 — State"]
        D1[("MongoDB 5 collections")]
        D2[("Redis pub/sub — optional")]
    end
    CLIENT -->|"REST + cookie, WS /ws"| EDGE
    B3 -->|"HTTP nội bộ + Bearer"| CORE
    EDGE --> STATE
    EDGE -.->|"fan-out events"| D2
```

### 17.2. Tuần tự một lần chạy mô phỏng

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant V as View (SPA)
    participant E as Express
    participant P as Python server.py
    participant M as MongoDB
    participant W as WebSocket /ws

    U->>V: Tạo/sửa Scenario → Run
    V->>E: POST /api/v1/simulations/validate
    E->>P: validate (loopback)
    P-->>E: normalized ScenarioInput
    V->>E: POST /api/v1/simulations
    E->>W: emit started
    E->>P: run (Bearer token)
    P->>P: run_scenario: CTM↔Flood-lite↔impact
    P-->>E: EngineResult + snapshots + sha256
    E->>M: SimulationRun + AuditEvent
    E->>W: emit completed → chủ lượt chạy, admin
    E-->>V: 201 run document
    V->>V: charts + invalidate Run tags
```

### 17.3. Lõi giao thông CTM

```mermaid
flowchart LR
    subgraph STEP["Mỗi bước Δt = 5s"]
        Q["origin queue<br/>demand chưa vào mạng"] --> G{"node: gộp/tách<br/>turning + priority"}
        G --> S["sending capacity<br/>theo density & speed"]
        R["receiving capacity<br/>theo downstream space"] --> F{"flux = min(S,R)"}
        S --> F
        F --> U["update count_i (PCU)<br/>bảo toàn khối lượng"]
        U --> K["metrics: speed, density,<br/>queue, spillback"]
    end
    K --> SNAP["mỗi phút: series + cell_states[]<br/>→ cho viewer 3D"]
    STEP -.->|"kiểm tra CFL:<br/>Δt ≤ dx/(v_f + w_b)"| STEP
```

### 17.4. Đường đi của Analysis API

```mermaid
flowchart TD
    REQ["POST /api/v1/analysis<br/>{inputs, modules[], params}"] --> G1{"authN + role analyst/admin?"}
    G1 -->|No| R401["401/403 problem+json"]
    G1 -->|Yes| G2{"module ∈ whitelist 35?<br/>params ≤ 16KiB?"}
    G2 -->|No| R422["422 + danh sách module hợp lệ"]
    G2 -->|Yes| RUN["run_scenario() baseline 1 lần"]
    RUN --> LOOP["for module in modules:<br/>try _MODULE_FUNCS[m]()"]
    LOOP --> RES{"thành công?"}
    RES -->|Yes| OUT["analyses[m] = result"]
    RES -->|No| ERR["module_errors[m] = msg<br/>(cô lập lỗi)"]
    OUT & ERR --> DONE["AnalysisResponse + validity<br/>synthetic_unverified"]
```

### 17.5. Bộ giải SWE-2D (`swe2d.py`)

```mermaid
flowchart LR
    subgraph PREP["Chuẩn bị"]
        P1["synthetic_river_plain()<br/>z, n_manning, biên wall/open"] --> P2["mưa SCS-CN → excess mm/phút"]
    end
    subgraph CORE["Vòng lặp thời gian — Δt thích nghi ≤ CFL 0.45"]
        C1["pad biên (open: chỉ thoát)"] --> C2["tái dựng thủy tĩnh Audusse<br/>z* tại interface"]
        C2 --> C3["thông lượng Rusanov 2 trục<br/>(h, hx, hy bảo toàn)"]
        C3 --> C4["ma sát Manning bán ẩn<br/>+ nguồn mưa/thấm"]
        C4 --> C5{"h > h_dry?<"}
        C5 -->|khô| C1
        C5 -->|ướt| C6["cập nhật h, qx, qy<br/>+ sổ thể tích"]
        C6 --> C1
    end
    PREP --> CORE
    CORE --> OUT["run_flood_scene:<br/>bed + depths + velocity +<br/>snapshots + breach ledger"]
```

### 17.6. Kết quả solver lên viewer 3D

```mermaid
flowchart LR
    SOLVER["swe2d / urban_flood2d<br/>phân tích độc lập"] --> JSON["AnalysisResponse:<br/>grid meta + bed_elevation_m<br/>+ depths_m[k] per snapshot"]
    JSON --> VAL["Globe3DPage validate:<br/>nx·ny, row-major yx,<br/>độ dài mảng, dx:dy"]
    VAL --> MESH["InstancedMesh:<br/>đáy theo bed · nước theo depth<br/>terrain ×2.4 · water ×40 hiển thị"]
    MESH --> UI["Timeline slider → applyUrbanFloodFrame<br/>chọn snapshot k theo thời gian"]
    RUNR["run_scenario EngineResult<br/>(CTM + Flood-lite)"] --> MESH2["cell_states → màu tốc độ<br/>+ vehicle markers occupancy"]
    MESH2 --> UI
```

### 17.7. Ranh giới coupling (điều dễ nhầm nhất)

```mermaid
flowchart TB
    subgraph IN_RUN["TRONG run_scenario() mặc định"]
        A1["Flood-lite → impact.py<br/>→ hệ số link → CTM"]:::solid
        A2["traffic → runoff? KHÔNG có"]:::none
    end
    subgraph ANALYSIS_ONLY["CHỈ trong module Analysis"]
        B1["multirate_coupled:<br/>2 solver xen kẽ + reverse coupling (U)"]
        B2["coupled_demand:<br/>metro → logit shift → demand → rerun CTM"]
        B3["swe2d / urban_flood2d:<br/>solver 2-D độc lập, chưa nối CTM"]
    end
    classDef solid fill:#1f3a5f,stroke:#4fc3f7,color:#fff
    classDef none fill:#3a2030,stroke:#ef5350,color:#fff
```

### 17.8. Quy ước đọc sơ đồ

- **Mũi tên liền** `-->`: luồng dữ liệu/điều khiển đồng bộ trong cùng process hoặc qua HTTP.
- **Mũi tên đứt** `-.->`: kênh tùy chọn (Redis, coupling bật/tắt) hoặc quan hệ không bắt buộc.
- **`(())` / `[()]`**: thực thể lưu trữ (Mongo collection, Redis channel).
- Mọi module Analysis đều nhận cùng một `run` baseline — kết quả module **không** tự động ghi ngược vào `SimulationRun`.

---

## Phụ lục A — Danh mục file nguồn trong snapshot

Bảng dưới liệt kê các file của snapshot, loại trừ `__pycache__`, `.pyc`, `node_modules`, `.git` và build output. File test là bằng chứng/đặc tả hành vi chứ không phải runtime.

> **Cập nhật 2026-12-06:** toàn bộ tài liệu ngoài báo cáo/guide/API/operations đã được di chuyển ra ngoài dự án tại `../_hanoi-city-os-archive/` (bao gồm `HANDOFF.md`, `CHANGES_2026-12-06.md`, `docs/PROGRESS.md`, `docs/project-guide/*`, `docs/archive/*`, `docs/spec/*`, các bản `BAO_CAO_DO_AN`/`giải thích` trùng lặp và ảnh minh họa). Các liên kết tới những file đó trong bảng dưới trỏ vào thư mục archive; riêng các mục `docs/diagrams/*` là mục lục catalog của snapshot — thư mục đó không tồn tại trong bản source này (sơ đồ đã được chuyển sang Mermaid ở §17). File code vẫn nằm nguyên trong dự án.

> **Cập nhật 2:** toàn bộ test suite cũng đã được di chuyển ra ngoài dự án: `backend/python/tests/` → `../_hanoi-city-os-archive/backend/python/tests/` và `backend/api/test/` → `../_hanoi-city-os-archive/backend/api/test/`; script `test` và devDependency `supertest` đã gỡ khỏi `package.json`. File `backend/python/data/hanoi_city_os.sqlite3` (dữ liệu runtime của prototype cũ) cũng được lưu trữ. Các liên kết `backend/python/tests/*` và `backend/api/test/*` trong bảng dưới trỏ vào archive.

| File | Vai trò |
|---|---|
| [`.env.example`](.env.example) | Mẫu biến môi trường cho MongoDB, CORS, simulator, cookie và Redis tùy chọn. |
| [`.gitignore`](.gitignore) | Loại trừ .env, dependencies, build output, cache và dữ liệu không nên commit. |
| [`CHANGES_2026-12-06.md`](../_hanoi-city-os-archive/CHANGES_2026-12-06.md) | Nhật ký cập nhật SWE-2D, viewer 3D, kiểm chứng và các sửa lỗi gần nhất. |
| [`HANDOFF.md`](../_hanoi-city-os-archive/HANDOFF.md) | Tài liệu bàn giao: trạng thái hiện tại, đường dẫn mã nguồn, ranh giới solver và cách chạy. |
| [`README.md`](README.md) | Điểm bắt đầu: phạm vi prototype, tính năng, cài đặt, kiểm thử và giới hạn. |
| [`backend/api/package.json`](backend/api/package.json) | Dependencies và scripts riêng của Express API. |
| [`backend/api/src/app.ts`](backend/api/src/app.ts) | Lắp middleware bảo mật, cookie, CORS/origin, API router, static web production và error handler. |
| [`backend/api/src/db.ts`](backend/api/src/db.ts) | Kết nối/đóng kết nối MongoDB qua Mongoose. |
| [`backend/api/src/index.ts`](backend/api/src/index.ts) | Entry point API: kết nối DB, tạo HTTP server, gắn WebSocket, graceful shutdown. |
| [`backend/api/src/lib/errors.ts`](backend/api/src/lib/errors.ts) | HttpError chuẩn hóa lỗi có status/code/message. |
| [`backend/api/src/lib/events.ts`](backend/api/src/lib/events.ts) | Event bus trong process cho sự kiện simulation run. |
| [`backend/api/src/lib/redis.ts`](backend/api/src/lib/redis.ts) | Adapter Redis pub/sub tùy chọn để fan-out run events giữa nhiều API instance. |
| [`backend/api/src/middleware/auth.ts`](backend/api/src/middleware/auth.ts) | Middleware xác thực phiên và kiểm tra role ở server. |
| [`backend/api/src/middleware/csrf.ts`](backend/api/src/middleware/csrf.ts) | Chặn mutation request không same-origin theo Origin/Referer/Sec-Fetch-Site. |
| [`backend/api/src/middleware/errorHandler.ts`](backend/api/src/middleware/errorHandler.ts) | Chuyển lỗi thành application/problem+json và xử lý route không tồn tại. |
| [`backend/api/src/models/AuditEvent.ts`](backend/api/src/models/AuditEvent.ts) | Nhật ký hành động nhạy cảm của người dùng. |
| [`backend/api/src/models/AuthSession.ts`](backend/api/src/models/AuthSession.ts) | Phiên opaque: userId, hash token và thời điểm hết hạn TTL. |
| [`backend/api/src/models/Scenario.ts`](backend/api/src/models/Scenario.ts) | Kịch bản và ScenarioInput lưu snapshot đầu vào đã chuẩn hóa. |
| [`backend/api/src/models/SimulationRun.ts`](backend/api/src/models/SimulationRun.ts) | Lượt chạy, snapshot scenario, EngineResult, KPI và trạng thái cell. |
| [`backend/api/src/models/User.ts`](backend/api/src/models/User.ts) | Mongoose User, role viewer/analyst/admin và DTO công khai không lộ hash. |
| [`backend/api/src/routes/adminRoutes.ts`](backend/api/src/routes/adminRoutes.ts) | Route quản trị user/role và đọc audit, chỉ admin. |
| [`backend/api/src/routes/analysisRoutes.ts`](backend/api/src/routes/analysisRoutes.ts) | Whitelist module ở biên Express; phải khớp analysis.py. |
| [`backend/api/src/routes/apiRouter.ts`](backend/api/src/routes/apiRouter.ts) | Gom route /health, asset tùy chọn, auth, data, scenarios, simulations, analysis, admin. |
| [`backend/api/src/routes/authRoutes.ts`](backend/api/src/routes/authRoutes.ts) | HTTP endpoints đăng ký, đăng nhập, me và logout. |
| [`backend/api/src/routes/dataRoutes.ts`](backend/api/src/routes/dataRoutes.ts) | Proxy có auth tới network, basin và contracts từ Python engine. |
| [`backend/api/src/routes/scenarioRoutes.ts`](backend/api/src/routes/scenarioRoutes.ts) | CRUD scenario, validate input ở API và engine, kiểm tra ownership, audit. |
| [`backend/api/src/routes/simulationRoutes.ts`](backend/api/src/routes/simulationRoutes.ts) | Điều phối run và replay ở tầng ứng dụng; solver thực sự nằm ở Python. |
| [`backend/api/src/seedAdmin.ts`](backend/api/src/seedAdmin.ts) | CLI tạo admin đầu tiên từ ADMIN_EMAIL/ADMIN_PASSWORD. |
| [`backend/api/src/services/auditService.ts`](backend/api/src/services/auditService.ts) | Ghi AuditEvent cho các hành động quan trọng. |
| [`backend/api/src/services/authService.ts`](backend/api/src/services/authService.ts) | Đăng ký/đăng nhập, bcrypt, opaque session token, hash, TTL và thu hồi session. |
| [`backend/api/src/services/scenarioValidation.ts`](backend/api/src/services/scenarioValidation.ts) | Chuẩn hóa và kiểm tra kiểu/miền của ScenarioInput và IDF params. |
| [`backend/api/src/services/simulatorClient.ts`](backend/api/src/services/simulatorClient.ts) | HTTP client nội bộ Express→Python; gắn token và kiểm tra JSON/schema đầu ra. |
| [`backend/api/src/types/express.d.ts`](backend/api/src/types/express.d.ts) | Mở rộng Express locals/request types cho user/session đã xác thực. |
| [`backend/api/src/ws.ts`](backend/api/src/ws.ts) | WebSocket hub /ws, xác thực cookie phiên khi upgrade và gửi run events cho chủ lượt chạy và admin. |
| [`backend/api/test/api.integration.test.ts`](../_hanoi-city-os-archive/backend/api/test/api.integration.test.ts) | Integration tests với Mongo test DB: auth, RBAC, ownership, scenario, run, replay và admin. |
| [`backend/api/tsconfig.json`](backend/api/tsconfig.json) | Cấu hình TypeScript cho backend/API. |
| [`simulation-core/airquality.py`](simulation-core/airquality.py) | MOD-AIR: Gaussian plume dispersion and AQI (§10, simplified). |
| [`simulation-core/analysis.py`](simulation-core/analysis.py) | Analysis orchestration: registry 35 module, validate request, chạy baseline once rồi dispatch module handlers. |
| [`simulation-core/assignment.py`](simulation-core/assignment.py) | MOD-ASG: static traffic assignment (section 4 of 02_MATH_AND_PHYSICS). |
| [`simulation-core/assimilation.py`](simulation-core/assimilation.py) | MOD-ASSIMILATION: ensemble Kalman filter (EnKF) lite (§12, reduced). |
| [`simulation-core/auth.py`](simulation-core/auth.py) | AuthService legacy standalone: password hash, login throttle, sessions. |
| [`simulation-core/bandit.py`](simulation-core/bandit.py) | MOD-CORTEX: LinUCB contextual bandit baseline (§14.3, simplified). |
| [`simulation-core/cascade.py`](simulation-core/cascade.py) | MOD-CAS: infrastructure cascade (Motter-Lai style) and network resilience (§8.4-8.6). |
| [`simulation-core/chemistry.py`](simulation-core/chemistry.py) | MOD-CHEMISTRY: simplified NO-NO2-O3 photostationary chemistry (§10, reduced). |
| [`simulation-core/conformal.py`](simulation-core/conformal.py) | MOD-AI extras: split conformal prediction for calibrated intervals (§14.8). |
| [`simulation-core/contracts.py`](simulation-core/contracts.py) | Schema/validation contracts và public/internal request normalization. |
| [`simulation-core/data/hydrology_basin.json`](simulation-core/data/hydrology_basin.json) | Lưu vực và cell synthetic cho Flood-lite. |
| [`simulation-core/data/network.json`](simulation-core/data/network.json) | Mạng links/nodes synthetic cho CTM; chứa chiều dài, làn, free speed, capacity và density. |
| [`simulation-core/data/source_inventory.json`](simulation-core/data/source_inventory.json) | Danh mục nguồn/tham số và nhãn provenance/verification. |
| [`simulation-core/database.py`](simulation-core/database.py) | SQLite persistence cho legacy standalone auth/sessions/runs. |
| [`simulation-core/demand.py`](simulation-core/demand.py) | MOD-DEM: travel demand — gravity model with doubly-constrained Furness IPF (§3.8). |
| [`simulation-core/equilibrium.py`](simulation-core/equilibrium.py) | MOD-EQUILIBRIUM: advanced game-theoretic equilibrium concepts (§4.5). |
| [`simulation-core/flood2d.py`](simulation-core/flood2d.py) | Baseline diffusion 2D tuyến tính, reduced model không momentum. |
| [`simulation-core/games.py`](simulation-core/games.py) | MOD-GAME extras: Price of Anarchy bounds, Pigou/Braess classics (§4.4). |
| [`simulation-core/hydrology.py`](simulation-core/hydrology.py) | Mưa IDF, SCS-CN runoff, Flood-lite D8/storage/Manning, drainage và pump state. |
| [`simulation-core/identifiability.py`](simulation-core/identifiability.py) | MOD-IDENT: practical/structural identifiability diagnostics (§15, reduced). |
| [`simulation-core/impact.py`](simulation-core/impact.py) | Ánh xạ độ sâu nước sang hệ số capacity/speed/passability của link; hysteresis theo thời gian. |
| [`simulation-core/invariants.py`](simulation-core/invariants.py) | Các hàm kiểm tra invariants cho PCU, CFL, demand, volume, speed/density và link factors. |
| [`simulation-core/metrics.py`](simulation-core/metrics.py) | MOD-VAL: validation metrics for simulated vs observed series (section 12.3). |
| [`simulation-core/metro.py`](simulation-core/metro.py) | MOD-MTR: mesoscopic metro — dwell, batch queue, Erlang-C, logit mode choice (§6). |
| [`simulation-core/microscopic.py`](simulation-core/microscopic.py) | MOD-TRFM: microscopic IDM car-following and MOBIL lane change (§3.7). |
| [`simulation-core/middleware.py`](simulation-core/middleware.py) | Cookie/session/same-origin helpers cho Python legacy HTTP server. |
| [`simulation-core/mms.py`](simulation-core/mms.py) | MOD-UQ: Method of Manufactured Solutions (MMS) for the 1-D heat/diffusion |
| [`simulation-core/montecarlo.py`](simulation-core/montecarlo.py) | MOD-UQ extras: Monte Carlo ensemble statistics and Grid Convergence Index (§12). |
| [`simulation-core/mpc.py`](simulation-core/mpc.py) | MOD-OPT: receding-horizon MPC for a single pump/flood gate (§11.4, simplified). |
| [`simulation-core/multirate.py`](simulation-core/multirate.py) | MOD-MULTIRATE: multirate time integration for coupled fast/slow layers (§2). |
| [`simulation-core/multirate_coupling.py`](simulation-core/multirate_coupling.py) | Luồng riêng ghép Flood-lite 60 giây với CTM các bước 5 giây; chiều traffic→runoff là proxy U. |
| [`simulation-core/nsga2.py`](simulation-core/nsga2.py) | MOD-OPT: NSGA-II multiobjective optimizer (§11, simplified). |
| [`simulation-core/optimize.py`](simulation-core/optimize.py) | MOD-OPT: discrete PID control and SPSA calibration (section 11). |
| [`simulation-core/powergrid.py`](simulation-core/powergrid.py) | MOD-PWR: DC power-flow shift factors (PTDF/LODF) on small networks (§9, simplified). |
| [`simulation-core/resilience.py`](simulation-core/resilience.py) | MOD-MET/VAL: resilience metrics (section 15.2, Bruneau et al.). |
| [`simulation-core/rgcn.py`](simulation-core/rgcn.py) | R-GCN-lite: relation-aware graph convolution forward pass (§14.2.2, reduced). |
| [`simulation-core/sectorpack.py`](simulation-core/sectorpack.py) | Sector Pack framework lite (doc 20 SPF, sections 1.2/1.5/1.12, reduced). |
| [`simulation-core/server.py`](simulation-core/server.py) | HTTP server Python; trong stack mới chỉ làm internal simulator API loopback/token. Cũng giữ legacy standalone UI/API. |
| [`simulation-core/shallowwater.py`](simulation-core/shallowwater.py) | Solver Saint-Venant 1D benchmark với hydrostatic reconstruction/Rusanov. |
| [`simulation-core/shallowwater2d.py`](simulation-core/shallowwater2d.py) | Benchmark dam-break Saint-Venant 2D flat-bed, không phải urban flood model. |
| [`simulation-core/shield.py`](simulation-core/shield.py) | MOD-SHIELD: runtime safety shielding + OOD detection (§14, reduced). |
| [`simulation-core/si.py`](simulation-core/si.py) | Structural identifiability analysis (spec 15.x / 12, reduced). |
| [`simulation-core/signals.py`](simulation-core/signals.py) | MOD-SIG: fixed-time signal timing with Webster's method (section 5). |
| [`simulation-core/simulator.py`](simulation-core/simulator.py) | Core deterministic run: validate scenario, xây CTM cells/topology, chạy baseline/intervention và serial hóa KPI/snapshots/hash. |
| [`simulation-core/static/app.js`](simulation-core/static/app.js) | JavaScript cho giao diện HTML legacy của server.py. |
| [`simulation-core/static/index.html`](simulation-core/static/index.html) | Trang HTML legacy cho Python standalone server. |
| [`simulation-core/static/login.css`](simulation-core/static/login.css) | CSS cho trang login legacy. |
| [`simulation-core/static/login.html`](simulation-core/static/login.html) | Trang login legacy standalone UI. |
| [`simulation-core/static/login.js`](simulation-core/static/login.js) | JS xử lý login legacy. |
| [`simulation-core/static/styles.css`](simulation-core/static/styles.css) | CSS legacy standalone UI. |
| [`simulation-core/store.py`](simulation-core/store.py) | In-memory bounded store + compare helper cho legacy server path; stack mới lưu MongoDB. |
| [`simulation-core/swe2d.py`](simulation-core/swe2d.py) | Saint-Venant 2D finite-volume trên terrain; trạng thái h/qx/qy; Rusanov flux, hydrostatic reconstruction, CFL, Manning, rain/infiltration, breach, ledger. |
| [`backend/python/tests/test_analysis.py`](../_hanoi-city-os-archive/backend/python/tests/test_analysis.py) | Test suite cho nhóm `analysis`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_analysis_swe2d.py`](../_hanoi-city-os-archive/backend/python/tests/test_analysis_swe2d.py) | Test suite cho nhóm `analysis_swe2d`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_assignment.py`](../_hanoi-city-os-archive/backend/python/tests/test_assignment.py) | Test suite cho nhóm `assignment`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_auth_database.py`](../_hanoi-city-os-archive/backend/python/tests/test_auth_database.py) | Test suite cho nhóm `auth_database`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_flood2d.py`](../_hanoi-city-os-archive/backend/python/tests/test_flood2d.py) | Test suite cho nhóm `flood2d`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_hydrology.py`](../_hanoi-city-os-archive/backend/python/tests/test_hydrology.py) | Test suite cho nhóm `hydrology`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_impact.py`](../_hanoi-city-os-archive/backend/python/tests/test_impact.py) | Test suite cho nhóm `impact`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_internal_simulator.py`](../_hanoi-city-os-archive/backend/python/tests/test_internal_simulator.py) | Test suite cho nhóm `internal_simulator`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_math_modules_batch2.py`](../_hanoi-city-os-archive/backend/python/tests/test_math_modules_batch2.py) | Test suite cho nhóm `math_modules_batch2`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_math_modules_batch3.py`](../_hanoi-city-os-archive/backend/python/tests/test_math_modules_batch3.py) | Test suite cho nhóm `math_modules_batch3`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_math_modules_batch4.py`](../_hanoi-city-os-archive/backend/python/tests/test_math_modules_batch4.py) | Test suite cho nhóm `math_modules_batch4`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_math_modules_batch5.py`](../_hanoi-city-os-archive/backend/python/tests/test_math_modules_batch5.py) | Test suite cho nhóm `math_modules_batch5`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_math_modules_batch6.py`](../_hanoi-city-os-archive/backend/python/tests/test_math_modules_batch6.py) | Test suite cho nhóm `math_modules_batch6`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_metrics.py`](../_hanoi-city-os-archive/backend/python/tests/test_metrics.py) | Test suite cho nhóm `metrics`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_optimize.py`](../_hanoi-city-os-archive/backend/python/tests/test_optimize.py) | Test suite cho nhóm `optimize`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_resilience.py`](../_hanoi-city-os-archive/backend/python/tests/test_resilience.py) | Test suite cho nhóm `resilience`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_server.py`](../_hanoi-city-os-archive/backend/python/tests/test_server.py) | Test suite cho nhóm `server`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_signals.py`](../_hanoi-city-os-archive/backend/python/tests/test_signals.py) | Test suite cho nhóm `signals`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_simulator.py`](../_hanoi-city-os-archive/backend/python/tests/test_simulator.py) | Test suite cho nhóm `simulator`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_source_inventory.py`](../_hanoi-city-os-archive/backend/python/tests/test_source_inventory.py) | Test suite cho nhóm `source_inventory`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_swe2d.py`](../_hanoi-city-os-archive/backend/python/tests/test_swe2d.py) | Test suite cho nhóm `swe2d`; đọc các test_* để biết invariant/edge case được khóa. |
| [`backend/python/tests/test_urban_flood2d.py`](../_hanoi-city-os-archive/backend/python/tests/test_urban_flood2d.py) | Test suite cho nhóm `urban_flood2d`; đọc các test_* để biết invariant/edge case được khóa. |
| [`simulation-core/urban_flood2d.py`](simulation-core/urban_flood2d.py) | Solver urban flood reduced 2D local-inertial/diffusive-wave theo bed elevation; runoff, wet/dry, drainage, pumps. |
| [`simulation-core/waterquality.py`](simulation-core/waterquality.py) | MOD-WQX: river water quality — Streeter-Phelps DO sag (§7.8, simplified). |
| [`docs/API.md`](docs/API.md) | Reference endpoint, role, schema, WebSocket, Mongo collections và engine boundaries. |
| [`docs/BAO_CAO_DO_AN.md`](docs/BAO_CAO_DO_AN.md) | Báo cáo học thuật tổng hợp dự án; khác với tài liệu hướng dẫn code chi tiết. |
| [`docs/OPERATIONS.md`](docs/OPERATIONS.md) | Biến môi trường, chạy local, health check, logs và khắc phục sự cố. |
| [`docs/giải thích.md`](docs/gi%E1%BA%A3i%20th%C3%ADch.md) | Tài liệu này — bản đồ đọc mã, giải thích từng file/hàm và sơ đồ Mermaid. |
| [`docs/PROGRESS.md`](../_hanoi-city-os-archive/docs/PROGRESS.md) | Bảng trạng thái từng đặc tả so với code; xem ngày cập nhật trước khi tin con số. |
| [`docs/README_TEMPLATE.md`](../_hanoi-city-os-archive/docs/README_TEMPLATE.md) | Template chuẩn hóa tài liệu dự án. |
| [`docs/archive/03_TECHNICAL_SPECS_DRAFT_s0-s10.md`](../_hanoi-city-os-archive/docs/archive/03_TECHNICAL_SPECS_DRAFT_s0-s10.md) | Bản nháp kỹ thuật lịch sử; không mặc định là nguồn code hiện hành. |
| [`docs/archive/03_TECHNICAL_SPECS_DRAFT_s0-s9.md`](../_hanoi-city-os-archive/docs/archive/03_TECHNICAL_SPECS_DRAFT_s0-s9.md) | Bản nháp kỹ thuật lịch sử; không mặc định là nguồn code hiện hành. |
| [`docs/archive/20_SECTOR_PACKS_partial_s0-s1.md`](../_hanoi-city-os-archive/docs/archive/20_SECTOR_PACKS_partial_s0-s1.md) | Bản sector pack cũ, lưu trữ để tham khảo. |
| [`docs/archive/HANOI_CITY_OS_SPEC_BUNDLE (1).md`](../_hanoi-city-os-archive/docs/archive/HANOI_CITY_OS_SPEC_BUNDLE%20%281%29.md) | Bản sao/biến thể của gói đặc tả lịch sử. |
| [`docs/archive/HANOI_CITY_OS_SPEC_BUNDLE.md`](../_hanoi-city-os-archive/docs/archive/HANOI_CITY_OS_SPEC_BUNDLE.md) | Gói đặc tả lịch sử. |
| [`docs/diagrams/README.md`](../_hanoi-city-os-archive/docs/diagrams/README.md) | Danh mục 8 sơ đồ, cấu trúc source/SVG/PNG và quy tắc cập nhật/kiểm tra. |
| [`docs/diagrams/STYLE_PROFILE.md`](../_hanoi-city-os-archive/docs/diagrams/STYLE_PROFILE.md) | Quy chuẩn màu/chữ/layout cho sơ đồ, ánh xạ trực tiếp từ design tokens của frontend. |
| [`docs/diagrams/png/architecture-core.png`](../_hanoi-city-os-archive/docs/diagrams/png/architecture-core.png) | Ảnh preview PNG raster hóa từ SVG bằng CairoSVG; không phải render Chromium. |
| [`docs/diagrams/png/coupling-boundaries.png`](../_hanoi-city-os-archive/docs/diagrams/png/coupling-boundaries.png) | Ảnh preview PNG raster hóa từ SVG bằng CairoSVG; không phải render Chromium. |
| [`docs/diagrams/png/flow-analysis.png`](../_hanoi-city-os-archive/docs/diagrams/png/flow-analysis.png) | Ảnh preview PNG raster hóa từ SVG bằng CairoSVG; không phải render Chromium. |
| [`docs/diagrams/png/flow-ctm.png`](../_hanoi-city-os-archive/docs/diagrams/png/flow-ctm.png) | Ảnh preview PNG raster hóa từ SVG bằng CairoSVG; không phải render Chromium. |
| [`docs/diagrams/png/flow-swe2d-3d.png`](../_hanoi-city-os-archive/docs/diagrams/png/flow-swe2d-3d.png) | Ảnh preview PNG raster hóa từ SVG bằng CairoSVG; không phải render Chromium. |
| [`docs/diagrams/png/flow-swe2d.png`](../_hanoi-city-os-archive/docs/diagrams/png/flow-swe2d.png) | Ảnh preview PNG raster hóa từ SVG bằng CairoSVG; không phải render Chromium. |
| [`docs/diagrams/png/layers-codebase.png`](../_hanoi-city-os-archive/docs/diagrams/png/layers-codebase.png) | Ảnh preview PNG raster hóa từ SVG bằng CairoSVG; không phải render Chromium. |
| [`docs/diagrams/png/sequence-run.png`](../_hanoi-city-os-archive/docs/diagrams/png/sequence-run.png) | Ảnh preview PNG raster hóa từ SVG bằng CairoSVG; không phải render Chromium. |
| [`docs/diagrams/source/architecture-core.html`](../_hanoi-city-os-archive/docs/diagrams/source/architecture-core.html) | Source HTML tự chứa, có thể chỉnh sửa/tái xuất cho sơ đồ kỹ thuật tương ứng. |
| [`docs/diagrams/source/coupling-boundaries.html`](../_hanoi-city-os-archive/docs/diagrams/source/coupling-boundaries.html) | Source HTML tự chứa, có thể chỉnh sửa/tái xuất cho sơ đồ kỹ thuật tương ứng. |
| [`docs/diagrams/source/flow-analysis.html`](../_hanoi-city-os-archive/docs/diagrams/source/flow-analysis.html) | Source HTML tự chứa, có thể chỉnh sửa/tái xuất cho sơ đồ kỹ thuật tương ứng. |
| [`docs/diagrams/source/flow-ctm.html`](../_hanoi-city-os-archive/docs/diagrams/source/flow-ctm.html) | Source HTML tự chứa, có thể chỉnh sửa/tái xuất cho sơ đồ kỹ thuật tương ứng. |
| [`docs/diagrams/source/flow-swe2d-3d.html`](../_hanoi-city-os-archive/docs/diagrams/source/flow-swe2d-3d.html) | Source HTML tự chứa, có thể chỉnh sửa/tái xuất cho sơ đồ kỹ thuật tương ứng. |
| [`docs/diagrams/source/flow-swe2d.html`](../_hanoi-city-os-archive/docs/diagrams/source/flow-swe2d.html) | Source HTML tự chứa, có thể chỉnh sửa/tái xuất cho sơ đồ kỹ thuật tương ứng. |
| [`docs/diagrams/source/layers-codebase.html`](../_hanoi-city-os-archive/docs/diagrams/source/layers-codebase.html) | Source HTML tự chứa, có thể chỉnh sửa/tái xuất cho sơ đồ kỹ thuật tương ứng. |
| [`docs/diagrams/source/sequence-run.html`](../_hanoi-city-os-archive/docs/diagrams/source/sequence-run.html) | Source HTML tự chứa, có thể chỉnh sửa/tái xuất cho sơ đồ kỹ thuật tương ứng. |
| [`docs/diagrams/svg/architecture-core.svg`](../_hanoi-city-os-archive/docs/diagrams/svg/architecture-core.svg) | Bản xuất vector SVG của sơ đồ kỹ thuật; được nhúng trong báo cáo và guide. |
| [`docs/diagrams/svg/coupling-boundaries.svg`](../_hanoi-city-os-archive/docs/diagrams/svg/coupling-boundaries.svg) | Bản xuất vector SVG của sơ đồ kỹ thuật; được nhúng trong báo cáo và guide. |
| [`docs/diagrams/svg/flow-analysis.svg`](../_hanoi-city-os-archive/docs/diagrams/svg/flow-analysis.svg) | Bản xuất vector SVG của sơ đồ kỹ thuật; được nhúng trong báo cáo và guide. |
| [`docs/diagrams/svg/flow-ctm.svg`](../_hanoi-city-os-archive/docs/diagrams/svg/flow-ctm.svg) | Bản xuất vector SVG của sơ đồ kỹ thuật; được nhúng trong báo cáo và guide. |
| [`docs/diagrams/svg/flow-swe2d-3d.svg`](../_hanoi-city-os-archive/docs/diagrams/svg/flow-swe2d-3d.svg) | Bản xuất vector SVG của sơ đồ kỹ thuật; được nhúng trong báo cáo và guide. |
| [`docs/diagrams/svg/flow-swe2d.svg`](../_hanoi-city-os-archive/docs/diagrams/svg/flow-swe2d.svg) | Bản xuất vector SVG của sơ đồ kỹ thuật; được nhúng trong báo cáo và guide. |
| [`docs/diagrams/svg/layers-codebase.svg`](../_hanoi-city-os-archive/docs/diagrams/svg/layers-codebase.svg) | Bản xuất vector SVG của sơ đồ kỹ thuật; được nhúng trong báo cáo và guide. |
| [`docs/diagrams/svg/sequence-run.svg`](../_hanoi-city-os-archive/docs/diagrams/svg/sequence-run.svg) | Bản xuất vector SVG của sơ đồ kỹ thuật; được nhúng trong báo cáo và guide. |
| [`docs/project-guide/01_SYSTEM_ARCHITECTURE.md`](../_hanoi-city-os-archive/docs/project-guide/01_SYSTEM_ARCHITECTURE.md) | Đặc tả kiến trúc hệ thống/ranh giới module (kiến trúc đích). |
| [`docs/project-guide/02_MATH_AND_PHYSICS.md`](../_hanoi-city-os-archive/docs/project-guide/02_MATH_AND_PHYSICS.md) | Đặc tả toán–lý chi tiết; tham chiếu quy phạm khi thay công thức/đơn vị. |
| [`docs/project-guide/03_TECHNICAL_SPECS.md`](../_hanoi-city-os-archive/docs/project-guide/03_TECHNICAL_SPECS.md) | Đặc tả kỹ thuật và các module/API/data contracts. |
| [`docs/project-guide/07_REQUIREMENTS_AND_ACCEPTANCE.md`](../_hanoi-city-os-archive/docs/project-guide/07_REQUIREMENTS_AND_ACCEPTANCE.md) | Yêu cầu và acceptance criteria. |
| [`docs/project-guide/20_SECTOR_PACKS_partial_s0-s2.md`](../_hanoi-city-os-archive/docs/project-guide/20_SECTOR_PACKS_partial_s0-s2.md) | Bản phác thảo sector pack chưa hoàn chỉnh. |
| [`docs/project-guide/ARCHITECTURE.md`](../_hanoi-city-os-archive/docs/project-guide/ARCHITECTURE.md) | Tài liệu kiến trúc bổ sung cho codebase. |
| [`docs/project-guide/DATA_AND_API.md`](../_hanoi-city-os-archive/docs/project-guide/DATA_AND_API.md) | Data dictionary và hợp đồng trao đổi dữ liệu. |
| [`docs/project-guide/DECISIONS.md`](../_hanoi-city-os-archive/docs/project-guide/DECISIONS.md) | Decision log/ADR; trong đó DEC-003 chốt stack prototype hiện hành. |
| [`docs/project-guide/DEMO_AND_REPORT.md`](../_hanoi-city-os-archive/docs/project-guide/DEMO_AND_REPORT.md) | Kịch bản demo và cách trình bày kết quả. |
| [`docs/project-guide/HANOI_CITY_OS_BACKEND.md`](../_hanoi-city-os-archive/docs/project-guide/HANOI_CITY_OS_BACKEND.md) | Đặc tả backend theo kiến trúc đích. |
| [`docs/project-guide/HANOI_CITY_OS_REMAINING.md`](../_hanoi-city-os-archive/docs/project-guide/HANOI_CITY_OS_REMAINING.md) | Danh mục phần còn thiếu so với kiến trúc mục tiêu. |
| [`docs/project-guide/MATH_AND_PHYSICS.md`](../_hanoi-city-os-archive/docs/project-guide/MATH_AND_PHYSICS.md) | Bản tổng hợp phương trình, mô hình, giả định và validation. |
| [`docs/project-guide/PLAN.md`](../_hanoi-city-os-archive/docs/project-guide/PLAN.md) | Lộ trình các pha và cổng triển khai; chưa phải tiến độ đã hoàn thành. |
| [`docs/project-guide/PROJECT_BRIEF.md`](../_hanoi-city-os-archive/docs/project-guide/PROJECT_BRIEF.md) | Tóm tắt mục tiêu/phạm vi sản phẩm. |
| [`docs/project-guide/REFERENCES.md`](../_hanoi-city-os-archive/docs/project-guide/REFERENCES.md) | Tài liệu tham khảo kỹ thuật/khoa học. |
| [`docs/project-guide/REQUIREMENTS.md`](../_hanoi-city-os-archive/docs/project-guide/REQUIREMENTS.md) | Danh sách yêu cầu chức năng/phi chức năng. |
| [`docs/project-guide/SECURITY.md`](../_hanoi-city-os-archive/docs/project-guide/SECURITY.md) | Mô hình bảo mật, auth, secrets và trust boundaries. |
| [`docs/project-guide/STATUS.md`](../_hanoi-city-os-archive/docs/project-guide/STATUS.md) | Snapshot trạng thái hiện thực theo từng module. |
| [`docs/project-guide/TESTING.md`](../_hanoi-city-os-archive/docs/project-guide/TESTING.md) | Chiến lược và ca kiểm thử/validation. |
| [`docs/spec/data/source-inventory.md`](../_hanoi-city-os-archive/docs/spec/data/source-inventory.md) | Mô tả inventory dữ liệu/provenance. |
| [`docs/spec/toolchain-environment-probe.md`](../_hanoi-city-os-archive/docs/spec/toolchain-environment-probe.md) | Kết quả khảo sát toolchain/môi trường ở thời điểm ghi file. |
| [`frontend/web/index.html`](frontend/web/index.html) | HTML host cho React root. |
| [`frontend/web/package.json`](frontend/web/package.json) | Dependencies/scripts của SPA React/Vite. |
| [`frontend/web/src/App.tsx`](frontend/web/src/App.tsx) | Khai báo route, protected routes và AdminOnly guard. |
| [`frontend/web/src/api/api.ts`](frontend/web/src/api/api.ts) | RTK Query endpoint definitions, fetchBaseQuery, cache tags và generated hooks. |
| [`frontend/web/src/api/types.ts`](frontend/web/src/api/types.ts) | TypeScript contracts phía client cho user, scenario, run, metrics, grids và analysis. |
| [`frontend/web/src/auth/AuthContext.tsx`](frontend/web/src/auth/AuthContext.tsx) | Khôi phục phiên /auth/me; cung cấp signIn/signUp/signOut và user context. |
| [`frontend/web/src/components/AppShell.tsx`](frontend/web/src/components/AppShell.tsx) | App chrome: sidebar/topbar/navigation, role-aware nav và WebSocket subscription. |
| [`frontend/web/src/components/Ui.tsx`](frontend/web/src/components/Ui.tsx) | Thành phần dùng chung: heading, metric, notice, loading, empty state, chart, formatting. |
| [`frontend/web/src/lib/animate.ts`](frontend/web/src/lib/animate.ts) | Helper anime.js: reveal/stagger/countUp/chart draw; tôn trọng reduced motion. |
| [`frontend/web/src/lib/errors.ts`](frontend/web/src/lib/errors.ts) | Chuyển lỗi RTK/API/unknown thành thông báo cho người dùng. |
| [`frontend/web/src/lib/runEvents.ts`](frontend/web/src/lib/runEvents.ts) | WebSocket client có subscribe/unsubscribe, reconnect và dispatch event listeners. |
| [`frontend/web/src/main.tsx`](frontend/web/src/main.tsx) | Bootstrap React, Redux Provider, BrowserRouter và AuthProvider. |
| [`frontend/web/src/pages/AdminPage.tsx`](frontend/web/src/pages/AdminPage.tsx) | Quản lý người dùng và role cho admin. |
| [`frontend/web/src/pages/AnalysisPage.tsx`](frontend/web/src/pages/AnalysisPage.tsx) | Chọn các module toán–lý, tham số và gửi POST /analysis. |
| [`frontend/web/src/pages/AuthPage.tsx`](frontend/web/src/pages/AuthPage.tsx) | Giao diện đăng nhập/đăng ký. |
| [`frontend/web/src/pages/DashboardPage.tsx`](frontend/web/src/pages/DashboardPage.tsx) | Tổng quan KPI và hoạt động hệ thống. |
| [`frontend/web/src/pages/Globe3DPage.tsx`](frontend/web/src/pages/Globe3DPage.tsx) | Three.js viewer procedural: road cells, Flood-lite basin và Analysis grids SWE/urban flood. |
| [`frontend/web/src/pages/NetworkPage.tsx`](frontend/web/src/pages/NetworkPage.tsx) | Hiển thị dữ liệu mạng đường và lưu vực từ API. |
| [`frontend/web/src/pages/NotFoundPage.tsx`](frontend/web/src/pages/NotFoundPage.tsx) | Trang route không tồn tại. |
| [`frontend/web/src/pages/RunDetailPage.tsx`](frontend/web/src/pages/RunDetailPage.tsx) | Chi tiết KPI/time series, replay, tải kết quả. |
| [`frontend/web/src/pages/RunsPage.tsx`](frontend/web/src/pages/RunsPage.tsx) | Danh sách các lượt mô phỏng đã lưu. |
| [`frontend/web/src/pages/ScenarioDetailPage.tsx`](frontend/web/src/pages/ScenarioDetailPage.tsx) | Chi tiết scenario, chạy lượt mới hoặc xóa nếu hợp lệ. |
| [`frontend/web/src/pages/ScenarioEditorPage.tsx`](frontend/web/src/pages/ScenarioEditorPage.tsx) | Form tạo/sửa scenario, validate số và lưu draft. |
| [`frontend/web/src/pages/ScenariosPage.tsx`](frontend/web/src/pages/ScenariosPage.tsx) | Danh sách kịch bản và thao tác chạy/chọn. |
| [`frontend/web/src/store/hooks.ts`](frontend/web/src/store/hooks.ts) | Typed Redux dispatch/selector hooks. |
| [`frontend/web/src/store/scenarioDraftSlice.ts`](frontend/web/src/store/scenarioDraftSlice.ts) | Redux slice giữ bản nháp scenario trong editor. |
| [`frontend/web/src/store/store.ts`](frontend/web/src/store/store.ts) | Cấu hình Redux Toolkit store và RTK Query reducer/middleware. |
| [`frontend/web/src/styles.css`](frontend/web/src/styles.css) | Design system dark theme và toàn bộ style giao diện. |
| [`frontend/web/tsconfig.app.json`](frontend/web/tsconfig.app.json) | Typecheck mã trình duyệt React/TS. |
| [`frontend/web/tsconfig.json`](frontend/web/tsconfig.json) | Cấu hình project references TypeScript frontend. |
| [`frontend/web/tsconfig.node.json`](frontend/web/tsconfig.node.json) | Typecheck config chạy ở Node/Vite. |
| [`frontend/web/vite.config.ts`](frontend/web/vite.config.ts) | Vite dev server, alias và proxy /api,/ws sang Express. |
| [`giải thích.md`](giải%20thích.md) | Cẩm nang A–Z cho snapshot: kiến trúc, workflows, API, module, file inventory và function catalogue. |
| [`package-lock.json`](package-lock.json) | Khóa dependency chính xác của npm workspaces; không sửa tay. |
| [`package.json`](package.json) | Root npm workspace, Node version floor and combined dev/build/typecheck/test scripts. |
| [`scripts/dev.mjs`](scripts/dev.mjs) | Launcher khởi chạy đồng thời Python simulator, Express API và Vite; tạo cổng/token nội bộ. |


## Phụ lục B — Phạm vi hiểu biết và cách đạt gần 100%

Tài liệu này bao phủ các tầng, endpoint, file code, module Python, hàm được khai báo và luồng runtime của snapshot. Để thật sự hiểu một hàm đến mức sửa đúng, người đọc vẫn cần mở file ở link dòng nguồn, đọc logic/biến/nhánh chi tiết, chạy test và truy vết input-output thực tế. Các thư viện bên ngoài (React, Express, Mongoose, NumPy, Three.js, RTK Query) được giải thích ở mức vai trò trong dự án, không chép lại toàn bộ tài liệu upstream của chúng.

**Quy tắc vàng:** khi cần thay đổi, bắt đầu tại entry point → lần theo call chain → xem schema/contract → xem test → rồi mới sửa. Không sửa file chỉ vì tên có vẻ giống nhau: `shallowwater2d.py`, `urban_flood2d.py` và `swe2d.py` là ba mô hình khác nhau; `server.py` là internal/legacy Python server, Express mới là web API chính.
