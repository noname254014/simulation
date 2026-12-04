# 07 — REQUIREMENTS AND ACCEPTANCE · Hanoi City OS

## 0. Điều khiển tài liệu

| Trường | Giá trị |
|---|---|
| doc_id | DOC-07 |
| file | 07_REQUIREMENTS_AND_ACCEPTANCE.md |
| version | 0.9.0 (bản ghép; các điểm mở ghi ở mục cuối tệp) |
| status | Draft-for-approval (người duyệt: R-HUM = Hiếu) |
| date | 2026-11-11 |
| depends_on | 01_SYSTEM_ARCHITECTURE (§1, §13.1, §13.2) · 02_MATH_AND_PHYSICS (§3.9, §13, §15) · PLAN (§3 cổng G0…G5) · 14_DECISIONS_AND_ASSUMPTIONS · 09_TESTING_AND_VALIDATION |
| contract_version | CV-1 |
| owner_role | R-ARCH |
| audience | mọi AI coding agent, R-QA, R-REV, người duyệt (R-HUM) |
| reads_next | 08, 09, 10, 14 |

### Sứ mệnh (nguyên văn yêu cầu)

> Xác định sản phẩm phải làm gì, phạm vi MVP, tính năng chưa làm, yêu cầu hiệu năng và tiêu chí nghiệm thu có thể kiểm chứng.
>
> Ngăn AI tự mở rộng phạm vi hoặc tuyên bố hoàn thành khi mới làm được giao diện.

**Tài liệu này đáp ứng sứ mệnh như sau.**

| # | Vế của sứ mệnh | Đáp ứng bằng | Ở đâu |
|---|---|---|---|
| 1 | "phải làm gì", "phạm vi MVP" | bảng REQ-F-01…59 có cột Phạm vi (MVP hoặc giai đoạn) và cổng; §2 liệt kê MVP, giai đoạn và cổng | §2, §3 |
| 2 | "tính năng chưa làm" | danh sách không xây NB-01…20 (ràng buộc cứng) | §5 |
| 3 | "yêu cầu hiệu năng" | REQ-N (hiệu năng, độ tin cậy, bảo mật, khả dụng) gắn BM-*; §7 tổng hợp hiệu năng | §4, §7 |
| 4 | "tiêu chí nghiệm thu có thể kiểm chứng" | mỗi REQ có ngưỡng nghiệm thu và ít nhất một TST; quy tắc "UI-only is NOT done"; ma trận truy vết sinh tự động | §3, §4, §8, §9 |
| 5 | "Ngăn AI … tuyên bố hoàn thành khi mới làm được giao diện" | quy tắc nghiệm thu §8: "xong" nghĩa là các TST gắn với REQ đã pass; không dùng "UI đã hiển thị" | §8 |

**Cách đọc (dành cho AI agent).** Từ khóa **PHẢI / KHÔNG ĐƯỢC / NÊN / CÓ THỂ** là quy phạm. Nhãn kiểm chứng: **C** = đã tính lại bằng script, **W** = đã tra cứu online (kèm mã EV), **T** = kiến thức giáo trình chưa tra lại, **U** = chưa xác minh (luôn kèm `VERIFY-BEFORE-USE`, không dùng làm kết luận). Mỗi ID chỉ được **định nghĩa** ở ô đầu của một hàng bảng trong tài liệu chủ; nơi khác dùng cột `#` và chỉ trỏ. Không có mã nguồn trong tài liệu này (ADR-027).

## 1. Phạm vi sản phẩm và nguyên tắc nghiệm thu

Hanoi City OS là digital twin đa tác nhân cho Hà Nội, phục vụ phân tích và hỗ trợ quyết định qua mô phỏng giao thông, ngập và các phụ thuộc đô thị. Đây không phải hệ thống điều khiển tài sản thật, không phải hệ thống dự báo chính xác tuyệt đối và không thay cơ quan có thẩm quyền. MVP hướng tới vòng RE:ACT: Scenario → Simulation → Metrics → Intervention → Simulation, có seed/manifest và khả năng replay.

**Nguyên tắc phạm vi:** dùng dữ liệu mở, tổng hợp hoặc có giấy phép; không dùng dữ liệu cá nhân thật trong MVP; mỗi mô hình có miền hiệu lực, bất định và provenance; LLM ở ngoài vòng điều khiển; Cortex chỉ đề xuất, shield kiểm tra, con người quyết định cuối. Tham chiếu: [01 §1.1], [01 §1.2], [01 §2.4], [02].

## 2. MVP, giai đoạn và cổng

| Tầng | Phạm vi | Điều kiện / giới hạn |
|---|---|---|
| T0 | Web shell và elevator ở P1 | Phụ thuộc G0; đây là lớp khởi tạo, không đại diện cho MVP mô phỏng hoàn chỉnh. |
| T1 | Mạng đường, CTM traffic, Flood-lite, scenario/intervention/metrics/UQ/Opt/Game, metro, calibration và AI interface | P2–P9; thực hiện tuần tự theo G0→G4; chỉ những phần qua test/gate mới được xem là sẵn sàng. |
| T2 | Điện, air, flood diffusive-wave đầy đủ, DA, MPC | P10; tùy chọn, phụ thuộc G2 và profile dữ liệu/hiệu năng riêng. |
| T3 | Cảng, logistics, hàng không, bệnh viện, vệ tinh | Ngoài v1; ADR-034. Không được đưa vào cam kết MVP. |

| Cổng | Mục tiêu | Bằng chứng tối thiểu |
|---|---|---|
| G0 | Nền tảng chạy được | Compose healthy ≤180 s (**U**); auth/RBAC/contracts/CI; `/metrics`, `trace_id`; tác vụ MEM-01/GRAPH-01/CTX-01/VAL-01. |
| G1 | Vòng RE:ACT đầu-cuối và replay | Scenario → run → KPI → report; replay cùng version triple; INV-01…14, golden và E2E bắt buộc. |
| G2 | Tier-1 được hiệu chuẩn | GEH <5 trên ≥85% liên kết trong tập calibration; flood compare; convergence/MMS/UQ; tách calibration/check sets. |
| G3 | AI an toàn | Shield từ chối 100% hành động unsafe trong adversarial set; timeout fallback tất định; ablation so với bandit; LLM ngoài controller; mặc định autonomy là suggest. |
| G4 | Living Lab | Legal/DPIA; citizen report consent/TTL; ASVS L2; validation dữ liệu thật và backup/restore. |
| G5 | Đa ngành | INV-15…20; dependency graph cùng bước là DAG; toàn bộ test ngành; STRESS gắn nhãn không phải dự báo; vulnerability chỉ ROLE-PLANNER+; KPI-16…25 có uncertainty; chặn U chưa giải quyết. |

**Nguyên tắc:** cổng sau không được mở chỉ vì giao diện đã chạy; cổng cần bằng chứng kiểm thử, benchmark, nguồn dữ liệu, hash và người phụ trách xác nhận. **Dự thảo; chờ R-HUM**.

## 3. Yêu cầu chức năng (REQ-F)

### 3.1 REQ-F-01…30


| ID | Tên ngắn | Yêu cầu | Phạm vi | Ngưỡng nghiệm thu | Kiểm thử | Truy vết | Task |
| --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-F-01 | Xác thực tài khoản | Hệ thống PHẢI cung cấp đăng ký, đăng nhập, làm mới, đăng xuất và truy vấn phiên hiện tại qua API xác thực. | MVP | Các luồng register/login/refresh/logout/me; JWT ES256 có kid/JWKS; cookie HttpOnly; xoay vòng refresh; rate limit theo IP và tài khoản; **U** cho trị số giới hạn; VERIFY-BEFORE-USE. | TST-UNIT-12; TST-SEC-02; TST-SEC-03 | MOD-AUTH; MOD-API; API-AUTH-01…06 | P1-AUT-02 |
| REQ-F-02 | Bảo vệ token | Hệ thống PHẢI bảo vệ access/refresh token bằng cơ chế hết hạn, xoay vòng, thu hồi và chống phát lại theo hợp đồng xác thực. | MVP | Refresh rotation và thu hồi token cũ; kiểm tra reuse; cookie HttpOnly; thời hạn và ngưỡng rate limit cụ thể **U**; VERIFY-BEFORE-USE. | TST-SEC-02 | MOD-AUTH; API-AUTH-03; API-AUTH-04 | P1-AUT-02 |
| REQ-F-03 | RBAC mặc định từ chối | Hệ thống PHẢI áp dụng RBAC cho bốn vai người dùng và vai dịch vụ với mặc định deny. | MVP | Mọi API nhạy cảm được kiểm quyền; vai dịch vụ tách khỏi vai người dùng; mặc định deny; **U** cho ma trận quyền chi tiết; VERIFY-BEFORE-USE. | TST-SEC-01 | MOD-AUTH; MOD-API; API-USR-01; API-USR-02 | P1-AUT-03 |
| REQ-F-04 | REST API có hợp đồng | Hệ thống PHẢI cung cấp REST API có phiên bản, kiểm tra schema và lỗi chuẩn hóa problem+json. | MVP | `/api/v1`; OpenAPI; lỗi RFC 9457; mã E-*; `RateLimit-*`; kiểm schema khi khởi động; **U** cho ngân sách p95; VERIFY-BEFORE-USE. | TST-CON-01; TST-INT-01; TST-INT-10 | MOD-API; API-SYS-01…04 | P1-DB-01; P1-API-01 |
| REQ-F-05 | Registry dataset và tham số | Hệ thống PHẢI quản lý dataset và bộ tham số có phiên bản, provenance và hash xác minh trước khi chạy. | MVP | Mỗi bản ghi có nguồn, giấy phép và SHA-256; từ chối tham số thiếu nguồn (E-DAT-005); **U** cho danh mục đầy đủ trường; VERIFY-BEFORE-USE. | TST-INT-05; TST-UNIT-14 | MOD-DSET; MOD-API; DAT-DST-01; DAT-PRM-01…15 | P1-SIM-02 |
| REQ-F-06 | Nạp dữ liệu an toàn | Hệ thống PHẢI nạp dữ liệu qua connector có allowlist nguồn, kiểm giấy phép, timeout, giới hạn kích thước và chống SSRF. | MVP | Chỉ miền allowlist; kiểm giấy phép; timeout và response cap; từ chối SSRF; trị số timeout/kích thước **U**; VERIFY-BEFORE-USE. | TST-UNIT-13; TST-SEC-08 | MOD-ING; API-ING-01…03; EVT-ING-01; DAT-OBS-01…07 | P1-DB-04; P1-ING-01; P1-ING-02; P1-ING-03; P6-ING-01 |
| REQ-F-07 | Đồ thị đường | Hệ thống PHẢI biểu diễn mạng đường dưới dạng đồ thị nút-cạnh có thuộc tính tĩnh và trạng thái động phục vụ mô phỏng. | MVP | Nạp đồ thị đường và dữ liệu địa lý vùng thí điểm; giữ dữ liệu tĩnh tách trạng thái động; **U** cho kích thước vùng/đồ thị; VERIFY-BEFORE-USE. | TST-UNIT-02 | MOD-NET; MOD-GEO; MOD-ING; API-CAT-01; DAT-NET-01…13; DAT-GEO-01…05 | P1-ING-02; P2-SIM-05; P2-NET-01; P2-API-01; P2-DAT-01 |
| REQ-F-08 | World State staging | Hệ thống PHẢI quản lý World State qua staging, snapshot, hash và kiểm tra single-writer theo ownership registry. | MVP | Một chủ ghi cho mỗi trường; commit theo bước; snapshot/hash; kiểm INV-14; **U** cho dung lượng snapshot; VERIFY-BEFORE-USE. | TST-INV-14 | MOD-STATE; ownership.json | P2-SIM-01 |
| REQ-F-09 | Đồng hồ DES | Hệ thống PHẢI điều phối sự kiện rời rạc bằng hàng đợi tất định, bước đồng bộ, checkpoint và rollback. | MVP | DES có khóa ghép; rollback chia đôi Δt tối đa 3 lần; replay; **U** cho giới hạn hàng đợi; VERIFY-BEFORE-USE. | TST-UNIT-10; TST-DET-03 | MOD-CLK; DAT-RUN-02; EVT-RUN-07; EVT-RUN-08 | P2-SIM-03 |
| REQ-F-10 | Nhu cầu OD và PCE | Hệ thống PHẢI tạo nhu cầu OD theo hồ sơ thời gian và cơ cấu phương tiện quy đổi PCE. | MVP | OD demand, profile thời gian, modal share và PCE; nguồn tổng hợp hoặc dữ liệu có giấy phép; ngưỡng/độ phân giải cụ thể **U**; VERIFY-BEFORE-USE. | TST-UNIT-03 | MOD-DEM; MOD-TRF; DAT-DEM-01…05; DAT-TRF-01…05 | P2-NET-02; P2-NET-03; P2-DAT-01; P6-NET-01 |
| REQ-F-11 | Phân bổ giao thông | Hệ thống PHẢI tính phân bổ luồng theo cân bằng Wardrop bằng MSA/Frank–Wolfe. | MVP | Chi phí đường và lưu lượng được cập nhật tới tiêu chí hội tụ; ngưỡng hội tụ phải lấy từ cấu hình/nguồn, hiện **U**; VERIFY-BEFORE-USE. | TST-CONV-03; TST-UNIT-05 | MOD-ASG; DAT-ASG-01…04 | P2-NET-04 |
| REQ-F-12 | Điều khiển tín hiệu | Hệ thống PHẢI mô phỏng kế hoạch tín hiệu cố định và Webster; max-pressure chỉ là lựa chọn được nêu trong phạm vi nguồn. | MVP | Chu kỳ, pha, tỷ lệ xanh và trạng thái tín hiệu; max-pressure không mặc định bật; ngưỡng thời gian/pha **U**; VERIFY-BEFORE-USE. | TST-UNIT-06; TST-MMS-08 | MOD-SIG; DAT-SIG-01…03 | P2-NET-05 |
| REQ-F-13 | Mưa và ngập Flood-lite | Hệ thống PHẢI mô phỏng mưa và dòng chảy/ngập cấp Flood-lite bằng SCS-CN trong phạm vi T1. | MVP | Đầu vào mưa thiết kế/quan trắc; SCS-CN; không hàm ý dự báo thời tiết; ngưỡng hiệu chỉnh cụ thể **U**; VERIFY-BEFORE-USE. | TST-UNIT-07; TST-MMS-04 | MOD-WX; MOD-HYD; DAT-WX-01…02; DAT-HYD-01…05 | P3-DAT-02; P3-WX-01; P3-WX-02; P3-WX-04; P3-QA-01 |
| REQ-F-14 | Tác động ngập lên đường | Hệ thống PHẢI ánh xạ trạng thái nước và điện tới năng lực/tốc độ cạnh đường qua MOD-IMP. | MVP | Cập nhật `cap_factor`, `speed_factor`, trạng thái có thể đi qua; quy tắc hàm tác động cần hiệu chuẩn; **U**; VERIFY-BEFORE-USE. | TST-INT-07; TST-UNIT-08 | MOD-IMP; MOD-NET; DAT-IMP-01…03; EVT-IMP-01; EVT-NET-01…03 | P3-WX-03; P3-WX-04 |
| REQ-F-15 | Biên dịch kịch bản | Hệ thống PHẢI biên dịch định nghĩa kịch bản thành manifest và lịch sự kiện có schema kiểm tra. | MVP | Scenario manifest, event schedule; dữ liệu sau publish bất biến; lỗi schema phải từ chối; **U** cho số lượng sự kiện tối đa; VERIFY-BEFORE-USE. | TST-UNIT-16; TST-INT-08 | MOD-SCN; API-SCN-01…09; DAT-SCN-01…02 | P4-ARC-01; P4-SCN-01; P4-SCN-02; P4-API-01; P4-DAT-01 |
| REQ-F-16 | Lịch sự kiện kịch bản | Hệ thống PHẢI lưu lịch sự kiện kịch bản có thứ tự thời gian và tái lập được theo seed/manifest. | MVP | Sự kiện được xếp theo thời gian mô phỏng; cùng manifest/seed phải replay; **U** cho giới hạn số sự kiện; VERIFY-BEFORE-USE. | TST-UNIT-16; TST-DET-01 | MOD-SCN; MOD-CLK; DAT-SCN-02 | P4-SCN-01 |
| REQ-F-17 | Danh mục can thiệp | Hệ thống PHẢI cung cấp danh mục can thiệp mô phỏng có tham số và điều kiện áp dụng được kiểm schema. | MVP | Can thiệp chỉ tác động nhánh mô phỏng; không gửi lệnh ra tài sản thật; kiểm schema và quyền; **U** cho số lượng loại can thiệp; VERIFY-BEFORE-USE. | TST-UNIT-16; TST-INT-08 | MOD-INT; MOD-SCN; API-SCN-03…06 | P4-SCN-03 |
| REQ-F-18 | Shield can thiệp | Hệ thống PHẢI kiểm tra can thiệp qua shield trước mỗi bước đồng bộ và từ chối hành động vi phạm bất biến. | MVP | P4 dùng năm kiểm tra χ1, χ2, χ3, χ4, χ6; mở rộng G5 có χ5 và χ7; ngưỡng theo từng profile **U**; VERIFY-BEFORE-USE. | TST-UNIT-15; TST-AI-01; TST-INT-08 | MOD-INT; MOD-VAL; MOD-CORTEX | P4-SCN-03 |
| REQ-F-19 | KPI và tổng hợp | Hệ thống PHẢI tính KPI theo run, thời điểm và phân đoạn với phép tổng hợp có truy vết. | MVP | Tính KPI-01…15 theo DAT-MET; hỗ trợ chuỗi thời gian và phân bố; KPI chưa có mục tiêu chuẩn phải mang nhãn U; VERIFY-BEFORE-USE. | TST-UNIT-09; TST-E2E-02 | MOD-MET; DAT-MET-01…03; API-RES-01 | P4-SCN-04; P4-SIM-02; P4-DB-01; P4-API-03 |
| REQ-F-20 | So sánh baseline/alternative | Hệ thống PHẢI cho phép so sánh run baseline với run phương án thay thế bằng cùng hệ quy chiếu KPI. | MVP | So sánh metric, chênh lệch và provenance; không kết luận nhân quả vượt thiết kế; ngưỡng chấp nhận **U**; VERIFY-BEFORE-USE. | TST-E2E-02 | MOD-MET; MOD-REP; API-RES-02 | P4-SCN-05 |
| REQ-F-21 | Replay tất định | Hệ thống PHẢI tái chạy cùng kết quả khi bộ ba code hash, dataset IDs/hash và seed không đổi trên cùng nền tảng. | MVP | Băm trạng thái và kết quả lặp khớp bit trên cùng nền tảng; khác nền tảng theo dung sai riêng **U**; VERIFY-BEFORE-USE. | TST-DET-01; TST-DET-02 | MOD-CLK; MOD-STATE; DAT-RUN-01 | P4-SIM-01; P4-API-02; P4-QA-01 |
| REQ-F-22 | Checkpoint và branch | Hệ thống PHẢI khôi phục run từ checkpoint và tạo nhánh để chạy tiếp với manifest có truy vết. | MVP | Checkpoint-resume khớp chạy liên tục; nhánh giữ parent/run version; thời gian phục hồi **U**; VERIFY-BEFORE-USE. | TST-E2E-04; TST-DET-03 | MOD-CLK; DAT-RUN-02; API-RUN-04…06 | P4-SIM-01; P4-API-02; P4-UI-04 |
| REQ-F-23 | Realtime WebSocket | Hệ thống PHẢI phát delta trạng thái run qua WebSocket có xác thực và giới hạn tốc độ. | MVP | `/ws`, subprotocol `hcos.v1`, Redis Streams fan-out, auth/rate limit; độ trễ/throughput **U**; VERIFY-BEFORE-USE. | TST-INT-06; TST-PERF-05; TST-SEC-03 | MOD-RT; MOD-BUS; API-WS-01; EVT-RUN-03 | P4-API-04 |
| REQ-F-24 | Báo cáo provenance | Hệ thống PHẢI tạo báo cáo run gồm nguồn dữ liệu, giấy phép, hash, phiên bản và cấu hình đã dùng. | MVP | Báo cáo liên kết dataset ID/hash, code hash, seed, cấu hình và kết quả; **U** cho định dạng/kích thước; VERIFY-BEFORE-USE. | TST-E2E-01; TST-INT-05 | MOD-REP; MOD-DSET; API-RES-07; DAT-DST-01 | P4-SCN-05 |
| REQ-F-25 | Ensemble và khoảng tin cậy | Hệ thống PHẢI chạy ensemble trên các seed/tham số để biểu diễn biến thiên kết quả bằng khoảng tin cậy. | G2 | Lưu số mẫu, trung bình, sai số và CI; số mẫu/tỷ lệ CI mục tiêu **U**; VERIFY-BEFORE-USE. | TST-CONV-04; TST-VAL-06 | MOD-UQ; MOD-MET; DAT-MET-02 | P5-UQ-02; P5-API-01 |
| REQ-F-26 | Phân tích độ nhạy | Hệ thống PHẢI hỗ trợ phân tích độ nhạy Morris/Sobol cho bộ tham số được chọn. | G2 | Lưu chỉ số độ nhạy và cấu hình lấy mẫu; ngưỡng số lần chạy/độ ổn định **U**; VERIFY-BEFORE-USE. | TST-VAL-05 | MOD-UQ; MOD-OPT; DAT-PRM-* | P5-UQ-03; P5-API-01 |
| REQ-F-27 | Tối ưu can thiệp | Hệ thống PHẢI tối ưu phương án can thiệp đa mục tiêu bằng ε-constraint/NSGA-II trong phạm vi mô hình. | G2 | Tạo tập Pareto và lưu ràng buộc/seed; giới hạn thời gian và số cá thể **U**; VERIFY-BEFORE-USE. | TST-UNIT-18; TST-MMS-05 | MOD-OPT; MOD-INT; API-RES-07 | P5-UQ-04; P5-API-01 |
| REQ-F-28 | So sánh hành vi hệ thống | Hệ thống PHẢI hỗ trợ phân tích UE/SO, PoA, Braess/Pigou và trò chơi được liệt kê trong mô hình. | G2 | Kết quả được gắn mô hình/giả định; MFG/Shapley tùy chọn và mặc định tắt; **U** cho tiêu chí hội tụ từng mô hình; VERIFY-BEFORE-USE. | TST-MMS-05; TST-MMS-06 | MOD-ASG; MOD-GAME; MOD-UQ | P5-UQ-05 |
| REQ-F-29 | Mô phỏng metro | Hệ thống PHẢI mô phỏng headway, dwell, hàng đợi sân ga và gián đoạn metro bằng dữ liệu tổng hợp/được phép. | G2 | Theo dõi hành khách, tải tàu và hàng đợi; không dùng dữ liệu cá nhân; dung lượng/ngưỡng đông **U**; VERIFY-BEFORE-USE. | TST-UNIT-17; TST-MMS-07 | MOD-MTR; MOD-POP; DAT-MTR-01…06 | P6-NET-02; P6-NET-03 |
| REQ-F-30 | Tách tập hiệu chuẩn/kiểm định | Hệ thống PHẢI lưu tách biệt bộ dữ liệu hiệu chuẩn và bộ kiểm định, kèm hash và giấy phép. | G2 | Tập kiểm định không rò rỉ vào hiệu chuẩn; mỗi tập có provenance/hash/license; kích thước mẫu tối thiểu **U**; VERIFY-BEFORE-USE. | TST-VAL-01; TST-INT-05 | MOD-VAL; MOD-DSET; DAT-DST-01 | P1-SIM-02; P6-DAT-01; P6-ING-01; P6-UQ-01; P6-API-01; P6-QA-01 |

### 3.2 REQ-F-31…59


| ID | Tên ngắn | Yêu cầu | Phạm vi | Ngưỡng nghiệm thu | Kiểm thử | Truy vết | Task |
| --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-F-31 | Hiệu chuẩn từ quan trắc | Hệ thống PHẢI tiếp nhận quan trắc lưu lượng/tốc độ đường, điểm/mực nước ngập và lượng khách metro để hiệu chuẩn mô hình. | G2 | Phân tách tập fit và hold-out; giữ nguồn, license, timestamp và hash; dung lượng mẫu tối thiểu **U**; VERIFY-BEFORE-USE. | TST-VAL-02; TST-VAL-01 | MOD-VAL; MOD-DSET; DAT-OBS-01…06 | P6-DAT-01; P6-SIM-01; P6-SIM-02; P6-UI-01; P6-QA-01; P9-DAT-01 |
| REQ-F-32 | LLM chuyển ngôn ngữ thành scenario | Hệ thống PHẢI giới hạn LLM adapter ở chuyển yêu cầu thành bản nháp scenario qua validator và xác nhận của con người. | G3 | Giới hạn độ dài/ký tự; lọc PII; provider allowlist; không side-effect tool; chống prompt injection; **U** cho hạn mức đầu vào; VERIFY-BEFORE-USE. | TST-AI-04; TST-AI-05 | MOD-LLM; MOD-SCN; API-SCN-01…09 | P7-AI-02; P7-AI-09; P7-API-01 |
| REQ-F-33 | Cortex đề xuất hành động | Hệ thống PHẢI giới hạn Cortex ở đề xuất tập hành động được gate, không tự vượt shield. | G3 | Đồ thị controller; hành động thuộc safe action set; timeout fallback tất định; **U** cho timeout; VERIFY-BEFORE-USE. | TST-AI-01; TST-AI-02 | MOD-CORTEX; MOD-INT; MOD-VAL | P7-AI-03; P7-AI-04; P7-AI-05; P7-AI-06; P7-AI-07; P7-AI-08; P7-UI-01 |
| REQ-F-34 | Council hiển thị khuyến nghị | Hệ thống PHẢI hiển thị lý do, chứng cứ, độ tin cậy và miền tự chủ của khuyến nghị cho người dùng có quyền. | G3 | UI phân biệt đề xuất với quyết định; hiển thị evidence/confidence/autonomy range; **U** cho ngưỡng confidence; VERIFY-BEFORE-USE. | TST-AI-07; TST-E2E-08 | MOD-COUNCIL; MOD-UIOS; API-CRT-01…03 | P7-AI-10; P7-AI-11; P7-UI-01 |
| REQ-F-35 | Cổng bất biến từng bước | Hệ thống PHẢI đánh giá các bất biến tại mỗi bước đồng bộ và rollback khi vi phạm. | MVP | Không commit trạng thái vi phạm; trả mã E-VAL; kiểm bất biến trước/sau commit; **U** cho timeout kiểm; VERIFY-BEFORE-USE. | TST-INV-01; TST-INV-14 | MOD-VAL; MOD-STATE; MOD-CLK | P2-SIM-06 |
| REQ-F-36 | Điểm tin cậy và OOD | Hệ thống PHẢI tính điểm tin cậy theo thành phần yếu nhất và đánh dấu ngoài miền bằng Mahalanobis/NIS/CUSUM/conformal hoặc ACI theo cấu hình. | G3 | Hiển thị thành phần chi phối và OOD; ngưỡng/hiệu chuẩn **U**; VERIFY-BEFORE-USE. | TST-VAL-07; TST-E2E-08 | MOD-VAL; MOD-UQ; DAT-VAL-01…03 | P7-SIM-01 |
| REQ-F-37 | Web OS shell | Hệ thống PHẢI cung cấp Web OS shell, window manager, app launcher và ứng dụng elevator ở T0. | MVP | T0 shell/elevator hoạt động khi G0 đạt; kiểm luồng đăng nhập và mở ứng dụng; **U** cho thời gian render; VERIFY-BEFORE-USE. | TST-E2E-05 | MOD-UIOS; MOD-API | P1-UI-03 |
| REQ-F-38 | Bản đồ động | Hệ thống PHẢI trực quan hóa ùn tắc và ngập động trên bản đồ 2D theo trạng thái run. | MVP | Lớp đường/ngập liên kết timestamp và run; sai lệch render dữ liệu **U**; VERIFY-BEFORE-USE. | TST-E2E-03 | MOD-UIMAP; MOD-TRF; MOD-HYD | P2-UI-01; P3-UI-01; P4-UI-03; P10-UI-01 |
| REQ-F-39 | Trình biên tập scenario | Hệ thống PHẢI cho phép tạo và sửa scenario/intervention qua biểu mẫu có schema validation. | MVP | Từ chối payload không hợp lệ; preview manifest trước publish; **U** cho số trường/giới hạn payload; VERIFY-BEFORE-USE. | TST-E2E-02; TST-UNIT-16 | MOD-UISCN; MOD-SCN | P4-UI-01 |
| REQ-F-40 | Dashboard KPI | Hệ thống PHẢI hiển thị KPI, baseline/alternative và dải bất định của run. | MVP | Có đối chiếu cùng KPI và fan chart/CI; đánh dấu U và validity domain; **U** cho refresh latency; VERIFY-BEFORE-USE. | TST-E2E-02; TST-E2E-08 | MOD-UIDASH; MOD-MET; API-RES-01…02 | P4-UI-02; P5-UI-01 |
| REQ-F-41 | Spike trực quan 3D | Hệ thống PHẢI có spike đánh giá khả năng hiển thị DEM và 30.000 cạnh ở tối thiểu 30 FPS trước khi chốt 3D. | P8 (sau G1; chạy song song P5…P7) | 30.000 cạnh và ≥30 FPS là tiêu chí spike cần đo; máy tham chiếu/điều kiện đo **U**; VERIFY-BEFORE-USE. | TST-E2E-09; TST-PERF-08 | MOD-UI3D; MOD-GEO | P8-UI-01; P8-UI-02; P8-UI-03; P8-QA-01 |
| REQ-F-42 | Citizen report | Hệ thống PHẢI hỗ trợ citizen report có tối thiểu thông tin, consent, TTL và cơ chế xóa qua API ingest. | G4 | Không thu thập PII vượt phạm vi; TTL và lưới 100 m là U; verify consent/TTL/delete end-to-end; VERIFY-BEFORE-USE. | TST-E2E-06; TST-SEC-06 | MOD-ING; API-ING-04; DAT-OBS-07 | P9-ING-01; P9-UI-01 |
| REQ-F-43 | Ops console | Hệ thống PHẢI hiển thị trạng thái service, queue, DLQ, audit và feature flags cho vai trò vận hành được phép. | MVP | Chỉ role được cấp quyền; thông tin queue/service/audit có thể kiểm chứng; **U** cho chu kỳ refresh; VERIFY-BEFORE-USE. | TST-INT-09; TST-E2E-07 | MOD-UIOPS; MOD-API | P1-API-02; P1-UI-04 |
| REQ-F-44 | Tier-2 đa ngành tùy chọn | Hệ thống PHẢI giữ các mô hình power, air, diffusive-wave flood, DA và MPC trong gói Tier-2 tùy chọn. | Tùy chọn (P10) | Chỉ bật theo cấu hình Tier-2; xác minh qua năm ca TST-VAL-08; các ngân sách tài nguyên **U**; VERIFY-BEFORE-USE. | TST-VAL-08 | MOD-PWR; MOD-AIR; MOD-DA; MOD-HYD; MOD-OPT | P10-AIR-01; P10-DAT-01; P10-PWR-01; P10-PWR-02; P10-AIR-02; P10-WX-01; P10-UQ-01; P10-UQ-02; P10-UI-01; P10-QA-01 |
| REQ-F-45 | Khung Sector Pack | Hệ thống PHẢI cung cấp khung Sector Pack để thêm mô-đun ngành có manifest/hợp đồng và truy vết. | G5 | Gói được đăng ký theo hợp đồng; mọi dependency khai báo; chi tiết KPI/cổng theo pack **U**; VERIFY-BEFORE-USE. | TST-SPF-01 | khung SPF; MOD-DSET; MOD-API | P11-DOC-01; P11-ARC-01; P11-SPF-01; P11-SPF-02; P11-SPF-03; P11-SPF-04; P11-SPF-05; P11-SPF-06; P11-API-01; P11-QA-01 |
| REQ-F-46 | Gói hiểm họa HAZ | Hệ thống PHẢI biểu diễn hiểm họa theo gói HAZ và truyền dependency theo hợp đồng Sector Pack. | G5 | Sự kiện/hazard chỉ là đầu vào mô phỏng; schema pack và golden test; **U** cho độ phân giải; VERIFY-BEFORE-USE. | TST-HAZ-01 | MOD-HAZ; khung SPF | P11-ARC-01; P11-HAZ-01; P11-HAZ-02; P11-HAZ-03; P11-HAZ-04; P11-HAZ-05; P11-HAZ-06; P11-API-01; P11-QA-01 |
| REQ-F-47 | Gói tổn thương VUL | Hệ thống PHẢI ước lượng tổn thương hạ tầng từ fragility và dữ liệu tổng hợp/nguồn mở, giới hạn kết quả cho ROLE-PLANNER trở lên. | G5 | Không công bố kết quả cho role thấp hơn ROLE-PLANNER; thiếu dữ liệu phải suy giảm bậc và gắn nhãn; **U** cho ngưỡng; VERIFY-BEFORE-USE. | TST-VUL-04; TST-INT-07 | MOD-VUL; MOD-IMP; khung SPF | P11-VUL-01; P11-VUL-02; P11-VUL-03; P11-VUL-04; P11-VUL-05; P11-QA-01 |
| REQ-F-48 | Gói nước WTR | Hệ thống PHẢI mô phỏng dịch vụ nước theo Sector Pack trong phạm vi dữ liệu và hợp đồng được khai báo. | G5 | Có dependency, buffer và kết quả service; chỉ dùng dữ liệu được phép; ngưỡng service floor **U**; VERIFY-BEFORE-USE. | TST-WTR-01 | MOD-WTR; khung SPF | P11-WTR-01; P11-WTR-02; P11-WTR-03; P11-WTR-04; P11-WTR-05; P11-QA-01 |
| REQ-F-49 | Gói điện mở rộng PWR-X | Hệ thống PHẢI mô phỏng điện mở rộng bằng dữ liệu tổng hợp hoặc nguồn mở, không dùng dữ liệu nhạy cảm vận hành. | G5 | DC power flow/N-1 theo Tier-2; các gói tích hợp chỉ dùng aggregate/open theo ADR-050; **U** cho độ phân giải; VERIFY-BEFORE-USE. | TST-VAL-08; TST-SPF-02 | MOD-PWR; khung SPF | P11-PWR-01; P11-PWR-02; P11-QA-01 |
| REQ-F-50 | Gói viễn thông TEL | Hệ thống PHẢI mô phỏng phụ thuộc viễn thông như một Sector Pack có ranh giới dữ liệu và hợp đồng. | G5 | Chỉ topology/khả năng tổng hợp được phép; liên kết phụ thuộc và suy giảm; **U** cho chỉ số dịch vụ; VERIFY-BEFORE-USE. | TST-TEL-01 | MOD-TEL; khung SPF | P11-TEL-01; P11-TEL-02; P11-QA-01 |
| REQ-F-51 | Gói y tế HLT | Hệ thống PHẢI mô phỏng năng lực y tế ở mức tổng hợp, không tiếp nhận dữ liệu bệnh nhân. | G5 | Chỉ aggregate capacity; không bệnh án/PII; kiểm tra service floor theo profile; **U** cho ngưỡng; VERIFY-BEFORE-USE. | TST-HLT-01 | MOD-HLT; khung SPF; MOD-POP | P12-HLT-01; P12-HLT-02; P12-HLT-03; P12-HLT-04; P12-QA-01 |
| REQ-F-52 | Gói kinh tế ECO | Hệ thống PHẢI biểu diễn tác động kinh tế theo nhãn tư vấn/kịch bản, không tuyên bố dự báo GDP. | G5 | Kết quả gắn nhãn consultancy; không trình bày là forecast GDP; **U** cho hệ số tác động; VERIFY-BEFORE-USE. | TST-ECO-04; TST-ECO-05; TST-ECO-06 | MOD-ECO; khung SPF | P12-ECO-01; P12-ECO-02; P12-ECO-03; P12-QA-01 |
| REQ-F-53 | Gói hàng thiết yếu SUP | Hệ thống PHẢI mô phỏng khan hiếm, tồn kho và ưu tiên phân phối hàng thiết yếu trong kịch bản. | G5 | Đầu vào/tồn kho/ưu tiên được truy nguồn; kết quả không hàm ý dữ liệu tồn kho thật nếu chưa có nguồn; **U** cho service floor; VERIFY-BEFORE-USE. | TST-SUP-01 | MOD-SUP; khung SPF | P12-SUP-01; P12-SUP-02; P12-SUP-03; P12-QA-01 |
| REQ-F-54 | Gói cứu hộ EMG | Hệ thống PHẢI mô phỏng sơ tán và nơi trú ẩn theo năng lực/tuyến đường giả lập. | G5 | Kết quả theo sức chứa và accessibility đã khai báo; không tự điều động ngoài mô phỏng; **U** cho ngưỡng; VERIFY-BEFORE-USE. | TST-EMG-01 | MOD-EMG; khung SPF; MOD-NET | P12-EMG-01; P12-EMG-02; P12-EMG-03; P12-EMG-04; P12-QA-01 |
| REQ-F-55 | Gói stress / sự kiện hiếm | Hệ thống PHẢI chạy sự kiện stress như kịch bản giả định, không gán xác suất dự báo cho black-swan. | G5 | STRESS phải gắn nhãn scenario; không công bố xác suất tuyệt đối; giới hạn campaign **U**; VERIFY-BEFORE-USE. | TST-STR-01; TST-STR-06 | MOD-STR; khung SPF | P13-DOC-01; P13-DAT-01; P13-DAT-02; P13-ARC-01; P13-STR-01; P13-STR-02; P13-STR-03; P13-STR-04; P13-STR-05; P13-STR-06; P13-STR-07; P13-API-01; P13-UI-01; P13-SEC-01; P13-OBS-01; P13-QA-01; P13-QA-03 |
| REQ-F-56 | Cortex đa ngành | Hệ thống PHẢI giới hạn Cortex đa ngành ở safe action set và shield G5, với con người quyết định cuối. | G5 | G5 mở rộng shield lên bảy kiểm tra χ1–χ7; mọi hành động qua service floors; timeout fallback tất định; **U** cho thời gian; VERIFY-BEFORE-USE. | TST-AI-01; TST-AI-08 | MOD-CORTEX; MOD-INT; khung SPF | P11-AI-01; P12-AI-01; P13-AI-01; P13-QA-02 |
| REQ-F-57 | UI phụ thuộc liên ngành | Hệ thống PHẢI hiển thị dependency, buffer, hazard, kết quả và quyền truy cập phù hợp cho từng Sector Pack. | G5 | Chỉ hiện dữ liệu theo quyền; uncertainty/validity domain; **U** cho ngưỡng hiển thị; VERIFY-BEFORE-USE. | TST-E2E-03; TST-E2E-07; TST-E2E-08; TST-SEC-01 | MOD-UIMAP; MOD-UIDASH; khung SPF | P11-UI-01; P12-UI-01; P13-UI-01 |
| REQ-F-58 | Provenance dữ liệu ngành | Hệ thống PHẢI lưu nguồn, giấy phép, provenance và giá trị/hash cho dữ liệu ngành, chỉ chấp nhận dữ liệu aggregate/open theo policy. | G5 | Không PII; license gate; hash/source bắt buộc; từ chối dữ liệu thiếu provenance; **U** cho retention; VERIFY-BEFORE-USE. | TST-INT-05; TST-DOC-03 | MOD-DSET; MOD-ING; DAT-DST-01 | P11-VUL-01; P11-VUL-05; P11-WTR-01; P11-TEL-01; P11-API-01; P11-UI-01; P11-SEC-01; P12-HLT-01; P12-SUP-01; P12-EMG-01; P12-SEC-01; P13-DAT-01; P13-DAT-02; P13-API-01; P13-SEC-01 |
| REQ-F-59 | KPI đa ngành | Hệ thống PHẢI tính KPI-16…25 đa ngành kèm service floors và độ bất định. | G5 | KPI có nguồn, đơn vị, uncertainty và profile; mục tiêu cụ thể **U** cho tới khi chốt pack; VERIFY-BEFORE-USE. | TST-GOLD-05; TST-E2E-08 | MOD-MET; khung SPF; MOD-VAL | P11-SPF-04; P11-PWR-02; P11-SCN-01; P12-ECO-03; P12-SUP-03; P12-EMG-02; P12-EMG-03; P12-SCN-01; P13-SCN-01; P13-QA-03 |

## 4. Yêu cầu phi chức năng (REQ-N)

### REQ-N-01…15

| ID | Loại | Yêu cầu | Chỉ số và ngưỡng | Kiểm thử | Nơi kiến trúc đáp ứng | Cổng |
| --- | --- | --- | --- | --- | --- | --- |
| REQ-N-01 | tái lập | Hệ thống PHẢI cho kết quả run tái lập khi code hash, dataset ID/hash và seed giống nhau trên cùng nền tảng. | Cùng bộ ba phiên bản: băm trạng thái/kết quả **bit-đúng** trên cùng nền tảng; khác nền tảng theo ε_det **U**; VERIFY-BEFORE-USE. | TST-DET-01; TST-DET-05 | [01 §11.7]; [01 §13.2] | G1 |
| REQ-N-02 | hiệu năng | Hệ thống PHẢI đạt tốc độ mô phỏng tham chiếu RTF tối thiểu theo profile hiệu năng đã định nghĩa. | RTF ≥10 trong điều kiện tham chiếu của nguồn; máy ASM-10 và cấu hình đo **U**; VERIFY-BEFORE-USE. | TST-PERF-02 | [01 §12.1–§12.2] | G2 |
| REQ-N-03 | hiệu năng | Hệ thống PHẢI đo p95 độ trễ API và cảnh báo khi vượt ngân sách hiệu năng. | p95 API: mục tiêu số **U**; ngưỡng tách svc-rt là vượt ≥3 ngày liên tiếp và CPU svc-api >70%; VERIFY-BEFORE-USE cho ngân sách p95. | TST-PERF-04 | [01 §12.7] | G0 |
| REQ-N-04 | hiệu năng | Hệ thống PHẢI đo độ trễ và throughput event bus/WebSocket theo benchmark. | Độ trễ/throughput mục tiêu **U**; VERIFY-BEFORE-USE. | TST-PERF-05 | [01 §7]; [01 §8.3] | G1 |
| REQ-N-05 | khả dụng | Hệ thống PHẢI xử lý lỗi hạ tầng bằng retry/rollback/checkpoint hoặc dừng sạch có mã lỗi. | Phục hồi Redis/Mongo/MySQL/worker/Cortex; SLO phục hồi không có số trong nguồn (**U**); VERIFY-BEFORE-USE. | TST-INT-11 | [01 §11.3] | G0 |
| REQ-N-06 | bảo mật | Hệ thống PHẢI đạt tiêu chí bảo mật ASVS L2 trước khi mở Living Lab. | ASVS L2; phạm vi kiểm thử bảo mật đầy đủ; các ngưỡng khác **U**; VERIFY-BEFORE-USE. | TST-SEC-01…09 | [01 §11.1] | G4 |
| REQ-N-07 | riêng tư | Hệ thống PHẢI không thu thập dữ liệu cá nhân thật trong MVP và chỉ xử lý dữ liệu citizen report có consent/TTL theo gate. | MVP: 0 bản ghi PII thật; TST-E2E-06 là chính, TST-SEC-06/TST-INT-05 là phụ; TTL/lưới chi tiết **U**; VERIFY-BEFORE-USE. | TST-E2E-06; TST-SEC-06; TST-INT-05 | [01 §11.2] | G4 |
| REQ-N-08 | bảo mật | Hệ thống PHẢI chỉ ingest dữ liệu có nguồn, giấy phép và provenance hợp lệ. | 100% dataset nạp có source/license/hash; tỷ lệ cho phép 100% là yêu cầu kiểm soát; EV-027/029 phải được đối chiếu khi dùng; VERIFY-BEFORE-USE. | TST-INT-05 | [01 §6.5]; [01 §11.2] | G0 |
| REQ-N-09 | quan sát | Hệ thống PHẢI cung cấp metrics, log và trace_id xuyên module để truy vết một run. | Có /metrics và trace_id liên kết; số cardinality/retention **U**; VERIFY-BEFORE-USE. | TST-PERF-09 | [01 §8]; [01 §13.2] | G0 |
| REQ-N-10 | vận hành | Hệ thống PHẢI khóa phiên bản dependency/container bằng lockfile và digest, không dùng tag latest. | Không dùng `latest`; mọi dependency/container có pin/digest; tỷ lệ pin 100%; VERIFY-BEFORE-USE. | TST-DOC-04 | [01 §11.6]; [CODING_STANDARDS] | G0 |
| REQ-N-11 | khả dụng | Hệ thống PHẢI triển khai Compose với ba network tách biệt và health/ready check, không đưa DB ra mạng front. | 3 network `net_front`, `net_back`, `net_data`; DB không ở front; compose smoke **U** về thời gian ≤180 s; VERIFY-BEFORE-USE. | TST-INT-10 | [01 §6]; [01 §11.3] | G0 |
| REQ-N-12 | vận hành | Hệ thống PHẢI định nghĩa contract-first cho HTTP, event và module I/O bằng schema máy đọc. | OpenAPI + JSON Schema + ownership.json; mọi biên có schema; số hợp đồng theo phiên bản **U**; VERIFY-BEFORE-USE. | TST-CON-01; TST-CON-03 | [01 §3.4]; [01 §8] | G0 |
| REQ-N-13 | tái lập | Hệ thống PHẢI xác minh SHA-256 manifest khi nạp và mount volume chỉ đọc cho bên không sở hữu dữ liệu. | 100% artifact/dataset có hash được xác minh; non-owner volume ro; VERIFY-BEFORE-USE. | TST-INT-05 | [01 §11.1] | G0 |
| REQ-N-14 | trung thực | Hệ thống PHẢI công bố phương pháp validation, nguồn dữ liệu và dung sai theo từng miền mô hình. | GEH/RMSE/wMAPE; NSE/PBIAS/RSR/POD/FAR/CSI; ngưỡng tổng hợp cụ thể ngoài các gate đã nêu là **U**; VERIFY-BEFORE-USE. | TST-VAL-01…08; TST-CONV-* | [01 §13.2]; [09] | G2 |
| REQ-N-15 | vận hành | Hệ thống PHẢI chạy bộ kiểm thử bất biến trước khi cho phép commit trạng thái mô phỏng. | Không commit khi invariant đỏ; toàn bộ invariant bắt buộc xanh tại gate tương ứng; VERIFY-BEFORE-USE. | TST-INV-01…20 | [01 §3.2]; [01 §13.2] | G1 |




### REQ-N-16…24

| ID | Loại | Yêu cầu | Chỉ số và ngưỡng | Kiểm thử | Nơi kiến trúc đáp ứng | Cổng |
| --- | --- | --- | --- | --- | --- | --- |
| REQ-N-16 | mở rộng | Hệ thống PHẢI đo hiệu suất tăng worker trên cùng máy và giữ kiến trúc đa máy ngoài MVP. | Hiệu suất ≥0,7 tới 4 workers; trên 4 workers không thuộc MVP; VERIFY-BEFORE-USE cho cấu hình đo. | TST-PERF-06 | [01 §12.5] | G2 |
| REQ-N-17 | hiệu năng | Hệ thống PHẢI giới hạn RAM cho mỗi run và dừng an toàn kèm checkpoint khi vượt ngân sách. | RAM ≤4 GB/run; dừng an toàn với checkpoint; E-SIM-007; VERIFY-BEFORE-USE về máy đo. | TST-PERF-03 | [01 §12.6] | G1 |
| REQ-N-18 | i18n/truy cập | Hệ thống PHẢI hỗ trợ giao diện tiếng Việt và tiếng Anh cùng định dạng địa phương phù hợp. | VI/EN; kiểm thử i18n và accessibility; thư viện/tiêu chí chi tiết **U**; VERIFY-BEFORE-USE. | TST-E2E-07 | [01 §9]; [01 §13.2] | G1 |
| REQ-N-19 | vận hành | Hệ thống PHẢI dùng đơn vị SI, UTC khi lưu, EPSG:4326 khi trao đổi và EPSG:32648 khi tính toán. | SI; UTC; EPSG:4326; EPSG:32648; mọi trường có hậu tố đơn vị; VERIFY-BEFORE-USE. | TST-CON-05 | [01 §1.4]; [CODING_STANDARDS §2.1–§2.2] | G0 |
| REQ-N-20 | tái lập | Hệ thống PHẢI hỗ trợ checkpoint/replay với cùng version triple và giữ tương đương run liên tục. | Cùng nền tảng: bit-đúng; khác nền tảng theo ε_det **U**; VERIFY-BEFORE-USE. | TST-DET-03 | [01 §11.7] | G1 |
| REQ-N-21 | bảo mật | Hệ thống PHẢI giữ LLM ngoài vòng điều khiển và chỉ cho Cortex đề xuất safe action qua shield. | LLM không có side-effect tool; shield chặn toàn bộ ca unsafe trong adversarial set (100% bộ ca); timeout fallback tất định; VERIFY-BEFORE-USE. | TST-AI-02; TST-AI-04; TST-AI-05 | [01 §10]; [01 §11.2] | G3 |
| REQ-N-22 | quan sát | Hệ thống PHẢI lưu provenance/audit cho run, scenario, quyết định can thiệp và báo cáo. | Có nguồn, hash, seed, version triple và dấu vết thay đổi; retention **U**; VERIFY-BEFORE-USE. | TST-E2E-01 | [01 §8]; [01 §11.1] | G1 |
| REQ-N-23 | trung thực | Hệ thống PHẢI hiển thị uncertainty, confidence interval, validity domain và không khẳng định độ chính xác tuyệt đối. | Không hiển thị tuyên bố 100%; biểu diễn CI/uncertainty khi có; ngưỡng confidence **U**; VERIFY-BEFORE-USE. | TST-E2E-08 | [01 §10]; [01 §12] | G1 |
| REQ-N-24 | vận hành | Hệ thống PHẢI lint ID, cross-reference, kế hoạch và bảng bảo toàn tri thức trước khi ghép tài liệu. | ID-lint/plan-lint/knowledge table phải chạy; số lỗi nghiêm trọng 0 khi đóng gói; VERIFY-BEFORE-USE. | TST-DOC-01; TST-DOC-02; TST-DOC-03 | [01 §13.2]; [PLAN] | G0 |

## 5. Danh sách “không xây” (NB)

### NB-01…20

| ID | Điều KHÔNG xây | Lý do | Điều kiện mở lại | Tham chiếu |
| --- | --- | --- | --- | --- |
| NB-01 | Không xây Tier-3: cảng, logistics, hàng không, bệnh viện và vệ tinh. | Không thuộc kế hoạch v1; ADR-034 xác định là ngoài phạm vi. | Chỉ mở qua change request và ADR có phạm vi, dữ liệu, ngân sách, kiểm thử, owner và gate riêng. | [01 §1.2]; ADR-034 |
| NB-02 | Không điều khiển trực tiếp tài sản đô thị thật. | Hanoi City OS là công cụ mô phỏng/hỗ trợ quyết định; thao tác chỉ trên nhánh mô phỏng. | Chỉ xem xét tích hợp đọc/ghi khi có quyết định pháp lý, an toàn và thay đổi kiến trúc riêng; không mặc định mở điều khiển. | [01 §1.2]; [01 §10] |
| NB-03 | Không dùng dữ liệu cá nhân thật trong MVP. | Dân số tổng hợp; giảm rủi ro riêng tư và pháp lý. | Chỉ mở khi có legal review, DPIA, consent, TTL, mục đích và gate G4 riêng theo change request. | [01 §11.2]; ADR-029 |
| NB-04 | Không tuyên bố độ chính xác 100%. | Mô hình là hỗ trợ quyết định, có sai số và miền hiệu lực. | Không có điều kiện mở lại để tuyên bố tuyệt đối; mọi thay đổi cách diễn giải phải có chứng cứ validation và review. | [01 §1.2]; [01 §10] |
| NB-05 | Không mô phỏng vi mô toàn thành phố. | MVP dùng CTM vĩ mô; IDM ở focus zone; không triển khai mesoscopic/ghép tỷ lệ tự động. | Chỉ mở qua change request sau benchmark, dữ liệu, validation và phân tích tài nguyên. | [01 §1.2]; [02 §3] |
| NB-06 | Không đưa LLM vào vòng điều khiển hoặc tự sửa cấu trúc mô hình. | LLM chỉ làm adapter/diễn giải ngoài loop; Cortex và shield chịu ràng buộc an toàn. | Chỉ xem xét qua ADR/CR, đánh giá threat model, test đối kháng và phê chuẩn R-HUM. | [01 §1.2]; [01 §10] |
| NB-07 | Không mô phỏng AC power flow hoặc toàn bộ lưới phân phối. | Tier-2 chỉ nêu DC transmission flow; tránh phóng đại độ chính xác điện lực. | Mở lại qua CR với mô hình, dữ liệu nguồn mở/được phép và bộ kiểm định độc lập. | [01 §1.2]; ADR-050 |
| NB-08 | Không nhận luồng cảm biến hoặc dữ liệu sống vào một run đang chạy trong MVP. | Run là tất định và tái lập (ADR-042); luồng sống phá tính tái lập; dữ liệu đi qua đường ống nhập trước khi chạy. | Chỉ mở qua CR và ADR có thiết kế đường nhập sống tách khỏi trạng thái run (không phá ADR-042) và bộ kiểm tất định. | thiết kế mới (chờ R-HUM); ADR-042; NB-13 |
| NB-09 | Không triển khai Kubernetes, đa vùng hoặc tự co giãn trong v1. | Docker Compose là đích triển khai (ADR-033); điều phối cụm chỉ xét khi có nhu cầu đo được. | Chỉ mở khi benchmark cho thấy một máy không đáp ứng REQ-N và có ADR thay thế ADR-033. | thiết kế mới (chờ R-HUM); ADR-033; [01 §4.3] |
| NB-10 | Không huấn luyện hoặc tinh chỉnh mô hình ngôn ngữ lớn trong dự án. | Cortex dùng mô hình nhỏ kiểm được; LLM chỉ là adapter ngoài vòng điều khiển (NB-06, ADR-021). | Chỉ mở qua ADR có dữ liệu huấn luyện hợp lệ, đánh giá an toàn và ngân sách tính. | thiết kế mới (chờ R-HUM); NB-06; ADR-021 |
| NB-11 | Không xây ứng dụng di động gốc, thực tế tăng cường hoặc thực tế ảo; giao diện chỉ là web. | Phạm vi giao diện là Web OS, bản đồ 2D, cảnh 3D và bảng điều khiển vận hành (REQ-F-37…41). | Chỉ mở qua CR có yêu cầu người dùng, ngân sách và cổng riêng. | thiết kế mới (chờ R-HUM); REQ-F-37; REQ-F-41 |
| NB-12 | Không dùng dữ liệu có giấy phép thương mại hoặc chưa rõ giấy phép, và không phân phối lại dữ liệu nguồn. | Mọi nguồn qua cổng allowlist và giấy phép ở ingest; hồ sơ nguồn lưu trong DAT-DST-01. | Chỉ mở khi có hợp đồng cấp phép bằng văn bản và ADR cập nhật cổng allowlist. | thiết kế mới (chờ R-HUM); ADR-013; ADR-030; TST-INT-05 |
| NB-13 | Không triển khai data assimilation thời gian thực trong MVP. | DA thuộc Tier-2 tùy chọn P10. | Mở qua CR khi có pipeline, quan trắc, validation và gate T2. | [01 §1.2]; REQ-F-44 |
| NB-14 | Không cung cấp dự báo/nowcast mưa. | Đầu vào là mưa thiết kế hoặc quan trắc; không phải dự báo khí tượng. | Mở qua CR khi có nguồn forecast có license, kiểm định và owner rõ ràng. | [01 §1.2]; [02 §7] |
| NB-15 | Không phát cảnh báo chính thức hoặc khuyến nghị chính sách có thẩm quyền. | Đầu ra chỉ là mô phỏng/tư vấn, không thay thế cơ quan có thẩm quyền. | Chỉ xem xét thay đổi nhãn/chức năng sau legal review và governance riêng. | [01 §1.2] |
| NB-16 | Không mô phỏng khuếch tán khí quyển bằng CFD hoặc hóa học khí quyển chi tiết. | MOD-AIR dùng plume Gauss và hóa học tối thiểu NO–NO₂–O₃ ở Tier-2; CFD vượt ngân sách tính và dữ liệu. | Chỉ mở qua CR khi có nguồn phát thải và khí tượng chi tiết, ngân sách tính và bộ kiểm định. | thiết kế mới (chờ R-HUM); [02 §10.1] |
| NB-17 | Không dùng dữ liệu hạ tầng nhạy cảm; chỉ dữ liệu mở/tổng hợp và kết quả vulnerability giới hạn ROLE-PLANNER+. | Bảo vệ dữ liệu hạ tầng và ngăn truy cập ngoài thẩm quyền. | Mở rộng phạm vi dữ liệu chỉ qua ADR/CR, legal/security review và kiểm soát role. | ADR-050; [01 §11.2] |
| NB-18 | Không dự báo sự kiện stress/black-swan và không gán xác suất tuyệt đối. | Stress là kịch bản giả định để kiểm tra sức chịu đựng. | Chỉ thay đổi khi có mô hình xác suất, nguồn dữ liệu, hiệu chuẩn và quy trình validation riêng; CR bắt buộc. | [01 §1.2]; [20 §10] |
| NB-19 | Không mô phỏng lâm sàng chi tiết và không dự báo dịch bệnh có thẩm quyền; gói y tế chỉ là mô hình khoang và năng lực. | HLT dùng để kiểm sức chịu đựng hệ thống y tế (INV-17), không thay thế cơ quan y tế (NB-15). | Chỉ mở qua CR có cố vấn chuyên môn y tế, dữ liệu được phép và kiểm định riêng. | thiết kế mới (chờ R-HUM); ADR-044…052; NB-15; [20 §6] |
| NB-20 | Không có vòng phản hồi điều khiển tài sản thật; hành động chỉ chạy trong nhánh mô phỏng. | Ranh giới an toàn: tác động thực tế chỉ do con người và dữ liệu phiên bản hóa nhập vào. | Không có mở lại tự động; chỉ xem xét qua CR cấp hệ thống và review pháp lý/an toàn riêng. | [01 §1.2]; [01 §10] |

## 6. Chỉ số KPI

Các KPI mô tả tác động mô phỏng, không tự động trở thành mục tiêu tối ưu. Mọi KPI phải giữ đơn vị, phạm vi OD/phân đoạn, timestamp và provenance. KPI-02 là thời gian hành trình trải nghiệm $\tau_p$ và KPI-03 là chỉ số thời gian di chuyển TTI (hai đại lượng khác nhau, [02 §3.9]).

### 6.1 KPI-01…15

| ID | Tên | Định nghĩa (tham chiếu công thức [02 §k]) | Đơn vị | Hướng tốt | Mô-đun sinh | Dữ liệu vào | Mục tiêu (nhãn) | Cổng |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KPI-01 | Độ trễ trong ô | Tổng thời gian chậm trễ của PCU trong các ô; kể cả trễ virtual-origin và tín hiệu nếu có. [02 §3.9] | PCU·s | ↓ | MOD-MET | DAT-TRF-*; DAT-MET-* | **U**; VERIFY-BEFORE-USE | G1 |
| KPI-02 | Thời gian hành trình trải nghiệm | Thời gian hành trình trải nghiệm $\tau_p(t_0)=\sum_k\tau_{e_k}(t_k)$ với $t_{k+1}=t_k+\tau_{e_k}(t_k)$, tính hậu kỳ từ chuỗi $\tau_e(t)$; báo trung bình có trọng số cầu OD. [02 §3.9] | s | ↓ | MOD-MET | DAT-TRF-*; DAT-DEM-* | **U**; VERIFY-BEFORE-USE | G1 |
| KPI-03 | Chỉ số thời gian di chuyển (TTI) | $\mathrm{TTI}=\sum d_{od}\tau_{od}\big/\sum d_{od}\tau^{0}_{od}$ với $\tau^{0}$ là thời gian hành trình tự do; $\mathrm{TTI}\ge1$. [02 §3.9] | không thứ nguyên | ↓ (1 là tự do) | MOD-MET | DAT-TRF-*; DAT-DEM-* | **U**; VERIFY-BEFORE-USE | G1 |
| KPI-04 | Tổng quãng đường | Total travelled distance; PCU·m; chuyến nội bộ Tii bị loại nên KPI có thể thiếu phần này. [02 §3.9] | PCU·m | Diễn giải cùng phạm vi OD; không tối ưu đơn lẻ | MOD-MET | DAT-TRF-*; DAT-DEM-* | **U**; VERIFY-BEFORE-USE | G1 |
| KPI-05 | Tổng thời gian hệ thống | Total system time; PCU·s; có thể quy đổi veh·h theo PCE trung bình; virtual-origin queue delay báo riêng. [02 §3.9] | PCU·s | ↓ | MOD-MET | DAT-TRF-*; DAT-DEM-* | **U**; VERIFY-BEFORE-USE | G1 |
| KPI-06 | Tốc độ giao thông trong ô | Tốc độ trung bình/đại diện của ô giao thông. [02 §3.9] | m/s | ↑ nhưng đọc cùng accessibility/queues | MOD-MET | DAT-TRF-* | **U**; VERIFY-BEFORE-USE | G1 |
| KPI-07 | Chiều dài đường bị ngập | Tổng chiều dài road segment bị đánh dấu ngập theo ngưỡng mô hình. [02 §3.9] | m | ↓ | MOD-MET | DAT-HYD-*; DAT-IMP-*; DAT-NET-* | **U**; VERIFY-BEFORE-USE | G1 |
| KPI-08 | Tỷ lệ OD còn kết nối | Tỷ lệ cặp OD còn có kết nối theo điều kiện đồ thị. [02 §3.9] | ratio | ↑ | MOD-MET | DAT-NET-*; DAT-DEM-* | **U**; VERIFY-BEFORE-USE | G1 |
| KPI-09 | Tiếp cận bệnh viện | Chỉ số accessibility/thời gian tiếp cận cơ sở y tế; chi tiết công thức chưa có trong trích đoạn. [02 §3.9] | **U** | ↑ accessibility / ↓ travel time; cần chốt một định nghĩa | MOD-MET; MOD-POP | DAT-POP-*; DAT-TRF-*; DAT-HYD-* | **U**; VERIFY-BEFORE-USE | G5 |
| KPI-10 | Chiều dài hàng đợi | Chiều dài hàng đợi tại cuối cạnh/chuỗi ô ùn tắc. [02 §3.9] | m | ↓ | MOD-MET | DAT-TRF-04 | **U**; VERIFY-BEFORE-USE | G1 |
| KPI-11 | Khả năng phục hồi R | Chỉ số resilience R theo định nghĩa nguồn. [02 §15.2; §15.11] | ratio | ↑ | MOD-MET | DAT-MET-*; các KPI dịch vụ | Ví dụ nguồn R=0,8750 không phải target; **U**; VERIFY-BEFORE-USE | G5 |
| KPI-12 | Thời gian phục hồi TTR | Thời gian đạt lại ngưỡng phục hồi θ=0,95 theo ví dụ/định nghĩa nguồn; ngưỡng này còn U. [02 §15.2] | h | ↓ | MOD-MET | DAT-MET-*; DAT-RUN-* | θ=0,95 **U**; VERIFY-BEFORE-USE | G5 |
| KPI-13 | Proxy phát thải CO₂e | Proxy phát thải CO₂e theo hệ số EF_k phân nhóm tốc độ; không phải AQI. [02 §3.9] | g CO₂e | ↓ | MOD-MET | DAT-TRF-*; DAT-PRM-11 | EF_k và phân nhóm tốc độ **U**; VERIFY-BEFORE-USE | G1 |
| KPI-14 | Hành khách metro trễ/quá tải | Theo dõi hành khách bị trễ và overcrowding; ngưỡng W_thr=2 h, ρ_pl≈3 pax/m² đang là U. [02 §3.9] | pax; pax/m²; h | ↓ | MOD-MET; MOD-MTR | DAT-MTR-*; DAT-POP-* | W_thr=2 h, ρ_pl≈3 pax/m² **U**; VERIFY-BEFORE-USE | G1 |
| KPI-15 | Chỉ báo độ tin cậy | Tỷ lệ bước có score T≥θ_low; nguồn nêu θ_low=0,5 nhưng đây không phải xác suất đúng. [02 §3.9] | ratio | ↑ | MOD-MET; MOD-VAL | DAT-VAL-*; DAT-MET-* | θ_low=0,5 **U**; VERIFY-BEFORE-USE | G3 |

### 6.2 KPI-16…25 (chỉ số đa ngành)

Các KPI dưới đây chỉ tính khi gói ngành tương ứng bật (ADR-052); gói tắt ⇒ KPI không có giá trị (không điền 0 hay 1). Mọi KPI đi kèm khoảng tin cậy khi chạy ensemble (REQ-F-25) và đơn vị SI hoặc đơn vị nêu ở cột Đơn vị. Công thức mô hình nằm ở [20] và [02]; tài liệu này định nghĩa **tên, đơn vị, hướng tốt, nguồn dữ liệu và cổng**.

| ID | Tên | Định nghĩa (tham chiếu công thức [02 §k]) | Đơn vị | Hướng tốt | Mô-đun sinh | Dữ liệu vào | Mục tiêu (nhãn) | Cổng |
|---|---|---|---|---|---|---|---|---|
| KPI-16 | Vi phạm sàn dịch vụ | Số nút-giờ có $\varphi_v<\varphi_{\mathrm{floor},s(v)}$: $V_{\mathrm{floor}}=\sum_k\sum_v\mathbf 1[\varphi_v(k)<\varphi_{\mathrm{floor},s(v)}]\,\Delta\tau/3600$; báo kèm danh sách nút vi phạm. [20 §1.2] | nút·giờ | ↓ (0 là tốt) | MOD-MET | φ của mọi gói bật; DAT-PRM-17…26 (sàn) | Không đặt mục tiêu chung; theo kịch bản; **U**; VERIFY-BEFORE-USE | G5 |
| KPI-17 | Khách-phút gián đoạn điện | $\mathrm{CMI}=\sum_k\sum_f(1-\varphi_{\mathrm{pwr},f}(k))\,N_f\,\Delta\tau/60$ với $N_f$ số khách của phát tuyến $f$; chuẩn hóa $\mathrm{SAIDI}=\mathrm{CMI}/N_{\mathrm{tot}}$ (phút/khách) và $\mathrm{SAIFI}$ (số lần/khách). [20 §5], [02 §9] | khách·phút | ↓ | MOD-MET; MOD-PWR | φ phát tuyến; DAT-PWR-*; DAT-PRM-21 | **U**; VERIFY-BEFORE-USE | G5 |
| KPI-18 | Tổn thất kinh tế tích lũy | $L_{\mathrm{eco}}=\sum_k\sum_s q_s(k)\,x^{0}_s\,\Delta\tau$ với $q_s$ mức bất khả vận hành (DIIM) và $x^{0}_s$ sản lượng danh định; chỉ mang tính tư vấn (ADR-048, NB-15). [20 §7] | đồng (VND) | ↓ | MOD-MET; MOD-ECO | DAT-PRM-24; DAT-ECO-* | **U**; VERIFY-BEFORE-USE | G5 |
| KPI-19 | Dân-giờ không có nước hoặc viễn thông | $\mathrm{PH}_{x}=\sum_k\sum_p N_p\,\mathbf 1[\varphi_{x,p}(k)<\theta_x]\,\Delta\tau/3600$ với $x\in\{\mathrm{wtr},\mathrm{tel}\}$; báo riêng từng ngành và tổng không trừ trùng. [20 §4], [20 §5] | dân·giờ | ↓ | MOD-MET; MOD-WTR; MOD-TEL | φ nút nước, ô phủ sóng; DAT-POP-*; DAT-PRM-20; DAT-PRM-22 | θ_x theo DAT-PRM-20/22; **U**; VERIFY-BEFORE-USE | G5 |
| KPI-20 | Độ phủ đáp ứng khẩn cấp | $C_{\mathrm{resp}}=\lvert\{i:t^{\mathrm{arr}}_i-t^{\mathrm{call}}_i\le T^\ast\}\rvert/N_{\mathrm{inc}}$ với $T^\ast$ ngưỡng đáp ứng theo loại sự cố. [20 §9] | tỉ lệ [0,1] | ↑ | MOD-MET; MOD-EMG | DAT-EMG-*; DAT-PRM-26 | **U**; VERIFY-BEFORE-USE | G5 |
| KPI-21 | Đỉnh lấp đầy giường bệnh | $\max_k\ \mathrm{occ}_h(k)/\mathrm{cap}_h(k)$ trên cơ sở $h$ (và ICU riêng); báo thời điểm đỉnh và thời gian vượt 1,0. [20 §6] | tỉ lệ | ↓ | MOD-MET; MOD-HLT | DAT-HLT-*; DAT-PRM-23 | **U**; VERIFY-BEFORE-USE | G5 |
| KPI-22 | Số ngày tồn kho tối thiểu | $\min_{s,k}S_s(k)/D_s(k)$ với $D_s$ nhu cầu bình quân ngày của nhóm hàng $s$ (gồm nhiên liệu máy phát). [20 §8] | ngày | ↑ | MOD-MET; MOD-SUP | DAT-SUP-*; DAT-PRM-25 | **U**; VERIFY-BEFORE-USE | G5 |
| KPI-23 | Thời gian sơ tán hoàn tất | $T_{\mathrm{evac}}=\min\{t:N_{\mathrm{shelter}}(t)+N_{\mathrm{safe}}(t)\ge0.95\,N_{\mathrm{ordered}}\}-t_{\mathrm{order}}$; báo kèm công suất nơi trú ẩn còn lại. [20 §9], INV-17(c) | giờ | ↓ | MOD-MET; MOD-EMG | DAT-EMG-*; DAT-PRM-26 | Ngưỡng 0,95 là **U**; VERIFY-BEFORE-USE | G5 |
| KPI-24 | Quy mô cascade liên ngành | $S_{\mathrm{casc}}=\max_k\lvert\{v:\varphi_v(k)<\theta_c\}\rvert/\lvert\mathcal V\rvert$ và đường $R_c(t)$ (tỉ lệ nút còn $\varphi\ge\theta_c$) trên đồ thị phụ thuộc $\mathcal G_{\mathrm{def}}$. [20 §1.5], [02 §8.4] | tỉ lệ [0,1] | ↓ | MOD-MET; khung SPF | φ mọi gói; đồ thị 𝒢_def | θ_c là **U**; VERIFY-BEFORE-USE | G5 |
| KPI-25 | Mức dịch vụ tổng hợp đa ngành | $P_{\mathrm{comp}}=\sum_s w_s\Phi_s$ với $\Phi_s$ là mức dịch vụ có trọng số nhu cầu của ngành $s$ ([20 §1.2]); luôn báo kèm $\min_s\Phi_s$, $\varphi^{\min}$, chỉ số Jain $J$ và **cờ vi phạm sàn** (KPI-16). Trọng số $w_s$ theo [02 §15]. Chỉ là con số trình bày, không phải mục tiêu tối ưu đơn. | tỉ lệ [0,1] | ↑ (đọc cùng cờ sàn) | MOD-MET | Φ_s mọi gói; DAT-PRM-17…26 | **U**; VERIFY-BEFORE-USE | G5 |

## 7. Yêu cầu hiệu năng tổng hợp

| Hạng mục | Chỉ số cần đo | Mục tiêu / trạng thái | Benchmark hoặc bằng chứng |
|---|---|---|---|
| Khởi động nền tảng | Thời gian Compose từ trạng thái sạch đến healthy | ≤180 s (**U**, G0) | BM-DB-01; TST-INT-10 |
| Tốc độ mô phỏng | RTF trên vùng thí điểm | ≥10 trong nguồn; máy ASM-10 **U** | BM-SIM-01; BM-SIM-02 |
| API | p95 dưới tải | **U**; VERIFY-BEFORE-USE | BM-API-01 |
| Event bus / realtime | Throughput và latency | **U**; VERIFY-BEFORE-USE | BM-BUS-01 |
| 3D | FPS ở 30.000 cạnh và DEM | ≥30 FPS là tiêu chí spike; máy/fixture **U** | TST-E2E-09; TST-PERF-08 |
| RAM | RAM/run | ≤4 GB/run theo REQ-N-17 | TST-PERF-03 |
| Ensemble | thời gian và scale worker | Hiệu suất ≥0,7 tới 4 worker; cấu hình đo **U** | BM-SIM-03; TST-PERF-06 |
| Tối ưu tuyến | Thời gian chạy allocation | **U**; VERIFY-BEFORE-USE | BM-SIM-04 |
| Bộ nhớ agent | footprint và truy vấn bộ nhớ | **U**; VERIFY-BEFORE-USE | BM-MEM-01 |

Mỗi benchmark ghi run/version triple, commit, dataset/config hash, máy, lệnh/job, raw result, median/IQR và log; số lần lặp chưa được nêu **U**. Không so benchmark giữa hai cấu hình máy khác nhau mà không ghi rõ môi trường.

## 8. Quy tắc nghiệm thu

1. Mỗi REQ-F/REQ-N phải có ít nhất một test liên kết; mỗi test có fixture, tiêu chí đạt và artifact lưu được.
2. Không được đóng một yêu cầu bằng screenshot/UI nếu chưa có test chức năng, tích hợp hoặc validation tương ứng.
3. U không được tính là đạt gate; mọi U cần `VERIFY-BEFORE-USE`, owner và bằng chứng giải quyết.
4. Tách dữ liệu calibration và held-out validation; không dùng tập kiểm định để tinh chỉnh rồi báo cáo như kiểm định độc lập.
5. Gate fail thì chặn gate sau; không skip test hay nới dung sai khi không có ADR/CR.
6. Báo cáo gate gồm phạm vi, test, commit hash, version phần mềm/dữ liệu/config, máy, lệnh/job, pass/fail, artifact, uncertainty, U blockers và trạng thái C-VER/R-HUM.
7. C-VER là kiểm tra tự động; R-HUM giữ quyết định nghiệm thu cuối. **Dự thảo; chờ R-HUM**.

## 9. Truy vết REQ → TST → task

Mục này **sinh tự động** từ §3 và §4 của tài liệu này và từ bảng TST của [09 §3–§5]; không định nghĩa ID mới. Có 59 REQ-F và 24 REQ-N; 0 REQ chưa khai TST; 139 TST đã định nghĩa, trong đó 30 TST chưa có REQ nào trỏ tới (thường là TST bất biến hoặc nền tảng, được phủ qua INV hoặc MOD). Khi hai chiều lệch nhau, **chiều REQ → TST ở §3, §4 là chuẩn** và phải sửa chiều còn lại.

### 9.1 REQ → TST → task

| # | REQ | Phạm vi hoặc cổng | TST (khai ở REQ) | Task | Kiểm phủ |
|---|---|---|---|---|---|
| 1 | REQ-F-01 | MVP | TST-SEC-02 · TST-SEC-03 · TST-UNIT-12 | P1-AUT-02 | đủ |
| 2 | REQ-F-02 | MVP | TST-SEC-02 | P1-AUT-02 | đủ |
| 3 | REQ-F-03 | MVP | TST-SEC-01 | P1-AUT-03 | đủ |
| 4 | REQ-F-04 | MVP | TST-CON-01 · TST-INT-01 · TST-INT-10 | P1-DB-01; P1-API-01 | đủ |
| 5 | REQ-F-05 | MVP | TST-INT-05 · TST-UNIT-14 | P1-SIM-02 | đủ |
| 6 | REQ-F-06 | MVP | TST-SEC-08 · TST-UNIT-13 | P1-DB-04; P1-ING-01; P1-ING-02; P1-ING-03; P6-ING-01 | đủ |
| 7 | REQ-F-07 | MVP | TST-UNIT-02 | P1-ING-02; P2-SIM-05; P2-NET-01; P2-API-01; P2-DAT-01 | đủ |
| 8 | REQ-F-08 | MVP | TST-INV-14 | P2-SIM-01 | đủ |
| 9 | REQ-F-09 | MVP | TST-DET-03 · TST-UNIT-10 | P2-SIM-03 | đủ |
| 10 | REQ-F-10 | MVP | TST-UNIT-03 | P2-NET-02; P2-NET-03; P2-DAT-01; P6-NET-01 | đủ |
| 11 | REQ-F-11 | MVP | TST-CONV-03 · TST-UNIT-05 | P2-NET-04 | đủ |
| 12 | REQ-F-12 | MVP | TST-MMS-08 · TST-UNIT-06 | P2-NET-05 | đủ |
| 13 | REQ-F-13 | MVP | TST-MMS-04 · TST-UNIT-07 | P3-DAT-02; P3-WX-01; P3-WX-02; P3-WX-04; P3-QA-01 | đủ |
| 14 | REQ-F-14 | MVP | TST-INT-07 · TST-UNIT-08 | P3-WX-03; P3-WX-04 | đủ |
| 15 | REQ-F-15 | MVP | TST-INT-08 · TST-UNIT-16 | P4-ARC-01; P4-SCN-01; P4-SCN-02; P4-API-01; P4-DAT-01 | đủ |
| 16 | REQ-F-16 | MVP | TST-DET-01 · TST-UNIT-16 | P4-SCN-01 | đủ |
| 17 | REQ-F-17 | MVP | TST-INT-08 · TST-UNIT-16 | P4-SCN-03 | đủ |
| 18 | REQ-F-18 | MVP | TST-AI-01 · TST-INT-08 · TST-UNIT-15 | P4-SCN-03 | đủ |
| 19 | REQ-F-19 | MVP | TST-E2E-02 · TST-UNIT-09 | P4-SCN-04; P4-SIM-02; P4-DB-01; P4-API-03 | đủ |
| 20 | REQ-F-20 | MVP | TST-E2E-02 | P4-SCN-05 | đủ |
| 21 | REQ-F-21 | MVP | TST-DET-01 · TST-DET-02 | P4-SIM-01; P4-API-02; P4-QA-01 | đủ |
| 22 | REQ-F-22 | MVP | TST-DET-03 · TST-E2E-04 | P4-SIM-01; P4-API-02; P4-UI-04 | đủ |
| 23 | REQ-F-23 | MVP | TST-INT-06 · TST-PERF-05 · TST-SEC-03 | P4-API-04 | đủ |
| 24 | REQ-F-24 | MVP | TST-E2E-01 · TST-INT-05 | P4-SCN-05 | đủ |
| 25 | REQ-F-25 | G2 | TST-CONV-04 · TST-VAL-06 | P5-UQ-02; P5-API-01 | đủ |
| 26 | REQ-F-26 | G2 | TST-VAL-05 | P5-UQ-03; P5-API-01 | đủ |
| 27 | REQ-F-27 | G2 | TST-MMS-05 · TST-UNIT-18 | P5-UQ-04; P5-API-01 | đủ |
| 28 | REQ-F-28 | G2 | TST-MMS-05 · TST-MMS-06 | P5-UQ-05 | đủ |
| 29 | REQ-F-29 | G2 | TST-MMS-07 · TST-UNIT-17 | P6-NET-02; P6-NET-03 | đủ |
| 30 | REQ-F-30 | G2 | TST-INT-05 · TST-VAL-01 | P1-SIM-02; P6-DAT-01; P6-ING-01; P6-UQ-01; P6-API-01; P6-QA-01 | đủ |
| 31 | REQ-F-31 | G2 | TST-VAL-01 · TST-VAL-02 | P6-DAT-01; P6-SIM-01; P6-SIM-02; P6-UI-01; P6-QA-01; P9-DAT-01 | đủ |
| 32 | REQ-F-32 | G3 | TST-AI-04 · TST-AI-05 | P7-AI-02; P7-AI-09; P7-API-01 | đủ |
| 33 | REQ-F-33 | G3 | TST-AI-01 · TST-AI-02 | P7-AI-03; P7-AI-04; P7-AI-05; P7-AI-06; P7-AI-07; P7-AI-08; P7-UI-01 | đủ |
| 34 | REQ-F-34 | G3 | TST-AI-07 · TST-E2E-08 | P7-AI-10; P7-AI-11; P7-UI-01 | đủ |
| 35 | REQ-F-35 | MVP | TST-INV-01 · TST-INV-14 | P2-SIM-06 | đủ |
| 36 | REQ-F-36 | G3 | TST-E2E-08 · TST-VAL-07 | P7-SIM-01 | đủ |
| 37 | REQ-F-37 | MVP | TST-E2E-05 | P1-UI-03 | đủ |
| 38 | REQ-F-38 | MVP | TST-E2E-03 | P2-UI-01; P3-UI-01; P4-UI-03; P10-UI-01 | đủ |
| 39 | REQ-F-39 | MVP | TST-E2E-02 · TST-UNIT-16 | P4-UI-01 | đủ |
| 40 | REQ-F-40 | MVP | TST-E2E-02 · TST-E2E-08 | P4-UI-02; P5-UI-01 | đủ |
| 41 | REQ-F-41 | P8 (sau G1; chạy song song P5…P7) | TST-E2E-09 · TST-PERF-08 | P8-UI-01; P8-UI-02; P8-UI-03; P8-QA-01 | đủ |
| 42 | REQ-F-42 | G4 | TST-E2E-06 · TST-SEC-06 | P9-ING-01; P9-UI-01 | đủ |
| 43 | REQ-F-43 | MVP | TST-E2E-07 · TST-INT-09 | P1-API-02; P1-UI-04 | đủ |
| 44 | REQ-F-44 | Tùy chọn (P10) | TST-VAL-08 | P10-AIR-01; P10-DAT-01; P10-PWR-01; P10-PWR-02; P10-AIR-02; P10-WX-01; P10-UQ-01; P10-UQ-02; P10-UI-01; P10-QA-01 | đủ |
| 45 | REQ-F-45 | G5 | TST-SPF-01 | P11-DOC-01; P11-ARC-01; P11-SPF-01; P11-SPF-02; P11-SPF-03; P11-SPF-04; P11-SPF-05; P11-SPF-06; P11-API-01; P11-QA-01 | TST chưa có trong [09]: TST-SPF-01 |
| 46 | REQ-F-46 | G5 | TST-HAZ-01 | P11-ARC-01; P11-HAZ-01; P11-HAZ-02; P11-HAZ-03; P11-HAZ-04; P11-HAZ-05; P11-HAZ-06; P11-API-01; P11-QA-01 | TST chưa có trong [09]: TST-HAZ-01 |
| 47 | REQ-F-47 | G5 | TST-INT-07 · TST-VUL-04 | P11-VUL-01; P11-VUL-02; P11-VUL-03; P11-VUL-04; P11-VUL-05; P11-QA-01 | TST chưa có trong [09]: TST-VUL-04 |
| 48 | REQ-F-48 | G5 | TST-WTR-01 | P11-WTR-01; P11-WTR-02; P11-WTR-03; P11-WTR-04; P11-WTR-05; P11-QA-01 | TST chưa có trong [09]: TST-WTR-01 |
| 49 | REQ-F-49 | G5 | TST-SPF-02 · TST-VAL-08 | P11-PWR-01; P11-PWR-02; P11-QA-01 | TST chưa có trong [09]: TST-SPF-02 |
| 50 | REQ-F-50 | G5 | TST-TEL-01 | P11-TEL-01; P11-TEL-02; P11-QA-01 | TST chưa có trong [09]: TST-TEL-01 |
| 51 | REQ-F-51 | G5 | TST-HLT-01 | P12-HLT-01; P12-HLT-02; P12-HLT-03; P12-HLT-04; P12-QA-01 | TST chưa có trong [09]: TST-HLT-01 |
| 52 | REQ-F-52 | G5 | TST-ECO-04 · TST-ECO-05 · TST-ECO-06 | P12-ECO-01; P12-ECO-02; P12-ECO-03; P12-QA-01 | TST chưa có trong [09]: TST-ECO-04, TST-ECO-05, TST-ECO-06 |
| 53 | REQ-F-53 | G5 | TST-SUP-01 | P12-SUP-01; P12-SUP-02; P12-SUP-03; P12-QA-01 | TST chưa có trong [09]: TST-SUP-01 |
| 54 | REQ-F-54 | G5 | TST-EMG-01 | P12-EMG-01; P12-EMG-02; P12-EMG-03; P12-EMG-04; P12-QA-01 | TST chưa có trong [09]: TST-EMG-01 |
| 55 | REQ-F-55 | G5 | TST-STR-01 · TST-STR-06 | P13-DOC-01; P13-DAT-01; P13-DAT-02; P13-ARC-01; P13-STR-01; P13-STR-02; P13-STR-03; P13-STR-04; P13-STR-05; P13-STR-06; P13-STR-07; P13-API-01; P13-UI-01; P13-SEC-01; P13-OBS-01; P13-QA-01; P13-QA-03 | TST chưa có trong [09]: TST-STR-01, TST-STR-06 |
| 56 | REQ-F-56 | G5 | TST-AI-01 · TST-AI-08 | P11-AI-01; P12-AI-01; P13-AI-01; P13-QA-02 | đủ |
| 57 | REQ-F-57 | G5 | TST-E2E-03 · TST-E2E-07 · TST-E2E-08 · TST-SEC-01 | P11-UI-01; P12-UI-01; P13-UI-01 | đủ |
| 58 | REQ-F-58 | G5 | TST-DOC-03 · TST-INT-05 | P11-VUL-01; P11-VUL-05; P11-WTR-01; P11-TEL-01; P11-API-01; P11-UI-01; P11-SEC-01; P12-HLT-01; P12-SUP-01; P12-EMG-01; P12-SEC-01; P13-DAT-01; P13-DAT-02; P13-API-01; P13-SEC-01 | đủ |
| 59 | REQ-F-59 | G5 | TST-E2E-08 · TST-GOLD-05 | P11-SPF-04; P11-PWR-02; P11-SCN-01; P12-ECO-03; P12-SUP-03; P12-EMG-02; P12-EMG-03; P12-SCN-01; P13-SCN-01; P13-QA-03 | đủ |
| 60 | REQ-N-01 | G1 | TST-DET-01 · TST-DET-05 | — | đủ |
| 61 | REQ-N-02 | G2 | TST-PERF-02 | — | đủ |
| 62 | REQ-N-03 | G0 | TST-PERF-04 | — | đủ |
| 63 | REQ-N-04 | G1 | TST-PERF-05 | — | đủ |
| 64 | REQ-N-05 | G0 | TST-INT-11 | — | đủ |
| 65 | REQ-N-06 | G4 | TST-SEC-01 · TST-SEC-02 · TST-SEC-03 · TST-SEC-04 · TST-SEC-05 · TST-SEC-06 · TST-SEC-07 · TST-SEC-08 · TST-SEC-09 | — | đủ |
| 66 | REQ-N-07 | G4 | TST-E2E-06 · TST-INT-05 · TST-SEC-06 | — | đủ |
| 67 | REQ-N-08 | G0 | TST-INT-05 | — | đủ |
| 68 | REQ-N-09 | G0 | TST-PERF-09 | — | đủ |
| 69 | REQ-N-10 | G0 | TST-DOC-04 | — | đủ |
| 70 | REQ-N-11 | G0 | TST-INT-10 | — | đủ |
| 71 | REQ-N-12 | G0 | TST-CON-01 · TST-CON-03 | — | đủ |
| 72 | REQ-N-13 | G0 | TST-INT-05 | — | đủ |
| 73 | REQ-N-14 | G2 | TST-VAL-01 · TST-VAL-02 · TST-VAL-03 · TST-VAL-04 · TST-VAL-05 · TST-VAL-06 · TST-VAL-07 · TST-VAL-08 | — | đủ |
| 74 | REQ-N-15 | G1 | TST-INV-01 · TST-INV-02 · TST-INV-03 · TST-INV-04 · TST-INV-05 · TST-INV-06 · TST-INV-07 · TST-INV-08 · TST-INV-09 · TST-INV-10 · TST-INV-11 · TST-INV-12 · TST-INV-13 · TST-INV-14 · TST-INV-15 · TST-INV-16 · TST-INV-17 · TST-INV-18 · TST-INV-19 · TST-INV-20 | — | đủ |
| 75 | REQ-N-16 | G2 | TST-PERF-06 | — | đủ |
| 76 | REQ-N-17 | G1 | TST-PERF-03 | — | đủ |
| 77 | REQ-N-18 | G1 | TST-E2E-07 | — | đủ |
| 78 | REQ-N-19 | G0 | TST-CON-05 | — | đủ |
| 79 | REQ-N-20 | G1 | TST-DET-03 | — | đủ |
| 80 | REQ-N-21 | G3 | TST-AI-02 · TST-AI-04 · TST-AI-05 | — | đủ |
| 81 | REQ-N-22 | G1 | TST-E2E-01 | — | đủ |
| 82 | REQ-N-23 | G1 | TST-E2E-08 | — | đủ |
| 83 | REQ-N-24 | G0 | TST-DOC-01 · TST-DOC-02 · TST-DOC-03 | — | đủ |

### 9.2 TST → REQ (chỉ mục ngược)

| # | TST | REQ trỏ tới TST (từ §3, §4) | REQ nêu ở cột Phủ của TST | Kiểm phủ |
|---|---|---|---|---|
| 1 | TST-AI-01 | REQ-F-18 · REQ-F-33 · REQ-F-56 | REQ-F-33 · REQ-N-21 | đủ |
| 2 | TST-AI-02 | REQ-F-33 · REQ-N-21 | — | đủ |
| 3 | TST-AI-03 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 4 | TST-AI-04 | REQ-F-32 · REQ-N-21 | REQ-F-32 · REQ-N-21 | đủ |
| 5 | TST-AI-05 | REQ-F-32 · REQ-N-21 | REQ-F-32 | đủ |
| 6 | TST-AI-06 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 7 | TST-AI-07 | REQ-F-34 | REQ-F-34 | đủ |
| 8 | TST-AI-08 | REQ-F-56 | REQ-F-56 | đủ |
| 9 | TST-AI-09 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 10 | TST-CON-01 | REQ-F-04 · REQ-N-12 | REQ-N-12 | đủ |
| 11 | TST-CON-02 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 12 | TST-CON-03 | REQ-N-12 | — | đủ |
| 13 | TST-CON-04 | — | REQ-N-12 | đủ |
| 14 | TST-CON-05 | REQ-N-19 | REQ-N-19 | đủ |
| 15 | TST-CON-06 | — | REQ-N-11 | đủ |
| 16 | TST-CONV-01 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 17 | TST-CONV-02 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 18 | TST-CONV-03 | REQ-F-11 | REQ-F-11 | đủ |
| 19 | TST-CONV-04 | REQ-F-25 | — | đủ |
| 20 | TST-CTX-01 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 21 | TST-CTX-02 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 22 | TST-CTX-03 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 23 | TST-CTX-04 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 24 | TST-CTX-05 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 25 | TST-CTX-06 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 26 | TST-CTX-07 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 27 | TST-CTX-08 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 28 | TST-DET-01 | REQ-F-16 · REQ-F-21 · REQ-N-01 | — | đủ |
| 29 | TST-DET-02 | REQ-F-21 | — | đủ |
| 30 | TST-DET-03 | REQ-F-09 · REQ-F-22 · REQ-N-20 | — | đủ |
| 31 | TST-DET-04 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 32 | TST-DET-05 | REQ-N-01 | — | đủ |
| 33 | TST-DOC-01 | REQ-N-24 | REQ-N-24 | đủ |
| 34 | TST-DOC-02 | REQ-N-24 | — | đủ |
| 35 | TST-DOC-03 | REQ-F-58 · REQ-N-24 | — | đủ |
| 36 | TST-DOC-04 | REQ-N-10 | REQ-N-10 | đủ |
| 37 | TST-E2E-01 | REQ-F-24 · REQ-N-22 | REQ-F-15 | đủ |
| 38 | TST-E2E-02 | REQ-F-19 · REQ-F-20 · REQ-F-39 · REQ-F-40 | REQ-F-20 | đủ |
| 39 | TST-E2E-03 | REQ-F-38 · REQ-F-57 | REQ-F-38 | đủ |
| 40 | TST-E2E-04 | REQ-F-22 | REQ-F-22 | đủ |
| 41 | TST-E2E-05 | REQ-F-37 | REQ-F-37 | đủ |
| 42 | TST-E2E-06 | REQ-F-42 · REQ-N-07 | REQ-F-42 · REQ-N-07 | đủ |
| 43 | TST-E2E-07 | REQ-F-43 · REQ-F-57 · REQ-N-18 | REQ-F-43 · REQ-N-18 | đủ |
| 44 | TST-E2E-08 | REQ-F-34 · REQ-F-36 · REQ-F-40 · REQ-F-57 · REQ-F-59 · REQ-N-23 | REQ-F-34 · REQ-N-23 | đủ |
| 45 | TST-E2E-09 | REQ-F-41 | REQ-F-41 | đủ |
| 46 | TST-GOLD-01 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 47 | TST-GOLD-02 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 48 | TST-GOLD-03 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 49 | TST-GOLD-04 | — | REQ-F-15 | đủ |
| 50 | TST-GOLD-05 | REQ-F-59 | — | đủ |
| 51 | TST-GOLD-06 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 52 | TST-INT-01 | REQ-F-04 | — | đủ |
| 53 | TST-INT-02 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 54 | TST-INT-03 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 55 | TST-INT-04 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 56 | TST-INT-05 | REQ-F-05 · REQ-F-24 · REQ-F-30 · REQ-F-58 · REQ-N-07 · REQ-N-08 · REQ-N-13 | REQ-N-08 | đủ |
| 57 | TST-INT-06 | REQ-F-23 | — | đủ |
| 58 | TST-INT-07 | REQ-F-14 · REQ-F-47 | — | đủ |
| 59 | TST-INT-08 | REQ-F-15 · REQ-F-17 · REQ-F-18 | REQ-F-18 | đủ |
| 60 | TST-INT-09 | REQ-F-43 | — | đủ |
| 61 | TST-INT-10 | REQ-F-04 · REQ-N-11 | REQ-N-11 | đủ |
| 62 | TST-INT-11 | REQ-N-05 | REQ-N-05 | đủ |
| 63 | TST-INV-01 | REQ-F-35 · REQ-N-15 | — | đủ |
| 64 | TST-INV-02 | REQ-N-15 | REQ-N-15 | đủ |
| 65 | TST-INV-03 | REQ-N-15 | — | đủ |
| 66 | TST-INV-04 | REQ-N-15 | — | đủ |
| 67 | TST-INV-05 | REQ-N-15 | REQ-N-02 · REQ-N-17 | đủ |
| 68 | TST-INV-06 | REQ-N-15 | — | đủ |
| 69 | TST-INV-07 | REQ-N-15 | — | đủ |
| 70 | TST-INV-08 | REQ-N-15 | — | đủ |
| 71 | TST-INV-09 | REQ-N-15 | — | đủ |
| 72 | TST-INV-10 | REQ-N-15 | — | đủ |
| 73 | TST-INV-11 | REQ-N-15 | — | đủ |
| 74 | TST-INV-12 | REQ-N-15 | — | đủ |
| 75 | TST-INV-13 | REQ-N-15 | — | đủ |
| 76 | TST-INV-14 | REQ-F-08 · REQ-F-35 · REQ-N-15 | — | đủ |
| 77 | TST-INV-15 | REQ-N-15 | — | đủ |
| 78 | TST-INV-16 | REQ-N-15 | — | đủ |
| 79 | TST-INV-17 | REQ-N-15 | — | đủ |
| 80 | TST-INV-18 | REQ-N-15 | — | đủ |
| 81 | TST-INV-19 | REQ-N-15 | — | đủ |
| 82 | TST-INV-20 | REQ-N-15 | — | đủ |
| 83 | TST-MMS-01 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 84 | TST-MMS-02 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 85 | TST-MMS-03 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 86 | TST-MMS-04 | REQ-F-13 | — | đủ |
| 87 | TST-MMS-05 | REQ-F-27 · REQ-F-28 | — | đủ |
| 88 | TST-MMS-06 | REQ-F-28 | — | đủ |
| 89 | TST-MMS-07 | REQ-F-29 | — | đủ |
| 90 | TST-MMS-08 | REQ-F-12 | — | đủ |
| 91 | TST-MMS-09 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 92 | TST-MMS-10 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 93 | TST-PERF-01 | — | REQ-N-02 | đủ |
| 94 | TST-PERF-02 | REQ-N-02 | REQ-N-02 | đủ |
| 95 | TST-PERF-03 | REQ-N-17 | REQ-N-17 | đủ |
| 96 | TST-PERF-04 | REQ-N-03 | REQ-N-03 | đủ |
| 97 | TST-PERF-05 | REQ-F-23 · REQ-N-04 | REQ-N-04 | đủ |
| 98 | TST-PERF-06 | REQ-N-16 | REQ-N-16 | đủ |
| 99 | TST-PERF-07 | — | REQ-N-04 | đủ |
| 100 | TST-PERF-08 | REQ-F-41 | REQ-F-41 | đủ |
| 101 | TST-PERF-09 | REQ-N-09 | REQ-N-09 | đủ |
| 102 | TST-REG-01 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 103 | TST-REG-02 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 104 | TST-REG-03 | — | REQ-N-02 · REQ-N-03 · REQ-N-17 | đủ |
| 105 | TST-SEC-01 | REQ-F-03 · REQ-F-57 · REQ-N-06 | REQ-F-03 · REQ-N-06 | đủ |
| 106 | TST-SEC-02 | REQ-F-01 · REQ-F-02 · REQ-N-06 | REQ-F-01 | đủ |
| 107 | TST-SEC-03 | REQ-F-01 · REQ-F-23 · REQ-N-06 | REQ-F-23 | đủ |
| 108 | TST-SEC-04 | REQ-N-06 | — | đủ |
| 109 | TST-SEC-05 | REQ-N-06 | REQ-N-10 | đủ |
| 110 | TST-SEC-06 | REQ-F-42 · REQ-N-06 · REQ-N-07 | REQ-N-07 | đủ |
| 111 | TST-SEC-07 | REQ-N-06 | REQ-F-06 | đủ |
| 112 | TST-SEC-08 | REQ-F-06 · REQ-N-06 | REQ-F-06 | đủ |
| 113 | TST-SEC-09 | REQ-N-06 | REQ-N-10 · REQ-N-13 | đủ |
| 114 | TST-UNIT-01 | — | REQ-N-19 | đủ |
| 115 | TST-UNIT-02 | REQ-F-07 | REQ-F-07 | đủ |
| 116 | TST-UNIT-03 | REQ-F-10 | REQ-F-10 | đủ |
| 117 | TST-UNIT-04 | — | — | không REQ nào trỏ tới (kiểm tra mục đích) |
| 118 | TST-UNIT-05 | REQ-F-11 | REQ-F-11 | đủ |
| 119 | TST-UNIT-06 | REQ-F-12 | — | đủ |
| 120 | TST-UNIT-07 | REQ-F-13 | — | đủ |
| 121 | TST-UNIT-08 | REQ-F-14 | — | đủ |
| 122 | TST-UNIT-09 | REQ-F-19 | — | đủ |
| 123 | TST-UNIT-10 | REQ-F-09 | REQ-F-09 | đủ |
| 124 | TST-UNIT-11 | — | REQ-F-21 | đủ |
| 125 | TST-UNIT-12 | REQ-F-01 | REQ-F-01 | đủ |
| 126 | TST-UNIT-13 | REQ-F-06 | REQ-F-06 | đủ |
| 127 | TST-UNIT-14 | REQ-F-05 | — | đủ |
| 128 | TST-UNIT-15 | REQ-F-18 | REQ-F-33 | đủ |
| 129 | TST-UNIT-16 | REQ-F-15 · REQ-F-16 · REQ-F-17 · REQ-F-39 | REQ-F-15 | đủ |
| 130 | TST-UNIT-17 | REQ-F-29 | — | đủ |
| 131 | TST-UNIT-18 | REQ-F-27 | — | đủ |
| 132 | TST-VAL-01 | REQ-F-30 · REQ-F-31 · REQ-N-14 | REQ-F-30 | đủ |
| 133 | TST-VAL-02 | REQ-F-31 · REQ-N-14 | — | đủ |
| 134 | TST-VAL-03 | REQ-N-14 | — | đủ |
| 135 | TST-VAL-04 | REQ-N-14 | — | đủ |
| 136 | TST-VAL-05 | REQ-F-26 · REQ-N-14 | — | đủ |
| 137 | TST-VAL-06 | REQ-F-25 · REQ-N-14 | — | đủ |
| 138 | TST-VAL-07 | REQ-F-36 · REQ-N-14 | — | đủ |
| 139 | TST-VAL-08 | REQ-F-44 · REQ-F-49 · REQ-N-14 | — | đủ |

## 10. Điểm mở của bản ghép

Các điểm dưới đây là việc còn lại của bản ghép này; không điểm nào được tự lấp bằng giá trị ước lượng (quy tắc 3 của bộ đặc tả: nhãn **U** + `VERIFY-BEFORE-USE`).

| # | Điểm mở | Vì sao còn mở | Chốt ở đâu | Người chốt | Cổng |
|---|---|---|---|---|---|
| 1 | Ngân sách hiệu năng và hồ sơ máy tham chiếu (p95 API, độ trễ bus, kích thước vùng thí điểm, giới hạn nạp dữ liệu) | chưa đo; mọi số hiện là **U** | P0-DEV-02; BM-API-01 ở [13] | R-ARCH, R-HUM | G0, G1 |
| 2 | KPI-09 (tiếp cận bệnh viện): chưa có công thức và đơn vị chốt | nguồn [02 §3.9] chưa nêu công thức; phải chọn một định nghĩa (thời gian tiếp cận hoặc chỉ số accessibility) | khi viết gói y tế ở [20 §6] và cập nhật bảng KPI | R-ARCH | G5 |
| 3 | Ngưỡng của KPI-12 (θ = 0,95), KPI-14 (W_thr = 2 h, ρ_pl ≈ 3 người/m²), KPI-15 (θ_low = 0,5) | giá trị ví dụ của nguồn, chưa hiệu chuẩn | hiệu chuẩn ở pha P6; ghi vào DAT-PRM | R-DATA, R-QA | G2 |
| 4 | NB-08…12, NB-16, NB-19 (bảy điều không-xây) | là thiết kế mới của bản ghép, chưa có văn bản gốc; cần người duyệt xác nhận hoặc bỏ | R-HUM xem §5 | R-HUM | trước P0 |
| 5 | KPI-16…25 (chỉ số đa ngành) | là định nghĩa mới theo gói ngành; công thức chi tiết ở [20 §4…§10] chưa có | đối chiếu khi doc 20 hoàn tất | R-ARCH | G5 |
| 6 | TTL và lưới citizen report; ngưỡng Cortex và OOD; timeout; sàn dịch vụ | ghi **U** ở §3 và §4 | P7, P9, P11 và DAT-PRM | R-AI, R-DATA | G3, G4, G5 |
| 7 | Truy vết §9: 30 TST chưa có REQ nào trỏ tới | là TST bất biến hoặc nền tảng, được phủ qua INV hoặc MOD | kiểm mục đích khi nghiệm thu | R-QA | G1 |
| 8 | Cột Phạm vi và Task của REQ-F | đã sinh lại từ PLAN (§3.1 và Phụ lục A.1); nếu PLAN đổi thì phải sinh lại, không sửa tay | công cụ sinh phụ lục của PLAN | R-ARCH | mọi cổng |
