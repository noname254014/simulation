# PROJECT_STATUS — trạng thái dự án (HUSIP / Hanoi City OS)

> Đọc file này đầu mỗi phiên. Cập nhật trước khi kết thúc phiên. Chỉ ghi "đã làm" khi đã chạy kiểm tra và xem kết quả.
> Cập nhật: **2027-01-02** (metro, giờ Hà Nội, kịch bản động đất). Đọc mục 0 trước; mục 0b là đợt 29–31/12, các mục 1–10 là lịch sử đến 29/12.

## 0. Đợt 1–2/1/2027: metro, giờ Hà Nội, động đất

### Nhánh
`feat/metro-quake` (tách từ `feat/hanoi-osm-city` @ `63b16f8`, **chưa gộp**). `main` vẫn `e361979`.

### Đã làm
- **Metro tuyến 2** (đang thi công, khởi công 9/10/2025): vẽ đoạn trong khung theo các phố công bố (C8–C10), hiển thị xuyên đất, nét đứt; nút "Xem trước khi vận hành" cho tàu chạy với nhu cầu **giả định**. Nguồn: ENR, VTC News (ghi trong `public/city/hanoi_metro_line2.json`).
- **Metro đang chạy** (2A, 3.1): sơ đồ theo **lịch chạy tàu 2027** (không phải GPS); giờ cuối tuần giả định như ngày thường.
- **Giờ thật Hà Nội** (UTC+7) khi mở trang; nút quay lại giờ thật. Nút "Theo tàu" trước đó không làm gì, nay bám tàu.
- **Động đất** (`events/quake.ts`, `physics/seismic.ts`): rung chấn Akkar & Bommer (2010); hư hại theo đường cong PGA tương đương HAZUS (nhà trước quy chuẩn), **hiệu chỉnh hình dạng phổ** theo HAZUS §5.4.3 (Bảng 5-35); gạch đá chắn đường, cháy, mất điện đèn giao thông, metro dừng, người ra chỗ trống rồi quay về. Hai kịch bản sẵn; rung màn hình (tắt khi giảm chuyển động) và băng cảnh báo.

### Sai lệch đã tìm thấy và sửa
Đường cong HAZUS được lập cho trận khoảng M7; dùng thẳng cho trận nhỏ thì phóng đại thiệt hại. Với Mw 5,5 cách 10 km trên 13.827 nhà: **3.932 → 926** nhà hư hại nặng trở lên (kỳ vọng), 202 → 28 nhà sập.

### Kiểm chứng và kiểm thử (2/1/2027)
| Lệnh | Kết quả |
|---|---|
| `tsx tools/verify_ab2010.ts AK10_MEAN.csv` (bảng của OpenQuake, tải khi cần) | 75 giá trị, lệch tối đa 0,034 % |
| Trung vị HAZUS so với tệp DamageAndLossModelLibrary | khớp cả 5 loại nhà |
| `tsx tools/quake_test.ts` (mới, trong CI) | 7/7 |
| `tsx tools/metro_test.ts` (mới, trong CI) / `osm_city_test.ts` | 5/5 · 7/7 |
| `scn_test` / `nn_test` / `ai_test` / `ensemble_test` | 13/13 · 8/8 · 10/10 · 10/10 |
| `env_test`, `storm_test`, `flood_numerics_test` | chạy xong (hai tệp đầu không có ngưỡng) |
| `npm run typecheck`, `npm run build` | đạt |
| Chụp màn hình kịch bản động đất trên phố thật | đã xem; không lỗi console |

### Trạng thái khoa học
Chỉ **kiểm chứng mã** so với công thức và bảng công bố. **Chưa thẩm định** với trận động đất nào ở Hà Nội. Loại nhà, tỉ lệ gạch đá là giả định; không tính khuếch đại nền ngoài lớp nền, dư chấn không cộng dồn, không tính thương vong. Không phải đánh giá rủi ro.

## 0b. Đợt 29–31/12: bản đồ xác suất ngập và phố Hà Nội thật

### Nhánh và commit
- `main` @ `e361979`: **không đổi** trong đợt này.
- `feat/flood-ensemble` (đã đẩy, **chưa gộp**): `da096d6` (tăng tốc bộ giải ngập), `588d58c` (bản đồ xác suất).
- `feat/hanoi-osm-city` (tách từ nhánh trên, **chưa gộp**): `1c3050d` (nhập OSM), `149b31e` (dữ liệu), `07bd1ce` (địa hình, vật lý), `cf3d596` (hình ảnh, giao diện), sau đó là commit sửa `ui_smoke` và commit tài liệu này.

### Đã làm
- Tab **Xác suất**: một trận mưa thiết kế chạy 8/16/32 lần, đổi mưa, cống, thấm, độ nhám, bơm, độ ẩm đất (bản đồ thật thêm độ gồ ghề mặt đất) theo lấy mẫu siêu khối Latin; chạy trong Web Worker, hủy được, tải JSON; bản đồ tô tỉ lệ kịch bản ngập từ 10 hoặc 30 cm.
- **Phố thật** (khung 21.0215–21.0435 B, 105.8425–105.8655 Đ, dữ liệu OSM 29/12): 13.827 nhà, 735 nút, 1.591 đoạn đường, Hồ Gươm có đảo, sông Hồng, cầu Long Biên, Chương Dương, Thê Húc. Ghi công "© OpenStreetMap contributors (ODbL 1.0)" trên màn hình và trong `public/city/ATTRIBUTION.md`.
- Vẽ phố, vỉa hè, lối đi bộ, bờ hồ đá, cầu, mô hình minh họa vài địa danh, nhãn tự tránh chồng. Chọn dữ liệu ở tab Thành phố (mặc định phố thật; `?city=synthetic` là thành phố tổng hợp cũ).

### Lỗi tìm thấy khi chạy thử và đã sửa
| Lỗi | Biểu hiện |
|---|---|
| Nhà nằm trên ô nước (đảo đền Ngọc Sơn, nhà sát hồ) đọc độ sâu hồ | "Ngập tầng trệt 4" khi chưa mưa |
| Mặt nước và mặt đất cách nhau 8 cm, camera xa không phân biệt được | Mảng xanh vỡ trên sông Hồng |
| Mưa nâng hồ vài cm cũng bị tô màu nước lũ | Cả Hồ Gươm xám khi mưa |
| Nước ngập màu xám lẫn mặt đường | Khó thấy chỗ ngập |
| Hộp mưa cỡ cố định | Nhìn xa giống một khối bụi trên thành phố |
| Thanh trạng thái rộng hơn khoảng trống giữa hai bảng | Bị bảng trái che mất đồng hồ khi chạy kịch bản; trên điện thoại ẩn luôn dòng ghi công OpenStreetMap |

### Kiểm thử đã chạy (31/12, mã tại `cf3d596`; typecheck, build và `ui_smoke` chạy lại sau commit sửa bố cục)
| Lệnh | Kết quả |
|---|---|
| `python3 -m pytest` (simulation-core) | 1819 đạt |
| `tsx tools/osm_city_test.ts` (mới, có trong CI) | 7/7 |
| `tsx tools/ensemble_test.ts` / `flood_numerics_test.ts` | 10/10 · đạt hết |
| `tsx tools/scn_test.ts` / `nn_test.ts` / `ai_test.ts` | 13/13 · 8/8 · 10/10 |
| `tsx tools/env_test.ts`, `storm_test.ts` | chạy xong (in số liệu, không có ngưỡng) |
| `npm run typecheck`, `npm run build` | đạt (cảnh báo cũ: một chunk > 500 kB) |
| `node tools/ui_smoke.cjs` trên phố thật | 11/11, không lỗi console. Một lần chạy trước đó báo lỗi ở bước tổ hợp vì một kịch bản kịp xong trước khi bấm Hủy; phép kiểm đã sửa để chấp nhận kết quả dở dang |
| Xem ảnh chụp: tổng thể, từ trên, hồ, cầu, Nhà hát Lớn, Nhà thờ Lớn, khu chợ, mưa lớn, bão, bản đồ xác suất | đã xem, lỗi thấy được đã sửa |
| Đo khung thanh trạng thái, hai bảng, chú giải, nút ẩn bảng ở 1440, 1000 và 390 px | không chồng nhau |

Đo tốc độ: một bước mô phỏng 2,5–4 ms (Node); tổ hợp 8 kịch bản trên phố thật 163 s với 1 worker trong trình duyệt thử.

### Trạng thái khoa học
Kiểm chứng mã như mục 6. **Thẩm định và hiệu chuẩn: chưa có.** Phố, nhà, hồ, sông theo OSM; **độ cao mặt đất, cống, trạm bơm, mực sông, đê và phần lớn chiều cao nhà là giả định**. Tỉ lệ trên bản đồ xác suất là tỉ lệ kịch bản giả định, không phải xác suất thật.

### Lỗi và hạn chế còn lại của đợt này
1. Không có DEM: mặt đất phẳng 5,0 m, nên bản đồ **không cho biết phố nào ngập trước** trong thực tế.
2. 13.631/13.827 nhà không có thẻ chiều cao; được gán 2–5 tầng hoặc theo loại.
3. Đê là một tường giả định cao 2,5 m theo Yên Phụ → Trần Nhật Duật → Trần Quang Khải → Trần Khánh Dư, không có cửa khẩu.
4. Cầu và mô hình địa danh được đơn giản hóa, chỉ để nhận biết.
5. Kịch bản bão (giật 39 m/s) cho khoảng 58 % nhà hư hại từ cấp DS2; đường cong hư hại chưa thẩm định, có thể quá cao.
6. Tệp phố thật 3,9 MB, tải mỗi lần mở trang. Chưa đo hiệu năng trên GPU thật.

### Ba việc ưu tiên tiếp theo
1. Đưa vào DEM thật (ví dụ Copernicus GLO-30; là mô hình bề mặt, còn gồm nhà cửa). Cần chủ kho tải tệp vì môi trường làm việc không truy cập được.
2. Đối chiếu định tính với các điểm ngập được ghi nhận trong khu vực (không phải hiệu chuẩn).
3. (#3) ca mặt trước ướt–khô đối chiếu Python; đưa `ui_smoke` vào CI.

### Lệnh tiếp tục
```bash
git checkout feat/hanoi-osm-city && npm ci && cd frontend/web
npm run typecheck && npm run build
for t in flood_numerics ensemble osm_city env scn storm nn ai; do npx tsx tools/${t}_test.ts; done
npx vite --host 127.0.0.1 --port 5199 &
NODE_PATH=$(npm root -g):$PWD/../../node_modules node tools/ui_smoke.cjs /tmp/ui_smoke
cd ../../simulation-core && python3 -m pytest -q -p no:cacheprovider
```

## 1. Nhánh và commit (đến 29/12)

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
- `ci/minimal` (workflow `.github/workflows/ci.yml`, #2) đã gộp vào `main` ngày 29/12 (chủ kho đồng ý).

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
7. CI chưa chạy `ui_smoke` (cần cài Chromium).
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

**CI (#2, đã gộp vào `main`):** hai job trên GitHub Actions, chạy mỗi lần đẩy mã và mỗi pull request: web/API (Node 24: `npm ci`, typecheck, build, 6 bộ test headless) và Python (3.11: `pytest`). Lần chạy đầu ngày 29/12 (run `52461109515`) đạt cả hai; `pytest` 1812 đạt.

**Tiếp theo:**
1. (#3) Thêm ca có đất khô vào test đối chiếu với Python (bước đã khớp) và quyết định có giữ giới hạn Froude của TS không.
2. Đưa `ui_smoke` vào CI và cập nhật `docs/report/` về bước thời gian ngập.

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
