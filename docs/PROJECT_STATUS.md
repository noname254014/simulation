# PROJECT_STATUS — trạng thái dự án (HUSIP / Hanoi City OS)

> Đọc file này đầu mỗi phiên. Cập nhật trước khi kết thúc phiên. Chỉ ghi "đã làm" khi đã chạy kiểm tra và xem kết quả.
> Cập nhật: **2026-12-29** (giao diện web và bản đồ 3D; sửa công suất bơm, issue #1).

## 1. Nhánh và commit

- `main` @ `c8f09a7` + commit tài liệu này: đã gộp `feat/web-sa-ban` ngày 29/12 (chủ kho trả lời "Tiếp" khi được hỏi có gộp không), trước đó đã gồm `fix/flood-numerics` (27/12).
- Các commit của đợt giao diện web:
  - `ad43fb1` cảnh 3D: sa bàn, trời, bóng đổ, đèn đêm, kiểu nước
  - `0ae60a8` bản đồ ngập theo cấp độ sâu, nút điều khiển góc nhìn, phông đóng gói, bảng sơn mài
  - `c41ddad` giao diện ứng dụng "Sa bàn Thăng Long", menu theo chương, trang chủ cổng thành
  - `57af296` camera canh sa bàn vào khoảng trống giữa các bảng
  - `eced257` cảnh đêm nhìn từ xa rõ hơn
- Các nhánh `archive/sim-src-2026-12`, `feat/hanoi-live-city`, `fix/section1-hanoi-live-city`, `fix/security-main`, `fix/flood-numerics`, `feat/web-sa-ban` đã nằm trong lịch sử `main` (chưa xóa).
- Muốn bỏ đợt giao diện web: `git revert -m 1 c8f09a7`.
- `fix/pump-units` (commit `ccfb2f0`) đã gộp vào `main` ngày 29/12 bằng `b37fba0` (chủ kho trả lời "Tiếp" khi được hỏi). Muốn bỏ: `git revert -m 1 b37fba0`.
- `ci/minimal`, tách từ `main`: workflow `.github/workflows/ci.yml` (#2), **chưa gộp, chờ chủ kho duyệt**.

## 2. Việc đã làm (28–29/12): giao diện web và bản đồ 3D

Đợt này **chỉ đổi phần hiển thị**. Không đổi mã mô phỏng: `lib/hanoiLive` ngoài thư mục `render/`, `simulation-core/` và `backend/` giữ nguyên.

- **Bản đồ 3D sống:** mô hình sa bàn (bệ sơn mài, viền thiếp vàng, thước 500 m, mũi tên bắc, biển ghi "chưa hiệu chỉnh"); trời theo giờ và thời tiết; bóng đổ; cửa sổ và đèn đường ban đêm (tắt khi mất điện); xe có đèn; nước sông hồ.
- **Ngập:** hai kiểu xem là "Nước thực cảnh" và "Theo độ sâu" (5 cấp, ngưỡng 5 cm, mốc 10 cm trùng với diện tích ngập ở bảng số liệu). Chú giải ghi rõ không dùng để quyết định đi lại.
- **Điều khiển:** đồ họa đẹp/nhẹ, bay quanh, camera quỹ đạo/từ trên tự canh theo bảng đang mở.
- **Ứng dụng:** chủ đề mực/sơn/vàng cho nền đêm và nền giấy; trang chủ, menu, đăng nhập; phông đóng gói qua `@fontsource` (không còn tải từ Google Fonts). Hình vẽ là nét gốc, đứng yên khi người dùng tắt chuyển động.
- Trang "Hà Nội 3D · phát lại" chỉ đổi bảng điều khiển; cảnh 3D của trang này **vẫn kiểu cũ**.

## 3. Lỗi có sẵn đã phát hiện và sửa

| Lỗi | Ảnh hưởng trước khi sửa |
|---|---|
| Tam giác mặt đất quay mặt xuống (`liveGround.ts`) | Đất ướt, bùn, cỏ không bao giờ hiện ra |
| anime.js v4 bỏ qua `direction: "alternate"` (`animate.ts`) | Hiệu ứng lặp giật về đầu |
| CSS `.metric-value span + span` | Số liệu chính hiển thị cỡ chữ đơn vị |
| Lưới trang chủ không co; ô đăng nhập co theo chữ | Tràn ngang trên điện thoại; ô nhập rất hẹp |
| Trang đăng nhập ghi "33 module phân tích" | Giao diện có 35; nay đếm từ danh sách chung |
| Bảng điều khiển đè lên mô hình trong trang "Sa bàn sống" | Khoảng một nửa thành phố bị che |
| Bảng số liệu phát lại ghi "thời gian thực" | Thực ra là phát lại kết quả; đã đổi tên |

## 4. Tệp thay đổi

`git diff --stat c856b7a` trên nhánh: `frontend/web/src/**` (chính là `lib/hanoiLive/render/`, `components/`, `pages/`, các file CSS), `index.html`, `live.html`, `package.json`, `package-lock.json` (thêm 4 gói phông), `docs/PROJECT_STATUS.md`.

## 5. Kiểm thử đã chạy (28–29/12/2026)

| Lệnh / cách kiểm | Kết quả |
|---|---|
| `npm run typecheck`, `npm run build` (`@hcos/web`) | đạt (cảnh báo sẵn có: một chunk > 500 kB) |
| `node tools/ui_smoke.cjs` (trang `live.html`, Chromium headless) | 10/10 đạt, không có lỗi console của ứng dụng |
| `tsx tools/flood_numerics_test.ts` | 12/12 đạt |
| `tsx tools/scn_test.ts` / `nn_test.ts` / `ai_test.ts` | 12/12, 8/8, 10/10 đạt (đợt giao diện; số mới ở mục 9) |
| `tsx tools/env_test.ts`, `tools/storm_test.ts` | chạy xong, mã thoát 0 (in số liệu, không có ngưỡng) |
| Xem ảnh chụp: đăng nhập, trang chủ ngày/đêm/điện thoại, phân tích, phát lại, sa bàn sống (trong app, toàn màn hình, điện thoại), ngày/đêm/ngập | đã xem; lỗi thấy được đã sửa |
| `pytest` trong `simulation-core` | **không chạy lại** (không sửa mã Python; lần gần nhất 27/12: 1812 đạt) |

## 6. Trạng thái khoa học

- **Kiểm chứng mã (verification), bộ giải ngập TS (27/12):** nước tĩnh; bảo toàn thể tích; hội tụ bậc hai trên nghiệm giải tích sóng đứng tuyến tính (bậc 2,03–2,04); khớp bộ giải Python chuẩn, RMSE 0,16 mm (ca ướt hoàn toàn, dưới tới hạn).
- **Thẩm định (validation) với quan trắc thật: chưa có.** **Hiệu chuẩn: chưa có.** DEM, sông, cống, trạm bơm là dữ liệu tổng hợp/giả định (nhãn U). Không được coi kết quả ngập là dự báo cho Hà Nội.
- Giao diện mới không làm kết quả đáng tin hơn; nó ghi "dữ liệu tổng hợp · chưa hiệu chỉnh" trên trang chủ, chân trang và bản đồ.

## 7. Lỗi và hạn chế còn tồn tại

1. ~~Công suất bơm sai đơn vị (#1)~~: đã sửa và gộp ngày 29/12.
2. **Hai bộ giải lệch nhau ở mặt trước ướt–khô** (#3): ca vỡ đập xuống đất khô, 120 s, TS bước 0,5 s so với Python `cfl=0.25` lệch RMSE 4,9 mm, lớn nhất 16 mm; so với Python `cfl=0.7` lệch tới 54 mm, phần lớn do bước thời gian.
3. **Chưa đo hiệu năng trên card đồ họa thật.** Chromium headless dựng bằng phần mềm đạt khoảng 10 khung hình/giây; có nút "Đồ họa nhẹ".
4. Cảnh 3D của trang phát lại chưa theo phong cách mới.
5. Trên điện thoại, bảng điều khiển của sa bàn chiếm nửa trên màn hình (ẩn được bằng nút "Ẩn bảng").
6. Lược đồ ngập tiến–lùi vẫn nhạy với bước không đều; `step()` với `dt` lớn chậm hơn trước. Hiện không nơi nào gọi quá 0,5 s.
7. CI (#2) mới có trên `ci/minimal`, chưa gộp. CI chưa chạy `ui_smoke` (cần cài Chromium).
8. `run_id` của `simulation-core` chỉ băm các tệp trong `simulator._CODE_FILES`.
9. `docs/report/` (bản 22/12) còn mô tả bước thời gian ngập cũ.
10. CSP mặc định của `helmet` (`backend/api/src/app.ts`) chặn lời gọi AI bên ngoài (ghi nhận từ đợt kiểm toán trước, chưa kiểm lại).

## 8. Việc dang dở

- Không có việc dang dở trong đợt giao diện web. Việc tiếp theo ở mục 9.

## 9. Việc mới nhất và ba việc ưu tiên tiếp theo

**Đã làm (29/12, #1, đã gộp vào `main`):**
- Công suất bơm là tham số riêng `world.pumpM3s` (m³/s, mặc định 16 nên hành vi mặc định không đổi; giả định, chưa khảo sát), có thanh trượt 0–60.
- Sửa thêm: hai thanh trượt "thoát nước (cống)" và "thấm đất" ghi là áp dụng ngay nhưng chỉ có tác dụng khi dựng lại thành phố.
- Kiểm thử: `scn_test` 13/13 (ca mới trượt trên mã cũ), `flood_numerics_test` 14/14 (thêm 2 ca thể tích bơm), `nn_test` 8/8, `ai_test` 10/10, `env_test`/`storm_test` chạy xong, typecheck, build, `ui_smoke` 10/10.

**CI (#2, nhánh `ci/minimal`):** hai job trên GitHub Actions, chạy mỗi lần đẩy mã và mỗi pull request: web/API (Node 24: `npm ci`, typecheck, build, 6 bộ test headless) và Python (3.11: `pytest`). Lần chạy đầu ngày 29/12 (run `52461109515`) đạt cả hai; `pytest` 1812 đạt.

**Tiếp theo:**
1. Chủ kho duyệt rồi gộp `ci/minimal`.
2. (#3) Thêm ca có đất khô vào test đối chiếu với Python (bước đã khớp) và quyết định có giữ giới hạn Froude của TS không.
3. Đưa `ui_smoke` vào CI và cập nhật `docs/report/` về bước thời gian ngập.

## 10. Đợt 27/12: độ tin cậy số học của bộ giải ngập (`environment/flood.ts`)

Mỗi lỗi được tái hiện trước khi sửa (cùng bộ test chạy trên mã cũ: 11/12 trượt). Tệp mới: `tools/flood_numerics_test.ts`, `tools/make_flood_reference.py`, `tools/fixtures/flood_reference_python.json`.

| Lỗi | Trên mã cũ | Sau khi sửa |
|---|---|---|
| CFL một chiều (0,7·Δx/c) cho lưới hai chiều; bước con không đều gây khuếch đại sóng | Gợn 1 mm, gọi bước 5–100 s: mặt nước lệch tới 3,1 m | ≤ 0,08 mm |
| Ô hồ không được tính trong `h_max` | Ô hồ lệch 4,5–11 m | ≤ 0,08 mm |
| Tối đa 50 bước con, phần còn lại của `dt` bị bỏ âm thầm | `step(600)` chỉ mô phỏng 22 % | Đủ 600 s; `dt`/mưa không hợp lệ thì ném lỗi |
| Ô sông bị rút quá thể tích rồi kẹp về 0 trước khi hạch toán | 36 % nước sinh ra từ hư không (bước 100 s) | Khớp đến 1e-9 |
| Nguồn điểm không được ghi vào lưu lượng vào | `massError()` = 200 | 7e-16 |
| Độ sâu và lưu lượng lưu Float32 | Sai số khối lượng tới 3,0e-3 | 1,3e-13 |

Quy tắc: bước con ≤ `min(0,5 s, 0,7·Δx/√(2·g·h_max))`, các bước con trong một lần gọi bằng nhau.

## 11. Lệnh tiếp tục

```bash
git clone https://github.com/noname254014/simulation && cd simulation
git checkout main
npm ci
cd frontend/web
npm run typecheck && npm run build
npx tsx tools/flood_numerics_test.ts
npx tsx tools/env_test.ts && npx tsx tools/scn_test.ts && npx tsx tools/nn_test.ts && npx tsx tools/ai_test.ts
npx vite --host 127.0.0.1 --port 5199 &                       # máy chủ thử
NODE_PATH=$(npm root -g):$PWD/../../node_modules node tools/ui_smoke.cjs /tmp/ui_smoke   # cần Playwright
cd ../../simulation-core && python3 -m pytest -q -p no:cacheprovider
```

CI chạy các lệnh trên (trừ `ui_smoke`) sau mỗi lần đẩy mã.
