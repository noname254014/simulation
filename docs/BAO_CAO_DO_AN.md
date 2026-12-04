# BÁO CÁO ĐỒ ÁN TỐT NGHIỆP / MÔN HỌC

**HANOI CITY OS — HỆ THỐNG MÔ PHỎNG VÀ PHÂN TÍCH ĐÔ THỊ**

*Hệ thống mô phỏng giao thông – thủy văn đa miền cho đô thị Hà Nội trên nền dữ liệu tổng hợp, có thể lặp lại và kiểm chứng vật lý.*

- **Giảng viên hướng dẫn:** [Họ tên giảng viên]
- **Nhóm thực hiện:** Nhóm [số nhóm]
- **Lớp / Khóa:** [lớp] — [khóa]
- **Ngày nộp:** [ngày/tháng/năm]
- **Phiên bản:** 2.0 — bản đầy đủ theo cấu trúc báo cáo chuẩn

> **Lưu ý phạm vi (đọc trước):** Tài liệu quy phạm `docs/project-guide/01_SYSTEM_ARCHITECTURE.md` và `02_MATH_AND_PHYSICS.md` mô tả tầm nhìn *Hanoi City OS* đầy đủ (nhiều microservice, MySQL + MongoDB + Redis, Docker, dữ liệu thật). Sản phẩm hiện thực trong repository là **bản prototype cục bộ** gồm: REST API Express/Mongoose, SPA Vite/React, và engine Python mô phỏng giao thông–thủy văn–tác động–phân tích trên dữ liệu **tổng hợp**. Báo cáo trình bày trung thực cả hai: kiến trúc quy phạm làm khung thiết kế, và hiện thực đã kiểm chứng bằng 211 unit test tự động.

---

# PHẦN ĐẦU — THÔNG TIN CHUNG

## THÀNH VIÊN VÀ PHÂN CÔNG

| STT | Họ và tên | MSSV | Vai trò | Tỷ trọng |
|-----|-----------|------|---------|----------|
| 1 | [Họ tên TV1] | [MSSV] | Frontend & trải nghiệm (`frontend/web`) | ~33% |
| 2 | [Họ tên TV2] | [MSSV] | Backend API, dữ liệu & vận hành (`backend/api`) | ~33% |
| 3 | [Họ tên TV3] | [MSSV] | Engine mô phỏng & toán–lý (`backend/python`) | ~34% |

**Phân công chi tiết:** xem [Phụ lục E](#phụ-lục-e--bảng-phân-công-công-việc).

## LỜI CẢM ƠN

[Nhóm xin chân thành cảm ơn giảng viên hướng dẫn [Họ tên] đã tận tình định hướng đề tài, góp ý kiến trúc và hỗ trợ trong suốt quá trình thực hiện đồ án. Nhóm cũng cảm ơn các thầy cô trong bộ môn đã truyền đạt nền tảng kiến trúc phần mềm và toán–lý mô phỏng cần thiết cho đề tài này.]

## NHẬN XÉT CỦA GIẢNG VIÊN

*(Giảng viên ghi nhận xét, đánh giá sau khi chấm — phần này để trống khi nộp.)*

## MỤC LỤC

- [Phần đầu — Thông tin chung](#phần-đầu--thông-tin-chung)
- [Chương 1. Tổng quan dự án](#chương-1-tổng-quan-dự-án-project-overview)
- [Chương 2. Phân tích yêu cầu](#chương-2-phân-tích-yêu-cầu-requirements-analysis)
- [Chương 3. Cơ sở lý thuyết và công nghệ](#chương-3-cơ-sở-lý-thuyết-và-công-nghệ-theoretical-foundation)
- [Chương 4. Thiết kế hệ thống](#chương-4-thiết-kế-hệ-thống-system-design)
- [Chương 5. Phương pháp và triển khai](#chương-5-phương-pháp-và-triển-khai-implementation)
- [Chương 6. Thuật toán, mô hình và xử lý chuyên sâu](#chương-6-thuật-toán-mô-hình-và-xử-lý-chuyên-sâu)
- [Chương 7. Kiểm thử và đánh giá](#chương-7-kiểm-thử-và-đánh-giá-testing--evaluation)
- [Chương 8. Kết quả và thảo luận](#chương-8-kết-quả-và-thảo-luận-results--discussion)
- [Chương 9. Kết luận và hướng phát triển](#chương-9-kết-luận-và-hướng-phát-triển)
- [Tài liệu tham khảo](#tài-liệu-tham-khảo)
- [Phụ lục A–F](#phụ-lục-a--mã-nguồn-quan-trọng) … [Phụ lục F](#phụ-lục-f--nhật-ký-phát-triển-dự-án)

## DANH MỤC HÌNH ẢNH, BẢNG BIỂU

**Hình:**

| Hình | Nội dung | Mục |
|---|---|---|
| H1.1 | Sơ đồ vòng lặp RE:ACT | 1.5 |
| H2.1 | Sơ đồ Use Case tổng quát | 2.7 |
| H3.1 | Sơ đồ kiến trúc tổng thể 3 tầng | 4.1 |
| H4.1 | Sơ đồ luồng CTM trên một link | 6.5 |
| H4.2 | Sơ đồ flood-lite 3 ô + bơm | 6.5 |
| H4.3 | Sơ đồ coupling hai chiều flood↔traffic | 6.6 |
| H4.4 | Sequence diagram chạy mô phỏng | 4.6 |
| H4.5 | Sơ đồ ERD MongoDB | 4.4 |
| H4.6 | Giao diện Dashboard | 8.3 |
| H4.7 | Giao diện viewer 3-D | 8.3 |
| H4.8 | Giao diện trang Phân tích | 8.3 |

**Bảng:**

| Bảng | Nội dung | Mục |
|---|---|---|
| B1.1 | Ánh xạ RE:ACT → hiện thực code | 1.5 |
| B2.1 | Yêu cầu chức năng FR-xx | 2.3 |
| B2.2 | Yêu cầu phi chức năng NFR-xx | 2.4 |
| B2.3 | Đặc tả Use Case UC-xx | 2.8 |
| B3.1 | So sánh lựa chọn công nghệ | 3.9–3.10 |
| B4.1 | Quy cách kiến trúc vs hiện thực | 4.1 |
| B4.2 | Danh sách REST endpoint | 4.8 |
| B6.1 | Các hàm chính engine Python | 6.6 |
| B7.1 | Kết quả kiểm thử các suite | 7.9 |
| B8.1 | So sánh mục tiêu vs đạt được | 8.5 |
| B9.1 | Hạn chế và hướng phát triển | 9.4–9.6 |

## DANH MỤC TỪ VIẾT TẮT

| Ký hiệu | Tiếng Việt / English | Giải thích |
|---|---|---|
| API | Application Programming Interface | Giao diện lập trình ứng dụng |
| BPR | Bureau of Public Roads | Hàm chi phí giao thông kinh điển |
| CFL | Courant–Friedrichs–Lewy | Điều kiện ổn định bước thời gian |
| CTM | Cell Transmission Model | Mô hình truyền ô giao thông |
| CSRF | Cross-Site Request Forgery | Tấn công giả mạo yêu cầu |
| EnKF | Ensemble Kalman Filter | Bộ lọc Kalman tổ hợp |
| ERD | Entity Relationship Diagram | Sơ đồ thực thể–quan hệ |
| HTTP | HyperText Transfer Protocol | Giao thức truyền siêu văn bản |
| IDF | Intensity–Duration–Frequency | Cường độ–thời gian–tần suất mưa |
| LP | Linear Programming | Lập trình tuyến tính |
| MVP | Minimum Viable Product | Sản phẩm khả dụng tối thiểu |
| NFR | Non-Functional Requirement | Yêu cầu phi chức năng |
| OPF | Optimal Power Flow | Tối ưu công suất lưới điện |
| PCU | Passenger Car Unit | Đơn vị quy đổi xe con |
| PoA | Price of Anarchy | Giá của sự hỗn loạn (UE/SO) |
| RBAC | Role-Based Access Control | Phân quyền theo vai trò |
| RE:ACT | Reason–Execute–Assess–Control–Track | Vòng lặp lõi đô thị |
| RTK Query | Redux Toolkit Query | Thư viện cache dữ liệu server |
| SCS-CN | Soil Conservation Service Curve Number | Phương pháp số cong thủy văn |
| SPA | Single Page Application | Ứng dụng một trang |
| SWE | Shallow Water Equation | Phương trình nước nông |
| TTL | Time To Live | Thời gian sống bản ghi |
| UE / SO | User Equilibrium / System Optimum | Cân bằng người dùng / tối ưu hệ thống |
| UQ | Uncertainty Quantification | Định lượng bất định |
| U | Uncalibrated | Nhãn: tham số chưa hiệu chuẩn |
| WS | WebSocket | Giao thức realtime |

---

# CHƯƠNG 1. TỔNG QUAN DỰ ÁN (PROJECT OVERVIEW)

## 1.1. Tên dự án

**Hanoi City OS — Hệ thống mô phỏng và phân tích đô thị Hà Nội** (đồ án môn học / đồ án tốt nghiệp, bản địa phương).

## 1.2. Bối cảnh hình thành dự án

Đô thị Hà Nội đang chịu áp lực đa miền đồng thời: giao thông đông đúc trên các hành lang chính, hệ thống thoát nước mưa thường xuyên quá tải trong mùa mưa bão, lưới điện phân phối căng thẳng giờ cao điểm, và chất lượng không khí suy giảm theo mật độ phương tiện. Các hệ thống này **không độc lập**: một trận mưa lớn làm chậm giao thông, tăng nhu cầu bơm thoát nước, và gián tiếp làm tăng phát thải do ùn tắc. Các công cụ quản lý hiện nay thường mô phỏng từng miền riêng lẻ, không phản ánh tương tác.

Đề tài đặt trong bối cảnh môn học về **kiến trúc hệ thống phần mềm và mô hình toán–lý ứng dụng**, yêu cầu sinh viên xây dựng một sản phẩm phần mềm hoàn chỉnh: có giao diện, backend, cơ sở dữ liệu, mô hình tính toán, kiểm thử và tài liệu.

## 1.3. Lý do lựa chọn đề tài

1. **Tính thời sự:** biến đổi khí hậu làm mưa cực đoan và ngập đô thị trở thành vấn đề cấp bách của Hà Nội.
2. **Tính liên môn:** đề tài kết hợp tự nhiên giữa kỹ thuật phần mềm (full-stack), toán học (mô hình động học, tối ưu, thống kê) và vật lý (thủy văn, khí động học khuếch tán).
3. **Khả năng kiểm chứng:** các mô hình kinh điển (CTM, SCS-CN, Manning, BPR, Webster) có công thức và giá trị tham chiếu rõ ràng — phù hợp để cài đặt và kiểm thử bằng golden values.
4. **Minh bạch học thuật:** dữ liệu tổng hợp + nhãn U buộc nhóm phải trung thực về giới hạn, tránh "ảo giác mô phỏng".

## 1.4. Vấn đề thực tiễn cần giải quyết

| Vấn đề | Mô tả | Cách đồ án tiếp cận |
|---|---|---|
| Ngập do mưa đô thị | Mưa → runoff → quá tải cống → ngập đường | SCS-CN + Flood-lite 3 ô + bơm hysteresis |
| Giao thông ùn tắc | Nhu cầu giờ cao điểm → sóng sốc trên link | CTM đa ô, bước 5 giây, CFL |
| Tương tác lũ–giao thông | Đường ngập làm giảm tốc độ/đóng làn | `impact.py` depth→impact factor + lọc hysteresis |
| Ra quyết định thiếu công cụ | Không có "sandbox" thử kịch bản an toàn | Scenario builder + replay deterministic + compare |
| Phân tích đa chiều | Một run cần nhiều góc nhìn (độ trễ, lũ, bất biến) | Endpoint `/analysis` 33 module |

## 1.5. Mục tiêu tổng quát

Xây dựng **vòng lặp RE:ACT** (*Reason–Execute–Assess–Control–Track*) khép kín cho một hành lang đô thị đại diện: người dùng mô tả kịch bản → hệ thống mô phỏng động học → đánh giá tác động đa miền → đề xuất/ghi nhận can thiệp → lưu vết audit và replay.

```mermaid
flowchart LR
    subgraph RE["RE — Reason & Execute"]
        R["Quan sát / kịch bản<br/>(demand, mưa, closure, bơm)"] --> E["Chạy mô phỏng<br/>CTM + Flood-lite + impact"]
    end
    subgraph ACT["ACT — Assess, Control, Track"]
        E --> A["Đánh giá<br/>metrics + 33 module phân tích"]
        A --> C["Can thiệp<br/>đóng link, bơm, tín hiệu"]
        C --> T["Theo dõi<br/>SimulationRun + AuditEvent + WS events"]
        T --> R
    end
    style RE fill:#11151d,stroke:#22d3ee,color:#e6eaef
    style ACT fill:#161b25,stroke:#22d3ee,color:#e6eaef
```

**Bảng 1.1 — Ánh xạ RE:ACT → hiện thực code:**

| Pha | Hiện thực | File |
|---|---|---|
| Reason | Form kịch bản SPA → `POST /api/v1/simulations` | `ScenarioEditorPage.tsx`, `simulationRoutes.ts` |
| Execute | API → Python `run_scenario()` | `simulatorClient.ts`, `simulator.py` |
| Assess | Metrics + `POST /api/v1/analysis` (33 module) | `analysis.py`, `analysisRoutes.ts` |
| Control | `closed_link_id`, `enable_pumps`, `demand_reduction_percent`, module signals/shield | `hydrology.py`, `signals.py`, `shield.py` |
| Track | `SimulationRun` + `AuditEvent` + WS `/ws` + replay | `models/`, `ws.ts`, `events.ts` |

## 1.6. Mục tiêu cụ thể

1. **Mô phỏng động học:** CTM giao thông bước 5 s, Flood-lite theo phút, coupling hai chiều flood↔traffic.
2. **Phân tích đa miền:** 33 module toán–lý (giao thông, thủy văn, lưới điện, không khí, tối ưu, UQ, game theory, ML-lite).
3. **Tái lập & kiểm chứng:** determinism theo seed, replay, compare, 15+ bất biến vật lý tự kiểm.
4. **Full-stack hoàn chỉnh:** auth + RBAC + CSRF + rate-limit, REST API, SPA responsive, WS realtime, MongoDB.
5. **Kiểm thử tự động:** 211 unit test Python + integration test Node — mọi module có unittest.

## 1.7. Đối tượng sử dụng

- **Sinh viên / người học:** thực hành mô hình hóa, đọc code thuật toán.
- **Giảng viên / người chấm:** đánh giá kiến trúc, toán–lý, chất lượng kỹ thuật.
- **Nhà nghiên cứu mô phỏng (tiềm năng):** sandbox thử nghiệm kịch bản what-if trên dữ liệu tổng hợp.
- *Không phải* hệ thống vận hành thật — không có người dùng cuối là cơ quan chức năng.

## 1.8. Phạm vi dự án

**Trong phạm vi:**
- Mạng giao thông synthetic 4 link + nút giao (hành lang đại diện).
- Lưu vực thủy văn 3 ô + cống + trạm bơm.
- Engine Python ~30 module toán + điều phối `analysis.py`.
- API REST đầy đủ, SPA 11 trang, viewer 3-D minh họa.
- Auth/RBAC/audit/WS/Redis tùy chọn.

**Ngoài phạm vi (thành thật):**
- Dữ liệu thật Hà Nội (OSM, trạm đo mưa, cảm biến) — mọi đầu vào là synthetic.
- Hiệu chuẩn tham số với quan trắc — mọi tham số chưa kiểm chứng giữ nhãn U.
- Triển khai production (TLS, deploy, backup tự động, email verification).
- Độ phủ toàn thành phố — chỉ một hành lang + 3 ô lũ đại diện.
- Geo-referencing viewer 3-D lên bản đồ thật.

## 1.9. Phương pháp thực hiện

| Giai đoạn | Phương pháp | Sản phẩm |
|---|---|---|
| 1. Khảo sát & quy phạm | Đọc đặc tả City OS, chọn MVP RE:ACT | `docs/project-guide/*`, DECISIONS.md |
| 2. Nền tảng | Auth + RBAC + MongoDB + REST khung | `backend/api` |
| 3. Engine lõi | CTM → SCS-CN/flood-lite → impact → coupling | `backend/python` lõi |
| 4. Mở rộng toán | Batch module theo § đặc tả + golden-value tests | ~30 module + `analysis.py` |
| 5. Frontend | SPA đầy đủ + viewer 3-D + WS + hiệu ứng | `frontend/web` |
| 6. Kiểm thử & tài liệu | unittest, integration test, viết docs/báo cáo | 211 tests, README, OPERATIONS, báo cáo này |

Nguyên tắc xuyên suốt: **single-writer** (engine Python là nguồn trạng thái duy nhất), **mediated coupling** (frontend↔engine chỉ qua API + token nội bộ), **determinism** (seed → kết quả tái lập bit-perfect).

## 1.10. Kết quả dự kiến

Sản phẩm bàn giao: repository đầy đủ source code, hướng dẫn cài đặt/vận hành, 211 test tự động pass, demo trực tiếp trên local, và báo cáo này. *Kết quả thực tế đối chiếu ở Chương 8.*

---

# CHƯƠNG 2. PHÂN TÍCH YÊU CẦU (REQUIREMENTS ANALYSIS)

## 2.1. Khảo sát hiện trạng

| Hiện trạng | Vấn đề | Khoảng trống đồ án lấp |
|---|---|---|
| Công cụ mô phỏng giao thông (VISSIM, SUMO) | Đắt, đóng, không coupling thủy văn | Engine mở, coupling flood↔traffic sẵn có |
| Mô hình thủy văn riêng lẻ (HEC-HMS, MIKE) | Không nối với giao thông | Flood-lite + impact.py trong cùng run |
| Số liệu Hà Nội phân tán | Khó tiếp cận, giấy phép hạn chế | Dùng dữ liệu synthetic có nhãn, chừa chỗ ingestion |
| Đồ án sinh viên thường chỉ làm 1 module | Thiếu tích hợp full-stack | Full-stack: API + SPA + engine + test + docs |

## 2.2. Phân tích vấn đề

Bài toán cốt lõi: **cho một kịch bản can thiệp (đóng đường, bật bơm, giảm demand, mưa lớn), dự đoán hệ quả đa miền một cách tất định và kiểm chứng được.** Bài toán phụ: quản lý kịch bản/run của nhiều người dùng với phân quyền; hiển thị kết quả trực quan gồm cả không gian 3-D.

## 2.3. Yêu cầu chức năng (FR)

| ID | Yêu cầu | Hiện thực | Trạng thái |
|---|---|---|---|
| FR-01 | Đăng ký/đăng nhập/đăng xuất, phiên cookie HttpOnly | `authRoutes.ts`, `AuthContext.tsx` | ✅ |
| FR-02 | Quản lý kịch bản CRUD (tạo/sửa/xóa của owner) | `scenarioRoutes.ts`, `ScenariosPage` | ✅ |
| FR-03 | Validate đầu vào kịch bản trước khi chạy | `POST /simulations/validate` | ✅ |
| FR-04 | Chạy mô phỏng (CTM + flood-lite + impact) | `POST /simulations`, `run_scenario()` | ✅ |
| FR-05 | Xem chi tiết run: metrics, chuỗi thời gian, biểu đồ | `RunDetailPage`, `GET /simulations/:id` | ✅ |
| FR-06 | Replay deterministic + so sánh 2 run | `POST /:id/replay`, `GET /compare` | ✅ |
| FR-07 | Phân tích chuyên sâu 33 module | `POST /analysis`, `AnalysisPage` | ✅ |
| FR-08 | Xem mạng lưới/bồn chứa/contracts | `dataRoutes.ts`, `NetworkPage` | ✅ |
| FR-09 | Viewer 3-D với overlay mô phỏng | `Globe3DPage` (three.js) | ✅ (minh họa) |
| FR-10 | Realtime cập nhật run qua WebSocket | `/ws` + `runEvents.ts` | ✅ |
| FR-11 | Quản trị: danh sách user, đổi role, audit log | `adminRoutes.ts`, `AdminPage` | ✅ |
| FR-12 | Ingestion dữ liệu ngoài (OSM, trạm đo) | — | ❌ lộ trình |
| FR-13 | Per-tick delta streaming (REQ-F-23 đầy đủ) | chỉ lifecycle events | ⚠️ một phần |

## 2.4. Yêu cầu phi chức năng (NFR)

| ID | Yêu cầu | Cách đáp ứng | Đo lường |
|---|---|---|---|
| NFR-01 | Bảo mật: hash mật khẩu, token hash, CSRF, RBAC server-side | bcrypt 12, `AuthSession` chỉ lưu hash, `sameOrigin` middleware | `test_auth_database` |
| NFR-02 | Tin cậy: mọi run deterministic theo seed | `_keyed_demand_factor`, digest SHA-256 output | `test_simulator` |
| NFR-03 | Hiệu năng: API phản hồi nhanh cho prototype | rate-limit, `sendFile` STL stream, payload limit 64kb | smoke tests |
| NFR-04 | Khả dụng cục bộ: chạy không cần Redis/Docker | Redis optional `REDIS_URL`, MongoDB local | OPERATIONS.md |
| NFR-05 | Khả bảo trì: mỗi module có unittest | 211 Python tests + npm test | Chương 7 |
| NFR-06 | Minh bạch: nhãn U/synthetic trên mọi tham số | `validity` blocks trong kết quả, docs | — |
| NFR-07 | Accessibility cơ bản | `:focus-visible`, `prefers-reduced-motion`, semantic HTML | review UI |

## 2.5. Đặc tả nghiệp vụ

**Luồng nghiệp vụ chính — "Chạy kịch bản what-if":**

1. Analyst tạo Scenario (name + inputs: seed, duration, demand, mưa/CN/IDF, closed_link, reduction, pumps, coupling).
2. Hệ thống validate → trả normalized input hoặc problem+json 422.
3. Analyst bấm "Chạy" → API gọi engine → lưu SimulationRun (snapshot + result + sha256) → phát WS events.
4. Analyst xem metrics/biểu đồ, replay để kiểm chứng, compare 2 phương án.
5. Analyst chạy `/analysis` chọn module → nhận JSON chuyên sâu (không persist).

**Quy tắc nghiệp vụ then chốt:**
- Owner-scoping: user chỉ thấy/sửa run & scenario của mình; admin xem tất cả.
- Mutation bắt buộc same-origin (chống CSRF); analyst+ mới được mutate.
- Mọi kết quả kèm `validity` (giới hạn mô hình) và `output_sha256`.

## 2.6. Đối tượng và vai trò người dùng

```mermaid
flowchart LR
    V["viewer<br/>chỉ đọc"] --> A["analyst<br/>+ tạo/chạy/phân tích"]
    A --> AD["admin<br/>+ quản trị user/audit"]
```

| Vai trò | Nguồn gốc | Quyền |
|---|---|---|
| `viewer` | *chưa có cơ chế gán* (chỉ định qua DB) | GET mọi endpoint |
| `analyst` | tự đăng ký (mặc định) | + POST/PATCH/DELETE scenario, run, validate, analysis |
| `admin` | `npm run db:seed-admin` + `ADMIN_*` env | + `/admin/*`: users, role, audit |

## 2.7. Use Case Diagram

```mermaid
flowchart LR
    subgraph Actors["Tác nhân"]
        U1["Khách"] & U2["Analyst"] & U3["Admin"]
    end
    subgraph Sys["Hanoi City OS"]
        UC1(("Đăng ký/Đăng nhập"))
        UC2(("Quản lý kịch bản"))
        UC3(("Validate đầu vào"))
        UC4(("Chạy mô phỏng"))
        UC5(("Xem kết quả/biểu đồ"))
        UC6(("Replay & So sánh"))
        UC7(("Phân tích 33 module"))
        UC8(("Viewer 3-D"))
        UC9(("Nhận WS events"))
        UC10(("Quản trị user/audit"))
    end
    U1 --> UC1
    U2 --> UC2 & UC3 & UC4 & UC5 & UC6 & UC7 & UC8
    U2 -.->|"tự động"| UC9
    U3 --> UC10
    UC4 -.->|"include"| UC3
    UC5 -.->|"include"| UC9
```

## 2.8. Đặc tả từng Use Case (chính)

**UC-04 — Chạy mô phỏng**

| Mục | Nội dung |
|---|---|
| Actor | Analyst, Admin |
| Trigger | Submit form scenario hoặc chọn scenario đã lưu → "Chạy" |
| Precondition | Đã đăng nhập; scenario hợp lệ |
| Luồng chính | 1. Client POST `/api/v1/simulations` {scenarioId hoặc inputs} → 2. API kiểm same-origin + role + ownership → 3. `simulatorClient.run()` → Python `POST /internal/v1/simulations/run` (Bearer token) → 4. `run_scenario()` tính CTM+flood+impact → 5. API lưu `SimulationRun`, `emitRunEvent(completed)` → 6. Trả run document |
| Luồng phụ | Input sai → 422 problem+json; engine lỗi → 500 + `run.failed` event; timeout → rate-limit |
| Postcondition | Run persist, có `output_sha256`, metrics, series |

**UC-07 — Phân tích module**

| Mục | Nội dung |
|---|---|
| Actor | Analyst, Admin |
| Input | `{scenario hoặc runId, modules[], params{}}` |
| Luồng | `POST /api/v1/analysis` → whitelist 33 tên → Python `/internal/v1/analysis` → `run_scenario` 1 lần → áp từng module → lỗi module cô lập trong `module_errors` |
| Đặc điểm | Compute-on-demand, không persist; rate-limit 10/phút |

## 2.9. User Stories

| ID | Vai trò | Tôi muốn | Để |
|---|---|---|---|
| US-01 | Analyst | Tạo kịch bản mưa lớn + đóng một link | Xem giao thông và ngập thay đổi thế nào |
| US-02 | Analyst | Chạy lại cùng kịch bản | Chắc chắn kết quả tái lập (determinism) |
| US-03 | Analyst | So sánh 2 phương án can thiệp | Chọn phương án delay/lũ thấp hơn |
| US-04 | Analyst | Chạy module phân tích chuyên sâu | Kiểm tra bất biến, PoA, resilience… |
| US-05 | Analyst | Xem diễn biến trên mô hình 3-D | Trực quan hóa trực tiếp |
| US-06 | Admin | Đổi role user, xem audit | Quản trị hệ thống |
| US-07 | Viewer | Xem kết quả không chỉnh sửa | Học/nghiên cứu |

## 2.10. Các ràng buộc hệ thống

| Ràng buộc | Giá trị | Nguồn |
|---|---|---|
| CTM dt | 5 giây/bước; phải thỏa CFL | `simulator.py` |
| Flood-lite | 1 phút/bước; multirate 12 substep CTM/phút | `multirate_coupling.py` |
| Password | 10–128 ký tự, bcrypt 12 | `authService.ts` |
| Payload API | ≤ 64 kb JSON | `app.ts` |
| Session | cookie HttpOnly, TTL MongoDB | `AuthSession` |
| Simulator token | server-only, loopback | `HCOS_SIMULATOR_*` |
| Môi trường | Node 24+, Python 3.10+, MongoDB local | README |
| Không Docker/Redis bắt buộc | — | AGENTS.md |

---

# CHƯƠNG 3. CƠ SỞ LÝ THUYẾT VÀ CÔNG NGHỆ (THEORETICAL FOUNDATION)

## 3.1. Các kiến thức nền tảng

- **Mô hình hóa dòng chảy giao thông:** CTM (Daganzo), hàm chi phí BPR, cân bằng Wardrop UE/SO, điều khiển tín hiệu Webster & Max-Pressure.
- **Thủy văn đô thị:** phương pháp số cong SCS-CN, phân phối mưa IDF alternating-block, phương trình Manning, mô phỏng bể chứa + bơm.
- **Vật lý sóng nông:** Saint-Venant 1-D/2-D, flux Rusanov.
- **Thống kê & UQ:** EnKF, Monte Carlo, bất biến vật lý, chỉ số đánh giá mô hình (GEH, RMSE, NSE, PoA).
- **Tối ưu & ra quyết định:** LP (HiGHS), NSGA-II, Shapley, Bayesian game, mean-field game, CMDP, shield synthesis.
- **Kiến trúc phần mềm:** REST, WebSocket, RBAC, event-driven, deterministic simulation.

## 3.2. Thuật toán sử dụng

| Nhóm | Thuật toán | Module |
|---|---|---|
| Giao thông | CTM Godunov-type, water-filling nút, BPR, UE xấp xỉ lặp, max-pressure + spillback + min-green, Webster fixed-time, green-wave | `simulator.py`, `assignment.py`, `signals.py` |
| Thủy văn | SCS-CN incremental, alternating-block IDF, routing cống/bể, hysteresis bơm | `hydrology.py` |
| Coupling | Multirate 2 nhịp (flood 1 phút ↔ CTM 5 giây), depth→impact + lọc hysteresis | `multirate_coupling.py`, `impact.py` |
| Tối ưu | LP qua scipy/HiGHS (pump-ahead, DC-OPF), NSGA-II, merit-order dispatch | `optimize.py`, `nsga2.py`, `powergrid.py` |
| UQ/Đồng hóa | EnKF perturbed-observation (có feedback vào solver lũ), Monte Carlo | `assimilation.py` |
| Game/RA | Shapley (exact+sampling), Bayesian Nash, LQ MFG, Stackelberg enumerate, CMDP VI | `equilibrium.py`, `games.py`, `shield.py` |
| ML-lite | R-GCN forward, conformal-lite, bandit-lite | `rgcn.py`, `conformal.py`, `bandit.py` |
| Kiểm chứng | 15+ bất biến, MMS (phương pháp nghiệm chế tạo), SI diagnostic (Lie derivative) | `invariants.py`, `mms.py`, `si.py` |

## 3.3. Cơ sở toán học (công thức cốt lõi)

**CTM — dòng chảy qua mặt cắt:** số xe truyền giữa hai ô kề trong `dt` bị chặn bởi cung (demand) và cầu (receiving):

```
y_ij = min( S_i , R_j , N_ij )
S_i = min( v_f·k_i·dt , (w/k_j)·(k_j − k_i)·dt , Q_max·dt )   # supply
R_j = min( Q_max·dt , (w/k_i)·(k_i − k_j)·dt )               # receiving
```

với `k` mật độ (xe/km), `w` tốc độ sóng giật, `v_f` tốc độ tự do, `Q_max` dòng bão hòa. Điều kiện ổn định **CFL**: `v_f·dt/L ≤ 1`.

**SCS-CN:** `S = 25400/CN − 254` (mm); `Q = (P − 0.2S)²/(P + 0.8S)` khi `P > 0.2S`, ngược lại `Q = 0`.

**Manning đầy ống:** `Q = (1/n)·A·R^(2/3)·S^(1/2)`.

**BPR:** `t = t₀·(1 + α(v/c)^β)`, α = 0.15, β = 4.

**Webster:** `G_i = C·(y_i / Σy) + l_i·Δt_adj` — chia xanh theo tỷ trọng lưu lượng bão hòa.

**Impact hysteresis:** `f_t = f_{t-1} + α_up·(target − f_{t-1})` khi tăng, `α_down` khi giảm — nước dâng/rút bất đối xứng.

**EnKF:** `X^a = X^f + K(P_obs − HX^f)`, `K = P^f Hᵀ(HP^fHᵀ + R)⁻¹` — bản perturbed-observation, covariance mẫu.

## 3.4. Cơ sở vật lý

- **Động học dòng xe (kinematic wave):** xe là chất lưu không nén yếu, mật độ–dòng chảy quan hệ tam giác.
- **Thủy văn:** mưa → tổn thất → runoff (SCS-CN); routing qua cống theo Manning; bể chứa tích phân `dV/dt = inflow − outflow − pump`.
- **Khuếch tán khí:** Gaussian plume mặt đất + cân bằng quang hóa Leighton cho NO/NO₂/O₃.
- **Sóng nông:** Saint-Venant bảo toàn khối lượng & động lượng, Rusanov flux.

## 3.5. Ngôn ngữ lập trình

| Thành phần | Ngôn ngữ | Phiên bản |
|---|---|---|
| Engine mô phỏng | Python | 3.10+ (stdlib + numpy/scipy/sympy) |
| API backend | TypeScript (Node) | Node 24+, Express 5 |
| Frontend | TypeScript + React | Vite, React Router, RTK Query |
| 3-D viewer | TypeScript + three.js | STL loader |
| Test | `unittest` (Py), `node --test` (TS) | — |

## 3.6. Framework và thư viện

| Lớp | Thư viện | Vai trò |
|---|---|---|
| Frontend | React 19, Vite, RTK Query, React Router, anime.js 4, three.js | UI, data cache, routing, motion, 3-D |
| API | Express 5, Mongoose, bcryptjs, cookie-parser, helmet, ws, ioredis (optional) | REST, ODM, auth, WS hub |
| Python | numpy, scipy (HiGHS LP), sympy (SI), stdlib http.server | Tính toán, LP, chẩn đoán |

## 3.7. Cơ sở dữ liệu

MongoDB (local), 5 collection — chi tiết ERD ở mục 4.4. Session dùng token hash + TTL index; không lưu mật khẩu/ token thô.

## 3.8. Công cụ phát triển

VS Code/Cursor, Git (branch `public-release` → `main`), npm workspaces, `tsx`, Vite dev proxy (`/api`, `/ws`), unittest, Mermaid cho sơ đồ.

## 3.9. Lý do lựa chọn công nghệ

| Lựa chọn | Lý do |
|---|---|
| Python cho engine | Hệ sinh thái khoa học (numpy/scipy/sympy), dễ đọc thuật toán cho đồ án |
| TypeScript/Express cho API | Type safety xuyên suốt với SPA, hệ sinh thái quen thuộc |
| MongoDB | Linh hoạt schema cho `result`/`scenarioSnapshot` lồng nhau; TTL index cho session |
| React + RTK Query | Cache/tag invalidation tích hợp WS events |
| three.js | Viewer 3-D nhẹ, STL loader sẵn |
| Không Docker/Kafka | Đồ án local, giảm độ phức tạp vận hành |

## 3.10. So sánh với giải pháp thay thế

| Phương án | Ưu | Nhược | Quyết định |
|---|---|---|---|
| SUMO/VISSIM cho giao thông | Mô phỏng vi mô chi tiết | Không coupling thủy văn, không API tích hợp sẵn, không deterministic seed đơn giản | ❌ — chọn CTM tự cài để kiểm soát toàn chuỗi |
| HEC-HMS/MIKE cho lũ | Vật lý đầy đủ | Nặng, không nối giao thông | ❌ — Flood-lite đủ cho MVP |
| PostGIS/PostgreSQL | GIS thật, spatial query | Phức tạp hóa đồ án | ❌ — MongoDB đủ; georef là lộ trình |
| Microservices + Docker (quy phạm) | Scale, cô lập | Quá nặng cho đồ án 3 người | ⚠️ — giữ ranh giới module trong 2 process (Node + Python) |

---

# CHƯƠNG 4. THIẾT KẾ HỆ THỐNG (SYSTEM DESIGN)

## 4.1. Kiến trúc tổng thể

```mermaid
flowchart TB
    subgraph CLIENT["Tầng trình duyệt"]
        SPA["SPA React+Vite<br/>11 trang, RTK Query"]
        WSCL["WS client<br/>runEvents.ts"]
        GL["three.js viewer<br/>Globe3DPage"]
    end
    subgraph API["backend/api — Express 5"]
        REST["REST /api/v1<br/>8 nhóm route"]
        WSHUB["WS hub /ws"]
        MW["middleware:<br/>sameOrigin · auth · RBAC · rateLimit · problem+json"]
        BUS["events.ts bus<br/>+ redis.ts optional"]
        SC["simulatorClient.ts<br/>(token server-only)"]
    end
    subgraph ENG["backend/python — engine"]
        SRV["server.py<br/>loopback + token"]
        CORE["simulator · hydrology<br/>impact · multirate_coupling"]
        MODS["~30 module toán<br/>+ analysis.py (33 whitelist)"]
    end
    subgraph DB["MongoDB"]
        C1[("User")] & C2[("AuthSession")] & C3[("Scenario")] & C4[("SimulationRun")] & C5[("AuditEvent")]
    end
    SPA & WSCL & GL --> MW
    MW --> REST --> SC
    REST --> DB
    SC -->|"Bearer HCOS_SIMULATOR_TOKEN"| SRV
    SRV --> CORE & MODS
    BUS --> WSHUB --> WSCL
    BUS -.->|"REDIS_URL"| R[("Redis pub/sub<br/>optional")]
```

**Bảng 4.1 — Quy cách kiến trúc vs hiện thực:**

| Quy phạm (`01_SYSTEM_ARCHITECTURE.md`) | Hiện thực | Đánh giá |
|---|---|---|
| `svc-api` (REST+WS, auth, điều phối) | `backend/api` Express 5 | ✅ tương đương vai trò |
| `svc-sim` (vòng lặp mô phỏng) | `backend/python` HTTP nội bộ | ✅ vai trò tương đương, khác đóng gói |
| `svc-ingest` (connector OSM/thời tiết) | chưa có | ❌ lộ trình |
| `svc-cortex` (AI quyết định) | module toán thay thế (bandit/shield/sectorpack) | ⚠️ một phần |
| MySQL `hcos_core` + Mongo `hcos_ts` + Redis Streams | MongoDB duy nhất + Redis optional cho WS | ⚠️ đơn giản hóa có chủ đích |
| Docker Compose, CI/CD | chạy trực tiếp npm+python | ❌ lộ trình |

## 4.2. Kiến trúc Frontend

```mermaid
flowchart LR
    subgraph RT["React tree"]
        APP["App.tsx<br/>routes + guards"] --> SHELL["AppShell<br/>sidebar + topbar + WS hook"]
        SHELL --> P1["DashboardPage"] & P2["ScenariosPage<br/>ScenarioEditorPage<br/>ScenarioDetailPage"] & P3["RunsPage<br/>RunDetailPage"] & P4["AnalysisPage"] & P5["NetworkPage"] & P6["Globe3DPage"] & P7["AdminPage"] & P8["AuthPage"]
    end
    subgraph DATA["Data layer"]
        RTK["api.ts — RTK Query<br/>tagTypes: Auth·Scenario·Run·Admin"]
        WS["runEvents.ts<br/>subscribe → invalidateTags(['Run'])"]
        AN["animate.ts<br/>anime.js v4 helpers"]
    end
    P1 & P2 & P3 & P4 & P5 & P6 & P7 --> RTK
    SHELL --> WS
    RTK & WS & AN -.->|"REST /api/v1 + WS /ws"| API["backend/api"]
```

Điểm thiết kế chính:
- **Một nguồn dữ liệu:** mọi server-state qua RTK Query; WS events chỉ `invalidateTags` → refetch, không duplicate state.
- **Route guard 2 lớp:** client ẩn nav theo role + server enforce 403 (viewer bị chặn admin client-side *và* server-side).
- **Design system:** `styles.css` ~630 dòng, token `:root` tập trung, theme "field instrument" một accent cyan; hiệu ứng anime.js tôn trọng `prefers-reduced-motion`.

## 4.3. Kiến trúc Backend

Phân lớp trong `backend/api/src`:

```mermaid
flowchart TB
    subgraph IN["Entry"]
        IDX["index.ts<br/>http server + attachWebSocket"]
        APP["app.ts<br/>helmet · json64k · cookieParser<br/>/api/v1 router · static WEB_DIST · errorHandler"]
    end
    subgraph RT["routes/"]
        R1["authRoutes"] & R2["scenarioRoutes"] & R3["simulationRoutes"] & R4["analysisRoutes"] & R5["dataRoutes"] & R6["adminRoutes"]
    end
    subgraph MW["middleware/"]
        M1["sameOrigin (CSRF)"] & M2["requireAuth"] & M3["requireRole"] & M4["rateLimit"]
    end
    subgraph SVC["services/ + lib/"]
        S1["authService<br/>sessions"] & S2["simulatorClient"] & S3["events.ts · redis.ts"]
    end
    subgraph DBL["models/ (Mongoose)"]
        D1["User · AuthSession · Scenario<br/>SimulationRun · AuditEvent"]
    end
    IDX --> APP --> RT --> MW --> SVC --> DBL
    SVC -->|"loopback HTTP + token"| PY["backend/python/server.py"]
```

`backend/python` tổ chức phẳng theo module toán (mỗi file = một miền), `server.py` expose `POST /internal/v1/simulations/{run,validate}` và `/internal/v1/analysis` + `/internal/v1/health` — tất cả bắt buộc Bearer token.

## 4.4. Thiết kế cơ sở dữ liệu (ERD)

```mermaid
erDiagram
    USER ||--o{ AUTHSESSION : has
    USER ||--o{ SCENARIO : owns
    USER ||--o{ SIMULATIONRUN : owns
    SCENARIO ||--o{ SIMULATIONRUN : snapshot_in
    USER ||--o{ AUDITEVENT : acts

    USER {
        ObjectId id PK
        string name
        string email UK
        string passwordHash
        string role "viewer|analyst|admin"
    }
    AUTHSESSION {
        ObjectId id PK
        ObjectId userId FK
        string tokenHash UK
        date expiresAt TTL
    }
    SCENARIO {
        ObjectId id PK
        ObjectId ownerId FK
        string name
        string description
        object inputs "seed,duration,demand,rain,CN,IDF,<br/>closed_link,reduction,pumps,coupling"
    }
    SIMULATIONRUN {
        ObjectId id PK
        ObjectId ownerId FK
        ObjectId scenarioId FK
        object scenarioSnapshot
        object result "metrics,series,sha256,validity"
        date createdAt
    }
    AUDITEVENT {
        ObjectId id PK
        ObjectId actorId FK
        string action
        object detail
        date createdAt
    }
```

Nguyên tắc: `AuthSession` chỉ lưu **hash** của token (lộ DB cũng không dùng được); TTL index tự xóa session hết hạn; `SimulationRun.result` là `Mixed` vì schema kết quả engine tiến hóa theo module — đánh đổi linh hoạt vs strict schema, được kiểm soát bằng `output_sha256` + `validity`.

## 4.5. Sơ đồ lớp (module map)

```mermaid
flowchart TB
    subgraph API_L["backend/api/src"]
        APP2["app.ts"] --> RTR["routes/*Routes.ts"]
        RTR --> AUTH2["services/authService.ts"]
        RTR --> SIMC["services/simulatorClient.ts"]
        RTR --> EV["lib/events.ts"] --> RD["lib/redis.ts"]
        RTR --> MD["models/*.ts"]
        WSH["ws.ts"] --> EV
    }
    subgraph PY_L["backend/python"]
        SRV2["server.py"] --> SIM2["simulator.py"]
        SIM2 --> HYD["hydrology.py"]
        SIM2 --> IMP["impact.py"]
        SIM2 --> MRC["multirate_coupling.py"]
        SIM2 --> ASN["assignment.py"] & SIG["signals.py"]
        ANA["analysis.py"] --> SIM2 & HYD & IMP & MRC
        ANA --> M30["~30 module:<br/>nsga2 · shallowwater(2d) · powergrid<br/>airquality · optimize · shield · si<br/>rgcn · sectorpack · assimilation<br/>equilibrium · games · invariants…"]
        TST["tests/*.py — 21 files"] -.->|"unittest"| PY_L
    end
    SIMC -->|"HTTP+token"| SRV2
```

## 4.6. Sơ đồ tuần tự — chạy mô phỏng (UC-04)

```mermaid
sequenceDiagram
    participant B as Browser (SPA)
    participant A as Express API
    participant P as Python engine
    participant D as MongoDB
    participant W as WS hub

    B->>A: POST /api/v1/simulations {inputs}
    A->>A: sameOrigin + requireAuth + requireRole
    A->>P: POST /internal/v1/simulations/validate
    P-->>A: normalized input (hoặc 422)
    A->>P: POST /internal/v1/simulations/run (Bearer token)
    P->>P: emitRunEvent(started) → run_scenario()<br/>CTM 5s + flood-lite 1min + impact
    P-->>A: EngineResult JSON
    A->>D: insert SimulationRun + AuditEvent
    A->>W: emitRunEvent(completed)
    W-->>B: broadcast {type:"simulation.run.completed"}
    A-->>B: 200 + run document
    B->>B: invalidateTags(["Run"]) → refetch
```

## 4.7. Sơ đồ hoạt động — pipeline mô phỏng một phút

```mermaid
flowchart TD
    S([Bắt đầu phút m]) --> R{"Mưa IDF?<br/>uniform hay block"}
    R -->|"có"| CN["SCS-CN incremental<br/>→ runoff mm"]
    R -->|"không"| CN2["runoff = 0"]
    CN & CN2 --> RT["Route qua cống/bể<br/>Manning + pump hysteresis"]
    RT --> DP["depths_m per ô lũ"]
    DP --> IMP["impact.py:<br/>depth → factor (hysteresis)"]
    IMP --> CTM["CTM: 12 substep × 5s<br/>link speeds × factors<br/>warm-start queue"]
    CTM --> MET["metrics phút m:<br/>vehicles, speed, delay"]
    MET --> REV["vehicles → extra runoff<br/>phút m+1 (coupling 2 chiều)"]
    REV --> S2([Phút m+1 … duration])
```

## 4.8. Thiết kế API

Base: `/api/v1` (same-origin cookie) + `/internal/v1` (Bearer token, loopback). Lỗi trả **RFC 7807 problem+json**. Bảng endpoint đầy đủ: [Phụ lục C](#phụ-lục-c--api-documentation).

| Nhóm | Endpoint chính | Role |
|---|---|---|
| Auth | `POST /auth/register|login`, `GET /auth/me`, `POST /auth/logout` | public/auth |
| Health/Assets | `GET /health`, `GET /assets/hanoi-terrain.stl` | public/auth |
| Data | `GET /network`, `/basin`, `/contracts` | auth |
| Scenario | `GET|POST /scenarios`, `GET|PATCH|DELETE /scenarios/:id` | owner; mutate: analyst+ |
| Simulation | `POST /simulations/validate`, `GET /simulations`, `POST /simulations`, `GET /simulations/:id`, `POST /:id/replay`, `GET /compare` | owner; mutate: analyst+ |
| Analysis | `POST /analysis` (33 module whitelist) | analyst+ (10 req/phút) |
| Admin | `GET /admin/users`, `PATCH /admin/users/:id/role`, `GET /admin/audit` | admin |
| WS | `GET /ws` (upgrade, cookie auth) | auth |

## 4.9. Thiết kế giao diện người dùng (UI/UX)

- **Layout:** sidebar 248px (brand + nav 7 mục + service-state) + topbar sticky (breadcrumb + profile) + content max-width 1440px.
- **Design tokens:** nền `#0a0d12`, panel `#11151d`, một accent `#22d3ee`, semantic green/amber/red; radius 12/8px; Be Vietnam Pro + JetBrains Mono.
- **Nguyên tắc:** một accent duy nhất (không gradient tím), hairline borders, metric card có thanh accent trái, count-up số, stagger-entrance mỗi route, sparkline SVG, viewer 3-D với playback + layer toggles.
- **States:** loading skeleton/spinner, empty state, notice 4 tone, error problem+json → thông báo tiếng Việt.

## 4.10. Thiết kế luồng xử lý dữ liệu

- **Ghi:** mọi mutation → same-origin check → validate (zod-like thủ công) → service → Mongo → AuditEvent → response.
- **Đọc:** RTK Query cache theo tag; WS event → invalidate → refetch (single source of truth).
- **Engine:** request → `validate_request` → topology → run → `EngineResult` (metrics + series + validity + sha256) → API bọc thành `SimulationRun`.

## 4.11. Thiết kế bảo mật và phân quyền

| Lớp | Cơ chế |
|---|---|
| Transport | loopback dev; TLS là lộ trình |
| Session | opaque token ngẫu nhiên → hash trong DB, HttpOnly cookie, TTL |
| CSRF | `sameOrigin` middleware kiểm `Sec-Fetch-Site`/Origin cho mutation |
| AuthZ | `requireAuth` + `requireRole("analyst","admin")` server-side mọi route nhạy cảm |
| Ownership | query theo `ownerId` = session user (admin ngoại lệ) |
| Secrets | `HCOS_SIMULATOR_TOKEN`, `ADMIN_PASSWORD`, `MONGODB_URI` chỉ trong `.env` server; helmet headers; không log secret |
| Rate limit | login/register limiter, run limiter, analysis 10/phút |
| Audit | `AuditEvent` cho hành động admin/nhạy cảm |

---

# CHƯƠNG 5. PHƯƠNG PHÁP VÀ TRIỂN KHAI (IMPLEMENTATION)

## 5.1. Cấu trúc thư mục dự án

```
simulation-public-release/
├── backend/
│   ├── api/                  # Express 5 + TS (TV2)
│   │   ├── src/{app,index,ws,db,seedAdmin}.ts
│   │   ├── src/{routes,services,middleware,models,lib,types}/
│   │   └── package.json
│   └── python/               # Engine mô phỏng (TV3)
│       ├── server.py         # HTTP loopback + token
│       ├── simulator.py hydrology.py impact.py
│       ├── assignment.py signals.py multirate_coupling.py
│       ├── analysis.py       # điều phối 33 module
│       ├── <~30 module toán>.py
│       └── tests/            # 21 file unittest
├── frontend/web/             # SPA (TV1)
│   ├── src/{main,App}.tsx
│   ├── src/api/api.ts        # RTK Query
│   ├── src/{pages,components,lib,auth}/
│   ├── vite.config.ts        # proxy /api + /ws
│   └── index.html
├── docs/                     # API.md OPERATIONS.md PROGRESS.md
│   ├── project-guide/        # DECISIONS STATUS MATH_AND_PHYSICS…
│   └── BAO_CAO_DO_AN.md      # báo cáo này
├── README.md HANDOFF.md TESTING.md .env.example AGENTS.md
└── package.json              # npm workspaces root
```

## 5.2. Môi trường phát triển

| Thành phần | Yêu cầu |
|---|---|
| Node.js | 24+ (npm workspaces) |
| Python | 3.10+ (`numpy`, `scipy`, `sympy` — xem requirements nếu có) |
| MongoDB | local, URI trong `.env` |
| OS | Windows/Linux/macOS (dev trên Windows) |
| Redis | *tùy chọn* — chỉ khi muốn fan-out WS đa instance |

## 5.3. Cài đặt và cấu hình

```powershell
# 1. Cài dependencies
git clone <repo> && cd simulation-public-release
npm install
cd backend/python && pip install -r requirements.txt 2>$null; cd ../..

# 2. Cấu hình
copy .env.example .env   # điền MONGODB_URI, ADMIN_* nếu cần seed admin

# 3. (tùy chọn) seed admin
npm run db:seed-admin
```

Biến môi trường chính: `MONGODB_URI`, `API_HOST/PORT` (4000), `ALLOWED_ORIGINS`, `VITE_PORT` (5173), `HCOS_SIMULATOR_HOST/PORT/TOKEN`, `REDIS_URL` (optional), `ADMIN_EMAIL/PASSWORD/NAME`, `NODE_ENV`/`WEB_DIST` (production).

## 5.4. Triển khai Frontend

- Dev: `npm run dev --workspace @hcos/web` (Vite :5173, proxy `/api`+`/ws` → :4000).
- Build: `npm run build` → `dist/`; production API serve qua `WEB_DIST` (SPA fallback).
- Không có `VITE_*` secret — token simulator tuyệt đối không lộ client.

## 5.5. Triển khai Backend

- API: `npm run dev --workspace @hcos/api` (tsx watch) hoặc `npm start` production.
- `attachWebSocket(server)` gắn `/ws` cùng HTTP server; `sameOrigin` chỉ áp REST mutations.
- Engine: `python backend/python/server.py` — bind loopback, bắt buộc `HCOS_SIMULATOR_TOKEN`; health nội bộ `/internal/v1/health`.

## 5.6. Triển khai Database

MongoDB local, DB `hanoi_city_os_local` (theo `.env.example`). Collections tự tạo qua Mongoose; `AuthSession` có TTL index trên `expiresAt`. Test dùng DB riêng `_test` suffix, tự drop — không động DB thật.

## 5.7. Triển khai các chức năng chính

| Chức năng | Cách hiện thực | File tiêu biểu |
|---|---|---|
| Auth/RBAC | bcrypt + session hash + middleware chain | `authService.ts`, `middleware/` |
| Scenario CRUD | Mongoose + validate inputs | `scenarioRoutes.ts`, `models/Scenario.ts` |
| Run mô phỏng | orchestrate Node→Python, persist result | `simulationRoutes.ts`, `simulatorClient.ts` |
| Analysis 33 module | whitelist → Python analysis.py | `analysisRoutes.ts`, `analysis.py` |
| WS realtime | upgrade auth + broadcast + Redis opt | `ws.ts`, `events.ts`, `runEvents.ts` |
| 3-D viewer | three.js STL + overlay theo phút | `Globe3DPage.tsx` |
| Hiệu ứng | anime.js helpers + CSS | `lib/animate.ts`, `styles.css` |

## 5.8. Cài đặt thuật toán

Nguyên tắc: **mỗi thuật toán một module Python + một file test**, công thức viết trong docstring/comment tiếng Việt, hằng số có đơn vị, nhãn U khi chưa hiệu chuẩn. Ví dụ điển hình:

- `hydrology.scs_cn_runoff_mm` — công thức SCS-CN, test golden.
- `simulator._simulate_ctm` — vòng lặp Godunov CTM, continuation API cho multirate.
- `impact.step_impact_filter` — lọc hysteresis 2 tốc độ.
- `multirate_coupling.run_two_rate_scenario` — vòng lặp 2 nhịp flood↔traffic.
- `analysis.py` — dict module→handler, lỗi cô lập `module_errors`.

## 5.9. Xử lý lỗi và ngoại lệ

| Tầng | Cơ chế |
|---|---|
| API | `errorHandler` → problem+json; `validateScenarioInput` trước khi gọi engine; try/catch service → status phù hợp |
| Engine | `validate_request` → 422; exception → 500 + log server-only (không lộ chi tiết solver cho client) |
| Analysis | lỗi từng module → `module_errors[module]`, các module khác vẫn chạy |
| Frontend | `errorMessage()` parse problem+json → Notice; `DataState` loading/error/retry; WS tự reconnect backoff |
| WS | frame lỗi bỏ qua; close → reconnect 1s→15s |

## 5.10. Tích hợp các thành phần

```mermaid
flowchart LR
    FE["SPA"] -->|"REST+cookie"| API["Express"]
    FE -->|"WS+cookie"| WSH["/ws hub"]
    API -->|"token"| PY["Python"]
    PY -->|"result+events"| API
    API --> WSH
    API --> DB[("MongoDB")]
    API -.->|"optional"| RD[("Redis")]
```

4 điểm tích hợp then chốt (phối hợp nhóm): contract `simulatorClient`↔`server.py`; schema `RunEvent`↔`runEvents.ts`; union `AnalysisModuleName`↔whitelist Python; `.env.example` dùng chung.

## 5.11. Hướng dẫn chạy dự án

```powershell
# Terminal 1 — API
npm install
npm run db:seed-admin   # lần đầu, nếu cần admin
npm run dev --workspace @hcos/api        # :4000

# Terminal 2 — Python engine (cùng token trong .env)
cd backend/python
python server.py                          # loopback port theo HCOS_SIMULATOR_PORT

# Terminal 3 — Web
npm run dev --workspace @hcos/web          # :5173
# Mở http://127.0.0.1:5173 → đăng ký (analyst) hoặc đăng nhập admin
```

Health check: `GET /api/v1/health` → `{database, simulator, redis}`; OPERATIONS.md có bảng sự cố thường gặp.

---

# CHƯƠNG 6. THUẬT TOÁN, MÔ HÌNH VÀ XỬ LÝ CHUYÊN SÂU

## 6.1. Phát biểu bài toán

Cho trước: mạng giao thông synthetic (4 link, nút giao), lưu vực 3 ô + cống + bơm, và một kịch bản can thiệp `(seed, duration, demand, rain, CN/IDF, closed_link, demand_reduction, pumps, coupling)`. Yêu cầu: dự đoán **theo thời gian** mật độ/dòng chảy xe, độ sâu ngập, và tác động qua lại giữa hai miền — một cách **tất định** (cùng input ⇒ cùng output) và **kiểm chứng vật lý** (bảo toàn xe, cân bằng nước, CFL).

## 6.2. Mô hình hóa bài toán

Bài toán được tách thành 3 lớp coupling:

```mermaid
flowchart LR
    subgraph L1["Lớp nhu cầu & gán tuyến"]
        D["demand_pcu/h + noise(seed)"] --> A["assignment.py<br/>AON/UE/SO (phân tích)"]
    end
    subgraph L2["Lớp động học giao thông"]
        A --> C["CTM cells<br/>simulator._simulate_ctm"]
    end
    subgraph L3["Lớp thủy văn"]
        M["mưa IDF/uniform"] --> H["SCS-CN → runoff<br/>hydrology.run_flood_lite"]
    end
    C <-->|"impact factors ↔ runoff bổ sung<br/>multirate_coupling"| H
```

## 6.3. Biến đầu vào / đầu ra

**Đầu vào (`ScenarioInput`):** `seed`, `duration_minutes`, `demand_pcu_per_hour`, `closed_link_id`, `demand_reduction_percent`, `rainfall_intensity_mm_per_hour` hoặc `rainfall_profile`, `curve_number`, `idf_parameters{a,b,c,block_minutes}`, `rainfall_mode`, `edge_depth_mode`, `couple_flood_to_traffic`, `enable_pumps`.

**Đầu ra (`EngineResult`):** `metrics` (delay PCU·h, avg speed, max depth…), `series` per-minute (vehicles_in_network, average_speed_kmh, link flows, flood depths), `flood_lite` chi tiết, `baseline`/`intervention` khi coupled, `output_sha256`, `validity`.

## 6.4. Giả định và điều kiện biên

- Mạng synthetic đẳng hướng đơn giản; không phải GIS thật (nhãn synthetic).
- Xe quy đổi PCU; không mô hình loại xe, làn, tín hiệu động trong CTM lõi (signals.py phân tích riêng).
- Mưa uniform hoặc IDF alternating-block; CN đại diện tổng hợp.
- Lũ: 3 ô + cống Manning + bơm ngưỡng; không phải mô hình 2-D tràn mặt (flood2d/shallowwater là module phân tích riêng).
- Coupling traffic→flood dùng hệ số `runoff_per_vehicle_mm` — **nhãn U**, proxy chưa hiệu chuẩn.
- CFL: `dt=5s` cố định, đã kiểm `check_cfl`.

## 6.5. Công thức toán học (tóm lược — đầy đủ trong `docs/project-guide/02_MATH_AND_PHYSICS.md`)

| Mô hình | Công thức lõi | Module |
|---|---|---|
| CTM | `y=min(S_i,R_j,N_ij)` với supply/receiving tam giác | `simulator.py` |
| Water-filling nút | phân bổ cung theo thứ tự ưu tiên | `_waterfill` |
| SCS-CN | `Q=(P−0.2S)²/(P+0.8S)`, `S=25400/CN−254` | `hydrology.py` |
| IDF block | alternating-block xếp cường độ giảm dần so le | `alternating_block_storm` |
| Manning | `Q=(1/n)AR^{2/3}S^{1/2}` | `full_pipe_manning_flow` |
| Bơm | `P=ρgQH/η`, hysteresis ngưỡng | `pump_power_w`, `run_flood_lite` |
| Impact | depth→factor + lọc rise/fall hysteresis | `impact.py` |
| BPR/UE/SO | `t=t₀(1+α(v/c)^β)`; lặp dịch chuyển | `assignment.py` |
| Webster | `G_i=C·y_i/Σy+adj` | `signals.py` |
| Max-pressure | `phase=argmax(occ_in−occ_out)`, spillback+min-green | `signals.py` |
| Multirate | flood 1 phút ↔ CTM 12×5s warm-start | `multirate_coupling.py` |
| EnKF | `K=PᶠHᵀ(HPᶠHᵀ+R)⁻¹`, perturbed obs | `assimilation.py` |
| DC-OPF | LP: min Σcᵢpᵢ s.t. PTDF·p ≤ Fmax | `powergrid.py` |
| Leighton | `NO+O₃⇌NO₂+O₂` cân bằng quang hóa | `airquality.py` |
| NSGA-II | non-dominated sort + crowding + SBX + poly mutation | `nsga2.py` |
| Saint-Venant | ∂h/∂t+∂(hu)/∂x=0 … Rusanov flux | `shallowwater*.py` |

## 6.6. Thuật toán và cấu trúc dữ liệu — hàm chính

| Hàm | File:dòng | Vai trò |
|---|---|---|
| `run_scenario` | `simulator.py:1028` | Điều phối toàn pipeline, trả `EngineResult` |
| `_simulate_ctm` | `simulator.py:440` | Vòng lặp CTM từng bước dt; hỗ trợ `initial_origin_queue` continuation |
| `_waterfill` | `simulator.py:104` | Phân bổ dòng nút giao theo ưu tiên — tránh vượt receiving |
| `run_flood_lite` | `hydrology.py:463` | Flood-lite theo phút; `initial_state`/`final_state` cho coupling |
| `scs_cn_runoff_increment_mm` | `hydrology.py:101` | Runoff từng bước mưa |
| `compute_link_impact_schedule` | `impact.py:212` | Lịch impact hệ số mọi link theo phút |
| `step_impact_filter` | `impact.py:110` | Lọc hysteresis depth→factor |
| `run_two_rate_scenario` | `multirate_coupling.py:101` | Coupling 2 nhịp flood↔traffic 2 chiều |
| `assign_static` | `assignment.py:100` | AON/UE/SO + PoA trên hành lang |
| `webster_plan`, `max_pressure_schedule` | `signals.py:23,214` | Tín hiệu fixed-time & max-pressure+spillback |
| `flood_assimilation` | `assimilation.py` | EnKF trên volumes lũ, `correct_solver` feedback |
| `pump_ahead_lp` | `optimize.py` | LP bơm trước mưa (khớp ví dụ đặc tả) |
| `_analysis_*` ×33 | `analysis.py` | Handler từng module phân tích |

Cấu trúc dữ liệu: topology CTM dạng dict `{cells, faces, nodes}`; trạng thái flood là mảng volumes/depths; series kết quả là list-of-dicts per-minute — đơn giản, dễ serialize JSON, đủ cho quy mô prototype.

## 6.7. Phân tích độ phức tạp

| Thành phần | Độ phức tạp | Ghi chú |
|---|---|---|
| CTM mỗi bước | O(S) với S = số mặt cắt (~hàng chục) | 12 substep × duration phút |
| Flood-lite mỗi phút | O(ô × cống) | 3 ô — nhỏ |
| Multirate coupling | O(duration × (12·S + ô)) | tuyến tính theo thời gian |
| EnKF | O(E·N²) mỗi phút, E=40, N=3 | nhỏ |
| NSGA-II | O(G·(N log N + evals)) | budget cap 400 evals |
| DC-OPF LP | polynomial (HiGHS interior/simplex) | kích thước nhỏ |
| Analysis tổng | 1 run + Σ module; module nặng cô lập | chấp nhận được cho prototype |

## 6.8. Phương pháp tối ưu

- **Tối ưu trực tiếp trên mô phỏng:** tránh được (mỗi eval = 1 run CTM đầy đủ — đắt); thay bằng **surrogate**: NSGA-II/Stackelberg chạy trên assignment tĩnh + chỉ số hành lang — *đây là giới hạn đã ghi nhận, chưa tối ưu trên CTM động*.
- **LP chính xác:** `pump_ahead_lp` (bơm trước mưa) và `dc_opf_lp` giải đúng bằng HiGHS — chi phí tuyến tính; OPF bậc hai phải tuyến tính hóa (ghi nhãn).
- **Hiệu chuẩn (lộ trình):** `metrics.py` (GEH/RMSE/NSE) + `optimize.py` SPSA/NSGA-II khi có dữ liệu quan trắc.

## 6.9. Ví dụ tính toán

**Ví dụ 1 — SCS-CN:** P = 100 mm, CN = 80 → S = 25400/80 − 254 = 63.5 mm; Ia = 12.7 mm; Q = (100−12.7)²/(100+0.8·63.5) = **62.9 mm** runoff.

**Ví dụ 2 — Pump-ahead LP (golden spec):** bể chứa 12000 m³ max, mưa đỉnh theo IDF, bơm trước rẻ hơn trong mưa → LP cho chi phí **31700**, đỉnh mực nước **11600 < 12000**; baseline ngưỡng đơn giản vi phạm **17900**. Test `test_optimize` khớp từng số.

**Ví dụ 3 — Leighton:** NO = 30 ppb, O₃ = 40 ppb → NO₂ ≈ **26.70 ppb** ở cân bằng quang hóa (golden).

**Ví dụ 4 — Coupled demand:** metro→road shift (logit) +1256.5 xe/h → delay PCU·h tăng 0.067 → 0.150 (smoke test thực tế).

## 6.10. Giới hạn của mô hình

1. Dữ liệu 100% synthetic — **không** đại diện địa hình/lưu lượng thật Hà Nội.
2. CTM vĩ mô: không làn, không tín hiệu động trong lõi, không hành vi tài xế.
3. Flood-lite 1-D routing; flood2d/shallowwater là module rời, chưa couple vào run chính.
4. Coupling traffic→runoff là proxy hệ số U.
5. Nhiều module phân tích là "bản rút gọn có test" của đặc tả đầy đủ (xem bảng giới hạn Chương 8/9).
6. Không UQ trên đầu vào trong run chính (Monte Carlo chạy ensemble riêng).

---

# CHƯƠNG 7. KIỂM THỬ VÀ ĐÁNH GIÁ (TESTING & EVALUATION)

## 7.1. Chiến lược kiểm thử

Kim tự tháp 4 tầng:

```mermaid
flowchart BT
    T1["Unit — 211 Python tests<br/>mọi module toán + golden values"] --> T2["Integration — test_server,<br/>test_internal_simulator (HTTP thật)"]
    T2 --> T3["API integration — npm test<br/>auth/RBAC/CSRF/run/compare/assets"]
    T3 --> T4["Build & smoke — typecheck,<br/>build, /health, /analysis, /ws"]
    T1 -.->|"golden: Webster, Manning,<br/>Leighton, pump-LP, gió"| T1
```

Nguyên tắc: mỗi thuật toán có unittest độc lập; giá trị vàng đối chiếu tính tay/spec; test tích hợp dùng DB `_test` riêng, không động dữ liệu thật.

## 7.2. Unit Testing (Python)

21 file test trong `backend/python/tests/`: `test_simulator` (CTM, determinism, mass balance), `test_hydrology` (SCS-CN golden, Manning, bơm), `test_impact`, `test_assignment`, `test_signals` (Webster/max-pressure), `test_analysis` (33 module + module_errors), `test_math_modules_batch2–6` (equilibrium, shallowwater2d, powergrid, airquality, optimize, shield, si, sectorpack, rgcn, multirate, assimilation…), `test_metrics`, `test_optimize`, `test_resilience`, `test_invariants`…

## 7.3. Integration Testing

- `test_server.py` + `test_internal_simulator.py`: HTTP thật trên loopback — token bắt buộc (403), input sai (422), run/validate/replay (200), health.
- `test_auth_database.py`: register/login/logout/me, session TTL, role.

## 7.4. System Testing (Node API — `npm test`)

Auth flow đầy đủ, RBAC (viewer/analyst/admin), CSRF same-origin, scenario/run CRUD + ownership, compare, replay, assets STL, analysis route, problem+json errors — trên MongoDB `_test` database.

## 7.5. Kiểm thử giao diện

Thủ công + build: route guards, deep-link, responsive 860px breakpoint (sidebar→drawer), `prefers-reduced-motion`, focus-visible. *Chưa có E2E browser test tự động (Playwright/Cypress) — ghi là gap.*

## 7.6. Kiểm thử hiệu năng

Không benchmark chính thức (đúng quy mô prototype): đo định tính — analysis endpoint 33 module ~vài giây; STL `sendFile` stream không load 37MB RAM; rate-limit bảo vệ endpoint nặng. **NFR-03 đáp ứng mức "đủ dùng cục bộ", không claim hiệu năng production.**

## 7.7. Kiểm thử bảo mật

- Token simulator: request thiếu/sai → 403 (test).
- Session: chỉ hash trong DB; logout → 401 sau đó.
- CSRF: mutation cross-origin → 403.
- RBAC: viewer → admin routes 403; analyst → run người khác 404/403 (ownership).
- `.env`, token không xuất hiện trong bundle (`grep VITE_` sạch).
- helmet headers; payload limit 64kb; rate-limit login/analysis.

## 7.8. Các tình huống thử nghiệm tiêu biểu

| # | Tình huống | Kỳ vọng | Kết quả |
|---|---|---|---|
| 1 | Mưa lớn + đóng link chính | delay & depth tăng, metrics phản ánh | ✅ |
| 2 | Cùng scenario+seed chạy 2 lần | kết quả giống hệt (sha256) | ✅ |
| 3 | Analysis với module lỗi params | module_errors cô lập, module khác OK | ✅ |
| 4 | Replay run cũ | tái hiện đúng result | ✅ |
| 5 | WS không cookie | upgrade bị từ chối | ✅ |
| 6 | Coupled flood→traffic | impact làm chậm link đúng phút | ✅ |
| 7 | Multirate 2 chiều | mass balance ~1e-14 | ✅ |

## 7.9. Kết quả kiểm thử (gần nhất)

| Suite | Lệnh | Kết quả |
|---|---|---|
| Python unit+integration | `cd backend/python && python -m unittest discover -s tests` | **211 tests OK** |
| TypeScript | `npm run typecheck` | pass |
| Build | `npm run build` | pass |
| API integration | `npm test` (cần MongoDB) | pass |
| Smoke analysis | `POST /internal/v1/analysis` 33 module | 200, `module_errors: {}` |
| Smoke WS | register → `/ws` → run | `connection.ready` + `run.*` events |

**Bảng 7.1 — lỗi đã gặp & cách xử lý:**

| Lỗi | Nguyên nhân | Xử lý |
|---|---|---|
| `ConnectionAbortedError WinError 10053` | flaky socket Windows trong `test_internal_simulator` | rerun file → pass; không phải lỗi logic |
| nsga2 vượt budget mặc định | 24×20=480 > cap 400 | chỉnh default 20×15=300 |
| SWE-2D sai Godunov | cập nhật in-place qua faces | pre-sweep state + adaptive CFL → mass bảo toàn tuyệt đối |
| DC-OPF chi phí bậc hai | LP không nhận QP | tuyến tính hóa, ghi nhãn rõ |

## 7.10. Phân tích lỗi và cách khắc phục

Quy trình: reproduce → trace code path → test golden → fix root cause (không vá triệu chứng). Ví dụ điển hình: bug mass-balance flood-lite khi carry storage → sửa `_route_excess`/`run_flood_lite` state; bug transpose Kalman gain EnKF → sửa `assimilation.py`; bug in-place Godunov SWE-2D → tách pre-sweep. Mỗi fix đều kèm test hồi quy.

## 7.11. Đánh giá mức độ hoàn thành

| Nhóm yêu cầu | FR-01…13 | Đánh giá |
|---|---|---|
| Auth/quản trị | FR-01, FR-11 | ✅ đầy đủ |
| Scenario/run/replay/compare | FR-02…06 | ✅ đầy đủ |
| Analysis | FR-07 | ✅ 33 module (một số là rút gọn) |
| Viewer/WS | FR-09, FR-10 | ⚠️ viewer minh họa; WS chỉ lifecycle events |
| Ingestion/streaming đầy đủ | FR-12, FR-13 | ❌ lộ trình |

---

# CHƯƠNG 8. KẾT QUẢ VÀ THẢO LUẬN (RESULTS & DISCUSSION)

## 8.1. Sản phẩm đã xây dựng

Repository `simulation-public-release`: full-stack prototype gồm **~30 module Python** (211 test), **Express API** 8 nhóm route + WS hub + Redis optional, **SPA** 11 trang với design system riêng + viewer 3-D, **tài liệu** đầy đủ (README, OPERATIONS, API, PROGRESS, báo cáo này).

## 8.2. Các chức năng đã hoàn thành

Auth/RBAC/CSRF/audit; scenario CRUD + validate; run CTM+flood+impact deterministic; replay/compare; analysis 33 module compute-on-demand; WS live-invalidation; viewer 3-D overlay; admin quản trị; tài liệu vận hành.

## 8.3. Hình ảnh giao diện thực tế

*(Chèn screenshot khi bảo vệ — chụp từ dev server :5173)*

| Màn hình | Mô tả |
|---|---|
| Auth | 2 cột: art panel (grid + glow cyan, metrics thật) + form đăng nhập/đăng ký |
| Dashboard | metric cards count-up, workflow RE:ACT, danh sách run gần nhất |
| Scenario editor | form 4 bước (thông tin → CTM → mưa/bể → ghép nối/bơm) + validate panel |
| Run detail | metrics, line charts, bảng link, detail-table, SHA-256 |
| Analysis | module picker 33 ô tick + params JSON + kết quả JSON từng module |
| Globe3D | terrain STL + overlay link/flood/basin/xe theo phút + sparkline + playback |
| Admin | bảng users + đổi role + audit log |

## 8.4. Kết quả chạy thử

- Kịch bản mặc định: delay ~0.067 PCU·h, avg speed theo giờ, max depth theo mưa.
- Kịch bản mưa lớn + đóng link: delay tăng rõ, impact factors làm chậm link đúng phút mưa.
- Coupled metro-disruption: +1256.5 xe/h → delay 0.067→0.150 PCU·h.
- Analysis 33 module: `module_errors: {}` trên input chuẩn.

## 8.5. So sánh với mục tiêu ban đầu

**Bảng 8.1:**

| Mục tiêu (1.6/2.3) | Đạt được | Ghi chú |
|---|---|---|
| Mô phỏng động học CTM+flood+coupling | ✅ | coupling 2 chiều có, một chiều U |
| Phân tích đa miền | ✅ 33 module | nhiều module rút gọn đặc tả |
| Tái lập & kiểm chứng | ✅ determinism + 15+ invariants | — |
| Full-stack auth/RBAC/SPA/WS | ✅ | WS chỉ lifecycle events |
| Kiểm thử tự động | ✅ 211 + npm test | chưa E2E browser |
| Ingestion dữ liệu thật | ❌ | ngoài phạm vi MVP |

## 8.6. Ưu điểm

1. **Tính tất định & kiểm chứng:** mọi run replay được, sha256, invariants tự kiểm — hiếm có ở đồ án mô phỏng.
2. **Coupling thật:** flood↔traffic hai chiều trong cùng một run interleaved, không phải nối sau.
3. **Phủ toán rộng:** 33 module từ CTM đến game theory, đều có test.
4. **Full-stack kỷ luật:** RBAC/CSRF/audit/ownership server-side, problem+json nhất quán.
5. **Trung thực:** nhãn U/synthetic/giới hạn ghi rõ trong code, docs, UI.

## 8.7. Nhược điểm

1. Dữ liệu synthetic — chưa chứng minh được trên hiện thực Hà Nội.
2. Nhiều module phân tích chạy trên surrogate/params rời, chưa ảnh hưởng state CTM (trừ coupled_demand, multirate_coupled, flood_assimilation).
3. Viewer 3-D là minh họa, chưa georeference.
4. WS chỉ lifecycle events, chưa per-tick delta.
5. Chưa có E2E test, benchmark hiệu năng, CI pipeline.

## 8.8. Những vấn đề chưa giải quyết

- Ingestion OSM/thời tiết/cảm biến + giấy phép dữ liệu.
- Hiệu chuẩn tham số (cần dữ liệu quan trắc).
- Triển khai production: TLS, deploy, backup, email verification, Docker.
- Per-tick streaming REQ-F-23 đầy đủ (subprotocol, rate-limit, delta).
- Georeference mạng + terrain cho viewer GIS thật.

## 8.9. Khả năng ứng dụng thực tiễn

- **Giảng dạy:** sandbox trực quan cho mô hình CTM/SCS-CN/flood-lite — sinh viên chạy và so sánh kịch bản.
- **Nghiên cứu phương pháp:** khung để thêm module toán mới qua `analysis.py` mà không đụng pipeline.
- **Đề xuất chính sách (minh họa):** so sánh phương án đóng link/bơm/giảm demand trên hành lang synthetic.
- **Không phải** công cụ vận hành đô thị — cần dữ liệu thật + hiệu chuẩn + kiểm chứng độc lập trước khi dùng thực tiễn.

---

# CHƯƠNG 9. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 9.1. Tổng kết dự án

Nhóm đã xây dựng thành công một **prototype City OS cục bộ** khép kín vòng lặp RE:ACT: từ kịch bản người dùng → mô phỏng động học đa miền có coupling hai chiều → đánh giá 33 module phân tích → lưu vết audit/replay/WS — trên nền full-stack (React SPA + Express API + Python engine + MongoDB) với 211 test tự động pass và tài liệu vận hành đầy đủ.

## 9.2. Kết quả đạt được

- ✅ Sản phẩm chạy được end-to-end trên local, có hướng dẫn cài đặt.
- ✅ Engine mô phỏng đúng nguyên tắc vật lý, determinism, kiểm chứng bất biến.
- ✅ Phân tích đa miền 33 module — vượt phạm vi một đồ án thông thường.
- ✅ Báo cáo + docs minh bạch giới hạn.

## 9.3. Kiến thức và kinh nghiệm thu được

- Kiến trúc full-stack: REST + WS + RBAC + event-driven invalidation.
- Mô hình toán–vật lý: CTM, SCS-CN, Manning, BPR, Webster, EnKF, LP/NGA, game theory.
- Kỹ thuật: deterministic simulation, golden-value testing, mass-balance debugging, Godunov schemes, hysteresis filtering.
- Quy trình nhóm: phân chia frontend/API/engine, contract tích hợp, docs-first.

## 9.4. Hạn chế còn tồn tại

Dữ liệu synthetic; module phân tích phần lớn chưa couple sâu vào state CTM; viewer chưa georeference; WS chưa per-tick; chưa production hardening; một số đặc tả nâng cao chỉ ở mức rút gọn (bảng 9.1).

**Bảng 9.1 — Giới hạn theo đặc tả (trung thực):**

| Hạng mục | Trạng thái |
|---|---|
| §2 multirate | ✅ coupled vào run thật (2 chiều); một số scheme khác chỉ là integrator tổng quát |
| §4.5 game/MFG | ⚠️ Shapley≤8 exact + sampling, LQ MFG, Bayesian 2×2 — chưa trên mạng đô thị |
| §5 signals | ⚠️ max-pressure+spillback+min-green; chưa MBP đầy đủ spillback nhiều tuyến |
| §7.5 SWE | ⚠️ 1-D + 2-D first-order (overshoot ~20% đỉnh); chưa topography/wet-dry |
| §9 power | ⚠️ DC-OPF LP + N−1 LODF + arbitrage; chưa OPF QP/AC, SCUC |
| §10 air | ⚠️ Briggs + Gauss + Leighton + AQI VN; không phải SAPRC/CBM đầy đủ |
| §11 optimize | ⚠️ LP bơm/pump-ahead + NSGA-II trên surrogate; chưa tối ưu trực tiếp CTM |
| §12 assimilation | ⚠️ EnKF có feedback vào solver lũ; chưa đồng hóa vào CTM/state chính |
| §13 invariants | ⚠️ ~15 checks; chưa đủ 16+ bất biến đặc tả |
| §14 shield/RL | ⚠️ shield_with_backup + maximal invariant set trên MDP hữu hạn; R-GCN chưa train; chưa shield continuous |
| §15 SI/viability | ⚠️ SI diagnostic (Lie+sympy rank); viability kernel 2-D lưới; chưa chứng minh SI toàn cục |
| Sector packs | ⚠️ khung SPF-lite (φ, RSM, degrade ladder); chưa 9 module ngành |

## 9.5. Hướng phát triển ngắn hạn

1. Per-tick WS delta (REQ-F-23): mở rộng `RunEvent` thành state delta có rate-limit.
2. E2E test (Playwright) cho luồng auth→scenario→run→analysis.
3. Georeference hành lang 4-link lên terrain → viewer GIS thật.
4. CI pipeline (GitHub Actions): typecheck+build+test.
5. Thêm sector-pack modules WTR/EMG/HLT theo khung SPF-lite.

## 9.6. Hướng phát triển dài hạn

1. **Ingestion thật:** OSMnx/Overpass cho mạng, nguồn mưa (IMHEN), cảm biến → thay synthetic, gắn nhãn nguồn.
2. **Hiệu chuẩn:** dùng `metrics.py` + `optimize.py` hiệu chỉnh CTM/SCS-CN trên quan trắc; chuyển nhãn U→verified.
3. **Coupling sâu hơn:** flood2d depth → impact trực tiếp; metro-disruption → demand trong run chính; EnKF vào state vector mô phỏng.
4. **Mô hình nâng cấp theo đặc tả:** OPF→QP/AC, SWE-2D→topography/wet-dry, shield→continuous (HJ reachability), SI→chứng minh.
5. **Triển khai:** Docker Compose, TLS reverse proxy, backup MongoDB, email verification.
6. **City OS đầy đủ:** tiến tới các pha P0–P13 của quy phạm nếu tiếp tục phát triển.

---

# TÀI LIỆU THAM KHẢO

1. Daganzo, C. F. (1994). *The Cell Transmission Model: A Dynamic Representation of Highway Traffic Consistent with the Hydrodynamic Theory*. Transportation Research B.
2. USDA-SCS (1986). *Urban Hydrology for Small Watersheds* (Technical Release 55) — phương pháp Curve Number.
3. Chow, V. T. (1959). *Open-Channel Hydraulics* — công thức Manning.
4. Wardrop, J. G. (1952). *Some Theoretical Aspects of Road Traffic Research*. Proceedings of the Institution of Civil Engineers.
5. Webster, F. V. (1958). *Traffic Signal Settings*. Road Research Technical Paper No. 39, HMSO.
6. Varaiya, P. (2013). *Max Pressure Control of a Network of Signalized Intersections*. Transportation Research B.
7. Evensen, G. (2003). *The Ensemble Kalman Filter*. Springer.
8. Deb, K. et al. (2002). *A Fast and Elitist Multiobjective Genetic Algorithm: NSGA-II*. IEEE TEC.
9. Saint-Venant equations & Rusanov flux — tài liệu nội bộ `docs/project-guide/02_MATH_AND_PHYSICS.md`.
10. Tài liệu dự án: `README.md`, `docs/API.md`, `docs/OPERATIONS.md`, `docs/PROGRESS.md`, `docs/project-guide/*`, `HANDOFF.md`, `TESTING.md`.

*(Lưu ý: các tài liệu quy phạm nội bộ `01_SYSTEM_ARCHITECTURE.md` và `02_MATH_AND_PHYSICS.md` là nguồn thiết kế chính của đồ án.)*

---

# PHỤ LỤC A — MÃ NGUỒN QUAN TRỌNG

## A.1. Engine lõi — `backend/python/simulator.py` (trích)

```python
def _simulate_ctm(topology, demand_profile, *, duration_minutes,
                  impact_schedule=None, initial_origin_queue=None):
    """Vòng lặp CTM: mỗi bước dt giây tính supply/receiving qua mọi
    mặt cắt, cập nhật số xe mỗi ô. Warm-start được nhờ tham số
    initial_origin_queue cho multirate coupling."""
    state = initialize_state(topology, initial_origin_queue)
    for step in range(total_steps):
        for face in topology["faces"]:
            y = min(supply(face.upstream), receiving(face.downstream))
            # ... Godunov update, ghi metrics mỗi phút
    return state, series
```

## A.2. Coupling 2 chiều — `multirate_coupling.py`

```python
def run_two_rate_scenario(payload):
    """Mỗi phút: flood-lite 1 bước → impact factors → CTM 12 substep
    5s warm-start; vehicles_in_network phút trước → extra runoff
    phút sau (runoff_per_vehicle_mm, nhãn U)."""
    for minute in range(duration_minutes):
        flood_state = hydrology.run_flood_lite(initial_state=flood_state,
                                               rain=rain[minute])
        factors = impact.compute_link_impact_schedule(flood_state, minute)
        ctm_state = simulator._simulate_ctm(initial_origin_queue=queue,
                                            impact=factors, substeps=12)
        queue = vehicles_from(ctm_state)
    return merge_results(flood_state, ctm_state)
```

## A.3. WS client — `frontend/web/src/lib/runEvents.ts`

```ts
export function subscribeRunEvents(listener: Listener): () => void {
  listeners.add(listener);
  if (!started) { started = true; connect(); }
  return () => { /* unsubscribe; đóng socket khi hết listener */ };
}
// AppShell: event.type.startsWith("simulation.run.")
//   → dispatch(api.util.invalidateTags(["Run"]))
```

## A.4. Analysis orchestration — `backend/python/analysis.py`

```python
MODULES = {
  "invariants": _analysis_invariants, "demand": _analysis_demand,
  "assignment": _analysis_assignment, "signals": _analysis_signals,
  "flood2d": _analysis_flood2d, "resilience": _analysis_resilience,
  "monte_carlo": _analysis_monte_carlo, "metrics": _analysis_metrics,
  "coupled_demand": _analysis_coupled_demand,
  "multirate_coupled": _analysis_multirate,
  "equilibrium": _analysis_equilibrium, "chemistry": _analysis_chemistry,
  "assimilation": _analysis_assimilation, "shallowwater": _analysis_shallowwater,
  "nsga2": _analysis_nsga2, "mms": _analysis_mms,
  "stackelberg": _analysis_stackelberg, "sir": _analysis_sir,
  "flood_assimilation": _analysis_flood_assimilation,
  "powergrid": ..., "airquality": ..., "optimize": ..., "sectorpack": ...,
  "shield": ..., "si": ..., "rgcn": ..., # … tổng 33
}
# mỗi handler try/except riêng → module_errors cô lập
```

## A.5. Cây module Python (rút gọn)

```
simulator.py      CTM + run_scenario + topology
hydrology.py      SCS-CN + IDF + Manning + bơm + run_flood_lite
impact.py         depth→impact + hysteresis + schedule
assignment.py     BPR + AON/UE/SO + PoA
signals.py        Webster + delay + green-wave + max-pressure
multirate_coupling.py  flood↔traffic 2 nhịp 2 chiều
demand.py         noise demand tất định
analysis.py       điều phối 33 module
invariants.py     15+ kiểm tra bất biến
metrics.py        GEH/RMSE/MAPE/NSE + sensitivity
nsga2.py mms.py   tối ưu đa mục tiêu; nghiệm chế tạo
shallowwater*.py  Saint-Venant 1-D/2-D Rusanov
powergrid.py      gió/PV/N−1/LP-OPF
airquality.py     Briggs + Gauss + Leighton + AQI VN + NowCast
optimize.py       pump-ahead LP + SPSA
assimilation.py   EnKF (+ flood_assimilation feedback)
equilibrium.py    Shapley + Bayesian + LQ MFG
games.py          Stackelberg + Bayesian games
shield.py         shield_with_backup + maximal invariant set
si.py identifiability.py  SI diagnostic
rgcn.py bandit.py conformal.py  ML-lite
sectorpack.py     SPF-lite khung
cascade.py        SIR + viability kernel
resilience.py     Bruneau R index
montecarlo.py waterquality.py metro.py microscopic.py mpc.py contracts.py auth.py database.py store.py middleware.py server.py
```

# PHỤ LỤC B — HƯỚNG DẪN CÀI ĐẶT VÀ SỬ DỤNG

Đã trình bày chi tiết ở mục 5.11 và `docs/OPERATIONS.md`. Tóm tắt:

```powershell
npm install
copy .env.example .env     # điền MONGODB_URI (+ ADMIN_* để seed)
npm run db:seed-admin      # tùy chọn
npm run dev --workspace @hcos/api     # terminal 1 (:4000)
python backend/python/server.py       # terminal 2 (engine, token)
npm run dev --workspace @hcos/web     # terminal 3 (:5173)
```

Sử dụng: đăng ký → analyst → tạo kịch bản → chạy → xem run → replay/compare → analysis 33 module → viewer 3-D.

# PHỤ LỤC C — API DOCUMENTATION

Base URL dev: `http://127.0.0.1:4000/api/v1` (SPA proxy same-origin). Chi tiết đầy đủ: `docs/API.md`. Tóm tắt:

| Method | Path | Auth | Mô tả |
|---|---|---|---|
| POST | `/auth/register` | public, rate-limit | Tạo analyst |
| POST | `/auth/login` | public, rate-limit | Login → cookie |
| GET | `/auth/me` | auth | Thông tin user |
| POST | `/auth/logout` | auth | Xóa session |
| GET | `/health` | public | db/simulator/redis status |
| GET | `/assets/hanoi-terrain.stl` | auth | Stream STL (cache 1h) |
| GET | `/network` `/basin` `/contracts` | auth | Dữ liệu mô hình |
| GET/POST | `/scenarios` | auth / analyst+ | List / create |
| GET/PATCH/DELETE | `/scenarios/:id` | owner / analyst+ | Detail / update / delete |
| POST | `/simulations/validate` | analyst+ | Validate input |
| GET/POST | `/simulations` | auth / analyst+ | List runs / run mới |
| GET | `/simulations/:id` | owner | Chi tiết run |
| POST | `/simulations/:id/replay` | analyst+ | Chạy lại deterministic |
| GET | `/simulations/compare?base&alt` | auth | So sánh 2 run |
| POST | `/analysis` | analyst+, 10/phút | `{scenario\|runId, modules[], params{}}` → 33 module |
| GET | `/admin/users` | admin | Danh sách user |
| PATCH | `/admin/users/:id/role` | admin | Đổi role |
| GET | `/admin/audit` | admin | Audit log |
| WS | `/ws` | cookie upgrade | `connection.ready` + `simulation.run.*` |

Internal (loopback + Bearer `HCOS_SIMULATOR_TOKEN`): `GET /internal/v1/health`, `GET /internal/v1/network`, `POST /internal/v1/simulations/{validate,run}`, `POST /internal/v1/analysis`.

Lỗi: problem+json `{type,title,status,detail}`.

# PHỤ LỤC D — DATABASE SCHEMA

MongoDB collections (chi tiết ERD mục 4.4):

- **User:** `{name, email (unique), passwordHash, role}` — bcrypt hash.
- **AuthSession:** `{userId, tokenHash (unique), expiresAt}` — TTL index trên `expiresAt`.
- **Scenario:** `{ownerId, name, description, inputs{seed,duration_minutes,demand_pcu_per_hour,closed_link_id,demand_reduction_percent,rainfall_*,curve_number,idf_parameters,rainfall_mode,edge_depth_mode,couple_flood_to_traffic,enable_pumps}}`.
- **SimulationRun:** `{ownerId, scenarioId, scenarioSnapshot, result{metrics,series,flood_lite,baseline,intervention,output_sha256,validity}, createdAt}`.
- **AuditEvent:** `{actorId, action, detail, createdAt}`.

Index: `Scenario{ownerId,updatedAt}`, `SimulationRun{ownerId,createdAt}`, `AuthSession{tokenHash unique, expiresAt TTL}`, `User{email unique}`.

# PHỤ LỤC E — BẢNG PHÂN CÔNG CÔNG VIỆC

| Thành viên | Vai trò | Phạm vi | File/module phụ trách | Tỷ trọng |
|---|---|---|---|---|
| TV1 — [Họ tên] | Frontend & trải nghiệm | SPA React+Vite: auth UI, dashboard, scenario builder, runs, analysis page, viewer 3-D, WS client, anime.js, theme | `frontend/web/src/**` | ~33% |
| TV2 — [Họ tên] | API, dữ liệu & vận hành | Express API: routes, auth/RBAC/CSRF/rate-limit, Mongoose models, WS hub + Redis optional, simulator client, seed admin, OPERATIONS/TESTING docs | `backend/api/src/**` | ~33% |
| TV3 — [Họ tên] | Engine mô phỏng & toán–lý | Toàn bộ Python: CTM, SCS-CN, flood-lite, impact, assignment, signals, multirate coupling, ~30 module phân tích, 211 unittest | `backend/python/**` | ~34% |

**Ma trận phụ thuộc:** TV1 →(REST+WS) TV2 →(token) TV3 →(result+events) TV2 →(WS) TV1.

**Điểm tích hợp phối hợp:** contract simulatorClient↔server.py; RunEvent schema; AnalysisModuleName↔whitelist; `.env.example` chung.

**Kết quả đóng góp (minh họa):**
- TV1: 11 trang/route, design system, WS live-invalidation, motion tôn trọng accessibility.
- TV2: 8 nhóm REST route + WS hub + Redis opt, 5 models TTL/audit, integration test DB cô lập.
- TV3: ~30 module Python, 211 unit test, golden-value verification, coupling 2 chiều, pipeline 33 module.

# PHỤ LỤC F — NHẬT KÝ PHÁT TRIỂN DỰ ÁN

| Giai đoạn | Nội dung chính | Commit (rút gọn) |
|---|---|---|
| Nền tảng | Auth+RBAC+Mongo+REST khung, SPA đầu tiên | — |
| Engine lõi | CTM + SCS-CN/flood-lite + impact + replay/compare | — |
| Analysis v1 | `analysis.py` 8 module + endpoint + UI trang Phân tích | `8e7bed70` |
| Module batch | nsga2/mms/sir/stackelberg/invariants… 13→22→27 module | `d462d413`, `3405d7b5`, `e8aa0e76` |
| Coupling & 3-D | coupled_demand, STL asset, viewer three.js `/globe3d` | `23ba8617` |
| Coupling sâu | multirate 2 chiều flood↔traffic, EnKF feedback solver lũ | `7c9f36f4` |
| UI redesign | dark mission-control → field instrument (1 accent) | `5ff614f0`, `df81f946`, `cb084dda` |
| WS consumption | SPA consume `/ws` + invalidate RTK tags | `a017e82a` |
| Batch-6 spec | powergrid/airquality/optimize/shield/si/sectorpack/rgcn → 33 module | `3c5e97f6` |
| Docs & hoàn thiện | README/OPERATIONS/HANDOFF/STATUS/TESTING/.env + báo cáo | `75178e7f`, `c5dd563d` |

*(Lịch sử commit đầy đủ: `git log` trên branch `public-release`.)*

---

*Báo cáo được lập trình dựa trên mã nguồn thực tế trong repository `simulation-public-release`, tài liệu quy phạm `docs/project-guide/`, và kết quả kiểm thử tự động gần nhất (211 Python tests + npm build/typecheck/test). Mọi nội dung mô phỏng là **mô hình tính toán trên dữ liệu tổng hợp** — không phải kết quả thực nghiệm, không phải hệ thống vận hành thật, và chưa hoàn thành các pha P0–P13 của City OS đầy đủ.*
