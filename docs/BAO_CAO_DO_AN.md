# BÁO CÁO ĐỒ ÁN TỐT NGHIỆP / MÔN HỌC

**HANOI CITY OS — HỆ THỐNG MÔ PHỎNG VÀ PHÂN TÍCH ĐÔ THỊ**

*Hệ thống mô phỏng giao thông – thủy văn đa miền cho đô thị Hà Nội trên nền dữ liệu tổng hợp, có thể lặp lại và kiểm chứng vật lý.*

- **Giảng viên hướng dẫn:** Trương Tuấn Anh
- **Nhóm thực hiện:** Nhóm 4
- **Lớp / Khóa:** [RIPT1306-20261-06] — [2025]


> **Lưu ý phạm vi (đọc trước):** Các tài liệu `../_hanoi-city-os-archive/docs/project-guide/01_SYSTEM_ARCHITECTURE.md` và `02_MATH_AND_PHYSICS.md` mô tả kiến trúc đích của Hanoi City OS. Repository hiện tại là **prototype full-stack chạy cục bộ** theo quyết định DEC-003: Express 5/TypeScript, Vite/React/Three.js, Python simulation engine và MongoDB/Mongoose. Dữ liệu mạng đường, lưu vực, cảnh SWE-2D và phần lớn tham số đang là **synthetic/placeholder (nhãn U)**, chưa hiệu chuẩn bằng quan trắc Hà Nội. Bản source snapshot này có **35 module phân tích**, **254 Python test**. Báo cáo phân biệt rõ mô phỏng chính CTM + Flood-lite, các module phân tích chạy riêng và lớp trực quan hóa 3-D; không coi mô hình demo là hệ thống dự báo/vận hành đô thị.


---

# PHẦN ĐẦU — THÔNG TIN CHUNG

## THÀNH VIÊN VÀ PHÂN CÔNG

| STT | Họ và tên | MSSV | Vai trò | Tỷ trọng |
|-----|-----------|------|---------|----------|
| 1 | [Trần Thu Trang] | [B25DCCC231] | Frontend & trải nghiệm (`frontend/web`) | ~33% |
| 2 | [Đinh Quốc Tuấn] | [B25DCCC250] | Backend API, dữ liệu & vận hành (`backend/api`) | ~33% |
| 3 | [Phạm Ngọc Trung Hiếu] | [B25DCCC068] | Engine mô phỏng & toán–lý (`simulation-core`) | ~34% |

**Phân công chi tiết:** xem [Phụ lục E](#phụ-lục-e--bảng-phân-công-công-việc).

## LỜI CẢM ƠN

[Nhóm xin chân thành cảm ơn giảng viên hướng dẫn [Trương Tuấn Anh] đã tận tình định hướng đề tài, góp ý kiến trúc và hỗ trợ trong suốt quá trình thực hiện bài tập lớn. Nhóm cũng cảm ơn thầy trong bộ môn đã truyền đạt nền tảng kiến trúc phần mềm mô phỏng cần thiết cho đề tài này.]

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
| H4.3 | Sơ đồ tùy chọn Flood-lite→traffic trong run chuẩn và module multirate hai chiều riêng | 6.6 |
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
2. **Tính liên môn:** đề tài kết hợp tự nhiên giữa kỹ thuật phần mềm (full-stack), toán học (mô hình động học, tối ưu, thống kê) và vật lý (thủy văn, thủy động lực học).
3. **Khả năng kiểm chứng:** các mô hình kinh điển (CTM, SCS-CN, Manning, BPR, Webster) có công thức và giá trị tham chiếu rõ ràng — phù hợp để cài đặt và kiểm thử bằng golden values.
4. **Minh bạch học thuật:** dữ liệu tổng hợp + nhãn U buộc nhóm phải trung thực về giới hạn, tránh "ảo giác mô phỏng".

## 1.4. Vấn đề thực tiễn cần giải quyết

| Vấn đề | Mô tả | Cách đồ án tiếp cận |
|---|---|---|
| Ngập do mưa đô thị | Mưa → runoff → trữ/tràn/thoát nước | SCS-CN + Flood-lite 3 ô trong run chính; hai solver 2-D độc lập trong Analysis: `urban_flood2d` và `swe2d` |
| Giao thông ùn tắc | Nhu cầu → lan truyền mật độ và hàng đợi | CTM/Godunov trên mạng tổng hợp, kiểm tra CFL và snapshot theo cell |
| Tương tác ngập–giao thông | Ngập làm giảm tốc độ/năng lực đường | Run chính có tùy chọn Flood-lite → impact → CTM; module `multirate_coupled` có ghép xen kẽ hai chiều, nhưng nhánh traffic → runoff dùng hệ số U |
| Phân tích phương án | Cần so sánh kịch bản và chỉ số | Scenario, replay/compare, endpoint `/analysis` với 35 module |
| Hiểu diễn biến không gian | Chuỗi số khó diễn giải | Viewer `/globe3d` hiển thị CTM/Flood-lite và có thể chạy riêng snapshot `urban_flood2d`/`swe2d` lên mesh 3-D; cảnh chưa georeference |


## 1.5. Mục tiêu tổng quát

Xây dựng một **prototype hỗ trợ phân tích kịch bản đô thị** theo vòng lặp RE:ACT (*Reason–Execute–Assess–Control–Track*): người dùng tạo kịch bản, engine chạy mô phỏng giao thông và thủy văn cơ sở, hệ thống đánh giá kết quả, cho phép chạy các module phân tích bổ sung, sau đó lưu vết kết quả để replay/compare.

```mermaid
flowchart LR
    R["Reason<br/>kịch bản demand, mưa, đóng link, bơm"] --> E["Execute<br/>CTM + Flood-lite + impact tùy chọn"]
    E --> A["Assess<br/>metrics + 35 module Analysis"]
    A --> C["Control / What-if<br/>thay đổi tham số và chạy lại"]
    C --> T["Track<br/>SimulationRun + audit + replay"]
    T --> R
    A -.-> S["Analysis riêng<br/>urban_flood2d / swe2d"]
    S -.-> V["Viewer 3-D snapshot"]
```

**Bảng 1.1 — Ánh xạ RE:ACT → hiện thực code:**

| Pha | Hiện thực | File |
|---|---|---|
| Reason | Form kịch bản SPA → `POST /api/v1/simulations` | `ScenarioEditorPage.tsx`, `simulationRoutes.ts` |
| Execute | API → Python `run_scenario()` | `simulatorClient.ts`, `simulator.py` |
| Assess | Metrics + `POST /api/v1/analysis` (35 module) | `analysis.py`, `analysisRoutes.ts` |
| Control | Thay đổi demand, đóng link, bơm; một số module điều khiển/tối ưu chạy riêng | `hydrology.py`, `signals.py`, `shield.py`, `optimize.py` |
| Track | `SimulationRun` + `AuditEvent` + WS lifecycle events + replay | `models/`, `ws.ts`, `events.ts` |

**Ranh giới quan trọng:** module `urban_flood2d` và `swe2d` hiện được gọi qua Analysis API, sau đó viewer hiển thị snapshot riêng. Chúng **chưa thay Flood-lite trong `run_scenario()` mặc định và chưa ghép trực tiếp SWE-2D ↔ CTM**.


## 1.6. Mục tiêu cụ thể

1. **Mô phỏng giao thông:** CTM/Godunov với topology mạng tổng hợp, cập nhật trạng thái theo bước thời gian và kiểm tra CFL/bảo toàn PCU.
2. **Mô phỏng thủy văn cơ sở:** IDF/SCS-CN, Flood-lite, Manning và trạm bơm; tùy chọn truyền độ sâu Flood-lite sang hệ số tác động giao thông.
3. **Mở rộng ngập 2-D:** `urban_flood2d` (local-inertial/diffusive-wave) và `swe2d` (Saint-Venant 2-D bảo toàn khối lượng/động lượng trung bình chiều sâu) chạy như các module Analysis độc lập.
4. **Trực quan hóa:** đưa snapshot CTM, Flood-lite và kết quả 2-D lên Three.js theo đúng thứ tự ô lưới; cảnh tổng hợp, chưa GIS.
5. **Phân tích đa miền:** 35 module trong `analysis.py`, ở nhiều mức độ rút gọn/prototype khác nhau.
6. **Tái lập và kiểm thử:** deterministic run/replay, hash kết quả và các kiểm tra bất biến đã triển khai (chưa đủ toàn bộ INV-01…20).
7. **Full-stack:** auth/RBAC/CSRF, REST API, SPA, WebSocket lifecycle events và MongoDB.
8. **Kiểm thử tự động:** 254 Python tests hiện pass trên source snapshot; API/build/browser có kết quả xác minh riêng ghi tại Chương 7.


## 1.7. Đối tượng sử dụng

- **Sinh viên / người học:** thực hành mô hình hóa, đọc code thuật toán.
- **Giảng viên / người chấm:** đánh giá kiến trúc, toán–lý, chất lượng kỹ thuật.
- **Nhà nghiên cứu mô phỏng (tiềm năng):** sandbox thử nghiệm kịch bản what-if trên dữ liệu tổng hợp.
- *Không phải* hệ thống vận hành thật — không có người dùng cuối là cơ quan chức năng.

## 1.8. Phạm vi dự án

**Trong phạm vi:**
- Mạng giao thông tổng hợp gồm các link/cell và nút giao; lưu vực Flood-lite 3 ô.
- Engine Python: CTM, SCS-CN, IDF, Flood-lite, impact, multirate và các module phân tích.
- Hai hướng mô hình ngập 2-D: `urban_flood2d` (xấp xỉ local-inertial/diffusive-wave) và `swe2d` (Saint-Venant 2-D finite-volume với địa hình tổng hợp, wet/dry, ma sát Manning, mưa/thấm và cảnh vỡ đê).
- SPA React, Express API, MongoDB/Mongoose và viewer Three.js `/globe3d`.
- Kiểm thử Python, API integration và smoke/browser validation theo bằng chứng được ghi ở Chương 7.

**Ngoài phạm vi / chưa được chứng minh:**
- Dữ liệu giao thông, DEM, mưa, cống, sông và quan trắc thật của Hà Nội.
- Hiệu chuẩn và validation thực địa; không dùng output làm dự báo vận hành.
- Ghép SWE-2D trực tiếp vào vòng lặp CTM mặc định; hiện là Analysis request riêng.
- Mạng cống động lực học, điều kiện biên thủy triều/lưu lượng sông đầy đủ, AMR và MUSCL bậc hai.
- Georeferencing/CRS cho viewer và quy mô toàn thành phố.
- Production deployment, TLS/reverse proxy, backup tự động và đầy đủ các pha P0–P13.


## 1.9. Phương pháp thực hiện

| Giai đoạn | Phương pháp | Sản phẩm |
|---|---|---|
| 1. Khảo sát & quy phạm | Đọc kiến trúc và hai tài liệu toán–vật lý, chốt phạm vi prototype | `../_hanoi-city-os-archive/docs/project-guide/*`, `DECISIONS.md` |
| 2. Nền tảng | Auth, RBAC, MongoDB, REST, SPA | `backend/api`, `frontend/web` |
| 3. Engine giao thông–thủy văn | CTM, SCS-CN, Flood-lite, impact và replay | `simulation-core/simulator.py`, `hydrology.py`, `impact.py` |
| 4. Coupling và Analysis | Multirate, assignment, tối ưu, UQ và các module toán–lý | `multirate_coupling.py`, `analysis.py`, các module Python |
| 5. Ngập 2-D và 3-D | Thêm `urban_flood2d`, `swe2d`; đóng gói depth-grid và snapshot để Three.js hiển thị | `urban_flood2d.py`, `swe2d.py`, `Globe3DPage.tsx` |
| 6. Kiểm thử & tài liệu | Golden cases, regression, API/browser validation, báo cáo | 254 Python tests và các tài liệu vận hành/báo cáo |

Nguyên tắc xuyên suốt: **Python là nguồn tính toán**, API là ranh giới kết nối, đơn vị SI được giữ trong lõi, snapshot có metadata lưới/thời gian, deterministic cho các ca có cùng input/seed và tham số chưa hiệu chuẩn luôn được gắn nhãn U.


## 1.10. Kết quả dự kiến

Sản phẩm bàn giao gồm source code full-stack, hướng dẫn chạy local, 35 module Analysis, viewer 3-D có hiển thị snapshot từ các solver và báo cáo này. Bằng chứng kiểm thử được cập nhật tại Chương 7: 254/254 Python tests pass trong lần kiểm tra source snapshot ngày 06/12/2026. Các thông tin thành viên, lớp, giảng viên và ngày nộp vẫn để placeholder để nhóm điền theo dữ liệu thật.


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
| FR-02 | Quản lý kịch bản CRUD | `scenarioRoutes.ts`, `ScenariosPage` | ✅ |
| FR-03 | Validate đầu vào kịch bản | `POST /simulations/validate` | ✅ |
| FR-04 | Chạy mô phỏng chuẩn CTM + Flood-lite + impact tùy chọn | `POST /simulations`, `run_scenario()` | ✅ |
| FR-05 | Xem chi tiết run, metrics và chuỗi thời gian | `RunDetailPage` | ✅ |
| FR-06 | Replay deterministic và compare | `simulationRoutes.ts` | ✅ |
| FR-07 | Chạy 35 module phân tích toán–lý | `POST /analysis`, `AnalysisPage` | ✅; mức độ từng module khác nhau |
| FR-08 | Xem mạng, lưu vực và contracts | `dataRoutes.ts`, `NetworkPage` | ✅ |
| FR-09 | Viewer 3-D hiển thị trạng thái CTM/Flood-lite và snapshot 2-D khi chạy Analysis | `Globe3DPage.tsx` | ✅; cảnh synthetic, chưa georeference |
| FR-10 | Nhận lifecycle events qua WebSocket | `/ws`, `runEvents.ts` | ✅; chưa stream state mỗi tick |
| FR-11 | Quản trị user/role/audit | `adminRoutes.ts`, `AdminPage` | ✅ |
| FR-12 | Ingestion OSM/DEM/quan trắc ngoài | — | ❌ lộ trình |
| FR-13 | Per-tick delta streaming đầy đủ | Chỉ lifecycle events | ⚠️ một phần |


## 2.4. Yêu cầu phi chức năng (NFR)

| ID | Yêu cầu | Cách đáp ứng | Đo lường |
|---|---|---|---|
| NFR-01 | Bảo mật cơ bản | bcrypt, hash session token, CSRF, RBAC server-side | `test_auth_database`, API tests |
| NFR-02 | Tính tái lập | seed, deterministic run, output hash và replay | `test_simulator` |
| NFR-03 | Hiệu năng prototype | solver vectorized NumPy, giới hạn request/rate-limit; chưa benchmark production | test/demo local |
| NFR-04 | Khả dụng local | Node + Python + MongoDB; Redis tùy chọn | `docs/OPERATIONS.md` |
| NFR-05 | Khả bảo trì | unit/integration regression cho các mô-đun trọng yếu | 254 Python tests + API suite được ghi nhận |
| NFR-06 | Minh bạch nguồn dữ liệu | `validity`, `synthetic_unverified`, nhãn U và giới hạn mô hình | response/docs/UI |
| NFR-07 | Accessibility cơ bản | focus-visible, reduced motion, semantic controls | review UI |


## 2.5. Đặc tả nghiệp vụ

**Luồng nghiệp vụ chính — "Chạy kịch bản what-if":**

1. Analyst tạo Scenario (name + inputs: seed, duration, demand, mưa/CN/IDF, closed_link, reduction, pumps, coupling).
2. Hệ thống validate → trả normalized input hoặc problem+json 422.
3. Analyst bấm "Chạy" → API gọi engine → lưu SimulationRun (snapshot + result + sha256) → phát WS events.
4. Analyst xem metrics/biểu đồ, replay để kiểm chứng, compare 2 phương án.
5. Analyst chạy `/analysis` chọn module → nhận JSON chuyên sâu (không persist); riêng `urban_flood2d`/`swe2d` có thể được viewer gọi độc lập và hiển thị bằng snapshot 3-D.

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
        UC7(("Phân tích 35 module"))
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
| Luồng | `POST /api/v1/analysis` → whitelist 35 tên → Python `/internal/v1/analysis` → `run_analysis()` chạy baseline `run_scenario()` một lần rồi dispatch từng handler → lỗi module cô lập trong `module_errors` |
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

- **Giao thông vĩ mô:** LWR, biểu đồ cơ bản tam giác, CTM/Godunov, CFL, node sending/receiving và bảo toàn PCU.
- **Thủy văn:** IDF alternating-block, SCS-CN runoff, Flood-lite lưu trữ–tràn–routing, Manning, bơm/hysteresis.
- **Thủy động lực học:** phương trình Saint-Venant 1-D/2-D theo độ sâu trung bình; local-inertial/diffusive-wave; finite-volume, hydrostatic reconstruction, Rusanov flux, wet/dry và friction Manning.
- **Phân tích và điều khiển:** BPR/UE/SO, Webster/max-pressure, LP/NSGA-II, MPC-lite, game theory và shield-lite.
- **UQ/kiểm chứng:** Monte Carlo, GCI/Richardson, EnKF, golden values, cân bằng thể tích và một phần kiểm tra INV.
- **Kiến trúc phần mềm:** REST, WebSocket lifecycle events, RBAC, deterministic run/replay và Three.js snapshot renderer.


## 3.2. Thuật toán sử dụng

| Nhóm | Thuật toán | Module |
|---|---|---|
| Giao thông | CTM/Godunov, node water-filling, BPR, UE/SO, Webster, green-wave, max-pressure-lite | `simulator.py`, `assignment.py`, `signals.py` |
| Thủy văn | SCS-CN incremental, IDF alternating-block, Flood-lite/D8, Manning, pump hysteresis | `hydrology.py` |
| Coupling | Flood-lite → depth-impact → CTM trong run chuẩn; multirate flood↔traffic có reverse runoff U trong module riêng | `impact.py`, `multirate_coupling.py` |
| Ngập 2-D | Linear diffusion baseline; local-inertial/diffusive-wave; Saint-Venant 2-D finite-volume | `flood2d.py`, `urban_flood2d.py`, `swe2d.py` |
| Tối ưu | LP/HiGHS, pump-ahead, NSGA-II surrogate, SPSA | `optimize.py`, `nsga2.py`, `powergrid.py` |
| UQ/đồng hóa | Monte Carlo/GCI, EnKF và một số diagnostic | `montecarlo.py`, `assimilation.py`, `identifiability.py` |
| Game/ra quyết định | Shapley, Bayesian, LQ-MFG, Stackelberg, CMDP/shield-lite | `equilibrium.py`, `games.py`, `shield.py` |
| AI-lite | LinUCB, R-GCN forward, conformal | `bandit.py`, `rgcn.py`, `conformal.py` |
| Kiểm chứng | Unit/golden tests, lake-at-rest, Ritter/Stoker, volume ledger, subset INV | `tests/`, `invariants.py`, `swe2d.py` |


## 3.3. Cơ sở toán học (công thức cốt lõi)

**CTM — thông lượng qua mặt:**

\[
y_{i,i+1}=\min\{S_i,R_{i+1},N_{i,i+1}\},\qquad n_i^{k+1}=n_i^k+y_{i-1,i}-y_{i,i+1}.
\]

Sending/receiving được giới hạn bởi biểu đồ cơ bản tam giác; bước thời gian phải thỏa điều kiện CFL của link.

**SCS-CN:** `S = 25400/CN − 254` (mm); `Q = (P − 0.2S)²/(P + 0.8S)` khi `P > 0.2S`, ngược lại `Q = 0`.

**Manning:** `Q = (1/n)·A·R^(2/3)·S^(1/2)` cho dòng chảy trong ống/kênh với các giả thiết tương ứng.

**Saint-Venant 2-D theo độ sâu trung bình:** đặt `U = [h, qx, qy]ᵀ`, trong đó `qx = h·u`, `qy = h·v`. Phương trình bảo toàn có dạng:

\[

\frac{\partial U}{\partial t}+
\frac{\partial F(U)}{\partial x}+
\frac{\partial G(U)}{\partial y}=S_b+S_f+S_r.
\]

Với `h > 0`, các flux lý tưởng:

\[
F=\begin{bmatrix}q_x\\ q_x^2/h+gh^2/2\\ q_x q_y/h\end{bmatrix},\qquad
G=\begin{bmatrix}q_y\\ q_x q_y/h\\ q_y^2/h+gh^2/2\end{bmatrix}.
\]

Địa hình đáy `z` được xử lý bằng hydrostatic reconstruction tại mặt ô để giữ nghiệm lake-at-rest; flux số dùng Rusanov. Ma sát Manning được xử lý bán ẩn. Wet/dry đặt vận tốc bằng 0 khi độ sâu dưới ngưỡng `h_dry`.

**Ngân sách thể tích nước của SWE-2D:**

\[
V_{end}-V_0=V_{rain}+V_{inflow}-V_{infiltration}-V_{boundary\ outflow}+\epsilon_{roundoff}.
\]

**BPR:** `t = t₀·(1 + α(v/c)^β)`. **Webster:** phân bổ thời gian xanh theo tỷ lệ lưu lượng bão hòa. **Impact hysteresis:** lọc tăng/giảm bất đối xứng. **EnKF:** cập nhật trạng thái bằng gain Kalman và covariance tổ hợp.


## 3.4. Cơ sở vật lý

- **Dòng xe:** CTM xem xe như dòng liên tục theo mật độ và lưu lượng; đây là mô hình vĩ mô, không phải mô phỏng từng xe.
- **Thủy văn:** mưa được chuyển thành runoff bằng SCS-CN; Flood-lite tích phân thể tích trữ và thoát theo mô hình rút gọn.
- **SWE 2-D:** mô hình Saint-Venant depth-averaged bảo toàn khối lượng và hai thành phần động lượng ngang; có trọng lực, địa hình đáy, ma sát Manning, nguồn mưa, thấm và biên. Đây không phải Navier–Stokes 3-D, không mô hình hóa xoáy rối chi tiết hay cấu trúc cống động lực học.
- **Cảnh vỡ đê:** cao độ crest của các ô được hạ tại thời điểm cấu hình; dòng tràn sau đó do solver tính, không phải animation độc lập.
- **Khí quyển và lưới điện:** chỉ là các module phân tích đơn giản hóa; không nằm trong vòng lặp thủy động lực học chính.


## 3.5. Ngôn ngữ lập trình

| Thành phần | Ngôn ngữ | Phiên bản |
|---|---|---|
| Engine mô phỏng | Python | 3.10+ (stdlib + numpy/scipy/sympy) |
| API backend | TypeScript (Node) | Node 24+, Express 5 |
| Frontend | TypeScript + React | Vite, React Router, RTK Query |
| 3-D viewer | TypeScript + three.js | procedural meshes + solver snapshots |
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
| three.js | Viewer 3-D dựng cảnh procedural, map CTM/Flood-lite và depth-grid `urban_flood2d`/`swe2d` vào mesh |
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
    subgraph ENG["simulation-core — engine"]
        SRV["server.py<br/>loopback + token"]
        CORE["simulator · hydrology<br/>impact · multirate_coupling"]
        MODS["35 module toán<br/>+ analysis.py (35 whitelist)"]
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
| `svc-sim` (vòng lặp mô phỏng) | `simulation-core` HTTP nội bộ | ✅ vai trò tương đương, khác đóng gói |
| `svc-ingest` (connector OSM/thời tiết) | chưa có | ❌ lộ trình |
| `svc-cortex` (AI quyết định) | module toán thay thế (bandit/shield/sectorpack) | ⚠️ một phần |
| MySQL `hcos_core` + Mongo `hcos_ts` + Redis Streams | MongoDB duy nhất + Redis optional cho WS | ⚠️ đơn giản hóa có chủ đích |
| Docker Compose, CI/CD | chạy trực tiếp npm+python | ❌ lộ trình |

**Hình 4.1a — Sơ đồ kiến trúc triển khai thực tế** (bản HTML chỉnh sửa được: `docs/assets/arch-hanoi-city-os.html`):

![Kiến trúc Hanoi City OS](assets/arch-hanoi-city-os.svg)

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
    SVC -->|"loopback HTTP + token"| PY["simulation-core/server.py"]
```

`simulation-core` tổ chức phẳng theo module toán (mỗi file = một miền), `server.py` expose `POST /internal/v1/simulations/{run,validate}` và `/internal/v1/analysis` + `/internal/v1/health` — tất cả bắt buộc Bearer token.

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
        RTR --> AUTH2["authService.ts"]
        RTR --> SIMC["simulatorClient.ts"]
        RTR --> MD["models/*.ts"]
    end
    subgraph PY_L["simulation-core"]
        SRV2["server.py"] --> SIM2["simulator.py — CTM"]
        SIM2 --> HYD["hydrology.py — SCS-CN/Flood-lite"]
        SIM2 --> IMP["impact.py — flood→traffic"]
        ANA["analysis.py — 35 modules"] --> UW["urban_flood2d.py"]
        ANA --> SW["swe2d.py — Saint-Venant 2-D"]
        ANA --> OTH["assignment / signals / UQ / optimization / sector modules"]
    end
    SIMC -->|"loopback HTTP + token"| SRV2
    FE["Globe3DPage.tsx"] -->|"POST /api/v1/analysis"| RTR
    FE -->|"snapshot depth + bed + time"| VIEW["Three.js InstancedMesh"]
    UW --> ANA
    SW --> ANA
    ANA --> FE
```

Các module 2-D là handler trong Analysis API. `swe2d.py` không được gọi trong `run_scenario()` chuẩn; viewer chủ động gửi một Analysis request riêng và dựng lưới từ kết quả trả về. Tuy nhiên, `run_analysis()` hiện gọi `run_scenario()` một lần trước khi dispatch handler; do đó request `swe2d` còn tạo baseline CTM + Flood-lite như dữ liệu nền, rồi mới giải SWE-2D.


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
    S([Bắt đầu run phút m]) --> R{"Mưa uniform hay IDF?"}
    R --> CN["SCS-CN → runoff"]
    CN --> FL["Flood-lite storage / routing / pump"]
    FL --> IMP{"Bật flood→traffic impact?"}
    IMP -->|Có| FACT["depth → link factors"]
    IMP -->|Không| NOFACT["factor mặc định"]
    FACT --> CTM["CTM update theo bước con"]
    NOFACT --> CTM
    CTM --> MET["metrics + cell snapshots"]
    MET --> S2([Phút tiếp theo])
```

**Nhánh Analysis độc lập:** Khi người dùng chọn `urban_flood2d` hoặc `swe2d`, `analysis.py` chạy solver 2-D theo horizon/tham số của scenario và trả `grid`, `bed_elevation_m`, `snapshots`, `ledger` và metadata validity. Đây không phải một bước trong pipeline run mặc định và kết quả không tự động thay thế Flood-lite hay tác động ngược vào CTM.

**Luồng lên 3-D:** `Globe3DPage` gửi Analysis request → Express whitelist → Python `analysis.py` → solver → JSON snapshot → Three.js dựng terrain/water mesh và điều khiển bằng slider thời gian.


## 4.8. Thiết kế API

Base: `/api/v1` (same-origin cookie) + `/internal/v1` (Bearer token, loopback). Lỗi trả **RFC 7807 problem+json**. Bảng endpoint đầy đủ: [Phụ lục C](#phụ-lục-c--api-documentation).

| Nhóm | Endpoint chính | Role |
|---|---|---|
| Auth | `POST /auth/register|login`, `GET /auth/me`, `POST /auth/logout` | public/auth |
| Health/Assets | `GET /health`, `GET /assets/hanoi-terrain.stl` | public/auth |
| Data | `GET /network`, `/basin`, `/contracts` | auth |
| Scenario | `GET|POST /scenarios`, `GET|PATCH|DELETE /scenarios/:id` | owner; mutate: analyst+ |
| Simulation | `POST /simulations/validate`, `GET /simulations`, `POST /simulations`, `GET /simulations/:id`, `POST /:id/replay`, `GET /compare` | owner; mutate: analyst+ |
| Analysis | `POST /analysis` (35 module whitelist, gồm `urban_flood2d`, `swe2d`) | analyst+ (10 req/phút) |
| Admin | `GET /admin/users`, `PATCH /admin/users/:id/role`, `GET /admin/audit` | admin |
| WS | `GET /ws` (upgrade, cookie auth) | auth |

## 4.9. Thiết kế giao diện người dùng (UI/UX)

- **Layout:** sidebar 248px (brand + nav 7 mục + service-state) + topbar sticky (breadcrumb + profile) + content max-width 1440px.
- **Design tokens:** nền `#0a0d12`, panel `#11151d`, một accent `#22d3ee`, semantic green/amber/red; radius 12/8px; Be Vietnam Pro + JetBrains Mono.
- **Nguyên tắc:** một accent duy nhất (không gradient tím), hairline borders, metric card có thanh accent trái, count-up số, stagger-entrance mỗi route, sparkline SVG, viewer 3-D với playback + layer toggles.
- **States:** loading skeleton/spinner, empty state, notice 4 tone, error problem+json → thông báo tiếng Việt. Viewer `/globe3d` có nút chạy CTM + Flood-lite, nút chạy riêng hai solver 2-D và thanh chọn snapshot.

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

```text
/
├── backend/
│   ├── api/                  # Express 5 + TypeScript + Mongoose
│   │   └── src/{routes,services,middleware,models,lib}/
│   └── python/               # Engine, Analysis và tests
│       ├── server.py
│       ├── simulator.py      # CTM và run_scenario
│       ├── hydrology.py      # SCS-CN, IDF, Flood-lite, Manning, pump
│       ├── impact.py         # độ sâu → hệ số ảnh hưởng
│       ├── multirate_coupling.py
│       ├── urban_flood2d.py  # local-inertial / diffusive-wave 2-D
│       ├── swe2d.py          # Saint-Venant 2-D trên terrain
│       ├── shallowwater.py   # SWE 1-D
│       ├── shallowwater2d.py # benchmark SWE 2-D flat-bed cũ
│       ├── analysis.py       # registry 35 module
│       └── (tests/ → ../_hanoi-city-os-archive, 254 test methods)
├── frontend/web/             # Vite + React + TypeScript + Three.js
│   └── src/pages/Globe3DPage.tsx
├── docs/
│   ├── BAO_CAO_DO_AN.md      # báo cáo này
│   ├── giải thích.md         # giải thích chi tiết từng file/hàm
│   └── API.md OPERATIONS.md
├── scripts/dev.mjs
├── package.json
└── package-lock.json

# Ngoài dự án: ../_hanoi-city-os-archive/
#   HANDOFF.md, CHANGES_2026-12-06.md, docs/PROGRESS.md,
#   docs/project-guide/*, docs/archive/*, docs/spec/*,
#   các bản báo cáo/giải thích trùng lặp và ảnh minh họa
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
npm ci
python -m pip install numpy scipy sympy

# 2. Cấu hình
copy .env.example .env   # điền MONGODB_URI, ADMIN_* nếu cần seed admin

# 3. (tùy chọn) seed admin
npm run db:seed-admin
```

Biến môi trường chính: `MONGODB_URI`, `API_HOST/PORT` (4000), `ALLOWED_ORIGINS`, `VITE_PORT` (5173), `HCOS_SIMULATOR_HOST/PORT/TOKEN`, `REDIS_URL` (optional), `ADMIN_EMAIL/PASSWORD/NAME`, `NODE_ENV`/`WEB_DIST` (production). Python cần các thư viện `numpy`, `scipy`, `sympy` theo các module được chọn; repository snapshot không có `requirements.txt`, vì vậy không dùng lệnh `pip install -r requirements.txt`.

## 5.4. Triển khai Frontend

- Dev: `npm run dev --workspace @hcos/web` (Vite :5173, proxy `/api`+`/ws` → :4000).
- Build: `npm run build` → `dist/`; production API serve qua `WEB_DIST` (SPA fallback).
- Không có `VITE_*` secret — token simulator tuyệt đối không lộ client.

## 5.5. Triển khai Backend

- API: `npm run dev --workspace @hcos/api` (tsx watch) hoặc `npm start` production.
- `attachWebSocket(server)` gắn `/ws` cùng HTTP server; `sameOrigin` chỉ áp REST mutations.
- Engine: `python simulation-core/server.py` — bind loopback, bắt buộc `HCOS_SIMULATOR_TOKEN`; health nội bộ `/internal/v1/health`.

## 5.6. Triển khai Database

MongoDB local, DB `hanoi_city_os_local` (theo `.env.example`). Collections tự tạo qua Mongoose; `AuthSession` có TTL index trên `expiresAt`. Test dùng DB riêng `_test` suffix, tự drop — không động DB thật.

## 5.7. Triển khai các chức năng chính

| Chức năng | Cách hiện thực | File tiêu biểu |
|---|---|---|
| Auth/RBAC | bcrypt + session hash + middleware | `authService.ts`, `middleware/` |
| Scenario CRUD | Mongoose + validate | `scenarioRoutes.ts`, `Scenario.ts` |
| Run mô phỏng chuẩn | CTM + Flood-lite + impact tùy chọn | `simulationRoutes.ts`, `simulator.py`, `hydrology.py` |
| Analysis | 35 handler, whitelist Node/Python | `analysisRoutes.ts`, `analysis.py` |
| SWE-2D rút gọn | Local-inertial/diffusive-wave, lưới địa hình, mưa/sink | `urban_flood2d.py` |
| Saint-Venant 2-D | Finite-volume, hydrostatic reconstruction + Rusanov, Manning, wet/dry, rain/infiltration, breach | `swe2d.py` |
| WS realtime | Lifecycle events + Redis optional | `ws.ts`, `events.ts`, `runEvents.ts` |
| 3-D viewer | CTM cell meshes, Flood-lite basin meshes, depth grid terrain/water mesh | `Globe3DPage.tsx` |
| Motion/UI | anime.js + CSS | `lib/animate.ts`, `styles.css` |


## 5.8. Cài đặt thuật toán

Nguyên tắc: mô hình phải có đơn vị, giả định, miền áp dụng và test hồi quy; không coi một benchmark tổng hợp là validation thực địa.

- `simulator._simulate_ctm` — Godunov/CTM với state snapshot từng cell và đối soát PCU.
- `hydrology.scs_cn_runoff_increment_mm` / `run_flood_lite` — runoff và cân bằng thể tích Flood-lite.
- `multirate_coupling.run_two_rate_scenario` — ghép Flood-lite 60 giây với CTM nhiều bước con; reverse traffic→runoff mang hệ số U.
- `urban_flood2d.simulate_urban_flood_2d` — local-inertial hoặc diffusive-wave 2-D; kiểm tra Fr và ngân sách thể tích.
- `swe2d.simulate` / `swe2d.run_flood_scene` — Saint-Venant 2-D theo độ sâu trung bình; hydrostatic reconstruction + Rusanov; ma sát Manning bán ẩn; nguồn mưa/thấm; biên wall/open và vỡ đê.
- `_analysis_swe2d` trong `analysis.py` — chuyển rainfall scenario sang SCS-CN excess series, gọi solver và trả snapshot theo `row-major-yx`.
- `analysis.py` — registry 35 module; lỗi từng module trả trong `module_errors` để không làm sập các module khác.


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
cd simulation-core
python server.py                          # loopback port theo HCOS_SIMULATOR_PORT

# Terminal 3 — Web
npm run dev --workspace @hcos/web          # :5173
# Mở http://127.0.0.1:5173 → đăng ký (analyst) hoặc đăng nhập admin
# Vào /globe3d: chạy CTM + Flood-lite; sau đó chọn Chạy Saint-Venant 2-D để xem terrain/water snapshot
```

Health check: `GET /api/v1/health` → `{database, simulator, redis}`; OPERATIONS.md có bảng sự cố thường gặp.

---

# CHƯƠNG 6. THUẬT TOÁN, MÔ HÌNH VÀ XỬ LÝ CHUYÊN SÂU

## 6.1. Phát biểu bài toán

Trong run chuẩn, đầu vào là mạng giao thông và lưu vực **tổng hợp**, kịch bản `(seed, duration, demand, rainfall, CN/IDF, closed_link, demand_reduction, pumps, coupling)`. Engine tính trạng thái CTM và Flood-lite theo thời gian; nếu bật `couple_flood_to_traffic`, độ sâu Flood-lite được chuyển thành hệ số tác động lên link rồi dùng khi chạy CTM.

Ngoài run chuẩn, hệ thống có các module Analysis riêng để đánh giá các mô hình sâu hơn. Đối với ngập 2-D:

- `urban_flood2d`: local-inertial/diffusive-wave với bed elevation, wet/dry và runoff/sink.
- `swe2d`: hệ Saint-Venant 2-D depth-averaged với độ sâu `h` và lưu lượng đơn vị `qx`, `qy`, địa hình, ma sát Manning, mưa SCS-CN, thấm và tùy chọn vỡ đê.

Mục tiêu SWE-2D là giải bài toán bảo toàn trên lưới và xuất được `depths_m` theo snapshot để trực quan hóa. Đây là Analysis riêng, chưa thay Flood-lite trong run chuẩn và chưa ghép trực tiếp với CTM.


## 6.2. Mô hình hóa bài toán

```mermaid
flowchart LR
  subgraph MAIN["Run chuẩn: run_scenario"]
    D["Demand + seed"] --> CTM["CTM"]
    M["Rain + CN/IDF"] --> FL["Flood-lite"]
    FL --> IMP{"Flood→traffic bật?"}
    IMP -->|Có| FACT["Impact factors"]
    IMP -->|Không| BASE["Không điều chỉnh impact"]
    FACT --> CTM
    BASE --> CTM
    CTM --> RES["EngineResult + snapshots"]
    FL --> RES
  end
  subgraph ANA["Analysis độc lập"]
    SC["Scenario + params"] --> U["urban_flood2d"]
    SC --> S["swe2d — Saint-Venant 2-D"]
    U --> GRID["grid + bed + depth snapshots"]
    S --> GRID
  end
  GRID --> VIEW["Globe3DPage / Three.js"]
  RES --> VIEW
```

`multirate_coupled` là một module phân tích riêng khác: interleave bước Flood-lite và CTM nhiều nhịp, có warm-start/continuation; chiều traffic→runoff dùng proxy `runoff_per_vehicle_mm` mang nhãn U. Không đồng nhất module này với pipeline run chuẩn hoặc coupling SWE-2D. Lưu ý đường thực thi: `run_analysis()` gọi `run_scenario()` một lần trước vòng lặp module; vì vậy một request chỉ chọn `swe2d` vẫn chạy baseline CTM + Flood-lite trước khi handler SWE-2D được thực thi.


## 6.3. Biến đầu vào / đầu ra

**Đầu vào run chuẩn (`ScenarioInput`):** `seed`, `duration_minutes`, `demand_pcu_per_hour`, `closed_link_id`, `demand_reduction_percent`, `rainfall_intensity_mm_per_hour` hoặc rainfall profile, `curve_number`, `idf_parameters`, `rainfall_mode`, `edge_depth_mode`, `couple_flood_to_traffic`, `enable_pumps`.

**Đầu vào module `swe2d`:** nhóm tham số trong `params.swe2d`, gồm `nx`, `ny`, `cell_m`, `t_end_s`, `manning_n`, `post_rain_infiltration_mm_per_hour`, `breach_at_s`, `n_frames`, `cfl`; có thể truyền `bed_elevation_m`/`initial_depth_m` dạng mảng `row-major-yx`.

**Đầu ra run chuẩn:** `baseline`, `alternative`, `flood_lite`, metrics, series, impact (nếu bật), `output_sha256`, `validity`.

**Đầu ra SWE-2D:** `grid{nx,ny,dx_m,dy_m,cell_order,georeferenced}`, `bed_elevation_m`, `bed_elevation_final_m`, `snapshots[{t_s,depths_m,velocity_x_mps,velocity_y_mps,...}]`, `ledger_m3`, `mass_balance_error_m3`, CFL/time metadata và validity status. `depths_m[k]` khớp `bed_elevation_m[k]` với `k = j·nx + i`.


## 6.4. Giả định và điều kiện biên

- Mạng CTM và lưu vực Flood-lite là dữ liệu synthetic; 4 link và 3 ô lưu vực không đại diện toàn Hà Nội.
- CTM sử dụng PCU và là mô hình vĩ mô; `microscopic.py` là module phân tích riêng, chưa ghép focus-zone vào simulator.
- Run chuẩn dùng Flood-lite; bật `couple_flood_to_traffic` chỉ truyền flood-depth impact sang traffic. Không mặc định ghép traffic → hydrology.
- `multirate_coupled` là Analysis riêng có hai chiều; hệ số traffic→runoff chưa hiệu chuẩn (U).
- `urban_flood2d` và `swe2d` chạy riêng qua Analysis. `swe2d` mặc định tạo cảnh sông–đê–polder tổng hợp; không phải DEM Hà Nội. Custom `bed_elevation_m` có thể truyền qua params nhưng viewer chưa có workflow nhập GIS/CRS.
- `swe2d` dùng lưới chữ nhật đều, finite-volume bậc một, hydrostatic reconstruction + Rusanov, CFL thích nghi; biên `wall`/`open` trong đó `open` chỉ cho thoát và chặn nhập nước.
- SWE-2D không mô hình hóa dòng 3-D, turbulence, mạng cống động lực học, thủy triều hoặc biên sông có lưu lượng/mực nước tùy ý.
- Tất cả tham số chưa hiệu chuẩn vẫn gắn nhãn U; nghiệm phân tích không phải dự báo thực địa.


## 6.5. Công thức toán học (tóm lược — đầy đủ trong `../_hanoi-city-os-archive/docs/project-guide/02_MATH_AND_PHYSICS.md`)

| Mô hình | Công thức / nguyên tắc lõi | Module |
|---|---|---|
| CTM | `y = min(sending, receiving, capacity)`; bảo toàn PCU | `simulator.py` |
| SCS-CN | `S=25400/CN−254`; runoff tích lũy | `hydrology.py` |
| Flood-lite | `ΔV = inflow − outflow − pump`; D8/Manning | `hydrology.py` |
| Manning | `Q=(1/n)AR^(2/3)S^(1/2)` | `hydrology.py`, `urban_flood2d.py` |
| BPR/UE/SO | `t=t0(1+α(v/c)^β)`; assignment lặp | `assignment.py` |
| Impact | depth→factor + hysteresis | `impact.py` |
| Multirate | Flood-lite 60 s và CTM các substep 5 s; reverse runoff U | `multirate_coupling.py` |
| Local-inertial / diffusive-wave | Flux liên ô theo mặt nước/độ dốc và Manning; `Fr<1` là miền dùng của local-inertial prototype | `urban_flood2d.py` |
| Saint-Venant 2-D | `∂t U + ∂x F(U) + ∂y G(U) = S_b + S_f + S_r` với `U=[h,qx,qy]ᵀ` | `swe2d.py` |
| Rusanov flux | `F* = 0.5(F_L+F_R) − 0.5 a_max(U_R−U_L)` sau hydrostatic reconstruction | `swe2d.py` |
| Manning friction | cập nhật bán ẩn cho `qx`, `qy`; vận tốc đặt 0 ở ô khô | `swe2d.py` |
| Water ledger | `V1−V0 = rain + inflow − infiltration − boundary_outflow + ε` | `swe2d.py` |
| Bơm | `P_el=ρgQH/η` khi đủ head/efficiency | `hydrology.py`, `urban_flood2d.py` |
| EnKF / NSGA-II / LP | các mô-đun phân tích riêng, không mặc định tác động run chuẩn | `assimilation.py`, `nsga2.py`, `optimize.py` |


## 6.6. Thuật toán và cấu trúc dữ liệu — hàm chính

| Hàm | File | Vai trò |
|---|---|---|
| `run_scenario` | `simulator.py` | Điều phối run chuẩn CTM + Flood-lite + impact tùy chọn |
| `_simulate_ctm` | `simulator.py` | Vòng lặp CTM, cell state và continuation |
| `run_flood_lite` | `hydrology.py` | Flood-lite theo phút; state tiếp diễn |
| `run_two_rate_scenario` | `multirate_coupling.py` | Multirate coupling analysis flood↔traffic |
| `simulate_urban_flood_2d` | `urban_flood2d.py` | Local-inertial/diffusive-wave 2-D |
| `simulate` | `swe2d.py` | Bộ giải finite-volume Saint-Venant 2-D |
| `run_flood_scene` | `swe2d.py` | Cảnh tổng hợp/custom terrain, tạo snapshot và volume ledger |
| `_analysis_swe2d` | `analysis.py` | Chuyển scenario thành rainfall excess và gọi solver |
| `VALID_MODULES` / `_MODULE_FUNCS` | `analysis.py` | Registry 35 module Analysis |
| `buildUrbanFloodLayout` / `applyUrbanFloodFrame` | `Globe3DPage.tsx` | Tạo terrain/water mesh và cập nhật frame theo snapshot |


## 6.7. Phân tích độ phức tạp

| Thành phần | Độ phức tạp ước lượng | Ghi chú |
|---|---|---|
| CTM mỗi bước | O(F + C) | F mặt cell, C cell; mạng demo nhỏ |
| Flood-lite | O(B + P) | B ô lưu vực, P phần tử thoát/bơm |
| Multirate | O(T·(N_CTM + N_HYD)) | T số phút mô phỏng |
| `urban_flood2d` | O(N·S) | N số ô lưới, S số bước thích nghi |
| `swe2d` | O(N·S) | N=nx·ny, S bước CFL; flux mảng hóa bằng NumPy |
| Three.js render | O(N) mỗi frame | update instance transforms/màu theo cell |
| Analysis tổng | Một run nền + các handler được chọn | module lỗi được cô lập trong `module_errors` |

Đây là ước lượng theo cấu trúc thuật toán, chưa phải benchmark scaling trên lưới DEM lớn.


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

1. Mọi network, basin, demo river/levee, rainfall parameters và hệ số tác động trong bản bàn giao là synthetic hoặc chưa hiệu chuẩn.
2. CTM là mô hình vĩ mô PCU; mô hình IDM/MOBIL chưa tích hợp vào run giao thông chính.
3. Run chuẩn dùng Flood-lite; khi bật, luồng tác động chính là Flood-lite → impact → CTM. Reverse traffic → runoff chỉ có trong module `multirate_coupled` và dùng hệ số U.
4. `urban_flood2d` là mô hình local-inertial/diffusive-wave theo giả thiết riêng, không phải full SWE.
5. `swe2d.py` giải Saint-Venant 2-D depth-averaged với địa hình và động lượng, nhưng hiện dùng lưới đều, sơ đồ bậc một, cảnh synthetic. Chưa có DEM/CRS Hà Nội, MUSCL bậc hai, AMR, thủy triều/biên sông nhập nước, mạng cống động lực học và hiệu chuẩn.
6. SWE-2D chưa ghép vào run chuẩn CTM/Flood-lite; viewer chạy Analysis request riêng, nên các kết quả 3-D là các lớp snapshot độc lập.
7. Một phần module Analysis là prototype/rút gọn/surrogate; 35 module không đồng nghĩa 35 solver đã được tích hợp vào một mô hình đô thị thống nhất.
8. Các check bất biến hiện tại chưa phủ đủ toàn bộ INV-01…20; GCI/MMS có giới hạn theo từng phương trình, chưa là VVUQ hoàn chỉnh.



## 6.11. Triển khai SWE-2D và kết nối viewer

**Mô hình `swe2d.py`.** Solver lưu trạng thái theo cell `h`, `qx=h·u`, `qy=h·v` và bed `z`, dùng finite-volume trên lưới chữ nhật đều. Mỗi mặt ô được xử lý bằng hydrostatic reconstruction (Audusse) trước Rusanov flux; source term địa hình được cân bằng nhằm giữ trạng thái lake-at-rest. Ma sát Manning được xử lý bán ẩn; ô có `h ≤ h_dry` được xem là khô và vận tốc bằng 0. Bước thời gian thích nghi theo CFL, có cắt bước tại thời điểm output, rainfall interval và breach event.

**Nguồn và biên.** Module Analysis lấy rainfall profile của scenario, chuyển mưa thành SCS-CN excess theo chuỗi phút rồi truyền vào solver. Có infiltration hậu mưa; biên `wall` phản xạ và `open` chỉ cho outflow/chặn inflow. Cảnh mặc định tạo sông, hai tuyến đê và polder tổng hợp; `breach_at_s` hạ bed crest tại các ô được chỉ định. Khi truyền `bed_elevation_m`, solver nhận lưới custom dạng `row-major-yx`; hiện chưa có pipeline nhập DEM/CRS từ UI.

**Hợp đồng output.** JSON gồm kích thước lưới và cell size, bed trước/sau breach, final depth, snapshot `{t_s, depths_m, velocity_x_mps, velocity_y_mps}`, volume ledger, residual và thông tin solver/validity. Index phẳng `k = j·nx + i`; Three.js dùng cùng index cho terrain tile và water tile. Với SWE-2D, bed height và water depth dùng chung hệ số đứng `2.4 world units/m`, vì vậy water surface biểu diễn `z+h` trên cùng một hệ tỷ lệ. Snapshot slider điều khiển frame, không nội suy thay đổi vật lý giữa hai frame.

**Kiểm chứng đã có.** `test_swe2d.py` và `test_analysis_swe2d.py` kiểm tra hồ đứng yên trên đáy dốc/gò nhô, nghiệm Ritter dry-bed, Stoker wet-bed, đồng nhất theo chiều ngang, thứ tự trục, tính tất định, dương độ sâu, volume ledger, mưa/nguồn điểm, open boundary không nhập nước, sông đứng yên khi đê nguyên và nước vào polder sau breach. Change log ghi sai số L1 xấp xỉ 1.5% (Ritter) và 1.2% (Stoker) ở cấu hình benchmark tương ứng.

**Giới hạn.** Đây là SWE 2-D độ sâu trung bình, không phải Navier–Stokes 3-D. Sơ đồ hiện tại bậc một; chưa MUSCL/TVD bậc hai, AMR, lưới không cấu trúc, biên thủy triều/mực nước nhập, mạng cống động lực học, DEM Hà Nội hay validation thực địa. `swe2d` chỉ được gọi qua Analysis API; nó chưa thay thế Flood-lite trong `run_scenario()` và chưa được ghép với CTM.

## 6.12. Kiểm kê độ phủ lõi toán-lý so với `02_MATH_AND_PHYSICS.md`

Đối chiếu toàn bộ `simulation-core/` (33 module `.py`, `analysis.py` với whitelist ~35 handler) với đặc tả toán–lý §2–§18 trong `../_hanoi-city-os-archive/docs/project-guide/02_MATH_AND_PHYSICS.md`. Tiêu chí "đã triển khai" = có module chạy được (kể cả dạng simplified/lite/surrogate); "một phần" = hàm có nhưng chưa nối vào API/UI hoặc chỉ baseline.

**Kết quả tổng hợp: lõi mô phỏng toán–lý đạt khoảng 70%** đặc tả §2–§15 — nhóm thủy văn/ngập cao nhất (~85%, gồm SCS-CN, Flood-lite, `urban_flood2d`, `swe2d`, `rainfall.py`), nhóm AI Cortex & mạng thấp nhất (~55%, chủ yếu baseline thay vì RL thật).

**Hình 6.12a — Độ phủ theo nhóm mục của đặc tả** (bản HTML chỉnh sửa được: `docs/assets/math-coverage.html`):

![Độ phủ lõi toán-lý](assets/math-coverage.svg)

**Bảng 6.12 — Ma trận độ phủ lõi toán–lý theo từng mục đặc tả:**

| § spec | Nội dung đặc tả | Module/code triển khai | Độ phủ | Trạng thái & hạn chế |
|---|---|---|---|---|
| §2 | Đa nhịp, ghép nối mô hình | `multirate.py`, `multirate_coupling.py` | ~90% | Coupling 5 s CTM ↔ 60 s flood-lite có sẵn trong run chuẩn; chiều reverse dùng proxy chưa hiệu chuẩn |
| §3 | Giao thông & nhu cầu | `simulator.py` (CTM/LWR), `demand.py`, `assignment.py` | ~80% | `microscopic.py` (IDM/MOBIL) có code nhưng chưa nối vào sim chính/UI |
| §4 | Trò chơi & gán lưu lượng | `equilibrium.py`, `games.py` | ~75% | Wardrop/PoA/Stackelberg mức giản lược; chưa có MFG đầy đủ |
| §5 | Tín hiệu giao thông | `signals.py` | ~70% | Đã có sóng xanh 2 chiều + `cycle_sweep`; chưa có actuated/adaptive signal |
| §6 | Metro | `metro.py` | ~75% | Đã merge logit shares, line cascade; chưa có dispatch MILP |
| §7 | Thủy văn & ngập | `hydrology.py`, `urban_flood2d.py`, `swe2d.py`, `rainfall.py`, `flood2d.py`, `shallowwater*.py` | ~85% | Nhóm mạnh nhất: SCS-CN, Flood-lite, 2 solver terrain 2-D có benchmark giải tích |
| §8 | Tác động & cascade | `impact.py`, `cascade.py` | ~65% | `cascade.py` (betweenness, k-core, percolation, SIR, viability) có code nhưng **chưa nằm trong whitelist `analysis.py`** → chưa demo được qua API/UI |
| §9 | Lưới điện | `powergrid.py`, `power_dispatch.py`, `power_balance.py` | ~55% | PTDF/LODF/N-1 có; chưa có OPF/ED đầy đủ, pin Li-ion |
| §10 | Chất lượng không khí | `airquality.py`, `chemistry.py` | ~60% | Gaussian plume/AQI/chemistry rút gọn, nhiều nhãn U |
| §11 | Tối ưu & điều khiển | `optimize.py`, `mpc.py`, `nsga2.py`, `pump_lp.py`, `safecontrol.py` | ~65% | PID/SPSA/LP/NSGA-II rút gọn; VRP ngoài phạm vi spec |
| §12 | Kiểm chứng & UQ | `montecarlo.py`, `mms.py`, `conformal.py`, `identifiability.py`, `assimilation.py`, `metrics.py`, `si.py`, `invariants.py`, `invariant_extras.py` | ~75% | Đủ bộ công cụ UQ; `mms.py` chỉ cho bài toán nhiệt 1D, không phải SWE |
| §13 | Bất biến | `invariants.py`, `invariant_extras.py` | ~55% | Chỉ tập con INV của spec; chưa có ma trận INV-01…20 đầy đủ |
| §14 | AI Cortex | `bandit.py`, `shield.py`, `rgcn.py` | ~40–55% | Baseline (LinUCB, shield, R-GCN lite); chưa có RL/CMDP thật, world model |
| §15 | Mạng & phục hồi | `resilience.py`, `sectorpack.py`, `cascade.py` | ~65% | Bruneau 4 chiều + SPF-lite; một phần hàm cascade chưa expose |
| §16–18 | Danh mục module, kiểm chứng, lộ trình | `analysis.py` registry | — | §16 là catalog đối chiếu (đã dùng làm cơ sở bảng này); §17–18 là ma trận trạng thái và lộ trình, không phải mô hình cần code |

**Tính năng có code nhưng chưa thể demo** (module tồn tại, không có trong `VALID_MODULES`/`MODULE_LABELS`): `bandit`, `cascade`, `conformal`, `games`, `microscopic`, `mpc`, `optimize`, `waterquality`, `rainfall`. Muốn demo được chỉ cần thêm handler vào `analysis.py` + label vào `AnalysisPage.tsx` — việc nhỏ, đáng làm ở phiên sau.

**Tính năng chưa có hoàn toàn:** microscopic coupling vào sim chính, actuated/adaptive signal control, metro dispatch MILP, OPF/ED lưới điện đầy đủ + pin, RL thật cho Cortex (CMDP/CPO, world model), `svc-ingest`/streaming dữ liệu thật, DEM/mưa/lưu lượng quan trắc Hà Nội, E2E browser suite và CI.

# CHƯƠNG 7. KIỂM THỬ VÀ ĐÁNH GIÁ (TESTING & EVALUATION)

> **Lưu ý trạng thái:** sau khi báo cáo được lập, toàn bộ test suite đã được **di chuyển ra ngoài dự án** tại `../_hanoi-city-os-archive/backend/python/tests/` (254 tests) và `../_hanoi-city-os-archive/backend/api/test/` (API integration), đồng thời gỡ script `npm test` khỏi `package.json`. Các kết quả kiểm thử trình bày trong chương này là **bằng chứng lịch sử của snapshot trước khi dọn dẹp**; để tái chạy, khôi phục thư mục test từ archive.

## 7.1. Chiến lược kiểm thử

Kiểm thử có ba lớp chính: (1) unit/golden tests cho solver và mô-đun; (2) Python HTTP/analysis integration; (3) Node API + browser smoke được ghi trong nhật ký xác minh. Không xem test suite là bằng chứng validation thực địa.

```mermaid
flowchart BT
  T1["Python unittest — 254 tests"] --> T2["Python HTTP + Analysis integration"]
  T2 --> T3["Express API integration — npm test"]
  T3 --> T4["typecheck + build"]
  T4 --> T5["Chromium / SwiftShader smoke /globe3d"]
```

Test SWE-2D tập trung vào nghiệm lake-at-rest, Ritter/Stoker, dương độ sâu, cân bằng thể tích, biên không nhập nước và hợp đồng JSON/snapshot. Đây là verification ở mức code/benchmark, không thay validation bằng số liệu đo.


## 7.2. Unit Testing (Python)

`../_hanoi-city-os-archive/backend/python/tests/` có **22 file test và 254 test methods** trong source snapshot (đã lưu trữ, không còn trong source). Nhóm test chính:

- CTM: deterministic run, CFL, bảo toàn PCU, cell snapshot và topology.
- Hydrology: SCS-CN golden values, IDF alternating-block, Manning, bơm và volume balance.
- Analysis/API: kiểm tra 35 module registry, tham số sai, `module_errors`, `urban_flood2d` và `swe2d` handler.
- SWE-1D/2D: lake-at-rest trên đáy dốc, Ritter dry-bed, Stoker wet-bed, transverse consistency, row-major index, rainfall/inflow/boundary ledger, dương độ sâu, open boundary không nhập nước, vỡ đê và cảnh sông/polder.
- Các batch module: assignment, traffic signals, metro, powergrid, airquality, optimization, assimilation, shield, R-GCN, invariants và cascade.

Không phải mọi module có cùng độ sâu kiểm chứng; các module nghiên cứu/đơn giản hóa vẫn cần benchmark chuyên biệt.


## 7.3. Integration Testing

- `test_server.py` + `test_internal_simulator.py`: HTTP thật trên loopback — token bắt buộc (403), input sai (422), run/validate/replay (200), health.
- `test_auth_database.py`: register/login/logout/me, session TTL, role.

## 7.4. System Testing (Node API — `npm test`)

API integration suite kiểm tra auth, RBAC, CSRF, scenario/run CRUD, ownership, replay, compare, asset và analysis route. `../_hanoi-city-os-archive/CHANGES_2026-12-06.md` ghi nhận lần chạy API test thành công bằng FerretDB 1.24 với SQLite handler làm backend tương thích MongoDB do sandbox không có `mongod`; đây không đồng nghĩa đã xác minh trên MongoDB production.


## 7.5. Kiểm thử giao diện

Bản ghi `../_hanoi-city-os-archive/CHANGES_2026-12-06.md` nêu smoke browser bằng Chromium/SwiftShader cho `/globe3d`, bao gồm CTM + Flood-lite và solver `swe2d`: mesh terrain/water dựng được, slider snapshot hoạt động, không có lỗi JavaScript trong ca đã chạy. Đây là smoke test thủ công/tự động hóa cục bộ, không phải E2E suite bao phủ mọi luồng người dùng. Chưa có Playwright/Cypress suite duy trì trong repository.


## 7.6. Kiểm thử hiệu năng

Chưa có benchmark chính thức theo kích thước thành phố hoặc lưới địa hình lớn. `swe2d.py` được vector hóa NumPy và được ghi nhận chạy cảnh demo 56×56 trong thời gian ngắn ở môi trường phát triển; con số này chỉ là quan sát trên cấu hình demo, không phải cam kết thông lượng. Chưa có phép đo scaling theo nx/ny, thời lượng, số snapshot hoặc concurrent users. Không claim hiệu năng production.


## 7.7. Kiểm thử bảo mật

- Token simulator: request thiếu/sai → 403 (test).
- Session: chỉ hash trong DB; logout → 401 sau đó.
- CSRF: mutation cross-origin → 403.
- RBAC: viewer → admin routes 403; analyst → run người khác 404/403 (ownership).
- `.env`, token không xuất hiện trong bundle (`grep VITE_` sạch).
- helmet headers; payload limit 64kb; rate-limit login/analysis.

## 7.8. Các tình huống thử nghiệm tiêu biểu

| # | Tình huống | Kỳ vọng | Kết quả theo tests/log |
|---|---|---|---|
| 1 | Cùng scenario + seed chạy lại | Kết quả tái lập | ✅ có test deterministic |
| 2 | Mưa → SCS-CN → Flood-lite | Runoff và volume theo golden | ✅ |
| 3 | Flood-lite impact bật/tắt | CTM nhận factor đúng cấu hình | ✅ |
| 4 | Sai params ở một Analysis module | Module lỗi được cô lập | ✅ |
| 5 | SWE-2D lake-at-rest trên đáy dốc/ô khô | Không phát sinh dòng đáng kể | ✅ round-off-level trong benchmark |
| 6 | SWE-2D Ritter dry-bed | Nghiệm số gần nghiệm giải tích | ✅ L1 xấp xỉ 1,5% theo change log |
| 7 | SWE-2D Stoker wet-bed | Plateau và nghiệm tham chiếu | ✅ L1 xấp xỉ 1,2% theo change log |
| 8 | Open boundary sau breach | Biên không tự nhập nước | ✅ regression test |
| 9 | Volume ledger có mưa/thấm/biên | Residual nhỏ | ✅ test ledger |
| 10 | `/globe3d` chạy `swe2d` | Terrain + water snapshot hiển thị | ✅ theo browser smoke log |

Các kết quả định lượng Ritter/Stoker và browser smoke được trích từ `../_hanoi-city-os-archive/CHANGES_2026-12-06.md`; lần kiểm tra hiện tại trong báo cáo chạy lại độc lập Python suite và compileall.


## 7.9. Kết quả kiểm thử (gần nhất)

| Hạng mục | Lệnh / bằng chứng | Kết quả |
|---|---|---|
| Python full suite (chạy lại trên source này) | `cd simulation-core && python -m unittest discover -s tests -p 'test_*.py'` | **254 tests**: 253 pass lượt đầu; 1 test gặp `WinError 10053` (socket abort thoáng qua trên Windows) và **OK khi chạy lại riêng** — flake môi trường |
| Python compile | `python -m compileall -q .` | PASS |
| Node typecheck | Kết quả được ghi trong `../_hanoi-city-os-archive/CHANGES_2026-12-06.md` | PASS theo log; không chạy lại trong lần kiểm tra này |
| Frontend/API build | Kết quả được ghi trong `../_hanoi-city-os-archive/CHANGES_2026-12-06.md` | PASS theo log; không chạy lại trong lần kiểm tra này |
| API integration `npm test` | `../_hanoi-city-os-archive/CHANGES_2026-12-06.md` | PASS trên FerretDB 1.24 SQLite handler; không phải MongoDB thật |
| Browser `/globe3d` | Chromium/SwiftShader trong `../_hanoi-city-os-archive/CHANGES_2026-12-06.md` | PASS theo smoke log |

**Giới hạn tái kiểm tra ở lần lập báo cáo:** môi trường hiện tại có Node.js 22.16.0 trong khi `package.json` khai báo `engines.node >=24`, đồng thời ZIP không chứa `node_modules`; vì vậy không thể tái chạy typecheck/build/npm test ở cùng phiên kiểm tra này. Khi nghiệm thu trên máy phát triển, dùng Node 24+ và MongoDB thật.


## 7.10. Phân tích lỗi và cách khắc phục

Quy trình: reproduce → trace code path → test golden/regression → sửa nguyên nhân gốc.

Hai lỗi quan trọng do bộ kiểm thử SWE-2D mới bắt được:

1. **Vỡ đê làm cao độ tăng thay vì hạ:** hàm cập nhật crest đã dùng `min(z_old, z_new)` để breach chỉ có thể hạ cao độ.
2. **Biên `open` nhập nước vào miền:** ghost state được sửa để chỉ cho dòng thoát, chặn dòng đi vào; regression test kiểm tra thể tích không tăng do biên.

Các test khác xác nhận lake-at-rest trên bed không phẳng, trục x/y, thời gian frame, SCS-CN rainfall excess và volume ledger. Những thay đổi này đều có test hồi quy trong `test_swe2d.py` và `test_analysis_swe2d.py`.


## 7.11. Đánh giá mức độ hoàn thành

| Nhóm yêu cầu | FR | Đánh giá |
|---|---|---|
| Auth/quản trị | FR-01, FR-11 | ✅ đã triển khai prototype |
| Scenario/run/replay/compare | FR-02…06 | ✅ đã triển khai; dữ liệu synthetic |
| Analysis | FR-07 | ✅ 35 handler; không đồng nghĩa 35 mô hình đã hiệu chuẩn |
| Viewer/WS | FR-09, FR-10 | ✅ viewer hiển thị solver snapshots; WS chỉ lifecycle events |
| SWE-2D | nhánh mở rộng FR-07/09 | ✅ solver + API + viewer snapshot; chưa DEM/CRS/field validation |
| Ingestion/streaming đầy đủ | FR-12, FR-13 | ❌/⚠️ còn thiếu |


# CHƯƠNG 8. KẾT QUẢ VÀ THẢO LUẬN (RESULTS & DISCUSSION)

## 8.1. Sản phẩm đã xây dựng

Bản source snapshot Hanoi City OS gồm: Express 5 API, MongoDB/Mongoose, SPA Vite/React/TypeScript, Python engine và viewer Three.js. Python có **35 module Analysis** và **254 test methods**; run chuẩn tập trung CTM + Flood-lite, còn các mô hình 2-D chạy qua Analysis API riêng. `swe2d.py` được nối tới `/api/v1/analysis` và `/globe3d` để render lưới địa hình/nước theo snapshot.


## 8.2. Các chức năng đã hoàn thành

- Auth/RBAC/CSRF/audit và quản lý Scenario/SimulationRun.
- Run chuẩn CTM + Flood-lite; impact Flood-lite → traffic theo tùy chọn; replay/compare.
- Analysis API với 35 module, trong đó có `urban_flood2d` và `swe2d`.
- SWE-2D Saint-Venant trên terrain: depth/momentum 2-D, hydrostatic reconstruction + Rusanov, Manning friction, wet/dry, mưa SCS-CN excess, thấm, biên wall/open, breach.
- Viewer `/globe3d`: road-cell state, occupancy markers, Flood-lite basin cells, terrain heightfield và water meshes từ `urban_flood2d`/`swe2d` snapshots.
- WebSocket lifecycle events; docs README/API/OPERATIONS/PROGRESS/HANDOFF và báo cáo.


## 8.3. Hình ảnh giao diện thực tế

*(Chèn ảnh chụp màn hình từ môi trường chạy thật khi nộp bản cuối; repository không chứa bộ ảnh chụp đầy đủ để tự điền vào báo cáo.)*

| Màn hình | Nội dung cần chụp |
|---|---|
| Auth | Form đăng nhập/đăng ký |
| Dashboard | Metrics và run gần nhất |
| Scenario editor | Inputs demand, rainfall, CN/IDF, pumps, coupling |
| Run detail | Metrics, series, hash và replay/compare |
| Analysis | Registry 35 module và kết quả handler |
| Globe3D – CTM/Flood-lite | Cell road state, marker occupancy, basin water |
| Globe3D – SWE-2D | Terrain heightfield, levee/breach, water surface, snapshot slider và volume ledger |
| Admin | User roles và audit log |


## 8.4. Kết quả chạy thử

Các test suite xác nhận: CTM và Flood-lite chạy với dữ liệu tổng hợp; hai solver 2-D tạo depth snapshots; `swe2d` có nghiệm lake-at-rest, so sánh Ritter/Stoker, kiểm tra volume ledger và cảnh sông–đê–polder. `Globe3DPage` gọi Analysis API độc lập, nhận `bed_elevation_m`, `depths_m` và snapshot time, sau đó cập nhật terrain/water mesh.

Không đưa một con số delay/độ sâu đơn lẻ làm kết quả thực nghiệm vì chưa có bộ kịch bản chuẩn hóa kèm dữ liệu quan trắc. Các chỉ số trong demo chỉ có ý nghĩa minh họa theo input synthetic.


## 8.5. So sánh với mục tiêu ban đầu

| Mục tiêu | Đạt được | Ghi chú |
|---|---|---|
| Mô phỏng giao thông CTM | ✅ | Mạng và demand synthetic |
| Mô phỏng mưa/thủy văn | ✅ | SCS-CN + Flood-lite; chưa là hydraulic city model |
| Coupling ngập→giao thông | ✅ một chiều trong run chuẩn khi bật | Reverse coupling nằm ở module multirate riêng và dùng hệ số U |
| Ngập 2-D | ✅ prototype hai họ mô hình | `urban_flood2d` xấp xỉ; `swe2d` Saint-Venant 2-D có benchmark giải tích |
| Phân tích đa miền | ✅ 35 module | Nhiều module rút gọn/surrogate |
| Tái lập & kiểm chứng | ✅ | 254 Python tests; không đồng nghĩa validation thực địa |
| Full-stack + viewer | ✅ prototype local | Cần máy Node 24+/MongoDB để nghiệm thu cục bộ |
| Ingestion dữ liệu thật | ❌ | Ngoài trạng thái hiện tại |


## 8.6. Ưu điểm

1. **Phân lớp rõ:** Python giữ tính toán, Express là gateway, React/Three.js là visualization.
2. **Có kiểm chứng số ở nhiều tầng:** golden values, mass balance, lake-at-rest, nghiệm Ritter/Stoker và regression tests.
3. **SWE-2D không chỉ là animation:** viewer dựng mặt nước từ output `depths_m` và cao độ đáy solver, có timeline và breach event.
4. **Hợp đồng lưới rõ:** `nx`, `ny`, `dx_m`, `dy_m`, `row-major-yx`, `t_s` giúp nối solver với geometry.
5. **Minh bạch phạm vi:** cảnh/parameter synthetic được gắn nhãn; không tuyên bố DEM hoặc hiệu chuẩn Hà Nội.


## 8.7. Nhược điểm

1. Dữ liệu địa hình, mạng, mưa, cống, sông và tham số chưa được hiệu chuẩn/validation thực địa.
2. CTM là macro PCU; IDM/MOBIL chưa nối vào simulator chính.
3. `swe2d` hiện là finite-volume bậc một, lưới đều; chưa MUSCL bậc hai, AMR hay solver cống/sông hoàn chỉnh.
4. `urban_flood2d` và `swe2d` chạy độc lập qua Analysis, chưa ghép tương tác hai chiều với CTM.
5. Viewer bố trí không gian procedural và synthetic, không có CRS; scale chiều đứng phục vụ quan sát.
6. Một phần Analysis chạy trên surrogate hoặc ví dụ nhỏ; test pass không chứng minh tính đúng cho quy mô đô thị.
7. Chưa có E2E browser suite duy trì, CI pipeline, benchmark tải và hardening production.


## 8.8. Những vấn đề chưa giải quyết

- DEM Hà Nội có metadata CRS, datum/vertical datum và quy trình resampling nhất quán.
- Dữ liệu mưa, mực nước sông, điểm ngập, cống, bơm và lưu lượng giao thông có timestamp/chất lượng/nguồn gốc.
- Biên sông/thủy triều/lưu lượng, cấu trúc cống và kết nối mặt–cống.
- Ghép SWE-2D → độ sâu link → CTM có ánh xạ không gian và thời gian được hiệu chuẩn.
- MUSCL/TVD bậc hai, benchmark wet-dry/oblique dam-break, grid convergence/GCI và validation độc lập.
- Per-tick delta streaming, E2E browser tests, CI, backup và production hardening.
- Chín module toán đã viết nhưng chưa expose qua Analysis API/UI (`bandit`, `cascade`, `conformal`, `games`, `microscopic`, `mpc`, `optimize`, `waterquality`, `rainfall`) — xem bảng 6.12; việc nối handler là khả thi ngay.


## 8.9. Khả năng ứng dụng thực tiễn

- **Giảng dạy:** minh họa CTM, SCS-CN, Flood-lite, Saint-Venant 2-D và sai khác giữa mô hình rút gọn với mô hình động lượng.
- **Nghiên cứu phương pháp:** thử nghiệm solver finite-volume, lake-at-rest, nghiệm dam-break và volume budget trên lưới nhỏ.
- **Trình diễn hệ thống:** cho thấy chuỗi Python → Express → React/Three.js và cách dữ liệu solver được ánh xạ lên mesh.
- **Không phải** công cụ dự báo/vận hành thành phố. Muốn dùng thực tế cần dữ liệu chính thức, hiệu chuẩn, validation độc lập, kiểm định chuyên gia và phân tích rủi ro.


# CHƯƠNG 9. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 9.1. Tổng kết dự án

Repository hiện là **prototype Hanoi City OS chạy local**, gồm SPA React/Three.js, API Express/TypeScript, Python engine và MongoDB. Phần lõi hoạt động rõ nhất là CTM và Flood-lite. Ngoài ra, 35 module Analysis cung cấp các mô hình/thuật toán bổ trợ; riêng ngập 2-D đã có `urban_flood2d` và `swe2d`, với `swe2d` triển khai Saint-Venant 2-D finite-volume trên địa hình tổng hợp và được nối vào viewer bằng snapshot. Python suite được chạy lại trên source snapshot: **254/254 test pass**. Những kết quả này chứng minh khả năng chạy prototype và các ca kiểm chứng đã thiết kế, không chứng minh mô hình đã dự báo đúng Hà Nội.


## 9.2. Kết quả đạt được

- ✅ Full-stack prototype local với auth, scenario, run, replay/compare, analysis và viewer.
- ✅ CTM + Flood-lite; tùy chọn Flood-lite depth → traffic impact.
- ✅ 35 module Analysis; nhiều module ở mức rút gọn/surrogate.
- ✅ `urban_flood2d` local-inertial/diffusive-wave và `swe2d` Saint-Venant 2-D; có API contract và render snapshot trên `/globe3d`.
- ✅ 254 Python tests và compileall pass trong lần kiểm tra source ZIP này.
- ⚠️ Typecheck/build/API test/Chromium smoke được ghi pass trong `../_hanoi-city-os-archive/CHANGES_2026-12-06.md`; lần kiểm tra hiện tại không chạy lại được Node suite do môi trường Node 22.16.0 thấp hơn yêu cầu Node >=24 và ZIP không kèm dependencies.
- ❌ Chưa có DEM/CRS/quan trắc thật và chưa validation thực địa.


## 9.3. Kiến thức và kinh nghiệm thu được

- Kiến trúc full-stack: REST + WS + RBAC + event-driven invalidation.
- Mô hình toán–vật lý: CTM, SCS-CN, Manning, BPR, Webster, EnKF, LP/NSGA-II, game theory.
- Kỹ thuật: deterministic simulation, golden-value testing, mass-balance debugging, Godunov schemes, hysteresis filtering.
- Quy trình nhóm: phân chia frontend/API/engine, contract tích hợp, docs-first.

## 9.4. Hạn chế còn tồn tại

Các hạn chế chính: dữ liệu synthetic; một số mô-đun không liên kết trực tiếp vào state CTM; `swe2d` là solver 2-D depth-averaged trên lưới đều với sơ đồ bậc một; viewer chưa georeference; chưa có hydraulic network đầy đủ, biên sông/thủy triều và validation thực địa.

**Bảng 9.1 — Giới hạn theo đặc tả:**

| Hạng mục | Trạng thái thực tế |
|---|---|
| §2 multirate | ⚠️ `multirate_coupled` đã interleave Flood-lite/CTM trong Analysis; reverse runoff có hệ số U; rollback/error budget chưa đầy đủ |
| §3 traffic | ✅ CTM macro; ⚠️ IDM/MOBIL chưa flux-match với simulator |
| §4 assignment/game | ⚠️ BPR/UE/SO và một số game theory; nhiều phần chỉ trên mạng/ma trận nhỏ |
| §5 signals | ⚠️ Webster/max-pressure-lite/green-wave; chưa đủ phối hợp tín hiệu mạng lớn |
| §7.2–7.4 hydrology | ✅ IDF/SCS-CN/Flood-lite/Manning/pump với dữ liệu synthetic |
| §7.5 urban 2-D reduced | ⚠️ `urban_flood2d`: local-inertial/diffusive-wave, `Fr<1` là miền dùng; chưa thay thế full SWE |
| §7.5 Saint-Venant 2-D | ✅ `swe2d.py`: h/qx/qy, hydrostatic reconstruction + Rusanov, Manning semi-implicit, wet/dry, rainfall excess, infiltration, wall/open boundary, breach; test lake-at-rest/Ritter/Stoker/ledger; ⚠️ chưa DEM/CRS/field validation, MUSCL/AMR/biên thủy triều/cống động |
| §7.5 legacy benchmarks | `shallowwater.py` 1-D đã sửa bed source; `shallowwater2d.py` giữ benchmark Rusanov flat-bed |
| §7.6–7.7 | ✅ Manning/pump và mapping hydrology→link mức synthetic |
| §9–10 | ⚠️ DC power grid và air-quality là mô hình phân tích rút gọn |
| §11–12 | ⚠️ optimization/UQ/assimilation có module, chưa tạo vòng calibration/validation thực địa |
| §13 invariants | ⚠️ chỉ triển khai một tập con, chưa đủ INV-01…20 |
| §14 AI | ⚠️ bandit/R-GCN forward/conformal/shield ở mức prototype, chưa train hoặc chứng minh safety liên tục |
| §15 network/resilience | ⚠️ cascade/percolation/viability/identifiability trên ví dụ nhỏ |
| Sector packs | ⚠️ mới khung SPF-lite, chưa đủ module ngành |


## 9.5. Hướng phát triển ngắn hạn

1. Thêm DEM có CRS/vertical datum, resampling và import pipeline; kiểm tra thứ tự row-major-yx và cell dimensions.
2. Mở rộng benchmark SWE-2D: oblique dam-break, wet-dry front, open-boundary prescribed stage/discharge và grid convergence.
3. So sánh bậc hội tụ, sai số thể tích, sai số độ sâu và sensitivity theo `dx`, `dt`, `Manning n`.
4. Bổ sung E2E test cho luồng Analysis → SWE-2D → 3-D snapshot và test với MongoDB thật.
5. Đồng bộ tài liệu trạng thái (PROGRESS/STATUS lưu trữ), README và report theo test evidence từng phiên bản.


## 9.6. Hướng phát triển dài hạn

1. **Hydrodynamic core:** nâng cấp flux reconstruction/limiting, second-order MUSCL/TVD, wet-dry robust treatment, source-term balance và AMR nếu kích thước lưới yêu cầu.
2. **Biên và công trình:** boundary condition theo mực nước/lưu lượng sông, tidal forcing, cống/cửa van/bơm và kết nối surface–sewer.
3. **Coupling đa miền:** ánh xạ depth grid → link exposure theo GIS; tích hợp SWE-2D và CTM theo thời gian với conservation/rollback rõ ràng.
4. **Calibration & validation:** thu thập DEM, mưa, mực nước, điểm ngập và tốc độ/lưu lượng; dùng hold-out event để validation; chuyển nhãn U chỉ khi có bằng chứng.
5. **VVUQ:** hoàn thiện MMS phù hợp, GCI cho SWE-2D, ensemble uncertainty, error budget và các bất biến còn lại.
6. **Sản phẩm:** E2E/CI, quan sát hiệu năng, backup/restore, TLS và triển khai có kiểm soát.
7. **City OS đầy đủ:** chỉ mở rộng các pha P0–P13 sau khi nền dữ liệu, mô hình và validation được khóa.


# TÀI LIỆU THAM KHẢO

1. Daganzo, C. F. (1994). *The Cell Transmission Model: A Dynamic Representation of Highway Traffic Consistent with the Hydrodynamic Theory*. Transportation Research B.
2. USDA-SCS (1986). *Urban Hydrology for Small Watersheds* (Technical Release 55) — phương pháp Curve Number.
3. Chow, V. T. (1959). *Open-Channel Hydraulics* — công thức Manning.
4. Wardrop, J. G. (1952). *Some Theoretical Aspects of Road Traffic Research*. Proceedings of the Institution of Civil Engineers.
5. Webster, F. V. (1958). *Traffic Signal Settings*. Road Research Technical Paper No. 39, HMSO.
6. Varaiya, P. (2013). *Max Pressure Control of a Network of Signalized Intersections*. Transportation Research B.
7. Evensen, G. (2003). *The Ensemble Kalman Filter*. Springer.
8. Deb, K. et al. (2002). *A Fast and Elitist Multiobjective Genetic Algorithm: NSGA-II*. IEEE Transactions on Evolutionary Computation.
9. Saint-Venant, A. J. C. B. de (1871). *Théorie du mouvement non permanent des eaux, avec application aux crues des rivières et à l'introduction des marées dans leur lit*.
10. Rusanov, V. V. (1961). *The Calculation of the Interaction of Non-Stationary Shock Waves with Barriers*. USSR Computational Mathematics and Mathematical Physics.
11. Audusse, E., Bouchut, F., Bristeau, M.-O., Klein, R., & Perthame, B. (2004). *A fast and stable well-balanced scheme with hydrostatic reconstruction for shallow water flows*. SIAM Journal on Scientific Computing.
12. Stoker, J. J. (1957). *Water Waves: The Mathematical Theory with Applications*. Interscience.
13. Saint-Venant equations & Rusanov flux — tài liệu nội bộ `../_hanoi-city-os-archive/docs/project-guide/02_MATH_AND_PHYSICS.md`.
14. Tài liệu dự án: `README.md`, `docs/API.md`, `docs/OPERATIONS.md`, `../_hanoi-city-os-archive/docs/PROGRESS.md`, `../_hanoi-city-os-archive/docs/project-guide/*`, `../_hanoi-city-os-archive/HANDOFF.md`, `TESTING.md`.

*(Lưu ý: các tài liệu quy phạm nội bộ `01_SYSTEM_ARCHITECTURE.md` và `02_MATH_AND_PHYSICS.md` là nguồn thiết kế chính của đồ án.)*

---

# PHỤ LỤC A — MÃ NGUỒN QUAN TRỌNG

## A.1. Engine lõi — `simulation-core/simulator.py` (trích)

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

## A.2. Ghép đa nhịp (multirate) — `multirate_coupling.py`

```python
def run_two_rate_scenario(payload):
    """Analysis riêng: interleave Flood-lite 60 s và CTM substeps.
    Flood depth có thể làm thay đổi impact lên traffic; chiều traffic→runoff
    là proxy runoff_per_vehicle_mm, phải giữ nhãn U."""
    # triển khai chi tiết trong simulation-core/multirate_coupling.py
```

**Ranh giới:** hàm trên không phải `run_scenario()` mặc định; SWE-2D cũng chưa được cắm vào coupling này.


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

## A.4. Analysis orchestration — `simulation-core/analysis.py`

```python
# Trích lược registry trong simulation-core/analysis.py
_MODULE_FUNCS = {
    # ... các handler phân tích khác ...
    "urban_flood2d": _analysis_urban_flood2d,
    "swe2d": _analysis_swe2d,
}

# _analysis_swe2d:
# 1) lấy thời lượng/rainfall/CN từ scenario;
# 2) tạo chuỗi SCS-CN excess theo phút;
# 3) gọi swe2d.run_flood_scene(...);
# 4) trả grid + bed + snapshots + volume ledger + validity.
```

Mỗi handler được bắt lỗi riêng và trả nội dung lỗi trong `module_errors`; registry hiện tại có 35 tên module được whitelist đồng bộ giữa Python và Express.


## A.5. Cây module Python (rút gọn)

```text
simulator.py       CTM + run_scenario + topology/cell snapshots
hydrology.py       IDF + SCS-CN + Flood-lite + Manning + pump
impact.py          depth → link impact + hysteresis
multirate_coupling.py  multirate flood-lite ↔ CTM (Analysis riêng)
flood2d.py         diffusion 2-D baseline tuyến tính
urban_flood2d.py   local-inertial / diffusive-wave 2-D trên bed grid
shallowwater.py    Saint-Venant 1-D, hydrostatic reconstruction
shallowwater2d.py  benchmark dam-break 2-D flat-bed cũ
swe2d.py           Saint-Venant 2-D terrain-aware, h/qx/qy, Rusanov
analysis.py        35 handler Analysis + validation/module_errors
invariants.py      subset checks; chưa đủ INV-01…20
(tests/ đã chuyển ra ../_hanoi-city-os-archive — 22 files / 254 test methods)
```

`analysis.py` là cổng điều phối; các mô hình ngập 2-D chưa thay thế Flood-lite trong `run_scenario()` chuẩn.


# PHỤ LỤC B — HƯỚNG DẪN CÀI ĐẶT VÀ SỬ DỤNG

Đã trình bày chi tiết ở mục 5.11 và `docs/OPERATIONS.md`. Tóm tắt:

```powershell
npm ci
copy .env.example .env     # điền MONGODB_URI (+ ADMIN_* để seed)
npm run db:seed-admin      # tùy chọn
npm run dev --workspace @hcos/api     # terminal 1 (:4000)
python simulation-core/server.py       # terminal 2 (engine, token)
npm run dev --workspace @hcos/web     # terminal 3 (:5173)
```

Sử dụng: đăng ký → analyst → tạo kịch bản → chạy → xem run → replay/compare → Analysis 35 module → `/globe3d`; trong viewer có thể chạy riêng `urban_flood2d` hoặc `swe2d` rồi kéo slider snapshot.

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
| POST | `/analysis` | analyst+, 10/phút | `{scenario\|runId, modules[], params{}}` → 35 module, gồm `urban_flood2d`, `swe2d` |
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
| TV3 — [Họ tên] | Engine mô phỏng & toán–lý | Python: CTM, SCS-CN, Flood-lite, impact, multirate, `urban_flood2d`, `swe2d`, các module Analysis, 254 test methods | `simulation-core/**` | ~34% |

**Ma trận phụ thuộc:** TV1 →(REST+WS) TV2 →(token) TV3 →(result+events) TV2 →(WS) TV1.

**Điểm tích hợp phối hợp:** contract simulatorClient↔server.py; RunEvent schema; AnalysisModuleName↔whitelist; `.env.example` chung.

**Kết quả đóng góp (minh họa):**
- TV1: 11 trang/route, design system, WS live-invalidation, motion tôn trọng accessibility.
- TV2: 8 nhóm REST route + WS hub + Redis opt, 5 models TTL/audit, integration test DB cô lập.
- TV3: 35 module Analysis Python, 254 Python tests, golden-value/physics verification, CTM + Flood-lite, multirate analysis và SWE-2D output sang 3-D; 35 module Analysis.

# PHỤ LỤC F — NHẬT KÝ PHÁT TRIỂN DỰ ÁN

| Giai đoạn | Nội dung chính | Commit (rút gọn) |
|---|---|---|
| Nền tảng | Auth+RBAC+Mongo+REST khung, SPA đầu tiên | — |
| Engine lõi | CTM + SCS-CN/flood-lite + impact + replay/compare | — |
| Analysis v1 | `analysis.py` 8 module + endpoint + UI trang Phân tích | `8e7bed70` |
| Module batch | nsga2/mms/sir/stackelberg/invariants… 13→22→27 module | `d462d413`, `3405d7b5`, `e8aa0e76` |
| Coupling & 3-D | coupled_demand, STL asset, viewer three.js `/globe3d` | `23ba8617` |
| Multirate analysis | Interleave Flood-lite/CTM; chiều traffic→runoff là proxy U; EnKF feedback ở mức thử nghiệm | `7c9f36f4` |
| UI redesign | dark mission-control → field instrument (1 accent) | `5ff614f0`, `df81f946`, `cb084dda` |
| WS consumption | SPA consume `/ws` + invalidate RTK tags | `a017e82a` |
| Batch-6 spec | powergrid/airquality/optimize/shield/si/sectorpack/rgcn → 35 module | `3c5e97f6` |
| SWE-2D + 3-D | thêm `swe2d.py`, Analysis handler, Express/TypeScript whitelist và terrain/water snapshots trên `/globe3d` | `../_hanoi-city-os-archive/CHANGES_2026-12-06.md` |
| Docs & hoàn thiện | README/OPERATIONS/HANDOFF/STATUS/TESTING/.env + báo cáo | `75178e7f`, `c5dd563d` |

*(Lịch sử commit đầy đủ: `git log` trên branch `public-release`.)*

---

*Báo cáo này được cập nhật theo source snapshot `simulation-main-swe2d-3d.zip` ngày 06/12/2026, đối chiếu `../_hanoi-city-os-archive/docs/PROGRESS.md`, `../_hanoi-city-os-archive/CHANGES_2026-12-06.md`, mã backend/API/frontend và hai tài liệu toán–vật lý (nay lưu trữ tại `../_hanoi-city-os-archive/`). Python suite được chạy lại trong lần cập nhật báo cáo: 254 tests, 253 pass ngay lượt đầu; 1 test (`test_middleware_requires_session_and_rejects_cross_origin_posts`) gặp lỗi socket Windows `WinError 10053` thoáng qua và **pass khi chạy lại riêng** — lỗi môi trường, không phải lỗi logic. Compileall pass. Typecheck/build/API integration/Chromium smoke được ghi nhận trong `../_hanoi-city-os-archive/CHANGES_2026-12-06.md`, nhưng không chạy lại ở môi trường lập báo cáo do Node 22.16.0 thấp hơn yêu cầu >=24 và ZIP không kèm node_modules. Tất cả kết quả mô phỏng đang dựa trên dữ liệu synthetic/nhãn U; chưa phải kết quả thực nghiệm hoặc hệ thống vận hành, chưa hoàn tất P0–P13.*
