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
| `metrics.py` — GEH, RMSE, MAE, MAPE, bias, Nash-Sutcliffe, sensitivity OAT (§12) | Đã có, có test |
| `assignment.py` — BPR, AON, MSA/User-equilibrium, system optimum, Wardrop gap (§4) | Đã có, có test; đường đi liệt kê sẵn, mạng nhỏ |
| `signals.py` — Webster green split + uniform delay (§5.2, rút gọn) | Đã có, có test; chưa có max-pressure/actuated |
| `flood2d.py` — khuếch tán 2-D đơn giản hóa (§7.5 rút gọn, không momentum) | Đã có, có test |
| `optimize.py` — PID velocity form + SPSA calibration (§11) | Đã có, có test |
| `resilience.py` — Bruneau triangle R + 4 chiều (§15.2) | Đã có, có test |
| `microscopic.py` — IDM car-following + MOBIL lane change (§3.7) | Đã có, có test; khớp ví dụ đặc tả; chưa nối vào simulator |
| `demand.py` — gravity model + Furness IPF ràng buộc kép (§3.8) | Đã có, có test; khớp ví dụ 13 vòng; hệ số kịch bản cơ bản |
| `games.py` — PoA bound Roughgarden–Tardos, Pigou/Braess kinh điển (§4.4) | Đã có, có test |
| `metro.py` — dwell, batch queue, Erlang-C, logit mode choice, cascade tuyến (§6) | Đã có, có test; khớp ví dụ đặc tả; chưa nối vào simulator |
| `waterquality.py` — Streeter–Phelps DO sag (§7.8) | Đã có, có test |
| `cascade.py` — Motter–Lai cascade, k-core, percolation ER, SIR, viability 1-D lưới (§8.4–8.6, §15) | Đã có, có test; rút gọn |
| `powergrid.py` — DC PTDF/LODF, DC power flow lưới nhỏ (§9) | Đã có, có test; synthetic, chưa pin Li-ion/multiphysics |
| `airquality.py` — Gaussian plume + Briggs/Pasquill-Gifford sigma + AQI (§10) | Đã có, có test; rút gọn (chưa NO–NO₂–O₃ hóa học) |
| `mpc.py` — MPC brute-force 1 tài sản (§11.4) | Đã có, có test; rất rút gọn |
| `optimize.py` (+) — weighted-sum + epsilon-constraint rời rạc (§11) | Đã có, có test; chưa NSGA-II |
| `montecarlo.py` — GCI/Richardson + ensemble MC (§12) | Đã có, có test; chưa MMS/đồng hóa dữ liệu |
| `invariants.py` — INV-09/INV-11/INV-01-lite/INV-04,13 checks (§13) | Đã có, có test; mới 4/20 bất biến |
| `bandit.py` — LinUCB contextual bandit (§14.3) | Đã có, có test; baseline, chưa R-GCN/CMDP/CPO/shield/OOD |
| `conformal.py` — split conformal prediction (§14.8) | Đã có, có test |
| `signals.py` (+) — green-wave offsets closed-form (§5.6 rút gọn) | Đã có, có test; chưa MAXBAND MILP/actuated/max-pressure |
| `analysis.py` — endpoint phân tích: chạy scenario + 33 module | Đã nối: `POST /internal/v1/analysis` (Python), `POST /api/v1/analysis` (Express + standalone Python), trang SPA `/analysis`, có test + smoke test HTTP |
| Batch-5 deep integrations: `multirate_coupling.py` (§2 — flood-lite 1 phút ↔ CTM 12×5s warm-start interleaved, mass-balance ~0), `shallowwater2d.py` (§7.5 SWE 2-D Rusanov split, fixed Godunov in-place bug), `identifiability.py` (§15 sensitivity diagnostics), `flood_assimilation` (§12 EnKF trên 3 ô lưu lượng lũ, `correct_solver=true` feedback posterior volumes vào `initial_state`), `shield.shield_with_backup`+`cmdp_value_iteration` (§14), `signals.max_pressure_schedule` (§5 spillback+min-green), `equilibrium`+sampled Shapley/corridor MFG (§4.5), `invariants.check_run_extras`+3 check (§13), `hydrology.initial_state`/`final_state` + `simulator.initial_origin_queue` (continuation APIs), `traffic_to_hydrology` reverse coupling (vehicles→extra runoff depth, hệ số U) | Đã có, 15 test mới; phân lớn vẫn rút gọn/U — chi tiết giới hạn bên dưới |
| Viewer 3-D `/globe3d` nâng cấp: form kịch bản đầy đủ (seed/duration/demand/reduction/mưa/CN/profile/IDF/link đóng/couple/pumps) → tạo scenario+run trực tiếp; overlay link theo phút (blend congestion_ratio + proxy tốc độ), nước theo max_depth_m, 3 khối ô lưu vực theo depths_m, xe theo series; sparkline SVG 3 chuỗi; toggle layer + tốc độ phát | Đã có; vẫn minh họa trên terrain trang trí |
| Batch-6 modules (§9/§10/§11/§13/§14/§15/SPF): `powergrid` + wind/PV/N-1 LODF screening/DC-OPF LP (scipy HiGHS); `airquality` + urban Briggs σ, Gauss/line-source ground conc, Leighton NO–NO₂–O₃, AQI VN + NowCast (đều khớp giá trị vàng đặc tả); `optimize.pump_ahead_lp` + `naive_threshold_pump` (§11.4 LP chính xác, khớp ví dụ 31700/11600); `shield.maximal_invariant_set` (fixpoint greatest controlled-invariant trên MDP hữu hạn); `si.py` (Lie-derivative rank diagnostic qua sympy — chẩn đoán, không chứng minh SI); `rgcn.py` (R-GCN-lite forward pass numpy); `sectorpack.py` (SPF-lite: φ service level, RSM cascade fixpoint, degrade ladder); `invariants` + `check_flood_volume_balance` (INV-08) + `check_link_factors` (INV-07-lite) | Đã có, 22 test mới khớp golden values; 6 module expose qua analysis (`airquality`, `pump_lp`, `si`, `rgcn`, `sectorpack`, `invariant_extras`) + power_dispatch mở rộng |
| Batch-4 modules: `multirate.py` (§2 multirate Euler/RK2), `equilibrium.py` (§4.5 Shapley + Bayesian 2×2 + LQ-MFG), `signals.max_pressure_step` (§5 MBP-lite), `shallowwater.py` (§7.5 Saint-Venant 1-D Rusanov), `powergrid.economic_dispatch`/`battery_arbitrage` (§9-lite), `chemistry.py` (§10 PSS NO/NO₂/O₃), `assimilation.py` (§12 EnKF), `invariants.check_run_extras` (§13 thêm 5 check), `cascade.viability_2d_kernel` (§15), `shield.py` (§14 shield-clamp + OOD) | Đã có, có test (21 test mới); 9 module expose qua analysis endpoint, tất cả rút gọn/U |
| `coupled_demand` — metro→đường logit shift cộng vào demand rồi rerun `run_scenario` đầy đủ (§6.5 rút gọn, nhãn U) | Đã nối: analysis module 13, có test; coupling đầu tiên ảnh hưởng trạng thái CTM thật |
| `nsga2.py` — NSGA-II đơn giản hóa (non-dominated sort + crowding + SBX) (§11) | Đã có, có test; chạy trên surrogate trong analysis, chưa Pareto frontier thật trên CTM |
| `mms.py` — Method of Manufactured Solutions cho phương trình nhiệt 1-D (§12) | Đã có, có test; order hội tụ ~2 |
| `games.py` (+) — Stackelberg bilevel liệt kê (§4.5.2 rút gọn) | Đã có, có test; nối vào analysis module `stackelberg` |
| `cascade.py` (+) — SIR mean-field ODE time series (§15) | Đã có, có test; nối vào analysis module `sir` |
| `invariants.py` (+) — thêm check tốc độ/mật độ/CFL/bảo toàn cầu (§13) | Đã có, có test; tổng ~8/20 nhóm check |

### 2.4. Kiểm thử hiện có

- `npm run build`: pass (API + SPA). `npm test`: 1 integration suite pass trên MongoDB (DB `*_test` ngẫu nhiên).
- Python: **189 tests pass** (`backend/python/tests/`).
- WebSocket `/ws`: đã kiểm chứng end-to-end (đăng ký → cookie → connect → nhận `simulation.run.started/completed`). Redis ở chế độ `disabled` khi không có `REDIS_URL`; `/health` báo `redis:"disabled"|"ok"|"error"`.

## 3. Chưa làm / không làm (theo đặc tả)

### 3.1. Hạ tầng và vận hành

- Chưa: TLS/reverse proxy, deploy Internet, migration/backup policy, email verification/password reset, Docker Compose, CI pipeline.
- Redis: **đã có tích hợp tùy chọn** (`REDIS_URL`) cho pub/sub sự kiện WebSocket giữa nhiều instance; phiên đăng nhập vẫn ở MongoDB. Chưa dùng Redis cho session store/cache chính.
- WebSocket `/ws`: **đã có** — broadcast vòng đời run (started/completed/failed) cho client đã xác thực bằng session cookie.
- Chưa: các service City OS đích (`svc-api` NestJS, `svc-ingest`, `svc-sim`, `svc-cortex`), MySQL `hcos_core`/`hcos_ingest`, event bus Redis Streams đầy đủ, OS shell Next.js.

### 3.2. Dữ liệu

- Toàn bộ mạng đường, lưu vực, mưa là **synthetic**; `data/source_inventory.json` ghi các nguồn thật (OSM, thời tiết, DEM, dân số, mưa thiết kế, quan trắc) ở trạng thái `U / VERIFY-BEFORE-USE` — chưa tải dữ liệu thật.
- Viewer 3-D (`/globe3d`, three.js): terrain STL qua `GET /api/v1/assets/hanoi-terrain.stl`, overlay hành lang link (màu theo congestion), mặt nước theo độ sâu ngập và xe chạy theo tốc độ — tất cả **minh họa trên địa hình trang trí, chưa georeference** với mạng synthetic; STL vẫn không commit vì bản quyền phân phối, fallback khối khi thiếu file.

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
| §3.7 | Vi mô IDM + MOBIL | **Đã (rút gọn)** | `microscopic.py`: IDM đầy đủ + MOBIL incentive/safety, khớp ví dụ đặc tả; **chưa** nối focus-zone/macro↔micro flux matching vào simulator |
| §3.8 | Mô hình nhu cầu đi lại | **Đã (một phần)** | `demand.py`: gravity + Furness IPF khớp ví dụ; demand đơn giản cũ vẫn trong simulator |
| §3.9 | Đại lượng dẫn xuất (vận tốc, lưu lượng) | **Đã (một phần)** | Tốc độ trung bình theo cell/link, flow |
| §4 | Wardrop, BPR, UE vs SO, Price of Anarchy, bộ trò chơi | **Một phần** | `assignment.py` + `games.py`: BPR/AON/MSA/UE/SO/gap/PoA bound/Pigou/Braess; **chưa** PoA động, Stackelberg/Bayesian/MFG/Shapley, phân bổ gần-động |
| §5 | Tín hiệu: Webster, max-pressure, sóng xanh | **Một phần** | `signals.py`: Webster + uniform delay + green-wave closed-form; **chưa** max-pressure, thích nghi, MAXBAND MILP |
| §6 | Metro: dwell, M/M/c, logit chuyển phương thức, MILP | **Đã (rút gọn)** | `metro.py`: dwell, batch queue, Erlang-C, logit, cascade, capacity; **chưa** event-driven sim, MILP tần suất, nối vào DEM |
| §7.2 | Cưỡng bức mưa | **Đã (một phần)** | IDF alternating-block; chưa có các dạng mưa khác của MOD-WX |
| §7.3 | SCS-CN mưa → dòng chảy | **Đã** | `hydrology.py`, có mixed CN |
| §7.4 | Flood-lite kho chứa–tràn–chuyển động học | **Đã** | `run_flood_lite`, cân bằng khối lượng, CFL |
| §7.5 | Ngập khuếch tán 2D, thích nghi Δt | **Một phần** | `flood2d.py`: diffusion tuyến tính FTCS + kiểm ổn định; **chưa** shallow-water đầy đủ, thích nghi Δt |
| §7.6 | Manning thoát nước + trạm bơm | **Đã** | `full_pipe_manning_flow`, `pump_power_w`, hysteresis |
| §7.7 | Ánh xạ ô thủy văn → cạnh mạng | **Đã (synthetic)** | `impact.py` trọng số tổng hợp |
| §7.8 | Streeter–Phelps chất lượng nước | **Đã (rút gọn)** | `waterquality.py`: DO deficit + critical time + profile; chưa nhiệt độ/reaeration nâng cao |
| §8.2–8.3 | Đường cong độ sâu → hệ số, hysteresis | **Đã** | `impact.py`; **unverified placeholder** |
| §8.4–8.6 | Cascade Motter–Lai, chỉ số Rc, hazard→impact | **Một phần** | `cascade.py`: Motter–Lai + k-core + percolation + SIR; **chưa** chỉ số Rc chuẩn, hazard→impact đầy đủ |
| §9 | Lưới điện DC, PTDF/LODF, pin Li-ion | **Một phần** | `powergrid.py`: PTDF/LODF/DC flow lưới nhỏ có test; **chưa** pin, OPF, security analysis |
| §10 | Chất lượng không khí (plume Gauss, NO–NO₂–O₃, AQI) | **Một phần** | `airquality.py`: Gaussian plume + sigma PG/Briggs + AQI PM2.5/PM10; **chưa** hóa học NO–NO₂–O₃ |
| §11 | Tối ưu hóa: PID, SPSA/Nelder–Mead, MPC, ε-constraint, NSGA-II | **Một phần** | `optimize.py` PID+SPSA+weighted-sum+ε-constraint, `mpc.py` brute-force; **chưa** Nelder–Mead, NSGA-II, MPC đa tài sản |
| §12 | VVUQ, kiểm chứng/nghiệm số, GEH/RMSE, Monte Carlo, đồng hóa | **Một phần** | `metrics.py` + `montecarlo.py` (GCI, ensemble); **chưa** MMS đầy đủ, đồng hóa dữ liệu, UQ có cấu trúc |
| §13 | Bất biến INV-01…20 và cổng chấp nhận | **Một phần** | `invariants.py`: 4 nhóm check có test; **chưa** INV-02…08,10,12,14…20 và cổng tự động |
| §14 | Toán Cortex/AI: R-GCN, LinUCB, CMDP/CPO, shield, conformal, OOD | **Một phần** | `bandit.py` LinUCB + `conformal.py` split conformal có test; **chưa** R-GCN/CMDP/CPO/shield/OOD (P7) |
| §15 | Phục hồi Bruneau, percolation, k-core, SI/SIR, viability | **Một phần** | `resilience.py` + `cascade.py` (k-core, SIR, percolation, viability 1-D lưới); **chưa** SI, viability nhiều chiều |
| §16 | Danh mục thuật toán / bài toán mở | Tham chiếu | – |

**Kết luận toán-lý:** khoảng **22/26 mục mô hình** của đặc tả đã có triển khai ở mức prototype hoặc rút gọn (thêm so với trước: IDM/MOBIL §3.7, demand §3.8, metro §6, Streeter–Phelps §7.8, cascade/percolation/SIR/viability §8.4–8.6+§15, DC grid §9, plume+AQI §10, MPC+đa mục tiêu rời rạc §11, GCI/Monte Carlo §12, 4/20 bất biến §13, LinUCB+conformal §14). Tất cả đều trên **dữ liệu và tham số synthetic**, chưa hiệu chuẩn. Tích hợp: `analysis.py` + `POST /api/v1/analysis` cho phép chạy **27 module** trên một scenario; `coupled_demand` (metro→đường→rerun CTM) và `multirate_coupled` (flood-lite↔CTM interleaved 2-rate thật + reverse coupling traffic→runoff tùy chọn, warm restart qua continuation APIs) là các coupling ảnh hưởng run thật. Batch-5 đã làm sâu: §2 multirate vào CTM thật, §4.5 Shapley sampling + corridor MFG, §5 max-pressure có spillback+min-green, §7.5 SWE 2-D, §12 EnKF trên state lũ (diagnostic, chưa feedback vào solver), §13 +8 invariant checks tổng, §14 shield verify-backup + CMDP Lagrangian, §15 identifiability sensitivity + viability 2-D. Vẫn còn thiếu/lớn: §4 MFG cân bằng thật trên mạng, §5 MBP đầy đủ (route choice, turning costs), §7.5 SWE 2-D topography/wet-dry, §9 OPF/SCUC, §10 hóa học đầy đủ, §11 NSGA-II/MPC trên CTM, §12 EnKF feedback vào flood solver, §13 ~8 bất biến còn lại (đã thêm INV-08/07-lite trên run), §14 R-GCN chỉ forward pass chưa train + shield synthesis mới ở mức fixpoint MDP hữu hạn (chưa continuous/HJ), §15 SI chỉ rank diagnostic (không chứng minh toàn cục), sector packs mới có **khung SPF-lite** (φ/cascade/degrade), chưa có module ngành HAZ/VUL/WTR/TEL/EMG/HLT/ECO/SUP/STR.

## 5. Việc tiếp theo hợp lý

1. Chốt phạm vi: tiếp tục prototype theo DEC-003 hay quay lại lộ trình P0–P13 của `PLAN.md`.
2. Nếu giữ prototype: hiệu chuẩn/ghi nhãn tham số U, bổ sung kiểm thử bất biến tối thiểu (bảo toàn khối lượng CTM/Flood-lite đã có một phần), viewer bản đồ.
3. Nếu đi theo đặc tả: bắt đầu P0 (SPEC_LOCK, đo máy tham chiếu, CI khung) rồi P1/G0.
