# 01 — SYSTEM ARCHITECTURE · Hanoi City OS

## 0. Document control

| Trường | Giá trị |
|---|---|
| doc_id | DOC-01 |
| file | 01_SYSTEM_ARCHITECTURE.md |
| version | 1.0.0 |
| status | Draft-for-approval (người duyệt: R-HUM = Hiếu) |
| date | 2026-10-17 |
| depends_on | 14_DECISIONS_AND_ASSUMPTIONS (ADR-001…043, ASM, EV, RISK) |
| contract_version | CV-1 |
| owner_role | R-ARCH |
| audience | AI coding agents (mọi role), người duyệt, người bảo trì |
| reads_next | 10_MODULE_CONTRACTS → 08_DATA_DICTIONARY → 02_MATH_AND_PHYSICS → 03_TECHNICAL_SPECS |

**Cách đọc tài liệu này (dành cho AI agent).** Mọi câu có từ khóa **PHẢI / KHÔNG ĐƯỢC / NÊN / CÓ THỂ** là quy phạm (tương ứng MUST / MUST NOT / SHOULD / MAY). Mọi định danh dạng `MOD-…`, `API-…`, `DAT-…`, `EVT-…`, `ADR-…`, `REQ-…`, `TST-…`, `INV-…`, `E-…` chỉ **được định nghĩa một lần** ở tài liệu sở hữu (xem [PLAN §1]); các nơi khác chỉ tham chiếu. Nếu một định danh không tồn tại trong bảng định nghĩa ⇒ **không được tự bịa**; hãy dừng và tạo yêu cầu thay đổi theo [12]. Nhãn kiểm chứng: **C** = đã tính lại bằng script, **W** = đã tra cứu online (kèm mã EV), **T** = kiến thức giáo trình chưa kiểm lại, **U** = UNVERIFIED (phải kiểm chứng trước khi dùng).

---

## 1. Mục đích, phạm vi, nguyên tắc

### 1.1 Mục đích

Tài liệu này là **bản vẽ kiến trúc quy phạm** của Hanoi City OS: một *digital twin / decision-support* đô thị đa tác tử, cho phép người dùng (a) dựng kịch bản (mưa lớn, đóng đường, gián đoạn metro…), (b) chạy mô phỏng tất định có kiểm chứng, (c) đọc KPI có khoảng bất định, (d) thử can thiệp (intervention) rồi mô phỏng lại, (e) để tầng AI (Cortex) đề xuất can thiệp trong một tập hành động an toàn. Mục tiêu **MVP** (gate **G1**) chỉ cần chứng minh vòng lặp **RE:ACT**: `Scenario → Simulation → Metrics → Intervention → Simulation` chạy đầu–cuối, tái lập được (REQ-F-21), không phải “thành phố hoàn hảo”.

### 1.2 Non-goals

Danh sách “không xây” NB-01…NB-15 trong [07] là ràng buộc cứng. Tóm tắt các điểm dễ bị AI vượt phạm vi: **không** điều khiển tài sản thật (NB-02), **không** dữ liệu cá nhân thật (NB-03), **không** tuyên bố “100 % chính xác” (NB-04), **không** mô phỏng vi mô toàn thành phố (NB-05), **không** để LLM trong vòng điều khiển (NB-06), **không** Tier 3 (NB-01). “Xong” nghĩa là các TST gắn với REQ đã **pass** — không phải “UI đã hiển thị”.

### 1.3 Nguyên tắc kiến trúc (AP)

| ID | Nguyên tắc | Ràng buộc kiểm chứng được | Gốc |
|---|---|---|---|
| AP-01 | World State là nguồn sự thật duy nhất; **single writer per field** | Mỗi DAT có đúng 1 module sở hữu ([08]); lint `owner-check`; TST-INV-14 | ADR-015; v2 §2.2b |
| AP-02 | **Mediated coupling**: module không gọi trực tiếp module khác; chỉ qua World State hoặc Event Bus | Lint import-graph cấm `sim/<A>` import `sim/<B>`; TST-CON-03 | ADR-015; 6d18f793 |
| AP-03 | **Contract-first**: mọi biên (HTTP, event, module I/O) có schema máy-đọc trong `packages/contracts` trước khi viết code | TST-CON-01/02/03; PR không có thay đổi contract bị chặn | ADR-027 |
| AP-04 | **Tier gate**: không xây Tier N+1 khi gate Tier N chưa pass | PLAN gate G0–G4; R-INT từ chối merge task vượt tier | ADR-001, ADR-034 |
| AP-05 | **Tất định mặc định**: seed + version triple (code_sha, dataset ids+hash, seed) | TST-DET-01…05; INV-13 | ADR-019 |
| AP-06 | **Verify-before-commit**: mỗi bước đồng bộ qua cổng VAL; vi phạm ⇒ rollback | INV-01…05; TST-INV-08 | ADR-016 |
| AP-07 | **Đơn vị, thời gian, CRS tường minh** ở mọi biên: SI nội bộ, UTC, EPSG:4326 trao đổi/EPSG:32648 tính toán | TST-CON-05; E-DAT-001/002/003 | v2 §1; ADR-016 |
| AP-08 | **Provenance mọi nơi**: nguồn, giấy phép, hash, độ bất định σ | DAT-DST-01; E-DAT-005; TST-INT-05 | v3 §2.1; ADR-030 |
| AP-09 | **Uncertainty-first**: báo cáo phân phối/khoảng tin cậy; cấm “100 %” | REQ-N-23; TST-E2E-03 | ADR-020; v3 §1.1 |
| AP-10 | **AI có giới hạn**: LLM ngoài control loop; Cortex chỉ trong *safe action set*; shield + fallback tất định | REQ-N-21; TST-AI-01/02 | ADR-021…023 |
| AP-11 | **Một ORM / một DB cho mỗi chủ sở hữu**; service không chạm DB của service khác | ADR-005; TST-INT-01/02 | ADR-005 |
| AP-12 | **Phạm vi trung thực**: “xong” = TST pass; tính năng ngoài REQ không được thêm | [07]; checklist R-REV | ADR-001; v3 §1.2 |
| AP-13 | **Quan sát được mặc định**: metrics + logs có cấu trúc + traces, `trace_id` xuyên mọi biên | REQ-N-09; [13] | ADR-032 |
| AP-14 | **Môi trường tái lập**: lockfile, pin phiên bản chính xác, không dùng tag `latest` | REQ-N-10; ADR-006/007; TST-DOC-01 | EV-007 |

### 1.4 Quy ước chung

| Hạng mục | Quy ước |
|---|---|
| Đơn vị nội bộ | SI: m, s, kg, m³, m/s, m³/s; mật độ xe PCU/km; lưu lượng PCU/h; UI hiển thị km/h, veh/h |
| Thời gian | UTC nội bộ, ISO-8601 có `Z`; hiển thị `Asia/Ho_Chi_Minh` (UTC+07:00); độ dài tính bằng giây |
| Tọa độ | Trao đổi: EPSG:4326, GeoJSON thứ tự `[lon, lat]`; tính toán: EPSG:32648 (UTM 48N) |
| Định danh | ULID cho event/run; UUID v7 cho bản ghi quan hệ **(U: thư viện sinh UUID v7 chọn ở P1)**; hash = SHA-256 hex |
| Phiên bản hợp đồng | `CV-1` cho bản phát hành đầu; thay đổi không tương thích ⇒ `CV-2` + migration ([10]) |
| Đánh số mục | `## N.`, `### N.M`; trích dẫn dạng `[01 §4.2]`, `[PLAN §3]` |

---

## 2. Bối cảnh hệ thống

### 2.1 Sơ đồ bối cảnh

```text
 ROLE-VIEWER ─┐          ┌────────────────────────── HANOI CITY OS ───────────────────────────┐
 ROLE-ANALYST ─┤  HTTPS  │  web (OS shell)  ops-console                                        │
 ROLE-PLANNER ─┼────────►│        │  REST /api/v1 + WS /ws                                     │
 ROLE-ADMIN ───┘         │        ▼                                                           │
                         │     svc-api ───── Redis Streams (hcos:bus:*) ──── svc-sim (+workers)│
                         │       │  │                                           │   │          │
                         │       │  └──► MySQL 8.4 (hcos_core: Prisma)          │   ▼          │
                         │       │                                             │  MongoDB 8.0 │
 Nguồn dữ liệu ngoài ───►│  svc-ingest ──► MySQL (hcos_ingest: Sequelize) ─────┘  + artifacts │
 (OSM, mưa, AQ, GTFS…)   │                                                                     │
                         │  svc-cortex (V0.8+): Cortex + LLM adapter  ◄── svc-sim / svc-api    │
                         └─────────────────────────────────────────────────────────────────────┘
 LLM provider (tùy chọn, ưu tiên cục bộ) ◄── svc-cortex          AI coding agents ── MCP memory/graph ([15]–[19])
```

Ranh giới tin cậy: (1) Internet ↔ `web`/`ops-console`/`svc-api` (xác thực JWT); (2) mạng nội bộ compose: `svc-ingest`, `svc-sim`, `svc-cortex`, DB, Redis **không** publish port ra host ở profile `prod-like` ([03]); (3) dữ liệu ngoài (OSM, API thời tiết…) là **untrusted input** — chỉ đi qua `svc-ingest` (allowlist domain, kiểm schema, kiểm giấy phép).

### 2.2 Tier, phase, gate

| Tier | Nội dung | Phase | Điều kiện vào |
|---|---|---|---|
| T0 | Web OS shell + elevator (JS hiện có) giữ nguyên, nhúng vào shell mới (ADR-039) | P1 | G0 |
| T1 | Mạng đường + giao thông CTM + Flood-lite + Scenario/Intervention/Metrics + UQ/Opt/Game + Metro + Calibration + AI interface | P2–P9 | G0→G4 theo [PLAN §3] |
| T2 | Điện, ngập đầy đủ (diffusive wave), không khí, DA, MPC | P10 | G2 pass (tùy chọn) |
| T3 | Cảng, logistics, không lưu, bệnh viện, vệ tinh… | – | **Không xây** (ADR-034); chỉ phụ lục công thức ở [02 §16] |

Gate tóm tắt (định nghĩa chi tiết, điều kiện đo được ở [PLAN]): **G0** nền tảng sẵn sàng (compose lên được, auth, contracts, CI, MEM-01/GRAPH-01/CTX-01/VAL-01) · **G1** vòng RE:ACT chạy đầu–cuối + replay tất định · **G2** Tier-1 đã hiệu chuẩn (GEH<5 trên ≥85 % link tập hiệu chuẩn) · **G3** AI an toàn để bật (shield + fallback + ablation pass) · **G4** Living Lab (người dùng thật + kiểm định thật).

### 2.3 Luồng đầu–cuối RE:ACT

| Bước | Hành động | Module / dịch vụ | API / sự kiện chính | Dữ liệu |
|---|---|---|---|---|
| 1 | Nạp dữ liệu thật → mô hình số (đồ thị đường, DEM, hạ tầng) | MOD-ING → MOD-DSET → MOD-NET, MOD-GEO | API-ING-01, EVT-ING-01, EVT-DSET-01 | DAT-NET-*, DAT-GEO-*, DAT-DST-01 |
| 2 | Khởi tạo trạng thái ban đầu (city init) | MOD-STATE, MOD-DEM | – | DAT-DEM-*, DAT-PRM-* |
| 3 | Người dùng dựng kịch bản, validate, publish (bất biến) | MOD-API, MOD-SCN, MOD-UISCN | API-SCN-01…07 | DAT-SCN-01/02 |
| 4 | Chạy mô phỏng (job) | svc-api → bus → svc-sim | API-RUN-01, EVT-RUN-01…03 | DAT-RUN-01 |
| 5 | Tính KPI + CI | MOD-MET, MOD-UQ | EVT-MET-01, API-RES-01/02 | DAT-MET-01…03 |
| 6 | Can thiệp (tay / tối ưu hóa / Cortex) qua shield | MOD-INT, MOD-OPT, MOD-CORTEX | API-RUN-05, EVT-INT-01/02, EVT-CRT-01…03 | DAT-INT-01/02 |
| 7 | Mô phỏng lại (branch từ checkpoint) | MOD-CLK | API-RUN-05, EVT-RUN-07 | DAT-RUN-02 |
| 8 | So sánh base vs alt, báo cáo có provenance | MOD-REP, MOD-UIDASH | API-RES-05/06 | DAT-MET-03 |

### 2.4 Tác nhân và vai trò

| ID | Vai trò | Quyền tối thiểu | Ghi chú |
|---|---|---|---|
| ROLE-VIEWER | Xem kết quả công khai, gửi citizen report (P9) | Đọc scenario đã publish, run, KPI | Mặc định khi đăng ký |
| ROLE-ANALYST | Viewer + tạo scenario/run, xem artifact | Ghi scenario (draft), run, branch | Không publish |
| ROLE-PLANNER | Analyst + publish scenario/intervention, hiệu chuẩn | Publish bất biến, tạo calibration | Duyệt trước khi dùng cho báo cáo |
| ROLE-ADMIN | Planner + quản lý người dùng, ops, flags, DLQ | Toàn quyền vận hành | ≥1 admin; thao tác được audit |
| ROLE-SERVICE | Principal máy của `svc-*` | JWT dịch vụ `aud` theo từng service, TTL ngắn | Không dùng cho người |

Vai trò của **AI coding agents** (R-ARCH, R-BE, …) và AI runtime (AI-CORTEX, AI-LLM, COUNCIL) là chủ đề của [AGENTS_RULES]; ROLE-* ở đây chỉ nói về **người dùng/dịch vụ của sản phẩm**.


---

## 3. Kiến trúc logic

### 3.1 Mô hình tầng (layer model)

```text
 L6  PRESENTATION   MOD-UIOS · UIMAP · UISCN · UIDASH · UIOPS · UI3D                    (apps/web, apps/ops-console)
 L5  PLATFORM       MOD-API · MOD-AUTH · MOD-RT (svc-api)  ·  MOD-ING (svc-ingest)
 L4  DECISION       MOD-SCN · MOD-INT · MOD-MET · MOD-OPT · MOD-GAME · MOD-CORTEX · MOD-LLM · MOD-COUNCIL
 L3  ASSURANCE      MOD-VAL (gate) · MOD-UQ · MOD-DA (T2)        ── bọc quanh L2, không bị L2 gọi ngược
 L2  DOMAIN SIM     MOD-NET · DEM · WX · HYD · IMP · TRF · TRFM · ASG · SIG · MTR · POP · [PWR · AIR (T2)]
 L1  STATE & TIME   MOD-STATE · MOD-CLK · MOD-BUS · MOD-GEO
 L0  DATA           MOD-DSET (dataset/param registry) · stores: MySQL · MongoDB · Redis · artifact volume
```

Quy tắc phụ thuộc (kiểm bằng lint, TST-CON-03):

1. L2 **chỉ** đọc/ghi qua L1 (World State) và phát/nhận sự kiện qua MOD-BUS; **không** import lẫn nhau (AP-02).
2. L4 tác động lên thế giới **chỉ** thông qua `MOD-INT` (can thiệp có kiểm soát) và `MOD-SCN` (sự kiện kịch bản). `MOD-OPT`, `MOD-GAME`, `MOD-CORTEX` chỉ **đề xuất**; không ghi World State.
3. L3 `MOD-VAL` có quyền **veto** commit (rollback); không module nào được bỏ qua VAL.
4. L5/L6 không chứa logic vật lý; `svc-api` không tính toán mô phỏng (tách tiến trình, ADR-003/037).
5. Dữ liệu chảy lên (state → KPI → UI); lệnh chảy xuống (UI → scenario/run → job → sim). Không có đường tắt UI → World State.

### 3.2 Hệ động lực hỗn hợp và vòng lặp chính

World State $\mathcal{S}$ tiến theo một **hệ động lực hỗn hợp**: dòng liên tục giữa các sự kiện và bước nhảy rời rạc tại sự kiện (ADR-016; chi tiết toán ở [02 §2]):

$$\dot{\mathcal{S}} = f(\mathcal{S}, u, t)\quad t\in(t_k,t_{k+1}),\qquad \mathcal{S}(t_k^+) = g\big(\mathcal{S}(t_k^-), e_k\big).$$

Thực thi dùng **next-event DES kết hợp tích phân đa tốc độ (multirate)** với bước đồng bộ $\Delta\tau = 60\,\mathrm{s}$; mỗi module tự chia bước con (CTM $\le 5\,\mathrm{s}$, thỏa CFL $c\,\Delta t/\Delta x \le 1$). Ghép nối giữa module theo **Lie splitting** theo thứ tự cập nhật cố định (§3.3); sai số tách bước nằm trong ngân sách sai số (`DAT-PRM-13`, [02 §12]).

```text
procedure RUN(manifest)                                     # manifest = version triple + scenario snapshot hash
  S ← LOAD_INITIAL_STATE(manifest)                          # xác minh hash dataset; lỗi ⇒ E-SIM-002
  CLK.seed(SeedSequence(manifest.seed)) ; t ← manifest.t0 ; k ← 0
  CHECKPOINT(S, k)
  while t < manifest.t_end:
      STAGE.begin(t)
      for pos in 1..16 in UPDATE_ORDER:                     # bảng §3.3
          M ← MODULE[pos]
          M.step(view = COMMITTED(S) ⊕ STAGED_BY(modules at pos' < pos), t, Δτ)
          STAGE.merge(M.writes)                             # chỉ các trường M sở hữu (AP-01) — ngược lại E-SIM-010
          QUEUE.emit(M.events)                              # thứ tự tất định: (sim_time, priority, seq)
      verdict ← VAL.check(STAGE)                            # INV-01..05
      if verdict.accept:
          S ← COMMIT(STAGE) ; k ← k+1 ; t ← t + Δτ
          CORTEX.observe(S) ; REP.tick(S) ; BUS.flush()     # pos 18–20: sau commit, không ghi state
          if k mod K_ckpt = 0: CHECKPOINT(S, k)             # K_ckpt = 600 s / Δτ
      else:
          STAGE.discard()
          if CLK.refine_count(step) < 3: CLK.halve_substep(verdict.offender) ; retry same step   # R1: rollback mức bước
          elif window_drift(VAL): RESTORE(last checkpoint) ; refine ; retry                          # R2: rollback mức checkpoint
          else: FAIL(run, E-SIM-003)
  FINALIZE(run): MET.summary(+CI) · REP.generate · artifacts manifest (SHA-256)
```

Hai mức rollback: **R1** (bỏ staging, thử lại cùng bước với bước con nhỏ gấp đôi, tối đa 3 lần) và **R2** (khôi phục checkpoint mỗi 600 s khi VAL phát hiện trôi sai số theo cửa sổ). Mọi rollback phát `EVT-RUN-08` và tăng metric `rollback_total` ([13]). Mỗi bước commit **tất định** với cùng version triple (REQ-N-01).

### 3.3 Thứ tự cập nhật và quy tắc nhìn thấy dữ liệu

**Quy tắc thấy dữ liệu (ADR-041).** Trong một bước đồng bộ, module ở vị trí *p* đọc `COMMITTED(S)` (trạng thái bước trước) **cộng** các ghi đã staged của các module có vị trí < *p* trong **cùng bước**. Phản hồi ngược (module sau → module trước) luôn **trễ đúng một bước đồng bộ**; đây là độ trễ tường minh, không phải lỗi.

| Pos | Module | Đọc chính (DAT / EVT) | Ghi chính (DAT) | Sự kiện phát |
|---|---|---|---|---|
| 1 | MOD-INT | DAT-INT-01 (hàng đợi duyệt bởi shield) | DAT-INT-02 | EVT-INT-01, EVT-INT-02 |
| 2 | MOD-SCN | DAT-SCN-02 (lịch sự kiện) | – (lịch nội bộ) | EVT-SCN-02 |
| 3 | MOD-WX | DAT-SCN-02, DAT-WX | DAT-WX-01/02 (+03–05 ở T2) | EVT-WX-01 |
| 4 | MOD-HYD | DAT-WX-01, DAT-GEO-01/02/04, DAT-PRM-06/07 | DAT-HYD-01…05 (+06–07) | EVT-HYD-01 |
| 5 | MOD-PWR (T2) | DAT-IMP, DAT-SCN | DAT-PWR-* | EVT-PWR-01/02 |
| 6 | MOD-IMP | DAT-HYD-03, EVT-HYD-01, DAT-PWR-04, DAT-PRM-08 | DAT-IMP-01/02/03 | EVT-IMP-01 |
| 7 | MOD-NET | DAT-IMP-*, EVT-INT-01, EVT-SCN-02 | DAT-NET-10/11 (động) | EVT-NET-01/02/03 |
| 8 | MOD-DEM | DAT-DEM-01…05, EVT-MTR-01, EVT-SCN-02 | DAT-DEM-02 (OD hiện thời) | – |
| 9 | MOD-ASG | DAT-NET, DAT-DEM-02, DAT-TRF-05 (trễ 1 bước) | DAT-ASG-01…04 | EVT-ASG-01 |
| 10 | MOD-SIG | DAT-TRF-04 (trễ 1 bước), DAT-INT | DAT-SIG-01…03 | – |
| 11 | MOD-TRF (+TRFM) | DAT-NET, DAT-ASG-02, DAT-SIG-03, DAT-DEM-02 | DAT-TRF-01…05 (+06) | EVT-TRF-01/02 |
| 12 | MOD-MTR (P6) | DAT-NET, DAT-DEM, DAT-PWR-04 | DAT-MTR-01…06 | EVT-MTR-01/02 |
| 13 | MOD-AIR (T2) | DAT-TRF, DAT-WX | DAT-AIR-* | EVT-AIR-01 |
| 14 | MOD-POP | DAT-TRF-03, DAT-HYD-03, DAT-MTR-06 | DAT-POP-01…05 | – |
| 15 | MOD-MET | toàn bộ staged | DAT-MET-01…03 | EVT-MET-01 |
| 16 | MOD-DA (T2) | DAT-OBS-* | hiệu chỉnh trạng thái (qua chủ sở hữu) | EVT-DA-01 |
| 17 | MOD-VAL | staged + residuals | DAT-VAL-01…03 | EVT-VAL-01/02 |
| 18 | MOD-CORTEX | COMMITTED(S) + DAT-MET | – (đề xuất vào hàng đợi INT bước sau) | EVT-CRT-01/02/03 |
| 19 | MOD-REP | COMMITTED(S) | – (artifact) | EVT-REP-01 |
| 20 | MOD-BUS flush | hàng đợi sự kiện ngoại | – | xuất bản Redis Streams |

Ghi chú: (a) “ghi” luôn là **staged** đến khi VAL chấp nhận; (b) pos 18–20 chạy **sau commit** nên không thể làm hỏng trạng thái; (c) `MOD-DA` chỉ tồn tại ở T2 và **không** ghi trực tiếp vào trường của module khác — nó gửi hiệu chỉnh tới chủ sở hữu trường (AP-01).

### 3.4 Bản đồ ghép nối (coupling map)

| # | Từ → Đến | Kênh | Ý nghĩa mô hình | Độ trễ |
|---|---|---|---|---|
| C1 | WX → HYD | DAT-WX-01 | mưa → dòng chảy mặt (SCS-CN) | 0 bước |
| C2 | HYD → IMP | DAT-HYD-03, EVT-HYD-01 | độ sâu ngập → hệ số năng lực/tốc độ | 0 |
| C3 | IMP → NET | EVT-IMP-01 | năng lực hiệu dụng, đóng đường khi không qua được | 0 |
| C4 | NET → ASG | EVT-NET-01/02/03 | topology/chi phí đổi → tính lại tuyến | 0 |
| C5 | ASG → TRF | DAT-ASG-02 | tỉ lệ chia luồng theo tuyến | 0 |
| C6 | TRF → ASG | DAT-TRF-05 (chi phí cạnh) | cân bằng người dùng (Wardrop) | **1 bước** |
| C7 | TRF ⇄ SIG | DAT-TRF-04 / DAT-SIG-03 | hàng đợi ↔ pha đèn | **1 bước** |
| C8 | MTR → DEM → TRF | EVT-MTR-01 → DAT-DEM-02 | metro gián đoạn → dịch chuyển phương thức → nhu cầu đường | 0/1 |
| C9 | TRF/HYD → POP | DAT-TRF-03, DAT-HYD-03 | tiếp cận bệnh viện, belief state | 0 |
| C10 | INT/SCN → NET/SIG/HYD/DEM/WX | EVT-INT-01, EVT-SCN-02 | can thiệp & sự kiện kịch bản | 0 |
| C11 | CORTEX → INT | EVT-CRT-01 | đề xuất qua shield; áp dụng bước sau | **1 bước** |
| C12 | VAL → CLK | EVT-VAL-01, EVT-RUN-08 | veto/rollback | 0 |
| C13 | PWR → IMP/SIG/MTR (T2) | EVT-PWR-01/02 | mất điện → đèn tín hiệu, metro | 0 |
| C14 | TRF → AIR (T2) | VSP → phát thải | nguồn phát thải đường bộ | 0 |

### 3.5 Level-of-Detail (LOD) và vùng tiêu điểm

Mặc định **macro** (CTM theo ô) cho toàn mạng (ADR-017). **Micro** (IDM + MOBIL, `MOD-TRFM`) chỉ bật trong *focus zone* do kịch bản hoặc UI chỉ định, kèm *budget* cứng: số xe vi mô đồng thời tối đa là **ngân sách thiết kế** `micro_vehicle_cap`, giá trị khởi điểm 5 000 và **phải** được xác nhận bằng BM-SIM-01 (U: chưa đo). Giao diện macro↔micro tại biên vùng dùng so khớp thông lượng (flux matching) — chi tiết ở [02 §3]; vi phạm bảo toàn tại biên bị bắt bởi INV-01. Giao thông xe máy chiếm ưu thế ở Hà Nội **không** khớp mô hình theo làn của IDM/MOBIL: vì vậy CTM dùng năng lực theo **PCE** và toàn bộ kết quả micro được gắn nhãn “ngoài miền hợp lệ” cho tới khi qua kiểm định (ASM-13, E-SIM-012).


---

## 4. Kiến trúc triển khai (physical)

### 4.1 Danh mục dịch vụ và kho dữ liệu

Triển khai = **modular monolith theo từng service**, ranh giới logic đủ rõ để tách khi cần (§12.3). Nguồn ghi chú “MVP đừng microservices” (9feeb88c §24) được tôn trọng ở chỗ: không có service mesh, không message broker ngoài Redis, không Kubernetes; yêu cầu “Microservices” của người dùng được đáp ứng bằng **6 service có hợp đồng độc lập** (ADR-003/013/033).

| ID | Dịch vụ | Công nghệ (pin ở [03]) | Cổng | Sở hữu | Mức lộ ra |
|---|---|---|---|---|---|
| SVC-WEB | `web` | Next.js 16.4.x, React 19.3.x, Tailwind 4.3, Redux Toolkit 2.13, React Router 8.4 (client-only) | 3000 | UI OS shell | Công khai |
| SVC-OPS | `ops-console` | Next.js 16.4.x, Bootstrap 5.3.8 (react-bootstrap 2.10.x) | 3001 | UI vận hành | Công khai (ROLE-ADMIN) |
| SVC-API | `svc-api` | NestJS 12.1.x (ESM), Prisma 7.10.x + `@prisma/adapter-mariadb`, Mongoose 9.11.x, jose 6.2.x | 4000 | schema `hcos_core`, REST/WS, gateway | Công khai |
| SVC-ING | `svc-ingest` | Express 5.3, Sequelize 6.37.x, mysql2 3.24.x | 4100 | schema `hcos_ingest`, connectors | Nội bộ |
| SVC-SIM | `svc-sim` | Python 3.14, controller FastAPI (U: phiên bản), workers | 5000 | trạng thái mô phỏng, artifact | Nội bộ |
| SVC-CRT | `svc-cortex` (V0.8+) | Python 3.14, adapter LLM | 5100 | mô hình Cortex, decision log | Nội bộ |
| DB-MYSQL | `mysql` 8.4 LTS | schemas `hcos_core`, `hcos_ingest` | 3306 | dữ liệu giao dịch | Nội bộ |
| DB-MONGO | `mongo` 8.0, replica set đơn nút `rs0` | db `hcos_ts` | 27017 | chuỗi thời gian, GeoJSON, nhật ký | Nội bộ |
| DB-REDIS | `redis` 8.x | streams, pub/sub, cache | 6379 | bus | Nội bộ |
| OBS-OTEL | `otel-collector` (profile `observability`) | OTLP | 4317/4318 | – | Nội bộ |
| OBS-PROM | `prometheus` (profile) | – | 9090 | – | Nội bộ |
| OBS-GRAF | `grafana` (profile) | – | 3003 | – | Nội bộ |

Nguồn phiên bản: EV-001 (Node), EV-002 (MySQL), EV-003 (MongoDB), EV-004 (Redis), EV-005 (Python), EV-007 (gói npm). Các phiên bản **U** (FastAPI, thư viện Python, Docker/Compose) do lockfile quyết định — xem bảng pin phiên bản ở [03].

### 4.2 Ma trận giao tiếp

| # | Từ → Đến | Giao thức | Kiểu | Xác thực | Mục đích / hợp đồng |
|---|---|---|---|---|---|
| X1 | Trình duyệt → `web`/`ops-console` | HTTPS | sync | – | tải ứng dụng (không dùng Next rewrites/Server Actions — ADR-012, EV-012) |
| X2 | Trình duyệt → `svc-api` | HTTPS REST `/api/v1`, WS `/ws` (subprotocol `hcos.v1`) | sync + stream | JWT (cookie HttpOnly hoặc Bearer) | §8; CORS theo allowlist origin chính xác |
| X3 | `svc-api` → `svc-sim` | HTTP nội bộ `/internal/sim/v1` | sync | JWT dịch vụ (`aud=svc-sim`) | preflight (API-SIM-01), điều khiển (API-SIM-02), trạng thái (API-SIM-03) |
| X4 | `svc-api` → Redis stream `hcos:bus:run` | Redis Streams | async, bền | mật khẩu Redis (U) | xếp hàng job: `EVT-RUN-01` |
| X5 | `svc-sim` ← `hcos:bus:run` | XREADGROUP, nhóm `sim-workers` | async | – | nhận job at-least-once + idempotency key (ADR-011) |
| X6 | `svc-sim` → Redis Streams/Pub-Sub | XADD / PUBLISH | async | – | sự kiện bền (`hcos:bus:*`), delta thời gian thực (`hcos:rt:<run_id>`) |
| X7 | `svc-api` ← Redis | XREADGROUP nhóm `api-run-state`; SUBSCRIBE `hcos:rt:*` | async | – | cập nhật trạng thái run vào MySQL; fan-out WS |
| X8 | `svc-sim` → MongoDB | PyMongo | sync | user `sim` (quyền ghi `hcos_ts`) | ghi chuỗi thời gian kết quả + nhật ký sự kiện |
| X9 | `svc-api` → MongoDB | Mongoose | sync | user `api` (quyền đọc kết quả, ghi log kiểm toán nhẹ) | truy vấn metrics/fields |
| X10 | `svc-api` → MySQL `hcos_core` | Prisma (MariaDB adapter) | sync | user `core` | người dùng, scenario, run, audit, catalogue |
| X11 | `svc-ingest` → MySQL `hcos_ingest` | Sequelize | sync | user `ingest` | job, nguồn, lô, khóa chống trùng |
| X12 | `svc-ingest` → MongoDB/`vol_ds` | Mongoose (TS), ghi Parquet | sync | user `ingest` | quan trắc đã chuẩn hóa + tập dữ liệu có manifest |
| X13 | `svc-api` → `svc-ingest` | HTTP nội bộ | sync | JWT dịch vụ (`aud=svc-ingest`) | gateway `/api/v1/ingest/**` (API-ING-01…04) |
| X14 | `svc-ingest` → Internet | HTTPS | sync | token nguồn | **chỉ** domain trong allowlist & giấy phép cho phép (ADR-030, E-ING-003) |
| X15 | `svc-sim` → `svc-cortex` | HTTP nội bộ API-CRT-01 | sync, có timeout | JWT dịch vụ | đề xuất hành động mỗi bước đồng bộ; timeout ⇒ fallback tất định |
| X16 | `svc-api` → `svc-cortex` | HTTP nội bộ API-CRT-02/03 | sync | JWT dịch vụ | parse kịch bản NL; tra cứu decision |
| X17 | `svc-cortex` → LLM provider | HTTP/IPC cục bộ ưu tiên | sync | khóa nhà cung cấp (nếu có) | **ngoài** control loop (ADR-021); nội dung gửi đi phải qua bộ lọc PII ([AGENTS_RULES]) |
| X18 | mọi service → `otel-collector` | OTLP | async | – | traces + metrics + logs ([13]) |

### 4.3 Topology Docker Compose

| Hạng mục | Quy định |
|---|---|
| Tệp | `infra/compose/compose.yaml` (+ `compose.observability.yaml`, `compose.legacy.yaml` qua `profiles`) — Compose/Docker version **U** (ghi vào EV khi đo) |
| Mạng | `net_front` (web, ops-console, svc-api) · `net_back` (svc-api, svc-ingest, svc-sim, svc-cortex, redis) · `net_data` (svc-*, mysql, mongo, redis). DB **không** nằm trong `net_front`. |
| Volume bền | `mysql_data`, `mongo_data`, `redis_data` |
| Volume dữ liệu dùng chung (phân quyền theo chiều ghi) | `vol_ds` (ingest **rw**; sim, api **ro**) · `vol_scn` (api **rw**; sim **ro**) · `vol_art` (sim **rw**; api **ro**) |
| Healthcheck | mọi service có `healthz` (sống) và `readyz` (sẵn sàng phụ thuộc); `depends_on` dùng điều kiện *healthy* |
| Profiles | mặc định = lõi; `observability` (otel, prometheus, grafana); `legacy` (backend Python/SQLite của Tier-0, ADR-039) |
| Mongo | khởi tạo replica set đơn nút `rs0` bằng một job init tách biệt (cần cho transaction/change streams — U: có dùng change streams hay không, quyết ở [03]) |
| Bí mật | `.env` không commit; ở `prod-like` dùng Docker secrets (`/run/secrets/*`); **cấm** secret trong image/layer/log |
| Giới hạn tài nguyên | `mem_limit`/`cpus` mỗi service theo bảng ngân sách ở [13] |

### 4.4 Mô hình tiến trình của `svc-sim`

```text
 svc-sim container
 ┌──────────────────────────────────────────────────────────────────────────────────────────────┐
 │ controller (FastAPI, async, 1 process)                                                       │
 │   • nhận API-SIM-01/02/03     • tiêu thụ hcos:bus:run → phân công worker                     │
 │   • giám sát heartbeat (5 s) → E-SIM-013, requeue tối đa 2 lần, resume từ checkpoint gần nhất│
 └───────────────┬──────────────────────────────────────────────────────────────────────────────┘
                 │ spawn (multiprocessing "spawn"; không chia sẻ bộ nhớ giữa các run)
     ┌───────────┴───────────┬───────────────────────┐
  worker-1 (1 run)      worker-2 (1 run)  …     worker-N     N = min(CPU_cores−1, cấu hình)
  OMP/MKL/OPENBLAS_NUM_THREADS=1 · numpy.random.Generator theo SeedSequence.spawn
```

Quy tắc (ADR-042): **một run = một tiến trình đơn luồng tất định**; mở rộng bằng cách thêm worker (REQ-N-16), không bằng đa luồng trong run. Mỗi worker có trần RAM (REQ-N-17); vượt trần ⇒ run `failed` với E-SIM-007 và checkpoint cuối được giữ.

### 4.5 Cấu hình và môi trường

| Môi trường | Mục đích | Khác biệt chính |
|---|---|---|
| `dev` | phát triển cục bộ | hot-reload, cổng mở ra host, dữ liệu mẫu nhỏ (SCN-010) |
| `test` | chạy TST tự động | DB tạm (tmpfs), seed cố định, mạng ngoài bị chặn |
| `ci` | CI | như test + quét phụ thuộc/secret (TST-SEC-05/06) |
| `prod-like` | thử nghiệm gần thật | chỉ `web`, `ops-console`, `svc-api` ra ngoài; secrets; observability bật |

Thứ tự ưu tiên cấu hình: biến môi trường > `.env` (không commit) > mặc định trong code. Cấu hình **PHẢI** được kiểm tra schema khi khởi động (NestJS `ConfigModule` + Standard Schema — EV-009; Python: pydantic-settings, U); thiếu/sai ⇒ dịch vụ **không khởi động** (fail-fast), không dùng giá trị ngầm định cho secret. Bảng biến môi trường đầy đủ ở [03].

---

## 5. Danh mục module (MOD)

Bảng định nghĩa duy nhất các `MOD-*`. “Sở hữu DAT” = các trường mà module là **chủ ghi duy nhất** ([08]); hợp đồng I/O chi tiết ở [10].

| ID | Tên / trách nhiệm | Service · ngôn ngữ | Tier · Phase | Sở hữu DAT | REQ chính |
|---|---|---|---|---|---|
| MOD-STATE | World State: lưu trữ trường, staging, snapshot, kiểm quyền ghi | svc-sim · Py | T1 · P2 | (thực thi registry sở hữu) | REQ-F-08 |
| MOD-CLK | Đồng hồ, hàng đợi DES, bước đồng bộ, checkpoint, rollback, replay/branch | svc-sim · Py | T1 · P2 | DAT-RUN-02 | REQ-F-09, REQ-F-21, REQ-F-22 |
| MOD-BUS | Adapter bus: hàng đợi nội bộ tất định + client Redis Streams | svc-sim · Py | T1 · P2 | – | REQ-F-23 |
| MOD-GEO | CRS, chỉ mục không gian, nạp lớp tĩnh | svc-sim · Py | T1 · P2 | DAT-GEO-01…05 | REQ-F-07 |
| MOD-NET | Đồ thị đường, trạng thái cạnh/nút động | svc-sim · Py | T1 · P2 | DAT-NET-01…13 | REQ-F-07 |
| MOD-DEM | Nhu cầu OD, hồ sơ thời gian, cơ cấu phương tiện (PCE) | svc-sim · Py | T1 · P2 | DAT-DEM-01…05 | REQ-F-10 |
| MOD-WX | Cưỡng bức khí tượng (mưa thiết kế/quan trắc) | svc-sim · Py | T1 · P3 | DAT-WX-01…05 | REQ-F-13 |
| MOD-HYD | Thủy văn Flood-lite (SCS-CN + độ sâu); diffusive wave ở T2 | svc-sim · Py | T1 · P3 | DAT-HYD-01…07 | REQ-F-13 |
| MOD-IMP | Ánh xạ tác động ngập/điện → năng lực & tốc độ cạnh | svc-sim · Py | T1 · P3 | DAT-IMP-01…03 | REQ-F-14 |
| MOD-TRF | Giao thông vĩ mô CTM | svc-sim · Py | T1 · P2 | DAT-TRF-01…05 | REQ-F-10 |
| MOD-TRFM | Giao thông vi mô IDM + MOBIL (vùng tiêu điểm) | svc-sim · Py | T1 · P6 | DAT-TRF-06 | REQ-F-10 |
| MOD-ASG | Phân bổ luồng (Wardrop, MSA/Frank–Wolfe) | svc-sim · Py | T1 · P2 | DAT-ASG-01…04 | REQ-F-11 |
| MOD-SIG | Điều khiển tín hiệu (cố định/Webster; max-pressure tùy chọn) | svc-sim · Py | T1 · P2 | DAT-SIG-01…03 | REQ-F-12 |
| MOD-MET | KPI, tổng hợp, so sánh | svc-sim · Py | T1 · P4 | DAT-MET-01…03 | REQ-F-19 |
| MOD-PWR | Lưới điện (DC power flow, N-1) | svc-sim · Py | T2 · P10 | DAT-PWR-01…04 | REQ-F-44 |
| MOD-AIR | Chất lượng không khí (plume, AQI) | svc-sim · Py | T2 · P10 | DAT-AIR-01…03 | REQ-F-44 |
| MOD-POP | Dân số tổng hợp, lịch hoạt động, belief state | svc-sim · Py | T1 · P6 | DAT-POP-01…05 | REQ-F-29 |
| MOD-MTR | Metro: headway, dwell, hàng đợi sân ga, gián đoạn | svc-sim · Py | T1 · P6 | DAT-MTR-01…06 | REQ-F-29 |
| MOD-SCN | Biên dịch kịch bản, lịch sự kiện, immutability | svc-sim · Py (+ validator TS ở svc-api) | T1 · P4 | DAT-SCN-01/02 | REQ-F-15, REQ-F-16 |
| MOD-INT | Can thiệp + **shield** (giới hạn an toàn) | svc-sim · Py | T1 · P4 | DAT-INT-01/02 | REQ-F-17, REQ-F-18 |
| MOD-OPT | Tối ưu hóa: can thiệp (ε-constraint, NSGA-II) và hiệu chuẩn tham số; MPC ở T2 | svc-sim · Py | T1 · P5 (hiệu chuẩn P6) | – | REQ-F-27, REQ-F-30 |
| MOD-GAME | Lý thuyết trò chơi (UE vs SO, PoA, động, Stackelberg) | svc-sim · Py | T1 · P5 | – | REQ-F-28 |
| MOD-DA | Đồng hóa dữ liệu (EnKF/PF) | svc-sim · Py | T2 · P10 | – | REQ-F-44 |
| MOD-UQ | Tập chạy, CI, độ nhạy (Morris/Sobol) | svc-sim · Py | T1 · P5 | – | REQ-F-25, REQ-F-26 |
| MOD-VAL | Cổng bất biến, ước lượng sai số, điểm tin cậy, so sánh với quan trắc | svc-sim · Py | T1 · P2 (+P6, P7) | DAT-VAL-01…03 | REQ-F-31, REQ-F-35, REQ-F-36 |
| MOD-REP | Báo cáo có provenance | svc-sim · Py | T1 · P4 | – (artifact) | REQ-F-24 |
| MOD-DSET | Registry dataset & tham số (bộ tham số có phiên bản); xác minh hash | svc-sim · Py | T1 · P1 | DAT-DST-01, DAT-PRM-01…15 | REQ-F-05, REQ-F-30 |
| MOD-CORTEX | Bộ điều khiển cổng-đồ-thị trên tập hành động an toàn | svc-cortex · Py | T1/2 · P7 | – | REQ-F-33, REQ-F-34 |
| MOD-COUNCIL | AI Council (Proposer/Physicist/Adversary/Auditor/Verifier) — **dev/ops-time** | `tools/council` · Py | T1/2 · P7 | – | REQ-F-34 |
| MOD-LLM | Adapter LLM: parse kịch bản, giải thích (ngoài control loop) | svc-cortex · Py | T1/2 · P7 | – | REQ-F-32 |
| MOD-API | Controller REST, dịch vụ miền, gateway | svc-api · TS | T1 · P1 | bảng `hcos_core` | REQ-F-04, REQ-F-20 |
| MOD-AUTH | Xác thực/ủy quyền: JWT, refresh, RBAC, audit đăng nhập | svc-api · TS | T1 · P1 | bảng người dùng/token | REQ-F-01, REQ-F-02, REQ-F-03 |
| MOD-RT | Cổng WebSocket, fan-out delta, giới hạn tốc độ | svc-api · TS | T1 · P4 | – | REQ-F-23 |
| MOD-ING | Connector, chuẩn hóa, kiểm giấy phép, ghi quan trắc, nhận citizen report (P9) | svc-ingest · TS | T1 · P1 (+P9) | DAT-OBS-01…07 | REQ-F-06, REQ-F-42 |
| MOD-UIOS | OS shell: window manager, app launcher, cầu nối Tier-0 | web · TS/React | T0/T1 · P1 | – | REQ-F-37 |
| MOD-UIMAP | Bản đồ 2D (lớp mạng, tắc nghẽn, ngập) | web · TS/React | T1 · P2–P4 | – | REQ-F-38 |
| MOD-UISCN | Trình dựng kịch bản + biên tập can thiệp | web · TS/React | T1 · P4 | – | REQ-F-39 |
| MOD-UIDASH | Dashboard KPI + so sánh | web · TS/React | T1 · P4 | – | REQ-F-40 |
| MOD-UIOPS | Ops console | ops-console · TS/React | T1 · P1 | – | REQ-F-43 |
| MOD-UI3D | Hiển thị 3D | web · TS/React | T1 · P8 | – | REQ-F-41 |


---

## 6. World State và kiến trúc dữ liệu

### 6.1 Quyền sở hữu trường (single writer)

World State là tập các **trường (field)** có định danh `DAT-*` ([08]). Mỗi trường có **đúng một module chủ ghi**; module khác chỉ đọc. Registry sở hữu là dữ liệu máy-đọc (`packages/contracts/ownership.json`, sinh từ [08]) và được `MOD-STATE` thực thi lúc chạy: ghi sai chủ ⇒ `E-SIM-010` (đồng thời là vi phạm INV-14).

| Họ trường | Chủ ghi | Nơi lưu bền (khi kết thúc bước/run) | Nhịp ghi |
|---|---|---|---|
| DAT-NET (đồ thị, thuộc tính tĩnh) | MOD-NET | `vol_ds` (Parquet+GraphML, `graph.version` = hash) | nạp 1 lần/run |
| DAT-NET-10/11 (động) | MOD-NET | Mongo `ts_field_edge` | mỗi bước đồng bộ khi đổi |
| DAT-GEO, DAT-DEM-01/03/04 (tĩnh) | MOD-GEO, MOD-DEM | `vol_ds` | nạp 1 lần |
| DAT-DEM-02/05 (OD hiện thời, hệ số kịch bản) | MOD-DEM | Mongo `ts_field_od` (lấy mẫu) | mỗi bước |
| DAT-WX, DAT-HYD, DAT-IMP | MOD-WX, HYD, IMP | Mongo `ts_field_*` | mỗi bước (rain: 300 s) |
| DAT-TRF, DAT-ASG, DAT-SIG | MOD-TRF/TRFM, ASG, SIG | Mongo `ts_field_edge` / artifact | mỗi bước (ASG: 300 s) |
| DAT-MTR, DAT-POP, DAT-PWR, DAT-AIR | tương ứng | Mongo / artifact | mỗi bước |
| DAT-MET, DAT-VAL | MOD-MET, MOD-VAL | Mongo `ts_kpi`, `ts_valid` | mỗi 60 s |
| DAT-SCN, DAT-INT | MOD-SCN, MOD-INT | MySQL `hcos_core` (định nghĩa) + `vol_scn` (snapshot) + Mongo (nhật ký) | khi tạo/áp dụng |
| DAT-RUN | MOD-CLK / svc-api | MySQL (manifest) + `vol_art` (checkpoint) | mỗi checkpoint |
| DAT-OBS | MOD-ING | Mongo `obs_*` | theo lô ingest |
| DAT-PRM, DAT-DST | MOD-DSET | MySQL `hcos_core.datasets` (catalogue) + `manifests/` | khi đăng ký |

### 6.2 Staging, commit, snapshot

1. Mỗi bước đồng bộ mở một **vùng staging** (copy-on-write theo trường). Module ghi vào staging; đọc theo quy tắc nhìn thấy ở §3.3.
2. `MOD-VAL` kiểm INV-01…05 trên staging. **Accept** ⇒ commit nguyên tử toàn bộ staging thành `COMMITTED(S)`; **reject** ⇒ bỏ staging, không có ghi bán phần.
3. Sau commit, `MOD-STATE` cập nhật **băm trạng thái** (SHA-256 trên các mảng đã chuẩn hóa thứ tự byte) và chuỗi băm `h_k = H(h_{k−1} ‖ state_k)`. Chuỗi này là cơ sở của tái lập (TST-DET-01/03) và của so khớp replay.
4. Checkpoint (600 s) lưu toàn bộ trạng thái + trạng thái RNG + hàng đợi sự kiện; **đủ** để tiếp tục đúng từng bit (DET-03).

### 6.3 Mô hình trường có thời gian, hợp nhất quan trắc, belief state

**Trường có nguồn gốc.** Mọi đại lượng ngoại sinh/quan trắc là chuỗi $\{(v, t_{\text{from}}, t_{\text{to}}, \text{source}, \sigma)\}$ (v3 §2.1). Với trạng thái mô phỏng, khoảng hiệu lực là một bước đồng bộ và `source = "simulation"` (σ lấy từ ước lượng của VAL/UQ). Khi có nhiều nguồn cho cùng một đại lượng, hợp nhất theo trọng số nghịch đảo phương sai:

$$\hat{x}=\frac{\sum_i x_i/\sigma_i^{2}}{\sum_i 1/\sigma_i^{2}},\qquad \sigma_{\text{comb}}^{2}=\Big(\sum_i \sigma_i^{-2}\Big)^{-1}.$$

```text
 nguồn chính thức ─┐
 báo cáo công dân ─┼─► svc-ingest (allowlist, schema, giấy phép) ─► Redis Streams ─► gán σ theo lớp nguồn
 dự báo/prior của sim ┘                                                         ─► hợp nhất nghịch-đảo-phương-sai
                                                                                 ─► ghi DAT-OBS (+σ_comb) ─► sự kiện nếu |Δ| > ngưỡng
```

Bảng σ theo lớp nguồn (`DAT-PRM-14`) là **tham số hiệu chuẩn**, không phải hằng số: giá trị khởi điểm do R-DATA đề xuất kèm nguồn; **không** số nào vào hệ thống nếu thiếu nguồn (E-DAT-005).

**Belief state.** Tác tử hành động theo $\hat{\mathcal{S}}_i(t)\neq\mathcal{S}(t)$; tỉ lệ dân số đã biết tin theo mô hình SI $\dot I=\beta I(1-I)$, $I\in[0,1]$ (v3 §2.3; Kermack–McKendrick/Daley–Kendall). **Quyết định thực thi (ADR-043):** ở MVP, belief được áp dụng ở **mức cohort** — mỗi cặp (zone gốc, lớp thông tin) chia nhu cầu thành *informed* (phân bổ theo chi phí hiện thời) và *uninformed* (theo chi phí trước sự kiện) với tỉ lệ $I_c(t)$; chỉ vùng tiêu điểm vi mô mới dùng belief theo từng tác tử. Cách này giữ chi phí $O(\#\text{cohort})$ thay vì $O(\#\text{agent})$ và tái hiện hai pha tắc nghẽn (chưa biết → đã biết). Công thức và tham số ở [02 §3], [02 §15].

### 6.4 Kho dữ liệu và “một ORM cho mỗi chủ”

| Kho | Chủ sở hữu | ORM / driver (ADR-005) | Nội dung logic | Cấm |
|---|---|---|---|---|
| MySQL `hcos_core` | `svc-api` | **Prisma 7.10.x** + `@prisma/adapter-mariadb` | `users`, `refresh_token_families`, `refresh_tokens` (chỉ hash), `scenarios`, `scenario_versions`, `interventions`, `runs`, `run_branches`, `calibrations`, `datasets` (catalogue), `audit_log`, `feature_flags`, `idempotency_keys` | `svc-sim`/`svc-ingest` truy cập trực tiếp (ADR-038) |
| MySQL `hcos_ingest` | `svc-ingest` | **Sequelize 6.37.x** + mysql2 | `sources`, `source_licences`, `ingest_jobs`, `ingest_batches`, `dedupe_keys`, `schema_fingerprints` | Prisma/Mongoose truy cập |
| MongoDB `hcos_ts` | ghi: `svc-sim`, `svc-ingest`; đọc: `svc-api` | **Mongoose 9.11.x** (TS), **PyMongo** (Py) — Prisma **không bao giờ** | time-series: `ts_field_edge`, `ts_field_od`, `ts_kpi`, `ts_valid`, `obs_traffic`, `obs_rain`, `obs_water_level`, `obs_aq`, `obs_metro`; thường: `run_events`, `cortex_decisions`, `citizen_reports`, `geo_features`, `app_logs` | 2dsphere/TTL trên time-series (U, EV-003): không dùng — dữ liệu không gian nằm ở collection thường |
| Redis | tất cả (qua MOD-BUS/RT) | client Redis (U: `ioredis` vs `redis`, chốt ở P1-BUS-01) | streams, pub/sub, cache, khóa idempotency | lưu dữ liệu nghiệp vụ lâu dài |
| Artifact volumes | `vol_ds`, `vol_scn`, `vol_art` | tệp + `manifest.json` | Parquet/GraphML/checkpoint/snapshot/report | sửa tệp sau khi ghi (bất biến) |

Lý do cặp lựa chọn: MySQL cho dữ liệu giao dịch quan hệ có ràng buộc (người dùng, scenario, run); MongoDB cho chuỗi thời gian khối lượng lớn và tài liệu GeoJSON; **không** dùng PostgreSQL/PostGIS/TimescaleDB ở MVP (ADR-004, thay thế đề xuất v3) — đánh đổi chấp nhận: truy vấn không gian phức tạp nằm ở `geo_features` (2dsphere) và tiền xử lý trong Python (Shapely/GeoPandas, U); **BM-DB-01** quyết định có cần đổi hay không, kèm ngưỡng ở [13].

### 6.5 Kho artifact và vòng đời dữ liệu

| Khu vực | Đường dẫn | Ghi bởi | Định danh | Bất biến |
|---|---|---|---|---|
| Dataset | `vol_ds/<dataset_id>/{data/*.parquet, manifest.json}` | svc-ingest | `dataset_id` (ULID) + SHA-256 từng tệp | có |
| Scenario snapshot | `vol_scn/<sha256>.json` | svc-api | **content-addressed** | có |
| Run | `vol_art/<run_id>/{manifest.json, checkpoints/, fields/, report/}` | svc-sim | `run_id` (ULID) | có (sau `completed`) |
| Manifest tham số/mô hình | `manifests/{datasets,params,models}/*.json` (git) | người/agent qua PR | tên + hash | có (version) |

Vòng đời dữ liệu: `raw` (nguyên trạng, theo giấy phép) → `interim` (làm sạch, chuẩn đơn vị/CRS/UTC) → `processed` (sẵn sàng cho sim, có hash) → `artifacts` (kết quả run). Mỗi biến đổi ghi (hash đầu vào, phiên bản công cụ, tham số) vào bản ghi dataset (DAT-DST-01) để truy vết ngược KPI → dữ liệu (REQ-N-22). Chính sách lưu giữ/xóa ở [03] và [13].

---

## 7. Kiến trúc Event Bus

### 7.1 Hai bus

| Bus | Phạm vi | Công nghệ | Bảo đảm |
|---|---|---|---|
| **Nội bộ** | trong một run của `svc-sim` | hàng đợi trong tiến trình (`MOD-BUS`) | tất định: thứ tự `(sim_time, priority, seq)`; giao theo quy tắc nhìn thấy §3.3; không mất, không trùng |
| **Ngoại** | giữa các service | Redis Streams (bền) + Pub/Sub (tạm thời) | at-least-once, idempotent, có DLQ (ADR-011) |

### 7.2 Phong bì sự kiện (envelope)

Mọi sự kiện ngoại mang: `event_id` (ULID), `type` (`<domain>.<noun>.<verb>.v1`), `version`, `run_id` (nếu có), `sim_time_s`, `wall_time` (UTC), `producer`, `causation_id`, `correlation_id`, `idempotency_key`, `payload`. Danh mục sự kiện và schema payload: [10] (EVT-*). Payload **PHẢI** mang đơn vị trong tên trường (ví dụ `depth_m`, `flow_pcu_h`).

### 7.3 Topology stream

| Stream / kênh | Producer → consumer (nhóm) | Nội dung | Ghi chú |
|---|---|---|---|
| `hcos:bus:run` | svc-api → `sim-workers`; svc-sim → `api-run-state` | EVT-RUN-* | hàng đợi job + vòng đời run |
| `hcos:bus:scn` | svc-api → audit | EVT-SCN-01 | kiểm toán |
| `hcos:bus:sim` | svc-sim → `api-audit`, `cortex` | EVT-MET-01, EVT-VAL-*, EVT-INT-*, EVT-REP-01, EVT-CRT-* | tập con sự kiện miền đáng kể |
| `hcos:bus:ingest` | svc-ingest → MOD-DSET, ops | EVT-ING-*, EVT-DSET-01 | |
| `hcos:bus:ops` | nhiều → ops | cảnh báo vận hành | |
| `hcos:dlq:<domain>` | tự động | thư chết | phát lại bằng API-OPS-03 |
| `hcos:rt:<run_id>` (Pub/Sub) | svc-sim → svc-api (RT) | delta trạng thái, tiến độ | **không bền**; mất kết nối ⇒ client xin snapshot |

Sự kiện miền tần suất cao (`wx.*`, `hyd.*`, `imp.*`, `net.*`, `trf.*`, `asg.*`, `mtr.*`) **chỉ** lưu thông trong bus nội bộ; một bản **lấy mẫu/gộp** được ghi vào `run_events` phục vụ audit/replay (tỷ lệ lấy mẫu ở [03]).

### 7.4 Ngữ nghĩa phân phối

| Chủ đề | Quy tắc |
|---|---|
| Phân phối | at-least-once; consumer **PHẢI** idempotent theo `idempotency_key` (bảng khóa đã xử lý có TTL) |
| Xác nhận | `XACK` **sau** khi tác dụng phụ đã commit; crash trước ACK ⇒ giao lại |
| Thử lại | tối đa 5 lần giao, lùi theo cấp số nhân 1 s → 16 s; quá hạn ⇒ DLQ kèm lý do + `E-*` |
| Thứ tự | bảo đảm theo ID stream; xử lý tuần tự theo `run_id` (khóa theo run); thứ tự **nghiệp vụ** của mô phỏng do bus nội bộ bảo đảm |
| Tiến độ | `run.job.progressed.v1` ≤ 1 sự kiện/s/run |
| Delta WS | gộp lô ≤ 2 Hz; consumer chậm ⇒ bỏ delta cũ, gửi `resync` kèm snapshot |
| Tiến hóa schema | thêm trường tùy chọn trong cùng `v1`; thay đổi phá vỡ ⇒ `v2`, phát kép ≥ 1 phase, TST-CON-04 |


---

## 8. Kiến trúc API

### 8.1 Quy ước chung

| Hạng mục | Quy định |
|---|---|
| Base path | `/api/v1` (trừ các endpoint ghi “no prefix”); thay đổi phá vỡ ⇒ `/api/v2` (CV-2) |
| Hợp đồng | OpenAPI 3.x trong `packages/contracts/openapi/` là **nguồn sự thật**; `shared-types` sinh từ đó (AP-03); lệch hợp đồng ⇒ TST-CON-01 đỏ |
| Định dạng | JSON UTF-8; phong bì thành công `{data, meta}`; lỗi theo problem+json (RFC 9457) `{type,title,status,code,detail,trace_id,errors[]}`, `code` ∈ E-* ([03]) |
| Phân trang | cursor (`?cursor=&limit=`; mặc định 50, tối đa 200); không dùng offset cho bảng lớn |
| Idempotency | header `Idempotency-Key` bắt buộc cho POST tạo mới (scenario, run, calibration, ingest job); lưu 24 h cùng băm yêu cầu; trùng khóa khác nội dung ⇒ `E-API-004` |
| Xác thực | `Authorization: Bearer <access JWT>` (client không phải trình duyệt) hoặc cookie HttpOnly (trình duyệt) + header `X-CSRF-Token` cho phương thức thay đổi trạng thái |
| Đơn vị | tên trường mang đơn vị (`depth_m`, `flow_pcu_h`); thời gian ISO-8601 `Z`; UI mới đổi sang km/h, giờ địa phương |
| Giới hạn tốc độ | trả `RateLimit-*` + `Retry-After`; mặc định (điều chỉnh ở [03]): auth công khai 10/phút/IP; người dùng đã xác thực 120/phút; tạo run 10/giờ/người |
| Trace | mọi response có `traceparent`/`trace_id`; mọi log dùng cùng id (AP-13) |
| Tính tiền định | các endpoint đọc kết quả của run `completed` trả cùng nội dung + `ETag` = hash artifact; `Cache-Control: immutable` |

**Vòng đời tài nguyên.** Scenario: `draft → validated → published → archived` (phiên bản `published` **bất biến**; sửa = tạo phiên bản draft mới). Run: `queued → starting → running ⇄ paused → completed | failed | cancelled` (+ cờ `degraded` khi có rollback R2 hoặc Cortex fallback). Chuyển trạng thái ngoài sơ đồ ⇒ `E-API-003`.

### 8.2 Danh mục API (định nghĩa duy nhất)

Vai trò tối thiểu: `public`, `viewer`, `analyst`, `planner`, `admin`, `service`, `internal` (chỉ mạng nội bộ). Phase là phase mà endpoint **phải** hoạt động ([PLAN]).

| ID | Phương thức · đường dẫn | Vai trò tối thiểu | Phase | Mục đích · lỗi tiêu biểu |
|---|---|---|---|---|
| API-AUTH-01 | POST `/auth/register` | public | P1 | tạo tài khoản ROLE-VIEWER; E-API-001, E-AUTH-006 |
| API-AUTH-02 | POST `/auth/login` | public | P1 | cấp access (15 phút) + refresh (7 ngày); E-AUTH-001, E-AUTH-006 |
| API-AUTH-03 | POST `/auth/refresh` | cookie | P1 | xoay refresh; tái dùng token cũ ⇒ thu hồi cả họ (E-AUTH-004) |
| API-AUTH-04 | POST `/auth/logout` | any auth | P1 | thu hồi họ refresh hiện tại |
| API-AUTH-05 | GET `/.well-known/jwks.json` (no prefix) | public | P1 | khóa công khai ES256 theo `kid` |
| API-AUTH-06 | GET `/auth/me` | any auth | P1 | hồ sơ + vai trò |
| API-USR-01 | GET `/users` | admin | P1 | danh sách người dùng |
| API-USR-02 | PATCH `/users/{userId}/role` | admin | P1 | đổi vai trò (ghi audit); E-AUTH-005 |
| API-SCN-01 | POST `/scenarios` | analyst | P4 | tạo bản nháp từ JSON; E-API-001, E-SIM-001 |
| API-SCN-02 | GET `/scenarios` | viewer | P4 | liệt kê (viewer: chỉ `published`) |
| API-SCN-03 | GET `/scenarios/{scenarioId}` | viewer | P4 | chi tiết một phiên bản |
| API-SCN-04 | PUT `/scenarios/{scenarioId}` | analyst | P4 | tạo phiên bản nháp mới; stale ⇒ E-API-003 |
| API-SCN-05 | DELETE `/scenarios/{scenarioId}` | analyst | P4 | lưu trữ (archive), không xóa cứng |
| API-SCN-06 | POST `/scenarios/{scenarioId}/validate` | analyst | P4 | kiểm schema + ngữ nghĩa (đơn vị, khoảng giá trị, tham chiếu dataset) |
| API-SCN-07 | POST `/scenarios/{scenarioId}/publish` | planner | P4 | bất biến hóa + ghi snapshot `vol_scn/<sha256>.json` |
| API-SCN-08 | POST `/scenarios/parse-text` | analyst | P7 | NL → bản nháp JSON qua MOD-LLM; **bắt buộc người xác nhận** (E-API-010 khi chưa bật) |
| API-SCN-09 | POST `/scenarios/{scenarioId}/clone` | analyst | P4 | nhân bản thành nháp |
| API-INT-01 | GET `/interventions/catalog` | viewer | P4 | danh mục can thiệp + giới hạn shield |
| API-RUN-01 | POST `/runs` | analyst | P4 | tạo run từ scenario đã publish (+seed, tùy chọn); 202; E-SIM-002, E-SIM-007 |
| API-RUN-02 | GET `/runs` | viewer | P4 | liệt kê run |
| API-RUN-03 | GET `/runs/{runId}` | viewer | P4 | chi tiết + trạng thái + version triple |
| API-RUN-04 | POST `/runs/{runId}/cancel` | analyst (chủ run) / planner | P4 | hủy; phát EVT-RUN-06 |
| API-RUN-05 | POST `/runs/{runId}/branches` | analyst | P4 | nhánh từ checkpoint kèm can thiệp (what-if) |
| API-RUN-06 | POST `/runs/{runId}/replay` | analyst | P4 | phát lại tất định, so chuỗi băm; E-SIM-009 nếu lệch |
| API-RES-01 | GET `/runs/{runId}/metrics` | viewer | P4 | chuỗi KPI-01…15 |
| API-RES-02 | GET `/runs/{runId}/summary` | viewer | P4 | tóm tắt KPI + khoảng tin cậy + điểm tin cậy |
| API-RES-03 | GET `/runs/{runId}/fields/{fieldName}` | viewer | P4 | lát cắt trường theo thời gian/bbox (đơn vị trong tên trường) |
| API-RES-04 | GET `/runs/{runId}/events` | viewer | P4 | nhật ký sự kiện (phân trang cursor) |
| API-RES-05 | GET `/runs/{runId}/report` | viewer | P4 | báo cáo + provenance |
| API-RES-06 | GET `/runs/compare?base=&alt=` | viewer | P4 | delta KPI base vs alt + CI |
| API-RES-07 | GET `/runs/{runId}/artifacts/{artifactName}` | analyst | P4 | tải artifact (stream, kèm SHA-256) |
| API-CAT-01 | GET `/catalog/network` | viewer | P2 | mạng đường GeoJSON theo bbox |
| API-CAT-02 | GET `/catalog/datasets` | viewer | P1 | dataset + giấy phép + hash + trạng thái |
| API-CAT-03 | GET `/catalog/models` | viewer | P4 | mô hình/tham số + miền hợp lệ |
| API-CAT-04 | GET `/catalog/kpis` | viewer | P4 | định nghĩa KPI (đơn vị, công thức) |
| API-CAL-01 | POST `/calibrations` | planner | P6 | tạo hiệu chuẩn (tập tham số + dữ liệu quan trắc) |
| API-CAL-02 | GET `/calibrations/{calibrationId}` | analyst | P6 | kết quả GEH/RMSE/MAPE |
| API-ING-01 | POST `/ingest/jobs` | admin | P1 | tạo job ingest (gateway → svc-ingest); E-ING-003 |
| API-ING-02 | GET `/ingest/jobs/{jobId}` | admin | P1 | trạng thái job |
| API-ING-03 | GET `/ingest/sources` | admin | P1 | nguồn + giấy phép + độ tươi |
| API-ING-04 | POST `/ingest/citizen-reports` | viewer | P9 | báo cáo công dân (PDP-minimal, ADR-029) |
| API-OPS-01 | GET `/ops/services` | admin | P1 | tình trạng dịch vụ |
| API-OPS-02 | GET `/ops/queues` | admin | P1 | độ trễ/độ sâu stream, DLQ |
| API-OPS-03 | POST `/ops/queues/{stream}/dlq/replay` | admin | P1 | phát lại DLQ (có audit) |
| API-OPS-04 | GET `/ops/audit` | admin | P1 | nhật ký kiểm toán |
| API-OPS-05 | GET `/ops/flags` | admin | P1 | cờ tính năng |
| API-SYS-01 | GET `/healthz` (no prefix) | public | P1 | sống |
| API-SYS-02 | GET `/readyz` (no prefix) | internal | P1 | sẵn sàng (phụ thuộc DB/Redis) |
| API-SYS-03 | GET `/version` | public | P1 | phiên bản code/contract (không lộ chi tiết nhạy cảm) |
| API-SYS-04 | GET `/metrics` (no prefix) | internal | P1 | Prometheus |
| API-WS-01 | GET `/ws` (nâng cấp WebSocket, subprotocol `hcos.v1`) | any auth | P4 | luồng tiến độ/delta/sự kiện (§8.3) |
| API-SIM-01 | POST `/internal/sim/v1/runs/preflight` | service | P2 | **admission check**: schema, hash dataset, ngân sách; **không** xếp hàng (ghi đè R2, ADR-038) |
| API-SIM-02 | POST `/internal/sim/v1/runs/{runId}/control` | service | P4 | pause/resume/cancel/đổi tốc độ |
| API-SIM-03 | GET `/internal/sim/v1/runs/{runId}/status` | service | P2 | trạng thái/tiến độ (dự phòng polling) |
| API-CRT-01 | POST `/internal/cortex/v1/propose` | service | P7 | đề xuất hành động trong tập an toàn; timeout ⇒ fallback |
| API-CRT-02 | POST `/internal/cortex/v1/parse-scenario` | service | P7 | NL → JSON (MOD-LLM) |
| API-CRT-03 | GET `/internal/cortex/v1/decisions/{decisionId}` | service | P7 | tra cứu decision log (lý do + bằng chứng) |

### 8.3 Giao thức WebSocket (API-WS-01)

| Mục | Quy định |
|---|---|
| Xác thực | cookie HttpOnly (trình duyệt) hoặc header `Authorization` (client khác); **cấm** token trên query string (lộ vào log). Hết hạn ⇒ server đóng mã `4401`, client refresh rồi nối lại |
| Client → server | `subscribe{run_id, channels[]}` · `unsubscribe{run_id}` · `resync{run_id}` · `ping` |
| Server → client | `hello{server_time, limits}` · `delta{run_id, sim_time_s, seq, batch[{field, id, value}]}` · `progress{run_id, sim_time_s, rtf}` · `event{type, payload}` · `resync{snapshot_ref}` · `error{code}` · `pong` |
| Tuần tự | `seq` tăng đơn điệu theo run; client phát hiện khuyết ⇒ gửi `resync` |
| Giới hạn | ≤ 5 subscription/kết nối; khung ≤ 1 MB; ping mỗi 30 s; delta ≤ 2 Hz; consumer chậm bị bỏ delta cũ (§7.4) |
| Phân quyền | subscribe run phải qua cùng kiểm tra quyền như `GET /runs/{id}` |

### 8.4 Ma trận quyền theo tài nguyên

| Tài nguyên | viewer | analyst | planner | admin |
|---|---|---|---|---|
| Scenario `published` | R | R | R, publish | R, publish |
| Scenario `draft/validated` | – | C/R/U (của mình) | R tất cả | R tất cả |
| Run | R | C, cancel (của mình), branch, replay | + cancel mọi run | + cancel mọi run |
| Kết quả (metrics, summary, fields, report) | R | R | R | R |
| Artifact thô | – | R | R | R |
| Calibration | – | R | C/R | C/R |
| Ingest, Ops, Users, Flags | – | – | – | C/R/U/D theo endpoint |

Quy tắc: kiểm quyền **ở service** (guard NestJS + kiểm chủ sở hữu ở tầng miền), không dựa vào UI hay middleware Next.js làm cổng duy nhất (ADR-012; EV-012: lỗi bypass middleware). Mọi hành động thay đổi trạng thái ghi `audit_log` (ai, khi nào, đối tượng, `trace_id`).


---

## 9. Kiến trúc frontend

### 9.1 Hai ứng dụng, hai hệ giao diện

| App | Công nghệ | Vai trò | Quy tắc cứng |
|---|---|---|---|
| `apps/web` (SVC-WEB) | Next.js 16.4.x (App Router) làm host/bundler; React 19.3.x; Tailwind 4.3; Redux Toolkit 2.13 (+RTK Query); **React Router 8.4 chạy client-only bên trong OS shell** | OS shell + các app: Map, Scenario Builder, Run Monitor, Dashboard/Compare, Catalog, Elevator/Web OS (Tier-0), AI Console (P7) | **Không** Server Actions; tối ưu ảnh của Next **tắt**; **không** dùng `rewrites`; middleware **không** là cổng xác thực duy nhất; **không** lưu token trong `localStorage`; **không** host trên Windows server (EV-012) |
| `apps/ops-console` (SVC-OPS) | Next.js 16.4.x; Bootstrap 5.3.8 (react-bootstrap 2.10.x) | Vận hành: dịch vụ, hàng đợi/DLQ, audit, cờ, ingest, người dùng | Chỉ ROLE-ADMIN; cùng quy tắc bảo mật như `web` |

Lý do hai hệ CSS (Tailwind vs Bootstrap): yêu cầu công nghệ bắt buộc của người dùng gồm cả hai; tách theo **app** để tránh xung đột reset/CSS toàn cục (ADR-012). **Cấm** trộn Tailwind và Bootstrap trong cùng một app.

### 9.2 Bản đồ route (`web`)

| Đường dẫn | Render | Xác thực | Ghi chú |
|---|---|---|---|
| `/login`, `/register` | Next (server/client) | public | gọi API-AUTH-* |
| `/` và `/app/**` | Next shell mỏng → `dynamic(ssr:false)` nạp OS shell; RR8 xử lý định tuyến con | cần phiên | catch-all duy nhất của Next; mọi route con do React Router quản |
| `/app/map`, `/app/scenarios/**`, `/app/runs/**`, `/app/compare`, `/app/catalog`, `/app/ai` | React Router (client) | theo vai trò | mỗi route = một “cửa sổ app” hoặc toàn màn hình |
| `/legacy/**` | tài nguyên tĩnh Tier-0 (origin riêng) | – | nhúng iframe (ADR-039) |

### 9.3 OS shell và cầu nối Tier-0

| Thành phần | Quy định |
|---|---|
| Window manager | cửa sổ kéo/thả/đổi cỡ, taskbar, launcher; trạng thái ở slice Redux `windows`; mỗi app đăng ký bằng *app manifest* (id, tiêu đề, route, quyền tối thiểu, loại `react` hoặc `legacy-iframe`) |
| Tier-0 (Web OS + elevator, JS thuần) | **không viết lại**; phục vụ như tài nguyên tĩnh từ origin riêng; nhúng bằng `<iframe sandbox="allow-scripts">` (không `allow-same-origin`), `postMessage` có kiểm origin + kiểm schema `hcos-os-bridge.v1` |
| Bản tin cầu nối (v1) | `ready` · `theme` · `locale` · `resize` · `navigate` · `notify`; bản tin ngoài danh sách bị bỏ và ghi log (không throw) |
| Backend Tier-0 | Python/SQLite cũ **không** thuộc runtime chính; chỉ bật bằng profile compose `legacy` (ASM-23: cấu trúc repo cũ chưa kiểm — task P1-DEV-02 kiểm kê) |
| Quyền | mỗi app khai `min_role`; shell ẩn app không đủ quyền **nhưng** quyền thật vẫn do `svc-api` thực thi |

### 9.4 Trạng thái, dữ liệu, thời gian thực, hiển thị

| Chủ đề | Quyết định |
|---|---|
| Trạng thái | Redux Toolkit: slice `session`, `windows`, `scenarios`, `runs`, `results`, `map`, `realtime`, `ui`; dữ liệu REST qua RTK Query sinh từ OpenAPI (công cụ sinh code: U — chốt ở P1-UI-01) |
| WebSocket | một kết nối/tab, chạy trong **Web Worker**; gộp delta, chuyển cho luồng chính bằng `postMessage` + *transferable* `ArrayBuffer` (không dùng `SharedArrayBuffer` vì cần COOP/COEP — U, tránh ở MVP) |
| Mô phỏng ở đâu | **chỉ server** (ADR-037); trình duyệt không tính vật lý; “tick render” tách khỏi “tick mô phỏng” (v2 §2.2d) |
| Nội suy | giữ 2 snapshot `(t_prev, t_curr)`, nội suy tuyến tính theo đồng hồ render cục bộ để chuyển động mượt dù gói tin đến rời rạc (v3 §4.6a) |
| Bản đồ 2D | MapLibre GL JS; lớp động (màu theo tắc nghẽn/độ sâu ngập) vẽ bằng bộ đệm nhị phân (deck.gl overlay hoặc `feature-state` — chọn bằng thử nghiệm ở P4-UI-03; U) |
| Tác tử vi mô | Canvas2D/WebGL trực tiếp, **cấm** một phần tử DOM cho mỗi tác tử (v3 §4.2); chỉ vẽ trong vùng tiêu điểm |
| 3D (P8) | chưa chốt: ứng viên (a) lớp 3D của deck.gl/MapLibre, (b) Three.js, (c) CesiumJS; tiêu chí: 30 000 cạnh ở ≥ 30 fps, địa hình từ DEM, giấy phép, kích thước bundle; kết quả ghi thành ADR (task P8-UI-01) |
| i18n | tiếng Việt + tiếng Anh; thư viện chọn ở P1-UI-02 (U); định dạng đơn vị/ngày theo locale (REQ-N-18) |

### 9.5 Quy tắc trình bày trung thực (REQ-N-23)

1. Mọi con số kết quả đi kèm khoảng bất định hoặc nhãn “một lần chạy”; không có số trần.
2. Mọi view kết quả hiển thị: *phiên bản dữ liệu/mô hình (version triple)*, **miền hợp lệ** của mô hình, và điểm tin cậy (nếu có) với nhãn “tham khảo”.
3. Banner cố định: “Mô hình nghiên cứu/giáo dục, không phải cảnh báo chính thức” (v2 §XV.3).
4. Nội dung do AI sinh (giải thích, parse NL) được gắn nhãn “AI-generated” (EV-023, ADR-029).

---

## 10. Kiến trúc AI

### 10.1 Thành phần và ranh giới

| Thành phần | Nơi chạy | Được phép | Không được phép |
|---|---|---|---|
| AI-CORTEX (`MOD-CORTEX`) | `svc-cortex` | đề xuất hành động trong *safe action set*, kèm lý do + bằng chứng | ghi World State; bỏ qua shield; chạy khi `autonomy = off` |
| AI-LLM (`MOD-LLM`) | `svc-cortex` | parse kịch bản NL → JSON (người xác nhận), viết giải thích có gắn nhãn | nằm trong control loop; gọi tool có tác dụng phụ; nhận dữ liệu cá nhân |
| COUNCIL (`MOD-COUNCIL`) | `tools/council` (dev/ops-time) | rà soát thiết kế/PR/chính sách theo 5 vai trò | veto bằng ý kiến — chỉ **Verifier tất định** (tests/invariants) mới có quyền veto |
| AI coding agents | môi trường phát triển | theo [AGENTS_RULES] | chạm đường dẫn ngoài quyền; tự mở rộng phạm vi |

### 10.2 Cortex: bộ điều khiển cổng theo đồ thị

```text
 trạng thái tóm tắt (≤64 KB) + KPI ─► mã hóa đặc trưng ─► truyền thông điệp trên đồ thị thành phố (nút/cạnh/vùng)
        ─► mạng ô thần kinh có cổng điều biến (Gated Neuromodulated Cell graph)
        ─► đầu hành động trên SAFE ACTION SET ─► xếp hạng đề xuất + lý do + bằng chứng
        ─► SHIELD (MOD-INT) ──pass──► áp dụng ở bước kế   │ ──veto/timeout──► FALLBACK tất định (EVT-CRT-02/03)
```

- **Tiến hóa theo giai đoạn** (ADR-021): A) contextual bandit (LinUCB/Thompson) làm *baseline bắt buộc* → B) cổng GBDT/MLP học từ nhật ký → C) RL có ràng buộc (Lagrangian/CPO) **chỉ khi** A và B qua TST-AI-03. Mỗi giai đoạn vào được khi gate G3 tương ứng đạt.
- **“Nơ-ron kiểu mới” (ADR-022)** là một **giả thuyết nghiên cứu**: ô thần kinh có vector trạng thái, cổng vào/quên, tín hiệu điều biến toàn cục $m(t)$ (từ bất định, điểm tin cậy, rủi ro) khuếch đại/giảm độ nhạy, và vết dẻo cục bộ kiểu Hebb. Nó **phải** thắng baseline bandit trong ablation (TST-AI-03) với khoảng tin cậy; nếu không, **gỡ bỏ** và giữ baseline. Công thức ở [02 §14].
- **Tập hành động an toàn** lấy từ `API-INT-01`: mỗi hành động có tham số bị chặn, thời gian chờ (cooldown), số lượng đồng thời tối đa, cờ cần người duyệt. Khoảng tự chủ do ROLE-PLANNER đặt: `off` → `suggest` (mặc định tới G3) → `auto-with-shield`.
- **Shield** (tại `MOD-INT`, bước 1) kiểm: (1) schema + biên tham số; (2) khả thi vật lý/topology (không cô lập toàn bộ nút sinh/đến, không đóng cạnh duy nhất tới bệnh viện…); (3) ngân sách can thiệp/giờ; (4) chính sách người duyệt; (5) kiểm bất biến một bước thử (dry-run) khi có thể. Veto ⇒ `EVT-INT-02`.

### 10.3 Vòng quyết định và tái lập

Mỗi bước đồng bộ sau commit (pos 18), `svc-sim` gọi API-CRT-01 (timeout thiết kế 2 s — U, đo ở BM-SIM-02). Mọi quyết định ghi vào `cortex_decisions` (băm đầu vào, phiên bản mô hình, đầu ra, lý do, tham chiếu bằng chứng) và **id quyết định nằm trong manifest của run**. **Replay** dùng quyết định đã ghi (không gọi lại Cortex) nên không phụ thuộc phiên bản mô hình (ADR-040; TST-DET-01). Timeout/lỗi ⇒ **fallback tất định** (giữ kế hoạch an toàn gần nhất hoặc `no-op`) trong ≤ 1 bước (REQ-N-21).

### 10.4 LLM adapter

Chỉ có hai việc ở runtime: (a) `parse-scenario` (API-CRT-02): văn bản tự nhiên → JSON scenario; đầu ra là **dữ liệu không tin cậy**, đi qua cùng validator như người dùng nhập, và **bắt buộc người xác nhận** trước khi `validate/publish`; (b) *giải thích* kết quả, gắn nhãn AI-generated. Kiểm soát: giới hạn độ dài/ký tự đầu vào, lọc PII, không bí mật trong prompt, không tool-calling có tác dụng phụ, phát hiện prompt-injection trong văn bản kịch bản (TST-AI-05), ưu tiên mô hình cục bộ (ASM-22).

### 10.5 AI Council (dev/ops-time)

| Vai | Nhiệm vụ | Có quyền veto? |
|---|---|---|
| C-PROP (Proposer) | đưa phương án/diff | không |
| C-PHYS (Physicist-critic) | soi công thức, đơn vị, miền hợp lệ | không (chỉ gắn cờ) |
| C-ADV (Adversary) | tìm ca biên/tấn công/phản ví dụ | không |
| C-AUD (Code auditor) | soi theo [CODING_STANDARDS], bảo mật, phụ thuộc | không |
| C-VER (Verifier) | chạy TST/INV/lint **tất định** | **có** — đỏ ⇒ không merge |

### 10.6 Bản đồ lý thuyết trò chơi (vi mô → vĩ mô)

| Cấp | Trò chơi | Người chơi · chiến lược · lợi ích | Module | Phương pháp | Phase |
|---|---|---|---|---|---|
| Vĩ mô | Congestion game / cân bằng Wardrop | người đi · chọn tuyến · −thời gian | MOD-ASG | MSA/Frank–Wolfe (UE) | P2 |
| Vĩ mô | UE vs System Optimum, Price of Anarchy | điều phối viên so sánh | MOD-GAME | giải SO, tính PoA; Braess/Pigou làm ca thử | P5 |
| Vĩ mô | Trò chơi động / receding-horizon | người lập kế hoạch · kế hoạch tín hiệu/đóng đường theo thời gian | MOD-GAME + MOD-OPT | MPC/best-response lặp | P5 |
| Vĩ mô | Stackelberg (bilevel) | nhà quy hoạch (dẫn) – người đi (theo) | MOD-GAME | tầng dưới = ASG; tầng trên = OPT | P5 |
| Vĩ mô | Bayesian game | người đi thiếu thông tin (belief) | MOD-POP + ASG | hai lớp informed/uninformed (ADR-043) | P6 |
| Vĩ mô (ứng viên) | Mean-field game | quần thể lớn | MOD-GAME | giải HJB–FP đơn giản hóa | P10 (T2, tùy chọn) |
| Vĩ mô (ứng viên) | Cooperative / Shapley | các quận/đơn vị chia sẻ chi phí chống ngập | MOD-GAME | Shapley xấp xỉ Monte Carlo | P10 (tùy chọn) |
| Vi mô | MOBIL politeness / chấp nhận khoảng hở | xe liền kề · đổi làn | MOD-TRFM | tham số lịch sự $p$ | P6 |
| Vi mô (ứng viên) | Giao cắt không đèn (chicken/yield) | xe máy ở nút | MOD-TRFM | thử nghiệm sau hiệu chuẩn | sau G2 |

Thứ tự triển khai cố định theo ADR-024: Wardrop/MSA → động + MPC → Stackelberg → Bayesian → MFG → cooperative; không đảo thứ tự nếu chưa qua kiểm thử của bước trước. Công thức đầy đủ: [02 §4].

### 10.7 Danh sách theo dõi nghiên cứu (không phải phụ thuộc bắt buộc)

| Mục | Nguồn (EV) | Ý tưởng | Khả năng dùng cho City OS | Trạng thái |
|---|---|---|---|---|
| V-JEPA 2 | EV-017 (arXiv 2506.09985) | dự đoán trong không gian ẩn (world model) | gợi ý cho *surrogate/world-model* học từ nhật ký mô phỏng (nhanh hơn solver) | Watch |
| Code World Model | EV-017 (arXiv 2510.02387) | mô hình ngôn ngữ học “thế giới” của code | công cụ hỗ trợ code dev-time, không runtime | Watch |
| Coconut / LCM | EV-017 (2412.06769, 2412.08821) | suy luận trong không gian ẩn; mô hình khái niệm câu | giải thích/tóm tắt cấp khái niệm (tương lai) | Watch |
| Byte-level models | EV-014, EV-015 | mô hình byte, vá động | mã hóa log/telemetry không cần tokenizer (tương lai) | Watch |
| openai/math | EV-016 | kho chứng minh/bài toán | tham chiếu nghiên cứu; **không** dùng làm nguồn công thức chưa kiểm | Watch |

Nguyên tắc: bài báo là **gợi ý**, không phải bằng chứng; chỉ đưa vào sản phẩm sau khi vượt ablation có kiểm soát (AP-10).


---

## 11. Các mối quan tâm xuyên suốt

### 11.1 Mô hình đe dọa và kiểm soát bảo mật

Nguyên tắc: **deny-by-default**, xác thực ở mọi biên, dữ liệu ngoài là *untrusted*. Đây là bảng kiểm soát *bắt buộc*; cấu hình cụ thể (header, thuật toán, TTL, giới hạn) ở [03], kiểm thử ở TST-SEC-01…09. Mức tham chiếu: OWASP ASVS L2 (REQ-N-06; **T** — danh sách điều khoản chi tiết do R-REV đối chiếu ở P1-SEC-01).

| Ranh giới | Mối đe dọa | Kiểm soát bắt buộc | Kiểm chứng |
|---|---|---|---|
| Internet → `svc-api` | Dò mật khẩu / credential stuffing | Băm mật khẩu **Argon2id** (thư viện: U, ASM-25); giới hạn tốc độ theo IP **và** theo tài khoản; khóa mềm có backoff → E-AUTH-006 | TST-SEC-03 |
| Internet → `svc-api` | Đánh cắp / phát lại token | Access JWT **ES256**, TTL 15 phút; refresh 7 ngày, **xoay vòng** + phát hiện tái sử dụng → thu hồi cả họ token (E-AUTH-004); cookie `HttpOnly; Secure; SameSite=Strict` cho `web` | TST-SEC-02 |
| Internet → `svc-api` | Tấn công JWT (`alg=none`, nhầm khóa, `kid` độc hại) | Chỉ chấp nhận danh sách thuật toán cố định (ES256); kiểm `iss`, `aud`, `exp`, `nbf`; `kid` chỉ tra trong bộ khóa nội bộ (JWKS của chính hệ thống); không nhận khóa từ token | TST-SEC-02 |
| Trình duyệt → `svc-api` | CSRF / CORS lỏng | CORS allowlist **origin chính xác** (không `*`, không phản chiếu origin); yêu cầu thay đổi trạng thái dùng cookie phải có header CSRF (double-submit) và kiểm `Origin` | TST-SEC-07 |
| Mọi API | Phá kiểm soát truy cập (BOLA/BFLA) | RBAC theo §8.4 áp **ở server** trên từng route; kiểm quyền sở hữu tài nguyên (run của analyst khác); bộ test sinh từ ma trận quyền | TST-SEC-01 |
| API → MySQL/Mongo | SQL/NoSQL injection | Truy vấn tham số hóa qua Prisma/Sequelize; Mongoose schema chặt, **loại bỏ toán tử `$…` từ đầu vào người dùng**; cấm truy vấn raw nếu chưa qua rà soát R-REV | TST-SEC-04 |
| `svc-ingest` → Internet | SSRF qua connector | Allowlist domain; phân giải DNS rồi **chặn** dải riêng/loopback/link-local/metadata; không theo redirect sang host khác; timeout + trần kích thước phản hồi | TST-SEC-08 |
| Dữ liệu/artifact | Giả mạo / hỏng dữ liệu | Manifest SHA-256 kiểm tại thời điểm nạp (REQ-N-13); volume dùng chung gắn **ro** cho bên không ghi (§4.3) | TST-INT-05 |
| Chuỗi cung ứng | Gói độc hại, “gói do AI bịa” (slopsquatting), phiên bản RC lọt vào | Lockfile + pin chính xác (AP-14); quét lỗ hổng (OSV/`audit`) ở CI; **mọi phụ thuộc mới** cần PR ghi: tên chính xác trên registry, ngày phát hành, giấy phép, lý do (R-REV kiểm); chặn script `postinstall` ngoài allowlist | TST-SEC-05, TST-DOC-04 |
| `web`/`ops-console` | Lỗ hổng framework (EV-012) | Next.js ≥ bản vá mới nhất khi phát hành; **không** Server Actions, **không** `rewrites`, tối ưu ảnh tắt, không host Windows, middleware không là cổng duy nhất; CSP + header bảo mật chuẩn ([03]) | TST-SEC-05, TST-SEC-07 |
| LLM / Cortex | Prompt injection qua văn bản kịch bản | LLM ngoài control loop; đầu ra là dữ liệu không tin cậy qua cùng validator; không tool có tác dụng phụ; người xác nhận trước khi publish | TST-AI-05 |
| Container / host | Leo thang đặc quyền | Chạy user không-root; bỏ capabilities; không `privileged`; không gắn `docker.sock`; root FS chỉ-đọc khi khả thi | TST-SEC-09 |
| Mọi nơi | Rò bí mật | Docker secrets; quét bí mật ở CI; che (redact) trường nhạy cảm trong log; không secret trong image | TST-SEC-06 |
| Mọi API/bus | Từ chối dịch vụ / cạn tài nguyên | Trần kích thước body (E-API-005), giới hạn tốc độ (E-API-006), trần run đồng thời/người dùng, ngân sách tài nguyên run (E-SIM-007), `MAXLEN` stream, giới hạn kết nối WS | TST-SEC-03, TST-PERF-08 |
| Công cụ dev (memory/graph) | Telemetry/rò mã nguồn (RISK-12) | Chỉ chạy cục bộ; telemetry **tắt** (ví dụ `codegraph` mặc định bật — EV-019); công cụ có bước gửi mã tới nhà cung cấp LLM bị cấm trừ khi dùng mô hình cục bộ (EV-021) | [16], [18], TST-CTX-02 |

### 11.2 Quyền riêng tư và tuân thủ pháp lý

Phần này là **ràng buộc thiết kế**, không phải tư vấn pháp lý (ASM-21). Trước G4 (người dùng thật) R-HUM phải xin ý kiến pháp lý có thẩm quyền.

| Chủ đề | Quy định thiết kế | Nguồn / trạng thái |
|---|---|---|
| Dữ liệu cá nhân thật | **Không thu thập** trong MVP; dân số là **tổng hợp** (synthetic) (ADR-029, NB-03) | REQ-N-07 |
| Citizen report (P9) | Chỉ tối thiểu cần thiết; vị trí làm tròn về ô lưới thô (mặc định 100 m — U, chốt khi lập DPIA); có ghi nhận đồng ý, TTL lưu trữ (mặc định 90 ngày — U) và quyền xóa; vị trí là **dữ liệu nhạy cảm** | Luật BVDLCN 91/2025/QH15 và Nghị định 356/2025/NĐ-CP (EV-022) |
| Hồ sơ đánh giá tác động (DPIA) | Lập từ đầu dự án nếu có xử lý dữ liệu cá nhân; nộp trong 60 ngày kể từ khi bắt đầu xử lý; thông báo vi phạm trong 72 giờ với dữ liệu vị trí | EV-022 (**W**, đọc qua kết quả tìm kiếm; đối chiếu văn bản gốc trước G4) |
| Chuyển dữ liệu ra nước ngoài | Không gửi dữ liệu cá nhân tới nhà cung cấp LLM/đám mây ngoài nước; LLM ưu tiên cục bộ | ASM-22; EV-022 |
| Luật Trí tuệ nhân tạo | Nội dung do AI sinh được **gắn nhãn**; phân loại mức rủi ro của hệ thống do pháp chế xác định; số hiệu nghị định hướng dẫn **U** | Luật 134/2025/QH15, hiệu lực 2026-03-01 (EV-023) |
| Giấy phép dữ liệu ngoài | Cổng giấy phép trong `svc-ingest`: dữ liệu bị chặn nếu giấy phép không cho phép (E-ING-003, REQ-N-08). OSM (ODbL: ghi công + điều kiện với cơ sở dữ liệu phái sinh — **T**, cần rà soát trước khi công bố dữ liệu phái sinh); aqicn (bắt buộc ghi công, **cấm** phân phối lại dữ liệu cache/lưu trữ — EV-027); Open-Meteo gói miễn phí (**phi thương mại**, CC BY 4.0 — EV-029); OpenAQ v3 (EV-028); PAM Air: **không** giả định có API (EV-030) | ADR-030 |
| Tính trung thực của công bố | Banner “mô hình nghiên cứu, không phải cảnh báo chính thức”; không đưa ra khuyến nghị chính sách tự động (NB-15) | §9.5 |

### 11.3 Chế độ lỗi và suy giảm có kiểm soát

Mỗi hàng là một **hành vi bắt buộc** và là một ca của TST-INT-11 (fault injection). Trạng thái run có cờ `degraded` (không phải trạng thái riêng).

| Sự cố | Phát hiện | Hành vi bắt buộc | Mã / sự kiện | Phục hồi |
|---|---|---|---|---|
| Redis không khả dụng | lỗi kết nối, `readyz` đỏ | `svc-api` từ chối tạo run (503, E-API-008); `svc-sim` đang chạy **tiếp tục**, ghi sự kiện vào *spool* cục bộ trên `vol_art` và đánh dấu `degraded`; quá ngưỡng thời gian (U, mặc định 60 s) ⇒ **tạm dừng** run để không phình bộ nhớ | E-API-008 | Redis lên lại ⇒ xả spool theo thứ tự `event_id` (idempotent); run tiếp tục |
| MongoDB không khả dụng | lỗi ghi/đọc | Kết quả vẫn được ghi vào **artifact** (nguồn sự thật cho chuỗi thời gian lớn); API trả 503 cho truy vấn kết quả; run `degraded` | E-API-008 | Job *reindex* nạp lại từ artifact theo lô `(run_id, chunk_seq)` idempotent |
| MySQL không khả dụng | lỗi pool | Đăng nhập/tạo mới thất bại (503); JWT truy cập hợp lệ vẫn dùng được cho các route chỉ-đọc từ Mongo; consumer `api-run-state` **không ack** nên sự kiện ở lại Redis | E-API-008 | MySQL lên lại ⇒ consumer đuổi kịp (at-least-once, idempotent) |
| Worker mô phỏng chết | mất heartbeat 5 s | Controller requeue tối đa 2 lần, **resume từ checkpoint gần nhất**; quá 2 lần ⇒ run `failed` | E-SIM-013, EVT-RUN-05 | Người dùng chạy lại / `replay`; checkpoint cuối được giữ |
| Vi phạm bất biến | cổng MOD-VAL | Hủy staged writes; rollback về checkpoint; **chia đôi Δt** tối đa 3 lần; hết lượt ⇒ run `failed` | E-VAL-001…005, E-SIM-003, EVT-VAL-01, EVT-RUN-08 | Điều tra theo [12]; không nới ngưỡng để “cho qua” |
| Cortex timeout / lỗi | quá hạn 2 s (U) hoặc lỗi | **Fallback tất định** ≤ 1 bước; mô phỏng không dừng | EVT-CRT-03 | Tự khôi phục khi Cortex trả lời lại; cờ `cortex.autonomy` có thể ép `off` |
| LLM không khả dụng | lỗi/timeout | `parse-text` trả 503; soạn kịch bản thủ công vẫn dùng bình thường | E-API-008 | – |
| `svc-ingest` ngừng | healthz | **Không** ảnh hưởng run đang chạy (dữ liệu trên `vol_ds` chỉ-đọc, đã băm); job ingest mới thất bại; chỉ số độ cũ dữ liệu tăng ⇒ cảnh báo | E-ING-001, ALR (dữ liệu cũ) | Chạy lại job; `dedupe_keys` chống nạp trùng (E-ING-006) |
| Băm dữ liệu không khớp | kiểm tại nạp | **Từ chối khởi động run** | E-SIM-002, E-ING-007 | Nạp lại tập dữ liệu; không bỏ qua kiểm tra |
| Ngoài miền hợp lệ của mô hình | MOD-VAL / kiểm tra miền | Run **không** bị chặn; kết quả gắn cờ + hạ điểm tin cậy; UI hiển thị cảnh báo | E-SIM-012, E-VAL-006 | Hiệu chuẩn lại / đổi mô hình |
| Cạn tài nguyên (RAM/đĩa/thời gian) | giám sát worker | Dừng sạch, giữ checkpoint cuối; run `failed` | E-SIM-007 | Tăng ngân sách hoặc thu nhỏ vùng/độ phân giải |
| Sự kiện trùng / thứ tự đảo | `idempotency_key` | Bỏ qua bản trùng, ghi metric `redelivery_total`; sau 5 lần giao thất bại ⇒ **DLQ** | – | Replay DLQ qua API-OPS-03 sau khi sửa nguyên nhân |

### 11.4 Quan sát được (tóm tắt; chi tiết ở [13])

| Hạng mục | Quy định |
|---|---|
| Truy vết | W3C Trace Context (`traceparent`) qua HTTP; envelope sự kiện mang `correlation_id` (= `trace_id`) và `causation_id`; mọi span có `run_id` khi liên quan |
| Log | JSON một dòng; trường tối thiểu: `ts` (UTC), `level`, `service`, `trace_id`, `span_id`, `run_id`, `sim_time_s`, `event`, `msg`, `err_code`; **cấm** ghi PII, token, secret, nội dung prompt đầy đủ |
| Metric | Tiền tố `hcos_`; đơn vị trong tên (`_seconds`, `_bytes`, `_total`); nhãn có độ phân tán thấp (cấm `run_id`/`user_id` làm nhãn Prometheus) |
| Sức khỏe | `healthz` = tiến trình sống; `readyz` = phụ thuộc cần thiết sẵn sàng; **không** gộp hai khái niệm |
| Kiểm toán | `audit_log` (MySQL) cho mọi hành động thay đổi trạng thái: ai, làm gì, trên gì, kết quả, `trace_id`; bất biến (chỉ thêm) |

### 11.5 Cờ tính năng (feature flags)

Lưu ở bảng `feature_flags` (`hcos_core`), đọc/ghi qua API-OPS-05 (chỉ ROLE-ADMIN; mọi thay đổi vào `audit_log`); bộ đệm tối đa 30 s. **Quy tắc tất định:** cờ nào ảnh hưởng *ngữ nghĩa* của run được **chụp vào run manifest** lúc bắt đầu và không đổi giữa run (nếu không replay sẽ lệch).

| Cờ | Mặc định | Tác dụng | Ràng buộc |
|---|---|---|---|
| `cortex.autonomy` | `off` (→ `suggest` sau G3) | mức tự chủ của Cortex: `off` / `suggest` / `auto-with-shield` | chỉ ROLE-PLANNER trở lên; `auto-with-shield` cần G3 |
| `llm.parse.enabled` | `false` | bật API-SCN-08 | cần mô hình cục bộ sẵn sàng (ASM-22) |
| `sim.micro.enabled` | `false` | bật MOD-TRFM trong vùng tiêu điểm | P6, sau kiểm tra miền hợp lệ (ADR-017) |
| `tier2.power`, `tier2.flood_full`, `tier2.air`, `tier2.da` | `false` | bật module Tier-2 | chỉ khi G2 đã pass (AP-04) |
| `ingest.source.<tên>.enabled` | theo nguồn | bật/tắt connector | tuân thủ cổng giấy phép |
| `ui.view3d.enabled` | `false` | bật lớp 3D | P8 |
| `kill.runs` | `false` | công tắc ngắt: từ chối run mới | dùng khi sự cố |

### 11.6 Phiên bản hóa và tương thích

| Đối tượng | Quy tắc |
|---|---|
| HTTP API | tiền tố `/api/v1`; chỉ **thêm** trường tùy chọn/endpoint mới trong v1; thay đổi phá vỡ ⇒ `/api/v2` song song tối thiểu một chu kỳ phát hành; client bỏ qua trường lạ |
| Sự kiện | hậu tố `.v1` trong tên; consumer **bỏ qua** trường lạ; đổi nghĩa/trường bắt buộc ⇒ `.v2` và chạy song song |
| Hợp đồng module | semver trong từng hợp đồng ([10]); không khớp ⇒ E-SIM-011 lúc khởi động run; tập hợp đồng gắn nhãn `CV-n` |
| Lược đồ DB | Prisma Migrate (`hcos_core`), migration Sequelize (`hcos_ingest`); mẫu *expand → migrate → contract*; mọi migration có test up/down (TST-CON-06); **cấm** sửa migration đã áp dụng |
| Scenario | trường `schema_version`; bản đã publish **bất biến**; đọc bản cũ qua bộ chuyển đổi có test; không sửa tại chỗ |
| Dữ liệu / mô hình | định danh theo `DST` + hash; bộ tham số hiệu chuẩn có phiên bản và gắn vào manifest |
| Tài liệu | semver tài liệu; thay đổi ID/ý nghĩa ⇒ cập nhật [14] + chạy `id-lint` (TST-DOC-01) |

### 11.7 Tất định số học và tái lập

| Biện pháp | Quy định | Kiểm chứng |
|---|---|---|
| Nguồn ngẫu nhiên | `SeedSequence(seed)` sinh các dòng ngẫu nhiên con **theo khóa tên** (bảng DAT-PRM-15); không dùng RNG toàn cục | TST-UNIT-11 |
| Thứ tự lặp | duyệt theo ID đã sắp xếp; không dựa vào thứ tự tập hợp (set) giữa các tiến trình; `PYTHONHASHSEED` cố định | TST-DET-01 |
| Luồng | một run = một tiến trình đơn luồng; BLAS/OMP = 1 luồng (ADR-042) | TST-DET-04 |
| Thời gian | logic mô phỏng **chỉ** đọc thời gian từ MOD-CLK; cấm wall-clock/`random` trong module | lint `no-wallclock` |
| Dấu phẩy động | cùng image + cùng kiến trúc CPU ⇒ khớp **từng bit**; khác kiến trúc ⇒ trong dung sai `ε_det` (U, đề xuất 1e-9 tương đối; đo ở P2) | TST-DET-05 |
| Checkpoint | chạy-liên-tục ≡ chạy-có-resume (so sánh băm trạng thái) | TST-DET-03 |
| Cortex/LLM | quyết định ghi vào manifest và **phát lại** từ bản ghi (ADR-040) | TST-DET-01 |
| Phiên bản | manifest chứa `(code_sha, dataset ids + hash, seed)` + lockfile digest + image digest | TST-DET-01 |


---

## 12. Hiệu năng, quy mô và mở rộng

### 12.1 Ngân sách thời gian cho một bước đồng bộ

Máy tham chiếu (ASM-10, **U** — đo ở P0): 8 lõi logic, 16 GB RAM, SSD, không GPU. Yêu cầu REQ-N-02: tốc độ mô phỏng $\mathrm{RTF}=\Delta\tau/t_{\text{step}}\ge 10$ trên vùng thí điểm. Với $\Delta\tau=60\ \text{s}$:

$$t_{\text{step}}\le \frac{\Delta\tau}{\mathrm{RTF}_{\min}}=\frac{60}{10}=6\ \text{s}\qquad(\textbf{C})$$

Bảng phân bổ **ngân sách thiết kế** (không phải số đo; số đo thực ghi vào [13] sau BM-SIM-02):

| Nhóm module (theo thứ tự §3.3) | % của $t_{\text{step}}$ | Giây | Ghi chú |
|---|---|---|---|
| MOD-TRF (CTM, 12 bước con) | 25 % | 1.5 | vector hóa NumPy; ASM-24 về Numba/Cython |
| MOD-ASG (phân bổ, **phân bổ đều** trên 5 bước vì chạy mỗi 300 s) | 25 % | 1.5 | cần đường đi ngắn biên dịch + warm-start (xem §12.2) |
| MOD-WX, HYD, IMP, NET | 10 % | 0.6 | |
| MOD-DEM, SIG | 5 % | 0.3 | |
| Tổng hợp KPI (MOD-MET) | 10 % | 0.6 | tổng hợp theo lô |
| MOD-VAL (cổng bất biến) | 5 % | 0.3 | kiểm tra $O(N_c)$ |
| MOD-POP, MTR (từ P6) | 5 % | 0.3 | |
| MOD-CORTEX (gọi bất đồng bộ có timeout) | 5 % | 0.3 | tính vào ngân sách danh nghĩa; timeout ⇒ fallback |
| I/O: bus, Mongo, artifact | 5 % | 0.3 | ghi theo lô |
| Dự phòng | 5 % | 0.3 | |
| **Tổng** | **100 %** | **6.0** | |

### 12.2 Ước lượng chi phí và nút cổ chai

Ký hiệu: $E$ số cạnh, $\bar L$ chiều dài cạnh trung bình, $\Delta x$ chiều dài ô CTM, $N_c=\sum_e\lceil L_e/\Delta x\rceil$ số ô, $c_{\text{cell}}$ chi phí một ô một bước con.

$$t_{\text{CTM}}=\frac{\Delta\tau}{\Delta t_{\text{CTM}}}\,N_c\,c_{\text{cell}}=12\,N_c\,c_{\text{cell}},\qquad
T_{\text{ASG}}\approx K\cdot R\cdot E\log_2 V\ \ \text{(phép toán, Dijkstra heap nhị phân)}$$

với $K$ số vòng lặp MSA/Frank–Wolfe, $R$ số điểm gốc (zone), $V$ số nút. Các số dưới đây là **số học đã tính bằng script (C)** với tham số **giả định thiết kế (U)**: $\bar L=120$ m, $\Delta x=150$ m ⇒ 1 ô/cạnh, $V\approx E/2.5$, $R=200$.

| $E$ | $N_c$ | $t_{\text{CTM}}$ nếu $c_{\text{cell}}=0.2/1/5\ \mu$s | RTF chỉ-CTM | $T_{\text{ASG}}$ ($K=20$, $R=200$) |
|---|---|---|---|---|
| 5 000 | 5 000 | 0.012 / 0.06 / 0.30 s | 5000 / 1000 / 200 | ≈ 2.2·10⁸ |
| 20 000 | 20 000 | 0.048 / 0.24 / 1.20 s | 1250 / 250 / 50 | ≈ 1.0·10⁹ |
| 50 000 | 50 000 | 0.12 / 0.60 / 3.00 s | 500 / 100 / 20 | ≈ 2.9·10⁹ |

**Kết luận thiết kế.** (1) CTM vector hóa **không** phải nút cổ chai ở quy mô pilot; (2) **phân bổ luồng là nút cổ chai tiềm năng**: ~10⁹ phép toán mỗi kỷ nguyên 300 s cần cài đặt đường đi ngắn **biên dịch** (thư viện C/Rust — U, chọn ở P2-SIM-02), **warm-start** từ nghiệm kỷ nguyên trước (giảm $K$ thực tế) và gom OD về zone; Dijkstra thuần Python (cỡ 10⁶–10⁷ phép toán/giây — **T**) sẽ vượt ngân sách. (3) Nếu $E>50\,000$ hoặc $c_{\text{cell}}>5\ \mu$s ⇒ thu hẹp vùng pilot, tăng $\Delta x$, hoặc bật LOD thô hơn (§3.5) **trước** khi nghĩ đến tối ưu vi mô.

### 12.3 Khối lượng dữ liệu đầu ra

Công thức: $B=E\cdot n_f\cdot s\cdot (86400/\text{cadence})$ cho một run 24 giờ mô phỏng, $n_f=3$ trường, $s=8$ byte (**C**; tỉ lệ nén zstd ≈ 4× là **U**).

| $E$ | Cadence 60 s (thô → nén) | Cadence 300 s (thô → nén) |
|---|---|---|
| 5 000 | 173 MB → ~43 MB | 35 MB → ~9 MB |
| 20 000 | 691 MB → ~173 MB | 138 MB → ~35 MB |
| 50 000 | 1 728 MB → ~432 MB | 346 MB → ~86 MB |

Quy tắc: **trường theo cạnh** ghi mặc định mỗi **300 s**; **KPI** mỗi 60 s (kích thước nhỏ); khung hình chi tiết hơn chỉ ghi trong vùng tiêu điểm hoặc khi người dùng yêu cầu. Artifact là **nguồn sự thật**, Mongo là bản nạp phục vụ truy vấn (§11.3). TTL lưu trữ mặc định 30 ngày cho run không ghim (U; ROLE-ADMIN cấu hình); run đã `published`/ghim được giữ.

### 12.4 Băng thông thời gian thực

Delta nhị phân gồm chỉ số cạnh gọn (4 B) + giá trị lượng tử hóa (2 B) = 6 B/cạnh (U). Với tần suất ≤ 2 Hz: **24 kB/s** nếu khung nhìn có 2 000 cạnh; **240 kB/s** tối đa nếu cả 20 000 cạnh đổi mỗi lần (**C**). Máy khách chỉ đăng ký **khung nhìn** (bbox + mức zoom); máy chủ cắt delta theo đăng ký. Khách chậm: **gộp (coalesce)** delta cũ, gửi snapshot đầy đủ ở lần đồng bộ kế (không xếp hàng vô hạn).

### 12.5 Giới hạn mặc định và áp lực ngược (backpressure)

Giá trị cụ thể cấu hình ở [03]; bảng này chốt **cơ chế** và giá trị khởi điểm (U ⇒ đo ở BM-API-01, BM-BUS-01).

| Tài nguyên | Giới hạn mặc định | Khi vượt | Mã |
|---|---|---|---|
| Kích thước body HTTP | 2 MB; scenario JSON ≤ 1 MB | từ chối | E-API-005 |
| Run đồng thời / người dùng | 2 | từ chối tạo mới | E-API-006 |
| Hàng đợi run toàn hệ thống | 100 | từ chối tạo mới (429) | E-API-006 |
| Kích thước ensemble / lần gửi | ≤ 64 | từ chối | E-API-001 |
| RAM / run | ≤ 4 GB (REQ-N-17) | dừng sạch, giữ checkpoint | E-SIM-007 |
| WebSocket | ≤ 2 Hz delta, tiến độ ≤ 1/s; tối đa kết nối/người dùng (U) | gộp delta; đóng kết nối vượt hạn mức | – |
| Redis Stream | `MAXLEN ~` (U, khởi điểm 100 000/stream); DLQ **không** tự cắt | cắt xấp xỉ phần cũ đã ack | – |
| Giao lại sự kiện | tối đa 5 lần, backoff 1,2,4,8,16 s | chuyển DLQ | – |
| Worker mất | heartbeat 5 s; requeue ≤ 2 | run `failed` | E-SIM-013 |

### 12.6 Chiến lược mở rộng

| Trục | MVP | Khi cần mở rộng |
|---|---|---|
| Số run/ensemble | thêm worker trên **cùng máy** (N = min(lõi−1, cấu hình)); hiệu suất ≥ 0.7 đến 4 worker (REQ-N-16) | nhiều máy cần **kho dùng chung** cho `vol_ds/vol_scn/vol_art` (NFS hoặc object store tương thích S3 — U, ngoài MVP; ghi ADR) |
| `svc-api` | stateless; fan-out WS qua Redis Pub/Sub ⇒ thêm instance không cần sticky session | thêm instance sau reverse proxy |
| Cơ sở dữ liệu | một nút MySQL, một nút Mongo (replica set đơn), một Redis | tách đọc/ghi, shard — **chỉ** khi benchmark chứng minh (ADR-004 xem lại) |
| Mô phỏng một run | đơn luồng tất định (ADR-042) | giảm độ phân giải/vùng; **không** đa luồng trong run |

### 12.7 Điều kiện tách service (split triggers)

Chỉ tách khi **điều kiện đo được** đúng liên tục và có ADR mới ([14]). Tên chỉ số chính xác ở [13].

| Điều kiện kích hoạt | Hành động |
|---|---|
| p95 độ trễ API vượt REQ-N-03 ≥ 3 ngày liên tiếp **và** CPU `svc-api` > 70 % | tách MOD-RT (WebSocket) thành `svc-rt` |
| > 500 kết nối WS đồng thời trên một instance | thêm instance `svc-api` (fan-out đã qua Redis) |
| Hàng đợi run > 10 phút liên tục với mọi worker bận | thêm máy worker + kho artifact dùng chung |
| p95 suy luận Cortex > 1 s | đặt `svc-cortex` trên máy có GPU (nếu có hạn mức — U) |
| Job ingest > 30 phút hoặc tranh chấp CPU với `svc-api` | tách worker ingest + hàng đợi riêng |
| Dung lượng chuỗi thời gian vượt ngưỡng hoặc truy vấn p95 vượt mục tiêu | chạy lại benchmark DB và xem lại ADR-004 (ứng viên PostgreSQL/PostGIS/Timescale) |

### 12.8 Benchmark định hướng quyết định kiến trúc

| Quyết định cần số liệu | Benchmark (định nghĩa ở [13]) | Task |
|---|---|---|
| Mongo time-series đủ cho kết quả/quan trắc? | BM-DB-01 | P1-DB-02 |
| Chi phí CTM theo số cạnh; chọn $\Delta x$ | BM-SIM-01 | P2-SIM-02 |
| RTF thật trên vùng pilot | BM-SIM-02 | P2-SIM-02 |
| Hiệu suất ensemble nhiều worker | BM-SIM-03 | P5-UQ-01 |
| Thời gian phân bổ; chọn thư viện đường đi ngắn | BM-SIM-04 | P2-SIM-02 |
| Độ trễ API dưới tải | BM-API-01 | P4-QA-02 |
| Thông lượng stream, độ trễ sự kiện | BM-BUS-01 | P1-BUS-01 |
| Chất lượng truy hồi memory/graph cho agent | BM-MEM-01 | GRAPH-01 |


---

## 13. Truy vết (traceability)

Mục đích: cho phép bất kỳ agent nào đi từ **yêu cầu → module → giao diện → dữ liệu → test** mà không phải đoán. Định nghĩa REQ nằm ở [07], TST ở [09], DAT ở [08], EVT ở [10]; bảng dưới chỉ **tham chiếu**. Cột đầu là số thứ tự (không phải ID).

### 13.1 REQ-F → module → giao diện → dữ liệu → test

| # | REQ | Module chính | API / sự kiện | DAT / INV | TST chính |
|---|---|---|---|---|---|
| 1 | REQ-F-01 | MOD-AUTH, MOD-API | API-AUTH-01, 02, 06 | – | TST-UNIT-12 |
| 2 | REQ-F-02 | MOD-AUTH | API-AUTH-03, 04 | – | TST-SEC-02 |
| 3 | REQ-F-03 | MOD-AUTH, MOD-API | mọi API (§8.4) | – | TST-SEC-01 |
| 4 | REQ-F-04 | MOD-API | API-OPS-04 | – | TST-INT-01 |
| 5 | REQ-F-05 | MOD-DSET, MOD-API | API-CAT-02; EVT-DSET-01 | DAT-DST-01 | TST-INT-05 |
| 6 | REQ-F-06 | MOD-ING | API-ING-01…03; EVT-ING-01, 02 | DAT-OBS-01…07 | TST-UNIT-13 |
| 7 | REQ-F-07 | MOD-NET, MOD-GEO, MOD-ING | API-CAT-01 | DAT-NET-01…13; DAT-GEO-01…05 | TST-UNIT-02 |
| 8 | REQ-F-08 | MOD-STATE | – | INV-14 | TST-INV-14 |
| 9 | REQ-F-09 | MOD-CLK | EVT-RUN-07, 08 | DAT-RUN-02 | TST-UNIT-10 |
| 10 | REQ-F-10 | MOD-TRF, MOD-DEM | – | DAT-TRF-01…05; DAT-DEM-01…05 | TST-UNIT-03 |
| 11 | REQ-F-11 | MOD-ASG | EVT-ASG-01 | DAT-ASG-01…04; INV-12 | TST-CONV-03 |
| 12 | REQ-F-12 | MOD-SIG | – | DAT-SIG-01…03 | TST-UNIT-06 |
| 13 | REQ-F-13 | MOD-WX, MOD-HYD | EVT-WX-01; EVT-HYD-01 | DAT-WX-01, 02; DAT-HYD-01…05; INV-08 | TST-MMS-04 |
| 14 | REQ-F-14 | MOD-IMP, MOD-NET | EVT-IMP-01; EVT-NET-01…03 | DAT-IMP-01…03 | TST-INT-07 |
| 15 | REQ-F-15 | MOD-SCN, MOD-API | API-SCN-01…07, 09; EVT-SCN-01 | DAT-SCN-01 | TST-UNIT-16 |
| 16 | REQ-F-16 | MOD-SCN | EVT-SCN-02 | DAT-SCN-02 | TST-INT-08 |
| 17 | REQ-F-17 | MOD-INT | API-INT-01 | DAT-INT-01 | TST-UNIT-16 |
| 18 | REQ-F-18 | MOD-INT | EVT-INT-01, 02 | DAT-INT-02 | TST-INT-08 |
| 19 | REQ-F-19 | MOD-MET | API-RES-01, 02; EVT-MET-01 | DAT-MET-01, 02 | TST-UNIT-09 |
| 20 | REQ-F-20 | MOD-MET, MOD-API | API-RES-06 | DAT-MET-03 | TST-E2E-02 |
| 21 | REQ-F-21 | MOD-CLK, MOD-STATE | API-RUN-06 | DAT-RUN-01; INV-13 | TST-DET-01 |
| 22 | REQ-F-22 | MOD-CLK, MOD-API | API-RUN-05; EVT-RUN-07 | DAT-RUN-02 | TST-E2E-04 |
| 23 | REQ-F-23 | MOD-RT, MOD-BUS | API-WS-01; EVT-RUN-03 | – | TST-INT-06 |
| 24 | REQ-F-24 | MOD-REP | API-RES-05; EVT-REP-01 | DAT-RUN-03 | TST-E2E-01 |
| 25 | REQ-F-25 | MOD-UQ | API-RUN-01 (tham số ensemble) | DAT-MET-02 | TST-CONV-04 |
| 26 | REQ-F-26 | MOD-UQ | – | – | TST-VAL-05 |
| 27 | REQ-F-27 | MOD-OPT | – | DAT-INT-01 | TST-UNIT-18 |
| 28 | REQ-F-28 | MOD-GAME, MOD-ASG | – | DAT-ASG-01…04 | TST-MMS-06 |
| 29 | REQ-F-29 | MOD-MTR, MOD-POP | EVT-MTR-01, 02 | DAT-MTR-01…06; INV-11 | TST-UNIT-17 |
| 30 | REQ-F-30 | MOD-OPT, MOD-VAL, MOD-DSET | API-CAL-01, 02 | DAT-PRM-01…15 | TST-VAL-01 |
| 31 | REQ-F-31 | MOD-VAL, MOD-REP | API-CAL-02; API-RES-05 | DAT-OBS-01…07; DAT-VAL-03 | TST-VAL-02 |
| 32 | REQ-F-32 | MOD-LLM, MOD-API | API-SCN-08; API-CRT-02 | DAT-SCN-01 | TST-AI-04 |
| 33 | REQ-F-33 | MOD-CORTEX, MOD-INT | API-CRT-01; EVT-CRT-01…03 | – | TST-AI-01 |
| 34 | REQ-F-34 | MOD-CORTEX, MOD-LLM | API-CRT-03 | – | TST-AI-07 |
| 35 | REQ-F-35 | MOD-VAL | EVT-VAL-01 | DAT-VAL-01; INV-01…05 | TST-INV-01 |
| 36 | REQ-F-36 | MOD-VAL | EVT-VAL-02 | DAT-VAL-02 | TST-VAL-07 |
| 37 | REQ-F-37 | MOD-UIOS | – | – | TST-E2E-05 |
| 38 | REQ-F-38 | MOD-UIMAP | API-RES-03; API-CAT-01 | – | TST-E2E-03 |
| 39 | REQ-F-39 | MOD-UISCN | API-SCN-01…07; API-INT-01 | – | TST-E2E-02 |
| 40 | REQ-F-40 | MOD-UIDASH | API-RES-01, 06 | – | TST-E2E-02 |
| 41 | REQ-F-41 | MOD-UI3D | – | – | TST-E2E-09 |
| 42 | REQ-F-42 | MOD-ING, MOD-API | API-ING-04 | DAT-OBS-07 | TST-E2E-06 |
| 43 | REQ-F-43 | MOD-UIOPS, MOD-API | API-OPS-01…05 | – | TST-INT-09 |
| 44 | REQ-F-44 | MOD-PWR, MOD-AIR, MOD-DA, MOD-HYD (diffusive wave), MOD-OPT (MPC) | – | DAT-PWR-01…04; DAT-AIR-01…03; DAT-HYD-06 | TST-VAL-08 |

Quy tắc: một REQ-F chỉ **“xong”** khi TST chính (và các TST phụ ghi ở [07]) **pass** trong CI trên nhánh tích hợp; trạng thái UI không thay thế bằng chứng này (AP-12).

### 13.2 REQ-N → chỗ kiến trúc đáp ứng → test

| # | REQ | Đáp ứng bởi | TST chính |
|---|---|---|---|
| 1 | REQ-N-01 | §11.7; ADR-019, ADR-042 | TST-DET-01 |
| 2 | REQ-N-02 | §12.1–§12.2 | TST-PERF-02 |
| 3 | REQ-N-03 | §8; §12.5 | TST-PERF-04 |
| 4 | REQ-N-04 | §7; §8.3; §12.4 | TST-PERF-05 |
| 5 | REQ-N-05 | §11.3 | TST-INT-11 |
| 6 | REQ-N-06 | §11.1 | TST-SEC-01 |
| 7 | REQ-N-07 | §11.2 | TST-SEC-04 |
| 8 | REQ-N-08 | §4.2 (X14); §11.2 | TST-INT-05 |
| 9 | REQ-N-09 | §11.4 | TST-PERF-09 |
| 10 | REQ-N-10 | AP-14; §11.1 | TST-DOC-04 |
| 11 | REQ-N-11 | §4.3 | TST-INT-10 |
| 12 | REQ-N-12 | §3.4; §5; [CODING_STANDARDS] | TST-CON-03 |
| 13 | REQ-N-13 | §6.5; §11.1 | TST-INT-05 |
| 14 | REQ-N-14 | [02 §12]; [09] | TST-VAL-01 |
| 15 | REQ-N-15 | §3.2; [02 §13] | TST-INV-02 |
| 16 | REQ-N-16 | §4.4; §12.6 | TST-PERF-06 |
| 17 | REQ-N-17 | §4.4; §12.5 | TST-PERF-03 |
| 18 | REQ-N-18 | §9.4 | TST-E2E-07 |
| 19 | REQ-N-19 | AP-07; §1.4 | TST-CON-05 |
| 20 | REQ-N-20 | §6.5; §11.3 | TST-DET-03 |
| 21 | REQ-N-21 | §10.1–§10.3 | TST-AI-02 |
| 22 | REQ-N-22 | §6.5; §13 | TST-E2E-01 |
| 23 | REQ-N-23 | §9.5 | TST-E2E-08 |
| 24 | REQ-N-24 | §13; [PLAN §1] | TST-DOC-01 |

### 13.3 Quyết định (ADR) → nơi áp dụng trong tài liệu này

| Chủ đề | ADR | Mục |
|---|---|---|
| Tier là ràng buộc cứng | ADR-001, ADR-034 | §2.2 |
| Vòng lặp RE:ACT, gate | ADR-002 | §2.3 |
| Đa ngôn ngữ (TS nền tảng + Python lõi) | ADR-003 | §4.1 |
| Kho dữ liệu, ORM theo chủ sở hữu, bus | ADR-004, ADR-005, ADR-009, ADR-010, ADR-011 | §4.1, §6.4, §7 |
| Pin phiên bản, toolchain TypeScript | ADR-006, ADR-007, ADR-008, ADR-028 | §4.1, [03] |
| Frontend, mô phỏng phía server, Tier-0 | ADR-012, ADR-037, ADR-039 | §9 |
| Ingest và giấy phép dữ liệu | ADR-013, ADR-030 | §4.2, §11.2 |
| Xác thực | ADR-014 | §8.1, §11.1 |
| Single-writer, ghép nối qua trung gian, tầm nhìn cùng bước | ADR-015, ADR-041 | §3.3, §6.1 |
| DES lai + đa tốc độ, tiến trình một luồng | ADR-016, ADR-042 | §3.2, §4.4 |
| Mô hình giao thông, SUMO làm đối chứng | ADR-017, ADR-036 | §3.4, [02 §3] |
| Flood-lite → diffusive wave | ADR-018 | §3.4 |
| Tất định và phát lại quyết định | ADR-019, ADR-040 | §10.3, §11.7 |
| Trung thực khi công bố | ADR-020 | §9.5 |
| AI: Cortex, nơ-ron giả thuyết, Council | ADR-021, ADR-022, ADR-023 | §10 |
| Lý thuyết trò chơi, belief theo nhóm | ADR-024, ADR-043 | §10.6 |
| Công cụ memory/graph và thứ tự ưu tiên nguồn sự thật | ADR-025, ADR-026 | [15]–[19] |
| Hợp đồng trước, đặc tả không chứa mã triển khai | ADR-027 | AP-03, §8 |
| Quyền riêng tư | ADR-029 | §11.2 |
| Monorepo | ADR-031 | [03] |
| Quan sát được | ADR-032 | §11.4, [13] |
| Docker Compose trước, K8s sau | ADR-033 | §4.3 |
| Snapshot kịch bản theo nội dung (không để `svc-sim` chạm MySQL) | ADR-038 | §4.2, §7 |
| Bố cục tài liệu và file gộp | ADR-035 | [PLAN §1] |

### 13.4 Chủ đề → tài liệu sở hữu

| Chủ đề | Tài liệu |
|---|---|
| Công thức, thuật toán, bất biến, miền hợp lệ | [02] |
| Cấu hình DB/Queue/Protocol, mã lỗi, bảng pin phiên bản | [03] |
| Yêu cầu, KPI, phạm vi MVP, mục “không xây” | [07] |
| Trường dữ liệu: đơn vị, CRS, nguồn gốc, độ tin cậy | [08] |
| Chiến lược kiểm thử, dung sai, benchmark kiểm định | [09] |
| Hợp đồng I/O module, sự kiện, thứ tự cập nhật chi tiết | [10] |
| Ingestion, kịch bản, khởi tạo thành phố, tái chạy | [11] |
| Vòng đời task, bàn giao AI↔AI, Git, rollback, khôi phục phiên | [12] |
| Metric, log, trace, ngân sách hiệu năng, cảnh báo | [13] |
| ADR, giả định, bằng chứng (EV), rủi ro, bảng bảo toàn kiến thức | [14] |
| Bộ nhớ bền cho agent | [15] |
| Đồ thị tri thức mã nguồn | [16] |
| Giao thức ngữ cảnh của agent | [17] |
| MCP và công cụ ngoài | [18] |
| Toàn vẹn ngữ cảnh, kiểm thử bộ nhớ/đồ thị | [19] |
| Quyền hạn từng AI | [AGENTS_RULES] |
| Quy chuẩn mã | [CODING_STANDARDS] |
| Ma trận task, gate, thứ tự thực hiện | [PLAN] |

---

## 14. Bẫy thường gặp, điểm mở và quy tắc thay đổi

### 14.1 Bẫy thường gặp khi hiện thực hóa (agent PHẢI đọc)

| # | Bẫy | Hậu quả | Quy tắc đúng | Bằng chứng |
|---|---|---|---|---|
| 1 | Chạy `npm i prisma` không pin | kéo về bản RC (`latest` = 8.0.0-rc.23) | pin `7.10.x`, kiểm lockfile | EV-007, EV-008 |
| 2 | Dùng Prisma cho MongoDB | không được hỗ trợ ở Prisma 7 | MongoDB ⇒ Mongoose/PyMongo; Prisma chỉ MySQL `hcos_core` | EV-008 |
| 3 | Giả định TypeScript 7 có API lập trình | hỏng typescript-eslint/công cụ dựa vào API | công cụ dùng alias TS 6.0; TS 7 chỉ để typecheck tùy chọn | EV-010 |
| 4 | Import từ `react-router-dom` | gói đã bị loại ở RR8 | import từ `react-router` và `react-router/dom` | EV-011 |
| 5 | Bật Server Actions / `rewrites` / tối ưu ảnh của Next | bề mặt tấn công đã có CVE nghiêm trọng | tắt như §9.1; audit mỗi release | EV-012 |
| 6 | Cập nhật tài liệu time-series Mongo tùy ý | bị hạn chế (chỉ khớp `metaField`) | thiết kế ghi-một-lần/append; sửa = tạo lô mới | EV-003 |
| 7 | Dùng Pub/Sub cho sự kiện cần bền | mất tin khi không có subscriber | sự kiện bền ⇒ **Streams**; Pub/Sub chỉ cho delta tạm | ADR-011 |
| 8 | Module gọi trực tiếp module khác | phá single-writer, khó tái lập | chỉ qua World State/Event Bus (AP-02) | ADR-015 |
| 9 | Tính vật lý trong trình duyệt | kết quả không tái lập | mô phỏng chỉ ở server; UI chỉ hiển thị/nội suy | ADR-037 |
| 10 | Dùng giờ hệ thống / `random` trong logic mô phỏng | replay lệch | thời gian từ MOD-CLK; RNG từ `SeedSequence` | §11.7 |
| 11 | So sánh số thực bằng `==` trong test | test chập chờn | dung sai tuyệt đối/tương đối theo [09] | TST-UNIT-* |
| 12 | Tin tên thư viện/phiên bản do AI gợi ý | gói không tồn tại hoặc độc hại | xác minh trên registry (tên, ngày, giấy phép) trước khi thêm | §11.1 |
| 13 | Viết code Tier-2 khi G2 chưa pass | vượt phạm vi, nợ kỹ thuật | AP-04; R-INT từ chối merge | ADR-001 |
| 14 | Tuyên bố độ chính xác khi chưa có báo cáo kiểm định | thông tin sai lệch | chỉ công bố số có CI + TST-VAL pass | ADR-020 |
| 15 | Dùng điểm tin cậy như xác suất đúng | quá tin vào Cortex | điểm là **heuristic**, nhãn “tham khảo” | ADR-020, ADR-021 |
| 16 | Giả định API dữ liệu Hà Nội công khai (camera, GTFS, PAM Air, NCHMF) | pipeline hỏng | dùng proxy/tổng hợp có đánh dấu; xác minh nguồn trước | ASM-12, EV-030 |
| 17 | Cho `svc-sim` đọc MySQL | phá ranh giới sở hữu | snapshot kịch bản theo nội dung trên `vol_scn` | ADR-038 |
| 18 | Hợp nhất `healthz` và `readyz` | orchestrator khởi động lại sai | hai endpoint, hai ngữ nghĩa (§11.4) | §11.4 |

### 14.2 Điểm mở (U) và cách khép lại

Mỗi mục **PHẢI** được đóng bằng bằng chứng (ghi vào [14] dưới dạng EV mới hoặc ADR sửa đổi) trước khi các task phụ thuộc bắt đầu.

| # | Hạng mục chưa kiểm chứng | Cách kiểm chứng | Task |
|---|---|---|---|
| 1 | Phiên bản FastAPI/thư viện Python khả dụng trên Python 3.14 (ASM-14) | `uv lock` + chạy test; ghi EV | P1-SIM-01 |
| 2 | Phiên bản Docker/Compose, OpenTelemetry | đo trên máy tham chiếu; ghi EV | P0-DEV-01, P1-OBS-01 |
| 3 | Giấy phép Redis và khả năng tương thích Valkey (ASM-15) | đọc điều khoản bản dùng; thử bộ test bus trên Valkey | P0-ARC-02 |
| 4 | Mongo time-series: chỉ mục 2dsphere/TTL, change streams | thử nghiệm trên 8.0.x | P1-DB-02 |
| 5 | Prisma 7.10 với MySQL 9.7 | CI tương thích (không chặn baseline 8.4) | P1-DB-03 |
| 6 | Thư viện Argon2id, client Redis (ASM-25) | chọn + kiểm thử + ghi EV | P1-AUT-01 |
| 7 | Thư viện UUID v7 | chọn + kiểm thử thứ tự thời gian | P1-ARC-02 |
| 8 | Tool sinh client RTK Query từ OpenAPI; thư viện i18n | so sánh theo tiêu chí; ghi ADR | P1-UI-01, P1-UI-02 |
| 9 | Kiểm kê repo Tier-0 (ASM-23) | liệt kê file, phụ thuộc, điểm nhúng | P1-DEV-02 |
| 10 | Đường đi ngắn biên dịch, Numba/Cython (ASM-24) | benchmark BM-SIM-04 | P2-SIM-02 |
| 11 | Quy mô vùng thí điểm (ASM-08) và máy tham chiếu (ASM-10) | đo số cạnh/ô, RTF | P0-DEV-02, P2-SIM-02 |
| 12 | Nguồn dữ liệu Hà Nội, mưa thiết kế (ASM-12, ASM-18) | tìm nguồn có giấy phép; ghi DST | P3-DAT-01 |
| 13 | Trạng thái thực thi vùng phát thải thấp (EV-024) cho SCN-007 | đối chiếu văn bản/tin chính thức | P4-SCN-02 |
| 14 | Kỹ thuật lớp bản đồ động; engine 3D | thử nghiệm theo tiêu chí §9.4 | P4-UI-03, P8-UI-01 |
| 15 | Timeout Cortex 2 s | đo ở BM-SIM-02 | P7-AI-01 |
| 16 | Mô hình LLM cục bộ khả dụng (ASM-22) | thử nghiệm + ghi EV | P7-AI-02 |
| 17 | Đối chiếu quy định pháp lý (ASM-21): DPIA, phân loại rủi ro AI | ý kiến pháp lý | P9-SEC-01 |
| 18 | Bảng AQI theo quyết định đã ký (EV-026) — chỉ khi vào Tier-2 | đối chiếu văn bản gốc | P10-AIR-01 |

### 14.3 Quy tắc thay đổi tài liệu này

1. Mọi thay đổi **ý nghĩa** (không chỉ chính tả) cần **change request** theo [12], có người duyệt (R-HUM) và ghi ADR nếu đổi quyết định.
2. Đổi/thêm/xóa ID ⇒ cập nhật nơi định nghĩa ở tài liệu sở hữu, chạy `id-lint` (TST-DOC-01), cập nhật [14] Phụ lục bảo toàn kiến thức (TST-DOC-03).
3. Bản vá chỉ sửa một chương cần ghi `version` (semver) và dòng changelog trong [PLAN §17].
4. Tài liệu **không chứa mã triển khai** (ADR-027); sơ đồ, giả mã, bảng, công thức là hợp lệ; hợp đồng máy-đọc nằm trong `packages/contracts`.

* **Core Rendering Engine:** `Three.js` (WebGL) — Xử lý không gian 3D, ánh sáng, đổ bóng, vật liệu PBR (Physically Based Rendering) và khung hình.
* **Model Loaders:**
  * `STLLoader`: Đọc dữ liệu nhị phân (`ArrayBuffer`) hoặc ASCII của tệp `.stl` thành `BufferGeometry`.
  * `OBJLoader`: Phân tích cấu trúc văn bản (`String`) của tệp `.obj` thành nhóm đối tượng `THREE.Group`.
* **Camera Navigation:** `OrbitControls` — Hỗ trợ xoay 360°, thu phóng (zoom) và dịch chuyển (pan) mượt mà.
* **UI & Deep Customization Panel:** Giao diện kính mờ (`Glassmorphism`) định vị tuyệt đối (`position: absolute`) trên góc phải màn hình, liên kết hai chiều với vòng lặp vật lý/mô phỏng (`requestAnimationFrame`).