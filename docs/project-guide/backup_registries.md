# Sao lưu — các sổ đăng ký (R5, R8, R9, R10, R12) của bộ đặc tả Hanoi City OS

> Tạo 2026-11-03T00:54Z. Đây là tài sản làm việc để khôi phục nếu môi trường bị đặt lại; **không** phải tài liệu đặc tả. Nhãn nội bộ R5…R12 chỉ dùng ở đây.

---

## Sổ R12_assign

### REGISTRY R12 — semantics assigned or fixed while writing PLAN (CANONICAL for docs 07, 09, 10, 14; updated 2026-11-02)
Rule: PLAN uses these IDs with the meaning below. The owner doc must define them identically. Not to appear by name ("R12") in any doc text.

## A. Conflicts found in doc 01 (patch in v1.1)
- C1: §13.2 row 7 maps REQ-N-07 -> TST-SEC-04, but §11.1 defines TST-SEC-04 = SQL/NoSQL injection. FIX: TST-SEC-04 stays injection. REQ-N-07 primary test = TST-E2E-06 (citizen-report privacy: consent, coarse cell, TTL, deletion); secondary TST-SEC-06 (redaction of sensitive log fields) and TST-INT-05 (no dataset flagged personal data passes the licence/provenance gate). Doc 07 REQ-N-07 row and doc 01 §13.2 row 7 must be changed accordingly.
- C2: §10.2 lists five shield checks; doc 02 §14.5 lists seven (chi1..chi7). PLAN: P4-SCN-03 builds the five (chi1,2,3,4,6); P7-AI-07 extends to seven (adds chi5 service floor, chi7 cooldown/concurrency/reversal). Doc 01 v1.1 §10.2 must say "bảy kiểm, xem [02 §14.5]".
- C3: API catalogue (doc 01 §8.2) has no endpoint for sensitivity/Pareto results nor for approving Cortex proposals. FIX (no new endpoints): ensemble params = optional fields of API-RUN-01 in v1 (TST-CON-04); CI via API-RES-02; sensitivity and Pareto = artifacts via API-RES-07 (artifact names defined in doc 10); adoption of a Cortex suggestion = branch via API-RUN-05. An in-run "approve" endpoint would be a change request (doc 12) adding an additive v1 endpoint.

## B. TST semantics assigned (not defined in doc 01 text)
- TST-DET-02 = reproducibility of stochastic algorithms and event order: same seed + version triple => identical event order for equal timestamps (full tie-break key) and identical outputs of ensemble / NSGA-II / MPC, independent of worker count and job arrival order. (Used: P2-SIM-04, P5-UQ-02, P5-UQ-04, P7-AI-05, P10-UQ-02; doc 02 matrix row 24.)
- TST-INT-02 = one store, one owner for non-MySQL stores (Mongo via Mongoose/PyMongo; ingest schema via Sequelize); TST-INT-01 = MySQL hcos_core owned by svc-api/Prisma only (AP-11).
- TST-INT-03 = event bus semantics: at-least-once + idempotency key (duplicate = no double apply, metric redelivery_total), DLQ after 5 failed deliveries, MAXLEN respected, per-stream order.
- TST-AI-06 = Council deterministic veto: only C-VER (tests, invariants, lint) can block a merge; red => no merge; opinions of C-PROP/C-PHYS/C-ADV/C-AUD cannot veto.
- TST-AI-08 = service-floor and lever mask (ADR-052). Two profiles: "T1 profile" at G3 (absent sector packs => their levers masked; chi5 evaluated on essential-facility access); "full profile" at G5 (P13 tasks, REQ-F-56). TST-AI-09 = heterogeneous-graph encoder (schema, permutation equivariance rtol 1e-6, absent pack, unknown type => contract error); N/A with EV if the encoder is removed under ADR-022.
- TST-AI-04 also covers the LLM adapter controls of doc 01 §10.4 (input length/char limits, PII filter, no side-effect tools, provider allowlist); TST-AI-05 = prompt injection in scenario text.
- TST-DOC-01 = id-lint; TST-DOC-02 = plan-lint + reference check "[NN §k]" resolves; TST-DOC-03 = knowledge-retention table (doc 14 App. A) has no orphan heading; TST-DOC-04 = pin check.
- TST-CTX-01 = agent memory policy (doc 15; task MEM-01); TST-CTX-02 = dev tools: telemetry off, no code egress except local model (doc 01 §11.1, EV-019, EV-021; doc 18); TST-CTX-03 = code-intelligence graph queries (doc 16; GRAPH-01); TST-CTX-04 = context pack per task (doc 17; CTX-01); TST-CTX-05 = context integrity/validation (doc 19; VAL-01); TST-CTX-06..08 reserved for docs 18/19 (assign when writing them: MCP allowlist/permissions; indirect injection through tool output or memory; stale-context detection).
- TST-VAL-08 sub-cases (doc 09 must list all five): (a) IEEE test case N-1; (b) dam-break analytic (diffusive wave); (c) Gaussian plume analytic; (d) EnKF/PF twin experiment (recover a known state); (e) MPC vs open-loop on a reference case.
- TST-VAL-01 calibration (REQ-F-30); TST-VAL-02 traffic validation GEH/RMSE/wMAPE on held-out set (REQ-F-31); TST-VAL-03 flood validation NSE/PBIAS/RSR/POD/FAR/CSI (G2 cond. 2); TST-VAL-04 metro validation (illustrative until data, EV-025, PIPE-07); TST-VAL-05 Morris/Sobol on analytic functions; TST-VAL-07 conformal coverage/ACI/trust.
- TST-UNIT-04 = IDM + MOBIL; TST-UNIT-15 = Cortex action space, mask, shield chi1..chi7; TST-UNIT-17 = metro + synthetic population (REQ-F-29).

## C. Task-design decisions (PLAN)
- P7 stage C (constrained RL) has NO task in v1.0; opens only by change request after A and B pass TST-AI-03.
- ADR-022 (gated neuromodulated cell graph) kept only if it passes doc 02 §14.7 five-condition rule; else removed and stage A stays.
- G3 evidence = TST-AI-01..09 (+TST-UNIT-15, TST-VAL-07) with the T1 profile of TST-AI-08 and the N/A rule of TST-AI-09.
- P6 splits validation: P6-SIM-01 traffic (TST-VAL-02), P6-SIM-02 flood (TST-VAL-03); P6-ING-01 file-based observation importer (no public API assumed).
- Metro Hà Nội has no public API (EV-025): illustrative numbers labelled via PIPE-07 until licensed data exists.
- P9 values 100 m grid and 90-day TTL stay U until P9-SEC-01 closes; legal texts EV-022 read via search results only (W).

## D. Forward contracts for doc 10 / doc 14
- Doc 10 must define artifact names for sensitivity and Pareto outputs and the channel for Cortex explanations to the UI (event payload or report section).
- Doc 14 must record: ADR for 3D engine (P8-UI-01), UUID v7 library, FastAPI pin, local-LLM availability (ASM-22), Cortex timeout (BM-SIM-02) as EV/ADR results of the matching tasks.

## E. STR pack and P13 assignments (added 2026-11-03; PLAN §16.0 is the visible copy)
- DAT-STR-01..06, EVT-STR-01..02, E-STR-001..004, TST-STR-01..06: meanings are in the '#'-column table of PLAN §16.0. Docs 03, 08, 09, 10, 20 (§10) must define them identically; PLAN only references them.
- MOD-STR = outer loop (no slot, no World State write, AP-01). A STRESS campaign = a run kind (optional fields in the scenario schema and API-RUN-01 in v1, TST-CON-04); NO new endpoint; results = artifacts via API-RES-07 (names in doc 10). Needing a dedicated endpoint = change request (doc 12).
- Mandatory label "KHÔNG PHẢI DỰ BÁO" (ADR-047) + sample size + coverage + validity domain + version triple on every STRESS output; missing => E-STR-004 and export blocked. Vulnerability results (min failing scenarios, criticality rankings): ROLE-PLANNER and above only (ADR-050).
- KPI assignment: KPI-16, 17, 19 -> P11-SCN-01; KPI-18, 20..23 -> P12-SCN-01 (KPI-21 also acceptance of P12-HLT-04); KPI-24 (cascade scale + R_c(t), doc 02 §8.5 and §15) and KPI-25 (composite multi-sector index + service-floor flag, §15.3) -> P13-SCN-01 together with KPI-11/12 for multi-sector.
- TST-UNIT-09 (doc 02 §15.11): R = 0.8750, TTR = 3.600 h (linear) / 0.8773, 4.605 h (exp), R_comp = 0.898437 with water floor flag ON, viability N* = 12. TST-UNIT-02: Brandes betweenness + k-core vs brute force. TST-UNIT-08: p_c<k> = 2.4554 +- 0.0005 and bit-exact deterministic cascade. TST-CONV-04: percolation ER theory and SIR S = 0.7968 within 3 SE.
- EWS (doc 02 §15.9): w, s, B and detrending are U; idealised test T=3000, w=200, s=10, 200 reps: tau >= 0.7 when rho rises 0.50->0.98; null 95 % quantile ~ 0.3 +- 0.05; no tau > 0.5 under null; advisory only (EV-068 for false positives). Test id = TST-STR-04.
- SCN-011..022 = multi-sector sample scenarios (task P13-DAT-02); contents in doc 11; each lists the enabled packs. SCN-001..010 stay with P4-DAT-01.
- Gate file for the last phase = docs/gates/G5.md (no separate P13.md). P13 has 25 tasks.

---

## Sổ R5

### REGISTRY R5 — amendments found 2026-10-18 while closing doc 01 (CANONICAL; supersedes R1–R4 on conflict)

## TST amendments (fix mismatches between REQ and TST in R3)
- TST-UNIT-10 = CLK/DES queue + checkpoint + rollback (injected violation ⇒ Δt halving ≤3) → REQ-F-09 primary = TST-UNIT-10 (NOT TST-INV-08; INV-08 = water volume balance).
- ADD TST-UNIT-18 = OPT (ε-constraint / NSGA-II on known Pareto front) → REQ-F-27 primary = TST-UNIT-18.
- ADD TST-DOC-04 = pin check (lockfiles present, no floating tags `latest`, image digests) → REQ-N-10.
- ADD TST-PERF-09 = observability smoke (each service exposes /metrics; trace_id propagates API→bus→sim) → REQ-N-09.
- ADD TST-INT-10 = compose smoke (stack up, healthz/readyz green, minimal E2E) → REQ-N-11 (also G0).
- ADD TST-INT-11 = fault injection (kill redis/mongo/mysql/worker/cortex; expected degradation per 01 §11.3) → REQ-N-05.
- ADD TST-E2E-07 = i18n VN/EN + accessibility (axe) → REQ-N-18.
- ADD TST-E2E-08 = honesty UI (uncertainty, validity domain, version triple on every results view; no "100 %") → REQ-N-23.
- ADD TST-E2E-09 = 3D view (P8): DEM terrain + 30 000 edges ≥ 30 fps → REQ-F-41.
- ADD TST-VAL-08 = Tier-2 validation suite (defined at P10 entry: IEEE test case N-1, dam-break analytic, analytic Gaussian plume) → REQ-F-44.
Final TST counts: UNIT 01–18 · INV 01–14 · CONV 01–04 · MMS 01–10 · DET 01–05 · CON 01–06 · INT 01–11 · E2E 01–09 · GOLD 01–04 · REG 01–03 · VAL 01–08 · PERF 01–09 · SEC 01–09 · AI 01–07 · CTX 01–08 · DOC 01–04 = 129 tests.

## Task ids already referenced by 01 (PLAN MUST define): P1-BUS-01, P1-DEV-02 (legacy Tier-0 inventory), P1-UI-01 (RTK Query codegen tool choice), P1-UI-02 (i18n library choice), P4-UI-03 (dynamic map layer technique), P8-UI-01 (3D engine ADR).
## Open "U" items from 01 to carry into 14/PLAN: FastAPI version; UUID v7 library; Mongo change streams use (decide in 03); Cortex timeout 2 s (BM-SIM-02); SharedArrayBuffer avoided.

## Where the knowledge-retention table lives: 14 Appendix A (source section → target doc), checked by TST-DOC-03. Build it from source heading greps when writing 14.
## ERR note: E-SIM-007 = compute/resource budget exceeded (time, RAM, disk quota) — also used for disk-quota stops. No new ERR ids.
## 01 doc-control must say ADR-001…043 (not 042).

## FORWARD REFS from doc 01 (task ids PLAN MUST define; AREAs added: AIR, PWR, WX)
P0-DEV-01 (record Docker/Compose versions) · P0-DEV-02 (measure reference machine) · P0-ARC-02 (Redis licence/Valkey check) · P1-ARC-02 (UUID v7 lib) · P1-AUT-01 (Argon2id + redis client choice) · P1-BUS-01 (bus + bench BM-BUS-01) · P1-DB-02 (Mongo TS 2dsphere/TTL/change-streams test + BM-DB-01) · P1-DB-03 (Prisma7×MySQL9.7 compat CI) · P1-DEV-02 (legacy Tier-0 inventory) · P1-OBS-01 (OpenTelemetry versions/setup) · P1-SEC-01 (ASVS L2 clause mapping) · P1-SIM-01 (svc-sim skeleton + uv lock + FastAPI pin) · P1-UI-01 (RTK Query codegen choice) · P1-UI-02 (i18n lib) · P2-SIM-02 (sizing, BM-SIM-01/02/04, SP library, Numba) · P3-DAT-01 (Hanoi data sources + design rainfall) · P4-QA-02 (BM-API-01) · P4-SCN-02 (SCN-007 LEZ verify) · P4-UI-03 (dynamic map layer) · P5-UQ-01 (BM-SIM-03 ensemble scaling) · P7-AI-01 (Cortex timeout measure) · P7-AI-02 (local LLM availability) · P8-UI-01 (3D engine ADR) · P9-SEC-01 (legal/DPIA review) · P10-AIR-01 (VN AQI vs signed decision)
## Lint rule names referenced (CODING_STANDARDS MUST define): owner-check, import-graph (no sim/<A>→sim/<B>), no-wallclock, id-lint (tools/id-lint).
## Catalogue edits applied to 01 §5: MOD-CLK += REQ-F-21/22; MOD-OPT += calibration (REQ-F-30); MOD-VAL += REQ-F-31; MOD-DSET += REQ-F-30; MOD-ING += REQ-F-42.

---

## Sổ R8

### REGISTRY R8 — EVIDENCE FOR DOC 20 (EV-036…EV-057). Retrieved 2026-10-26 (UTC+7). CANONICAL for these EV ids until doc 14 defines them (EV ids may only be DEFINED in doc 14).

## 0. Method and honesty rules
- Tools: WebSearch (returns link lists only) + WebFetch (returns a SMALL-MODEL EXTRACTION of the page, not the page). Numbers below are exactly as extracted, each with the sentence/paragraph the tool reported; they are NOT re-read from the raw page. => level labels:
  - W2 = two independent sources agree (or source + peer-reviewed paper); W1 = one source, extraction quotes the sentence; S = secondary/news summarising an official body; X = extraction states "not stated" (=> the number is U).
- A fact that a source did NOT state stays U (never filled from memory): see §3.
- Conflicts are kept (never silently resolved): see column "caveat".
- Fetch failures: Wikipedia "Typhoon_Yagi_(2024)" = URL_NOT_ON_ALLOWLIST (not retried); 3 fetches hit "session limit" on 2026-10-25 15:17Z and were redone on 2026-10-26.

## 1. Hanoi facts (EV-036…EV-052)
| EV | claim (as extracted) | source(s) | level | caveat | planned use in doc 20 |
|---|---|---|---|---|---|
| EV-036 | Red River at Hà Nội (Long Biên) alert levels: BĐ1 = 9.5 m, BĐ2 = 10.5 m, BĐ3 = 11.5 m | vnreview.vn/threads/bao-dong-lu-song-hong-o-ha-noi-duoc-kich-hoat-dua-tren-muc-nuoc-nhu-the-nao.47470 ("Mực nước tương ứng với cấp báo động 1: 9,5m / 2: 10,5m / 3: 11,5m"); news.tuoitre.vn red-river-rises-to-1076-meters (BĐ2 10.5 m, BĐ3 11.5 m); JARQ 55(2):147–160 (Sai Hong Anh, Tabata, Hiramatsu, Harada 2021) lists 9.5/10.5/11.5 m "at Long Bien station" | W2 | JARQ page does not itself say Long Biên = "the Hà Nội gauge"; gauge datum not stated | §2 HAZ river-stage forcing, §9 EMG evacuation triggers |
| EV-037 | Yagi, Hà Nội: Red River 10.76 m at 06:00 on 11-Sep-2024; peak 11.3 m on 11-Sep (NCHMF, via VIR); "20-year high" (UN RCO update no.2, 12-Sep) | news.tuoitre.vn red-river-rises-to-1076-meters (14:20 GMT+7 11-Sep-2024); vir.com.vn hanoi-endures-widespread-impact-from-typhoon-yagi-114544-114544.html; vietnam.un.org/en/node/278508 | W2 (10.76 m is a single reading, 11.3 m a single peak) | station name not stated in VIR; RFA says forecast for 19:00 11-Sep was "0.35 m below BĐ3" (=> 11.15 m if BĐ3 = 11.5 m) — consistent with a 11.3 m peak only if peak came after 19:00 or forecast was low; treat 11.3 m as S | §2.3 river stage, §10 back-test target (G5) |
| EV-038 | Yagi Hà Nội: "over 20,000 fallen trees citywide" (12-Sep, Hà Nội Construction Dept); a later paragraph "8,700 fallen trees in urban areas, about 1,900 restorable"; Long Biên Bridge closed to vehicles 10–13 Sep; Red River mudflats evacuated 12-Sep; thousands of households in Bắc Từ Liêm, Tây Hồ, Hoàn Kiếm relocated; dykes in 11 districts at heightened risk | vir.com.vn (as above); news.tuoitre.vn (11 districts, Hoàn Kiếm power cut for safety) | W1/S | two tree figures not reconciled by the source (city-wide vs urban) | §3 VUL repair-load example; §9 EMG |
| EV-039 | Yagi: landfall Sat 7-Sep-2024 in Quảng Ninh/Hải Phòng; max sustained wind 133–148 km/h (Beaufort 12–13), gusts level 15 (Vietnamese forecasters); ≥330 dead and missing in VN (13-Sep, VDDMA via Baochinhphu); ≥140,000 houses damaged, 130,000 evacuated; "around 6.1 million customers experienced power outage"; northern-Vietnam loss VND 40 trillion (US$1.62 bn) as of 16-Sep; UN RCO: 221 power sections and >5,305 poles damaged | vietnamnews.vn/society/1662538 (wind, landfall); en.baochinhphu.vn print article 111240913090046148 (330, 140,000, 6.1 M); guycarp.com Typhoon-Yagi-09-2024 (VND 40 tn; 7-Sep landfall near Quảng Ninh); vietnam.un.org node 278508 | W2 for landfall date/place; W1 for the rest | casualty counts differ by date (199+128 missing on 12-Sep UN; ≥292 killed + >38 missing Guy Carpenter later; ≥330 dead+missing 13-Sep) — time-stamped; "6.1 M customers" = whole storm, not Hà Nội | §2.4 wind forcing, §5 power/telecom, §10 back-test |
| EV-040 | 2008 flood: rain 30-Oct→4-Nov-2008, "heaviest in 24 years", worst in Hà Nội since 1984; 18 dead in Hà Nội (incl. 3 children); up to 1 m of water in streets, transport halted; Hà Nội damage "exceeded 3 trillion VND" (≈US$177 M) | en.wikipedia.org/wiki/2008_Vietnam_floods (extraction) | S (Wikipedia; national death toll conflicting 55 vs 66 in the page itself) | NO rainfall mm in the extraction => rainfall total U | §2.2 IDF anchor (only as "event exists"), §10 |
| EV-041 | 30-Sep-2025 record rain: 300–400 mm in "nearly one day" in many areas, >500 mm locally; Ô Chợ Dừa ≈527 mm; design rainfall 310 mm/2 days (Ô Chợ Dừa exceeded by ≈170 %, Hai Bà Trưng 407 mm = 131.5 % over); ≈116 flooded points; Yên Nghĩa pumping station 120 m³/s (not at full operation), Liên Mạc 170 m³/s under construction; total head-work capacity >164 m³/s | vov.vn/xa-hoi/vi-sao-ha-noi-ngap-nang-sau-tran-mua-lich-su-ngay-309-post1234481.vov (published 02-Oct-2025) | W1 | year inferred from publication date; gauge name for 527 mm not stated; "exceeded by 170 %" wording ambiguous (ratio 2.7 vs 1.7) — keep both raw numbers (527, 310), not the percentage | §2.2 black-swan example (exceedance of design storm), §4/§7 drainage-stress example |
| EV-042 | 2012 drainage master plan design rainfall ≈310 mm in 2 days, return period 10 years (statement by NA delegate Lê Văn Đức); present drainage meets ≈20 % of required capacity; regulating-lake area ≈18 % of plan; 100-year vision plan: >8,000 ha of lakes | daibieunhandan.vn/giai-quyet-tinh-trang-ung-ngap-tren-dia-ban-thu-do-10423733.html | S | political statement, not the plan document; date of article not stated | §2.2 (design-storm convention), doc 02 §7 pointer |
| EV-043 | Northern power shortage June 2023: shortfall "about 4,350 MW, average 30.9 million kWh/day"; regional demand 23,500–24,000 MW; northern system capacity 17,500–17,900 MW incl. 2,500–2,700 MW from centre/south; hydro 3,110 MW = 23.7 % (6-Jun); thermal 11,934 MW = 76.6 %; if Hòa Bình hits dead level a further 5,000–7,000 MW lost; Hà Nội and Bắc Ninh among areas with blackouts | vietnamnews.vn/society/1549551 (9-Jun-2023) | W1/S (MoIT figures quoted) | rolling-blackout duration, customers and priority rules NOT stated => U | §5.4 load-shedding rotation example, §10 |
| EV-044 | Hà Nội record daily electricity consumption 103.3 million kWh on 14-Jun-2024 (previous record 101.133 million kWh, 2023); attributed to prolonged heat wave; peak MW not stated | en.evn.com.vn/d6/news/Hanois-power-consumption-sets-new-record-66-163-4155.aspx | W1 | peak power (MW) U; ⇒ mean power = 103.3e6 kWh/24 h ≈ 4.30 GW is COMPUTED by us (label C), not a source figure | §5.3 heat-driven demand |
| EV-045 | Sông Đà water-plant contamination: residents reported smelly tap water "since around 8:00 am on 10-Oct-2019"; suspected cause truck dumping engine oil into a stream in Hòa Bình (reported night of 8-Oct); "high level of waste oil" in lab tests; affected districts Hà Đông, Thanh Xuân, Hoàng Mai, Nam Từ Liêm; residents had bought water for ≈5 days as of 15-Oct; tanker queues | news.tuoitre.vn/illegal-oil-dump-likely-behind-smelly-tap-water-in-hanoi-10351564.htm | W1 | households affected, plant capacity, duration of end NOT stated => U; company named "Song Da Water Investment JSC" in source | §4.8 water-quality event, §10 |
| EV-046 | Hà Nội centralised water: total design capacity ≈1.69 million m³/day; 2025 average demand ≈1.42 million m³/day; summer peak >1.54 million m³/day; Hanoi Clean Water Co. serves ≈4 million people in 16 urban/suburban districts, avg 766,400 m³/day (peak 807,000); Sông Đà plant avg 316,198 m³/day (peak 356,198), phase II → 600,000 m³/day by Q4-2025; Đuống plant "maximised at 300,000 m³/day"; Bắc Thăng Long 150–160 k (to 180 k); groundwater backup 100–110 k m³/day | hanoitimes.vn/hanoi-improves-access-to-clean-water-amid-summer-heat.730043.html | W1/S | network losses NOT stated; "16 districts" predates 2025 reorganisation | §4 WTR scale, §8 SUP (water as essential good) |
| EV-047 | Khương Hạ fire, Thanh Xuân, 12-Sep-2023 ≈23:30: 56 dead (10 children), 37 injured, >100 rescued; ≈150 residents; alley too narrow for fire trucks; police (19-Sep-2023): short circuit "in an electrical wire to the battery of a gas-powered motorbike" at the southern wall; owner Nghiêm Quang Minh sentenced to 12 years (14-Mar-2025); officials 30 months–7 years | en.wikipedia.org/wiki/2023_Hanoi_building_fire (extraction); search results also list vietnamnews.vn/society/1688579 (56 killed), rfa.org (12-year sentence) | W2 for 56 deaths | floors/apartment counts inconsistent inside the extraction (9 storeys vs "built 10") — not used | §2.6 fire hazard (ignition-to-escape chain), §9 EMG access/response |
| EV-048 | Seismic hazard Hà Nội: PSHA (Nguyen A.D. et al., VJMST 17(4B):82–95, 2017): max rock PGA ≈0.13 g at 10 %/50 yr ("≈500-year"), MSK-64 intensity VIII; Hà Đông with local site effect 0.13–0.17 g; dominant periods 0.6–1.2 s; Vs30 171–254 m/s; sediment thickness 30–75 m. Pham T.T. & Nguyen H.P. (VJES 41(4):321–338, 2019): PSHA with CRISIS2015, GMPEs Campbell–Bozorgnia 2008 and Akkar et al. 2014, intensity VII–IX MSK-64 for 475/975/2475/9975-yr | vjs.ac.vn/jmst/article/view/12996 ; vjs.ac.vn/jse/article/view/14235 (abstract level) | W1 each (abstract level; two papers disagree on range: 0.13 g/VIII vs VII–IX) | numeric g maps NOT in the abstract of the 2019 paper => per-district PGA = U | §2.5 earthquake PGA |
| EV-049 | Land subsidence: Dang V.K., Doubre C., Weber C., Gourmelen N., Masson F., NHESS 14:657–674 (2014): ALOS InSAR 2007–2011, "up to 68.0 mm yr⁻¹"; hot spots Hoàng Mai, Hà Đông–Thanh Xuân, Hoài Đức–Từ Liêm; north bank of Red River stable; link to aquifer pumping (Qp aquifer drop after 2008) | nhess.copernicus.org/articles/14/657/2014/ | W1 (peer-reviewed abstract-level) | typical rate not stated; ALOS period ≠ today | §2.7 slow hazard; §3.5 asset settlement |
| EV-050 | Administrative reorganisation: after reorganisation Hà Nội has 126 commune-level units = 51 wards (phường) + 75 communes (xã) (Art. 1 para 127, Resolution 1656/NQ-UBTVQH15, based on Government Project 369/ĐA-CP of 9-May-2025) | thuvienphapluat.vn/hoi-dap-phap-luat/tp-ha-noi-co-bao-nhieu-xa-phuong-sau-sap-nhap-138085012.html | W1 | effective date NOT stated on the page (=> U; commonly 1-Jul-2025); district level abolished — not stated on the page | doc 08 admin boundaries; doc 20 §1 (spatial keys) |
| EV-051 | Heat records (older): 3-Jun-2017 Hà Đông 42.0 °C, Láng 41.5 °C; previous records Hà Đông 39.8 °C (2008), Láng 40.4 °C (1971); humidity ≈40 % | vnexpress.net/ha-noi-nong-nhat-46-nam-qua-3594474.html | W1 | 2017, not the latest record; heat index NOT stated; later records (2019/2023/2024) U | §2.5 heat wave anchor (labelled 2017) |
| EV-052 | GRDP: article says 2024 growth "projected to hit 6.5 percent, representing y/y increase of 6.27 percent" (internally inconsistent); per-capita baseline 2025 US$6,990–7,030 is a TARGET; GRDP absolute, shares, population NOT stated | thanglong.chinhphu.vn/ha-nois-grdp-growth-to-hit-over-65-in-2024-110241204162648388.htm | X | ⇒ all ECO baselines are U / synthetic until GSO/Cục Thống kê Hà Nội tables are fetched | §7 ECO (flag VERIFY-BEFORE-USE) |

## 2. Method references (EV-053…EV-057) — existence + bibliographic data verified
| EV | reference | what was verified | level | planned use |
|---|---|---|---|---|
| EV-053 | Marchau, Walker, Bloemen, Popper (eds.) 2019, *Decision Making under Deep Uncertainty: From Theory to Practice*, Springer, open access (CC BY), 18 chapters; Lempert "Robust Decision Making (RDM)" pp. 23–51; Haasnoot–Warren–Kwakkel "DAPP" pp. 71–92; Ben-Haim "Info-Gap" pp. 93–115; de Neufville–Smet "EOA" pp. 117–132 | link.springer.com/book/10.1007/978-3-030-05252-2 (publisher page) | W1 | §10 DMDU/RDM |
| EV-054 | Hallegatte 2008, Risk Analysis 28(3):779–799 (ARIO adaptive regional input–output, Katrina); Haimes & Jiang 2001, J. Infrastruct. Syst. 7(1):1–12 (Leontief-based risk model, ASCE DOI 10.1061/(ASCE)1076-0342(2001)7:1(1)); Haimes et al. 2005 J. Infrastruct. Syst. 11(2):67–79 and 80–92 (IIM theory + application) | ideas.repec.org/a/wly/riskan/v28y2008i3p779-799.html ; ascelibrary.com DOI listings | W1 (listing level; equations NOT re-read from the papers: formulas used are textbook T and checked by script C) | §7 ECO |
| EV-055 | Rinaldi, Peerenboom, Kelly 2001, "Identifying, understanding, and analyzing critical infrastructure interdependencies", IEEE Control Systems Magazine 21(6):11–25 | OSTI 949367 / Fraunhofer CIPedia listings (search results only) | W1 (existence; page not fetched) | §1 dependency taxonomy |
| EV-056 | Holland 1980, "An analytic model of the wind and pressure profiles in hurricanes", Monthly Weather Review 108:1212–1218 | UCAR impacts listing (search results only) | W1 (existence) | §2.4 wind profile (formula T; checked by script C) |
| EV-057 | Luo & Wang 2003, "Measuring spatial accessibility to healthcare: two-step floating catchment area", Environment and Planning B 30(6):865–884 | ideas.repec.org/a/sae/envirb/v30y2003i6p865-884.html (search result) | W1 (existence) | §6 HLT accessibility |
(EV-058…EV-060 reserved.)

## 3. Items that REMAIN UNVERIFIED (must carry VERIFY-BEFORE-USE in doc 20 / doc 08)
- Rainfall total (mm) of the Nov-2008 Hà Nội flood; households affected by Sông Đà 2019; duration of 2023 rolling blackouts and rules; Hà Nội peak MW; per-district PGA (g) maps; heat records after 2017; GRDP absolute and sector shares; Hà Nội population and hospital beds; effective date of the 2025 reorganisation; network losses of Hà Nội water; Red River gauge datum and design flood level of the dyke (JARQ page "not stated"); IDF curves of Hà Nội stations (not fetched).
- Typhoon Yagi wind in Hà Nội (gust m/s at a Hà Nội station) not found; only coastal sustained 133–148 km/h (Vietnamese scale) and level-15 gusts.

## 4. Planned EV usage map (for doc 14 EV register)
| doc-20 § | EV |
|---|---|
| §1 | EV-050, EV-055 |
| §2 | EV-036, EV-037, EV-039, EV-040, EV-041, EV-042, EV-047, EV-048, EV-049, EV-051, EV-056 |
| §3 | EV-038, EV-049 |
| §4 | EV-041, EV-045, EV-046 |
| §5 | EV-039, EV-043, EV-044 |
| §6 | EV-057 |
| §7 | EV-052, EV-054 |
| §8 | EV-046 |
| §9 | EV-036, EV-038, EV-047 |
| §10 | EV-037, EV-039, EV-040, EV-041, EV-043, EV-045, EV-053 |

## 5. Addendum 2026-10-27 (EV-058, EV-059; retrieved 2026-10-27 UTC+7)
| EV | claim (as extracted) | source | level | caveat | planned use |
|---|---|---|---|---|---|
| EV-058 | Heat-wave risk: level 2 applies when daily max temperature is "phổ biến từ 37 - 39 độ C", lasting "liên tục từ 2 - 3 ngày trở lên", "trên diện rộng, thường từ 2 tỉnh trở lên" (quote of NCHMF director Mai Văn Khiêm); the page states general heat-wave warning level = 1 and level 2 only for Nghệ An–Huế | baohatinh.vn/vi-sao-co-quan-khi-tuong-canh-bao-rui-ro-thien-tai-muc-2-voi-nang-nong-dien-rong-post308930.html | S (single news quote; extraction) | 35 C threshold, level-1 definition and Decision 18/2021/QĐ-TTg NOT stated on the page => U | §2.5 heat categories |
| EV-059 | TCVN 7957:2008: rainfall intensity "được tính toán theo TCVN 7957:2008" as a function of duration t and return period P (paper on correlation of rain intensity and rain repetition cycle) | vjol.info.vn/amc/article/view/92139 (abstract page) | X for the formula (extraction: formula, units, Hà Nội A/C/b/n NOT stated) | formula form q=A(1+C lgP)/(t+b)^n is recalled, NOT verified => U | §2.2 IDF (project uses doc 02 form a/(d+b)^c) |

## 6. Addendum 2026-10-29 (EV-070…EV-072; for doc 20 §3)
| EV | claim (as extracted) | source | level | caveat | planned use |
|---|---|---|---|---|---|
| EV-070 | FEMA Hazus Earthquake Model Technical Manual (Hazus 6.1) exists as a FEMA PDF; fragility structure (lognormal fragility per damage state; states none/slight/moderate/extensive/complete) is textbook | fema.gov/sites/default/files/documents/fema_hazus-earthquake-model-technical-manual-6-1.pdf (listed in search results; content NOT extracted) | existence W1; content X ⇒ formula label T | no Hazus parameter value is used; all medians/dispersions in doc 20 §3 are U | §3.3 structure |
| EV-071 | JRC Global flood depth-damage functions: Huizinga, J., De Moel, H., Szewczyk, W. (2017), EUR 28552 EN, JRC105688, doi:10.2760/16510 (citation from deltares hydromt_fiat page). Asia damage fractions at depths 0,0.5,1,1.5,2,3,4,5,6 m: residential 0,.33,.49,.62,.72,.87,.93,.98,1; commerce 0,.38,.54,.66,.76,.88,.94,.98,1; industry 0,.28,.48,.63,.72,.86,.91,.96,1; infrastructure(roads) 0,.25,.42,.55,.65,.80,.90,1,1; agriculture 0,.17,.37,.51,.56,.69,.83,.97,1 (Tables 3-2,3-6,3-11,3-16,3-19). Max damage Asia (2010 prices): residential 111, commerce 138, industry 114, agriculture 0.03 EUR/m2; infrastructure 4 EUR/m2 (Table 3-21) vs 17 EUR/m (sec. 3.2.5). Quote: "The average maximum damage for Asia is 111 €/m2 (2010) compared to 750 €/m2 (2007) in Europe." | core.ac.uk/download/132627018.pdf (WebFetch 2026-10-29; first 100000 of 106972 chars read) | W1 | table values read once by a summarising model: cross-check Tables 3-2/3-6/3-11/3-16/3-19 before any calibration use; infrastructure max-damage ambiguous ⇒ U | §3.4.2 |
| EV-072 | Scheduling literature exists: Kawaguchi & Kyan 1986 "Worst Case Bound of an LRF Schedule for the Mean Weighted Flow-Time Problem", SIAM J. Comput. 15(4) (doi 10.1137/0215081); Graham 1969 "Bounds on Multiprocessing Timing Anomalies", SIAM J. Appl. Math.; Eastman, Even, Isaacs 1964 "Bounds for the Optimal Scheduling of n Jobs on m Processors", Management Science 11(2):268–279 | epubs.siam.org/doi/10.1137/0215081; scilit Graham; ideas.repec.org/a/inm/ormnsc/v11y1964i2p268-279.html (search results; text NOT extracted; two follow-up fetches failed or did not state the bound) | existence W1; numeric bounds (1+sqrt2)/2, 4/3-1/(3m), EEI inequality = T (script check: EEI <= OPT in 180/180 small instances) | Smith 1956 and Bruno–Coffman–Sethi 1974 not looked up (T) | §3.6.4 |

---

## Sổ R9_doc_missions

### REGISTRY R9 — USER-VERBATIM MISSION STATEMENTS PER DELIVERABLE (re-sent by the user 2026-10-26 10:46 and 15:56 local). Every doc MUST open (right after doc-control) with a "Sứ mệnh (nguyên văn yêu cầu)" block quoting its line below, then say how the doc meets it.

## A. Standing instruction (verbatim, 2026-10-26 10:46 local)
"Mặc dù 2 file txt trên là định dạng text txt nhưng mà được viết theo dạng md file (markdown file) do đó hãy đọc và xử lý 2 file trên như file md vì 2 file txt trên là cốt lõi quan trọng nhất sau đó tiếp tục prompt sau là bổ sung là prompt cũ: xuất kết quả ở 1 file md duy nhất mà không bị mất kiến thức và hợp lý sao cho ai có thể dùng tốt, yêu cầu ai dùng được đọc hiểu và tận dụng được, chi tiết, nâng cao, kết hợp tra cứu online và hợp lý với hệ thống trên (phần không có code, bỏ và không tận dụng code ở câu trả lời trên)."
=> operational reading (decided, ASM-02): (1) every .txt/.md attachment is Markdown and core; (2) separate files per deliverable AND one merged `HANOI_CITY_OS_SPEC_BUNDLE.md` that loses no knowledge; (3) no code in the spec (tables, pseudocode, LaTeX, ASCII, declarative config); do not reuse code from earlier answers; (4) detailed, advanced, online-verified; (5) usable by any AI without hallucination.

## B. Core deliverables (verbatim one-liners)
| file | verbatim line |
|---|---|
| 01_SYSTEM_ARCHITECTURE.md | Cấu trúc hệ thống, API Contracts, Microservices |
| 02_MATH_AND_PHYSICS.md | Công thức toán học, mô hình vật lý, thuật toán lõi |
| 03_TECHNICAL_SPECS.md | Cấu hình DB, Queue, Protocols |
| PLAN.md | File Ma trận Task trung tâm (Dạng chuyên nghiệp chi tiết hết mức có thể để mọi ai có thể làm theo mà không ảo giác hay lỗi) |
| AGENTS_RULES.md | Quy tắc phân quyền tuyệt đối cho từng AI |
| CODING_STANDARDS.md | Quy chuẩn code cho toàn bộ dự án |

## C. Numbered deliverables 07–14 (verbatim; "Ngăn …" = the failure the doc must prevent)
| file | mission (verbatim) | prevents (verbatim) |
|---|---|---|
| 07_REQUIREMENTS_AND_ACCEPTANCE.md | Xác định sản phẩm phải làm gì, phạm vi MVP, tính năng chưa làm, yêu cầu hiệu năng và tiêu chí nghiệm thu có thể kiểm chứng. | Ngăn AI tự mở rộng phạm vi hoặc tuyên bố hoàn thành khi mới làm được giao diện. |
| 08_DATA_DICTIONARY_AND_PROVENANCE.md | Định nghĩa từng trường dữ liệu, đơn vị, hệ tọa độ, độ phân giải không gian và thời gian, nguồn gốc, độ tin cậy, dữ liệu thiếu và cách biến đổi dữ liệu. | Ngăn module giao thông hiểu khác đơn vị hoặc thời gian so với module ngập lụt. |
| 09_TESTING_AND_VALIDATION.md | Định nghĩa unit test, integration test, kiểm thử bất biến vật lý, kiểm thử hồi quy, đối chiếu dữ liệu thực tế, benchmark và tiêu chuẩn chấp nhận sai số. | Ngăn hệ thống chạy được nhưng kết quả mô phỏng sai. |
| 10_MODULE_CONTRACTS.md | Mỗi module phải khai báo trạng thái đầu vào, trạng thái đầu ra, sự kiện phát ra, sự kiện tiếp nhận, thứ tự cập nhật, đơn vị, lỗi có thể xảy ra và phiên bản hợp đồng. | Ngăn các AI hoàn thành module riêng nhưng không ghép được với nhau. |
| 11_DATA_PIPELINE_AND_SCENARIOS.md | Mô tả nhập dữ liệu, chuẩn hóa, đồng bộ thời gian, xử lý dữ liệu thiếu, khởi tạo thành phố, phát sinh biến cố và chạy lại một kịch bản với cùng điều kiện đầu vào. | (không có câu "Ngăn" trong yêu cầu; dùng: chạy lại không tái lập được) — chỉ ghi là suy diễn nếu dùng |
| 12_AGENT_WORKFLOW_AND_RECOVERY.md | Quy định vòng đời task, bàn giao giữa AI, quản lý nhánh Git, kiểm tra thay đổi, xử lý lỗi, rollback, giới hạn thử lại và cách tiếp tục sau khi phiên AI bị gián đoạn. | (không có câu "Ngăn" trong yêu cầu) |
| 13_OBSERVABILITY_AND_PERFORMANCE.md | Định nghĩa metrics, logs, traces, thời gian chạy mỗi bước mô phỏng, bộ nhớ, độ trễ sự kiện, giới hạn tải và tiêu chí cảnh báo. | (không có câu "Ngăn" trong yêu cầu) |
| 14_DECISIONS_AND_ASSUMPTIONS.md | Lưu quyết định kiến trúc, lý do lựa chọn, giả định chưa xác minh, mức độ chắc chắn, người hoặc AI phê duyệt và điều kiện cần xem xét lại. | (không có câu "Ngăn" trong yêu cầu) |

## D. Docs 15–19 and 20 (added by later user messages / R7; mission lines are NOT verbatim — see R1 DOC table and R7)
15 AGENT_MEMORY_POLICY · 16 CODE_INTELLIGENCE_GRAPH · 17 AGENT_CONTEXT_PROTOCOL · 18 MCP_AND_TOOL_INTEGRATION · 19 CONTEXT_INTEGRITY_AND_VALIDATION · 20 SECTOR_PACKS (user directive 2026-10-22 15:07 local: broaden beyond traffic to disasters, black swan, power, water, economy, + more).

## E. Mapping of each mission clause to the registry IDs that must satisfy it (to be expanded when each doc is written)
| doc | clause | where satisfied |
|---|---|---|
| 07 | "phạm vi MVP", "tính năng chưa làm" | REQ-F/REQ-N table with MVP flag; NB-nn list; scope gates G0–G5 |
| 07 | "yêu cầu hiệu năng" | REQ-N performance rows ↔ BM-SIM-nn |
| 07 | "tiêu chí nghiệm thu có thể kiểm chứng" | every REQ has ≥1 TST id and an acceptance threshold; "UI-only is NOT done" rule (ADR-nnn) |
| 08 | "đơn vị, hệ tọa độ, độ phân giải không gian và thời gian" | DAT field tables: unit (SI), CRS (EPSG:4326 storage / EPSG:32648 compute), spatial/temporal resolution columns |
| 08 | "nguồn gốc, độ tin cậy, dữ liệu thiếu" | provenance (EV/licence), trust class σ (DAT-PRM-14), missing-data rule columns |
| 09 | "bất biến vật lý", "đối chiếu dữ liệu thực tế", "tiêu chuẩn chấp nhận sai số" | TST-INV-01…20, TST-VAL-nn, tolerance table DAT-PRM-13 |
| 10 | "trạng thái đầu vào/ra, sự kiện phát/nhận, thứ tự cập nhật, đơn vị, lỗi, phiên bản hợp đồng" | one contract table per MOD: reads/writes/events in/out/slot/units/ERR/contract version |
| 11 | "chạy lại một kịch bản với cùng điều kiện đầu vào" | seed + manifest hash + determinism rule (ADR-042), TST-GOLD |
| 12 | "giới hạn thử lại", "tiếp tục sau khi phiên AI bị gián đoạn" | retry budget table; STATE/PROCESS handoff file protocol; recovery runbook |
| 13 | "độ trễ sự kiện, giới hạn tải, tiêu chí cảnh báo" | metric catalogue; ALR-nn thresholds; BM-nn |
| 14 | "giả định chưa xác minh, mức độ chắc chắn, người hoặc AI phê duyệt, điều kiện xem xét lại" | ADR/ASM tables with confidence, approver, revisit trigger columns; EV register; Appendix A retention table |

---

## Sổ R10

### REGISTRY R10 — DOC-20 (20_SECTOR_PACKS) DECISIONS, written 2026-10-27 with part 01 (§0 + §1). CANONICAL for §2–§11 of doc 20.
Doc text rule: never print "R10" (or R7/R8/R9) in document text; docs cite ADR/ID only.

## A. Part files (assemble.sh concatenates lexically)
01a_head_s1a_framework.md (§0, §1.1–§1.5) · 01b_s1b_graph_rng_schema.md (§1.6–§1.13) [both DONE, lint 0/0] · 02_s2_hazards · 03_s3_vulnerability_repair · 04_s4_water · 05_s5_power_telecom · 06_s6_health · 07_s7_economy · 08_s8_supply · 09_s9_emergency · 10_s10_stress · 11_s11_matrix.
Notation fixed in §1.6: default graph = G_def (71 edges, 22 modules, slots 1…14.8); E0 = same-step edges (55); E1 = lagged edges (16); G0 = (M,E0) of INV-20. NEVER write "G0" for the default graph (clashes with gate G0). Slots 15…20 (MET, DA, VAL, CORTEX, REP, BUS) are not in the graph.

## B. Node service formula (§1.3) — CHANGED from the early plan (phi_cap * min * prod) to the no-double-counting form
phi_v = min( phi_cap_v , min_{ESS} a~_e , min_{SUB groups} sum(omega_e a~_e) ) * prod_{PART} (1 - w_e (1 - a~_e)).  phi_cap = intrinsic capacity ceiling.
Effect classes S supply, D demand (r_v = r0 + sum gamma_e y_u), M modulation (mu_v = mu0 * prod(1 - w_e(1 - a~_e))), F forcing/command, I information. Edge kinds ESS, PART:w, SUB:omega, '-' (3 road-capacity S edges: IMP→NET, NET→TRF, SIG→TRF).
Lag rule DERIVED: lag=1 mandatory iff slot(own(u)) >= slot(own(v)); optional (default 0) otherwise. Cyber edge: S if target uses the information service as an input of its own output; M if it is only a control/monitoring channel (SCADA). TEL→PWR, TEL→WTR, TEL→IMP, TEL→EMG are M; TEL→HLT (PART 0.3), TEL→ECO (PART 0.2) are S.
Aggregation: Phi (demand-weighted), min-share, S_0.95, Jain (always report all; ADR-049). Floors phi_floor,s in DAT-PRM-17…26 (hard shield, ADR-052).

## C. Binding phi definitions per pack (sections 2–9 MUST conform)
PWR energy served/required (kWh, priority-weighted) · WTR delivered flow / required (demand pressure-dependent xi(p)) · TEL coverage × (1 − P_block) · HLT share of arrivals admitted (not blocked/rejected) · EMG share of requests responded within threshold · SUP delivered/needed · ECO 1 − q_s (INV-19) · VUL f_a = F(d_a) (INV-18) · IMP/NET phi_q, phi_v ([02 §8]) · HAZ none (forcing only).

## D. Buffers (§1.4), window stats (§1.8), RNG (§1.7), restart (§1.9), ladder (§1.12)
Buffer closed form (exact for piecewise-constant s,r): delivered=min(rΔ,B+sΔ); B'=min(Bmax,max(0,B+(s−r)Δ)); spill=max(0,B+(s−r)Δ−Bmax); a~=delivered/(rΔ) (1 if r=0); s=κ a r, κ>=1; T_aut=B/(r−s); t_d=t_k+B/(r−s). Verified: 200,000 random cases max diff 8.9e-16, conservation 1.8e-15, 0 monotonicity violations; Δ-independence 3.6 kWh at Δ=60/300/900/3600 s. Naive "serve full step if B>0" over-delivers up to rΔ.
Window stats: flow-like → mean; threshold-like → min + outage duration; stock → last; fast reader of slow pack → zero-order hold. Example 15-step window: sample 1.0, mean 0.5333, min 0, outage 420 s (generator start 600 s never starts).
Keyed RNG: SeedSequence(entropy=seed, spawn_key=(h32(module), h32(entity class incl. purpose), id, j)) → Philox → first uniform; h32 = first 4 bytes big-endian of SHA-256; ban language hash(), ban rejection sampling (inverse-CDF only). Golden (NumPy 2.5.3; seed 20261026, VUL, asset, 17, j=0..4): 0.18905439465051677, 0.6594109339318808, 0.5630581190744581, 0.4572222519028466, 0.5999544371785145. Asset capacity C_a drawn ONCE per (asset, hazard type) → monotone damage by construction.
Restart: every ESS SCC (lagged edges included) must declare >=1 exogenous restart source (E-SPF-001); epsilon enters as max(eps, min ESS); collapse absorbing; partial lock persists after caps recover; pulse must be held >= L steps for a ring with L lagged edges (C for L=1…4); recovery = explicit event (INV-18 spirit).
Ladder: L0 full · L1 stale inputs (ZOH <= N_stale=5, U) · L2 RSM fallback (conservative; Cortex learning frozen) · L3 phi UNKNOWN (null+reason; ESS treated 0; Cortex blocked; run INVALID_FOR_DECISION); down immediately, up after N_hys=3 (U); KPI reports lowest level in window. NEVER default phi=1 silently.

## E. ID semantics (defined only in owner docs; doc 20 uses '#'-first-column tables)
DAT-SPF-01 manifest · 02 edge table · 03 service-level state (phi_mean, phi_min, tau_out, ladder level) · 04 buffer state → doc 08. EVT-SPF-01 SERVICE_LEVEL_CHANGED · 02 BUFFER_DEPLETED/RESTORED → doc 10. E-SPF-001 manifest invalid (incl. ESS cycle w/o restart) · 002 non-lagged cycle/back edge (alias E-SIM-010) · 003 unknown node · 004 buffer inconsistent (alias E-VAL-001/002) · 005 phi out of range (alias E-VAL-002) · 006 required pack disabled → doc 03. API-SPK-01 packs · 02 dependency graph + SCC diagnostic · 03 service levels (+vulnerability results ROLE-PLANNER+) → doc 01. TST-SPF-01…06 (manifest+restart; G_def INV-20; buffer exactness; aggregation; keyed RNG; window stats) → doc 09. DAT-PRM-17 = SPF params; sector PRMs: 18 HAZ, 19 VUL, 20 WTR, 21 PWR-X+TEL, 22 HLT, 23 ECO, 24 SUP, 25 EMG, 26 STR.

## F. Edges each pack MUST implement (numbers = rows of calc/g0_table_rows.md and §1.6 table)
HAZ in 6,7 · out 10–16 · VUL in 11,17,54 · out 19–25 · PWR in 1,12,19,36,67 · out 26–32 · WTR in 2,13,20,27,37,68 · out 33–35 · TEL in 21,28,69 · out 36–41 · EMG in 4,14,33,39,50,62 · out 54–57 · HLT in 16,24,31,34,40,57,58,60,70 · out 62–64 · ECO in 32,35,41,64,71 · out 65,66 · SUP in 5,25,52,61,66 · out 67–71. Buffered edges: 27 PWR→WTR tank, 28 PWR→TEL battery, 31 PWR→HLT fuel, 34 WTR→HLT tank. Illustrative autonomy (U): tank 1 h, battery 3 h, hospital fuel 12 h, hospital tank 8 h; PART weights as in table (U).

## G. Carry-forward commitments (doc 02 §16.10 + R7) — status
1 §8 SUP min-cost flow + rationing (pending) · 2 §9 EMG assignment (Hungarian/LP) + contraflow on CTM (pending) · 3 §1/§13.8 INV-20 by topological sort + SCC (DONE §1.6) · 4 §6 Jackson network + Erlang-C (pending) · 5 §10 dominator tree Watch (pending) · 6 §3 hardening-portfolio knapsack Watch (pending) · 7 TEL→PWR default edge with lag from slots (DONE §1.6). §11 must: re-list INV-15…20 with '#' first column; KPI-16…25; PRM-17…26; TST per sector incl. TST-SPF-01…06; script register (calc19, calc19b, calc19c + calc20…); open-U register (incl. the 8 items of §1.13).

## H. Evidence
EV-055 Rinaldi–Peerenboom–Kelly 2001 (existence W1 only; formulas are project-owned). Salmon et al. 2011 (Philox) label T (not re-verified online).

## I. Quyết định từ §2 (HAZ) mà §3–§10 phải theo (2026-10-28)
- Tệp: 02a (§2.0–§2.6), 02b (§2.7–§2.11), 02c (§2.12–§2.15). DAT-PRM-18 = 70 dòng liên tục (#1–#70; 59 U, 6 T, 3 W, 2 hỗn hợp); STRESS/cảnh báo = #63–#70.
- ID HAZ: DAT-HAZ-01 bộ tham số · 02 bảng sự kiện chốt · 03 IM theo tài sản (thưa) · 04 đối tượng bão · 05 mẫu mực nước sông · 06 bảng mức lặp kèm phân vị; EVT-HAZ-01 HAZARD_PHASE_CHANGED · 02 ALERT_LEVEL_CROSSED; API-HAZ-01 liệt kê sự kiện (ROLE-VIEWER) · 02 IM theo tài sản/bảng mức lặp (ROLE-ANALYST / ROLE-VIEWER) · 03 chèn sự kiện (ROLE-PLANNER); E-HAZ-001 tham số/nhãn · 002 lịch sự kiện · 003 IM không hợp lệ (bí danh E-VAL-002) · 004 khóa RNG; TST-HAZ-01 RAIN/khí hậu · 02 RIV · 03 TYP · 04 HEAT · 05 bộ sinh ngẫu nhiên · 06 khóa/tái lập.
- VUL (cạnh 11) đọc DAT-HAZ-03: v10_ms, vg_ms, pga_g, flt (0/1), t_air_c, degraded, src_events. Độ sâu ngập KHÔNG đến từ HAZ (đến từ HYD, cạnh 17). Chỉ báo FLT = bậc thang (xác suất 1 khi flt = 1). HAZ không đọc trạng thái sửa chữa; sự kiện hỏng đến khi linh kiện đang hỏng thì VUL bỏ qua.
- Khóa RNG: HAZ có 29 lớp `haz.*`; VUL dùng module "VUL" với lớp riêng (độ bền C_a rút một lần cho mỗi (tài sản, loại hiểm họa): asset.cap.flood, asset.cap.wind, asset.cap.quake, asset.repair…); quy ước (id, j) = (0, e) cho biến vô hướng sự kiện, (a, e) theo tài sản, (g, r) theo nhóm/linh kiện, (p, e) cặp copula.
- Thống kê cửa sổ bổ sung (HAZ → bộ đọc chậm): loại đỉnh → max + thời điểm; loại liều (E_h) → tổng; danh sách sự cố → mọi sự cố trong cửa sổ.
- Nhu cầu nóng: m_P, m_W, d_P (#31–#33); E_h (ngưỡng HI 39.4 °C); HLT nhận tổng E_h theo cửa sổ 900 s; WTR nhận trung bình T theo cửa sổ 300 s.
- Mốc: mực sông tính theo m trên mốc trạm (U); H(t) là hàm thuần; vỡ đê là hư hại do VUL quyết định từ H.
- STRESS: 7 hàng (§2.13.4); ngưỡng #63–#70; sự kiện SCN không được đặt stress = false khi quy tắc cho true (E-HAZ-002).
- Số liệu mới: Gumbel placeholder (9.52, 0.60) ⇒ x_20 = 11.30 m, BĐ1/2/3 có chu kỳ 1.55/5.64/27.62 năm (giữ chỗ, không phải thống kê Hà Nội); CURVE a(2475) = 0.238 g; T_AND(θ=2, 100×100 năm) = 169.9 năm vs Gauss 365.7.

## J. Quyết định từ §3 (VUL) mà §4–§10 phải theo (2026-10-29)
- Tệp: 03a (§3.0–§3.4, written), 03b (§3.5–§3.8), 03c (§3.9–§3.12). Scripts calc21_vul (44/44 OK) + calc21b_vul_examples.
- 14 lớp tài sản: SUB FDR (ELEC; edge 19) · PMP WTP PIPE (WATER; edge 20) · BTS (TEL; edge 21) · RDS BRG TUN (CIVIL; edge 22) · MST (CIVIL; edge 23) · HOS (CIVIL; edge 24) · WHS (CIVIL; edge 25) · RES DYK (CIVIL; report-only, no edge). FLT-eligible: SUB FDR PMP WTP BTS MST (d_FLT = 3).
- Hư hại d ∈ 0..4; F = (1, .9, .5, .1, 0) (dòng #2); C_{a,h,i} = θ exp(β z), z = Φ⁻¹(max(u, 2^-53)); lớp khóa module VUL: asset.cap.wind / asset.cap.flood / asset.cap.quake (id a, j 0), asset.repair (id a, j = episode e). h32: VUL 3114145521; wind 2742200483; flood 2511733572; quake 4098342359; repair 164732680.
- cummax C'_i = max_{j<=i} C_j; bảng mặc định 1 β/dòng (không giao nhau); chẩn đoán |z*|<4 ⇒ E-VUL-001 WARN.
- Thứ tự trong VUL_STEP: (1) đọc, (2) gia cố, (3) SỬA CHỮA (t_{k-1}, t_k], (4) HƯ HẠI IM tại t_k, (5) việc còn lại, (6) f = F(d) + kiểm INV-18, (7) commit. Việc đủ điều kiện dùng trạng thái ở t_{k-1}.
- Đê DYK: IM = η = z_b + h (cạnh 17, ô bên sông), chỉ báo rủi ro; KHÔNG có cạnh VUL→HYD trong 𝒢_def; mở rộng ứng viên cần ADR (|E1| = 17).
- JRC châu Á (EV-071 W1): θ_i = DR⁻¹(δ_i), δ = (0.1,0.3,0.6,0.9), β = 0.40 (U); LR điểm giữa (0,.20,.45,.75,.95) cho 4 dòng M, LR tổng quát (0,.02,.10,.50,1.00) cho dòng G. Max|E[LR]−DR| = 0.068 RES, 0.064 COM, 0.075 IND, 0.109 INF.
- DAT-PRM-19 = 27 dòng (#1–#27): 1 N_ds=4 (T) · 2 F vector · 3 u_min=2^-53 (C) · 4 bảng gió 8 dòng · 5 bảng ngập 13 dòng (4 W/U) · 6 bảng động đất 13 dòng · 7 d_FLT · 8 δ (0.1,0.3,0.6,0.9) · 9 β_JRC=0.40 · 10 bảng JRC (W1) · 11 ánh xạ lớp→đường JRC · 12 vectơ LR (G/M) · 13 x_hi (gió 80 m/s, độ sâu 6 m, mực 15 m, PGA 1.0 g) · 14 ngưỡng |z*|<4 · 15 cực đại giữa hiểm họa · 16 trung vị việc R̃ (14×4) · 17 σ_R=0.6 · 18 ngưỡng an toàn (v10 < 15 m/s, độ sâu < 0.3 m) · 19 số đội mặc định (ELEC 8, WATER 6, TEL 4, CIVIL 10; κ=1) · 20 hệ số ưu tiên π_c và w_a = π_c·D_a (w_source REGISTRY | DOMINATOR) · 21 f_thr=0.5 · 22 giá trị thay thế V_c · 23 lưới T cho EAL (25 điểm hình học) · 24 biện pháp gia cố (η: gió ×1.25, ngập ×1.5, động đất ×1.4; đê +1.0 m) · 25 tỉ lệ chi phí ρ (ngập/đê 0.10, gió 0.08, động đất 0.15) · 26 cỡ ô tối thiểu k_min=5 khi báo cho ROLE-VIEWER · 27 giới hạn N_a ≤ 1e5.
- E-VUL-001 bảng/tham số sai (+WARN giao nhau, +WARN đường quá hẹp) · 002 sổ đăng ký sai (lớp lạ, id trùng, node_ref thiếu) · 003 đầu vào sai ở bước (IM không hữu hạn, bản ghi tài sản lạ, flt cho lớp không hỗ trợ [WARN], payload đội sai) · 004 khóa RNG sai. INV-18 vi phạm → E-VAL-002; φ ngoài [0,1] → E-SPF-005. idlint đã thêm E-VUL 1–4.
- EVT-VUL-01 DAMAGE_STATE_CHANGED (khóa duy nhất (asset_id, episode, d_new)) · EVT-VUL-02 REPAIR_COMPLETED (khóa (asset_id, episode); mang t_c chính xác). API: API-SPK-03 (ROLE-PLANNER+); ROLE-VIEWER chỉ số tổng hợp theo lớp với ô ≥ k_min = 5.
- Lập lịch: nhóm đội ELEC WATER TEL CIVIL; WSPT theo key w/remaining, hòa theo id nhỏ; vòng sự kiện chính xác trong bước; preempt-resume chỉ khi số đội giảm; số liệu C: m=1 = OPT (Smith); m=2,3 tỉ lệ max 1.064/1.056 ≤ 1.2071; n=60 m=6: ΣwC/LB WSPT 1.0324, FIFO 2.2696 (−54.5 %), LPT Cmax/LB 1.0050 vs WSPT 1.2792; event loop = lịch danh sách đóng 1.2e-10 s; lượng tử hóa trạng thái trung bình 34.7 s, tối đa 59.9 s.
- EAL: ΣΔLR·P(d≥i|x) dạng tích phân theo xác suất/tần suất vượt; cận dưới/trên bậc thang (đơn điệu) + hình thang; lưới 25 điểm hình học [max(1.5, 1/λ_tot), 1e4]; ví dụ DYK exact 5.8183e-3 (hardened +1 m: 1.1909e-3, −79.5 %), SUB quake 1.7686e-4 (×1.4: 6.632e-5, −62.5 %); knapsack DP==brute; greedy(+single) gap trung bình 0.24 %, max 1.70 %; LP gap 0.21 %.
- Evidence: EV-070 Hazus (existence W1; formula T), EV-071 JRC (W1), EV-072 scheduling bounds (existence W1; bound values T). EV-073…075 còn trống.
- CORRECTION to the line above on scheduling ("preempt-resume chỉ khi số đội giảm"): the written spec (03b POOL_STEP) uses rule B = re-rank the top-m jobs by key at every step (preempt-resume also for arrivals/escalations); rule A (running jobs keep crews) is a control only (calc21e: J_A/J_B = 1.1398, SE 0.0175). Key = ŵ/r with ŵ = w(1−F) (mode LOSS, default) or w (IMP). ETA = static list schedule, optimistic with new damage (mean +0.194).
