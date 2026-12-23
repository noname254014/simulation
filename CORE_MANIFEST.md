# CORE_MANIFEST.md — Danh mục lõi mô phỏng (Hanoi City OS)

> Sinh ngày 2026-12-17 từ cây `simulation-core/`: **87 module, 29855 dòng, 71 file test, 1760 test (1760 passed)**. Tiến trình chi tiết, bảng lỗi B1–B75 và quyết định mở: `PROGRESS.md`.

## 1. Chạy lại

```bash
pip install numpy scipy sympy mpmath pytest
cd simulation-core
PYTHONDONTWRITEBYTECODE=1 python -m pytest tests -q -p no:cacheprovider   # trong repo đầy đủ: 1760 passed (~48 s)
# giải nén riêng zip này: 1754 passed + 6 skipped (6 test cần 02_MATH_AND_PHYSICS.md, MATH_AND_PHYSICS.md,
# mã Express, Globe3DPage.tsx/simulatorClient.ts, viewer contract.ts của repo; vắng mặt thì tự skip, không phải lỗi)
python -m pyflakes <file>                                                   # các file mới/sửa: sạch
```

## 2. Quy ước

| Ký hiệu | Nghĩa |
|---|---|
| Vai trò **chính** | cài đặt đúng đặc tả DOC-02, có test tái hiện ví dụ (C) |
| Vai trò **legacy** | có từ trước, đã kiểm toán; hàm cũ giữ nguyên vì `analysis.py` gọi, sửa lỗi bằng hàm bổ sung (additive) hoặc vá fail-open không đổi đầu ra hợp lệ |
| Vai trò **hạ tầng** | ngoài phạm vi toán–lý (xác thực, DB, HTTP…); không có test trong bộ này |
| Nhãn **C** | ví dụ có số trong DOC-02 đã được tái hiện bằng code và pytest (rtol ≤ 1e-6 khi có dạng đóng) |
| Nhãn **T** | cài đặt lý thuyết/oracle, chưa có dữ liệu thực |
| Nhãn **U** | tham số hoặc lựa chọn thiết kế chưa hiệu chuẩn (nằm ở PROGRESS 7.2) |
| ∈ `CODE_SHA256` | file được băm vào `run_id`; **không sửa** (xem 4) |

## 3. Module ↔ mục DOC-02 ↔ test

| Module | DOC-02 | Vai trò | Nhãn | Dòng | Test (file → số test) | Ghi chú | Lỗi liên quan (B-id) |
|---|---|---|---|---|---|---|---|
| `ai_hooks.py` | §14.12 | chính | U | 170 | `ai_hooks`·10 | móc AI/ADR-040: registry tham chiếu, điều kiện kích hoạt | — |
| `airquality.py` | §10 | chính | C | 419 | `airquality`·50 | Gaussian plume/Briggs, Pasquill, AQI VN/US, NowCast | B11, B12 |
| `analysis.py` ∈ | — | hạ tầng | — | 1290 | `analysis`·42 | bộ điều hợp 35 phân tích (whitelist Python ≡ Express); ∈ CODE_SHA256 | — |
| `asg_epoch.py` | §4.2 | chính | C/U | 322 | `asg_epoch`·14 | ASG gần-động: Dijkstra tất định, θ=max(1/n,θ_min), dirty 10 %, gap, β từ shares | B63, B69, B73 |
| `assignment.py` | §4.1–4.3 | legacy đã kiểm toán | T | 177 | `traffic_equilibrium`·43 | MSA cũ; giữ nguyên (analysis gọi); dùng `traffic_equilibrium` làm oracle | — |
| `assimilation.py` | §12.6, §14.9.3 | chính | C | 398 | `assimilation`·31 | hợp nhất nghịch đảo phương sai, Kalman vô hướng, NIS, EnKF | B24 |
| `auth.py` ∈ | — | hạ tầng | — | 216 | — | xác thực (hạ tầng, ∈ CODE_SHA256; không có test trong bộ này) | — |
| `bandit.py` | §14.3 | chính | T | 308 | `ai_hooks`·10; `bandit`·13; `cortex`·18; `explain`·13 | bandit ngữ cảnh/chiết khấu | — |
| `calibration.py` | §12.6 CALIBRATE | chính | U | 221 | `calibration`·13 | profile-likelihood, đóng băng tham số không định danh | — |
| `cascade.py` | §8.4–8.6 | legacy đã kiểm toán | C | 300 | `cascade_network`·15 | cascade tải/ngưỡng; B31–B34 đã sửa | B31, B32, B33, B34 |
| `causal.py` | §12.7 | chính | C | 171 | `causal`·17 | COMPARE/CRN, hiệu ứng can thiệp | — |
| `centrality.py` | §15.4 | chính | C | 360 | `cascade_network`·15; `centrality`·41; `percolation`·41 | độ trung tâm, tải Motter–Lai | — |
| `chemistry.py` | §10 | chính | C | 120 | `airquality`·50 | Leighton/quang hoá | B13 |
| `city_cli.py` | — | hạ tầng | — | 152 | `city_cli`·5 | CLI fetch/build/run/all/list; sinh replay cho viewer 3-D | — |
| `city_flood.py` | §7.5/§7.9 | chính | U | 185 | `city_flood`·8 | trường ngập PROXY (SCS-CN, khuếch tán, tràn bờ), tác động theo link | B74 |
| `city_scenarios.py` | §8, §14 | chính | U | 159 | `city_cli`·5; `city_sim`·15 | sự kiện kịch bản (strict) + 8 kịch bản mẫu | — |
| `city_sim.py` | §4.2+§3+§6+§7 | chính | U | 545 | `city_cli`·5; `city_sim`·15 | vòng kín thành phố: ASG ↔ CTM mạng, ngập, metro, người đi bộ, replay | B75 |
| `cmdp.py` | §14.4 | chính | T | 253 | `cmdp`·12 | CMDP/Lagrange | — |
| `conformal.py` | §14.8–14.9 | chính | C | 678 | `conformal`·50 | conformal, ACI, CUSUM, Siegmund ARL | B25, B28 |
| `contracts.py` ∈ | — | hạ tầng | — | 423 | — | hợp đồng dữ liệu (hạ tầng, ∈ CODE_SHA256; không có test trong bộ này) | — |
| `cooperative_mfg.py` | §4.5.4–4.5.5 | chính | C/T | 238 | `cooperative_mfg`·37; `equilibrium_legacy`·20 | Shapley chính xác n ≤ 10 + mẫu + lõi; MFG 1-D HJB–FP | — |
| `coordination.py` | §14.11 | chính | U | 252 | `coordination`·14 | luật chia thiếu hụt, trò chơi đầu tư | — |
| `cortex.py` | §14.1–14.2, §14.7 | chính | T | 357 | `ai_hooks`·10; `cortex`·18 | GNC (giả thuyết ADR-022) | — |
| `coupling.py` | §2 | chính | C | 463 | `coupling`·42 | Lie/Strang, SYNC_STEP, thang rollback, cadence | — |
| `database.py` ∈ | — | hạ tầng | — | 424 | — | SQLite (hạ tầng, ∈ CODE_SHA256; không có test trong bộ này) | — |
| `demand.py` | §3.8, §6 | legacy đã kiểm toán | C | 123 | `metro_demand`·19 | IPF/phân bố nhu cầu | — |
| `docgate.py` | §17 | chính | T | 187 | `docgate`·13; `tst_registry`·5 | cổng tài liệu: idlint, mdcheck, CLOSE_U | — |
| `equilibrium.py` | §4.5 | legacy đã kiểm toán | U | 276 | `equilibrium_legacy`·20 | Shapley n ≤ 8, BNE 2×2, “MFG” tự chế (B58–B62) — thay bằng cooperative_mfg/game_behavior | B58, B59, B60, B61, B62 |
| `ews.py` | §15.9 | chính | T | 264 | `ews`·20 | cảnh báo sớm (cố vấn) | — |
| `explain.py` | §14.12 | chính | U | 243 | `explain`·13 | bản ghi giải thích ADR-040 | — |
| `flood2d.py` | §7.5 | legacy đã kiểm toán | C | 317 | `flood2d`·31 | khuếch tán 2-D cũ + `simulate_diffusion_budgeted` (B44) | B44 |
| `game_behavior.py` | §4.5.1–4.5.3, 4.5.6 | chính | C/U | 289 | `game_behavior`·42 | replicator, Stackelberg sàng, SI, hai lớp, gà/QRE | — |
| `games.py` | §4.4 | legacy đã kiểm toán | C | 113 | `traffic_equilibrium`·43 | Pigou/Braess (B14 đã sửa) | B14 |
| `hanoi_osm.py` | §3 (thành phố) | chính | U | 650 | `city_cli`·5; `city_flood`·8; `city_sim`·15; `hanoi_osm`·25 | Overpass JSON → đồ thị đường, đèn, toà nhà, nước, metro; chiếu mét | B71 |
| `hazard_impact.py` | §8.6 | chính | C/U | 86 | `hazard_impact`·5 | nguy cơ → hệ số: closed = scn ∨ ¬passable, đèn tắt, T_ups, bơm trễ một bước | B67 |
| `hydrology.py` ∈ | §7 | legacy đã kiểm toán | C | 718 | `city_flood`·8; `hydrology`·24; `spec_hydrology`·25; `urban_flood2d`·29; `viz_contract`·42 | SCS-CN, IDF, Manning, Flood-lite; ∈ CODE_SHA256 | — |
| `identifiability.py` | §11.3 (phụ) | legacy đã kiểm toán | U | 175 | `identifiability`·18 | độ nhạy cục bộ + `identifiability_svd` (B55) | B55 |
| `impact.py` ∈ | §8–§9 | legacy đã kiểm toán | U | 306 | `hazard_impact`·5; `powergrid_impact`·45 | hệ số tác động liên kết; ∈ CODE_SHA256 | — |
| `interdependent.py` | §15.7 | chính | C | 240 | `interdependent`·20 | phụ thuộc lẫn nhau, Leontief | — |
| `invariant_gate.py` | §13 | chính | C | 656 | `ai_hooks`·10; `coupling`·42; `interdependent`·20; `invariant_gate`·56; `invariants_legacy`·23; `sectorinv`·26; `sectorpack`·8; `shield`·20 | INV-01…20, cổng ACCEPT/REJECT, degrade, EWMA | — |
| `invariants.py` | §13 (lite) | legacy đã kiểm toán | U | 347 | `invariants_legacy`·23 | thư viện INV-lite cho analysis; vá fail-open B48–B53 | B19, B48, B49, B50, B51, B52, B53 |
| `lwr.py` | §3.2–3.3 | chính | C | 317 | `coupling`·42; `invariant_gate`·56; `lwr_ctm`·36; `traffic_kpis`·20 | Rankine–Hugoniot, Godunov, Riemann, sub-step CTM | — |
| `metrics.py` | §12.3 | chính | C | 349 | `metrics_validation`·24; `microzone`·24 | GEH, wMAPE, NSE/KGE, POD/FAR/CSI | B18 |
| `metro.py` | §3.8, §6 | legacy đã kiểm toán | C | 208 | `metro_demand`·19; `metro_ops`·10; `metro_sim`·8; `tier3`·37 | Erlang-C, hàng đợi lô | B7, B8 |
| `metro_ops.py` | §6.4, §6.6 | chính | C/U | 253 | `metro_ops`·10 | trạng thái tuyến, KPI-14, quá tải sân ga, MILP tần suất (vét cạn + scipy.milp) | B65, B66 |
| `metro_sim.py` | §6.4–6.5 | chính | U | 238 | `metro_sim`·8 | động học tàu, moving-block, dwell, hàng đợi ga, sổ cái khách | B72 |
| `microscopic.py` | §3.7 | chính | C | 289 | `microscopic`·20; `microzone`·24 | IDM, MOBIL | B36, B37 |
| `microzone.py` | §3.7, §3.6 | chính | C | 421 | `microzone`·24 | vùng vi mô ENTRY/EXIT, ranh giới macro–micro | — |
| `middleware.py` ∈ | — | hạ tầng | — | 85 | — | middleware (hạ tầng, ∈ CODE_SHA256; không có test trong bộ này) | — |
| `mms.py` | §12.2.1 | chính | C | 302 | `mms`·20 | quy trình MMS + cổng p_fit | B22 |
| `montecarlo.py` | §12.2.2–12.2.3 | chính | C | 188 | `lwr_ctm`·36; `optimize_uq`·38; `uq`·25 | Richardson/GCI, bẫy không đơn điệu | B16, B39 |
| `mpc.py` | §11.4 | chính | C | 366 | `mpc`·35 | MPC | B21 |
| `multirate.py` | §2 (demo) | legacy đã kiểm toán | U | 199 | `multirate_legacy`·25 | Euler/RK2 đa tốc độ + `queue_to_ctm_conserving` (B56–B57) | B56, B57 |
| `multirate_checked.py` | §2, §7 | chính | C | 139 | `multirate_checked`·13 | wrapper fail-closed của multirate_coupling (B45–B47) | — |
| `multirate_coupling.py` ∈ | §2 | legacy đã kiểm toán | U | 411 | `multirate_checked`·13; `viz_contract`·42 | ghép hai tốc độ giao thông–ngập; ∈ CODE_SHA256 | B45, B46, B47 |
| `network_ctm.py` | §3.3–3.4 | chính | C/U | 519 | `hanoi_osm`·25; `network_ctm`·19 | CTM trên đồ thị tổng quát (nút FIFO, tín hiệu fail-closed, đóng đường, sổ cái); khớp `simulator` trên hành lang | B70 |
| `node_model.py` | §3.4 | chính | C | 293 | `network_ctm`·19; `node_model`·19 | WATERFILL/NODE_FLOWS, trung vị Daganzo, điều khiển, PTT | B63 |
| `nsga2.py` | §11.5 | chính | C | 397 | `nsga2`·27 | NSGA-II chuẩn Deb 2002 | B23 |
| `optimize.py` | §11.2–11.5 | chính | C | 458 | `mpc`·35; `optimize_uq`·38 | PID, Ziegler–Nichols, LP bơm, ε-constraint, HV, SPSA | B15, B17 |
| `percolation.py` | §15.5–15.6, 15.8 | chính | C | 463 | `percolation`·41 | thấm, PERCOLATION_SCAN | — |
| `powergrid.py` | §8–§9 | chính | C | 772 | `powergrid_impact`·45 | DC flow, LODF, đảo, dispatch KKT | B10 |
| `rainfall.py` | §7 | chính | C | 83 | `spec_hydrology`·25 | IDF, khối xen kẽ | — |
| `resilience.py` | §15.2–15.3 | chính | C | 292 | `resilience`·23 | TTR, KPI-25, đường cong phục hồi | B30 |
| `rgcn.py` | §14.1–14.2 | chính | T | 237 | `rgcn`·10 | R-GCN (toán, chưa huấn luyện) | B29 |
| `sectorinv.py` | §13.8 | chính | U | 474 | `sectorinv`·26 | INV-15…20 Sector Pack | — |
| `sectorpack.py` | §13.8 | legacy đã kiểm toán | U | 206 | `sectorpack`·8 | neo Sector Pack (B40–B41) | B40, B41 |
| `server.py` ∈ | — | hạ tầng | — | 750 | — | HTTP server (hạ tầng, ∈ CODE_SHA256; không có test trong bộ này) | — |
| `shallowwater.py` | §7.5 | legacy đã kiểm toán | C | 224 | `shallowwater`·28; `shallowwater2d`·40 | SWE 1-D Rusanov + thủy tĩnh | — |
| `shallowwater2d.py` | §7.5 | legacy đã kiểm toán | C | 360 | `shallowwater2d`·40 | SWE 2-D cũ + `simulate_dam_break_2d_closed` (B43) | B43 |
| `shield.py` | §14.5 | chính | T | 637 | `ai_hooks`·10; `cmdp`·12; `shield`·20 | Shield χ₁…χ₇, F1–F4 | B26, B27 |
| `si.py` | §11.3 (phụ) | legacy đã kiểm toán | U | 221 | `identifiability`·18 | hạng Lie + `structural_identifiability_report` (B54) | B54 |
| `signals.py` | §5 | chính | C | 691 | `node_model`·19; `signals`·74 | Webster, MP-60, sóng xanh | B6 |
| `simulator.py` ∈ | §3 | legacy đã kiểm toán | C | 1184 | `lwr_ctm`·36; `multirate_checked`·13; `network_ctm`·19; `node_model`·19; `simulator`·55; `viz_contract`·42 | CTM, nút, Greenshields; ∈ CODE_SHA256 | — |
| `store.py` ∈ | — | hạ tầng | — | 206 | — | kho lưu trữ (hạ tầng, ∈ CODE_SHA256; không có test trong bộ này) | — |
| `surrogate.py` | §14.10 | chính | U | 370 | `surrogate`·26 | cổng nhận surrogate | — |
| `swe2d.py` | §7.5 | chính | C | 407 | `swe2d`·21 | SWE 2-D hydrostatic reconstruction | B5 |
| `synthetic_city.py` | §18 (kiểm chứng) | chính | U | 162 | `city_cli`·5; `city_flood`·8; `city_sim`·15; `hanoi_osm`·25 | thành phố tổng hợp định dạng Overpass (không phải địa lý Hà Nội) | — |
| `tier3.py` | §16.6–16.7 | chính | C/T | 464 | `multirate_legacy`·25; `tier3`·37 | CPA/VO, LPT, Kepler RK4, min-cost flow, Jackson (oracle) | — |
| `traffic_equilibrium.py` | §4.1–4.4 | chính | C | 401 | `game_behavior`·42; `traffic_equilibrium`·43 | UE/SO, MSA/FW/path-eq, PoA, Pigou, Braess | — |
| `traffic_kpis.py` | §3.9 | chính | C/T | 254 | `traffic_kpis`·20 | đại lượng dẫn xuất CTM: tốc độ, hàng đợi, spillback, TTS/TTD, TTI, VSP | B64 |
| `tst_registry.py` | §17.2 | chính | T | 101 | `tst_registry`·5 | sổ đăng ký 75 mã TST → hàm test (AST-kiểm) | — |
| `uq.py` | §12.4–12.5 | chính | C | 454 | `uq`·25 | ensemble, MSER-5, Morris, Sobol, CRN | — |
| `urban_flood2d.py` | §7 | chính | C | 696 | `urban_flood2d`·29; `viz_contract`·42 | ngập đô thị 2-D, sổ cái thể tích | B1, B2, B3, B4 |
| `viability.py` | §15.10 | chính | T | 172 | `viability`·16 | vùng sống sót | — |
| `viz_contract.py` | §18 | chính | C | 314 | `city_sim`·15; `network_ctm`·19; `viz_contract`·42; `viz_contract_js`·1 | hợp đồng trực quan 3-D (ô, chỉ số tắc nghẽn, marker) | — |
| `vrp_reference.py` | §11.6 | chính | C | 148 | `vrp_reference`·6 | VRP–MTZ tham chiếu (Watch): vét cạn, MTZ MILP, CVRP | B68 |
| `waterquality.py` | §7 | chính | C | 89 | `spec_hydrology`·25 | Streeter–Phelps | B9 |

## 4. `CODE_SHA256` và các file băm

`simulator.CODE_SHA256 = 234e768890f45b75daa1d862ed43ac51a138205a33745d2ab0c221f1a2557115`

Chỉ các file sau được băm vào `run_id` (xem `simulator._CODE_FILES`): `analysis.py`, `auth.py`, `contracts.py`, `database.py`, `hydrology.py`, `impact.py`, `middleware.py`, `multirate_coupling.py`, `server.py`, `simulator.py`, `store.py`. Cả 11 file **trùng byte-for-byte** với bản gốc nhận trong zip (đối chiếu SHA-256 với `backend/python/`), nên `CODE_SHA256` không đổi. Mọi hàm mới nằm ở module không băm, nên không đổi `run_id` — nhưng `analysis.py` (băm) chưa gọi chúng; việc nối là quyết định mở (PROGRESS 7.2.5, 6, 9, 23, 26, 33–35, 42–45).

## 5. Sổ lỗi (tóm tắt B1–B75)

Tổng 75 lỗi/thiếu sót thật trong code hoặc đặc tả được ghi ở PROGRESS mục 3. Theo module:

| Module | Lỗi |
|---|---|
| `(đặc tả / nhiều file)` | B20, B35, B38, B42 |
| `airquality` | B11, B12 |
| `asg_epoch` | B63, B69, B73 |
| `assimilation` | B24 |
| `cascade` | B31, B32, B33, B34 |
| `chemistry` | B13 |
| `city_flood` | B74 |
| `city_sim` | B75 |
| `conformal` | B25, B28 |
| `equilibrium` | B58, B59, B60, B61, B62 |
| `flood2d` | B44 |
| `games` | B14 |
| `hanoi_osm` | B71 |
| `hazard_impact` | B67 |
| `identifiability` | B55 |
| `invariants` | B19, B48, B49, B50, B51, B52, B53 |
| `metrics` | B18 |
| `metro` | B7, B8 |
| `metro_ops` | B65, B66 |
| `metro_sim` | B72 |
| `microscopic` | B36, B37 |
| `mms` | B22 |
| `montecarlo` | B16, B39 |
| `mpc` | B21 |
| `multirate` | B56, B57 |
| `multirate_coupling` | B45, B46, B47 |
| `network_ctm` | B70 |
| `node_model` | B63 |
| `nsga2` | B23 |
| `optimize` | B15, B17 |
| `powergrid` | B10 |
| `resilience` | B30 |
| `rgcn` | B29 |
| `sectorpack` | B40, B41 |
| `shallowwater2d` | B43 |
| `shield` | B26, B27 |
| `si` | B54 |
| `signals` | B6 |
| `swe2d` | B5 |
| `traffic_kpis` | B64 |
| `urban_flood2d` | B1, B2, B3, B4 |
| `vrp_reference` | B68 |
| `waterquality` | B9 |

## 6. Phủ mã TST của DOC-02

DOC-02 trích **75** mã TST khác nhau; **75** mã xuất hiện nguyên văn trong code/test. Các test được đặt theo nội dung (ví dụ có nhãn C) chứ không theo mã TST, nên số trên là cận dưới của độ phủ thật. Chưa có bảng ánh xạ TST-id → test đầy đủ (việc còn lại, PROGRESS 7.1).

| Họ | Có trong code/test | Trích trong DOC-02 |
|---|---|---|
| TST-AI | 6 | 6 |
| TST-CON | 1 | 1 |
| TST-CONV | 4 | 4 |
| TST-DET | 4 | 4 |
| TST-DOC | 1 | 1 |
| TST-GOLD | 5 | 5 |
| TST-INT | 1 | 1 |
| TST-INV | 20 | 20 |
| TST-MMS | 10 | 10 |
| TST-PERF | 2 | 2 |
| TST-UNIT | 13 | 13 |
| TST-VAL | 8 | 8 |

## 7. Giới hạn đã biết (trung thực)

- Không có dữ liệu Hà Nội thực: mọi tham số nhãn **U** là minh hoạ; kết quả KHÔNG dùng cho vận hành (`KHONG_DUNG_CHO_VAN_HANH`).
- `analysis.py` (∈ `CODE_SHA256`) vẫn gọi các hàm legacy có lỗi đã ghi (xem PROGRESS 7.2 mục 5, 6, 9, 23, 26, 27, 33–35, 42–45). Bản sửa là hàm riêng; chuyển `analysis` sang chúng đổi đầu ra và `run_id` — chờ quyết định của bạn.
- Sáu module hạ tầng (`auth, contracts, database, middleware, server, store`) không có test trong bộ này.
- Viewer thành phố (`HanoiCityViewer.tsx`, `CityScene.ts`, trang `/hanoi3d`, `city.html`) đã build (`vite build`) và chụp bằng Chromium headless + SwiftShader trên thành phố **tổng hợp**; chưa chạy trên GPU thật, chưa có dữ liệu OSM Hà Nội thật (sandbox chặn Overpass — chạy `city_cli.py fetch` ở máy bạn). `Globe3DPage.tsx` cũ và `simulatorClient.ts` vẫn chưa chạy được ở đây (không có Mongo/Express đầy đủ).
- Lũ trong `city_flood` là PROXY (không DEM); nhu cầu, ridership, kế hoạch đèn, người đi bộ là nhãn U (PROGRESS 7.2.50–57).
- `backend/python/` là bản sao cũ của `simulation-core/` (chưa đồng bộ).
- MFG 1-D (`cooperative_mfg`): dư fictitious play giảm đơn điệu theo thực nghiệm (chưa chứng minh) và chỉ O(1/k); không so được với nghiệm giải tích vì DOC-02 không nêu số.

## 8. Toàn vẹn file (SHA-256, 16 ký tự đầu)

| Module | SHA-256 |
|---|---|
| `ai_hooks.py` | `3977403eb3f2f12e` |
| `airquality.py` | `5c262aea6ed76903` |
| `analysis.py` | `1f6d1843333fbffa` |
| `asg_epoch.py` | `bccc20ab48e1abf6` |
| `assignment.py` | `198a1514902a01f8` |
| `assimilation.py` | `4ebc795e7f56f165` |
| `auth.py` | `6e302c72fc3396a8` |
| `bandit.py` | `cd5981ea65171aff` |
| `calibration.py` | `3197bf08dbcb0dfc` |
| `cascade.py` | `cec1d11638473fe5` |
| `causal.py` | `9d846ffb0a01763b` |
| `centrality.py` | `e923790baa5d2a98` |
| `chemistry.py` | `90c5a51807d1fac9` |
| `city_cli.py` | `ace00f1db2efb744` |
| `city_flood.py` | `41e043fee6513826` |
| `city_scenarios.py` | `7bccdf4ead21045c` |
| `city_sim.py` | `93e7e22b4cd0f06a` |
| `cmdp.py` | `a43841a5da7e335c` |
| `conformal.py` | `b4660515b4804f40` |
| `contracts.py` | `550d400f19ee037a` |
| `cooperative_mfg.py` | `bb015c3313286f1d` |
| `coordination.py` | `a1fee009d9b54e3a` |
| `cortex.py` | `f4b403a43d0a9192` |
| `coupling.py` | `bf0eda4476736ba0` |
| `database.py` | `8ddaa037e11328f4` |
| `demand.py` | `94a1602babb47da6` |
| `docgate.py` | `f1c019f62083d107` |
| `equilibrium.py` | `2babbdfed21b05c0` |
| `ews.py` | `4dbde34d6e55b567` |
| `explain.py` | `fcfbe914ae9c7063` |
| `flood2d.py` | `c4361a37cd937b45` |
| `game_behavior.py` | `5938c8db4dfcdb66` |
| `games.py` | `8fbfbe37b096a3fe` |
| `hanoi_osm.py` | `b651ecef9daeb649` |
| `hazard_impact.py` | `e079de355845fee9` |
| `hydrology.py` | `250600f429d92829` |
| `identifiability.py` | `fa5ead7d5cf69081` |
| `impact.py` | `ec12145df0046d6d` |
| `interdependent.py` | `15761ddc8f08078f` |
| `invariant_gate.py` | `15bfafbee4899d74` |
| `invariants.py` | `6087fdb4db9029aa` |
| `lwr.py` | `782564d3d03aabc3` |
| `metrics.py` | `0dac6d7795935875` |
| `metro.py` | `5811693b23601baa` |
| `metro_ops.py` | `a0d0d5a6ffc2e94c` |
| `metro_sim.py` | `83e9bd08bba1b78b` |
| `microscopic.py` | `27eb91a0f8c02660` |
| `microzone.py` | `0cc78bbcab34e5b7` |
| `middleware.py` | `50df4d83ebca5b9b` |
| `mms.py` | `ae872acb98d562a0` |
| `montecarlo.py` | `94c8ca2e5adf1f50` |
| `mpc.py` | `486083816c85feb4` |
| `multirate.py` | `76a326c18ab657bb` |
| `multirate_checked.py` | `db9a19401ca2cba1` |
| `multirate_coupling.py` | `17896b3a41e0c090` |
| `network_ctm.py` | `acee7d91a134502e` |
| `node_model.py` | `ea9ce7156f2eea33` |
| `nsga2.py` | `0fbe0fa946942837` |
| `optimize.py` | `88f8dfd7cf3aec13` |
| `percolation.py` | `bcd66801eae24c7d` |
| `powergrid.py` | `ded520fbefeab031` |
| `rainfall.py` | `8a71e672b34ce91a` |
| `resilience.py` | `f51a5f47efe35131` |
| `rgcn.py` | `f3ae5a40033298a9` |
| `sectorinv.py` | `9b52c06d1d38a464` |
| `sectorpack.py` | `e1b2a8901e59d29f` |
| `server.py` | `ee9cec0b04101b5d` |
| `shallowwater.py` | `5fbcf4a2dab2fc9e` |
| `shallowwater2d.py` | `b2ce8dab5018744f` |
| `shield.py` | `a6c29b6d046424a9` |
| `si.py` | `b8e471ddbee6d3dc` |
| `signals.py` | `48077dfa3831db06` |
| `simulator.py` | `09c12b8f762e9a56` |
| `store.py` | `56de00b835ccf3c8` |
| `surrogate.py` | `73b0b14ac482405e` |
| `swe2d.py` | `7961ee3b7ee1a8ba` |
| `synthetic_city.py` | `d2a4bed8050d9274` |
| `tier3.py` | `f05619f42aed6f0c` |
| `traffic_equilibrium.py` | `ae01938079cb3666` |
| `traffic_kpis.py` | `d93017e2a7277ccd` |
| `tst_registry.py` | `08929c23757b8e70` |
| `uq.py` | `fb3f62ecc85c72c5` |
| `urban_flood2d.py` | `393fc7d4e8332bed` |
| `viability.py` | `f5c3a5f39955f702` |
| `viz_contract.py` | `fa28010a0f66b5b8` |
| `vrp_reference.py` | `01b3f7b146227a22` |
| `waterquality.py` | `3e5e45b363247b57` |
