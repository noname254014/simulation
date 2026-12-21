# HANDOFF — "Hà Nội sống" (Live City) · tài liệu bàn giao giữa các phiên

> Đọc file này **trước** khi viết bất kỳ dòng mã nào của giai đoạn Live City. Cập nhật ở cuối mỗi mốc (bảng §4 và nhật ký §7).
> Quy tắc nền của dự án: `AGENTS_RULES.md` (RUL-01…64) và `PLAN.md` nằm trong Project claude.ai "hanoi simu" (đọc bằng công cụ Projects), không nằm trên đĩa.

## 1. Yêu cầu của người dùng (nguyên ý, tiếng Việt, 2026-12-17)

1. Thành phố Hà Nội 3D có **người, xe, vật thể, cây cối, biển báo/biển hiệu, rác, vật thể giao thông, metro**… hoạt động theo logic **có trật tự nhưng ngẫu nhiên**: mỗi người chọn ngẫu nhiên một tòa nhà làm đích, đi bộ / lên xe / đi metro / kết hợp; xe dừng đèn đỏ; bình yên như Hà Nội thật.
2. **Mô phỏng theo kịch bản** (do người dùng tưởng tượng) chỉ phát huy sau khi thành phố đã chạy ổn định.
3. Một **mạng nơ-ron đứng sau vận hành** hệ thống (cả trước khi chạy kịch bản).
4. **Bảng thông số** cho phép chỉnh nhân vật / vật thể **trước** mô phỏng; không liên quan chức năng kịch bản.
5. **Chế độ nâng cao**: ô *prompt* → gọi **API AI ngoài** → dữ liệu trả về để mạng nơ-ron điều phối chỉnh hệ thống. Khi mô phỏng **bắt đầu** và **kết thúc** cũng gọi API AI ngoài và trả câu trả lời cho người dùng.
6. **Mọi vật thể có vật lý**, kể cả tòa nhà và nền đất; sau bão/lũ thành phố phải **khác hẳn và chi tiết** (cây đổ, biển rơi, rác trôi, nhà hỏng, vết nước, bùn…), không phải cảnh trưng bày.
7. **Bảng thông số thực tế theo dõi thời gian thực** khi kịch bản chạy.
8. Chuyên nghiệp, học thuật, có thuật toán, mở rộng được. Tra GitHub khi cần. Để lại file giúp các phiên sau làm tiếp.
9. **Không gửi file lẻ khi đang làm**; chỉ báo % tiến độ. Ở 100%: **zip + 1 HTML + 1 MD** báo cáo cực chi tiết (từng file, từng hàm, code, sơ đồ).
10. Push lên `noname254014/simulation` **nhánh mới** `feat/hanoi-live-city` (đã tạo từ `main` @ `926c3e2`).

> **Cây làm việc chính từ phiên A trở đi là bản clone git** (`/home/claude/simulation`, nhánh `feat/hanoi-live-city`). Bản cũ `/home/claude/proj/simulation-main-swe2d-3d-report-complete` chỉ là bản sao lưu — không sửa ở đó. Nếu thư mục clone mất (phiên mới), clone lại nhánh từ GitHub: `git clone -b feat/hanoi-live-city https://github.com/noname254014/simulation`. `node_modules` không nằm trong repo: chạy `npm ci` ở gốc (hoặc liên kết `node_modules` từ nơi đã cài).

## 2. Kiến trúc (tóm tắt)

```
CityBundle (city.json) ──► World (static) ──► LiveEngine.step(dt=0.5s)
                                                │
   Agents/Planner ─ MNL mode choice ─► legs: walk | moto | car | metro(+walk)
   Traffic (IDM, mixed traffic, gates) · Signals (fixed+adaptive) · Pedestrians · Metro
   Environment: DEM · Flood (LISFLOOD-FP inertial) · Weather (rain, wind gusts)
   Physics/damage: Structures (fragility) · Vegetation · Furniture · Debris/litter · Surface (wet/mud/road damage)
   Scenario events (registry)  ·  KPI + Monitor (real-time panel)
   NeuralOrchestrator (MLP) ◄── AI directive (validated, human-confirmed) ◄── external AI API
                                                │
                                   LiveLayer (Three.js instanced agents/props) ◄── CityScene host
```

Nguyên tắc: lõi **thuần TypeScript, không DOM, tất định** (`Rng` có fork theo tên; không `Math.random`, không giờ hệ thống) → chạy được bằng `tsx` để kiểm thử/benchmark. Viewer Python replay (`CityScene`) **giữ nguyên**, Live là chế độ thứ hai.

Hợp đồng kịch bản: mở rộng từ `simulation-core/city_scenarios.py` (rain, river_overflow, blackout, closure, trees, metro, surge, ped, wind) + loại mới của Live (accident, fire, fog, heat, crowd…). Khóa phẳng (`total_mm`, `duration_s`…), cùng tên với Python để 8 preset cũ nạp được.

AI ngoài: đầu ra LLM = **dữ liệu không tin cậy** (RUL-16/48): parse chặt → validator (whitelist, kẹp biên) → người xác nhận → mới áp dụng. Không khóa API → `LocalHeuristicProvider` (dán nhãn "không phải LLM").

## 3. Quy ước mã

- TS strict, `noUncheckedIndexedAccess`, `erasableSyntaxOnly` (không enum / parameter property) · import **không đuôi** (`./world`) · chạy test bằng `npx tsx`.
- Mỗi module có chú thích đầu file nói *mô hình gì, tài liệu tham khảo nào, nhãn U ở đâu*. Hằng số chưa hiệu chuẩn = nhãn **U** (không phải dự báo).
- Không sửa 11 file Python băm trong `simulator._CODE_FILES` (đổi `CODE_SHA256`).
- Không commit `node_modules/`, `dist/`, `__pycache__/`.

## 4. Tiến độ (cập nhật cuối mỗi mốc)

| Mốc | Trọng số | Trạng thái |
|---|---|---|
| M1 Khảo sát + bàn giao + nhánh GitHub | 5 | xong |
| M2 Lõi sống (`rng params world routing signals traffic pedestrians metro agents kpi engine`) | 22 | xong |
| M3 Môi trường + vật lý/hư hại (`environment/*`, `physics/*`) + dựng hình 3D (`render/*`: nhà shader hư hại, mặt đất+nước, xe/người/metro, cây/đồ đường phố/rác, khí quyển) | 20 | xong; **gió đã hiệu chỉnh lại** (xem §5.8) |
| M4 Mạng nơ-ron: `nn/*` + `simulation-core/neural_orchestrator.py` + song song TS↔Python + CEM tuner | 13 | mã + test xong; **còn: thu dữ liệu BC → huấn luyện → `public/city/orchestrator_weights.json` → đánh giá vs "off"** |
| M5 Kịch bản: `events/*` (14 loại sự kiện, 11 preset, kết quả trước/sau) | 10 | xong (`tools/scn_test.ts` 12 test) |
| M6 UI: `app/LiveApp.ts`, `ai/*` + `scripts/ai-proxy.mjs`, trang `/hanoi-live` (6 tab + bảng giám sát) | 13 | xong, đã thử bằng Playwright |
| M7 Kiểm thử tổng | 7 | một phần (tsc, vite build, 4 bộ test tsx đã xanh); còn chạy lại toàn bộ cuối cùng |
| M8 Báo cáo MD + HTML + sơ đồ + zip | 10 | chưa |

## 5. Quyết định thiết kế đã chốt (đừng đảo lại nếu không có lý do)

1. Lõi sống viết bằng **TypeScript chạy trong trình duyệt** (không cần backend/MongoDB); Python `simulation-core` vẫn là bộ giải tham chiếu cho replay.
2. **Mô hình xe**: IDM (Treiber–Hennecke–Helbing 2000) + dòng hỗn hợp xe máy (độ lệch ngang, lách), cổng giao lộ theo đặt chỗ (đèn / nhường), chống khóa giao lộ bằng kiểm tra chỗ trống phía sau.
3. **Chọn phương thức**: multinomial logit với nhiễu Gumbel; hành trình đa chặng (`walk`, `moto`, `car`, `walk+metro+walk`); đích chọn theo trọng lực (độ hấp dẫn × e^(−βd)) trên mẫu con 40 tòa nhà.
4. **Ngập**: LISFLOOD-FP quán tính (Bates, Horritt, Fewtrell 2010) trên lưới ~20 m, DEM **tổng hợp** (nhãn U) cho tới khi có DEM thật; rác bị cuốn làm tắc cống (phản hồi vật lý).
5. **Hư hại công trình**: đường cong mong manh lognormal, hư hại **đơn điệu** (cummax) trừ sự kiện sửa chữa tường minh (khớp doc 20 VUL).
6. **Mạng nơ-ron**: MLP điều phối cấp thành phố (16→32→16→8) + (tùy chọn) SignalNet dùng chung trọng số cho từng giao lộ; huấn luyện Python/numpy bằng bắt chước chuyên gia (+DAgger), suy luận TS; **phải thắng baseline** trong benchmark, nếu không thì gỡ (RUL-54).
7. Tham khảo đã xem (chỉ đọc mô tả, **không** sao chép mã): GitHub `Segzman/traffic-sim` (IDM·MOBIL·SFM), `TANCP1995/SUMO-MP` (max-pressure), CityFlow; bài báo: Treiber 2000, Varaiya 2013, Helbing–Molnár 1995, Zhang 2019 (CityFlow), Lopez 2018 (SUMO), Ben-Akiva–Lerman 1985, Bates 2010, Ross 2011 (DAgger).
8. **Hiệu chỉnh gió (2026-12-21)**: bản đầu quá mong manh (bão 30 m/s phá ~96 % nhà, mọi cây). Hiện: kính m_w = 38 m/s, mái 40/52/48/56/42 (dân cư/chung cư/thương mại/văn phòng/khác), sập 62–85, cây Vc = 30 + 16u, preset `typhoon` gió 27 m/s, `compound` 25 m/s. Kết quả quét (`tools/wind_sweep.ts`, gió TB → giật đỉnh → % cây đổ / DS2+): 22→30,0 m/s: 0 % / 31 %; 25→34,0: 6,5 % / 47 %; 27→36,7: 21 % / 59 %; 30→40,6: 45 % / 73 %. **Nhãn U** (hình dạng đường mong manh kiểu HAZUS/Eurocode, không hiệu chuẩn cho nhà Hà Nội) — đừng trình bày như dự báo.

## 6. Chạy & kiểm

```bash
cd frontend/web
# kiểu + build
../../node_modules/.bin/tsc -p tsconfig.app.json --noEmit
../../node_modules/.bin/tsc -p tsconfig.node.json --noEmit
../../node_modules/.bin/vite build                      # 3 trang: main, city (/hanoi3d), live (/hanoi-live)
../../node_modules/.bin/vite --host 127.0.0.1 --port 5199   # dev: http://127.0.0.1:5199/live.html  (?debug => window.__liveApp)

# kiểm thử headless (mỗi lệnh in "N tests passed")
../../node_modules/.bin/tsx tools/env_test.ts           # bảo toàn khối lượng lũ
../../node_modules/.bin/tsx tools/storm_test.ts         # bão 40 phút + 3 h sau bão
../../node_modules/.bin/tsx tools/live_bench.ts         # thành phố yên bình, tốc độ
../../node_modules/.bin/tsx tools/scn_test.ts           # 12 test kịch bản
../../node_modules/.bin/tsx tools/ai_test.ts            # 10 test cầu nối AI (kể cả proxy giả)
../../node_modules/.bin/tsx tools/nn_test.ts            # 8 test mạng nơ-ron
../../node_modules/.bin/tsx tools/wind_sweep.ts 22 25 27 30   # quét hư hại theo gió (công cụ hiệu chỉnh)

# mạng nơ-ron: chỉnh teacher bằng CEM (mỗi vòng ~5-8 phút, 2 tiến trình) rồi chưng cất
../../node_modules/.bin/tsx tools/nn_tune.ts --init tools/out/theta_best.json --iters 1 --pop 8 --procs 2
../../node_modules/.bin/tsx tools/nn_job.ts '{"mode":"teacher","scripts":["calm_pm"],"scale":0.9,"seed":11}'
../../node_modules/.bin/tsx tools/nn_eval.ts --weights public/city/orchestrator_weights.json
../../node_modules/.bin/tsx tools/nn_parity.ts          # TS <-> Python MLP (sai khác ~1e-16)

# proxy giữ khóa API (khóa chỉ nằm ở biến môi trường của proxy, không bao giờ vào trình duyệt/git)
AI_KIND=openai AI_API_KEY=... AI_UPSTREAM_URL=https://api.openai.com/v1 AI_MODEL=... node scripts/ai-proxy.mjs   # 127.0.0.1:8787

# Python
cd ../../simulation-core && python3 -m pytest tests -q -p no:cacheprovider
python3 neural_orchestrator.py train --help
```

Lưu ý vận hành: **không sửa file lõi mô phỏng khi tuner đang chạy** (mỗi `nn_job` là một tiến trình mới đọc lại mã). Sandbox có thể khởi động lại giữa chừng — tiến trình nền bị mất, tệp vẫn còn; tuner có `--init` để chạy tiếp từ `tools/out/theta_best.json`. Phông Google bị chặn trong sandbox (chỉ là lỗi console vô hại khi test headless).

## 7. Nhật ký phiên

- 2026-12-17 (phiên A): đọc PLAN/AGENTS_RULES; khảo sát `CityScene`/`geometry`/`city.json` (72 nút, 212 liên kết, 8 đèn, 880 nhà, 1 tuyến metro); viết `rng.ts`, `params.ts`, `world.ts`, `routing.ts`. **Việc kế tiếp:** `signals.ts` → `traffic.ts` → `pedestrians.ts` → `metro.ts` → `planner.ts` → `engine.ts` → chạy headless.

- 2026-12-17 (phiên A, tiếp): clone `noname254014/simulation`, tạo nhánh `feat/hanoi-live-city`, chép `simulation-core` (bản hoàn chỉnh), viewer replay `/hanoi3d` (+`city.html`, `public/city`), `lib/hanoiCity`, `lib/hanoiLive` vào đúng cây remote (giữ nguyên backend/frontend mới hơn của chủ repo; chỉ ghép 3 sửa nhỏ: `vite.config.ts` (2 input), `App.tsx` (route `/hanoi3d`), `AppShell.tsx` (mục menu 07)). `tsc` sạch + `vite build` OK (main + city). Sửa `routing.ts` cho `erasableSyntaxOnly`. **Việc kế tiếp:** `signals.ts` → `traffic.ts` → … (xem §4).
- 2026-12-18 (phiên B): viết `signals.ts` (2 pha, chia xanh thích ứng theo hàng đợi, mất điện), `traffic.ts` (IDM + dòng hỗn hợp xe máy lách làn, cổng giao lộ: đèn / FIFO+hộp giao lộ / chống tràn hàng đợi, vật cản, ngập làm chết máy), `pedestrians.ts` (đi phải vỉa hè, chờ đèn, băng qua), `metro.ts` (tàu qua lại, hành khách riêng lẻ), `agents.ts` (gravity + MNL + chuỗi chặng), `kpi.ts`, `engine.ts`, `tools/live_bench.ts`. Gỡ lỗi nhờ smoke test: (1) spawn đè xe sắp vào link, (2) xe đã giữ hộp giao lộ bị `winner` khóa (deadlock), (3) điểm dừng đích không đạt do cân bằng IDM s0, (4) trượt ngang đè xe lân cận. Kết quả: 3500 tác tử, 120 phút mô phỏng trong 6,7 s (≈1070× thời gian thực, 0,47 ms/bước), ~100–120 xe, tốc độ TB ~31 km/h, tỉ lệ chuyến đi bộ/xe máy/ô tô/metro ≈ 49/41/5/12 % (nhãn U). Còn thấy ~1 cặp xe chồng nhẹ ở giao lộ (chấp nhận, ghi trong báo cáo).
- **Việc kế tiếp (M3):** `environment/{dem,flood,weather}.ts`, `physics/{structures,vegetation,furniture,debris,surface}.ts`, rồi `render/*` + móc `CityScene`.
- **Push GitHub:** đang bị 403 (Claude GitHub App chưa có quyền ghi vào repo). Commit nằm cục bộ trong `/home/claude/simulation`; khi có quyền: `git -c push.negotiate=true push -u origin feat/hanoi-live-city`.
- 2026-12-18 (phiên B, tiếp): M3 phần mô phỏng xong. `environment/terrain.ts` (lưới 20 m 139x91, DEM tổng hợp nhãn U, độ xốp tòa nhà, sông phía đông x 1380–1680), `flood.ts` (LISFLOOD-FP quán tính + porosity, mưa/thấm/cống/trạm bơm/tràn sông; bảo toàn khối lượng < 0,2 % trong `tools/env_test.ts`), `weather.ts` (mưa tắt dần, gió trung bình + giật OU sigma=0,1 V+0,3), `physics/structures.ts` (cửa kính/mái/sập/ngập, cummax), `vegetation.ts` (2262 cây, Vc 28–42 m/s × đất bão hòa, đổ → vật cản giao thông, đội dọn ưu tiên trục chính), `furniture.ts` (4202 vật: đèn, biển, thùng rác, cột đèn tín hiệu, biển quảng cáo, biển hiệu), `debris.ts` (4000 hạt: rác, lá, cành, kính, tôn, gạch; gió cuốn, nước cuốn, kẹt cống → tăng tắc cống), `surface.ts` (bùn, hư hại mặt đường), `environment.ts` (gộp + `snapshot()` cho bảng giám sát). Engine tích hợp: `engine.environment`, người dân ở nhà khi bão, trú mưa, xe bỏ xe khi kẹt > 900 s, tuyến bị chặn thì tự tìm đường vòng.
- Kết quả `tools/storm_test.ts` (mưa 110 mm/h + gió 26 m/s + tràn sông 250 m3/s trong 40 phút): trước bão 880 nhà DS0; sau: 18/130/389/333/10 (DS0–4), 71 % kính vỡ, 46 % mái mất, 1379 cây đổ, 2679 vật dụng ngã, ngập tối đa 1,7 m, 147 tuyến bị chặn → sau 3 h còn 100 tuyến (đội dọn). Calm city: 1,63 ms/bước (306× thời gian thực).
- **Việc kế tiếp:** (1) vẽ 3D: `render/LiveLayer.ts` (instanced xe máy/ô tô/người/tàu/cây/biển/rác), cập nhật hình học tòa nhà theo hư hại, mặt đất (nước/bùn), móc `CityScene.setLive()`; (2) M4 mạng nơ-ron; (3) M5 kịch bản; (4) M6 UI + AI; (5) M7–M8 kiểm thử + báo cáo.
- Ghi chú vận hành: `PARAM_SPECS` cần thêm các tham số mới nếu muốn chỉnh (`world.cleanupCrews` max 10). Push GitHub chờ quyền ghi (đã gửi bundle `hanoi-live-city.bundle` cho người dùng ở phiên B).
- 2026-12-19…21 (phiên C, nhiều cửa sổ 5 giờ): **M3 dựng hình** (`render/LiveRenderer.ts`, shader hư hại nhà qua DataTexture, mặt đất + nước lũ, instanced xe/người/metro/cây/đồ đường phố/rác, khí quyển + sét + đêm; mất điện làm tối đèn). **M4** `nn/{specs,mlp,features,teacher,orchestrator,scenarios,episode}.ts` (MLP 16→32→16→8, 8 núm điều khiển, lá chắn an toàn tĩnh, ra quyết định mỗi 15 s mô phỏng; chế độ off/teacher/nn; gợi ý AI trộn trọng số ≤ 0,8 và hết hạn; DAgger) + `simulation-core/neural_orchestrator.py` (huấn luyện numpy Adam, định dạng `hanoi-orchestrator-weights/1`, khớp TS 1e-16). **Cầu nối AI** `ai/*`: OpenAI-tương thích, Anthropic, proxy giữ khóa `scripts/ai-proxy.mjs`, `LocalHeuristicProvider` (dán nhãn "không phải LLM"); đầu ra LLM → trích JSON chặt → `validateDirective` (kẹp biên, ≤12 tham số, ≤40 sự kiện) → người xác nhận → gợi ý cho NN + lá chắn. **M5** `events/*`: 14 loại sự kiện đăng ký qua `registerEvent`, `parseEvent` (kẹp biên, bí danh khóa kiểu replay, cảnh báo khóa lạ), đóng góp cộng hợp thành rồi `commit()` một lần/bước, 11 preset, kết quả có chuỗi 10 s, ảnh chụp trước/sau, đỉnh, hồi phục, bảng so sánh 22 dòng. **M6** `app/LiveApp.ts` + `components/hanoiLive/*` + trang `/hanoi-live` (6 tab: Thành phố, Thông số, Kịch bản, AI & NN, Kết quả, Giám sát hẹp; bảng giám sát thời gian thực 7 nhóm bên phải).
- 2026-12-21: CEM tuner hội tụ (điểm trung bình +0,050 so với "off": calm_pm +0,039, rain_heavy +0,080, typhoon +0,048, storm_night +0,034; **J(off) và mọi con số này là theo mô hình tổng hợp, nhãn U**). Theta tốt nhất đã đặt làm `DEFAULT_THETA` (lưu ý `metroRain` ≈ −0,14: tuner chọn không khuyến khích metro khi mưa vì ga ngầm ngập). Hiệu chỉnh lại gió (§5.8). Đang chạy 1 vòng CEM bổ sung trên vật lý mới (`tools/out/tune_stdout3.log`).
- **Việc kế tiếp:** (1) đọc `tune_stdout3.log`, cập nhật `DEFAULT_THETA` nếu theta tốt hơn; (2) thu dữ liệu BC bằng `nn_job` (teacher + DAgger), huấn luyện, ghi `public/city/orchestrator_weights.json`, `nn_eval` trên seed/scale giữ ngoài (0,8 và 1,0) — **báo trung thực**: nếu NN không thắng "off" thì gắn nhãn thử nghiệm; (3) M7 chạy lại toàn bộ kiểm thử + ảnh chụp Playwright; (4) M8 báo cáo MD + HTML (sơ đồ mermaid bằng `mmdc`) + zip, gửi cả 3 tệp ở 100 %.
- **Push GitHub:** vẫn 403 (ứng dụng Claude GitHub chưa có quyền ghi vào `noname254014/simulation`). Tạo bundle mới: `git bundle create out.bundle 926c3e2..feat/hanoi-live-city`.
