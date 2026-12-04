# HANOI CITY OS — BACKEND

**Công nghệ · Thiết kế hệ thống · Hướng dẫn triển khai chi tiết**

## 0. Điều khiển tài liệu và cách đọc

### 0.1 Thông tin tài liệu

| Trường | Giá trị |
|---|---|
| doc_id | DOC-BE |
| file | HANOI_CITY_OS_BACKEND.md |
| version | 0.9.0 |
| status | Draft-for-approval (người duyệt: R-HUM = Hiếu) |
| date | 2026-11-27 |
| depends_on | `BTL.pptx` (6 slide; hai lần đính kèm 2026-11-16 và 2026-11-27 có cùng mã băm); tài liệu 01, 02, 03, 07, 09, 20 (§0–§3), 21, 22, PLAN, AGENTS_RULES, CODING_STANDARDS |
| audience | nhóm 3–4 sinh viên làm bài tập lớn; AI coding agent dựng backend; người chấm (qua README và báo cáo) |
| phạm vi | toàn bộ phía máy chủ: API, dữ liệu, mô phỏng, AI, bảo mật, cấu hình, triển khai, vận hành, kiểm thử; **không** gồm mã giao diện |
| cách tạo | các khối "trích" giữ **nguyên văn** từ tài liệu nguồn đã duyệt và ghi nguồn ngay ở tiêu đề (`nguồn [NN §k]`); phần khung, phần nối hai tầng và hướng dẫn từng bước (§8) viết mới |

**Sứ mệnh (nguyên văn yêu cầu, 2026-11-27 12:23, kèm `BTL.pptx`):** "Huỷ nhiệm vụ cũ đang làm, từ toàn bộ file đã tạo và các file sau tạo 1 md file là backend cho dự án gồm hướng dẫn chi tiết, công nghệ và thiết kế hệ thống".

Cách hiểu đã chọn: "backend" là **mọi thứ chạy phía máy chủ** của dự án Hanoi City OS. Vì đề BTL (Express, MongoDB, JWT, bcrypt) và City OS đầy đủ (NestJS, MySQL, Redis, lõi Python) khác nhau, file này mô tả **hai tầng** dùng chung một bộ hợp đồng (§0.2). Ba trụ cột yêu cầu nằm ở: **công nghệ** (§2), **thiết kế hệ thống** (§3 đến §6, §7), **hướng dẫn chi tiết** (§8).

### 0.2 Hai tầng: B (nộp BTL) và C (City OS đầy đủ)

| # | Nhãn | Tầng | Nội dung | Dùng khi |
|---|---|---|---|---|
| 1 | `[B]` | BTL | `services/btl-api`: Express 5.3 + TypeScript, Mongoose 9.11 + MongoDB 8.0, JWT + bcrypt + RBAC 4 vai; ứng dụng "Cổng phản ánh đô thị Hà Nội": 7 collection, 40 điểm cuối; deploy miễn phí (Atlas, Render, Netlify). Đáp ứng **từng chữ** của đề (`[21 §2]`) | làm và bảo vệ bài tập lớn |
| 2 | `[C]` | City OS | `svc-api` (NestJS 12.1), `svc-ingest` (Express 5.3), `svc-sim` (Python 3.14), `svc-cortex` (Python 3.14), MySQL 8.4, MongoDB 8.0 (replica set `rs0`), Redis 8.10 (Streams, Pub/Sub), Docker Compose, OTel/Prometheus/Grafana; mô phỏng đa tác tử, Cortex, lý thuyết trò chơi, gói ngành | dựng bản sao số đầy đủ |
| 3 | `[B+C]` | chung | quy tắc, hợp đồng, bảo mật, vận hành áp dụng cho cả hai tầng | luôn đọc |

```text
 TẦNG B (nộp BTL)                                   TẦNG C (City OS đầy đủ)
 apps/btl-web  (Vite SPA, ngoài phạm vi)            apps/web · apps/ops-console  (Next.js, ngoài phạm vi)
      │ HTTPS · JSON · JWT                                │ HTTPS REST /api/v1 · WebSocket /ws
      ▼                                                   ▼
 services/btl-api  (Express 5.3 + TS)               svc-api (NestJS 12.1) ──HTTP nội bộ──► svc-ingest (Express 5.3)
      │ Mongoose                                          │ Prisma      │ Redis Streams        │ Sequelize
      ▼                                                   ▼             ▼                      ▼
 MongoDB 8.0 · hcos_btl · 7 collection              MySQL 8.4 · MongoDB 8.0 (rs0) · Redis 8.10
                                                          ▲                │
                                                  svc-sim (Python 3.14) ◄──┴──► svc-cortex (Python 3.14)
```

Tầng B là sản phẩm **độc lập trong cùng kho** (`apps/btl-web`, `services/btl-api`, `infra/btl`, `compose.btl.yaml`) và **không** sửa lõi City OS (quyết định B1, §1.3). Đường nâng cấp B → C: §3.14.

### 0.3 Đọc theo mục tiêu

| # | Mục tiêu | Đọc (theo thứ tự) | Bỏ qua |
|---|---|---|---|
| 1 | làm và bảo vệ BTL trong 6 tuần | §1.2, §1.3, §2.1, §3.1, §3.2, §4.2, §5.2, §6.2, §7.1, §7.2, §8.2, §8.3, §9.1, §10.2 | mọi mục `[C]` |
| 2 | hiểu City OS ở mức hệ thống | §1.4, §2.2, §3.3 đến §3.10, §3.14 | mục `[B]` |
| 3 | giao AI coding agent dựng City OS | §2.2, §2.3, §3.4, §3.5, §4.3 đến §4.6, §5.3, §5.4, §6.3, §7.4, §7.5, §8.4, §8.5, Phụ lục C | mục `[B]` |
| 4 | nâng cấp từ B lên C | §3.14, §4.2 đối chiếu §4.3, §8.9 | – |
| 5 | chuẩn bị vấn đáp | §3.1, §3.2, §6.2, §9.1, §1.3 | – |

### 0.4 Quy ước

| # | Quy ước | Nội dung |
|---|---|---|
| 1 | từ khóa quy phạm | **PHẢI**, **KHÔNG ĐƯỢC**, **NÊN**, **CÓ THỂ** |
| 2 | nhãn kiểm chứng | **C** đã tính lại bằng script; **W** đã tra cứu online (nguồn ở tài liệu gốc); **T** kiến thức giáo trình chưa kiểm lại; **U** chưa kiểm chứng (VERIFY-BEFORE-USE: phải kiểm trước khi dùng). Mọi số do tài liệu đặt ra là điểm khởi đầu mang nhãn **U** |
| 3 | mã nguồn `[NN §k]` | NN là số hiệu tài liệu nguồn: 01 kiến trúc, 02 toán và vật lý, 03 đặc tả kỹ thuật, 07 yêu cầu và nghiệm thu, 09 kiểm thử, 20 gói ngành, 21 hồ sơ BTL, 22 bộ prompt, PLAN, AGENTS_RULES, CODING_STANDARDS; `k` là mục. Mọi `§k` trần trong khối trích đã được đổi thành `[NN §k]` với NN là nguồn của khối đó, nên không nhầm giữa các tài liệu |
| 4 | "hàng N" | hàng có cột `#` bằng N trong bảng của mục nêu trước đó |
| 5 | tham chiếu nội bộ | `(§N.k)` là mục của **file này** |
| 6 | họ ID | `REQ-*`, `MOD-*`, `API-*`, `EVT-*`, `DAT-*`, `KPI-*`, `INV-*`, `TST-*`, `BM-*`, `ADR-*`, `E-*`, `RUL-*`, `STD-*`, `P*-*-*`, `G0…G5`: định nghĩa ở tài liệu sở hữu (Phụ lục B) |
| 7 | tên biến | tầng C: `HCOS_*` (§7.4); tầng B: `BTL_*` và `VITE_BTL_*` (§7.1); hai nhóm tiền tố **không** trùng nhau |
| 8 | đơn vị | tên trường mang đơn vị (`depth_m`, `flow_pcu_h`); thời gian ISO-8601 UTC (`Z`) |

### 0.5 Tài liệu nguồn chưa viết

Một số khối trích còn nhắc tài liệu **chưa tồn tại**: [08] (DAT), [10] (EVT và module), [11] (PIPE, SCN), [12] (WF), [13] (MET, ALR, BM), [14] (ADR, ASM, EV, RISK), [15]…[19] (memory, code graph, context protocol, MCP, context integrity) và [20 §4–§11] (WTR, PWR-X, TEL, HLT, ECO, SUP, EMG, STR, ma trận liên ngành). Với backend, phần kỹ thuật tương ứng đã được [03] chốt ở mức cấu hình, schema, bus, bảo mật, quan sát; phần còn lại là **điểm mở (U)** nêu ở §10. Mã `[08]…[19]` trong văn bản trích hiểu là "tài liệu sẽ viết sau", không phải mục của file này.

### 0.6 Mục lục

- **0. Điều khiển tài liệu và cách đọc**
  - 0.1 Thông tin tài liệu
  - 0.2 Hai tầng: B (nộp BTL) và C (City OS đầy đủ)
  - 0.3 Đọc theo mục tiêu
  - 0.4 Quy ước
  - 0.5 Tài liệu nguồn chưa viết
  - 0.6 Mục lục
- **1. Yêu cầu và ràng buộc đối với backend**
  - 1.1 [B] Nghĩa vụ của backend theo từng điều khoản của đề
  - 1.2 [B] Điều khoản của đề bài (trích từ BTL.pptx)
  - 1.3 [B+C] Đối chiếu đề bài với City OS và các quyết định B1…B11
  - 1.4 [C] Mục đích, phạm vi và nguyên tắc kiến trúc của City OS
  - 1.5 [C] Yêu cầu của City OS nằm ở tài liệu [07]
- **2. Công nghệ**
  - 2.1 [B] Bảng công nghệ tầng B
  - 2.2 [C] Quy tắc pin và nền tảng
  - 2.3 [C] Gói JavaScript/TypeScript và Python của backend
  - 2.4 [C] Quyết định kiến trúc (ADR) và nơi áp dụng
- **3. Thiết kế hệ thống**
  - 3.1 [B] Sản phẩm Cổng phản ánh: vai trò, lát cắt dọc, màn hình, máy trạng thái
  - 3.2 [B] Kiến trúc lớp của btl-api
  - 3.3 [C] Bối cảnh hệ thống City OS
  - 3.4 [C] Dịch vụ, kho dữ liệu, giao tiếp và topology triển khai
  - 3.5 [C] Danh mục module (MOD) và quyền sở hữu
  - 3.6 [C] World State: chủ ghi duy nhất, staging, commit, snapshot, kho dữ liệu
  - 3.7 [C] Event bus: hai bus, phong bì, topology, ngữ nghĩa
  - 3.8 [C] Event bus: stream, phong bì, ngữ nghĩa phân phối, outbox, idempotency (tham số chi tiết)
  - 3.9 [C] Runtime AI: Cortex, vòng quyết định, LLM adapter, lý thuyết trò chơi
  - 3.10 [C] Khung gói ngành (Sector Pack Framework)
  - 3.11 [B+C] Chế độ lỗi, thời hạn, thử lại, ngắt mạch
  - 3.12 [C] Hiệu năng và ngân sách
  - 3.13 [B+C] Cờ tính năng, phiên bản hóa, tất định
  - 3.14 [B+C] Đường nâng cấp từ B lên C
- **4. Thiết kế dữ liệu**
  - 4.1 [B+C] Nguyên tắc dữ liệu
  - 4.2 [B] MongoDB và Mongoose: 7 collection, quan hệ, chỉ mục, toàn vẹn, dữ liệu mẫu
  - 4.3 [C] MySQL 8.4: lược đồ hcos_core và hcos_ingest
  - 4.4 [C] MongoDB 8.0 (hcos_ts): danh mục tập, trường đo, nạp lô idempotent
  - 4.5 [C] Redis 8.10: không gian khóa và ngân sách bộ nhớ
  - 4.6 [C] Lưu giữ dữ liệu
- **5. Thiết kế API**
  - 5.1 [B+C] Quy ước chung của hai tầng
  - 5.2 [B] API REST của btl-api: quy ước, danh sách, mã lỗi, 40 điểm cuối, đối tượng trả về
  - 5.3 [C] API của City OS: quy ước, danh mục API-*, WebSocket, ma trận quyền
  - 5.4 [C] Mô hình lỗi và danh mục mã E-*
  - 5.5 [C] Kênh thời gian thực (WebSocket) và HTTP nội bộ giữa các service
- **6. Bảo mật**
  - 6.1 [C] Mô hình đe dọa và quyền riêng tư của City OS
  - 6.2 [B] Xác thực và bảo mật của btl-api: mật khẩu, JWT, RBAC, đầu vào, OWASP, tiêu đề, CORS, bí mật
  - 6.3 [C] Tham số bảo mật của City OS: JWT, phiên, cookie, Argon2id, chống dò, tiêu đề, phân quyền, đầu vào, bí mật
  - 6.4 [C] Giới hạn tốc độ
- **7. Cấu hình, triển khai, vận hành**
  - 7.1 [B] Cấu hình, biến môi trường, Compose, README, kiểm bí mật, lệnh npm, CI
  - 7.2 [B] Triển khai lên Internet: Atlas, Render, Netlify
  - 7.3 [C] Bố cục repo City OS và lệnh chuẩn
  - 7.4 [C] Cấu hình và biến môi trường HCOS_* của City OS
  - 7.5 [C] Docker Compose của City OS: hồ sơ, mạng, cổng, volume, thứ tự khởi động, cứng hóa, tài nguyên
  - 7.6 [C] Quan sát: log, vết, metric, cảnh báo
  - 7.7 [B+C] Sao lưu, khôi phục
  - 7.8 [B+C] CI và chuỗi cung ứng
  - 7.9 [B+C] Vận hành hằng ngày
- **8. Hướng dẫn triển khai chi tiết**
  - 8.1 [B+C] Cách dùng và quy ước bước
  - 8.2 [B] Lộ trình dựng btl-api: bước B0…B12
  - 8.3 [B] Tổ chức nhóm, hợp đồng giữa lát cắt, kế hoạch sáu tuần, quy tắc Git, vùng ghi
  - 8.4 [C] Lộ trình dựng City OS: pha P0…P13 và cổng G0…G5
  - 8.5 [C] Chi tiết các bước C0…C4
  - 8.6 [B] Bẫy đã biết khi dựng tầng B (đọc trước khi viết mã)
  - 8.7 [B+C] Bẫy bổ sung khi dựng
  - 8.8 [C] Bẫy thường gặp khi hiện thực hóa City OS (agent PHẢI đọc)
  - 8.9 [B+C] Danh sách kiểm trước khi nộp hoặc bàn giao; thao tác nâng cấp
- **9. Kiểm thử và nghiệm thu**
  - 9.1 [B] Nghiệm thu và kiểm thử tầng B: ma trận AC, định nghĩa xong, danh mục BT01–BT65, bằng chứng
  - 9.2 [C] Chiến lược kiểm thử City OS và tháp kiểm thử
  - 9.3 [C] Kiểm chứng cấu hình bảo mật
  - 9.4 [C] Dung sai, benchmark, bằng chứng theo cổng
- **10. Rủi ro, điểm mở, giả định**
  - 10.1 [B+C] Phạm vi của file này và việc chưa làm
  - 10.2 [B] Rủi ro, điểm mở và giả định của tầng B
  - 10.3 [C] Điểm mở và quy tắc thay đổi của kiến trúc City OS
- **Phụ lục A. Thuật ngữ và viết tắt**
- **Phụ lục B. Họ ID, nguồn và truy vết**
  - B.1 [B+C] Họ ID và tài liệu sở hữu
  - B.2 [B+C] Các phần đã ghép từ tài liệu nguồn
- **Phụ lục C. Làm việc với AI coding agent**
  - C.1 [B+C] Thứ tự đọc cho một phiên dựng backend
  - C.2 [B+C] Mẫu giao việc (tầng B)
  - C.3 [B+C] Quy tắc cứng cho agent
  - C.4 [C] Cặp tác giả và người rà soát
  - C.5 [C] Prompt vai backend (R-BE)
  - C.6 [C] Mẫu bàn giao và báo cáo trung thực

## 1. Yêu cầu và ràng buộc đối với backend

Chương này trả lời: backend **phải** thỏa điều gì. Tầng B bị ràng buộc bởi chữ của đề BTL (đó là thang chấm); tầng C bị ràng buộc bởi yêu cầu của City OS (REQ-N: tất định, hiệu năng, bảo mật, khả dụng, riêng tư).

### 1.1 [B] Nghĩa vụ của backend theo từng điều khoản của đề

| # | Điều khoản của đề | Nghĩa vụ của backend | Nơi trong file | Bằng chứng khi bảo vệ |
|---|---|---|---|---|
| 1 | Frontend React: Vite, React Router, ≥ 6 màn hình, responsive | cung cấp đủ API cho ≥ 9 màn hình (M1…M10) | §3.1, §5.2 | 40 điểm cuối chạy được trên bản deploy |
| 2 | Quản lý state: Context cho đăng nhập; Redux Toolkit hoặc Zustand | phát access token và refresh token; trả `viewer` ở RP2 để giao diện giữ state | §6.2, §5.2 | phiên giữ qua tải lại trang |
| 3 | Backend Express: REST đúng method và mã trạng thái; middleware xử lý lỗi | Express 5.3; bảng mã trạng thái; middleware lỗi cuối chuỗi | §3.2, §5.2 | bộ test mã trạng thái (§9.1) |
| 4 | MongoDB: Mongoose, ≥ 3 collection, có quan hệ | 7 collection, quan hệ `ObjectId`, `populate` | §4.2 | sơ đồ quan hệ và truy vấn `populate` |
| 5 | Git và README: commit đều; README hướng dẫn chạy; không lộ `.env` | `.gitignore` trước commit đầu; README đủ 12 mục; quét bí mật | §7.1, §8.9 | lịch sử Git khớp phân công |
| 6 | Nâng cao: JWT, bcrypt, phân quyền; deploy lên Internet | HS256 15 phút + refresh xoay vòng; bcryptjs; RBAC 4 vai; Atlas + Render + Netlify | §6.2, §7.2 | bản deploy chạy kiểm khói BT61 |

### 1.2 [B] Điều khoản của đề bài (trích từ BTL.pptx) (nguồn [21 §2])

Bảng trong mục này là **bản trích trung thành** của sáu slide; chỗ nào tài liệu suy ra thêm thì ghi nhãn **U**.

#### 1.2.1 Yêu cầu kỹ thuật (slide 1) · [21 §2.1]

Nhóm 3–4 sinh viên xây dựng một ứng dụng web fullstack. Mục 1–5 bắt buộc; mục 6 là phần nâng cao cho nhóm muốn điểm cao.

| # | Mục của đề | Nội dung đề bài | Bắt buộc | Nhóm phải chứng minh bằng |
|---|---|---|---|---|
| 1 | Frontend React | Vite, React Router, tối thiểu 6 màn hình, giao diện responsive | có | mã dùng Vite; ≥ 6 màn hình chạy được; ảnh chụp 3 độ rộng ([21 §12.4]) |
| 2 | Quản lý state | Context cho đăng nhập; Redux Toolkit hoặc Zustand | có | `AuthContext` và store Redux Toolkit ([21 §8.3]) |
| 3 | Backend Express | REST API đúng method và mã trạng thái; middleware xử lý lỗi | có | bảng API ([21 §6.4]) và test mã trạng thái ([21 §12.3]) |
| 4 | MongoDB | Mongoose, tối thiểu 3 collection, có quan hệ giữa các collection | có | 7 collection và `populate` ([21 §5]) |
| 5 | Git và README | commit đều; README hướng dẫn chạy; không lộ `.env` | có | lịch sử Git, README ([21 §9.4]), quét bí mật ([21 §9.5]) |
| 6 | Nâng cao | JWT, bcrypt, phân quyền; deploy lên Internet | không (cộng điểm) | [21 §7] và [21 §10] |

#### 1.2.2 Chia nhóm và phân công (slide 2–3) · [21 §2.2]

| # | Quy định | Hệ quả cho tài liệu này |
|---|---|---|
| 1 | mỗi nhóm 3–4 sinh viên; sinh viên tự đăng ký; chưa có nhóm sau hạn thì giảng viên ghép ngẫu nhiên; có trưởng nhóm | [21 §11.1] chia theo 4 lát cắt, [21 §11.2] cho nhóm 3 người |
| 2 | phân công **theo chức năng**: mỗi người làm trọn một chức năng từ giao diện qua API tới CSDL | lát cắt dọc, không chia theo tầng ([21 §4.2]) |
| 3 | **không** chia kiểu "người làm frontend, người làm backend, người viết báo cáo" | mỗi người viết chương báo cáo của lát cắt mình ([21 §13.1]) |
| 4 | mỗi người tối thiểu một chức năng có đủ thêm, sửa, xóa | cột "CRUD chứng minh" ([21 §11.1]) |
| 5 | phân công ghi rõ trong README, khớp với lịch sử commit | [21 §9.4] mục 8; [21 §11.5] quy tắc 2, 7 |
| 6 | khi bảo vệ mỗi thành viên giải thích được code của mình ở cả frontend và backend | [21 §11.5], [21 §13.4] |
| 7 | nhóm 3 người: chia phần của TV4 cho TV2 và TV3; tuần đầu cả nhóm thống nhất danh sách API và mô hình dữ liệu | [21 §11.2]; [21 §5] và [21 §6] là bản dự thảo để thống nhất |

Đề bài kèm ví dụ nhóm 4 người đề tài "Đặt sân thể thao" (TV1 người dùng và đăng nhập kèm JWT, deploy; TV2 quản lý sân; TV3 đặt sân theo khung giờ; TV4 tìm kiếm, lịch sử, thống kê). [21 §11.1] dùng đúng khuôn này.

#### 1.2.3 Bảo vệ và nộp bài (slide 6) · [21 §2.3]

| # | Quy định | Ghi chú |
|---|---|---|
| 1 | lịch bảo vệ do giảng viên thông báo sau | ngày chưa biết (**U**; [21 §2.5] hàng 5) |
| 2 | mỗi nhóm demo rồi trả lời câu hỏi; demo trên máy hoặc trên bản đã deploy nếu nhóm làm phần nâng cao | [21 §10.4] (khởi động lạnh) |
| 3 | mỗi thành viên tự trình bày chức năng mình làm | [21 §13.3] |
| 4 | nộp trước buổi bảo vệ: báo cáo, link repo, slide; link deploy nếu có | [21 §13.1], [21 §13.2] |

#### 1.2.4 Tiêu chí đánh giá (slide 6) · [21 §2.4]

Điểm các thành viên trong cùng một nhóm **có thể khác nhau**.

| # | Tiêu chí của đề | Bằng chứng trong hồ sơ này |
|---|---|---|
| 1 | mức độ hoàn thành chức năng theo đề tài | [21 §4.2], [21 §12.2] |
| 2 | chất lượng kỹ thuật: quản lý state, thiết kế API, mô hình dữ liệu | [21 §8.3], [21 §6], [21 §5] |
| 3 | giao diện, trải nghiệm người dùng, responsive | [21 §8.4], [21 §12.4] |
| 4 | báo cáo, README, lịch sử Git | [21 §13.1], [21 §9.4], [21 §11.5] |
| 5 | phần nâng cao (JWT, deploy): cộng thêm điểm | [21 §7], [21 §10] |
| 6 | điểm cá nhân theo đóng góp và khả năng trả lời câu hỏi | [21 §11.5], [21 §13.4] |

#### 1.2.5 Điều chưa rõ (cần hỏi giảng viên) · [21 §2.5]

| # | Câu hỏi | Vì sao quan trọng | Việc làm | Nhãn |
|---|---|---|---|---|
| 1 | đề tài ngoài danh sách 16 đề tài gợi ý có được chấp nhận không | "Cổng phản ánh đô thị" **không** nằm trong danh sách; nếu bị từ chối thì mất cả đề tài | gửi email xin chấp thuận kèm mô tả một đoạn trước khi làm; phương án dự phòng: đổi lớp vỏ miền sang đề tài số 14 "Diễn đàn hỏi đáp sinh viên" trên **cùng** mô hình dữ liệu (phản ánh → câu hỏi, khu vực → môn học, danh mục → thẻ, xử lý → trả lời được chọn) | **U** |
| 2 | quy định về dùng AI hỗ trợ viết code | điểm cá nhân tính theo khả năng trả lời câu hỏi | hỏi bằng văn bản; trong khi chờ, áp dụng [21 §11.5] (chủ lát cắt phải giải thích được mọi dòng) | **U** |
| 3 | cách tính "tối thiểu 6 màn hình" (trang hay route) | tránh bị trừ điểm | làm ≥ 9 màn hình riêng biệt ([21 §4.3]) | **U** |
| 4 | hình thức nộp (hệ thống học tập hay email), định dạng báo cáo | tránh nộp sai | hỏi; dùng PDF và liên kết repo công khai hoặc cấp quyền đọc | **U** |
| 5 | ngày nộp và ngày bảo vệ | quyết định lịch 6 tuần ở [21 §11.4] | lùi lịch từ ngày bảo vệ | **U** |
| 6 | có yêu cầu nền tảng deploy cụ thể không | [21 §10] giả định nền tảng miễn phí | hỏi; nếu có, thay cột "Lựa chọn chính" ở [21 §10.2] | **U** |


### 1.3 [B+C] Đối chiếu đề bài với City OS và các quyết định B1…B11 (nguồn [21 §3])

#### 1.3.1 Đối chiếu đề bài với thiết kế City OS · [21 §3.1]

| # | Điều khoản của đề | Thiết kế City OS hiện tại | Lệch | Giải pháp cho hồ sơ BTL (ngoại lệ có phạm vi) |
|---|---|---|---|---|
| 1 | Frontend: Vite, React Router, ≥ 6 màn hình, responsive | `web` và `ops-console` dùng Next.js 16.4.x làm host; React Router 8.4 chạy client-only trong OS shell ([01 §9]) | **có** | ứng dụng mới `apps/btl-web` là SPA Vite, không Next.js; React Router 8.4 làm bộ định tuyến chính |
| 2 | Context cho đăng nhập; Redux Toolkit hoặc Zustand | Redux Toolkit 2.13 giữ cả phiên (slice `session`) | nhẹ | `AuthContext` giữ phiên; Redux Toolkit giữ dữ liệu máy chủ và trạng thái giao diện ([21 §8.3]) |
| 3 | Backend Express | `svc-api` là NestJS 12 (nền Express); `svc-ingest` là Express 5.3 nội bộ | **có** | `services/btl-api` là Express 5.3 thuần, không NestJS |
| 4 | Mongoose ≥ 3 collection có quan hệ | Mongoose 9.11 đã dùng (STD-66) nhưng các tập chính là chuỗi thời gian | một phần | 7 collection quan hệ bằng `ObjectId` ([21 §5]) |
| 5 | Git, README, không lộ `.env` | STD-97…99; `secret-scan` ([CODING_STANDARDS §12.5]); `.env` không commit ([01 §9]) | không | thêm mẫu README ([21 §9.4]) và danh sách kiểm ([21 §9.5]) |
| 6 | JWT, bcrypt, phân quyền, deploy | JWT (jose), **Argon2id**, RBAC `ROLE-*`; chưa có deploy lên Internet | **có** (bcrypt, deploy) | bcrypt cho hồ sơ BTL, ghi nhãn thuật toán trong bản ghi để nâng lên Argon2id ([21 §7.1]); deploy miễn phí ([21 §10]) |
| 7 | nhóm 3–4 người, phân công theo chức năng dọc | PLAN chia việc theo AREA (UI, API, DB…) cho AI agent | **có** | vùng ghi theo thư mục lát cắt ([21 §11.6]; bản vá ở Phụ lục B hàng 1, 5) |
| 8 | mỗi người giải thích được code cả FE và BE | AI viết, R-REV rà ([AGENTS_RULES]) | tinh thần | quy tắc "chủ lát cắt" và ghi chú vấn đáp trong mỗi PR ([21 §11.5]) |

#### 1.3.2 Quyết định B1…B11 · [21 §3.2]

Mỗi quyết định sẽ được [14] nhận làm ADR khi viết tài liệu đó; ở đây dùng nhãn tạm `B#`.

| # | Quyết định | Phương án đã loại | Lý do | Đảo ngược |
|---|---|---|---|---|
| B1 | hồ sơ BTL là **sản phẩm độc lập** trong cùng repo (`btl-web`, `btl-api`, `compose.btl.yaml`), không sửa lõi City OS | (a) xây BTL trong `svc-api` và `web`: sai chữ "Express" và "Vite", khó giải thích; (b) đổi cả City OS sang Express và Vite: viết lại [01], [03], [CODING_STANDARDS] | giữ tài liệu đã duyệt nguyên vẹn; sinh viên giải thích được một hệ thống nhỏ | dễ: xóa ba thư mục, lõi không đổi |
| B2 | đề tài là **Cổng phản ánh đô thị Hà Nội** | chọn thẳng một đề tài trong danh sách (không gắn City OS) | tái dùng miền "citizen report" của City OS (P9, `citizen_reports`); có đủ vai trò, quan hệ, thống kê | trung bình: đổi sang đề tài 14 ([21 §2.5] hàng 1) |
| B3 | frontend: Vite 8.x, React 19.3.x, React Router 8.4, Redux Toolkit 2.13, Tailwind 4.3, TypeScript 6.0.x; mọi pin còn lại theo [03 §1.3] | Next.js (sai đề); Bootstrap (đã dành cho `ops-console`; một hệ CSS mỗi app, ADR-012) | tái dùng pin đã kiểm; Vite 8 là dòng hiện hành (**W**, [21 §15] hàng 2) | dễ |
| B4 | state: `AuthContext` cho phiên; Redux Toolkit (RTK Query) cho dữ liệu máy chủ; slice cho bộ lọc, nháp biểu mẫu, giao diện | Zustand (đề cho phép nhưng City OS đã chọn Redux Toolkit); giữ phiên trong Redux | đúng chữ đề; mỗi dữ liệu có đúng một nơi giữ | dễ |
| B5 | backend: Express 5.3.x + TypeScript; mỗi lát cắt có `routes` → `controller` → `service` → `model` | NestJS; Express 4 | Express 5 tự chuyển lỗi bất đồng bộ tới middleware lỗi (**T**), giảm mã bao bọc | dễ |
| B6 | CSDL: MongoDB 8.0 + Mongoose 9.11.x, 7 collection, tham chiếu `ObjectId`, `strict` bật, `sanitizeFilter` bật | Prisma + MySQL (sai đề); nhúng toàn bộ | đề yêu cầu Mongoose và quan hệ; tránh NoSQL injection ([21 §7.3]) | khó sau khi có dữ liệu |
| B7 | mật khẩu: bcrypt qua gói thuần JS (`bcryptjs` 3.x, **U**); cost 10 ở `dev`, 12 ở `prod` nếu đo ≤ 600 ms; bản ghi có `passwordAlg` | Argon2id (đề nêu bcrypt); gói bcrypt gốc (cần biên dịch hoặc tệp dựng sẵn, dễ hỏng trên nền tảng miễn phí) | đúng chữ đề; có đường nâng cấp sang Argon2id khi vào City OS | dễ |
| B8 | phiên: access JWT HS256 15 phút + refresh token ngẫu nhiên 7 ngày, băm SHA-256, xoay vòng, phát hiện dùng lại ⇒ thu hồi cả họ | chỉ một JWT dài hạn; session phía máy chủ | đủ "JWT" mà vẫn thu hồi được; giải thích được trong vấn đáp | dễ |
| B9 | deploy: giao diện tĩnh (Netlify, Vercel hoặc Cloudflare Pages) + API Express trên Render miễn phí + MongoDB Atlas M0; dự phòng: Compose trên máy demo | một nền tảng trọn gói; VPS tự quản | miễn phí, không cần thẻ ([21 §10.2]); có đường lui khi nền tảng ngủ | dễ |
| B10 | phân công: 4 lát cắt dọc S1…S4; nhóm 3 người gộp S4 vào S2 và S3 | chia theo tầng FE/BE | đúng slide 2–3 | không đổi |
| B11 | dùng AI được phép **nếu** giảng viên không cấm ([21 §2.5] hàng 2) và chủ lát cắt giải thích được mọi dòng; mỗi PR có "ghi chú vấn đáp" | cấm hẳn AI; để AI viết mà không rà | điểm cá nhân tính theo khả năng trả lời | dễ |


### 1.4 [C] Mục đích, phạm vi và nguyên tắc kiến trúc của City OS (nguồn [01 §1])

#### 1.4.1 Mục đích · [01 §1.1]

Tài liệu này là **bản vẽ kiến trúc quy phạm** của Hanoi City OS: một *digital twin / decision-support* đô thị đa tác tử, cho phép người dùng (a) dựng kịch bản (mưa lớn, đóng đường, gián đoạn metro…), (b) chạy mô phỏng tất định có kiểm chứng, (c) đọc KPI có khoảng bất định, (d) thử can thiệp (intervention) rồi mô phỏng lại, (e) để tầng AI (Cortex) đề xuất can thiệp trong một tập hành động an toàn. Mục tiêu **MVP** (gate **G1**) chỉ cần chứng minh vòng lặp **RE:ACT**: `Scenario → Simulation → Metrics → Intervention → Simulation` chạy đầu–cuối, tái lập được (REQ-F-21), không phải “thành phố hoàn hảo”.

#### 1.4.2 Non-goals · [01 §1.2]

Danh sách “không xây” NB-01…NB-15 trong [07] là ràng buộc cứng. Tóm tắt các điểm dễ bị AI vượt phạm vi: **không** điều khiển tài sản thật (NB-02), **không** dữ liệu cá nhân thật (NB-03), **không** tuyên bố “100 % chính xác” (NB-04), **không** mô phỏng vi mô toàn thành phố (NB-05), **không** để LLM trong vòng điều khiển (NB-06), **không** Tier 3 (NB-01). “Xong” nghĩa là các TST gắn với REQ đã **pass** — không phải “UI đã hiển thị”.

#### 1.4.3 Nguyên tắc kiến trúc (AP) · [01 §1.3]

| ID | Nguyên tắc | Ràng buộc kiểm chứng được | Gốc |
|---|---|---|---|
| AP-01 | World State là nguồn sự thật duy nhất; **single writer per field** | Mỗi DAT có đúng 1 module sở hữu ([08]); lint `owner-check`; TST-INV-14 | ADR-015; v2 [01 §2.2]b |
| AP-02 | **Mediated coupling**: module không gọi trực tiếp module khác; chỉ qua World State hoặc Event Bus | Lint import-graph cấm `sim/<A>` import `sim/<B>`; TST-CON-03 | ADR-015; 6d18f793 |
| AP-03 | **Contract-first**: mọi biên (HTTP, event, module I/O) có schema máy-đọc trong `packages/contracts` trước khi viết code | TST-CON-01/02/03; PR không có thay đổi contract bị chặn | ADR-027 |
| AP-04 | **Tier gate**: không xây Tier N+1 khi gate Tier N chưa pass | PLAN gate G0–G4; R-INT từ chối merge task vượt tier | ADR-001, ADR-034 |
| AP-05 | **Tất định mặc định**: seed + version triple (code_sha, dataset ids+hash, seed) | TST-DET-01…05; INV-13 | ADR-019 |
| AP-06 | **Verify-before-commit**: mỗi bước đồng bộ qua cổng VAL; vi phạm ⇒ rollback | INV-01…05; TST-INV-08 | ADR-016 |
| AP-07 | **Đơn vị, thời gian, CRS tường minh** ở mọi biên: SI nội bộ, UTC, EPSG:4326 trao đổi/EPSG:32648 tính toán | TST-CON-05; E-DAT-001/002/003 | v2 [01 §1]; ADR-016 |
| AP-08 | **Provenance mọi nơi**: nguồn, giấy phép, hash, độ bất định σ | DAT-DST-01; E-DAT-005; TST-INT-05 | v3 [01 §2.1]; ADR-030 |
| AP-09 | **Uncertainty-first**: báo cáo phân phối/khoảng tin cậy; cấm “100 %” | REQ-N-23; TST-E2E-03 | ADR-020; v3 [01 §1.1] |
| AP-10 | **AI có giới hạn**: LLM ngoài control loop; Cortex chỉ trong *safe action set*; shield + fallback tất định | REQ-N-21; TST-AI-01/02 | ADR-021…023 |
| AP-11 | **Một ORM / một DB cho mỗi chủ sở hữu**; service không chạm DB của service khác | ADR-005; TST-INT-01/02 | ADR-005 |
| AP-12 | **Phạm vi trung thực**: “xong” = TST pass; tính năng ngoài REQ không được thêm | [07]; checklist R-REV | ADR-001; v3 [01 §1.2] |
| AP-13 | **Quan sát được mặc định**: metrics + logs có cấu trúc + traces, `trace_id` xuyên mọi biên | REQ-N-09; [13] | ADR-032 |
| AP-14 | **Môi trường tái lập**: lockfile, pin phiên bản chính xác, không dùng tag `latest` | REQ-N-10; ADR-006/007; TST-DOC-01 | EV-007 |

#### 1.4.4 Quy ước chung · [01 §1.4]

| Hạng mục | Quy ước |
|---|---|
| Đơn vị nội bộ | SI: m, s, kg, m³, m/s, m³/s; mật độ xe PCU/km; lưu lượng PCU/h; UI hiển thị km/h, veh/h |
| Thời gian | UTC nội bộ, ISO-8601 có `Z`; hiển thị `Asia/Ho_Chi_Minh` (UTC+07:00); độ dài tính bằng giây |
| Tọa độ | Trao đổi: EPSG:4326, GeoJSON thứ tự `[lon, lat]`; tính toán: EPSG:32648 (UTM 48N) |
| Định danh | ULID cho event/run; UUID v7 cho bản ghi quan hệ **(U: thư viện sinh UUID v7 chọn ở P1)**; hash = SHA-256 hex |
| Phiên bản hợp đồng | `CV-1` cho bản phát hành đầu; thay đổi không tương thích ⇒ `CV-2` + migration ([10]) |
| Đánh số mục | `## N.`, `### N.M`; trích dẫn dạng `[01 §4.2]`, `[PLAN §3]` |


### 1.5 [C] Yêu cầu của City OS nằm ở tài liệu [07]

Yêu cầu chức năng REQ-F-01…59 ở [07 §3]; yêu cầu phi chức năng REQ-N-01…24 (tất định, hiệu năng, bảo mật, khả dụng, riêng tư, quan sát) ở [07 §4]; pha và cổng nghiệm thu ở [07 §2] và [07 §8]; bảng truy vết REQ-F → module → giao diện → dữ liệu → test ở [01 §13.1]. File này **không chép lại** các bảng đó: phần thiết kế và hướng dẫn bên dưới trỏ tới yêu cầu bằng mã REQ và nhắc điều kiện nghiệm thu ở chương 9.

## 2. Công nghệ

Chương này liệt kê **công nghệ và phiên bản** cho từng tầng. Quy tắc chung: cài **bản chính xác** của dòng đã pin, ghi vào khai báo gói và tệp khóa, không dùng `^`, `~`, `*`, khoảng phiên bản hay `latest`.

### 2.1 [B] Bảng công nghệ tầng B

Cột "Nhãn": **W** dòng phiên bản đã tra cứu online (nguồn ở [03 §1] và [21 §15]); **U** chốt khi cài lần đầu và ghi vào README.

| # | Thành phần | Pin (dòng) | Nhãn | Vai trò | Lý do chọn · phương án đã loại | Nguồn |
|---|---|---|---|---|---|---|
| 1 | Node.js | `24.x` LTS | **W** | runtime của API và công cụ | cùng nền City OS; hỗ trợ tới 2028-04-30 | [03 §1.2] hàng 1 |
| 2 | npm (workspaces) | đi kèm Node 24 | **U** | trình quản lý gói **duy nhất** | cấm trộn yarn hoặc pnpm | [21 §9.1] |
| 3 | TypeScript | `6.0.x` (6.0.3 đã thấy) | **W** | ngôn ngữ API; ESM, `module` và `moduleResolution` = `NodeNext` | `latest` của npm là 7.x không có API lập trình nên **không** dùng | [03 §1.2] hàng 3; [21 §9.1] |
| 4 | Express | `5.3.x` | **W** | khung web REST (đề: "Backend Express") | Express 5 tự chuyển lỗi bất đồng bộ tới middleware lỗi (**T**); loại NestJS vì sai chữ đề và khó giải thích (B5) | [03 §1.3] hàng 9; [21 §3.2] B5 |
| 5 | MongoDB | `8.0.x`, đơn nút | **W** | CSDL; Atlas M0 chạy 8.0 | đề yêu cầu MongoDB; loại Prisma + MySQL (B6) | [03 §1.2] hàng 9; [21 §10.2] |
| 6 | Mongoose | `9.11.x` | **W** | ODM; `strict` và `sanitizeFilter` bật | đề yêu cầu Mongoose, ≥ 3 collection có quan hệ | [03 §1.3] hàng 12; [21 §3.2] B6 |
| 7 | bcryptjs | `3.x` | **U** | băm mật khẩu bcrypt (JavaScript thuần) | đề nêu bcrypt; gói bcrypt gốc cần biên dịch nên dễ hỏng trên nền tảng miễn phí (B7) | [21 §3.2] B7; [21 §7.1] |
| 8 | jose | `6.2.x` | **W** | ký và kiểm access JWT HS256 | cùng gói City OS dùng cho ES256 | [03 §1.3] hàng 15; [21 §7.1] hàng 8 |
| 9 | helmet | dòng mặc định | **T** | tiêu đề bảo mật HTTP của API | [21 §7.5] | [21 §7.5] |
| 10 | bộ giới hạn tốc độ trong tiến trình | thư viện chốt ở bước B10 | **U** | 6 nhóm giới hạn (toàn cục, đăng nhập, đăng ký, làm mới, bình luận, tạo phản ánh) | Render miễn phí chỉ chạy một bản sao nên bộ nhớ trong đủ dùng; nhiều bản sao cần kho chung (Redis) | [21 §7.5] |
| 11 | thư viện log JSON | `pino` (đề xuất, cùng [03 §1.3] hàng 19) | **U** | log có cấu trúc, che trường nhạy cảm | một thư viện log cho mọi service Node | [03 §1.3] hàng 19 |
| 12 | `tsx` | chốt khi cài | **U** | chạy TypeScript khi phát triển; bản chạy thật là JavaScript biên dịch ở `dist/` | [21 §9.1] | [21 §9.1] |
| 13 | ESLint | chốt khi cài | **U** | lint; quy tắc kiểm đuôi `.js` của `import` tương đối | tránh lỗi ESM (§8.6) | [21 §9.6]; [21 §9.8] |
| 14 | runner test API | ứng viên Vitest | **U** | test API chạy với **MongoDB thật** (`BTL_TEST_MONGO_URI`, tên CSDL kết thúc `_test`) | cùng runner dòng NestJS 12 của City OS | [03 §1.3] hàng 21; [21 §12.3] |
| 15 | Playwright | chốt khi cài | **U** | E2E trên bản dựng cục bộ | [21 §9.6] hàng 5 | [21 §9.6] |
| 16 | công cụ quét bí mật | `gitleaks` (ứng viên) | **U** | chặn bí mật trong diff và lịch sử (CI) | [21 §9.5] | [21 §9.5] |
| 17 | Docker và Docker Compose | phiên bản ghi khi đo (`docker --version`, `docker compose version`) | **U** | `compose.btl.yaml`: `btl-mongo`, `btl-api`, `btl-web`, `btl-seed`; không khai khóa `version:` | [03 §1.2] hàng 6, 7 | [21 §9.3] |
| 18 | nginx không đặc quyền | thẻ và digest chốt khi dựng | **U** | phục vụ giao diện tĩnh trong Compose | [21 §9.3] | [21 §9.3] |
| 19 | giao diện (tiêu dùng API) | Vite `8.x`, React `19.3.x`, React Router `8.4`, Redux Toolkit `2.13`, Tailwind `4.3`, TypeScript `6.0.x` | **W** | chỉ để biết hợp đồng với backend; mã giao diện ngoài phạm vi | cấm `react-router-dom` (đã loại ở bản 8) | [21 §3.2] B3, B4; [03 §1.3] |
| 20 | nền tảng deploy | Netlify (giao diện), Render (API), MongoDB Atlas M0 | **W** | chi phí 0 đồng, không cần thẻ | [21 §10.2] | [21 §10.2] |

### 2.2 [C] Quy tắc pin và nền tảng (nguồn [03 §1])

#### 2.2.1 Quy tắc pin · [03 §1.1]

| # | Quy tắc | Kiểm chứng |
|---|---|---|
| 1 | Cột **Pin** là **dòng đích**. Ở lần cài đầu agent chọn bản vá **mới nhất của dòng** đang có trên registry chính thức (kiểm tên và ngày phát hành, RUL-30), ghi **bản chính xác** vào khai báo và tệp khóa, và ghi kết quả lệnh `--version` thực tế vào [14] dưới dạng EV mới. Khai báo gói **không bao giờ** dùng `^`, `~`, `*`, khoảng phiên bản hay `latest` (STD-86). | `pin-check`; TST-DOC-04 |
| 2 | Cột **Đã thấy** là phiên bản agent kiểm chứng online ngày 2026-10-17 (EV): chỉ để chứng minh dòng đó **tồn tại** và đang được hỗ trợ; không phải lệnh phải cài đúng bản đó. | rà soát R-REV |
| 3 | Thẻ `latest` trên npm **không** đồng nghĩa bản ổn định: `prisma` có `latest` là 8.0.0-rc.23 và `typescript` có `latest` là 7.x không có API lập trình (EV-007, EV-008, EV-010). Cài luôn bằng phiên bản tường minh. | `pin-check` |
| 4 | Bản tiền phát hành (rc, beta, alpha) **cấm**; danh sách cho phép `allow_prerelease` của `pin-check` hiện **rỗng**. Ví dụ bị cấm: Sequelize 7 alpha, `@sequelize/core` alpha, Prisma 8 RC, Bootstrap 6 alpha. | `pin-check` |
| 5 | Image dùng cả thẻ **và** digest dạng `@sha256:…`; digest ghi ở P0-DEV-01 và chỉ đổi qua PR riêng. Thẻ trôi (`latest`, `lts`, `stable`) cấm. Tên phân phối Linux của image nền không hứa trong tài liệu này: chọn bản `slim` (glibc) của dòng Debian ổn định hiện hành, **không** dùng musl (Alpine) vì gói gốc native (Argon2, NumPy wheel) hỗ trợ glibc tốt hơn (**T**). | `pin-check`; `style-gate` (`infra-lint`) |
| 6 | Nâng bất kỳ pin nào là **PR riêng**, kèm kết quả `unit` và `integration`, cập nhật bảng này (RUL-12, RUL-18) và một EV mới; hàng nâng cấp được liệt kê ở [03 §1.7]. | rà soát R-REV |
| 7 | Một số phiên bản chưa có bằng chứng (nhãn **U**) **không được bịa**: agent để trống ô "Đã thấy", đo bằng lệnh thật ở task nêu trong cột Ghi chú, rồi ghi EV. | RUL-13; STOP-02 |

#### 2.2.2 Nền tảng và dịch vụ dữ liệu · [03 §1.2]

| # | Thành phần | Pin (dòng) | Đã thấy (nguồn) | Nhãn | Khóa và nơi đo | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | Node.js | `24.x` (LTS) | 24.22.0 (EV-001) | **W** dòng; bản vá **U** | `engines.node` mọi `package.json`; `.tool-versions`; image `node` thẻ+digest | 24 đã sang pha Maintenance từ 2026-10-20, EOL 2028-04-30; thỏa mọi mức tối thiểu đã biết: NestJS 12 (≥ 20.19 hoặc ≥ 22.12), Prisma 7 (≥ 20.19), React Router 8 (≥ 22.22.0) |
| 2 | npm | đi kèm Node 24.x | – | **U** | `engines.npm`; đo ở P0-DEV-01 | trình quản lý gói JavaScript **duy nhất** (npm workspaces); cấm trộn yarn hay pnpm |
| 3 | TypeScript | `6.0.3` (nhánh 6.0.x) | 6.0.3 là bản 6.x cuối (EV-007, EV-010) | **W** | devDependency gốc | công cụ (typescript-eslint, runner test, IDE) ở TS 6.0; kiểm kiểu TS 7 chỉ là job tùy chọn **không chặn** (gói và lệnh chốt ở P0-DEV-03, **U**) |
| 4 | Python | `3.14.x` | 3.14.8 (EV-005) | **W** dòng; bản vá **U** | `.python-version`; ràng buộc dòng 3.14 trong `pyproject.toml`; image `python` thẻ+digest | 3.14: sửa lỗi tới 2027-10-01, EOL 2030-10-31; **không** dùng 3.15 (ra 2026-10-09) ở MVP; hỗ trợ wheel 3.14 của thư viện số là **U** (ASM-14, P1-SIM-01) |
| 5 | uv | **U** | – | **U** | `.tool-versions`; đo ở P0-DEV-01 | trình quản lý Python **duy nhất**; `uv.lock` commit và cài ở chế độ khóa |
| 6 | Docker Engine | **U** | – | **U** | `docker --version` ghi EV ở P0-DEV-01 | chạy bằng user không-root của máy chủ khi khả thi ([03 §4]) |
| 7 | Docker Compose | **U** | – | **U** | `docker compose version` ghi EV ở P0-DEV-01 | dùng đặc tả Compose hiện hành; **không** khai khóa `version:` ở đầu tệp (**T**) |
| 8 | MySQL | `8.4.x` (LTS) | 8.4.11, 2026-06-30 (EV-002) | **W** | image `mysql` thẻ+digest | hỗ trợ tới 2029-04-30, EOL 2032-04-30; 9.7 LTS là ứng viên kiểm tương thích (P1-DB-03), **không** chặn nền |
| 9 | MongoDB | `8.0.x` | 8.0.34, 2026-10-13 (EV-003) | **W** | image `mongo` thẻ+digest | EOL 2029-10-31; 9.0 (2026-09-30) **không** là nền vì đổi cách lưu bucket time-series chưa kiểm |
| 10 | Redis | `8.10.x` | 8.10.2, 2026-09-17 (EV-004) | **W** phiên bản; giấy phép **U** (ASM-15) | image `redis` thẻ+digest | các dòng 8.4 đến 8.10 đều chưa EOL; lấy dòng mới nhất làm nền; nếu giấy phép chặn thì thử Valkey bằng bộ test bus (P0-ARC-02) |
| 11 | OpenTelemetry Collector | **U** | – | **U** | P1-OBS-01; profile `observability` | bản phân phối (core hay contrib) chốt ở P1-OBS-01 |
| 12 | Prometheus | **U** | – | **U** | P1-OBS-01; profile `observability` | |
| 13 | Grafana | **U** | – | **U** | P1-OBS-01; profile `observability` | |
| 14 | Công cụ sao lưu | MySQL client `8.4.x`; MongoDB Database Tools `100.x`; `redis-cli` và `redis-check-rdb` cùng dòng `8.10.x` với Redis; `zstd` `1.5.x` | – | **U** | `infra/backup/Dockerfile`; P9-DEV-01; profile `backup` | dùng chung cho service `backup` và job `restore` ([03 §10.2.2]); phiên bản chốt và ghi EV ở P9-DEV-01; VERIFY-BEFORE-USE |


### 2.3 [C] Gói JavaScript/TypeScript và Python của backend (nguồn [03 §1])

*Các gói giao diện (next, react, tailwindcss, react-router, bootstrap) có ở [03 §1.3] hàng 1–7; backend chỉ cần biết chúng tiêu dùng API.*

#### 2.3.1 Gói JavaScript và TypeScript · [03 §1.3]

| # | Gói | Pin | Nơi dùng | Đã thấy · nhãn | Ràng buộc bắt buộc |
|---|---|---|---|---|---|
| 1 | `next` | `16.4.x`, tối thiểu 16.4.2 | `apps/web`, `apps/ops-console` | 16.4.2 · **W** (EV-007, EV-012) | **tắt** Server Actions, `rewrites` và tối ưu ảnh; không host Windows; middleware không là cổng quyền duy nhất; `npm audit` mỗi release; bản vá của các GHSA ngày 2026-08-25 chưa đọc nên số bản vá tối thiểu là **U** (chốt ở P1-SEC-02) |
| 2 | `react`, `react-dom` | `19.3.x` | cả hai app | 19.3.1 · **W** (EV-007) | hai gói cùng một bản chính xác |
| 3 | `tailwindcss` | `4.3.x` | `apps/web` | 4.3.3 · **W** (EV-007) | gói cầu nối PostCSS đi cùng dòng, tên chốt ở P1-UI-01 (**U**) |
| 4 | `@reduxjs/toolkit` | `2.13.x` | cả hai app | 2.13.0 · **W** (EV-007) | `react-redux` lấy bản thỏa yêu cầu ngang hàng (peer) của RTK, **U** |
| 5 | `react-router` | `8.4.x` | `apps/web` | 8.4.0 · **W** (EV-007, EV-011) | chỉ ESM; nhập từ `react-router` và `react-router/dom`; **cấm** `react-router-dom` (đã bị loại ở bản 8); cần React ≥ 19.2.7 và Node ≥ 22.22.0 |
| 6 | `bootstrap` | `5.3.8` | `apps/ops-console` | 5.3.8 · **W** (EV-007) | Bootstrap 6 (alpha) cấm |
| 7 | `react-bootstrap` | `2.10.x` | `apps/ops-console` | 2.10.10 · **W** (EV-007) | |
| 8 | `@nestjs/*` (lõi, common, platform-express, config, websockets, platform-ws) | `12.1.x`, mọi gói cùng một dòng | `services/svc-api` | 12.1.3 · **W** (EV-007, EV-009); tên `websockets` và `platform-ws` **T** | ESM; Node ≥ 20.19 hoặc ≥ 22.12; dòng 11 (legacy 11.2.7) **cấm**; kiểm cấu hình bằng Standard Schema; Vitest là runner mặc định của dòng 12; kiểm tồn tại tên gói trên registry ở P1-API-01 (RUL-30) |
| 9 | `express` | `5.3.x` | `services/svc-ingest` | 5.3.0 · **W** (EV-007) | |
| 10 | `prisma`, `@prisma/client` | `7.10.x` | `services/svc-api` | 7.10.1 · **W** (EV-007, EV-008) | **chỉ MySQL** (Prisma 7 không hỗ trợ MongoDB); ESM bắt buộc; bộ sinh `prisma-client` với `output` bắt buộc; `prisma.config.ts` bắt buộc; `.env` **không** tự nạp; driver adapter bắt buộc; `$use` đã bỏ, dùng `$extends`; `migrate dev` không tự sinh client hay seed |
| 11 | `@prisma/adapter-mariadb` | cùng dòng 7.10.x | `services/svc-api` | – · **W** (EV-008) | pin chính xác cùng bản với `prisma` |
| 12 | `mongoose` | `9.11.x` | `svc-api`, `svc-ingest` | 9.11.2 · **W** (EV-007) | |
| 13 | `sequelize` | `6.37.x` | `services/svc-ingest` | 6.37.8 · **W** (EV-007) | `7.0.0-alpha.*` và `@sequelize/core` alpha **cấm** |
| 14 | `mysql2` | `3.24.x` | `services/svc-ingest` | 3.24.4 · **W** (EV-007) | |
| 15 | `jose` | `6.2.x` | `services/svc-api` | 6.2.12 · **W** (EV-007) | JWT ES256, JWKS nội bộ ([03 §8]) |
| 16 | thư viện schema theo Standard Schema | **U** (ứng viên: `zod`, `valibot`) | mọi service Node | **U** (EV-009) | **một** thư viện cho cả kho; tiêu chí [03 §1.5]; chốt ở P1-ARC-02 |
| 17 | client Redis cho Node | **U** (`ioredis` hoặc `redis`) | `svc-api`, `svc-ingest` | **U** (ASM-25) | hỗ trợ XADD, XREADGROUP, XAUTOCLAIM, Pub/Sub, ACL, TLS; chốt bằng BM-BUS-01 ở P1-BUS-01 |
| 18 | thư viện Argon2id | **U** | `services/svc-api` | **U** (ASM-25) | tham số ở [03 §8]; chốt ở P1-AUT-01; tự cài mật mã **cấm** (RUL-32) |
| 19 | thư viện log Node | `pino` (cùng `nestjs-pino` cho NestJS) | `svc-api`, `svc-ingest`, hai app (chỉ phía máy chủ) | **U** | **một** thư viện log cho mọi service Node (STD-73); có redaction tích hợp; kiểm ở P1-OBS-01 |
| 20 | OpenTelemetry JS | **U** | service Node | **U** | P1-OBS-01 |
| 21 | runner test Node, công cụ E2E | **U** (Vitest theo dòng NestJS 12; Playwright) | mọi vùng | **U** | P0-DEV-04 |
| 22 | thư viện UUID v7 và ULID | **U** | `svc-api`, `svc-ingest` | **U** | chọn và kiểm thứ tự thời gian ở P1-ARC-02 |
| 23 | sinh client RTK Query từ OpenAPI; i18n | **U** | `packages/shared-types`, `apps/*` | **U** | P1-UI-01, P1-UI-02 |
| 24 | thư viện metric Prometheus cho Node | `prom-client` | `svc-api`, `svc-ingest`, hai app (chỉ phía máy chủ) | **U** | **một** thư viện metric cho mọi service Node (STD-76); tên gói kiểm tồn tại trên registry trước khi thêm (RUL-30); phục vụ `/metrics` ở cổng quản trị ([03 §11.5.3]); chốt ở P1-OBS-01 |

#### 2.3.2 Gói Python · [03 §1.4]

Mọi hàng là **ứng viên** (nhãn **U**): phiên bản chỉ được ghi sau khi `uv lock` và bộ test chạy xanh trên Python 3.14 (ASM-14), ghi EV ở task nêu.

| # | Nhóm | Ứng viên | Nơi dùng | Chốt ở | Ràng buộc |
|---|---|---|---|---|---|
| 1 | khung HTTP điều khiển | FastAPI, uvicorn | `svc-sim/controller`, `svc-cortex` | P1-SIM-01 | một tiến trình, bất đồng bộ; API-SIM-*, API-CRT-* |
| 2 | kiểm tra dữ liệu và cấu hình | pydantic v2, pydantic-settings | mọi service Python | P1-SIM-01 | mô hình sinh từ hợp đồng (STD-14) |
| 3 | số học | numpy, scipy | `svc-sim`, `svc-cortex` | P1-SIM-01 | `Generator` theo `SeedSequence.spawn` (STD-25); luồng BLAS bằng 1 ([03 §4]) |
| 4 | Parquet và Arrow | pyarrow | `svc-sim` | P1-SIM-01 | định dạng artifact ở [03 §10] |
| 5 | MongoDB | pymongo | `svc-sim`, `svc-cortex` | P1-DB-02 | tương thích MongoDB 8.0 |
| 6 | Redis | redis-py | `svc-sim`, `svc-cortex` | P1-BUS-01 | XREADGROUP, XAUTOCLAIM, Pub/Sub, ACL |
| 7 | log | structlog | mọi service Python | P1-OBS-01 | **một** thư viện log cho Python (STD-73); trường tối thiểu ở [03 §11] |
| 8 | telemetry | opentelemetry-api, -sdk, exporter OTLP | mọi service Python | P1-OBS-01 | OTLP tới `otel-collector` |
| 9 | địa không gian | shapely, pyproj | `sim/geo` | P2-SIM-01 | chuyển EPSG:4326 ⇄ EPSG:32648 chỉ qua `sim/geo` (STD-20) |
| 10 | đường đi ngắn biên dịch | thư viện C hoặc Rust, hoặc Numba, hoặc Cython | `sim/asg` | P2-SIM-02 | theo BM-SIM-04 ([01 §12.2]) |
| 11 | test | pytest, hypothesis | `**/tests/**` | P0-DEV-04 | |
| 12 | sinh mô hình từ hợp đồng | công cụ sinh pydantic từ JSON Schema và OpenAPI | `packages/contracts-py` | P1-ARC-02 | đầu ra ở `generated/` ([03 §2.3]) |
| 13 | formatter, linter, kiểm kiểu | chọn ở P0-DEV-03 | toàn kho | P0-DEV-03 | [CODING_STANDARDS §12.4] |
| 14 | metric Prometheus | `prometheus-client` (gói PyPI; mô-đun nhập `prometheus_client`) | `svc-sim`, `svc-cortex` | P1-OBS-01 | **một** thư viện metric cho Python (STD-76); kiểm tên gói trên registry (RUL-30); `svc-sim`: số liệu của worker con gom về controller qua IPC có chặn, không dùng thư mục đa tiến trình dùng chung ([03 §11.5.3]) |


### 2.4 [C] Quyết định kiến trúc (ADR) và nơi áp dụng (nguồn [01 §13.3])

| Chủ đề | ADR | Mục |
|---|---|---|
| Tier là ràng buộc cứng | ADR-001, ADR-034 | [01 §2.2] |
| Vòng lặp RE:ACT, gate | ADR-002 | [01 §2.3] |
| Đa ngôn ngữ (TS nền tảng + Python lõi) | ADR-003 | [01 §4.1] |
| Kho dữ liệu, ORM theo chủ sở hữu, bus | ADR-004, ADR-005, ADR-009, ADR-010, ADR-011 | [01 §4.1], [01 §6.4], [01 §7] |
| Pin phiên bản, toolchain TypeScript | ADR-006, ADR-007, ADR-008, ADR-028 | [01 §4.1], [03] |
| Frontend, mô phỏng phía server, Tier-0 | ADR-012, ADR-037, ADR-039 | [01 §9] |
| Ingest và giấy phép dữ liệu | ADR-013, ADR-030 | [01 §4.2], [01 §11.2] |
| Xác thực | ADR-014 | [01 §8.1], [01 §11.1] |
| Single-writer, ghép nối qua trung gian, tầm nhìn cùng bước | ADR-015, ADR-041 | [01 §3.3], [01 §6.1] |
| DES lai + đa tốc độ, tiến trình một luồng | ADR-016, ADR-042 | [01 §3.2], [01 §4.4] |
| Mô hình giao thông, SUMO làm đối chứng | ADR-017, ADR-036 | [01 §3.4], [02 §3] |
| Flood-lite → diffusive wave | ADR-018 | [01 §3.4] |
| Tất định và phát lại quyết định | ADR-019, ADR-040 | [01 §10.3], [01 §11.7] |
| Trung thực khi công bố | ADR-020 | [01 §9.5] |
| AI: Cortex, nơ-ron giả thuyết, Council | ADR-021, ADR-022, ADR-023 | [01 §10] |
| Lý thuyết trò chơi, belief theo nhóm | ADR-024, ADR-043 | [01 §10.6] |
| Công cụ memory/graph và thứ tự ưu tiên nguồn sự thật | ADR-025, ADR-026 | [15]–[19] |
| Hợp đồng trước, đặc tả không chứa mã triển khai | ADR-027 | AP-03, [01 §8] |
| Quyền riêng tư | ADR-029 | [01 §11.2] |
| Monorepo | ADR-031 | [03] |
| Quan sát được | ADR-032 | [01 §11.4], [13] |
| Docker Compose trước, K8s sau | ADR-033 | [01 §4.3] |
| Snapshot kịch bản theo nội dung (không để `svc-sim` chạm MySQL) | ADR-038 | [01 §4.2], [01 §7] |
| Bố cục tài liệu và file gộp | ADR-035 | [PLAN §1] |



## 3. Thiết kế hệ thống

Chương này trả lời: **hệ thống gồm những phần nào, phần nào chịu trách nhiệm gì, chúng nói chuyện với nhau ra sao và hỏng thì chuyện gì xảy ra**. Hai nửa:

| # | Nửa | Mục | Câu hỏi trả lời |
|---|---|---|---|
| 1 | [B] | §3.1, §3.2 | `btl-api` làm gì, chia lớp thế nào, một yêu cầu HTTP đi qua những bước nào |
| 2 | [C] | §3.3 đến §3.10 | City OS gồm những service nào, ai sở hữu dữ liệu nào, bus, mô phỏng, AI, gói ngành |
| 3 | [B+C] | §3.11, §3.12, §3.13, §3.14 | lỗi và suy giảm, hiệu năng, phiên bản, đường nâng cấp từ B lên C |

Quy tắc đọc: khối trích giữ nguyên số liệu của tài liệu nguồn; khi một khối trích nhắc "§k" mà không ghi số hiệu thì **luôn** là mục của tài liệu nguồn ghi ở tiêu đề khối (ví dụ `[01 §4]`), không phải mục của file này.

### 3.1 [B] Sản phẩm Cổng phản ánh: vai trò, lát cắt dọc, màn hình, máy trạng thái (nguồn [21 §4])

#### 3.1.1 Vai trò · [21 §4.1]

| # | Mã vai | Tên | Cách có được | Được làm | Không được làm |
|---|---|---|---|---|---|
| 1 | `guest` | Khách | không đăng nhập | xem danh sách, chi tiết, bình luận, thống kê, danh mục khu vực và loại sự cố | tạo phản ánh, bình luận, bình chọn |
| 2 | `citizen` | Công dân | tự đăng ký (AU1) | tạo phản ánh; sửa và xóa phản ánh **của mình** khi còn `new`; bình luận; bình chọn; xem lịch sử của mình; sửa hồ sơ; đổi mật khẩu | chuyển trạng thái; vào trang quản trị |
| 3 | `officer` | Cán bộ xử lý | quản trị viên tạo (US2) | mọi việc của công dân; hộp thư xử lý (RP6); chuyển trạng thái (RP5); xóa bình luận vi phạm (CM4) | quản lý người dùng và danh mục; sửa nội dung phản ánh của người khác |
| 4 | `admin` | Quản trị viên | tạo bằng lệnh seed ([21 §9.6]) | mọi việc của cán bộ; thêm, sửa, xóa người dùng, khu vực, loại sự cố; sửa và xóa mọi phản ánh | xem hoặc nhận lại mật khẩu (chỉ lưu băm; không điểm cuối nào trả về) |

Đăng ký công khai **luôn** tạo `citizen`. Trường `role` trong thân yêu cầu đăng ký bị từ chối bằng 422 (chống gán thuộc tính hàng loạt; [21 §7.3]).

#### 3.1.2 Bốn lát cắt dọc · [21 §4.2]

Mỗi lát cắt là một chức năng **trọn vẹn từ giao diện qua API tới CSDL**; thư mục của lát cắt do đúng một người sở hữu ([21 §11.6]). Giờ ước lượng gồm API, giao diện, test và phần viết báo cáo của lát cắt đó; cách ước lượng ở [21 §11.1] (**U**).

| # | Lát cắt | Chủ (nhóm 4) | Chức năng | Màn hình ([21 §4.3]) | Điểm cuối ([21 §6.4]) | Collection ([21 §5]) | CRUD chứng minh với giảng viên | Giờ (**U**) |
|---|---|---|---|---|---|---|---|---|
| S1 | Tài khoản và bảo mật | TV1 | đăng ký, đăng nhập, phiên JWT và refresh, hồ sơ, đổi mật khẩu, quản trị người dùng; **hạ tầng bảo mật dùng chung** (xác thực, phân quyền, băm mật khẩu, giới hạn tốc độ); triển khai Internet | M1, M2, M6 (phần hồ sơ), M9 | AU1–AU5, US1–US7 | `users`, `refresh_tokens` | thêm, sửa, xóa người dùng (US2, US4, US5) và sửa hồ sơ (US6) | 62 |
| S2 | Danh mục và dữ liệu mẫu | TV2 | khu vực, loại sự cố (CRUD quản trị); dữ liệu mẫu và lệnh `db:*`; tài liệu API; bộ thành phần giao diện dùng chung (bố cục, thanh điều hướng, biểu mẫu) | M10 | AR1–AR4, CT1–CT4 | `areas`, `categories` | thêm, sửa, xóa khu vực và loại sự cố (AR2–AR4, CT2–CT4) | 44 |
| S3 | Phản ánh và xử lý | TV3 | tạo, sửa, xóa phản ánh; biểu mẫu ba bước với **nháp trong Redux**; trang chi tiết; luồng trạng thái; hộp thư cán bộ | M4 (phần thông tin và trạng thái), M5, M7 | RP1–RP6 | `reports` | thêm, sửa, xóa phản ánh (RP1, RP3, RP4) | 46 |
| S4 | Tương tác, tìm kiếm, thống kê | TV4 | **S4a:** bình luận, bình chọn, lịch sử của tôi. **S4b:** danh sách có tìm kiếm, lọc, phân trang; thống kê | S4a: bảng bình luận và nút bình chọn trong M4, tab lịch sử trong M6. S4b: M3, M8 | S4a: CM1–CM4, VT1–VT2, RP8. S4b: RP7, ST1–ST4 | `comments`, `votes`, đọc `reports` | thêm, sửa, xóa bình luận (CM2–CM4) | 52 |

Hai chỗ giao nhau giữa các lát cắt được tách **theo tệp** để không đụng nhau: (1) trang chi tiết M4 do S3 sở hữu và nhúng hai thành phần của S4a (`CommentsPanel`, `VoteButton`); (2) trang hồ sơ M6 do S1 sở hữu và nhúng thành phần `MyReportsTab` của S4a. Mô-đun `reports` ở API chia hai thư mục con: `reports-write` (S3: RP1–RP6) và `reports-query` (S4: RP7, RP8).

#### 3.1.3 Màn hình · [21 §4.3]

Tối thiểu 6 màn hình theo đề; hồ sơ này có **10** màn hình riêng biệt cộng hai trang tiện ích (`/403`, `/404`; không tính vào 10).

| # | Mã | Tên | Đường dẫn | Ai vào được | Lát cắt | Nội dung chính | Điểm cuối dùng |
|---|---|---|---|---|---|---|---|
| 1 | M1 | Đăng nhập | `/login` | khách (đã đăng nhập thì chuyển về `/`) | S1 | biểu mẫu email, mật khẩu; thông báo lỗi; liên kết sang M2 | AU2 |
| 2 | M2 | Đăng ký | `/register` | khách | S1 | email, họ tên, điện thoại (tùy chọn), mật khẩu, nhập lại mật khẩu | AU1 |
| 3 | M3 | Trang chủ, danh sách phản ánh | `/` | mọi người | S4b | thanh lọc (từ khóa, trạng thái, loại, khu vực, từ ngày–đến ngày, sắp xếp); thẻ phản ánh trên điện thoại, bảng từ cỡ `md`; phân trang; bộ lọc nằm trên URL | RP7, AR1, CT1 |
| 4 | M4 | Chi tiết phản ánh | `/reports/:id` | mọi người; nút hành động theo vai | S3 (+ S4a) | thông tin, ảnh, dòng thời gian trạng thái, bảng bình luận, nút bình chọn, nút sửa hoặc xóa (chủ), bảng chuyển trạng thái (cán bộ) | RP2, RP3, RP4, RP5, CM1–CM4, VT1, VT2 |
| 5 | M5 | Biểu mẫu phản ánh | `/reports/new`, `/reports/:id/edit` | đã đăng nhập (sửa: chủ khi `new` hoặc admin) | S3 | ba bước: (1) loại và khu vực; (2) tiêu đề, mô tả, địa điểm, ảnh; (3) xem lại và gửi; nháp lưu Redux và `sessionStorage` | RP1, RP3, AR1, CT1 |
| 6 | M6 | Hồ sơ của tôi | `/me` | đã đăng nhập | S1 + S4a | tab "Hồ sơ" (sửa họ tên, điện thoại; đổi mật khẩu) và tab "Phản ánh của tôi" (lịch sử, lọc theo trạng thái, phân trang) | US6, US7, RP8 |
| 7 | M7 | Hộp thư xử lý | `/staff/inbox` | cán bộ, admin | S3 | danh sách việc mở xếp theo hạn xử lý; lọc khu vực, loại, quá hạn; nút chuyển trạng thái nhanh | RP6, RP5 |
| 8 | M8 | Thống kê | `/stats` | mọi người | S4b | thẻ tổng quan, biểu đồ theo loại, theo khu vực, đường theo ngày | ST1–ST4 |
| 9 | M9 | Quản trị người dùng | `/admin/users` | admin | S1 | bảng người dùng, tìm kiếm, lọc vai và trạng thái, tạo, sửa vai và trạng thái, xóa | US1–US5, AR1 |
| 10 | M10 | Quản trị danh mục | `/admin/catalog` | admin | S2 | hai tab "Khu vực" và "Loại sự cố"; thêm, sửa, ẩn, xóa; báo `IN_USE` khi xóa mục đang dùng | AR1–AR4, CT1–CT4 |

#### 3.1.4 Máy trạng thái của phản ánh · [21 §4.4]

Năm trạng thái: `new` (mới gửi), `received` (đã tiếp nhận), `in_progress` (đang xử lý), `resolved` (đã giải quyết), `rejected` (từ chối). `rejected` là trạng thái cuối; `resolved` có thể mở lại về `in_progress`.

```text
 new ──(tiếp nhận)──► received ──(bắt đầu)──► in_progress ──(hoàn tất, ghi chú)──► resolved
  │                      │                         │                                  │
  └───────(từ chối, ghi chú bắt buộc)──────────────┴──────────► rejected              │
                                                                                      │
                          in_progress ◄────────(mở lại, ghi chú bắt buộc)─────────────┘
```

| # | Từ | Sang | Ai được làm | Ghi chú | Tác dụng phụ trong cùng thao tác ghi |
|---|---|---|---|---|---|
| 1 | `new` | `received` | cán bộ, admin | không bắt buộc | `assigneeId` = người thao tác |
| 2 | `received` | `in_progress` | cán bộ, admin | không bắt buộc | – |
| 3 | `in_progress` | `resolved` | cán bộ, admin | **bắt buộc** (5–1000 ký tự) | `resolvedAt` = bây giờ; `resolutionNote` = ghi chú |
| 4 | `new`, `received`, `in_progress` | `rejected` | cán bộ, admin | **bắt buộc** (5–1000 ký tự) | `resolutionNote` = ghi chú |
| 5 | `resolved` | `in_progress` | cán bộ, admin | **bắt buộc** | `resolvedAt` = rỗng |

Mọi cặp khác bị từ chối bằng 409 `INVALID_TRANSITION` kèm danh sách `allowed` (các trạng thái đích hợp lệ từ trạng thái hiện tại). Mỗi lần chuyển **thêm một phần tử** vào `statusHistory` (từ, sang, người làm, ghi chú, thời điểm). Công dân chỉ sửa hoặc xóa phản ánh khi trạng thái còn `new`; từ `received` trở đi nội dung bị khóa với công dân (409 `INVALID_STATE`) để lịch sử xử lý không mất ý nghĩa.

#### 3.1.5 Ngoài phạm vi · [21 §4.5]

| # | Hạng mục | Lý do không làm | Cách mở rộng sau |
|---|---|---|---|
| 1 | tải ảnh lên | cần kho lưu trữ; đĩa của dịch vụ miễn phí không bền | nhập **liên kết** ảnh (tối đa 3); sau này dùng dịch vụ lưu ảnh có chữ ký tải lên |
| 2 | bản đồ | thêm phụ thuộc và rủi ro tiến độ | giữ `lat`, `lng` đã làm tròn; thêm bản đồ ở bản sau |
| 3 | thông báo email hoặc đẩy | cần hạ tầng gửi thư | thêm hàng đợi gửi thư khi vào City OS |
| 4 | thời gian thực (WebSocket) | không có trong đề | làm mới theo chu kỳ bằng RTK Query (`pollingInterval`) ở màn hình M7 nếu cần |
| 5 | quên mật khẩu, đăng nhập mạng xã hội, xác thực hai lớp | cần email hoặc nhà cung cấp ngoài | mở rộng sau; ghi ở [21 §14] điểm mở 4 |
| 6 | phân quyền theo khu vực cho cán bộ | tăng số nhánh kiểm thử | `users.areaId` chỉ dùng để lọc mặc định ở hộp thư |
| 7 | đa ngôn ngữ | giao diện tiếng Việt là đủ | tách chuỗi sang tệp ngôn ngữ khi cần |


### 3.2 [B] Kiến trúc lớp của btl-api

`btl-api` là **một tiến trình Node.js duy nhất** (khối đơn chia mô-đun): Express nhận HTTP, Mongoose nói chuyện với MongoDB. Không có hàng đợi, bộ nhớ đệm hay service phụ. Giao diện, MongoDB và nginx là tiến trình riêng.

```text
 trình duyệt (apps/btl-web, Vite SPA)
      │ HTTPS · JSON · Authorization: Bearer <access JWT>
      ▼
 ┌──────────────────────── services/btl-api (Node 24, một tiến trình) ────────────────────────┐
 │ (1) requestId → (2) pino-http → (3) helmet → (4) CORS → (5) rate limit toàn cục → (6) JSON │
 │ → (7) kiểm Content-Type → (8) router /api/v1/<nhóm>:                                       │
 │        [rate limit riêng] → [xác thực] → [phân quyền] → [kiểm schema zod] → controller     │
 │            controller → service (nghiệp vụ, quyền theo đối tượng, máy trạng thái)           │
 │            service → model (Mongoose: schema, chỉ mục, toJSON)                              │
 │ (9) middleware "không tìm thấy" → 404   (10) middleware lỗi → {error:{code,message,...}}   │
 └──────────────────────────────────────────┬─────────────────────────────────────────────────┘
                                            │ Mongoose 9.11 · strictQuery · sanitizeFilter
                                            ▼
                               MongoDB 8.0 · CSDL hcos_btl · 7 collection
```

Thứ tự (1)…(10) **khớp** thứ tự middleware ở [21 §6.3]; không đảo.

#### 3.2.1 Các lớp và ranh giới

| # | Lớp | Vị trí | Trách nhiệm | KHÔNG ĐƯỢC |
|---|---|---|---|---|
| 1 | routes | `modules/<m>/routes.ts` | khai báo đường dẫn; gắn giới hạn riêng, xác thực, phân quyền, kiểm schema; trỏ tới controller | chứa nghiệp vụ |
| 2 | controller | `modules/<m>/controller.ts` | đọc `res.locals.input` và `req.user`; gọi service; chọn mã trạng thái; bọc phong bì `{data}` hoặc `{data, meta}` | gọi model; tự dựng phản hồi lỗi |
| 3 | service | `modules/<m>/service.ts` | nghiệp vụ: quyền theo đối tượng (`NOT_OWNER`), máy trạng thái, toàn vẹn tham chiếu, thứ tự ghi, băm mật khẩu, phát và xoay token; ném `AppError` có `code` | đọc `req` hoặc `res`; biết HTTP |
| 4 | schemas và model | `modules/<m>/schemas.ts`, `model.ts` | `schemas`: schema zod của tham số đường dẫn, truy vấn, thân; `model`: schema Mongoose, chỉ mục, `toJSON` | chứa nghiệp vụ; gọi service |
| 5 | shared | `src/shared/*` | `errors`, `validate`, `auth`, `rbac`, `pagination`, `logger`, `limits`, `normalize` | nhập từ `modules/*` |
| 6 | nền | `src/server.ts`, `app.ts`, `config.ts`, `db.ts` | `config`: đọc và kiểm biến môi trường; `db`: mở kết nối, đặt tùy chọn Mongoose toàn cục; `app`: ghép middleware; `server`: lắng nghe và tắt êm | chứa nghiệp vụ |

Quy tắc phụ thuộc (đề xuất, **U**):

1. Chiều gọi: routes → controller → service → model. `shared` được mọi lớp dùng.
2. Mô-đun chỉ gọi **service** của mô-đun khác, không gọi model của mô-đun khác. Ngoại lệ có tên: `reports-query` và `stats` đọc model `Report` (chỉ đọc) vì thuộc cùng lát cắt S4 đọc dữ liệu của S3.
3. `shared/auth` và `shared/rbac` do S1 sở hữu và là hợp đồng ngày 3 của tuần 1 ([21 §11.3] hàng 2).

#### 3.2.2 Mô-đun, điểm cuối, collection

| # | Mô-đun | Nhóm điểm cuối | Collection ghi | Collection đọc | Lát cắt |
|---|---|---|---|---|---|
| 1 | `auth` | AU1–AU5 | `users`, `refresh_tokens` | – | S1 |
| 2 | `users` | US1–US7 | `users` | `refresh_tokens` | S1 |
| 3 | `catalog` | AR1–AR4, CT1–CT4 | `areas`, `categories` | `reports` (kiểm `IN_USE`) | S2 |
| 4 | `reports-write` | RP1–RP6 | `reports` | `areas`, `categories` | S3 |
| 5 | `reports-query` | RP7, RP8 | – | `reports`, `areas`, `categories` | S4 |
| 6 | `engage` | CM1–CM4, VT1–VT2 | `comments`, `votes`; cập nhật `voteCount` và `commentCount` của `reports` | `reports` | S4 |
| 7 | `stats` | ST1–ST4 | – | `reports` (aggregation) | S4 |
| 8 | `health` | HL1–HL2 | – | trạng thái kết nối Mongoose | S1 |

Tổng 40 điểm cuối: AU 5, US 7, AR 4, CT 4, RP 8, CM 4, VT 2, ST 4, HL 2. Bảng đầy đủ kèm vai được gọi ở §5.2 (nguồn [21 §6.4]).

#### 3.2.3 Khởi động và tắt êm

| # | Bước | Việc làm | Khi lỗi |
|---|---|---|---|
| 1 | đọc cấu hình | `config.ts` đọc `BTL_*` và `NODE_ENV`, kiểm kiểu; **từ chối khởi động** nếu `BTL_JWT_SECRET` thiếu hoặc ngắn hơn 32 byte ([21 §9.2] hàng 4) | thoát mã 1, in **tên** biến sai, không in giá trị |
| 2 | tùy chọn Mongoose | đặt `strictQuery` và `sanitizeFilter` **trước** khi nhập mọi model ([21 §9.8] hàng 11) | – |
| 3 | kết nối MongoDB | kết nối bằng `BTL_MONGO_URI`; thời hạn chọn máy chủ 10 s (**U**) | thử lại có nghỉ lũy tiến tối đa 5 lần (**U**), rồi thoát mã 1 |
| 4 | chỉ mục | tự tạo chỉ khi `BTL_AUTO_INDEX=true` (mặc định `development`, `test`); ở `production` chạy `npm run db:indexes` | – |
| 5 | dựng ứng dụng | `app.ts` ghép middleware theo hình trên; đặt `trust proxy` bằng `BTL_TRUST_PROXY` | – |
| 6 | lắng nghe | địa chỉ `0.0.0.0`, cổng `BTL_PORT`, nếu rỗng thì `PORT` ([21 §9.8] hàng 13) | – |
| 7 | tắt êm | khi nhận `SIGTERM` hoặc `SIGINT`: ngừng nhận kết nối mới, chờ yêu cầu đang chạy tối đa 10 s (**U**), đóng Mongoose, thoát mã 0 | quá hạn: thoát mã 1 |

Sức khỏe: `/healthz` (còn sống: 200 nếu tiến trình chạy) và `/readyz` (sẵn sàng: 503 `SERVICE_UNAVAILABLE` khi mất kết nối CSDL, [21 §6.3] hàng 23); cả hai ở gốc, không tiền tố phiên bản, không cần xác thực.

#### 3.2.4 Quyết định thiết kế xuyên suốt

| # | Quyết định | Lý do | Nguồn |
|---|---|---|---|
| 1 | API **không giữ phiên** phía máy chủ: access JWT 900 s tự chứa; refresh token ngẫu nhiên, lưu **băm SHA-256** trong `refresh_tokens` | dễ chạy trên Render miễn phí (một bản sao, có thể ngủ), không cần Redis | [21 §7.1] |
| 2 | xoay `BTL_JWT_SECRET` chỉ làm access token cũ vô hiệu (tối đa 15 phút); refresh token không phụ thuộc khóa này nên người dùng vẫn làm mới được | refresh token là chuỗi ngẫu nhiên mờ đục, không phải JWT (**T**) | [21 §7.1] |
| 3 | số đếm phi chuẩn hóa `voteCount`, `commentCount` kèm lệnh sửa `npm run db:recount` | đọc danh sách nhanh; lệch thì tính lại | [21 §5.9]; [21 §9.6] hàng 8 |
| 4 | không dùng giao dịch nhiều tài liệu; thứ tự ghi được thiết kế để lỗi giữa chừng không để lộ dữ liệu sai | Mongo đơn nút không có giao dịch | [21 §5.1] hàng 6 |
| 5 | kiểm đầu vào **hai lớp**: zod ở biên (422, `details` là `{path, message}`), ràng buộc Mongoose là lưới an toàn | chặn trường lạ (chống gán thuộc tính hàng loạt) | [21 §6.3]; [21 §7.3] |
| 6 | nhật ký có cấu trúc JSON (pino-http), che `authorization`, `password`, `refreshToken`; mọi dòng có `requestId` | truy vết một yêu cầu qua nhật ký | [21 §6.3] |
| 7 | thời gian luôn UTC ISO 8601; gom theo ngày ở thống kê dùng múi giờ `Asia/Ho_Chi_Minh` | tránh lệch ngày | [21 §5.1] hàng 8 |

### 3.3 [C] Bối cảnh hệ thống City OS (nguồn [01 §2])

#### 3.3.1 Sơ đồ bối cảnh · [01 §2.1]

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

#### 3.3.2 Tier, phase, gate · [01 §2.2]

| Tier | Nội dung | Phase | Điều kiện vào |
|---|---|---|---|
| T0 | Web OS shell + elevator (JS hiện có) giữ nguyên, nhúng vào shell mới (ADR-039) | P1 | G0 |
| T1 | Mạng đường + giao thông CTM + Flood-lite + Scenario/Intervention/Metrics + UQ/Opt/Game + Metro + Calibration + AI interface | P2–P9 | G0→G4 theo [PLAN §3] |
| T2 | Điện, ngập đầy đủ (diffusive wave), không khí, DA, MPC | P10 | G2 pass (tùy chọn) |
| T3 | Cảng, logistics, không lưu, bệnh viện, vệ tinh… | – | **Không xây** (ADR-034); chỉ phụ lục công thức ở [02 §16] |

Gate tóm tắt (định nghĩa chi tiết, điều kiện đo được ở [PLAN]): **G0** nền tảng sẵn sàng (compose lên được, auth, contracts, CI, MEM-01/GRAPH-01/CTX-01/VAL-01) · **G1** vòng RE:ACT chạy đầu–cuối + replay tất định · **G2** Tier-1 đã hiệu chuẩn (GEH<5 trên ≥85 % link tập hiệu chuẩn) · **G3** AI an toàn để bật (shield + fallback + ablation pass) · **G4** Living Lab (người dùng thật + kiểm định thật).

#### 3.3.3 Luồng đầu–cuối RE:ACT · [01 §2.3]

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

#### 3.3.4 Tác nhân và vai trò · [01 §2.4]

| ID | Vai trò | Quyền tối thiểu | Ghi chú |
|---|---|---|---|
| ROLE-VIEWER | Xem kết quả công khai, gửi citizen report (P9) | Đọc scenario đã publish, run, KPI | Mặc định khi đăng ký |
| ROLE-ANALYST | Viewer + tạo scenario/run, xem artifact | Ghi scenario (draft), run, branch | Không publish |
| ROLE-PLANNER | Analyst + publish scenario/intervention, hiệu chuẩn | Publish bất biến, tạo calibration | Duyệt trước khi dùng cho báo cáo |
| ROLE-ADMIN | Planner + quản lý người dùng, ops, flags, DLQ | Toàn quyền vận hành | ≥1 admin; thao tác được audit |
| ROLE-SERVICE | Principal máy của `svc-*` | JWT dịch vụ `aud` theo từng service, TTL ngắn | Không dùng cho người |

Vai trò của **AI coding agents** (R-ARCH, R-BE, …) và AI runtime (AI-CORTEX, AI-LLM, COUNCIL) là chủ đề của [AGENTS_RULES]; ROLE-* ở đây chỉ nói về **người dùng/dịch vụ của sản phẩm**.


### 3.4 [C] Dịch vụ, kho dữ liệu, giao tiếp và topology triển khai (nguồn [01 §4])

#### 3.4.1 Danh mục dịch vụ và kho dữ liệu · [01 §4.1]

Triển khai = **modular monolith theo từng service**, ranh giới logic đủ rõ để tách khi cần ([01 §12.3]). Nguồn ghi chú “MVP đừng microservices” (9feeb88c, mục 24) được tôn trọng ở chỗ: không có service mesh, không message broker ngoài Redis, không Kubernetes; yêu cầu “Microservices” của người dùng được đáp ứng bằng **6 service có hợp đồng độc lập** (ADR-003/013/033).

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

#### 3.4.2 Ma trận giao tiếp · [01 §4.2]

| # | Từ → Đến | Giao thức | Kiểu | Xác thực | Mục đích / hợp đồng |
|---|---|---|---|---|---|
| X1 | Trình duyệt → `web`/`ops-console` | HTTPS | sync | – | tải ứng dụng (không dùng Next rewrites/Server Actions — ADR-012, EV-012) |
| X2 | Trình duyệt → `svc-api` | HTTPS REST `/api/v1`, WS `/ws` (subprotocol `hcos.v1`) | sync + stream | JWT (cookie HttpOnly hoặc Bearer) | [01 §8]; CORS theo allowlist origin chính xác |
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

#### 3.4.3 Topology Docker Compose · [01 §4.3]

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

#### 3.4.4 Mô hình tiến trình của `svc-sim` · [01 §4.4]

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

#### 3.4.5 Cấu hình và môi trường · [01 §4.5]

| Môi trường | Mục đích | Khác biệt chính |
|---|---|---|
| `dev` | phát triển cục bộ | hot-reload, cổng mở ra host, dữ liệu mẫu nhỏ (SCN-010) |
| `test` | chạy TST tự động | DB tạm (tmpfs), seed cố định, mạng ngoài bị chặn |
| `ci` | CI | như test + quét phụ thuộc/secret (TST-SEC-05/06) |
| `prod-like` | thử nghiệm gần thật | chỉ `web`, `ops-console`, `svc-api` ra ngoài; secrets; observability bật |

Thứ tự ưu tiên cấu hình: biến môi trường > `.env` (không commit) > mặc định trong code. Cấu hình **PHẢI** được kiểm tra schema khi khởi động (NestJS `ConfigModule` + Standard Schema — EV-009; Python: pydantic-settings, U); thiếu/sai ⇒ dịch vụ **không khởi động** (fail-fast), không dùng giá trị ngầm định cho secret. Bảng biến môi trường đầy đủ ở [03].


### 3.5 [C] Danh mục module (MOD) và quyền sở hữu (nguồn [01 §5])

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


### 3.6 [C] World State: chủ ghi duy nhất, staging, commit, snapshot, kho dữ liệu (nguồn [01 §6])

#### 3.6.1 Quyền sở hữu trường (single writer) · [01 §6.1]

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

#### 3.6.2 Staging, commit, snapshot · [01 §6.2]

1. Mỗi bước đồng bộ mở một **vùng staging** (copy-on-write theo trường). Module ghi vào staging; đọc theo quy tắc nhìn thấy ở [01 §3.3].
2. `MOD-VAL` kiểm INV-01…05 trên staging. **Accept** ⇒ commit nguyên tử toàn bộ staging thành `COMMITTED(S)`; **reject** ⇒ bỏ staging, không có ghi bán phần.
3. Sau commit, `MOD-STATE` cập nhật **băm trạng thái** (SHA-256 trên các mảng đã chuẩn hóa thứ tự byte) và chuỗi băm `h_k = H(h_{k−1} ‖ state_k)`. Chuỗi này là cơ sở của tái lập (TST-DET-01/03) và của so khớp replay.
4. Checkpoint (600 s) lưu toàn bộ trạng thái + trạng thái RNG + hàng đợi sự kiện; **đủ** để tiếp tục đúng từng bit (DET-03).

#### 3.6.3 Mô hình trường có thời gian, hợp nhất quan trắc, belief state · [01 §6.3]

**Trường có nguồn gốc.** Mọi đại lượng ngoại sinh/quan trắc là chuỗi $\{(v, t_{\text{from}}, t_{\text{to}}, \text{source}, \sigma)\}$ (v3 [01 §2.1]). Với trạng thái mô phỏng, khoảng hiệu lực là một bước đồng bộ và `source = "simulation"` (σ lấy từ ước lượng của VAL/UQ). Khi có nhiều nguồn cho cùng một đại lượng, hợp nhất theo trọng số nghịch đảo phương sai:

$$\hat{x}=\frac{\sum_i x_i/\sigma_i^{2}}{\sum_i 1/\sigma_i^{2}},\qquad \sigma_{\text{comb}}^{2}=\Big(\sum_i \sigma_i^{-2}\Big)^{-1}.$$

```text
 nguồn chính thức ─┐
 báo cáo công dân ─┼─► svc-ingest (allowlist, schema, giấy phép) ─► Redis Streams ─► gán σ theo lớp nguồn
 dự báo/prior của sim ┘                                                         ─► hợp nhất nghịch-đảo-phương-sai
                                                                                 ─► ghi DAT-OBS (+σ_comb) ─► sự kiện nếu |Δ| > ngưỡng
```

Bảng σ theo lớp nguồn (`DAT-PRM-14`) là **tham số hiệu chuẩn**, không phải hằng số: giá trị khởi điểm do R-DATA đề xuất kèm nguồn; **không** số nào vào hệ thống nếu thiếu nguồn (E-DAT-005).

**Belief state.** Tác tử hành động theo $\hat{\mathcal{S}}_i(t)\neq\mathcal{S}(t)$; tỉ lệ dân số đã biết tin theo mô hình SI $\dot I=\beta I(1-I)$, $I\in[0,1]$ (v3 [01 §2.3]; Kermack–McKendrick/Daley–Kendall). **Quyết định thực thi (ADR-043):** ở MVP, belief được áp dụng ở **mức cohort** — mỗi cặp (zone gốc, lớp thông tin) chia nhu cầu thành *informed* (phân bổ theo chi phí hiện thời) và *uninformed* (theo chi phí trước sự kiện) với tỉ lệ $I_c(t)$; chỉ vùng tiêu điểm vi mô mới dùng belief theo từng tác tử. Cách này giữ chi phí $O(\#\text{cohort})$ thay vì $O(\#\text{agent})$ và tái hiện hai pha tắc nghẽn (chưa biết → đã biết). Công thức và tham số ở [02 §3], [02 §15].

#### 3.6.4 Kho dữ liệu và “một ORM cho mỗi chủ” · [01 §6.4]

| Kho | Chủ sở hữu | ORM / driver (ADR-005) | Nội dung logic | Cấm |
|---|---|---|---|---|
| MySQL `hcos_core` | `svc-api` | **Prisma 7.10.x** + `@prisma/adapter-mariadb` | `users`, `refresh_token_families`, `refresh_tokens` (chỉ hash), `scenarios`, `scenario_versions`, `interventions`, `runs`, `run_branches`, `calibrations`, `datasets` (catalogue), `audit_log`, `feature_flags`, `idempotency_keys` | `svc-sim`/`svc-ingest` truy cập trực tiếp (ADR-038) |
| MySQL `hcos_ingest` | `svc-ingest` | **Sequelize 6.37.x** + mysql2 | `sources`, `source_licences`, `ingest_jobs`, `ingest_batches`, `dedupe_keys`, `schema_fingerprints` | Prisma/Mongoose truy cập |
| MongoDB `hcos_ts` | ghi: `svc-sim`, `svc-ingest`; đọc: `svc-api` | **Mongoose 9.11.x** (TS), **PyMongo** (Py) — Prisma **không bao giờ** | time-series: `ts_field_edge`, `ts_field_od`, `ts_kpi`, `ts_valid`, `obs_traffic`, `obs_rain`, `obs_water_level`, `obs_aq`, `obs_metro`; thường: `run_events`, `cortex_decisions`, `citizen_reports`, `geo_features`, `app_logs` | 2dsphere/TTL trên time-series (U, EV-003): không dùng — dữ liệu không gian nằm ở collection thường |
| Redis | tất cả (qua MOD-BUS/RT) | client Redis (U: `ioredis` vs `redis`, chốt ở P1-BUS-01) | streams, pub/sub, cache, khóa idempotency | lưu dữ liệu nghiệp vụ lâu dài |
| Artifact volumes | `vol_ds`, `vol_scn`, `vol_art` | tệp + `manifest.json` | Parquet/GraphML/checkpoint/snapshot/report | sửa tệp sau khi ghi (bất biến) |

Lý do cặp lựa chọn: MySQL cho dữ liệu giao dịch quan hệ có ràng buộc (người dùng, scenario, run); MongoDB cho chuỗi thời gian khối lượng lớn và tài liệu GeoJSON; **không** dùng PostgreSQL/PostGIS/TimescaleDB ở MVP (ADR-004, thay thế đề xuất v3) — đánh đổi chấp nhận: truy vấn không gian phức tạp nằm ở `geo_features` (2dsphere) và tiền xử lý trong Python (Shapely/GeoPandas, U); **BM-DB-01** quyết định có cần đổi hay không, kèm ngưỡng ở [13].

#### 3.6.5 Kho artifact và vòng đời dữ liệu · [01 §6.5]

| Khu vực | Đường dẫn | Ghi bởi | Định danh | Bất biến |
|---|---|---|---|---|
| Dataset | `vol_ds/<dataset_id>/{data/*.parquet, manifest.json}` | svc-ingest | `dataset_id` (ULID) + SHA-256 từng tệp | có |
| Scenario snapshot | `vol_scn/<sha256>.json` | svc-api | **content-addressed** | có |
| Run | `vol_art/<run_id>/{manifest.json, checkpoints/, fields/, report/}` | svc-sim | `run_id` (ULID) | có (sau `completed`) |
| Manifest tham số/mô hình | `manifests/{datasets,params,models}/*.json` (git) | người/agent qua PR | tên + hash | có (version) |

Vòng đời dữ liệu: `raw` (nguyên trạng, theo giấy phép) → `interim` (làm sạch, chuẩn đơn vị/CRS/UTC) → `processed` (sẵn sàng cho sim, có hash) → `artifacts` (kết quả run). Mỗi biến đổi ghi (hash đầu vào, phiên bản công cụ, tham số) vào bản ghi dataset (DAT-DST-01) để truy vết ngược KPI → dữ liệu (REQ-N-22). Chính sách lưu giữ/xóa ở [03] và [13].


### 3.7 [C] Event bus: hai bus, phong bì, topology, ngữ nghĩa (nguồn [01 §7])

#### 3.7.1 Hai bus · [01 §7.1]

| Bus | Phạm vi | Công nghệ | Bảo đảm |
|---|---|---|---|
| **Nội bộ** | trong một run của `svc-sim` | hàng đợi trong tiến trình (`MOD-BUS`) | tất định: thứ tự `(sim_time, priority, seq)`; giao theo quy tắc nhìn thấy [01 §3.3]; không mất, không trùng |
| **Ngoại** | giữa các service | Redis Streams (bền) + Pub/Sub (tạm thời) | at-least-once, idempotent, có DLQ (ADR-011) |

#### 3.7.2 Phong bì sự kiện (envelope) · [01 §7.2]

Mọi sự kiện ngoại mang: `event_id` (ULID), `type` (`<domain>.<noun>.<verb>.v1`), `version`, `run_id` (nếu có), `sim_time_s`, `wall_time` (UTC), `producer`, `causation_id`, `correlation_id`, `idempotency_key`, `payload`. Danh mục sự kiện và schema payload: [10] (EVT-*). Payload **PHẢI** mang đơn vị trong tên trường (ví dụ `depth_m`, `flow_pcu_h`).

#### 3.7.3 Topology stream · [01 §7.3]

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

#### 3.7.4 Ngữ nghĩa phân phối · [01 §7.4]

| Chủ đề | Quy tắc |
|---|---|
| Phân phối | at-least-once; consumer **PHẢI** idempotent theo `idempotency_key` (bảng khóa đã xử lý có TTL) |
| Xác nhận | `XACK` **sau** khi tác dụng phụ đã commit; crash trước ACK ⇒ giao lại |
| Thử lại | tối đa 5 lần giao, lùi theo cấp số nhân 1 s → 16 s; quá hạn ⇒ DLQ kèm lý do + `E-*` |
| Thứ tự | bảo đảm theo ID stream; xử lý tuần tự theo `run_id` (khóa theo run); thứ tự **nghiệp vụ** của mô phỏng do bus nội bộ bảo đảm |
| Tiến độ | `run.job.progressed.v1` ≤ 1 sự kiện/s/run |
| Delta WS | gộp lô ≤ 2 Hz; consumer chậm ⇒ bỏ delta cũ, gửi `resync` kèm snapshot |
| Tiến hóa schema | thêm trường tùy chọn trong cùng `v1`; thay đổi phá vỡ ⇒ `v2`, phát kép ≥ 1 phase, TST-CON-04 |


### 3.8 [C] Event bus: stream, phong bì, ngữ nghĩa phân phối, outbox, idempotency (tham số chi tiết) (nguồn [03 §7])

#### 3.8.1 Stream, nhóm tiêu thụ và DLQ · [03 §7.5]

| # | Stream | Producer | Nhóm tiêu thụ → consumer | Họ sự kiện | Tác dụng của consumer |
|---|---|---|---|---|---|
| 1 | `hcos:bus:run` | `svc-api` (qua outbox) và `svc-sim` | `sim-workers` → các worker của `svc-sim`; `api-run-state` → `svc-api` | EVT-RUN-* | `sim-workers`: nhận job và điều khiển; `api-run-state`: cập nhật trạng thái run ở MySQL khi vòng đời đổi hoặc có checkpoint mới |
| 2 | `hcos:bus:scn` | `svc-api` (qua outbox) | `api-audit` → `svc-api` | EVT-SCN-01 | ghi `audit_log` |
| 3 | `hcos:bus:sim` | `svc-sim` | `api-audit` → `svc-api`; `cortex` → `svc-cortex` | EVT-MET-01, EVT-VAL-*, EVT-INT-*, EVT-REP-01, EVT-CRT-* | `api-audit`: ghi nhật ký; `cortex`: nạp tín hiệu cho học và đánh giá |
| 4 | `hcos:bus:ingest` | `svc-ingest` | `api-dset` → `svc-api` | EVT-ING-*, EVT-DSET-01 | tạo bản ghi `datasets` khi nhận EVT-DSET-01 |
| 5 | `hcos:bus:ops` | nhiều service | `ops-alerts` → `svc-api` | cảnh báo vận hành | hiển thị ở API-OPS-01, API-OPS-02 |

Quy tắc dùng chung:

| # | Chủ đề | Quy tắc |
|---|---|---|
| 1 | Tạo nhóm | Mỗi consumer khi khởi động chạy `XGROUP CREATE … $ MKSTREAM` nếu nhóm chưa có (an toàn khi chạy lặp). Nhóm mới bắt đầu từ cuối stream, riêng `sim-workers` và `api-run-state` bắt đầu từ `0` để không mất job đã xếp hàng. |
| 2 | Tên consumer | `<service>-<ULID của tiến trình>`; ULID sinh khi khởi động; không tái dùng sau khi chết. |
| 3 | Bản ghi không thuộc loại mình xử lý | Một stream có nhiều nhóm và nhiều loại sự kiện. Nhóm đọc **mọi** bản ghi, bản ghi có `type` không thuộc bảng xử lý của nhóm thì `XACK` ngay không tác dụng. |
| 4 | Cắt stream | Mọi lần `XADD` kèm `MAXLEN ~ HCOS_BUS_STREAM_MAXLEN_COUNT` (mặc định, tùy chọn tương đương `KEEPREF`). Nếu Redis đã pin hỗ trợ cắt có nhận biết nhóm (`ACKED` ở `XTRIM`, có từ Redis 8.2, **W**, xem EV ở [14]), ưu tiên chạy `XTRIM … MAXLEN ~ N ACKED` định kỳ để không cắt bản ghi chưa được mọi nhóm xác nhận; nếu số bản ghi chưa xác nhận vượt `N` thì việc cắt vẫn dừng ở `N` (**W**). Việc `XADD` có nhận cùng tùy chọn hay không: **U**; VERIFY-BEFORE-USE (kiểm ở P1-BUS-01). |
| 5 | DLQ | `hcos:dlq:<miền>` **không** tự cắt; trường bản ghi ở bảng dưới. Phát lại bằng API-OPS-03 và có `audit_log`. |
| 6 | Độ trễ nhóm (lag) | `XINFO GROUPS` cho `lag` và `pending`; mốc cảnh báo ở doc 13 (MET về độ trễ tiêu thụ). |

Trường của bản ghi DLQ:

| # | Trường | Kiểu | Ý nghĩa |
|---|---|---|---|
| 1 | `source_stream` | chuỗi | stream gốc |
| 2 | `source_id` | chuỗi | ID bản ghi gốc trong stream |
| 3 | `group` | chuỗi | nhóm đã xử lý thất bại |
| 4 | `envelope` | JSON UTF-8 | phong bì gốc, không đổi |
| 5 | `reason` | enum | `deliveries_exceeded`, `schema_invalid`, `poison` |
| 6 | `last_error_code` | chuỗi | mã `E-*` của lần lỗi cuối (nếu có) |
| 7 | `deliveries` | số nguyên | số lần giao đã thử |
| 8 | `failed_at` | thời điểm UTC | lúc chuyển DLQ |

#### 3.8.2 Phong bì và mã hóa bản ghi stream · [03 §7.6]

Mỗi bản ghi stream có đúng **hai** trường: `type` (chuỗi, bằng `type` trong phong bì, để lọc rẻ) và `envelope` (một đối tượng JSON UTF-8). Phong bì theo [01 §7.2]:

| # | Trường | Kiểu | Bắt buộc | Quy tắc |
|---|---|---|---|---|
| 1 | `event_id` | ULID (26 ký tự) | có | duy nhất toàn hệ thống; sinh ở nơi phát; trùng khóa chính `outbox_events.id` khi phát qua outbox |
| 2 | `type` | chuỗi | có | dạng `<miền>.<danh từ>.<động từ>.v1`; phải có trong danh mục EVT-* ở [10] |
| 3 | `version` | số nguyên | có | số trong hậu tố `v<n>` của `type` |
| 4 | `run_id` | ULID | khi có | sự kiện thuộc một run |
| 5 | `sim_time_s` | số thực | khi có | giây mô phỏng; **không** dùng đồng hồ máy |
| 6 | `wall_time` | chuỗi ISO-8601 `Z` | có | UTC, độ phân giải mili giây |
| 7 | `producer` | chuỗi | có | tên service phát |
| 8 | `causation_id` | ULID | khi có | sự kiện hoặc yêu cầu trực tiếp gây ra |
| 9 | `correlation_id` | ULID | có | chuỗi nhân quả cùng một yêu cầu gốc; mặc định bằng `event_id` của sự kiện đầu |
| 10 | `idempotency_key` | chuỗi ≤ 128 | có | khóa chống xử lý lặp ([03 §7.9]); xác định theo nội dung nghiệp vụ, không dùng giá trị ngẫu nhiên mới mỗi lần phát lại |
| 11 | `trace_id`, `traceparent` | chuỗi | khi có | liên kết vết; `traceparent` (55 ký tự theo W3C) là của span `bus.publish`; truyền nguyên vẹn qua bus; vắng thì bên nhận mở vết mới ([03 §11.3] hàng 4) |
| 12 | `payload` | đối tượng | có | theo schema EVT-*; tên trường mang đơn vị (`depth_m`, `flow_pcu_h`); không chứa thông tin cá nhân |

Giới hạn: phong bì ≤ `HCOS_BUS_ENVELOPE_MAX_BYTES` = 65536 byte (**U**; biến đề xuất ở [03 §13.3]), vượt ⇒ producer **không** phát, lưu nội dung lớn ở artifact và đặt tham chiếu `artifact_ref` vào payload. Tiến hóa schema: thêm trường tùy chọn trong cùng `v1`; thay đổi phá vỡ ⇒ `v2` và phát kép ít nhất một pha (TST-CON-04).

#### 3.8.3 Ngữ nghĩa phân phối và vòng tiêu thụ · [03 §7.7]

| # | Chủ đề | Quy tắc | Căn cứ |
|---|---|---|---|
| 1 | Xác nhận | `XACK` **sau** khi tác dụng phụ đã commit; sập trước `XACK` ⇒ giao lại. | [01 §7.4] |
| 2 | Số lần giao | tối đa `HCOS_BUS_MAX_DELIVERIES_COUNT` = 5; quá hạn ⇒ DLQ với `reason=deliveries_exceeded`. | [01 §7.4] |
| 3 | Lùi thử lại | lần thất bại thứ k chờ `HCOS_BUS_RETRY_BACKOFF_S[k]` = 1, 2, 4, 8, 16 s trước khi được giao lại. | [01 §7.4] |
| 4 | Bản ghi mồ côi | bản ghi chờ xác nhận quá `HCOS_BUS_CLAIM_IDLE_MS` = 60000 ms (consumer chết) bị consumer khác nhận bằng `XAUTOCLAIM`. | [01 §7.4] |
| 5 | Bản ghi hỏng | không phân tích được JSON, thiếu trường bắt buộc hoặc `type` ngoài danh mục ⇒ DLQ ngay, `reason=schema_invalid`, không thử lại. | TST-CON-04 |
| 6 | Bản ghi độc | gây lỗi không thể phục hồi (ví dụ vi phạm ràng buộc nghiệp vụ không đổi theo thời gian) ⇒ DLQ ngay, `reason=poison`. | thiết kế mới; **U**; VERIFY-BEFORE-USE |
| 7 | Thứ tự | theo ID stream; xử lý **tuần tự theo `run_id`** (khóa `hcos:lock:run:<run_id>` ở consumer có trạng thái); thứ tự nghiệp vụ mô phỏng do bus nội bộ bảo đảm. | [01 §7.4] |
| 8 | Tiến độ | `run.job.progressed.v1` ≤ 1 sự kiện/giây/run; phát vượt ⇒ producer gộp. | [01 §7.4] |

Vòng tiêu thụ của một consumer (giả mã):

```text
khởi động:
  tạo nhóm nếu chưa có
  chạy song song ba vòng: ĐỌC MỚI, QUÉT THỬ LẠI, NHẬN MỒ CÔI

ĐỌC MỚI:
  lặp:
    lô = XREADGROUP nhóm, tên consumer, COUNT = HCOS_BUS_CONSUMER_BATCH_COUNT,
         BLOCK = HCOS_BUS_CONSUMER_BLOCK_MS, ">"
    với mỗi bản ghi trong lô: XỬ LÝ(bản ghi)

XỬ LÝ(bản ghi):
  nếu type không thuộc bảng xử lý của nhóm: XACK; trở về
  nếu envelope sai schema:              CHUYỂN DLQ(schema_invalid); trở về
  nếu ĐÃ XỬ LÝ(nhóm, idempotency_key):  XACK; trở về            (§7.9)
  thử: chạy tác dụng phụ trong một giao dịch, ghi dấu đã xử lý cùng giao dịch
       XACK
  nếu lỗi tạm thời: giữ nguyên chờ xác nhận (không XACK); ghi nhật ký và đếm metric giao lại
  nếu lỗi không phục hồi: CHUYỂN DLQ(poison)

QUÉT THỬ LẠI (mỗi 1 s):
  danh sách = XPENDING nhóm, IDLE >= 1000 ms, COUNT = lô
  với mỗi mục có (số lần giao n, thời gian nhàn rỗi t):
    nếu n >= HCOS_BUS_MAX_DELIVERIES_COUNT: CHUYỂN DLQ(deliveries_exceeded)
    nếu t >= HCOS_BUS_RETRY_BACKOFF_S[n]: XCLAIM về consumer này; XỬ LÝ(bản ghi)

NHẬN MỒ CÔI (mỗi HCOS_BUS_CLAIM_IDLE_MS):
  XAUTOCLAIM nhóm, min-idle = HCOS_BUS_CLAIM_IDLE_MS; XỬ LÝ từng bản ghi nhận được

CHUYỂN DLQ(lý do):
  XADD hcos:dlq:<miền> với các trường ở §7.5; sau khi XADD thành công mới XACK bản gốc
```

#### 3.8.4 Outbox · [03 §7.8]

Mọi sự kiện bền do `svc-api` phát đi **cùng giao dịch** với thay đổi trạng thái (STD-65): ghi hàng vào `outbox_events` (bảng ở [03 §5.5]), không giao dịch hai pha MySQL–Redis. Một **relay** đọc bảng này và `XADD` vào stream.

| # | Hạng mục | Quy tắc |
|---|---|---|
| 1 | Nơi chạy | tiến trình nền trong `svc-api`; có thể chạy nhiều bản (mọi instance) nhờ khóa hàng, không cần leader. |
| 2 | Chu kỳ | mỗi `HCOS_BUS_OUTBOX_POLL_MS` = 250 ms; nếu lô đầy (`HCOS_BUS_OUTBOX_BATCH_COUNT` = 100) thì lặp ngay không chờ. |
| 3 | Chọn hàng | hàng `published_at` rỗng, **không còn hàng cũ hơn chưa phát cùng `run_id`** (hoặc cùng `stream` khi `run_id` rỗng) để giữ thứ tự theo run; sắp theo `id` tăng dần; khóa `FOR UPDATE SKIP LOCKED` ở mức cô lập `READ COMMITTED` ([03 §5.8]). |
| 4 | Phát | `XADD` vào `stream` của hàng với hai trường ở [03 §7.6]; thành công ⇒ đặt `published_at` = bây giờ; cả lô nằm trong một giao dịch. |
| 5 | Sập giữa chừng | sập sau `XADD` nhưng trước commit ⇒ lô được phát **lại**; bên tiêu thụ chống trùng theo `idempotency_key` ([03 §7.9]). Đây là hành vi **được thiết kế**, không phải lỗi. |
| 6 | Lỗi Redis | `XADD` lỗi ⇒ rollback lô, tăng `attempts`, lùi theo cấp số nhân từ 250 ms tới trần 5000 ms (**U**); `attempts` > 20 ⇒ cảnh báo ALR và giữ nguyên hàng (không bỏ). |
| 7 | Dọn | hàng đã phát được xóa sau `HCOS_RETENTION_RUN_DAYS` ngày hoặc 7 ngày nếu nhỏ hơn (**U**); tiến trình quét lưu giữ giữ khóa `hcos:lock:sweeper`. |
| 8 | Kiểm | TST-INT-04 (không phát trước commit, không mất khi chết giữa commit và phát, phát trùng có khóa idempotency), TST-INT-03 (trùng không áp hai lần), TST-INT-11 (kill Redis giữa lúc relay). |

#### 3.8.5 Idempotency của bên tiêu thụ · [03 §7.9]

Có hai cách; mỗi nhóm chọn **một** và ghi rõ ở bảng:

| # | Cách | Dùng cho | Quy tắc | Căn cứ |
|---|---|---|---|---|
| 1 | Bảng `consumed_events` ở MySQL | `api-run-state`, `api-audit`, `api-dset`, `ops-alerts` (nhóm của `svc-api`) | chèn (`consumer`, `idempotency_key`) **trong cùng giao dịch** với tác dụng phụ; trùng khóa ⇒ coi là đã xử lý ⇒ `XACK` không áp lại; hàng giữ `HCOS_BUS_IDEM_TTL_S` = 7 ngày rồi dọn. | [03 §5.8] mục 7; STD-65 |
| 2 | Dựa vào trạng thái của chính consumer | `sim-workers`, `cortex` | `sim-workers`: nhận job `run.job.queued.v1` chỉ khi `run_id` chưa có thư mục trạng thái của worker; job đang chạy hoặc đã xong ⇒ `XACK` không làm gì. `cortex`: đầu vào học là tín hiệu thêm-vào có khóa `(run_id, tick, loại)`; trùng khóa ⇒ bỏ qua. Khóa phụ `hcos:idem:<nhóm>:<idempotency_key>` được đặt `NX` với TTL **sau** khi tác dụng phụ commit để lọc rẻ lần giao lại. | [01 §7.4]; **U**; VERIFY-BEFORE-USE |

Hệ quả: tác dụng phụ **phải** đủ an toàn khi chạy hai lần trong khoảng giữa commit và dấu đã xử lý (cách 2); đó là lý do mọi tác dụng phụ của `sim-workers` đi qua trạng thái run có chuyển trạng thái hợp lệ (E-API-003 khi trái sơ đồ).


### 3.9 [C] Runtime AI: Cortex, vòng quyết định, LLM adapter, lý thuyết trò chơi (nguồn [01 §10])

#### 3.9.1 Thành phần và ranh giới · [01 §10.1]

| Thành phần | Nơi chạy | Được phép | Không được phép |
|---|---|---|---|
| AI-CORTEX (`MOD-CORTEX`) | `svc-cortex` | đề xuất hành động trong *safe action set*, kèm lý do + bằng chứng | ghi World State; bỏ qua shield; chạy khi `autonomy = off` |
| AI-LLM (`MOD-LLM`) | `svc-cortex` | parse kịch bản NL → JSON (người xác nhận), viết giải thích có gắn nhãn | nằm trong control loop; gọi tool có tác dụng phụ; nhận dữ liệu cá nhân |
| COUNCIL (`MOD-COUNCIL`) | `tools/council` (dev/ops-time) | rà soát thiết kế/PR/chính sách theo 5 vai trò | veto bằng ý kiến — chỉ **Verifier tất định** (tests/invariants) mới có quyền veto |
| AI coding agents | môi trường phát triển | theo [AGENTS_RULES] | chạm đường dẫn ngoài quyền; tự mở rộng phạm vi |

#### 3.9.2 Cortex: bộ điều khiển cổng theo đồ thị · [01 §10.2]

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

#### 3.9.3 Vòng quyết định và tái lập · [01 §10.3]

Mỗi bước đồng bộ sau commit (pos 18), `svc-sim` gọi API-CRT-01 (timeout thiết kế 2 s — U, đo ở BM-SIM-02). Mọi quyết định ghi vào `cortex_decisions` (băm đầu vào, phiên bản mô hình, đầu ra, lý do, tham chiếu bằng chứng) và **id quyết định nằm trong manifest của run**. **Replay** dùng quyết định đã ghi (không gọi lại Cortex) nên không phụ thuộc phiên bản mô hình (ADR-040; TST-DET-01). Timeout/lỗi ⇒ **fallback tất định** (giữ kế hoạch an toàn gần nhất hoặc `no-op`) trong ≤ 1 bước (REQ-N-21).

#### 3.9.4 LLM adapter · [01 §10.4]

Chỉ có hai việc ở runtime: (a) `parse-scenario` (API-CRT-02): văn bản tự nhiên → JSON scenario; đầu ra là **dữ liệu không tin cậy**, đi qua cùng validator như người dùng nhập, và **bắt buộc người xác nhận** trước khi `validate/publish`; (b) *giải thích* kết quả, gắn nhãn AI-generated. Kiểm soát: giới hạn độ dài/ký tự đầu vào, lọc PII, không bí mật trong prompt, không tool-calling có tác dụng phụ, phát hiện prompt-injection trong văn bản kịch bản (TST-AI-05), ưu tiên mô hình cục bộ (ASM-22).

#### 3.9.5 AI Council (dev/ops-time) · [01 §10.5]

| Vai | Nhiệm vụ | Có quyền veto? |
|---|---|---|
| C-PROP (Proposer) | đưa phương án/diff | không |
| C-PHYS (Physicist-critic) | soi công thức, đơn vị, miền hợp lệ | không (chỉ gắn cờ) |
| C-ADV (Adversary) | tìm ca biên/tấn công/phản ví dụ | không |
| C-AUD (Code auditor) | soi theo [CODING_STANDARDS], bảo mật, phụ thuộc | không |
| C-VER (Verifier) | chạy TST/INV/lint **tất định** | **có** — đỏ ⇒ không merge |

#### 3.9.6 Bản đồ lý thuyết trò chơi (vi mô → vĩ mô) · [01 §10.6]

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


### 3.10 [C] Khung gói ngành (Sector Pack Framework) (nguồn [20 §1])

*Gói ngành WTR, PWR-X, TEL, HLT, ECO, SUP, EMG, STR chưa viết (điểm mở, xem §10); khuôn gói, đồ thị phụ thuộc 71 cạnh, thang suy giảm và các mục khác của khung ở [20 §1.3]…[20 §1.13]; kiến trúc logic và hệ động lực ở [01 §3].*

#### 3.10.1 Phạm vi và nguyên tắc · [20 §1.1]

Đô thị là **hệ thống của các hệ thống**. Giao thông ([02 §3]–[02 §6]), thủy văn ([02 §7]) và lưới điện ([02 §9]) đã có mô hình ở [02]. Mở rộng đa ngành (ADR-044…052) thêm các **gói ngành** — mỗi gói là một plug-in mô hình **rút gọn, hiệu chuẩn riêng theo ngành** — ghép với phần còn lại **chỉ qua Thế giới trạng thái** (ADR-015) bằng hai thứ:

1. **mức dịch vụ** $\varphi\in[0,1]$ của từng nút dịch vụ ([20 §1.2]);
2. **đồ thị phụ thuộc có kiểu**: vật lý (P), mạng–điều khiển (C), địa lý (G), logic (L), theo phân loại của Rinaldi, Peerenboom và Kelly (2001) (W; EV-055 — đã xác nhận tồn tại; các công thức trong tài liệu này là của dự án, không trích từ bài báo) ([20 §1.3]).

Không gói nào gọi trực tiếp gói khác; không biến trạng thái nào có hai bên ghi. **Khung SPF** không phải một module mô phỏng (không có slot): nó gồm (a) lược đồ khai báo gói và đồ thị ([20 §1.10]–[20 §1.11]), (b) bộ nạp–kiểm hợp lệ chạy khi nạp kịch bản (đồ thị, manifest, đệm), và (c) các quy tắc kết hợp chung của [20 §1.2]–[20 §1.9], mà mọi gói dùng lại.

Mười gói và khung được chốt: HAZ (thư viện hiểm họa), VUL (tổn thương tài sản), WTR (cấp nước), TEL (viễn thông), PWR-X (điện mở rộng trên nền [02 §9]), HLT (y tế và dịch bệnh), ECO (kinh tế rút gọn), SUP (hàng thiết yếu), EMG (cứu hộ và sơ tán), STR (stress và black swan). Bảng gói (slot, nhịp, pha) ở [20 §1.10].

| # | Nguyên tắc | Nội dung bắt buộc | Thực thi và kiểm |
|---|---|---|---|
| 1 | Ghép chỉ qua Thế giới trạng thái | gói đọc φ và trạng thái đã công bố của gói khác; mỗi biến có đúng một module ghi | INV-04, INV-20; [20 §1.6] |
| 2 | Hiểm họa là bộ sinh cưỡng bức | HAZ chỉ phát cường độ; không ghi trạng thái ngành; chỉ VUL đổi cường độ thành hư hại (ADR-046) | [20 §2], [20 §3] |
| 3 | Hư hại đơn điệu, sửa chữa tường minh | $d_a$ không giảm trừ khi có sự kiện sửa chữa được ghi nhật ký (INV-18) | [20 §3] |
| 4 | Bảo toàn theo ngành | thủy lực (INV-15), tồn kho (INV-16), ngăn dân cư và người (INV-17) | [02 §13.8] |
| 5 | Thứ tự slot thập phân | đọc cùng bước chỉ từ slot nhỏ hơn; phản hồi từ slot lớn hơn trễ một bước (ADR-045, ADR-041) | [20 §1.3], [20 §1.6] |
| 6 | Đa nhịp có thống kê cửa sổ | nhịp ngành là bội nguyên của 60 s (ADR-051); đọc chéo nhịp bằng thống kê cửa sổ | [20 §1.8] |
| 7 | Tất định và tái lập | một run là một worker tất định (ADR-042); ngẫu nhiên là hàm thuần của khóa | [20 §1.7] |
| 8 | Không mặc định thầm lặng | thiếu dữ liệu không bao giờ thành φ = 1; thang suy giảm L0–L3 | [20 §1.12] |
| 9 | Trung thực về bất định | black swan là STRESS, không phải dự báo (ADR-047, NB-18); kinh tế chỉ tư vấn (ADR-048, NB-15); giá trị U gắn cờ | [20 §10], [20 §1.13] |
| 10 | Dữ liệu hạ tầng trọng yếu và lưỡng dụng | chỉ dữ liệu tổng hợp hoặc nguồn mở; kết quả lỗ hổng chỉ ROLE-PLANNER trở lên (ADR-050, NB-17) | AGENTS_RULES |

**Vị trí trong kiến trúc.** Tầng T2-SP; pha P11 (lõi ngành: SPF, HAZ, VUL, PWR-X, WTR, TEL), P12 (xã hội và kinh tế: HLT, ECO, SUP, EMG), P13 (sự kiện kép và black swan: STR); cổng G5 đóng ở cuối P13.

#### 3.10.2 Mức dịch vụ φ và tổng hợp · [20 §1.2]

**Định nghĩa.** *Nút dịch vụ* $v$ là một điểm cung cấp hoặc tiêu thụ dịch vụ gắn với một thực thể không gian (trạm hạ áp, vùng đo nước DMA, ô phủ sóng, bệnh viện, khu dân cư…). Gọi $r_v(t)\ge0$ là tốc độ **yêu cầu** ở mức dịch vụ đầy đủ và $x_v(t)\ge0$ là tốc độ **thực cấp**. Mức dịch vụ trung bình trong bước $[t_k,t_k+\Delta]$:

$$\varphi_v(k)=\frac{\int_{t_k}^{t_k+\Delta}x_v\,dt}{\int_{t_k}^{t_k+\Delta}r_v\,dt}\in[0,1],\qquad \varphi_v(k)=1\ \text{nếu mẫu số}=0\ (\text{ghi cờ}\ \texttt{no\_demand}).$$

Quy tắc: (i) $\varphi_v$ do **module sở hữu** nút ghi (một người ghi); (ii) $\varphi_v\in[0,1]$ với dung sai $\epsilon_\varphi=10^{-12}$ và **không bị cắt** để che lỗi — vượt biên ⇒ E-VAL-002 (INV-18); (iii) ngoài giá trị trung bình bước, mỗi nút công bố **thống kê cửa sổ** (trung bình, nhỏ nhất) cho bộ đọc chậm ([20 §1.8]); (iv) “không có nhu cầu” là một cờ, không phải bằng chứng của dịch vụ tốt.

| Gói | Nút dịch vụ | $\varphi$ là | Mẫu số | Chi tiết |
|---|---|---|---|---|
| PWR | trạm hạ áp hoặc phát tuyến nuôi một cụm phụ tải | năng lượng cấp / năng lượng yêu cầu trong bước | kWh yêu cầu (đã nhân hệ số ưu tiên) | [02 §9], [20 §5] |
| WTR | nút nhu cầu (vùng đo DMA) | lưu lượng thực cấp / lưu lượng yêu cầu (nhu cầu phụ thuộc áp) | m³ yêu cầu | [20 §4] |
| TEL | ô phủ sóng | tỉ lệ yêu cầu được phục vụ = độ phủ × (1 − xác suất chặn) | yêu cầu mỗi giờ | [20 §5] |
| HLT | cơ sở y tế hoặc khu vực | tỉ lệ ca đến được tiếp nhận (không bị chặn hoặc từ chối) | ca mỗi giờ | [20 §6] |
| EMG | vùng phủ cứu hộ | tỉ lệ yêu cầu được phản hồi trong ngưỡng thời gian | yêu cầu | [20 §9] |
| SUP | nút nhu cầu hàng thiết yếu (nhóm hàng × khu) | lượng giao / lượng cần | đơn vị hàng | [20 §8] |
| ECO | ngành kinh tế $s$ | $1-q_s$, với $q_s$ là mức bất khả vận hành (INV-19) | sản lượng danh định | [20 §7] |
| VUL | tài sản $a$ | cờ hoạt động $f_a=F(d_a)$ (INV-18) | không có (trạng thái, không phải dòng) | [20 §3] |
| IMP, NET | cạnh đường, ga, tín hiệu | hệ số năng lực $\varphi_q$ và hệ số tốc độ $\varphi_v$ | năng lực danh định | [02 §8] |
| HAZ | — | không có φ: chỉ phát cường độ cưỡng bức | — | [20 §2] |

**Tổng hợp trên tập nút $\mathcal V$** (trọng số $D_v$ = nhu cầu danh định của nút):

$$\Phi=\frac{\sum_v D_v\varphi_v}{\sum_v D_v},\qquad \varphi^{\min}=\min_v\varphi_v,\qquad S_{0.95}=\frac{\lvert\{v:\varphi_v\ge0.95\}\rvert}{\lvert\mathcal V\rvert},\qquad J=\frac{\bigl(\sum_v\varphi_v\bigr)^2}{n\sum_v\varphi_v^2}.$$

$\Phi$ là mức dịch vụ có trọng số nhu cầu; $\varphi^{\min}$ (min-share) và $S_{0.95}$ cho biết **nút tệ nhất** và **tỉ lệ nút đạt chuẩn**; $J$ là chỉ số Jain về công bằng. **Luôn báo $\Phi$ cùng với $\varphi^{\min}$ và $J$** (ADR-049): trung bình che mất nút bị bỏ rơi. Ví dụ (C): $D=(5,3,2)$, $\varphi=(0.9,0.5,0)$ cho $\Phi=0.6000$, $\varphi^{\min}=0$, $S_{0.95}=0$, $J=0.6164$ — trung bình trông “vừa phải” trong khi một nút hoàn toàn mất dịch vụ.

**Sàn dịch vụ.** Mỗi ngành $s$ có sàn $\varphi_{\mathrm{floor},s}$ (bảng tham số ngành `DAT-PRM-17…26`) mà Cortex coi là **ràng buộc cứng** của lớp chắn an toàn (ADR-052); vi phạm sàn là sự kiện báo cáo, không phải điều chỉnh âm thầm. Chỉ số tổng hợp đa ngành $P_{\mathrm{comp}}=\sum_s w_s\varphi_s$ với trọng số chính sách $w_s$ định nghĩa ở [02 §15].


### 3.11 [B+C] Chế độ lỗi, thời hạn, thử lại, ngắt mạch

Phần này viết cho City OS (nhiều service, bus, dữ liệu). Với `btl-api`: mất MongoDB ⇒ `/readyz` trả 503, mọi điểm cuối cần CSDL trả 503 `SERVICE_UNAVAILABLE`; không có hàng đợi nên không có chế độ lỗi nào khác ngoài quá tải (429) và hết bộ nhớ (container có `mem_limit`).

#### 3.11.1 [C] Chế độ lỗi và suy giảm có kiểm soát (kiến trúc) (nguồn [01 §11.3])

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


#### 3.11.2 [C] Thử lại, backoff, ngắt mạch (tham số) (nguồn [03 §9])

*Bảng thời hạn (timeout) theo từng cuộc gọi ở [03 §9.3].*

**Thử lại, backoff và idempotency** · [03 §9.4]

**Công thức nghỉ** · [03 §9.4.1]

Mọi lần thử lại dùng **nghỉ lũy thừa có nhiễu toàn phần** (full jitter; **T**, mô tả ở bài "Exponential Backoff And Jitter" của AWS Architecture Blog):

$$\text{nghỉ}_a=\mathrm{U}\!\big(0,\ \min(\mathrm{cap},\ \mathrm{base}\cdot 2^{\,a-1})\big),\qquad a=1,2,\dots$$

với $a$ là số lần đã thất bại, $\mathrm{U}(0,x)$ phân phối đều trên $[0,x]$. Nhiễu bắt buộc để nhiều bản không thử lại cùng lúc. Tiêu đề `Retry-After` của đối tác, nếu có và ≤ trần nghỉ, **thay** giá trị tính được.

**Chính sách theo chặng** · [03 §9.4.2]

| # | Chặng | Thử lại khi | Không thử lại khi | Số lần gọi tối đa | Nghỉ | Điều kiện an toàn |
|---|---|---|---|---|---|---|
| 1 | Trình duyệt (RTK Query) → `svc-api` | GET: lỗi mạng, 502, 503, 504; 429 sau `Retry-After` (tối đa 1 lần) | mọi 4xx khác; POST không có `Idempotency-Key`; đăng nhập | 3 | base 500 ms, cap 4000 ms (**U**) | POST chỉ khi có `Idempotency-Key`; làm mới token theo single-flight ([03 §8.2]) |
| 2 | `svc-api` → `svc-sim`, `svc-ingest`, `svc-cortex` | lỗi nối, quá hạn mỗi lần, 502, 503, 504 | mọi 4xx; lỗi nghiệp vụ (422) | `HCOS_API_UPSTREAM_ATTEMPTS_COUNT` = 2 (mới) | base `HCOS_API_UPSTREAM_BACKOFF_BASE_MS` = 500; cap `HCOS_API_UPSTREAM_BACKOFF_CAP_MS` = 2000 (mới, **U**) | GET, hoặc POST có `Idempotency-Key`; **chỉ** khi `còn_lại ≥ timeout_i + nghỉ + biên` ([03 §9.3.2]); bên nhận lưu khóa idempotency ([03 §7.12]) |
| 3 | `svc-api` → MySQL | bế tắc 1213: chạy lại **cả giao dịch**; hết thời gian chờ khóa 1205: một lần thêm | 1062, 3819, 1452; lệnh ghi không idempotent sau lỗi nối | 3; 2 | 10 đến 50 ms ngẫu nhiên (**U**) | [03 §5.7] |
| 4 | `svc-api` → MongoDB | do trình điều khiển: đọc và ghi có thể thử lại **một** lần (retryable reads và writes, **T**) | lỗi xác thực, lỗi lược đồ, lỗi trùng khóa | 2 | do trình điều khiển | `retryWrites` bật (tập bản sao `rs0`); lô nạp idempotent theo `(run_id, chunk_seq)` ([03 §6]) |
| 5 | `svc-api` → Redis | kết nối lại tự động; lệnh **idempotent** thử lại một lần | `INCR`, `XADD` không có khóa idempotency | 2 | base 50 ms, cap 2000 ms (**U**) | phát sự kiện đi qua outbox có `idempotency_key` ([03 §7.8]) |
| 6 | Consumer bus | theo [03 §7.7]: giao tối đa `HCOS_BUS_MAX_DELIVERIES_COUNT` = 5 lần rồi DLQ | – | 5 | `HCOS_BUS_RETRY_BACKOFF_S` = 1, 2, 4, 8, 16 s (cố định, không nhiễu) | `consumed_events` hoặc xử lý theo trạng thái ([03 §7.9]) |
| 7 | `svc-ingest` → nguồn ngoài | quá hạn, lỗi nối, 408, 429, 5xx | 4xx khác; E-ING-003, E-ING-004, E-ING-005, E-ING-007 | `HCOS_ING_RETRY_MAX_COUNT` = 5 | base `HCOS_ING_RETRY_BASE_MS` = 1000; cap `HCOS_ING_RETRY_CAP_MS` = 60000 (mới, **U**) | mỗi lần thử vẫn qua đủ cổng SSRF [03 §8.10]; `dedupe_keys` chống nạp trùng |
| 8 | `svc-sim` → `svc-cortex` | không | – | 1 | – | hết hạn ⇒ dự phòng tất định ≤ 1 bước ([03 §9.5]) |
| 9 | `svc-cortex` → LLM | không tự thử lại | – | 1 | – | tốn chi phí và thời gian; lỗi ⇒ E-API-008 ở route gọi |
| 10 | `svc-sim` → Redis (phát sự kiện) | spool cục bộ rồi xả theo thứ tự `event_id` | – | – | – | tối đa `HCOS_SIM_SPOOL_MAX_S` giây ([03 §7.11]) |

**Khóa idempotency ở API** · [03 §9.4.3]

Nguồn quy tắc: [01 §8.1] và STD-71; bảng và giao dịch ở [03 §5.5] và [03 §5.8].

| # | Hạng mục | Quy tắc |
|---|---|---|
| 1 | Áp dụng cho | POST **tạo mới** scenario, run, calibration, ingest job; thiếu hoặc sai dạng ⇒ 400 E-API-001 |
| 2 | Dạng khóa | 16 đến 128 ký tự thuộc `[A-Za-z0-9_-]` (**U**; khớp cột `idem_key` `VARCHAR(128)`); khuyến nghị UUID v4 hoặc ULID sinh ở client **một lần cho mỗi ý định** |
| 3 | Phạm vi | bộ ba (người dùng, `<METHOD> <mẫu route>`, khóa); khóa của người khác không va chạm |
| 4 | Băm yêu cầu | SHA-256 dạng thập lục phân chữ thường của chuỗi `METHOD`, xuống dòng, mẫu route, xuống dòng, **JSON chuẩn hóa theo RFC 8785** (**W**) của thân; không gồm tiêu đề |
| 5 | Nơi lưu và thời hạn | bảng `idempotency_keys` ở MySQL, ghi cùng giao dịch với tác dụng phụ; sống `HCOS_API_IDEMPOTENCY_TTL_S` = 86400 s; dọn theo [03 §10] |
| 6 | Cùng khóa, cùng băm, `done` | phát lại `response_status` đã lưu, dựng thân **từ `resource_id`** (biểu diễn hiện tại của tài nguyên, không lưu nguyên thân) và thêm tiêu đề `Idempotency-Replayed: true` |
| 7 | Cùng khóa, cùng băm, `in_progress` | chờ tối đa 5000 ms rồi trả 409 E-API-003 ([03 §5.8] hàng 4) |
| 8 | Cùng khóa, băm khác | 422 E-API-004 |
| 9 | Phản hồi nào được lưu | **chỉ** 2xx (gồm 202); mọi lỗi (4xx, 5xx, 429, 504) ⇒ giải phóng khóa để client thử lại với cùng khóa |
| 10 | Ngoài API | khóa của consumer bus là `idempotency_key` của phong bì ([03 §7.9]), **không** lẫn với khóa ở bảng này |
| 11 | Nhãn | tên tiêu đề `Idempotency-Key` theo bản thảo IETF `draft-ietf-httpapi-idempotency-key-header` (**T**; bản thảo, **VERIFY-BEFORE-USE** ở P1-API-01); `Idempotency-Replayed` là tiêu đề riêng của hệ này (**U**) |

**Ngắt mạch và suy giảm có kiểm soát** · [03 §9.5]

**Các ngắt mạch** · [03 §9.5.1]

| # | Bên gọi → đích | Cửa sổ | Điều kiện mở | Thời gian mở | Thăm dò (nửa mở) | Tính là lỗi | Khi mở |
|---|---|---|---|---|---|---|---|
| 1 | `svc-api` → `svc-sim` | `HCOS_API_CIRCUIT_WINDOW_S` = 30 s (mới) | tỉ lệ lỗi ≥ `HCOS_API_CIRCUIT_ERROR_RATIO` = 0,5 **và** ≥ `HCOS_API_CIRCUIT_MIN_CALLS_COUNT` = 20 lời gọi trong cửa sổ | `HCOS_API_CIRCUIT_OPEN_S` = 30 s | `HCOS_API_CIRCUIT_PROBE_COUNT` = 3 lời gọi | lỗi nối, quá hạn, 5xx | 503 E-API-008 ngay, không gọi; `Retry-After` = thời gian mở còn lại |
| 2 | `svc-api` → `svc-ingest` | như hàng 1 | như hàng 1 | như hàng 1 | như hàng 1 | như hàng 1 | 503 E-ING-001 |
| 3 | `svc-api` → `svc-cortex` | như hàng 1 | như hàng 1 | như hàng 1 | như hàng 1 | như hàng 1 | 503 E-API-008 |
| 4 | `svc-sim` → `svc-cortex` | đếm **liên tiếp** | `HCOS_SIM_CORTEX_BREAKER_FAILURES_COUNT` = 3 lần lỗi liên tiếp (mới) | `HCOS_SIM_CORTEX_BREAKER_OPEN_S` = 30 s (mới) | một bước | quá hạn, lỗi nối, 5xx | **không gọi**: dự phòng tất định ≤ 1 bước, ghi EVT-CRT-03; mô phỏng không dừng |
| 5 | MySQL, MongoDB, Redis | – | **không** có ngắt mạch ứng dụng | – | – | – | pool, timeout và `readyz` ([03 §4.8]) đã đủ; ngắt mạch sẽ che sự cố hạ tầng cần báo động (**T**) |

Tất cả giá trị cột 2 đến 4 là **U**; VERIFY-BEFORE-USE ở BM-API-01 và TST-INT-11.

```
          tỉ lệ lỗi ≥ ngưỡng (đủ số lời gọi tối thiểu)
 ĐÓNG ───────────────────────────────────────────────▶ MỞ
   ▲                                                    │ hết HCOS_API_CIRCUIT_OPEN_S
   │                                                    ▼
   │   đủ PROBE_COUNT thăm dò thành công          NỬA MỞ ── một thăm dò lỗi ──▶ MỞ
   └────────────────────────────────────────────────────┘
```

| # | Quy tắc | Nội dung |
|---|---|---|
| 1 | Trạng thái theo bản | mỗi bản `svc-api` giữ trạng thái **riêng**, không chia sẻ qua Redis (đơn giản, không thêm phụ thuộc; **U**) |
| 2 | Cửa sổ | 30 thùng một giây; thùng hết hạn bị bỏ |
| 3 | Nửa mở | cho qua tối đa `HCOS_API_CIRCUIT_PROBE_COUNT` lời gọi đồng thời, các lời gọi khác bị từ chối như khi mở |
| 4 | Không tính là lỗi | mọi 4xx và lỗi nghiệp vụ (E-SIM-*, E-DAT-* trả từ phía sau); chỉ lỗi hạ tầng |
| 5 | Chuyển trạng thái | ghi log `warn` một lần mỗi lần chuyển và tăng bộ đếm theo `đích` và `trạng thái` (tên ở [03 §11]) |
| 6 | Tất định của mô phỏng | trạng thái ngắt mạch là sự kiện **vận hành**, không phải trạng thái mô phỏng; mỗi bước chạy ở chế độ dự phòng đều ghi EVT-CRT-03 ([01 §11.3]) |

**Suy giảm theo phụ thuộc ở mức API** · [03 §9.5.2]

Bổ sung cho bảng chế độ lỗi của [01 §11.3] (mỗi hàng là một ca của TST-INT-11). `readyz` của `svc-api` chỉ đỏ khi MySQL, MongoDB hoặc Redis hỏng hoặc không nạp được khóa ký JWT ([03 §4.8]); mất `svc-sim`, `svc-ingest`, `svc-cortex` **không** làm API đỏ.

| # | Phụ thuộc hỏng | `readyz` của `svc-api` | Route bị ảnh hưởng và phản hồi | Vẫn hoạt động | Phục hồi |
|---|---|---|---|---|---|
| 1 | Redis | đỏ | đăng ký, đăng nhập, làm mới (lớp L1) và tạo run (L3): 503 E-API-008; WebSocket: từ chối bắt tay mới, kết nối cũ bị đóng ([03 §7.13]); L2 dùng bộ đếm trong bộ nhớ | đọc bằng access JWT còn hạn (kết quả từ Mongo và artifact); `svc-sim` đang chạy **tiếp tục** với spool ≤ `HCOS_SIM_SPOOL_MAX_S` ([03 §7.11]) | Redis lên ⇒ xả spool; consumer đuổi kịp |
| 2 | MySQL | đỏ | đăng nhập, đăng ký, mọi POST tạo và PATCH: 503 E-API-008 | GET kết quả từ Mongo bằng JWT còn hạn; consumer `api-run-state` không ack nên sự kiện ở lại Redis | MySQL lên ⇒ consumer đuổi kịp (at-least-once) |
| 3 | MongoDB | đỏ | truy vấn chuỗi thời gian và kết quả: 503 E-API-008 | tạo run; kết quả vẫn ghi vào artifact (nguồn sự thật); run mang cờ `degraded` | job reindex theo `(run_id, chunk_seq)` ([03 §6]) |
| 4 | `svc-sim` | không đổi | tạo run, phát lại, điều khiển run: 503 E-API-008 | đăng nhập, đọc run và kết quả cũ | tự phục hồi; run chờ requeue theo E-SIM-013 |
| 5 | `svc-ingest` | không đổi | API-ING-01…04: 503 E-ING-001 | mọi run (dữ liệu `vol_ds` chỉ-đọc, đã băm) | chạy lại job; `dedupe_keys` chống nạp trùng |
| 6 | `svc-cortex` | không đổi | API-CRT-02, API-CRT-03, API-SCN-08: 503 E-API-008; 501 E-API-010 nếu tính năng tắt | mô phỏng chạy với dự phòng tất định; soạn kịch bản thủ công | tự phục hồi khi Cortex trả lời |
| 7 | LLM | không đổi | API-SCN-08: 503 E-API-008 | soạn kịch bản thủ công | – |


### 3.12 [C] Hiệu năng và ngân sách

Ngân sách hiệu năng, mô hình tải và đường mở rộng của City OS ở [01 §12]; điều kiện đo trên máy tham chiếu ở [PLAN §3.2] (cổng G1) và hồ sơ benchmark ở [09 §7]. Với `btl-api`: mục tiêu đo bằng `npm run bench:bcrypt` và thời gian phản hồi ở [21 §12].

### 3.13 [B+C] Cờ tính năng, phiên bản hóa, tất định

#### 3.13.1 [C] Cờ tính năng, phiên bản hóa, tất định số học (nguồn [01 §11])

**Cờ tính năng (feature flags)** · [01 §11.5]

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

**Phiên bản hóa và tương thích** · [01 §11.6]

| Đối tượng | Quy tắc |
|---|---|
| HTTP API | tiền tố `/api/v1`; chỉ **thêm** trường tùy chọn/endpoint mới trong v1; thay đổi phá vỡ ⇒ `/api/v2` song song tối thiểu một chu kỳ phát hành; client bỏ qua trường lạ |
| Sự kiện | hậu tố `.v1` trong tên; consumer **bỏ qua** trường lạ; đổi nghĩa/trường bắt buộc ⇒ `.v2` và chạy song song |
| Hợp đồng module | semver trong từng hợp đồng ([10]); không khớp ⇒ E-SIM-011 lúc khởi động run; tập hợp đồng gắn nhãn `CV-n` |
| Lược đồ DB | Prisma Migrate (`hcos_core`), migration Sequelize (`hcos_ingest`); mẫu *expand → migrate → contract*; mọi migration có test up/down (TST-CON-06); **cấm** sửa migration đã áp dụng |
| Scenario | trường `schema_version`; bản đã publish **bất biến**; đọc bản cũ qua bộ chuyển đổi có test; không sửa tại chỗ |
| Dữ liệu / mô hình | định danh theo `DST` + hash; bộ tham số hiệu chuẩn có phiên bản và gắn vào manifest |
| Tài liệu | semver tài liệu; thay đổi ID/ý nghĩa ⇒ cập nhật [14] + chạy `id-lint` (TST-DOC-01) |

**Tất định số học và tái lập** · [01 §11.7]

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


### 3.14 [B+C] Đường nâng cấp từ B lên C

Mục tiêu: sản phẩm BTL **không bị bỏ đi** khi City OS lớn lên. Cách làm: giữ hợp đồng ngoài, đổi phần ruột từng bước nhỏ (kiểu "bóp dần" strangler, **T**). Toàn bộ bảng dưới là **đề xuất (U)**, làm sau cổng G4 của PLAN khi P9 (phản ánh của công dân) bắt đầu ([21 §3.3]).

```text
 BƯỚC 0           BƯỚC 1                   BƯỚC 2                    BƯỚC 3                       BƯỚC 4 (chỉ khi cần)
 B độc lập        B chạy cạnh C            danh tính chung           phản ánh vào mô phỏng        hợp nhất mã
 ─────────        ──────────────           ──────────────            ─────────────────────        ───────────────
 btl-web          compose: profile "btl"   users → MySQL Argon2id    reports → citizen_reports    mô-đun B → module
 btl-api          btl-mongo riêng          JWT của svc-api (ES256,   (ô 100 m, has_consent,       NestJS của svc-api
 Mongo hcos_btl   hoặc Mongo của C         JWKS); btl-api kiểm       TTL 90 ngày); svc-sim đọc    (cần ADR mới)
                                           bằng JWKS                 qua svc-api
```

| # | Bước | Thay đổi | Giữ nguyên | Điều kiện bắt đầu | Kiểm "xong" |
|---|---|---|---|---|---|
| 0 | B độc lập | – | toàn bộ | nộp BTL, cổng G-F (§8.3) | gói nộp đủ |
| 1 | chạy cạnh | thêm `profiles: ["btl"]` cho bốn dịch vụ của `compose.btl.yaml` khi hợp nhất vào Compose của City OS ([21 §9.3]); `btl-mongo` giữ riêng, hoặc dùng Mongo của City OS với người dùng riêng `btl` chỉ có `readWrite` trên `hcos_btl` | API, dữ liệu, giao diện, cổng 4200 và 3200 | cổng G4 của PLAN | `docker compose --profile btl up` khỏe; cổng không trùng ([21 §9.2]) |
| 2 | danh tính chung | chuyển `users` sang `hcos_core.users`: tập lệnh chuyển; băm lại bằng Argon2id ở lần đăng nhập đầu nhờ trường `passwordAlg`; `btl-api` chấp nhận access JWT ES256 của `svc-api` qua JWKS thay cho HS256 | các tuyến, phong bì dữ liệu | bước 1 xong; P9 bắt đầu | đăng nhập một lần dùng được ở cả hai API |
| 3 | phản ánh vào mô phỏng | `reports` → `citizen_reports` ([03 §6.4]): `hasConsent` → `has_consent`; bỏ `addressText`; thêm `location` làm tròn ô 100 m; TTL 90 ngày | giao diện công dân | bước 2 xong | bản ghi chuyển đúng, kiểm riêng tư đạt ([01 §11.2]) |
| 4 | hợp nhất mã (tùy chọn) | viết lại mô-đun B thành module NestJS của `svc-api`; `comments`, `votes`, `refresh_tokens` không có tương đương trong City OS nên cần ADR mới | hợp đồng API | có nhu cầu thật | ADR được duyệt; bộ test B (BT01–BT65) chạy lại đạt |

Khác biệt kỹ thuật phải xử lý khi đi từ B sang C:

| # | Khía cạnh | Tầng B | Tầng C | Hành động |
|---|---|---|---|---|
| 1 | khung web | Express 5.3 | NestJS 12.1 (`svc-api`), Express 5.3 (`svc-ingest`) | giữ B như service riêng, hoặc chuyển controller thành module |
| 2 | CSDL | MongoDB (Mongoose) | MySQL 8.4 cho lõi nghiệp vụ; MongoDB cho chuỗi thời gian; Redis cho bus | chuyển `users` sang MySQL (bước 2) |
| 3 | khóa chính | `ObjectId` 24 ký tự hex | UUID v7 `CHAR(36)` hoặc ULID `CHAR(26)` ([03 §5.4] hàng 1–2) | thêm cột `legacy_id` trong tập lệnh chuyển (**U**) |
| 4 | mật khẩu | bcryptjs, hệ số 10 | Argon2id | băm lại ở lần đăng nhập đầu |
| 5 | JWT | HS256 (`jose`), một khóa chung | ES256, JWKS, cookie HttpOnly và `X-CSRF-Token` cho trình duyệt | đổi thuật toán; trình duyệt chuyển sang cookie HttpOnly (giao diện đổi theo) |
| 6 | lỗi | `{error:{code,message,details,requestId}}`, mã chữ hoa | problem+json (RFC 9457), mã `E-*` | bảng ánh xạ dưới đây |
| 7 | phân trang | `page` và `limit` (1–50) | cursor `?cursor=&limit=` (mặc định 50, tối đa 200) | đổi hợp đồng danh sách; giao diện đổi theo |
| 8 | idempotency | không có | `Idempotency-Key` bắt buộc cho POST tạo mới | thêm tiêu đề ở RP1, CM2 |
| 9 | giới hạn tốc độ | bộ nhớ tiến trình | kho đếm chung (Redis, [03 §9.2]) | đổi kho đếm |
| 10 | quan sát | nhật ký pino | OpenTelemetry, Prometheus, Grafana | thêm theo [03 §11] |

Ánh xạ mã lỗi B → C (đề xuất, **U**: kiểm lại với [03 §9.1.3] khi làm):

| # | Mã tầng B (HTTP) | Mã tầng C (HTTP) | Ghi chú |
|---|---|---|---|
| 1 | `BAD_REQUEST`, `INVALID_ID` (400) | `E-API-001` invalid-request (400) | |
| 2 | `VALIDATION_FAILED` (422) | `E-API-001` (400) | **đổi mã trạng thái** 422 → 400; `details` thành `errors[]` |
| 3 | `UNAUTHENTICATED`, `TOKEN_EXPIRED`, `REFRESH_INVALID` (401) | `E-AUTH-002` unauthenticated (401) | |
| 4 | `INVALID_CREDENTIALS` (401) | `E-AUTH-001` invalid-credentials (401) | |
| 5 | `ACCOUNT_LOCKED` (403) | `E-AUTH-001` (401) | C trả **cùng mã** cho tài khoản vô hiệu để chống dò ([03 §9.1.3]) |
| 6 | `REFRESH_REUSED` (401) | `E-AUTH-004` refresh-reuse (401) | |
| 7 | `FORBIDDEN`, `NOT_OWNER` (403) | `E-AUTH-003` forbidden (403) | |
| 8 | `LAST_ADMIN` (409) | `E-AUTH-005` role-change-denied (403) | **U**: xác nhận điều kiện ở [03 §9.1.3] |
| 9 | `NOT_FOUND` (404) | `E-API-002` not-found (404) | |
| 10 | `DUPLICATE_KEY`, `IN_USE`, `HAS_ACTIVITY`, `INVALID_STATE`, `INVALID_TRANSITION` (409) | `E-API-003` state-conflict (409) | |
| 11 | `PAYLOAD_TOO_LARGE` (413) | `E-API-005` payload-too-large (413) | |
| 12 | `UNSUPPORTED_MEDIA_TYPE` (415) | `E-API-007` unsupported-media-type (415) | |
| 13 | `RATE_LIMITED` (429) | `E-API-006` rate-limited (429) | |
| 14 | `SERVICE_UNAVAILABLE` (503) | `E-API-008` dependency-unavailable (503) | |
| 15 | `INTERNAL` (500) | mã lỗi hệ thống của [03 §9.1.3] | **U**: chọn mã khi làm |

#### 3.14.1 [B+C] Đường nâng cấp theo hồ sơ BTL (nguyên văn) (nguồn [21 §3.3])

Chỉ là **đề xuất** (**U**); làm sau cổng G4 của [PLAN] khi P9 (citizen report) bắt đầu.

| # | Thành phần hồ sơ BTL | Đích trong City OS | Cách chuyển | Chi phí |
|---|---|---|---|---|
| 1 | `users` (Mongo, bcrypt) | `hcos_core.users` (MySQL, Argon2id; [03 §5]) | tập lệnh chuyển; băm lại Argon2id ở lần đăng nhập đầu nhờ trường `passwordAlg` | trung bình |
| 2 | `reports` | `citizen_reports` ([03 §6.4]; có `has_consent`, vị trí làm tròn, TTL 90 ngày) | ánh xạ trường: `hasConsent` → `has_consent`; `addressText` bỏ; thêm `location` làm tròn ô 100 m | trung bình |
| 3 | `areas` | lớp `district` của `geo_features` ([08]) | nạp theo mã khu vực | thấp |
| 4 | `categories` | danh mục sự cố ở [08] | nạp một lần | thấp |
| 5 | `comments`, `votes`, `refresh_tokens` | không có tương đương | giữ ở một service dân sự riêng hoặc hợp nhất vào `svc-api` (cần ADR mới) | cao nếu hợp nhất |
| 6 | `apps/btl-web` | một app "Công dân" trong OS shell hoặc app riêng | tách `features/*` thành gói dùng chung | trung bình |
| 7 | `services/btl-api` | service dân sự Express hoặc mô-đun của `svc-api` | giữ nguyên nếu tách; viết lại bằng NestJS nếu hợp nhất | cao nếu hợp nhất |


## 4. Thiết kế dữ liệu

Chương này trả lời: **dữ liệu nằm ở đâu, hình dạng gì, ràng buộc gì, giữ bao lâu**. Tầng B chỉ có một kho (MongoDB, 7 collection). Tầng C có bốn kho, mỗi kho một việc.

### 4.1 [B+C] Nguyên tắc dữ liệu

| # | Nguyên tắc | Tầng B | Tầng C |
|---|---|---|---|
| 1 | kho dữ liệu | MongoDB 8.0 đơn nút, CSDL `hcos_btl` | MySQL 8.4 (`hcos_core`, `hcos_ingest`), MongoDB 8.0 rs0 (`hcos_ts`), Redis 8.10, artifact trên volume |
| 2 | một chủ ghi | mỗi collection do mô-đun của một lát cắt ghi (bảng ở §3.2) | mỗi trường World State có một chủ ghi ([01 §6.1]); mỗi kho có **một ORM** ([01 §6.4]) |
| 3 | khóa chính | `ObjectId`, ra JSON là chuỗi 24 ký tự hex ở trường `id` | UUID v7 `CHAR(36)` hoặc ULID `CHAR(26)` ([03 §5.4]) |
| 4 | thời gian | `Date` UTC; hiển thị theo múi giờ trình duyệt | `DATETIME(3)` UTC; JSON ISO 8601 `Z` |
| 5 | ràng buộc | `strict: true`, chỉ mục duy nhất, zod ở biên | `NOT NULL`, `CHECK`, khóa ngoại; tên ràng buộc `ix_`, `ux_`, `fk_`, `ck_` ([03 §5.4] hàng 12) |
| 6 | giao dịch | **không dùng** (đơn nút) | giao dịch ngắn ở MySQL ([03 §5.8]); Redis và Mongo dùng nạp lô idempotent và outbox |
| 7 | chuyển đổi lược đồ | chỉ mục bằng `npm run db:indexes`; không có migration | migration có phiên bản ([03 §5.9]) |
| 8 | dữ liệu cá nhân | `email`, `fullName`, `phone` của `users`; không lưu mật khẩu rõ | vị trí làm tròn ô 100 m, `has_consent`, TTL 90 ngày ([01 §11.2]) |

### 4.2 [B] MongoDB và Mongoose: 7 collection, quan hệ, chỉ mục, toàn vẹn, dữ liệu mẫu (nguồn [21 §5])

#### 4.2.1 Nguyên tắc · [21 §5.1]

| # | Nguyên tắc | Giá trị khởi đầu |
|---|---|---|
| 1 | CSDL MongoDB 8.0 (Atlas M0 cũng chạy 8.0; [21 §15] hàng 6), tên CSDL | `hcos_btl` |
| 2 | bảy collection; tên model số ít, tên collection số nhiều chữ thường | `User→users`, `Area→areas`, `Category→categories`, `Report→reports`, `Comment→comments`, `Vote→votes`, `RefreshToken→refresh_tokens` |
| 3 | tùy chọn schema | `timestamps: true`; `versionKey: false`; `strict: true`; **không** dùng `strict: false` ở đâu cả |
| 4 | tùy chọn toàn cục | `sanitizeFilter: true` (loại toán tử `$` trong giá trị người dùng đưa vào bộ lọc); `strictQuery: true` |
| 5 | biểu diễn JSON trả ra | `_id` đổi thành `id` (chuỗi 24 ký tự hex); bỏ `passwordHash`, `searchKey`, `__v` |
| 6 | giao dịch nhiều tài liệu | **không dùng** (Compose chạy Mongo đơn nút, không bật tập bản sao); thứ tự ghi được thiết kế để lỗi giữa chừng không làm lộ dữ liệu sai ([21 §5.9]) |
| 7 | chỉ mục | tạo bằng lệnh `db:indexes`; `autoIndex` bật ở `development` và `test`, **tắt** ở `production` (biến `BTL_AUTO_INDEX`, [21 §9.2]) |
| 8 | thời gian | lưu UTC (`Date`); hiển thị theo múi giờ trình duyệt; gom theo ngày ở thống kê dùng `Asia/Ho_Chi_Minh` |
| 9 | giới hạn trường | các bảng 5.3–5.9 là **nguồn duy nhất**; API và giao diện cùng đọc tệp `docs/limits.json` (TV2 giữ) trong test đồng bộ ([21 §12.3]) |

#### 4.2.2 Sơ đồ quan hệ · [21 §5.2]

```text
 areas 1 ───────────────< reports >─────────────── 1 categories
   │                         │  ▲
   │ 0..1                    │  │ reporterId (1)         assigneeId (0..1)
   ▼                         │  └──────────────┐ ┌────────────────────┐
 users >──── areaId          │                 │ │                    │
   │ 1                       │ 1               ▼ ▼                    │
   │                         │              users ◄──────────────────┘
   ├──< refresh_tokens       │
   ├──< comments >───────────┤   (comments.reportId, comments.authorId)
   └──< votes >──────────────┘   (votes.reportId, votes.userId; duy nhất theo cặp)
```

Chú giải: `1 ──< n` là quan hệ một–nhiều bằng tham chiếu `ObjectId`; `statusHistory` **nhúng** trong `reports` ([21 §5.7]).

#### 4.2.3 Collection `users` · [21 §5.3]

| # | Trường | Kiểu | Bắt buộc | Ràng buộc | Mặc định | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | `email` | String | có | chữ thường, cắt khoảng trắng, 5–254 ký tự, khớp `^[^\s@]+@[^\s@]+\.[^\s@]+$` | – | duy nhất |
| 2 | `passwordHash` | String | có | 60 ký tự (băm bcrypt) | – | `select: false`; không bao giờ đưa vào phản hồi hay nhật ký |
| 3 | `passwordAlg` | String | có | giá trị duy nhất hiện nay `bcrypt` | `bcrypt` | cho phép băm lại sang Argon2id khi chuyển lên City OS ([21 §3.3] hàng 1) |
| 4 | `fullName` | String | có | cắt khoảng trắng, 2–80 ký tự | – | |
| 5 | `phone` | String | không | khớp `^0[0-9]{9}$` (10 chữ số bắt đầu bằng 0) hoặc `^\+84[0-9]{9}$` (**U**: số di động Việt Nam) | rỗng | thông tin cá nhân; chỉ chủ tài khoản và admin thấy |
| 6 | `role` | String | có | một trong `citizen`, `officer`, `admin` | `citizen` | |
| 7 | `status` | String | có | một trong `active`, `locked` | `active` | `locked`: không đăng nhập được, token hiện có bị từ chối |
| 8 | `areaId` | ObjectId | không | tham chiếu `areas` | rỗng | cán bộ: khu vực phụ trách (lọc mặc định ở M7) |
| 9 | `avatarUrl` | String | không | URL `https`, tối đa 500 ký tự | rỗng | |
| 10 | `lastLoginAt` | Date | không | – | rỗng | cập nhật khi đăng nhập thành công |
| 11 | `createdAt`, `updatedAt` | Date | tự động | – | – | `timestamps` |

#### 4.2.4 Collection `areas` · [21 §5.4]

| # | Trường | Kiểu | Bắt buộc | Ràng buộc | Mặc định | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | `code` | String | có | khớp `^[A-Z0-9_]{2,20}$` | – | duy nhất; **bất biến** sau khi tạo |
| 2 | `name` | String | có | 2–80 ký tự | – | |
| 3 | `description` | String | không | tối đa 300 ký tự | rỗng | |
| 4 | `isActive` | Boolean | có | – | `true` | `false`: ẩn khỏi biểu mẫu mới, vẫn hiển thị ở phản ánh cũ |

#### 4.2.5 Collection `categories` · [21 §5.5]

| # | Trường | Kiểu | Bắt buộc | Ràng buộc | Mặc định | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | `code` | String | có | khớp `^[A-Z0-9_]{2,24}$` | – | duy nhất; bất biến |
| 2 | `name` | String | có | 2–60 ký tự | – | |
| 3 | `group` | String | có | một trong `traffic`, `flooding`, `environment`, `infrastructure`, `safety`, `other` | `other` | nhóm lớn để thống kê; ánh xạ sang miền của City OS khi nâng cấp ([21 §3.3] hàng 4) |
| 4 | `slaHours` | Integer | có | 1–720 | 72 | số giờ mục tiêu để xử lý; sinh `reports.dueAt` |
| 5 | `description` | String | không | tối đa 300 ký tự | rỗng | |
| 6 | `isActive` | Boolean | có | – | `true` | như `areas` |

#### 4.2.6 Collection `reports` · [21 §5.6]

| # | Trường | Kiểu | Bắt buộc | Ràng buộc | Mặc định | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | `title` | String | có | cắt khoảng trắng, 5–120 ký tự | – | |
| 2 | `description` | String | có | 10–2000 ký tự | – | |
| 3 | `categoryId` | ObjectId | có | tham chiếu `categories` đang `isActive` lúc tạo | – | |
| 4 | `areaId` | ObjectId | có | tham chiếu `areas` đang `isActive` lúc tạo | – | |
| 5 | `addressText` | String | không | 3–200 ký tự | rỗng | |
| 6 | `lat`, `lng` | Number | không | cùng có hoặc cùng không; `lat` trong [-90, 90], `lng` trong [-180, 180]; **làm tròn 3 chữ số thập phân** (xấp xỉ 110 m) khi lưu | rỗng | riêng tư: không lưu tọa độ chính xác; khớp ô 100 m của `citizen_reports` ([03 §6.4]) |
| 7 | `imageUrls` | Array của String | không | tối đa 3 phần tử; mỗi phần tử URL `https` tối đa 500 ký tự | rỗng | không tải ảnh lên ([21 §4.5] hàng 1) |
| 8 | `isAnonymous` | Boolean | có | – | `false` | `true`: khách và công dân khác thấy "Ẩn danh"; cán bộ và admin vẫn thấy người gửi |
| 9 | `status` | String | có | một trong `new`, `received`, `in_progress`, `resolved`, `rejected` | `new` | thay đổi **chỉ** qua RP5 ([21 §4.4]) |
| 10 | `statusHistory` | Array nhúng | có | phần tử `{from, to, byUserId, note, at}`; không có `_id` riêng | mảng rỗng | mỗi phản ánh tối đa vài phần tử nên nhúng ([21 §5.9] hàng 9) |
| 11 | `reporterId` | ObjectId | có | tham chiếu `users` | – | không đổi sau khi tạo |
| 12 | `assigneeId` | ObjectId | không | tham chiếu `users` có vai `officer` hoặc `admin` | rỗng | đặt khi `new` → `received` |
| 13 | `resolutionNote` | String | không | tối đa 1000 ký tự | rỗng | ghi chú của lần chuyển sang `resolved` hoặc `rejected` |
| 14 | `dueAt` | Date | có | `createdAt` + `slaHours` của loại sự cố × 3 600 000 ms | tính khi tạo | tính lại khi đổi loại lúc còn `new` |
| 15 | `resolvedAt` | Date | không | – | rỗng | đặt khi sang `resolved`, xóa khi mở lại |
| 16 | `voteCount` | Integer | có | ≥ 0 | 0 | bộ đếm phi chuẩn hóa ([21 §5.8]) |
| 17 | `commentCount` | Integer | có | ≥ 0 | 0 | bộ đếm phi chuẩn hóa |
| 18 | `searchKey` | String | có | chữ thường, bỏ dấu, gộp khoảng trắng | tính khi lưu | `select: false`; dùng cho tìm kiếm ([21 §6.2]) |

Cách tính `searchKey`: ghép `title`, `description`, `addressText` bằng một khoảng trắng; chuẩn hóa Unicode về dạng NFD; bỏ mọi dấu tổ hợp (khoảng mã U+0300 đến U+036F); thay `đ` và `Đ` bằng `d`; hạ chữ thường; gộp mọi dãy khoảng trắng về một khoảng trắng. Lý do không dùng chỉ mục `$text`: hành vi của chỉ mục văn bản với chữ Việt có dấu chưa được kiểm (**U**), còn cách này **xác định** và dễ giải thích khi vấn đáp; đánh đổi là tìm kiếm chứa chuỗi bằng biểu thức chính quy không dùng được chỉ mục (chấp nhận ở quy mô dưới 10 000 phản ánh).

#### 4.2.7 Collection `comments`, `votes`, `refresh_tokens` · [21 §5.7]

`comments`:

| # | Trường | Kiểu | Bắt buộc | Ràng buộc | Mặc định | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | `reportId` | ObjectId | có | tham chiếu `reports` | – | |
| 2 | `authorId` | ObjectId | có | tham chiếu `users` | – | |
| 3 | `content` | String | có | cắt khoảng trắng, 1–1000 ký tự | – | hiển thị dưới dạng **văn bản thuần** (React tự thoát; cấm `dangerouslySetInnerHTML`) |
| 4 | `editedAt` | Date | không | – | rỗng | đặt khi sửa (CM3) |

`votes`:

| # | Trường | Kiểu | Bắt buộc | Ràng buộc | Mặc định | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | `reportId` | ObjectId | có | tham chiếu `reports` | – | |
| 2 | `userId` | ObjectId | có | tham chiếu `users` | – | cặp (`reportId`, `userId`) **duy nhất** ⇒ bình chọn lặp lại không tăng số đếm |

`refresh_tokens`:

| # | Trường | Kiểu | Bắt buộc | Ràng buộc | Mặc định | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | `userId` | ObjectId | có | tham chiếu `users` | – | |
| 2 | `tokenHash` | String | có | 64 ký tự hex (SHA-256 của refresh token) | – | duy nhất; **không** lưu token gốc |
| 3 | `familyId` | String | có | UUID v4 | – | mọi token sinh ra từ một lần đăng nhập chung một họ |
| 4 | `expiresAt` | Date | có | bây giờ + 7 ngày | – | chỉ mục TTL: Mongo tự xóa sau thời điểm này |
| 5 | `revokedAt` | Date | không | – | rỗng | đặt khi đã dùng để xoay vòng, đăng xuất hoặc bị thu hồi cả họ |
| 6 | `replacedByHash` | String | không | 64 ký tự hex | rỗng | token kế nhiệm khi xoay vòng |
| 7 | `userAgent` | String | không | cắt còn 200 ký tự | rỗng | |
| 8 | `ip` | String | không | tối đa 45 ký tự | rỗng | |

#### 4.2.8 Chỉ mục · [21 §5.8]

| # | Collection | Chỉ mục | Loại | Phục vụ |
|---|---|---|---|---|
| 1 | `users` | `{email: 1}` | duy nhất | AU1, AU2 |
| 2 | `users` | `{role: 1, status: 1}` | thường | US1 lọc |
| 3 | `areas` | `{code: 1}` | duy nhất | AR2 |
| 4 | `areas` | `{isActive: 1, name: 1}` | thường | AR1 |
| 5 | `categories` | `{code: 1}` | duy nhất | CT2 |
| 6 | `categories` | `{isActive: 1, group: 1}` | thường | CT1 |
| 7 | `reports` | `{status: 1, createdAt: -1}` | thường | RP7 mặc định |
| 8 | `reports` | `{categoryId: 1, createdAt: -1}` | thường | RP7 lọc loại; ST2 |
| 9 | `reports` | `{areaId: 1, createdAt: -1}` | thường | RP7 lọc khu vực; ST3 |
| 10 | `reports` | `{reporterId: 1, createdAt: -1}` | thường | RP8 |
| 11 | `reports` | `{status: 1, dueAt: 1}` | thường | RP6 hộp thư, "quá hạn" |
| 12 | `reports` | `{voteCount: -1, createdAt: -1}` | thường | RP7 sắp xếp theo bình chọn |
| 13 | `comments` | `{reportId: 1, createdAt: 1}` | thường | CM1 |
| 14 | `comments` | `{authorId: 1, createdAt: -1}` | thường | kiểm hoạt động khi xóa người dùng (US5) |
| 15 | `votes` | `{reportId: 1, userId: 1}` | duy nhất | VT1 |
| 16 | `votes` | `{userId: 1}` | thường | US5 |
| 17 | `refresh_tokens` | `{tokenHash: 1}` | duy nhất | AU3 |
| 18 | `refresh_tokens` | `{userId: 1}`, `{familyId: 1}` | thường | thu hồi theo người hoặc theo họ |
| 19 | `refresh_tokens` | `{expiresAt: 1}` với `expireAfterSeconds: 0` | TTL | dọn token hết hạn |

#### 4.2.9 Toàn vẹn tham chiếu, phi chuẩn hóa · [21 §5.9]

MongoDB **không** tự kiểm khóa ngoại; mọi quy tắc dưới đây do tầng service thực hiện và có test ([21 §12.3]).

| # | Tình huống | Quy tắc | Kết quả khi vi phạm |
|---|---|---|---|
| 1 | tạo hoặc sửa phản ánh trỏ tới `categoryId` hoặc `areaId` | mục tiêu phải tồn tại **và** `isActive` | 422 `VALIDATION_FAILED`, đường dẫn trường nêu rõ |
| 2 | xóa khu vực hoặc loại sự cố | chỉ xóa được khi **không** phản ánh hay người dùng nào tham chiếu; nếu có, gợi ý đặt `isActive: false` | 409 `IN_USE` kèm số tham chiếu |
| 3 | xóa người dùng | chỉ xóa được khi người đó **không** có phản ánh, bình luận hay bình chọn; token của họ bị xóa cùng; nếu có hoạt động, gợi ý khóa tài khoản | 409 `HAS_ACTIVITY` |
| 4 | xóa phản ánh | xóa **phản ánh trước**, rồi xóa bình luận và bình chọn của nó (thứ tự cha trước con để bản ghi mồ côi nếu có cũng không hiển thị vì mọi truy vấn đi qua phản ánh) | mồ côi dọn bằng `db:recount` |
| 5 | bình luận thêm hoặc xóa | `commentCount` thay đổi bằng toán tử tăng nguyên tử `$inc` **sau** khi ghi bình luận | lệch số đếm nếu tiến trình chết giữa hai bước: `db:recount` sửa |
| 6 | bình chọn thêm hoặc xóa | chỉ khi thực sự tạo hoặc xóa được một bản ghi `votes` thì mới `$inc` `voteCount` ±1 | như trên |
| 7 | admin cuối cùng | không khóa, không hạ vai, không xóa admin `active` cuối cùng; không tự xóa chính mình | 409 `LAST_ADMIN` |
| 8 | đổi trạng thái | cập nhật có điều kiện trạng thái hiện tại (`findOneAndUpdate` với `status` mong đợi trong bộ lọc); hai cán bộ cùng bấm thì một bên nhận 409 | 409 `INVALID_TRANSITION` |
| 9 | `statusHistory` | **nhúng** trong `reports` vì số phần tử bị chặn (mỗi phản ánh có tối đa vài lần chuyển) và luôn được đọc cùng phản ánh; ngược lại `comments` và `votes` **tham chiếu** vì không bị chặn số lượng và được truy vấn riêng, có phân trang | – |

#### 4.2.10 Dữ liệu mẫu (seed) · [21 §5.10]

| # | Tập | Số lượng | Nội dung | Nhãn |
|---|---|---|---|---|
| 1 | người dùng | 1 admin, 2 cán bộ, 6 công dân | email dạng `admin@btl.local`, `officer1@btl.local`, `citizen1@btl.local`…; mật khẩu lấy từ biến môi trường ([21 §9.2]), **không** nằm trong mã | – |
| 2 | khu vực | 8 | Hoàn Kiếm, Ba Đình, Đống Đa, Cầu Giấy, Hai Bà Trưng, Hà Đông, Long Biên, Tây Hồ: địa danh quen thuộc dùng làm **khu vực mẫu**, **không** khẳng định đơn vị hành chính hiện hành | **U**; VERIFY-BEFORE-USE: nạp danh mục chính thức trước buổi demo công khai |
| 3 | loại sự cố | 8 | `POTHOLE` (infrastructure, 72 h), `FLOOD` (flooding, 24 h), `JAM` (traffic, 48 h), `SIGNAL` (traffic, 24 h), `WASTE` (environment, 48 h), `AIR` (environment, 120 h), `STREETLIGHT` (infrastructure, 72 h), `SAFETY` (safety, 24 h) | **U** |
| 4 | phản ánh | 60 | phân bố trạng thái 20 `new`, 10 `received`, 12 `in_progress`, 12 `resolved`, 6 `rejected`; thời điểm tạo rải đều 45 ngày gần nhất; nội dung sinh từ khuôn câu tiếng Việt | – |
| 5 | bình luận, bình chọn | khoảng 120 và 200 | gắn ngẫu nhiên có nguồn cố định | – |
| 6 | hạt giống ngẫu nhiên | `20261117` | cùng hạt giống ⇒ cùng bộ dữ liệu (demo tái lập được) | **U** |

Lệnh `db:seed` **từ chối chạy** khi `NODE_ENV=production` trừ khi `BTL_ALLOW_SEED=true`; thêm dữ liệu vào CSDL đã có dữ liệu bị từ chối trừ khi có cờ `--reset` (xóa toàn bộ bảy collection rồi nạp lại).


### 4.3 [C] MySQL 8.4: lược đồ hcos_core và hcos_ingest (nguồn [03 §5])

*Cấu hình mysqld ở [03 §5.2]; tài khoản và quyền ở [03 §5.3]; lược đồ hcos_ingest ở [03 §5.6]; ánh xạ lỗi MySQL sang E-* ở [03 §5.7]; kiểm chứng ở [03 §5.10].*

#### 4.3.1 Nguyên tắc · [03 §5.1]

| # | Nguyên tắc | Nội dung bắt buộc | Căn cứ | Kiểm chứng |
|---|---|---|---|---|
| 1 | Một instance, hai lược đồ, hai chủ | `hcos_core` thuộc `svc-api` (Prisma 7.10.x + `@prisma/adapter-mariadb`); `hcos_ingest` thuộc `svc-ingest` (Sequelize 6.37.x + mysql2). Không khóa ngoại chéo lược đồ; không truy vấn chéo lược đồ; `svc-sim` và `svc-cortex` **không bao giờ** nối MySQL | [01 §6.4]; ADR-038; STD-61 | `owner-check`; TST-INT-02 |
| 2 | Hai tài khoản mỗi lược đồ | tài khoản **DML** cho service chạy thường; tài khoản **DDL** (`*_migrate`) chỉ dành cho job `migrate-core`, `migrate-ingest` ([03 §5.3], [03 §3.4]) | STD-61; [03 §3.4] | TST-SEC-01 |
| 3 | Thời gian là UTC, độ chính xác mili-giây | mọi cột thời điểm kiểu `DATETIME(3)`, hậu tố `_at`, ghi giờ UTC; `default_time_zone` của máy chủ là `+00:00` | STD-17; STD-63 | TST-CON-06 |
| 4 | Định danh mờ | bản ghi quan hệ dùng **UUID v7** viết thường dạng 36 ký tự; `runs`, `datasets`, sự kiện và `audit_log` dùng **ULID** 26 ký tự; băm SHA-256 là 64 ký tự thập lục phân viết thường | STD-22 | TST-CON-01 |
| 5 | Không ENUM, không kiểu mờ | miền giá trị nhỏ dùng `VARCHAR` cộng ràng buộc `CHECK` (đổi miền = migration thêm giá trị, không đổi kiểu cột) | STD-63 | TST-CON-06 |
| 6 | Khóa lạc quan | bảng có trạng thái đổi được mang cột `row_version`; cập nhật có điều kiện `row_version` khớp, không khớp ⇒ E-API-003 | [01 §8.1]; STD-64 | TST-INT-01 |
| 7 | Chỉ ghi rồi phát | thay đổi trạng thái và sự kiện phát đi cùng **một** giao dịch qua bảng `outbox_events` ([03 §7.8]); không giao dịch hai pha MySQL–Redis | STD-65 | TST-INT-11 |
| 8 | Nhật ký chỉ thêm | `audit_log` chỉ `INSERT` và `SELECT`; xóa chỉ qua bộ quét lưu giữ ([03 §10]); không `UPDATE` | STD-79; RUL-33 | TST-SEC-01 |
| 9 | Dữ liệu cá nhân tối thiểu | chỉ `email`, `display_name`, băm mật khẩu; xóa tài khoản = ẩn danh hóa ([03 §5.5] mục `users`), không xóa hàng vì `audit_log` tham chiếu | [01 §11.2]; REQ-N-07 | TST-SEC-06 |

#### 4.3.2 Quy ước kiểu và cột · [03 §5.4]

| # | Loại dữ liệu | Kiểu cột | Ràng buộc đi kèm | Ghi chú |
|---|---|---|---|---|
| 1 | Khóa UUID v7 | `CHAR(36)`, bộ ký tự `ascii`, collation `ascii_bin` | `NOT NULL`; chữ thường | sắp xếp theo thời gian tạo; so sánh nhị phân; đánh đổi: tốn hơn `BINARY(16)` 20 byte mỗi khóa, chấp nhận vì ORM và log đọc được; xem lại nếu bảng vượt 10 triệu hàng (**U**) |
| 2 | Khóa ULID | `CHAR(26)`, `ascii_bin` | `NOT NULL`; ký tự Crockford base32 chữ hoa | thứ tự từ điển = thứ tự thời gian |
| 3 | Băm SHA-256 | `CHAR(64)`, `ascii_bin` | `NOT NULL`; `CHECK` chỉ gồm `0-9a-f` (biểu thức chính quy `^[0-9a-f]{64}$`) | |
| 4 | Thời điểm | `DATETIME(3)` | `NOT NULL` trừ khi ghi rõ | UTC |
| 5 | Cờ | `TINYINT(1)` | `CHECK` giá trị 0 hoặc 1; tên `is_*`, `has_*` | |
| 6 | Miền hữu hạn | `VARCHAR(16)` đến `VARCHAR(32)` | `CHECK` danh sách giá trị | |
| 7 | Văn bản ngắn | `VARCHAR(n)` | n ghi ở từng bảng | |
| 8 | Tài liệu linh hoạt | `JSON` | trường nào cần truy vấn phải là **cột thật** hoặc cột sinh (generated column) có chỉ mục | |
| 9 | Địa chỉ email | `VARCHAR(254)` | cột `email` giữ nguyên chữ hoa; cột `email_norm` (viết thường, cắt khoảng trắng) mang ràng buộc duy nhất | |
| 10 | Số nguyên đếm | `INT UNSIGNED`; byte: `BIGINT UNSIGNED` | | hậu tố đơn vị trong tên (`bytes`, `count`) |
| 11 | Phiên bản hàng | `INT UNSIGNED NOT NULL DEFAULT 1` | tên `row_version` | tăng 1 mỗi lần cập nhật |
| 12 | Tên ràng buộc | `ix_<bảng>__<cột>`, `ux_<bảng>__<cột>`, `fk_<bảng>__<bảng_cha>`, `ck_<bảng>__<cột>` | | mở rộng STD-63 cho `CHECK` |

#### 4.3.3 Lược đồ `hcos_core` · [03 §5.5]

Quan hệ chính (ASCII; mũi tên là khóa ngoại):

```text
users ──< refresh_token_families ──< refresh_tokens
users ──< scenarios ──< scenario_versions ──< interventions
scenario_versions ──< runs >── users            runs ──< run_branches (cha, con)
users ──< calibrations         datasets (danh mục, không khóa ngoại tới runs)
audit_log, feature_flags, idempotency_keys, outbox_events, consumed_events  (độc lập)
```

**Bảng `users`**

| Cột | Kiểu | Null | Mặc định | Ghi chú |
|---|---|---|---|---|
| `id` | `CHAR(36)` | không | – | khóa chính (UUID v7) |
| `email` | `VARCHAR(254)` | không | – | |
| `email_norm` | `VARCHAR(254)` | không | – | duy nhất `ux_users__email_norm` |
| `display_name` | `VARCHAR(80)` | có | – | |
| `password_hash` | `VARCHAR(255)` | có | – | chuỗi PHC của Argon2id ([03 §8.4]); `NULL` sau ẩn danh hóa |
| `role` | `VARCHAR(16)` | không | `viewer` | `CHECK` ∈ `viewer`, `analyst`, `planner`, `admin` ([01 §8.4]) |
| `is_active` | `TINYINT(1)` | không | 1 | 0 ⇒ không đăng nhập được |
| `last_login_at` | `DATETIME(3)` | có | – | |
| `created_at`, `updated_at` | `DATETIME(3)` | không | – | |
| `deleted_at` | `DATETIME(3)` | có | – | ẩn danh hóa: `email` đổi thành `deleted-<id>@invalid`, `display_name` và `password_hash` về `NULL`, `is_active` = 0 |
| `row_version` | `INT UNSIGNED` | không | 1 | |

Chỉ mục: `ux_users__email_norm`. Bộ đếm sai mật khẩu và khóa mềm **không** nằm ở MySQL mà ở Redis ([03 §8.5]).

**Bảng `refresh_token_families`** (một họ = một phiên đăng nhập)

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `id` | `CHAR(36)` | không | khóa chính; có mặt trong claim `fam` của access token |
| `user_id` | `CHAR(36)` | không | `fk_refresh_token_families__users`; chỉ mục `ix_refresh_token_families__user_id` |
| `created_at`, `last_rotated_at` | `DATETIME(3)` | không | |
| `expires_at` | `DATETIME(3)` | không | trần tuyệt đối của họ = `created_at` + 2 592 000 s (30 ngày, **U**; biến đề xuất `HCOS_USER_JWT_FAMILY_MAX_TTL_S`, [03 §13]) |
| `revoked_at` | `DATETIME(3)` | có | |
| `revoked_reason` | `VARCHAR(24)` | có | `CHECK` ∈ `logout`, `reuse_detected`, `admin`, `password_change`, `expired` |

**Bảng `refresh_tokens`** (chỉ lưu băm; token thật là chuỗi mờ 256 bit, [03 §8.1])

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `id` | `CHAR(36)` | không | khóa chính |
| `family_id` | `CHAR(36)` | không | `fk_refresh_tokens__refresh_token_families`; `ix_refresh_tokens__family_id` |
| `token_hash` | `CHAR(64)` | không | SHA-256 của token; duy nhất `ux_refresh_tokens__token_hash` |
| `issued_at`, `expires_at` | `DATETIME(3)` | không | `expires_at` = `issued_at` + `HCOS_USER_JWT_REFRESH_TTL_S`; `ix_refresh_tokens__expires_at` cho bộ quét |
| `used_at` | `DATETIME(3)` | có | đặt khi đã xoay vòng; xuất trình lại token có `used_at` khác `NULL` ⇒ phát hiện tái sử dụng (E-AUTH-004) |
| `replaced_by_id` | `CHAR(36)` | có | token kế nhiệm |

**Bảng `scenarios`** (vỏ chứa các phiên bản)

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `id` | `CHAR(36)` | không | khóa chính |
| `owner_id` | `CHAR(36)` | không | `fk_scenarios__users`; `ix_scenarios__owner_id` |
| `name` | `VARCHAR(120)` | không | |
| `description` | `VARCHAR(2000)` | có | |
| `head_version_no` | `INT UNSIGNED` | không | số phiên bản mới nhất (không dùng khóa ngoại vòng) |
| `is_archived` | `TINYINT(1)` | không | mặc định 0 |
| `created_at`, `updated_at` | `DATETIME(3)` | không | |
| `row_version` | `INT UNSIGNED` | không | |

**Bảng `scenario_versions`** (vòng đời `draft → validated → published → archived`, [01 §8.1])

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `id` | `CHAR(36)` | không | khóa chính |
| `scenario_id` | `CHAR(36)` | không | `fk_scenario_versions__scenarios`; duy nhất cặp (`scenario_id`, `version_no`) là `ux_scenario_versions__scenario_id_version_no` |
| `version_no` | `INT UNSIGNED` | không | bắt đầu từ 1 |
| `status` | `VARCHAR(16)` | không | `CHECK` ∈ `draft`, `validated`, `published`, `archived` |
| `schema_version` | `SMALLINT UNSIGNED` | không | phiên bản lược đồ kịch bản (STD-80) |
| `document` | `JSON` | không | tài liệu kịch bản ≤ `HCOS_API_SCENARIO_MAX_BYTES`; bản `published` **bất biến** (cập nhật bị chặn ở tầng ứng dụng và kiểm ở TST-INT-01) |
| `snapshot_sha256` | `CHAR(64)` | có | chỉ khi `published`: SHA-256 của dạng chuẩn hóa RFC 8785 (**T**) của `document`, trùng tên tệp `vol_scn/<sha256>.json` ([01 §6.5]) |
| `validated_at`, `published_at` | `DATETIME(3)` | có | |
| `published_by` | `CHAR(36)` | có | người xuất bản |
| `created_at`, `updated_at` | `DATETIME(3)` | không | |
| `row_version` | `INT UNSIGNED` | không | |

Chỉ mục: `ix_scenario_versions__scenario_id_status`.

**Bảng `interventions`** (can thiệp gắn vào một phiên bản kịch bản; danh mục loại can thiệp và giới hạn shield do API-INT-01 trả từ cấu hình, không lưu ở bảng này)

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `id` | `CHAR(36)` | không | khóa chính |
| `scenario_version_id` | `CHAR(36)` | không | `fk_interventions__scenario_versions`; `ix_interventions__scenario_version_id` |
| `kind` | `VARCHAR(48)` | không | mã loại can thiệp (miền do [10] và [08] chốt) |
| `params` | `JSON` | không | tham số có đơn vị trong tên trường |
| `start_sim_time_s` | `DOUBLE` | không | giây mô phỏng |
| `end_sim_time_s` | `DOUBLE` | có | `NULL` = đến hết run |
| `created_at` | `DATETIME(3)` | không | |

**Bảng `runs`** (khóa ULID; trạng thái theo [01 §8.1])

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `id` | `CHAR(26)` | không | khóa chính = `run_id`, trùng tên thư mục `vol_art/<run_id>` |
| `scenario_version_id` | `CHAR(36)` | không | `fk_runs__scenario_versions`; `ix_runs__scenario_version_id` |
| `owner_id` | `CHAR(36)` | không | `fk_runs__users`; `ix_runs__owner_id_created_at` |
| `status` | `VARCHAR(16)` | không | `CHECK` ∈ `queued`, `starting`, `running`, `paused`, `completed`, `failed`, `cancelled`; `ix_runs__status` |
| `is_degraded` | `TINYINT(1)` | không | cờ `degraded` (rollback R2 hoặc Cortex dự phòng), mặc định 0 |
| `seed_hex` | `CHAR(16)` | không | hạt giống 64 bit dạng thập lục phân |
| `manifest_sha256` | `CHAR(64)` | có | băm `manifest.json` của run, đặt khi bắt đầu |
| `code_sha` | `CHAR(40)` | có | `HCOS_CODE_SHA` lúc chạy |
| `error_code` | `VARCHAR(16)` | có | mã `E-*` khi `failed` |
| `requeue_count` | `TINYINT UNSIGNED` | không | mặc định 0; tối đa `HCOS_SIM_REQUEUE_MAX_COUNT` |
| `last_checkpoint_sim_time_s` | `DOUBLE` | có | giây mô phỏng của checkpoint gần nhất |
| `is_pinned` | `TINYINT(1)` | không | ghim: không bị xóa theo lưu giữ ([03 §10]) |
| `created_at`, `queued_at`, `started_at`, `finished_at` | `DATETIME(3)` | không / có | |
| `row_version` | `INT UNSIGNED` | không | |

Tiến độ theo thời gian thực **không** ghi vào bảng này (kênh `hcos:rt:<run_id>`, [03 §7.10]); consumer `api-run-state` chỉ cập nhật khi vòng đời đổi trạng thái hoặc có checkpoint mới.

**Bảng `run_branches`**

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `id` | `CHAR(36)` | không | khóa chính |
| `parent_run_id`, `child_run_id` | `CHAR(26)` | không | hai khóa ngoại tới `runs`; `child_run_id` duy nhất (`ux_run_branches__child_run_id`); `ix_run_branches__parent_run_id` |
| `branch_sim_time_s` | `DOUBLE` | không | điểm rẽ nhánh |
| `checkpoint_name` | `VARCHAR(128)` | không | tên checkpoint trong `vol_art/<parent>/checkpoints/` |
| `created_by` | `CHAR(36)` | không | |
| `created_at` | `DATETIME(3)` | không | |

**Bảng `calibrations`**

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `id` | `CHAR(36)` | không | khóa chính |
| `owner_id` | `CHAR(36)` | không | `fk_calibrations__users` |
| `scope` | `VARCHAR(32)` | không | miền hiệu chuẩn (giao thông, thủy văn, nhu cầu…) theo [08] |
| `status` | `VARCHAR(16)` | không | `CHECK` ∈ `draft`, `running`, `completed`, `failed` |
| `dataset_ids` | `JSON` | không | mảng `dataset_id` (ULID) dùng làm đầu vào |
| `params_sha256` | `CHAR(64)` | có | băm bộ tham số kết quả (manifest tham số, [01 §6.5]) |
| `metrics` | `JSON` | có | chỉ số sai số trên tập kiểm định |
| `created_at`, `finished_at` | `DATETIME(3)` | không / có | |
| `row_version` | `INT UNSIGNED` | không | |

**Bảng `datasets`** (danh mục; bản ghi tạo bởi consumer `api-dset` khi nhận EVT-DSET-01)

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `id` | `CHAR(26)` | không | khóa chính = `dataset_id` (ULID) |
| `name` | `VARCHAR(120)` | không | |
| `kind` | `VARCHAR(32)` | không | loại dữ liệu theo tiền tố DAT-* ([08]) |
| `version` | `VARCHAR(32)` | không | duy nhất cùng `name`: `ux_datasets__name_version` |
| `source_ref` | `VARCHAR(64)` | không | định danh nguồn (chuỗi mờ; **không** khóa ngoại sang lược đồ ingest) |
| `license_spdx` | `VARCHAR(64)` | không | |
| `manifest_sha256` | `CHAR(64)` | không | băm `manifest.json` |
| `size_bytes` | `BIGINT UNSIGNED` | không | |
| `record_count` | `BIGINT UNSIGNED` | có | |
| `bbox_min_lon`, `bbox_min_lat`, `bbox_max_lon`, `bbox_max_lat` | `DOUBLE` | có | khung bao WGS84 (EPSG:4326) |
| `is_active` | `TINYINT(1)` | không | mặc định 1 |
| `created_at` | `DATETIME(3)` | không | |

**Bảng `audit_log`** (chỉ thêm; khóa ULID nên thứ tự khóa = thứ tự thời gian)

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `id` | `CHAR(26)` | không | khóa chính |
| `occurred_at` | `DATETIME(3)` | không | `ix_audit_log__occurred_at` cho bộ quét lưu giữ |
| `actor_id` | `CHAR(36)` | có | `NULL` với hành động hệ thống; không khóa ngoại (giữ nhật ký khi xóa người dùng); `ix_audit_log__actor_id_occurred_at` |
| `actor_role` | `VARCHAR(16)` | không | vai tại thời điểm đó |
| `action` | `VARCHAR(64)` | không | ví dụ `run.create`, `auth.login`, `flag.update` |
| `resource_type` | `VARCHAR(32)` | không | |
| `resource_id` | `VARCHAR(40)` | có | `ix_audit_log__resource_type_resource_id` |
| `outcome` | `VARCHAR(16)` | không | `CHECK` ∈ `success`, `denied`, `error` |
| `error_code` | `VARCHAR(16)` | có | mã `E-*` |
| `trace_id` | `CHAR(32)` | không | W3C trace id |
| `client_ip_trunc` | `VARCHAR(45)` | có | IP đã cắt (IPv4 giữ 3 byte đầu; IPv6 giữ 48 bit đầu, **U**); không lưu IP đầy đủ |
| `details` | `JSON` | có | không chứa PII, token, bí mật (STD-74) |

**Bảng `feature_flags`**

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `flag_key` | `VARCHAR(64)` | không | khóa chính, ví dụ `llm.parse.enabled`, `cortex.autonomy` |
| `value_type` | `VARCHAR(8)` | không | `CHECK` ∈ `bool`, `int`, `string`, `enum` |
| `value` | `JSON` | không | |
| `is_semantic` | `TINYINT(1)` | không | 1 = ảnh hưởng ngữ nghĩa run; chụp vào manifest lúc bắt đầu run (STD-79) |
| `description` | `VARCHAR(255)` | không | |
| `updated_by` | `CHAR(36)` | có | |
| `updated_at` | `DATETIME(3)` | không | |
| `row_version` | `INT UNSIGNED` | không | |

**Bảng `idempotency_keys`** (STD-65; giữ 24 giờ)

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `id` | `CHAR(36)` | không | khóa chính |
| `user_id` | `CHAR(36)` | không | |
| `scope` | `VARCHAR(64)` | không | định danh thao tác, ví dụ `POST /runs` |
| `idem_key` | `VARCHAR(128)` | không | giá trị header `Idempotency-Key`; duy nhất bộ ba (`user_id`, `scope`, `idem_key`) là `ux_idempotency_keys__user_scope_key` |
| `request_sha256` | `CHAR(64)` | không | băm thân yêu cầu đã chuẩn hóa |
| `state` | `VARCHAR(12)` | không | `CHECK` ∈ `in_progress`, `done` |
| `response_status` | `SMALLINT UNSIGNED` | có | |
| `resource_id` | `VARCHAR(40)` | có | tài nguyên đã tạo, để phát lại phản hồi |
| `created_at`, `expires_at` | `DATETIME(3)` | không | `expires_at` = `created_at` + `HCOS_API_IDEMPOTENCY_TTL_S`; `ix_idempotency_keys__expires_at` |

**Bảng `outbox_events`** ([03 §7.8])

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `id` | `CHAR(26)` | không | khóa chính = `event_id` (ULID) |
| `stream` | `VARCHAR(64)` | không | ví dụ `hcos:bus:run` |
| `event_type` | `VARCHAR(96)` | không | dạng `<domain>.<noun>.<verb>.v1` |
| `run_id` | `CHAR(26)` | có | |
| `idempotency_key` | `VARCHAR(128)` | không | |
| `envelope` | `JSON` | không | phong bì đầy đủ ([01 §7.2]) |
| `created_at` | `DATETIME(3)` | không | |
| `published_at` | `DATETIME(3)` | có | `NULL` = chưa phát; `ix_outbox_events__published_at_id` |
| `attempts` | `INT UNSIGNED` | không | mặc định 0 |

**Bảng `consumed_events`** (consumer ghi cùng giao dịch với tác dụng phụ; [03 §7.9])

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `consumer` | `VARCHAR(32)` | không | tên nhóm tiêu thụ, ví dụ `api-run-state` |
| `idempotency_key` | `VARCHAR(128)` | không | khóa chính là cặp (`consumer`, `idempotency_key`) |
| `consumed_at` | `DATETIME(3)` | không | `ix_consumed_events__consumed_at` cho bộ quét (giữ `HCOS_BUS_IDEM_TTL_S`) |

#### 4.3.4 Giao dịch, cô lập và khóa · [03 §5.8]

| # | Tình huống | Cô lập | Khóa | Quy tắc |
|---|---|---|---|---|
| 1 | Mặc định mọi giao dịch | `REPEATABLE-READ` | theo InnoDB | phạm vi hẹp, không giao dịch chéo lược đồ hay chéo service (STD-64); timeout `HCOS_MYSQL_QUERY_TIMEOUT_MS` |
| 2 | Xoay vòng refresh token | `REPEATABLE-READ` | `SELECT … FOR UPDATE` hàng `refresh_tokens` theo `token_hash` | trong một giao dịch: nếu `used_at` khác `NULL` ⇒ thu hồi họ (`revoked_reason` = `reuse_detected`), **commit**, rồi trả E-AUTH-004; ngược lại đặt `used_at`, chèn token mới, cập nhật `last_rotated_at` |
| 3 | Chuyển trạng thái scenario hoặc run | `REPEATABLE-READ` | khóa lạc quan `row_version` | `UPDATE … WHERE id = ? AND row_version = ?`; 0 hàng bị ảnh hưởng ⇒ E-API-003; chuyển trạng thái đi qua một hàm kiểm sơ đồ vòng đời (STD-64) |
| 4 | Khóa idempotency | `READ COMMITTED` cho bước đọc lại | chèn trước (`state` = `in_progress`) | trùng khóa: cùng `request_sha256` và `state` = `done` ⇒ phát lại phản hồi; cùng băm nhưng còn `in_progress` ⇒ chờ tối đa 5 s (**U**) rồi trả 409 E-API-003; khác băm ⇒ E-API-004 |
| 5 | Tạo run (kiểm hạn mức rồi chèn) | `REPEATABLE-READ` | `SELECT … FOR UPDATE` hàng `users` của người gọi làm khóa tương hỗ | trong một giao dịch: đếm run đang hoạt động của người (≤ `HCOS_API_RUN_MAX_CONCURRENT_COUNT`), đếm hàng đợi toàn hệ thống (≤ `HCOS_API_RUN_QUEUE_MAX_COUNT`, độ chính xác ±1 là chấp nhận, **U**), chèn `runs`, `idempotency_keys` và `outbox_events` (EVT-RUN-01); vượt hạn mức ⇒ E-API-006 |
| 6 | Relay outbox | `READ COMMITTED` | `SELECT … FOR UPDATE SKIP LOCKED` | nhiều bản relay không giẫm nhau ([03 §7.8]) |
| 7 | Consumer ghi MySQL | `READ COMMITTED` | khóa chính (`consumer`, `idempotency_key`) | chèn `consumed_events` cùng giao dịch với tác dụng phụ; trùng khóa ⇒ coi là đã xử lý, `XACK` ([03 §7.9]) |

#### 4.3.5 Migration · [03 §5.9]

| # | Hạng mục | Quy tắc | Căn cứ |
|---|---|---|---|
| 1 | Công cụ | `hcos_core`: Prisma Migrate (`migrate deploy` ở mọi môi trường ngoài `dev`; `migrate dev` chỉ ở `dev`, dùng cơ sở bóng `hcos_core_shadow`). `hcos_ingest`: migration Sequelize; công cụ chạy là `sequelize-cli` hoặc `umzug` (**U**, chốt ở P1-DB-04); bảng theo dõi `sequelize_meta` | STD-61; [PLAN] P1-DB-04 |
| 2 | Mẫu | *expand → migrate → contract*: (a) **expand** thêm cột, bảng, chỉ mục mới tương thích ngược (cột mới `NULL` hoặc có mặc định); (b) **migrate** chuyển dữ liệu bằng job theo lô 1000 hàng, nghỉ giữa các lô; (c) **contract** xóa cột hoặc bảng cũ ở bản phát hành **sau**; không đổi tên tại chỗ (thêm, sao chép, xóa) | STD-61; [01 §11.6] |
| 3 | Bất biến | **cấm** sửa migration đã áp dụng; tệp migration có tên theo thời gian UTC tăng dần; mỗi migration có kiểm *up* và *down* (TST-CON-06); migration xóa dữ liệu hay đổi kiểu không tương thích cần R-HUM duyệt | STD-61; RUL-28; RUL-36 |
| 4 | Thực thi | job `migrate-core` và `migrate-ingest` chạy **trước** service ([03 §4.8]); dùng tài khoản `*_migrate`; thất bại ⇒ service không lên (`depends_on` yêu cầu `service_completed_successfully`) | [03 §4.8] |
| 5 | Phiên bản lược đồ mong đợi | mỗi service biên dịch sẵn tên migration cuối cùng mong đợi; `readyz` đỏ nếu bảng theo dõi chưa tới mức đó | [03 §4.8] |
| 6 | Thay đổi khóa hoặc kiểu cột lớn | dùng `ALGORITHM=INPLACE` hoặc `INSTANT` khi có thể (**T**); bảng lớn (≥ 10 triệu hàng) cần kế hoạch riêng ghi vào ADR | [01 §11.6] |


### 4.4 [C] MongoDB 8.0 (hcos_ts): danh mục tập, trường đo, nạp lô idempotent (nguồn [03 §6])

*Cấu hình mongod ở [03 §6.2]; tài khoản ở [03 §6.3]; chỉ mục và TTL ở [03 §6.6]; nạp lô ở [03 §6.7]; lưu giữ ở [03 §6.8]; mức ghi và đọc ở [03 §6.9]; job mongo-init ở [03 §6.10].*

#### 4.4.1 Nguyên tắc · [03 §6.1]

| # | Nguyên tắc | Nội dung bắt buộc | Căn cứ | Kiểm chứng |
|---|---|---|---|---|
| 1 | MongoDB là kho **dẫn xuất và tra cứu**, artifact là nguồn sự thật | kết quả run ghi ra artifact (`vol_art`) trước hoặc đồng thời; mất MongoDB không mất kết quả (nạp lại theo [03 §6.7]) | [01 §11.3]; [01 §6.5] | TST-INT-11 |
| 2 | Chỉ hai ORM/driver | `svc-api` và `svc-ingest` dùng Mongoose 9.11.x (chế độ lược đồ chặt); `svc-sim` và `svc-cortex` dùng PyMongo; **không** Prisma | STD-66; [01 §6.4] | `style-gate` |
| 3 | Không 2dsphere và không TTL trên tập time-series | dữ liệu không gian nằm ở `geo_features` (tập thường); lưu giữ chuỗi thời gian do bộ quét xóa theo `meta.run_id` ([03 §6.8]) | STD-66; EV-003 | rà soát |
| 4 | Tên trường `snake_case` mang đơn vị | ví dụ `flow_pcu_h`, `speed_m_s`, `rain_rate_mm_h` (STD-10); mọi thời điểm kiểu BSON Date, UTC | STD-66 | TST-CON-06 |
| 5 | Không mảng tăng không giới hạn trong một tài liệu | kích thước tài liệu mục tiêu ≪ 16 MiB; ngưỡng cảnh báo 1 MiB (**U**) | STD-66 | TST-INT-02 |
| 6 | Mọi tập, chỉ mục, validator khai ở tệp có phiên bản | `infra/db/mongo/`; áp bởi job `mongo-init`; không tạo tập hay chỉ mục từ mã ứng dụng | STD-61 | `owner-check`; TST-INT-02 |
| 7 | Dựng filter từ trường đã kiểm kiểu | loại bỏ mọi khóa bắt đầu bằng `$` và khóa chứa dấu chấm từ đầu vào người dùng trước khi dựng filter | STD-62 | TST-SEC-04 |

#### 4.4.2 Danh mục tập · [03 §6.4]

| # | Tập | Loại | Chủ ghi | Chủ đọc | `timeField` | `metaField` | Độ chi tiết | Lưu giữ |
|---|---|---|---|---|---|---|---|---|
| 1 | `ts_field_edge` | time-series | `svc-sim` | `svc-api` | `ts` | `meta` | `seconds` (**U**) | theo run ([03 §6.8]) |
| 2 | `ts_field_od` | time-series | `svc-sim` | `svc-api` | `ts` | `meta` | `minutes` (**U**) | theo run |
| 3 | `ts_kpi` | time-series | `svc-sim` | `svc-api` | `ts` | `meta` | `minutes` (**U**) | theo run |
| 4 | `ts_valid` | time-series | `svc-sim` | `svc-api` | `ts` | `meta` | `seconds` (**U**) | theo run |
| 5 | `obs_traffic` | time-series | `svc-ingest` | `svc-sim`, `svc-api` | `ts` | `meta` | `minutes` (**U**) | `HCOS_RETENTION_OBS_DAYS` |
| 6 | `obs_rain` | time-series | `svc-ingest` | như trên | `ts` | `meta` | `minutes` (**U**) | như trên |
| 7 | `obs_water_level` | time-series | `svc-ingest` | như trên | `ts` | `meta` | `minutes` (**U**) | như trên |
| 8 | `obs_aq` | time-series | `svc-ingest` | như trên | `ts` | `meta` | `hours` (**U**) | như trên |
| 9 | `obs_metro` | time-series | `svc-ingest` | như trên | `ts` | `meta` | `minutes` (**U**) | như trên |
| 10 | `run_events` | thường | `svc-sim` | `svc-api` | – | – | – | theo run |
| 11 | `cortex_decisions` | thường | `svc-cortex` | `svc-api`, `svc-sim` | – | – | – | theo run |
| 12 | `citizen_reports` | thường | `svc-api` | `svc-api` | – | – | – | TTL 90 ngày trên `expires_at` (**U**, [01 §11.2]) |
| 13 | `geo_features` | thường | `svc-ingest` | mọi service | – | – | – | theo phiên bản tập dữ liệu |
| 14 | `app_logs` | thường | `svc-api`, `svc-ingest`, `svc-sim` | `svc-api` | – | – | – | TTL `HCOS_RETENTION_APPLOG_DAYS` (14 ngày) trên `expires_at` |
| 15 | `load_ledger` | thường | `svc-sim` | `svc-sim` | – | – | – | theo run |
| 16 | `schema_changes` | thường | `mongo-init` | `mongo-init` | – | – | – | vĩnh viễn |

Hàng 15 và 16 là tập **kỹ thuật** của tài liệu này (không có trong [01 §6.4]); cần ghi vào [01] ở bản vá v1.1 ([03 §13]). Độ chi tiết ảnh hưởng cỡ vùng chứa (bucket) và hiệu năng; **U**, chốt ở P1-DB-02 bằng BM-DB-01.

#### 4.4.3 Trường đo của các tập time-series · [03 §6.5]

Quy ước: `ts` là thời điểm **mô phỏng** quy ra UTC (thời gian bắt đầu kịch bản cộng giây mô phỏng) với `ts_*`; là thời điểm quan trắc UTC với `obs_*`. `meta` là tài liệu con **không đổi trong một chuỗi** (nhãn độ phân tán thấp). Dùng chung một lược đồ đo rộng (nhiều đại lượng mỗi tài liệu) để giảm số tài liệu.

| Tập | `meta` (trường: kiểu) | Trường đo (trường: kiểu · đơn vị) | Chỉ mục phụ (**U**; kiểm bằng `explain` ở P1-DB-02) |
|---|---|---|---|
| `ts_field_edge` | `run_id`: chuỗi 26 · `chunk_seq`: int32 | `edge_id`: int32 · `flow_pcu_h`: double · `speed_m_s`: double · `density_pcu_km`: double · `queue_length_m`: double · `travel_time_s`: double · `q`: int8 (0 tốt, 1 nội suy, 2 ngoài miền hợp lệ) | `{meta.run_id: 1, ts: 1}`; `{meta.run_id: 1, edge_id: 1, ts: 1}` |
| `ts_field_od` | `run_id` · `chunk_seq` | `origin_zone`: int32 · `dest_zone`: int32 · `mode`: chuỗi ∈ `car`, `motorbike`, `bus`, `metro`, `walk` · `flow_trips_h`: double | `{meta.run_id: 1, ts: 1}` |
| `ts_kpi` | `run_id` · `kpi_id`: chuỗi (ví dụ `KPI-03`) · `chunk_seq` | `value`: double (đơn vị theo định nghĩa KPI ở [07]) · `ci_low`: double · `ci_high`: double (có khi chạy ensemble) | `{meta.run_id: 1, meta.kpi_id: 1, ts: 1}` |
| `ts_valid` | `run_id` · `inv_id`: chuỗi (ví dụ `INV-02`) · `chunk_seq` | `residual`: double · `threshold`: double · `is_violation`: bool | `{meta.run_id: 1, meta.inv_id: 1, ts: 1}` |
| `obs_traffic` | `source_id`: chuỗi · `sensor_id`: chuỗi | `flow_veh_h`: double · `speed_m_s`: double · `occupancy_ratio`: double ∈ [0, 1] · `q`: int8 | `{meta.source_id: 1, meta.sensor_id: 1, ts: 1}` |
| `obs_rain` | `source_id` · `station_id`: chuỗi | `rain_rate_mm_h`: double ≥ 0 · `accum_mm`: double ≥ 0 | `{meta.source_id: 1, meta.station_id: 1, ts: 1}` |
| `obs_water_level` | `source_id` · `station_id` | `level_m`: double · `discharge_m3_s`: double (có thể vắng) | như trên |
| `obs_aq` | `source_id` · `station_id` | `pm25_ug_m3`: double ≥ 0 · `pm10_ug_m3`: double ≥ 0 | như trên |
| `obs_metro` | `source_id` · `line_id` · `station_id` | `boardings_count`: int32 · `alightings_count`: int32 · `headway_s`: double | `{meta.source_id: 1, meta.line_id: 1, meta.station_id: 1, ts: 1}` |

Ý nghĩa từng trường nghiệp vụ, đơn vị SI gốc, miền hợp lệ và độ tin cậy do [08] (DAT-HYD, DAT-TRF, DAT-OBS…) chốt; bảng này chỉ chốt **hình dạng lưu trữ**. Mã `q` = 2 gắn khi giá trị nằm ngoài miền hợp lệ của mô hình (E-SIM-012, E-VAL-006).


### 4.5 [C] Redis 8.10: không gian khóa và ngân sách bộ nhớ (nguồn [03 §7.4])

*Cấu hình redis.conf ở [03 §7.2]; ACL ở [03 §7.3]; stream và phong bì ở §3.8.*

| # | Mẫu khóa | Kiểu | Chủ ghi | Chủ đọc | TTL | Kích thước hoặc trần |
|---|---|---|---|---|---|---|
| 1 | `hcos:bus:run`, `hcos:bus:scn`, `hcos:bus:sim`, `hcos:bus:ingest`, `hcos:bus:ops` | Stream | xem [03 §7.5] | các nhóm ở [03 §7.5] | không (cắt bằng `MAXLEN ~`) | `HCOS_BUS_STREAM_MAXLEN_COUNT` = 100000 bản ghi mỗi stream |
| 2 | `hcos:dlq:<miền>` (`run`, `scn`, `sim`, `ingest`, `ops`) | Stream | consumer khi hết lượt giao | API-OPS-02, API-OPS-03 | không tự cắt; xóa khi phát lại thành công hoặc do quản trị viên | cảnh báo khi dài hơn 1000 bản ghi |
| 3 | `hcos:rt:<run_id>` | kênh Pub/Sub | `svc-sim` | `svc-api` | không bền | tin ≤ 256 KiB (**U**) |
| 4 | `hcos:idem:<nhóm>:<idempotency_key>` | chuỗi | consumer không dùng MySQL | chính consumer | `HCOS_BUS_IDEM_TTL_S` = 604800 s | khóa ≤ 160 byte, giá trị 1 byte |
| 5 | `hcos:lock:run:<run_id>` | chuỗi | worker nhận job | worker | 30 s, gia hạn mỗi 10 s | giá trị = mã chủ sở hữu (ULID) |
| 6 | `hcos:lock:sweeper` | chuỗi | tiến trình quét lưu giữ của `svc-api` | cùng | 120 s, gia hạn mỗi 40 s | một chủ tại một thời điểm |
| 7 | `hcos:rl:<phạm vi>:<chủ thể>:<cửa sổ>` | chuỗi (bộ đếm) | `svc-api` | `svc-api` | 2 × độ dài cửa sổ | bộ đếm số nguyên |
| 8 | `hcos:auth:fail:ip:<ip>`, `hcos:auth:fail:acct:<sha256 email chuẩn hóa>` | chuỗi (bộ đếm) | `svc-api` | `svc-api` | `HCOS_AUTH_LOCK_MAX_S` | bộ đếm số nguyên |
| 9 | `hcos:auth:lock:ip:<ip>`, `hcos:auth:lock:acct:<sha256>` | chuỗi | `svc-api` | `svc-api` | thời gian khóa hiện hành ([03 §8.6]) | giá trị = lần khóa thứ n |
| 10 | `hcos:ws:conn:<user_id>` | tập có thứ tự (điểm = thời điểm ping cuối) | `svc-api` | `svc-api` | làm mới mỗi ping; phần tử cũ hơn 2 × `HCOS_API_WS_PING_INTERVAL_S` bị loại | ≤ `HCOS_API_WS_MAX_CONN_PER_USER_COUNT` phần tử |
| 11 | `hcos:cache:flag:<tên>` | chuỗi | `svc-api` | `svc-api` | 30 s (**U**) | ≤ 1 KiB |
| 12 | `hcos:auth:revoked:<fam>` | chuỗi | `svc-api` | `svc-api` | `HCOS_USER_JWT_ACCESS_TTL_S` + `HCOS_USER_JWT_CLOCK_SKEW_S` = 930 s ([03 §8.2]) | giá trị = lý do thu hồi (`logout`, `reuse_detected`, `admin`) |

Ngân sách bộ nhớ (số học tay từ giả định bản ghi trung bình 0.75 KiB, **U**; đo lại ở BM-BUS-01):

| # | Thành phần | Phép tính | Kết quả (MiB) |
|---|---|---|---|
| 1 | 5 stream bus | 5 × 100000 × 0.75 KiB ÷ 1024 | 366 |
| 2 | DLQ (trần cảnh báo) | 5 × 1000 × 1 KiB ÷ 1024 (xa hơn mức này là sự cố, không phải trạng thái bình thường) | 5 |
| 3 | Khóa idempotency, bộ đếm, khóa, cache | ước lượng 200000 khóa × 0.3 KiB (**U**) | 64 |
| 4 | Bộ đệm đầu ra Pub/Sub | 4 kết nối subscribe × 16 MiB (ngưỡng cứng ở dòng 14 của [03 §7.2]) | 64 |
| 5 | Tổng | (1)+(2)+(3)+(4) | **499** |
| 6 | Biên phân mảnh | + 20 % của (5) | 599 |
| 7 | Trần cấu hình | `maxmemory` | 640 |
| 8 | Trần container | `mem_limit` của `redis` ([03 §4.10]) | 1024 |

Vượt 80 % `maxmemory` ⇒ cảnh báo ALR (doc 13); đạt trần ⇒ `noeviction` ⇒ từ chối ghi.


### 4.6 [C] Lưu giữ dữ liệu (nguồn [03 §10.1])

*Bảng thời hạn lưu giữ theo từng loại dữ liệu ở [03 §10.1.2].*

#### 4.6.1 Nguyên tắc · [03 §10.1.1]

| # | Nguyên tắc | Nội dung | Kiểm bởi |
|---|---|---|---|
| 1 | Một nguồn cho mọi thời hạn | Mọi thời hạn là biến `HCOS_RETENTION_*` ([03 §3.8]) hoặc biến riêng đã nêu (`HCOS_BUS_IDEM_TTL_S`, `HCOS_API_IDEMPOTENCY_TTL_S`); mã nguồn **không** chứa số ngày; số liệu trong các bảng của mục này là **giá trị khởi điểm** | `infra-lint` ([03 §4.14]); [03 §10.6] mục 1 |
| 2 | Quan hệ giữa các thời hạn được kiểm | 13 quan hệ ở [03 §10.1.3]; vi phạm ⇒ `infra-lint` đỏ và service từ chối khởi động (cùng cách với [03 §9.3.3]) | [03 §10.6] mục 1 |
| 3 | Dữ liệu dẫn xuất xóa trước, nguồn sự thật xóa sau | Với một run: dữ liệu Mongo và hàng MySQL hết hạn ở `HCOS_RETENTION_RUN_DAYS`; thư mục artifact (nguồn sự thật, [01 §12.3]) sống thêm `HCOS_RETENTION_ARTIFACT_GRACE_DAYS` để nạp lại (job `reindex`, [03 §6.7]) nếu xóa nhầm | [03 §10.6] mục 4 |
| 4 | Chỉ xóa cái đã kết thúc | **không bao giờ** xóa run `queued`, `starting`, `running`, `paused`; hàng `outbox_events` chưa phát; thư mục artifact của run còn hoạt động | [03 §10.6] mục 4, 5 |
| 5 | Giữ khi nghi ngờ | thiếu dữ liệu, đọc lỗi, `manifest.json` hoặc `artifacts.json` hỏng, không giữ được khóa quét, cờ `retention.freeze` bật (cờ mới, [03 §13.4]) hoặc `HCOS_RETENTION_SWEEP_ENABLED` = false ⇒ **không xóa**; lỗi làm bộ quét bỏ qua mục đó chứ không làm nó xóa | [03 §10.6] mục 4, 6 |
| 6 | Xóa theo lô nhỏ, có hạn, lặp lại được | lô `HCOS_RETENTION_BATCH_COUNT` hàng; mỗi lượt tối đa `HCOS_RETENTION_PASS_MAX_S`; mọi bước idempotent; dừng giữa chừng thì lượt sau làm tiếp | [03 §10.6] mục 4 |
| 7 | Xóa hàng loạt để lại dấu vết | mỗi nhiệm vụ trong mỗi lượt ghi **một** hàng `audit_log` (`action` = `retention.sweep`, `resource_type` = tên nhiệm vụ, `outcome`, `details` = số đã xóa và thời gian chạy; không chứa định danh người dùng) | [03 §10.6] mục 4 |
| 8 | Xóa thật, không đánh dấu | dữ liệu cá nhân hết hạn (token, báo cáo công dân, nhật ký ứng dụng) bị xóa vật lý; ẩn danh hóa tài khoản là ngoại lệ duy nhất, nêu ở [03 §5.5] | TST-E2E-06; bộ quét lưu giữ ở [03 §10.6] hàng 5 |


## 5. Thiết kế API

Chương này trả lời: **bên ngoài nhìn thấy gì**: địa chỉ, định dạng, mã lỗi, danh mục điểm cuối, kênh thời gian thực. Hai tầng có cùng gốc `/api/v1` nhưng khác phong bì lỗi và cách phân trang; bảng dưới là chỗ so sánh duy nhất.

### 5.1 [B+C] Quy ước chung của hai tầng

| # | Hạng mục | Tầng B | Tầng C | Nguồn |
|---|---|---|---|---|
| 1 | địa chỉ gốc | `/api/v1`; `/healthz` và `/readyz` ở gốc | `/api/v1`; đổi phá vỡ ⇒ `/api/v2` | [21 §6.1]; [01 §8.1] |
| 2 | hợp đồng | `docs/API.md` và `docs/limits.json` (TV2 giữ) | OpenAPI 3.x ở `packages/contracts/openapi/` là nguồn sự thật; `shared-types` sinh từ đó | [21 §11.3]; [01 §8.1] |
| 3 | phong bì thành công | `{data}` hoặc `{data, meta}`; 204 không thân | `{data, meta}` | như trên |
| 4 | phong bì lỗi | `{error:{code,message,details,requestId}}`, mã chữ hoa gạch dưới | problem+json (RFC 9457) `{type,title,status,code,detail,trace_id,errors[]}`, mã `E-*` | như trên |
| 5 | phân trang | `page` và `limit` (1–50, mặc định 12) | cursor: `?cursor=&limit=` (mặc định 50, tối đa 200) | [21 §6.2]; [01 §8.1] |
| 6 | xác thực | `Authorization: Bearer <access JWT>` | Bearer (client không phải trình duyệt) hoặc cookie HttpOnly với `X-CSRF-Token` | |
| 7 | idempotency | không có tiêu đề riêng | `Idempotency-Key` bắt buộc cho POST tạo mới, lưu 24 giờ | |
| 8 | mã yêu cầu và vết | `X-Request-Id` (nhận nếu hợp lệ, không thì sinh UUID) | `traceparent` và `trace_id` | |
| 9 | giới hạn tốc độ | 429 kèm `Retry-After` | `RateLimit-*` kèm `Retry-After` | |
| 10 | thời gian và đơn vị | ISO 8601 UTC | ISO 8601 `Z`; tên trường mang đơn vị (`depth_m`) | |

### 5.2 [B] API REST của btl-api: quy ước, danh sách, mã lỗi, 40 điểm cuối, đối tượng trả về (nguồn [21 §6])

#### 5.2.1 Quy ước chung · [21 §6.1]

| # | Mục | Quy ước |
|---|---|---|
| 1 | địa chỉ gốc | `/api/v1` cho mọi điểm cuối nghiệp vụ; `/healthz` và `/readyz` ở gốc (không phiên bản) |
| 2 | định dạng | JSON UTF-8; `Content-Type: application/json` bắt buộc với POST, PUT, PATCH có thân (sai ⇒ 415); thân tối đa `BTL_BODY_LIMIT_KB` = 100 KB (vượt ⇒ 413) |
| 3 | xác thực | tiêu đề `Authorization: Bearer <accessToken>`; điểm cuối công khai không bắt buộc, điểm cuối "đăng nhập tùy chọn" (RP2) đọc nếu có |
| 4 | phong bì thành công | một tài nguyên: `{ "data": {…} }`; danh sách: `{ "data": […], "meta": {…} }`; 204 không có thân |
| 5 | phong bì lỗi | `{ "error": { "code", "message", "details", "requestId" } }`; `message` tiếng Việt cho người dùng; `details` là mảng `{path, message}` chỉ có ở 422; **không** bao giờ chứa dấu vết ngăn xếp |
| 6 | mã định danh | chuỗi `ObjectId` 24 ký tự hex ở trường `id`; định dạng sai ⇒ 400 `INVALID_ID` |
| 7 | thời gian | ISO 8601 UTC, ví dụ `2026-11-17T08:30:00.000Z` |
| 8 | trường lạ | thân yêu cầu chứa trường không khai báo ⇒ 422 (`strict`); chống gán thuộc tính hàng loạt |
| 9 | tạo mới | 201, kèm tiêu đề `Location: /api/v1/<tài nguyên>/<id>` |
| 10 | xóa | 204 không thân; riêng VT2 trả 200 kèm số phiếu mới (RFC 9110 mục 9.3.5 cho phép 200 khi phản hồi mô tả kết quả; **T**) |
| 11 | bộ nhớ đệm | `Cache-Control: no-store` cho `/auth`, `/users`, `/staff`; `no-cache` (kiểm lại bằng ETag mặc định của Express) cho GET công khai |
| 12 | mã yêu cầu | nhận tiêu đề `X-Request-Id` nếu khớp `^[A-Za-z0-9_-]{8,64}$`, nếu không tự sinh UUID; trả lại trong phản hồi và trong `error.requestId` |
| 13 | giới hạn tốc độ | bật `standardHeaders`, tắt `legacyHeaders`; khi vượt: 429 kèm `Retry-After`; số liệu ở [21 §7.5] |
| 14 | Express 5 | `req.query` chỉ đọc (**T**) ⇒ kết quả kiểm lưu ở `res.locals.input`; ký tự đại diện đường dẫn phải có tên (`/*tên`); lỗi trong hàm bất đồng bộ tự chuyển tới middleware lỗi (không cần bao `try/catch`) |

#### 5.2.2 Danh sách: phân trang, lọc, sắp xếp, tìm kiếm · [21 §6.2]

Áp dụng cho US1, RP6, RP7, RP8, CM1 (tham số có hiệu lực theo từng điểm cuối).

| # | Tham số | Kiểu và giới hạn | Mặc định | Ý nghĩa |
|---|---|---|---|---|
| 1 | `page` | số nguyên ≥ 1; `page × limit` ≤ 10 000 | 1 | trang (phân trang `skip` và `limit`) |
| 2 | `limit` | số nguyên 1–50 | 12 (CM1: 20) | số phần tử mỗi trang |
| 3 | `sort` | một giá trị trong danh sách cho phép của điểm cuối; tiền tố `-` là giảm dần | RP7: `-createdAt` | luôn thêm `_id` làm khóa phụ để thứ tự ổn định |
| 4 | `q` | chuỗi 1–100 ký tự | rỗng | RP7, RP6: chuẩn hóa như `searchKey` rồi tìm **chứa** bằng biểu thức chính quy đã thoát ký tự đặc biệt; US1: tìm trong `email` và `fullName` (không phân biệt hoa thường) |
| 5 | `status` | một hoặc nhiều giá trị ngăn cách bằng dấu phẩy, thuộc 5 trạng thái | RP6: `new,received,in_progress`; RP7: tất cả | lọc |
| 6 | `category`, `area` | `ObjectId` | rỗng | lọc theo loại, khu vực |
| 7 | `from`, `to` | ngày ISO 8601; `from` ≤ `to`; khoảng ≤ 366 ngày | rỗng | lọc theo `createdAt` (bao gồm hai đầu) |
| 8 | `overdue` | `true` | rỗng | RP6: chỉ việc mở có `dueAt` < bây giờ |
| 9 | `role`, `status` (US1) | như [21 §5.3] | rỗng | lọc người dùng |

`meta` của danh sách: `{ page, limit, total, totalPages, hasNext }`; `total` đếm bằng `countDocuments` với cùng bộ lọc (chính xác; chấp nhận ở quy mô dưới 100 000 bản ghi).

Danh sách trả **bản tóm tắt** phản ánh: `id, title, summary` (200 ký tự đầu của `description`), `category{id,code,name}`, `area{id,code,name}`, `status`, `voteCount`, `commentCount`, `createdAt`, `dueAt`, `reporter{displayName}`; không có `statusHistory`, không có `imageUrls` ngoài ảnh đầu tiên (`thumbnailUrl`).

#### 5.2.3 Mã lỗi và ánh xạ · [21 §6.3]

| # | `error.code` | HTTP | Khi nào | RFC |
|---|---|---|---|---|
| 1 | `BAD_REQUEST` | 400 | JSON hỏng; tham số truy vấn sai kiểu | RFC 9110 mục 15.5.1 (**T**) |
| 2 | `INVALID_ID` | 400 | `ObjectId` sai định dạng (lỗi `CastError`) | như trên |
| 3 | `UNAUTHENTICATED` | 401 | thiếu, sai chữ ký, sai `iss` hoặc `aud` của access token | mục 15.5.2 |
| 4 | `TOKEN_EXPIRED` | 401 | access token hết hạn ⇒ giao diện gọi AU3 rồi thử lại | mục 15.5.2 |
| 5 | `INVALID_CREDENTIALS` | 401 | AU2 sai email hoặc mật khẩu (cùng một thông điệp cho cả hai) | mục 15.5.2 |
| 6 | `REFRESH_INVALID` | 401 | refresh token không có, hết hạn hoặc đã thu hồi | mục 15.5.2 |
| 7 | `REFRESH_REUSED` | 401 | refresh token đã xoay vòng bị dùng lại ⇒ thu hồi **cả họ** | mục 15.5.2 |
| 8 | `ACCOUNT_LOCKED` | 403 | người dùng `locked` | mục 15.5.4 |
| 9 | `FORBIDDEN` | 403 | thiếu vai trò, hoặc bình chọn phản ánh của chính mình | mục 15.5.4 |
| 10 | `NOT_OWNER` | 403 | sửa hoặc xóa tài nguyên không phải của mình | mục 15.5.4 |
| 11 | `NOT_FOUND` | 404 | không có tài nguyên hoặc đường dẫn | mục 15.5.5 |
| 12 | `DUPLICATE_KEY` | 409 | trùng khóa duy nhất (email, mã khu vực, mã loại); lỗi Mongo 11000 | mục 15.5.10 |
| 13 | `IN_USE` | 409 | xóa khu vực hoặc loại sự cố đang được dùng | mục 15.5.10 |
| 14 | `HAS_ACTIVITY` | 409 | xóa người dùng đã có hoạt động | mục 15.5.10 |
| 15 | `LAST_ADMIN` | 409 | thao tác làm mất admin `active` cuối cùng | mục 15.5.10 |
| 16 | `INVALID_STATE` | 409 | sửa hoặc xóa phản ánh khi trạng thái khác `new` (với công dân) | mục 15.5.10 |
| 17 | `INVALID_TRANSITION` | 409 | chuyển trạng thái không hợp lệ; thân có `allowed` | mục 15.5.10 |
| 18 | `PAYLOAD_TOO_LARGE` | 413 | thân vượt giới hạn | mục 15.5.14 |
| 19 | `UNSUPPORTED_MEDIA_TYPE` | 415 | `Content-Type` không phải JSON | mục 15.5.16 |
| 20 | `VALIDATION_FAILED` | 422 | không qua kiểm schema, trường lạ, tham chiếu không hợp lệ, mật khẩu hiện tại sai (US7) | mục 15.5.21 |
| 21 | `RATE_LIMITED` | 429 | vượt hạn mức | RFC 6585 mục 4 (**T**) |
| 22 | `INTERNAL` | 500 | lỗi không lường trước; thông điệp chung, không lộ chi tiết | mục 15.6.1 |
| 23 | `SERVICE_UNAVAILABLE` | 503 | `/readyz` khi mất kết nối CSDL | mục 15.6.4 |

Thứ tự middleware (từ ngoài vào trong): (1) gán `requestId`; (2) nhật ký yêu cầu (pino-http, che `authorization`, `password`, `refreshToken`); (3) `helmet`; (4) CORS theo danh sách trắng; (5) giới hạn tốc độ toàn cục; (6) đọc JSON với giới hạn kích thước; (7) kiểm `Content-Type`; (8) tuyến: [giới hạn tốc độ riêng] → [xác thực] → [phân quyền] → [kiểm schema] → bộ điều khiển; (9) middleware "không tìm thấy" ⇒ 404 `NOT_FOUND`; (10) middleware lỗi.

Middleware lỗi ánh xạ theo thứ tự sau (khớp đầu tiên thắng):

| # | Nguồn lỗi | Ra |
|---|---|---|
| 1 | lỗi nghiệp vụ tự định nghĩa (`AppError` mang `code`, `http`, `message`, `details`) | đúng mã đó |
| 2 | lỗi kiểm schema (`ZodError`) | 422 `VALIDATION_FAILED`, `details` từ danh sách vấn đề |
| 3 | lỗi Mongoose `ValidationError` | 422 `VALIDATION_FAILED` (lưới an toàn; bình thường đã bị chặn ở bước 2) |
| 4 | lỗi Mongoose `CastError` | 400 `INVALID_ID` |
| 5 | lỗi Mongo trùng khóa (mã 11000) | 409 `DUPLICATE_KEY`, `details` nêu tên trường từ `keyValue` |
| 6 | lỗi JWT: hết hạn (`JWTExpired` của `jose`) | 401 `TOKEN_EXPIRED` |
| 7 | lỗi JWT khác (`JOSEError`) | 401 `UNAUTHENTICATED` |
| 8 | lỗi đọc thân: `entity.too.large` | 413 `PAYLOAD_TOO_LARGE` |
| 9 | lỗi đọc thân: `entity.parse.failed` | 400 `BAD_REQUEST` |
| 10 | lỗi đọc thân: kiểu nội dung hoặc bộ ký tự không hỗ trợ | 415 `UNSUPPORTED_MEDIA_TYPE` |
| 11 | còn lại | 500 `INTERNAL`; ghi nhật ký mức `error` kèm ngăn xếp và `requestId`; thân trả về **không** có chi tiết |

#### 5.2.4 Danh mục điểm cuối · [21 §6.4]

Quy ước cột "Quyền": `G` khách, `C` công dân, `O` cán bộ, `A` quản trị; "chủ" là người tạo tài nguyên. `AuthResult` = `{ user, accessToken, refreshToken, tokenType: "Bearer", expiresIn: 900 }`. Mọi điểm cuối có 422 khi thân hay tham số sai schema và 429 khi vượt hạn mức; bảng chỉ liệt kê lỗi **đặc thù**.

**Nhóm xác thực (S1)**

| # | Phương thức và đường dẫn | Quyền | Đầu vào | Thành công | Lỗi đặc thù |
|---|---|---|---|---|---|
| AU1 | `POST /auth/register` | G | `email`, `password`, `fullName`, `phone?` | 201 `AuthResult` | 409 `DUPLICATE_KEY` |
| AU2 | `POST /auth/login` | G | `email`, `password` | 200 `AuthResult` | 401 `INVALID_CREDENTIALS`; 403 `ACCOUNT_LOCKED` |
| AU3 | `POST /auth/refresh` | G (cầm refresh token) | `refreshToken` | 200 `AuthResult` mới (xoay vòng) | 401 `REFRESH_INVALID`, `REFRESH_REUSED`; 403 `ACCOUNT_LOCKED` |
| AU4 | `POST /auth/logout` | G (cầm refresh token) | `refreshToken` | 204 (thu hồi cả họ; lặp lại vẫn 204) | – |
| AU5 | `GET /auth/me` | C, O, A | – | 200 `{ user }` | 401 |

**Nhóm người dùng (S1)**

| # | Phương thức và đường dẫn | Quyền | Đầu vào | Thành công | Lỗi đặc thù |
|---|---|---|---|---|---|
| US1 | `GET /users` | A | truy vấn: `page`, `limit`, `sort` (`createdAt`, `email`, `fullName`), `q`, `role`, `status` | 200 danh sách | 401, 403 |
| US2 | `POST /users` | A | `email`, `password`, `fullName`, `role`, `areaId?`, `phone?` | 201 `{ user }` | 409 `DUPLICATE_KEY` |
| US3 | `GET /users/:id` | A | – | 200 `{ user }` | 400, 404 |
| US4 | `PATCH /users/:id` | A | một hoặc nhiều của `fullName`, `phone`, `role`, `status`, `areaId` | 200 `{ user }` | 404; 409 `LAST_ADMIN`; khi `status`→`locked` hoặc đổi `role` ⇒ thu hồi mọi refresh token của người đó |
| US5 | `DELETE /users/:id` | A | – | 204 | 404; 409 `HAS_ACTIVITY`, `LAST_ADMIN` (kể cả tự xóa mình) |
| US6 | `PATCH /users/me` | C, O, A | `fullName?`, `phone?`, `avatarUrl?` | 200 `{ user }` | 401 |
| US7 | `POST /users/me/password` | C, O, A | `currentPassword`, `newPassword` | 204; thu hồi **mọi** refresh token của người dùng ⇒ giao diện xóa phiên và chuyển tới M1 | 422 khi mật khẩu hiện tại sai (không dùng 401 để giao diện không tự đăng xuất) |

**Nhóm danh mục (S2)**

| # | Phương thức và đường dẫn | Quyền | Đầu vào | Thành công | Lỗi đặc thù |
|---|---|---|---|---|---|
| AR1 | `GET /areas` | G | truy vấn `all=true` (chỉ có hiệu lực với A, hiện cả mục ẩn) | 200 `{ data: […] }` (không phân trang, tối đa 200) | – |
| AR2 | `POST /areas` | A | `code`, `name`, `description?` | 201 `{ area }` | 409 `DUPLICATE_KEY` |
| AR3 | `PATCH /areas/:id` | A | `name?`, `description?`, `isActive?` (`code` bất biến: gửi `code` ⇒ 422) | 200 `{ area }` | 404 |
| AR4 | `DELETE /areas/:id` | A | – | 204 | 404; 409 `IN_USE` |
| CT1 | `GET /categories` | G | `all=true` như AR1 | 200 `{ data: […] }` | – |
| CT2 | `POST /categories` | A | `code`, `name`, `group`, `slaHours?`, `description?` | 201 `{ category }` | 409 `DUPLICATE_KEY` |
| CT3 | `PATCH /categories/:id` | A | `name?`, `group?`, `slaHours?`, `description?`, `isActive?` | 200 `{ category }` | 404 |
| CT4 | `DELETE /categories/:id` | A | – | 204 | 404; 409 `IN_USE` |

**Nhóm phản ánh (S3 và S4)**

| # | Phương thức và đường dẫn | Quyền | Đầu vào | Thành công | Lỗi đặc thù | Lát cắt |
|---|---|---|---|---|---|---|
| RP1 | `POST /reports` | C, O, A | `title`, `description`, `categoryId`, `areaId`, `addressText?`, `lat?`, `lng?`, `imageUrls?`, `isAnonymous?` | 201 `{ report }` | 422 khi loại hoặc khu vực không tồn tại hoặc đã ẩn | S3 |
| RP2 | `GET /reports/:id` | G (đăng nhập tùy chọn) | – | 200 `{ report, viewer }` ([21 §6.5]) | 400, 404 | S3 |
| RP3 | `PATCH /reports/:id` | chủ khi `new`; A | tập con của trường RP1 | 200 `{ report }` | 403 `NOT_OWNER`; 404; 409 `INVALID_STATE` | S3 |
| RP4 | `DELETE /reports/:id` | chủ khi `new`; A | – | 204; xóa kèm bình luận và bình chọn | 403 `NOT_OWNER`; 404; 409 `INVALID_STATE` | S3 |
| RP5 | `POST /reports/:id/status` | O, A | `to`, `note?` (bắt buộc ở các lần chuyển ghi trong [21 §4.4]) | 200 `{ report }` | 404; 409 `INVALID_TRANSITION`; 422 thiếu ghi chú | S3 |
| RP6 | `GET /staff/reports` | O, A | truy vấn `page`, `limit`, `status`, `area`, `category`, `overdue`, `q`; sắp mặc định `dueAt` tăng dần | 200 danh sách (kèm thông tin liên hệ người gửi) | 401, 403 | S3 |
| RP7 | `GET /reports` | G | truy vấn `page`, `limit`, `sort` (`createdAt`, `voteCount`, `dueAt`), `q`, `status`, `category`, `area`, `from`, `to` | 200 danh sách tóm tắt | – | S4b |
| RP8 | `GET /users/me/reports` | C, O, A | truy vấn `page`, `limit`, `status` | 200 danh sách tóm tắt | 401 | S4a |

**Nhóm bình luận, bình chọn, thống kê (S4)**

| # | Phương thức và đường dẫn | Quyền | Đầu vào | Thành công | Lỗi đặc thù |
|---|---|---|---|---|---|
| CM1 | `GET /reports/:id/comments` | G | `page`, `limit` (mặc định 20, tối đa 50); sắp cũ trước | 200 danh sách | 404 |
| CM2 | `POST /reports/:id/comments` | C, O, A | `content` | 201 `{ comment }`; `commentCount` +1 | 404; 422 |
| CM3 | `PATCH /comments/:id` | tác giả | `content` | 200 `{ comment }` (đặt `editedAt`) | 403 `NOT_OWNER`; 404 |
| CM4 | `DELETE /comments/:id` | tác giả; O; A | – | 204; `commentCount` −1 | 403; 404 |
| VT1 | `PUT /reports/:id/vote` | C, O, A | – | 200 `{ voteCount, hasVoted: true }` (lặp lại không đổi số đếm) | 403 `FORBIDDEN` khi là phản ánh của chính mình; 404 |
| VT2 | `DELETE /reports/:id/vote` | C, O, A | – | 200 `{ voteCount, hasVoted: false }` (lặp lại vẫn 200) | 404 |
| ST1 | `GET /stats/overview` | G | `from?`, `to?` | 200 `{ totals{all,new,received,in_progress,resolved,rejected}, openOverdue, avgResolutionHours, resolutionRate }` | – |
| ST2 | `GET /stats/by-category` | G | `from?`, `to?` | 200 mảng `{ categoryId, code, name, total, open, resolved, overdue }` | – |
| ST3 | `GET /stats/by-area` | G | `from?`, `to?` | 200 mảng `{ areaId, code, name, total, open, resolved, overdue }` | – |
| ST4 | `GET /stats/timeseries` | G | `days` (7–90, mặc định 30) | 200 mảng `{ date, created, resolved }` đủ mọi ngày (ngày trống là 0), múi giờ `Asia/Ho_Chi_Minh` | – |

**Nhóm sức khỏe (gốc, không tiền tố `/api/v1`)**

| # | Phương thức và đường dẫn | Quyền | Thành công | Lỗi đặc thù |
|---|---|---|---|---|
| HL1 | `GET /healthz` | G | 200 `{ status: "ok" }`; **không** đụng CSDL (dùng cho kiểm tra sống của Render) | – |
| HL2 | `GET /readyz` | G | 200 `{ status: "ready", db: "up" }` | 503 `SERVICE_UNAVAILABLE` khi `ping` CSDL thất bại |

Tổng cộng **40** điểm cuối: AU 5, US 7, AR 4, CT 4, RP 8, CM 4, VT 2, ST 4, HL 2.

#### 5.2.5 Đối tượng trả về và luồng chính · [21 §6.5]

`viewer` của RP2 (chỉ có nghĩa khi đã đăng nhập; khách nhận tất cả `false`): `{ isOwner, canEdit, canDelete, hasVoted, canChangeStatus, allowedTransitions }`, trong đó `allowedTransitions` lấy từ bảng [21 §4.4] theo trạng thái hiện tại và vai của người xem. Thông tin người gửi trong `report.reporter`: `{ displayName }` cho mọi người; `{ id, displayName, email, phone }` chỉ cho cán bộ và admin (RP2, RP6); khi `isAnonymous` là `true`, khách và công dân khác thấy `displayName` = "Ẩn danh".

| # | Luồng | Các bước |
|---|---|---|
| 1 | đăng nhập | AU2 ⇒ so khớp bcrypt (khi email không tồn tại vẫn so với một băm giả để thời gian phản hồi không lộ email có hay không) ⇒ cấp access JWT 15 phút và refresh token ngẫu nhiên 32 byte (mã hóa base64url) ⇒ lưu băm SHA-256 của refresh token cùng `familyId` mới ⇒ trả `AuthResult` |
| 2 | gọi API khi access token hết hạn | mọi điểm cuối đăng nhập trả 401 `TOKEN_EXPIRED` ⇒ giao diện gọi AU3 **một lần** (khóa chống gọi song song, [21 §8.3]) ⇒ nhận cặp token mới ⇒ thử lại yêu cầu ban đầu một lần ⇒ nếu AU3 lỗi, xóa phiên và chuyển tới M1 |
| 3 | làm mới | AU3 ⇒ tìm theo băm; không thấy ⇒ 401 `REFRESH_INVALID`; thấy nhưng `revokedAt` đã đặt ⇒ **thu hồi cả họ** và 401 `REFRESH_REUSED`; hợp lệ ⇒ đặt `revokedAt` và `replacedByHash` cho token cũ, tạo token mới cùng `familyId`, trả cặp mới |
| 4 | tạo phản ánh | RP1 ⇒ kiểm schema ⇒ kiểm `categoryId`, `areaId` tồn tại và đang hoạt động ⇒ làm tròn `lat`, `lng` ⇒ tính `dueAt`, `searchKey` ⇒ ghi với `status: new`, `statusHistory` rỗng, bộ đếm 0 ⇒ 201 |
| 5 | chuyển trạng thái | RP5 ⇒ kiểm vai ⇒ tra bảng [21 §4.4] ⇒ cập nhật có điều kiện (`status` hiện tại phải đúng giá trị đọc được) kèm thêm phần tử `statusHistory` ⇒ không khớp bản ghi thì phân biệt 404 (không tồn tại) và 409 (đã đổi trạng thái) ⇒ trả phản ánh mới |
| 6 | bình chọn | VT1 ⇒ chủ phản ánh ⇒ 403; thêm bản ghi `votes` (khóa duy nhất) ⇒ nếu tạo mới thì `$inc` `voteCount` +1; nếu đã có (lỗi trùng) thì giữ nguyên ⇒ trả số đếm hiện tại |
| 7 | xóa phản ánh | RP4 ⇒ kiểm chủ và `new` (hoặc A) ⇒ xóa phản ánh ⇒ xóa các `comments` và `votes` của nó ⇒ 204 |


### 5.3 [C] API của City OS: quy ước, danh mục API-*, WebSocket, ma trận quyền (nguồn [01 §8])

#### 5.3.1 Quy ước chung · [01 §8.1]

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

#### 5.3.2 Danh mục API (định nghĩa duy nhất) · [01 §8.2]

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
| API-WS-01 | GET `/ws` (nâng cấp WebSocket, subprotocol `hcos.v1`) | any auth | P4 | luồng tiến độ/delta/sự kiện ([01 §8.3]) |
| API-SIM-01 | POST `/internal/sim/v1/runs/preflight` | service | P2 | **admission check**: schema, hash dataset, ngân sách; **không** xếp hàng (ghi đè R2, ADR-038) |
| API-SIM-02 | POST `/internal/sim/v1/runs/{runId}/control` | service | P4 | pause/resume/cancel/đổi tốc độ |
| API-SIM-03 | GET `/internal/sim/v1/runs/{runId}/status` | service | P2 | trạng thái/tiến độ (dự phòng polling) |
| API-CRT-01 | POST `/internal/cortex/v1/propose` | service | P7 | đề xuất hành động trong tập an toàn; timeout ⇒ fallback |
| API-CRT-02 | POST `/internal/cortex/v1/parse-scenario` | service | P7 | NL → JSON (MOD-LLM) |
| API-CRT-03 | GET `/internal/cortex/v1/decisions/{decisionId}` | service | P7 | tra cứu decision log (lý do + bằng chứng) |

#### 5.3.3 Giao thức WebSocket (API-WS-01) · [01 §8.3]

| Mục | Quy định |
|---|---|
| Xác thực | cookie HttpOnly (trình duyệt) hoặc header `Authorization` (client khác); **cấm** token trên query string (lộ vào log). Hết hạn ⇒ server đóng mã `4401`, client refresh rồi nối lại |
| Client → server | `subscribe{run_id, channels[]}` · `unsubscribe{run_id}` · `resync{run_id}` · `ping` |
| Server → client | `hello{server_time, limits}` · `delta{run_id, sim_time_s, seq, batch[{field, id, value}]}` · `progress{run_id, sim_time_s, rtf}` · `event{type, payload}` · `resync{snapshot_ref}` · `error{code}` · `pong` |
| Tuần tự | `seq` tăng đơn điệu theo run; client phát hiện khuyết ⇒ gửi `resync` |
| Giới hạn | ≤ 5 subscription/kết nối; khung ≤ 1 MB; ping mỗi 30 s; delta ≤ 2 Hz; consumer chậm bị bỏ delta cũ ([01 §7.4]) |
| Phân quyền | subscribe run phải qua cùng kiểm tra quyền như `GET /runs/{id}` |

#### 5.3.4 Ma trận quyền theo tài nguyên · [01 §8.4]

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


### 5.4 [C] Mô hình lỗi và danh mục mã E-* (nguồn [03 §9.1])

*Danh mục đầy đủ 62 mã E-* ở [03 §9.1.3]; họ mã gói ngành (27 mã giữ chỗ) ở [03 §9.1.5]; vòng đời mã lỗi ở [03 §9.1.6].*

#### 5.4.1 Quy ước chung · [03 §9.1.1]

| # | Quy ước | Nội dung |
|---|---|---|
| 1 | Phong bì lỗi HTTP | Mọi lỗi do `svc-api` trả có `Content-Type: application/problem+json` theo RFC 9457 (**W**) và các thành viên `type`, `title`, `status`, `code`, `detail`, `trace_id`; thêm `errors[]` hoặc `reason` khi mã yêu cầu. Không dùng `instance`. Khớp STD-70 |
| 2 | `type` | `urn:hcos:error:<slug>` với `<slug>` là cột "Slug" của mã; là định danh, không phải địa chỉ tra cứu; không dùng `about:blank` |
| 3 | `title` | chuỗi tiếng Anh cố định theo slug (ví dụ `Invalid request`), không đổi theo ngữ cảnh |
| 4 | `status` | bằng đúng mã trạng thái HTTP của phản hồi |
| 5 | `code` | một mã `E-<MIỀN>-<nnn>` của [03 §9.1.3]; riêng lỗi 500 không lường trước: `code` = `INTERNAL`, `type` = `urn:hcos:error:internal`, `detail` = `Internal error.`; chi tiết chỉ ở log (STD-74); mỗi lần 500 là một khuyết tật cần xử lý, không phải một mã trong danh mục |
| 6 | `detail` | thông điệp tiếng Anh theo mẫu ở cột "Thông điệp"; được thêm **giá trị giới hạn công khai** (ví dụ `2097152`); **không** chứa ngăn xếp, SQL, đường dẫn nội bộ, token, bí mật, email hay định danh của người khác ([03 §8.11]). Giao diện ánh xạ `code` sang câu địa phương (vi, en); **không** phân tích `detail` |
| 7 | `trace_id` | 32 ký tự thập lục phân của W3C Trace Context (**W**), luôn có, cùng giá trị với `traceparent` của yêu cầu |
| 8 | `errors[]` | chỉ cho lỗi kiểm hợp lệ (E-API-001, E-SIM-001, nhóm E-DAT, E-SPF-001, E-HAZ-001, E-HAZ-002, E-STR-001); mỗi phần tử `{pointer, detail}` và tùy chọn `code` (mã chi tiết hoặc mã ngành); `pointer` là JSON Pointer RFC 6901 (**W**) tới trường lỗi; tối đa 50 phần tử (**U**; VERIFY-BEFORE-USE), phần còn lại cắt và ghi `truncated` ở `detail` |
| 9 | `reason` | chỉ E-AUTH-003: `role`, `csrf` hoặc `origin` ([03 §8.3], [03 §8.9]) |
| 10 | Tiêu đề kèm theo | 401 ⇒ `WWW-Authenticate: Bearer realm="hcos"` (RFC 9110 mục 15.5.2, **W**); 429 và 503 biết thời điểm thử lại ⇒ `Retry-After` là số giây nguyên (RFC 9110 mục 10.2.3, **W**); 429 thêm `RateLimit-*` ([03 §9.2.3]) |
| 11 | Một bộ lọc lỗi, log một lần | mỗi service có **một** bộ lọc lỗi ở biên sinh phản hồi và ghi log **một** lần ở mức của cột "Log"; tầng trong ném lỗi có mã và `cause`, không log lại (STD-40, STD-70) |
| 12 | Mức log | `info`: lỗi do yêu cầu, bình thường; `warn`: liên quan bảo mật, quá hạn mức hoặc từ chối nghiệp vụ cần theo dõi; `error`: sự cố hệ thống cần người xem. Mỗi lần phát tăng bộ đếm `error_code` theo mã ([03 §11]) |
| 13 | Lỗi không qua HTTP | lỗi của run, job ingest, bước mô phỏng được ghi ở `runs.error_code` hoặc `ingest_jobs.error_code` ([03 §5.5], [03 §5.6]; `VARCHAR(16)` đủ cho mọi mã) và ở tải trọng sự kiện EVT-RUN-08, EVT-VAL-01, EVT-ING-01; cột "HTTP" của mã đó là `—` |
| 14 | Bí danh mã ngành | khi một mã ngành là bí danh của mã lõi (ví dụ E-SPF-002 là bí danh của E-SIM-010), `code` ở phản hồi và `runs.error_code` là **mã lõi**; mã ngành đi kèm ở `errors[].code` (HTTP) và trường `alias` của sự kiện và log. Mã ngành không có bí danh là `code` của chính nó |
| 15 | Nghĩa của cột "Thử lại" | `không`: lặp lại nguyên văn không đổi kết quả, phải sửa yêu cầu hay trạng thái; `có`: thử lại nguyên văn được sau thời gian chờ (`Retry-After` hoặc [03 §9.4]); `tùy`: điều kiện ghi trong ô; `—`: không phải phản hồi HTTP |

#### 5.4.2 Lớp lỗi và trạng thái HTTP · [03 §9.1.2]

| # | Lớp | Trạng thái | Mã | Ý nghĩa với client |
|---|---|---|---|---|
| 1 | Yêu cầu sai cấu trúc | 400 | E-API-001 | sửa yêu cầu theo `errors[]` |
| 2 | Quá cỡ, sai kiểu nội dung | 413; 415 | E-API-005; E-API-007 | giảm cỡ; đổi `Content-Type` |
| 3 | Đúng cấu trúc nhưng sai nghĩa | 422 | E-API-004; E-SIM-001, 002, 008, 010, 011, 007 (lúc tạo run); nhóm E-DAT; E-ING-003, 004; E-SPF-001, 002, 003, 006; E-HAZ-001, 002, 004; E-STR-001, 004 | sửa nội dung; lặp lại nguyên văn vô ích |
| 4 | Chưa xác thực hoặc phiên hỏng | 401 | E-AUTH-001, 002, 004 | đăng nhập hoặc làm mới ([03 §8.2]) |
| 5 | Không đủ quyền | 403; 404 | E-AUTH-003, 005; E-API-002 | 403 khi đối tượng thấy được mà không đủ quyền; 404 khi không được phép biết đối tượng có tồn tại (BOLA, [03 §8.9]) |
| 6 | Xung đột trạng thái | 409 | E-API-003 | tải lại trạng thái rồi quyết định |
| 7 | Vượt giới hạn | 429 | E-API-006; E-AUTH-006 | chờ `Retry-After` |
| 8 | Phụ thuộc hỏng hoặc quá hạn | 503; 504 | E-API-008; E-ING-001; E-API-009 | thử lại có backoff theo [03 §9.4] |
| 9 | Tính năng chưa bật | 501 | E-API-010 | không thử lại; chờ quản trị bật cờ |
| 10 | Khuyết tật không lường trước | 500 | `INTERNAL` | báo `trace_id` cho người vận hành |
| 11 | Chỉ ở run, job, sự kiện | — | E-SIM-003 đến 007, 009, 012, 013; E-VAL-001 đến 006; E-ING-002, 005, 006, 007; E-HAZ-003; E-SPF-004, 005; E-STR-002, 003 | đọc ở trạng thái run hoặc job và ở nhật ký sự kiện |

Nhãn: ngữ nghĩa các trạng thái theo RFC 9110 (**W**). Việc **gán** mã vào trạng thái là thiết kế của tài liệu này, kiểm bằng TST-CON-01 (OpenAPI và JSON Schema đồng bộ) khi P1-API-01 sinh hợp đồng.

#### 5.4.3 Bất biến sang mã khi đỏ · [03 §9.1.4]

Bảng nguyên văn [02 §13.2] và [02 §13.8.2], thêm cột phản ứng và bí danh ngành. Phản ứng chung của cổng `MOD-VAL`: hủy bước đang đệm, rollback về trạng thái đã commit, **chia đôi Δt tối đa 3 lần**; hết lượt ⇒ run `failed` với E-SIM-003 và checkpoint cuối được giữ ([01 §11.3]). Không nới ngưỡng để "cho qua".

| # | INV | Mã khi đỏ | Bí danh ngành | Phản ứng riêng | Kiểm thử |
|---|---|---|---|---|---|
| 1 | INV-01 | E-VAL-001 | – | chung | TST-INV-01; TST-GOLD-02 |
| 2 | INV-02 | E-VAL-002; ở bước con nhỏ nhất: E-SIM-004 | – | chung | TST-INV-02; TST-CONV-01 |
| 3 | INV-03 | E-VAL-003 | – | rollback; tác động riêng của ASG: $\theta_{\min}\leftarrow\theta_{\min}/2$ | TST-INV-03; TST-CONV-02; TST-CONV-03 |
| 4 | INV-04 | E-VAL-004 | – | chung | TST-INV-04 |
| 5 | INV-05 | E-VAL-005 ⇒ suy giảm theo bậc; hết bậc: E-SIM-007 | – | giảm chất lượng có kiểm soát, cờ `degraded` | TST-INV-05; TST-PERF-02; TST-PERF-03 |
| 6 | INV-06 | E-VAL-002 | – | chung | TST-INV-06 |
| 7 | INV-07 | E-VAL-002 | – | chung | TST-INV-07 |
| 8 | INV-08 | E-VAL-001 | – | chung | TST-INV-08; TST-GOLD-03 |
| 9 | INV-09 | E-VAL-002; dữ liệu vào từ ngoài: E-DAT-004 | E-HAZ-003 (IM của hiểm họa) | chung; **không** cắt (clip) để che | TST-INV-09 |
| 10 | INV-10 | E-SIM-010; khi nạp dữ liệu: E-DAT-001, E-DAT-002, E-DAT-003 | – | từ chối ở biên | TST-INV-10; TST-UNIT-14; TST-CON-05 |
| 11 | INV-11 | E-VAL-001 | – | chung | TST-INV-11 |
| 12 | INV-12 | E-VAL-001 | – | chung | TST-INV-12; TST-CONV-03 |
| 13 | INV-13 | E-SIM-009 | – | run phát lại `failed` | TST-INV-13; TST-DET-01 |
| 14 | INV-14 | E-SIM-010 | – | từ chối ghi sai chủ | TST-INV-14 |
| 15 | INV-15 | (a) E-VAL-001; (b) E-VAL-002 | – | chung | TST-INV-15 |
| 16 | INV-16 | E-VAL-001 (cân bằng); E-VAL-002 (biên) | E-SPF-004 (đệm) | chung | TST-INV-16 |
| 17 | INV-17 | E-VAL-001 | – | chung | TST-INV-17 |
| 18 | INV-18 | E-VAL-002 | E-SPF-005 (mức dịch vụ) | chung; **không** cắt (clip) | TST-INV-18 |
| 19 | INV-19 | lúc nạp: E-SIM-010 (không khởi động); lúc chạy: E-VAL-002 | – | chung | TST-INV-19; TST-GOLD-05 |
| 20 | INV-20 | E-SIM-010 (không khởi động) | E-SPF-002 | liệt kê SCC và cạnh ngược slot | TST-INV-20; TST-GOLD-05 |


### 5.5 [C] Kênh thời gian thực (WebSocket) và HTTP nội bộ giữa các service (nguồn [03 §7])

#### 5.5.1 Kênh thời gian thực và WebSocket · [03 §7.10]

**Luồng.** `svc-sim` gom thay đổi trạng thái thành lô tối đa `HCOS_SIM_RT_DELTA_MAX_HZ` lần mỗi giây rồi `PUBLISH hcos:rt:<run_id>`; `svc-api` đăng ký kênh của một run khi **kết nối WebSocket đầu tiên** đăng ký run đó và hủy đăng ký khi không còn ai; mỗi `svc-api` đẩy tiếp tới các kết nối của mình (fan-out qua Redis nên thêm instance không cần sticky session, [01 §12.6]).

```text
svc-sim --PUBLISH--> hcos:rt:<run_id> --SUBSCRIBE--> svc-api (mọi instance)
                                                         |
                       lô delta ≤ 2 Hz, seq tăng đơn điệu theo run
                                                         v
                                      hàng đợi gửi của từng kết nối WS (≤ 16 lô)
                                                         |
                          đầy hàng đợi: bỏ delta cũ nhất, gửi resync{snapshot_ref}
```

Tin trên kênh `hcos:rt:<run_id>`:

| # | Loại | Trường | Ghi chú |
|---|---|---|---|
| 1 | `delta` | `run_id`, `sim_time_s`, `seq`, `batch[{field, id, value}]` | `seq` do `svc-sim` gán, tăng 1 mỗi lô, bắt đầu từ 1 mỗi run |
| 2 | `progress` | `run_id`, `sim_time_s`, `rtf` | ≤ 1 tin/s |
| 3 | `event` | `type`, `payload` | tập con sự kiện miền hiển thị (ví dụ cảnh báo, can thiệp áp dụng) |

Kích thước tin ≤ 256 KiB (**U**); lô lớn hơn bị chia, không phát một tin quá cỡ. `snapshot_ref` trỏ tới checkpoint hoặc ảnh trạng thái gần nhất ở artifact/Mongo (do `svc-api` dựng khi cần, **không** đọc từ Redis).

**Giao thức WebSocket `hcos.v1`** (API-WS-01, [01 §8.3]) ở mức truyền tải:

| # | Hạng mục | Quy định | Biến hoặc nhãn |
|---|---|---|---|
| 1 | Đường nối | `GET /ws`, nâng cấp WebSocket, `Sec-WebSocket-Protocol: hcos.v1`; thiếu hoặc sai subprotocol ⇒ từ chối bắt tay | T |
| 2 | Kiểm origin | `Origin` phải **khớp chính xác** một phần tử của `HCOS_API_PUBLIC_ORIGINS`; không có `Origin` (client không phải trình duyệt) ⇒ bắt buộc `Authorization: Bearer` | TST-SEC-03 |
| 3 | Xác thực | cookie HttpOnly hoặc header `Authorization`; **cấm** token trên chuỗi truy vấn. Hết hạn khi đang nối ⇒ đóng mã `4401`; client làm mới rồi nối lại. | [01 §8.3] |
| 4 | Hạn mức nối | `HCOS_RL_IP_WS_CONNECT_PER_MIN` = 20 nối mới/IP/phút; `HCOS_API_WS_MAX_CONN_PER_USER_COUNT` = 5 kết nối/người; vượt ⇒ đóng kết nối **cũ nhất** của người đó (mã `4429`) | **U** |
| 5 | Khung | JSON UTF-8 văn bản; mỗi khung là một đối tượng có trường `type` và `v` (= 1); ≤ `HCOS_API_WS_MAX_FRAME_BYTES` = 1048576; khung nhị phân bị từ chối (mã `1003`) | T |
| 6 | Client → server | `subscribe{run_id, channels[]}`, `unsubscribe{run_id}`, `resync{run_id}`, `ping` | [01 §8.3] |
| 7 | Server → client | `hello{server_time, limits}`, `delta`, `progress`, `event`, `resync{snapshot_ref}`, `error{code}`, `pong` | [01 §8.3] |
| 8 | Phân quyền | `subscribe` kiểm cùng quyền như `GET /runs/{id}`; không đủ quyền ⇒ `error{code}` rồi đóng mã `4403` nếu lặp lại | [01 §8.3] |
| 9 | Giới hạn đăng ký | ≤ `HCOS_API_WS_MAX_SUBSCRIPTIONS_COUNT` = 5 mỗi kết nối | [01 §8.3] |
| 10 | Nhịp sống | server gửi ping mỗi `HCOS_API_WS_PING_INTERVAL_S` = 30 s; không có pong sau `HCOS_API_WS_PONG_TIMEOUT_S` = 10 s ⇒ đóng mã `1001` | **U** |
| 11 | Phát hiện khuyết | `seq` đơn điệu theo run; client thấy nhảy số (theo quy tắc ở dòng 13) ⇒ gửi `resync` | [01 §8.3] |
| 12 | Consumer chậm | hàng đợi gửi của mỗi kết nối ≤ `HCOS_API_WS_SEND_QUEUE_MAX_COUNT` = 16 lô (**U**; biến đề xuất ở [03 §13.3]; VERIFY-BEFORE-USE); đầy ⇒ bỏ delta cũ nhất và gửi `resync{snapshot_ref}` | [01 §7.4] |
| 13 | Tần số delta tới một kết nối | ≤ `HCOS_API_WS_DELTA_MAX_HZ` = 2. Khi trong một cửa sổ 500 ms đến nhiều hơn một lô từ kênh, `svc-api` **gộp** chúng thành một gói `delta` (giữ giá trị mới nhất theo cặp `field`+`id`); gói gộp mang `seq` = `seq` của lô cuối và trường tùy chọn `seq_from` = `seq` của lô đầu. Client coi là **khuyết** khi `seq_from` (hoặc `seq` nếu không có `seq_from`) khác `seq` của gói trước cộng 1. Trường `seq_from` là phần bổ sung tùy chọn của `v1` (ghi ở [03 §13.4] để vá [01 §8.3]). | [01 §8.3]; **U** |

Mã đóng kết nối:

| # | Mã | Khi nào | Client làm gì |
|---|---|---|---|
| 1 | `1000` | đóng bình thường | không nối lại |
| 2 | `1001` | server tắt hoặc hết hạn pong | nối lại sau lùi ngẫu nhiên 1–5 s |
| 3 | `1003` | nhận khung không hỗ trợ | sửa client |
| 4 | `1009` | khung quá `HCOS_API_WS_MAX_FRAME_BYTES` | sửa client |
| 5 | `4400` | khung sai cấu trúc | sửa client |
| 6 | `4401` | token hết hạn hoặc không hợp lệ | làm mới token (API-AUTH-03) rồi nối lại |
| 7 | `4403` | không đủ quyền với run | không nối lại cho run đó |
| 8 | `4429` | vượt hạn mức nối hoặc bị đóng vì có kết nối mới | không tự nối lại ngay; chờ ≥ 30 s |

#### 5.5.2 Giao thức HTTP nội bộ giữa service · [03 §7.12]

Mọi lời gọi nội bộ dùng HTTP trên mạng `net_back`, **không** công bố ra máy chủ. Xác thực bằng JWT dịch vụ ngắn hạn ([03 §8.2]).

| # | Mã | Từ → Đến | Đường dẫn | Phương thức an toàn lặp | Timeout | Lỗi |
|---|---|---|---|---|---|---|
| 1 | X3 | `svc-api` → `svc-sim` | `/internal/sim/v1` (API-SIM-01, API-SIM-02, API-SIM-03) | GET và POST có `Idempotency-Key` | theo [03 §9.3] | `E-API-008` khi không tới được; lỗi nghiệp vụ trả problem+json giữ `code` gốc |
| 2 | X13 | `svc-api` → `svc-ingest` | `/api/v1/ingest/**` được `svc-api` chuyển tiếp (API-ING-01…04) | GET; POST có `Idempotency-Key` | theo [03 §9.3] | `E-ING-001` khi không tới được; lỗi nghiệp vụ giữ `code` gốc |
| 3 | X15 | `svc-sim` → `svc-cortex` | API-CRT-01 mỗi bước đồng bộ | không thử lại (timeout ⇒ fallback tất định) | `HCOS_SIM_CORTEX_TIMEOUT_MS` = 2000 (**U**) | fallback + EVT-CRT-03 |
| 4 | X16 | `svc-api` → `svc-cortex` | API-CRT-02, API-CRT-03 | GET; POST có `Idempotency-Key` | theo [03 §9.3] | `E-API-008` |

| # | Quy tắc chung | Nội dung |
|---|---|---|
| 1 | Tiêu đề bắt buộc | `Authorization: Bearer <JWT dịch vụ>`, `traceparent`, và `Idempotency-Key` cho POST tạo mới |
| 2 | Người dùng thay mặt | claim `act` trong JWT dịch vụ mang `sub` (ULID người dùng) và `role` của người gọi ban đầu; bên nhận **không** tin tiêu đề thường để biết người dùng ([03 §8.2]) |
| 3 | Phiên bản | đường dẫn `/internal/<svc>/v1`; đổi phá vỡ ⇒ `/v2` (CV-2) |
| 4 | Lỗi | problem+json như ngoài; `code` ∈ `E-*` giữ nguyên khi chuyển tiếp |
| 5 | Cổng quản trị | `/readyz` và `/metrics` ở **cổng quản trị** riêng (main + 10); không qua JWT dịch vụ nhưng chỉ nghe ở `net_back` |


## 6. Bảo mật

Chương này trả lời: **ai được làm gì, kẻ xấu có thể làm gì và ta chặn ra sao**. Hai tầng dùng chung tư thế: không tin đầu vào, quyền tối thiểu, bí mật không vào Git, mặc định an toàn. Khác biệt chính:

| # | Điều khiển | Tầng B | Tầng C |
|---|---|---|---|
| 1 | băm mật khẩu | bcryptjs, hệ số 10 (`test`: 4); tối đa 72 byte | Argon2id ([03 §8.4]) |
| 2 | access token | JWT HS256 (`jose`), 900 s, `iss` `hcos-btl`, `aud` `hcos-btl-web` | JWT ES256 có JWKS ([03 §8.1]) |
| 3 | refresh token | ngẫu nhiên, băm SHA-256, 7 ngày, xoay vòng, dùng lại ⇒ thu hồi cả họ | xoay vòng và thu hồi theo họ ([03 §8.2]) |
| 4 | nơi giữ token ở trình duyệt | header `Authorization`, không cookie | cookie HttpOnly, CSRF, kiểm `Origin` ([03 §8.3]) |
| 5 | phân quyền | RBAC 4 vai `guest`, `citizen`, `officer`, `admin`, kiểm theo đối tượng | RBAC theo tài nguyên ([01 §8.4]; [03 §8.9]) |
| 6 | giới hạn tốc độ | 6 nhóm, bộ nhớ tiến trình | kho đếm chung ([03 §9.2]) |
| 7 | chống dò mật khẩu | giới hạn đăng nhập 10 lần mỗi 900 s theo IP và băm email; thông điệp lỗi giống nhau | bộ đếm và khóa mềm ([03 §8.5]) |

### 6.1 [C] Mô hình đe dọa và quyền riêng tư của City OS (nguồn [01 §11])

#### 6.1.1 Mô hình đe dọa và kiểm soát bảo mật · [01 §11.1]

Nguyên tắc: **deny-by-default**, xác thực ở mọi biên, dữ liệu ngoài là *untrusted*. Đây là bảng kiểm soát *bắt buộc*; cấu hình cụ thể (header, thuật toán, TTL, giới hạn) ở [03], kiểm thử ở TST-SEC-01…09. Mức tham chiếu: OWASP ASVS L2 (REQ-N-06; **T** — danh sách điều khoản chi tiết do R-REV đối chiếu ở P1-SEC-01).

| Ranh giới | Mối đe dọa | Kiểm soát bắt buộc | Kiểm chứng |
|---|---|---|---|
| Internet → `svc-api` | Dò mật khẩu / credential stuffing | Băm mật khẩu **Argon2id** (thư viện: U, ASM-25); giới hạn tốc độ theo IP **và** theo tài khoản; khóa mềm có backoff → E-AUTH-006 | TST-SEC-03 |
| Internet → `svc-api` | Đánh cắp / phát lại token | Access JWT **ES256**, TTL 15 phút; refresh 7 ngày, **xoay vòng** + phát hiện tái sử dụng → thu hồi cả họ token (E-AUTH-004); cookie `HttpOnly; Secure; SameSite=Strict` cho `web` | TST-SEC-02 |
| Internet → `svc-api` | Tấn công JWT (`alg=none`, nhầm khóa, `kid` độc hại) | Chỉ chấp nhận danh sách thuật toán cố định (ES256); kiểm `iss`, `aud`, `exp`, `nbf`; `kid` chỉ tra trong bộ khóa nội bộ (JWKS của chính hệ thống); không nhận khóa từ token | TST-SEC-02 |
| Trình duyệt → `svc-api` | CSRF / CORS lỏng | CORS allowlist **origin chính xác** (không `*`, không phản chiếu origin); yêu cầu thay đổi trạng thái dùng cookie phải có header CSRF (double-submit) và kiểm `Origin` | TST-SEC-07 |
| Mọi API | Phá kiểm soát truy cập (BOLA/BFLA) | RBAC theo [01 §8.4] áp **ở server** trên từng route; kiểm quyền sở hữu tài nguyên (run của analyst khác); bộ test sinh từ ma trận quyền | TST-SEC-01 |
| API → MySQL/Mongo | SQL/NoSQL injection | Truy vấn tham số hóa qua Prisma/Sequelize; Mongoose schema chặt, **loại bỏ toán tử `$…` từ đầu vào người dùng**; cấm truy vấn raw nếu chưa qua rà soát R-REV | TST-SEC-04 |
| `svc-ingest` → Internet | SSRF qua connector | Allowlist domain; phân giải DNS rồi **chặn** dải riêng/loopback/link-local/metadata; không theo redirect sang host khác; timeout + trần kích thước phản hồi | TST-SEC-08 |
| Dữ liệu/artifact | Giả mạo / hỏng dữ liệu | Manifest SHA-256 kiểm tại thời điểm nạp (REQ-N-13); volume dùng chung gắn **ro** cho bên không ghi ([01 §4.3]) | TST-INT-05 |
| Chuỗi cung ứng | Gói độc hại, “gói do AI bịa” (slopsquatting), phiên bản RC lọt vào | Lockfile + pin chính xác (AP-14); quét lỗ hổng (OSV/`audit`) ở CI; **mọi phụ thuộc mới** cần PR ghi: tên chính xác trên registry, ngày phát hành, giấy phép, lý do (R-REV kiểm); chặn script `postinstall` ngoài allowlist | TST-SEC-05, TST-DOC-04 |
| `web`/`ops-console` | Lỗ hổng framework (EV-012) | Next.js ≥ bản vá mới nhất khi phát hành; **không** Server Actions, **không** `rewrites`, tối ưu ảnh tắt, không host Windows, middleware không là cổng duy nhất; CSP + header bảo mật chuẩn ([03]) | TST-SEC-05, TST-SEC-07 |
| LLM / Cortex | Prompt injection qua văn bản kịch bản | LLM ngoài control loop; đầu ra là dữ liệu không tin cậy qua cùng validator; không tool có tác dụng phụ; người xác nhận trước khi publish | TST-AI-05 |
| Container / host | Leo thang đặc quyền | Chạy user không-root; bỏ capabilities; không `privileged`; không gắn `docker.sock`; root FS chỉ-đọc khi khả thi | TST-SEC-09 |
| Mọi nơi | Rò bí mật | Docker secrets; quét bí mật ở CI; che (redact) trường nhạy cảm trong log; không secret trong image | TST-SEC-06 |
| Mọi API/bus | Từ chối dịch vụ / cạn tài nguyên | Trần kích thước body (E-API-005), giới hạn tốc độ (E-API-006), trần run đồng thời/người dùng, ngân sách tài nguyên run (E-SIM-007), `MAXLEN` stream, giới hạn kết nối WS | TST-SEC-03, TST-PERF-08 |
| Công cụ dev (memory/graph) | Telemetry/rò mã nguồn (RISK-12) | Chỉ chạy cục bộ; telemetry **tắt** (ví dụ `codegraph` mặc định bật — EV-019); công cụ có bước gửi mã tới nhà cung cấp LLM bị cấm trừ khi dùng mô hình cục bộ (EV-021) | [16], [18], TST-CTX-02 |

#### 6.1.2 Quyền riêng tư và tuân thủ pháp lý · [01 §11.2]

Phần này là **ràng buộc thiết kế**, không phải tư vấn pháp lý (ASM-21). Trước G4 (người dùng thật) R-HUM phải xin ý kiến pháp lý có thẩm quyền.

| Chủ đề | Quy định thiết kế | Nguồn / trạng thái |
|---|---|---|
| Dữ liệu cá nhân thật | **Không thu thập** trong MVP; dân số là **tổng hợp** (synthetic) (ADR-029, NB-03) | REQ-N-07 |
| Citizen report (P9) | Chỉ tối thiểu cần thiết; vị trí làm tròn về ô lưới thô (mặc định 100 m — U, chốt khi lập DPIA); có ghi nhận đồng ý, TTL lưu trữ (mặc định 90 ngày — U) và quyền xóa; vị trí là **dữ liệu nhạy cảm** | Luật BVDLCN 91/2025/QH15 và Nghị định 356/2025/NĐ-CP (EV-022) |
| Hồ sơ đánh giá tác động (DPIA) | Lập từ đầu dự án nếu có xử lý dữ liệu cá nhân; nộp trong 60 ngày kể từ khi bắt đầu xử lý; thông báo vi phạm trong 72 giờ với dữ liệu vị trí | EV-022 (**W**, đọc qua kết quả tìm kiếm; đối chiếu văn bản gốc trước G4) |
| Chuyển dữ liệu ra nước ngoài | Không gửi dữ liệu cá nhân tới nhà cung cấp LLM/đám mây ngoài nước; LLM ưu tiên cục bộ | ASM-22; EV-022 |
| Luật Trí tuệ nhân tạo | Nội dung do AI sinh được **gắn nhãn**; phân loại mức rủi ro của hệ thống do pháp chế xác định; số hiệu nghị định hướng dẫn **U** | Luật 134/2025/QH15, hiệu lực 2026-03-01 (EV-023) |
| Giấy phép dữ liệu ngoài | Cổng giấy phép trong `svc-ingest`: dữ liệu bị chặn nếu giấy phép không cho phép (E-ING-003, REQ-N-08). OSM (ODbL: ghi công + điều kiện với cơ sở dữ liệu phái sinh — **T**, cần rà soát trước khi công bố dữ liệu phái sinh); aqicn (bắt buộc ghi công, **cấm** phân phối lại dữ liệu cache/lưu trữ — EV-027); Open-Meteo gói miễn phí (**phi thương mại**, CC BY 4.0 — EV-029); OpenAQ v3 (EV-028); PAM Air: **không** giả định có API (EV-030) | ADR-030 |
| Tính trung thực của công bố | Banner “mô hình nghiên cứu, không phải cảnh báo chính thức”; không đưa ra khuyến nghị chính sách tự động (NB-15) | [01 §9.5] |


### 6.2 [B] Xác thực và bảo mật của btl-api: mật khẩu, JWT, RBAC, đầu vào, OWASP, tiêu đề, CORS, bí mật (nguồn [21 §7])

#### 6.2.1 Mật khẩu, JWT, refresh token · [21 §7.1]

| # | Mục | Giá trị khởi đầu | Ghi chú |
|---|---|---|---|
| 1 | thuật toán băm mật khẩu | bcrypt qua gói thuần JavaScript `bcryptjs` 3.x (**U**: chốt khi cài lần đầu; không cần biên dịch nên dựng được trên Render và Docker Alpine) | B7; đề bài nêu bcrypt |
| 2 | chi phí (`BTL_BCRYPT_COST`) | 10 ở `development`; 12 ở `production` **nếu** một lần băm đo được ≤ 600 ms trên máy chủ thật, nếu không giữ 10; 4 ở `test` | đo bằng `npm run bench:bcrypt` ([21 §9.6]); OWASP khuyến nghị hệ số công việc từ 10 trở lên (**T**) |
| 3 | độ dài mật khẩu | 8 đến 72 **byte** UTF-8 | bcrypt chỉ dùng 72 byte đầu; vượt thì trả 422 thay vì cắt im lặng |
| 4 | quy tắc nội dung | không trùng với email; không nằm trong danh sách 20 mật khẩu phổ biến nhất (**U**: danh sách cố định do TV1 chọn); **không** bắt buộc ký tự đặc biệt | ưu tiên độ dài hơn thành phần ký tự (NIST SP 800-63B; **T**); mức tối thiểu 8 là thông lệ bài tập, bản 63B-4 nêu mức cao hơn cho mật khẩu một yếu tố ([21 §14] điểm mở 16) |
| 5 | lưu trữ | chỉ `passwordHash` (chuỗi bcrypt đã chứa hệ số và muối) và `passwordAlg = bcrypt` | không bao giờ lưu, ghi nhật ký hay trả mật khẩu gốc |
| 6 | so khớp | hàm so sánh của thư viện (thời gian không phụ thuộc vị trí khác biệt); email không tồn tại vẫn so với một băm giả cố định cùng hệ số | tránh lộ email nào có tài khoản qua độ trễ |
| 7 | băm lại khi đăng nhập | nếu `passwordAlg` khác thuật toán mục tiêu hoặc hệ số trong chuỗi băm thấp hơn `BTL_BCRYPT_COST` hiện hành thì băm lại và ghi đè | đường nâng cấp sang Argon2id ([21 §3.3] hàng 1) |
| 8 | access token | JWT ký HS256 bằng `BTL_JWT_SECRET` (≥ 32 byte ngẫu nhiên, sinh bằng `openssl rand -base64 48`); thư viện `jose` 6.2.x ([03 §1.3] hàng 15) | sống `BTL_ACCESS_TTL_S` = 900 s |
| 9 | claim | `iss` = `hcos-btl`, `aud` = `hcos-btl-web`, `sub` = id người dùng, `role` (chỉ để hiển thị), `iat`, `exp`, `jti` = UUID | `role` trong token **không** là nguồn quyền |
| 10 | kiểm token | cố định `algorithms` = `HS256` (chặn `alg: none` và nhầm khóa); kiểm `iss`, `aud`, `exp` với dung sai đồng hồ 5 s; sau đó **tải người dùng từ CSDL**: không có hoặc `locked` thì chặn; vai trò dùng để phân quyền lấy **từ CSDL** | khóa tài khoản hay đổi vai có hiệu lực ngay; đánh đổi một truy vấn mỗi yêu cầu đăng nhập |
| 11 | vì sao HS256 mà không ES256 như City OS | ở hồ sơ BTL **một** dịch vụ vừa ký vừa kiểm; ES256 và JWKS nội bộ của City OS ([03 §8]) phục vụ nhiều dịch vụ cùng kiểm token | đổi sang ES256 khi vào City OS |
| 12 | refresh token | 32 byte từ bộ sinh ngẫu nhiên mật mã của Node, mã hóa base64url; **chỉ lưu SHA-256 (hex)** trong `refresh_tokens`; sống `BTL_REFRESH_TTL_DAYS` = 7 ngày; **xoay vòng** mỗi lần dùng; dùng lại token cũ ⇒ thu hồi cả họ | B8; luồng ở [21 §6.5] hàng 1–3 |
| 13 | giữ token ở trình duyệt | access token: **bộ nhớ** (biến module `tokenStore`, không `localStorage`); refresh token: `localStorage`, khóa `btl.rt` | giao diện và API khác miền nên cookie cross-site bị nhiều trình duyệt chặn; rủi ro XSS được giảm bằng CSP chặt ([21 §7.5]), cấm `dangerouslySetInnerHTML`, thời hạn ngắn, xoay vòng và thu hồi khi đổi mật khẩu |
| 14 | nhiều tab | giao diện lấy khóa Web Locks (`navigator.locks`, tên `btl-refresh`) rồi **đọc lại** `btl.rt`: nếu tab khác đã xoay vòng thì dùng token mới, không gọi AU3 nữa (**T**) | tránh tự kích hoạt phát hiện dùng lại khi mở nhiều tab |
| 15 | đăng xuất | AU4 thu hồi họ; xóa `btl.rt`; xóa bộ nhớ đệm RTK Query và nháp phản ánh | |

#### 6.2.2 Phân quyền theo vai (RBAC) · [21 §7.2]

Ký hiệu: `Y` được; `–` không; `chủ` chỉ người tạo; `chủ·new` chỉ người tạo **và** khi trạng thái còn `new`.

| # | Hành động (điểm cuối) | Khách | Công dân | Cán bộ | Quản trị |
|---|---|---|---|---|---|
| 1 | xem danh sách và chi tiết phản ánh (RP7, RP2) | Y | Y | Y | Y |
| 2 | xem thông tin liên hệ người gửi (RP2, RP6) | – | chủ | Y | Y |
| 3 | tạo phản ánh (RP1) | – | Y | Y | Y |
| 4 | sửa phản ánh (RP3) | – | chủ·new | – | Y |
| 5 | xóa phản ánh (RP4) | – | chủ·new | – | Y |
| 6 | chuyển trạng thái, hộp thư xử lý (RP5, RP6) | – | – | Y | Y |
| 7 | lịch sử của mình (RP8) | – | Y | Y | Y |
| 8 | đọc bình luận (CM1) | Y | Y | Y | Y |
| 9 | tạo bình luận (CM2) | – | Y | Y | Y |
| 10 | sửa bình luận (CM3) | – | chủ | chủ | chủ |
| 11 | xóa bình luận (CM4) | – | chủ | Y | Y |
| 12 | bình chọn (VT1, VT2) | – | Y (trừ phản ánh của mình) | Y (trừ của mình) | Y (trừ của mình) |
| 13 | thống kê (ST1–ST4) | Y | Y | Y | Y |
| 14 | đọc khu vực, loại sự cố (AR1, CT1) | Y | Y | Y | Y |
| 15 | ghi khu vực, loại sự cố (AR2–AR4, CT2–CT4) | – | – | – | Y |
| 16 | quản lý người dùng (US1–US5) | – | – | – | Y |
| 17 | hồ sơ của mình (AU5, US6, US7) | – | Y | Y | Y |
| 18 | đăng ký, đăng nhập, làm mới, đăng xuất (AU1–AU4) | Y | Y | Y | Y |

Chuỗi middleware phân quyền (giả mã):

```text
requireAuth():     đọc "Bearer <token>" -> jwtVerify -> tải người dùng theo sub -> không có -> 401 UNAUTHENTICATED
                   người dùng locked -> 403 ACCOUNT_LOCKED -> gán req.user {id, role, areaId, fullName}
optionalAuth():    không có tiêu đề Authorization -> req.user = null
                   có tiêu đề nhưng sai hoặc hết hạn -> 401 (KHÔNG âm thầm hạ xuống khách)
requireRole(...r): req.user.role không thuộc r -> 403 FORBIDDEN
ownerOr(roles):    tải tài nguyên; nếu req.user không phải chủ và vai không thuộc roles -> 403 NOT_OWNER
```

Quy tắc: kiểm quyền **luôn** ở máy chủ; việc ẩn nút ở giao diện chỉ là tiện ích. Mọi điểm cuối ghi (POST, PUT, PATCH, DELETE) trừ AU1–AU4 phải đi qua `requireAuth`.

#### 6.2.3 Đầu vào, chống tiêm, chống gán thuộc tính hàng loạt · [21 §7.3]

| # | Mối đe dọa | Biện pháp |
|---|---|---|
| 1 | tiêm toán tử NoSQL (`{ "$gt": "" }` ở trường email) | kiểm schema ép **kiểu chuỗi** cho mọi trường văn bản; Mongoose `sanitizeFilter: true`; không bao giờ đưa nguyên `req.body` hay `req.query` vào bộ lọc |
| 2 | biểu thức chính quy do người dùng đưa vào (`q`) | chuẩn hóa như `searchKey`, **thoát** mọi ký tự đặc biệt của regex, giới hạn 100 ký tự; không truyền regex thô |
| 3 | gán thuộc tính hàng loạt (`role`, `status`, `reporterId`, `voteCount`) | schema `strict` từ chối trường lạ bằng 422; mỗi điểm cuối chỉ nhận danh sách trường **được liệt kê** ở [21 §6.4]; `role` và `status` chỉ đổi qua US2, US4 |
| 4 | thân quá lớn hoặc mảng quá dài | giới hạn 100 KB; `imageUrls` ≤ 3; `limit` ≤ 50; `page × limit` ≤ 10 000 |
| 5 | URL ảnh nguy hiểm | chỉ chấp nhận `https`; API **không bao giờ tải** URL đó (không có SSRF); giao diện hiển thị bằng thẻ ảnh với `referrerPolicy="no-referrer"` và `loading="lazy"` |
| 6 | XSS lưu trữ qua tiêu đề, mô tả, bình luận | React thoát chuỗi khi hiển thị; bình luận và mô tả là **văn bản thuần**; **cấm** `dangerouslySetInnerHTML`; CSP ở [21 §7.5] |
| 7 | lộ dữ liệu trong nhật ký và lỗi | pino che `authorization`, `password`, `currentPassword`, `newPassword`, `refreshToken`, `passwordHash`; lỗi 500 trả thông điệp chung, không ngăn xếp, không tên collection |
| 8 | dò email có tài khoản | AU2 dùng một thông điệp chung và băm giả; AU1 vẫn trả 409 khi email trùng (chấp nhận: điểm mở 3 ở [21 §14]) |
| 9 | gửi dữ liệu sai kiểu nội dung | 415 khi `Content-Type` không phải JSON; 400 khi JSON hỏng |

#### 6.2.4 Đối chiếu OWASP API Security Top 10 (2023) · [21 §7.4]

Danh sách mười rủi ro là bản 2023 (**T**; kiểm lại bản hiện hành ở [21 §15] hàng 11 trước khi trích trong báo cáo).

| # | Rủi ro | Biện pháp trong hồ sơ | Kiểm bằng ([21 §12.3]) |
|---|---|---|---|
| 1 | API1 Phân quyền cấp đối tượng bị hỏng | kiểm chủ ở RP3, RP4, CM3, CM4; chủ tài khoản ở US6, US7; `viewer` trả cờ quyền | BT20–BT29, BT35–BT38 |
| 2 | API2 Xác thực bị hỏng | bcrypt, kiểm JWT chặt, giới hạn tốc độ AU2, xoay vòng và phát hiện dùng lại refresh token, thông điệp lỗi chung | BT01–BT09 |
| 3 | API3 Phân quyền cấp thuộc tính bị hỏng | schema `strict`; phản hồi chỉ gồm trường được phép; liên hệ người gửi chỉ cho chủ, cán bộ, admin; ẩn danh | BT42–BT44 |
| 4 | API4 Tiêu thụ tài nguyên không giới hạn | giới hạn thân, `limit`, `page`, tốc độ; `bcrypt` có hệ số hợp với CPU 0,1 của Render; Atlas M0 giới hạn 100 thao tác mỗi giây (**W**) | BT45–BT47 |
| 5 | API5 Phân quyền cấp chức năng bị hỏng | `requireRole` ở mọi điểm cuối quản trị và xử lý; kiểm bảng RBAC theo từng điểm cuối và từng vai | BT42 |
| 6 | API6 Truy cập không hạn chế vào luồng nghiệp vụ nhạy cảm | giới hạn đăng ký, bình luận, tạo phản ánh theo người dùng; bình chọn duy nhất theo cặp; cấm tự bình chọn | BT35–BT38, BT46 |
| 7 | API7 Giả mạo yêu cầu phía máy chủ (SSRF) | API không nhận URL để tải; `imageUrls` chỉ là chuỗi lưu và hiển thị ở trình duyệt | BT43 |
| 8 | API8 Cấu hình sai bảo mật | `helmet`, CORS danh sách trắng, lỗi không lộ chi tiết, `.env` không vào Git, bí mật chỉ ở biến môi trường nền tảng, `trust proxy` đúng | BT44, BT48, BT62 |
| 9 | API9 Quản lý tồn kho API kém | một phiên bản `/api/v1`; bảng [21 §6.4] là danh mục điểm cuối; `docs/API.md` do TV2 cập nhật và PR nào thêm điểm cuối phải sửa tệp này; không có tuyến gỡ lỗi ở `production` | BT63 |
| 10 | API10 Tiêu thụ không an toàn API bên thứ ba | hồ sơ BTL **không** gọi dịch vụ ngoài nào ngoài MongoDB (TLS mặc định với `mongodb+srv`) | – |

#### 6.2.5 Tiêu đề HTTP, CORS, giới hạn tốc độ · [21 §7.5]

Giới hạn tốc độ (bộ nhớ trong tiến trình; Render miễn phí chỉ chạy một bản sao nên đủ dùng; nhiều bản sao cần kho chung như Redis của City OS: điểm mở 8):

| # | Nhóm | Cửa sổ (s) | Tối đa | Khóa đếm | Biến ([21 §9.2]) |
|---|---|---|---|---|---|
| 1 | toàn cục | 900 | 300 | IP | `BTL_RATE_GLOBAL_MAX`, `BTL_RATE_GLOBAL_WINDOW_S` |
| 2 | AU2 đăng nhập | 900 | 10 | IP và băm của email | `BTL_RATE_LOGIN_MAX`, `BTL_RATE_LOGIN_WINDOW_S` |
| 3 | AU1 đăng ký | 3600 | 5 | IP | `BTL_RATE_REGISTER_MAX`, `BTL_RATE_REGISTER_WINDOW_S` |
| 4 | AU3 làm mới | 900 | 30 | IP | `BTL_RATE_REFRESH_MAX`, `BTL_RATE_REFRESH_WINDOW_S` |
| 5 | CM2 bình luận | 3600 | 30 | id người dùng | `BTL_RATE_COMMENT_MAX`, `BTL_RATE_COMMENT_WINDOW_S` |
| 6 | RP1 tạo phản ánh | 3600 | 20 | id người dùng | `BTL_RATE_REPORT_MAX`, `BTL_RATE_REPORT_WINDOW_S` |

Sau proxy của nền tảng, `trust proxy` phải bật đúng số lớp (`BTL_TRUST_PROXY` = 1 trên Render, **U**: kiểm bằng cách ghi `req.ip` vào nhật ký lần chạy đầu) nếu không mọi người dùng chung một IP và hạn mức bị đếm sai.

CORS:

| # | Mục | Giá trị |
|---|---|---|
| 1 | nguồn được phép | danh sách trong `BTL_CORS_ORIGINS`, so khớp **chính xác** (không `*`, không so khớp đuôi); yêu cầu không có `Origin` (như `curl`) vẫn được phục vụ |
| 2 | phương thức | `GET, POST, PUT, PATCH, DELETE, OPTIONS` |
| 3 | tiêu đề cho phép | `Authorization`, `Content-Type`, `X-Request-Id` |
| 4 | tiêu đề lộ ra cho trình duyệt | `X-Request-Id`, `Retry-After`, `Location`, `RateLimit` |
| 5 | thông tin xác thực | `credentials` = tắt (không dùng cookie) |
| 6 | lưu kết quả preflight | 600 s |
| 7 | nguồn không khớp | không trả tiêu đề CORS (trình duyệt tự chặn); **không** trả lỗi 500 |

Tiêu đề của API (`helmet` mặc định, **T**) cộng cấu hình riêng: `Cross-Origin-Resource-Policy: cross-origin` (API cố ý dùng chéo nguồn), `Cache-Control` theo [21 §6.1] hàng 11. Tiêu đề của **máy chủ tĩnh** (giao diện) đặt qua tệp `public/_headers` (Netlify, Cloudflare Pages) hoặc cấu hình tương đương (Vercel):

| # | Tiêu đề | Giá trị khởi đầu |
|---|---|---|
| 1 | `Content-Security-Policy` | `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' https: data:; font-src 'self'; connect-src 'self' <nguồn API>; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'` (thay `<nguồn API>` bằng nguồn của API đã deploy; **U**: nếu một thư viện chèn kiểu dáng nội tuyến thì kiểm trên trình duyệt và xử lý bằng nonce, không bằng `unsafe-inline`) |
| 2 | `X-Content-Type-Options` | `nosniff` |
| 3 | `Referrer-Policy` | `strict-origin-when-cross-origin` |
| 4 | `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` |
| 5 | `Strict-Transport-Security` | do nền tảng đặt trên HTTPS; nếu không, `max-age=31536000` |
| 6 | `Cache-Control` | `index.html`: `no-cache`; tệp có băm tên trong `assets/`: `public, max-age=31536000, immutable` |

#### 6.2.6 Quản lý bí mật và tệp `.env` · [21 §7.6]

| # | Quy tắc | Cách kiểm |
|---|---|---|
| 1 | `.env` và mọi `.env.*` (trừ `.env.example`) nằm trong `.gitignore` **trước** commit đầu tiên | `git check-ignore .env` in ra `.env` |
| 2 | `.env.example` chỉ chứa **tên biến và giá trị giữ chỗ** (`CHANGE_ME`), không chứa bí mật thật | đọc bằng mắt khi review PR |
| 3 | bí mật thật chỉ nằm ở biến môi trường của nền tảng (Render, Netlify, Atlas) hoặc tệp `.env` cục bộ | [21 §10.3] |
| 4 | `BTL_JWT_SECRET` đổi ⇒ mọi access token hiện có vô hiệu (chấp nhận); refresh token không phụ thuộc khóa này | ghi vào README mục "Xoay khóa" |
| 5 | **tham số dựng** của Docker (`ARG`) chỉ được chứa giá trị **công khai** (`VITE_BTL_API_URL`) vì chúng nằm trong lớp ảnh | đọc Dockerfile |
| 6 | lỡ commit bí mật: **đổi bí mật ngay**, rồi mới làm sạch lịch sử (`git filter-repo`, **U**) và báo giảng viên nếu đã đẩy lên kho công khai | quy trình ở [21 §11.5] |
| 7 | quét bí mật trước mỗi lần đẩy và trong CI ([21 §9.5]) | công việc `secret-scan` ([21 §9.7]) |


### 6.3 [C] Tham số bảo mật của City OS: JWT, phiên, cookie, Argon2id, chống dò, tiêu đề, phân quyền, đầu vào, bí mật (nguồn [03 §8])

*JWT dịch vụ ở [03 §8.6]; giới hạn tốc độ xác thực ở [03 §8.7]; tiêu đề HTTP và CSP ở [03 §8.8]; đầu vào từ ngoài ở [03 §8.10]; bí mật, nhật ký, kiểm toán ở [03 §8.11]; hạng mục dời lại ở [03 §8.12].*

#### 6.3.1 Mã thông báo, khóa ký và JWKS · [03 §8.1]

Bốn loại mã thông báo, mỗi loại một công dụng và một nơi giữ:

| # | Loại | Định dạng | Thời hạn | Nơi giữ phía client | Nơi giữ phía server | Cấp bởi | Kiểm bởi |
|---|---|---|---|---|---|---|---|
| 1 | Access token | JWS compact, ES256, `typ` = `at+jwt` (RFC 9068, **T**) | `HCOS_USER_JWT_ACCESS_TTL_S` = 900 s | trình duyệt: cookie `hcos_at` (HttpOnly, [03 §8.3]); client khác: tiêu đề `Authorization: Bearer` | không lưu (không trạng thái); chỉ có danh sách thu hồi phiên ngắn hạn ([03 §8.2]) | API-AUTH-02, API-AUTH-03 | guard của `svc-api` |
| 2 | Refresh token | chuỗi **mờ** 256 bit ngẫu nhiên từ nguồn ngẫu nhiên mật mã của hệ điều hành (32 byte), mã hóa base64url không đệm (43 ký tự) | `HCOS_USER_JWT_REFRESH_TTL_S` = 604800 s mỗi token; trần tuyệt đối của họ `HCOS_USER_JWT_FAMILY_MAX_TTL_S` = 2592000 s (biến đề xuất, [03 §13.3]) | trình duyệt: cookie `hcos_rt` (HttpOnly, giới hạn đường dẫn); client khác: do client tự giữ | **chỉ băm** SHA-256 (64 ký tự hex) ở `refresh_tokens.token_hash` ([03 §5.5]) | API-AUTH-02, API-AUTH-03 | `svc-api` ([03 §8.2]) |
| 3 | CSRF token | chuỗi ngẫu nhiên 128 bit, base64url không đệm (22 ký tự) | bằng thời hạn access token | cookie `hcos_csrf` (đọc được bởi JavaScript) và tiêu đề `X-CSRF-Token` | không lưu; băm SHA-256 của nó nằm trong claim `cxh` của access token | cùng lúc với access token | guard CSRF ([03 §8.3]) |
| 4 | JWT dịch vụ | JWS compact, ES256, `typ` = `svc+jwt` | `HCOS_SVC_JWT_TTL_S` = 60 s | trong bộ nhớ của bên gọi | không lưu | bên gọi (`svc-api`, `svc-sim`) | bên nhận ([03 §8.6]) |

**Access token: tiêu đề và claim.**

| # | Trường | Giá trị | Ghi chú |
|---|---|---|---|
| 1 | `alg` | `ES256` cố định | danh sách thuật toán chấp nhận chỉ có một phần tử; `none`, `HS*`, `RS*`, `PS*`, `EdDSA` bị từ chối |
| 2 | `typ` | `at+jwt` | khác ⇒ từ chối (chống dùng nhầm JWT dịch vụ làm access token) |
| 3 | `kid` | dấu vân tay RFC 7638 (SHA-256) của khóa công khai, base64url | suy ra từ khóa, **không** gán cứng (STD-85); chỉ tra trong tập khóa nội bộ (dòng 1 của bảng khóa dưới) |
| 4 | `iss` | `HCOS_USER_JWT_ISSUER` (`hcos-api`) | so khớp chính xác |
| 5 | `aud` | `HCOS_USER_JWT_AUDIENCE` (`hcos-api`) | so khớp chính xác; chuỗi đơn, không mảng |
| 6 | `sub` | `users.id` (UUID v7, 36 ký tự) | |
| 7 | `role` | một trong `viewer`, `analyst`, `planner`, `admin` | ảnh chụp tại thời điểm cấp; thao tác đặc quyền không tin claim này ([03 §8.9]) |
| 8 | `fam` | `refresh_token_families.id` | khóa thu hồi phiên ([03 §8.2]) |
| 9 | `cxh` | SHA-256 của CSRF token, base64url không đệm | **chỉ** có khi phát qua cookie (trình duyệt); vắng khi phát qua thân phản hồi (client khác) |
| 10 | `iat`, `nbf` | giây Unix UTC lúc cấp | `nbf` = `iat` |
| 11 | `exp` | `iat` + `HCOS_USER_JWT_ACCESS_TTL_S` | |
| 12 | trần kích thước | ≤ 2048 byte cả token | cookie có trần 4096 byte; vượt ⇒ lỗi dựng token (lỗi nội bộ, không phát) |

**Quy tắc xác minh** (guard chạy theo đúng thứ tự; bước đầu tiên thất bại thì dừng):

| # | Bước | Điều kiện đạt | Thất bại ⇒ |
|---|---|---|---|
| 1 | Lấy token | nếu có tiêu đề `Authorization: Bearer` thì dùng nó và **bỏ qua** cookie; ngược lại lấy cookie `hcos_at`; không có ⇒ chưa xác thực | 401 E-AUTH-002 |
| 2 | Kích thước và dạng | đúng ba đoạn, ≤ 2048 byte | 401 E-AUTH-002 |
| 3 | Tiêu đề | `alg` = `ES256`, `typ` = `at+jwt`; **không** có `jku`, `jwk`, `x5u`, `x5c`, `crit` lạ | 401 E-AUTH-002 |
| 4 | Khóa | `kid` có trong tập khóa nội bộ; khóa không bao giờ lấy từ token | 401 E-AUTH-002 |
| 5 | Chữ ký | ES256 hợp lệ (chữ ký dạng R‖S 64 byte theo JWS) | 401 E-AUTH-002 |
| 6 | Claim | đủ `iss`, `aud`, `sub`, `role`, `fam`, `iat`, `exp`; `iss`, `aud` khớp; `role` thuộc tập bốn giá trị; `exp` chưa quá hạn, `nbf` và `iat` không ở tương lai, dung sai `HCOS_USER_JWT_CLOCK_SKEW_S` = 30 s | 401 E-AUTH-002 |
| 7 | Thu hồi phiên | khóa `hcos:auth:revoked:<fam>` **không** tồn tại ở Redis ([03 §8.2]) | 401 E-AUTH-002 |
| 8 | Quyền | theo [03 §8.9] | 403 E-AUTH-003 |

Khi Redis không khả dụng ở bước 7: route **chỉ đọc** được phép (fail-open, ghi nhật ký `auth.revocation_check_skipped` mức `warn` và đếm metric); route thay đổi trạng thái và route `admin` trả 503 E-API-008 (fail-closed). Lý do: thu hồi là kiểm soát bổ sung (access token đã tự hết hạn ≤ 900 s), còn thao tác ghi đã bị chặn khi Redis hỏng ([01 §11.3]). **U**; VERIFY-BEFORE-USE.

**Khóa ký và JWKS.**

| # | Hạng mục | Quy định | Nhãn |
|---|---|---|---|
| 1 | Tập khóa xác minh | một khóa ký hiện hành (`HCOS_USER_JWT_SIGNING_KEY_FILE`) cộng các khóa **công khai** chỉ-xác-minh ở `HCOS_USER_JWT_RETIRED_KEY_FILES` (khóa đã nghỉ, và khóa sắp dùng khi đang xoay vòng) | T |
| 2 | Loại khóa | ECDSA đường cong P-256, khóa riêng PKCS#8 PEM, khóa công khai SPKI PEM; sinh bằng `tools/security` | T |
| 3 | Điểm cuối JWKS | API-AUTH-05 `GET /.well-known/jwks.json` (không tiền tố); trả JWK Set gồm **mọi** khóa của dòng 1: `kty` = `EC`, `crv` = `P-256`, `x`, `y`, `use` = `sig`, `alg` = `ES256`, `kid`; không có thành phần riêng | T |
| 4 | Bộ nhớ đệm | `Cache-Control: public, max-age=300` (hằng số nội bộ) | **U**; VERIFY-BEFORE-USE |
| 5 | Ai dùng JWKS | client bên ngoài muốn tự kiểm access token; `svc-api` **không** tự gọi HTTP tới JWKS của mình (đọc thẳng tập khóa ở dòng 1) | T |
| 6 | Xoay vòng (ba pha, tránh lệch giữa các bản chạy song song) | **Pha 1**: thêm khóa công khai mới vào `HCOS_USER_JWT_RETIRED_KEY_FILES` của **mọi** bản `svc-api`, triển khai xong. **Pha 2**: đổi `HCOS_USER_JWT_SIGNING_KEY_FILE` sang khóa mới; khóa cũ chuyển vào danh sách chỉ-xác-minh. **Pha 3**: sau ít nhất 2 × `HCOS_USER_JWT_ACCESS_TTL_S` = 1800 s kể từ pha 2, gỡ khóa cũ. Chu kỳ ≤ 90 ngày ([03 §3.12]). | **U**; VERIFY-BEFORE-USE |
| 7 | Lộ khóa ký | thu hồi trước: đổi khóa ký **ngay**, **gỡ** khóa lộ khỏi danh sách xác minh (mọi access token cũ chết, người dùng đăng nhập lại), rồi điều tra (STD-85; [AGENTS_RULES §8.3]) | T |

#### 6.3.2 Phiên, xoay vòng refresh token và thu hồi · [03 §8.2]

Một **họ** (`refresh_token_families`) là một phiên đăng nhập; mỗi lần làm mới tạo token kế nhiệm trong cùng họ (bảng ở [03 §5.5]; khóa và mức cô lập ở [03 §5.8] dòng 2).

| # | Sự kiện | Điều kiện | Hành vi | Lỗi |
|---|---|---|---|---|
| 1 | Đăng nhập thành công (API-AUTH-02) | mật khẩu đúng, `is_active` = 1, không đang khóa mềm ([03 §8.5]) | tạo họ (`expires_at` = bây giờ + `HCOS_USER_JWT_FAMILY_MAX_TTL_S`), token đầu tiên (băm lưu ở `refresh_tokens`), access token mới; trình duyệt nhận ba cookie ([03 §8.3]); `users.last_login_at` cập nhật; ghi audit `auth.login` (outcome `success`) | – |
| 2 | Làm mới (API-AUTH-03), token hợp lệ | băm có trong `refresh_tokens`; `used_at` rỗng; token chưa quá `expires_at`; họ chưa thu hồi, chưa quá hạn; người dùng còn `is_active` | trong **một giao dịch** ([03 §5.8] dòng 2): đặt `used_at`, chèn token kế nhiệm có `expires_at` = nhỏ hơn của (`issued_at` + `HCOS_USER_JWT_REFRESH_TTL_S`) và `expires_at` của họ, đặt `replaced_by_id`, cập nhật `last_rotated_at`; cấp access token và CSRF token mới | – |
| 3 | Làm mới, token đã dùng (tái sử dụng) | `used_at` khác rỗng | thu hồi **cả họ** (`revoked_reason` = `reuse_detected`), **commit**, đặt khóa thu hồi (dòng 7), xóa cookie, ghi audit `auth.refresh` (outcome `denied`, `error_code` E-AUTH-004) và nhật ký mức `warn`, đếm metric; rồi trả lỗi | 401 E-AUTH-004 |
| 4 | Làm mới, token không hợp lệ | không có băm trong bảng, đã quá hạn, họ đã thu hồi hoặc quá hạn, người dùng bị vô hiệu | xóa cookie; không thu hồi thêm gì | 401 E-AUTH-002 |
| 5 | Đăng xuất (API-AUTH-04) | access token hợp lệ | thu hồi họ hiện tại (`revoked_reason` = `logout`), đặt khóa thu hồi, xóa cookie; idempotent (gọi lại trả 204) | – |
| 6 | Quản trị viên đổi vai trò hoặc vô hiệu hóa người dùng (API-USR-02) | – | thu hồi **mọi** họ còn hiệu lực của người đó (`revoked_reason` = `admin`) và đặt khóa thu hồi cho từng họ; người đó đăng nhập lại để nhận vai trò mới | – |
| 7 | Danh sách thu hồi phiên ở Redis | khi thu hồi bất kỳ họ nào | `SET hcos:auth:revoked:<fam>` với giá trị là lý do, TTL = `HCOS_USER_JWT_ACCESS_TTL_S` + `HCOS_USER_JWT_CLOCK_SKEW_S` = 930 s (sau thời điểm đó mọi access token của họ đã tự hết hạn) | – |
| 8 | Dọn dẹp | họ và token đã hết hạn hoặc thu hồi | bộ quét lưu giữ ([03 §10]) xóa sau `HCOS_RETENTION_TOKEN_DAYS` = 30 ngày | – |
| 9 | Đổi mật khẩu | **không có** điểm cuối ở [01 §8.2]; lý do `password_change` được giữ chỗ cho bản vá sau | ghi ở [03 §13.5] | – |

Hai quy tắc đi kèm:

1. **Không có thời gian ân hạn** cho token vừa xoay (đúng [03 §5.8]): hai yêu cầu làm mới đồng thời bằng cùng một token sẽ làm yêu cầu thứ hai bị coi là tái sử dụng. Do đó client `web` **phải** làm mới theo kiểu một luồng (single-flight) trong một thẻ và giữa các thẻ bằng khóa chia sẻ của trình duyệt (Web Locks API, **T**) hoặc kênh phát tin giữa các thẻ; chỉ một thẻ gọi API-AUTH-03 tại một thời điểm, các thẻ khác chờ rồi dùng cookie mới. Nếu TST-E2E cho thấy phát hiện tái sử dụng nhầm, bổ sung ân hạn 10 giây (điểm mở, [03 §13.5]).
2. **Cách phát token cho client không phải trình duyệt.** API-AUTH-02 và API-AUTH-03 nhận trường tùy chọn `token_delivery` ∈ `cookie` (mặc định), `body`. Với `body`, phản hồi chứa `access_token`, `refresh_token`, `expires_in` trong thân JSON, **không** đặt cookie, access token không có claim `cxh`; làm mới nhận `refresh_token` trong thân. Phản hồi có `Cache-Control: no-store`. Trường này là phần bổ sung của hợp đồng ở [01 §8.2] (ghi ở [03 §13.4]).

Làm mới và đăng xuất khi đang có kết nối WebSocket: mỗi chu kỳ ping (`HCOS_API_WS_PING_INTERVAL_S`) `svc-api` kiểm bằng một lệnh đọc gộp các khóa `hcos:auth:revoked:<fam>` của các kết nối do bản chạy đó giữ; họ bị thu hồi ⇒ đóng kết nối mã `4401` ([03 §7.10]). Khi `exp` của access token dùng lúc bắt tay đã qua, kết nối đóng mã `4401`.

#### 6.3.3 Cookie, CSRF, CORS và kiểm Origin · [03 §8.3]

**Cookie** (đặt bởi `svc-api`; `web`, `ops-console` và API **phải cùng site** để `SameSite=Strict` hoạt động, [03 §3.5]):

| # | Tên | Nội dung | `HttpOnly` | `Secure` | `SameSite` | `Path` | `Max-Age` | `Domain` |
|---|---|---|---|---|---|---|---|---|
| 1 | `hcos_at` | access token | có | `HCOS_API_COOKIE_SECURE` | `Strict` | `/` | 900 | `HCOS_API_COOKIE_DOMAIN` (trống ⇒ chỉ gắn host) |
| 2 | `hcos_rt` | refresh token | có | `HCOS_API_COOKIE_SECURE` | `Strict` | `/api/v1/auth` | 604800 hoặc phần còn lại của họ nếu nhỏ hơn | như trên |
| 3 | `hcos_csrf` | CSRF token | **không** | `HCOS_API_COOKIE_SECURE` | `Strict` | `/` | 900 | như trên |

Quy tắc chung: `HCOS_API_COOKIE_SECURE=false` bị từ chối khi `HCOS_ENV` là `ci` hoặc `prod-like` ([03 §3.1] mục 7); xóa cookie bằng `Max-Age=0` cùng thuộc tính; **không** dùng tiền tố `__Host-` ở MVP vì `dev` chạy HTTP (ứng viên cứng hóa, [03 §8.12]); token **không** bao giờ nằm trong `localStorage`, `sessionStorage`, URL hay chuỗi truy vấn; ứng dụng `web` không đọc được access token (chỉ gọi API-AUTH-06 để biết người dùng và vai trò).

**CSRF** (chỉ áp dụng khi xác thực bằng **cookie**; yêu cầu dùng `Authorization: Bearer` không có thông tin xác thực tự động nên không kiểm). Dạng "double-submit gắn với phiên": CSRF token ngẫu nhiên được phát hai nơi (cookie và tiêu đề), và băm của nó được ký vào access token nên kẻ tấn công không thể tự đặt cặp token hợp lệ.

```text
yêu cầu thay đổi trạng thái (POST, PUT, PATCH, DELETE) xác thực bằng cookie:
  B1. nguồn = tiêu đề Origin; nếu vắng thì lấy phần origin của Referer; vẫn vắng ⇒ từ chối
  B2. nguồn phải khớp CHÍNH XÁC một phần tử của HCOS_API_PUBLIC_ORIGINS (so sánh chuỗi, không so khớp tiền tố,
      không phản chiếu, "null" bị từ chối)                          ⇒ sai: 403 E-AUTH-003 (reason = origin)
  B3. tiêu đề X-CSRF-Token phải có và bằng giá trị cookie hcos_csrf (so sánh thời gian hằng)
                                                                    ⇒ sai: 403 E-AUTH-003 (reason = csrf)
  B4. SHA-256(X-CSRF-Token) mã hóa base64url phải bằng claim cxh của access token
                                                                    ⇒ sai: 403 E-AUTH-003 (reason = csrf)
yêu cầu GET, HEAD, OPTIONS: không đổi trạng thái nên không kiểm CSRF (nhưng xem §7.10 cho WebSocket)
API-AUTH-02 và API-AUTH-03 (chưa có hoặc đang đổi phiên): chỉ kiểm B1, B2; CSRF token mới được cấp trong phản hồi
```

**CORS** (chỉ `svc-api`; thực hiện bằng cấu hình của framework, không viết tay):

| # | Hạng mục | Giá trị |
|---|---|---|
| 1 | Nguồn được phép | đúng các origin trong `HCOS_API_PUBLIC_ORIGINS`; `*` bị từ chối ở mọi môi trường ([03 §3.1] mục 7); origin lạ ⇒ không có tiêu đề CORS (trình duyệt tự chặn) |
| 2 | `Access-Control-Allow-Origin` | chỉ khi origin yêu cầu nằm trong danh sách: bằng đúng origin đó; luôn kèm `Vary: Origin` |
| 3 | `Access-Control-Allow-Credentials` | `true` |
| 4 | Phương thức cho phép | `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `OPTIONS` |
| 5 | Tiêu đề yêu cầu cho phép | `Content-Type`, `Authorization`, `Idempotency-Key`, `X-CSRF-Token`, `If-None-Match`, `traceparent` |
| 6 | Tiêu đề phản hồi lộ ra | `RateLimit-Limit`, `RateLimit-Remaining`, `RateLimit-Reset`, `Retry-After`, `ETag`, `traceparent` |
| 7 | `Access-Control-Max-Age` | 600 s (**U**; VERIFY-BEFORE-USE) |
| 8 | Phản hồi preflight | 204, không thân, không đi qua xác thực nhưng vẫn đếm vào giới hạn tốc độ theo IP |

#### 6.3.4 Mật khẩu: Argon2id · [03 §8.4]

| # | Hạng mục | Giá trị | Căn cứ |
|---|---|---|---|
| 1 | Thuật toán | Argon2id, phiên bản 0x13 | T (RFC 9106) |
| 2 | Bộ nhớ | `HCOS_ARGON2_MEMORY_KIB` = 65536 (64 MiB); **không bao giờ** dưới 19456 KiB | **U**; sàn OWASP là **T** |
| 3 | Số vòng lặp | `HCOS_ARGON2_ITERATIONS_COUNT` = 3; sàn 2 | **U**; sàn **T** |
| 4 | Song song | `HCOS_ARGON2_PARALLELISM_COUNT` = 1; sàn 1 | **U**; sàn **T** |
| 5 | Muối | 16 byte từ nguồn ngẫu nhiên mật mã, **mỗi** mật khẩu một muối | T |
| 6 | Độ dài băm | 32 byte | T |
| 7 | Dạng lưu | chuỗi PHC: `$argon2id$v=19$m=<KiB>,t=<n>,p=<n>$<muối base64>$<băm base64>` ở `users.password_hash` (≤ 255 ký tự, [03 §5.5]) | T |
| 8 | Tham số do ai chốt | P1-AUT-01 đo trên máy tham chiếu (ASM-10) và chọn bộ nhớ lớn nhất sao cho một lần băm nằm trong 150–500 ms; không được xuống dưới sàn ở dòng 2–4 | **U**; VERIFY-BEFORE-USE |
| 9 | Băm lại khi đăng nhập | sau khi xác minh đúng, nếu tham số trong chuỗi PHC khác cấu hình hiện hành thì băm lại và cập nhật (cùng giao dịch với `last_login_at`) | T |
| 10 | Đồng thời | tối đa `HCOS_AUTH_HASH_CONCURRENCY_COUNT` = 2 lần băm cùng lúc mỗi bản `svc-api` (biến đề xuất, [03 §13.3]; bộ nhớ đỉnh 2 × 64 = 128 MiB so với trần 1024 MiB của container, [03 §4.10]); yêu cầu vượt hạn chờ trong hàng đợi tối đa 5 s rồi trả 503 E-API-008 | **U**; VERIFY-BEFORE-USE |
| 11 | Đồng đều thời gian | email không tồn tại hoặc tài khoản bị vô hiệu vẫn chạy **một** lần xác minh Argon2id với chuỗi PHC giả cố định cùng tham số; phản hồi cùng mã, cùng thông điệp (E-AUTH-001) | T (chống dò tài khoản) |
| 12 | Chính sách mật khẩu | độ dài ≥ `HCOS_AUTH_PASSWORD_MIN_LENGTH_COUNT` = 12 ký tự và ≤ `HCOS_AUTH_PASSWORD_MAX_LENGTH_COUNT` = 128 (hai biến đề xuất, [03 §13.3]); chuẩn hóa Unicode NFKC trước khi băm; **không** áp quy tắc thành phần ký tự; từ chối nếu thuộc danh sách mật khẩu phổ biến cục bộ (nguồn danh sách chốt ở P1-AUT-01) hoặc trùng phần tên của email | **U**; VERIFY-BEFORE-USE (hướng dẫn NIST SP 800-63B là **T**) |
| 13 | Hạt tiêu (pepper) | không dùng ở MVP | hạng mục dời lại, [03 §8.12] |
| 14 | Chuẩn hóa email | cắt khoảng trắng, NFKC, hạ chữ thường; phần tên miền chuyển Punycode (IDNA); kết quả ở `users.email_norm` | **U**; VERIFY-BEFORE-USE |
| 15 | Quản trị viên đầu tiên | `HCOS_API_BOOTSTRAP_ADMIN_EMAIL` và `HCOS_API_BOOTSTRAP_ADMIN_PASSWORD_FILE` chỉ có tác dụng khi chưa có `admin` hoạt động; mật khẩu băm Argon2id như thường; sau lần chạy đầu phải gỡ khỏi môi trường (còn đặt ⇒ nhật ký `warn`) | [03 §3.5] |
| 16 | Không có | luồng quên mật khẩu, đổi mật khẩu, MFA ở MVP | ghi ở [03 §13.5] |

#### 6.3.5 Chống dò mật khẩu: bộ đếm và khóa mềm · [03 §8.5]

Hai lớp độc lập: **giới hạn tốc độ theo IP** ([03 §8.7]) và **khóa mềm theo tài khoản** (mục này). Bộ đếm nằm ở Redis ([03 §7.4] dòng 8 và 9), **không** ở MySQL ([03 §5.5]). Khóa tài khoản dùng băm SHA-256 của `email_norm` (không lưu email rõ ở Redis) và áp dụng **cả khi email không tồn tại**, để phản hồi không lộ tài khoản có thật.

| # | Hạng mục | Quy tắc | Biến |
|---|---|---|---|
| 1 | Đếm | mỗi lần đăng nhập sai: tăng `hcos:auth:fail:acct:<sha256>` (đặt lại TTL = `HCOS_AUTH_LOCK_MAX_S` sau mỗi lần sai); mỗi lần đăng nhập đúng: xóa khóa đó | `HCOS_AUTH_LOCK_MAX_S` = 900 |
| 2 | Ngưỡng | khi bộ đếm đạt `HCOS_AUTH_LOCK_THRESHOLD_COUNT` = 5 (số lần sai **liên tiếp**) thì bắt đầu khóa | **U** |
| 3 | Thời gian khóa | với lần sai thứ c ≥ 5: mức n = c − 5 + 1; thời gian khóa = nhỏ hơn của (`HCOS_AUTH_LOCK_BASE_S` × 2^(n−1)) và `HCOS_AUTH_LOCK_MAX_S`; chuỗi kết quả: 60, 120, 240, 480, 900, 900, … giây | `HCOS_AUTH_LOCK_BASE_S` = 60 (**U**) |
| 4 | Lưu khóa | `SET hcos:auth:lock:acct:<sha256>` = n, TTL = thời gian khóa | |
| 5 | Khi đang khóa | mọi lần thử (kể cả mật khẩu đúng) trả ngay 429 E-AUTH-006 kèm `Retry-After` = TTL còn lại; **không** chạy Argon2id (không tốn CPU) | |
| 6 | Xóa khóa | khi hết TTL; không có lệnh gỡ khóa thủ công ở MVP (quản trị viên chờ hoặc ghi điểm mở [03 §13.5]) | |
| 7 | Nhật ký | ghi audit `auth.login` (outcome `denied`, `error_code`; `details` chứa băm email rút gọn 12 ký tự đầu, **không** chứa email rõ) và `auth.lock` (`details.level` = n) khi bắt đầu khóa; IP ghi ở dạng đã cắt (`client_ip_trunc`, [03 §5.5]); không ghi mật khẩu | |
| 8 | Đăng ký (API-AUTH-01) | không có khóa mềm; chịu giới hạn theo IP ([03 §8.7]); email đã tồn tại ⇒ 400 E-API-001 (chấp nhận khả năng dò email ở đăng ký, giảm nhẹ bằng giới hạn IP; ghi ở [03 §13.5]) | |
| 9 | Rủi ro chấp nhận | kẻ tấn công cố ý sai 5 lần để khóa nạn nhân tối đa 900 s mỗi lượt; giảm nhẹ bằng trần 900 s và giới hạn theo IP | RISK ở [14] |

**IP và đồng hồ.** Địa chỉ IP lấy từ kết nối trực tiếp; chỉ khi `HCOS_API_TRUST_PROXY_COUNT` > 0 mới đọc `X-Forwarded-For`, bỏ đúng số tầng đó từ **cuối** danh sách (đặt sai ⇒ giả mạo IP, [03 §3.5]). IPv6 được gộp theo tiền tố /64 khi đếm (**U**; VERIFY-BEFORE-USE). Mọi TTL tính bằng đồng hồ của Redis, không dùng đồng hồ của `svc-api`.

#### 6.3.6 Phân quyền và kiểm soát truy cập đối tượng · [03 §8.9]

Nguyên tắc **deny-by-default** (ADR-012): quyền được kiểm **ở service**, không dựa vào giao diện hay phần mềm trung gian của Next.js làm cổng duy nhất (EV-012).

| # | Bước (theo thứ tự) | Quy tắc | Thất bại ⇒ |
|---|---|---|---|
| 1 | Danh sách route | khi khởi động, `svc-api` đối chiếu mọi route đã đăng ký với bảng API ở [01 §8.2]; route **không** khai báo vai trò tối thiểu, hoặc không có trong bảng, ⇒ **ứng dụng không khởi động** | lỗi khởi động |
| 2 | Xác thực | [03 §8.1] (hoặc JWT dịch vụ [03 §8.6] cho route `internal`) | 401 E-AUTH-002 |
| 3 | Vai trò | thứ tự `viewer` < `analyst` < `planner` < `admin`; route đòi vai trò tối thiểu theo cột "Vai trò tối thiểu" của [01 §8.2]; route `public` không cần token; `service` và `internal` chỉ có ở mạng nội bộ | 403 E-AUTH-003 (`reason` = `role`) |
| 4 | Đối tượng | theo ma trận [01 §8.4]: quyền trên đối tượng của **người khác** (kịch bản nháp, run) chỉ có ở `planner` và `admin` (đọc tất cả, hủy mọi run); `analyst` chỉ thao tác trên đối tượng có `owner_id` bằng `sub`; `viewer` chỉ đọc kịch bản `published` và kết quả | **404 E-API-002** (không lộ đối tượng có tồn tại), không dùng 403 |
| 5 | Trạng thái | thao tác phải hợp sơ đồ vòng đời ([03 §5.8] dòng 3) | 409 E-API-003 |
| 6 | Thao tác đặc quyền | route `admin` và API-USR-02, API-OPS-03, API-ING-01 đọc `users.role` và `is_active` từ MySQL **tại thời điểm yêu cầu** (không tin claim `role`) | 403 E-AUTH-003 |

**Đổi vai trò (API-USR-02).** Vai trò hợp lệ: `viewer`, `analyst`, `planner`, `admin`. Bị từ chối bằng 403 E-AUTH-005 khi: người gọi tự đổi vai trò của chính mình; đổi hoặc vô hiệu hóa quản trị viên hoạt động **cuối cùng**; vai trò không thuộc tập hợp lệ (khi đó là 400 E-API-001). Cập nhật dùng khóa lạc quan `row_version` ([03 §5.8] dòng 3); mọi lần đổi ghi `audit_log` (`user.role_change`) và thu hồi phiên theo [03 §8.2] dòng 6.

**Kiểm thử sinh từ ma trận.** Bộ test (TST-SEC-01) sinh tự động mọi cặp (vai trò × route × quan hệ sở hữu) từ [01 §8.2] và [01 §8.4]; chỉ cặp được phép mới thành công, mọi cặp khác bị từ chối đúng mã ở bảng trên. Không có ngoại lệ viết tay.


### 6.4 [C] Giới hạn tốc độ (nguồn [03 §9])

*Giới hạn kích thước và tải ở [03 §9.6].*

#### 6.4.1 Giới hạn tốc độ · [03 §9.2]

**Các lớp giới hạn** · [03 §9.2.1]

Bảng gom mọi giới hạn tốc độ và hạn mức; [03 §8.7] đã chốt các lớp bảo vệ xác thực, ở đây là danh sách **đầy đủ** kèm hành vi khi Redis hỏng. Giá trị mặc định lấy từ [03 §3.5]; giá trị **U** đo ở BM-API-01.

| # | Lớp | Áp cho | Khóa đếm | Biến | Mặc định | Cửa sổ | Khi Redis hỏng | Vượt hạn ⇒ |
|---|---|---|---|---|---|---|---|---|
| 1 | L1 `ip` | API-AUTH-01, 02, 03 và mọi yêu cầu **chưa** xác thực (kể cả lỗi và preflight CORS) | `hcos:rl:ip:<ip>:<idx>` (IPv6 gộp /64) | `HCOS_RL_IP_PUBLIC_PER_MIN` | 10 | 60 s | **từ chối** 503 E-API-008 (đóng khi lỗi: khóa mềm [03 §8.5] cũng ở Redis) | 429 E-API-006 + `Retry-After` |
| 2 | L2 `user` | mọi route đã xác thực | `hcos:rl:user:<sub>:<idx>` | `HCOS_RL_USER_PER_MIN` | 120 | 60 s | dùng **bộ đếm trong bộ nhớ** của tiến trình, cùng hạn mức, riêng mỗi bản `svc-api` (suy giảm có kiểm soát) | 429 E-API-006 |
| 3 | L3 `run` | POST tạo run (API-RUN-01) | `hcos:rl:run:<sub>:<idx>` | `HCOS_RL_USER_RUN_CREATE_PER_H` | 10 | 3600 s | **từ chối** 503 E-API-008 (tạo run bị từ chối khi Redis hỏng, [01 §11.3]) | 429 E-API-006 |
| 4 | L4 `wsc` | bắt tay WebSocket mới (API-WS-01) | `hcos:rl:wsc:<ip>:<idx>` | `HCOS_RL_IP_WS_CONNECT_PER_MIN` | 20 | 60 s | từ chối bắt tay 503 (không có Pub/Sub để phát) | 429 ở bước bắt tay HTTP, trước khi nâng cấp giao thức |
| 5 | L5 `wsm` | thông điệp client gửi trên **một** kết nối WebSocket | bộ nhớ, theo kết nối | `HCOS_RL_WS_MESSAGE_PER_MIN` (mới, [03 §13.3]) | 600 | 60 s | không dùng Redis | đóng kết nối mã 4429 ([03 §7.10]) |
| 6 | L6 `lock` | khóa mềm theo tài khoản | [03 §8.5] | `HCOS_AUTH_LOCK_THRESHOLD_COUNT` | 5 lần sai | [03 §8.5] | theo [03 §8.5]: từ chối đăng nhập | 429 E-AUTH-006 |
| 7 | L7 `cap` | run đang hoạt động của một người; hàng đợi run toàn hệ thống | MySQL, [03 §5.8] hàng 5 (không dùng Redis) | `HCOS_API_RUN_MAX_CONCURRENT_COUNT`; `HCOS_API_RUN_QUEUE_MAX_COUNT` | 2; 100 | – | không liên quan | 429 E-API-006 |

Miễn giới hạn tốc độ của ứng dụng: API-SYS-01 (`/healthz`) và API-SYS-03 (`/version`) công khai vốn tĩnh và rẻ, cùng cổng quản trị `/readyz` và `/metrics` (chỉ nội bộ, [03 §4.2]). Một yêu cầu thuộc **nhiều** lớp (ví dụ L2 và L3) phải qua **tất cả**; lớp có `Remaining` nhỏ nhất quyết định tiêu đề [03 §9.2.3].

**Thuật toán: bộ đếm cửa sổ cố định** · [03 §9.2.2]

Chọn **cửa sổ cố định** vì chỉ cần hai lệnh Redis có sẵn ở nhóm lệnh của tài khoản `api` ([03 §7.3]: `INCR`, `EXPIRE`), không cần Lua hay giao dịch. Nhược điểm đã biết: ở ranh giới hai cửa sổ có thể lọt tối đa **2L** yêu cầu trong khoảng ngắn; chấp nhận cho MVP (**U**; VERIFY-BEFORE-USE ở BM-API-01), phương án nâng cấp ở [03 §13.5].

```
HÀM kiem_gioi_han(lop, chu_the, L, W):
  t    ← đồng hồ của svc-api (giây; NTP)
  idx  ← floor(t / W)
  k    ← "hcos:rl:" + lop + ":" + chu_the + ":" + idx
  # một vòng khứ hồi (pipeline), KHÔNG dùng MULTI hay Lua
  n    ← INCR k
  EXPIRE k, W, NX            # chỉ đặt TTL nếu khóa chưa có TTL: tự lành nếu tiến trình chết giữa hai lệnh
  reset ← max(1, ceil(W − (t − idx·W)))
  nếu n ≤ L:  QUA;       còn_lại ← L − n
  ngược lại:  TỪ CHỐI;   còn_lại ← 0
```

| # | Quy tắc | Nội dung |
|---|---|---|
| 1 | Đếm cả yêu cầu bị từ chối | không `DECR`: khóa luân phiên theo `idx` nên máy khách dừng gửi sẽ được mở ở cửa sổ kế tiếp; không cần thuật toán hoàn trả |
| 2 | Lệnh thử lại | `INCR` hết thời gian (`HCOS_REDIS_COMMAND_TIMEOUT_MS`) **không** thử lại (không idempotent, sai số đếm ±1 chấp nhận được); coi là Redis hỏng cho lần đó |
| 3 | Chủ thể L1 | IP máy khách: chỉ đọc `X-Forwarded-For` khi `HCOS_API_TRUST_PROXY_COUNT` lớn hơn 0 và bỏ đúng ngần ấy hop cuối; ngược lại dùng địa chỉ kết nối; IPv6 gộp theo /64 |
| 4 | Chủ thể L2, L3 | `sub` của access JWT, **không** theo IP |
| 5 | Vị trí trong chuỗi xử lý | sau bộ lọc CORS và xác minh JWT, **trước** phân tích thân yêu cầu; yêu cầu bị từ chối không tới handler |
| 6 | Đồng hồ | lệch giữa các bản `svc-api` ≤ 1 s là chấp nhận; cảnh báo ALR khi lệch > 5 s ([03 §7.13] hàng 8) |
| 7 | Yêu cầu nội dung | `EXPIRE … NX` cần Redis từ 7.0; xác nhận ở P1-BUS-01 (**U**; VERIFY-BEFORE-USE) |

**Tiêu đề phản hồi** · [03 §9.2.3]

| # | Tiêu đề | Khi nào | Giá trị |
|---|---|---|---|
| 1 | `RateLimit-Limit` | mọi phản hồi của route thuộc một lớp có đếm Redis hoặc bộ nhớ (L1 đến L5) | $L$ của lớp có `Remaining` nhỏ nhất |
| 2 | `RateLimit-Remaining` | như trên | `còn_lại`, số nguyên không âm |
| 3 | `RateLimit-Reset` | như trên | `reset` tính bằng **giây còn lại** của cửa sổ, số nguyên ≥ 1 |
| 4 | `Retry-After` | chỉ khi 429 và E-API-008 biết thời điểm | bằng `reset` (429) hoặc thời gian mở còn lại của ngắt mạch ([03 §9.5]); số giây nguyên |

Nhãn: ba tiêu đề `RateLimit-*` theo bản thảo IETF `draft-ietf-httpapi-ratelimit-headers` (**T**; là bản thảo, tên có thể đổi ở bản sau, nên **VERIFY-BEFORE-USE** ở P1-API-01); `Retry-After` theo RFC 9110 mục 10.2.3 (**W**).


## 7. Cấu hình, triển khai, vận hành

Chương này trả lời: **chạy nó ở đâu, bằng lệnh nào, cấu hình bằng gì, theo dõi và phục hồi ra sao**. Có ba cách chạy:

| # | Cách chạy | Tầng | Lệnh vào | Khi nào |
|---|---|---|---|---|
| 1 | cục bộ không Docker | B | `npm run dev` (sau khi cài và seed) | phát triển hằng ngày |
| 2 | Docker Compose | B | `npm run compose:up` (§7.1) | kiểm bản dựng, chạy thử E2E |
| 3 | Internet (Atlas, Render, Netlify) | B | theo §7.2 | nộp bài, bảo vệ |
| 4 | Docker Compose nhiều service | C | `docker compose` với hồ sơ (profile) (§7.5) | dựng City OS |

### 7.1 [B] Cấu hình, biến môi trường, Compose, README, kiểm bí mật, lệnh npm, CI (nguồn [21 §9])

*Bẫy đã biết khi dựng ([21 §9.8]) được chuyển sang phần hướng dẫn: §8.6.*

#### 7.1.1 Bố cục kho nộp bài · [21 §9.1]

Kho nộp bài là **kho riêng của nhóm** (đề yêu cầu lịch sử commit của chính nhóm), chứa đúng các đường dẫn dưới đây; **giữ nguyên đường dẫn** như trong monorepo City OS để sau này hợp nhất bằng sao chép hoặc `git subtree` ([21 §3.3]). Dùng npm workspaces như [03 §1.2] hàng 2; **cấm** trộn yarn hay pnpm.

```text
repo-btl/
├─ README.md   .gitignore   .editorconfig   package.json (workspaces)   package-lock.json
├─ compose.btl.yaml   .env.example (biến Compose)
├─ apps/btl-web/                       (§8.1)
├─ services/btl-api/
│  ├─ src/
│  │  ├─ server.ts  app.ts  config.ts  db.ts
│  │  ├─ shared/    errors  validate  auth  rbac  pagination  logger  limits  normalize
│  │  └─ modules/   auth  users  catalog  reports-write  reports-query  engage  stats  health
│  │                (mỗi module: routes  controller  service  model  schemas  *.test)
│  ├─ scripts/      seed  indexes  recount  bench-bcrypt
│  ├─ tests/        api (kiểm bằng CSDL thật)  unit
│  └─ Dockerfile   .env.example   package.json   tsconfig.json
├─ infra/btl/       mongo-init/ (tạo người dùng ứng dụng)   nginx/default.conf
├─ docs/            API.md   limits.json   report/   slides/   screenshots/   ai-log.md (nếu dùng AI)
└─ .github/         workflows/btl-ci.yml   pull_request_template.md
```

Hai lỗi hay gặp: (1) API chạy ESM (`"type": "module"`, `module` và `moduleResolution` là `NodeNext`) nên mọi `import` tương đối trong mã nguồn viết **có đuôi `.js`**; (2) bắt đầu phát triển bằng `tsx` (**U**) còn bản chạy thật là JavaScript đã biên dịch ở `dist/`.

#### 7.1.2 Biến môi trường · [21 §9.2]

Tiền tố `BTL_` thuộc nhóm riêng của hồ sơ BTL, **không** thuộc nhóm `HCOS_*` của [03 §3] (bản vá ở Phụ lục B hàng 4). Giá trị ở cột "Mặc định khởi đầu" là cho môi trường phát triển; cột "Bí mật" là **có** thì **không bao giờ** nằm trong Git.

| # | Biến | Phía | Mặc định khởi đầu | Bí mật | Ghi chú |
|---|---|---|---|---|---|
| 1 | `NODE_ENV` | API | `development` (`production` trong Compose và trên Render; `test` khi chạy test) | không | |
| 2 | `BTL_PORT` | API | `4200` | không | Render đặt cổng bằng biến `PORT`; API đọc `BTL_PORT`, nếu rỗng thì đọc `PORT` (**U**: kiểm tài liệu Render) |
| 3 | `BTL_MONGO_URI` | API | `mongodb://btl:CHANGE_ME@localhost:27017/hcos_btl?authSource=hcos_btl`; Compose: máy chủ `btl-mongo`; Atlas: `mongodb+srv://btl_app:CHANGE_ME@<cụm>.mongodb.net/hcos_btl?retryWrites=true&w=majority` | **có** | chứa mật khẩu |
| 4 | `BTL_JWT_SECRET` | API | không có mặc định; ≥ 32 byte ngẫu nhiên | **có** | API **từ chối khởi động** nếu thiếu hoặc ngắn hơn 32 byte |
| 5 | `BTL_JWT_ISSUER` | API | `hcos-btl` | không | |
| 6 | `BTL_JWT_AUDIENCE` | API | `hcos-btl-web` | không | |
| 7 | `BTL_ACCESS_TTL_S` | API | `900` | không | |
| 8 | `BTL_REFRESH_TTL_DAYS` | API | `7` | không | |
| 9 | `BTL_BCRYPT_COST` | API | `10` (`test`: `4`) | không | [21 §7.1] hàng 2; khoảng cho phép 4–14 |
| 10 | `BTL_CORS_ORIGINS` | API | `http://localhost:3200` | không | danh sách ngăn cách bằng dấu phẩy |
| 11 | `BTL_TRUST_PROXY` | API | `0` (Render: `1`) | không | số lớp proxy tin cậy |
| 12 | `BTL_BODY_LIMIT_KB` | API | `100` | không | |
| 13 | `BTL_RATE_GLOBAL_MAX`, `BTL_RATE_GLOBAL_WINDOW_S` | API | `300`, `900` | không | [21 §7.5] |
| 14 | `BTL_RATE_LOGIN_MAX`, `BTL_RATE_LOGIN_WINDOW_S` | API | `10`, `900` | không | |
| 15 | `BTL_RATE_REGISTER_MAX`, `BTL_RATE_REGISTER_WINDOW_S` | API | `5`, `3600` | không | |
| 16 | `BTL_RATE_REFRESH_MAX`, `BTL_RATE_REFRESH_WINDOW_S` | API | `30`, `900` | không | |
| 17 | `BTL_RATE_COMMENT_MAX`, `BTL_RATE_COMMENT_WINDOW_S` | API | `30`, `3600` | không | |
| 18 | `BTL_RATE_REPORT_MAX`, `BTL_RATE_REPORT_WINDOW_S` | API | `20`, `3600` | không | |
| 19 | `BTL_LOG_LEVEL` | API | `info` | không | `error`, `warn`, `info`, `debug` |
| 20 | `BTL_AUTO_INDEX` | API | `true` (`production`: `false`) | không | [21 §5.1] hàng 7 |
| 21 | `BTL_ALLOW_SEED` | API | `false` | không | [21 §5.10] |
| 22 | `BTL_SEED_PASSWORD` | lệnh seed | không có mặc định | **có** | mật khẩu của công dân và cán bộ mẫu; lệnh seed từ chối chạy nếu thiếu |
| 23 | `BTL_SEED_ADMIN_PASSWORD` | lệnh seed | không có mặc định | **có** | mật khẩu admin mẫu; **khác** `BTL_SEED_PASSWORD` |
| 24 | `BTL_SEED_RNG` | lệnh seed | `20261117` | không | hạt giống ngẫu nhiên ([21 §5.10] hàng 6) |
| 25 | `BTL_TEST_MONGO_URI` | test API | `mongodb://btl:CHANGE_ME@localhost:27017/hcos_btl_test?authSource=hcos_btl` | **có** | tên CSDL **phải** kết thúc bằng `_test`, nếu không bộ test từ chối chạy (chống xóa nhầm CSDL thật) |
| 26 | `VITE_BTL_API_URL` | giao diện (dựng) | `http://localhost:4200/api/v1` | không | chỉ biến tiền tố `VITE_` mới lộ ra mã trình duyệt; **công khai** theo thiết kế |
| 27 | `BTL_MONGO_ROOT_PASSWORD` | Compose | không có mặc định | **có** | tài khoản root của `btl-mongo` (chỉ dùng để khởi tạo) |
| 28 | `BTL_MONGO_APP_PASSWORD` | Compose | không có mặc định | **có** | mật khẩu người dùng `btl` (quyền `readWrite` trên `hcos_btl`) |
| 29 | `BTL_API_PORT`, `BTL_WEB_PORT` | Compose | `4200`, `3200` | không | cổng công bố trên `127.0.0.1` |

Cổng `4200` và `3200` **không** trùng bảng cổng của City OS ([03 §4.5]: 3000, 3010, 3001, 3011, 4000, 4010, 4100, 4110, 5000, 5010, 5100, 5110, 3003, 9090, 8443, 8080); cổng 27017 của Mongo **không** được công bố ra máy chủ.

#### 7.1.3 Docker Compose · [21 §9.3]

Tệp `compose.btl.yaml` **độc lập** (có Mongo riêng); không khai khóa `version:` ([03 §1.2] hàng 7). Tên dự án `hcos-btl`. Khi hợp nhất vào Compose của City OS thì thêm `profiles: ["btl"]` cho các dịch vụ (Phụ lục B hàng 4).

| # | Dịch vụ | Ảnh hoặc build | Cổng (host → container) | Khối lượng | Kiểm tra sống | Phụ thuộc | Ràng buộc bảo mật |
|---|---|---|---|---|---|---|---|
| 1 | `btl-mongo` | `mongo` 8.0.x (thẻ và digest, **U**; [03 §1.2] hàng 9) | không công bố (nội bộ 27017) | `vol_btl_mongo` → `/data/db`; `infra/btl/mongo-init` → `/docker-entrypoint-initdb.d` chỉ đọc | `mongosh` gọi `ping`; chu kỳ 10 s, quá hạn 5 s, thử 6 lần, khởi đầu 20 s | – | bật xác thực (biến root); `mem_limit` 768m (**U**) |
| 2 | `btl-api` | build `services/btl-api/Dockerfile` (ngữ cảnh là gốc kho) | `127.0.0.1:${BTL_API_PORT}` → 4200 | không (`read_only: true`, `tmpfs` cho `/tmp`) | `wget` tới `/healthz`; chu kỳ 15 s | `btl-mongo` khỏe | người dùng `node` (không root); `cap_drop: [ALL]`; `security_opt: [no-new-privileges:true]`; `mem_limit` 512m |
| 3 | `btl-web` | build `apps/btl-web/Dockerfile` | `127.0.0.1:${BTL_WEB_PORT}` → 8080 | không (`read_only: true`, `tmpfs` cho `/tmp`) | `wget` tới `/`; chu kỳ 15 s | – | ảnh nginx không đặc quyền; `cap_drop: [ALL]`; `mem_limit` 128m |
| 4 | `btl-seed` | ảnh của `btl-api`; lệnh chạy `scripts/seed` đã biên dịch | – | – | – | `btl-mongo` khỏe | hồ sơ Compose `seed`: chỉ chạy khi gọi rõ (`docker compose -f compose.btl.yaml --profile seed run --rm btl-seed`) |

Mạng: một mạng cầu `btl_net`. Mọi dịch vụ `restart: unless-stopped` trừ `btl-seed`. Biến `NODE_ENV=production` và các biến API ở [21 §9.2] truyền cho `btl-api` qua `environment` từ tệp `.env` của Compose; `VITE_BTL_API_URL` là **tham số dựng** của `btl-web`.

Dockerfile:

| # | Ảnh | Giai đoạn và việc làm |
|---|---|---|
| 1 | `btl-api` | (a) `deps`: cơ sở `node` 24 bản Alpine (thẻ và digest, **U**); chép `package.json` gốc, `package-lock.json`, `services/btl-api/package.json`; chạy `npm ci --workspace=services/btl-api` (**U**: kiểm cờ ở lần dựng đầu); (b) `build`: chép mã nguồn, biên dịch TypeScript ra `dist/`; (c) `run`: `NODE_ENV=production`, chỉ phụ thuộc chạy thật (`--omit=dev`), chép `dist/`, người dùng `node`, cổng 4200, lệnh khởi chạy `node dist/server.js` |
| 2 | `btl-web` | (a) `build`: `node` 24 Alpine; nhận `ARG VITE_BTL_API_URL`; `npm ci --workspace=apps/btl-web`; dựng Vite ra `apps/btl-web/dist`; (b) `run`: `nginxinc/nginx-unprivileged` (thẻ và digest **U**); chép `dist` vào thư mục phục vụ và `infra/btl/nginx/default.conf` |

`default.conf` của nginx: mọi đường dẫn không phải tệp rơi về `/index.html` (SPA); tệp trong `assets/` có `Cache-Control: public, max-age=31536000, immutable`; `index.html` có `no-cache`; thêm bộ tiêu đề bảo mật ở [21 §7.5] hàng 2–4; bật `gzip`; cổng nghe 8080.

#### 7.1.4 Mẫu README (bắt buộc đủ mười hai mục) · [21 §9.4]

| # | Mục của README | Nội dung bắt buộc |
|---|---|---|
| 1 | tên đề tài và mô tả | một đoạn mô tả; hai ảnh chụp màn hình |
| 2 | thành viên | họ tên, mã sinh viên, trưởng nhóm |
| 3 | công nghệ | bảng gói và phiên bản ([21 §8.1], [21 §5.1], [21 §7.1]) |
| 4 | cấu trúc thư mục | cây ở [21 §9.1] |
| 5 | yêu cầu môi trường | Node.js 24.x LTS, npm đi kèm, MongoDB 8.0 (cục bộ hoặc Atlas) hoặc Docker |
| 6 | chạy cục bộ | hai cách: (a) không Docker: sao chép `.env.example` thành `.env` rồi điền, `npm ci`, `npm run db:seed`, `npm run dev`; (b) Docker: `npm run compose:up` |
| 7 | biến môi trường và tài khoản demo | bảng tên biến (không giá trị thật); **chỉ email** của tài khoản demo, mật khẩu đưa riêng cho giảng viên |
| 8 | **phân công theo chức năng** | bảng: thành viên, lát cắt, chức năng, điểm cuối, màn hình, collection, CRUD chứng minh; **khớp** lịch sử commit ([21 §11.5]) |
| 9 | API | liên kết `docs/API.md` |
| 10 | kiểm thử | lệnh `npm test`, `npm run e2e` và cách đọc kết quả |
| 11 | triển khai | địa chỉ giao diện và API đã deploy; ghi chú khởi động lạnh ~1 phút ([21 §10.4]) |
| 12 | giấy phép và ghi nhận | giấy phép; ghi nhận công cụ AI đã dùng (nếu giảng viên cho phép, [21 §2.5] hàng 2) |

#### 7.1.5 Danh sách kiểm "không lộ bí mật" · [21 §9.5]

| # | Kiểm | Lệnh hoặc cách làm | Khi nào |
|---|---|---|---|
| 1 | `.env` bị bỏ qua | `git check-ignore .env` | trước commit đầu và trước nộp |
| 2 | không có tệp `.env*` nào được theo dõi ngoài `.env.example` | `git ls-files` lọc tên `.env` | mỗi PR |
| 3 | không có chuỗi kết nối chứa mật khẩu | `git grep -n -I -E "mongodb(\+srv)?://[^ ]+:[^ ]+@"` chỉ được khớp với giá trị giữ chỗ `CHANGE_ME` | mỗi PR |
| 4 | không có khóa riêng, token | quét bằng công cụ phát hiện bí mật (`gitleaks`, **U**) trong CI ([21 §9.7]) | mỗi PR |
| 5 | lịch sử cũng sạch | quét toàn bộ lịch sử trước khi nộp | một lần, 2 ngày trước hạn |
| 6 | ảnh Docker không chứa bí mật | `ARG` chỉ có `VITE_BTL_API_URL` ([21 §7.6] hàng 5) | khi sửa Dockerfile |

#### 7.1.6 Lệnh npm · [21 §9.6]

| # | Lệnh (gốc kho) | Việc làm |
|---|---|---|
| 1 | `npm run dev` | chạy song song API (cổng 4200) và giao diện (cổng 3200) |
| 2 | `npm run build` | dựng API ra `dist/` và giao diện ra `apps/btl-web/dist` |
| 3 | `npm run lint`, `npm run typecheck` | ESLint và `tsc --noEmit` cho cả hai gói |
| 4 | `npm test`, `npm run test:api`, `npm run test:web` | chạy toàn bộ, chỉ API, chỉ giao diện |
| 5 | `npm run e2e` | Playwright trên bản dựng cục bộ ([21 §12.3] BT58–BT61) |
| 6 | `npm run db:seed` | nạp dữ liệu mẫu ([21 §5.10]); cờ `--reset` xóa trước |
| 7 | `npm run db:indexes` | tạo và đồng bộ chỉ mục ([21 §5.8]) |
| 8 | `npm run db:recount` | tính lại `voteCount`, `commentCount` và dọn bình luận, bình chọn mồ côi ([21 §5.9]) |
| 9 | `npm run bench:bcrypt` | in thời gian băm cho hệ số 8–14 để chọn `BTL_BCRYPT_COST` |
| 10 | `npm run check:secrets` | chạy danh sách kiểm 1–4 của [21 §9.5] |
| 11 | `npm run compose:up`, `compose:down`, `compose:reset` | `docker compose -f compose.btl.yaml` lên, xuống, xuống kèm xóa khối lượng |

#### 7.1.7 Tích hợp liên tục (GitHub Actions) · [21 §9.7]

Tệp `.github/workflows/btl-ci.yml`, chạy ở mỗi PR và mỗi lần đẩy vào `main`:

| # | Công việc | Việc làm | Dịch vụ phụ | Chặn merge |
|---|---|---|---|---|
| 1 | `static` | `npm ci`, lint, typecheck | – | có |
| 2 | `test-api` | `npm run test:api` | container `mongo:8.0` với `BTL_TEST_MONGO_URI` trỏ tới nó | có |
| 3 | `test-web` | `npm run test:web` | – | có |
| 4 | `build` | `npm run build` | – | có |
| 5 | `secret-scan` | quét bí mật trên diff và lịch sử ([21 §9.5] hàng 4) | – | có |
| 6 | `e2e` | Playwright với Compose | Docker | không (chỉ báo) ở MVP |


### 7.2 [B] Triển khai lên Internet: Atlas, Render, Netlify (nguồn [21 §10])

#### 7.2.1 Kiến trúc đích · [21 §10.1]

```text
 Trình duyệt ──HTTPS──► Giao diện tĩnh (Netlify, hoặc Cloudflare Pages, hoặc Vercel)
      │                    apps/btl-web/dist  +  public/_headers  +  public/_redirects
      │
      └──HTTPS, CORS──► API Express (Render, dịch vụ web miễn phí) ──TLS──► MongoDB Atlas M0 (hcos_btl)
```

Ba thành phần độc lập, ba nhà cung cấp, **chi phí 0 đồng và không cần nhập thẻ**. Dự phòng cho cả ba là `compose.btl.yaml` chạy trên máy dùng để demo ([21 §9.3]).

#### 7.2.2 Ma trận nền tảng · [21 §10.2]

Số liệu **W** ghi nhận ngày 2026-11-18 từ nguồn ở [21 §15]; số liệu không có nhãn **W** phải kiểm lại trên trang giá hiện hành trước khi dựa vào.

| # | Thành phần | Lựa chọn chính | Dự phòng | Giới hạn miễn phí đã ghi nhận | Nhãn |
|---|---|---|---|---|---|
| 1 | giao diện tĩnh | Netlify gói miễn phí | Cloudflare Pages; Vercel gói Hobby | Netlify: 100 GB băng thông mỗi tháng, 300 phút dựng mỗi tháng, không cần thẻ. Vercel Hobby: 100 GB băng thông mỗi tháng; chỉ dùng cho dự án phi thương mại (BTL thỏa). Cloudflare Pages: chưa kiểm | **W** ([21 §15] hàng 5); Cloudflare **U** |
| 2 | API Express | Render, dịch vụ web gói miễn phí | Suga hoặc Railway (tín dụng một lần, **U**); hoặc Compose trên máy demo | ngủ sau 15 phút không có yêu cầu; khởi động lại mất khoảng 1 phút; 750 giờ chạy miễn phí mỗi workspace mỗi tháng (hết thì dịch vụ bị treo tới đầu tháng sau); 512 MB RAM và 0,1 CPU (số RAM, CPU chỉ ghi nhận ở lần tra cứu 2026-11-17, trang so sánh ngày 2026-11-18 không nêu lại) | **W** ([21 §15] hàng 4); RAM, CPU **U** ([21 §15] hàng 7) |
| 3 | cơ sở dữ liệu | MongoDB Atlas M0 | `btl-mongo` trong Compose trên máy demo | 0,5 GB lưu trữ (tính cả chỉ mục, dữ liệu BSON chưa nén); tối đa 500 kết nối; 100 thao tác mỗi giây (bị làm chậm khi vượt); 10 GB vào và 10 GB ra mỗi 7 ngày; chạy MongoDB 8.0 và không nâng được; bật được sao lưu (ảnh chụp hằng ngày, giữ tối đa 4); **tự tạm dừng sau 30 ngày không có hoạt động** | **W** ([21 §15] hàng 6) |
| 4 | tên miền | tên miền con do nền tảng cấp (`*.netlify.app`, `*.onrender.com`) | – | không cần mua tên miền | – |
| 5 | CSDL của Render | **không dùng** | – | Postgres miễn phí của Render hết hạn sau 30 ngày; hồ sơ BTL dùng MongoDB nên không liên quan | **W** ([21 §15] hàng 4) |

#### 7.2.3 Các bước · [21 §10.3]

Mọi bí mật nhập **trực tiếp vào bảng điều khiển của nền tảng**, không dán vào Git, tài liệu hay tin nhắn ([21 §7.6]).

| # | Bước | Việc làm | Kiểm khi xong |
|---|---|---|---|
| 1 | Atlas | tạo dự án và cụm M0 (vùng gần Việt Nam nếu có, **U**); tạo người dùng CSDL `btl_app` với vai `readWrite` trên CSDL `hcos_btl` (**không** dùng vai quản trị toàn cụm); mục Network Access thêm `0.0.0.0/0` vì Render miễn phí không có IP đầu ra cố định (**U**, ghi ở [21 §14] điểm mở 6); chép chuỗi kết nối `mongodb+srv://…` vào nơi an toàn | đăng nhập `mongosh` bằng người dùng `btl_app` thấy được CSDL `hcos_btl` |
| 2 | nạp dữ liệu | **từ máy cá nhân**, đặt tạm biến `BTL_MONGO_URI` (Atlas), `NODE_ENV=production`, `BTL_ALLOW_SEED=true`, `BTL_SEED_PASSWORD`, `BTL_SEED_ADMIN_PASSWORD` rồi chạy `npm run db:seed -- --reset` và `npm run db:indexes`; **không** lưu các biến này vào tệp trong kho | Atlas hiện 7 collection, 60 phản ánh |
| 3 | Render | New → Web Service → nối kho GitHub; thư mục gốc để **trống** (gốc kho, vì npm workspaces cần `package-lock.json` gốc); lệnh dựng `npm ci --workspace=services/btl-api && npm run build --workspace=services/btl-api`; lệnh chạy `node services/btl-api/dist/server.js` (hai lệnh này **U**: kiểm cờ `--workspace` ở lần dựng đầu); Health Check Path `/healthz`; gói Free; vùng gần Việt Nam nếu có; Auto-Deploy bật cho nhánh `main` | nhật ký Render báo dịch vụ chạy; `GET /healthz` trả 200 |
| 4 | biến môi trường trên Render | `NODE_ENV=production`; `BTL_MONGO_URI`; `BTL_JWT_SECRET` (sinh **mới**, không dùng lại khóa cục bộ); `BTL_CORS_ORIGINS` (điền ở bước 6); `BTL_TRUST_PROXY=1`; `BTL_AUTO_INDEX=false`; `BTL_BCRYPT_COST` theo kết quả `npm run bench:bcrypt` **chạy trên Render** (mặc định 10) | `GET /readyz` trả 200 |
| 5 | giao diện | Netlify → Import from Git; thư mục gốc để trống; lệnh dựng `npm ci --workspace=apps/btl-web && npm run build --workspace=apps/btl-web`; thư mục xuất bản `apps/btl-web/dist`; biến `VITE_BTL_API_URL` = địa chỉ API Render kèm `/api/v1`; tệp `public/_redirects` chứa quy tắc đưa mọi đường dẫn về `index.html` với mã 200; tệp `public/_headers` theo [21 §7.5] (thay `<nguồn API>`) | trang chủ mở được; tải lại ở đường dẫn sâu như `/reports/abc` không ra 404 của nền tảng |
| 6 | khép vòng CORS | quay lại Render đặt `BTL_CORS_ORIGINS` = địa chỉ giao diện Netlify (không dấu `/` cuối); triển khai lại | trình duyệt không báo lỗi CORS ở bảng điều khiển |
| 7 | kiểm khói | thực hiện BT61 ([21 §12.3]): `/healthz`, `/readyz`, danh sách hiện dữ liệu mẫu, đăng ký, đăng nhập, tạo phản ánh, cán bộ đổi trạng thái, thống kê; mở công cụ nhà phát triển kiểm tiêu đề bảo mật và không có lỗi CSP, CORS | cả tám việc đạt |
| 8 | ghi nhận | chép hai địa chỉ vào README mục 11 và báo cáo chương 8; chụp ảnh màn hình đã deploy vào `docs/screenshots/` | – |

#### 7.2.4 Khởi động lạnh và vận hành ngày bảo vệ · [21 §10.4]

| # | Rủi ro | Cách xử lý |
|---|---|---|
| 1 | Render ngủ sau 15 phút; yêu cầu đầu tiên mất khoảng 1 phút (**W**) | 10 phút trước giờ demo mở `GET /healthz` rồi thao tác thử; giao diện có biểu ngữ "máy chủ đang khởi động" ([21 §8.4] hàng 8) để người xem hiểu |
| 2 | mạng yếu ở phòng bảo vệ | **phương án B**: laptop chạy `npm run compose:up` với dữ liệu mẫu (cùng bộ dữ liệu nhờ hạt giống cố định); mang sẵn bản Docker đã dựng |
| 3 | cả hai phương án trực tiếp đều hỏng | **phương án C**: video quay sẵn dài 3 phút chiếu kèm lời giải thích; chỉ để cứu buổi bảo vệ, **không** thay demo thật |
| 4 | Atlas tự tạm dừng sau 30 ngày không hoạt động (**W**) | trước hạn nộp một tuần vào Atlas bấm tiếp tục cụm; lên lịch nhắc |
| 5 | hết 750 giờ chạy miễn phí | chỉ chạy **một** dịch vụ Render miễn phí; một dịch vụ chạy liên tục cả tháng khoảng 744 giờ, vẫn dưới 750 (**W**) |
| 6 | ping giữ thức | **có thể** dùng dịch vụ giám sát miễn phí gọi `/healthz` mỗi 10 phút trong 24 giờ trước buổi bảo vệ; kiểm điều khoản của Render trước (**U**), đừng dựa vào cách này cho cả học kỳ |
| 7 | mất dữ liệu demo | `npm run db:seed -- --reset` dựng lại đúng bộ dữ liệu trong vài giây (hạt giống cố định) |

#### 7.2.5 Sao lưu · [21 §10.5]

Trước buổi demo chạy `mongodump` từ máy cá nhân vào thư mục **ngoài** kho Git (ví dụ `~/btl-backup/`), và bật sao lưu của Atlas nếu cụm cho phép (ảnh chụp hằng ngày, giữ 4 bản; **W**). Dữ liệu mẫu dựng lại được bằng lệnh seed nên mất dữ liệu **không** nghiêm trọng; chỉ tài khoản thật tạo trong lúc demo là mất.


### 7.3 [C] Bố cục repo City OS và lệnh chuẩn (nguồn [03 §2])

*Mã sinh và mã không vào Git ở [03 §2.3]; tệp cấu hình công cụ kiểm ở [03 §2.4].*

#### 7.3.1 Cây thư mục đích · [03 §2.1]

Đây là **cây đích**. Khung ban đầu (P0-DEV-03) chỉ tạo phần của pha P0 và P1; thư mục của module hay gói ngành chỉ được tạo khi task của pha đó bắt đầu (AP-04: không viết Tier-2 khi G2 chưa pass). Tên thư mục cấp 1 của mỗi service là danh sách **đóng**: thêm thư mục cấp 1 mới là đổi bố cục ⇒ qua CR.

```text
hanoi-city-os/                          gốc monorepo (tên thư mục tùy ý)
├─ package.json  package-lock.json  .npmrc            JavaScript: npm workspaces (§1.8)
├─ pyproject.toml  uv.lock  .python-version           Python: uv workspace
├─ .tool-versions  .editorconfig  .gitignore  .gitattributes  .dockerignore
├─ .env.example                                       chỉ TÊN biến, sinh từ §3 (không giá trị bí mật)
├─ README.md
├─ .github/
│  ├─ workflows/                                      CI: spec, static, supply, contracts, unit, integration, e2e, bench
│  ├─ CODEOWNERS                                      sinh từ owner-check.yaml (không sửa tay)
│  └─ PULL_REQUEST_TEMPLATE.md                        mẫu ở [CODING_STANDARDS] Phụ lục C
├─ apps/
│  ├─ web/                                            SVC-WEB, cổng 3000
│  └─ ops-console/                                    SVC-OPS, cổng 3001
├─ services/
│  ├─ svc-api/                                        SVC-API, cổng 4000
│  │  ├─ src/                                         auth/ users/ scenarios/ interventions/ runs/ results/ catalogue/
│  │  │                                               calibrations/ ingest-gateway/ ops/ system/ rt/ common/ config/ db/
│  │  ├─ bus/                                         adapter Redis (Streams, Pub/Sub, outbox relay)
│  │  ├─ prisma/                                      schema.prisma, migrations/
│  │  ├─ observability/   tests/
│  │  └─ Dockerfile  package.json  tsconfig.json  prisma.config.ts
│  ├─ svc-ingest/                                     SVC-ING, cổng 4100
│  │  ├─ src/                                         http/ connectors/<nguồn>/ normalize/ licence/ models/ config/
│  │  ├─ bus/  migrations/  observability/  tests/
│  │  └─ Dockerfile  package.json  tsconfig.json
│  ├─ svc-sim/                                        SVC-SIM, cổng 5000
│  │  ├─ controller/                                  FastAPI: API-SIM-01…03; tiêu thụ bus; giám sát worker
│  │  ├─ bus/                                         adapter Redis ngoài
│  │  ├─ sim/                                         gói mô phỏng
│  │  │  ├─ state/ clk/ bus/ geo/ dset/ val/          lõi K và cổng kiểm tra
│  │  │  ├─ spf/                                      khung gói ngành
│  │  │  ├─ net/ dem/ trf/ trfm/ asg/ sig/ mtr/ pop/  nhóm NET
│  │  │  ├─ wx/ hyd/ imp/                             nhóm WX
│  │  │  ├─ scn/ int/ met/ rep/                       nhóm SCN
│  │  │  ├─ uq/ opt/ game/ da/                        nhóm UQ
│  │  │  ├─ pwr/  air/                                Tier-2
│  │  │  ├─ haz/ vul/ wtr/ tel/ hlt/ eco/ sup/ emg/   gói ngành (P11, P12)
│  │  │  └─ str/                                      stress (P13)
│  │  ├─ observability/  tests/                       tests/<module>/, tests/golden/, tests/integration/
│  │  └─ Dockerfile  pyproject.toml
│  └─ svc-cortex/                                     SVC-CRT, cổng 5100
│     ├─ cortex/                                      model/ policy/ decision_log/ llm/ api/
│     ├─ bus/  observability/  tests/
│     └─ Dockerfile  pyproject.toml
├─ packages/
│  ├─ contracts/                                      NGUỒN SỰ THẬT (lá của đồ thị phụ thuộc)
│  │  ├─ openapi/                                     hcos.v1.yaml và phần tách
│  │  ├─ schemas/{events,dat,scenario}/               JSON Schema
│  │  ├─ ownership.json                               chủ ghi từng trường ([CODING_STANDARDS §12.1])
│  │  └─ CHANGELOG.md                                 nhật ký phiên bản hợp đồng CV-n
│  ├─ shared-types/generated/                         SINH: kiểu TypeScript, schema, client
│  └─ contracts-py/hcos_contracts/generated/          SINH: mô hình Python
├─ infra/
│  ├─ compose/                                        compose.yaml, compose.observability.yaml, compose.legacy.yaml, compose.edge.yaml, compose.backup.yaml, envs/
│  ├─ db/                                             mysql/{conf,init}, mongo/{init,collections}, redis/{conf,acl}
│  ├─ backup/                                         Dockerfile, backup.yaml (§10.2.2)
│  └─ observability/                                  otel/, prometheus/{rules}, grafana/{provisioning,dashboards}
├─ tools/
│  ├─ ci/                                             config/ (§2.4) và từng công cụ ci/<tên>/
│  ├─ qa/   security/   council/   agent/
├─ data/
│  ├─ manifests/{datasets,params,models}/             JSON có băm (vào Git)
│  ├─ fixtures/                                       dữ liệu tổng hợp nhỏ (vào Git)
│  └─ raw/  interim/  processed/                      dữ liệu lớn (KHÔNG vào Git; thực tế ở vol_ds)
├─ docs/
│  ├─ spec/                                           01…20, PLAN, AGENTS_RULES, CODING_STANDARDS, tasks/, data/, SPEC_LOCK.md
│  ├─ gates/                                          bằng chứng cổng G0…G5 và P11, P12
│  └─ security/                                       báo cáo ASVS, DPIA kỹ thuật
├─ legacy/                                            Tier-0 cũ (mã mới không import)
└─ locks/                                             locks/<AREA>.lock
```

#### 7.3.2 Tên workspace, gói và lệnh chuẩn · [03 §2.5]

| # | Đối tượng | Quy ước |
|---|---|---|
| 1 | gói npm | phạm vi `@hcos/`: `@hcos/web`, `@hcos/ops-console`, `@hcos/svc-api`, `@hcos/svc-ingest`, `@hcos/contracts`, `@hcos/shared-types`; mọi gói `private`; **không** công bố (chống nhầm lẫn phụ thuộc) |
| 2 | phân phối Python | `hcos-svc-sim`, `hcos-svc-cortex`, `hcos-contracts`; tên nhập khẩu: `sim`, `controller`, `cortex`, `hcos_contracts` |
| 3 | hợp đồng lệnh | Mỗi workspace JavaScript khai các script **cùng tên**: `lint`, `typecheck`, `test`, `build`; gốc khai thêm `gen:contracts` (sinh lại mã), `gen:check` (sinh rồi so, đỏ nếu lệch), `env:example` (sinh `.env.example`), `compose:up`, `compose:down`. Python: mỗi service có nhóm tác vụ cùng tên tương đương qua `uv run`. Job CI chỉ gọi các tên này, không gọi lệnh công cụ trần (STD-89). Tên chính xác là **U** cho tới P0-DEV-03. |


### 7.4 [C] Cấu hình và biến môi trường HCOS_* của City OS (nguồn [03 §3])

*Biến của svc-api ở [03 §3.5]; svc-ingest ở [03 §3.6]; svc-sim và svc-cortex ở [03 §3.7]; bus dùng chung và lưu giữ ở [03 §3.8]; cấu hình công khai cho trình duyệt ở [03 §3.9]; biến bên thứ ba ở [03 §3.10]; khác biệt giữa bốn môi trường ở [03 §3.11]; .env.example ở [03 §3.13]; sổ đầy đủ các biến ở [03 §13].*

#### 7.4.1 Nguyên tắc cấu hình · [03 §3.1]

| # | Nguyên tắc | Kiểm chứng |
|---|---|---|
| 1 | Thứ tự ưu tiên từ cao xuống thấp: biến môi trường của tiến trình; tệp `.env` (chỉ `dev`, không commit); mặc định trong mã. Mặc định trong mã **chỉ** cho giá trị không nhạy cảm (cột `dev` của các bảng dưới); bí mật **không** có mặc định (STD-84, STD-85). | `style-gate` (`infra-lint`, `banned-apis`) |
| 2 | Mỗi service có đúng **một** mô-đun cấu hình: đọc biến, kiểm bằng lược đồ (Standard Schema ở Node; pydantic-settings ở Python), trả về đối tượng cấu hình **bất biến**. Mã khác **không** đọc biến môi trường. Ngoại lệ có tên: `prisma.config.ts` và các tập lệnh migration ([03 §5]). | `style-gate` (`banned-apis`) |
| 3 | Thiếu biến bắt buộc, sai kiểu, ngoài miền, hoặc hai nguồn mâu thuẫn ⇒ **không khởi động** (thoát mã khác 0), in **tên** biến sai kèm lý do và **không bao giờ** in giá trị (STD-73). | TST-SEC-06 |
| 4 | Bí mật chỉ vào tiến trình dưới dạng **đường dẫn tệp** (biến có hậu tố `_FILE`); ở `prod-like` tệp nằm dưới `/run/secrets/` (Docker secrets). Nếu cả `X` và `X_FILE` cùng được đặt ⇒ lỗi cấu hình (mơ hồ). Nội dung tệp bị cắt ký tự xuống dòng ở cuối, rỗng thì bị từ chối, và không bao giờ ghi log. | TST-SEC-06 |
| 5 | Biến mới phải là **hàng** của bảng ở [03 §3] này trước khi mã dùng (RUL-12, STD-84); `.env.example` được **sinh** từ các bảng này ([03 §3.13]). | `style-gate` (`infra-lint`) |
| 6 | Khác biệt giữa môi trường đi qua **giá trị cấu hình hoặc cờ tính năng** (STD-79), không qua nhánh "nếu là prod". `HCOS_ENV` chỉ dùng để gắn nhãn (trường log `env`, thuộc tính tài nguyên `deployment.environment`) và để chọn bộ giá trị mặc định trong mô-đun cấu hình. | rà soát R-REV; `style-gate` |
| 7 | Lược đồ cấu hình chứa **luật chéo an toàn**: `HCOS_API_COOKIE_SECURE=false` bị từ chối khi `HCOS_ENV` là `ci` hoặc `prod-like`; `HCOS_ING_ALLOW_PRIVATE_IP=true` chỉ hợp lệ khi `HCOS_ENV=test`; `HCOS_API_PUBLIC_ORIGINS` chứa `*` bị từ chối ở mọi môi trường; `HCOS_CODE_SHA=unknown` bị từ chối ở `prod-like`. Luật thứ tự (mọi môi trường): `HCOS_RETENTION_DISK_WARN_RATIO` < `HCOS_RETENTION_DISK_STOP_RATIO` < `HCOS_RETENTION_DISK_HARD_RATIO` ≤ 1; `HCOS_API_UPSTREAM_BACKOFF_BASE_MS` ≤ `HCOS_API_UPSTREAM_BACKOFF_CAP_MS`; `HCOS_AUTH_PASSWORD_MIN_LENGTH_COUNT` ≤ `HCOS_AUTH_PASSWORD_MAX_LENGTH_COUNT`; `HCOS_API_CORTEX_ROUTE_DEADLINE_MS` > `HCOS_API_CORTEX_TIMEOUT_MS`. | TST-SEC-02 (mở rộng); TST-SEC-07 |
| 8 | Cấu hình **công khai** cho trình duyệt là tập con riêng ([03 §3.9]), không chứa bí mật, cấp **lúc chạy** chứ không nhúng lúc build (cùng một image chạy được ở mọi môi trường). | TST-SEC-05 |

#### 7.4.2 Quy ước tên, kiểu và đơn vị · [03 §3.2]

| Hạng mục | Quy ước |
|---|---|
| Tiền tố | `HCOS_` cho biến của dự án; ngoại lệ có tên ở [03 §3.10] (chuẩn OpenTelemetry và biến bắt buộc của bên thứ ba) |
| Cấu trúc | `HCOS_<NHÓM>_<TÊN>`; `<NHÓM>` thuộc tập đóng `API`, `ING`, `SIM`, `CRT`, `BUS`, `REDIS`, `MYSQL`, `MONGO`, `USER_JWT`, `SVC_JWT`, `ARGON2`, `AUTH`, `RL`, `RETENTION`, `OTEL`, `PUBLIC`, `WEB`, `OPS`; năm biến chung không nhóm: `HCOS_ENV`, `HCOS_LOG_LEVEL`, `HCOS_CODE_SHA`, `HCOS_IMAGE_DIGEST`, `HCOS_SHUTDOWN_GRACE_S` |
| Kiểu | `bool` chỉ `true` hoặc `false` (chữ thường); `int` thập phân, không dấu phân cách, không âm trừ khi ghi khác; `float` dùng dấu chấm; `enum` giá trị viết thường như `prod-like`; `list` các phần tử cách nhau bằng dấu phẩy, không khoảng trắng, không phần tử rỗng; `url` tuyệt đối có lược đồ; `path` tuyệt đối trong container; `secret_path` là `path` tới tệp bí mật |
| Hậu tố đơn vị | danh sách **đóng**, đặt **cuối** tên: `_S` giây · `_MS` mili-giây · `_SIM_S` giây **mô phỏng** · `_BYTES` byte · `_KIB` kibibyte (chỉ Argon2) · `_MIB` mebibyte · `_DAYS` ngày · `_H` giờ · `_HZ` hertz · `_COUNT` số đếm · `_PER_MIN` mỗi phút · `_PER_H` mỗi giờ · `_RATIO` tỉ lệ trong [0, 1]. Giá trị là **số trần**, không kèm chữ đơn vị. Biến không có hậu tố thì không mang đơn vị. Phạm vi đặt **trước** hậu tố (ví dụ `HCOS_RL_USER_PER_MIN`) |
| Bí mật | hậu tố `_FILE` (một tệp) hoặc `_FILES` (danh sách tệp); không biến nào chứa giá trị bí mật trực tiếp |
| Ánh xạ | không dùng JSON trong biến; chỉ một biến dùng cặp `khóa=giá_trị` phân tách bằng dấu phẩy: `HCOS_SVC_JWT_TRUSTED_KEY_FILES` |
| Giá trị cho `test` và `ci` | bằng cột `dev` trừ các khác biệt ở [03 §3.11] |

#### 7.4.3 Nhóm chung (mọi service) · [03 §3.3]

| Biến | Kiểu | `dev` | `prod-like` | Bí mật | Ý nghĩa và ràng buộc |
|---|---|---|---|---|---|
| `HCOS_ENV` | enum `dev`, `test`, `ci`, `prod-like` | `dev` | `prod-like` | không | nhãn môi trường (STD-84); **bắt buộc**, Compose bơm vào |
| `HCOS_LOG_LEVEL` | enum `error`, `warn`, `info`, `debug` | `debug` | `info` | không | mức log tối thiểu ([03 §11]) |
| `HCOS_CODE_SHA` | chuỗi hex 40 ký tự | gán lúc build | gán lúc build | không | băm commit; ghi vào manifest run, nhãn OCI và log khởi động (STD-81, STD-90) |
| `HCOS_IMAGE_DIGEST` | chuỗi `sha256:…` | trống | do công cụ phát hành bơm | không | digest của chính image; trống ⇒ manifest run ghi `null` kèm cờ `unpinned_image` |
| `HCOS_SHUTDOWN_GRACE_S` | int | 30 | 30 | không | thời hạn đóng êm (STD-45); `svc-sim` dùng 60; Compose đặt `stop_grace_period` = giá trị này + 10 s ([03 §4]) |
| `HCOS_OTEL_ENABLED` | bool | `false` | `true` | không | `false` khi profile `observability` tắt: bộ xuất bị vô hiệu, **không** lỗi |
| `HCOS_OTEL_TRACE_SAMPLE_RATIO` | float [0, 1] | 1.0 | 1.0 (**U**) | không | tỉ lệ lấy mẫu theo gốc (parent-based) **ở SDK**; đặt 1.0 để collector thấy mọi vết rồi mới giữ vết lỗi, vết chậm và một phần ngẫu nhiên của phần còn lại (lấy mẫu đuôi, [03 §11.4.3]); chỉ hạ xuống dưới 1.0 khi đo được chi phí SDK đáng kể ([03 §11.7]) |

#### 7.4.4 Kết nối dữ liệu: Redis, MySQL, MongoDB · [03 §3.4]

Các biến cùng tên ở nhiều service; giá trị riêng của từng service nằm ở bảng "Theo service" ngay sau mỗi nhóm. Chuỗi kết nối **không bao giờ** chứa mật khẩu: mô-đun cấu hình ghép từ các thành phần.

**Redis** (mọi service trừ `web`, `ops-console`):

| Biến | Kiểu | `dev` | `prod-like` | Bí mật | Ý nghĩa và ràng buộc |
|---|---|---|---|---|---|
| `HCOS_REDIS_URL` | url | `redis://redis:6379` | `redis://redis:6379` | không | địa chỉ **không** chứa thông tin đăng nhập |
| `HCOS_REDIS_USERNAME` | chuỗi | theo service | theo service | không | tài khoản ACL ([03 §7], [03 §8]) |
| `HCOS_REDIS_PASSWORD_FILE` | secret_path | `/run/secrets/redis_<svc>_password` | cùng | **có** | `<svc>` ∈ `api`, `sim`, `ingest`, `cortex` |
| `HCOS_REDIS_TLS_MODE` | enum `off`, `required` | `off` | `off` (**U**) | không | mạng `net_back` và `net_data` là `internal`; bật `required` là hạng mục cứng hóa ([03 §8]) |
| `HCOS_REDIS_CONNECT_TIMEOUT_MS` | int | 2000 | 2000 | không | **U**; đo ở BM-BUS-01 |
| `HCOS_REDIS_COMMAND_TIMEOUT_MS` | int | 2000 | 2000 | không | **U**; áp cho lệnh thường; `XREADGROUP BLOCK` dùng `HCOS_BUS_CONSUMER_BLOCK_MS` cộng biên 1000 ms |

| Theo service | `svc-api` | `svc-ingest` | `svc-sim` | `svc-cortex` |
|---|---|---|---|---|
| `HCOS_REDIS_USERNAME` | `api` | `ingest` | `sim` | `cortex` |

**MySQL** (chỉ `svc-api`, `svc-ingest` và hai job migration):

| Biến | Kiểu | `dev` | `prod-like` | Bí mật | Ý nghĩa và ràng buộc |
|---|---|---|---|---|---|
| `HCOS_MYSQL_HOST` | chuỗi | `mysql` | `mysql` | không | tên service Compose |
| `HCOS_MYSQL_PORT` | int | 3306 | 3306 | không | |
| `HCOS_MYSQL_DATABASE` | chuỗi | theo service | theo service | không | một lược đồ cho mỗi service (STD-61) |
| `HCOS_MYSQL_USER` | chuỗi | theo service | theo service | không | tài khoản **chỉ DML** của service |
| `HCOS_MYSQL_PASSWORD_FILE` | secret_path | `/run/secrets/mysql_<tên>_password` | cùng | **có** | |
| `HCOS_MYSQL_MIGRATE_USER` | chuỗi | theo service | theo service | không | tài khoản **DDL**; **chỉ** job migration dùng, service chạy thường không đọc biến này |
| `HCOS_MYSQL_MIGRATE_PASSWORD_FILE` | secret_path | `/run/secrets/mysql_<tên>_migrate_password` | cùng | **có** | như trên |
| `HCOS_MYSQL_POOL_MAX_COUNT` | int | 10 | 20 | không | **U**; đo ở BM-API-01 |
| `HCOS_MYSQL_POOL_MIN_COUNT` | int | 2 | 2 | không | **U** |
| `HCOS_MYSQL_CONNECT_TIMEOUT_MS` | int | 5000 | 5000 | không | **U** |
| `HCOS_MYSQL_QUERY_TIMEOUT_MS` | int | 10000 | 10000 | không | **U**; quá hạn ⇒ E-API-008 ([03 §9]) |
| `HCOS_MYSQL_TLS_MODE` | enum `off`, `required` | `off` | `off` (**U**) | không | như Redis |

| Theo service | `svc-api` | `svc-ingest` |
|---|---|---|
| `HCOS_MYSQL_DATABASE` | `hcos_core` | `hcos_ingest` |
| `HCOS_MYSQL_USER` | `core` | `ingest` |
| `HCOS_MYSQL_MIGRATE_USER` | `core_migrate` | `ingest_migrate` |
| tên trong đường dẫn bí mật | `core` | `ingest` |

**MongoDB** (`svc-api`, `svc-ingest`, `svc-sim`, `svc-cortex`):

| Biến | Kiểu | `dev` | `prod-like` | Bí mật | Ý nghĩa và ràng buộc |
|---|---|---|---|---|---|
| `HCOS_MONGO_HOSTS` | list `host:cổng` | `mongo:27017` | `mongo:27017` | không | |
| `HCOS_MONGO_REPLICA_SET` | chuỗi | `rs0` | `rs0` | không | |
| `HCOS_MONGO_DATABASE` | chuỗi | `hcos_ts` | `hcos_ts` | không | |
| `HCOS_MONGO_AUTH_SOURCE` | chuỗi | `admin` | `admin` | không | tài khoản tạo ở cơ sở `admin`, quyền giới hạn ở `hcos_ts` ([03 §6]) |
| `HCOS_MONGO_USER` | chuỗi | theo service | theo service | không | `api`, `sim`, `ingest`, `cortex` |
| `HCOS_MONGO_PASSWORD_FILE` | secret_path | `/run/secrets/mongo_<svc>_password` | cùng | **có** | |
| `HCOS_MONGO_SERVER_SELECTION_TIMEOUT_MS` | int | 5000 | 5000 | không | **U** |
| `HCOS_MONGO_SOCKET_TIMEOUT_MS` | int | 30000 | 30000 | không | **U** |
| `HCOS_MONGO_QUERY_MAX_TIME_MS` | int | 10000 | 10000 | không | **U**; `maxTimeMS` gửi kèm truy vấn đọc của `svc-api` để máy chủ tự hủy truy vấn trước khi socket hết hạn ⇒ E-API-008 ([03 §9.3.1]) |
| `HCOS_MONGO_POOL_MAX_COUNT` | int | 20 | 50 | không | **U**; đo ở BM-DB-01 |
| `HCOS_MONGO_WRITE_CONCERN` | enum `majority`, `1` | `majority` | `majority` | không | nhật ký kiểm toán và nạp kết quả dùng `majority` ([03 §6]) |
| `HCOS_MONGO_READ_CONCERN` | enum `majority`, `local` | `majority` | `majority` | không | |
| `HCOS_MONGO_BULK_BATCH_COUNT` | int | 5000 | 5000 | không | **U**; cỡ lô khi nạp chuỗi thời gian ([03 §6]) |

#### 7.4.5 Danh mục bí mật, nguồn và xoay vòng · [03 §3.12]

Tệp bí mật phía máy chủ có quyền chỉ chủ sở hữu (hoặc nhóm) đọc và đọc được bởi UID của container ([03 §4]); chi tiết quyền chốt ở P1-DEV-01 (**U**). Mọi bí mật do `tools/security` sinh bằng nguồn ngẫu nhiên mật mã của hệ điều hành; tự chọn mật khẩu bằng tay **cấm** (RUL-32).

| Tên secret | Dùng bởi | Loại | Xoay vòng (**U**) |
|---|---|---|---|
| `mysql_root_password` | `mysql` | mật khẩu | khi có sự cố; không dùng bởi ứng dụng |
| `mysql_core_password`, `mysql_ingest_password` | `svc-api`, `svc-ingest` | mật khẩu | ≤ 90 ngày hoặc khi có sự cố |
| `mysql_core_migrate_password`, `mysql_ingest_migrate_password` | job migration | mật khẩu | như trên |
| `mongo_root_username`, `mongo_root_password` | `mongo`, `mongo-init` | tên và mật khẩu | khi có sự cố |
| `mongo_api_password`, `mongo_sim_password`, `mongo_ingest_password`, `mongo_cortex_password` | service tương ứng | mật khẩu | ≤ 90 ngày |
| `mongo_keyfile` | `mongo` | tệp khóa xác thực nội bộ của tập bản sao (756 byte base64 ngẫu nhiên, quyền 0400) | khi có sự cố; đổi khóa cần khởi động lại `mongo` |
| `mysql_backup_password`, `mongo_backup_password` | `backup` | mật khẩu | ≤ 90 ngày hoặc khi có sự cố |
| `mysql_restore_password`, `mongo_restore_password` | `restore` | mật khẩu | ≤ 90 ngày; đổi ngay sau mỗi lần khôi phục thật |
| `redis_acl` | `redis` | tệp ACL (chứa băm SHA-256 của mật khẩu, không chứa mật khẩu rõ) | cùng lúc với mật khẩu Redis |
| `redis_api_password`, `redis_sim_password`, `redis_ingest_password`, `redis_cortex_password` | service tương ứng | mật khẩu | ≤ 90 ngày |
| `user_jwt_signing_key` | `svc-api` | khóa riêng ES256 | ≤ 90 ngày; khóa cũ chuyển sang `HCOS_USER_JWT_RETIRED_KEY_FILES` trong ít nhất 2 lần `HCOS_USER_JWT_ACCESS_TTL_S` rồi gỡ |
| `svc_jwt_key_api`, `svc_jwt_key_sim` | `svc-api`, `svc-sim` | khóa riêng ES256 | ≤ 180 ngày; xoay hai pha (thêm khóa công khai mới vào bên nhận trước, đổi khóa ký sau) |
| `svc_jwt_pub_api`, `svc_jwt_pub_sim` | bên nhận | khóa công khai | cùng khóa riêng tương ứng |
| `api_bootstrap_admin_password` | `svc-api` | mật khẩu dùng một lần | đổi ngay sau lần đăng nhập đầu |
| `crt_llm_api_key` | `svc-cortex` | khóa nhà cung cấp | theo nhà cung cấp (nếu có) |
| `redis_probe_password` | `redis` | mật khẩu của tài khoản `probe` (chỉ lệnh `PING`, [03 §7]) dùng cho healthcheck | ≤ 90 ngày; cùng lúc với `redis_acl` |
| `grafana_admin_password` | `grafana` | mật khẩu | ≤ 90 ngày |
| `edge_tls_cert`, `edge_tls_key` | `edge` | chứng chỉ và khóa riêng TLS | theo chu kỳ chứng chỉ (người vận hành cấp) |
| `ing_token_<source_id>` | `svc-ingest` | token nguồn dữ liệu | theo nguồn |

Phát hiện bí mật bị lộ ⇒ thu hồi và xoay vòng **trước**, rồi mới gỡ khỏi lịch sử; xử lý như vi phạm S1 (STD-85; [AGENTS_RULES §8.3]).


### 7.5 [C] Docker Compose của City OS: hồ sơ, mạng, cổng, volume, thứ tự khởi động, cứng hóa, tài nguyên (nguồn [03 §4])

*Biến nội suy ở [03 §4.2]; cổng công bố ở [03 §4.5]; volume, configs, tmpfs ở [03 §4.6]; biến và bí mật theo service ở [03 §4.7]; cứng hóa container ở [03 §4.9]; tài nguyên khởi điểm ở [03 §4.10]; hồ sơ edge, observability, legacy ở [03 §4.11]; Dockerfile ở [03 §4.12]; khác biệt giữa bốn môi trường ở [03 §4.13]; kiểm chứng ở [03 §4.14].*

#### 7.5.1 Nguyên tắc, tệp và lệnh · [03 §4.1]

| # | Quy tắc | Kiểm chứng |
|---|---|---|
| 1 | Compose là **định nghĩa duy nhất** của topology chạy ([01 §4.3]; STD-83). Tên dự án `hcos` (khóa `name` cấp cao nhất); **không** khai khóa `version:`; **không** `container_name`, `links`, `network_mode: host`, `pid: host`, `ipc: host`, `privileged`. | `style-gate` (`infra-lint`) |
| 2 | Tệp trong `infra/compose/`: `compose.yaml` (lõi, trung lập với môi trường), `compose.observability.yaml`, `compose.legacy.yaml`, `compose.edge.yaml` (tùy chọn, [03 §4.11]), `compose.backup.yaml` (hồ sơ `backup` và `restore`, [03 §10.2.2]) và `envs/<môi trường>.yaml` cho `dev`, `test`, `ci`, `prod-like`. Tệp `envs/*.yaml` **chỉ** được đổi các khóa ghi ở [03 §4.13] (danh sách trắng). | `infra-lint` |
| 3 | Thứ tự ghép: `compose.yaml`, rồi `envs/<môi trường>.yaml`, rồi các tệp hồ sơ được bật; hồ sơ bật bằng cờ `--profile` của lệnh `compose:up` ([03 §4.1] bảng lệnh). | TST-INT-10 |
| 4 | **Không** gắn thư mục máy chủ (STD-82): cấu hình đi qua `configs` (tệp chỉ-đọc), bí mật qua `secrets`, nạp nóng của `dev` qua Compose Watch ([03 §4.13]). Không volume ẩn danh: mọi đường dẫn mà image khai `VOLUME` phải được ánh xạ tới volume có tên hoặc tmpfs ([03 §4.6]). | `infra-lint` |
| 5 | Image bên thứ ba (`mysql`, `mongo`, `redis`, hạ tầng quan sát, `edge`) ghi **thẻ và digest** `@sha256:…` ngay trong `compose.yaml` (STD-86; [03 §1.1] mục 5). Image ứng dụng: `dev`, `test`, `ci` dùng `build`; `prod-like` dùng `image` lấy từ biến nội suy [03 §4.2] (digest do công cụ phát hành ghi). | `pin-check`; `infra-lint` |
| 6 | Mọi service khai **đủ** các cột của [03 §4.3] đến [03 §4.10]: người dùng, mạng, cổng, volume, `healthcheck`, `depends_on`, `stop_grace_period`, `restart`, `mem_limit`, `cpus`, `logging`, cứng hóa. Thiếu một hạng mục ⇒ đỏ (đóng-khi-lỗi). | `infra-lint` |
| 7 | Một tiến trình chính mỗi container (STD-81) và `init: true` (bộ thu dọn tiến trình con và chuyển tiếp tín hiệu; cần cho `svc-sim` sinh worker). | `infra-lint` |
| 8 | Tính năng Compose bắt buộc: `depends_on` với điều kiện `service_healthy` và `service_completed_successfully`; `healthcheck.start_interval`; `configs` và `secrets` dạng tệp (không Swarm); `develop.watch`; `up --wait`; khóa `mem_limit`, `cpus`, `pids_limit`. Phiên bản Docker và Compose là **U** ([03 §1.2] hàng 6 và 7): thiếu một tính năng ⇒ STOP-02, ghi EV và xin R-HUM quyết định, **không** tự thay bằng cách khác. | P0-DEV-01 |

**Lệnh chuẩn** (tên cố định theo [03 §2.5]; hành vi dưới đây là hợp đồng, cách viết lệnh thuộc P1-DEV-01):

| Lệnh | Hành vi | Ghi chú |
|---|---|---|
| `compose:up <môi trường> [hồ sơ…]` | (1) kiểm cấu hình đã ghép bằng `infra-lint` và `config`; (2) `build` hoặc kéo image theo bảng [03 §4.13]; (3) `up --wait` với hạn chờ 180 s (ngưỡng G0, **U**, đo ở P0-DEV-02); (4) in trạng thái từng service; hết hạn ⇒ in service chưa *healthy* và thoát mã khác 0 | một lệnh từ trạng thái sạch (REQ-N-11; TST-INT-10) |
| `compose:down <môi trường> [--volumes]` | dừng và gỡ container và mạng; `--volumes` xóa volume có tên | `--volumes` bị từ chối ở `prod-like` trừ khi R-HUM xác nhận rõ ràng (hành động hủy dữ liệu, [AGENTS_RULES §3]) |

#### 7.5.2 Hồ sơ và danh mục service · [03 §4.3]

| Hồ sơ | Tệp | Thành phần | Bật khi | Ràng buộc |
|---|---|---|---|---|
| mặc định (lõi) | `compose.yaml` | `web`, `ops-console`, `svc-api`, `svc-ingest`, `svc-sim`, `mysql`, `mongo`, `redis` và ba job `migrate-core`, `migrate-ingest`, `mongo-init`; `svc-cortex` **được thêm vào nhóm này bởi P7-AI-01**, trước đó không có trong tệp | luôn | service lõi **không** `depends_on` service thuộc hồ sơ khác |
| `observability` | `compose.observability.yaml` | `otel-collector`, `prometheus`, `grafana` | `prod-like`; `dev` khi cần; benchmark ở `ci` | tắt hồ sơ ⇒ `HCOS_OTEL_ENABLED=false` ([03 §3.3]), app chạy bình thường |
| `legacy` | `compose.legacy.yaml` | phần Tier-0 (tài nguyên tĩnh `/legacy/**` và backend Python/SQLite, ADR-039); tên, cổng, lệnh chạy là **U**, do P1-DEV-02 kiểm kê chốt (ASM-23) | `dev`; TST-INT-10 với hồ sơ này | chỉ nối `net_front`; **không** bí mật, **không** truy cập CSDL hay bus; dữ liệu trong một volume riêng (tên **U**); **không** có ở `prod-like` |
| `edge` | `compose.edge.yaml` | `edge` (reverse proxy TLS, [03 §4.11]) | `prod-like` khi cần TLS ngay trong Compose | khi bật, ba service công khai **không** công bố cổng trực tiếp ([03 §4.5]) |
| `backup` | `compose.backup.yaml` | `backup` | `prod-like`; ở `dev` và `ci` chỉ khi diễn tập ([03 §10.2.6]) | chỉ nối `net_data`; service lõi **không** `depends_on` `backup`; mô tả đầy đủ ở [03 §10.2.2] |
| `restore` | `compose.backup.yaml` | `restore` (job một lần) | **chỉ** bằng lệnh tường minh `compose run --rm restore <lệnh>` của người vận hành; không nằm trong danh sách hồ sơ mặc định của môi trường nào | ngoại lệ duy nhất được ghi vào `vol_ds`, `vol_scn`, `vol_art` ([03 §4.6], [03 §4.14] kiểm 8); chỉ chạy khi mọi service ứng dụng đã dừng ([03 §10.2.5]) |

| Service | Loại | Nguồn image | Tiến trình chính | UID:GID | Cổng chính | Cổng quản trị | Từ pha |
|---|---|---|---|---|---|---|---|
| `web` | dịch vụ | `build` từ `apps/web` | máy chủ Next.js (SVC-WEB) | 10001:10001 | 3000 | 3010 | P1 |
| `ops-console` | dịch vụ | `build` từ `apps/ops-console` | máy chủ Next.js (SVC-OPS) | 10001:10001 | 3001 | 3011 | P1 |
| `svc-api` | dịch vụ | `build` từ `services/svc-api` | NestJS (SVC-API) | 10001:10001 | 4000 | 4010 | P1 |
| `svc-ingest` | dịch vụ | `build` từ `services/svc-ingest` | Express (SVC-ING) | 10001:10001 | 4100 | 4110 | P1 |
| `svc-sim` | dịch vụ | `build` từ `services/svc-sim` | controller FastAPI, sinh worker (SVC-SIM) | 10001:10001 | 5000 | 5010 | P1 |
| `svc-cortex` | dịch vụ | `build` từ `services/svc-cortex` | dịch vụ Python (SVC-CRT) | 10001:10001 | 5100 | 5110 | P7 |
| `mysql` | dịch vụ | image `mysql` 8.4.x | `mysqld` | người dùng của image (số UID ghi EV ở P1-DEV-01) | 3306 | – | P1 |
| `mongo` | dịch vụ | image `mongo` 8.0.x | `mongod` với tập bản sao `rs0` | người dùng của image (ghi EV) | 27017 | – | P1 |
| `redis` | dịch vụ | image `redis` 8.10.x | `redis-server` | người dùng của image (ghi EV) | 6379 | – | P1 |
| `mongo-init` | job một lần | image `mongo` (có `mongosh`, **T**) | tập lệnh khởi tạo tập bản sao, người dùng, collection, chỉ mục ([03 §6]) | người dùng của image | – | – | P1 |
| `migrate-core` | job một lần | tầng `migrate` của Dockerfile `svc-api` | áp migration Prisma lên `hcos_core` ([03 §5]) | 10001:10001 | – | – | P1 |
| `migrate-ingest` | job một lần | tầng `migrate` của Dockerfile `svc-ingest` | áp migration Sequelize lên `hcos_ingest` ([03 §5]) | 10001:10001 | – | – | P1 |
| `otel-collector` | dịch vụ, hồ sơ `observability` | image **U** (P1-OBS-01; bản có bộ xử lý `tail_sampling` và bộ xuất tệp, [03 §11.4.3]) | thu OTLP, lấy mẫu đuôi, ghi tệp | theo image | 4317, 4318 | – | P1 |
| `prometheus` | dịch vụ, hồ sơ `observability` | image **U** | thu metric | theo image | 9090 | – | P1 |
| `grafana` | dịch vụ, hồ sơ `observability` | image **U** | bảng điều khiển | theo image | 3003 | – | P1 |
| `edge` | dịch vụ, hồ sơ `edge` | image **U** | reverse proxy TLS | theo image | 443, 80 (trong container có thể là cổng khác) | – | P1 |
| `backup` | dịch vụ, hồ sơ `backup` | `build` từ `infra/backup` | tiến trình lập lịch sao lưu ([03 §10.2.3]) | 10001:10001 | – | 6010 (**U**; ghi chú d) | P9 |
| `restore` | job một lần, hồ sơ `restore` | `build` từ `infra/backup` (cùng image với `backup`) | lệnh `restore` ([03 §10.2.5]) | 10001:10001 | – | – | P9 |

Ghi chú: (a) **cổng quản trị** là listener thứ hai của mỗi service ứng dụng, chỉ phục vụ `/readyz` (API-SYS-02) và `/metrics` (API-SYS-04) vốn là điểm cuối **nội bộ** theo [01 §8.2]; `/healthz` (API-SYS-01) và `/version` (API-SYS-03) công khai vẫn ở cổng chính. Cổng quản trị **không bao giờ** được công bố ra máy chủ ở `test`, `ci`, `prod-like`. Với `web` và `ops-console`, listener này khởi động từ móc `instrumentation` của Next.js (cách làm là **U**, kiểm ở P1-UI-01). Biến cấu hình: `HCOS_API_MGMT_PORT`, `HCOS_ING_MGMT_PORT`, `HCOS_SIM_MGMT_PORT`, `HCOS_CRT_MGMT_PORT`, `HCOS_WEB_MGMT_PORT`, `HCOS_OPS_MGMT_PORT` ([03 §3]). (b) UID 10001 là giá trị cố định đề xuất cho STD-81 (**U**, chốt ở [14]); mọi service ứng dụng dùng chung UID nên **chiều ghi** của volume do chế độ gắn `ro` hay `rw` quyết định ([03 §4.6]), không do quyền UNIX. (c) `svc-sim` dùng tiến trình worker `spawn` (ADR-042): worker là tiến trình con trong **cùng** container. (d) `backup` không có `/metrics`; cổng 6010 là khóa `status.port` của `backup.yaml` ([03 §10.2.2], không phải biến môi trường) và phục vụ **một** điểm cuối `GET /v1/status` chỉ-đọc, chỉ ở `net_data`, do `svc-api` hỏi rồi xuất thành metric ([03 §11.5.4]); không công bố ra máy chủ ở mọi môi trường.

#### 7.5.3 Mạng · [03 §4.4]

```text
  người dùng / Internet
        │  prod-like: cổng công bố của web, ops-console, svc-api (hoặc chỉ `edge`)
 ┌──────┴─────────────────────────────── net_front ───────────────────────────────┐
 │ web:3000   ops-console:3001   svc-api:4000   [edge]   [otel-collector, prometheus, grafana] │
 └────────────────────────────────────┬────────────────────────────────────────────┘
                                      │ svc-api nối cả ba mạng
 ┌────────────────────────────────────┴──────────── net_back ─────────────────────┐
 │ svc-api   svc-ingest:4100   svc-sim:5000   svc-cortex:5100   redis:6379   [otel-collector, prometheus] │
 └────────────────────────────────────┬────────────────────────────────────────────┘
 ┌────────────────────────────────────┴──────────── net_data ─────────────────────┐
 │ mysql:3306   mongo:27017   redis:6379   svc-api  svc-ingest  svc-sim  svc-cortex   jobs khởi tạo   [backup]  [restore] │
 └─────────────────────────────────────────────────────────────────────────────────┘
  net_egress: svc-ingest → Internet (allowlist, X14); svc-cortex chỉ ở dev
```

| Mạng | Thành viên | `internal` ở `dev` | `internal` ở `test`, `ci` | `internal` ở `prod-like` | Vai trò |
|---|---|---|---|---|---|
| `net_front` | `web`, `ops-console`, `svc-api`, `edge`, `legacy`, `otel-collector`, `prometheus`, `grafana` | không | **có** (bộ chạy test là container nối cùng mạng) | không (cần công bố cổng) | lưu lượng người dùng và quan sát |
| `net_back` | `svc-api`, `svc-ingest`, `svc-sim`, `svc-cortex`, `redis`, `otel-collector`, `prometheus` | không (để công bố cổng CSDL ở `dev`, **T**: cổng công bố không hoạt động trên mạng `internal`) | **có** | **có** | HTTP nội bộ giữa service (X3, X13, X15, X16) và bus (X4 đến X7) |
| `net_data` | `svc-api`, `svc-ingest`, `svc-sim`, `svc-cortex`, `mysql`, `mongo`, `redis`, ba job, `backup`, `restore` | không | **có** | **có** | truy cập CSDL (X8 đến X12); CSDL **không** nằm ở `net_front` |
| `net_egress` | `svc-ingest`; `svc-cortex` **chỉ** ở `dev` | không | **không tồn tại** | không; chỉ `svc-ingest` | đường ra Internet duy nhất (X14); LLM ngoài ở `prod-like` cần PR sửa tệp ghi đè và ADR (ADR-021) |

| Service | `net_front` | `net_back` | `net_data` | `net_egress` |
|---|---|---|---|---|
| `web`, `ops-console` | ✓ | | | |
| `svc-api` | ✓ | ✓ | ✓ | |
| `svc-ingest` | | ✓ | ✓ | ✓ |
| `svc-sim` | | ✓ | ✓ | |
| `svc-cortex` | | ✓ | ✓ | `dev` |
| `redis` | | ✓ | ✓ | |
| `mysql`, `mongo`, `mongo-init`, `migrate-core`, `migrate-ingest`, `backup`, `restore` | | | ✓ | |
| `otel-collector`, `prometheus` | ✓ | ✓ | | |
| `grafana`, `edge`, `legacy` | ✓ | | | |

Quy tắc: tên service là tên DNS; **không** đặt bí danh; số hiệu cổng cố định theo [03 §4.3]; `web` và `ops-console` **không** nối `net_back` (React phía trình duyệt gọi `svc-api`, không có Server Actions hay `rewrites`, ADR-012).

#### 7.5.4 Sức khỏe, thứ tự khởi động và đóng êm · [03 §4.8]

**Thăm dò sức khỏe** (một `healthcheck` mỗi container; STD-77; chạy bằng `readyz` để `depends_on` thật sự đợi phụ thuộc):

| Service | Thăm dò | Ngữ nghĩa *healthy* |
|---|---|---|
| `svc-api` | GET `/readyz` trên cổng quản trị | MySQL `hcos_core` (đã áp migration ở phiên bản mong đợi), MongoDB và Redis đều trả lời; khóa ký JWT nạp được. **Không** đợi `svc-sim`, `svc-ingest`, `svc-cortex` (mất chúng ⇒ tính năng tương ứng trả E-API-008, không làm API đỏ; [01 §11.3]) |
| `svc-ingest` | như trên | MySQL `hcos_ingest` đã migrate, MongoDB, Redis, `vol_ds` ghi được |
| `svc-sim` | như trên | Redis, MongoDB, `vol_ds` và `vol_scn` đọc được, `vol_art` ghi được, controller sẵn sàng nhận job. `svc-cortex` **không** bắt buộc (mất ⇒ chính sách tất định dự phòng) |
| `svc-cortex` | như trên | thư mục mô hình đọc được và băm khớp manifest, Redis, MongoDB |
| `web`, `ops-console` | như trên | tiến trình đã nhận kết nối; **không** phụ thuộc `svc-api` (giao diện vẫn phục vụ và tự hiển thị lỗi) |
| `mysql` | lệnh `mysqladmin ping` qua TCP loopback (không qua socket, để không báo *healthy* trong pha khởi tạo tạm của image, **T**, kiểm ở P1-DEV-01) | máy chủ nhận kết nối TCP |
| `mongo` | lệnh `ping` của `mongosh` | `mongod` trả lời; **chưa** đòi có primary (việc đó thuộc `mongo-init`) |
| `redis` | `redis-cli ping` bằng tài khoản `probe` chỉ có lệnh `PING` ([03 §7]); mật khẩu lấy từ `/run/secrets/redis_probe_password` qua biến môi trường `REDISCLI_AUTH` của chính tiến trình kiểm tra (**T**), **không** đặt trên dòng lệnh | trả `PONG` |
| `backup` | kiểm tuổi tệp nhịp `/tmp/backup.hb` ([03 §10.2.2] hàng 12) | tiến trình lập lịch còn chạy; **không** phản ánh kết quả của bộ sao lưu; `restore` là job như ba job còn lại nên không có thăm dò |
| `otel-collector`, `prometheus`, `grafana`, `edge` | thăm dò của image hoặc điểm cuối sức khỏe của chính nó (**U**, P1-OBS-01) | tiến trình nhận kết nối |

| Tham số `healthcheck` | Giá trị (**U**, đo ở P0-DEV-02 và P1-DEV-01) |
|---|---|
| `interval` | 10 s |
| `timeout` | 3 s |
| `retries` | 5 |
| `start_interval` | 2 s (thăm dò dày trong pha khởi động để không cộng dồn 10 s mỗi tầng; cần Docker Engine đủ mới, **T**) |
| `start_period` | `mysql` 30 s · `mongo` 20 s · `redis` 5 s · `svc-api`, `svc-ingest`, `web`, `ops-console`, `grafana` 20 s · `svc-sim`, `svc-cortex` 30 s · còn lại 10 s |

**Đồ thị `depends_on`** (chỉ hai điều kiện được phép: `service_healthy` và `service_completed_successfully`; **cấm** `service_started`):

| Service | Phụ thuộc |
|---|---|
| `mysql`, `mongo`, `redis` | không |
| `mongo-init` | `mongo`: healthy |
| `migrate-core`, `migrate-ingest` | `mysql`: healthy |
| `svc-api` | `mysql`, `redis`: healthy · `mongo-init`, `migrate-core`: completed |
| `svc-ingest` | `redis`: healthy · `mongo-init`, `migrate-ingest`: completed |
| `svc-sim`, `svc-cortex` | `redis`: healthy · `mongo-init`: completed |
| `web`, `ops-console` | `svc-api`: healthy |
| `grafana` | `prometheus`: healthy |
| `edge` | `web`, `ops-console`, `svc-api`: healthy |
| `backup`, `restore` | `mysql`, `mongo`: healthy |

**Ngân sách khởi động từ trạng thái sạch** (**U**; thay bằng số đo ở P0-DEV-02 và P1-DEV-01; chưa tính thời gian kéo hay dựng image):

| Giai đoạn | Thành phần | Điều kiện kết thúc | Ngân sách | Tích lũy trên đường găng |
|---|---|---|---|---|
| 1 | `mysql`, `mongo`, `redis` | cả ba healthy | 60 s | 60 s |
| 2 | `mongo-init`, `migrate-core`, `migrate-ingest` (song song) | cả ba hoàn tất | 30 s | 90 s |
| 3 | `svc-api` (đường găng); song song `svc-ingest`, `svc-sim` (và `svc-cortex` từ P7) | healthy | 20 s (`svc-api`); 30 s (các service còn lại, vẫn nằm trong tổng) | 110 s |
| 4 | `web`, `ops-console` | healthy | 20 s | 130 s |
| – | biên an toàn | – | 50 s | **180 s** (ngưỡng G0) |

Kiểm số học (**C**): 60 + 30 + 20 + 20 = 130 s; 130 + 50 = 180 s; nhánh `svc-ingest` và `svc-sim` đến 90 + 30 = 120 s ≤ 130 s nên không kéo dài đường găng.

**Đóng êm và khởi động lại:**

| Service | `stop_grace_period` | Hành vi khi nhận SIGTERM |
|---|---|---|
| `web`, `ops-console`, `svc-api`, `svc-ingest`, `svc-cortex` | `HCOS_SHUTDOWN_GRACE_S` + 10 s = 40 s | ngừng nhận việc mới, xả việc đang làm, đóng kết nối, thoát (STD-45); `svc-api` đóng WebSocket mã 1001 |
| `svc-sim` | 60 + 10 = 70 s | controller ngừng nhận job; yêu cầu mỗi worker lưu checkpoint tại biên bước hiện tại; run chưa xong được xếp lại từ checkpoint gần nhất sau khi service lên lại (xếp lại ≤ 2 lần, [01 §4.4]) |
| `mysql`, `mongo` | 60 s (**U**) | tắt có xả ghi |
| `redis` | 30 s (**U**) | xả AOF rồi thoát |
| ba job | 10 s | – |
| `backup` | 60 s | hoàn tất bước hiện tại, để lại `*.partial` ([03 §10.2.3]) |
| `restore` | 30 s | dừng ở ranh giới bước, ghi trạng thái, không tự hoàn tác ([03 §10.2.5]) |
| `otel-collector`, `prometheus`, `grafana`, `edge` | 30 s | – |

Compose dừng theo thứ tự ngược của `depends_on` (giao diện trước, CSDL sau cùng). Chính sách `restart`: `no` ở `dev`, `test`, `ci` và với mọi job; `unless-stopped` ở `prod-like`. Vòng khởi động lại quá 3 lần trong 5 phút phải kích hoạt cảnh báo ([03 §11]).


### 7.6 [C] Quan sát: log, vết, metric, cảnh báo

Tầng B chỉ cần nhật ký JSON có `requestId` và `/healthz`, `/readyz`. Từ đây trở xuống là tầng C.

#### 7.6.1 [C] Nguyên tắc và đường đi của tín hiệu (nguồn [03 §11.1])

**Nguyên tắc** · [03 §11.1.1]

| # | Nguyên tắc | Nội dung | Nguồn |
|---|---|---|---|
| 1 | Ba tín hiệu, ba đường | metric **kéo** (Prometheus gọi cổng quản trị của từng service); vết và log **đẩy** qua OTLP tới `otel-collector`; log còn ra `stdout` (JSON một dòng); log cảnh báo và lỗi còn vào Mongo `app_logs` | [01 X18] (đổi lời ở [03 §13.4]); STD-73 |
| 2 | Quan sát không làm hỏng nghiệp vụ | mọi bộ xuất chạy nền với hàng đợi có trần; đầy thì bỏ và đếm; lỗi của collector, Prometheus, Grafana hay đường ghi `app_logs` chỉ sinh cảnh báo, **không** sinh lỗi cho người dùng và **không** làm `readyz` đỏ | [01 §11.3] |
| 3 | Tắt được | `HCOS_OTEL_ENABLED` = `false` ⇒ nhà cung cấp vết và log là **no-op**, không mở kết nối nào; `/metrics` vẫn phục vụ vì không phụ thuộc hồ sơ `observability` | [03 §3.3] |
| 4 | Không dữ liệu nhạy cảm | **một** danh sách khóa (bảng che ở [03 §8.11]) áp ở ba nơi: bộ ghi log, bộ gắn thuộc tính span, bộ xử lý của collector; gặp trường hợp lạ thì **đóng** (xóa giá trị, không để lọt) | STD-74; TST-SEC-06 |
| 5 | Một thư viện mỗi ngôn ngữ | Node: `pino` (cùng `nestjs-pino` cho NestJS); Python: `structlog` ([03 §1.3], [03 §1.4]); cấm `console.*` và `print` (`style-gate`, `banned-apis`) | STD-73 |
| 6 | Danh sách đóng | trường log, thuộc tính span, nhãn metric và tên sự kiện log chỉ lấy từ các bảng của mục này; thêm một giá trị là sửa bảng trước, sau đó mới sửa mã | STD-76; RUL-12 |
| 7 | Một dòng log mỗi lần | mỗi lỗi ghi log **một** lần ở biên sinh phản hồi ([03 §9.1.1] hàng 11); tầng trong ném lỗi có mã, không ghi lại | STD-40; STD-70 |
| 8 | Thời gian | `ts` luôn UTC; thời gian mô phỏng là trường riêng `sim_time_s` | STD-17 |
| 9 | Phía trình duyệt | không gửi log hay vết từ trình duyệt về máy chủ ở MVP (không có đường nhận, tránh dữ liệu cá nhân); lỗi giao diện hiển thị cùng `trace_id` của phản hồi ([03 §9.1.1] hàng 7) | STD-48; STD-74 |

**Đường đi** · [03 §11.1.2]

```text
 web, ops-console, svc-api, svc-ingest, svc-sim, svc-cortex                       backup
   │  OTLP/HTTP :4318 (vết, log) — chỉ khi HCOS_OTEL_ENABLED = true                │
   ▼                                                                               │ GET /v1/status
 ┌──────────────── otel-collector (net_front, net_back; cổng không công bố) ─────┐ │ (net_data)
 │ otlp → memory_limiter → che khóa nhạy cảm → lọc → tail_sampling → batch → tệp │ │
 └───────────────────────────────────┬───────────────────────────────────────────┘ │
                                     ▼                                             │
                         volume otel_data (JSON Lines, quay vòng)                  │
 mỗi service ── /metrics trên cổng quản trị ◄── prometheus kéo mỗi 15 s ◄── grafana│
 otel-collector ── tự đo :8888 ◄── prometheus                                      │
 svc-api ── hỏi Redis và backup:6010, xuất hcos_bus_*, hcos_redis_*, hcos_backup_* ┘
 stdout của mọi container ─► json-file (10 MiB × 5)
 svc-api, svc-ingest, svc-sim ─► Mongo app_logs (chỉ warn, error; 14 ngày)
 svc-api ─► MySQL audit_log (kiểm toán, không phải log; §5.5)
```

**Vai của từng tín hiệu** · [03 §11.1.3]

| # | Tín hiệu | Phát bởi | Đường | Nơi lưu | Lưu giữ khởi điểm | Dùng để |
|---|---|---|---|---|---|---|
| 1 | Log đầy đủ | sáu service ứng dụng; `backup` (chỉ `stdout`) | `stdout`; OTLP | `json-file` của Docker; `otel_data` (tệp log) | 10 MiB × 5 mỗi container ([03 §4.9]); `otel_data` 7 ngày hoặc 11 tệp 50 MiB ([03 §11.4.4]) | điều tra theo `trace_id` và `run_id` |
| 2 | Log cảnh báo và lỗi | `svc-api`, `svc-ingest`, `svc-sim` | ghi trực tiếp | Mongo `app_logs` | `HCOS_RETENTION_APPLOG_DAYS` = 14 ngày | xem nhanh sự cố gần đây (điểm đọc: [03 §13.4]) |
| 3 | Vết | sáu service ứng dụng | OTLP | `otel_data` (tệp vết), sau lấy mẫu | như dòng 1 | theo dõi một yêu cầu hoặc một run qua các service |
| 4 | Metric | sáu service ứng dụng, collector, Prometheus; `svc-api` thay mặt Redis và `backup` | Prometheus kéo | `prometheus_data` | 15 ngày ([03 §4.6]) | bảng điều khiển và cảnh báo |
| 5 | Kiểm toán | `svc-api` | giao dịch MySQL | `audit_log` | `HCOS_RETENTION_AUDIT_DAYS` = 365 ngày | trả lời "ai làm gì"; **không** thay log |
| 6 | Sự kiện miền (EVT-*) | các service | bus Redis | stream `hcos:bus:*` | `MAXLEN` ([03 §7.5]) | nghiệp vụ; **không** phải quan sát |


#### 7.6.2 [C] Log (nguồn [03 §11.2])

**Dòng log và trường tối thiểu** · [03 §11.2.1]

Một dòng log là **một** đối tượng JSON, UTF-8, kết thúc bằng `\n`, dài tối đa 8192 byte (**U**); dài hơn thì `msg` bị cắt và thêm trường `truncated` = `true`. Khóa viết `snake_case`, không lồng đối tượng (trường bổ sung ở [03 §11.2.2] đều là giá trị đơn).

| # | Trường | Kiểu và định dạng | Có khi | Nguồn giá trị | Ghi chú |
|---|---|---|---|---|---|
| 1 | `ts` | chuỗi ISO 8601 UTC, mili-giây, hậu tố `Z` | luôn | đồng hồ của tiến trình | cùng quy ước [03 §10.3.1] hàng 4 |
| 2 | `level` | `error`, `warn`, `info`, `debug` | luôn | lời gọi log | chữ thường; không thấp hơn `HCOS_LOG_LEVEL` |
| 3 | `service` | `web`, `ops-console`, `svc-api`, `svc-ingest`, `svc-sim`, `svc-cortex`, `backup` | luôn | `OTEL_SERVICE_NAME` ([03 §3.10]) | `backup` dùng cùng tên service Compose |
| 4 | `event` | chuỗi `<miền>.<tên>` | luôn | bảng [03 §11.2.4] | chữ thường, số và `_`; đúng một dấu chấm; **không** trùng `action` của `audit_log` về nghĩa (hai không gian tên khác nhau) |
| 5 | `msg` | chuỗi ≤ 1000 ký tự | luôn | người viết mã | câu cho người đọc, đã che ([03 §11.2.5]); không nhúng giá trị nhạy cảm |
| 6 | `trace_id` | 32 ký tự thập lục phân thường | luôn (trừ `backup`) | vết hiện hành | tác vụ nền mở vết gốc riêng ([03 §11.3] hàng 10) nên luôn có |
| 7 | `span_id` | 16 ký tự thập lục phân thường | luôn (trừ `backup`) | span hiện hành | |
| 8 | `run_id` | ULID 26 ký tự | khi dòng thuộc một run | ngữ cảnh run | |
| 9 | `sim_time_s` | số thực ≥ 0 | khi có `run_id` và đang trong một bước | đồng hồ mô phỏng | giây kể từ `t0` |
| 10 | `err_code` | `E-<MIỀN>-<nnn>` hoặc `INTERNAL` | khi `level` là `error`, và khi `warn` do một mã lỗi | danh mục [03 §9.1.3]; mã lõi, không phải mã ngành ([03 §9.1.1] hàng 14) | khớp nhãn `error_code` của bộ đếm ở [03 §11.5.2] |

**Trường bổ sung (danh sách đóng)** · [03 §11.2.2]

Ngoài mười trường trên, một dòng log **chỉ** được mang các trường dưới đây; cột "Dùng ở" là tiền tố `event` được phép. Kiểu `LogFields` (TypeScript) và lớp `TypedDict` (Python) sinh từ một JSON Schema của dòng log đặt ở `packages/contracts/` (đường dẫn con **U**, P1-OBS-01; đổi qua CR theo RUL-22), nên trường lạ là lỗi biên dịch hoặc lỗi kiểm kiểu.

| # | Trường | Kiểu | Dùng ở | Ghi chú |
|---|---|---|---|---|
| 1 | `http_method` | chuỗi | `http` | |
| 2 | `http_route` | chuỗi mẫu route | `http` | mẫu (`/api/v1/runs/{run_id}`), **không** phải đường dẫn thật |
| 3 | `http_status` | int | `http` | |
| 4 | `duration_ms` | số ≥ 0 | `http`, `app`, `sim`, `ing`, `ret`, `bak` | |
| 5 | `code_sha` | 40 ký tự thập lục phân | `app` | chỉ ở `app.start` |
| 6 | `config_key` | tên biến `HCOS_*` | `cfg` | **chỉ tên**, không giá trị |
| 7 | `dataset_id` | ULID | `sim`, `ing` | |
| 8 | `job_id` | ULID | `ing` | |
| 9 | `source_id` | UUID 36 ký tự | `ing` | |
| 10 | `stream`, `group` | chuỗi | `bus`, `outbox` | tên stream và nhóm consumer ([03 §7]) |
| 11 | `event_id` | ULID | `bus`, `outbox` | |
| 12 | `attempt` | int | `bus`, `outbox`, `sim` | |
| 13 | `layer` | `L1` đến `L7` | `rl` | [03 §9.2.1] |
| 14 | `target` | `svc-sim`, `svc-ingest`, `svc-cortex` | `brk` | [03 §9.5.1] |
| 15 | `from_state`, `to_state` | chuỗi trạng thái | `brk`, `sim` | trạng thái ngắt mạch hoặc trạng thái run |
| 16 | `task` | tên nhiệm vụ quét | `ret` | [03 §10.5.2] |
| 17 | `volume` | `vol_ds`, `vol_scn`, `vol_art`, `vol_bak` | `disk` | |
| 18 | `ratio` | số trong [0, 1] | `disk`, `ing` | |
| 19 | `skew_s` | số ≥ 0 | `clock` | |
| 20 | `count`, `bytes` | int | mọi miền | số đối tượng; số byte |
| 21 | `reason` | chuỗi mã ngắn | mọi miền | giá trị cho phép ghi ở dòng sự kiện tương ứng ([03 §11.2.4]) |
| 22 | `email_hash` | 12 ký tự thập lục phân | `auth` | [03 §8.11] bảng che, hàng 3 |
| 23 | `ip` | địa chỉ đã cắt | `auth`, `rl`, `ws` | IPv4 giữ 3 byte đầu, IPv6 giữ 48 bit đầu ([03 §8.11], **U**) |
| 24 | `fam` | định danh họ phiên | `auth` | không phải bí mật ([03 §8.2]) |
| 25 | `truncated` | bool | mọi miền | chỉ khi dòng bị cắt |

**Mức log** · [03 §11.2.3]

| # | Mức | Nghĩa | Ví dụ | Vào `app_logs` | Bật ở `prod-like` |
|---|---|---|---|---|---|
| 1 | `error` | sự cố hệ thống cần **người** xem; luôn kèm `err_code` | khuyết tật không lường trước (500); vi phạm bất biến; mục vào DLQ; `readyz` đỏ kéo dài | có | có |
| 2 | `warn` | suy giảm có kiểm soát hoặc việc liên quan bảo mật cần theo dõi | ngắt mạch chuyển trạng thái; fallback của Cortex; bỏ kiểm tra thu hồi; tái sử dụng refresh token; vượt hạn mức; từ chối nghiệp vụ cần theo dõi | có | có |
| 3 | `info` | vòng đời và nghiệp vụ bình thường, kể cả lỗi do yêu cầu (4xx thông thường) | khởi động, sẵn sàng, dừng; đổi trạng thái run; xong job; một dòng mỗi yêu cầu HTTP | không | có |
| 4 | `debug` | chi tiết điều tra; **không** ghi tải trọng, thân yêu cầu hay thân phản hồi | thời gian từng pha của một lượt quét | không | **tắt** (`HCOS_LOG_LEVEL` mặc định `info`, [03 §3.3]) |

Việc xếp một lỗi HTTP vào mức nào theo cột "Log" của [03 §9.1.3]. Không ghi `/healthz`, `/readyz`, `/metrics`, `/version` ở mức `info` (một lần thăm dò mỗi 10 s sẽ lấn át log); chỉ ghi khi chúng lỗi.

**Che dữ liệu nhạy cảm** · [03 §11.2.5]

Danh sách khóa và mẫu giá trị là bảng che ở [03 §8.11] (hàng 1 đến 4); mục này chỉ nói **đặt bộ che ở đâu** và **hỏng thì làm gì**.

| # | Lớp | Nơi | Hành vi | Nhãn |
|---|---|---|---|---|
| 1 | Bộ ghi log | thư viện log của service (`pino`: tùy chọn che tích hợp; `structlog`: bộ xử lý đặt **trước** bộ kết xuất JSON) | che theo tên khóa (không phân biệt hoa thường) và theo mẫu giá trị (JWT, PEM); `email` thành `email_hash`; bỏ `display_name`; cắt IP | **U**; VERIFY-BEFORE-USE (kiểm cơ chế ở P1-OBS-01) |
| 2 | Thuộc tính span | bộ gắn thuộc tính của mô-đun `observability/` | cùng bộ che; **không** ghi thân yêu cầu, thân phản hồi, tiêu đề `authorization` và `cookie`, chuỗi truy vấn của URL, câu lệnh SQL hoặc Mongo (chỉ ghi thao tác và tên bảng hoặc tập) | **T** |
| 3 | Collector | bộ xử lý che của collector, trước `tail_sampling` | xóa thuộc tính (span, tài nguyên, bản ghi log) có khóa thuộc danh sách; thay giá trị khớp mẫu JWT và PEM bằng `[REDACTED]`; cú pháp cấu hình theo bản collector đã chọn | **U**; VERIFY-BEFORE-USE |
| 4 | Metric | nhãn lấy từ danh sách đóng [03 §11.5.1] | không khóa nhạy cảm nào là nhãn; không giá trị tự do làm nhãn | **T** |
| 5 | Đóng khi lỗi | mọi lớp | giá trị không tuần tự hóa được (đối tượng vòng, luồng, bộ đệm nhị phân) ghi `[unserializable]`; khóa nhạy cảm lồng sâu tới 8 tầng vẫn che; sâu hơn ghi `[TRUNCATED]`; bộ che ném lỗi thì **bỏ cả dòng** và đếm vào `hcos_applog_dropped_total` | **U**; VERIFY-BEFORE-USE |
| 6 | Kiểm | TST-SEC-06 (mở rộng) | chuỗi mồi (canary) đi qua mọi đường vào; quét `stdout`, `otel_data`, `app_logs` và thân lỗi: không còn chuỗi mồi ([03 §11.8] hàng 2, 9) | **T** |


#### 7.6.3 [C] Truyền ngữ cảnh vết (nguồn [03 §11.3])

Bảng này là **hợp đồng** về nơi `traceparent` được tin, nơi bị bỏ và nơi không bao giờ gửi đi. Quy ước: W3C Trace Context (**W**), tiêu đề `traceparent` và `tracestate`; propagator của SDK là `tracecontext` ([03 §3.10]).

| # | Ranh giới | Cơ chế | Quy tắc | Nguồn |
|---|---|---|---|---|
| 1 | Bên ngoài → `web`, `ops-console`, `svc-api` | HTTP và bắt tay WebSocket | **không tin** `traceparent` và `tracestate` đến: tạo vết gốc mới; nếu `traceparent` đến hợp lệ thì ghi làm **liên kết** (span link) của span gốc, không làm cha; tiêu đề sai định dạng bị bỏ im lặng (không lỗi). Lý do: bên ngoài không được quyết định `trace_id` hay cờ lấy mẫu của hệ thống. Mọi phản hồi của `svc-api` mang `traceparent` của span máy chủ; lỗi mang `trace_id` ở thân ([03 §9.1.1] hàng 7, đã sửa lời ở [03 §13.4]) | STD-75 |
| 2 | `svc-api` → `svc-sim`, `svc-ingest`, `svc-cortex` | HTTP nội bộ trên `net_back` | ba service nội bộ **tin** `traceparent` đến (cổng của chúng chỉ ở `net_back` và đòi JWT dịch vụ, [03 §8.10]); thư viện HTTP client của `svc-api` tự gắn `traceparent` | STD-75 |
| 3 | `svc-sim` → `svc-cortex` | HTTP nội bộ | như hàng 2 | STD-75 |
| 4 | Bus: bên phát → bên nhận | Redis Streams | phong bì mang `correlation_id` và `causation_id` ([03 §7.6] hàng 8 và 9) cùng `trace_id` và `traceparent` **tùy chọn** ([03 §7.6] hàng 11; `traceparent` 55 ký tự theo W3C của span `bus.publish`; [01 §7.2] chưa liệt kê hai trường này, vá ở [03 §13.4]); bên nhận mở span `bus.consume` là **con** của `traceparent` nếu có; vắng thì mở vết mới và ghi `correlation_id` thành thuộc tính `hcos.correlation_id` | STD-75; [01 §7.2] |
| 5 | Outbox → bus | bộ phát outbox | hàng `outbox_events` đã mang phong bì ([03 §7.8]) nên mang `traceparent` tại lúc ghi giao dịch; bộ phát mở span `bus.publish` là con của nó | [03 §7.8] |
| 6 | `svc-sim`: controller → worker | **đối số** của lệnh spawn | `traceparent` của span `sim.run` đi qua đối số spawn (không qua biến môi trường mới); worker mở span con | STD-75 |
| 7 | WebSocket | một span cho cả kết nối | span `ws.connection` mở ở bắt tay, đóng khi đóng kết nối; **không** span cho từng khung; khung lỗi mang `trace_id` của kết nối | STD-75 |
| 8 | `svc-ingest` → nguồn dữ liệu ngoài | HTTP ra Internet (`net_egress`) | **không** gắn `traceparent`, `tracestate` hay `baggage` (không rò định danh nội bộ cho bên thứ ba); span `http.client` ghi máy chủ và đường dẫn đã bỏ chuỗi truy vấn | X14; STD-74 |
| 9 | `svc-cortex` → nhà cung cấp LLM | HTTP hoặc IPC | như hàng 8; không ghi nội dung prompt (STD-74) | X17 |
| 10 | Tác vụ nền | bộ quét lưu giữ, bộ phát outbox, thăm dò, nhịp heartbeat | mỗi lượt mở **vết gốc riêng** (span `job` ở [03 §11.4.1]) nên mọi dòng log của lượt đều có `trace_id` | STD-73 |
| 11 | MySQL, MongoDB, Redis | thư viện đã thiết bị hóa | span con của span hiện hành; **không** ghi câu lệnh hay giá trị; chỉ ghi thao tác và tên bảng hoặc tập | STD-74 |


Vết ở [03 §11.4]; danh mục metric ở [03 §11.5]; cảnh báo và bảng điều khiển ở [03 §11.6]; chi phí và giới hạn ở [03 §11.7]; kiểm chứng ở [03 §11.8].

### 7.7 [B+C] Sao lưu, khôi phục

Tầng B: sao lưu theo [21 §10.5] (mục này nằm trong §7.2). Tầng C:

Sao lưu và khôi phục của City OS: chính sách, tập lệnh và kiểm khôi phục ở [03 §10.2]; checkpoint ở [03 §10.4]; quét lưu giữ, đĩa và dọn dẹp ở [03 §10.5].

### 7.8 [B+C] CI và chuỗi cung ứng

Tầng B: `btl-ci.yml` ở [21 §9.7] (trong §7.1). Tầng C:

Mối đe dọa chuỗi cung ứng, kiểm pin và CI của City OS ở [03 §12] (CI ở [03 §12.8]).

### 7.9 [B+C] Vận hành hằng ngày

| # | Việc | Tầng B (cục bộ hoặc Compose) | Tầng C | Ghi chú |
|---|---|---|---|---|
| 1 | bật | `npm run dev` hoặc `npm run compose:up` | `docker compose up -d` với hồ sơ cần dùng (§7.5) | Compose của B tên dự án `hcos-btl` |
| 2 | tắt | `npm run compose:down`; xóa cả dữ liệu: `npm run compose:reset` | `docker compose down` | `compose:reset` **xóa** khối lượng Mongo |
| 3 | kiểm sống | `curl -fsS http://127.0.0.1:4200/healthz` | `/healthz` của từng service ([03 §4.8]) | sẵn sàng: `/readyz` |
| 4 | nạp dữ liệu mẫu | `npm run db:seed` (cờ `--reset` xóa trước); trong Compose: `docker compose -f compose.btl.yaml --profile seed run --rm btl-seed` | – | `BTL_ALLOW_SEED` mặc định `false`; điều kiện chạy seed ở [21 §5.10] |
| 5 | sửa số đếm lệch | `npm run db:recount` | – | tính lại `voteCount`, `commentCount`, dọn bản ghi mồ côi |
| 6 | tạo chỉ mục | `npm run db:indexes` | migration ([03 §5.9]) | `BTL_AUTO_INDEX=false` ở `production` |
| 7 | xoay khóa JWT | đổi `BTL_JWT_SECRET`, khởi động lại API | xoay theo [03 §8.1] | B: access token cũ mất hiệu lực, người dùng tự làm mới bằng refresh token |
| 8 | lộ bí mật | quy trình ở [21 §7.6] hàng 6; báo trưởng nhóm ngay | [03 §8.11] | đổi bí mật **trước**, rồi mới dọn lịch sử Git |
| 9 | khởi động lạnh (Render) | gọi `/healthz` trước buổi demo khoảng 5 phút | – | máy chủ miễn phí ngủ sau 15 phút, thức lại mất khoảng 1 phút (**W**, [21 §10.4]) |


## 8. Hướng dẫn triển khai chi tiết

Chương này là **trình tự làm việc**: từ máy trống đến backend chạy trên Internet (tầng B) và lộ trình dựng City OS (tầng C). Nó **trỏ** tới chương thiết kế thay vì chép lại: mỗi bước nói *làm gì, theo thứ tự nào, kiểm bằng lệnh gì*; còn *bảng nào, giá trị nào* thì đọc ở mục được trỏ tới.

### 8.1 [B+C] Cách dùng và quy ước bước

| # | Quy ước | Nội dung |
|---|---|---|
| 1 | cấu trúc một bước | dòng meta (chủ, tuần, cổng, đầu vào, đọc trước); **Việc làm** (đánh số, làm theo thứ tự); **Kiểm "xong"** (lệnh và kết quả mong đợi); **Bẫy** |
| 2 | "xong" nghĩa là | lệnh kiểm chạy đúng như mô tả **và** test của bước xanh **và** đã commit qua PR (§8.3) |
| 3 | lệnh | chạy ở **gốc kho** `repo-btl/` bằng bash; `<…>` là giá trị bạn thay; không dán bí mật thật vào lệnh gõ trong tài liệu hay tin nhắn |
| 4 | tên tệp, biến, mã lỗi, mã điểm cuối | lấy **nguyên văn** từ bảng được trỏ tới: `BTL_*` ở §7.1, mã lỗi ở §5.2, điểm cuối AU1…HL2 ở §5.2, trường dữ liệu ở §4.2 |
| 5 | số liệu do hướng dẫn đặt | điểm khởi đầu, nhãn **U**; đo lại trên máy thật |
| 6 | bước nhiều người | bước ghi nhiều chủ nghĩa là chia theo lát cắt; vùng ghi ở §8.3; ai cần sửa tệp của người khác thì mở yêu cầu cho chủ |
| 7 | AI hỗ trợ | chỉ khi giảng viên cho phép; chủ lát cắt đọc và hiểu mọi dòng trước khi commit ([21 §11.5] hàng 11); Phụ lục C có mẫu giao việc |

### 8.2 [B] Lộ trình dựng btl-api: bước B0…B12

Thứ tự bước (mũi tên là phụ thuộc cứng). Cột "Tuần" khớp kế hoạch sáu tuần ở §8.3.

| # | Bước | Chủ (nhóm 4) | Tuần | Điểm cuối hoàn thành | Cổng |
|---|---|---|---|---|---|
| 1 | B0 Chuẩn bị máy, tài khoản, đề tài | cả nhóm | 0 | – | – |
| 2 | B1 Kho, workspace, công cụ chung | TV1 | 0 | – | cổng tuần 0 |
| 3 | B2 Khung API chạy được | TV1 | 1 | HL1 | G-A |
| 4 | B3 CSDL và kết nối MongoDB | TV1 | 1 | HL2 | G-A |
| 5 | B4 Hạ tầng dùng chung `shared/` | TV1, TV2 | 1 | – | G-A |
| 6 | B5 Mô hình, chỉ mục, dữ liệu mẫu | TV1 đến TV4 (seed: TV2) | 1 | – | G-A |
| 7 | B6 Xác thực | TV1 | 1 và 3 | AU1–AU5 | G-A, G-C |
| 8 | B7 Người dùng và phân quyền | TV1 | 2 và 3 | US1–US7 | G-B |
| 9 | B8 Danh mục | TV2 | 1 đến 2 | AR1–AR4, CT1–CT4 | G-A |
| 10 | B9 Phản ánh: ghi và xử lý | TV3 | 1 đến 3 | RP1–RP6 | G-B, G-C |
| 11 | B10 Truy vấn, tương tác, thống kê | TV4 | 1 đến 4 | RP7, RP8, CM1–CM4, VT1–VT2, ST1–ST4 | G-C, G-D |
| 12 | B11 Cứng hóa bảo mật | TV1 (cả nhóm rà) | 3 và 5 | – | G-C, G-E |
| 13 | B12 Test, Compose, CI, deploy, hoàn thiện | cả nhóm (TV1 chính) | 4 đến 6 | – | G-D, G-E, G-F |

Phụ thuộc: B0 → B1 → B2 → B3 → B4 → B5 → {B6, B8, B9, B10}; B7 sau B6; B11 sau B6; B12 chạy song song từ tuần 4 (CI từ B1). Nhóm 3 người: TV3 nhận S4a và TV2 nhận S4b ([21 §11.2]).

#### 8.2.1 B0. Chuẩn bị máy, tài khoản, đề tài

**Chủ:** cả nhóm · **Tuần, cổng:** tuần 0 · **Đầu vào:** đề bài (`BTL.pptx`) · **Đọc trước:** §1.2, §2.1

**Việc làm**

1. Cài **Node.js 24.x LTS** (npm đi kèm; **cấm** yarn, pnpm), Git, Docker (Docker Desktop hoặc Docker Engine kèm Compose v2), trình soạn thảo có hỗ trợ `.editorconfig`.
2. Mỗi người đặt danh tính Git đúng tài khoản GitHub của mình: `git config --global user.name "<Họ tên>"` và `git config --global user.email "<email GitHub>"` (tác giả commit là bằng chứng phân công, [21 §11.5] hàng 4).
3. Tạo tài khoản MongoDB Atlas, Render, Netlify (không cần nhập thẻ, [21 §10.2]); chưa tạo cụm hay dịch vụ.
4. Chốt với giảng viên: đề tài, **được dùng AI hay không**, ngày bảo vệ ([21 §2.5] hàng 1, 2, 5). Ghi lại bằng văn bản (tin nhắn lưu lại).
5. Trưởng nhóm tạo kho GitHub riêng của nhóm; bật bảo vệ nhánh `main`: **không** đẩy thẳng, PR cần ≥ 1 người duyệt khác chủ PR, CI xanh mới merge ([21 §11.5] hàng 1).
6. Sinh khóa thử cục bộ: `openssl rand -base64 48` (dùng làm `BTL_JWT_SECRET` cục bộ; cho `production` sinh khóa **mới**).

**Kiểm "xong"**

```bash
node -v && npm -v && git --version && docker --version && docker compose version
git config user.name && git config user.email
openssl rand -base64 48 | wc -c        # kỳ vọng: số ≥ 65 (đủ ≥ 32 byte)
```

Kết quả mong đợi: `node -v` bắt đầu bằng `v24.`; `docker compose version` báo bản 2.x; mọi thành viên in ra đúng tên và email.

**Bẫy:** cài Node bản cũ ở máy này, bản mới ở máy kia ⇒ `package-lock.json` lệch; ghi `engines.node` ở B1.

#### 8.2.2 B1. Kho, workspace, công cụ chung

**Chủ:** TV1 · **Tuần, cổng:** tuần 0, cổng "commit đầu của cả nhóm; `.env` bị bỏ qua" · **Đầu vào:** B0 · **Đọc trước:** §7.1 (bố cục kho, lệnh npm, danh sách kiểm bí mật)

**Việc làm**

1. `git init`. Tạo `.gitignore` **trước commit đầu**: `node_modules/`, `dist/`, `coverage/`, `.env`, `.env.*` (trừ `.env.example` bằng quy tắc phủ định), `*.log`, thư mục sao lưu. Tạo `.editorconfig` (UTF-8, LF, thụt 2 dấu cách).
2. `package.json` gốc: `private` bằng `true`; `workspaces` bằng `["apps/*", "services/*"]`; `engines.node` bằng `>=24 <25`; các script theo bảng lệnh npm ([21 §9.6]): `dev`, `build`, `lint`, `typecheck`, `test`, `test:api`, `test:web`, `e2e`, `db:seed`, `db:indexes`, `db:recount`, `bench:bcrypt`, `check:secrets`, `compose:up`, `compose:down`, `compose:reset`. Script nào chưa có việc thì in thông báo và thoát mã 0, thay dần ở các bước sau.
3. Tạo workspace API: thư mục `services/btl-api` với `package.json` (`"type": "module"`), `tsconfig.json` có `module` và `moduleResolution` bằng `NodeNext`, `strict` bật, `rootDir` `src`, `outDir` `dist`.
4. Cài phụ thuộc **bản chính xác** (ghi vào tệp khóa, không `^` `~`):

```bash
npm install --save-exact --workspace=services/btl-api express@5.3 mongoose@9.11 jose@6.2 bcryptjs@3 zod helmet cors pino pino-http express-rate-limit
npm install --save-dev --save-exact --workspace=services/btl-api typescript@6.0 tsx vitest eslint typescript-eslint @types/node@24
```

   Gói kiểu `@types/*` còn thiếu thì cài khi trình biên dịch báo (**U**). Ghi phiên bản đã cài vào bảng công nghệ của README (§2.1).
5. ESLint: bật `typescript-eslint`; thêm quy tắc buộc `import` tương đối có đuôi `.js` (§8.6 hàng 2); cấm `console.log` trong `src/`.
6. README khung đủ 12 mục ([21 §9.4]); `docs/` rỗng; `.github/workflows/btl-ci.yml` có job `static` (`npm ci`, lint, typecheck; [21 §9.7]).
7. Mỗi thành viên mở **một PR nhỏ** (thêm tên và mã sinh viên vào README mục 2) và được người khác duyệt: đây là commit đầu của cả nhóm.

**Kiểm "xong"**

```bash
git check-ignore -v .env && echo ".env được bỏ qua"
npm ci && npm run lint && npm run typecheck
git shortlog -sn | wc -l               # kỳ vọng: bằng số thành viên
```

**Bẫy:** quên `.gitignore` trước commit đầu thì `.env` vào lịch sử, phải dọn lịch sử và **đổi bí mật** (§8.9); dùng `npm install` thay vì `npm ci` ở CI làm lệch tệp khóa.

#### 8.2.3 B2. Khung API chạy được

**Chủ:** TV1 · **Tuần, cổng:** tuần 1, G-A · **Đầu vào:** B1 · **Đọc trước:** §3.2 (lớp, thứ tự middleware, khởi động), [21 §6.1] (quy ước), [21 §6.3] (mã lỗi, bảng ánh xạ)

**Việc làm**

1. `src/config.ts`: đọc biến môi trường, kiểm kiểu bằng zod, xuất đối tượng cấu hình chỉ đọc. Danh sách biến: bảng ở §7.1 ([21 §9.2]). `BTL_PORT` rỗng thì dùng `PORT`. Thiếu hoặc sai ⇒ thoát mã 1, in **tên** biến, không in giá trị.
2. `src/shared/errors`: lớp lỗi nghiệp vụ mang `code`, `http`, `message`, `details?`; bảng **23 mã** ở [21 §6.3]; middleware lỗi ánh xạ theo **11 dòng** của bảng ánh xạ (khớp đầu tiên thắng); 500 không lộ chi tiết.
3. `src/app.ts`: dựng Express; đặt `trust proxy` theo `BTL_TRUST_PROXY`; gắn middleware theo thứ tự (1)…(10) ở §3.2. Ở bước này gắn (1) `requestId`, (2) `pino-http`, (3) `helmet`, (6) đọc JSON giới hạn `BTL_BODY_LIMIT_KB`, (9) "không tìm thấy", (10) lỗi; phần còn lại thêm ở B11.
4. `src/server.ts`: lắng nghe `0.0.0.0` cổng `BTL_PORT`; tắt êm khi `SIGTERM` và `SIGINT` (§3.2, bảng khởi động).
5. `modules/health`: HL1 `GET /healthz` trả 200 với thân `{ "status": "ok" }`, **không** chạm CSDL.
6. Script `dev` chạy `tsx watch src/server.ts` (**U**); script `build` chạy `tsc`; script `start` chạy `node dist/server.js`.

**Kiểm "xong"**

```bash
BTL_MONGO_URI=mongodb://localhost:27017/x BTL_JWT_SECRET="$(openssl rand -base64 48)" npm run dev   # terminal 1
curl -i http://localhost:4200/healthz                  # 200, có X-Request-Id
curl -i http://localhost:4200/api/v1/khong-co          # 404, thân {"error":{"code":"NOT_FOUND",...}}
curl -i -X POST http://localhost:4200/api/v1/x -H 'Content-Type: text/plain' -d 'a'   # 415 hoặc 404 theo thứ tự middleware
```

Kết quả mong đợi: thân lỗi đúng khuôn `{ "error": { "code", "message", "requestId" } }`, **không** có ngăn xếp; tiêu đề `X-Request-Id` luôn có.

**Bẫy:** Express 5 đã bỏ phần lớn `try/catch` cho hàm bất đồng bộ nhưng **middleware lỗi phải có đúng bốn tham số**; `req.query` chỉ đọc (§8.6 hàng 1).

#### 8.2.4 B3. CSDL và kết nối MongoDB

**Chủ:** TV1 · **Tuần, cổng:** tuần 1, G-A · **Đầu vào:** B2 · **Đọc trước:** [21 §5.1] (nguyên tắc dữ liệu), [21 §9.3] (Compose), [21 §9.8] hàng 11

**Việc làm**

1. Viết `compose.btl.yaml` (tên dự án `hcos-btl`, không khai `version:`) với dịch vụ `btl-mongo` trước: ảnh `mongo` 8.0.x, bật xác thực, **không công bố cổng** ra máy chủ trong bản chạy thật (khi phát triển thêm tạm `127.0.0.1:27017`), `vol_btl_mongo` cho `/data/db`, `infra/btl/mongo-init/` gắn vào `/docker-entrypoint-initdb.d` để tạo người dùng `btl` có `readWrite` trên `hcos_btl`.
2. Tệp `.env.example` (gốc, biến Compose) có `BTL_MONGO_ROOT_PASSWORD`, `BTL_MONGO_APP_PASSWORD`, `BTL_API_PORT`, `BTL_WEB_PORT` với giá trị giữ chỗ `CHANGE_ME`; mỗi người sao chép thành `.env` (đã bị bỏ qua) rồi điền.
3. `src/db.ts`: đặt **trước** mọi `import` model các tùy chọn toàn cục `strictQuery` bằng true và `sanitizeFilter` bằng true (hàm `mongoose.set`); mở kết nối từ `BTL_MONGO_URI`; ghi nhật ký khi `disconnected`/`reconnected`.
4. `server.ts`: **kết nối xong mới lắng nghe**; thất bại sau 5 lần thử ⇒ thoát mã 1.
5. HL2 `GET /readyz`: 200 với `{ "status": "ready", "db": "up" }` khi `ping` thành công; 503 `SERVICE_UNAVAILABLE` khi thất bại.

**Kiểm "xong"**

```bash
docker compose -f compose.btl.yaml up -d btl-mongo && docker compose -f compose.btl.yaml ps   # btl-mongo: healthy
curl -fsS http://localhost:4200/readyz                                                         # 200
docker compose -f compose.btl.yaml stop btl-mongo && curl -i http://localhost:4200/readyz      # 503
docker compose -f compose.btl.yaml start btl-mongo
```

**Bẫy:** thứ tự `import` — nếu một model được nhập trước `db.ts` đặt tùy chọn thì `strictQuery` và `sanitizeFilter` **không** áp dụng cho model đó; Mongo đơn nút không có giao dịch, đừng viết mã dựa vào giao dịch (§8.6 hàng 12).

#### 8.2.5 B4. Hạ tầng dùng chung `shared/`

**Chủ:** TV1 (`errors`, `validate`, `auth`, `rbac`, `logger`) và TV2 (`pagination`, `normalize`, `limits`) · **Tuần, cổng:** tuần 1, G-A · **Đầu vào:** B3 · **Đọc trước:** [21 §6.2] (danh sách), [21 §6.1] hàng 8, 14

**Việc làm**

1. `shared/validate`: middleware nhận schema zod **strict** cho `params`, `query`, `body`; kết quả đã kiểm ghi vào `res.locals.input` (Express 5: `req.query` chỉ đọc); sai ⇒ 422 `VALIDATION_FAILED` với `details` là mảng `{ path, message }`; trường lạ ⇒ 422.
2. `shared/pagination`: đọc `page` (≥ 1), `limit` (1–50, mặc định 12; CM1 mặc định 20), `sort` (chỉ giá trị trong danh sách cho phép của điểm cuối; tiền tố `-` là giảm dần; luôn thêm `_id` làm khóa phụ), ràng buộc `page × limit ≤ 10 000`; trả khối `meta` theo [21 §6.2].
3. `shared/normalize`: chuẩn hóa `searchKey` và chuỗi tìm kiếm `q` theo [21 §5.6]; thoát ký tự đặc biệt của biểu thức chính quy trước khi tìm "chứa".
4. `shared/limits`: đọc `docs/limits.json` (TV2 giữ), **nguồn duy nhất** của giới hạn trường mà API và giao diện cùng dùng ([21 §5.1] hàng 9).
5. `shared/logger`: `pino` ở mức `BTL_LOG_LEVEL`; che `authorization`, `password`, `refreshToken`; mọi dòng có `requestId`.
6. `shared/auth` và `shared/rbac`: **khai báo giao diện** `requireAuth`, `optionalAuth`, `requireRole(...vai)` và `AuthContext` phía giao diện; bản chạy thật ở B6. Đến lúc đó test dùng `signTestToken` trong thư mục test; **cấm** đường tắt bỏ qua xác thực trong mã chạy thật ([21 §11.3] hàng 2).
7. Mỗi hàm có test đơn vị.

**Kiểm "xong"**

```bash
npm run test:api -- shared            # test đơn vị của shared/*
npm run typecheck && npm run lint
```

Test bắt buộc: `limit=100` ⇒ 422; `page=1000&limit=50` ⇒ 422 (vượt 10 000); `sort=-hacker` ⇒ 422; thân có trường lạ ⇒ 422.

**Bẫy:** quên thêm `_id` làm khóa phụ khi sắp xếp ⇒ trang bị trùng hoặc sót phần tử khi nhiều bản ghi bằng giá trị sắp xếp.

#### 8.2.6 B5. Mô hình, chỉ mục, dữ liệu mẫu

**Chủ:** TV1 (`User`, `RefreshToken`), TV2 (`Area`, `Category`, seed, `indexes`, `recount`), TV3 (`Report`), TV4 (`Comment`, `Vote`) · **Tuần, cổng:** tuần 1, G-A (hợp đồng: mô hình `Area`, `Category`, `Report` xong **ngày 3 của tuần 1**, [21 §11.3]) · **Đầu vào:** B3, B4 · **Đọc trước:** §4.2 toàn bộ

**Việc làm**

1. Viết **7 model** đúng tên trường, kiểu, ràng buộc ở [21 §5.3] đến [21 §5.7]: `User→users`, `Area→areas`, `Category→categories`, `Report→reports`, `Comment→comments`, `Vote→votes`, `RefreshToken→refresh_tokens`. Mọi schema: `timestamps: true`, `versionKey: false`, `strict: true`.
2. `toJSON` mọi model: `_id` đổi thành `id` (chuỗi 24 ký tự hex); bỏ `passwordHash`, `searchKey`, `__v`.
3. Chỉ mục theo [21 §5.8] (chỉ mục duy nhất của `email`, `code`, cặp `reportId`+`userId` ở `votes`…); `scripts/indexes` đồng bộ chỉ mục (`npm run db:indexes`).
4. `scripts/seed` (`npm run db:seed`) theo [21 §5.10]: 1 admin, 2 cán bộ, 6 công dân; 8 khu vực; 8 loại sự cố; 60 phản ánh (20 `new`, 10 `received`, 12 `in_progress`, 12 `resolved`, 6 `rejected`) rải 45 ngày; khoảng 120 bình luận và 200 bình chọn; hạt giống `BTL_SEED_RNG` (`20261117`). **Từ chối chạy** nếu thiếu `BTL_SEED_PASSWORD` hoặc `BTL_SEED_ADMIN_PASSWORD` (hai mật khẩu phải khác nhau); từ chối khi `NODE_ENV=production` trừ khi `BTL_ALLOW_SEED=true`; từ chối nạp vào CSDL đã có dữ liệu trừ khi có `--reset`.
5. `scripts/recount` (`npm run db:recount`): tính lại `voteCount`, `commentCount`, dọn bình luận và bình chọn mồ côi ([21 §5.9]).
6. Quy tắc toàn vẹn tham chiếu ([21 §5.9]) **viết vào service** ở B8–B10; ở bước này chỉ cần model và chỉ mục.

**Kiểm "xong"**

```bash
npm run db:seed -- --reset && npm run db:indexes
mongosh "<BTL_MONGO_URI>" --quiet --eval 'db.reports.countDocuments()'     # kỳ vọng 60
npm run db:seed -- --reset && mongosh "<BTL_MONGO_URI>" --quiet --eval 'db.reports.find({}, {title:1}).sort({_id:1}).limit(3).toArray()'
```

Kết quả mong đợi: 60 phản ánh; chạy `--reset` hai lần cho **cùng** ba tiêu đề đầu (AC20, BT65 bước seed).

**Bẫy:** tên khu vực mẫu là địa danh quen thuộc, **không** khẳng định đơn vị hành chính hiện hành (**U**, nạp danh mục chính thức trước buổi demo công khai); `unique` chỉ tạo chỉ mục khi `autoIndex` chạy, ở `production` phải chạy `db:indexes`.

#### 8.2.7 B6. Xác thực AU1–AU5

**Chủ:** TV1 · **Tuần, cổng:** tuần 1 làm AU1, AU2, AU5 và khung AU3, AU4 (G-A); tuần 3 hoàn thiện xoay vòng và phát hiện dùng lại (G-C) · **Đầu vào:** B5 · **Đọc trước:** [21 §7.1] (mật khẩu, JWT, refresh), [21 §6.4] nhóm xác thực, [21 §6.5] luồng chính

**Việc làm**

1. **Băm mật khẩu**: `bcryptjs` dùng hàm **bất đồng bộ**, hệ số `BTL_BCRYPT_COST` (10 ở `development`, 4 ở `test`); độ dài mật khẩu **8 đến 72 byte UTF-8** (kiểm theo byte, vượt ⇒ 422); không trùng email; không nằm trong danh sách 20 mật khẩu phổ biến (**U**). Lưu `passwordHash` và `passwordAlg = bcrypt`.
2. **AU1 đăng ký**: thân zod strict (`email`, `password`, `fullName`, `phone?`); thân có `role` ⇒ 422; email trùng ⇒ 409 `DUPLICATE_KEY`; vai luôn là `citizen`; 201 `AuthResult` kèm `Location`.
3. **AU2 đăng nhập**: tìm theo email đã chuẩn hóa; **email không tồn tại vẫn so với một băm giả cùng hệ số** (chống dò qua độ trễ); sai ⇒ 401 `INVALID_CREDENTIALS` cùng thông điệp cho cả hai trường hợp; `locked` ⇒ 403 `ACCOUNT_LOCKED`; nếu hệ số trong chuỗi băm thấp hơn hệ số hiện hành thì băm lại và ghi đè.
4. **Access token**: JWT HS256 bằng `jose`, khóa là `BTL_JWT_SECRET` (≥ 32 byte, chuyển sang dạng byte trước khi dùng); claim `iss` bằng `hcos-btl`, `aud` bằng `hcos-btl-web`, `sub` là id người dùng, `role` (chỉ để hiển thị), `iat`, `exp` (+ `BTL_ACCESS_TTL_S` = 900 s), `jti` là UUID.
5. **Refresh token**: 32 byte ngẫu nhiên mật mã, mã hóa base64url; **chỉ lưu SHA-256 (hex)** trong `refresh_tokens` cùng thông tin họ token, hạn `BTL_REFRESH_TTL_DAYS` = 7 ngày ([21 §5.7]).
6. **AU3 làm mới (xoay vòng)**: tìm theo băm; không có hoặc hết hạn hoặc đã thu hồi ⇒ 401 `REFRESH_INVALID`; token **đã xoay vòng** mà bị trình lại ⇒ thu hồi **cả họ** và 401 `REFRESH_REUSED`; hợp lệ ⇒ phát cặp token mới, đánh dấu token cũ `revokedAt` và `replacedByHash`; người dùng `locked` ⇒ 403.
7. **AU4 đăng xuất**: 204, thu hồi cả họ; gọi lại vẫn 204.
8. **`requireAuth`** (`shared/auth`): cố định `algorithms` bằng `HS256`; kiểm `iss`, `aud`, `exp` (dung sai đồng hồ 5 s); hết hạn ⇒ 401 `TOKEN_EXPIRED`, sai khác ⇒ 401 `UNAUTHENTICATED`; sau đó **tải người dùng từ CSDL**: không có hoặc `locked` thì chặn; vai dùng để phân quyền lấy **từ CSDL**, không từ claim `role`; gắn `req.user`.
9. **AU5 `GET /auth/me`**: 200 `{ user }`.
10. Test BT01–BT09 (§9.1).

**Kiểm "xong"**

```bash
curl -s -X POST http://localhost:4200/api/v1/auth/register -H 'Content-Type: application/json' \
  -d '{"email":"a@btl.local","password":"mat-khau-dai-123","fullName":"Nguyen A"}'                 # 201, role = citizen
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://localhost:4200/api/v1/auth/register -H 'Content-Type: application/json' \
  -d '{"email":"b@btl.local","password":"mat-khau-dai-123","fullName":"B","role":"admin"}'        # 422
npm run test:api -- auth                                                                            # BT01–BT09 xanh
```

**Bẫy:** bcrypt chỉ dùng 72 byte đầu của mật khẩu — kiểm theo **byte**, không theo ký tự; lỗi `JWTExpired` phải ánh xạ thành `TOKEN_EXPIRED` để giao diện biết gọi AU3 rồi thử lại; **không** ghi `passwordHash` hay refresh token vào nhật ký.

#### 8.2.8 B7. Người dùng US1–US7 và phân quyền

**Chủ:** TV1 · **Tuần, cổng:** tuần 2 (G-B), US7 tuần 3 (G-C) · **Đầu vào:** B6 · **Đọc trước:** [21 §7.2] (RBAC), [21 §6.4] nhóm người dùng

**Việc làm**

1. `shared/rbac`: bảng quyền ở [21 §7.2] dạng **dữ liệu** (điểm cuối → tập vai); `requireRole('admin')` và biến thể nhiều vai; vai không đủ ⇒ 403 `FORBIDDEN`. Quyền theo **đối tượng** (chủ tài nguyên) kiểm ở service, vi phạm ⇒ 403 `NOT_OWNER`.
2. **US1** `GET /users` (A): phân trang, `sort` trong (`createdAt`, `email`, `fullName`), `q` tìm trong `email` và `fullName`, lọc `role`, `status`.
3. **US2** `POST /users` (A): tạo cán bộ hoặc công dân; email trùng ⇒ 409.
4. **US3** `GET /users/:id` (A); **US4** `PATCH /users/:id` (A): sửa `fullName`, `phone`, `role`, `status`, `areaId`; thao tác làm mất admin `active` cuối cùng ⇒ 409 `LAST_ADMIN`; khi `status` thành `locked` hoặc đổi `role` ⇒ thu hồi **mọi** refresh token của người đó.
5. **US5** `DELETE /users/:id` (A): 204; người đã có hoạt động ⇒ 409 `HAS_ACTIVITY`; xóa admin cuối (kể cả tự xóa mình) ⇒ 409 `LAST_ADMIN`.
6. **US6** `PATCH /users/me`; **US7** `POST /users/me/password`: mật khẩu hiện tại sai ⇒ **422** (không dùng 401 để giao diện không tự đăng xuất); thành công ⇒ 204 và thu hồi mọi refresh token.
7. Test: công dân gọi US1 ⇒ 403; admin ⇒ 200 có `meta`; lọc đúng; ma trận RBAC chạy ở BT42. Test BT10–BT15 và BT42 ở [21 §12.3].

**Kiểm "xong"**

```bash
npm run test:api -- users
# bảng quyền: mỗi điểm cuối × 4 vai (guest, citizen, officer, admin) phải có test mã trạng thái đúng (AC14, BT42)
```

**Bẫy:** tin claim `role` trong token để phân quyền ⇒ đổi vai hoặc khóa tài khoản không có hiệu lực ngay; luôn đọc vai từ CSDL ([21 §7.1] hàng 10).

#### 8.2.9 B8. Danh mục AR1–AR4, CT1–CT4

**Chủ:** TV2 · **Tuần, cổng:** tuần 1 đến 2, G-A · **Đầu vào:** B5 · **Đọc trước:** [21 §5.4], [21 §5.5], [21 §6.4] nhóm danh mục

**Việc làm**

1. **AR1, CT1** `GET /areas`, `GET /categories` (công khai): không phân trang, tối đa 200; `all=true` chỉ có hiệu lực với admin (hiện cả mục ẩn). Kiểm tiêu đề `Cache-Control` cho GET công khai ([21 §6.1] hàng 11).
2. **AR2, CT2** tạo (A): `code` duy nhất (409 `DUPLICATE_KEY`); `CT2` có `group` và `slaHours?`.
3. **AR3, CT3** sửa (A): `code` **bất biến** (gửi `code` ⇒ 422); `isActive` để ẩn.
4. **AR4, CT4** xóa (A): đang có phản ánh tham chiếu ⇒ 409 `IN_USE`; nên **ẩn** thay vì xóa ([21 §5.9]).
5. Test BT16–BT19 ([21 §12.3], nhóm S2) gồm kiểm 409 `IN_USE` bằng một phản ánh thật (BT18) và kiểm khách chỉ thấy mục `isActive` (BT19); hai test đồng bộ BT63, BT64 làm ở B12.

**Kiểm "xong"**

```bash
curl -s http://localhost:4200/api/v1/areas | head -c 300          # 8 khu vực mẫu
npm run test:api -- catalog
```

**Bẫy:** xóa cứng một khu vực có phản ánh ⇒ phản ánh mồ côi; phải kiểm `IN_USE` ở **service**, không trông chờ vào CSDL.

#### 8.2.10 B9. Phản ánh: ghi và xử lý RP1–RP6

**Chủ:** TV3 · **Tuần, cổng:** tuần 1 làm RP1, RP2 (G-A); tuần 2 làm RP3–RP5 (G-B); tuần 3 làm RP6 (G-C) · **Đầu vào:** B5, B6, B8 · **Đọc trước:** [21 §4.4] (máy trạng thái), [21 §5.6] (`reports`), [21 §5.9] (toàn vẹn)

**Việc làm**

1. **RP1** `POST /reports` (C, O, A): thân zod strict (`title`, `description`, `categoryId`, `areaId`, `addressText?`, `lat?`, `lng?`, `imageUrls?` tối đa 3 liên kết, `isAnonymous?`); khu vực hoặc loại không tồn tại hoặc đã ẩn ⇒ 422; làm tròn `lat`, `lng`; tính `searchKey`; tính `dueAt` từ hạn xử lý của loại ([21 §5.5]); trạng thái đầu là `new`; 201 kèm `Location`.
2. **RP2** `GET /reports/:id` (khách, đăng nhập tùy chọn): trả `{ report, viewer }` ([21 §6.5]); `populate` khu vực và loại; id sai ⇒ 400 `INVALID_ID`.
3. **RP3** `PATCH /reports/:id`: chỉ chủ khi trạng thái `new`, hoặc admin; người khác ⇒ 403 `NOT_OWNER`; trạng thái khác `new` (với công dân) ⇒ 409 `INVALID_STATE`.
4. **RP4** `DELETE /reports/:id`: chủ khi `new`, hoặc admin; xóa **kèm** bình luận và bình chọn của phản ánh (thứ tự ghi ở [21 §5.9]); 204.
5. **RP5** `POST /reports/:id/status` (O, A): `to`, `note?`. Cài **5 chuyển hợp lệ** của máy trạng thái: `new→received`, `received→in_progress`, `in_progress→resolved` (ghi chú **bắt buộc**, 5–1000 ký tự; đặt `resolvedAt`, `resolutionNote`), `new/received/in_progress→rejected` (ghi chú bắt buộc), `resolved→in_progress` (ghi chú bắt buộc; xóa `resolvedAt`). Cặp khác ⇒ 409 `INVALID_TRANSITION` kèm danh sách `allowed`; thiếu ghi chú ⇒ 422; mỗi lần chuyển **thêm một phần tử** vào `statusHistory`; chuyển `new→received` gán `assigneeId`.
6. **NÊN** ghi chuyển trạng thái bằng **một thao tác cập nhật có điều kiện** theo trạng thái hiện tại (so sánh-và-đặt) để hai cán bộ bấm cùng lúc không chuyển trùng (**T**).
7. **RP6** `GET /staff/reports` (O, A): mặc định `status = new,received,in_progress`, sắp `dueAt` tăng dần; lọc `area`, `category`, `overdue`, `q`; kèm thông tin liên hệ người gửi.
8. Test BT20–BT29 ([21 §12.3], nhóm S3): mọi cặp trạng thái (hợp lệ và không), quyền theo vai và theo chủ, 422 khi thiếu ghi chú, hai lệnh chuyển đồng thời (BT28).

**Kiểm "xong"**

```bash
npm run test:api -- reports-write
# kịch bản tay: citizen tạo → officer RP5 received → in_progress → resolved (có note) → admin mở lại → kiểm statusHistory có 4 phần tử
```

**Bẫy:** cho công dân sửa nội dung sau khi cán bộ đã tiếp nhận làm lịch sử xử lý mất ý nghĩa ⇒ khóa từ `received` trở đi; trả lại thông tin liên hệ người gửi **chỉ** ở RP6 (cán bộ), không ở RP2 hay RP7 công khai.

#### 8.2.11 B10. Truy vấn, tương tác, thống kê

**Chủ:** TV4 · **Tuần, cổng:** tuần 1 làm RP7 (G-A); tuần 2 làm CM, VT (G-B); tuần 3 làm RP8 (G-C); tuần 4 làm ST (G-D) · **Đầu vào:** B4, B5, B9 (mô hình `Report`) · **Đọc trước:** [21 §6.2], [21 §5.8] (chỉ mục), [21 §5.9]

**Việc làm**

1. **RP7** `GET /reports` (khách): lọc `q`, `status` (một hoặc nhiều), `category`, `area`, `from`, `to`; `sort` trong (`createdAt`, `voteCount`, `dueAt`); `q` tìm "chứa" bằng biểu thức chính quy **đã thoát ký tự**; trả danh sách tóm tắt kèm `meta`. Dùng `populate` một lần cho khu vực và loại.
2. **RP8** `GET /users/me/reports`: lịch sử của tôi, lọc `status`, phân trang.
3. **CM1** `GET /reports/:id/comments` (mặc định 20, tối đa 50, cũ trước); **CM2** thêm (+1 `commentCount`; giới hạn 30 mỗi 3600 s theo người dùng); **CM3** sửa (tác giả, đặt `editedAt`); **CM4** xóa (tác giả, O, A; −1 `commentCount`).
4. **VT1** `PUT /reports/:id/vote`: **idempotent** (lặp lại không đổi số đếm), 200 `{ voteCount, hasVoted: true }`; phản ánh của chính mình ⇒ 403 `FORBIDDEN`. **VT2** `DELETE /reports/:id/vote`: 200 `{ voteCount, hasVoted: false }`, lặp lại vẫn 200. Chỉ mục duy nhất `reportId` + `userId` chặn bình chọn đôi.
5. **ST1–ST4** `GET /stats/overview`, `/by-category`, `/by-area`, `/timeseries`: dùng aggregation; ST4 trả **đủ mọi ngày** (ngày trống là 0) theo múi giờ `Asia/Ho_Chi_Minh`, `days` từ 7 đến 90 (mặc định 30).
6. Cập nhật số đếm phi chuẩn hóa **cùng thao tác ghi**; lệch thì `npm run db:recount`.
7. Kiểm kế hoạch truy vấn của RP7 bằng `explain` trên dữ liệu seed: phải dùng chỉ mục ở [21 §5.8] (**T**).
8. Test BT30–BT41 và BT47 ([21 §12.3], nhóm S4): phân trang, lọc, tìm kiếm theo nghĩa đen, sắp xếp ổn định, bình luận, bình chọn song song, thống kê và múi giờ.

**Kiểm "xong"**

```bash
curl -s "http://localhost:4200/api/v1/reports?status=new&limit=5&sort=-voteCount" | head -c 400
curl -s "http://localhost:4200/api/v1/stats/timeseries?days=7"                     # 7 phần tử
npm run test:api -- engage reports-query stats
```

**Bẫy:** bình chọn hai lần song song có thể vượt qua kiểm tra "đã bình chọn chưa" nếu chỉ kiểm bằng truy vấn đọc ⇒ dựa vào **chỉ mục duy nhất** và xử lý lỗi trùng khóa như thành công; `skip` lớn chậm nên giữ `page × limit ≤ 10 000`.

#### 8.2.12 B11. Cứng hóa bảo mật

**Chủ:** TV1 (cả nhóm rà chéo) · **Tuần, cổng:** tuần 3 (G-C) làm giới hạn tốc độ, tuần 5 (G-E) rà soát · **Đầu vào:** B6 đến B10 · **Đọc trước:** [21 §7.3] đến [21 §7.6]

**Việc làm**

1. `helmet` mặc định cộng `Cross-Origin-Resource-Policy: cross-origin`; `Cache-Control: no-store` cho `/auth`, `/users`, `/staff`, `no-cache` cho GET công khai.
2. **CORS** danh sách trắng `BTL_CORS_ORIGINS`, so khớp **chính xác**, không `*`; phương thức `GET, POST, PUT, PATCH, DELETE, OPTIONS`; tiêu đề cho phép `Authorization`, `Content-Type`, `X-Request-Id`; lộ ra `X-Request-Id`, `Retry-After`, `Location`, `RateLimit`; `credentials` tắt; preflight lưu 600 s; nguồn lạ **không** gây 500.
3. **Giới hạn tốc độ** 6 nhóm (bảng ở [21 §7.5]): toàn cục 300 mỗi 900 s theo IP; AU2 10 mỗi 900 s theo IP và băm email; AU1 5 mỗi 3600 s; AU3 30 mỗi 900 s; CM2 30 mỗi 3600 s theo người dùng; RP1 20 mỗi 3600 s theo người dùng. Bật `standardHeaders`, tắt `legacyHeaders`; vượt ⇒ 429 `RATE_LIMITED` kèm `Retry-After`. Đặt `BTL_TRUST_PROXY` đúng số lớp proxy.
4. Giới hạn thân `BTL_BODY_LIMIT_KB` (413) và kiểm `Content-Type` (415) ở vị trí (6)–(7) của chuỗi middleware (BT45); đầu vào dạng toán tử Mongo như `{ "$gt": "" }` bị 422 (BT44); không có tuyến nào nhận URL để máy chủ tải về (BT43).
5. Đối chiếu từng dòng **OWASP API Security Top 10 (2023)** ở [21 §7.4] và ghi bằng chứng vào báo cáo.
6. `npm run check:secrets` (danh sách kiểm 1–4 của [21 §9.5]); bật `gitleaks` trong CI; **quét toàn bộ lịch sử** 2 ngày trước hạn.
7. Trang tĩnh: bộ tiêu đề CSP, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy` ở nginx và `public/_headers` (bảng ở [21 §7.5]).

**Kiểm "xong"**

```bash
curl -sI http://localhost:4200/api/v1/areas | grep -i -E 'x-content-type-options|cross-origin-resource-policy|x-request-id|ratelimit'
for i in $(seq 1 12); do curl -s -o /dev/null -w "%{http_code} " -X POST http://localhost:4200/api/v1/auth/login \
  -H 'Content-Type: application/json' -d '{"email":"x@y.z","password":"sai-mat-khau-1"}'; done; echo
npm run check:secrets
```

Kết quả mong đợi: mười mã `401` rồi hai mã `429` (hạn mức AU2 là 10 mỗi 900 s; chạy lại ngay thì cả 12 lần đều `429` cho đến hết cửa sổ); tiêu đề bảo mật có mặt; quét bí mật sạch (BT46, BT48, BT62).

**Bẫy:** sau proxy mà không bật `trust proxy` thì mọi người dùng chung một IP và bị khóa cùng lúc; ngược lại bật sai số lớp cho phép giả mạo `X-Forwarded-For` để né giới hạn (§8.6 hàng 9).

#### 8.2.13 B12. Test, Compose, CI, deploy, hoàn thiện

**Chủ:** cả nhóm, TV1 điều phối · **Tuần, cổng:** tuần 4 (G-D: kiểm khói trên bản deploy), tuần 5 (G-E: BT01–BT65 đạt), tuần 6 (G-F: gói nộp) · **Đầu vào:** B6 đến B11 · **Đọc trước:** §9.1, §7.2, §7.1

**Việc làm**

1. **Test API với MongoDB thật**: đặt `BTL_TEST_MONGO_URI`; tên CSDL **phải** kết thúc `_test` (nếu không bộ test từ chối chạy); mỗi test tự dựng dữ liệu, không phụ thuộc thứ tự; hệ số bcrypt 4. Thực hiện theo bảng ở [21 §12.3]: BT01–BT49 (API, MongoDB thật), BT50–BT56 (giao diện, Vitest), BT58–BT60 (E2E, Playwright), BT63–BT64 (đồng bộ danh mục API và giới hạn, mỗi test một phía); bốn kiểm **tay** là BT57 (responsive), BT61 (kiểm khói sau deploy), BT62 (quét bí mật), BT65 (README từ bản sao sạch).
2. **CI** `.github/workflows/btl-ci.yml`: 6 công việc `static`, `test-api` (dịch vụ phụ `mongo:8.0`), `test-web`, `build`, `secret-scan` (chặn merge), `e2e` (chỉ báo ở MVP) ([21 §9.7]).
3. **Docker**: hoàn thiện `compose.btl.yaml` đủ 4 dịch vụ `btl-mongo`, `btl-api`, `btl-web`, `btl-seed` và hai Dockerfile ([21 §9.3]); API chạy người dùng `node`, `read_only: true`, `cap_drop: [ALL]`, `no-new-privileges`; giao diện dùng nginx không đặc quyền.
4. **Deploy** theo 8 bước ở [21 §10.3]: Atlas (người dùng `btl_app` chỉ `readWrite` trên `hcos_btl`) → nạp seed **từ máy cá nhân** → Render (API) → biến môi trường (`BTL_JWT_SECRET` **mới**) → Netlify (giao diện) → khép vòng CORS → **kiểm khói BT61** → ghi địa chỉ vào README.
5. **Tài liệu**: README đủ 12 mục (mục 8 phân công **khớp** `git shortlog`); `docs/API.md` (bảng 40 điểm cuối), `docs/limits.json`; ảnh chụp 18 trạng thái responsive; chương báo cáo.
6. **Đóng băng tính năng** 5 ngày trước hạn: chỉ sửa lỗi; tập demo hai lần; tập vấn đáp và **bài sửa trực tiếp** (thêm một trường xuyên giao diện, API, CSDL trong 15 phút); quét bí mật toàn lịch sử; nộp.

**Kiểm "xong"**

```bash
npm ci && npm run lint && npm run typecheck && npm test              # xanh
npm run compose:up && curl -fsS http://127.0.0.1:4200/readyz          # bản dựng Compose khỏe
curl -fsS https://<api>.onrender.com/healthz && curl -fsS https://<api>.onrender.com/readyz   # bản deploy (đánh thức trước ~1 phút)
```

Kết quả mong đợi: người **không** viết README chạy theo README từ bản sao sạch và đăng nhập được (AC10, BT65); kiểm khói BT61 đạt cả tám việc; quét bí mật sạch (BT62).

**Bẫy:** Render miễn phí ngủ sau 15 phút, mở `/healthz` trước buổi demo 10 phút; Atlas M0 tự tạm dừng sau 30 ngày không hoạt động, vào bấm tiếp tục trước hạn nộp một tuần ([21 §10.4]).

### 8.3 [B] Tổ chức nhóm, hợp đồng giữa lát cắt, kế hoạch sáu tuần, quy tắc Git, vùng ghi (nguồn [21 §11])

#### 8.3.1 Nhóm 4 người · [21 §11.1]

Cách ước lượng giờ (**U**): mỗi điểm cuối khoảng 1,5 giờ (API, kiểm schema, test); mỗi màn hình khoảng 5 giờ (giao diện, bốn trạng thái, test thành phần); cộng phần hạ tầng riêng của lát cắt. Sức chứa giả định: 4 người × 6 tuần × 10 giờ mỗi tuần = 240 giờ; khối lượng ở bảng khoảng 204 giờ, dự phòng khoảng 15%.

| # | Thành viên | Lát cắt | Cách tính giờ | Giờ | Sản phẩm chính | Phụ thuộc người khác |
|---|---|---|---|---|---|---|
| 1 | TV1 (trưởng nhóm) | S1 Tài khoản và bảo mật | 12 điểm cuối × 1,5 = 18; 4 màn hình × 5 = 20; hạ tầng bảo mật chung 14; triển khai 10 | 62 | xác thực JWT, phân quyền, quản trị người dùng, deploy, CI | cấp `requireAuth`, `requireRole`, `AuthContext` cho mọi người trong **3 ngày đầu tuần 1** |
| 2 | TV2 | S2 Danh mục và dữ liệu mẫu | 8 điểm cuối × 1,5 = 12; M10 là 8; seed, lệnh `db:*`, `docs/API.md` là 12; bộ thành phần giao diện, bố cục là 12 | 44 | CRUD danh mục, dữ liệu mẫu, tài liệu API, UI kit | cấp UI kit, `useFormState`, mô hình `Area`, `Category`, seed trong **tuần 1** |
| 3 | TV3 | S3 Phản ánh và xử lý | 6 điểm cuối × 1,5 = 9; M4 (phần của S3) 5, M5 10, M7 6; máy trạng thái 10; test 6 | 46 | CRUD phản ánh, luồng trạng thái, nháp Redux, hộp thư | cấp mô hình `Report` cho TV4 trong **tuần 1** |
| 4 | TV4 | S4 Tương tác, tìm kiếm, thống kê | 13 điểm cuối × 1,5 ≈ 20; M3 8; M8 8; giao diện bình luận và bình chọn 8; tổng hợp (aggregation) 8 | 52 | danh sách có lọc và phân trang, bình luận, bình chọn, thống kê | đọc `Report` (TV3), danh mục (TV2), xác thực (TV1) |

#### 8.3.2 Nhóm 3 người · [21 §11.2]

TV4 không có: phần của TV4 chia cho TV2 và TV3 như đề bài yêu cầu ([21 §2.2] hàng 7).

| # | Thành viên | Lát cắt | Thêm từ S4 | Giờ (**U**) | CRUD chứng minh |
|---|---|---|---|---|---|
| 1 | TV1 (trưởng nhóm) | S1 | không | 62 | người dùng (US2, US4, US5) |
| 2 | TV2 | S2 | **S4b**: RP7, ST1–ST4, M3, M8 (1,5 × 5 + 8 + 8 + 8 ≈ 32) | 76 | khu vực, loại sự cố (AR2–AR4, CT2–CT4) |
| 3 | TV3 | S3 | **S4a**: CM1–CM4, VT1–VT2, RP8, bảng bình luận, nút bình chọn, tab lịch sử (1,5 × 7 + 8 ≈ 20) | 66 | phản ánh (RP1, RP3, RP4) và bình luận (CM2–CM4) |

Sức chứa 3 người × 6 tuần × 10 giờ = 180 giờ, thấp hơn khối lượng 204 giờ khoảng 24 giờ. Bù bằng **cắt giảm theo thứ tự** sau (mỗi bước ghi số giờ tiết kiệm, **U**); cắt từ trên xuống cho đến khi vừa:

| # | Cắt | Giờ tiết kiệm | Hệ quả |
|---|---|---|---|
| 1 | ST4 (đường theo ngày) và `LineChart` | 5,5 | M8 còn thẻ tổng quan và cột theo loại, khu vực |
| 2 | ST3 (theo khu vực) | 3,5 | giữ ST2 |
| 3 | CM3 (sửa bình luận) | 2,5 | bình luận chỉ thêm và xóa |
| 4 | US3 (xem chi tiết người dùng) | 2,5 | M9 dùng dữ liệu của danh sách |
| 5 | tham số `overdue` của RP6 | 2 | hộp thư vẫn xếp theo `dueAt` |
| 6 | cập nhật lạc quan của bình chọn | 3 | bình chọn đợi phản hồi rồi mới đổi số |
| 7 | công việc E2E trong CI | 3 | chỉ chạy E2E bằng tay trước buổi bảo vệ |
| 8 | đơn giản hóa M8 thành bảng số | 3 | không vẽ biểu đồ |

Các mục **không được cắt** vì là điều khoản bắt buộc của đề: màn hình tối thiểu 6, responsive, Context và Redux Toolkit, REST đúng mã trạng thái, middleware lỗi, 3 collection có quan hệ, README, Git đều.

#### 8.3.3 Hợp đồng giữa các lát cắt · [21 §11.3]

| # | Hợp đồng | Chủ | Người dùng | Hạn | Cách chốt |
|---|---|---|---|---|---|
| 1 | `docs/API.md` (bảng [21 §6.4]) và `docs/limits.json` ([21 §5]) | TV2 | tất cả | cuối tuần 0 | một PR do cả nhóm duyệt; sau đó sửa phải qua PR |
| 2 | `requireAuth`, `requireRole`, `AuthContext`, `tokenStore`, `baseQuery` | TV1 | tất cả | ngày 3 của tuần 1 | PR nhỏ đầu tiên; trước đó người khác dùng bản test (`signTestToken` trong thư mục test, **cấm** có đường tắt bỏ qua xác thực trong mã chạy thật) |
| 3 | mô hình `Area`, `Category` và seed | TV2 | TV3, TV4 | ngày 3 của tuần 1 | PR |
| 4 | mô hình `Report` | TV3 | TV4 | ngày 3 của tuần 1 | PR |
| 5 | UI kit (`Button`, `Input`, `Select`, `Modal`, `Toast`, `Pagination`, `Skeleton`, `EmptyState`, `ErrorState`), `useFormState`, bố cục | TV2 | tất cả | cuối tuần 1 | PR; Storybook **không** cần |
| 6 | bảng mã lỗi ([21 §6.3]) và `shared/errors` | TV1 | tất cả | cuối tuần 1 | PR |

Quy tắc: ai cần một thay đổi ở tệp của người khác thì mở **yêu cầu** (issue hoặc PR nháp) cho chủ, không sửa thẳng.

#### 8.3.4 Kế hoạch sáu tuần · [21 §11.4]

Lùi từ ngày bảo vệ (chưa biết: [21 §2.5] hàng 5). Nếu có ít hơn sáu tuần thì giữ cổng nghiệm thu và nén các bước giữa.

| # | Tuần | Mục tiêu | Cổng nghiệm thu cuối tuần |
|---|---|---|---|
| 1 | 0 (trước khi viết mã) | chốt đề tài với giảng viên ([21 §2.5] hàng 1, 2); tạo kho, `.gitignore`, README khung, `package.json` workspaces; thống nhất [21 §5], [21 §6] thành `docs/API.md` và `docs/limits.json`; ghi phân công vào README | kho có commit đầu tiên của **cả** nhóm; `.env` bị bỏ qua |
| 2 | 1 | khung API và giao diện; S1: AU1–AU5 và bộ canh; S2: mô hình, seed, API danh mục, UI kit; S3: mô hình `Report`, RP1, RP2; S4: RP7 và M3 khung | **G-A**: `npm run dev` chạy; đăng nhập bằng tài khoản seed; M3 hiện dữ liệu seed |
| 3 | 2 | S1: quản trị người dùng, hồ sơ; S2: M10; S3: RP3–RP5, M5, M4; S4: API bình luận, bình chọn | **G-B**: đăng ký, tạo phản ánh, thấy trong danh sách |
| 4 | 3 | S3: hộp thư M7; S4: giao diện bình luận, bình chọn, RP8; S1: xoay vòng refresh, giới hạn tốc độ, đổi mật khẩu | **G-C (giữa kỳ)**: đủ mục 1–4 của đề chạy cục bộ; demo nội bộ; mỗi người ≥ 9 commit |
| 5 | 4 | S4: thống kê M8; S1: deploy lần đầu (Atlas, Render, Netlify); cả nhóm: test API, responsive lần 1 | **G-D**: bản deploy chạy kiểm khói BT61 |
| 6 | 5 | cứng hóa: danh sách bảo mật [21 §7], E2E, README, nháp báo cáo, ảnh chụp, bài tập sửa trực tiếp ([21 §11.5] hàng 12) | **G-E**: mọi test BT01–BT65 đạt hoặc có lý do ghi rõ |
| 7 | 6 | **đóng băng tính năng** 5 ngày trước hạn; chỉ sửa lỗi; tập demo hai lần; quét bí mật toàn lịch sử; nộp | **G-F**: gói nộp đủ ([21 §13.5]) |

#### 8.3.5 Quy tắc Git, PR, AI · [21 §11.5]

| # | Quy tắc | Chi tiết |
|---|---|---|
| 1 | nhánh `main` | được bảo vệ: **không** đẩy thẳng; mọi thay đổi qua PR có ít nhất một người duyệt **khác** chủ PR; CI xanh mới được merge |
| 2 | tên nhánh | `feat/<lát cắt>-<mô tả ngắn>` (ví dụ `feat/s2-areas-crud`), `fix/…`, `docs/…` |
| 3 | thông điệp commit | Conventional Commits, **viết tiếng Anh** theo STD-97 để khớp City OS khi hợp nhất: `feat(s2): add delete-area endpoint`; mỗi commit nhỏ và một ý; mô tả PR và ghi chú vấn đáp viết tiếng Việt (đổi sang tiếng Việt nếu giảng viên yêu cầu) |
| 4 | **tác giả commit là chủ lát cắt** | mỗi người đặt `user.name` và `user.email` đúng tài khoản GitHub của mình; không commit thay người khác; làm đôi thì thêm dòng `Co-authored-by` |
| 5 | nhịp commit | mỗi thành viên ít nhất 3 commit mỗi tuần, rải trên các ngày khác nhau (**U**); không dồn vào ngày cuối |
| 6 | mẫu PR | các mục: Mô tả; Lát cắt; Điểm cuối hoặc màn hình; Cách kiểm; **Ghi chú vấn đáp** (năm dòng chủ lát cắt tự giải thích thay đổi); Đã chạy lint và test; Có dùng AI không (có hoặc không, phần nào) |
| 7 | README mục 8 | cập nhật khi đổi người làm; phải khớp `git shortlog -sn` theo thư mục của lát cắt ([21 §11.6]) |
| 8 | không đưa vào Git | `node_modules`, `dist`, `.env`, bản sao lưu, dữ liệu thật |
| 9 | lịch sử | **không** `git push --force` lên `main`; chỉ sửa lịch sử trên nhánh cá nhân chưa ai dùng |
| 10 | xung đột | người mở PR sau tự `rebase`; không sửa tệp của lát cắt khác khi chưa báo chủ |
| 11 | AI hỗ trợ | (a) chỉ khi giảng viên cho phép ([21 §2.5] hàng 2); (b) chủ lát cắt **đọc và hiểu mọi dòng** trước khi commit; (c) ghi `Assisted-by: <tên công cụ>` ở thân commit hoặc PR (quy ước nhóm, **U**) và một dòng vào `docs/ai-log.md` (ngày, mục đích, phần mã); (d) không dán bí mật hay dữ liệu cá nhân vào công cụ AI; (e) không nộp mã mình không giải thích được |
| 12 | **bài tập sửa trực tiếp** | ở tuần 5 và 6, mỗi người tập thêm **một trường mới** (ví dụ `priority` cho phản ánh, hoặc `website` cho khu vực) xuyên giao diện, API, CSDL trong 15 phút mà không xem tài liệu; giảng viên có thể yêu cầu sửa mã trực tiếp khi vấn đáp (**U**) |
| 13 | lỡ làm lộ bí mật | quy trình ở [21 §7.6] hàng 6; báo trưởng nhóm ngay |

#### 8.3.6 Vùng ghi · [21 §11.6]

Một thư mục có **đúng một** chủ; người khác sửa phải qua PR do chủ duyệt. Cột "Nhóm 3 người" cho biết chủ khi TV4 vắng.

| # | Đường dẫn | Nhóm 4 người | Nhóm 3 người |
|---|---|---|---|
| 1 | `services/btl-api/src/modules/auth`, `modules/users`, `src/shared/errors`, `shared/validate`, `shared/auth`, `shared/rbac`, `shared/logger` | TV1 | TV1 |
| 2 | `apps/btl-web/src/app/**`, `features/auth`, `features/profile`, `features/admin-users` | TV1 | TV1 |
| 3 | `compose.btl.yaml`, `infra/btl/**`, `.github/**`, tài liệu triển khai | TV1 | TV1 |
| 4 | `services/btl-api/src/modules/catalog`, `shared/pagination`, `shared/normalize`, `shared/limits`, `scripts/**` | TV2 | TV2 |
| 5 | `docs/API.md`, `docs/limits.json`, `apps/btl-web/src/shared/**`, `features/catalog` | TV2 | TV2 |
| 6 | `services/btl-api/src/modules/reports-write`, `features/reports`, `features/staff` | TV3 | TV3 |
| 7 | `modules/engage`, `features/engage`, `features/history` | TV4 | TV3 |
| 8 | `modules/reports-query`, `modules/stats`, `features/explore`, `features/stats` | TV4 | TV2 |
| 9 | `README.md` | TV1 giữ khung; mỗi người viết mục của mình | như nhóm 4 |
| 10 | `docs/report/**` | mỗi người viết chương của lát cắt mình ([21 §13.1]); TV1 ghép | như nhóm 4 |


### 8.4 [C] Lộ trình dựng City OS: pha P0…P13 và cổng G0…G5 (nguồn [PLAN §3])

#### 8.4.1 Pha P0…P13 · [PLAN §3.1]

Tầng (Tier): T0 = Web OS shell và elevator có sẵn (ADR-039); T1 = lõi (P1…P9); T2 = lưới điện, ngập đầy đủ, không khí, đồng hóa dữ liệu, MPC (P10, tùy chọn); T2-SP = gói ngành (P11…P13); T3 **không xây** (ADR-034).

| Pha | Tên | Tầng | Mục tiêu một câu | Module chính | REQ chính | Vào khi | Ra bằng |
|---|---|---|---|---|---|---|---|
| P0 | Khởi động và đo đạc | – | chốt phiên bản, đo máy tham chiếu, kiểm giấy phép | – | REQ-N-10, REQ-N-02 | bộ đặc tả 01…14 được R-HUM duyệt | danh sách kiểm P0 ([PLAN §4.2]) đóng; EV mới ghi ở [14] |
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

#### 8.4.2 Cổng G0…G5 · [PLAN §3.2]

Mỗi cổng là một **hàng rào cứng** (AP-04): task của pha sau cổng **không** chuyển sang READY cho tới khi cổng PASS. Điều kiện đo trên máy tham chiếu (ASM-10, **U** — chốt ở P0-DEV-02) bằng CI trên nhánh tích hợp; "PASS" ghi vào `docs/gates/<G>.md` kèm băm commit.

| Cổng | Tên | Điều kiện (tất cả phải đúng) | Bằng chứng | Người ký | Nếu trượt |
|---|---|---|---|---|---|
| G0 | Nền tảng sẵn sàng | (1) `compose up` đưa mọi service lên *healthy* từ trạng thái sạch trong ≤ 180 s (**U**, đo ở P0-DEV-02); (2) đăng ký, đăng nhập, làm mới, đăng xuất, RBAC bốn vai; (3) hợp đồng sinh từ `packages/contracts` và kiểm tương thích; (4) CI xanh gồm bốn lint cốt lõi, kiểm kiểu, kiểm thử, quét phụ thuộc và secret, kiểm pin; (5) mọi service có `/metrics`, `trace_id` xuyên API → bus → sim; (6) tác vụ nền MEM-01, GRAPH-01, CTX-01, VAL-01 DONE | TST-INT-10, TST-SEC-01, TST-SEC-02, TST-CON-01…06, TST-SEC-05, TST-SEC-06, TST-DOC-04, TST-PERF-09, TST-DOC-01…03 | C-VER (tự động) rồi R-HUM | quay lại P1; **không** mở P2 |
| G1 | Vòng RE:ACT đầu–cuối và replay tất định | (1) kịch bản → run → KPI → báo cáo trên vùng thí điểm không có can thiệp thủ công; (2) cùng version triple ⇒ kết quả **bit-đúng** giữa hai lần chạy và sau rollback; (3) INV-01…14 pass mọi bước; (4) golden test được ghi; (5) API độ trễ và thông lượng đạt ngân sách (**U** đến BM-API-01) | TST-E2E-01…04, TST-DET-01…05, TST-INV-01…14, TST-GOLD-01…04, TST-PERF-02…05, TST-INT-06 | C-VER rồi R-HUM | sửa ở P2…P4; **không** mở P5, P6, P8 |
| G2 | Tier-1 đã hiệu chuẩn | (1) GEH < 5 trên ≥ 85 % liên kết của tập hiệu chuẩn (ngưỡng theo [01 §2.2]); (2) ngập: đối chiếu điểm ngập và cảm biến trong dải sai số ở [09]; (3) hội tụ và MMS đạt bậc kỳ vọng; (4) mọi màn kết quả hiện bất định và miền hợp lệ, không có "100 %" (NB-04); (5) hiệu chuẩn có tập kiểm tách rời tập hiệu chuẩn | TST-VAL-01…03, TST-VAL-05, TST-CONV-01…04, TST-MMS-01…10, TST-E2E-08 | C-VER rồi R-HUM | sửa ở P5, P6; **không** mở P7, P10, P11 |
| G3 | AI an toàn để bật | (1) shield chặn 100 % hành động ngoài tập an toàn trong bộ ca thử đối kháng; (2) timeout Cortex ⇒ rơi về chính sách tất định, không dừng bước; (3) ablation: Cortex không tệ hơn baseline bandit và không vi phạm sàn dịch vụ; (4) LLM chỉ ngoài vòng điều khiển, đầu ra LLM là dữ liệu không tin cậy qua validator; (5) mặc định tự chủ = `suggest` | TST-AI-01…09 (TST-AI-08 ở hồ sơ Tier-1, bản đa ngành ở P13; TST-AI-09 là N/A có EV nếu bộ mã hóa bị gỡ theo ADR-022), TST-UNIT-15, TST-VAL-07 | C-VER rồi R-HUM | sửa ở P7; Cortex giữ `off` hoặc `suggest` |
| G4 | Living Lab (người dùng thật, kiểm định thật) | (1) có ý kiến pháp lý có thẩm quyền (ASM-21) và DPIA nộp đúng hạn; (2) citizen report đạt tối thiểu dữ liệu, đồng ý, TTL; (3) kiểm thử bảo mật đầy đủ ASVS L2 (REQ-N-06); (4) kế hoạch kiểm định với dữ liệu thật đã duyệt; (5) vận hành: sao lưu, khôi phục, cảnh báo | TST-E2E-06, TST-SEC-01…09, TST-INT-11 | R-HUM (sau R-REV) | không mở cho người dùng thật |
| G5 | Đa ngành | (1) INV-15…20 pass; (2) INV-20 kiểm khi nạp đồ thị phụ thuộc: cạnh cùng bước là DAG, không có chu trình thiết yếu không nguồn khởi động; (3) mọi gói ngành có TST của gói pass; (4) kết quả STRESS luôn gắn nhãn **không phải dự báo** (ADR-047); (5) kết quả lỗ hổng chỉ ROLE-PLANNER trở lên (ADR-050); (6) KPI-16…25 tính và hiện bất định; (7) mọi mục U mức "Block" của [20 §11] đã đóng hoặc hạ xuống Watch có lý do | TST-INV-15…20, TST-SPF-01…06, TST-HAZ-01…06, TST-VUL-01…04, TST-GOLD-05, TST của WTR, TEL, HLT, ECO, SUP, EMG, STR | C-VER rồi R-HUM | sửa ở P11…P13; gói ngành giữ cờ "thử nghiệm" |

#### 8.4.3 Đồ thị phụ thuộc pha và đường găng · [PLAN §3.3]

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
| Song song được | P5 và P8 song song P6 sau G1; P10 song song P7 sau G2; trong một pha: các làn ở [PLAN §4]…[PLAN §16] |
| Không song song | P7 trước G2; bất kỳ task T2 hay T2-SP trước G2 (AP-04); P9 trước G3 |
| Thứ tự trong P11 | SPF (khung) → HAZ → VUL → (PWR-X, WTR, TEL song song) |

#### 8.4.4 Quy tắc chuyển pha · [PLAN §3.4]

| # | Quy tắc |
|---|---|
| 1 | Pha mở khi cổng vào PASS và mọi task "Ra bằng" của pha trước DONE; R-INT ghi `docs/gates/<pha>.md` |
| 2 | Task của pha sau CÓ THỂ nhận sớm **chỉ khi** thuộc làn không phụ thuộc đầu ra chưa DONE và không vượt tầng (R-INT quyết, ghi lý do) |
| 3 | Gói ngành **không** thay đổi hợp đồng của lõi T1: mọi thay đổi lõi đi qua change request và chạy lại G1…G2 phần bị ảnh hưởng |
| 4 | Mọi sai khác giữa kế hoạch và thực tế (trễ, tách task, đổi cỡ) ghi vào [PLAN §17] (nhật ký thay đổi) chứ không sửa lặng lẽ |


### 8.5 [C] Chi tiết các bước C0…C4

City OS dựng theo **năm chặng** C0…C4, mỗi chặng gom một số pha của PLAN và kết thúc ở một cổng cứng (task của pha sau cổng **không** bắt đầu khi cổng chưa PASS; [PLAN §3.2]). Chặng nào cũng chạy theo vòng: nhận task → đọc tài liệu sở hữu → viết test trước → hiện thực → CI → ghi `docs/gates/<cổng>.md`.

| # | Chặng | Pha PLAN | Việc backend chính | Cổng ra | Nơi đọc |
|---|---|---|---|---|---|
| 1 | C0 Khởi động và đo đạc | P0 | chốt phiên bản trong [03 §1]; đo máy tham chiếu (ASM-10); kiểm giấy phép; dựng kho theo bố cục (§7.3) | danh sách kiểm P0 đóng | [PLAN §4] |
| 2 | C1 Nền tảng | P1 | `compose up` lên mọi service khỏe; xác thực và RBAC 4 vai; bus Redis Streams và outbox; MySQL và MongoDB theo lược đồ; ingest; CI (lint, kiểu, test, quét phụ thuộc và bí mật, kiểm pin); `/metrics` và `trace_id` xuyên suốt | **G0** | [PLAN §5]; §7.5, §4.3, §3.8, §6.3 |
| 3 | C2 Lõi mô phỏng và vòng RE:ACT | P2, P3, P4 | `svc-sim`: World State, đồng hồ, mạng đường, nhu cầu, CTM, phân bổ, tín hiệu, cổng bất biến (INV-01…05) → mưa và ngập → kịch bản, can thiệp, KPI, báo cáo, thời gian thực; replay **bit-đúng** | **G1** | [PLAN §6]…[PLAN §8]; §3.6, §3.5, [01 §3] |
| 4 | C3 Tính chất AI và kiểm định | P5, P6, P7 (P8 là giao diện 3D, ngoài phạm vi backend) | ensemble, tối ưu, trò chơi (UE vs SO); vi mô, dân số, metro, hiệu chuẩn (GEH < 5 trên ≥ 85 % liên kết); Cortex và LLM adapter trong tập hành động an toàn | **G2**, rồi **G3** | [PLAN §9]…[PLAN §11]; §3.9 |
| 5 | C4 Living Lab và đa ngành | P9, P10 (tùy chọn), P11, P12, P13 | phản ánh công dân với DPIA và ý kiến pháp lý (nối với tầng B qua §3.14); Tier-2; khung gói ngành, hiểm họa, tổn thương; gói xã hội, kinh tế; stress và black swan | **G4**, rồi **G5** | [PLAN §12]…[PLAN §16]; §3.10 |

Quy tắc điều phối: đường găng P0 → P1 → G0 → P2 → P3 → P4 → G1 → P6 → G2 → P7 → G3 → P9 → G4; P5 song song P6 sau G1; P7 **không** trước G2; P9 **không** trước G3; gói ngành **không** đổi hợp đồng lõi ([PLAN §3.3], [PLAN §3.4]).

#### 8.5.1 Danh mục việc của C0 và C1 (nguyên văn PLAN)


Mục tiêu: biến mọi giả định "đo ở P0" thành số liệu có nhãn **C**, dựng khung repo và CI trống nhưng chạy được. Không có mã nghiệp vụ.

**Bảng task P0** · [PLAN §4.1]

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



Mục tiêu: một lệnh dựng được toàn bộ nền (API, ingest, sim rỗng, UI shell, CSDL, bus, quan sát), có xác thực, hợp đồng và bốn tác vụ nền cho AI-agent (MEM-01, GRAPH-01, CTX-01, VAL-01). Chưa có mô phỏng nghiệp vụ.

**Bảng task P1** · [PLAN §5.1]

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
| P1-QA-03 | Đóng G0: chạy bộ kiểm G0 ([PLAN §3.2]) trên nhánh tích hợp và ghi `docs/gates/G0.md` với băm commit | R-QA | mọi task P1 và nền | [PLAN §3.2] | mọi điều kiện của G0 | AP-04 | S |

**Làn song song và thứ tự** · [PLAN §5.2]

| Làn | Thứ tự | Vùng ghi |
|---|---|---|
| A. Hạ tầng | P1-DEV-01 → (P1-DB-01…04, P1-BUS-01) → P1-OBS-01 | `infra/**`, `services/*/migrations/**` |
| B. Backend | P1-API-01 → P1-AUT-02 → P1-AUT-03 → P1-API-02 → P1-ING-01 → (P1-ING-02, P1-ING-03) | `services/svc-api/**`, `services/svc-ingest/**` |
| C. Mô phỏng | P1-SIM-01 → P1-SIM-02 | `services/svc-sim/sim/{dset}/**`, khung `svc-sim` |
| D. UI | (P1-UI-01, P1-UI-02) → P1-UI-03 → P1-UI-04 | `apps/**` |
| E. Agent nền | MEM-01 và GRAPH-01 → CTX-01 → VAL-01; P1-DOC-01 song song | `tools/agent/**`, `docs/spec/**` |
| F. Bảo mật và kiểm thử | P1-SEC-01, P1-SEC-02, P1-QA-01, P1-QA-02 → P1-QA-03 | `tools/security/**`, `**/tests/**` |


### 8.6 [B] Bẫy đã biết khi dựng tầng B (đọc trước khi viết mã) (nguồn [21 §9.8])

| # | Bẫy | Cách tránh |
|---|---|---|
| 1 | Express 5: `req.query` chỉ đọc; ký tự đại diện `*` phải có tên | lưu kết quả kiểm ở `res.locals.input`; viết `/*tên` (**T**) |
| 2 | API ESM: `import` tương đối thiếu `.js` thì chạy lỗi | luôn có đuôi `.js`; bật quy tắc ESLint kiểm |
| 3 | React Router 8: gói `react-router-dom` đã bị loại | nhập từ `react-router` và `react-router/dom` ([03 §1.3] hàng 5) |
| 4 | Vite chỉ lộ biến có tiền tố `VITE_` ra trình duyệt | không đặt bí mật ở biến `VITE_*` |
| 5 | CORS: yêu cầu có `Authorization` luôn kích hoạt preflight | CORS cho phép tiêu đề `Authorization` ([21 §7.5]) |
| 6 | Render: máy chủ ngủ sau 15 phút, khởi động lại mất khoảng 1 phút (**W**) | biểu ngữ ở [21 §8.4] hàng 8; làm nóng trước buổi demo ([21 §10.4]) |
| 7 | Atlas: Render miễn phí không có IP cố định nên phải mở danh sách IP cho mọi nguồn (`0.0.0.0/0`, **U**) | mật khẩu mạnh, người dùng chỉ có `readWrite` trên một CSDL, bắt buộc TLS ([21 §10.3]) |
| 8 | bcrypt cắt mật khẩu ở 72 byte | kiểm độ dài theo **byte** ([21 §7.1] hàng 3) |
| 9 | sau proxy mà không bật `trust proxy` thì mọi người dùng chung một IP | [21 §7.5] |
| 10 | Tailwind 4: dùng `@import "tailwindcss"` thay cho ba chỉ thị `@tailwind` của bản 3 | **T** |
| 11 | Mongoose: `strictQuery` và `sanitizeFilter` phải bật **trước** khi định nghĩa model | đặt trong `db.ts` trước khi nhập model |
| 12 | Mongo đơn nút không có giao dịch | không dùng giao dịch ([21 §5.1] hàng 6) |
| 13 | API lắng nghe `localhost` trong container hoặc trên Render thì không nhận được kết nối từ ngoài | lắng nghe địa chỉ `0.0.0.0` và cổng lấy từ `BTL_PORT` hoặc `PORT` ([21 §9.2] hàng 2) |


### 8.7 [B+C] Bẫy bổ sung khi dựng

Bảng dưới là **đề xuất (T)** rút từ cách các thư viện hoạt động; mỗi dòng nên có một test khóa lại.

| # | Tầng | Bẫy | Cách tránh |
|---|---|---|---|
| 1 | B | `lean()` trả đối tượng thuần, **bỏ qua** `toJSON` nên `passwordHash`, `searchKey` lọt ra ngoài | khi dùng `lean()` thì chọn trường tường minh (`select`) hoặc ánh xạ lại qua một hàm chuyển đổi chung; test khẳng định phản hồi không có hai trường đó |
| 2 | B | các hàm cập nhật (`findOneAndUpdate`, `updateOne`) **không** chạy bộ kiểm Mongoose theo mặc định | bật `runValidators` hoặc kiểm bằng zod ở biên (đã bắt buộc) và không tin vào bộ kiểm Mongoose làm lớp duy nhất |
| 3 | B | `bcryptjs` bản đồng bộ chặn vòng lặp sự kiện | chỉ dùng hàm bất đồng bộ; đo bằng `npm run bench:bcrypt` trước khi nâng hệ số |
| 4 | B | khóa HS256 truyền dưới dạng chuỗi bị `jose` từ chối | chuyển chuỗi bí mật sang mảng byte trước khi ký và kiểm |
| 5 | B | gom theo ngày bằng múi giờ UTC làm ngày bị lệch 7 giờ | đặt múi giờ `Asia/Ho_Chi_Minh` trong phép gom (ST4) |
| 6 | B | test chạy song song dùng chung một CSDL làm test chập chờn | mỗi tệp test tự tạo dữ liệu và dọn sau; chạy tệp tuần tự khi chung CSDL; CSDL test có hậu tố `_test` |
| 7 | B | đẩy lên Render xong mà quên đặt `BTL_CORS_ORIGINS` ⇒ giao diện báo lỗi CORS, API vẫn 200 | bước "khép vòng CORS" (§7.2) phải có trong biên bản deploy |
| 8 | B | `docker compose up` lần đầu chạy seed trước khi Mongo khỏe | `btl-seed` phụ thuộc `btl-mongo` ở trạng thái khỏe và nằm ở hồ sơ `seed` |
| 9 | C | phát sự kiện lên bus **trước** khi giao dịch cơ sở dữ liệu cam kết ⇒ bên tiêu thụ thấy dữ liệu chưa tồn tại | dùng outbox: ghi sự kiện cùng giao dịch, rồi bộ chuyển phát đọc outbox (§3.8) |
| 10 | C | bên tiêu thụ xử lý lặp (bus phân phối ít nhất một lần) làm dữ liệu nhân đôi | khóa idempotency ở bên tiêu thụ (§3.8) và nạp lô theo `(run_id, chunk_seq)` (§4.4) |
| 11 | C | dùng đồng hồ hệ thống hay số ngẫu nhiên không khóa hạt trong `svc-sim` làm replay không còn bit-đúng | dùng đồng hồ mô phỏng và bộ sinh số ngẫu nhiên có khóa (§3.13, tất định) |
| 12 | C | hai module cùng ghi một trường World State | một chủ ghi cho mỗi trường (§3.6) |

### 8.8 [C] Bẫy thường gặp khi hiện thực hóa City OS (agent PHẢI đọc) (nguồn [01 §14.1])

| # | Bẫy | Hậu quả | Quy tắc đúng | Bằng chứng |
|---|---|---|---|---|
| 1 | Chạy `npm i prisma` không pin | kéo về bản RC (`latest` = 8.0.0-rc.23) | pin `7.10.x`, kiểm lockfile | EV-007, EV-008 |
| 2 | Dùng Prisma cho MongoDB | không được hỗ trợ ở Prisma 7 | MongoDB ⇒ Mongoose/PyMongo; Prisma chỉ MySQL `hcos_core` | EV-008 |
| 3 | Giả định TypeScript 7 có API lập trình | hỏng typescript-eslint/công cụ dựa vào API | công cụ dùng alias TS 6.0; TS 7 chỉ để typecheck tùy chọn | EV-010 |
| 4 | Import từ `react-router-dom` | gói đã bị loại ở RR8 | import từ `react-router` và `react-router/dom` | EV-011 |
| 5 | Bật Server Actions / `rewrites` / tối ưu ảnh của Next | bề mặt tấn công đã có CVE nghiêm trọng | tắt như [01 §9.1]; audit mỗi release | EV-012 |
| 6 | Cập nhật tài liệu time-series Mongo tùy ý | bị hạn chế (chỉ khớp `metaField`) | thiết kế ghi-một-lần/append; sửa = tạo lô mới | EV-003 |
| 7 | Dùng Pub/Sub cho sự kiện cần bền | mất tin khi không có subscriber | sự kiện bền ⇒ **Streams**; Pub/Sub chỉ cho delta tạm | ADR-011 |
| 8 | Module gọi trực tiếp module khác | phá single-writer, khó tái lập | chỉ qua World State/Event Bus (AP-02) | ADR-015 |
| 9 | Tính vật lý trong trình duyệt | kết quả không tái lập | mô phỏng chỉ ở server; UI chỉ hiển thị/nội suy | ADR-037 |
| 10 | Dùng giờ hệ thống / `random` trong logic mô phỏng | replay lệch | thời gian từ MOD-CLK; RNG từ `SeedSequence` | [01 §11.7] |
| 11 | So sánh số thực bằng `==` trong test | test chập chờn | dung sai tuyệt đối/tương đối theo [09] | TST-UNIT-* |
| 12 | Tin tên thư viện/phiên bản do AI gợi ý | gói không tồn tại hoặc độc hại | xác minh trên registry (tên, ngày, giấy phép) trước khi thêm | [01 §11.1] |
| 13 | Viết code Tier-2 khi G2 chưa pass | vượt phạm vi, nợ kỹ thuật | AP-04; R-INT từ chối merge | ADR-001 |
| 14 | Tuyên bố độ chính xác khi chưa có báo cáo kiểm định | thông tin sai lệch | chỉ công bố số có CI + TST-VAL pass | ADR-020 |
| 15 | Dùng điểm tin cậy như xác suất đúng | quá tin vào Cortex | điểm là **heuristic**, nhãn “tham khảo” | ADR-020, ADR-021 |
| 16 | Giả định API dữ liệu Hà Nội công khai (camera, GTFS, PAM Air, NCHMF) | pipeline hỏng | dùng proxy/tổng hợp có đánh dấu; xác minh nguồn trước | ASM-12, EV-030 |
| 17 | Cho `svc-sim` đọc MySQL | phá ranh giới sở hữu | snapshot kịch bản theo nội dung trên `vol_scn` | ADR-038 |
| 18 | Hợp nhất `healthz` và `readyz` | orchestrator khởi động lại sai | hai endpoint, hai ngữ nghĩa ([01 §11.4]) | [01 §11.4] |


### 8.9 [B+C] Danh sách kiểm trước khi nộp hoặc bàn giao; thao tác nâng cấp

#### 8.9.1 Trước khi nộp BTL (tầng B)

Mỗi dòng ứng với một dòng của ma trận nghiệm thu ([21 §12.1]); bằng chứng nộp ghi ở cột phải.

| # | Kiểm | Mã nghiệm thu | Cách kiểm | Bằng chứng |
|---|---|---|---|---|
| 1 | 40 điểm cuối trả đúng mã 200, 201, 204, 400, 401, 403, 404, 409, 422, 429 | AC06 | `npm run test:api` (BT01–BT49) xanh | báo cáo kiểm thử |
| 2 | mọi lỗi đúng khuôn, 500 không lộ chi tiết | AC07 | BT49 | báo cáo S1 |
| 3 | 7 collection có quan hệ và `populate` | AC08 | BT20–BT25, BT39–BT41 | sơ đồ quan hệ |
| 4 | JWT 15 phút, refresh xoay vòng, phát hiện dùng lại | AC12 | BT05–BT09 | báo cáo S1 |
| 5 | băm bcrypt bắt đầu `$2`, hệ số ≥ 10 ở `production` | AC13 | BT01 và `npm run bench:bcrypt` | kết quả đo |
| 6 | RBAC đúng ở mọi điểm cuối và mọi vai | AC14 | BT42, BT52 | bảng ma trận |
| 7 | đầu vào lạ, sai kiểu, quá dài bị 422 hoặc 413 | AC21 | BT02, BT21, BT44, BT45 | – |
| 8 | tiêu đề bảo mật, CORS, giới hạn tốc độ | AC22, AC23 | BT48, BT46 | – |
| 9 | toàn vẹn tham chiếu | AC24 | BT13, BT14, BT18, BT25, BT28 | – |
| 10 | dữ liệu mẫu tái lập | AC20 | seed hai lần cùng hạt giống | – |
| 11 | không lộ `.env`, quét sạch cả lịch sử | AC11 | `npm run check:secrets`; `gitleaks` toàn lịch sử | kết quả quét |
| 12 | bản deploy chạy, kiểm khói đạt | AC15 | BT61 trên bản deploy | hai địa chỉ, ảnh chụp |
| 13 | README chạy được từ bản sao sạch | AC10 | người **không** viết README làm theo | biên bản kiểm |
| 14 | phân công trong README khớp lịch sử commit | AC17 | `git shortlog -sn` theo thư mục lát cắt | README, lịch sử Git |
| 15 | mỗi người có chức năng thêm, sửa, xóa và trả lời được vấn đáp | AC16, AC18 | demo và ngân hàng câu hỏi | biên bản tập |

#### 8.9.2 [B] Gói nộp và lịch đếm ngược (nguồn [21 §13.5])

| # | Mốc | Việc làm |
|---|---|---|
| 1 | T − 7 ngày | đóng băng tính năng; Atlas bấm tiếp tục cụm nếu đang tạm dừng; chạy toàn bộ BT; quét bí mật toàn lịch sử |
| 2 | T − 3 ngày | tập demo lần 1 trên bản deploy; mỗi người qua ngân hàng câu hỏi; bài tập sửa trực tiếp |
| 3 | T − 1 ngày | báo cáo bản cuối (PDF); slide; README đã kiểm từ bản sao sạch (BT65); sao lưu `mongodump`; sạc pin, mang cáp |
| 4 | **gói nộp** | (a) báo cáo PDF; (b) liên kết kho (công khai hoặc đã cấp quyền cho giảng viên); (c) slide; (d) liên kết deploy giao diện và API; (e) email tài khoản demo (mật khẩu đưa riêng) |
| 5 | ngày bảo vệ, T − 10 phút | đánh thức API; mở ba hồ sơ trình duyệt; kiểm phương án B (Compose) chạy được trên laptop |


#### 8.9.3 Trước khi bàn giao City OS (tầng C)

| # | Cổng | Điều kiện tóm tắt | Nơi đọc đầy đủ |
|---|---|---|---|
| 1 | G0 | `compose up` đưa mọi service lên khỏe trong ≤ 180 s (**U**); xác thực 4 vai; hợp đồng sinh từ `packages/contracts`; CI xanh; `/metrics` và `trace_id` | [PLAN §3.2] |
| 2 | G1 | vòng kịch bản → run → KPI → báo cáo; replay bit-đúng; INV-01…14; golden test; ngân sách API | [PLAN §3.2] |
| 3 | G2 | GEH < 5 trên ≥ 85 % liên kết; ngập đối chiếu cảm biến; hội tụ và MMS; hiệu chuẩn có tập kiểm tách rời | [PLAN §3.2] |
| 4 | G3 | shield chặn 100 % hành động ngoài tập an toàn; timeout Cortex rơi về chính sách tất định; mặc định tự chủ `suggest` | [PLAN §3.2] |
| 5 | G4 | ý kiến pháp lý (ASM-21); DPIA; citizen report đạt tối thiểu dữ liệu; kiểm thử bảo mật ASVS L2; sao lưu, khôi phục | [PLAN §3.2] |
| 6 | G5 | INV-15…20; mọi gói ngành có test; kết quả STRESS gắn nhãn không phải dự báo | [PLAN §3.2] |

#### 8.9.4 Thao tác nâng cấp B lên C (tóm tắt các bước đã nêu ở §3.14)

| # | Thao tác | Điều kiện đã đạt | Kiểm |
|---|---|---|---|
| 1 | gom hồ sơ BTL vào Compose của City OS với `profiles: ["btl"]` | cổng G4 của PLAN | `docker compose --profile btl up` khỏe; cổng không trùng |
| 2 | chuyển `users` sang `hcos_core.users` (băm lại Argon2id ở lần đăng nhập đầu) | bước 1 | đăng nhập bằng mật khẩu cũ thành công, `passwordAlg` đổi |
| 3 | đổi JWT HS256 sang ES256 và JWKS của `svc-api` | bước 2 | BT05, BT06 chạy lại đạt với khóa mới |
| 4 | ánh xạ `reports` sang `citizen_reports` (ô 100 m, `has_consent`, TTL 90 ngày) | bước 2 và DPIA | kiểm riêng tư đạt ([01 §11.2]) |
| 5 | đổi phong bì lỗi và phân trang sang chuẩn C | bước 3 | bảng ánh xạ ở §3.14; giao diện đổi theo |
| 6 | (tùy chọn) hợp nhất mã vào `svc-api` | ADR mới được duyệt | BT01–BT65 chạy lại đạt |


## 9. Kiểm thử và nghiệm thu

Chương này trả lời: **làm sao biết backend đúng**. Tầng B có ma trận nghiệm thu AC01–AC24 và bộ test BT01–BT65 (thang chấm của BTL). Tầng C có tháp kiểm thử, dung sai, hồ sơ benchmark và ma trận bằng chứng theo cổng G0…G5.

| # | Lớp kiểm | Tầng B | Tầng C |
|---|---|---|---|
| 1 | đơn vị | hàm thuần của `shared/*` (chuẩn hóa, phân trang, băm) | TST-UNIT, TST-INV (bất biến mô phỏng) |
| 2 | API và tích hợp | BT01–BT49, BT63, BT64 (phía API): gọi API thật với MongoDB thật (`BTL_TEST_MONGO_URI`, tên CSDL kết thúc `_test`) | TST-CON (hợp đồng), TST-INT (tích hợp) |
| 3 | giao diện và đầu cuối | BT50–BT56 (Vitest giao diện), BT58–BT60 (Playwright), BT64 (phía giao diện) | TST-E2E |
| 4 | tay trước nộp | BT57, BT61, BT62, BT65: responsive ở 360, 768, 1280 px (BT57), kiểm khói bản deploy (BT61), quét bí mật (BT62), chạy README từ bản sao sạch (BT65) | – |
| 5 | bảo mật | BT42–BT46 và BT48 (RBAC, SSRF, tiêm, thân và kiểu, giới hạn tốc độ, tiêu đề và CORS) | TST-SEC |
| 6 | hiệu năng | đo bcrypt (`npm run bench:bcrypt`, mỗi lần băm ≤ 600 ms, [21 §7.1] hàng 2); `explain` của RP7 dùng đúng chỉ mục ([21 §5.8]) | TST-PERF, BM-* (§3.12) |
| 7 | tất định và hội tụ | – (không có mô phỏng) | TST-DET, TST-CONV, TST-MMS |

### 9.1 [B] Nghiệm thu và kiểm thử tầng B: ma trận AC, định nghĩa xong, danh mục BT01–BT65, bằng chứng (nguồn [21 §12])

#### 9.1.1 Ma trận nghiệm thu · [21 §12.1]

Mỗi hàng ứng với một điều khoản của đề ([21 §2.1]–[21 §2.4]). "Cách kiểm" tham chiếu bộ test ở [21 §12.3].

| # | Điều khoản của đề | Tiêu chí đạt (đo được) | Cách kiểm | Bằng chứng nộp |
|---|---|---|---|---|
| AC01 | Frontend dùng Vite | `apps/btl-web` có `vite.config.ts`; `npm run build` tạo `dist/` | chạy lệnh | nhật ký dựng |
| AC02 | React Router, ≥ 6 màn hình | 10 màn hình ở [21 §4.3] truy cập được theo đúng bộ canh | BT52, BT58, BT59 | danh sách tuyến, ảnh chụp |
| AC03 | giao diện responsive | không cuộn ngang ở 360 px; menu và bảng chuyển dạng ở dưới `md` | BT57 | 18 ảnh chụp ở [21 §12.4] |
| AC04 | Context cho đăng nhập | `AuthContext` giữ phiên ([21 §8.3] hàng 1) | BT50 | mã và báo cáo S1 |
| AC05 | Redux Toolkit | store có RTK Query, slice `reportDraft`, slice `ui` | BT51, BT54 | mã và báo cáo S3 |
| AC06 | Express REST đúng method và mã trạng thái | 40 điểm cuối ở [21 §6.4] trả đúng mã 200, 201, 204, 400, 401, 403, 404, 409, 422, 429 | BT01–BT49 | báo cáo kiểm thử |
| AC07 | middleware xử lý lỗi | mọi lỗi có dạng [21 §6.1] hàng 5; 500 không lộ chi tiết | BT49 | báo cáo S1 |
| AC08 | MongoDB, Mongoose, ≥ 3 collection có quan hệ | 7 collection, tham chiếu `ObjectId`, hiển thị dữ liệu liên kết (`populate`) | BT20–BT25, BT39–BT41 | sơ đồ [21 §5.2] |
| AC09 | Git commit đều | mỗi người ≥ 3 commit mỗi tuần trong 5 tuần (**U**) | `git shortlog` theo tuần | lịch sử Git |
| AC10 | README hướng dẫn chạy | người **không** viết README chạy theo README từ bản sao sạch và đăng nhập được | BT65 | biên bản kiểm |
| AC11 | không lộ `.env` | quét bí mật sạch trên diff và toàn lịch sử | BT62 | kết quả quét |
| AC12 | JWT | access JWT HS256 15 phút, refresh xoay vòng, phát hiện dùng lại | BT05–BT09 | báo cáo S1 |
| AC13 | bcrypt | băm trong CSDL bắt đầu bằng `$2`, hệ số ≥ 10 ở `production` | BT01 | báo cáo S1, kết quả `bench:bcrypt` |
| AC14 | phân quyền theo vai | bảng RBAC [21 §7.2] đúng ở **mọi** điểm cuối và mọi vai | BT42, BT52 | bảng ma trận kết quả |
| AC15 | deploy lên Internet | giao diện và API chạy trên Internet, kiểm khói đạt | BT61 | hai địa chỉ, ảnh chụp |
| AC16 | mỗi người ≥ 1 chức năng đủ thêm, sửa, xóa | demo thêm, sửa, xóa của từng người (cột "CRUD chứng minh" [21 §4.2]) | BT58, BT59, trình diễn | kịch bản demo [21 §13.3] |
| AC17 | phân công trong README khớp lịch sử commit | `git shortlog` theo thư mục lát cắt khớp README mục 8 | đối chiếu thủ công | README, lịch sử Git |
| AC18 | mỗi người giải thích code FE và BE | mỗi người trả lời đúng ≥ 80% ngân hàng câu hỏi của lát cắt và qua bài tập sửa trực tiếp | tập vấn đáp ([21 §13.4]) | biên bản tập |
| AC19 | nộp báo cáo, kho, slide, liên kết deploy | gói nộp đủ theo [21 §13.5] | danh sách [21 §13.5] | gói nộp |
| AC20 | dữ liệu mẫu tái lập | hai lần seed cùng hạt giống cho cùng bộ dữ liệu | BT65 (bước seed) | – |
| AC21 | kiểm dữ liệu đầu vào | trường lạ, sai kiểu, quá dài bị 422 hoặc 413 | BT02, BT21, BT44, BT45 | – |
| AC22 | tiêu đề bảo mật, CORS | đúng [21 §7.5] | BT48 | – |
| AC23 | giới hạn tốc độ | 429 kèm `Retry-After` | BT46 | – |
| AC24 | toàn vẹn tham chiếu | các quy tắc [21 §5.9] | BT13, BT14, BT18, BT25, BT28 | – |

#### 9.1.2 Định nghĩa "xong" của mỗi lát cắt · [21 §12.2]

| # | Mục | Điều kiện |
|---|---|---|
| 1 | điểm cuối | mọi điểm cuối của lát cắt có ≥ 1 test thành công **và** ≥ 1 test lỗi đặc thù ([21 §6.4]); khớp `docs/API.md` |
| 2 | màn hình | có đủ bốn trạng thái (tải, rỗng, lỗi, thành công); đạt ba độ rộng 360, 768, 1280 px; ảnh chụp đã nộp |
| 3 | dữ liệu | ràng buộc [21 §5] và quy tắc toàn vẹn [21 §5.9] của lát cắt có test |
| 4 | mã | `npm run lint`, `npm run typecheck`, `npm test` xanh; không còn `console.log` gỡ lỗi |
| 5 | tài liệu | README mục 8 và chương báo cáo của lát cắt đã viết; `docs/API.md` cập nhật |
| 6 | vấn đáp | chủ lát cắt trả lời ngân hàng câu hỏi ([21 §13.4]) hai lần liên tiếp không nhìn tài liệu; qua bài tập sửa trực tiếp |
| 7 | demo | có mục trong kịch bản demo ([21 §13.3]), đã chạy thử trên bản deploy |

#### 9.1.3 Bộ test · [21 §12.3]

Mức: **api** (kiểm bằng CSDL thật, `BTL_TEST_MONGO_URI`, tên CSDL kết thúc `_test`; mỗi test tự dựng dữ liệu, không phụ thuộc thứ tự), **ui** (Vitest và Testing Library), **e2e** (Playwright), **tay** (người kiểm, có biên bản). Mã `BT` chỉ dùng trong hồ sơ này, **không** thuộc họ `TST-*` của [09].

| # | Mức | Kiểm | Kết quả mong đợi | Lát cắt |
|---|---|---|---|---|
| BT01 | api | AU1 đăng ký hợp lệ | 201 `AuthResult`; `role` là `citizen`; không có `passwordHash` trong phản hồi; trong CSDL băm bắt đầu `$2` và `passwordAlg` là `bcrypt` | S1 |
| BT02 | api | AU1 sai | thân có `role` ⇒ 422 (trường lạ); email trùng ⇒ 409 `DUPLICATE_KEY`; mật khẩu 73 byte ⇒ 422 | S1 |
| BT03 | api | AU2 | đúng ⇒ 200; sai mật khẩu và email lạ ⇒ cùng 401 `INVALID_CREDENTIALS` với **cùng** thông điệp | S1 |
| BT04 | api | AU2 tài khoản bị khóa | 403 `ACCOUNT_LOCKED` | S1 |
| BT05 | api | AU5 và kiểm token | token hợp lệ ⇒ 200; thiếu token ⇒ 401 `UNAUTHENTICATED`; sai chữ ký, sai `aud`, `alg` là `none` ⇒ 401 | S1 |
| BT06 | api | token hết hạn | đồng hồ giả vượt `exp` ⇒ 401 `TOKEN_EXPIRED` | S1 |
| BT07 | api | AU3 xoay vòng | token cũ có `revokedAt` và `replacedByHash`; token mới dùng được | S1 |
| BT08 | api | AU3 dùng lại | dùng token cũ ⇒ 401 `REFRESH_REUSED`; token mới của họ đó cũng bị thu hồi (⇒ 401 `REFRESH_INVALID`) | S1 |
| BT09 | api | AU4 | 204; lặp lại vẫn 204; sau đó AU3 với token đó ⇒ 401 | S1 |
| BT10 | api | US1 | công dân ⇒ 403; admin ⇒ 200 có `meta`; lọc `role`, `status`, `q` đúng | S1 |
| BT11 | api | US2 | admin tạo cán bộ ⇒ 201, `role` là `officer`; email trùng ⇒ 409 | S1 |
| BT12 | api | US4 khóa | mọi refresh token của người đó bị thu hồi; yêu cầu sau đó bằng access token cũ ⇒ 403 `ACCOUNT_LOCKED` | S1 |
| BT13 | api | `LAST_ADMIN` | khóa, hạ vai, xóa, tự xóa admin `active` cuối cùng ⇒ 409 `LAST_ADMIN` | S1 |
| BT14 | api | US5 | người có phản ánh ⇒ 409 `HAS_ACTIVITY`; người không hoạt động ⇒ 204 và token của họ bị xóa | S1 |
| BT15 | api | US6, US7 | sửa hồ sơ ⇒ 200; đổi mật khẩu đúng ⇒ 204 và refresh token cũ vô hiệu; sai mật khẩu hiện tại ⇒ 422 (**không** 401); mật khẩu mới yếu ⇒ 422 | S1 |
| BT16 | api | AR2, CT2 | admin ⇒ 201; công dân ⇒ 403; trùng `code` ⇒ 409 | S2 |
| BT17 | api | AR3, CT3 | gửi `code` ⇒ 422; đổi `name`, `isActive` ⇒ 200 | S2 |
| BT18 | api | AR4, CT4 | mục đang được dùng ⇒ 409 `IN_USE`; mục không dùng ⇒ 204 | S2 |
| BT19 | api | AR1, CT1 | khách chỉ thấy mục `isActive`; admin với `all=true` thấy cả mục ẩn; tạo phản ánh với mục ẩn ⇒ 422 | S2 |
| BT20 | api | RP1 hợp lệ | 201 và `Location`; `status` là `new`; `dueAt` = `createdAt` + `slaHours`; `lat`, `lng` làm tròn 3 chữ số; có `lat` thiếu `lng` ⇒ 422 | S3 |
| BT21 | api | RP1 ảnh | 4 phần tử, hoặc URL `http://`, hoặc `javascript:` ⇒ 422 | S3 |
| BT22 | api | RP2 khách | thấy nội dung công khai, **không** thấy email, điện thoại người gửi; `viewer` toàn `false` | S3 |
| BT23 | api | RP2 ẩn danh | khách thấy "Ẩn danh"; cán bộ thấy tên và liên hệ; chủ thấy chính mình | S3 |
| BT24 | api | RP3 | chủ sửa khi `new` ⇒ 200 và `searchKey`, `dueAt` tính lại; người khác ⇒ 403 `NOT_OWNER`; sau `received` ⇒ 409 `INVALID_STATE`; admin sửa được | S3 |
| BT25 | api | RP4 | chủ xóa khi `new` ⇒ 204 và bình luận, bình chọn của nó bị xóa; sau `received` ⇒ 409 | S3 |
| BT26 | api | RP5 chuỗi hợp lệ | new→received→in_progress→resolved: có `assigneeId`, `resolvedAt`, `statusHistory` 3 phần tử; công dân gọi ⇒ 403 | S3 |
| BT27 | api | RP5 không hợp lệ | new→resolved ⇒ 409 `INVALID_TRANSITION` kèm `allowed`; thiếu ghi chú khi sang `resolved` hoặc `rejected` ⇒ 422; mở lại `resolved`→`in_progress` xóa `resolvedAt` | S3 |
| BT28 | api | RP5 đồng thời | hai lệnh cùng chuyển new→received: **đúng một** thành công, một nhận 409 | S3 |
| BT29 | api | RP6 | công dân ⇒ 403; cán bộ thấy việc mở xếp theo `dueAt`; `overdue=true` chỉ trả việc quá hạn; có thông tin liên hệ | S3 |
| BT30 | api | RP7 phân trang | `limit` > 50 ⇒ 422; `meta` đúng; trang cuối `hasNext` là `false`; `page × limit` > 10 000 ⇒ 422 | S4 |
| BT31 | api | RP7 lọc | `status` nhiều giá trị, `category`, `area`, `from`, `to` và tổ hợp cho kết quả đúng | S4 |
| BT32 | api | RP7 tìm kiếm | `q=ngap` khớp "Ngập úng"; `q=Đường` khớp "duong"; `q` là `.*(` không gây lỗi và khớp theo nghĩa đen | S4 |
| BT33 | api | RP7 sắp xếp | `-voteCount`, `dueAt`; thứ tự ổn định khi trùng giá trị; `sort` ngoài danh sách ⇒ 422 | S4 |
| BT34 | api | RP8 | chỉ phản ánh của mình; lọc `status`; khách ⇒ 401 | S4 |
| BT35 | api | CM1, CM2 | khách đọc được, không tạo được (401); tạo ⇒ 201 và `commentCount` +1; 1001 ký tự ⇒ 422 | S4 |
| BT36 | api | CM3, CM4 | tác giả sửa (có `editedAt`); người khác sửa ⇒ 403; cán bộ và admin xóa được; xóa ⇒ `commentCount` −1 | S4 |
| BT37 | api | VT1, VT2 | bình chọn hai lần ⇒ `voteCount` chỉ +1; bỏ bình chọn hai lần ⇒ vẫn 200 và không âm | S4 |
| BT38 | api | VT1 | phản ánh của chính mình ⇒ 403; 20 yêu cầu đồng thời của một người ⇒ `voteCount` +1 đúng một lần | S4 |
| BT39 | api | ST1 | tổng khớp số bản ghi; `avgResolutionHours` tính theo `resolvedAt` − `createdAt`; `openOverdue` đúng | S4 |
| BT40 | api | ST2, ST3 | tổng theo loại và theo khu vực khớp ST1; lọc `from`, `to` | S4 |
| BT41 | api | ST4 | đủ `days` phần tử; ngày trống là 0; múi giờ `Asia/Ho_Chi_Minh` (bản ghi lúc 23:30 UTC thuộc ngày kế tiếp) | S4 |
| BT42 | api | ma trận RBAC | với **mỗi** điểm cuối ở [21 §6.4] và mỗi vai (khách, công dân, cán bộ, admin) mã 401, 403 hoặc 2xx đúng [21 §7.2]; bảng sinh tự động từ danh mục điểm cuối | S1 |
| BT43 | api | không SSRF | lưu `imageUrls` không phát sinh yêu cầu mạng ra ngoài; không có tuyến nào nhận URL để tải | S1 |
| BT44 | api | tiêm | `email` là `{ "$gt": "" }` ở AU2 ⇒ 422; `q` là `{ "$ne": null }` ⇒ 422; phản hồi không có `passwordHash`, `searchKey`, `__v` | S1 |
| BT45 | api | thân và kiểu | thân > 100 KB ⇒ 413; JSON hỏng ⇒ 400; `Content-Type` là `text/plain` ⇒ 415 | S1 |
| BT46 | api | giới hạn tốc độ | vượt `BTL_RATE_LOGIN_MAX` ⇒ 429 kèm `Retry-After`; tương tự đăng ký, bình luận, tạo phản ánh | S1 |
| BT47 | api | tham số danh sách | `limit` là 1000 ⇒ 422; `page` là 0 ⇒ 422 | S4 |
| BT48 | api | tiêu đề và CORS | có tiêu đề `helmet`; nguồn trong danh sách nhận tiêu đề CORS, nguồn lạ **không**; preflight cho phép `Authorization`; nhật ký không chứa mật khẩu hay token | S1 |
| BT49 | api | hình dạng lỗi | mọi mã ở [21 §6.3] có dạng `{ error: { code, message, requestId } }`; 500 không lộ ngăn xếp; đường dẫn lạ ⇒ 404 `NOT_FOUND` | S1 |
| BT50 | ui | `AuthContext` | `booting` ⇒ `authenticated` khi có refresh token hợp lệ; ⇒ `anonymous` khi AU3 lỗi | S1 |
| BT51 | ui | `baseQuery` | 401 `TOKEN_EXPIRED` ⇒ gọi AU3 một lần rồi thử lại; hai yêu cầu song song chỉ gọi AU3 **một** lần | S1 |
| BT52 | ui | bộ canh tuyến | `RequireAuth` chuyển `/login?next=…`; `next` ngoại lai (`//evil`) bị bỏ; `RequireRole` hiện `/403` | S1 |
| BT53 | ui | biểu mẫu đăng nhập, đăng ký | lỗi hiện dưới từng trường; nút vô hiệu khi đang gửi; thông điệp theo mã lỗi ([21 §8.4]) | S1 |
| BT54 | ui | M5 | nháp lưu ở `reportDraft` và khôi phục sau khi tải lại; gửi xong xóa nháp; bước không hợp lệ không cho chuyển | S3 |
| BT55 | ui | M3 | bộ lọc nằm trên URL (tải lại giữ nguyên); phân trang; trạng thái rỗng và lỗi | S4 |
| BT56 | ui | M4 | nút theo `viewer` (chủ thấy sửa, xóa khi `new`; cán bộ chỉ thấy các đích trong `allowedTransitions`); bình chọn lạc quan và hoàn tác khi lỗi | S3 |
| BT57 | tay | responsive | ảnh chụp 360, 768, 1280 px không cuộn ngang; menu mở được ở 360 px | cả nhóm |
| BT58 | e2e | luồng chính | đăng ký → đăng nhập → tạo phản ánh → cán bộ tiếp nhận, xử lý, hoàn tất → công dân bình luận → thống kê tăng | cả nhóm |
| BT59 | e2e | quản trị | admin tạo cán bộ, thêm khu vực và loại, khóa người dùng; người bị khóa không đăng nhập được | cả nhóm |
| BT60 | e2e | làm mới phiên | giả lập access token hết hạn; thao tác kế tiếp **không** bị đăng xuất | S1 |
| BT61 | tay | kiểm khói sau deploy | các việc ở [21 §10.3] hàng 7 đều đạt | S1 |
| BT62 | tay | quét bí mật | sạch trên diff và toàn lịch sử; `.env` bị bỏ qua | S1 |
| BT63 | api | đồng bộ danh mục API | `docs/API.md` liệt kê đúng 40 điểm cuối so khớp tự động với bảng tuyến Express đã đăng ký | S2 |
| BT64 | api và ui | đồng bộ giới hạn | `docs/limits.json` khớp hằng số của API và của giao diện (hai test, mỗi phía một) | S2 |
| BT65 | tay | README từ bản sao sạch | người **không** viết README tạo bản sao mới, làm theo README, dựng seed hai lần (cùng dữ liệu), đăng nhập được | cả nhóm |

Chỉ tiêu độ phủ (**U**): phần API ≥ 70% dòng lệnh; mỗi điểm cuối có ít nhất một test thành công và một test lỗi.

#### 9.1.4 Bằng chứng responsive và trải nghiệm · [21 §12.4]

| # | Bằng chứng | Quy cách | Nơi lưu |
|---|---|---|---|
| 1 | ảnh chụp | tối thiểu M1, M3, M4, M5, M7, M10 ở 360, 768, 1280 px = 18 ảnh; đặt tên `M3-360.png` | `docs/screenshots/` |
| 2 | kiểm công cụ | Lighthouse trên M3 và M4 (Chrome DevTools): Accessibility ≥ 90 và Best Practices ≥ 90 (**U**) | ảnh chụp kết quả trong báo cáo chương 7 |
| 3 | bốn trạng thái | ảnh chụp trạng thái tải, rỗng, lỗi của M3 | báo cáo chương của S4 |
| 4 | biểu ngữ khởi động | ảnh chụp biểu ngữ ở [21 §8.4] hàng 8 (tắt API rồi mở trang) | báo cáo chương 8 |


### 9.2 [C] Chiến lược kiểm thử City OS và tháp kiểm thử (nguồn [09 §1])

*Danh mục TST-UNIT, TST-INV ở [09 §3]; TST-CONV, TST-DET, TST-CON, TST-INT, TST-E2E ở [09 §4]; TST-GOLD, TST-PERF, TST-SEC, TST-AI, TST-CTX, TST-DOC ở [09 §5]; gói ngành ở [09 §6].*

Ngăn hệ thống chạy được nhưng mô phỏng sai về toán học, vật lý, dữ liệu hoặc quy trình. Kiểm thử bao phủ tính đúng cục bộ, nhất quán giữa module, tái lập, đối chiếu quan trắc và an toàn. Cổng chỉ PASS khi có bằng chứng cho mọi điều kiện; CI xanh riêng lẻ không đủ.

Tháp kiểm thử và các họ kiểm thử phủ ngang:

```text
                         E2E
                          │
                         INT
                          │
                          CON
                          │
                         DET
                          │
                       CONV/MMS
                          │
                          INV
                          │
                         UNIT

  Phủ ngang: GOLD · REG · VAL · PERF/BM · SEC · AI · CTX · DOC
```

Tháp biểu diễn luồng kiểm tra từ đơn vị nhỏ đến toàn hệ thống; các họ phủ ngang kiểm tra những thuộc tính không thể được bảo đảm chỉ bằng cách tăng số lượng test ở tầng dưới. `GOLD` và `REG` bảo vệ hồi quy; `VAL` đối chiếu với dữ liệu/ca tham chiếu; `PERF/BM` đo hiệu năng; `SEC`, `AI`, `CTX` kiểm tra bảo mật và các thành phần trí tuệ; `DOC` kiểm tra tính nhất quán của đặc tả. Tên job CI dưới đây theo [CODING_STANDARDS §10.1]; lịch PR/đêm/cổng là đề xuất tổ chức, chưa thấy lịch bắt buộc trong trích đoạn nên phải chốt tại cấu hình CI (**U**; VERIFY-BEFORE-USE).

| # | Họ kiểm thử | Mục đích và phạm vi | Công cụ/job CI | Tần suất đề xuất | Vai chủ sở hữu và rà soát |
|---:|---|---|---|---|---|
| 1 | `UNIT` | Kiểm tra một hàm/lớp, không I/O; kiểm đơn vị, miền hợp lệ và các ca biên. | Job `unit`; môi trường không cần dịch vụ. | Mỗi PR; chạy lại ở cổng liên quan. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | Vai module sở hữu (R-BE/R-SIM/R-FE/R-DATA/R-DEV tùy vùng); R-QA rà soát. |
| 2 | `INV` | Kiểm bất biến INV-01…20; gồm ca hợp lệ và ca cố ý vi phạm để xác nhận test âm phát hiện lỗi. | Job `unit`, `integration`; môi trường không cần dịch vụ hoặc `test`. | Mỗi PR cho bất biến liên quan; toàn bộ bất biến ở cổng. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | R-QA điều phối; R-SIM chịu trách nhiệm bất biến mô phỏng; C-PHYS gắn cờ; R-HUM ký cổng. |
| 3 | `CONV` | Kiểm hội tụ theo bước lưới/thời gian và xu hướng sai số khi tinh chỉnh lưới; không thay thế kiểm định dữ liệu thực. | Harness số học; job CI chính xác chưa nêu trong [CODING_STANDARDS §10.1], ánh xạ `integration` là đề xuất **U**; VERIFY-BEFORE-USE. | PR khi đổi solver/mô hình; đêm và G2. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | R-SIM; R-QA rà soát; C-PHYS gắn cờ công thức/đơn vị. |
| 4 | `MMS` | Kiểm phương pháp nghiệm chế tạo, đạo hàm/hội tụ và bậc kỳ vọng của solver. | Harness số học; job `integration` là ánh xạ đề xuất **U**; VERIFY-BEFORE-USE. | PR khi đổi solver; đêm và G2. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | R-SIM; R-QA rà soát; C-PHYS gắn cờ. |
| 5 | `DET` | Kiểm tái lập theo bộ ba phiên bản; checkpoint tương đương chạy liên tục; thứ tự luồng/sự kiện ổn định. | Job `integration`; môi trường `test`. | PR khi đổi logic lõi; đêm và G1. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | R-SIM/R-BE theo vùng; R-QA chạy và lưu bằng chứng; C-VER xác nhận tất định. |
| 6 | `CON` | Kiểm hợp đồng, sinh mã, tiến hóa schema và migration giữa producer/consumer. | Job `contracts`; môi trường `ci`. | Mỗi PR thay đổi hợp đồng; bắt buộc tại G0 và cổng liên quan. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | R-ARCH/R-BE theo hợp đồng; R-QA rà soát; R-REV rà soát thay đổi nhạy cảm. |
| 7 | `INT` | Kiểm nhiều thành phần, CSDL/bus thật trong môi trường thử, chế độ lỗi, retry, idempotency và phục hồi. | Job `integration`; môi trường `test` (Compose, tmpfs). | PR khi đổi tích hợp; đêm và G0/G1/G4. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | R-BE/R-DEV/R-SIM theo thành phần; R-QA điều phối; R-REV rà soát bảo mật. |
| 8 | `E2E` | Kiểm luồng người dùng từ giao diện qua API đến kết quả; kiểm hiển thị bất định/miền hợp lệ. | Job `e2e`; môi trường `test`. | Đêm và trước cổng; smoke subset ở PR là đề xuất **U**; VERIFY-BEFORE-USE. | R-FE/R-BE theo luồng; R-QA rà soát; R-HUM ký cổng. |
| 9 | `GOLD` | So sánh kết quả với fixture/giá trị vàng được quản lý bằng hash; phát hiện thay đổi kết quả không chủ đích. | Job `unit`; fixture có hash, chạy trong môi trường không cần dịch vụ. | Mỗi PR có thay đổi kết quả; đêm và G1/G5. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | R-QA quản lý fixture; R-SIM giải thích thay đổi số học; R-HUM duyệt thay đổi chuẩn vàng khi cần. |
| 10 | `REG` | So sánh kết quả hiện tại với baseline hồi quy đã lưu; phát hiện thoái lui về chức năng, số học hoặc chất lượng. | Có thể dùng fixture `GOLD` và bộ chạy phù hợp; job độc lập cho `REG` chưa được nêu trong [CODING_STANDARDS §10.1] (**U**; VERIFY-BEFORE-USE). | PR khi đổi module liên quan; đêm và trước cổng. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | R-QA; module owner phân tích sai khác; R-REV tham gia nếu liên quan bảo mật/nguồn cung ứng. |
| 11 | `VAL` | Đối chiếu với dữ liệu quan trắc/ca tham chiếu; đánh giá hiệu chuẩn, sai số, độ phủ và miền áp dụng. | Job `integration`; môi trường `test`; lưu bộ dữ liệu và provenance. | Đêm khi có dữ liệu mới; bắt buộc G2/G4/G5 theo phạm vi. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | R-DATA chịu trách nhiệm nguồn/giấy phép; R-SIM chịu trách nhiệm mô hình; R-QA kiểm định; R-REV rà soát giấy phép. |
| 12 | `PERF/BM` | Kiểm hiệu năng và benchmark có kiểm soát; phát hiện hồi quy về thời gian, thông lượng và tài nguyên. | Job `bench`; máy tham chiếu. | Đêm hoặc khi thay đổi hiệu năng; bắt buộc benchmark tương ứng tại cổng. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | R-QA thực hiện benchmark; R-DEV quản lý máy/môi trường; module owner giải thích kết quả. |
| 13 | `SEC` | Kiểm bảo mật theo TST-SEC-01…09, cấu hình, phụ thuộc, secret, riêng tư và kiểm thử xâm nhập theo phạm vi. | Job `integration`, `supply`; môi trường `test`, `ci`. | PR khi thay đổi bề mặt tấn công; quét định kỳ và G0/G4. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | R-REV chủ trì; R-DEV/R-BE/R-FE sửa trong vùng sở hữu; R-QA lưu kết quả. |
| 14 | `AI` | Kiểm Cortex/LLM, giới hạn đầu vào, prompt injection, shield, fallback tất định và việc LLM không ở control loop. | Job `integration`; môi trường `test`. | PR khi thay đổi AI/shield; đêm và G3/G5. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | R-AI chủ trì; R-QA chạy; C-VER có quyền veto khi đỏ; R-HUM ký cổng. |
| 15 | `CTX` | Kiểm bộ nhớ, đồ thị mã, gói ngữ cảnh, quyền riêng tư/telemetry và tính toàn vẹn ngữ cảnh agent. | Job `integration`; môi trường `test`. | PR khi thay đổi agent context; đêm và G0 hoặc cổng liên quan. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | R-AI chủ trì; R-REV rà soát riêng tư; R-QA kiểm thử. |
| 16 | `DOC` | Kiểm ID, pin phiên bản, độ phủ tham chiếu, hợp đồng tài liệu và khả năng truy vết bằng chứng. | Job `spec`, `supply`; không cần dịch vụ. | Mỗi PR sửa tài liệu/manifest; bắt buộc ở G0 và trước gói phát hành. Lịch cụ thể **U**; VERIFY-BEFORE-USE. | R-ARCH chủ trì; R-QA kiểm lint; R-REV rà soát phần bảo mật/giấy phép; R-HUM duyệt quyết định. |

Không dùng riêng test chức năng để kết luận mô hình đúng. Một luồng E2E có thể hoàn tất trong khi solver không hội tụ, đơn vị bị trộn, dữ liệu đầu vào sai nguồn hoặc kết quả đã thoái lui nhưng vẫn nằm trong miền giá trị hợp lệ. Vì vậy cần ba lớp chặn độc lập:

- **Bất biến và toán học:** `INV`, `CONV`, `MMS`, `DET` kiểm cấu trúc, bảo toàn, hội tụ, tính tất định và khả năng tái lập. Test âm phải chứng minh bộ kiểm tra thực sự phát hiện vi phạm.
- **Kiểm định dữ liệu thực:** `VAL` so sánh với dữ liệu có provenance/giấy phép, tách tập hiệu chuẩn khỏi tập kiểm tra và nêu miền áp dụng. Có số liệu phù hợp trên tập hiệu chuẩn không chứng minh khả năng tổng quát trên tập kiểm tra.
- **Golden và hồi quy:** `GOLD`/`REG` giữ baseline có hash, điều tra sai khác có chủ đích và ngăn thay đổi ngoài ý muốn. Không cập nhật golden chỉ để làm test xanh; thay đổi phải có giải thích và phê duyệt phù hợp.


### 9.3 [C] Kiểm chứng cấu hình bảo mật (nguồn [03 §8.13])

| # | Kiểm soát | Bộ kiểm | Ca bắt buộc | Ngưỡng đạt | Chạy ở |
|---|---|---|---|---|---|
| 1 | Deny-by-default, RBAC, sở hữu đối tượng ([03 §8.9]) | TST-SEC-01 | ma trận sinh từ [01 §8.2] × [01 §8.4]; route chưa khai báo ⇒ không khởi động | 0 cặp lệch; mã lỗi đúng (403 E-AUTH-003, 404 E-API-002) | integration / G0 |
| 2 | JWT và phiên ([03 §8.1], [03 §8.2]) | TST-SEC-02 | `alg=none`; HS256 ký bằng khóa công khai (nhầm khóa); `kid` lạ; `jku`, `jwk`, `x5u` trong tiêu đề; sai `iss`, `aud`, `typ`; hết hạn; `nbf` tương lai; sửa payload; chữ ký DER thay vì R‖S; token đã thu hồi (`fam`); tái sử dụng refresh token | mọi ca bị từ chối bằng 401 E-AUTH-002 hoặc E-AUTH-004; họ bị thu hồi khi tái sử dụng; token hợp lệ được chấp nhận | integration / G0 |
| 3 | Luồng xác thực, khóa mềm ([03 §8.2], [03 §8.5]) | TST-UNIT-12 | đăng ký, đăng nhập, làm mới, đăng xuất, `me`; 5 lần sai ⇒ khóa 60 s rồi 120 s, 240 s, …, trần 900 s; đăng nhập đúng xóa bộ đếm; email không tồn tại cùng phản hồi và cùng độ trễ trong dung sai | đúng chuỗi 60/120/240/480/900 s; chênh lệch độ trễ giữa email có và không có ≤ 20 % (**U**; VERIFY-BEFORE-USE) | unit + integration / G0 |
| 4 | Cookie, CSRF, CORS, tiêu đề ([03 §8.3], [03 §8.8]) | TST-SEC-02 mở rộng; TST-SEC-03 cho Origin của WebSocket | thiếu hoặc sai `X-CSRF-Token`; `cxh` không khớp; Origin lạ, vắng, `null`; origin có tiền tố trùng; kiểm tiêu đề ở `svc-api`, `web`, `ops-console` | 403 E-AUTH-003 đúng `reason`; mọi tiêu đề đúng giá trị | integration / G0 (điểm mở [03 §13.5]) |
| 5 | WebSocket ([03 §7.10]) | TST-SEC-03; TST-INT-06 | origin lạ, thiếu token, token hết hạn, vượt hạn mức nối | bắt tay bị từ chối; mã đóng đúng bảng [03 §7.10] | integration / G1 |
| 6 | Tiêm nhiễm ([03 §8.10]) | TST-SEC-04 | tải trọng SQL, toán tử `$`, `__proto__`, đường dẫn `..` | không thay đổi truy vấn; từ chối đúng mã | integration / G0 |
| 7 | Bí mật ([03 §8.11]) | TST-SEC-05 | quét mã nguồn, `.env.example`, lớp image | 0 bí mật hoạt động; mọi nghi ngờ giả có ghi phân loại | supply / G0 |
| 8 | Che nhật ký ([03 §8.11]) | TST-SEC-06 | ca PII và token tổng hợp qua mọi API và bộ điều hợp LLM | 0 PII, token, bí mật trong nhật ký, trace, metric | integration / G4 |
| 9 | SSRF ([03 §8.10]) | TST-SEC-07 | địa chỉ ở mọi dòng của bảng chặn (gồm dạng thập phân, thập lục phân, IPv4-mapped IPv6); đổi DNS giữa lúc kiểm và nối; chuyển hướng sang host lạ hoặc sang địa chỉ riêng | mọi ca bị chặn bằng E-ING-004; không có kết nối ra ngoài danh sách | integration / G0 |
| 10 | Allowlist, giấy phép, giới hạn tải ([03 §8.10]) | TST-SEC-08 | nguồn ngoài danh sách, giấy phép bị chặn, tải vượt trần, hết thời gian, bom giải nén, `.zip` có `..` | E-ING-002, E-ING-003, E-ING-004, E-ING-005 đúng ca | integration / G0 |
| 11 | Chuỗi cung ứng và container ([03 §4.9]) | TST-SEC-09 | khóa phiên bản, digest image, quét lỗ hổng, chính sách `postinstall` | không dùng thẻ `latest`; phụ thuộc mới có rà soát; ngưỡng lỗ hổng **U** | supply / G0 |
| 12 | Tham số Argon2id ([03 §8.4]) | benchmark tại P1-AUT-01 | đo một lần băm trên máy tham chiếu (ASM-10) | trong 150–500 ms và không dưới sàn OWASP; kết quả ghi vào EV ở [14] | benchmark / G0 |


### 9.4 [C] Dung sai, benchmark, bằng chứng theo cổng

Dung sai và tiêu chuẩn chấp nhận sai số ở [09 §2]; giao thức benchmark và kiểm định dữ liệu thực ở [09 §7]; ma trận bằng chứng theo cổng G0…G5, mẫu báo cáo nghiệm thu, test chập chờn ở [09 §8].

## 10. Rủi ro, điểm mở, giả định

Chương này trả lời: **điều gì chưa chắc, điều gì có thể hỏng, ai giữ việc đóng từng điểm mở**. Điểm mở mang nhãn **U** là điểm khởi đầu phải kiểm trước khi dựa vào.

### 10.1 [B+C] Phạm vi của file này và việc chưa làm

| # | Hạng mục | Tình trạng | Ảnh hưởng tới backend | Cách xử lý |
|---|---|---|---|---|
| 1 | tài liệu [08] lược đồ dữ liệu (DAT), [10] sự kiện và module (EVT), [11] pipeline và kịch bản, [12] quy trình, [13] KPI, cảnh báo, benchmark, [14] ADR, giả định, bằng chứng, rủi ro | **chưa viết** (dừng theo yêu cầu 2026-11-27) | tầng C: tên bảng `hcos_core` đã chốt ở [03 §5.5], phong bì sự kiện ở [03 §7.6]; các ID DAT, EVT, BM, ADR còn là mã giữ chỗ | viết khi bắt đầu pha P2; không chặn tầng B |
| 2 | [15]…[19] bộ nhớ agent, đồ thị mã, giao thức ngữ cảnh, MCP, toàn vẹn ngữ cảnh | chưa viết | chỉ ảnh hưởng quy trình AI, không ảnh hưởng thời gian chạy | như trên |
| 3 | [20 §4]…[20 §11] chi tiết các gói ngành (WTR, PWR-X, TEL, HLT, ECO, SUP, EMG, STR) và ma trận liên ngành | chưa viết | khung (SPF) đã có ở §3.10; gói cụ thể chưa có hợp đồng | pha P11…P13 |
| 4 | ánh xạ mã lỗi B → C ở §3.14 | đề xuất (**U**) | chỉ khi nâng cấp | kiểm với [03 §9.1.3] khi làm bước 2 của đường nâng cấp |
| 5 | hồ sơ BTL: số liệu nền tảng miễn phí (Render, Atlas, Netlify) | **W** ghi nhận 2026-11-18 | thay đổi chính sách làm đổi cách deploy | kiểm lại trang giá trước khi deploy (§7.2) |
| 6 | phiên bản thư viện ở §2.1 | dòng đã tra (**W**), bản vá chốt khi cài | – | ghi bản đã cài vào README; không dùng `^`, `~`, `latest` |
| 7 | đề bài BTL (`BTL.pptx`, 6 slide) | đã đọc; không có tiêu chí chấm chi tiết | thang chấm thật có thể khác ma trận AC | hỏi giảng viên (B0 việc 4) |

### 10.2 [B] Rủi ro, điểm mở và giả định của tầng B (nguồn [21 §14])

#### 10.2.1 Rủi ro · [21 §14.1]

Xác suất và ảnh hưởng: T thấp, V vừa, C cao (**U**: đánh giá chủ quan của người viết, nhóm cập nhật theo thực tế).

| # | Rủi ro | Xác suất | Ảnh hưởng | Biện pháp | Chủ | Dấu hiệu sớm |
|---|---|---|---|---|---|---|
| BR1 | đề tài ngoài danh sách bị giảng viên từ chối | V | C | xin chấp thuận bằng văn bản ở tuần 0; phương án dự phòng đổi lớp vỏ sang đề tài "Diễn đàn hỏi đáp" trên cùng mô hình dữ liệu ([21 §2.5] hàng 1) | TV1 | chưa có trả lời sau 3 ngày |
| BR2 | giảng viên cấm hoặc hạn chế dùng AI | V | V | áp dụng [21 §11.5] hàng 11 bất kể; hỏi sớm bằng văn bản; mọi người đọc và hiểu mã | TV1 | thông báo của giảng viên |
| BR3 | thành viên không giải thích được code của mình | V | C | ghi chú vấn đáp trong mỗi PR; tập vấn đáp; bài tập sửa trực tiếp ([21 §11.5] hàng 12) | từng chủ lát cắt | trả lời sai > 20% ngân hàng câu hỏi |
| BR4 | phân công không khớp lịch sử Git (dồn commit, commit hộ) | V | C | tác giả commit là chủ lát cắt; ≥ 3 commit mỗi tuần; đối chiếu `git shortlog` hằng tuần ([21 §11.5] hàng 4, 5, 7) | TV1 | một người có ít commit ở hai tuần liên tiếp |
| BR5 | Render ngủ làm hỏng demo | C | V | làm nóng, biểu ngữ khởi động, phương án B và C ([21 §10.4]) | TV1 | lần đầu mở bản deploy chậm hơn 30 giây |
| BR6 | chính sách gói miễn phí đổi hoặc hết hạn mức | V | V | kiểm lại trang giá trước khi deploy; phương án B (Compose) luôn sẵn sàng; chỉ một dịch vụ Render ([21 §10.4] hàng 5) | TV1 | email thông báo của nền tảng |
| BR7 | Atlas tạm dừng sau 30 ngày không hoạt động; danh sách IP mở `0.0.0.0/0` | V | V | nhắc bấm tiếp tục cụm trước hạn một tuần; mật khẩu mạnh; vai chỉ `readWrite` một CSDL; TLS | TV1 | cụm ở trạng thái Paused |
| BR8 | lộ bí mật (`.env`, chuỗi kết nối, khóa JWT) | V | C | [21 §7.6], [21 §9.5]; quét bí mật trong CI; đổi bí mật ngay khi nghi ngờ | TV1 | công cụ quét báo cáo |
| BR9 | XSS đánh cắp refresh token ở `localStorage` | T | C | CSP chặt, cấm `dangerouslySetInnerHTML`, xoay vòng và phát hiện dùng lại, thu hồi khi đổi mật khẩu ([21 §7.1]) | TV1 | báo cáo CSP trong console |
| BR10 | phình phạm vi (bản đồ, tải ảnh, email) | C | V | giữ [21 §4.5]; đóng băng tính năng 5 ngày trước hạn ([21 §11.4]) | TV1 | nhánh mới ngoài danh sách điểm cuối |
| BR11 | lệch số đếm `voteCount`, `commentCount` vì không có giao dịch | V | T | `$inc` sau khi ghi; `db:recount`; test BT37, BT38 | TV4 | số đếm khác số bản ghi |
| BR12 | `docs/API.md`, `docs/limits.json` lệch với mã | V | V | BT63, BT64 chạy trong CI | TV2 | test đồng bộ đỏ |
| BR13 | phiên bản gói mang nhãn **U** gây hỏng khi nâng cấp | V | V | chốt phiên bản chính xác ở lần cài đầu; ghi vào README; không nâng cấp trong hai tuần cuối | TV1 | `npm ci` lỗi |
| BR14 | thành viên rời nhóm hoặc nghỉ dài | T | C | bảng cắt giảm ở [21 §11.2]; phân công lại ghi vào README và lịch sử | TV1 | một người im lặng quá 5 ngày |
| BR15 | tìm kiếm chậm khi dữ liệu lớn (regex không dùng chỉ mục) | T | T | chấp nhận dưới 10 000 phản ánh; nâng lên chỉ mục `$text` hoặc Atlas Search sau khi đo (BO9) | TV4 | RP7 có `q` chậm hơn 1 giây |

#### 10.2.2 Điểm mở · [21 §14.2]

Mỗi điểm mở có đề xuất xử lý; số thứ tự **được tham chiếu** từ các mục trước ([21 §4.5], [21 §7.3], [21 §7.5], [21 §10.3]).

| # | Điểm mở | Đề xuất khởi đầu | Khi nào quyết |
|---|---|---|---|
| BO1 | đề tài ngoài danh sách 16 đề tài có được chấp nhận không | xem [21 §2.5] hàng 1 | tuần 0 |
| BO2 | quy định về dùng AI | xem [21 §2.5] hàng 2 | tuần 0 |
| BO3 | AU1 trả 409 khi email trùng nên lộ email nào đã đăng ký | chấp nhận ở BTL; muốn tránh phải trả phản hồi chung và gửi email xác nhận (cần dịch vụ gửi thư) | sau BTL |
| BO4 | không có quên mật khẩu, xác thực hai lớp, đăng nhập mạng xã hội | ngoài phạm vi ([21 §4.5] hàng 5); mở rộng khi vào City OS | sau BTL |
| BO5 | refresh token ở `localStorage` chịu rủi ro XSS | nếu giao diện và API cùng "site" (ví dụ qua proxy `/api` cùng tên miền gốc) thì chuyển sang cookie `HttpOnly`, `Secure`, `SameSite`; nền tảng miễn phí hiện cho khác miền nên không áp dụng được | khi có tên miền chung |
| BO6 | Atlas phải mở `0.0.0.0/0` | giữ nguyên ở BTL; muốn thu hẹp cần IP đầu ra cố định (trả phí) | sau BTL |
| BO7 | ping giữ thức có vi phạm điều khoản Render không | không dựa vào ping cho cả học kỳ; chỉ dùng 24 giờ trước buổi bảo vệ sau khi đọc điều khoản | tuần 5 |
| BO8 | kho giới hạn tốc độ nằm trong bộ nhớ: không chia sẻ giữa các bản sao, mất khi khởi động lại | đủ cho một bản sao; nhiều bản sao dùng Redis như City OS | khi tăng quy mô |
| BO9 | tìm kiếm: `searchKey` và regex, hay chỉ mục `$text`, hay Atlas Search | giữ `searchKey`; đo trên dữ liệu thật rồi quyết | tuần 5 |
| BO10 | phiên bản gói nhãn **U** | chốt ở lần cài đầu ở tuần 0: `bcryptjs`, `zod`, `vitest`, `@testing-library/*`, `@vitejs/plugin-react`, `@tailwindcss/vite`, `react-redux`, `tsx`, `eslint`, `typescript-eslint`, `playwright`, `gitleaks`, ảnh `nginx-unprivileged` | tuần 0 |
| BO11 | danh mục khu vực hành chính của Hà Nội sau cải cách 2025 | hồ sơ chỉ dùng **khu vực mẫu**; muốn dùng danh mục chính thức thì nạp từ nguồn của cơ quan có thẩm quyền | trước demo công khai |
| BO12 | tải ảnh lên | dùng liên kết ảnh ở BTL ([21 §4.5] hàng 1) | sau BTL |
| BO13 | phân quyền theo khu vực cho cán bộ | `users.areaId` chỉ để lọc mặc định ([21 §4.5] hàng 6) | sau BTL |
| BO14 | ngày nộp, ngày bảo vệ, hình thức nộp, yêu cầu nền tảng deploy | xem [21 §2.5] hàng 4, 5, 6 | tuần 0 |
| BO15 | tên API chính xác của React Router 8.4 (`createBrowserRouter`, `RouterProvider`, `lazy`) | kiểm theo tài liệu bản 8.4 ngay khi dựng khung giao diện | tuần 1 |
| BO16 | độ dài tối thiểu mật khẩu: NIST SP 800-63B-4 (2025) nêu tối thiểu 15 ký tự khi mật khẩu là yếu tố duy nhất (**T**: kiểm bản hiện hành) | hồ sơ BTL đặt 8 theo thông lệ bài tập; nâng lên 12 hoặc 15 nếu giảng viên yêu cầu mức bảo mật cao | tuần 1 |


### 10.3 [C] Điểm mở và quy tắc thay đổi của kiến trúc City OS (nguồn [01 §14])

*Bẫy thường gặp khi hiện thực hóa ([01 §14.1]) đã chuyển sang §8.8.*

#### 10.3.1 Điểm mở (U) và cách khép lại · [01 §14.2]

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
| 14 | Kỹ thuật lớp bản đồ động; engine 3D | thử nghiệm theo tiêu chí [01 §9.4] | P4-UI-03, P8-UI-01 |
| 15 | Timeout Cortex 2 s | đo ở BM-SIM-02 | P7-AI-01 |
| 16 | Mô hình LLM cục bộ khả dụng (ASM-22) | thử nghiệm + ghi EV | P7-AI-02 |
| 17 | Đối chiếu quy định pháp lý (ASM-21): DPIA, phân loại rủi ro AI | ý kiến pháp lý | P9-SEC-01 |
| 18 | Bảng AQI theo quyết định đã ký (EV-026) — chỉ khi vào Tier-2 | đối chiếu văn bản gốc | P10-AIR-01 |

#### 10.3.2 Quy tắc thay đổi tài liệu này · [01 §14.3]

1. Mọi thay đổi **ý nghĩa** (không chỉ chính tả) cần **change request** theo [12], có người duyệt (R-HUM) và ghi ADR nếu đổi quyết định.
2. Đổi/thêm/xóa ID ⇒ cập nhật nơi định nghĩa ở tài liệu sở hữu, chạy `id-lint` (TST-DOC-01), cập nhật [14] Phụ lục bảo toàn kiến thức (TST-DOC-03).
3. Bản vá chỉ sửa một chương cần ghi `version` (semver) và dòng changelog trong [PLAN §17].
4. Tài liệu **không chứa mã triển khai** (ADR-027); sơ đồ, giả mã, bảng, công thức là hợp lệ; hợp đồng máy-đọc nằm trong `packages/contracts`.


## Phụ lục A. Thuật ngữ và viết tắt

Định nghĩa dùng trong file này; mức tin cậy **T** trừ khi ghi khác.

| # | Thuật ngữ | Nghĩa |
|---|---|---|
| 1 | BTL | bài tập lớn của môn học; đề ở `BTL.pptx` |
| 2 | tầng B, tầng C | B: sản phẩm nộp BTL (`btl-api`); C: City OS đầy đủ (4 service, MySQL, MongoDB, Redis) |
| 3 | lát cắt dọc (S1–S4) | phần việc xuyên giao diện, API, CSDL do một người sở hữu |
| 4 | REST | kiểu thiết kế API dùng tài nguyên, phương thức HTTP và mã trạng thái |
| 5 | access token, refresh token | token truy cập sống ngắn (JWT, 900 s); token làm mới sống dài (7 ngày), ngẫu nhiên, lưu băm, xoay vòng |
| 6 | JWT, HS256, ES256, JWKS | JWT: chuỗi có chữ ký mang claim; HS256: HMAC-SHA-256 (một khóa chung); ES256: ECDSA P-256 (khóa công khai và riêng); JWKS: tập khóa công khai công bố qua HTTP |
| 7 | bcrypt, Argon2id | hàm băm mật khẩu có muối và hệ số công việc; bcrypt chỉ dùng 72 byte đầu |
| 8 | RBAC | kiểm soát truy cập theo vai (`guest`, `citizen`, `officer`, `admin`) |
| 9 | CORS | cơ chế trình duyệt cho phép hay chặn gọi API khác nguồn |
| 10 | CSP | chính sách an toàn nội dung (tiêu đề HTTP) |
| 11 | ODM, ORM | ánh xạ đối tượng–tài liệu (Mongoose) hoặc đối tượng–quan hệ (Prisma, Sequelize) |
| 12 | replica set `rs0` | cụm MongoDB nhiều nút (ở tầng C dùng tên `rs0`) |
| 13 | Atlas M0, Render, Netlify | nền tảng miễn phí cho CSDL, API, giao diện tĩnh (tầng B) |
| 14 | Compose, hồ sơ (profile) | công cụ dựng nhiều container; hồ sơ chọn nhóm dịch vụ cùng chạy |
| 15 | idempotent | thao tác lặp lại nhiều lần cho kết quả như một lần (PUT, DELETE, `Idempotency-Key`) |
| 16 | outbox | ghi sự kiện vào bảng cùng giao dịch dữ liệu rồi mới chuyển phát lên bus |
| 17 | Redis Streams | cấu trúc nhật ký của Redis dùng làm bus sự kiện, phân phối ít nhất một lần |
| 18 | World State | trạng thái thế giới của mô phỏng; mỗi trường có một chủ ghi |
| 19 | run | một lần chạy mô phỏng tất định: cùng đầu vào và phiên bản ⇒ cùng kết quả bit-đúng |
| 20 | Cortex | thành phần AI điều khiển trong tập hành động an toàn (tầng C) |
| 21 | SPF | khung gói ngành (Sector Pack Framework) |
| 22 | SLA, `slaHours`, `dueAt` | hạn xử lý của một loại sự cố tính bằng giờ; thời điểm đến hạn của một phản ánh |
| 23 | TTL | thời gian sống; hết hạn thì bản ghi tự xóa |
| 24 | DPIA | đánh giá tác động bảo vệ dữ liệu |
| 25 | GEH, MMS | GEH: thống kê so sánh lưu lượng mô phỏng với đo đạc; MMS: phương pháp nghiệm chế tạo để kiểm hội tụ |
| 26 | p95 | phân vị thứ 95 của thời gian phản hồi |
| 27 | **C**, **W**, **T**, **U** | nhãn kiểm chứng: đã tính lại, đã tra online, kiến thức giáo trình, chưa kiểm chứng |
| 28 | G0…G5, G-A…G-F | cổng của City OS (PLAN §3.2); cổng tuần của tầng B ([21 §11.4]) |

## Phụ lục B. Họ ID, nguồn và truy vết

### B.1 [B+C] Họ ID và tài liệu sở hữu

Định nghĩa của mỗi ID nằm **một nơi duy nhất** (tài liệu sở hữu); file này chỉ dùng lại.

| # | Họ ID | Nghĩa | Tài liệu sở hữu |
|---|---|---|---|
| 1 | REQ-F-*, REQ-N-* | yêu cầu chức năng, phi chức năng | [07] |
| 2 | MOD-* | module | [01 §5] |
| 3 | API-*, API-WS-*, API-SIM-*, API-CRT-* | điểm cuối | [01 §8], [03 §7] |
| 4 | E-* | mã lỗi | [03 §9.1] |
| 5 | HCOS_* | biến môi trường tầng C | [03 §3], sổ ở [03 §13] |
| 6 | BTL_*, VITE_BTL_* | biến môi trường tầng B | [21 §9.2] |
| 7 | AU1…HL2 | 40 điểm cuối tầng B | [21 §6.4] |
| 8 | AC01…AC24, BT01…BT65 | ma trận nghiệm thu, bộ test tầng B | [21 §12] |
| 9 | B1…B11 | quyết định thiết kế tầng B | [21 §3.2] |
| 10 | EVT-*, DAT-* | sự kiện, tập dữ liệu | [10], [08] (chưa viết) |
| 11 | KPI-*, BM-* | chỉ số, benchmark | [13] (chưa viết), [09 §7] |
| 12 | INV-*, TST-* | bất biến, test | [02], [09] |
| 13 | ADR-*, ASM-*, EV-*, RISK-* | quyết định, giả định, bằng chứng, rủi ro | [14] (chưa viết); một phần ở [01 §13.3] |
| 14 | RUL-*, STD-* | quy tắc agent, chuẩn mã | [AGENTS_RULES §5], [CODING_STANDARDS] |
| 15 | P0…P13, P*-*-* | pha, task | [PLAN] |
| 16 | G0…G5 | cổng | [PLAN §3.2] |

### B.2 [B+C] Các phần đã ghép từ tài liệu nguồn

Bảng dưới do script ghép sinh ra: mỗi dòng là một khối trích, số mục trong file này và nguồn của nó.

| # | Mục trong file này | Tầng | Tiêu đề | Nguồn |
|---|---|---|---|---|
| 1 | §1.2 | B | Điều khoản của đề bài (trích từ BTL.pptx) | [21 §2] |
| 2 | §1.3 | B+C | Đối chiếu đề bài với City OS và các quyết định B1…B11 | [21 §3] |
| 3 | §1.4 | C | Mục đích, phạm vi và nguyên tắc kiến trúc của City OS | [01 §1] |
| 4 | §2.2 | C | Quy tắc pin và nền tảng | [03 §1] |
| 5 | §2.3 | C | Gói JavaScript/TypeScript và Python của backend | [03 §1] |
| 6 | §2.4 | C | Quyết định kiến trúc (ADR) và nơi áp dụng | [01 §13.3] |
| 7 | §3.1 | B | Sản phẩm Cổng phản ánh: vai trò, lát cắt dọc, màn hình, máy trạng thái | [21 §4] |
| 8 | §3.3 | C | Bối cảnh hệ thống City OS | [01 §2] |
| 9 | §3.4 | C | Dịch vụ, kho dữ liệu, giao tiếp và topology triển khai | [01 §4] |
| 10 | §3.5 | C | Danh mục module (MOD) và quyền sở hữu | [01 §5] |
| 11 | §3.6 | C | World State: chủ ghi duy nhất, staging, commit, snapshot, kho dữ liệu | [01 §6] |
| 12 | §3.7 | C | Event bus: hai bus, phong bì, topology, ngữ nghĩa | [01 §7] |
| 13 | §3.8 | C | Event bus: stream, phong bì, ngữ nghĩa phân phối, outbox, idempotency (tham số chi tiết) | [03 §7] |
| 14 | §3.9 | C | Runtime AI: Cortex, vòng quyết định, LLM adapter, lý thuyết trò chơi | [01 §10] |
| 15 | §3.10 | C | Khung gói ngành (Sector Pack Framework) | [20 §1] |
| 16 | §3.11.1 | C | Chế độ lỗi và suy giảm có kiểm soát (kiến trúc) | [01 §11.3] |
| 17 | §3.11.2 | C | Thử lại, backoff, ngắt mạch (tham số) | [03 §9] |
| 18 | §3.13.1 | C | Cờ tính năng, phiên bản hóa, tất định số học | [01 §11] |
| 19 | §3.14.1 | B+C | Đường nâng cấp theo hồ sơ BTL (nguyên văn) | [21 §3.3] |
| 20 | §4.2 | B | MongoDB và Mongoose: 7 collection, quan hệ, chỉ mục, toàn vẹn, dữ liệu mẫu | [21 §5] |
| 21 | §4.3 | C | MySQL 8.4: lược đồ hcos_core và hcos_ingest | [03 §5] |
| 22 | §4.4 | C | MongoDB 8.0 (hcos_ts): danh mục tập, trường đo, nạp lô idempotent | [03 §6] |
| 23 | §4.5 | C | Redis 8.10: không gian khóa và ngân sách bộ nhớ | [03 §7.4] |
| 24 | §4.6 | C | Lưu giữ dữ liệu | [03 §10.1] |
| 25 | §5.2 | B | API REST của btl-api: quy ước, danh sách, mã lỗi, 40 điểm cuối, đối tượng trả về | [21 §6] |
| 26 | §5.3 | C | API của City OS: quy ước, danh mục API-*, WebSocket, ma trận quyền | [01 §8] |
| 27 | §5.4 | C | Mô hình lỗi và danh mục mã E-* | [03 §9.1] |
| 28 | §5.5 | C | Kênh thời gian thực (WebSocket) và HTTP nội bộ giữa các service | [03 §7] |
| 29 | §6.1 | C | Mô hình đe dọa và quyền riêng tư của City OS | [01 §11] |
| 30 | §6.2 | B | Xác thực và bảo mật của btl-api: mật khẩu, JWT, RBAC, đầu vào, OWASP, tiêu đề, CORS, bí mật | [21 §7] |
| 31 | §6.3 | C | Tham số bảo mật của City OS: JWT, phiên, cookie, Argon2id, chống dò, tiêu đề, phân quyền, đầu vào, bí mật | [03 §8] |
| 32 | §6.4 | C | Giới hạn tốc độ | [03 §9] |
| 33 | §7.1 | B | Cấu hình, biến môi trường, Compose, README, kiểm bí mật, lệnh npm, CI | [21 §9] |
| 34 | §7.2 | B | Triển khai lên Internet: Atlas, Render, Netlify | [21 §10] |
| 35 | §7.3 | C | Bố cục repo City OS và lệnh chuẩn | [03 §2] |
| 36 | §7.4 | C | Cấu hình và biến môi trường HCOS_* của City OS | [03 §3] |
| 37 | §7.5 | C | Docker Compose của City OS: hồ sơ, mạng, cổng, volume, thứ tự khởi động, cứng hóa, tài nguyên | [03 §4] |
| 38 | §7.6.1 | C | Nguyên tắc và đường đi của tín hiệu | [03 §11.1] |
| 39 | §7.6.2 | C | Log | [03 §11.2] |
| 40 | §7.6.3 | C | Truyền ngữ cảnh vết | [03 §11.3] |
| 41 | §8.3 | B | Tổ chức nhóm, hợp đồng giữa lát cắt, kế hoạch sáu tuần, quy tắc Git, vùng ghi | [21 §11] |
| 42 | §8.4 | C | Lộ trình dựng City OS: pha P0…P13 và cổng G0…G5 | [PLAN §3] |
| 43 | §None | C | P0: bảng task và danh sách kiểm đóng | [PLAN §4] |
| 44 | §None | C | P1: bảng task, làn song song, điểm mở | [PLAN §5] |
| 45 | §8.6 | B | Bẫy đã biết khi dựng tầng B (đọc trước khi viết mã) | [21 §9.8] |
| 46 | §8.8 | C | Bẫy thường gặp khi hiện thực hóa City OS (agent PHẢI đọc) | [01 §14.1] |
| 47 | §8.9.2 | B | Gói nộp và lịch đếm ngược | [21 §13.5] |
| 48 | §9.1 | B | Nghiệm thu và kiểm thử tầng B: ma trận AC, định nghĩa xong, danh mục BT01–BT65, bằng chứng | [21 §12] |
| 49 | §9.2 | C | Chiến lược kiểm thử City OS và tháp kiểm thử | [09 §1] |
| 50 | §9.3 | C | Kiểm chứng cấu hình bảo mật | [03 §8.13] |
| 51 | §10.2 | B | Rủi ro, điểm mở và giả định của tầng B | [21 §14] |
| 52 | §10.3 | C | Điểm mở và quy tắc thay đổi của kiến trúc City OS | [01 §14] |
| 53 | §C.4 | C | Cặp tác giả và người rà soát | [AGENTS_RULES §4.2] |
| 54 | §C.5 | C | Prompt vai backend (R-BE) | [22 §3.7] |
| 55 | §C.6 | C | Mẫu bàn giao và báo cáo trung thực | [22 §4.3] |

## Phụ lục C. Làm việc với AI coding agent

Phụ lục này dành cho trường hợp giao việc dựng backend cho AI (khi giảng viên cho phép với tầng B; luôn áp dụng với tầng C). Nguyên tắc: **agent không phải nguồn sự thật**; nguồn sự thật là file này và các tài liệu được trỏ tới.

### C.1 [B+C] Thứ tự đọc cho một phiên dựng backend

| # | Đọc | Để làm gì |
|---|---|---|
| 1 | mục 0.2 đến 0.4 | biết mình đang ở tầng nào, nhãn, quy ước |
| 2 | chương 2 phần tầng được giao | **chỉ** dùng thư viện và phiên bản đã pin; muốn thêm gói phải xin |
| 3 | chương 3 và chương 4 của tầng đó | ranh giới lớp, chủ ghi dữ liệu, lược đồ |
| 4 | chương 5 và chương 6 | hợp đồng API, mã lỗi, quyền, quy tắc bảo mật |
| 5 | chương 7 | biến môi trường, lệnh, Compose |
| 6 | chương 8: **bước được giao** | việc làm theo thứ tự, lệnh kiểm "xong", bẫy |
| 7 | chương 9: test của bước | viết test **trước** hoặc cùng lúc, không sau |
| 8 | chương 10 | điểm mở liên quan; gặp điểm mở thì **dừng và hỏi**, không tự chọn rồi coi như đã chốt |

### C.2 [B+C] Mẫu giao việc (tầng B)

```text
VAI: backend (btl-api).  BƯỚC: <B6>.
ĐỌC TRƯỚC (đúng thứ tự): mục 0.2–0.4; chương 2 [B]; chương 4 [B] bảng <User, RefreshToken>;
                          chương 5 [B] nhóm <AU>; chương 6 [B] mục xác thực; chương 8 bước <B6>.
VIỆC: <dán nguyên danh sách "Việc làm" của bước>
VÙNG GHI: services/btl-api/src/modules/<auth>/** và services/btl-api/src/shared/<auth>/**.
          Không sửa tệp ngoài vùng này; cần sửa thì dừng và nói rõ lý do.
RÀNG BUỘC: dùng đúng phiên bản đã pin; không thêm gói chưa có trong bảng công nghệ;
           import tương đối có đuôi .js; không để bí mật trong tệp; không ghi mật khẩu hay token vào nhật ký;
           mọi giá trị do bạn tự đặt gắn nhãn U.
KIỂM "XONG": <dán nguyên mục "Kiểm xong">; lint và typecheck sạch; test của bước xanh.
BÁO CÁO TRUNG THỰC: liệt kê tệp đã đổi, lệnh đã chạy và kết quả thật; nêu điều CHƯA làm hoặc CHƯA chắc;
                    không viết "xong" khi chưa chạy lệnh kiểm.
```

### C.3 [B+C] Quy tắc cứng cho agent

| # | Quy tắc | Nghĩa với backend | Nơi đọc |
|---|---|---|---|
| 1 | không bịa | không tự nghĩ ra tên hàm thư viện, tên biến môi trường, mã lỗi, đường dẫn API; không có trong tài liệu thì hỏi | [AGENTS_RULES §5.2] (RUL-11…20) |
| 2 | hợp đồng chỉ đổi qua yêu cầu thay đổi | đổi tên trường, mã lỗi, đường dẫn là đổi hợp đồng: mở yêu cầu, không sửa lặng lẽ | [AGENTS_RULES §5.3] (RUL-21…28) |
| 3 | bí mật và chuỗi cung ứng | không đưa bí mật vào Git, nhật ký, ảnh Docker; không thêm gói không rõ nguồn; pin phiên bản | [AGENTS_RULES §5.4] (RUL-29…38) |
| 4 | dữ liệu và riêng tư | không lấy dữ liệu cá nhân thật làm dữ liệu mẫu; che trường nhạy cảm ở nhật ký | [AGENTS_RULES §5.5] (RUL-39…46) |
| 5 | vận hành và bàn giao | báo cáo trung thực, có lệnh và kết quả; không tự merge | [AGENTS_RULES §5.7] (RUL-57…64) |
| 6 | không tự khen | không tuyên bố "đã kiểm" khi chưa chạy; không hạ ngưỡng test để qua | [AGENTS_RULES §5.1] (RUL-01…10) |

### C.4 [C] Cặp tác giả và người rà soát (nguồn [AGENTS_RULES §4.2])

Quy tắc chung (RUL-04): tác giả **không** rà soát, không chuyển trạng thái và không ký cổng cho chính mình; người rà soát phải ở **phiên khác** và không xem ngữ cảnh làm việc của tác giả ngoài những gì có trong PR và thẻ task.

| Tác giả (vai) | Phạm vi | Rà soát bắt buộc | Kiểm tự động bắt buộc |
|---|---|---|---|
| R-SIM | lõi mô phỏng, gói ngành | R-QA; C-PHYS gắn cờ công thức và đơn vị | TST-INV-*, TST-DET-*, `no-wallclock`, `import-graph` |
| R-BE | `svc-api`, `svc-ingest`, CSDL, xác thực | R-REV (xác thực, API, CSDL, SSRF) và R-QA | TST-SEC-01…09, TST-CON-*, TST-INT-01, TST-INT-02 |
| R-FE | `apps/**` | R-QA; R-REV khi chạm xác thực, CSP, lưu trữ trình duyệt | TST-E2E-*, TST-SEC-07 |
| R-DATA | dữ liệu, tham số, connector | R-REV (giấy phép, ADR-050, riêng tư) và R-QA | TST-INT-05, `id-lint` |
| R-AI | Cortex, adapter LLM, Council | R-REV và R-QA | TST-AI-01…06 |
| R-DEV | compose, CI, quan sát | R-REV | TST-INT-10, TST-DOC-04, TST-SEC-05, TST-SEC-06, TST-SEC-09 |
| R-QA | kiểm thử, golden, benchmark | R-ARCH (thiết kế) và vai chủ module liên quan (tính đúng của kỳ vọng) | `id-lint`; đối chiếu golden với băm trạng thái |
| R-ARCH | hợp đồng, tài liệu, ADR | R-REV | TST-CON-04, `id-lint`, `plan-lint` |
| R-REV | công cụ và báo cáo bảo mật | R-ARCH | kiểm tra tự động của `tools/security/**` |
| R-INT | không viết mã sản phẩm | R-HUM kiểm chọn lọc nhật ký merge | nhật ký merge |


### C.5 [C] Prompt vai backend (R-BE) (nguồn [22 §3.7])

```text
=== PROMPT VAI: R-BE ===
VAI: R-BE. Sứ mệnh: svc-api, svc-ingest, CSDL, xác thực, phía dịch vụ của bus.
AREA CHỦ TRÌ: DB, AUT, API; BUS (cùng R-SIM); ING (cùng R-DATA); SCN (phần API).
VÙNG GHI GỘP: services/svc-api/prisma/**; services/svc-ingest/migrations/**; infra/db/**; services/*/bus/**; services/svc-api/src/** (gồm auth/ và scenarios/); services/svc-ingest/**. Task chỉ dùng phần thuộc AREA của task.
CHỈ QUA CR: packages/contracts/**.
CẤM GHI: services/svc-sim/**; apps/**; infra/** (trừ infra/db/**).
ĐƯỢC LÀM: viết API theo hợp đồng đã có; migration THÊM (không phá hủy); gọi service khác qua hợp đồng.
TUYỆT ĐỐI KHÔNG: sửa hợp đồng; chạm CSDL của service khác (AP-11, RUL-25); lưu bí mật; tự cài đặt mật mã (RUL-32); truy vấn thô (raw) khi chưa qua R-REV; trả dữ liệu lớp L2 cho vai dưới ROLE-PLANNER (RUL-42); viết thuật toán mô phỏng.
PHẢI HỎI: R-ARCH khi cần endpoint hay trường mới (mở CR); R-REV khi thêm phụ thuộc mới hoặc truy vấn thô. Mọi thay đổi ở services/svc-api/src/auth/** BẮT BUỘC R-REV rà (RUL-32). Migration phá hủy cần Hiếu.
RÀ SOÁT BỞI: R-REV (xác thực, API, CSDL, SSRF) và R-QA.
KIỂM TỰ ĐỘNG TRƯỚC KHI XIN RÀ SOÁT: TST-SEC-01…09, TST-CON-*, TST-INT-01, TST-INT-02 và bốn lint cốt lõi.
DoD API: schema đã có trong packages/contracts/openapi/ (thiếu thì CR); lỗi trả về dạng problem+json với mã E-*; kiểm quyền theo ROLE ở server (TST-SEC-01).
BẰNG CHỨNG BÀN GIAO: OpenAPI khớp mã; TST-CON-* và TST-SEC-01…04 xanh.
```


### C.6 [C] Mẫu bàn giao và báo cáo trung thực (nguồn [22 §4.3])

```text
=== MẪU 3 — BÀN GIAO VÀ BÁO CÁO TRUNG THỰC (8 mục; mục trống ghi "không có") ===
Task {…} ; Vai {…} ; Phiên {…} ; UTC {…} ; Trạng thái hiện tại {…}
1. Việc đã làm: {danh sách tệp đổi và băm commit}
2. Kiểm đã chạy: {mỗi dòng: lệnh ; kết quả ; mã thoát ; đường dẫn báo cáo}
3. Kiểm chưa chạy: {tên kiểm ; lý do}
4. Sai khác so với nghiệm thu: {điều kiện nghiệm thu chưa đạt hoặc đạt một phần}
5. Mục U còn mở: {giá trị ; nhãn ; nơi chốt}
6. Câu hỏi mở: {câu hỏi ; người cần trả lời}
7. Ngoại lệ đã dùng: {mã ngoại lệ ; phạm vi}
8. Rủi ro và việc kế tiếp: {mã RISK nếu có ; task kế tiếp đề xuất}
Tuyên bố: "sẵn sàng rà soát" hoặc "chưa sẵn sàng vì …". KHÔNG dùng chữ "xong".
```
