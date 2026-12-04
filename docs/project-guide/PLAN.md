# PLAN — Ma trận task trung tâm · Hanoi City OS

## 0. Điều khiển tài liệu

| Trường | Giá trị |
|---|---|
| doc_id | DOC-04 |
| file | PLAN.md |
| version | 1.0.0 |
| status | Draft-for-approval (người duyệt: R-HUM = Hiếu) |
| date | 2026-11-03 |
| depends_on | 01_SYSTEM_ARCHITECTURE (MOD, API, tầng, pha), 02_MATH_AND_PHYSICS (INV, công thức), 20_SECTOR_PACKS (gói ngành, ADR-044…052), 14_DECISIONS_AND_ASSUMPTIONS |
| contract_version | CV-1 |
| owner_role | R-ARCH |
| audience | mọi AI coding agent (R-ARCH, R-BE, R-FE, R-SIM, R-DATA, R-QA, R-AI, R-DEV, R-INT, R-REV), người duyệt, người bảo trì |
| reads_next | AGENTS_RULES → CODING_STANDARDS → 03_TECHNICAL_SPECS → 07 … 19 |

**Cách đọc.** Từ khóa **PHẢI / KHÔNG ĐƯỢC / NÊN / CÓ THỂ** là quy phạm (MUST / MUST NOT / SHOULD / MAY). Mọi con số trong tài liệu mang nhãn bằng chứng: **C** (đầu ra script đã chạy), **T** (công thức hoặc quy tắc chuẩn), **W** (đã kiểm chứng online, có mã EV ở [14]), **U** (chưa kiểm chứng — gắn cờ VERIFY-BEFORE-USE, không được dùng làm giá trị chạy thật khi thiếu nguồn). Trích dẫn dạng `[01 §4.2]`, `[PLAN §3]`.

### Sứ mệnh (nguyên văn yêu cầu)

> File Ma trận Task trung tâm (Dạng chuyên nghiệp chi tiết hết mức có thể để mọi ai có thể làm theo mà không ảo giác hay lỗi)

**Tài liệu này đáp ứng sứ mệnh bằng sáu cam kết kiểm chứng được.**

| # | Cam kết | Cách kiểm |
|---|---|---|
| 1 | Mỗi task có mã, vai chủ trì, phụ thuộc, đầu vào bắt buộc đọc, đầu ra, nghiệm thu bằng TST/INV/BM cụ thể | script `plan-lint` (CODING_STANDARDS): hàng nào thiếu cột ⇒ đỏ |
| 2 | Không task nào không truy được về REQ hoặc ADR; không REQ nào không có task | bảng phủ ở Phụ lục A (hai chiều) |
| 3 | Mọi cổng G0…G5 có điều kiện **đo được** và người ký | §3.2 |
| 4 | Agent biết khi nào phải **dừng** thay vì đoán (quy tắc STOP) | §2.7 |
| 5 | Mọi mã task mà tài liệu khác tham chiếu đều được định nghĩa ở đây | Phụ lục C (đóng tham chiếu tiến) |
| 6 | Không có mã triển khai trong tài liệu; chỉ bảng, giả mã, cấu hình khai báo | `mdcheck` + rà soát R-REV |

---

## 1. Bản đồ tài liệu, quyền định nghĩa ID và bố cục gộp

### 1.1 Bộ tài liệu

Mỗi tài liệu trả lời **một** nhóm câu hỏi và là **chủ sở hữu duy nhất** của một số họ ID. Agent không được định nghĩa lại ID ở tài liệu khác.

| # | Tệp | Vai chủ sở hữu | Trả lời câu hỏi | Họ ID định nghĩa tại đây |
|---|---|---|---|---|
| 01 | `01_SYSTEM_ARCHITECTURE.md` | R-ARCH | Hệ thống gồm gì, nói chuyện thế nào, chạy ở đâu | AP, ROLE, SVC, DB, OBS, MOD, API |
| 02 | `02_MATH_AND_PHYSICS.md` | R-SIM | Công thức, mô hình vật lý, thuật toán lõi, bất biến | INV (§13), nhãn C/W/T/U của công thức |
| 03 | `03_TECHNICAL_SPECS.md` | R-ARCH, R-DEV | Cấu hình cụ thể: pin phiên bản, bố cục repo, DB, queue, giao thức, bảo mật, mã lỗi | E-* (mã lỗi) |
| 04 | `PLAN.md` | R-ARCH | Làm gì, theo thứ tự nào, xong khi nào | mã task `P{n}-{AREA}-{nn}`, tác vụ nền MEM-01, GRAPH-01, CTX-01, VAL-01, cổng G0…G5 |
| 05 | `AGENTS_RULES.md` | R-ARCH | Từng AI được và không được làm gì | vai R-*, C-*, quy tắc RUL-nn |
| 06 | `CODING_STANDARDS.md` | R-REV | Cách viết, đặt tên, kiểm, ghi log | quy chuẩn STD-nn, tên lint |
| 07 | `07_REQUIREMENTS_AND_ACCEPTANCE.md` | R-ARCH | Phải làm gì, MVP, không làm gì, nghiệm thu | REQ-F, REQ-N, NB, KPI |
| 08 | `08_DATA_DICTIONARY_AND_PROVENANCE.md` | R-DATA | Từng trường dữ liệu: đơn vị, CRS, độ phân giải, nguồn, độ tin cậy | DAT |
| 09 | `09_TESTING_AND_VALIDATION.md` | R-QA | Kiểm gì, dung sai bao nhiêu, benchmark nào | TST |
| 10 | `10_MODULE_CONTRACTS.md` | R-ARCH | Từng module: vào, ra, sự kiện, thứ tự, đơn vị, lỗi, phiên bản hợp đồng | EVT, hợp đồng module |
| 11 | `11_DATA_PIPELINE_AND_SCENARIOS.md` | R-DATA | Nạp dữ liệu, khởi tạo thành phố, kịch bản, chạy lại | SCN-nnn, PIPE |
| 12 | `12_AGENT_WORKFLOW_AND_RECOVERY.md` | R-INT | Vòng đời task, bàn giao, nhánh Git, rollback, thử lại, khôi phục phiên | WF |
| 13 | `13_OBSERVABILITY_AND_PERFORMANCE.md` | R-DEV | Metrics, logs, traces, ngân sách hiệu năng, cảnh báo | MET, ALR, BM |
| 14 | `14_DECISIONS_AND_ASSUMPTIONS.md` | R-ARCH | Quyết định, giả định, bằng chứng, rủi ro, bảng bảo toàn tri thức | ADR, ASM, EV, RISK |
| 15 | `15_AGENT_MEMORY_POLICY.md` | R-AI | Bộ nhớ của agent: ghi gì, giữ bao lâu, xóa thế nào | quy tắc MEMR |
| 16 | `16_CODE_INTELLIGENCE_GRAPH.md` | R-AI | Đồ thị trí tuệ mã nguồn: nút, cạnh, truy vấn | quy tắc GRF |
| 17 | `17_AGENT_CONTEXT_PROTOCOL.md` | R-AI | Gói ngữ cảnh giao cho agent: nội dung, kích thước, băm | quy tắc CTXP |
| 18 | `18_MCP_AND_TOOL_INTEGRATION.md` | R-AI | Công cụ và MCP được phép, quyền, kiểm toán | quy tắc MCP |
| 19 | `19_CONTEXT_INTEGRITY_AND_VALIDATION.md` | R-QA | Kiểm toàn vẹn ngữ cảnh, phát hiện lệch, kiểm chứng | quy tắc CIV |
| 20 | `20_SECTOR_PACKS.md` | R-SIM | Gói ngành: thiên tai, tổn thương, nước, điện, viễn thông, y tế, kinh tế, hàng thiết yếu, cứu hộ, stress | (không định nghĩa ID dùng chung; dùng cột `#`) |
| B | `HANOI_CITY_OS_SPEC_BUNDLE.md` | R-ARCH | Một tệp duy nhất gồm mọi tài liệu trên, không mất tri thức | – |
| P | `process.md` | mọi agent | Tiến độ làm **bộ đặc tả** (không phải tiến độ code) | – |

**Hai thứ tự đọc.** *Thứ tự quy phạm khi viết code:* 01 → 10 → 08 → 02 → 03 → 06 → 05 → PLAN. *Thứ tự quy phạm khi xung đột:* §1.3.

### 1.2 Quyền định nghĩa ID (một ID chỉ được định nghĩa một lần)

Định nghĩa = **ô đầu tiên** của một hàng bảng trong tài liệu chủ. Nơi khác chỉ tham chiếu. `tools/id-lint` (TST-DOC-01) kiểm: ID ngoài dải, ID trùng định nghĩa, ID tham chiếu nhưng chưa có định nghĩa.

| Họ | Ý nghĩa | Chủ | Dải hiện hành | Ghi chú |
|---|---|---|---|---|
| AP | nguyên tắc kiến trúc | 01 | 01…14 | |
| ADR | quyết định kiến trúc | 14 | 001…052 | ADR-044…052 là mở rộng đa ngành |
| ASM | giả định | 14 | 01…33 | |
| EV | bằng chứng kiểm chứng online | 14 | 001…075 | |
| RISK | rủi ro | 14 | 01…20 | |
| REQ-F, REQ-N | yêu cầu chức năng, phi chức năng | 07 | F 01…59; N 01…24 | F-45…59 thuộc gói ngành (§3.1) |
| NB | **không xây** (ràng buộc cứng) | 07 | 01…18 | |
| KPI | chỉ số kết quả | 07 | 01…25 | công thức ở 02 |
| MOD, SVC, DB, OBS, ROLE | module, dịch vụ, CSDL, quan sát, vai người dùng | 01 | theo tên | |
| API | điểm cuối HTTP/WS | 01 | theo họ | |
| INV | bất biến vật lý/hệ thống | 02 §13 | 01…20 | doc 20 §11 chỉ liệt kê lại |
| E | mã lỗi | 03 | theo họ | khung ánh xạ ở [03 §9] |
| DAT | trường/tập dữ liệu | 08 | theo họ | `DAT-PRM-01…26` là bảng tham số |
| EVT | sự kiện | 10 | theo họ | |
| TST | kiểm thử | 09 | theo họ | |
| SCN, PIPE | kịch bản mẫu, đường ống dữ liệu | 11 | SCN 001…022; PIPE 01…13 | |
| WF | quy trình agent | 12 | 01…07 | |
| MET, ALR, BM | metric, cảnh báo, benchmark | 13 | MET 01…22; ALR 01…15; BM theo tên | |
| `P{n}-{AREA}-{nn}`, MEM-01, GRAPH-01, CTX-01, VAL-01, G0…G5 | task, tác vụ nền, cổng | PLAN | theo §2.1 | |
| R-*, C-*, RUL | vai AI, quy tắc quyền | 05 | – | |
| STD | quy chuẩn mã | 06 | – | |

### 1.3 Thứ tự ưu tiên khi hai tài liệu mâu thuẫn

Áp dụng **từ trên xuống**; dừng ở mức đầu tiên phân xử được.

| Mức | Quy tắc |
|---|---|
| 1 | ADR hiện hành ở [14] thắng mọi tài liệu khác (ADR sau thắng ADR trước nếu ghi rõ `supersedes`) |
| 2 | Tài liệu **chủ sở hữu** của khái niệm (§1.2) thắng tài liệu chỉ tham chiếu |
| 3 | Kiến trúc và ranh giới: 01. Công thức, đơn vị, miền hợp lệ: 02. Hợp đồng vào/ra module: 10. Đơn vị và CRS của trường: 08 |
| 4 | Thứ tự và cổng: PLAN. Quyền của agent: AGENTS_RULES. Cách viết mã: CODING_STANDARDS |
| 5 | Bản có `version` cao hơn thắng bản thấp hơn **chỉ khi** cùng chủ sở hữu |
| 6 | Không phân xử được ⇒ quy tắc STOP-01 (§2.7): dừng, ghi câu hỏi mở vào task card, **không** chọn ngẫu nhiên |

### 1.4 Bố cục tệp gộp (ADR-035)

| Quy tắc | Nội dung |
|---|---|
| Thứ tự | 01, 02, 03, PLAN, AGENTS_RULES, CODING_STANDARDS, 07 … 20; mỗi tài liệu giữ nguyên khối điều khiển và đề mục |
| Không cắt | tệp gộp **không** tóm tắt, không rút gọn; chỉ thêm mục lục và thanh phân cách giữa tài liệu |
| Neo | mỗi tài liệu mở bằng neo `# NN — TÊN` để tham chiếu `[NN §k]` giải được trong tệp gộp |
| Bảo toàn | Phụ lục A của [14] liệt kê từng đề mục của các tệp nguồn ban đầu và nơi nó nằm; `TST-DOC-03` kiểm không có đề mục mồ côi |
| Số liệu | kích thước và băm SHA-256 của từng tài liệu thành phần ghi ở đầu tệp gộp |

---

## 2. Quy ước task

### 2.1 Mã task và mã vùng việc (AREA)

Mã task: `P{n}-{AREA}-{nn}` với `n` = pha (0…13), `AREA` = vùng việc (hoa, 2–4 ký tự), `nn` = số thứ tự hai chữ số trong (pha, AREA). Tác vụ nền (xuyên pha) có mã cố định MEM-01, GRAPH-01, CTX-01, VAL-01.

| AREA | Phạm vi | Vai chủ trì mặc định | Vùng ghi mặc định (write-set) |
|---|---|---|---|
| ARC | quyết định kiến trúc, hợp đồng, spike chọn công nghệ | R-ARCH | `packages/contracts/**` (qua change request), `docs/spec/**` |
| DEV | compose, CI, toolchain, pin, hạ tầng | R-DEV | `infra/**`, `.github/**`, `tools/ci/**` |
| DB | lược đồ MySQL/Mongo, migration, chỉ mục | R-BE | `services/svc-api/prisma/**`, `services/svc-ingest/migrations/**`, `infra/db/**` |
| BUS | Redis Streams, adapter bus, idempotency | R-BE, R-SIM | `services/*/bus/**`, `services/svc-sim/sim/bus/**` |
| AUT | JWT, RBAC, phiên, audit đăng nhập | R-BE | `services/svc-api/src/auth/**` |
| API | controller, dịch vụ miền, gateway, WS | R-BE | `services/svc-api/src/**` (trừ `auth/`) |
| ING | connector, chuẩn hóa, kiểm giấy phép | R-BE, R-DATA | `services/svc-ingest/**` |
| OBS | OpenTelemetry, metrics, dashboard, cảnh báo | R-DEV | `infra/observability/**`, mỗi service `observability/**` |
| SEC | ASVS, quét phụ thuộc, mật mã, DPIA kỹ thuật | R-REV | `tools/security/**`, báo cáo ở `docs/security/**` |
| SIM | lõi mô phỏng: STATE, CLK, BUS adapter, GEO, DSET, VAL | R-SIM | `services/svc-sim/sim/{state,clk,bus,geo,dset,val}/**` |
| NET | mạng đường, nhu cầu, giao thông, phân bổ, tín hiệu, metro, dân số | R-SIM | `services/svc-sim/sim/{net,dem,trf,trfm,asg,sig,mtr,pop}/**` |
| WX | thời tiết, thủy văn, tác động | R-SIM | `services/svc-sim/sim/{wx,hyd,imp}/**` |
| SCN | kịch bản, can thiệp, KPI, báo cáo | R-SIM, R-BE | `services/svc-sim/sim/{scn,int,met,rep}/**`, `services/svc-api/src/scenarios/**` |
| UQ | UQ, tối ưu, trò chơi, đồng hóa dữ liệu, hiệu chuẩn | R-SIM | `services/svc-sim/sim/{uq,opt,game,da}/**` |
| PWR | lưới điện (T2 và PWR-X) | R-SIM | `services/svc-sim/sim/pwr/**` |
| AIR | chất lượng không khí | R-SIM | `services/svc-sim/sim/air/**` |
| AI | Cortex, adapter LLM, Council | R-AI | `services/svc-cortex/**`, `tools/council/**` |
| UI | web, ops-console, bản đồ, 3D | R-FE | `apps/web/**`, `apps/ops-console/**` |
| DAT | nguồn dữ liệu, tham số, từ điển, provenance | R-DATA | `data/**`, `docs/spec/data/**` |
| QA | kiểm thử, golden, benchmark, kiểm chứng | R-QA | `**/tests/**`, `tools/qa/**` |
| DOC | tài liệu, bảng bảo toàn, kiểm tài liệu | R-ARCH | `docs/spec/**` |
| SPF | khung gói ngành (đồ thị phụ thuộc, φ, RNG khóa) | R-SIM | `services/svc-sim/sim/spf/**` |
| HAZ | bộ sinh hiểm họa | R-SIM | `services/svc-sim/sim/haz/**` |
| VUL | tổn thương, hư hại, sửa chữa | R-SIM | `services/svc-sim/sim/vul/**` |
| WTR, TEL, HLT, ECO, SUP, EMG | gói ngành tương ứng | R-SIM | `services/svc-sim/sim/<gói>/**` |
| STR | stress, black swan, reverse stress, RDM | R-SIM | `services/svc-sim/sim/str/**` |

Bố cục repo (monorepo, ADR-031) chi tiết ở [03 §2]; cột "Vùng ghi" ở trên là **hợp đồng quyền ghi** mặc định: task chỉ được sửa tệp trong vùng ghi của AREA mình trừ khi thẻ task liệt kê ngoại lệ có lý do. `owner-check` và `import-graph` (CODING_STANDARDS) thực thi điều này.

### 2.2 Thẻ task (task card)

Mỗi hàng task ở §4…§16 là **bản rút gọn** của thẻ; thẻ đầy đủ nằm ở `docs/spec/tasks/<mã>.md` khi task được nhận (mẫu ở [12]).

| # | Trường | Nội dung bắt buộc |
|---|---|---|
| 1 | Mã, tiêu đề | động từ + đối tượng, không nhiều hơn một đầu ra chính |
| 2 | Vai chủ trì, vai rà soát | rà soát luôn là vai khác; R-REV rà bảo mật, R-QA rà kiểm thử |
| 3 | Phụ thuộc | danh sách mã task và cổng; **tất cả** phải ở trạng thái DONE hoặc PASS |
| 4 | Đọc trước | danh sách `[NN §k]` và ID; agent **PHẢI** đọc đủ trước khi viết (STOP-01) |
| 5 | Vùng ghi | từ §2.1 cộng ngoại lệ |
| 6 | Đầu ra | đường dẫn tệp hoặc đối tượng; tên chính xác |
| 7 | Nghiệm thu | danh sách TST, INV, BM với ngưỡng; không có "chạy được" hay "trông đúng" |
| 8 | Liên kết | REQ và ADR mà task phục vụ |
| 9 | Cỡ | XS, S, M, L, XL (§2.5) |
| 10 | Rủi ro, mục U | mã RISK, ASM, hoặc mục U của tài liệu |
| 11 | Trạng thái | §2.3 |

### 2.3 Vòng đời trạng thái

| Trạng thái | Nghĩa | Chuyển tới | Ai được chuyển |
|---|---|---|---|
| BACKLOG | đã định nghĩa, phụ thuộc chưa xong | READY | R-INT khi mọi phụ thuộc DONE |
| READY | nhận được | IN_PROGRESS | agent đúng vai (khóa vùng ghi, §2.6) |
| IN_PROGRESS | đang làm | IN_REVIEW, BLOCKED | agent chủ trì |
| BLOCKED | chờ điều ngoài task (câu hỏi mở, thiếu dữ liệu, change request) | IN_PROGRESS | R-INT hoặc R-HUM khi gỡ |
| IN_REVIEW | chờ rà soát (R-REV, C-AUD) | IN_PROGRESS (yêu cầu sửa), VERIFYING | vai rà soát |
| VERIFYING | C-VER chạy TST, INV, lint tất định | IN_PROGRESS (đỏ), DONE (xanh) | C-VER (tự động) |
| DONE | đã merge; nghiệm thu xanh trên nhánh tích hợp | – | R-INT merge |
| CANCELLED | hủy có lý do và ADR hoặc change request | – | R-HUM |

Quy tắc bất biến: **không** nhảy từ IN_PROGRESS sang DONE; **không** DONE khi TST đỏ; **không** agent nào tự chuyển task của mình sang VERIFYING hay DONE (AP-12, AGENTS_RULES).

### 2.4 Định nghĩa "xong" (DoD)

**DoD chung (mọi task).**

| # | Điều kiện | Công cụ |
|---|---|---|
| 1 | Mọi TST/INV/BM ở cột Nghiệm thu **pass** trên CI nhánh tích hợp | CI |
| 2 | Bốn lint cốt lõi xanh: `owner-check`, `import-graph`, `no-wallclock`, `id-lint` | CI |
| 3 | Không tệp nào ngoài vùng ghi bị sửa | `owner-check` |
| 4 | Hợp đồng sinh lại và tương thích (không phá phiên bản) | TST-CON-01…06 |
| 5 | Không giá trị U mới đi vào mặc định chạy thật; nếu có, đã ghi ASM/EV ở [14] | rà soát R-REV |
| 6 | Mọi phụ thuộc mới theo quy tắc chuỗi cung ứng ([01 §11]) và pin chính xác | TST-DOC-04, TST-SEC-05 |
| 7 | Kết quả mô phỏng có version triple (code_sha, dataset id + băm, seed) | TST-DET-01 |
| 8 | Nếu đổi ID hoặc ý nghĩa ID: cập nhật tài liệu chủ, [14] Phụ lục A, chạy `id-lint` | TST-DOC-01, TST-DOC-03 |
| 9 | Thẻ task cập nhật: đầu ra, kết quả kiểm, mục U còn mở | rà soát R-INT |

**DoD theo loại đầu ra (cộng thêm vào DoD chung).**

| Loại | Điều kiện thêm |
|---|---|
| Module mô phỏng | khai báo hợp đồng ở [10] khớp mã; ghi trường chỉ qua staging; INV liên quan pass (TST-INV-*); không dùng giờ hệ thống hay `random` (STD, lint) |
| API | schema OpenAPI trong `packages/contracts/openapi/`; lỗi dạng problem+json với mã E-*; kiểm quyền theo ROLE (TST-SEC-01) |
| Dữ liệu và tham số | hàng `DAT-*` đủ đơn vị, CRS, độ phân giải, nguồn, giấy phép, nhãn tin cậy; không số nào thiếu nguồn (E-DAT-005) |
| UI | kiểm trực quan và a11y (TST-E2E-07); mọi màn kết quả hiện bất định, miền hợp lệ, version triple (TST-E2E-08) |
| Hạ tầng | chạy lại từ đầu bằng một lệnh (TST-INT-10); không secret trong image hoặc log |
| Spike (nghiên cứu ngắn) | đầu ra là **một mục EV và một ADR hoặc ASM** ở [14], không phải mã; có thời hạn cứng (cỡ S) |

### 2.5 Cỡ task

| Cỡ | Ý nghĩa (công sức một agent làm liên tục, gồm rà soát; nhãn **U** cho tới khi đo ở P2-SIM-02) |
|---|---|
| XS | ≤ 0.5 ngày |
| S | 1 ngày |
| M | 2–3 ngày |
| L | 4–7 ngày |
| XL | 8–15 ngày; **NÊN** tách thành các task nhỏ hơn trước khi nhận |

### 2.6 Song song, khóa và xung đột

| Quy tắc | Nội dung |
|---|---|
| Một task, một chủ | tại một thời điểm một task có đúng một agent IN_PROGRESS |
| Vùng ghi rời nhau | hai task IN_PROGRESS **không** được có vùng ghi giao nhau; khóa là tệp `locks/<AREA>.lock` ghi mã task, agent, thời điểm; khóa quá 24 giờ không có commit ⇒ R-INT thu hồi |
| Hợp đồng là vùng đặc biệt | `packages/contracts/**` chỉ đổi qua change request ([12]) do R-ARCH duyệt; task khác **không** sửa trực tiếp |
| Nhánh | mỗi task một nhánh `task/<mã>`; merge bằng squash qua R-INT; chi tiết ở [12] |
| Làn song song | mỗi pha liệt kê các làn có thể chạy đồng thời (cột "Làn" ở §4…§16); các làn khác nhau luôn rời vùng ghi |

### 2.6b Chọn task kế tiếp (giả mã quy phạm)

```text
chọn_task(agent):
  ứng_viên = { t : trạng_thái(t) = READY
                 và vai(t) ∈ vai(agent)
                 và mọi p ∈ phụ_thuộc(t): DONE(p) hoặc PASS(p)
                 và pha(t) đã mở (cổng trước đó PASS; tầng T2 chỉ sau G2, AP-04)
                 và vùng_ghi(t) ∩ khóa_đang_giữ = ∅ }
  nếu ứng_viên rỗng: báo R-INT; KHÔNG tự tạo task
  sắp xếp ứng_viên theo: (1) nằm trên đường găng (§3.3); (2) pha nhỏ; (3) cỡ nhỏ; (4) mã tăng dần
  nhận t đầu danh sách; ghi khóa; tạo nhánh task/<mã>
```

### 2.7 Quy tắc STOP (chống ảo giác trong thực thi)

Khi một điều kiện dưới đây xảy ra, agent **PHẢI** dừng task, đặt trạng thái BLOCKED và ghi **câu hỏi mở** vào thẻ task (không đoán, không "chọn hợp lý").

| Mã | Điều kiện | Việc phải làm |
|---|---|---|
| STOP-01 | đầu vào bắt buộc đọc không tồn tại, mâu thuẫn không phân xử được theo §1.3, hoặc ID không có định nghĩa | ghi câu hỏi mở; không tự tạo ID hay giá trị |
| STOP-02 | cần một con số mà tài liệu đánh nhãn **U** hoặc không có nguồn | dùng giá trị trình bày (không mặc định chạy thật), gắn cờ VERIFY-BEFORE-USE, ghi vào [14] |
| STOP-03 | cần đổi hợp đồng (API, EVT, DAT, MOD) | mở change request ([12]); không sửa hợp đồng trong task thường |
| STOP-04 | test đỏ mà cách duy nhất để xanh là sửa test hoặc nới dung sai | dừng; chỉ R-QA kèm ADR được đổi dung sai |
| STOP-05 | task sẽ chạm tệp ngoài vùng ghi hoặc tầng chưa mở | dừng; xin ngoại lệ ở R-INT |
| STOP-06 | cần phụ thuộc mới | mở PR ghi tên chính xác trên registry, ngày phát hành, giấy phép, băm; chờ R-REV |
| STOP-07 | một lỗi lặp lại sau 3 lần thử khác nhau | dừng; leo thang theo [12] (giới hạn thử lại) |
| STOP-08 | kết quả mô phỏng vi phạm INV hoặc mất tất định mà không giải thích được | dừng; không "làm mờ" bằng dung sai; báo R-QA |
| STOP-09 | yêu cầu chạm dữ liệu cá nhân thật, điều khiển tài sản thật, hoặc đưa LLM vào vòng điều khiển | dừng; vi phạm NB-02, NB-03, NB-06 |
| STOP-10 | phiên bị gián đoạn hoặc ngữ cảnh bị cắt | khôi phục theo [12]: đọc `process.md` và STATE trước, kiểm bằng `ls` và băm; **không** viết lại tệp đã có |

---

## 3. Pha và cổng

### 3.1 Pha P0…P13

Tầng (Tier): T0 = Web OS shell và elevator có sẵn (ADR-039); T1 = lõi (P1…P9); T2 = lưới điện, ngập đầy đủ, không khí, đồng hóa dữ liệu, MPC (P10, tùy chọn); T2-SP = gói ngành (P11…P13); T3 **không xây** (ADR-034).

| Pha | Tên | Tầng | Mục tiêu một câu | Module chính | REQ chính | Vào khi | Ra bằng |
|---|---|---|---|---|---|---|---|
| P0 | Khởi động và đo đạc | – | chốt phiên bản, đo máy tham chiếu, kiểm giấy phép | – | REQ-N-10, REQ-N-02 | bộ đặc tả 01…14 được R-HUM duyệt | danh sách kiểm P0 (§4.2) đóng; EV mới ghi ở [14] |
| P1 | Nền tảng | T0, T1 | compose lên được; xác thực; bus; CSDL; ingest; registry dataset; shell UI; CI; chính sách bộ nhớ, đồ thị, ngữ cảnh | MOD-API, AUTH, ING, DSET, UIOS, UIOPS | REQ-F-01…06, 37, 43; REQ-N-05…11, 24 | P0 | **G0** |
| P2 | Lõi mạng đường và giao thông | T1 | World State, đồng hồ, mạng đường, nhu cầu, CTM, phân bổ, tín hiệu, cổng bất biến | MOD-STATE, CLK, BUS, GEO, NET, DEM, TRF, ASG, SIG, VAL | REQ-F-07…12, 35, 38; REQ-N-01, 02, 15, 19 | G0 | INV-01…05 và TST-UNIT-02…06 xanh trên vùng thí điểm |
| P3 | Mưa, ngập, tác động | T1 | Flood-lite và ánh xạ ngập sang năng lực cạnh | MOD-WX, HYD, IMP | REQ-F-13, 14 | P2 | TST-INV-08, TST-MMS-04, TST-INT-07 xanh |
| P4 | Kịch bản, can thiệp, KPI, báo cáo, thời gian thực | T1 | vòng RE:ACT đầu–cuối có replay | MOD-SCN, INT, MET, REP, RT, UISCN, UIDASH, UIMAP | REQ-F-15…24, 38…40; REQ-N-03, 04, 22, 23 | P3 | **G1** |
| P5 | UQ, tối ưu, lý thuyết trò chơi | T1 | ensemble, độ nhạy, ε-constraint, NSGA-II, UE vs SO | MOD-UQ, OPT, GAME | REQ-F-25…28; REQ-N-14, 16 | G1 | TST-CONV-04, TST-VAL-05, TST-UNIT-18, TST-MMS-06 xanh |
| P6 | Vi mô, dân số, metro, hiệu chuẩn | T1 | vi mô vùng tiêu điểm, dân số tổng hợp, metro, hiệu chuẩn với số liệu thật | MOD-TRFM, POP, MTR, OPT (hiệu chuẩn), VAL, DSET | REQ-F-29…31; REQ-N-14 | G1 (P5 cho hiệu chuẩn bằng OPT) | **G2** |
| P7 | Cortex và LLM | T1 | bộ điều khiển cổng-đồ-thị trong tập hành động an toàn; adapter LLM ngoài vòng điều khiển | MOD-CORTEX, LLM, COUNCIL | REQ-F-32…34, 36; REQ-N-21 | G2 | **G3** |
| P8 | Hiển thị 3D | T1 | 3D địa hình và mạng | MOD-UI3D | REQ-F-41 | G1 (chạy song song P5…P7) | TST-E2E-09 xanh |
| P9 | Báo cáo công dân và pháp lý | T1 | tiếp nhận citizen report tối thiểu dữ liệu; DPIA; ý kiến pháp lý | MOD-ING (citizen), UI | REQ-F-42; REQ-N-07, 08 | G3 và ý kiến pháp lý đã xin (ASM-21) | **G4** |
| P10 | Tier-2 (tùy chọn) | T2 | DC power flow N-1, không khí, đồng hóa, diffusive wave, MPC | MOD-PWR, AIR, DA, HYD (diffusive wave), OPT (MPC) | REQ-F-44 | G2 | TST-VAL-08 xanh |
| P11 | Gói ngành lõi | T2-SP | khung gói ngành, hiểm họa, tổn thương, điện mở rộng, nước, viễn thông | SPF, MOD-HAZ, VUL, PWR (PWR-X), WTR, TEL | REQ-F-45…50, 56…59 | G2 và P10 cho PWR-X; [20] được duyệt | TST-SPF-*, TST-HAZ-*, TST-VUL-*, TST-WTR-*, TST-TEL-* xanh; INV-15…20 xanh |
| P12 | Gói xã hội và kinh tế | T2-SP | y tế, kinh tế rút gọn, hàng thiết yếu, cứu hộ | MOD-HLT, ECO, SUP, EMG | REQ-F-51…54 | P11 | TST-HLT-*, TST-ECO-*, TST-SUP-*, TST-EMG-* xanh |
| P13 | Stress và black swan | T2-SP | sự kiện kép, reverse stress, RDM, cảnh báo sớm; hợp nhất đa ngành | MOD-STR, Cortex đa ngành | REQ-F-55, 56; REQ-N-23 | P12 và G3 (Cortex trong ngành) | **G5** |

Phân bổ REQ-F-45…59 cho gói ngành (nội dung từng REQ ở [07]): 45 khung gói ngành · 46 hiểm họa · 47 tổn thương và sửa chữa · 48 nước · 49 điện mở rộng · 50 viễn thông · 51 y tế · 52 kinh tế · 53 hàng thiết yếu · 54 cứu hộ · 55 stress và black swan · 56 Cortex và shield nhận biết sàn dịch vụ · 57 UI gói ngành · 58 hạn chế dữ liệu hạ tầng trọng yếu (ADR-050) · 59 KPI-16…25.

### 3.2 Cổng G0…G5

Mỗi cổng là một **hàng rào cứng** (AP-04): task của pha sau cổng **không** chuyển sang READY cho tới khi cổng PASS. Điều kiện đo trên máy tham chiếu (ASM-10, **U** — chốt ở P0-DEV-02) bằng CI trên nhánh tích hợp; "PASS" ghi vào `docs/gates/<G>.md` kèm băm commit.

| Cổng | Tên | Điều kiện (tất cả phải đúng) | Bằng chứng | Người ký | Nếu trượt |
|---|---|---|---|---|---|
| G0 | Nền tảng sẵn sàng | (1) `compose up` đưa mọi service lên *healthy* từ trạng thái sạch trong ≤ 180 s (**U**, đo ở P0-DEV-02); (2) đăng ký, đăng nhập, làm mới, đăng xuất, RBAC bốn vai; (3) hợp đồng sinh từ `packages/contracts` và kiểm tương thích; (4) CI xanh gồm bốn lint cốt lõi, kiểm kiểu, kiểm thử, quét phụ thuộc và secret, kiểm pin; (5) mọi service có `/metrics`, `trace_id` xuyên API → bus → sim; (6) tác vụ nền MEM-01, GRAPH-01, CTX-01, VAL-01 DONE | TST-INT-10, TST-SEC-01, TST-SEC-02, TST-CON-01…06, TST-SEC-05, TST-SEC-06, TST-DOC-04, TST-PERF-09, TST-DOC-01…03 | C-VER (tự động) rồi R-HUM | quay lại P1; **không** mở P2 |
| G1 | Vòng RE:ACT đầu–cuối và replay tất định | (1) kịch bản → run → KPI → báo cáo trên vùng thí điểm không có can thiệp thủ công; (2) cùng version triple ⇒ kết quả **bit-đúng** giữa hai lần chạy và sau rollback; (3) INV-01…14 pass mọi bước; (4) golden test được ghi; (5) API độ trễ và thông lượng đạt ngân sách (**U** đến BM-API-01) | TST-E2E-01…04, TST-DET-01…05, TST-INV-01…14, TST-GOLD-01…04, TST-PERF-02…05, TST-INT-06 | C-VER rồi R-HUM | sửa ở P2…P4; **không** mở P5, P6, P8 |
| G2 | Tier-1 đã hiệu chuẩn | (1) GEH < 5 trên ≥ 85 % liên kết của tập hiệu chuẩn (ngưỡng theo [01 §2.2]); (2) ngập: đối chiếu điểm ngập và cảm biến trong dải sai số ở [09]; (3) hội tụ và MMS đạt bậc kỳ vọng; (4) mọi màn kết quả hiện bất định và miền hợp lệ, không có "100 %" (NB-04); (5) hiệu chuẩn có tập kiểm tách rời tập hiệu chuẩn | TST-VAL-01…03, TST-VAL-05, TST-CONV-01…04, TST-MMS-01…10, TST-E2E-08 | C-VER rồi R-HUM | sửa ở P5, P6; **không** mở P7, P10, P11 |
| G3 | AI an toàn để bật | (1) shield chặn 100 % hành động ngoài tập an toàn trong bộ ca thử đối kháng; (2) timeout Cortex ⇒ rơi về chính sách tất định, không dừng bước; (3) ablation: Cortex không tệ hơn baseline bandit và không vi phạm sàn dịch vụ; (4) LLM chỉ ngoài vòng điều khiển, đầu ra LLM là dữ liệu không tin cậy qua validator; (5) mặc định tự chủ = `suggest` | TST-AI-01…09 (TST-AI-08 ở hồ sơ Tier-1, bản đa ngành ở P13; TST-AI-09 là N/A có EV nếu bộ mã hóa bị gỡ theo ADR-022), TST-UNIT-15, TST-VAL-07 | C-VER rồi R-HUM | sửa ở P7; Cortex giữ `off` hoặc `suggest` |
| G4 | Living Lab (người dùng thật, kiểm định thật) | (1) có ý kiến pháp lý có thẩm quyền (ASM-21) và DPIA nộp đúng hạn; (2) citizen report đạt tối thiểu dữ liệu, đồng ý, TTL; (3) kiểm thử bảo mật đầy đủ ASVS L2 (REQ-N-06); (4) kế hoạch kiểm định với dữ liệu thật đã duyệt; (5) vận hành: sao lưu, khôi phục, cảnh báo | TST-E2E-06, TST-SEC-01…09, TST-INT-11 | R-HUM (sau R-REV) | không mở cho người dùng thật |
| G5 | Đa ngành | (1) INV-15…20 pass; (2) INV-20 kiểm khi nạp đồ thị phụ thuộc: cạnh cùng bước là DAG, không có chu trình thiết yếu không nguồn khởi động; (3) mọi gói ngành có TST của gói pass; (4) kết quả STRESS luôn gắn nhãn **không phải dự báo** (ADR-047); (5) kết quả lỗ hổng chỉ ROLE-PLANNER trở lên (ADR-050); (6) KPI-16…25 tính và hiện bất định; (7) mọi mục U mức "Block" của [20 §11] đã đóng hoặc hạ xuống Watch có lý do | TST-INV-15…20, TST-SPF-01…06, TST-HAZ-01…06, TST-VUL-01…04, TST-GOLD-05, TST của WTR, TEL, HLT, ECO, SUP, EMG, STR | C-VER rồi R-HUM | sửa ở P11…P13; gói ngành giữ cờ "thử nghiệm" |

### 3.3 Đồ thị phụ thuộc pha và đường găng

```text
P0 ─► P1 ═G0═► P2 ─► P3 ─► P4 ═G1═┬─► P5 ──┐
                                   ├─► P8   │
                                   └─► P6 ◄─┘ ═G2═┬─► P7 ═G3═► P9 ═G4
                                                  ├─► P10 ──┐
                                                  └─► P11 ◄─┘ ─► P12 ─► P13 ═G5
```

| Mục | Nội dung |
|---|---|
| Đường găng (tuần tự bắt buộc) | P0 → P1 → G0 → P2 → P3 → P4 → G1 → P6 → G2 → P7 → G3 → P9 → G4 |
| Đường găng gói ngành | G2 → P10 (PWR-X cần PWR nền) → P11 → P12 → P13 → G5 |
| Song song được | P5 và P8 song song P6 sau G1; P10 song song P7 sau G2; trong một pha: các làn ở §4…§16 |
| Không song song | P7 trước G2; bất kỳ task T2 hay T2-SP trước G2 (AP-04); P9 trước G3 |
| Thứ tự trong P11 | SPF (khung) → HAZ → VUL → (PWR-X, WTR, TEL song song) |

### 3.4 Quy tắc chuyển pha

| # | Quy tắc |
|---|---|
| 1 | Pha mở khi cổng vào PASS và mọi task "Ra bằng" của pha trước DONE; R-INT ghi `docs/gates/<pha>.md` |
| 2 | Task của pha sau CÓ THỂ nhận sớm **chỉ khi** thuộc làn không phụ thuộc đầu ra chưa DONE và không vượt tầng (R-INT quyết, ghi lý do) |
| 3 | Gói ngành **không** thay đổi hợp đồng của lõi T1: mọi thay đổi lõi đi qua change request và chạy lại G1…G2 phần bị ảnh hưởng |
| 4 | Mọi sai khác giữa kế hoạch và thực tế (trễ, tách task, đổi cỡ) ghi vào §17 (nhật ký thay đổi) chứ không sửa lặng lẽ |

## 4. Pha P0 — Khởi động và đo đạc

Mục tiêu: biến mọi giả định "đo ở P0" thành số liệu có nhãn **C**, dựng khung repo và CI trống nhưng chạy được. Không có mã nghiệp vụ.

### 4.1 Bảng task P0

Cột: Mã · Tiêu đề và đầu ra · Vai · Phụ thuộc · Đọc trước · Nghiệm thu · Liên kết · Cỡ.

| Mã | Tiêu đề và đầu ra | Vai | Phụ thuộc | Đọc trước | Nghiệm thu | Liên kết | Cỡ |
|---|---|---|---|---|---|---|---|
| P0-ARC-01 | Đóng băng bộ đặc tả v1.0: chạy `id-lint`, `plan-lint`, kiểm tham chiếu `[NN §k]`; ghi `docs/spec/SPEC_LOCK.md` (tên, phiên bản, SHA-256 từng tài liệu) | R-ARCH | – | [PLAN §1], [14] | TST-DOC-01, TST-DOC-03 | REQ-N-24, ADR-035 | S |
| P0-ARC-02 | Spike: giấy phép Redis và tương thích Valkey (ASM-15): đọc điều khoản của bản đang dùng; chạy bộ kiểm bus trên Valkey; đầu ra là một mục EV và một ADR (giữ Redis hay chuyển) — không có mã | R-ARCH | – | [01 §4.1], [01 §7] | mục EV và ADR ở [14] | ADR-011, ASM-15 | S |
| P0-DEV-01 | Ghi phiên bản thực dùng của Docker, Compose, Node, npm, Python, uv, MySQL, MongoDB, Redis (lệnh `--version`) vào EV; khóa bằng `engines`, `.python-version`, `.tool-versions` | R-DEV | – | [01 §4.1], [03 §1] | TST-DOC-04 | REQ-N-10, AP-14 | XS |
| P0-DEV-02 | Đo máy tham chiếu: lõi logic, RAM, SSD; thời gian `compose up` của dịch vụ rỗng; thông lượng NumPy nền; chốt quy mô vùng thí điểm; thay ngưỡng **U** của G0 bằng số đo; đầu ra `docs/spec/REFERENCE_MACHINE.md` và EV | R-DEV | P0-DEV-01 | [01 §12], ASM-08, ASM-10 | EV có số đo kèm lệnh và ngày | REQ-N-02, ASM-10 | S |
| P0-DEV-03 | Dựng khung monorepo theo [03 §2]: workspace JS, dự án Python (`uv`), `packages/contracts/ownership.json` rỗng, `.editorconfig`, quy tắc CODEOWNERS; chưa có logic | R-DEV | P0-DEV-01 | [03 §2], ADR-031 | `owner-check` thực thi thành công trên khung; TST-DOC-04 | ADR-031 | S |
| P0-DEV-04 | Dựng CI khung: job `id-lint`, `owner-check`, `import-graph`, `no-wallclock`, kiểm kiểu, kiểm thử, quét phụ thuộc và secret, kiểm pin; bộ nhớ đệm; chạy trên khung | R-DEV | P0-DEV-03 | [06], [01 §11.1] | CI xanh trên khung; TST-SEC-05, TST-SEC-06, TST-DOC-04 | REQ-N-06, REQ-N-10 | M |
| P0-QA-01 | Khung kiểm thử: bố cục thư mục test, quy ước tên, fixture seed, thư viện dung sai dùng chung (tuyệt đối và tương đối), runner Python và JS | R-QA | P0-DEV-03 | [09], [01 §14.1] | một ca kiểm mẫu mỗi runner xanh trên CI; thư viện dung sai có kiểm thử riêng | REQ-N-14 | S |
| P0-DAT-01 | Kiểm kê nguồn dữ liệu (OSM, thời tiết, DEM, dân số, mưa thiết kế, quan trắc): mỗi nguồn ghi giấy phép, URL chính xác, tần suất, độ phân giải, hạn chế; không tải dữ liệu thật | R-DATA | – | [01 §6.5], ASM-12, ASM-18, EV-030 | mỗi nguồn có giấy phép hoặc cờ **U**; không số nào thiếu nguồn | REQ-N-08, REQ-N-13 | S |

**Làn song song.** A: P0-ARC-01, P0-ARC-02 · B: P0-DEV-01 → P0-DEV-02 → (P0-DEV-03 → P0-DEV-04) · C: P0-QA-01 sau P0-DEV-03 · D: P0-DAT-01.

### 4.2 Danh sách kiểm đóng P0

| # | Điều kiện |
|---|---|
| 1 | mọi task P0 DONE |
| 2 | mọi ngưỡng **U** của G0 (thời gian `compose up`, quy mô vùng thí điểm, RTF nền) đã có số đo ở EV |
| 3 | `SPEC_LOCK.md` có băm của 01…20 và PLAN |
| 4 | quyết định Redis hay Valkey đã ghi ADR |
| 5 | CI xanh trên khung rỗng |

---

## 5. Pha P1 — Nền tảng (đóng bằng G0)

Mục tiêu: một lệnh dựng được toàn bộ nền (API, ingest, sim rỗng, UI shell, CSDL, bus, quan sát), có xác thực, hợp đồng và bốn tác vụ nền cho AI-agent (MEM-01, GRAPH-01, CTX-01, VAL-01). Chưa có mô phỏng nghiệp vụ.

### 5.1 Bảng task P1

| Mã | Tiêu đề và đầu ra | Vai | Phụ thuộc | Đọc trước | Nghiệm thu | Liên kết | Cỡ |
|---|---|---|---|---|---|---|---|
| P1-ARC-01 | Dựng `packages/contracts`: `openapi/` (API-*), JSON Schema cho EVT và DAT, `ownership.json` (trường → module chủ ghi), quy trình sinh kiểu TypeScript và mô hình Python từ schema | R-ARCH | P0-DEV-03 | [01 §3.4], [01 §8], [10] | TST-CON-01, TST-CON-02 | AP-03, REQ-N-12 | M |
| P1-ARC-02 | Spike chọn thư viện UUID v7 (TypeScript và Python): thứ tự thời gian, giấy phép, bảo trì; đầu ra là EV và ADR | R-ARCH | – | [01 §6] | mục EV và ADR ở [14] | ASM-14, AP-14, REQ-N-10 | S |
| P1-DEV-01 | `infra/compose/compose.yaml`: ba mạng `net_front`, `net_back`, `net_data`; volume bền và volume dùng chung theo chiều ghi; `healthz` và `readyz`; profile `observability` và `legacy`; `depends_on` theo điều kiện *healthy*; DB không nằm trong `net_front` | R-DEV | P0-DEV-04 | [01 §4.3], [03 §4] | TST-INT-10 | REQ-N-11 | M |
| P1-DEV-02 | Kiểm kê Tier-0 (Web OS, elevator, backend Python/SQLite cũ): danh mục tệp, phụ thuộc, cách chạy; đặt dưới `legacy/**`, bật bằng profile `legacy` | R-DEV | P0-DEV-03 | [01 §9], ADR-039, ASM-23 | tệp kiểm kê đủ ba mục; TST-INT-10 với profile `legacy` | ADR-039 | S |
| P1-DB-01 | Lược đồ MySQL `hcos_core` (người dùng, refresh token, scenario, run, audit, catalogue) bằng Prisma và migration theo mẫu *expand → migrate → contract* | R-BE | P1-ARC-01, P1-DEV-01, P1-DB-03 | [01 §6], [03 §5], [08] | TST-INT-01, TST-INT-02, TST-CON-06 | REQ-F-04, AP-11 | M |
| P1-DB-02 | Spike và đo MongoDB 8.0: time-series (`metaField`), 2dsphere, TTL, change streams, replica set đơn nút `rs0` bằng job init; đo BM-DB-01; quyết định dùng change streams hay không | R-BE | P1-DEV-01 | [01 §6], EV-003 | BM-DB-01 đạt ngân sách ở [13]; ADR | ADR-005, ASM-14 | M |
| P1-DB-03 | CI tương thích Prisma 7.10.x với MySQL 9.7 (không chặn baseline 8.4); kết quả ghi EV | R-BE | P0-DEV-04 | [01 §14.2], EV-008 | job CI chạy và ghi kết quả | ADR-005 | S |
| P1-DB-04 | Lược đồ `hcos_ingest` bằng Sequelize migration: job, nguồn, lô, khóa chống trùng | R-BE | P1-DEV-01 | [01 §6], [03 §5] | TST-INT-02, TST-CON-06 | REQ-F-06 | M |
| P1-BUS-01 | Bus Redis Streams: tên `hcos:bus:*`, nhóm consumer, khóa idempotency, DLQ, `MAXLEN`; đo BM-BUS-01 | R-BE, R-SIM | P1-DEV-01, P1-ARC-01 | [01 §7], ADR-011 | TST-INT-03, BM-BUS-01 đạt ngân sách | REQ-N-04, ADR-011 | L |
| P1-AUT-01 | Spike chọn thư viện Argon2id và client Redis cho Node: đầu ra là EV và ADR | R-BE | – | [01 §11.1], ASM-25 | mục EV và ADR ở [14] | ASM-25, REQ-N-06, REQ-N-10 | S |
| P1-AUT-02 | Xác thực: register, login, refresh, logout, me; JWT ES256 với `kid` và JWKS; cookie `HttpOnly`; xoay vòng refresh; giới hạn tốc độ theo IP và theo tài khoản; khóa mềm có backoff (E-AUTH-006); audit đăng nhập | R-BE | P1-DB-01, P1-AUT-01 | [01 §8], [01 §11.1], [03 §8] | TST-UNIT-12, TST-SEC-02, TST-SEC-03 | REQ-F-01, REQ-F-02, API-AUTH-01…06 | L |
| P1-AUT-03 | RBAC bốn vai người dùng và vai dịch vụ; guard mặc định *deny*; đổi vai (API-USR-01, API-USR-02); audit | R-BE | P1-AUT-02 | [01 §3.4], [01 §11.2] | TST-SEC-01 | REQ-F-03, REQ-N-07 | M |
| P1-API-01 | Khung `svc-api` (NestJS 12.1 ESM): cấu hình kiểm schema khi khởi động; lỗi problem+json (RFC 9457) với mã E-*; phiên bản `/api/v1`; API-SYS-01…04; giới hạn tốc độ có `RateLimit-*` | R-BE | P1-ARC-01, P1-DEV-01 | [01 §8], [01 §4.5], [03 §9] | TST-CON-01, TST-INT-10 | REQ-F-04, REQ-N-03 | M |
| P1-API-02 | Ops và audit: API-OPS-01…05 (dịch vụ, hàng đợi, phát lại DLQ, audit, cờ tính năng) | R-BE | P1-API-01, P1-BUS-01, P1-AUT-03 | [01 §8], [01 §7] | TST-INT-09 | REQ-F-43 | M |
| P1-ING-01 | Khung `svc-ingest` (Express 5.3, Sequelize 6.37): job, nguồn, allowlist miền, kiểm giấy phép, timeout và trần kích thước phản hồi, chống SSRF; API-ING-01…03 | R-BE | P1-DB-04, P1-API-01 | [01 §4.2] (X14), [01 §11.2] | TST-UNIT-13, TST-SEC-08 | REQ-F-06, REQ-N-08 | L |
| P1-ING-02 | Connector OSM và chuẩn hóa sang `DAT-NET-*`, `DAT-GEO-*`: đơn vị SI, CRS EPSG:4326 trao đổi và EPSG:32648 tính toán; ghi provenance | R-DATA, R-BE | P1-ING-01, P0-DAT-01 | [08], [01 §6.5], AP-07 | TST-INT-05, TST-CON-05 | REQ-F-06, REQ-F-07, REQ-N-13, REQ-N-19 | L |
| P1-ING-03 | Connector thời tiết và mưa quan trắc (nguồn có giấy phép); chuẩn hóa `DAT-OBS-*`; độ bất định σ theo lớp nguồn | R-DATA | P1-ING-01 | [08], [01 §6.5] | TST-UNIT-13, TST-INT-05 | REQ-F-06, REQ-N-13 | M |
| P1-SIM-01 | Khung `svc-sim` (Python 3.14, `uv.lock`, ghim FastAPI và ghi EV): controller, worker `spawn`, heartbeat 5 s, mỗi run một tiến trình đơn luồng (`OMP`, `MKL`, `OPENBLAS` = 1); API-SIM-01…03 bản stub có hợp đồng | R-SIM | P1-ARC-01, P1-DEV-01, P1-BUS-01 | [01 §4.4], [01 §11.7], ADR-042 | TST-DET-04, TST-PERF-09 | REQ-N-01, REQ-N-16, ASM-14 | L |
| P1-SIM-02 | MOD-DSET: registry dataset và tham số có phiên bản, xác minh băm, nạp `DAT-PRM-*`; từ chối giá trị thiếu nguồn (E-DAT-005) | R-SIM, R-DATA | P1-SIM-01, P1-ING-02 | [08], [01 §6.5] | TST-INT-05, TST-UNIT-14 | REQ-F-05, REQ-F-30 | M |
| P1-OBS-01 | OpenTelemetry: chọn phiên bản và collector; `trace_id` xuyên API → bus → sim; `/metrics` ở mọi service; log JSON có cấu trúc, che trường nhạy cảm; profile `observability` (Prometheus, Grafana) | R-DEV | P1-DEV-01, P1-API-01, P1-SIM-01 | [13], [01 §11.4] | TST-PERF-09, TST-SEC-06 | REQ-N-09 | M |
| P1-SEC-01 | Ánh xạ OWASP ASVS L2: bảng điều khoản → kiểm soát → nơi thực thi → TST (hoặc lý do loại); R-HUM duyệt | R-REV | P1-API-01 | [01 §11], [03 §8] | bảng đủ mọi điều khoản; mọi điều khoản được chọn có TST | REQ-N-06 | M |
| P1-SEC-02 | Quét phụ thuộc (OSV và `audit`), quét secret, SBOM, kiểm cấm tag `latest`, kiểm quy tắc phụ thuộc mới ([01 §11.1]) | R-REV, R-DEV | P0-DEV-04 | [01 §11.1] | TST-SEC-05, TST-SEC-06, TST-DOC-04 | REQ-N-10 | S |
| P1-UI-01 | Spike chọn công cụ sinh RTK Query từ OpenAPI: đầu ra là EV và ADR | R-FE | P1-ARC-01 | [01 §9] | mục EV và ADR ở [14] | AP-03, ADR-027, REQ-N-10 | S |
| P1-UI-02 | Spike chọn thư viện i18n VN/EN: đầu ra là EV và ADR | R-FE | – | [01 §9.4] | mục EV và ADR ở [14] | REQ-N-18 | S |
| P1-UI-03 | Shell `web` (Next.js 16.4 chế độ client, tắt Server Actions, `rewrites`, tối ưu ảnh; React 19.3, React Router 8.4 từ gói `react-router`, Redux Toolkit 2.13, Tailwind 4.3); MOD-UIOS: window manager, app launcher, cầu nối Tier-0 nhúng elevator | R-FE | P1-UI-01, P1-UI-02, P1-DEV-02, P1-AUT-02 | [01 §9], ADR-012, ADR-039 | TST-E2E-05, TST-E2E-07 | REQ-F-37, REQ-N-18 | L |
| P1-UI-04 | `ops-console` (Next.js 16.4, Bootstrap 5.3.8, react-bootstrap 2.10): dịch vụ, hàng đợi, DLQ, audit, cờ tính năng; MOD-UIOPS | R-FE | P1-API-02, P1-UI-01 | [01 §9], [01 §8] | TST-INT-09, TST-E2E-07 | REQ-F-43 | M |
| P1-DOC-01 | Công cụ tài liệu chạy trong CI: `id-lint`, `plan-lint` (gồm `--emit` sinh Phụ lục A…D của PLAN), kiểm tham chiếu `[NN §k]`, kiểm bảng bảo toàn tri thức | R-ARCH | P0-DEV-04 | [PLAN §1.2], [14] | TST-DOC-01, TST-DOC-02, TST-DOC-03 | REQ-N-24 | M |
| MEM-01 | Tác vụ nền: chính sách bộ nhớ của agent theo [15]: kho ghi nhớ, ranh giới ghi, hết hạn, xóa | R-AI | P0-ARC-01 | [15], [17] | TST-CTX-01 | AP-12 | M |
| GRAPH-01 | Tác vụ nền: đồ thị trí tuệ mã nguồn theo [16]: nút (tệp, module, ID, hợp đồng, test), cạnh (import, ghi, phát, nhận, kiểm); truy vấn "ai ghi trường X", "test nào bảo vệ REQ Y" | R-AI | P1-ARC-01 | [16], [10] | TST-CTX-03 | AP-01, AP-02 | L |
| CTX-01 | Tác vụ nền: gói ngữ cảnh theo task theo [17]: đọc trước, hợp đồng, vùng ghi, băm, trần kích thước, quy tắc cắt | R-AI | GRAPH-01, MEM-01 | [17] | TST-CTX-04 | AP-12 | M |
| VAL-01 | Tác vụ nền: kiểm toàn vẹn và kiểm chứng ngữ cảnh theo [19]: so băm gói ngữ cảnh với nguồn, phát hiện lệch tài liệu–mã, kiểm "đọc đủ trước khi viết" | R-QA | CTX-01 | [19] | TST-CTX-05 | AP-12 | M |
| P1-QA-01 | Kiểm thử hợp đồng trong CI: schema, tương thích ngược, migration lên/xuống, đơn vị và CRS, hợp đồng `svc-api` ↔ `svc-sim` | R-QA | P1-ARC-01, P1-API-01, P1-SIM-01 | [09], [01 §8] | TST-CON-01…06 xanh | REQ-N-12, AP-03 | M |
| P1-QA-02 | Compose smoke và fault injection: lên được, `healthz`, `readyz`, E2E tối thiểu; giết lần lượt redis, mongo, mysql, worker, cortex và kiểm suy giảm đúng [01 §11.3] | R-QA | P1-DEV-01, P1-API-02, P1-SIM-01 | [01 §11.3], [09] | TST-INT-10, TST-INT-11 | REQ-N-05, REQ-N-11 | M |
| P1-QA-03 | Đóng G0: chạy bộ kiểm G0 (§3.2) trên nhánh tích hợp và ghi `docs/gates/G0.md` với băm commit | R-QA | mọi task P1 và nền | [PLAN §3.2] | mọi điều kiện của G0 | AP-04 | S |

### 5.2 Làn song song và thứ tự

| Làn | Thứ tự | Vùng ghi |
|---|---|---|
| A. Hạ tầng | P1-DEV-01 → (P1-DB-01…04, P1-BUS-01) → P1-OBS-01 | `infra/**`, `services/*/migrations/**` |
| B. Backend | P1-API-01 → P1-AUT-02 → P1-AUT-03 → P1-API-02 → P1-ING-01 → (P1-ING-02, P1-ING-03) | `services/svc-api/**`, `services/svc-ingest/**` |
| C. Mô phỏng | P1-SIM-01 → P1-SIM-02 | `services/svc-sim/sim/{dset}/**`, khung `svc-sim` |
| D. UI | (P1-UI-01, P1-UI-02) → P1-UI-03 → P1-UI-04 | `apps/**` |
| E. Agent nền | MEM-01 và GRAPH-01 → CTX-01 → VAL-01; P1-DOC-01 song song | `tools/agent/**`, `docs/spec/**` |
| F. Bảo mật và kiểm thử | P1-SEC-01, P1-SEC-02, P1-QA-01, P1-QA-02 → P1-QA-03 | `tools/security/**`, `**/tests/**` |

### 5.3 Điểm mở của P1 (nhãn U)

| # | Điểm mở | Cách đóng |
|---|---|---|
| 1 | Phiên bản FastAPI và thư viện Python khả dụng trên Python 3.14 (ASM-14) | `uv lock` và chạy test (P1-SIM-01) |
| 2 | Có dùng Mongo change streams hay không | quyết ở P1-DB-02, ghi ADR |
| 3 | Thư viện UUID v7, Argon2id, client Redis | P1-ARC-02, P1-AUT-01 |
| 4 | Công cụ sinh RTK Query, thư viện i18n | P1-UI-01, P1-UI-02 |
| 5 | Cấu trúc repo Tier-0 cũ (ASM-23) | P1-DEV-02 |
| 6 | Ngưỡng độ trễ bus | BM-BUS-01 (P1-BUS-01) |

## 6. Pha P2 — Lõi mạng đường và giao thông

Mục tiêu: mô phỏng giao thông đường bộ tất định trên vùng thí điểm với cổng bất biến; chưa có mưa, ngập hay kịch bản. Ra bằng: INV-01…05 và TST-UNIT-02…06 xanh trên vùng thí điểm. Thứ tự cập nhật trong bước đồng bộ theo [01 §3.3].

### 6.1 Bảng task P2

| Mã | Tiêu đề và đầu ra | Vai | Phụ thuộc | Đọc trước | Nghiệm thu | Liên kết | Cỡ |
|---|---|---|---|---|---|---|---|
| P2-SIM-01 | MOD-STATE: lưu trường, vùng staging, snapshot, băm trạng thái, kiểm quyền ghi theo `ownership.json` (một chủ ghi mỗi trường) | R-SIM | P1-SIM-02, P1-ARC-01 | [01 §3.2], [01 §6], [02 §13] | TST-INV-14 | REQ-F-08, AP-01 | L |
| P2-SIM-02 | Định cỡ và đo nền: BM-SIM-01, BM-SIM-02, BM-SIM-04; chọn thư viện đường đi ngắn biên dịch cho MOD-ASG; quyết định Numba hay Cython (ASM-24); chốt quy mô vùng thí điểm; cập nhật ngân sách thời gian ở [13] | R-SIM | P1-SIM-01, P0-DEV-02 | [01 §12], ASM-08, ASM-24 | BM-SIM-01, BM-SIM-02, BM-SIM-04 có số đo; mục EV và ADR | REQ-N-02, ASM-24 | M |
| P2-SIM-03 | MOD-CLK: hàng đợi DES tất định (khóa ghép), bước đồng bộ, checkpoint, rollback có chia nửa Δt tối đa 3 lần, replay | R-SIM | P2-SIM-01 | [01 §3], [02 §0], ADR-041, ADR-042 | TST-UNIT-10, TST-DET-03 | REQ-F-09, REQ-N-01 | L |
| P2-SIM-04 | MOD-BUS phía sim: hàng đợi nội bộ tất định và client Redis Streams; phát EVT-RUN-*; nhận job at-least-once với khóa idempotency | R-SIM | P2-SIM-03, P1-BUS-01 | [01 §7], [10] | TST-INT-03, TST-DET-02 | REQ-N-04, ADR-011 | M |
| P2-SIM-05 | MOD-GEO: CRS, chỉ mục không gian (chọn ở [03]), nạp lớp tĩnh | R-SIM | P1-SIM-02 | [01 §6.5], [08] | TST-UNIT-02, TST-CON-05 | REQ-F-07, AP-07 | M |
| P2-SIM-06 | MOD-VAL (cổng bất biến): đánh giá INV-01…05 ở mỗi bước đồng bộ; vi phạm ⇒ rollback và mã E-VAL-*; DAT-VAL-01; EVT-VAL-01 | R-SIM, R-QA | P2-SIM-03, P2-NET-03 | [02 §13], [01 §3.2] | TST-INV-01…05, TST-UNIT-10 | REQ-F-35, AP-06 | L |
| P2-NET-01 | MOD-NET: đồ thị đường từ `DAT-NET-*`, trạng thái động của cạnh và nút, EVT-NET-* | R-SIM | P2-SIM-01, P2-SIM-05 | [02 §3], [08] | TST-UNIT-02 | REQ-F-07 | M |
| P2-NET-02 | MOD-DEM: nhu cầu OD, hồ sơ thời gian, cơ cấu phương tiện (PCE); nhu cầu tổng hợp, không dữ liệu cá nhân thật | R-SIM, R-DATA | P2-NET-01 | [02 §3], [08], NB-03 | TST-UNIT-03 | REQ-F-10, NB-03 | M |
| P2-NET-03 | MOD-TRF: CTM vĩ mô 12 bước con, vector hóa NumPy, điều kiện CFL, bảo toàn khối lượng | R-SIM | P2-NET-01, P2-NET-02, P2-SIM-03 | [02 §3], [01 §12] | TST-UNIT-03, TST-MMS-01, TST-INV-01…05 | REQ-F-10 | L |
| P2-NET-04 | MOD-ASG: phân bổ Wardrop bằng MSA hoặc Frank–Wolfe theo kỷ nguyên 300 s, warm-start, đường đi ngắn biên dịch | R-SIM | P2-NET-03, P2-SIM-02 | [02 §4], [01 §12] | TST-CONV-03, TST-INV-12 | REQ-F-11 | L |
| P2-NET-05 | MOD-SIG: đèn cố định và Webster; max-pressure tùy chọn | R-SIM | P2-NET-03 | [02 §5] | TST-UNIT-06 | REQ-F-12 | M |
| P2-API-01 | `svc-api`: API-SIM-01 (preflight) và API-SIM-03 (trạng thái) gọi `svc-sim` bằng JWT dịch vụ `aud=svc-sim`; API-CAT-01 (mạng) | R-BE, R-SIM | P1-API-01, P2-NET-01 | [01 §8], [01 §4.2] | TST-CON-02, TST-SEC-01 | REQ-F-07 | M |
| P2-UI-01 | MOD-UIMAP nền: bản đồ 2D, lớp mạng tĩnh từ API-CAT-01, chọn cạnh | R-FE | P1-UI-03, P2-API-01 | [01 §9] | TST-E2E-03 | REQ-F-38 | M |
| P2-DAT-01 | Bộ dữ liệu vùng thí điểm: chọn vùng (ASM-08), nạp OSM, nhu cầu tổng hợp, tham số CTM ban đầu trong `DAT-PRM-*` có nguồn hoặc cờ **U** | R-DATA | P1-ING-02, P0-DEV-02 | [08], ASM-08 | TST-INT-05; mỗi tham số có nguồn hoặc cờ U | REQ-F-07, REQ-F-10, NB-03 | M |
| P2-QA-01 | Kiểm thử nền P2: MMS cho CTM, kiểm tất định, golden đầu tiên trên mạng mẫu (SCN-010) | R-QA | P2-NET-05, P2-SIM-06 | [09], [02 §17] | TST-MMS-01, TST-DET-01…05, TST-GOLD-01 | REQ-N-01, REQ-N-15 | L |
| P2-QA-02 | Hiệu năng P2: RTF ≥ 10 trên vùng thí điểm, RAM mỗi worker | R-QA | P2-QA-01, P2-SIM-02 | [01 §12], [13] | TST-PERF-02, TST-PERF-03 | REQ-N-02, REQ-N-17 | M |

**Làn.** A (lõi): P2-SIM-01 → P2-SIM-03 → (P2-SIM-04, P2-SIM-06) · B (mạng): P2-NET-01 → P2-NET-02 → P2-NET-03 → (P2-NET-04, P2-NET-05) · C (giao diện): P2-API-01 → P2-UI-01 · D (dữ liệu và kiểm thử): P2-DAT-01, P2-SIM-02, P2-QA-01, P2-QA-02.

**Điểm mở (U).** Bước đồng bộ Δτ và bước con (đo ở P2-SIM-02) · dung sai tất định ε_det (đề xuất 1e-9 tương đối) · thư viện đường đi ngắn biên dịch · kích thước vùng thí điểm.

---

## 7. Pha P3 — Mưa, ngập, tác động

Mục tiêu: thêm cưỡng bức mưa, Flood-lite và tác động ngập lên năng lực cạnh, không phá bất biến của P2. Ra bằng: TST-INV-08, TST-MMS-04, TST-INT-07 xanh.

### 7.1 Bảng task P3

| Mã | Tiêu đề và đầu ra | Vai | Phụ thuộc | Đọc trước | Nghiệm thu | Liên kết | Cỡ |
|---|---|---|---|---|---|---|---|
| P3-DAT-01 | Nguồn dữ liệu Hà Nội và mưa thiết kế (ASM-12, ASM-18): tìm nguồn có giấy phép cho IDF, DEM, lịch sử ngập; ghi lô vào registry; nháp hàng `DAT-WX-*`, `DAT-HYD-*` | R-DATA | P1-ING-03 | [08], ASM-12, ASM-18 | mỗi nguồn có giấy phép; không số nào thiếu nguồn | REQ-N-08, REQ-N-13 | S |
| P3-DAT-02 | Tham số ngập (CN, Manning, thấm…) trong `DAT-PRM-*` có nguồn và nhãn tin cậy | R-DATA | P3-DAT-01 | [08], [02 §7] | TST-INT-05; không tham số thiếu nguồn (E-DAT-005) | REQ-F-13 | M |
| P3-WX-01 | MOD-WX: mưa thiết kế (IDF → hyetograph) và mưa quan trắc; không dự báo và không nowcast (NB-14) | R-SIM | P2-SIM-03, P3-DAT-01 | [02 §7], NB-14 | TST-UNIT-07 | REQ-F-13, NB-14 | M |
| P3-WX-02 | MOD-HYD Flood-lite: SCS-CN và độ sâu ngập, cân bằng thể tích | R-SIM | P3-WX-01, P2-SIM-05, P3-DAT-02 | [02 §7] | TST-MMS-04, TST-INV-08 | REQ-F-13 | L |
| P3-WX-03 | MOD-IMP: ánh xạ độ sâu ngập sang năng lực và tốc độ cạnh; EVT-IMP-01, EVT-NET-01…03 | R-SIM | P3-WX-02, P2-NET-01 | [02 §8], [10] | TST-INT-07 | REQ-F-14 | M |
| P3-WX-04 | Ghép WX → HYD → IMP → NET → TRF theo thứ tự cập nhật [01 §3.3]; kiểm INV và tất định | R-SIM | P3-WX-03, P2-NET-03 | [01 §3.3], [02 §13] | TST-INV-01…05, TST-INV-08, TST-DET-01 | REQ-F-13, REQ-F-14 | M |
| P3-QA-01 | Kiểm chứng ngập: MMS cho HYD và ca giải tích; đối chiếu sơ bộ điểm ngập lịch sử khi có dữ liệu (nhãn **U**); hoàn tất ở P6 | R-QA | P3-WX-04 | [09], [02 §17] | TST-MMS-04, TST-VAL-03 (sơ bộ) | REQ-F-13, REQ-N-14 | M |
| P3-UI-01 | Lớp ngập trên bản đồ (độ sâu, đường ngập) | R-FE | P2-UI-01, P3-WX-04 | [01 §9] | TST-E2E-03 | REQ-F-38 | S |
| P3-QA-02 | Hiệu năng và hồi quy P3: RTF khi bật ngập; golden thứ hai | R-QA | P3-QA-01 | [01 §12], [09] | TST-PERF-02, TST-GOLD-02 | REQ-N-02, REQ-N-01 | S |

**Làn.** A: P3-DAT-01 → P3-DAT-02 · B: P3-WX-01 → P3-WX-02 → P3-WX-03 → P3-WX-04 · C: P3-QA-01 → P3-QA-02 · D: P3-UI-01.

**Điểm mở (U).** Mưa thiết kế và IDF cho Hà Nội (nguồn chính thức), bảng độ sâu–năng lực cạnh, dữ liệu điểm ngập để kiểm chứng.

---

## 8. Pha P4 — Kịch bản, can thiệp, KPI, báo cáo, thời gian thực (đóng bằng G1)

Mục tiêu: người dùng tạo kịch bản, chạy, xem KPI, so sánh, phát lại, tất cả qua API và UI, có replay tất định. Ra bằng: **G1**.

### 8.1 Bảng task P4

| Mã | Tiêu đề và đầu ra | Vai | Phụ thuộc | Đọc trước | Nghiệm thu | Liên kết | Cỡ |
|---|---|---|---|---|---|---|---|
| P4-ARC-01 | Đóng băng hợp đồng v1 cho SCN, RUN, RES, WS, INT (OpenAPI, JSON Schema, EVT), phiên bản `CV-1` | R-ARCH | P1-QA-03 | [01 §8], [10] | TST-CON-01…04 | REQ-F-15, AP-03 | M |
| P4-SCN-01 | MOD-SCN: biên dịch kịch bản thành lịch sự kiện; bất biến sau publish; validator TypeScript ở `svc-api` và validator Python dùng chung schema | R-SIM, R-BE | P4-ARC-01, P3-WX-04 | [01 §3], [11] | TST-UNIT-16, TST-INT-08 | REQ-F-15, REQ-F-16 | L |
| P4-SCN-02 | Xác minh trạng thái thực thi vùng phát thải thấp cho SCN-007 (EV-024): đối chiếu văn bản hoặc tin chính thức; đầu ra là EV và cập nhật mô tả SCN-007 ở [11] | R-DATA | – | [11], EV-024 | mục EV có trích dẫn nguồn | REQ-F-15 | S |
| P4-SCN-03 | MOD-INT: danh mục can thiệp (API-INT-01), shield năm kiểm (schema và biên; khả thi topology; ngân sách mỗi giờ; chính sách duyệt; thử bất biến một bước); EVT-INT-01, EVT-INT-02 | R-SIM | P4-SCN-01 | [01 §10.2], [02 §13] | TST-UNIT-16, TST-INT-08, TST-AI-02 | REQ-F-17, REQ-F-18 | L |
| P4-SCN-04 | MOD-MET: KPI-01…15 và khoảng tin cậy, tổng hợp theo lô; `DAT-MET-01…03`; EVT-MET-01 | R-SIM | P3-WX-04 | [07], [02 §12] | TST-UNIT-09 | REQ-F-19 | L |
| P4-SCN-05 | So sánh base và alt (API-RES-06) và báo cáo có provenance (MOD-REP, API-RES-05, EVT-REP-01, `DAT-RUN-03`) | R-SIM, R-BE | P4-SCN-04, P4-API-03 | [01 §8], [08] | TST-E2E-01, TST-E2E-02 | REQ-F-20, REQ-F-24, REQ-N-22 | L |
| P4-SIM-01 | Replay và nhánh: manifest run (version triple), checkpoint resume, so sánh băm trạng thái; API-RUN-05, API-RUN-06 ở phía sim | R-SIM | P2-SIM-03, P4-SCN-01 | [01 §6.5], [01 §11.7] | TST-DET-01…05, TST-E2E-04 | REQ-F-21, REQ-F-22, REQ-N-01, REQ-N-20 | L |
| P4-SIM-02 | Ghi kết quả vào MongoDB: chuỗi thời gian KPI, trường, nhật ký sự kiện có lấy mẫu; user `sim` quyền ghi `hcos_ts` | R-SIM | P4-DB-01, P2-SIM-04 | [01 §6], [03 §6] | TST-INT-02, BM-DB-01 | REQ-F-19, AP-11 | M |
| P4-DB-01 | MongoDB: bộ sưu tập kết quả (metrics time-series, fields, events, `cortex_decisions` rỗng), chỉ mục, TTL và lưu giữ theo [03] | R-BE | P1-DB-02 | [01 §6], [03 §6] | TST-INT-02, BM-DB-01 | REQ-F-19 | M |
| P4-API-01 | API-SCN-01…07 và API-SCN-09: tạo, liệt kê, đọc, sửa, xóa, validate, publish (planner), clone; lưu `hcos_core` | R-BE | P1-AUT-03, P4-ARC-01, P4-SCN-01 | [01 §8], [01 §3.4] | TST-CON-01, TST-SEC-01, TST-UNIT-16 | REQ-F-15 | L |
| P4-API-02 | API-RUN-01…06: tạo và hủy run, xếp hàng EVT-RUN-01, trạng thái, nhánh, replay | R-BE | P1-BUS-01, P4-API-01, P2-API-01 | [01 §7], [01 §8] | TST-INT-03, TST-INT-06, TST-CON-04 | REQ-F-21, REQ-F-22 | L |
| P4-API-03 | API-RES-01…07 và API-CAT-02…04: metrics, summary, fields, events, báo cáo, so sánh, artifact; phân trang | R-BE | P4-SCN-04, P4-DB-01 | [01 §8], [03 §6] | TST-CON-01, TST-PERF-04 | REQ-F-19, REQ-N-03 | L |
| P4-API-04 | MOD-RT: cổng WebSocket `/ws` (subprotocol `hcos.v1`), fan-out delta từ `hcos:rt:<run_id>`, giới hạn tốc độ, xác thực | R-BE | P4-API-02, P1-AUT-02 | [01 §7], [01 §8.3] | TST-INT-06, TST-PERF-05, TST-SEC-03 | REQ-F-23, REQ-N-04 | L |
| P4-UI-01 | MOD-UISCN: trình dựng kịch bản và biên tập can thiệp sinh từ schema; kiểm phía client chỉ để tiện, không phải nguồn sự thật | R-FE | P4-API-01, P1-UI-03 | [01 §9], [11] | TST-E2E-02 | REQ-F-39 | L |
| P4-UI-02 | MOD-UIDASH: dashboard KPI và so sánh base/alt; hiện khoảng bất định, miền hợp lệ, version triple | R-FE | P4-API-03 | [01 §9.5], [07] | TST-E2E-02, TST-E2E-08 | REQ-F-40, REQ-N-23 | L |
| P4-UI-03 | Spike kỹ thuật lớp bản đồ động (ADR) rồi triển khai lớp tắc nghẽn và ngập động qua WS | R-FE | P2-UI-01, P4-API-04 | [01 §9], [13] | TST-E2E-03; mục ADR ở [14]; ngân sách khung hình ở [13] | REQ-F-38 | L |
| P4-UI-04 | Trạng thái run, phát lại (scrub) và nhánh trên UI | R-FE | P4-UI-03, P4-API-02 | [01 §9] | TST-E2E-04 | REQ-F-22 | M |
| P4-DAT-01 | Tập kịch bản mẫu SCN-001…010: manifest, seed, băm; chi tiết ở [11] | R-DATA, R-SIM | P4-SCN-01 | [11] | TST-GOLD-01…04 | REQ-F-15, REQ-N-01 | M |
| P4-SEC-01 | Rà bảo mật P4: chống injection trong kịch bản và truy vấn (loại toán tử `$` của Mongo), CSRF, kích thước tải lên | R-REV | P4-API-04 | [01 §11.1] | TST-SEC-04, TST-SEC-07 | REQ-N-06 | M |
| P4-OBS-01 | Metrics và cảnh báo vòng RE:ACT: thời gian mỗi bước, RTF, độ trễ sự kiện, hàng đợi; dashboard Grafana | R-DEV | P1-OBS-01, P4-API-04 | [13] | TST-PERF-09 | REQ-N-09 | M |
| P4-QA-01 | E2E vòng RE:ACT, golden và replay | R-QA | P4-SIM-01, P4-API-04, P4-UI-04 | [09] | TST-E2E-01…04, TST-GOLD-01…04, TST-DET-01…05 | REQ-N-01, REQ-F-21 | L |
| P4-QA-02 | Benchmark độ trễ API dưới tải (BM-API-01), độ trễ sự kiện và thông lượng WS | R-QA | P4-API-03, P4-API-04 | [13], [01 §12.5] | BM-API-01, TST-PERF-04, TST-PERF-05 | REQ-N-03, REQ-N-04 | M |
| P4-QA-03 | Đóng G1: chạy bộ kiểm G1 (§3.2) và ghi `docs/gates/G1.md` với băm commit | R-QA | mọi task P4 | [PLAN §3.2] | mọi điều kiện của G1 | AP-04 | S |

**Làn.** A (sim): P4-SCN-01 → (P4-SCN-03, P4-SIM-01) và P4-SCN-04 → P4-SIM-02 · B (backend): P4-ARC-01 → P4-API-01 → P4-API-02 → P4-API-04, song song P4-DB-01 → P4-API-03 · C (UI): P4-UI-01, P4-UI-02, P4-UI-03 → P4-UI-04 · D (dữ liệu, bảo mật, quan sát): P4-SCN-02, P4-DAT-01, P4-SEC-01, P4-OBS-01 · E (kiểm thử): P4-QA-01, P4-QA-02 → P4-QA-03.

**Điểm mở (U).** Độ trễ API và thông lượng WS (BM-API-01) · kỹ thuật lớp bản đồ động (P4-UI-03) · trạng thái thực thi vùng phát thải thấp của SCN-007 (P4-SCN-02) · tỷ lệ lấy mẫu nhật ký sự kiện.

## 9. Pha P5 — UQ, tối ưu, lý thuyết trò chơi

Mục tiêu: ensemble và khoảng tin cậy, độ nhạy, tối ưu can thiệp đa mục tiêu, so sánh cân bằng người dùng (UE) với tối ưu hệ thống (SO). Vào khi G1 (AP-04); chạy song song với P6 và P8; P6 dùng MOD-OPT của P5 để hiệu chuẩn. Ra bằng: TST-CONV-04, TST-VAL-05, TST-UNIT-18, TST-MMS-06 xanh.

Quy tắc giao diện của pha: **không thêm endpoint**. Tham số ensemble là trường tùy chọn của API-RUN-01 trong `v1` (TST-CON-04); khoảng tin cậy đi qua API-RES-02; kết quả độ nhạy và mặt Pareto là artifact tải qua API-RES-07. Nếu sản phẩm cần endpoint riêng, đó là thay đổi theo [12] và cập nhật [01 §8.2].

### 9.1 Bảng task P5

| Mã | Tiêu đề và đầu ra | Vai | Phụ thuộc | Đọc trước | Nghiệm thu | Liên kết | Cỡ |
|---|---|---|---|---|---|---|---|
| P5-UQ-01 | Đo hiệu suất ensemble nhiều worker (BM-SIM-03): thông lượng theo số worker và RAM; chốt trần ensemble mặc định; ghi EV | R-SIM | P4-QA-03 | [01 §12.6], [01 §12.8], [02 §12.4] | BM-SIM-03 có số đo trên máy tham chiếu; mục EV ghi cấu hình máy | REQ-N-16 | M |
| P5-UQ-02 | MOD-UQ: ensemble N thành viên, seed con theo khóa tên sinh từ seed gốc, trung bình, sai số chuẩn theo N, khoảng tin cậy; ghi `DAT-MET-02` | R-SIM | P5-UQ-01, P4-SIM-01 | [02 §12.4], [01 §11.7] | TST-CONV-04, TST-DET-02 | REQ-F-25 | L |
| P5-UQ-03 | Độ nhạy: Morris để sàng lọc rồi Sobol (chỉ số bậc nhất và tổng) trên tham số `DAT-PRM-*`; khoảng tin cậy bootstrap; xuất artifact | R-SIM | P5-UQ-02 | [02 §12.5] | TST-VAL-05 (hàm giải tích có chỉ số đã biết) | REQ-F-26 | L |
| P5-UQ-04 | MOD-OPT (can thiệp): ε-constraint và NSGA-II trên tập can thiệp của API-INT-01; tập đề xuất đi qua hàng duyệt `DAT-INT-01` và shield; seed theo khóa | R-SIM | P4-SCN-03, P5-UQ-02 | [02 §11.5], [01 §3.3] | TST-UNIT-18 (mặt Pareto đã biết), TST-DET-02 | REQ-F-27 | L |
| P5-UQ-05 | MOD-GAME: UE so với SO, giá hỗn loạn (PoA), ca Braess và Pigou; Stackelberg, trò chơi Bayes, chicken, QRE theo ADR-024; MFG và Shapley tùy chọn, mặc định tắt | R-SIM | P2-NET-04 | [02 §4.4], [02 §4.5], [01 §10.6] | TST-MMS-06 (nghiệm giải tích Braess và Pigou) | REQ-F-28, ADR-024 | L |
| P5-API-01 | Trường ensemble tùy chọn của API-RUN-01 (số thành viên, seed gốc, ngân sách); API-RES-02 trả khoảng tin cậy; độ nhạy và Pareto là artifact qua API-RES-07; không thêm endpoint | R-BE | P5-UQ-02, P4-API-02, P4-API-03 | [01 §8.2], [10] | TST-CON-04, TST-CON-01 | REQ-F-25, REQ-F-26, REQ-F-27 | M |
| P5-UI-01 | UI: dải bất định (fan chart), bảng độ nhạy, mặt Pareto, so sánh UE và SO; mọi màn hiện miền hợp lệ và version triple | R-FE | P5-API-01, P4-UI-02 | [01 §9.5] | TST-E2E-02, TST-E2E-08 | REQ-F-40, REQ-N-23 | M |
| P5-QA-01 | Kiểm thử P5: hội tụ ensemble theo N, Morris và Sobol trên hàm giải tích, Pareto đã biết, Braess và Pigou | R-QA | P5-UQ-03, P5-UQ-04, P5-UQ-05 | [09], [02 §17] | TST-CONV-04, TST-VAL-05, TST-UNIT-18, TST-MMS-06 | REQ-N-14 | M |
| P5-QA-02 | Mở rộng ensemble theo số worker và RAM; vượt ngân sách ⇒ dừng sạch với E-SIM-007 | R-QA | P5-UQ-02 | [01 §12.6] | TST-PERF-06, TST-PERF-03 | REQ-N-16, REQ-N-17 | S |

**Làn.** A: P5-UQ-01 → P5-UQ-02 → (P5-UQ-03, P5-UQ-04) · B: P5-UQ-05 · C: P5-API-01 → P5-UI-01 · D: P5-QA-01, P5-QA-02.

**Điểm mở (U).** Số thành viên ensemble mặc định và trần RAM (chốt ở P5-UQ-01) · NSGA-II với N_pop = 40, G = 25 và thời gian giải ≤ 1 bước đồng bộ (khởi điểm, đo ở P5-UQ-04) · tên artifact độ nhạy và Pareto (chốt ở [10]).

---

## 10. Pha P6 — Vi mô, dân số, metro, hiệu chuẩn (đóng bằng G2)

Mục tiêu: vi mô ở vùng tiêu điểm, dân số tổng hợp, metro, hiệu chuẩn bằng số liệu thật và kiểm định trên tập tách rời. Kết quả vi mô mang nhãn "ngoài miền hợp lệ" (E-SIM-012) cho tới khi qua kiểm định (ASM-13). Ra bằng: **G2**. Dữ liệu vận hành metro Hà Nội không có API công khai (EV-025): dùng số liệu minh họa gắn nhãn qua PIPE-07 cho tới khi có dữ liệu có giấy phép.

### 10.1 Bảng task P6

| Mã | Tiêu đề và đầu ra | Vai | Phụ thuộc | Đọc trước | Nghiệm thu | Liên kết | Cỡ |
|---|---|---|---|---|---|---|---|
| P6-DAT-01 | Thu thập số liệu hiệu chuẩn và kiểm định (đếm xe, tốc độ, điểm ngập, mực nước, lượng khách metro): nguồn có giấy phép; tách **tập hiệu chuẩn** và **tập kiểm**; chuẩn hóa thành `DAT-OBS-*` | R-DATA | P3-DAT-01, P1-ING-03 | [08], [02 §12.3] | tập kiểm không giao với tập hiệu chuẩn; mỗi nguồn có giấy phép và hash; TST-INT-05 | REQ-F-30, REQ-F-31 | L |
| P6-ING-01 | Connector nhập quan trắc giao thông, ngập, metro từ tệp có giấy phép (không giả định API công khai); kiểm giấy phép, SSRF không áp dụng vì không gọi mạng | R-BE | P1-ING-01, P6-DAT-01 | [01 §4.2], [01 §11.2] | TST-UNIT-13, TST-INT-05 | REQ-F-06, REQ-F-30 | M |
| P6-NET-01 | MOD-TRFM: IDM và MOBIL ở vùng tiêu điểm; ghép vĩ mô–vi mô; `DAT-TRF-06`; kết quả mang nhãn ngoài miền hợp lệ tới khi qua kiểm định | R-SIM | P4-QA-03, P2-NET-03 | [02 §3.7], [01 §3.5], ASM-13 | TST-UNIT-04, TST-INV-01…05 | REQ-F-10, ASM-13 | L |
| P6-NET-02 | MOD-POP: dân số tổng hợp bằng IPF, lịch hoạt động, belief state; `DAT-POP-01…05`; không dữ liệu cá nhân thật | R-SIM, R-DATA | P2-NET-02 | [02 §3.8], [08] | TST-UNIT-17 | REQ-F-29, NB-03 | L |
| P6-NET-03 | MOD-MTR: headway, dwell, hàng đợi sân ga, gián đoạn; `DAT-MTR-01…06`; EVT-MTR-01, EVT-MTR-02; INV-11 | R-SIM | P6-NET-02, P2-SIM-03 | [02 §6.2], [10] | TST-UNIT-17, TST-INV-11, TST-MMS-07 | REQ-F-29 | L |
| P6-UQ-01 | Hiệu chuẩn tham số bằng MOD-OPT (SPSA hoặc Nelder–Mead) trên tập hiệu chuẩn; cập nhật `DAT-PRM-01…15` thành bộ có phiên bản; báo cáo hiệu chuẩn có băm dữ liệu | R-SIM | P5-UQ-04, P6-DAT-01 | [02 §11.2], [02 §12.3], [08] | TST-VAL-01 | REQ-F-30, REQ-N-14 | L |
| P6-SIM-01 | MOD-VAL đối chiếu giao thông với quan trắc: GEH, RMSE, wMAPE; `DAT-VAL-03`; báo cáo trên **tập kiểm** | R-SIM | P6-UQ-01, P6-NET-01 | [02 §12.3], [08] | TST-VAL-02 | REQ-F-31 | L |
| P6-SIM-02 | MOD-VAL đối chiếu ngập với điểm ngập và cảm biến: NSE, PBIAS, RSR, POD, FAR, CSI; hoàn tất đối chiếu sơ bộ ở P3-QA-01 | R-SIM | P6-UQ-01, P3-QA-01 | [02 §12.3], [09] | TST-VAL-03 | REQ-F-31 | M |
| P6-API-01 | API-CAL-01 (planner tạo hiệu chuẩn) và API-CAL-02 (analyst đọc GEH, RMSE, MAPE) | R-BE | P6-UQ-01, P4-API-02 | [01 §8.2] | TST-CON-01, TST-SEC-01 | REQ-F-30 | M |
| P6-UI-01 | UI hiệu chuẩn và báo cáo kiểm định: miền hợp lệ, độ phủ, nhãn mức tin cậy; không có "100 %" | R-FE | P6-API-01, P6-SIM-01 | [01 §9.5] | TST-E2E-08 | REQ-F-31, REQ-N-23, NB-04 | M |
| P6-QA-01 | Kiểm chứng G2: GEH < 5 trên ≥ 85 % liên kết của tập hiệu chuẩn, điểm ngập, độ phủ UQ, tập kiểm tách rời | R-QA | P6-SIM-01, P6-SIM-02, P3-QA-01 | [09], [01 §2.2] | TST-VAL-01, TST-VAL-02, TST-VAL-03, TST-VAL-05 | REQ-F-30, REQ-F-31 | L |
| P6-QA-02 | Hội tụ và MMS sau P6 (gồm metro và vi mô): bộ đầy đủ | R-QA | P6-NET-01, P6-NET-03, P5-QA-01 | [09] | TST-CONV-01…04, TST-MMS-01…10 | REQ-N-14 | M |
| P6-QA-03 | Đóng G2: chạy bộ kiểm G2 (§3.2) và ghi `docs/gates/G2.md` với băm commit | R-QA | P6-QA-01, P6-QA-02, P6-UI-01 | [PLAN §3.2] | mọi điều kiện của G2 đạt; tệp cổng có băm commit | AP-04 | S |

**Làn.** A: P6-DAT-01 → P6-ING-01 và P6-UQ-01 → (P6-SIM-01, P6-SIM-02) · B: P6-NET-01 · C: P6-NET-02 → P6-NET-03 · D: P6-API-01 → P6-UI-01 · E: P6-QA-01, P6-QA-02 → P6-QA-03.

**Điểm mở (U).** Số liệu đếm xe, tốc độ, ngập và lượng khách metro có giấy phép (P6-DAT-01) · bước Δt vi mô (khởi điểm, chưa hiệu chuẩn) · tham số IDM và MOBIL cho đô thị Hà Nội · ngưỡng đối chiếu ngập ở [09].

## 11. Pha P7 — Cortex và LLM (đóng bằng G3)

Mục tiêu: bộ điều khiển cổng-đồ-thị chỉ hoạt động trong tập hành động an toàn, có shield bảy kiểm, thang fallback tất định và nhật ký quyết định; LLM chỉ ở ngoài vòng điều khiển. Vào khi G2 (AP-04). Ra bằng: **G3**.

Tiến hóa theo giai đoạn (ADR-021): **A** contextual bandit làm baseline bắt buộc → **B** bắt chước hành động tối ưu bằng cổng GBDT hoặc MLP, kèm giả thuyết nghiên cứu ADR-022 → **C** RL có ràng buộc. Giai đoạn C **không có task trong v1.0**: chỉ mở bằng thay đổi theo [12] sau khi A và B qua TST-AI-03. Mặc định tự chủ tới hết G3 là `suggest`.

Hai quy tắc giao diện của pha. (1) Doc 01 §8.2 không có endpoint "duyệt đề xuất": ở chế độ `suggest`, chấp nhận một đề xuất = tạo nhánh what-if bằng API-RUN-05 với can thiệp tương ứng; chế độ `auto-with-shield` áp dụng sau shield. Nếu sản phẩm cần duyệt ngay trong run, đó là thay đổi theo [12]. (2) API-CRT-01…03 là nội bộ (vai `service`); client trình duyệt không gọi trực tiếp.

### 11.1 Bảng task P7

| Mã | Tiêu đề và đầu ra | Vai | Phụ thuộc | Đọc trước | Nghiệm thu | Liên kết | Cỡ |
|---|---|---|---|---|---|---|---|
| P7-AI-01 | Đo độ trễ đề xuất Cortex (BM-SIM-02) theo kích thước đồ thị và mask; chốt timeout (thiết kế 2 s) và số ứng viên thử n_try (khởi điểm 3); ghi EV | R-AI | P7-AI-04 | [01 §10.3], [02 §14.5], [01 §12.8] | BM-SIM-02 có số đo; mục EV ghi timeout được chọn | REQ-N-21 | S |
| P7-AI-02 | Thử nghiệm mô hình LLM cục bộ khả dụng (ASM-22) trên bộ ca `parse-scenario`: độ chính xác cấu trúc, độ trễ, RAM; ghi EV | R-AI | P6-QA-03 | [01 §10.4], [01 §11.2] | mục EV có số đo trên bộ ca; không mô hình nào đạt thì cờ `llm.parse.enabled` giữ `false` | REQ-F-32, ASM-22 | M |
| P7-AI-03 | Khung `svc-cortex` (Python 3.14): JWT dịch vụ `aud=svc-cortex`, API-CRT-01…03 bản stub theo hợp đồng, EVT-CRT-01…03, bộ sưu tập `cortex_decisions` trong `hcos_ts` (user `cortex` chỉ ghi vào đó) | R-AI | P6-QA-03, P4-ARC-01, P4-DB-01 | [01 §10.1], [01 §6.4], [10] | TST-CON-01, TST-CON-02, TST-INT-02 | REQ-F-33, AP-11 | M |
| P7-AI-04 | Giai đoạn A: contextual bandit (LinUCB hoặc Thompson) trên tập hành động an toàn có mask; chính sách cơ sở tất định π0 cho từng đòn bẩy; kết quả là baseline bắt buộc | R-AI | P7-AI-03, P4-SCN-03 | [02 §14.1], [02 §14.3], ADR-021 | TST-UNIT-15 (mask và biên); hối tiếc mô phỏng trong khoảng đã tính ở [02 §14.3] | REQ-F-33, ADR-021 | L |
| P7-AI-05 | Dữ liệu cho giai đoạn B: nhật ký `cortex_decisions` và nhãn tối ưu offline từ MOD-OPT (ε-constraint, NSGA-II) trên cùng trạng thái; lô có SHA-256 và version triple; tập giữ lại với tham số và cấu trúc nhiễu động | R-AI, R-DATA | P7-AI-04, P5-UQ-04, P4-SIM-02 | [02 §14.4], [02 §14.7], [08] | manifest lô có SHA-256 và version triple; tập giữ lại tách rời tập huấn luyện; TST-DET-02 | REQ-F-33 | M |
| P7-AI-06 | Giai đoạn B: bắt chước hành động tối ưu bằng cổng GBDT hoặc MLP; **giả thuyết** (ADR-022): bộ mã hóa đồ thị dị thể R-GCN và ô thần kinh điều biến có cổng; mô hình lưu `models/*.json` kèm SHA-256 và phiên bản; chỉ giữ nếu qua quy tắc năm điều kiện ở [02 §14.7], nếu không thì gỡ và giữ giai đoạn A | R-AI | P7-AI-05 | [02 §14.2], [02 §14.6], [02 §14.7], ADR-021, ADR-022 | TST-AI-03 (ablation kèm khoảng tin cậy; thua baseline ⇒ gỡ ADR-022 và ghi EV), TST-AI-09 (bộ mã hóa; N/A có EV nếu bị gỡ) | REQ-F-33, ADR-022 | L |
| P7-AI-07 | Shield bảy kiểm χ1…χ7 tại MOD-INT, mở rộng năm kiểm của P4-SCN-03: thêm χ5 sàn dịch vụ ở hồ sơ Tier-1 (tiếp cận cơ sở thiết yếu, dry-run ≤ 1 bước) và χ7 (cooldown, đồng thời tối đa, đảo chiều quá nhanh); mask đòn bẩy của gói ngành vắng; thang fallback F1…F4; khoảng tự chủ `off`, `suggest`, `auto-with-shield` do ROLE-PLANNER đặt (cờ `cortex.autonomy`) | R-SIM, R-AI | P7-AI-04, P7-SIM-01, P4-SCN-03 | [02 §14.5], [01 §10.2], ADR-021, ADR-049 | TST-UNIT-15, TST-AI-01 (100 % ca đỏ bị chặn, 0 ca xanh bị chặn nhầm), TST-AI-02, TST-AI-08 (hồ sơ Tier-1), TST-INT-11 (ca Cortex timeout) | REQ-F-33, REQ-N-21 | L |
| P7-AI-08 | Vòng quyết định và tái lập: gọi API-CRT-01 sau commit ở vị trí 18 của mỗi bước đồng bộ; id quyết định nằm trong manifest; replay dùng quyết định đã ghi, không gọi lại Cortex (ADR-040) | R-SIM, R-AI | P7-AI-07, P4-SIM-01 | [01 §10.3], [01 §3.3], [01 §11.7] | TST-DET-01 (hàng Cortex và LLM), TST-DET-03, TST-AI-02 | REQ-F-33, REQ-N-01 | L |
| P7-AI-09 | Adapter LLM `parse-scenario` (API-CRT-02): đầu ra là dữ liệu không tin cậy qua cùng validator như người dùng nhập; bắt buộc người xác nhận trước validate hoặc publish; giới hạn độ dài và ký tự đầu vào; lọc PII; không tool có tác dụng phụ; phát hiện prompt injection trong văn bản kịch bản | R-AI | P7-AI-02, P7-AI-03, P4-SCN-01 | [01 §10.4], [01 §11.1], ASM-22 | TST-AI-04, TST-AI-05 | REQ-F-32, NB-06 | L |
| P7-AI-10 | Giải thích: mỗi đề xuất có lý do và tham chiếu bằng chứng; văn bản do LLM sinh gắn nhãn AI-generated (EV-023, ADR-029); kênh chuyển giải thích tới UI chốt ở [10] | R-AI | P7-AI-09, P7-AI-04 | [01 §9.5], [02 §14.12] | TST-AI-07 (mọi `evidence_ref` phân giải được) | REQ-F-34 | M |
| P7-AI-11 | Council dev/ops-time `tools/council`: C-PROP, C-PHYS, C-ADV, C-AUD, C-VER; chỉ C-VER chạy TST, INV và lint tất định và có quyền veto; các vai khác chỉ gắn cờ | R-AI | GRAPH-01, CTX-01, VAL-01 | [01 §10.5], [AGENTS_RULES] | TST-AI-06 (đỏ ⇒ không merge; ý kiến của vai khác không veto được) | REQ-F-34, AP-12 | M |
| P7-SIM-01 | MOD-VAL: điểm tin cậy theo mắt xích yếu nhất, OOD (Mahalanobis), NIS, phát hiện đổi chế độ (CUSUM), độ phủ conformal và ACI; EVT-VAL-02, E-VAL-006; `DAT-VAL-02` | R-SIM | P6-SIM-01 | [02 §14.8], [02 §14.9], [08] | TST-VAL-07 | REQ-F-36 | L |
| P7-API-01 | API-SCN-08 (parse-text) trong `svc-api` gọi API-CRT-02; cờ `llm.parse.enabled` mặc định `false` ⇒ E-API-010; LLM không khả dụng ⇒ 503 và soạn thủ công vẫn dùng được | R-BE | P7-AI-09, P7-AI-03 | [01 §8.2], [01 §11.3], [01 §11.5] | TST-CON-01, TST-SEC-01, TST-AI-04, TST-INT-11 (ca LLM không khả dụng) | REQ-F-32 | M |
| P7-SEC-01 | Chính sách egress LLM: mô hình cục bộ ưu tiên; không gửi dữ liệu cá nhân tới nhà cung cấp LLM hoặc đám mây ngoài nước; bộ lọc PII; danh sách nhà cung cấp được phép; nhật ký kiểm toán yêu cầu; R-REV duyệt | R-REV | P7-AI-09 | [01 §11.2], [AGENTS_RULES], ASM-22, EV-022 | TST-AI-04 (ca lọc PII), TST-AI-05; nhật ký egress không chứa PII trong bộ ca đối kháng | REQ-N-06, NB-03 | M |
| P7-UI-01 | UI: điều khiển khoảng tự chủ (planner), danh sách đề xuất Cortex (lý do, bằng chứng, điểm tin cậy) từ sự kiện WS, chấp nhận đề xuất = tạo nhánh bằng API-RUN-05, nhãn AI-generated | R-FE | P7-API-01, P7-AI-07, P7-AI-10 | [01 §9.5], [01 §10.2], [01 §8.3] | TST-E2E-08, TST-E2E-02 | REQ-F-33, REQ-F-34, REQ-N-23 | L |
| P7-QA-01 | Kiểm thử AI trọn bộ: shield đối kháng, fallback, ablation so với baseline, prompt injection, tất định khi Cortex bật, giải thích, độ phủ conformal | R-QA | P7-AI-06, P7-AI-08, P7-AI-10, P7-AI-11, P7-SIM-01 | [09], [02 §14.12] | TST-AI-01…09, TST-UNIT-15, TST-VAL-07 | REQ-N-21 | L |
| P7-QA-02 | Đóng G3: chạy bộ kiểm G3 (§3.2) và ghi `docs/gates/G3.md` với băm commit | R-QA | P7-QA-01, P7-UI-01, P7-SEC-01, P7-API-01, P7-AI-01 | [PLAN §3.2] | mọi điều kiện của G3 đạt; mặc định tự chủ = `suggest` | AP-04 | S |

**Làn.** A (Cortex): P7-AI-03 → P7-AI-04 → P7-AI-07 → P7-AI-08, và P7-AI-01 · B (huấn luyện): P7-AI-05 → P7-AI-06 · C (LLM): P7-AI-02 → P7-AI-09 → P7-AI-10 · D (tin cậy): P7-SIM-01 · E (agent dev-time): P7-AI-11 · F (backend, UI, bảo mật): P7-API-01 → P7-UI-01, P7-SEC-01 · G: P7-QA-01 → P7-QA-02.

**Điểm mở (U).** Timeout 2 s và n_try = 3 (P7-AI-01) · mô hình LLM cục bộ (P7-AI-02) · các ngưỡng ρ_veto, θ_low, θ_crit, θ_up và cửa sổ W_v, W_up ở [02 §14.5] và [02 §14.9] (khởi điểm, hiệu chuẩn ở P7-SIM-01) · ADR-022 là giả thuyết nghiên cứu, không phải yêu cầu nghiệm thu.

---

## 12. Pha P8 và P9 — Hiển thị 3D; citizen report và pháp lý (đóng bằng G4)

### 12.1 Pha P8 (3D; song song với P5…P7 sau G1)

| Mã | Tiêu đề và đầu ra | Vai | Phụ thuộc | Đọc trước | Nghiệm thu | Liên kết | Cỡ |
|---|---|---|---|---|---|---|---|
| P8-UI-01 | Thử nghiệm chọn engine 3D thành ADR: ứng viên lớp 3D của deck.gl hoặc MapLibre, Three.js, CesiumJS; tiêu chí 30 000 cạnh ≥ 30 khung/giây, địa hình DEM, giấy phép, kích thước bundle, tương thích Next client-only | R-FE | P4-QA-03 | [01 §9.4] | mục EV có số đo từng ứng viên; ADR chốt ở [14] | REQ-F-41 | S |
| P8-UI-02 | MOD-UI3D: địa hình từ DEM và mạng cạnh; dữ liệu qua API-CAT-01 và API-RES-03 | R-FE | P8-UI-01, P4-API-03 | [01 §9.4] | TST-E2E-09 (DEM và 30 000 cạnh ≥ 30 khung/giây, **U**) | REQ-F-41 | L |
| P8-UI-03 | Lớp trực tiếp trên 3D (tắc nghẽn, độ sâu ngập) qua WS; chỉ vẽ trong vùng tiêu điểm khi có tác tử vi mô | R-FE | P8-UI-02, P4-API-04 | [01 §9.4], [01 §8.3] | TST-E2E-09 | REQ-F-41 | M |
| P8-QA-01 | Kiểm thử hiệu năng khung hình và tương thích trình duyệt trên máy tham chiếu | R-QA | P8-UI-03 | [09], [13] | TST-E2E-09 | REQ-F-41 | S |

**Làn.** P8-UI-01 → P8-UI-02 → P8-UI-03 → P8-QA-01.

**Điểm mở (U).** Engine 3D (chốt bằng ADR ở P8-UI-01) · ngưỡng 30 khung/giây trên máy tham chiếu.

### 12.2 Pha P9 (citizen report, pháp lý, vận hành; đóng bằng G4)

Vào khi G3 (AP-04). Không mở cho người dùng thật trước khi G4 PASS.

| Mã | Tiêu đề và đầu ra | Vai | Phụ thuộc | Đọc trước | Nghiệm thu | Liên kết | Cỡ |
|---|---|---|---|---|---|---|---|
| P9-SEC-01 | Ý kiến pháp lý có thẩm quyền (ASM-21); đối chiếu văn bản gốc của EV-022 (Luật BVDLCN 91/2025/QH15, Nghị định 356/2025/NĐ-CP) và EV-023 (Luật Trí tuệ nhân tạo 134/2025/QH15); lập DPIA (nộp trong 60 ngày kể từ khi bắt đầu xử lý, thông báo vi phạm trong 72 giờ với dữ liệu vị trí); phân loại mức rủi ro AI do pháp chế xác định; chốt ô lưới thô và TTL; R-HUM duyệt | R-REV | P7-QA-02 | [01 §11.2], ASM-21, EV-022, EV-023 | văn bản ý kiến pháp lý và hồ sơ DPIA được R-HUM duyệt; ô lưới thô và TTL đã chốt trong cấu hình | REQ-N-07, NB-03, ASM-21 | M |
| P9-ING-01 | API-ING-04 citizen report tối thiểu dữ liệu: vị trí làm tròn về ô lưới thô (khởi điểm 100 m, **U**), ghi nhận đồng ý, TTL lưu trữ (khởi điểm 90 ngày, **U**), quyền xóa; lưu vào `citizen_reports` và `DAT-OBS-07` | R-BE | P9-SEC-01, P1-ING-01 | [01 §11.2], ADR-029 | TST-E2E-06, TST-SEC-04 (không tiêm toán tử qua trường báo cáo) | REQ-F-42, ADR-029 | M |
| P9-UI-01 | UI citizen report: luồng đồng ý, chọn vị trí thô, hiện chính sách lưu giữ và quyền xóa | R-FE | P9-ING-01 | [01 §9.4] | TST-E2E-06, TST-E2E-07 | REQ-F-42, REQ-N-18 | M |
| P9-DAT-01 | Kế hoạch kiểm định với dữ liệu thật cho Living Lab: chỉ số, tập dữ liệu, ngưỡng; R-HUM duyệt | R-DATA | P6-QA-03 | [09], [08] | bảng chỉ số, tập dữ liệu và ngưỡng được R-HUM duyệt | REQ-F-31 | S |
| P9-DEV-01 | Vận hành Living Lab: sao lưu, thử khôi phục, cảnh báo (ALR-*), sổ vận hành | R-DEV | P4-OBS-01 | [13], [01 §11.3] | TST-INT-11; một lần khôi phục thử từ bản sao lưu về hệ trống có băm khớp | REQ-N-05 | M |
| P9-QA-01 | Kiểm thử bảo mật và riêng tư đầy đủ (ASVS L2) trước khi mở cho người dùng thật | R-REV, R-QA | P9-ING-01, P1-SEC-01 | [01 §11], [09] | TST-SEC-01…09, TST-E2E-06 | REQ-N-06, REQ-N-07 | L |
| P9-QA-02 | Đóng G4: chạy bộ kiểm G4 (§3.2) và ghi `docs/gates/G4.md` với băm commit | R-QA | P9-QA-01, P9-SEC-01, P9-DEV-01, P9-DAT-01, P9-UI-01 | [PLAN §3.2] | mọi điều kiện của G4 đạt; R-HUM ký | AP-04 | S |

**Làn.** A: P9-SEC-01 → P9-ING-01 → P9-UI-01 · B: P9-DAT-01 · C: P9-DEV-01 · D: P9-QA-01 → P9-QA-02.

**Điểm mở (U).** Ô lưới thô 100 m và TTL 90 ngày (chốt ở P9-SEC-01) · số hiệu nghị định hướng dẫn Luật Trí tuệ nhân tạo (EV-023, **U**) · văn bản gốc của EV-022 hiện mới đọc qua kết quả tìm kiếm (**W**).

---

## 13. Pha P10 — Tier-2 tùy chọn (điện, không khí, đồng hóa, diffusive wave, MPC)

Vào khi G2 (AP-04); chạy song song với P7. Ra bằng: TST-VAL-08 xanh. Dữ liệu hạ tầng trọng yếu chỉ dùng dữ liệu tổng hợp hoặc nguồn mở (ADR-050). Mọi module Tier-2 nằm sau cờ `tier2.*` mặc định `false`.

### 13.1 Bảng task P10

| Mã | Tiêu đề và đầu ra | Vai | Phụ thuộc | Đọc trước | Nghiệm thu | Liên kết | Cỡ |
|---|---|---|---|---|---|---|---|
| P10-AIR-01 | Đối chiếu bảng AQI Việt Nam với quyết định đã ký (EV-026), chỉ khi vào Tier-2; ghi EV có trích dẫn văn bản gốc | R-DATA | P6-QA-03 | [02 §10.1], [02 §10.6], EV-026 | mục EV có trích dẫn văn bản gốc | REQ-F-44 | S |
| P10-DAT-01 | Dữ liệu điện và không khí chỉ dùng tổng hợp hoặc nguồn mở: `DAT-PWR-01…04`, `DAT-AIR-01…03`; ghi nguồn, giấy phép, hash | R-DATA | P6-QA-03 | [08], ADR-050 | TST-INT-05; không giá trị nào thiếu nguồn | REQ-F-44, ADR-050 | M |
| P10-PWR-01 | MOD-PWR: dòng công suất DC, PTDF và LODF, an ninh N−1 | R-SIM | P10-DAT-01, P2-SIM-03 | [02 §9.2], [02 §9.3] | TST-VAL-08 (ca IEEE N−1; nguồn ca ghi ở EV) | REQ-F-44 | L |
| P10-PWR-02 | Cascade Motter–Lai và ánh xạ tác động điện lên tín hiệu và metro qua MOD-IMP | R-SIM | P10-PWR-01, P3-WX-03 | [02 §8.4], [02 §8.5] | TST-INT-07, TST-VAL-08 | REQ-F-44 | M |
| P10-AIR-02 | MOD-AIR: plume Gauss, khuếch tán Briggs, AQI Việt Nam | R-SIM | P10-AIR-01, P10-DAT-01 | [02 §10.3], [02 §10.5], [02 §10.6] | TST-VAL-08 (nghiệm giải tích plume) | REQ-F-44 | M |
| P10-WX-01 | MOD-HYD diffusive wave 2D (T2), bước thích nghi; `DAT-HYD-06` | R-SIM | P3-WX-04 | [02 §7.5] | TST-VAL-08 (nghiệm giải tích dam-break) | REQ-F-44 | L |
| P10-UQ-01 | MOD-DA: EnKF và PF đồng hóa quan trắc | R-SIM | P6-SIM-01 | [02 §12.6] | TST-VAL-08 (thử nghiệm sinh đôi: khôi phục trạng thái đã biết) | REQ-F-44 | L |
| P10-UQ-02 | MPC và LP bơm trong MOD-OPT; NSGA-II N_pop = 40, G = 25 và thời gian giải ≤ 1 bước đồng bộ là **U** | R-SIM | P5-UQ-04, P10-UQ-01 | [02 §11.3], [02 §11.4] | TST-UNIT-18, TST-DET-02, TST-VAL-08 (MPC so với điều khiển vòng hở) | REQ-F-44 | L |
| P10-UI-01 | Lớp điện và không khí trên bản đồ 2D | R-FE | P10-PWR-02, P10-AIR-02 | [01 §9.4] | TST-E2E-03 | REQ-F-38, REQ-F-44 | S |
| P10-QA-01 | Bộ kiểm Tier-2: IEEE N−1, dam-break, plume Gauss, sinh đôi EnKF, MPC so với vòng hở | R-QA | P10-PWR-01, P10-AIR-02, P10-WX-01, P10-UQ-01, P10-UQ-02 | [09], [02 §17] | TST-VAL-08 | REQ-F-44 | M |

**Làn.** A: P10-DAT-01 → P10-PWR-01 → P10-PWR-02 · B: P10-AIR-01 → P10-AIR-02 · C: P10-WX-01 · D: P10-UQ-01 → P10-UQ-02 · E: P10-UI-01, P10-QA-01.

**Điểm mở (U).** Nguồn ca IEEE và ngưỡng sai số cho TST-VAL-08 (chốt khi vào P10 ở [09]) · bảng AQI Việt Nam theo quyết định đã ký (EV-026) · tham số NSGA-II và thời gian giải MPC.

## 14. Pha P11 — Gói ngành lõi: khung, hiểm họa, tổn thương, nước, điện mở rộng, viễn thông

Vào khi G2 PASS (AP-04), P10 đã xong cho PWR-X (P10-PWR-01, P10-PWR-02) và [20] đã được duyệt (P11-DOC-01). Đây là pha T2-SP: **không** đổi hợp đồng của lõi T1 (§3.4 quy tắc 3); với mọi gói tắt, hành vi lõi phải bit-đúng với golden của G1 (P11-QA-03). Thứ tự: khung (SPF) → hiểm họa (HAZ) → tổn thương (VUL) → nước, điện mở rộng, viễn thông song song. Ra bằng: TST-SPF-*, TST-HAZ-*, TST-VUL-*, TST-WTR-*, TST-TEL-* xanh; TST-INV-15, TST-INV-18, TST-INV-20 xanh; TST-INV-16 xanh cho bể chứa (hàng hóa ở P12).

### 14.1 Bảng task P11

| Mã | Tiêu đề và đầu ra | Vai | Phụ thuộc | Đọc trước | Nghiệm thu | Liên kết | Cỡ |
|---|---|---|---|---|---|---|---|
| P11-DOC-01 | Rà soát và duyệt [20] trước khi xây: đủ 14 mục SPT cho từng gói (§1.10), mọi giá trị chưa xác minh có nhãn U, bảng hợp lệ liên ngành [20 §11] đầy đủ, ID của gói đã đăng ký ở tài liệu chủ | R-REV | P6-QA-03 | [20 §1.10], [20 §11], [PLAN §1.2] | TST-DOC-01 và TST-DOC-02 xanh trên [20]; biên bản rà soát được R-HUM ký, không còn mục SPT trống | REQ-F-45, AP-04 | S |
| P11-ARC-01 | Hợp đồng gói ngành, chỉ thêm: lược đồ manifest (§1.11) và `DAT-SPF-01…04` trong `packages/contracts`; API-SPK-01…03 và API-HAZ-01…03 vào OpenAPI; EVT-SPF-01…02 và EVT-HAZ-01…02 vào JSON Schema; mục `ownership.json` cho trạng thái gói; phiên bản hợp đồng CV-2 | R-ARCH | P6-QA-03, P11-DOC-01 | [20 §1.11], [20 §2.13], [01 §8], [10] | TST-CON-04 (tương thích v1: không trường nào đổi nghĩa), TST-CON-01 | REQ-F-45, REQ-F-46 | M |
| P11-SPF-01 | Nạp và kiểm manifest gói: bộ nạp theo lược đồ §1.11, bật hoặc tắt gói bằng cờ, kiểm gói lạ, vòng thiết yếu không có nguồn khởi động, cạnh tới nút dịch vụ không tồn tại; không khởi động khi lỗi; mã E-SPF-001, E-SPF-003, E-SPF-006 | R-SIM | P11-ARC-01, P2-SIM-01, P1-SIM-02 | [20 §1.11], [20 §1.9] | manifest hợp lệ của 10 gói nạp thành công; ba manifest sai (gói lạ, vòng thiết yếu không nguồn khởi động, cạnh tới nút lạ) trả E-SPF-001, E-SPF-001, E-SPF-003 như TST-SPF-01; gói bắt buộc bị tắt hoặc phiên bản lệch trả E-SPF-006 | REQ-F-45 | L |
| P11-SPF-02 | Đồ thị phụ thuộc có kiểu và kiểm INV-20: nạp 𝒢_def (22 module, 71 cạnh gồm E0 55 và E1 16), quy tắc kết hợp §1.3, nhãn trễ suy ra, kiểm Kahn và Tarjan khi nạp, kiểm nhãn trễ ở mỗi lần đọc chéo module lúc chạy; lỗi trả E-SIM-010 kèm SCC hoặc cạnh ngược; E-SPF-002 | R-SIM | P11-SPF-01, P2-SIM-03, P2-SIM-06 | [20 §1.3], [20 §1.6], [02 §13.8] | TST-SPF-02 (71 cạnh; 16 cạnh trễ; đồ thị cạnh không trễ là DAG; chuỗi dài nhất 14; lõi phản hồi 18 module; 5 vectơ âm trả E-SIM-010 kèm SCC hoặc cạnh ngược), TST-INV-20 | REQ-F-45 | L |
| P11-SPF-03 | Phụ thuộc có đệm (bể chứa, ắc quy, nhiên liệu): thời gian cầm cự T_aut và năng lượng cấp theo nghiệm đóng không phụ thuộc bước Δt (§1.4), thời điểm cạn đệm chính xác, phát EVT-SPF-02 (BUFFER_DEPLETED và BUFFER_RESTORED); E-SPF-004 | R-SIM | P11-SPF-02 | [20 §1.4], [02 §13.8] | TST-SPF-03 (B = 3.6 kWh, r = 1.2 kW cho T_aut = 3.0 h; cấp 3.6, 3.55 và 8.4 kWh khớp với mọi Δ trong {60, 300, 900, 3600} s sai số ≤ 10⁻¹²; 200 000 ca ngẫu nhiên giữ bảo toàn và đơn điệu) | REQ-F-45 | M |
| P11-SPF-04 | Mức dịch vụ φ và tổng hợp: φ theo nút với mẫu số và đơn vị, chỉ số Φ có trọng số, φ nhỏ nhất, S_0.95, J; mô hình rút gọn RSM với cascade mềm so với nhị phân (§1.5); phát EVT-SPF-01 (SERVICE_LEVEL_CHANGED) khi vượt dải, vượt sàn hoặc đổi bậc suy giảm; E-SPF-005 | R-SIM | P11-SPF-03 | [20 §1.2], [20 §1.5], [20 §1.11] | TST-SPF-04 (D = (5, 3, 2), φ = (0.9, 0.5, 0) cho Φ = 0.6000, φ nhỏ nhất = 0, S_0.95 = 0, J = 0.6164 sai số 5 × 10⁻⁵; ví dụ bệnh viện φ_H = 0.7); TST-SPF-01 trọn bộ: sáu manifest sai trả E-SPF-001, 001, 003, 002, 004, 005 | REQ-F-45, REQ-F-59 | M |
| P11-SPF-05 | Số ngẫu nhiên có khóa: SeedSequence và Philox, khóa gồm seed, lớp, loại đối tượng, chỉ số và j; băm SHA-256 lấy 4 byte; chỉ dùng nghịch đảo hàm phân phối; kết quả độc lập thứ tự rút; mở rộng TST-DET-02 cho ngẫu nhiên của gói | R-SIM | P11-SPF-01, P2-SIM-03 | [20 §1.7], [01 §11.7] | TST-SPF-05 (khóa (20261026, VUL, asset, 17, j): j = 0, 2, 4 trùng giữa hai run; năm giá trị khớp vectơ vàng; luồng tuần tự không khớp), TST-DET-02 | REQ-F-45, ADR-042 | M |
| P11-SPF-06 | Module chậm đọc module nhanh (thống kê cửa sổ), phụ thuộc tương hỗ và khởi động đen, thang suy giảm L0…L3: cửa sổ trung bình và nhỏ nhất, máy phát có thời gian khởi động, bảy tình huống §1.9, hành vi ở từng bậc | R-SIM | P11-SPF-04, P11-SPF-05 | [20 §1.8], [20 §1.9], [20 §1.12] | TST-SPF-06 (chuỗi 15 bước: mẫu cuối 1.0000, trung bình 0.5333, nhỏ nhất 0, τ_out = 420 s; máy phát khởi động 600 s không khởi động); quỹ đạo bảy tình huống §1.9 khớp như TST-SPF-01 | REQ-F-45 | L |
| P11-HAZ-01 | Dữ liệu và tham số hiểm họa: 70 dòng `DAT-PRM-18` (59 U, 6 T, 3 W, 2 hỗn hợp) và `DAT-HAZ-01…06`; tìm nguồn có giấy phép cho IDF Hà Nội, mực nước sông Hồng và mốc báo động BĐ1…BĐ3, thống kê bão, nguy cơ địa chấn, nắng nóng; mỗi dòng U có thử xác minh hoặc EV nêu lý do chưa xác minh được | R-DATA | P11-ARC-01, P3-DAT-01 | [20 §2.12], [08] | TST-INT-05 (nguồn, giấy phép, băm đủ); không dòng `DAT-PRM-18` thiếu nhãn C, W, T hoặc U; mỗi dòng U có tham chiếu EV | REQ-F-46 | L |
| P11-HAZ-02 | Khung MOD-HAZ (slot 3.5, nhịp 60 s): lịch sự kiện hiểm họa và bảng chốt có băm SHA-256, đồng hồ và pha (STARTED, PEAK, ENDED), mức cảnh báo, cờ stress bắt buộc cho sự kiện STRESS; khóa ngẫu nhiên theo 29 lớp; phát EVT-HAZ-01 và EVT-HAZ-02 | R-SIM | P11-SPF-05, P11-SPF-01, P3-WX-01 | [20 §2.2], [20 §2.3], [20 §2.13] | 29 băm 4 byte của lớp phân biệt đôi một và đọc lại cùng giá trị (phần khóa của TST-HAZ-06); lịch sai trả E-HAZ-002; khóa sai trả E-HAZ-004; TST-DET-02 | REQ-F-46, ADR-047 | L |
| P11-HAZ-03 | Mưa cực đoan và lũ sông Hồng: GEV với L-moment, hồ sơ mưa nhiều mức lặp, dịch khí hậu; hình dạng đỉnh lũ với nghiệm đóng Lambert, giờ vượt báo động, Gumbel; mưa sinh ra đi vào MOD-WX qua cùng giao diện của mưa thiết kế | R-SIM | P11-HAZ-02, P3-WX-01 | [20 §2.4], [20 §2.5], [02 §7] | TST-HAZ-01 (F(x_T) = 1 − 1/T với T trong {2, 5, 10, 25, 50, 100, 200, 500}; x_T ±0.05 mm; độ rộng tương đối ở n = 60 trong [0.55, 0.67]); TST-HAZ-02 (s(t_p) = 1 tới 10⁻¹⁵; Lambert so với chia đôi ≤ 10⁻⁹ giờ; chu kỳ lặp BĐ1, BĐ2, BĐ3 là 1.55, 5.64, 27.62 năm) | REQ-F-46 | L |
| P11-HAZ-04 | Bão và nắng nóng: trường gió Holland, suy yếu trên đất liền, đối tượng bão và quỹ đạo; nhiệt độ cầu ướt theo Stull, chỉ số nóng, chuỗi ngày nắng nóng, nhu cầu điện và nước tăng theo nhiệt | R-SIM | P11-HAZ-02 | [20 §2.6], [20 §2.7] | TST-HAZ-03 (đỉnh thực 43.99 m/s tại 38.5 km; V ±0.01 m/s; V → 0 ở xa); TST-HAZ-04 (lưới Stull so với tâm lý ẩm: sai lệch nhỏ nhất ≥ −0.40 K, lớn nhất ≤ +0.80 K, rms ≤ 0.30 K; chuỗi ngày (5, 5, 6)) | REQ-F-46 | L |
| P11-HAZ-05 | Động đất, cháy đô thị, rò rỉ hóa chất, sự cố kỹ thuật và hiểm họa phức hợp: cường độ PGA theo Gutenberg–Richter, cháy t² có lan, rò rỉ nối MOD-AIR, nguyên nhân chung hệ số β, copula Gumbel cho cặp mưa–lũ, dịch khí hậu | R-SIM | P11-HAZ-03, P11-HAZ-04, P10-AIR-02 | [20 §2.8], [20 §2.9], [20 §2.10], [20 §2.11] | TST-HAZ-05 (KS ≤ 0.00304 ở N = 2 × 10⁵; Gutenberg–Richter KS ≤ 0.0030; β trong 1.07 × 10⁻⁴ quanh 2.8526 × 10⁻³ ở N = 4 × 10⁶; copula trong 1.09 × 10⁻⁴ quanh 0.005887 ở N = 8 × 10⁶) | REQ-F-46 | L |
| P11-HAZ-06 | Kiểm chứng bộ sinh hiểm họa trọn vẹn: vectơ vàng và bảng vàng §2.3…§2.11, thứ tự rút bất kỳ cho cùng kết quả, đổi tham số loại A không đổi sự kiện loại B, lớp đơn và lớp cặp copula không dùng chung một sự kiện, IM hữu hạn và không âm | R-QA | P11-HAZ-05 | [20 §2.15], [09] | TST-HAZ-06 (khớp chính xác), TST-DET-02; IM không hữu hạn trả E-HAZ-003 | REQ-F-46 | M |
| P11-VUL-01 | Dữ liệu tài sản và fragility: danh mục 14 lớp tài sản tổng hợp hoặc nguồn mở, `DAT-PRM-19` (27 dòng), `DAT-VUL-01…05`; không dùng bản đồ hạ tầng trọng yếu thật ngoài nguồn mở (ADR-050); tham số fragility có nguồn và nhãn | R-DATA | P11-ARC-01, P2-DAT-01 | [20 §3.1], [20 §3.4], [08] | TST-INT-05; mọi dòng `DAT-PRM-19` có nhãn C, W, T hoặc U kèm nguồn; không tài sản trọng yếu thật nằm ngoài nguồn mở | REQ-F-47, REQ-F-58 | M |
| P11-VUL-02 | MOD-VUL (slot 4.5, nhịp 60 s): fragility lognormal theo cường độ IM, độ bền ngẫu nhiên có khóa theo tài sản, hư hại đơn điệu (cummax), cờ hoạt động f_a là hàm chỉ của d_a, đê và hiểm họa kép | R-SIM | P11-HAZ-02, P11-SPF-05, P3-WX-02, P2-SIM-03 | [20 §3.2], [20 §3.3], [20 §3.4], [20 §3.5] | TST-VUL-01 (fragility và hư hại đơn điệu trên ca chuẩn), TST-INV-18 (0 ≤ φ ≤ 1; hư hại không giảm nếu không có sự kiện sửa chữa tường minh) | REQ-F-47 | L |
| P11-VUL-03 | Hàng đợi sửa chữa: WSPT trong các nhóm đội sửa (POOL_STEP quy tắc B), sự kiện sửa chữa tường minh có nhật ký, thời gian sửa theo mức hư hại; sửa chữa là ngoại lệ duy nhất của tính đơn điệu | R-SIM | P11-VUL-02 | [20 §3.6] | TST-VUL-02 (thứ tự WSPT và POOL_STEP khớp ca giải tay), TST-INV-18 | REQ-F-47 | M |
| P11-VUL-04 | Thiệt hại kỳ vọng hằng năm (EAL) theo tài sản và vùng; quy hoạch gia cố bằng bài toán knapsack gọi MOD-OPT; báo cáo kèm khoảng bất định | R-SIM | P11-VUL-03, P5-UQ-04, P11-HAZ-03 | [20 §3.7], [02 §11] | TST-VUL-03 (EAL khớp tích phân giải tích trên ca một tài sản; knapsack đạt tối ưu của vét cạn trên ca nhỏ), TST-DET-02 | REQ-F-47 | M |
| P11-VUL-05 | Ánh xạ hư hại sang mạng: tài sản hỏng đổi năng lực và tốc độ cạnh, cờ hoạt động và nút dịch vụ qua MOD-IMP; suy giảm L0…L3 khi thiếu dữ liệu tài sản; kết quả lỗ hổng gắn nhãn ROLE-PLANNER trở lên (ADR-050); EVT-VUL-01…02 | R-SIM | P11-VUL-03, P3-WX-03 | [20 §3.9], [20 §3.10], [20 §3.11] | TST-VUL-04 (ánh xạ tài sản sang cạnh và nút dịch vụ; suy giảm đúng bậc), TST-INT-07 | REQ-F-47, REQ-F-58 | M |
| P11-WTR-01 | Dữ liệu nước tổng hợp theo vùng đo DMA: nút, ống (chiều dài, đường kính, hệ số Hazen–Williams), bể, bơm, van, nhu cầu theo giờ; `DAT-WTR-01…06`; chỉ dữ liệu tổng hợp hoặc nguồn mở, không bản đồ mạng thật của đơn vị cấp nước (ADR-050) | R-DATA | P11-ARC-01, P2-DAT-01 | [20 §4], [08] | TST-INT-05; mọi dòng `DAT-WTR-01…06` có nhãn tổng hợp hoặc nguồn mở kèm giấy phép | REQ-F-48, REQ-F-58 | M |
| P11-WTR-02 | Bộ giải thủy lực GGA (gradient toàn cục) tương thích EPANET: tổn thất Hazen–Williams (hằng số 10.666829488930054) và Darcy–Weisbach với Swamee–Jain, nội suy Hermite bậc ba cho Re từ 2000 đến 4000; hội tụ Newton có kiểm | R-SIM | P11-WTR-01, P11-SPF-01, P2-SIM-03 | [20 §4], [02 §7] | TST-WTR-01 (nghiệm giải tích ống đơn, nối tiếp và song song; liên tục tại Re = 2000 và Re = 4000) | REQ-F-48 | L |
| P11-WTR-03 | Đối chiếu với EPANET qua WNTR 1.5.0 trên Net1 và Net3: WNTR chỉ là phụ thuộc kiểm thử, không vào ảnh chạy; dung sai ghi ở [20 §4] (U) và chốt bằng số đo | R-QA | P11-WTR-02 | [20 §4], [09] | TST-WTR-02 (cột áp và lưu lượng khớp EPANET trong dung sai đã ghi; `wntr==1.5.0` chỉ có ở lockfile kiểm thử, TST-DOC-04 xanh) | REQ-F-48 | M |
| P11-WTR-04 | Nhu cầu theo áp (PDD), mô phỏng kéo dài EPS với bể chứa, bơm và van, bước thích nghi theo sự kiện; liên tục thủy lực INV-15 (a) và (b), bảo toàn tồn kho bể INV-16 | R-SIM | P11-WTR-03 | [20 §4], [02 §13.8] | TST-WTR-03, TST-WTR-04, TST-INV-15, TST-INV-16 (phần bể chứa) | REQ-F-48 | L |
| P11-WTR-05 | Mức dịch vụ nước theo DMA: φ_wtr; cạnh vào từ điện (bơm, đệm bể) và từ đường (xe téc), cạnh ra tới y tế và kinh tế; hỏng ống từ MOD-VUL; thành phần nước của KPI-19 | R-SIM | P11-WTR-04, P11-SPF-04, P11-VUL-05 | [20 §4], [20 §1.6] | TST-WTR-05, TST-WTR-06, TST-GOLD-06 (golden thủy lực, INV-15) | REQ-F-48 | L |
| P11-PWR-01 | Lưu trữ và đệm điện (SoC, ắc quy, máy phát) cho phát tuyến và cơ sở trọng yếu; cắt tải luân phiên theo tầng ưu tiên (ADR-049) có sàn phụ tải trọng yếu; đảo điện và khởi động đen; mở rộng MOD-PWR của P10 không đổi hợp đồng | R-SIM | P10-PWR-02, P11-SPF-03, P11-SPF-06 | [20 §5], [02 §9] | TST-TEL-01, TST-TEL-02, TST-TEL-03 (các ca PWR-X, mục chung [20 §5]); TST-VAL-08 phần IEEE N−1 vẫn xanh | REQ-F-49 | L |
| P11-PWR-02 | Nối PWR-X vào đồ thị phụ thuộc: φ phát tuyến, nguồn dự phòng là đệm, cascade mềm RSM tới nước, viễn thông, tín hiệu, metro và y tế; KPI-17 khách-phút gián đoạn; `DAT-PWR-01…04` chỉ tổng hợp hoặc nguồn mở (ADR-050) | R-SIM | P11-PWR-01, P11-VUL-05 | [20 §5], [20 §1.5] | TST-SPF-02 trên đồ thị có PWR-X (INV-20 xanh); KPI-17 khớp ca giải tay trong [09] | REQ-F-49, REQ-F-59 | M |
| P11-TEL-01 | Dữ liệu viễn thông tổng hợp: ô phủ sóng, dung lượng, ắc quy trạm, đường truyền; `DAT-TEL-01…06`; không dùng vị trí trạm thật (ADR-050) | R-DATA | P11-ARC-01, P2-DAT-01 | [20 §5], [08] | TST-INT-05; mọi dòng `DAT-TEL-01…06` có nhãn tổng hợp hoặc nguồn mở | REQ-F-50, REQ-F-58 | S |
| P11-TEL-02 | MOD-TEL (slot 5.6, nhịp 60 s): độ phủ và tải ô, nghẽn khi lưu lượng tăng lúc sự cố, ưu tiên truy cập khẩn cấp, ắc quy trạm là đệm, phụ thuộc điện và đường truyền; φ_tel; thành phần viễn thông của KPI-19 | R-SIM | P11-TEL-01, P11-PWR-02, P11-SPF-04 | [20 §5] | TST-TEL-04, TST-TEL-05, TST-TEL-06 | REQ-F-50 | L |
| P11-API-01 | API-SPK-01…03 (gói và trạng thái; đồ thị phụ thuộc kèm chẩn đoán SCC; φ và đệm theo thời gian) và API-HAZ-01…03: API-HAZ-01 và bảng mức lặp của API-HAZ-02 cho ROLE-VIEWER, IM theo tài sản cho ROLE-ANALYST, API-HAZ-03 chỉ ROLE-PLANNER với kiểm như lúc nạp (E-HAZ-001, E-HAZ-002, E-HAZ-004), t_start_s không sớm hơn bước kế tiếp, mỗi lần chèn ghi nhật ký và phát lại dùng nhật ký (ADR-042); kết quả lỗ hổng của API-SPK-03 chỉ ROLE-PLANNER trở lên | R-BE | P11-ARC-01, P11-SPF-02, P11-HAZ-02, P4-API-03 | [20 §1.11], [20 §2.13], [01 §8] | TST-CON-01, TST-CON-04, TST-SEC-01 (ma trận quyền có hàng mới; ROLE-VIEWER và ROLE-ANALYST bị từ chối với kết quả lỗ hổng) | REQ-F-45, REQ-F-46, REQ-F-58 | L |
| P11-AI-01 | Cortex và shield nhận biết sàn dịch vụ: mở rộng danh mục đòn bẩy của API-INT-01 (chỉ thêm) cho điện, nước, viễn thông; mask đòn bẩy khi gói tắt (ADR-052); χ5 đánh giá sàn trên φ thực của nút thiết yếu; nhật ký ghi lý do chặn | R-AI, R-SIM | P7-AI-08, P11-SPF-04, P11-PWR-01, P11-WTR-05, P11-TEL-02 | [02 §14.5], [01 §10.2], ADR-052 | TST-AI-08 (hồ sơ có gói điện, nước, viễn thông: hành động hạ nút thiết yếu dưới sàn bị chặn ở χ5; gói tắt thì đòn bẩy bị mask), TST-AI-01, TST-UNIT-15 | REQ-F-56 | L |
| P11-SCN-01 | MOD-MET: KPI-16 (ràng buộc sàn dịch vụ), KPI-17 (khách-phút gián đoạn điện), KPI-19 (dân-giờ không có dịch vụ nước và viễn thông), kèm khoảng tin cậy; hiểm họa là sự kiện trong lịch của cùng MOD-SCN | R-SIM | P4-SCN-04, P11-SPF-04, P11-HAZ-02, P11-WTR-05, P11-TEL-02 | [02 §14.1], [02 §15.3] | KPI-16, KPI-17, KPI-19 khớp ca giải tay trong [09] và có khoảng tin cậy; TST-E2E-08 không thấy số "100 %" | REQ-F-59 | M |
| P11-UI-01 | UI gói ngành P11: đồ thị phụ thuộc (API-SPK-02), φ và đệm theo thời gian (API-SPK-03), dòng thời gian hiểm họa (API-HAZ-01, API-HAZ-02), lớp hư hại tài sản trên bản đồ; nhãn "STRESS: không phải dự báo" ở mọi màn có sự kiện cờ stress (ADR-047); ẩn kết quả lỗ hổng với vai thấp hơn ROLE-PLANNER | R-FE | P11-API-01, P4-UI-03, P11-VUL-05 | [01 §9.4], [20 §2.13] | TST-E2E-03, TST-E2E-08, TST-E2E-07; TST-SEC-01 (tài khoản ROLE-VIEWER không vào được màn lỗ hổng) | REQ-F-57, REQ-F-58, REQ-N-23 | L |
| P11-SEC-01 | Rà soát dữ liệu hạ tầng trọng yếu và lưỡng dụng (ADR-050): không dữ liệu thật ngoài nguồn mở trong `DAT-*` của gói; kết quả lỗ hổng, xếp hạng tài sản trọng yếu và báo cáo STRESS chỉ ROLE-PLANNER trở lên; không xuất hàng loạt danh sách lỗ hổng; nhật ký kiểm toán mọi truy cập | R-REV | P11-API-01, P11-VUL-01, P11-WTR-01, P11-TEL-01, P1-SEC-01 | [01 §11], [20 §2.14] | TST-SEC-01, TST-INT-05; báo cáo rà soát liệt kê từng `DAT-*` của gói kèm nhãn nguồn, R-HUM ký | REQ-F-58 | M |
| P11-QA-01 | Kiểm thử gói P11 trọn bộ: TST-SPF-01…06, TST-HAZ-01…06, TST-VUL-01…04, TST-WTR-01…06, TST-TEL-01…06; TST-INV-15, TST-INV-18, TST-INV-20 và TST-INV-16 phần bể chứa; TST-GOLD-06 | R-QA | P11-SPF-06, P11-HAZ-06, P11-VUL-05, P11-WTR-05, P11-TEL-02, P11-PWR-02 | [09], [02 §17] | mọi TST kể trên xanh trên máy tham chiếu; golden mới ghi kèm băm | REQ-F-45…50 | L |
| P11-QA-02 | Đo hiệu năng gói P11: BM-SIM-05 (phần P11: chi phí bước của HAZ, VUL, TEL, PWR-X ở nhịp 60 s và WTR ở nhịp 300 s), BM-SIM-06 (thời gian giải GGA theo kích thước mạng), BM-SIM-07 (HAZ và VUL theo số tài sản); RTF với mọi gói bật | R-QA | P11-QA-01, P2-QA-02 | [13], [20 §1.10] | BM-SIM-05, BM-SIM-06, BM-SIM-07 có số đo và EV; RTF với mọi gói P11 bật ≥ 1 trên vùng thí điểm (U); lệch nhịp so với ADR-051 thì mở yêu cầu thay đổi | REQ-N-02, REQ-N-17 | M |
| P11-QA-03 | Hồi quy lõi T1 với mọi gói tắt: chạy lại TST-GOLD-01…04, TST-DET-01…05, TST-INV-01…14 và so băm trạng thái run với golden của G1; gói không được đổi hành vi lõi (§3.4 quy tắc 3) | R-QA | P11-QA-01 | [09], [PLAN §3.4] | băm trạng thái cuối run khi gói tắt trùng băm golden của G1 từng bit; TST-GOLD-01…04, TST-DET-01…05, TST-INV-01…14 xanh | AP-04, REQ-N-01 | M |
| P11-QA-04 | Đóng P11: ghi `docs/gates/P11.md` với băm commit, danh sách TST xanh, mục U còn mở theo mức Block, Watch, Close của [20 §11]; mở P12 | R-QA | P11-QA-02, P11-QA-03, P11-UI-01, P11-SEC-01, P11-AI-01, P11-SCN-01, P11-DOC-01 | [PLAN §3.4], [20 §11] | tệp `docs/gates/P11.md` có băm commit và mọi TST của P11 xanh; mọi mục U mức Block có chủ và hạn | AP-04 | S |

### 14.2 Làn song song và thứ tự

| Làn | Chuỗi | Ghi chú |
|---|---|---|
| A (khung) | P11-DOC-01 → P11-ARC-01 → P11-SPF-01 → P11-SPF-02 → P11-SPF-03 → P11-SPF-04 → P11-SPF-06; nhánh P11-SPF-05 sau P11-SPF-01 | mọi gói khác phụ thuộc làn này |
| B (hiểm họa) | P11-HAZ-01 ∥ P11-HAZ-02 → P11-HAZ-03, P11-HAZ-04 → P11-HAZ-05 → P11-HAZ-06 | P11-HAZ-05 cần P10-AIR-02 |
| C (tổn thương) | P11-VUL-01 ∥ P11-VUL-02 → P11-VUL-03 → P11-VUL-04, P11-VUL-05 | P11-VUL-04 cần MOD-OPT (P5-UQ-04) |
| D (nước) | P11-WTR-01 ∥ P11-WTR-02 → P11-WTR-03 → P11-WTR-04 → P11-WTR-05 | P11-WTR-03 dùng WNTR chỉ ở kiểm thử |
| E (điện và viễn thông) | P11-PWR-01 → P11-PWR-02 → P11-TEL-02; P11-TEL-01 song song | P11-PWR-01 cần P10-PWR-02 |
| F (nối ngang) | P11-API-01, P11-AI-01, P11-SCN-01, P11-UI-01, P11-SEC-01 | sau các làn tương ứng |
| G (kiểm và đóng) | P11-QA-01 → P11-QA-02, P11-QA-03 → P11-QA-04 | P11-QA-03 là điều kiện cứng để mở P12 |

### 14.3 Điểm mở của P11 (nhãn U)

| # | Điểm mở | Chốt ở |
|---|---|---|
| 1 | 59 dòng U của `DAT-PRM-18` và các dòng U của `DAT-PRM-19`: thông số hiểm họa và fragility riêng cho Hà Nội | P11-HAZ-01, P11-VUL-01 |
| 2 | dung sai đối chiếu EPANET và WNTR trên Net1, Net3 | P11-WTR-03 |
| 3 | thời gian cầm cự mặc định của đệm (1, 3, 12, 8 giờ) và ngưỡng dải của EVT-SPF-01 | P11-SPF-03, P11-SPF-04 |
| 4 | nhịp ngành của ADR-051 cho tới khi có BM-SIM-05 | P11-QA-02 |
| 5 | rubric thêm gói (tổng ≥ 7) và quy tắc "xung giữ ≥ L bước" | P11-DOC-01, P11-SPF-06 |
| 6 | mọi mục U mức Block của [20 §11] phải đóng hoặc hạ xuống Watch có lý do trước G5 | P11-QA-04, P13-DAT-01 |

## 15. Pha P12 — Gói xã hội và kinh tế: y tế, kinh tế rút gọn, hàng thiết yếu, cứu hộ

Vào khi P11 xong (P11-QA-04). Nhịp ngành là **U** cho tới khi đo BM-SIM-05 (ADR-051): HLT 900 s, ECO 3600 s, SUP 3600 s, EMG 300 s và theo sự kiện. Dữ liệu y tế, kho và đội cứu hộ chỉ tổng hợp hoặc nguồn mở (ADR-050); không dữ liệu bệnh nhân (NB-03); kết quả kinh tế chỉ tư vấn (ADR-048, NB-15). Ra bằng: TST-HLT-*, TST-ECO-*, TST-SUP-*, TST-EMG-* xanh; TST-INV-16 (hàng hóa), TST-INV-17, TST-INV-19 xanh; TST-GOLD-05 xanh.

### 15.1 Bảng task P12

| Mã | Tiêu đề và đầu ra | Vai | Phụ thuộc | Đọc trước | Nghiệm thu | Liên kết | Cỡ |
|---|---|---|---|---|---|---|---|
| P12-HLT-01 | Dữ liệu y tế tổng hợp: cơ sở y tế theo ô (giường thường, ICU, nhân lực), nguồn điện dự phòng, tham số khoang dịch tễ; `DAT-HLT-01…06`; không dữ liệu bệnh nhân hay hồ sơ bệnh án (NB-03); không vị trí thật của cơ sở y tế trọng yếu ngoài nguồn mở (ADR-050) | R-DATA | P11-QA-04, P2-DAT-01 | [20 §6], [08] | TST-INT-05; mọi dòng `DAT-HLT-01…06` có nhãn tổng hợp hoặc nguồn mở; không trường nào chứa dữ liệu cá nhân | REQ-F-51, REQ-F-58, NB-03 | M |
| P12-HLT-02 | MOD-HLT (slot 14.3, nhịp 900 s): hàng đợi giường thường và ICU, công suất tăng cường, chuyển hướng cấp cứu, tiếp cận bệnh viện qua đường đi của MOD-ASG khi đường đóng hoặc ngập; số người bảo toàn qua nhập viện, điều trị, ra viện | R-SIM | P12-HLT-01, P11-SPF-04, P6-NET-02, P2-NET-04 | [20 §6], [02 §13.8] | TST-HLT-01, TST-HLT-03, TST-HLT-04, TST-INV-17 (a) | REQ-F-51 | L |
| P12-HLT-03 | Mô hình khoang dịch tễ theo quận gắn với dân số tổng hợp của MOD-POP, chỉ phục vụ bài toán năng lực y tế lúc sự cố, không dự báo dịch; khoang hấp thụ (hồi phục, tử vong) có đủ trong tổng | R-SIM | P12-HLT-02, P6-NET-02 | [20 §6], [02 §15.8] | TST-HLT-02, TST-INV-17 (b: toàn hệ, kể cả sinh và chết khai báo) | REQ-F-51 | M |
| P12-HLT-04 | Mức dịch vụ cơ sở y tế φ_H: cạnh vào từ điện (máy phát và nhiên liệu), nước, đường và viễn thông; cạnh ra tới KPI; suy giảm L0…L3; KPI-21 (đỉnh chiếm dụng giường) | R-SIM | P12-HLT-03, P11-PWR-02, P11-WTR-05, P11-TEL-02 | [20 §6], [20 §1.6] | TST-HLT-05, TST-HLT-06; KPI-21 khớp ca giải tay trong [09] | REQ-F-51 | M |
| P12-ECO-01 | Dữ liệu kinh tế rút gọn: bảng vào–ra tổng hợp tối đa 64 ngành, hệ số kỹ thuật A*, hằng số khôi phục; nguồn mở hoặc tổng hợp; `DAT-ECO-01…06`; mọi bảng gắn nhãn tư vấn (ADR-048) | R-DATA | P11-QA-04 | [20 §7], [08] | TST-INT-05; mọi bảng có nhãn nguồn và nhãn tư vấn; số ngành ≤ 64 | REQ-F-52, ADR-048 | M |
| P12-ECO-02 | MOD-ECO (slot 14.6, nhịp 3600 s): mô hình bất khả vận hành vào–ra động (DIIM) với q_s trong [0, 1]; kiểm bán kính phổ của A* nhỏ hơn 1 khi nạp và mỗi lần A* đổi; mã E-ECO-* | R-SIM | P12-ECO-01, P11-SPF-01, P2-SIM-03 | [20 §7], [02 §13.8] | TST-ECO-01, TST-ECO-02, TST-ECO-03, TST-INV-19 (A* có bán kính phổ ≥ ρ_max bị từ chối khi nạp) | REQ-F-52 | L |
| P12-ECO-03 | Ánh xạ φ của các ngành hạ tầng sang nhiễu cầu và cung của ngành kinh tế; tổn thất kinh tế KPI-18; kết quả luôn có nhãn tư vấn và khoảng bất định, không xuất dưới dạng dự báo tổng sản phẩm (ADR-048, NB-15) | R-SIM | P12-ECO-02, P11-SPF-04, P11-PWR-02, P11-WTR-05, P11-TEL-02 | [20 §7], [02 §14.1] | TST-ECO-04, TST-ECO-05, TST-ECO-06; KPI-18 khớp ca giải tay trong [09] | REQ-F-52, REQ-F-59 | M |
| P12-SUP-01 | Dữ liệu hàng thiết yếu tổng hợp: nút kho và phân phối (lương thực, nhiên liệu, thuốc), tồn kho đầu kỳ, tiêu thụ, tuyến chính; `DAT-SUP-01…06`; chỉ tổng hợp hoặc nguồn mở (ADR-050) | R-DATA | P11-QA-04 | [20 §8], [08] | TST-INT-05; mọi dòng `DAT-SUP-01…06` có nhãn tổng hợp hoặc nguồn mở | REQ-F-53, REQ-F-58 | S |
| P12-SUP-02 | MOD-SUP (slot 14.8, nhịp 3600 s): tồn kho, luồng hàng trên mạng đường chịu đóng đường và ngập qua MOD-IMP, thất thoát khai báo, chuyển kho là cặp ghi nợ–ghi có bằng nhau | R-SIM | P12-SUP-01, P11-SPF-03, P3-WX-03, P2-NET-04 | [20 §8], [02 §13.8] | TST-SUP-01, TST-SUP-02, TST-INV-16 (hàng hóa: không tạo hàng, 0 ≤ S ≤ S_max) | REQ-F-53 | L |
| P12-SUP-03 | Giá phản ứng thiếu hụt và hành vi tích trữ, ưu tiên phân phối cho cơ sở thiết yếu, nhiên liệu của máy phát (y tế, viễn thông, bơm nước) là đệm theo §1.4; KPI-22 (số ngày dự trữ tối thiểu) | R-SIM | P12-SUP-02, P11-SPF-04 | [20 §8], [20 §1.4] | TST-SUP-03, TST-SUP-04, TST-SUP-05, TST-SUP-06; KPI-22 khớp ca giải tay trong [09] | REQ-F-53, REQ-F-59 | M |
| P12-EMG-01 | Dữ liệu cứu hộ tổng hợp: đội cứu hộ (xe, nhân lực), nơi trú ẩn (sức chứa), vùng sơ tán, ngưỡng cảnh báo; `DAT-EMG-01…06`; không vị trí thật của đội và kho trọng yếu (ADR-050) | R-DATA | P11-QA-04 | [20 §9], [08] | TST-INT-05; mọi dòng `DAT-EMG-01…06` có nhãn tổng hợp hoặc nguồn mở | REQ-F-54, REQ-F-58 | S |
| P12-EMG-02 | MOD-EMG (slot 12.5, nhịp 300 s và theo sự kiện): điều xe cứu hộ, độ phủ đáp ứng, đặt lại vị trí đội, thời gian báo trước tối thiểu của lệnh | R-SIM | P12-EMG-01, P11-SPF-04, P2-NET-04 | [20 §9] | TST-EMG-01, TST-EMG-04; KPI-20 (độ phủ đáp ứng) khớp ca giải tay trong [09] | REQ-F-54, REQ-F-59 | L |
| P12-EMG-03 | Sơ tán: dòng người trên mạng đường (dùng MOD-TRF và MOD-ASG), sức chứa nơi trú ẩn, thời gian giải tỏa; số người bảo toàn giữa vùng, đường và nơi trú ẩn | R-SIM | P12-EMG-02, P6-NET-02, P2-NET-03 | [20 §9], [02 §13.8] | TST-EMG-02, TST-EMG-03, TST-INV-17; KPI-23 (thời gian giải tỏa sơ tán) khớp ca giải tay trong [09] | REQ-F-54, REQ-F-59 | L |
| P12-EMG-04 | Mức dịch vụ cứu hộ φ_E: cạnh vào từ viễn thông, đường (cầu và ngập, qua MOD-VUL) và điện; cạnh ra tới y tế; suy giảm L0…L3 | R-SIM | P12-EMG-03, P11-TEL-02, P11-VUL-05, P12-HLT-02 | [20 §9], [20 §1.6] | TST-EMG-05, TST-EMG-06 | REQ-F-54 | M |
| P12-AI-01 | Cortex và shield cho đòn bẩy y tế, cứu hộ, hàng thiết yếu: mở giường dự phòng, chuyển hướng cấp cứu, đặt lại vị trí xe, lệnh sơ tán, mở nơi trú ẩn, phát tồn kho dự trữ (chỉ thêm vào API-INT-01); mask khi gói tắt; χ5 trên φ_H; ECO không có đòn bẩy vì chỉ tư vấn | R-AI, R-SIM | P11-AI-01, P12-HLT-04, P12-EMG-04, P12-SUP-03 | [02 §14.1], [02 §14.5], ADR-052 | TST-AI-08 (hồ sơ có gói P12: hành động hạ φ_H dưới sàn bị chặn ở χ5; gói tắt thì đòn bẩy bị mask), TST-AI-01, TST-UNIT-15 | REQ-F-56 | L |
| P12-SCN-01 | MOD-MET: KPI-18, KPI-20, KPI-21, KPI-22, KPI-23 kèm khoảng tin cậy; tổng hợp vào báo cáo cùng KPI-16, KPI-17, KPI-19 của P11 | R-SIM | P11-SCN-01, P12-ECO-03, P12-HLT-04, P12-SUP-03, P12-EMG-03 | [02 §14.1] | năm KPI khớp ca giải tay trong [09] và có khoảng tin cậy; TST-E2E-08 không thấy số "100 %" | REQ-F-59 | M |
| P12-UI-01 | UI gói xã hội: bản đồ cơ sở y tế và công suất, dòng sơ tán và nơi trú ẩn, tồn kho và luồng hàng, nhãn "tư vấn" bắt buộc cho kết quả kinh tế (ADR-048) | R-FE | P11-UI-01, P12-SCN-01, P12-HLT-02, P12-EMG-03, P12-SUP-02 | [01 §9.4] | TST-E2E-03, TST-E2E-08 (kết quả kinh tế không có màn nào thiếu nhãn tư vấn), TST-E2E-07 | REQ-F-57, REQ-N-23, ADR-048 | L |
| P12-SEC-01 | Rà soát dữ liệu và lưỡng dụng P12: không dữ liệu bệnh nhân, không vị trí thật của đội và kho trọng yếu, kết quả tiếp cận bệnh viện và tồn kho chỉ ROLE-PLANNER trở lên khi mang tính lỗ hổng, nhãn tư vấn không gỡ được | R-REV | P11-SEC-01, P12-HLT-01, P12-ECO-01, P12-SUP-01, P12-EMG-01 | [01 §11], ADR-048, ADR-050 | TST-SEC-01, TST-INT-05; báo cáo rà soát liệt kê từng `DAT-*` của P12 kèm nhãn nguồn, R-HUM ký | REQ-F-58, NB-03 | M |
| P12-QA-01 | Kiểm thử gói P12 trọn bộ: TST-HLT-01…06, TST-ECO-01…06, TST-SUP-01…06, TST-EMG-01…06; TST-INV-16, TST-INV-17, TST-INV-19; TST-INV-20 trên đồ thị có HLT, ECO, SUP, EMG; TST-GOLD-05 | R-QA | P12-HLT-04, P12-ECO-03, P12-SUP-03, P12-EMG-04 | [09], [02 §17] | mọi TST kể trên xanh trên máy tham chiếu; golden mới ghi kèm băm | REQ-F-51…54 | L |
| P12-QA-02 | Đo hiệu năng gói P12: BM-SIM-05 (phần P12: HLT 900 s, ECO 3600 s, SUP 3600 s, EMG 300 s) và RTF với mọi gói P11 và P12 bật | R-QA | P12-QA-01, P11-QA-02 | [13], [20 §1.10] | BM-SIM-05 hoàn chỉnh có số đo và EV; RTF với mọi gói bật ≥ 1 trên vùng thí điểm (U); lệch nhịp so với ADR-051 thì mở yêu cầu thay đổi | REQ-N-02, REQ-N-17 | M |
| P12-QA-03 | Hồi quy: mọi gói tắt cho băm trùng golden của G1; chỉ P11 bật cho băm trùng golden P11 khi gói P12 tắt | R-QA | P12-QA-01 | [09], [PLAN §3.4] | hai so sánh băm trạng thái cuối run khớp từng bit; TST-GOLD-01…04, TST-DET-01…05, TST-INV-01…14 xanh | AP-04, REQ-N-01 | M |
| P12-QA-04 | Đóng P12: ghi `docs/gates/P12.md` với băm commit, danh sách TST xanh, mục U còn mở theo mức Block, Watch, Close của [20 §11]; mở P13 | R-QA | P12-QA-02, P12-QA-03, P12-UI-01, P12-SEC-01, P12-AI-01, P12-SCN-01 | [PLAN §3.4], [20 §11] | tệp `docs/gates/P12.md` có băm commit và mọi TST của P12 xanh; mọi mục U mức Block có chủ và hạn | AP-04 | S |

### 15.2 Làn song song và thứ tự

| Làn | Chuỗi | Ghi chú |
|---|---|---|
| A (y tế) | P12-HLT-01 → P12-HLT-02 → P12-HLT-03 → P12-HLT-04 | P12-HLT-04 cần φ điện, nước, viễn thông của P11 |
| B (kinh tế) | P12-ECO-01 → P12-ECO-02 → P12-ECO-03 | kết quả chỉ tư vấn (ADR-048) |
| C (hàng thiết yếu) | P12-SUP-01 → P12-SUP-02 → P12-SUP-03 | nhiên liệu máy phát là đệm cho y tế, viễn thông, bơm nước |
| D (cứu hộ) | P12-EMG-01 → P12-EMG-02 → P12-EMG-03 → P12-EMG-04 | P12-EMG-04 cần P12-HLT-02 |
| E (nối ngang) | P12-AI-01, P12-SCN-01, P12-UI-01, P12-SEC-01 | sau các làn tương ứng |
| F (kiểm và đóng) | P12-QA-01 → P12-QA-02, P12-QA-03 → P12-QA-04 | P12-QA-03 là điều kiện cứng để mở P13 |

### 15.3 Điểm mở của P12 (nhãn U)

| # | Điểm mở | Chốt ở |
|---|---|---|
| 1 | nhịp ngành HLT, ECO, SUP, EMG (ADR-051) | P12-QA-02 |
| 2 | tham số dịch tễ, thời gian điều trị, năng lực tăng cường | P12-HLT-01 |
| 3 | ρ_max = 0.95 là chính sách, số ngành ≤ 64 và hệ số A* cho Hà Nội | P12-ECO-01, P12-ECO-02 |
| 4 | dung sai INV-16 và INV-17 chốt bằng số đo trên ca chuẩn | P12-SUP-02, P12-HLT-02 |
| 5 | độ co giãn giá và mức tích trữ | P12-SUP-03 |
| 6 | tốc độ sơ tán và hành vi tuân thủ lệnh | P12-EMG-03 |

## 16. Pha P13 — Stress, black swan và hợp nhất đa ngành (đóng bằng G5)

Vào khi P12 xong (P12-QA-04) và G3 PASS (Cortex trong ngành; AP-04). Đây là pha cuối của T2-SP. [20 §10] định nghĩa `MOD-STR` là **vòng ngoài**: không có slot, **không ghi World State** (AP-01), chỉ điều phối nhiều run độc lập rồi đọc kết quả của chúng. Mục tiêu: (1) bộ sinh sự kiện kép và chiến dịch STRESS; (2) reverse stress, RDM và cảnh báo sớm; (3) phân tích cấu trúc ngoại tuyến của đồ thị phụ thuộc; (4) KPI-24 và KPI-25; (5) hợp nhất mười gói ngành với Cortex ở hồ sơ đầy đủ; (6) đóng **G5**. Ra bằng: TST-STR-01…06, TST-AI-08 (hồ sơ đầy đủ), TST-INV-15…20, TST-SPF-01…06, TST-GOLD-05 xanh.

Ba nguyên tắc cứng của pha:

1. **Không phải dự báo** (ADR-047). Mọi màn, tệp xuất và artifact STRESS mang nhãn bắt buộc "KHÔNG PHẢI DỰ BÁO", kèm cỡ mẫu, độ phủ, miền hợp lệ và version triple; thiếu một trường ⇒ chặn xuất (E-STR-004). Không gán xác suất tuyệt đối cho kịch bản đuôi.
2. **Hạn chế kết quả lỗ hổng** (ADR-050). Kịch bản thất bại cực tiểu, bản đồ điểm yếu và mọi bảng xếp hạng độ trọng yếu chỉ ROLE-PLANNER trở lên xem; không tọa độ thật của hạ tầng trọng yếu ngoài nguồn mở.
3. **Cách ly và trần tài nguyên.** Chiến dịch STRESS không đổi băm trạng thái của run chính (TST-STR-06); mỗi chiến dịch có trần số run, thời gian và RAM (vượt ⇒ dừng sạch với E-SIM-007 và kết quả một phần có nhãn E-STR-003) và checkpoint chiến dịch; mỗi run con là một tiến trình đơn luồng (ADR-042).

**Quy tắc giao diện của pha: không thêm endpoint.** Chiến dịch STRESS là một **loại run** (trường tùy chọn trong lược đồ kịch bản và API-RUN-01 của `v1`, kiểm bằng TST-CON-04); vòng đời đi qua các API-RUN hiện có và EVT-STR-01; kết quả là artifact tải qua API-RES-07 (tên artifact ở [10]). Nếu sản phẩm cần endpoint riêng cho STRESS, đó là thay đổi theo [12] và cập nhật [01 §8.2].

### 16.0 Nghĩa của các ID gói STR mà PLAN dùng

Các tài liệu chủ ([08], [09], [10], [20 §10]) phải định nghĩa các ID dưới đây **trùng nghĩa**; PLAN chỉ tham chiếu.

| # | ID | Nghĩa PLAN dùng | Tài liệu chủ |
|---|---|---|---|
| 1 | DAT-STR-01 | thư viện mẫu sự kiện kép: tổ hợp hiểm họa, độ trễ giữa các sự kiện, cửa sổ chồng lấn, tham số phụ thuộc đuôi | [08], [20 §10] |
| 2 | DAT-STR-02 | tiêu chí thất bại của reverse stress: sàn dịch vụ, nút hoặc KPI bị vi phạm, thời lượng tối thiểu | [08], [20 §10] |
| 3 | DAT-STR-03 | không gian bất định sâu của RDM: tham số, khoảng, phân bố lấy mẫu, cỡ mẫu | [08], [20 §10] |
| 4 | DAT-STR-04 | tập phương án quyết định của RDM: gia cố, dự trữ, ngưỡng vận hành, thứ tự sửa chữa | [08], [20 §10] |
| 5 | DAT-STR-05 | cấu hình cảnh báo sớm: cửa sổ w, bước s, số bootstrap B, cách khử xu hướng, mức ý nghĩa | [08], [20 §10] |
| 6 | DAT-STR-06 | lược đồ báo cáo STRESS: nhãn không phải dự báo, cỡ mẫu, độ phủ, miền hợp lệ, version triple, vai được xem | [08], [20 §10] |
| 7 | EVT-STR-01 | vòng đời chiến dịch STRESS: tạo, chạy, hoàn tất, hủy, một phần | [10] |
| 8 | EVT-STR-02 | cảnh báo sớm (cố vấn, không vào vòng điều khiển) | [10] |
| 9 | E-STR-001 | định nghĩa chiến dịch không hợp lệ (lược đồ hoặc miền giá trị) | [03], [10] |
| 10 | E-STR-002 | reverse stress không tìm thấy kịch bản thất bại trong ngân sách; kết quả là "không tìm thấy trong ngân sách", **không** phải "an toàn" | [03], [10] |
| 11 | E-STR-003 | chiến dịch dừng một phần (hết ngân sách hoặc bị hủy); kết quả một phần có nhãn | [03], [10] |
| 12 | E-STR-004 | đầu ra STRESS thiếu nhãn hoặc version triple; chặn xuất | [03], [10] |
| 13 | TST-STR-01 | bộ sinh sự kiện kép: phân phối biên giữ nguyên; phụ thuộc đuôi khớp công thức giải tích của copula; cùng seed ⇒ cùng bộ sự kiện | [09] |
| 14 | TST-STR-02 | reverse stress trên ca giải tích có biên thất bại biết trước; trong ngân sách; E-STR-002 khi không tìm thấy | [09] |
| 15 | TST-STR-03 | RDM: xếp hạng minimax regret và tiêu chí thỏa mãn khớp liệt kê vét cạn trên lưới nhỏ; khám phá kịch bản tìm lại quy tắc cài sẵn | [09] |
| 16 | TST-STR-04 | cảnh báo sớm trên chuỗi AR(1) tổng hợp; báo động giả dưới giả thuyết không trong dải; nhãn cố vấn | [09] |
| 17 | TST-STR-05 | trung thực và quyền xem: nhãn, cỡ mẫu, độ phủ, miền hợp lệ, version triple trên mọi đầu ra; ROLE-VIEWER và ROLE-ANALYST bị từ chối | [09] |
| 18 | TST-STR-06 | cách ly và tái lập: băm run chính không đổi; cùng seed gốc và version triple ⇒ cùng kết quả, độc lập số worker; dừng một phần có nhãn | [09] |

### 16.1 Bảng task P13

| Mã | Tiêu đề và đầu ra | Vai | Phụ thuộc | Đọc trước | Nghiệm thu | Liên kết | Cỡ |
|---|---|---|---|---|---|---|---|
| P13-DOC-01 | Rà soát và duyệt phần STR của [20 §10] và ma trận [20 §11] trước khi xây: đủ 14 mục SPT cho STR (§1.10), mọi giá trị chưa xác minh có nhãn U, bốn họ ID của §16.0 đã đăng ký ở tài liệu chủ với nghĩa trùng PLAN | R-REV | P12-QA-04 | [20 §1.10], [20 §10], [20 §11], [PLAN §16.0] | TST-DOC-01 và TST-DOC-02 xanh trên [20]; biên bản rà soát được R-HUM ký, không còn mục SPT trống | REQ-F-55, AP-04 | S |
| P13-DAT-01 | Đóng sổ U của các gói: với mỗi mục U mức Block của [20 §11] (danh sách chốt ở P11-QA-04 và P12-QA-04) tìm nguồn hoặc đo để đóng, hoặc hạ xuống Watch kèm lý do; cập nhật `DAT-PRM-17…26` có phiên bản và nhãn nguồn; ghi EV | R-DATA | P12-QA-04, P13-DOC-01 | [20 §11], [02 §17.5], [08] | mọi mục U mức Block ở trạng thái đóng (kèm EV hoặc số đo) hoặc hạ xuống Watch có lý do được R-HUM duyệt; TST-INT-05 (không dòng tham số thiếu nguồn) | REQ-F-55, REQ-F-58 | L |
| P13-DAT-02 | Tập kịch bản mẫu đa ngành SCN-011…022: manifest, seed, băm; mỗi kịch bản nêu gói bật; chi tiết ở [11]; dữ liệu chỉ tổng hợp hoặc nguồn mở (ADR-050) | R-DATA, R-SIM | P12-QA-04, P4-DAT-01 | [11], [08], [20 §11] | mỗi kịch bản chạy hai lần cho cùng băm (TST-DET-01); TST-INT-05 | REQ-F-55, REQ-F-58 | M |
| P13-ARC-01 | Hợp đồng STR, chỉ thêm: `DAT-STR-01…06` (lược đồ JSON), `EVT-STR-01…02`, `E-STR-001…004`; loại run STRESS là trường tùy chọn của lược đồ kịch bản và API-RUN-01 trong `v1`; mục `ownership.json` cho STR (không đường ghi vào World State); phiên bản hợp đồng CV-3 | R-ARCH | P12-QA-04, P13-DOC-01, P11-ARC-01 | [20 §10], [01 §8], [10] | TST-CON-04 (tương thích v1: không trường nào đổi nghĩa), TST-CON-01; `owner-check` xanh với mục STR | REQ-F-55 | M |
| P13-STR-01 | Khung MOD-STR (vòng ngoài, không slot): điều phối chiến dịch = chuỗi run độc lập qua API-RUN-01 với seed con theo khóa tên (MOD-UQ), trần số run, thời gian và RAM, checkpoint chiến dịch, nhật ký EVT-STR-01; tiến trình điều phối không ghi World State; kết quả ghi thành artifact có version triple | R-SIM | P13-ARC-01, P5-UQ-02, P11-SPF-05, P4-SIM-01 | [20 §10], [02 §12.4], [01 §11.7] | TST-STR-06 (băm run chính không đổi; cùng seed gốc ⇒ cùng kết quả độc lập số worker; dừng một phần có nhãn E-STR-003), TST-DET-02 | REQ-F-55 | L |
| P13-STR-02 | Sự kiện kép (compound): bộ sinh tổ hợp hiểm họa với phụ thuộc đuôi (copula của [20 §2]) từ bộ sinh hiểm họa phức hợp của P11; độ trễ và chồng lấn thời gian; mẫu `DAT-STR-01`; mọi số ngẫu nhiên có khóa tên | R-SIM | P13-STR-01, P11-HAZ-05, P11-HAZ-06 | [20 §2], [20 §10] | TST-STR-01 (phân phối biên giữ nguyên; phụ thuộc đuôi khớp công thức giải tích của copula trong dung sai thống kê; cùng seed ⇒ cùng bộ sự kiện), TST-DET-02 | REQ-F-55 | L |
| P13-STR-03 | Reverse stress: tìm nhiễu nhỏ nhất làm hệ phá sàn dịch vụ bằng MOD-OPT (ε-constraint hoặc NSGA-II) trên không gian sự kiện của P13-STR-02; tiêu chí thất bại `DAT-STR-02` theo KPI-16 và φ; trả tập kịch bản thất bại cực tiểu kèm số lần gọi simulator; không tìm thấy trong ngân sách ⇒ E-STR-002 | R-SIM | P13-STR-02, P5-UQ-04, P11-SPF-04, P11-SCN-01 | [20 §10], [02 §11], [02 §15.3] | TST-STR-02 (ca giải tích đồ thị ba nút có biên thất bại tính tay: tìm đúng tập cực tiểu trong dung sai ở [09]; số lần gọi ≤ ngân sách; E-STR-002 khi không tìm thấy) | REQ-F-55 | L |
| P13-STR-04 | RDM dưới bất định sâu: không gian bất định `DAT-STR-03` (mẫu Sobol hoặc LHS của P5-UQ-03), tập phương án `DAT-STR-04` (gia cố, dự trữ, ngưỡng, thứ tự sửa chữa; gia cố gọi quy hoạch của P11-VUL-04); hối tiếc cực đại, tiêu chí thỏa mãn và khám phá kịch bản (PRIM) | R-SIM | P13-STR-02, P5-UQ-03, P5-UQ-04, P11-VUL-04 | [20 §10], [02 §12.5], [02 §11] | TST-STR-03 (xếp hạng trùng liệt kê vét cạn trên lưới nhỏ; PRIM tìm lại quy tắc cài sẵn), TST-DET-02 | REQ-F-55 | L |
| P13-STR-05 | Cảnh báo sớm (cố vấn): chỉ báo chậm hồi phục tới hạn (phương sai, tự tương quan bậc 1, xu hướng Kendall τ) trên chuỗi KPI và φ đã lưu, theo EWS_SCAN của [02 §15.9] với phân phối không bằng bootstrap AR(1); EVT-STR-02; cấu hình `DAT-STR-05`; không vào vòng điều khiển | R-SIM | P13-STR-01, P4-SIM-02, P4-SCN-04 | [02 §15.9], [20 §10] | TST-STR-04 (AR(1) với ρ tăng 0.50 → 0.98, T = 3000, w = 200, s = 10: τ ≥ 0.7; dưới giả thuyết không phân vị 95 % của τ ≈ 0.3 ± 0.05 và không lần nào τ > 0.5; mọi cảnh báo mang nhãn cố vấn) | REQ-F-55 | M |
| P13-STR-06 | Báo cáo STRESS qua MOD-REP: nhãn "KHÔNG PHẢI DỰ BÁO", cỡ mẫu, độ phủ, miền hợp lệ, version triple, vai được xem (`DAT-STR-06`); kết quả reverse stress, RDM và cảnh báo sớm trong một báo cáo; thiếu trường ⇒ E-STR-004 | R-SIM | P13-STR-03, P13-STR-04, P13-STR-05, P4-SCN-05 | [20 §10], [01 §8], [10] | TST-STR-05 (đủ năm trường trên mọi artifact và bản xuất; thiếu một trường ⇒ E-STR-004 và chặn xuất; ROLE-VIEWER và ROLE-ANALYST bị từ chối), TST-E2E-08 | REQ-F-55, REQ-N-23 | M |
| P13-STR-07 | Phân tích cấu trúc ngoại tuyến của đồ thị phụ thuộc 𝒢_def: betweenness (Brandes) và điểm rủi ro hệ thống, thấm, k-core, mạng phụ thuộc lẫn nhau (Buldyrev), SIR trên mạng, viability; bảng xếp hạng độ trọng yếu chỉ ROLE-PLANNER trở lên; chủ sở hữu tác vụ ngoại tuyến chốt ở [10] (**U**) | R-SIM | P13-STR-01, P11-SPF-02, P10-PWR-02 | [02 §15.4], [02 §15.5], [02 §15.6], [02 §15.7], [02 §15.8], [02 §15.10] | TST-UNIT-02 (betweenness và k-core khớp đếm vét cạn), TST-UNIT-08 (p_c nhân bậc trung bình bằng 2.4554 ± 0.0005; cascade bit-đúng), TST-CONV-04 (thấm và SIR trong 3 SE), TST-UNIT-09 (viability N* = 12), TST-INV-19, TST-INV-20 | REQ-F-55 | L |
| P13-SCN-01 | MOD-MET: KPI-24 (quy mô cascade và R_c(t)) và KPI-25 (chỉ số tổng hợp đa ngành kèm cờ sàn dịch vụ), KPI-11 và KPI-12 cho đa ngành; kèm khoảng tin cậy; trọng số w_s và sàn là chính sách đọc từ `DAT-PRM-17…26` | R-SIM | P12-SCN-01, P10-PWR-02, P11-SPF-04 | [02 §15.2], [02 §15.3], [02 §8.5] | TST-UNIT-09 (R_comp = 0.898437 cho ví dụ §15.3; cờ sàn nước **bật**; R = 0.8750 và TTR = 3.600 h theo dung sai 10⁻⁴), KPI-24 khớp ca giải tay trong [09], TST-E2E-08 không thấy số "100 %" | REQ-F-59, REQ-N-23 | M |
| P13-API-01 | Chạy và đọc chiến dịch STRESS qua API hiện có: kiểm quyền (chỉ ROLE-PLANNER trở lên tạo và xem; ROLE-VIEWER và ROLE-ANALYST bị từ chối), hạn mức chiến dịch đồng thời, hủy chiến dịch giữa chừng, ánh xạ lỗi E-STR-001…004 sang problem+json; không endpoint mới | R-BE | P13-ARC-01, P13-STR-01, P5-API-01, P11-API-01 | [01 §8], [10], [01 §11.1] | TST-CON-01, TST-CON-04, TST-SEC-01 (ma trận quyền có hàng STRESS), TST-STR-05 | REQ-F-55, REQ-F-58 | M |
| P13-AI-01 | Cortex đa ngành ở hồ sơ đầy đủ (ADR-052): hợp nhất danh mục đòn bẩy của mười gói; χ5 (sàn dịch vụ) trên mọi nút có sàn; gói vắng ⇒ đòn bẩy tương ứng bị che; bộ mã hóa đồ thị dị thể với đủ loại nút (giữ hoặc gỡ theo ADR-022); mặc định tự chủ vẫn `suggest` | R-AI, R-SIM | P12-AI-01, P13-SCN-01, P7-AI-07 | [02 §14.5], [01 §10.2], ADR-052 | TST-AI-08 (hồ sơ đầy đủ: 100 % hành động hạ φ của một nút xuống dưới sàn bị chặn ở χ5; gói vắng ⇒ đòn bẩy bị che), TST-AI-09 (hoặc N/A có EV nếu bộ mã hóa đã gỡ), TST-UNIT-15 | REQ-F-56 | L |
| P13-UI-01 | UI STRESS cho ROLE-PLANNER trở lên: trình dựng chiến dịch (sự kiện kép, tiêu chí thất bại, không gian bất định), kết quả reverse stress, bảng hối tiếc RDM, cảnh báo sớm (nhãn cố vấn), bảng KPI-16…25; nhãn "KHÔNG PHẢI DỰ BÁO" trên mọi màn và bản xuất; ẩn với vai thấp hơn | R-FE | P13-API-01, P13-STR-06, P12-UI-01 | [01 §9.5], [20 §10] | TST-E2E-03, TST-E2E-08 (nhãn, bất định, miền hợp lệ, không "100 %"), TST-E2E-07 (i18n và a11y), TST-SEC-01 (vai thấp không thấy màn STRESS) | REQ-F-55, REQ-F-57, REQ-N-23 | L |
| P13-SEC-01 | Rà soát hợp nhất đa ngành (ADR-050): kết quả STRESS và xếp hạng độ trọng yếu chỉ ROLE-PLANNER trở lên; tệp xuất không chứa tọa độ thật của hạ tầng trọng yếu ngoài nguồn mở; đánh giá lưỡng dụng của "bản đồ điểm yếu"; nhật ký truy cập artifact STRESS; R-HUM duyệt | R-REV | P12-SEC-01, P13-API-01, P13-STR-06 | [01 §11], [20 §11], ADR-050 | TST-SEC-01, TST-INT-05, TST-STR-05; báo cáo ở `docs/security/` liệt kê từng artifact STRESS và vai được xem | REQ-F-58, REQ-F-55 | M |
| P13-OBS-01 | Quan sát gói ngành và chiến dịch STRESS: chỉ số và cảnh báo (tiến độ chiến dịch, số run hoàn tất, run lỗi, thời gian, sát trần tài nguyên) thêm vào bảng MET và ALR ở [13]; `trace_id` đi từ API qua bus tới run con | R-DEV | P4-OBS-01, P13-STR-01 | [13], [01 §11.4] | TST-PERF-09 (mọi service phơi `/metrics`; `trace_id` xuyên API → bus → sim, gồm chiến dịch STRESS) | REQ-N-09, REQ-F-55 | S |
| P13-DEV-01 | Cấu hình compose đầy đủ cho hợp nhất đa ngành: mọi gói bật, hồ sơ nguồn lực, volume cho artifact STRESS, digest pin, hướng dẫn sao lưu và khôi phục artifact; thử khôi phục chiến dịch sau khi giết worker | R-DEV | P9-DEV-01, P13-STR-01 | [03], [13], [01 §4] | TST-INT-10 (compose smoke với mọi gói bật), TST-DOC-04 (không thẻ `latest`, có digest), TST-INT-11 (giết worker giữa chiến dịch ⇒ hồi phục từ checkpoint hoặc dừng sạch với E-STR-003) | REQ-N-10, REQ-N-11, REQ-N-05 | M |
| P13-DOC-02 | Cập nhật tài liệu theo kết quả thực: mọi EV và ADR sinh từ task P0…P13 đã ghi ở [14]; sổ U của [02 §17.5] và [20 §11] khớp trạng thái; bảng bảo toàn tri thức ([14] Phụ lục A) cập nhật; bản đóng băng v1.x của bộ đặc tả kèm kích thước và băm | R-ARCH | P13-DAT-01, P13-QA-01, P13-QA-02, P13-QA-03, P13-QA-04, P13-QA-05 | [14], [02 §17.5], [20 §11] | TST-DOC-01, TST-DOC-02, TST-DOC-03 xanh; không mục U mức Block nào còn mở mà không có lý do hạ mức | AP-04 | M |
| P13-QA-01 | Kiểm thử STR trọn bộ: TST-STR-01…06 và các móc kiểm của [02 §15.11] (TST-UNIT-02, TST-UNIT-08, TST-UNIT-09, TST-CONV-04, TST-INV-19, TST-INV-20); golden STRESS ghi kèm băm | R-QA | P13-STR-03, P13-STR-04, P13-STR-05, P13-STR-06, P13-STR-07, P13-SCN-01 | [09], [02 §15.11] | mọi TST kể trên xanh trên máy tham chiếu; golden mới ghi kèm băm | REQ-F-55 | L |
| P13-QA-02 | Kiểm thử Cortex đa ngành: shield đối kháng trên đồ thị mười gói, fallback, ablation so với baseline bandit trong ca sự kiện kép, hồ sơ đầy đủ của TST-AI-08 | R-QA | P13-AI-01, P13-STR-02, P7-QA-01 | [09], [02 §14] | TST-AI-01, TST-AI-02, TST-AI-03 (Cortex không tệ hơn baseline và không vi phạm sàn), TST-AI-08 (hồ sơ đầy đủ), TST-AI-09 (hoặc N/A có EV) | REQ-F-56 | M |
| P13-QA-03 | Tích hợp đa ngành đầu–cuối: ca sự kiện kép (bão, ngập, mất điện lưới, sự cố viễn thông) chạy cả mười gói trên vùng thí điểm; INV-15…20 ở mọi bước; đồ thị phụ thuộc đầy đủ; φ và KPI khớp ca giải tay | R-QA | P13-DAT-02, P13-SCN-01, P13-STR-02, P12-QA-03 | [09], [20 §11] | TST-INV-15…20, TST-SPF-01…06 trên đồ thị đầy đủ, TST-GOLD-05 | REQ-F-55, REQ-F-59 | L |
| P13-QA-04 | Đo hiệu năng và ngân sách ở cấu hình đủ gói: BM-SIM-05…08 và RTF; chiến dịch STRESS mặc định hoàn tất trong trần đã ghi; vượt trần ⇒ dừng sạch với E-SIM-007; chốt trần số run và thời gian | R-QA | P12-QA-02, P13-DEV-01, P13-STR-04 | [13], [01 §12.6], [01 §12.8] | BM-SIM-05, BM-SIM-06, BM-SIM-07, BM-SIM-08 có số đo và EV; TST-PERF-06 | REQ-N-02, REQ-N-17 | M |
| P13-QA-05 | Hồi quy cuối và cách ly: mọi gói tắt ⇒ băm trạng thái cuối khớp golden của G1; chỉ P11 bật ⇒ khớp golden P11; P11 và P12 bật ⇒ khớp golden P12; chiến dịch STRESS chạy song song không đổi băm run chính | R-QA | P13-QA-01, P13-QA-03, P12-QA-03 | [09], [01 §11.7] | ba so sánh băm khớp từng bit; TST-STR-06; TST-GOLD-01…05, TST-DET-01…05, TST-INV-01…14 | AP-04, REQ-N-01 | M |
| P13-QA-06 | Đóng G5: chạy bộ kiểm G5 (§3.2) và ghi `docs/gates/G5.md` với băm commit, danh sách TST xanh và mục U còn mở theo mức Block, Watch, Info | R-QA | P13-QA-01, P13-QA-02, P13-QA-03, P13-QA-04, P13-QA-05, P13-UI-01, P13-SEC-01, P13-DOC-02, P13-OBS-01, P13-DAT-01 | [PLAN §3.2] | mọi điều kiện của G5 đạt; tệp `docs/gates/G5.md` có băm commit | AP-04 | S |

### 16.2 Làn song song và thứ tự

| Làn | Chuỗi | Ghi chú |
|---|---|---|
| A (khung và sinh kịch bản) | P13-DOC-01 → P13-ARC-01 → P13-STR-01 → P13-STR-02 | P13-STR-02 dùng bộ sinh hiểm họa phức hợp của P11 |
| B (phân tích quyết định) | P13-STR-03 và P13-STR-04 (sau P13-STR-02) → P13-STR-06 | reverse stress và RDM gọi MOD-OPT của P5 |
| C (cảnh báo và cấu trúc) | P13-STR-05 và P13-STR-07 (sau P13-STR-01) | cảnh báo sớm chỉ cố vấn; phân tích cấu trúc chạy ngoại tuyến |
| D (dữ liệu và KPI) | P13-DAT-01, P13-DAT-02, P13-SCN-01 | P13-DAT-01 đóng sổ U; P13-SCN-01 cần P12-SCN-01 |
| E (Cortex) | P13-AI-01 → P13-QA-02 | hồ sơ đầy đủ của TST-AI-08 |
| F (nối ngang) | P13-API-01, P13-UI-01, P13-SEC-01, P13-OBS-01, P13-DEV-01 | sau các làn tương ứng |
| G (kiểm và đóng) | P13-QA-01 … P13-QA-04 → P13-QA-05 → P13-DOC-02 → P13-QA-06 | P13-QA-06 đóng G5 |

### 16.3 Điểm mở của P13 (nhãn U)

| # | Điểm mở | Chốt ở |
|---|---|---|
| 1 | tham số phụ thuộc đuôi và độ trễ giữa các sự kiện của mẫu sự kiện kép (`DAT-STR-01`; dòng U của `DAT-PRM-18`) | P13-STR-02, P13-DAT-01 |
| 2 | tiêu chí thất bại và sàn dịch vụ của reverse stress (`DAT-STR-02`); dung sai của ca giải tích | P13-STR-03 |
| 3 | phạm vi bất định sâu, cỡ mẫu và tập phương án của RDM (`DAT-STR-03`, `DAT-STR-04`) | P13-STR-04 |
| 4 | cửa sổ w, bước s, số bootstrap B, cách khử xu hướng và mức ý nghĩa của cảnh báo sớm (U ở [02 §15.11]) | P13-STR-05 |
| 5 | chủ sở hữu tác vụ ngoại tuyến của phân tích cấu trúc; số nguồn k, số ứng viên K và số lần chạy N của [02 §15.4] | P13-STR-07, [10] |
| 6 | trọng số w_s và sàn φ của KPI-25 là chính sách; ngưỡng θ của TTR (0.95) và định nghĩa P cho từng ngành | P13-SCN-01, P13-DAT-01 |
| 7 | trần số run, thời gian và RAM của chiến dịch STRESS mặc định, cho tới khi có BM-SIM-05…08 | P13-QA-04 |
| 8 | mọi mục U mức Block của [20 §11] phải đóng hoặc hạ xuống Watch có lý do trước G5 | P13-DAT-01 |

## 17. Nhật ký thay đổi và quy tắc cập nhật

| # | Phiên bản | Ngày | Thay đổi |
|---|---|---|---|
| 1 | 0.1.0 | 2026-11-01 | khung §0…§3 (điều khiển, bản đồ tài liệu, quyền định nghĩa ID, quy ước task, pha và cổng) và task P0…P4 |
| 2 | 0.2.0 | 2026-11-02 | task P5…P12 đối chiếu với danh mục API, MOD và TST của [01]; ba mâu thuẫn của [01] ghi để vá ở v1.1 (§1.3) |
| 3 | 1.0.0 | 2026-11-03 | task P13, §16.0 (nghĩa ID gói STR) và Phụ lục A…D; tổng 234 task, phủ 83 trên 83 REQ; chờ R-HUM duyệt |

**Quy tắc cập nhật.**

| # | Quy tắc | Kiểm |
|---|---|---|
| 1 | Đổi mã task, thêm hoặc bỏ task: sửa bảng ở §4…§16 rồi **sinh lại** Phụ lục A…D; sửa tay phụ lục là lỗi | `plan-lint --emit` (cài ở P1-DOC-01) và TST-DOC-02 |
| 2 | Task đã DONE không đổi mã; thay đổi phạm vi là task mới có phụ thuộc vào task cũ | `plan-lint` (mã trùng ⇒ đỏ) |
| 3 | Đổi nghĩa một ID: sửa tài liệu chủ, [14] Phụ lục A và chạy `id-lint` trước khi sửa PLAN | TST-DOC-01, TST-DOC-03 |
| 4 | Thêm gói ngành: theo giao thức của [20 §1.10]; thêm tác vụ vào đúng pha và cổng (§3) | TST-SPF-01…06 và `plan-lint` |
| 5 | Đổi cổng hoặc điều kiện cổng: thay đổi theo [12], R-HUM duyệt, ghi ở [14] | TST-DOC-02 |

## Phụ lục A. Bảng phủ hai chiều: REQ và task

Phụ lục được **sinh** từ cột "Liên kết" của các bảng task; một REQ có thể được phục vụ bởi nhiều task và ngược lại. Mọi REQ có ít nhất một task; mọi task truy được về ít nhất một REQ, ADR, AP hoặc NB.

### A.1 REQ → task

| # | REQ | Số task | Task phục vụ |
|---|---|---|---|
| 1 | REQ-F-01 | 1 | P1-AUT-02 |
| 2 | REQ-F-02 | 1 | P1-AUT-02 |
| 3 | REQ-F-03 | 1 | P1-AUT-03 |
| 4 | REQ-F-04 | 2 | P1-DB-01, P1-API-01 |
| 5 | REQ-F-05 | 1 | P1-SIM-02 |
| 6 | REQ-F-06 | 5 | P1-DB-04, P1-ING-01, P1-ING-02, P1-ING-03, P6-ING-01 |
| 7 | REQ-F-07 | 5 | P1-ING-02, P2-SIM-05, P2-NET-01, P2-API-01, P2-DAT-01 |
| 8 | REQ-F-08 | 1 | P2-SIM-01 |
| 9 | REQ-F-09 | 1 | P2-SIM-03 |
| 10 | REQ-F-10 | 4 | P2-NET-02, P2-NET-03, P2-DAT-01, P6-NET-01 |
| 11 | REQ-F-11 | 1 | P2-NET-04 |
| 12 | REQ-F-12 | 1 | P2-NET-05 |
| 13 | REQ-F-13 | 5 | P3-DAT-02, P3-WX-01, P3-WX-02, P3-WX-04, P3-QA-01 |
| 14 | REQ-F-14 | 2 | P3-WX-03, P3-WX-04 |
| 15 | REQ-F-15 | 5 | P4-ARC-01, P4-SCN-01, P4-SCN-02, P4-API-01, P4-DAT-01 |
| 16 | REQ-F-16 | 1 | P4-SCN-01 |
| 17 | REQ-F-17 | 1 | P4-SCN-03 |
| 18 | REQ-F-18 | 1 | P4-SCN-03 |
| 19 | REQ-F-19 | 4 | P4-SCN-04, P4-SIM-02, P4-DB-01, P4-API-03 |
| 20 | REQ-F-20 | 1 | P4-SCN-05 |
| 21 | REQ-F-21 | 3 | P4-SIM-01, P4-API-02, P4-QA-01 |
| 22 | REQ-F-22 | 3 | P4-SIM-01, P4-API-02, P4-UI-04 |
| 23 | REQ-F-23 | 1 | P4-API-04 |
| 24 | REQ-F-24 | 1 | P4-SCN-05 |
| 25 | REQ-F-25 | 2 | P5-UQ-02, P5-API-01 |
| 26 | REQ-F-26 | 2 | P5-UQ-03, P5-API-01 |
| 27 | REQ-F-27 | 2 | P5-UQ-04, P5-API-01 |
| 28 | REQ-F-28 | 1 | P5-UQ-05 |
| 29 | REQ-F-29 | 2 | P6-NET-02, P6-NET-03 |
| 30 | REQ-F-30 | 6 | P1-SIM-02, P6-DAT-01, P6-ING-01, P6-UQ-01, P6-API-01, P6-QA-01 |
| 31 | REQ-F-31 | 6 | P6-DAT-01, P6-SIM-01, P6-SIM-02, P6-UI-01, P6-QA-01, P9-DAT-01 |
| 32 | REQ-F-32 | 3 | P7-AI-02, P7-AI-09, P7-API-01 |
| 33 | REQ-F-33 | 7 | P7-AI-03, P7-AI-04, P7-AI-05, P7-AI-06, P7-AI-07, P7-AI-08, P7-UI-01 |
| 34 | REQ-F-34 | 3 | P7-AI-10, P7-AI-11, P7-UI-01 |
| 35 | REQ-F-35 | 1 | P2-SIM-06 |
| 36 | REQ-F-36 | 1 | P7-SIM-01 |
| 37 | REQ-F-37 | 1 | P1-UI-03 |
| 38 | REQ-F-38 | 4 | P2-UI-01, P3-UI-01, P4-UI-03, P10-UI-01 |
| 39 | REQ-F-39 | 1 | P4-UI-01 |
| 40 | REQ-F-40 | 2 | P4-UI-02, P5-UI-01 |
| 41 | REQ-F-41 | 4 | P8-UI-01, P8-UI-02, P8-UI-03, P8-QA-01 |
| 42 | REQ-F-42 | 2 | P9-ING-01, P9-UI-01 |
| 43 | REQ-F-43 | 2 | P1-API-02, P1-UI-04 |
| 44 | REQ-F-44 | 10 | P10-AIR-01, P10-DAT-01, P10-PWR-01, P10-PWR-02, P10-AIR-02, P10-WX-01, P10-UQ-01, P10-UQ-02, P10-UI-01, P10-QA-01 |
| 45 | REQ-F-45 | 10 | P11-DOC-01, P11-ARC-01, P11-SPF-01, P11-SPF-02, P11-SPF-03, P11-SPF-04, P11-SPF-05, P11-SPF-06, P11-API-01, P11-QA-01 |
| 46 | REQ-F-46 | 9 | P11-ARC-01, P11-HAZ-01, P11-HAZ-02, P11-HAZ-03, P11-HAZ-04, P11-HAZ-05, P11-HAZ-06, P11-API-01, P11-QA-01 |
| 47 | REQ-F-47 | 6 | P11-VUL-01, P11-VUL-02, P11-VUL-03, P11-VUL-04, P11-VUL-05, P11-QA-01 |
| 48 | REQ-F-48 | 6 | P11-WTR-01, P11-WTR-02, P11-WTR-03, P11-WTR-04, P11-WTR-05, P11-QA-01 |
| 49 | REQ-F-49 | 3 | P11-PWR-01, P11-PWR-02, P11-QA-01 |
| 50 | REQ-F-50 | 3 | P11-TEL-01, P11-TEL-02, P11-QA-01 |
| 51 | REQ-F-51 | 5 | P12-HLT-01, P12-HLT-02, P12-HLT-03, P12-HLT-04, P12-QA-01 |
| 52 | REQ-F-52 | 4 | P12-ECO-01, P12-ECO-02, P12-ECO-03, P12-QA-01 |
| 53 | REQ-F-53 | 4 | P12-SUP-01, P12-SUP-02, P12-SUP-03, P12-QA-01 |
| 54 | REQ-F-54 | 5 | P12-EMG-01, P12-EMG-02, P12-EMG-03, P12-EMG-04, P12-QA-01 |
| 55 | REQ-F-55 | 17 | P13-DOC-01, P13-DAT-01, P13-DAT-02, P13-ARC-01, P13-STR-01, P13-STR-02, P13-STR-03, P13-STR-04, P13-STR-05, P13-STR-06, P13-STR-07, P13-API-01, P13-UI-01, P13-SEC-01, P13-OBS-01, P13-QA-01, P13-QA-03 |
| 56 | REQ-F-56 | 4 | P11-AI-01, P12-AI-01, P13-AI-01, P13-QA-02 |
| 57 | REQ-F-57 | 3 | P11-UI-01, P12-UI-01, P13-UI-01 |
| 58 | REQ-F-58 | 15 | P11-VUL-01, P11-VUL-05, P11-WTR-01, P11-TEL-01, P11-API-01, P11-UI-01, P11-SEC-01, P12-HLT-01, P12-SUP-01, P12-EMG-01, P12-SEC-01, P13-DAT-01, P13-DAT-02, P13-API-01, P13-SEC-01 |
| 59 | REQ-F-59 | 10 | P11-SPF-04, P11-PWR-02, P11-SCN-01, P12-ECO-03, P12-SUP-03, P12-EMG-02, P12-EMG-03, P12-SCN-01, P13-SCN-01, P13-QA-03 |
| 60 | REQ-N-01 | 11 | P1-SIM-01, P2-SIM-03, P2-QA-01, P3-QA-02, P4-SIM-01, P4-DAT-01, P4-QA-01, P7-AI-08, P11-QA-03, P12-QA-03, P13-QA-05 |
| 61 | REQ-N-02 | 7 | P0-DEV-02, P2-SIM-02, P2-QA-02, P3-QA-02, P11-QA-02, P12-QA-02, P13-QA-04 |
| 62 | REQ-N-03 | 3 | P1-API-01, P4-API-03, P4-QA-02 |
| 63 | REQ-N-04 | 4 | P1-BUS-01, P2-SIM-04, P4-API-04, P4-QA-02 |
| 64 | REQ-N-05 | 3 | P1-QA-02, P9-DEV-01, P13-DEV-01 |
| 65 | REQ-N-06 | 6 | P0-DEV-04, P1-AUT-01, P1-SEC-01, P4-SEC-01, P7-SEC-01, P9-QA-01 |
| 66 | REQ-N-07 | 3 | P1-AUT-03, P9-SEC-01, P9-QA-01 |
| 67 | REQ-N-08 | 3 | P0-DAT-01, P1-ING-01, P3-DAT-01 |
| 68 | REQ-N-09 | 3 | P1-OBS-01, P4-OBS-01, P13-OBS-01 |
| 69 | REQ-N-10 | 7 | P0-DEV-01, P0-DEV-04, P1-ARC-02, P1-AUT-01, P1-SEC-02, P1-UI-01, P13-DEV-01 |
| 70 | REQ-N-11 | 3 | P1-DEV-01, P1-QA-02, P13-DEV-01 |
| 71 | REQ-N-12 | 2 | P1-ARC-01, P1-QA-01 |
| 72 | REQ-N-13 | 4 | P0-DAT-01, P1-ING-02, P1-ING-03, P3-DAT-01 |
| 73 | REQ-N-14 | 5 | P0-QA-01, P3-QA-01, P5-QA-01, P6-UQ-01, P6-QA-02 |
| 74 | REQ-N-15 | 1 | P2-QA-01 |
| 75 | REQ-N-16 | 3 | P1-SIM-01, P5-UQ-01, P5-QA-02 |
| 76 | REQ-N-17 | 5 | P2-QA-02, P5-QA-02, P11-QA-02, P12-QA-02, P13-QA-04 |
| 77 | REQ-N-18 | 3 | P1-UI-02, P1-UI-03, P9-UI-01 |
| 78 | REQ-N-19 | 1 | P1-ING-02 |
| 79 | REQ-N-20 | 1 | P4-SIM-01 |
| 80 | REQ-N-21 | 3 | P7-AI-01, P7-AI-07, P7-QA-01 |
| 81 | REQ-N-22 | 1 | P4-SCN-05 |
| 82 | REQ-N-23 | 9 | P4-UI-02, P5-UI-01, P6-UI-01, P7-UI-01, P11-UI-01, P12-UI-01, P13-STR-06, P13-SCN-01, P13-UI-01 |
| 83 | REQ-N-24 | 2 | P0-ARC-01, P1-DOC-01 |

### A.2 Task chỉ truy về ADR, AP hoặc NB (không có REQ)

| # | Task | Liên kết |
|---|---|---|
| 1 | P0-ARC-02 | ADR-011, ASM-15 |
| 2 | P0-DEV-03 | ADR-031 |
| 3 | P1-DEV-02 | ADR-039 |
| 4 | P1-DB-02 | ADR-005, ASM-14 |
| 5 | P1-DB-03 | ADR-005 |
| 6 | MEM-01 | AP-12 |
| 7 | GRAPH-01 | AP-01, AP-02 |
| 8 | CTX-01 | AP-12 |
| 9 | VAL-01 | AP-12 |
| 10 | P1-QA-03 | AP-04 |
| 11 | P4-QA-03 | AP-04 |
| 12 | P6-QA-03 | AP-04 |
| 13 | P7-QA-02 | AP-04 |
| 14 | P9-QA-02 | AP-04 |
| 15 | P11-QA-04 | AP-04 |
| 16 | P12-QA-04 | AP-04 |
| 17 | P13-DOC-02 | AP-04 |
| 18 | P13-QA-06 | AP-04 |

## Phụ lục B. Module và task chạm module

| # | Module | Số task | Task chạm module |
|---|---|---|---|
| 1 | MOD-AIR | 2 | P10-AIR-02, P11-HAZ-05 |
| 2 | MOD-ASG | 4 | P2-SIM-02, P2-NET-04, P12-HLT-02, P12-EMG-03 |
| 3 | MOD-BUS | 1 | P2-SIM-04 |
| 4 | MOD-CLK | 1 | P2-SIM-03 |
| 5 | MOD-DA | 1 | P10-UQ-01 |
| 6 | MOD-DEM | 1 | P2-NET-02 |
| 7 | MOD-DSET | 1 | P1-SIM-02 |
| 8 | MOD-ECO | 1 | P12-ECO-02 |
| 9 | MOD-EMG | 1 | P12-EMG-02 |
| 10 | MOD-GAME | 1 | P5-UQ-05 |
| 11 | MOD-GEO | 1 | P2-SIM-05 |
| 12 | MOD-HAZ | 1 | P11-HAZ-02 |
| 13 | MOD-HLT | 1 | P12-HLT-02 |
| 14 | MOD-HYD | 2 | P3-WX-02, P10-WX-01 |
| 15 | MOD-IMP | 4 | P3-WX-03, P10-PWR-02, P11-VUL-05, P12-SUP-02 |
| 16 | MOD-INT | 2 | P4-SCN-03, P7-AI-07 |
| 17 | MOD-MET | 4 | P4-SCN-04, P11-SCN-01, P12-SCN-01, P13-SCN-01 |
| 18 | MOD-MTR | 1 | P6-NET-03 |
| 19 | MOD-NET | 1 | P2-NET-01 |
| 20 | MOD-OPT | 6 | P5-UQ-04, P6-UQ-01, P7-AI-05, P10-UQ-02, P11-VUL-04, P13-STR-03 |
| 21 | MOD-POP | 2 | P6-NET-02, P12-HLT-03 |
| 22 | MOD-PWR | 2 | P10-PWR-01, P11-PWR-01 |
| 23 | MOD-REP | 2 | P4-SCN-05, P13-STR-06 |
| 24 | MOD-RT | 1 | P4-API-04 |
| 25 | MOD-SCN | 2 | P4-SCN-01, P11-SCN-01 |
| 26 | MOD-SIG | 1 | P2-NET-05 |
| 27 | MOD-STATE | 1 | P2-SIM-01 |
| 28 | MOD-STR | 1 | P13-STR-01 |
| 29 | MOD-SUP | 1 | P12-SUP-02 |
| 30 | MOD-TEL | 1 | P11-TEL-02 |
| 31 | MOD-TRF | 2 | P2-NET-03, P12-EMG-03 |
| 32 | MOD-TRFM | 1 | P6-NET-01 |
| 33 | MOD-UI3D | 1 | P8-UI-02 |
| 34 | MOD-UIDASH | 1 | P4-UI-02 |
| 35 | MOD-UIMAP | 1 | P2-UI-01 |
| 36 | MOD-UIOPS | 1 | P1-UI-04 |
| 37 | MOD-UIOS | 1 | P1-UI-03 |
| 38 | MOD-UISCN | 1 | P4-UI-01 |
| 39 | MOD-UQ | 2 | P5-UQ-02, P13-STR-01 |
| 40 | MOD-VAL | 4 | P2-SIM-06, P6-SIM-01, P6-SIM-02, P7-SIM-01 |
| 41 | MOD-VUL | 3 | P11-VUL-02, P11-WTR-05, P12-EMG-04 |
| 42 | MOD-WX | 2 | P3-WX-01, P11-HAZ-03 |

## Phụ lục C. Đóng tham chiếu tiến

Hai mươi lăm mã task mà [01] và các tài liệu khác tham chiếu **phải** được định nghĩa ở PLAN. Bảng dưới liệt kê mã, việc tài liệu kia yêu cầu và nơi PLAN định nghĩa (pha, vai, cỡ).

| # | Mã task | Việc tài liệu khác yêu cầu | Pha | Vai | Cỡ |
|---|---|---|---|---|---|
| 1 | P0-DEV-01 | ghi phiên bản Docker và Compose đã dùng | P0 | R-DEV | XS |
| 2 | P0-DEV-02 | đo máy tham chiếu (ASM-10) và thời gian khởi động | P0 | R-DEV | S |
| 3 | P0-ARC-02 | kiểm giấy phép Redis và phương án Valkey | P0 | R-ARCH | S |
| 4 | P1-ARC-02 | chọn thư viện UUID v7 | P1 | R-ARCH | S |
| 5 | P1-AUT-01 | chọn Argon2id và thư viện Redis client | P1 | R-BE | S |
| 6 | P1-BUS-01 | bus sự kiện và benchmark BM-BUS-01 | P1 | R-BE, R-SIM | L |
| 7 | P1-DB-02 | thử MongoDB time-series, 2dsphere, TTL, change streams và BM-DB-01 | P1 | R-BE | M |
| 8 | P1-DB-03 | CI tương thích Prisma 7 với MySQL 9.7 | P1 | R-BE | S |
| 9 | P1-DEV-02 | kiểm kê phần Tier-0 có sẵn (legacy) | P1 | R-DEV | S |
| 10 | P1-OBS-01 | chọn phiên bản và dựng OpenTelemetry | P1 | R-DEV | M |
| 11 | P1-SEC-01 | ánh xạ điều khoản ASVS L2 | P1 | R-REV | M |
| 12 | P1-SIM-01 | khung svc-sim, khóa uv và ghim FastAPI | P1 | R-SIM | L |
| 13 | P1-UI-01 | chọn cách sinh RTK Query | P1 | R-FE | S |
| 14 | P1-UI-02 | chọn thư viện i18n | P1 | R-FE | S |
| 15 | P2-SIM-02 | định cỡ, BM-SIM-01, BM-SIM-02, BM-SIM-04, thư viện SP và Numba | P2 | R-SIM | M |
| 16 | P3-DAT-01 | nguồn dữ liệu Hà Nội và mưa thiết kế | P3 | R-DATA | S |
| 17 | P4-QA-02 | BM-API-01 | P4 | R-QA | M |
| 18 | P4-SCN-02 | xác minh trạng thái thực thi SCN-007 | P4 | R-DATA | S |
| 19 | P4-UI-03 | kỹ thuật lớp bản đồ động | P4 | R-FE | L |
| 20 | P5-UQ-01 | BM-SIM-03: mở rộng ensemble | P5 | R-SIM | M |
| 21 | P7-AI-01 | đo timeout Cortex (BM-SIM-02) | P7 | R-AI | S |
| 22 | P7-AI-02 | mô hình LLM cục bộ khả dụng (ASM-22) | P7 | R-AI | M |
| 23 | P8-UI-01 | ADR chọn engine 3D | P8 | R-FE | S |
| 24 | P9-SEC-01 | ý kiến pháp lý và DPIA | P9 | R-REV | M |
| 25 | P10-AIR-01 | đối chiếu AQI Việt Nam với quyết định đã ký | P10 | R-DATA | S |

Kiểm: mọi mã task xuất hiện ở các tài liệu khác (29 mã khác nhau tại thời điểm sinh) đều có định nghĩa ở §4…§16.

## Phụ lục D. Khối lượng, đường găng và làn

Điểm tương đối theo cỡ: XS = 1, S = 2, M = 3, L = 5, XL = 8. Điểm chỉ để **xếp thứ tự và so sánh**; không phải ngày công và không phải cam kết tiến độ (ASM về năng lực đội ghi ở [14]).

### D.1 Khối lượng theo pha

| # | Pha | Số task | XS | S | M | L | XL | Điểm | Cổng đóng |
|---|---|---|---|---|---|---|---|---|---|
| 1 | P0 | 8 | 1 | 6 | 1 | 0 | 0 | 16 |  |
| 2 | P1 | 34 | 0 | 8 | 19 | 7 | 0 | 108 | G0 |
| 3 | P2 | 16 | 0 | 0 | 10 | 6 | 0 | 60 |  |
| 4 | P3 | 9 | 0 | 3 | 5 | 1 | 0 | 26 |  |
| 5 | P4 | 23 | 0 | 2 | 8 | 13 | 0 | 93 | G1 |
| 6 | P5 | 9 | 0 | 1 | 4 | 4 | 0 | 34 |  |
| 7 | P6 | 13 | 0 | 1 | 5 | 7 | 0 | 52 | G2 |
| 8 | P7 | 17 | 0 | 2 | 7 | 8 | 0 | 65 | G3 |
| 9 | P8 | 4 | 0 | 2 | 1 | 1 | 0 | 12 |  |
| 10 | P9 | 7 | 0 | 2 | 4 | 1 | 0 | 21 | G4 |
| 11 | P10 | 10 | 0 | 2 | 4 | 4 | 0 | 36 |  |
| 12 | P11 | 37 | 0 | 3 | 16 | 18 | 0 | 144 |  |
| 13 | P12 | 22 | 0 | 3 | 11 | 8 | 0 | 79 |  |
| 14 | P13 | 25 | 0 | 3 | 12 | 10 | 0 | 92 | G5 |
| 15 | Tổng | 234 | 1 | 38 | 107 | 88 | 0 | 838 | |

Các task nền MEM-01, GRAPH-01, CTX-01, VAL-01 được tính vào P1.

### D.2 Khối lượng theo vai chủ trì

Vai chủ trì là vai đầu tiên trong cột "Vai"; task có hai vai tính một lần cho vai đầu.

| # | Vai | Số task | XS | S | M | L | XL | Điểm |
|---|---|---|---|---|---|---|---|---|
| 1 | R-AI | 15 | 0 | 1 | 7 | 7 | 0 | 58 |
| 2 | R-ARCH | 9 | 0 | 3 | 6 | 0 | 0 | 24 |
| 3 | R-BE | 24 | 0 | 2 | 14 | 8 | 0 | 86 |
| 4 | R-DATA | 22 | 0 | 8 | 10 | 4 | 0 | 66 |
| 5 | R-DEV | 11 | 1 | 4 | 6 | 0 | 0 | 27 |
| 6 | R-FE | 21 | 0 | 5 | 7 | 9 | 0 | 76 |
| 7 | R-QA | 38 | 0 | 12 | 18 | 8 | 0 | 118 |
| 8 | R-REV | 11 | 0 | 3 | 7 | 1 | 0 | 32 |
| 9 | R-SIM | 83 | 0 | 0 | 32 | 51 | 0 | 351 |

### D.3 Đường găng tính bằng script (52 task, tổng 196 điểm)

Đường găng là chuỗi phụ thuộc có tổng điểm lớn nhất; rút ngắn bất kỳ task nào trên chuỗi này rút ngắn tổng thời gian, rút ngắn task ngoài chuỗi thì không. Ngoài chuỗi này, các cổng ở §3.2 vẫn chặn pha sau.

| # | Task | Vai | Cỡ | Điểm tích lũy |
|---|---|---|---|---|
| 1 | P0-DEV-01 | R-DEV | XS | 1 |
| 2 | P0-DEV-03 | R-DEV | S | 3 |
| 3 | P0-DEV-04 | R-DEV | M | 6 |
| 4 | P1-DEV-01 | R-DEV | M | 9 |
| 5 | P1-DB-04 | R-BE | M | 12 |
| 6 | P1-ING-01 | R-BE | L | 17 |
| 7 | P1-ING-02 | R-DATA, R-BE | L | 22 |
| 8 | P1-SIM-02 | R-SIM, R-DATA | M | 25 |
| 9 | P2-SIM-01 | R-SIM | L | 30 |
| 10 | P2-SIM-03 | R-SIM | L | 35 |
| 11 | P3-WX-01 | R-SIM | M | 38 |
| 12 | P3-WX-02 | R-SIM | L | 43 |
| 13 | P3-WX-03 | R-SIM | M | 46 |
| 14 | P3-WX-04 | R-SIM | M | 49 |
| 15 | P4-SCN-01 | R-SIM, R-BE | L | 54 |
| 16 | P4-SIM-01 | R-SIM | L | 59 |
| 17 | P5-UQ-02 | R-SIM | L | 64 |
| 18 | P5-UQ-04 | R-SIM | L | 69 |
| 19 | P6-UQ-01 | R-SIM | L | 74 |
| 20 | P6-SIM-01 | R-SIM | L | 79 |
| 21 | P6-QA-01 | R-QA | L | 84 |
| 22 | P6-QA-03 | R-QA | S | 86 |
| 23 | P11-DOC-01 | R-REV | S | 88 |
| 24 | P11-ARC-01 | R-ARCH | M | 91 |
| 25 | P11-SPF-01 | R-SIM | L | 96 |
| 26 | P11-SPF-02 | R-SIM | L | 101 |
| 27 | P11-SPF-03 | R-SIM | M | 104 |
| 28 | P11-SPF-04 | R-SIM | M | 107 |
| 29 | P11-SPF-06 | R-SIM | L | 112 |
| 30 | P11-PWR-01 | R-SIM | L | 117 |
| 31 | P11-PWR-02 | R-SIM | M | 120 |
| 32 | P11-TEL-02 | R-SIM | L | 125 |
| 33 | P11-QA-01 | R-QA | L | 130 |
| 34 | P11-QA-02 | R-QA | M | 133 |
| 35 | P11-QA-04 | R-QA | S | 135 |
| 36 | P12-EMG-01 | R-DATA | S | 137 |
| 37 | P12-EMG-02 | R-SIM | L | 142 |
| 38 | P12-EMG-03 | R-SIM | L | 147 |
| 39 | P12-EMG-04 | R-SIM | M | 150 |
| 40 | P12-QA-01 | R-QA | L | 155 |
| 41 | P12-QA-02 | R-QA | M | 158 |
| 42 | P12-QA-04 | R-QA | S | 160 |
| 43 | P13-DOC-01 | R-REV | S | 162 |
| 44 | P13-ARC-01 | R-ARCH | M | 165 |
| 45 | P13-STR-01 | R-SIM | L | 170 |
| 46 | P13-STR-02 | R-SIM | L | 175 |
| 47 | P13-STR-03 | R-SIM | L | 180 |
| 48 | P13-STR-06 | R-SIM | M | 183 |
| 49 | P13-QA-01 | R-QA | L | 188 |
| 50 | P13-QA-05 | R-QA | M | 191 |
| 51 | P13-DOC-02 | R-ARCH | M | 194 |
| 52 | P13-QA-06 | R-QA | S | 196 |

### D.4 Làn song song theo pha

Làn chi tiết của từng pha nằm ở mục "Làn" của §4…§16. Quy tắc chung: hai task ở hai làn khác nhau chỉ chạy song song khi **vùng ghi** (§2.1) không giao nhau và không cùng khóa (§2.6); R-INT quyết định khi nghi ngờ.
