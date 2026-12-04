# PROGRESS — Tiến độ triển khai Hanoi City OS

> Cập nhật: 2026-12-04. Tài liệu này tổng hợp trạng thái thực tế của mã nguồn so với bộ đặc tả trong `docs/project-guide/`. Nguyên tắc: chỉ ghi "đã làm" những gì có code và test chứng minh; mọi tham số U/placeholder giữ nguyên nhãn chưa kiểm chứng.

## 1. Bối cảnh quyết định

- **DEC-003 (Accepted):** thay lớp ứng dụng bằng Express/Vite + MongoDB/Mongoose, **giữ lõi mô phỏng Python** hiện có. Không Docker, không Redis.
- Kiến trúc City OS đầy đủ (đa dịch vụ, P0–P13 trong `PLAN.md`) là **kiến trúc đích**, chưa phải hiện trạng. Prototype hiện tại là "local full-stack" mô phỏng dữ liệu tổng hợp.

## 2. Đã triển khai (có code + test)

### 2.1. Ứng dụng web (`frontend/web`)

- SPA Vite + React 19 + TypeScript + React Router 8; đăng nhập/đăng ký; `AuthContext` giữ phiên; Redux Toolkit/RTK Query cho dữ liệu máy chủ.
- Các màn hình: đăng nhập, đăng ký, dashboard, network/basin, danh sách/tạo/sửa/chi tiết kịch bản, lịch sử và chi tiết lượt chạy (replay, so sánh), phân tích module, viewer 3-D `/globe3d`, admin users/audit. Responsive (đã kiểm 360/768/1280 px).
- Giao diện "mission control" dark theme (viết lại toàn bộ `styles.css`): bảng màu navy/cyan, font Be Vietnam Pro (hỗ trợ dấu tiếng Việt) + JetBrains Mono cho dữ liệu, panel bo góc + glow accent, topbar kính mờ (backdrop-blur), nav active có chỉ báo cyan, metric card có thanh accent trái, trạng thái service dot, auth page 2 cột với art panel. Toàn bộ class hiện có được cover; không đổi markup/API contract.
- Hiệu ứng anime.js v4 (`src/lib/animate.ts`, tôn trọng `prefers-reduced-motion`): stagger fade-rise khi chuyển route, pop-in + count-up số cho metric card, sparkline vẽ nét (stroke-dashoffset), camera dolly-in khi mở viewer 3-D, fade canvas WebGL, auth page có 3 orb trôi + pulse, nút primary có shine sweep, notice trượt vào, gạch đoạn corridor chạy, nav link gạch chân gradient.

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
| `metrics.py` — GEH, RMSE, MAE, MAPE, wMAPE, PBIAS, RSR, KGE, peak errors, inundation POD/FAR/CSI, harmonic speed, sensitivity OAT (§12.3) | Đã có, có test; batch-30 thêm bộ chỉ số ngập/thời gian di chuyển khớp ví dụ đặc tả |
| `assignment.py` — BPR, AON, MSA/User-equilibrium, system optimum, Wardrop gap (§4) | Đã có, có test; đường đi liệt kê sẵn, mạng nhỏ |
| `signals.py` — Webster + uniform delay + `round_greens_largest_remainder`/`adaptive_webster_segments`/`phase_pressures_mp`/`mp60_decide`/`green_wave_two_way` (§5) | Đã có, có test; batch-30 thêm §5.4 làm tròn/thích nghi, §5.5 MP-60, §5.6 quét chu kỳ hai chiều; chưa MAXBAND MILP |
| `flood2d.py` — khuếch tán 2-D đơn giản hóa (§7.5 rút gọn, không momentum) | Đã có, có test |
| `optimize.py` — PID velocity form + SPSA + `nelder_mead` (§11) | Đã có, có test; batch-30 thêm Nelder-Mead tất định |
| `resilience.py` — Bruneau triangle R + 4 chiều (§15.2) | Đã có, có test |
| `microscopic.py`/`microbridge.py` — IDM car-following + MOBIL lane change (§3.7), platoon detector và cầu CTM↔IDM | Đã có; `micro_link_id` cho phép chọn một cạnh trong tuyến, CAR-only; runtime guard bảo toàn PCU và flux matching theo min(capacity CTM, IDM); code mới chưa được chạy test/build nên trạng thái kiểm chứng còn mở |
| `demand.py` — gravity model + Furness IPF ràng buộc kép (§3.8) | Đã có, có test; khớp ví dụ 13 vòng; batch-30 thêm `default_time_profile`/`profile_at`/`demand_over_time` (λ(t) 24h, d_ij(t)=T·λ·m, PCU) + `calibrate_beta` chia đôi (khôi phục β=0.1 đúng ví dụ) |
| `games.py` — PoA bound Roughgarden–Tardos, Pigou/Braess kinh điển (§4.4) | Đã có, có test |
| `metro.py` — dwell, batch queue, Erlang-C, logit mode choice, cascade tuyến, `simulate_metro_line` event-driven (INV-11), `station_kpi14`, `dispatch_frequencies` MILP (§6) | Đã có, có test; khớp ví dụ đặc tả + ví dụ MILP §6.6 (f=(10,10), obj 2 970 000); expose qua analysis module `metro`; chưa nối vào simulator |
| `waterquality.py` — Streeter–Phelps DO sag (§7.8) | Đã có, có test |
| `cascade.py` — Motter–Lai cascade, k-core, percolation ER, SIR, viability 1-D lưới (§8.4–8.6, §15) | Đã có, có test; rút gọn |
| `powergrid.py` — DC PTDF/LODF, DC power flow, `liion_thevenin_simulate` Thevenin 1-RC (§9) | Đã có, có test; batch-30 thêm Thevenin RC đúng công thức §9.6 (V1 mũ, khớp ví dụ spec); synthetic, chưa SCUC/thermal |
| `airquality.py` — Gaussian plume + Briggs/Pasquill-Gifford sigma + AQI (§10) | Đã có, có test; rút gọn (chưa NO–NO₂–O₃ hóa học) |
| `mpc.py` — MPC brute-force + `mpc_receding_horizon` closed-loop (§11.4) | Đã có, có test; batch-30 thêm receding-horizon re-plan mỗi bước; vẫn single-asset groups |
| `optimize.py` (+) — weighted-sum + epsilon-constraint + pump LP (§11) | Đã có, có test; `nsga2.py` đã có (module riêng) |
| `montecarlo.py` — GCI/Richardson + ensemble MC (§12) | Đã có, có test; `mms.py` + `assimilation.py`/`flood_assimilation` đã có |
| `invariants.py` — INV-09/INV-11/INV-01-lite/INV-04,13 checks (§13) | Đã có, có test; mới 4/20 bất biến |
| `bandit.py` — LinUCB contextual bandit (§14.3) | Đã có, có test; baseline, chưa R-GCN/CMDP/CPO/shield/OOD |
| `conformal.py` — split conformal prediction (§14.8) | Đã có, có test |
| `signals.py` (+) — green-wave offsets closed-form + max_pressure_schedule (§5.6/5.4 rút gọn) | Đã có, có test; chưa MAXBAND MILP/actuated |
| `analysis.py` — endpoint phân tích: chạy scenario + 52 module | Đã nối: `POST /internal/v1/analysis` (Python), `POST /api/v1/analysis` (Express + standalone Python), trang SPA `/analysis`, có test + smoke test HTTP |
| Batch-5 deep integrations: `multirate_coupling.py` (§2 — flood-lite 1 phút ↔ CTM 12×5s warm-start interleaved, mass-balance ~0), `shallowwater2d.py` (§7.5 SWE 2-D Rusanov split, fixed Godunov in-place bug), `identifiability.py` (§15 sensitivity diagnostics), `flood_assimilation` (§12 EnKF trên 3 ô lưu lượng lũ, `correct_solver=true` feedback posterior volumes vào `initial_state`), `shield.shield_with_backup`+`cmdp_value_iteration` (§14), `signals.max_pressure_schedule` (§5 spillback+min-green), `equilibrium`+sampled Shapley/corridor MFG (§4.5), `invariants.check_run_extras`+3 check (§13), `hydrology.initial_state`/`final_state` + `simulator.initial_origin_queue` (continuation APIs), `traffic_to_hydrology` reverse coupling (vehicles→extra runoff depth, hệ số U) | Đã có, 15 test mới; phân lớn vẫn rút gọn/U — chi tiết giới hạn bên dưới |
| Viewer 3-D `/globe3d` (**CesiumJS**, batch-20; nền OSM raster thật): entity link/node/ô/lớp mưa map theo lat/lon từ `viewer_map.json`; link màu theo `link_speeds_kmh[t]`, ô ngập heatmap `depths_m`, xe = polyline động học theo tốc độ mô phỏng + chaining node (số lượng theo `link_cells_counts`), mưa theo `rainfall_depth_mm`; sparkline + playback + layer toggles; cesium@1.147.0 + vite plugin `/cesium` | Đã có; corridor synthetic — chưa phải đường OSM/DEM thật, ellipsoid không địa hình 3-D |
| Batch-6 modules (§9/§10/§11/§13/§14/§15/SPF): `powergrid` + wind/PV/N-1 LODF screening/DC-OPF LP (scipy HiGHS); `airquality` + urban Briggs σ, Gauss/line-source ground conc, Leighton NO–NO₂–O₃, AQI VN + NowCast (đều khớp giá trị vàng đặc tả); `optimize.pump_ahead_lp` + `naive_threshold_pump` (§11.4 LP chính xác, khớp ví dụ 31700/11600); `shield.maximal_invariant_set` (fixpoint greatest controlled-invariant trên MDP hữu hạn); `si.py` (Lie-derivative rank diagnostic qua sympy — chẩn đoán, không chứng minh SI); `rgcn.py` (R-GCN-lite forward pass numpy); `sectorpack.py` (SPF-lite: φ service level, RSM cascade fixpoint, degrade ladder); `invariants` + `check_flood_volume_balance` (INV-08) + `check_link_factors` (INV-07-lite) | Đã có, 22 test mới khớp golden values; 6 module expose qua analysis (`airquality`, `pump_lp`, `si`, `rgcn`, `sectorpack`, `invariant_extras`) + power_dispatch mở rộng |
| Batch-4 modules: `multirate.py` (§2 multirate Euler/RK2), `equilibrium.py` (§4.5 Shapley + Bayesian 2×2 + LQ-MFG), `signals.max_pressure_step` (§5 MBP-lite), `shallowwater.py` (§7.5 Saint-Venant 1-D Rusanov), `powergrid.economic_dispatch`/`battery_arbitrage` (§9-lite), `chemistry.py` (§10 PSS NO/NO₂/O₃), `assimilation.py` (§12 EnKF), `invariants.check_run_extras` (§13 thêm 5 check), `cascade.viability_2d_kernel` (§15), `shield.py` (§14 shield-clamp + OOD) | Đã có, có test (21 test mới); 9 module expose qua analysis endpoint, tất cả rút gọn/U |
| `coupled_demand` — metro→đường logit shift cộng vào demand rồi rerun `run_scenario` đầy đủ (§6.5 rút gọn, nhãn U) | Đã nối: analysis module 13, có test; coupling đầu tiên ảnh hưởng trạng thái CTM thật |
| `nsga2.py` — NSGA-II đơn giản hóa (non-dominated sort + crowding + SBX) (§11) | Đã có, có test; chạy trên surrogate trong analysis, chưa Pareto frontier thật trên CTM |
| `mms.py` — MMS nhiệt 1-D + `mms_catalog` 10 bài toán chuẩn §12.2.1 | Đã có, có test; batch-30 thêm catalog registry |
| `games.py` (+) — Stackelberg bilevel liệt kê (§4.5.2 rút gọn) | Đã có, có test; nối vào analysis module `stackelberg` |
| `cascade.py` (+) — SIR mean-field ODE time series (§15) | Đã có, có test; nối vào analysis module `sir` |
| `invariants.py` (+) — thêm check tốc độ/mật độ/CFL/bảo toàn cầu (§13) | Đã có, có test; tổng ~8/20 nhóm check |
| Batch-7: `powergrid.liion_ocv_v` + `liion_battery_simulate` (§9 pin Li-ion-lite: OCV-SOC lookup + R0 + C-rate + cutoff điện áp/SoC, roundtrip efficiency); `invariants` + `check_demand_partition` (INV-demand: request = entered + queue), `check_series_speed_bounds`, `check_flood_series_consistency` (INV-08-series: storage=Σdepth·area, runoff≤mưa theo bước), `check_replay_identical` (TST-DET-lite); `check_run_extras` nối 3 check mới | Đã có, 18 test mới; module analysis `liion_battery` (thứ 34) + frontend label |
| Batch-8: `microscopic.simulate_platoon` (§3.7 platoon IDM trên 1 link: IDM từng xe, leader speed profile tùy chọn + `leader_start_m`, detector crossing→flow veh/h, series mật độ/tốc độ, kiểm tra overlap & min-gap); expose 2 module analysis còn thiếu `metro` + `microscopic` (thứ 35–36) + frontend label | Đã có, 6 test mới (free-flow flow≈q=k·v, braking wave không overlap, equilibrium spacing, validation); vẫn **chưa** nối micro↔macro flux matching vào `run_scenario` |
| Batch-9: `microscopic` + `idm_equilibrium_speed_at_density` (nghịch đảo s_e(v)=1/k−l_veh bằng bisection), `ctm_speed_at_density` (FD tam giác §2), `compare_fundamental_diagrams` (so FD CTM vs IDM theo mật độ trên từng link); module analysis `micro_macro` (thứ 37) gồm bảng so sánh mọi link + `platoon_check` chạy `simulate_platoon` kiểm chứng phân tích (đo/dự đoán ≈0.998) | Đã có, 10 test mới; **bước đầu** nối micro↔macro ở mức diagnostic — chưa flux matching vào `run_scenario` |
| Batch-10: `ingest.py` — **svc-ingest-lite** (P1-ING seed): nạp CSV 3 loại (`precipitation_series`, `link_probe`, `generic_table`), validate schema/giá trị, chuẩn hóa JSON, provenance record sha256 + `status: unverified_local` + license U; lưu `data/inbox/<id>.json` idempotent; endpoint `POST /internal/v1/ingest` + `GET /internal/v1/ingests` (token-protected) | Đã có, 15 test mới (14 unit + 1 HTTP); ingest→consumer một phần: `precipitation_series`→`rainfall_ingest_id` (batch-11), `link_probe`→`probe_check` (batch-13); `generic_table` chưa có consumer, chưa UI/license-check |
| Batch-11: `rainfall_profile="custom_series"` trong contract (§2/§11 data pipeline): `rainfall_series` inline (depth/phút, len=duration, 0–50mm) hoặc `rainfall_ingest_id` resolve từ `data/inbox` qua `ingest.precipitation_to_minute_depths` (nội suy tuyến tính, 0 ngoài miền); Node API `scenarioValidation`/`Scenario`/`simulatorClient` + SPA editor (ô nhập ingest_id); `flood_lite.rainfall_series_source` ghi nguồn | Đã có, 14 test mới; ingest→consumer đầu tiên end-to-end |
| Batch-12→15: INV-12-lite `check_od_flow_conservation` + INV-03-lite `check_wardrop_gap` trong output `assignment`; module `probe_check` (consumer `link_probe`, so tốc độ probe vs `average_speed_kmh` + temporal theo `link_speeds_kmh`); snapshot traffic thêm `link_speeds_kmh` + `link_cells_counts` (PCU/cell/phút) | Đã có, ~12 test mới; module analysis thứ 38 |
| Batch-16: `waternet.py` — sector pack WTR-lite (Hazen-Williams `hf=10.67·L·Q^1.852/(C^1.852·d^4.87)`, Newton-Raphson piezometric heads + Jacobian giải tích + Gauss elimination + damping, continuity ~1e-15); module `waternet` thứ 39; fix `seedAdmin.ts` load `.env` (PowerShell 5.1) | Đã có, 10 test mới |
| Batch-17: `hazard.py` — sector pack HAZ-lite (fragility lognormal `P(depth>θ)`, depth-damage nội suy, `hazard_assessment` trên flood_lite series, portfolio loss); module `hazard` thứ 40 | Đã có, 9 test mới |
| Batch-18: `chemistry.py` mở rộng — sửa O3 photolysis production (+r2), VOC pathway r3, `o3_isopleth` EKMA-style, stiffness guard; `_analysis_chemistry` truyền `voc_ppb`/`k3`/isopleth | Đã có, 10 test mới; PSS NO2/NO verify exact |
| Batch-21 (port từ cây cũ): API hardening — middleware `requestContext`/`apiNoStore`/`corsAllowlist`/`requireJsonBody`/problem+json rate limiters (auth 10/15ph, run 10/ph, global 300/ph); `ws.ts` origin-check + heartbeat + per-owner event visibility; logout idempotent; `/admin/audit` query validation + actor serialization; `link_series` per-link telemetry/phút trong run output (density, congestion_ratio, congested_length_m, flow, capacity/speed_factor, closed) | Đã có; 6 test middleware mới; link_series cho baseline+alternative |
| Batch-19→20: `viewer_map.json` (layout georeferenced synthetic anchor HN, equirectangular, from/to_node cho chaining) phục vụ kèm `/api/v1/network`; viewer chuyển three.js → **CesiumJS** + nền OSM raster | Đã có, 2 test mới; xem §3.2 |

### 2.4. Kiểm thử hiện có

- `npm run build`: pass (API + SPA). `npm test`: 1 integration suite pass trên MongoDB (DB `*_test` ngẫu nhiên).
- Python: **388 tests pass** (`backend/python/tests/`).
- WebSocket `/ws`: đã kiểm chứng end-to-end (đăng ký → cookie → connect → nhận `simulation.run.started/completed`). Redis ở chế độ `disabled` khi không có `REDIS_URL`; `/health` báo `redis:"disabled"|"ok"|"error"`.

## 3. Chưa làm / không làm (theo đặc tả)

### 3.1. Hạ tầng và vận hành

- Chưa: TLS/reverse proxy, deploy Internet, migration/backup policy, email verification/password reset, Docker Compose, CI pipeline.
- Redis: **đã có tích hợp tùy chọn** (`REDIS_URL`) cho pub/sub sự kiện WebSocket giữa nhiều instance; phiên đăng nhập vẫn ở MongoDB. Chưa dùng Redis cho session store/cache chính.
- WebSocket `/ws`: **đã có** — broadcast vòng đời run (started/completed/failed) cho client đã xác thực bằng session cookie.
- Chưa: các service City OS đích (`svc-api` NestJS, `svc-ingest`, `svc-sim`, `svc-cortex`), MySQL `hcos_core`/`hcos_ingest`, event bus Redis Streams đầy đủ, OS shell Next.js.

### 3.2. Dữ liệu

- Toàn bộ mạng đường, lưu vực, mưa là **synthetic**; `data/source_inventory.json` ghi các nguồn thật (OSM, thời tiết, DEM, dân số, mưa thiết kế, quan trắc) ở trạng thái `U / VERIFY-BEFORE-USE` — chưa tải dữ liệu thật.
- Viewer 3-D (`/globe3d`, **CesiumJS** từ batch-20, trước là three.js batch-19): nền bản đồ **OpenStreetMap raster thật** (UrlTemplateImageryProvider, không cần ion token) + entity mô phỏng map theo lat/lon từ `viewer_map.json` (georeferenced synthetic, anchor Hà Nội, equirectangular; lat/lon từng node/link/ô) phục vụ kèm `GET /api/v1/network`; overlay trực tiếp từ run: màu link theo `link_speeds_kmh[t]` vs free-speed, ô ngập = rectangle heatmap `depths_m`, xe = polyline động học theo `link_speeds_kmh` + chaining node (số lượng theo `link_cells_counts`), lớp mưa theo `rainfall_depth_mm`. Nền = tile OSM raster thật; ellipsoid không địa hình 3-D. STL asset vẫn tồn tại nhưng viewer không dùng. Hình học hành lang vẫn synthetic — chưa phải đường OSM thật.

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
| §2 | Hệ động lực hỗn hợp, multirate, ngân sách sai số | **Một phần** | `multirate.py` Euler/RK2 + `multirate_coupling.py` flood↔CTM 2-rate thật warm-restart; **chưa** kiểm soát sai số ngân sách |
| §3.3 | CTM Godunov + ổn định CFL | **Đã** | `simulator.py`; có kiểm tra CFL/topology |
| §3.4 | Nút giao: hợp lưu/phân lưu/điều khiển | Một phần | `simulator.py` đã có `NODE_FLOWS`, WATERFILL theo ưu tiên, FIFO và bảo toàn chuyển động qua nút; chưa có `node.control` stop/signal average/explicit hoặc PTT từ `path.share` |
| §3.5 | FD động dưới tác động IMP/NET | **Một phần** | §3.5 kiểm tra hệ số trong [0,1] và `capacity_factor <= speed_factor`; FD hiệu dụng dùng sàn 0.5 m/s, giới hạn phòng thủ `rho_c <= 0.8 rho_j`, ghi số lần chỉnh và warning; chưa kiểm thử lượt này |
| §3.6 | PCU, xe máy | **Đã (một phần)** | Nhóm xe 2W/CAR/HV với PCU trong `impact.py` |
| §3.7 | Vi mô IDM + MOBIL | **Một phần; runtime integration mới, chưa kiểm chứng** | `simulator.py` dùng `microbridge.py` để thay một cạnh interior bằng CAR-only IDM/MOBIL; nối supply/demand CTM, capacity matching, phân dư PCU ở đầu vào, kiểm tra bảo toàn và xuất telemetry; `micro_link_id` đi qua Python contract, Express/Mongo, React editor và Cesium viewer. Chỉ cho `edge-02`/`edge-03`; tham số synthetic, sai khác capacity/jam density chỉ báo chẩn đoán, chưa kiểm thử hay hiệu chuẩn |
| §3.8 | Mô hình nhu cầu đi lại | **Đã (một phần)** | `demand.py`: gravity + Furness IPF khớp ví dụ; demand đơn giản cũ vẫn trong simulator |
| §3.9 | Đại lượng dẫn xuất (vận tốc, lưu lượng) | **Đã (một phần)** | Tốc độ trung bình theo cell/link, flow |
| §4 | Wardrop, BPR, UE vs SO, Price of Anarchy, bộ trò chơi | **Một phần** | `assignment.py` + `games.py`: BPR/AON/MSA/UE/SO/gap/PoA bound/Pigou/Braess; **chưa** PoA động, Stackelberg/Bayesian/MFG/Shapley, phân bổ gần-động |
| §5 | Tín hiệu: Webster, max-pressure, sóng xanh | **Đã (mở rộng)** | `signals.py`: Webster + uniform delay + green-wave + MP schedule + batch-30: làm tròn nguyên giây, thích nghi deadband, MP-60 phase pressure, quét C hai chiều; **chưa** MAXBAND MILP/actuated |
| §6 | Metro: dwell, M/M/c, logit chuyển phương thức, MILP | **Đã (rút gọn)** | `metro.py`: dwell, batch queue, Erlang-C, logit, cascade, capacity; **đã có** `simulate_metro_line` event-driven + INV-11 + `station_kpi14` + `dispatch_frequencies` MILP (batch-29); **chưa** nối vào DEM/`run_scenario` |
| §7.2 | Cưỡng bức mưa | **Đã (một phần)** | IDF alternating-block; chưa có các dạng mưa khác của MOD-WX |
| §7.3 | SCS-CN mưa → dòng chảy | **Đã** | `hydrology.py`, có mixed CN |
| §7.4 | Flood-lite kho chứa–tràn–chuyển động học | **Đã** | `run_flood_lite`, cân bằng khối lượng, CFL |
| §7.5 | Ngập 2-D và thích nghi Δt | **Một phần; SWE mới chưa xác minh** | `flood2d.py` vẫn là diffusion FTCS. `shallowwater2d.py` có Saint-Venant split Rusanov, đáy tùy chọn + hydrostatic reconstruction, hồ tĩnh, biên phản xạ, CFL, guard độ sâu, Manning bán ẩn và forcing mưa/thấm scalar, row-major hoặc schedule từng đoạn có breakpoint; cân bằng nguồn tách riêng. `depths_m` row-major chuyển tay sang Cesium. Chưa ghép `run_scenario`, chưa DEM, wet-dry benchmark hoặc kiểm định thực địa |
| §7.6 | Manning thoát nước + trạm bơm | **Đã** | `full_pipe_manning_flow`, `pump_power_w`, hysteresis |
| §7.7 | Ánh xạ ô thủy văn → cạnh mạng | **Đã (synthetic)** | `impact.py` trọng số tổng hợp |
| §7.8 | Streeter–Phelps chất lượng nước | **Đã (rút gọn)** | `waterquality.py`: DO deficit + critical time + profile; chưa nhiệt độ/reaeration nâng cao |
| §8.2–8.3 | Đường cong độ sâu → hệ số, hysteresis | **Đã** | `impact.py`; **unverified placeholder** |
| §8.4–8.6 | Cascade Motter–Lai, chỉ số Rc, hazard→impact | **Một phần** | `cascade.py`: Motter–Lai + k-core + percolation + SIR; **chưa** chỉ số Rc chuẩn, hazard→impact đầy đủ |
| §9 | Lưới điện DC, PTDF/LODF, pin Li-ion | **Một phần** | `powergrid.py`: PTDF/LODF/DC flow + OPF LP + wind/PV/N-1 LODF + `liion_ocv_v`/`liion_battery_simulate` (OCV+R0+C-rate+cutoff, roundtrip efficiency); **đã có** Thevenin 1-RC `liion_thevenin_simulate` (batch-30, khớp ví dụ §9.6); **chưa** SCUC, thermal/aging, Peukert hiệu chuẩn |
| §10 | Chất lượng không khí (plume Gauss, NO–NO₂–O₃, AQI) | **Một phần** | `airquality.py`: Gaussian plume + sigma PG/Briggs + Leighton + AQI; `chemistry.py` mở rộng batch-18: ODE NO/NO₂/O₃ + VOC pathway + photolysis production + `o3_isopleth` + stiffness guard; **chưa** cơ chế khử/aerosol đầy đủ |
| §11 | Tối ưu hóa: PID, SPSA/Nelder–Mead, MPC, ε-constraint, NSGA-II | **Một phần** | `optimize.py` PID+SPSA+weighted-sum+ε-constraint+pump LP, `mpc.py` brute-force, `nsga2.py` (non-dominated+crowding+SBX); **đã có** Nelder-Mead + MPC receding-horizon (batch-30); **chưa** NSGA-II trên CTM thật, MPC đa tài sản đầy đủ |
| §12 | VVUQ, kiểm chứng/nghiệm số, GEH/RMSE, Monte Carlo, đồng hóa | **Một phần** | `metrics.py` + `montecarlo.py` (GCI, ensemble) + `mms.py` (MMS nhiệt 1-D, order ~2) + `assimilation.py` EnKF + `flood_assimilation` (EnKF feedback `correct_solver` vào `initial_state`); **chưa** UQ có cấu trúc đầy đủ |
| §13 | Bất biến INV-01…20 và cổng chấp nhận | **Một phần** | `invariants.py` + `invariant_extras`: ~14/20 nhóm check có test (gồm INV-03-lite Wardrop gap, INV-08 series, INV-12-lite OD conservation); **chưa** INV-02…05,10,12 đầy đủ (junction flows CTM),14…20 (sector packs) và cổng tự động |
| §14 | Toán Cortex/AI: R-GCN, LinUCB, CMDP/CPO, shield, conformal, OOD | **Một phần** | `bandit.py` LinUCB + `conformal.py` split conformal + `shield.py` (fixpoint MDP hữu hạn + CMDP Lagrangian + verify-backup) + `rgcn.py` forward pass; **chưa** R-GCN train, shield continuous/HJ, OOD đầy đủ |
| §15 | Phục hồi Bruneau, percolation, k-core, SI/SIR, viability | **Một phần** | `resilience.py` + `cascade.py` (k-core, SIR, percolation, viability 1-D lưới) + `viability2d` + `si.py` (Lie-derivative rank diagnostic); SI chỉ rank diagnostic, chưa chứng minh toàn cục |
| §16 | Danh mục thuật toán / bài toán mở | Tham chiếu | – |

**Kết luận toán-lý:** khoảng **22/26 mục mô hình** của đặc tả đã có triển khai ở mức prototype hoặc rút gọn (thêm so với trước: IDM/MOBIL §3.7, demand §3.8, metro §6, Streeter–Phelps §7.8, cascade/percolation/SIR/viability §8.4–8.6 (gồm R_c §8.5)+§15, DC grid §9 + pin Li-ion, plume+AQI+Leighton §10 + chemistry ODE/isopleth, MPC+đa mục tiêu rời rạc+NSGA-II+MMS §11–12, EnKF + flood_assimilation feedback §12, ~14/20 bất biến §13, LinUCB+conformal+shield+RGCN-forward §14). Tất cả đều trên **dữ liệu và tham số synthetic**, chưa hiệu chuẩn. `simulator.py` hiện có flux matching micro↔macro và NODE_FLOWS NM + node controls + FD guard (batch-27/28 đã verify); PTT và topology nhiều approach vẫn còn mở. Batch-27 FD guard và Batch-28 node controls đã verify (332 tests xanh). Tích hợp hiện có: `analysis.py` + `POST /api/v1/analysis` với 52 module; `coupled_demand`, `multirate_coupled`, micro focus-zone, `probe_check`/`hazard_assessment`/`waternet`. Batch-16→18 bổ sung WTR-lite Newton–Raphson và HAZ-lite fragility/depth-damage — **9/9 ngành có module lite** (batch-30/31: VUL/ECO/SUP/EMG/TEL/HLT/STR + WTR/HAZ trước đó; đã expose qua analysis 47 modules) — còn nâng cấp lite→đầy đủ (edge graph, buffer, RNG khóa). §7.5 SWE 2-D đã verify lake-at-rest (độ sâu bảo toàn 1e-3, vận tốc ảo <1e-6 m/s) + wet/dry front không âm (test mới); còn DEM địa lý/Coriolis/nguồn cống-bơm (cần dữ liệu U) và ghép `run_scenario`. Backlog lớn khác: §4.2 ASG epoch đã có (`dynamic_asg_epoch` + `turning_ratios`, cost feedback BPR trong analysis assignment); còn §4.4–4.5 game đầy đủ, MFG cân bằng thật trên mạng, §5 MBP đầy đủ (route choice, turning costs), §9 SCUC/thermal, §10 hóa học khử/aerosol đầy đủ, §11 NSGA-II trên CTM thật, §12 EnKF production-grade, §13: đã thêm INV-16/18/19 checks + `invariant_gate` tự động trong `run_scenario` (11 checks, không phá determinism); còn INV-02…05,10,12 đầy đủ,14…17,20, §14 R-GCN train + shield continuous/HJ, §15 SI chứng minh toàn cục, sector packs: lite xong 9/9, còn cascade liên ngành thật + nâng cấp đầy đủ.

## 5. Backlog triển khai tiếp (theo độ khả thi, cập nhật sau mỗi batch)

Quy ước: mỗi mục ghi rõ trạng thái thật; không đánh dấu xong nếu chưa có code + test.

- [x] Batch-7: pin Li-ion-lite + 4 invariant checks + dev scripts tách backend/frontend (229 tests)
- [x] Batch-8: `simulate_platoon` IDM + expose `metro`/`microscopic` modules (235 tests, 36 modules)
- [x] Batch-9: `micro_macro` so FD CTM-vs-IDM + platoon_check (245 tests, 37 modules)
- [x] Batch-10: `ingest.py` svc-ingest-lite + endpoint internal (261 tests)
- [x] Batch-11: `custom_series` rainfall profile — nối ingest→`run_scenario` (275 tests)
- [x] Batch-12: INV-12-lite — `check_od_flow_conservation` trên assignment output (278 tests)
- [x] Batch-13: module `probe_check` — consumer `link_probe` ingest (so probe speed vs run link speed, MAE/RMSE) → 38 modules (283 tests)
- [x] Batch-14: INV-03-lite — `check_wardrop_gap` trên assignment output (285 tests)
- [x] Batch-15: run output lưu `series[].link_speeds_kmh` (tốc độ TB theo phút theo link) + `probe_check` so sánh thời gian thực probe↔sim (287 tests)
- [x] Batch-16: `waternet.py` — sector pack WTR-lite đầu tiên (Hazen-Williams + Newton-Raphson heads, continuity ~1e-15) → module `waternet` thứ 39 (297 tests)
- [x] Batch-17: `hazard.py` — sector pack HAZ-lite (fragility lognormal + depth-damage piecewise trên flood_lite series) → module `hazard` thứ 40 (306 tests)
- [x] Batch-18: `chemistry.py` mở rộng — sửa O3 photolysis production (+r2), thêm VOC pathway r3, `o3_isopleth` EKMA-style, stiffness guard (316 tests)
- [x] Batch-19: viewer 3-D data-driven — `viewer_map.json` georeferenced synthetic (anchor HN, equirectangular), snapshot thêm `link_cells_counts` (PCU/cell/phút), `Globe3DPage` viết lại: link theo polyline thật, màu theo `link_speeds_kmh[t]`, xe InstancedMesh theo occupancy CTM, cột nước `depths_m`, mưa `rainfall_depth_mm` (318 tests)
- [x] Batch-20: viewer chuyển sang **CesiumJS + nền bản đồ OSM thật** (`CityGlobePage`): entity link/node/ô/lớp mưa map theo lat/lon thật từ viewer_map; xe = polyline động học theo `link_speeds_kmh` + chaining node; cesium@1.147.0, static assets serve `/cesium` (vite plugin tự viết); gỡ three.js; typecheck+build pass
- [x] Batch-21: **port API-hardening từ cây `simulation/` cũ** (workstream song song chưa merge): middleware suite `requestContext` (X-Request-Id + access log, `HCOS_HTTP_LOG=0`), `apiNoStore`, `corsAllowlist`, `requireJsonBody` (415), `createProblemRateLimiter` (problem+json 429) + global limiter 300/min; `ws.ts` hardened (origin check khi upgrade, heartbeat ping/pong, maxPayload 4KB, **run event chỉ tới owner/admin** — fix rò rỉ event giữa user); logout idempotent; `/admin/audit` validate query + serialize actor + count/limit; `csrf.isAllowedOrigin` dùng chung HTTP+WS; **`link_series`**: telemetry per-link theo phút (density/congestion_ratio/congested_length/flow/capacity/speed_factor + closed) từ CTM states vào `baseline`/`alternative` + types FE/BE + validator client (đồng thời sửa validator `series` trước đây từ chối `link_speeds_kmh`/`link_cells_counts` lồng nhau → run thật sẽ 503); `_simulate_ctm` states lưu `cell_outflows` (7 npm tests gồm middleware suite mới pass, 318 python pass). **Cũng bảo tồn `microbridge.py`**: `advance_micro_bridge` + `idm_equilibrium_capacity` (IDM/MOBIL bridge micro↔macro, self-contained từ microscopic.py cũ) — code nguyên trạng, **chưa tích hợp vào run_scenario** (integration ở cây cũ phụ thuộc kiến trúc simulator khác, cần port riêng); smoke test thủ công pass với đơn vị PCU/step
- [x] Fix `seedAdmin.ts`: load `.env` repo-root trước khi đọc `ADMIN_*` — `npm run db:seed-admin` chạy được trên PowerShell/cmd không cần export tay (cả 2 cây `simulation` + `simulation-public-release`)
- [ ] **Batch-22 micro↔macro flux matching**: đường triển khai đã được nối vào `run_scenario` (`micro_link_id`, IDM/MOBIL bridge, CTM sending/receiving + min capacity, telemetry API/viewer, bảo toàn PCU). Chưa chạy test/build/static validation theo yêu cầu hiện tại; cần kiểm chứng trước khi chuyển sang hoàn tất. Phạm vi hiện tại: một link interior (`edge-02`/`edge-03`), xe CAR PCE=1; `micro_macro` vẫn là diagnostic riêng.
- [ ] **Batch-23 SWE 2-D hydrostatic reconstruction**: đã thêm `bed_elevation_m`, điều kiện hồ tĩnh, biên tường phản xạ, bước CFL thích nghi, kiểm soát độ sâu dương, nối tham số qua analysis API, xuất tùy chọn `depths_m` row-major (giới hạn 250.000 giá trị) và nút chuyển payload sang Cesium. Viewer gộp lưới tối đa 50×50, đặt quanh neo synthetic; không phải georeference. Chưa chạy test/static validation; điểm §7/P_math giữ nguyên. Còn cần nghiệm kiểm chứng lake-at-rest, bảo toàn, dam-break/wet-dry, benchmark hội tụ và nạp DEM có địa lý trước khi tích hợp `run_scenario`.
- [ ] **Batch-24 SWE nguồn mưa/thấm + Manning**: đã thêm mưa và thấm scalar theo mm/h (thấm chặn bởi lượng nước sẵn có), ma sát Manning bán ẩn, CFL dự báo bảo thủ cho nguồn mưa và chẩn đoán sai số khối lượng hiệu chỉnh theo nguồn vào/ra. Chưa chạy test/static validation; giữ điểm §7/P_math. Cần kiểm tra ca khô, source-only water budget, suy giảm động lượng do ma sát, lake-at-rest, wet-dry và xác minh schedule Batch-26 trước khi dùng trong `run_scenario`.
- [ ] **Batch-25 SWE trường nguồn row-major**: API nhận mưa/thấm static scalar hoặc trường row-major từng ô; CFL dùng cực đại mưa để giới hạn bước an toàn, cân bằng thể tích cộng/trừ theo từng ô. Chưa chạy test/static validation; giữ điểm §7/P_math. Cần đối chiếu trường nguồn không đồng nhất; forcing theo thời gian được nối tiếp ở Batch-26 nhưng cũng chưa kiểm chứng.
- [ ] **Batch-26 SWE forcing thời gian**: API nhận `rainfall_schedule`/`infiltration_schedule` piecewise-constant (mỗi sự kiện scalar hoặc row-major, bắt đầu tại 0 s, tối đa 512 sự kiện); solver chặn Δt tại breakpoint và báo min/max nguồn + số sự kiện. Trang Analysis có ví dụ. Chưa chạy kiểm thử hay benchmark theo chỉ thị hiện tại; không tăng điểm §7/P_math. Cần kiểm chứng nghiệm source-only, đổi mưa/thấm đúng mốc, bảo toàn thể tích, lake-at-rest và tương tác với CFL/Manning trước khi dùng cho kịch bản.
- [ ] **Batch-27 §3.5 guard FD động**: kiểm hệ số IMP trong [0,1], bắt buộc `phi_q <= phi_v`, dùng `v_min=0.5 m/s`, và giới hạn phòng thủ `rho_c' <= 0.8 rho_j` bằng cách giảm `q_max'`; kết quả ghi số ô-bước clamp và warning `E-SIM-012`. Chưa chạy test/static validation; giữ điểm §3/P_math. Cần nghiệm tính tay và ca biên của `phi_v -> 0`, clamp, CFL, density và telemetry trước khi đóng U.
- [ ] **Batch-28 §3.4.2 điều khiển nút**: API và run_scenario nhận node_controls cho stop, signal/average, signal/explicit; explicit tính overlap khoảng xanh theo từng bước 5 s. Hạn chế: ba junction một approach của demo, từ chối nút tại biên micro bridge. Chưa chạy kiểm chứng; giữ điểm §3/P_math. Cần kiểm tay C=90 s, g=27 s, overlap 2/5 s; ca red/green/offset; bảo toàn khối lượng và API Python/Express parity.
- [ ] **Invariants còn thiếu** (~6 nhóm theo §13 đặc tả): ~14/20 nhóm đã có check; còn INV-02…05 (junction flows CTM), INV-10, INV-12 đầy đủ, INV-14…20 (sector packs) và cổng tự động.
- [ ] **Sector pack tiếp theo**: WTR-lite (`waternet.py`) + HAZ-lite (`hazard.py` fragility/depth-damage trên flood_lite) đã có; còn STR (black-swan generator, §10 doc 20) + mở rộng WTR/HAZ + cascade liên ngành thật giữa sector packs (đã có sectorpack.py RSM-lite); batch-30 thêm 6 module lite VUL/ECO/SUP/EMG/TEL/HLT → 8/9 ngành có code.
- [ ] **Ingest → consumer (một phần)**: `precipitation_series` chạy được qua `rainfall_profile=custom_series` + `rainfall_ingest_id`; `link_probe` có consumer `probe_check` (analysis module, đối chiếu mức link-mean); `generic_table` chưa có consumer; chưa có UI chọn ingest cho analysis params.
- [ ] **Metro nối vào DEM/`run_scenario`** (§6 — event-driven sim + INV-11 + KPI-14 + MILP đã có batch-29), **kiểm chứng SWE 2-D + wet/dry/DEM và ghép vào mô hình ngập** (§7.5), **SCUC** (§9), **hóa học mở rộng** (aerosol/removal/cơ chế khử — ODE+VOC+isopleth đã có batch-18) (§10), **NSGA-II trên Pareto CTM thật** (§11), **EnKF production-grade** (§12 — feedback `correct_solver` đã có từ batch-5), **R-GCN train** + **shield continuous/HJ** (§14).
- [ ] **Dữ liệu thật**: mọi nguồn vẫn `U / VERIFY-BEFORE-USE` trong `source_inventory.json` — cần người duyệt chọn nguồn + license trước khi tải (P0-DAT/P1-ING).
- [ ] **Hạ tầng đặc tả** (không khả thi local-only hiện tại): Docker/Compose, NestJS/MySQL/Redis, TLS, CI/CD, deploy — xem §3.1.
- [ ] **Giấy tờ**: placeholder báo cáo (tên/MSSV/ngày/ảnh màn hình), `docs/ai-log.md`, cổng xin phép AI của giảng viên.

Quyết định phạm vi vẫn mở: prototype DEC-003 (hiện tại) hay lộ trình P0–P13 (`PLAN.md`).

## 6. Tiến độ định lượng (rubric nội bộ, nhãn U)

Ước lượng % hoàn thành **đặc tả City OS đầy đủ** theo rubric 6 chiều có trọng số (tổng 100). Mỗi điểm thành phần là đánh giá định tính có cấu trúc trên artifact đếm được — **không phải nghiệm thu chính thức**, mọi ngưỡng/điểm đều nhãn U cho tới khi có G0–G5.

| # | Chiều | Trọng số | Điểm | Cơ sở đếm được |
|---|---|---:|---:|---|
| A | Toán–lý engine (spec §2–§15) | 30% | 56% | ~22/26 mục mô hình có code mức prototype/rút gọn; §10 hóa học nâng 55→65 (batch-18); độ "đúng đặc tả" ~30–35% (nhiều mô hình lite, tham số U); chi tiết §6.1 |
| B | Tích hợp backend↔mô phỏng | 20% | 58% | 4 coupling đã xác minh; ingest→consumer 2/3 kind; viewer 3-D CesiumJS dùng telemetry theo link; batch-22 thêm micro↔macro path và field qua Express/Python/frontend nhưng chưa kiểm chứng nên chưa cộng điểm; sector cascade chưa |
| C | Dữ liệu & provenance | 15% | 25% | ingest-lite + provenance sha256 + contract validation có; **0% dữ liệu thật** (mọi nguồn U) |
| D | Kiểm chứng | 15% | 65% | 388 Python tests + npm test; ~14/20 nhóm bất biến có check; replay hash tất định; golden values; cổng tự động `invariant_gate` đã chạy mỗi run; chưa E2E |
| E | API & full-stack surface | 10% | 70% | REST+WS+RBAC+audit+SPA 12 màn+analysis 52 module đạt mức prototype; chưa OS shell/ops-console của đặc tả |
| F | Vận hành & hạ tầng đặc tả | 10% | 10% | local-only: chưa Docker/Compose, microservices, MySQL+Redis, TLS, CI/CD, deploy |

**Tổng: 0.30·56 + 0.20·58 + 0.15·25 + 0.15·65 + 0.10·70 + 0.10·10 ≈ 50%** đặc tả City OS đầy đủ.

Đối chiếu phạm vi hẹp hơn: so với **quyết định DEC-003** (prototype local full-stack), hoàn thành ~**85–90%** — phần thiếu chủ yếu là E2E browser test, một số module rút gọn còn lại, và giấy tờ.

Công thức: `P = Σ wᵢ·sᵢ / Σ wᵢ` với `w = (30,20,15,15,10,10)`, `s ∈ [0,100]`. Cập nhật rubric này mỗi batch; điểm số là ước lượng nội bộ, không thay thế cổng nghiệm thu G0–G5.

### 6.1. Tách % backend vs % toán–lý (batch-15)

**% so với toán học & vật lý** (spec §2–§15 + §13 bất biến, 14 họ mô hình, trọng số đều; cập nhật batch-16→20):

| Họ mô hình | spec | s (%) | Ghi chú chính |
|---|---|---:|---|
| §2 multirate/time integration | có | 60 | multirate Euler/RK2 + coupling; chưa kiểm soát sai số ngân sách |
| §3 giao thông (CTM + micro + demand) | có | 65 | CTM corridor và IDM/MOBIL đã có; batch-22 thêm focus-zone runtime bridge nhưng chưa kiểm chứng; demand lite; điểm giữ nguyên đến khi xác minh |
| §4 cân bằng UE/MFG | có | 45 | UE/SO tĩnh + gap; chưa MFG cân bằng mạng |
| §5 tín hiệu đường | có | 55 | Webster + max-pressure-lite (spillback/min-green) |
| §6 metro | có | 55 | dwell/batch-queue/Erlang-C + mode-shift logit; batch-29 thêm event-driven sim + INV-11 + KPI-14 + MILP tần suất; chưa nối vào DEM/run_scenario |
| §7 thủy văn/ngập/SWE | có | 55 | SCS-CN + flood-lite + SWE 1-D; SWE 2-D có đáy/lake-at-rest/CFL, Manning bán ẩn, nguồn scalar/trường/schedule nhưng chưa kiểm chứng hoặc hiệu chuẩn; wet-dry/DEM địa lý còn thiếu |
| §8 cascade/percolation/SIR | có | 55 | viability + cascade fixpoint + SIR lite |
| §9 lưới điện | có | 50 | DC-OPF LP + N-1 LODF + pin Li-ion-lite; chưa SCUC |
| §10 hóa học/không khí | có | 65 | chemistry mở rộng batch-18: ODE 3 chất + VOC pathway + O3 photolysis production + `o3_isopleth` EKMA-style + stiffness guard; PSS verify exact; airquality (Briggs/Leighton/AQI) khá đầy đủ |
| §11 tối ưu/MPC/đa mục tiêu | có | 55 | pump LP + NSGA-II surrogate + MPC rời rạc; chưa trên CTM thật |
| §12 UQ/đồng hóa/identifiability | có | 50 | EnKF-lite diagnostic + MC + SI rank diagnostic |
| §13 bất biến INV-01…20 | có | 70 | ~14/20 nhóm check có test; cổng tự động chưa có |
| §14 điều khiển an toàn/AI | có | 50 | shield MDP hữu hạn + conformal + bandit + R-GCN forward-only |
| §15 resilience metrics | có | 55 | cascade metrics + viability 2-D + SI |

`P_math = (60+65+45+55+50+55+55+50+65+55+50+70+50+55)/14 ≈ 56%` — độ phủ code ~100% họ mô hình ở mức prototype, độ "đúng đặc tả" ~30–35%. Cập nhật batch-16→18: sector packs (doc 20) đã có 2 module thật — `waternet.py` WTR-lite (Hazen-Williams Newton–Raphson) + `hazard.py` HAZ-lite (fragility/depth-damage trên flood_lite); batch-30 thêm 6 sector packs lite (VUL/ECO/SUP/EMG/TEL/HLT) → 8/9 ngành có module → toán–lý tổng (gồm sector packs) ước **~60%**; batch-18 nâng §10 hóa học 55→65 (VOC pathway + O3 photolysis + isopleth + stiffness guard) → **~58%**. Batch-19/20 là viewer (không đổi toán). Batch-22 thêm code path micro↔macro nhưng chưa chạy xác minh nên chưa thay điểm §3/P_math. §12 EnKF đã có feedback `correct_solver` vào flood solver (batch-5) — giữ 50 vì vẫn diagnostic-level trên 3 ô, chưa production data assimilation.

**% so với backend** (spec backend: svc-api/svc-ingest/svc-sim/svc-cortex + MySQL + Mongo + Redis bus + Docker/TLS, rubric 7 nhóm):

| Nhóm backend | w | s (%) |
|---|---:|---:|
| API surface + auth/RBAC + audit + WS | 20 | 80 — Express 8 nhóm route, session auth, WS hub, rate-limit đủ mức prototype |
| Persistence & stores | 15 | 80 — Mongo scenarios/runs/users/sessions + TTL; chưa MySQL `hcos_core`, chưa backup/PITR |
| Simulation orchestration | 20 | 80 — run/replay/compare/analysis deterministic + WS events |
| Ingest pipeline | 20 | 55 — ingest-lite 3 kind + provenance + 2 consumer; chưa svc-ingest riêng, license-check, UI chọn ingest |
| Contracts & validation | 15 | 80 — whitelist hai phía Python↔Node parity, problem+json |
| Dev/ops tooling | 5 | 60 — dev-backend/dev-web scripts, OPERATIONS; chưa CI/Docker |
| Kiến trúc đặc tả (microservices/bus/TLS) | 5 | 10 — chưa có, chỉ prototype đơn khối |

`P_backend = .20·80 + .15·80 + .20·80 + .20·55 + .15·80 + .05·60 + .05·10 ≈ 68%` so với **phạm vi backend của prototype**; so với **backend đặc tả City OS đầy đủ** chỉ ~**30%** (thiếu toàn bộ microservices/MySQL/Redis/OpenAPI/TLS).
