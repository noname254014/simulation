# 03 — TECHNICAL SPECS · Hanoi City OS

## 0. Điều khiển tài liệu

| Trường | Giá trị |
|---|---|
| doc_id | DOC-03 |
| file | 03_TECHNICAL_SPECS.md |
| version | 1.0.0 |
| status | Draft-for-approval (người duyệt: R-HUM = Hiếu) |
| date | 2026-11-26 |
| depends_on | 01_SYSTEM_ARCHITECTURE (§4 triển khai, §6 kho dữ liệu, §7 bus, §8 API, §11 xuyên suốt, §12 giới hạn), 02_MATH_AND_PHYSICS (INV, tất định số học), PLAN (§2.1 AREA và vùng ghi, G0, P0-DEV, P1-*), AGENTS_RULES (RUL-01…64, §3.3, §8.1), CODING_STANDARDS (STD-01…99, §3.1, §12), 14_DECISIONS_AND_ASSUMPTIONS (ADR, ASM, EV) |
| contract_version | CV-1 |
| owner_role | R-ARCH (thiết kế), R-DEV (cấu hình triển khai và công cụ) |
| audience | mọi AI coding agent (nhất là R-BE, R-DEV, R-SIM, R-DATA), R-REV, C-VER, người bảo trì |
| reads_next | 07 … 19 |

**Cách đọc.** Từ khóa **PHẢI / KHÔNG ĐƯỢC / NÊN / CÓ THỂ** là quy phạm (MUST / MUST NOT / SHOULD / MAY). Nhãn kiểm chứng như ở [01]: **C** = đã tính lại bằng script, **W** = đã tra cứu online (kèm mã EV), **T** = kiến thức giáo trình chưa kiểm lại, **U** = chưa kiểm chứng (phải kiểm chứng trước khi dùng). Mọi giá trị số do tài liệu này **đặt ra** là điểm khởi đầu mang nhãn **U**, được chốt bằng đo ở task hoặc benchmark ghi cạnh nó; giá trị lấy nguyên văn từ [01], [PLAN], [AGENTS_RULES] hoặc [CODING_STANDARDS] là chính sách đã chốt ở đó và **không** được đổi ở đây. Tài liệu này là **nơi duy nhất** chốt số phiên bản gói và là chủ sở hữu của họ mã lỗi `E-*`; mọi tài liệu khác chỉ tham chiếu. Tài liệu **không** chứa mã triển khai (chỉ bảng, giả mã, cấu hình khai báo). Trích dẫn dạng `[01 §4.1]`, `[PLAN §2.1]`; `§k` không kèm số tài liệu là mục của chính tài liệu này.

### Sứ mệnh (nguyên văn yêu cầu)

> Cấu hình DB, Queue, Protocols

**Tài liệu này đáp ứng sứ mệnh bằng tám cam kết kiểm chứng được.**

| # | Cam kết | Cách kiểm |
|---|---|---|
| 1 | **Một bảng pin duy nhất** cho mọi phiên bản: nền tảng, dịch vụ dữ liệu, gói JavaScript và Python, công cụ; pin chính xác, có tệp khóa, có nhãn bằng chứng (§1) | `pin-check`; TST-DOC-04 |
| 2 | **Cấu hình cơ sở dữ liệu đủ để dựng từ trống**: MySQL (hai lược đồ, bảng, kiểu, khóa, chỉ mục, bộ ký tự, giao dịch, pool, migration — §5) và MongoDB (tập, `timeField`, `metaField`, validator, chỉ mục, mức ghi và đọc, nạp lô idempotent — §6) | TST-INT-02; TST-CON-06; BM-DB-01 |
| 3 | **Hàng đợi và bus xác định hoàn toàn**: Redis Streams (tên, trường, nhóm tiêu thụ, thử lại, DLQ, outbox, idempotency), Pub/Sub, cấu hình Redis (§7) | TST-INT-11; TST-CON-04; BM-BUS-01 |
| 4 | **Giao thức đóng**: HTTP công khai, HTTP nội bộ giữa service, WebSocket `hcos.v1`, OTLP — tiêu đề, mã trạng thái, khung, giới hạn (§7) | TST-CON-01…03; TST-SEC-03 |
| 5 | **Một danh mục mã lỗi `E-*` duy nhất**, mỗi mã có HTTP status, cờ thử lại được và mức log; mã không tái sử dụng (§9) | `id-lint`; TST-CON-01 |
| 6 | **Bảo mật ở mức tham số**: JWT và JWKS, cookie, CORS, CSRF, header bảo mật và CSP, Argon2id, giới hạn tốc độ, bí mật, cứng hóa container (§8) | TST-SEC-01…09 |
| 7 | **Mọi giới hạn, timeout, ngưỡng ngắt mạch và thời hạn lưu giữ đều có số và đơn vị**, gắn nhãn U cho tới khi đo (§9, §10) | TST-INT-11; TST-PERF-08 |
| 8 | **Dựng được từ kho trống**: bố cục repo, biến môi trường, Compose cho bốn môi trường đủ để `compose up` đưa mọi service lên *healthy* (G0) (§2, §3, §4) | TST-INT-10; `style-gate` (`infra-lint`) |

### 0.1 Bản đồ chương và ai trỏ tới

| § | Nội dung | Nơi trỏ tới đây |
|---|---|---|
| 1 | Pin phiên bản, tệp khóa, ứng viên công cụ | [01 §4.1]; [PLAN] P0-DEV-01; [CODING_STANDARDS §12.5] |
| 2 | Bố cục repo, tệp cấu hình công cụ | [PLAN §2.1]; [PLAN] P0-DEV-03; [CODING_STANDARDS §3.1, §12.0]; [AGENTS_RULES §3.3] |
| 3 | Cấu hình và biến môi trường | [01 §4.5]; STD-84 |
| 4 | Compose, mạng, volume, cứng hóa, ngân sách tài nguyên khởi điểm | [01 §4.3]; [PLAN] P1-DEV-01; STD-81…83 |
| 5 | MySQL | [01 §6.4]; [PLAN] P1-DB-*; STD-63…65 |
| 6 | MongoDB | [01 §6.4]; [PLAN] P1-DB-02; STD-66 |
| 7 | Redis, bus, outbox, giao thức | [01 §7, §8.3]; STD-65, STD-71, STD-72 |
| 8 | Bảo mật (tham số) | [01 §11.1]; [PLAN] P1-AUT-*, P1-SEC-* |
| 9 | Mã lỗi, giới hạn tốc độ, timeout, ngắt mạch | [01 §8.1, §12.5]; [PLAN §1.2]; STD-70, STD-78 |
| 10 | Lưu giữ, sao lưu, định dạng artifact và checkpoint | [01 §6.5, §12.3]; STD-67 |
| 11 | Cấu hình quan sát | [01 §11.4]; [13] |
| 12 | Chuỗi cung ứng và CI (cấu hình) | [CODING_STANDARDS §12.5, §12.7] |
| 13 | Quyết định phát sinh, điểm mở, phụ lục | [14] |

### 0.2 Tài liệu này chốt gì và không chốt gì

| Chốt ở đây | Không chốt ở đây (nơi chốt) |
|---|---|
| số phiên bản gói và image; tên tệp khóa | nguyên tắc pin (AP-14, STD-86) — đã chốt ở [01], [CODING_STANDARDS] |
| cây thư mục; tên tệp cấu hình công cụ | hình dạng khóa của từng tệp cấu hình công cụ — [CODING_STANDARDS §12] |
| kiểu cột, khóa, chỉ mục MySQL; kiểu tập, chỉ mục MongoDB | từng **trường** dữ liệu nghiệp vụ, đơn vị, độ tin cậy — [08] (DAT-*) |
| tên stream, định dạng bản ghi stream, nhóm tiêu thụ, outbox | **payload** từng sự kiện — [10] (EVT-*) |
| tham số JWT, cookie, CORS, CSP, Argon2id, giới hạn tốc độ | danh sách điều khoản ASVS và kiểm thử — [01 §11.1], [09] |
| danh mục mã `E-*` và ánh xạ HTTP | ý nghĩa nghiệp vụ của bất biến INV — [02 §13] |
| timeout, ngắt mạch, thời hạn lưu giữ khởi điểm | **tên** và công thức metric, cảnh báo, benchmark — [13] (MET, ALR, BM) |
| biến môi trường, hồ sơ Compose bốn môi trường | quyền của vai và đường dẫn đặc biệt — [AGENTS_RULES §3] |

---

## 1. Bảng pin phiên bản và công cụ

### 1.1 Quy tắc pin

| # | Quy tắc | Kiểm chứng |
|---|---|---|
| 1 | Cột **Pin** là **dòng đích**. Ở lần cài đầu agent chọn bản vá **mới nhất của dòng** đang có trên registry chính thức (kiểm tên và ngày phát hành, RUL-30), ghi **bản chính xác** vào khai báo và tệp khóa, và ghi kết quả lệnh `--version` thực tế vào [14] dưới dạng EV mới. Khai báo gói **không bao giờ** dùng `^`, `~`, `*`, khoảng phiên bản hay `latest` (STD-86). | `pin-check`; TST-DOC-04 |
| 2 | Cột **Đã thấy** là phiên bản agent kiểm chứng online ngày 2026-10-17 (EV): chỉ để chứng minh dòng đó **tồn tại** và đang được hỗ trợ; không phải lệnh phải cài đúng bản đó. | rà soát R-REV |
| 3 | Thẻ `latest` trên npm **không** đồng nghĩa bản ổn định: `prisma` có `latest` là 8.0.0-rc.23 và `typescript` có `latest` là 7.x không có API lập trình (EV-007, EV-008, EV-010). Cài luôn bằng phiên bản tường minh. | `pin-check` |
| 4 | Bản tiền phát hành (rc, beta, alpha) **cấm**; danh sách cho phép `allow_prerelease` của `pin-check` hiện **rỗng**. Ví dụ bị cấm: Sequelize 7 alpha, `@sequelize/core` alpha, Prisma 8 RC, Bootstrap 6 alpha. | `pin-check` |
| 5 | Image dùng cả thẻ **và** digest dạng `@sha256:…`; digest ghi ở P0-DEV-01 và chỉ đổi qua PR riêng. Thẻ trôi (`latest`, `lts`, `stable`) cấm. Tên phân phối Linux của image nền không hứa trong tài liệu này: chọn bản `slim` (glibc) của dòng Debian ổn định hiện hành, **không** dùng musl (Alpine) vì gói gốc native (Argon2, NumPy wheel) hỗ trợ glibc tốt hơn (**T**). | `pin-check`; `style-gate` (`infra-lint`) |
| 6 | Nâng bất kỳ pin nào là **PR riêng**, kèm kết quả `unit` và `integration`, cập nhật bảng này (RUL-12, RUL-18) và một EV mới; hàng nâng cấp được liệt kê ở §1.7. | rà soát R-REV |
| 7 | Một số phiên bản chưa có bằng chứng (nhãn **U**) **không được bịa**: agent để trống ô "Đã thấy", đo bằng lệnh thật ở task nêu trong cột Ghi chú, rồi ghi EV. | RUL-13; STOP-02 |

### 1.2 Nền tảng và dịch vụ dữ liệu

| # | Thành phần | Pin (dòng) | Đã thấy (nguồn) | Nhãn | Khóa và nơi đo | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | Node.js | `24.x` (LTS) | 24.22.0 (EV-001) | **W** dòng; bản vá **U** | `engines.node` mọi `package.json`; `.tool-versions`; image `node` thẻ+digest | 24 đã sang pha Maintenance từ 2026-10-20, EOL 2028-04-30; thỏa mọi mức tối thiểu đã biết: NestJS 12 (≥ 20.19 hoặc ≥ 22.12), Prisma 7 (≥ 20.19), React Router 8 (≥ 22.22.0) |
| 2 | npm | đi kèm Node 24.x | – | **U** | `engines.npm`; đo ở P0-DEV-01 | trình quản lý gói JavaScript **duy nhất** (npm workspaces); cấm trộn yarn hay pnpm |
| 3 | TypeScript | `6.0.3` (nhánh 6.0.x) | 6.0.3 là bản 6.x cuối (EV-007, EV-010) | **W** | devDependency gốc | công cụ (typescript-eslint, runner test, IDE) ở TS 6.0; kiểm kiểu TS 7 chỉ là job tùy chọn **không chặn** (gói và lệnh chốt ở P0-DEV-03, **U**) |
| 4 | Python | `3.14.x` | 3.14.8 (EV-005) | **W** dòng; bản vá **U** | `.python-version`; ràng buộc dòng 3.14 trong `pyproject.toml`; image `python` thẻ+digest | 3.14: sửa lỗi tới 2027-10-01, EOL 2030-10-31; **không** dùng 3.15 (ra 2026-10-09) ở MVP; hỗ trợ wheel 3.14 của thư viện số là **U** (ASM-14, P1-SIM-01) |
| 5 | uv | **U** | – | **U** | `.tool-versions`; đo ở P0-DEV-01 | trình quản lý Python **duy nhất**; `uv.lock` commit và cài ở chế độ khóa |
| 6 | Docker Engine | **U** | – | **U** | `docker --version` ghi EV ở P0-DEV-01 | chạy bằng user không-root của máy chủ khi khả thi (§4) |
| 7 | Docker Compose | **U** | – | **U** | `docker compose version` ghi EV ở P0-DEV-01 | dùng đặc tả Compose hiện hành; **không** khai khóa `version:` ở đầu tệp (**T**) |
| 8 | MySQL | `8.4.x` (LTS) | 8.4.11, 2026-06-30 (EV-002) | **W** | image `mysql` thẻ+digest | hỗ trợ tới 2029-04-30, EOL 2032-04-30; 9.7 LTS là ứng viên kiểm tương thích (P1-DB-03), **không** chặn nền |
| 9 | MongoDB | `8.0.x` | 8.0.34, 2026-10-13 (EV-003) | **W** | image `mongo` thẻ+digest | EOL 2029-10-31; 9.0 (2026-09-30) **không** là nền vì đổi cách lưu bucket time-series chưa kiểm |
| 10 | Redis | `8.10.x` | 8.10.2, 2026-09-17 (EV-004) | **W** phiên bản; giấy phép **U** (ASM-15) | image `redis` thẻ+digest | các dòng 8.4 đến 8.10 đều chưa EOL; lấy dòng mới nhất làm nền; nếu giấy phép chặn thì thử Valkey bằng bộ test bus (P0-ARC-02) |
| 11 | OpenTelemetry Collector | **U** | – | **U** | P1-OBS-01; profile `observability` | bản phân phối (core hay contrib) chốt ở P1-OBS-01 |
| 12 | Prometheus | **U** | – | **U** | P1-OBS-01; profile `observability` | |
| 13 | Grafana | **U** | – | **U** | P1-OBS-01; profile `observability` | |
| 14 | Công cụ sao lưu | MySQL client `8.4.x`; MongoDB Database Tools `100.x`; `redis-cli` và `redis-check-rdb` cùng dòng `8.10.x` với Redis; `zstd` `1.5.x` | – | **U** | `infra/backup/Dockerfile`; P9-DEV-01; profile `backup` | dùng chung cho service `backup` và job `restore` (§10.2.2); phiên bản chốt và ghi EV ở P9-DEV-01; VERIFY-BEFORE-USE |

### 1.3 Gói JavaScript và TypeScript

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
| 15 | `jose` | `6.2.x` | `services/svc-api` | 6.2.12 · **W** (EV-007) | JWT ES256, JWKS nội bộ (§8) |
| 16 | thư viện schema theo Standard Schema | **U** (ứng viên: `zod`, `valibot`) | mọi service Node | **U** (EV-009) | **một** thư viện cho cả kho; tiêu chí §1.5; chốt ở P1-ARC-02 |
| 17 | client Redis cho Node | **U** (`ioredis` hoặc `redis`) | `svc-api`, `svc-ingest` | **U** (ASM-25) | hỗ trợ XADD, XREADGROUP, XAUTOCLAIM, Pub/Sub, ACL, TLS; chốt bằng BM-BUS-01 ở P1-BUS-01 |
| 18 | thư viện Argon2id | **U** | `services/svc-api` | **U** (ASM-25) | tham số ở §8; chốt ở P1-AUT-01; tự cài mật mã **cấm** (RUL-32) |
| 19 | thư viện log Node | `pino` (cùng `nestjs-pino` cho NestJS) | `svc-api`, `svc-ingest`, hai app (chỉ phía máy chủ) | **U** | **một** thư viện log cho mọi service Node (STD-73); có redaction tích hợp; kiểm ở P1-OBS-01 |
| 20 | OpenTelemetry JS | **U** | service Node | **U** | P1-OBS-01 |
| 21 | runner test Node, công cụ E2E | **U** (Vitest theo dòng NestJS 12; Playwright) | mọi vùng | **U** | P0-DEV-04 |
| 22 | thư viện UUID v7 và ULID | **U** | `svc-api`, `svc-ingest` | **U** | chọn và kiểm thứ tự thời gian ở P1-ARC-02 |
| 23 | sinh client RTK Query từ OpenAPI; i18n | **U** | `packages/shared-types`, `apps/*` | **U** | P1-UI-01, P1-UI-02 |
| 24 | thư viện metric Prometheus cho Node | `prom-client` | `svc-api`, `svc-ingest`, hai app (chỉ phía máy chủ) | **U** | **một** thư viện metric cho mọi service Node (STD-76); tên gói kiểm tồn tại trên registry trước khi thêm (RUL-30); phục vụ `/metrics` ở cổng quản trị (§11.5.3); chốt ở P1-OBS-01 |

### 1.4 Gói Python

Mọi hàng là **ứng viên** (nhãn **U**): phiên bản chỉ được ghi sau khi `uv lock` và bộ test chạy xanh trên Python 3.14 (ASM-14), ghi EV ở task nêu.

| # | Nhóm | Ứng viên | Nơi dùng | Chốt ở | Ràng buộc |
|---|---|---|---|---|---|
| 1 | khung HTTP điều khiển | FastAPI, uvicorn | `svc-sim/controller`, `svc-cortex` | P1-SIM-01 | một tiến trình, bất đồng bộ; API-SIM-*, API-CRT-* |
| 2 | kiểm tra dữ liệu và cấu hình | pydantic v2, pydantic-settings | mọi service Python | P1-SIM-01 | mô hình sinh từ hợp đồng (STD-14) |
| 3 | số học | numpy, scipy | `svc-sim`, `svc-cortex` | P1-SIM-01 | `Generator` theo `SeedSequence.spawn` (STD-25); luồng BLAS bằng 1 (§4) |
| 4 | Parquet và Arrow | pyarrow | `svc-sim` | P1-SIM-01 | định dạng artifact ở §10 |
| 5 | MongoDB | pymongo | `svc-sim`, `svc-cortex` | P1-DB-02 | tương thích MongoDB 8.0 |
| 6 | Redis | redis-py | `svc-sim`, `svc-cortex` | P1-BUS-01 | XREADGROUP, XAUTOCLAIM, Pub/Sub, ACL |
| 7 | log | structlog | mọi service Python | P1-OBS-01 | **một** thư viện log cho Python (STD-73); trường tối thiểu ở §11 |
| 8 | telemetry | opentelemetry-api, -sdk, exporter OTLP | mọi service Python | P1-OBS-01 | OTLP tới `otel-collector` |
| 9 | địa không gian | shapely, pyproj | `sim/geo` | P2-SIM-01 | chuyển EPSG:4326 ⇄ EPSG:32648 chỉ qua `sim/geo` (STD-20) |
| 10 | đường đi ngắn biên dịch | thư viện C hoặc Rust, hoặc Numba, hoặc Cython | `sim/asg` | P2-SIM-02 | theo BM-SIM-04 ([01 §12.2]) |
| 11 | test | pytest, hypothesis | `**/tests/**` | P0-DEV-04 | |
| 12 | sinh mô hình từ hợp đồng | công cụ sinh pydantic từ JSON Schema và OpenAPI | `packages/contracts-py` | P1-ARC-02 | đầu ra ở `generated/` (§2.3) |
| 13 | formatter, linter, kiểm kiểu | chọn ở P0-DEV-03 | toàn kho | P0-DEV-03 | [CODING_STANDARDS §12.4] |
| 14 | metric Prometheus | `prometheus-client` (gói PyPI; mô-đun nhập `prometheus_client`) | `svc-sim`, `svc-cortex` | P1-OBS-01 | **một** thư viện metric cho Python (STD-76); kiểm tên gói trên registry (RUL-30); `svc-sim`: số liệu của worker con gom về controller qua IPC có chặn, không dùng thư mục đa tiến trình dùng chung (§11.5.3) |

### 1.5 Tiêu chí chọn gói chưa pin

Áp cho mọi hàng nhãn **U** ở §1.2 đến §1.4 và mọi phụ thuộc mới (STD-87). Hàng chỉ được pin khi đạt đủ tám tiêu chí; kết quả ghi trong PR và trong EV.

| # | Tiêu chí | Cách kiểm |
|---|---|---|
| 1 | tên **chính xác** tồn tại trên registry chính thức (chống gói do AI bịa, RUL-30) | tra registry; lưu địa chỉ và mã toàn vẹn trong lockfile |
| 2 | có bản phát hành trong ≤ 12 tháng và còn người duy trì (**U**) | ngày phát hành, số người duy trì |
| 3 | giấy phép thuộc danh sách cho phép ở [14] | `dep-scan` |
| 4 | tương thích dòng runtime nền (Node 24, Python 3.14, wheel manylinux) | cài và chạy test hợp đồng nhỏ |
| 5 | không cần script `preinstall` hay `postinstall`, hoặc có trong `allow_scripts` kèm lý do | `pin-check` |
| 6 | không bật telemetry mặc định hoặc tắt được bằng cấu hình | đọc tài liệu; ghi vào EV |
| 7 | không có lỗ hổng cao hoặc nghiêm trọng chưa vá | `dep-scan` |
| 8 | phía trình duyệt: kích thước bundle trong ngân sách của [13] | đo ở P1-UI-01 |

### 1.6 Công cụ chuỗi cung ứng (ứng viên, chọn ở P0-DEV-04)

| # | Vai trò | Ứng viên | Nhãn | Hợp đồng đầu ra |
|---|---|---|---|---|
| 1 | cơ sở dữ liệu lỗ hổng | OSV; `npm audit`; `pip-audit` | **T** (tồn tại); phiên bản **U** | `dep-scan`: cao và nghiêm trọng ⇒ đỏ ([CODING_STANDARDS §12.5]) |
| 2 | quét image | một trong Trivy hoặc Grype | **T**; chọn **U** | cùng định dạng kết quả của `dep-scan` |
| 3 | quét bí mật | một trong gitleaks hoặc trufflehog | **T**; chọn **U** | `secret-scan`: chế độ `diff` và `history` |
| 4 | SBOM | **CycloneDX** định dạng JSON, phiên bản đặc tả mới nhất ổn định lúc chốt (1.6 ra tháng 4 năm 2024, **T**; 1.7 phát hành 2025-10-21, **W**, `https://cyclonedx.org/news/cyclonedx-v1.7-released/`, đọc 2026-11-24) | **T**; chốt **U** | một SBOM mỗi image phát hành, lưu cạnh image (§12); trường `sbom.format` của `dep-scan` = `cyclonedx-json` |
| 5 | bộ sinh SBOM | bộ sinh CycloneDX cho npm, cho Python và cho image (Syft) | **T**; chọn **U** | quét trên **image phát hành**, không trên mã nguồn |

### 1.7 Ứng viên nâng cấp và điều kiện (không nâng nếu chưa đủ điều kiện)

| # | Hạng mục | Hiện tại | Ứng viên | Điều kiện nâng |
|---|---|---|---|---|
| 1 | Node.js | 24.x | 26.x (LTS từ 2026-10-28, EOL 2029-04-30; EV-001) | toàn bộ gói đã pin chạy xanh `integration` trên 26 ít nhất một chu kỳ phát hành; ADR mới; **trước** 2028-04-30 |
| 2 | MySQL | 8.4 | 9.7 LTS (EV-002) | kiểm tương thích Prisma 7.10 xanh (P1-DB-03); migration up và down xanh |
| 3 | MongoDB | 8.0 | 9.0 | BM-DB-01 đạt trên 9.0 **và** đã đọc thay đổi bucket time-series |
| 4 | Python | 3.14 | 3.15 | wheel cho mọi thư viện số; chạy lại golden với `ε_det` ([01 §11.7]) |
| 5 | TypeScript | 6.0.3 | 7.x | API lập trình có mặt **và** typescript-eslint hỗ trợ (EV-010) |
| 6 | Prisma | 7.10 | 8.x | chỉ khi 8.0 ổn định (không RC) và vẫn hỗ trợ MySQL qua adapter |
| 7 | Redis | 8.10 | Valkey | chỉ khi giấy phép Redis chặn (ASM-15); toàn bộ test bus xanh |
| 8 | Next.js | 16.4.x | bản vá mới nhất của dòng | mỗi release có `npm audit` sạch (EV-012) |
| 9 | npm (đi kèm Node đã pin) | bản đi kèm Node 24.x | 12.x (12.0.0 phát hành 2026-07-08, chặn script cài đặt của phụ thuộc mặc định; cần Node từ 24.15.0 trở lên của dòng 24; **W**, đọc 2026-11-24 ở §12.1.2) | ADR mới (§13.6); Node đã pin từ 24.15.0; `unit` và `integration` xanh một chu kỳ; `allowScripts` ở `package.json` gốc khớp `allow_scripts` của `pin-check` (§12.3.4); `.npmrc` cập nhật theo §12.3.3 |

### 1.8 Tệp khóa và tệp phiên bản

| # | Tệp | Nội dung | Quy tắc |
|---|---|---|---|
| 1 | `package.json` (gốc) | `private`, `workspaces` (`apps/*`, `services/svc-api`, `services/svc-ingest`, `packages/contracts`, `packages/shared-types`), `engines` | phụ thuộc **chính xác**; không công bố lên registry nào |
| 2 | `package-lock.json` | khóa cây phụ thuộc JavaScript | commit; cài bằng chế độ khóa (`npm ci`); cấm cập nhật ngầm |
| 3 | `.npmrc` | `save-exact`, `engine-strict`, `ignore-scripts` bật; registry cố định; giá trị đầy đủ ở §12.3.3 | script cài đặt của gói chỉ chạy qua bước **rebuild có chọn lọc** cho gói trong `allow_scripts` (§12.3.4) |
| 4 | `.python-version` | bản Python chính xác | khớp image `python` |
| 5 | `pyproject.toml` (gốc) | uv workspace: `services/svc-sim`, `services/svc-cortex`, `packages/contracts-py` | phụ thuộc chính xác; ràng buộc dòng 3.14 |
| 6 | `uv.lock` | khóa Python | commit; cài ở chế độ khóa không đổi lockfile |
| 7 | `.tool-versions` | `nodejs`, `python`, `uv` (mỗi dòng một công cụ và một phiên bản; định dạng của asdf và mise, **T**) | khớp `engines`, `.python-version` |
| 8 | `**/Dockerfile*` và `infra/compose/*.yaml` | image thẻ + digest | `pin-check` |

---

## 2. Bố cục kho mã (monorepo)

### 2.1 Cây thư mục đích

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

### 2.2 Chú giải thư mục

| # | Đường dẫn | Nội dung | AREA | Ghi chú |
|---|---|---|---|---|
| 1 | `apps/web/`, `apps/ops-console/` | giao diện; cấu trúc bên trong `src/` theo [01 §9] | UI | chỉ dùng kiểu và client sinh từ hợp đồng; cấu hình Next.js theo §8 |
| 2 | `services/svc-api/src/` | mã API; mỗi thư mục con khớp một nhóm API của [01 §8.2]; `rt/` là WebSocket; `db/` chứa repository (STD-41) | API; `auth/` thuộc AUT; `scenarios/` thuộc SCN | `auth/` rà soát bắt buộc R-REV (RUL-32) |
| 3 | `services/*/bus/` | adapter Redis của service (Streams, Pub/Sub, outbox relay, consumer) | BUS | tên thư mục là `bus/` ở **gốc service**, khớp vùng ghi `services/*/bus/**` của [PLAN §2.1] |
| 4 | `services/svc-api/prisma/` | `schema.prisma` và `migrations/` của `hcos_core` | DB | mã Prisma sinh ra đặt ở `src/db/generated/` (không vào Git, §2.3) |
| 5 | `services/svc-ingest/migrations/` | migration Sequelize của `hcos_ingest` | DB | |
| 6 | `services/svc-sim/controller/` | bộ điều khiển (API-SIM-*, tiêu thụ bus, spawn worker, heartbeat) | SIM (khung P1-SIM-01) | tên gói Python `controller`; tên `sim` và `controller` là **tên nhập khẩu dành riêng** |
| 7 | `services/svc-sim/sim/<m>/` | module mô phỏng; bố cục bên trong do [10] và P2-SIM-01 chốt | theo [PLAN §2.1] | ranh giới nhập khẩu ở [CODING_STANDARDS §3.3] |
| 8 | `services/svc-sim/tests/` | test theo module (`tests/<m>/`), `golden/`, `integration/` | QA | module chủ **thêm** test mới qua ngoại lệ trong thẻ task (RUL-23) |
| 9 | `services/svc-cortex/cortex/` | `model/` (đồ thị thần kinh), `policy/` (cổng và lá chắn), `decision_log/`, `llm/` (adapter), `api/` | AI | không nhập từ `svc-sim` |
| 10 | `packages/contracts/` | OpenAPI, JSON Schema, `ownership.json`, `CHANGELOG.md` | ARC | chỉ qua CR (RUL-22) |
| 11 | `packages/shared-types/generated/`, `packages/contracts-py/hcos_contracts/generated/` | mã sinh từ hợp đồng | ARC (lệnh sinh của CI) | **commit** vào Git (để job `contracts` so sánh); không sửa tay (STD-14) |
| 12 | `infra/compose/envs/` | một tệp ghi đè Compose cho mỗi môi trường: `dev.yaml`, `test.yaml`, `ci.yaml`, `prod-like.yaml` (§4) | DEV | **thêm** vào ba tệp ở STD-83, không thay thế |
| 13 | `infra/db/` | cấu hình MySQL, khai báo tập MongoDB (JSON), cấu hình Redis, ACL Redis | DB | chỉ mục MongoDB khai ở đây (STD-66) |
| 14 | `infra/observability/` | cấu hình otel, quy tắc cảnh báo Prometheus, dashboard Grafana | OBS | |
| 15 | `tools/ci/<công cụ>/` | mã của từng công cụ kiểm (`owner-check`, `import-graph`, `no-wallclock`, `style-gate`, `pin-check`, `dep-scan`, `secret-scan`, `id-lint`, `plan-lint`) | DEV; `id-lint` và `plan-lint` do R-ARCH ghi qua ngoại lệ ở P1-DOC-01 | đường dẫn `tools/id-lint` nhắc ở [PLAN §1.2] được hiểu là `tools/ci/id-lint/` |
| 16 | `tools/agent/` | công cụ bộ nhớ và đồ thị mã cho agent (MEM-01, GRAPH-01, CTX-01) | AI | chạy cục bộ, telemetry tắt ([01 §11.1]) |
| 17 | `data/manifests/` | manifest tập dữ liệu, tham số, mô hình | DAT | **thay** đường dẫn `manifests/…` ở [01 §6.5] (vùng ghi DAT là `data/**`); thêm phiên bản mới, không sửa tại chỗ (RUL-28) |
| 18 | `data/raw`, `data/interim`, `data/processed` | dữ liệu lớn | DAT | ở `.gitignore`; bản thật ở `vol_ds` (§10); dữ liệu lớn không vào lịch sử Git (STD-97) |
| 19 | `infra/backup/` | `Dockerfile` (image dùng chung cho `backup` và `restore`), `backup.yaml` (lịch, phạm vi, ngân sách RTO, tài khoản; §10.2.2), tập lệnh sao lưu và khôi phục | DEV | image dựng từ đây; không chứa bí mật; vùng ghi nằm trong `infra/**` của DEV, không cần bản vá ở [PLAN] hay [AGENTS_RULES] (§13.4.2 hàng 7) |

### 2.3 Mã sinh và mã không vào Git

| # | Loại | Vị trí | Vào Git? | Sinh bởi | Tiêu đề bắt buộc |
|---|---|---|---|---|---|
| 1 | kiểu, schema, client TypeScript từ hợp đồng | `packages/shared-types/generated/**` | có | job `contracts` | "không sửa tay" + băm nguồn hợp đồng |
| 2 | mô hình Python từ hợp đồng | `packages/contracts-py/hcos_contracts/generated/**` | có | job `contracts` | như trên |
| 3 | client Prisma | `services/svc-api/src/db/generated/**` | **không** | bước build | – (ở `.gitignore`) |
| 4 | đầu ra build (JavaScript, `.next/`, bánh xe Python) | `dist/`, `.next/`, `build/` | **không** | bước build | – |
| 5 | `CODEOWNERS`, `owner-check.yaml`, `id-families.yaml` | `.github/`, `tools/ci/config/` | có | lệnh sinh từ bảng nguồn ([CODING_STANDARDS §12.0]) | "không sửa tay" + băm nguồn |
| 6 | `.env.example` | gốc | có | lệnh sinh từ §3 | "sinh từ [03 §3]" |

### 2.4 Tệp cấu hình công cụ kiểm

Tất cả ở `tools/ci/config/`; mỗi công cụ **một** tệp (đường dẫn chốt tại đây, [CODING_STANDARDS §12.0]). Hình dạng khóa của từng tệp ở [CODING_STANDARDS §12.1 đến §12.6].

| # | Tệp | Công cụ | Nguồn sinh |
|---|---|---|---|
| 1 | `owner-check.yaml` | `owner-check` | [PLAN §2.1]; [AGENTS_RULES §3.2, §3.3] |
| 2 | `branch-protection.yaml` | kiểm nhánh bảo vệ | [CODING_STANDARDS §12.1]; áp lên máy chủ Git bởi R-HUM |
| 3 | `import-graph.yaml` | `import-graph` | [CODING_STANDARDS §3.2, §3.3] |
| 4 | `no-wallclock.yaml` | `no-wallclock` | [CODING_STANDARDS §12.3] |
| 5 | `style-gate.yaml` | `style-gate` (16 nhóm kiểm) | [CODING_STANDARDS §12.4] |
| 6 | `pin-check.yaml` | `pin-check` | §1 của tài liệu này |
| 7 | `dep-scan.yaml` | `dep-scan` (gồm SBOM) | §1.6 và §12 |
| 8 | `secret-scan.yaml` | `secret-scan` | §8 và §12 |
| 9 | `id-families.yaml` | `id-lint` | [14] (họ ID và dải) |
| 10 | `plan-lint.yaml` | `plan-lint` | [PLAN §2] |

### 2.5 Tên workspace, gói và lệnh chuẩn

| # | Đối tượng | Quy ước |
|---|---|---|
| 1 | gói npm | phạm vi `@hcos/`: `@hcos/web`, `@hcos/ops-console`, `@hcos/svc-api`, `@hcos/svc-ingest`, `@hcos/contracts`, `@hcos/shared-types`; mọi gói `private`; **không** công bố (chống nhầm lẫn phụ thuộc) |
| 2 | phân phối Python | `hcos-svc-sim`, `hcos-svc-cortex`, `hcos-contracts`; tên nhập khẩu: `sim`, `controller`, `cortex`, `hcos_contracts` |
| 3 | hợp đồng lệnh | Mỗi workspace JavaScript khai các script **cùng tên**: `lint`, `typecheck`, `test`, `build`; gốc khai thêm `gen:contracts` (sinh lại mã), `gen:check` (sinh rồi so, đỏ nếu lệch), `env:example` (sinh `.env.example`), `compose:up`, `compose:down`. Python: mỗi service có nhóm tác vụ cùng tên tương đương qua `uv run`. Job CI chỉ gọi các tên này, không gọi lệnh công cụ trần (STD-89). Tên chính xác là **U** cho tới P0-DEV-03. |

---
## 3. Cấu hình và biến môi trường

### 3.1 Nguyên tắc cấu hình

| # | Nguyên tắc | Kiểm chứng |
|---|---|---|
| 1 | Thứ tự ưu tiên từ cao xuống thấp: biến môi trường của tiến trình; tệp `.env` (chỉ `dev`, không commit); mặc định trong mã. Mặc định trong mã **chỉ** cho giá trị không nhạy cảm (cột `dev` của các bảng dưới); bí mật **không** có mặc định (STD-84, STD-85). | `style-gate` (`infra-lint`, `banned-apis`) |
| 2 | Mỗi service có đúng **một** mô-đun cấu hình: đọc biến, kiểm bằng lược đồ (Standard Schema ở Node; pydantic-settings ở Python), trả về đối tượng cấu hình **bất biến**. Mã khác **không** đọc biến môi trường. Ngoại lệ có tên: `prisma.config.ts` và các tập lệnh migration (§5). | `style-gate` (`banned-apis`) |
| 3 | Thiếu biến bắt buộc, sai kiểu, ngoài miền, hoặc hai nguồn mâu thuẫn ⇒ **không khởi động** (thoát mã khác 0), in **tên** biến sai kèm lý do và **không bao giờ** in giá trị (STD-73). | TST-SEC-06 |
| 4 | Bí mật chỉ vào tiến trình dưới dạng **đường dẫn tệp** (biến có hậu tố `_FILE`); ở `prod-like` tệp nằm dưới `/run/secrets/` (Docker secrets). Nếu cả `X` và `X_FILE` cùng được đặt ⇒ lỗi cấu hình (mơ hồ). Nội dung tệp bị cắt ký tự xuống dòng ở cuối, rỗng thì bị từ chối, và không bao giờ ghi log. | TST-SEC-06 |
| 5 | Biến mới phải là **hàng** của bảng ở §3 này trước khi mã dùng (RUL-12, STD-84); `.env.example` được **sinh** từ các bảng này (§3.13). | `style-gate` (`infra-lint`) |
| 6 | Khác biệt giữa môi trường đi qua **giá trị cấu hình hoặc cờ tính năng** (STD-79), không qua nhánh "nếu là prod". `HCOS_ENV` chỉ dùng để gắn nhãn (trường log `env`, thuộc tính tài nguyên `deployment.environment`) và để chọn bộ giá trị mặc định trong mô-đun cấu hình. | rà soát R-REV; `style-gate` |
| 7 | Lược đồ cấu hình chứa **luật chéo an toàn**: `HCOS_API_COOKIE_SECURE=false` bị từ chối khi `HCOS_ENV` là `ci` hoặc `prod-like`; `HCOS_ING_ALLOW_PRIVATE_IP=true` chỉ hợp lệ khi `HCOS_ENV=test`; `HCOS_API_PUBLIC_ORIGINS` chứa `*` bị từ chối ở mọi môi trường; `HCOS_CODE_SHA=unknown` bị từ chối ở `prod-like`. Luật thứ tự (mọi môi trường): `HCOS_RETENTION_DISK_WARN_RATIO` < `HCOS_RETENTION_DISK_STOP_RATIO` < `HCOS_RETENTION_DISK_HARD_RATIO` ≤ 1; `HCOS_API_UPSTREAM_BACKOFF_BASE_MS` ≤ `HCOS_API_UPSTREAM_BACKOFF_CAP_MS`; `HCOS_AUTH_PASSWORD_MIN_LENGTH_COUNT` ≤ `HCOS_AUTH_PASSWORD_MAX_LENGTH_COUNT`; `HCOS_API_CORTEX_ROUTE_DEADLINE_MS` > `HCOS_API_CORTEX_TIMEOUT_MS`. | TST-SEC-02 (mở rộng); TST-SEC-07 |
| 8 | Cấu hình **công khai** cho trình duyệt là tập con riêng (§3.9), không chứa bí mật, cấp **lúc chạy** chứ không nhúng lúc build (cùng một image chạy được ở mọi môi trường). | TST-SEC-05 |

### 3.2 Quy ước tên, kiểu và đơn vị

| Hạng mục | Quy ước |
|---|---|
| Tiền tố | `HCOS_` cho biến của dự án; ngoại lệ có tên ở §3.10 (chuẩn OpenTelemetry và biến bắt buộc của bên thứ ba) |
| Cấu trúc | `HCOS_<NHÓM>_<TÊN>`; `<NHÓM>` thuộc tập đóng `API`, `ING`, `SIM`, `CRT`, `BUS`, `REDIS`, `MYSQL`, `MONGO`, `USER_JWT`, `SVC_JWT`, `ARGON2`, `AUTH`, `RL`, `RETENTION`, `OTEL`, `PUBLIC`, `WEB`, `OPS`; năm biến chung không nhóm: `HCOS_ENV`, `HCOS_LOG_LEVEL`, `HCOS_CODE_SHA`, `HCOS_IMAGE_DIGEST`, `HCOS_SHUTDOWN_GRACE_S` |
| Kiểu | `bool` chỉ `true` hoặc `false` (chữ thường); `int` thập phân, không dấu phân cách, không âm trừ khi ghi khác; `float` dùng dấu chấm; `enum` giá trị viết thường như `prod-like`; `list` các phần tử cách nhau bằng dấu phẩy, không khoảng trắng, không phần tử rỗng; `url` tuyệt đối có lược đồ; `path` tuyệt đối trong container; `secret_path` là `path` tới tệp bí mật |
| Hậu tố đơn vị | danh sách **đóng**, đặt **cuối** tên: `_S` giây · `_MS` mili-giây · `_SIM_S` giây **mô phỏng** · `_BYTES` byte · `_KIB` kibibyte (chỉ Argon2) · `_MIB` mebibyte · `_DAYS` ngày · `_H` giờ · `_HZ` hertz · `_COUNT` số đếm · `_PER_MIN` mỗi phút · `_PER_H` mỗi giờ · `_RATIO` tỉ lệ trong [0, 1]. Giá trị là **số trần**, không kèm chữ đơn vị. Biến không có hậu tố thì không mang đơn vị. Phạm vi đặt **trước** hậu tố (ví dụ `HCOS_RL_USER_PER_MIN`) |
| Bí mật | hậu tố `_FILE` (một tệp) hoặc `_FILES` (danh sách tệp); không biến nào chứa giá trị bí mật trực tiếp |
| Ánh xạ | không dùng JSON trong biến; chỉ một biến dùng cặp `khóa=giá_trị` phân tách bằng dấu phẩy: `HCOS_SVC_JWT_TRUSTED_KEY_FILES` |
| Giá trị cho `test` và `ci` | bằng cột `dev` trừ các khác biệt ở §3.11 |

### 3.3 Nhóm chung (mọi service)

| Biến | Kiểu | `dev` | `prod-like` | Bí mật | Ý nghĩa và ràng buộc |
|---|---|---|---|---|---|
| `HCOS_ENV` | enum `dev`, `test`, `ci`, `prod-like` | `dev` | `prod-like` | không | nhãn môi trường (STD-84); **bắt buộc**, Compose bơm vào |
| `HCOS_LOG_LEVEL` | enum `error`, `warn`, `info`, `debug` | `debug` | `info` | không | mức log tối thiểu (§11) |
| `HCOS_CODE_SHA` | chuỗi hex 40 ký tự | gán lúc build | gán lúc build | không | băm commit; ghi vào manifest run, nhãn OCI và log khởi động (STD-81, STD-90) |
| `HCOS_IMAGE_DIGEST` | chuỗi `sha256:…` | trống | do công cụ phát hành bơm | không | digest của chính image; trống ⇒ manifest run ghi `null` kèm cờ `unpinned_image` |
| `HCOS_SHUTDOWN_GRACE_S` | int | 30 | 30 | không | thời hạn đóng êm (STD-45); `svc-sim` dùng 60; Compose đặt `stop_grace_period` = giá trị này + 10 s (§4) |
| `HCOS_OTEL_ENABLED` | bool | `false` | `true` | không | `false` khi profile `observability` tắt: bộ xuất bị vô hiệu, **không** lỗi |
| `HCOS_OTEL_TRACE_SAMPLE_RATIO` | float [0, 1] | 1.0 | 1.0 (**U**) | không | tỉ lệ lấy mẫu theo gốc (parent-based) **ở SDK**; đặt 1.0 để collector thấy mọi vết rồi mới giữ vết lỗi, vết chậm và một phần ngẫu nhiên của phần còn lại (lấy mẫu đuôi, §11.4.3); chỉ hạ xuống dưới 1.0 khi đo được chi phí SDK đáng kể (§11.7) |

### 3.4 Kết nối dữ liệu: Redis, MySQL, MongoDB

Các biến cùng tên ở nhiều service; giá trị riêng của từng service nằm ở bảng "Theo service" ngay sau mỗi nhóm. Chuỗi kết nối **không bao giờ** chứa mật khẩu: mô-đun cấu hình ghép từ các thành phần.

**Redis** (mọi service trừ `web`, `ops-console`):

| Biến | Kiểu | `dev` | `prod-like` | Bí mật | Ý nghĩa và ràng buộc |
|---|---|---|---|---|---|
| `HCOS_REDIS_URL` | url | `redis://redis:6379` | `redis://redis:6379` | không | địa chỉ **không** chứa thông tin đăng nhập |
| `HCOS_REDIS_USERNAME` | chuỗi | theo service | theo service | không | tài khoản ACL (§7, §8) |
| `HCOS_REDIS_PASSWORD_FILE` | secret_path | `/run/secrets/redis_<svc>_password` | cùng | **có** | `<svc>` ∈ `api`, `sim`, `ingest`, `cortex` |
| `HCOS_REDIS_TLS_MODE` | enum `off`, `required` | `off` | `off` (**U**) | không | mạng `net_back` và `net_data` là `internal`; bật `required` là hạng mục cứng hóa (§8) |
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
| `HCOS_MYSQL_QUERY_TIMEOUT_MS` | int | 10000 | 10000 | không | **U**; quá hạn ⇒ E-API-008 (§9) |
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
| `HCOS_MONGO_AUTH_SOURCE` | chuỗi | `admin` | `admin` | không | tài khoản tạo ở cơ sở `admin`, quyền giới hạn ở `hcos_ts` (§6) |
| `HCOS_MONGO_USER` | chuỗi | theo service | theo service | không | `api`, `sim`, `ingest`, `cortex` |
| `HCOS_MONGO_PASSWORD_FILE` | secret_path | `/run/secrets/mongo_<svc>_password` | cùng | **có** | |
| `HCOS_MONGO_SERVER_SELECTION_TIMEOUT_MS` | int | 5000 | 5000 | không | **U** |
| `HCOS_MONGO_SOCKET_TIMEOUT_MS` | int | 30000 | 30000 | không | **U** |
| `HCOS_MONGO_QUERY_MAX_TIME_MS` | int | 10000 | 10000 | không | **U**; `maxTimeMS` gửi kèm truy vấn đọc của `svc-api` để máy chủ tự hủy truy vấn trước khi socket hết hạn ⇒ E-API-008 (§9.3.1) |
| `HCOS_MONGO_POOL_MAX_COUNT` | int | 20 | 50 | không | **U**; đo ở BM-DB-01 |
| `HCOS_MONGO_WRITE_CONCERN` | enum `majority`, `1` | `majority` | `majority` | không | nhật ký kiểm toán và nạp kết quả dùng `majority` (§6) |
| `HCOS_MONGO_READ_CONCERN` | enum `majority`, `local` | `majority` | `majority` | không | |
| `HCOS_MONGO_BULK_BATCH_COUNT` | int | 5000 | 5000 | không | **U**; cỡ lô khi nạp chuỗi thời gian (§6) |

### 3.5 `svc-api`

**HTTP, giới hạn, hạ nguồn:**

| Biến | Kiểu | `dev` | `prod-like` | Bí mật | Ý nghĩa và ràng buộc |
|---|---|---|---|---|---|
| `HCOS_API_PORT` | int | 4000 | 4000 | không | cổng theo [01 §4.1] |
| `HCOS_API_MGMT_PORT` | int | 4010 | 4010 | không | cổng quản trị của `svc-api` (main 4000+10); chỉ phục vụ `/readyz` và `/metrics`; không bao giờ công bố ra máy chủ ở `test`, `ci`, `prod-like` (§4.3 ghi chú a) |
| `HCOS_API_PUBLIC_ORIGINS` | list url | `http://localhost:3000,http://localhost:3001` | **bắt buộc**, `https://…` | không | allowlist CORS khớp **chính xác** từng origin (§8) |
| `HCOS_API_TRUST_PROXY_COUNT` | int | 0 | 1 nếu hồ sơ `edge` bật, ngược lại 0 (**U**) | không | số tầng reverse proxy tin cậy khi đọc `X-Forwarded-For` cho giới hạn theo IP (khớp §4.11 mục 5); đặt sai ⇒ giả mạo IP |
| `HCOS_API_COOKIE_SECURE` | bool | `false` | `true` | không | thuộc tính `Secure` của cookie; luật chéo ở §3.1 mục 7 |
| `HCOS_API_COOKIE_DOMAIN` | chuỗi | trống | trống hoặc miền chung | không | trống ⇒ cookie chỉ gắn host; `web`, `ops-console` và API **phải cùng site** để `SameSite=Strict` hoạt động |
| `HCOS_API_BODY_LIMIT_BYTES` | int | 2097152 | 2097152 | không | 2 MiB; vượt ⇒ E-API-005 ([01 §12.5]) |
| `HCOS_API_SCENARIO_MAX_BYTES` | int | 1048576 | 1048576 | không | JSON kịch bản ≤ 1 MiB; vượt ⇒ E-API-005 |
| `HCOS_API_REQUEST_TIMEOUT_MS` | int | 30000 | 30000 | không | **U**; tổng thời gian một request |
| `HCOS_API_IDEMPOTENCY_TTL_S` | int | 86400 | 86400 | không | 24 giờ ([01 §8.1]) |
| `HCOS_API_PAGE_SIZE_DEFAULT_COUNT` | int | 50 | 50 | không | phân trang theo cursor ([01 §8.1]) |
| `HCOS_API_PAGE_SIZE_MAX_COUNT` | int | 200 | 200 | không | vượt ⇒ E-API-001 |
| `HCOS_API_RUN_MAX_CONCURRENT_COUNT` | int | 2 | 2 | không | số run chạy đồng thời tối đa mỗi người dùng; vượt ⇒ E-API-006 |
| `HCOS_API_RUN_QUEUE_MAX_COUNT` | int | 100 | 100 | không | hàng đợi run **toàn hệ thống**; đầy ⇒ E-API-006 |
| `HCOS_API_ENSEMBLE_MAX_COUNT` | int | 64 | 64 | không | số thành viên ensemble tối đa; vượt ⇒ E-API-001 |
| `HCOS_API_FLAGS_CACHE_TTL_S` | int | 30 | 30 | không | bộ nhớ đệm cờ tính năng ≤ 30 s ([01 §11.5]) |
| `HCOS_API_SIM_URL` | url | `http://svc-sim:5000` | cùng | không | gốc URL, không đường dẫn cuối |
| `HCOS_API_INGEST_URL` | url | `http://svc-ingest:4100` | cùng | không | |
| `HCOS_API_CORTEX_URL` | url | trống tới V0.8 | `http://svc-cortex:5100` | không | trống ⇒ cờ `llm.parse.enabled` coi như tắt ⇒ E-API-010 |
| `HCOS_API_BACKUP_STATUS_URL` | url | trống | `http://backup:6010` (**U**) | không | trống ⇒ `svc-api` không hỏi trạng thái sao lưu (hồ sơ `backup` tắt, không có metric `hcos_backup_*`); khác trống ⇒ hỏi `GET /v1/status` (§11.5.4); cổng phải khớp `status.port` của `backup.yaml` (`infra-lint`) |
| `HCOS_API_PROBE_INTERVAL_S` | int | 15 | 15 | không | **U**; chu kỳ thăm dò hạ tầng của `svc-api` (Redis, outbox, trạng thái sao lưu; §11.5.4); bằng chu kỳ cào của Prometheus để mỗi lần cào thấy một giá trị mới |
| `HCOS_API_PROBE_TIMEOUT_MS` | int | 1000 | 1000 | không | **U**; thời hạn mỗi lời thăm dò; thất bại ⇒ giữ giá trị cũ, đặt `hcos_probe_up` = 0 (§11.5.4); phải nhỏ hơn `HCOS_API_PROBE_INTERVAL_S` nhân 1000 |
| `HCOS_API_SIM_TIMEOUT_MS` | int | 10000 | 10000 | không | **U**; cho API-SIM-01, API-SIM-02, API-SIM-03 (§9) |
| `HCOS_API_INGEST_TIMEOUT_MS` | int | 15000 | 15000 | không | **U**; cho gateway ingest |
| `HCOS_API_CORTEX_TIMEOUT_MS` | int | 35000 | 35000 | không | **U**; lớn hơn `HCOS_CRT_LLM_TIMEOUT_MS` (parse kịch bản) |
| `HCOS_API_CORTEX_ROUTE_DEADLINE_MS` | int | 40000 | 40000 | không | **U**; hạn tổng của route có gọi `svc-cortex` (API-SCN-08, API-CRT-02, API-CRT-03) ⇒ E-API-009; lớn hơn `HCOS_API_CORTEX_TIMEOUT_MS` (§9.3.1) |
| `HCOS_API_DEADLINE_MARGIN_MS` | int | 500 | 500 | không | **U**; lề trừ khỏi thời gian còn lại khi tính hạn của mỗi lời gọi upstream (§9.3.2) |
| `HCOS_API_UPSTREAM_ATTEMPTS_COUNT` | int | 2 | 2 | không | **U**; số lần gọi tối đa, kể cả lần đầu, tới `svc-sim`, `svc-ingest`, `svc-cortex` với thao tác an toàn khi lặp lại (§9.4.2) |
| `HCOS_API_UPSTREAM_BACKOFF_BASE_MS` | int | 500 | 500 | không | **U**; lùi cấp số nhân 2 có nhiễu giữa hai lần thử (§9.4.2) |
| `HCOS_API_UPSTREAM_BACKOFF_CAP_MS` | int | 2000 | 2000 | không | **U**; trần thời gian nghỉ giữa hai lần thử; không nhỏ hơn `HCOS_API_UPSTREAM_BACKOFF_BASE_MS` |
| `HCOS_API_CIRCUIT_WINDOW_S` | int | 30 | 30 | không | **U**; cửa sổ tính tỉ lệ lỗi của mạch ngắt tới `svc-sim` (§9.5.1) |
| `HCOS_API_CIRCUIT_ERROR_RATIO` | float [0, 1] | 0.5 | 0.5 | không | **U**; tỉ lệ lỗi làm mạch mở, chỉ tính khi đủ `HCOS_API_CIRCUIT_MIN_CALLS_COUNT` lời gọi trong cửa sổ |
| `HCOS_API_CIRCUIT_MIN_CALLS_COUNT` | int | 20 | 20 | không | **U**; số lời gọi tối thiểu trong cửa sổ trước khi xét tỉ lệ lỗi |
| `HCOS_API_CIRCUIT_OPEN_S` | int | 30 | 30 | không | **U**; thời gian mạch mở trước khi chuyển nửa mở; trong lúc mở trả 503 E-API-008 kèm `Retry-After` |
| `HCOS_API_CIRCUIT_PROBE_COUNT` | int | 3 | 3 | không | **U**; số lời gọi thăm dò ở trạng thái nửa mở |
| `HCOS_API_BOOTSTRAP_ADMIN_EMAIL` | chuỗi email | trống | đặt lần đầu | không | tạo ROLE-ADMIN đầu tiên **chỉ khi** bảng `users` chưa có admin; sau đó phải gỡ khỏi môi trường (còn đặt ⇒ log WARN) |
| `HCOS_API_BOOTSTRAP_ADMIN_PASSWORD_FILE` | secret_path | trống | đặt lần đầu | **có** | đi cùng biến trên |

**WebSocket** (`/ws`, subprotocol `hcos.v1`; [01 §8.3]):

| Biến | Kiểu | `dev` | `prod-like` | Bí mật | Ý nghĩa và ràng buộc |
|---|---|---|---|---|---|
| `HCOS_API_WS_MAX_SUBSCRIPTIONS_COUNT` | int | 5 | 5 | không | mỗi kết nối |
| `HCOS_API_WS_MAX_FRAME_BYTES` | int | 1048576 | 1048576 | không | 1 MiB |
| `HCOS_API_WS_PING_INTERVAL_S` | int | 30 | 30 | không | |
| `HCOS_API_WS_PONG_TIMEOUT_S` | int | 10 | 10 | không | **U**; quá hạn ⇒ đóng mã 1001 |
| `HCOS_API_WS_DELTA_MAX_HZ` | int | 2 | 2 | không | trần tần số gói delta tới một kết nối |
| `HCOS_API_WS_MAX_CONN_PER_USER_COUNT` | int | 5 | 5 | không | **U**; vượt ⇒ đóng kết nối cũ nhất |
| `HCOS_API_WS_SEND_QUEUE_MAX_COUNT` | int | 16 | 16 | không | **U**; hàng đợi gửi của mỗi kết nối, tính theo lô delta; đầy ⇒ bỏ delta cũ nhất và gửi `resync` (§7.10, §9.6) |

**Xác thực** (JWT người dùng, JWT dịch vụ, mật khẩu, khóa tạm thời):

| Biến | Kiểu | `dev` | `prod-like` | Bí mật | Ý nghĩa và ràng buộc |
|---|---|---|---|---|---|
| `HCOS_USER_JWT_ISSUER` | chuỗi | `hcos-api` | `hcos-api` | không | claim `iss` |
| `HCOS_USER_JWT_AUDIENCE` | chuỗi | `hcos-api` | `hcos-api` | không | claim `aud` của access token |
| `HCOS_USER_JWT_ACCESS_TTL_S` | int | 900 | 900 | không | 15 phút ([01 §11.1]) |
| `HCOS_USER_JWT_REFRESH_TTL_S` | int | 604800 | 604800 | không | 7 ngày; refresh token là chuỗi **mờ** ngẫu nhiên, chỉ lưu băm (§5) |
| `HCOS_USER_JWT_FAMILY_MAX_TTL_S` | int | 2592000 | 2592000 | không | **U**; 30 ngày; trần tuyệt đối của một họ refresh token tính từ `created_at`, bất kể số lần xoay (§8.1, §8.2) |
| `HCOS_USER_JWT_CLOCK_SKEW_S` | int | 30 | 30 | không | **U**; dung sai `nbf` và `exp` |
| `HCOS_USER_JWT_SIGNING_KEY_FILE` | secret_path | `/run/secrets/user_jwt_signing_key` | cùng | **có** | khóa riêng ES256 (đường cong P-256, định dạng PKCS#8 PEM); `kid` suy ra từ dấu vân tay RFC 7638 của khóa công khai, **không** gán cứng (STD-85) |
| `HCOS_USER_JWT_RETIRED_KEY_FILES` | list secret_path | trống | trống | không | khóa **công khai** đã nghỉ, vẫn được chấp nhận xác minh trong thời gian chuyển khóa (§3.12) |
| `HCOS_SVC_JWT_TTL_S` | int | 60 | 60 | không | **U**; JWT dịch vụ ngắn hạn, `aud` là service nhận |
| `HCOS_SVC_JWT_SIGNING_KEY_FILE` | secret_path | `/run/secrets/svc_jwt_key_<svc>` | cùng | **có** | khóa riêng ES256 của **bên gọi**; chỉ `svc-api` và `svc-sim` có |
| `HCOS_SVC_JWT_TRUSTED_KEY_FILES` | list `bên_gọi=tệp` | `svc-api=/run/secrets/svc_jwt_pub_api` | cùng | không | khóa công khai của các bên gọi được tin; `svc-sim` tin `svc-api`; `svc-ingest` tin `svc-api`; `svc-cortex` tin `svc-api` và `svc-sim` |
| `HCOS_ARGON2_MEMORY_KIB` | int | 65536 | 65536 | không | **U**; 64 MiB; không bao giờ dưới sàn OWASP 19456 KiB (**T**); chốt bằng đo ở P1-AUT-01 (§8) |
| `HCOS_ARGON2_ITERATIONS_COUNT` | int | 3 | 3 | không | **U**; sàn OWASP là 2 (**T**) |
| `HCOS_ARGON2_PARALLELISM_COUNT` | int | 1 | 1 | không | **U**; sàn OWASP là 1 (**T**) |
| `HCOS_AUTH_LOCK_THRESHOLD_COUNT` | int | 5 | 5 | không | **U**; số lần sai liên tiếp trước khi khóa mềm ⇒ E-AUTH-006 |
| `HCOS_AUTH_LOCK_BASE_S` | int | 60 | 60 | không | **U**; thời gian khóa mềm đầu tiên, nhân đôi mỗi lần |
| `HCOS_AUTH_LOCK_MAX_S` | int | 900 | 900 | không | **U**; trần thời gian khóa mềm |
| `HCOS_AUTH_HASH_CONCURRENCY_COUNT` | int | 2 | 2 | không | **U**; số lần băm Argon2 đồng thời mỗi bản `svc-api`; đỉnh bộ nhớ = giá trị này × `HCOS_ARGON2_MEMORY_KIB` (§8.4) |
| `HCOS_AUTH_PASSWORD_MIN_LENGTH_COUNT` | int | 12 | 12 | không | **U**; độ dài tối thiểu của mật khẩu (ký tự, sau chuẩn hóa NFKC; §8.4) |
| `HCOS_AUTH_PASSWORD_MAX_LENGTH_COUNT` | int | 128 | 128 | không | **U**; độ dài tối đa; chặn băm chuỗi rất dài; không nhỏ hơn giá trị tối thiểu |
| `HCOS_RL_IP_PUBLIC_PER_MIN` | int | 10 | 10 | không | điểm cuối xác thực công khai, mỗi IP ([01 §8.1]) |
| `HCOS_RL_USER_PER_MIN` | int | 120 | 120 | không | người dùng đã xác thực ([01 §8.1]) |
| `HCOS_RL_USER_RUN_CREATE_PER_H` | int | 10 | 10 | không | tạo run, mỗi người ([01 §8.1]) |
| `HCOS_RL_IP_WS_CONNECT_PER_MIN` | int | 20 | 20 | không | **U**; kết nối WebSocket mới, mỗi IP |
| `HCOS_RL_WS_MESSAGE_PER_MIN` | int | 600 | 600 | không | **U**; thông điệp client gửi trên **một** kết nối WebSocket; vượt ⇒ đóng mã 4429 (§7.10, §9.2.1) |

### 3.6 `svc-ingest`

| Biến | Kiểu | `dev` | `prod-like` | Bí mật | Ý nghĩa và ràng buộc |
|---|---|---|---|---|---|
| `HCOS_ING_PORT` | int | 4100 | 4100 | không | |
| `HCOS_ING_MGMT_PORT` | int | 4110 | 4110 | không | cổng quản trị của `svc-ingest` (main 4100+10); chỉ phục vụ `/readyz` và `/metrics`; không bao giờ công bố ra máy chủ ở `test`, `ci`, `prod-like` (§4.3 ghi chú a) |
| `HCOS_ING_DATASET_ROOT` | path | `/data/ds` | `/data/ds` | không | gốc `vol_ds` (đọc ghi) |
| `HCOS_ING_FETCH_TIMEOUT_MS` | int | 30000 | 30000 | không | **U**; tổng thời gian một lần tải; quá hạn ⇒ E-ING-002 |
| `HCOS_ING_FETCH_MAX_BYTES` | int | 104857600 | 104857600 | không | **U**; 100 MiB; vượt ⇒ E-ING-002 |
| `HCOS_ING_FETCH_MAX_REDIRECTS_COUNT` | int | 3 | 3 | không | **U**; mỗi bước chuyển hướng được kiểm lại allowlist và địa chỉ đích (§8) |
| `HCOS_ING_CONCURRENCY_COUNT` | int | 2 | 4 | không | **U**; số job nạp chạy đồng thời |
| `HCOS_ING_RETRY_MAX_COUNT` | int | 5 | 5 | không | **U** |
| `HCOS_ING_RETRY_BASE_MS` | int | 1000 | 1000 | không | **U**; lùi cấp số nhân 2 có nhiễu |
| `HCOS_ING_RETRY_CAP_MS` | int | 60000 | 60000 | không | **U**; trần thời gian nghỉ giữa hai lần thử tải nguồn ngoài (§9.4.2) |
| `HCOS_ING_USER_AGENT` | chuỗi | `hcos-ingest/1` | `hcos-ingest/1` | không | **không** chứa địa chỉ email hay định danh cá nhân |
| `HCOS_ING_ALLOW_PRIVATE_IP` | bool | `false` | `false` | không | cho phép đích riêng tư; chỉ hợp lệ ở `test` (máy chủ giả); luật chéo ở §3.1 mục 7 |
| `HCOS_ING_SOURCE_TOKENS_DIR` | path | `/run/secrets` | `/run/secrets` | không | thư mục chứa tệp token nguồn tên `ing_token_<source_id>` (**có** bí mật ở từng tệp) |

### 3.7 `svc-sim` và `svc-cortex`

| Biến | Kiểu | `dev` | `prod-like` | Bí mật | Ý nghĩa và ràng buộc |
|---|---|---|---|---|---|
| `HCOS_SIM_PORT` | int | 5000 | 5000 | không | |
| `HCOS_SIM_MGMT_PORT` | int | 5010 | 5010 | không | cổng quản trị của `svc-sim` (main 5000+10); chỉ phục vụ `/readyz` và `/metrics`; không bao giờ công bố ra máy chủ ở `test`, `ci`, `prod-like` (§4.3 ghi chú a) |
| `HCOS_SIM_WORKERS_MAX_COUNT` | int | 1 | 2 (**U**) | không | số worker tối đa; thực dùng là `min(số lõi trừ 1, giá trị này)` (ADR-042) |
| `HCOS_SIM_WORKER_RAM_LIMIT_MIB` | int | 4096 | 4096 | không | trần RAM mỗi run 4 GiB; vượt ⇒ E-SIM-007 ([01 §12.5]) |
| `HCOS_SIM_HEARTBEAT_INTERVAL_S` | int | 5 | 5 | không | [01 §4.4] |
| `HCOS_SIM_HEARTBEAT_TIMEOUT_S` | int | 15 | 15 | không | **U**; ba nhịp liên tiếp mất ⇒ E-SIM-013 |
| `HCOS_SIM_REQUEUE_MAX_COUNT` | int | 2 | 2 | không | số lần xếp lại tối đa sau mất worker ([01 §4.4]) |
| `HCOS_SIM_CHECKPOINT_INTERVAL_SIM_S` | int | 600 | 600 | không | chu kỳ checkpoint theo **giờ mô phỏng** ([01 §6.2]); không phụ thuộc đồng hồ thật |
| `HCOS_SIM_RUN_MAX_WALL_S` | int | 14400 | 14400 | không | **U**; trần thời gian thật của một run; vượt ⇒ E-SIM-007 |
| `HCOS_SIM_RUN_DISK_QUOTA_MIB` | int | 4096 | 4096 | không | **U**; hạn mức dung lượng thư mục artifact của một run; chạm ⇒ dừng sạch với E-SIM-007; cũng là trần của ước lượng nhận vào ở preflight (§10.5.4) |
| `HCOS_SIM_SPOOL_MAX_S` | int | 60 | 60 | không | **U**; thời gian tối đa spool cục bộ khi Redis không nhận được sự kiện; quá hạn ⇒ tạm dừng run (§7.11) |
| `HCOS_SIM_ARTIFACT_ROOT` | path | `/data/art` | `/data/art` | không | `vol_art` (đọc ghi) |
| `HCOS_SIM_DATASET_ROOT` | path | `/data/ds` | `/data/ds` | không | `vol_ds` (chỉ đọc) |
| `HCOS_SIM_SCENARIO_ROOT` | path | `/data/scn` | `/data/scn` | không | `vol_scn` (chỉ đọc) |
| `HCOS_SIM_CORTEX_URL` | url | trống tới V0.8 | `http://svc-cortex:5100` | không | trống ⇒ luôn dùng chính sách tất định dự phòng |
| `HCOS_SIM_CORTEX_TIMEOUT_MS` | int | 2000 | 2000 | không | thiết kế 2 s (**U**, đo ở BM-SIM-02); quá hạn ⇒ dự phòng tất định ([01 §10.1]) |
| `HCOS_SIM_CORTEX_BREAKER_FAILURES_COUNT` | int | 3 | 3 | không | **U**; số lần lỗi **liên tiếp** tới `svc-cortex` làm mạch mở; khi mở dùng chính sách tất định dự phòng (§9.5.1) |
| `HCOS_SIM_CORTEX_BREAKER_OPEN_S` | int | 30 | 30 | không | **U**; thời gian mạch mở trước khi thử lại một bước |
| `HCOS_SIM_RT_DELTA_MAX_HZ` | int | 2 | 2 | không | trần tần số xuất bản delta lên `hcos:rt:<run_id>` |
| `HCOS_CRT_PORT` | int | 5100 | 5100 | không | |
| `HCOS_CRT_MGMT_PORT` | int | 5110 | 5110 | không | cổng quản trị của `svc-cortex` (main 5100+10); chỉ phục vụ `/readyz` và `/metrics`; không bao giờ công bố ra máy chủ ở `test`, `ci`, `prod-like` (§4.3 ghi chú a) |
| `HCOS_CRT_MODEL_ROOT` | path | `/data/ds/models` | `/data/ds/models` | không | mô hình đã huấn luyện, chỉ đọc, có manifest và băm |
| `HCOS_CRT_DECISION_BUDGET_MS` | int | 1500 | 1500 | không | **U**; ngân sách phía Cortex cho API-CRT-01, nhỏ hơn `HCOS_SIM_CORTEX_TIMEOUT_MS` |
| `HCOS_CRT_LLM_BASE_URL` | url | trống | trống | không | trống ⇒ không gọi LLM; ưu tiên suy luận cục bộ (ADR-021); danh sách nhà cung cấp được phép ở [18] |
| `HCOS_CRT_LLM_API_KEY_FILE` | secret_path | trống | trống | **có** | chỉ khi nhà cung cấp cần khóa |
| `HCOS_CRT_LLM_TIMEOUT_MS` | int | 30000 | 30000 | không | **U**; ngoài control loop |
| `HCOS_CRT_LLM_MAX_INPUT_BYTES` | int | 32768 | 32768 | không | **U**; nội dung gửi đi đã qua bộ lọc PII ([AGENTS_RULES]) |

### 3.8 Bus dùng chung và lưu giữ

| Biến | Kiểu | `dev` | `prod-like` | Bí mật | Ý nghĩa và ràng buộc |
|---|---|---|---|---|---|
| `HCOS_BUS_STREAM_MAXLEN_COUNT` | int | 100000 | 100000 | không | cắt xấp xỉ theo độ dài (**U**, [01 §7.4]); DLQ **không** cắt |
| `HCOS_BUS_CONSUMER_BLOCK_MS` | int | 5000 | 5000 | không | **U**; thời gian chặn của `XREADGROUP` |
| `HCOS_BUS_CONSUMER_BATCH_COUNT` | int | 10 | 10 | không | **U**; số bản ghi đọc mỗi lần |
| `HCOS_BUS_MAX_DELIVERIES_COUNT` | int | 5 | 5 | không | quá số lần giao ⇒ chuyển DLQ ([01 §7.4]) |
| `HCOS_BUS_RETRY_BACKOFF_S` | list int | `1,2,4,8,16` | `1,2,4,8,16` | không | lùi giữa các lần thử lại, đơn vị giây ([01 §7.4]) |
| `HCOS_BUS_CLAIM_IDLE_MS` | int | 60000 | 60000 | không | **U**; bản ghi treo quá thời gian này bị `XAUTOCLAIM` |
| `HCOS_BUS_OUTBOX_POLL_MS` | int | 250 | 250 | không | **U**; chu kỳ relay outbox (§7) |
| `HCOS_BUS_OUTBOX_BATCH_COUNT` | int | 100 | 100 | không | **U** |
| `HCOS_BUS_IDEM_TTL_S` | int | 604800 | 604800 | không | **U**; 7 ngày; hạn khóa "đã xử lý" của bên tiêu thụ (§7) |
| `HCOS_BUS_ENVELOPE_MAX_BYTES` | int | 65536 | 65536 | không | **U**; trần cỡ phong bì sự kiện; vượt ⇒ producer không phát, đặt `artifact_ref` vào payload (§7.6) |
| `HCOS_RETENTION_RUN_DAYS` | int | 30 | 30 | không | run không ghim bị xóa sau số ngày này ([01 §6.5], **U**) |
| `HCOS_RETENTION_SWEEP_INTERVAL_S` | int | 21600 | 21600 | không | **U**; chu kỳ quét lưu giữ |
| `HCOS_RETENTION_ARTIFACT_GRACE_DAYS` | int | 7 | 7 | không | **U**; artifact xóa sau bản ghi run bấy nhiêu ngày |
| `HCOS_RETENTION_AUDIT_DAYS` | int | 365 | 365 | không | **U**; `audit_log` sản phẩm; nhật ký kiểm toán của agent giữ ≥ 90 ngày ([AGENTS_RULES §8.2]) |
| `HCOS_RETENTION_TOKEN_DAYS` | int | 30 | 30 | không | **U**; hàng token làm mới đã hết hạn hoặc thu hồi bị xóa sau |
| `HCOS_RETENTION_OBS_DAYS` | int | 1825 | 1825 | không | **U**; chuỗi quan trắc `obs_*` giữ 5 năm |
| `HCOS_RETENTION_APPLOG_DAYS` | int | 14 | 14 | không | **U**; `app_logs` |
| `HCOS_RETENTION_SWEEP_ENABLED` | bool | `true` | `true` | không | **U**; công tắc của cả hai bộ quét, đặt lúc khởi động (§10.5.1) |
| `HCOS_RETENTION_BATCH_COUNT` | int | 1000 | 1000 | không | **U**; số hàng hoặc đối tượng xử lý mỗi lô của bộ quét (§10.5.2) |
| `HCOS_RETENTION_PURGE_MAX_COUNT` | int | 100 | 100 | không | **U**; số lệnh `purge` tối đa mỗi lượt quét (§10.5.2) |
| `HCOS_RETENTION_PASS_MAX_S` | int | 1800 | 1800 | không | **U**; ngân sách thời gian một lượt quét; hết ⇒ dừng sạch, kết quả `partial` (§10.5.1) |
| `HCOS_RETENTION_RAW_DAYS` | int | 180 | 180 | không | **U**; tệp thô `vol_ds/raw` (§10.1.2) |
| `HCOS_RETENTION_INTERIM_DAYS` | int | 14 | 14 | không | **U**; tệp trung gian `vol_ds/interim` (§10.1.2) |
| `HCOS_RETENTION_DEDUPE_DAYS` | int | 90 | 90 | không | **U**; `dedupe_keys`; cũng là mốc lùi tối đa của `since` trong job nạp (§10.1.2) |
| `HCOS_RETENTION_ORPHAN_AGE_H` | int | 24 | 24 | không | **U**; tuổi tối thiểu để coi thư mục run chưa niêm phong là mồ côi (§10.5.5) |
| `HCOS_RETENTION_BACKUP_DAYS` | int | 14 | 14 | không | **U**; thời hạn giữ bộ sao lưu; chỉ service `backup` đọc (§10.2) |
| `HCOS_RETENTION_BACKUP_MIN_COUNT` | int | 3 | 3 | không | **U**; số bộ đã kiểm tối thiểu luôn được giữ lại; chỉ service `backup` đọc |
| `HCOS_RETENTION_DISK_WARN_RATIO` | float [0, 1] | 0.80 | 0.80 | không | **U**; mức cảnh báo đĩa của `vol_art`; phải nhỏ hơn mức dừng (§10.5.4) |
| `HCOS_RETENTION_DISK_STOP_RATIO` | float [0, 1] | 0.90 | 0.90 | không | **U**; từ chối run mới ở preflight; phải nhỏ hơn mức cứng |
| `HCOS_RETENTION_DISK_HARD_RATIO` | float [0, 1] | 0.97 | 0.97 | không | **U**; dừng sạch run đang chạy với E-SIM-007; không lớn hơn 1 |

### 3.9 Cấu hình công khai cho trình duyệt (`web`, `ops-console`)

Giá trị cấp **lúc chạy** qua bố cục gốc render động phía máy chủ; cơ chế cụ thể do P1-UI-01 chốt (**U**). **Cấm** dùng biến `NEXT_PUBLIC_*` mang giá trị đặc thù môi trường (sẽ bị nhúng lúc build).

| Biến | Kiểu | `dev` | `prod-like` | Bí mật | Ý nghĩa và ràng buộc |
|---|---|---|---|---|---|
| `HCOS_WEB_PORT` | int | 3000 | 3000 | không | |
| `HCOS_WEB_MGMT_PORT` | int | 3010 | 3010 | không | cổng quản trị của `web` (main 3000+10); chỉ phục vụ `/readyz` và `/metrics`; không bao giờ công bố ra máy chủ ở `test`, `ci`, `prod-like` (§4.3 ghi chú a) |
| `HCOS_OPS_PORT` | int | 3001 | 3001 | không | |
| `HCOS_OPS_MGMT_PORT` | int | 3011 | 3011 | không | cổng quản trị của `ops-console` (main 3001+10); chỉ phục vụ `/readyz` và `/metrics`; không bao giờ công bố ra máy chủ ở `test`, `ci`, `prod-like` (§4.3 ghi chú a) |
| `HCOS_PUBLIC_API_BASE_URL` | url | `http://localhost:4000/api/v1` | `https://…/api/v1` | không | địa chỉ API mà **trình duyệt** thấy |
| `HCOS_PUBLIC_WS_URL` | url | `ws://localhost:4000/ws` | `wss://…/ws` | không | |
| `HCOS_PUBLIC_MAP_STYLE_URL` | url | trống | trống | không | kiểu bản đồ nền (**U**; nguồn và giấy phép chốt ở P1-UI-02) |

### 3.10 Biến của bên thứ ba và biến chuẩn (hằng số trong image hoặc Compose)

| Biến | Giá trị | Nơi đặt | Lý do |
|---|---|---|---|
| `NODE_ENV` | `development` ở `dev`; `production` ở các môi trường còn lại | Dockerfile, Compose | cấu hình framework; mã **không** rẽ nhánh theo biến này (STD-84) |
| `TZ` | `UTC` | mọi container | thời điểm nội bộ là UTC (STD-17) |
| `PYTHONHASHSEED` | `0` | `svc-sim`, `svc-cortex` | tất định băm chuỗi (STD-55; TST-DET-01) |
| `PYTHONUNBUFFERED` | `1` | service Python | log không bị đệm |
| `PYTHONDONTWRITEBYTECODE` | `1` | service Python | root FS chỉ-đọc (§4) |
| `OMP_NUM_THREADS`, `MKL_NUM_THREADS`, `OPENBLAS_NUM_THREADS` | `1` | `svc-sim` | một run là một tiến trình đơn luồng (ADR-042; STD-27; TST-DET-04) |
| `NEXT_TELEMETRY_DISABLED` | `1` | `web`, `ops-console` | tắt telemetry của framework ([01 §11.1]) |
| `CHECKPOINT_DISABLE` | `1` | image có Prisma CLI | tắt kiểm tra phiên bản và telemetry của Prisma CLI (**T**; kiểm ở P1-DB-01) |
| `OTEL_SERVICE_NAME` | tên service (`svc-api`, …) | mọi service | tên chuẩn OpenTelemetry; trùng trường log `service` |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `http://otel-collector:4318` | mọi service | OTLP qua HTTP (cổng 4318); gRPC 4317 không dùng ở MVP |
| `OTEL_EXPORTER_OTLP_PROTOCOL` | `http/protobuf` | mọi service | |
| `OTEL_RESOURCE_ATTRIBUTES` | `deployment.environment=<HCOS_ENV>,service.version=<HCOS_CODE_SHA>` | mọi service | thuộc tính tài nguyên chuẩn |
| `OTEL_TRACES_SAMPLER` | `parentbased_traceidratio` | mọi service | bộ lấy mẫu theo gốc, tỉ lệ ở biến kế (**W**: giá trị hợp lệ của biến chuẩn; §11.4.2) |
| `OTEL_TRACES_SAMPLER_ARG` | `<HCOS_OTEL_TRACE_SAMPLE_RATIO>` | mọi service | Compose bơm từ biến `HCOS_` tương ứng (§3.3) |
| `OTEL_PROPAGATORS` | `tracecontext` | mọi service | chỉ W3C `traceparent` và `tracestate`; bỏ `baggage` vì không dùng và có thể mang dữ liệu (STD-74, STD-75) |
| `OTEL_TRACES_EXPORTER`, `OTEL_LOGS_EXPORTER` | `otlp` | mọi service | vết và log đi qua OTLP tới collector (§11.1) |
| `OTEL_METRICS_EXPORTER` | `none` | mọi service | metric **không** đẩy qua OTLP: Prometheus kéo từ cổng quản trị (§11.5.3; [01 X18] cần đổi lời, §13.4) |
| `OTEL_EXPORTER_OTLP_TIMEOUT` | `5000` | mọi service | mili-giây (đơn vị chuẩn của biến); xuất tới collector quá hạn ⇒ hủy lô và tăng `hcos_otel_export_failures_total` (§11.5.2 hàng 92), **không** giữ đường xử lý yêu cầu; mặc định chuẩn là 10000 (**T**), 5000 là **U** |
| `OTEL_BSP_MAX_QUEUE_SIZE`, `OTEL_BSP_MAX_EXPORT_BATCH_SIZE`, `OTEL_BSP_SCHEDULE_DELAY` | `2048`, `512`, `5000` | mọi service | bộ xử lý vết theo lô của SDK, ghi tường minh giá trị mặc định chuẩn (hàng đợi, cỡ lô, trễ tính bằng mili-giây) để mọi đổi có dấu vết; hàng đợi đầy ⇒ SDK bỏ vết mới (hành vi chuẩn, **T**) chứ không chặn yêu cầu |
| `MYSQL_ROOT_PASSWORD_FILE` | `/run/secrets/mysql_root_password` | `mysql` | image chính thức hỗ trợ hậu tố `_FILE` (**T**) |
| `MONGO_INITDB_ROOT_USERNAME_FILE`, `MONGO_INITDB_ROOT_PASSWORD_FILE` | `/run/secrets/mongo_root_username`, `/run/secrets/mongo_root_password` | `mongo` | như trên (**T**) |

### 3.11 Khác biệt giữa bốn môi trường

| Hạng mục | `dev` | `test` | `ci` | `prod-like` |
|---|---|---|---|---|
| Cổng mở ra máy chủ | mọi service kể cả cổng quản trị, gắn `127.0.0.1` | không (bộ chạy test là container cùng mạng) | không | **chỉ** `web`, `ops-console`, `svc-api` (hoặc chỉ `edge` khi bật hồ sơ `edge`, §4.5); cổng quản trị (`HCOS_*_MGMT_PORT`) không bao giờ |
| Lưu trữ DB | volume bền | **tmpfs**, dữ liệu mới mỗi suite | tmpfs | volume bền |
| Bí mật | tệp sinh cục bộ bởi `tools/security`, ngoài Git | tệp tạm sinh lúc chạy | do CI cấp | Docker secrets do R-HUM cấp |
| Mạng ngoài | `net_egress` có mặt | **chặn** (`net_front` đặt `internal`, không có `net_egress`) | chặn | `net_egress` chỉ cho `svc-ingest` (và `svc-cortex` nếu dùng LLM ngoài) |
| Quan sát | tắt (bật bằng profile) | tắt | tắt; bật khi chạy benchmark | **bật** |
| `NODE_ENV` | `development` | `production` | `production` | `production` |
| Cookie `Secure` | `false` | `false` | `false` | `true` |
| `HCOS_LOG_LEVEL` | `debug` | `info` | `info` | `info` |
| Dữ liệu ban đầu | dữ liệu mẫu nhỏ (SCN-010) | seed cố định | seed cố định | **không** dữ liệu giả; chỉ tài khoản quản trị khởi tạo |
| Mã nguồn | nạp nóng bằng Compose Watch (§4.13), không gắn thư mục máy chủ (STD-82); root FS ghi được | image đã dựng | image đã dựng | image đã dựng, root FS chỉ-đọc |
| Quét phụ thuộc và bí mật | tùy chọn | không | **bắt buộc** (TST-SEC-05, TST-SEC-09) | định kỳ |

### 3.12 Danh mục bí mật, nguồn và xoay vòng

Tệp bí mật phía máy chủ có quyền chỉ chủ sở hữu (hoặc nhóm) đọc và đọc được bởi UID của container (§4); chi tiết quyền chốt ở P1-DEV-01 (**U**). Mọi bí mật do `tools/security` sinh bằng nguồn ngẫu nhiên mật mã của hệ điều hành; tự chọn mật khẩu bằng tay **cấm** (RUL-32).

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
| `redis_probe_password` | `redis` | mật khẩu của tài khoản `probe` (chỉ lệnh `PING`, §7) dùng cho healthcheck | ≤ 90 ngày; cùng lúc với `redis_acl` |
| `grafana_admin_password` | `grafana` | mật khẩu | ≤ 90 ngày |
| `edge_tls_cert`, `edge_tls_key` | `edge` | chứng chỉ và khóa riêng TLS | theo chu kỳ chứng chỉ (người vận hành cấp) |
| `ing_token_<source_id>` | `svc-ingest` | token nguồn dữ liệu | theo nguồn |

Phát hiện bí mật bị lộ ⇒ thu hồi và xoay vòng **trước**, rồi mới gỡ khỏi lịch sử; xử lý như vi phạm S1 (STD-85; [AGENTS_RULES §8.3]).

### 3.13 `.env.example` và kiểm chứng

| # | Quy tắc | Kiểm chứng |
|---|---|---|
| 1 | `.env.example` do lệnh `env:example` **sinh** từ các bảng §3.3 đến §3.9 và bảng biến nội suy của Compose (§4.2); mỗi biến một dòng, nhóm theo mục, kèm chú thích kiểu và đơn vị | job `contracts` (`gen:check`) |
| 2 | biến bí mật chỉ có **tên** biến `_FILE` kèm đường dẫn mẫu `/run/secrets/<tên>`; **không** giá trị bí mật nào | `secret-scan` |
| 3 | mọi biến mà mô-đun cấu hình của một service đọc phải có hàng ở §3, và mọi biến `HCOS_*` ở §3 phải được ít nhất một service đọc (biến chỉ-Compose nằm ở §4.2, không service nào đọc); lệch ⇒ đỏ | `style-gate` (`infra-lint`) |
| 4 | mô-đun cấu hình có test: thiếu biến bắt buộc ⇒ không khởi động; luật chéo §3.1 mục 7; giá trị bí mật không xuất hiện trong log và thông báo lỗi | TST-SEC-06 |
| 5 | Compose `config` (kết xuất sau khi trộn tệp) không chứa giá trị bí mật dạng rõ; biến `_FILE` trỏ tới tệp có thật | `style-gate` (`infra-lint`); TST-SEC-05 |

---

## 4. Docker Compose

### 4.1 Nguyên tắc, tệp và lệnh

| # | Quy tắc | Kiểm chứng |
|---|---|---|
| 1 | Compose là **định nghĩa duy nhất** của topology chạy ([01 §4.3]; STD-83). Tên dự án `hcos` (khóa `name` cấp cao nhất); **không** khai khóa `version:`; **không** `container_name`, `links`, `network_mode: host`, `pid: host`, `ipc: host`, `privileged`. | `style-gate` (`infra-lint`) |
| 2 | Tệp trong `infra/compose/`: `compose.yaml` (lõi, trung lập với môi trường), `compose.observability.yaml`, `compose.legacy.yaml`, `compose.edge.yaml` (tùy chọn, §4.11), `compose.backup.yaml` (hồ sơ `backup` và `restore`, §10.2.2) và `envs/<môi trường>.yaml` cho `dev`, `test`, `ci`, `prod-like`. Tệp `envs/*.yaml` **chỉ** được đổi các khóa ghi ở §4.13 (danh sách trắng). | `infra-lint` |
| 3 | Thứ tự ghép: `compose.yaml`, rồi `envs/<môi trường>.yaml`, rồi các tệp hồ sơ được bật; hồ sơ bật bằng cờ `--profile` của lệnh `compose:up` (§4.1 bảng lệnh). | TST-INT-10 |
| 4 | **Không** gắn thư mục máy chủ (STD-82): cấu hình đi qua `configs` (tệp chỉ-đọc), bí mật qua `secrets`, nạp nóng của `dev` qua Compose Watch (§4.13). Không volume ẩn danh: mọi đường dẫn mà image khai `VOLUME` phải được ánh xạ tới volume có tên hoặc tmpfs (§4.6). | `infra-lint` |
| 5 | Image bên thứ ba (`mysql`, `mongo`, `redis`, hạ tầng quan sát, `edge`) ghi **thẻ và digest** `@sha256:…` ngay trong `compose.yaml` (STD-86; §1.1 mục 5). Image ứng dụng: `dev`, `test`, `ci` dùng `build`; `prod-like` dùng `image` lấy từ biến nội suy §4.2 (digest do công cụ phát hành ghi). | `pin-check`; `infra-lint` |
| 6 | Mọi service khai **đủ** các cột của §4.3 đến §4.10: người dùng, mạng, cổng, volume, `healthcheck`, `depends_on`, `stop_grace_period`, `restart`, `mem_limit`, `cpus`, `logging`, cứng hóa. Thiếu một hạng mục ⇒ đỏ (đóng-khi-lỗi). | `infra-lint` |
| 7 | Một tiến trình chính mỗi container (STD-81) và `init: true` (bộ thu dọn tiến trình con và chuyển tiếp tín hiệu; cần cho `svc-sim` sinh worker). | `infra-lint` |
| 8 | Tính năng Compose bắt buộc: `depends_on` với điều kiện `service_healthy` và `service_completed_successfully`; `healthcheck.start_interval`; `configs` và `secrets` dạng tệp (không Swarm); `develop.watch`; `up --wait`; khóa `mem_limit`, `cpus`, `pids_limit`. Phiên bản Docker và Compose là **U** (§1.2 hàng 6 và 7): thiếu một tính năng ⇒ STOP-02, ghi EV và xin R-HUM quyết định, **không** tự thay bằng cách khác. | P0-DEV-01 |

**Lệnh chuẩn** (tên cố định theo §2.5; hành vi dưới đây là hợp đồng, cách viết lệnh thuộc P1-DEV-01):

| Lệnh | Hành vi | Ghi chú |
|---|---|---|
| `compose:up <môi trường> [hồ sơ…]` | (1) kiểm cấu hình đã ghép bằng `infra-lint` và `config`; (2) `build` hoặc kéo image theo bảng §4.13; (3) `up --wait` với hạn chờ 180 s (ngưỡng G0, **U**, đo ở P0-DEV-02); (4) in trạng thái từng service; hết hạn ⇒ in service chưa *healthy* và thoát mã khác 0 | một lệnh từ trạng thái sạch (REQ-N-11; TST-INT-10) |
| `compose:down <môi trường> [--volumes]` | dừng và gỡ container và mạng; `--volumes` xóa volume có tên | `--volumes` bị từ chối ở `prod-like` trừ khi R-HUM xác nhận rõ ràng (hành động hủy dữ liệu, [AGENTS_RULES §3]) |

### 4.2 Biến nội suy của Compose

Các biến này **chỉ** được Compose đọc khi ghép tệp (không vào container, không thuộc §3). Chúng nằm trong `infra/compose/envs/<môi trường>.env` (nạp bằng `--env-file`); `.env.example` có thêm một mục sinh từ bảng này (§3.13).

| Biến | Kiểu | `dev` | `prod-like` | Ý nghĩa và ràng buộc |
|---|---|---|---|---|
| `HCOS_IMAGE_WEB` | chuỗi tham chiếu image | không đặt (dùng `build`) | bắt buộc | dạng `<kho>/<tên>:<thẻ>@sha256:<digest>`; kho là **U** (P1-DEV-01) |
| `HCOS_IMAGE_OPS` | như trên | không đặt | bắt buộc | `ops-console` |
| `HCOS_IMAGE_API` | như trên | không đặt | bắt buộc | `svc-api` |
| `HCOS_IMAGE_ING` | như trên | không đặt | bắt buộc | `svc-ingest` |
| `HCOS_IMAGE_SIM` | như trên | không đặt | bắt buộc | `svc-sim` |
| `HCOS_IMAGE_CRT` | như trên | không đặt | bắt buộc từ P7-AI-01 | `svc-cortex` |
| `HCOS_IMAGE_BACKUP` | như trên | không đặt | bắt buộc khi hồ sơ `backup` hoặc `restore` bật | image dùng chung của `backup` và `restore` (dựng từ `infra/backup/Dockerfile`, §10.2.2) |
| `HCOS_SECRETS_DIR` | path (trên **máy chủ**) | `./.secrets` (ngoài Git) | bắt buộc, **ngoài kho** | thư mục chứa tệp bí mật nguồn của §3.12; quyền thư mục 0700; tệp nguồn 0444 (**U**, kiểm ở P1-DEV-01: bind tệp vào container không-Swarm giữ nguyên chủ sở hữu và quyền của tệp nguồn, **T**) |
| `HCOS_HOST_BIND` | địa chỉ IP | `127.0.0.1` | do vận hành đặt, **không** mặc định `0.0.0.0` | địa chỉ gắn mọi cổng được công bố ra máy chủ (§4.5) |
| `HCOS_EDGE_HTTPS_PORT` | int | 8443 | 443 | chỉ khi hồ sơ `edge` bật |
| `HCOS_EDGE_HTTP_PORT` | int | 8080 | 80 | chỉ khi hồ sơ `edge` bật; chỉ để chuyển hướng sang HTTPS |

### 4.3 Hồ sơ và danh mục service

| Hồ sơ | Tệp | Thành phần | Bật khi | Ràng buộc |
|---|---|---|---|---|
| mặc định (lõi) | `compose.yaml` | `web`, `ops-console`, `svc-api`, `svc-ingest`, `svc-sim`, `mysql`, `mongo`, `redis` và ba job `migrate-core`, `migrate-ingest`, `mongo-init`; `svc-cortex` **được thêm vào nhóm này bởi P7-AI-01**, trước đó không có trong tệp | luôn | service lõi **không** `depends_on` service thuộc hồ sơ khác |
| `observability` | `compose.observability.yaml` | `otel-collector`, `prometheus`, `grafana` | `prod-like`; `dev` khi cần; benchmark ở `ci` | tắt hồ sơ ⇒ `HCOS_OTEL_ENABLED=false` (§3.3), app chạy bình thường |
| `legacy` | `compose.legacy.yaml` | phần Tier-0 (tài nguyên tĩnh `/legacy/**` và backend Python/SQLite, ADR-039); tên, cổng, lệnh chạy là **U**, do P1-DEV-02 kiểm kê chốt (ASM-23) | `dev`; TST-INT-10 với hồ sơ này | chỉ nối `net_front`; **không** bí mật, **không** truy cập CSDL hay bus; dữ liệu trong một volume riêng (tên **U**); **không** có ở `prod-like` |
| `edge` | `compose.edge.yaml` | `edge` (reverse proxy TLS, §4.11) | `prod-like` khi cần TLS ngay trong Compose | khi bật, ba service công khai **không** công bố cổng trực tiếp (§4.5) |
| `backup` | `compose.backup.yaml` | `backup` | `prod-like`; ở `dev` và `ci` chỉ khi diễn tập (§10.2.6) | chỉ nối `net_data`; service lõi **không** `depends_on` `backup`; mô tả đầy đủ ở §10.2.2 |
| `restore` | `compose.backup.yaml` | `restore` (job một lần) | **chỉ** bằng lệnh tường minh `compose run --rm restore <lệnh>` của người vận hành; không nằm trong danh sách hồ sơ mặc định của môi trường nào | ngoại lệ duy nhất được ghi vào `vol_ds`, `vol_scn`, `vol_art` (§4.6, §4.14 kiểm 8); chỉ chạy khi mọi service ứng dụng đã dừng (§10.2.5) |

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
| `mongo-init` | job một lần | image `mongo` (có `mongosh`, **T**) | tập lệnh khởi tạo tập bản sao, người dùng, collection, chỉ mục (§6) | người dùng của image | – | – | P1 |
| `migrate-core` | job một lần | tầng `migrate` của Dockerfile `svc-api` | áp migration Prisma lên `hcos_core` (§5) | 10001:10001 | – | – | P1 |
| `migrate-ingest` | job một lần | tầng `migrate` của Dockerfile `svc-ingest` | áp migration Sequelize lên `hcos_ingest` (§5) | 10001:10001 | – | – | P1 |
| `otel-collector` | dịch vụ, hồ sơ `observability` | image **U** (P1-OBS-01; bản có bộ xử lý `tail_sampling` và bộ xuất tệp, §11.4.3) | thu OTLP, lấy mẫu đuôi, ghi tệp | theo image | 4317, 4318 | – | P1 |
| `prometheus` | dịch vụ, hồ sơ `observability` | image **U** | thu metric | theo image | 9090 | – | P1 |
| `grafana` | dịch vụ, hồ sơ `observability` | image **U** | bảng điều khiển | theo image | 3003 | – | P1 |
| `edge` | dịch vụ, hồ sơ `edge` | image **U** | reverse proxy TLS | theo image | 443, 80 (trong container có thể là cổng khác) | – | P1 |
| `backup` | dịch vụ, hồ sơ `backup` | `build` từ `infra/backup` | tiến trình lập lịch sao lưu (§10.2.3) | 10001:10001 | – | 6010 (**U**; ghi chú d) | P9 |
| `restore` | job một lần, hồ sơ `restore` | `build` từ `infra/backup` (cùng image với `backup`) | lệnh `restore` (§10.2.5) | 10001:10001 | – | – | P9 |

Ghi chú: (a) **cổng quản trị** là listener thứ hai của mỗi service ứng dụng, chỉ phục vụ `/readyz` (API-SYS-02) và `/metrics` (API-SYS-04) vốn là điểm cuối **nội bộ** theo [01 §8.2]; `/healthz` (API-SYS-01) và `/version` (API-SYS-03) công khai vẫn ở cổng chính. Cổng quản trị **không bao giờ** được công bố ra máy chủ ở `test`, `ci`, `prod-like`. Với `web` và `ops-console`, listener này khởi động từ móc `instrumentation` của Next.js (cách làm là **U**, kiểm ở P1-UI-01). Biến cấu hình: `HCOS_API_MGMT_PORT`, `HCOS_ING_MGMT_PORT`, `HCOS_SIM_MGMT_PORT`, `HCOS_CRT_MGMT_PORT`, `HCOS_WEB_MGMT_PORT`, `HCOS_OPS_MGMT_PORT` (§3). (b) UID 10001 là giá trị cố định đề xuất cho STD-81 (**U**, chốt ở [14]); mọi service ứng dụng dùng chung UID nên **chiều ghi** của volume do chế độ gắn `ro` hay `rw` quyết định (§4.6), không do quyền UNIX. (c) `svc-sim` dùng tiến trình worker `spawn` (ADR-042): worker là tiến trình con trong **cùng** container. (d) `backup` không có `/metrics`; cổng 6010 là khóa `status.port` của `backup.yaml` (§10.2.2, không phải biến môi trường) và phục vụ **một** điểm cuối `GET /v1/status` chỉ-đọc, chỉ ở `net_data`, do `svc-api` hỏi rồi xuất thành metric (§11.5.4); không công bố ra máy chủ ở mọi môi trường.

### 4.4 Mạng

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

Quy tắc: tên service là tên DNS; **không** đặt bí danh; số hiệu cổng cố định theo §4.3; `web` và `ops-console` **không** nối `net_back` (React phía trình duyệt gọi `svc-api`, không có Server Actions hay `rewrites`, ADR-012).

### 4.5 Cổng công bố ra máy chủ

| Service (cổng) | `dev` | `test`, `ci` | `prod-like` mặc định | `prod-like` với `edge` |
|---|---|---|---|---|
| `web` (3000), `ops-console` (3001), `svc-api` (4000) | `HCOS_HOST_BIND`, tức loopback | không | công bố qua `HCOS_HOST_BIND` | **không** |
| `svc-ingest` (4100), `svc-sim` (5000), `svc-cortex` (5100) | loopback | không | không | không |
| `mysql` (3306), `mongo` (27017), `redis` (6379) | loopback | không | không | không |
| cổng quản trị (§4.3) | loopback | không | **không** | **không** |
| `grafana` (3003), `prometheus` (9090) | loopback (khi hồ sơ bật) | không | không; người vận hành vào qua đường hầm (**U**) | không |
| `otel-collector` (4317, 4318) | không | không | không | không |
| `edge` | – | – | – | `HCOS_EDGE_HTTPS_PORT`, `HCOS_EDGE_HTTP_PORT` |

Quy tắc: (1) ở `dev` **mọi** cổng gắn loopback, không bao giờ `0.0.0.0`; (2) ở `prod-like` chỉ ba service của dòng đầu (hoặc chỉ `edge`) có cổng công bố; (3) `test` và `ci` không công bố cổng nào; (4) `infra-lint` so khớp bảng này với tệp đã ghép.

### 4.6 Volume, `configs` và tmpfs

| Volume | Gắn vào | Chế độ | Chủ ghi | `test`, `ci` | Ghi chú |
|---|---|---|---|---|---|
| `mysql_data` | `mysql`: `/var/lib/mysql` | rw | `mysql` | tmpfs 1 GiB (**U**) | bền ở `dev` và `prod-like` |
| `mongo_data` | `mongo`: `/data/db` | rw | `mongo` | tmpfs 1 GiB (**U**) | bền |
| `redis_data` | `redis`: `/data` **rw**; `backup`: `/data/redis` **ro** | theo cột | `redis` | tmpfs 256 MiB (**U**) | bền; bus có AOF (§7); `backup` chỉ chép `dump.rdb` (§10.2.3) |
| `vol_ds` | `svc-ingest`: `/data/ds` **rw**; `svc-sim`, `svc-api`, `svc-cortex`, `backup`: `/data/ds` **ro**; `restore`: `/data/ds` **rw** (ngoại lệ có tên, §4.14 kiểm 8) | theo cột | `svc-ingest` | tạo mới mỗi suite | tập dữ liệu có `manifest.json`; thư mục mô hình `HCOS_CRT_MODEL_ROOT` nằm dưới đây |
| `vol_scn` | `svc-api`: `/data/scn` **rw**; `svc-sim`, `backup`: `/data/scn` **ro**; `restore`: `/data/scn` **rw** (ngoại lệ có tên) | theo cột | `svc-api` | tạo mới mỗi suite | snapshot kịch bản đặt tên theo SHA-256 (STD-67) |
| `vol_art` | `svc-sim`: `/data/art` **rw**; `svc-api`, `backup`: `/data/art` **ro**; `restore`: `/data/art` **rw** (ngoại lệ có tên) | theo cột | `svc-sim` | tạo mới mỗi suite | artifact run và checkpoint |
| `vol_bak` | `backup`: `/data/bak` **rw**; `restore`: `/data/bak` **ro** | theo cột | `backup` | tmpfs 512 MiB (**U**; chỉ khi diễn tập) | bộ sao lưu (§10.2.4); hồ sơ `backup`; người vận hành đồng bộ ra ngoài máy chủ (§10.2.1) |
| `prometheus_data` | `prometheus`: thư mục dữ liệu theo image | rw | `prometheus` | không có | hồ sơ `observability`; lưu giữ 15 ngày (**U**) |
| `grafana_data` | `grafana`: thư mục dữ liệu theo image | rw | `grafana` | không có | hồ sơ `observability` |
| `otel_data` | `otel-collector`: `/var/lib/otelcol/hcos` (đường dẫn **U**, P1-OBS-01) | rw | `otel-collector` | không có | hồ sơ `observability`; tệp JSON Lines của vết và log đã lấy mẫu, quay vòng theo tuổi và dung lượng (§11.4.4); không sao lưu (§10.2.1) |

Quy tắc: tên volume **không** mang tiền tố (Compose thêm `hcos_`); volume mới phải có hàng ở bảng này trước khi dùng (RUL-12); `vol_bak` do §10.2.4 và `otel_data` do §11.4.4 thêm; `vol_ds`, `vol_scn`, `vol_art` do tên và chế độ gắn chứ không do quyền UNIX giữ chiều ghi (một chủ ghi duy nhất, STD-67; ngoại lệ có tên duy nhất: job `restore` khi khôi phục, §4.14 kiểm 8); không gắn `vol_*` vào service không có hàng ở bảng trên.

| `configs` (tệp chỉ-đọc) | Nguồn trong repo | Gắn vào |
|---|---|---|
| cấu hình MySQL | `infra/db/mysql/` (một tệp `.cnf`, nội dung ở §5) | `mysql`: thư mục `conf.d` của image |
| tập lệnh khởi tạo MySQL | `infra/db/mysql/init/` | `mysql`: thư mục khởi tạo của image (chỉ chạy lần đầu; tạo người dùng đọc mật khẩu từ tệp bí mật, §5) |
| cấu hình MongoDB | `infra/db/mongo/` (`mongod.conf`) | `mongo`: `/etc/mongod.conf` |
| tập lệnh khởi tạo MongoDB | `infra/db/mongo/init/` | `mongo-init` |
| cấu hình Redis | `infra/db/redis/redis.conf` | `redis`: đường dẫn cấu hình của image |
| cấu hình quan sát | `infra/observability/{otel,prometheus,grafana}/` | service tương ứng |
| cấu hình `edge` | `infra/compose/edge/` | `edge` |
| cấu hình sao lưu | `infra/backup/backup.yaml` | `backup`, `restore`: `/etc/backup/backup.yaml` |

| Service | tmpfs (khi root FS chỉ-đọc) | Cỡ |
|---|---|---|
| `svc-api`, `svc-ingest` | `/tmp` (`noexec`, `nosuid`) | 64 MiB |
| `svc-sim`, `svc-cortex` | `/tmp` (`noexec`, `nosuid`); ghi artifact dùng tên tạm **cùng thư mục** rồi đổi tên nguyên tử (STD-67), không qua `/tmp` | 256 MiB |
| `web`, `ops-console` | `/tmp`; thư mục cache của Next.js (đường dẫn theo Dockerfile, **U**, P1-UI-01) | 64 MiB; 128 MiB |
| `mysql` | `/tmp`, thư mục socket của `mysqld` | 64 MiB; 16 MiB |
| `mongo` | `/tmp`; `/data/configdb` (thay cho volume ẩn danh do image khai) | 64 MiB; 16 MiB |
| `redis` | `/tmp` | 16 MiB |
| ba job | `/tmp` | 64 MiB |
| `backup`, `restore` | `/tmp` (`noexec`, `nosuid`); tệp nhịp `/tmp/backup.hb`; mục lớn được chép tạm **cùng thư mục** trong `vol_bak` rồi đổi tên (§10.2.3), không qua `/tmp` | 64 MiB |
| `otel-collector`, `prometheus`, `grafana`, `edge` | `/tmp` (cộng thư mục dữ liệu ở bảng volume) | 64 MiB |

### 4.7 Biến môi trường và bí mật theo service

Mỗi service **chỉ** nhận nhóm biến mình dùng (ô ✓); mô-đun cấu hình của service từ chối biến lạ thuộc nhóm `HCOS_*` mà nó không khai (giảm bề mặt cấu hình). Giá trị theo môi trường lấy từ §3.

| Nhóm biến | `web`, `ops-console` | `svc-api` | `svc-ingest` | `svc-sim` | `svc-cortex` | job `migrate-*` | `mongo-init` | `backup` | `restore` |
|---|---|---|---|---|---|---|---|---|---|
| chung §3.3 (`HCOS_ENV`, `HCOS_LOG_LEVEL`, `HCOS_CODE_SHA`, `HCOS_IMAGE_DIGEST`, `HCOS_SHUTDOWN_GRACE_S`, `HCOS_OTEL_*`) | ✓ | ✓ | ✓ | ✓ | ✓ | `HCOS_ENV`, `HCOS_LOG_LEVEL` | `HCOS_ENV` | `HCOS_ENV`, `HCOS_LOG_LEVEL` | `HCOS_ENV`, `HCOS_LOG_LEVEL` |
| Redis §3.4 | | ✓ | ✓ | ✓ | ✓ | | | | |
| MySQL §3.4 (chạy thường) | | ✓ | ✓ | | | | | `HCOS_MYSQL_HOST`, `HCOS_MYSQL_PORT` (tài khoản `backup`) | `HCOS_MYSQL_HOST`, `HCOS_MYSQL_PORT` (tài khoản `restore`) |
| MySQL §3.4 (`*_MIGRATE_*`) | | | | | | ✓ (tài khoản DDL của lược đồ tương ứng) | | | |
| MongoDB §3.4 | | ✓ | ✓ | ✓ | ✓ | | tài khoản gốc | `HCOS_MONGO_HOSTS`, `HCOS_MONGO_REPLICA_SET`, `HCOS_MONGO_DATABASE`, `HCOS_MONGO_AUTH_SOURCE` (tài khoản `backup`) | như `backup` (tài khoản `restore`) |
| `HCOS_API_*`, `HCOS_USER_JWT_*`, `HCOS_ARGON2_*`, `HCOS_AUTH_*`, `HCOS_RL_*` | | ✓ | | | | | | | |
| `HCOS_SVC_JWT_*` | | ký và tin cậy | tin cậy | ký và tin cậy | tin cậy | | | | |
| `HCOS_ING_*` | | | ✓ | | | | | | |
| `HCOS_SIM_*` | | | | ✓ | | | | | |
| `HCOS_CRT_*` | | | | | ✓ | | | | |
| `HCOS_BUS_*` | | ✓ | ✓ | ✓ | ✓ | | | | |
| `HCOS_RETENTION_*` | | ✓ | ✓ | ✓ | | | | `HCOS_RETENTION_BACKUP_*` | |
| `HCOS_PUBLIC_*`, `HCOS_WEB_*`, `HCOS_OPS_*` | ✓ (phần của mình) | | | | | | | | |
| biến bên thứ ba §3.10 | `NODE_ENV`, `TZ`, `NEXT_TELEMETRY_DISABLED`, `OTEL_*` | `NODE_ENV`, `TZ`, `OTEL_*` | `NODE_ENV`, `TZ`, `OTEL_*` | `TZ`, `PYTHON*`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `OTEL_*` | `TZ`, `PYTHON*`, `OTEL_*` | `NODE_ENV`, `TZ`, `CHECKPOINT_DISABLE` | – | `TZ` | `TZ` |

Phân chia quét lưu giữ (§10.5.1): bộ quét trung tâm nằm trong `svc-api` (bảng `hcos_core`, dữ liệu Mongo của run; yêu cầu `svc-sim` xóa artifact bằng lệnh `purge`); `svc-ingest` quét miền riêng (`vol_ds/raw`, `vol_ds/interim`, `obs_*`, `geo_features`, bảng `hcos_ingest`); `svc-sim` **chỉ** xóa theo lệnh `purge` và dọn tệp tạm của chính nó; `backup` chỉ xóa bộ sao lưu hết hạn trong `vol_bak` (§10.2.3).

| Service | Tệp bí mật được gắn (đường dẫn `/run/secrets/<tên>`; tên ở §3.12) |
|---|---|
| `web`, `ops-console` | không có |
| `svc-api` | `mysql_core_password`, `mongo_api_password`, `redis_api_password`, `user_jwt_signing_key`, `svc_jwt_key_api`, `svc_jwt_pub_api` (nguồn công bố của chính mình, để phục vụ JWKS nội bộ nếu cần), `api_bootstrap_admin_password` (chỉ lần đầu) |
| `svc-ingest` | `mysql_ingest_password`, `mongo_ingest_password`, `redis_ingest_password`, `svc_jwt_pub_api`, các tệp `ing_token_<source_id>` |
| `svc-sim` | `mongo_sim_password`, `redis_sim_password`, `svc_jwt_key_sim`, `svc_jwt_pub_api` |
| `svc-cortex` | `mongo_cortex_password`, `redis_cortex_password`, `svc_jwt_pub_api`, `svc_jwt_pub_sim`, `crt_llm_api_key` (nếu có) |
| `mysql` | `mysql_root_password`; sáu mật khẩu người dùng (`core`, `core_migrate`, `ingest`, `ingest_migrate`, `backup`, `restore`) **chỉ để** tập lệnh khởi tạo tạo người dùng (§5) |
| `mongo` | `mongo_root_username`, `mongo_root_password`, `mongo_keyfile` |
| `mongo-init` | `mongo_root_username`, `mongo_root_password`, `mongo_api_password`, `mongo_sim_password`, `mongo_ingest_password`, `mongo_cortex_password`, `mongo_backup_password`, `mongo_restore_password` |
| `redis` | `redis_acl` (tệp ACL: băm SHA-256 của mật khẩu, không có mật khẩu rõ), `redis_probe_password` (chỉ để healthcheck) |
| `migrate-core`, `migrate-ingest` | `mysql_core_migrate_password`, `mysql_ingest_migrate_password` (mỗi job một tệp) |
| `backup` | `mysql_backup_password`, `mongo_backup_password` |
| `restore` | `mysql_restore_password`, `mongo_restore_password` (chỉ khi chạy job) |
| `grafana` | `grafana_admin_password` |
| `edge` | `edge_tls_cert`, `edge_tls_key` (do người vận hành cấp; xoay vòng theo chu kỳ của chứng chỉ) |

Quy tắc: không có bí mật nào nằm trong khóa `environment` (chỉ biến `_FILE` trỏ tới tệp); mỗi biến `_FILE` trong container phải có tệp tương ứng được gắn **cho đúng service đó**; `infra-lint` kiểm cả hai chiều. Tệp bí mật nguồn nằm trong `HCOS_SECRETS_DIR` (§4.2).

### 4.8 Sức khỏe, thứ tự khởi động và đóng êm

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
| `redis` | `redis-cli ping` bằng tài khoản `probe` chỉ có lệnh `PING` (§7); mật khẩu lấy từ `/run/secrets/redis_probe_password` qua biến môi trường `REDISCLI_AUTH` của chính tiến trình kiểm tra (**T**), **không** đặt trên dòng lệnh | trả `PONG` |
| `backup` | kiểm tuổi tệp nhịp `/tmp/backup.hb` (§10.2.2 hàng 12) | tiến trình lập lịch còn chạy; **không** phản ánh kết quả của bộ sao lưu; `restore` là job như ba job còn lại nên không có thăm dò |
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
| `backup` | 60 s | hoàn tất bước hiện tại, để lại `*.partial` (§10.2.3) |
| `restore` | 30 s | dừng ở ranh giới bước, ghi trạng thái, không tự hoàn tác (§10.2.5) |
| `otel-collector`, `prometheus`, `grafana`, `edge` | 30 s | – |

Compose dừng theo thứ tự ngược của `depends_on` (giao diện trước, CSDL sau cùng). Chính sách `restart`: `no` ở `dev`, `test`, `ci` và với mọi job; `unless-stopped` ở `prod-like`. Vòng khởi động lại quá 3 lần trong 5 phút phải kích hoạt cảnh báo (§11).

### 4.9 Cứng hóa container

| # | Quy tắc (STD-82; RUL-35) | Giá trị | Ngoại lệ được phép | Kiểm chứng |
|---|---|---|---|---|
| 1 | không đặc quyền | `privileged` không bao giờ bật | không có | TST-SEC-09 |
| 2 | bỏ capability | `cap_drop` toàn bộ (`ALL`) | image CSDL **chỉ khi** không chạy được bằng `user` không-root: thêm tối thiểu `CHOWN`, `SETGID`, `SETUID` (**T**: entrypoint dùng `chown` và đổi người dùng), ghi EV; **không** thêm capability khác nếu chưa có ADR | TST-SEC-09; `infra-lint` |
| 3 | chặn leo thang | `no-new-privileges` bật ở mọi service | không có | TST-SEC-09 |
| 4 | người dùng | số UID:GID cố định, không root (§4.3) | job `mongo-init` dùng người dùng của image | `infra-lint` |
| 5 | root FS chỉ-đọc | bật ở mọi service ứng dụng ở `test`, `ci`, `prod-like`; nơi cần ghi dùng tmpfs hoặc volume (§4.6) | `dev` (nạp nóng cần ghi); CSDL nếu image không chạy được ở chế độ này (ghi EV) | TST-SEC-09 |
| 6 | không `docker.sock`, không thiết bị máy chủ | cấm khóa `devices`; cấm gắn `/var/run/docker.sock` | không có | `infra-lint` |
| 7 | trần tiến trình | `pids_limit` 512 (ứng dụng) và 1024 (CSDL) (**U**) | – | `infra-lint` |
| 8 | giới hạn mở tệp | `ulimits.nofile` 65536 cho `mongo` và `redis` (**U**, khuyến nghị của nhà phát hành, **T**) | – | `infra-lint` |
| 9 | bộ nhớ và CPU | `mem_limit`, `cpus` (§4.10); `memswap_limit` bằng `mem_limit` (không dùng swap) | – | `infra-lint` |
| 10 | hồ sơ seccomp và AppArmor mặc định | giữ nguyên, cấm `unconfined` | không có | `infra-lint` |
| 11 | nhật ký | trình điều khiển `json-file` với `max-size` 10 MiB và `max-file` 5 (**U**) để không đầy đĩa | – | `infra-lint` |
| 12 | thăm dò không lộ bí mật | không có mật khẩu trên dòng lệnh `healthcheck` | không có | `secret-scan` |
| 13 | không bí mật trong cấu hình | khóa `environment` chỉ chứa biến cấu hình không nhạy cảm và biến `_FILE` | không có | `secret-scan`; TST-SEC-05 |

### 4.10 Tài nguyên khởi điểm

Bảng dưới là **khởi điểm thiết kế (U)**; bảng ngân sách có thẩm quyền do [13] giữ sau khi đo (RUL-63; BM-SIM-01…04). Giới hạn là **trần** chứ không phải mức đặt trước; tổng trần có thể vượt RAM vật lý của máy tham chiếu (P0-DEV-02 sẽ chốt cỡ).

| Service | `mem_limit` (MiB) | `cpus` | Ghi chú |
|---|---|---|---|
| `mysql` | 1024 | 1.0 | bộ đệm InnoDB đặt ở §5 |
| `mongo` | 2048 | 1.5 | bộ đệm WiredTiger đặt ở §6 |
| `redis` | 1024 | 0.5 | `maxmemory` 640 MiB đặt ở §7.2 (ngân sách §7.4), nhỏ hơn trần container để chừa chỗ cho nhân bản trang khi viết lại AOF |
| `svc-api`, `svc-ingest` | 1024 | 1.0 | mỗi service |
| `svc-sim` | `HCOS_SIM_WORKERS_MAX_COUNT` × `HCOS_SIM_WORKER_RAM_LIMIT_MIB` + 512 | `HCOS_SIM_WORKERS_MAX_COUNT` + 1 | công thức: mỗi worker một lõi và trần 4096 MiB (E-SIM-007), cộng controller; `dev` (1 worker) 4608 MiB và 2.0 lõi; `prod-like` (2 worker) 8704 MiB và 3.0 lõi; 4 worker (REQ-N-16) 16896 MiB và 5.0 lõi (**C**) |
| `svc-cortex` | 2048 | 1.0 | từ P7-AI-01 |
| `web`, `ops-console` | 512 | 0.5 | mỗi service |
| `otel-collector`, `grafana` | 256 | 0.5 | mỗi service |
| `prometheus` | 512 | 0.5 | |
| `edge` | 128 | 0.25 | |
| `backup` | 512 | 1.0 | chạy liên tục ở `prod-like`; đỉnh bộ nhớ khi nén và dump đồng thời là **U** (đo ở P9-DEV-01) |
| `restore` | 1024 | 2.0 | job một lần; không tính vào tổng |
| ba job | 256 | 0.5 | mỗi job; chạy ngắn, không tính vào tổng |

| Tổng trần (**C**, số học từ bảng trên; chưa tính job) | RAM | CPU |
|---|---|---|
| `dev` lõi (1 worker) | 11776 MiB (11.5 GiB) | 8.0 |
| `dev` lõi cộng `svc-cortex` và `observability` | 14848 MiB (14.5 GiB) | 10.5 |
| `prod-like` lõi (2 worker) | 15872 MiB (15.5 GiB) | 9.0 |
| `prod-like` lõi cộng `svc-cortex`, `observability`, `edge` | 19072 MiB (18.6 GiB) | 11.75 |
| `prod-like` lõi cộng `backup` | 16384 MiB (16.0 GiB) | 10.0 |
| `prod-like` lõi cộng `svc-cortex`, `observability`, `edge`, `backup` | 19584 MiB (19.1 GiB) | 12.75 |

Ràng buộc nhất quán: `infra-lint` tính lại `mem_limit` và `cpus` của `svc-sim` từ hai biến ở §3.7 và báo đỏ nếu lệch; số worker thực dùng là `min(số lõi − 1, HCOS_SIM_WORKERS_MAX_COUNT)` (ADR-042), nên `cpus` của `svc-sim` luôn ≥ số worker cộng 1.

### 4.11 Hồ sơ `edge`, `observability` và `legacy`

**`edge`** (đề xuất mới, ghi ở §13): reverse proxy chấm dứt TLS ngay trong Compose để cookie `Secure` và WebSocket `wss` chạy được ở `prod-like`. Sản phẩm cụ thể là **U** (ứng viên: Caddy, nginx, Traefik; chọn ở P1-DEV-01 kèm EV), nhưng phải thỏa các yêu cầu:

| # | Yêu cầu | Giá trị |
|---|---|---|
| 1 | TLS | tối thiểu TLS 1.2, ưu tiên 1.3; chứng chỉ và khóa từ secret `edge_tls_cert`, `edge_tls_key`; HTTP chỉ để chuyển hướng 301 sang HTTPS |
| 2 | định tuyến theo tên miền | ba tên miền **cùng miền đăng ký** để `SameSite=Strict` hoạt động: một cho `web`, một cho `ops-console`, một cho `svc-api` (đường dẫn `/api/**` và `/ws`); tên miền cụ thể do người vận hành đặt và khớp `HCOS_API_PUBLIC_ORIGINS` |
| 3 | WebSocket | cho phép nâng cấp giao thức; thời gian nhàn rỗi tối thiểu 60 s (lớn hơn chu kỳ ping 30 s của `HCOS_API_WS_PING_INTERVAL_S`) |
| 4 | giới hạn | thân yêu cầu tối đa bằng `HCOS_API_BODY_LIMIT_BYTES` (2 MiB) ở mọi đường dẫn; hạn chờ đọc tiêu đề và thân hữu hạn (**U**) |
| 5 | tiêu đề chuyển tiếp | xóa mọi `X-Forwarded-*` đến từ bên ngoài, tự đặt đúng một tầng; khớp `HCOS_API_TRUST_PROXY_COUNT` = 1 |
| 6 | điểm cuối nội bộ | không chuyển tiếp tới cổng quản trị (đã không nằm ở `net_front` công bố) |
| 7 | tiêu đề bảo mật | HSTS và các tiêu đề ở §8 do **ứng dụng** đặt; `edge` **không** ghi đè nội dung chúng (một nguồn sự thật) |
| 8 | nhật ký | không ghi thân yêu cầu, không ghi tiêu đề `Authorization`, `Cookie`, `X-CSRF-Token` |

**`observability`**: `otel-collector` nhận OTLP/HTTP cổng 4318 từ mọi service (X18); `prometheus` thu `/metrics` ở cổng quản trị mỗi 15 s (**U**) của sáu service ứng dụng; `grafana` đọc `prometheus`. Cấu hình chi tiết ở §11. Hồ sơ này tắt thì service ứng dụng vẫn chạy: xuất OTLP lỗi **không** làm hỏng yêu cầu, chỉ bỏ dữ liệu quan sát và tăng bộ đếm nội bộ.

**`legacy`**: ràng buộc ở bảng §4.3; không có ở `prod-like`; TST-INT-10 phải chạy cả với hồ sơ này (P1-DEV-02).

### 4.12 Dockerfile và dựng image

| Hạng mục | Quy định (STD-81; STD-86) |
|---|---|
| Tầng (stage) | dịch vụ Node: `deps` (cài theo lockfile) → `build` → `runtime` (chỉ sản phẩm dựng và phụ thuộc chạy) · `migrate` (thêm công cụ migration, chỉ cho `svc-api`, `svc-ingest`) · `dev` (công cụ nạp nóng, chỉ `dev`). Dịch vụ Python: `deps` → `runtime` · `dev`. Tầng `runtime` **không** có công cụ dựng, trình quản lý gói hay shell không cần thiết |
| Image nền | Node 24.x và Python 3.14.x bản `slim` (glibc, §1.1 mục 5), thẻ **và** digest; digest ghi ở P0-DEV-01 |
| Image sao lưu | dựng từ `infra/backup/Dockerfile` (hạng mục P9-DEV-01), dùng chung cho `backup` và `restore`; một tầng `runtime`; image nền thẻ **và** digest (**U**); cài MySQL client, MongoDB Database Tools, `redis-cli`, `redis-check-rdb`, `zstd` theo phiên bản pin ở §1.2 hàng 14; người dùng 10001:10001; không có trình quản lý gói ở thời gian chạy; các hàng còn lại của bảng này vẫn áp dụng |
| Cài phụ thuộc | JavaScript: cài theo lockfile ở chế độ khóa, **tắt** script cài đặt, chỉ chạy lại script của gói trong danh sách cho phép (§12); Python: cài theo `uv.lock` ở chế độ khóa, không nhóm `dev` ở `runtime`; không cài gói không pin (STD-81) |
| Người dùng | tạo UID:GID 10001:10001 trong image; `runtime` chạy bằng người dùng này; thư mục làm việc thuộc người dùng này nhưng chỉ-đọc ở thời gian chạy |
| Nhãn OCI | `org.opencontainers.image.revision` = `HCOS_CODE_SHA`; `.source` = địa chỉ kho; `.title` = tên service; không nhãn chứa dữ liệu nhạy cảm |
| Tham số dựng (`build args`) | chỉ `HCOS_CODE_SHA`; **cấm** truyền bí mật bằng tham số dựng hay biến môi trường lúc dựng; khi cần bí mật lúc dựng dùng cơ chế mount bí mật của trình dựng (**U**), không để lại trong layer |
| `.dockerignore` | loại `.git`, `.env*`, `.secrets`, `data/raw`, `data/interim`, `node_modules`, tệp kiểm thử, `legacy/`, tài liệu |
| Khai báo `VOLUME` | không trong Dockerfile của dự án (vùng ghi khai ở Compose, §4.6) |
| Bộ nhớ đệm dựng | khóa theo băm lockfile (STD-89) |
| Kèm theo mỗi image phát hành | SBOM theo định dạng ở §1.6 và §12; digest được ghi vào manifest run (`HCOS_IMAGE_DIGEST`, STD-90) |

### 4.13 Khác biệt Compose giữa bốn môi trường

Tệp `envs/<môi trường>.yaml` chỉ được đổi các hạng mục sau (danh sách trắng; đổi khóa khác ⇒ `infra-lint` đỏ):

| Hạng mục | `dev` | `test` | `ci` | `prod-like` |
|---|---|---|---|---|
| nguồn image ứng dụng | `build`, tầng `dev` | `build`, tầng `runtime` | `build`, tầng `runtime` | `image` từ §4.2 |
| root FS chỉ-đọc | không | có | có | có |
| nạp nóng | Compose Watch (bảng dưới) | không | không | không |
| cổng công bố | §4.5 | không | không | §4.5 |
| `internal` của mạng | §4.4 | §4.4 | §4.4 | §4.4 |
| lưu trữ CSDL và volume dữ liệu | volume bền | tmpfs, tạo mới mỗi suite | tmpfs, tạo mới mỗi suite | volume bền |
| nguồn bí mật | `./.secrets` sinh cục bộ | tệp tạm sinh lúc chạy | do CI cấp | `HCOS_SECRETS_DIR` do R-HUM cấp |
| `restart` | `no` | `no` | `no` | `unless-stopped` |
| hồ sơ mặc định bật thêm | không (bật `backup` khi diễn tập) | không | không (bật `observability` khi chạy benchmark; `backup` và `restore` khi diễn tập khôi phục) | `observability`, `backup` |
| `mem_limit`, `cpus` | §4.10 | §4.10 | §4.10 | §4.10 |

**Nạp nóng ở `dev`** (Compose Watch thay cho bind-mount, để không vi phạm STD-82; **T**: cần Compose đủ mới, kiểm ở P0-DEV-01):

| Quy tắc theo dõi | Phạm vi | Hành động |
|---|---|---|
| mã nguồn Node và Next.js | `src/**`, `app/**` của từng service (đường dẫn đúng theo workspace, §2) | đồng bộ vào container; tiến trình tự nạp lại hoặc khởi động lại |
| mã nguồn Python | `controller/**`, `sim/**`, `cortex/**` | đồng bộ và khởi động lại tiến trình |
| khóa phụ thuộc và Dockerfile | `package-lock.json`, `uv.lock`, `Dockerfile*`, lược đồ Prisma | dựng lại image |
| hợp đồng sinh mã | `packages/contracts/**` | chạy `gen:contracts` rồi đồng bộ mã sinh |

### 4.14 Kiểm chứng

Cổng `infra-lint` (nhóm của `style-gate`, §12) chạy với **mỗi** tổ hợp môi trường và hồ sơ (`default`, `+observability`, `+legacy`, `+edge`, `+backup`, `+restore`) trên cấu hình đã ghép:

| # | Kiểm | Đỏ khi |
|---|---|---|
| 1 | cấu hình hợp lệ và đã ghép đúng thứ tự | `config` lỗi; khóa ngoài danh sách trắng của §4.13 bị `envs/*.yaml` đổi |
| 2 | pin image | image bên thứ ba thiếu thẻ hoặc digest; `prod-like` thiếu biến §4.2 |
| 3 | cứng hóa | thiếu bất kỳ hạng mục nào của §4.9 (không ngoại lệ ghi sẵn); có `privileged`, `docker.sock`, thư mục máy chủ, `container_name`, `network_mode: host` |
| 4 | tài nguyên | thiếu `mem_limit` hoặc `cpus`; `svc-sim` lệch công thức §4.10 |
| 5 | sức khỏe và thứ tự | thiếu `healthcheck`; có `service_started`; đồ thị khác §4.8 |
| 6 | mạng | CSDL ở `net_front`; thành viên lệch §4.4; sai cờ `internal` theo môi trường |
| 7 | cổng | cổng công bố lệch §4.5; ở `dev` có địa chỉ khác loopback; cổng quản trị bị công bố |
| 8 | volume | chiều ghi lệch §4.6; volume ẩn danh; service ghi vào volume không phải chủ ghi; ngoại lệ có tên duy nhất: job `restore` ghi `vol_ds`, `vol_scn`, `vol_art` và chỉ khi hồ sơ `restore` bật, hồ sơ này không có trong danh sách mặc định của môi trường nào |
| 9 | biến và bí mật | `svc-sim` thiếu `PYTHONHASHSEED`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS`, `OPENBLAS_NUM_THREADS` (STD-27, STD-55); biến `HCOS_*` ngoài §3 và §4.2; bí mật trong `environment`; tệp bí mật gắn thừa hoặc thiếu so với §4.7 |

| # | Kiểm thử | Nội dung |
|---|---|---|
| 1 | TST-INT-10 | từ trạng thái sạch, một lệnh `compose:up` đưa mọi service lên *healthy* trong hạn G0 ở mỗi hồ sơ (kể cả `legacy`) |
| 2 | TST-SEC-09 | kiểm cứng hóa trên container **đang chạy** (không chỉ trên tệp): người dùng, capability, `no-new-privileges`, root FS, không `docker.sock` |
| 3 | TST-INT-11 | tiêm lỗi: dừng `redis`, `mongo`, `mysql`, `svc-ingest`, `svc-sim` lần lượt và kiểm hành vi suy giảm có kiểm soát đã ghi ở [01 §11.3] cùng trạng thái `readyz` |
| 4 | TST-SEC-05; TST-SEC-06 | không bí mật trong `compose config`, image, layer và log |
| 5 | (chưa có mã; §13.5) | hồ sơ `backup`: service lên *healthy*, bộ đầy đủ đầu tiên có `verify.json` đạt; `restore plan` chạy được trên hệ trống; job `restore` từ chối chạy khi service ứng dụng còn trả lời (§10.6) |

---

## 5. MySQL

Mục này chốt **toàn bộ cấu hình MySQL** đủ để dựng từ máy trống: cấu hình `mysqld`, tài khoản và quyền, quy ước kiểu và khóa, **từng bảng** của hai lược đồ `hcos_core` và `hcos_ingest`, giao dịch, cô lập, khóa, migration và kiểm chứng. Nguồn: [01 §6.4] (ai sở hữu lược đồ nào), STD-61…65, [PLAN] P1-DB-01 và P1-DB-04. Nhãn: giá trị **do tài liệu này đặt ra** là **U** (điểm khởi đầu, chốt bằng đo ở BM-DB-01 và P1-DB-01); phần lấy từ [01], [PLAN], [CODING_STANDARDS] giữ nguyên chính sách đã chốt ở đó.

### 5.1 Nguyên tắc

| # | Nguyên tắc | Nội dung bắt buộc | Căn cứ | Kiểm chứng |
|---|---|---|---|---|
| 1 | Một instance, hai lược đồ, hai chủ | `hcos_core` thuộc `svc-api` (Prisma 7.10.x + `@prisma/adapter-mariadb`); `hcos_ingest` thuộc `svc-ingest` (Sequelize 6.37.x + mysql2). Không khóa ngoại chéo lược đồ; không truy vấn chéo lược đồ; `svc-sim` và `svc-cortex` **không bao giờ** nối MySQL | [01 §6.4]; ADR-038; STD-61 | `owner-check`; TST-INT-02 |
| 2 | Hai tài khoản mỗi lược đồ | tài khoản **DML** cho service chạy thường; tài khoản **DDL** (`*_migrate`) chỉ dành cho job `migrate-core`, `migrate-ingest` (§5.3, §3.4) | STD-61; [03 §3.4] | TST-SEC-01 |
| 3 | Thời gian là UTC, độ chính xác mili-giây | mọi cột thời điểm kiểu `DATETIME(3)`, hậu tố `_at`, ghi giờ UTC; `default_time_zone` của máy chủ là `+00:00` | STD-17; STD-63 | TST-CON-06 |
| 4 | Định danh mờ | bản ghi quan hệ dùng **UUID v7** viết thường dạng 36 ký tự; `runs`, `datasets`, sự kiện và `audit_log` dùng **ULID** 26 ký tự; băm SHA-256 là 64 ký tự thập lục phân viết thường | STD-22 | TST-CON-01 |
| 5 | Không ENUM, không kiểu mờ | miền giá trị nhỏ dùng `VARCHAR` cộng ràng buộc `CHECK` (đổi miền = migration thêm giá trị, không đổi kiểu cột) | STD-63 | TST-CON-06 |
| 6 | Khóa lạc quan | bảng có trạng thái đổi được mang cột `row_version`; cập nhật có điều kiện `row_version` khớp, không khớp ⇒ E-API-003 | [01 §8.1]; STD-64 | TST-INT-01 |
| 7 | Chỉ ghi rồi phát | thay đổi trạng thái và sự kiện phát đi cùng **một** giao dịch qua bảng `outbox_events` (§7.8); không giao dịch hai pha MySQL–Redis | STD-65 | TST-INT-11 |
| 8 | Nhật ký chỉ thêm | `audit_log` chỉ `INSERT` và `SELECT`; xóa chỉ qua bộ quét lưu giữ (§10); không `UPDATE` | STD-79; RUL-33 | TST-SEC-01 |
| 9 | Dữ liệu cá nhân tối thiểu | chỉ `email`, `display_name`, băm mật khẩu; xóa tài khoản = ẩn danh hóa (§5.5 mục `users`), không xóa hàng vì `audit_log` tham chiếu | [01 §11.2]; REQ-N-07 | TST-SEC-06 |

### 5.2 Cấu hình `mysqld` (tệp `.cnf` duy nhất ở `infra/db/mysql/`)

| # | Tham số | `dev`, `test`, `ci` | `prod-like` | Lý do | Nhãn |
|---|---|---|---|---|---|
| 1 | `character_set_server` | `utf8mb4` | `utf8mb4` | tiếng Việt và ký tự mở rộng | **T** |
| 2 | `collation_server` | `utf8mb4_0900_ai_ci` | `utf8mb4_0900_ai_ci` | mặc định của MySQL 8.4; cột cần so sánh nhị phân khai tường minh (§5.4) | **T** |
| 3 | `default_time_zone` | `+00:00` | `+00:00` | UTC mọi nơi (STD-17) | **T** |
| 4 | `sql_mode` | `STRICT_ALL_TABLES,ONLY_FULL_GROUP_BY,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION` | như `dev` | chặn dữ liệu bị cắt ngầm; ngày `0000-00-00` bị từ chối nhờ `STRICT_ALL_TABLES` và cột `NOT NULL` | **U**; VERIFY-BEFORE-USE |
| 5 | `transaction_isolation` | `REPEATABLE-READ` | `REPEATABLE-READ` | mặc định InnoDB; ngoại lệ ở §5.8 | **T** |
| 6 | `innodb_buffer_pool_size` | 256 MiB | 512 MiB | khoảng 50 % trần `mem_limit` 1024 MiB của `mysql` ([03 §4.10]) | **U** |
| 7 | `max_connections` | 100 | 100 | tổng trần pool ≤ 2 × `HCOS_MYSQL_POOL_MAX_COUNT` (20) + job + quản trị | **U** |
| 8 | `max_allowed_packet` | 16 MiB | 16 MiB | JSON kịch bản ≤ 1 MiB (`HCOS_API_SCENARIO_MAX_BYTES`), có dư cho lô | **U** |
| 9 | `innodb_flush_log_at_trx_commit` | 1 | 1 | bền từng giao dịch (dữ liệu quan hệ nhỏ, không phải chuỗi thời gian) | **T** |
| 10 | `sync_binlog` | 0 (tắt nhật ký nhị phân) | 1 | `prod-like` bật nhật ký nhị phân để khôi phục theo thời điểm (§10) | **U** |
| 11 | `log_bin` | tắt | bật; `binlog_expire_logs_seconds` = 604800 (7 ngày) | hỗ trợ RPO ở §10 | **U** |
| 12 | `innodb_lock_wait_timeout` | 5 s | 5 s | nhỏ hơn `HCOS_MYSQL_QUERY_TIMEOUT_MS` (10000 ms) để lỗi khóa xuất hiện trước timeout truy vấn | **U** |
| 13 | `wait_timeout`, `interactive_timeout` | 600 s | 600 s | dọn kết nối treo; pool phải kiểm tra kết nối trước khi dùng | **U** |
| 14 | `skip_name_resolve` | bật | bật | tài khoản dùng host `%` trong mạng `net_data` nội bộ (§4.4); tránh phân giải DNS | **T** |
| 15 | `local_infile` | `OFF` | `OFF` | chặn đọc tệp qua kết nối | **T** |
| 16 | `secure_file_priv` | `NULL` | `NULL` | tắt nhập xuất tệp phía máy chủ | **T** |
| 17 | `authentication_policy` | `caching_sha2_password` | `caching_sha2_password` | `mysql_native_password` mặc định tắt ở 8.4; nếu client không có TLS thì cần `allowPublicKeyRetrieval` hoặc bật TLS (`HCOS_MYSQL_TLS_MODE=required`) | **U**; VERIFY-BEFORE-USE |
| 18 | `require_secure_transport` | `OFF` | `OFF`; `ON` khi `HCOS_MYSQL_TLS_MODE=required` | khớp [03 §3.4] | **U** |
| 19 | `event_scheduler` | `OFF` | `OFF` | việc định kỳ chạy ở ứng dụng (bộ quét lưu giữ, §10), không ở MySQL | **U** |
| 20 | `lower_case_table_names` | 0 | 0 | đặt lúc khởi tạo; mọi tên là `snake_case` chữ thường (STD-63) | **T** |
| 21 | `slow_query_log`, `long_query_time` | bật, 1 s | bật, 1 s | đầu vào cho MET-* về độ trễ truy vấn ([13]) | **U** |
| 22 | `performance_schema` | `ON` | `ON` | chẩn đoán | **T** |
| 23 | `gtid_mode` | `OFF` | `OFF` | một nút, không bản sao ở MVP | **U** |

### 5.3 Tài khoản và quyền

Tập lệnh khởi tạo ở `infra/db/mysql/init/` chạy **một lần** khi thư mục dữ liệu trống; đọc mật khẩu từ tệp bí mật ([03 §3.12]); **không** chứa mật khẩu rõ.

| # | Tài khoản | Lược đồ | Quyền | Dùng bởi | Bí mật |
|---|---|---|---|---|---|
| 1 | `root` | tất cả | toàn quyền; chỉ kết nối từ `localhost` | quản trị, khởi tạo | `mysql_root_password` |
| 2 | `core` | `hcos_core` | `SELECT`, `INSERT`, `UPDATE`, `DELETE` trên mọi bảng, **trừ** `audit_log`: chỉ `SELECT`, `INSERT`, `DELETE` (xóa qua bộ quét, §10) | `svc-api` | `mysql_core_password` |
| 3 | `core_migrate` | `hcos_core` | `CREATE`, `ALTER`, `DROP`, `INDEX`, `REFERENCES`, `SELECT`, `INSERT`, `UPDATE`, `DELETE` (cần cho bảng theo dõi migration); ở `dev` thêm `CREATE`, `DROP`, `REFERENCES`, `ALTER`, `INDEX`, `SELECT`, `INSERT`, `UPDATE`, `DELETE` trên `hcos_core_shadow` (cơ sở bóng của `prisma migrate dev`) | job `migrate-core` | `mysql_core_migrate_password` |
| 4 | `ingest` | `hcos_ingest` | `SELECT`, `INSERT`, `UPDATE`, `DELETE` | `svc-ingest` | `mysql_ingest_password` |
| 5 | `ingest_migrate` | `hcos_ingest` | như `core_migrate` (không cơ sở bóng) | job `migrate-ingest` | `mysql_ingest_migrate_password` |
| 6 | `backup` | tất cả hai lược đồ | `SELECT`, `SHOW VIEW`, `TRIGGER`, `RELOAD`, `REPLICATION CLIENT`, `REPLICATION SLAVE` (đọc nhật ký nhị phân từ xa); **không** `PROCESS` (dùng `--no-tablespaces`) | công cụ sao lưu (§10) | `mysql_backup_password` ([03 §3.12]) |
| 7 | `restore` | tất cả hai lược đồ | `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `CREATE`, `DROP`, `ALTER`, `INDEX`, `REFERENCES`, `CREATE VIEW`, `SHOW VIEW`, `TRIGGER`, `LOCK TABLES` trên `hcos_core.*` và `hcos_ingest.*`; toàn cục `REPLICATION_APPLIER`, `SESSION_VARIABLES_ADMIN` (phát lại nhật ký nhị phân, **U**); **không** `SUPER`, `FILE`, `GRANT OPTION` | job `restore` (§10.2.5 bước 3) | `mysql_restore_password` ([03 §3.12]) |

Quy tắc: không tài khoản nào có `GRANT OPTION`, `SUPER`, `FILE`, `SHUTDOWN`; kết nối ứng dụng **luôn** chọn lược đồ của mình ở chuỗi kết nối (§3.4). Thăm dò sức khỏe `mysqladmin ping` không cần tài khoản ([03 §4.8]). Tài khoản `restore` tồn tại thường trực nhưng bí mật `mysql_restore_password` **chỉ** được gắn vào job `restore` ([03 §4.7]), chạy bằng lệnh tường minh của người vận hành (§10.2.5); nếu bộ quyền toàn cục ở hàng 7 không đủ để phát lại nhật ký nhị phân (**U**, §13.5), người vận hành chạy bước 3 bằng tài khoản `root` **bên trong** container `mysql` (`root` chỉ nhận kết nối `localhost`) và ghi EV. **U**; VERIFY-BEFORE-USE (kiểm quyền tối thiểu bằng TST-SEC-01 và bộ test migration ở P1-DB-01).

### 5.4 Quy ước kiểu và cột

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

### 5.5 Lược đồ `hcos_core`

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
| `password_hash` | `VARCHAR(255)` | có | – | chuỗi PHC của Argon2id (§8.4); `NULL` sau ẩn danh hóa |
| `role` | `VARCHAR(16)` | không | `viewer` | `CHECK` ∈ `viewer`, `analyst`, `planner`, `admin` ([01 §8.4]) |
| `is_active` | `TINYINT(1)` | không | 1 | 0 ⇒ không đăng nhập được |
| `last_login_at` | `DATETIME(3)` | có | – | |
| `created_at`, `updated_at` | `DATETIME(3)` | không | – | |
| `deleted_at` | `DATETIME(3)` | có | – | ẩn danh hóa: `email` đổi thành `deleted-<id>@invalid`, `display_name` và `password_hash` về `NULL`, `is_active` = 0 |
| `row_version` | `INT UNSIGNED` | không | 1 | |

Chỉ mục: `ux_users__email_norm`. Bộ đếm sai mật khẩu và khóa mềm **không** nằm ở MySQL mà ở Redis (§8.5).

**Bảng `refresh_token_families`** (một họ = một phiên đăng nhập)

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `id` | `CHAR(36)` | không | khóa chính; có mặt trong claim `fam` của access token |
| `user_id` | `CHAR(36)` | không | `fk_refresh_token_families__users`; chỉ mục `ix_refresh_token_families__user_id` |
| `created_at`, `last_rotated_at` | `DATETIME(3)` | không | |
| `expires_at` | `DATETIME(3)` | không | trần tuyệt đối của họ = `created_at` + 2 592 000 s (30 ngày, **U**; biến đề xuất `HCOS_USER_JWT_FAMILY_MAX_TTL_S`, §13) |
| `revoked_at` | `DATETIME(3)` | có | |
| `revoked_reason` | `VARCHAR(24)` | có | `CHECK` ∈ `logout`, `reuse_detected`, `admin`, `password_change`, `expired` |

**Bảng `refresh_tokens`** (chỉ lưu băm; token thật là chuỗi mờ 256 bit, §8.1)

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
| `is_pinned` | `TINYINT(1)` | không | ghim: không bị xóa theo lưu giữ (§10) |
| `created_at`, `queued_at`, `started_at`, `finished_at` | `DATETIME(3)` | không / có | |
| `row_version` | `INT UNSIGNED` | không | |

Tiến độ theo thời gian thực **không** ghi vào bảng này (kênh `hcos:rt:<run_id>`, §7.10); consumer `api-run-state` chỉ cập nhật khi vòng đời đổi trạng thái hoặc có checkpoint mới.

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

**Bảng `outbox_events`** (§7.8)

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

**Bảng `consumed_events`** (consumer ghi cùng giao dịch với tác dụng phụ; §7.9)

| Cột | Kiểu | Null | Ghi chú |
|---|---|---|---|
| `consumer` | `VARCHAR(32)` | không | tên nhóm tiêu thụ, ví dụ `api-run-state` |
| `idempotency_key` | `VARCHAR(128)` | không | khóa chính là cặp (`consumer`, `idempotency_key`) |
| `consumed_at` | `DATETIME(3)` | không | `ix_consumed_events__consumed_at` cho bộ quét (giữ `HCOS_BUS_IDEM_TTL_S`) |

### 5.6 Lược đồ `hcos_ingest`

| Bảng | Cột (kiểu · ghi chú) | Khóa và chỉ mục |
|---|---|---|
| `source_licences` | `id` `CHAR(36)`; `spdx` `VARCHAR(64)`; `name` `VARCHAR(120)`; `status` `VARCHAR(12)` `CHECK` ∈ `approved`, `restricted`, `blocked`, `unknown`; `allows_redistribution`, `allows_commercial`, `requires_attribution` `TINYINT(1)`; `attribution_text` `VARCHAR(500)`; `reviewed_by` `VARCHAR(80)`; `reviewed_at` `DATETIME(3)`; `created_at` | PK `id`; `ux_source_licences__spdx` |
| `sources` | `id` `CHAR(36)`; `slug` `VARCHAR(64)`; `kind` `VARCHAR(32)`; `base_url` `VARCHAR(500)`; `allowed_hosts` `JSON` (mảng tên miền, đã chuẩn hóa chữ thường); `licence_id` `CHAR(36)`; `token_secret_name` `VARCHAR(80)` (tên tệp `ing_token_<source_id>`, **không** chứa token); `is_enabled` `TINYINT(1)`; `schedule` `VARCHAR(64)` (biểu thức lịch; rỗng = chạy tay); `created_at`, `updated_at`; `row_version` | PK `id`; `ux_sources__slug`; FK `fk_sources__source_licences` |
| `ingest_jobs` | `id` `CHAR(26)`; `source_id` `CHAR(36)`; `status` `VARCHAR(12)` `CHECK` ∈ `queued`, `running`, `succeeded`, `failed`, `cancelled`; `requested_by` `VARCHAR(40)` (id người dùng dạng chuỗi mờ, không khóa ngoại); `idem_key` `VARCHAR(128)`; `params` `JSON`; `attempts` `TINYINT UNSIGNED`; `error_code` `VARCHAR(16)`; `dataset_id` `CHAR(26)` có thể `NULL`; `created_at`, `started_at`, `finished_at`; `row_version` | PK `id`; FK tới `sources`; `ix_ingest_jobs__status`; `ux_ingest_jobs__idem_key` |
| `ingest_batches` | `id` `CHAR(36)`; `job_id` `CHAR(26)`; `batch_no` `INT UNSIGNED`; `record_count` `INT UNSIGNED`; `size_bytes` `BIGINT UNSIGNED`; `sha256` `CHAR(64)`; `status` `VARCHAR(12)` `CHECK` ∈ `pending`, `stored`, `rejected`; `reject_code` `VARCHAR(16)`; `created_at` | PK `id`; FK tới `ingest_jobs`; `ux_ingest_batches__job_id_batch_no` |
| `dedupe_keys` | `source_id` `CHAR(36)`; `dedupe_key` `CHAR(64)` (băm khóa tự nhiên của bản ghi nguồn); `first_seen_at` `DATETIME(3)` | PK (`source_id`, `dedupe_key`); `ix_dedupe_keys__first_seen_at`; chống nạp trùng (E-ING-006); giữ theo §10 |
| `schema_fingerprints` | `source_id` `CHAR(36)`; `fingerprint` `CHAR(64)` (băm tập tên và kiểu trường); `first_seen_at`; `sample` `JSON` (tối đa 5 bản ghi đã loại PII) | PK (`source_id`, `fingerprint`); dấu vân tay mới của nguồn đã có ⇒ cảnh báo trôi lược đồ |
| `outbox_events`, `consumed_events` | giống §5.5 | giống §5.5 |

### 5.7 Ánh xạ lỗi MySQL sang mã `E-*`

| # | Tình huống | Mã MySQL | Hành vi | Mã `E-*` cho client |
|---|---|---|---|---|
| 1 | Vi phạm duy nhất ở `idempotency_keys` | 1062 | đọc hàng đang có, so `request_sha256` (§5.8 mục 4) | E-API-004 nếu khác băm; phát lại phản hồi nếu giống |
| 2 | Vi phạm duy nhất ở bảng khác | 1062 | không thử lại | E-API-001 (kèm `errors[]` tên trường) hoặc E-API-003 khi là tranh chấp trạng thái |
| 3 | Bế tắc | 1213 | thử lại toàn giao dịch tối đa 3 lần, nghỉ 10–50 ms ngẫu nhiên (**U**) | sau 3 lần: E-API-008 |
| 4 | Hết thời gian chờ khóa | 1205 | không thử lại quá 1 lần | E-API-008 |
| 5 | Không nối được, hết pool, hết thời gian truy vấn | 2002, 2003, 2013 hoặc timeout của driver | pool kiểm kết nối trước khi dùng; không thử lại lệnh ghi không idempotent | E-API-008; `readyz` đỏ khi liên tục ([03 §4.8]) |
| 6 | Vi phạm `CHECK` hoặc khóa ngoại | 3819, 1452 | lỗi lập trình hoặc dữ liệu: không thử lại | E-API-001 hoặc 500 chung, log mức `error` |

### 5.8 Giao dịch, cô lập và khóa

| # | Tình huống | Cô lập | Khóa | Quy tắc |
|---|---|---|---|---|
| 1 | Mặc định mọi giao dịch | `REPEATABLE-READ` | theo InnoDB | phạm vi hẹp, không giao dịch chéo lược đồ hay chéo service (STD-64); timeout `HCOS_MYSQL_QUERY_TIMEOUT_MS` |
| 2 | Xoay vòng refresh token | `REPEATABLE-READ` | `SELECT … FOR UPDATE` hàng `refresh_tokens` theo `token_hash` | trong một giao dịch: nếu `used_at` khác `NULL` ⇒ thu hồi họ (`revoked_reason` = `reuse_detected`), **commit**, rồi trả E-AUTH-004; ngược lại đặt `used_at`, chèn token mới, cập nhật `last_rotated_at` |
| 3 | Chuyển trạng thái scenario hoặc run | `REPEATABLE-READ` | khóa lạc quan `row_version` | `UPDATE … WHERE id = ? AND row_version = ?`; 0 hàng bị ảnh hưởng ⇒ E-API-003; chuyển trạng thái đi qua một hàm kiểm sơ đồ vòng đời (STD-64) |
| 4 | Khóa idempotency | `READ COMMITTED` cho bước đọc lại | chèn trước (`state` = `in_progress`) | trùng khóa: cùng `request_sha256` và `state` = `done` ⇒ phát lại phản hồi; cùng băm nhưng còn `in_progress` ⇒ chờ tối đa 5 s (**U**) rồi trả 409 E-API-003; khác băm ⇒ E-API-004 |
| 5 | Tạo run (kiểm hạn mức rồi chèn) | `REPEATABLE-READ` | `SELECT … FOR UPDATE` hàng `users` của người gọi làm khóa tương hỗ | trong một giao dịch: đếm run đang hoạt động của người (≤ `HCOS_API_RUN_MAX_CONCURRENT_COUNT`), đếm hàng đợi toàn hệ thống (≤ `HCOS_API_RUN_QUEUE_MAX_COUNT`, độ chính xác ±1 là chấp nhận, **U**), chèn `runs`, `idempotency_keys` và `outbox_events` (EVT-RUN-01); vượt hạn mức ⇒ E-API-006 |
| 6 | Relay outbox | `READ COMMITTED` | `SELECT … FOR UPDATE SKIP LOCKED` | nhiều bản relay không giẫm nhau (§7.8) |
| 7 | Consumer ghi MySQL | `READ COMMITTED` | khóa chính (`consumer`, `idempotency_key`) | chèn `consumed_events` cùng giao dịch với tác dụng phụ; trùng khóa ⇒ coi là đã xử lý, `XACK` (§7.9) |

### 5.9 Migration

| # | Hạng mục | Quy tắc | Căn cứ |
|---|---|---|---|
| 1 | Công cụ | `hcos_core`: Prisma Migrate (`migrate deploy` ở mọi môi trường ngoài `dev`; `migrate dev` chỉ ở `dev`, dùng cơ sở bóng `hcos_core_shadow`). `hcos_ingest`: migration Sequelize; công cụ chạy là `sequelize-cli` hoặc `umzug` (**U**, chốt ở P1-DB-04); bảng theo dõi `sequelize_meta` | STD-61; [PLAN] P1-DB-04 |
| 2 | Mẫu | *expand → migrate → contract*: (a) **expand** thêm cột, bảng, chỉ mục mới tương thích ngược (cột mới `NULL` hoặc có mặc định); (b) **migrate** chuyển dữ liệu bằng job theo lô 1000 hàng, nghỉ giữa các lô; (c) **contract** xóa cột hoặc bảng cũ ở bản phát hành **sau**; không đổi tên tại chỗ (thêm, sao chép, xóa) | STD-61; [01 §11.6] |
| 3 | Bất biến | **cấm** sửa migration đã áp dụng; tệp migration có tên theo thời gian UTC tăng dần; mỗi migration có kiểm *up* và *down* (TST-CON-06); migration xóa dữ liệu hay đổi kiểu không tương thích cần R-HUM duyệt | STD-61; RUL-28; RUL-36 |
| 4 | Thực thi | job `migrate-core` và `migrate-ingest` chạy **trước** service ([03 §4.8]); dùng tài khoản `*_migrate`; thất bại ⇒ service không lên (`depends_on` yêu cầu `service_completed_successfully`) | [03 §4.8] |
| 5 | Phiên bản lược đồ mong đợi | mỗi service biên dịch sẵn tên migration cuối cùng mong đợi; `readyz` đỏ nếu bảng theo dõi chưa tới mức đó | [03 §4.8] |
| 6 | Thay đổi khóa hoặc kiểu cột lớn | dùng `ALGORITHM=INPLACE` hoặc `INSTANT` khi có thể (**T**); bảng lớn (≥ 10 triệu hàng) cần kế hoạch riêng ghi vào ADR | [01 §11.6] |

### 5.10 Kiểm chứng

| # | Kiểm | Cách đo | Ngưỡng | Chạy ở |
|---|---|---|---|---|
| 1 | Dựng từ trống | khởi tạo MySQL, chạy hai job migration, kiểm bảng và chỉ mục khớp §5.5–§5.6 | khớp 100 % | TST-INT-02 |
| 2 | Migration lên và xuống | áp rồi lùi từng migration trên dữ liệu mẫu | không mất dữ liệu ở ca *down* của bước *expand* | TST-CON-06 |
| 3 | Quyền tối thiểu | thử mỗi tài khoản làm việc ngoài quyền (§5.3) | mọi thao tác ngoài quyền bị từ chối | TST-SEC-01 |
| 4 | Khóa lạc quan và chuyển trạng thái | hai cập nhật đồng thời cùng `row_version`; chuyển trạng thái trái sơ đồ | đúng một bên thành công; bên kia E-API-003 | TST-INT-01 |
| 5 | Idempotency | gửi lại `Idempotency-Key` với thân giống và khác | phát lại phản hồi; E-API-004 | TST-CON-01 |
| 6 | Hiệu năng truy vấn | tải mẫu theo [13] (BM-DB-01 cho phần MongoDB; BM-API-01 cho API) | ngân sách ở [13] | BM-API-01 |
| 7 | Tính tương thích MySQL 9.7 | CI chạy Prisma 7.10.x với MySQL 9.7 | ghi kết quả vào EV; không chặn nền 8.4 | [PLAN] P1-DB-03 |

## 6. MongoDB

Mục này chốt cấu hình MongoDB 8.0.x (tập bản sao đơn nút `rs0`, cơ sở dữ liệu `hcos_ts`): cấu hình máy chủ, tài khoản, danh mục tập, `timeField`, `metaField`, trường đo, validator, chỉ mục, mức ghi và đọc, nạp lô idempotent, lưu giữ và job khởi tạo `mongo-init`. Nguồn: [01 §6.4], [01 §11.3], STD-61, STD-62, STD-66, [PLAN] P1-DB-02. Nhãn: giá trị tài liệu này đặt ra là **U**; các khẳng định về hành vi của MongoDB gắn **T** (kiến thức giáo trình, chưa đọc lại tài liệu nhà cung cấp trong phiên này) và có hàng kiểm ở §6.10; điều nào cần đo hoặc đọc lại tài liệu trước khi dùng được ghi `VERIFY-BEFORE-USE`.

### 6.1 Nguyên tắc

| # | Nguyên tắc | Nội dung bắt buộc | Căn cứ | Kiểm chứng |
|---|---|---|---|---|
| 1 | MongoDB là kho **dẫn xuất và tra cứu**, artifact là nguồn sự thật | kết quả run ghi ra artifact (`vol_art`) trước hoặc đồng thời; mất MongoDB không mất kết quả (nạp lại theo §6.7) | [01 §11.3]; [01 §6.5] | TST-INT-11 |
| 2 | Chỉ hai ORM/driver | `svc-api` và `svc-ingest` dùng Mongoose 9.11.x (chế độ lược đồ chặt); `svc-sim` và `svc-cortex` dùng PyMongo; **không** Prisma | STD-66; [01 §6.4] | `style-gate` |
| 3 | Không 2dsphere và không TTL trên tập time-series | dữ liệu không gian nằm ở `geo_features` (tập thường); lưu giữ chuỗi thời gian do bộ quét xóa theo `meta.run_id` (§6.8) | STD-66; EV-003 | rà soát |
| 4 | Tên trường `snake_case` mang đơn vị | ví dụ `flow_pcu_h`, `speed_m_s`, `rain_rate_mm_h` (STD-10); mọi thời điểm kiểu BSON Date, UTC | STD-66 | TST-CON-06 |
| 5 | Không mảng tăng không giới hạn trong một tài liệu | kích thước tài liệu mục tiêu ≪ 16 MiB; ngưỡng cảnh báo 1 MiB (**U**) | STD-66 | TST-INT-02 |
| 6 | Mọi tập, chỉ mục, validator khai ở tệp có phiên bản | `infra/db/mongo/`; áp bởi job `mongo-init`; không tạo tập hay chỉ mục từ mã ứng dụng | STD-61 | `owner-check`; TST-INT-02 |
| 7 | Dựng filter từ trường đã kiểm kiểu | loại bỏ mọi khóa bắt đầu bằng `$` và khóa chứa dấu chấm từ đầu vào người dùng trước khi dựng filter | STD-62 | TST-SEC-04 |

### 6.2 Cấu hình `mongod` (`infra/db/mongo/mongod.conf`)

| # | Khóa cấu hình | `dev`, `test`, `ci` | `prod-like` | Lý do | Nhãn |
|---|---|---|---|---|---|
| 1 | `replication.replSetName` | `rs0` | `rs0` | tập bản sao một nút (cần cho giao dịch và change stream nếu dùng) | **T** |
| 2 | `replication.oplogSizeMB` | 512 | 1024 | đủ cho nạp lô lớn; theo dõi độ dài cửa sổ oplog | **U** |
| 3 | `storage.wiredTiger.engineConfig.cacheSizeGB` | 0.75 | 1.0 | khoảng 37–50 % trần `mem_limit` 2048 MiB của `mongo` ([03 §4.10]) | **U** |
| 4 | `storage.wiredTiger.collectionConfig.blockCompressor` | `zstd` | `zstd` | nén tốt cho chuỗi thời gian; mặc định `snappy` nhanh hơn nhưng nén kém | **U**; VERIFY-BEFORE-USE (đo ở BM-DB-01) |
| 5 | `security.authorization` | `enabled` | `enabled` | luôn bật xác thực | **T** |
| 6 | `security.keyFile` | `/run/secrets/mongo_keyfile` | cùng | xác thực nội bộ tập bản sao; secret **mới** `mongo_keyfile` (thêm vào [03 §3.12]; 756 byte base64 ngẫu nhiên, quyền 0400) | **U** |
| 7 | `net.port` | 27017 | 27017 | [01 §4.1] | – |
| 8 | `net.bindIp` | `0.0.0.0` (trong container) | `0.0.0.0` | an toàn nhờ mạng `net_data` nội bộ (§4.4) và xác thực; **không** công bố cổng ra máy chủ ở `prod-like` | **U** |
| 9 | `net.maxIncomingConnections` | 200 | 200 | tổng pool ≤ 4 service × `HCOS_MONGO_POOL_MAX_COUNT` (20 ở `dev`, 50 ở `prod-like`) | **U** |
| 10 | `net.tls.mode` | `disabled` | `disabled` | khớp [03 §3.4] (không có biến TLS cho MongoDB ở MVP); bật là hạng mục cứng hóa §8 | **U** |
| 11 | `operationProfiling.slowOpThresholdMs` | 100 | 100 | đầu vào cho MET-* về độ trễ ([13]) | **U** |
| 12 | `operationProfiling.mode` | `slowOp` | `slowOp` | | **U** |
| 13 | `storage.journal.enabled` | mặc định bật | mặc định bật | bền | **T** |
| 14 | `setParameter.ttlMonitorEnabled` | `true` | `true` | để TTL của `citizen_reports` và `app_logs` chạy (§6.4) | **T** |

Nhật ký chuẩn ra `stdout` của container (không ghi tệp), thu bởi bộ thu OTLP ([03 §11]).

### 6.3 Tài khoản, vai và quyền

Tài khoản tạo ở cơ sở xác thực `admin`, quyền giới hạn ở `hcos_ts` ([03 §3.4], `HCOS_MONGO_AUTH_SOURCE`). Tạo tập, tạo chỉ mục và `collMod` **chỉ** do `mongo-init` (tài khoản quản trị) làm; tài khoản ứng dụng không có `createCollection`, `createIndex`, `dropCollection`.

| # | Tài khoản (vai tùy biến) | Quyền theo tập | Dùng bởi | Bí mật |
|---|---|---|---|---|
| 1 | quản trị (từ `mongo_root_username`, vai `root`) | toàn quyền | `mongo`, `mongo-init` | `mongo_root_password` |
| 2 | `api` | `find` mọi tập; `insert`, `update`, `remove` trên `citizen_reports`, `app_logs`; `remove` trên `run_events`, `ts_*`, `cortex_decisions`, `load_ledger` (bộ quét lưu giữ, §10.5.2) | `svc-api` | `mongo_api_password` |
| 3 | `sim` | `find` mọi tập; `insert` trên `ts_field_edge`, `ts_field_od`, `ts_kpi`, `ts_valid`, `run_events`, `app_logs` (log cảnh báo và lỗi, §11.2); `insert`, `update` trên `load_ledger`; `remove` trên các tập đó theo `meta.run_id` (sửa nạp lại) | `svc-sim` | `mongo_sim_password` |
| 4 | `ingest` | `find` mọi tập; `insert`, `remove` trên `obs_traffic`, `obs_rain`, `obs_water_level`, `obs_aq`, `obs_metro` (`remove`: bộ quét lưu giữ của `svc-ingest`, §10.5.2); `insert`, `update`, `remove` trên `geo_features`; `insert` trên `app_logs` (log cảnh báo và lỗi, §11.2) | `svc-ingest` | `mongo_ingest_password` |
| 5 | `cortex` | `find` mọi tập; `insert` trên `cortex_decisions` | `svc-cortex` | `mongo_cortex_password` |
| 6 | `backup` (vai dựng sẵn `backup`) | đọc để sao lưu | công cụ sao lưu (§10) | `mongo_backup_password` ([03 §3.12]) |
| 7 | `restore` (vai dựng sẵn `restore`) | nạp lại dữ liệu từ bản sao lưu; không có `drop` | job `restore` (§10.2.5 bước 5) | `mongo_restore_password` ([03 §3.12]) |

`mongo-init` (tài khoản quản trị) tạo mọi tài khoản ở bảng trên, kể cả `backup` và `restore`; bí mật `mongo_restore_password` chỉ được gắn vào job `restore` ([03 §4.7]). **U**; VERIFY-BEFORE-USE (kiểm quyền tối thiểu bằng TST-SEC-01).

### 6.4 Danh mục tập

| # | Tập | Loại | Chủ ghi | Chủ đọc | `timeField` | `metaField` | Độ chi tiết | Lưu giữ |
|---|---|---|---|---|---|---|---|---|
| 1 | `ts_field_edge` | time-series | `svc-sim` | `svc-api` | `ts` | `meta` | `seconds` (**U**) | theo run (§6.8) |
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

Hàng 15 và 16 là tập **kỹ thuật** của tài liệu này (không có trong [01 §6.4]); cần ghi vào [01] ở bản vá v1.1 (§13). Độ chi tiết ảnh hưởng cỡ vùng chứa (bucket) và hiệu năng; **U**, chốt ở P1-DB-02 bằng BM-DB-01.

### 6.5 Trường đo của các tập time-series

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

### 6.6 Tập thường: tài liệu và chỉ mục

| # | Tập | Trường chính (kiểu) | Chỉ mục (duy nhất nếu ghi) | Ghi chú |
|---|---|---|---|---|
| 1 | `run_events` | `_id` ObjectId · `run_id` chuỗi 26 · `event_id` chuỗi 26 · `event_type` chuỗi · `sim_time_s` double · `wall_time` Date · `producer` chuỗi · `is_sampled` bool · `payload` đối tượng ≤ 64 KiB (**U**) | duy nhất `{run_id: 1, event_id: 1}`; `{run_id: 1, sim_time_s: 1}` | sự kiện miền tần suất cao chỉ lưu bản lấy mẫu hoặc gộp ([01 §7.3]); tỷ lệ lấy mẫu ở [03 §11] |
| 2 | `cortex_decisions` | `_id` · `run_id` · `step`: int32 · `sim_time_s` · `policy`: chuỗi ∈ `cortex`, `fallback` · `observation_sha256` · `action` đối tượng · `shield` đối tượng (kết quả kiểm) · `latency_ms`: double · `model_sha256` · `created_at` Date | duy nhất `{run_id: 1, step: 1}` | quyết định ghi để phát lại (ADR-040) |
| 3 | `citizen_reports` | `_id` · `created_at` Date · `expires_at` Date · `category`: chuỗi · `location`: GeoJSON `Point` đã làm tròn về ô 100 m (**U**) · `has_consent`: bool (phải `true`) · `body`: chuỗi ≤ 2000 ký tự | `2dsphere` trên `location`; TTL trên `expires_at` với `expireAfterSeconds` = 0; `{created_at: -1}` | vị trí là dữ liệu nhạy cảm; P9, trước G4 chỉ có cấu trúc rỗng ([01 §11.2]) |
| 4 | `geo_features` | `_id` · `dataset_id`: chuỗi 26 · `layer`: chuỗi · `feature_id`: chuỗi · `geometry`: GeoJSON (WGS84) · `properties`: đối tượng · `valid_from`, `valid_to`: Date | `2dsphere` trên `geometry`; duy nhất `{dataset_id: 1, layer: 1, feature_id: 1}`; `{layer: 1}` | lớp: `road_edge`, `building`, `district`, `flood_zone`, `poi`, `sensor`… (danh mục ở [08]) |
| 5 | `app_logs` | `_id` · `ts` Date · `level`: chuỗi ∈ `warn`, `error` · `service`: chuỗi · `trace_id`: chuỗi 32 · `event`: chuỗi · `msg`: chuỗi ≤ 1000 · `err_code`: chuỗi · `expires_at` Date | TTL trên `expires_at` (`expireAfterSeconds` = 0); `{service: 1, ts: -1}` | **chỉ** cảnh báo và lỗi cho Ops console; nhật ký đầy đủ đi qua OTLP ([03 §11]); đã che dữ liệu nhạy cảm (STD-74) |
| 6 | `load_ledger` | `_id` chuỗi `<run_id>:<tập>:<chunk_seq>` · `run_id` · `collection`: chuỗi · `chunk_seq`: int32 · `state`: chuỗi ∈ `writing`, `done` · `count`: int32 · `sha256`: chuỗi 64 · `attempt`: int32 · `started_at`, `done_at`: Date | `{run_id: 1}` | sổ nạp lô (§6.7) |
| 7 | `schema_changes` | `_id` chuỗi tên thay đổi · `applied_at`: Date · `sha256`: chuỗi 64 (băm tệp khai báo) | – | theo dõi thay đổi tập, chỉ mục, validator đã áp (STD-61) |

### 6.7 Nạp lô idempotent `(run_id, chunk_seq)`

Tập time-series không có chỉ mục duy nhất, nên tính idempotent đạt bằng **sổ nạp** và **xóa theo `meta`** (thao tác xóa trên tập time-series chỉ ổn thỏa khi bộ lọc chỉ dùng `metaField`, nên `chunk_seq` nằm trong `meta`; **T**, kiểm ở §6.10 mục 2).

```text
LOAD_CHUNK(run_id, coll, chunk_seq, rows, sha256):
  ledger = FIND load_ledger BY _id = run_id:coll:chunk_seq
  IF ledger.state == done AND ledger.sha256 == sha256: RETURN skipped        # đã nạp đúng nội dung
  IF ledger exists AND state == writing OR sha256 differs:                  # lần trước dở dang hoặc nội dung đổi
      DELETE FROM coll WHERE meta.run_id = run_id AND meta.chunk_seq = chunk_seq
  UPSERT ledger {state: writing, attempt: attempt + 1, started_at: now}
  FOR batch IN split(rows, HCOS_MONGO_BULK_BATCH_COUNT):
      INSERT_MANY(coll, batch, ordered = false, writeConcern = majority)
  VERIFY count(coll WHERE meta.run_id = run_id AND meta.chunk_seq = chunk_seq) == len(rows)
  UPDATE ledger {state: done, count: len(rows), sha256: sha256, done_at: now}
```

| # | Quy tắc | Giá trị | Nhãn |
|---|---|---|---|
| 1 | Cỡ lô chèn | `HCOS_MONGO_BULK_BATCH_COUNT` = 5000 tài liệu | **U** |
| 2 | Thứ tự chèn | `ordered = false` (lỗi một tài liệu không chặn cả lô); lỗi thì lô thất bại, không thử lại từng tài liệu | **U** |
| 3 | Lô **không** nguyên tử | chèn một nửa rồi chết là bình thường; ledger `writing` báo hiệu và lần nạp sau xóa rồi chèn lại | **T** |
| 4 | Nạp lại cả run (job *reindex*) | xóa theo `meta.run_id`, nạp lại mọi chunk từ artifact theo thứ tự `chunk_seq`; chạy được nhiều lần | [01 §11.3] |
| 5 | `run_events`, `cortex_decisions` | idempotent nhờ chỉ mục duy nhất (`insert` trùng bị bỏ qua, mã lỗi 11000 coi là thành công) | **T** |
| 6 | Quan trắc `obs_*` do `svc-ingest` | idempotent theo `dedupe_keys` của MySQL ([03 §5.6]) trước khi chèn; lô có băm ghi ở `ingest_batches` | STD-66 |

### 6.8 Lưu giữ và dọn dẹp

| # | Đối tượng | Thời hạn | Cơ chế | Nhãn |
|---|---|---|---|---|
| 1 | `ts_*`, `run_events`, `cortex_decisions`, `load_ledger` của một run | `HCOS_RETENTION_RUN_DAYS` (30 ngày) sau khi run kết thúc, trừ run ghim (`runs.is_pinned`) | bộ quét xóa theo `meta.run_id` hoặc `run_id` (§10) | **U** |
| 2 | `obs_*` | `HCOS_RETENTION_OBS_DAYS` (1825 ngày) | bộ quét xóa theo thời gian; xóa không chỉ theo `meta` cần MongoDB hỗ trợ (**T**, kiểm §6.10 mục 3); nếu không hỗ trợ thì bỏ qua xóa ở MVP (dung lượng nhỏ) | **U**; VERIFY-BEFORE-USE |
| 3 | `citizen_reports` | 90 ngày | chỉ mục TTL trên `expires_at` | **U** ([01 §11.2]) |
| 4 | `app_logs` | `HCOS_RETENTION_APPLOG_DAYS` (14 ngày) | chỉ mục TTL trên `expires_at` | **U** |
| 5 | `geo_features` | theo phiên bản tập dữ liệu | bản cũ gỡ khi tập dữ liệu bị gỡ (`datasets.is_active` = 0 và quá hạn lưu giữ) | **U** |

### 6.9 Mức ghi, mức đọc và thời hạn

| # | Hạng mục | Giá trị | Ghi chú |
|---|---|---|---|
| 1 | Mức ghi mặc định | `HCOS_MONGO_WRITE_CONCERN` = `majority` | một nút nên `majority` bằng `1`, nhưng giữ `majority` để không đổi hành vi khi thêm nút |
| 2 | Mức đọc mặc định | `HCOS_MONGO_READ_CONCERN` = `majority` | |
| 3 | Ghi nhật ký kiểm toán nhẹ và `citizen_reports` | `majority` cùng `j: true` | **U** |
| 4 | Chọn nút | `primary` | không có bản sao đọc ở MVP |
| 5 | Thời gian chọn server | `HCOS_MONGO_SERVER_SELECTION_TIMEOUT_MS` (5000) | quá hạn ⇒ E-API-008 ([03 §9]) |
| 6 | Thời gian socket | `HCOS_MONGO_SOCKET_TIMEOUT_MS` (30000) | |
| 7 | Cỡ pool | `HCOS_MONGO_POOL_MAX_COUNT` (20 ở `dev`, 50 ở `prod-like`) | đo ở BM-DB-01 |
| 8 | Change stream | **không dùng** ở nền; quyết định cuối ở P1-DB-02 | dùng Redis Streams cho sự kiện ([03 §7]) |

### 6.10 Job `mongo-init` và kiểm chứng

```text
MONGO_INIT():                                      # chạy mỗi lần `compose up`, idempotent
  chờ mongod trả lời; kết nối bằng tài khoản quản trị
  NẾU tập bản sao chưa khởi tạo: rs.initiate({_id: "rs0", members: [{_id: 0, host: "mongo:27017"}]})
  chờ nút thành PRIMARY (tối đa 60 giây, U)
  VỚI MỖI tệp thay đổi trong infra/db/mongo/changes/ theo thứ tự tên:
      NẾU schema_changes chưa có tên tệp: áp (tạo tập, collMod validator, createIndex), rồi ghi schema_changes
      NẾU có nhưng sha256 khác: dừng, báo lỗi (cấm sửa thay đổi đã áp)
  tạo hoặc cập nhật vai và tài khoản theo §6.3 (mật khẩu đọc từ tệp bí mật)
  thoát mã 0
```

| # | Kiểm | Cách đo | Đạt khi | Chạy ở |
|---|---|---|---|---|
| 1 | Dựng từ trống | chạy `mongo-init` trên dữ liệu trống; kiểm tập, chỉ mục, validator, tài khoản | khớp §6.3–§6.6; chạy lần hai không đổi gì | TST-INT-02 |
| 2 | Xóa theo `metaField` trên time-series | chèn dữ liệu mẫu hai `run_id`, xóa theo `meta.run_id` và theo cặp `meta.run_id`, `meta.chunk_seq` | chỉ phần bị chọn biến mất | P1-DB-02 |
| 3 | Xóa theo thời gian trên `obs_*` | thử xóa với bộ lọc theo `ts` | ghi nhận hỗ trợ hay không để chốt §6.8 mục 2 | P1-DB-02 |
| 4 | Nạp lô idempotent | nạp cùng chunk hai lần; ngắt giữa chừng rồi nạp lại | số tài liệu bằng đúng số hàng nguồn | TST-INT-11 |
| 5 | Hiệu năng ghi và đọc | BM-DB-01 theo [13] | trong ngân sách ở [13]; nếu không đạt ⇒ xem xét lại ADR-004 | BM-DB-01 |
| 6 | Quyền tối thiểu | thử mỗi tài khoản làm việc ngoài quyền (§6.3) | bị từ chối | TST-SEC-01 |
| 7 | Chống tiêm toán tử | gửi đầu vào chứa `$ne`, `$where`, khóa có dấu chấm | bị loại hoặc từ chối, không đổi nghĩa truy vấn | TST-SEC-04 |
| 8 | Đóng băng độ chi tiết | so sánh số vùng chứa và dung lượng cho `granularity` khác nhau | chọn cấu hình tốn ít dung lượng nhất đạt ngân sách đọc | P1-DB-02 |

---

## 7. Redis, bus sự kiện, outbox và giao thức

Mục này chốt **cấu hình Redis**, **không gian khóa**, **ngữ nghĩa bus ngoài**, **outbox**, **kênh thời gian thực/WebSocket** và **giao thức HTTP nội bộ** đủ để dựng từ máy trống. Hợp đồng sự kiện (tên, payload) ở [10]; ở đây chỉ chốt cách **vận chuyển** chúng. Nhãn: **T** chuẩn hoặc nguồn kỹ thuật đã nêu, **W** đã đọc ở web (EV ở [14]), **U** giá trị khởi điểm chưa đo (kèm `VERIFY-BEFORE-USE`; chốt ở P1-BUS-01 và BM-BUS-01).

### 7.1 Nguyên tắc

| # | Nguyên tắc | Nội dung | Căn cứ | Kiểm |
|---|---|---|---|---|
| 1 | Vai trò của Redis | Bus bền (Streams), kênh tạm thời (Pub/Sub), khóa và bộ đếm có TTL, bộ nhớ đệm có TTL. **Không** là kho nghiệp vụ lâu dài. | [01 §4.1]; ADR-011 | TST-INT-03 |
| 2 | Một thể hiện | Một tiến trình Redis, cơ sở dữ liệu logic 0, không Sentinel, không Cluster, không replica ở MVP. | [01 §12.6] | TST-INT-10 |
| 3 | Hai đường bền | Sự kiện do `svc-api` phát đi qua **outbox MySQL** (nguồn sự thật, §7.8). Sự kiện do `svc-sim`, `svc-ingest`, `svc-cortex` phát bằng ghi trực tiếp vào stream; khi Redis mất, `svc-sim` ghi vào **spool** cục bộ (§7.11). | [01 §11.3]; STD-65 | TST-INT-11 |
| 4 | Giao hàng | at-least-once; mọi consumer idempotent theo `idempotency_key` (§7.9). | ADR-011; [01 §7.4] | TST-INT-03 |
| 5 | Dữ liệu, không phải lệnh | Nội dung bản ghi là dữ liệu; consumer kiểm schema trước khi xử lý; bản ghi sai schema đi thẳng DLQ (§7.7). | [01 §7.2]; TST-CON-04 | TST-CON-04 |
| 6 | Pub/Sub chỉ cho dữ liệu tạm | Không dùng Pub/Sub cho sự kiện cần bền; mất kết nối ⇒ máy khách xin snapshot (§7.10). | [01 §7.3] | TST-INT-06 |
| 7 | Quy ước khóa | Mọi khóa bắt đầu bằng `hcos:` và miền; cấm `KEYS`, `FLUSHALL`, `FLUSHDB`, `CONFIG`, `DEBUG` ở mọi tài khoản ứng dụng (ACL, §7.3); quét chỉ bằng `SCAN` có `COUNT` ở tác vụ vận hành. | [01 §6.4] | kiểm ACL ở P1-BUS-01 (§7.3) |
| 8 | Đồng hồ | `wall_time` là UTC theo đồng hồ máy chỉ để ghi nhận; thứ tự và logic nghiệp vụ mô phỏng dùng `sim_time_s` và `MOD-CLK`, không dùng đồng hồ máy. | AP-01; [01 §7.1] | TST-DET-01 |
| 9 | Thời gian chờ phía client | kết nối `HCOS_REDIS_CONNECT_TIMEOUT_MS` = 2000; lệnh thường `HCOS_REDIS_COMMAND_TIMEOUT_MS` = 2000; `XREADGROUP BLOCK` = `HCOS_BUS_CONSUMER_BLOCK_MS` (5000) cộng biên 1000 ms. Hết hạn ⇒ coi là Redis lỗi (§7.13 dòng 1). | §2; **U** | TST-INT-11 |

### 7.2 Cấu hình `redis.conf` (tệp duy nhất `infra/db/redis/redis.conf`)

| # | Chỉ thị | Giá trị | Lý do | Nhãn |
|---|---|---|---|---|
| 1 | `port` | `6379` | cổng chuẩn, chỉ nằm trong mạng `net_data` (không công bố ra máy chủ ở `test`, `ci`, `prod-like`) | T |
| 2 | `bind` | `0.0.0.0 ::` trong container | ranh giới mạng do Compose (`internal`) giữ; không công bố cổng | T |
| 3 | `protected-mode` | `yes` | tài khoản `default` tắt, mọi tài khoản dùng ACL có mật khẩu | T |
| 4 | `requirepass` | không đặt | thay bằng ACL (§7.3); mật khẩu nạp từ tệp bí mật khi khởi động | T |
| 5 | `appendonly` | `yes` | bền sau sự cố | T |
| 6 | `appendfsync` | `everysec` | mất tối đa khoảng 1 s ghi khi sập máy; sự kiện của `svc-api` còn nằm ở outbox MySQL nên phát lại được | **U**; VERIFY-BEFORE-USE (đo ở BM-BUS-01) |
| 7 | `aof-use-rdb-preamble` | `yes` | khởi động nhanh hơn | T |
| 8 | `save` | `900 1` và `300 100` | ảnh chụp RDB bổ trợ cho AOF | **U**; VERIFY-BEFORE-USE |
| 9 | `maxmemory` | `640mb` | ngân sách ở §7.4; nhỏ hơn trần container `redis` (1024 MiB, §4.10) để chừa chỗ cho nhân bản trang khi viết lại AOF | **U**; VERIFY-BEFORE-USE |
| 10 | `maxmemory-policy` | `noeviction` | Streams và khóa idempotency **không** được bị đuổi âm thầm; hết bộ nhớ ⇒ lỗi ghi ⇒ E-API-008 và cảnh báo | T |
| 11 | `maxclients` | `512` | đủ cho 4 service nhiều tiến trình; vượt ⇒ từ chối kết nối | **U**; VERIFY-BEFORE-USE |
| 12 | `timeout` | `0` | không ngắt kết nối nhàn rỗi; kiểm sống bằng `tcp-keepalive` | T |
| 13 | `tcp-keepalive` | `60` | phát hiện nối chết | T |
| 14 | `client-output-buffer-limit pubsub` | `16mb 4mb 60` | cắt subscriber chậm (cứng 16 MiB, hoặc quá 4 MiB liên tục 60 s) trước khi nó ăn hết bộ nhớ | **U**; VERIFY-BEFORE-USE |
| 15 | `client-output-buffer-limit normal` | `0 0 0` | mặc định của Redis | T |
| 16 | `databases` | `1` | một cơ sở dữ liệu logic | T |
| 17 | `latency-monitor-threshold` | `100` (ms) | ghi sự kiện chậm | **U**; VERIFY-BEFORE-USE |
| 18 | `slowlog-log-slower-than` | `10000` (µs) | ghi lệnh chậm hơn 10 ms | **U**; VERIFY-BEFORE-USE |
| 19 | `slowlog-max-len` | `128` | | **U**; VERIFY-BEFORE-USE |
| 20 | `notify-keyspace-events` | rỗng | tắt; không dựa vào thông báo khóa | T |
| 21 | `loglevel`, `logfile` | `notice`, rỗng (ra stdout) | nhật ký do Docker thu | T |
| 22 | `dir` | `/data` | volume `redis_data` ([03 §4.6]) | T |
| 23 | TLS | tắt (`HCOS_REDIS_TLS_MODE=off`) | mạng nội bộ; bật ở hạng mục cứng hóa (§8.12) | **U**; VERIFY-BEFORE-USE |
| 24 | `aclfile` | `/run/secrets/redis_acl` | tệp ACL do `tools/security` sinh, chứa băm SHA-256 của mật khẩu (không có mật khẩu rõ; §3.12); thay cho `requirepass` | T |

Ghi chú về giấy phép và bản dùng: bản Redis 8.x và khả năng thay bằng Valkey được kiểm ở P0-ARC-02 (ASM-15) trước khi khóa pin; mọi chỉ thị trên phải được bộ test bus chạy xanh với cả hai nếu Valkey được chọn.

### 7.3 Tài khoản ACL

Mỗi service dùng **một** tài khoản riêng (`HCOS_REDIS_USERNAME`), mật khẩu nạp từ tệp (`HCOS_REDIS_PASSWORD_FILE`). Tài khoản `default` tắt (`off`). Cấm lệnh nguy hiểm bằng loại `-@dangerous` rồi **cho phép lại** từng lệnh cần thiết.

| # | Tài khoản | Khóa được truy cập | Kênh Pub/Sub | Nhóm lệnh được phép | Ghi chú |
|---|---|---|---|---|---|
| 1 | `api` (`svc-api`) | `hcos:bus:*`, `hcos:dlq:*`, `hcos:rl:*`, `hcos:auth:*`, `hcos:idem:*`, `hcos:lock:*`, `hcos:ws:*`, `hcos:cache:*` | `hcos:rt:*` (SUBSCRIBE) | `+@stream +@string +@hash +@set +@sortedset +@keyspace +@pubsub +@connection -@dangerous`, thêm `+scan` và `+info` | đọc/ghi mọi stream của hệ thống (producer `run`, `scn`; consumer của mọi nhóm `api-*`); phát lại DLQ (API-OPS-03); `+info` cho bộ thăm dò hạ tầng (§11.5.4): `INFO` thuộc `@dangerous` nên phải cho phép lại riêng, sau `-@dangerous` |
| 2 | `sim` (`svc-sim`) | `hcos:bus:run`, `hcos:bus:sim`, `hcos:bus:ops`, `hcos:idem:*`, `hcos:lock:run:*` | `hcos:rt:*` (PUBLISH) | `+@stream +@string +@keyspace +@pubsub +@connection -@dangerous` | consumer nhóm `sim-workers`; producer sự kiện vòng đời và miền; **không** đọc `hcos:auth:*` |
| 3 | `ingest` (`svc-ingest`) | `hcos:bus:ingest`, `hcos:bus:ops`, `hcos:idem:ingest:*` | không | `+@stream +@string +@keyspace +@connection -@dangerous` | chỉ producer |
| 4 | `cortex` (`svc-cortex`) | `hcos:bus:sim`, `hcos:bus:ops`, `hcos:idem:cortex:*` | không | `+@stream +@string +@keyspace +@connection -@dangerous` | consumer nhóm `cortex`; producer `EVT-CRT-*` |
| 5 | `probe` | không | không | chỉ `+ping` | dùng riêng cho healthcheck của container `redis` (§4.8); mật khẩu ở secret `redis_probe_password` (§3.12) |
| 6 | `default` | không | không | tắt (`off`) | không ai đăng nhập bằng tài khoản này |

Kiểm: bộ kiểm ACL ở P1-BUS-01 (mỗi tài khoản chỉ chạy được lệnh và chạm được khóa đã cấp; chưa có ID riêng ở [09], ghi ở §13.5) và TST-INT-11 (hành vi khi Redis từ chối). Sai quyền ⇒ lỗi `NOPERM` của Redis, ánh xạ `E-API-008` ở `svc-api` và ghi nhật ký mức `error`.

### 7.4 Không gian khóa và ngân sách bộ nhớ

| # | Mẫu khóa | Kiểu | Chủ ghi | Chủ đọc | TTL | Kích thước hoặc trần |
|---|---|---|---|---|---|---|
| 1 | `hcos:bus:run`, `hcos:bus:scn`, `hcos:bus:sim`, `hcos:bus:ingest`, `hcos:bus:ops` | Stream | xem §7.5 | các nhóm ở §7.5 | không (cắt bằng `MAXLEN ~`) | `HCOS_BUS_STREAM_MAXLEN_COUNT` = 100000 bản ghi mỗi stream |
| 2 | `hcos:dlq:<miền>` (`run`, `scn`, `sim`, `ingest`, `ops`) | Stream | consumer khi hết lượt giao | API-OPS-02, API-OPS-03 | không tự cắt; xóa khi phát lại thành công hoặc do quản trị viên | cảnh báo khi dài hơn 1000 bản ghi |
| 3 | `hcos:rt:<run_id>` | kênh Pub/Sub | `svc-sim` | `svc-api` | không bền | tin ≤ 256 KiB (**U**) |
| 4 | `hcos:idem:<nhóm>:<idempotency_key>` | chuỗi | consumer không dùng MySQL | chính consumer | `HCOS_BUS_IDEM_TTL_S` = 604800 s | khóa ≤ 160 byte, giá trị 1 byte |
| 5 | `hcos:lock:run:<run_id>` | chuỗi | worker nhận job | worker | 30 s, gia hạn mỗi 10 s | giá trị = mã chủ sở hữu (ULID) |
| 6 | `hcos:lock:sweeper` | chuỗi | tiến trình quét lưu giữ của `svc-api` | cùng | 120 s, gia hạn mỗi 40 s | một chủ tại một thời điểm |
| 7 | `hcos:rl:<phạm vi>:<chủ thể>:<cửa sổ>` | chuỗi (bộ đếm) | `svc-api` | `svc-api` | 2 × độ dài cửa sổ | bộ đếm số nguyên |
| 8 | `hcos:auth:fail:ip:<ip>`, `hcos:auth:fail:acct:<sha256 email chuẩn hóa>` | chuỗi (bộ đếm) | `svc-api` | `svc-api` | `HCOS_AUTH_LOCK_MAX_S` | bộ đếm số nguyên |
| 9 | `hcos:auth:lock:ip:<ip>`, `hcos:auth:lock:acct:<sha256>` | chuỗi | `svc-api` | `svc-api` | thời gian khóa hiện hành (§8.6) | giá trị = lần khóa thứ n |
| 10 | `hcos:ws:conn:<user_id>` | tập có thứ tự (điểm = thời điểm ping cuối) | `svc-api` | `svc-api` | làm mới mỗi ping; phần tử cũ hơn 2 × `HCOS_API_WS_PING_INTERVAL_S` bị loại | ≤ `HCOS_API_WS_MAX_CONN_PER_USER_COUNT` phần tử |
| 11 | `hcos:cache:flag:<tên>` | chuỗi | `svc-api` | `svc-api` | 30 s (**U**) | ≤ 1 KiB |
| 12 | `hcos:auth:revoked:<fam>` | chuỗi | `svc-api` | `svc-api` | `HCOS_USER_JWT_ACCESS_TTL_S` + `HCOS_USER_JWT_CLOCK_SKEW_S` = 930 s (§8.2) | giá trị = lý do thu hồi (`logout`, `reuse_detected`, `admin`) |

Ngân sách bộ nhớ (số học tay từ giả định bản ghi trung bình 0.75 KiB, **U**; đo lại ở BM-BUS-01):

| # | Thành phần | Phép tính | Kết quả (MiB) |
|---|---|---|---|
| 1 | 5 stream bus | 5 × 100000 × 0.75 KiB ÷ 1024 | 366 |
| 2 | DLQ (trần cảnh báo) | 5 × 1000 × 1 KiB ÷ 1024 (xa hơn mức này là sự cố, không phải trạng thái bình thường) | 5 |
| 3 | Khóa idempotency, bộ đếm, khóa, cache | ước lượng 200000 khóa × 0.3 KiB (**U**) | 64 |
| 4 | Bộ đệm đầu ra Pub/Sub | 4 kết nối subscribe × 16 MiB (ngưỡng cứng ở dòng 14 của §7.2) | 64 |
| 5 | Tổng | (1)+(2)+(3)+(4) | **499** |
| 6 | Biên phân mảnh | + 20 % của (5) | 599 |
| 7 | Trần cấu hình | `maxmemory` | 640 |
| 8 | Trần container | `mem_limit` của `redis` (§4.10) | 1024 |

Vượt 80 % `maxmemory` ⇒ cảnh báo ALR (doc 13); đạt trần ⇒ `noeviction` ⇒ từ chối ghi.

### 7.5 Stream, nhóm tiêu thụ và DLQ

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

### 7.6 Phong bì và mã hóa bản ghi stream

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
| 10 | `idempotency_key` | chuỗi ≤ 128 | có | khóa chống xử lý lặp (§7.9); xác định theo nội dung nghiệp vụ, không dùng giá trị ngẫu nhiên mới mỗi lần phát lại |
| 11 | `trace_id`, `traceparent` | chuỗi | khi có | liên kết vết; `traceparent` (55 ký tự theo W3C) là của span `bus.publish`; truyền nguyên vẹn qua bus; vắng thì bên nhận mở vết mới (§11.3 hàng 4) |
| 12 | `payload` | đối tượng | có | theo schema EVT-*; tên trường mang đơn vị (`depth_m`, `flow_pcu_h`); không chứa thông tin cá nhân |

Giới hạn: phong bì ≤ `HCOS_BUS_ENVELOPE_MAX_BYTES` = 65536 byte (**U**; biến đề xuất ở §13.3), vượt ⇒ producer **không** phát, lưu nội dung lớn ở artifact và đặt tham chiếu `artifact_ref` vào payload. Tiến hóa schema: thêm trường tùy chọn trong cùng `v1`; thay đổi phá vỡ ⇒ `v2` và phát kép ít nhất một pha (TST-CON-04).

### 7.7 Ngữ nghĩa phân phối và vòng tiêu thụ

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

### 7.8 Outbox

Mọi sự kiện bền do `svc-api` phát đi **cùng giao dịch** với thay đổi trạng thái (STD-65): ghi hàng vào `outbox_events` (bảng ở §5.5), không giao dịch hai pha MySQL–Redis. Một **relay** đọc bảng này và `XADD` vào stream.

| # | Hạng mục | Quy tắc |
|---|---|---|
| 1 | Nơi chạy | tiến trình nền trong `svc-api`; có thể chạy nhiều bản (mọi instance) nhờ khóa hàng, không cần leader. |
| 2 | Chu kỳ | mỗi `HCOS_BUS_OUTBOX_POLL_MS` = 250 ms; nếu lô đầy (`HCOS_BUS_OUTBOX_BATCH_COUNT` = 100) thì lặp ngay không chờ. |
| 3 | Chọn hàng | hàng `published_at` rỗng, **không còn hàng cũ hơn chưa phát cùng `run_id`** (hoặc cùng `stream` khi `run_id` rỗng) để giữ thứ tự theo run; sắp theo `id` tăng dần; khóa `FOR UPDATE SKIP LOCKED` ở mức cô lập `READ COMMITTED` (§5.8). |
| 4 | Phát | `XADD` vào `stream` của hàng với hai trường ở §7.6; thành công ⇒ đặt `published_at` = bây giờ; cả lô nằm trong một giao dịch. |
| 5 | Sập giữa chừng | sập sau `XADD` nhưng trước commit ⇒ lô được phát **lại**; bên tiêu thụ chống trùng theo `idempotency_key` (§7.9). Đây là hành vi **được thiết kế**, không phải lỗi. |
| 6 | Lỗi Redis | `XADD` lỗi ⇒ rollback lô, tăng `attempts`, lùi theo cấp số nhân từ 250 ms tới trần 5000 ms (**U**); `attempts` > 20 ⇒ cảnh báo ALR và giữ nguyên hàng (không bỏ). |
| 7 | Dọn | hàng đã phát được xóa sau `HCOS_RETENTION_RUN_DAYS` ngày hoặc 7 ngày nếu nhỏ hơn (**U**); tiến trình quét lưu giữ giữ khóa `hcos:lock:sweeper`. |
| 8 | Kiểm | TST-INT-04 (không phát trước commit, không mất khi chết giữa commit và phát, phát trùng có khóa idempotency), TST-INT-03 (trùng không áp hai lần), TST-INT-11 (kill Redis giữa lúc relay). |

### 7.9 Idempotency của bên tiêu thụ

Có hai cách; mỗi nhóm chọn **một** và ghi rõ ở bảng:

| # | Cách | Dùng cho | Quy tắc | Căn cứ |
|---|---|---|---|---|
| 1 | Bảng `consumed_events` ở MySQL | `api-run-state`, `api-audit`, `api-dset`, `ops-alerts` (nhóm của `svc-api`) | chèn (`consumer`, `idempotency_key`) **trong cùng giao dịch** với tác dụng phụ; trùng khóa ⇒ coi là đã xử lý ⇒ `XACK` không áp lại; hàng giữ `HCOS_BUS_IDEM_TTL_S` = 7 ngày rồi dọn. | §5.8 mục 7; STD-65 |
| 2 | Dựa vào trạng thái của chính consumer | `sim-workers`, `cortex` | `sim-workers`: nhận job `run.job.queued.v1` chỉ khi `run_id` chưa có thư mục trạng thái của worker; job đang chạy hoặc đã xong ⇒ `XACK` không làm gì. `cortex`: đầu vào học là tín hiệu thêm-vào có khóa `(run_id, tick, loại)`; trùng khóa ⇒ bỏ qua. Khóa phụ `hcos:idem:<nhóm>:<idempotency_key>` được đặt `NX` với TTL **sau** khi tác dụng phụ commit để lọc rẻ lần giao lại. | [01 §7.4]; **U**; VERIFY-BEFORE-USE |

Hệ quả: tác dụng phụ **phải** đủ an toàn khi chạy hai lần trong khoảng giữa commit và dấu đã xử lý (cách 2); đó là lý do mọi tác dụng phụ của `sim-workers` đi qua trạng thái run có chuyển trạng thái hợp lệ (E-API-003 khi trái sơ đồ).

### 7.10 Kênh thời gian thực và WebSocket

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
| 12 | Consumer chậm | hàng đợi gửi của mỗi kết nối ≤ `HCOS_API_WS_SEND_QUEUE_MAX_COUNT` = 16 lô (**U**; biến đề xuất ở §13.3; VERIFY-BEFORE-USE); đầy ⇒ bỏ delta cũ nhất và gửi `resync{snapshot_ref}` | [01 §7.4] |
| 13 | Tần số delta tới một kết nối | ≤ `HCOS_API_WS_DELTA_MAX_HZ` = 2. Khi trong một cửa sổ 500 ms đến nhiều hơn một lô từ kênh, `svc-api` **gộp** chúng thành một gói `delta` (giữ giá trị mới nhất theo cặp `field`+`id`); gói gộp mang `seq` = `seq` của lô cuối và trường tùy chọn `seq_from` = `seq` của lô đầu. Client coi là **khuyết** khi `seq_from` (hoặc `seq` nếu không có `seq_from`) khác `seq` của gói trước cộng 1. Trường `seq_from` là phần bổ sung tùy chọn của `v1` (ghi ở §13.4 để vá [01 §8.3]). | [01 §8.3]; **U** |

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

### 7.11 Spool khi Redis không khả dụng

Hành vi bắt buộc của [01 §11.3]: `svc-sim` đang chạy **tiếp tục**, ghi sự kiện bền vào spool cục bộ và đánh dấu `degraded`.

| # | Hạng mục | Quy định | Nhãn |
|---|---|---|---|
| 1 | Vị trí | `<HCOS_SIM_ARTIFACT_ROOT>/<run_id>/spool/events-<n>.ndjson` | T |
| 2 | Định dạng | mỗi dòng một phong bọc ở §7.6 kèm trường `stream`; xoay tệp khi đạt 16 MiB | **U**; VERIFY-BEFORE-USE |
| 3 | Thời hạn chịu đựng | tối đa `HCOS_SIM_SPOOL_MAX_S` = 60 s (biến đề xuất ở §13.3); quá hạn ⇒ **tạm dừng** run để không phình bộ nhớ và ghi `E-API-008` ở log | [01 §11.3]; **U** |
| 4 | Xả | Redis hồi phục ⇒ đọc tệp spool theo thứ tự `event_id` (ULID), `XADD` từng dòng, xóa tệp khi mọi dòng đã phát; phát lặp an toàn nhờ `idempotency_key` | [01 §11.3] |
| 5 | Kênh `hcos:rt:*` | **không** spool (không bền); sau khi nối lại máy khách `resync` | [01 §7.3] |
| 6 | Kiểm | TST-INT-11 ca "kill Redis" | |

### 7.12 Giao thức HTTP nội bộ giữa service

Mọi lời gọi nội bộ dùng HTTP trên mạng `net_back`, **không** công bố ra máy chủ. Xác thực bằng JWT dịch vụ ngắn hạn (§8.2).

| # | Mã | Từ → Đến | Đường dẫn | Phương thức an toàn lặp | Timeout | Lỗi |
|---|---|---|---|---|---|---|
| 1 | X3 | `svc-api` → `svc-sim` | `/internal/sim/v1` (API-SIM-01, API-SIM-02, API-SIM-03) | GET và POST có `Idempotency-Key` | theo §9.3 | `E-API-008` khi không tới được; lỗi nghiệp vụ trả problem+json giữ `code` gốc |
| 2 | X13 | `svc-api` → `svc-ingest` | `/api/v1/ingest/**` được `svc-api` chuyển tiếp (API-ING-01…04) | GET; POST có `Idempotency-Key` | theo §9.3 | `E-ING-001` khi không tới được; lỗi nghiệp vụ giữ `code` gốc |
| 3 | X15 | `svc-sim` → `svc-cortex` | API-CRT-01 mỗi bước đồng bộ | không thử lại (timeout ⇒ fallback tất định) | `HCOS_SIM_CORTEX_TIMEOUT_MS` = 2000 (**U**) | fallback + EVT-CRT-03 |
| 4 | X16 | `svc-api` → `svc-cortex` | API-CRT-02, API-CRT-03 | GET; POST có `Idempotency-Key` | theo §9.3 | `E-API-008` |

| # | Quy tắc chung | Nội dung |
|---|---|---|
| 1 | Tiêu đề bắt buộc | `Authorization: Bearer <JWT dịch vụ>`, `traceparent`, và `Idempotency-Key` cho POST tạo mới |
| 2 | Người dùng thay mặt | claim `act` trong JWT dịch vụ mang `sub` (ULID người dùng) và `role` của người gọi ban đầu; bên nhận **không** tin tiêu đề thường để biết người dùng (§8.2) |
| 3 | Phiên bản | đường dẫn `/internal/<svc>/v1`; đổi phá vỡ ⇒ `/v2` (CV-2) |
| 4 | Lỗi | problem+json như ngoài; `code` ∈ `E-*` giữ nguyên khi chuyển tiếp |
| 5 | Cổng quản trị | `/readyz` và `/metrics` ở **cổng quản trị** riêng (main + 10); không qua JWT dịch vụ nhưng chỉ nghe ở `net_back` |

### 7.13 Chế độ lỗi của bus

| # | Sự cố | Phát hiện | Hành vi | Mã hoặc sự kiện | Phục hồi |
|---|---|---|---|---|---|
| 1 | Redis chết | lỗi kết nối, `readyz` đỏ | theo [01 §11.3]: `svc-api` từ chối tạo run; `svc-sim` ghi spool (§7.11) | E-API-008 | Redis lên ⇒ relay outbox và xả spool; consumer đuổi kịp |
| 2 | Redis đầy bộ nhớ | `OOM command not allowed` | `noeviction` ⇒ ghi bị từ chối; producer coi như Redis lỗi | E-API-008; cảnh báo ALR | tăng `maxmemory` hoặc giải phóng DLQ; xem §7.4 |
| 3 | AOF hỏng | Redis không khởi động | khôi phục từ bản sao lưu (§10); sự kiện của `svc-api` phát lại từ outbox những hàng còn trong thời hạn dọn | – | kiểm TST-INT-11 |
| 4 | Consumer tụt hậu | `lag` tăng, `pending` tăng | cảnh báo; không ép; thêm worker nếu là `sim-workers` | ALR (doc 13) | đuổi kịp hoặc phát lại từ DLQ |
| 5 | DLQ tăng | độ dài DLQ > 1000 | cảnh báo; quản trị viên xem API-OPS-02 | ALR (doc 13) | sửa nguyên nhân rồi API-OPS-03 |
| 6 | Bản ghi giao hai lần | `consumed_events` hoặc khóa idem báo trùng | bỏ qua, đếm metric giao lại | – | không cần |
| 7 | Mất tin `hcos:rt:*` | `seq` nhảy | client gửi `resync` và nhận snapshot | – | tự phục hồi |
| 8 | Lệch đồng hồ giữa service | `wall_time` đảo chiều | không ảnh hưởng nghiệp vụ (dùng `sim_time_s`, ID ULID); chỉ ảnh hưởng hiển thị và TTL | cảnh báo ALR khi lệch > 5 s (**U**) | đồng bộ NTP của máy chủ |

### 7.14 Kiểm chứng và benchmark BM-BUS-01

| # | Kiểm | Mục tiêu | Ngưỡng đạt | Chạy ở | Nhãn |
|---|---|---|---|---|---|
| 1 | TST-INT-03 | at-least-once, trùng không áp hai lần, DLQ sau 5 lần, `MAXLEN` được tôn trọng, đúng thứ tự theo stream | tất cả ca xanh; 0 mất; 0 áp trùng | integration / G0 | T |
| 2 | TST-INT-11 | kill Redis, MySQL, Mongo, worker, Cortex; hành vi suy giảm đúng [01 §11.3] | mọi ca xanh | integration / G0 | T |
| 3 | TST-SEC-03; TST-INT-06 | WebSocket: origin lạ, thiếu token, token hết hạn, vượt hạn mức, khung sai cấu trúc, fan-out đúng | bắt tay bị từ chối; mã đóng đúng bảng §7.10 | integration / G1 | T |
| 4 | TST-CON-04 | tiến hóa schema phong bì | thêm trường tùy chọn không phá consumer cũ; `v2` phát kép | contract / G0 | T |
| 5 | BM-BUS-01 (thông lượng) | thông lượng bền | ≥ 2000 sự kiện/s (bản ghi 1 KiB) trong 10 phút, 0 mất | benchmark / G1 | **U**; VERIFY-BEFORE-USE |
| 6 | BM-BUS-01 (độ trễ) | độ trễ `XADD` → bắt đầu xử lý | p95 ≤ 50 ms, p99 ≤ 200 ms ở 1000 sự kiện/s | benchmark / G1 | **U**; VERIFY-BEFORE-USE |
| 7 | BM-BUS-01 (bộ nhớ) | xác nhận ngân sách §7.4 | RSS Redis ≤ 80 % `maxmemory` ở tải của (5) | benchmark / G1 | **U**; VERIFY-BEFORE-USE |

---

## 8. Bảo mật ở mức tham số

Mục này chốt **thuật toán, thời hạn, thuộc tính cookie, ngưỡng và quy tắc kiểm** cho xác thực, phiên, phân quyền, đầu vào từ ngoài và bí mật. Mô hình đe dọa và kiểm soát bắt buộc nằm ở [01 §11.1]; mức tham chiếu OWASP ASVS L2 (REQ-N-06). Nhãn: **T** chuẩn hoặc nguồn kỹ thuật đã nêu, **U** khởi điểm chưa đo (kèm `VERIFY-BEFORE-USE`; chốt ở P1-AUT-01 (thư viện Argon2id), P1-AUT-02 (xác thực) và P1-SEC-01 (ánh xạ ASVS)). Tự cài mật mã là **cấm** (RUL-32): chỉ dùng thư viện đã pin ở §1.3 (`jose` cho JWT; thư viện Argon2id do P1-AUT-01 chốt, ASM-25).

### 8.1 Mã thông báo, khóa ký và JWKS

Bốn loại mã thông báo, mỗi loại một công dụng và một nơi giữ:

| # | Loại | Định dạng | Thời hạn | Nơi giữ phía client | Nơi giữ phía server | Cấp bởi | Kiểm bởi |
|---|---|---|---|---|---|---|---|
| 1 | Access token | JWS compact, ES256, `typ` = `at+jwt` (RFC 9068, **T**) | `HCOS_USER_JWT_ACCESS_TTL_S` = 900 s | trình duyệt: cookie `hcos_at` (HttpOnly, §8.3); client khác: tiêu đề `Authorization: Bearer` | không lưu (không trạng thái); chỉ có danh sách thu hồi phiên ngắn hạn (§8.2) | API-AUTH-02, API-AUTH-03 | guard của `svc-api` |
| 2 | Refresh token | chuỗi **mờ** 256 bit ngẫu nhiên từ nguồn ngẫu nhiên mật mã của hệ điều hành (32 byte), mã hóa base64url không đệm (43 ký tự) | `HCOS_USER_JWT_REFRESH_TTL_S` = 604800 s mỗi token; trần tuyệt đối của họ `HCOS_USER_JWT_FAMILY_MAX_TTL_S` = 2592000 s (biến đề xuất, §13.3) | trình duyệt: cookie `hcos_rt` (HttpOnly, giới hạn đường dẫn); client khác: do client tự giữ | **chỉ băm** SHA-256 (64 ký tự hex) ở `refresh_tokens.token_hash` (§5.5) | API-AUTH-02, API-AUTH-03 | `svc-api` (§8.2) |
| 3 | CSRF token | chuỗi ngẫu nhiên 128 bit, base64url không đệm (22 ký tự) | bằng thời hạn access token | cookie `hcos_csrf` (đọc được bởi JavaScript) và tiêu đề `X-CSRF-Token` | không lưu; băm SHA-256 của nó nằm trong claim `cxh` của access token | cùng lúc với access token | guard CSRF (§8.3) |
| 4 | JWT dịch vụ | JWS compact, ES256, `typ` = `svc+jwt` | `HCOS_SVC_JWT_TTL_S` = 60 s | trong bộ nhớ của bên gọi | không lưu | bên gọi (`svc-api`, `svc-sim`) | bên nhận (§8.6) |

**Access token: tiêu đề và claim.**

| # | Trường | Giá trị | Ghi chú |
|---|---|---|---|
| 1 | `alg` | `ES256` cố định | danh sách thuật toán chấp nhận chỉ có một phần tử; `none`, `HS*`, `RS*`, `PS*`, `EdDSA` bị từ chối |
| 2 | `typ` | `at+jwt` | khác ⇒ từ chối (chống dùng nhầm JWT dịch vụ làm access token) |
| 3 | `kid` | dấu vân tay RFC 7638 (SHA-256) của khóa công khai, base64url | suy ra từ khóa, **không** gán cứng (STD-85); chỉ tra trong tập khóa nội bộ (dòng 1 của bảng khóa dưới) |
| 4 | `iss` | `HCOS_USER_JWT_ISSUER` (`hcos-api`) | so khớp chính xác |
| 5 | `aud` | `HCOS_USER_JWT_AUDIENCE` (`hcos-api`) | so khớp chính xác; chuỗi đơn, không mảng |
| 6 | `sub` | `users.id` (UUID v7, 36 ký tự) | |
| 7 | `role` | một trong `viewer`, `analyst`, `planner`, `admin` | ảnh chụp tại thời điểm cấp; thao tác đặc quyền không tin claim này (§8.9) |
| 8 | `fam` | `refresh_token_families.id` | khóa thu hồi phiên (§8.2) |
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
| 7 | Thu hồi phiên | khóa `hcos:auth:revoked:<fam>` **không** tồn tại ở Redis (§8.2) | 401 E-AUTH-002 |
| 8 | Quyền | theo §8.9 | 403 E-AUTH-003 |

Khi Redis không khả dụng ở bước 7: route **chỉ đọc** được phép (fail-open, ghi nhật ký `auth.revocation_check_skipped` mức `warn` và đếm metric); route thay đổi trạng thái và route `admin` trả 503 E-API-008 (fail-closed). Lý do: thu hồi là kiểm soát bổ sung (access token đã tự hết hạn ≤ 900 s), còn thao tác ghi đã bị chặn khi Redis hỏng ([01 §11.3]). **U**; VERIFY-BEFORE-USE.

**Khóa ký và JWKS.**

| # | Hạng mục | Quy định | Nhãn |
|---|---|---|---|
| 1 | Tập khóa xác minh | một khóa ký hiện hành (`HCOS_USER_JWT_SIGNING_KEY_FILE`) cộng các khóa **công khai** chỉ-xác-minh ở `HCOS_USER_JWT_RETIRED_KEY_FILES` (khóa đã nghỉ, và khóa sắp dùng khi đang xoay vòng) | T |
| 2 | Loại khóa | ECDSA đường cong P-256, khóa riêng PKCS#8 PEM, khóa công khai SPKI PEM; sinh bằng `tools/security` | T |
| 3 | Điểm cuối JWKS | API-AUTH-05 `GET /.well-known/jwks.json` (không tiền tố); trả JWK Set gồm **mọi** khóa của dòng 1: `kty` = `EC`, `crv` = `P-256`, `x`, `y`, `use` = `sig`, `alg` = `ES256`, `kid`; không có thành phần riêng | T |
| 4 | Bộ nhớ đệm | `Cache-Control: public, max-age=300` (hằng số nội bộ) | **U**; VERIFY-BEFORE-USE |
| 5 | Ai dùng JWKS | client bên ngoài muốn tự kiểm access token; `svc-api` **không** tự gọi HTTP tới JWKS của mình (đọc thẳng tập khóa ở dòng 1) | T |
| 6 | Xoay vòng (ba pha, tránh lệch giữa các bản chạy song song) | **Pha 1**: thêm khóa công khai mới vào `HCOS_USER_JWT_RETIRED_KEY_FILES` của **mọi** bản `svc-api`, triển khai xong. **Pha 2**: đổi `HCOS_USER_JWT_SIGNING_KEY_FILE` sang khóa mới; khóa cũ chuyển vào danh sách chỉ-xác-minh. **Pha 3**: sau ít nhất 2 × `HCOS_USER_JWT_ACCESS_TTL_S` = 1800 s kể từ pha 2, gỡ khóa cũ. Chu kỳ ≤ 90 ngày (§3.12). | **U**; VERIFY-BEFORE-USE |
| 7 | Lộ khóa ký | thu hồi trước: đổi khóa ký **ngay**, **gỡ** khóa lộ khỏi danh sách xác minh (mọi access token cũ chết, người dùng đăng nhập lại), rồi điều tra (STD-85; [AGENTS_RULES §8.3]) | T |

### 8.2 Phiên, xoay vòng refresh token và thu hồi

Một **họ** (`refresh_token_families`) là một phiên đăng nhập; mỗi lần làm mới tạo token kế nhiệm trong cùng họ (bảng ở §5.5; khóa và mức cô lập ở §5.8 dòng 2).

| # | Sự kiện | Điều kiện | Hành vi | Lỗi |
|---|---|---|---|---|
| 1 | Đăng nhập thành công (API-AUTH-02) | mật khẩu đúng, `is_active` = 1, không đang khóa mềm (§8.5) | tạo họ (`expires_at` = bây giờ + `HCOS_USER_JWT_FAMILY_MAX_TTL_S`), token đầu tiên (băm lưu ở `refresh_tokens`), access token mới; trình duyệt nhận ba cookie (§8.3); `users.last_login_at` cập nhật; ghi audit `auth.login` (outcome `success`) | – |
| 2 | Làm mới (API-AUTH-03), token hợp lệ | băm có trong `refresh_tokens`; `used_at` rỗng; token chưa quá `expires_at`; họ chưa thu hồi, chưa quá hạn; người dùng còn `is_active` | trong **một giao dịch** (§5.8 dòng 2): đặt `used_at`, chèn token kế nhiệm có `expires_at` = nhỏ hơn của (`issued_at` + `HCOS_USER_JWT_REFRESH_TTL_S`) và `expires_at` của họ, đặt `replaced_by_id`, cập nhật `last_rotated_at`; cấp access token và CSRF token mới | – |
| 3 | Làm mới, token đã dùng (tái sử dụng) | `used_at` khác rỗng | thu hồi **cả họ** (`revoked_reason` = `reuse_detected`), **commit**, đặt khóa thu hồi (dòng 7), xóa cookie, ghi audit `auth.refresh` (outcome `denied`, `error_code` E-AUTH-004) và nhật ký mức `warn`, đếm metric; rồi trả lỗi | 401 E-AUTH-004 |
| 4 | Làm mới, token không hợp lệ | không có băm trong bảng, đã quá hạn, họ đã thu hồi hoặc quá hạn, người dùng bị vô hiệu | xóa cookie; không thu hồi thêm gì | 401 E-AUTH-002 |
| 5 | Đăng xuất (API-AUTH-04) | access token hợp lệ | thu hồi họ hiện tại (`revoked_reason` = `logout`), đặt khóa thu hồi, xóa cookie; idempotent (gọi lại trả 204) | – |
| 6 | Quản trị viên đổi vai trò hoặc vô hiệu hóa người dùng (API-USR-02) | – | thu hồi **mọi** họ còn hiệu lực của người đó (`revoked_reason` = `admin`) và đặt khóa thu hồi cho từng họ; người đó đăng nhập lại để nhận vai trò mới | – |
| 7 | Danh sách thu hồi phiên ở Redis | khi thu hồi bất kỳ họ nào | `SET hcos:auth:revoked:<fam>` với giá trị là lý do, TTL = `HCOS_USER_JWT_ACCESS_TTL_S` + `HCOS_USER_JWT_CLOCK_SKEW_S` = 930 s (sau thời điểm đó mọi access token của họ đã tự hết hạn) | – |
| 8 | Dọn dẹp | họ và token đã hết hạn hoặc thu hồi | bộ quét lưu giữ (§10) xóa sau `HCOS_RETENTION_TOKEN_DAYS` = 30 ngày | – |
| 9 | Đổi mật khẩu | **không có** điểm cuối ở [01 §8.2]; lý do `password_change` được giữ chỗ cho bản vá sau | ghi ở §13.5 | – |

Hai quy tắc đi kèm:

1. **Không có thời gian ân hạn** cho token vừa xoay (đúng §5.8): hai yêu cầu làm mới đồng thời bằng cùng một token sẽ làm yêu cầu thứ hai bị coi là tái sử dụng. Do đó client `web` **phải** làm mới theo kiểu một luồng (single-flight) trong một thẻ và giữa các thẻ bằng khóa chia sẻ của trình duyệt (Web Locks API, **T**) hoặc kênh phát tin giữa các thẻ; chỉ một thẻ gọi API-AUTH-03 tại một thời điểm, các thẻ khác chờ rồi dùng cookie mới. Nếu TST-E2E cho thấy phát hiện tái sử dụng nhầm, bổ sung ân hạn 10 giây (điểm mở, §13.5).
2. **Cách phát token cho client không phải trình duyệt.** API-AUTH-02 và API-AUTH-03 nhận trường tùy chọn `token_delivery` ∈ `cookie` (mặc định), `body`. Với `body`, phản hồi chứa `access_token`, `refresh_token`, `expires_in` trong thân JSON, **không** đặt cookie, access token không có claim `cxh`; làm mới nhận `refresh_token` trong thân. Phản hồi có `Cache-Control: no-store`. Trường này là phần bổ sung của hợp đồng ở [01 §8.2] (ghi ở §13.4).

Làm mới và đăng xuất khi đang có kết nối WebSocket: mỗi chu kỳ ping (`HCOS_API_WS_PING_INTERVAL_S`) `svc-api` kiểm bằng một lệnh đọc gộp các khóa `hcos:auth:revoked:<fam>` của các kết nối do bản chạy đó giữ; họ bị thu hồi ⇒ đóng kết nối mã `4401` (§7.10). Khi `exp` của access token dùng lúc bắt tay đã qua, kết nối đóng mã `4401`.

### 8.3 Cookie, CSRF, CORS và kiểm Origin

**Cookie** (đặt bởi `svc-api`; `web`, `ops-console` và API **phải cùng site** để `SameSite=Strict` hoạt động, §3.5):

| # | Tên | Nội dung | `HttpOnly` | `Secure` | `SameSite` | `Path` | `Max-Age` | `Domain` |
|---|---|---|---|---|---|---|---|---|
| 1 | `hcos_at` | access token | có | `HCOS_API_COOKIE_SECURE` | `Strict` | `/` | 900 | `HCOS_API_COOKIE_DOMAIN` (trống ⇒ chỉ gắn host) |
| 2 | `hcos_rt` | refresh token | có | `HCOS_API_COOKIE_SECURE` | `Strict` | `/api/v1/auth` | 604800 hoặc phần còn lại của họ nếu nhỏ hơn | như trên |
| 3 | `hcos_csrf` | CSRF token | **không** | `HCOS_API_COOKIE_SECURE` | `Strict` | `/` | 900 | như trên |

Quy tắc chung: `HCOS_API_COOKIE_SECURE=false` bị từ chối khi `HCOS_ENV` là `ci` hoặc `prod-like` (§3.1 mục 7); xóa cookie bằng `Max-Age=0` cùng thuộc tính; **không** dùng tiền tố `__Host-` ở MVP vì `dev` chạy HTTP (ứng viên cứng hóa, §8.12); token **không** bao giờ nằm trong `localStorage`, `sessionStorage`, URL hay chuỗi truy vấn; ứng dụng `web` không đọc được access token (chỉ gọi API-AUTH-06 để biết người dùng và vai trò).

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
| 1 | Nguồn được phép | đúng các origin trong `HCOS_API_PUBLIC_ORIGINS`; `*` bị từ chối ở mọi môi trường (§3.1 mục 7); origin lạ ⇒ không có tiêu đề CORS (trình duyệt tự chặn) |
| 2 | `Access-Control-Allow-Origin` | chỉ khi origin yêu cầu nằm trong danh sách: bằng đúng origin đó; luôn kèm `Vary: Origin` |
| 3 | `Access-Control-Allow-Credentials` | `true` |
| 4 | Phương thức cho phép | `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `OPTIONS` |
| 5 | Tiêu đề yêu cầu cho phép | `Content-Type`, `Authorization`, `Idempotency-Key`, `X-CSRF-Token`, `If-None-Match`, `traceparent` |
| 6 | Tiêu đề phản hồi lộ ra | `RateLimit-Limit`, `RateLimit-Remaining`, `RateLimit-Reset`, `Retry-After`, `ETag`, `traceparent` |
| 7 | `Access-Control-Max-Age` | 600 s (**U**; VERIFY-BEFORE-USE) |
| 8 | Phản hồi preflight | 204, không thân, không đi qua xác thực nhưng vẫn đếm vào giới hạn tốc độ theo IP |

### 8.4 Mật khẩu: Argon2id

| # | Hạng mục | Giá trị | Căn cứ |
|---|---|---|---|
| 1 | Thuật toán | Argon2id, phiên bản 0x13 | T (RFC 9106) |
| 2 | Bộ nhớ | `HCOS_ARGON2_MEMORY_KIB` = 65536 (64 MiB); **không bao giờ** dưới 19456 KiB | **U**; sàn OWASP là **T** |
| 3 | Số vòng lặp | `HCOS_ARGON2_ITERATIONS_COUNT` = 3; sàn 2 | **U**; sàn **T** |
| 4 | Song song | `HCOS_ARGON2_PARALLELISM_COUNT` = 1; sàn 1 | **U**; sàn **T** |
| 5 | Muối | 16 byte từ nguồn ngẫu nhiên mật mã, **mỗi** mật khẩu một muối | T |
| 6 | Độ dài băm | 32 byte | T |
| 7 | Dạng lưu | chuỗi PHC: `$argon2id$v=19$m=<KiB>,t=<n>,p=<n>$<muối base64>$<băm base64>` ở `users.password_hash` (≤ 255 ký tự, §5.5) | T |
| 8 | Tham số do ai chốt | P1-AUT-01 đo trên máy tham chiếu (ASM-10) và chọn bộ nhớ lớn nhất sao cho một lần băm nằm trong 150–500 ms; không được xuống dưới sàn ở dòng 2–4 | **U**; VERIFY-BEFORE-USE |
| 9 | Băm lại khi đăng nhập | sau khi xác minh đúng, nếu tham số trong chuỗi PHC khác cấu hình hiện hành thì băm lại và cập nhật (cùng giao dịch với `last_login_at`) | T |
| 10 | Đồng thời | tối đa `HCOS_AUTH_HASH_CONCURRENCY_COUNT` = 2 lần băm cùng lúc mỗi bản `svc-api` (biến đề xuất, §13.3; bộ nhớ đỉnh 2 × 64 = 128 MiB so với trần 1024 MiB của container, §4.10); yêu cầu vượt hạn chờ trong hàng đợi tối đa 5 s rồi trả 503 E-API-008 | **U**; VERIFY-BEFORE-USE |
| 11 | Đồng đều thời gian | email không tồn tại hoặc tài khoản bị vô hiệu vẫn chạy **một** lần xác minh Argon2id với chuỗi PHC giả cố định cùng tham số; phản hồi cùng mã, cùng thông điệp (E-AUTH-001) | T (chống dò tài khoản) |
| 12 | Chính sách mật khẩu | độ dài ≥ `HCOS_AUTH_PASSWORD_MIN_LENGTH_COUNT` = 12 ký tự và ≤ `HCOS_AUTH_PASSWORD_MAX_LENGTH_COUNT` = 128 (hai biến đề xuất, §13.3); chuẩn hóa Unicode NFKC trước khi băm; **không** áp quy tắc thành phần ký tự; từ chối nếu thuộc danh sách mật khẩu phổ biến cục bộ (nguồn danh sách chốt ở P1-AUT-01) hoặc trùng phần tên của email | **U**; VERIFY-BEFORE-USE (hướng dẫn NIST SP 800-63B là **T**) |
| 13 | Hạt tiêu (pepper) | không dùng ở MVP | hạng mục dời lại, §8.12 |
| 14 | Chuẩn hóa email | cắt khoảng trắng, NFKC, hạ chữ thường; phần tên miền chuyển Punycode (IDNA); kết quả ở `users.email_norm` | **U**; VERIFY-BEFORE-USE |
| 15 | Quản trị viên đầu tiên | `HCOS_API_BOOTSTRAP_ADMIN_EMAIL` và `HCOS_API_BOOTSTRAP_ADMIN_PASSWORD_FILE` chỉ có tác dụng khi chưa có `admin` hoạt động; mật khẩu băm Argon2id như thường; sau lần chạy đầu phải gỡ khỏi môi trường (còn đặt ⇒ nhật ký `warn`) | [03 §3.5] |
| 16 | Không có | luồng quên mật khẩu, đổi mật khẩu, MFA ở MVP | ghi ở §13.5 |

### 8.5 Chống dò mật khẩu: bộ đếm và khóa mềm

Hai lớp độc lập: **giới hạn tốc độ theo IP** (§8.7) và **khóa mềm theo tài khoản** (mục này). Bộ đếm nằm ở Redis (§7.4 dòng 8 và 9), **không** ở MySQL (§5.5). Khóa tài khoản dùng băm SHA-256 của `email_norm` (không lưu email rõ ở Redis) và áp dụng **cả khi email không tồn tại**, để phản hồi không lộ tài khoản có thật.

| # | Hạng mục | Quy tắc | Biến |
|---|---|---|---|
| 1 | Đếm | mỗi lần đăng nhập sai: tăng `hcos:auth:fail:acct:<sha256>` (đặt lại TTL = `HCOS_AUTH_LOCK_MAX_S` sau mỗi lần sai); mỗi lần đăng nhập đúng: xóa khóa đó | `HCOS_AUTH_LOCK_MAX_S` = 900 |
| 2 | Ngưỡng | khi bộ đếm đạt `HCOS_AUTH_LOCK_THRESHOLD_COUNT` = 5 (số lần sai **liên tiếp**) thì bắt đầu khóa | **U** |
| 3 | Thời gian khóa | với lần sai thứ c ≥ 5: mức n = c − 5 + 1; thời gian khóa = nhỏ hơn của (`HCOS_AUTH_LOCK_BASE_S` × 2^(n−1)) và `HCOS_AUTH_LOCK_MAX_S`; chuỗi kết quả: 60, 120, 240, 480, 900, 900, … giây | `HCOS_AUTH_LOCK_BASE_S` = 60 (**U**) |
| 4 | Lưu khóa | `SET hcos:auth:lock:acct:<sha256>` = n, TTL = thời gian khóa | |
| 5 | Khi đang khóa | mọi lần thử (kể cả mật khẩu đúng) trả ngay 429 E-AUTH-006 kèm `Retry-After` = TTL còn lại; **không** chạy Argon2id (không tốn CPU) | |
| 6 | Xóa khóa | khi hết TTL; không có lệnh gỡ khóa thủ công ở MVP (quản trị viên chờ hoặc ghi điểm mở §13.5) | |
| 7 | Nhật ký | ghi audit `auth.login` (outcome `denied`, `error_code`; `details` chứa băm email rút gọn 12 ký tự đầu, **không** chứa email rõ) và `auth.lock` (`details.level` = n) khi bắt đầu khóa; IP ghi ở dạng đã cắt (`client_ip_trunc`, §5.5); không ghi mật khẩu | |
| 8 | Đăng ký (API-AUTH-01) | không có khóa mềm; chịu giới hạn theo IP (§8.7); email đã tồn tại ⇒ 400 E-API-001 (chấp nhận khả năng dò email ở đăng ký, giảm nhẹ bằng giới hạn IP; ghi ở §13.5) | |
| 9 | Rủi ro chấp nhận | kẻ tấn công cố ý sai 5 lần để khóa nạn nhân tối đa 900 s mỗi lượt; giảm nhẹ bằng trần 900 s và giới hạn theo IP | RISK ở [14] |

**IP và đồng hồ.** Địa chỉ IP lấy từ kết nối trực tiếp; chỉ khi `HCOS_API_TRUST_PROXY_COUNT` > 0 mới đọc `X-Forwarded-For`, bỏ đúng số tầng đó từ **cuối** danh sách (đặt sai ⇒ giả mạo IP, §3.5). IPv6 được gộp theo tiền tố /64 khi đếm (**U**; VERIFY-BEFORE-USE). Mọi TTL tính bằng đồng hồ của Redis, không dùng đồng hồ của `svc-api`.

### 8.6 JWT dịch vụ và xác thực giữa service

Gọi HTTP nội bộ (X3, X13, X15, X16; §7.12) xác thực bằng JWT dịch vụ ngắn hạn. Khóa riêng nằm ở bên gọi (`HCOS_SVC_JWT_SIGNING_KEY_FILE`; chỉ `svc-api` và `svc-sim` có), khóa công khai của các bên gọi được tin nằm ở bên nhận (`HCOS_SVC_JWT_TRUSTED_KEY_FILES`, dạng `bên_gọi=tệp`).

| # | Hạng mục | Quy định |
|---|---|---|
| 1 | Tiêu đề | `alg` = `ES256`, `typ` = `svc+jwt`, `kid` = dấu vân tay RFC 7638 |
| 2 | `iss` | tên service gọi: `svc-api` hoặc `svc-sim` |
| 3 | `aud` | tên service nhận: `svc-sim`, `svc-ingest` hoặc `svc-cortex`; bên nhận từ chối `aud` khác tên mình |
| 4 | `sub` | bằng `iss` |
| 5 | `act` | khi thay mặt người dùng: đối tượng `{sub: users.id, role}` của người gọi ban đầu; bên nhận dùng `act` (không dùng tiêu đề thường) để biết người dùng và vai trò, và vẫn kiểm quyền theo §8.9 |
| 6 | `iat`, `nbf`, `exp` | `exp` = `iat` + `HCOS_SVC_JWT_TTL_S` = 60 s; dung sai lệch đồng hồ dùng `HCOS_USER_JWT_CLOCK_SKEW_S` = 30 s |
| 7 | `jti` | ULID mới mỗi token; ghi vào nhật ký, **không** chống phát lại ở MVP (mạng `net_back` là `internal`, thời hạn 60 s; hạng mục dời lại ở §8.12) |
| 8 | Khóa được tin | `svc-sim` tin `svc-api`; `svc-ingest` tin `svc-api`; `svc-cortex` tin `svc-api` và `svc-sim` (§3.12); `iss` phải khớp với khóa tin tương ứng |
| 9 | Tạo token | bên gọi tạo mới khi thiếu hoặc còn dưới 10 s hiệu lực, dùng lại trong cùng cửa sổ |
| 10 | Xoay vòng | hai pha: thêm khóa công khai mới vào bên nhận trước, đổi khóa ký sau, gỡ khóa cũ sau ≥ 2 × `HCOS_SVC_JWT_TTL_S`; chu kỳ ≤ 180 ngày (§3.12) |
| 11 | Cổng quản trị | `/readyz` và `/metrics` ở cổng quản trị riêng (cổng chính + 10), chỉ nghe ở mạng nội bộ, không công bố ra máy chủ (§4.5); **không** qua JWT dịch vụ nên **không** được chứa dữ liệu nghiệp vụ |
| 12 | Token nguồn dữ liệu ngoài | `ing_token_<source_id>` (§3.12) chỉ được gắn vào yêu cầu tới đúng host trong `sources.allowed_hosts` của nguồn đó; không ghi ra nhật ký (che tiêu đề `Authorization`, `X-Api-Key`); không gửi sang host khác sau chuyển hướng |

### 8.7 Giới hạn tốc độ bảo vệ xác thực

Thuật toán, định dạng tiêu đề `RateLimit-*` và hành vi khi Redis hỏng ở §9.2; ở đây chỉ chốt **khóa đếm** và **lớp** nào bảo vệ xác thực. Giá trị mặc định lấy từ biến ở §3.5 (`HCOS_RL_*`).

| # | Lớp | Khóa đếm (`hcos:rl:<phạm vi>:<chủ thể>:<cửa sổ>`) | Biến | Giá trị mặc định | Vượt hạn ⇒ |
|---|---|---|---|---|---|
| 1 | Điểm cuối xác thực công khai (API-AUTH-01, 02, 03) | theo IP (IPv6 gộp /64) | `HCOS_RL_IP_PUBLIC_PER_MIN` | 10 mỗi phút | 429 E-API-006 + `Retry-After` |
| 2 | Người dùng đã xác thực | theo `sub` | `HCOS_RL_USER_PER_MIN` | 120 mỗi phút | 429 E-API-006 |
| 3 | Tạo run | theo `sub` | `HCOS_RL_USER_RUN_CREATE_PER_H` | 10 mỗi giờ | 429 E-API-006 |
| 4 | Kết nối WebSocket mới | theo IP | `HCOS_RL_IP_WS_CONNECT_PER_MIN` | 20 mỗi phút | từ chối bắt tay 429 |
| 5 | Khóa mềm theo tài khoản | theo băm email | §8.5 | 5 lần sai liên tiếp | 429 E-AUTH-006 |

Thứ tự kiểm khi đăng nhập: giới hạn IP (dòng 1) → khóa tài khoản (§8.5 dòng 5) → Argon2id. Điểm cuối lỗi hoặc preflight CORS cũng tính vào dòng 1 hoặc dòng 2 theo việc đã xác thực hay chưa.

### 8.8 Tiêu đề bảo mật HTTP và CSP

Tiêu đề do **ứng dụng** đặt (một nguồn sự thật); proxy `edge` chấm dứt TLS nhưng **không** ghi đè nội dung chúng (§4.11 dòng 7). HSTS chỉ phát khi có TLS tới trình duyệt, tức khi `HCOS_API_COOKIE_SECURE=true` (luật chéo ở §3.1 mục 7 buộc `true` ở `ci` và `prod-like`).

**`svc-api`** (mọi phản hồi):

| # | Tiêu đề | Giá trị | Ghi chú |
|---|---|---|---|
| 1 | `Strict-Transport-Security` | `max-age=31536000; includeSubDomains` | không `preload` ở MVP |
| 2 | `X-Content-Type-Options` | `nosniff` | |
| 3 | `Content-Security-Policy` | `default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'` | API chỉ trả dữ liệu, không trả trang |
| 4 | `X-Frame-Options` | `DENY` | bổ sung cho `frame-ancestors` ở trình duyệt cũ |
| 5 | `Referrer-Policy` | `no-referrer` | |
| 6 | `Cross-Origin-Resource-Policy` | `same-site` | |
| 7 | `Cross-Origin-Opener-Policy` | `same-origin` | |
| 8 | `Permissions-Policy` | `camera=(), microphone=(), geolocation=(), payment=(), usb=()` | **U**; VERIFY-BEFORE-USE |
| 9 | `Cache-Control` | `no-store` cho API-AUTH-01…06 và mọi phản hồi chứa token; kết quả của run `completed` theo [01 §8.1] (`immutable`, kèm `ETag`); còn lại `no-cache` | |
| 10 | `Content-Type` | luôn có `charset=utf-8`; lỗi là `application/problem+json` | |
| 11 | Không phát | `Server`, `X-Powered-By` | tắt ở framework |

**`web` và `ops-console`** (Next.js; cấu hình theo [01 §9.1]: không Server Actions, tối ưu ảnh tắt, không `rewrites`, tắt tiêu đề `X-Powered-By`; quy tắc cổng xác thực ở §8.9). Tiêu đề 1, 2, 4, 7, 8 như bảng trên; `Referrer-Policy` là `strict-origin-when-cross-origin`. **CSP** (mỗi yêu cầu có nonce 128 bit ngẫu nhiên; cách gắn nonce vào Next.js chốt ở P1-UI-03 theo tài liệu Next.js đã pin, **U**):

| # | Chỉ thị CSP | Giá trị | Ghi chú |
|---|---|---|---|
| 1 | `default-src` | `'self'` | |
| 2 | `script-src` | `'self' 'nonce-<mỗi yêu cầu>' 'strict-dynamic'` | không `'unsafe-inline'`; `'unsafe-eval'` chỉ ở `dev` cho công cụ nạp nóng, **cấm** ở `test`, `ci`, `prod-like` |
| 3 | `style-src` | `'self' 'nonce-<mỗi yêu cầu>'` | nếu khung giao diện buộc phải có kiểu nội tuyến thì hạ xuống `'unsafe-inline'` **chỉ** cho `style-src`, kèm EV ở [14] (**U**; VERIFY-BEFORE-USE) |
| 4 | `img-src` | `'self' data: blob:` cộng origin ô bản đồ lấy từ `HCOS_PUBLIC_MAP_STYLE_URL` (trống ⇒ không thêm) | **U** |
| 5 | `font-src` | `'self'` | |
| 6 | `connect-src` | `'self'` cộng origin của `HCOS_PUBLIC_API_BASE_URL` và của `HCOS_PUBLIC_WS_URL` (và origin ô bản đồ nếu có) | giá trị sinh từ biến cấu hình, không viết tay |
| 7 | `worker-src` | `'self' blob:` | bản đồ và 3D dùng worker |
| 8 | `frame-ancestors` | `'none'` | |
| 9 | `base-uri` | `'self'` | |
| 10 | `form-action` | `'self'` | |
| 11 | `object-src` | `'none'` | |
| 12 | `upgrade-insecure-requests` | chỉ ở `prod-like` | |
| 13 | Báo cáo vi phạm | chưa bật (`report-to` dời lại) | §8.12 |

Quy tắc kiểm: bộ kiểm tra tiêu đề chạy trên ba service ở `ci` và đòi **đúng** giá trị của hai bảng trên; thiếu hoặc khác ⇒ đỏ (thuộc phạm vi TST-SEC-02 mở rộng; điểm mở ở §13.5).

### 8.9 Phân quyền và kiểm soát truy cập đối tượng

Nguyên tắc **deny-by-default** (ADR-012): quyền được kiểm **ở service**, không dựa vào giao diện hay phần mềm trung gian của Next.js làm cổng duy nhất (EV-012).

| # | Bước (theo thứ tự) | Quy tắc | Thất bại ⇒ |
|---|---|---|---|
| 1 | Danh sách route | khi khởi động, `svc-api` đối chiếu mọi route đã đăng ký với bảng API ở [01 §8.2]; route **không** khai báo vai trò tối thiểu, hoặc không có trong bảng, ⇒ **ứng dụng không khởi động** | lỗi khởi động |
| 2 | Xác thực | §8.1 (hoặc JWT dịch vụ §8.6 cho route `internal`) | 401 E-AUTH-002 |
| 3 | Vai trò | thứ tự `viewer` < `analyst` < `planner` < `admin`; route đòi vai trò tối thiểu theo cột "Vai trò tối thiểu" của [01 §8.2]; route `public` không cần token; `service` và `internal` chỉ có ở mạng nội bộ | 403 E-AUTH-003 (`reason` = `role`) |
| 4 | Đối tượng | theo ma trận [01 §8.4]: quyền trên đối tượng của **người khác** (kịch bản nháp, run) chỉ có ở `planner` và `admin` (đọc tất cả, hủy mọi run); `analyst` chỉ thao tác trên đối tượng có `owner_id` bằng `sub`; `viewer` chỉ đọc kịch bản `published` và kết quả | **404 E-API-002** (không lộ đối tượng có tồn tại), không dùng 403 |
| 5 | Trạng thái | thao tác phải hợp sơ đồ vòng đời (§5.8 dòng 3) | 409 E-API-003 |
| 6 | Thao tác đặc quyền | route `admin` và API-USR-02, API-OPS-03, API-ING-01 đọc `users.role` và `is_active` từ MySQL **tại thời điểm yêu cầu** (không tin claim `role`) | 403 E-AUTH-003 |

**Đổi vai trò (API-USR-02).** Vai trò hợp lệ: `viewer`, `analyst`, `planner`, `admin`. Bị từ chối bằng 403 E-AUTH-005 khi: người gọi tự đổi vai trò của chính mình; đổi hoặc vô hiệu hóa quản trị viên hoạt động **cuối cùng**; vai trò không thuộc tập hợp lệ (khi đó là 400 E-API-001). Cập nhật dùng khóa lạc quan `row_version` (§5.8 dòng 3); mọi lần đổi ghi `audit_log` (`user.role_change`) và thu hồi phiên theo §8.2 dòng 6.

**Kiểm thử sinh từ ma trận.** Bộ test (TST-SEC-01) sinh tự động mọi cặp (vai trò × route × quan hệ sở hữu) từ [01 §8.2] và [01 §8.4]; chỉ cặp được phép mới thành công, mọi cặp khác bị từ chối đúng mã ở bảng trên. Không có ngoại lệ viết tay.

### 8.10 Đầu vào từ ngoài: SSRF, kích thước, tệp nén, tiêm nhiễm

**Chống SSRF cho `svc-ingest`** ([01 §11.1]; TST-SEC-07, TST-SEC-08). Job nạp (API-ING-01) chỉ nhận `source_id` của một nguồn đã đăng ký (bảng `sources`, §5.6); **không** nhận URL tùy ý từ người dùng (có URL ⇒ 400 E-API-001). Địa chỉ gốc của yêu cầu là `sources.base_url`.

```text
FETCH(nguồn, đường_dẫn_tương_đối):
  F1. url = base_url của nguồn + đường_dẫn_tương_đối; giao thức phải là https
      (http chỉ ở HCOS_ENV = test); cổng phải là 443 hoặc cổng khai ở nguồn
  F2. tên máy phải khớp CHÍNH XÁC (chữ thường) một phần tử của sources.allowed_hosts;
      không so khớp hậu tố; tên không có dấu chấm và các hậu tố .local .localhost .internal bị chặn
      trước khi phân giải
  F3. phân giải DNS một lần; MỌI địa chỉ trả về phải qua bảng chặn (nếu HCOS_ING_ALLOW_PRIVATE_IP = false);
      có một địa chỉ bị chặn ⇒ từ chối cả tên (không chọn địa chỉ "an toàn" còn lại)
  F4. kết nối thẳng tới địa chỉ đã kiểm (ghim IP; chống đổi DNS giữa lúc kiểm và lúc nối);
      SNI và tiêu đề Host là tên gốc; xác minh chứng chỉ TLS theo tên máy, không bao giờ tắt xác minh
  F5. không tự động theo chuyển hướng; nếu nhận 3xx: tối đa HCOS_ING_FETCH_MAX_REDIRECTS_COUNT bước,
      mỗi bước chạy lại F1–F4 với URL mới, và tên máy mới phải thuộc sources.allowed_hosts của CHÍNH nguồn đó
  F6. đọc thân theo luồng và đếm byte; vượt HCOS_ING_FETCH_MAX_BYTES hoặc tổng thời gian vượt
      HCOS_ING_FETCH_TIMEOUT_MS ⇒ hủy ngay, lỗi E-ING-002
  F7. kiểm giấy phép của nguồn (cổng ở [01 §11.2]); giấy phép không cho phép ⇒ E-ING-003
```

Đích bị chặn (tên ngoài danh sách, địa chỉ trong bảng chặn, chuyển hướng sang host lạ) ⇒ E-ING-004 (job `failed`, không thử lại). Bảng chặn (**T**: sổ địa chỉ dùng đặc biệt của IANA):

| # | Họ | Dải | Lý do |
|---|---|---|---|
| 1 | IPv4 | `0.0.0.0/8`, `127.0.0.0/8` | mạng "này", loopback |
| 2 | IPv4 | `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` | riêng (RFC 1918) |
| 3 | IPv4 | `100.64.0.0/10` | CGNAT (RFC 6598) |
| 4 | IPv4 | `169.254.0.0/16` | link-local, gồm điểm cuối metadata `169.254.169.254` |
| 5 | IPv4 | `192.0.0.0/24`, `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`, `198.18.0.0/15` | giao thức IETF, tài liệu, thử hiệu năng |
| 6 | IPv4 | `224.0.0.0/4`, `240.0.0.0/4` | multicast, dành riêng (gồm `255.255.255.255`) |
| 7 | IPv6 | `::/128`, `::1/128` | không xác định, loopback |
| 8 | IPv6 | `::ffff:0:0/96`, `64:ff9b::/96` | IPv4-mapped và NAT64: lấy địa chỉ IPv4 bên trong rồi kiểm theo dòng 1–6 |
| 9 | IPv6 | `fc00::/7` | địa chỉ cục bộ duy nhất (gồm metadata `fd00:ec2::254`) |
| 10 | IPv6 | `fe80::/10`, `ff00::/8`, `100::/64`, `2001:db8::/32` | link-local, multicast, discard-only, tài liệu |

**Giới hạn tải và giải nén** (`svc-ingest`; hằng số nội bộ **U**, VERIFY-BEFORE-USE, trừ hai trần có biến):

| # | Hạng mục | Giá trị |
|---|---|---|
| 1 | Trần tải một lần | `HCOS_ING_FETCH_MAX_BYTES` = 104857600 (100 MiB) |
| 2 | Thời gian tải | `HCOS_ING_FETCH_TIMEOUT_MS` = 30000 |
| 3 | Định dạng nén cho phép | `.gz`, `.zip` (khai theo nguồn); định dạng khác ⇒ E-ING-005 |
| 4 | Tổng dung lượng sau giải nén | ≤ 4 × `HCOS_ING_FETCH_MAX_BYTES` (400 MiB); tỉ lệ nén tối đa 100:1 (chống bom giải nén); vượt ⇒ hủy, E-ING-002 |
| 5 | Mục trong `.zip` | ≤ 10000; đường dẫn tuyệt đối, chứa `..` hoặc liên kết tượng trưng ⇒ từ chối cả tệp (E-ING-005) |
| 6 | Kiểm kiểu nội dung | `Content-Type` phản hồi phải khớp kiểu khai ở nguồn; lệch ⇒ E-ING-005 |
| 7 | Dữ liệu sau nạp | số không hữu hạn (NaN, ±∞), âm ở đại lượng không âm, sai đơn vị: E-DAT-001…004 ([02 §13.2]); dấu vân tay lược đồ mới của nguồn đã có ⇒ cảnh báo trôi lược đồ (§5.6) |

**Tiêm nhiễm và đầu vào API** ([01 §11.1]; TST-SEC-04):

| # | Mối đe dọa | Kiểm soát | Kiểm |
|---|---|---|---|
| 1 | SQL injection | truy vấn tham số hóa qua Prisma/Sequelize; tên cột và hướng sắp xếp chỉ từ danh sách cho phép; **cấm** truy vấn thô nếu chưa qua rà soát R-REV | TST-SEC-04 |
| 2 | NoSQL (toán tử `$`) | bộ lọc Mongo dựng ở server từ trường có kiểu; khóa chứa `$` hoặc dấu chấm trong đầu vào người dùng bị từ chối (400 E-API-001); lược đồ Mongoose chặt (§6.6) | TST-SEC-04 |
| 3 | Trường lạ, gán hàng loạt | mỗi DTO chỉ nhận trường khai báo; trường lạ ⇒ 400 E-API-001 | TST-SEC-04 |
| 4 | Ô nhiễm nguyên mẫu | khóa `__proto__`, `constructor`, `prototype` trong thân JSON bị từ chối; độ sâu JSON tối đa 32 (**U**) | TST-SEC-04 |
| 5 | Thân quá lớn | `HCOS_API_BODY_LIMIT_BYTES` = 2097152 và `HCOS_API_SCENARIO_MAX_BYTES` = 1048576 ⇒ 413 E-API-005 | TST-SEC-08 |
| 6 | Kiểu nội dung | route chỉ nhận `application/json` (trừ route tải tệp khai riêng); khác ⇒ 415 E-API-007 | TST-SEC-04 |
| 7 | Duyệt đường dẫn | đường dẫn tệp **chỉ** dựng từ ID đã kiểm bằng biểu thức chính quy (ULID 26 ký tự, UUID 36 ký tự) dưới gốc cố định (`HCOS_*_ROOT`); không có đoạn đường dẫn do người dùng cung cấp | TST-SEC-04 |
| 8 | XSS | React thoát ký tự mặc định; cấm chèn HTML thô từ dữ liệu người dùng (quy tắc lint); nếu cần hiển thị markdown thì qua bộ lọc HTML và danh sách thẻ cho phép (**U**); CSP là lớp thứ hai (§8.8) | TST-E2E (G1) |
| 9 | Công thức trong bảng tính | ô xuất CSV hoặc bảng tính bắt đầu bằng `=`, `+`, `-`, `@`, tab hoặc CR được thêm tiền tố `'` | **U**; VERIFY-BEFORE-USE |
| 10 | Tiêm nhật ký | nhật ký là JSON có cấu trúc; ký tự điều khiển trong giá trị bị thoát | TST-SEC-06 |
| 11 | ReDoS | không nhận biểu thức chính quy từ người dùng; bộ kiểm dùng mẫu tuyến tính | **U** |
| 12 | Prompt injection (LLM) | LLM ngoài vòng điều khiển; đầu ra là dữ liệu không tin cậy qua cùng bộ kiểm; người xác nhận trước khi công bố | TST-AI-05 |

### 8.11 Bí mật, nhật ký, kiểm toán và dữ liệu cá nhân

**Bí mật** (danh mục, nguồn và xoay vòng ở §3.12; RUL-32, STD-85):

| # | Quy tắc | Nội dung |
|---|---|---|
| 1 | Nạp | chỉ qua biến `_FILE` trỏ tới tệp bí mật gắn chỉ-đọc ở `/run/secrets` (§4.7); đọc một lần lúc khởi động; xoay vòng ⇒ khởi động lại có kiểm soát (cuốn chiếu) |
| 2 | Sinh | chỉ do `tools/security` sinh bằng nguồn ngẫu nhiên mật mã của hệ điều hành: mật khẩu ≥ 32 ký tự ngẫu nhiên từ bảng 62 ký tự (≥ 190 bit); khóa theo §8.1; **cấm** tự chọn bằng tay |
| 3 | Cấm xuất hiện ở | image, Git (kể cả `.env.example`, chỉ có tên và giá trị giả), dòng lệnh, giá trị biến môi trường (chỉ `_FILE`), nhật ký, URL và chuỗi truy vấn, thông điệp lỗi, thuộc tính trace, nhãn metric |
| 4 | Quét | `secret-scan` ở pre-commit và CI trên mã nguồn, `.env.example` và các lớp của image (§12); phát hiện ⇒ thu hồi và xoay vòng **trước**, gỡ khỏi lịch sử sau (TST-SEC-05) |
| 5 | Quyền tệp | chỉ chủ sở hữu (hoặc nhóm) đọc, đọc được bởi UID của container (§3.12) |
| 6 | Sao lưu | tệp bí mật **không** nằm trong bản sao lưu dữ liệu (§10); khôi phục không tạo lại bí mật |

**Che dữ liệu trong nhật ký, trace và metric** (TST-SEC-06). Bộ che chạy ở lớp nhật ký chung (STD-74), theo **tên khóa** (không phân biệt hoa thường) và theo **mẫu giá trị**:

| # | Loại | Nội dung | Thay bằng |
|---|---|---|---|
| 1 | Tên khóa hoặc tiêu đề | `password`, `passwd`, `secret`, `token`, `access_token`, `refresh_token`, `authorization`, `cookie`, `set-cookie`, `x-csrf-token`, `x-api-key`, `api_key`, `private_key`, `client_secret`, `jwt` | `[REDACTED]` |
| 2 | Mẫu giá trị | chuỗi dạng JWT (ba đoạn base64url bắt đầu bằng `eyJ`); khối PEM khóa riêng | `[REDACTED]` |
| 3 | Định danh cá nhân | `email`: chỉ ghi băm SHA-256 rút gọn 12 ký tự đầu; `display_name`: không ghi; địa chỉ IP: cắt (IPv4 giữ 3 byte đầu, IPv6 giữ 48 bit đầu, **U**) | băm hoặc bản cắt |
| 4 | Thông điệp lỗi trả ra ngoài | không chứa ngăn xếp, SQL, đường dẫn nội bộ, token, bí mật (§9.1.1) | thông điệp chung |

**Kiểm toán** (`audit_log`, chỉ thêm, giữ `HCOS_RETENTION_AUDIT_DAYS` = 365 ngày; bảng ở §5.5). Cột `action` có dạng `<đối_tượng>.<động_từ>`, cột `outcome` ∈ `success`, `denied`, `error`. Các hành động **bắt buộc** phải ghi (ngoài quy tắc chung "mọi thay đổi trạng thái" của [01 §8.4]):

| # | `action` | `outcome` và `error_code` | `details` (không PII, không bí mật) |
|---|---|---|---|
| 1 | `auth.register` | `success`; `denied` (E-API-001, E-API-006) | – |
| 2 | `auth.login` | `success`; `denied` (E-AUTH-001, E-AUTH-006) | băm email rút gọn; số lần sai hiện tại |
| 3 | `auth.refresh` | `success`; `denied` (E-AUTH-004 khi tái sử dụng, E-AUTH-002) | `fam` |
| 4 | `auth.logout` | `success` | `fam` |
| 5 | `auth.lock` | `success` | `level` (mức khóa n), thời gian khóa |
| 6 | `user.role_change` | `success`; `denied` (E-AUTH-005) | vai trò cũ, vai trò mới, `target_user_id` |
| 7 | `user.deactivate` | `success`; `denied` (E-AUTH-005) | `target_user_id` |
| 8 | `scenario.publish` | `success`; `denied` | `scenario_id`, số phiên bản |
| 9 | `run.create`, `run.cancel` | `success`; `denied` | `run_id` |
| 10 | `flag.update` | `success` | tên cờ, giá trị cũ và mới |
| 11 | `dlq.replay` | `success`; `error` | `stream`, số bản ghi phát lại |
| 12 | `ingest.job_create` | `success`; `denied` (E-ING-003, E-ING-004) | `source_id` |

**Dữ liệu cá nhân** (REQ-N-07; [01 §11.2] là ràng buộc thiết kế, không phải tư vấn pháp lý, ASM-21). MVP chỉ xử lý dữ liệu cá nhân của **tài khoản người dùng**; dân số mô phỏng là dữ liệu tổng hợp (ADR-029).

| # | Nhóm | Trường | Nơi lưu | Giữ | Xóa hoặc ẩn danh |
|---|---|---|---|---|---|
| 1 | Định danh tài khoản | `users.email`, `display_name` | MySQL `hcos_core` | đến khi xóa tài khoản | ẩn danh hóa (§5.5): `email` đổi thành `deleted-<id>@invalid`, các trường khác về `NULL`, `is_active` = 0; không xóa hàng vì `audit_log` tham chiếu |
| 2 | Chứng thực | `password_hash`; băm refresh token | MySQL `hcos_core` | token: `HCOS_RETENTION_TOKEN_DAYS` = 30 ngày sau hết hạn hoặc thu hồi | `password_hash` về `NULL` khi ẩn danh hóa; bộ quét xóa token |
| 3 | Siêu dữ liệu mạng | IP | `audit_log.client_ip_trunc` (đã cắt); bộ đếm Redis dùng khóa băm hoặc khóa IP có TTL ≤ 900 s | audit 365 ngày; nhật ký ứng dụng `HCOS_RETENTION_APPLOG_DAYS` = 14 ngày | bộ quét lưu giữ (§10) |
| 4 | Hành vi | `audit_log` | MySQL `hcos_core` | 365 ngày | bộ quét lưu giữ |
| 5 | Báo cáo công dân (P9) | vị trí làm tròn lưới 100 m, đồng ý, TTL 90 ngày (**U**) | theo [01 §11.2]; DPIA trước G4 | 90 ngày | quyền xóa theo [01 §11.2] |

### 8.12 Hạng mục cứng hóa dời lại

Các hạng mục sau **không** làm ở MVP; mỗi hạng mục có điều kiện kích hoạt cụ thể, nếu không đủ điều kiện thì không bật (tránh cấu hình nửa vời).

| # | Hạng mục | Vì sao dời | Điều kiện kích hoạt | Nơi ghi |
|---|---|---|---|---|
| 1 | TLS cho Redis (`HCOS_REDIS_TLS_MODE=required`), MongoDB (`net.tls.mode`), MySQL (`require_secure_transport`) | mạng `net_back` và `net_data` là `internal`, một máy chủ Docker | có service chạy ngoài máy chủ Compose hoặc mạng không còn cô lập | ADR mới |
| 2 | mTLS giữa service thay cho JWT dịch vụ | JWT ES256 60 s đủ cho mạng `internal` | triển khai nhiều máy chủ, hoặc yêu cầu của G4 | ADR mới |
| 3 | Chống phát lại JWT dịch vụ bằng `jti` | thời hạn 60 s, mạng nội bộ | mạng nội bộ không còn tin cậy | ADR mới |
| 4 | Tiền tố cookie `__Host-` | `dev` chạy HTTP | mọi môi trường (kể cả `dev` qua `edge`) có TLS | §8.3 |
| 5 | Hạt tiêu (pepper) cho Argon2id, khóa trong KMS hoặc HSM | không có KMS ở MVP | yêu cầu pháp lý hoặc hợp đồng | ADR mới |
| 6 | MFA và passkey cho `admin` | ngoài phạm vi API-AUTH-01…06 | trước G4 (người dùng thật) | §13.5 |
| 7 | WAF và chống bot ở `edge` | chưa công khai | G4 | §13.5 |
| 8 | Báo cáo vi phạm CSP (`report-to`) | chưa có nơi nhận | có bộ thu thập log vận hành ở [13] | §8.8 |
| 9 | Kiểm tra mật khẩu lộ qua dịch vụ ngoài | không gửi dữ liệu ra ngoài (ASM-22; [01 §11.2]) | chỉ dùng danh sách cục bộ | §8.4 |

### 8.13 Kiểm chứng

| # | Kiểm soát | Bộ kiểm | Ca bắt buộc | Ngưỡng đạt | Chạy ở |
|---|---|---|---|---|---|
| 1 | Deny-by-default, RBAC, sở hữu đối tượng (§8.9) | TST-SEC-01 | ma trận sinh từ [01 §8.2] × [01 §8.4]; route chưa khai báo ⇒ không khởi động | 0 cặp lệch; mã lỗi đúng (403 E-AUTH-003, 404 E-API-002) | integration / G0 |
| 2 | JWT và phiên (§8.1, §8.2) | TST-SEC-02 | `alg=none`; HS256 ký bằng khóa công khai (nhầm khóa); `kid` lạ; `jku`, `jwk`, `x5u` trong tiêu đề; sai `iss`, `aud`, `typ`; hết hạn; `nbf` tương lai; sửa payload; chữ ký DER thay vì R‖S; token đã thu hồi (`fam`); tái sử dụng refresh token | mọi ca bị từ chối bằng 401 E-AUTH-002 hoặc E-AUTH-004; họ bị thu hồi khi tái sử dụng; token hợp lệ được chấp nhận | integration / G0 |
| 3 | Luồng xác thực, khóa mềm (§8.2, §8.5) | TST-UNIT-12 | đăng ký, đăng nhập, làm mới, đăng xuất, `me`; 5 lần sai ⇒ khóa 60 s rồi 120 s, 240 s, …, trần 900 s; đăng nhập đúng xóa bộ đếm; email không tồn tại cùng phản hồi và cùng độ trễ trong dung sai | đúng chuỗi 60/120/240/480/900 s; chênh lệch độ trễ giữa email có và không có ≤ 20 % (**U**; VERIFY-BEFORE-USE) | unit + integration / G0 |
| 4 | Cookie, CSRF, CORS, tiêu đề (§8.3, §8.8) | TST-SEC-02 mở rộng; TST-SEC-03 cho Origin của WebSocket | thiếu hoặc sai `X-CSRF-Token`; `cxh` không khớp; Origin lạ, vắng, `null`; origin có tiền tố trùng; kiểm tiêu đề ở `svc-api`, `web`, `ops-console` | 403 E-AUTH-003 đúng `reason`; mọi tiêu đề đúng giá trị | integration / G0 (điểm mở §13.5) |
| 5 | WebSocket (§7.10) | TST-SEC-03; TST-INT-06 | origin lạ, thiếu token, token hết hạn, vượt hạn mức nối | bắt tay bị từ chối; mã đóng đúng bảng §7.10 | integration / G1 |
| 6 | Tiêm nhiễm (§8.10) | TST-SEC-04 | tải trọng SQL, toán tử `$`, `__proto__`, đường dẫn `..` | không thay đổi truy vấn; từ chối đúng mã | integration / G0 |
| 7 | Bí mật (§8.11) | TST-SEC-05 | quét mã nguồn, `.env.example`, lớp image | 0 bí mật hoạt động; mọi nghi ngờ giả có ghi phân loại | supply / G0 |
| 8 | Che nhật ký (§8.11) | TST-SEC-06 | ca PII và token tổng hợp qua mọi API và bộ điều hợp LLM | 0 PII, token, bí mật trong nhật ký, trace, metric | integration / G4 |
| 9 | SSRF (§8.10) | TST-SEC-07 | địa chỉ ở mọi dòng của bảng chặn (gồm dạng thập phân, thập lục phân, IPv4-mapped IPv6); đổi DNS giữa lúc kiểm và nối; chuyển hướng sang host lạ hoặc sang địa chỉ riêng | mọi ca bị chặn bằng E-ING-004; không có kết nối ra ngoài danh sách | integration / G0 |
| 10 | Allowlist, giấy phép, giới hạn tải (§8.10) | TST-SEC-08 | nguồn ngoài danh sách, giấy phép bị chặn, tải vượt trần, hết thời gian, bom giải nén, `.zip` có `..` | E-ING-002, E-ING-003, E-ING-004, E-ING-005 đúng ca | integration / G0 |
| 11 | Chuỗi cung ứng và container (§4.9) | TST-SEC-09 | khóa phiên bản, digest image, quét lỗ hổng, chính sách `postinstall` | không dùng thẻ `latest`; phụ thuộc mới có rà soát; ngưỡng lỗ hổng **U** | supply / G0 |
| 12 | Tham số Argon2id (§8.4) | benchmark tại P1-AUT-01 | đo một lần băm trên máy tham chiếu (ASM-10) | trong 150–500 ms và không dưới sàn OWASP; kết quả ghi vào EV ở [14] | benchmark / G0 |

---

## 9. Mã lỗi, giới hạn tốc độ, timeout, ngắt mạch

Mục này chốt **một danh mục mã lỗi `E-*` duy nhất** (62 mã đã có nghĩa; 27 mã gói ngành còn lại được giữ chỗ ở §9.1.5), rồi **giới hạn tốc độ** (§9.2), **thời hạn** (§9.3), **thử lại và idempotency** (§9.4), **ngắt mạch và suy giảm** (§9.5), **giới hạn kích thước và tải** (§9.6) và **kiểm chứng** (§9.7). Giá trị cụ thể lấy từ bảng biến ở §3 (tên `HCOS_*`); mục này chỉ thêm biến mới khi bắt buộc và ghi chúng ở §13.3. Nhãn: **T** chuẩn hoặc nguồn kỹ thuật đã nêu, **W** đã đối chiếu với tài liệu chuẩn công khai, **U** giá trị khởi điểm chưa đo (kèm `VERIFY-BEFORE-USE`), **C** đã chạy phép tính.

### 9.1 Danh mục mã lỗi

#### 9.1.1 Quy ước chung

| # | Quy ước | Nội dung |
|---|---|---|
| 1 | Phong bì lỗi HTTP | Mọi lỗi do `svc-api` trả có `Content-Type: application/problem+json` theo RFC 9457 (**W**) và các thành viên `type`, `title`, `status`, `code`, `detail`, `trace_id`; thêm `errors[]` hoặc `reason` khi mã yêu cầu. Không dùng `instance`. Khớp STD-70 |
| 2 | `type` | `urn:hcos:error:<slug>` với `<slug>` là cột "Slug" của mã; là định danh, không phải địa chỉ tra cứu; không dùng `about:blank` |
| 3 | `title` | chuỗi tiếng Anh cố định theo slug (ví dụ `Invalid request`), không đổi theo ngữ cảnh |
| 4 | `status` | bằng đúng mã trạng thái HTTP của phản hồi |
| 5 | `code` | một mã `E-<MIỀN>-<nnn>` của §9.1.3; riêng lỗi 500 không lường trước: `code` = `INTERNAL`, `type` = `urn:hcos:error:internal`, `detail` = `Internal error.`; chi tiết chỉ ở log (STD-74); mỗi lần 500 là một khuyết tật cần xử lý, không phải một mã trong danh mục |
| 6 | `detail` | thông điệp tiếng Anh theo mẫu ở cột "Thông điệp"; được thêm **giá trị giới hạn công khai** (ví dụ `2097152`); **không** chứa ngăn xếp, SQL, đường dẫn nội bộ, token, bí mật, email hay định danh của người khác (§8.11). Giao diện ánh xạ `code` sang câu địa phương (vi, en); **không** phân tích `detail` |
| 7 | `trace_id` | 32 ký tự thập lục phân của W3C Trace Context (**W**), luôn có, cùng giá trị với `traceparent` của yêu cầu |
| 8 | `errors[]` | chỉ cho lỗi kiểm hợp lệ (E-API-001, E-SIM-001, nhóm E-DAT, E-SPF-001, E-HAZ-001, E-HAZ-002, E-STR-001); mỗi phần tử `{pointer, detail}` và tùy chọn `code` (mã chi tiết hoặc mã ngành); `pointer` là JSON Pointer RFC 6901 (**W**) tới trường lỗi; tối đa 50 phần tử (**U**; VERIFY-BEFORE-USE), phần còn lại cắt và ghi `truncated` ở `detail` |
| 9 | `reason` | chỉ E-AUTH-003: `role`, `csrf` hoặc `origin` (§8.3, §8.9) |
| 10 | Tiêu đề kèm theo | 401 ⇒ `WWW-Authenticate: Bearer realm="hcos"` (RFC 9110 mục 15.5.2, **W**); 429 và 503 biết thời điểm thử lại ⇒ `Retry-After` là số giây nguyên (RFC 9110 mục 10.2.3, **W**); 429 thêm `RateLimit-*` (§9.2.3) |
| 11 | Một bộ lọc lỗi, log một lần | mỗi service có **một** bộ lọc lỗi ở biên sinh phản hồi và ghi log **một** lần ở mức của cột "Log"; tầng trong ném lỗi có mã và `cause`, không log lại (STD-40, STD-70) |
| 12 | Mức log | `info`: lỗi do yêu cầu, bình thường; `warn`: liên quan bảo mật, quá hạn mức hoặc từ chối nghiệp vụ cần theo dõi; `error`: sự cố hệ thống cần người xem. Mỗi lần phát tăng bộ đếm `error_code` theo mã (§11) |
| 13 | Lỗi không qua HTTP | lỗi của run, job ingest, bước mô phỏng được ghi ở `runs.error_code` hoặc `ingest_jobs.error_code` (§5.5, §5.6; `VARCHAR(16)` đủ cho mọi mã) và ở tải trọng sự kiện EVT-RUN-08, EVT-VAL-01, EVT-ING-01; cột "HTTP" của mã đó là `—` |
| 14 | Bí danh mã ngành | khi một mã ngành là bí danh của mã lõi (ví dụ E-SPF-002 là bí danh của E-SIM-010), `code` ở phản hồi và `runs.error_code` là **mã lõi**; mã ngành đi kèm ở `errors[].code` (HTTP) và trường `alias` của sự kiện và log. Mã ngành không có bí danh là `code` của chính nó |
| 15 | Nghĩa của cột "Thử lại" | `không`: lặp lại nguyên văn không đổi kết quả, phải sửa yêu cầu hay trạng thái; `có`: thử lại nguyên văn được sau thời gian chờ (`Retry-After` hoặc §9.4); `tùy`: điều kiện ghi trong ô; `—`: không phải phản hồi HTTP |

#### 9.1.2 Lớp lỗi và trạng thái HTTP

| # | Lớp | Trạng thái | Mã | Ý nghĩa với client |
|---|---|---|---|---|
| 1 | Yêu cầu sai cấu trúc | 400 | E-API-001 | sửa yêu cầu theo `errors[]` |
| 2 | Quá cỡ, sai kiểu nội dung | 413; 415 | E-API-005; E-API-007 | giảm cỡ; đổi `Content-Type` |
| 3 | Đúng cấu trúc nhưng sai nghĩa | 422 | E-API-004; E-SIM-001, 002, 008, 010, 011, 007 (lúc tạo run); nhóm E-DAT; E-ING-003, 004; E-SPF-001, 002, 003, 006; E-HAZ-001, 002, 004; E-STR-001, 004 | sửa nội dung; lặp lại nguyên văn vô ích |
| 4 | Chưa xác thực hoặc phiên hỏng | 401 | E-AUTH-001, 002, 004 | đăng nhập hoặc làm mới (§8.2) |
| 5 | Không đủ quyền | 403; 404 | E-AUTH-003, 005; E-API-002 | 403 khi đối tượng thấy được mà không đủ quyền; 404 khi không được phép biết đối tượng có tồn tại (BOLA, §8.9) |
| 6 | Xung đột trạng thái | 409 | E-API-003 | tải lại trạng thái rồi quyết định |
| 7 | Vượt giới hạn | 429 | E-API-006; E-AUTH-006 | chờ `Retry-After` |
| 8 | Phụ thuộc hỏng hoặc quá hạn | 503; 504 | E-API-008; E-ING-001; E-API-009 | thử lại có backoff theo §9.4 |
| 9 | Tính năng chưa bật | 501 | E-API-010 | không thử lại; chờ quản trị bật cờ |
| 10 | Khuyết tật không lường trước | 500 | `INTERNAL` | báo `trace_id` cho người vận hành |
| 11 | Chỉ ở run, job, sự kiện | — | E-SIM-003 đến 007, 009, 012, 013; E-VAL-001 đến 006; E-ING-002, 005, 006, 007; E-HAZ-003; E-SPF-004, 005; E-STR-002, 003 | đọc ở trạng thái run hoặc job và ở nhật ký sự kiện |

Nhãn: ngữ nghĩa các trạng thái theo RFC 9110 (**W**). Việc **gán** mã vào trạng thái là thiết kế của tài liệu này, kiểm bằng TST-CON-01 (OpenAPI và JSON Schema đồng bộ) khi P1-API-01 sinh hợp đồng.

#### 9.1.3 Danh mục 62 mã

Mỗi họ một bảng; ô đầu của hàng là nơi **định nghĩa duy nhất** của mã (RUL-12, RUL-18). "Chủ phát" là service tạo ra mã.

**a) Xác thực và API (16 mã)**

| ID | Slug | HTTP | Điều kiện phát | Chủ phát | Thử lại | Log | Thông điệp (`detail`) | Liên hệ |
|---|---|---|---|---|---|---|---|---|
| E-AUTH-001 | invalid-credentials | 401 | đăng nhập sai email hoặc mật khẩu; email không tồn tại; tài khoản bị vô hiệu (cùng mã, cùng thông điệp, cùng thời gian xử lý: §8.4 hàng 11) | svc-api | không | warn | `Invalid email or password.` | API-AUTH-02; §8.4; §8.5; TST-UNIT-12 |
| E-AUTH-002 | unauthenticated | 401 | thiếu, sai dạng, hết hạn hoặc bị thu hồi access JWT hoặc refresh token; JWT dịch vụ sai (§8.6); mọi bước của §8.1 dùng **một** mã, không nêu bước hỏng | svc-api; svc-sim; svc-ingest; svc-cortex | không (làm mới bằng refresh rồi gửi lại, §8.2) | info | `Authentication is required.` | API-AUTH-03; §8.1; §8.6; TST-SEC-02; TST-CON-02 |
| E-AUTH-003 | forbidden | 403 | đã xác thực nhưng thiếu quyền (`reason` = `role`); thiếu hoặc sai `X-CSRF-Token` ở yêu cầu dùng cookie (`reason` = `csrf`); `Origin` ngoài danh sách (`reason` = `origin`) | svc-api | không | warn | `Access to this resource is not allowed.` | §8.3; §8.9; TST-SEC-01; TST-SEC-02 (mở rộng: csrf và origin của HTTP); TST-SEC-03 (bắt tay WebSocket) |
| E-AUTH-004 | refresh-reuse | 401 | refresh token đã dùng (`used_at` khác `NULL`) bị trình lại ⇒ thu hồi cả họ (`revoked_reason` = `reuse_detected`), buộc đăng nhập lại | svc-api | không | warn | `The session is no longer valid. Sign in again.` | §8.2; §5.8 hàng 2; TST-SEC-02; TST-UNIT-12 |
| E-AUTH-005 | role-change-denied | 403 | đổi vai trò hoặc vô hiệu tài khoản bị từ chối: người gọi tự đổi vai của chính mình; hoặc thao tác khiến không còn `admin` hoạt động nào (§8.9) | svc-api | không | warn | `This role change is not allowed.` | API-USR-02; §8.9; TST-SEC-01 |
| E-AUTH-006 | soft-locked | 429 | tài khoản đang trong khóa mềm (từ `HCOS_AUTH_LOCK_THRESHOLD_COUNT` lần sai liên tiếp), kể cả email không tồn tại (§8.5); mọi lần thử trong thời gian khóa trả ngay, không chạy Argon2id | svc-api | có (sau `Retry-After` = thời gian khóa còn lại) | warn | `Too many attempts. Try again later.` | API-AUTH-02; §8.5; TST-UNIT-12 |
| E-API-001 | invalid-request | 400 | thân hoặc tham số sai lược đồ, kiểu hay miền; trường lạ ở đầu vào người dùng (STD-38); thiếu hoặc sai dạng `Idempotency-Key` ở POST tạo mới; `limit` > `HCOS_API_PAGE_SIZE_MAX_COUNT`; ensemble > `HCOS_API_ENSEMBLE_MAX_COUNT`; `cursor` hỏng; email đã đăng ký (§8.5 hàng 8); vai trò ngoài bốn vai; yêu cầu ingest chỉ có URL tùy ý thay vì nguồn đã khai báo (§8.10) | svc-api | không | info | `Request validation failed.` (kèm `errors[]`) | [01 §8.1]; §9.6; TST-CON-01 |
| E-API-002 | not-found | 404 | đối tượng không tồn tại **hoặc** người gọi không được phép biết nó tồn tại (BOLA: không phân biệt hai trường hợp) | svc-api | không | info | `Resource not found.` | §8.9; TST-SEC-01 |
| E-API-003 | state-conflict | 409 | chuyển trạng thái trái sơ đồ vòng đời của scenario, run hay job; `row_version` hoặc `If-Match` cũ; khóa idempotency trùng còn `in_progress` sau thời gian chờ 5 s | svc-api | tùy: sau khi tải lại trạng thái; riêng `in_progress` thì có | info | `The resource state conflicts with this request.` | API-SCN-04; §5.7; §5.8 hàng 3 và 4; TST-INT-01 |
| E-API-004 | idempotency-mismatch | 422 | `Idempotency-Key` đã dùng với yêu cầu có `request_sha256` khác | svc-api | không (đổi khóa) | info | `Idempotency-Key was already used with a different request.` | [01 §8.1]; §5.8 hàng 4; §9.4.3; TST-CON-01 |
| E-API-005 | payload-too-large | 413 | thân yêu cầu > `HCOS_API_BODY_LIMIT_BYTES` (2097152) hoặc JSON kịch bản > `HCOS_API_SCENARIO_MAX_BYTES` (1048576) | svc-api | không | info | `Request body exceeds {limit} bytes.` | [01 §12.5]; [01 §11.1]; §9.6 |
| E-API-006 | rate-limited | 429 | vượt một lớp giới hạn tốc độ của §9.2; vượt `HCOS_API_RUN_MAX_CONCURRENT_COUNT` run đang hoạt động của người; hàng đợi run toàn hệ thống đầy (`HCOS_API_RUN_QUEUE_MAX_COUNT`); vượt tốc độ thông điệp WebSocket | svc-api | có (sau `Retry-After`) | warn | `Rate limit exceeded.` | §9.2; §5.8 hàng 5; [01 §12.5] |
| E-API-007 | unsupported-media-type | 415 | `Content-Type` khác `application/json` ở route nhận JSON (trừ route tải tệp khai riêng) | svc-api | không | info | `Unsupported media type.` | §8.10; TST-SEC-04 |
| E-API-008 | dependency-unavailable | 503 | một lần gọi phụ thuộc (Redis, MySQL, MongoDB, `svc-sim`, `svc-cortex`, LLM) thất bại hoặc quá hạn **và** đã hết số lần thử cho phép; ngắt mạch đang mở (§9.5); hàng đợi băm Argon2id chờ quá 5 s (§8.4); Redis trả `NOPERM` (§7.3) | svc-api | có (backoff §9.4; `Retry-After` nếu biết) | error | `A required dependency is unavailable.` | [01 §11.3]; §5.7; §9.5; TST-INT-11 |
| E-API-009 | deadline-exceeded | 504 | hết **ngân sách thời gian của cả yêu cầu** (`HCOS_API_REQUEST_TIMEOUT_MS` hoặc thời hạn riêng của route, §9.3) trước khi có kết quả, kể cả khi phụ thuộc còn đang xử lý | svc-api | tùy: GET có; POST chỉ khi có `Idempotency-Key` | error | `The request deadline was exceeded.` | §9.3; §9.4; TST-INT-11 |
| E-API-010 | feature-disabled | 501 | tính năng chưa bật: cờ `llm.parse.enabled` tắt hoặc `HCOS_API_CORTEX_URL` trống (API-SCN-08, API-CRT-02, API-CRT-03) | svc-api | không | info | `This feature is not enabled.` | API-SCN-08; §3.5 |

**b) Mô phỏng (13 mã)**

| ID | Slug | HTTP | Điều kiện phát | Chủ phát | Thử lại | Log | Thông điệp (`detail`) | Liên hệ |
|---|---|---|---|---|---|---|---|---|
| E-SIM-001 | scenario-invalid | 422 | kịch bản đúng lược đồ nhưng sai nghĩa: tham số ngoài miền (ví dụ hệ số vùng $m\notin[0,3]$), cấu hình pha xung đột hoặc thiếu pha, tham chiếu tới đối tượng không có | svc-api (kiểm khi tạo); svc-sim (preflight) | không | info | `Scenario is invalid.` (kèm `errors[]`) | API-SCN-01; TST-UNIT-16 |
| E-SIM-002 | dataset-hash-mismatch | 422 | băm tập dữ liệu không khớp `manifest` khi nạp ⇒ **từ chối khởi động run** | svc-sim (preflight) | không (nạp lại tập dữ liệu) | error | `Dataset integrity check failed.` | API-RUN-01; [01 §11.3]; TST-INT-05 |
| E-SIM-003 | invariant-retries-exhausted | — | vẫn vi phạm bất biến sau **3** lần chia đôi Δt ⇒ run `failed`, giữ checkpoint cuối | svc-sim | — (chạy lại hoặc phát lại) | error | `Run failed: invariant violation persisted after 3 step halvings.` | [01 §11.3]; EVT-VAL-01; EVT-RUN-08; §9.1.4 |
| E-SIM-004 | cfl-unsatisfiable | — | điều kiện CFL (INV-02) không thỏa ở bước con nhỏ nhất | svc-sim | — | error | `Run failed: CFL condition cannot be satisfied.` | INV-02; TST-INV-02 |
| E-SIM-005 | static-no-convergence | — | chế độ tĩnh vượt số vòng lặp tối đa (200, **U**, [02 §4.3]) mà chưa hội tụ | svc-sim | — | error | `Static solve did not converge.` | [02 §4.3] |
| E-SIM-006 | checkpoint-invalid | — | checkpoint không dùng được để tiếp tục hoặc phát lại: sai băm, sai phiên bản lược đồ, thiếu phần (§10.4); ở `API-RUN-05` và `API-RUN-06` trả 422 | svc-sim | — | error | `Checkpoint is invalid.` | §10.4; EVT-RUN-08 |
| E-SIM-007 | resource-budget-exceeded | 422 | ước lượng tài nguyên khi tạo run vượt ngân sách (HTTP 422), kể cả ước lượng dung lượng đĩa vượt `HCOS_SIM_RUN_DISK_QUOTA_MIB` hoặc đĩa đã ≥ `HCOS_RETENTION_DISK_STOP_RATIO` (§10.5.4); lúc chạy: RSS > `HCOS_SIM_WORKER_RAM_LIMIT_MIB` (4096), thời gian thật > `HCOS_SIM_RUN_MAX_WALL_S` (14400), dung lượng thư mục của run ≥ `HCOS_SIM_RUN_DISK_QUOTA_MIB`, đĩa ≥ `HCOS_RETENTION_DISK_HARD_RATIO` hoặc hết bậc suy giảm sau E-VAL-005 ⇒ dừng sạch, giữ checkpoint | svc-sim | không (thu nhỏ vùng hoặc độ phân giải; với đĩa: chờ bộ quét giải phóng chỗ) | error | `Resource budget exceeded.` | REQ-N-17; INV-05; [01 §11.3]; TST-INV-05 |
| E-SIM-008 | intervention-out-of-bounds | 422 | can thiệp vượt giới hạn an toàn của shield: nâng $v_f$ quá $v_{f,\max}$ của cạnh; $\lvert\Delta G_i\rvert>10$ s hoặc $\lvert\Delta C\rvert>15$ s (**U**, [02 §3.3.1]); `MOD-INT` từ chối | svc-api (preflight); svc-sim | không | warn | `Intervention exceeds safety bounds.` | [02 §3.3.1]; TST-INT-08 |
| E-SIM-009 | replay-mismatch | — | phát lại với cùng bộ ba phiên bản và hạt giống nhưng chuỗi băm lệch (INV-13) ⇒ run phát lại `failed` | svc-sim | — | error | `Replay diverged from the recorded hash chain.` | API-RUN-06; INV-13; TST-DET-01 |
| E-SIM-010 | module-boundary-violation | 422 | lỗi biên module: ghi trường không thuộc chủ ghi (INV-14); nhãn đơn vị hoặc thứ nguyên sai ở biên (INV-10); chu trình phụ thuộc cùng bước hoặc cạnh ngược slot `lag` = 0, kèm SCC (INV-20); bán kính phổ $\rho(A^\ast)\ge1$ lúc nạp (INV-19) | svc-sim | không | error | `Module boundary violation.` (kèm `errors[]`) | INV-10; INV-14; INV-19; INV-20; TST-INV-14; TST-UNIT-14 |
| E-SIM-011 | contract-version-mismatch | 422 | phiên bản semver của hợp đồng module hoặc lược đồ sự kiện không khớp lúc khởi động run (tập hợp đồng `CV-n`) | svc-sim | không | error | `Module contract versions are incompatible.` | [01 §11.6]; TST-CON-04 |
| E-SIM-012 | outside-validity-domain | — | dữ liệu hoặc tham số nằm ngoài miền hợp lệ của mô hình (lúc preflight hoặc lúc chạy); **không chặn run**: kết quả gắn cờ, hạ điểm tin cậy, giao diện cảnh báo | svc-sim (`MOD-VAL`) | — | warn | `Result is outside the validity domain of the model.` | [01 §11.3]; E-VAL-006 |
| E-SIM-013 | worker-lost | — | mất heartbeat liên tiếp quá `HCOS_SIM_HEARTBEAT_TIMEOUT_S` (15 s); điều khiển requeue tối đa `HCOS_SIM_REQUEUE_MAX_COUNT` (2) lần và tiếp tục từ checkpoint gần nhất; quá số lần ⇒ run `failed` | svc-sim (điều khiển) | — | error | `Simulation worker was lost.` | EVT-RUN-05; [01 §11.3]; TST-INT-11 |

**c) Nạp dữ liệu và dữ liệu (13 mã)**

| ID | Slug | HTTP | Điều kiện phát | Chủ phát | Thử lại | Log | Thông điệp (`detail`) | Liên hệ |
|---|---|---|---|---|---|---|---|---|
| E-ING-001 | ingest-unavailable | 503 | `svc-ingest` không tới được hoặc không nhận việc (healthz đỏ, quá hạn nối); job mới thất bại, run đang chạy **không** bị ảnh hưởng (dữ liệu chỉ-đọc trên `vol_ds`) | svc-api (khi gọi API-ING-*); svc-ingest | có (backoff §9.4) | error | `Ingestion service is unavailable.` | [01 §11.3]; TST-INT-11 |
| E-ING-002 | fetch-limit-exceeded | — | tải nguồn ngoài vượt giới hạn: thời gian `HCOS_ING_FETCH_TIMEOUT_MS` (30000), kích thước `HCOS_ING_FETCH_MAX_BYTES` (104857600), số lần chuyển hướng `HCOS_ING_FETCH_MAX_REDIRECTS_COUNT` (3), tỉ lệ giải nén 100:1 hoặc quá 10000 mục zip (§8.10) ⇒ job `failed` | svc-ingest | tùy: quá hạn thì có theo §9.4.2; vượt kích thước hoặc bom thì không | warn | `Fetch limit exceeded.` | §8.10; TST-SEC-08; TST-UNIT-13 |
| E-ING-003 | licence-blocked | 422 | cổng giấy phép: nguồn không có giấy phép hoặc giấy phép không cho phép dùng, lưu hay phân phối (REQ-N-08) ⇒ job `failed` | svc-ingest | không | warn | `Source licence does not allow ingestion.` | [01 §11.2]; REQ-N-08; TST-SEC-08 |
| E-ING-004 | destination-blocked | 422 | SSRF: host ngoài allowlist của nguồn, địa chỉ trong bảng chặn, chuyển hướng sang host lạ hoặc địa chỉ riêng, DNS trỏ vào địa chỉ bị chặn (§8.10) ⇒ job `failed`, không thử lại | svc-ingest | không | warn | `Destination is not allowed.` | §8.10; TST-SEC-07; TST-UNIT-13 |
| E-ING-005 | payload-invalid | — | nội dung tải về không hợp lệ: định dạng ngoài `.gz` và `.zip`, `Content-Type` lệch kiểu khai ở nguồn, `.zip` có `..` hay liên kết tượng trưng hay đường dẫn tuyệt đối, không phân tích được ⇒ từ chối cả tệp | svc-ingest | không | warn | `Payload is invalid.` | §8.10; TST-SEC-08 |
| E-ING-006 | duplicate-batch | — | lô trùng khóa ở `dedupe_keys` ⇒ bỏ qua lô (thông tin, không lỗi); job vẫn `succeeded` | svc-ingest | — | info | `Batch was already ingested.` | §5.6; [01 §11.3] |
| E-ING-007 | integrity-mismatch | — | băm dữ liệu sau khi ghi không khớp băm ghi ở `manifest` ⇒ không đưa vào danh mục; nếu run dùng tập này thì từ chối khởi động (E-SIM-002) | svc-ingest | không | error | `Ingested data failed the integrity check.` | [01 §11.3]; EVT-DSET-01; TST-INT-05 |
| E-DAT-001 | unit-crs-utc-missing | 422 | thiếu nhãn đơn vị, múi giờ UTC hoặc CRS ở biên dữ liệu (AP-07) | svc-ingest; svc-sim | không | warn | `Unit, UTC or CRS label is missing.` | AP-07; TST-CON-05; TST-UNIT-14 |
| E-DAT-002 | unit-label-mismatch | 422 | nhãn đơn vị khác nhãn trong từ điển [08] (INV-10) | svc-ingest; svc-sim | không | warn | `Unit label does not match the data dictionary.` | INV-10; TST-INV-10 |
| E-DAT-003 | dimension-invalid | 422 | thứ nguyên hoặc hệ số quy đổi sai (không đồng nhất thứ nguyên) | svc-ingest; svc-sim | không | warn | `Dimension or conversion factor is invalid.` | INV-10; TST-INV-10 |
| E-DAT-004 | non-finite-or-negative | 422 | dữ liệu vào từ ngoài không hữu hạn (NaN, ±∞), âm ở đại lượng không âm, hoặc vi phạm ràng buộc cân bằng của dữ liệu tĩnh (ví dụ tổng OD lệch hơn 5 %) | svc-ingest; svc-sim | không | warn | `Value is not finite or is negative where not allowed.` | INV-09; TST-INV-09 |
| E-DAT-005 | provenance-missing | 422 | thiếu nguồn, giấy phép, băm hoặc độ bất định $\sigma$ của một giá trị hay tập dữ liệu (AP-08) ⇒ không vào hệ thống | svc-ingest; svc-sim | không | warn | `Provenance is missing.` | AP-08; DAT-DST-01; TST-INT-05 |
| E-DAT-006 | schema-mismatch | 422 | bản ghi nguồn không khớp lược đồ đã khai báo (thiếu trường bắt buộc, sai kiểu). Dấu vân tay lược đồ **mới** của nguồn đã có chỉ là cảnh báo trôi lược đồ (§5.6), không phải lỗi này | svc-ingest | không | warn | `Record does not match the declared schema.` | §5.6; TST-CON-05 |

**d) Kiểm định bất biến (6 mã)**

| ID | Slug | HTTP | Điều kiện phát | Chủ phát | Thử lại | Log | Thông điệp (`detail`) | Liên hệ |
|---|---|---|---|---|---|---|---|---|
| E-VAL-001 | conservation-violated | — | vi phạm bảo toàn: INV-01, INV-08, INV-11, INV-12, INV-15 (a), INV-16 (cân bằng), INV-17 ⇒ hủy bước, rollback, chia đôi Δt (≤ 3 lần) | svc-sim (`MOD-VAL`) | — | error | `Conservation law violated.` | §9.1.4; TST-INV-01; TST-GOLD-02 |
| E-VAL-002 | numerical-state-invalid | — | trạng thái số không hợp lệ: INV-02 (CFL), INV-06 (mật độ), INV-07 (thông lượng), INV-09 (không hữu hạn hoặc âm), INV-15 (b), INV-16 (biên), INV-18, INV-19 lúc chạy | svc-sim (`MOD-VAL`) | — | error | `Numerical state is invalid.` | §9.1.4; TST-INV-02; TST-INV-09 |
| E-VAL-003 | error-bound-exceeded | — | INV-03: sai số thành phần $E_c>\varepsilon_c$ hoặc $\sum_cE_c>5\,\%$ ⇒ rollback | svc-sim (`MOD-VAL`) | — | warn | `Error bound exceeded.` | INV-03; TST-INV-03 |
| E-VAL-004 | causality-violated | — | INV-04: khóa sự kiện không đơn điệu tăng, sự kiện trong quá khứ, đọc staged từ module vị trí không nhỏ hơn | svc-sim (`MOD-VAL`) | — | error | `Causality violated.` | INV-04; TST-INV-04 |
| E-VAL-005 | compute-budget-exceeded | — | INV-05: trung vị 5 bước > $t_{\text{budget}}$ (6,0 s) hoặc đỉnh > $\kappa_{\text{spike}}t_{\text{budget}}$ ($\kappa$ = 3, **U**) hoặc RSS > ngân sách ⇒ suy giảm theo bậc; hết bậc ⇒ E-SIM-007 | svc-sim (`MOD-VAL`) | — | warn | `Compute budget exceeded; degrading.` | INV-05; TST-INV-05; TST-PERF-02 |
| E-VAL-006 | low-trust-downgrade | — | ngoài miền hợp lệ hoặc điểm tin cậy thấp ⇒ hạ bậc tự quản của Cortex xuống `suggest` hoặc `off`, kết quả gắn nhãn "lợi ích chưa chắc chắn" (đi kèm E-SIM-012) | svc-sim (`MOD-VAL`); svc-cortex | — | warn | `Autonomy was downgraded due to low trust.` | EVT-VAL-02; [01 §11.3]; E-SIM-012 |

**e) Gói ngành đã có nghĩa (14 mã)**

| ID | Slug | HTTP | Điều kiện phát | Chủ phát | Thử lại | Log | Thông điệp (`detail`) | Liên hệ |
|---|---|---|---|---|---|---|---|---|
| E-SPF-001 | pack-manifest-invalid | 422 | manifest gói không hợp lệ: lược đồ sai, gói lạ, **vòng phụ thuộc thiết yếu thiếu nguồn khởi động**; lúc nạp ⇒ không khởi động | svc-sim | không | error | `Pack manifest is invalid.` | TST-SPF-01 |
| E-SPF-002 | dependency-cycle | 422 | chu trình không trễ hoặc cạnh ngược slot với `lag` = 0; lúc nạp; liệt kê SCC và cạnh ngược; **bí danh của E-SIM-010** | svc-sim | không | error | `Dependency cycle detected.` (kèm `errors[]`) | INV-20; API-SPK-02; TST-INV-20 |
| E-SPF-003 | edge-node-missing | 422 | cạnh tham chiếu nút dịch vụ không tồn tại; lúc nạp | svc-sim | không | error | `Edge references an unknown service node.` | TST-SPF-01 |
| E-SPF-004 | buffer-inconsistent | — | đệm không nhất quán: $B<0$, $B>B_{\max}$, $\kappa<1$ hoặc vi phạm bảo toàn ⇒ dừng bước; **bí danh** của E-VAL-001 (bảo toàn) hoặc E-VAL-002 (biên) | svc-sim | — | error | `Buffer state is inconsistent.` | EVT-SPF-02; INV-16 |
| E-SPF-005 | service-level-invalid | — | mức dịch vụ $\varphi$ ngoài $[0,1]$ hoặc không phải số ⇒ dừng bước; **bí danh** của E-VAL-002 | svc-sim | — | error | `Service level is invalid.` | EVT-SPF-01; INV-18 |
| E-SPF-006 | pack-disabled-or-incompatible | 422 | gói bắt buộc bị tắt hoặc phiên bản không tương thích; lúc nạp | svc-sim | không | error | `Required pack is disabled or incompatible.` | API-SPK-01; TST-SPF-01 |
| E-HAZ-001 | hazard-params-invalid | 422 | tham số hiểm họa ngoài miền hợp lệ (ví dụ đỉnh lũ $H_p\le L$; tổng rò rỉ $\int\dot m_s\,dt>M_0$; bật GMPE mà thiếu bảng hệ số); kiểm khi nạp và ở API-HAZ-03 | svc-sim (`MOD-HAZ`); svc-api | không | warn | `Hazard parameters are outside the valid domain.` (kèm `errors[]`) | API-HAZ-03 |
| E-HAZ-002 | hazard-schedule-invalid | 422 | lịch sự kiện sai: loại hiểm họa lạ; `t_start_s` ngoài khoảng chạy; thiếu cờ `stress` khi $t_{\mathrm{eq,yr}}>T_{\mathrm{cal,max}}$ | svc-sim (`MOD-HAZ`); svc-api | không | warn | `Hazard schedule is invalid.` (kèm `errors[]`) | API-HAZ-03 |
| E-HAZ-003 | hazard-intensity-invalid | — | thước đo cường độ (IM) không hữu hạn hoặc âm ⇒ dừng bước | svc-sim (`MOD-HAZ`) | — | error | `Hazard intensity measure is invalid.` | INV-09 |
| E-HAZ-004 | hazard-rng-key-invalid | 422 | khóa RNG sai; băm 4 byte của hai lớp trùng nhau; dùng đồng thời hai lớp đơn và lớp cặp copula cho một sự kiện ⇒ không khởi động | svc-sim (`MOD-HAZ`) | không | error | `Hazard RNG key is invalid.` | DAT-PRM-15; TST-DET-02 |
| E-STR-001 | stress-definition-invalid | 422 | định nghĩa chiến dịch STRESS không hợp lệ (lược đồ hoặc miền giá trị) | svc-api; svc-sim (`MOD-STR`) | không | info | `Stress campaign definition is invalid.` (kèm `errors[]`) | API-RUN-01; EVT-STR-01 |
| E-STR-002 | reverse-stress-not-found | — | reverse stress không tìm thấy kịch bản thất bại trong ngân sách; kết quả là "không tìm thấy trong ngân sách", **không** được hiểu là "an toàn" | svc-sim (`MOD-STR`) | — | info | `No failing scenario was found within the budget.` | EVT-STR-01; TST-STR-02 |
| E-STR-003 | campaign-partial | — | chiến dịch dừng một phần (hết ngân sách hoặc bị hủy); kết quả một phần có nhãn; đi kèm E-SIM-007 khi do trần tài nguyên | svc-sim (`MOD-STR`) | — | warn | `Campaign stopped early; results are partial.` | EVT-STR-02; TST-STR-06 |
| E-STR-004 | stress-output-unlabelled | 422 | đầu ra STRESS thiếu nhãn "KHÔNG PHẢI DỰ BÁO" hoặc bộ ba phiên bản ⇒ **chặn xuất** | svc-api; svc-sim (`MOD-STR`) | không | warn | `Stress output is missing required labels.` | TST-STR-05; EVT-STR-02 |

Nhãn: chuỗi `detail` và slug là thiết kế của tài liệu này. Nghĩa của **53** mã có nguồn ở tài liệu 01, 02, PLAN và tài liệu 20; **chín** mã là thiết kế mới: E-AUTH-002, E-AUTH-003, E-API-002, E-API-007, E-API-009, E-SIM-006, E-ING-004, E-ING-005, E-DAT-006 (ghi ở §13.4 để tài liệu 01 vá v1.1). Cột "Thử lại" và "Log" là thiết kế (**U**; VERIFY-BEFORE-USE khi có dữ liệu vận hành).

#### 9.1.4 Bất biến sang mã khi đỏ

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

#### 9.1.5 Họ mã gói ngành chưa định nghĩa (27 mã giữ chỗ)

Quy tắc ở [20 §0] giao **định nghĩa** mọi mã `E-*` cho tài liệu này, còn **nghĩa** của từng mã nằm ở gói ngành tương ứng. Bảy họ dưới đây đã được `id-lint` giữ chỗ nhưng nghĩa còn chờ tài liệu 20; chưa có hàng định nghĩa ở §9.1.3.

| # | Họ và khoảng | Số mã | Gói (tài liệu 20) | Trạng thái | Quy tắc cho tới khi đủ |
|---|---|---|---|---|---|
| 1 | E-VUL-001…004 | 4 | VUL (tính dễ tổn thương) | đã dùng ở bản nháp: E-VUL-001 (bảng fragility `DAT-VUL-02` sai điều kiện bắt buộc ⇒ không khởi động; mức WARN khi $\lvert z^\ast_{ij}\rvert<4$), E-VUL-003 (cảnh báo chỉ báo sự cố bị bỏ qua) | thêm bốn hàng vào §9.1.3 khi tài liệu 20 chốt VUL |
| 2 | E-WTR-001…004 | 4 | WTR (mạng nước) | chờ | như trên |
| 3 | E-TEL-001…004 | 4 | TEL (viễn thông) | chờ | như trên |
| 4 | E-HLT-001…004 | 4 | HLT (y tế, dịch tễ) | chờ | như trên |
| 5 | E-ECO-001…003 | 3 | ECO (kinh tế liên ngành) | chờ | như trên |
| 6 | E-SUP-001…004 | 4 | SUP (chuỗi cung ứng) | chờ | như trên |
| 7 | E-EMG-001…004 | 4 | EMG (ứng phó khẩn cấp) | chờ | như trên |

Mã ngành **mới** chỉ được dùng trong mã nguồn sau khi hàng định nghĩa đã vào bảng §9.1.3 (STD-70). Quy tắc ánh xạ khi gói ngành thêm mã: nếu vi phạm là một bất biến INV-15…20 thì dùng **bí danh** của §9.1.1 hàng 14 và bảng §9.1.4; nếu là lỗi nạp cấu hình riêng của gói thì mã ngành là `code` với trạng thái 422 và `Log` = `error`.

#### 9.1.6 Vòng đời mã lỗi

| # | Quy tắc | Nội dung | Kiểm |
|---|---|---|---|
| 1 | Chỉ thêm | thêm mã = thêm **một hàng** vào §9.1.3 và, nếu cần, một khoảng vào danh sách họ của `id-lint`, **trước** khi mã xuất hiện trong mã nguồn (STD-70; RUL-12; RUL-18) | `id-lint`; `style-gate` |
| 2 | Không tái sử dụng | mã đã phát hành không đổi nghĩa và không dùng lại cho nghĩa khác, kể cả sau khi ngừng dùng | `id-lint`; TST-DOC-01 |
| 3 | Ngừng dùng | đánh dấu `đã thay thế bởi E-…` ở cột "Điều kiện phát", giữ hàng và slug; client cũ vẫn hiểu | TST-CON-04 |
| 4 | Đổi trạng thái HTTP | là thay đổi **phá vỡ** (STD-69): phát hành ở `v2`, phát kép | TST-CON-04 |
| 5 | Một nguồn sự thật | khoảng mã trong `id-lint`, enum `code` của OpenAPI và bảng này **phải** khớp nhau | TST-CON-01 |
| 6 | Mỗi mã có đường thử | mỗi mã có ít nhất một ca kiểm ở §9.7 hoặc ở TST của miền (cột "Liên hệ") | TST-CON-01 |
| 7 | Số liệu | số đếm mã theo họ ở đầu §9.1 cập nhật cùng bảng; `id-lint` báo lệch | `id-lint` |

### 9.2 Giới hạn tốc độ

#### 9.2.1 Các lớp giới hạn

Bảng gom mọi giới hạn tốc độ và hạn mức; §8.7 đã chốt các lớp bảo vệ xác thực, ở đây là danh sách **đầy đủ** kèm hành vi khi Redis hỏng. Giá trị mặc định lấy từ §3.5; giá trị **U** đo ở BM-API-01.

| # | Lớp | Áp cho | Khóa đếm | Biến | Mặc định | Cửa sổ | Khi Redis hỏng | Vượt hạn ⇒ |
|---|---|---|---|---|---|---|---|---|
| 1 | L1 `ip` | API-AUTH-01, 02, 03 và mọi yêu cầu **chưa** xác thực (kể cả lỗi và preflight CORS) | `hcos:rl:ip:<ip>:<idx>` (IPv6 gộp /64) | `HCOS_RL_IP_PUBLIC_PER_MIN` | 10 | 60 s | **từ chối** 503 E-API-008 (đóng khi lỗi: khóa mềm §8.5 cũng ở Redis) | 429 E-API-006 + `Retry-After` |
| 2 | L2 `user` | mọi route đã xác thực | `hcos:rl:user:<sub>:<idx>` | `HCOS_RL_USER_PER_MIN` | 120 | 60 s | dùng **bộ đếm trong bộ nhớ** của tiến trình, cùng hạn mức, riêng mỗi bản `svc-api` (suy giảm có kiểm soát) | 429 E-API-006 |
| 3 | L3 `run` | POST tạo run (API-RUN-01) | `hcos:rl:run:<sub>:<idx>` | `HCOS_RL_USER_RUN_CREATE_PER_H` | 10 | 3600 s | **từ chối** 503 E-API-008 (tạo run bị từ chối khi Redis hỏng, [01 §11.3]) | 429 E-API-006 |
| 4 | L4 `wsc` | bắt tay WebSocket mới (API-WS-01) | `hcos:rl:wsc:<ip>:<idx>` | `HCOS_RL_IP_WS_CONNECT_PER_MIN` | 20 | 60 s | từ chối bắt tay 503 (không có Pub/Sub để phát) | 429 ở bước bắt tay HTTP, trước khi nâng cấp giao thức |
| 5 | L5 `wsm` | thông điệp client gửi trên **một** kết nối WebSocket | bộ nhớ, theo kết nối | `HCOS_RL_WS_MESSAGE_PER_MIN` (mới, §13.3) | 600 | 60 s | không dùng Redis | đóng kết nối mã 4429 (§7.10) |
| 6 | L6 `lock` | khóa mềm theo tài khoản | §8.5 | `HCOS_AUTH_LOCK_THRESHOLD_COUNT` | 5 lần sai | §8.5 | theo §8.5: từ chối đăng nhập | 429 E-AUTH-006 |
| 7 | L7 `cap` | run đang hoạt động của một người; hàng đợi run toàn hệ thống | MySQL, §5.8 hàng 5 (không dùng Redis) | `HCOS_API_RUN_MAX_CONCURRENT_COUNT`; `HCOS_API_RUN_QUEUE_MAX_COUNT` | 2; 100 | – | không liên quan | 429 E-API-006 |

Miễn giới hạn tốc độ của ứng dụng: API-SYS-01 (`/healthz`) và API-SYS-03 (`/version`) công khai vốn tĩnh và rẻ, cùng cổng quản trị `/readyz` và `/metrics` (chỉ nội bộ, §4.2). Một yêu cầu thuộc **nhiều** lớp (ví dụ L2 và L3) phải qua **tất cả**; lớp có `Remaining` nhỏ nhất quyết định tiêu đề §9.2.3.

#### 9.2.2 Thuật toán: bộ đếm cửa sổ cố định

Chọn **cửa sổ cố định** vì chỉ cần hai lệnh Redis có sẵn ở nhóm lệnh của tài khoản `api` (§7.3: `INCR`, `EXPIRE`), không cần Lua hay giao dịch. Nhược điểm đã biết: ở ranh giới hai cửa sổ có thể lọt tối đa **2L** yêu cầu trong khoảng ngắn; chấp nhận cho MVP (**U**; VERIFY-BEFORE-USE ở BM-API-01), phương án nâng cấp ở §13.5.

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
| 6 | Đồng hồ | lệch giữa các bản `svc-api` ≤ 1 s là chấp nhận; cảnh báo ALR khi lệch > 5 s (§7.13 hàng 8) |
| 7 | Yêu cầu nội dung | `EXPIRE … NX` cần Redis từ 7.0; xác nhận ở P1-BUS-01 (**U**; VERIFY-BEFORE-USE) |

#### 9.2.3 Tiêu đề phản hồi

| # | Tiêu đề | Khi nào | Giá trị |
|---|---|---|---|
| 1 | `RateLimit-Limit` | mọi phản hồi của route thuộc một lớp có đếm Redis hoặc bộ nhớ (L1 đến L5) | $L$ của lớp có `Remaining` nhỏ nhất |
| 2 | `RateLimit-Remaining` | như trên | `còn_lại`, số nguyên không âm |
| 3 | `RateLimit-Reset` | như trên | `reset` tính bằng **giây còn lại** của cửa sổ, số nguyên ≥ 1 |
| 4 | `Retry-After` | chỉ khi 429 và E-API-008 biết thời điểm | bằng `reset` (429) hoặc thời gian mở còn lại của ngắt mạch (§9.5); số giây nguyên |

Nhãn: ba tiêu đề `RateLimit-*` theo bản thảo IETF `draft-ietf-httpapi-ratelimit-headers` (**T**; là bản thảo, tên có thể đổi ở bản sau, nên **VERIFY-BEFORE-USE** ở P1-API-01); `Retry-After` theo RFC 9110 mục 10.2.3 (**W**).

### 9.3 Thời hạn (timeout)

#### 9.3.1 Bảng thời hạn

Mỗi lời gọi ra ngoài tiến trình có thời hạn và tín hiệu hủy (STD-39, STD-78). Giá trị lấy từ §3 trừ khi ghi "mới". Cột "Quá hạn ⇒" là mã người dùng hoặc hệ thống thấy.

| # | Chặng | Biến | Giá trị | Quá hạn ⇒ | Ghi chú |
|---|---|---|---|---|---|
| 1 | Cả yêu cầu vào `svc-api` | `HCOS_API_REQUEST_TIMEOUT_MS` | 30000 ms | 504 E-API-009 | thời hạn tổng; mọi chặng trong nhận phần còn lại (§9.3.2) |
| 2 | Route có gọi `svc-cortex` (API-SCN-08, API-CRT-02, API-CRT-03) | `HCOS_API_CORTEX_ROUTE_DEADLINE_MS` (mới) | 40000 ms (**U**) | 504 E-API-009 | thay hàng 1 cho các route này vì LLM có thể mất tới 30000 ms |
| 3 | `svc-api` → MySQL, nối | `HCOS_MYSQL_CONNECT_TIMEOUT_MS` | 5000 ms | E-API-008 | §5.7 |
| 4 | `svc-api` → MySQL, truy vấn | `HCOS_MYSQL_QUERY_TIMEOUT_MS` | 10000 ms | E-API-008 | §5.7; STD-64 |
| 5 | `svc-api` → MongoDB, chọn máy chủ | `HCOS_MONGO_SERVER_SELECTION_TIMEOUT_MS` | 5000 ms | E-API-008 | §6 |
| 6 | `svc-api` → MongoDB, thời gian tối đa của một truy vấn | `HCOS_MONGO_QUERY_MAX_TIME_MS` (mới) | 10000 ms (**U**) | E-API-008 | gửi làm `maxTimeMS` để máy chủ tự hủy truy vấn trước khi socket hết hạn |
| 7 | `svc-api` → MongoDB, socket | `HCOS_MONGO_SOCKET_TIMEOUT_MS` | 30000 ms | E-API-008 | lưới an toàn cuối; bằng thời hạn hàng 1 nên **không** dựa vào nó để cắt truy vấn |
| 8 | Redis, nối và lệnh thường | `HCOS_REDIS_CONNECT_TIMEOUT_MS`; `HCOS_REDIS_COMMAND_TIMEOUT_MS` | 2000 ms; 2000 ms | E-API-008 | §7.1 |
| 9 | Redis, lệnh chặn `XREADGROUP BLOCK` | `HCOS_BUS_CONSUMER_BLOCK_MS` + 1000 ms | 6000 ms (tính) | kết nối coi là hỏng, dựng lại | `HCOS_REDIS_COMMAND_TIMEOUT_MS` chỉ áp cho lệnh **không chặn** |
| 10 | `svc-api` → `svc-sim`, mỗi lần gọi | `HCOS_API_SIM_TIMEOUT_MS` | 10000 ms (**U**) | E-API-008 sau hết số lần thử | §9.4.2 |
| 11 | `svc-api` → `svc-ingest`, mỗi lần gọi | `HCOS_API_INGEST_TIMEOUT_MS` | 15000 ms (**U**) | E-ING-001 | |
| 12 | `svc-api` → `svc-cortex`, mỗi lần gọi | `HCOS_API_CORTEX_TIMEOUT_MS` | 35000 ms (**U**) | E-API-008 | lớn hơn hàng 14 |
| 13 | `svc-sim` → `svc-cortex`, mỗi bước | `HCOS_SIM_CORTEX_TIMEOUT_MS` | 2000 ms (**U**) | dự phòng tất định + EVT-CRT-03 | [01 §11.3] |
| 14 | `svc-cortex` → LLM | `HCOS_CRT_LLM_TIMEOUT_MS` | 30000 ms | E-API-008 ở route gọi | |
| 15 | Ngân sách một quyết định của Cortex | `HCOS_CRT_DECISION_BUDGET_MS` | 1500 ms | trả quyết định tốt nhất đã có | nhỏ hơn hàng 13 |
| 16 | `svc-ingest` tải một nguồn | `HCOS_ING_FETCH_TIMEOUT_MS` | 30000 ms (**U**) | E-ING-002 | tổng thời gian một lần tải |
| 17 | Nhịp tim worker | `HCOS_SIM_HEARTBEAT_INTERVAL_S`; `HCOS_SIM_HEARTBEAT_TIMEOUT_S` | 5 s; 15 s (**U**) | E-SIM-013 | timeout = 3 nhịp |
| 18 | WebSocket ping, pong | `HCOS_API_WS_PING_INTERVAL_S`; `HCOS_API_WS_PONG_TIMEOUT_S` | 30 s; 10 s | đóng kết nối (§7.10) | |
| 19 | Chờ khóa idempotency `in_progress` | hằng số của §5.8 hàng 4 | 5000 ms (**U**) | 409 E-API-003 | |
| 20 | Chờ hàng đợi băm Argon2id | hằng số của §8.4 | 5000 ms (**U**) | 503 E-API-008 | |
| 21 | Giành lại tin nhắn treo của bus | `HCOS_BUS_CLAIM_IDLE_MS` | 60000 ms | giao lại cho consumer khác (§7.7) | |
| 22 | Healthcheck container | §4.8 | chu kỳ 10 s; timeout 3 s; thử 5 lần | container `unhealthy` | |
| 23 | Dừng êm | §4.8 | 30 s (`svc-sim`: 60 s) | `SIGKILL` | |

#### 9.3.2 Lan truyền thời hạn trong một yêu cầu

| # | Quy tắc | Nội dung |
|---|---|---|
| 1 | Mốc | khi nhận yêu cầu, `svc-api` đặt `hạn = t_vào + thời_hạn_route` (hàng 1 hoặc hàng 2 của §9.3.1) |
| 2 | Thời hạn của mỗi lời gọi | `timeout_i = min(timeout_cấu_hình, còn_lại − HCOS_API_DEADLINE_MARGIN_MS)`; biến mới `HCOS_API_DEADLINE_MARGIN_MS` = 500 ms (**U**) |
| 3 | Không bắt đầu lời gọi vô vọng | nếu `còn_lại − biên < 1000 ms` thì không gọi nữa: trả 504 E-API-009 ngay |
| 4 | Hủy khi hết hạn | hết `hạn` ⇒ phát tín hiệu hủy cho lời gọi đang chờ, **đóng** kết nối đang dùng, trả 504 E-API-009; lời gọi phía sau có thể vẫn chạy nốt (nên thao tác ghi phải idempotent, §9.4.3) |
| 5 | Phân biệt E-API-008 và E-API-009 | lời gọi **một** phụ thuộc thất bại hoặc quá hạn **và** hết số lần thử ⇒ E-API-008; hết ngân sách **của cả yêu cầu** ⇒ E-API-009 |
| 6 | Việc dài | run và job ingest chạy bất đồng bộ: API trả 202 rồi **không** giữ kết nối; thời hạn của run là `HCOS_SIM_RUN_MAX_WALL_S` (14400 s), của job là `HCOS_ING_FETCH_TIMEOUT_MS` cho mỗi lần tải |
| 7 | Cấu hình sai | mỗi service kiểm các quan hệ của §9.3.3 khi khởi động; vi phạm ⇒ từ chối khởi động với thông báo nêu quan hệ nào hỏng |

#### 9.3.3 Các quan hệ giữa thời hạn

Biên $\delta=$ `HCOS_API_DEADLINE_MARGIN_MS` = 500 ms; $T_{req}$ = 30000 ms; $t_{\text{budget}}$ = 6000 ms (INV-05).

| # | Quan hệ | Giá trị | Đạt | Nhãn |
|---|---|---|---|---|
| 1 | truy vấn MySQL $+\,\delta\le T_{req}$ | 10000 + 500 ≤ 30000 | có | **C** |
| 2 | nối MySQL $+$ truy vấn $\le T_{req}$ | 5000 + 10000 ≤ 30000 | có | **C** |
| 3 | một lần gọi `svc-sim` $+\,\delta\le T_{req}$ | 10000 + 500 ≤ 30000 | có | **C** |
| 4 | hai lần gọi `svc-sim` $+$ trần nghỉ $+\,\delta\le T_{req}$ | 2·10000 + 2000 + 500 = 22500 ≤ 30000 | có | **C** |
| 5 | một lần gọi `svc-ingest` $+\,\delta\le T_{req}$ | 15000 + 500 ≤ 30000 | có | **C** |
| 6 | chọn máy chủ MongoDB $+\,\delta\le T_{req}$ | 5000 + 500 ≤ 30000 | có | **C** |
| 7 | `maxTimeMS` MongoDB $+\,\delta\le T_{req}$ | 10000 + 500 ≤ 30000 | có | **C** |
| 8 | lệnh Redis $+\,\delta\le T_{req}$ | 2000 + 500 ≤ 30000 | có | **C** |
| 9 | thời hạn route Cortex $\ge$ thời hạn gọi Cortex $+\,5000$ | 40000 ≥ 35000 + 5000 | có | **C** |
| 10 | thời hạn gọi Cortex $\ge$ thời hạn LLM $+\,5000$ | 35000 ≥ 30000 + 5000 | có | **C** |
| 11 | ngân sách quyết định $<$ thời hạn `svc-sim` → `svc-cortex` | 1500 < 2000 | có | **C** |
| 12 | thời hạn `svc-sim` → `svc-cortex` $\le t_{\text{budget}}/3$ | 2000 ≤ 6000/3 | có | **C** |
| 13 | thời hạn nhịp tim $=3\times$ chu kỳ | 15 = 3·5 | có | **C** |
| 14 | pong $<$ ping | 10 < 30 | có | **C** |
| 15 | giành lại bus $>$ truy vấn MySQL | 60000 > 10000 | có | **C** |
| 16 | timeout healthcheck $<$ chu kỳ | 3 < 10 | có | **C** |
| 17 | chờ hàng đợi Argon2id $+\,\delta\le T_{req}$ | 5000 + 500 ≤ 30000 | có | **C** |
| 18 | chờ khóa idempotency $+\,\delta\le T_{req}$ | 5000 + 500 ≤ 30000 | có | **C** |

Nhãn **C**: 18 quan hệ trên được kiểm bằng một đoạn Python tạm chạy ngày 14/11/2026 (không đưa vào kho); kết quả 18/18 đạt. Hệ quả thiết kế: hai lần gọi `svc-ingest` **không** vừa trong $T_{req}$ (2·15000 + nghỉ > 30000), nên lần thử lại với `svc-ingest` chỉ xảy ra khi lần đầu hỏng **nhanh** (lỗi nối), đúng quy tắc 3 của §9.3.2.

### 9.4 Thử lại, backoff và idempotency

#### 9.4.1 Công thức nghỉ

Mọi lần thử lại dùng **nghỉ lũy thừa có nhiễu toàn phần** (full jitter; **T**, mô tả ở bài "Exponential Backoff And Jitter" của AWS Architecture Blog):

$$\text{nghỉ}_a=\mathrm{U}\!\big(0,\ \min(\mathrm{cap},\ \mathrm{base}\cdot 2^{\,a-1})\big),\qquad a=1,2,\dots$$

với $a$ là số lần đã thất bại, $\mathrm{U}(0,x)$ phân phối đều trên $[0,x]$. Nhiễu bắt buộc để nhiều bản không thử lại cùng lúc. Tiêu đề `Retry-After` của đối tác, nếu có và ≤ trần nghỉ, **thay** giá trị tính được.

#### 9.4.2 Chính sách theo chặng

| # | Chặng | Thử lại khi | Không thử lại khi | Số lần gọi tối đa | Nghỉ | Điều kiện an toàn |
|---|---|---|---|---|---|---|
| 1 | Trình duyệt (RTK Query) → `svc-api` | GET: lỗi mạng, 502, 503, 504; 429 sau `Retry-After` (tối đa 1 lần) | mọi 4xx khác; POST không có `Idempotency-Key`; đăng nhập | 3 | base 500 ms, cap 4000 ms (**U**) | POST chỉ khi có `Idempotency-Key`; làm mới token theo single-flight (§8.2) |
| 2 | `svc-api` → `svc-sim`, `svc-ingest`, `svc-cortex` | lỗi nối, quá hạn mỗi lần, 502, 503, 504 | mọi 4xx; lỗi nghiệp vụ (422) | `HCOS_API_UPSTREAM_ATTEMPTS_COUNT` = 2 (mới) | base `HCOS_API_UPSTREAM_BACKOFF_BASE_MS` = 500; cap `HCOS_API_UPSTREAM_BACKOFF_CAP_MS` = 2000 (mới, **U**) | GET, hoặc POST có `Idempotency-Key`; **chỉ** khi `còn_lại ≥ timeout_i + nghỉ + biên` (§9.3.2); bên nhận lưu khóa idempotency (§7.12) |
| 3 | `svc-api` → MySQL | bế tắc 1213: chạy lại **cả giao dịch**; hết thời gian chờ khóa 1205: một lần thêm | 1062, 3819, 1452; lệnh ghi không idempotent sau lỗi nối | 3; 2 | 10 đến 50 ms ngẫu nhiên (**U**) | §5.7 |
| 4 | `svc-api` → MongoDB | do trình điều khiển: đọc và ghi có thể thử lại **một** lần (retryable reads và writes, **T**) | lỗi xác thực, lỗi lược đồ, lỗi trùng khóa | 2 | do trình điều khiển | `retryWrites` bật (tập bản sao `rs0`); lô nạp idempotent theo `(run_id, chunk_seq)` (§6) |
| 5 | `svc-api` → Redis | kết nối lại tự động; lệnh **idempotent** thử lại một lần | `INCR`, `XADD` không có khóa idempotency | 2 | base 50 ms, cap 2000 ms (**U**) | phát sự kiện đi qua outbox có `idempotency_key` (§7.8) |
| 6 | Consumer bus | theo §7.7: giao tối đa `HCOS_BUS_MAX_DELIVERIES_COUNT` = 5 lần rồi DLQ | – | 5 | `HCOS_BUS_RETRY_BACKOFF_S` = 1, 2, 4, 8, 16 s (cố định, không nhiễu) | `consumed_events` hoặc xử lý theo trạng thái (§7.9) |
| 7 | `svc-ingest` → nguồn ngoài | quá hạn, lỗi nối, 408, 429, 5xx | 4xx khác; E-ING-003, E-ING-004, E-ING-005, E-ING-007 | `HCOS_ING_RETRY_MAX_COUNT` = 5 | base `HCOS_ING_RETRY_BASE_MS` = 1000; cap `HCOS_ING_RETRY_CAP_MS` = 60000 (mới, **U**) | mỗi lần thử vẫn qua đủ cổng SSRF §8.10; `dedupe_keys` chống nạp trùng |
| 8 | `svc-sim` → `svc-cortex` | không | – | 1 | – | hết hạn ⇒ dự phòng tất định ≤ 1 bước (§9.5) |
| 9 | `svc-cortex` → LLM | không tự thử lại | – | 1 | – | tốn chi phí và thời gian; lỗi ⇒ E-API-008 ở route gọi |
| 10 | `svc-sim` → Redis (phát sự kiện) | spool cục bộ rồi xả theo thứ tự `event_id` | – | – | – | tối đa `HCOS_SIM_SPOOL_MAX_S` giây (§7.11) |

#### 9.4.3 Khóa idempotency ở API

Nguồn quy tắc: [01 §8.1] và STD-71; bảng và giao dịch ở §5.5 và §5.8.

| # | Hạng mục | Quy tắc |
|---|---|---|
| 1 | Áp dụng cho | POST **tạo mới** scenario, run, calibration, ingest job; thiếu hoặc sai dạng ⇒ 400 E-API-001 |
| 2 | Dạng khóa | 16 đến 128 ký tự thuộc `[A-Za-z0-9_-]` (**U**; khớp cột `idem_key` `VARCHAR(128)`); khuyến nghị UUID v4 hoặc ULID sinh ở client **một lần cho mỗi ý định** |
| 3 | Phạm vi | bộ ba (người dùng, `<METHOD> <mẫu route>`, khóa); khóa của người khác không va chạm |
| 4 | Băm yêu cầu | SHA-256 dạng thập lục phân chữ thường của chuỗi `METHOD`, xuống dòng, mẫu route, xuống dòng, **JSON chuẩn hóa theo RFC 8785** (**W**) của thân; không gồm tiêu đề |
| 5 | Nơi lưu và thời hạn | bảng `idempotency_keys` ở MySQL, ghi cùng giao dịch với tác dụng phụ; sống `HCOS_API_IDEMPOTENCY_TTL_S` = 86400 s; dọn theo §10 |
| 6 | Cùng khóa, cùng băm, `done` | phát lại `response_status` đã lưu, dựng thân **từ `resource_id`** (biểu diễn hiện tại của tài nguyên, không lưu nguyên thân) và thêm tiêu đề `Idempotency-Replayed: true` |
| 7 | Cùng khóa, cùng băm, `in_progress` | chờ tối đa 5000 ms rồi trả 409 E-API-003 (§5.8 hàng 4) |
| 8 | Cùng khóa, băm khác | 422 E-API-004 |
| 9 | Phản hồi nào được lưu | **chỉ** 2xx (gồm 202); mọi lỗi (4xx, 5xx, 429, 504) ⇒ giải phóng khóa để client thử lại với cùng khóa |
| 10 | Ngoài API | khóa của consumer bus là `idempotency_key` của phong bì (§7.9), **không** lẫn với khóa ở bảng này |
| 11 | Nhãn | tên tiêu đề `Idempotency-Key` theo bản thảo IETF `draft-ietf-httpapi-idempotency-key-header` (**T**; bản thảo, **VERIFY-BEFORE-USE** ở P1-API-01); `Idempotency-Replayed` là tiêu đề riêng của hệ này (**U**) |

### 9.5 Ngắt mạch và suy giảm có kiểm soát

#### 9.5.1 Các ngắt mạch

| # | Bên gọi → đích | Cửa sổ | Điều kiện mở | Thời gian mở | Thăm dò (nửa mở) | Tính là lỗi | Khi mở |
|---|---|---|---|---|---|---|---|
| 1 | `svc-api` → `svc-sim` | `HCOS_API_CIRCUIT_WINDOW_S` = 30 s (mới) | tỉ lệ lỗi ≥ `HCOS_API_CIRCUIT_ERROR_RATIO` = 0,5 **và** ≥ `HCOS_API_CIRCUIT_MIN_CALLS_COUNT` = 20 lời gọi trong cửa sổ | `HCOS_API_CIRCUIT_OPEN_S` = 30 s | `HCOS_API_CIRCUIT_PROBE_COUNT` = 3 lời gọi | lỗi nối, quá hạn, 5xx | 503 E-API-008 ngay, không gọi; `Retry-After` = thời gian mở còn lại |
| 2 | `svc-api` → `svc-ingest` | như hàng 1 | như hàng 1 | như hàng 1 | như hàng 1 | như hàng 1 | 503 E-ING-001 |
| 3 | `svc-api` → `svc-cortex` | như hàng 1 | như hàng 1 | như hàng 1 | như hàng 1 | như hàng 1 | 503 E-API-008 |
| 4 | `svc-sim` → `svc-cortex` | đếm **liên tiếp** | `HCOS_SIM_CORTEX_BREAKER_FAILURES_COUNT` = 3 lần lỗi liên tiếp (mới) | `HCOS_SIM_CORTEX_BREAKER_OPEN_S` = 30 s (mới) | một bước | quá hạn, lỗi nối, 5xx | **không gọi**: dự phòng tất định ≤ 1 bước, ghi EVT-CRT-03; mô phỏng không dừng |
| 5 | MySQL, MongoDB, Redis | – | **không** có ngắt mạch ứng dụng | – | – | – | pool, timeout và `readyz` (§4.8) đã đủ; ngắt mạch sẽ che sự cố hạ tầng cần báo động (**T**) |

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
| 5 | Chuyển trạng thái | ghi log `warn` một lần mỗi lần chuyển và tăng bộ đếm theo `đích` và `trạng thái` (tên ở §11) |
| 6 | Tất định của mô phỏng | trạng thái ngắt mạch là sự kiện **vận hành**, không phải trạng thái mô phỏng; mỗi bước chạy ở chế độ dự phòng đều ghi EVT-CRT-03 ([01 §11.3]) |

#### 9.5.2 Suy giảm theo phụ thuộc ở mức API

Bổ sung cho bảng chế độ lỗi của [01 §11.3] (mỗi hàng là một ca của TST-INT-11). `readyz` của `svc-api` chỉ đỏ khi MySQL, MongoDB hoặc Redis hỏng hoặc không nạp được khóa ký JWT (§4.8); mất `svc-sim`, `svc-ingest`, `svc-cortex` **không** làm API đỏ.

| # | Phụ thuộc hỏng | `readyz` của `svc-api` | Route bị ảnh hưởng và phản hồi | Vẫn hoạt động | Phục hồi |
|---|---|---|---|---|---|
| 1 | Redis | đỏ | đăng ký, đăng nhập, làm mới (lớp L1) và tạo run (L3): 503 E-API-008; WebSocket: từ chối bắt tay mới, kết nối cũ bị đóng (§7.13); L2 dùng bộ đếm trong bộ nhớ | đọc bằng access JWT còn hạn (kết quả từ Mongo và artifact); `svc-sim` đang chạy **tiếp tục** với spool ≤ `HCOS_SIM_SPOOL_MAX_S` (§7.11) | Redis lên ⇒ xả spool; consumer đuổi kịp |
| 2 | MySQL | đỏ | đăng nhập, đăng ký, mọi POST tạo và PATCH: 503 E-API-008 | GET kết quả từ Mongo bằng JWT còn hạn; consumer `api-run-state` không ack nên sự kiện ở lại Redis | MySQL lên ⇒ consumer đuổi kịp (at-least-once) |
| 3 | MongoDB | đỏ | truy vấn chuỗi thời gian và kết quả: 503 E-API-008 | tạo run; kết quả vẫn ghi vào artifact (nguồn sự thật); run mang cờ `degraded` | job reindex theo `(run_id, chunk_seq)` (§6) |
| 4 | `svc-sim` | không đổi | tạo run, phát lại, điều khiển run: 503 E-API-008 | đăng nhập, đọc run và kết quả cũ | tự phục hồi; run chờ requeue theo E-SIM-013 |
| 5 | `svc-ingest` | không đổi | API-ING-01…04: 503 E-ING-001 | mọi run (dữ liệu `vol_ds` chỉ-đọc, đã băm) | chạy lại job; `dedupe_keys` chống nạp trùng |
| 6 | `svc-cortex` | không đổi | API-CRT-02, API-CRT-03, API-SCN-08: 503 E-API-008; 501 E-API-010 nếu tính năng tắt | mô phỏng chạy với dự phòng tất định; soạn kịch bản thủ công | tự phục hồi khi Cortex trả lời |
| 7 | LLM | không đổi | API-SCN-08: 503 E-API-008 | soạn kịch bản thủ công | – |

### 9.6 Giới hạn kích thước và tải

Mọi giới hạn nằm ở **một** nơi cấu hình (biến ở §3) và được kiểm ở biên service đầu tiên chạm tới dữ liệu (STD-38). Hàng có "mới" là biến đề xuất ở §13.3.

| # | Tài nguyên | Giới hạn | Biến hoặc nguồn | Vượt ⇒ |
|---|---|---|---|---|
| 1 | Thân HTTP | 2097152 B (2 MiB) | `HCOS_API_BODY_LIMIT_BYTES` | 413 E-API-005 |
| 2 | JSON kịch bản | 1048576 B (1 MiB) | `HCOS_API_SCENARIO_MAX_BYTES` | 413 E-API-005 |
| 3 | Độ sâu JSON | 32 (**U**) | hằng số của §8.10 hàng 4 | 400 E-API-001 |
| 4 | Kích thước trang | mặc định 50; tối đa 200 | `HCOS_API_PAGE_SIZE_DEFAULT_COUNT`; `HCOS_API_PAGE_SIZE_MAX_COUNT` | 400 E-API-001 |
| 5 | Ensemble mỗi lần gửi | 64 | `HCOS_API_ENSEMBLE_MAX_COUNT` | 400 E-API-001 |
| 6 | Run đang hoạt động mỗi người | 2 | `HCOS_API_RUN_MAX_CONCURRENT_COUNT` | 429 E-API-006 |
| 7 | Hàng đợi run toàn hệ thống | 100 | `HCOS_API_RUN_QUEUE_MAX_COUNT` | 429 E-API-006 |
| 8 | Đầu vào văn bản cho LLM | 32768 B | `HCOS_CRT_LLM_MAX_INPUT_BYTES` | 413 E-API-005 |
| 9 | Email | ≤ 254 ký tự sau chuẩn hóa (**T**) | §8.4 hàng 14 | 400 E-API-001 |
| 10 | Mật khẩu | 12 đến 128 ký tự | `HCOS_AUTH_PASSWORD_MIN_LENGTH_COUNT`; `HCOS_AUTH_PASSWORD_MAX_LENGTH_COUNT` (mới) | 400 E-API-001 |
| 11 | WebSocket: đăng ký; kết nối mỗi người; khung; delta; hàng gửi | 5; 5; 1048576 B; 2 Hz; 16 lô | `HCOS_API_WS_MAX_SUBSCRIPTIONS_COUNT`; `HCOS_API_WS_MAX_CONN_PER_USER_COUNT`; `HCOS_API_WS_MAX_FRAME_BYTES`; `HCOS_API_WS_DELTA_MAX_HZ`; `HCOS_API_WS_SEND_QUEUE_MAX_COUNT` (mới) | mã đóng ở §7.10 (4400, 1009, 4429) hoặc gộp delta |
| 12 | Phong bì sự kiện bus | 65536 B | `HCOS_BUS_ENVELOPE_MAX_BYTES` (mới) | producer không phát; nội dung lớn lưu ở artifact (§7.6) |
| 13 | Độ dài stream; DLQ | 100000 (`MAXLEN ~`); DLQ không tự cắt | `HCOS_BUS_STREAM_MAXLEN_COUNT` | cắt xấp xỉ phần cũ **đã ack** (§7.5) |
| 14 | Tải nguồn ngoài | 104857600 B; 3 chuyển hướng; ≤ 4 × 100 MiB sau giải nén; tỉ lệ nén 100:1; ≤ 10000 mục zip; 2 tải đồng thời | `HCOS_ING_FETCH_MAX_BYTES`; `HCOS_ING_FETCH_MAX_REDIRECTS_COUNT`; hằng số §8.10; `HCOS_ING_CONCURRENCY_COUNT` | E-ING-002 |
| 15 | RAM mỗi worker; thời gian thật mỗi run | 4096 MiB; 14400 s | `HCOS_SIM_WORKER_RAM_LIMIT_MIB`; `HCOS_SIM_RUN_MAX_WALL_S` | E-SIM-007 |
| 16 | Số worker mô phỏng; số lần requeue | 1; 2 | `HCOS_SIM_WORKERS_MAX_COUNT`; `HCOS_SIM_REQUEUE_MAX_COUNT` | E-SIM-013 |
| 17 | Tập con kết quả trả về một lần | theo phân trang cursor; **không** có truy vấn không phân trang trên chuỗi thời gian | STD-71 | 400 E-API-001 |

Tải thiết kế khởi điểm và độ co giãn: [01 §12.5], [01 §12.6]; mọi số **U** ở đây đo ở BM-API-01 và BM-BUS-01.

### 9.7 Kiểm chứng

| # | Kiểm | Mục tiêu | Đạt khi | Chạy ở | Nhãn |
|---|---|---|---|---|---|
| 1 | TST-CON-01 | bảng §9.1.3, enum `code` ở OpenAPI và khoảng mã của `id-lint` khớp; lược đồ problem+json sinh được type | 62 mã khớp một-một; mọi slug duy nhất; `type` đúng dạng `urn:hcos:error:<slug>` | contract / G0 | T |
| 2 | TST-INT-11 | tiêm lỗi từng phụ thuộc và kiểm bảng §9.5.2 cùng `readyz` | mọi ca đúng mã, đúng trạng thái HTTP | integration / G0 | T |
| 3 | TST-SEC-02; TST-UNIT-12 | E-AUTH-001, 002, 004, 006 | đúng mã, cùng thông điệp cho email lạ và đúng, khóa mềm theo §8.5 | unit / integration / G1 | T |
| 4 | ca kiểm mới (chưa có ID ở [09], ghi ở §13.5): giới hạn tốc độ | đúng 10 yêu cầu L1 qua, yêu cầu thứ 11 trả 429 E-API-006 với `Retry-After` và `RateLimit-*`; Redis tắt ⇒ L1 trả 503, L2 dùng bộ nhớ | đúng hành vi bảng §9.2.1 | integration / G1 | T |
| 5 | ca kiểm mới: lan truyền thời hạn | phụ thuộc chậm 12 s với `HCOS_API_SIM_TIMEOUT_MS` = 10000: lần 1 hết hạn, lần 2 chỉ chạy nếu còn đủ; tổng ≤ 30000 ms, trả E-API-008 hoặc E-API-009 đúng quy tắc | không yêu cầu nào vượt 30000 ms + biên | integration / G1 | T |
| 6 | ca kiểm mới: ngắt mạch | 20 lời gọi với 50 % lỗi ⇒ mở; chờ 30 s ⇒ nửa mở; 3 thăm dò thành công ⇒ đóng | đúng máy trạng thái §9.5.1 | integration / G1 | T |
| 7 | TST-CON-01 (idempotency) | cùng khóa cùng thân, cùng khóa khác thân, khóa đang xử lý | phát lại; E-API-004; 409 E-API-003 | contract / G0 | T |
| 8 | BM-API-01 | đo độ trễ một lần kiểm giới hạn tốc độ và tỉ lệ yêu cầu bị chặn nhầm | thêm ≤ 2 ms p95 cho một lần kiểm (**U**) | benchmark / G1 | **U**; VERIFY-BEFORE-USE |
| 9 | khởi động service | kiểm 18 quan hệ của §9.3.3 trên cấu hình thật | cấu hình vi phạm ⇒ từ chối khởi động | integration / G0 | **C** (phép tính), T (quy tắc) |

## 10. Lưu giữ, sao lưu, định dạng artifact, checkpoint và dọn dẹp

Mục này chốt **thời hạn lưu giữ** từng loại dữ liệu và **bộ quét** thi hành chúng (§10.1, §10.5), **sao lưu và khôi phục** (§10.2), **định dạng tệp** của dataset, kịch bản và run (§10.3), **giao thức checkpoint** cùng quy tắc hợp lệ (§10.4) và **kiểm chứng** (§10.6). Nguồn: [01 §6.1]–[01 §6.5], [01 §11.3], [01 §12.3], STD-67, STD-71, [PLAN] P9-DEV-01 và P13-DEV-01. Giá trị lấy từ bảng biến ở §3 (tên `HCOS_*`); mười bốn biến mới của mục này (đều **U**) ghi ở §13.3. Nhãn: **T** chuẩn hoặc hành vi công cụ đã nêu nguồn, **W** đã đối chiếu tài liệu chuẩn công khai, **U** giá trị khởi điểm chưa đo (kèm `VERIFY-BEFORE-USE`), **C** đã chạy phép tính (kết quả ghi vào EV ở [14] khi P9-DEV-01 chốt). Mục này **không** là tư vấn pháp lý: thời hạn của dữ liệu cá nhân còn phụ thuộc ý kiến pháp lý (ASM-21) và DPIA ở cổng G4 của [PLAN].

### 10.1 Lưu giữ dữ liệu

#### 10.1.1 Nguyên tắc

| # | Nguyên tắc | Nội dung | Kiểm bởi |
|---|---|---|---|
| 1 | Một nguồn cho mọi thời hạn | Mọi thời hạn là biến `HCOS_RETENTION_*` (§3.8) hoặc biến riêng đã nêu (`HCOS_BUS_IDEM_TTL_S`, `HCOS_API_IDEMPOTENCY_TTL_S`); mã nguồn **không** chứa số ngày; số liệu trong các bảng của mục này là **giá trị khởi điểm** | `infra-lint` (§4.14); §10.6 mục 1 |
| 2 | Quan hệ giữa các thời hạn được kiểm | 13 quan hệ ở §10.1.3; vi phạm ⇒ `infra-lint` đỏ và service từ chối khởi động (cùng cách với §9.3.3) | §10.6 mục 1 |
| 3 | Dữ liệu dẫn xuất xóa trước, nguồn sự thật xóa sau | Với một run: dữ liệu Mongo và hàng MySQL hết hạn ở `HCOS_RETENTION_RUN_DAYS`; thư mục artifact (nguồn sự thật, [01 §12.3]) sống thêm `HCOS_RETENTION_ARTIFACT_GRACE_DAYS` để nạp lại (job `reindex`, §6.7) nếu xóa nhầm | §10.6 mục 4 |
| 4 | Chỉ xóa cái đã kết thúc | **không bao giờ** xóa run `queued`, `starting`, `running`, `paused`; hàng `outbox_events` chưa phát; thư mục artifact của run còn hoạt động | §10.6 mục 4, 5 |
| 5 | Giữ khi nghi ngờ | thiếu dữ liệu, đọc lỗi, `manifest.json` hoặc `artifacts.json` hỏng, không giữ được khóa quét, cờ `retention.freeze` bật (cờ mới, §13.4) hoặc `HCOS_RETENTION_SWEEP_ENABLED` = false ⇒ **không xóa**; lỗi làm bộ quét bỏ qua mục đó chứ không làm nó xóa | §10.6 mục 4, 6 |
| 6 | Xóa theo lô nhỏ, có hạn, lặp lại được | lô `HCOS_RETENTION_BATCH_COUNT` hàng; mỗi lượt tối đa `HCOS_RETENTION_PASS_MAX_S`; mọi bước idempotent; dừng giữa chừng thì lượt sau làm tiếp | §10.6 mục 4 |
| 7 | Xóa hàng loạt để lại dấu vết | mỗi nhiệm vụ trong mỗi lượt ghi **một** hàng `audit_log` (`action` = `retention.sweep`, `resource_type` = tên nhiệm vụ, `outcome`, `details` = số đã xóa và thời gian chạy; không chứa định danh người dùng) | §10.6 mục 4 |
| 8 | Xóa thật, không đánh dấu | dữ liệu cá nhân hết hạn (token, báo cáo công dân, nhật ký ứng dụng) bị xóa vật lý; ẩn danh hóa tài khoản là ngoại lệ duy nhất, nêu ở §5.5 | TST-E2E-06; bộ quét lưu giữ ở §10.6 hàng 5 |

#### 10.1.2 Bảng thời hạn

**Tệp và volume**

| # | Đối tượng | Thời hạn khởi điểm | Tính từ | Chủ xóa và cơ chế | Nhãn |
|---|---|---|---|---|---|
| 1 | `vol_ds/raw/<source_id>/<job_id>/…` (dữ liệu thô nguyên trạng) | `HCOS_RETENTION_RAW_DAYS` = 180 ngày | `ingest_jobs.finished_at` của job tạo tệp | `svc-ingest` xóa tệp rồi gỡ thư mục rỗng; một giá trị chung cho mọi nguồn (thời hạn riêng từng nguồn: §13.5) | **U**; VERIFY-BEFORE-USE |
| 2 | `vol_ds/interim/<job_id>/…` (dữ liệu trung gian) | `HCOS_RETENTION_INTERIM_DAYS` = 14 ngày | như trên | `svc-ingest` | **U**; VERIFY-BEFORE-USE |
| 3 | `vol_ds/<dataset_id>/` (tập đã xử lý, có `manifest.json`) | **không tự động xóa** | – | chỉ lệnh `ops:dataset-remove` của ROLE-ADMIN, từ chối khi còn thư mục run chưa xóa có `manifest.json` tham chiếu `dataset_id` (§13.5) | **T** |
| 4 | `vol_scn/<sha256>.json` | giữ khi còn hàng `scenario_versions` tham chiếu băm; mồ côi quá `HCOS_RETENTION_ORPHAN_AGE_H` = 24 giờ thì xóa | thời điểm sửa tệp | `svc-api` (chủ ghi duy nhất) | **U**; VERIFY-BEFORE-USE |
| 5 | `vol_art/<run_id>/` đã niêm phong | `HCOS_RETENTION_RUN_DAYS` + `HCOS_RETENTION_ARTIFACT_GRACE_DAYS` = 37 ngày, **trừ** run còn hàng `runs` (trong hạn hoặc ghim) | mốc tham chiếu `t_ref` (§10.1.4 mục 5) | `svc-api` quyết định (đọc `vol_art` chỉ-đọc), `svc-sim` xóa theo lệnh `purge` (§10.5.3) | **U**; VERIFY-BEFORE-USE |
| 6 | `vol_art/<run_id>/` chưa niêm phong, run không hoạt động hoặc không có hàng `runs` | `HCOS_RETENTION_ORPHAN_AGE_H` = 24 giờ | thời điểm sửa muộn nhất trong thư mục | như dòng 5 | **U**; VERIFY-BEFORE-USE |
| 7 | `vol_art/<run_id>/spool/` | xóa ngay khi niêm phong; sót lại thì xóa lúc `svc-sim` khởi động nếu run không hoạt động | – | `svc-sim` | **T** |
| 8 | `vol_art/<run_id>/**/.tmp-*` (ghi dở) | xóa khi quá 1 giờ | thời điểm sửa | `svc-sim` lúc khởi động và mỗi lần niêm phong | **U**; VERIFY-BEFORE-USE |
| 9 | `vol_bak/**` | `HCOS_RETENTION_BACKUP_DAYS` = 14 ngày và luôn giữ ≥ `HCOS_RETENTION_BACKUP_MIN_COUNT` = 3 bộ đã kiểm | `set.json.finished_at` | service `backup` (§10.2.3) | **U**; VERIFY-BEFORE-USE |
| 10 | `prometheus_data`, `grafana_data`, `otel_data`, nhật ký container | Prometheus 15 ngày (§4.6); `otel_data` quay vòng theo tuổi và dung lượng (§11.4.4); `json-file` 10 MiB × 5 (§4.9) | – | cấu hình của từng thành phần | **U**; VERIFY-BEFORE-USE |

**MySQL**

| # | Bảng | Thời hạn khởi điểm | Điều kiện xóa | Chủ xóa | Nhãn |
|---|---|---|---|---|---|
| 1 | `users` | giữ; xóa tài khoản = ẩn danh hóa (§5.5) | – | – | **T** |
| 2 | `refresh_tokens` | `HCOS_RETENTION_TOKEN_DAYS` = 30 ngày | `expires_at` hoặc thời điểm thu hồi cũ hơn hạn | `svc-api` | **U**; VERIFY-BEFORE-USE |
| 3 | `refresh_token_families` | như trên | họ hết hạn hoặc thu hồi quá hạn **và** không còn token nào (xóa token trước, họ sau; khóa ngoại RESTRICT) | `svc-api` | **U**; VERIFY-BEFORE-USE |
| 4 | `scenarios`, `scenario_versions`, `interventions`, `calibrations` | giữ cho tới khi người dùng hoặc ROLE-ADMIN xóa | khóa ngoại RESTRICT chặn xóa khi còn `runs` tham chiếu | – | **T** |
| 5 | `runs` | `HCOS_RETENTION_RUN_DAYS` = 30 ngày | `status` ∈ `completed`, `failed`, `cancelled`; `now − t_ref ≥` hạn; `is_pinned` = 0; không còn hàng `run_branches` có `parent_run_id` = run này; `retention.freeze` tắt | `svc-api` (sau khi xóa dữ liệu Mongo của run, §10.5.2) | **U**; VERIFY-BEFORE-USE |
| 6 | `run_branches` | cùng đời với run **con** | xóa hàng có `child_run_id` = run bị xóa, cùng giao dịch với `runs` | `svc-api` | **T** |
| 7 | `datasets` (danh mục) | giữ; hàng theo vòng đời của tập ở `vol_ds` | `ops:dataset-remove` | `svc-api` theo lệnh | **T** |
| 8 | `audit_log` | `HCOS_RETENTION_AUDIT_DAYS` = 365 ngày | `occurred_at`; xóa theo lô, thứ tự khóa ULID | `svc-api` (tài khoản `core` có `DELETE` riêng cho bảng này, §5.3) | **U**; VERIFY-BEFORE-USE |
| 9 | `feature_flags` | giữ | – | – | **T** |
| 10 | `idempotency_keys` | `HCOS_API_IDEMPOTENCY_TTL_S` = 86400 s | `expires_at < now`; đường đọc luôn bỏ qua hàng quá hạn (§9.4.3) nên quét trễ không đổi hành vi | `svc-api` | **U**; VERIFY-BEFORE-USE |
| 11 | `outbox_events` (cả hai lược đồ) | hàng **đã phát**: min(`HCOS_RETENTION_RUN_DAYS`, 7) = 7 ngày sau `published_at`; hàng **chưa phát**: không bao giờ xóa | `published_at` không rỗng và quá hạn | `svc-api` cho `hcos_core`; `svc-ingest` cho `hcos_ingest` | **U**; VERIFY-BEFORE-USE |
| 12 | `consumed_events` (cả hai lược đồ) | `HCOS_BUS_IDEM_TTL_S` = 604800 s | `consumed_at` quá hạn | như dòng 11 | **U**; VERIFY-BEFORE-USE |
| 13 | `hcos_ingest.dedupe_keys` | `HCOS_RETENTION_DEDUPE_DAYS` = 90 ngày | `first_seen_at`; job nạp chỉ được yêu cầu cửa sổ `since` không cũ hơn hạn này (kiểm khi tạo job, lỗi E-API-001 với `pointer` tới `since`; ghi ở §13.4) | `svc-ingest` | **U**; VERIFY-BEFORE-USE |
| 14 | `hcos_ingest.ingest_batches`, `ingest_jobs` | `HCOS_RETENTION_RAW_DAYS` = 180 ngày | job kết thúc quá hạn; xóa lô trước, job sau (khóa ngoại RESTRICT) | `svc-ingest` | **U**; VERIFY-BEFORE-USE |
| 15 | `sources`, `source_licences`, `schema_fingerprints` | giữ | – | – | **T** |

**MongoDB, Redis và các kho khác**

| # | Đối tượng | Thời hạn khởi điểm | Cơ chế | Chủ xóa | Nhãn |
|---|---|---|---|---|---|
| 1 | `ts_field_edge`, `ts_field_od`, `ts_kpi`, `ts_valid` (xóa theo `meta.run_id`); `run_events`, `cortex_decisions`, `load_ledger` (xóa theo `run_id`) | `HCOS_RETENTION_RUN_DAYS` = 30 ngày sau khi run kết thúc, trừ run ghim | bộ quét (§10.5.2) | `svc-api` (vai `api`, quyền `remove` bổ sung ở §6.3, ghi ở §13.4) | **U**; VERIFY-BEFORE-USE |
| 2 | `obs_*` | `HCOS_RETENTION_OBS_DAYS` = 1825 ngày | xóa theo thời gian nếu MongoDB hỗ trợ (§6.8 mục 2); nếu không, bỏ qua ở MVP | `svc-ingest` (vai `ingest`, quyền `remove` bổ sung, §13.4) | **U**; VERIFY-BEFORE-USE |
| 3 | `citizen_reports` | 90 ngày ([01 §11.2]) | chỉ mục TTL trên `expires_at` (do MongoDB tự xóa) | MongoDB | **U**; VERIFY-BEFORE-USE |
| 4 | `app_logs` | `HCOS_RETENTION_APPLOG_DAYS` = 14 ngày | chỉ mục TTL trên `expires_at` | MongoDB | **U**; VERIFY-BEFORE-USE |
| 5 | `geo_features` | theo phiên bản tập dữ liệu | gỡ bản của tập đã gỡ (`datasets.is_active` = 0 và quá hạn) | `svc-ingest` | **U**; VERIFY-BEFORE-USE |
| 6 | Redis: stream, DLQ, khóa có TTL | cắt theo `MAXLEN` và TTL của từng khóa (§7.4, §7.5) | Redis tự xóa; **không** có bộ quét riêng | Redis | **T** |
| 7 | Khóa `hcos:lock:sweeper` | TTL 120 s, gia hạn mỗi 40 s (§7.4) | giữ bởi tiến trình quét của `svc-api` | `svc-api` | **T** |

#### 10.1.3 Quan hệ giữa các thời hạn

Mười ba quan hệ dưới đây là điều kiện **bắt buộc**: `infra-lint` kiểm trên cấu hình đã ghép của mọi môi trường, và mô-đun cấu hình của mỗi service kiểm phần quan hệ mà service nhận đủ biến lúc khởi động; vi phạm ⇒ từ chối khởi động. Các giá trị trong bảng đã được chạy lại bằng tập lệnh tính (kết quả **C**).

| # | Quan hệ | Giá trị khởi điểm | Lý do | Nhãn |
|---|---|---|---|---|
| 1 | `HCOS_RETENTION_ARTIFACT_GRACE_DAYS` ≥ 1; thời hạn artifact (RUN + GRACE) > thời hạn hàng `runs` (RUN) | 7 ≥ 1; 37 > 30 | ân hạn để nạp lại Mongo từ artifact sau khi hàng và dữ liệu Mongo đã xóa | **C** |
| 2 | thời hạn giữ hàng `outbox_events` đã phát ≤ `HCOS_BUS_IDEM_TTL_S` | min(30, 7) ngày = 604800 s ≤ 604800 s | phát lại từ outbox không được vượt cửa sổ khử trùng của consumer, nếu không sự kiện cũ có thể áp dụng hai lần (§7.8, §7.9) | **C** |
| 3 | `HCOS_RETENTION_SWEEP_INTERVAL_S` ≤ `HCOS_RETENTION_ARTIFACT_GRACE_DAYS` × 86400 ÷ 4 | 21600 ≤ 151200 | có ít nhất 4 lượt quét trong thời gian ân hạn nên một lượt hỏng không ăn hết ân hạn | **C** |
| 4 | `HCOS_RETENTION_PASS_MAX_S` < `HCOS_RETENTION_SWEEP_INTERVAL_S` | 1800 < 21600 | các lượt quét không chồng nhau | **C** |
| 5 | TTL khóa `hcos:lock:sweeper` ≥ 3 × chu kỳ gia hạn | 120 s ≥ 3 × 40 s | chịu mất hai lần gia hạn liên tiếp trước khi khóa hết hạn (§7.4) | **C** |
| 6 | `HCOS_RETENTION_RAW_DAYS` ≥ `HCOS_RETENTION_INTERIM_DAYS` | 180 ≥ 14 | dữ liệu trung gian dựng lại được từ dữ liệu thô, không ngược lại | **C** |
| 7 | `HCOS_RETENTION_ORPHAN_AGE_H` × 3600 > `HCOS_SIM_RUN_MAX_WALL_S` | 86400 > 14400 | thư mục chưa niêm phong chưa thể thuộc run còn sống khi đã quá trần thời gian thật | **C** |
| 8 | ⌊`HCOS_RETENTION_BACKUP_DAYS` × 24 ÷ `full.interval_h`⌋ ≥ `HCOS_RETENTION_BACKUP_MIN_COUNT` | ⌊14 × 24 ÷ 24⌋ = 14 ≥ 3 | luôn còn đủ số bộ đã kiểm sau khi dọn (§10.2.3) | **C** |
| 9 | `binlog_expire_logs_seconds` (§5.2) ≥ 4 × `binlog.max_gap_s` | 604800 ≥ 4 × 3600 = 14400 | bản sao binlog trễ vài giờ vẫn đuổi kịp trước khi máy chủ xóa nhật ký | **C** |
| 10 | 0 < `HCOS_RETENTION_DISK_WARN_RATIO` < `HCOS_RETENTION_DISK_STOP_RATIO` < `HCOS_RETENTION_DISK_HARD_RATIO` < 1 | 0,80 < 0,90 < 0,97 < 1 | ba bậc đĩa có thứ tự (§10.5.4) | **C** |
| 11 | `rto.image_min` + `rto.data_min` + `rto.verify_min` ≤ `rto.target_min` | 30 + 120 + 30 = 180 ≤ 240 phút | đường găng khôi phục nằm trong mục tiêu (§10.2.1) | **C** |
| 12 | `HCOS_SIM_RUN_DISK_QUOTA_MIB` × 1,048576 ≥ 1,5 × cỡ run lớn nhất theo thiết kế (E = 50 000 cạnh, cadence 60 s) | 4295,0 MB ≥ 1,5 × 633,4 MB = 950,1 MB | trần dung lượng không cắt run hợp lệ lớn nhất (§10.5.4) | **C** |
| 13 | `HCOS_RETENTION_AUDIT_DAYS` ≥ 90 | 365 ≥ 90 | nhật ký kiểm toán giữ tối thiểu 90 ngày ([AGENTS_RULES §8.2]) | **C** |

#### 10.1.4 Ghim và dòng dõi run

| # | Quy tắc | Nội dung |
|---|---|---|
| 1 | Ghim | `runs.is_pinned` = 1 do một điểm cuối **mới** thuộc nhóm API-RUN đặt hoặc bỏ (số hiệu do [01] cấp khi nhận bản vá ở §13.4); chỉ ROLE-ADMIN; mỗi lần đổi ghi `audit_log` với `action` = `run.pin` hoặc `run.unpin` và `resource_type` = `run`, `resource_id` = `run_id` |
| 2 | Phạm vi của ghim | giữ đồng thời hàng `runs`, dữ liệu Mongo và thư mục artifact; thư mục của run ghim nằm trong sao lưu (§10.2.1). Khái niệm run **published** ở [01 §12.3] được hiện thực bằng ghim |
| 3 | Tổ tiên của run còn giữ | run còn hàng `run_branches` với vai `parent_run_id` thì **không** bị xóa; khi mọi con đã bị xóa, hàng con ở `run_branches` biến mất theo con, run cha thành ứng viên ở lượt quét kế (xóa lá trước, gốc sau). Run con được ghim giữ cả chuỗi tổ tiên |
| 4 | Run con tự đủ | run rẽ nhánh **sao** checkpoint điểm rẽ vào `checkpoints/` của chính nó (§10.4.5), nên phát lại run con không cần thư mục run cha; quan hệ cha–con chỉ cần cho truy vết nguồn gốc (TST-E2E-04) |
| 5 | Mốc tham chiếu | `t_ref` = max(`finished_at`, thời điểm `run.unpin` gần nhất của run trong `audit_log`); bỏ ghim **khởi động lại** đồng hồ lưu giữ, kể cả khi hàng `runs` đã không còn (tra `audit_log` theo `resource_type` và `resource_id`, có chỉ mục) |
| 6 | Giữ pháp lý | ở MVP chỉ có hai công cụ: ghim từng run và cờ toàn cục `retention.freeze`; giữ theo đối tượng pháp lý (vụ việc, người dùng) là điểm mở (§13.5) |

### 10.2 Sao lưu và khôi phục

#### 10.2.1 Phạm vi, RPO và RTO

| # | Thành phần | Sao lưu | Cách | Nhịp | Ghi chú |
|---|---|---|---|---|---|
| 1 | MySQL `hcos_core` và `hcos_ingest` | có | **một** lệnh dump logic nhất quán cho cả hai lược đồ (ghi vị trí binlog lúc bắt đầu) cộng bản sao nhật ký nhị phân | dump 24 giờ; binlog 15 phút | tài khoản và quyền **không** nằm trong bản sao lưu; tạo lại từ bí mật và tập lệnh khởi tạo (§5.3) |
| 2 | MongoDB `hcos_ts` | có | dump logic cơ sở dữ liệu (không dùng oplog) | 24 giờ | không cần nhất quán giữa các tập: sổ nạp và job `reindex` sửa phần lệch (§6.7); nếu công cụ không dump được tập time-series: §13.5 |
| 3 | Redis | tốt nhất có thể | chép `dump.rdb` (gắn chỉ-đọc) | 15 phút | không bắt buộc cho khôi phục (§10.2.5 bước 8) |
| 4 | `vol_ds` | có, trừ `interim/` | chép tăng dần: thư mục hoặc tệp bất biến chỉ chép một lần | 24 giờ | `raw/` được chép vì không chắc tải lại được |
| 5 | `vol_scn` | có | như dòng 4 | 24 giờ | |
| 6 | `vol_art` | có, **chỉ** run đã niêm phong | như dòng 4 | 24 giờ | run chưa niêm phong **không** nằm trong sao lưu: sau sự cố tiếp tục từ checkpoint cục bộ (§10.4.5) hoặc chạy lại |
| 7 | `prometheus_data`, `grafana_data`, `otel_data` | không | dựng lại; dashboard và quy tắc cảnh báo ở Git (`infra/observability/`); chuỗi metric lịch sử, vết và log đã lấy mẫu chấp nhận mất | – | §11 |
| 8 | Bí mật (`HCOS_SECRETS_DIR`) | **không** | ngoài bản sao lưu dữ liệu (§8.11 mục 6); người vận hành giữ ở nơi riêng | – | khôi phục không tạo lại bí mật |
| 9 | Mã nguồn, manifest tham số và mô hình, cấu hình | không (Git) | – | – | – |

| # | Thành phần | RPO mục tiêu | Cơ chế bảo đảm | Nhãn |
|---|---|---|---|---|
| 1 | MySQL | 15 phút | bản sao binlog mỗi 15 phút; giao dịch đã commit không mất trong máy chủ nhờ `sync_binlog` = 1 (§5.2) | **U**; VERIFY-BEFORE-USE |
| 2 | MongoDB: dữ liệu của run đã niêm phong | 0 về nội dung | dựng lại từ artifact bằng job `reindex` (§6.7 mục 4) | **T** |
| 3 | MongoDB: `obs_*`, `citizen_reports`, `geo_features`, `app_logs` | 24 giờ | dump hằng ngày; `obs_*` có thể nạp lại từ `vol_ds/raw` trong 180 ngày | **U**; VERIFY-BEFORE-USE |
| 4 | Redis | 30 phút = 900 s nhịp `save 900 1` (§7.2) + 900 s chu kỳ chép | không bắt buộc | **C** |
| 5 | `vol_ds`, `vol_scn`, `vol_art` (run đã niêm phong) | 24 giờ | chép tăng dần | **U**; VERIFY-BEFORE-USE |

Mục tiêu thời gian khôi phục (RTO) là **240 phút** từ hệ trống tới `readyz` xanh với tổng dữ liệu cần chép lại ≤ 100 GB (**U**; VERIFY-BEFORE-USE). Đường găng:

| # | Giai đoạn | Ngân sách | Ghi chú | Nhãn |
|---|---|---|---|---|
| 1 | dựng hạ tầng: kéo image theo digest, khởi tạo CSDL trống (`rto.image_min`) | 30 phút | | **U**; VERIFY-BEFORE-USE |
| 2 | khôi phục dữ liệu: MySQL, MongoDB và tệp, chạy song song theo thành phần (`rto.data_min`) | 120 phút | 100 GB ÷ 7200 s ≈ 13,9 MB/s thông lượng cần có | **C**; **U** |
| 3 | kiểm băm, đối soát, khởi động dịch vụ (`rto.verify_min`) | 30 phút | | **U**; VERIFY-BEFORE-USE |
| 4 | đường găng | 180 phút ≤ `rto.target_min` = 240 phút | dư 60 phút cho sự cố nhỏ (quan hệ 11, §10.1.3) | **C** |

Các số RPO và RTO ở trên **giả định `vol_bak` còn nguyên**. Bản sao lưu nằm trên cùng máy chủ không chống được mất máy: người vận hành **phải** đồng bộ `vol_bak` sang nơi ngoài máy chủ ít nhất sau mỗi bộ đầy đủ (ngoài phạm vi Compose; bằng chứng đồng bộ ghi vào sổ vận hành của [13]). Thiếu bản ngoài máy là rủi ro đề xuất thêm ở [14] (§13.4).

#### 10.2.2 Thành phần Compose

Sao lưu và khôi phục là hai service của tệp mới `compose.backup.yaml` (hồ sơ `backup` và `restore`; thêm vào §4.3, §4.4, §4.6, §4.7, §4.8, §4.10, §4.14 theo danh sách ở §13.4). Cả hai dùng **một** image dựng từ `infra/backup/Dockerfile`; công cụ và phiên bản pin ở §1.2 (MySQL client 8.4.x, MongoDB Database Tools 100.x, `redis-cli` và `redis-check-rdb` cùng dòng với Redis, `zstd` 1.5.x; đều **U**, chốt ở P9-DEV-01).

| # | Hạng mục | `backup` | `restore` |
|---|---|---|---|
| 1 | Hồ sơ | `backup` (bật ở `prod-like` và khi diễn tập; **không** bật ở `dev`, `test`) | `restore`; **không** nằm trong danh sách hồ sơ mặc định của bất kỳ môi trường nào |
| 2 | Loại | service chạy liên tục, `restart: unless-stopped` | job một lần, `restart: "no"`, chạy bằng `compose run --rm restore <lệnh>` |
| 3 | UID:GID | 10001:10001 | 10001:10001 |
| 4 | Mạng | `net_data` | `net_data` |
| 5 | Volume | `vol_bak` ghi; `vol_ds`, `vol_scn`, `vol_art`, `redis_data` **chỉ đọc** | `vol_bak` chỉ đọc; `vol_ds`, `vol_scn`, `vol_art` **ghi** (ngoại lệ có tên ở `infra-lint` kiểm 8, §4.14) |
| 6 | Bí mật | `mysql_backup_password`, `mongo_backup_password` | `mysql_restore_password`, `mongo_restore_password` (**không** dùng tài khoản gốc) |
| 7 | `depends_on` | `mysql`, `mongo`: `service_healthy` | `mysql`, `mongo`: `service_healthy` |
| 8 | Tài nguyên | `mem_limit` 512 MiB, `cpus` 1,0 | `mem_limit` 1024 MiB, `cpus` 2,0 |
| 9 | Biến môi trường | `HCOS_ENV`, `HCOS_LOG_LEVEL`, `HCOS_RETENTION_BACKUP_DAYS`, `HCOS_RETENTION_BACKUP_MIN_COUNT`, `HCOS_MYSQL_HOST`, `HCOS_MYSQL_PORT`, `HCOS_MONGO_HOSTS`, `HCOS_MONGO_REPLICA_SET`, `HCOS_MONGO_DATABASE`, `HCOS_MONGO_AUTH_SOURCE` | như `backup` trừ hai biến `HCOS_RETENTION_BACKUP_*` |
| 10 | Cứng hóa | đủ §4.9, **không** ngoại lệ | đủ §4.9; ngoại lệ **duy nhất** là chiều ghi ở dòng 5 |
| 11 | Cấu hình | tệp chỉ-đọc `infra/backup/backup.yaml` qua `configs` (bảng dưới) | cùng tệp |
| 12 | Thăm dò sức khỏe | tệp nhịp `/tmp/backup.hb` (tmpfs) do tiến trình ghi mỗi 30 s; *healthy* khi tuổi tệp ≤ 90 s; **không** phụ thuộc kết quả của bộ sao lưu (thất bại báo bằng cảnh báo ở §10.2.6, không làm container đỏ) | không có (job một lần) |
| 13 | Đóng êm | `stop_grace_period` 60 s: hoàn tất bước hiện tại, để lại `*.partial` (§10.2.3) | 30 s; SIGTERM giữa chừng ⇒ dừng ở ranh giới bước, ghi trạng thái, không tự hoàn tác |

Tài khoản `backup` ở MySQL có thêm `REPLICATION SLAVE` để đọc nhật ký nhị phân từ xa (§5.3 hàng 6); hai tài khoản `backup` (MySQL, MongoDB) chỉ đọc. Job `restore` dùng hai tài khoản riêng `restore` (MySQL: §5.3 hàng 7; MongoDB: §6.3 hàng 7), **không** dùng tài khoản gốc, và chỉ chạy sau khi mọi service ứng dụng đã dừng. Tên tài khoản và đường dẫn bí mật của cả hai vai là hằng số ở khóa `accounts` của `backup.yaml` (bảng dưới), không đi qua biến môi trường. Nếu bộ quyền của `restore` không đủ để phát lại nhật ký nhị phân (**U**, §13.5), bước 3 của §10.2.5 do người vận hành chạy bằng tài khoản `root` bên trong container `mysql` và ghi EV.

**Tham số lịch và ngân sách** (`infra/backup/backup.yaml`; không phải biến môi trường):

| # | Khóa | Giá trị khởi điểm | Ý nghĩa | Nhãn |
|---|---|---|---|---|
| 1 | `full.interval_h` | 24 | khoảng giữa hai bộ đầy đủ | **U**; VERIFY-BEFORE-USE |
| 2 | `full.start_local` | `02:30` giờ `Asia/Ho_Chi_Minh` | giờ bắt đầu bộ đầy đủ | **U**; VERIFY-BEFORE-USE |
| 3 | `binlog.copy_interval_min` | 15 | chu kỳ chép binlog (và `dump.rdb`) | **U**; VERIFY-BEFORE-USE |
| 4 | `binlog.max_gap_s` | 3600 | khoảng cách tối đa chấp nhận giữa hai lần chép thành công; vượt ⇒ cảnh báo | **U**; VERIFY-BEFORE-USE |
| 5 | `files.include` | `vol_ds/raw`, `vol_ds/<dataset_id>`, `vol_scn`, `vol_art/<run_id>` đã niêm phong | phạm vi chép tệp | **U**; VERIFY-BEFORE-USE |
| 6 | `files.exclude` | `vol_ds/interim`, `spool/`, `.tmp-*`, run chưa niêm phong | | **U**; VERIFY-BEFORE-USE |
| 7 | `mongo.exclude_collections` | rỗng | dùng khi công cụ không dump được time-series (§13.5) | **U**; VERIFY-BEFORE-USE |
| 8 | `rto.image_min`, `rto.data_min`, `rto.verify_min`, `rto.target_min` | 30, 120, 30, 240 | ngân sách đường găng (§10.2.1) | **U**; VERIFY-BEFORE-USE |
| 9 | `verify.after_set` | true | luôn kiểm băm bộ mới ngay sau khi ghi | **T** |
| 10 | `accounts` | `backup`: MySQL `backup`, MongoDB `backup`; `restore`: MySQL `restore`, MongoDB `restore`; tệp bí mật `/run/secrets/<mysql|mongo>_<tài khoản>_password` | tên và đường dẫn cố định theo vai; không qua biến môi trường | **T** |
| 11 | `status.port` | 6010 | cổng bộ lắng nghe trạng thái chỉ-đọc ở `net_data`: một điểm cuối `GET /v1/status` (§11.5.4); chỉ vai `backup` mở; `svc-api` hỏi | **U**; VERIFY-BEFORE-USE |

**Tùy chọn công cụ bắt buộc**

| # | Công cụ | Tùy chọn | Lý do | Nhãn |
|---|---|---|---|---|
| 1 | dump MySQL | một lệnh cho `--databases hcos_core hcos_ingest`; `--single-transaction` (ảnh chụp nhất quán của InnoDB, không khóa bảng); `--source-data=2` (ghi tọa độ binlog dạng chú thích); `--no-tablespaces` (tài khoản không có `PROCESS`); `--hex-blob`; `--default-character-set=utf8mb4`; nén `zstd` | nhất quán giữa hai lược đồ tại **một** tọa độ binlog | **T** |
| 2 | chép binlog | đọc từ xa dạng thô, một tệp một lần; tệp đang ghi được chép lại (ghi đè) ở mỗi chu kỳ; tệp đã đóng chép một lần | RPO 15 phút | **T** |
| 3 | dump MongoDB | `--db=hcos_ts`, `--gzip`, một tệp lưu trữ; **không** `--oplog` (không dùng cùng `--db`) | nhất quán giữa các tập không cần thiết (bảng §10.2.1 dòng 2) | **T**; **U** cho time-series |
| 4 | kiểm RDB | `redis-check-rdb` trên bản chép | phát hiện bản hỏng | **T** |
| 5 | băm | SHA-256 chữ thường 64 ký tự cho mọi tệp của bộ | khớp quy ước §10.3.1 | **T** |

#### 10.2.3 Quy trình sao lưu

```text
procedure BACKUP_SERVICE()                      # service `backup`, một tiến trình
  every binlog.copy_interval_min : BINLOG_COPY() ; RDB_COPY()
  every full.interval_h at full.start_local : FULL_SET() ; PRUNE()
  at start : xóa mọi thư mục sets/*.partial còn sót ; khôi phục binlog/STATE.json
  on SIGTERM : hoàn tất bước hiện tại, để lại *.partial (sẽ bị xóa lần khởi động sau)

procedure FULL_SET()
  lấy khóa tệp vol_bak/LOCK ; nếu không lấy được ⇒ bỏ lượt, cảnh báo
  id ← ULID ; dir ← vol_bak/sets/<id>.partial
  1. MYSQL_DUMP  : một lần dump cho hai lược đồ ; ghi (binlog_file, binlog_pos) ; nén ; băm
  2. MONGO_DUMP  : dump hcos_ts (trừ mongo.exclude_collections) ; băm
  3. RDB         : chép dump.rdb mới nhất nếu đọc được ; băm ; ghi thời điểm sửa của nó
  4. FILES       : với mỗi mục bất biến thuộc files.include chưa có trong vol_bak/files/ :
                     chép về .tmp rồi đổi tên ; băm lại ; so với băm trong manifest.json hoặc artifacts.json của mục
  5. COUNTS      : đếm hàng từng bảng MySQL ; đếm tài liệu từng tập Mongo (ước lượng được)
  6. GHI set.json (tạm rồi đổi tên) ; đổi tên <id>.partial thành <id> ; ghi vol_bak/LATEST
  7. VERIFY(id)

procedure BINLOG_COPY()
  files ← SHOW BINARY LOGS trên máy chủ
  chép mọi tệp từ STATE.next_closed tới tệp hiện hành (tệp hiện hành ghi đè bản trước)
  cập nhật STATE.next_closed, STATE.copied_at ; ghi .part rồi đổi tên
  nếu now − STATE.copied_at_trước > binlog.max_gap_s ⇒ cảnh báo

procedure VERIFY(id)
  băm lại mọi tệp ; kiểm nén (zstd test) ; kiểm RDB ; đối chiếu files[] với băm đã ghi
  ghi verify.json {status ∈ ok, failed ; checked_at ; failures[]}
  failed ⇒ giữ bộ nhưng không tính vào HCOS_RETENTION_BACKUP_MIN_COUNT ; cảnh báo

procedure PRUNE()
  keep ← bộ đã kiểm có finished_at ≥ now − HCOS_RETENTION_BACKUP_DAYS ngày
  nếu |keep| < HCOS_RETENTION_BACKUP_MIN_COUNT : thêm các bộ đã kiểm mới nhất còn lại cho đủ
  xóa bộ ngoài keep ; xóa binlog cũ hơn bộ cũ nhất trong keep
  xóa mục vol_bak/files/ không bộ nào trong keep tham chiếu
  không bao giờ xóa bộ đã kiểm cuối cùng
```

#### 10.2.4 Bố cục `vol_bak` và `set.json`

| # | Đường dẫn trong `vol_bak` | Nội dung |
|---|---|---|
| 1 | `LATEST` | tệp một dòng: `set_id` của bộ đã kiểm mới nhất; ghi tạm rồi đổi tên |
| 2 | `LOCK` | khóa tệp của tiến trình sao lưu |
| 3 | `sets/<set_id>/set.json` | mô tả bộ (bảng dưới) |
| 4 | `sets/<set_id>/mysql/hcos.sql.zst` | dump hai lược đồ |
| 5 | `sets/<set_id>/mongo/hcos_ts.archive.gz` | dump `hcos_ts` |
| 6 | `sets/<set_id>/redis/dump.rdb` | bản chép Redis (có thể vắng) |
| 7 | `sets/<set_id>/verify.json` | kết quả kiểm băm |
| 8 | `files/<volume>/<đường dẫn tương đối>` | cây tệp dùng chung cho mọi bộ (`vol_ds`, `vol_scn`, `vol_art`); mục bất biến nên chỉ chép một lần |
| 9 | `binlog/<tên tệp binlog>` và `binlog/STATE.json` | bản sao binlog và trạng thái (tệp đóng kế tiếp cần chép, thời điểm chép) |

| # | Trường `set.json` | Kiểu | Nội dung |
|---|---|---|---|
| 1 | `schema_version` | số nguyên | 1 |
| 2 | `set_id` | chuỗi ULID | |
| 3 | `kind` | chuỗi | `full` |
| 4 | `started_at`, `finished_at` | chuỗi UTC ISO 8601 | |
| 5 | `code_sha`, `tool_versions` | chuỗi; đối tượng | `HCOS_CODE_SHA` của image sao lưu; phiên bản `mysqldump`, `mongodump`, `redis-check-rdb`, `zstd` |
| 6 | `image_digests` | đối tượng | digest của `mysql`, `mongo`, `redis` đang chạy lúc sao lưu |
| 7 | `mysql` | đối tượng | `file`, `size_bytes`, `sha256`, `binlog_file`, `binlog_pos`, `schemas` |
| 8 | `mongo` | đối tượng | `file`, `size_bytes`, `sha256`, `started_at`, `finished_at`, `excluded` |
| 9 | `redis` | đối tượng hoặc `null` | `file`, `size_bytes`, `sha256`, `file_mtime` |
| 10 | `files` | mảng | mỗi mục: `path`, `kind` ∈ `dataset`, `scenario`, `run`, `raw`; `sha256` của `manifest.json` hoặc `artifacts.json` (hoặc của tệp, với `vol_scn` và `raw`); `size_bytes` |
| 11 | `counts` | đối tượng | số hàng từng bảng MySQL; số tài liệu từng tập Mongo |
| 12 | `verify` | đối tượng | `status`, `checked_at` (sao từ `verify.json`) |

#### 10.2.5 Khôi phục

Lệnh của job `restore` (§10.2.2): `plan` (chỉ đọc, in bộ được chọn, các bước, thời gian ước lượng), `apply` (thực hiện các bước dưới đây, ghi tiến độ từng bước vào nhật ký), `verify` (chỉ chạy các kiểm ở bước 10). `restore` **từ chối** chạy khi `svc-api`, `svc-ingest`, `svc-sim`, `svc-cortex` hoặc `web` còn trả lời ở cổng quản trị.

| # | Bước | Việc làm | Qua bước khi | Khi lỗi |
|---|---|---|---|---|
| 1 | Chuẩn bị | dừng mọi service ứng dụng; dựng `mysql`, `mongo` trống (volume mới) và đặt bí mật; nếu sang máy mới, dựng stack trống tới khi hai CSDL *healthy* | `restore plan` không báo lỗi | dừng, chưa đổi gì |
| 2 | Chọn bộ | `latest` hoặc một `set_id`; `--until` (UTC) trong khoảng [`started_at` của bộ, thời điểm chép binlog cuối]; mặc định phát lại hết binlog đã chép | `verify.json` là `ok` và băm kiểm lại khớp | chọn bộ cũ hơn đã kiểm |
| 3 | MySQL | nạp dump (tạo lại hai lược đồ); phát lại binlog từ (`binlog_file`, `binlog_pos`) tới `--until` bằng tài khoản `restore` (thiếu quyền: người vận hành chạy bước này bằng `root` trong container `mysql`, ghi EV) | không lỗi; số hàng khớp `counts` cộng phần binlog | xóa lược đồ vừa nạp, thử bộ cũ hơn |
| 4 | Migration | chạy `migrate-core`, `migrate-ingest` (không làm gì nếu khớp; áp migration mới nếu mã mới hơn bản sao lưu) | hai job thoát 0 | dừng, sửa theo §5.9 |
| 5 | MongoDB | chạy `mongo-init` (vai, tập, chỉ mục), rồi nạp dump vào tập đã tạo bằng tài khoản `restore` (không `--drop`) | số tài liệu hợp lý so với `counts` | dừng; hoặc nạp lại bằng `reindex` |
| 6 | Tệp | chép `files/**` về `vol_ds`, `vol_scn`, `vol_art` với chủ sở hữu 10001:10001; kiểm SHA-256 từng `manifest.json` và `artifacts.json` | mọi băm khớp `set.json` | tệp lỗi bị cách ly vào `vol_art/_quarantine/`, báo cáo |
| 7 | Khởi động | khởi động service theo thứ tự §4.8 | `readyz` xanh ở mọi service | dừng, xem nhật ký |
| 8 | Redis | **mặc định không khôi phục tệp**: Redis khởi động rỗng; `ops:outbox-replay` phát lại hàng `outbox_events` chưa phát và đã phát trong 7 ngày (an toàn nhờ `consumed_events`, quan hệ 2 ở §10.1.3). Tùy chọn (**U**, §13.5): nạp `dump.rdb` khi Redis tắt AOF rồi bật lại | stream có consumer nhận lại sự kiện | bỏ qua, ghi sổ |
| 9 | Đối soát | `ops:reconcile-runs` (chỉ đọc, bảng dưới); với run thiếu dữ liệu Mongo: chạy `reindex` | báo cáo không còn mục "cần xử lý" chưa có quyết định | người vận hành quyết định từng mục |
| 10 | Kiểm sau khôi phục | (a) mọi `manifest.json` khớp `manifest_sha256` của hàng `runs` và băm trong `set.json`; (b) số hàng bảng chính khớp `counts` ± phần binlog; (c) `readyz` xanh; (d) run vàng (cấu hình nhỏ, cố định) chạy xong với chuỗi băm `h_k` bằng bản ghi (TST-DET-01); (e) tổng thời gian ≤ `rto.target_min` | cả năm kiểm qua | ghi EV; không đưa vào dùng |

Tài liệu 01 và [10] chưa có lệnh `ops:outbox-replay`, `ops:reconcile-runs`, `ops:dataset-remove`: ghi ở §13.5 để bổ sung vào [01].

**Đối soát sau khôi phục** (`ops:reconcile-runs`, chỉ đọc; chỉ báo cáo, **không** tự sửa):

| # | Tình huống | Phát hiện | Đề xuất xử lý |
|---|---|---|---|
| 1 | hàng `runs` ở `queued`, `starting`, `running`, `paused` nhưng `svc-sim` không biết run (API-SIM-03) | so `runs` với trả lời trạng thái | đưa lại hàng đợi theo cơ chế requeue của [01 §8.1] nếu có checkpoint hợp lệ; nếu không có: `failed` với E-SIM-006 |
| 2 | thư mục `vol_art/<run_id>/` hợp lệ nhưng không có hàng `runs` (hàng mới hơn bản sao lưu) | liệt kê thư mục không có hàng | giữ nguyên, báo người vận hành (không tự tạo hàng vì thiếu `owner_id`); hết hạn theo `t_ref` (§10.1.4 mục 5) |
| 3 | hàng `runs` kết thúc nhưng thiếu thư mục artifact | liệt kê hàng không có thư mục | giữ hàng; báo; dữ liệu Mongo còn thì vẫn truy vấn được |
| 4 | dữ liệu Mongo của run thiếu hoặc lệch | `load_ledger` thiếu chunk hoặc `count` lệch so với `artifacts.json` | chạy `reindex` cho run |
| 5 | hàng `outbox_events` chưa phát | `published_at` rỗng | relay phát lại tự động (§7.8) |

#### 10.2.6 Diễn tập và đầu vào cho giám sát

| # | Hạng mục | Nội dung | Nhãn |
|---|---|---|---|
| 1 | Diễn tập khôi phục | mỗi tháng và trước mỗi cổng G3 và G4 của [PLAN]: khôi phục bộ mới nhất vào hệ trống ở môi trường `ci` rồi chạy năm kiểm của bước 10; ghi thời gian từng bước, so với ngân sách §10.2.1; kết quả ghi vào EV | **U**; VERIFY-BEFORE-USE |
| 2 | Diễn tập một lần ở P9-DEV-01 | một lần khôi phục thử từ bản sao lưu về hệ trống có băm khớp ([PLAN]) | **T** |
| 3 | Đầu vào cho [13] (tên cuối cùng do [13] chốt) | thời điểm bộ đầy đủ thành công gần nhất; thời điểm chép binlog gần nhất và độ trễ so với `binlog.max_gap_s`; số bộ đã kiểm đang giữ so với `HCOS_RETENTION_BACKUP_MIN_COUNT`; kết quả `verify.json` thất bại; tỉ lệ dùng đĩa của `vol_bak`; thời gian và kích thước bộ; thời điểm diễn tập thành công gần nhất | **T** |
| 4 | Cảnh báo tối thiểu | bộ đầy đủ quá 36 giờ chưa có; binlog chưa chép quá `binlog.max_gap_s`; `verify.json` thất bại; số bộ đã kiểm < `HCOS_RETENTION_BACKUP_MIN_COUNT`; `vol_bak` ≥ `HCOS_RETENTION_DISK_WARN_RATIO`; chưa diễn tập quá 35 ngày | **U**; VERIFY-BEFORE-USE |

### 10.3 Định dạng artifact

#### 10.3.1 Quy ước chung

| # | Quy ước | Nội dung | Nhãn |
|---|---|---|---|
| 1 | Văn bản | UTF-8 không BOM; xuống dòng `\n`; mỗi tệp JSON là một tài liệu | **T** |
| 2 | JSON chuẩn tắc | tệp JSON mà băm của nó được ghi ở nơi khác (`manifest.json`, `artifacts.json`, `ckpt.json`, ảnh chụp kịch bản ở `vol_scn`) viết theo RFC 8785 (JSON Canonicalization Scheme) để băm tái lập được; không dùng `NaN`, `Infinity` | **T** |
| 3 | Băm | SHA-256, 64 ký tự thập lục phân chữ thường, tính trên đúng các byte của tệp như đã ghi | **T** |
| 4 | Thời gian | UTC, chuỗi ISO 8601 có hậu tố `Z`, độ phân giải mili giây; thời gian mô phỏng là `sim_time_s` (số giây kể từ `t0`) | **T** |
| 5 | Định danh | `run_id`, `dataset_id` là ULID 26 ký tự; `chunk_seq` là int32 bắt đầu từ 0, tăng nghiêm ngặt theo từng tập | **T** |
| 6 | Ghi nguyên tử | mọi tệp: ghi vào `<tên>.tmp-<token>` cùng thư mục, `fsync` tệp, đổi tên, `fsync` thư mục chứa; **không** ghi đè tệp đã tồn tại (ngoại lệ có tên: `LATEST` và bản sao binlog của tệp hiện hành ở `vol_bak`) | **T** |
| 7 | Bất biến | thư mục run đã niêm phong (có `artifacts.json`) **không** được sửa, thêm hay xóa từng tệp; chỉ `purge` xóa cả thư mục (§10.5.3); volume gắn chỉ-đọc cho bên không ghi (§4.6) | **T** |
| 8 | Tên tệp | chữ thường, số, `-`, `_`, `.`; không khoảng trắng; dài ≤ 128 ký tự; tệp chunk `chunk-<chunk_seq 6 chữ số>`; khi đọc, từ chối tên có `..`, đường dẫn tuyệt đối hoặc liên kết tượng trưng (E-ING-005 ở nhập khẩu, E-SIM-006 ở checkpoint) | **T** |
| 9 | Quyền | chủ sở hữu UID 10001; thư mục 0750, tệp 0640 | **U**; VERIFY-BEFORE-USE |
| 10 | Nén | Parquet và NDJSON dùng `zstd` mức 3 | **U**; VERIFY-BEFORE-USE |
| 11 | Phiên bản lược đồ | mọi manifest và chỉ mục có `schema_version` (số nguyên); bên đọc từ chối phiên bản chính chưa biết; thêm trường tùy chọn **không** đổi phiên bản chính | **T** |
| 12 | Không dữ liệu cá nhân | artifact và manifest **không** chứa email, tên hiển thị, `owner_id`, token, bí mật (§8.11) | **T** |

#### 10.3.2 Bố cục thư mục run `vol_art/<run_id>/`

Hai tên dành riêng ở gốc mỗi volume: `_purge/` (đang xóa) và `_quarantine/` (cách ly, §10.5.5); không trùng ULID nên không lẫn với thư mục run.

| # | Đường dẫn | Ghi lúc | Nội dung | Nạp vào Mongo |
|---|---|---|---|---|
| 1 | `manifest.json` | bắt đầu run | manifest bất biến (§10.3.3); `runs.manifest_sha256` là băm của tệp này | – |
| 2 | `checkpoints/ckpt-<k 8 chữ số>/` | mỗi `K_ckpt` | checkpoint (§10.4.2) | – |
| 3 | `fields/edge/chunk-<n>.parquet` | mỗi chu kỳ checkpoint | trường theo cạnh | `ts_field_edge` |
| 4 | `fields/od/chunk-<n>.parquet` | như trên | trường theo cặp zone | `ts_field_od` |
| 5 | `kpi/chunk-<n>.parquet` | như trên | chuỗi KPI | `ts_kpi` |
| 6 | `valid/chunk-<n>.parquet` | như trên | dư lượng bất biến | `ts_valid` |
| 7 | `events/chunk-<n>.ndjson.zst` | như trên | sự kiện của run, mỗi dòng một phong bì ([01 §7.2]) | `run_events` |
| 8 | `decisions/chunk-<n>.ndjson.zst` | như trên | quyết định Cortex đã ghi: băm đầu vào, phiên bản mô hình, đầu ra, lý do, tham chiếu bằng chứng ([01 §10.1]) | `cortex_decisions` |
| 9 | `report/` | FINALIZE | `summary.json` (tổng hợp MET kèm khoảng tin cậy) và tệp báo cáo do MOD-REP sinh (tên tệp do [10] chốt) | – |
| 10 | `spool/events-<n>.ndjson` | khi Redis lỗi (§7.11) | sự kiện chờ phát | xóa khi niêm phong |
| 11 | `artifacts.json` | FINALIZE, **cuối cùng** | chỉ mục niêm phong (§10.3.4) | – |

**Quy tắc chunk.** Một *chunk* là mọi hàng mà một tập sinh ra trong **một chu kỳ checkpoint** (600 s mô phỏng, `HCOS_SIM_CHECKPOINT_INTERVAL_SIM_S`); chunk **không vượt qua ranh giới checkpoint**. Chunk quá 1 048 576 hàng hoặc 128 MiB chưa nén thì tách thành nhiều tệp liên tiếp (**U**; VERIFY-BEFORE-USE). Nhờ vậy checkpoint hợp lệ kéo theo mọi chunk trước nó đã đóng và niêm phong (§10.4.3 bước 1), và sổ nạp `load_ledger` (`_id` = `<run_id>:<tập>:<chunk_seq>`, §6.7) ánh xạ một-một với tệp. Băm ghi ở sổ là SHA-256 của tệp chunk.

#### 10.3.3 `manifest.json` của run

| # | Trường | Nội dung |
|---|---|---|
| 1 | `schema_version`, `run_id`, `created_at` | 1; ULID; UTC |
| 2 | `version_triple` | `code_sha`; `datasets` (mảng `dataset_id` cùng SHA-256 của `manifest.json` từng tập); `seed_hex` (16 ký tự) |
| 3 | `lockfile_digest`, `image_digest` | băm tệp khóa và digest image lúc chạy ([01 §11.7]) |
| 4 | `scenario_sha256` | băm ảnh chụp kịch bản ở `vol_scn` |
| 5 | `params` | phiên bản bộ tham số hiệu chuẩn và mô hình (tên và băm; DAT-PRM ở [08]) |
| 6 | `feature_flags` | giá trị của các cờ có `is_semantic` = 1 lúc bắt đầu (§5.5 bảng `feature_flags`) |
| 7 | `time` | `t0`, `t_end`, `delta_tau_s` (60), `k_ckpt_steps` (10), `field_cadence_s` (300), `kpi_cadence_s` (60) |
| 8 | `cortex` | `mode` ∈ `live`, `replay`, `fallback`; `model_version` |
| 9 | `parent` | `{run_id, checkpoint_name}` nếu là run rẽ nhánh, ngược lại `null` |
| 10 | `limits` | `disk_quota_mib`, `wall_max_s`, `ram_limit_mib` lúc bắt đầu |
| 11 | `platform` | kiến trúc CPU, phiên bản Python và thư viện số (để so bit-đúng trên cùng nền tảng, TST-DET-03) |

Manifest **không** chứa danh sách quyết định Cortex (chưa biết lúc bắt đầu): danh sách nằm ở `decisions/` và được `artifacts.json` băm. Câu "id quyết định nằm trong manifest của run" ở [01 §10.1] được hiểu là *manifest mở rộng* = `manifest.json` cộng `artifacts.json` (bản vá ở §13.4).

#### 10.3.4 `artifacts.json` (chỉ mục niêm phong)

| # | Trường | Nội dung |
|---|---|---|
| 1 | `schema_version`, `run_id`, `manifest_sha256` | 1; ULID; băm `manifest.json` |
| 2 | `final_status`, `error_code` | `completed`, `failed` hoặc `cancelled`; mã `E-*` hoặc `null` |
| 3 | `started_at`, `finished_at`, `sim_time_end_s`, `steps_committed` | thời gian thật UTC; giây mô phỏng cuối; số bước đã commit |
| 4 | `h_final` | giá trị cuối của chuỗi băm `h_k` ([01 §11.7]) |
| 5 | `files` | mỗi mục: `path`, `size_bytes`, `sha256`, `rows` (với Parquet và NDJSON), `collection`, `chunk_seq`; **mọi** tệp trừ chính `artifacts.json` |
| 6 | `checkpoints` | mỗi mục: `name`, `k`, `sim_time_s`, `ckpt_sha256` |
| 7 | `decisions` | `count`, `first_id`, `last_id` |
| 8 | `totals` | `files`, `bytes` |
| 9 | `sealed_by`, `index_sha256` | `code_sha` của mã niêm phong; SHA-256 của dạng chuẩn tắc (RFC 8785) của đối tượng **không có** trường này |

Niêm phong: (1) đóng và niêm phong mọi chunk đang mở; (2) băm mọi tệp; (3) ghi `artifacts.json` nguyên tử, **tệp cuối cùng**; (4) xóa `spool/`; (5) phát sự kiện kết thúc run mang băm `artifacts.json` (trường do [10] định nghĩa). Run `failed` hoặc `cancelled` cũng niêm phong (giữ checkpoint cuối, E-SIM-003). Worker chết đột ngột để lại thư mục **chưa niêm phong**; run được đưa lại hàng đợi và tiếp tục từ checkpoint (§10.4.5).

#### 10.3.5 Parquet và NDJSON

| # | Hạng mục | Giá trị | Nhãn |
|---|---|---|---|
| 1 | Bản định dạng Parquet | bản mặc định của `pyarrow` đã pin (§1.4); bên ghi phải khai bản đó vào siêu dữ liệu tệp | **U**; VERIFY-BEFORE-USE |
| 2 | Nén, cỡ nhóm hàng | `zstd` mức 3; 1 048 576 hàng mỗi nhóm | **U**; VERIFY-BEFORE-USE |
| 3 | Từ điển | tắt cho cột `double`; bật cho cột chuỗi dạng liệt kê | **U**; VERIFY-BEFORE-USE |
| 4 | Thứ tự hàng | tăng dần theo (`ts`, khóa đối tượng) để đầu ra tất định và nén tốt | **T** |
| 5 | Cột của `fields/edge` | `ts` (timestamp mili giây UTC = `t0` + `sim_time_s`), `edge_id` int32, `flow_pcu_h`, `speed_m_s`, `density_pcu_km`, `queue_length_m`, `travel_time_s` kiểu double, `q` int8; trùng tên và nghĩa với tập `ts_field_edge` ở §6.5 | **T** |
| 6 | Cột của `fields/od`, `kpi`, `valid` | đúng như tập `ts_field_od`, `ts_kpi`, `ts_valid` ở §6.5 | **T** |
| 7 | Siêu dữ liệu tệp | khóa `hcos.schema_version`, `hcos.run_id`, `hcos.collection`, `hcos.chunk_seq` | **T** |
| 8 | NDJSON | mỗi dòng một đối tượng JSON dạng chuẩn tắc, kết thúc `\n`; nén `zstd` một khung mỗi tệp (đuôi `.ndjson.zst`) | **T** |
| 9 | Số thực | IEEE 754 nhị phân64 | **T** |

#### 10.3.6 Định dạng ở `vol_ds` và `vol_scn`

| # | Đường dẫn | Nội dung |
|---|---|---|
| 1 | `vol_ds/raw/<source_id>/<job_id>/<batch_no 6 chữ số>-<8 ký tự đầu của sha256>.<đuôi>` | tệp tải về nguyên trạng (`.gz`, `.zip`, `.csv`, `.json`); băm đầy đủ ở `ingest_batches.sha256` (lệch ⇒ E-ING-007) |
| 2 | `vol_ds/interim/<job_id>/…` | dữ liệu đã làm sạch (đơn vị chuẩn, CRS, UTC), định dạng Parquet |
| 3 | `vol_ds/<dataset_id>/data/*.parquet` | tập đã xử lý; đồ thị mạng thêm `graph.graphml` ([01 §6.5]) |
| 4 | `vol_ds/<dataset_id>/manifest.json` | tối thiểu: `schema_version`, `dataset_id`, `name`, `version`, `created_at`; `sources` (mỗi mục: `source_id`, giấy phép SPDX, `retrieved_at`, băm các tệp thô); `transform` (mỗi bước: công cụ, phiên bản, băm tham số, băm đầu vào); `files` (`path`, `size_bytes`, `sha256`, `rows`); `crs`, `units`; `pii_check` và `licence_gate` (kết quả, thời điểm). Trường đầy đủ theo DAT-DST-01 ở [08] |
| 5 | `vol_scn/<sha256>.json` | ảnh chụp kịch bản dạng chuẩn tắc (`schema_version`, nội dung kịch bản, danh sách can thiệp, phiên bản tham số tham chiếu); tên tệp **là** băm nội dung nên ghi lại cùng nội dung là idempotent |

`svc-ingest` (TypeScript) phải ghi Parquet nhưng chưa có thư viện Parquet cho Node được pin ở §1.3 (điểm mở của X12). Điều kiện chọn: ghi được các kiểu của §10.3.5, nén `zstd`, và vòng tròn ghi–đọc với `pyarrow` cho **cùng** lược đồ và giá trị (ca kiểm hợp đồng mới, §10.6 mục 9). Không có thư viện đạt ⇒ phương án dự phòng: `svc-ingest` ghi `interim/` dạng NDJSON `zstd` và công đoạn `processed` (tạo Parquet) chạy ở công cụ Python ngoài service; chốt ở pha P1 (§13.5).

#### 10.3.7 Phiên bản hóa và tương thích

| # | Quy tắc | Nội dung |
|---|---|---|
| 1 | Đổi phiên bản chính | đổi tên hoặc kiểu cột, đổi nghĩa trường, đổi cấu trúc thư mục ⇒ tăng `schema_version` chính của tệp bị ảnh hưởng và ghi ở [14] |
| 2 | Đọc ngược | bản mã mới đọc được `schema_version` chính liền trước (**U**; VERIFY-BEFORE-USE); cũ hơn ⇒ từ chối (E-SIM-006 với checkpoint, E-SIM-002 với dataset) |
| 3 | Không di trú tại chỗ | artifact bất biến: không viết lại tệp cũ sang lược đồ mới; cần lược đồ mới ⇒ sinh run hoặc dataset mới |
| 4 | Ghi nhớ nền tảng | `manifest.json` ghi `platform`; so bit-đúng chỉ cam kết trên cùng nền tảng (TST-DET-03) |

### 10.4 Checkpoint

#### 10.4.1 Nội dung checkpoint

| # | Thành phần | Nội dung | Ghi chú |
|---|---|---|---|
| 1 | Đồng hồ | `k`, `sim_time_s`, `t0`, `delta_tau_s`, bộ đếm chia đôi bước con hiện hành, chỉ số epoch của từng module đa tốc độ | [01 §3.2] |
| 2 | Trạng thái module | mảng trạng thái theo cạnh (12 biến `double` mỗi cạnh: mật độ, lưu lượng, tốc độ, hàng đợi, …), theo zone và cặp OD, pha tín hiệu, tác tử mức cohort, bể chứa và ắc quy của gói ngành | **chỉ** trường do module sở hữu ([01 §6.1]); số 12 là **U**, chốt ở P2-SIM-01 |
| 3 | RNG | mỗi luồng ngẫu nhiên có tên: `entropy`, `spawn_key`, trạng thái bộ sinh | [01 §11.7] |
| 4 | Hàng đợi sự kiện | các sự kiện chưa xử lý: `(sim_time, priority, seq, payload)` theo thứ tự tất định | [01 §3.2] |
| 5 | Chuỗi băm | `h_k`; `prev_ckpt_sha256` (băm `ckpt.json` của checkpoint liền trước) | INV-13 |
| 6 | Can thiệp | danh sách can thiệp đã áp dụng và đang chờ, kèm băm | |
| 7 | Cortex | chỉ số quyết định kế tiếp, id quyết định cuối, chế độ (`live`, `replay`, `fallback`) | [01 §10.1] |
| 8 | Đầu ra | `next_chunk_seq` của từng tập; số hàng đã ghi | §10.3.2 |
| 9 | Phiên bản | `code_sha`, `schema_version` của checkpoint, phiên bản từng module, `manifest_sha256` | |
| 10 | Không chứa | bí mật, dữ liệu người dùng, nội dung dataset (đã có ở manifest), kết quả Mongo | §8.11 |

#### 10.4.2 Định dạng và bố cục

| # | Đường dẫn trong `checkpoints/ckpt-<k 8 chữ số>/` | Nội dung |
|---|---|---|
| 1 | `meta.json` | đồng hồ, phiên bản, bộ đếm đầu ra (dạng chuẩn tắc) |
| 2 | `state/<module>.parquet` | một tệp mỗi module; một hàng mỗi đối tượng; cột `double` little-endian; sắp xếp tăng theo khóa đối tượng |
| 3 | `rng.json` | trạng thái các luồng RNG |
| 4 | `queue.ndjson.zst` | hàng đợi sự kiện, đã sắp xếp |
| 5 | `ckpt.json` | **ghi cuối**: `schema_version`, `run_id`, `k`, `sim_time_s`, `manifest_sha256`, `prev_ckpt_sha256`, `h_k`, `files` (mỗi mục `path`, `size_bytes`, `sha256`), `index_sha256` (băm dạng chuẩn tắc của chính đối tượng không có trường này) |

Định danh của checkpoint là `ckpt_sha256` = SHA-256 của `ckpt.json`. Checkpoint đầu tiên là `k` = 0, ghi trước vòng lặp ([01 §3.2]). Kích thước (**C**, công thức ở §10.5.4):

| # | E (cạnh) | một checkpoint (MB, thô) | 145 checkpoint của run 24 giờ mô phỏng (MB, thô) | sau `zstd` 4× (MB) |
|---|---|---|---|---|
| 1 | 5 000 | 0,528 | 76,6 | 19,1 |
| 2 | 20 000 | 2,112 | 306,2 | 76,6 |
| 3 | 50 000 | 5,280 | 765,6 | 191,4 |

#### 10.4.3 Quy trình ghi

```text
procedure CHECKPOINT(S, k)                           # gọi sau COMMIT của bước k ([01 §3.2])
  1. FLUSH_OUTPUTS(k)    : đóng mọi chunk đang mở thành tệp (chunk_seq tăng), ghi, fsync, ghi băm và số hàng
  2. d ← checkpoints/.tmp-<k>-<token>/
  3. ghi state/*.parquet, rng.json, queue.ndjson.zst, meta.json ; fsync từng tệp
  4. ghi ckpt.json (băm các tệp trên, prev_ckpt_sha256, h_k) ; fsync
  5. fsync(d) ; RENAME(d → checkpoints/ckpt-<k 8 chữ số>) ; fsync(checkpoints/)
  6. phát sự kiện checkpoint (họ EVT-RUN, [10]) mang (k, sim_time_s, ckpt_sha256) ;
     consumer api-run-state cập nhật runs.last_checkpoint_sim_time_s
  7. LOAD_CHUNK các chunk mới vào Mongo (§6.7) bất đồng bộ, không chặn vòng lặp
  lỗi ở 1–5 : xóa .tmp ; ENOSPC ⇒ dừng sạch với E-SIM-007 (§10.5.4) ; lỗi khác ⇒ run failed
```

#### 10.4.4 Quy tắc hợp lệ (vi phạm ⇒ E-SIM-006)

| # | Kiểm | Đạt khi |
|---|---|---|
| 1 | Cấu trúc | tên thư mục đúng dạng; có `ckpt.json`, `meta.json`, `rng.json`, `queue.ndjson.zst` và `state/<module>.parquet` cho mọi module liệt kê ở `ckpt.json`; không tệp lạ; không liên kết tượng trưng |
| 2 | Chỉ mục tự khớp | `index_sha256` của `ckpt.json` đúng |
| 3 | Băm tệp | mọi tệp ở `files` có kích thước và SHA-256 khớp |
| 4 | Gắn với run | `run_id` và `manifest_sha256` khớp `manifest.json` của thư mục và hàng `runs` |
| 5 | Lược đồ | phiên bản chính của `schema_version` nằm trong tập mã đang chạy đọc được (§10.3.7) |
| 6 | Phiên bản mã | `code_sha` của checkpoint bằng `HCOS_CODE_SHA` đang chạy (tiếp tục bit-đúng cần cùng bộ ba phiên bản); khác ⇒ không dùng được (điểm mở: tiếp tục khác phiên bản, §13.5) |
| 7 | Thứ tự thời gian | `sim_time_s` = `k` × `delta_tau_s`; `k` chia hết cho `HCOS_SIM_CHECKPOINT_INTERVAL_SIM_S` ÷ `delta_tau_s` (10); `sim_time_s` ≤ `t_end` |
| 8 | Chuỗi checkpoint | `prev_ckpt_sha256` khớp `ckpt_sha256` của checkpoint liền trước còn tồn tại; bỏ qua với `k` = 0 và với checkpoint gốc của run rẽ nhánh. Chuỗi `h_k` **tái lập** được kiểm ở phát lại (E-SIM-009), không kiểm lúc tiếp tục |
| 9 | Chunk đi kèm | với mọi tập, tệp chunk có `chunk_seq` < `next_chunk_seq` đều tồn tại và băm khớp chỉ mục chunk hiện hành |

Hai chế độ xử lý: **tiếp tục sau sự cố** thử checkpoint từ `k` lớn nhất xuống nhỏ nhất và dùng cái hợp lệ đầu tiên; **chỉ định tên checkpoint** (rẽ nhánh API-RUN-05, phát lại API-RUN-06) **không** lùi về checkpoint khác: hợp lệ sai ⇒ 422 với E-SIM-006.

#### 10.4.5 Tiếp tục, phát lại và rẽ nhánh

| # | Tình huống | Quy trình |
|---|---|---|
| 1 | Tiếp tục sau khi worker chết | controller đưa run lại hàng đợi theo [01 §8.1] (`requeue_count` tăng, ≤ `HCOS_SIM_REQUEUE_MAX_COUNT`, quá ⇒ E-SIM-013); chọn checkpoint hợp lệ lớn nhất (§10.4.4); xóa mọi `.tmp-*` và tệp chunk có `chunk_seq` ≥ `next_chunk_seq`; nạp trạng thái; tiếp tục từ bước `k`; không có checkpoint hợp lệ ⇒ run `failed` với E-SIM-006 |
| 2 | Rollback mức checkpoint (R2, [01 §3.2]) | khôi phục checkpoint gần nhất trong bộ nhớ hoặc từ tệp, chia đôi bước con, thử lại; **không** ghi đè tệp checkpoint |
| 3 | Phát lại (API-RUN-06) | run mới `replay`: cùng bộ ba phiên bản, hạt giống và **quyết định Cortex đã ghi** (không gọi Cortex); chuỗi `h_k` phải khớp bản ghi, lệch ⇒ E-SIM-009 |
| 4 | Rẽ nhánh (API-RUN-05) | run con mới: **sao** `ckpt-<k>` vào `checkpoints/` của con (`prev_ckpt_sha256` = `null`), ghi `parent` ở `manifest.json`, áp can thiệp mới, thêm hàng `run_branches`; chuỗi `h_k` của con tiếp nối `h_k` của checkpoint gốc |
| 5 | Dừng sạch do vượt ngân sách (E-SIM-007) | ghi checkpoint cuối **nếu** còn chỗ (phần dự trữ của §10.5.4); không còn chỗ thì dựa vào checkpoint trước đó (TST-PERF-03) |
| 6 | Run `failed` (E-SIM-003) | giữ checkpoint cuối và niêm phong (§10.3.4) |

#### 10.4.6 Chu kỳ và chi phí

| # | Hạng mục | Giá trị | Nhãn |
|---|---|---|---|
| 1 | Chu kỳ | `HCOS_SIM_CHECKPOINT_INTERVAL_SIM_S` = 600 giờ **mô phỏng**; `k` = 0 và mọi 10 bước (`delta_tau_s` = 60) | **T** ([01 §6.2]) |
| 2 | Thời gian ghi một checkpoint | ≤ 2 s ở p95 với E = 20 000 | **U**; VERIFY-BEFORE-USE (TST-PERF-07) |
| 3 | Thưa hóa | **không** ở MVP: giữ mọi checkpoint tới khi run bị xóa; xét lại sau khi đo kích thước thật | **U**; VERIFY-BEFORE-USE |
| 4 | Dự trữ cho checkpoint cuối | một checkpoint cỡ lớn nhất của run (§10.4.2) được **trừ sẵn** khi tính hạn mức đĩa | **T** |

### 10.5 Quét lưu giữ, đĩa và dọn dẹp

#### 10.5.1 Chủ sở hữu và khóa

| # | Hạng mục | Quy tắc |
|---|---|---|
| 1 | Bộ quét trung tâm | tiến trình nền trong `svc-api`; giữ khóa Redis `hcos:lock:sweeper` (TTL 120 s, gia hạn mỗi 40 s; chỉ tài khoản Redis `api`, §7.4); mỗi thời điểm chỉ một bản quét |
| 2 | Quét của `svc-ingest` | miền riêng: `vol_ds/raw`, `vol_ds/interim`, `obs_*`, `geo_features`, bảng `hcos_ingest`; không dùng khóa của `svc-api`; dùng khóa tư vấn MySQL `hcos_ingest_sweeper` (`GET_LOCK`, hạn chờ 0) trên **một kết nối riêng** giữ suốt lượt |
| 3 | `svc-sim` | **không** tự quyết xóa dữ liệu run: chỉ xóa theo lệnh `purge` (§10.5.3) và dọn tệp tạm của chính nó (`spool/`, `.tmp-*`) lúc khởi động và lúc niêm phong |
| 4 | MySQL | `event_scheduler` = OFF (§5.2); không có việc định kỳ ở CSDL |
| 5 | MongoDB và Redis | tự xóa bằng TTL hoặc `MAXLEN` (§10.1.2); không có bộ quét riêng cho phần đó |
| 6 | Nhịp | mỗi `HCOS_RETENTION_SWEEP_INTERVAL_S` = 21600 s (4 lượt mỗi ngày); lượt đầu sau khởi động trễ ngẫu nhiên 30–120 s; mỗi lượt tối đa `HCOS_RETENTION_PASS_MAX_S` = 1800 s; hết ngân sách ⇒ dừng sạch ở ranh giới lô, `outcome` = `partial` |
| 7 | Công tắc | `HCOS_RETENTION_SWEEP_ENABLED` (đặt lúc khởi động, áp cho cả hai bộ quét); cờ `retention.freeze` (đổi nóng, bộ đệm ≤ 30 s, [01 §11.5]) áp cho bộ quét và lệnh `purge` của `svc-api`; `svc-ingest` **không** đọc được cờ (không truy cập `hcos_core`, ADR-038) nên chỉ theo biến môi trường (hạn chế ghi ở §13.5) |
| 8 | Quyền | `core` (MySQL) có `DELETE` đủ cho mọi bảng liên quan (§5.3); vai Mongo `api` cần `remove` trên 7 tập của run, vai `ingest` cần `remove` trên `obs_*` (§6.3; bổ sung ở §13.4); không tài khoản nào có `drop` |

#### 10.5.2 Vòng quét và nhiệm vụ

```text
procedure SWEEP_PASS()                                  # svc-api; svc-ingest dùng cùng khung với khóa riêng
  nếu không HCOS_RETENTION_SWEEP_ENABLED hoặc cờ retention.freeze bật : return
  nếu không giành được khóa : return
  deadline ← now + HCOS_RETENTION_PASS_MAX_S ; gia hạn khóa mỗi 40 s ; mất khóa ⇒ dừng ngay
  for task in TASKS theo thứ tự bảng dưới :
     nếu now ≥ deadline : outcome ← partial ; break
     n ← 0
     repeat : x ← task.BATCH(HCOS_RETENTION_BATCH_COUNT) ; n ← n + x
     until x < HCOS_RETENTION_BATCH_COUNT hoặc now ≥ deadline
     INSERT audit_log(action = retention.sweep, resource_type = task.name, outcome, details = {deleted: n, ms})
  nhả khóa
```

**Nhiệm vụ của `svc-api`** (theo thứ tự):

| # | Nhiệm vụ | Chọn | Hành động | Điều kiện an toàn |
|---|---|---|---|---|
| 1 | `tokens` | `refresh_tokens` có `expires_at` hoặc thời điểm thu hồi của họ cũ hơn `now − HCOS_RETENTION_TOKEN_DAYS` | `DELETE … LIMIT` theo lô | không động tới token còn hạn |
| 2 | `families` | họ hết hạn hoặc thu hồi quá `HCOS_RETENTION_TOKEN_DAYS` **và** không còn token | `DELETE` theo lô | `NOT EXISTS` token (khóa ngoại RESTRICT) |
| 3 | `idempotency` | `expires_at < now` | `DELETE … LIMIT` | – |
| 4 | `consumed` | `consumed_at < now − HCOS_BUS_IDEM_TTL_S` | `DELETE … LIMIT` | – |
| 5 | `outbox` | `published_at` không rỗng và `< now − min(HCOS_RETENTION_RUN_DAYS, 7 ngày)` | `DELETE … LIMIT` | **không bao giờ** hàng chưa phát |
| 6 | `audit` | `occurred_at < now − HCOS_RETENTION_AUDIT_DAYS`, theo khóa ULID tăng | `DELETE … ORDER BY id LIMIT` | hàng `retention.sweep` của chính lượt này được chèn **sau** khi xóa |
| 7 | `scn_snapshots` | tệp `vol_scn/*.json` có băm không nằm trong `scenario_versions` và thời điểm sửa `< now − HCOS_RETENTION_ORPHAN_AGE_H` | xóa tệp | đối chiếu theo lô băm, không nạp cả bảng vào bộ nhớ |
| 8 | `runs` | ứng viên: `status` ∈ `completed`, `failed`, `cancelled`; `is_pinned` = 0; `finished_at < now − HCOS_RETENTION_RUN_DAYS` ngày; rồi tính `t_ref` (§10.1.4 mục 5) và kiểm `now − t_ref ≥` hạn; loại run còn con ở `run_branches`; tối đa `HCOS_RETENTION_PURGE_MAX_COUNT` run mỗi lượt | với mỗi run: (a) xóa dữ liệu Mongo theo `run_id` ở bảy tập (§10.1.2); (b) **một** giao dịch MySQL: xóa hàng `run_branches` có `child_run_id` = run, xóa `runs` (điều kiện `is_pinned` = 0 và `row_version` không đổi), chèn `audit_log` `retention.purge_run` | thứ tự Mongo trước, MySQL sau: dừng giữa chừng thì lượt sau làm lại (idempotent); hàng `runs` còn là dấu hiệu "chưa xong" |
| 9 | `artifacts` | liệt kê `vol_art/*` (gắn chỉ-đọc): có hàng `runs` ⇒ giữ; không có hàng: đọc `artifacts.json` ⇒ ứng viên khi `now − t_ref ≥ HCOS_RETENTION_RUN_DAYS + HCOS_RETENTION_ARTIFACT_GRACE_DAYS` ngày; không có `artifacts.json` ⇒ ứng viên (`orphan`) khi thời điểm sửa muộn nhất `< now − HCOS_RETENTION_ORPHAN_AGE_H`; tối đa `HCOS_RETENTION_PURGE_MAX_COUNT` mục mỗi lượt | gửi lệnh `purge` cho `svc-sim` (§10.5.3), mỗi run một lời gọi, tuần tự | `svc-api` chỉ **đề xuất**; `svc-sim` kiểm lại độc lập |
| 10 | `mongo_orphans` | `run_id` ở `load_ledger` (chỉ mục `{run_id: 1}`) không có hàng `runs` và `started_at` cũ hơn `HCOS_RETENTION_ORPHAN_AGE_H`; tối đa `HCOS_RETENTION_PURGE_MAX_COUNT` mỗi lượt | xóa Mongo như nhiệm vụ 8(a) | dọn dữ liệu sau khôi phục hoặc run tạo dở |

**Nhiệm vụ của `svc-ingest`** (khung giống trên; khóa tư vấn MySQL):

| # | Nhiệm vụ | Chọn | Hành động |
|---|---|---|---|
| 1 | `dedupe` | `dedupe_keys.first_seen_at < now − HCOS_RETENTION_DEDUPE_DAYS` | `DELETE … LIMIT` theo lô |
| 2 | `consumed`, `outbox` | như nhiệm vụ 4 và 5 của `svc-api`, cho `hcos_ingest` | như trên |
| 3 | `raw_files` | thư mục `vol_ds/raw/<source_id>/<job_id>` có `ingest_jobs.finished_at < now − HCOS_RETENTION_RAW_DAYS`; hoặc không có hàng job và thời điểm sửa `< now − HCOS_RETENTION_ORPHAN_AGE_H` | xóa thư mục |
| 4 | `interim_files` | `vol_ds/interim/<job_id>` quá `HCOS_RETENTION_INTERIM_DAYS` từ `finished_at` của job | xóa thư mục |
| 5 | `jobs` | `ingest_jobs` kết thúc quá `HCOS_RETENTION_RAW_DAYS` | xóa `ingest_batches` trước, `ingest_jobs` sau; **sau** nhiệm vụ 3 (cần hàng job để biết thời điểm) |
| 6 | `obs` | tài liệu `obs_*` cũ hơn `HCOS_RETENTION_OBS_DAYS` | xóa theo thời gian nếu MongoDB hỗ trợ (§6.8 mục 2); không thì bỏ qua và ghi `outcome` = `skipped` |
| 7 | `geo_features` | bản của tập đã gỡ (`datasets.is_active` = 0, quá hạn) | xóa theo phiên bản tập |

#### 10.5.3 Lệnh `purge` của `svc-sim`

`purge` là hành động **mới** của API-SIM-02 (`POST /internal/sim/v1/runs/{runId}/control`, §13.4): mỗi lời gọi một `run_id`, thân `{action: purge, reason}` với `reason` ∈ `expired`, `orphan`; xác thực bằng JWT dịch vụ của `svc-api` (§8.6).

| # | Hạng mục | Quy tắc |
|---|---|---|
| 1 | Kiểm độc lập trước khi xóa | (a) `run_id` đúng 26 ký tự ULID; (b) đường dẫn đã chuẩn hóa nằm dưới `HCOS_SIM_ARTIFACT_ROOT`, là thư mục thật, không đi qua liên kết tượng trưng; (c) run **không** có trong sổ run đang hoạt động của controller; (d) với `expired`: `artifacts.json` hợp lệ và `now − finished_at ≥ HCOS_RETENTION_RUN_DAYS + HCOS_RETENTION_ARTIFACT_GRACE_DAYS` ngày (điều kiện **cần**; điều kiện đủ về `t_ref` do `svc-api` bảo đảm); với `orphan`: không có `artifacts.json` và thời điểm sửa muộn nhất `< now − HCOS_RETENTION_ORPHAN_AGE_H` |
| 2 | Cách xóa | đổi tên nguyên tử thành `vol_art/_purge/<run_id>`, rồi xóa từng tệp theo lô ở nền; khi khởi động, `svc-sim` tiếp tục xóa `_purge/` còn dở |
| 3 | Phản hồi | 200 với `{status: purged}` hoặc `{status: refused, why}` ; `run_id` không còn thì coi như đã `purged` (idempotent) |
| 4 | Từ chối | giữ nguyên thư mục; `svc-api` đếm; từ chối liên tiếp 3 lượt ⇒ cảnh báo ([13]) |
| 5 | Phạm vi | chỉ xóa `vol_art/<ULID>/` và `vol_art/_purge/`; **không bao giờ** xóa đường dẫn khác; không có hành động xóa theo mẫu hay theo thư mục cha |

#### 10.5.4 Đĩa: ngưỡng, hạn mức và nhận vào

Tỉ lệ dùng $u$ là phần dung lượng đã dùng của hệ thống tệp chứa `HCOS_SIM_ARTIFACT_ROOT`, do `svc-sim` đo bằng lời gọi thống kê hệ thống tệp mỗi 60 s và trước mỗi lần ghi checkpoint (**T**). Volume của CSDL (`mysql_data`, `mongo_data`, `redis_data`) do cảnh báo đĩa ở §11 theo dõi.

| # | Mức | Điều kiện | Hành vi |
|---|---|---|---|
| 1 | WARN | $u \ge$ `HCOS_RETENTION_DISK_WARN_RATIO` (0,80) | cảnh báo; bộ quét chạy lượt kế **ngay** (không đợi chu kỳ); **không** rút ngắn thời hạn lưu giữ |
| 2 | STOP | $u \ge$ `HCOS_RETENTION_DISK_STOP_RATIO` (0,90) | **từ chối run mới** ở preflight (API-SIM-01) với E-SIM-007; run đang chạy tiếp tục |
| 3 | HARD | $u \ge$ `HCOS_RETENTION_DISK_HARD_RATIO` (0,97) | run đang chạy **dừng sạch** (ghi checkpoint cuối nếu còn phần dự trữ, §10.4.6 mục 4) với E-SIM-007; cảnh báo mức cao; **không** tự xóa dữ liệu chưa hết hạn |
| 4 | Hạn mức mỗi run | tổng byte thư mục của run ≥ `HCOS_SIM_RUN_DISK_QUOTA_MIB` (4096 MiB ≈ 4295 MB) | dừng sạch như mức HARD; kiểm sau mỗi lần ghi chunk và checkpoint |

**Ước lượng dung lượng một run** (nhận vào ở preflight): với $E$ cạnh, thời gian mô phỏng $T$, cadence trường $c$, chu kỳ checkpoint $K = 600$ s,

$$\hat S \;=\; 1.5\left[\frac{E\,n_f\,s\,\dfrac{T}{c}\;+\;E\,n_s\,s\,(1+\varphi)\Big(\dfrac{T}{K}+1\Big)}{\rho}\;+\;R\right]$$

với $n_f = 3$ trường theo cạnh, $s = 8$ byte, $n_s = 12$ biến trạng thái mỗi cạnh, $\varphi = 0.10$ (phần phụ ngoài trạng thái cạnh), $\rho = 4$ (tỉ lệ nén `zstd`, **U**, [01 §12.3]), $R = 10$ MB (báo cáo, **U**), hệ số an toàn 1,5 (**U**). Nhận run mới khi **cả hai** điều kiện sau đúng: $\hat S \le$ `HCOS_SIM_RUN_DISK_QUOTA_MIB` và $\big(\text{đã dùng} + \sum_{i\ \text{đang chạy}}(\hat S_i - \text{đã ghi}_i) + \hat S\big)/\text{tổng} \le$ `HCOS_RETENTION_DISK_STOP_RATIO`. Công thức và hằng số là **U**; VERIFY-BEFORE-USE, hiệu chỉnh bằng số đo thật ở P2-SIM-01.

| # | E | trường 300 s (MB, thô) | trường 60 s (MB, thô) | một checkpoint (MB) | tổng nén, 300 s (MB) | tổng nén, 60 s (MB) | $\hat S$ ở 60 s (MB) |
|---|---|---|---|---|---|---|---|
| 1 | 5 000 | 34,6 | 172,8 | 0,528 | 37,8 | 72,3 | 108,5 |
| 2 | 20 000 | 138,2 | 691,2 | 2,112 | 121,1 | 259,4 | 389,0 |
| 3 | 50 000 | 345,6 | 1 728,0 | 5,280 | 287,8 | 633,4 | 950,1 |

Bảng là **C** (MB = 10⁶ byte, khớp [01 §12.3]; run 24 giờ mô phỏng, 145 checkpoint). Dung lượng `vol_art` ở trạng thái ổn định với E = 20 000, cadence 300 s, mỗi run 121,1 MB, giữ 37 ngày: 5 / 20 / 50 run mỗi ngày ⇒ khoảng 22,4 / 89,6 / 224,1 GB (**C**). `vol_bak` cần ≥ 1,3 × (`vol_ds` + `vol_scn` + `vol_art`) cộng 14 lần kích thước dump hằng ngày (**U**; VERIFY-BEFORE-USE).

#### 10.5.5 Mồ côi, tệp tạm và thư mục cách ly

| # | Loại | Nhận biết | Xử lý |
|---|---|---|---|
| 1 | Thư mục run chưa niêm phong, run không hoạt động | không có `artifacts.json`; không có hàng `runs` ở trạng thái hoạt động; thời điểm sửa muộn nhất `< now − HCOS_RETENTION_ORPHAN_AGE_H` | `purge` với `reason` = `orphan` (nhiệm vụ 9) |
| 2 | `.tmp-*` và `.tmp-<k>-<token>/` | thời điểm sửa quá 1 giờ | `svc-sim` xóa lúc khởi động và lúc niêm phong |
| 3 | `spool/` của run không hoạt động | còn sau niêm phong hoặc sau khởi động | `svc-sim` xóa |
| 4 | `_purge/` | thư mục đang xóa dở | `svc-sim` tiếp tục xóa lúc khởi động |
| 5 | `_quarantine/` (gốc mỗi volume dữ liệu) | tệp hỏng phát hiện lúc khôi phục (§10.2.5 bước 6) hoặc lúc kiểm băm thất bại | **không** tự xóa, **không** sao lưu; cảnh báo nếu còn quá 7 ngày; người vận hành xử lý |
| 6 | Dữ liệu Mongo mồ côi | `load_ledger` có `run_id` không còn hàng `runs` | nhiệm vụ 10 |

#### 10.5.6 Đóng băng, dừng khẩn và xóa nhầm

| # | Tình huống | Hành động |
|---|---|---|
| 1 | Nghi ngờ quét sai | bật cờ `retention.freeze` (ROLE-ADMIN, ghi `audit_log`); đặt `HCOS_RETENTION_SWEEP_ENABLED` = false rồi khởi động lại `svc-ingest` |
| 2 | Xóa nhầm dữ liệu Mongo của run còn trong ân hạn | chạy job `reindex` từ artifact (§6.7 mục 4) |
| 3 | Xóa nhầm thư mục artifact | khôi phục từ bản sao lưu gần nhất (§10.2.5 bước 6 cho riêng thư mục đó) |
| 4 | Giảm thời hạn trong cấu hình | có hiệu lực ở lượt kế và xóa dữ liệu đã quá hạn mới; thay đổi thời hạn qua PR kèm EV, không đổi nóng |

#### 10.5.7 Quan sát

Đầu vào cho [13] (tên cuối cùng do [13] chốt): mỗi nhiệm vụ: số hàng đã xóa, thời gian, `outcome`; số lượt `partial` liên tiếp; số mục `purge` bị từ chối; tỉ lệ dùng đĩa `vol_art` và `vol_bak`; tuổi thư mục artifact cũ nhất không có hàng run; số mục ở `_quarantine/`; tuổi của lượt quét thành công gần nhất. Cảnh báo tối thiểu (**U**; VERIFY-BEFORE-USE): lượt quét thành công cuối quá 12 giờ; `partial` ba lượt liên tiếp; `purge` bị từ chối ba lượt liên tiếp; đĩa đạt WARN, STOP, HARD; `_quarantine/` còn mục quá 7 ngày.

### 10.6 Kiểm chứng

Ca kiểm **chưa có ID ở [09]** được ghi ở §13.5 để [09] cấp ID; cột "Kiểm" gọi chúng bằng mô tả.

| # | Kiểm | Mục tiêu | Đạt khi | Chạy ở | Nhãn |
|---|---|---|---|---|---|
| 1 | `infra-lint` và kiểm lúc khởi động | 13 quan hệ §10.1.3 và các biến `HCOS_RETENTION_*` | cấu hình khởi điểm qua; mỗi quan hệ bị phá riêng lẻ ⇒ đỏ hoặc từ chối khởi động | integration / G0 | **C** (phép tính), **T** (quy tắc) |
| 2 | TST-SEC-01 | quyền tối thiểu | ma trận quyền đúng §5.3, §6.3 (gồm `remove` bổ sung của `api` và `ingest`, `REPLICATION SLAVE` của `backup`); không tài khoản nào có `drop` | integration / G1 | **T** |
| 3 | TST-DET-03 | tiếp tục từ checkpoint tương đương chạy liên tục | chuỗi băm cuối bằng nhau trên cùng nền tảng | integration / G1 | **T** |
| 4 | TST-E2E-04 | checkpoint, phát lại, rẽ nhánh, dòng dõi | băm khớp; run cha còn khi còn con; run con tự đủ | e2e / G1 | **T** |
| 5 | ca kiểm mới: bộ quét từng nhiệm vụ | dữ liệu mẫu với đồng hồ tiêm được: mỗi nhiệm vụ xóa đúng phần hết hạn; run ghim, run có con, run hoạt động, hàng outbox chưa phát **không** bị xóa; bỏ ghim khởi động lại đồng hồ; lượt `partial` được lượt sau làm tiếp; dừng giữa bước 8(a) và 8(b) vẫn lặp lại được | đúng mọi ca | integration / G1 | **T** |
| 6 | ca kiểm mới: an toàn của `purge` | tên không phải ULID, `..`, liên kết tượng trưng, run hoạt động, chưa đủ hạn ⇒ `refused`; xóa qua `_purge/` đổi tên nguyên tử; khởi động lại giữa chừng thì tiếp tục xóa | đúng mọi ca | integration / G1 | **T** |
| 7 | ca kiểm mới: nhận vào theo đĩa | hệ thống tệp giả: $u$ = 0,90 ⇒ run mới E-SIM-007; $u$ = 0,97 ⇒ run đang chạy dừng sạch có checkpoint cuối; vượt trần dung lượng run ⇒ dừng sạch; công thức $\hat S$ đúng bảng §10.5.4 | đúng mọi ca | integration / G1 | **T** |
| 8 | ca kiểm mới: checkpoint hợp lệ | mỗi quy tắc §10.4.4 một bản hỏng (sai băm, thiếu tệp, sai `manifest_sha256`, sai phiên bản lược đồ, sai `code_sha`, `sim_time_s` lệch, thiếu chunk) ⇒ E-SIM-006; tiếp tục sau sự cố chọn đúng checkpoint hợp lệ lớn nhất; chỉ định tên thì không lùi | đúng mọi ca | unit và integration / G1 | **T** |
| 9 | ca kiểm mới: định dạng artifact | vòng tròn ghi–đọc giữa trình ghi Node của `svc-ingest` và `pyarrow` (cùng lược đồ, cùng giá trị); `artifacts.json` tự khớp `index_sha256`; mọi chunk nạp Mongo đủ `count` và băm | đúng mọi ca | contract / G0 | **T** |
| 10 | ca kiểm mới: sao lưu và khôi phục | khôi phục bộ `latest` vào hệ trống: năm kiểm ở bước 10 của §10.2.5; khôi phục theo `--until`; thiếu một đoạn binlog ⇒ từ chối rõ ràng, không khôi phục dở; `restore` từ chối khi service ứng dụng còn chạy | đúng mọi ca; thời gian ≤ `rto.target_min` | integration / G1; diễn tập ở G4 | **T** |
| 11 | TST-INT-11 (mở rộng) | AOF Redis hỏng: Redis khởi động rỗng, phát lại outbox | không mất, không áp dụng hai lần | integration / G0–G1 | **T** |
| 12 | TST-PERF-07 (đã có) cộng số đo mới | thời gian ghi checkpoint ở E = 20 000; thông lượng khôi phục; thời gian một lượt quét ở 1 triệu hàng `audit_log` | checkpoint ≤ 2 s p95; ≥ 14 MB/s; lượt quét `<` `HCOS_RETENTION_PASS_MAX_S` | benchmark / G1 | **U**; VERIFY-BEFORE-USE |

## 11. Quan sát: log, vết, metric và cảnh báo

Mục này chốt **cách mỗi service phát tín hiệu quan sát, cách tín hiệu đến nơi lưu, những gì bắt buộc phải đo và khi nào phải báo**, đủ để một tác tử lập trình dựng mô-đun `observability/` của từng service và cấu hình `infra/observability/` mà không phải đoán. Nguồn: [01 §11.4] và X18; CODING_STANDARDS STD-73 đến STD-77; [PLAN] P1-OBS-01, P4-OBS-01, P13-OBS-01; REQ-N-09. Các đầu vào mà §4 đến §10 đã đòi (chỉ báo cần đo, cảnh báo tối thiểu) được gom về §11.5.2 và §11.6.2. **Tên metric và ngưỡng ở đây là giá trị khởi điểm (U); danh mục có thẩm quyền (MET, ALR) và ngân sách do [13] giữ**; mục này không cấp ID mới. Nhãn: **T** chuẩn hoặc hành vi công cụ đã nêu nguồn, **W** đã đối chiếu tài liệu công khai ngày 2026-11-22 (bảng nguồn ở §11.1.4), **U** giá trị khởi điểm chưa đo (kèm `VERIFY-BEFORE-USE`), **C** đã chạy phép tính.

### 11.1 Nguyên tắc và đường đi của tín hiệu

#### 11.1.1 Nguyên tắc

| # | Nguyên tắc | Nội dung | Nguồn |
|---|---|---|---|
| 1 | Ba tín hiệu, ba đường | metric **kéo** (Prometheus gọi cổng quản trị của từng service); vết và log **đẩy** qua OTLP tới `otel-collector`; log còn ra `stdout` (JSON một dòng); log cảnh báo và lỗi còn vào Mongo `app_logs` | [01 X18] (đổi lời ở §13.4); STD-73 |
| 2 | Quan sát không làm hỏng nghiệp vụ | mọi bộ xuất chạy nền với hàng đợi có trần; đầy thì bỏ và đếm; lỗi của collector, Prometheus, Grafana hay đường ghi `app_logs` chỉ sinh cảnh báo, **không** sinh lỗi cho người dùng và **không** làm `readyz` đỏ | [01 §11.3] |
| 3 | Tắt được | `HCOS_OTEL_ENABLED` = `false` ⇒ nhà cung cấp vết và log là **no-op**, không mở kết nối nào; `/metrics` vẫn phục vụ vì không phụ thuộc hồ sơ `observability` | §3.3 |
| 4 | Không dữ liệu nhạy cảm | **một** danh sách khóa (bảng che ở §8.11) áp ở ba nơi: bộ ghi log, bộ gắn thuộc tính span, bộ xử lý của collector; gặp trường hợp lạ thì **đóng** (xóa giá trị, không để lọt) | STD-74; TST-SEC-06 |
| 5 | Một thư viện mỗi ngôn ngữ | Node: `pino` (cùng `nestjs-pino` cho NestJS); Python: `structlog` (§1.3, §1.4); cấm `console.*` và `print` (`style-gate`, `banned-apis`) | STD-73 |
| 6 | Danh sách đóng | trường log, thuộc tính span, nhãn metric và tên sự kiện log chỉ lấy từ các bảng của mục này; thêm một giá trị là sửa bảng trước, sau đó mới sửa mã | STD-76; RUL-12 |
| 7 | Một dòng log mỗi lần | mỗi lỗi ghi log **một** lần ở biên sinh phản hồi (§9.1.1 hàng 11); tầng trong ném lỗi có mã, không ghi lại | STD-40; STD-70 |
| 8 | Thời gian | `ts` luôn UTC; thời gian mô phỏng là trường riêng `sim_time_s` | STD-17 |
| 9 | Phía trình duyệt | không gửi log hay vết từ trình duyệt về máy chủ ở MVP (không có đường nhận, tránh dữ liệu cá nhân); lỗi giao diện hiển thị cùng `trace_id` của phản hồi (§9.1.1 hàng 7) | STD-48; STD-74 |

#### 11.1.2 Đường đi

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

#### 11.1.3 Vai của từng tín hiệu

| # | Tín hiệu | Phát bởi | Đường | Nơi lưu | Lưu giữ khởi điểm | Dùng để |
|---|---|---|---|---|---|---|
| 1 | Log đầy đủ | sáu service ứng dụng; `backup` (chỉ `stdout`) | `stdout`; OTLP | `json-file` của Docker; `otel_data` (tệp log) | 10 MiB × 5 mỗi container (§4.9); `otel_data` 7 ngày hoặc 11 tệp 50 MiB (§11.4.4) | điều tra theo `trace_id` và `run_id` |
| 2 | Log cảnh báo và lỗi | `svc-api`, `svc-ingest`, `svc-sim` | ghi trực tiếp | Mongo `app_logs` | `HCOS_RETENTION_APPLOG_DAYS` = 14 ngày | xem nhanh sự cố gần đây (điểm đọc: §13.4) |
| 3 | Vết | sáu service ứng dụng | OTLP | `otel_data` (tệp vết), sau lấy mẫu | như dòng 1 | theo dõi một yêu cầu hoặc một run qua các service |
| 4 | Metric | sáu service ứng dụng, collector, Prometheus; `svc-api` thay mặt Redis và `backup` | Prometheus kéo | `prometheus_data` | 15 ngày (§4.6) | bảng điều khiển và cảnh báo |
| 5 | Kiểm toán | `svc-api` | giao dịch MySQL | `audit_log` | `HCOS_RETENTION_AUDIT_DAYS` = 365 ngày | trả lời "ai làm gì"; **không** thay log |
| 6 | Sự kiện miền (EVT-*) | các service | bus Redis | stream `hcos:bus:*` | `MAXLEN` (§7.5) | nghiệp vụ; **không** phải quan sát |

#### 11.1.4 Nguồn đã đối chiếu (W)

| # | Chủ đề | Nguồn (đọc 2026-11-22) | Điều đã đối chiếu |
|---|---|---|---|
| 1 | Biến môi trường của SDK | `https://opentelemetry.io/docs/languages/sdk-configuration/general/` và `https://opentelemetry.io/docs/specs/otel/configuration/sdk-environment-variables/` | `OTEL_SERVICE_NAME` (mặc định `unknown_service`); `OTEL_PROPAGATORS` (mặc định `tracecontext,baggage`); `OTEL_TRACES_SAMPLER` (mặc định `parentbased_always_on`; có `parentbased_traceidratio`); `OTEL_TRACES_SAMPLER_ARG` (0 đến 1, mặc định 1.0); `OTEL_TRACES_EXPORTER`, `OTEL_METRICS_EXPORTER` (có `none`), `OTEL_LOGS_EXPORTER`; bộ xử lý lô vết 5000 ms, 30000 ms, 2048, 512; bộ xử lý lô log 1000 ms, 30000 ms, 2048, 512 (độ trễ lịch, thời hạn xuất, cỡ hàng đợi, cỡ lô) |
| 2 | Lấy mẫu đuôi | `https://pkg.go.dev/github.com/open-telemetry/opentelemetry-collector-contrib/processor/tailsamplingprocessor` | 17 loại chính sách (`always_sample`, `latency`, `numeric_attribute`, `probabilistic`, `status_code`, `string_attribute`, `trace_state`, `trace_flags`, `rate_limiting`, `bytes_limiting`, `span_count`, `boolean_attribute`, `ottl_condition`, `and`, `not`, `drop`, `composite`); mặc định `decision_wait` 30 s, `num_traces` 50000, `expected_new_traces_per_sec` 0, `decision_cache` (hai cỡ) 0 là không dùng; khóa `status_code.status_codes`, `latency.threshold_ms`, `probabilistic.sampling_percentage`, `string_attribute` (`key`, `values`); "mọi span của một vết phải đến **cùng một** bản collector" |
| 3 | Bộ xuất tệp | `https://pkg.go.dev/github.com/open-telemetry/opentelemetry-collector-contrib/exporter/fileexporter` | thuộc bản phân phối **contrib**; `path` bắt buộc; `rotation` (`max_megabytes` mặc định 100, `max_days` không đặt, `max_backups` mặc định 100, `localtime` false); `format` là `json` (mặc định) hoặc `proto`; `compression` chỉ `zstd`; `append` mặc định false và **không** đi cùng `rotation`; `create_directory` mặc định false; hỗ trợ vết, metric, log (mức alpha) |
| 4 | Prometheus | `https://prometheus.io/docs/prometheus/latest/command-line/prometheus/` | `--storage.tsdb.path` mặc định `data/`; không đặt cờ lưu giữ thì lưu giữ 15 ngày; hai cờ `--storage.tsdb.retention.time` và `--storage.tsdb.retention.size` được đánh dấu **deprecated** và trỏ sang trường cùng tên trong tệp cấu hình (đọc lại 2026-11-23); `--web.listen-address` mặc định `0.0.0.0:9090`; `--web.enable-lifecycle` mặc định false; `--config.file` mặc định `prometheus.yml` |
| 5 | Prometheus (bổ sung) | `https://prometheus.io/docs/prometheus/latest/storage/`, `https://prometheus.io/docs/concepts/jobs_instances/`, `https://prometheus.io/docs/prometheus/latest/configuration/configuration/`, `https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/` và `https://prometheus.io/docs/prometheus/latest/command-line/promtool/` (đọc 2026-11-23) | trung bình 1 đến 2 byte mỗi mẫu và công thức `needed_disk_space = retention_time_seconds * ingested_samples_per_second * bytes_per_sample`; khối hai giờ; WAL chia đoạn 128 MB, giữ ít nhất ba tệp, và WAL cùng chunk ánh xạ bộ nhớ tính vào trần dung lượng; trường tệp cấu hình `storage.tsdb.retention.time` (mặc định 15d khi không đặt gì), `storage.tsdb.retention.size` (0 là tắt; đơn vị lũy thừa của 2) ưu tiên hơn hai cờ deprecated; `sample_limit` (mặc định 0 là không giới hạn; vượt sau khi gắn lại nhãn metric thì **cả** lần cào bị coi là hỏng); mặc định toàn cục `scrape_interval` 1m, `scrape_timeout` 10s (không lớn hơn chu kỳ cào), `evaluation_interval` 1m; chuỗi sinh tự động `up` (0 khi lần cào hỏng), `scrape_duration_seconds`, `scrape_samples_scraped`, `scrape_samples_post_metric_relabeling`, `scrape_series_added`; `promtool check config`, `promtool check rules`, `promtool check metrics` (đọc từ stdin) và `promtool test rules`, với khóa tệp thử `rule_files`, `evaluation_interval`, `tests`, `input_series`, `alert_rule_test`, `promql_expr_test` |

### 11.2 Log

#### 11.2.1 Dòng log và trường tối thiểu

Một dòng log là **một** đối tượng JSON, UTF-8, kết thúc bằng `\n`, dài tối đa 8192 byte (**U**); dài hơn thì `msg` bị cắt và thêm trường `truncated` = `true`. Khóa viết `snake_case`, không lồng đối tượng (trường bổ sung ở §11.2.2 đều là giá trị đơn).

| # | Trường | Kiểu và định dạng | Có khi | Nguồn giá trị | Ghi chú |
|---|---|---|---|---|---|
| 1 | `ts` | chuỗi ISO 8601 UTC, mili-giây, hậu tố `Z` | luôn | đồng hồ của tiến trình | cùng quy ước §10.3.1 hàng 4 |
| 2 | `level` | `error`, `warn`, `info`, `debug` | luôn | lời gọi log | chữ thường; không thấp hơn `HCOS_LOG_LEVEL` |
| 3 | `service` | `web`, `ops-console`, `svc-api`, `svc-ingest`, `svc-sim`, `svc-cortex`, `backup` | luôn | `OTEL_SERVICE_NAME` (§3.10) | `backup` dùng cùng tên service Compose |
| 4 | `event` | chuỗi `<miền>.<tên>` | luôn | bảng §11.2.4 | chữ thường, số và `_`; đúng một dấu chấm; **không** trùng `action` của `audit_log` về nghĩa (hai không gian tên khác nhau) |
| 5 | `msg` | chuỗi ≤ 1000 ký tự | luôn | người viết mã | câu cho người đọc, đã che (§11.2.5); không nhúng giá trị nhạy cảm |
| 6 | `trace_id` | 32 ký tự thập lục phân thường | luôn (trừ `backup`) | vết hiện hành | tác vụ nền mở vết gốc riêng (§11.3 hàng 10) nên luôn có |
| 7 | `span_id` | 16 ký tự thập lục phân thường | luôn (trừ `backup`) | span hiện hành | |
| 8 | `run_id` | ULID 26 ký tự | khi dòng thuộc một run | ngữ cảnh run | |
| 9 | `sim_time_s` | số thực ≥ 0 | khi có `run_id` và đang trong một bước | đồng hồ mô phỏng | giây kể từ `t0` |
| 10 | `err_code` | `E-<MIỀN>-<nnn>` hoặc `INTERNAL` | khi `level` là `error`, và khi `warn` do một mã lỗi | danh mục §9.1.3; mã lõi, không phải mã ngành (§9.1.1 hàng 14) | khớp nhãn `error_code` của bộ đếm ở §11.5.2 |

#### 11.2.2 Trường bổ sung (danh sách đóng)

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
| 10 | `stream`, `group` | chuỗi | `bus`, `outbox` | tên stream và nhóm consumer (§7) |
| 11 | `event_id` | ULID | `bus`, `outbox` | |
| 12 | `attempt` | int | `bus`, `outbox`, `sim` | |
| 13 | `layer` | `L1` đến `L7` | `rl` | §9.2.1 |
| 14 | `target` | `svc-sim`, `svc-ingest`, `svc-cortex` | `brk` | §9.5.1 |
| 15 | `from_state`, `to_state` | chuỗi trạng thái | `brk`, `sim` | trạng thái ngắt mạch hoặc trạng thái run |
| 16 | `task` | tên nhiệm vụ quét | `ret` | §10.5.2 |
| 17 | `volume` | `vol_ds`, `vol_scn`, `vol_art`, `vol_bak` | `disk` | |
| 18 | `ratio` | số trong [0, 1] | `disk`, `ing` | |
| 19 | `skew_s` | số ≥ 0 | `clock` | |
| 20 | `count`, `bytes` | int | mọi miền | số đối tượng; số byte |
| 21 | `reason` | chuỗi mã ngắn | mọi miền | giá trị cho phép ghi ở dòng sự kiện tương ứng (§11.2.4) |
| 22 | `email_hash` | 12 ký tự thập lục phân | `auth` | §8.11 bảng che, hàng 3 |
| 23 | `ip` | địa chỉ đã cắt | `auth`, `rl`, `ws` | IPv4 giữ 3 byte đầu, IPv6 giữ 48 bit đầu (§8.11, **U**) |
| 24 | `fam` | định danh họ phiên | `auth` | không phải bí mật (§8.2) |
| 25 | `truncated` | bool | mọi miền | chỉ khi dòng bị cắt |

#### 11.2.3 Mức log

| # | Mức | Nghĩa | Ví dụ | Vào `app_logs` | Bật ở `prod-like` |
|---|---|---|---|---|---|
| 1 | `error` | sự cố hệ thống cần **người** xem; luôn kèm `err_code` | khuyết tật không lường trước (500); vi phạm bất biến; mục vào DLQ; `readyz` đỏ kéo dài | có | có |
| 2 | `warn` | suy giảm có kiểm soát hoặc việc liên quan bảo mật cần theo dõi | ngắt mạch chuyển trạng thái; fallback của Cortex; bỏ kiểm tra thu hồi; tái sử dụng refresh token; vượt hạn mức; từ chối nghiệp vụ cần theo dõi | có | có |
| 3 | `info` | vòng đời và nghiệp vụ bình thường, kể cả lỗi do yêu cầu (4xx thông thường) | khởi động, sẵn sàng, dừng; đổi trạng thái run; xong job; một dòng mỗi yêu cầu HTTP | không | có |
| 4 | `debug` | chi tiết điều tra; **không** ghi tải trọng, thân yêu cầu hay thân phản hồi | thời gian từng pha của một lượt quét | không | **tắt** (`HCOS_LOG_LEVEL` mặc định `info`, §3.3) |

Việc xếp một lỗi HTTP vào mức nào theo cột "Log" của §9.1.3. Không ghi `/healthz`, `/readyz`, `/metrics`, `/version` ở mức `info` (một lần thăm dò mỗi 10 s sẽ lấn át log); chỉ ghi khi chúng lỗi.

#### 11.2.4 Danh mục sự kiện log bắt buộc

Mọi hàng là **tối thiểu**; một service có thể thêm sự kiện của mình **sau khi** thêm hàng vào bảng này. Cột "Trường" chỉ liệt kê trường bổ sung (ngoài mười trường tối thiểu).

| # | `event` | Mức | Service | Khi nào | Trường (và giá trị `reason`) | Đầu vào từ |
|---|---|---|---|---|---|---|
| 1 | `app.start` | info | mọi service | cấu hình đã nạp, trước khi nhận kết nối | `code_sha`, `duration_ms` | §3.3 |
| 2 | `app.ready` | info | mọi service | `readyz` chuyển xanh lần đầu | `duration_ms` | §4.8 |
| 3 | `app.not_ready` | warn | mọi service | `readyz` chuyển từ xanh sang đỏ | `reason` ∈ `mysql`, `mongo`, `redis`, `volume`, `key` | §4.8 |
| 4 | `app.stopping`, `app.stopped` | info | mọi service | nhận tín hiệu dừng; đóng xong | `duration_ms` (ở `stopped`) | STD-45 |
| 5 | `cfg.invalid` | error | mọi service | cấu hình sai ⇒ không khởi động | `config_key` | STD-84 |
| 6 | `http.request` | info | `svc-api`, `svc-ingest`, `svc-sim`, `svc-cortex`, `web`, `ops-console` | mỗi yêu cầu có trạng thái dưới 400 | `http_method`, `http_route`, `http_status`, `duration_ms` | §11.2.3 |
| 7 | `http.error` | theo §9.1.3 | như hàng 6 | mỗi yêu cầu có trạng thái từ 400; thay cho hàng 6 (một dòng mỗi yêu cầu) | như hàng 6, `err_code` | §9.1.1 hàng 11 |
| 8 | `auth.login_failed` | warn | `svc-api` | đăng nhập sai (E-AUTH-001) | `email_hash`, `ip`, `count` | §8.5 |
| 9 | `auth.locked` | warn | `svc-api` | khóa mềm bắt đầu (E-AUTH-006) | `email_hash`, `count` | §8.5 |
| 10 | `auth.refresh_reuse` | warn | `svc-api` | refresh token đã dùng bị trình lại (E-AUTH-004); họ bị thu hồi | `fam`, `ip` | §8.2 |
| 11 | `auth.revocation_check_skipped` | warn | `svc-api` | không đọc được danh sách thu hồi ở Redis nên bỏ qua kiểm tra | `reason` ∈ `redis_down`, `timeout` | §8.2 |
| 12 | `rl.rejected` | warn | `svc-api` | từ chối do hạn mức (E-API-006) | `layer`, `ip` | §9.2.1 |
| 13 | `ws.rejected` | info | `svc-api` | từ chối bắt tay WebSocket | `reason` ∈ `origin`, `auth`, `connect_rate`, `capacity`, `redis_down`; `ip` | §7.10 |
| 14 | `ws.limit_close` | warn | `svc-api` | đóng kết nối do vượt hạn mức thông điệp (mã đóng 4429) | `reason` = `message_rate` | §9.2.1 hàng 5 |
| 15 | `brk.transition` | warn | `svc-api`, `svc-sim` | ngắt mạch chuyển trạng thái (một dòng mỗi lần chuyển) | `target`, `from_state`, `to_state` | §9.5.1 hàng 5 |
| 16 | `bus.redelivered` | info | consumer | nhận lại sự kiện đã giao | `stream`, `group`, `event_id`, `attempt` | [01 §11.3] |
| 17 | `bus.dead_lettered` | error | consumer | quá 5 lần giao thất bại ⇒ DLQ | `stream`, `group`, `event_id`, `attempt`, `err_code` | [01 §11.3] |
| 18 | `outbox.publish_failed` | warn | `svc-api`, `svc-ingest` | phát một lô outbox thất bại | `stream`, `attempt` | §7.8 |
| 19 | `outbox.stuck` | error | `svc-api`, `svc-ingest` | `attempts` của một hàng vượt 20 | `event_id`, `attempt` | §7.8 hàng 6 |
| 20 | `clock.skew` | warn | consumer | giờ trong phong bì đi trước giờ nhận quá 5 s | `stream`, `skew_s` | §7.13 hàng 8 |
| 21 | `sim.run_state` | info | `svc-sim` | run đổi trạng thái | `from_state`, `to_state` | [01 §8.1] |
| 22 | `sim.run_failed` | error | `svc-sim` | run sang `failed` | `err_code`, `attempt` | EVT-RUN-08 |
| 23 | `sim.checkpoint` | info | `svc-sim` | ghi xong một checkpoint | `bytes`, `duration_ms` | §10.4 |
| 24 | `sim.worker_lost` | warn | `svc-sim` | mất heartbeat worker; xếp lại hàng | `attempt`, `err_code` = E-SIM-013 | [01 §11.3] |
| 25 | `sim.validation_violation` | warn | `svc-sim` | cổng kiểm bất biến phát hiện vi phạm; chia đôi Δt | `err_code` (E-VAL-*), `attempt` | [01 §11.3] |
| 26 | `sim.degraded` | warn | `svc-sim` | run vào chế độ `degraded` | `reason` ∈ `redis`, `mongo`, `cortex` | [01 §11.3] |
| 27 | `sim.resource_stop` | error | `svc-sim` | dừng sạch vì cạn tài nguyên (E-SIM-007) | `reason` ∈ `ram`, `disk`, `time`; `err_code` | §10.5.4 |
| 28 | `ing.job_done` | info | `svc-ingest` | job ingest xong | `job_id`, `source_id`, `count`, `duration_ms` | §6.7 |
| 29 | `ing.job_failed` | error | `svc-ingest` | job ingest thất bại | `job_id`, `source_id`, `err_code` | §5.6 |
| 30 | `ing.schema_drift` | warn | `svc-ingest` | nguồn đổi lược đồ so với hợp đồng kết nối | `source_id`, `reason` | §6.7 |
| 31 | `ing.source_stale` | warn | `svc-ingest` | tỉ lệ độ cũ của nguồn vượt 3 | `source_id`, `ratio` | [01 §11.3] |
| 32 | `ing.license_blocked` | warn | `svc-ingest` | cổng giấy phép chặn dữ liệu (E-ING-003) | `source_id`, `err_code` | STD-44 |
| 33 | `crt.fallback` | warn | `svc-sim`, `svc-cortex` | dùng chính sách tất định dự phòng (EVT-CRT-03) | `reason` ∈ `timeout`, `error`, `breaker` | [01 §11.3] |
| 34 | `ret.task_done` | info | `svc-api`, `svc-ingest` | xong một nhiệm vụ quét | `task`, `count`, `duration_ms`, `reason` ∈ `ok`, `partial`, `skipped`, `error` | §10.5.2 |
| 35 | `ret.purge_refused` | warn | `svc-api`, `svc-sim` | lệnh `purge` bị từ chối | `reason` | §10.5.3 |
| 36 | `disk.level` | warn hoặc error | `svc-sim`, `backup` | $u$ chuyển mức WARN, STOP hoặc HARD (error từ STOP) | `volume`, `ratio`, `reason` ∈ `warn`, `stop`, `hard` | §10.5.4 |
| 37 | `bak.set_done` | info | `backup` | bộ sao lưu hoàn tất và kiểm băm xong | `count`, `bytes`, `duration_ms` | §10.2.3 |
| 38 | `bak.verify_failed` | error | `backup` | `verify.json` thất bại | `reason` | §10.2.4 |
| 39 | `bak.binlog_gap` | warn | `backup` | khoảng cách chép binlog vượt `binlog.max_gap_s` | `duration_ms` = độ trễ | §10.2.3 |
| 40 | `log.queue_dropped` | warn | `svc-api`, `svc-ingest`, `svc-sim` | hàng đợi `app_logs` đầy nên bỏ mục cũ | `count` | §11.2.6; chỉ ra `stdout` và OTLP, **không** vào `app_logs` (tránh vòng lặp) |
| 41 | `otel.export_failed` | warn | mọi service Node và Python | bộ xuất OTLP lỗi; **tối đa một dòng mỗi phút** | `reason` | §11.4.2 |

#### 11.2.5 Che dữ liệu nhạy cảm

Danh sách khóa và mẫu giá trị là bảng che ở §8.11 (hàng 1 đến 4); mục này chỉ nói **đặt bộ che ở đâu** và **hỏng thì làm gì**.

| # | Lớp | Nơi | Hành vi | Nhãn |
|---|---|---|---|---|
| 1 | Bộ ghi log | thư viện log của service (`pino`: tùy chọn che tích hợp; `structlog`: bộ xử lý đặt **trước** bộ kết xuất JSON) | che theo tên khóa (không phân biệt hoa thường) và theo mẫu giá trị (JWT, PEM); `email` thành `email_hash`; bỏ `display_name`; cắt IP | **U**; VERIFY-BEFORE-USE (kiểm cơ chế ở P1-OBS-01) |
| 2 | Thuộc tính span | bộ gắn thuộc tính của mô-đun `observability/` | cùng bộ che; **không** ghi thân yêu cầu, thân phản hồi, tiêu đề `authorization` và `cookie`, chuỗi truy vấn của URL, câu lệnh SQL hoặc Mongo (chỉ ghi thao tác và tên bảng hoặc tập) | **T** |
| 3 | Collector | bộ xử lý che của collector, trước `tail_sampling` | xóa thuộc tính (span, tài nguyên, bản ghi log) có khóa thuộc danh sách; thay giá trị khớp mẫu JWT và PEM bằng `[REDACTED]`; cú pháp cấu hình theo bản collector đã chọn | **U**; VERIFY-BEFORE-USE |
| 4 | Metric | nhãn lấy từ danh sách đóng §11.5.1 | không khóa nhạy cảm nào là nhãn; không giá trị tự do làm nhãn | **T** |
| 5 | Đóng khi lỗi | mọi lớp | giá trị không tuần tự hóa được (đối tượng vòng, luồng, bộ đệm nhị phân) ghi `[unserializable]`; khóa nhạy cảm lồng sâu tới 8 tầng vẫn che; sâu hơn ghi `[TRUNCATED]`; bộ che ném lỗi thì **bỏ cả dòng** và đếm vào `hcos_applog_dropped_total` | **U**; VERIFY-BEFORE-USE |
| 6 | Kiểm | TST-SEC-06 (mở rộng) | chuỗi mồi (canary) đi qua mọi đường vào; quét `stdout`, `otel_data`, `app_logs` và thân lỗi: không còn chuỗi mồi (§11.8 hàng 2, 9) | **T** |

#### 11.2.6 Đích ghi log

| # | Đích | Quy tắc | Giá trị khởi điểm | Nhãn |
|---|---|---|---|---|
| 1 | `stdout` | mọi dòng từ `HCOS_LOG_LEVEL` trở lên; **không** tệp log trong container (root FS chỉ-đọc, §4.9) | – | **T** |
| 2 | OTLP (log) | cùng nội dung qua bộ xử lý lô bản ghi log; không có khi `HCOS_OTEL_ENABLED` = `false` | hàng đợi 2048, lô 512, độ trễ 1000 ms, thời hạn xuất 30000 ms | **W** (mặc định chuẩn) |
| 3 | `app_logs` (Mongo) | mọi dòng `warn` và `error` đã qua bộ lọc mức; ghi **không đồng bộ** qua hàng đợi trong bộ nhớ; đầy thì **bỏ mục cũ nhất**, tăng `hcos_applog_dropped_total` và phát `log.queue_dropped` | hàng đợi 1000 mục; lô ≤ 100; xả mỗi 2 s hoặc khi đủ lô; thời hạn một lần ghi 2 s | **U**; VERIFY-BEFORE-USE |
| 4 | Tài liệu `app_logs` | ánh xạ: `ts`, `level`, `service`, `trace_id`, `event`, `msg` (≤ 1000 ký tự), `err_code`, `expires_at` = `ts` + `HCOS_RETENTION_APPLOG_DAYS`; **không** trường nào khác | §6.4 hàng 5 | **T** |
| 5 | Mongo hỏng | một lần thử mỗi lô, thất bại thì bỏ lô và đếm; **không** thử lại vô hạn, **không** chặn luồng nghiệp vụ; dòng đã bỏ **không** được phát lại (vẫn còn ở `stdout` và OTLP) | – | **T** |
| 6 | Ai ghi | `svc-api`, `svc-ingest`, `svc-sim` (quyền `insert` ở §6.3); `svc-cortex` chưa ghi (§13.5); `web` và `ops-console` không có đường tới Mongo; `backup` chỉ có quyền đọc | – | **T** |
| 7 | Ai đọc | `svc-api` (chủ đọc, §6.4) qua điểm cuối đọc log **đề xuất** ở nhóm API-OPS (§13.4); đến khi có điểm cuối đó, người vận hành đọc `stdout` và `otel_data` | – | **U**; VERIFY-BEFORE-USE |

### 11.3 Truyền ngữ cảnh vết

Bảng này là **hợp đồng** về nơi `traceparent` được tin, nơi bị bỏ và nơi không bao giờ gửi đi. Quy ước: W3C Trace Context (**W**), tiêu đề `traceparent` và `tracestate`; propagator của SDK là `tracecontext` (§3.10).

| # | Ranh giới | Cơ chế | Quy tắc | Nguồn |
|---|---|---|---|---|
| 1 | Bên ngoài → `web`, `ops-console`, `svc-api` | HTTP và bắt tay WebSocket | **không tin** `traceparent` và `tracestate` đến: tạo vết gốc mới; nếu `traceparent` đến hợp lệ thì ghi làm **liên kết** (span link) của span gốc, không làm cha; tiêu đề sai định dạng bị bỏ im lặng (không lỗi). Lý do: bên ngoài không được quyết định `trace_id` hay cờ lấy mẫu của hệ thống. Mọi phản hồi của `svc-api` mang `traceparent` của span máy chủ; lỗi mang `trace_id` ở thân (§9.1.1 hàng 7, đã sửa lời ở §13.4) | STD-75 |
| 2 | `svc-api` → `svc-sim`, `svc-ingest`, `svc-cortex` | HTTP nội bộ trên `net_back` | ba service nội bộ **tin** `traceparent` đến (cổng của chúng chỉ ở `net_back` và đòi JWT dịch vụ, §8.10); thư viện HTTP client của `svc-api` tự gắn `traceparent` | STD-75 |
| 3 | `svc-sim` → `svc-cortex` | HTTP nội bộ | như hàng 2 | STD-75 |
| 4 | Bus: bên phát → bên nhận | Redis Streams | phong bì mang `correlation_id` và `causation_id` (§7.6 hàng 8 và 9) cùng `trace_id` và `traceparent` **tùy chọn** (§7.6 hàng 11; `traceparent` 55 ký tự theo W3C của span `bus.publish`; [01 §7.2] chưa liệt kê hai trường này, vá ở §13.4); bên nhận mở span `bus.consume` là **con** của `traceparent` nếu có; vắng thì mở vết mới và ghi `correlation_id` thành thuộc tính `hcos.correlation_id` | STD-75; [01 §7.2] |
| 5 | Outbox → bus | bộ phát outbox | hàng `outbox_events` đã mang phong bì (§7.8) nên mang `traceparent` tại lúc ghi giao dịch; bộ phát mở span `bus.publish` là con của nó | §7.8 |
| 6 | `svc-sim`: controller → worker | **đối số** của lệnh spawn | `traceparent` của span `sim.run` đi qua đối số spawn (không qua biến môi trường mới); worker mở span con | STD-75 |
| 7 | WebSocket | một span cho cả kết nối | span `ws.connection` mở ở bắt tay, đóng khi đóng kết nối; **không** span cho từng khung; khung lỗi mang `trace_id` của kết nối | STD-75 |
| 8 | `svc-ingest` → nguồn dữ liệu ngoài | HTTP ra Internet (`net_egress`) | **không** gắn `traceparent`, `tracestate` hay `baggage` (không rò định danh nội bộ cho bên thứ ba); span `http.client` ghi máy chủ và đường dẫn đã bỏ chuỗi truy vấn | X14; STD-74 |
| 9 | `svc-cortex` → nhà cung cấp LLM | HTTP hoặc IPC | như hàng 8; không ghi nội dung prompt (STD-74) | X17 |
| 10 | Tác vụ nền | bộ quét lưu giữ, bộ phát outbox, thăm dò, nhịp heartbeat | mỗi lượt mở **vết gốc riêng** (span `job` ở §11.4.1) nên mọi dòng log của lượt đều có `trace_id` | STD-73 |
| 11 | MySQL, MongoDB, Redis | thư viện đã thiết bị hóa | span con của span hiện hành; **không** ghi câu lệnh hay giá trị; chỉ ghi thao tác và tên bảng hoặc tập | STD-74 |

### 11.4 Vết

#### 11.4.1 Span bắt buộc

Tên span có độ phân tán thấp (mẫu route, tên miền), không chứa định danh. Cột "Lớp" là giá trị của thuộc tính `hcos.span_class`, một **danh sách đóng** gồm `request`, `bus`, `run`, `job`, `external`, `internal`, đặt trên mọi span do mã HCOS tạo; collector dùng nó để lấy mẫu (§11.4.3). **Không** tạo span cho từng bước mô phỏng, từng sự kiện miền hay từng lời gọi hàm nóng: thời gian bước đo bằng histogram (§11.5.2).

| # | Tên span | Lớp | Service | Thuộc tính bắt buộc (ngoài thuộc tính chuẩn của thiết bị hóa) | Ghi chú |
|---|---|---|---|---|---|
| 1 | `<METHOD> <mẫu route>` | `request` | `svc-api`, `svc-ingest`, `svc-sim`, `svc-cortex`, `web`, `ops-console` | `http.route`, `http.request.method`, `http.response.status_code`, `hcos.err_code` (khi lỗi), `hcos.run_id` (khi liên quan) | span máy chủ; bỏ `/healthz`, `/readyz`, `/metrics`, `/version` ở collector (§11.4.3) |
| 2 | `<METHOD> <đích>` | `internal` | `svc-api`, `svc-sim` | `hcos.target` ∈ `svc-sim`, `svc-ingest`, `svc-cortex` | lời gọi HTTP nội bộ |
| 3 | `bus.publish`, `bus.consume` | `bus` | các bên phát và nhận | `hcos.stream`, `hcos.event_type`, `hcos.event_id`, `hcos.attempt` (ở `consume`) | quy tắc cha–con ở §11.3 hàng 4 |
| 4 | `ws.connection` | `request` | `svc-api` | `hcos.reason` (khi đóng bất thường) | §11.3 hàng 7 |
| 5 | `sim.run` | `run` | `svc-sim` | `hcos.run_id`, `hcos.dataset_id` | sống suốt run; kết thúc khi run kết thúc |
| 6 | `sim.checkpoint` | `run` | `svc-sim` | `hcos.run_id`, `hcos.sim_time_s`, `hcos.bytes` | mỗi checkpoint |
| 7 | `sim.resume` | `run` | `svc-sim` | `hcos.run_id`, `hcos.attempt` | tiếp tục từ checkpoint |
| 8 | `ing.job` | `job` | `svc-ingest` | `hcos.job_id`, `hcos.source_id` | mỗi job ingest |
| 9 | `ing.fetch` | `external` | `svc-ingest` | `hcos.source_id`, `http.response.status_code` | lời gọi ra nguồn ngoài (§11.3 hàng 8) |
| 10 | `crt.decide` | `internal` | `svc-cortex` | `hcos.run_id`, `hcos.sim_time_s`, `hcos.outcome` | từ P7 |
| 11 | `job.<tên>` | `job` | `svc-api`, `svc-ingest`, `svc-sim` | `hcos.task`, `hcos.count` (khi có) | `<tên>` ∈ `retention_pass`, `outbox_relay`, `probe`, `heartbeat`; một vết gốc mỗi lượt |
| 12 | thao tác CSDL | `internal` | các service có CSDL | `db.system`, `db.operation.name`, `db.collection.name` | tự động; **không** câu lệnh |

Quy tắc chung của span:

| # | Quy tắc | Nội dung | Nhãn |
|---|---|---|---|
| 1 | Trạng thái | `ERROR` chỉ khi phản hồi 5xx, ngoại lệ không bắt hoặc lỗi hạ tầng; mọi 4xx và lỗi nghiệp vụ để `UNSET` (khớp §9.5.1: không tính vào ngắt mạch) | **T** |
| 2 | Ngoại lệ | ghi thành sự kiện span `exception` với `exception.type` và `exception.message` đã che, tối đa 512 ký tự; ngăn xếp tối đa 4096 ký tự | **U**; VERIFY-BEFORE-USE |
| 3 | Giới hạn | tối đa 64 thuộc tính mỗi span, giá trị chuỗi tối đa 1024 ký tự, tối đa 32 sự kiện mỗi span | **U**; VERIFY-BEFORE-USE |
| 4 | `run_id` | là thuộc tính span khi liên quan ([01 §11.4]); **không** bao giờ là nhãn metric | STD-76 |
| 5 | Thuộc tính ngoài chuẩn | chỉ khóa `hcos.*` của bảng trên; thêm khóa là sửa bảng trước | STD-76 |

#### 11.4.2 SDK

| # | Hạng mục | Giá trị | Nhãn |
|---|---|---|---|
| 1 | Bộ lấy mẫu | `parentbased_traceidratio` với tỉ lệ `HCOS_OTEL_TRACE_SAMPLE_RATIO` = 1.0 ở mọi môi trường (§3.3, §3.10): SDK giữ mọi vết, việc giảm tải thật sự do collector làm (§11.4.3) | **W** (giá trị biến chuẩn), **U** (tỉ lệ) |
| 2 | Gốc không được tin | xem §11.3 hàng 1: vết gốc mới nên bộ lấy mẫu theo gốc **không** bị cờ lấy mẫu từ bên ngoài chi phối | **T** |
| 3 | Bộ xuất | OTLP qua HTTP, định dạng `http/protobuf`, tới `http://otel-collector:4318` (§3.10); thời hạn xuất và nén theo mặc định của thư viện | **U**; VERIFY-BEFORE-USE |
| 4 | Xử lý lô vết | mặc định chuẩn: độ trễ lịch 5000 ms, thời hạn xuất 30000 ms, hàng đợi 2048, lô 512 | **W** |
| 5 | Xử lý lô log | mặc định chuẩn: độ trễ lịch 1000 ms, thời hạn xuất 30000 ms, hàng đợi 2048, lô 512 | **W** |
| 6 | Hàng đợi đầy | bộ xử lý lô **bỏ** span hoặc bản ghi vượt hàng đợi; service không chậm, không lỗi; số bị bỏ không thấy được ở SDK nên đo gián tiếp bằng số liệu tự đo của collector (§11.5.3) và phát `otel.export_failed` tối đa mỗi phút một lần | **T** |
| 7 | Propagator | `tracecontext` (không `baggage`); xem §3.10 | **W** |
| 8 | Thuộc tính tài nguyên | `service.name`, `service.version` (= `HCOS_CODE_SHA`), `deployment.environment` (= `HCOS_ENV`) từ §3.10 | **T** |
| 9 | Khi tắt | `HCOS_OTEL_ENABLED` = `false` ⇒ nhà cung cấp no-op, không bộ xuất, không kết nối; `traceparent` vẫn được sinh và truyền để `trace_id` trong log và lỗi vẫn có | **T** |
| 10 | Thư viện | Node: OpenTelemetry JS (gói và phiên bản chốt ở P1-OBS-01 theo tiêu chí §1.5); Python: `opentelemetry-api`, `opentelemetry-sdk` và bộ xuất OTLP (§1.4) | **U**; VERIFY-BEFORE-USE |
| 11 | Thiết bị hóa tự động | bật cho HTTP máy chủ và khách, MySQL, MongoDB, Redis; **tắt** cho hệ thống tệp và DNS (ồn, không giúp chẩn đoán) | **U**; VERIFY-BEFORE-USE |

#### 11.4.3 Collector và lấy mẫu đuôi

Một bản `otel-collector` duy nhất (bản phân phối **contrib**, vì cần cả bộ xử lý lấy mẫu đuôi lẫn bộ xuất tệp; chốt phiên bản ở P1-OBS-01, §1.2 hàng 11). Lấy mẫu đuôi đòi mọi span của một vết đến **cùng một** bản collector (**W**), nên **không** nhân bản collector nếu chưa có bộ cân bằng theo `trace_id` (cần ADR).

| # | Đường | Thành phần theo thứ tự | Ghi chú |
|---|---|---|---|
| 1 | `traces` | bộ nhận `otlp` (HTTP 4318) → `memory_limiter` → che khóa nhạy cảm → lọc → `tail_sampling` → `batch` → bộ xuất tệp vết | bộ nhận gRPC 4317 **không** bật ở MVP (§3.10) |
| 2 | `logs` | `otlp` → `memory_limiter` → che khóa nhạy cảm → `batch` → bộ xuất tệp log | **không** lấy mẫu log |
| 3 | `metrics` | **không có đường nào** | metric đi bằng kéo; `OTEL_METRICS_EXPORTER` = `none` |
| 4 | Tự quan sát | số liệu nội bộ của collector mở ở `:8888` cho Prometheus (cổng mặc định, **U** theo phiên bản) | §11.5.3 |
| 5 | Sức khỏe | phần mở rộng điểm cuối sức khỏe của chính collector; nếu image không có công cụ gọi HTTP thì Compose **không** đặt `healthcheck` cho `otel-collector` (§4.8) và cảnh báo dựa vào `up` | **U**; VERIFY-BEFORE-USE |

| # | Bộ xử lý | Tham số khởi điểm | Lý do | Nhãn |
|---|---|---|---|---|
| 1 | `memory_limiter` | kiểm mỗi 1 s; giới hạn mềm 200 MiB; đỉnh đột biến 50 MiB | 80 % trần 256 MiB của container (§4.10) | **U**; VERIFY-BEFORE-USE |
| 2 | che khóa nhạy cảm | khóa theo §8.11 hàng 1; mẫu giá trị hàng 2 (JWT, PEM); chỉ thông báo số lượng đã che, không ghi giá trị | phòng thủ nhiều lớp (§11.2.5 hàng 3) | **U**; VERIFY-BEFORE-USE |
| 3 | lọc | bỏ span có `http.route` bằng `/healthz`, `/readyz`, `/metrics` hoặc `/version` | thăm dò mỗi 10 s không có giá trị chẩn đoán | **U**; VERIFY-BEFORE-USE |
| 4 | `batch` | độ trễ 5 s; cỡ lô 512; cỡ lô tối đa 1024 | giảm số lần ghi tệp | **U**; VERIFY-BEFORE-USE |

**Lấy mẫu đuôi** (bộ xử lý `tail_sampling`; tên loại chính sách và khóa là **W**, giá trị là **U**):

| # | Tên chính sách | Loại | Tham số | Ý nghĩa |
|---|---|---|---|---|
| 1 | `keep_errors` | `status_code` | `status_codes` = `ERROR` | giữ mọi vết có một span lỗi |
| 2 | `keep_slow` | `latency` | `threshold_ms` = 1000 | giữ vết có thời lượng từ 1000 ms |
| 3 | `keep_run_and_job` | `string_attribute` | `key` = `hcos.span_class`; `values` = `run`, `job` | vết chứa span run hoặc việc nền thì ít và quý: giữ hết |
| 4 | `sample_rest` | `probabilistic` | `sampling_percentage` = 10 | giữ 10 % phần còn lại |

| # | Tham số | Giá trị khởi điểm | Mặc định chuẩn | Nhãn |
|---|---|---|---|---|
| 1 | `decision_wait` | 10 s | 30 s | **U**; VERIFY-BEFORE-USE |
| 2 | `num_traces` | 5000 | 50000 | **U**; VERIFY-BEFORE-USE |
| 3 | `expected_new_traces_per_sec` | 50 | 0 | **U**; VERIFY-BEFORE-USE |
| 4 | `decision_cache.sampled_cache_size` | 5000 | 0 (không dùng) | **U**; VERIFY-BEFORE-USE |
| 5 | `decision_cache.non_sampled_cache_size` | 0 | 0 (không dùng) | **U**; VERIFY-BEFORE-USE |

Ngữ nghĩa mong muốn (kiểm bằng §11.8 hàng 6): một vết được giữ nếu **bất kỳ** chính sách nào chọn nó; vết health đã bị bỏ trước đó. **Vết dài** (span `sim.run` chỉ kết thúc, và do đó chỉ đến collector, sau hàng phút hoặc hàng giờ): quyết định *giữ* nằm trong bộ đệm quyết định nên span đến muộn được giữ theo; quyết định *bỏ* **không** đệm nên span đến muộn được đánh giá lại như một vết mới và chính sách 3 giữ nó (vì lớp của span là `run`). Hành vi này phụ thuộc phiên bản collector (**U**).

#### 11.4.4 Volume `otel_data` và quay vòng

| # | Hạng mục | Giá trị | Nhãn |
|---|---|---|---|
| 1 | Tệp vết | `/var/lib/otelcol/hcos/traces.jsonl`; `format` = `json` | **U**; VERIFY-BEFORE-USE (đường dẫn); **W** (khóa) |
| 2 | Tệp log | `/var/lib/otelcol/hcos/logs.jsonl`; `format` = `json` | **U**; VERIFY-BEFORE-USE (đường dẫn); **W** (khóa) |
| 3 | Quay vòng (mỗi tệp) | `max_megabytes` = 50; `max_days` = 7; `max_backups` = 10; `localtime` = `false` | **U**; VERIFY-BEFORE-USE (giá trị); **W** (khóa) |
| 4 | Thư mục | `create_directory` = `true`; **không** đặt `append` (không đi cùng quay vòng) | **W** |
| 5 | Nén | không đặt (chỉ hỗ trợ `zstd`; bật sau khi đo, §11.7) | **W** |
| 6 | Trần dung lượng | (10 + 1) tệp × 50 MiB × 2 loại = 1100 MiB (tệp hiện hành cộng 10 bản cũ; **C**) | **C** |
| 7 | Quyền ghi | người dùng của image collector phải ghi được vào volume; Compose đặt `user` khớp UID của image (ghi EV ở P1-OBS-01) | **U**; VERIFY-BEFORE-USE |
| 8 | Sao lưu | **không** (§10.2.1 hàng 7); mất volume chỉ mất chẩn đoán | **T** |
| 9 | Đọc | JSON Lines (một lần xuất mỗi dòng, **U**); người vận hành dùng công cụ dòng lệnh; cách đọc nằm ở sổ vận hành [13]; **không** có trình xem vết hay log trong MVP (§13.5) | **U**; VERIFY-BEFORE-USE |

#### 11.4.5 Khi quan sát hỏng

| # | Sự cố | Hành vi bắt buộc | Phát hiện |
|---|---|---|---|
| 1 | Collector không đến được | SDK giữ hàng đợi rồi bỏ; service **không** chậm, **không** lỗi; log vẫn ra `stdout`; `otel.export_failed` tối đa mỗi phút một lần | `up` của collector bằng 0 (§11.6.2) |
| 2 | Collector từ chối vì giới hạn bộ nhớ | bộ nhớ vượt ngưỡng ⇒ collector từ chối dữ liệu mới; SDK bỏ; không ảnh hưởng nghiệp vụ | số liệu tự đo của collector (§11.5.3) |
| 3 | Đĩa `otel_data` đầy hoặc không ghi được | bộ xuất tệp báo lỗi và bỏ lô; quay vòng đã chặn trần (§11.4.4 hàng 6) nên chỉ xảy ra khi đĩa máy chủ đầy | cảnh báo đĩa (§11.6.2) |
| 4 | Lấy mẫu quá gắt hoặc quá lỏng | không có hành vi tự điều chỉnh; người vận hành đổi tham số ở `infra/observability/otel/` qua PR (không đổi nóng) | rà soát theo ca kiểm §11.8 hàng 6 |
| 5 | Prometheus hoặc Grafana hỏng | service không đổi gì; `/metrics` vẫn phục vụ; mất chuỗi trong thời gian hỏng được chấp nhận (§10.2.1 hàng 7) | `up` của Prometheus (do cảnh báo ngoài hệ thống hoặc quan sát tay; **U**) |

### 11.5 Metric

Metric **kéo**: Prometheus gọi `/metrics` ở cổng quản trị của từng service (§4.3 ghi chú a; §11.5.3). Mọi service Node dùng `prom-client`, mọi service Python dùng `prometheus-client` (§1.3 hàng 24, §1.4 hàng 14); bộ đăng ký mặc định của thư viện là **nguồn duy nhất** của `/metrics`. Chỉ báo hạ tầng không có bộ xuất chuẩn (Redis, sao lưu) do `svc-api` xuất thay (§11.5.4); không dùng bộ xuất ngoài ở MVP (§13.5).

#### 11.5.1 Quy ước tên, nhãn và cạnh histogram

| # | Quy tắc | Nội dung | Nguồn |
|---|---|---|---|
| 1 | Tiền tố | mọi metric do HCOS định nghĩa bắt đầu bằng `hcos_`; metric mặc định của thư viện giữ tên gốc (danh sách đóng ở hàng 2) | STD-76 |
| 2 | Ngoại lệ tên gốc | `up`, `scrape_*` và `ALERTS` (Prometheus sinh), `process_*`, `nodejs_*`, `python_*` (mặc định của hai thư viện), `prometheus_*` (Prometheus tự đo), `otelcol_*` (collector; tên đúng theo phiên bản, **U**); tên khác không có tiền tố `hcos_` ⇒ ca kiểm §11.8 hàng 10 đỏ | STD-76 |
| 3 | Hậu tố đơn vị | bộ đếm kết thúc `_total`; thời lượng `_seconds`; dung lượng `_bytes`; tỉ lệ từ 0 đến 1 `_ratio`; mốc thời gian Unix (giây) `_timestamp_seconds`; gauge đếm đối tượng dùng danh từ số nhiều (`_entries`, `_connections`, `_runs`, `_sets`, `_workers`); gauge 0 hoặc 1 kết thúc `_up`, `_ready` hoặc `_ok` | STD-76; §2.2 |
| 4 | Đăng ký trước khi dùng | tên metric phải có ở [13] trước khi mã dùng (RUL-12); bảng §11.5.2 là danh sách khởi điểm gửi [13]; đổi tên sau khi mã đã dùng là thay đổi hợp đồng (CR) vì bảng điều khiển và luật cảnh báo bám tên | STD-76; RUL-12 |
| 5 | Thời gian | `_seconds` là giây **đồng hồ tường**; đại lượng theo thời gian mô phỏng có tên chứa `sim` và đơn vị riêng (hàng RTF ở §11.5.2), không trộn hai loại trong một metric | STD-17 |
| 6 | Nhãn | chỉ lấy từ bảng nhãn dưới đây; mỗi metric ở §11.5.2 nêu tập nhãn của nó; nhãn mới = sửa bảng trước | STD-76 |
| 7 | Nhãn bị cấm | `run_id`, `user_id`, `actor_id`, `trace_id`, `span_id`, `event_id`, `job_id`, `dataset_id`, `scenario_id`, `source_id`, `idempotency_key`, `email`, `ip`, `url`, đường dẫn thật, `kid`, `fam`; mọi khóa nằm ở bảng che §8.11 | STD-76; STD-74 |
| 8 | Histogram | cạnh bucket **khai tường minh** theo bộ ở bảng cạnh dưới đây; không dùng cạnh mặc định của thư viện | STD-76 |
| 9 | Giá trị bắt đầu | một họ có nhãn chỉ xuất hiện chuỗi khi có sự kiện đầu tiên; riêng bộ đếm không nhãn và gauge không nhãn phải xuất hiện (giá trị 0) ngay lúc khởi động để `rate` và luật `absent` đúng | **U**; VERIFY-BEFORE-USE |

| # | Nhãn | Giá trị cho phép | Số giá trị tối đa | Ghi chú |
|---|---|---|---|---|
| 1 | `method` | `GET`, `POST`, `PUT`, `PATCH`, `DELETE` | 5 | yêu cầu preflight và `HEAD` không đếm riêng |
| 2 | `route` | mẫu route đã đăng ký ở [01 §8]; không khớp ⇒ `unmatched` | 120 | không bao giờ là đường dẫn thật |
| 3 | `status_class` | `2xx`, `3xx`, `4xx`, `5xx` | 4 | |
| 4 | `error_code` | mã lõi ở §9.1.3 và `INTERNAL` | 90 | giá trị chưa có trong danh mục ⇒ `INTERNAL` |
| 5 | `layer` | `L1` đến `L7` | 7 | §9.2.1 |
| 6 | `target` | `svc-sim`, `svc-ingest`, `svc-cortex`, `mysql`, `mongo`, `redis`, `llm`, `backup` | 8 | phụ thuộc hoặc đích thăm dò |
| 7 | `state` | theo từng metric: ngắt mạch `closed`, `half_open`, `open`; run `queued`, `starting`, `running`, `paused` | 4 | giá trị đúng như cột `status` của `runs` (§5.5) |
| 8 | `outcome` | tập đóng riêng của từng metric (nêu ở §11.5.2) | 6 | |
| 9 | `stream` | `hcos:bus:run`, `hcos:bus:scn`, `hcos:bus:sim`, `hcos:bus:ingest`, `hcos:bus:ops` và năm DLQ `hcos:dlq:run`, `hcos:dlq:scn`, `hcos:dlq:sim`, `hcos:dlq:ingest`, `hcos:dlq:ops` | 10 | §7.5 |
| 10 | `group` | `sim-workers`, `api-run-state`, `api-audit`, `api-dset`, `ops-alerts`, `cortex` | 6 | §7.5 |
| 11 | `task` | tên nhiệm vụ quét ở §10.5.2 | 20 | |
| 12 | `volume` | `vol_art`, `vol_bak` (thêm `vol_ds`, `vol_scn` khi đo riêng, §13.5) | 4 | |
| 13 | `source` | `slug` của bảng `sources` (§5.6) | 20 | **không** dùng `source_id`; số nguồn đã đăng ký là hữu hạn (**U**) |
| 14 | `phase` | `modules`, `validate`, `commit`, `post` | 4 | pha của một bước đồng bộ ([01 §3.2]) |
| 15 | `pos` | `01` đến `16` | 16 | vị trí module trong `UPDATE_ORDER` ([01 §3.3]) |
| 16 | `db`, `kind` | `db` ∈ `mysql`, `mongo`, `redis`; `kind` ∈ `read`, `write` | 3 và 2 | |
| 17 | `event` | `login_failed`, `locked`, `refresh_reuse`, `revocation_check_skipped` | 4 | chỉ ở `hcos_auth_events_total` |
| 18 | `reason` | tập đóng riêng của từng metric (nêu ở §11.5.2) | 6 | |
| 19 | `signal` | `traces`, `logs` | 2 | chỉ ở bộ đếm lỗi xuất OTLP |
| 20 | `code_sha` | 40 ký tự thập lục phân | 1 mỗi bản phát hành | chỉ ở `hcos_build_info` |

| # | Bộ cạnh | Cạnh (giây, hoặc đơn vị của metric) | Dùng cho |
|---|---|---|---|
| 1 | `http` | 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10 | thời gian yêu cầu HTTP; chờ băm mật khẩu |
| 2 | `step` | 0.0005, 0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1 | pha và module của bước mô phỏng |
| 3 | `io` | 0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5 | thao tác CSDL, xử lý một bản ghi bus, thăm dò, quyết định Cortex |
| 4 | `long` | 0.1, 0.5, 1, 2.5, 5, 10, 30, 60, 120, 300, 600, 1800 | checkpoint, job ingest, nhiệm vụ quét |
| 5 | `rtf` | 0.1, 0.25, 0.5, 1, 2, 5, 10, 25, 50, 100, 250, 500, 1000 | hệ số thời gian thực (không đơn vị) |
| 6 | `lag` | 0.01, 0.05, 0.1, 0.5, 1, 2, 5, 10, 30, 60 | độ trễ sự kiện từ phát tới xử lý |

| # | Ngân sách | Giá trị khởi điểm | Cách đo | Nhãn |
|---|---|---|---|---|
| 1 | Giới hạn mẫu mỗi lần cào (`sample_limit`) | 3000 mẫu, đếm **sau** khi gắn lại nhãn metric; vượt ⇒ **cả** lần cào bị coi là hỏng (`up` = 0) | `scrape_samples_post_metric_relabeling` | **W** (hành vi và tên metric); **U** (giá trị 3000) |
| 2 | Trần lý thuyết mỗi mục tiêu (mọi họ ở §11.5.2 với số giá trị nhãn tối đa; giả định ở §11.7.1) | `svc-api` 1892; `svc-ingest` 998; `svc-sim` 725; `svc-cortex` 226; `web` và `ops-console` 360 mỗi service; collector 300 và Prometheus 1000 (hai số sau là ước lượng); tổng 5861 chuỗi | `sum by (job) (scrape_samples_post_metric_relabeling)` | **C** (đầu vào **U**) |
| 3 | Chuỗi của họ HTTP ở `svc-api` | 62 cặp (`method`, `route`) × 14 chuỗi histogram (11 cạnh, `+Inf`, tổng, số lần) = 868; bộ đếm 62 × 3 lớp trạng thái = 186; cộng 1054 | tính tay | **C** (62 là **U**: 57 mã điểm cuối ở [01 §8] cộng tối đa 5 điểm cuối do bản vá ở §13.4) |
| 4 | Hệ số an toàn và cảnh báo sớm | 3000 ≥ 1,5 × 1892 = 2838 (**C**); cảnh báo khi một mục tiêu vượt 80 % `sample_limit` (2400, **C**) trong 15 phút: ngưỡng này cao hơn trần lý thuyết của mọi mục tiêu ứng dụng nên chỉ bắn khi có nhãn lọt ra ngoài tập đóng | luật `HcosCardinalityHigh` (§11.6.2) | **C**; **U** (80 %) |

#### 11.5.2 Họ metric bắt buộc (tên khởi điểm)

Bảng này gom **mọi** đầu vào mà §4 đến §10 đã đòi ở [13] cùng các chỉ báo của P4-OBS-01 (thời gian bước, hệ số thời gian thực, độ trễ sự kiện, hàng đợi) và [01 §11.4]. "Phát bởi" là service **sở hữu** số đo; cột cuối cho biết mục nào đòi. Tên là **U** cho đến khi [13] chốt; thay đổi đi kèm CR.

| # | Tên khởi điểm | Loại | Nhãn | Phát bởi | Đo gì | Đầu vào từ |
|---|---|---|---|---|---|---|
| 1 | `hcos_build_info` | gauge (giá trị 1) | `code_sha` | mọi service ứng dụng | phiên bản đang chạy | §3.10 |
| 2 | `hcos_ready` | gauge 0 hoặc 1 | – | mọi service ứng dụng | `readyz` đang xanh (1) hay đỏ (0) | §4.8; STD-77 |
| 3 | `hcos_http_requests_total` | bộ đếm | `method`, `route`, `status_class` | sáu service ứng dụng | yêu cầu đã trả lời | STD-76 |
| 4 | `hcos_http_request_duration_seconds` | histogram `http` | `method`, `route` | sáu service ứng dụng | thời gian xử lý, từ nhận tới gửi xong phản hồi | P4-OBS-01; BM-API-01 |
| 5 | `hcos_http_requests_in_flight` | gauge | – | sáu service ứng dụng | yêu cầu đang xử lý | STD-76 |
| 6 | `hcos_errors_total` | bộ đếm | `error_code` | mọi service ứng dụng | mỗi lần phát một lỗi có mã, tăng **một** lần ở biên (cùng chỗ ghi log, §9.1.1 hàng 11) | §9.1.1 hàng 12 |
| 7 | `hcos_rate_limit_rejections_total` | bộ đếm | `layer` | `svc-api` | yêu cầu bị từ chối do hạn mức | §9.2.1 |
| 8 | `hcos_ws_connections` | gauge | – | `svc-api` | kết nối WebSocket đang mở | §7.10 |
| 9 | `hcos_ws_handshake_rejections_total` | bộ đếm | `reason` ∈ `origin`, `auth`, `connect_rate`, `capacity`, `redis_down` | `svc-api` | bắt tay bị từ chối | §7.10 |
| 10 | `hcos_ws_limit_closes_total` | bộ đếm | – | `svc-api` | kết nối bị đóng do vượt hạn mức thông điệp (mã 4429) | §9.2.1 hàng 5 |
| 11 | `hcos_auth_events_total` | bộ đếm | `event` | `svc-api` | sự kiện xác thực phải theo dõi | §8.2; §8.5 |
| 12 | `hcos_argon2_queue_wait_seconds` | histogram `http` | – | `svc-api` | thời gian chờ ở hàng đợi băm mật khẩu (quá 5 s ⇒ E-API-008) | §8.4 |
| 13 | `hcos_argon2_queue_entries` | gauge | – | `svc-api` | yêu cầu đang chờ băm | §8.4 |
| 14 | `hcos_breaker_state` | gauge: 0 `closed`, 1 `half_open`, 2 `open` | `target` | `svc-api`, `svc-sim` | trạng thái ngắt mạch hiện tại | §9.5.1 |
| 15 | `hcos_breaker_transitions_total` | bộ đếm | `target`, `state` (trạng thái **đích**) | `svc-api`, `svc-sim` | số lần chuyển trạng thái | §9.5.1 hàng 5 (tên ở §11) |
| 16 | `hcos_db_operation_duration_seconds` | histogram `io` | `db`, `kind` | mọi service có CSDL | thời gian một thao tác; mốc chậm của MySQL (1 s) và MongoDB (100 ms) ghi ở nhật ký chậm của §5, §6 | §5; §6 |
| 17 | `hcos_db_pool_in_use_connections` | gauge | `db` | mọi service có CSDL | kết nối đang dùng | §3 |
| 18 | `hcos_db_pool_size_connections` | gauge | `db` | mọi service có CSDL | cỡ tối đa của bể (`HCOS_MYSQL_POOL_MAX_COUNT`, `HCOS_MONGO_POOL_MAX_COUNT`) | §3 |
| 19 | `hcos_db_errors_total` | bộ đếm | `db` | mọi service có CSDL | thao tác CSDL lỗi (trước khi ánh xạ mã lỗi) | §9.5.2 |
| 20 | `hcos_bus_published_total` | bộ đếm | `stream` | mọi bên phát | bản ghi đã `XADD` | §7.5 |
| 21 | `hcos_bus_consumed_total` | bộ đếm | `stream`, `group`, `outcome` ∈ `ack`, `retry`, `dlq`, `duplicate`, `skipped` | mọi consumer | bản ghi đã xử lý | §7.7; §7.9 |
| 22 | `hcos_bus_redelivery_total` | bộ đếm | `stream`, `group` | mọi consumer | sự kiện nhận lại sau khi đã giao | [01 §11.3] |
| 23 | `hcos_bus_handler_duration_seconds` | histogram `io` | `stream`, `group` | mọi consumer | thời gian xử lý một bản ghi | P4-OBS-01 |
| 24 | `hcos_bus_event_latency_seconds` | histogram `lag` | `stream`, `group` | mọi consumer | từ giờ phát ở phong bì tới lúc bắt đầu xử lý (phụ thuộc đồng hồ, §7.13 hàng 8) | P4-OBS-01 |
| 25 | `hcos_bus_clock_skew_total` | bộ đếm | `stream` | mọi consumer | số lần giờ ở phong bì đi trước giờ nhận quá 5 s | §7.13 hàng 8 |
| 26 | `hcos_bus_stream_length_entries` | gauge | `stream` | `svc-api` (thăm dò) | `XLEN` của stream và của DLQ | §7.4; §7.13 hàng 5 |
| 27 | `hcos_bus_consumer_lag_entries` | gauge | `stream`, `group` | `svc-api` (thăm dò) | trường `lag` của `XINFO GROUPS` (rỗng ⇒ không phát giá trị lượt đó) | §7.5 quy tắc 6; §7.13 hàng 4 |
| 28 | `hcos_bus_pending_entries` | gauge | `stream`, `group` | `svc-api` (thăm dò) | trường `pending` của `XINFO GROUPS` | §7.5 quy tắc 6 |
| 29 | `hcos_outbox_pending_entries` | gauge | – | `svc-api`, `svc-ingest` | hàng `outbox_events` có `published_at` rỗng | §7.8 |
| 30 | `hcos_outbox_oldest_age_seconds` | gauge | – | `svc-api`, `svc-ingest` | tuổi hàng chưa phát cũ nhất (từ `created_at`) | §7.8 |
| 31 | `hcos_outbox_stuck_entries` | gauge | – | `svc-api`, `svc-ingest` | hàng có `attempts` lớn hơn 20 | §7.8 hàng 6 |
| 32 | `hcos_outbox_publish_failures_total` | bộ đếm | – | `svc-api`, `svc-ingest` | lô phát thất bại | §7.8 |
| 33 | `hcos_sim_spool_bytes` | gauge | – | `svc-sim` | dung lượng spool cục bộ khi Redis không nhận | §7.11 |
| 34 | `hcos_redis_memory_used_bytes` | gauge | – | `svc-api` (thăm dò) | bộ nhớ đang dùng của Redis | §7.4 |
| 35 | `hcos_redis_memory_limit_bytes` | gauge | – | `svc-api` (thăm dò) | `maxmemory` (640 MiB khởi điểm, §7.2) | §7.4 |
| 36 | `hcos_redis_memory_used_ratio` | gauge | – | `svc-api` (thăm dò) | thương của hai hàng trên; vắng khi `maxmemory` bằng 0 | §7.4 (vượt 80 %) |
| 37 | `hcos_redis_aof_size_bytes` | gauge | – | `svc-api` (thăm dò) | dung lượng tệp AOF hiện hành, đại diện cho đĩa của `redis_data` | §10.5.4 |
| 38 | `hcos_sim_runs` | gauge | `state` | `svc-sim` | số run theo trạng thái | P4-OBS-01 |
| 39 | `hcos_sim_run_outcomes_total` | bộ đếm | `outcome` ∈ `completed`, `failed`, `cancelled` | `svc-sim` | run đã kết thúc | [01 §8.1] |
| 40 | `hcos_sim_degraded_runs` | gauge | `reason` ∈ `redis`, `mongo`, `cortex` | `svc-sim` | run đang ở chế độ `degraded` | [01 §11.3] |
| 41 | `hcos_sim_phase_duration_seconds` | histogram `step` | `phase` | `svc-sim` | thời gian thật mỗi pha của một bước đồng bộ | P4-OBS-01; [01 §3.2] |
| 42 | `hcos_sim_module_duration_seconds` | histogram `step` | `pos` | `svc-sim` | thời gian thật của module ở vị trí `pos` (từ P4) | [01 §3.3] |
| 43 | `hcos_sim_realtime_factor_ratio` | histogram `rtf` | – | `svc-sim` | thời gian mô phỏng trôi qua chia thời gian thật, quan sát mỗi checkpoint | P4-OBS-01 |
| 44 | `hcos_sim_checkpoint_duration_seconds` | histogram `long` | – | `svc-sim` | thời gian ghi một checkpoint | §10.4.6 |
| 45 | `hcos_sim_checkpoint_bytes_total` | bộ đếm | – | `svc-sim` | byte checkpoint đã ghi | §10.4.6 |
| 46 | `hcos_sim_dt_halvings_total` | bộ đếm | – | `svc-sim` | lần chia đôi Δt khi bất biến đỏ (R1) | [01 §3.2] |
| 47 | `hcos_sim_checkpoint_restores_total` | bộ đếm | – | `svc-sim` | lần khôi phục checkpoint do trôi (R2) | [01 §3.2] |
| 48 | `hcos_validation_violations_total` | bộ đếm | `error_code` (nhóm E-VAL) | `svc-sim` | vi phạm bất biến | §9.1.4 |
| 49 | `hcos_sim_worker_lost_total` | bộ đếm | – | `svc-sim` | mất heartbeat worker (E-SIM-013) | [01 §11.3] |
| 50 | `hcos_sim_requeues_total` | bộ đếm | – | `svc-sim` | lần xếp lại hàng một run | [01 §11.3] |
| 51 | `hcos_sim_workers` | gauge | – | `svc-sim` | worker đang sống | P4-OBS-01 |
| 52 | `hcos_sim_worker_rss_max_bytes` | gauge | – | `svc-sim` | RSS lớn nhất của một worker | P4-OBS-01 |
| 53 | `hcos_sim_event_queue_entries` | gauge | – | `svc-sim` | độ sâu lớn nhất của hàng đợi sự kiện trong các run | P4-OBS-01 |
| 54 | `hcos_cortex_decision_duration_seconds` | histogram `io` | – | `svc-cortex` | thời gian một quyết định (từ P7) | P7-AI-01 |
| 55 | `hcos_cortex_fallback_total` | bộ đếm | `reason` ∈ `timeout`, `error`, `breaker` | `svc-sim`, `svc-cortex` | lần dùng chính sách tất định dự phòng (EVT-CRT-03) | [01 §11.3]; §9.5.1 |
| 56 | `hcos_llm_requests_total` | bộ đếm | `outcome` ∈ `ok`, `error`, `timeout`, `blocked` | `svc-cortex` | lời gọi nhà cung cấp LLM (từ P7) | STD-74 |
| 57 | `hcos_ingest_jobs_total` | bộ đếm | `source`, `outcome` ∈ `succeeded`, `failed`, `cancelled` | `svc-ingest` | job đã kết thúc | §5.6 |
| 58 | `hcos_ingest_job_duration_seconds` | histogram `long` | `source` | `svc-ingest` | thời gian một job | P4-OBS-01 |
| 59 | `hcos_ingest_records_total` | bộ đếm | `source`, `outcome` ∈ `stored`, `rejected`, `duplicate` | `svc-ingest` | bản ghi nguồn đã xử lý (`duplicate` là E-ING-006) | §5.6 |
| 60 | `hcos_ingest_source_staleness_ratio` | gauge | `source` | `svc-ingest` | tuổi dữ liệu mới nhất chia chu kỳ kỳ vọng của nguồn | [01 §11.3] |
| 61 | `hcos_ingest_source_last_success_timestamp_seconds` | gauge | `source` | `svc-ingest` | mốc job thành công gần nhất | [01 §11.3] |
| 62 | `hcos_ingest_schema_drift_total` | bộ đếm | `source` | `svc-ingest` | dấu vân tay lược đồ mới của nguồn đã có | §5.6 |
| 63 | `hcos_ingest_license_blocked_total` | bộ đếm | `source` | `svc-ingest` | lần cổng giấy phép chặn (E-ING-003) | STD-44 |
| 64 | `hcos_retention_task_outcomes_total` | bộ đếm | `task`, `outcome` ∈ `ok`, `partial`, `skipped`, `error` | `svc-api`, `svc-ingest` | kết quả mỗi lượt nhiệm vụ quét | §10.5.7 |
| 65 | `hcos_retention_task_duration_seconds` | histogram `long` | `task` | `svc-api`, `svc-ingest` | thời gian một lượt | §10.5.7 |
| 66 | `hcos_retention_deleted_total` | bộ đếm | `task` | `svc-api`, `svc-ingest` | số hàng hoặc mục đã xóa | §10.5.7 |
| 67 | `hcos_retention_last_success_timestamp_seconds` | gauge | `task` | `svc-api`, `svc-ingest` | mốc lượt quét thành công gần nhất | §10.5.7 |
| 68 | `hcos_retention_partial_streak` | gauge | `task` | `svc-api`, `svc-ingest` | số lượt `partial` liên tiếp | §10.5.7 |
| 69 | `hcos_retention_purge_refused_total` | bộ đếm | – | `svc-api`, `svc-sim` | lệnh `purge` bị từ chối | §10.5.3 |
| 70 | `hcos_retention_purge_refused_streak` | gauge | – | `svc-api`, `svc-sim` | số lượt `purge` liên tiếp bị từ chối | §10.5.7 |
| 71 | `hcos_retention_orphan_oldest_age_seconds` | gauge | – | `svc-sim` | tuổi thư mục artifact cũ nhất không có hàng run | §10.5.7 |
| 72 | `hcos_retention_quarantine_entries` | gauge | – | `svc-sim` | số mục ở `_quarantine/` | §10.5.5 |
| 73 | `hcos_retention_quarantine_oldest_age_seconds` | gauge | – | `svc-sim` | tuổi mục cũ nhất ở `_quarantine/` | §10.5.7 |
| 74 | `hcos_disk_used_ratio` | gauge | `volume` | `svc-sim` cho `vol_art`; `svc-api` thay `backup` cho `vol_bak` | tỉ lệ dùng $u$ của hệ thống tệp chứa volume, đo mỗi 60 s | §10.5.4 |
| 75 | `hcos_disk_level` | gauge: 0 bình thường, 1 WARN, 2 STOP, 3 HARD | `volume` | như hàng 74 | mức đĩa; `vol_bak` chỉ có 0 và 1 (§10.2.6 hàng 4) | §10.5.4 |
| 76 | `hcos_backup_up` | gauge 0 hoặc 1 | – | `svc-api` | lượt hỏi `GET /v1/status` gần nhất thành công | §10.2.6 |
| 77 | `hcos_backup_last_full_success_timestamp_seconds` | gauge | – | `svc-api` | mốc bộ sao lưu đầy đủ thành công gần nhất | §10.2.6 hàng 3 |
| 78 | `hcos_backup_last_binlog_copy_timestamp_seconds` | gauge | – | `svc-api` | mốc chép binlog thành công gần nhất | §10.2.6 hàng 3 |
| 79 | `hcos_backup_binlog_lag_seconds` | gauge | – | `svc-api` | thời gian từ lần chép binlog gần nhất | §10.2.6 hàng 3 |
| 80 | `hcos_backup_binlog_max_gap_seconds` | gauge | – | `svc-api` | giá trị `binlog.max_gap_s` (3600) để luật không lặp lại ngưỡng | §10.2.2 |
| 81 | `hcos_backup_verified_sets` | gauge | – | `svc-api` | số bộ đã kiểm đang giữ | §10.2.6 hàng 3 |
| 82 | `hcos_backup_verified_sets_required` | gauge | – | `svc-api` | giá trị `HCOS_RETENTION_BACKUP_MIN_COUNT` (3) | §10.2.6 hàng 3 |
| 83 | `hcos_backup_last_verify_ok` | gauge 0 hoặc 1 | – | `svc-api` | kết quả `verify.json` của bộ gần nhất | §10.2.6 hàng 3 |
| 84 | `hcos_backup_last_set_duration_seconds` | gauge | – | `svc-api` | thời gian dựng bộ gần nhất | §10.2.6 hàng 3 |
| 85 | `hcos_backup_last_set_bytes` | gauge | – | `svc-api` | kích thước bộ gần nhất | §10.2.6 hàng 3 |
| 86 | `hcos_backup_last_drill_timestamp_seconds` | gauge | – | `svc-api` | mốc diễn tập khôi phục thành công gần nhất; 0 nếu chưa ghi nhận (cách ghi: §13.5) | §10.2.6 hàng 1 |
| 87 | `hcos_probe_up` | gauge 0 hoặc 1 | `target` ∈ `redis`, `backup` | `svc-api` | lượt thăm dò gần nhất thành công | §11.5.4 |
| 88 | `hcos_probe_last_success_timestamp_seconds` | gauge | `target` | `svc-api` | mốc thăm dò thành công gần nhất | §11.5.4 |
| 89 | `hcos_probe_duration_seconds` | histogram `io` | `target` | `svc-api` | thời gian một lời thăm dò | §11.5.4 |
| 90 | `hcos_applog_dropped_total` | bộ đếm | `reason` ∈ `queue_full`, `write_failed`, `redactor_error` | `svc-api`, `svc-ingest`, `svc-sim` | dòng không vào `app_logs` | §11.2.5; §11.2.6 |
| 91 | `hcos_applog_queue_entries` | gauge | – | `svc-api`, `svc-ingest`, `svc-sim` | độ sâu hàng đợi ghi `app_logs` | §11.2.6 |
| 92 | `hcos_otel_export_failures_total` | bộ đếm | `signal` | mọi service ứng dụng | lần bộ xuất OTLP báo lỗi (qua móc xử lý lỗi của SDK) | §11.4.2 hàng 6 |

Gauge "gần nhất" của sao lưu (hàng 76 đến 86) và của Redis (hàng 34 đến 37) lấy từ một nơi duy nhất là bộ thăm dò (§11.5.4); gauge của hàng 29 đến 31 tính **lúc cào** bằng một truy vấn có chỉ mục (`ix_outbox_events__published_at_id`) và bộ nhớ đệm 15 s (hằng, **U**), nên không cần vòng thăm dò riêng ở `svc-ingest`.

#### 11.5.3 Cào số liệu

| # | Khóa của `prometheus.yml` | Giá trị khởi điểm | Ghi chú | Nhãn |
|---|---|---|---|---|
| 1 | `global.scrape_interval` | `15s` | khớp §4.11 và `HCOS_API_PROBE_INTERVAL_S`; mặc định chuẩn là 1m | **W** (mặc định chuẩn); **U** (15s) |
| 2 | `global.scrape_timeout` | `10s` | không được lớn hơn chu kỳ cào; mặc định chuẩn là 10s | **W** (ràng buộc và mặc định); **U** (10s) |
| 3 | `global.evaluation_interval` | `15s` | chu kỳ đánh giá luật (§11.6.1); mặc định chuẩn là 1m | **W** (mặc định chuẩn); **U** (15s) |
| 4 | `rule_files` | `/etc/prometheus/rules/*.yaml` | đường dẫn trong container; nguồn `infra/observability/prometheus/rules/` | **U**; VERIFY-BEFORE-USE |
| 5 | `alerting` | không khai báo | không có Alertmanager ở MVP (§11.6.1) | **T** |
| 6 | `scrape_configs[].metrics_path` và `scheme` | `/metrics` và `http` | mạng nội bộ; cổng quản trị không qua JWT (§8.6 hàng 11) | **T** |
| 7 | `scrape_configs[].sample_limit` | 3000 | §11.5.1 hàng 1 của bảng ngân sách | **W** (tên khóa, hành vi); **U** (3000) |
| 8 | `scrape_configs[].honor_labels` | `false` | nhãn `job` và `instance` do Prometheus gắn, mục tiêu không ghi đè | **T** |
| 9 | `storage.tsdb.retention.time` | `15d` | mặc định chuẩn khi không đặt gì; ghi tường minh để thấy trong PR; công thức dung lượng ở §11.7.2 | **W** (khóa, mặc định); **U** (15d làm giá trị chọn) |
| 10 | `storage.tsdb.retention.size` | `2GB` | đơn vị là lũy thừa của 2 (2 GiB); dữ liệu cũ nhất bị xóa trước; WAL và chunk ánh xạ bộ nhớ tính vào trần; lớn hơn tổng ước lượng 1350 MiB ở §11.7.2 | **W** (khóa, đơn vị); **U** (2GB) |

| # | `job_name` | Mục tiêu (`static_configs`) | Từ pha | Ghi chú |
|---|---|---|---|---|
| 1 | `web` | `web:3010` | P1 | cổng quản trị ở listener thứ hai của máy chủ Next.js (móc `instrumentation`, **U**, P1-UI-01) |
| 2 | `ops-console` | `ops-console:3011` | P1 | như hàng 1 |
| 3 | `svc-api` | `svc-api:4010` | P1 | gồm gauge do bộ thăm dò xuất (§11.5.4) |
| 4 | `svc-ingest` | `svc-ingest:4110` | P2 | |
| 5 | `svc-sim` | `svc-sim:5010` | P4 | gom số liệu của worker (bảng dưới) |
| 6 | `svc-cortex` | `svc-cortex:5110` | P7 | hàng này thêm **cùng PR** với service (P7-AI-01); trước đó không có mục tiêu nên không có `up` giả |
| 7 | `otel-collector` | `otel-collector:8888` | P1 | số liệu tự đo của collector; cổng và tên metric **U** theo phiên bản (§11.4.3 hàng 4) |
| 8 | `prometheus` | `localhost:9090` | P1 | Prometheus tự đo |

Cổng của hàng 1 đến 6 là `HCOS_*_MGMT_PORT` (§3); `infra-lint` so khớp tệp cấu hình với giá trị mặc định ở §3 (một nguồn sự thật). Tên `job` bằng tên service để nhãn `job` và trường `service` của log trùng nhau.

| # | Cờ dòng lệnh của `prometheus` | Giá trị khởi điểm | Nhãn |
|---|---|---|---|
| 1 | `--config.file` | `/etc/prometheus/prometheus.yml` | **U** (đường dẫn); mặc định `prometheus.yml` là **W** |
| 2 | `--storage.tsdb.path` | `/prometheus` (khớp `prometheus_data`, §4.6) | **U** (đường dẫn); mặc định `data/` là **W** |
| 3 | lưu giữ | **không** đặt hai cờ `--storage.tsdb.retention.time` và `--storage.tsdb.retention.size`: cả hai đang bị đánh dấu **deprecated** và trỏ sang trường cùng tên trong tệp cấu hình; lưu giữ đặt ở hàng 9 và hàng 10 của bảng khóa `prometheus.yml` ở trên | **W** |
| 4 | `--web.listen-address` | mặc định `0.0.0.0:9090` trong container; Compose chỉ công bố `127.0.0.1:9090` khi hồ sơ bật (§4.5) | **W** |
| 5 | `--web.enable-lifecycle` | không đặt (mặc định tắt); nạp lại cấu hình bằng cách khởi động lại container | **W** |
| 6 | giao diện quản trị | không bật điểm cuối quản trị (xóa chuỗi); khóa cờ chốt ở P1-OBS-01 | **U**; VERIFY-BEFORE-USE |

| # | Tình huống | Quy tắc | Nhãn |
|---|---|---|---|
| 1 | `svc-sim`: số liệu của worker | worker là tiến trình con nên **không** có cổng riêng; mỗi worker giữ số đếm **cộng dồn** cục bộ cho các họ `hcos_sim_*` và gửi bản chụp cho controller mỗi 1 s qua kênh IPC của heartbeat (≤ 16 KiB mỗi thông điệp, hàng đợi có chặn; đầy thì bỏ bản chụp cũ). Controller giữ tổng theo worker (định danh nội bộ, **không** là nhãn), khi worker chết cộng giá trị cuối vào phần tồn của bộ đếm để chuỗi tổng không giảm; `/metrics` do một bộ gom tùy biến (custom collector) công khai của thư viện Python trả về | **U**; VERIFY-BEFORE-USE |
| 2 | `svc-sim`: không dùng thư mục đa tiến trình | không đặt thư mục dùng chung giữa tiến trình (gánh nặng dọn tệp, hỏng khi root FS chỉ-đọc, §4.9); phương án đó chỉ là dự phòng (§13.5) | **U**; VERIFY-BEFORE-USE |
| 3 | `web`, `ops-console` | metric chỉ phía **máy chủ** Next.js; không có metric từ trình duyệt (§11.1.1 hàng 9) | **T** |
| 4 | Cổng quản trị đứng yên | nghe ngay khi tiến trình khởi động, trước khi nhận kết nối chính, để `up` phản ánh tiến trình sống chứ không phải sẵn sàng; `hcos_ready` mới nói sẵn sàng | **T** |
| 5 | Cào không được làm chậm nghiệp vụ | `/metrics` chỉ đọc bộ nhớ (không truy vấn CSDL); ngoại lệ có tên: gauge outbox lúc cào (§11.5.2, bộ nhớ đệm 15 s) | **T** |
| 6 | Chuỗi bị xóa khi service chết | Prometheus đánh dấu chuỗi cũ theo cơ chế đánh dấu cũ của nó; luật không được phụ thuộc vào chuỗi còn tồn tại sau khi mục tiêu chết (dùng `up`) | **U**; VERIFY-BEFORE-USE |

#### 11.5.4 Thăm dò hạ tầng của `svc-api` và trạng thái sao lưu

`svc-api` là service duy nhất đứng trên cả `net_back` và `net_data` và có tài khoản Redis đọc được stream (§7.3), nên **thăm dò thay** cho các thành phần không có bộ xuất chuẩn. Thăm dò là **một tác vụ nền** `job.probe` (một vết gốc mỗi lượt, §11.3 hàng 10); nó **không** nằm trên đường xử lý yêu cầu và không làm `readyz` đỏ.

| # | Hạng mục | Giá trị khởi điểm | Nhãn |
|---|---|---|---|
| 1 | Chu kỳ | `HCOS_API_PROBE_INTERVAL_S` = 15 | **U**; VERIFY-BEFORE-USE |
| 2 | Hạn mỗi lời thăm dò | `HCOS_API_PROBE_TIMEOUT_MS` = 1000; các lời thăm dò của một lượt chạy **song song**, mỗi đích một nhóm | **U**; VERIFY-BEFORE-USE |
| 3 | Thất bại | `hcos_probe_up{target}` = 0; **giữ** giá trị cũ của gauge; `hcos_probe_last_success_timestamp_seconds` đứng yên nên luật `HcosProbeStale` bắt (§11.6.2); không ghi log ở mức `error` (chỉ `warn` một lần mỗi phút) | **U**; VERIFY-BEFORE-USE |
| 4 | Một bản `svc-api` | mỗi bản `svc-api` tự thăm dò và xuất; khi chạy nhiều bản, Prometheus thấy nhiều chuỗi cùng nhãn khác `instance`; bảng điều khiển dùng `max by` trên các chuỗi này | **T** |
| 5 | Quyền | tài khoản Redis `api` có `+info` (§7.3) và `+@stream` (`XLEN`, `XINFO`); tài khoản `probe` chỉ `PING` và **không** dùng ở đây | **T** |

| # | Đích | Lệnh hoặc yêu cầu | Metric tạo ra |
|---|---|---|---|
| 1 | Redis, bộ nhớ | `INFO memory`: trường `used_memory` và `maxmemory` | hàng 34 đến 36 của §11.5.2 |
| 2 | Redis, đĩa | `INFO persistence`: trường `aof_current_size` | hàng 37 |
| 3 | Redis, độ dài stream | `XLEN` trên mười khóa (năm stream, năm DLQ) | hàng 26 |
| 4 | Redis, nhóm | `XINFO GROUPS` trên năm stream: mỗi nhóm lấy `lag` và `pending`; `lag` rỗng ⇒ bỏ giá trị lượt đó | hàng 27, 28 |
| 5 | Sao lưu | `GET` tới `HCOS_API_BACKUP_STATUS_URL` + `/v1/status`; trống ⇒ không hỏi (§3.5) | hàng 74 (nhãn `vol_bak`), 75, 76 đến 86 |

Tên trường của `INFO` là **U** (kiểm ở P1-OBS-01 trên phiên bản Redis đã pin). Hợp đồng của điểm cuối trạng thái `backup` (chỉ-đọc, không bí mật, không đường dẫn tệp):

| # | Trường JSON | Kiểu | Metric | Ghi chú |
|---|---|---|---|---|
| 1 | `schema_version` | số nguyên, 1 | – | khác 1 ⇒ `svc-api` coi như `hcos_backup_up` = 0 và ghi `warn` |
| 2 | `now` | thời điểm Unix (giây) | `hcos_backup_binlog_lag_seconds` (tính cùng `last_binlog_copy_at`) | dùng giờ của `backup` để tránh lệch đồng hồ |
| 3 | `last_full_success_at` | thời điểm Unix hoặc 0 | hàng 77 | 0 ⇒ chưa có bộ nào |
| 4 | `last_binlog_copy_at` | thời điểm Unix hoặc 0 | hàng 78 | |
| 5 | `binlog_max_gap_s` | số nguyên | hàng 80 | giá trị cấu hình `binlog.max_gap_s` |
| 6 | `verified_sets` | số nguyên | hàng 81 | |
| 7 | `verified_sets_required` | số nguyên | hàng 82 | |
| 8 | `last_verify_ok` | `true`, `false` hoặc `null` | hàng 83 | `null` (chưa có) ⇒ không phát giá trị |
| 9 | `last_set_duration_s`, `last_set_bytes` | số | hàng 84, 85 | |
| 10 | `disk_used_ratio` | số trong [0, 1] | hàng 74 (`vol_bak`) | do `backup` đo mỗi 60 s (§10.5.4) |
| 11 | `last_drill_at` | thời điểm Unix hoặc 0 | hàng 86 | cách ghi nhận: §13.5 |

Hợp đồng này là **tạm thời** (**U**): `backup` chỉ có mạng `net_data`, Prometheus không với tới; thăm dò qua `svc-api` tránh thêm mạng, thêm bộ xuất hoặc thêm khóa Redis. Các phương án khác (mạng riêng cho Prometheus, bộ xuất, khóa trạng thái ở Redis) ghi ở §13.5. Đĩa của `mysql_data` và `mongo_data` **không** có bộ đo riêng ở MVP: trên một máy chủ, các volume được đặt tên dùng chung hệ thống tệp của thư mục dữ liệu Docker nên `hcos_disk_used_ratio{volume="vol_art"}` đại diện cho chúng **với giả định** `HCOS_SIM_ARTIFACT_ROOT` nằm trên cùng hệ thống tệp (sổ vận hành [13] có bước kiểm bằng lệnh `df`); đĩa của Redis có thêm hàng 37 (§13.5).

### 11.6 Cảnh báo và bảng điều khiển

#### 11.6.1 Cách đánh giá và kênh báo

| # | Hạng mục | Quyết định | Nhãn |
|---|---|---|---|
| 1 | Nơi đánh giá | **Prometheus** là nơi đánh giá duy nhất; luật nằm ở `infra/observability/prometheus/rules/`, mỗi miền một tệp: `platform.yaml`, `api.yaml`, `security.yaml`, `bus.yaml`, `sim.yaml`, `ingest.yaml`, `data.yaml`, `backup.yaml`, `obs.yaml` | **T** |
| 2 | Nhãn bắt buộc của luật | `severity` ∈ `warning`, `critical`; `domain` ∈ `platform`, `api`, `security`, `bus`, `sim`, `ingest`, `data`, `backup`, `obs` | **T** |
| 3 | Ý nghĩa mức | `critical`: dữ liệu hoặc khả năng khôi phục đang bị đe dọa, hoặc service không chạy (người vận hành xử lý trong ngày); `warning`: suy giảm hoặc chỉ báo bảo mật cần xem trong tuần; MVP **không** có trực 24 giờ | **U**; VERIFY-BEFORE-USE |
| 4 | Chú thích bắt buộc | `summary` (một câu), `runbook` (khóa = tên cảnh báo, trỏ mục tương ứng trong sổ vận hành [13]), `threshold_source` (mục của tài liệu này nêu ngưỡng) | **T** |
| 5 | Chống nhiễu | cảnh báo về **trạng thái** có `for` từ 2 phút; cảnh báo về **sự kiện** dùng `increase` trên cửa sổ và `for` bằng 0 | **T** |
| 6 | Chuỗi vắng | luật viết để **không** bắn khi chuỗi vắng (hồ sơ `backup` tắt, `svc-cortex` chưa có): so sánh trên chuỗi không tồn tại cho kết quả rỗng; không dùng `absent` trừ khi nêu rõ | **T** |
| 7 | Kênh báo ra ngoài | **không có Alertmanager** ở MVP: người vận hành xem trang cảnh báo của Prometheus (`127.0.0.1:9090`) và chuỗi cảnh báo `ALERTS` do Prometheus tự tạo ở bảng điều khiển Grafana (§11.6.3 hàng 1); sổ vận hành [13] ghi lịch kiểm tra tay mỗi ngày làm việc | **U**; VERIFY-BEFORE-USE (tên chuỗi `ALERTS`) |
| 8 | Đường nâng cấp | Alertmanager với webhook hoặc điểm liên lạc của Grafana; cần ADR và một khóa bí mật mới cho đích nhận (§13.5) | **U**; VERIFY-BEFORE-USE |
| 9 | Khác kênh `hcos:bus:ops` | `hcos:bus:ops` cùng nhóm `ops-alerts` (§7.5) là kênh **sự kiện vận hành của ứng dụng**, hiển thị ở API-OPS-01 và API-OPS-02; sự kiện ở đó thuộc [01 §7], mục này **không** thêm sự kiện; luật ở §11.6.2 **không** đẩy vào kênh đó (hai nguồn cho một cảnh báo dễ lệch) | **T** |
| 10 | Tắt một luật | sửa tệp luật bằng PR; không có "tắt tiếng" tạm (cần Alertmanager) | **T** |
| 11 | Đổi tên luật | tên luật là khóa của `runbook`; đổi tên phải đổi cả sổ vận hành [13] cùng PR | **T** |

#### 11.6.2 Cảnh báo tối thiểu

Biểu thức là **khởi điểm** (**U**; VERIFY-BEFORE-USE) viết theo cú pháp PromQL; số trong ngoặc ở cột nguồn là ngưỡng do mục đó định. Tên luật theo dạng `Hcos<ChủĐề>`; [13] cấp ID ALR và có thể đổi tên (§11.6.1 hàng 11).

| # | Luật | Biểu thức khởi điểm | `for` | Mức | Miền | Nguồn ngưỡng |
|---|---|---|---|---|---|---|
| 1 | `HcosTargetDown` | `up == 0` | 2m | critical | platform | §4.8; §11.4.5 hàng 1 |
| 2 | `HcosRestartLoop` | `changes(process_start_time_seconds[5m]) > 3` | 0m | critical | platform | §4.8 (quá 3 lần khởi động trong 5 phút) |
| 3 | `HcosNotReady` | `hcos_ready == 0` | 5m | warning | platform | §4.8 |
| 4 | `HcosHttp5xxRatio` | `sum by (job) (rate(hcos_http_requests_total{status_class="5xx"}[5m])) / sum by (job) (rate(hcos_http_requests_total[5m])) > 0.05` | 10m | warning | api | 5 % (**U**; đo ở BM-API-01) |
| 5 | `HcosHttpLatencyP95` | `histogram_quantile(0.95, sum by (job, le) (rate(hcos_http_request_duration_seconds_bucket[5m]))) > 1` | 10m | warning | api | 1 s (**U**; đo ở BM-API-01) |
| 6 | `HcosInternalError` | `increase(hcos_errors_total{error_code="INTERNAL"}[5m]) > 0` | 0m | warning | api | §9.1.1 hàng 12: mỗi `INTERNAL` là một khuyết tật |
| 7 | `HcosDependencyUnavailable` | `sum by (job) (increase(hcos_errors_total{error_code="E-API-008"}[5m])) > 5` | 5m | warning | api | E-API-008 (5 lần, **U**) |
| 8 | `HcosRateLimited` | `sum by (layer) (rate(hcos_rate_limit_rejections_total[5m])) > 1` | 10m | warning | security | §9.2.1 (1 lần mỗi giây, **U**) |
| 9 | `HcosBreakerOpen` | `hcos_breaker_state == 2` | 2m | warning | platform | §9.5.1 |
| 10 | `HcosDbPoolSaturated` | `hcos_db_pool_in_use_connections / hcos_db_pool_size_connections > 0.9` | 5m | warning | platform | §3 (90 %, **U**) |
| 11 | `HcosWsRejectedCapacity` | `increase(hcos_ws_handshake_rejections_total{reason="capacity"}[5m]) > 0` | 0m | warning | api | §7.10 |
| 12 | `HcosRefreshReuse` | `increase(hcos_auth_events_total{event="refresh_reuse"}[10m]) > 0` | 0m | warning | security | §8.2 (E-AUTH-004) |
| 13 | `HcosRevocationSkipped` | `increase(hcos_auth_events_total{event="revocation_check_skipped"}[5m]) > 0` | 0m | warning | security | §8.2 |
| 14 | `HcosLoginFailBurst` | `sum(increase(hcos_auth_events_total{event="login_failed"}[5m])) > 50` | 0m | warning | security | §8.5 (50 lần, **U**) |
| 15 | `HcosDlqLong` | `hcos_bus_stream_length_entries{stream=~"hcos:dlq:.*"} > 1000` | 5m | warning | bus | §7.4; §7.13 hàng 5 (1000) |
| 16 | `HcosConsumerLag` | `hcos_bus_consumer_lag_entries > 1000` | 10m | warning | bus | §7.13 hàng 4 (1000, **U**) |
| 17 | `HcosOutboxStuck` | `hcos_outbox_stuck_entries > 0` | 5m | critical | bus | §7.8 hàng 6 (quá 20 lần thử) |
| 18 | `HcosOutboxLagging` | `hcos_outbox_oldest_age_seconds > 300` | 5m | warning | bus | 300 s (**U**) |
| 19 | `HcosClockSkew` | `increase(hcos_bus_clock_skew_total[10m]) > 0` | 0m | warning | platform | §7.13 hàng 8 (lệch quá 5 s) |
| 20 | `HcosRedisMemoryHigh` | `hcos_redis_memory_used_ratio > 0.8` | 5m | warning | bus | §7.4 (vượt 80 % `maxmemory`) |
| 21 | `HcosRedisMemoryFull` | `hcos_redis_memory_used_ratio > 0.95` | 2m | critical | bus | §7.13 hàng 2 (95 %, **U**; sát trần `noeviction`) |
| 22 | `HcosRedisAofLarge` | `hcos_redis_aof_size_bytes > 536870912` | 10m | warning | data | 512 MiB (**U**; đĩa của `redis_data`) |
| 23 | `HcosRunFailed` | `increase(hcos_sim_run_outcomes_total{outcome="failed"}[15m]) > 0` | 0m | warning | sim | [01 §8.1] |
| 24 | `HcosWorkerLost` | `increase(hcos_sim_worker_lost_total[10m]) > 0` | 0m | warning | sim | E-SIM-013 |
| 25 | `HcosSimDegraded` | `sum(hcos_sim_degraded_runs) > 0` | 2m | warning | sim | [01 §11.3]; §7.11 |
| 26 | `HcosValidationBurst` | `sum(increase(hcos_validation_violations_total[15m])) > 10` | 0m | warning | sim | §9.1.4 (10 lần, **U**) |
| 27 | `HcosCortexFallback` | `sum(rate(hcos_cortex_fallback_total[5m])) > 0.05` | 10m | warning | sim | [01 §11.3] (từ P7; 0.05 mỗi giây, **U**) |
| 28 | `HcosIngestStale` | `hcos_ingest_source_staleness_ratio > 3` | 10m | warning | ingest | [01 §11.3] (độ cũ gấp 3 chu kỳ) |
| 29 | `HcosIngestJobFailed` | `sum by (source) (increase(hcos_ingest_jobs_total{outcome="failed"}[1h])) > 3` | 0m | warning | ingest | 3 job mỗi giờ (**U**) |
| 30 | `HcosSchemaDrift` | `increase(hcos_ingest_schema_drift_total[1h]) > 0` | 0m | warning | ingest | §5.6 |
| 31 | `HcosRetentionStale` | `time() - hcos_retention_last_success_timestamp_seconds > 43200` | 0m | warning | data | §10.5.7 (12 giờ = 43200 s, **C**) |
| 32 | `HcosRetentionPartial` | `hcos_retention_partial_streak >= 3` | 0m | warning | data | §10.5.7 |
| 33 | `HcosPurgeRefused` | `hcos_retention_purge_refused_streak >= 3` | 0m | warning | data | §10.5.7 |
| 34 | `HcosQuarantineOld` | `hcos_retention_quarantine_oldest_age_seconds > 604800` | 0m | warning | data | §10.5.7 (7 ngày = 604800 s, **C**) |
| 35 | `HcosDiskWarn` | `hcos_disk_level == 1` | 5m | warning | data | §10.5.4 mức WARN; §10.2.6 hàng 4 (`vol_bak`) |
| 36 | `HcosDiskStop` | `hcos_disk_level == 2` | 2m | critical | data | §10.5.4 mức STOP |
| 37 | `HcosDiskHard` | `hcos_disk_level >= 3` | 0m | critical | data | §10.5.4 mức HARD |
| 38 | `HcosProbeStale` | `time() - hcos_probe_last_success_timestamp_seconds > 60` | 0m | warning | obs | §11.5.4 (4 chu kỳ thăm dò, **C**) |
| 39 | `HcosBackupStatusDown` | `hcos_backup_up == 0` | 5m | critical | backup | §10.2.6 |
| 40 | `HcosBackupFullOverdue` | `time() - hcos_backup_last_full_success_timestamp_seconds > 129600` | 0m | critical | backup | §10.2.6 hàng 4 (36 giờ = 129600 s, **C**) |
| 41 | `HcosBackupBinlogGap` | `hcos_backup_binlog_lag_seconds > hcos_backup_binlog_max_gap_seconds` | 0m | warning | backup | §10.2.6 (`binlog.max_gap_s`) |
| 42 | `HcosBackupVerifyFailed` | `hcos_backup_last_verify_ok == 0` | 0m | critical | backup | §10.2.6 |
| 43 | `HcosBackupSetsLow` | `hcos_backup_verified_sets < hcos_backup_verified_sets_required` | 0m | warning | backup | §10.2.6 (`HCOS_RETENTION_BACKUP_MIN_COUNT`) |
| 44 | `HcosBackupDrillOverdue` | `time() - hcos_backup_last_drill_timestamp_seconds > 3024000` | 0m | warning | backup | §10.2.6 (35 ngày = 3024000 s, **C**) |
| 45 | `HcosAppLogDropped` | `increase(hcos_applog_dropped_total[10m]) > 0` | 0m | warning | obs | §11.2.6 |
| 46 | `HcosOtelExportFailing` | `increase(hcos_otel_export_failures_total[15m]) > 20` | 0m | warning | obs | §11.4.5 hàng 1 (20 lần, **U**) |
| 47 | `HcosCollectorRefusing` | số mẫu bị bộ nhận của collector từ chối tăng trong 10 phút; tên metric đúng theo phiên bản collector, chốt ở P1-OBS-01 | 0m | warning | obs | §11.4.5 hàng 2 |
| 48 | `HcosCardinalityHigh` | `scrape_samples_post_metric_relabeling > 2400` | 15m | warning | obs | §11.5.1 (80 % của 3000, **C**) |

Ba lưu ý. (1) Luật 35 áp **cả** `vol_art` và `vol_bak`; với `vol_art` nó đồng thời là cảnh báo đĩa của `mysql_data` và `mongo_data` trên một máy chủ (giả định ở §11.5.4). (2) Luật 41 và 43 đọc ngưỡng từ chính gauge nên không lặp lại `binlog.max_gap_s` hay `HCOS_RETENTION_BACKUP_MIN_COUNT` trong tệp luật. (3) Số hàng hiện có (48) là **C** (đếm bằng công cụ kiểm ở §11.8 hàng 11); thêm luật phải thêm hàng trước.

#### 11.6.3 Bảng điều khiển Grafana

Mỗi bảng điều khiển là một tệp JSON trong `infra/observability/grafana/dashboards/`, **chỉ dùng** tên metric ở §11.5.2 (ca kiểm §11.8 hàng 12), nguồn dữ liệu duy nhất là Prometheus.

| # | Tệp và `uid` | Bảng chính | Nguồn |
|---|---|---|---|
| 1 | `hcos-overview` | `up` theo `job`; `hcos_ready`; số lần khởi động lại (`changes` của `process_start_time_seconds`); tỉ lệ 5xx và p95 theo `job`; danh sách cảnh báo đang bắn (`ALERTS` với `alertstate="firing"`); `hcos_build_info` | §11.6.2 hàng 1 đến 5 |
| 2 | `hcos-api` | RED theo route (lấy `topk(10, …)` để tránh quá nhiều chuỗi); `hcos_errors_total` theo `error_code`; `hcos_rate_limit_rejections_total` theo `layer`; `hcos_auth_events_total`; `hcos_ws_connections`; `hcos_breaker_state`; chờ băm Argon2; bể kết nối CSDL | §11.5.2 hàng 3 đến 19 |
| 3 | `hcos-bus` | độ dài stream và DLQ; `lag` và `pending` theo nhóm; giao lại; độ trễ sự kiện theo phân vị; outbox (đang chờ, tuổi cũ nhất, kẹt); lệch đồng hồ; bộ nhớ và AOF của Redis | §11.5.2 hàng 20 đến 37 |
| 4 | `hcos-sim` | run theo trạng thái và kết cục; thời gian pha và module; hệ số thời gian thực; checkpoint (thời gian, byte, số lần khôi phục); chia đôi Δt; vi phạm bất biến theo mã; worker (số lượng, RSS lớn nhất, mất); hàng đợi sự kiện; spool; run `degraded` | §11.5.2 hàng 38 đến 53 |
| 5 | `hcos-ingest` | job theo kết cục và thời gian; bản ghi theo kết cục; độ cũ theo nguồn; lệch lược đồ; chặn giấy phép | §11.5.2 hàng 57 đến 63 |
| 6 | `hcos-data` | lượt quét lưu giữ (kết cục, thời gian, tuổi lượt thành công, chuỗi `partial`, kho cách ly, mồ côi); mức đĩa `vol_art`, `vol_bak`; trạng thái sao lưu (tuổi bộ đầy đủ, độ trễ binlog, số bộ đã kiểm, kết quả kiểm, tuổi diễn tập, kích thước và thời gian bộ gần nhất) | §11.5.2 hàng 64 đến 86 |
| 7 | `hcos-obs` | collector (nhận, từ chối, xuất; tên theo phiên bản); lỗi xuất OTLP; `app_logs` bị bỏ và độ sâu hàng đợi; thăm dò (`hcos_probe_*`); số chuỗi mỗi `job` so với 3000; số liệu tự đo của Prometheus | §11.5.2 hàng 87 đến 92 |
| 8 | `hcos-cortex` | thời gian quyết định; lý do dự phòng; lời gọi LLM theo kết cục (từ P7) | §11.5.2 hàng 54 đến 56 |

Quy tắc chung: múi giờ hiển thị UTC; làm mới 30 s; khoảng thời gian mặc định 6 giờ; biến bảng điều khiển `job` lấy từ nhãn, **không** có biến `run_id` hay `user_id` (nhãn bị cấm không tồn tại). Bảng điều khiển không chứa thông tin bí mật và không có liên kết ra ngoài.

#### 11.6.4 Tệp cấu hình và cấp phát

| # | Tệp (dưới `infra/observability/`) | Nội dung | Gắn vào | Nhãn |
|---|---|---|---|---|
| 1 | `otel/collector.yaml` | bộ nhận, bộ xử lý, bộ xuất và hai đường `traces`, `logs` theo §11.4.3, §11.4.4 | `otel-collector`, chỉ-đọc | **U**; VERIFY-BEFORE-USE (cú pháp theo bản chọn) |
| 2 | `prometheus/prometheus.yml` | §11.5.3 | `prometheus`, chỉ-đọc | **U**; VERIFY-BEFORE-USE |
| 3 | `prometheus/rules/<miền>.yaml` | chín tệp ở §11.6.1 hàng 1; luật ở §11.6.2 | `prometheus`, chỉ-đọc | **U**; VERIFY-BEFORE-USE |
| 4 | `grafana/provisioning/datasources/prometheus.yaml` | một nguồn dữ liệu: tên `Prometheus`, `uid` `hcos-prometheus`, loại `prometheus`, truy cập `proxy`, địa chỉ `http://prometheus:9090`, mặc định, không cho sửa trên giao diện | `grafana`, chỉ-đọc | **U**; VERIFY-BEFORE-USE |
| 5 | `grafana/provisioning/dashboards/hcos.yaml` | nhà cung cấp loại tệp: thư mục `HCOS`, không cho xóa, **không** cho sửa trên giao diện (`allowUiUpdates` false), đường dẫn tới thư mục JSON | `grafana`, chỉ-đọc | **U**; VERIFY-BEFORE-USE |
| 6 | `grafana/dashboards/<uid>.json` | tám bảng điều khiển ở §11.6.3 | `grafana`, chỉ-đọc | **U**; VERIFY-BEFORE-USE |

Bí mật: mật khẩu quản trị Grafana ở tệp bí mật `grafana_admin_password` (§3.12); truy cập ẩn danh **tắt**; Grafana chỉ công bố `127.0.0.1:3003` khi hồ sơ bật (§4.5). Mọi tệp ở bảng trên nằm trong `configs` chỉ-đọc của §4.6 (hàng "cấu hình quan sát"), nên đổi cấu hình = PR rồi khởi động lại container.

### 11.7 Chi phí, giới hạn và việc phải làm ở P1-OBS-01

Mục này tính tài nguyên mà quan sát tiêu thụ để người vận hành và [13] có ngân sách, rồi liệt kê việc P1-OBS-01 phải làm để biến các giá trị **U** của §11 thành giá trị đã đo. Mọi con số dưới đây là **C**: phép tính từ giả định ở §11.7.1, trong đó giả định là **U**. Đo thật ở P1-OBS-01 rồi thay vào bảng; công thức giữ nguyên.

#### 11.7.1 Giả định

| # | Giả định | Giá trị khởi điểm | Nhãn |
|---|---|---|---|
| 1 | Container chạy liên tục khi bật mọi hồ sơ | 14: `web`, `ops-console`, `svc-api`, `svc-ingest`, `svc-sim`, `svc-cortex`, `mysql`, `mongo`, `redis`, `otel-collector`, `prometheus`, `grafana`, `edge`, `backup` (đếm ở bảng §4.3; job một lần không tính) | **C** |
| 2 | Cỡ một dòng log trên `stdout` | 400 byte | **U**; VERIFY-BEFORE-USE |
| 3 | Cỡ một bản ghi log trong `logs.jsonl` | 600 byte | **U**; VERIFY-BEFORE-USE |
| 4 | Cỡ một tài liệu `app_logs` | 600 byte | **U**; VERIFY-BEFORE-USE |
| 5 | Tỉ lệ dòng `warn` và `error` trong mọi dòng log | 2 % | **U**; VERIFY-BEFORE-USE |
| 6 | Tốc độ dòng log toàn hệ thống ở mức `info` | nhẹ 1, vừa 5, nặng 30 dòng mỗi giây | **U**; VERIFY-BEFORE-USE |
| 7 | Span mỗi vết và cỡ một span trong `traces.jsonl` | 8 span, 450 byte ⇒ 3600 byte mỗi vết | **U**; VERIFY-BEFORE-USE |
| 8 | Tốc độ vết mới | nhẹ 2, vừa 10, nặng 50 vết mỗi giây (50 là `expected_new_traces_per_sec` ở §11.4.3) | **U**; VERIFY-BEFORE-USE |
| 9 | Tỉ lệ vết được giữ sau lấy mẫu đuôi | 11 %: 10 % ngẫu nhiên cộng khoảng 1 % vết lỗi hoặc chậm; vết `run` và `job` ít nên bỏ qua | **U**; VERIFY-BEFORE-USE |
| 10 | Số cặp (`method`, `route`) mỗi service | `svc-api` 62; `svc-ingest` 8; `svc-sim` 8; `svc-cortex` 6; `web` 15; `ops-console` 15; tổng 114, không vượt 120 giá trị cho phép của nhãn `route` (§11.5.1) | **U** (từng số); **C** (tổng) |
| 11 | Số nguồn dữ liệu và số nhiệm vụ quét | 20 nguồn (`source`); `svc-api` 10 nhiệm vụ, `svc-ingest` 6 nhiệm vụ (§10.5.2); hai tên `consumed` và `outbox` dùng chung nên nhãn `task` có 14 giá trị, không vượt 20 | **C** (đếm bảng §10.5.2) |
| 12 | Chuỗi mỗi histogram theo bộ cạnh | `http`, `step`, `io` mỗi nhãn-tổ-hợp 14 chuỗi (11 cạnh, `+Inf`, tổng, số lần); `long` 15; `rtf` 16; `lag` 13 | **C** (từ bảng cạnh §11.5.1) |

#### 11.7.2 Đĩa, bộ nhớ và băng thông

| # | Hạng mục | Công thức | Kết quả | Nhãn |
|---|---|---|---|---|
| 1 | Log container (`json-file`) | 14 container × 5 tệp × 10 MiB (§4.9 hàng 11) | 700 MiB | **C** |
| 2 | `otel_data` | 2 loại tệp × (10 bản cũ + 1 tệp hiện hành) × 50 MiB (§11.4.4 hàng 6) | 1100 MiB | **C** |
| 3 | `prometheus_data`: khối dữ liệu | 5861 chuỗi (tổng trần ở §11.5.1) × (86400 ÷ 15) mẫu mỗi chuỗi mỗi ngày × 15 ngày × 2 byte; 2 byte là đầu trên của "trung bình 1 đến 2 byte mỗi mẫu" (**W**, §11.1.4 hàng 5) | 966 MiB; ở đầu dưới 1 byte là 483 MiB | **C**; đầu vào **W**, **U** |
| 4 | `prometheus_data`: WAL | Prometheus giữ ít nhất ba đoạn WAL, mỗi đoạn 128 MB (**W**); chặn trên 3 × 128 MiB | 384 MiB | **C** (từ **W**) |
| 5 | `prometheus_data` tổng | 966 + 384; trần cấu hình `storage.tsdb.retention.size` là 2 GiB (§11.5.3 hàng 10), WAL và chunk ánh xạ bộ nhớ tính vào trần (**W**) | 1350 MiB; trần lớn gấp 1,52 lần | **C** |
| 6 | `grafana_data` | cơ sở dữ liệu cục bộ của Grafana, chỉ lưu tài khoản và trạng thái giao diện (bảng điều khiển nằm ở tệp) | ≤ 100 MiB | **U**; VERIFY-BEFORE-USE |
| 7 | `app_logs` ở Mongo | tốc độ log × 2 % × 600 byte × 86400 giây × 14 ngày (§6.4) | nhẹ 14 MiB; vừa 69 MiB; nặng 415 MiB | **C**; đầu vào **U** |
| 8 | Tổng ở tải vừa | 700 + 1100 + 1350 + 100 + 69 | 3319 MiB, tức 3,24 GiB | **C** |
| 9 | RAM tối đa của ba service quan sát | 256 (`otel-collector`) + 512 (`prometheus`) + 256 (`grafana`) (§4.10) | 1024 MiB | **C** |
| 10 | Bộ đệm lấy mẫu đuôi | 50 vết mới mỗi giây × `decision_wait` 10 s = 500 vết, so với `num_traces` 5000 (dư tải gấp 10 lần); mỗi vết đệm khoảng 8 KiB (**U**) | khoảng 4 MiB | **C**; đầu vào **U** |
| 11 | Thân phản hồi `/metrics` của `svc-api` | 1892 chuỗi (trần lý thuyết, §11.5.1) × 110 byte mỗi dòng (**U**) | khoảng 203 KiB mỗi lần cào; khoảng 13,9 kB mỗi giây ở chu kỳ 15 s | **C**; đầu vào **U** |

Hàng 8 so với ngưỡng đĩa ở §10.5.4: quan sát chiếm vài GiB trên cùng hệ thống tệp với dữ liệu; sổ vận hành [13] phải ghi số này khi tính dung lượng máy chủ tham chiếu (P0-DEV-02).

#### 11.7.3 Ngày giữ thực tế của `otel_data`

Một tệp có hai giới hạn: tuổi (`max_days` = 7) và dung lượng (550 MiB mỗi loại, §11.4.4 hàng 6); giới hạn nào chạm trước thì quyết định. Ngày giữ thực tế là $\min\!\left(7,\; \dfrac{550\ \text{MiB}}{\text{khối lượng mỗi ngày}}\right)$.

| # | Tín hiệu | Tải | Khối lượng mỗi ngày | Ngày giữ thực tế | Nhãn |
|---|---|---|---|---|---|
| 1 | log | nhẹ, 1 dòng mỗi giây | 49,4 MiB | 7 (giới hạn tuổi) | **C** |
| 2 | log | vừa, 5 dòng mỗi giây | 247 MiB | 2,2 ngày (khoảng 53 giờ) | **C** |
| 3 | log | nặng, 30 dòng mỗi giây | 1483 MiB | 0,37 ngày (khoảng 9 giờ) | **C** |
| 4 | vết | nhẹ, 2 vết mới mỗi giây | 65,3 MiB | 7 (giới hạn tuổi) | **C** |
| 5 | vết | vừa, 10 vết mới mỗi giây | 326 MiB | 1,7 ngày (khoảng 41 giờ) | **C** |
| 6 | vết | nặng, 50 vết mới mỗi giây | 1632 MiB | 0,34 ngày (khoảng 8 giờ) | **C** |

Trên 1,6 dòng log mỗi giây hoặc 2,4 vết mới mỗi giây, trần dung lượng thay giới hạn tuổi quyết định (**C**: 550 MiB ÷ (7 ngày × 600 byte) và 550 MiB ÷ (7 ngày × 3600 byte × 11 %)). Vì vậy `otel_data` là **vòng đệm chẩn đoán gần đây**, không phải nơi lưu trữ: log cần giữ lâu nằm ở `app_logs` (14 ngày, chỉ `warn` và `error`) và `audit_log` (§10.5); vết cần giữ lâu **không** có chỗ ở MVP (trình xem vết là điểm mở ở §13.5).

#### 11.7.4 Ngân sách chi phí chạy và đòn bẩy giảm chi phí

| # | Chỉ số | Ngưỡng khởi điểm | Cách đo | Nhãn |
|---|---|---|---|---|
| 1 | p95 độ trễ HTTP khi bật so với khi tắt (`HCOS_OTEL_ENABLED`) ở cùng tải BM-API-01 | tỉ số ≤ 1,05 | ca kiểm §11.8 hàng 15 | **U**; VERIFY-BEFORE-USE |
| 2 | CPU của mỗi service ứng dụng | tăng ≤ 10 % | như hàng 1 | **U**; VERIFY-BEFORE-USE |
| 3 | RSS của mỗi service ứng dụng | tăng ≤ 64 MiB | như hàng 1 | **U**; VERIFY-BEFORE-USE |
| 4 | Thời gian một lần cào `/metrics` ở trần chuỗi | p95 ≤ 200 ms | `scrape_duration_seconds` | **U**; VERIFY-BEFORE-USE |
| 5 | CPU của `otel-collector` ở 50 vết mới mỗi giây | ≤ 0,5 lõi (trần Compose, §4.10) | số liệu tự đo của collector hoặc thống kê container | **U**; VERIFY-BEFORE-USE |
| 6 | Thời gian một vòng thăm dò (`job.probe`) | ≤ 1 s (`HCOS_API_PROBE_TIMEOUT_MS`) | `hcos_probe_duration_seconds` | **U**; VERIFY-BEFORE-USE |

Khi một chỉ số vượt ngưỡng, dùng đòn bẩy theo **thứ tự** dưới đây; mỗi lần đổi là một PR kèm số đo trước và sau.

| # | Đòn bẩy | Tác dụng | Giá phải trả |
|---|---|---|---|
| 1 | Bật nén `zstd` của bộ xuất tệp (chỉ hỗ trợ `zstd`, **W**) sau khi đo tỉ lệ nén thật | kéo dài ngày giữ ở cùng trần | đọc tệp cần giải nén; CPU của collector tăng |
| 2 | Tăng `max_megabytes` hoặc `max_backups` (§11.4.4 hàng 3) | kéo dài ngày giữ; trần mới là (`max_backups` + 1) × `max_megabytes` × 2 | tốn đĩa; phải kiểm lại §11.7.2 hàng 8 và ngưỡng đĩa §10.5.4 |
| 3 | Siết bộ lọc của collector (bỏ thêm span hoặc bản ghi ồn) | giảm khối lượng cả log lẫn vết | mất chi tiết của phần bị bỏ |
| 4 | Giảm `sampling_percentage` của chính sách `sample_rest` (10 xuống 5) | giảm khối lượng vết bình thường; vết lỗi, chậm, `run`, `job` vẫn giữ nguyên | mất ngữ cảnh "bình thường" để so sánh |
| 5 | Hạ `HCOS_OTEL_TRACE_SAMPLE_RATIO` xuống dưới 1.0 | giảm chi phí ở SDK | **cuối cùng** mới dùng: vết lỗi và vết chậm bị bỏ ngay từ đầu nên lấy mẫu đuôi không còn thấy chúng, tức mất đúng thứ cần giữ (§3.3, §11.4.3) |
| 6 | Tắt hồ sơ `observability` (`HCOS_OTEL_ENABLED` = `false`) | bỏ hết chi phí OpenTelemetry, Prometheus và Grafana | mất vết, log đẩy, bảng điều khiển và cảnh báo; `/metrics` vẫn phục vụ nhưng không ai cào |

#### 11.7.5 Việc phải làm ở P1-OBS-01

Bảng này là danh sách kiểm của tác tử nhận P1-OBS-01; mỗi việc có kết quả ghi lại (EV) và đổi nhãn **U** tương ứng ở §11 thành **T** hoặc **W** kèm nguồn.

| # | Việc | Kết quả phải có | Liên quan |
|---|---|---|---|
| 1 | Chốt bản `otel-collector` contrib (phiên bản và digest; §1.2 hàng 11, §12) | `infra/observability/otel/collector.yaml` chạy được; ghi tên và cú pháp **đúng theo bản chọn** của bộ xử lý che, bộ lọc, số liệu tự đo (cổng, tên metric), cách kiểm sức khỏe và UID của image để đặt `user` Compose | §11.4.3; §11.4.4 hàng 7; §11.5.3; §11.6.2 hàng 47 |
| 2 | Chốt gói OpenTelemetry cho Node và Python theo tiêu chí §1.5 | bảng pin §1.3, §1.4 có phiên bản; biến `OTEL_*` ở §3.10 có tác dụng thật; `OTEL_METRICS_EXPORTER` = `none` hiệu lực; móc xử lý lỗi xuất của SDK đếm được `hcos_otel_export_failures_total` | §11.4.2 |
| 3 | Chốt `prom-client` và `prometheus-client` (hàng pin sẵn ở §1.3 hàng 24 và §1.4 hàng 14) | phiên bản pin; bộ gom tùy biến của `svc-sim` (bộ đếm cộng dồn không giảm khi worker chết) | §11.5.3 |
| 4 | Dựng mô-đun `observability/` ở mỗi service | logger có bộ che, tracer, bộ đăng ký metric, cổng quản trị, hàng đợi `app_logs`; JSON Schema của dòng log ở `packages/contracts/` (đường dẫn con **U**) và kiểu `LogFields` sinh từ đó; nhóm `logging-api` của style-gate cấm `console.*` và `print` | §11.2; §11.5 |
| 5 | Kiểm cơ chế che của `pino` và `structlog` với bảng che §8.11 | khóa lồng tới 8 tầng, giá trị không tuần tự hóa được, bộ che ném lỗi ⇒ bỏ dòng; chạy ca §11.8 hàng 2 và 9 | §11.2.5 |
| 6 | Kiểm tên trường của `INFO` Redis trên bản đã pin; viết `job.probe` và điểm cuối trạng thái của `backup` cùng chủ P9 | gauge của §11.5.4 xuất hiện; `status.port` trong `backup.yaml` khớp URL thăm dò | §11.5.4 |
| 7 | Kiểm Next.js: móc `instrumentation` cùng listener thứ hai cho `web` và `ops-console` (P1-UI-01) | `/metrics` ở cổng quản trị; nếu không khả thi, chọn phương án ghi ở §13.5 và sửa hàng 1 và 2 của bảng job ở §11.5.3 | §11.5.3 |
| 8 | Viết chín tệp luật, một tệp thử `promtool test rules` cho **mỗi** luật (ít nhất một ca bắn và một ca không bắn), tám bảng điều khiển | `promtool check rules` và `promtool test rules` qua; tên chuỗi `ALERTS` và khóa provisioning của Grafana đối chiếu theo bản đã pin | §11.6 |
| 9 | Chốt cấu hình Prometheus | `sample_limit`, hai khóa lưu giữ (§11.5.3 hàng 9 và 10), bản image; xác nhận cách nạp lại cấu hình bằng khởi động lại container | §11.5.3 |
| 10 | Đo và thay các số **U** của §11.7 | byte mỗi mẫu thật, cỡ dòng log, tốc độ log và vết ở tải BM-API-01 và ở một run mẫu; chỉnh `max_megabytes`, `max_backups`, nén `zstd`, `retention.size` | §11.7.1 đến §11.7.3 |
| 11 | Chạy ca benchmark bật và tắt (§11.8 hàng 15) | p95, CPU, RSS ghi vào EV; chỉ hạ `HCOS_OTEL_TRACE_SAMPLE_RATIO` khi năm đòn bẩy đầu ở §11.7.4 đã dùng hết | §11.7.4 |
| 12 | Gửi [13] danh sách tên metric ở §11.5.2 và danh sách luật ở §11.6.2 để cấp ID và khóa tên | [13] có đủ; bảng này sửa theo nếu [13] đổi tên (RUL-12) | §11.5.1 hàng 4; §11.6.1 hàng 11 |
| 13 | Ghi EV cho từng hàng **U** đã kiểm | hàng đã kiểm đổi sang **T** hoặc **W** kèm nguồn; hàng chưa kiểm giữ **U** và còn trong sổ ở §13.2 | §13.2 |

#### 11.7.6 Việc kiểm tay hằng ngày

MVP không có Alertmanager (§11.6.1 hàng 7), nên người vận hành phải **nhìn** cảnh báo. Danh sách dưới đây là nội dung khởi điểm cho sổ vận hành [13].

| # | Khi nào | Việc | Đạt khi | Nhãn |
|---|---|---|---|---|
| 1 | mỗi ngày làm việc | mở trang cảnh báo của Prometheus (`127.0.0.1:9090`) hoặc bảng `hcos-overview` | không có cảnh báo `critical` đang bắn; cảnh báo `warning` đang bắn đã có người nhận xử lý | **U**; VERIFY-BEFORE-USE |
| 2 | mỗi ngày làm việc | xem bảng `hcos-data` | tuổi bộ sao lưu đầy đủ ≤ 36 giờ (129600 s); mức đĩa 0; chuỗi `partial` bằng 0 | **U**; VERIFY-BEFORE-USE |
| 3 | mỗi ngày làm việc | `docker compose ps` | mọi service ở trạng thái khỏe (§4.8) | **U**; VERIFY-BEFORE-USE |
| 4 | mỗi ngày làm việc | đọc log `error` của 24 giờ gần nhất (cách đọc nằm ở [13], §11.4.4 hàng 9 và §11.2.6 hàng 7) | mỗi `error` có mã lỗi đã biết và đã có ghi chú xử lý | **U**; VERIFY-BEFORE-USE |
| 5 | mỗi tuần | `df` trên máy chủ và đối chiếu §11.7.2 hàng 8 | tổng tăng không bất thường; mức đĩa còn dưới WARN (§10.5.4) | **U**; VERIFY-BEFORE-USE |
| 6 | mỗi 35 ngày | diễn tập khôi phục (§10.2.6 hàng 1) | cảnh báo `HcosBackupDrillOverdue` không bắn | **U**; VERIFY-BEFORE-USE |

### 11.8 Kiểm chứng

Ca kiểm **chưa có ID ở [09]** được ghi ở §13.5 để [09] cấp ID; cột "Kiểm" gọi chúng bằng mô tả.

| # | Kiểm | Mục tiêu | Đạt khi | Chạy ở | Nhãn |
|---|---|---|---|---|---|
| 1 | TST-PERF-09 (mở rộng) | vết và metric xuyên dịch vụ | một yêu cầu tạo run đi qua `svc-api`, bus, `svc-sim` và kho kết quả: trong `traces.jsonl` có một `trace_id` chứa span máy chủ của `svc-api`, `bus.publish`, `bus.consume` và `sim.run`; mọi dòng log của run mang `trace_id` hoặc `correlation_id` nối được về vết đó; mọi mục tiêu ở §11.5.3 trả `/metrics` mã 200 kèm `hcos_build_info` | bench / G0 | **T** |
| 2 | TST-SEC-06 (mở rộng) | không lộ dữ liệu nhạy cảm qua quan sát | chuỗi mồi đi qua **mọi** đường vào (thân và tiêu đề yêu cầu, tham số truy vấn, trường lỗi, bộ điều hợp LLM ở P7); quét `stdout` của mọi container, `otel_data`, `app_logs` và thân phản hồi lỗi: không còn chuỗi mồi nào; `email` chỉ còn dạng băm | integration / G0 và G4 | **T** |
| 3 | ca kiểm mới: định dạng dòng log | mọi dòng log hợp lệ | mọi dòng từ mọi service là **một** đối tượng JSON, kết thúc `\n`, khớp JSON Schema ở `packages/contracts/`, đủ mười trường tối thiểu ở §11.2.1 theo điều kiện "có khi", chỉ có trường thuộc danh sách đóng ở §11.2.2, `level` không thấp hơn `HCOS_LOG_LEVEL`, dòng dài hơn 8192 byte bị cắt kèm `truncated` | contract / G0 | **T** |
| 4 | ca kiểm mới: danh mục sự kiện log | mỗi sự kiện bắt buộc có người phát | với từng sự kiện ở §11.2.4, ca tích hợp gây ra điều kiện kích hoạt và thấy **đúng một** dòng với `event`, `level`, trường bắt buộc như bảng; `log.queue_dropped` chỉ ra `stdout` và OTLP, không vào `app_logs` | integration / G1 | **T** |
| 5 | ca kiểm mới: hợp đồng truyền vết | ranh giới §11.3 | tiêu đề `traceparent` từ bên ngoài không được tin (vết gốc mới, bản gốc thành liên kết, tiêu đề sai bị bỏ, phản hồi mang `traceparent` của span mình); lời gọi nội bộ giữ nguyên vết; phong bì bus có `correlation_id` bằng `trace_id` gốc và `causation_id` bằng `event_id`; lời gọi ra nguồn ngoài và nhà cung cấp LLM **không** mang `traceparent`, `tracestate`, `baggage`; vết của worker nối với `sim.run`; mỗi kết nối WebSocket đúng một span; mỗi lượt tác vụ nền một vết gốc | integration / G0 | **T** |
| 6 | ca kiểm mới: ngữ nghĩa lấy mẫu đuôi | bốn chính sách ở §11.4.3 | trên bản collector đã pin: vết có span `ERROR`, vết từ 1000 ms, vết có span lớp `run` hoặc `job` được giữ **đủ**; 1000 vết nhanh bình thường được giữ khoảng 10 % (**U**: trong khoảng 5 % đến 15 %); vết `/healthz`, `/readyz`, `/metrics`, `/version` không bao giờ có trong tệp; span `sim.run` đến muộn sau khi quyết định vẫn được giữ | integration / G0 | **U**; VERIFY-BEFORE-USE (hành vi phụ thuộc phiên bản) |
| 7 | TST-INT-11 (mở rộng) | quan sát hỏng không làm hỏng nghiệp vụ | lần lượt dừng `otel-collector`, `mongo` (đường `app_logs`) và `prometheus` khi đang có tải: không có lỗi 5xx nào do quan sát, `readyz` của service ứng dụng không đổi vì collector hay Prometheus mất, p95 đổi ≤ 5 %, `hcos_applog_dropped_total` và `hcos_otel_export_failures_total` tăng, `otel.export_failed` không quá một dòng mỗi phút, dòng log vẫn ra `stdout` | integration / G1 | **T** (hành vi); **U** (5 %) |
| 8 | TST-INT-10 (mở rộng) | `HCOS_OTEL_ENABLED` = `false` | cả lõi khởi động và qua ca khói khi hồ sơ `observability` tắt: không kết nối OTLP, không báo lỗi xuất, `/metrics` vẫn phục vụ, log vẫn ra `stdout`, `readyz` xanh | integration / G0 | **T** |
| 9 | ca kiểm mới: bộ che đóng khi lỗi | §11.2.5 hàng 5 | tiêm một bộ che ném lỗi ở từng lớp: dòng bị bỏ (không bao giờ ghi nguyên văn), `hcos_applog_dropped_total` với `reason` = `redactor_error` tăng; giá trị không tuần tự hóa được ghi `[unserializable]`; khóa nhạy cảm sâu 9 tầng ghi `[TRUNCATED]`; chuỗi mồi không xuất hiện ở bất kỳ đầu ra nào | unit và integration / G0 | **T** |
| 10 | ca kiểm mới: danh mục metric | §11.5.1 và §11.5.2 | sau tải mẫu, cào `/metrics` của mọi mục tiêu: mọi tên `hcos_` có trong §11.5.2, tên khác không tiền tố chỉ thuộc nhóm ngoại lệ (§11.5.1 hàng 2); `promtool check metrics` không lỗi; không nhãn thuộc danh sách cấm (§11.5.1 hàng 7); giá trị nhãn thuộc tập đóng; `scrape_samples_post_metric_relabeling` dưới trần lý thuyết của từng mục tiêu; bộ đếm và gauge không nhãn có sẵn ngay khi khởi động | integration / G0 | **T** |
| 11 | ca kiểm mới: luật cảnh báo | §11.6.1 và §11.6.2 | `promtool check rules` qua; mỗi luật có một ca bắn và một ca không bắn trong `promtool test rules`; số luật trong tệp bằng số hàng ở §11.6.2 (48); mỗi luật có `severity`, `domain`, `runbook`, `threshold_source`; tên luật không trùng; luật không dùng `absent` | unit / G0 | **T**; **C** (số luật) |
| 12 | ca kiểm mới: cấu hình Prometheus và Grafana | §11.5.3 và §11.6.3 | `promtool check config` qua; tập `job_name` và cổng bằng bảng §11.5.3 và giá trị mặc định ở §3; mọi bảng điều khiển là JSON hợp lệ, `uid` nguồn dữ liệu là `hcos-prometheus`, tên metric dùng trong biểu thức thuộc §11.5.2 cộng nhóm ngoại lệ, không biến nào tên `run_id` hay `user_id`; `allowUiUpdates` là false; không bí mật trong tệp | infra-lint và unit / G0 | **T** |
| 13 | ca kiểm mới: thăm dò hạ tầng | §11.5.4 | với Redis thật và một máy chủ trạng thái `backup` giả: gauge của §11.5.2 hàng 26 đến 28, 34 đến 37 và 74 đến 86 xuất hiện đúng; dừng máy chủ giả ⇒ `hcos_probe_up` bằng 0, gauge **giữ** giá trị cũ, mốc thành công đứng yên; `schema_version` khác 1 ⇒ `hcos_backup_up` bằng 0; `lag` rỗng ⇒ không cập nhật gauge; JSON trạng thái không chứa đường dẫn tệp hay bí mật | integration / G1 | **T** |
| 14 | ca kiểm mới: quay vòng `otel_data` | §11.4.4 | với `max_megabytes` hạ xuống 1 và ghi vượt trần: mỗi loại tệp có không quá 11 tệp, bản cũ nhất bị xóa trước, tổng không vượt trần tính lại bằng công thức §11.7.2 hàng 2; cấu hình thật vẫn đúng các giá trị ở §11.4.4 | integration / G1 | **C**; **T** |
| 15 | BM-API-01 (chạy bật và tắt quan sát) | chi phí quan sát | cùng tải ở hai chế độ `HCOS_OTEL_ENABLED`: các tỉ số ở §11.7.4 hàng 1 đến 3 trong ngưỡng; kết quả ghi vào EV | bench / G1 | **U**; VERIFY-BEFORE-USE |
| 16 | ca kiểm mới: giờ trong log | §11.2.1 hàng 1 và 9 | `ts` luôn là UTC có hậu tố `Z`, độ chính xác mili-giây; `sim_time_s` chỉ có khi dòng thuộc một run đang trong một bước và lấy từ đồng hồ mô phỏng; mã trong `services/svc-sim/sim/**` vẫn qua cổng `no-wallclock` (logger nằm ngoài vùng đó) | unit và style-gate / G0 | **T** |

## 12. Chuỗi cung ứng, bí mật và CI

Mục này chốt **giá trị khởi điểm** của ba cổng chuỗi cung ứng (`pin-check`, `dep-scan`, `secret-scan`), đường đi của một phụ thuộc từ lúc được đề xuất tới image phát hành, và đồ thị CI mà [CODING_STANDARDS §12.7] đã định hình, đủ để tác tử nhận P0-DEV-04 và P1-SEC-02 dựng cổng mà không phải đoán. **Hình dạng khóa** của từng tệp cấu hình nằm ở [CODING_STANDARDS §12.5] và không lặp lại ở đây; mục này chỉ điền **giá trị**. Nguồn: [01 §11.1]; STD-81 đến STD-90; RUL-29 đến RUL-31, RUL-38; [PLAN] P0-DEV-01, P0-DEV-03, P0-DEV-04, P1-SEC-02, P9-DEV-01; REQ-N-06, REQ-N-10. Công cụ cụ thể (Trivy hay Grype, gitleaks hay trufflehog, bộ sinh SBOM) chọn ở P0-DEV-04 theo §12.9. Nhãn: **W** đã đối chiếu tài liệu công khai ngày 2026-11-24 (nguồn ở §12.1.2); **T** hành vi chuẩn của công cụ; **C** tính toán; **U** chưa kiểm, VERIFY-BEFORE-USE.

### 12.1 Nguyên tắc và nguồn đã đối chiếu

#### 12.1.1 Nguyên tắc

| # | Nguyên tắc | Nội dung | Nguồn | Kiểm chứng |
|---|---|---|---|---|
| 1 | Một cửa vào | phụ thuộc mới và mọi lần đổi phiên bản chỉ qua **PR riêng**; PR ghi đủ tám tiêu chí của §1.5 và các trường ở §12.3.6 | STD-86; STD-87; RUL-29 | `pin-check`; R-REV |
| 2 | Pin chính xác, khóa, cài theo khóa | không `^`, `~`, `*`, khoảng phiên bản hay `latest`; tệp khóa commit; lệnh cài **không** đổi tệp khóa | STD-86 | `pin-check`; TST-DOC-04 |
| 3 | Không tin script của gói | script cài đặt của phụ thuộc bị chặn mặc định; chỉ gói nằm trong `allow_scripts` kèm lý do mới được chạy | STD-87 | `pin-check` |
| 4 | Thời gian chờ cho phiên bản mới | không cài phiên bản đăng trên registry chưa đủ 7 ngày (**U**); ngoại lệ chỉ cho bản vá bảo mật và do R-HUM duyệt | STD-87; thiết kế của mục này | PR; R-REV |
| 5 | Tên gói phải có thật | tên tồn tại trên registry đã khai, địa chỉ và mã toàn vẹn nằm trong tệp khóa | RUL-30 | `pin-check` |
| 6 | Nguồn cố định | chỉ lấy từ `registries` (§12.3.1); cấm phụ thuộc trỏ git, tarball ngoài registry, đường dẫn tệp ngoài workspace | STD-86 | `pin-check` |
| 7 | Quét ở ba thời điểm | PR (`--changed`), nhánh bảo vệ sau hợp nhất (`--all`), hằng ngày (`--all`, cơ sở dữ liệu lỗ hổng mới) | [CODING_STANDARDS §12.8] | job `supply` |
| 8 | Bí mật | không vào kho, image, layer, log, artifact, fixture; phát hiện ⇒ coi là **đã lộ** | STD-85 | `secret-scan`; TST-SEC-05; TST-SEC-06 |
| 9 | Image tối giản, pin digest, kèm SBOM | image nền thẻ **và** digest, không công cụ dựng ở `runtime`, SBOM kèm mỗi bản phát hành | STD-81; STD-88 | `pin-check`; `dep-scan`; TST-SEC-09 |
| 10 | Phát hành truy vết được | chỉ từ nhánh bảo vệ, do R-INT, kèm manifest ghi `code_sha`, băm tệp khóa, digest image | STD-90; RUL-58 | `owner-check`; TST-DET-01 |
| 11 | Cổng đóng-khi-lỗi, không hạ cổng | cấu hình sai ⇒ mã thoát 2 và CI đỏ; không chế độ cho-phép-lỗi, không bỏ cổng để được xanh | STD-89; RUL-38; [CODING_STANDARDS §12.0] | nhánh bảo vệ |
| 12 | Tất định theo bản chụp cơ sở dữ liệu lỗ hổng | cổng không gọi mạng khi chạy; dùng bản chụp do job hằng ngày nạp (§12.8.4) | [CODING_STANDARDS §12.0 hàng 8] | §12.10 hàng 13 |

#### 12.1.2 Nguồn đã đối chiếu (2026-11-24)

| # | Nguồn | Điều đã đọc | Nhãn |
|---|---|---|---|
| 1 | `https://docs.npmjs.com/cli/v12/commands/npm-install-scripts/` và `https://docs.npmjs.com/cli/v12/using-npm/changelog/` | npm 12.0.0 (2026-07-08): script vòng đời của phụ thuộc **bị chặn mặc định** trừ khi chính sách `allowScripts` ở `package.json` gốc cho phép; `npm install-scripts` có các lệnh con `approve`, `deny`, `ls`, `prune`; sau khi duyệt chạy `npm rebuild`; npm 12 hỗ trợ Node từ 22.22.2 trở lên của dòng 22, từ 24.15.0 trở lên của dòng 24, hoặc từ 26.0.0 trở lên (khóa `engines` của npm); bản mới nhất lúc đọc 12.2.3 (2026-11-11); `allow-git` và `allow-remote` mặc định `none` từ npm 12 | **W** |
| 2 | `https://docs.npmjs.com/cli/v12/using-npm/config` | khóa `min-release-age` (số ngày, mặc định rỗng: chỉ cài phiên bản đã đăng ít nhất số ngày đó, không có thì lệnh lỗi), `min-release-age-exclude` (tên hoặc glob được miễn), `allow-scripts` (dùng một lần hoặc toàn cục; truyền vào lệnh cài trong dự án là lỗi), `ignore-scripts` (mặc định false), `save-exact` (mặc định false), `engine-strict` (mặc định false), `audit-level` (mức tối thiểu làm `npm audit` thoát mã khác 0) | **W** |
| 3 | `https://docs.npmjs.com/cli/v11/commands/npm-rebuild/` | cài với `--ignore-scripts` rồi dùng `npm rebuild` để **chọn gói** cần dựng hoặc cần tạo liên kết bin; trang không nói rõ `npm rebuild` có theo `ignore-scripts` trong `.npmrc` hay không | **W** (nội dung); **U** (hành vi đó) |
| 4 | `https://docs.astral.sh/uv/concepts/projects/sync/` | `--locked`: khóa không còn mới thì **lỗi** thay vì cập nhật; `--frozen`: dùng khóa mà không kiểm tra còn mới không; `uv sync` mặc định đồng bộ **chính xác** (gỡ gói thừa); `--no-dev` bỏ nhóm `dev`; `uv lock --check` tương đương `--locked` | **W** |
| 5 | `https://docs.astral.sh/uv/reference/settings/` và `https://astral.sh/blog/uv-audit` | `exclude-newer` nhận mốc RFC 3339 hoặc khoảng ISO 8601 như `P7D`; `audit.malware-check` mặc định tắt (bật bằng `UV_MALWARE_CHECK=1`, địa chỉ dịch vụ mặc định `https://api.osv.dev/`); `uv audit` (quét lỗ hổng và trạng thái "bất lợi" như đã deprecated) đang **preview**, tác giả cảnh báo "có thể thay đổi phá vỡ" | **W** |
| 6 | `https://cyclonedx.org/news/cyclonedx-v1.7-released/` | CycloneDX v1.7 phát hành 2025-10-21 | **W** |
| 7 | `https://docs.docker.com/build/metadata/attestations/` | `docker buildx build --sbom=true` và `--provenance=mode=max`; provenance mức `min` bật mặc định; attestation gắn vào **image index**; trình điều khiển `docker` cần kho image containerd, các trình điều khiển `docker-container`, `kubernetes`, `remote` hỗ trợ; bộ xuất `local` và `tar` không lưu attestation vào manifest mà ghi ra tệp JSON | **W** |

### 12.2 Mối đe dọa và biện pháp

| # | Mối đe dọa | Biện pháp trong tài liệu này | Cổng bắt |
|---|---|---|---|
| 1 | gói do AI bịa hoặc gõ nhầm tên | tiêu chí §1.5 hàng 1; `pin-check` kiểm tên, địa chỉ và mã toàn vẹn trong tệp khóa (§12.4); R-REV đối chiếu tên với tài liệu chính thức của gói | `pin-check`; R-REV |
| 2 | phiên bản mới của gói hợp pháp chứa mã độc | pin chính xác, không cập nhật ngầm; thời gian chờ 7 ngày (§12.3.3); quét hằng ngày bằng cơ sở dữ liệu lỗ hổng cập nhật (§12.8.4); kiểm mã độc của uv bật ở job hằng ngày khi ổn định (**U**) | `dep-scan` |
| 3 | script cài đặt chạy mã tùy ý | chặn mặc định, danh sách cho phép có lý do (§12.3.4, §12.3.5) | `pin-check` |
| 4 | phụ thuộc không đi qua registry (git, tarball URL, tệp cục bộ) | `pin-check` hàng 5 của §12.4; `allow-git` và `allow-remote` bằng `none` (**W** từ npm 12) | `pin-check` |
| 5 | thẻ image bị đổi hoặc image nền bị nhiễm | thẻ **và** digest; đổi image nền là PR riêng; quét image đã dựng (§12.7) | `pin-check`; `dep-scan` |
| 6 | bí mật lộ qua kho, tham số dựng, layer, log | `secret-scan` ở chế độ `diff`, `history`, `image` (§12.6); cấm tham số dựng chứa bí mật (§4.12) | `secret-scan`; TST-SEC-05; TST-SEC-06 |
| 7 | lỗ hổng đã biết trong phụ thuộc hoặc image | `dep-scan` mức `high` và `critical` ở PR và hằng ngày; thời hạn xử lý ở §12.8.4 | `dep-scan`; TST-SEC-09 |
| 8 | CI bị đầu độc (bộ nhớ đệm, hành động bên thứ ba, bí mật) | yêu cầu nền tảng CI ở §12.8.1: image CI pin digest, đệm khóa theo băm tệp khóa và chỉ-đọc ở PR, PR từ nhánh ngoài không có bí mật | rà soát R-REV; `owner-check` |
| 9 | bản phát hành bị thay thế hoặc không truy vết được | manifest, digest, SBOM, chạy bằng digest (§12.7, §12.8.3) | TST-DET-01; `infra-lint` |

### 12.3 Nguồn phụ thuộc, tệp khóa và lệnh cài

#### 12.3.1 Registry cho phép (`registries` của `pin-check`)

| # | Hệ sinh thái | Tên miền | Dùng cho | Nhãn |
|---|---|---|---|---|
| 1 | npm | `registry.npmjs.org` | mọi gói JavaScript và tarball của chúng | **T** |
| 2 | Python | `pypi.org` | chỉ mục và siêu dữ liệu | **T** |
| 3 | Python | `files.pythonhosted.org` | tệp wheel và sdist | **T** |
| 4 | Docker | `registry-1.docker.io` | `node`, `python`, `mysql`, `mongo`, `redis` và các image hạ tầng nếu chọn Docker Hub | **U**; VERIFY-BEFORE-USE |
| 5 | Docker | `ghcr.io` | ứng viên cho image OpenTelemetry Collector và cho kho image phát hành (`<kho>` ở §3.2) | **U**; VERIFY-BEFORE-USE |
| 6 | Docker | `quay.io` | ứng viên cho image Prometheus | **U**; VERIFY-BEFORE-USE |

Quy tắc: thêm hay bớt tên miền là đổi cấu hình cổng (STD-89), mỗi dòng kèm lý do; hàng 4 đến 6 chốt ở P1-DEV-01 theo image thật đã chọn (§4.3); tên miền xác thực của registry (nếu image nền đòi) ghi vào đây cùng lý do.

#### 12.3.2 Lệnh cài theo hệ sinh thái

| # | Ngữ cảnh | Khai báo và khóa | Cách cài | Hành vi đã biết | Nhãn |
|---|---|---|---|---|---|
| 1 | JavaScript, CI và Dockerfile | `package.json` (phụ thuộc chính xác) và `package-lock.json` | cài sạch theo khóa bằng `npm ci`, trong khi `.npmrc` giữ `ignore-scripts` bật; sau đó chạy `npm rebuild` có chọn gói cho gói trong `allow_scripts` (§12.3.4) | `npm ci` lỗi khi khai báo và khóa lệch nhau | **T** |
| 2 | Python, kiểm ở CI | `pyproject.toml` và `uv.lock` | `uv sync --locked --no-dev`; kiểm riêng khóa còn mới bằng `uv lock --check` | `--locked` lỗi nếu khóa không còn mới; `--no-dev` bỏ nhóm `dev`; `uv lock --check` tương đương `--locked` | **W** |
| 3 | Python, Dockerfile tầng `runtime` | như hàng 2 | `uv sync --frozen --no-dev` (CI đã kiểm khóa bằng hàng 2 nên tầng dựng dùng khóa nguyên trạng) | `--frozen` dùng khóa không kiểm tra còn mới không; đồng bộ chính xác gỡ gói thừa | **W** |
| 4 | Python, gói chỉ có sdist | – | thêm cờ không dựng sdist ở tầng `runtime`; gói nào chỉ có sdist thì PR nêu lý do và R-REV duyệt (dựng sdist chạy mã của gói, tương đương script cài đặt) | tên cờ của uv kiểm ở P0-DEV-01 | **U**; VERIFY-BEFORE-USE |
| 5 | Image | `**/Dockerfile*`, `infra/compose/*.yaml` | `docker compose config` rồi `pin-check` | mọi `image:` và `FROM` bên thứ ba có thẻ **và** digest | **T** |

#### 12.3.3 `.npmrc` khởi điểm

Tệp ở gốc kho (§1.8 hàng 3); mọi khóa dưới đây là cấu hình chuẩn của npm.

| # | Khóa | Giá trị khởi điểm | Lý do | Nhãn |
|---|---|---|---|---|
| 1 | `save-exact` | `true` | mọi `npm install` ghi phiên bản chính xác, không `^` (STD-86); mặc định chuẩn là false | **W** (khóa, mặc định); **U** (giá trị chọn) |
| 2 | `engine-strict` | `true` | từ chối cài gói khai không tương thích với Node đã pin; mặc định chuẩn là false | **W**; **U** |
| 3 | `ignore-scripts` | `true` | chặn script cài đặt ở mọi lệnh cài; mặc định chuẩn là false | **W**; **U** |
| 4 | `registry` | `https://registry.npmjs.org/` | một registry cố định (§12.3.1) | **T** |
| 5 | `audit-level` | `high` | ngưỡng làm `npm audit` thoát mã khác 0, khớp `fail_on` của `dep-scan` (§12.5) | **W** (khóa); **U** (giá trị) |
| 6 | `min-release-age` | `7` | chỉ cài phiên bản đã đăng ít nhất 7 ngày; đo ở P0-DEV-01 xem bản npm đã pin có khóa này không (nếu chưa có thì quy tắc 4 của §12.1.1 do PR và R-REV thi hành, ngày phát hành ghi trong PR) | **W** (khóa); **U** (7 ngày; có trong bản đã pin) |
| 7 | `min-release-age-exclude` | rỗng | ngoại lệ cho bản vá bảo mật cần R-HUM duyệt, thêm từng gói kèm lý do ở PR | **W**; **U** |
| 8 | `allow-git`, `allow-remote` | `none` | không cho phụ thuộc trỏ git hoặc tarball URL; mặc định `none` từ npm 12; `pin-check` kiểm độc lập (§12.4 hàng 5) | **W** (mặc định npm 12); **U** (khóa có ở npm 11) |

Python: trong `pyproject.toml` mục `[tool.uv]` đặt `exclude-newer` bằng khoảng `P7D` (**W**: định dạng ISO 8601); cách uv ghi mốc này vào `uv.lock` kiểm ở P0-DEV-01 (**U**).

#### 12.3.4 Chính sách script cài đặt: hai đường

| # | Đường | Điều kiện | Cơ chế | Nguồn sự thật của danh sách | Nhãn |
|---|---|---|---|---|---|
| 1 | **A (khởi điểm)** | npm đi kèm Node 24.x đã pin (§1.2 hàng 2) | `.npmrc` giữ `ignore-scripts` bật; sau `npm ci` chạy `npm rebuild <gói>` với `--ignore-scripts=false` trên dòng lệnh cho **từng** gói trong `allow_scripts`; cờ dòng lệnh ghi đè `.npmrc` | `allow_scripts` trong `pin-check.yaml` | **U**; VERIFY-BEFORE-USE (tài liệu không nói rõ `npm rebuild` có theo `ignore-scripts` ở `.npmrc`; kiểm ở P0-DEV-04 bằng một gói thử có `postinstall`) |
| 2 | **B (ứng viên nâng cấp)** | npm đã pin từ 12.0 trở lên và Node từ 24.15.0 | script bị chặn mặc định; `package.json` gốc có chính sách `allowScripts`; duyệt bằng `npm install-scripts approve`, liệt kê bằng `npm install-scripts ls`, dọn mục thừa bằng `npm install-scripts prune`; sau khi duyệt `npm rebuild` chạy script đã duyệt | `allow_scripts` trong `pin-check.yaml`; `allowScripts` ở `package.json` phải **bằng** danh sách này, `pin-check` so khớp | **W** (cơ chế); **U** (định dạng khóa `allowScripts`, theo tài liệu của bản npm đã pin) |

Cả hai đường dùng **một** bộ kiểm độc lập ở `pin-check`: đọc `package-lock.json`, mọi mục có cờ báo có script cài đặt (`hasInstallScript`, **U**: tên trường kiểm ở P0-DEV-04 trên khóa thật) mà **không** nằm trong `allow_scripts` ⇒ đỏ. Nhờ vậy cổng không phụ thuộc vào việc npm có tự chặn hay không. Chuyển từ đường A sang B là một ADR riêng (§13.6); điều kiện: kiểm tương thích npm 12 chạy xanh `unit` và `integration` một chu kỳ, và `package.json` có `allowScripts` khớp `allow_scripts`.

#### 12.3.5 `allow_scripts` khởi điểm và quy trình thêm

Danh sách khởi điểm **rỗng** (**U**). Gói nào cần script thì **chứng minh bằng thử nghiệm** rồi mới thêm.

| # | Bước | Làm gì | Kết quả ghi lại |
|---|---|---|---|
| 1 | cài với script bị chặn | `npm ci` theo §12.3.2 hàng 1 mà không có gói nào trong danh sách | danh sách gói có `hasInstallScript` từ tệp khóa |
| 2 | chạy test | `unit` và, nếu liên quan, `integration` trên cây đã cài | gói nào hỏng vì thiếu script thì vào bước 3 |
| 3 | thêm mục | thêm vào `allow_scripts` một mục gồm `package` (tên và phiên bản chính xác), `script` (`preinstall`, `install` hoặc `postinstall`), `reason` (nêu việc script làm, vì sao không thể bỏ, mã EV đã đo) | một PR; R-REV duyệt (STD-87) |
| 4 | dựng lại có chọn lọc | `npm rebuild` đúng gói đó (đường A) hoặc `npm install-scripts approve` (đường B) | CI xanh |
| 5 | rà định kỳ | mỗi lần nâng phiên bản gói trong danh sách, kiểm lại script còn cần và còn chạy cùng lệnh | mục lỗi thời bị gỡ |

Ứng viên đã biết **có thể** cần script, kiểm ở task nêu (không đưa vào danh sách trước khi bước 2 chứng minh): `@prisma/engines` (tải nhị phân schema engine cho migration; P1-DB-03), thư viện Argon2 (nếu chọn bản dựng từ nguồn thay vì bản dựng sẵn; P1-AUT-01), `esbuild` (chỉ khi bộ chạy test không tìm thấy nhị phân đúng nền tảng; P0-DEV-04).

#### 12.3.6 Trường bắt buộc của PR thêm phụ thuộc

| # | Trường | Nội dung | Kiểm |
|---|---|---|---|
| 1 | Tên chính xác trên registry | địa chỉ trang gói ở registry đã khai | `pin-check` hàng 5; R-REV |
| 2 | Phiên bản pin | số chính xác; ngày phát hành, không dưới 7 ngày so với ngày PR (**U**) | R-REV |
| 3 | Giấy phép | mã SPDX | `dep-scan` |
| 4 | Duy trì | lần phát hành gần nhất, số người duy trì (tiêu chí §1.5 hàng 2) | R-REV |
| 5 | Script cài đặt | có hay không; nếu có: lý do và mục `allow_scripts` | `pin-check` |
| 6 | Telemetry | có hay không; nếu có: cách tắt (tiêu chí §1.5 hàng 6) | R-REV |
| 7 | Kích thước bundle | chỉ phía trình duyệt; đo theo ngân sách ở [13] (tiêu chí §1.5 hàng 8) | R-REV |
| 8 | Lý do và phương án thay thế đã loại | gắn REQ, không thêm cho nhu cầu chưa có REQ (STD-04) | R-REV |
| 9 | Kết quả quét | đầu ra `dep-scan` cho phiên bản này | CI |

### 12.4 `pin-check`

#### 12.4.1 `tools/ci/config/pin-check.yaml`

| # | Khóa | Giá trị khởi điểm | Nhãn |
|---|---|---|---|
| 1 | `schema_version` | 1 | **T** |
| 2 | `ecosystems` | `npm`, `python`, `docker` | **T** |
| 3 | `allow_prerelease` | rỗng (§1.1 hàng 4); mỗi mục sau này gồm `name`, `version`, `ref` là mã EV hoặc ADR | **T** |
| 4 | `allow_scripts` | rỗng; quy trình thêm ở §12.3.5; mỗi mục gồm `package`, `script`, `reason` | **U**; VERIFY-BEFORE-USE |
| 5 | `registries` | sáu tên miền ở §12.3.1 | **U**; VERIFY-BEFORE-USE (hàng 4 đến 6) |

#### 12.4.2 Sáu phép kiểm và điều kiện đỏ

| # | Phép kiểm ([CODING_STANDARDS §12.5]) | Đỏ khi | Nhãn |
|---|---|---|---|
| 1 | pin chính xác | npm: khai báo không phải đúng ba số nguyên cách nhau dấu chấm (cấm `^`, `~`, `*`, `x`, khoảng, `latest`, `next`); gói nội bộ `@hcos/*` phải bằng đúng `version` của workspace anh em (npm không có giao thức `workspace:`, **U**); Python: không phải `==` một phiên bản chính xác; Docker: thiếu thẻ hoặc thẻ thuộc `latest`, `lts`, `stable`, `current`, `main`, `master` | **U**; VERIFY-BEFORE-USE |
| 2 | tệp khóa có mặt và khớp | thiếu `package-lock.json` hoặc `uv.lock`; khóa npm có mục không có `resolved` và `integrity` (trừ workspace); khóa Python có mục không có băm; `npm ci` hay `uv sync --locked` lỗi vì lệch | **T** |
| 3 | digest image | `FROM` (trừ tên tầng dựng trước và `scratch`) hoặc `image:` bên thứ ba thiếu `@sha256:` và đủ 64 ký tự thập lục phân; digest phải là của **image index** để chạy được trên mọi nền tảng đã phát hành (**U**) | **U**; VERIFY-BEFORE-USE |
| 4 | không tiền phát hành | phiên bản chứa `rc`, `beta`, `alpha`, `next`, `canary`, `dev`, `pre` mà không có mục `allow_prerelease` | **T** |
| 5 | gói có thật và đúng nguồn | địa chỉ `resolved` trong khóa có tên miền ngoài `registries`; phụ thuộc trỏ git, tarball URL hay đường dẫn tệp ngoài workspace; mục thiếu mã toàn vẹn | **T** |
| 6 | script cài đặt | mục khóa npm có `hasInstallScript` mà không nằm trong `allow_scripts` (§12.3.4) | **U**; VERIFY-BEFORE-USE (tên trường khóa) |

Thời gian chờ 7 ngày (§12.1.1 hàng 4) **không** do `pin-check` kiểm: nó phải gọi mạng và vi phạm tính tất định của cổng (§12.1.1 hàng 12). Cơ chế thi hành là `min-release-age` ở lúc cài (§12.3.3) cùng ngày phát hành ghi trong PR (§12.3.6 hàng 2).

### 12.5 `dep-scan`

#### 12.5.1 `tools/ci/config/dep-scan.yaml`

| # | Khóa | Giá trị khởi điểm | Nhãn |
|---|---|---|---|
| 1 | `schema_version` | 1 | **T** |
| 2 | `sources` | `osv`; `npm-audit` (với `audit-level` = `high`); `pip-audit` đọc từ tệp yêu cầu cố định suy ra từ `uv.lock` (cách suy chốt ở P0-DEV-04); công cụ quét image (Trivy hoặc Grype, §12.9) cho image đã dựng. `uv audit` **không** là nguồn bắt buộc vì đang preview (§12.1.2 hàng 5); đánh giá lại khi ổn định | **U**; VERIFY-BEFORE-USE |
| 3 | `fail_on` | `high`, `critical` (STD-88) | **T** |
| 4 | `waivers` | rỗng; mỗi mục gồm `advisory`, `package`, `reason`, `expires`, `approved_by` (luôn R-HUM), `ref` (mã EV hoặc RISK); quy tắc ở §12.5.2 | **T** |
| 5 | `licenses.allow` | `MIT`, `MIT-0`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `0BSD`, `Zlib`, `PSF-2.0`, `Python-2.0`, `BlueOak-1.0.0`, `CC0-1.0`, `Unlicense`, `MPL-2.0` | **U**; do [14] chốt |
| 6 | `licenses.deny` | `AGPL-3.0-only`, `AGPL-3.0-or-later`, `GPL-2.0-only`, `GPL-2.0-or-later`, `GPL-3.0-only`, `GPL-3.0-or-later`, `SSPL-1.0`, `BUSL-1.1`, `CC-BY-NC-4.0`, `CC-BY-NC-SA-4.0` | **U**; do [14] chốt |
| 7 | `licenses.unknown` | `fail` | **T** |
| 8 | `sbom.format` | `cyclonedx-json` | **T**; chốt định dạng ở đây |
| 9 | `sbom.scope` | `release-images` | **T** |

Quy tắc giấy phép: giấy phép **không** thuộc `allow` ⇒ đỏ (STD-88), `deny` là danh sách cấm hẳn (miễn cần ADR kèm R-HUM, không dùng ngoại lệ thường); biểu thức SPDX dạng `A OR B` đạt khi **một** vế thuộc `allow`; `MPL-2.0` có trong `allow` vì gói như `certifi` và `hypothesis` dùng nó (**U**). Giấy phép của **image dịch vụ** bên thứ ba (MongoDB, Redis) **không** thuộc kiểm này vì chúng không được liên kết vào mã của dự án; việc đó do [14] ghi (ASM-15).

#### 12.5.2 Ngoại lệ (`waivers`)

| # | Quy tắc | Giá trị khởi điểm | Nhãn |
|---|---|---|---|
| 1 | Ai cấp | chỉ R-HUM; R-DEV viết mục, R-REV duyệt PR (STD-88; RUL-09) | **T** |
| 2 | Khi nào được xin | lỗ hổng **chưa có bản vá**, hoặc không khai thác được trong cách HCOS dùng gói (lý do kỹ thuật ghi đủ ở `reason`) | **U**; VERIFY-BEFORE-USE |
| 3 | Hạn dùng | `expires` không quá 30 ngày kể từ ngày cấp; hết hạn ⇒ đỏ trở lại | **U**; VERIFY-BEFORE-USE |
| 4 | Gia hạn | tạo mục mới; sau lần gia hạn thứ ba phải có ADR thay gói hoặc chấp nhận rủi ro bằng RISK ở [14] | **U**; VERIFY-BEFORE-USE |
| 5 | Phạm vi | một lỗ hổng và một phiên bản gói; không dùng ký tự đại diện | **T** |

#### 12.5.3 SBOM

| # | Hạng mục | Quy định | Nhãn |
|---|---|---|---|
| 1 | Định dạng | CycloneDX JSON | **T** |
| 2 | Phiên bản đặc tả | trường `specVersion` của SBOM phải từ 1.6 trở lên; mục tiêu 1.7 (phát hành 2025-10-21) nếu bộ sinh đã chọn phát được | **W** (1.7 tồn tại); **U** (bộ sinh) |
| 3 | Phạm vi | mỗi **image phát hành** một SBOM, sinh từ image đã dựng (không từ mã nguồn): gồm gói hệ điều hành của image nền và phụ thuộc JavaScript, Python (§1.6 hàng 5) | **T** |
| 4 | Nơi lưu | tệp `releases/<semver>/sbom/<service>.cdx.json` cạnh manifest (§12.8.3), băm SHA-256 ghi trong manifest; tùy chọn gắn thêm vào image index bằng `--sbom=true` khi trình dựng hỗ trợ | **U**; VERIFY-BEFORE-USE |
| 5 | Kiểm | tệp qua lược đồ CycloneDX tương ứng `specVersion`; có ít nhất một thành phần; thành phần gốc mang tên service và `HCOS_CODE_SHA` | §12.10 hàng 8 |

### 12.6 `secret-scan`

#### 12.6.1 `tools/ci/config/secret-scan.yaml`

| # | Khóa | Giá trị khởi điểm | Nhãn |
|---|---|---|---|
| 1 | `schema_version` | 1 | **T** |
| 2 | `modes` | `diff` (PR và hook cục bộ), `history` (hằng ngày, toàn lịch sử), `image` (mọi layer của image đã dựng; chế độ mới, patch [CODING_STANDARDS §12.5] ở §13.4) | **T** (`diff`, `history`); **U** (`image`) |
| 3 | `rules` | `api_key` (khóa API theo mẫu của nhà cung cấp và chuỗi entropy cao), `private_key_pem` (khối `BEGIN` và `END` của khóa riêng), `jwt` (ba đoạn base64url, đoạn đầu mở bằng `eyJ`), `connection_string_password` (địa chỉ có `người dùng:mật khẩu@`) | **T** (tên quy tắc theo CS); mẫu cụ thể **U** |
| 4 | `entropy_threshold` | 4.5 (bit mỗi ký tự cho chuỗi base64) | **U**; VERIFY-BEFORE-USE (hiệu chỉnh ở P0-DEV-04 trên lịch sử kho) |
| 5 | `block_paths` | `.env*` (trừ `.env.example`), `secrets/**`, `.secrets`, `**/*.pem`, `**/*.key`, `**/*.p12`, `**/id_rsa*` | **U**; VERIFY-BEFORE-USE |
| 6 | `allow` | hai mục khởi điểm: `.env.example` (lý do: chỉ **tên** biến, đồng bộ với §3, STD-84) và `**/tests/fixtures/canary/**` (lý do: chuỗi mồi giả của TST-SEC-06, dữ liệu giả có chủ đích, STD-68); thêm mục cần R-REV duyệt | **U**; VERIFY-BEFORE-USE |

#### 12.6.2 Khi phát hiện bí mật thật

Kết quả là **đỏ không thể gỡ bằng `allow`** ([CODING_STANDARDS §12.5]). Quy trình theo STD-85 và xử lý như vi phạm S1 ([AGENTS_RULES §8.3]):

| # | Bước | Ai | Hạn khởi điểm | Nhãn |
|---|---|---|---|---|
| 1 | dừng hợp nhất và phát hành; khóa nhánh liên quan | R-INT | ngay | **T** |
| 2 | **thu hồi và xoay vòng** bí mật ở nguồn cấp (khóa ký JWT, mật khẩu CSDL, khóa nhà cung cấp) | R-HUM | trong 1 giờ làm việc | **U**; VERIFY-BEFORE-USE |
| 3 | xác định phạm vi lộ: commit, image, layer, log, artifact đã chứa giá trị | R-DEV | trong 1 ngày làm việc | **U**; VERIFY-BEFORE-USE |
| 4 | gỡ khỏi lịch sử **sau** khi đã xoay vòng; viết lại lịch sử nhánh bảo vệ là hành động không thể đảo ngược nên chỉ R-HUM duyệt (RUL-36) | R-HUM | sau bước 2 | **T** |
| 5 | ghi sự cố và bằng chứng; nếu mẫu bí mật lọt qua cổng thì thêm quy tắc hồi quy vào `rules` | R-ARCH | trong 3 ngày làm việc | **U**; VERIFY-BEFORE-USE |

### 12.7 Image: dựng, quét, SBOM và nguồn gốc

| # | Giai đoạn | Việc | Công cụ hoặc cờ | Đạt khi | Nhãn |
|---|---|---|---|---|---|
| 1 | chọn image nền | bản `slim` (glibc) của dòng Debian ổn định, thẻ chứa bản vá đầy đủ **và** digest của image index; đổi bằng PR riêng | `pin-check` | thẻ và digest có đủ; không `latest` | **T** |
| 2 | dựng | nhiều tầng theo §4.12; tham số dựng chỉ `HCOS_CODE_SHA`; nhãn OCI theo §4.12; người dùng 10001:10001 | trình dựng BuildKit | `infra-lint` xanh; TST-SEC-09 xanh trên container chạy | **T** |
| 3 | quét image đã dựng | quét gói hệ điều hành và phụ thuộc trong image; quét bí mật ở chế độ `image` | công cụ ở §12.9 | không lỗ hổng `high` hay `critical` ngoài ngoại lệ; không bí mật | **T**; chọn công cụ **U** |
| 4 | sinh SBOM | CycloneDX JSON cho từng image (§12.5.3) | bộ sinh ở §12.9 | tệp hợp lệ, băm vào manifest | **U**; VERIFY-BEFORE-USE |
| 5 | nguồn gốc dựng (provenance) | tùy chọn: `--provenance=mode=max`; trình điều khiển `docker` cần kho image containerd, nếu không dùng `docker-container` | BuildKit | attestation thấy được trên image index | **W** (cờ, điều kiện); **U** (có dùng ở MVP) |
| 6 | chữ ký image | **ngoài phạm vi MVP**; thay bằng digest cố định và manifest do R-INT tạo; chữ ký (ví dụ cosign) là điểm mở ở §13.5 | – | – | **U** |
| 7 | chạy bằng digest | `prod-like` đưa `HCOS_IMAGE_<DỊCH VỤ>` dạng `<kho>/<tên>:<thẻ>@sha256:<digest>` (§3.2); `HCOS_IMAGE_DIGEST` ghi vào manifest run, thiếu ⇒ cờ `unpinned_image` | `infra-lint` | image không digest ⇒ đỏ | **T** |

Tập tin quét image quyết định mức lỗ hổng của **lớp hệ điều hành**: image nền Debian `slim` thường mang vài lỗ hổng `high` chưa có bản vá. Cách xử lý (không đỏ thường trực) là điểm mở ở §13.5, quyết định bằng số đo ở P0-DEV-04; mặc định tạm thời: ngoại lệ theo lô có hạn 30 ngày (§12.5.2).

### 12.8 CI

#### 12.8.1 Yêu cầu với nền tảng CI

Nền tảng CI (ứng viên GitHub Actions hoặc GitLab CI) chọn ở P0-DEV-04 bằng ADR (§13.6). Nền tảng **phải** đáp ứng:

| # | Yêu cầu | Giá trị khởi điểm | Nguồn | Nhãn |
|---|---|---|---|---|
| 1 | Image chạy job | pin theo digest; đổi qua PR riêng | STD-89 | **T** |
| 2 | Tên job bắt buộc | đúng tên ở §12.8.2; danh sách `required_checks` của nhánh bảo vệ sinh từ bảng đó | [CODING_STANDARDS §12.1, §12.7] | **T** |
| 3 | Hành động hoặc bước của bên thứ ba | pin theo mã commit đầy đủ 40 ký tự, không theo thẻ hay nhánh | STD-86 | **U**; VERIFY-BEFORE-USE |
| 4 | Quyền của mã thông báo | mặc định chỉ đọc; quyền ghi chỉ cho job `release` | STD-89; thiết kế của mục này | **U**; VERIFY-BEFORE-USE |
| 5 | Bí mật | lưu ở kho bí mật của nền tảng, che khỏi log; PR từ nhánh hoặc bản sao ngoài **không** có bí mật; không chạy mã của PR ngoài với bí mật | STD-85 | **U**; VERIFY-BEFORE-USE |
| 6 | Bộ nhớ đệm | khóa theo băm `package-lock.json`, `uv.lock` và Dockerfile (STD-89); job PR chỉ **đọc** đệm, chỉ job ở nhánh bảo vệ được **ghi** (chống đầu độc đệm) | STD-89 | **U**; VERIFY-BEFORE-USE |
| 7 | Lịch | chạy theo lịch hằng ngày (§12.8.4) | [CODING_STANDARDS §12.8] | **T** |
| 8 | Lưu báo cáo | giữ báo cáo của `supply` và `bench` tối thiểu 30 ngày | – | **U**; VERIFY-BEFORE-USE |
| 9 | Mạng ra | chỉ tới tên miền ở §12.3.1 và tên miền nguồn cơ sở dữ liệu lỗ hổng của công cụ đã chọn (ghi EV ở P0-DEV-04); test chạy **không** mạng ngoài (STD-92) | STD-92 | **U**; VERIFY-BEFORE-USE |

#### 12.8.2 Đồ thị job

Bảng sau bổ sung chi tiết cho bảng ở [CODING_STANDARDS §12.7]; thứ tự, điều kiện kích hoạt và ngân sách thời gian **giữ nguyên** (spec ≤ 3 phút, static ≤ 5, supply ≤ 5, contracts ≤ 8, unit ≤ 10, integration ≤ 25, e2e ≤ 20, bench báo cáo; các số là **U**, đo ở P0-DEV-04).

| # | Job | Bước chuỗi cung ứng | Ngân sách từng bước | Đỏ khi |
|---|---|---|---|---|
| 1 | `supply` bước 0 | kiểm bản chụp cơ sở dữ liệu lỗ hổng còn trong hạn | 10 s | bản chụp cũ hơn 72 giờ (đóng-khi-lỗi, **U**) |
| 2 | `supply` bước 1 | `pin-check` (`--changed` ở PR, `--all` ở nhánh bảo vệ) | 60 s | phép kiểm nào ở §12.4.2 đỏ |
| 3 | `supply` bước 2 | `dep-scan` trên phụ thuộc JavaScript, Python và (khi có image) image | 180 s | lỗ hổng `high` hay `critical` ngoài ngoại lệ; giấy phép ngoài `allow`; ngoại lệ hết hạn |
| 4 | `supply` bước 3 | `secret-scan` chế độ `diff` | 60 s | có bí mật (§12.6.2) |
| 5 | `supply` tổng | các bước 1 đến 3 chạy **song song** trong nhóm, dừng ở lỗi đầu tiên; tổng ngân sách nếu chạy tuần tự là 10 + 60 + 180 + 60 = 310 s, trong đó bước 0 chạy trước nên phần song song chỉ còn ≤ 180 s | ≤ 5 phút | quá hạn thì tối ưu trước khi nâng hạn (§12.9) |
| 6 | `release` | §12.8.3 | không giới hạn chung | không đủ điều kiện §12.8.3 hàng 1 |

Thứ tự phụ thuộc giữ nguyên: `spec`, `static`, `supply` chạy song song ở đầu; `contracts`, `unit`, `integration`, `e2e` nối tiếp.

#### 12.8.3 Job `release` (đề xuất; vá [CODING_STANDARDS §12.7] ở §13.4)

| # | Bước | Quy định | Nhãn |
|---|---|---|---|
| 1 | Điều kiện | commit nằm trên nhánh bảo vệ, mọi `required_checks` xanh **trên chính commit đó**, `docs/spec/SPEC_LOCK.md` khớp băm đã ghi; chỉ R-INT kích hoạt (STD-90; RUL-58); không phát hành từ máy cá nhân | **T** |
| 2 | Dựng | mỗi image ứng dụng và image `backup` từ tầng `runtime` với `HCOS_CODE_SHA` = commit; không dựng lại từ mã khác commit đó | **T** |
| 3 | Quét và SBOM | §12.7 hàng 3 và 4; đỏ ⇒ dừng, không đẩy image | **T** |
| 4 | Đẩy | tới `<kho>` với hai thẻ `v<semver>` và `sha-<12 ký tự đầu của code_sha>`; mọi tham chiếu sau đó dùng **digest** | **U**; VERIFY-BEFORE-USE (kho chọn ở P1-DEV-01) |
| 5 | Manifest | `releases/<semver>/manifest.json` gồm: `schema_version` (1); `semver`; `code_sha`; `released_at` (UTC); `spec_lock_sha256`; `tool_versions` (`nodejs`, `npm`, `python`, `uv`, `docker`); `lockfiles` (SHA-256 của `package-lock.json` và `uv.lock`); `images` (mỗi mục: `service`, `ref`, `digest`, `base_ref`, `sbom_sha256`, `scan_report_sha256`); `required_checks` (mã chạy của từng job); `approved_by` = `R-INT` | **T** (nội dung bắt buộc theo STD-90); tên khóa **U** |
| 6 | Lưu | `releases/<semver>/` ghi bởi R-INT vào nhánh bảo vệ; thư mục là vùng ghi mới (vá [PLAN §2.1] ở §13.4) | **U**; VERIFY-BEFORE-USE |
| 7 | Dùng ở `prod-like` | công cụ phát hành bơm `HCOS_IMAGE_<DỊCH VỤ>` và `HCOS_IMAGE_DIGEST` từ manifest; manifest của mỗi run ghi `(code_sha, dataset, seed)` cùng digest tệp khóa và image ([01 §11.7]) | **T** |

#### 12.8.4 Lịch, thời hạn xử lý và nhịp nâng cấp

| # | Hạng mục | Giá trị khởi điểm | Nhãn |
|---|---|---|---|
| 1 | Job hằng ngày | `supply` ở chế độ `--all` và `secret-scan` chế độ `history`, bắt đầu 20:00 UTC (03:00 giờ Việt Nam); job này **nạp bản chụp** cơ sở dữ liệu lỗ hổng cho các job PR dùng trong 24 giờ kế tiếp | **U**; VERIFY-BEFORE-USE |
| 2 | Job `bench` | theo lịch hằng tuần và trước cổng pha (báo cáo, không chặn) | **U**; VERIFY-BEFORE-USE |
| 3 | Thời hạn xử lý lỗ hổng mới ở nhánh bảo vệ | `critical`: nhận trong 1 ngày làm việc và vá hoặc xin ngoại lệ trong 3 ngày; `high`: trong 7 ngày; mức thấp hơn: gom vào đợt nâng cấp tháng | **U**; VERIFY-BEFORE-USE |
| 4 | Nhịp nâng cấp | một PR gom bản vá và bản nhỏ mỗi hệ sinh thái vào ngày làm việc đầu tiên của tháng; mỗi bản lớn một PR riêng theo điều kiện §1.7; cấm tự hợp nhất | **U**; VERIFY-BEFORE-USE |
| 5 | Nâng cấp bảo mật khẩn | PR riêng ngay khi `dep-scan` báo bản vá cho lỗ hổng `high` hoặc `critical`; qua cổng như mọi PR | **T** |

### 12.9 Chọn công cụ và việc phải làm ở P0-DEV-04 và P1-SEC-02

Tiêu chí chọn (một công cụ mỗi vai ở §1.6; chạy **cả hai** ứng viên của một vai trên khung kho và một image mẫu, ghi EV: số phát hiện, thời gian chạy, dương tính giả):

| # | Tiêu chí | Đạt khi | Nhãn |
|---|---|---|---|
| 1 | Giấy phép và duy trì | giấy phép nằm trong `licenses.allow` hoặc là công cụ chạy rời không liên kết vào mã; có phát hành trong 12 tháng (§1.5 hàng 2) | **U** |
| 2 | Chạy trong image CI pin digest | có image hoặc nhị phân phát hành cố định theo phiên bản | **U** |
| 3 | Chế độ bản chụp cơ sở dữ liệu | chạy được với cơ sở dữ liệu đã tải trước, không gọi mạng ở lúc quét (§12.1.1 hàng 12) | **U** |
| 4 | Đầu ra | JSON hoặc SARIF ánh xạ được sang bản ghi `rule`, `path`, `line`, `message`, `std` ([CODING_STANDARDS §12.0 hàng 5]) | **U** |
| 5 | SBOM | đọc và ghi CycloneDX JSON từ 1.6 trở lên | **U** |
| 6 | Telemetry | không gửi dữ liệu ra ngoài theo mặc định hoặc tắt được (§1.5 hàng 6) | **U** |

| # | Việc | Kết quả phải có | Liên quan |
|---|---|---|---|
| 1 | Đo `npm --version` đi kèm Node đã pin và kiểm `min-release-age`, `allow-git`, `allow-remote` ở bản đó (P0-DEV-01) | EV; sửa hàng 6 và 8 của §12.3.3 nếu khóa chưa có | §12.3.3 |
| 2 | Kiểm `npm rebuild` có theo `ignore-scripts` của `.npmrc` không, bằng một gói thử có `postinstall` | EV; chốt đường A hay chuyển ADR sang đường B | §12.3.4 |
| 3 | Dựng `pin-check`, `dep-scan`, `secret-scan` theo §12.4 đến §12.6; tên trường `hasInstallScript` kiểm trên khóa thật | ba tệp cấu hình và ba công cụ chạy trên khung; mã thoát 2 khi cấu hình sai | §12.4 đến §12.6 |
| 4 | Chọn công cụ quét image, quét bí mật, bộ sinh SBOM theo tiêu chí ở trên | EV so sánh; bảng §1.6 cập nhật | §1.6 |
| 5 | Hiệu chỉnh `entropy_threshold` và mẫu `rules` trên lịch sử kho; ghi danh sách dương tính giả đã duyệt | số dương tính giả ≤ 1 mỗi 1000 dòng đổi (**U**) | §12.6 |
| 6 | Đo số lỗ hổng `high` và `critical` chưa có bản vá của image nền đã pin; chốt cách xử lý lớp hệ điều hành | EV; cập nhật điểm mở ở §13.5 | §12.7 |
| 7 | Chốt nền tảng CI theo §12.8.1; viết đồ thị job, bộ nhớ đệm, lịch, bản chụp cơ sở dữ liệu | CI xanh trên khung; TST-DOC-04, TST-SEC-05, TST-SEC-09 chạy | §12.8 |
| 8 | Dựng `release` ở dạng chạy thử không đẩy image | manifest và SBOM sinh đúng; thiếu điều kiện ⇒ dừng | §12.8.3 |
| 9 | Đo ngân sách thời gian từng job, thay số **U** ở §12.8.2 | EV | §12.8.2 |
| 10 | Ghi EV cho mọi hàng **U** đã kiểm; hàng chưa kiểm giữ **U** và vào sổ ở §13.2 | sổ cập nhật | §13.2 |

### 12.10 Kiểm chứng

Ca kiểm **chưa có ID ở [09]** được ghi ở §13.5 để [09] cấp ID; cột "Kiểm" gọi chúng bằng mô tả.

| # | Kiểm | Mục tiêu | Đạt khi | Chạy ở | Nhãn |
|---|---|---|---|---|---|
| 1 | TST-DOC-04 | pin chính xác và tệp khóa | `pin-check` xanh trên kho; thêm thử một phụ thuộc có `^` hoặc thẻ `latest` ⇒ đỏ; xóa `package-lock.json` ⇒ đỏ | supply / G0 | **T** |
| 2 | TST-SEC-09 | chuỗi cung ứng và container | `dep-scan` xanh trên kho; gói thử có lỗ hổng `high` đã biết ⇒ đỏ; ngoại lệ hết hạn ⇒ đỏ; ngoại lệ còn hạn ⇒ xanh kèm dòng cảnh báo; giấy phép `deny` hoặc không rõ ⇒ đỏ | supply / G0 | **T**; ngưỡng **U** |
| 3 | TST-SEC-05 | bí mật không lọt vào kho và sản phẩm dựng | `secret-scan` ở chế độ `diff`, `history` và `image` bắt được chuỗi mẫu của từng quy tắc (khóa API, khóa riêng PEM, JWT, chuỗi kết nối có mật khẩu) đặt thử vào diff, lịch sử và layer; tệp trong `block_paths` bị chặn; chuỗi mồi trong `**/tests/fixtures/canary/**` không bị báo; ghi danh sách dương tính giả đã duyệt | supply / G0 | **T** |
| 4 | ca kiểm mới: cổng script cài đặt | §12.3.4 và §12.4.2 hàng 6 | thêm một gói có `postinstall` mà không có trong `allow_scripts` ⇒ `pin-check` đỏ; thêm mục kèm lý do ⇒ xanh; `npm ci` với script bị chặn vẫn qua `unit` | supply / G0 | **U**; VERIFY-BEFORE-USE |
| 5 | ca kiểm mới: nguồn phụ thuộc | §12.4.2 hàng 5 | phụ thuộc trỏ git, tarball URL hay `resolved` ngoài `registries` ⇒ đỏ | supply / G0 | **T** |
| 6 | ca kiểm mới: cài theo khóa | §12.3.2 | sửa `package.json` mà không cập nhật khóa ⇒ `npm ci` lỗi; sửa `pyproject.toml` mà không khóa lại ⇒ `uv sync --locked` lỗi | supply / G0 | **T**; **W** |
| 7 | ca kiểm mới: pin image | §12.4.2 hàng 3 | `FROM` thiếu digest, thẻ `latest`, `image:` bên thứ ba thiếu digest ⇒ `infra-lint` hoặc `pin-check` đỏ ở mọi tổ hợp môi trường và hồ sơ (§4.14) | supply / G0 | **T** |
| 8 | ca kiểm mới: SBOM | §12.5.3 | mỗi image phát hành có SBOM qua lược đồ CycloneDX, `specVersion` từ 1.6, có thành phần, thành phần gốc mang `HCOS_CODE_SHA`; SHA-256 trong manifest khớp tệp | supply / G1 | **T** |
| 9 | ca kiểm mới: manifest phát hành | §12.8.3 | manifest đủ khóa; digest khớp image trên kho; `lockfiles` khớp SHA-256 hiện có; `release` từ commit ngoài nhánh bảo vệ hoặc khi có `required_checks` đỏ ⇒ từ chối | integration / G1 | **T** |
| 10 | TST-DET-01 (quan sát phần manifest) | truy vết bản dựng của run | manifest run ghi `code_sha`, digest image và băm tệp khóa; thiếu digest ⇒ `unpinned_image` | integration / G1 | **T** |
| 11 | ca kiểm mới: đóng-khi-lỗi | [CODING_STANDARDS §12.0 hàng 4] | xóa hoặc làm hỏng `pin-check.yaml`, `dep-scan.yaml`, `secret-scan.yaml` (thiếu khóa, khóa lạ, `schema_version` lạ) ⇒ mã thoát 2 và CI đỏ | supply / G0 | **T** |
| 12 | ca kiểm mới: kiểm bí mật thật | §12.6.2 | đặt một khóa mẫu hợp lệ về định dạng vào diff ⇒ đỏ và **không** gỡ được bằng `allow` | supply / G0 | **T** |
| 13 | ca kiểm mới: bản chụp cơ sở dữ liệu | §12.1.1 hàng 12 | bản chụp cũ hơn 72 giờ ⇒ `supply` đỏ ở bước 0; cùng kho và cùng bản chụp ⇒ cùng kết quả | supply / G0 | **U**; VERIFY-BEFORE-USE |
| 14 | ca kiểm mới: bộ nhớ đệm CI | §12.8.1 hàng 6 | job PR không ghi được vào đệm dùng ở nhánh bảo vệ (rà cấu hình nền tảng, R-REV) | rà soát | **U**; VERIFY-BEFORE-USE |
| 15 | ca kiểm mới: job hằng ngày | §12.8.4 hàng 1 | lần chạy hằng ngày gần nhất không quá 36 giờ; sổ vận hành [13] ghi cách kiểm bằng tay (MVP không có kênh báo, §11.6.1 hàng 7) | rà soát | **U**; VERIFY-BEFORE-USE |

## 13. Quyết định phát sinh, bản vá, điểm mở và phụ lục

Chương này gom những việc mà §0–§12 cần nhưng không tự quyết hoặc không tự định nghĩa được: sổ giá trị **U** (§13.2), sổ biến môi trường (§13.3), bản vá cho tài liệu khác và cho chính tài liệu này (§13.4), điểm mở, ca kiểm chưa có ID và phạm vi mở rộng của ID có sẵn (§13.5), đề xuất quyết định kiến trúc (§13.6) và bảng kiểm chứng của chương (§13.7). Hai sổ ở §13.2 và §13.3 là phụ lục tra cứu. Tài liệu [14] nhận §13.6 và các dòng của §13.4.1 gửi cho [14]; tài liệu [09] nhận §13.5.2 và §13.5.3; tài liệu [13] nhận hai danh mục ở §13.4.1 hàng 25.

Chương **không định nghĩa ID nào**: ID TST do [09], ADR do [14], mã lỗi `E-*` và số hiệu điểm cuối do [01], MET, ALR do [13], STD do [CODING_STANDARDS], RUL do [AGENTS_RULES] cấp (RUL-12, RUL-18). Chỗ nào cần nhắc một thứ chưa có ID, văn bản dùng mô tả: "đề xuất ADR mới", "ca kiểm mới", "ID do [09] cấp". Con số nêu ở đây là **C** (đếm bằng tập lệnh, đọc ngày 2026-11-26) nếu không ghi nhãn khác; mặc định tạm thời ở §13.5.1 là điểm xuất phát chưa đo, đóng theo cột "Cách đóng". Nhãn **T**, **W**, **U** theo §0.

### 13.1 Phạm vi và nguyên tắc

#### 13.1.1 Nguyên tắc

| # | Nguyên tắc | Nội dung | Căn cứ |
|---|---|---|---|
| 1 | Sổ đối chiếu, không phải nơi định nghĩa | mọi biến "đề xuất ở §13.3" trong §4–§12 đã có hàng định nghĩa ở §3 hoặc §4.2; chương này chỉ liệt kê lại để người đọc tìm được; thêm biến mới vẫn theo §3.1 mục 5 (hàng ở §3 trước, mã sau) | §3.1; RUL-12 |
| 2 | Tài liệu chủ giữ ID | chương này không cấp ID; ca kiểm, ADR, mã lỗi, điểm cuối do tài liệu chủ cấp; trong lúc chờ, văn bản của 03 gọi chúng bằng mô tả | RUL-18 |
| 3 | Bản vá đi qua yêu cầu thay đổi | mọi dòng ở §13.4.1 và §13.4.3 là đề xuất; tài liệu đích chỉ đổi qua CR do R-ARCH lập và R-INT hợp nhất; 03 không sửa tài liệu khác từ chương này | RUL-22 |
| 4 | Điểm mở luôn có mặc định | mỗi điểm mở ở §13.5.1 có hành vi mặc định dùng được ngay, người quyết, hạn và cách đóng; không điểm mở nào chặn một task | §0 |
| 5 | Đóng bằng bằng chứng | điểm mở hoặc hàng **U** chỉ đóng khi có EV (số đo, trang tài liệu công khai kèm URL và ngày, hoặc quyết định của R-HUM); bảng gốc đổi nhãn và sổ ở đây cập nhật trong cùng một PR | RUL-13; RUL-30 |
| 6 | Số liệu sinh bằng tập lệnh | các bảng ở §13.2 và §13.3 sinh từ nội dung các chương, không gõ tay; sửa chương nào thì tính lại (kiểm ở §13.7 hàng 1 và 2) | §13.7 |

#### 13.1.2 Bốn trạng thái

| # | Trạng thái | Nghĩa | Ai chuyển | Nơi ghi ở chương này |
|---|---|---|---|---|
| 1 | `đã áp dụng` | thay đổi đã nằm trong §0–§12 hoặc trong tệp cấu hình của 03; ghi lại để người đọc bản cũ tìm ra | R-ARCH | §13.3.4, §13.4.2 |
| 2 | `đề xuất` | cần tài liệu chủ khác chấp nhận; chưa có hiệu lực ở đó | tài liệu chủ, qua CR | §13.4.1, §13.4.3, §13.5.2, §13.5.3, §13.6 |
| 3 | `mở` | chưa quyết; có mặc định tạm thời | người quyết ở cột "Người quyết" | §13.5.1 |
| 4 | `bác` | đã xem xét và không làm; ghi lý do để khỏi đề xuất lại | R-ARCH | §13.3.5 |

#### 13.1.3 Người quyết

| # | Vai | Quyết | Ví dụ ở chương này |
|---|---|---|---|
| 1 | R-HUM | phạm vi sản phẩm, rủi ro chấp nhận, chữ ký cổng G0…G5, ADR | MFA trước G4; sao lưu ngoài máy; WAF ở `edge` |
| 2 | R-ARCH | hợp đồng, ID, bản vá tài liệu, ADR dự thảo, EV | §13.4.1; phân loại ca kiểm ở §13.5.2 |
| 3 | R-DEV | công cụ, Compose, CI, quan sát, sao lưu theo số đo | điểm mở của §11 và §12; dump time-series |
| 4 | R-BE | `svc-api`, `svc-ingest`, xác thực, giới hạn | cửa sổ giới hạn tốc độ; ân hạn làm mới token |
| 5 | R-SIM | lõi mô phỏng | tiếp tục run khi `code_sha` khác |
| 6 | R-DATA | nguồn, giấy phép, thời hạn giữ dữ liệu thô | thời hạn thô theo nguồn |
| 7 | R-REV | rà soát bảo mật và chuỗi cung ứng | dò email ở đăng ký; ngoại lệ lỗ hổng |
| 8 | R-INT | hợp nhất bản vá, trạng thái task | thứ tự ở §13.4.4 |

### 13.2 Sổ giá trị U

Mọi giá trị **U** của 03 nằm ở bảng gốc của từng chương; sổ này chỉ đếm và chỉ ra nơi đóng. Giá trị **U** là điểm xuất phát của cấu hình, không phải kết quả đo, và chưa đóng thì không được dùng làm giá trị chạy thật của tham số mô hình (RUL-13).

#### 13.2.1 Thống kê theo chương

| # | Chương | Hàng bảng | Hàng U | Hàng VERIFY-BEFORE-USE | Hàng cần đóng | Dòng văn xuôi nhắc U | Tác vụ nêu nhiều nhất ở hàng U |
|---|---|---|---|---|---|---|---|
| 1 | §0 Điều khiển tài liệu | 43 | 0 | 0 | 0 | 1 | – |
| 2 | §1 Bảng pin phiên bản và công cụ | 97 | 31 | 1 | 31 | 2 | P1-OBS-01 (6), P0-DEV-01 (4), P1-UI-01 (2) |
| 3 | §2 Bố cục kho mã (monorepo) | 42 | 1 | 0 | 1 | 0 | P0-DEV-03 (1) |
| 4 | §3 Cấu hình và biến môi trường | 279 | 98 | 0 | 98 | 2 | P1-AUT-01 (1), P1-UI-02 (1) |
| 5 | §4 Docker Compose | 264 | 29 | 0 | 29 | 4 | P1-DEV-01 (3), P1-OBS-01 (3), P0-DEV-02 (2) |
| 6 | §5 MySQL | 239 | 21 | 2 | 21 | 2 | P1-DB-04 (1) |
| 7 | §6 MongoDB | 97 | 31 | 2 | 31 | 3 | P1-DB-02 (1) |
| 8 | §7 Redis, bus sự kiện, outbox và giao thức | 182 | 29 | 17 | 29 | 4 | P1-BUS-01 (1) |
| 9 | §8 Bảo mật ở mức tham số | 223 | 23 | 11 | 23 | 5 | P1-AUT-01 (2) |
| 10 | §9 Mã lỗi, giới hạn tốc độ, timeout, ngắt mạch | 276 | 26 | 4 | 26 | 7 | P1-BUS-01 (1), P1-API-01 (1) |
| 11 | §10 Lưu giữ, sao lưu, định dạng artifact, checkpoint và dọn dẹp | 342 | 51 | 47 | 51 | 8 | P2-SIM-01 (1) |
| 12 | §11 Quan sát: log, vết, metric và cảnh báo | 558 | 109 | 66 | 109 | 12 | P1-OBS-01 (4), P1-UI-01 (1) |
| 13 | §12 Chuỗi cung ứng, bí mật và CI | 193 | 70 | 38 | 70 | 6 | P0-DEV-04 (4), P0-DEV-01 (2), P1-DEV-01 (1) |
| 14 | §13 Quyết định phát sinh, bản vá, điểm mở và phụ lục | – | – | – | – | – | không tính (§13.2.2 hàng 5) |
| 15 | **Tổng §0 đến §12** | 2835 | 519 | 188 | 519 | 56 | – |

Tổng cộng 2835 hàng bảng, trong đó 519 hàng cần đóng (18,3 %). Mọi hàng có VERIFY-BEFORE-USE (188 hàng) đều đã là hàng U, nên số hàng cần đóng bằng số hàng U. Ba chương nhiều hàng cần đóng nhất: §11 (109 hàng), §3 (98 hàng), §12 (70 hàng). Chương không có hàng cần đóng: §0.

Có 56 dòng văn xuôi nhắc U hoặc VERIFY-BEFORE-USE; chúng lặp lại điều kiện của hàng bảng gốc và không tính vào số hàng cần đóng. Chỉ 57 trên 519 hàng cần đóng (11,0 %) tự nêu tác vụ đóng ở chính hàng; các hàng còn lại đóng theo bảng ở §13.2.3. Mọi tác vụ được nêu đều có trong [PLAN] (230 tác vụ, 0 tác vụ lạ).

#### 13.2.2 Cách đếm

| # | Đại lượng | Cách đếm | Nhãn |
|---|---|---|---|
| 1 | Hàng bảng | dòng bắt đầu bằng dấu gạch đứng và không phải dòng kẻ phân cách; mỗi bảng có một hàng tiêu đề và hàng đó tính vào tổng | **C** |
| 2 | Hàng U | hàng bảng chứa chuỗi `**U**` ở bất kỳ ô nào | **C** |
| 3 | Hàng VERIFY-BEFORE-USE | hàng bảng chứa chuỗi `VERIFY-BEFORE-USE` | **C** |
| 4 | Dòng văn xuôi có U | dòng không phải hàng bảng nhưng chứa `**U**` hoặc `VERIFY-BEFORE-USE` | **C** |
| 5 | Phạm vi chương | từ tiêu đề `## N.` đến tiêu đề cùng mức kế tiếp; chỉ chương 0 đến 12; chương 13 không tính vì phải nhắc lại chính các chuỗi bị đếm | **C** |
| 6 | Giới hạn của phép đếm | hàng có nhiều giá trị U vẫn tính một; số này đo **số hàng cần đóng**, không đo số con số; bảng ở §13.3.3 không mang nhãn in đậm để khỏi đếm hai lần hàng gốc | **C** |

#### 13.2.3 Tác vụ đóng theo chương

| # | Chương | Tác vụ đóng | Việc đo hoặc đọc để đóng |
|---|---|---|---|
| 1 | §1 Bảng pin | P0-DEV-01; công cụ chuỗi cung ứng ở §1.6: P0-DEV-04 | chạy `--version` từng công cụ, đọc ngày phát hành và vòng đời trên nguồn chính thức (RUL-30); đổi **U** thành **W** kèm URL và ngày |
| 2 | §2 Bố cục kho mã | P0-DEV-03 | dựng khung theo §2 và chạy `owner-check`, `import-graph` trên cây thật |
| 3 | §3 Cấu hình | đóng cùng chương dùng biến (§4 đến §12); hàng chỉ có ở §3.3, §3.9, §3.11: P1-DEV-01 | khởi động từng service với giá trị khởi điểm; lược đồ cấu hình từ chối giá trị sai |
| 4 | §4 Docker Compose | P1-DEV-01; tài nguyên và thời hạn khởi động: P0-DEV-02 | `compose up` trên máy tham chiếu từ trạng thái sạch; ghi thời gian và dung lượng |
| 5 | §5 MySQL | P1-DB-01 (lược đồ, quyền); P1-DB-04 (`hcos_ingest`); tương thích MySQL 9.7: P1-DB-03 | chạy migration lên và xuống; kiểm quyền từng tài khoản (TST-SEC-01) |
| 6 | §6 MongoDB | P1-DB-02 | spike MongoDB 8.0: time-series, 2dsphere, TTL, change streams, độ chi tiết vùng chứa (bucket), BM-DB-01 |
| 7 | §7 Redis, bus, outbox | P1-BUS-01 | đo bus Redis Streams; kiểm ACL từng tài khoản; kiểm trần `MAXLEN` |
| 8 | §8 Bảo mật | P1-AUT-01 (Argon2id, client Redis); P1-SEC-01 (ánh xạ ASVS) | đo thời gian và bộ nhớ băm trên máy tham chiếu; chạy từng hàng của ma trận §8.13 |
| 9 | §9 Mã lỗi, giới hạn, ngắt mạch | P1-API-01; đo ở G1 bằng BM-API-01; thử lại nguồn: P1-ING-01 | tải mẫu qua các lớp L1 đến L5, lan truyền thời hạn, ngắt mạch |
| 10 | §10 Lưu giữ, sao lưu, checkpoint | P9-DEV-01 | thử khôi phục từ bộ sao lưu thật; chạy bộ quét trên dữ liệu mẫu; đo dung lượng |
| 11 | §11 Quan sát | P1-OBS-01 | chọn phiên bản OpenTelemetry và collector; đo chi phí quan sát bằng BM-API-01 bật và tắt |
| 12 | §12 Chuỗi cung ứng và CI | P0-DEV-04; P1-SEC-02 | dựng CI khung; chạy `pin-check`, `dep-scan`, `secret-scan` trên kho; đo thời gian từng job |

§0 không có hàng U nên không cần tác vụ đóng. Tác vụ ở cột 3 là mặc định; một hàng gốc có thể ghi tác vụ khác ở cột "Nguồn" hoặc "Nhãn" của chính nó và hàng gốc luôn thắng.

#### 13.2.4 Quy trình đóng một hàng U

| # | Bước | Việc | Ra |
|---|---|---|---|
| 1 | Chọn hàng | mở bảng gốc, xác định tác vụ đóng (§13.2.3) và người thực hiện | một PR gắn task |
| 2 | Đo hoặc đọc | chạy lệnh đo trên máy tham chiếu hoặc mở trang tài liệu công khai; ghi lệnh hoặc URL và ngày | số đo hoặc trích dẫn |
| 3 | Ghi bằng chứng | R-ARCH cấp EV cho kết quả và dẫn EV trong hàng gốc | EV mới |
| 4 | Đổi nhãn | ở bảng gốc: **U** thành **T**, **W** hoặc **C**; bỏ VERIFY-BEFORE-USE; nếu số đo khác giá trị khởi điểm thì đổi giá trị trong cùng PR và trong `.env.example` (§3.13) | hàng gốc đã đóng |
| 5 | Tính lại sổ | chạy lại tập lệnh đếm (§13.7 hàng 1); số hàng U của chương giảm | §13.2.1 mới |
| 6 | Rà và hợp nhất | R-REV rà; R-INT hợp nhất | PR đã merge |

### 13.3 Sổ biến môi trường

Sổ ghi biến `HCOS_*` còn đứng sau khi viết xong §4–§12. Bản nháp §0–§9 (ngày 2026-11-14) có 155 biến; bản nháp §0–§10 đã gửi ngày 2026-11-20 có 192 biến; bản hiện tại có 195.

#### 13.3.1 Kiểm kê

| # | Đại lượng | Số | Cách đếm hoặc ghi chú |
|---|---|---|---|
| 1 | Biến `HCOS_*` có hàng định nghĩa (tên không lặp) | 195 | hàng bảng có ô đầu là tên biến trong dấu huyền ở §3 và §4.2; 155 ở bản nháp §0–§9, 192 ở bản gửi ngày 2026-11-20 |
| 2 | trong đó ở bảng của §3 | 184 | mục 3.3 đến 3.9 và 3.11 (§13.3.2) |
| 3 | trong đó ở bảng biến nội suy của Compose (§4.2) | 11 | chỉ Compose đọc khi ghép tệp; không vào container |
| 4 | Hàng định nghĩa thô (kể cả lặp) | 200 | 5 tên có hai hàng: `HCOS_REDIS_USERNAME`, `HCOS_MYSQL_DATABASE`, `HCOS_MYSQL_USER`, `HCOS_MYSQL_MIGRATE_USER` ở bảng "Theo service" của §3.4, `HCOS_LOG_LEVEL` ở bảng khác biệt giữa bốn môi trường của §3.11; hàng thứ hai chỉ nêu giá trị theo service hoặc theo môi trường và không mâu thuẫn hàng chung (kiểm ở §13.7 hàng 2) |
| 5 | Biến thuộc nhóm `HCOS_RETENTION_` | 20 | 7 có ở bản nháp §0–§9 và 13 thêm; bảng §3.8 |
| 6 | Biến có hàng gốc mang nhãn U | 98 | hàng chứa chuỗi in đậm U (§13.2.2 hàng 2) |
| 7 | Biến có hàng gốc không mang nhãn U | 97 | giá trị là quy ước đặt tên, hằng số đã kiểm hoặc nhãn T ở chỗ khác của hàng |
| 8 | Hằng số của bên thứ ba và hằng số chuẩn ở §3.10 | 21 | ô đầu có dấu huyền nhưng không có tiền tố `HCOS_`; không phải biến cấu hình của hệ thống |
| 9 | Tên nhóm tiền tố dùng trong chương 0 đến 12 | 17 | token kết thúc bằng dấu gạch dưới, ví dụ `HCOS_API_` và `HCOS_RETENTION_`; chỉ là tên nhóm, công cụ kiểm biến cho phép |

#### 13.3.2 Biến theo mục

| # | Mục | Nhóm biến | Số biến | Thêm so với bản nháp §0–§9 | Hàng mang nhãn U |
|---|---|---|---|---|---|
| 1 | §3.3 | Nhóm chung (mọi service) | 7 | 0 | 1 |
| 2 | §3.4 | Kết nối dữ liệu: Redis, MySQL, MongoDB | 31 | 1 | 13 |
| 3 | §3.5 | `svc-api` | 69 | 19 | 35 |
| 4 | §3.6 | `svc-ingest` | 13 | 1 | 7 |
| 5 | §3.7 | `svc-sim` và `svc-cortex` | 27 | 4 | 11 |
| 6 | §3.8 | Bus dùng chung và lưu giữ | 30 | 14 | 28 |
| 7 | §3.9 | Cấu hình công khai cho trình duyệt (`web`, `ops-console`) | 7 | 0 | 1 |
| 8 | §4.2 | Biến nội suy của Compose | 11 | 1 | 2 |
| 9 | **Tổng** | | 195 | 40 | 98 |

#### 13.3.3 Bốn mươi biến thêm so với bản nháp §0–§9

Bốn mươi biến sinh ra khi bản viết lại của một chương cần một giới hạn riêng mà §3 chưa có. Cột "Dùng đầu tiên ở" là chương đầu tiên nhắc biến sau hàng định nghĩa; cột "Có ở bản 11-20" cho biết bản nháp đã gửi ngày 2026-11-20 đã có biến này hay chưa. Cột "Nhãn" ghi chữ cái không in đậm vì đây là bản sao của hàng gốc (§13.2.2 hàng 6). Giá trị trích nguyên từ hàng gốc, bỏ nhãn. Dấu – ở cột "Dùng đầu tiên ở" nghĩa là biến chưa được nhắc ở chỗ nào khác ngoài hàng định nghĩa (biến nội suy của Compose, chỉ Compose đọc); dấu – ở cột "Nhãn" nghĩa là hàng gốc không mang nhãn.

| # | Chương dùng đầu tiên | Số biến |
|---|---|---|
| 1 | §5 | 1 |
| 2 | §7 | 3 |
| 3 | §8 | 3 |
| 4 | §9 | 18 |
| 5 | §10 | 11 |
| 6 | §11 | 3 |
| 7 | – (chỉ có hàng định nghĩa) | 1 |
| 8 | **Tổng** | 40 |

| # | Biến | Mục | Kiểu | `dev` | `prod-like` | Nhãn | Dùng đầu tiên ở | Có ở bản 11-20 |
|---|---|---|---|---|---|---|---|---|
| 1 | `HCOS_API_BACKUP_STATUS_URL` | §3.5 | url | trống | `http://backup:6010` | U | §11 | không |
| 2 | `HCOS_API_CIRCUIT_ERROR_RATIO` | §3.5 | float [0, 1] | 0.5 | 0.5 | U | §9 | có |
| 3 | `HCOS_API_CIRCUIT_MIN_CALLS_COUNT` | §3.5 | int | 20 | 20 | U | §9 | có |
| 4 | `HCOS_API_CIRCUIT_OPEN_S` | §3.5 | int | 30 | 30 | U | §9 | có |
| 5 | `HCOS_API_CIRCUIT_PROBE_COUNT` | §3.5 | int | 3 | 3 | U | §9 | có |
| 6 | `HCOS_API_CIRCUIT_WINDOW_S` | §3.5 | int | 30 | 30 | U | §9 | có |
| 7 | `HCOS_API_CORTEX_ROUTE_DEADLINE_MS` | §3.5 | int | 40000 | 40000 | U | §9 | có |
| 8 | `HCOS_API_DEADLINE_MARGIN_MS` | §3.5 | int | 500 | 500 | U | §9 | có |
| 9 | `HCOS_API_PROBE_INTERVAL_S` | §3.5 | int | 15 | 15 | U | §11 | không |
| 10 | `HCOS_API_PROBE_TIMEOUT_MS` | §3.5 | int | 1000 | 1000 | U | §11 | không |
| 11 | `HCOS_API_UPSTREAM_ATTEMPTS_COUNT` | §3.5 | int | 2 | 2 | U | §9 | có |
| 12 | `HCOS_API_UPSTREAM_BACKOFF_BASE_MS` | §3.5 | int | 500 | 500 | U | §9 | có |
| 13 | `HCOS_API_UPSTREAM_BACKOFF_CAP_MS` | §3.5 | int | 2000 | 2000 | U | §9 | có |
| 14 | `HCOS_API_WS_SEND_QUEUE_MAX_COUNT` | §3.5 | int | 16 | 16 | U | §7 | có |
| 15 | `HCOS_AUTH_HASH_CONCURRENCY_COUNT` | §3.5 | int | 2 | 2 | U | §8 | có |
| 16 | `HCOS_AUTH_PASSWORD_MAX_LENGTH_COUNT` | §3.5 | int | 128 | 128 | U | §8 | có |
| 17 | `HCOS_AUTH_PASSWORD_MIN_LENGTH_COUNT` | §3.5 | int | 12 | 12 | U | §8 | có |
| 18 | `HCOS_BUS_ENVELOPE_MAX_BYTES` | §3.8 | int | 65536 | 65536 | U | §7 | có |
| 19 | `HCOS_IMAGE_BACKUP` | §4.2 | như trên | không đặt | bắt buộc khi hồ sơ `backup` hoặc `restore` bật | – | – | có |
| 20 | `HCOS_ING_RETRY_CAP_MS` | §3.6 | int | 60000 | 60000 | U | §9 | có |
| 21 | `HCOS_MONGO_QUERY_MAX_TIME_MS` | §3.4 | int | 10000 | 10000 | U | §9 | có |
| 22 | `HCOS_RETENTION_BACKUP_DAYS` | §3.8 | int | 14 | 14 | U | §10 | có |
| 23 | `HCOS_RETENTION_BACKUP_MIN_COUNT` | §3.8 | int | 3 | 3 | U | §10 | có |
| 24 | `HCOS_RETENTION_BATCH_COUNT` | §3.8 | int | 1000 | 1000 | U | §10 | có |
| 25 | `HCOS_RETENTION_DEDUPE_DAYS` | §3.8 | int | 90 | 90 | U | §10 | có |
| 26 | `HCOS_RETENTION_DISK_HARD_RATIO` | §3.8 | float [0, 1] | 0.97 | 0.97 | U | §9 | có |
| 27 | `HCOS_RETENTION_DISK_STOP_RATIO` | §3.8 | float [0, 1] | 0.90 | 0.90 | U | §9 | có |
| 28 | `HCOS_RETENTION_DISK_WARN_RATIO` | §3.8 | float [0, 1] | 0.80 | 0.80 | U | §10 | có |
| 29 | `HCOS_RETENTION_INTERIM_DAYS` | §3.8 | int | 14 | 14 | U | §10 | có |
| 30 | `HCOS_RETENTION_ORPHAN_AGE_H` | §3.8 | int | 24 | 24 | U | §10 | có |
| 31 | `HCOS_RETENTION_PASS_MAX_S` | §3.8 | int | 1800 | 1800 | U | §10 | có |
| 32 | `HCOS_RETENTION_PURGE_MAX_COUNT` | §3.8 | int | 100 | 100 | U | §10 | có |
| 33 | `HCOS_RETENTION_RAW_DAYS` | §3.8 | int | 180 | 180 | U | §10 | có |
| 34 | `HCOS_RETENTION_SWEEP_ENABLED` | §3.8 | bool | `true` | `true` | U | §10 | có |
| 35 | `HCOS_RL_WS_MESSAGE_PER_MIN` | §3.5 | int | 600 | 600 | U | §9 | có |
| 36 | `HCOS_SIM_CORTEX_BREAKER_FAILURES_COUNT` | §3.7 | int | 3 | 3 | U | §9 | có |
| 37 | `HCOS_SIM_CORTEX_BREAKER_OPEN_S` | §3.7 | int | 30 | 30 | U | §9 | có |
| 38 | `HCOS_SIM_RUN_DISK_QUOTA_MIB` | §3.7 | int | 4096 | 4096 | U | §9 | có |
| 39 | `HCOS_SIM_SPOOL_MAX_S` | §3.7 | int | 60 | 60 | U | §7 | có |
| 40 | `HCOS_USER_JWT_FAMILY_MAX_TTL_S` | §3.5 | int | 2592000 | 2592000 | U | §5 | có |

#### 13.3.4 Giá trị khởi điểm đã đổi

So với bản nháp đã gửi ngày 2026-11-20, một giá trị khởi điểm đổi (`đã áp dụng`):

| # | Biến | Mục | Giá trị cũ | Giá trị mới | Lý do |
|---|---|---|---|---|---|
| 1 | `HCOS_OTEL_TRACE_SAMPLE_RATIO` | §3.3 | `prod-like` = 0.1 | `prod-like` = 1.0 | tỉ lệ ở SDK nhỏ hơn 1 làm collector không bao giờ thấy các vết lỗi đã bị bỏ trước khi tới nó, nên lấy mẫu đuôi (§11.4.3) vô nghĩa; hạ tỉ lệ chỉ là van khẩn cấp khi đo được chi phí SDK đáng kể (§11.7) |

Ba biến thêm sau bản gửi ngày 2026-11-20 đều thuộc nhóm thăm dò hạ tầng của §11.5.4 (cột cuối bảng ở §13.3.3).

#### 13.3.5 Biến bị bác

Bốn biến được đề xuất lúc lập kế hoạch viết §11 và §12 bị bác. Tên ghi không kèm tiền tố nhóm `HCOS_` để không ai nhầm là biến còn hiệu lực; ghép tiền tố vào là ra tên đã đề xuất.

| # | Tên đề xuất (sau tiền tố `HCOS_`) | Lý do bác | Thay bằng | Nơi |
|---|---|---|---|---|
| 1 | `OTEL_LOG_RETENTION_DAYS` | cùng điều khiển một thứ với `HCOS_RETENTION_APPLOG_DAYS` = 14 ngày; hai biến cho một việc sẽ lệch nhau | dùng biến có sẵn | §10.1.2 |
| 2 | `OTEL_TRACE_TAIL_RATIO` | collector đọc tệp cấu hình của nó, không đọc biến `HCOS_*`; tỉ lệ giữ vết thường là tham số của chính sách lấy mẫu đuôi | tham số trong tệp cấu hình collector | §11.4.3 |
| 3 | `OTEL_EXPORT_TIMEOUT_S` | SDK đã có biến chuẩn cho việc này; thêm tên riêng là thêm một tên cho cùng một thứ và sai đơn vị chuẩn (mili-giây) | `OTEL_EXPORTER_OTLP_TIMEOUT` và nhóm `OTEL_BSP_*` là hằng số ở §3.10 (nhãn **T**) | §3.10 |
| 4 | `OPS_SBOM_REQUIRED` | nhóm tiền tố `OPS` thuộc cấu hình của `ops-console`; SBOM là việc của chuỗi dựng, không phải của giao diện | không có công tắc: SBOM luôn bắt buộc ở job `release` (§12.8.3 hàng 3); định dạng và phạm vi ở khóa `sbom.format` và `sbom.scope` của `dep-scan.yaml` | §12.5.1 |

### 13.4 Bản vá

#### 13.4.1 Bản vá cho tài liệu khác

Tất cả là `đề xuất` (§13.1.2). Cột "Nguồn" là chỗ của 03 đã viết sẵn theo thay đổi này; chưa có hiệu lực ở tài liệu đích cho đến khi CR được hợp nhất.

| # | Tài liệu đích | Vị trí | Thay đổi đề xuất | Nguồn ở 03 |
|---|---|---|---|---|
| 1 | [01] | §4.1 Danh mục dịch vụ | thêm ba service tùy chọn: `edge` (reverse proxy chấm dứt TLS, hồ sơ `edge`), `backup` (hồ sơ `backup`) và `restore` (job một lần) | §4.11, §10.2.2 |
| 2 | [01] | §4.2 hàng X18 | đổi lời: OTLP chở vết và log, **không** chở metric; thêm đường Prometheus kéo `/metrics` ở cổng quản trị và đường thăm dò `svc-api` tới `backup`; số hiệu X mới do [01] cấp | §3.10, §11.1.1, §11.5.3, §11.5.4 |
| 3 | [01] | §6.4 hàng MongoDB `hcos_ts` | thêm hai tập kỹ thuật (hàng 15 và 16 của §6.4 ở 03); ghi quyền **xóa**: `svc-api` trên bảy tập của run, `svc-ingest` trên các tập `obs_*` (bộ quét lưu giữ); không tài khoản nào có `drop` | §6.3, §6.4, §10.5.1 |
| 4 | [01] | §7.2 phong bì sự kiện | thêm hai trường **tùy chọn** `trace_id` và `traceparent` (55 ký tự theo W3C) | §7.6 hàng 11, §11.3 hàng 4 |
| 5 | [01] | §8.2 API-AUTH-02 và API-AUTH-03 | thêm trường tùy chọn `token_delivery` ∈ `cookie` (mặc định), `body` | §8.2 mục 2 |
| 6 | [01] | §8.2 nhóm API-RUN | thêm một điểm cuối đặt và bỏ ghim run (chỉ ROLE-ADMIN; ghi `audit_log` với `action` = `run.pin` hoặc `run.unpin`); số hiệu do [01] cấp | §10.1.4 hàng 1 |
| 7 | [01] | §8.2 API-SIM-02 | thêm hành động `purge` với thân `{action: purge, reason}` (nội bộ, mỗi lời gọi một `run_id`) | §10.5.3 |
| 8 | [01] | §8.2 nhóm API-OPS | thêm điểm cuối đọc `app_logs` (ROLE-ADMIN; chỉ mức `warn` và `error`); số điểm cuối mới tối đa 5, hiện đề xuất 2 (ghim và đọc log) | §11.2.6 hàng 7; §11.5.1 hàng 3 |
| 9 | [01] | §8.2 API-ING-01 | thêm luật: cửa sổ `since` của job không cũ hơn `HCOS_RETENTION_DEDUPE_DAYS`; vi phạm ⇒ 400 E-API-001 với `pointer` tới `since` | §10.1.2 (hàng khóa chống trùng) |
| 10 | [01] | §8.2 cột lỗi của các hàng API | dẫn thêm chín mã mới của danh mục §9.1.3: E-AUTH-002, E-AUTH-003, E-API-002, E-API-007, E-API-009, E-SIM-006, E-ING-004, E-ING-005, E-DAT-006 | §9.1.3 |
| 11 | [01] | §8.3 gói `delta` | thêm trường tùy chọn `seq_from`; máy khách coi là **khuyết** khi `seq_from` (hoặc `seq`) khác `seq` của gói trước cộng 1 | §7.10 hàng 13 |
| 12 | [01] | §10.1 | hiểu "manifest của run" là manifest mở rộng = `manifest.json` cộng `artifacts.json`; danh sách quyết định Cortex nằm ở `decisions/` và được `artifacts.json` băm | §10.3.3 |
| 13 | [01] | §11.5 cờ tính năng | thêm cờ `retention.freeze` (mặc định `false`; chỉ ROLE-ADMIN; chặn mọi bộ quét và `purge`) | §10.1.1 hàng 5; §10.5.1 hàng 7 |
| 14 | [01] và [10] | lệnh vận hành | ghi ba lệnh `ops:outbox-replay`, `ops:reconcile-runs`, `ops:dataset-remove` cùng quyền chạy và ghi `audit_log` | §10.1.2; §10.2.5 |
| 15 | [AGENTS_RULES] | §3.2 hàng R-INT | thêm vùng ghi `releases/**` (chỉ qua job `release` vào nhánh bảo vệ); `infra/backup/**` đã nằm trong vùng `infra/**` của R-DEV nên không cần vá | §12.8.3 hàng 6; §2.2 |
| 16 | [PLAN] | §2.1 bảng AREA | ghi chú vùng `releases/**` thuộc R-INT như hàng 15 (bảng AREA không có hàng cho R-INT) | §12.8.3 hàng 6 |
| 17 | [22] | §9.1 hàng R-INT | thêm vùng ghi `releases/**` như hàng 15 | §12.8.3 hàng 6 |
| 18 | [CODING_STANDARDS] | §12.5 `secret-scan` | thêm chế độ `image` vào khóa `modes` (hiện `diff`, `history`): quét mọi layer của image đã dựng | §12.6.1 hàng 2 |
| 19 | [CODING_STANDARDS] | §12.7 bảng job | thêm job `release` (kích hoạt bằng thẻ phát hành, không phải cổng PR; quyền ghi chỉ ở job này) | §12.8.3 |
| 20 | [09] | toàn tài liệu | cấp ID cho 34 ca kiểm mới ở §13.5.2 | §13.5.2 |
| 21 | [09] | các ID có sẵn | ghi phạm vi mở rộng cho 10 ID ở §13.5.3 | §13.5.3 |
| 22 | [09] | cột Task của họ TST-SEC | sửa theo PLAN (§13.5.1 hàng 30) | §13.4.3 |
| 23 | [14] | ADR | cấp ID và ghi 13 đề xuất ở §13.6 | §13.6 |
| 24 | [14] | rủi ro và giả định | thêm rủi ro "không có bản sao ngoài máy chủ" (§10.2.1); giả định "mọi volume đặt tên dùng chung hệ thống tệp của thư mục dữ liệu Docker" (§11.5.4); giả định "`web` và `ops-console` mở được listener thứ hai ở cổng quản trị" (§11.7.5 hàng 7) | §10.2.1; §11.5.4; §11.7.5 |
| 25 | [13] | khi viết | nhận 92 hàng metric của §11.5.2 làm nguồn cho MET và 48 luật của §11.6.2 làm nguồn cho ALR (không đổi tên metric hay luật); sổ vận hành có bước `df` cho đĩa (§11.5.4), bước kiểm job hằng ngày không quá 36 giờ (§12.10 hàng 15), bước ghi ngày diễn tập khôi phục (§13.5.1 hàng 22) | §11.5.2; §11.6.2; §12.10 |

#### 13.4.2 Bản vá đã áp dụng cho tài liệu này

`đã áp dụng`: nằm sẵn trong §0–§12, ghi lại để người cầm bản cũ biết chỗ đổi.

| # | Chỗ đổi | Nội dung | Lý do |
|---|---|---|---|
| 1 | §3.3 `HCOS_OTEL_TRACE_SAMPLE_RATIO` | `prod-like` 0.1 → 1.0 (§13.3.4) | lấy mẫu đuôi cần thấy mọi vết |
| 2 | §3.10 nhóm OTEL | từ 4 lên 11 hàng: thêm `OTEL_TRACES_SAMPLER`, `OTEL_TRACES_SAMPLER_ARG`, `OTEL_PROPAGATORS`, hai bộ xuất vết và log, `OTEL_METRICS_EXPORTER` = `none`, `OTEL_EXPORTER_OTLP_TIMEOUT`, nhóm `OTEL_BSP_*` | thay cho bốn biến bị bác (§13.3.5 hàng 1 đến 3) |
| 3 | §7.6 hàng 11 và §11.3 hàng 4 | phong bì bus có `trace_id` và `traceparent` tùy chọn, hai chỗ cùng nội dung | tránh hai quy tắc cho một trường |
| 4 | §9.1.1 hàng 7 | lỗi mang `trace_id` ở thân, khớp [01 §8.1] và §11.3 | một nguồn cho `trace_id` |
| 5 | §4.3, §4.4, §4.6, §4.7, §4.8, §4.10, §4.14 | danh sách của hồ sơ `backup` và job `restore` (`compose.backup.yaml`) đã vào cả bảy mục | §10.2.2 yêu cầu |
| 6 | §2.1 và §2.2 hàng 16 | thư mục `tools/agent/` (bộ nhớ và đồ thị mã cho agent) | yêu cầu của [22] mục 8 |
| 7 | §2.2 hàng 19 | bỏ câu "vùng ghi bổ sung ở [PLAN §2.1]": vùng `infra/**` của DEV đã bao gồm `infra/backup/` | sai về việc cần vá |
| 8 | §3.1 hàng 8; §3.13 hàng 5; §4.9 hàng 13; §4.14 hàng 4 | kiểm bí mật trong cấu hình công khai, `compose config`, khóa `environment`, image và layer ⇒ `TST-SEC-05` (§4.14 hàng 4 giữ thêm `TST-SEC-06` cho log) | [09] gắn TST-SEC-05 với bí mật trong kho và sản phẩm dựng |
| 9 | §8.10 hàng 5 | trần thân HTTP (E-API-005) ⇒ `TST-SEC-08` (phạm vi mở rộng, §13.5.3 hàng 4) | TST-SEC-03 chỉ là bắt tay WebSocket |
| 10 | §3.1 hàng 7; §9.1.3 hàng E-AUTH-003 | luật chéo về cookie và Origin, và lý do `csrf`, `origin` của E-AUTH-003 ⇒ `TST-SEC-02` mở rộng (§13.5.3 hàng 1); E-AUTH-003 giữ `TST-SEC-03` cho bắt tay WebSocket | CSRF, CORS và cookie thuộc TST-SEC-02 mở rộng |
| 11 | §7.1 hàng 6; §10.1.1 hàng 8 | nguyên tắc Pub/Sub ⇒ `TST-INT-06`; xóa thật dữ liệu cá nhân hết hạn ⇒ `TST-E2E-06` cùng ca kiểm mới bộ quét lưu giữ (§13.5.2 hàng 6) | TST-SEC-03 là bắt tay WebSocket; TST-SEC-06 là che dữ liệu trong log |
| 12 | toàn 03 | sổ vận hành là [13] (không phải [12]) | [12] là tài liệu quy trình agent |

#### 13.4.3 Đối chiếu mã TST-SEC

Các tài liệu tiêu thụ (PLAN, AGENTS_RULES, CODING_STANDARDS, [22], [01], [07]) viết trước khi [09] chốt nghĩa của TST-SEC-01…09, hoặc viết song song mà không đối chiếu từng dòng. TST-SEC-05, TST-SEC-06 và TST-SEC-07 bị dùng lệch nghĩa ở nhiều nơi; TST-SEC-03, TST-SEC-04 và TST-SEC-08 bị dùng nhầm hoặc thiếu ở một số dòng. 03 theo nghĩa của [09] và đề xuất đổi 38 dòng ở sáu tài liệu. Số dòng là số dòng trong tệp riêng của từng tài liệu, đọc ngày 2026-11-26, và có thể trôi; cột "Định vị" mới là khóa tìm.

**Nghĩa của TST-SEC theo [09].**

| # | ID | Đỏ nếu (Mục tiêu theo [09]) | Chạy ở | Task theo [09] | Task có ở [PLAN] | Nội dung task ở [PLAN] (rút gọn) |
|---|---|---|---|---|---|---|
| 1 | TST-SEC-01 | Đỏ nếu role mặc định được phép truy cập API không có quyền | integration / G0 | P1-SEC-01 | có | Ánh xạ OWASP ASVS L2: bảng điều khoản → kiểm soát → nơi thực thi →… |
| 2 | TST-SEC-02 | Đỏ nếu JWT signature, rotation, expiry or refresh reuse không bị phát hiện | integration / G0 | P1-SEC-02 | có | Quét phụ thuộc (OSV và audit), quét secret, SBOM, kiểm cấm tag… |
| 3 | TST-SEC-03 | Đỏ nếu WS cho phép anonymous, cross-origin unauthorized or invalid token | integration / G1 | P4-SEC-01 | có | Rà bảo mật P4: chống injection trong kịch bản và truy vấn (loại toán… |
| 4 | TST-SEC-04 | Đỏ nếu SQL/NoSQL injection làm thay đổi truy vấn hoặc vượt quyền | integration / G0 | P1-SEC-03 | không | – |
| 5 | TST-SEC-05 | Đỏ nếu secret/key/credential lọt vào repo hoặc build artifact | supply / G0 | P0-SEC-01 | không | – |
| 6 | TST-SEC-06 | Đỏ nếu PII/token/secret xuất hiện trong application, audit or egress logs | integration / G4 | P7-SEC-01 | có | Chính sách egress LLM: mô hình cục bộ ưu tiên; không gửi dữ liệu cá… |
| 7 | TST-SEC-07 | Đỏ nếu ingest/URL fetch có thể truy cập private network or metadata endpoints | integration / G0 | P1-ING-01 | có | Khung svc-ingest (Express 5.3, Sequelize 6.37): job, nguồn, allowlist… |
| 8 | TST-SEC-08 | Đỏ nếu ingest nhận nguồn ngoài allowlist/license hoặc payload vượt giới hạn | integration / G0 | P1-ING-01 | có | Khung svc-ingest (Express 5.3, Sequelize 6.37): job, nguồn, allowlist… |
| 9 | TST-SEC-09 | Đỏ nếu dependency/container không pin hoặc supply-chain check fail | supply / G0 | P0-SEC-02 | không | – |

**Quy tắc đổi.**

| # | Nội dung dòng | ID đang dùng | ID đúng theo [09] |
|---|---|---|---|
| 1 | quét phụ thuộc, pin, `latest`, lỗ hổng, framework, chuỗi cung ứng | TST-SEC-05 | TST-SEC-09 |
| 2 | quét bí mật trong kho, `.env` mẫu, cấu hình, fixture, image, layer | TST-SEC-06 | TST-SEC-05 |
| 3 | một dòng nói cả bí mật không lọt vào kho hay image lẫn bí mật không lọt vào log | TST-SEC-06 | thêm TST-SEC-05, giữ TST-SEC-06 |
| 4 | bảo mật phía trình duyệt: CSRF, CORS, Origin, CSP, tiêu đề, lưu trữ trình duyệt | TST-SEC-07 | TST-SEC-02 (phạm vi mở rộng, §13.5.3 hàng 1); thêm ca kiểm mới bảo mật trình duyệt (§13.5.2 hàng 34) khi dòng nói về CSP, lưu trữ trình duyệt hay iframe |
| 5 | SSRF của `svc-ingest` và truy vết REQ-F-06: chặn dải riêng, loopback, link-local, metadata, redirect | TST-SEC-08 hoặc thiếu | thêm TST-SEC-07, giữ TST-SEC-08 cho allowlist, giấy phép, trần kích thước |
| 6 | quy ước HTTP của `svc-api` (cookie, CSRF, trần thân) | TST-SEC-03 và TST-SEC-07 | TST-SEC-02 (mở rộng) và TST-SEC-08 (mở rộng); TST-SEC-03 chỉ cho WebSocket |
| 7 | dò mật khẩu, khóa mềm, giới hạn tốc độ đăng nhập | TST-SEC-03 | TST-UNIT-12 (khóa mềm, backoff) và ca kiểm mới giới hạn tốc độ (§13.5.2 hàng 3) |
| 8 | ma trận truy vết REQ → TST: REQ-N-07 (riêng tư) | TST-SEC-04 | TST-SEC-06 (cùng TST-INT-05, TST-E2E-06 theo [07]) |
| 9 | tập TST-SEC của một cổng hoặc một job CI | số cũ (05, 06) | theo cột "Chạy ở" của [09]: `supply` là 05, 09; `integration` ở G0 là 01, 02, 04, 07, 08; ở G1 là 03; ở G4 là 06 |

**Ba mươi tám dòng cần đổi.**

| # | Tài liệu | Định vị | Dòng | ID đang dùng | ID đề xuất | Quy tắc |
|---|---|---|---|---|---|---|
| 1 | [PLAN] | §2.4 hàng 6 (DoD, phụ thuộc mới) | 204 | TST-DOC-04, TST-SEC-05 | TST-DOC-04, TST-SEC-09 | 1 |
| 2 | [PLAN] | §3.2 hàng G0 (tập kiểm của cổng) | 304 | TST-SEC-05, TST-SEC-06 | TST-SEC-05, TST-SEC-09 (bỏ TST-SEC-06 vì chạy ở G4); tập G0 đủ của [09] ở §13.5.1 hàng 31 | 9 |
| 3 | [PLAN] | §4.1 hàng P0-DEV-04 (CI khung) | 353 | TST-SEC-05, TST-SEC-06, TST-DOC-04 | TST-SEC-05, TST-SEC-09, TST-DOC-04 | 1; 2 |
| 4 | [PLAN] | §5.1 hàng P1-ING-01 (`svc-ingest`, chống SSRF) | 393 | TST-UNIT-13, TST-SEC-08 | TST-UNIT-13, TST-SEC-07, TST-SEC-08 | 5 |
| 5 | [PLAN] | §5.1 hàng P1-SEC-02 (quét phụ thuộc và bí mật) | 400 | TST-SEC-05, TST-SEC-06, TST-DOC-04 | TST-SEC-05, TST-SEC-09, TST-DOC-04 | 1; 2 |
| 6 | [PLAN] | §8.1 hàng P4-SEC-01 (rà bảo mật P4) | 517 | TST-SEC-04, TST-SEC-07 | TST-SEC-04, TST-SEC-02 (mở rộng), TST-SEC-08 (mở rộng) | 4; 6 |
| 7 | [AGENTS_RULES] | §4.2 hàng R-FE | 242 | TST-SEC-07 | TST-SEC-02 (mở rộng) và ca kiểm mới bảo mật trình duyệt | 4 |
| 8 | [AGENTS_RULES] | §5.4 RUL-29 | 334 | TST-SEC-05 | TST-SEC-09 | 1 |
| 9 | [AGENTS_RULES] | §5.4 RUL-31 | 336 | TST-SEC-05 | TST-SEC-09 | 1 |
| 10 | [AGENTS_RULES] | §5.4 RUL-33 | 338 | TST-SEC-06 | TST-SEC-05; TST-SEC-06 | 3 |
| 11 | [AGENTS_RULES] | §6 hàng R-FE | 396 | TST-SEC-07 | TST-SEC-02 (mở rộng) | 4 |
| 12 | [CODING_STANDARDS] | Sứ mệnh hàng 7 (môi trường tái lập) | 34 | TST-DOC-04, TST-SEC-05 | TST-DOC-04, TST-SEC-05, TST-SEC-09 | 1 |
| 13 | [CODING_STANDARDS] | §5.2 STD-44 (connector của `svc-ingest`) | 275 | TST-SEC-08 | TST-SEC-07; TST-SEC-08 | 5 |
| 14 | [CODING_STANDARDS] | §5.3 STD-46 (ranh giới Next.js) | 282 | TST-SEC-05; TST-SEC-07 | TST-SEC-09; TST-SEC-02 (mở rộng) | 1; 4 |
| 15 | [CODING_STANDARDS] | §5.3 STD-48 (bảo mật phía trình duyệt) | 284 | TST-SEC-07 | TST-SEC-02 (mở rộng) | 4 |
| 16 | [CODING_STANDARDS] | §5.3 STD-52 (cầu nối Tier-0) | 288 | TST-SEC-07 | ca kiểm mới bảo mật trình duyệt | 4 |
| 17 | [CODING_STANDARDS] | §7 STD-68 (dữ liệu mẫu và seed) | 332 | TST-SEC-06 | TST-SEC-05 | 2 |
| 18 | [CODING_STANDARDS] | §8.2 STD-71 (quy ước HTTP) | 356 | TST-SEC-03; TST-SEC-07 | TST-SEC-02 (mở rộng); TST-SEC-08 (mở rộng) | 6 |
| 19 | [CODING_STANDARDS] | §9 STD-84 (cấu hình và môi trường) | 378 | TST-SEC-06 | TST-SEC-05 | 2 |
| 20 | [CODING_STANDARDS] | §9 STD-85 (bí mật) | 379 | TST-SEC-06 | TST-SEC-05; TST-SEC-06 | 3 |
| 21 | [CODING_STANDARDS] | §9 STD-87 (phụ thuộc mới) | 381 | TST-SEC-05 | TST-SEC-09 | 1 |
| 22 | [CODING_STANDARDS] | §9 STD-88 (quét lỗ hổng, giấy phép, SBOM) | 382 | TST-SEC-05 | TST-SEC-09 | 1 |
| 23 | [CODING_STANDARDS] | §12.7 job `supply` | 657 | TST-SEC-05, TST-SEC-06, TST-DOC-04 | TST-SEC-05, TST-SEC-09, TST-DOC-04 | 9 |
| 24 | [CODING_STANDARDS] | §12.7 job `integration` | 660 | trừ TST-SEC-05, TST-SEC-06 | trừ TST-SEC-05, TST-SEC-09 | 9 |
| 25 | [CODING_STANDARDS] | §12.7 job `e2e` | 661 | TST-SEC-07 | ca kiểm mới bảo mật trình duyệt | 4 |
| 26 | [22] | §3.8 prompt R-FE, dòng kiểm tự động | 393 | TST-SEC-07 | TST-SEC-02 (mở rộng) | 4 |
| 27 | [22] | §3.8 prompt R-FE, dòng bằng chứng bàn giao | 395 | TST-SEC-07 | TST-SEC-02 (mở rộng) | 4 |
| 28 | [22] | §9.1 hàng 3 (R-FE) | 1352 | TST-SEC-07 | TST-SEC-02 (mở rộng) | 4 |
| 29 | [01] | §4.5 hàng `ci` | 320 | TST-SEC-05/06 | TST-SEC-09/05 | 1; 2 |
| 30 | [01] | §11.1 hàng Internet → `svc-api`, dò mật khẩu | 734 | TST-SEC-03 | TST-UNIT-12 (khóa mềm, backoff) và ca kiểm mới giới hạn tốc độ (§13.5.2 hàng 3) | 7 |
| 31 | [01] | §11.1 hàng trình duyệt → `svc-api`, CSRF và CORS | 737 | TST-SEC-07 | TST-SEC-02 (mở rộng); TST-SEC-03 cho Origin của WebSocket | 4 |
| 32 | [01] | §11.1 hàng `svc-ingest` → Internet, SSRF | 740 | TST-SEC-08 | TST-SEC-07; TST-SEC-08 | 5 |
| 33 | [01] | §11.1 hàng chuỗi cung ứng | 742 | TST-SEC-05, TST-DOC-04 | TST-SEC-09, TST-DOC-04 | 1 |
| 34 | [01] | §11.1 hàng `web` và `ops-console`, lỗ hổng framework | 743 | TST-SEC-05, TST-SEC-07 | TST-SEC-09, TST-SEC-02 (mở rộng) | 1; 4 |
| 35 | [01] | §11.1 hàng mọi nơi, rò bí mật | 746 | TST-SEC-06 | TST-SEC-05, TST-SEC-06 | 3 |
| 36 | [01] | §13.2 hàng 7 (REQ-N-07) | 1011 | TST-SEC-04 | TST-SEC-06 | 8 |
| 37 | [07] | §3.1 hàng REQ-F-06 | 74 | TST-UNIT-13; TST-SEC-08 | TST-UNIT-13; TST-SEC-07; TST-SEC-08 | 5 |
| 38 | [07] | §9.1 hàng 6 (REQ-F-06) | 281 | TST-SEC-08 · TST-UNIT-13 | TST-SEC-07 · TST-SEC-08 · TST-UNIT-13 | 5 |

Ba dòng khác (hai của AGENTS_RULES, một của [22]) liệt kê bộ năm ID `TST-INT-10, TST-DOC-04, TST-SEC-05, TST-SEC-06, TST-SEC-09` cho vai R-DEV: bộ này **đã** đúng nghĩa của [09] và không đổi.

#### 13.4.4 Thứ tự hợp nhất

| # | Bước | Tài liệu | Việc | Điều kiện |
|---|---|---|---|---|
| 1 | Ghi ADR và rủi ro | [14] | cấp ID cho §13.6 và hai dòng 23 và 24 của §13.4.1 | R-HUM duyệt ADR |
| 2 | Vá hợp đồng | [01], [10] | dòng 1 đến 14 của §13.4.1; [01] cấp số hiệu điểm cuối và X mới | CR do R-ARCH lập; `contracts` xanh (RUL-22) |
| 3 | Vá quy tắc và công cụ | [AGENTS_RULES], [PLAN], [CODING_STANDARDS] | dòng 15, 16, 18, 19 của §13.4.1 và các dòng của bảng §13.4.3 thuộc ba tài liệu này | sau bước 2; `plan-lint` và `id-lint` xanh |
| 4 | Cấp ID ca kiểm | [09] | dòng 20 đến 22 của §13.4.1; sửa cột Task; chốt danh sách G0 (§13.5.1 hàng 30 và 31) | sau bước 3 |
| 5 | Cập nhật bản dùng lại | [22], [01], [07] | dòng 17 của §13.4.1 và các dòng bảng §13.4.3 thuộc ba tài liệu này | sau bước 4 |
| 6 | Nhận danh mục | [13] | dòng 25 của §13.4.1 khi [13] được viết | [13] chưa tồn tại |
| 7 | Chạy lại kiểm | toàn bộ | `id-lint`, `plan-lint`, kiểm tham chiếu chéo trên bản gom; chạy lại tập lệnh sổ (§13.7 hàng 1 và 2) | R-INT hợp nhất; xung đột giữa hai PR do R-ARCH phân xử |

### 13.5 Điểm mở, ca kiểm chưa có ID và phạm vi mở rộng

Hàng của các bảng ở §13.5 được dẫn bằng số thứ tự (ví dụ §13.5.1 hàng 30). Cột "Kiểm" ở các chương trước gọi ca kiểm chưa có ID bằng mô tả; §13.5.2 liệt kê đủ để [09] cấp ID.

#### 13.5.1 Điểm mở

| # | Điểm mở | Nêu ở | Mặc định tạm thời | Người quyết | Hạn | Cách đóng |
|---|---|---|---|---|---|---|
| 1 | Quyền phát lại nhật ký nhị phân của tài khoản `restore` | §5.3 hàng 7; §10.2.2 | bước 3 của §10.2.5 chạy bằng tài khoản `root` bên trong container `mysql` (không qua mạng) và có ghi nhật ký | R-DEV; R-HUM duyệt | P9-DEV-01 | khôi phục `--until` thật trên MySQL đã pin; đủ quyền thì bỏ ngoại lệ ở §10.2.2 và đổi nhãn hàng 7 của §5.3 |
| 2 | Đổi mật khẩu và quên mật khẩu | §8.2 hàng 9; §8.4 hàng 16 | không có ở MVP; `password_change` được giữ chỗ trong danh mục hành động của `audit_log` | R-HUM; R-ARCH lập hợp đồng | trước G4 | ADR mới; điểm cuối do [01] cấp; ca kiểm mới |
| 3 | MFA và passkey cho `admin` | §8.4 hàng 16; §8.12 hàng 6 | không có; ROLE-ADMIN dùng mật khẩu từ 12 ký tự và chịu giới hạn tốc độ | R-HUM | trước G4 | ADR mới và một spike chọn thư viện riêng |
| 4 | Ân hạn xoay refresh 10 giây | §8.2 mục 1 | không có ân hạn; client `web` làm mới theo một luồng (Web Locks API) | R-BE; R-QA | sau TST-E2E đầu tiên có làm mới đồng thời | nếu TST-E2E cho thấy phát hiện tái sử dụng nhầm thì thêm ân hạn 10 giây bằng biến mới ở §3 và ADR (mở rộng ADR-014) |
| 5 | Gỡ khóa mềm thủ công | §8.5 hàng 6 | không có; chờ hết TTL của khóa | R-HUM | trước G4 | thêm lệnh vận hành có ghi `audit_log` nếu vận hành thật cần |
| 6 | Dò email khi đăng ký | §8.5 hàng 8 | email đã tồn tại ⇒ 400 E-API-001; giảm nhẹ bằng giới hạn theo IP (§8.7) | R-HUM; R-REV | trước G4 | đổi sang phản hồi trung tính kèm thư xác nhận (cần dịch vụ thư, ngoài MVP) hoặc ký chấp nhận rủi ro |
| 7 | WAF và chống bot ở `edge` | §8.12 hàng 7 | không có; `edge` chỉ chấm dứt TLS; giới hạn tốc độ nằm ở ứng dụng (§9.2) | R-HUM; R-DEV | G4 | ADR mới và đo trên `edge` thật |
| 8 | Cửa sổ của giới hạn tốc độ | §9.2.2 | cửa sổ cố định bằng `INCR` và `EXPIRE`; ở ranh giới hai cửa sổ có thể lọt tối đa 2L yêu cầu | R-BE | G1 (BM-API-01) | nếu đo cho thấy lọt gây hại thì chuyển sang cửa sổ trượt (cần mở rộng ACL ở §7.3) bằng ADR |
| 9 | Thời hạn giữ dữ liệu thô theo từng nguồn | §10.1.2 (hàng dữ liệu thô) | một giá trị chung `HCOS_RETENTION_RAW_DAYS` = 180 ngày | R-DATA; R-HUM | khi đăng ký nguồn thứ hai (P1-ING-01) | thêm hạn riêng vào khai báo nguồn của [08] và biến mới ở §3 trước khi dùng |
| 10 | Giữ pháp lý theo đối tượng | §10.1.4 hàng 6 | chỉ ghim từng run và cờ toàn cục `retention.freeze` | R-HUM | trước G4 | ADR mới và mô hình dữ liệu ở [01] |
| 11 | Dump MongoDB cho tập time-series | §10.2.1 hàng 2; §10.2.2 hàng 7 | dump logic mọi tập; nếu công cụ không dump được time-series thì `mongo.exclude_collections` loại chúng và job `reindex` dựng lại từ sổ nạp (§6.7) | R-DEV | P9-DEV-01 | thử dump và khôi phục tập time-series bằng công cụ đã pin; ghi EV |
| 12 | Nạp `dump.rdb` khi Redis tắt AOF | §10.2.5 | không nạp; Redis khởi động rỗng và `ops:outbox-replay` phát lại outbox | R-DEV | P9-DEV-01 | đo thời gian phục hồi hai cách; chỉ thêm nếu RTO không đạt |
| 13 | Thư viện ghi Parquet cho Node | §10.3.6 | `svc-ingest` ghi `interim/` dạng NDJSON `zstd`; công đoạn `processed` tạo Parquet chạy bằng công cụ Python ngoài service | R-BE; R-DATA | P1-ING-01 | thư viện qua ca kiểm vòng tròn ghi–đọc với `pyarrow` (§13.5.2 hàng 10), rồi pin ở §1.3 bằng ADR mới |
| 14 | Tiếp tục run khi `code_sha` khác | §10.4.4 hàng 6 | không dùng được checkpoint (E-SIM-006) | R-SIM; R-HUM | khi cài đặt tiếp tục run (P2-SIM-01) | cho phép khi một ADR quy định mức tương thích của bộ ba phiên bản |
| 15 | `svc-ingest` không đọc cờ `retention.freeze` | §10.5.1 hàng 7 | `svc-ingest` chỉ theo `HCOS_RETENTION_SWEEP_ENABLED` (đặt lúc khởi động) | R-ARCH | trước G4 | cho `svc-ingest` hỏi cờ qua điểm cuối nội bộ của `svc-api` (cần CR) hoặc ký chấp nhận hạn chế |
| 16 | Tập `obs_*` không xóa theo thời gian | §10.1.2 (hàng `obs_*`) | `HCOS_RETENTION_OBS_DAYS` = 1825 ngày: xóa theo thời gian nếu MongoDB hỗ trợ (§6.8 mục 2), nếu không thì bỏ qua ở MVP | R-DEV | P1-DB-02 | đo xóa theo thời gian trên tập time-series của MongoDB 8.0 |
| 17 | Sao lưu ngoài máy chủ | §10.2.1 | không có ở MVP; người vận hành chép bộ sao lưu ra ngoài sau mỗi bộ đầy đủ, ngoài phạm vi Compose | R-HUM | trước G4 | rủi ro ở [14] (§13.4.1 hàng 24); ADR mới và công cụ đồng bộ |
| 18 | `svc-cortex` chưa ghi `app_logs` | §11.2.6 hàng 6 | chỉ `stdout` và OTLP | R-AI; R-ARCH | P7-AI-01 | cấp tài khoản Mongo có `insert` cho vai `cortex` (đổi §6.3) hoặc giữ nguyên |
| 19 | Trình xem vết và log | §11.4.4; §11.7.3 | JSON Lines trong `otel_data`; người vận hành đọc bằng công cụ dòng lệnh theo sổ vận hành [13]; không có trình xem | R-HUM | trước G4 | ADR mới nếu thêm, kèm số đo tài nguyên |
| 20 | Bộ xuất metric ngoài và mạng riêng cho Prometheus | §11.5 (mở đầu); §11.5.4 | `svc-api` thăm dò Redis và `backup` rồi xuất thay; không bộ xuất ngoài, không thêm mạng | R-DEV | P1-OBS-01 | đo chi phí thăm dò; đổi sang bộ xuất chỉ bằng ADR |
| 21 | Đo riêng `vol_ds`, `vol_scn` và đĩa của Redis | §11.5.1 hàng 12; §11.5.4 | chỉ `vol_art` và `vol_bak`; các đĩa khác đại diện với giả định cùng hệ thống tệp (kiểm bằng `df` ở sổ vận hành [13]) | R-DEV | P1-OBS-01 | thêm giá trị nhãn `volume` khi đo riêng; hàng 37 của §11.5.2 cho đĩa Redis |
| 22 | Cách ghi `last_drill_at` | §11.5.2 hàng 86; §11.5.4 hàng 11 | gauge bằng 0 (chưa diễn tập) cho đến khi có cách ghi | R-DEV; R-HUM | P9-DEV-01 | chọn cách ghi mốc diễn tập thành công và ghi vào [13] |
| 23 | Thư mục đa tiến trình của Prometheus cho `svc-sim` | §11.5.3 hàng 2 | không đặt thư mục dùng chung giữa tiến trình | R-DEV; R-SIM | P1-OBS-01 | chỉ dùng khi đo cho thấy nhiều tiến trình làm thiếu số liệu; ghi ADR |
| 24 | Móc `instrumentation` của Next.js cho `/metrics` | §11.7.5 hàng 7 | listener thứ hai ở cổng quản trị của `web` và `ops-console`; nếu không khả thi, `svc-api` thăm dò `readyz` của hai ứng dụng theo cơ chế §11.5.4 và hai job tương ứng ở §11.5.3 bị bỏ | R-FE; R-DEV | P1-UI-01 | thử hai phương án trên bản Next đã pin; ghi EV; sửa hàng 1 và 2 của bảng job ở §11.5.3 |
| 25 | Alertmanager và kênh báo | §11.6.1 hàng 8 | không có; luật chỉ hiện ở Prometheus và Grafana; người vận hành kiểm tay (§13.5.2 hàng 33) | R-HUM | trước G4 | ADR mới và một khóa bí mật mới cho đích nhận |
| 26 | Chữ ký image | §12.7 hàng 6 | ngoài MVP; digest cố định và manifest do R-INT tạo | R-HUM | trước G4 | ADR mới (ví dụ cosign) và khóa bí mật mới |
| 27 | Lỗ hổng lớp hệ điều hành của image nền | §12.7; §12.9 hàng 6 | ngoại lệ theo lô có hạn 30 ngày (§12.5.2) | R-DEV; R-REV | P0-DEV-04 | đo số lỗ hổng `high` và `critical` chưa có bản vá của image nền đã pin; chọn đổi image nền hoặc giữ ngoại lệ theo lô |
| 28 | Chuyển từ đường A sang đường B cho script cài đặt (npm 12) | §12.3.4; §1.7 hàng 9 | đường A: `pin-check` thực thi `allow_scripts` độc lập với npm | R-DEV; R-HUM | khi `unit` và `integration` xanh một chu kỳ trên npm 12 | ADR riêng (§13.6 hàng 11) |
| 29 | Nền tảng CI | §12.8.1 | ứng viên GitHub Actions hoặc GitLab CI; chưa chọn; các yêu cầu của §12.8.1 áp cho cả hai | R-DEV; R-HUM | P0-DEV-04 | ADR chọn nền tảng (§13.6 hàng 12) sau khi đo thời gian job |
| 30 | Cột Task của họ TST-SEC ở [09] lệch PLAN | §13.4.3 | 03 theo PLAN: P0-SEC-01, P0-SEC-02, P1-SEC-03 không có ở PLAN; TST-SEC-02 gắn với P1-SEC-02 (quét phụ thuộc) và TST-SEC-06 gắn với P7-SEC-01 (egress LLM) là nội dung khác | R-ARCH | trước G0 | sửa cột Task ở [09] theo PLAN, hoặc thêm task vào PLAN bằng CR |
| 31 | Danh sách kiểm của cổng G0 lệch giữa PLAN và [09] | §13.4.3 | 03 theo cột "Chạy ở" của [09]: TST-SEC-01, 02, 04, 05, 07, 08, 09 là G0, TST-SEC-03 là G1, TST-SEC-06 là G4; PLAN §3.2 hàng G0 nêu TST-SEC-06 và không nêu 04, 07, 08, 09 | R-ARCH; R-HUM | trước G0 | PLAN §3.2 dùng đúng tập G0 của [09] |

#### 13.5.2 Ca kiểm mới chưa có ID

Ba mươi ba ca kiểm do §4.14, §7.3, §9.7, §10.6, §11.8 và §12.10 đòi mà [09] chưa có ID, cộng một ca phát sinh ở §13.4.3. Cột "Họ đề xuất" là họ ID của [09] (UNIT, CON, INT, E2E, SEC, DOC); ID do [09] cấp.

| # | Ca kiểm mới | Nơi đòi | Họ đề xuất | Chạy ở | Nhãn |
|---|---|---|---|---|---|
| 1 | hồ sơ `backup`: service *healthy*; bộ đầy đủ đầu tiên có `verify.json` đạt; `restore plan` chạy được trên hệ trống; job `restore` từ chối khi service ứng dụng còn trả lời | §4.14 hàng 5 | INT | integration / G1 | **T** |
| 2 | ACL Redis: mỗi tài khoản chỉ chạy được lệnh và chạm được khóa đã cấp; sai quyền ⇒ `NOPERM` ánh xạ E-API-008 | §7.3 (kiểm ở P1-BUS-01) | INT | integration / G1 | **T** |
| 3 | giới hạn tốc độ: yêu cầu thứ 11 của lớp L1 trả 429 E-API-006 kèm `Retry-After` và `RateLimit-*`; Redis tắt ⇒ L1 trả 503, L2 dùng bộ nhớ | §9.7 hàng 4 | INT | integration / G1 | **T** |
| 4 | lan truyền thời hạn: phụ thuộc chậm 12 s với `HCOS_API_SIM_TIMEOUT_MS` = 10000; tổng không quá 30000 ms | §9.7 hàng 5 | INT | integration / G1 | **T** |
| 5 | ngắt mạch: 20 lời gọi với 50 % lỗi ⇒ mở; chờ 30 s ⇒ nửa mở; 3 thăm dò thành công ⇒ đóng | §9.7 hàng 6 | INT | integration / G1 | **T** |
| 6 | bộ quét lưu giữ từng nhiệm vụ với đồng hồ tiêm được; run ghim, run có con, run hoạt động và hàng outbox chưa phát không bị xóa | §10.6 hàng 5 | INT | integration / G1 | **T** |
| 7 | an toàn của `purge`: tên không phải ULID, `..`, liên kết tượng trưng, run hoạt động, chưa đủ hạn ⇒ `refused`; xóa nguyên tử qua `_purge/` | §10.6 hàng 6 | INT | integration / G1 | **T** |
| 8 | nhận vào theo đĩa: u = 0,90 ⇒ run mới E-SIM-007; u = 0,97 ⇒ run đang chạy dừng sạch có checkpoint cuối; vượt trần dung lượng run ⇒ dừng sạch | §10.6 hàng 7 | INT | integration / G1 | **T** |
| 9 | checkpoint hợp lệ: mỗi quy tắc của §10.4.4 một bản hỏng ⇒ E-SIM-006; tiếp tục sau sự cố chọn checkpoint hợp lệ lớn nhất | §10.6 hàng 8 | UNIT và INT | unit và integration / G1 | **T** |
| 10 | định dạng artifact: vòng tròn ghi–đọc giữa trình ghi Node và `pyarrow`; `artifacts.json` tự khớp `index_sha256`; chunk nạp Mongo đủ `count` và băm | §10.6 hàng 9 | CON | contract / G0 | **T** |
| 11 | sao lưu và khôi phục: bộ `latest` vào hệ trống; khôi phục `--until`; thiếu đoạn binlog ⇒ từ chối; `restore` từ chối khi ứng dụng còn chạy | §10.6 hàng 10 | INT | integration / G1; diễn tập ở G4 | **T** |
| 12 | định dạng dòng log: một đối tượng JSON mỗi dòng, khớp JSON Schema, đủ mười trường tối thiểu, `level` không thấp hơn `HCOS_LOG_LEVEL` | §11.8 hàng 3 | CON | contract / G0 | **T** |
| 13 | danh mục sự kiện log: mỗi sự kiện ở §11.2.4 phát đúng một dòng; `log.queue_dropped` không vào `app_logs` | §11.8 hàng 4 | INT | integration / G1 | **T** |
| 14 | hợp đồng truyền vết: `traceparent` từ ngoài không được tin; lời gọi nội bộ giữ vết; lời gọi ra nguồn ngoài và nhà cung cấp LLM không mang `traceparent`, `tracestate`, `baggage` | §11.8 hàng 5 | INT | integration / G0 | **T** |
| 15 | lấy mẫu đuôi: giữ đủ vết lỗi, vết từ 1000 ms, vết của lớp `run` hoặc `job`; vết nhanh bình thường giữ khoảng 10 % (trong 5 % đến 15 %) | §11.8 hàng 6 | INT | integration / G0 | **U** (hành vi phụ thuộc phiên bản collector) |
| 16 | bộ che đóng-khi-lỗi: bộ che ném lỗi ⇒ dòng bị bỏ và `hcos_applog_dropped_total` tăng; chuỗi mồi không lọt ra đâu | §11.8 hàng 9 | UNIT | unit và integration / G0 | **T** |
| 17 | danh mục metric: mọi tên `hcos_` có ở §11.5.2; `promtool check metrics` sạch; không nhãn bị cấm; số chuỗi dưới trần | §11.8 hàng 10 | INT | integration / G0 | **T** |
| 18 | luật cảnh báo: `promtool check rules` qua; mỗi luật một ca bắn và một ca không bắn; số luật bằng số hàng ở §11.6.2 (48) | §11.8 hàng 11 | UNIT | unit / G0 | **T**; **C** |
| 19 | cấu hình Prometheus và Grafana: `promtool check config` qua; bảng điều khiển là JSON hợp lệ; không bí mật trong tệp | §11.8 hàng 12 | UNIT | infra-lint và unit / G0 | **T** |
| 20 | thăm dò hạ tầng: Redis thật và máy chủ trạng thái `backup` giả; dừng máy chủ giả ⇒ `hcos_probe_up` bằng 0 và gauge giữ giá trị cũ | §11.8 hàng 13 | INT | integration / G1 | **T** |
| 21 | quay vòng `otel_data`: với `max_megabytes` hạ xuống 1, mỗi loại tệp không quá 11 tệp và bản cũ nhất xóa trước | §11.8 hàng 14 | INT | integration / G1 | **C**; **T** |
| 22 | giờ trong log: `ts` luôn UTC có `Z` độ chính xác mili-giây; `sim_time_s` chỉ có khi dòng thuộc run đang trong một bước | §11.8 hàng 16 | UNIT | unit và style-gate / G0 | **T** |
| 23 | cổng script cài đặt: gói có `postinstall` ngoài `allow_scripts` ⇒ `pin-check` đỏ; thêm mục kèm lý do ⇒ xanh | §12.10 hàng 4 | SEC | supply / G0 | **U** |
| 24 | nguồn phụ thuộc: git, URL tarball hay `resolved` ngoài `registries` ⇒ đỏ | §12.10 hàng 5 | SEC | supply / G0 | **T** |
| 25 | cài theo khóa: `package.json` đổi mà khóa không đổi ⇒ `npm ci` lỗi; `pyproject.toml` đổi mà không khóa lại ⇒ `uv sync --locked` lỗi | §12.10 hàng 6 | SEC | supply / G0 | **T**; **W** |
| 26 | pin image: `FROM` thiếu digest, thẻ `latest`, `image:` bên thứ ba thiếu digest ⇒ đỏ ở mọi hồ sơ | §12.10 hàng 7 | SEC | supply / G0 | **T** |
| 27 | SBOM: mỗi image phát hành có SBOM CycloneDX từ 1.6, thành phần gốc mang `HCOS_CODE_SHA`, SHA-256 khớp tệp | §12.10 hàng 8 | SEC | supply / G1 | **T** |
| 28 | manifest phát hành: đủ khóa; digest khớp image trên kho; `lockfiles` khớp; `release` từ commit ngoài nhánh bảo vệ ⇒ từ chối | §12.10 hàng 9 | INT | integration / G1 | **T** |
| 29 | đóng-khi-lỗi của công cụ quét: xóa hoặc làm hỏng `pin-check.yaml`, `dep-scan.yaml`, `secret-scan.yaml` ⇒ mã thoát 2 và CI đỏ | §12.10 hàng 11 | SEC | supply / G0 | **T** |
| 30 | kiểm bí mật thật: khóa mẫu đúng định dạng trong diff ⇒ đỏ và không gỡ được bằng `allow` | §12.10 hàng 12 | SEC | supply / G0 | **T** |
| 31 | bản chụp cơ sở dữ liệu lỗ hổng: bản cũ hơn 72 giờ ⇒ `supply` đỏ ở bước 0; cùng kho và cùng bản chụp ⇒ cùng kết quả | §12.10 hàng 13 | SEC | supply / G0 | **U** |
| 32 | bộ nhớ đệm CI: job PR không ghi được vào đệm dùng ở nhánh bảo vệ | §12.10 hàng 14 | DOC (rà soát) | rà soát | **U** |
| 33 | job hằng ngày: lần chạy gần nhất không quá 36 giờ | §12.10 hàng 15 | DOC (rà soát) | rà soát | **U** |
| 34 | bảo mật phía trình duyệt của `web` và `ops-console`: CSP đúng §8.8 khi chạy thật; không token trong `localStorage` hay `sessionStorage`; iframe Tier-0 có `sandbox` mà không có `allow-same-origin` | §13.4.3 (phát sinh khi đối chiếu TST-SEC-07) | SEC hoặc E2E | e2e / G1 | **U** |

#### 13.5.3 Phạm vi mở rộng của ID có sẵn

Mười ID đã có ở [09] mà 03 đòi thêm phần kiểm; [09] ghi phần thêm vào phạm vi của ID (RUL-18: ID vẫn do [09] giữ).

| # | ID có sẵn | Phạm vi theo [09] | Phần 03 thêm | Nơi ở 03 | Chạy ở |
|---|---|---|---|---|---|
| 1 | TST-SEC-02 | chữ ký JWT, xoay, hết hạn, tái dùng refresh | cookie, CSRF, CORS, Origin và tiêu đề bảo mật của `svc-api`, `web`, `ops-console` | §8.3; §8.8; §8.13 hàng 4 | integration / G0 |
| 2 | TST-SEC-06 | PII, token, bí mật trong log | vết, metric, `otel_data`, `app_logs` và thân lỗi, bằng chuỗi mồi qua mọi đường vào | §11.2.5; §11.8 hàng 2 | integration / G0 và G4 |
| 3 | TST-SEC-05 | bí mật trong repo hoặc sản phẩm dựng | chế độ `image` (mọi layer) và `compose config` | §12.6.1 hàng 2; §12.10 hàng 3; §4.14 hàng 4 | supply / G0 |
| 4 | TST-SEC-08 | nguồn ngoài allowlist, giấy phép, payload vượt giới hạn ở nạp dữ liệu | trần thân HTTP của `svc-api` (E-API-005) | §8.10 hàng 5 | integration / G0 |
| 5 | TST-SEC-09 | khóa phiên bản, digest image, quét phụ thuộc, script cài đặt | cứng hóa container đang chạy: người dùng, capability, `no-new-privileges`, root FS, không `docker.sock` | §4.9; §4.14 hàng 2; §12.7 | supply / G0 |
| 6 | TST-INT-10 | Compose khởi động sạch, health, ready, E2E smoke | `HCOS_OTEL_ENABLED` = `false`: không kết nối OTLP, `/metrics` vẫn phục vụ, log ra `stdout` | §11.8 hàng 8 | integration / G0 |
| 7 | TST-INT-11 | mất Redis, Mongo, MySQL, worker, Cortex | Redis từ chối (`NOPERM`); AOF Redis hỏng (khởi động rỗng, phát lại outbox); hỏng collector, Mongo của `app_logs`, Prometheus | §7.3; §10.6 hàng 11; §11.8 hàng 7 | integration / G0 và G1 |
| 8 | TST-PERF-09 | `/metrics` và `trace_id` xuyên dịch vụ | vết qua `svc-api`, bus, `svc-sim` và kho kết quả; mọi mục tiêu `/metrics` trả 200 kèm `hcos_build_info` | §11.8 hàng 1 | bench / G0 |
| 9 | BM-API-01 | độ trễ API dưới tải ([01 §12.8]) | chạy ở hai chế độ `HCOS_OTEL_ENABLED`, so tỉ số chi phí ở §11.7.4 | §11.8 hàng 15 | bench / G1 |
| 10 | TST-DET-01 | replay tất định cùng bộ ba phiên bản | quan sát phần manifest: `code_sha`, digest image, băm tệp khóa; thiếu digest ⇒ `unpinned_image` | §12.10 hàng 10 | integration / G1 |

### 13.6 Đề xuất quyết định kiến trúc

Mười ba quyết định phát sinh khi viết §4–§12 mà [14] chưa có ADR. Tất cả là `đề xuất`; ID do [14] cấp và chương này chỉ gọi chúng bằng tên.

| # | Quyết định đề xuất (ADR mới) | Nội dung | Nơi ở 03 | ADR đã có liên quan | Điều kiện chốt |
|---|---|---|---|---|---|
| 1 | `edge`: reverse proxy chấm dứt TLS trong Compose | hồ sơ tùy chọn `edge` để cookie `Secure` và HSTS chạy được ở `prod-like` mà không thêm dịch vụ ngoài Compose | §4.11 | ADR-014; ADR-033 | trước G4; kiểm cookie `Secure` ở `prod-like` |
| 2 | Lấy mẫu vết ở collector, metric kéo qua cổng quản trị | SDK lấy mẫu 1.0; lấy mẫu đuôi giữ vết lỗi, vết chậm, vết của run và job; metric không đi qua OTLP | §11.4; §11.5.3 | ADR-032 | P1-OBS-01 đo chi phí |
| 3 | Đường log | `stdout` JSON cộng OTLP; chỉ `warn` và `error` vào Mongo `app_logs` có TTL; `audit_log` ở MySQL chỉ thêm | §11.1; §11.2 | ADR-004; ADR-032 | P1-OBS-01 |
| 4 | Giới hạn tốc độ năm lớp | L1 đến L5; cửa sổ cố định bằng `INCR` và `EXPIRE`; Redis tắt thì L1 trả 503 và L2 dùng bộ nhớ | §9.2 | ADR-011 | BM-API-01 ở G1 |
| 5 | Ngắt mạch và lan truyền thời hạn | thời hạn tổng 30000 ms; ngắt mạch từ `svc-api` và từ `svc-sim` tới Cortex; thử lại theo §9.4 | §9.4; §9.5 | ADR-021 | G1 |
| 6 | Vòng đời token làm mới | không ân hạn; client làm mới theo một luồng; trần tuyệt đối của họ 30 ngày; phát token qua thân cho client không phải trình duyệt | §8.1; §8.2 | ADR-014 | TST-E2E có làm mới đồng thời |
| 7 | Băm mật khẩu | Argon2id; tối đa 2 lần băm cùng lúc mỗi bản `svc-api`; mật khẩu từ 12 đến 128 ký tự, chuẩn hóa NFKC | §8.4 | ADR-014 | P1-AUT-01 đo |
| 8 | Sao lưu và khôi phục | dump logic cộng nhật ký nhị phân cho MySQL; dump logic cho MongoDB; hai tài khoản `backup` và `restore` riêng; hồ sơ `backup` và job `restore` | §10.2 | ADR-004; ADR-033 | P9-DEV-01 |
| 9 | Lưu giữ dữ liệu | hai bộ quét (`svc-api`, `svc-ingest`); cờ `retention.freeze`; hành động `purge` nội bộ; ghim run | §10.1; §10.5 | ADR-004; ADR-038 | G1 |
| 10 | Định dạng artifact và thư viện ghi | Parquet cho dữ liệu đã xử lý; `artifacts.json` băm mọi tệp; thư viện Node theo §13.5.1 hàng 13 | §10.3 | ADR-004; ADR-019 | P1-ING-01 |
| 11 | Script cài đặt và tuổi tối thiểu của gói | chặn script cài đặt ngoài `allow_scripts`; không cài bản đăng chưa đủ 7 ngày; đường A hiện hành, đường B (npm 12) khi đủ điều kiện ở §1.7 | §12.3; §1.7 | ADR-006; ADR-007 | `unit` và `integration` xanh một chu kỳ trên npm 12 |
| 12 | Nền tảng CI | GitHub Actions hoặc GitLab CI theo các yêu cầu ở §12.8.1 | §12.8.1 | ADR-031 | P0-DEV-04 |
| 13 | Job `release`, SBOM và chữ ký | `release` dựng, quét, tạo SBOM, đẩy theo digest, ghi manifest; ký image ngoài MVP | §12.8.3; §12.7 | ADR-031 | trước G4 |

### 13.7 Kiểm chứng

Các kiểm của chương là kiểm tài liệu, chạy bằng tập lệnh của R-ARCH trên bản gom; cột "Chạy ở" ghi nơi chạy.

| # | Kiểm | Mục tiêu | Đạt khi | Chạy ở | Nhãn |
|---|---|---|---|---|---|
| 1 | Sổ U khớp | §13.2.1 | chạy lại tập lệnh đếm (§13.2.2) trên §0–§12: mọi ô của bảng khớp, 0 ô lệch | tập lệnh tài liệu / mọi PR đổi 03 | **C** |
| 2 | Sổ biến khớp | §13.3 | mọi `HCOS_*` dùng trong văn bản có hàng định nghĩa; hàng thứ hai của mỗi tên lặp (§13.3.1 hàng 4) không mâu thuẫn hàng chung; bảng ở §13.3.3 có 40 hàng | tập lệnh tài liệu / mọi PR đổi 03 | **C** |
| 3 | Tham chiếu tới §13 | §0–§12 | mọi "§13.x" trong §0–§12 trỏ tới mục có thật ở chương này; mọi "hàng N" dẫn từ chương này có hàng N ở mục được dẫn; 0 tham chiếu hỏng | tập lệnh tài liệu / mọi PR đổi 03 | **C** |
| 4 | Không định nghĩa ID | §13 | công cụ ID ở chế độ định nghĩa không thấy định nghĩa ID thuộc tài liệu khác trong chương này; 0 định nghĩa | `id-lint` | **C** |
| 5 | Điểm mở đủ cột | §13.5.1 | 31 hàng, mỗi hàng đủ bảy ô không rỗng | tập lệnh tài liệu / mọi PR đổi 03 | **C** |
| 6 | Ca kiểm mới khớp nơi đòi | §13.5.2 | mỗi hàng "ca kiểm mới" ở §9.7, §10.6, §11.8, §12.10, hàng "chưa có mã" ở §4.14 và đoạn kiểm ACL ở §7.3 có đúng một hàng ở đây, cộng một hàng phát sinh ở §13.4.3: 34 = 33 + 1; cột "Chạy ở" và "Nhãn" khớp hàng gốc | tập lệnh tài liệu / mọi PR đổi 03 | **C** |
| 7 | Bảng TST-SEC đúng | §13.4.3 | từng dòng trong 38 dòng có ID đang dùng đúng như ghi ở tài liệu đích tại thời điểm đọc: 38 trên 38 khớp | tập lệnh tài liệu / mọi PR đổi 03 | **C** |
| 8 | Trích dẫn TST-SEC trong 03 | §0–§12 | mọi TST-SEC trong 03 khớp nghĩa theo [09] và theo phạm vi mở rộng ở §13.5.3; chỗ đã sửa ghi ở §13.4.2 | rà soát của R-REV / mọi PR đổi 03 | **T** |
| 9 | Chương sạch lỗi | §13 | công cụ kiểm Markdown báo 0 lỗi, 0 cảnh báo: không từ khóa việc dở, không dấu gạch đứng trong ô, mọi bảng đủ cột | tập lệnh tài liệu / mọi PR đổi 03 | **C** |
| 10 | Bản gom | bản gom | bản gom chứa đủ §0–§13 của 03; số mục và kích thước khớp các tệp nguồn | tập lệnh tài liệu / mỗi lần dựng bản gom | **C** |
