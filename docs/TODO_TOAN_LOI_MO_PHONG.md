# TODO — Phần toán–lý còn thiếu của LÕI MÔ PHỎNG

> **Mục đích:** bàn giao cho agent phụ trách backend/toán–lý (ChatGPT) danh sách việc còn lại của **lõi mô phỏng** theo đặc tả `docs/project-guide/02_MATH_AND_PHYSICS.md` (spec chính) và `docs/project-guide/MATH_AND_PHYSICS.md` (quy tắc phương pháp: đơn vị, giả định, kiểm chứng, nhãn U).
>
> **Trạng thái nền (đã kiểm chứng 2026-12-04):** 40 analysis modules trong `VALID_MODULES` (`backend/python/analysis.py`), 373 Python tests pass, `npm run typecheck`/`build` pass. `P_math ≈ 56%` spec §2–§15; sector packs **8/9** — WTR `waternet.py`, HAZ `hazard.py`, + batch-30 lite: VUL `vulnerability.py`, ECO `economy.py`, SUP `supply.py`, EMG `emergency.py`, TEL `telecom.py`, HLT `health.py`; còn STR.
>
> **Quy tắc bắt buộc khi làm (theo MATH_AND_PHYSICS.md + AGENTS.md):**
> - Mọi công thức phải ghi giả định, đơn vị SI, nhãn U/placeholder cho tham số chưa hiệu chuẩn.
> - Không clip/giấu sai số; không tuyên bố hiệu chuẩn/dữ liệu thật.
> - Mỗi module mới: code + unit test + golden value từ ví dụ (C) trong spec + expose qua `VALID_MODULES`/`analysis.py` nếu là analysis module + cập nhật `docs/API.md`, `docs/PROGRESS.md`.
> - Ưu tiên lát cắt nhỏ, chạy `python -m unittest discover -s tests` trước khi bàn giao.

---

## A. Ưu tiên cao — lõi mô phỏng trực tiếp

### A1. §3.4 — Mô hình nút giao NM + điều khiển nút + PTT (TRONG `run_scenario`)
Spec §3.4.1–3.4.3. `simulator.py` hiện đã triển khai topology CTM và `_node_flows`: phân bổ movement demand $d_{ij}=\beta_{ij}S_i$, WATERFILL theo trọng số $p_i$, FIFO theo incoming edge và giới hạn receiving. Batch-28 đã thêm node_controls tùy chọn vào API và run_scenario: stop, signal average, và signal explicit theo giao khoảng xanh trong bước CTM. Phạm vi giới hạn ở junction một approach của mạng demo, không tại biên micro bridge; bỏ qua trường này giữ hành vi cũ. Chưa chạy kiểm chứng, không đánh dấu hoàn tất. Còn:
- Mở rộng node.control cho topology nhiều approach/pha phối hợp và kế hoạch tín hiệu tổng quát DAT-NET-12.
- PTT: đổi path.share thành beta_ab, D_o nạp tại ô gốc ảo (§3.4.3).
- **Verification hooks:** các ví dụ hợp lưu, FIFO, nút 2×2 đã có trong `tests/test_simulator.py`; TST-UNIT-03 đầy đủ và lần chạy gần nhất vẫn cần xác minh.

### A2. §3.5 — Tính nhất quán FD động + ràng buộc $\phi_q\le\phi_v$
Batch-27 đã thêm guard hệ số trong [0,1], bắt buộc $\phi_q\le\phi_v$, sàn $v_{\min}=0.5$ m/s, clamp phòng thủ $\rho_c'\le0.8\rho_j$ bằng cách giảm $q'_{\max}$ và ghi `E-SIM-012` trong invariants khi clamp. Chưa chạy test/static validation. Còn kiểm nghiệm tính tay, ca $\phi_v\to0$, clamp, CFL, mật độ và telemetry trước khi đóng mục.

### A3. §3.7.3 — Micro↔macro flux matching (ĐÃ CÓ CODE; CHƯA KIỂM CHỨNG)
`simulator.py` đã nối `microbridge.py` (`advance_micro_bridge`, `idm_equilibrium_capacity`) vào `run_scenario` bằng `micro_link_index`/`micro_bridge`. Việc còn lại:
- So khớp thông lượng hai chiều theo §3.7.3 (macro→micro offer/injection, micro→macro flux/exit) với sai số ghi nhận.
- Focus zone = cạnh trong, `connector` edges không ô CTM.
- Kiểm: không overlap, min-gap, fundamental diagram so khớp (`micro_macro` module đã có ở mức diagnostic).
- **Lưu ý:** đọc trạng thái mới nhất của `simulator.py`, `microbridge.py`, `microscopic.py` trước khi làm tiếp; không ghi đè code đã nối.

### A4. §3.8 — Demand nâng cao
`demand.py` có gravity + Furness IPF. Còn thiếu theo §3.8.2–3.8.3:
- Hệ số kịch bản đầy đủ (DAT-DEM), hạn chế (capacity constraint trên cạnh/terminal).
- Cập nhật $d_{od}(t)$ trong vòng lặp ASG (hiện demand tĩnh per run).
- Ví dụ kiểm §3.8 (đã có 13 vòng IPF — mở rộng ca biên).

### A5. §4 — Phân bổ động trong vòng lặp (`MOD-ASG` pos 9)
Spec §4.2–4.3. Hiện `assignment.py` chỉ tĩnh (AON/MSA/UE/SO offline). Cần:
- `ASG_STEP(k,t)`: cập nhật đường đi mỗi kỷ nguyên 300 s hoặc khi topology/demand event; Dijkstra trên $\bar c_a$ (trễ 1 bước); tập đường $P_{od}$ với $K_{max}=20$, bước giảm dần $\theta$; `gap` excess-cost; refresh $\beta$ mỗi $\Delta\tau$.
- Phân bổ gần-động ảnh hưởng `run_scenario` thật (hiện chỉ analysis offline).
- INV-12 đầy đủ: (a) $\sum h_p=d_w$, (b) bảo toàn tại nút theo gốc, (c) $h_p\ge0$ — hiện mới có INV-12-lite trên assignment output.

### A6. §4.5 — Bộ trò chơi còn thiếu
`games.py` có PoA bound, Pigou, Braess, Stackelberg liệt kê, Shapley sampling, corridor MFG-lite. Còn:
- §4.5.1 trò chơi động + MPC.
- §4.5.3 Bayesian informed/uninformed + khuếch tán thông tin (ADR-043).
- §4.5.4 MFG **cân bằng thật trên mạng** (§4.4/§16 — backlog lớn nhất của §4).
- §4.5.6 chicken/QRE (sau G2 — có thể để sau).

### A7. §5 — Tín hiệu nâng cao
`signals.py` có Webster + uniform delay + green-wave closed-form + max-pressure-lite. Còn:
- §5.4 làm tròn kế hoạch, chuyển kế hoạch, thích nghi.
- §5.5 max-pressure **đầy đủ** (route choice, turning costs — hiện spillback+min-green).
- §5.6 green-wave explicit theo §3.4.2 (`signal_mode=explicit` bắt buộc cho SCN-004 phối hợp).

### A8. §6 — Metro
`metro.py` có dwell, batch queue, Erlang-C, logit mode choice, cascade tuyến. Còn:
- §6.1–6.2: thực thể/thời gian/bất biến INV-11 (bảo toàn hành khách $Q_k+B_n+E=A$) trong sim event-driven.
- §6.3 cổng soát vé/thang cuốn $M/M/c$ chi tiết (Erlang-C có nhưng chưa nối vào sim).
- §6.4 gián đoạn/ quá tải sân ga + KPI-14.
- §6.6 MILP phân bổ tần suất $f_\ell$ (biến nhị phân $y_{\ell,k}$, ràng buộc đội tàu $F_{tot}$) — hiện chỉ là ví dụ liệt kê.
- Nối metro vào `run_scenario` (hiện chỉ `coupled_demand` analysis module).

### A9. §7 — Thủy văn/ngập
`hydrology.py` + `flood_lite` + `flood2d.py` + `shallowwater.py` (1-D) + `shallowwater2d.py` (2-D Rusanov). SWE 2-D đã có đáy Cartesian row-major, hồ tĩnh và forcing scalar/trường/schedule nhưng chưa có DEM có tọa độ hoặc wet-dry benchmark. Còn:
- §7.2 các dạng mưa khác của MOD-WX (hiện IDF alternating-block + custom_series).
- §7.5 **diffusive-wave / inertial / Saint-Venant đầy đủ**, thích nghi $\Delta t$, **topography + wet-dry frontier** — hiện SWE 2-D Rusanov có đáy tổng hợp nhưng chưa có DEM georeferenced/wet-dry benchmark.
- §7.7 HYD→IMP: bảng giao cắt ô thủy văn↔cạnh đường ($\ell_{a,i}$, $h_a=\max_i h_i$ hoặc trung bình trọng số) — hiện `impact.py` trọng số synthetic; cần build crosswalk thật từ `viewer_map`/network.
- §7.8 Streeter–Phelps nâng cao (nhiệt độ, reaeration — hiện DO deficit cơ bản trong `waterquality.py`).

### A10. §8 — Tác động/cascade
`impact.py` (đường cong độ sâu→hệ số + hysteresis) + `cascade.py` (Motter–Lai, k-core, percolation, SIR). Còn:
- §8.5 chỉ số lan truyền $R_c(t)$ chuẩn.
- §8.6 hazard→impact đầy đủ (nguồn nguy cơ → hệ số tác động theo thời gian thực trong run).
- §8.7 kiểm miền hợp lệ/hạn chế.

### A11. §9 — Lưới điện
`powergrid.py` có DC-OPF LP, PTDF/LODF, N-1, wind/PV, `liion_ocv_v`/`liion_battery_simulate` (đơn giản). Còn:
- §9.2–9.3: đối chiếu AC (SCOP/SDP relaxation — ghi rõ không triển khai AC-OPF phi lồi theo NB-07).
- §9.5 điều độ kinh tế KKT/chia đôi $\lambda$ (ví dụ C có sẵn) + DC-OPF QP đầy đủ (hiện LP).
- §9.6 pin Li-ion Thevenin **một mạch RC đúng** ($V_1$ mũ, Peukert $C_{eff}$, ràng buộc SoC/công suất, OCV bảng theo hóa học) — hiện `liion_battery_simulate` là bản rút gọn OCV+R0+C-rate; ví dụ C §9.6 là đích kiểm.
- §9.7 đảo điện + cắt tải ưu tiên có thứ tự (hiện tỉ lệ) + EVT-PWR chỉ khi đổi trạng thái.
- **SCUC** (unit commitment — backlog lớn).

### A12. §11 — Tối ưu/điều khiển
`optimize.py` (PID+SPSA+weighted-sum+ε-constraint+pump LP), `mpc.py` (brute-force 1 tài sản), `nsga2.py` (surrogate). Còn:
- §11.3 **Nelder–Mead** (hiện chỉ SPSA).
- §11.4 MPC **đa tài sản** + LP bơm trước mưa đầy đủ (hiện `pump_ahead_lp` 1 nhóm).
- §11.5 NSGA-II chạy trên **Pareto thật của CTM** (hiện surrogate).
- §16.6.3 VRP-MTZ, §16.6.4 Kepler/RK4 — Tier-3, có thể để sau.

---

## B. Ưu tiên trung bình — kiểm chứng & bất biến (lõi chất lượng)

### B1. §12 — VVUQ/đồng hóa
`metrics.py`, `montecarlo.py` (GCI/Richardson+ensemble), `mms.py` (MMS nhiệt 1-D), `assimilation.py` (EnKF), `flood_assimilation` (`correct_solver` feedback — batch-5). Còn:
- §12.2.1 mở rộng danh mục MMS (Bảng nghiệm chuẩn — hiện chỉ 1 bài toán nhiệt).
- §12.3 ma trận tiêu chí chấp nhận đầy đủ (GEH/RMSE/MAPE/thiên lệch + thời gian di chuyển + ngập độ sâu/thể tích/điểm ngập + metro).
- §12.4 ensemble/Monte Carlo trên CTM thật (hiện chủ yếu module rời).
- §12.5 thiết kế mẫu + phân tích độ nhạy OAT đầy đủ.
- §12.6 đồng hóa dữ liệu **production-grade** (EnKF feedback đã có nhưng diagnostic-level trên 3 ô; cần mở rộng state, NIS check §14.9.3).
- §12.7 suy luận nhân quả/so sánh can thiệp.

### B2. §13 — Bất biến INV-01…20 + cổng chấp nhận
`invariants.py` + `check_run_extras` có ~14/20 nhóm check. Còn:
- INV-01/02/06/07/09 đầy đủ trên **mọi** bước con CTM (hiện một phần qua `ctm["invariants"]`).
- INV-03 cận sai số trực tuyến (proxy Richardson/GCI §13.3.2) + trôi sai số/R2 (§13.3.3).
- INV-04 nhân quả: hàng đợi sự kiện đơn điệu, staged reads, phản hồi trễ đúng 1 bước, $t_{k+1}=t_k+\Delta\tau$.
- INV-05 ngân sách tính toán + bậc suy giảm degrade (§13.3.5).
- INV-10 đơn vị/thứ nguyên tại biên module.
- INV-11 bảo toàn hành khách metro.
- INV-12 đầy đủ (xem A5).
- INV-13 tất định bit-đúng + hash chuỗi trạng thái $h_k$.
- INV-14 một chủ ghi (owner-check lint + import-graph).
- INV-15…20 sector packs (§13.8): liên tục thủy lực WTR, tồn kho, người/khoang, đơn điệu hư hại, IO DIIM $\rho(A^\ast)<1$, không chu trình cùng bước — **gắn với 7 sector packs chưa có**.
- Ma trận lỗi chèn §13.5/§13.8.6 + cổng tự động (hiện check thủ công trong tests).

### B3. §14 — Toán Cortex/AI (phần lõi quyết định, không phải train)
`bandit.py` (LinUCB), `conformal.py` (split), `shield.py` (fixpoint MDP hữu hạn + CMDP Lagrangian + verify-backup), `rgcn.py` (forward-only), `si.py` (rank diagnostic). Còn:
- §14.1 phát biểu CMDP đa ngành + scalarization giới hạn + không gian hành động đa ngành.
- §14.3 bandit: thêm Thompson sampling baseline.
- §14.4 CMDP/CPO đầy đủ (Lagrangian đã có primitive; CPO projection chưa).
- §14.5 shield: tập hành động an toàn + fallback tổng quát (hiện fixpoint hữu hạn; chưa continuous/HJ).
- §14.6 ô thần kinh điều biến 3 yếu tố có cổng — **giả thuyết**, đánh dấu rõ.
- §14.7 giao thức ablation (TST-AI-03).
- §14.8 conformal: ACI (§14.8.5) + cổng quyết định bảo thủ (§14.8.6) — hiện chỉ split conformal.
- §14.9 điểm tin cậy/OOD: Mahalanobis + $\chi^2$, NIS, CUSUM đổi chế độ.
- §14.10 world model (cầu nối nghiên cứu — có thể để sau).
- R-GCN: train (hiện forward pass numpy only).

### B4. §15 — Resilience/network theory
`resilience.py` (Bruneau), `cascade.py` (k-core/percolation/SIR/viability), `viability2d`, `identifiability.py`, `si.py`. Còn:
- §15.2 Bruneau tam giác đầy đủ 4 chiều + đường cong phục hồi $R(t)$.
- §15.3 chỉ số tổng hợp đa ngành + sàn dịch vụ KPI-25.
- §15.4 betweenness Brandes + điểm rủi ro hệ thống.
- §15.5 percolation: công thức + kiểm chứng + giới hạn mạng đường.
- §15.7 mạng phụ thuộc lẫn nhau Buldyrev.
- §15.8 SI/SIR ngưỡng truyền đầy đủ (hiện SIR mean-field + SI rank).
- §15.9 chỉ báo cảnh báo sớm sụp đổ tới hạn (cố vấn).
- §15.10 viability + thời hạn an toàn.

---

## C. Sector packs (doc `20_SECTOR_PACKS_partial_s0-s2.md`)

Đã có module thật: **WTR** (`waternet.py` — Hazen-Williams Newton), **HAZ** (`hazard.py` — fragility/depth-damage). Khung SPF-lite `sectorpack.py` có sẵn (φ/cascade/degrade). **Batch-30/31 ĐÃ XONG phần lite: cả 9/9 packs có module + expose qua analysis (47 modules)** — gồm STR `stresspack.py` (extreme quantile Acklam, compound event, reverse_stress bisection, stress_scenario tagged kind=stress) và `cascade.resilience_rc_index` (§8.5 R_c=ρ(M) từ LODF). Batch-30 thêm 6 module: (mỗi file ~100-140 dòng, theo đúng bảng §1.2 + INV-16/18/19): `vulnerability.py` (fragility→damage states→repair queue, INV-18 đơn điệu), `economy.py` (Leontief IO DIIM + spectral radius INV-19 + shock propagation), `supply.py` (inventory_step bảo toàn INV-16 + fill_rate + rationing), `emergency.py` (response_coverage FIFO + evacuation bottleneck + shelter allocation), `telecom.py` (Erlang-B coverage×(1−P_block) + battery autonomy + site φ), `health.py` (admission fluid-approx + SIR). **Còn nâng cấp lite→đầy đủ** (edge graph 71 cạnh, buffer phụ thuộc, RNG có khóa):

| Pack | Module đích | Gợi ý lõi toán |
|---|---|---|
| VUL | `vulnerability.py` | fragility curves mở rộng, damage states, repair time |
| TEL | `telecom.py` | coverage/loss, dependency power→tel |
| EMG | `emergency.py` | dispatch tối ưu, ISO coverage, response time |
| HLT | `health.py` | capacity surge, patient flow, mortality risk |
| ECO | `economy.py` | IO DIIM $A^\ast$, $\rho<1$ (INV-19), sector loss |
| SUP | `supply.py` | inventory conservation (INV-16), shortage propagation |
| STR | `strategic.py` | storage/fuel reserves, stock-flow |

Mỗi pack cần: module python + test + (nếu phù hợp) expose `VALID_MODULES` + INV-15…20 check liên quan.

---

## D. Việc nhỏ lặt vặt / dọn dẹp kỹ thuật

- [ ] 4 module toán mồ côi (chỉ có test, chưa expose): `bandit.py`, `conformal.py`, `mpc.py`, `waterquality.py` — quyết định expose qua `VALID_MODULES` hay giữ standalone.
- [ ] `link_series` (batch-21) chưa được viewer Cesium dùng — có thể map `congestion_ratio`/`density` lên màu link chi tiết hơn `link_speeds_kmh`.
- [ ] `multirate_coupling.py` chưa có `link_series` (chỉ `run_scenario` có) — đồng bộ nếu cần.
- [ ] `depths_by_cell_m` (per-cell depths trong flood series) chưa port — `depths_m` list đã có, chỉ thiếu dict theo cell id.
- [ ] Bundle frontend ~4.7 MB chưa code-split (Cesium) — `vite.config.ts` manualChunks.
- [ ] Viewer chưa có lớp: điện/mất điện, metro, dân cư, chất lượng không khí, công trình đổi trạng thái — cần output tương ứng trong run trước.
- [ ] Streaming per-tick cho viewer (hiện run đồng bộ → replay sau khi xong).

---

## E. Thứ tự đề xuất làm (theo phụ thuộc)

1. **A3 hoàn tất** micro↔macro (đang làm) → mở đường focus-zone.
2. **A1 + A2** nút giao NM + FD động (nền cho ASG động).
3. **A5** ASG động trong vòng lặp (§4.2) — phụ thuộc A1.
4. **A9** SWE 2-D topography/wet-dry + HYD→IMP crosswalk thật.
5. **A11** pin Thevenin RC + SCUC-lite.
6. **B2** INV đầy đủ + cổng tự động (song song, giá trị kiểm chứng cao).
7. **B1** MMS catalog + tiêu chí chấp nhận §12.3.
8. **C** sector packs VUL/TEL/EMG tiếp (mỗi pack nhỏ, độc lập).
9. **A6/A7/A8/A10/A12, B3/B4** — theo nhu cầu báo cáo/đề tài.

*Mọi hạng mục đều giữ nhãn U cho tới khi có kiểm chứng; không tuyên bố hoàn thành đặc tả cho tới khi test hooks TST-* tương ứng pass.*
