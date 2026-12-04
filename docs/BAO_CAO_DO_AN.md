# BÁO CÁO ĐỒ ÁN MÔN HỌC — HANOI CITY OS

**Tên đề tài:** Hanoi City OS — Hệ thống mô phỏng và điều hành đô thị thông minh cho Hà Nội
**Hình thức:** Đồ án tốt nghiệp / Đồ án môn học — bản địa phương (local full-stack prototype)
**Phiên bản tài liệu:** 1.0 — nộp giáo viên
**Phạm vi báo cáo:** Kiến trúc hệ thống, nền tảng toán–lý, cơ chế vận hành và phân công nhóm.

> **Lưu ý trung thực về phạm vi:** Tài liệu quy phạm `01_SYSTEM_ARCHITECTURE.md` và `02_MATH_AND_PHYSICS.md` mô tả tầm nhìn *Hanoi City OS* đầy đủ (nhiều microservice, MySQL + MongoDB + Redis, Docker, dữ liệu thật). Sản phẩm hiện thực trong repository này là **bản prototype cục bộ** gồm: REST API Express/Mongoose, SPA Vite/React, và engine Python mô phỏng giao thông–thủy văn–tác động trên dữ liệu **tổng hợp**. Báo cáo này trình bày cả hai: (a) kiến trúc quy phạm làm khung thiết kế, (b) những gì đã hiện thực hóa và kiểm chứng bằng kiểm thử tự động, đồng thời nêu rõ phần còn lại là lộ trình.

---

## MỤC LỤC

1. [Tổng quan đề án và mục tiêu MVP](#1-tổng-quan-đề-án-và-mục-tiêu-mvp)
2. [Kiến trúc hệ thống & phân chia dịch vụ](#2-kiến-trúc-hệ-thống--phân-chia-dịch-vụ)
3. [Nền tảng toán học & vật lý cốt lõi](#3-nền-tảng-toán-học--vật-lý-cốt-lõi)
4. [Cơ chế vận hành, đồng bộ đa tốc độ và kiểm soát an toàn](#4-cơ-chế-vận-hành-đồng-bộ-đa-tốc-độ-và-kiểm-soát-an-toàn)
5. [Hệ thống phân tích nâng cao (33 module)](#5-hệ-thống-phân-tích-nâng-cao)
6. [Giao diện người dùng & trải nghiệm](#6-giao-diện-người-dùng--trải-nghiệm)
7. [Kiểm thử & kiểm chứng](#7-kiểm-thử--kiểm-chứng)
8. [Phân công công việc nhóm](#8-phân-công-công-việc-nhóm)
9. [Kết luận & lộ trình](#9-kết-luận--lộ-trình)

---

## 1. TỔNG QUAN ĐỀ ÁN VÀ MỤC TIÊU MVP

### 1.1. Bối cảnh và bài toán

Đô thị Hà Nội là một hệ thống cực kỳ phức tạp: giao thông đô thị, thoát nước mưa, lưới điện, chất lượng không khí và các dịch vụ công cộng **tương tác lẫn nhau**. Một trận mưa lớn không chỉ gây ngập — nó làm chậm giao thông, tăng tiêu thụ điện bơm, suy giảm chất lượng không khí do xe cộ ùn tắc. Bài toán đặt ra cho đồ án:

> *Xây dựng một "hệ điều hành đô thị" (City OS) có khả năng **mô phỏng** các kịch bản hỗn hợp (mưa + giao thông + sự cố), **phân tích** tác động lan truyền, và **hỗ trợ ra quyết định** cho người lập kế hoạch — tất cả trên nền dữ liệu minh bạch, tái lập được và có nhãn độ tin cậy rõ ràng.*

### 1.2. Vòng lặp RE:ACT — trái tim của MVP

Theo quy phạm kiến trúc, lõi của hệ thống là vòng lặp **RE:ACT** (*Reason–Execute–Assess–Control–Track*):

```mermaid
flowchart LR
    subgraph RE["RE: Reason & Execute"]
        R["Quan sát trạng thái<br/>(sensors, kịch bản)"] --> E["Chạy mô phỏng<br/>động học"]
    end
    subgraph ACT["ACT: Assess, Control, Track"]
        E --> A["Đánh giá tác động<br/>(delay, flood, KPI)"]
        A --> C["Đề xuất/điều khiển<br/>(tín hiệu, bơm, closure)"]
        C --> T["Theo dõi & ghi nhận<br/>(audit, replay, event)"]
        T --> R
    end
    style RE fill:#0f172a,stroke:#22d3ee,color:#e2e8f0
    style ACT fill:#1e1b4b,stroke:#a78bfa,color:#e2e8f0
```

Trong bản prototype, RE:ACT được hiện thực hóa như sau:

| Pha RE:ACT | Hiện thực trong codebase |
|---|---|
| **Reason** | Người dùng nhập kịch bản qua `POST /api/v1/simulations` (demand, mưa, link đóng, bơm) hoặc chọn kịch bản đã lưu (`scenarioRoutes.ts`). |
| **Execute** | API gọi Python `POST /internal/v1/simulations/run` (token nội bộ) → `simulator.run_scenario()` chạy CTM + flood-lite + impact theo từng phút. |
| **Assess** | Kết quả trả về metrics: delay PCU·h, tốc độ trung bình, độ sâu ngập tối đa; module `analysis.py` chạy thêm 33 phân tích chuyên sâu. |
| **Control** | Kịch bản cho phép đóng link, bật/tắt bơm, thay đổi tín hiệu; module `shield.py`/`signals.py` mô phỏng chính sách điều khiển. |
| **Track** | Mọi run được lưu vào MongoDB (`SimulationRun`), phát sự kiện WebSocket `/ws`, hỗ trợ `POST .../replay` để chạy lại deterministic. |

### 1.3. Mục tiêu MVP và tiêu chí thành công

Mục tiêu MVP theo quy phạm là một vòng lặp khép kín **đo → mô phỏng → quyết định → thực thi → ghi nhận** trên một hành lang đô thị đại diện, không nhất thiết phủ toàn thành phố. Tiêu chí nghiệm thu của đồ án này:

1. Mô phỏng được **kịch bản mưa–giao thông** kết hợp (flood-lite ảnh hưởng tốc độ xe qua `impact.py`).
2. Mọi kết quả **tái lập được** (deterministic theo seed) và có thể replay/audit.
3. Có **cơ chế kiểm chứng** (bất biến vật lý: bảo toàn xe, CFL, cân bằng nước).
4. Giao diện web cho phép **tạo kịch bản, chạy, xem kết quả 2-D/3-D và phân tích**.
5. Phân quyền rõ ràng: `viewer < analyst < admin`, mọi mutation qua same-origin CSRF.

### 1.4. Nguyên tắc kiến trúc cốt lõi

Ba nguyên tắc được nhấn mạnh xuyên suốt thiết kế (và được kiểm chứng bằng kiểm thử):

- **Single-writer (một người ghi duy nhất):** Trạng thái mô phỏng chỉ được cập nhật bởi engine Python; API Node chỉ điều phối và lưu trữ — tránh hai nguồn ghi đua nhau.
- **Mediated coupling (kết nối qua trung gian):** Frontend không nói chuyện trực tiếp với engine Python; mọi giao tiếp qua REST API + token nội bộ `HCOS_SIMULATOR_*` chỉ nằm phía server.
- **Determinism (tính tất định):** Cùng kịch bản + cùng seed ⇒ cùng kết quả bit-perfect; phục vụ replay, đối chứng và kiểm thử hồi quy.

---

## 2. KIẾN TRÚC HỆ THỐNG & PHÂN CHIA DỊCH VỤ

### 2.1. Kiến trúc tổng thể

```mermaid
flowchart TB
    subgraph CLIENT["Tầng trình duyệt"]
        SPA["SPA React + Vite<br/>frontend/web<br/>RTK Query, React Router"]
        WSCL["WS client<br/>lib/runEvents.ts"]
    end

    subgraph API["backend/api — Express 5 + TypeScript"]
        REST["REST /api/v1<br/>auth · scenarios · runs<br/>analysis · assets"]
        WSHUB["WebSocket hub /ws<br/>ws.ts + lib/events.ts"]
        AUTH["Auth + RBAC<br/>session cookie HttpOnly"]
        REDIS["Redis pub/sub<br/>tùy chọn REDIS_URL"]
    end

    subgraph SIM["backend/python — Engine mô phỏng"]
        SIMSRV["server.py<br/>HTTP nội bộ + token"]
        ENG["simulator.py · hydrology.py<br/>impact.py · analysis.py + 30 module"]
    end

    subgraph DATA["Tầng dữ liệu"]
        MONGO[("MongoDB<br/>User · Session · Scenario<br/>SimulationRun · AuditEvent")]
        STL["Asset STL địa hình<br/>(không commit — bản quyền)"]
    end

    SPA -->|"HTTPS/JSON + cookie"| REST
    SPA -->|"GET /api/v1/assets/*.stl"| REST
    WSCL -->|"WS /ws (cookie auth)"| WSHUB
    REST --> AUTH
    REST --> MONGO
    REST -->|"Bearer token nội bộ"| SIMSRV
    WSHUB -->|"emitRunEvent"| REDIS
    SIMSRV --> ENG
    ENG -->|"kết quả JSON"| SIMSRV
    SPA -->|"fetch STL"| REST
```

### 2.2. So sánh kiến trúc quy phạm vs. hiện thực

| Thành phần quy phạm | Vai trò mục tiêu | Hiện thực trong repo | Ghi chú |
|---|---|---|---|
| `svc-api` | REST + WS, auth/RBAC, điều phối | `backend/api` (Express 5 + Mongoose) | Đã có đầy đủ route, problem+json, rate-limit |
| `svc-sim` | Vòng lặp mô phỏng động | `backend/python` (HTTP server nội bộ) | Hiện thực dưới dạng process Python cục bộ thay vì microservice NestJS |
| `svc-ingest` | Kết nối dữ liệu ngoài (OSM, thời tiết) | *Chưa có* — đầu vào là kịch bản người dùng nhập | Lộ trình; dữ liệu hiện là synthetic |
| `svc-cortex` | AI gợi ý/quyết định | *Chưa có* — thay bằng module phân tích toán–lý | Bandit/RL-lite có trong `bandit.py` ở mức thư viện |
| DB lõi (MySQL) | Kịch bản, người dùng, audit | MongoDB (`User`, `AuthSession`, `Scenario`, `SimulationRun`, `AuditEvent`) | Một DB cho đơn giản hóa đồ án |
| DB chuỗi thời gian (Mongo `hcos_ts`) | Snapshot trạng thái | Nhúng trong `SimulationRun` document | Đủ cho quy mô prototype |
| Redis | Streams, cache, DLQ, fan-out WS | Tùy chọn `REDIS_URL` cho pub/sub WS (`lib/redis.ts`) | Session vẫn ở MongoDB; không đặt Redis vẫn chạy |
| Docker Compose | Đóng gói triển khai | *Không* — chạy trực tiếp `npm` + `python` | Quy ước đồ án: không Docker |

### 2.3. Phân chia tầng trong `backend/api`

```mermaid
flowchart LR
    subgraph R["routes/"]
        A["authRoutes<br/>register/login/logout/me"]
        B["scenarioRoutes<br/>CRUD kịch bản"]
        C["simulationRoutes<br/>run/replay/compare"]
        D["analysisRoutes<br/>POST /analysis (33 module)"]
        E["dataRoutes<br/>network/basin/contracts/assets"]
        F["adminRoutes<br/>quản trị (admin only)"]
    end
    subgraph M["middleware/"]
        M1["csrf · rateLimit · problem+json"]
        M2["requireAuth · requireRole"]
    end
    subgraph S["services/"]
        S1["simulatorClient<br/>gọi Python + token"]
        S2["authService · sessions"]
    end
    subgraph L["lib/"]
        L1["events.ts — event bus"]
        L2["redis.ts — pub/sub tùy chọn"]
    end
    R --> M --> S
    S --> L
```

Các file chính và vai trò:

| File | Vai trò |
|---|---|
| `backend/api/src/app.ts` | Khởi tạo Express, gắn middleware, mount `/api/v1`, serve `WEB_DIST` ở production. |
| `backend/api/src/index.ts` | Tạo HTTP server, gọi `attachWebSocket(server)`, listen `API_PORT`. |
| `backend/api/src/ws.ts` | WebSocket hub `/ws`: upgrade chỉ đúng path, xác thực bằng session cookie, gửi `connection.ready`, broadcast `RunEvent` tới mọi client đã đăng nhập. |
| `backend/api/src/lib/events.ts` | Event bus trong process (`EventEmitter`) + cầu nối Redis; `emitRunEvent()` / `onRunEvent()`, mỗi instance có `INSTANCE_ID` chống echo. |
| `backend/api/src/services/simulatorClient.ts` | Client duy nhất gọi Python: `run()`, `validate()`, `analysis()`, health — token chỉ tồn tại phía server. |
| `backend/api/src/routes/analysisRoutes.ts` | Whitelist 33 tên module phân tích, validate input, forward sang Python `/internal/v1/analysis`. |
| `backend/api/src/models/` | Schema Mongoose: `User`, `AuthSession` (TTL index), `Scenario`, `SimulationRun`, `AuditEvent`. |

### 2.4. Cầu nối Frontend ↔ Backend

```mermaid
sequenceDiagram
    participant U as Người dùng (SPA)
    participant API as Express API
    participant PY as Python engine
    participant DB as MongoDB
    participant WS as WS /ws hub

    U->>API: POST /api/v1/simulations (scenario)
    API->>API: CSRF + auth + validateScenarioInput
    API->>PY: POST /internal/v1/simulations/run (Bearer token)
    PY-->>API: emitRunEvent(started) + kết quả JSON
    API->>DB: lưu SimulationRun + AuditEvent
    API-->>WS: broadcast run.completed
    WS-->>U: invalidate tag "Run" → refetch
    API-->>U: 200 + run document
```

---

## 3. NỀN TẢNG TOÁN HỌC & VẬT LÝ CỐT LÕI

Phần này là "trái tim" của đề tài — toàn bộ mô hình được cài đặt trong `backend/python/`, mỗi module có **unittest riêng** và nhiều module có **giá trị vàng (golden values)** đối chiếu tay.

### 3.1. Mô hình CTM giao thông — `simulator.py`

**Bài toán:** Mô phỏng dòng xe trên mạng đường như dòng chảy trong kênh hở — xe là "chất lưu", mật độ là mật độ giao thông, tắc đường là "sóng sốc". Mô hình chọn là **Cell Transmission Model (CTM)** của Daganzo: mỗi link được chia thành các ô (cell), xe di chuyển giữa các ô rời rạc theo bước thời gian.

**Các hàm chính:**

| Hàm | File | Ý nghĩa vật lý |
|---|---|---|
| `_triangular_parameters()` | `simulator.py:66` | Suy ra 4 tham số tam giác (tốc độ tự do, mật độ tới hạn, mật độ kẹt, dung lượng) từ đặc tính link. |
| `_keyed_demand_factor()` | `simulator.py:75` | Nhiễu demand tất định theo `(seed, step)` — giữ determinism mà vẫn có biến thiên giờ cao điểm. |
| `_effective_cell_waves()` | `simulator.py:81` | Tính sóng khai thác hiệu dụng sau mỗi bước CTM. |
| `_waterfill()` | `simulator.py:104` | **Phân bổ dòng chảy qua nút giao theo nguyên tắc water-filling**: chia cung cấp cho các cung cầu theo thứ tự ưu tiên, giống rót nước vào các bình — đảm bảo không vượt quá dung lượng nhận. |
| `_node_flows()` | `simulator.py:155` | Ghép các hàm cơ bản trên thành dòng chảy nút–nút của toàn mạng. |
| `_linear_ctm_topology()` / `_network_ctm_topology()` | `simulator.py:262,379` | Dựng đồ thị ô CTM: mỗi link → chuỗi ô, mỗi nút giao → điểm kết nối với quy tắc chuyển làn/điểm đấu. |
| `_simulate_ctm()` | `simulator.py:440` | **Vòng lặp CTM chính**: với mỗi bước `dt` giây (mặc định 5 s), tính dòng gửi/nhận qua mọi mặt cắt, cập nhật số xe mỗi ô, ghi nhận metrics. Hỗ trợ continuation (`initial_origin_queue`) để module multirate warm-start. |
| `run_scenario()` | `simulator.py:1028` | Điều phối toàn bộ: validate input → dựng topology → chạy CTM → chạy flood-lite → tính impact hệ số link → trả `EngineResult`. |

**Điều kiện ổn định CFL:** bước thời gian phải thỏa `dt ≤ L/(k·v_f)` với `k` là số sóng; vi phạm sẽ làm mô hình mất ổn định — được kiểm tra bởi `check_cfl()` trong `invariants.py`.

```mermaid
flowchart LR
    subgraph LINK["Một link giao thông = chuỗi ô CTM"]
        C1["Ô 1<br/>n₁ xe"] -->|"gửi q₁₂"| C2["Ô 2<br/>n₂ xe"] -->|"gửi q₂₃"| C3["Ô …<br/>n_k xe"]
    end
    J{("Nút giao<br/>water-filling")}
    C3 --> J
    J -->|"phân bổ cung"| D1["Link hướng khác"]
    J -->|"phân bổ cung"| D2["Link hướng khác"]
```

### 3.2. Thủy văn — `hydrology.py` (SCS-CN + Flood-lite)

**Bài toán:** Từ lượng mưa theo thời gian, tính lượng nước mưa trực tiếp (runoff) và lan truyền qua mạng thoát nước nội đô Hà Nội — ba ô lưu vực, đường ống, trạm bơm.

**Các hàm chính:**

| Hàm | Ý nghĩa |
|---|---|
| `scs_cn_runoff_mm()` | **Đường cong SCS-CN kinh điển**: `Q = (P − 0.2S)² / (P + 0.8S)` với `S = 25400/CN − 254` (mm). CN là "curve number" tổng hợp độ phủ mặt, độ dốc, đất — càng cao càng nhiều nước chảy bề mặt. |
| `scs_cn_runoff_increment_mm()` | Runoff **từng bước** (incremental) để mô phỏng mưa đến từng phút. |
| `mixed_scs_cn_runoff_increment_mm()` | Mở rộng cho nhiều vùng CN khác nhau trong cùng một ô. |
| `alternating_block_storm()` | **Mưa thiết kế phân phối block luân phiên** theo IDF: sắp xếp cường độ mưa giảm dần rồi xếp so le — mô phỏng đúng tính chất "đỉnh mưa nằm giữa chuỗi" của mưa đô thị. |
| `full_pipe_manning_flow()` | **Công thức Manning đầy ống**: `Q = (1/n)·A·R^(2/3)·S^(1/2)` — tính lưu lượng tối đa của cống tròn theo độ nhám `n`, bán kính thủy lực `R`, độ dốc `S`. |
| `pump_power_w()` | Công suất bơm `P = ρgQH/η` — trạm bơm thoát nước khi mực nước vượt ngưỡng. |
| `steady_state_excess_depth_m()` | Độ sâu nước dư ở trạng thái cân bằng cho một ô lũ. |
| `run_flood_lite()` | **Flood-lite**: lưới ô lũ + cống + bơm; mỗi phút: mưa→runoff→volume→route qua cống/bơm→cập nhật độ sâu. Có `initial_state`/`final_state` để continuation cho multirate coupling; có hysteresis cho bơm. |

**Ví dụ vàng trong test:** `golden_three_cell_storm()` — mưa chuẩn cho 3 ô, dùng đối chiếu regression.

### 3.3. Tác động lũ → giao thông — `impact.py`

**Bài toán:** Khi đường bị ngập, xe phải giảm tốc/đổi làn. Module này biến **độ sâu nước** (từ flood-lite) thành **hệ số ảnh hưởng** (0–1) lên tốc độ và sức chứa link.

| Hàm | Ý nghĩa |
|---|---|
| `raw_depth_impact_factors()` | Ánh xạ depth (m) → impact factor theo đường cong: nông → ít ảnh hưởng, sâu → gần như đóng đường. |
| `step_impact_filter()` | **Bộ lọc hysteresis**: impact không nhảy tức thì mà trơn theo thời gian (rise/fall khác nhau) — phản ánh thực tế tài xế phản ứng chậm và nước rút chậm. |
| `edge_depth_from_cells()` | Lấy độ sâu đại diện cho một cạnh mạng từ các ô lũ lân cận. |
| `compute_link_impact_schedule()` | Toàn bộ lịch trình impact theo phút cho mọi link — đầu vào cho vòng lặp coupled. |

### 3.4. Phân bổ luồng — `assignment.py`

| Hàm | Ý nghĩa |
|---|---|
| `bpr_time()` | Hàm chi phí BPR kinh điển: `t = t₀·(1 + α·(v/c)^β)` — thời gian đi vs lưu lượng, α=0.15, β=4. |
| `assign_static()` | Phân bổ tĩnh: **AON** (All-or-Nothing — mọi xe đi đường ngắn nhất), **UE** (User Equilibrium xấp xỉ — lặp dịch chuyển lưu lượng), **SO** (System Optimum). Trả về chỉ số PoA (Price of Anarchy) = SO/UE trên hành lang. |

### 3.5. Tín hiệu giao thông — `signals.py`

| Hàm | Ý nghĩa |
|---|---|
| `flow_ratio()` | Độ bão hòa `X = q/s` — so lưu lượng thực với lưu lượng bão hòa. |
| `webster_plan()` | **Công thức Webster** chia thời gian xanh cho các hướng tại nút đèn: `G_i = C·(y_i/y) + Δt_adj`, tối ưu độ trễ trung bình. |
| `webster_uniform_delay()` | Độ trễ đồng đều theo Webster cho đánh giá phương án. |
| `evaluate_plan()` | Chấm điểm một phương án đèn (delay tổng, số lần dừng). |
| `green_wave_offsets()` | **Sóng xanh**: tính offset thời gian cho các nút đèn dọc hành lang sao cho xe chạy liên tục không dừng. |
| `max_pressure_step()` / `max_pressure_schedule()` | **Điều khiển Max-Pressure** (Varaiya): mỗi bước chọn pha có "áp suất" `occ(in) − occ(out)` lớn nhất; phiên bản schedule có **spillback** (không gửi vào link đầy) và **min-green** (giữ pha tối thiểu). |

### 3.6. Đồng bộ đa tốc độ — `multirate_coupling.py` (điểm mới nhất)

Đây là minh chứng cho nguyên tắc "coupling qua trung gian": lũ tiến **1 phút/bước**, CTM tiến **5 giây/bước** (12 bước con mỗi phút). Hàm `run_two_rate_scenario()`:

```mermaid
flowchart TD
    M["Phút m"] --> F["flood-lite:<br/>mưa → runoff → route → depths"]
    F --> I["impact.py:<br/>depths → hệ số link phút m"]
    I --> C["CTM: 12 substep × 5s<br/>warm-start từ queue phút trước"]
    C --> V["vehicles_in_network →<br/>runoff bổ sung phút m+1 (2 chiều)"]
    V --> M2["Phút m+1"]
```

- **Chiều flood→traffic:** `compute_link_impact_schedule()` cho hệ số làm chậm/giảm dung lượng link.
- **Chiều traffic→flood:** số xe trong mạng phút trước → cộng "extra runoff" (hệ số `runoff_per_vehicle_mm`, nhãn **U** — chưa hiệu chuẩn vật lý) vào chunk mưa phút sau.
- Đã kiểm chứng mass-balance ~1e-14 giữa hai solver.

### 3.7. Các module phân tích bổ sung (chọn lọc)

| Module | Nội dung toán |
|---|---|
| `equilibrium.py` | Shapley value (n≤8 exact, n>8 sampling), Bayesian Nash 2×2, Mean-Field Game LQ (RK4). |
| `nsga2.py` | Thuật toán di truyền đa mục tiêu NSGA-II: non-dominated sort, crowding distance, SBX crossover, polynomial mutation. |
| `shallowwater.py` / `shallowwater2d.py` | Saint-Venant 1-D/2-D, Rusanov flux, dam-break; bảo toàn khối lượng chính xác (đã fix bug cập nhật in-place vi phạm Godunov). |
| `powergrid.py` | Đường cong gió cubic, PV có hệ số nhiệt, sàng lọc an ninh N−1 bằng LODF, DC-OPF dạng LP (HiGHS). |
| `airquality.py` | Khuếch tán Briggs urban, Gaussian plume mặt đất, cân bằng quang hóa Leighton NO/NO₂/O₃, AQI Việt Nam + NowCast. |
| `optimize.py` | `pump_ahead_lp` — LP bơm trước mưa (khớp y hệt ví dụ đặc tả: chi phí 31700, đỉnh 11600<12000). |
| `assimilation.py` | EnKF perturbed-observation; `flood_assimilation` có `correct_solver` đưa posterior vào state solver lũ. |
| `si.py` / `identifiability.py` | Chẩn đoán nhận dạng cấu trúc bằng Lie derivative + sympy rank test. |
| `shield.py` | `shield_with_backup` (verify + fallback) và `maximal_invariant_set` — shield synthesis trên MDP hữu hạn bằng greatest fixpoint. |
| `rgcn.py` | R-GCN-lite forward pass (chưa train). |
| `sectorpack.py` | Khung SPF-lite: service level φ, RSM cascade, degrade ladder. |
| `invariants.py` | 15+ kiểm tra bất biến: bảo toàn xe, CFL, mật độ kẹt, cân bằng nước lũ, thứ tự thời gian, non-negativity. |
| `analysis.py` | **Bộ điều phối**: 33 module expose qua `POST /api/v1/analysis`; lỗi một module cô lập trong `module_errors`, không làm hỏng module khác. |

---

## 4. CƠ CHẾ VẬN HÀNH, ĐỒNG BỘ ĐA TỐC ĐỘ VÀ KIỂM SOÁT AN TOÀN

### 4.1. Determinism & Replay

Mọi run gắn `seed`; nhiễu demand, thứ tự xử lý và Monte Carlo đều suy ra tất định từ seed. Hệ quả:

- `POST /api/v1/simulations/:id/replay` chạy lại cùng kết quả.
- `POST /api/v1/simulations/compare?base=&alt=` đối chứng hai kịch bản.
- Regression test so sánh kết quả golden — một thay đổi code vô tình phá determinism sẽ bị bắt ngay.

### 4.2. WebSocket & đồng bộ thời gian thực

```mermaid
sequenceDiagram
    participant B as Browser (SPA)
    participant W as ws.ts hub
    participant E as events.ts bus
    participant R as Redis (optional)

    B->>W: GET /ws (Upgrade + cookie hcos_session)
    W->>W: sessionTokenFromUpgrade → auth
    W-->>B: {"type":"connection.ready"}
    Note over E: run bắt đầu
    E->>W: onRunEvent(started)
    W-->>B: broadcast JSON event
    opt REDIS_URL đặt
        E->>R: publish hcos:run-events
        R->>E: instance khác nhận → emit (chống echo bằng INSTANCE_ID)
    end
    B->>B: invalidateTags(["Run"]) → RTK Query refetch
```

Client SPA (`lib/runEvents.ts`): same-origin, cookie tự gửi, lazy-connect, reconnect backoff 1s→15s, unsubscribe đóng socket khi hết listener.

### 4.3. Kiểm soát an toàn (Shield & bất biến)

- **`shield_with_backup`** (`shield.py`): trước khi áp hành động đề xuất, verify theo ràng buộc tuyến tính; nếu vi phạm → thử backup đã verify; nếu cả hai đều unsafe → báo `unsafe` thay vì clamp mù.
- **`maximal_invariant_set`** (`shield.py`): greatest fixpoint trên MDP hữu hạn — tập trạng thái mà tồn tại chính sách giữ hệ thống an toàn mãi mãi. *Đây là shield synthesis thật ở mức thuật toán, chưa phải continuous Hamilton–Jacobi.*
- **`check_run_extras` / `check_flood_volume_balance` / `check_link_factors`** (`invariants.py`): chạy tự động trong module `invariants` của analysis — mọi run đều "khám sức khỏe" vật lý.

### 4.4. Phân quyền & bảo mật

| Cơ chế | Hiện thực |
|---|---|
| Session | Token ngẫu nhiên → chỉ lưu **hash** trong MongoDB, cookie `hcos_session` HttpOnly, TTL index tự xóa. |
| RBAC | `viewer` (đọc), `analyst` (+ tạo/chạy kịch bản, analysis), `admin` (+ admin routes). Server enforce, không tin client. |
| CSRF | Mutation yêu cầu same-origin (`Sec-Fetch-Site`/Origin check) — bảo vệ cookie auth. |
| Rate limit | Theo route (ví dụ analysis 10 req/phút). |
| Token simulator | `HCOS_SIMULATOR_TOKEN` chỉ trong env server; không bao giờ lộ ra `VITE_*` hay bundle. |
| Problem+json | Mọi lỗi trả RFC 7807 — frontend parse thống nhất qua `lib/errors.ts`. |

---

## 5. HỆ THỐNG PHÂN TÍCH NÂNG CAO

Endpoint `POST /api/v1/analysis` nhận `{scenario | run, modules[], params{}}` và trả kết quả từng module — **compute-on-demand, không persist** (trừ run gốc). Bảng đầy đủ 33 module:

`invariants · demand · assignment · signals · flood2d · resilience · monte_carlo · metrics · coupled_demand · multirate_coupled · equilibrium · chemistry · assimilation · shallowwater · nsga2 · mms · stackelberg · sir · flood_assimilation · powergrid · airquality · optimize · sectorpack · shield · si · rgcn · microscopic · metro · bandit · conformal · waterquality · mpc · cascade · identifiability`

Ví dụ luồng phân tích điển hình:

```mermaid
flowchart LR
    A["Kịch bản mưa lớn<br/>+ link Nguyễn Trãi đóng"] --> B["run_scenario()<br/>1 lần"]
    B --> C["invariants:<br/>kiểm tra vật lý"]
    B --> D["assignment:<br/>AON/UE/SO + PoA"]
    B --> E["stackelberg:<br/>leader đóng link nào tối ưu?"]
    B --> F["resilience:<br/>Bruneau triangle"]
    B --> G["multirate_coupled:<br/>flood↔traffic 2 chiều"]
    C & D & E & F & G --> H["JSON tổng hợp<br/>+ module_errors cô lập"]
```

---

## 6. GIAO DIỆN NGƯỜI DÙNG & TRẢI NGHIỆM

### 6.1. Cấu trúc SPA (`frontend/web`)

| Thành phần | Vai trò |
|---|---|
| `src/api/api.ts` | RTK Query: auth, health, scenarios, runs, replay, compare, network, basin, analysis, contracts. `tagTypes` cho cache invalidation. |
| `src/App.tsx` + routes | `/`, `/network`, `/scenarios`, `/runs`, `/analysis`, `/globe3d`, admin — guard theo role. |
| `src/components/AppShell.tsx` | Layout chính: sidebar nav, topbar health badge, notice, stagger-entrance mỗi route. |
| `src/pages/Globe3DPage.tsx` | Viewer three.js: terrain STL + overlay link/flood/basin/vehicles theo phút mô phỏng, sparkline, playback 1–8×, form kịch bản đầy đủ. |
| `src/lib/runEvents.ts` | WS client (mục 4.2). |
| `src/lib/animate.ts` | anime.js v4: `staggerEntrance`, `popIn`, `countUp`, `floatLoop`, `pulseLoop` — tôn trọng `prefers-reduced-motion`. |
| `src/styles.css` | Dark "mission control": Be Vietnam Pro + JetBrains Mono, ~150 class, metric card accent, glass topbar. |

### 6.2. Minh họa kiến trúc UI

```mermaid
flowchart TB
    subgraph NAV["Sidebar điều hướng"]
        N1["Tổng quan"] & N2["Mạng lưới"] & N3["Kịch bản"] & N4["Lượt mô phỏng"] & N5["Phân tích"] & N6["3D"] & N7["Quản trị"]
    end
    subgraph PAGE["Nội dung trang"]
        P1["Metric cards + count-up"]
        P2["Bảng runs + status WS live"]
        P3["Form 33-module analysis"]
        P4["Viewer 3D: STL terrain + overlay"]
    end
    NAV --> PAGE
```

> **Lưu ý:** Viewer 3-D dùng terrain STL **trang trí, chưa georeference** với mạng synthetic 4-link — overlay đặt tại tâm địa hình, không phải bản đồ GIS thật. File STL không nằm trong Git vì chưa xác nhận quyền phân phối.

---

## 7. KIỂM THỬ & KIỂM CHỨNG

### 7.1. Kim tự tháp kiểm thử

```mermaid
flowchart BT
    T1["Unit test Python<br/>211 tests — mọi module toán"] --> T2["Integration test<br/>test_server · test_internal_simulator<br/>(HTTP thật, token, 403/422/200)"]
    T2 --> T3["API integration<br/>npm test — auth, RBAC, CSRF,<br/>runs, compare, assets (MongoDB _test DB)"]
    T3 --> T4["Build/typecheck<br/>npm run build · typecheck"]
    T1 -.->|"golden values<br/>(Webster, Manning, Leighton,<br/>pump-LP, Weibull gió)"| T1
```

### 7.2. Kết quả kiểm chứng gần nhất

| Suite | Kết quả |
|---|---|
| `python -m unittest` (toàn bộ `backend/python/tests/`) | **211 tests OK** |
| `npm run typecheck` | pass |
| `npm run build` | pass |
| `npm test` (Node API, cần MongoDB local) | pass |
| Smoke test `/internal/v1/analysis` | 200, `module_errors: {}` trên 33 module |
| Smoke WS | đăng ký → cookie → `/ws` → nhận `connection.ready` + `run.started/completed` |

Một lỗi flaky đã ghi nhận: `ConnectionAbortedError WinError 10053` trong `test_internal_simulator` trên Windows — pass khi chạy lại nguyên file; không liên quan logic nghiệp vụ.

### 7.3. Nguyên tắc báo cáo kết quả

Mọi số liệu trong demo/docs đều được gắn nhãn nguồn: **U** (uncalibrated — chưa hiệu chuẩn), **synthetic** (dữ liệu tổng hợp), hoặc **verified** (đối chiếu golden/spec). Tuyệt đối không tuyên bố: hiệu chuẩn với dữ liệu thật Hà Nội, giá trị vận hành, hay hoàn thành các pha P0–P13 của City OS đầy đủ.

---

## 8. PHÂN CÔNG CÔNG VIỆC NHÓM

Nhóm 3 người, phân chia theo nguyên tắc: hai phần tương đương về khối lượng, một phần chuyên sâu nhất (toán–lý + backend mô phỏng). Bảng dưới khớp với kiến trúc quy phạm và hiện thực repo.

| Thành viên | Vai trò | Phạm vi công việc | File/module phụ trách | Tỷ trọng |
|---|---|---|---|---|
| **TV1 — Frontend & trải nghiệm** | `svc-web` / `svc-ops` | SPA React+Vite: auth UI, dashboard, scenario builder, runs, trang analysis, viewer 3-D; WS client; hiệu ứng anime.js; theme. | `frontend/web/src/**` (`App.tsx`, `api/api.ts`, `pages/*`, `components/*`, `lib/runEvents.ts`, `lib/animate.ts`, `styles.css`, `vite.config.ts`) | ~33% |
| **TV2 — API, dữ liệu & vận hành** | `svc-api` / DB / DevOps | Express API: routes, auth/RBAC/CSRF/rate-limit, models Mongoose, WS hub + Redis pub/sub, simulator client, seed admin; hướng dẫn vận hành & test tích hợp. | `backend/api/src/**` (`app.ts`, `index.ts`, `ws.ts`, `lib/events.ts`, `lib/redis.ts`, `routes/*`, `models/*`, `services/*`, `middleware/*`) | ~33% |
| **TV3 — Engine mô phỏng & toán–lý** | `svc-sim` / `svc-cortex` (toán) | Toàn bộ engine Python: CTM, SCS-CN, flood-lite, impact, assignment, signals, multirate coupling 2 chiều, và 30+ module phân tích nâng cao; toàn bộ unittest. | `backend/python/*.py` (`simulator.py`, `hydrology.py`, `impact.py`, `assignment.py`, `signals.py`, `multirate_coupling.py`, `analysis.py`, các module toán…), `backend/python/tests/*` | ~34% (chuyên sâu nhất) |

### 8.1. Ma trận phụ thuộc & tích hợp

```mermaid
flowchart LR
    TV1["TV1: Frontend"] -->|"REST /api/v1 + WS /ws"| TV2["TV2: API + DB"]
    TV2 -->|"Bearer token /internal/v1/*"| TV3["TV3: Python engine"]
    TV3 -->|"JSON kết quả + events"| TV2
    TV2 -->|"simulation.run.* events"| TV1
```

Các điểm tích hợp cần phối hợp chặt: (1) contract JSON giữa `simulatorClient.ts` ↔ `server.py`; (2) `RunEvent` schema giữa `events.ts` ↔ `runEvents.ts`; (3) `AnalysisModuleName` union type ↔ whitelist Python; (4) biến môi trường `.env.example` dùng chung.

### 8.2. Kết quả đóng góp theo thành viên (minh họa báo cáo)

- **TV1:** ~15 trang/route, design system hoàn chỉnh, 2 client realtime (REST cache + WS), hiệu ứng motion tôn trọng accessibility.
- **TV2:** 8 nhóm route REST + WS hub + optional Redis fan-out, 5 Mongoose models có TTL/audit, tài liệu `OPERATIONS.md`, integration test với DB cô lập.
- **TV3:** ~30 module Python, 211 unit test, các thuật toán có kiểm chứng golden-value; coupling đa tốc độ 2 chiều flood↔traffic; pipeline phân tích 33 module.

---

## 9. KẾT LUẬN & LỘ TRÌNH

### 9.1. Kết luận

Đồ án đã hiện thực hóa một **prototype đô thị số cục bộ** đúng tinh thần RE:ACT: người dùng mô tả kịch bản → engine mô phỏng động học giao thông–thủy văn có coupling hai chiều → hệ thống đánh giá tác động đa chiều (33 module phân tích) → mọi thứ replay/audit được, có kiểm chứng bất biến vật lý và phân quyền an toàn. Ba nguyên tắc kiến trúc (single-writer, mediated coupling, determinism) được giữ xuyên suốt và có test bảo vệ.

### 9.2. Thành thật về giới hạn

| Hạng mục | Trạng thái |
|---|---|
| Dữ liệu | **100% synthetic** — chưa có ingestion dữ liệu thật (OSM/time-series), chưa hiệu chuẩn tham số cho Hà Nội. |
| Triển khai | Chạy local (`npm` + `python`); chưa Docker/deploy/TLS/backup tự động/email verification. |
| Mô hình | Nhiều module là "bản rút gọn có test" của đặc tả đầy đủ: OPF chỉ LP, SWE-2D first-order, shield chỉ trên MDP hữu hạn, SI là diagnostic không phải chứng minh, sector packs mới có khung. |
| Viewer 3-D | Minh họa trên terrain trang trí, chưa georeference GIS. |
| WS | Chỉ lifecycle events (started/completed/failed), chưa per-tick delta stream như REQ-F-23 đầy đủ. |

### 9.3. Lộ trình đề xuất

1. **Ingestion thật:** kết nối OSMnx/Overpass cho mạng đường, nguồn mưa (IMHEN), cảm biến — thay synthetic bằng dữ liệu có nhãn nguồn.
2. **Hiệu chuẩn:** dùng `metrics.py` (GEH/RMSE/MAPE/NSE) + `optimize.py` (SPSA/NSGA-II) hiệu chỉnh tham số CTM/SCS-CN trên dữ liệu quan trắc.
3. **Per-tick streaming:** mở rộng `RunEvent` thành delta state theo REQ-F-23 (subprotocol, rate-limit) cho viewer mượt hơn.
4. **Georeference:** gán tọa độ thật cho 4-link mạng → overlay 3-D khớp bản đồ.
5. **Nâng cấp mô hình theo đặc tả:** OPF→QP/AC, SWE-2D→có topography/wet-dry, shield→continuous, sector packs→đủ 9 module ngành.

---

## PHỤ LỤC A — BẢN ĐỒ MÃ NGUỒN NHANH

```
HanoiOS/simulation-public-release/
├── backend/
│   ├── api/src/            # Express API (TV2)
│   │   ├── app.ts index.ts ws.ts db.ts
│   │   ├── lib/{events,redis}.ts
│   │   ├── routes/{auth,scenario,simulation,analysis,data,admin}Routes.ts
│   │   ├── services/simulatorClient.ts
│   │   ├── models/  middleware/  types/
│   └── python/             # Engine mô phỏng (TV3)
│       ├── server.py       # HTTP nội bộ + token auth
│       ├── simulator.py    # CTM + run_scenario
│       ├── hydrology.py    # SCS-CN + flood-lite + Manning + bơm
│       ├── impact.py       # depth→impact + hysteresis
│       ├── assignment.py signals.py multirate_coupling.py
│       ├── analysis.py     # điều phối 33 module
│       └── tests/          # 21 file unittest
├── frontend/web/src/       # SPA (TV1)
│   ├── api/api.ts          # RTK Query endpoints
│   ├── pages/              # Dashboard, Network, Scenarios,
│   │                       # Runs, Analysis, Globe3D, Admin, Auth
│   ├── components/AppShell.tsx Ui.tsx
│   └── lib/{runEvents,animate,errors}.ts
├── docs/                   # API.md OPERATIONS.md PROGRESS.md
│                           # project-guide/{STATUS,DECISIONS,...}
├── README.md HANDOFF.md TESTING.md .env.example
└── package.json            # workspaces root
```

## PHỤ LỤC B — THUẬT NGỮ & VIẾT TẮT

| Ký hiệu | Nghĩa |
|---|---|
| CTM | Cell Transmission Model — mô hình truyền ô giao thông |
| SCS-CN | Soil Conservation Service — Curve Number (thủy văn) |
| PCU | Passenger Car Unit — đơn vị quy đổi xe |
| CFL | Courant–Friedrichs–Lewy — điều kiện ổn định bước thời gian |
| UE / SO / PoA | User Equilibrium / System Optimum / Price of Anarchy |
| EnKF | Ensemble Kalman Filter — đồng hóa dữ liệu |
| LP / OPF / LODF | Linear Program / DC Optimal Power Flow / Line Outage Distribution Factor |
| AQI / NowCast | Chỉ số chất lượng không khí / thuật toán trung bình động |
| RE:ACT | Reason–Execute–Assess–Control–Track — vòng lặp lõi |
| U | Uncalibrated — tham số chưa hiệu chuẩn (nhãn bắt buộc) |

---

*Báo cáo được lập trình dựa trên mã nguồn thực tế trong repository `simulation-public-release`, tài liệu quy phạm `docs/project-guide/01_SYSTEM_ARCHITECTURE.md` và `02_MATH_AND_PHYSICS.md`, và kết quả kiểm thử tự động gần nhất. Mọi nội dung mô phỏng đều là **mô hình tính toán trên dữ liệu tổng hợp**, không phải kết quả thực nghiệm hay hệ thống vận hành thật.*
