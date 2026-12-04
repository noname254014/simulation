# HANOI CITY OS — CÁC TÀI LIỆU CÒN LẠI (MỘT FILE DUY NHẤT)

> Bản dựng ngày 2026-11-18. Tệp này gộp **mọi tài liệu chưa viết** của bộ đặc tả thành một tệp Markdown; mỗi tài liệu bắt đầu bằng một tiêu đề cấp 1 (`# NN — …`) và giữ nguyên mục lục, mã định danh, bảng của chính nó. Các tài liệu đã giao trước đó (01, 02, PLAN, AGENTS_RULES, CODING_STANDARDS, 07, 09, 20 §0–§3, bản nháp 03 §0–§10) **không** lặp lại ở đây.
> Tài liệu chưa có trong bản này được liệt kê "đang viết"; chúng sẽ được **nối thêm vào chính tệp này** ở bản sau.

## Trạng thái các tài liệu trong tệp

| # | Tài liệu | Trạng thái | KB | Ghi chú |
|---|---|---|---|---|
| 03 | 03_TECHNICAL_SPECS — phần cuối (§11 quan sát, §12 chuỗi cung ứng và CI, §13 quyết định và điểm mở) | đang viết, sẽ nối ở bản sau | – | nối vào bản nháp s0–s10 đã gửi ngày 14–16/11 |
| 08 | 08_DATA_DICTIONARY — từ điển dữ liệu (DAT-*) | đang viết, sẽ nối ở bản sau | – |  |
| 10 | 10_MODULE_CONTRACTS — hợp đồng module (EVT-*, MOD-*) | đang viết, sẽ nối ở bản sau | – |  |
| 11 | 11_DATA_PIPELINE_AND_SCENARIOS — đường ống và kịch bản (PIPE-*, SCN-*) | đang viết, sẽ nối ở bản sau | – |  |
| 12 | 12_WORKFLOWS — quy trình làm việc (WF-01…48) | đang viết, sẽ nối ở bản sau | – |  |
| 13 | 13_METRICS_ALERTS_BENCH — chỉ số, cảnh báo, benchmark (MET-*, ALR-*, BM-*) | đang viết, sẽ nối ở bản sau | – |  |
| 14 | 14_DECISIONS_AND_ASSUMPTIONS — ADR, giả định, bằng chứng, rủi ro | đang viết, sẽ nối ở bản sau | – |  |
| 15 | 15–19 — bộ nhớ AI, đồ thị mã, giao thức ngữ cảnh, MCP, toàn vẹn ngữ cảnh | đang viết, sẽ nối ở bản sau | – |  |
| 20 | 20_SECTOR_PACKS — phần còn lại (§4–§11) | đang viết, sẽ nối ở bản sau | – |  |
| 21 | 21_BTL_PROFILE — Hồ sơ BTL (đề bài cuối kỳ) | **có trong tệp này** | 163 | viết theo BTL.pptx |

Đã có 1 trên 10 khối.

---

# 21 — HỒ SƠ BTL · Hanoi City OS

## 0. Điều khiển tài liệu

| Trường | Giá trị |
|---|---|
| doc_id | DOC-21 |
| file | 21_BTL_PROFILE.md |
| version | 1.0.0 |
| status | Draft-for-approval (người duyệt: R-HUM = Hiếu) |
| date | 2026-11-18 |
| depends_on | `BTL.pptx` (6 slide, đính kèm 2026-11-16; xem §2), [01 §4] (kiến trúc triển khai), [01 §9] (kiến trúc frontend), [01 §11.1] (bảo mật), [03 §1.2] và [03 §1.3] (pin), [03 §3] (cấu hình), [03 §8] (bảo mật), [CODING_STANDARDS §12.5] và STD-97…99 (Git, PR, quét bí mật), [AGENTS_RULES §3] (vùng ghi), [PLAN §1.1] và [PLAN §2.1] |
| contract_version | CV-1 |
| owner_role | R-ARCH (thiết kế), R-REV (nghiệm thu), R-HUM (chốt đề tài và phân công) |
| audience | nhóm 3–4 sinh viên làm bài tập lớn, AI coding agent hỗ trợ, người chấm (qua README và báo cáo) |
| reads_next | 07, 09, PLAN (các bản vá ở Phụ lục B) |

**Cách đọc.** Từ khóa **PHẢI / KHÔNG ĐƯỢC / NÊN / CÓ THỂ** là quy phạm. Nhãn kiểm chứng như ở [03 §0]: **C** = đã tính lại bằng script, **W** = đã tra cứu online (nguồn ở §15), **T** = kiến thức giáo trình chưa kiểm lại, **U** = chưa kiểm chứng (VERIFY-BEFORE-USE: phải kiểm chứng trước khi dùng). Mọi giá trị số do tài liệu này **đặt ra** là điểm khởi đầu mang nhãn **U**, được chốt khi nhóm chạy thật. Tài liệu này **không** định nghĩa họ ID dùng chung (dùng cột `#`); tham chiếu tới nó có dạng `[21 §n]`. Không có mã nguồn trong tài liệu: chỉ bảng, giả mã, sơ đồ và khai báo cấu hình.

---

## 1. Mục đích, phạm vi, thứ bậc

### 1.1 Mục đích

Bài tập lớn cuối kỳ (BTL) yêu cầu một nhóm 3–4 sinh viên làm **một ứng dụng web fullstack** có thể bảo vệ trực tiếp: mỗi người giải thích được code của mình ở cả giao diện lẫn máy chủ. Hanoi City OS đầy đủ (mô phỏng đa tác tử, lõi Python, Redis, MySQL, hàng chục tài liệu) lớn hơn nhiều so với điều một buổi bảo vệ có thể kiểm và điều một sinh viên có thể giải thích hết. **Hồ sơ BTL** là phần **nhỏ nhất nhưng trọn vẹn** của tầm nhìn City OS mà:

| # | Mục tiêu | Cách đạt |
|---|---|---|
| 1 | thỏa **từng** điều khoản bắt buộc và điều khoản nâng cao của đề bài bằng đúng chữ của đề (Vite, React Router, Context, Redux Toolkit, Express, Mongoose, JWT, bcrypt, phân quyền, deploy) | §3, §8, §6, §5, §7, §10 |
| 2 | chia được thành 3–4 **chức năng dọc** (giao diện → API → CSDL), mỗi người một chức năng có đủ thêm, sửa, xóa | §4.2, §11 |
| 3 | chạy được trên máy sinh viên và trên Internet với chi phí 0 | §9, §10 |
| 4 | về sau được City OS hấp thụ mà không viết lại từ đầu | §3.3 |

### 1.2 Phạm vi

| Có trong hồ sơ BTL | Không có (thuộc City OS đầy đủ, tài liệu 01–20) |
|---|---|
| ứng dụng "Cổng phản ánh đô thị Hà Nội": đăng ký, đăng nhập, phản ánh sự cố, xử lý, bình luận, bình chọn, thống kê, quản trị danh mục và người dùng | mô phỏng giao thông, ngập, dân số; lõi Python; Cortex; lý thuyết trò chơi |
| `apps/btl-web` (Vite), `services/btl-api` (Express), MongoDB qua Mongoose, `compose.btl.yaml` | `svc-api` (NestJS), `svc-ingest`, `svc-sim`, `svc-cortex`, MySQL, Redis, bus, hồ sơ `observability`, sao lưu |
| 7 collection có quan hệ, JWT, bcrypt, 4 vai, deploy miễn phí | Argon2id, JWKS nội bộ, giới hạn tốc độ nhiều tầng, kiểm toán MySQL |
| README, báo cáo, slide, kịch bản demo, bộ câu hỏi vấn đáp | bộ test PERF, BM, golden, thang điểm tin cậy |

### 1.3 Thứ bậc khi mâu thuẫn

| # | Phạm vi áp dụng | Thứ tự ưu tiên |
|---|---|---|
| 1 | **trong** hồ sơ BTL (thư mục `apps/btl-web`, `services/btl-api`, `infra/btl`) | (1) điều khoản của đề bài ở §2 (đó là thang chấm); (2) tài liệu này; (3) các tài liệu còn lại và [CODING_STANDARDS] |
| 2 | **ngoài** hồ sơ BTL | các tài liệu 01–20 như [PLAN §1.3]; tài liệu này **không** đổi kiến trúc City OS |
| 3 | ngoại lệ so với tài liệu khác | chỉ những điểm ở §3.1 cột "Giải pháp"; mỗi ngoại lệ có phạm vi (đường dẫn) và **không** lan sang City OS |

---

## 2. Điều khoản của đề bài (trích từ BTL.pptx)

Bảng trong mục này là **bản trích trung thành** của sáu slide; chỗ nào tài liệu suy ra thêm thì ghi nhãn **U**.

### 2.1 Yêu cầu kỹ thuật (slide 1)

Nhóm 3–4 sinh viên xây dựng một ứng dụng web fullstack. Mục 1–5 bắt buộc; mục 6 là phần nâng cao cho nhóm muốn điểm cao.

| # | Mục của đề | Nội dung đề bài | Bắt buộc | Nhóm phải chứng minh bằng |
|---|---|---|---|---|
| 1 | Frontend React | Vite, React Router, tối thiểu 6 màn hình, giao diện responsive | có | mã dùng Vite; ≥ 6 màn hình chạy được; ảnh chụp 3 độ rộng (§12.4) |
| 2 | Quản lý state | Context cho đăng nhập; Redux Toolkit hoặc Zustand | có | `AuthContext` và store Redux Toolkit (§8.3) |
| 3 | Backend Express | REST API đúng method và mã trạng thái; middleware xử lý lỗi | có | bảng API (§6.4) và test mã trạng thái (§12.3) |
| 4 | MongoDB | Mongoose, tối thiểu 3 collection, có quan hệ giữa các collection | có | 7 collection và `populate` (§5) |
| 5 | Git và README | commit đều; README hướng dẫn chạy; không lộ `.env` | có | lịch sử Git, README (§9.4), quét bí mật (§9.5) |
| 6 | Nâng cao | JWT, bcrypt, phân quyền; deploy lên Internet | không (cộng điểm) | §7 và §10 |

### 2.2 Chia nhóm và phân công (slide 2–3)

| # | Quy định | Hệ quả cho tài liệu này |
|---|---|---|
| 1 | mỗi nhóm 3–4 sinh viên; sinh viên tự đăng ký; chưa có nhóm sau hạn thì giảng viên ghép ngẫu nhiên; có trưởng nhóm | §11.1 chia theo 4 lát cắt, §11.2 cho nhóm 3 người |
| 2 | phân công **theo chức năng**: mỗi người làm trọn một chức năng từ giao diện qua API tới CSDL | lát cắt dọc, không chia theo tầng (§4.2) |
| 3 | **không** chia kiểu "người làm frontend, người làm backend, người viết báo cáo" | mỗi người viết chương báo cáo của lát cắt mình (§13.1) |
| 4 | mỗi người tối thiểu một chức năng có đủ thêm, sửa, xóa | cột "CRUD chứng minh" (§11.1) |
| 5 | phân công ghi rõ trong README, khớp với lịch sử commit | §9.4 mục 8; §11.5 quy tắc 2, 7 |
| 6 | khi bảo vệ mỗi thành viên giải thích được code của mình ở cả frontend và backend | §11.5, §13.4 |
| 7 | nhóm 3 người: chia phần của TV4 cho TV2 và TV3; tuần đầu cả nhóm thống nhất danh sách API và mô hình dữ liệu | §11.2; §5 và §6 là bản dự thảo để thống nhất |

Đề bài kèm ví dụ nhóm 4 người đề tài "Đặt sân thể thao" (TV1 người dùng và đăng nhập kèm JWT, deploy; TV2 quản lý sân; TV3 đặt sân theo khung giờ; TV4 tìm kiếm, lịch sử, thống kê). §11.1 dùng đúng khuôn này.

### 2.3 Bảo vệ và nộp bài (slide 6)

| # | Quy định | Ghi chú |
|---|---|---|
| 1 | lịch bảo vệ do giảng viên thông báo sau | ngày chưa biết (**U**; §2.5 hàng 5) |
| 2 | mỗi nhóm demo rồi trả lời câu hỏi; demo trên máy hoặc trên bản đã deploy nếu nhóm làm phần nâng cao | §10.4 (khởi động lạnh) |
| 3 | mỗi thành viên tự trình bày chức năng mình làm | §13.3 |
| 4 | nộp trước buổi bảo vệ: báo cáo, link repo, slide; link deploy nếu có | §13.1, §13.2 |

### 2.4 Tiêu chí đánh giá (slide 6)

Điểm các thành viên trong cùng một nhóm **có thể khác nhau**.

| # | Tiêu chí của đề | Bằng chứng trong hồ sơ này |
|---|---|---|
| 1 | mức độ hoàn thành chức năng theo đề tài | §4.2, §12.2 |
| 2 | chất lượng kỹ thuật: quản lý state, thiết kế API, mô hình dữ liệu | §8.3, §6, §5 |
| 3 | giao diện, trải nghiệm người dùng, responsive | §8.4, §12.4 |
| 4 | báo cáo, README, lịch sử Git | §13.1, §9.4, §11.5 |
| 5 | phần nâng cao (JWT, deploy): cộng thêm điểm | §7, §10 |
| 6 | điểm cá nhân theo đóng góp và khả năng trả lời câu hỏi | §11.5, §13.4 |

### 2.5 Điều chưa rõ (cần hỏi giảng viên)

| # | Câu hỏi | Vì sao quan trọng | Việc làm | Nhãn |
|---|---|---|---|---|
| 1 | đề tài ngoài danh sách 16 đề tài gợi ý có được chấp nhận không | "Cổng phản ánh đô thị" **không** nằm trong danh sách; nếu bị từ chối thì mất cả đề tài | gửi email xin chấp thuận kèm mô tả một đoạn trước khi làm; phương án dự phòng: đổi lớp vỏ miền sang đề tài số 14 "Diễn đàn hỏi đáp sinh viên" trên **cùng** mô hình dữ liệu (phản ánh → câu hỏi, khu vực → môn học, danh mục → thẻ, xử lý → trả lời được chọn) | **U** |
| 2 | quy định về dùng AI hỗ trợ viết code | điểm cá nhân tính theo khả năng trả lời câu hỏi | hỏi bằng văn bản; trong khi chờ, áp dụng §11.5 (chủ lát cắt phải giải thích được mọi dòng) | **U** |
| 3 | cách tính "tối thiểu 6 màn hình" (trang hay route) | tránh bị trừ điểm | làm ≥ 9 màn hình riêng biệt (§4.3) | **U** |
| 4 | hình thức nộp (hệ thống học tập hay email), định dạng báo cáo | tránh nộp sai | hỏi; dùng PDF và liên kết repo công khai hoặc cấp quyền đọc | **U** |
| 5 | ngày nộp và ngày bảo vệ | quyết định lịch 6 tuần ở §11.4 | lùi lịch từ ngày bảo vệ | **U** |
| 6 | có yêu cầu nền tảng deploy cụ thể không | §10 giả định nền tảng miễn phí | hỏi; nếu có, thay cột "Lựa chọn chính" ở §10.2 | **U** |

---

## 3. Quyết định định hướng

### 3.1 Đối chiếu đề bài với thiết kế City OS

| # | Điều khoản của đề | Thiết kế City OS hiện tại | Lệch | Giải pháp cho hồ sơ BTL (ngoại lệ có phạm vi) |
|---|---|---|---|---|
| 1 | Frontend: Vite, React Router, ≥ 6 màn hình, responsive | `web` và `ops-console` dùng Next.js 16.4.x làm host; React Router 8.4 chạy client-only trong OS shell ([01 §9]) | **có** | ứng dụng mới `apps/btl-web` là SPA Vite, không Next.js; React Router 8.4 làm bộ định tuyến chính |
| 2 | Context cho đăng nhập; Redux Toolkit hoặc Zustand | Redux Toolkit 2.13 giữ cả phiên (slice `session`) | nhẹ | `AuthContext` giữ phiên; Redux Toolkit giữ dữ liệu máy chủ và trạng thái giao diện (§8.3) |
| 3 | Backend Express | `svc-api` là NestJS 12 (nền Express); `svc-ingest` là Express 5.3 nội bộ | **có** | `services/btl-api` là Express 5.3 thuần, không NestJS |
| 4 | Mongoose ≥ 3 collection có quan hệ | Mongoose 9.11 đã dùng (STD-66) nhưng các tập chính là chuỗi thời gian | một phần | 7 collection quan hệ bằng `ObjectId` (§5) |
| 5 | Git, README, không lộ `.env` | STD-97…99; `secret-scan` ([CODING_STANDARDS §12.5]); `.env` không commit ([01 §9]) | không | thêm mẫu README (§9.4) và danh sách kiểm (§9.5) |
| 6 | JWT, bcrypt, phân quyền, deploy | JWT (jose), **Argon2id**, RBAC `ROLE-*`; chưa có deploy lên Internet | **có** (bcrypt, deploy) | bcrypt cho hồ sơ BTL, ghi nhãn thuật toán trong bản ghi để nâng lên Argon2id (§7.1); deploy miễn phí (§10) |
| 7 | nhóm 3–4 người, phân công theo chức năng dọc | PLAN chia việc theo AREA (UI, API, DB…) cho AI agent | **có** | vùng ghi theo thư mục lát cắt (§11.6; bản vá ở Phụ lục B hàng 1, 5) |
| 8 | mỗi người giải thích được code cả FE và BE | AI viết, R-REV rà ([AGENTS_RULES]) | tinh thần | quy tắc "chủ lát cắt" và ghi chú vấn đáp trong mỗi PR (§11.5) |

### 3.2 Quyết định B1…B11

Mỗi quyết định sẽ được [14] nhận làm ADR khi viết tài liệu đó; ở đây dùng nhãn tạm `B#`.

| # | Quyết định | Phương án đã loại | Lý do | Đảo ngược |
|---|---|---|---|---|
| B1 | hồ sơ BTL là **sản phẩm độc lập** trong cùng repo (`btl-web`, `btl-api`, `compose.btl.yaml`), không sửa lõi City OS | (a) xây BTL trong `svc-api` và `web`: sai chữ "Express" và "Vite", khó giải thích; (b) đổi cả City OS sang Express và Vite: viết lại [01], [03], [CODING_STANDARDS] | giữ tài liệu đã duyệt nguyên vẹn; sinh viên giải thích được một hệ thống nhỏ | dễ: xóa ba thư mục, lõi không đổi |
| B2 | đề tài là **Cổng phản ánh đô thị Hà Nội** | chọn thẳng một đề tài trong danh sách (không gắn City OS) | tái dùng miền "citizen report" của City OS (P9, `citizen_reports`); có đủ vai trò, quan hệ, thống kê | trung bình: đổi sang đề tài 14 (§2.5 hàng 1) |
| B3 | frontend: Vite 8.x, React 19.3.x, React Router 8.4, Redux Toolkit 2.13, Tailwind 4.3, TypeScript 6.0.x; mọi pin còn lại theo [03 §1.3] | Next.js (sai đề); Bootstrap (đã dành cho `ops-console`; một hệ CSS mỗi app, ADR-012) | tái dùng pin đã kiểm; Vite 8 là dòng hiện hành (**W**, §15 hàng 2) | dễ |
| B4 | state: `AuthContext` cho phiên; Redux Toolkit (RTK Query) cho dữ liệu máy chủ; slice cho bộ lọc, nháp biểu mẫu, giao diện | Zustand (đề cho phép nhưng City OS đã chọn Redux Toolkit); giữ phiên trong Redux | đúng chữ đề; mỗi dữ liệu có đúng một nơi giữ | dễ |
| B5 | backend: Express 5.3.x + TypeScript; mỗi lát cắt có `routes` → `controller` → `service` → `model` | NestJS; Express 4 | Express 5 tự chuyển lỗi bất đồng bộ tới middleware lỗi (**T**), giảm mã bao bọc | dễ |
| B6 | CSDL: MongoDB 8.0 + Mongoose 9.11.x, 7 collection, tham chiếu `ObjectId`, `strict` bật, `sanitizeFilter` bật | Prisma + MySQL (sai đề); nhúng toàn bộ | đề yêu cầu Mongoose và quan hệ; tránh NoSQL injection (§7.3) | khó sau khi có dữ liệu |
| B7 | mật khẩu: bcrypt qua gói thuần JS (`bcryptjs` 3.x, **U**); cost 10 ở `dev`, 12 ở `prod` nếu đo ≤ 600 ms; bản ghi có `passwordAlg` | Argon2id (đề nêu bcrypt); gói bcrypt gốc (cần biên dịch hoặc tệp dựng sẵn, dễ hỏng trên nền tảng miễn phí) | đúng chữ đề; có đường nâng cấp sang Argon2id khi vào City OS | dễ |
| B8 | phiên: access JWT HS256 15 phút + refresh token ngẫu nhiên 7 ngày, băm SHA-256, xoay vòng, phát hiện dùng lại ⇒ thu hồi cả họ | chỉ một JWT dài hạn; session phía máy chủ | đủ "JWT" mà vẫn thu hồi được; giải thích được trong vấn đáp | dễ |
| B9 | deploy: giao diện tĩnh (Netlify, Vercel hoặc Cloudflare Pages) + API Express trên Render miễn phí + MongoDB Atlas M0; dự phòng: Compose trên máy demo | một nền tảng trọn gói; VPS tự quản | miễn phí, không cần thẻ (§10.2); có đường lui khi nền tảng ngủ | dễ |
| B10 | phân công: 4 lát cắt dọc S1…S4; nhóm 3 người gộp S4 vào S2 và S3 | chia theo tầng FE/BE | đúng slide 2–3 | không đổi |
| B11 | dùng AI được phép **nếu** giảng viên không cấm (§2.5 hàng 2) và chủ lát cắt giải thích được mọi dòng; mỗi PR có "ghi chú vấn đáp" | cấm hẳn AI; để AI viết mà không rà | điểm cá nhân tính theo khả năng trả lời | dễ |

### 3.3 Đường nâng cấp lên City OS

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
## 4. Sản phẩm

### 4.1 Vai trò

| # | Mã vai | Tên | Cách có được | Được làm | Không được làm |
|---|---|---|---|---|---|
| 1 | `guest` | Khách | không đăng nhập | xem danh sách, chi tiết, bình luận, thống kê, danh mục khu vực và loại sự cố | tạo phản ánh, bình luận, bình chọn |
| 2 | `citizen` | Công dân | tự đăng ký (AU1) | tạo phản ánh; sửa và xóa phản ánh **của mình** khi còn `new`; bình luận; bình chọn; xem lịch sử của mình; sửa hồ sơ; đổi mật khẩu | chuyển trạng thái; vào trang quản trị |
| 3 | `officer` | Cán bộ xử lý | quản trị viên tạo (US2) | mọi việc của công dân; hộp thư xử lý (RP6); chuyển trạng thái (RP5); xóa bình luận vi phạm (CM4) | quản lý người dùng và danh mục; sửa nội dung phản ánh của người khác |
| 4 | `admin` | Quản trị viên | tạo bằng lệnh seed (§9.6) | mọi việc của cán bộ; thêm, sửa, xóa người dùng, khu vực, loại sự cố; sửa và xóa mọi phản ánh | xem hoặc nhận lại mật khẩu (chỉ lưu băm; không điểm cuối nào trả về) |

Đăng ký công khai **luôn** tạo `citizen`. Trường `role` trong thân yêu cầu đăng ký bị từ chối bằng 422 (chống gán thuộc tính hàng loạt; §7.3).

### 4.2 Bốn lát cắt dọc

Mỗi lát cắt là một chức năng **trọn vẹn từ giao diện qua API tới CSDL**; thư mục của lát cắt do đúng một người sở hữu (§11.6). Giờ ước lượng gồm API, giao diện, test và phần viết báo cáo của lát cắt đó; cách ước lượng ở §11.1 (**U**).

| # | Lát cắt | Chủ (nhóm 4) | Chức năng | Màn hình (§4.3) | Điểm cuối (§6.4) | Collection (§5) | CRUD chứng minh với giảng viên | Giờ (**U**) |
|---|---|---|---|---|---|---|---|---|
| S1 | Tài khoản và bảo mật | TV1 | đăng ký, đăng nhập, phiên JWT và refresh, hồ sơ, đổi mật khẩu, quản trị người dùng; **hạ tầng bảo mật dùng chung** (xác thực, phân quyền, băm mật khẩu, giới hạn tốc độ); triển khai Internet | M1, M2, M6 (phần hồ sơ), M9 | AU1–AU5, US1–US7 | `users`, `refresh_tokens` | thêm, sửa, xóa người dùng (US2, US4, US5) và sửa hồ sơ (US6) | 62 |
| S2 | Danh mục và dữ liệu mẫu | TV2 | khu vực, loại sự cố (CRUD quản trị); dữ liệu mẫu và lệnh `db:*`; tài liệu API; bộ thành phần giao diện dùng chung (bố cục, thanh điều hướng, biểu mẫu) | M10 | AR1–AR4, CT1–CT4 | `areas`, `categories` | thêm, sửa, xóa khu vực và loại sự cố (AR2–AR4, CT2–CT4) | 44 |
| S3 | Phản ánh và xử lý | TV3 | tạo, sửa, xóa phản ánh; biểu mẫu ba bước với **nháp trong Redux**; trang chi tiết; luồng trạng thái; hộp thư cán bộ | M4 (phần thông tin và trạng thái), M5, M7 | RP1–RP6 | `reports` | thêm, sửa, xóa phản ánh (RP1, RP3, RP4) | 46 |
| S4 | Tương tác, tìm kiếm, thống kê | TV4 | **S4a:** bình luận, bình chọn, lịch sử của tôi. **S4b:** danh sách có tìm kiếm, lọc, phân trang; thống kê | S4a: bảng bình luận và nút bình chọn trong M4, tab lịch sử trong M6. S4b: M3, M8 | S4a: CM1–CM4, VT1–VT2, RP8. S4b: RP7, ST1–ST4 | `comments`, `votes`, đọc `reports` | thêm, sửa, xóa bình luận (CM2–CM4) | 52 |

Hai chỗ giao nhau giữa các lát cắt được tách **theo tệp** để không đụng nhau: (1) trang chi tiết M4 do S3 sở hữu và nhúng hai thành phần của S4a (`CommentsPanel`, `VoteButton`); (2) trang hồ sơ M6 do S1 sở hữu và nhúng thành phần `MyReportsTab` của S4a. Mô-đun `reports` ở API chia hai thư mục con: `reports-write` (S3: RP1–RP6) và `reports-query` (S4: RP7, RP8).

### 4.3 Màn hình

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

### 4.4 Máy trạng thái của phản ánh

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

### 4.5 Ngoài phạm vi

| # | Hạng mục | Lý do không làm | Cách mở rộng sau |
|---|---|---|---|
| 1 | tải ảnh lên | cần kho lưu trữ; đĩa của dịch vụ miễn phí không bền | nhập **liên kết** ảnh (tối đa 3); sau này dùng dịch vụ lưu ảnh có chữ ký tải lên |
| 2 | bản đồ | thêm phụ thuộc và rủi ro tiến độ | giữ `lat`, `lng` đã làm tròn; thêm bản đồ ở bản sau |
| 3 | thông báo email hoặc đẩy | cần hạ tầng gửi thư | thêm hàng đợi gửi thư khi vào City OS |
| 4 | thời gian thực (WebSocket) | không có trong đề | làm mới theo chu kỳ bằng RTK Query (`pollingInterval`) ở màn hình M7 nếu cần |
| 5 | quên mật khẩu, đăng nhập mạng xã hội, xác thực hai lớp | cần email hoặc nhà cung cấp ngoài | mở rộng sau; ghi ở §14 điểm mở 4 |
| 6 | phân quyền theo khu vực cho cán bộ | tăng số nhánh kiểm thử | `users.areaId` chỉ dùng để lọc mặc định ở hộp thư |
| 7 | đa ngôn ngữ | giao diện tiếng Việt là đủ | tách chuỗi sang tệp ngôn ngữ khi cần |

---

## 5. Mô hình dữ liệu (Mongoose)

### 5.1 Nguyên tắc

| # | Nguyên tắc | Giá trị khởi đầu |
|---|---|---|
| 1 | CSDL MongoDB 8.0 (Atlas M0 cũng chạy 8.0; §15 hàng 6), tên CSDL | `hcos_btl` |
| 2 | bảy collection; tên model số ít, tên collection số nhiều chữ thường | `User→users`, `Area→areas`, `Category→categories`, `Report→reports`, `Comment→comments`, `Vote→votes`, `RefreshToken→refresh_tokens` |
| 3 | tùy chọn schema | `timestamps: true`; `versionKey: false`; `strict: true`; **không** dùng `strict: false` ở đâu cả |
| 4 | tùy chọn toàn cục | `sanitizeFilter: true` (loại toán tử `$` trong giá trị người dùng đưa vào bộ lọc); `strictQuery: true` |
| 5 | biểu diễn JSON trả ra | `_id` đổi thành `id` (chuỗi 24 ký tự hex); bỏ `passwordHash`, `searchKey`, `__v` |
| 6 | giao dịch nhiều tài liệu | **không dùng** (Compose chạy Mongo đơn nút, không bật tập bản sao); thứ tự ghi được thiết kế để lỗi giữa chừng không làm lộ dữ liệu sai (§5.9) |
| 7 | chỉ mục | tạo bằng lệnh `db:indexes`; `autoIndex` bật ở `development` và `test`, **tắt** ở `production` (biến `BTL_AUTO_INDEX`, §9.2) |
| 8 | thời gian | lưu UTC (`Date`); hiển thị theo múi giờ trình duyệt; gom theo ngày ở thống kê dùng `Asia/Ho_Chi_Minh` |
| 9 | giới hạn trường | các bảng 5.3–5.9 là **nguồn duy nhất**; API và giao diện cùng đọc tệp `docs/limits.json` (TV2 giữ) trong test đồng bộ (§12.3) |

### 5.2 Sơ đồ quan hệ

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

Chú giải: `1 ──< n` là quan hệ một–nhiều bằng tham chiếu `ObjectId`; `statusHistory` **nhúng** trong `reports` (§5.7).

### 5.3 Collection `users`

| # | Trường | Kiểu | Bắt buộc | Ràng buộc | Mặc định | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | `email` | String | có | chữ thường, cắt khoảng trắng, 5–254 ký tự, khớp `^[^\s@]+@[^\s@]+\.[^\s@]+$` | – | duy nhất |
| 2 | `passwordHash` | String | có | 60 ký tự (băm bcrypt) | – | `select: false`; không bao giờ đưa vào phản hồi hay nhật ký |
| 3 | `passwordAlg` | String | có | giá trị duy nhất hiện nay `bcrypt` | `bcrypt` | cho phép băm lại sang Argon2id khi chuyển lên City OS (§3.3 hàng 1) |
| 4 | `fullName` | String | có | cắt khoảng trắng, 2–80 ký tự | – | |
| 5 | `phone` | String | không | khớp `^0[0-9]{9}$` (10 chữ số bắt đầu bằng 0) hoặc `^\+84[0-9]{9}$` (**U**: số di động Việt Nam) | rỗng | thông tin cá nhân; chỉ chủ tài khoản và admin thấy |
| 6 | `role` | String | có | một trong `citizen`, `officer`, `admin` | `citizen` | |
| 7 | `status` | String | có | một trong `active`, `locked` | `active` | `locked`: không đăng nhập được, token hiện có bị từ chối |
| 8 | `areaId` | ObjectId | không | tham chiếu `areas` | rỗng | cán bộ: khu vực phụ trách (lọc mặc định ở M7) |
| 9 | `avatarUrl` | String | không | URL `https`, tối đa 500 ký tự | rỗng | |
| 10 | `lastLoginAt` | Date | không | – | rỗng | cập nhật khi đăng nhập thành công |
| 11 | `createdAt`, `updatedAt` | Date | tự động | – | – | `timestamps` |

### 5.4 Collection `areas`

| # | Trường | Kiểu | Bắt buộc | Ràng buộc | Mặc định | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | `code` | String | có | khớp `^[A-Z0-9_]{2,20}$` | – | duy nhất; **bất biến** sau khi tạo |
| 2 | `name` | String | có | 2–80 ký tự | – | |
| 3 | `description` | String | không | tối đa 300 ký tự | rỗng | |
| 4 | `isActive` | Boolean | có | – | `true` | `false`: ẩn khỏi biểu mẫu mới, vẫn hiển thị ở phản ánh cũ |

### 5.5 Collection `categories`

| # | Trường | Kiểu | Bắt buộc | Ràng buộc | Mặc định | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | `code` | String | có | khớp `^[A-Z0-9_]{2,24}$` | – | duy nhất; bất biến |
| 2 | `name` | String | có | 2–60 ký tự | – | |
| 3 | `group` | String | có | một trong `traffic`, `flooding`, `environment`, `infrastructure`, `safety`, `other` | `other` | nhóm lớn để thống kê; ánh xạ sang miền của City OS khi nâng cấp (§3.3 hàng 4) |
| 4 | `slaHours` | Integer | có | 1–720 | 72 | số giờ mục tiêu để xử lý; sinh `reports.dueAt` |
| 5 | `description` | String | không | tối đa 300 ký tự | rỗng | |
| 6 | `isActive` | Boolean | có | – | `true` | như `areas` |

### 5.6 Collection `reports`

| # | Trường | Kiểu | Bắt buộc | Ràng buộc | Mặc định | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | `title` | String | có | cắt khoảng trắng, 5–120 ký tự | – | |
| 2 | `description` | String | có | 10–2000 ký tự | – | |
| 3 | `categoryId` | ObjectId | có | tham chiếu `categories` đang `isActive` lúc tạo | – | |
| 4 | `areaId` | ObjectId | có | tham chiếu `areas` đang `isActive` lúc tạo | – | |
| 5 | `addressText` | String | không | 3–200 ký tự | rỗng | |
| 6 | `lat`, `lng` | Number | không | cùng có hoặc cùng không; `lat` trong [-90, 90], `lng` trong [-180, 180]; **làm tròn 3 chữ số thập phân** (xấp xỉ 110 m) khi lưu | rỗng | riêng tư: không lưu tọa độ chính xác; khớp ô 100 m của `citizen_reports` ([03 §6.4]) |
| 7 | `imageUrls` | Array của String | không | tối đa 3 phần tử; mỗi phần tử URL `https` tối đa 500 ký tự | rỗng | không tải ảnh lên (§4.5 hàng 1) |
| 8 | `isAnonymous` | Boolean | có | – | `false` | `true`: khách và công dân khác thấy "Ẩn danh"; cán bộ và admin vẫn thấy người gửi |
| 9 | `status` | String | có | một trong `new`, `received`, `in_progress`, `resolved`, `rejected` | `new` | thay đổi **chỉ** qua RP5 (§4.4) |
| 10 | `statusHistory` | Array nhúng | có | phần tử `{from, to, byUserId, note, at}`; không có `_id` riêng | mảng rỗng | mỗi phản ánh tối đa vài phần tử nên nhúng (§5.9 hàng 9) |
| 11 | `reporterId` | ObjectId | có | tham chiếu `users` | – | không đổi sau khi tạo |
| 12 | `assigneeId` | ObjectId | không | tham chiếu `users` có vai `officer` hoặc `admin` | rỗng | đặt khi `new` → `received` |
| 13 | `resolutionNote` | String | không | tối đa 1000 ký tự | rỗng | ghi chú của lần chuyển sang `resolved` hoặc `rejected` |
| 14 | `dueAt` | Date | có | `createdAt` + `slaHours` của loại sự cố × 3 600 000 ms | tính khi tạo | tính lại khi đổi loại lúc còn `new` |
| 15 | `resolvedAt` | Date | không | – | rỗng | đặt khi sang `resolved`, xóa khi mở lại |
| 16 | `voteCount` | Integer | có | ≥ 0 | 0 | bộ đếm phi chuẩn hóa (§5.8) |
| 17 | `commentCount` | Integer | có | ≥ 0 | 0 | bộ đếm phi chuẩn hóa |
| 18 | `searchKey` | String | có | chữ thường, bỏ dấu, gộp khoảng trắng | tính khi lưu | `select: false`; dùng cho tìm kiếm (§6.2) |

Cách tính `searchKey`: ghép `title`, `description`, `addressText` bằng một khoảng trắng; chuẩn hóa Unicode về dạng NFD; bỏ mọi dấu tổ hợp (khoảng mã U+0300 đến U+036F); thay `đ` và `Đ` bằng `d`; hạ chữ thường; gộp mọi dãy khoảng trắng về một khoảng trắng. Lý do không dùng chỉ mục `$text`: hành vi của chỉ mục văn bản với chữ Việt có dấu chưa được kiểm (**U**), còn cách này **xác định** và dễ giải thích khi vấn đáp; đánh đổi là tìm kiếm chứa chuỗi bằng biểu thức chính quy không dùng được chỉ mục (chấp nhận ở quy mô dưới 10 000 phản ánh).

### 5.7 Collection `comments`, `votes`, `refresh_tokens`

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

### 5.8 Chỉ mục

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

### 5.9 Toàn vẹn tham chiếu, phi chuẩn hóa

MongoDB **không** tự kiểm khóa ngoại; mọi quy tắc dưới đây do tầng service thực hiện và có test (§12.3).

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

### 5.10 Dữ liệu mẫu (seed)

| # | Tập | Số lượng | Nội dung | Nhãn |
|---|---|---|---|---|
| 1 | người dùng | 1 admin, 2 cán bộ, 6 công dân | email dạng `admin@btl.local`, `officer1@btl.local`, `citizen1@btl.local`…; mật khẩu lấy từ biến môi trường (§9.2), **không** nằm trong mã | – |
| 2 | khu vực | 8 | Hoàn Kiếm, Ba Đình, Đống Đa, Cầu Giấy, Hai Bà Trưng, Hà Đông, Long Biên, Tây Hồ: địa danh quen thuộc dùng làm **khu vực mẫu**, **không** khẳng định đơn vị hành chính hiện hành | **U**; VERIFY-BEFORE-USE: nạp danh mục chính thức trước buổi demo công khai |
| 3 | loại sự cố | 8 | `POTHOLE` (infrastructure, 72 h), `FLOOD` (flooding, 24 h), `JAM` (traffic, 48 h), `SIGNAL` (traffic, 24 h), `WASTE` (environment, 48 h), `AIR` (environment, 120 h), `STREETLIGHT` (infrastructure, 72 h), `SAFETY` (safety, 24 h) | **U** |
| 4 | phản ánh | 60 | phân bố trạng thái 20 `new`, 10 `received`, 12 `in_progress`, 12 `resolved`, 6 `rejected`; thời điểm tạo rải đều 45 ngày gần nhất; nội dung sinh từ khuôn câu tiếng Việt | – |
| 5 | bình luận, bình chọn | khoảng 120 và 200 | gắn ngẫu nhiên có nguồn cố định | – |
| 6 | hạt giống ngẫu nhiên | `20261117` | cùng hạt giống ⇒ cùng bộ dữ liệu (demo tái lập được) | **U** |

Lệnh `db:seed` **từ chối chạy** khi `NODE_ENV=production` trừ khi `BTL_ALLOW_SEED=true`; thêm dữ liệu vào CSDL đã có dữ liệu bị từ chối trừ khi có cờ `--reset` (xóa toàn bộ bảy collection rồi nạp lại).

---

## 6. API REST

### 6.1 Quy ước chung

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
| 13 | giới hạn tốc độ | bật `standardHeaders`, tắt `legacyHeaders`; khi vượt: 429 kèm `Retry-After`; số liệu ở §7.5 |
| 14 | Express 5 | `req.query` chỉ đọc (**T**) ⇒ kết quả kiểm lưu ở `res.locals.input`; ký tự đại diện đường dẫn phải có tên (`/*tên`); lỗi trong hàm bất đồng bộ tự chuyển tới middleware lỗi (không cần bao `try/catch`) |

### 6.2 Danh sách: phân trang, lọc, sắp xếp, tìm kiếm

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
| 9 | `role`, `status` (US1) | như §5.3 | rỗng | lọc người dùng |

`meta` của danh sách: `{ page, limit, total, totalPages, hasNext }`; `total` đếm bằng `countDocuments` với cùng bộ lọc (chính xác; chấp nhận ở quy mô dưới 100 000 bản ghi).

Danh sách trả **bản tóm tắt** phản ánh: `id, title, summary` (200 ký tự đầu của `description`), `category{id,code,name}`, `area{id,code,name}`, `status`, `voteCount`, `commentCount`, `createdAt`, `dueAt`, `reporter{displayName}`; không có `statusHistory`, không có `imageUrls` ngoài ảnh đầu tiên (`thumbnailUrl`).

### 6.3 Mã lỗi và ánh xạ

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

### 6.4 Danh mục điểm cuối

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
| RP2 | `GET /reports/:id` | G (đăng nhập tùy chọn) | – | 200 `{ report, viewer }` (§6.5) | 400, 404 | S3 |
| RP3 | `PATCH /reports/:id` | chủ khi `new`; A | tập con của trường RP1 | 200 `{ report }` | 403 `NOT_OWNER`; 404; 409 `INVALID_STATE` | S3 |
| RP4 | `DELETE /reports/:id` | chủ khi `new`; A | – | 204; xóa kèm bình luận và bình chọn | 403 `NOT_OWNER`; 404; 409 `INVALID_STATE` | S3 |
| RP5 | `POST /reports/:id/status` | O, A | `to`, `note?` (bắt buộc ở các lần chuyển ghi trong §4.4) | 200 `{ report }` | 404; 409 `INVALID_TRANSITION`; 422 thiếu ghi chú | S3 |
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

### 6.5 Đối tượng trả về và luồng chính

`viewer` của RP2 (chỉ có nghĩa khi đã đăng nhập; khách nhận tất cả `false`): `{ isOwner, canEdit, canDelete, hasVoted, canChangeStatus, allowedTransitions }`, trong đó `allowedTransitions` lấy từ bảng §4.4 theo trạng thái hiện tại và vai của người xem. Thông tin người gửi trong `report.reporter`: `{ displayName }` cho mọi người; `{ id, displayName, email, phone }` chỉ cho cán bộ và admin (RP2, RP6); khi `isAnonymous` là `true`, khách và công dân khác thấy `displayName` = "Ẩn danh".

| # | Luồng | Các bước |
|---|---|---|
| 1 | đăng nhập | AU2 ⇒ so khớp bcrypt (khi email không tồn tại vẫn so với một băm giả để thời gian phản hồi không lộ email có hay không) ⇒ cấp access JWT 15 phút và refresh token ngẫu nhiên 32 byte (mã hóa base64url) ⇒ lưu băm SHA-256 của refresh token cùng `familyId` mới ⇒ trả `AuthResult` |
| 2 | gọi API khi access token hết hạn | mọi điểm cuối đăng nhập trả 401 `TOKEN_EXPIRED` ⇒ giao diện gọi AU3 **một lần** (khóa chống gọi song song, §8.3) ⇒ nhận cặp token mới ⇒ thử lại yêu cầu ban đầu một lần ⇒ nếu AU3 lỗi, xóa phiên và chuyển tới M1 |
| 3 | làm mới | AU3 ⇒ tìm theo băm; không thấy ⇒ 401 `REFRESH_INVALID`; thấy nhưng `revokedAt` đã đặt ⇒ **thu hồi cả họ** và 401 `REFRESH_REUSED`; hợp lệ ⇒ đặt `revokedAt` và `replacedByHash` cho token cũ, tạo token mới cùng `familyId`, trả cặp mới |
| 4 | tạo phản ánh | RP1 ⇒ kiểm schema ⇒ kiểm `categoryId`, `areaId` tồn tại và đang hoạt động ⇒ làm tròn `lat`, `lng` ⇒ tính `dueAt`, `searchKey` ⇒ ghi với `status: new`, `statusHistory` rỗng, bộ đếm 0 ⇒ 201 |
| 5 | chuyển trạng thái | RP5 ⇒ kiểm vai ⇒ tra bảng §4.4 ⇒ cập nhật có điều kiện (`status` hiện tại phải đúng giá trị đọc được) kèm thêm phần tử `statusHistory` ⇒ không khớp bản ghi thì phân biệt 404 (không tồn tại) và 409 (đã đổi trạng thái) ⇒ trả phản ánh mới |
| 6 | bình chọn | VT1 ⇒ chủ phản ánh ⇒ 403; thêm bản ghi `votes` (khóa duy nhất) ⇒ nếu tạo mới thì `$inc` `voteCount` +1; nếu đã có (lỗi trùng) thì giữ nguyên ⇒ trả số đếm hiện tại |
| 7 | xóa phản ánh | RP4 ⇒ kiểm chủ và `new` (hoặc A) ⇒ xóa phản ánh ⇒ xóa các `comments` và `votes` của nó ⇒ 204 |
## 7. Xác thực, phân quyền, bảo mật

### 7.1 Mật khẩu, JWT, refresh token

| # | Mục | Giá trị khởi đầu | Ghi chú |
|---|---|---|---|
| 1 | thuật toán băm mật khẩu | bcrypt qua gói thuần JavaScript `bcryptjs` 3.x (**U**: chốt khi cài lần đầu; không cần biên dịch nên dựng được trên Render và Docker Alpine) | B7; đề bài nêu bcrypt |
| 2 | chi phí (`BTL_BCRYPT_COST`) | 10 ở `development`; 12 ở `production` **nếu** một lần băm đo được ≤ 600 ms trên máy chủ thật, nếu không giữ 10; 4 ở `test` | đo bằng `npm run bench:bcrypt` (§9.6); OWASP khuyến nghị hệ số công việc từ 10 trở lên (**T**) |
| 3 | độ dài mật khẩu | 8 đến 72 **byte** UTF-8 | bcrypt chỉ dùng 72 byte đầu; vượt thì trả 422 thay vì cắt im lặng |
| 4 | quy tắc nội dung | không trùng với email; không nằm trong danh sách 20 mật khẩu phổ biến nhất (**U**: danh sách cố định do TV1 chọn); **không** bắt buộc ký tự đặc biệt | ưu tiên độ dài hơn thành phần ký tự (NIST SP 800-63B; **T**); mức tối thiểu 8 là thông lệ bài tập, bản 63B-4 nêu mức cao hơn cho mật khẩu một yếu tố (§14 điểm mở 16) |
| 5 | lưu trữ | chỉ `passwordHash` (chuỗi bcrypt đã chứa hệ số và muối) và `passwordAlg = bcrypt` | không bao giờ lưu, ghi nhật ký hay trả mật khẩu gốc |
| 6 | so khớp | hàm so sánh của thư viện (thời gian không phụ thuộc vị trí khác biệt); email không tồn tại vẫn so với một băm giả cố định cùng hệ số | tránh lộ email nào có tài khoản qua độ trễ |
| 7 | băm lại khi đăng nhập | nếu `passwordAlg` khác thuật toán mục tiêu hoặc hệ số trong chuỗi băm thấp hơn `BTL_BCRYPT_COST` hiện hành thì băm lại và ghi đè | đường nâng cấp sang Argon2id (§3.3 hàng 1) |
| 8 | access token | JWT ký HS256 bằng `BTL_JWT_SECRET` (≥ 32 byte ngẫu nhiên, sinh bằng `openssl rand -base64 48`); thư viện `jose` 6.2.x ([03 §1.3] hàng 15) | sống `BTL_ACCESS_TTL_S` = 900 s |
| 9 | claim | `iss` = `hcos-btl`, `aud` = `hcos-btl-web`, `sub` = id người dùng, `role` (chỉ để hiển thị), `iat`, `exp`, `jti` = UUID | `role` trong token **không** là nguồn quyền |
| 10 | kiểm token | cố định `algorithms` = `HS256` (chặn `alg: none` và nhầm khóa); kiểm `iss`, `aud`, `exp` với dung sai đồng hồ 5 s; sau đó **tải người dùng từ CSDL**: không có hoặc `locked` thì chặn; vai trò dùng để phân quyền lấy **từ CSDL** | khóa tài khoản hay đổi vai có hiệu lực ngay; đánh đổi một truy vấn mỗi yêu cầu đăng nhập |
| 11 | vì sao HS256 mà không ES256 như City OS | ở hồ sơ BTL **một** dịch vụ vừa ký vừa kiểm; ES256 và JWKS nội bộ của City OS ([03 §8]) phục vụ nhiều dịch vụ cùng kiểm token | đổi sang ES256 khi vào City OS |
| 12 | refresh token | 32 byte từ bộ sinh ngẫu nhiên mật mã của Node, mã hóa base64url; **chỉ lưu SHA-256 (hex)** trong `refresh_tokens`; sống `BTL_REFRESH_TTL_DAYS` = 7 ngày; **xoay vòng** mỗi lần dùng; dùng lại token cũ ⇒ thu hồi cả họ | B8; luồng ở §6.5 hàng 1–3 |
| 13 | giữ token ở trình duyệt | access token: **bộ nhớ** (biến module `tokenStore`, không `localStorage`); refresh token: `localStorage`, khóa `btl.rt` | giao diện và API khác miền nên cookie cross-site bị nhiều trình duyệt chặn; rủi ro XSS được giảm bằng CSP chặt (§7.5), cấm `dangerouslySetInnerHTML`, thời hạn ngắn, xoay vòng và thu hồi khi đổi mật khẩu |
| 14 | nhiều tab | giao diện lấy khóa Web Locks (`navigator.locks`, tên `btl-refresh`) rồi **đọc lại** `btl.rt`: nếu tab khác đã xoay vòng thì dùng token mới, không gọi AU3 nữa (**T**) | tránh tự kích hoạt phát hiện dùng lại khi mở nhiều tab |
| 15 | đăng xuất | AU4 thu hồi họ; xóa `btl.rt`; xóa bộ nhớ đệm RTK Query và nháp phản ánh | |

### 7.2 Phân quyền theo vai (RBAC)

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

### 7.3 Đầu vào, chống tiêm, chống gán thuộc tính hàng loạt

| # | Mối đe dọa | Biện pháp |
|---|---|---|
| 1 | tiêm toán tử NoSQL (`{ "$gt": "" }` ở trường email) | kiểm schema ép **kiểu chuỗi** cho mọi trường văn bản; Mongoose `sanitizeFilter: true`; không bao giờ đưa nguyên `req.body` hay `req.query` vào bộ lọc |
| 2 | biểu thức chính quy do người dùng đưa vào (`q`) | chuẩn hóa như `searchKey`, **thoát** mọi ký tự đặc biệt của regex, giới hạn 100 ký tự; không truyền regex thô |
| 3 | gán thuộc tính hàng loạt (`role`, `status`, `reporterId`, `voteCount`) | schema `strict` từ chối trường lạ bằng 422; mỗi điểm cuối chỉ nhận danh sách trường **được liệt kê** ở §6.4; `role` và `status` chỉ đổi qua US2, US4 |
| 4 | thân quá lớn hoặc mảng quá dài | giới hạn 100 KB; `imageUrls` ≤ 3; `limit` ≤ 50; `page × limit` ≤ 10 000 |
| 5 | URL ảnh nguy hiểm | chỉ chấp nhận `https`; API **không bao giờ tải** URL đó (không có SSRF); giao diện hiển thị bằng thẻ ảnh với `referrerPolicy="no-referrer"` và `loading="lazy"` |
| 6 | XSS lưu trữ qua tiêu đề, mô tả, bình luận | React thoát chuỗi khi hiển thị; bình luận và mô tả là **văn bản thuần**; **cấm** `dangerouslySetInnerHTML`; CSP ở §7.5 |
| 7 | lộ dữ liệu trong nhật ký và lỗi | pino che `authorization`, `password`, `currentPassword`, `newPassword`, `refreshToken`, `passwordHash`; lỗi 500 trả thông điệp chung, không ngăn xếp, không tên collection |
| 8 | dò email có tài khoản | AU2 dùng một thông điệp chung và băm giả; AU1 vẫn trả 409 khi email trùng (chấp nhận: điểm mở 3 ở §14) |
| 9 | gửi dữ liệu sai kiểu nội dung | 415 khi `Content-Type` không phải JSON; 400 khi JSON hỏng |

### 7.4 Đối chiếu OWASP API Security Top 10 (2023)

Danh sách mười rủi ro là bản 2023 (**T**; kiểm lại bản hiện hành ở §15 hàng 11 trước khi trích trong báo cáo).

| # | Rủi ro | Biện pháp trong hồ sơ | Kiểm bằng (§12.3) |
|---|---|---|---|
| 1 | API1 Phân quyền cấp đối tượng bị hỏng | kiểm chủ ở RP3, RP4, CM3, CM4; chủ tài khoản ở US6, US7; `viewer` trả cờ quyền | BT20–BT29, BT35–BT38 |
| 2 | API2 Xác thực bị hỏng | bcrypt, kiểm JWT chặt, giới hạn tốc độ AU2, xoay vòng và phát hiện dùng lại refresh token, thông điệp lỗi chung | BT01–BT09 |
| 3 | API3 Phân quyền cấp thuộc tính bị hỏng | schema `strict`; phản hồi chỉ gồm trường được phép; liên hệ người gửi chỉ cho chủ, cán bộ, admin; ẩn danh | BT42–BT44 |
| 4 | API4 Tiêu thụ tài nguyên không giới hạn | giới hạn thân, `limit`, `page`, tốc độ; `bcrypt` có hệ số hợp với CPU 0,1 của Render; Atlas M0 giới hạn 100 thao tác mỗi giây (**W**) | BT45–BT47 |
| 5 | API5 Phân quyền cấp chức năng bị hỏng | `requireRole` ở mọi điểm cuối quản trị và xử lý; kiểm bảng RBAC theo từng điểm cuối và từng vai | BT42 |
| 6 | API6 Truy cập không hạn chế vào luồng nghiệp vụ nhạy cảm | giới hạn đăng ký, bình luận, tạo phản ánh theo người dùng; bình chọn duy nhất theo cặp; cấm tự bình chọn | BT35–BT38, BT46 |
| 7 | API7 Giả mạo yêu cầu phía máy chủ (SSRF) | API không nhận URL để tải; `imageUrls` chỉ là chuỗi lưu và hiển thị ở trình duyệt | BT43 |
| 8 | API8 Cấu hình sai bảo mật | `helmet`, CORS danh sách trắng, lỗi không lộ chi tiết, `.env` không vào Git, bí mật chỉ ở biến môi trường nền tảng, `trust proxy` đúng | BT44, BT48, BT62 |
| 9 | API9 Quản lý tồn kho API kém | một phiên bản `/api/v1`; bảng §6.4 là danh mục điểm cuối; `docs/API.md` do TV2 cập nhật và PR nào thêm điểm cuối phải sửa tệp này; không có tuyến gỡ lỗi ở `production` | BT63 |
| 10 | API10 Tiêu thụ không an toàn API bên thứ ba | hồ sơ BTL **không** gọi dịch vụ ngoài nào ngoài MongoDB (TLS mặc định với `mongodb+srv`) | – |

### 7.5 Tiêu đề HTTP, CORS, giới hạn tốc độ

Giới hạn tốc độ (bộ nhớ trong tiến trình; Render miễn phí chỉ chạy một bản sao nên đủ dùng; nhiều bản sao cần kho chung như Redis của City OS: điểm mở 8):

| # | Nhóm | Cửa sổ (s) | Tối đa | Khóa đếm | Biến (§9.2) |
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

Tiêu đề của API (`helmet` mặc định, **T**) cộng cấu hình riêng: `Cross-Origin-Resource-Policy: cross-origin` (API cố ý dùng chéo nguồn), `Cache-Control` theo §6.1 hàng 11. Tiêu đề của **máy chủ tĩnh** (giao diện) đặt qua tệp `public/_headers` (Netlify, Cloudflare Pages) hoặc cấu hình tương đương (Vercel):

| # | Tiêu đề | Giá trị khởi đầu |
|---|---|---|
| 1 | `Content-Security-Policy` | `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' https: data:; font-src 'self'; connect-src 'self' <nguồn API>; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'` (thay `<nguồn API>` bằng nguồn của API đã deploy; **U**: nếu một thư viện chèn kiểu dáng nội tuyến thì kiểm trên trình duyệt và xử lý bằng nonce, không bằng `unsafe-inline`) |
| 2 | `X-Content-Type-Options` | `nosniff` |
| 3 | `Referrer-Policy` | `strict-origin-when-cross-origin` |
| 4 | `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` |
| 5 | `Strict-Transport-Security` | do nền tảng đặt trên HTTPS; nếu không, `max-age=31536000` |
| 6 | `Cache-Control` | `index.html`: `no-cache`; tệp có băm tên trong `assets/`: `public, max-age=31536000, immutable` |

### 7.6 Quản lý bí mật và tệp `.env`

| # | Quy tắc | Cách kiểm |
|---|---|---|
| 1 | `.env` và mọi `.env.*` (trừ `.env.example`) nằm trong `.gitignore` **trước** commit đầu tiên | `git check-ignore .env` in ra `.env` |
| 2 | `.env.example` chỉ chứa **tên biến và giá trị giữ chỗ** (`CHANGE_ME`), không chứa bí mật thật | đọc bằng mắt khi review PR |
| 3 | bí mật thật chỉ nằm ở biến môi trường của nền tảng (Render, Netlify, Atlas) hoặc tệp `.env` cục bộ | §10.3 |
| 4 | `BTL_JWT_SECRET` đổi ⇒ mọi access token hiện có vô hiệu (chấp nhận); refresh token không phụ thuộc khóa này | ghi vào README mục "Xoay khóa" |
| 5 | **tham số dựng** của Docker (`ARG`) chỉ được chứa giá trị **công khai** (`VITE_BTL_API_URL`) vì chúng nằm trong lớp ảnh | đọc Dockerfile |
| 6 | lỡ commit bí mật: **đổi bí mật ngay**, rồi mới làm sạch lịch sử (`git filter-repo`, **U**) và báo giảng viên nếu đã đẩy lên kho công khai | quy trình ở §11.5 |
| 7 | quét bí mật trước mỗi lần đẩy và trong CI (§9.5) | công việc `secret-scan` (§9.7) |

---

## 8. Giao diện (React, Vite)

### 8.1 Thư viện và cấu trúc

| # | Gói | Pin | Ghi chú |
|---|---|---|---|
| 1 | `react`, `react-dom` | `19.3.x` ([03 §1.3] hàng 2) | cùng một bản chính xác |
| 2 | `react-router` | `8.4.x` (hàng 5) | chỉ ESM; nhập từ `react-router` và `react-router/dom`; **cấm** `react-router-dom`; cần React ≥ 19.2.7 và Node ≥ 22.22.0 |
| 3 | `@reduxjs/toolkit`, `react-redux` | `2.13.x` (hàng 4); `react-redux` theo yêu cầu ngang hàng của RTK (**U**) | RTK Query dùng cho mọi dữ liệu máy chủ |
| 4 | `vite` | `8.3.x` (**W** dòng 8, §15 hàng 2; bản vá **U**); `@vitejs/plugin-react` (**U**) | cổng máy chủ phát triển cố định 3200 (`strictPort`) |
| 5 | `tailwindcss` | `4.3.x` (hàng 3) cùng gói tích hợp Vite của Tailwind (`@tailwindcss/vite`, tên **U**, chốt ở lần cài đầu) | tệp CSS chính dùng `@import "tailwindcss"` (**T**; không dùng chỉ thị `@tailwind` của bản 3) |
| 6 | `typescript` | `6.0.3` (hàng 3 của §1.2) | `strict` bật |
| 7 | thư viện schema | `zod` (**U**; ứng viên của [03 §1.3] hàng 16) | **cùng** thư viện với API; nếu City OS chốt `valibot` thì hồ sơ BTL đổi theo ở bước nâng cấp |
| 8 | kiểm thử | `vitest`, `@testing-library/react`, `@testing-library/user-event`, `jsdom` (**U**); `playwright` cho E2E | P0 chốt phiên bản |
| 9 | kiểm tra mã | `eslint`, `typescript-eslint` (**U**) | |
| 10 | biểu đồ | **không dùng thư viện**: SVG thuần do S4b viết (cột và đường) | bớt phụ thuộc và rủi ro tương thích React 19 |
| 11 | biểu mẫu | **không** dùng thư viện biểu mẫu: hook `useFormState(schema, giá trị đầu)` của S2 trả `{ values, errors, setField, touch, submit }` và kiểm bằng `safeParse` của schema | ít phụ thuộc, dễ giải thích khi vấn đáp |

Cấu trúc thư mục (theo tính năng, mỗi thư mục tính năng do **một** chủ sở hữu, §11.6):

```text
apps/btl-web/
├─ index.html   vite.config.ts   tsconfig.json   package.json   .env.example
├─ public/                         favicon, _redirects, _headers
└─ src/
   ├─ main.tsx
   ├─ app/        router.tsx  store.ts  providers.tsx  AuthContext.tsx  tokenStore.ts   (S1)
   ├─ shared/     api/ (api.ts baseQuery.ts errors.ts)   ui/ (Button Input Select Modal Toast
   │              Pagination Skeleton EmptyState ErrorState)   forms/ (useFormState.ts)
   │              layout/ (PublicLayout AppLayout Nav)   utils/ (format.ts limits.ts)       (S2)
   └─ features/
      ├─ auth/          LoginPage RegisterPage                    (S1)
      ├─ profile/       ProfilePage ChangePasswordForm            (S1)
      ├─ admin-users/   UsersAdminPage                            (S1)
      ├─ catalog/       CatalogAdminPage AreasTab CategoriesTab   (S2)
      ├─ reports/       ReportDetailPage ReportFormPage StatusPanel draftSlice.ts   (S3)
      ├─ staff/         InboxPage                                 (S3)
      ├─ engage/        CommentsPanel VoteButton                  (S4a)
      ├─ history/       MyReportsTab                              (S4a)
      ├─ explore/       HomePage FilterBar ReportCard             (S4b)
      └─ stats/         StatsPage BarChart LineChart              (S4b)
```

Mỗi tính năng tự thêm điểm cuối vào **một** `api` chung bằng `api.injectEndpoints` trong tệp `api.ts` của riêng mình (không sửa tệp của người khác ⇒ ít xung đột Git).

### 8.2 Tuyến và bộ canh

Bộ định tuyến dạng dữ liệu: `createBrowserRouter` (từ `react-router`) và `RouterProvider` (từ `react-router/dom`); tuyến tải lười bằng thuộc tính `lazy` để tách gói theo màn hình (tên API chính xác kiểm theo tài liệu React Router 8.4 ngày làm: **U**).

| # | Đường dẫn | Màn hình | Bố cục | Bộ canh | Ghi chú |
|---|---|---|---|---|---|
| 1 | `/` | M3 | `AppLayout` | không | công khai |
| 2 | `/login` | M1 | `PublicLayout` | `GuestOnly` | đã đăng nhập thì về `next` hoặc `/` |
| 3 | `/register` | M2 | `PublicLayout` | `GuestOnly` | |
| 4 | `/reports/new` | M5 | `AppLayout` | `RequireAuth` | |
| 5 | `/reports/:id` | M4 | `AppLayout` | không | công khai; hành động theo `viewer` |
| 6 | `/reports/:id/edit` | M5 | `AppLayout` | `RequireAuth` | máy chủ quyết định quyền (403 thì chuyển `/403`) |
| 7 | `/me` | M6 | `AppLayout` | `RequireAuth` | |
| 8 | `/staff/inbox` | M7 | `AppLayout` | `RequireRole(officer, admin)` | |
| 9 | `/stats` | M8 | `AppLayout` | không | công khai |
| 10 | `/admin/users` | M9 | `AppLayout` | `RequireRole(admin)` | |
| 11 | `/admin/catalog` | M10 | `AppLayout` | `RequireRole(admin)` | |
| 12 | `/403`, `*` | trang tiện ích | `PublicLayout` | không | `*` là 404 |

`RequireAuth` chuyển tới `/login?next=<đường dẫn hiện tại>` khi chưa có phiên (chỉ chấp nhận `next` là đường dẫn nội bộ bắt đầu bằng một dấu `/` và không bắt đầu bằng `//`: chống chuyển hướng mở). Trong lúc `AuthContext` còn ở trạng thái `booting`, các bộ canh hiển thị khung chờ, **không** chuyển hướng.

### 8.3 Quản lý state

Mỗi loại dữ liệu có **đúng một** nơi giữ:

| # | Dữ liệu | Nơi giữ | Lý do |
|---|---|---|---|
| 1 | phiên: `user`, trạng thái `booting`, `anonymous` hoặc `authenticated` | `AuthContext` (React Context) | đề bài yêu cầu Context cho đăng nhập; thay đổi hiếm, mọi nơi cần |
| 2 | access token | biến module `tokenStore` | không gây render lại; không lộ qua công cụ gỡ lỗi Redux |
| 3 | refresh token | `localStorage`, khóa `btl.rt` | §7.1 hàng 13 |
| 4 | dữ liệu máy chủ (phản ánh, bình luận, thống kê, danh mục, người dùng) | RTK Query trong store Redux | bộ nhớ đệm, vô hiệu hóa theo thẻ, trạng thái tải và lỗi sẵn có |
| 5 | nháp phản ánh ba bước | slice `reportDraft` + `sessionStorage` | luồng nhiều bước (tương đương "giỏ hàng" trong ví dụ của đề); mất khi đóng tab |
| 6 | thông báo nổi (toast), ngăn điều hướng mở hay đóng | slice `ui` | |
| 7 | bộ lọc, trang, sắp xếp của danh sách | **URL** (tham số truy vấn), không Redux | liên kết chia sẻ và nút Quay lại hoạt động; một nguồn sự thật |
| 8 | giá trị và lỗi từng trường biểu mẫu | state cục bộ (hook `useFormState`) | không cần chia sẻ |

Hợp đồng của `AuthContext`:

| # | Thành phần | Hành vi |
|---|---|---|
| 1 | trạng thái đầu | `booting`; nếu có `btl.rt` thì gọi AU3 rồi AU5 để lấy phiên; không có hoặc lỗi thì `anonymous` |
| 2 | `login(email, mật khẩu)` | gọi AU2; lưu token; đặt `authenticated` |
| 3 | `register(...)` | gọi AU1; như `login` |
| 4 | `logout()` | gọi AU4; xóa `btl.rt`, `tokenStore`, bộ nhớ đệm RTK Query và nháp; đặt `anonymous`; chuyển `/login` |
| 5 | `refreshUser()` | gọi AU5; dùng sau khi sửa hồ sơ |
| 6 | gọi xác thực | các hàm trên dùng một lớp `fetch` mỏng riêng (`authClient`), **không** dùng RTK Query, để `baseQuery` của RTK Query có thể phụ thuộc vào `tokenStore` mà không tạo vòng phụ thuộc |

`baseQuery` của RTK Query (gói quanh `fetchBaseQuery`): gắn `Authorization` từ `tokenStore`; khi nhận 401 `TOKEN_EXPIRED` thì (a) giữ khóa Web Locks `btl-refresh`, (b) đọc lại `btl.rt`, nếu đã đổi thì dùng token mới, nếu chưa thì gọi AU3, (c) thử lại yêu cầu **một lần**; mọi lỗi khác của AU3 ⇒ xóa phiên và chuyển `/login`. Yêu cầu GET gặp lỗi mạng hoặc 502, 503, 504 thử lại tối đa 3 lần với độ trễ 2, 4, 8 giây (§8.4 hàng 8).

Thẻ vô hiệu hóa của RTK Query:

| # | Thao tác (hook) | Cung cấp thẻ | Vô hiệu hóa thẻ | Ghi chú |
|---|---|---|---|---|
| 1 | `listReports` (RP7) | `Report:LIST` | – | khóa bộ nhớ đệm gồm cả tham số lọc |
| 2 | `getReport` (RP2) | `Report:<id>` | – | |
| 3 | `createReport` (RP1) | – | `Report:LIST`, `MyReports`, `Stats` | |
| 4 | `updateReport` (RP3) | – | `Report:<id>`, `Report:LIST`, `MyReports` | |
| 5 | `deleteReport` (RP4) | – | `Report:<id>`, `Report:LIST`, `MyReports`, `Stats` | |
| 6 | `changeStatus` (RP5) | – | `Report:<id>`, `Report:LIST`, `Staff`, `MyReports`, `Stats` | |
| 7 | `staffInbox` (RP6) | `Staff` | – | |
| 8 | `myReports` (RP8) | `MyReports` | – | |
| 9 | bình luận (CM1–CM4) | `Comment:<reportId>` | `Comment:<reportId>`, `Report:<id>` (cập nhật `commentCount`) | |
| 10 | bình chọn (VT1, VT2) | – | **cập nhật lạc quan** `Report:<id>` và các mục trong `Report:LIST`; hoàn tác khi lỗi | không vô hiệu hóa để tránh nháy giao diện |
| 11 | danh mục (AR1, CT1) | `Area`, `Category` | thao tác ghi ở M10 vô hiệu hóa chúng | `keepUnusedDataFor` = 3600 s |
| 12 | người dùng (US1–US5) | `User` | các thao tác ghi vô hiệu hóa `User` | |
| 13 | thống kê (ST1–ST4) | `Stats` | – | `keepUnusedDataFor` = 60 s |

### 8.4 Giao diện responsive và trải nghiệm

| # | Mục | Quy tắc khởi đầu |
|---|---|---|
| 1 | điểm gãy | mặc định của Tailwind: `sm` 640, `md` 768, `lg` 1024, `xl` 1280 px (**T**); thiết kế **mobile-first** |
| 2 | độ rộng kiểm bắt buộc | 360 × 640, 768 × 1024, 1280 × 800; **không** có cuộn ngang ở 360 px |
| 3 | điều hướng | dưới `md`: nút menu mở ngăn bên; từ `md`: thanh ngang |
| 4 | danh sách phản ánh (M3, M8) | thẻ một cột dưới `md`, hai cột từ `md`, ba cột từ `lg` |
| 5 | bảng quản trị (M9, M10, M7) | bảng từ `md`; dưới `md` mỗi hàng thành một thẻ xếp dọc |
| 6 | vùng chạm và chữ | nút và liên kết cao ≥ 44 px; ô nhập cỡ chữ ≥ 16 px (tránh iOS tự phóng to); độ tương phản chữ ≥ 4,5 : 1 (WCAG 2.2 mức AA; **T**) |
| 7 | trạng thái bắt buộc mỗi màn hình có dữ liệu | **đang tải** (khung xương), **rỗng** (thông điệp và nút hành động), **lỗi** (thông điệp theo mã lỗi và nút Thử lại), **thành công** (toast) |
| 8 | máy chủ đang khởi động (Render) | nếu yêu cầu đầu tiên chưa có phản hồi sau 4 giây thì hiện biểu ngữ "Máy chủ đang khởi động, vui lòng chờ khoảng 1 phút" và tự thử lại (§8.3); biểu ngữ tắt khi có phản hồi |
| 9 | biểu mẫu | nhãn gắn với ô nhập; lỗi hiện ngay dưới trường và có `aria-describedby`; nút gửi vô hiệu khi đang gửi; giữ nguyên dữ liệu khi lỗi |
| 10 | xóa | luôn có hộp xác nhận nêu tên đối tượng |
| 11 | ngày giờ | `dd/MM/yyyy HH:mm` theo múi giờ trình duyệt |
| 12 | ảnh | `loading="lazy"`, khung tỉ lệ cố định (`aspect-ratio`) để không nhảy bố cục; ảnh hỏng hiện ảnh giữ chỗ |
| 13 | ngôn ngữ | tiếng Việt; thuộc tính `lang="vi"` ở thẻ `html` |

Ánh xạ mã lỗi sang thông điệp hiển thị (các mã còn lại dùng `error.message` của máy chủ):

| # | `error.code` | Thông điệp hiển thị |
|---|---|---|
| 1 | `INVALID_CREDENTIALS` | "Email hoặc mật khẩu không đúng." |
| 2 | `ACCOUNT_LOCKED` | "Tài khoản đang bị khóa. Vui lòng liên hệ quản trị viên." |
| 3 | `DUPLICATE_KEY` | "Giá trị này đã tồn tại." (kèm tên trường từ `details`) |
| 4 | `VALIDATION_FAILED` | hiện từng lỗi dưới trường theo `details[].path` |
| 5 | `IN_USE` | "Mục này đang được sử dụng nên không thể xóa; hãy chuyển sang trạng thái ẩn." |
| 6 | `HAS_ACTIVITY` | "Người dùng đã có hoạt động nên không thể xóa; hãy khóa tài khoản." |
| 7 | `INVALID_STATE` | "Phản ánh đã được tiếp nhận nên không thể sửa hoặc xóa." |
| 8 | `INVALID_TRANSITION` | "Không thể chuyển sang trạng thái này." (liệt kê `allowed`) |
| 9 | `RATE_LIMITED` | "Bạn thao tác quá nhanh, hãy thử lại sau ít phút." |
| 10 | `INTERNAL`, `SERVICE_UNAVAILABLE`, lỗi mạng | "Có lỗi xảy ra, vui lòng thử lại." |

---

## 9. Cấu hình, chạy cục bộ, README, Docker Compose

### 9.1 Bố cục kho nộp bài

Kho nộp bài là **kho riêng của nhóm** (đề yêu cầu lịch sử commit của chính nhóm), chứa đúng các đường dẫn dưới đây; **giữ nguyên đường dẫn** như trong monorepo City OS để sau này hợp nhất bằng sao chép hoặc `git subtree` (§3.3). Dùng npm workspaces như [03 §1.2] hàng 2; **cấm** trộn yarn hay pnpm.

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

### 9.2 Biến môi trường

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
| 9 | `BTL_BCRYPT_COST` | API | `10` (`test`: `4`) | không | §7.1 hàng 2; khoảng cho phép 4–14 |
| 10 | `BTL_CORS_ORIGINS` | API | `http://localhost:3200` | không | danh sách ngăn cách bằng dấu phẩy |
| 11 | `BTL_TRUST_PROXY` | API | `0` (Render: `1`) | không | số lớp proxy tin cậy |
| 12 | `BTL_BODY_LIMIT_KB` | API | `100` | không | |
| 13 | `BTL_RATE_GLOBAL_MAX`, `BTL_RATE_GLOBAL_WINDOW_S` | API | `300`, `900` | không | §7.5 |
| 14 | `BTL_RATE_LOGIN_MAX`, `BTL_RATE_LOGIN_WINDOW_S` | API | `10`, `900` | không | |
| 15 | `BTL_RATE_REGISTER_MAX`, `BTL_RATE_REGISTER_WINDOW_S` | API | `5`, `3600` | không | |
| 16 | `BTL_RATE_REFRESH_MAX`, `BTL_RATE_REFRESH_WINDOW_S` | API | `30`, `900` | không | |
| 17 | `BTL_RATE_COMMENT_MAX`, `BTL_RATE_COMMENT_WINDOW_S` | API | `30`, `3600` | không | |
| 18 | `BTL_RATE_REPORT_MAX`, `BTL_RATE_REPORT_WINDOW_S` | API | `20`, `3600` | không | |
| 19 | `BTL_LOG_LEVEL` | API | `info` | không | `error`, `warn`, `info`, `debug` |
| 20 | `BTL_AUTO_INDEX` | API | `true` (`production`: `false`) | không | §5.1 hàng 7 |
| 21 | `BTL_ALLOW_SEED` | API | `false` | không | §5.10 |
| 22 | `BTL_SEED_PASSWORD` | lệnh seed | không có mặc định | **có** | mật khẩu của công dân và cán bộ mẫu; lệnh seed từ chối chạy nếu thiếu |
| 23 | `BTL_SEED_ADMIN_PASSWORD` | lệnh seed | không có mặc định | **có** | mật khẩu admin mẫu; **khác** `BTL_SEED_PASSWORD` |
| 24 | `BTL_SEED_RNG` | lệnh seed | `20261117` | không | hạt giống ngẫu nhiên (§5.10 hàng 6) |
| 25 | `BTL_TEST_MONGO_URI` | test API | `mongodb://btl:CHANGE_ME@localhost:27017/hcos_btl_test?authSource=hcos_btl` | **có** | tên CSDL **phải** kết thúc bằng `_test`, nếu không bộ test từ chối chạy (chống xóa nhầm CSDL thật) |
| 26 | `VITE_BTL_API_URL` | giao diện (dựng) | `http://localhost:4200/api/v1` | không | chỉ biến tiền tố `VITE_` mới lộ ra mã trình duyệt; **công khai** theo thiết kế |
| 27 | `BTL_MONGO_ROOT_PASSWORD` | Compose | không có mặc định | **có** | tài khoản root của `btl-mongo` (chỉ dùng để khởi tạo) |
| 28 | `BTL_MONGO_APP_PASSWORD` | Compose | không có mặc định | **có** | mật khẩu người dùng `btl` (quyền `readWrite` trên `hcos_btl`) |
| 29 | `BTL_API_PORT`, `BTL_WEB_PORT` | Compose | `4200`, `3200` | không | cổng công bố trên `127.0.0.1` |

Cổng `4200` và `3200` **không** trùng bảng cổng của City OS ([03 §4.5]: 3000, 3010, 3001, 3011, 4000, 4010, 4100, 4110, 5000, 5010, 5100, 5110, 3003, 9090, 8443, 8080); cổng 27017 của Mongo **không** được công bố ra máy chủ.

### 9.3 Docker Compose

Tệp `compose.btl.yaml` **độc lập** (có Mongo riêng); không khai khóa `version:` ([03 §1.2] hàng 7). Tên dự án `hcos-btl`. Khi hợp nhất vào Compose của City OS thì thêm `profiles: ["btl"]` cho các dịch vụ (Phụ lục B hàng 4).

| # | Dịch vụ | Ảnh hoặc build | Cổng (host → container) | Khối lượng | Kiểm tra sống | Phụ thuộc | Ràng buộc bảo mật |
|---|---|---|---|---|---|---|---|
| 1 | `btl-mongo` | `mongo` 8.0.x (thẻ và digest, **U**; [03 §1.2] hàng 9) | không công bố (nội bộ 27017) | `vol_btl_mongo` → `/data/db`; `infra/btl/mongo-init` → `/docker-entrypoint-initdb.d` chỉ đọc | `mongosh` gọi `ping`; chu kỳ 10 s, quá hạn 5 s, thử 6 lần, khởi đầu 20 s | – | bật xác thực (biến root); `mem_limit` 768m (**U**) |
| 2 | `btl-api` | build `services/btl-api/Dockerfile` (ngữ cảnh là gốc kho) | `127.0.0.1:${BTL_API_PORT}` → 4200 | không (`read_only: true`, `tmpfs` cho `/tmp`) | `wget` tới `/healthz`; chu kỳ 15 s | `btl-mongo` khỏe | người dùng `node` (không root); `cap_drop: [ALL]`; `security_opt: [no-new-privileges:true]`; `mem_limit` 512m |
| 3 | `btl-web` | build `apps/btl-web/Dockerfile` | `127.0.0.1:${BTL_WEB_PORT}` → 8080 | không (`read_only: true`, `tmpfs` cho `/tmp`) | `wget` tới `/`; chu kỳ 15 s | – | ảnh nginx không đặc quyền; `cap_drop: [ALL]`; `mem_limit` 128m |
| 4 | `btl-seed` | ảnh của `btl-api`; lệnh chạy `scripts/seed` đã biên dịch | – | – | – | `btl-mongo` khỏe | hồ sơ Compose `seed`: chỉ chạy khi gọi rõ (`docker compose -f compose.btl.yaml --profile seed run --rm btl-seed`) |

Mạng: một mạng cầu `btl_net`. Mọi dịch vụ `restart: unless-stopped` trừ `btl-seed`. Biến `NODE_ENV=production` và các biến API ở §9.2 truyền cho `btl-api` qua `environment` từ tệp `.env` của Compose; `VITE_BTL_API_URL` là **tham số dựng** của `btl-web`.

Dockerfile:

| # | Ảnh | Giai đoạn và việc làm |
|---|---|---|
| 1 | `btl-api` | (a) `deps`: cơ sở `node` 24 bản Alpine (thẻ và digest, **U**); chép `package.json` gốc, `package-lock.json`, `services/btl-api/package.json`; chạy `npm ci --workspace=services/btl-api` (**U**: kiểm cờ ở lần dựng đầu); (b) `build`: chép mã nguồn, biên dịch TypeScript ra `dist/`; (c) `run`: `NODE_ENV=production`, chỉ phụ thuộc chạy thật (`--omit=dev`), chép `dist/`, người dùng `node`, cổng 4200, lệnh khởi chạy `node dist/server.js` |
| 2 | `btl-web` | (a) `build`: `node` 24 Alpine; nhận `ARG VITE_BTL_API_URL`; `npm ci --workspace=apps/btl-web`; dựng Vite ra `apps/btl-web/dist`; (b) `run`: `nginxinc/nginx-unprivileged` (thẻ và digest **U**); chép `dist` vào thư mục phục vụ và `infra/btl/nginx/default.conf` |

`default.conf` của nginx: mọi đường dẫn không phải tệp rơi về `/index.html` (SPA); tệp trong `assets/` có `Cache-Control: public, max-age=31536000, immutable`; `index.html` có `no-cache`; thêm bộ tiêu đề bảo mật ở §7.5 hàng 2–4; bật `gzip`; cổng nghe 8080.

### 9.4 Mẫu README (bắt buộc đủ mười hai mục)

| # | Mục của README | Nội dung bắt buộc |
|---|---|---|
| 1 | tên đề tài và mô tả | một đoạn mô tả; hai ảnh chụp màn hình |
| 2 | thành viên | họ tên, mã sinh viên, trưởng nhóm |
| 3 | công nghệ | bảng gói và phiên bản (§8.1, §5.1, §7.1) |
| 4 | cấu trúc thư mục | cây ở §9.1 |
| 5 | yêu cầu môi trường | Node.js 24.x LTS, npm đi kèm, MongoDB 8.0 (cục bộ hoặc Atlas) hoặc Docker |
| 6 | chạy cục bộ | hai cách: (a) không Docker: sao chép `.env.example` thành `.env` rồi điền, `npm ci`, `npm run db:seed`, `npm run dev`; (b) Docker: `npm run compose:up` |
| 7 | biến môi trường và tài khoản demo | bảng tên biến (không giá trị thật); **chỉ email** của tài khoản demo, mật khẩu đưa riêng cho giảng viên |
| 8 | **phân công theo chức năng** | bảng: thành viên, lát cắt, chức năng, điểm cuối, màn hình, collection, CRUD chứng minh; **khớp** lịch sử commit (§11.5) |
| 9 | API | liên kết `docs/API.md` |
| 10 | kiểm thử | lệnh `npm test`, `npm run e2e` và cách đọc kết quả |
| 11 | triển khai | địa chỉ giao diện và API đã deploy; ghi chú khởi động lạnh ~1 phút (§10.4) |
| 12 | giấy phép và ghi nhận | giấy phép; ghi nhận công cụ AI đã dùng (nếu giảng viên cho phép, §2.5 hàng 2) |

### 9.5 Danh sách kiểm "không lộ bí mật"

| # | Kiểm | Lệnh hoặc cách làm | Khi nào |
|---|---|---|---|
| 1 | `.env` bị bỏ qua | `git check-ignore .env` | trước commit đầu và trước nộp |
| 2 | không có tệp `.env*` nào được theo dõi ngoài `.env.example` | `git ls-files` lọc tên `.env` | mỗi PR |
| 3 | không có chuỗi kết nối chứa mật khẩu | `git grep -n -I -E "mongodb(\+srv)?://[^ ]+:[^ ]+@"` chỉ được khớp với giá trị giữ chỗ `CHANGE_ME` | mỗi PR |
| 4 | không có khóa riêng, token | quét bằng công cụ phát hiện bí mật (`gitleaks`, **U**) trong CI (§9.7) | mỗi PR |
| 5 | lịch sử cũng sạch | quét toàn bộ lịch sử trước khi nộp | một lần, 2 ngày trước hạn |
| 6 | ảnh Docker không chứa bí mật | `ARG` chỉ có `VITE_BTL_API_URL` (§7.6 hàng 5) | khi sửa Dockerfile |

### 9.6 Lệnh npm

| # | Lệnh (gốc kho) | Việc làm |
|---|---|---|
| 1 | `npm run dev` | chạy song song API (cổng 4200) và giao diện (cổng 3200) |
| 2 | `npm run build` | dựng API ra `dist/` và giao diện ra `apps/btl-web/dist` |
| 3 | `npm run lint`, `npm run typecheck` | ESLint và `tsc --noEmit` cho cả hai gói |
| 4 | `npm test`, `npm run test:api`, `npm run test:web` | chạy toàn bộ, chỉ API, chỉ giao diện |
| 5 | `npm run e2e` | Playwright trên bản dựng cục bộ (§12.3 BT58–BT61) |
| 6 | `npm run db:seed` | nạp dữ liệu mẫu (§5.10); cờ `--reset` xóa trước |
| 7 | `npm run db:indexes` | tạo và đồng bộ chỉ mục (§5.8) |
| 8 | `npm run db:recount` | tính lại `voteCount`, `commentCount` và dọn bình luận, bình chọn mồ côi (§5.9) |
| 9 | `npm run bench:bcrypt` | in thời gian băm cho hệ số 8–14 để chọn `BTL_BCRYPT_COST` |
| 10 | `npm run check:secrets` | chạy danh sách kiểm 1–4 của §9.5 |
| 11 | `npm run compose:up`, `compose:down`, `compose:reset` | `docker compose -f compose.btl.yaml` lên, xuống, xuống kèm xóa khối lượng |

### 9.7 Tích hợp liên tục (GitHub Actions)

Tệp `.github/workflows/btl-ci.yml`, chạy ở mỗi PR và mỗi lần đẩy vào `main`:

| # | Công việc | Việc làm | Dịch vụ phụ | Chặn merge |
|---|---|---|---|---|
| 1 | `static` | `npm ci`, lint, typecheck | – | có |
| 2 | `test-api` | `npm run test:api` | container `mongo:8.0` với `BTL_TEST_MONGO_URI` trỏ tới nó | có |
| 3 | `test-web` | `npm run test:web` | – | có |
| 4 | `build` | `npm run build` | – | có |
| 5 | `secret-scan` | quét bí mật trên diff và lịch sử (§9.5 hàng 4) | – | có |
| 6 | `e2e` | Playwright với Compose | Docker | không (chỉ báo) ở MVP |

### 9.8 Bẫy đã biết khi dựng (đọc trước khi viết mã)

| # | Bẫy | Cách tránh |
|---|---|---|
| 1 | Express 5: `req.query` chỉ đọc; ký tự đại diện `*` phải có tên | lưu kết quả kiểm ở `res.locals.input`; viết `/*tên` (**T**) |
| 2 | API ESM: `import` tương đối thiếu `.js` thì chạy lỗi | luôn có đuôi `.js`; bật quy tắc ESLint kiểm |
| 3 | React Router 8: gói `react-router-dom` đã bị loại | nhập từ `react-router` và `react-router/dom` ([03 §1.3] hàng 5) |
| 4 | Vite chỉ lộ biến có tiền tố `VITE_` ra trình duyệt | không đặt bí mật ở biến `VITE_*` |
| 5 | CORS: yêu cầu có `Authorization` luôn kích hoạt preflight | CORS cho phép tiêu đề `Authorization` (§7.5) |
| 6 | Render: máy chủ ngủ sau 15 phút, khởi động lại mất khoảng 1 phút (**W**) | biểu ngữ ở §8.4 hàng 8; làm nóng trước buổi demo (§10.4) |
| 7 | Atlas: Render miễn phí không có IP cố định nên phải mở danh sách IP cho mọi nguồn (`0.0.0.0/0`, **U**) | mật khẩu mạnh, người dùng chỉ có `readWrite` trên một CSDL, bắt buộc TLS (§10.3) |
| 8 | bcrypt cắt mật khẩu ở 72 byte | kiểm độ dài theo **byte** (§7.1 hàng 3) |
| 9 | sau proxy mà không bật `trust proxy` thì mọi người dùng chung một IP | §7.5 |
| 10 | Tailwind 4: dùng `@import "tailwindcss"` thay cho ba chỉ thị `@tailwind` của bản 3 | **T** |
| 11 | Mongoose: `strictQuery` và `sanitizeFilter` phải bật **trước** khi định nghĩa model | đặt trong `db.ts` trước khi nhập model |
| 12 | Mongo đơn nút không có giao dịch | không dùng giao dịch (§5.1 hàng 6) |
| 13 | API lắng nghe `localhost` trong container hoặc trên Render thì không nhận được kết nối từ ngoài | lắng nghe địa chỉ `0.0.0.0` và cổng lấy từ `BTL_PORT` hoặc `PORT` (§9.2 hàng 2) |
---

## 10. Triển khai lên Internet (phần nâng cao của đề)

### 10.1 Kiến trúc đích

```text
 Trình duyệt ──HTTPS──► Giao diện tĩnh (Netlify, hoặc Cloudflare Pages, hoặc Vercel)
      │                    apps/btl-web/dist  +  public/_headers  +  public/_redirects
      │
      └──HTTPS, CORS──► API Express (Render, dịch vụ web miễn phí) ──TLS──► MongoDB Atlas M0 (hcos_btl)
```

Ba thành phần độc lập, ba nhà cung cấp, **chi phí 0 đồng và không cần nhập thẻ**. Dự phòng cho cả ba là `compose.btl.yaml` chạy trên máy dùng để demo (§9.3).

### 10.2 Ma trận nền tảng

Số liệu **W** ghi nhận ngày 2026-11-18 từ nguồn ở §15; số liệu không có nhãn **W** phải kiểm lại trên trang giá hiện hành trước khi dựa vào.

| # | Thành phần | Lựa chọn chính | Dự phòng | Giới hạn miễn phí đã ghi nhận | Nhãn |
|---|---|---|---|---|---|
| 1 | giao diện tĩnh | Netlify gói miễn phí | Cloudflare Pages; Vercel gói Hobby | Netlify: 100 GB băng thông mỗi tháng, 300 phút dựng mỗi tháng, không cần thẻ. Vercel Hobby: 100 GB băng thông mỗi tháng; chỉ dùng cho dự án phi thương mại (BTL thỏa). Cloudflare Pages: chưa kiểm | **W** (§15 hàng 5); Cloudflare **U** |
| 2 | API Express | Render, dịch vụ web gói miễn phí | Suga hoặc Railway (tín dụng một lần, **U**); hoặc Compose trên máy demo | ngủ sau 15 phút không có yêu cầu; khởi động lại mất khoảng 1 phút; 750 giờ chạy miễn phí mỗi workspace mỗi tháng (hết thì dịch vụ bị treo tới đầu tháng sau); 512 MB RAM và 0,1 CPU (số RAM, CPU chỉ ghi nhận ở lần tra cứu 2026-11-17, trang so sánh ngày 2026-11-18 không nêu lại) | **W** (§15 hàng 4); RAM, CPU **U** (§15 hàng 7) |
| 3 | cơ sở dữ liệu | MongoDB Atlas M0 | `btl-mongo` trong Compose trên máy demo | 0,5 GB lưu trữ (tính cả chỉ mục, dữ liệu BSON chưa nén); tối đa 500 kết nối; 100 thao tác mỗi giây (bị làm chậm khi vượt); 10 GB vào và 10 GB ra mỗi 7 ngày; chạy MongoDB 8.0 và không nâng được; bật được sao lưu (ảnh chụp hằng ngày, giữ tối đa 4); **tự tạm dừng sau 30 ngày không có hoạt động** | **W** (§15 hàng 6) |
| 4 | tên miền | tên miền con do nền tảng cấp (`*.netlify.app`, `*.onrender.com`) | – | không cần mua tên miền | – |
| 5 | CSDL của Render | **không dùng** | – | Postgres miễn phí của Render hết hạn sau 30 ngày; hồ sơ BTL dùng MongoDB nên không liên quan | **W** (§15 hàng 4) |

### 10.3 Các bước

Mọi bí mật nhập **trực tiếp vào bảng điều khiển của nền tảng**, không dán vào Git, tài liệu hay tin nhắn (§7.6).

| # | Bước | Việc làm | Kiểm khi xong |
|---|---|---|---|
| 1 | Atlas | tạo dự án và cụm M0 (vùng gần Việt Nam nếu có, **U**); tạo người dùng CSDL `btl_app` với vai `readWrite` trên CSDL `hcos_btl` (**không** dùng vai quản trị toàn cụm); mục Network Access thêm `0.0.0.0/0` vì Render miễn phí không có IP đầu ra cố định (**U**, ghi ở §14 điểm mở 6); chép chuỗi kết nối `mongodb+srv://…` vào nơi an toàn | đăng nhập `mongosh` bằng người dùng `btl_app` thấy được CSDL `hcos_btl` |
| 2 | nạp dữ liệu | **từ máy cá nhân**, đặt tạm biến `BTL_MONGO_URI` (Atlas), `NODE_ENV=production`, `BTL_ALLOW_SEED=true`, `BTL_SEED_PASSWORD`, `BTL_SEED_ADMIN_PASSWORD` rồi chạy `npm run db:seed -- --reset` và `npm run db:indexes`; **không** lưu các biến này vào tệp trong kho | Atlas hiện 7 collection, 60 phản ánh |
| 3 | Render | New → Web Service → nối kho GitHub; thư mục gốc để **trống** (gốc kho, vì npm workspaces cần `package-lock.json` gốc); lệnh dựng `npm ci --workspace=services/btl-api && npm run build --workspace=services/btl-api`; lệnh chạy `node services/btl-api/dist/server.js` (hai lệnh này **U**: kiểm cờ `--workspace` ở lần dựng đầu); Health Check Path `/healthz`; gói Free; vùng gần Việt Nam nếu có; Auto-Deploy bật cho nhánh `main` | nhật ký Render báo dịch vụ chạy; `GET /healthz` trả 200 |
| 4 | biến môi trường trên Render | `NODE_ENV=production`; `BTL_MONGO_URI`; `BTL_JWT_SECRET` (sinh **mới**, không dùng lại khóa cục bộ); `BTL_CORS_ORIGINS` (điền ở bước 6); `BTL_TRUST_PROXY=1`; `BTL_AUTO_INDEX=false`; `BTL_BCRYPT_COST` theo kết quả `npm run bench:bcrypt` **chạy trên Render** (mặc định 10) | `GET /readyz` trả 200 |
| 5 | giao diện | Netlify → Import from Git; thư mục gốc để trống; lệnh dựng `npm ci --workspace=apps/btl-web && npm run build --workspace=apps/btl-web`; thư mục xuất bản `apps/btl-web/dist`; biến `VITE_BTL_API_URL` = địa chỉ API Render kèm `/api/v1`; tệp `public/_redirects` chứa quy tắc đưa mọi đường dẫn về `index.html` với mã 200; tệp `public/_headers` theo §7.5 (thay `<nguồn API>`) | trang chủ mở được; tải lại ở đường dẫn sâu như `/reports/abc` không ra 404 của nền tảng |
| 6 | khép vòng CORS | quay lại Render đặt `BTL_CORS_ORIGINS` = địa chỉ giao diện Netlify (không dấu `/` cuối); triển khai lại | trình duyệt không báo lỗi CORS ở bảng điều khiển |
| 7 | kiểm khói | thực hiện BT61 (§12.3): `/healthz`, `/readyz`, danh sách hiện dữ liệu mẫu, đăng ký, đăng nhập, tạo phản ánh, cán bộ đổi trạng thái, thống kê; mở công cụ nhà phát triển kiểm tiêu đề bảo mật và không có lỗi CSP, CORS | cả tám việc đạt |
| 8 | ghi nhận | chép hai địa chỉ vào README mục 11 và báo cáo chương 8; chụp ảnh màn hình đã deploy vào `docs/screenshots/` | – |

### 10.4 Khởi động lạnh và vận hành ngày bảo vệ

| # | Rủi ro | Cách xử lý |
|---|---|---|
| 1 | Render ngủ sau 15 phút; yêu cầu đầu tiên mất khoảng 1 phút (**W**) | 10 phút trước giờ demo mở `GET /healthz` rồi thao tác thử; giao diện có biểu ngữ "máy chủ đang khởi động" (§8.4 hàng 8) để người xem hiểu |
| 2 | mạng yếu ở phòng bảo vệ | **phương án B**: laptop chạy `npm run compose:up` với dữ liệu mẫu (cùng bộ dữ liệu nhờ hạt giống cố định); mang sẵn bản Docker đã dựng |
| 3 | cả hai phương án trực tiếp đều hỏng | **phương án C**: video quay sẵn dài 3 phút chiếu kèm lời giải thích; chỉ để cứu buổi bảo vệ, **không** thay demo thật |
| 4 | Atlas tự tạm dừng sau 30 ngày không hoạt động (**W**) | trước hạn nộp một tuần vào Atlas bấm tiếp tục cụm; lên lịch nhắc |
| 5 | hết 750 giờ chạy miễn phí | chỉ chạy **một** dịch vụ Render miễn phí; một dịch vụ chạy liên tục cả tháng khoảng 744 giờ, vẫn dưới 750 (**W**) |
| 6 | ping giữ thức | **có thể** dùng dịch vụ giám sát miễn phí gọi `/healthz` mỗi 10 phút trong 24 giờ trước buổi bảo vệ; kiểm điều khoản của Render trước (**U**), đừng dựa vào cách này cho cả học kỳ |
| 7 | mất dữ liệu demo | `npm run db:seed -- --reset` dựng lại đúng bộ dữ liệu trong vài giây (hạt giống cố định) |

### 10.5 Sao lưu

Trước buổi demo chạy `mongodump` từ máy cá nhân vào thư mục **ngoài** kho Git (ví dụ `~/btl-backup/`), và bật sao lưu của Atlas nếu cụm cho phép (ảnh chụp hằng ngày, giữ 4 bản; **W**). Dữ liệu mẫu dựng lại được bằng lệnh seed nên mất dữ liệu **không** nghiêm trọng; chỉ tài khoản thật tạo trong lúc demo là mất.

---

## 11. Tổ chức nhóm

### 11.1 Nhóm 4 người

Cách ước lượng giờ (**U**): mỗi điểm cuối khoảng 1,5 giờ (API, kiểm schema, test); mỗi màn hình khoảng 5 giờ (giao diện, bốn trạng thái, test thành phần); cộng phần hạ tầng riêng của lát cắt. Sức chứa giả định: 4 người × 6 tuần × 10 giờ mỗi tuần = 240 giờ; khối lượng ở bảng khoảng 204 giờ, dự phòng khoảng 15%.

| # | Thành viên | Lát cắt | Cách tính giờ | Giờ | Sản phẩm chính | Phụ thuộc người khác |
|---|---|---|---|---|---|---|
| 1 | TV1 (trưởng nhóm) | S1 Tài khoản và bảo mật | 12 điểm cuối × 1,5 = 18; 4 màn hình × 5 = 20; hạ tầng bảo mật chung 14; triển khai 10 | 62 | xác thực JWT, phân quyền, quản trị người dùng, deploy, CI | cấp `requireAuth`, `requireRole`, `AuthContext` cho mọi người trong **3 ngày đầu tuần 1** |
| 2 | TV2 | S2 Danh mục và dữ liệu mẫu | 8 điểm cuối × 1,5 = 12; M10 là 8; seed, lệnh `db:*`, `docs/API.md` là 12; bộ thành phần giao diện, bố cục là 12 | 44 | CRUD danh mục, dữ liệu mẫu, tài liệu API, UI kit | cấp UI kit, `useFormState`, mô hình `Area`, `Category`, seed trong **tuần 1** |
| 3 | TV3 | S3 Phản ánh và xử lý | 6 điểm cuối × 1,5 = 9; M4 (phần của S3) 5, M5 10, M7 6; máy trạng thái 10; test 6 | 46 | CRUD phản ánh, luồng trạng thái, nháp Redux, hộp thư | cấp mô hình `Report` cho TV4 trong **tuần 1** |
| 4 | TV4 | S4 Tương tác, tìm kiếm, thống kê | 13 điểm cuối × 1,5 ≈ 20; M3 8; M8 8; giao diện bình luận và bình chọn 8; tổng hợp (aggregation) 8 | 52 | danh sách có lọc và phân trang, bình luận, bình chọn, thống kê | đọc `Report` (TV3), danh mục (TV2), xác thực (TV1) |

### 11.2 Nhóm 3 người

TV4 không có: phần của TV4 chia cho TV2 và TV3 như đề bài yêu cầu (§2.2 hàng 7).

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

### 11.3 Hợp đồng giữa các lát cắt

| # | Hợp đồng | Chủ | Người dùng | Hạn | Cách chốt |
|---|---|---|---|---|---|
| 1 | `docs/API.md` (bảng §6.4) và `docs/limits.json` (§5) | TV2 | tất cả | cuối tuần 0 | một PR do cả nhóm duyệt; sau đó sửa phải qua PR |
| 2 | `requireAuth`, `requireRole`, `AuthContext`, `tokenStore`, `baseQuery` | TV1 | tất cả | ngày 3 của tuần 1 | PR nhỏ đầu tiên; trước đó người khác dùng bản test (`signTestToken` trong thư mục test, **cấm** có đường tắt bỏ qua xác thực trong mã chạy thật) |
| 3 | mô hình `Area`, `Category` và seed | TV2 | TV3, TV4 | ngày 3 của tuần 1 | PR |
| 4 | mô hình `Report` | TV3 | TV4 | ngày 3 của tuần 1 | PR |
| 5 | UI kit (`Button`, `Input`, `Select`, `Modal`, `Toast`, `Pagination`, `Skeleton`, `EmptyState`, `ErrorState`), `useFormState`, bố cục | TV2 | tất cả | cuối tuần 1 | PR; Storybook **không** cần |
| 6 | bảng mã lỗi (§6.3) và `shared/errors` | TV1 | tất cả | cuối tuần 1 | PR |

Quy tắc: ai cần một thay đổi ở tệp của người khác thì mở **yêu cầu** (issue hoặc PR nháp) cho chủ, không sửa thẳng.

### 11.4 Kế hoạch sáu tuần

Lùi từ ngày bảo vệ (chưa biết: §2.5 hàng 5). Nếu có ít hơn sáu tuần thì giữ cổng nghiệm thu và nén các bước giữa.

| # | Tuần | Mục tiêu | Cổng nghiệm thu cuối tuần |
|---|---|---|---|
| 1 | 0 (trước khi viết mã) | chốt đề tài với giảng viên (§2.5 hàng 1, 2); tạo kho, `.gitignore`, README khung, `package.json` workspaces; thống nhất §5, §6 thành `docs/API.md` và `docs/limits.json`; ghi phân công vào README | kho có commit đầu tiên của **cả** nhóm; `.env` bị bỏ qua |
| 2 | 1 | khung API và giao diện; S1: AU1–AU5 và bộ canh; S2: mô hình, seed, API danh mục, UI kit; S3: mô hình `Report`, RP1, RP2; S4: RP7 và M3 khung | **G-A**: `npm run dev` chạy; đăng nhập bằng tài khoản seed; M3 hiện dữ liệu seed |
| 3 | 2 | S1: quản trị người dùng, hồ sơ; S2: M10; S3: RP3–RP5, M5, M4; S4: API bình luận, bình chọn | **G-B**: đăng ký, tạo phản ánh, thấy trong danh sách |
| 4 | 3 | S3: hộp thư M7; S4: giao diện bình luận, bình chọn, RP8; S1: xoay vòng refresh, giới hạn tốc độ, đổi mật khẩu | **G-C (giữa kỳ)**: đủ mục 1–4 của đề chạy cục bộ; demo nội bộ; mỗi người ≥ 9 commit |
| 5 | 4 | S4: thống kê M8; S1: deploy lần đầu (Atlas, Render, Netlify); cả nhóm: test API, responsive lần 1 | **G-D**: bản deploy chạy kiểm khói BT61 |
| 6 | 5 | cứng hóa: danh sách bảo mật §7, E2E, README, nháp báo cáo, ảnh chụp, bài tập sửa trực tiếp (§11.5 hàng 12) | **G-E**: mọi test BT01–BT65 đạt hoặc có lý do ghi rõ |
| 7 | 6 | **đóng băng tính năng** 5 ngày trước hạn; chỉ sửa lỗi; tập demo hai lần; quét bí mật toàn lịch sử; nộp | **G-F**: gói nộp đủ (§13.5) |

### 11.5 Quy tắc Git, PR, AI

| # | Quy tắc | Chi tiết |
|---|---|---|
| 1 | nhánh `main` | được bảo vệ: **không** đẩy thẳng; mọi thay đổi qua PR có ít nhất một người duyệt **khác** chủ PR; CI xanh mới được merge |
| 2 | tên nhánh | `feat/<lát cắt>-<mô tả ngắn>` (ví dụ `feat/s2-areas-crud`), `fix/…`, `docs/…` |
| 3 | thông điệp commit | Conventional Commits, **viết tiếng Anh** theo STD-97 để khớp City OS khi hợp nhất: `feat(s2): add delete-area endpoint`; mỗi commit nhỏ và một ý; mô tả PR và ghi chú vấn đáp viết tiếng Việt (đổi sang tiếng Việt nếu giảng viên yêu cầu) |
| 4 | **tác giả commit là chủ lát cắt** | mỗi người đặt `user.name` và `user.email` đúng tài khoản GitHub của mình; không commit thay người khác; làm đôi thì thêm dòng `Co-authored-by` |
| 5 | nhịp commit | mỗi thành viên ít nhất 3 commit mỗi tuần, rải trên các ngày khác nhau (**U**); không dồn vào ngày cuối |
| 6 | mẫu PR | các mục: Mô tả; Lát cắt; Điểm cuối hoặc màn hình; Cách kiểm; **Ghi chú vấn đáp** (năm dòng chủ lát cắt tự giải thích thay đổi); Đã chạy lint và test; Có dùng AI không (có hoặc không, phần nào) |
| 7 | README mục 8 | cập nhật khi đổi người làm; phải khớp `git shortlog -sn` theo thư mục của lát cắt (§11.6) |
| 8 | không đưa vào Git | `node_modules`, `dist`, `.env`, bản sao lưu, dữ liệu thật |
| 9 | lịch sử | **không** `git push --force` lên `main`; chỉ sửa lịch sử trên nhánh cá nhân chưa ai dùng |
| 10 | xung đột | người mở PR sau tự `rebase`; không sửa tệp của lát cắt khác khi chưa báo chủ |
| 11 | AI hỗ trợ | (a) chỉ khi giảng viên cho phép (§2.5 hàng 2); (b) chủ lát cắt **đọc và hiểu mọi dòng** trước khi commit; (c) ghi `Assisted-by: <tên công cụ>` ở thân commit hoặc PR (quy ước nhóm, **U**) và một dòng vào `docs/ai-log.md` (ngày, mục đích, phần mã); (d) không dán bí mật hay dữ liệu cá nhân vào công cụ AI; (e) không nộp mã mình không giải thích được |
| 12 | **bài tập sửa trực tiếp** | ở tuần 5 và 6, mỗi người tập thêm **một trường mới** (ví dụ `priority` cho phản ánh, hoặc `website` cho khu vực) xuyên giao diện, API, CSDL trong 15 phút mà không xem tài liệu; giảng viên có thể yêu cầu sửa mã trực tiếp khi vấn đáp (**U**) |
| 13 | lỡ làm lộ bí mật | quy trình ở §7.6 hàng 6; báo trưởng nhóm ngay |

### 11.6 Vùng ghi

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
| 10 | `docs/report/**` | mỗi người viết chương của lát cắt mình (§13.1); TV1 ghép | như nhóm 4 |

---

## 12. Nghiệm thu và kiểm thử

### 12.1 Ma trận nghiệm thu

Mỗi hàng ứng với một điều khoản của đề (§2.1–§2.4). "Cách kiểm" tham chiếu bộ test ở §12.3.

| # | Điều khoản của đề | Tiêu chí đạt (đo được) | Cách kiểm | Bằng chứng nộp |
|---|---|---|---|---|
| AC01 | Frontend dùng Vite | `apps/btl-web` có `vite.config.ts`; `npm run build` tạo `dist/` | chạy lệnh | nhật ký dựng |
| AC02 | React Router, ≥ 6 màn hình | 10 màn hình ở §4.3 truy cập được theo đúng bộ canh | BT52, BT58, BT59 | danh sách tuyến, ảnh chụp |
| AC03 | giao diện responsive | không cuộn ngang ở 360 px; menu và bảng chuyển dạng ở dưới `md` | BT57 | 18 ảnh chụp ở §12.4 |
| AC04 | Context cho đăng nhập | `AuthContext` giữ phiên (§8.3 hàng 1) | BT50 | mã và báo cáo S1 |
| AC05 | Redux Toolkit | store có RTK Query, slice `reportDraft`, slice `ui` | BT51, BT54 | mã và báo cáo S3 |
| AC06 | Express REST đúng method và mã trạng thái | 40 điểm cuối ở §6.4 trả đúng mã 200, 201, 204, 400, 401, 403, 404, 409, 422, 429 | BT01–BT49 | báo cáo kiểm thử |
| AC07 | middleware xử lý lỗi | mọi lỗi có dạng §6.1 hàng 5; 500 không lộ chi tiết | BT49 | báo cáo S1 |
| AC08 | MongoDB, Mongoose, ≥ 3 collection có quan hệ | 7 collection, tham chiếu `ObjectId`, hiển thị dữ liệu liên kết (`populate`) | BT20–BT25, BT39–BT41 | sơ đồ §5.2 |
| AC09 | Git commit đều | mỗi người ≥ 3 commit mỗi tuần trong 5 tuần (**U**) | `git shortlog` theo tuần | lịch sử Git |
| AC10 | README hướng dẫn chạy | người **không** viết README chạy theo README từ bản sao sạch và đăng nhập được | BT65 | biên bản kiểm |
| AC11 | không lộ `.env` | quét bí mật sạch trên diff và toàn lịch sử | BT62 | kết quả quét |
| AC12 | JWT | access JWT HS256 15 phút, refresh xoay vòng, phát hiện dùng lại | BT05–BT09 | báo cáo S1 |
| AC13 | bcrypt | băm trong CSDL bắt đầu bằng `$2`, hệ số ≥ 10 ở `production` | BT01 | báo cáo S1, kết quả `bench:bcrypt` |
| AC14 | phân quyền theo vai | bảng RBAC §7.2 đúng ở **mọi** điểm cuối và mọi vai | BT42, BT52 | bảng ma trận kết quả |
| AC15 | deploy lên Internet | giao diện và API chạy trên Internet, kiểm khói đạt | BT61 | hai địa chỉ, ảnh chụp |
| AC16 | mỗi người ≥ 1 chức năng đủ thêm, sửa, xóa | demo thêm, sửa, xóa của từng người (cột "CRUD chứng minh" §4.2) | BT58, BT59, trình diễn | kịch bản demo §13.3 |
| AC17 | phân công trong README khớp lịch sử commit | `git shortlog` theo thư mục lát cắt khớp README mục 8 | đối chiếu thủ công | README, lịch sử Git |
| AC18 | mỗi người giải thích code FE và BE | mỗi người trả lời đúng ≥ 80% ngân hàng câu hỏi của lát cắt và qua bài tập sửa trực tiếp | tập vấn đáp (§13.4) | biên bản tập |
| AC19 | nộp báo cáo, kho, slide, liên kết deploy | gói nộp đủ theo §13.5 | danh sách §13.5 | gói nộp |
| AC20 | dữ liệu mẫu tái lập | hai lần seed cùng hạt giống cho cùng bộ dữ liệu | BT65 (bước seed) | – |
| AC21 | kiểm dữ liệu đầu vào | trường lạ, sai kiểu, quá dài bị 422 hoặc 413 | BT02, BT21, BT44, BT45 | – |
| AC22 | tiêu đề bảo mật, CORS | đúng §7.5 | BT48 | – |
| AC23 | giới hạn tốc độ | 429 kèm `Retry-After` | BT46 | – |
| AC24 | toàn vẹn tham chiếu | các quy tắc §5.9 | BT13, BT14, BT18, BT25, BT28 | – |

### 12.2 Định nghĩa "xong" của mỗi lát cắt

| # | Mục | Điều kiện |
|---|---|---|
| 1 | điểm cuối | mọi điểm cuối của lát cắt có ≥ 1 test thành công **và** ≥ 1 test lỗi đặc thù (§6.4); khớp `docs/API.md` |
| 2 | màn hình | có đủ bốn trạng thái (tải, rỗng, lỗi, thành công); đạt ba độ rộng 360, 768, 1280 px; ảnh chụp đã nộp |
| 3 | dữ liệu | ràng buộc §5 và quy tắc toàn vẹn §5.9 của lát cắt có test |
| 4 | mã | `npm run lint`, `npm run typecheck`, `npm test` xanh; không còn `console.log` gỡ lỗi |
| 5 | tài liệu | README mục 8 và chương báo cáo của lát cắt đã viết; `docs/API.md` cập nhật |
| 6 | vấn đáp | chủ lát cắt trả lời ngân hàng câu hỏi (§13.4) hai lần liên tiếp không nhìn tài liệu; qua bài tập sửa trực tiếp |
| 7 | demo | có mục trong kịch bản demo (§13.3), đã chạy thử trên bản deploy |

### 12.3 Bộ test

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
| BT42 | api | ma trận RBAC | với **mỗi** điểm cuối ở §6.4 và mỗi vai (khách, công dân, cán bộ, admin) mã 401, 403 hoặc 2xx đúng §7.2; bảng sinh tự động từ danh mục điểm cuối | S1 |
| BT43 | api | không SSRF | lưu `imageUrls` không phát sinh yêu cầu mạng ra ngoài; không có tuyến nào nhận URL để tải | S1 |
| BT44 | api | tiêm | `email` là `{ "$gt": "" }` ở AU2 ⇒ 422; `q` là `{ "$ne": null }` ⇒ 422; phản hồi không có `passwordHash`, `searchKey`, `__v` | S1 |
| BT45 | api | thân và kiểu | thân > 100 KB ⇒ 413; JSON hỏng ⇒ 400; `Content-Type` là `text/plain` ⇒ 415 | S1 |
| BT46 | api | giới hạn tốc độ | vượt `BTL_RATE_LOGIN_MAX` ⇒ 429 kèm `Retry-After`; tương tự đăng ký, bình luận, tạo phản ánh | S1 |
| BT47 | api | tham số danh sách | `limit` là 1000 ⇒ 422; `page` là 0 ⇒ 422 | S4 |
| BT48 | api | tiêu đề và CORS | có tiêu đề `helmet`; nguồn trong danh sách nhận tiêu đề CORS, nguồn lạ **không**; preflight cho phép `Authorization`; nhật ký không chứa mật khẩu hay token | S1 |
| BT49 | api | hình dạng lỗi | mọi mã ở §6.3 có dạng `{ error: { code, message, requestId } }`; 500 không lộ ngăn xếp; đường dẫn lạ ⇒ 404 `NOT_FOUND` | S1 |
| BT50 | ui | `AuthContext` | `booting` ⇒ `authenticated` khi có refresh token hợp lệ; ⇒ `anonymous` khi AU3 lỗi | S1 |
| BT51 | ui | `baseQuery` | 401 `TOKEN_EXPIRED` ⇒ gọi AU3 một lần rồi thử lại; hai yêu cầu song song chỉ gọi AU3 **một** lần | S1 |
| BT52 | ui | bộ canh tuyến | `RequireAuth` chuyển `/login?next=…`; `next` ngoại lai (`//evil`) bị bỏ; `RequireRole` hiện `/403` | S1 |
| BT53 | ui | biểu mẫu đăng nhập, đăng ký | lỗi hiện dưới từng trường; nút vô hiệu khi đang gửi; thông điệp theo mã lỗi (§8.4) | S1 |
| BT54 | ui | M5 | nháp lưu ở `reportDraft` và khôi phục sau khi tải lại; gửi xong xóa nháp; bước không hợp lệ không cho chuyển | S3 |
| BT55 | ui | M3 | bộ lọc nằm trên URL (tải lại giữ nguyên); phân trang; trạng thái rỗng và lỗi | S4 |
| BT56 | ui | M4 | nút theo `viewer` (chủ thấy sửa, xóa khi `new`; cán bộ chỉ thấy các đích trong `allowedTransitions`); bình chọn lạc quan và hoàn tác khi lỗi | S3 |
| BT57 | tay | responsive | ảnh chụp 360, 768, 1280 px không cuộn ngang; menu mở được ở 360 px | cả nhóm |
| BT58 | e2e | luồng chính | đăng ký → đăng nhập → tạo phản ánh → cán bộ tiếp nhận, xử lý, hoàn tất → công dân bình luận → thống kê tăng | cả nhóm |
| BT59 | e2e | quản trị | admin tạo cán bộ, thêm khu vực và loại, khóa người dùng; người bị khóa không đăng nhập được | cả nhóm |
| BT60 | e2e | làm mới phiên | giả lập access token hết hạn; thao tác kế tiếp **không** bị đăng xuất | S1 |
| BT61 | tay | kiểm khói sau deploy | các việc ở §10.3 hàng 7 đều đạt | S1 |
| BT62 | tay | quét bí mật | sạch trên diff và toàn lịch sử; `.env` bị bỏ qua | S1 |
| BT63 | api | đồng bộ danh mục API | `docs/API.md` liệt kê đúng 40 điểm cuối so khớp tự động với bảng tuyến Express đã đăng ký | S2 |
| BT64 | api và ui | đồng bộ giới hạn | `docs/limits.json` khớp hằng số của API và của giao diện (hai test, mỗi phía một) | S2 |
| BT65 | tay | README từ bản sao sạch | người **không** viết README tạo bản sao mới, làm theo README, dựng seed hai lần (cùng dữ liệu), đăng nhập được | cả nhóm |

Chỉ tiêu độ phủ (**U**): phần API ≥ 70% dòng lệnh; mỗi điểm cuối có ít nhất một test thành công và một test lỗi.

### 12.4 Bằng chứng responsive và trải nghiệm

| # | Bằng chứng | Quy cách | Nơi lưu |
|---|---|---|---|
| 1 | ảnh chụp | tối thiểu M1, M3, M4, M5, M7, M10 ở 360, 768, 1280 px = 18 ảnh; đặt tên `M3-360.png` | `docs/screenshots/` |
| 2 | kiểm công cụ | Lighthouse trên M3 và M4 (Chrome DevTools): Accessibility ≥ 90 và Best Practices ≥ 90 (**U**) | ảnh chụp kết quả trong báo cáo chương 7 |
| 3 | bốn trạng thái | ảnh chụp trạng thái tải, rỗng, lỗi của M3 | báo cáo chương của S4 |
| 4 | biểu ngữ khởi động | ảnh chụp biểu ngữ ở §8.4 hàng 8 (tắt API rồi mở trang) | báo cáo chương 8 |

---

## 13. Báo cáo, slide, demo, vấn đáp

### 13.1 Cấu trúc báo cáo

Mỗi người viết **chương của lát cắt mình** (đề cấm chia kiểu "người viết báo cáo", §2.2 hàng 3).

| # | Chương | Nội dung | Người viết | Số trang (**U**) |
|---|---|---|---|---|
| 0 | bìa, mục lục | tên đề tài, thành viên, mã sinh viên | trưởng nhóm | 2 |
| 1 | giới thiệu | vấn đề, mục tiêu, phạm vi, bốn vai người dùng (§4.1) | trưởng nhóm tổng hợp | 2 |
| 2 | phân tích và thiết kế chung | kiến trúc ba lớp, mô hình dữ liệu (§5), danh mục API (§6), bảo mật tổng quan | TV1 và TV2 | 4–5 |
| 3 | S1 Tài khoản và bảo mật | sơ đồ tuần tự đăng nhập và làm mới, JWT, bcrypt, RBAC, giới hạn tốc độ | TV1 | 4–5 |
| 4 | S2 Danh mục và dữ liệu mẫu | CRUD danh mục, toàn vẹn tham chiếu (§5.9), seed, `useFormState` | TV2 | 3–4 |
| 5 | S3 Phản ánh và xử lý | máy trạng thái (§4.4), cập nhật có điều kiện, nháp Redux, ẩn danh | TV3 | 4–5 |
| 6 | S4 Tương tác, tìm kiếm, thống kê | phân trang, tìm kiếm không dấu, bình chọn lặp lại an toàn, aggregation | TV4 | 4–5 |
| 7 | kiểm thử và kết quả | tóm tắt ma trận BT (§12.3), độ phủ, ảnh chụp responsive (§12.4) | cả nhóm | 2–3 |
| 8 | triển khai | nền tảng, các bước (§10.3), địa chỉ, vận hành | TV1 | 2 |
| 9 | kết luận | kết quả, hạn chế (§14), hướng phát triển lên City OS (§3.3) | trưởng nhóm | 1 |
| P | phụ lục | A bảng phân công và đóng góp (khớp Git); B hướng dẫn chạy; C bảng API; D email tài khoản demo | – | – |

Mỗi chương lát cắt (3–6) gồm: mục tiêu; giao diện (ảnh chụp); API (bảng điểm cuối của lát cắt); dữ liệu; một hoặc hai luồng quan trọng (sơ đồ tuần tự hoặc máy trạng thái); thử nghiệm; khó khăn và cách giải quyết; một đoạn mã tiêu biểu **không quá 20 dòng** trích từ kho kèm giải thích.

### 13.2 Slide

Khoảng 14 slide, thời lượng trình bày khoảng 20 phút (**U**: khớp theo giới hạn giảng viên đặt).

| # | Slide | Nội dung | Người trình bày | Phút |
|---|---|---|---|---|
| 1 | tiêu đề | tên đề tài, nhóm | trưởng nhóm | 0,5 |
| 2 | bài toán và người dùng | vì sao cần cổng phản ánh; bốn vai | trưởng nhóm | 1 |
| 3 | kiến trúc và công nghệ | sơ đồ §10.1; bảng công nghệ | TV1 | 1 |
| 4 | mô hình dữ liệu | sơ đồ §5.2 | TV2 | 1 |
| 5 | demo luồng chính | chuyển sang demo (§13.3) | cả nhóm | 3 |
| 6 | S1 | JWT, bcrypt, RBAC, làm mới token | TV1 | 2 |
| 7 | S2 | CRUD danh mục, toàn vẹn, seed | TV2 | 2 |
| 8 | S3 | máy trạng thái, nháp Redux, ẩn danh | TV3 | 2 |
| 9 | S4 | tìm kiếm, phân trang, bình chọn, thống kê | TV4 | 2 |
| 10 | bảo mật | đối chiếu OWASP (§7.4) | TV1 | 1 |
| 11 | kiểm thử | ma trận BT, độ phủ | TV4 | 1 |
| 12 | triển khai | Atlas, Render, Netlify; xử lý khởi động lạnh | TV1 | 1 |
| 13 | đóng góp và bài học | bảng phân công, hướng phát triển | trưởng nhóm | 1 |
| 14 | hỏi đáp | – | cả nhóm | – |

### 13.3 Kịch bản demo (7–10 phút trực tiếp)

Chuẩn bị 10 phút trước: đánh thức API (§10.4 hàng 1); mở ba hồ sơ trình duyệt đã đăng nhập (công dân, cán bộ, admin); phóng chữ 110%; tắt thông báo.

| # | Bước | Người | Thao tác | Điều cần cho thấy | Nếu hỏng |
|---|---|---|---|---|---|
| 1 | tài khoản | TV1 | đăng ký tài khoản mới, đăng nhập | phiên JWT; chỉ `btl.rt` trong `localStorage` | dùng tài khoản công dân có sẵn |
| 2 | tạo phản ánh | TV3 | biểu mẫu ba bước, **tải lại trang giữa chừng** | nháp còn nguyên (Redux và `sessionStorage`); xem chi tiết | điền lại, bỏ phần tải lại |
| 3 | tìm kiếm và tương tác | TV4 | trang chủ: lọc "ngập", chọn khu vực, phân trang; bình chọn; thêm, sửa, xóa bình luận | bộ lọc trên URL; số bình chọn đổi tức thời | bỏ phân trang, giữ lọc |
| 4 | xử lý | TV3 | đăng nhập cán bộ, hộp thư, tiếp nhận, xử lý, hoàn tất kèm ghi chú | dòng thời gian trạng thái; công dân thấy kết quả | đổi sang phản ánh seed ở `in_progress` |
| 5 | danh mục | TV2 | admin thêm khu vực; thử **xóa mục đang dùng** ⇒ `IN_USE`; ẩn mục | quy tắc toàn vẹn | chỉ thêm và sửa |
| 6 | người dùng | TV1 | admin tạo cán bộ; **khóa** một người dùng; người đó đăng nhập bị chặn | phân quyền, thu hồi phiên | bỏ bước chặn |
| 7 | thống kê | TV4 | mở M8: số liệu đã đổi theo các thao tác vừa làm | tổng hợp bằng aggregation | dùng ảnh chụp |
| 8 | responsive | TV1 | thu cửa sổ về 360 px: menu, thẻ thay bảng | giao diện đáp ứng | dùng chế độ thiết bị của DevTools |

### 13.4 Ngân hàng câu hỏi vấn đáp

Mỗi người phải trả lời được các câu của lát cắt mình **và** các câu chung, bằng lời của mình, không đọc tài liệu. Cột "Ý chính" chỉ nêu điểm cần có.

| # | Lát cắt | Câu hỏi | Ý chính của câu trả lời | Tham chiếu |
|---|---|---|---|---|
| 1 | S1 | bcrypt khác băm thường (SHA-256) ở điểm nào; hệ số là gì | hàm băm **chậm** có muối riêng; hệ số *c* nghĩa là 2^*c* vòng; chọn 10–12 sao cho ≤ 600 ms để chống dò vét | §7.1 |
| 2 | S1 | JWT gồm những phần nào; vì sao access 15 phút còn refresh 7 ngày | `header.payload.signature`, ký HMAC; token ngắn hạn giảm thiệt hại khi lộ, refresh dài hạn nhưng thu hồi được | §7.1 |
| 3 | S1 | vì sao refresh token lưu **băm** | lộ CSDL cũng không dùng được token | §5.7 |
| 4 | S1 | phát hiện dùng lại refresh token để làm gì | token bị đánh cắp: cả họ bị thu hồi, buộc đăng nhập lại | §6.5 hàng 3 |
| 5 | S1 | vì sao không tin `role` trong JWT | token sống 15 phút; lấy vai từ CSDL để khóa hay đổi vai có hiệu lực ngay | §7.1 hàng 10 |
| 6 | S1 | vì sao access token ở bộ nhớ, refresh ở `localStorage` | giao diện và API khác miền nên cookie cross-site bị chặn; đánh đổi rủi ro XSS bằng CSP và thời hạn ngắn | §7.1 hàng 13 |
| 7 | S1 | CORS là gì; vì sao có preflight | trình duyệt chặn đọc phản hồi khác nguồn trừ khi máy chủ cho phép; `Authorization` kích hoạt preflight `OPTIONS` | §7.5 |
| 8 | S1 | vì sao lần đầu mở bản deploy chậm | Render ngủ sau 15 phút, khởi động lại khoảng 1 phút | §10.4 |
| 9 | S1 | (sửa trực tiếp) thêm trường vào hồ sơ | đường đi: schema kiểm đầu vào, model, controller, biểu mẫu, `docs/API.md` | §11.5 hàng 12 |
| 10 | S2 | vì sao `code` bất biến | là khóa nghiệp vụ được tham chiếu; đổi tên không ảnh hưởng | §5.4 |
| 11 | S2 | vì sao xóa trả 409 thay vì xóa dây chuyền | giữ dữ liệu; MongoDB không có khóa ngoại nên service tự kiểm | §5.9 hàng 2 |
| 12 | S2 | `populate` khác `$lookup` ở đâu | `populate` là truy vấn thứ hai ở phía ứng dụng; `$lookup` nối ngay trong CSDL | §5.2 |
| 13 | S2 | dữ liệu mẫu tái lập bằng cách nào | hạt giống cố định `20261117` | §5.10 |
| 14 | S2 | những chỉ mục nào, vì sao | theo truy vấn thật: lọc theo trạng thái, loại, khu vực, người gửi; duy nhất cho email, mã | §5.8 |
| 15 | S2 | `useFormState` hoạt động ra sao | giữ giá trị, kiểm schema bằng `safeParse`, trả lỗi theo trường | §8.1 hàng 11 |
| 16 | S3 | vì sao chuyển trạng thái bằng cập nhật có điều kiện | tránh đua: hai cán bộ cùng bấm thì chỉ một thành công | §5.9 hàng 8 |
| 17 | S3 | vì sao `statusHistory` nhúng còn bình luận tham chiếu | nhúng khi bị chặn số lượng và luôn đọc cùng; tham chiếu khi không bị chặn và cần phân trang | §5.9 hàng 9 |
| 18 | S3 | vì sao công dân chỉ sửa khi `new` | sau khi đã tiếp nhận, nội dung đổi sẽ làm lịch sử xử lý mất nghĩa | §4.4 |
| 19 | S3 | nháp Redux khác `sessionStorage` thế nào | Redux giữ trong bộ nhớ, `sessionStorage` giúp qua lần tải lại; mất khi đóng tab | §8.3 hàng 5 |
| 20 | S3 | `dueAt` tính thế nào và vì sao lưu sẵn | `createdAt` + `slaHours` của loại; lưu sẵn để lọc, sắp xếp bằng chỉ mục | §5.6 hàng 14 |
| 21 | S3 | vì sao làm tròn tọa độ | riêng tư: không lưu vị trí chính xác của người báo | §5.6 hàng 6 |
| 22 | S3 | ẩn danh được thực hiện ở đâu | ở máy chủ khi chiếu dữ liệu theo vai; không phải ở giao diện | §6.5 |
| 23 | S4 | phân trang `skip` và `limit`: ưu và nhược | dễ nhảy trang; chậm khi trang sâu nên chặn ở 10 000 | §6.2 |
| 24 | S4 | tìm kiếm tiếng Việt không dấu làm thế nào | `searchKey` đã bỏ dấu và hạ chữ thường; so khớp bằng regex đã thoát; không dùng `$text` vì chưa kiểm hành vi với chữ Việt | §5.6 |
| 25 | S4 | bình chọn lặp lại không tăng số đếm bằng cách nào | chỉ mục duy nhất (`reportId`, `userId`); chỉ `$inc` khi thực sự tạo bản ghi | §6.5 hàng 6 |
| 26 | S4 | số đếm phi chuẩn hóa: lợi, hại, chữa lệch | đọc nhanh, sắp xếp được; có thể lệch khi tiến trình chết giữa hai bước; `db:recount` | §5.9 hàng 5 |
| 27 | S4 | thống kê dùng những phép gì | `$group`, `$facet`, `$dateTrunc` theo múi giờ `Asia/Ho_Chi_Minh` | §6.4 ST1–ST4 |
| 28 | S4 | cập nhật lạc quan hoạt động ra sao | cập nhật cache trước, gọi API, hoàn tác khi lỗi (`onQueryStarted`) | §8.3 hàng 10 |
| 29 | S4 | vì sao bộ lọc ở URL | chia sẻ liên kết, nút Quay lại, một nguồn sự thật | §8.3 hàng 7 |
| 30 | chung | Context và Redux: dùng khi nào | Context cho phiên (đổi hiếm, mọi nơi cần); Redux Toolkit cho dữ liệu máy chủ và trạng thái giao diện phức tạp | §8.3 |
| 31 | chung | middleware lỗi hoạt động thế nào | Express 5 chuyển lỗi bất đồng bộ tới middleware cuối chuỗi; ánh xạ về một dạng lỗi duy nhất | §6.3 |
| 32 | chung | PUT, PATCH, POST khác nhau; vì sao 201, 204, 409, 422 | PUT idempotent, PATCH sửa một phần, POST tạo hoặc hành động; 409 xung đột trạng thái; 422 sai nội dung | §6.1 |
| 33 | chung | phần nào dùng AI; hiểu đến đâu | nêu thật; chủ lát cắt giải thích được mọi dòng | §11.5 hàng 11 |
| 34 | chung | nếu có 10 000 người dùng cùng lúc | giới hạn hiện tại: giới hạn tốc độ trong bộ nhớ, Atlas 100 thao tác mỗi giây, một bản sao; hướng: Redis, bộ nhớ đệm, nhiều bản sao | §14 điểm mở 8 |
| 35 | chung | vì sao chọn đề tài này | tái dùng miền "phản ánh của công dân" của City OS; có đủ vai trò, quan hệ, thống kê | §3.2 B2 |

### 13.5 Gói nộp và lịch đếm ngược

| # | Mốc | Việc làm |
|---|---|---|
| 1 | T − 7 ngày | đóng băng tính năng; Atlas bấm tiếp tục cụm nếu đang tạm dừng; chạy toàn bộ BT; quét bí mật toàn lịch sử |
| 2 | T − 3 ngày | tập demo lần 1 trên bản deploy; mỗi người qua ngân hàng câu hỏi; bài tập sửa trực tiếp |
| 3 | T − 1 ngày | báo cáo bản cuối (PDF); slide; README đã kiểm từ bản sao sạch (BT65); sao lưu `mongodump`; sạc pin, mang cáp |
| 4 | **gói nộp** | (a) báo cáo PDF; (b) liên kết kho (công khai hoặc đã cấp quyền cho giảng viên); (c) slide; (d) liên kết deploy giao diện và API; (e) email tài khoản demo (mật khẩu đưa riêng) |
| 5 | ngày bảo vệ, T − 10 phút | đánh thức API; mở ba hồ sơ trình duyệt; kiểm phương án B (Compose) chạy được trên laptop |
---

## 14. Rủi ro và điểm mở

### 14.1 Rủi ro

Xác suất và ảnh hưởng: T thấp, V vừa, C cao (**U**: đánh giá chủ quan của người viết, nhóm cập nhật theo thực tế).

| # | Rủi ro | Xác suất | Ảnh hưởng | Biện pháp | Chủ | Dấu hiệu sớm |
|---|---|---|---|---|---|---|
| BR1 | đề tài ngoài danh sách bị giảng viên từ chối | V | C | xin chấp thuận bằng văn bản ở tuần 0; phương án dự phòng đổi lớp vỏ sang đề tài "Diễn đàn hỏi đáp" trên cùng mô hình dữ liệu (§2.5 hàng 1) | TV1 | chưa có trả lời sau 3 ngày |
| BR2 | giảng viên cấm hoặc hạn chế dùng AI | V | V | áp dụng §11.5 hàng 11 bất kể; hỏi sớm bằng văn bản; mọi người đọc và hiểu mã | TV1 | thông báo của giảng viên |
| BR3 | thành viên không giải thích được code của mình | V | C | ghi chú vấn đáp trong mỗi PR; tập vấn đáp; bài tập sửa trực tiếp (§11.5 hàng 12) | từng chủ lát cắt | trả lời sai > 20% ngân hàng câu hỏi |
| BR4 | phân công không khớp lịch sử Git (dồn commit, commit hộ) | V | C | tác giả commit là chủ lát cắt; ≥ 3 commit mỗi tuần; đối chiếu `git shortlog` hằng tuần (§11.5 hàng 4, 5, 7) | TV1 | một người có ít commit ở hai tuần liên tiếp |
| BR5 | Render ngủ làm hỏng demo | C | V | làm nóng, biểu ngữ khởi động, phương án B và C (§10.4) | TV1 | lần đầu mở bản deploy chậm hơn 30 giây |
| BR6 | chính sách gói miễn phí đổi hoặc hết hạn mức | V | V | kiểm lại trang giá trước khi deploy; phương án B (Compose) luôn sẵn sàng; chỉ một dịch vụ Render (§10.4 hàng 5) | TV1 | email thông báo của nền tảng |
| BR7 | Atlas tạm dừng sau 30 ngày không hoạt động; danh sách IP mở `0.0.0.0/0` | V | V | nhắc bấm tiếp tục cụm trước hạn một tuần; mật khẩu mạnh; vai chỉ `readWrite` một CSDL; TLS | TV1 | cụm ở trạng thái Paused |
| BR8 | lộ bí mật (`.env`, chuỗi kết nối, khóa JWT) | V | C | §7.6, §9.5; quét bí mật trong CI; đổi bí mật ngay khi nghi ngờ | TV1 | công cụ quét báo cáo |
| BR9 | XSS đánh cắp refresh token ở `localStorage` | T | C | CSP chặt, cấm `dangerouslySetInnerHTML`, xoay vòng và phát hiện dùng lại, thu hồi khi đổi mật khẩu (§7.1) | TV1 | báo cáo CSP trong console |
| BR10 | phình phạm vi (bản đồ, tải ảnh, email) | C | V | giữ §4.5; đóng băng tính năng 5 ngày trước hạn (§11.4) | TV1 | nhánh mới ngoài danh sách điểm cuối |
| BR11 | lệch số đếm `voteCount`, `commentCount` vì không có giao dịch | V | T | `$inc` sau khi ghi; `db:recount`; test BT37, BT38 | TV4 | số đếm khác số bản ghi |
| BR12 | `docs/API.md`, `docs/limits.json` lệch với mã | V | V | BT63, BT64 chạy trong CI | TV2 | test đồng bộ đỏ |
| BR13 | phiên bản gói mang nhãn **U** gây hỏng khi nâng cấp | V | V | chốt phiên bản chính xác ở lần cài đầu; ghi vào README; không nâng cấp trong hai tuần cuối | TV1 | `npm ci` lỗi |
| BR14 | thành viên rời nhóm hoặc nghỉ dài | T | C | bảng cắt giảm ở §11.2; phân công lại ghi vào README và lịch sử | TV1 | một người im lặng quá 5 ngày |
| BR15 | tìm kiếm chậm khi dữ liệu lớn (regex không dùng chỉ mục) | T | T | chấp nhận dưới 10 000 phản ánh; nâng lên chỉ mục `$text` hoặc Atlas Search sau khi đo (BO9) | TV4 | RP7 có `q` chậm hơn 1 giây |

### 14.2 Điểm mở

Mỗi điểm mở có đề xuất xử lý; số thứ tự **được tham chiếu** từ các mục trước (§4.5, §7.3, §7.5, §10.3).

| # | Điểm mở | Đề xuất khởi đầu | Khi nào quyết |
|---|---|---|---|
| BO1 | đề tài ngoài danh sách 16 đề tài có được chấp nhận không | xem §2.5 hàng 1 | tuần 0 |
| BO2 | quy định về dùng AI | xem §2.5 hàng 2 | tuần 0 |
| BO3 | AU1 trả 409 khi email trùng nên lộ email nào đã đăng ký | chấp nhận ở BTL; muốn tránh phải trả phản hồi chung và gửi email xác nhận (cần dịch vụ gửi thư) | sau BTL |
| BO4 | không có quên mật khẩu, xác thực hai lớp, đăng nhập mạng xã hội | ngoài phạm vi (§4.5 hàng 5); mở rộng khi vào City OS | sau BTL |
| BO5 | refresh token ở `localStorage` chịu rủi ro XSS | nếu giao diện và API cùng "site" (ví dụ qua proxy `/api` cùng tên miền gốc) thì chuyển sang cookie `HttpOnly`, `Secure`, `SameSite`; nền tảng miễn phí hiện cho khác miền nên không áp dụng được | khi có tên miền chung |
| BO6 | Atlas phải mở `0.0.0.0/0` | giữ nguyên ở BTL; muốn thu hẹp cần IP đầu ra cố định (trả phí) | sau BTL |
| BO7 | ping giữ thức có vi phạm điều khoản Render không | không dựa vào ping cho cả học kỳ; chỉ dùng 24 giờ trước buổi bảo vệ sau khi đọc điều khoản | tuần 5 |
| BO8 | kho giới hạn tốc độ nằm trong bộ nhớ: không chia sẻ giữa các bản sao, mất khi khởi động lại | đủ cho một bản sao; nhiều bản sao dùng Redis như City OS | khi tăng quy mô |
| BO9 | tìm kiếm: `searchKey` và regex, hay chỉ mục `$text`, hay Atlas Search | giữ `searchKey`; đo trên dữ liệu thật rồi quyết | tuần 5 |
| BO10 | phiên bản gói nhãn **U** | chốt ở lần cài đầu ở tuần 0: `bcryptjs`, `zod`, `vitest`, `@testing-library/*`, `@vitejs/plugin-react`, `@tailwindcss/vite`, `react-redux`, `tsx`, `eslint`, `typescript-eslint`, `playwright`, `gitleaks`, ảnh `nginx-unprivileged` | tuần 0 |
| BO11 | danh mục khu vực hành chính của Hà Nội sau cải cách 2025 | hồ sơ chỉ dùng **khu vực mẫu**; muốn dùng danh mục chính thức thì nạp từ nguồn của cơ quan có thẩm quyền | trước demo công khai |
| BO12 | tải ảnh lên | dùng liên kết ảnh ở BTL (§4.5 hàng 1) | sau BTL |
| BO13 | phân quyền theo khu vực cho cán bộ | `users.areaId` chỉ để lọc mặc định (§4.5 hàng 6) | sau BTL |
| BO14 | ngày nộp, ngày bảo vệ, hình thức nộp, yêu cầu nền tảng deploy | xem §2.5 hàng 4, 5, 6 | tuần 0 |
| BO15 | tên API chính xác của React Router 8.4 (`createBrowserRouter`, `RouterProvider`, `lazy`) | kiểm theo tài liệu bản 8.4 ngay khi dựng khung giao diện | tuần 1 |
| BO16 | độ dài tối thiểu mật khẩu: NIST SP 800-63B-4 (2025) nêu tối thiểu 15 ký tự khi mật khẩu là yếu tố duy nhất (**T**: kiểm bản hiện hành) | hồ sơ BTL đặt 8 theo thông lệ bài tập; nâng lên 12 hoặc 15 nếu giảng viên yêu cầu mức bảo mật cao | tuần 1 |

---

## 15. Nguồn

Ngày truy cập các nguồn **W**: 2026-11-18 (trừ khi ghi khác). Nhãn **T**: kiến thức giáo trình chưa kiểm lại; **U**: chưa kiểm chứng.

| # | Nguồn | Địa chỉ | Dùng cho | Nhãn |
|---|---|---|---|---|
| 1 | đề bài `BTL.pptx` (6 slide, đính kèm 2026-11-16) | tệp đính kèm | §2 | nguồn gốc |
| 2 | Vite 8.1 is out | https://vite.dev/blog/announcing-vite8-1 | Vite 8.1.0 phát hành ngày 2026-06-23; Vite 8.0 hợp nhất trên một bộ đóng gói dựa trên Rolldown; thanh bên tài liệu hiển thị bản v8.3.7 | **W** |
| 3 | Vite 8.0 is out | https://vite.dev/blog/announcing-vite8 | tiêu đề lấy từ kết quả tìm kiếm, chưa đọc nội dung | **U** |
| 4 | Render, bài "Platforms with a real free tier for developers in 2026" (đăng 2026-04-23) | https://render.com/articles/platforms-with-a-real-free-tier-for-developers-in-2026 | dịch vụ web miễn phí ngủ sau 15 phút, khởi động lại khoảng 1 phút, 750 giờ mỗi workspace mỗi tháng; Postgres miễn phí hết hạn sau 30 ngày | **W** |
| 5 | cùng bài trên, phần Netlify và Vercel | cùng địa chỉ hàng 4 | Netlify: 100 GB băng thông, 300 phút dựng, không cần thẻ; Vercel Hobby: 100 GB băng thông; bài không nêu điều khoản thương mại | **W** |
| 6 | MongoDB Atlas, "Atlas Free Cluster Limits" | https://www.mongodb.com/docs/atlas/reference/free-shared-limitations/ | 0,5 GB, 500 kết nối, 100 thao tác mỗi giây, 10 GB vào và ra mỗi 7 ngày, MongoDB 8.0, sao lưu hằng ngày giữ 4 bản, tạm dừng sau 30 ngày không hoạt động; trang **không** nêu giao dịch, `$text`, danh sách IP | **W** |
| 7 | Render, trang giá và tài liệu gói miễn phí | https://render.com/pricing | 512 MB RAM, 0,1 CPU (ghi nhận ở phiên 2026-11-17, chưa kiểm lại hôm nay) | **U** |
| 8 | RFC 9110 HTTP Semantics | https://www.rfc-editor.org/rfc/rfc9110.html | mã trạng thái (mục 15), DELETE (mục 9.3.5) | **T** |
| 9 | RFC 6585 | https://www.rfc-editor.org/rfc/rfc6585.html | 429 (mục 4) | **T** |
| 10 | OWASP Password Storage Cheat Sheet | https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html | hệ số bcrypt | **T** |
| 11 | OWASP API Security Top 10 (2023) | https://owasp.org/API-Security/editions/2023/en/0x11-t10/ | §7.4 | **T** |
| 12 | NIST SP 800-63B | https://pages.nist.gov/800-63-4/sp800-63b.html | quy tắc mật khẩu (xem BO16) | **T** |
| 13 | WCAG 2.2 | https://www.w3.org/TR/WCAG22/ | tương phản, vùng chạm | **T** |
| 14 | Express, hướng dẫn chuyển sang 5 | https://expressjs.com/en/guide/migrating-5.html | `req.query` chỉ đọc; ký tự đại diện đường dẫn phải có tên | **T** |
| 15 | Tailwind CSS, cài đặt với Vite | https://tailwindcss.com/docs/installation/using-vite | `@import "tailwindcss"` và gói tích hợp Vite | **T** |
| 16 | Mongoose, tài liệu | https://mongoosejs.com/docs/ | `sanitizeFilter`, `strictQuery`, `populate` | **T** |
| 17 | React Router, tài liệu | https://reactrouter.com/ | tên API ở bản 8.4 | **U** (BO15) |
| 18 | `[03 §1.2]` và `[03 §1.3]` | nội bộ | pin: Node 24.x, npm, TypeScript 6.0.3, MongoDB 8.0.x, React 19.3.x, `@reduxjs/toolkit` 2.13.x, `react-router` 8.4.x, Tailwind 4.3.x, Express 5.3.x, Mongoose 9.11.x, `jose` 6.2.x | **W** qua [03] (EV-007, EV-011) |

---

## Phụ lục A. Thuật ngữ

| # | Thuật ngữ | Nghĩa trong hồ sơ này |
|---|---|---|
| 1 | SPA | ứng dụng một trang: trình duyệt tải một lần, React Router đổi màn hình không tải lại trang |
| 2 | CRUD | tạo, đọc, sửa, xóa (đề yêu cầu mỗi người có chức năng đủ thêm, sửa, xóa) |
| 3 | lát cắt dọc | một chức năng trọn vẹn từ giao diện qua API tới CSDL, trái với chia theo tầng |
| 4 | JWT | chuỗi `header.payload.signature` chứng nhận danh tính trong thời gian ngắn |
| 5 | refresh token | chuỗi ngẫu nhiên dài hạn dùng để đổi lấy access token mới; lưu băm ở máy chủ |
| 6 | RBAC | phân quyền theo vai: quyền gắn với vai (`citizen`, `officer`, `admin`) |
| 7 | CORS | cơ chế để trình duyệt cho phép trang ở nguồn này đọc phản hồi của API ở nguồn khác |
| 8 | preflight | yêu cầu `OPTIONS` trình duyệt gửi trước để hỏi máy chủ có cho phép yêu cầu thật không |
| 9 | idempotent | gọi nhiều lần cho cùng kết quả như gọi một lần (PUT, DELETE) |
| 10 | `populate` | Mongoose nạp tài liệu tham chiếu bằng một truy vấn thứ hai |
| 11 | aggregation | chuỗi phép biến đổi dữ liệu trong MongoDB (`$group`, `$facet`, `$dateTrunc`) |
| 12 | RTK Query | phần của Redux Toolkit lo gọi API, bộ nhớ đệm và vô hiệu hóa bộ nhớ đệm |
| 13 | cập nhật lạc quan | giao diện đổi ngay rồi mới gọi API, hoàn tác khi lỗi |
| 14 | khởi động lạnh | dịch vụ miễn phí đã ngủ phải khởi động lại nên yêu cầu đầu tiên chậm |

---

## Phụ lục B. Bản vá cần áp cho các tài liệu khác

Hồ sơ BTL **không** đổi kiến trúc City OS; các bản vá dưới đây chỉ ghi nhận sự có mặt của nó. Áp khi R-HUM duyệt tài liệu này.

| # | Tài liệu và mục | Bản vá | Lý do |
|---|---|---|---|
| 1 | [PLAN] §2.1 (AREA, vùng ghi) | thêm vùng `BTL`: `apps/btl-web/**`, `services/btl-api/**`, `infra/btl/**`, `compose.btl.yaml`, `docs/**` của hồ sơ BTL; chủ theo §11.6 | cho phép agent ghi đúng vùng, không đụng lõi City OS |
| 2 | [PLAN] §1.1 (bản đồ tài liệu) | thêm hàng DOC-21 `21_BTL_PROFILE.md` (Hồ sơ BTL) | khớp họ `DOC` 1…21 |
| 3 | [01] danh mục dịch vụ | ghi chú: `btl-api` và `btl-web` là sản phẩm **độc lập** ngoài danh mục `SVC-*`, không thuộc bản vẽ kiến trúc City OS | tránh nhầm với dịch vụ lõi |
| 4 | [03] §3, §4, §5, §6 | (a) §3: nhóm biến `BTL_*` và `VITE_BTL_API_URL` là **nhóm riêng** ngoài `HCOS_*`, định nghĩa ở [21 §9.2]; (b) §4: khi gộp, thêm `profiles: ["btl"]` cho `btl-mongo`, `btl-api`, `btl-web`, `btl-seed`, cổng 4200 và 3200 đã kiểm không trùng §4.5; (c) §5, §6: người dùng Mongo `btl` quyền `readWrite` trên CSDL `hcos_btl` | giữ bảng cổng, biến và tài khoản nhất quán |
| 5 | [AGENTS_RULES] §3 (vùng ghi) | thêm quy tắc "chủ lát cắt": mỗi thư mục lát cắt có một chủ; agent chỉ ghi trong lát cắt được giao; PR có "ghi chú vấn đáp" | khớp yêu cầu giải thích code của đề |
| 6 | [07] và [09] | ghi chú: nghiệm thu BTL nằm ở [21 §12] (mã `AC`, `BT`); các mã này **không** thuộc họ `REQ-*` hay `TST-*` | tránh trùng ID |
| 7 | [CODING_STANDARDS] | ngoại lệ có phạm vi cho `apps/btl-web` (Vite, không Next.js) và `services/btl-api` (Express, không NestJS); STD về Git, bí mật, nhật ký vẫn áp dụng | khớp §3.1 |
| 8 | [14] | ghi nhận B1–B11 thành ADR mới (đánh số tiếp theo sau ADR-052) và rủi ro BR1–BR15 vào sổ rủi ro khi viết tài liệu 14 | truy vết quyết định |
| 9 | [12] | thêm quy trình "nhóm người cùng AI" (WF theo lát cắt, tập vấn đáp, bài tập sửa trực tiếp) trong số WF-01…48 sẵn có | khớp §11 |
| 10 | [20] và [14] | không thay đổi; hồ sơ BTL không dùng gói ngành | – |

---

## Lịch sử thay đổi

| # | Phiên bản | Ngày | Thay đổi |
|---|---|---|---|
| 1 | 1.0.0 | 2026-11-18 | bản đầu: §0–§15, phụ lục A, B |
