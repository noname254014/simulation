# Hanoi Live City — Giới hạn hiện tại và lộ trình từ prototype đến hệ thống vận hành thật

> Phiên bản: 2026-12-22 · Nhánh `feat/hanoi-live-city` · Tài liệu đi kèm `docs/report/HANOI_LIVE_REPORT.{md,html}` (báo cáo chi tiết từng tệp) và `docs/HANDOFF_LIVE_CITY.md` (nhật ký phiên).
>
> **Quy ước trung thực.** Mọi số liệu về dự án đều lấy từ bằng chứng chạy thật trong `docs/report/evidence/`. Mọi số liệu về tài liệu khoa học lấy từ trang tóm tắt arXiv đã mở trong phiên này (cột "Xác minh" ở §4). Những chỗ là **đề xuất / ước lượng của tác giả** được ghi rõ và chưa được kiểm chứng.

---

## 0. Tóm tắt điều hành

**Dự án hiện là gì.** Một *động cơ thành phố sống* thuần TypeScript, xác định (deterministic), chạy được không cần giao diện: 880 công trình, 72 nút giao, 212 đoạn đường, 8 đèn tín hiệu, 1 tuyến metro; người đi bộ / xe máy / ô tô / metro (gravity + MNL + IDM), thời tiết, lũ 2D (LISFLOOD-FP, lưới 20 m), gió giật, độ bền công trình, cây đổ, rác cản cống, bùn và hư hại mặt đường; 14 loại sự kiện + 11 kịch bản mẫu; một mạng MLP 16→32→16→8 điều phối phía sau (qua một "lá chắn" tĩnh); cầu nối tới AI ngoài với đầu ra không tin cậy phải qua kiểm định + xác nhận của người dùng; bảng giám sát thời gian thực; báo cáo sinh tự động từ mã nguồn.

**Điểm mạnh có bằng chứng:** tái lập được (cùng seed → cùng kết quả), kiểm thử rộng (1770 pytest, các bộ test TS, parity Python↔TS NN 1,1·10⁻¹⁶, 10 kiểm tra giao diện đầu-cuối), vật lý nối với nhau thành chuỗi nhân quả (mưa/gió → lũ/ngã cây/hư hại → giao thông/metro/người) chứ không phải cảnh trưng bày.

**Giới hạn lớn nhất (chi tiết ở §2):**

| # | Giới hạn | Hệ quả |
|---|---|---|
| 1 | Thành phố và địa hình là **tổng hợp** (không phải Hà Nội thật) | Mọi con số "ngập 1,8 m", "640 nhà hư hại" **không** áp dụng được cho Hà Nội |
| 2 | Hằng số vật lý/hành vi đều ở trạng thái **chưa kiểm chứng** (nhãn U); chưa đối chiếu số liệu quan trắc | Chưa thể gọi là dự báo; chỉ là mô hình định tính có cấu trúc |
| 3 | NN điều phối **chưa chứng minh vượt** giáo viên heuristic (khác biệt nn−teacher nằm trong nhiễu) | "Mạng nơ-ron điều hành" hiện là cơ chế + hạ tầng huấn luyện, chưa phải lợi thế khoa học |
| 4 | Giao thông xe máy còn **chồng lấn** (≈ 860 cặp-bước / 900 s / 500 xe) | Cần mô hình ngang 2D đúng nghĩa cho giao thông hỗn hợp |
| 5 | Quy mô: vài nghìn tác tử, một luồng JS, không GPU compute | Cách "thành phố thật" (10⁶ tác tử) ≥ 2 bậc độ lớn |
| 6 | Cầu nối AI ngoài mới chỉ thử với upstream giả (mock) | Chưa biết chất lượng chỉ thị thực của LLM, chưa có bộ đánh giá |

**Khoảng trống nghiên cứu có thể biến thành lợi thế (§3, §5):** các mảnh ghép đã tồn tại rời rạc trong tài liệu khoa học (tác tử LLM đô thị, mô phỏng giao thông GPU, surrogate neural cho lũ, mô phỏng khả vi, suy luận Bayes cho hiệu chỉnh), nhưng trong phạm vi tìm kiếm của phiên này **không thấy** một hệ thống tích hợp *đa hiểm họa + giao thông hỗn hợp xe máy + bộ điều phối học có lá chắn an toàn + giao diện LLM không tin cậy có kiểm định* được **hiệu chỉnh và xác thực** trên một siêu đô thị Đông Nam Á. Đó là hướng định vị khả thi — nhưng "độc nhất vô nhị" chỉ có thể tuyên bố **sau** khi có bằng chứng xác thực (§6 pha P1) và một khảo sát tài liệu có hệ thống.

**Lộ trình đề xuất:** P0 củng cố (≈ 2 tháng) → P1 Hà Nội thật + hiệu chỉnh + xác thực (≈ 4 tháng) → P2 quy mô & điều phối thế hệ 2 (≈ 6 tháng) → P3 đa thành phố (≈ 12 tháng) → P4 nền tảng quốc tế (24–48 tháng). Thời lượng là **ước lượng của tác giả** cho nhóm 3–6 người.

---

## 1. Hiện trạng đo được

| Hạng mục | Số liệu (nguồn bằng chứng) |
|---|---|
| Mã nguồn động cơ | ≈ 8,1 nghìn dòng TypeScript (`frontend/web/src/lib/hanoiLive`), 88 mô-đun Python lõi (`simulation-core`) |
| Kiểm thử Python | 1770 test đạt, 70,7 s (`evidence/pytest_all.txt`) |
| Kiểm thử TS | env, storm, scn (12), ai (10), nn (8) — thoát 0; `tsc` ×2 và `vite build` thoát 0 |
| Parity NN Python↔TS | max \|ts − python\| = 1,11·10⁻¹⁶ (`evidence/nn_parity.txt`) |
| Giao diện đầu-cuối | 10/10 kiểm tra Playwright; 600 s mô phỏng bình thường trong 1,69 s (97 xe, 121 điểm giám sát) |
| Bão + mất điện qua UI | công suất điện 0; mưa 220 mm/h; gió 26 m/s (giật đỉnh 39,4); ngập tối đa 1,795 m; 3,17 km² ngập; 138 đoạn đường ngập; 640 nhà DS≥2; 1669 cây đổ; 768 cột đèn đổ; 74 biển quảng cáo rơi |
| Đánh giá NN (22 tập, 7 kịch bản giữ lại) | J trung bình: off −0,4071; teacher −0,3606 (thắng 20/22); nn −0,3481 (thắng 21/22). Chênh nn−teacher nằm trong nhiễu |
| Chồng lấn giao thông | ≈ 860 cặp-bước / 900 s, 500 xe (≈ 10⁻³ số xe-bước), ~87 % xe máy–xe máy |

---

## 2. Giới hạn chi tiết (và cách đo mức độ)

Thang mức độ: **K** = chặn việc gọi là "vận hành thật"; **C** = cần cho chất lượng khoa học; **N** = cải thiện.

### 2.1 Dữ liệu và xác thực

| ID | Giới hạn | Bằng chứng / chi tiết | Mức |
|---|---|---|---|
| L1 | Thành phố, DEM, tuyến metro đều tổng hợp | `CityBundle` sinh theo quy tắc; báo cáo §11 | K |
| L2 | Không có đối chiếu quan trắc | Chưa có back-test với sự kiện thật. Ví dụ để làm: bão Yagi 2024, sông Hồng tại Hà Nội đạt đỉnh **11,3 m** ngày 12/9/2024, mức cao nhất trong hai thập kỷ (VnExpress) — mô hình hiện **không có** điều kiện biên thủy văn sông Hồng, chỉ có lưu lượng tràn bờ hằng số `q_m3_s` | K |
| L3 | Hằng số chưa kiểm chứng | Ngưỡng hư hại, β, Vc cây đổ… được *hiệu chỉnh theo tính hợp lý* (ví dụ lần chỉnh gió: bão 30 m/s từng phá ≈ 96 % nhà → hạ ngưỡng để ≈ 59 % DS≥2 ở 27 m/s). Đó là chỉnh cho "trông hợp lý", **không** phải khớp dữ liệu | K |
| L4 | Cống thoát nước là bể chứa đồng nhất | `drainMmH = 40` mm/h/ô, 35 % ở khu xây dựng; không có mạng ống, hố ga, trạm bơm, không có mực nước hạ lưu | C |
| L5 | Không có độ bất định | Mỗi lần chạy là một quỹ đạo tất định cho một seed; UI chưa có tập hợp (ensemble), chưa có P10/P50/P90 | C |

### 2.2 Mô hình giao thông và hành vi

| ID | Giới hạn | Chi tiết | Mức |
|---|---|---|---|
| L6 | Xe máy chen/lách chưa đúng | IDM một làn + độ lệch ngang; đo được ≈ 860 cặp-bước chồng lấn ngang (> 0,15 m) và dọc (> 0,3 m), 87 % xe máy–xe máy, gần một nửa ở đầu/cuối tuyến (nút giao); không phải do sinh xe (loại xe < 20 s gần như không đổi). `traffic_smoke` chỉ khẳng định không NaN | C |
| L7 | Lưu lượng chưa hiệu chỉnh | Không có OD matrix, không có đếm xe, không so với đồ thị cơ bản (flow–density) | K |
| L8 | Hành vi người đơn giản | Gravity ($e^{-d/1200}$) + MNL + thời gian dừng mũ; không có chuỗi hoạt động theo hộ gia đình, nhân khẩu học, lịch làm việc, hành vi sơ tán có cơ sở lý thuyết | C |
| L9 | Metro tổng hợp | 1 tuyến, ga đóng/mở theo ngưỡng ngập 0,15/0,05 m; chưa có điện, tín hiệu, thông gió, bơm hầm | N |

### 2.3 Mạng nơ-ron điều phối

| ID | Giới hạn | Chi tiết | Mức |
|---|---|---|---|
| L10 | Không có lợi thế chứng minh hơn giáo viên | Học bắt chước từ teacher (CEM tối ưu 10 hệ số) + DAgger; kết quả nn ≈ teacher trong nhiễu; mục tiêu *J* tự định nghĩa (nhãn U) | C |
| L11 | Phạm vi đánh giá hẹp | 7 kịch bản, 2 thang, 22 tập; một thành phố; chưa kiểm tra ngoài phân phối (OOD) | C |
| L12 | Mô hình nhỏ, không có bộ nhớ/dự đoán | MLP phản hồi 16 đặc trưng; không nhìn trước (lookahead), không có mô hình thế giới | N |
| L13 | Lá chắn là tập luật tĩnh | An toàn đảm bảo bằng kẹp (clamp), không phải kiểm chứng hình thức theo đặc tả | N |

### 2.4 Cầu nối AI ngoài

| ID | Giới hạn | Chi tiết | Mức |
|---|---|---|---|
| L14 | Chưa thử với dịch vụ thật | Chỉ có upstream giả + `LocalHeuristicProvider` (không phải LLM) | C |
| L15 | Chưa có bộ đánh giá chất lượng chỉ thị | Không có đo "chỉ thị LLM → ΔJ" trên kịch bản phát lại | C |
| L16 | Rủi ro tiêm lệnh gián tiếp | Dữ liệu thành phố/tin tức đưa vào prompt có thể mang lệnh ẩn (Greshake et al., arXiv:2302.12173). Hiện giảm thiểu bằng: tách `<city_data>`/`<user_request>`, kiểm định lược đồ + kẹp giá trị, xác nhận của người, lá chắn; **chưa** có thử nghiệm đối kháng | C |
| L17 | Khóa API trong trình duyệt | Chế độ trực tiếp để lộ khóa; có proxy `scripts/ai-proxy.mjs` nhưng chưa có xác thực người dùng/hạn mức theo tenant | C |

### 2.5 Quy mô, kiến trúc, vận hành

| ID | Giới hạn | Chi tiết | Mức |
|---|---|---|---|
| L18 | Quy mô tác tử | Mặc định 3500 người; một luồng JS; không dùng GPU để tính | K |
| L19 | Chỉ chạy phía trình duyệt/CLI | Không có máy chủ mô phỏng, không lưu trữ bền vững, không đa người dùng, không xác thực | K |
| L20 | Không có CI trong kho | Kiểm thử chạy bằng script cục bộ (`collect_evidence.sh`); chưa có pipeline tự động | C |
| L21 | Hình học 3D là thủ tục | Công trình dựng theo mẫu (instanced), không phải mô hình 1:1; chưa có LOD/xếp ô (tiling) | N |
| L22 | Dữ liệu/giấy phép | Chưa có ma trận giấy phép (OSM ODbL, DEM, tải thành phố), chưa có chính sách bảo mật dữ liệu | K (khi dùng dữ liệu thật) |
| L23 | Kiểm thử trình duyệt hẹp | 10 kiểm tra trên Chromium headless, không có GPU thật; chưa kiểm hồi quy ảnh | N |

---

## 3. Khoảng trống nghiên cứu và định vị

Bảng dưới liệt kê *năng lực* và tài liệu đã được xác minh cho từng năng lực. "Trong dự án" = đã có (mức prototype).

| Năng lực | Tài liệu đại diện (đã xác minh) | Trong dự án | Khoảng cách |
|---|---|---|---|
| Tác tử LLM quy mô đô thị | AgentSociety; OpenCity | Cầu nối LLM ở mức chỉ thị điều phối, **không** để LLM điều khiển từng tác tử | Chưa có tầng quyết định hành vi bằng LLM (có thể tránh để giữ tất định) |
| Giao thông vi mô GPU | 2406.10661; LPSim | IDM CPU, ≈ 10² xe | 4–5 bậc độ lớn |
| Surrogate neural cho lũ | CLDNet; GINO–LISFLOOD-FP | Có solver LISFLOOD-FP **chính xác loại này** → dữ liệu huấn luyện tự sinh được | Chưa huấn luyện surrogate |
| Mô phỏng khả vi | GradABM; Large Population Models; AegirJAX | Không khả vi | Hiệu chỉnh bằng gradient chưa khả thi |
| Hiệu chỉnh Bayes/SBI | 2206.07570; SNPE-TTT | CEM cho 10 hệ số teacher | Chưa có hậu nghiệm, chưa có dữ liệu thật |
| Điều khiển học có an toàn | Shielding; DAgger | Có cả hai ở dạng đơn giản | Chưa có đặc tả hình thức |
| Chính sách chung cho nhiều nút | CityLight | MLP toàn cục 8 điều khiển | Chưa phân tán theo quận/nút |
| An ninh tích hợp LLM | Greshake et al. | Kiểm định + xác nhận | Chưa đo đối kháng |
| Đa hiểm họa nối tác tử | *(không thấy trong phạm vi tìm kiếm)* | **Có** — gió/lũ/rác/cây/công trình nối với giao thông, metro, người | Cần xác thực |
| Giao thông hỗn hợp xe máy | *(chưa tìm được nguồn arXiv phù hợp; có tài liệu TRID "Modelling of motorcycle movements in mixed traffic conditions", chưa mở)* | Có xe máy 62 % sở hữu, chưa đúng ngang | Cần mô hình ngang |

**Luận điểm định vị (đề xuất):** *một bản sao số đa hiểm họa, tất định và tái lập, cho siêu đô thị xe máy, trong đó bộ điều phối học nằm sau một lá chắn an toàn và mọi chỉ thị từ LLM đều là đầu vào không tin cậy được kiểm định; có bộ bằng chứng tự sinh và quy trình xác thực mở.* Từng thành phần đã có tiền lệ; **tính mới nằm ở tích hợp + xác thực + giao thức đánh giá**. Cần một khảo sát tài liệu có hệ thống (PRISMA-lite) trước khi tuyên bố tính mới trong bài báo.

---

## 4. Tài liệu khoa học đã đối chiếu

"Xác minh": **Đ** = đã mở trang tóm tắt arXiv trong phiên này và trích số liệu từ đó. **T** = chỉ thấy tiêu đề trong kết quả tìm kiếm.

| Nhóm | Bài | ID | Số liệu/kết luận đã trích | Xác minh | Dùng cho |
|---|---|---|---|---|---|
| Tác tử LLM | AgentSociety: Large-Scale Simulation of LLM-Driven Generative Agents… (Piao, Yan, Zhang et al.) | [2502.08691](https://arxiv.org/abs/2502.08691) | > 10 000 tác tử, ≈ 5 triệu tương tác, 5 vấn đề xã hội | Đ | R5 |
| Tác tử LLM | OpenCity: A Scalable Platform to Simulate Urban Activities with Massive LLM Agents (Yan, Zeng, Zheng et al.) | [2410.21286](https://arxiv.org/abs/2410.21286) | Nhanh hơn 600 lần mỗi tác tử, giảm 70 % yêu cầu LLM và 50 % token; 10 000 tác tử/ngày ≈ 1 giờ trên phần cứng thường ("group-and-distill") | Đ | R5 |
| Tác tử LLM | Large Language Models as Urban Residents: An LLM Agent Framework for Personal Mobility Generation (Wang, Jiang, Yang et al.) | [2402.14744](https://arxiv.org/abs/2402.14744) | Sinh di chuyển cá nhân bằng LLM, tự nhất quán + truy hồi để giải thích | Đ | R5 |
| Mô phỏng quần thể khả vi | Large Population Models (Chopra) | [2507.09901](https://arxiv.org/abs/2507.09901) | Tuyên bố chạy "hàng triệu tác tử" cùng lúc; cài đặt trong AgentTorch | Đ | R7 |
| Mô phỏng quần thể khả vi | Differentiable Agent-based Epidemiology (GradABM; Chopra, Rodríguez, Subramanian et al.) | [2207.09714](https://arxiv.org/abs/2207.09714) | Mô phỏng khả vi; hàng triệu tác tử trong vài giây trên phần cứng thường; hiệu chỉnh bằng gradient | Đ | R7 |
| Giao thông GPU | A GPU-accelerated Large-scale Simulator for Transportation System Optimization Benchmarking (Zhang, Ao, Yan et al.) | [2406.10661](https://arxiv.org/abs/2406.10661) | 84,09 Hz; nhanh hơn CityFlow 88,92 lần ở kịch bản 2 464 950 xe | Đ | R8 |
| Giao thông GPU | Large Scale Multi-GPU Based Parallel Traffic Simulation… (LPSim; Jiang, Sengupta, Demmel et al.) | [2406.08496](https://arxiv.org/abs/2406.08496) | 2,82 triệu chuyến / 6,28 phút (1 GPU); 9,01 triệu chuyến / 21,16 phút (2 GPU); ≈ 113× so với CPU trên 2 A100 | Đ | R8 |
| Giao thông RL | CityFlow (Zhang, Feng, Liu et al.) | [1905.05217](https://arxiv.org/abs/1905.05217) | > 20× SUMO; ≈ 25× với 8 luồng trên lưới 30×30, ≈ 72 bước/s | Đ | R6, R8 |
| Tín hiệu RL | CityLight (Zeng, Yu, Yang et al.) | [2406.02126](https://arxiv.org/abs/2406.02126) | 5 bộ dữ liệu 97–13 952 nút giao; +11,68 % lưu lượng thông qua, +22,59 % khả năng tổng quát hóa | Đ | R6 |
| Surrogate lũ | Toward AI-Driven Digital Twins for Metropolitan Floods: CLDNet (Si, Qiu, Sallam et al.) | [2605.13761](https://arxiv.org/abs/2605.13761) | Dự báo 96 giờ toàn lưu vực ≈ 29 s, ≈ 115× nhanh hơn solver GPU (≈ 55 phút); lưu vực Des Plaines | Đ | R3 |
| Surrogate lũ | A Geometry-Informed Neural Operator surrogate of LISFLOOD-FP… Forlì, Italy (Garofalo, Limardo, Bodojra et al.) | [2611.03381](https://arxiv.org/abs/2611.03381) | Huấn luyện 216 mô phỏng, kiểm thử 38 sự kiện chưa thấy; CSI 0,934 (ngưỡng 0,05 m), RMSE độ sâu 0,008 m; 72 giờ trong 1,7 s so với 55 s; 50 thành viên ensemble 6,2 s so với ≈ 46 phút (1 GPU A10G) | Đ | R3, R9 |
| Thủy lực khả vi | A solver-in-the-loop framework for end-to-end differentiable coastal hydrodynamics (Cardoso-Bihlo, Bihlo) | [2604.07129](https://arxiv.org/abs/2604.07129) | AegirJAX: solver khả vi hoàn toàn; hiệu chỉnh số hạng bằng mạng nơ-ron, bài toán nghịch từ cảm biến | Đ | R7 |
| Hiệu chỉnh | Calibrating Agent-based Models to Microdata with Graph Neural Networks (Dyer, Cannon, Farmer et al.) | [2206.07570](https://arxiv.org/abs/2206.07570) | GNN thời gian học hậu nghiệm tham số trực tiếp từ vi dữ liệu thay vì thống kê tóm tắt | Đ | R2 |
| Hiệu chỉnh | Adapting Neural Posterior Estimators for SBI in Agent-Based Models (Zhang, Li, Tang) | [2601.07413](https://arxiv.org/abs/2601.07413) | SNPE-TTT: thích nghi bộ ước lượng hậu nghiệm với ngân sách mô phỏng nhỏ; **không** chiến lược nào luôn cải thiện độ chính xác hậu nghiệm | Đ | R2 |
| An toàn | Safe Reinforcement Learning via Shielding (Alshiekh, Bloem, Ehlers et al.) | [1708.08611](https://arxiv.org/abs/1708.08611) | Tổng hợp "lá chắn" từ đặc tả logic thời gian; cung cấp hoặc ghi đè hành động | Đ | R6 |
| Học bắt chước | A Reduction of Imitation Learning and Structured Prediction to No-Regret Online Learning (DAgger; Ross, Gordon, Bagnell) | [1011.0686](https://arxiv.org/abs/1011.0686) | Phương pháp lặp huấn luyện chính sách tất định, khung no-regret | Đ | R6 |
| An ninh LLM | Not what you've signed up for… Indirect Prompt Injection (Greshake, Abdelnabi, Mishra et al.) | [2302.12173](https://arxiv.org/abs/2302.12173) | Lệnh ẩn trong dữ liệu truy xuất điều khiển được ứng dụng tích hợp LLM; phòng thủ hiện thiếu | Đ | R10 |
| Đọc thêm | CityBench: Evaluating the Capabilities of LLMs for Urban Tasks | [2406.13945](https://arxiv.org/abs/2406.13945) | — | T | R5 |
| Đọc thêm | Large Language Model Powered Intelligent Urban Agents | [2507.00914](https://arxiv.org/abs/2507.00914) | — | T | R5 |

**Nguồn không phải arXiv (đã mở):**

| Nguồn | Điều rút ra |
|---|---|
| [VnExpress — Red River water levels begin to fall after reaching peak](https://e.vnexpress.net/news/news/environment/red-river-water-levels-begin-to-fall-after-reaching-peak-4791957.html) | Đỉnh 11,3 m tại Hà Nội, khoảng 3 giờ sáng 12/9/2024; trận lũ nghiêm trọng nhất hai thập kỷ. Trang không nêu trạm đo cụ thể → khi làm back-test phải lấy chuỗi từ cơ quan thủy văn |
| [Fathom — FABDEM](https://www.fathom.global/?p=17108) | FABDEM loại sai số chiều cao nhà và rừng khỏi Copernicus GLO-30, lưới 1 cung giây (≈ 30 m), phủ 60°S–80°N; sai số tuyệt đối trung bình đô thị 1,61 → 1,12 m. **Giấy phép chưa nêu** trên trang → phải kiểm tra trước khi dùng thương mại |
| [Copernicus GLO-30 DEM](https://catalog.data.gov/dataset/copernicus-glo-30-digital-elevation-model) | Nguồn DEM toàn cầu 30 m thay thế |

---

## 5. Đề xuất nghiên cứu và kỹ thuật

Mỗi mục: **vấn đề → ý tưởng → phương pháp → tiêu chí chấp nhận (mục tiêu đề xuất, chưa kiểm chứng)**.

### R1. Hà Nội thật, quy trình dữ liệu tái lập

* **Vấn đề:** L1, L22.
* **Ý tưởng:** biến lược đồ `CityBundle` thành một *đường ống dữ liệu có băm nội dung*: nguồn → làm sạch → bundle → băm → ghi nguồn gốc (provenance) vào báo cáo.
* **Phương pháp:** (1) tòa nhà và đường từ OpenStreetMap/Overture; (2) địa hình từ FABDEM hoặc GLO-30, ép thủy văn (hydro-enforcement) quanh đường, kênh, hồ; (3) metro từ dữ liệu tuyến thật; (4) mỗi bước lưu siêu dữ liệu giấy phép; (5) kiểm tra khối lượng, độ phủ, hình học hợp lệ.
* **Chấp nhận:** một lệnh dựng bundle Hà Nội; hai lần chạy cho cùng băm; ma trận giấy phép đầy đủ; bundle vượt toàn bộ kiểm thử hiện có.

### R2. Hiệu chỉnh và xác thực khoa học

* **Vấn đề:** L2, L3, L7.
* **Ý tưởng:** tách ba tầng bằng chứng: *xác minh* (mã đúng phương trình), *hiệu chỉnh* (khớp tham số), *xác thực* (kiểm trên sự kiện **không** dùng để hiệu chỉnh).
* **Phương pháp:**
  Suy luận hậu nghiệm cho tham số $\theta$ (ngưỡng hư hại, Manning, hệ số cống, độ nhạy mô hình lựa chọn):
  $$p(\theta\mid x_{\text{obs}})\propto p(x_{\text{obs}}\mid\theta)\,p(\theta),\qquad \phi^\*=\arg\min_\phi\ \mathbb{E}_{\theta,x}\big[-\log q_\phi(\theta\mid x)\big]$$
  (NPE; dùng GNN trên vi dữ liệu khi có — 2206.07570; thích nghi bằng ít mô phỏng khi chuyển thành phố — 2601.07413, lưu ý bài báo cho thấy không chiến lược nào luôn tốt hơn). Chỉ số lũ: $\mathrm{CSI}=\frac{TP}{TP+FP+FN}$ và RMSE độ sâu tại điểm vết lũ; giao thông: đồ thị cơ bản, thời gian hành trình, đếm xe; hư hại: tỉ lệ theo cấp.
  Back-test bắt buộc: bão Yagi 2024 (cần điều kiện biên sông Hồng — mô hình hiện chưa có, xem L2).
* **Chấp nhận (đề xuất):** báo cáo xác thực công khai gồm chỉ số, khoảng bất định, và các trường hợp **thất bại**; không điều chỉnh tay sau khi xem dữ liệu kiểm.

### R3. Surrogate neural cho lũ (dùng chính solver của dự án để sinh dữ liệu)

* **Vấn đề:** L5, thời gian ensemble.
* **Ý tưởng:** huấn luyện toán tử neural thay LISFLOOD-FP cho cùng DEM. Tiền lệ trực tiếp: GINO–LISFLOOD-FP huấn luyện 216 mô phỏng, CSI 0,934, 72 giờ trong 1,7 s so với 55 s (2611.03381); CLDNet ≈ 115× nhanh hơn solver GPU (2605.13761). Chú ý: các con số này là **so với solver của chính họ**, không phải so với quan trắc.
* **Phương pháp:** Latin hypercube trên (mưa, đỉnh sông, cống, độ nhám) → sinh ≈ 10²–10³ mô phỏng → huấn luyện → kiểm tra theo kịch bản ngoài phân phối → dùng làm *mô hình nội suy nhanh* cho điều phối nhìn trước (R6) và ensemble (R9).
* **Chấp nhận (đề xuất):** CSI ≥ 0,9 so với solver trên tập kiểm; tăng tốc ≥ 30×; đường chuyển về solver khi sai số ước lượng vượt ngưỡng.

### R4. Giao thông hỗn hợp xe máy đúng nghĩa

* **Vấn đề:** L6, L7.
* **Ý tưởng:** thay IDM-một-làn bằng mô hình hai chiều: tiến theo IDM trong "hành lang" + lực ngang kiểu social-force/gap-filling để xe máy lách vào khe trống, kèm kiểm tra va chạm chặt.
* **Phương pháp:** trạng thái $(s,\ell,v,\dot\ell)$; gia tốc dọc $a=a_{\max}\big[1-(v/v_0)^\delta-(s^\*(v,\Delta v)/g_{\text{eff}})^2\big]$ với khoảng trống hiệu dụng $g_{\text{eff}}$ tính theo cả khoảng cách ngang; lực ngang đẩy xe ra khỏi hông xe lân cận và hút về khe rộng nhất. Hiệu chỉnh bằng đếm xe thật và đồ thị cơ bản (R2).
* **Chấp nhận:** số cặp-bước chồng lấn < 10⁻⁵ số xe-bước (hiện ≈ 10⁻³); đồ thị cơ bản khớp dữ liệu quan sát trong sai số định trước.

### R5. Hành vi người: chuỗi hoạt động + LLM ở tầng quyết định hiếm

* **Vấn đề:** L8.
* **Ý tưởng:** giữ lõi tất định (chuỗi hoạt động theo hộ, từ điều tra giao thông) và dùng LLM *chỉ cho quyết định hiếm* (sơ tán, trú ẩn, đổi phương thức khi mưa), với bộ nhớ đệm chính sách theo nhóm tương đồng để không làm mất tái lập — đúng tinh thần "group-and-distill" (OpenCity, 70 % ít yêu cầu LLM hơn) nhưng *đóng băng đầu ra vào tệp phát lại*.
* **Phương pháp:** quần thể tổng hợp bằng IPF/IPU từ tổng điều tra; mô hình lý thuyết động cơ bảo vệ cho sơ tán; LLM chỉ gọi lúc ngoại lệ, đầu ra cache theo băm của (hồ sơ, tình huống).
* **Chấp nhận:** cùng seed + cache → cùng kết quả; số lần gọi LLM/giờ mô phỏng ≤ ngân sách; đánh giá hành vi sơ tán so với khảo sát thực.

### R6. Điều phối thế hệ 2: nhìn trước + lá chắn có đặc tả

* **Vấn đề:** L10–L13.
* **Ý tưởng:** từ hồi quy phản hồi (MLP bắt chước) sang *điều khiển dự đoán mô hình* trên surrogate nhanh (R3), có lá chắn sinh từ đặc tả:
  $$u_t^\* = \arg\max_{u_{t:t+H}\in\mathcal{S}(s_t)} \ \mathbb{E}_{\xi\sim q}\Big[\sum_{k=0}^{H-1}\gamma^k\,J(s_{t+k},u_{t+k})\Big]$$
  với $\mathcal{S}(s)$ là tập hành động an toàn do lá chắn trả về (Alshiekh et al., 1708.08611) và $q$ là phân phối ensemble. MLP hiện tại trở thành *khởi tạo/chính sách nhanh*; DAgger (1011.0686) tiếp tục dùng để chưng cất MPC vào mạng nhỏ.
  Chính sách theo quận/nút dùng bộ mã hóa láng giềng kiểu CityLight (2406.02126) để chuyển giao giữa thành phố.
* **Giao thức đánh giá (bắt buộc để tránh tự lừa):** ≥ 30 seed giữ lại, so cặp có khoảng tin cậy, ≥ 3 kịch bản OOD, báo cáo cả kịch bản **thua**; hiện tại nn−teacher chưa phân biệt được khỏi nhiễu.
* **Chấp nhận:** ΔJ(nn−teacher) > 0 có ý nghĩa thống kê (khoảng tin cậy 95 % không chứa 0) trên OOD; vi phạm lá chắn = 0 trong mọi lần chạy.

### R7. Lõi khả vi cho hiệu chỉnh bằng gradient

* **Ý tưởng:** chuyển các nhân tính nóng (IDM, sóng nông, hàm hư hại) sang JAX/PyTorch khả vi để hiệu chỉnh bằng gradient và huấn luyện bộ điều phối trực tiếp qua mô phỏng. Tiền lệ: GradABM (2207.09714), Large Population Models (2507.09901), AegirJAX (2604.07129) cho khung "solver-in-the-loop".
* **Phương pháp:** giữ TypeScript làm *động cơ tham chiếu* (tất định, đã kiểm); viết bản khả vi và kiểm tra parity số học như đã làm với NN (hiện 1,1·10⁻¹⁶).
* **Chấp nhận:** parity ≤ 10⁻⁶ tương đối trên tập quỹ đạo vàng; gradient khớp sai phân hữu hạn.

### R8. Quy mô và hiệu năng

* **Vấn đề:** L18, L19.
* **Ý tưởng:** tách *động cơ mô phỏng* khỏi *trình xem*: máy chủ mô phỏng (Rust/C++ hoặc WebGPU compute) + giao thức phát lại hiện có làm hợp đồng dữ liệu; trình duyệt chỉ vẽ.
* **Tiền lệ về độ lớn:** 2 464 950 xe ở 84 Hz trên GPU (2406.10661); 9,01 triệu chuyến trong 21 phút trên 2 GPU (LPSim 2406.08496).
* **Phương pháp:** cấu trúc SoA/ECS, phân miền không gian theo ô, trao đổi biên theo bước; lưới lũ tách riêng theo mảng GPU.
* **Chấp nhận (đề xuất):** 10⁵ tác tử ở ≥ 1× thời gian thực trên 1 GPU phổ thông; tái lập bit-bit giữa CPU và GPU cho cùng seed **hoặc** sai khác được định lượng.

### R9. Bất định và hỗ trợ quyết định

* **Ý tưởng:** ensemble mặc định; mọi bản đồ rủi ro hiển thị P10/P50/P90 và xác suất ngập; dùng surrogate (R3) để chạy 50 thành viên trong vài giây (GINO: 6,2 s so với ≈ 46 phút).
* **Đồng hóa dữ liệu** khi có cảm biến (mực nước, camera, GPS):
  $$x^a=x^f+K\,(y-Hx^f),\quad K=P^fH^\top\big(HP^fH^\top+R\big)^{-1}.$$
* **Chấp nhận:** khoảng tin cậy hiệu chuẩn tốt (độ phủ danh nghĩa ≈ thực tế) trong back-test.

### R10. An toàn LLM và quản trị chỉ thị

* **Vấn đề:** L14–L17.
* **Ý tưởng:** coi *chỉ thị* là hợp đồng hình thức: lược đồ phiên bản, chữ ký, nhật ký kiểm toán, phát lại được. Thêm thử nghiệm đối kháng (tiêm lệnh qua dữ liệu thành phố/tin tức giả) theo lớp tấn công của Greshake et al. (2302.12173).
* **Phương pháp:** bộ đánh giá ngoại tuyến "chỉ thị → ΔJ" trên kịch bản phát lại; so sánh nhiều nhà cung cấp; thống kê tỉ lệ bị từ chối/kẹp; proxy có xác thực + hạn mức theo tenant; không bao giờ để khóa API ở trình duyệt trong chế độ sản xuất.
* **Chấp nhận:** 0 chỉ thị vượt khỏi lá chắn trong bộ thử đối kháng ≥ 200 mẫu; báo cáo tỉ lệ "chỉ thị hữu ích" so với baseline cục bộ.

### R11. Kiến trúc vận hành

* **Vấn đề:** L19, L20.
* **Đề xuất:** dịch vụ hóa tối thiểu — `sim-core` (động cơ), `data` (bundle + băm), `orchestrator` (NN/MPC + lá chắn), `ai-gateway` (proxy), `api` (phiên, kịch bản, phát lại), `viewer`. Lưu phiên dạng *nhật ký sự kiện* (đã gần có qua định dạng phát lại). Quan sát được bằng OpenTelemetry. Registry mô hình có lược đồ phiên bản (`hanoi-orchestrator-weights/1` đã có).
* **CI bắt buộc:** `tsc` ×2, build, các bộ test TS, pytest, parity NN, bài kiểm tra UI headless, kiểm tra băm bundle, kiểm tra hồi quy chỉ số (không được tụt J, không tăng vi phạm lá chắn).
* **Chấp nhận:** mọi PR chạy đủ pipeline; báo cáo bằng chứng sinh tự động từ CI; SLO độ trễ bước mô phỏng được đo.

### R12. Đa thành phố / quốc tế

* **Ý tưởng:** *gói địa phương* (locale pack) cho từng thành phố: khí hậu, bộ hiểm họa, quy chuẩn xây dựng (đường cong hư hại), hành vi giao thông, ngôn ngữ UI, quy định dữ liệu. Lõi không đổi.
* **Học liên đô thị:** chia sẻ **trọng số/hậu nghiệm** thay vì dữ liệu thô (dữ liệu từng thành phố ở lại nơi sinh ra); ví dụ trung bình có trọng số $w^{t+1}=\sum_c \frac{n_c}{n}\,w_c^{t+1}$ (FedAvg) kết hợp hiệu chỉnh nhanh bằng SNPE-TTT (2601.07413) cho thành phố mới.
* **Quản trị:** ma trận giấy phép dữ liệu, đánh giá đạo đức/tác động, mô hình đa-tenant, công bố bộ benchmark mở.
* **Chấp nhận:** thêm thành phố thứ 2 mà **không** sửa lõi; thời gian từ dữ liệu thô đến báo cáo xác thực đo được và giảm theo mỗi thành phố.

---

## 6. Lộ trình theo pha

Thời lượng và nhân lực là **ước lượng của tác giả**, không phải dữ liệu đo.

| Pha | Thời lượng | Nội dung chính | Cổng thoát (phải đạt mới sang pha sau) |
|---|---|---|---|
| **P0 Củng cố** | ≈ 2 tháng | Sửa chồng lấn xe máy (R4 bản nhẹ); dựng CI (R11); bộ test hồi quy chỉ số; giao thức đánh giá NN ≥ 30 seed (R6) | CI xanh; chồng lấn < 10⁻⁴; có số liệu nn vs teacher với khoảng tin cậy |
| **P1 Hà Nội thật + xác thực** | ≈ 4 tháng | Bundle Hà Nội (R1); điều kiện biên sông Hồng; back-test Yagi 2024; hiệu chỉnh hậu nghiệm (R2); mô hình xe máy 2D (R4) | Báo cáo xác thực công khai: CSI/RMSE lũ, đồ thị cơ bản giao thông, kèm các trường hợp thất bại |
| **P2 Quy mô + điều phối thế hệ 2** | ≈ 6 tháng | Surrogate lũ (R3); ensemble + bất định (R9); MPC + lá chắn có đặc tả (R6); máy chủ mô phỏng, GPU (R8); bộ thử đối kháng LLM (R10) | 10⁵ tác tử ≥ 1× thời gian thực; ΔJ(nn−teacher) có ý nghĩa; 0 vi phạm lá chắn |
| **P3 Đa thành phố** | ≈ 12 tháng | Lõi khả vi (R7); locale pack; thêm 2 thành phố; hiệu chỉnh liên đô thị (R12); hành vi LLM có cache (R5) | Thành phố thứ 2 thêm mà không sửa lõi; báo cáo xác thực cho cả 3 |
| **P4 Nền tảng quốc tế** | 24–48 tháng | Đa tenant, API công khai, chuẩn mở (OGC, CityGML), quản trị dữ liệu, đối tác | Do đối tác/chính sách quyết định; ngoài phạm vi kỹ thuật thuần |

**Vai trò tối thiểu:** (1) kỹ sư mô phỏng/HPC; (2) nhà thủy văn/thủy lực; (3) nhà giao thông; (4) ML/RL; (5) kỹ sư dữ liệu/nền tảng; (6) một người phụ trách xác thực & đạo đức dữ liệu.

---

## 7. Hướng công bố (bài báo có thể có)

1. **Điều phối học có lá chắn cho bản sao số đa hiểm họa** — đóng góp: giao thức đánh giá chặt (OOD, cặp, trường hợp thua) + so MLP bắt chước, MPC trên surrogate, và baseline heuristic.
2. **Surrogate neural cho LISFLOOD-FP trong vòng lặp với tác tử** — đo ảnh hưởng của sai số surrogate lên chỉ số giao thông/tác tử (điều mà các bài surrogate lũ hiện thấy ở trên không đo).
3. **Giao thức bằng chứng tái lập**: báo cáo tự sinh từ mã + bằng chứng chạy + băm dữ liệu; benchmark mở cho mô phỏng đô thị đa hiểm họa.
4. **Giao thông xe máy hai chiều có kiểm tra va chạm chặt**, hiệu chỉnh trên dữ liệu Hà Nội.

---

## 8. Rủi ro và cách giảm

| Rủi ro | Tác động | Cách giảm |
|---|---|---|
| Dữ liệu thật không mở hoặc giấy phép hạn chế (ví dụ FABDEM cần liên hệ cấp phép) | Chặn P1 | Bắt đầu với GLO-30 + OSM; ghi ma trận giấy phép từ ngày đầu |
| Mô hình khớp kém quan trắc | Phá luận điểm "vận hành thật" | Công bố trung thực; chuyển hướng sang mô hình định tính + khoảng bất định lớn |
| LLM thay đổi/đứt dịch vụ, chi phí | Chặn chế độ nâng cao | Nhà cung cấp trừu tượng (đã có), cache chỉ thị, baseline cục bộ |
| Tuyên bố quá mức ("dự báo", "độc nhất") | Mất uy tín khoa học/pháp lý | Chỉ dùng ngôn ngữ "kịch bản", "ước lượng"; tuyên bố tính mới sau khảo sát có hệ thống |
| Lệch tái lập giữa CPU/GPU | Mất khả năng kiểm tra | Giữ bản tham chiếu CPU; định lượng sai khác; kiểm parity trong CI |
| Rủi ro tiêm lệnh gián tiếp | Chỉ thị độc hại tới điều phối | Lá chắn + xác nhận người + bộ thử đối kháng (R10) |

---

## 9. "Vận hành thật" nghĩa là gì — danh sách kiểm

| Tiêu chí | Hiện tại | Mục tiêu |
|---|---|---|
| Dữ liệu thật, có băm và giấy phép | Không (tổng hợp) | R1 hoàn tất |
| Xác thực với sự kiện chưa dùng để hiệu chỉnh | Không | R2: báo cáo xác thực công khai |
| Bất định định lượng | Không | R9: P10/P50/P90, độ phủ được hiệu chuẩn |
| Điều phối chứng minh được lợi ích | Chưa (nn ≈ teacher) | R6: ΔJ có ý nghĩa trên OOD |
| An toàn hình thức, 0 vi phạm | Kẹp tĩnh | Lá chắn từ đặc tả |
| Giao diện LLM có thử đối kháng | Chưa | R10 |
| Quy mô | ≈ 10³ tác tử | ≥ 10⁵ (P2), 10⁶ (P3) |
| Dịch vụ, CI, quan sát được, đa người dùng | Không | R11 |
| Mở rộng thành phố khác không sửa lõi | Chưa thử | R12 |

---

## 10. Việc nên làm ngay (tuần tới)

1. Sửa chồng lấn xe máy ở nút giao (hộp giao lộ + kiểm tra hông trong IDM); thêm khẳng định trong `traffic_smoke` (ngưỡng chồng lấn).
2. Dựng GitHub Actions chạy: `tsc`, `vite build`, các test TS, pytest, parity NN, UI smoke.
3. Mở rộng đánh giá NN: ≥ 30 seed, so cặp, 3 kịch bản OOD mới (lũ sông, mất điện kéo dài, sự cố metro).
4. Thêm điều kiện biên thủy văn (chuỗi $Q(t)$) cho sông và nhập thử chuỗi Yagi từ nguồn thủy văn chính thức.
5. Viết đặc tả chỉ thị AI thành lược đồ phiên bản + bộ thử đối kháng đầu tiên (50 mẫu).
6. Khảo sát tài liệu có hệ thống về giao thông hỗn hợp xe máy và đa hiểm họa trước khi tuyên bố tính mới.

---

## 11. Tài liệu tham khảo

arXiv (đã xác minh trang tóm tắt): 2502.08691, 2410.21286, 2402.14744, 2507.09901, 2207.09714, 2406.10661, 2406.08496, 1905.05217, 2406.02126, 2605.13761, 2611.03381, 2604.07129, 2206.07570, 2601.07413, 1708.08611, 1011.0686, 2302.12173. Tiêu đề chưa mở trang tóm tắt: 2406.13945, 2507.00914.

Nguồn khác: VnExpress (đỉnh sông Hồng 12/9/2024); Fathom (FABDEM); Copernicus GLO-30 (catalog.data.gov); TRID "Modelling of motorcycle movements in mixed traffic conditions" (chưa mở).
