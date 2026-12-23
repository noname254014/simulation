# 02 — MATH & PHYSICS · Hanoi City OS

## 0. Document control

| Trường | Giá trị |
|---|---|
| doc_id | DOC-02 |
| file | 02_MATH_AND_PHYSICS.md |
| version | 1.1.0 |
| status | Draft-for-approval (người duyệt: R-HUM = Hiếu) |
| date | 2026-12-05 |
| depends_on | 14_DECISIONS_AND_ASSUMPTIONS (ADR-001…052, ASM, EV, RISK) · 01_SYSTEM_ARCHITECTURE (§3, §10) |
| contract_version | CV-1 |
| owner_role | R-SIM |
| audience | R-SIM, R-DATA, R-QA, R-AI (và R-REV khi rà soát công thức) |
| reads_next | 20_SECTOR_PACKS → 03_TECHNICAL_SPECS |

**Cách đọc (dành cho AI agent).** Tài liệu này là **đặc tả toán/vật lý quy phạm**: mã nguồn **PHẢI** khớp công thức, đơn vị, miền hợp lệ và dung sai ở đây; mọi sai khác ⇒ change request theo [12]. Không có mã triển khai (ADR-027) — chỉ công thức, giả mã, bảng và ví dụ số. Mỗi mô hình có: phạm vi (Tier/Phase/module), phương trình, ký hiệu–đơn vị, tham số (tham chiếu `DAT-PRM-*` ở [08]), phương pháp số + điều kiện ổn định, **miền hợp lệ**, ví dụ tính, và test đối chứng (`TST-*` ở [09]).

**Nhãn kiểm chứng (cột “Công thức” và “Số ví dụ” ở §17.2, và rải rác):** **C** = đã tính lại bằng script độc lập (ví dụ số trong tài liệu là đầu ra script); **W** = đã tra cứu online (kèm mã EV hoặc nguồn); **T** = kiến thức giáo trình/bài báo kinh điển, *chưa* đối chiếu lại trong dự án này; **U** = UNVERIFIED — **cấm** dùng trong mã sản xuất trước khi kiểm chứng. Quy tắc: công thức nhãn **T** được dùng, nhưng phải có test đối chứng (nghiệm giải tích/ca kinh điển) trước khi merge; nhãn **U** chỉ được dùng làm giá trị khởi điểm có cờ trong cấu hình.

**Bản đồ đọc theo việc cần làm.** Đọc đúng mục cần dùng, không đọc tuần tự toàn bộ; §1 và §2 luôn đọc trước.

| Việc cần làm | Đọc theo thứ tự | Ghi chú |
|---|---|---|
| Hiểu ký hiệu, đơn vị, quy ước số | §1 | đơn vị nội bộ khớp [01 §1.4] |
| Hiểu vòng lặp mô phỏng, tách toán tử, đa nhịp, thang rollback, nhân quả | §2, rồi §13.1 | thứ tự cập nhật và quy tắc nhìn thấy dữ liệu nằm ở [01 §3.3] |
| Cài giao thông: CTM, nút giao, IDM, nhu cầu | §3 | vi mô ở §3.7 |
| Cài phân bổ luồng và trò chơi | §4 | |
| Cài tín hiệu; metro và chọn phương thức | §5; §6 | |
| Cài mưa, thủy văn, ngập; ghép sang tác động lên đường | §7; §8.1–§8.3, §8.6 | |
| Cài cascade trên mạng có sức chứa | §8.4–§8.5 | dùng cho lưới điện ở T2 |
| Cài lưới điện và pin; không khí | §9; §10 | T2, pha P10 |
| Cài tối ưu, điều khiển, hiệu chuẩn | §11 | MPC đầy đủ ở P10 |
| Kiểm chứng mã, kiểm định, định lượng bất định | §12 | |
| Cài hoặc kiểm tra bất biến và cổng chấp nhận bước | §13 (INV-01…14: §13.2; INV-15…20: §13.8) | |
| Cài Cortex, tin cậy, conformal | §14 | pha P7, mở rộng P13 |
| Phân tích phục hồi, mạng, độ trọng yếu | §15 | phân tích ngoại tuyến |
| Tìm thuật toán, bài toán mở, giới hạn Tier-3, thang 197 mục | §16 | sổ cái nguồn → đặc tả |
| Biết công thức nào đã kiểm chứng và giá trị U nào còn mở | §17 | |
| Mô hình gói ngành (thiên tai, nước, điện mở rộng, viễn thông, y tế, kinh tế, hàng thiết yếu, ứng phó khẩn cấp) | [20], rồi §13.8, §14.11, §15, §16.10, §17.8 | tài liệu này chỉ giữ toán nền và con trỏ |

---

## 1. Ký hiệu, đơn vị và quy ước số

### 1.1 Đơn vị nội bộ (khớp [01 §1.4])

| Đại lượng | Ký hiệu | Đơn vị nội bộ | Hiển thị UI |
|---|---|---|---|
| Chiều dài, độ sâu | $L, h$ | m | m, cm |
| Thời gian | $t, \Delta t$ | s (UTC; ISO-8601 có `Z`) | giờ địa phương UTC+07:00 |
| Vận tốc | $v$ | m/s | km/h |
| Mật độ giao thông | $\rho$ | PCU/km | PCU/km |
| Lưu lượng giao thông | $q$ | PCU/h | veh/h (quy đổi theo PCE) |
| Mưa (cường độ / lũy tích) | $r,\ P$ | mm/h · mm | mm/h · mm |
| Thể tích, lưu lượng nước | $V,\ Q$ | m³ · m³/s | m³, m³/s |
| Công suất lưới | $P$ | MW (p.u. khi tính DC) | MW |
| Trạng thái sạc | SoC | [0, 1] | % |
| Nồng độ, phát thải | $C,\ \dot m$ | µg/m³ · g/s | µg/m³ |
| Hành khách | $B, A, Q$ | pax (người) | pax |

Tọa độ: trao đổi EPSG:4326 (GeoJSON `[lon, lat]`), tính toán EPSG:32648 (UTM 48N). Mọi biên module **PHẢI** mang nhãn đơn vị (E-DAT-001, E-SIM-010).

### 1.2 Bảng ký hiệu toàn cục

| Ký hiệu | Ý nghĩa |
|---|---|
| $\mathcal S(t)$ | World State; $S_i$ là thành phần thứ $i$ (trường có chủ sở hữu duy nhất) |
| $u(t)$ | đầu vào điều khiển (can thiệp đã qua shield) |
| $e_k$, $t_k$ | sự kiện rời rạc thứ $k$ và thời điểm xảy ra |
| $\Delta\tau$ | bước đồng bộ (sync step), **60 s** (ADR-016) |
| $\Delta t_{c}$ | bước con của CTM; $\Delta x_c$ độ dài ô |
| $\mathrm{CFL}$ | $c\,\Delta t/\Delta x$, $c$ = tốc độ lan truyền sóng đặc trưng |
| $J(\cdot)$ | hàm mục tiêu/hiệu năng (ví dụ tổng trễ) |
| $\theta$ | vector tham số mô hình (hiệu chuẩn được) |
| $\varepsilon,\ \mathrm{tol}$ | ngưỡng sai số / dung sai bất biến |
| $\mathrm{RTF}$ | real-time factor $=\Delta\tau/t_{\text{wall,step}}$ |
| $\mathbb 1[\cdot]$ | hàm chỉ thị |

### 1.3 Quy ước so sánh số thực

Hai số thực $a$ (kết quả) và $b$ (tham chiếu) được coi là bằng nhau khi $\lvert a-b\rvert\le \mathrm{atol}+\mathrm{rtol}\,\lvert b\rvert$. Giá trị mặc định khởi điểm: $\mathrm{atol}=10^{-9}$, $\mathrm{rtol}=10^{-6}$ cho kiểm tra giải tích; dung sai riêng từng bất biến ở §13; dung sai test cuối cùng nằm ở [09] (**U** cho tới khi đo ở P2). **Cấm** so sánh `==` giữa số thực trong test (bẫy #11 ở [01 §14.1]). Giá trị không hữu hạn (NaN, ±Inf) vi phạm INV-09 ngay lập tức.

### 1.4 Tham số và nguồn

Mọi hằng số vật lý/tham số mô hình đi qua registry `DAT-PRM-01…26` ([08]) với: giá trị, đơn vị, miền cho phép, nguồn, trạng thái kiểm chứng, phiên bản bộ hiệu chuẩn. Các “giá trị điển hình” trong tài liệu này là **khởi điểm**, không phải sự thật về Hà Nội; thiếu nguồn ⇒ đánh dấu `VERIFY-BEFORE-USE` và **không** đưa vào dataset chính thức.

---

## 2. Hệ động lực hỗn hợp, ghép nối và đa tốc độ

### 2.1 Mô hình hình thức

Thành phố là **hệ động lực hỗn hợp** (T: hệ chuyển mạch/xung kích trong điều khiển học):

$$\dot{\mathcal S}(t)=f\big(\mathcal S(t),u(t),t\big),\ \ t\in(t_k,t_{k+1});\qquad \mathcal S(t_k^{+})=g\big(\mathcal S(t_k^{-}),e_k\big).$$

$f$: động lực liên tục (CTM, thủy văn, nạp/xả pin…); $g$: bước nhảy tức thời (đóng cầu ⇒ năng lực cạnh về 0; bật bơm; sự kiện kịch bản). Ví dụ $g$: sự kiện `net.edge.closed` đặt $c_a\leftarrow 0$ cho cạnh $a$ tại $t_k^{+}$.

**Ổn định không có nghĩa là tốt.** Điểm cân bằng $\mathcal S^{*}$ ($f(\mathcal S^{*},u,t)=0$) có thể ổn định Lyapunov nhưng có $J(\mathcal S^{*})$ rất xấu; hệ có thể có nhiều điểm cân bằng ổn định (ví dụ UE trong nghịch lý Braess, §4). Vì vậy tiêu chí hội tụ **không được** chỉ là $\lVert\Delta\mathcal S\rVert<\epsilon$ và chuẩn phải được **chuẩn hóa theo thành phần**:

$$\lVert \mathcal S_{t+1}-\mathcal S_t\rVert_W=\sqrt{\sum_i w_i\Big(\frac{\Delta S_i}{\sigma_i}\Big)^2},$$

với $\sigma_i$ là biên độ dao động điển hình của thành phần $i$ (cùng đơn vị với $\Delta S_i$) và $w_i$ trọng số. **Quy tắc báo cáo:** mọi kết quả cuối kịch bản **PHẢI** hiển thị song song (a) “đã ổn định chưa” và (b) $J(\mathcal S^{*})$ so với baseline — để tránh kết luận “ổn định ⇒ tốt” (REQ-N-23).

### 2.2 Vòng lặp chính (giả mã chuẩn hóa)

Phiên bản thực thi đầy đủ ở [01 §3.2]; dưới đây là **hợp đồng toán học** của một bước đồng bộ.

```text
procedure SYNC_STEP(k):   t = t0 + k·Δτ
  1. apply events with t_event ∈ (t−Δτ, t] in order (sim_time, priority, seq)        # lượng tử hóa sự kiện theo Δτ (ADR-016)
  2. for module m in UPDATE_ORDER (INT, SCN, WX, HAZ, HYD, VUL, PWR, WTR, TEL, IMP, NET, DEM, ASG, SIG, TRF, MTR, EMG, AIR, POP, HLT, ECO, SUP, MET, DA):
        m integrates its own sub-steps over [t, t+Δτ] using  view = COMMITTED ⊕ STAGED(earlier m)      # Lie splitting, ADR-041
        m stages writes (only fields it owns)       # module nhịp chậm (ADR-051) chỉ chạy khi tới hạn; giữa hai lần trường giữ nguyên (§13.8.1)
  3. VAL checks INV-01..05 on STAGED:   accept  ⇔  C(S_k, S_k+1) ∧ S ∧ (E < ε)
  4. accept ⇒ commit; reject ⇒ discard STAGED and refine (R1: halve offender's sub-step ≤ 3×; R2: restore checkpoint)
  5. post-commit: CORTEX (proposals → INT of step k+1), REP, BUS flush
```

### 2.3 Bảng tích hợp đa tốc độ (multirate)

Nguồn: v2 §III.4 và tài liệu nghiên cứu 6d18f793; cột “Giá trị chọn” là quyết định của dự án (ADR-016/017). Một hệ con **không** được dùng chung $\Delta t$ với hệ khác chỉ vì tiện: $\Delta t$ đủ nhỏ cho ngập có thể lãng phí cho giao thông và ngược lại.

| Hệ con | Bản chất | Dải $\Delta t$ trong nguồn | Giá trị chọn (MVP) | Phương pháp số | Điều kiện ổn định | Tier |
|---|---|---|---|---|---|---|
| Xe vi mô (IDM/MOBIL) | ODE | 0.01–1 s | $\Delta t_{\mu}=0.5$ s (U; ≤ thời gian phản ứng ≈ 1 s) | cập nhật đạn đạo (ballistic, §3.6) | không CFL cứng; không cho $v<0$ và không “dịch chuyển tức thời” | T1 (focus zone, P6) |
| Giao thông vĩ mô (CTM/LWR) | PDE hyperbolic | 1 s | $\Delta t_c=\min(5\ \mathrm{s},\,0.9\,\Delta x_c/v_{f,\max})$ | Godunov/CTM (upwind) | **CFL ≤ 1** (INV-02) | T1 |
| Phân bổ luồng | tối ưu lồi | 300 s | mỗi 300 s (5 bước đồng bộ) | MSA/Frank–Wolfe, warm-start | hội tụ: gap tương đối ≤ ngưỡng | T1 |
| Tín hiệu | rời rạc theo pha | theo chu kỳ | cập nhật mỗi $\Delta\tau$ | công thức Webster / max-pressure | ràng buộc xanh tối thiểu/vàng | T1 |
| Metro | discrete-event | không đều | hàng đợi sự kiện, đồng bộ mỗi $\Delta\tau$ | next-event | – | T1 (P6) |
| Mưa → ngập (Flood-lite) | ODE + bảo toàn thể tích | 0.1 s (PDE đầy đủ) | mưa 300 s; ngập mỗi $\Delta\tau$ | cân bằng thể tích từng ô | bảo toàn thể tích (INV-08) | T1 |
| Diffusive-wave 2D | PDE parabolic | $\Delta x^2$-scale | bước thích nghi | hiện/ẩn | bước thích nghi (§7.5) | T2 |
| Lưới điện | đại số (giải lại khi đổi) | 0.001–0.02 s (EMT) / phút | giải lại khi tải/topology đổi | DC: giải tuyến tính | điều kiện hội tụ Newton (AC) | T2 |
| Dân cư/hành vi | ABM ngẫu nhiên | 10–60 s | $\Delta\tau$ | cập nhật theo đàn | – | T1 (P6) |
| Hiểm họa (HAZ), tổn thương tài sản (VUL), viễn thông (TEL) | trường cưỡng bức; hàm tra bảng; đại số | phút | $\Delta\tau=60$ s (U đến BM-SIM-05) | tra bảng và đại số | đơn điệu hư hại (INV-18) | T2-SP (P11) |
| Cấp nước (WTR) | đại số phi tuyến (GGA) + ODE bể | 15 phút–1 giờ (thủy lực kéo dài) | 300 s và giải lại khi có sự kiện (U đến BM-SIM-05) | Newton–Raphson (GGA); Euler cho bể | liên tục, cột áp (INV-15); tồn kho (INV-16) | T2-SP (P11) |
| Cứu hộ/sơ tán (EMG) | rời rạc theo sự kiện + CTM chiều ngược | phút | 300 s và theo sự kiện (U đến BM-SIM-05) | phân công + CTM | bảo toàn người (INV-17) | T2-SP (P12) |
| Y tế/dịch (HLT) | ODE khoang + hàng đợi | giờ–ngày | 900 s (U đến BM-SIM-05) | Euler/RK; Erlang | bảo toàn khoang (INV-17) | T2-SP (P12) |
| Kinh tế (ECO), hàng thiết yếu (SUP) | tuyến tính (DIIM); dòng–kho | giờ–ngày | 3600 s (U đến BM-SIM-05) | giải tuyến tính; Euler | $\rho(A^\ast)<1$ (INV-19); tồn kho (INV-16) | T2-SP (P12) |

**Gói ngành (ADR-051).** Các hàng T2-SP có nhịp là bội nguyên của $\Delta\tau$; module chậm chỉ có phần dư bất biến ở bước nó thực sự cập nhật (§13.8.1). Giá trị nhịp là U đến khi đo ở BM-SIM-05.

**Lượng tử hóa sự kiện.** Sự kiện kịch bản có độ phân giải thời gian bằng $\Delta\tau$: sự kiện ở $t_e$ được áp dụng ở biên đồng bộ đầu tiên $\ge t_e$ (sai số thời gian ≤ 60 s). Mô tả sự kiện dưới-bước nằm ngoài MVP (ghi chú trong [11] khi soạn kịch bản).

### 2.4 Ghép nối giữa module và sai số tách bước

Quan hệ nhân quả chính: $\text{WX}\to\text{HYD}\to\text{IMP}\to\text{NET}\to\text{ASG}\to\text{TRF}$ với phản hồi $\text{TRF}\to\text{ASG}$ và $\text{TRF}\leftrightarrow\text{SIG}$ **trễ đúng một bước đồng bộ** (ADR-041; [01 §3.4]). Đây là **tách Lie bậc 1** (T): với hai toán tử $A$, $B$ áp dụng tuần tự, sai số cục bộ là $O(\Delta\tau^{2})$ và toàn cục $O(\Delta\tau)$ nếu $[A,B]\neq 0$. Dùng **Strang** ($e^{\frac12 A\Delta\tau}e^{B\Delta\tau}e^{\frac12 A\Delta\tau}$, bậc 2) là phương án nâng cấp chỉ khi đo thấy sai số ghép nối vượt ngân sách §2.5 — không bật mặc định (chi phí gấp ~2 cho toán tử bọc ngoài).

Ghép phân hoạch (partitioned) lặp giữa hai module (ví dụ ASG↔TRF) hội tụ khi ánh xạ điểm bất động $x\leftarrow\Phi(x)$ là **co** (T): $\lVert D\Phi\rVert<1$. Khi không co, dùng nới lỏng $x\leftarrow(1-\omega)x+\omega\,\Phi(x)$, $\omega\in(0,1]$ (MSA tương ứng $\omega_k=1/k$, §4.1). Điều kiện co **không** được giả định: được giám sát bằng phần dư lặp (INV-03) và, nếu tăng, kích hoạt rollback R1.

### 2.5 Ngân sách sai số

Tổng sai số mục tiêu (nguồn 6d18f793, chốt ở `DAT-PRM-13`): $E_{\text{tot}}\le 5\ \%$ cho các đại lượng quan tâm (QoI = KPI-01…15), chia:

| Thành phần | Ngân sách | Ghi chú |
|---|---|---|
| Ngập (HYD) | 1.0 % | bảo toàn thể tích + rời rạc hóa |
| Giao thông (TRF/ASG/SIG) | 1.5 % | rời rạc CTM + chưa hội tụ phân bổ |
| Lưới điện (PWR, T2) | 0.5 % | – |
| Dân cư/hành vi (POP) | 1.0 % | lấy mẫu ngẫu nhiên có CI riêng |
| Ghép nối (tách bước, trễ 1 bước) | 1.0 % | §2.4 |
| **Tổng (cộng tuyến tính, bảo thủ)** | **5.0 %** | nếu các sai số độc lập thì tổng theo căn bình phương $\sqrt{\sum e_i^2}=\sqrt{1+2.25+0.25+1+1}=\sqrt{5.5}=2.35\ \%$ **(C)** |

Ước lượng sai số rời rạc hóa (Richardson, T): với phương pháp cấp $p$ và hai lời giải ở bước $h$ và $h/2$,

$$E\approx\frac{\lvert q_h-q_{h/2}\rvert}{\lvert q_{h/2}\rvert\,(2^{p}-1)},\qquad p=1\ \text{(CTM, tách Lie)}.$$

**Hai chế độ:** (a) **ngoại tuyến** — TST-CONV-01/02 chạy cặp $h,h/2$ trên ca chuẩn, bắt buộc pass ở CI; (b) **trực tuyến** — MOD-VAL dùng *proxy* rẻ (phần dư bảo toàn, biên CFL, phần dư lặp phân bổ) và, mỗi checkpoint (600 s), có thể chạy *shadow* nửa-bước trên mạng con lấy mẫu (**U**: chi phí đo ở BM-SIM-02). Báo cáo luôn ghi rõ chế độ nào đã dùng; **không** tuyên bố “$E<5\%$” nếu chỉ có proxy.

### 2.6 Thang rollback

| Mức | Kích hoạt | Hành động | Giới hạn | Mã |
|---|---|---|---|---|
| R1 | MOD-VAL từ chối bước | hủy staging; giảm một nửa bước con của module vi phạm (nhân đôi số bước con $m$); thử lại **cùng** bước | tối đa 3 lần (CTM với $\Delta t_c=5$ s, $m=12$: 5 → 2.5 → 1.25 → 0.625 s) | EVT-RUN-08 |
| R2 | trôi sai số theo cửa sổ | khôi phục checkpoint gần nhất (mỗi 600 s), tinh chỉnh, chạy lại | 1 lần/cửa sổ | EVT-RUN-08 |
| Thất bại | hết R1/R2 mà vẫn vi phạm | run `failed`, giữ checkpoint cuối | – | E-SIM-003, E-SIM-004 (CFL không thỏa ở bước con nhỏ nhất) |

**Quy tắc bước con CTM.** $\Delta t_c=\min(5,\,0.9\,\Delta x_c/v_{f,\max})$ giây; số bước con trong một bước đồng bộ $m=\lceil\Delta\tau/\Delta t_c\rceil$ và bước thực dùng $\Delta t'=\Delta\tau/m$ (chia hết 60 s, nên mọi module thấy cùng biên thời gian). Ví dụ **(C)**: $\Delta x_c=100$ m, $v_{f,\max}=20$ m/s ⇒ $\Delta t_c=4.5$ s, $m=14$, $\Delta t'=4.2857$ s; sau 3 lần R1 còn $\Delta\tau/(8m)=0.5357$ s. Với $v_f=13.9$ m/s, $\Delta x_c=100$ m: $\Delta t_c=5$ s, $m=12$, $\mathrm{CFL}=13.9\cdot5/100=0.695$ **(C)**. Khi CFL > 1 lược đồ **mất ổn định thật** (ví dụ ở §3.3: CFL=1.112 cho mật độ âm $-1664$ PCU/km sau 300 s).

### 2.7 Nhân quả và thứ tự sự kiện (INV-04)

1. Sự kiện được xử lý theo khóa $(\text{sim\_time},\text{priority},\text{seq})$ tăng dần; `seq` là bộ đếm đơn điệu của nhà sản xuất ⇒ thứ tự **tất định** (INV-13).
2. Không module nào được phát sự kiện có `sim_time` nhỏ hơn đồng hồ hiện tại (không “du hành ngược thời gian”); vi phạm ⇒ INV-04 đỏ.
3. Phản hồi ngược luôn trễ ≥ một bước đồng bộ (ADR-041); module **không** được đọc staged của module ở vị trí sau trong cùng bước.
4. Quan hệ nhân quả “A gây B” trong báo cáo chỉ được nêu nếu có **can thiệp mô phỏng** (so sánh $\mathrm{do}(X)$ với đối chứng cùng seed), không suy từ tương quan (§12.7).


---

## 3. Giao thông vĩ mô và nhu cầu (MOD-TRF, MOD-DEM; vi mô ở §3.7)

**Phạm vi.** Tier T1; CTM ở P2, PCE/xe máy ở P2→P6 (hiệu chuẩn), vi mô (IDM/MOBIL) ở P6. **Phụ thuộc:** bước thời gian §2; phân bổ luồng §4; tín hiệu §5; hệ số ngập/điện §8 qua `MOD-IMP`. **Móc kiểm thử:** TST-UNIT-03, TST-UNIT-04, TST-MMS-01, TST-MMS-02, TST-CONV-01, TST-CONV-02, TST-INV-01, TST-INV-02, TST-INV-06, TST-INV-07, TST-GOLD-02.

### 3.1 Lớp mô hình, lý do chọn và giả thiết

| # | Lớp | Mô hình | Vai trò | Tier · Phase | Giả thiết then chốt | Giới hạn đã biết |
|---|---|---|---|---|---|---|
| 1 | Vĩ mô (mặc định) | LWR rời rạc hóa bằng CTM/Godunov (Daganzo 1994, 1995 — T) | toàn mạng | T1 · P2 | dòng 1 chiều theo PCU, biểu đồ cơ bản (FD) lõm, FIFO tại nút | không có mức làn; không tái hiện lách/xếp tầng xe máy; không có thời gian phản ứng |
| 2 | Phân bổ luồng | Wardrop UE qua MSA/Frank–Wolfe | chọn tuyến | T1 · P2 | cân bằng người dùng gần đúng, chi phí trễ 1 bước | tĩnh theo kỷ nguyên 300 s (§4) |
| 3 | Vi mô (tùy chọn) | IDM + MOBIL | *focus zone* | T1 · P6 | xe nối đuôi theo làn | **không hợp lệ** cho dòng xe máy hỗn hợp (ASM-13) ⇒ nhãn “ngoài miền hợp lệ” (E-SIM-012) |
| 4 | Nhu cầu | mô hình hấp dẫn (gravity: sản sinh–thu hút) + cân bằng Furness | OD theo thời gian | T1 · P2 | OD cố định theo ngày × hồ sơ giờ × hệ số kịch bản | không có chọn thời điểm khởi hành nội sinh |

**Vì sao CTM là mặc định (ADR-017).** (1) **Bảo toàn theo cấu trúc** — số xe chỉ đổi bằng thông lượng qua biên ô, nên INV-01 đúng tới sai số làm tròn; (2) mô tả **sóng sốc, hàng đợi, tràn ngược (spillback)** — cần cho KPI-10 và cho ghép ngập→giao thông; (3) chi phí $O(N_c)$ mỗi bước con, không phải nút cổ chai ở quy mô pilot ([01 §12.2]); (4) có nghiệm giải tích để kiểm chứng (§3.2, TST-MMS-01/02).

**Giả thiết nền (vi phạm ⇒ kết quả ngoài miền hợp lệ):**

| Mã | Giả thiết | Hệ quả nếu sai |
|---|---|---|
| G1 | Mỗi cạnh là đoạn 1 chiều đồng nhất theo từng ô; không có lách sang làn ngược chiều | bỏ qua hiện tượng xe máy đi ngược chiều cục bộ |
| G2 | Mật độ/lưu lượng tính theo **PCU** (§3.6) | sai hệ thống khi cơ cấu dòng xe thay đổi mạnh |
| G3 | FD một-giá-trị, lõm, không trễ (không hysteresis) | không tái hiện *capacity drop* ở đầu hàng đợi (U) |
| G4 | Quy tắc **FIFO** tại nút (không vượt hàng đợi) | hàng đợi dài hơn thực tế, spillback sớm hơn |
| G5 | Tham số ô không đổi trong một bước con | sai số nếu IMP đổi nhanh hơn $\Delta\tau$ (đã lượng tử hóa ở §2.3) |
| G6 | Không xe nào bị tạo/hủy ngoài nguồn và đích (kể cả khi đóng đường) | — (bảo toàn là bất biến cứng, INV-01) |

### 3.2 Định luật bảo toàn LWR và biểu đồ cơ bản

Mật độ $\rho(x,t)$ [PCU/m], lưu lượng $q=Q(\rho)$ [PCU/s] thỏa (Lighthill–Whitham 1955, Richards 1956 — T):

$$\partial_t\rho+\partial_x Q(\rho)=0,\qquad Q(\rho)=\rho\,v(\rho).$$

Nghiệm yếu (entropy) gồm sóng sốc với vận tốc **Rankine–Hugoniot** $s=\dfrac{Q(\rho_R)-Q(\rho_L)}{\rho_R-\rho_L}$ ($L$: phía thượng lưu, $R$: hạ lưu); sốc chỉ hợp lệ khi $\rho_L<\rho_R$ (điều kiện entropy cho $Q$ lõm).

**FD mặc định — tam giác (Newell/Daganzo; T).** Ba tham số độc lập $(v_f,\,q_{\max},\,\rho_j)$ theo **làn**; hai đại lượng dẫn xuất:

$$Q(\rho)=\min\{v_f\rho,\ w(\rho_j-\rho)\},\qquad \rho_c=\frac{q_{\max}}{v_f},\qquad w=\frac{q_{\max}}{\rho_j-\rho_c}.$$

| Ký hiệu | Ý nghĩa | Đơn vị | Miền cho phép | Khởi điểm (theo `road_class`) | Nhãn |
|---|---|---|---|---|---|
| $v_f$ | vận tốc dòng tự do | m/s | $(3,\,40]$ | 13.9 (50 km/h) cho đường chính đô thị; theo lớp đường ở `DAT-PRM-03` | U |
| $q_{\max}$ | năng lực theo làn | PCU/h/làn | $[600,\,2400]$ | 1800 | U |
| $\rho_j$ | mật độ tắc (jam) | PCU/km/làn | $[100,\,200]$ | 150 | U |
| $\rho_c$ | mật độ tới hạn (dẫn xuất) | PCU/km/làn | $0<\rho_c\le\rho_j/2$ | $q_{\max}/v_f$ | T |
| $w$ | vận tốc sóng ngược ở nhánh tắc (dẫn xuất) | m/s | $0<w\le v_f$ | $q_{\max}/(\rho_j-\rho_c)$ | T |

**Điều kiện nhất quán (kiểm ở nạp dữ liệu):** $w\le v_f\iff\rho_c\le\rho_j/2$; nếu bộ tham số lưu cả $w$ thì $\lvert w-q_{\max}/(\rho_j-\rho_c)\rvert\le \mathrm{atol}$ — sai ⇒ E-DAT-004. Với $v_f=13.9$ m/s, $q_{\max}=1800$ PCU/h, $\rho_j=150$ PCU/km: $\rho_c=35.97$ PCU/km, $w=4.385$ m/s $=15.79$ km/h, $w/v_f=0.3155$ **(C)**.

**FD Greenshields (chỉ để kiểm chứng/ca toy; T):** $v(\rho)=v_f(1-\rho/\rho_j)$, $Q=v_f\rho(1-\rho/\rho_j)$, $\rho_c=\rho_j/2$, $q_{\max}=v_f\rho_j/4$, tốc độ đặc trưng $Q'(\rho)=v_f(1-2\rho/\rho_j)\in[-v_f,v_f]$. Ví dụ $v_f=50$ km/h, $\rho_j=144$ PCU/km ⇒ $q_{\max}=1800$ PCU/h/làn, $\rho_c=72$ PCU/km **(C)**. Greenshields mô tả kém dòng tự do (vận tốc giảm ngay từ mật độ thấp) nên **không** dùng làm FD vận hành (TST-MMS-02 dùng nó vì có nghiệm Riemann giải tích).

**Hàm cung–cầu (sending/receiving) cho FD lõm bất kỳ:**

$$D(\rho)=\begin{cases}Q(\rho)&\rho\le\rho_c\\ q_{\max}&\rho>\rho_c\end{cases}\qquad
\mathrm{Sup}(\rho)=\begin{cases}q_{\max}&\rho\le\rho_c\\ Q(\rho)&\rho>\rho_c\end{cases}\qquad
F(\rho_L,\rho_R)=\min\{D(\rho_L),\ \mathrm{Sup}(\rho_R)\}\ \ (\text{thông lượng Godunov}).$$

**Bài toán Riemann cho FD tam giác (T; số liệu C):**

| Trạng thái trái → phải | Sóng | Vận tốc | Ghi chú |
|---|---|---|---|
| tự do → tự do | gián đoạn tiếp xúc | $+v_f$ | thông tin đi xuôi dòng |
| tắc → tắc | gián đoạn tiếp xúc | $-w$ | thông tin đi ngược dòng |
| tự do $(q_L)$ → tắc $(q_R)$ | **sóng sốc** | $s=\dfrac{q_R-q_L}{\rho_R-\rho_L}$ | hàng đợi lan ngược |
| tắc → tự do (xả hàng đợi) | quạt giãn: hai sóng $-w$ và $+v_f$ | giữa chúng dòng $=q_{\max}$ | hàng đợi xả ở **năng lực** |

*Ví dụ (C):* dòng tới $q_a=1600$ PCU/h/làn ($\rho_a=31.97$ PCU/km) gặp nút cổ chai năng lực $q_b=1200$ PCU/h. Trạng thái tắc tương ứng $\rho_q=\rho_j-q_b/w=73.98$ PCU/km; vận tốc sốc $s=-2.645$ m/s $=-9.52$ km/h ⇒ đuôi hàng đợi lùi **1 587 m sau 600 s**. Sóng xả hàng đợi chạy ngược ở $-w=-15.79$ km/h (độ dốc cung nối $\rho_q\to\rho_c$ bằng $-4.385$ m/s, khớp). Hai con số này là **đích kiểm** của TST-MMS-01 (CTM trên đường dài phải lặp lại vận tốc đuôi hàng đợi trong sai số do khuếch tán số, ngưỡng **U**, chốt ở P2).

### 3.3 Rời rạc hóa CTM (Godunov) và ổn định

**Hình học ô.** Mỗi cạnh $e$ (chiều dài $L_e$, $\ell_e$ làn) chia thành $m_e=\lceil L_e/\Delta x^{\ast}\rceil$ ô bằng nhau, $L_c=L_e/m_e$; $\Delta x^{\ast}=150$ m (dải 100–200 m; U — khớp cỡ ước lượng ở [01 §12.2]). **Ràng buộc:** $L_c\ge L_{c,\min}=50$ m (U) — cạnh ngắn hơn được `MOD-NET` gộp khi dựng đồ thị (PIPE-01); nếu còn sót, preflight trả E-SIM-012 kèm danh sách cạnh vi phạm (tránh một ô nhỏ kéo tụt bước con toàn cục).

**Trạng thái và tham số mỗi ô $i$** (sau khi áp dụng hệ số IMP/NET, §3.5):

| Ký hiệu | Công thức | Đơn vị | Ý nghĩa |
|---|---|---|---|
| $n_i$ | biến trạng thái | PCU | số PCU trong ô (tổng các làn) |
| $Q_i$ | $\ell_i\,q_{\max,i}\,\Delta t$ | PCU/bước | thông lượng tối đa mỗi bước con |
| $N_i$ | $\ell_i\,\rho_{j,i}\,L_i$ | PCU | sức chứa tối đa của ô |
| $\lambda_i$ | $v_{f,i}\Delta t/L_i$ | – | số CFL nhánh tự do |
| $\omega_i$ | $w_i\Delta t/L_i$ | – | số CFL nhánh tắc |

**Cung và cầu (vector hóa được):**

$$S_i=\min\{\lambda_i\,n_i,\ Q_i\},\qquad R_i=\min\{Q_i,\ \omega_i\,(N_i-n_i)\},\qquad y_{i\to i+1}=\min\{S_i,\ R_{i+1}\},\qquad n_i^{+}=n_i+y_{i-1\to i}-y_{i\to i+1}.$$

Khi $\lambda=1$ (tức $L=v_f\Delta t$) công thức rút về dạng gốc của Daganzo: $S=\min(n,Q)$, $R=\min\{Q,\ (w/v_f)(N-n)\}$. Công thức chung ở trên là thông lượng Godunov (§3.2) viết theo số xe mỗi bước khi $\lambda<1$.

**Mệnh đề (cấu trúc được bảo toàn).** Nếu $\max(\lambda_i,\omega_i)\le1$ với mọi ô (CFL $\le1$) thì với mọi bước: (a) $n_i^{+}\ge(1-\lambda_i)n_i\ge0$; (b) $n_i^{+}\le(1-\omega_i)n_i+\omega_iN_i\le N_i$; (c) $\sum_i n_i$ chỉ đổi bởi thông lượng tại biên mạng. *Chứng minh:* (a) $y_{i\to i+1}\le S_i\le\lambda_in_i$; (b) $y_{i-1\to i}\le R_i\le\omega_i(N_i-n_i)$; (c) các thông lượng nội bộ triệt tiêu theo cặp. Hệ quả: **INV-06** ($0\le\rho\le\rho_j$) và **INV-07** ($q=\min(S,R)\le q_{\max}$) đúng *theo cấu trúc* khi CFL $\le1$; **INV-01** đúng tới sai số làm tròn dấu phẩy động (float64: dư tuyệt đối $\le7\cdot10^{-14}$ PCU trên tổng 75 PCU, tức tương đối cỡ $10^{-15}$, trong ca §3.3.4). Chiều ngược lại không đúng: CFL $>1$ làm (a)/(b) có thể gãy — nên INV-02 là cổng chặn trước.

#### 3.3.1 Chọn bước con (khớp §2.6 và [01 §3.2])

$$\Delta t_c^{\ast}=\min\Big\{5\ \mathrm{s},\ 0.9\,\min_i\frac{L_i}{\max(v_{f,i},\,w_i)}\Big\},\qquad n_{\mathrm{sub}}=\Big\lceil\frac{h}{\Delta t_c^{\ast}}\Big\rceil,\qquad \Delta t_c=\frac{h}{n_{\mathrm{sub}}}.$$

$h$ là độ dài bước đồng bộ thực tế ($\Delta\tau=60$ s, hoặc ngắn hơn khi kết thúc ở một sự kiện thời điểm chính xác — §2.7); chia đều để tổng các bước con **bằng đúng** $h$. Rollback R1 nhân đôi $n_{\mathrm{sub}}$ (tối đa 3 lần ⇒ $\times8$). Với $v_{f,\max}$ lấy từ **dữ liệu tĩnh khai báo ở preflight**: can thiệp (INT) **không** được nâng $v_f$ vượt $v_{f,\max}$ của cạnh (vi phạm ⇒ E-SIM-008). Ví dụ **(C)**: $L_c=100$ m, $v_{f,\max}=20$ m/s: $\Delta t_c^{\ast}=4.5$ s, $h=60$ ⇒ $n_{\mathrm{sub}}=14$, $\Delta t_c=4.2857$ s, CFL ứng với $v_f=13.9$ là $0.596$; $h=37$ ⇒ $n_{\mathrm{sub}}=9$, $\Delta t_c=4.111$ s; $L_c=150$ m: $\Delta t_c^{\ast}=5$ s, $n_{\mathrm{sub}}=12$.

#### 3.3.2 Điều kiện biên

| Biên | Mô hình | Công thức | Bảo toàn |
|---|---|---|---|
| Gốc (origin) | **ô gốc ảo** $c_0$ của cạnh gốc: tích lũy hàng đợi dọc (vertical queue) $B_o$ | $y_{0\to1}=\min\{B_o+D_o\Delta t,\ R_1\}$, $B_o^{+}=B_o+D_o\Delta t-y_{0\to1}$; $D_o$ = tổng cầu OD từ gốc (PCU/s) | $B_o$ thuộc trạng thái (DAT-TRF-01, cờ `virtual`) và **tính vào INV-01** |
| Đích (sink) | “chuyển động thoát” của ô cuối cạnh đích, receiving $=\infty$ (mặc định) hoặc $Q_{\text{sink}}$ nếu khai báo | $y_{\text{exit}}=\beta_{a,\text{sink}}\,y_a$ (§3.4.3) | số xe thoát cộng vào bộ đếm hoàn thành |
| Đóng cạnh (status `closed`) | **đóng chảy dần (draining closure)**: receiving $=0$ ở ô *đầu* cạnh, các ô bên trong vẫn xả với năng lực hiện hành | $R_{\text{entry}}=0$ | xe **không bao giờ bị xóa** (G6) |
| Biên vùng vi mô | so khớp thông lượng ở §3.7 | – | đếm nguyên + phần dư phân số |

Hàng đợi dọc ở gốc phản ánh trễ thật (không thể đưa thêm xe vào mạng đã đầy): trễ này được **báo cáo riêng** và cộng vào KPI-01/KPI-05 (§3.9), không bị giấu.

#### 3.3.3 Giả mã một bước con của MOD-TRF

```text
procedure CTM_SUBSTEP(state n[·], B[·], params, Δt_c, t):
    # 1. cung / cầu cho mọi ô  (chỉ đọc n tại đầu bước con  ⇒  thứ tự xử lý nút không ảnh hưởng, INV-13)
    for each cell i:   S[i] ← min(λ[i]·n[i], Q[i])     R[i] ← min(Q[i], ω[i]·(N[i] − n[i]))
    # 2. thông lượng nội bộ trong cạnh (1 vào – 1 ra)
    for each interior interface (i → i+1):   y ← min(S[i], R[i+1])
    # 3. thông lượng qua nút (mô hình nút NM, §3.4) và biên gốc/đích (§3.3.2)
    for each node ν:  y[·] ← NODE_FLOWS(ν, S, R, β, p, control(ν,t))
    for each origin o:  y0[o] ← min(B[o] + D[o]·Δt_c, R[first cell of o])
    # 4. cập nhật  (một lần, đồng thời)
    n[i] ← n[i] + Σ(y vào i) − Σ(y ra i)      B[o] ← B[o] + D[o]·Δt_c − y0[o]
    # 5. tích lũy đại lượng dẫn xuất (§3.9): TTS += Σ n·Δt_c ;  TTD += Σ y·L ;  cumulative in/out
    assert  max(λ, ω) ≤ 1  else  signal E-SIM-004        # biên bất biến INV-02
```

#### 3.3.4 Ca 4 ô chuẩn (golden mini-case, nhãn C) — đích kiểm bắt buộc của TST-UNIT-03

*Tham số:* 1 cạnh, 4 ô đồng nhất, 1 làn; $L=100$ m/ô; $\Delta t=5$ s; $v_f=13.9$ m/s; $q_{\max}=1800$ PCU/h; $\rho_j=150$ PCU/km ⇒ $Q=2.5$ PCU/bước, $N=15$ PCU, $\lambda=0.6950$, $\omega=0.21924$. *Biên:* cầu gốc $D=1800$ PCU/h trong 30 bước đầu (150 s) rồi $0$; năng lực thoát $1000$ PCU/h ($1.3889$ PCU/bước) trong 40 bước đầu (200 s) rồi bằng $Q$. Trạng thái đầu rỗng.

| Bước $k$ ($t$) | $n_1$ | $n_2$ | $n_3$ | $n_4$ | $B$ | $\sum$ vào | $\sum$ ra | dư bảo toàn |
|---|---|---|---|---|---|---|---|---|
| 10 (50 s) | 3.5971 | 3.6331 | 4.1475 | 6.1886 | 0.0000 | 25.0000 | 7.4337 | $0$ |
| 20 (100 s) | 5.1460 | 6.4341 | 7.6995 | 8.4566 | 0.9411 | 50.0000 | 21.3226 | $\le4\cdot10^{-15}$ |
| 30 (150 s) | 7.5066 | 8.1868 | 8.5345 | 8.6475 | 6.9131 | 75.0000 | 35.2115 | $\le2\cdot10^{-14}$ |
| 40 (200 s) | 0.4290 | 8.1571 | 8.6499 | 8.6636 | 0.0000 | 75.0000 | 49.1004 | $\le5\cdot10^{-14}$ |
| 60 (300 s) | 0 | 0 | 0 | 0 | 0 | 75.0000 | 75.0000 | $\le7\cdot10^{-14}$ |

(dư bảo toàn $=\sum_{\text{vào}}-\sum_{\text{ra}}-\sum_i n_i-B$). Hàng đợi hình thành từ ô 4 lùi về ô 1: mật độ ở ô bão hòa $\approx8.66$ PCU/100 m $=86.6$ PCU/km, đúng $\rho_q=\rho_j-1000/(3600\,w)\approx86.65$ PCU/km **(C)**. Đại lượng dẫn xuất của ca này: $\mathrm{TTD}=30\,000$ PCU·m (= 75 PCU × 400 m, đúng), $\mathrm{TTS}_{\text{ô}}=5453.46$ PCU·s, thời gian chờ ở ô gốc ảo $259.71$ PCU·s, trễ trong ô (§3.9) $=\mathrm{TTS}_{\text{ô}}-\mathrm{TTD}/v_f=3295.19$ PCU·s (chưa gồm ô gốc ảo), vận tốc trung bình theo ô $=\mathrm{TTD}/\mathrm{TTS}_{\text{ô}}=19.80$ km/h **(C)**. **Quy tắc kiểm:** cài đặt đúng PHẢI tái tạo bảng với sai khác tuyệt đối $\le10^{-9}$ (float64).

#### 3.3.5 Sai số và hội tụ

Godunov là **bậc nhất**: sai số do khuếch tán số làm nhòe sóng sốc; cận lý thuyết $L^1$ là $O(\Delta x^{1/2})$ cho dữ liệu tổng quát (Kuznetsov) và thực tế tiến tới $O(\Delta x)$ với sốc đơn hoặc nghiệm trơn (T). Mục tiêu kiểm: **bậc quan sát** $p_{\text{obs}}\ge0.8$ cho nghiệm trơn/quạt giãn, $\ge0.5$ cho ca có sốc, khi tinh chỉnh $\Delta x$ và $\Delta t$ cùng tỉ lệ (TST-CONV-01, TST-CONV-02; ngưỡng **U**, chốt ở P2). Sai số rời rạc hóa được đưa vào ngân sách §2.5 (phần giao thông 1.5 %).

**Vi phạm CFL gây mất ổn định thật (C; `calc3b.py`).** Đoàn xe tự do $\rho=30$ PCU/km trên 10 ô (100 m) trong đường 100 ô, FD tam giác $v_f=13.9$ m/s, $Q=2000$ PCU/h, $\rho_j=180$ PCU/km, mô phỏng 300 s:

| $\Delta t$ [s] | CFL | $\rho_{\min}$ [PCU/km] | $\rho_{\max}$ [PCU/km] | Tổng khối lượng |
|---|---|---|---|---|
| 5.0 | 0.695 | 0 | 25.17 | 30.000000 (bằng ban đầu) |
| 7.0 | 0.973 | 0 | 30.00 | 30.000000 |
| 8.0 | 1.112 | **−1664.5** | 211.7 | 30.000000 |
| 10.0 | 1.390 | **−5.84·10⁵** | 1.64·10⁵ | 30.000000 |

Bài học thiết kế: dạng bảo toàn khiến **tổng khối lượng vẫn đúng** ngay cả khi lời giải đã vô nghĩa, nên INV-01 **không đủ** để bắt mất ổn định; phải có INV-02 (CFL ≤ 1) và INV-06 (0 ≤ ρ ≤ ρ_jam) chạy độc lập (TST-INV-02, TST-INV-06).

### 3.4 Nút giao: hợp lưu, phân lưu, điều khiển và nạp luồng theo tuyến

#### 3.4.1 Mô hình nút NM (một lượt phân bổ + hạn chế FIFO)

Với nút $\nu$: các cạnh vào $i$ (cung $S_i$), các cạnh ra $j$ (cầu thu nhận $R_j$), tỉ lệ rẽ $\beta_{ij}$ ($\sum_j\beta_{ij}=1$, gồm cả “thoát” $\beta_{i,\text{sink}}$), trọng số ưu tiên $p_i>0$.

```text
procedure NODE_FLOWS(ν):                                  # tất định: không phụ thuộc thứ tự duyệt
    d[i][j] ← β[i][j] · S[i]                              # nhu cầu theo từng chuyển động
    for each outgoing j:
        if Σ_i d[i][j] ≤ R[j]:  a[i][j] ← d[i][j]  for all i
        else:                   a[·][j] ← WATERFILL(caps = d[·][j], weights = p[·], total = R[j])
    for each incoming i:                                  # FIFO: cạnh vào bị chặn bởi chuyển động bị hạn chế nhất
        φ[i] ← min over {j : β[i][j] > 0} of  a[i][j] / d[i][j]
        y[i] ← φ[i] · S[i] ;   y[i][j] ← β[i][j] · y[i]

procedure WATERFILL(caps c[1..m], weights p[1..m], total T):       # max–min có trọng số với trần c
    active ← {k : c[k] > 0};  rem ← T;  a[k] ← 0
    while active ≠ ∅:
        share[k] ← rem · p[k] / Σ_{l∈active} p[l]   for k ∈ active
        sat ← {k ∈ active : c[k] ≤ share[k]}
        if sat = ∅:  a[k] ← share[k] for k ∈ active ; stop
        for k ∈ sat:  a[k] ← c[k] ; rem ← rem − c[k] ; active ← active \ {k}     # hòa nhau: theo chỉ số tăng dần
```

*Tính chất:* luồng ra tới mỗi cạnh ra $j$ là $\sum_i\beta_{ij}y_i\le\sum_ia_{ij}\le R_j$ (khả thi); $y_i\le S_i$ (INV-07); chấm dứt sau $\le m$ vòng. **Không tối đa hóa** thông lượng (có thể để dư năng lực ở cạnh ra khi một cạnh vào bị chặn FIFO) — thay bằng mô hình nút tổng quát (Tampère và cs., 2011 — T) chỉ khi hiệu chuẩn cho thấy sai lệch hệ thống (RISK-03). **Các trường hợp riêng (C):**

| Trường hợp | Đầu vào | Kết quả | Ghi chú |
|---|---|---|---|
| Hợp lưu 2 nhánh, $p_1=0.5$ | $S=(2.0,\,2.0)$, $R=2.5$ | $y=(1.25,\,1.25)$ | công thức trung vị $y_1=\mathrm{mid}\{S_1,\ R-S_2,\ p_1R\}$ (Daganzo 1995 — T) trùng WATERFILL |
| Hợp lưu, ưu tiên nhánh 1 | $p_1=0.7$ | $y=(1.75,\,0.75)$ | |
| Hợp lưu, nhánh 1 ít xe | $S=(0.6,\,2.0)$ | $y=(0.6,\,1.9)$ | nhánh 2 lấy phần dư |
| Phân lưu FIFO | $S=2.5$, $\beta=(0.7,0.3)$, $R=(2.0,\,0.6)$ | $y=\min\{2.5,\ 2.0/0.7,\ 0.6/0.3\}=2.0$; ra $(1.4,\ 0.6)$ | nhánh bị tràn **chặn cả cạnh vào** (FIFO) |
| Nút 2 vào–2 ra | $S=(2.5,\,2.0)$, $\beta_{1\cdot}=(0.6,\,0.4)$, $\beta_{2\cdot}=(0.3,\,0.7)$, $R=(1.5,\,2.0)$, $p=(0.5,\,0.5)$ | $y_{\text{vào}}=(1.5,\ 1.4286)$; luồng ra $(1.3286,\ 1.6)$ | khả thi nhưng còn dư $0.1714$ ở cạnh ra 1 (hệ quả FIFO) |

#### 3.4.2 Kiểu điều khiển nút (`node.control`, DAT-NET-12)

| Giá trị | Quy tắc | Tham số | Nhãn |
|---|---|---|---|
| `none` | ưu tiên theo trọng số $p_i=\pi_{\text{class}(i)}\cdot Q_i$; $\pi$ lớn hơn cho đường cấp cao | $\pi_{\text{class}}$ (DAT-PRM-03) | U |
| `stop` | nhánh phụ: $Q_i\leftarrow\kappa_{\text{stop}}Q_i$ | $\kappa_{\text{stop}}\approx0.5$–$0.6$ | U |
| `signal`, chế độ **average** (mặc định) | $Q_i\leftarrow\gamma_iQ_i$ với $\gamma_i=g_i/C$ (DAT-SIG-03) | $g_i,C$ từ §5 | T |
| `signal`, chế độ **explicit** | $\gamma_i(t_k)=\lvert\,G_i\cap[t_k,t_k+\Delta t_c)\rvert/\Delta t_c$ (tỉ lệ xanh trong bước con) | kế hoạch pha, offset (DAT-SIG-01/02) | T |

Chế độ **average** cho năng lực trung bình đúng nhưng **không** cho hiệu ứng pha/offset; kịch bản có phối hợp/làn sóng xanh (SCN-004) **PHẢI** dùng **explicit** (cờ `signal_mode` ở biên dịch kịch bản). Cấp xanh phân số trong bước con đảm bảo tổng năng lực một chu kỳ bằng đúng $g/C$: ví dụ $C=90$ s, $g=27$ s, 1800 PCU/h/làn ⇒ 540 PCU/h/làn; bước con $[25,30)$ s chồng $2$ s lên xanh $[0,27)$ ⇒ $\gamma=0.40$ **(C)**. Trễ tín hiệu ở chế độ average được cộng vào chi phí cạnh cho ASG bằng độ trễ đều Webster (§5.3).

#### 3.4.3 Nạp luồng theo tuyến (path-to-turning, PTT)

ASG trả luồng theo tuyến $f_p=d_{od}\,s_p$ ($s_p$ = `path.share`, DAT-ASG-02; $d_{od}$ = DAT-DEM-02). MOD-TRF đổi sang **tỉ lệ rẽ** và **cường độ nạp** (xấp xỉ “tỉ lệ rẽ chuẩn-tĩnh theo kỷ nguyên”):

$$\beta_{ab}=\frac{\sum_{p:\,(a,b)\in p}f_p}{\sum_{p:\,a\in p}f_p},\qquad
\beta_{a,\text{sink}}=\frac{\sum_{p:\,\mathrm{last}(p)=a}f_p}{\sum_{p:\,a\in p}f_p},\qquad
D_o=\sum_{d}d_{od}\ \ \text{(nạp tại ô gốc ảo của cạnh gốc }o).$$

Mẫu số bằng $0$ ⇒ cạnh không có luồng, $\beta$ để mặc định (chia đều theo năng lực) và không ảnh hưởng. **Hạn chế đã biết (U):** (i) giả định trộn tỉ lệ trong ô — không theo dõi riêng từng tuyến, nên sai khác về độ trễ giữa các tuyến bị bỏ qua; (ii) $\beta$ cập nhật mỗi kỷ nguyên phân bổ (300 s) và khi `EVT-ASG-01` đến, nên phản ứng tuyến mới có độ trễ cỡ một kỷ nguyên; (iii) trong **vùng vi mô** mỗi xe mang danh sách cạnh của tuyến (không dùng $\beta$). **Kết nối tâm vùng:** tâm vùng nối vào mạng bằng cạnh `connector` (DAT-NET-05; không tắc, thời gian tiếp cận cố định) — là “cạnh ảo” nên không có ô CTM và không tính vào VKT.

### 3.5 Hệ số động từ IMP/NET và tính nhất quán của FD

IMP (§8) cung cấp $\phi_q=$ `cap_factor` và $\phi_v=$ `speed_factor` $\in[0,1]$ (DAT-IMP-01/02), `passable` (DAT-IMP-03). NET đặt `status`, `cap_eff` (DAT-NET-10/11). Tham số hiệu dụng của ô:

$$v_f'=\phi_v\,v_f,\qquad q_{\max}'=\phi_q\,q_{\max},\qquad \rho_c'=\frac{q'_{\max}}{v_f'}=\frac{\phi_q}{\phi_v}\,\rho_c,\qquad w'=\frac{q'_{\max}}{\rho_j-\rho_c'}.$$

**Quy tắc thiết kế (U; kiểm bằng TST-UNIT-03 và TST-UNIT-08):** IMP **PHẢI** giữ $\phi_q\le\phi_v$ (năng lực giảm ít nhất bằng tốc độ). Khi đó $\rho_c'\le\rho_c\le\rho_j/2$ nên FD hiệu dụng vẫn hợp lệ ($w'\le v_f'$, §3.2) và CFL không xấu đi. Vi phạm ⇒ E-SIM-012 (ngoài miền hợp lệ). **Phòng thủ:** nếu dữ liệu đưa vào vẫn có $\rho_c'>0.8\rho_j$ thì kẹp $\rho_c'=0.8\rho_j$ và đặt lại $q'_{\max}=v_f'\rho_c'$ (giữ FD lõm). Khi $\phi_v\to0$ thì tốc độ ô chạm sàn $v_{\min}$ (§3.9). `passable=false` ⇒ cạnh được NET đặt `closed` (đóng chảy dần, §3.3.2). Thay đổi tham số chỉ có hiệu lực tại biên bước đồng bộ (G5).

### 3.6 Xe máy, đơn vị PCU và giới hạn của mô hình đồng nhất

**Quy đổi.** Lưu lượng PCU $q_{\mathrm{PCU}}=\sum_k\mathrm{PCE}_k\,q_k$; với tỉ phần theo số xe $s_k$ ($\sum s_k=1$), $\overline{\mathrm{PCE}}=\sum_ks_k\mathrm{PCE}_k$ và $q_{\mathrm{PCU}}=\overline{\mathrm{PCE}}\,q_{\text{veh}}$ (DAT-DEM-03).

| Loại xe (nhãn trong mô hình) | PCE mặc định | Nguồn | Nhãn | Ghi chú |
|---|---|---|---|---|
| xe đạp (`BIKE`) | 0.2 | TCVN 4054:2005, Bảng 2 (EV-031) | W | bỏ qua nếu đường tách riêng xe thô sơ |
| xe máy (`MC`) | 0.3 | TCVN 4054:2005, Bảng 2 (EV-031) | W | dải hiệu chuẩn 0.2–0.35 là **U** |
| xe con (`CAR`) | 1.0 | định nghĩa | T | đơn vị chuẩn |
| xe tải 2 trục, buýt $<25$ chỗ (`TRK2`) | 2.0 | TCVN 4054:2005, Bảng 2 | W | |
| xe tải $\ge3$ trục, buýt lớn (`BUS_L`) | 2.5 | TCVN 4054:2005, Bảng 2 | W | |
| xe kéo moóc, buýt kéo moóc (`TRAILER`) | 4.0 | TCVN 4054:2005, Bảng 2 | W | |

**Lưu ý trung thực (EV-031).** Bảng 2 của TCVN 4054:2005 là hệ số **thiết kế đường** (đồng bằng và đồi), không phải PCE đã hiệu chuẩn cho dòng đô thị Hà Nội; bản trích xuất đã dùng có tiêu đề cột bị lỗi (cột khớp theo thứ tự) nên **phải đối chiếu bản chính** trước khi phát hành. PCE thực phụ thuộc phương pháp đo, mật độ và cơ cấu dòng — dùng làm *giá trị khởi đầu*, hiệu chuẩn lại ở P6 (REQ-N-14).

*Ví dụ cơ cấu minh họa (C; tỉ phần giả định, **không** phải số liệu Hà Nội):* `MC` 0.78, `CAR` 0.15, `BUS_L` 0.02, `TRK2` 0.03, `BIKE` 0.02 ⇒ $\overline{\mathrm{PCE}}=0.498$; $1000$ PCU/h $\leftrightarrow2008$ xe/h; năng lực $1800$ PCU/h/làn $\leftrightarrow3614$ xe/h/làn. **Bẫy GEH:** đối chiếu với đếm xe (đơn vị xe/h, không phải PCU) buộc phải quy đổi bằng cơ cấu dòng; nếu cơ cấu sai $\pm10\%$ ($\overline{\mathrm{PCE}}=0.45$ hay $0.55$), mô hình $1500$ PCU/h so với đếm $3000$ xe/h cho GEH $=5.92$ hay $5.10$ (trong khi đúng cơ cấu cho $0.22$) **(C)** — riêng sai lệch cơ cấu đã đủ làm hỏng tiêu chí GEH $<5$ ⇒ dữ liệu đếm **nên** phân loại xe, và báo cáo kiểm định phải ghi cơ cấu đã dùng.

**Hiện tượng xe máy không có trong CTM đồng nhất:**

| Hiện tượng | Hệ quả với CTM | Giảm nhẹ trong dự án | Nhãn |
|---|---|---|---|
| lách/xếp tầng, chiếm cả bề rộng mặt đường | năng lực theo làn thấp hơn thực tế | $q_{\max}$ hiệu chuẩn theo `road_class` (hấp thụ hiệu ứng ngang; **không** thêm “số làn hiệu dụng” để tránh tham số không định danh được) | U |
| không tuân thủ làn, đi ngược chiều cục bộ | không mô hình hóa | bỏ qua; ghi vào giới hạn báo cáo | U |
| PCE đổi theo cơ cấu dòng | sai hệ thống khi kịch bản đổi cơ cấu mạnh (ví dụ SCN-007 hạn chế xe máy) | cảnh báo ngoài miền hợp lệ (E-SIM-012, mức khuyến nghị) khi $\lvert\Delta\overline{\mathrm{PCE}}\rvert/\overline{\mathrm{PCE}}>15\%$ so với bộ hiệu chuẩn (ngưỡng **U**) và hiệu chuẩn lại | U |
| vượt qua hàng đợi (non-FIFO) | hàng đợi dài, spillback sớm | mô hình nút non-FIFO để dành nếu hiệu chuẩn đòi hỏi (T2) | U |
| đỗ xe, người đi bộ, dừng buýt | giảm năng lực không mô hình | hấp thụ vào $q_{\max}$ hiệu chuẩn | U |

Mọi kết quả giao thông vĩ mô **trước khi hiệu chuẩn** là *định tính* (RISK-03); giao diện PHẢI hiển thị trạng thái hiệu chuẩn (REQ-N-23).


### 3.7 Mô hình vi mô IDM + MOBIL (MOD-TRFM; focus zone; P6)

**Vai trò.** Chỉ chạy trong *focus zone* với ngân sách `micro_vehicle_cap` ([01 §3.5]); mọi kết quả vi mô mang nhãn “ngoài miền hợp lệ” (E-SIM-012) cho tới khi kiểm định (ASM-13). Chủ sở hữu trường: `DAT-TRF-06` (trạng thái xe: vị trí $x$, vận tốc $v$, làn).

#### 3.7.1 IDM — gia tốc nối đuôi (Treiber, Hennecke, Helbing 2000 — T)

$$a_{\mathrm{IDM}}=a\Big[1-\Big(\frac{v}{v_0}\Big)^{\delta}-\Big(\frac{s^{*}}{s}\Big)^{2}\Big],\qquad s^{*}=s_0+\max\Big\{0,\ vT+\frac{v\,\Delta v}{2\sqrt{ab}}\Big\},\qquad \Delta v=v-v_{\text{lead}}.$$

$s$ là khoảng hở đầu–đuôi [m]; $\Delta v>0$ khi đang áp sát. Không có xe dẫn: $s\to\infty$ ⇒ $a_{\mathrm{IDM}}=a[1-(v/v_0)^\delta]$. Cân bằng ($\Delta v=0$, $a_{\mathrm{IDM}}=0$): $s_e(v)=\dfrac{s_0+vT}{\sqrt{1-(v/v_0)^{\delta}}}$ và dòng cân bằng mỗi làn $q_e(v)=\dfrac{v}{s_e(v)+\ell_{\text{veh}}}$.

| Tham số (DAT-PRM-01) | Ý nghĩa | Đơn vị | Miền | Khởi điểm | Nhãn |
|---|---|---|---|---|---|
| $v_0$ | vận tốc mong muốn | m/s | $(3,\,v_{f,\max}]$ | $=v_f$ của cạnh | U |
| $T$ | khoảng cách thời gian an toàn | s | $[0.8,\,2.0]$ | 1.2 | U |
| $a$ | gia tốc tối đa | m/s² | $[0.5,\,2.5]$ | 1.2 | U |
| $b$ | giảm tốc thoải mái | m/s² | $[1.0,\,3.0]$ | 1.8 | U |
| $s_0$ | khoảng hở tối thiểu khi dừng | m | $[1,\,3]$ | 2.0 | U |
| $\delta$ | số mũ gia tốc | – | cố định | 4 | T |
| $\ell_{\text{veh}}$ | chiều dài xe | m | $[3,\,12]$ | 5.0 | U |
| $b_{\max}$ | trần giảm tốc khẩn cấp (kẹp) | m/s² | $[6,\,10]$ | 9.0 | U |

Dải điển hình trong tài liệu gốc (Treiber–Kesting): $T\approx1.0$–$1.6$ s, $a\approx1.0$–$1.5$, $b\approx1.5$–$2.0$ m/s² (T); giá trị khởi điểm trên nằm trong dải đó nhưng là **khởi điểm đô thị chưa hiệu chuẩn (U)**.

*Ví dụ số (C),* $v_0=13.9$, $T=1.2$, $a=1.2$, $b=1.8$, $s_0=2$, $\delta=4$:

| Tình huống | $s^{*}$ [m] | $a_{\mathrm{IDM}}$ [m/s²] |
|---|---|---|
| $v=10$, $\Delta v=0$, $s=30$ | 14.000 | $+0.6172$ |
| $v=10$, $\Delta v=3$ (áp sát), $s=20$ | 24.206 | $-0.8793$ |
| $v=0$, đường trống | 2.000 | $+1.2000$ (= $a$) |
| $v=13.9=v_0$, đường trống | 18.680 | $\approx0$ |
| $v=10$, $\Delta v=0$, $s=s_e(10)=16.362$ | 14.000 | $\approx0$ (cân bằng) |

Dòng cân bằng ($\ell_{\text{veh}}=5$ m): $q_e(10)=1685.2$ xe/h/làn; cực đại $1698.1$ xe/h tại $v=9.27$ m/s; mật độ tắc IDM $\rho_j^{\mathrm{IDM}}=1/(s_0+\ell_{\text{veh}})=142.9$ xe/km **(C)**. **Kiểm tra nhất quán macro–micro (preflight khi bật focus zone, U):** $q_e^{\max}$ và $\rho_j^{\mathrm{IDM}}$ phải nằm trong $\pm10\,\%$ của $q_{\max}$ và $\rho_j$ của CTM cùng lớp đường (ví dụ trên: $-5.7\,\%$ và $-4.8\,\%$ so với $1800$ PCU/h và $150$ PCU/km) — nếu không, biên vùng sẽ tạo nút cổ chai giả; vi phạm ⇒ E-SIM-012.

**Tích phân số.** Euler bán ẩn (đối xứng, ổn định hơn Euler hiện): $v^{k+1}=\max\{0,\ v^{k}+a^{k}\Delta t_\mu\}$, $x^{k+1}=x^{k}+v^{k+1}\Delta t_\mu$, $\Delta t_\mu=0.5$ s (U; $\le1$ s, nhỏ hơn thời gian phản ứng). Ví dụ: $v=10$, $a=0.6172$, $x=100$ ⇒ $v^{+}=10.3086$, $x^{+}=105.1543$ **(C)**. Biến thể đạn đạo (Treiber–Kesting 2013) là phương án nâng cấp nếu thấy sai số vị trí (T). Gia tốc bị kẹp $a\ge-b_{\max}$. Hai xe chồng lấn ($s\le0$) là sự cố số: đếm vào metric, xe sau bị đặt lại $s=s_0$ và run đánh dấu `degraded` (INV-09 giữ hữu hạn).

#### 3.7.2 MOBIL — đổi làn (Kesting, Treiber, Helbing 2007 — T)

Với xe chủ thể $c$, xe theo sau mới $n$ (làn đích), xe theo sau cũ $o$ (làn hiện tại); $a$ là gia tốc IDM trước khi đổi, $\tilde a$ sau khi đổi:

$$\text{An toàn:}\ \ \tilde a_n\ge-b_{\mathrm{safe}};\qquad
\text{Động cơ:}\ \ \underbrace{\tilde a_c-a_c}_{\text{lợi ích bản thân}}+p\big[(\tilde a_n-a_n)+(\tilde a_o-a_o)\big]>\Delta a_{\mathrm{th}}\ (+\,a_{\mathrm{bias}}).$$

| Tham số (DAT-PRM-02) | Ý nghĩa | Đơn vị | Khởi điểm | Nhãn |
|---|---|---|---|---|
| $p$ | độ lịch sự (0 = ích kỷ, 1 = tính đầy đủ lợi ích người khác) | – | 0.3 | U |
| $b_{\mathrm{safe}}$ | giảm tốc tối đa gây cho xe sau | m/s² | 4.0 | T |
| $\Delta a_{\mathrm{th}}$ | ngưỡng lợi ích tối thiểu (chống dao động) | m/s² | 0.1 | T |
| $a_{\mathrm{bias}}$ | thiên lệch làn (keep-right) | m/s² | 0 (đô thị) | U |
| $T_{\mathrm{lc}}$ | thời gian chờ giữa hai lần đổi làn | s | 3.0 | U |

*Ví dụ (C):* xe chủ thể $v=10$; làn hiện tại: xe dẫn $8$ m/s cách $15$ m; làn đích: xe dẫn $11$ m/s cách $40$ m; xe sau mới $v=10$, cách xe chủ thể $20$ m; xe sau cũ $v=10$ cách $20$ m. Gia tốc: $a_c=-1.4298$, $\tilde a_c=+0.7943$; $a_n=0.8466$, $\tilde a_n=0.2905$; $a_o=0.2905$, $\tilde a_o=0.5539$. An toàn: $0.2905\ge-4$ ✓. Động cơ: $2.2241+0.3\times(-0.5561+0.2634)=2.1363>0.1$ ⇒ **đổi làn**. Đổi làn thực thi tức thời ở bước con, sau đó khóa $T_{\mathrm{lc}}$.

#### 3.7.3 Giao diện macro ↔ micro (so khớp thông lượng, flux matching)

Bảo toàn tính theo **PCU**: mỗi xe vi mô loại $k$ mang $\mathrm{PCE}_k$ (§3.6). Điều kiện bất biến ở biên vùng:

$$\sum_{i\in\text{macro}}n_i+\sum_{m\in\text{micro}}\mathrm{PCE}_{k(m)}+a_{\mathrm{in}}\ \text{chỉ đổi do thông lượng đi qua biên ngoài của vùng (INV-01).}$$

$a_{\mathrm{in}}$ là PCU đã rời ô macro thượng lưu nhưng chưa thành xe vi mô (thuộc trạng thái); $b_{\mathrm{out}}$ chỉ là *ngân sách cho phép* (không phải xe) nên **không** nằm trong tổng.

```text
ENTRY (thượng lưu macro → vùng vi mô), mỗi bước con:
    R_zone ← max{ 0 , min{ Q_entry , PCE̅·(g_entry − s0)/(ℓ_veh + s0 + v_ins·T) } − a_in }   # cầu thu nhận vùng báo cho ô macro phía trên
    y_in   ← min{ S_up , R_zone }                                                       # PCU
    a_in   ← a_in + y_in                                                                # bộ tích lũy phần dư (thuộc trạng thái, có trong checkpoint)
    while a_in ≥ PCE(k) for k ← SAMPLE_CLASS(shares, RNG stream "trfm-insert"):          # lấy mẫu loại xe tất định theo seed
          INSERT vehicle(class k, route, x = 0, v = v_ins) ;  a_in ← a_in − PCE(k)
    # v_ins = vận tốc cân bằng theo mật độ ô macro cuối cùng (≤ v_f); chỉ chèn nếu khoảng hở ≥ s0 + v_ins·T

EXIT (vùng vi mô → hạ lưu macro), mỗi bước con:
    b_out ← min{ b_out + R_down , R_down + PCE_max }                                   # ngân sách kiểu token-bucket (không tích trữ vô hạn)
    xe đầu hàng ở biên ra được rời vùng khi b_out ≥ PCE(k):   b_out ← b_out − PCE(k) ;  chuyển PCE(k) vào ô macro hạ lưu
    nếu chưa đủ ngân sách: xe dẫn coi biên là vật cản đứng yên (v_lead = 0, gap = quãng còn lại)  ⇒  hàng đợi hình thành bên trong vùng
```

Ký hiệu: $Q_{\text{entry}}$ năng lực cửa vào [PCU/bước]; $S_{\text{up}}$ cung của ô macro thượng lưu; $g_{\text{entry}}$ khoảng cách từ cửa vào tới đuôi xe vi mô sau cùng [m] (cả cạnh nếu vùng rỗng); $v_{\text{ins}}$ vận tốc chèn; $R_{\text{down}}$ cầu thu nhận của ô macro hạ lưu; $\overline{\mathrm{PCE}}$ trung bình theo cơ cấu (§3.6); $\mathrm{PCE}_{\max}$ lớn nhất trong các loại xe.

Thiết kế này (U) bảo đảm: không xe nào bị tạo/hủy; lấy mẫu loại xe tái lập được (luồng RNG `DAT-PRM-15`); không vượt cầu thu nhận của macro. **Kiểm thử:** TST-UNIT-04 gồm ca bảo toàn qua biên (dư $\le10^{-9}$ PCU) và ca vùng đầy/trống; TST-INV-01 chạy trên ca có focus zone. Ngân sách: số xe vi mô $\le$ `micro_vehicle_cap`; vượt ⇒ E-SIM-007 (từ chối bật hoặc thu nhỏ vùng).

### 3.8 Nhu cầu đi lại (MOD-DEM)

#### 3.8.1 Cấu trúc

$$d_{ij}(t)=T_{ij}\,\lambda(t)\,m_{ij}(t)\ \ [\text{xe/h}],\qquad D_{ij}(t)=\overline{\mathrm{PCE}}\;d_{ij}(t)\ \ [\mathrm{PCU/h}]\ \ (\text{DAT-DEM-02}),\qquad \int_{0}^{24\,\mathrm h}\lambda(t)\,dt=1.$$

$T_{ij}$: số chuyến/ngày từ vùng $i$ tới $j$; $\lambda(t)$: hồ sơ thời gian (DAT-DEM-04; 24 giá trị theo giờ, nội suy tuyến tính, $\ge0$, chuẩn hóa); $m_{ij}(t)$: hệ số kịch bản (DAT-DEM-05); $\overline{\mathrm{PCE}}$ theo cơ cấu dòng (DAT-DEM-03). Hồ sơ mặc định khi chưa có dữ liệu đếm là **hồ sơ giả lập hai đỉnh (U), gắn cờ `VERIFY-BEFORE-USE`**; khi có đếm xe (PIPE-04) thì thay bằng hồ sơ ước lượng từ dữ liệu.

#### 3.8.2 Mô hình hấp dẫn ràng buộc kép và cân bằng Furness (IPF)

$$T_{ij}=a_i\,b_j\,O_i\,D_j\,f(c_{ij}),\qquad a_i=\Big[\sum_j b_jD_jf(c_{ij})\Big]^{-1},\qquad b_j=\Big[\sum_i a_iO_if(c_{ij})\Big]^{-1}.$$

$O_i$ (sản sinh), $D_j$ (thu hút), $c_{ij}$ chi phí tổng quát [phút]; hàm cản $f$: $e^{-\beta c}$ (mặc định), $c^{-\gamma}$, hoặc Tanner $c^{\,n}e^{-\beta c}$ (T). Lặp $a\leftrightarrow b$ đến khi sai số biên tương đối $\le10^{-9}$ (tối đa 100 vòng; vượt ⇒ cảnh báo và dùng nghiệm cuối). **Điều kiện:** $\sum O=\sum D$ — nếu lệch $\le5\,\%$ thì chuẩn hóa $D$ theo $\sum O$ và ghi vào manifest; lệch $>5\,\%$ ⇒ E-DAT-004. $\beta$ (hay $\gamma$) hiệu chuẩn bằng chia đôi sao cho chi phí chuyến trung bình khớp giá trị quan sát (chi phí trung bình đơn điệu giảm theo $\beta$; **U** vì chưa có số liệu).

*Ví dụ (C):* $O=(400,600)$, $D=(500,500)$, $c=\begin{pmatrix}5&15\\15&5\end{pmatrix}$ phút (ma trận viết dòng: $c_{11}=c_{22}=5$, $c_{12}=c_{21}=15$), $f=e^{-0.1c}$. Sau **13 vòng**: $T_{11}=309.7323$, $T_{12}=90.2677$, $T_{21}=190.2677$, $T_{22}=409.7323$; tổng hàng $=(400,\,600)$, tổng cột $=(500,\,500)$ chính xác tới $10^{-6}$; chi phí chuyến trung bình $7.8054$ phút.

#### 3.8.3 Hệ số kịch bản và hạn chế

| Thành phần | Công thức/quy tắc | Giới hạn | Nhãn |
|---|---|---|---|
| Hệ số toàn cục / theo vùng | $m_{ij}(t)=m_{\mathrm{glob}}(t)\,m_{\mathrm{zone}}(i,t)\,m_{\mathrm{zone}}(j,t)$ | $m\in[0,\,3]$; vượt ⇒ E-SIM-001 | U |
| Gián đoạn metro → đường | $d_{ij}^{\mathrm{road}}\leftarrow d_{ij}^{\mathrm{road}}+\Delta_{ij}^{\mathrm{metro}\to\mathrm{road}}$, $\Delta$ từ lựa chọn phương thức (§6) | bảo toàn tổng chuyến | T/U |
| Chuyến nội vùng $T_{ii}$ | **không** nạp lên mạng; không tính vào VKT | KPI-04 bị đánh thấp (ghi vào báo cáo) | U |
| Cầu co giãn theo ngập/thời tiết | **không mô hình hóa**: chuyến không bị hủy khi ngập | NB: hành vi thích ứng của người dân nằm ngoài MVP | U |
| Hạt giống cầu tổng hợp (PIPE-05) | $O_i\propto$ dân số vùng, $D_j\propto$ việc làm/POI; tổng chuyến theo đầu người hiệu chuẩn bằng đếm xe | số liệu giả cho tới khi có nguồn (ASM-12) | U |

### 3.9 Đại lượng dẫn xuất từ trạng thái giao thông

Các công thức dưới đây là **định nghĩa toán học** các đại lượng nền; tên, đơn vị và định nghĩa nghiệp vụ của KPI nằm ở [07]. Với ô $i$: $\rho_i=n_i/(\ell_iL_i)$ [PCU/m/làn], $\rho_i^{\mathrm{crit}}$ mật độ tới hạn của ô (§3.2/§3.5).

| Đại lượng | Công thức | Đơn vị | Dùng cho | Ghi chú |
|---|---|---|---|---|
| Vận tốc ô $v_i$ | $v_f$ nếu $\rho_i\le\rho_i^{\mathrm{crit}}$; ngược lại $\max\{v_{\min},\ w(\rho_j-\rho_i)/\rho_i\}$ | m/s | KPI-06, §5, ASG | $v_{\min}=0.5$ m/s (U) tránh chia cho 0 |
| Thời gian qua cạnh $\tau_e$ | $\sum_{i\in e}L_i/v_i$ | s | DAT-TRF-05, ASG | tức thời (không phải “trải nghiệm”) |
| Hàng đợi $\mathrm{queue}_e$ | độ dài liền kề từ **cuối cạnh** của các ô có $\rho_i>\rho_i^{\mathrm{crit}}$ | m | KPI-10 | DAT-TRF-04 |
| Tràn ngược (spillback) | $\mathrm{queue}_e\ge0.95\,L_e$ | 0/1 | KPI-10 | $\theta_{\mathrm{spill}}=0.95$ (U) |
| TTS (thời gian tổng) | $\sum_k\sum_in_i^{k}\Delta t_c$ (+ thời gian chờ ở ô gốc ảo, báo riêng) | PCU·s | KPI-05 | chia $3600\,\overline{\mathrm{PCE}}$ ⇒ xe·h |
| TTD (quãng đường tổng) | $\sum_k\sum_{i}y_{i\to i+1}^{k}L_i$ | PCU·m | KPI-04 | mỗi lần qua biên ô = một chiều dài ô |
| Trễ trong ô | $\mathrm{TTS}_{\text{ô}}-\sum_k\sum_iy_{i\to i+1}^{k}L_i/v_{f,i}$ | PCU·s | KPI-01 | + trễ ô gốc ảo + trễ đèn (nếu có) |
| Vận tốc mạng trung bình | $\mathrm{TTD}/\mathrm{TTS}_{\text{ô}}$ | m/s | KPI-06 | trọng số theo quãng đường |
| Thời gian hành trình trải nghiệm | $\tau_p(t_0)=\sum_k\tau_{e_k}(t_k)$, $t_{k+1}=t_k+\tau_{e_k}(t_k)$ | s | KPI-02, KPI-03 | tính hậu kỳ trong MOD-MET từ chuỗi $\tau_e(t)$ |
| Chỉ số thời gian di chuyển | $\mathrm{TTI}=\dfrac{\sum d_{od}\,\tau_{od}}{\sum d_{od}\,\tau^{0}_{od}}$ | – | KPI-03 | $\tau^{0}$: hành trình tự do |
| Phát thải (vĩ mô) | $\Delta E_i=\sum_k\mathrm{EF}_k(v_i)\,\dfrac{L_i}{1000}\,\dfrac{s_k\,y_i}{\overline{\mathrm{PCE}}}$ | g CO₂e | KPI-13 | $\mathrm{EF}_k$ theo nhóm vận tốc, DAT-PRM-11 (**U**: bảng giữ chỗ) |

**Trễ đèn ở chế độ average.** Chế độ average (§3.4.2) tạo hàng đợi vật lý chỉ khi bão hòa; trễ đều của đèn đỏ ở cạnh không bão hòa **không** có trong CTM. Vì vậy chi phí cho ASG và trễ KPI-01 cộng thêm trễ đều Webster $d_1$ (§5.3) **chỉ** cho cạnh có $X_e<1$ (khi $X_e\ge1$ hàng đợi do CTM đã tạo trễ — tránh đếm hai lần); cờ này ghi trong manifest.

**Phát thải vi mô.** VSP (Jiménez-Palacios 1999 — T; xe nhẹ chạy xăng): $\mathrm{VSP}=v\,[1.1\,a+9.81\,\mathrm{grade}+0.132]+0.000302\,v^{3}$ [kW/tấn], $v$ [m/s], $a$ [m/s²]. Ví dụ (C): $v=10$, $a=0.5$, độ dốc 0 ⇒ $7.122$; $v=10$, $a=0$ ⇒ $1.622$; $v=10$, $a=-1$ ⇒ $-9.378$; $v=20$, độ dốc $2\%$ ⇒ $8.980$. Hệ số phát thải theo nhóm VSP là bảng **U**; **chưa kiểm chứng** cho xe máy (hệ số khác) nên KPI-13 luôn kèm nhãn “proxy”. Giới hạn của EF theo vận tốc trung bình: bỏ qua phát thải do tăng/giảm tốc (bất đẳng thức Jensen) — đánh thấp phát thải ở dòng dừng–đi.

### 3.10 Miền hợp lệ, giới hạn và móc kiểm thử của §3

| Hạng mục | Miền hợp lệ / điều kiện | Khi vi phạm | Kiểm thử |
|---|---|---|---|
| CTM | CFL $\le1$ (thiết kế $\le0.9$); $L_c\ge50$ m; FD nhất quán; $v_f\le v_{f,\max}$ khai báo; dòng $\ge0$ | E-SIM-004 (runtime), E-SIM-012 (preflight), E-DAT-004 | TST-UNIT-03, TST-INV-02, TST-INV-06, TST-INV-07 |
| Bảo toàn xe/PCU | dư tương đối $\le10^{-9}$ (gồm ô gốc ảo và vùng vi mô) | E-VAL-001 → rollback R1/R2 | TST-INV-01, TST-GOLD-02 |
| Sóng sốc/quạt giãn | khớp vận tốc Rankine–Hugoniot (§3.2) | – | TST-MMS-01, TST-MMS-02 |
| Hội tụ lưới/thời gian | bậc quan sát §3.3.5 | – | TST-CONV-01, TST-CONV-02 |
| IDM/MOBIL | $v\ge0$, $s>0$, $\Delta t_\mu\le1$ s; chỉ dòng giống ô tô; nhất quán FD macro $\pm10\,\%$ | E-SIM-012 (nhãn ngoài miền hợp lệ) | TST-UNIT-04 |
| Nhu cầu | $\sum O\approx\sum D$ ($\le5\,\%$); IPF hội tụ; $m\in[0,3]$ | E-DAT-004, E-SIM-001 | TST-UNIT-16, TST-UNIT-09 |
| PCE/cơ cấu | $\lvert\Delta\overline{\mathrm{PCE}}\rvert/\overline{\mathrm{PCE}}\le15\,\%$ so với bộ hiệu chuẩn (U) | E-SIM-012 (khuyến nghị) | TST-VAL-01, TST-VAL-02 |
| Tín hiệu | average: câu hỏi trung bình; offset/làn sóng xanh ⇒ explicit | E-SIM-001 (cấu hình sai) | TST-UNIT-06 |

**Không mô hình hóa trong T1 (khai báo trung thực, REQ-N-23):** người đi bộ, đỗ xe, dừng đỗ buýt, tai nạn ngẫu nhiên (chỉ có thông qua sự kiện kịch bản), ảnh hưởng của mưa lên $v_f$ (chỉ ngập sâu mới đổi tham số qua IMP), lách/xếp tầng xe máy mức làn, thay đổi giờ khởi hành nội sinh. Các hạn chế này PHẢI hiển thị cùng kết quả (E2E-08).


---

## 4. Phân bổ luồng và lý thuyết trò chơi

**Phạm vi.** `MOD-ASG` (pos 9, P2), `MOD-GAME` (P5–P10), `MOD-OPT` (§11). Yêu cầu: REQ-F-11, REQ-F-28; ADR-024, ADR-043. Thứ tự triển khai cố định: Wardrop/MSA → động + MPC → Stackelberg → Bayesian → MFG → cooperative; **không** bật bước sau khi bước trước chưa qua test.

### 4.1 Cân bằng người dùng (Wardrop) và hàm chi phí BPR

| Ký hiệu | Ý nghĩa | Đơn vị |
|---|---|---|
| $G=(N,A)$ | mạng đường (đồ thị có hướng) | – |
| $W,\ d_w$ | tập cặp OD; nhu cầu của cặp $w$ | –; PCU/h |
| $P_w,\ f_p\ge0$ | tập đường đi và lưu lượng đường đi $p$ | –; PCU/h |
| $x_a=\sum_p\delta_{ap}f_p$ | lưu lượng cạnh $a$ ($\delta_{ap}=1$ nếu $a\in p$) | PCU/h |
| $t_a(x_a)$ | chi phí (thời gian) cạnh | s |
| $C_p=\sum_a\delta_{ap}t_a$ | chi phí đường đi | s |

**BPR** (Bureau of Public Roads 1964; T): $t_a(x)=t_a^{0}\big[1+\alpha\,(x/c_a)^{\beta}\big]$, với $t_a^{0}=L_a/v_{f,a}$, $c_a=Q_a^{\mathrm{eff}}$ (§3.5), mặc định $\alpha=0.15$, $\beta=4$ (DAT-PRM-05; hiệu chuẩn theo số đếm, §12).

**Nguyên lý Wardrop (UE).** Với mọi $w$: $f_p>0\Rightarrow C_p=\pi_w:=\min_{q\in P_w}C_q$ (mọi đường được dùng có chi phí bằng nhau và nhỏ nhất). Tương đương bất đẳng thức biến phân $\sum_a t_a(x^*_a)(x_a-x^*_a)\ge0\ \forall x\in\mathcal X$ (T).

**Bài toán Beckmann** (T): $\min_{x}\ Z(x)=\sum_a\int_0^{x_a}t_a(s)\,ds$ với ràng buộc $\sum_{p\in P_w}f_p=d_w$, $f_p\ge0$. Điều kiện bậc nhất của $Z$ chính là UE; nếu $t_a$ liên tục, tăng chặt, tách biến ⇒ $Z$ lồi chặt theo $x$ ⇒ **lưu lượng cạnh duy nhất**, lưu lượng đường đi **không** duy nhất. Với BPR: $\int_0^{x}t_a\,ds=t_a^{0}\Big[x+\dfrac{\alpha\,x^{\beta+1}}{(\beta+1)\,c_a^{\beta}}\Big]$.

**Ví dụ BPR (C)** ($t^0=60$ s, $c=1800$ PCU/h, $\alpha=0.15$, $\beta=4$):

| $x$ (PCU/h) | $t(x)$ (s) | chi phí biên $t^{m}(x)$ (s) | $Z(x)$ |
|---|---|---|---|
| 900 | 60.562 | 62.812 | 54 101.2 |
| 1800 | 69.000 | 105.000 | 111 240.0 |
| 2700 | 105.562 | 287.812 | 186 603.8 |

**Miền hợp lệ.** BPR là mô hình **tĩnh**, các cạnh độc lập, không có tràn ngược ⇒ chỉ dùng cho khởi tạo, ca kiểm chứng (Braess, Pigou, 2-link), hiệu chuẩn và sàng lọc nhanh. Trong vòng lặp mô phỏng, chi phí cạnh lấy từ `MOD-TRF` (§4.2).

### 4.2 Phân bổ gần-động trong vòng lặp (`MOD-ASG`, pos 9)

Hai thang thời gian: **cập nhật đường đi** (nặng) mỗi kỷ nguyên 300 s (5 bước đồng bộ) hoặc khi có sự kiện topology/nhu cầu; **làm mới tỉ lệ rẽ** (nhẹ) mỗi $\Delta\tau$. Chi phí cạnh lấy từ DAT-TRF-05 đã commit (trễ một bước, C6).

```text
procedure ASG_STEP(k, t):                                         # pos 9, ghi STAGED
  if k mod 5 = 0  or  topology_event(EVT-NET-01/02/03)  or  demand_jump(EVT-SCN-02):      # kỷ nguyên 300 s hoặc sự kiện
      for each edge a:  c̄_a ← (1−η)·c̄_a + η·τ_a ;  if edge a closed: c̄_a ← +∞             # η = 0.5 (U)
      dirty ← { origin o : some edge on o's current tree changed cost by > δ_c (10 %, U) or topology event }
      for each o in dirty:
          tree ← SHORTEST_PATH_TREE(o, c̄)                                                  # Dijkstra biên dịch (ASM-24)
          for each destination d with demand d_od > 0:
              p* ← tree path(o→d) ; add p* to P_od if new (|P_od| ≤ K_max = 20 ; bỏ đường ít dùng nhất)
              θ ← max(1/n_od, θ_min) ; n_od ← n_od + 1                                      # θ_min = 0.1 (U)
              for p in P_od:  s_p ← (1−θ)·s_p + θ·1[p = p*]
          on topology event: n_od ← 2                                                       # khởi động lại bước giảm dần
      gap ← Σ_p f_p (C_p − π_w) / Σ_p f_p C_p                                              # “excess-cost gap” (DAT-ASG-03)
  refresh β_{a→b} from { s_p , d_od(t) }                                                    # công thức bên dưới, mỗi Δτ
  stage  P_od (DAT-ASG-01), s_p (DAT-ASG-02), gap (DAT-ASG-03), c̄_a (DAT-ASG-04)
```

**Từ chia sẻ đường đi sang tỉ lệ rẽ** (đầu vào của nút CTM, §3.4). Với cạnh vào $a$ và cạnh ra $b$ cùng nút: $x^{turn}_{ab}=\sum_w d_w\sum_{p\in P_w:\,(a,b)\in p}s_p$; lưu lượng kết thúc hành trình tại $a$: $x^{end}_a=\sum_w d_w\sum_{p:\,\mathrm{last}(p)=a}s_p$;

$$\beta_{a\to b}=\frac{x^{turn}_{ab}}{\sum_{b'}x^{turn}_{ab'}+x^{end}_a},\qquad \beta_{a\to\mathrm{sink}}=\frac{x^{end}_a}{\sum_{b'}x^{turn}_{ab'}+x^{end}_a}.$$

Mẫu số bằng 0 (không có luồng) ⇒ chia theo năng lực các cạnh ra hợp lệ (quy ước tất định). Tỉ lệ rẽ giữ không đổi trong một bước đồng bộ (ADR-041).

**Đo độ hội tụ.** $\mathrm{gap}\ge0$, bằng 0 khi mọi đường dùng đều tối ưu. Trong vòng lặp, `gap` sau ổn định (≥3 kỷ nguyên kể từ sự kiện cuối) được dùng làm *proxy* sai số phân bổ cho MOD-VAL với ngân sách 0.5 % trong 1.5 % của giao thông (phân chia **U**: CTM 1.0 %, ASG 0.5 %); vượt ngưỡng ⇒ INV-03 đỏ ⇒ rollback R1 với tác động riêng của ASG là $\theta_{\min}\leftarrow\theta_{\min}/2$. E-SIM-005 chỉ được phát ở **chế độ tĩnh** (§4.3) khi vượt số vòng lặp tối đa.

### 4.3 Thuật toán tĩnh: AON, MSA, Frank–Wolfe

Dùng cho khởi tạo (`city init`), ca golden, hiệu chuẩn và sàng lọc (§4.5.2).

- **All-or-nothing (AON):** nạp toàn bộ $d_w$ lên đường ngắn nhất theo chi phí hiện tại ⇒ lưu lượng $y$.
- **MSA** (Sheffi–Powell 1982; T): $x^{k+1}=x^{k}+\lambda_k\,(y^{k}-x^{k})$ với $\lambda_k=1/k$, $x^0=0$ (vòng 1 là AON theo chi phí tự do). Hội tụ nhưng chậm.
- **Frank–Wolfe:** cùng hướng $y^k$ nhưng $\lambda_k=\arg\min_{\lambda\in[0,1]}Z\big(x^k+\lambda(y^k-x^k)\big)$, giải bằng chia đôi trên đạo hàm; hội tụ dưới tuyến tính (zig-zag gần nghiệm); biến thể conjugate-FW là hướng nâng cấp (T).
- **Relative gap:** $\mathrm{RG}(x)=\dfrac{\sum_ax_at_a(x_a)-\sum_ay_at_a(x_a)}{\sum_ay_at_a(x_a)}\ge0$, bằng 0 tại UE. Ngưỡng khởi điểm: $\mathrm{RG}\le10^{-4}$ cho khởi tạo/hiệu chuẩn, $\le10^{-3}$ cho ca golden; tối đa 200 vòng (**U**); vượt ⇒ E-SIM-005.

**Ví dụ hai đường (C).** $t^0=(10,15)$ s, $c=(2000,3000)$ PCU/h, $D=4000$ PCU/h, BPR chuẩn. Nghiệm UE chính xác (chia đôi): $x_1=2712.651$, $x_2=1287.349$, $t=15.076$ s. MSA ($\lambda_k=1/k$) sau 2000 vòng: $x_1=2712.000$, $\mathrm{RG}=1.07\times10^{-4}$. Frank–Wolfe với tìm kiếm tuyến chính xác đạt nghiệm ngay vòng 1 (suy biến do chỉ có hai đường).

**Chi phí tính toán.** Dijkstra heap nhị phân $O\big((|A|+|N|)\log|N|\big)$ mỗi gốc; một kỷ nguyên tốn $T_{ASG}\approx K\cdot R\cdot E\log_2V$ ($R$ gốc, $K$ ≤ 20 là ngân sách đường/lần lặp; [01 §12.2]). Biện pháp bắt buộc: thư viện đường ngắn biên dịch (P2-SIM-02), warm-start từ kỷ nguyên trước, gom OD theo zone, tính lại lười (tập `dirty` ở §4.2).

### 4.4 Tối ưu hệ thống, định giá biên và Price of Anarchy

**SO:** $\min_x\sum_ax_a\,t_a(x_a)$; điều kiện tối ưu = UE theo **chi phí biên** $t_a^{m}(x)=t_a+x\,t_a'(x)$; với BPR: $t^{m}_a=t_a^{0}\big[1+\alpha(\beta+1)(x/c_a)^{\beta}\big]$. **Phí Pigou:** thu phí $\tau_a=x_a^{SO}t_a'(x_a^{SO})$ trên cạnh $a$ làm UE trùng SO (T).

**Price of Anarchy:** $\mathrm{PoA}=\dfrac{C(x^{UE})}{C(x^{SO})}\ge1$, $C(x)=\sum_ax_at_a(x_a)$. **Cận lý thuyết** (Roughgarden–Tardos 2002; Roughgarden 2003; T) cho bài toán **tĩnh, tách biến, người đi vô hạn nhỏ** với độ trễ là đa thức bậc $\le p$ hệ số không âm: $\mathrm{PoA}\le\Big[1-\dfrac{p}{(p+1)^{(p+1)/p}}\Big]^{-1}$.

| Bậc $p$ | 1 | 2 | 3 | 4 (BPR $\beta=4$) |
|---|---|---|---|---|
| Cận PoA (C) | 1.3333 | 1.6258 | 1.8956 | 2.1505 |

Cận này **không** áp dụng cho kết quả mô phỏng CTM (động, có tràn ngược); với mô phỏng chỉ báo cáo **PoA thực nghiệm** (tỉ số hai lần chạy cùng seed) kèm CI.

**Ca kinh điển (C).**

| Ca | Thiết lập | UE | SO | Tỉ số |
|---|---|---|---|---|
| Pigou | độ trễ $x$ và hằng 1; tổng luồng 1 | 1.0000 | 0.7500 tại $x=0.5$ | 4/3 (đạt cận $p=1$) |
| Pigou + phí | phí $\tau=0.5$ trên cạnh biến | $x=0.5$ ⇒ UE $=$ SO | 0.7500 | 1 |
| Braess | $N=4000$; cạnh $x/100$ và hằng 45; đường tắt chi phí 0 | trước: 65.0; sau mở đường tắt: 80.0 (phút/xe) | 64.6875 (luồng $f_1=f_2=1750$, đường tắt $f_3=500$) | PoA(sau) $=80/64.6875=1.2367$; tỉ số “nghịch lý” UE sau/UE trước $=80/65=1.2308$ |
| Hai đường BPR | số liệu §4.3 | TSTT $=60\,305.2$ tại $x_1=2712.651$ | TSTT $=53\,886.9$ tại $x_1=1985.631$ | 1.1191 |

TSTT tính theo PCU·s/h. Braess: khi mở đường tắt, mọi xe đi theo tuyến $s\to A\to B\to t$ có chi phí $4000/100+0+4000/100=80>65$ — mở thêm đường làm **xấu đi** (TST-MMS-05, TST-GOLD-01). **Lưu ý SO:** 65 *không* phải SO của mạng có đường tắt — chi phí biên của tuyến $s\to A\to B\to t$ ở phân bổ 2000/2000 là $2\cdot20+0+2\cdot20=80<85$ (chi phí biên hai tuyến còn lại) nên SO chuyển một phần luồng sang đường tắt; tối ưu giải tích $u=f_3/2=250$ cho tổng chi phí $260\,000-10u+0.02u^2=258\,750$, tức **64.6875 phút/xe**, khớp bộ tối ưu số **(C)**. Hai con số hay bị nhầm: 65 là UE của mạng *không* có đường tắt (đúng bằng chi phí khi người dẫn đóng đường tắt, §4.5.2), 64.6875 là SO của mạng *có* đường tắt.

### 4.5 Bộ trò chơi theo ADR-024

| # | Trò chơi | Cấp | Người chơi và chiến lược | Khái niệm lời giải | Phase | Module | Mục |
|---|---|---|---|---|---|---|---|
| 1 | Wardrop (congestion game, potential game) | vĩ mô | người đi vô hạn nhỏ; chọn tuyến | UE | P2 | MOD-ASG | §4.1–§4.3 |
| 2 | UE vs SO, PoA | vĩ mô | điều phối viên so sánh | SO, PoA | P5 | MOD-GAME | §4.4 |
| 3 | Trò chơi động + MPC | vĩ mô | nhà quy hoạch; dòng giao thông | receding horizon + động lực UE | P5 | MOD-GAME, MOD-OPT | §4.5.1 |
| 4 | Stackelberg (bilevel) | vĩ mô | nhà quy hoạch (dẫn); người đi (theo) | SE | P5 | MOD-GAME | §4.5.2 |
| 5 | Bayesian (informed/uninformed) | vĩ mô theo cohort | hai loại người đi | BNE hai lớp | P6 | MOD-ASG, MOD-POP | §4.5.3 |
| 6 | Mean-field game | vĩ mô (ứng viên) | quần thể liên tục | MFE (HJB–FP) | P10 (tùy chọn) | MOD-GAME | §4.5.4 |
| 7 | Cooperative (Shapley) | vĩ mô (ứng viên) | quận/cơ quan chia sẻ chi phí | Shapley, core | P10 (tùy chọn) | MOD-GAME | §4.5.5 |
| 8 | MOBIL, nhường đường (chicken), QRE | vi mô | xe liền kề | chiến lược hỗn hợp, QRE | P6 / sau G2 | MOD-TRFM | §3.7, §4.5.6 |

#### 4.5.1 Trò chơi động và MPC

Cấu trúc: nhà quy hoạch chọn điều khiển $u_j\in\mathcal U$ (kế hoạch đèn, đóng đường có hạn mức); người đi phản ứng qua động lực chọn tuyến của §4.2 (một dạng *route-swapping dynamics*; dạng liên tục tương đương là replicator $\dot f_p=\kappa f_p(\bar C_w-C_p)$ với $\bar C_w=\sum_p f_pC_p/d_w$, điểm dừng là UE; T). Bài toán receding-horizon:

$$\min_{u_{0:H-1}}\ \sum_{j=0}^{H-1}\ell(\hat x_j,u_j)+\ell_T(\hat x_H)\quad\text{s.t.}\ \hat x_{j+1}=\hat f(\hat x_j,u_j,d_j),\ \ u_j\in\mathcal U,$$

áp dụng $u_0$ (dưới dạng **đề xuất** đi qua `MOD-INT` và shield, [01 §10]), dịch cửa sổ và giải lại; $\hat f$ là mô hình thay thế rẻ (BPR hoặc CTM thu gọn). Chi tiết thuật toán và giới hạn: §11.4.

#### 4.5.2 Stackelberg (bilevel)

$$\min_{u\in\mathcal U}\ J\big(u,x^{*}(u)\big)\qquad\text{s.t.}\ x^{*}(u)\in\arg\min_{x\in\mathcal X(u)}Z(x;u)\ \ (\text{UE phản ứng}).$$

Bài toán không lồi và NP-khó tổng quát (T). Thuật toán MVP: **sàng lọc rời rạc** trên tập ứng viên nhỏ rồi xác nhận bằng mô phỏng đầy đủ.

```text
procedure STACKELBERG_SCREEN(U_cand, J, k_top = 5):
  U ← { u ∈ U_cand : INT_LIMITS(u) và SHIELD(u) hợp lệ }            # tập ≤ 32 ứng viên (U)
  for u in U (song song, 1 worker/ứng viên):
       x*(u) ← UE_STATIC(network ⊕ u, warm_start = x*(∅)) ;  Ĵ(u) ← J(x*(u))      # §4.3
  U_top ← k_top ứng viên có Ĵ nhỏ nhất
  for u in U_top:  chạy mô phỏng đầy đủ với CÙNG seed baseline (common random numbers) ⇒ J_sim(u) ± CI
  return argmin J_sim nếu khoảng tin cậy tách khỏi baseline; ngược lại “không cải thiện có ý nghĩa”
```

**Ví dụ (C).** Braess: người dẫn có thể đóng đường tắt: $J(\text{mở})=80$, $J(\text{đóng})=65$ ⇒ cải thiện $15/80=18.75\,\%$; người dẫn nên **bỏ** đường tắt. Mục tiêu đa tiêu chí dùng ε-constraint/NSGA-II (§11.5); khi tầng dưới ≈ mô phỏng CTM, dùng metaheuristic có ngân sách mô phỏng cố định.

#### 4.5.3 Bayesian: informed/uninformed và khuếch tán thông tin (ADR-043)

Niềm tin ở **mức cohort** $c$ (mặc định: zone gốc), không theo từng tác tử (chỉ trong focus zone). Tỉ lệ người đã biết tin $I_c(t)\in[0,1]$ theo mô hình SI (Kermack–McKendrick; T):

$$\dot I_c=\beta_c\,I_c(1-I_c)\ \Rightarrow\ I_c(t)=\frac{I_0e^{\beta t}}{1-I_0+I_0e^{\beta t}},\qquad t_{50}=\frac1\beta\ln\frac{1-I_0}{I_0},\quad t_{90}=\frac1\beta\ln\frac{9(1-I_0)}{I_0}.$$

Sự kiện phát tin (cảnh báo ngập, đóng đường chính thức) là bước nhảy $I_c\leftarrow\max\{I_c,\ I_{alert}\}$ (đúng dạng $g$ ở §2.1). Ví dụ (C): $\beta=0.05$/phút, $I_0=0.01$ ⇒ $I(30)=0.0433$, $I(60)=0.1687$, $I(120)=0.8030$, $t_{50}=91.90$ phút, $t_{90}=135.85$ phút.

**Phân bổ hai lớp.** Lớp *informed* (tỉ lệ $I_c$) phản ứng theo chi phí hiện thời (UE trên tải nền); lớp *uninformed* theo thói quen: chia sẻ cố định $s^{hab}_p$ lấy từ cân bằng trước sự kiện, cập nhật chậm. Chia sẻ hiệu dụng $s_p=I_c\,s^{inf}_p+(1-I_c)\,s^{hab}_p$ đi vào tỉ lệ rẽ (§4.2). Cân bằng Bayes–Nash theo nghĩa mỗi loại phản ứng tối ưu với **phân phối loại** của những người còn lại; thuật toán: (1) $x^U$ từ $s^{hab}$; (2) giải UE cho nhu cầu informed $I_cd$ với tải nền $x^U$ (MSA/FW).

**Ví dụ giá trị thông tin (C).** Cùng mạng hai đường nhưng đường 1 mất một nửa năng lực ($c_1=1000$); 80 % người uninformed quen dùng đường 1:

| Tỉ lệ informed $I$ | $x_1$ | $x_2$ | $t_1$ (s) | $t_2$ (s) | TSTT | so với $I=0$ |
|---|---|---|---|---|---|---|
| 0 | 3200.0 | 800.0 | 167.286 | 15.011 | 547 326 | – |
| 0.25 | 2400.0 | 1600.0 | 59.766 | 15.182 | 167 731 | −69.4 % |
| 0.50 | 1600.0 | 2400.0 | 19.830 | 15.922 | 69 940 | −87.2 % |
| 0.75 | 1426.9 | 2573.1 | 16.218 | 16.218 | 64 871 | −88.1 % |
| 1.00 | 1426.9 | 2573.1 | 16.218 | 16.218 | 64 871 | −88.1 % |

Lợi ích bão hòa khi lớp informed đủ lớn để cân bằng hai đường. Đây là đồ chơi tĩnh minh họa cơ chế; tham số hành vi $\beta_c$, $s^{hab}$ là **U** và không phải khẳng định về hành vi người dân Hà Nội.

#### 4.5.4 Mean-field game (nghiên cứu, P10, tùy chọn)

Quần thể liên tục mật độ $m(t,x)$, hàm giá trị $u(t,x)$, Hamiltonian $H$ (Lasry–Lions 2007; T):

$$-\partial_tu-\nu\,\partial_{xx}u+H\big(x,\partial_xu,m\big)=0,\qquad \partial_tm-\nu\,\partial_{xx}m-\partial_x\!\big(m\,\partial_pH(x,\partial_xu,m)\big)=0,$$

$u(T,\cdot)=u_T$, $m(0,\cdot)=m_0$ (HJB ngược thời gian, Fokker–Planck xuôi thời gian). Giải bằng sai phân hữu hạn + lặp điểm bất động có giảm chấn (fictitious play); duy nhất nghiệm dưới điều kiện đơn điệu Lasry–Lions. Ứng dụng: sơ tán, chọn giờ khởi hành tại nút cổ chai (Vickrey). **Không** thuộc MVP; tiêu chí nghiệm thu khi vào P10: $\int m\,dx=1$ tại mọi thời điểm (sai số $\le10^{-9}$) và phần dư điểm bất động giảm đơn điệu trên ca 1D.

#### 4.5.5 Cooperative: Shapley value (P10, tùy chọn)

$$\phi_i(v)=\sum_{S\subseteq N\setminus\{i\}}\frac{\lvert S\rvert!\,(n-\lvert S\rvert-1)!}{n!}\Big[v(S\cup\{i\})-v(S)\Big].$$

Chính xác với $n\le10$; lớn hơn dùng lấy mẫu hoán vị Monte Carlo (sai số chuẩn $\sigma/\sqrt M$). Dùng để chia sẻ lợi ích/chi phí của đầu tư chung (ví dụ SCN-008 bơm/thoát nước) giữa các quận — chỉ hỗ trợ quyết định (NB-15).

**Ví dụ (C).** Ba quận, $v(\{i\})=0$, $v(\{1,2\})=60$, $v(\{1,3\})=50$, $v(\{2,3\})=40$, $v(\{1,2,3\})=100$ ⇒ $\phi=(38.333,\ 33.333,\ 28.333)$, $\sum\phi=100=v(N)$ (hiệu quả); thuộc **core** vì $\phi_1+\phi_2=71.7\ge60$, $\phi_1+\phi_3=66.7\ge50$, $\phi_2+\phi_3=61.7\ge40$.

#### 4.5.6 Trò chơi vi mô: nhường đường (chicken) và QRE (sau G2)

Hai xe tới nút không đèn, mỗi xe chọn *Đi* hoặc *Nhường*. Lợi ích hàng–cột (ví dụ **minh họa**, U): (Đi,Đi) $=-10$ (va chạm); (Đi,Nhường) $=+1$; (Nhường,Đi) $=0$; (Nhường,Nhường) $=-0.2$ (cả hai chờ). Chiến lược hỗn hợp đối xứng: xác suất nhường $q^*$ làm đối phương dửng dưng:

$$q^{*}=\frac{u_{YG}-u_{GG}}{(u_{GY}-u_{GG})-(u_{YY}-u_{YG})}=\frac{0-(-10)}{(1+10)-(-0.2-0)}=0.8929.$$

Xác suất va chạm $(1-q^*)^2=1.15\,\%$, giá trị kỳ vọng $-0.1786$ (C). **QRE** (McKelvey–Palfrey 1995; T): $\sigma_i(a)\propto\exp\{\lambda\,U_i(a,\sigma_{-i})\}$, $\lambda$ = độ hợp lý; nghiệm duy nhất vì $\Delta U(q)$ giảm theo $q$ (giải bằng chia đôi):

| $\lambda$ | 0.5 | 2 | 10 | 100 |
|---|---|---|---|---|
| $q$ | 0.7222 | 0.8240 | 0.8754 | 0.8910 |
| $P(\text{va chạm})$ | 7.72 % | 3.10 % | 1.55 % | 1.19 % |

$\lambda\to\infty$ hội tụ về NE hỗn hợp (1.15 %) (C). Mô hình này chỉ cho **focus zone**, kích hoạt sau G2 và sau khi hiệu chuẩn lợi ích từ quan sát; trước đó nhãn “ngoài miền hợp lệ”.

### 4.6 Miền hợp lệ, hạn chế và test hooks (§4)

| Hạn chế | Hệ quả | Xử lý |
|---|---|---|
| BPR tĩnh, không tràn ngược | sai lệch trong tắc nghẽn nặng | chỉ dùng khởi tạo/ca thử; vòng lặp dùng chi phí CTM |
| Chi phí tức thời, lọc mũ $\eta$ | trễ phản ứng, dao động | $\theta\ge\theta_{\min}$ có giảm chấn; R1 giảm $\theta_{\min}$ |
| Chia sẻ đường đi chung theo OD, xe không mang danh tính tuyến | không bắt hành vi phụ thuộc điểm đến trong hàng đợi | CTM đa hàng hóa (U) |
| Cận PoA chỉ cho mô hình tĩnh | không suy ra cho CTM | báo cáo PoA thực nghiệm kèm CI |
| Tham số hành vi ($\beta_c$, $s^{hab}$, lợi ích chicken) | không có số liệu Hà Nội | nhãn U; hiệu chuẩn ở P6/G2 |
| MFG, Shapley | nghiên cứu/tùy chọn | không nằm trong G1–G3 |

| Mục kiểm tra | Test |
|---|---|
| Braess (UE trước/sau đường tắt) | TST-MMS-05, TST-GOLD-01 |
| Pigou và cận PoA | TST-MMS-06 |
| UE hai đường BPR (so với nghiệm giải tích) | TST-MMS-09 |
| BPR, AON/MSA/FW đơn vị | TST-UNIT-05 |
| Giảm gap theo vòng lặp (ngưỡng RG) | TST-CONV-03 |
| Bảo toàn lưu lượng tại nút (phân bổ) | TST-INV-12 |
| Xác định (tie-breaking đường ngắn nhất theo ID) | TST-DET-01 |


---

## 5. Tín hiệu giao thông (MOD-SIG, pos 10)

**Phạm vi.** Tier T1, P2 (kế hoạch cố định/Webster, bắt buộc), P5 (max-pressure và phối hợp tuyến — tùy chọn). Yêu cầu: REQ-F-12. Dữ liệu: DAT-SIG-01 (kế hoạch: chu kỳ, chia pha), DAT-SIG-02 (trạng thái pha), DAT-SIG-03 (tỉ lệ xanh $\gamma$), tham số DAT-PRM-09. Đọc: DAT-TRF-04 (hàng đợi, **trễ một bước** — ADR-041), DAT-INT (can thiệp “đổi kế hoạch tín hiệu”). **Móc kiểm thử:** TST-UNIT-06, TST-MMS-08, TST-INV-07, TST-GOLD-02; kịch bản SCN-004. Tiêu thụ: MOD-TRF áp $\gamma_i$ vào năng lực $Q_i$ ở nút có `node.control = signal` (§3.4.2).

### 5.1 Biến, ràng buộc và tham số

| Ký hiệu | Ý nghĩa | Đơn vị | Nguồn / nhãn |
|---|---|---|---|
| $C$ | chu kỳ | s | DAT-SIG-01; $C_{\min}\le C\le C_{\max}$ (40–120 s; **U**) |
| $G_i,\ a,\ r$ | xanh hiển thị của pha $i$; vàng; toàn đỏ | s | $a=3$, $r=1$–2 (**U**, chưa đối chiếu quy chuẩn VN) |
| $l_i$ | thời gian mất mát của pha $i$ (khởi động + dọn nút) | s | $l_i\approx3$–4 (**U**); $L=\sum_il_i$ |
| $g_i$ | **xanh hiệu dụng** $=G_i+a-l_i$ | s | dùng cho năng lực |
| $s_i$ | lưu lượng bão hòa của nhóm làn | PCU/h | DAT-PRM-09; khởi điểm 1800 PCU/h/làn (**U**, hiệu chuẩn P6) |
| $q_i$ | lưu lượng tới | PCU/h | DAT-TRF-02 (trễ 1 bước) |
| $y_i=q_i/s_i$ | tỉ số lưu lượng của nhóm làn; $Y=\sum_{\varphi}\max_{i\in\varphi}y_i$ (pha tới hạn) | – | T |
| $\lambda_i=g_i/C$ | tỉ lệ xanh $=\gamma_i$ (DAT-SIG-03) | – | T |
| $c_i=s_i\lambda_i$ ; $X_i=q_i/c_i=y_i/\lambda_i$ | năng lực; độ bão hòa | PCU/h ; – | T |
| $g_{\min}$ | xanh tối thiểu (người đi bộ, dọn nút) | s | 7–10 (**U**) |

Ràng buộc kế hoạch (PHẢI, kiểm khi nạp và khi can thiệp): $g_i\ge g_{\min}$; $\sum_i(G_i+a+r)=C$; $C\in[C_{\min},C_{\max}]$; thay đổi một lần can thiệp $\lvert\Delta G_i\rvert\le10$ s và $\lvert\Delta C\rvert\le15$ s (giới hạn an toàn của shield, **U**); vi phạm ⇒ `MOD-INT` từ chối (E-SIM-008). Cấu hình pha không hợp lệ (xung đột, thiếu pha) ⇒ E-SIM-001.

### 5.2 Kế hoạch cố định theo Webster

$$C_o=\frac{1.5\,L+5}{1-Y},\qquad g_i=\frac{y_i}{Y}\,(C_o-L)\quad(\text{pha }i\ \text{tới hạn}),\qquad X=\frac{Y\,C_o}{C_o-L}\ \ (\text{bằng nhau ở mọi pha tới hạn}).$$

**Nguồn gốc (T):** Webster (1958) — công thức $C_o$ xấp xỉ chu kỳ làm cực tiểu trễ trung bình của hai thành phần $d_1+d_2$ (§5.3); chia xanh tỉ lệ $y_i/Y$ **cân bằng độ bão hòa** giữa các pha. **Miền hợp lệ:** $Y<1-\dfrac{1.5L+5}{C_{\max}}$ (ví dụ $L=12$, $C_{\max}=120$ ⇒ $Y<0.808$ **(C)**); ngoài miền, $C_o>C_{\max}$ ⇒ dùng $C=C_{\max}$, chia xanh tỉ lệ $y_i$, gắn cờ `oversaturated` (trễ do CTM tạo hàng đợi, §3.3) — **không** diễn giải $C_o$ như tối ưu.

**Ví dụ (C).** $L=12$ s, $y=(0.35,\,0.25)$, $s=1800$ PCU/h/pha: $Y=0.60$, $C_o=(1.5\cdot12+5)/0.40=57.50$ s; $g=(26.54,\ 18.96)$ s (tổng $=C_o-L=45.50$); $\lambda=(0.4616,\ 0.3297)$; $X=0.7582$ ở cả hai pha. Quét số hai thành phần $d_1+d_2$ theo $C$: 35 s → 43.06; 40 → 29.00; 45 → 24.91; 50 → 23.31; **57.5 → 22.58**; 65 → 22.72; 80 → 24.04; 100 → 26.64; 150 → 34.37 (s/PCU); cực tiểu số tại $C=59.28$ s (22.563), thấp hơn trễ ở $C_o$ chỉ **0.09 %** ⇒ công thức Webster trùng cực tiểu số trong dung sai (TST-MMS-08: PHẢI $\le1\ \%$).

### 5.3 Trễ đều và chi phí cạnh

Hai thành phần trễ trung bình mỗi PCU của một nhóm làn (Webster 1958; T), với $q$ tính bằng PCU/s:

$$d_1=\frac{C\,(1-\lambda)^2}{2\,\big(1-\min\{1,X\}\,\lambda\big)},\qquad d_2=\frac{X^2}{2\,q\,(1-X)}\ \ (X<1).$$

Ví dụ ở $C_o=57.5$ s: pha 1 ($q=0.175$ PCU/s): $d_1=12.82$ s, $d_2=6.80$ s ⇒ 19.62 s; pha 2 ($q=0.125$): $d_1=17.22$, $d_2=9.51$ ⇒ 26.74 s **(C)**.

**Quy tắc sử dụng (tránh đếm hai lần).** CTM tự tạo hàng đợi/trễ khi $X\ge1$ (và khi hàng đợi tràn). Do đó trong mô phỏng: (i) cạnh có $X_e<1$ ở **chế độ average**: chi phí cạnh cho ASG và KPI-01 **cộng** $d_1$ (trễ đều do đèn đỏ, mà CTM trung bình năng lực không thấy); (ii) cạnh có $X_e\ge1$: **không** cộng (CTM đã mô hình hóa); (iii) **không bao giờ** cộng $d_2$ (phần ngẫu nhiên/quá tải đã có trong động học CTM); (iv) chế độ **explicit** không cộng gì (CTM thấy đèn đỏ thật). $d_2$ chỉ dùng trong kiểm thử giải tích (TST-MMS-08). Quy tắc đang dùng được ghi vào run manifest (DAT-RUN-01). $X_e$ lấy từ DAT-TRF-02 trung bình 5 phút (làm mượt) và trễ một bước.

### 5.4 Làm tròn, chuyển kế hoạch, thích nghi

| Việc | Quy tắc | Ví dụ / nhãn |
|---|---|---|
| Làm tròn giây | $C$ và $G_i$ là số nguyên giây; làm tròn **phần dư lớn nhất** để $\sum g_i=C-L$ giữ đúng | $C=58$: $g=(26.83,19.17)$ ⇒ sàn $(26,19)$, phần dư $(0.83,0.17)$ ⇒ $(27,19)$ **(C)** |
| Đổi kế hoạch | chỉ tại **biên chu kỳ**; đổi từng nấc ≤ giới hạn §5.1; cửa sổ chuyển tiếp 1 chu kỳ | tránh xung quá độ làm sai INV-07 |
| Cố định (mặc định) | kế hoạch theo khung giờ từ dữ liệu/kịch bản; Webster chỉ dùng **một lần** để sinh kế hoạch ban đầu từ DAT-DEM | REQ-F-12 |
| Thích nghi nhẹ (tùy chọn P5) | tính lại Webster mỗi $T_{plan}=900$ s (**U**) từ lưu lượng làm mượt; chỉ áp nếu $\lvert\Delta C\rvert>5$ s (trễ chống rung) | tắt mặc định |
| Chế độ mô phỏng | `average` (mặc định): $\gamma_i=g_i/C$; `explicit` **bắt buộc** khi có offset/phối hợp | §3.4.2; ví dụ $C=90$, $g=27$ ⇒ bước con $[25,30)$ s có $\gamma=0.40$ **(C)** |

**Cửa sổ xanh tường minh.** Với offset $\varphi$ (s, so với mốc chu kỳ $t_0$) và thời điểm bắt đầu xanh hiệu dụng $\sigma_i$ của pha $i$: $G_i^{\text{eff}}=\{t:\ ((t-t_0-\varphi-\sigma_i)\bmod C)\in[0,g_i)\}$; $\gamma_i(t_k)=\lvert G_i^{\text{eff}}\cap[t_k,t_k+\Delta t_c)\rvert/\Delta t_c$. **Bất biến năng lực:** $\sum_{k\in\text{chu kỳ}}\gamma_i(t_k)\,\Delta t_c=g_i$ ⇒ năng lực trung bình một chu kỳ bằng đúng $c_i$ (kiểm bằng TST-UNIT-06, sai số $\le10^{-9}$).

### 5.5 Max-pressure (tùy chọn, P5)

Với chuyển động $(i,j)$ (vào cạnh $i$, ra cạnh $j$), $x_i$ = số PCU trên cạnh $i$ (tổng các ô; DAT-TRF-01), $\beta_{jk}$ = tỉ lệ rẽ ở cuối $j$ (§3.4.3; $x_j\equiv0$ nếu $j$ là cạnh thoát):

$$w_{ij}=x_i-\sum_{k}\beta_{jk}\,x_k,\qquad \Pi_\varphi=\sum_{(i,j)\in\varphi}s_{ij}\,w_{ij},\qquad \varphi^{\star}=\arg\max_\varphi \Pi_\varphi .$$

**Ví dụ (C).** Pha Bắc–Nam: $x_N=12,x_S=8$, hàng đợi phía hạ lưu $y_N=3,y_S=2$ (chạy thẳng, $\beta=1$) ⇒ $\Pi_{NS}=(12-3)+(8-2)=15$; pha Đông–Tây: $x_E=20,x_W=5$, hạ lưu $10,4$ ⇒ $\Pi_{EW}=(20-10)+(5-4)=11$ ⇒ chọn **Bắc–Nam** (áp suất lớn hơn dù Đông có hàng đợi dài hơn vì hạ lưu đã đầy).

**Điều kiện thực thi trong dự án.** `MOD-SIG` chạy **một lần mỗi $\Delta\tau=60$ s** (bảng thứ tự cập nhật) với $x$ lấy từ trạng thái **đã commit** (trễ một bước) ⇒ biến thể “MP-60”: mỗi 60 s quyết định *giữ* pha hiện tại hoặc *chuyển* (kèm $a+r$ mất mát); chỉ chuyển khi $\Pi^{\star}>(1+\delta)\,\Pi_{\text{hiện tại}}$, $\delta=0.1$ (**U**) và đã thỏa $g_{\min}$. Kết quả được dịch sang cửa sổ xanh tường minh cho 60 s kế tiếp. **Giới hạn trung thực (T/U):** chứng minh tối ưu thông lượng của max-pressure (Varaiya 2013) giả định mô hình store-and-forward, bộ đệm vô hạn, quyết định tần suất cao — **không** đúng khi hàng đợi tràn (spillback) hoặc quyết định thưa 60 s; MP-60 là **heuristic có cơ sở**, phải so với kế hoạch cố định trong ablation (REQ-F-28, TST-UNIT-06) và có thể bị bỏ nếu không thắng. Nâng cấp quyết định 5–10 s cần đổi thứ tự cập nhật (ADR mới).

### 5.6 Phối hợp tuyến (sóng xanh) — chế độ explicit

Tuyến có $n$ nút, khoảng cách $d_i$ (m) giữa nút $i$ và $i{+}1$, vận tốc tiến trình $v$ (m/s, thường $v\approx0.9v_f$): $\tau_i=d_i/v$. Chu kỳ chung $C$ (bằng chu kỳ nút tới hạn; nút nhẹ tải có thể chạy $C/2$ — **U**). **Một chiều:** chọn offset $\varphi_{i+1}=\varphi_i+\tau_i \pmod C$ ⇒ sai lệch $0$. **Hai chiều:** thêm chiều ngược với $\tau'_i$; với $\theta_i=\varphi_{i+1}-\varphi_i$:

$$\min\ \sum_i w_i\,(e_i^{f}+e_i^{r})\quad\text{s.t.}\quad \theta_i-\tau_i-m_iC=\varepsilon^{f}_i,\ \ -\theta_i-\tau'_i-m'_iC=\varepsilon^{r}_i,\ \ e^{f}_i\ge\lvert\varepsilon^{f}_i\rvert,\ e^{r}_i\ge\lvert\varepsilon^{r}_i\rvert,\ m_i,m'_i\in\mathbb Z .$$

(MILP; Little và cs. 1981 — MAXBAND là biến thể cực đại băng thông; T.) **Hệ quả (C):** vì $\varepsilon^{f}_i+\varepsilon^{r}_i\equiv-(\tau_i+\tau'_i)\pmod C$, sai lệch hai chiều của mỗi cặp nút **không** nhỏ hơn khoảng cách từ thời gian khứ hồi $\tau_i+\tau'_i$ tới bội gần nhất của $C$. Ví dụ $d=(400,600)$ m, $v=13.9$ m/s ⇒ $\tau=(28.78,\ 43.17)$ s; $C=60$ s ⇒ lệch tối thiểu $(2.45,\ 26.33)$ s; với mọi $C\in[57.6,\ 86.3]$ s tổng lệch **không đổi 28.78 s** ⇒ đổi $C$ không cứu được hai chiều — cần trọng số $w_i$ (ưu tiên chiều giờ cao điểm) hoặc chấp nhận một chiều. Offset hoàn toàn tự do ($\varphi_i$ thực) nên với MVP dùng **nghiệm đóng** ($\theta_i=\tau_i+\varepsilon^{f}_i$, chia lệch theo $w_i$) + quét $C$ một chiều trong $[C_{\min},C_{\max}]$ (đối chiếu vét cạn trong TST-UNIT-06); MILP đầy đủ (ràng buộc băng thông, pha rẽ trái sớm/muộn) chỉ khi cần, giải bằng liệt kê $m_i\in\{-1,0,1\}$ (số nút ≤ 8) hoặc bộ giải MILP (P5; thư viện **U**).

### 5.7 Miền hợp lệ, hạn chế và móc kiểm thử

| Mô hình | Miền hợp lệ | Hạn chế đã biết | Kiểm thử |
|---|---|---|---|
| Webster $C_o$, chia xanh | $Y<1-(1.5L+5)/C_{\max}$; nhóm làn ổn định | không có pha rẽ bảo vệ/xung đột phức tạp; không có người đi bộ/xe buýt ưu tiên | TST-MMS-08, TST-UNIT-06 |
| $d_1$ (trễ đều) | $X_e<1$, chế độ average | bỏ qua chuyển tiếp giữa các kế hoạch | TST-UNIT-06 |
| average vs explicit | average đúng năng lực trung bình; explicit cho offset | explicit tốn thêm tính $\gamma$ theo bước con (≈ $O(N_{\text{nút}})$) | TST-UNIT-06, TST-GOLD-02 |
| Max-pressure MP-60 | quyết định 60 s, hàng đợi không tràn | không bảo đảm tối ưu (xem §5.5) | ablation REQ-F-28 |
| Sóng xanh | $v$ ổn định, ít rẽ vào/ra | xe máy phân tán đội hình ⇒ băng thông thực nhỏ hơn lý thuyết (**U**) | SCN-004, TST-VAL-02 |

Xe máy chạy không theo làn và tích tụ trước vạch dừng: $s_i$ hiệu chuẩn theo nhóm làn (không theo số làn vật lý) ở P6; kết quả trước hiệu chuẩn là **định tính** (RISK-03).


---

## 6. Metro và chuyển phương thức (MOD-MTR pos 12, MOD-DEM pos 8)

**Phạm vi.** Tier T1, **P6** (REQ-F-29). Mô hình **trung mô (mesoscopic) rời rạc theo sự kiện**: tàu và hành khách được mô tả như dòng chất lỏng (số thực, không theo dõi từng người); không mô phỏng tín hiệu chuyển động-khối, nguồn điện kéo hay chuyển động dọc đường ray ngoài thời gian chạy theo biểu đồ. Dữ liệu: DAT-MTR-01 (tôpô tuyến/ga + biểu đồ), DAT-MTR-02 (headway), DAT-MTR-03 (dwell), DAT-MTR-04 (hàng đợi sân ga), DAT-MTR-05 (tải tàu), DAT-MTR-06 (trạng thái tuyến); tham số DAT-PRM-10 (dwell, sức chứa), DAT-PRM-12 (logit $\theta$). Sự kiện: EVT-MTR-01/02 (gián đoạn/khôi phục) → `MOD-DEM` → `MOD-TRF` (coupling C8, trễ 0/1 bước). **Móc kiểm thử:** TST-UNIT-17, TST-INV-11, TST-MMS-07, TST-MMS-10, TST-VAL-04; kịch bản SCN-005, SCN-006. **Cảnh báo dữ liệu (EV-025, EV-012-ASM-12):** dữ liệu vận hành Hà Nội không có API công khai; mọi số liệu công suất/biểu đồ dưới đây là **minh họa (U)** cho tới khi PIPE-07 nạp dữ liệu thật.

### 6.1 Thực thể, thời gian và bất biến

Tuyến $\ell$ có các ga $k=1..K_\ell$, thời gian chạy $r_k$ (s) giữa ga $k$ và $k{+}1$ (từ biểu đồ), headway danh định $h$ (s), sức chứa tàu $\kappa$ (pax; **U** — lấy từ thông số đoàn tàu), lượng khách tới ga $k$: $\lambda_k(t)$ (pax/s). Thời gian tiến theo **sự kiện** (tàu đến/rời ga) bên trong mỗi cửa sổ $\Delta\tau=60$ s, thứ tự $(\text{sim\_time},\text{priority},\text{seq})$ (INV-04, INV-13); **không** có điều kiện CFL.

**Bất biến INV-11 (bảo toàn hành khách):** với mọi $t$, $\ \sum_k Q_k(t)+\sum_n B_n(t)+E(t)=A(t)$, trong đó $Q_k$ = khách trên sân ga, $B_n$ = khách trên tàu $n$, $E$ = khách đã ra ga đích, $A$ = khách đã vào hệ thống (tích lũy). Dung sai tương đối $10^{-9}$ (số thực).

### 6.2 Dwell, hàng đợi lô và sức chứa tuyến

**Dwell (thời gian dừng).** $\tau_d=\tau_0+\max\Big\{\dfrac{b}{\rho_{\text{door}}\,n_{\text{door}}},\ \dfrac{a}{\rho_{\text{door}}\,n_{\text{door}}}\Big\}$, kẹp $\tau_d\in[\tau_{\min},\tau_{\max}]$; $b$ = khách lên, $a$ = khách xuống, $\rho_{\text{door}}\approx1.5$ pax/s/cửa (**U**), $\tau_0\approx15$ s (**U**). Ví dụ: $b=60,\ a=80,\ n_{\text{door}}=4$ ⇒ $\tau_d=15+80/6=28.33$ s **(C)**. Dwell phụ thuộc số khách ⇒ khi headway dài, khách tích tụ nhiều ⇒ dwell dài ⇒ chuyến sau trễ (cơ chế “bunching”, Newell–Potts 1964 — T); mô hình chặn bằng $\tau_{\max}$ và (nếu có) lệnh giữ tàu theo biểu đồ (**U**).

**Hàng đợi lô (batch queue).** Tàu thứ $n$ tới ga có chỗ trống $\kappa_{\text{res}}$ sau khi khách xuống; khách chờ $Q_k$ lên theo FIFO tới hết chỗ. Với dòng khách tới $\lambda$ (pax/s) và headway $h$:

$$Q^{(n)}=\max\{0,\ Q^{(n-1)}+\lambda h-\kappa_{\text{res}}\},\qquad \text{ổn định}\iff \lambda h<\kappa_{\text{res}}\ \ (\rho=\lambda h/\kappa_{\text{res}}<1).$$

**Ví dụ (C).** $h=180$ s, $\kappa_{\text{res}}=1200$: $\lambda=4$ pax/s ⇒ $\lambda h=720<1200$ ⇒ $Q=0$ ở mọi chuyến; $\lambda=7$ ⇒ $\lambda h=1260>1200$ ⇒ $Q=(60,120,180,240,300,360)$ sau 6 chuyến (tăng 60 pax/chuyến). **Năng lực tuyến** một chiều $=\kappa\cdot3600/h$: $h=300$ s ⇒ 12 chuyến/h ⇒ 14 400 pax/h; $h=180$ s ⇒ 24 000 pax/h **(C)**. **Khách bị từ chối lên tàu** $n_{\text{deny}}=Q^{(n)}$ (còn lại trên sân ga sau khi tàu rời); thời gian chờ ước lượng bằng Little: $W\approx Q/\lambda$.

**Thang quy mô thực tế (EV-025, C: số học).** 2025 toàn công ty: 20.68 triệu lượt khách / 161 611 chuyến tàu ≈ **128 pax/chuyến** (trung bình theo năm, kể cả giờ thấp điểm); tuyến 2A: 13.68 triệu lượt/năm ≈ 37 479 lượt/ngày. Sức chứa danh nghĩa $\kappa$ phải từ thông số đoàn tàu thật (**U**); *tải trung bình ≠ tải đỉnh*: quá tải sân ga chỉ xuất hiện ở đỉnh hoặc khi gián đoạn, nên kiểm định TST-VAL-04 dùng ridership theo khung giờ chứ không dùng trung bình năm.

### 6.3 Cổng soát vé, thang cuốn: hàng đợi $M/M/c$ (Erlang-C)

Cổng/quầy với $c$ máy phục vụ tốc độ $\mu$ (pax/s mỗi máy), khách tới Poisson $\lambda$, $\rho=\lambda/(c\mu)<1$, $a=\lambda/\mu$:

$$P_{\text{wait}}=\frac{\dfrac{a^{c}}{c!\,(1-\rho)}}{\displaystyle\sum_{k=0}^{c-1}\frac{a^{k}}{k!}+\frac{a^{c}}{c!\,(1-\rho)}},\qquad W_q=\frac{P_{\text{wait}}}{c\mu-\lambda},\qquad L_q=\lambda W_q\ \ (\text{Little}).$$

**Ví dụ (C).** $\lambda=1.6$, $\mu=0.5$: $c=4$ ($\rho=0.80$) ⇒ $P_{\text{wait}}=0.5964$, $W_q=1.491$ s, $L_q=2.386$; $c=5$ ($\rho=0.64$) ⇒ $0.2886$, $0.321$ s, $0.513$; $c=6$ ($\rho=0.533$) ⇒ $0.1271$, $0.091$ s, $0.145$. Đối chứng $M/M/1$, $\rho=0.8$: $L=\rho/(1-\rho)=4.000$, $W=1/(\mu-\lambda)=5.000$, $\lambda W=4.000$ (TST-MMS-10). **Miền hợp lệ:** dòng tới gần Poisson và phục vụ hàm mũ; ở cao điểm khách tới theo **đợt** (khi tàu xả) ⇒ $M/M/c$ đánh thấp hàng đợi — dùng lô (§6.2) cho sân ga, $M/M/c$ chỉ cho cổng soát (**U**). Mô-đun cổng chỉ bật khi có dữ liệu $\mu$ và $c$.

### 6.4 Gián đoạn, quá tải sân ga và KPI-14

Trạng thái tuyến `line.status` (DAT-MTR-06): `normal`, `degraded` (headway $h\leftarrow\eta h$, $\eta\ge1$; tốc độ giới hạn), `suspended` (một đoạn ga $[k_1,k_2]$ không chạy), `closed`. Sự kiện EVT-MTR-01 áp tại biên đồng bộ đầu tiên $\ge t_e$ (§2.3). Khi `suspended`: khách tại các ga bị ảnh hưởng **không lên được tàu**, tích tụ theo $\dot Q_k=\lambda_k$ cho tới EVT-MTR-02.

**KPI-14** (định nghĩa số học ở [07]): *khách bị trễ* $=$ khách có thời gian chờ $>W_{\text{thr}}=2h$ (**U**) hoặc bị từ chối ít nhất một chuyến; *quá tải sân ga* khi $Q_k/A_k>\rho_{\text{pl}}^{\max}$ ($A_k$ diện tích sân ga m², $\rho^{\max}_{\text{pl}}\approx3$ pax/m², **U**). Quá tải chỉ là **chỉ báo**; không mô hình hóa nén người, an toàn hay sơ tán.

### 6.5 Chuyển phương thức metro → đường (logit nhiều thành phần)

Với cặp ga/vùng $(i,j)$ phục vụ bởi metro, tổng cầu hành khách $T^{\text{pax}}_{ij}$ (pax/h) chia cho các phương thức $m\in\mathcal M=\{\text{metro},\text{MC},\text{car}\}$ theo logit (McFadden; T):

$$P_m=\frac{e^{-\theta C_m}}{\sum_{m'}e^{-\theta C_{m'}}},\qquad C_m=t_{\text{in-veh},m}+\omega\,t_{\text{wait},m}+\frac{\text{fare}_m}{\text{VOT}}+\pi_m,\qquad \omega\approx2\ (\mathbf U),$$

$\theta$ (DAT-PRM-12, 1/phút) hiệu chuẩn bằng điều tra phương thức (**U**: chưa có số liệu). Gián đoạn làm tăng $t_{\text{wait,metro}}$ (hoặc $\pi_{\text{metro}}$) ⇒ $P_{\text{metro}}$ giảm. Cầu đường bộ cộng thêm (đưa vào DEM, §3.8.3):

$$\Delta^{\text{metro}\to\text{road}}_{ij}=\sum_{m\in\{\text{MC},\text{car}\}}\frac{T^{\text{pax}}_{ij}\,\big(P_m^{\text{dis}}-P_m^{\text{base}}\big)}{\text{occ}_m}\quad[\text{xe/h}],\qquad \sum_{m}P_m=1\ \Rightarrow\ \text{bảo toàn tổng chuyến.}$$

**Ví dụ minh họa (C; chi phí và hệ số là giả định, không phải số liệu Hà Nội):** $\theta=0.1$/phút; chi phí cơ sở (phút) metro 30, xe máy 28, ô tô 40 ⇒ $P=(0.3862,\ 0.4717,\ 0.1421)$. Gián đoạn +25 phút cho metro ⇒ $P=(0.0491,\ 0.7308,\ 0.2201)$. Với $T^{\text{pax}}=5000$ pax/h: **1685.5 pax/h** rời metro; sang đường +1295.3 (xe máy), +390.1 (ô tô) pax/h; với $\text{occ}=1.3$ và $1.5$ pax/xe ⇒ **+996.4** và **+260.1** xe/h, tổng **1256.5 xe/h** (tổng hành khách bảo toàn tới $10^{-6}$). **Hạn chế:** logit có tính chất IIA (thay thế tỉ lệ) — xe máy và ô tô bị coi độc lập; nếu kiểm định cho thấy sai (RISK-03) chuyển sang nested logit (T2).

### 6.6 Cascade giữa các tuyến và phân bổ tàu (MILP)

**Tái phân bổ khi một tuyến gián đoạn.** Khách bị bỏ lại $U_\ell$; tỉ lệ $\varphi_\ell\in[0,1]$ tái phân bổ sang tuyến khác theo **năng lực dư** $R_{\ell'}=\mathrm{cap}_{\ell'}-\mathrm{load}_{\ell'}$, phần còn lại $(1-\varphi_\ell)U_\ell$ và phần tràn $\max\{0,\text{load}'-\mathrm{cap}\}$ sang đường (§6.5). **Ví dụ (C):** cap $=(14400,14400,9600)$, tải $=(9000,6000,4000)$ pax/h, tuyến 1 đóng, $\varphi=0.6$: dư $(8400,5600)$ ⇒ thêm $(3240,\ 2160)$ ⇒ tải mới $(9240,\ 6160)\le$ cap, không tràn; sang đường $(1-0.6)\cdot9000=3600$ pax/h. $\varphi_\ell$ là tham số hành vi (**U**, mặc định 0.6) — hoặc suy ra từ logit nếu có đủ dữ liệu.

**Phân bổ số chuyến (MILP, P5–P6, tùy chọn).** Chọn tần suất $f_\ell\in\{f_{\min},\dots,f_{\max}\}$ chuyến/h cho mỗi tuyến để cực tiểu thời gian chờ kỳ vọng. Vì $W_\ell=T_\ell/(2f_\ell)$ phi tuyến, tuyến tính hóa bằng biến nhị phân $y_{\ell,k}\in\{0,1\}$:

$$\min\sum_\ell d_\ell\sum_k\frac{T_\ell}{2k}\,y_{\ell,k}\quad\text{s.t.}\ \ \sum_ky_{\ell,k}=1,\ \ f_\ell=\sum_kk\,y_{\ell,k},\ \ \frac{\kappa f_\ell\cdot3600}{T_\ell}\ge d_\ell,\ \ \sum_\ell f_\ell\le F_{\text{tot}},$$

($d_\ell$ pax/h, $T_\ell$ chu kỳ tàu s, $F_{\text{tot}}$ đội tàu.) **Ví dụ (C):** $T=(3600,4500)$ s, $d=(9000,6000)$ pax/h, $\kappa=1200$, $F_{\text{tot}}=20$ ⇒ tối ưu **$f=(10,10)$**, hàm mục tiêu $2\,970\,000$ pax·s/h; lân cận: $(11,9)$ cho $2\,972\,727$, $(9,11)$ cho $3\,027\,273$, $(12,8)$ cho $3\,037\,500$ (liệt kê vét cạn trùng). Chỉ dùng khi bài toán “thêm tàu” là một can thiệp (REQ-F-27); không phải một phần của vòng mô phỏng.

### 6.7 Miền hợp lệ, hạn chế và móc kiểm thử

| Thành phần | Miền hợp lệ | Hạn chế / ghi chú | Kiểm thử |
|---|---|---|---|
| Dwell, hàng đợi lô | $\rho<1$ cho ổn định; vượt ⇒ hàng đợi tuyến tính theo chuyến | khách là chất lỏng; không có nén người, đóng cửa lại | TST-UNIT-17 |
| Bảo toàn hành khách | mọi bước, mọi trạng thái tuyến | khách đã “ra ga” không quay lại | TST-INV-11 |
| Erlang-C | Poisson, phục vụ hàm mũ, $\rho<1$ | đánh thấp hàng đợi khi tới theo đợt | TST-MMS-07, TST-MMS-10 |
| Gián đoạn | headway/đoạn đình trệ do kịch bản | không mô hình hóa nguyên nhân kỹ thuật | TST-UNIT-17, SCN-005/006 |
| Logit phương thức | $\theta$ đã hiệu chuẩn; IIA chấp nhận được | tham số chưa có dữ liệu Hà Nội (**U**) ⇒ kết quả định tính | TST-UNIT-17, TST-VAL-04 |
| Cascade, MILP tần suất | ≤ 3 tuyến MVP; $f$ nguyên | $\varphi_\ell$ là giả định hành vi | TST-UNIT-17 |

Dữ liệu kiểm định: ridership theo khung giờ/ga (DAT-OBS-06) — chưa có API công khai (ASM-12) ⇒ TST-VAL-04 chạy trên dữ liệu thật **chỉ** khi PIPE-07 đã nạp; nếu không, chỉ chạy bộ kiểm thử tổng hợp (batch queue, Erlang-C, bảo toàn).


---

## 7. Mưa, thủy văn và ngập (MOD-WX pos 3, MOD-HYD pos 4)

**Phạm vi.** T1 (P3): cưỡng bức mưa, SCS-CN, Flood-lite (REQ-F-13) và đầu ra độ sâu cho `MOD-IMP` (REQ-F-14, §8). T2 (P10, REQ-F-44): ngập khuếch tán/quán tính 2D, vận tốc dòng chảy (DAT-HYD-06), chất lượng nước. **Phụ thuộc:** bước đồng bộ §2; hệ số tác động lên đường §8; bơm tối ưu §11.4. **Móc kiểm thử:** TST-UNIT-07, TST-MMS-03, TST-MMS-04, TST-INV-08, TST-INV-09, TST-GOLD-03, TST-VAL-03, TST-INT-07, TST-VAL-08.

### 7.1 Thực thể, giả thiết và đơn vị

| Đại lượng | Ký hiệu | Đơn vị | Nguồn / chủ sở hữu | Ghi chú |
|---|---|---|---|---|
| Diện tích ô thủy văn (hydcell) | $A_i$ | m² | DAT-GEO-04 (tĩnh, MOD-GEO) | lưới đều mặc định cạnh $\Delta x_h=30$ m (khớp SRTM, U) |
| Cao độ nền; cao độ nền đã lấp trũng | $z_i,\ z^{f}_i$ | m | DAT-GEO-01; $z^f$ dẫn xuất ở PIPE-02 | $z^f\ge z$; chênh lệch $h^{fill}_i=z^f_i-z_i$ |
| Hướng thoát D8 | $\delta(i)$ | – | dẫn xuất ở PIPE-02 | láng giềng dốc xuống nhất trên $z^f$; biên ⇒ `out` |
| Chứa trũng vi mô | $d_i$ | m | DAT-PRM-06 (cột bổ sung theo landuse) | tra theo DAT-GEO-02 (U) |
| Nhám Manning bề mặt / cống | $n$ | s·m$^{-1/3}$ | DAT-PRM-07 | cống bê tông ≈ 0.013; kênh đất ≈ 0.03 (nguồn v2 §7.2, T) |
| Hệ số Curve Number | $CN$ | – (30–100) | DAT-HYD-01 (CN$_{II}$ tĩnh) + lớp AMC của kịch bản | bảng theo landuse ở DAT-PRM-06 |
| Runoff lũy tích sự kiện | $Q_i$ | mm | DAT-HYD-02 | **lũy tích** từ đầu sự kiện (đơn điệu không giảm) |
| Thể tích nước mặt (kho chứa) | $V_i$ | m³ | DAT-HYD-05 | biến trạng thái chính, $V_i\ge0$ |
| Độ sâu trung bình ô | $h_i=V_i/A_i$ | m | DAT-HYD-03 | **proxy** trung bình ô, không phải độ sâu mặt phố |
| Năng lực thoát gộp | $\bar Q^{dr}_i$ | m³/s | DAT-HYD-04 | cống + cửa thu, gộp theo ô (U) |
| Lưu lượng bơm thực | $q^{p}_i$ | m³/s | DAT-HYD-07 | tài sản trong kịch bản |
| Mưa (cường độ, lũy tích) | $r,\ P$ | mm/h · mm | DAT-WX-01, DAT-WX-02 (MOD-WX) | 300 s/epoch |

**Giả thiết (H).** H1: mưa đồng nhất trong ô và không đổi trong mỗi epoch 300 s. H2: SCS-CN sinh *mưa dư*; việc thấm đã nằm trong CN ⇒ **không** trừ thấm lần nữa ở bước lan truyền (tránh đếm đôi); sau mưa, thấm của nước đọng tại ô thấm được chỉ có hiệu lực nếu bật tham số tùy chọn $f_{post}$ (mặc định 0, U). H3: mạng cống không mô hình thủy lực (không quá tải/ngược dòng), chỉ có năng lực thoát gộp $\bar Q^{dr}_i$. H4: biên ra tự do; **không** mô hình hóa ngập do sông/triều (nước sông Hồng) — chỉ nhận đường mực nước biên do kịch bản quy định ở T2 (U). H5: độ sâu là trung bình ô; DEM 30 m thô so với bề rộng phố 10–20 m (v2 §7.4) ⇒ sai số hệ thống không định lượng được cho tới khi hiệu chuẩn (TST-VAL-03).

### 7.2 Cưỡng bức mưa (MOD-WX)

**Biểu diễn.** Chuỗi mưa hằng số từng đoạn: $r_k$ (mm/h) trên epoch $k$ dài $\Delta t_r=300$ s; mỗi epoch gồm đúng $\Delta t_r/\Delta\tau=5$ bước đồng bộ. Lũy tích trong một bước: $P^{k+1}=P^{k}+r\,\Delta\tau/3600$ (mm), với $\Delta\tau$ là bước (có thể ngắn hơn 60 s nếu căn theo sự kiện, §2.3). Sự kiện đổi mưa (EVT-WX-01) có hiệu lực ở biên đồng bộ kế tiếp.

**Nguồn mưa (ưu tiên giảm dần khi kịch bản chọn):** (i) hyetograph do kịch bản chỉ định hoặc bão thiết kế; (ii) số đo mưa trạm (DAT-OBS-03) nội suy IDW; (iii) hệ số nhân của kịch bản. Dự báo/nowcast mưa riêng **không xây** (NB-14).

**Bão thiết kế bằng đường IDF + khối xen kẽ (alternating block, T).** Đường IDF dạng $i(d)=\dfrac{a}{(d+b)^{c}}$ (mm/h, $d$ phút); độ sâu tích lũy $D(d)=i(d)\,d/60$ (mm).

```text
ALTERNATING_BLOCK(a, b, c, T_total, Δ):                    # Δ, T_total: phút;  n = T_total/Δ
  for k in 1..n:  B_k = D(k·Δ) − D((k−1)·Δ)                # độ sâu tăng thêm của từng khối
  sắp xếp giảm dần:  b_1 ≥ b_2 ≥ … ≥ b_n
  đặt b_1 ở vị trí ⌈n/2⌉ (đánh số từ 1); b_2 ngay bên phải, b_3 bên trái, luân phiên ra ngoài (phải trước)
  trả về hyetograph (mm mỗi khối);  cường độ = khối·60/Δ  (mm/h)
```

*Ví dụ minh họa (C, tham số **không phải số liệu Hà Nội**):* $a=1500,\ b=15,\ c=0.75$; $T=60$ phút, $\Delta=10$ phút ⇒ $D(60)=58.86$ mm; khối tăng thêm $[22.36,\ 12.39,\ 8.42,\ 6.35,\ 5.09,\ 4.25]$ mm; chuỗi xen kẽ theo thời gian $[5.09,\ 8.42,\ 22.36,\ 12.39,\ 6.35,\ 4.25]$ mm (tổng 58.86 mm). Tham số IDF thật của Hà Nội là **placeholder** cho tới khi có nguồn (ASM-18; task P3-DAT-01).

**Nội suy IDW (T).** $r(\mathbf x)=\dfrac{\sum_k w_k r_k}{\sum_k w_k}$, $w_k=d_k^{-p}$, $p=2$ (U). Ví dụ (C): hai trạm cách 1 km và 2 km đo 20 và 40 mm/h ⇒ $w=(1,\,0.25)$ ⇒ $r=24.0$ mm/h. **Miền hợp lệ:** cần ≥ 3 trạm trong bán kính $R_{\max}$ (U); nếu không, rơi về mưa đồng nhất của kịch bản và đặt cờ chất lượng (không báo là “đã nội suy”). Bão thiết kế đồng nhất không gian **không** hợp lệ cho vùng lớn (chưa có hệ số giảm theo diện tích; vùng thí điểm cỡ ≤ 25 km², ASM-08, U).

### 7.3 Mưa → dòng chảy mặt (SCS-CN, T)

Với $P$ là mưa lũy tích từ đầu sự kiện (mm):

$$S=\frac{25400}{CN}-254,\qquad I_a=\lambda S,\qquad Q(P)=\begin{cases}0,&P\le I_a\\[4pt]\dfrac{(P-I_a)^2}{P+(1-\lambda)S},&P>I_a\end{cases}\qquad\lambda=0.2\ \text{(DAT-PRM-06)}.$$

**Tính chất (chứng minh nhanh, λ = 0.2):** $Q'(P)=\dfrac{(P-I_a)(P+1.8S)}{(P+0.8S)^2}$ và $(P+0.8S)^2-(P-I_a)(P+1.8S)=S^2>0$, nên $0\le Q'(P)<1$: $Q$ liên tục, không giảm và $Q(P_2)-Q(P_1)<P_2-P_1$. Do đó **runoff tăng thêm trong một bước** $\Delta Q^{k}=Q(P^{k+1})-Q(P^{k})\ge0$ và không bao giờ vượt mưa rơi thêm — đây là thao tác đúng để chuyển công thức *lũy tích* của SCS thành nguồn theo bước (không dùng $Q(\Delta P)$ trực tiếp). Tổng $\sum_k\Delta Q^k=Q(P_{\text{tổng}})$ (kiểm bằng TST-UNIT-07). Thể tích nạp vào ô: $R^{in}_i=A_i\,\Delta Q_i^{k}/1000$ (m³). $P$ được đặt lại khi khô quá $T_{reset}$ (DAT-PRM-06, mặc định 24 h, U); kịch bản bão thiết kế là một sự kiện duy nhất.

| $CN_{II}$ | $S$ (mm) | $I_a$ (mm) | $Q$ tại $P=100$ mm (mm) | Trạng thái |
|---|---|---|---|---|
| 98 | 5.18 | 1.04 | 94.04 | C |
| 90 | 28.22 | 5.64 | 72.63 | C |
| 70 | 108.86 | 21.77 | 32.71 | C |
| 55 | 207.82 | 41.56 | 12.83 | C |

Thêm: $P=310$ mm, $CN=95$ ⇒ $Q=294.5$ mm (C). **Độ nhạy:** ở $P=100$ mm, đổi $CN$ từ 70 sang 90 làm $Q$ tăng từ 32.7 lên 72.6 mm (×2.2) ⇒ không chỉnh $CN$ mà không có dữ liệu hiệu chuẩn (§12).

**Độ ẩm tiền kỳ (AMC, T).** $CN_{I}=\dfrac{4.2\,CN_{II}}{10-0.058\,CN_{II}}$, $CN_{III}=\dfrac{23\,CN_{II}}{10+0.13\,CN_{II}}$; (C) $CN_{II}=70\to(49.5;\,84.3)$, $80\to(62.7;\,90.2)$, $90\to(79.1;\,95.4)$. Lớp AMC do kịch bản chọn tường minh (không tự suy từ mưa 5 ngày ở MVP).

**Ô hỗn hợp thấm/không thấm.** Với tỉ lệ không thấm $f_i$ (suy từ DAT-GEO-02): $\Delta Q_i=f_i\,\Delta Q(CN_{imp})+(1-f_i)\,\Delta Q(CN_{perv,i})$, **không** lấy trung bình $CN$. Ví dụ (C): $f=0.7$, $CN_{imp}=98$, $CN_{perv}=70$, $P=100$ mm ⇒ trung bình runoff = 75.64 mm; trung bình CN ($CN=89.6$) cho 71.65 mm (thấp hơn 5.3 %).

**Miền hợp lệ:** $30\le CN\le100$, $P\ge0$, $\lambda\in[0.05,0.3]$ (U); ngoài miền ⇒ E-SIM-012. SCS-CN là công thức thực nghiệm theo sự kiện (lưu vực nhỏ), áp lên bước 1–5 phút qua dạng lũy tích là thực hành chuẩn nhưng gần đúng; không dùng cho mô phỏng liên tục nhiều ngày nếu chưa thêm mô hình ẩm đất (không xây, §7.9).

### 7.4 Flood-lite: kho chứa – tràn – chuyển động học (MOD-HYD, T1)

**Ý tưởng.** Mỗi ô là một “xô” chứa nước mặt. Nước chỉ rời xô khi vượt dung tích (chứa trũng + trũng lấp), rồi chảy theo hướng D8 xuống ô thấp hơn với lưu lượng Manning (xấp xỉ **sóng động học**: ma sát cân bằng độ dốc đáy; không có áp suất, quán tính hay nước dềnh ngược). Bảo toàn thể tích đúng theo cấu trúc (INV-08).

**Tiền xử lý (PIPE-02, một lần cho mỗi bộ dữ liệu).** (1) Lấp trũng bằng Priority-Flood (Barnes–Lehman–Mulla 2014, T; biến thể ε để giải vùng phẳng) ⇒ $z^f$. (2) $\delta(i)$ = láng giềng (8 hướng) có $z^f$ thấp nhất, hòa ⇒ chỉ số nhỏ nhất (tất định, INV-13); ô biên ⇒ `out`. (3) Đồ thị $i\to\delta(i)$ **PHẢI** phi chu trình (một rừng gốc ở `out`); kiểm bằng TST-UNIT-07. (4) Dung tích: $h^{cap}_i=d_i+(z^f_i-z_i)$. (5) Với mỗi ô: $\ell_i$ = khoảng cách tâm–tâm tới $\delta(i)$ ($\Delta x_h$ hoặc $\sqrt2\,\Delta x_h$), $w_i=\Delta x_h$ (bề rộng dòng, cùng cho cả hướng chéo; hệ số $c_w$ nhân lên độ dẫn là tham số hiệu chuẩn, U), độ dốc $S_i=\max\!\big(S_{\min},\,(z^f_i-z^f_{\delta(i)})/\ell_i\big)$ với $S_{\min}=10^{-4}$ (sàn số học, U).

**Bước cập nhật (một bước đồng bộ $\Delta\tau$; mọi ghi là staged).**

```text
HYD_STEP(t → t+Δτ):                                  # MOD-HYD, pos 4
  (1) runoff   : V_i += A_i·ΔQ_i/1000                                  # §7.3, ô hỗn hợp nếu f_i>0
  (2) thoát    : Dr_i = min(V_i, Qdr_i·Δτ);  V_i −= Dr_i               # cống gộp, chặn bởi thể tích sẵn có
  (3) bơm      : Pm_i = min(V_i, qp_i·Δτ);   V_i −= Pm_i               # §7.6 (bật/tắt theo trễ)
  (4) chuyển   : hex_i = max(0, V_i/A_i − hcap_i)                       # độ sâu vượt dung tích
                 c_i   = (5/3)·√S_i·hex_i^{2/3}/n_i                     # tốc độ truyền động học
                 m     = ⌈Δτ / (0.9·min_i(ℓ_i/c_i))⌉ ;  Δt_h = Δτ/m   # CFL ≤ 0.9; chỉ xét ô có hex_i>0 (không có ⇒ m=1); chia hết Δτ
                 lặp m lần (kiểu Jacobi: mọi Φ tính từ cùng một ảnh chụp):
                    Φ_i = min( (w_i/n_i)·hex_i^{5/3}·√S_i·Δt_h ,  A_i·hex_i )
                    V_i ← V_i − Φ_i + Σ_{k: δ(k)=i} Φ_k ;   Φ_i với δ(i)=out rời miền
  (5) h_i = V_i/A_i ;  stage DAT-HYD-02/03/05
```

**Tính chất (chứng minh trực tiếp từ bước cập nhật).** (a) *Bảo toàn:* $\sum_i V_i^{+}=\sum_iV_i-\sum_{i:\delta(i)=\text{out}}\Phi_i$ chính xác (mỗi $\Phi_k$ cộng vào đúng một ô nhận). (b) *Không âm:* $V_i-\Phi_i\ge V_i-A_ih^{ex}_i=A_ih^{cap}_i\ge0$ nên $V_i\ge0$ (INV-09). (c) *Tất định, không phụ thuộc thứ tự ô* nhờ ảnh chụp Jacobi (INV-13; an toàn khi vector hóa). (d) *Trạng thái dừng:* với dòng vào không đổi $Q_{in}$ (m³/s) vào ô có độ dốc $S$, độ sâu vượt dung tích hội tụ về $h^{ex}=\big(\dfrac{n\,Q_{in}}{w\sqrt S}\big)^{3/5}$ (từ Manning) — dùng làm kiểm thử giải tích ở TST-UNIT-07.

**Ổn định.** Tốc độ truyền $c$ phải thỏa $c\,\Delta t_h/\ell\le0.9$. Ví dụ (C): $h^{ex}=0.05$ m, $S=0.001$, $n=0.03$ ⇒ $c=0.238$ m/s ⇒ $\Delta t_h\le113$ s với $\ell=30$ m, nên $\Delta\tau=60$ s dùng $m=1$; nước sâu/dốc hơn ⇒ $m>1$ (giới hạn $m\le16$; vượt ⇒ E-SIM-007). Phần dư bảo toàn INV-08 là phép kiểm bắt buộc mỗi bước.

**Ca chuẩn 3 ô (ứng viên TST-GOLD-03; C).** Chuỗi $1\to2\to3\to$ `out`; $A=900$ m² ($\Delta x_h=30$ m); $z=z^f=(10.000,\ 9.970,\ 9.940)$ m **ngoại trừ** ô 3 là hố trũng lấp thêm 0.04 m ($h^{cap}_3=0.045$ m, dung tích 40.5 m³); $d=0.005$ m; $n=0.03$; $S_i=0.001$ (cả ô 3 → `out`); thoát gộp tương đương 10 mm/h ($\bar Q^{dr}=0.0025$ m³/s); $CN=90$ cho cả ba ô; mưa = chuỗi xen kẽ ở §7.2 (mỗi khối 10 phút chia đều 10 bước 60 s), thêm 30 phút khô; $\Delta\tau=60$ s; không bơm.

| Thời điểm | $V_1$ (m³) | $V_2$ (m³) | $V_3$ (m³) | $h_3$ (m) | Lũy tích ra biên (m³) |
|---|---|---|---|---|---|
| 10 phút | 0.000 | 0.000 | 0.000 | 0.0000 | 0.000 |
| 30 phút | 10.199 | 11.279 | 12.845 | 0.0143 | 0.000 |
| 60 phút | 8.573 | 11.175 | 47.964 | 0.0533 | 4.787 |
| 90 phút | 2.814 | 3.986 | 40.871 | 0.0454 | 11.327 |

Tổng: vào (runoff) 93.8810 m³; thoát cống 34.8818 m³; ra biên 11.3274 m³; còn lưu 47.6718 m³; **phần dư bảo toàn $1.2\times10^{-13}$ m³** (C). Độ sâu đỉnh ô 3 = 0.0533 m tại phút 60 (vượt dung tích 0.045 m ⇒ tràn có giới hạn bởi Manning). Cài đặt đúng phải tái lập các số này trong dung sai $10^{-9}$ tương đối (§1.3).

**Hạn chế đã biết (U).** Không có nước dềnh ngược: nước không chảy ngược lên dốc dù ô hạ lưu đầy; không có quán tính; đường đi một hướng (D8) nên không phân nhánh qua ô; không có nhà/tường chắn; độ sâu là trung bình ô ⇒ lệch so với mặt phố (H5). Vì vậy Flood-lite chỉ dùng làm **proxy độ sâu cho vòng RE:ACT**; kết luận định lượng về độ sâu thật cần T2 và hiệu chuẩn (TST-VAL-03).

### 7.5 Ngập khuếch tán 2D, quán tính cục bộ và bước thời gian thích nghi (T2)

**Diffusive wave (nguồn v2 §7.3: Bates–De Roo 2000; Hunter et al. 2005; T).** Với mặt nước $\eta_i=z_i+h_i$, độ sâu dòng chảy giữa hai ô $h_{flow}=\max(\eta_i,\eta_j)-\max(z_i,z_j)$ và bề rộng tiếp xúc $W$:

$$Q_{i\to j}=\frac{h_{flow}^{5/3}}{n}\sqrt{\frac{\lvert\eta_i-\eta_j\rvert}{\Delta x}}\ \mathrm{sgn}(\eta_i-\eta_j)\,W,\qquad V_i^{t+\Delta t}=V_i^{t}+\Delta t\!\sum_{j\in N(i)}\!\big(Q_{j\to i}-Q_{i\to j}\big)+A_i\,\frac{\Delta Q_i}{1000}.$$

Thông lượng phản đối xứng ($Q_{i\to j}=-Q_{j\to i}$) nên bảo toàn thể tích đúng; số hạng cuối dùng **mưa dư** từ §7.3 (không trừ thấm lần nữa, H2); cống/bơm trừ như §7.6. Ngưỡng ướt–khô $h_{wet}=10^{-3}$ m (U): $h_{flow}<h_{wet}$ ⇒ không thông lượng.

**Ổn định và bước thích nghi.** Viết lại $\partial_t h=\nabla\!\cdot(\mathcal D\nabla\eta)$ với độ khuếch tán $\mathcal D=\dfrac{h_{flow}^{5/3}}{n\sqrt{S}}$ ($S=\max(\lvert\nabla\eta\rvert,S_{\min})$). Lược đồ tường minh 2D ổn định khi

$$\Delta t\le\alpha\,\frac{\Delta x^{2}}{4\,\mathcal D_{\max}},\qquad \alpha=0.7\ (\text{U}),$$

(suy từ phân tích tuyến tính hóa — T, **cần đối chiếu công thức bước thích nghi của Hunter et al. 2005 trước khi dùng, P10**). $\Delta t$ tính lại mỗi bước con từ $\mathcal D_{\max}$ của miền và các bước con chia hết $\Delta\tau$ (giống quy tắc CTM §3.3). Ví dụ (C): $\Delta x=30$ m, $h=0.3$ m, $n=0.05$: $S=10^{-3}\Rightarrow\mathcal D=85.0$ m²/s, $\Delta t\le1.85$ s; $S=10^{-4}\Rightarrow\mathcal D=268.9$ m²/s, $\Delta t\le0.59$ s. **Điểm yếu đã biết:** nước càng phẳng thì $\mathcal D\to\infty$ và bước con càng nhỏ; sàn $S_{\min}$ và bước tối thiểu $\Delta t_{\min}$ (U); vi phạm ⇒ E-SIM-007.

**Phương án thay thế: quán tính cục bộ (Bates–Horritt–Fewtrell 2010; T).**

$$q^{t+\Delta t}=\frac{q^{t}-g\,h_{flow}\,\Delta t\,\partial_x\eta}{1+g\,\Delta t\,n^{2}\lvert q^{t}\rvert/h_{flow}^{7/3}},\qquad \Delta t=\alpha\,\frac{\Delta x}{\sqrt{g\,h_{\max}}},\ \alpha=0.7.$$

Ví dụ (C): $\Delta x=30$ m, $h_{\max}=0.3$ m ⇒ $\Delta t=12.24$ s — gấp 6.6 lần bước khuếch tán ở $S=10^{-3}$ và **không** suy biến khi $S\to0$. Mặc định cho T2 là quán tính cục bộ **nếu** vượt kiểm chứng giải tích (TST-VAL-08: vỡ đập 1D, nước tĩnh trên địa hình dốc “lake-at-rest”); nếu không, dùng khuếch tán. Cả hai đều bị giới hạn đến dòng dưới tới hạn (Froude $<1$) — **không hợp lệ** cho dòng siêu tới hạn/vỡ đập mạnh.

**Vận tốc (DAT-HYD-06).** $v_{ij}=q_{ij}/h_{flow}$ (m/s); vận tốc ô là độ lớn của trung bình vector các mặt. **Chi phí (C):** vùng 25 km² ở 30 m ≈ 27 800 ô; với $\Delta t=1.85$ s cần 33 bước con/bước đồng bộ ⇒ ≈ 0.92 triệu cập nhật ô mỗi bước đồng bộ (đủ nhẹ cho NumPy).

**Tình trạng triển khai trong repo (2026-12-05; không thay thế quy phạm phía trên).** Có hai module tách biệt, không được đánh đồng:

1. `backend/python/shallowwater2d.py` giữ benchmark dam-break 2-D flat-bed dùng Rusanov dimensionally-split. Nó phục vụ kiểm tra bộ giải trên đáy phẳng, biên kín và không đại diện cho ngập đô thị.
2. `backend/python/urban_flood2d.py` hiện thực hai xấp xỉ của §7.5 trên lưới chữ nhật đều: `local_inertial` (mặc định) và `diffusive_wave`. Mỗi mặt ô dùng $\eta=z+h$; mặt nước cân bằng trên đáy biến thiên được kiểm tra bằng lake-at-rest. Thông lượng mặt dùng cùng một giá trị cho hai ô kề nhau (phản đối xứng); donor-cell limiter giới hạn tổng dòng ra để độ sâu không âm và không làm thay đổi tổng thể tích nội miền.

- `local_inertial`: cập nhật lưu lượng mặt theo phương trình Bates–Horritt–Fewtrell; bước thời gian thích nghi dựa trên tốc độ sóng trọng lực và kích thước theo cả hai chiều. Dự báo tăng độ sâu do mưa được tính vào ước lượng CFL trước khi chọn bước.
- `diffusive_wave`: tính thông lượng Manning theo $h_{flow}^{5/3}/(n\sqrt{S})$; bước thời gian được cập nhật theo $D_{max}$ trên lưới 2-D. Nếu mặt nước phẳng, thông lượng bằng 0; `S_min` chỉ là sàn số học cho khuếch tán, không tạo dòng khi chênh cao độ mặt nước bằng 0.
- Nguồn mưa: mưa đều hoặc chuỗi IDF alternating-block từng phút từ §7.2; mỗi bước con lấy phần mưa tương ứng với phút hiện tại và cộng **incremental SCS-CN runoff** từ §7.3. Thấm hậu mưa là sink riêng, mặc định 0, không trừ lại thấm đã nằm trong CN.
- Sink: thoát gộp theo ô; tùy chọn ống thoát chảy đầy dùng `full_pipe_manning_flow` với hệ số năng lực/tắc nghẽn; trạm bơm dùng hysteresis $h_{off}<h_{on}$. Nếu khai báo `head_m` và `efficiency`, công suất/điện năng được tính từ $P_{el}=\rho gH Q/\eta_p$.
- Bất biến: `V_final = V_initial + V_runoff - V_infiltration - V_drainage - V_pumped` trong dung sai; biên ngoài hiện là kín/không thông lượng. Không clipping âm để che sai số bảo toàn; vi phạm sẽ làm solver báo lỗi.
- API phân tích gọi module `urban_flood2d`; dữ liệu trả `nx`, `ny`, `dx_m`, `dy_m`, `cell_order=row-major-yx`, `bed_elevation_m`, `final_depths_m`, `snapshots[].t_s/depths_m/velocity_*`, thể tích và sai số cân bằng. Viewer `/globe3d` dùng chính snapshot đó để tạo tile đáy và mesh nước theo từng ô; độ phóng đại đứng 40× chỉ thuộc renderer.
- **SWE đầy đủ `swe2d.py` (bổ sung 2026-12-06).** Lưới chữ nhật đều, ẩn số $(h, q_x, q_y)$, đáy $z(x,y)$. Thông lượng mặt Rusanov trên trạng thái **tái dựng thủy tĩnh** (Audusse 2004): $z^*=\max(z_L,z_R)$, $h_L^*=\max(0,h_L+z_L-z^*)$, $h_R^*=\max(0,h_R+z_R-z^*)$, cộng hiệu chỉnh áp $\tfrac12 g(h^2-h^{*2})$ ở hai phía mặt nên mặt nước tĩnh được giữ chính xác kể cả qua ô khô/ướt. Ma sát Manning bán ẩn $q\leftarrow q/(1+\Delta t\,g n^2|u|/h^{4/3})$; mưa là phần dư SCS-CN theo phút (bước bị cắt tại ranh giới phút); $\Delta t=\mathrm{CFL}/\max[(|u|+c)/\Delta x+(|v|+c)/\Delta y]$, CFL $\le 0{,}45$. Biên: `wall` (phản xạ) hoặc `open` = thoát tự do, **không nhập nước** (khi dòng đi vào thì phản xạ như tường). Vỡ đê = hạ cao độ ô đỉnh đê tại $t_b$ (chỉ hạ). Sổ thể tích $V_{end}-V_0=V_{rain}+V_{in}-V_{infil}-V_{out}$ đóng ở round-off. Kiểm chứng: lake-at-rest (đáy gò nhô khỏi mặt nước, lưới không vuông, 3 độ phân giải sông–đê), Ritter đáy khô, Stoker đáy ướt, dương độ sâu, thứ tự trục `k=j·nx+i`. Giới hạn còn lại: bậc nhất không gian (khuếch tán số ở mặt sóng), chưa DEM/CRS thật, chưa biên thủy triều/lưu lượng, cảnh demo là tổng hợp.
- Kiểm tra miền hợp lệ: đầu ra có Froude cực đại quan sát; nếu $Fr\ge1$, `validity.status=outside_model_validity` vì §7.5 giới hạn hai xấp xỉ cho dòng dưới tới hạn.

**Giới hạn còn lại:** mô hình `local_inertial`/`diffusive_wave` là xấp xỉ depth-averaged, không phải full 2-D Saint-Venant với đầy đủ advection/động lượng. Địa hình chỉ được nạp thủ công qua `bed_elevation_m`; chưa có DEM/CRS, biên sông/triều, mạng ống động lực, cấu trúc cống/miệng thu chi tiết, độ ẩm đất liên tục, AMR, hiệu chuẩn hoặc validation bằng quan trắc Hà Nội. Các năng lực cống/bơm và tham số Manning vẫn cần nguồn/hiệu chuẩn. Vì vậy solver là prototype vật lý kiểm thử được trên dữ liệu tổng hợp, chưa phải digital twin hoặc dự báo ngập thực địa; Flood-lite vẫn là mô hình chính trong run thường.

### 7.6 Thoát nước (Manning) và trạm bơm

**Manning (T; C).** $V=\dfrac1nR^{2/3}S_0^{1/2}$, $Q=AV$. Cống tròn chảy đầy: $R=D/4$, $A=\pi D^2/4$ ⇒

$$Q_{full}=\frac{\pi}{4n}\Big(\frac D4\Big)^{2/3}D^{2}\sqrt{S_0}=\frac{0.31169}{n}\,D^{8/3}\sqrt{S_0}.$$

Ví dụ (C): $D=1.0$ m, $n=0.013$, $S_0=0.002$ ⇒ $V=1.365$ m/s, $Q_{full}=1.0722$ m³/s. Quy đổi sang cường độ mưa tương đương cho lưu vực $A_{c}$: $r_{cap}=Q\cdot3.6\times10^{6}/A_c$ (mm/h; $Q$ m³/s, $A_c$ m²): 0.5 km² ⇒ 7.72 mm/h; 0.1 km² ⇒ 38.60 mm/h (C). Năng lực gộp theo ô $\bar Q^{dr}_i=\min\big(\kappa\sum Q_{full},\,Q^{inlet}_i\big)$ với $\kappa$ (hệ số quá tải/tắc nghẽn) và $Q^{inlet}$ là **tham số hiệu chuẩn (U)** — chưa có dữ liệu mạng cống Hà Nội, nên khởi tạo theo cường độ thiết kế giả định và hiệu chuẩn bằng điểm ngập (TST-VAL-03).

**Điều kiện kích hoạt “mưa → ngập” (v2 §II.2).** Nước bắt đầu đọng khi nạp vào ô vượt năng lực thoát: $A_i\,\Delta Q_i/1000>\bar Q^{dr}_i\,\Delta\tau$ (cộng thể tích còn lưu). Khi độ sâu ô vượt một ngưỡng của DAT-PRM-08, `MOD-HYD` phát EVT-HYD-01 (chỉ khi *vượt dải ngưỡng*, có trễ, để không làm bus chập chờn).

**Trạm bơm (v2 §7.5).** Quy tắc có trễ: bật khi $h_i\ge h_{on}$, tắt khi $h_i\le h_{off}$ với $h_{off}<h_{on}$; lưu lượng trích $\min(V_i,q^p_i\Delta\tau)$; thể tích bơm tính là **dòng ra biên** trong INV-08. Phương án tối ưu **bơm trước mưa** (LP tối thiểu chi phí điện với $h_i(t)\le h_{\max}$) nằm ở §11.4. Công suất điện: $P_{el}=\dfrac{\rho g H q^p}{\eta_p}$ (W); ví dụ: $q^p=0.5$ m³/s, $H=5$ m, $\eta_p=0.6$ ⇒ 40.9 kW (C).

### 7.7 Từ ô thủy văn sang cạnh mạng (HYD → IMP, KPI-07)

Gọi $\ell_{a,i}$ là chiều dài cạnh $a$ nằm trong ô $i$ (bảng giao cắt dựng ở PIPE-02; $\sum_i\ell_{a,i}=L_a$ trong dung sai hình học). Độ sâu trên cạnh mặc định bảo thủ: $h_a=\max_{i:\ell_{a,i}>0}h_i$; tùy chọn trung bình theo chiều dài $\bar h_a=\sum_i\ell_{a,i}h_i/L_a$ (cờ `edge_depth_mode`, U). **Chiều dài đường ngập (KPI-07):**

$$L^{fl}(t)=\sum_a\sum_i \ell_{a,i}\,\mathbb 1\big[h_i\ge h_{thr}\big]\quad[\mathrm{km}],$$

với $h_{thr}$ trong DAT-PRM-08. Chuyển $h_a$ thành hệ số năng lực/tốc độ/khả năng qua lại là việc của §8 (có trễ trễ–hysteresis); HYD chỉ phát độ sâu. Mọi báo cáo độ sâu **PHẢI** kèm nhãn “trung bình ô, chưa hiệu chỉnh” cho tới khi TST-VAL-03 đạt.

### 7.8 Chất lượng nước sau ngập (Streeter–Phelps; T2, tùy chọn)

Thiếu hụt oxy hòa tan $D(t)$ sau điểm xả (t tính theo ngày; $k_d,k_r$ theo d$^{-1}$):

$$D(t)=\frac{k_dL_0}{k_r-k_d}\big(e^{-k_dt}-e^{-k_rt}\big)+D_0e^{-k_rt},\qquad t_c=\frac1{k_r-k_d}\ln\!\Big[\frac{k_r}{k_d}\Big(1-\frac{D_0(k_r-k_d)}{k_dL_0}\Big)\Big].$$

Điều kiện: $k_r\ne k_d$ và $D_0(k_r-k_d)<k_dL_0$ (nếu không, $D$ chỉ giảm đơn điệu, $t_c=0$). Trường hợp $k_r=k_d=k$: $D(t)=(kL_0t+D_0)e^{-kt}$, $t_c=\dfrac1k-\dfrac{D_0}{kL_0}$. Hiệu chỉnh nhiệt độ (T): $k_T=k_{20}\,\theta^{T-20}$, $\theta_d=1.047$, $\theta_r=1.024$.

Ví dụ (C): $k_d=0.35$, $k_r=0.7$ d$^{-1}$, $L_0=20$, $D_0=1.0$ mg/L ⇒ $t_c=1.8339$ d, $D_c=5.2632$ mg/L; $D(1)=4.659$, $D(3)=4.672$, $D(5)=2.902$ mg/L. Trường hợp $k=0.5$: $t_c=1.9$ d, $D_c=7.7348$ mg/L (kiểm số: cực đại tại 1.900). Ở 25 °C: $k_d=0.4404$, $k_r=0.7881$ d$^{-1}$. **Phạm vi:** mô hình bậc nhất, một đoạn sông, dòng ổn định; bỏ qua phú dưỡng, nhu cầu oxy đáy, BOD nitơ. Không có DAT/KPI nào trong MVP: kích hoạt ở T2 cần change request ([12]) để thêm trường/chỉ số.

### 7.9 Miền hợp lệ, hạn chế và móc kiểm thử

| Mô hình | Miền hợp lệ | Hạn chế chính | Kiểm thử đối chứng |
|---|---|---|---|
| IDF + khối xen kẽ, IDW (MOD-WX) | vùng ≤ ~25 km²; ≥ 3 trạm | mưa đồng nhất; tham số Hà Nội là placeholder | TST-UNIT-07 (tổng khối = $D(T)$; vị trí khối) |
| SCS-CN | $30\le CN\le100$, $\lambda\in[0.05,0.3]$ | thực nghiệm; rất nhạy với $CN$ khi $P\approx I_a$ | TST-MMS-04 (bảng §7.3), TST-UNIT-07 ($\sum\Delta Q=Q(P)$, $0\le Q'<1$) |
| Flood-lite | $S\ge S_{\min}$, ô ≥ 10 m, dòng chậm | không dềnh ngược, không quán tính, proxy trung bình ô | TST-INV-08, TST-INV-09, TST-GOLD-03 (ca 3 ô), TST-UNIT-07 (D8 phi chu trình, trạng thái dừng giải tích) |
| Manning / thoát gộp | $n\in[0.01,0.15]$ (U), $S_0>0$ | không mô hình thủy lực mạng cống | TST-MMS-03 ($Q_{full}$, $V$ theo §7.6) |
| Ngập khuếch tán / quán tính (T2) | Froude $<1$, $h\ge h_{wet}$; lưới row-major-yx | `urban_flood2d.py`: local-inertial/diffusive-wave, closed boundary, nguồn SCS-CN/IDF, sink Manning/bơm; chưa full SWE 2-D/DEM và chưa kiểm định thực địa | lake-at-rest 2-D; bảo toàn thể tích; mưa IDF; Manning; bơm; TST-VAL-08 còn cần benchmark độc lập/GCI |
| Streeter–Phelps (T2) | $k_r\ne k_d$ hoặc dạng suy biến; dòng ổn định | một đoạn, bậc nhất | TST-UNIT-07 (nghiệm giải tích $t_c$, $D_c$) |
| Ghép HYD → IMP → TRF | $h_a$ theo §7.7 | sai số cấp ô so với mặt phố | TST-INT-07, TST-VAL-03 |


## 8. Tác động, hysteresis và cascade (MOD-IMP pos 6; cascade lưới điện ở T2)

**Phạm vi.** `MOD-IMP` (T1, P3) biến trường nguy cơ — độ sâu ngập (§7.7) và, ở T2, trạng thái điện (§9) — thành **hệ số tác động** lên mạng đường: `cap_factor` $\phi_q$, `speed_factor` $\phi_v$, `passable` (DAT-IMP-01/02/03). Yêu cầu: REQ-F-14 (T1), REQ-F-44 (T2). **Phụ thuộc:** độ sâu cạnh §7.7; quy tắc nhất quán FD §3.5 ($\phi_q\le\phi_v$); `MOD-NET` giữ `status`/`cap_eff` (DAT-NET-10/11). **Móc kiểm thử:** TST-UNIT-08, TST-INT-07, TST-VAL-03, TST-INV-09, TST-VAL-08.

### 8.1 Hợp đồng của MOD-IMP

| Hạng mục | Nội dung |
|---|---|
| Đầu vào | $h_a(t)$ (m; DAT-HYD-03 qua §7.7); cơ cấu dòng $s_k$ (DAT-DEM-03); PCE $e_k$ (DAT-PRM-04); ngưỡng và tham số lọc (DAT-PRM-08); T2: trạng thái điện vùng (DAT-PWR-04) |
| Đầu ra (chủ sở hữu duy nhất) | $\phi_q,\phi_v\in[0,1]$ và `passable` cho mỗi cạnh (DAT-IMP-01/02/03); sự kiện EVT-IMP-01 khi $\lvert\Delta\phi_q\rvert\ge\delta_\phi$ hoặc `passable` đổi (tối đa 1 sự kiện/cạnh/bước đồng bộ) |
| Bất biến | (i) $0\le\phi_q\le\phi_v\le1$ (§3.5); (ii) đường cong thô $\phi^{\ast}(h)$ không tăng theo độ sâu; (iii) tất định (không dùng RNG); (iv) IMP **không** ghi `status`: NET đặt $\text{closed}=\text{scn\_closed}\lor\lnot\text{passable}$ |
| Thời điểm | pos 6, sau HYD (4) và PWR (5), trước NET (7): hiệu lực ngay trong bước đồng bộ hiện tại cho NET → ASG → TRF (ADR-041). Bơm (HYD, pos 4) đọc trạng thái điện của bước **trước** (trễ một bước) |

### 8.2 Đường cong độ sâu → hệ số

Gộp các lớp PCE của §3.6 thành ba nhóm tác động $g\in\{\mathrm{2W},\mathrm{CAR},\mathrm{HV}\}$ (2W = `BIKE`+`MC`; HV = `TRK2`+`BUS_L`+`TRAILER`). Tỉ phần PCU của nhóm và hàm dốc tuyến tính theo độ sâu:

$$\pi_g=\frac{\sum_{k\in g}s_k\,e_k}{\overline{\mathrm{PCE}}},\qquad r_g(h)=\min\Big\{1,\ \max\Big\{0,\ 1-\frac{h-h^{ok}_g}{h^{stop}_g-h^{ok}_g}\Big\}\Big\},\quad 0\le h^{ok}_g<h^{stop}_g .$$

$$\phi_q^{\ast}(h)=\sum_g\pi_g\,r_g(h),\qquad \phi_v^{\ast}(h)=v^{f}_{\min}+\big(1-v^{f}_{\min}\big)\,\phi_q^{\ast}(h).$$

Vì $\phi_v^{\ast}-\phi_q^{\ast}=v^{f}_{\min}\,(1-\phi_q^{\ast})\ge0$ nên quy tắc $\phi_q\le\phi_v$ của §3.5 **đúng theo cấu trúc**; khi $h\ge\max_g h^{stop}_g$ ta có $\phi_q^{\ast}=0$ và $\phi_v^{\ast}=v^{f}_{\min}$ (tốc độ “bò”). $\phi_q$ là phần dòng (tính theo PCU) còn qua được; mỗi $r_g$ không tăng theo $h$ nên $\phi^{\ast}$ cũng vậy.

**Tham số minh họa (U — giá trị giữ chỗ, KHÔNG phải số đo Hà Nội; thay bằng bộ hiệu chuẩn ở TST-VAL-03):**

| Nhóm | Tỉ phần theo số xe $s_g$ | PCE nhóm | $h^{ok}_g$ (m) | $h^{stop}_g$ (m) |
|---|---|---|---|---|
| 2W (xe máy, xe đạp) | 0.80 | 0.3 | 0.05 | 0.20 |
| CAR (xe con) | 0.15 | 1.0 | 0.10 | 0.35 |
| HV (tải, buýt lớn) | 0.05 | 2.0 | 0.15 | 0.50 |

Với $v^{f}_{\min}=0.2$: $\overline{\mathrm{PCE}}=0.490$ và $\pi=(0.4898,\,0.3061,\,0.2041)$ **(C)**. Giá trị đầu ra:

| Độ sâu $h$ (m) | 0.00 | 0.05 | 0.10 | 0.15 | 0.20 | 0.30 | 0.40 | 0.50 |
|---|---|---|---|---|---|---|---|---|
| $\phi_q^{\ast}$ | 1.0000 | 1.0000 | 0.8367 | 0.6122 | 0.3586 | 0.1778 | 0.0583 | 0.0000 |
| $\phi_v^{\ast}$ | 1.0000 | 1.0000 | 0.8694 | 0.6898 | 0.4869 | 0.3423 | 0.2466 | 0.2000 |

**(C)** — $\phi_q^{\ast}\le\phi_v^{\ast}$ ở mọi hàng. **Độ sâu cạnh** $h_a$ lấy theo §7.7 (mặc định $\max$ theo ô; bảo thủ). Ở T2 có thể thêm tiêu chí động $h\cdot u$ (độ sâu × vận tốc dòng, DAT-HYD-06) — ngưỡng chưa có nguồn đã kiểm chứng nên **U**, mặc định tắt.

### 8.3 Hysteresis, thời gian chờ và giới hạn tốc độ hồi phục

Nước rút nhanh hơn đường phố hồi phục (xe chết máy, bùn, dọn dẹp). IMP áp **bộ lọc bất đối xứng** lên $\phi_q$ (giá trị áp dụng $\phi_t$, bộ đếm $n_t$): giảm **ngay**, tăng **trễ và có tốc độ tối đa**.

$$\phi_t=\begin{cases}\phi_t^{\ast},\ n_t\leftarrow0 & \text{nếu }\phi_t^{\ast}<\phi_{t-1}\\[2pt] \phi_{t-1} & \text{nếu }\phi_t^{\ast}\ge\phi_{t-1}\ \text{và}\ n_t<T_{dwell}\quad(n_t\leftarrow n_{t-1}+1)\\[2pt] \min\{\phi_t^{\ast},\ \phi_{t-1}+r_{rec}\} & \text{nếu }\phi_t^{\ast}\ge\phi_{t-1}\ \text{và}\ n_t\ge T_{dwell}\end{cases}$$

Sau lọc: $\phi_{v,t}=v^{f}_{\min}+(1-v^{f}_{\min})\phi_{q,t}$ (giữ $\phi_q\le\phi_v$). **Khả năng qua lại** dùng bộ kích Schmitt, $\phi_{close}<\phi_{open}$:

$$\text{passable}_t=\begin{cases}\text{false}&\text{nếu passable}_{t-1}\ \wedge\ \phi_t\le\phi_{close}\\ \text{true}&\text{nếu }\lnot\text{passable}_{t-1}\ \wedge\ \phi_t\ge\phi_{open}\\ \text{passable}_{t-1}&\text{còn lại}\end{cases}$$

| Tham số (DAT-PRM-08) | Mặc định | Nhãn | Ý nghĩa |
|---|---|---|---|
| $T_{dwell}$ | 2 bước đồng bộ | U | số bước điều kiện tốt liên tiếp trước khi cho hồi phục |
| $r_{rec}$ | 0.10 / bước | U | độ tăng $\phi_q$ tối đa mỗi bước (60 s) |
| $\phi_{close},\ \phi_{open}$ | 0.05, 0.20 | U | đóng/mở lại cạnh (chống nhấp nháy) |
| $\delta_\phi$ | 0.02 | U | độ nhạy phát EVT-IMP-01 |
| $v^{f}_{\min}$ | 0.2 | U | sàn hệ số tốc độ |

**Ví dụ (C)** — dùng tham số §8.2 và dãy độ sâu $0,\,0.10,\,0.25,\,0.40,\,0.45,\,0.30,\,0.20,\,0.12,\,0.08,\,0.04,\,0.02,\,0,\dots$ (mỗi bước 60 s):

| Bước $k$ | $h$ (m) | $\phi^{\ast}$ | $\phi$ áp dụng | passable |
|---|---|---|---|---|
| 0 | 0.00 | 1.0000 | 1.0000 | true |
| 1 | 0.10 | 0.8367 | 0.8367 | true |
| 2 | 0.25 | 0.2682 | 0.2682 | true |
| 3 | 0.40 | 0.0583 | 0.0583 | true |
| 4 | 0.45 | 0.0292 | 0.0292 | **false** |
| 5 | 0.30 | 0.1778 | 0.0292 | false (chờ, $n=1$) |
| 6 | 0.20 | 0.3586 | 0.1292 | false |
| 7 | 0.12 | 0.7469 | 0.2292 | **true** ($\ge0.20$) |
| 8 | 0.08 | 0.9020 | 0.3292 | true |
| 9 | 0.04 | 1.0000 | 0.4292 | true |
| 10–14 | 0.02 → 0 | 1.0000 | 0.5292 → 0.9292 | true |
| 15 | 0.00 | 1.0000 | 1.0000 | true |

Đọc kết quả: nước thực sự hết ảnh hưởng từ $k=9$ ($\phi^{\ast}=1$) nhưng $\phi$ chỉ về 1 ở $k=15$ — trễ 6 phút mô phỏng; cạnh mở lại ở $k=7$ khi $\phi=0.2292$ dù $\phi^{\ast}$ đã 0.7469. Độ trễ này đi vào KPI-12 (thời gian phục hồi, §15) — báo cáo **PHẢI** nêu $T_{dwell}$ và $r_{rec}$ vì chúng quyết định trực tiếp KPI-12.

**Tính chất (kiểm bằng TST-UNIT-08):** (P1) $\phi_t\in[0,1]$; (P2) $\phi_t$ giảm tức thời nhưng tăng không quá $r_{rec}$ mỗi bước; (P3) với $h$ không đổi, $\phi_t\to\phi^{\ast}$ hữu hạn bước; (P4) tất định theo dãy $h$; (P5) không có nhấp nháy `passable` khi $\phi$ dao động trong $(\phi_{close},\phi_{open})$.

### 8.4 Cascade trên mạng có sức chứa (Motter–Lai, dùng cho lưới điện T2)

Mô hình cascade tổng quát (Motter & Lai 2002, T): mỗi phần tử $l$ có tải ban đầu $f_l(0)$ và sức chứa $C_l=(1+\alpha)\,\lvert f_l(0)\rvert$ ($\alpha\ge0$ = hệ số dung sai); phần tử quá tải bị loại, tải được phân phối lại (ở đây: **giải lại dòng công suất** §9.2), lặp tới khi không còn quá tải. Khi có định mức nhiệt thật (DAT-PWR-02) thì $C_l=\text{rating}_l$; công thức $(1+\alpha)\lvert f_l(0)\rvert$ chỉ dành cho mạng tổng hợp và so sánh topology.

```text
procedure CASCADE(network, f(0), alpha, init_trips, mode):        # mode ∈ {worst_first, simultaneous}
   C_l ← (1+alpha)·|f_l(0)| for every line l ; remove init_trips
   repeat
       split into islands (connected components); in each island balance gen/load:
            if gen > load: scale generators by load/gen ; if load > gen: shed loads by gen/load (proportional)
       solve DC flows per island (P = Bθ, one slack per island)
       O ← { l : |f_l| > C_l }
       if O = ∅ : break
       if mode = worst_first : O ← { argmax_l |f_l|/C_l }            # tie-break: smallest line id (determinism, INV-13)
       remove O
   return tripped lines, served fraction = Σ served loads / Σ initial loads
```

**Ví dụ (C)** — vòng 4 nút, 5 đường dây (§9.2), cắt khởi đầu đường $(0,2)$:

| $\alpha$ | Chế độ | Đường bị loại (theo thứ tự) | Số vòng | Tải được cấp |
|---|---|---|---|---|
| 0.20 | worst-first | $(0,2)$ | 0 | 100 % |
| 0.20 | simultaneous | $(0,2)$ | 0 | 100 % |
| 0.10 | worst-first | $(0,2),(3,0),(2,3)$ | 2 | 62.5 % |
| 0.10 | simultaneous | $(0,2),(3,0),(1,2),(2,3)$ | 2 | 0 % |
| 0.05 | worst-first | $(0,2),(3,0),(2,3)$ | 2 | 62.5 % |
| 0.05 | simultaneous | $(0,2),(1,2),(3,0)$ | 1 | 0 % |

**Bài học (ràng buộc báo cáo).** (1) Kết quả **nhạy với $\alpha$**: từ 0.20 xuống 0.10 chuyển “không cascade” thành mất 37.5 % tải. (2) Chế độ cập nhật làm đổi hẳn kết cục (62.5 % so với 0 %); “worst-first” mô phỏng bảo vệ phối hợp theo thời gian, “simultaneous” là cận bi quan. Do đó báo cáo cascade **PHẢI** nêu $\alpha$ (hoặc rating), chế độ, quy tắc cân bằng đảo, và trình bày **đường bao** (cả hai chế độ) thay vì một con số; không dùng kết quả như dự báo (nhãn **U** cho mọi dải $\alpha$ thực tế).

### 8.5 Chỉ số lan truyền $R_c(t)$ (heuristic sàng lọc)

Ma trận “thế hệ kế tiếp” từ hệ số phân phối lại LODF (§9.2): $M_{lk}=\mathbb 1\big[\,\lvert f_l+\mathrm{LODF}_{lk}f_k\rvert>C_l\,\big]$ (mất đường $k$ làm quá tải đường $l$ ở thế hệ đầu). Chỉ số

$$R_c(t)=\rho\big(M(t)\big)\quad(\text{bán kính phổ}),$$

tính lại mỗi khi tải hoặc topology đổi (tên “dynamic cascade number”). **Ví dụ (C)** trên cùng vòng 4 nút:

| $\alpha$ | Con của mỗi đường (tổng cột $M$) | $R_c$ | Kích thước cascade thực (worst-first) khởi từ từng đường |
|---|---|---|---|
| 0.20 | 2, 4, 1, 3, 0 | 1.879 | 3, 4, 3, 3, 1 |
| 0.10 | 2, 4, 2, 3, 1 | 2.414 | 3, 4, 3, 3, 3 |
| 0.05 | 2, 4, 2, 3, 2 | 2.651 | 3, 4, 3, 3, 3 |

**Cách dùng đúng:** $R_c>1$ ⇒ mạng *dễ tổn thương* theo xấp xỉ phân nhánh (một hỏng hóc trung bình kéo theo hơn một hỏng hóc nữa); $R_c<1$ ⇒ hỏng hóc nhỏ có xu hướng tự tắt. **Giới hạn (U):** $M$ dùng dòng cơ sở nên bỏ qua tích lũy, thứ tự và tách đảo — ví dụ trên cho $R_c=1.879>1$ nhưng khởi từ $(0,2)$ ở $\alpha=0.20$ không cascade (kích thước 1). Đây là **chỉ số sàng lọc để xếp hạng điểm yếu**, không phải ngưỡng pha; chi phí $O(m\,n^{2})$ cho LODF nên giới hạn ở $m\lesssim$ vài trăm đường dây.

### 8.6 Nguồn nguy cơ → hệ số tác động

| Nguồn | Tier | Cơ chế | Hệ số / trường ghi | Chủ ghi cuối |
|---|---|---|---|---|
| Độ sâu ngập $h_a$ | T1 | §8.2–§8.3 | $\phi_q,\phi_v$, `passable` (DAT-IMP-01/02/03) | IMP → NET (`closed`) |
| Mất điện vùng → đèn tắt | T2 | nút tín hiệu hóa thành điều khiển dừng (all-way stop) | $\phi_q\leftarrow\kappa_{stop}$ tại nút (DAT-PRM-03), $\phi_v$ theo §8.2 | IMP |
| Mất điện kéo (metro) | T2 | gián đoạn tuyến sau thời gian dự phòng $T_{ups}$ (U) | EVT-MTR-01 (§6.4) | MTR |
| Mất điện bơm thoát nước | T2 | $q^p\leftarrow0$ ở bước kế (trễ một bước) | DAT-HYD-07 (§7.6) | HYD |
| Đóng đường theo kịch bản (SCN) | T1 | sự kiện rời rạc, không qua IMP | `status` (DAT-NET-10) | NET |

NET hợp nhất $\text{closed}=\text{scn\_closed}\lor\lnot\text{passable}$ để tránh hai module cùng ghi một trường (INV-14).

### 8.7 Miền hợp lệ, hạn chế và móc kiểm thử (§8)

| Mô hình | Miền hợp lệ | Hạn chế chính | Kiểm thử |
|---|---|---|---|
| Đường cong tác động | $h\in[0,1]$ m, đường phố đô thị | ngưỡng là giữ chỗ; bỏ qua vận tốc dòng, dị vật, địa hình lòng đường | TST-UNIT-08 (đơn điệu, $\phi_q\le\phi_v$, bảng §8.2), TST-VAL-03 |
| Lọc hysteresis | bước 60 s | $T_{dwell}$, $r_{rec}$ chưa hiệu chuẩn; ảnh hưởng trực tiếp KPI-12 | TST-UNIT-08 (bảng §8.3 tái lập từng số), TST-INV-09 |
| Cascade Motter–Lai | lưới nhỏ–vừa, DC | chế độ cập nhật và $\alpha$ quyết định kết cục (§8.4) | TST-VAL-08 (N−1 và cascade trên ca chuẩn), TST-INV-13 |
| $R_c$ | $m\lesssim$ vài trăm | chỉ sàng lọc, không phải ngưỡng pha | TST-UNIT-08 (bảng §8.5) |
| Ghép IMP → NET → TRF | ngập ≥ 1 cạnh | độ phân giải cấp ô | TST-INT-07 |

---

## 9. Lưới điện và pin Li-ion (MOD-PWR pos 5; T2, P10)

**Phạm vi.** Toàn bộ §9 thuộc **T2** (REQ-F-44); MVP **không** có MOD-PWR (NB-07: không có dòng công suất AC đầy đủ và EMT). Mục đích: ước lượng ảnh hưởng mất điện lên tín hiệu, bơm, metro (§8.6) và cascade (§8.4). **Phụ thuộc:** bước đồng bộ §2 (lưới được giải lại *khi tải hoặc topology đổi*, §2.3), IMP §8. **Móc kiểm thử:** TST-VAL-08 (ca IEEE chuẩn, LODF so với giải lại, đối chiếu AC), TST-INV-01, TST-INV-09, TST-UNIT-14. Tham số thiết bị (điện kháng, định mức, đường chi phí máy phát, tham số pin) là **dữ liệu thiết bị T2** mở rộng DAT-PWR-01…04 qua change request ([12]) khi P10 bắt đầu; không thêm DAT-PRM-nn trong MVP.

### 9.1 Giả thiết và thực thể

Nút (bus) $i$, đường dây $l=(i,j)$ với điện kháng $x_l$ (pu) và định mức $F_l^{\max}$ (MW), máy phát $g$ với đường chi phí $c_g(P)=a_gP^{2}+b_gP$, tải $P^{d}_i$ (MW), pin. **Giả thiết DC (T):** $\lvert V_i\rvert\approx1$ pu, $\sin\theta_{ij}\approx\theta_{ij}$, $\cos\theta_{ij}\approx1$, điện trở $r\ll x$, không tổn thất; trạng thái **tựa tĩnh** ở thang $\Delta\tau=60$ s (động học điện từ ms–s không mô hình hóa).

### 9.2 Dòng công suất DC, PTDF và LODF

Với ma trận độ dẫn $B$ ($B_{ii}=\sum_{l\ni i}1/x_l$, $B_{ij}=-\sum_{l=(i,j)}1/x_l$) và công suất bơm ròng $P=P^{g}-P^{d}$ (cân bằng $\sum_iP_i=0$ trong mỗi đảo):

$$P=B\,\theta,\qquad f_l=\frac{\theta_i-\theta_j}{x_l}\quad(l=(i,j)).$$

$B$ suy biến hạng $n-c$ ($c$ = số đảo): chọn một nút tham chiếu (slack) mỗi đảo và giải hệ rút gọn; $B$ thưa, đối xứng, nửa xác định dương ⇒ phân rã Cholesky thưa. Với $X=B^{+}$ (nghịch đảo giả), chuyển $1$ pu từ $m$ sang $n$ gây dòng trên đường $l=(i,j)$:

$$\mathrm{PTDF}_{l,mn}=\frac{X_{im}-X_{in}-X_{jm}+X_{jn}}{x_l},\qquad \mathrm{LODF}_{lk}=\frac{\mathrm{PTDF}_{l,(i_kj_k)}}{1-\mathrm{PTDF}_{k,(i_kj_k)}},\qquad f_l'=f_l+\mathrm{LODF}_{lk}\,f_k .$$

Điều kiện: $1-\mathrm{PTDF}_{kk}\ne0$; nếu đường $k$ là **cầu** (mất nó tách đảo) thì LODF không xác định ⇒ chuyển sang nhánh tách đảo (cân bằng từng đảo như §8.4).

**Ví dụ (C).** Bốn nút $\{0,1,2,3\}$; đường $(0,1),(1,2),(2,3),(3,0)$ với $x=0.1$ và $(0,2)$ với $x=0.2$; nút 0 là slack. Bơm ròng $P=(0,\,-0.8,\,+0.5,\,+0.3)$ pu. Kết quả: $\theta=(0,\,-0.03167,\,0.01667,\,0.02333)$ rad; dòng $f_{01}=0.31667$, $f_{12}=-0.48333$, $f_{23}=-0.06667$, $f_{30}=0.23333$, $f_{02}=-0.08333$ pu. **Kiểm cân bằng tại nút 0:** $f_{01}+f_{02}-f_{30}=0.31667-0.08333-0.23333=0.00000=P_0$ **(C)**. Mất đường $(0,2)$: LODF dự đoán $f_{01}=0.275$, $f_{12}=-0.525$, $f_{23}=-0.025$, $f_{30}=0.275$ — trùng giải lại toàn bộ với sai khác lớn nhất $1.1\times10^{-16}$ **(C)**.

### 9.3 An ninh N−1 và dòng AC (đối chiếu)

**Sàng lọc N−1 (T):** với mỗi $k$, tính $f_l'=f_l+\mathrm{LODF}_{lk}f_k$ cho mọi $l\ne k$; vi phạm khi $\lvert f_l'\rvert>F_l^{\max}$; hệ thống “N−1 an toàn” nếu không có vi phạm nào. Chi phí $O(m^{2})$ sau một lần tính $X$. Kết quả nạp vào EVT-PWR-01/02 và chỉ số $R_c$ (§8.5).

**AC (chỉ làm chuẩn đối chiếu, T):** $P_i=V_i\sum_jV_j(G_{ij}\cos\theta_{ij}+B_{ij}\sin\theta_{ij})$, $Q_i=V_i\sum_jV_j(G_{ij}\sin\theta_{ij}-B_{ij}\cos\theta_{ij})$; Newton–Raphson $[\Delta\theta;\Delta V]=-J^{-1}[\Delta P;\Delta Q]$ hội tụ bậc hai gần nghiệm, có thể phân kỳ ở điều kiện stress. TST-VAL-08 so dòng DC với AC trên ca IEEE chuẩn và **báo cáo sai số thực đo** thay vì khẳng định “vài %” (số này U cho tới khi đo).

### 9.4 Nguồn phát và nhu cầu

**Tải:** $P^{d}_b(t)=P^{d,0}_b\,\varphi_b(t)$ với hồ sơ giờ $\varphi_b$ (dữ liệu, U). **Gió (T):** $\dfrac{P}{P_r}=\dfrac{v^{3}-v_{ci}^{3}}{v_r^{3}-v_{ci}^{3}}$ khi $v_{ci}\le v<v_r$; $=1$ khi $v_r\le v<v_{co}$; $=0$ ngoài dải; ví dụ $v_{ci}=3$, $v_r=12$, $v_{co}=25$ m/s ⇒ $v=8\to0.2851$, $v=12\to1$, $v=25\to0$ **(C)**. **Quang điện (T):** $P=\eta A G\,[1-\gamma(T_c-25)]$ ($\gamma<0$ hệ số nhiệt). Hai nguồn này chỉ là *giá trị đầu vào có nhãn U*; không có dữ liệu Hà Nội đã kiểm chứng trong dự án.

### 9.5 Điều độ kinh tế và OPF

**Điều độ kinh tế (T).** $\min\sum_g(a_gP_g^{2}+b_gP_g)$ với $\sum_gP_g=D$, $P_g^{\min}\le P_g\le P_g^{\max}$. Điều kiện KKT cho nghiệm theo giá biên $\lambda$: $P_g(\lambda)=\mathrm{clip}\big((\lambda-b_g)/(2a_g),\,P_g^{\min},\,P_g^{\max}\big)$; tìm $\lambda$ bằng chia đôi sao cho $\sum_gP_g(\lambda)=D$ (hàm đơn điệu tăng theo $\lambda$). **Ví dụ (C):** ba máy $(a,b,P^{\min},P^{\max})=(0.004,8,50,300),\,(0.006,7,50,250),\,(0.005,9,30,200)$, $D=500$ MW ⇒ $\lambda=9.6757$, $P=(209.459,\,222.973,\,67.568)$ MW, tổng $500.000$, chi phí (không phần cố định) $4341.22$.

**DC-OPF (T, tùy chọn P10):** thêm $B\theta=P^{g}-P^{d}$ và $\lvert(\theta_i-\theta_j)/x_l\rvert\le F_l^{\max}$ — bài toán lồi (QP, hoặc LP nếu chi phí tuyến tính từng đoạn). **AC-OPF là phi lồi** (nhiều cực trị cục bộ; có nới lỏng SOCP/SDP) — **không** triển khai (NB-07).

### 9.6 Pin Li-ion (lưu trữ lưới, đội xe điện)

Mô hình Thevenin một mạch RC (T), dòng $I>0$ khi xả:

$$\mathrm{SoC}_{k+1}=\mathrm{SoC}_k-\eta\,\frac{I_k\,\Delta t}{3600\,Q_n},\qquad V_{1,k+1}=V_{1,k}\,e^{-\Delta t/\tau}+I_kR_1\big(1-e^{-\Delta t/\tau}\big),\ \ \tau=R_1C_1,\qquad V_{term}=\mathrm{OCV}(\mathrm{SoC})-I\,R_0-V_1 .$$

$\eta=1$ khi xả, $\eta=\eta_c<1$ khi sạc (U); $Q_n$ tính bằng Ah. Rời rạc hóa theo công thức đúng (mũ) nên **không** mất ổn định với $\Delta t$ lớn. Ràng buộc $\mathrm{SoC}_{\min}\le\mathrm{SoC}\le\mathrm{SoC}_{\max}$ và giới hạn công suất; $\mathrm{OCV}(\mathrm{SoC})$ là bảng theo hóa học pin (U). Hiệu ứng Peukert (T): dung lượng hiệu dụng $C_{eff}/C_n=(I/I_{ref})^{1-k}$, $I_{ref}=C_n/H$, $k\approx1.0$–$1.1$ cho Li-ion (U). Không mô hình hóa nhiệt, lão hóa, cân bằng cell.

**Ví dụ (C).** $R_0=0.010$ Ω, $R_1=0.015$ Ω, $C_1=2000$ F ⇒ $\tau=30$ s; $I=10$ A: $V_1=0.15\,(1-e^{-t/30})$ ⇒ $t=10$ s: $0.04252$ V; $30$ s: $0.09482$ V; $60$ s: $0.12970$ V; $300$ s: $0.14999$ V (tổng sụt áp $IR_0+V_1$: $0.14252\to0.24999$ V; đệ quy 30 bước $\Delta t=10$ s trùng nghiệm đóng). Coulomb: $Q_n=50$ Ah, 10 A trong 30 phút từ $\mathrm{SoC}=0.9$ ⇒ $0.8000$. Peukert: $C_n=50$ Ah, $H=20$ h ⇒ $I_{ref}=2.5$ A; $I=100$ A, $k=1.05$ ⇒ $C_{eff}/C_n=0.8316$, thời gian chạy $24.95$ phút so với lý tưởng $30$ phút.

### 9.7 Đảo, cắt tải ưu tiên và liên kết với đô thị

Khi một đảo thiếu phát điện ($\text{gen}<\text{load}$), PWR cắt tải **tỉ lệ** (§8.4) hoặc theo **bậc ưu tiên** do dữ liệu quy định (ví dụ y tế, kéo metro, tín hiệu, bơm trước dân dụng — danh sách và thứ tự là **U**, cần cơ quan vận hành xác nhận). Chỉ số đầu ra: tỉ lệ tải được cấp, thời gian mất điện theo vùng, và trạng thái nút để IMP áp dụng §8.6. Cập nhật **chỉ phát sự kiện khi trạng thái đổi** (EVT-PWR-01/02) để bus không bị ngập.

### 9.8 Miền hợp lệ, hạn chế và móc kiểm thử (§9)

| Mô hình | Miền hợp lệ | Hạn chế chính | Kiểm thử |
|---|---|---|---|
| Dòng công suất DC | lưới **truyền tải** (X ≫ R), điện áp ≈ 1 pu, góc nhỏ | **sai** cho lưới phân phối trung/hạ thế (R/X cao, điện áp biến động) ⇒ phân tích phân phối ngoài phạm vi (NB-07) | TST-VAL-08 (đối chiếu AC trên ca IEEE) |
| PTDF/LODF | cạnh không phải cầu | không có phản ứng điện áp/công suất phản kháng | TST-VAL-08 (LODF so với giải lại, sai khác ≈ $10^{-16}$ trên ví dụ §9.2) |
| Điều độ kinh tế | chi phí bậc hai lồi, không ràng buộc dòng | bỏ ràng buộc tăng/giảm tải, khởi động | TST-VAL-08 (nghiệm giải tích KKT, ví dụ §9.5) |
| Pin Thevenin | SoC trong $[\mathrm{SoC}_{\min},\mathrm{SoC}_{\max}]$, nhiệt độ cố định | không nhiệt/lão hóa; OCV là bảng U | TST-UNIT-14 (đơn vị), TST-INV-09 (SoC hữu hạn, trong biên) |
| Bảo toàn công suất | mỗi đảo | cân bằng đảo bằng cắt tải tỉ lệ là giả thiết đơn giản | TST-INV-01 (tổng bơm ròng mỗi đảo ≈ 0 sau cân bằng) |


## 10. Chất lượng không khí (MOD-AIR pos 13; T2, P10)

**Phạm vi.** Toàn bộ §10 thuộc **T2** (REQ-F-44); MVP không có MOD-AIR. Đầu ra: nồng độ PM₂.₅ sơ cấp và NO₂ tại lưới thu (DAT-AIR-02, µg/m³), chỉ số AQI (DAT-AIR-03) và sự kiện EVT-AIR-01. (KPI-13 là *proxy phát thải CO₂e* ở §3.9, không phải AQI.) **Phụ thuộc:** phát thải từ TRF (§3.9, DAT-PRM-11), khí tượng T2 từ WX (DAT-WX-03/04/05, §7.2), bảng AQI Việt Nam (EV-026; đối chiếu quyết định đã ký ở P10-AIR-01). **Móc kiểm thử:** TST-VAL-08 (nghiệm giải tích plume Gauss), TST-UNIT-14, TST-INV-09.

### 10.1 Giả thiết và phạm vi

| Hạng mục | Quy định | Nhãn |
|---|---|---|
| Chất ô nhiễm | PM₂.₅ **sơ cấp** từ giao thông; NO₂ qua cân bằng quang hóa (§10.5). **Không** có aerosol thứ cấp, O₃ động học, bụi xây dựng, công nghiệp, đốt rác (thiếu dữ liệu) | U |
| Nồng độ tổng | $C_{tot}=C_{bg}+C_{plume}$; $C_{bg}$ là hằng cấu hình hoặc lấy từ quan trắc (DAT-OBS-05) — **chỉ để đồng hóa/so sánh**, tuân thủ giấy phép (aqicn không tái phân phối, EV-027; OpenAQ điều khoản bên thứ ba, EV-028) | W |
| Thời gian | trạng thái dừng cho mỗi bước 300 s (cùng khí tượng); AQI theo giờ cần NowCast (§10.6) | T |
| Địa hình | phẳng; **không** mô hình hẻm phố (street canyon); mô hình kiểu OSPM là hướng mở nếu hiệu chuẩn đòi hỏi | U |
| Chi phí | $\le R\times S$ cặp nguồn–điểm thu mỗi lần cập nhật (ví dụ $5000\times3000=1.5\times10^{7}$); chỉ xét cặp trong bán kính 2 km (U); thời gian đo ở BM-SIM-02 | U |

### 10.2 Nguồn phát thải (cầu nối từ §3.9)

Với cạnh $i$ (chiều dài $L_i$), vận tốc trung bình $v_i$, lưu lượng PCU $\dot y_i$ [PCU/s] và tỉ phần xe $s_k$ (DAT-DEM-03), cường độ nguồn đường (g/(m·s)):

$$q_{l,i}=\frac{1}{1000}\sum_k\mathrm{EF}^{PM}_k(v_i)\,\dot n_{k,i},\qquad \dot n_{k,i}=\frac{s_k\,\dot y_i}{\overline{\mathrm{PCE}}}\ \ [\text{xe/s}],$$

với $\mathrm{EF}^{PM}_k(v)$ [g/(xe·km)] theo nhóm vận tốc (DAT-PRM-11; bảng giữ chỗ **U**). Cạnh được chia thành đoạn $\le100$ m; mỗi đoạn là nguồn điểm hoặc đoạn đường (§10.3).

### 10.3 Plume Gauss và hệ số khuếch tán đô thị Briggs

Nguồn điểm mặt đất–hiệu dụng cao $H$, gió $u$ dọc trục $x$, nồng độ mặt đất (phản xạ đất) tại $(x,y)$ (T):

$$C(x,y,0)=\frac{Q}{\pi\,u\,\sigma_y\sigma_z}\exp\!\Big(-\frac{y^{2}}{2\sigma_y^{2}}\Big)\exp\!\Big(-\frac{H^{2}}{2\sigma_z^{2}}\Big).$$

Nguồn đường vô hạn vuông góc với gió, cường độ $q_l$ [g/(m·s)] (T): $C(x)=\sqrt{2/\pi}\;\dfrac{q_l}{u\,\sigma_z(x)}\exp\!\big(-H^{2}/2\sigma_z^{2}\big)$. Nguồn đường hữu hạn hoặc lệch hướng gió: cộng chồng các nguồn điểm dọc đoạn với bước $\le\sigma_y(x)/2$ (T).

**Hệ số Briggs đô thị** ($x$ [m], $\sigma$ [m]) — lớp A–B, C, D đã đối chiếu (W, cyclone.unbc.ca; E–F xem dưới):

| Lớp | $\sigma_y$ | $\sigma_z$ |
|---|---|---|
| A–B | $0.32\,x\,(1+0.0004x)^{-1/2}$ | $0.24\,x\,(1+0.001x)^{+1/2}$ |
| C | $0.22\,x\,(1+0.0004x)^{-1/2}$ | $0.20\,x$ |
| D | $0.16\,x\,(1+0.0004x)^{-1/2}$ | $0.14\,x\,(1+0.0003x)^{-1/2}$ |
| E–F | **U** (hệ số $\sigma_z$ mâu thuẫn giữa các nguồn: $0.0015$ so với $0.00015$) | **U** |

**Chính sách lớp E–F (ban đêm, ổn định):** chưa đóng được hệ số ⇒ AIR **không** chạy lớp E–F; khi $\text{stability}\in\{E,F\}$ dùng lớp D và gắn cờ `stability_unverified` (kết quả ban đêm có xu hướng *đánh giá thấp* nồng độ). Kiểm tra ở P10-AIR-01.

**Giá trị tính lại (C):**

| Lớp | $x$ = 100 m ($\sigma_y/\sigma_z$) | $x$ = 500 m | $x$ = 1000 m |
|---|---|---|---|
| A–B | 31.38 / 25.17 | 146.06 / 146.97 | 270.45 / 339.41 |
| C | 21.57 / 20.00 | 100.42 / 100.00 | 185.93 / 200.00 |
| D | 15.69 / 13.79 | 73.03 / 65.28 | 135.22 / 122.79 |

Ví dụ điểm ($Q=1$ g/s, $u=3$ m/s, $x=200$ m, $H=0$): lớp C ⇒ $62.7$ µg/m³; lớp D ⇒ $126.7$ µg/m³ (ổn định hơn ⇒ nồng độ cao hơn); lớp D với $H=20$ m ⇒ $96.7$ µg/m³ (hệ số $0.7631$); lệch trục $y=40$ m ⇒ $54.5$ µg/m³. Nguồn đường $q_l=10^{-3}$ g/(m·s), $u=3$ m/s, lớp D: $x=100/200/500$ m ⇒ $19.28/9.78/4.07$ µg/m³; lớp C: $13.30/6.65/2.66$ µg/m³ **(C)**.

**Miền hợp lệ:** $x\in[100\ \mathrm{m},\,\sim10\ \mathrm{km}]$ (gần nguồn $\sigma_z\to0$ làm công thức kỳ dị, U), $u\ge1$ m/s tại độ cao thải (gió lặng ⇒ E-SIM-012), địa hình phẳng, gió dừng, không lắng đọng.

### 10.4 Khí tượng: lớp ổn định và gió tại độ cao thải

**Phân loại Pasquill (T; xác minh ở P10-AIR-01):** theo tốc độ gió mặt đất (m/s) và bức xạ/mây:

| Gió mặt đất | Ngày: mạnh | Ngày: vừa | Ngày: yếu | Đêm: mây mỏng hoặc $\ge4/8$ mây thấp | Đêm: $\le3/8$ mây |
|---|---|---|---|---|---|
| $<2$ | A | A–B | B | – | – |
| 2–3 | A–B | B | C | E | F |
| 3–5 | B | B–C | C | D | E |
| 5–6 | C | C–D | D | D | D |
| $>6$ | C | D | D | D | D |

**Gió theo độ cao (T):** $u(z)=u_{ref}(z/z_{ref})^{p}$ với $p=0.15,0.15,0.20,0.25$ cho A, B, C, D (đô thị, mẫu EPA ISC; **U** cho Hà Nội). Chiều cao lớp trộn bỏ qua ở $x<10$ km. Nhiệt độ/gió lấy từ WX (T2); nếu thiếu dữ liệu, AIR **không** chạy (không đoán).

### 10.5 Hóa học tối thiểu NO–NO₂–O₃ (Leighton)

Cân bằng quang hóa (T): $\dfrac{[\mathrm{NO}][\mathrm{O_3}]}{[\mathrm{NO_2}]}=K=\dfrac{j_{NO_2}}{k_{NO+O_3}(T)}$, $k_{NO+O_3}(T)=3.0\times10^{-12}\,e^{-1500/T}$ cm³/(phân tử·s) (T; hằng số **chưa** đối chiếu trong dự án). Với $j_{NO_2}=8\times10^{-3}$ s⁻¹ (ban ngày, U): $T=298.15$ K ⇒ $k=1.960\times10^{-14}$, $K=4.082\times10^{11}$ phân tử/cm³ $=16.59$ ppb **(C)** (288.15 K: 19.09 ppb; 308.15 K: 14.56 ppb). Bảo toàn $\mathrm{NO_x}=N$ và $\mathrm{O_x}=\mathrm{O_3}+\mathrm{NO_2}=X$ cho phương trình bậc hai:

$$y^{2}-(N+X+K)\,y+NX=0,\qquad y=[\mathrm{NO_2}]=\tfrac12\Big[(N+X+K)-\sqrt{(N+X+K)^{2}-4NX}\Big].$$

Ví dụ (C): $N=40$, $X=60$, $K=16.59$ ppb ⇒ $[\mathrm{NO_2}]=26.70$, $[\mathrm{NO}]=13.30$, $[\mathrm{O_3}]=33.30$ ppb (kiểm lại $K$: $16.59$). Chỉ dùng ban ngày; ban đêm ($j\approx0$) mô hình này không hợp lệ ⇒ AIR chỉ báo NO₂ ban ngày hoặc coi $\mathrm{NO_2}$ = bảo toàn (cận trên, gắn cờ).

### 10.6 AQI Việt Nam và NowCast

**Nội suy chỉ số con** (EV-026; nguồn thứ cấp — đối chiếu quyết định ký ở P10-AIR-01): $I=\dfrac{I_{hi}-I_{lo}}{BP_{hi}-BP_{lo}}(C-BP_{lo})+I_{lo}$, làm tròn số nguyên; **AQI = max các chỉ số con**.

| Chỉ số $I$ | 0 | 50 | 100 | 150 | 200 | 300 | 400 | 500 |
|---|---|---|---|---|---|---|---|---|
| PM₂.₅ (µg/m³, trung bình giờ) | 0 | 25 | 50 | 80 | 150 | 250 | 350 | 500 |
| NO₂ (µg/m³, 1 giờ) | 0 | 100 | 200 | 700 | 1200 | 2350 | 3100 | 3850 |

Phân hạng: 0–50 Tốt; 51–100 Trung bình; 101–150 Kém; 151–200 Xấu; 201–300 Rất xấu; 301–500 Nguy hại. Ví dụ PM₂.₅ (C): $12\to24$; $25\to50$; $40\to80$; $60\to117$ ($116.67$); $100\to164$ ($164.29$); $200\to250$.

**NowCast (T; US EPA, VN dùng 12 giờ — EV-026):** với nồng độ giờ $c_0$ (mới nhất), …, $c_{11}$, $w^{\ast}=c_{\min}/c_{\max}$, $w=\max(w^{\ast},\tfrac12)$:

$$\mathrm{NowCast}=\frac{\sum_{i=0}^{11}w^{i}\,c_i}{\sum_{i=0}^{11}w^{i}}.$$

Yêu cầu tối thiểu: $\ge2$ trong 3 giờ gần nhất có dữ liệu (T). Ví dụ (C): chuỗi (mới nhất trước) $48,52,60,75,90,85,70,66,60,58,55,50$ ⇒ $w=0.5333$, NowCast $=55.234$ µg/m³ (trung bình 12 giờ $=64.083$) ⇒ chỉ số $108.72\to109$ (Kém). Khi nồng độ tăng nhanh ($120,90,60,40,30,25,22,20,20,18,18,15$): $w=0.5$, NowCast $=94.17$ trong khi trung bình 12 giờ chỉ $39.83$ — NowCast phản ứng nhanh hơn trung bình phẳng. AQI **ngày** dùng trung bình 24 giờ (EV-026).

### 10.7 Miền hợp lệ, hạn chế và móc kiểm thử (§10)

| Mô hình | Miền hợp lệ | Hạn chế chính | Kiểm thử |
|---|---|---|---|
| Plume Gauss (A–D) | $x\in[100\,\mathrm{m},\sim10\,\mathrm{km}]$, $u\ge1$ m/s, phẳng | không hẻm phố, không lắng đọng, không lớp trộn | TST-VAL-08 (nghiệm giải tích, bảng §10.3) |
| Lớp E–F | **không dùng** | hệ số mâu thuẫn (U) ⇒ cờ `stability_unverified` | P10-AIR-01 |
| Leighton | ban ngày, $j>0$ | không động học VOC, không O₃ nền thay đổi | TST-VAL-08 (nghiệm bậc hai §10.5) |
| AQI + NowCast | PM₂.₅, NO₂ giờ | bảng từ nguồn thứ cấp (EV-026) | TST-UNIT-14 (đơn vị), P10-AIR-01 |
| Cầu nối phát thải | EF theo nhóm vận tốc | bảng $\mathrm{EF}^{PM}$ giữ chỗ (U) | TST-INV-09 (không âm, hữu hạn) |

---

## 11. Tối ưu hóa, điều khiển và hiệu chuẩn (MOD-OPT, MOD-GAME; MPC đầy đủ ở P10)

**Phạm vi.** `MOD-OPT` (P5–P6: hiệu chuẩn REQ-F-30, tối ưu can thiệp REQ-F-27); `MOD-GAME` dùng MPC thu gọn (P5, §4.5); MPC đầy đủ nhiều thiết bị ở P10 (REQ-F-44). Mọi quyết định điều khiển đi qua `MOD-INT` và shield ([01 §10]); tối ưu hóa **không** ghi trạng thái trực tiếp. **Móc kiểm thử:** TST-UNIT-18 (ε-constraint, NSGA-II trên mặt Pareto đã biết; mở rộng: SPSA trên bài toán toàn phương có nghiệm biết trước và LP bơm có nghiệm giải tích), TST-VAL-01, TST-VAL-02, TST-DET-02, TST-INV-13.

### 11.1 Phân loại bài toán

| Bài toán | Lớp | Phương pháp | Mục | Phase | Module |
|---|---|---|---|---|---|
| Hiệu chuẩn tham số (≲ 20, hàm mục tiêu nhiễu) | tối ưu ngẫu nhiên, không đạo hàm | SPSA; Nelder–Mead khi $p\le5$ và tất định | §11.3 | P6 | MOD-OPT |
| Điều khiển phản hồi bơm/cổng (đường cơ sở) | điều khiển SISO | PID rời rạc có chống bão hòa tích phân | §11.2 | P3→P10 | MOD-INT (ứng viên đề xuất) |
| Điều khiển tầm trượt (bơm trước mưa, trò chơi động) | LP/QP có ràng buộc | MPC | §11.4 | P5 (thu gọn), P10 | MOD-GAME, MOD-OPT |
| Chọn tổ hợp can thiệp đa mục tiêu | đa mục tiêu, mô phỏng đắt | ε-constraint, NSGA-II ngân sách mô phỏng cố định | §11.5 | P5 | MOD-OPT |
| Định tuyến xe (VRP) | nguyên hỗn hợp | MTZ (tham chiếu) | §11.6 | – | tham chiếu (Watch); điều phối nằm ở phân công [20 §9] |

### 11.2 PID rời rạc

$$u_k=\mathrm{sat}\Big(K_p\,e_k+K_i\sum_{j\le k}e_j\Delta t+K_d\,\frac{e_k-e_{k-1}}{\Delta t}\Big),\qquad e_k=r_k-y_k .$$

**Chống bão hòa tích phân (clamping):** chỉ cộng dồn tích phân khi $u_k$ chưa chạm giới hạn (hoặc khi lỗi làm $u$ rời giới hạn). Thành phần vi phân nên lọc bậc nhất. **Chỉnh tham số (Ziegler–Nichols, T):** từ độ lợi tới hạn $K_u$ và chu kỳ $T_u$: PI $K_p=0.45K_u,\ T_i=T_u/1.2$; PID $K_p=0.6K_u,\ T_i=T_u/2,\ T_d=T_u/8$ — chỉ là điểm khởi đầu.

**Ví dụ (C).** Đối tượng bậc nhất $y_{k+1}=y_k+\frac{\Delta t}{\tau}(-y_k+Ku_k)$, $K=2$, $\tau=10$ s, $\Delta t=1$ s, bước nhảy đặt trước $r=1$, $u\in[0,0.6]$, PI $K_p=1$, $K_i=0.2$: **không** chống bão hòa ⇒ vọt lố $18.23\,\%$ (đỉnh $1.1823$), thời gian xác lập 2 % là $53$ s; **có** clamping ⇒ vọt lố $1.84\,\%$, xác lập $18$ s; cả hai về $y=1$ ở trạng thái dừng. **Giới hạn:** SISO, gần tuyến tính, không bù trễ; dùng làm *đường cơ sở* để MPC phải thắng, không phải bộ điều khiển chính.

### 11.3 Hiệu chuẩn: SPSA và Nelder–Mead (MOD-OPT)

**Hàm mục tiêu** (chỉ trên tập hiệu chuẩn $A$; kiểm định trên tập giữ lại $A'$, $A\cap A'=\varnothing$, $\lvert A'\rvert\ge20\,\%$ liên kết — chống quá khớp; tiêu chí G2 tính trên $A'$):

$$L(\theta)=\frac1{\lvert A\rvert}\sum_{a\in A}w_a\,\mathrm{GEH}_a(\theta)^{2}+\lambda\,(\theta-\theta_0)^{\top}\Sigma_0^{-1}(\theta-\theta_0),$$

$\theta_0$ và $\Sigma_0$ lấy từ khoảng cho phép của DAT-PRM; GEH theo xe/giờ (§12.3). **SPSA (Spall, T):** mỗi vòng $k$ chỉ cần **2** lần mô phỏng bất kể số chiều $p$:

$$\hat g_{k,i}=\frac{L(\theta_k+c_k\Delta_k)-L(\theta_k-c_k\Delta_k)}{2\,c_k\,\Delta_{k,i}},\quad \theta_{k+1}=\Pi_{\Theta}\big(\theta_k-a_k\hat g_k\big),\quad a_k=\frac{a}{(A+k+1)^{\alpha}},\ \ c_k=\frac{c}{(k+1)^{\gamma}},$$

$\Delta_{k,i}\in\{\pm1\}$ (Rademacher), $\alpha=0.602$, $\gamma=0.101$ (giá trị khuyến nghị của Spall; T), $\Pi_\Theta$ là phép chiếu lên biên tham số. **Giảm phương sai:** hai lần mô phỏng $\theta_k\pm c_k\Delta_k$ dùng **cùng** seed (common random numbers, T) và $L$ là trung bình trên $m$ seed. **Dừng:** thay đổi tương đối của $L<1\,\%$ qua 10 vòng, hoặc hết ngân sách mô phỏng (E-SIM-007).

**Ví dụ (C).** $p=10$, $L=\lVert\theta-\theta^{\ast}\rVert^{2}$ + nhiễu $\mathcal N(0,0.05^{2})$, $a=0.5$, $A=20$, $c=0.2$; $L(\theta_0)=4.0741$. Tổn thất thật sau $50/100/200/300$ vòng: $0.02385/0.01131/0.00503/0.00317$ với tổng $600$ mô phỏng — sai phân hữu hạn đối xứng cần $2p=20$ mô phỏng mỗi vòng (6000 cho 300 vòng).

**Nelder–Mead** cho $p\le5$ và hàm tất định (một seed cố định). **Khả nhận dạng:** hiệu chuẩn theo thứ tự (1) quy mô cầu và PCE → (2) FD $(v_f,q_{\max})$ → (3) BPR → (4) phần còn lại; chạy trước **Morris** (§12) để loại tham số không nhạy; cặp tham số đồng biến (ví dụ $v_f$ với $q_{\max}$ khi chỉ có số đếm) **không** hiệu chuẩn đồng thời.

### 11.4 Điều khiển tầm trượt (MPC) và LP bơm trước mưa

**Công thức.** Với mô hình thay thế $\hat f$ (BPR, CTM thu gọn hoặc kho chứa gộp), nhiễu dự báo $d_k$:

$$\min_{u_{0:N-1}}\ \sum_{k=0}^{N-1}\ell(x_k,u_k)+\ell_N(x_N)\quad\text{s.t.}\quad x_{k+1}=\hat f(x_k,u_k,d_k),\ \ x_k\in\mathcal X,\ u_k\in\mathcal U .$$

```text
procedure MPC_STEP(t):                                  # chạy post-commit, đề xuất vào MOD-INT bước kế (ADR-041)
   x0 ← committed state (đọc, không ghi) ; d ← forecast over horizon N·Δτ
   plan ← SOLVE(min cost, subject to model & limits) within budget T_solve ≤ 1 sync step (U)
   if plan infeasible or timeout : plan ← FALLBACK(shifted previous plan | baseline rule §11.2)    # EVT-CRT-03 nếu do Cortex
   propose u0 to MOD-INT  (shield checks limits, EVT-INT-02 nếu bị từ chối) ; shift horizon
```

Chỉ $u_0$ được áp dụng, tầm nhìn dịch một bước và giải lại (receding horizon, T). **Tính khả thi đệ quy không được đảm bảo** nếu không có tập đích; dùng ràng buộc mềm (biến bù với phạt) và ràng buộc cuối. **Bất định dự báo** xử lý bằng giải lại mỗi bước; MPC dựa trên kịch bản (robust) là mở rộng tùy chọn. **Trung thực mô hình:** kế hoạch tối ưu trên mô hình thay thế **PHẢI** được chạy lại trong HYD/TRF (đối tượng thật) trước khi tuyên bố lợi ích.

**LP bơm trước mưa (hệ thống thoát nước gộp; §7.6).** Biến $q_t\in[0,q_{\max}]$ (m³/s), thể tích $V_t=V_0+\sum_{s\le t}(I_s-q_s\Delta t)$ với $I_s$ là thể tích đến dự báo:

$$\min\ \sum_t c_t\,q_t\,\Delta t\quad\text{s.t.}\quad 0\le V_t\le V_{\max}\ \ \forall t,\quad V_{N-1}\le V_{target}.$$

**Ví dụ (C).** $N=8$ bước 900 s, $q_{\max}=4$ m³/s (tối đa 3600 m³/bước), $V_{\max}=12000$ m³, $V_0=V_{target}=8000$ m³; lưu lượng đến dự báo $(0,0,0,2,8,9,4,0)$ m³/s; biểu giá tương đối $c=(1,1,1,3,3,3,1,1)$. LP tối ưu (HiGHS) có chi phí $31700$: $q=(0.889,4,4,2,4,0.111,4,4)$ m³/s, $V=(7200,3600,0,0,3600,11600,11600,8000)$ — **hạ mực trước mưa** về 0 ở bước 3 để đỉnh chỉ $11600<12000$ (nghiệm không duy nhất về chi phí vì bước 1–3 cùng biểu giá). Chính sách ngưỡng ngây thơ (chỉ bơm khi $V>0.8V_{\max}$) cho đỉnh $17900$ m³ — **vượt $V_{\max}$ 5900 m³** (chi phí bơm thấp hơn, $28800$, nhưng vi phạm ràng buộc an toàn). Chi phí tăng thêm $2900$ mua được tính khả thi.

### 11.5 Tối ưu đa mục tiêu: ε-constraint và NSGA-II

**ε-constraint (T):** với các mục tiêu cực tiểu $f_1,\dots,f_m$: $\min f_1$ s.t. $f_j\le\varepsilon_j$ ($j=2..m$); quét lưới $\varepsilon$ để dựng mặt Pareto; nghiệm yếu (không trội chặt) cần kiểm tra thêm. **NSGA-II (Deb 2002, T):** sắp xếp không trội, khoảng cách chen chúc (crowding), chọn lọc giải đấu nhị phân, lai SBX, đột biến đa thức; chi phí sắp xếp $O(mN^{2})$ mỗi thế hệ. **Ngân sách mô phỏng cố định** (mặc định $N_{pop}=40$, $G=25$ ⇒ 1000 mô phỏng; U) vì mỗi đánh giá là một lần chạy mô phỏng; kết quả tất định theo seed từ bản đồ luồng RNG (DAT-PRM-15; INV-13). **Hypervolume** (HV; chỉ số hội tụ, tham chiếu $z^{ref}$ do người dùng ghi vào manifest).

**Ví dụ (C) — Schaffer N.1** ($f_1=x^{2}$, $f_2=(x-2)^{2}$, mặt Pareto $x\in[0,2]$): ε-constraint $\min f_1$ s.t. $f_2\le\varepsilon$ cho $x=2-\sqrt{\varepsilon}$: $\varepsilon=0.25\to(f_1,f_2)=(2.25,0.25)$; $1\to(1,1)$; $2.25\to(0.25,2.25)$. Với $z^{ref}=(4,4)$: HV của ba điểm $=11.6250$; HV của toàn mặt $=16-\int_0^{2}(x-2)^{2}\,d(x^{2})=40/3=13.3333$. Dùng làm test TST-UNIT-18 (mặt Pareto đã biết).

**Liên hệ trò chơi (§4.5):** bài toán người dẫn Stackelberg là **hai cấp** — cấp trên chọn can thiệp, cấp dưới là phản ứng cân bằng của ASG; khi cấp dưới ≈ mô phỏng CTM, dùng metaheuristic với ngân sách cố định thay vì giải chính xác.

### 11.6 VRP với ràng buộc MTZ (tham chiếu; không xây ở lõi)

**Trạng thái sau mở rộng đa ngành.** NB-01 đã được thu hẹp (§16.6): điều phối xe cứu hộ dùng bài toán *phân công* ([20 §9]) và cấp phát hàng thiết yếu dùng *dòng chi phí cực tiểu* ([20 §8]); VRP/MTZ chỉ còn là **tham chiếu** (nhãn Watch), không là phụ thuộc của lõi hay của gói ngành nào.

TSP/VRP trên đồ thị đầy đủ, biến $x_{ij}\in\{0,1\}$ (đi từ $i$ đến $j$), $\min\sum c_{ij}x_{ij}$ với bậc vào = bậc ra = 1; khử chu trình con bằng **Miller–Tucker–Zemlin (T):** $u_i-u_j+(n-1)\,x_{ij}\le n-2$ với $2\le i\ne j\le n$ và $1\le u_i\le n-1$ ($u_i$ là thứ tự thăm). CVRP: $u_i$ là tải tích lũy, $q_i\le u_i\le Q$ và $u_j\ge u_i+q_j$ khi $x_{ij}=1$. Nới lỏng LP của MTZ **yếu** nên dữ liệu lớn dùng branch-and-cut; bài toán NP-khó. Ví dụ kiểm chứng (C): 4 nút, ma trận khoảng cách cổ điển $\begin{psmallmatrix}0&10&15&20\\10&0&35&25\\15&35&0&30\\20&25&30&0\end{psmallmatrix}$ ⇒ chu trình tối ưu $0\to1\to3\to2\to0$, chi phí $80$ (liệt kê 6 chu trình).

### 11.7 Miền hợp lệ, hạn chế và móc kiểm thử (§11)

| Phương pháp | Miền hợp lệ | Hạn chế chính | Kiểm thử |
|---|---|---|---|
| PID | SISO, gần tuyến tính | không có trễ/phi tuyến mạnh; chỉ là đường cơ sở | TST-UNIT-18 (đáp ứng bước, bảng §11.2) |
| SPSA | $p\lesssim20$, hàm nhiễu | hội tụ chậm; cần CRN; nhạy với $a,c$ | TST-UNIT-18 (toàn phương nhiễu), TST-VAL-01/02 (kiểm định trên $A'$) |
| Nelder–Mead | $p\le5$, tất định | dễ kẹt ở cực trị cục bộ | TST-VAL-01 |
| MPC/LP bơm | mô hình thay thế đúng | mô hình sai ⇒ kế hoạch sai; phải chạy lại trong HYD | TST-UNIT-18 (nghiệm LP §11.4), TST-INT-07 |
| ε-constraint | mặt Pareto lồi hoặc quét đủ lưới | nghiệm yếu; số mục tiêu nhỏ | TST-UNIT-18 (Schaffer N.1) |
| NSGA-II | ≲ 5 mục tiêu, ngân sách cố định | không bảo đảm tối ưu; phụ thuộc seed | TST-UNIT-18, TST-DET-02, TST-INV-13 |
| MTZ/VRP | tham chiếu | không triển khai | – |


---

## 12. Kiểm chứng, hiệu chuẩn, kiểm định và định lượng bất định (MOD-VAL, MOD-UQ, MOD-OPT; P2–P6)

**Phạm vi.** Mục này quy định *cách chứng minh* mô phỏng đáng tin ở mức nào, theo năm bước: (V1) kiểm chứng mã bằng nghiệm giải tích/chế tạo, (V2) kiểm chứng nghiệm số (lưới, bước thời gian), (C) hiệu chuẩn tham số trên tập $A$, (V3) kiểm định độc lập trên tập giữ lại $A'$, (U) định lượng bất định và độ nhạy. Chủ sở hữu: `MOD-VAL` (cổng bất biến, §13), `MOD-UQ` (ensemble, độ nhạy; P5), `MOD-OPT` (hiệu chuẩn; P6, thuật toán ở §11.3). **Phụ thuộc:** §2.5 (ngân sách sai số), §11.3, §13. **Bao phủ yêu cầu:** REQ-F-25, REQ-F-26, REQ-F-30, REQ-F-31, REQ-N-01, REQ-N-14, REQ-N-15. **Tham số:** DAT-PRM-13 (ngân sách sai số, dung sai), DAT-PRM-15 (bản đồ luồng RNG). **Móc kiểm thử:** TST-MMS-01…10, TST-CONV-01…04, TST-VAL-01…06, TST-DET-01, TST-DET-02.

### 12.1 Phân loại bất định và quy trình VVUQ

| Nguồn | Bản chất | Ví dụ trong dự án | Công cụ xử lý | Mục |
|---|---|---|---|---|
| Ngẫu nhiên nội tại (aleatory) | giảm được nhờ nhiều mẫu | seed sinh nhu cầu, sự kiện ngẫu nhiên, hành vi POP | ensemble $R$ seed, khoảng tin cậy | §12.4 |
| Tham số | epistemic; giảm được nhờ dữ liệu | PCE xe máy, $CN$, $\alpha,\beta$ của BPR, $T_{dwell}$ | hiệu chuẩn, dải tham số, độ nhạy | §11.3, §12.5 |
| Cấu trúc mô hình | epistemic; khó giảm | CTM đồng nhất cho xe máy, BPR tĩnh, Flood-lite không quán tính | kiểm định giữ lại, dải sai số mô hình $\sigma_\delta$ | §12.3, §12.6 |
| Dữ liệu đầu vào/quan trắc | epistemic cộng nhiễu đo | lỗi đếm, DEM, mưa, báo cáo công dân | cổng chất lượng, hợp nhất | §12.6, [08] |
| Số trị | sai số rời rạc hóa, tách bước, chưa hội tụ lặp | $\Delta x$, $\Delta\tau$, gap phân bổ | kiểm chứng nghiệm, GCI | §12.2 |
| Kịch bản/ngoại sinh | không có xác suất đáng tin | mưa tương lai, chính sách | tập kịch bản có tên, **không** gán xác suất | [11] |

**Quy tắc không cộng gộp.** Khoảng tin cậy theo seed chỉ phản ánh dòng đầu; **KHÔNG ĐƯỢC** trình bày nó như bất định tổng. Báo cáo PHẢI nêu dòng nào đã được định lượng và dòng nào chưa (REQ-N-23).

```text
 V1 verify code ──► V2 verify solution ──► C calibrate on A ──► V3 validate on A' ──► U uncertainty/sensitivity ──► REPORT
 analytic, MMS        grid/step convergence    SPSA / Nelder-Mead     GEH, RMSE, NSE, CSI      ensembles, Morris, Sobol     CI + validity domain + trust
 gate: TST-MMS        gate: TST-CONV           gate: loss decreases    gate: G2 (REQ-N-14)      gate: ranking stable (VAL-05)   REQ-N-23
```

**Quy tắc cổng.** Mỗi bước là cổng của bước sau: **KHÔNG ĐƯỢC** hiệu chuẩn khi V1/V2 chưa đạt (tinh chỉnh tham số để che lỗi mã là lỗi quy trình). Kết quả chỉ được gắn nhãn “đã kiểm định” cho một **bộ tham số đã đóng băng** (hash manifest DAT-PRM) khi V1–V3 đều đạt trên chính bộ đó.

### 12.2 Kiểm chứng mã và nghiệm số (verification)

#### 12.2.1 Danh mục bài toán có nghiệm chuẩn (đích của TST-MMS)

Nghiệm giải tích hoặc nghiệm chế tạo là **sự thật tham chiếu duy nhất** cho kiểm chứng mã; dung sai cho công thức đóng là $\mathrm{rtol}=10^{-6}$ (§1.3), cho thuật toán lặp là tiêu chí dừng của mục tương ứng.

| Bài toán chuẩn | Nghiệm tham chiếu (nhãn C, tính lại bằng script) | Dung sai | Mục | Kiểm thử |
|---|---|---|---|---|
| Riemann LWR (sốc, quạt, tiếp xúc) | vận tốc Rankine–Hugoniot; ví dụ 30→140 PCU/km: $s=-2.3482$ m/s | bậc hội tụ §12.2.2 | §3.2 | TST-MMS-01 |
| Greenshields | $q_{\max}=v_f\rho_j/4$ tại $\rho_j/2$ (2250 xe/h/làn với 50 km/h, 180 xe/km) | rtol $10^{-6}$ | §3.2 | TST-MMS-02 |
| Manning, ống tròn đầy | $D=1$ m, $n=0.013$, $S_0=0.002$: $V=1.365$ m/s, $Q_{full}=1.0722$ m³/s | rtol $10^{-6}$ | §7.6 | TST-MMS-03 |
| SCS-CN | bảng $Q(P,CN)$ (ví dụ $P=100$ mm) | atol 0.01 mm | §7.3 | TST-MMS-04 |
| Braess | UE 65→80 phút/xe sau khi mở đường tắt; SO 64.6875 | rtol $10^{-6}$ | §4.4 | TST-MMS-05 |
| Pigou | UE 1, SO 0.75 ⇒ PoA $=4/3$ | rtol $10^{-6}$ | §4.4 | TST-MMS-06 |
| Erlang-C | $c=4,5,6$: $P_{\text{wait}}=0.5964,\ 0.2886,\ 0.1271$ | atol $10^{-4}$ | §6.3 | TST-MMS-07 |
| Webster | $C_o=57.50$ s; $g=(26.54,\ 18.96)$ s | atol 0.01 s | §5.2 | TST-MMS-08 |
| UE hai đường, BPR | $x_1^{\ast}=2712.651$ PCU/h | $\le0.1\,\%$ nhu cầu sau 2000 vòng MSA (đo: sai khác 1.01 PCU/h $=0.025\,\%$) | §4.1, §4.3 | TST-MMS-09 |
| M/M/1 và định luật Little | $\rho=0.8$: $L=4$, $W=5$, $L=\lambda W$ | rtol $10^{-6}$ | §6.3 | TST-MMS-10 |

**Quy trình MMS cho phần không có nghiệm giải tích** (Flood-lite, sóng khuếch tán T2, MPC thay thế):

```text
procedure MMS(L[u] = f, grids h_1 > h_2 > … > h_K),  K >= 4, ratio 2
  1. choose smooth manufactured solution u_m(x,t) (non-polynomial, all terms of L active)
  2. f_m := L[u_m]  (analytically; add as source term of the discretisation); take BC/IC from u_m
  3. solve on every grid;  E_k := || u_h_k - u_m ||  in L1, L2 and Linf
  4. p_fit := least-squares slope of ln E_k against ln h_k
  5. PASS iff | p_fit - p_formal | <= 0.15 on all norms; FAIL => code defect (never "retune parameters")
```

#### 12.2.2 Bậc chính xác quan sát và quy tắc căn thẳng gián đoạn

Với sai số $E_h$ ở lưới $h$: $p_{\mathrm{obs}}=\log_2(E_h/E_{h/2})$ và $p_{\mathrm{fit}}$ = độ dốc bình phương tối thiểu của $\ln E$ theo $\ln h$ trên ≥ 4 mức. **Ví dụ (C; `calc10_uq.py`, `calc10b_uq.py`).** CTM Godunov, FD tam giác $v_f=13.9$ m/s, $Q=2000$ PCU/h, $\rho_j=180$ PCU/km ($\rho_c=39.97$ PCU/km, $w=3.967$ m/s), CFL $=0.9$, sai số $L^1$ của mật độ (PCU) so với nghiệm giải tích trung bình theo ô:

| Ca | $\Delta x=100\ /\ 50\ /\ 25\ /\ 12.5\ /\ 6.25$ m | $p_{\mathrm{obs}}$ liên tiếp | $p_{\mathrm{fit}}$ | Lý thuyết |
|---|---|---|---|---|
| Đồi Gauss trơn (tự do) | 0.9649 / 0.5143 / 0.2799 / 0.1451 / 0.0732 | 0.91, 0.88, 0.95, 0.99 | 0.927 | 1 |
| Tiếp xúc (30→10 PCU/km), không căn thẳng | 1.7020 / 1.1103 / 0.7443 / 0.6194 / 0.4224 | 0.62, 0.58, 0.27, 0.55 | 0.486 | 1/2 |
| Tiếp xúc, **căn thẳng** (dịch 1300 m) | 1.8505 / 1.2700 / 0.9089 / 0.6448 / 0.4541 | 0.54, 0.48, 0.50, 0.51 | 0.503 | 1/2 |
| Sốc (30→140 PCU/km), không căn thẳng | 1.9094 / 1.5939 / 0.7501 / 0.3125 / 0.2886 | 0.26, 1.09, 1.26, 0.12 | 0.780 | 1 |
| Sốc, **căn thẳng** (dịch 400 m) | 5.4039 / 2.8135 / 1.4156 / 0.7110 / 0.3536 | 0.94, 0.99, 0.99, 1.01 | 0.985 | 1 |

**Bài học (C).** Với gián đoạn, $p_{\mathrm{obs}}$ từng cặp dao động rất mạnh (0.12–1.26) vì sai số $L^1$ phụ thuộc vị trí gián đoạn so với biên ô. Do đó TST-CONV-01 PHẢI: (i) dùng ≥ 4 mức lưới tỉ số 2; (ii) chọn thời điểm cuối sao cho độ dịch của gián đoạn là bội của $\Delta x$ thô nhất (căn thẳng); (iii) kết luận theo $p_{\mathrm{fit}}$, không theo cặp liên tiếp. **Ngưỡng đề xuất (U, chốt ở P2):** nghiệm trơn hoặc quạt $p_{\mathrm{fit}}\ge0.8$; sốc căn thẳng $\ge0.8$ (sàn tuyệt đối 0.5 của §3.3.5 vẫn là điều kiện tối thiểu cho ca không căn thẳng); gián đoạn tiếp xúc $\ge0.4$ (lý thuyết $1/2$, Kuznetsov). Ca không căn thẳng chỉ **báo cáo**, không dùng làm cổng.

#### 12.2.3 Ước lượng Richardson và GCI

Với ba lưới tỉ số $r=2$ (thô→mịn $f_3,f_2,f_1$): $p=\ln\frac{f_3-f_2}{f_2-f_1}/\ln r$, $f_{\infty}\approx f_1+\frac{f_1-f_2}{r^{p}-1}$ và $\mathrm{GCI}_{\mathrm{fine}}=F_s\dfrac{\lvert (f_1-f_2)/f_1\rvert}{r^{p}-1}$ với $F_s=1.25$ khi dùng ≥ 3 lưới (3.0 nếu chỉ 2 lưới) (Roache; ASME V&V 20 — T). **Ví dụ (C).** QoI = đỉnh mật độ của đồi Gauss sau 100 s (đúng $=30$ PCU/km): $\Delta x=100,50,25,12.5,6.25$ m cho $27.1909,\ 28.4950,\ 29.2015,\ 29.5801,\ 29.7881$. Richardson trên ba lưới mịn nhất (50/25/12.5): $p=0.900$, $f_\infty=30.0170$ (lệch $0.057\,\%$ so với 30), $\mathrm{GCI}_{\mathrm{fine}}=1.846\,\%$ — cận bao đúng sai số thật $1.40\,\%$ của lưới 12.5 m.

**Bẫy (C).** Khi QoI không đơn điệu theo lưới hoặc các hiệu số gần mức làm tròn, $p$ vô nghĩa. Ca nút cổ chai 2 km (cầu $1800$ PCU/h trong 150 s, năng lực thoát $1000$ PCU/h trong 200 s đầu) cho $\mathrm{TTS}=11438.33,\ 11448.81,\ 11448.29,\ 11448.29,\ 11448.42,\ 11448.42$ PCU·s ở $\Delta x=200,100,50,25,12.5,6.25$ m: không đơn điệu, biến thiên $\le0.0045\,\%$ từ 100 m trở xuống; công thức Richardson trên ba lưới 100/50/25 cho $p=33.5$ (vô nghĩa). **Quy tắc:** nếu QoI không đơn điệu hoặc $\lvert f_h-f_{h/2}\rvert\le10^{-6}\lvert f\rvert$ thì báo “độ nhạy lưới $\le$ khoảng biến thiên đo được” và **không** báo $p$/GCI. Với ca thông lượng bị giới hạn bởi năng lực, tổng thời gian trễ gần như không nhạy lưới — đúng kỳ vọng, và cho thấy phần lớn sai số giao thông nằm ở **phân bổ và tham số**, không ở $\Delta x$.

#### 12.2.4 Hội tụ theo bước đồng bộ và tính xác định

**Hội tụ $\Delta\tau$ (TST-CONV-02).** Chạy cùng kịch bản/seed với $\Delta\tau\in\{240,120,60,30,15\}$ s (bước con CTM theo §3.3.1 giữ nguyên). Tách Lie kỳ vọng $p\approx1$ (§2.4; **U**, chưa đo). **Tiêu chí:** $\lvert\mathrm{QoI}(60\,\mathrm{s})-\mathrm{QoI}(30\,\mathrm{s})\rvert/\lvert\mathrm{QoI}(30\,\mathrm{s})\rvert\le1.0\,\%$ (ngân sách ghép nối, §2.5). Vượt ngưỡng ⇒ dùng Strang hoặc $\Delta\tau$ nhỏ hơn cho loại kịch bản đó.

**Xác định (TST-DET-01, TST-DET-02).** Cùng bộ ba phiên bản $(\text{code\_sha},\ \text{dataset ids}+\text{hash},\ \text{seed})$ ⇒ cùng hash đầu ra; các seed khác nhau chỉ được khác nhau **trong** khoảng tin cậy ensemble (nếu một seed rơi ngoài dải lặp lại có hệ thống, nghi ngờ phi xác định ẩn, ví dụ dùng chung RNG toàn cục).

### 12.3 Số đo sai khác và tiêu chí chấp nhận (validation)

#### 12.3.1 Lưu lượng: GEH, RMSE, MAPE, thiên lệch

$$\mathrm{GEH}=\sqrt{\frac{2\,(M-C)^2}{M+C}},\quad \mathrm{RMSE}=\sqrt{\frac1n\sum_i(y_i-\hat y_i)^2},\quad \mathrm{MAPE}=\frac{100}{n}\sum_i\Big\lvert\frac{y_i-\hat y_i}{y_i}\Big\rvert,\quad \mathrm{MBE}=\frac1n\sum_i(\hat y_i-y_i),$$

$M$ = lưu lượng mô hình, $C$ = số đếm, cả hai **theo giờ** (xe/giờ; số đếm theo 15 phút PHẢI nhân 4 trước khi tính GEH). So sánh PHẢI cùng đơn vị và có nhãn (REQ-N-19): mặc định so bằng xe/giờ theo nhóm lớp (xe máy, ô tô, tải), chuyển từ PCU/h của mô hình bằng cơ cấu DAT-DEM-03 và DAT-PRM-04 để PCE không che sai lệch cơ cấu. MAPE không xác định khi $y_i=0$ ⇒ dùng $\mathrm{wMAPE}=100\sum\lvert y_i-\hat y_i\rvert/\sum\lvert y_i\rvert$. Chú ý dấu: MBE ở đây là *mô hình − quan trắc*, ngược với PBIAS của Moriasi (§12.3.3); báo cáo PHẢI ghi công thức.

**Ví dụ (C).** $y=(10,12,15,20)$, $\hat y=(11,11,17,18)$ ⇒ $\mathrm{RMSE}=1.5811$, $\mathrm{MAPE}=10.4167\,\%$. **GEH không phải sai số tương đối:** cùng lệch $10\,\%$, $\mathrm{GEH}(110,100)=0.976$, $\mathrm{GEH}(1100,1000)=3.086$, $\mathrm{GEH}(11000,10000)=9.759$ — nên GEH đi kèm tiêu chí tương đối/tuyệt đối (§12.3.5).

**Ví dụ chấp nhận (C).** 10 liên kết (xe/giờ), đếm $C$ và mô hình $M$:

| # | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| $C$ | 1200 | 850 | 2300 | 640 | 1500 | 980 | 1750 | 420 | 3100 | 760 |
| $M$ | 1260 | 910 | 2050 | 700 | 1480 | 1190 | 1790 | 330 | 3400 | 770 |
| GEH | 1.71 | 2.02 | **5.36** | 2.32 | 0.52 | **6.38** | 0.95 | 4.65 | **5.26** | 0.36 |

Chỉ $7/10=70\,\%$ liên kết có $\mathrm{GEH}<5$ ⇒ **không đạt** tiêu chí $\ge85\,\%$ của G2, dù tổng lưu lượng $13\,880$ lệch $+2.81\,\%$ so với $13\,500$ (trong $\pm5\,\%$) và $\mathrm{GEH}_{\text{tổng}}=3.25<4$. **Bài học:** tiêu chí gộp có thể đạt trong khi tiêu chí theo liên kết trượt; cổng G2 dùng tiêu chí theo liên kết.

#### 12.3.2 Thời gian di chuyển và vận tốc

Vận tốc trung bình **không gian** là trung bình điều hòa $\bar v_s=n/\sum_i(1/v_i)$ (không phải trung bình số học của vận tốc điểm); mô hình và quan trắc PHẢI dùng cùng định nghĩa. Ưu tiên so **thời gian di chuyển** theo đoạn/OD (đại lượng cộng được, $\sum L_a/v_a$) thay vì vận tốc. Dữ liệu lớp phủ giao thông của nhà cung cấp bản đồ **không** phải số đếm và có thể bị cấm dùng làm chuẩn (điều khoản dịch vụ; [14], ASM-12) ⇒ chỉ dùng khi giấy phép cho phép, và không thay thế số đếm cho GEH.

#### 12.3.3 Ngập: độ sâu, thể tích và điểm ngập

Chuỗi độ sâu cảm biến (DAT-OBS-04):

$$\mathrm{NSE}=1-\frac{\sum_i(y_i-\hat y_i)^2}{\sum_i(y_i-\bar y)^2},\quad \mathrm{PBIAS}=100\,\frac{\sum_i(y_i-\hat y_i)}{\sum_i y_i},\quad \mathrm{RSR}=\frac{\mathrm{RMSE}}{\sigma_{y}},\quad \mathrm{KGE}=1-\sqrt{(r-1)^2+(\alpha-1)^2+(\beta-1)^2}$$

với $\alpha=\sigma_{\hat y}/\sigma_{y}$, $\beta=\mu_{\hat y}/\mu_{y}$, $r$ = hệ số tương quan Pearson; PBIAS dương = mô hình **đánh giá thấp** (EV-033). Sai số đỉnh và thời điểm đỉnh báo riêng: $\Delta h_{peak}$, $\Delta t_{peak}$ (PHẢI nhỏ hơn $k\,\Delta\tau$, $k$ do dự án đặt, **U**). **Ví dụ (C):** $y=(0.12,0.30,0.45,0.20,0.55,0.08,0.38,0.25)$ m, $\hat y=(0.15,0.26,0.50,0.22,0.42,0.10,0.35,0.31)$ m ⇒ $\mathrm{NSE}=0.8522$, $\mathrm{PBIAS}=0.86\,\%$, $\mathrm{RMSE}=0.0583$ m, $\mathrm{MAE}=0.0475$ m, $\mathrm{RSR}=0.3844$.

**Thang tham chiếu (W, EV-033).** Moriasi et al. (2007), mốc *tháng, lưu vực*: NSE $>0.75$ rất tốt, $0.65$–$0.75$ tốt, $0.50$–$0.65$ chấp nhận được, $<0.50$ không đạt; PBIAS dòng chảy $<\pm10\,\%$, $\pm10$–$15\,\%$, $\pm15$–$25\,\%$, $>\pm25\,\%$; RSR $0$–$0.5$, $0.5$–$0.6$, $0.6$–$0.7$, $>0.7$. Tác giả nêu rõ mức xếp hạng nên điều chỉnh theo dự án. Vì mốc này cho dòng chảy lưu vực theo tháng, ngập đô thị theo phút **không** có ngưỡng chuẩn: dùng thang này làm *tham chiếu* và đặt ngưỡng dự án (**U**) sau khi có dữ liệu Hà Nội (P3-DAT-01).

**Điểm ngập (nhị phân)** theo bảng nhầm lẫn: $\mathrm{POD}=\dfrac{H}{H+F_n}$, $\mathrm{FAR}=\dfrac{F_p}{H+F_p}$, $\mathrm{CSI}=\dfrac{H}{H+F_n+F_p}$ ($H$ = trúng, $F_n$ = bỏ sót, $F_p$ = báo động giả). **Ví dụ (C):** $H=9$, $F_n=3$, $F_p=4$ ⇒ $\mathrm{POD}=0.7500$, $\mathrm{FAR}=0.3077$, $\mathrm{CSI}=0.5625$. **Thiên lệch quan trắc:** báo cáo công dân (DAT-OBS-07) chỉ xuất hiện nơi có người và có thiết bị ⇒ $F_p$ bị đẩy cao (“không có báo cáo” không có nghĩa “không ngập”); tính $\mathrm{FAR}$ chỉ trên tập vị trí có độ bao phủ quan trắc đã biết, và ghi rõ.

#### 12.3.4 Metro

Lượng khách theo khung giờ/ga (DAT-OBS-06): $\mathrm{wMAPE}$ và $r$; ngưỡng **U** (chưa có chuẩn, chưa có API công khai, ASM-12). Chỉ chạy trên dữ liệu thật khi PIPE-07 đã nạp ([11]).

#### 12.3.5 Ma trận tiêu chí chấp nhận

| Đại lượng | Số đo | Tiêu chí | Nguồn tiêu chí | Kiểm thử |
|---|---|---|---|---|
| Lưu lượng liên kết (theo giờ) | GEH | $\mathrm{GEH}<5$ cho $\ge85\,\%$ liên kết trên tập giữ lại $A'$ (**cổng G2**, REQ-N-14); $\mathrm{GEH}<4$ cho tổng toàn mạng; tổng trong $\pm5\,\%$ | EV-032 (W, nguồn thứ cấp) | TST-VAL-01 |
| Lưu lượng liên kết (phụ) | sai số tuyệt đối/tương đối | trong $\pm100$ xe/h nếu $<700$; $\pm15\,\%$ nếu $700$–$2700$; $\pm400$ xe/h nếu $>2700$, cho $>85\,\%$ trường hợp | EV-032 (báo cáo, không cổng) | TST-VAL-01 |
| Thời gian di chuyển | sai số tương đối | trong $15\,\%$ (hoặc 1 phút nếu lớn hơn) cho $>85\,\%$ trường hợp | EV-032 | TST-VAL-02 |
| Vận tốc | RMSE, wMAPE | báo cáo; ngưỡng **U** | – | TST-VAL-02 |
| Độ sâu ngập | NSE, PBIAS, RSR, RMSE | thang EV-033 làm tham chiếu; ngưỡng đô thị **U** | EV-033 (W) + dự án | TST-VAL-03 |
| Điểm ngập | POD, FAR, CSI | báo cáo; ngưỡng **U** | – | TST-VAL-03 |
| Khách metro | wMAPE, $r$ | báo cáo; ngưỡng **U** | – | TST-VAL-04 |

EV-032 là tiêu chí mô phỏng vi mô của FHWA (2004) được trích qua tài liệu cơ quan; bản 2019 dùng dải thống kê (95 % điểm trong dải 2-sigma, 66 % trong 1-sigma). **Phải đối chiếu bản FHWA gốc trước khi phát hành** (nhãn W, nguồn thứ cấp). Số đếm cũng có sai số đo (đếm tay/camera, cỡ vài % đến hơn 10 %, **U**) ⇒ không đòi mô hình chính xác hơn dữ liệu.

### 12.4 Monte Carlo, ensemble và số lần chạy

**Ước lượng.** $R$ lần chạy độc lập (seed khác nhau) cho $Y_1,\dots,Y_R$ của một KPI: $\bar Y=\frac1R\sum Y_r$, $s^2=\frac1{R-1}\sum(Y_r-\bar Y)^2$, $\mathrm{SE}=s/\sqrt R$, khoảng tin cậy $\bar Y\pm t_{1-\alpha/2,\,R-1}\,s/\sqrt R$. Số lần chạy để nửa độ rộng $h$: $R\ge\big(t_{1-\alpha/2,R-1}\,s/h\big)^2$; vì $R\propto1/\mathrm{SE}^2$, giảm SE đi 2 lần tốn gấp 4 lần: với $s=12$, SE $=1,\ 0.5,\ 0.25$ cần $R=144,\ 576,\ 2304$ **(C)**.

**Ví dụ (C).** 12 lần chạy KPI-01: $(412,398,431,405,420,389,417,402,426,395,410,418)$ ⇒ $\bar Y=410.25$, $s=12.835$, $\mathrm{SE}=3.705$, $t_{0.975,11}=2.201$, KTC $95\,\%$ $=[402.09,\ 418.41]$ (nửa độ rộng $1.99\,\%$ của trung bình). Để nửa độ rộng $\le1\,\%$ cần $R=41$, $\le0.5\,\%$ cần $R=153$ (dùng $s=12.84$).

**Số lần chạy theo hệ số biến thiên $\mathrm{CV}=s/\bar Y$ (C, quantile $t$):**

| $\mathrm{CV}$ | nửa độ rộng $5\,\%$ | nửa độ rộng $2\,\%$ |
|---|---|---|
| 0.03 | 5 | 12 |
| 0.05 | 7 | 27 |
| 0.10 | 18 | 99 |

**Tỉ lệ (kết cục nhị phân).** Dùng khoảng Wilson, không dùng Wald: $\frac{\hat p+z^2/2R}{1+z^2/R}\pm\frac{z}{1+z^2/R}\sqrt{\frac{\hat p(1-\hat p)}{R}+\frac{z^2}{4R^2}}$. **(C):** $17/20$ ⇒ Wilson $[0.6396,\ 0.9476]$, còn Wald $[0.6935,\ 1.0065]$ vượt 1 (không hợp lệ); $0/20$ ⇒ Wilson $[0,\ 0.1611]$ (quy tắc ba cho $3/20=0.15$). **Phân vị/trung vị:** bootstrap phần trăm ($B\ge10\,000$); ví dụ trung vị của 12 giá trị trên là $411.00$, KTC $[400,\ 419]$ (C; seed 20261021).

**Độc lập và khởi động.** Các bước thời gian trong một lần chạy **tự tương quan** — **KHÔNG ĐƯỢC** coi mỗi bước là một mẫu độc lập. Đơn vị thống kê là **một lần chạy hoàn chỉnh**. Mạng bắt đầu rỗng ⇒ KPI đầu bị lệch: loại đoạn khởi động (độ dài $\ge$ thời gian di chuyển dài nhất trong mạng, hoặc cắt MSER-5; **U**); chỉ dùng trung bình theo lô (batch means, $\ge20$ lô) cho KPI trạng thái dừng, không dùng cho kịch bản có sự kiện. Seed của lần chạy $r$ lấy từ `SeedSequence(master).spawn(R)` (ADR-019, DAT-PRM-15); **cấm** seed liên tiếp $1,2,3,\dots$ cho bộ sinh không tách luồng.

```text
procedure ENSEMBLE(scn, master_seed, R_min=10, R_max=200, batch=10, eps_rel=0.05, alpha=0.05)
  R := 0
  repeat
     run `batch` replications with seeds spawn(master_seed)[R : R+batch]       # independent streams
     R := R + batch;  update mean_k, s_k for every primary KPI k
     hw_k := t(1-alpha/2, R-1) * s_k / sqrt(R)
  until (R >= R_min and max_k hw_k / |mean_k| <= eps_rel)  or  R >= R_max
  if R >= R_max and not converged: flag UQ_NOT_CONVERGED (report CI as measured)
```

Dừng tuần tự làm tăng nhẹ tỉ lệ dương tính giả (T): với **khẳng định so sánh** (§12.7) dùng $R$ **cố định, ấn định trước** từ mẫu thử và MDE, không dùng quy tắc dừng này.

**Sự kiện hiếm.** Xác suất cỡ $p$ cần $R\approx(1-p)/(p\,\varepsilon^2)$ mẫu cho sai số tương đối $\varepsilon$: $p=0.05$, $\varepsilon=10\,\%$ ⇒ $1900$; $p=10^{-3}$ ⇒ $99\,900$ **(C)**. **Lấy mẫu quan trọng (importance sampling, T):** $\hat p=\frac1R\sum_r\mathbb 1[A(X_r)]\,w_r$ với $X_r\sim g$, $w_r=f(X_r)/g(X_r)$; chất lượng đo bằng cỡ mẫu hiệu dụng $\mathrm{ESS}=(\sum w_r)^2/\sum w_r^2$. **Ví dụ (C):** $P(Z>4)=3.167\times10^{-5}$; MC thô cần $3.16\times10^{6}$ mẫu cho sai số tương đối $10\,\%$ (với $10^4$ mẫu kỳ vọng $0.32$ lần trúng), còn dịch trung bình về 4 ($w=e^{-4x+8}$) với $10^4$ mẫu cho $\hat p=3.176\times10^{-5}$, SE tương đối $2.09\,\%$ (lệch thật $0.29\,\%$). Trọng số suy biến nhanh ở chiều cao ⇒ chỉ dùng cho vài biến kích hoạt (cường độ mưa, đóng liên kết), kiểm ESS. **Chia tách (splitting, T):** $p=\prod_jP(L_{j+1}\mid L_j)$ cho sự kiện động (tắc nghẽn toàn thành phố). Hai kỹ thuật này **không** cần cho MVP; dùng ở T2 cho cascade hiếm (§8.4).

### 12.5 Thiết kế mẫu và phân tích độ nhạy

**Thiết kế mẫu.** MC thô sai số $\propto N^{-1/2}$; LHS (McKay) phân tầng từng biên; chuỗi Sobol có xáo trộn (Owen) cho hàm trơn có sai số giảm nhanh hơn $N^{-1}$ (T). **Đo (C):** $f(u)=e^{\sum_{i=1}^4u_i}$, đúng $=(e-1)^4$, RMSE trên 200 lần lặp độc lập:

| $N$ | MC thô | LHS | Sobol xáo trộn | thô/LHS | thô/Sobol |
|---|---|---|---|---|---|
| 64 | 0.64501 | 0.21608 | 0.039955 | 3.0 | 16 |
| 256 | 0.32328 | 0.11790 | 0.010554 | 2.7 | 31 |
| 1024 | 0.16536 | 0.05794 | 0.001150 | 2.9 | 144 |

Hệ số mũ đo được của RMSE theo $N$: thô $0.49$, LHS $0.48$, Sobol $1.28$ **(C)** — khớp $N^{-1/2}$ của MC (chỗ dựa của TST-CONV-04: độ dốc log–log của SE theo $N$ phải nằm trong $[-0.55,-0.45]$, **U**). **Lưu ý:** lợi thế QMC mất đi với đáp ứng gián đoạn/ngưỡng (ví dụ KPI đếm số liên kết ngập); dùng $N=2^m$, và $\ge8$ lần xáo trộn độc lập để có sai số chuẩn.

**Morris (sàng lọc, T).** Với $k$ yếu tố trong $[0,1]^k$, $p$ mức (chẵn), $\Delta=p/(2(p-1))$, $r$ quỹ đạo: $\mathrm{EE}_i=\dfrac{f(x+\Delta e_i)-f(x)}{\Delta}$, $\mu_i^{\ast}=\frac1r\sum_j\lvert\mathrm{EE}_i^{(j)}\rvert$, $\sigma_i$ = độ lệch chuẩn. $\mu^{\ast}$ lớn ⇒ có ảnh hưởng; $\sigma/\mu^{\ast}$ lớn ⇒ phi tuyến/tương tác. Chi phí $r(k+1)$ lần chạy. **Ví dụ (C):** Ishigami $a=7,b=0.1$, $r=30$, $p=4$ ($\Delta=2/3$), 120 lần chạy: $\mu^{\ast}=(8.12,\ 7.88,\ 6.25)$, $\sigma=(6.34,\ 7.55,\ 8.98)$ — thứ hạng trùng thứ hạng $S_T$ giải tích nhưng độ lớn **không** ở thang phương sai. Mặc định: $r=30$, $p=4$ (T).

**Chỉ số Sobol (Saltelli 2010 và Jansen, T).** $S_i=V_{X_i}(E[Y\mid X_i])/V(Y)$, $S_{T_i}=1-V_{X_{\sim i}}(E[Y\mid X_{\sim i}])/V(Y)$, ước lượng với hai ma trận mẫu $A,B$ và $A_B^{(i)}$ ($A$ thay cột $i$ bằng cột $i$ của $B$): $\hat S_i=\frac{1}{N\,\hat V}\sum_jf(B)_j\big(f(A_B^{(i)})_j-f(A)_j\big)$, $\hat S_{T_i}=\frac1{2N\,\hat V}\sum_j\big(f(A)_j-f(A_B^{(i)})_j\big)^2$; chi phí $N(k+2)$. **Kiểm chứng (C; Ishigami, $N=2^{17}$, 655 360 lần tính):** $\hat S=(0.3180,\ 0.4395,\ 0.0011)$ so với giải tích $(0.3139,\ 0.4424,\ 0)$; $\hat S_T=(0.5593,\ 0.4421,\ 0.2433)$ so với $(0.5576,\ 0.4424,\ 0.2437)$. **Bộ mô phỏng ngẫu nhiên:** coi seed là một yếu tố giả (dummy) hoặc lấy trung bình $m$ seed mỗi điểm thiết kế; chỉ số của seed cho biết tỉ phần phương sai ngẫu nhiên nội tại (T).

**Ngân sách tính toán (C, số học).** Một lần chạy 3 giờ mô phỏng ở RTF $=10$ mất $18$ phút (REQ-N-02); $W=4$ worker, hiệu suất $\eta=0.7$ (REQ-N-16) ⇒ thời gian thực $=\text{số lần chạy}\times18/(W\eta)$ phút:

| Phương án | Số lần chạy | Thời gian thực |
|---|---|---|
| Ensemble 30 seed × 2 kịch bản (cặp) | 60 | 385.7 phút $=6.4$ giờ |
| Morris $r=30$, $k=10$ | 330 | 35.4 giờ |
| LHS 200 điểm (huấn luyện mô hình thay thế) | 200 | 21.4 giờ |
| Sobol $N=2^{10}$, $k=10$ | 12 288 | 1316.6 giờ $=54.9$ ngày |
| Sobol $N=2^{12}$, $k=10$ | 49 152 | 5266.3 giờ $=219$ ngày |

**Hệ quả thiết kế:** Sobol trực tiếp trên mô phỏng đầy đủ là **không khả thi** ở quy mô pilot; quy trình bắt buộc là Morris sàng lọc ($\le10$ yếu tố giữ lại) → lập mô hình thay thế (GP/PCE, T) từ $\sim200$ điểm LHS → Sobol **trên mô hình thay thế**, kiểm lại bằng một vài điểm mô phỏng thật (TST-VAL-05: thứ hạng yếu tố ổn định qua hai bộ mẫu độc lập, Spearman $\ge0.8$, **U**).

### 12.6 Hợp nhất dữ liệu, đồng hóa và sai số mô hình

**Hợp nhất nghịch đảo phương sai** (nguồn độc lập, không thiên lệch): $\hat x=\frac{\sum_iw_ix_i}{\sum_iw_i}$, $w_i=\sigma_i^{-2}$, $\sigma_{\hat x}^2=1/\sum_iw_i$; sai số tương quan dùng dạng hiệp phương sai $\hat x=(\mathbf 1^{\top}\Sigma^{-1}\mathbf 1)^{-1}\mathbf 1^{\top}\Sigma^{-1}\mathbf x$. **Ví dụ (C):** $x_1=0.30$ ($\sigma_1=0.10$), $x_2=0.36$ ($\sigma_2=0.05$) ⇒ trọng số $0.2/0.8$, $\hat x=0.3480$, $\sigma_{\hat x}=0.0447$ (nhỏ hơn cả hai $\sigma_i$).

**Bộ lọc Kalman vô hướng** (đường cơ sở cho MOD-DA T2; **NB-13: không có đồng hóa thời gian thực trong MVP**): dự báo $P^{-}_k=P_{k-1}+Q$; độ lợi $K_k=P^{-}_k/(P^{-}_k+R_n)$; cập nhật $x_k=x_{k-1}+K_k(z_k-x_{k-1})$, $P_k=(1-K_k)P^{-}_k$. **Ví dụ (C):** $x_0=0$, $P_0=1$, $Q=0.01$, $R_n=0.25$, $z=(0.9,1.1,1.0,0.8)$ ⇒ $K=(0.8016,\ 0.4570,\ 0.3320,\ 0.2711)$, $\hat x=(0.7214,\ 0.8944,\ 0.9295,\ 0.8944)$, $P=(0.2004,\ 0.1142,\ 0.0830,\ 0.0678)$. Với trạng thái nhiều chiều: EnKF $K=P^fH^{\top}(HP^fH^{\top}+R)^{-1}$ với $P^f$ từ độ lệch của ensemble, cần *localization* và *inflation* (T).

**Sai số mô hình (Kennedy–O'Hagan, T).** $y^{obs}(x)=\eta(x,\theta^{\ast})+\delta(x)+\varepsilon$ với $\delta$ là hàm sai khác cấu trúc. $\theta$ và $\delta$ **không định danh riêng được** nếu không có ràng buộc; bỏ qua $\delta$ làm lệch $\theta$ (thế vào sai số). **Ví dụ (C):** $\eta=\theta x$, $\theta^{\ast}=2$, $\delta(x)=0.3\sin x$, nhiễu $\sigma=0.05$: bình phương tối thiểu bỏ qua $\delta$ cho $\hat\theta=2.0641$ (lệch $+3.2\,\%$) và phần dư còn cấu trúc $(-0.040,\ 0.122,\ 0.132,\ -0.129)$. **Quyết định dự án:** MVP **không** khớp GP cho $\delta$; thay bằng (a) bản đồ phần dư theo liên kết/giờ/lớp đường trên $A'$ để chẩn đoán cấu trúc, (b) ước lượng $\sigma_\delta^2$ theo lớp từ phần dư giữ lại. Khoảng dự báo cho một quan trắc mới (giả thiết các nguồn độc lập, **U**): $\sigma_{\text{tot}}^2\approx\sigma_{\text{seed}}^2+\sigma_{\text{param}}^2+\sigma_{\delta}^2+\sigma_{\text{obs}}^2$; khoảng dự báo kiểu conformal ở §14.8 (TST-VAL-07).

**Quy trình hiệu chuẩn – kiểm định (REQ-F-30, REQ-F-31).**

```text
procedure CALIBRATE(Theta, theta0, A, A_holdout, budget)          # MOD-OPT; algorithms in §11.3
  require V1 and V2 passed (TST-MMS, TST-CONV)                    # never tune to hide code defects
  1. SCREEN   Morris(r >= 20) on Theta; keep S = {i : mu*_i >= 0.05 * max_j mu*_j}; freeze others at theta0
  2. IDENTIFY for i in S: profile L along theta_i +/- delta_i; if change in L < 2 * SE(L) then non-identifiable -> freeze
  3. FIT      SPSA / Nelder-Mead on L(theta) over A, common random numbers, m seeds per evaluation
  4. VALIDATE evaluate criteria of §12.3.5 on A_holdout ONCE; no value from A_holdout flows back into theta
  5. if pass: freeze theta*, write parameter-set manifest (DAT-PRM, hash, ids of A and A_holdout)
     else: diagnose residual map (link, time of day, class) -> structural issue; do NOT retune on A_holdout
  6. if A_holdout was consumed twice for one parameter lineage then it is burned -> require a new hold-out
```

Chia dữ liệu: tách **theo thời gian** (ngày khác nhau) và **theo không gian** (liên kết giữ lại, $\ge20\,\%$, §11.3). **Kiểm tra dự báo hậu nghiệm (TST-VAL-06, T):** từ phân bố tham số sau hiệu chuẩn (ensemble nhiều lần hiệu chuẩn từ khởi điểm khác nhau là xấp xỉ thực dụng, **U**), sinh $y^{rep}$, tính thống kê $T$ (ví dụ trung bình GEH, đỉnh lưu lượng), $p_B=P(T(y^{rep})\ge T(y^{obs}))$; cảnh báo nếu $p_B<0.05$ hoặc $>0.95$.

### 12.7 Suy luận nhân quả và so sánh can thiệp

**Mô hình hiệu ứng.** Với kịch bản $s$, seed $\omega$ và tập can thiệp $a\in\{0,1\}$ ($0$ = đối chứng), đầu ra $Y(a;s,\omega)$. Hiệu ứng $\tau(s)=E_\omega[Y(1;s,\omega)-Y(0;s,\omega)]$. Trong mô phỏng tất định theo seed, **can thiệp** $\mathrm{do}(X)$ là thay cơ chế của $X$ (qua `MOD-INT`, ghi nhật ký) chứ không phải điều kiện hóa trên $X$; so sánh nhánh từ checkpoint (REQ-F-22) là bản phản thực nghiệm sạch vì mọi phần còn lại (RNG, trạng thái) đồng nhất.

```text
procedure COMPARE(scn, int_set, master_seed, R)                    # REQ-F-20, REQ-F-22
  for r in 1..R:
      s_r  := spawn(master_seed, r)                                # common random numbers
      Y0_r := RUN(scn, no_intervention, s_r)
      ck   := checkpoint at the intervention time                  # branch point
      Y1_r := RUN_FROM(ck, int_set, s_r)                           # same RNG state until the intervention acts
      d_r  := Y1_r - Y0_r
  report mean(d), paired CI  mean(d) +/- t(1-alpha/2, R-1) * s_d / sqrt(R),  effect size mean(d)/s_d, MDE
```

**Số ngẫu nhiên chung (CRN).** $\mathrm{Var}(\bar d)=\frac{2\sigma^2}{R}(1-\rho)$ (cùng phương sai $\sigma^2$ mỗi nhánh, tương quan $\rho$) so với $2\sigma^2/R$ khi độc lập. **Ví dụ (C):** nhiễu chung $\sigma=10$, nhiễu riêng $\sigma=3$ mỗi nhánh, hiệu ứng thật $-8$: dưới CRN $\rho=0.9173$, $\mathrm{Var}(d)=17.79$ so với $213.38$ khi độc lập (giảm $12.0$ lần, $\approx1/(1-\rho)$); số cặp để nửa độ rộng $1.0$ trên hiệu số là $69$ (CRN) so với $820$ (độc lập). Độ nhạy phát hiện tối thiểu (MDE, công suất $80\,\%$, $\alpha=0.05$): $\mathrm{MDE}=(z_{1-\alpha/2}+z_{1-\beta})\,s_d/\sqrt R$ ⇒ với $R=30$: $2.157$ (CRN) và $7.472$ (độc lập) đơn vị KPI **(C)**.

**Điều kiện để CRN hiệu quả (đồng bộ hóa).** Mỗi thành phần ngẫu nhiên lấy số từ **luồng riêng** theo khóa $(\text{module},\ \text{loại thực thể},\ \text{id thực thể})$ (DAT-PRM-15), để thêm một can thiệp không làm dịch số ngẫu nhiên của thực thể không bị ảnh hưởng. Nếu không, tương quan $\rho$ rơi về $\approx0$ và lợi ích mất. TST-DET-04 (bất biến theo số worker) bảo vệ cùng cơ chế.

**Quy tắc quy kết (“A gây B”).** Báo cáo chỉ được nêu quan hệ nhân quả khi đồng thời: (i) KTC cặp của hiệu số không chứa 0 với $R$ ấn định trước; (ii) hiệu ứng lớn hơn sàn nhiễu số trị (ngân sách §2.5) và dải sai số mô hình $\sigma_\delta$; (iii) có đường lan truyền trong bản đồ ghép nối (C1–C14, [01 §3.4]) giải thích được. Khi so sánh $K$ can thiệp trên nhiều KPI, hiệu chỉnh đa so sánh Holm–Bonferroni (ngưỡng $\alpha/(K-i+1)$ cho p-value sắp tăng dần; $K=4$: $0.0125,\ 0.0167,\ 0.025,\ 0.05$ **(C)**; với $p=(0.004,0.018,0.030,0.20)$ chỉ bác bỏ giả thuyết đầu) hoặc chỉ báo cáo cỡ hiệu ứng kèm KTC. Kết luận nhân quả của mô phỏng là **có điều kiện** theo miền hợp lệ của mô hình và chỉ có giá trị với thực tế khi đã qua V3 (§12.3).

### 12.8 Tham số của §12 và móc kiểm thử

| Tham số (DAT-PRM-13/15) | Mặc định | Miền | Nhãn | Ghi chú |
|---|---|---|---|---|
| Số seed ensemble $R$ (mặc định) | 30 | 10–200 | U | $R_{\min}=10$, $R_{\max}=200$ |
| Nửa độ rộng mục tiêu (KPI chính) | $5\,\%$ | 1–10 % | U | $\varepsilon_{\mathrm{rel}}$ của ENSEMBLE |
| Mức tin cậy $1-\alpha$ | 0.95 | 0.90–0.99 | T | – |
| GEH ngưỡng / tỉ lệ liên kết | 5 / $85\,\%$ | – | W (EV-032, REQ-N-14) | trên tập giữ lại $A'$ |
| Tỉ lệ giữ lại $A'$ | $\ge20\,\%$ liên kết | – | U | §11.3 |
| Morris $(r,p)$ | $(30,\ 4)$ | $r\in[20,50]$ | T | $\Delta=2/3$ |
| Sobol $N$ | $2^{12}$ (mô hình thay thế) | $2^{10}$–$2^{17}$ | T | không chạy trên mô phỏng đầy đủ |
| Ngân sách sai số, bước đồng bộ | $1.0\,\%$ giữa $\Delta\tau=60$ và $30$ s | – | U | §2.5, §12.2.4 |
| Mức tối thiểu $p_{\mathrm{fit}}$ | 0.8 (trơn, sốc căn thẳng); 0.4 (tiếp xúc) | – | U | §12.2.2, chốt ở P2 |

| Nội dung | Miền hợp lệ | Hạn chế chính | Kiểm thử |
|---|---|---|---|
| Bài toán nghiệm chuẩn | mọi mô hình có nghiệm đóng (§12.2.1) | không bắt được lỗi chỉ xuất hiện ở tương tác đa module | TST-MMS-01…10 |
| $p_{\mathrm{fit}}$, GCI | $\ge4$ mức lưới tỉ số 2, QoI đơn điệu | gián đoạn cần căn thẳng; QoI không đơn điệu ⇒ không GCI | TST-CONV-01, TST-CONV-02 |
| Hội tụ phân bổ | gap tương đối theo §4.3 | – | TST-CONV-03 |
| SE theo $N$ | $R\ge10$, seed độc lập | không áp dụng cho bước thời gian tự tương quan | TST-CONV-04 |
| GEH, tiêu chí lưu lượng | số đếm theo giờ, $\ge$ vài chục liên kết | số đếm có sai số đo; thiếu dữ liệu Hà Nội (ASM-12) | TST-VAL-01, TST-VAL-02 |
| Số đo ngập | chuỗi cảm biến/điểm ngập có độ bao phủ biết trước | báo cáo công dân thiên lệch | TST-VAL-03 |
| Độ nhạy | thứ hạng ổn định giữa hai bộ mẫu | Sobol trực tiếp không khả thi (§12.5) | TST-VAL-05 |
| Dự báo hậu nghiệm | có phân bố tham số sau hiệu chuẩn | xấp xỉ bằng ensemble hiệu chuẩn (**U**) | TST-VAL-06 |
| Xác định và seed | cùng bộ ba phiên bản | – | TST-DET-01, TST-DET-02, TST-DET-04 |


---

## 13. Bất biến và cổng chấp nhận bước (INV-01…20; chủ sở hữu MOD-VAL, pos 17)

**Phạm vi.** Mục này là **nơi duy nhất định nghĩa** `INV-01…20` (§13.2: INV-01…14; §13.8: INV-15…20, mở rộng đa ngành): phát biểu toán học, nơi và thời điểm đánh giá, dung sai, hành động khi vi phạm, mã lỗi và test. Các mục §3–§12 chỉ *dẫn chiếu* INV theo mã. Bất biến là **điều kiện cần, không phải điều kiện đủ**: toàn bộ INV xanh **không** chứng minh mô phỏng đúng (xem §13.5 và §12). Chủ sở hữu: `MOD-VAL` (pos 17, [01 §3.3]); riêng INV-13 và INV-14 còn được bảo vệ ở CI và lint ([CODING_STANDARDS]). **Yêu cầu:** REQ-F-35 (cổng INV-01…05), REQ-F-08 (INV-14), REQ-F-21 (INV-13), REQ-N-01, REQ-N-15. **Tham số:** DAT-PRM-13 (dung sai, ngân sách sai số). **Trường dữ liệu:** DAT-VAL-01 (phần dư), DAT-VAL-03 (ước lượng sai số). **Sự kiện:** EVT-VAL-01, EVT-RUN-08. **Móc kiểm thử:** TST-INV-01…20 (mỗi test kiểm đúng một INV, gồm ca *xanh* trên ca chuẩn và ca *đỏ* với lỗi chèn ở §13.5 và §13.8.6).

### 13.1 Ba lớp bất biến và nơi đánh giá

Bảng dưới đây áp dụng cho INV-01…14; INV-15…20 mở rộng hai lớp D và S ở §13.8.1.

| Lớp | Gồm | Đánh giá ở đâu | Chi phí | Khi vi phạm |
|---|---|---|---|---|
| **G — cổng bước** (năm bất biến chấp nhận bước, nguồn 6d18f793) | INV-01 bảo toàn · 02 ổn định · 03 cận sai số · 04 nhất quán nhân quả · 05 ngân sách tính toán | `MOD-VAL` ở pos 17 trên vùng staging, **mỗi** bước đồng bộ | $O(N_c)$ (quét vector hóa), ngân sách 5 % thời gian bước ([01 §12.1]) | từ chối bước ⇒ thang rollback §2.6 (riêng INV-05: §13.3.5) |
| **D — miền** (đặc thù vật lý) | INV-06 mật độ · 07 thông lượng · 08 thể tích nước · 09 không âm và hữu hạn · 11 bảo toàn hành khách · 12 bảo toàn luồng tại nút | module chủ ghi tự kiểm sau **mỗi bước con**; `MOD-VAL` kiểm lại trên staging bằng quét độc lập | $O(N_c)$ | coi là vi phạm lớp G tương ứng (§13.2 cột “Mã”) ⇒ từ chối bước |
| **S — hệ thống** | INV-10 đơn vị và thứ nguyên · 13 tất định · 14 một chủ ghi duy nhất | INV-10 và INV-14: tại biên module và tại `STAGE.merge` (mỗi bước, chỉ đọc nhãn); INV-13: CI và kiểm định lặp mẫu | $O(\text{số trường})$ | INV-10, INV-14 ⇒ **dừng run ngay** (lỗi hợp đồng, rollback không sửa được); INV-13 ⇒ run đánh dấu không tái lập |

```text
 STAGE sau pos 16
   │
   ├─ quét vector:   INV-06 · INV-07 · INV-09 · INV-01 · INV-08 · INV-11 · INV-12      → phần dư r_i = |residual_i| / (tol_i · scale_i)
   ├─ quét vô hướng: INV-02 (max λ,ω) · INV-04 (hàng đợi sự kiện) · INV-05 (t_wall, RSS) · INV-03 (proxy sai số)
   ├─ nhãn:          INV-10 (đơn vị) · INV-14 (chủ ghi)                                  → fatal nếu sai
   ▼
 ACCEPT  ⇔  mọi r_i ≤ 1  ∧  không fatal            (r_i = phần dư đã chuẩn hóa theo dung sai; ghi vào DAT-VAL-01)
   ├─ ACCEPT: commit nguyên tử · cập nhật EWMA(max_i r_i) · nếu EWMA vượt ngưỡng (§13.3.3) ⇒ yêu cầu R2 ở biên bước kế
   └─ REJECT: STAGE.discard() · EVT-VAL-01 (INV, trường, module vi phạm, r_i) · R1 (refine offender) → R2 → FAIL (E-SIM-003)
```

**Chuẩn hóa phần dư.** Mọi bất biến đo bằng một **phần dư chuẩn hóa** $r=\dfrac{\lvert\text{residual}\rvert}{\mathrm{tol}\cdot\max(1,\ \text{scale})}$ (scale = tổng khối lượng, thể tích, hành khách… tương ứng); bất biến **đỏ** khi $r>1$. Dạng chuẩn hóa này (a) tránh dung sai tuyệt đối vô nghĩa khi quy mô đổi (một ô hay 50 000 ô), (b) cho phép đo “gần đỏ” để phát hiện trôi (§13.3.3).

### 13.2 Bảng định nghĩa INV-01…14

| ID | Phát biểu (toán học) | Đánh giá | Dung sai (DAT-PRM-13) | Mã khi đỏ | Kiểm thử |
|---|---|---|---|---|---|
| INV-01 | **Bảo toàn xe/PCU** (và, ở T2, công suất theo đảo): $\Big\lvert\Big[\sum_i n_i^{k+1}+\sum_o B_o^{k+1}+\sum_{m}\mathrm{PCE}_m\Big]-\Big[\sum_i n_i^{k}+\sum_o B_o^{k}+\sum_m\mathrm{PCE}_m\Big]-(F^{\mathrm{in}}-F^{\mathrm{out}})\Big\rvert$ gồm **ô gốc ảo** $B_o$ và vùng vi mô (§3.3, §3.7); T2: mỗi đảo điện $\mathcal I$: $\lvert\sum_{k\in\mathcal I}P_k\rvert$ sau cân bằng đảo (§9.7) | pos 17, mỗi bước (và mỗi bước con của TRF) | $\mathrm{tol}_{cons}=10^{-9}$ tương đối theo $\max(1,\sum n)$; công suất: $10^{-9}$ p.u. | E-VAL-001 | TST-INV-01, TST-GOLD-02 |
| INV-02 | **Ổn định số (CFL):** $\max_i\{\lambda_i,\omega_i\}\le\mathrm{CFL}_{\max}$ với $\lambda_i=v_{f,i}\Delta t/L_i$, $\omega_i=w_i\Delta t/L_i$ (§3.3); T2 khuếch tán/quán tính: bước thích nghi thỏa §7.5 | mỗi bước con, trước khi tích phân | $\mathrm{CFL}_{\max}=1$ cứng; thiết kế $\le0.9$ | E-VAL-002; ở bước con nhỏ nhất: E-SIM-004 | TST-INV-02, TST-CONV-01 |
| INV-03 | **Cận sai số:** $E_c(k)\le\varepsilon_c$ cho từng thành phần $c$ và $\sum_cE_c\le\varepsilon_{tot}=5\,\%$ (§2.5), $E_c$ ước lượng theo chế độ ngoại tuyến (Richardson/GCI, §12.2) hoặc **proxy trực tuyến** (§13.3.2); chỉ tuyên bố “$E<5\,\%$” khi có ước lượng, không khi chỉ có proxy | pos 17 (proxy); CI (ngoại tuyến) | $\varepsilon_{c}=(1.0,\ 1.5,\ 0.5,\ 1.0,\ 1.0)\,\%$ cho (HYD, TRF, PWR, POP, ghép) | E-VAL-003 | TST-INV-03, TST-CONV-02, TST-CONV-03 |
| INV-04 | **Nhất quán nhân quả:** (i) khóa $(\mathrm{sim\_time},\mathrm{priority},\mathrm{seq})$ của sự kiện được xử lý **đơn điệu tăng**; (ii) không sự kiện nào có $\mathrm{sim\_time}<t_{\text{đồng hồ}}$; (iii) mọi đọc dữ liệu staged chỉ từ module có vị trí nhỏ hơn; (iv) phản hồi ngược (C6, C7, C11 ở [01 §3.4]) chỉ dùng trạng thái đã commit của bước trước (trễ đúng 1); (v) $t_{k+1}=t_k+\Delta\tau$ | hàng đợi sự kiện + `STAGE.merge` | không có dung sai (logic) | E-VAL-004 | TST-INV-04 |
| INV-05 | **Ngân sách tính toán:** $\mathrm{med}_5(t_{\text{wall}})\le t_{\text{budget}}=\Delta\tau/\mathrm{RTF}_{\min}$; $\max t_{\text{wall}}\le\kappa_{\text{spike}}\,t_{\text{budget}}$; $\mathrm{RSS}\le M_{\max}$ (4 GiB, REQ-N-17); dung lượng đĩa theo hạn mức run | cuối mỗi bước | $t_{\text{budget}}=6.0$ s ($\mathrm{RTF}_{\min}=10$, REQ-N-02); $\kappa_{\text{spike}}=3$ (U) | E-VAL-005 → degrade (§13.3.5); E-SIM-007 khi hết bậc | TST-INV-05, TST-PERF-02, TST-PERF-03 |
| INV-06 | **Giới hạn mật độ:** $0\le n_i\le N_i=\rho_{j,i}L_i$ (ô thường); $B_o\ge0$ (ô gốc ảo, không giới hạn trên); dùng tham số hiệu dụng của bước (§3.5) | mỗi bước con, mọi ô | $\varepsilon_\rho=10^{-9}$ tương đối theo $N_i$ | E-VAL-002 | TST-INV-06 |
| INV-07 | **Thông lượng hợp lệ:** $0\le y_{i\to j}\le\min\{S_i,R_j\}$, $S_i\le Q_i\Delta t$ ($Q_i$ gồm $\phi_q$ và tỉ lệ xanh $\gamma$), $\sum_iy_{i\to j}\le R_j$ tại nút (§3.4, §5) | mỗi bước con, mọi liên kết ô và nút | $\varepsilon_y=10^{-9}$ tương đối theo $Q_i\Delta t$ | E-VAL-002 | TST-INV-07 |
| INV-08 | **Cân bằng thể tích nước:** $\Big\lvert\sum_iV_i^{k+1}-\sum_iV_i^{k}-\Big(\textstyle\sum_iP_i^{\mathrm{net}}A_i-\Phi^{\mathrm{out}}-\Phi^{\mathrm{pump}}\Big)\Big\rvert$ với mưa hiệu dụng, dòng ra biên và bơm tính là **dòng ra** (§7.4, §7.6) | mỗi bước con HYD | $\mathrm{tol}_{cons}$ | E-VAL-001 | TST-INV-08, TST-GOLD-03 |
| INV-09 | **Không âm và hữu hạn:** mọi mảng trạng thái hữu hạn (không NaN, không $\pm\infty$); đại lượng vật lý không âm ($n,B,V,h$, hàng đợi, hành khách, nồng độ, mưa); $\mathrm{SoC}\in[\mathrm{SoC}_{\min},\mathrm{SoC}_{\max}]$; **KHÔNG ĐƯỢC cắt (clip) để che** (§13.5, lỗi F2) | pos 17, mọi trường staged | hữu hạn: 0 dung sai; âm: $\mathrm{tol}_{neg}=10^{-12}$ theo thang trường (chỉ cho module không có chứng minh không âm theo cấu trúc) | E-VAL-002; dữ liệu vào từ ngoài: E-DAT-004 | TST-INV-09 |
| INV-10 | **Đơn vị và thứ nguyên:** mọi trường mang nhãn đơn vị; nhãn tải trọng **bằng** nhãn trong từ điển [08] (so sánh thứ nguyên và hệ số quy đổi); không quy đổi ngầm ở lõi (chỉ adapter `MOD-ING`/UI được quy đổi); mọi phương trình trong tài liệu này đồng nhất thứ nguyên | tại biên module (mỗi bước, chỉ đọc nhãn) và CI | không dung sai | E-SIM-010; khi nạp dữ liệu: E-DAT-001, E-DAT-002, E-DAT-003 | TST-INV-10, TST-UNIT-14, TST-CON-05 |
| INV-11 | **Bảo toàn hành khách:** $\sum_kQ_k(t)+\sum_nB_n(t)+E(t)=A(t)$ (sân ga + trên tàu + đã ra ga = đã vào hệ thống; §6.1) | mỗi bước, mỗi tuyến | $\mathrm{tol}_{cons}$ | E-VAL-001 | TST-INV-11 |
| INV-12 | **Bảo toàn luồng tại nút (phân bổ):** (a) $\sum_{p\in P_w}h_p=d_w$ cho mọi cặp OD $w$; (b) với mọi nút $v$ và gốc $o$: $\sum_{a\in\delta^+(v)}x^o_a-\sum_{a\in\delta^-(v)}x^o_a=D_o\mathbb 1[v=o]-d^o_v$; (c) $h_p\ge0$ (§4.1, §4.3) | cuối mỗi kỷ nguyên phân bổ (300 s) | $\mathrm{tol}_{cons}$ | E-VAL-001 | TST-INV-12, TST-CONV-03 |
| INV-13 | **Tất định:** cùng bộ ba phiên bản $(\text{code\_sha},\ \text{dataset ids}+\text{hash},\ \text{seed})$ ⇒ cùng chuỗi băm $h_k=H(h_{k-1}\,\Vert\,\text{state}_k)$ cho mọi $k$ ([01 §6.2]); thứ tự duyệt tập hợp theo khóa id đã sắp; luồng RNG khóa theo $(\text{module},\text{loại thực thể},\text{id})$ (DAT-PRM-15); không đọc đồng hồ tường | CI (cùng image) và kiểm định lặp mẫu; so khớp replay | cùng nền tảng: **bit-đúng**; khác nền tảng: KPI trong $\mathrm{rtol}=10^{-9}$ (U, TST-DET-05) | E-SIM-009 | TST-INV-13, TST-DET-01…05 |
| INV-14 | **Một chủ ghi duy nhất:** $\forall f\in\mathcal F:\ \lvert\{m:\ m\text{ ghi }f\}\rvert=1$ và chủ ghi $=\mathrm{owner}(f)$ trong sổ sở hữu sinh từ [08]; đọc staged chỉ theo ADR-041; `MOD-DA` chỉ gửi hiệu chỉnh tới chủ ghi | `STAGE.merge` (runtime), lint `owner-check` và `import-graph` (build) | không dung sai | E-SIM-010 | TST-INV-14 |

### 13.3 Diễn giải chi tiết

#### 13.3.1 Bảo toàn (INV-01, 08, 11, 12) và vì sao phải có cả ba tầng

Bảo toàn **theo cấu trúc** (§3.3 mệnh đề, §7.4 tính chất (a)) có nghĩa phần dư lý thuyết bằng 0 và phần dư đo được chỉ là làm tròn dấu phẩy động. Ví dụ **(C; `calc11_inv.py`)**: cộng tuần tự $N=10^5$ và $10^6$ số dương float64 có sai số tương đối $1.0\cdot10^{-14}$ và $6.2\cdot10^{-15}$ (so với `fsum` chính xác); dung sai $10^{-9}$ do đó dư $\approx10^{5}$ lần cho sai số cộng. Nếu phần dư vượt $10^{-9}$, nguyên nhân gần như chắc chắn là **lỗi logic** (mất/ tạo khối lượng ở nút, biên, vùng vi mô, ô gốc ảo), không phải làm tròn. Phần dư phải tính **trên cùng thứ tự cộng cố định** (cộng cặp theo id đã sắp, INV-13) để chính phần dư cũng tất định.

**INV-12 trong thuật toán lặp.** Với MSA/Frank–Wolfe luồng mới là **tổ hợp lồi** của hai nghiệm khả thi nên bảo toàn tại nút được giữ nguyên theo cấu trúc (§4.3); phần dư đo bắt lỗi cài đặt (ví dụ tập đường đi bị cắt tỉa làm mất một phần nhu cầu).

#### 13.3.2 INV-03: ước lượng sai số trực tuyến và ngoại tuyến

Sai số rời rạc hóa **không quan sát được trực tiếp** khi chạy (không có nghiệm đúng). Ba cơ chế, dùng theo thứ tự tin cậy giảm dần:

| Cơ chế | Dùng cho | Khi nào | Nhãn |
|---|---|---|---|
| Ngoại tuyến (Richardson, GCI, cặp $\Delta\tau,\Delta\tau/2$) | HYD, TRF, ghép nối | CI, bắt buộc pass (TST-CONV-01/02) | T/C (§12.2) |
| Shadow nửa-bước trên mạng con lấy mẫu | TRF, HYD | mỗi checkpoint (600 s), tùy chọn | U (chi phí đo ở BM-SIM-02) |
| Proxy trực tuyến: gap phân bổ tương đối (ngân sách 0.5 %, §4.2); biên CFL còn lại $1-\max\lambda$; **số lần R1 trong cửa sổ**; phần dư bảo toàn | TRF/ASG; cảnh báo sớm cho phần còn lại | mỗi bước | U |

Ở T1, **HYD và POP không có proxy sai số trực tuyến đáng tin**: sai số HYD chỉ biết ngoại tuyến (TST-CONV-02), sai số POP biết qua khoảng tin cậy ensemble (§12.4). Với các thành phần đó `DAT-VAL-03` ghi `error_mode = offline` và báo cáo **PHẢI** nói rõ (REQ-N-23). INV-03 trực tuyến vì vậy chỉ **bắt buộc** cho TRF/ASG; ở các thành phần còn lại nó chỉ phát cảnh báo khi proxy xấu đi.

#### 13.3.3 Trôi sai số và kích hoạt R2

Một bước có thể **xanh** ($r\le1$) nhưng $r$ tăng dần qua nhiều bước (sai số tích lũy, tách bước lệch dần). Định nghĩa $\varrho_k=\max_ir_i(k)$ và trung bình mũ $\bar\varrho_k=\lambda_{\mathrm{ewma}}\varrho_k+(1-\lambda_{\mathrm{ewma}})\bar\varrho_{k-1}$. **Trôi** khi $\bar\varrho_k>\vartheta_{\mathrm{drift}}$ **và** $k\ge W_{\mathrm{drift}}$ bước kể từ checkpoint/lần R2 gần nhất. Tham số khởi điểm (U): $\lambda_{\mathrm{ewma}}=0.2$, $\vartheta_{\mathrm{drift}}=0.5$, $W_{\mathrm{drift}}=10$ bước ($=600$ s, bằng chu kỳ checkpoint). **Ví dụ (C):** $\varrho_j=0.05j$ (tăng đều, mọi bước còn xanh): EWMA vượt $0.5$ lần đầu ở $j=14$ ($\varrho_{14}=0.70<1$, $\bar\varrho_{14}=0.5088$) — R2 kích hoạt **trước** khi có bất kỳ bước nào đỏ. R2 khôi phục checkpoint gần nhất (≤ 600 s), áp dụng tinh chỉnh toàn cục (nửa bước con của module dẫn đầu $\varrho$), chạy lại; tối đa **một lần mỗi cửa sổ** (§2.6).

#### 13.3.4 Quy tắc quy kết module vi phạm (offender)

R1 chỉ tinh chỉnh **đúng module gây lỗi**, nên VAL phải quy kết. Quy tắc: bất biến cấp trường ⇒ chủ ghi của trường đó; bất biến tổng hợp ⇒ module cập nhật đại lượng ấy; nhiều ứng viên ⇒ module có phần dư lớn nhất, hòa ⇒ vị trí nhỏ nhất trong thứ tự cập nhật (tất định).

| Bất biến | Offender | Tinh chỉnh ở R1 (mỗi lần) |
|---|---|---|
| bảo toàn xe (cấp mạng), thông lượng, mật độ | `MOD-TRF` (`MOD-TRFM` nếu phần dư ở biên vùng vi mô) | $\Delta t_c\leftarrow\Delta t_c/2$ (số bước con $m\leftarrow2m$) |
| CFL, nước | `MOD-HYD` | số bước con $m_h\leftarrow2m_h$ (trần $m_h\le16$, §7.4) |
| gap phân bổ | `MOD-ASG` | $\theta_{\min}\leftarrow\theta_{\min}/2$ (§4.2) |
| hành khách | `MOD-MTR` | chia nhỏ cửa sổ sự kiện (xử lý theo $\Delta\tau/2$) |
| sự kiện/nhân quả | module phát sự kiện sai | **không tinh chỉnh được** (lỗi logic) ⇒ thất bại sau R1 |
| không âm/hữu hạn | chủ ghi của trường vi phạm | như bảo toàn của module đó |

Lỗi **logic** (không phụ thuộc bước thời gian) không thể “rollback cho hết”: sau 3 lần R1 và 1 lần R2 run dừng với `E-SIM-003`, kèm mã INV chiếm ưu thế trong payload của EVT-VAL-01 — đây là hành vi **đúng** (tránh che lỗi bằng cách thử lại).

#### 13.3.5 INV-05: ngân sách tính toán và bậc suy giảm (degrade)

Rollback R1 **không** áp dụng cho INV-05 (bước con nhỏ hơn tốn *nhiều* thời gian hơn). Thay bằng thang **degrade**, mỗi bậc tự ghi `degraded=true` vào manifest và hiển thị trên UI:

| Bậc | Điều kiện | Hành động |
|---|---|---|
| 0 | $\mathrm{med}_5(t_{\text{wall}})\le t_{\text{budget}}$ | bình thường |
| 1 | $\mathrm{med}_5>t_{\text{budget}}$ hoặc một bước $>\kappa_{\text{spike}}t_{\text{budget}}$ | giảm nhịp ghi trường (300 s → 600 s) và tắt đầu ra tùy chọn |
| 2 | vẫn vượt sau 10 bước | giảm vùng vi mô (`micro_vehicle_cap`, [01 §3.5]); nâng ngưỡng gốc “bẩn” $\delta_c$ của ASG (ít cây đường đi hơn, §4.2) |
| 3 | vẫn vượt sau 10 bước | tạm dừng (`paused`) chờ người dùng quyết định; không tự đổi mô hình |
| 4 | RSS $>M_{\max}$ hoặc hết hạn mức đĩa | dừng sạch, giữ checkpoint, `E-SIM-007` |

**Ví dụ (C):** bước có thời gian tường $(5.2,\ 5.8,\ 6.4,\ 6.9,\ 7.3)$ s: trung vị 5 bước $=6.4>6.0$ ⇒ bậc 1; bước lớn nhất $7.3<18$ nên chưa kích hoạt ngưỡng đột biến. Mọi suy giảm làm **đổi kết quả** (vùng vi mô nhỏ hơn, nhịp ghi khác) nên run `degraded` **KHÔNG ĐƯỢC** dùng làm đối chứng với run không suy giảm trong so sánh can thiệp (§12.7) — hệ thống từ chối hoặc gắn cờ rõ.

### 13.4 Dung sai và tham số (DAT-PRM-13)

| Ký hiệu | Mặc định | Miền | Dùng cho | Nhãn / cơ sở |
|---|---|---|---|---|
| $\mathrm{tol}_{cons}$ | $10^{-9}$ (tương đối) | $10^{-12}$–$10^{-6}$ | INV-01, 08, 11, 12 | U; cơ sở C: sai số cộng float64 $\sim10^{-14}$ ở $N=10^{6}$ |
| $\varepsilon_\rho,\ \varepsilon_y$ | $10^{-9}$ | – | INV-06, 07 | U |
| $\mathrm{CFL}_{\max}$ (cứng / thiết kế) | $1.0\ /\ 0.9$ | $(0,1]$ | INV-02 | T (điều kiện CFL); 0.9 là U |
| $\mathrm{tol}_{neg}$ | $10^{-12}$ theo thang | – | INV-09 | U |
| $\varepsilon_c$ (HYD, TRF, PWR, POP, ghép) | $1.0,\ 1.5,\ 0.5,\ 1.0,\ 1.0\ \%$ | – | INV-03 | nguồn 6d18f793; phân chia nội bộ TRF (CTM 1.0 + ASG 0.5) là U |
| $\varepsilon_{tot}$ | $5.0\ \%$ (cộng tuyến tính, bảo thủ) | – | INV-03 | căn bình phương $\sqrt{5.5}=2.35\ \%$ (C, §2.5) |
| $\lambda_{\mathrm{ewma}},\ \vartheta_{\mathrm{drift}},\ W_{\mathrm{drift}}$ | $0.2,\ 0.5,\ 10$ | – | kích hoạt R2 | U |
| $\mathrm{RTF}_{\min},\ t_{\text{budget}}$ | $10,\ 6.0$ s | – | INV-05 | REQ-N-02; máy tham chiếu ASM-10 (U) |
| $\kappa_{\text{spike}},\ n_{\mathrm{med}}$ | $3,\ 5$ | – | INV-05 | U |
| $M_{\max}$ | 4 GiB / run | – | INV-05 | REQ-N-17 |

Mọi giá trị nhãn U được **đo và chốt ở P2** (TST-INV-01…14 chạy trên ca chuẩn và ghi biên độ thực của phần dư để chọn dung sai có hệ số an toàn); sau khi chốt, thay đổi dung sai là thay đổi **hợp đồng** (cần phiên bản CV mới, [12]).

### 13.5 Ma trận lỗi chèn: lỗi nào bị bất biến nào bắt

Mỗi hàng là một **ca đỏ bắt buộc** của TST-INV tương ứng (chèn lỗi vào một cài đặt đúng, kỳ vọng bất biến chỉ định đỏ và bất biến khác có thể vẫn xanh). Dấu “x” = đỏ; “–” = xanh (không bắt). Số liệu là kết quả **(C; `calc11_inv.py`)** trên ca đoàn xe 100 ô ($v_f=13.9$ m/s, $Q=2000$ PCU/h, $\rho_j=180$ PCU/km, 300 s) trừ khi ghi khác.

| Lỗi chèn | Mô tả và số đo | Bất biến **đỏ** | Bất biến **vẫn xanh** (không bắt được) |
|---|---|---|---|
| F1 — dòng thất thoát | bên nhận nhận ít hơn bên gửi mất 0.1 % mỗi giao diện: sau 60 bước dư tương đối $-4.09\cdot10^{-2}$ ($\gg10^{-9}$) | INV-01 | INV-02, INV-06, INV-07, INV-09 |
| F2 — cắt (clip) mật độ âm về 0 | $\Delta t=8$ s: $\rho_{\min}=0$ nhưng **khối lượng tăng 42.6 %** (dư $+0.4255$) | INV-01, INV-02 | INV-06, INV-09 (chính việc cắt làm chúng xanh ⇒ **cấm clip**) |
| F3 — vi phạm CFL | $\Delta t=8$ s (CFL $=1.112$): $\rho_{\min}=-1664.5$, $\rho_{\max}=211.7$; khối lượng vẫn đúng (dư $-7\cdot10^{-16}$) | INV-02, INV-06, INV-09 | **INV-01** |
| F4 — đơn vị sai nhưng “tự khớp” | $v_f=50$ km/h đọc là 50 m/s và $\Delta t=0.9\Delta x/v_f$ ⇒ CFL vẫn $0.90$; thời gian chạy thẳng 1 km là $20$ s thay vì $72$ s (sai 3.6 lần) | **chỉ INV-10** | INV-01, INV-02, INV-06, INV-07, INV-09 |
| F5 — NaN lan truyền | một ô chia cho 0 khi $N_i=0$ | INV-09 (nguyên nhân gốc), kéo theo INV-01, 02, 06, 07 | INV-10, INV-13, INV-14 |
| F6 — thứ tự duyệt phụ thuộc băm | duyệt tập (`set`) thay vì danh sách id đã sắp ⇒ hai lần chạy cùng seed cho kết quả khác | INV-13 | mọi INV-01…12 trên một lần chạy đơn |
| F7 — module ghi trường của module khác | `MOD-IMP` ghi `edge.status` thay vì để NET hợp nhất (§8.6) | INV-14 (E-SIM-010) | INV-01…09 |
| F8 — sự kiện “quá khứ” | module phát `sim_time` nhỏ hơn đồng hồ | INV-04 | INV-01…03 |
| F9 — rò thể tích nước | bước cập nhật quên cộng thể tích sang ô nhận | INV-08 | INV-01 (chỉ đếm xe) |
| F10 — đếm đôi hành khách | khách lên tàu mà không bị trừ khỏi sân ga | INV-11 | INV-01 |
| F11 — mất cầu OD | cắt tỉa tập đường đi làm $\sum_ph_p<d_w$ | INV-12 | INV-01 (CTM bảo toàn đúng lượng đã nhận) |

Số liệu F1–F4 là kết quả **(C; `calc11_inv.py`)** trên ca đoàn xe 100 ô ($v_f=13.9$ m/s, $Q=2000$ PCU/h, $\rho_j=180$ PCU/km, ô 100 m, 300 s); F5–F11 là đặc tả ca đỏ (mức độ phần dư do TST-INV tương ứng ghi nhận khi chạy). **Hệ quả thiết kế:** (1) INV-01 xanh không bảo đảm ổn định (F3); (2) INV-06 xanh không bảo đảm bảo toàn (F2); (3) INV-10 là lớp duy nhất bắt lỗi thứ nguyên “tự khớp” (F4); (4) F6 và F7 không lộ ở một lần chạy đơn — cần INV-13 và INV-14 chạy riêng; (5) vì vậy mỗi INV có **test riêng** (TST-INV-nn một-một), không gộp.

### 13.6 Hợp đồng báo cáo vi phạm

Khi từ chối một bước, `MOD-VAL` ghi `DAT-VAL-01` (vector $r_i$ của mọi INV) và phát `EVT-VAL-01` với các trường tối thiểu: mã INV, trường/ô/cạnh vi phạm (tối đa $K=20$ phần tử lớn nhất, tất định), module offender, phần dư tuyệt đối và chuẩn hóa, dung sai, chỉ số bước, mức rollback, phiên bản hợp đồng. Mọi rollback phát `EVT-RUN-08` (mức R1/R2, số lần tinh chỉnh còn lại). Lược đồ chi tiết của payload ở [10]; tên trường ở [08]. **Quy tắc minh bạch:** số lần rollback và phần dư lớn nhất (theo INV) của một run xuất hiện trong báo cáo và trong `manifest` (REQ-N-22, REQ-N-23); một run “hoàn thành” với nhiều rollback **không** được trình bày như run sạch.

### 13.7 Miền hợp lệ, hạn chế và móc kiểm thử

| Nội dung | Miền hợp lệ | Hạn chế chính | Kiểm thử |
|---|---|---|---|
| Bảo toàn (INV-01, 08, 11, 12) | float64, thứ tự cộng cố định | không bắt lỗi *đúng bảo toàn nhưng sai vật lý* (F3, F4) | TST-INV-01, 08, 11, 12 |
| Ổn định/biên (INV-02, 06, 07, 09) | tham số hiệu dụng của bước (sau IMP/NET) | CFL là điều kiện **cần**; đúng CFL chưa bảo đảm chính xác | TST-INV-02, 06, 07, 09 |
| Cận sai số (INV-03) | chế độ ngoại tuyến đầy đủ; trực tuyến chỉ TRF/ASG | HYD/POP không có proxy trực tuyến (§13.3.2); proxy ≠ cận | TST-INV-03, TST-CONV-02, TST-CONV-03 |
| Nhân quả (INV-04) | một worker đơn luồng (ADR-042) | không kiểm được nhân quả *vật lý* (§12.7) | TST-INV-04 |
| Ngân sách (INV-05) | máy tham chiếu ASM-10 (U) | thời gian tường phụ thuộc máy; run `degraded` đổi kết quả (§13.3.5) | TST-INV-05, TST-PERF-02, TST-PERF-03 |
| Đơn vị (INV-10) | nhãn đầy đủ ở mọi biên | lỗi đơn vị *bên trong* một hàm không có nhãn không bị bắt — phải có TST-UNIT-14 | TST-INV-10, TST-UNIT-14 |
| Tất định (INV-13) | cùng image và nền tảng ⇒ bit-đúng | khác nền tảng chỉ trong dung sai (U) | TST-INV-13, TST-DET-01…05 |
| Một chủ ghi (INV-14) | mọi trường có chủ trong [08] | trường mới thiếu trong sổ sở hữu ⇒ lỗi build (lint) | TST-INV-14 |


### 13.8 Bất biến đa ngành INV-15…20 (Sector Pack)

**Phạm vi.** Với mở rộng đa ngành (ADR-044…052), sổ bất biến là **INV-01…20**: §13.2 định nghĩa INV-01…14 và mục này định nghĩa **INV-15…20** theo cùng khuôn (phát biểu, nơi đánh giá, dung sai, mã khi đỏ, kiểm thử); nơi khác — kể cả bảng ma trận hợp lệ liên ngành [20 §11] — chỉ *dẫn chiếu* theo mã. Chủ sở hữu vẫn là `MOD-VAL` (pos 17): module ngành tự kiểm sau **mỗi lần cập nhật của chính nó**, `MOD-VAL` quét lại độc lập trên vùng staging. **Quyết định:** ADR-044 (khung Sector Pack), ADR-045 (slot thập phân), ADR-051 (nhịp chậm), ADR-052. **Tham số:** DAT-PRM-13 mở rộng ở §13.8.5. **Móc kiểm thử:** TST-INV-15…20 (một-một), TST-GOLD-05 (khung ba nút đa ngành), TST-GOLD-06 (chuỗi bão → điện → nước). Mọi kiến thức *mô hình* của từng ngành (thủy lực GGA, DIIM, SEIR…) ở [20]; ở đây chỉ có các điều kiện **cần** mà mọi cài đặt phải thỏa. Như INV-01…14, bất biến xanh **không** chứng minh mô hình đúng (§13.8.6).

#### 13.8.1 Lớp, nơi đánh giá và nhịp chậm

| Lớp | Gồm | Đánh giá ở đâu | Khi vi phạm |
|---|---|---|---|
| **D — miền** (tiếp §13.1) | INV-15 thủy lực · 16 tồn kho · 17 khoang và người · 18 mức dịch vụ và hư hại | module chủ ghi tự kiểm sau mỗi lần cập nhật của nó; `MOD-VAL` quét lại ở pos 17 | coi là vi phạm lớp G tương ứng (cột “Mã khi đỏ”) ⇒ từ chối bước, thang rollback §2.6 |
| **S — hệ thống** (tiếp §13.1) | INV-19 giới hạn bất khả vận hành và ổn định IO · 20 không chu trình cùng bước | **tĩnh** khi nạp cấu hình/kịch bản và mỗi lần ma trận hoặc đồ thị phụ thuộc đổi; lúc chạy chỉ kiểm nhãn trễ ở mỗi lần đọc chéo module | **không khởi động run** (lỗi hợp đồng như INV-10, INV-14); sự kiện kịch bản làm đổi ma trận hoặc đồ thị giữa run bị từ chối nguyên tử |

```text
 Bổ sung cho sơ đồ §13.1 (cùng STAGE sau pos 16; ACCEPT ⇔ mọi r_i ≤ 1 ∧ không fatal)
   ├─ quét vector:   INV-15 (a,b) · INV-16 · INV-17 · INV-18                 → r_i = |residual_i| / (tol_i · max(1, scale_i))
   ├─ nhãn:          INV-20 (mọi đọc chéo module: slot nhỏ hơn hoặc lag=1)   → fatal nếu sai
   └─ tĩnh (nạp):    INV-19 (ρ(A*) ≤ ρ_max) · INV-20 (đồ thị G0)             → không khởi động run nếu sai
```

**Nhịp chậm (ADR-051).** Module chạy theo bội của $\Delta\tau$ (`MOD-WTR` 300 s và khi có sự kiện, `MOD-EMG` 300 s, `MOD-HLT` 900 s, `MOD-ECO` và `MOD-SUP` 3600 s) chỉ có phần dư mới ở những bước đồng bộ mà nó **thực sự cập nhật**; giữa hai lần cập nhật trường được giữ nguyên nên phần dư bằng 0 theo cấu trúc và **không** được tính là “xanh”. Trong mọi công thức bên dưới, chỉ số $k\to k+1$ là **lần cập nhật của module chủ**, và $\Delta\tau_m$ là khoảng thời gian từ lần cập nhật trước của chính module đó (không dùng $\Delta\tau=60$ s cho module 3600 s).

#### 13.8.2 Bảng định nghĩa INV-15…20

Mã lỗi dùng lại E-VAL-001/002 và E-SIM-010 như INV-01…14; ánh xạ sang các họ mã theo ngành (`E-SPF-*`, `E-WTR-*`, …) chốt ở [03].

| ID | Phát biểu (toán học) | Đánh giá | Dung sai (DAT-PRM-13) | Mã khi đỏ | Kiểm thử |
|---|---|---|---|---|---|
| INV-15 | **Liên tục thủy lực và nhất quán cột áp** (`MOD-WTR`, [20 §4]). (a) Với mọi nút $v$ không cố định cột áp: $\sum_{a\in\delta^-(v)}Q_a-\sum_{a\in\delta^+(v)}Q_a=q^{\mathrm{act}}_v+\dot V_v$, trong đó nhu cầu thực $q^{\mathrm{act}}_v=q^{\mathrm{req}}_v\,\xi(p_v)$, $\xi\in[0,1]$ (nhu cầu phụ thuộc áp), và $\dot V_v=A_v\,(h^{k+1}_v-h^{k}_v)/\Delta\tau_{\mathrm{wtr}}$ nếu $v$ là bể chứa (0 nếu không); $\delta^{\pm}$ như INV-12. (b) Với mọi cạnh $a=(i,j)$: $\lvert H_i-H_j-h_a(Q_a)\rvert\le\mathrm{tol}_H$, $h_a$ là tổn thất cột áp (ống, van) hoặc **âm** của tăng cột áp (bơm), do bản cài đặt **độc lập** của `MOD-VAL` tính (cùng công thức, không gọi hàm của `MOD-WTR`) | sau mỗi lần giải thủy lực hội tụ (pos 5.3) và quét lại ở pos 17 | $\mathrm{tol}_{hyd}=10^{-6}$ tương đối theo $\max(1,\sum q^{\mathrm{req}})$; $\mathrm{tol}_H=10^{-4}$ m (U) | (a) E-VAL-001; (b) E-VAL-002 | TST-INV-15 |
| INV-16 | **Bảo toàn tồn kho** (bể chứa, nhiên liệu, hàng thiết yếu; [20 §4], [20 §8]): với mỗi kho $s$, $\lvert S^{k+1}_s-S^{k}_s-\Delta\tau_s\,(F^{\mathrm{in}}_s-F^{\mathrm{out}}_s-L_s)\rvert\le\mathrm{tol}_{stock}\max(1,S^{\max}_s)$ và $0\le S^{k}_s\le S^{\max}_s$. **Không tạo hàng:** chuyển giữa các kho là cặp ghi nợ–ghi có bằng nhau; thất thoát khai báo $L_s\ge0$ (rò rỉ, hư hỏng) là đường ra duy nhất ngoài tiêu thụ và biên | tại module chủ kho khi tới hạn cập nhật; pos 17 | $\mathrm{tol}_{stock}=10^{-9}$ (U; sổ sách thuần, không có vòng lặp giải) | E-VAL-001 (cân bằng); E-VAL-002 (biên) | TST-INV-16 |
| INV-17 | **Bảo toàn khoang và người** (dịch, sơ tán, thương vong, dân số; [20 §6], [20 §9]). (a) Với mọi ô/quận $p$ và mô hình khoang $m$: $\sum_cN^m_{p,c}(k)=N_p(k)$, $c$ chạy trên **mọi** khoang kể cả khoang hấp thụ (hồi phục, tử vong, an toàn). (b) Toàn hệ: $\sum_{p,c}\big[N^m_{p,c}(k+1)-N^m_{p,c}(k)\big]=\Delta\tau_m\,(B^m+M^m)$ với sinh $B^m$ (mặc định 0) và di cư ròng qua biên hệ $M^m$ là **nguồn khai báo**; chuyển giữa ô hoặc khoang là cặp ghi nợ–ghi có. (c) Sơ tán: $N_{\mathrm{origin}}+N_{\mathrm{transit}}+N_{\mathrm{shelter}}+N_{\mathrm{safe}}=N_{\mathrm{ordered}}$, người đang đi trên cạnh tính vào $N_{\mathrm{transit}}$, $N_{\mathrm{ordered}}$ chỉ tăng bởi lệnh sơ tán mới. Đếm bằng **số thực**, **cấm** làm tròn thành số nguyên trong lõi | `MOD-HLT`, `MOD-EMG`, `MOD-POP` khi cập nhật; pos 17 | $\mathrm{tol}_{cons}$ (§13.4) | E-VAL-001 | TST-INV-17 |
| INV-18 | **Giới hạn mức dịch vụ và hư hại đơn điệu:** $\varphi_v(k)\in[0,1]$ với mọi nút dịch vụ $v$; trạng thái hư hại $d_a(k+1)\ge d_a(k)$ **trừ khi** có sự kiện sửa chữa tường minh (hoàn tất hạng mục, ghi nhật ký) áp dụng cho tài sản $a$ ở bước $k$; cờ hoạt động $f_a(k)=F\big(d_a(k)\big)$ là hàm **chỉ** của $d_a$. **Không cắt** (clip) $\varphi$ hay $d_a$ để che (như INV-09) | `MOD-VUL` (pos 4.5; [20 §3]) và module sở hữu $\varphi$; pos 17 | biên $\varphi$: $\epsilon_\varphi=10^{-12}$; đơn điệu: không dung sai (logic) | E-VAL-002 | TST-INV-18 |
| INV-19 | **Giới hạn bất khả vận hành và ổn định IO** (`MOD-ECO`, DIIM, [20 §7]): $0\le q_s(k)\le1$ với mọi ngành $s$; $A^\ast\ge0$ có bán kính phổ $\rho(A^\ast)<1$ (điều kiện **cần** để $(I-A^\ast)^{-1}=\sum_{j\ge0}(A^\ast)^j$ tồn tại và không âm); thiết kế $\rho(A^\ast)\le\rho_{\max}$, tính bằng giá trị riêng ($O(n^3)$, $n\le64$ ngành, U) | tĩnh: khi nạp và mỗi lần $A^\ast$ được ước lượng lại hoặc kịch bản đổi nó; biên $q$: mỗi lần cập nhật ECO | $\rho_{\max}=0.95$ (U); $\epsilon_q=10^{-12}$ | nạp: E-SIM-010 (không khởi động); chạy: E-VAL-002 | TST-INV-19, TST-GOLD-05 |
| INV-20 | **Không chu trình phụ thuộc trong cùng bước:** gọi $G_0=(\mathcal M,E_0)$ là đồ thị phụ thuộc đọc **cùng bước** giữa các **module** (chiếu từ đồ thị phụ thuộc tài sản/dịch vụ của [20 §1]; $u\to v\in E_0$: module $v$ đọc giá trị staged của $u$ ở bước này; phụ thuộc bên trong một module do chính module giải). Khi đó (i) mọi cạnh của $E_0$ thỏa $\mathrm{slot}(u)<\mathrm{slot}(v)$, hệ quả $G_0$ là DAG; (ii) mọi phụ thuộc có $\mathrm{slot}(u)\ge\mathrm{slot}(v)$ **phải** khai báo `lag=1` và đọc trạng thái đã commit của bước $k-1$ (ADR-041); (iii) chu trình chỉ được tạo qua cạnh `lag=1` | tĩnh khi nạp đồ thị phụ thuộc; lúc chạy: kiểm nhãn trễ ở mỗi lần đọc chéo module | không dung sai (logic) | E-SIM-010 (không khởi động) | TST-INV-20, TST-GOLD-05 |

**INV-20 và INV-04.** INV-04(iii–iv) cấm đọc staged từ module có vị trí không nhỏ hơn và buộc phản hồi ngược trễ đúng một bước — thứ tự **module** là cố định (20 slot gốc và các slot thập phân của ADR-045). INV-20 bảo vệ lớp **cấu hình**: đồ thị phụ thuộc giữa các dịch vụ được nạp từ dữ liệu và kịch bản (cạnh vật lý, mạng, địa lý, logic; ADR-044) nên một tệp kịch bản có thể tạo chu trình dù thứ tự module không đổi (ví dụ trạm gốc viễn thông cần điện và hệ điều khiển giám sát của lưới điện cần viễn thông). Khi vi phạm, thông báo liệt kê các thành phần liên thông mạnh (SCC) và các cạnh ngược slot.

#### 13.8.3 Ví dụ kiểm (C; `calc17_inv_sector.py`)

**INV-19.** Ba ngành; $\rho$ và độ khuếch đại $\lVert(I-A^\ast)^{-1}\rVert_\infty$ (tổng hàng lớn nhất):

| Ma trận $A^\ast$ | $\rho(A^\ast)$ | $\lVert(I-A^\ast)^{-1}\rVert_\infty$ | $1/(1-\lVert A^\ast\rVert_\infty)$ | Kết luận |
|---|---|---|---|---|
| ví dụ §15.7 $\begin{psmallmatrix}0&.2&.1\\.3&0&.2\\.1&.1&0\end{psmallmatrix}$ | 0.33318 | 1.7054 | 2.0000 | xanh (cận đúng: $1.7054\le2.0000$) |
| cùng ma trận nhân hệ số để $\rho=0.95$ | 0.95000 | 25.943 | – ($\lVert A^\ast\rVert_\infty>1$) | ranh giới thiết kế; khuếch đại $\ge1/(1-\rho)=20.001$ |
| $\begin{psmallmatrix}0&.6&.5\\.7&0&.4\\.6&.5&0\end{psmallmatrix}$ (tổng hàng 1.1) | 1.10000 | không có nghịch đảo không âm | – | **đỏ** |
| mọi phần tử ngoài đường chéo bằng 0.5 | 1.00000 | – | – | **đỏ** (biên) |

Với $A^\ast\ge0$ và $\rho<1$, bán kính phổ của $(I-A^\ast)^{-1}$ bằng $1/(1-\rho)$ nên **mọi** chuẩn cảm sinh của nó $\ge1/(1-\rho)$ (T; Perron–Frobenius): khuếch đại tăng không giới hạn khi $\rho\to1$, nên sai số nhỏ khi ước lượng $A^\ast$ gần $\rho=1$ có thể đảo kết luận — lý do có biên thiết kế $\rho_{\max}<1$.

**INV-20.** Bốn module theo slot: `PWR` (5), `WTR` (5.3), `TEL` (5.6), `HLT` (14.3); cạnh cùng bước: PWR→WTR, PWR→TEL, TEL→PWR, WTR→HLT, PWR→HLT, TEL→HLT.

| Trường hợp | Kết quả sắp xếp topo (Kahn) | Cạnh ngược slot | Kết luận |
|---|---|---|---|
| mọi cạnh cùng bước, không nhãn trễ | không nút nào có bậc vào 0; còn dư PWR, WTR, TEL, HLT | (TEL, PWR) | **đỏ** (chu trình PWR↔TEL) |
| TEL→PWR đánh dấu `lag=1` | thứ tự PWR, WTR, TEL, HLT (trùng thứ tự slot); không còn dư | không còn | xanh |

#### 13.8.4 Quy kết module và tinh chỉnh R1 (bổ sung §13.3.4)

| Bất biến | Offender | Tinh chỉnh ở R1 (mỗi lần) |
|---|---|---|
| liên tục thủy lực và cột áp (INV-15) | `MOD-WTR` | giải lại với dung sai hội tụ $\times0.1$ và chia đôi bước cập nhật bể; vẫn đỏ sau 3 lần ⇒ lỗi logic (R2 rồi `E-SIM-003`) |
| bảo toàn tồn kho (INV-16) | module chủ kho (`MOD-WTR`: bể chứa; `MOD-SUP`: hàng thiết yếu, nhiên liệu) | **không tinh chỉnh được** (sổ sách sai là lỗi logic) |
| bảo toàn khoang và người (INV-17) | `MOD-HLT`, `MOD-EMG` hoặc `MOD-POP` (phần dư lớn nhất; hòa ⇒ slot nhỏ nhất) | **không tinh chỉnh được** |
| mức dịch vụ và hư hại (INV-18) | `MOD-VUL` (hư hại, cờ); module sở hữu $\varphi$ (biên) | **không tinh chỉnh được**; cấm cắt để che |
| ổn định IO và không chu trình (INV-19, INV-20) | bộ nạp cấu hình và kịch bản (không phải bước thời gian) | không có rollback: run không khởi động, thông báo nêu cạnh hoặc hệ số vi phạm |

#### 13.8.5 Dung sai bổ sung (mở rộng DAT-PRM-13)

Phần dư chuẩn hóa $r$ và điều kiện đỏ $r>1$ như §13.1; không tạo bảng DAT-PRM mới.

| Ký hiệu | Mặc định | Miền | Dùng cho | Nhãn / cơ sở |
|---|---|---|---|---|
| $\mathrm{tol}_{hyd}$ | $10^{-6}$ (tương đối) | $10^{-9}$–$10^{-3}$ | INV-15(a) | U |
| $\mathrm{tol}_H$ | $10^{-4}$ m | $10^{-6}$–$10^{-2}$ m | INV-15(b) | U |
| $\mathrm{tol}_{stock}$ | $10^{-9}$ (tương đối theo $\max(1,S^{\max})$) | $10^{-12}$–$10^{-6}$ | INV-16 | U; cùng bậc $\mathrm{tol}_{cons}$ |
| $\mathrm{tol}_{cons}$ (dùng lại) | $10^{-9}$ | – | INV-17 | §13.4 |
| $\epsilon_\varphi,\ \epsilon_q$ | $10^{-12}$ | – | biên INV-18, INV-19 | U; sai số làm tròn float64 như $\mathrm{tol}_{neg}$ |
| $\rho_{\max}$ | 0.95 | $(0,1)$ | INV-19 | U (chính sách: lề an toàn trước $\rho=1$); $\rho<1$ là điều kiện cần toán học (T) |

Mọi giá trị nhãn U được **đo và chốt ở pha của module chủ** (INV-15, 18, 20: P11; INV-16: P11 cho bể chứa, P12 cho hàng hóa; INV-17, 19: P12) bằng TST-INV-15…20 chạy trên ca chuẩn, như §13.4; sau khi chốt, đổi dung sai là đổi **hợp đồng**.

#### 13.8.6 Ma trận lỗi chèn (tiếp §13.5)

Mỗi hàng là một **ca đỏ bắt buộc** của TST-INV tương ứng. Số liệu F12–F16 là kết quả **(C; `calc18_inv_sector_faults.py`)** trên ca nhỏ ghi trong cột mô tả; F17 theo §13.8.3; tham số đường fragility ở F15 là minh họa (U), không phải hiệu chỉnh.

| Lỗi chèn | Mô tả và số đo | Bất biến **đỏ** | Bất biến **vẫn xanh** (không bắt được) |
|---|---|---|---|
| F12 — bể rò | bể $A_s=200$ m², $S_{\max}=1200$ m³, chu kỳ 300 s; dòng rò $L=0.002$ m³/s không bị trừ khỏi $S_s$: mỗi lần cập nhật dư $0.600$ m³ $=5.0\cdot10^{-4}$ tương đối ($r=5\cdot10^{5}$); sau 24 h (288 lần) có 172.8 m³ nước “ma” $=14.4\ \%$ $S_{\max}$ | INV-16 | INV-15(a) (liên tục chỉ ràng buộc dòng tại thời điểm giải), INV-17 |
| F13 — bơm đảo dấu | chuỗi hồ (20 m) → bơm $H_p=40-3000\,Q^2$ → ống (800 m, 0.30 m, $C_{HW}=130$) → nút nhu cầu 0.080 m³/s (cao độ 10 m, cửa sổ áp 0–15 m): nghiệm đúng $Q=0.080$, $H_2=37.40$ m; bơm bị cộng như tổn thất cho nghiệm $Q=0$ (áp $-30$ m ⇒ $\xi=0$): **mất nước hoàn toàn trong im lặng**, liên tục thỏa chính xác ($Q=q^{\mathrm{act}}=0$) nhưng sai cột áp ở cạnh bơm $=2H_p(0)=80.0$ m $\gg\mathrm{tol}_H$ | INV-15(b) | INV-15(a), INV-16, INV-18 |
| F14 — đếm đôi người sơ tán | 1 500 người đến nơi trú nhưng không bị trừ khỏi $N_{\mathrm{transit}}$: tổng $11\,500$ so với $N_{\mathrm{ordered}}=10\,000$ (dư $15\ \%$, $r=1.5\cdot10^{8}$) | INV-17(c) | INV-01, INV-11 (hai bất biến đó chỉ đếm xe và hành khách metro) |
| F15 — hư hại tự lành | $d$ tính lại từ cường độ tức thời thay vì cực đại tích lũy; fragility lognormal $\theta=35$ m/s, $\beta=0.30$; gió 20, 30, 40, 30, 20 m/s cho $d=0.031,\ 0.304,\ 0.672,\ 0.304,\ 0.031$ (đúng: $0.031,\ 0.304,\ 0.672,\ 0.672,\ 0.672$): $d$ giảm $0.368$ ở mẫu thứ 4 | INV-18 | INV-09, INV-17 |
| F16 — sai thang $A^\ast$ | hệ số nhập bằng phần trăm nhưng đọc như phân số: $\rho(100A^\ast)=33.318\gg\rho_{\max}$ (ma trận §15.7, $\rho=0.33318$); run không khởi động | INV-19 (và INV-10 nếu nhãn “%” khác “1”) | INV-18 |
| F17 — thiếu nhãn trễ | cạnh TEL→PWR (slot 5.6 → 5) không mang `lag=1`: Kahn không tìm được thứ tự (4 module dư), đúng một cạnh ngược slot | INV-20 (tại nạp; run không khởi động) | INV-04 (thứ tự module vẫn đúng) |

**Hệ quả thiết kế.** (1) INV-15(a) xanh không bảo đảm vật lý đúng: F13 chỉ bị nhánh (b) bắt, nên `MOD-VAL` phải giữ bản cài đặt $h_a$ độc lập. (2) INV-16 và INV-17 là bất biến *sổ sách*: bắt dòng bị bỏ sót hoặc đếm đôi, không bắt kho khai báo sai nguồn. (3) INV-18 cấm cắt như INV-09: nếu chỉ kẹp $d$ vào $[0,1]$, F15 vẫn xanh ở INV-09; chính phép so $d_a(k+1)$ với $d_a(k)$ mới bắt được. (4) INV-19 và INV-20 là bất biến **tĩnh**: lỗi cấu hình phải bị bắt trước khi chạy (fail fast), không nhờ rollback.

#### 13.8.7 Miền hợp lệ, hạn chế và móc kiểm thử (§13.8)

| Nội dung | Miền hợp lệ | Hạn chế chính | Kiểm thử |
|---|---|---|---|
| Thủy lực (INV-15) | mạng một cấp áp, giải GGA hội tụ, nhu cầu theo áp | chỉ nút và cạnh đã mô hình hóa; đúng liên tục không bảo đảm đúng vật lý (F13); cần $h_a$ độc lập ở `MOD-VAL` | TST-INV-15, TST-GOLD-06 |
| Tồn kho (INV-16) | kho khai báo đủ nguồn, đích, thất thoát | thất thoát ngoài khai báo là lỗi dữ liệu, không phải lỗi bất biến | TST-INV-16 |
| Khoang và người (INV-17) | đếm bằng số thực theo khoang, không làm tròn | không kiểm tính hợp lý của tốc độ lây hay hành vi (§15.8, [20 §6]) | TST-INV-17 |
| Mức dịch vụ và hư hại (INV-18) | $\varphi\in[0,1]$, sửa chữa là sự kiện tường minh | không kiểm *độ lớn* hư hại (đường fragility, [20 §3]) | TST-INV-18 |
| Ổn định IO (INV-19) | $A^\ast\ge0$, vài chục ngành trở xuống | $\rho$ nhỏ không bảo đảm $A^\ast$ đúng; $\rho_{\max}$ là chính sách (U) | TST-INV-19, TST-GOLD-05 |
| Không chu trình (INV-20) | đồ thị phụ thuộc đã khai báo | chỉ bắt chu trình **khai báo**; phụ thuộc bị bỏ sót không bị bắt | TST-INV-20, TST-GOLD-05 |


---

## 14. Toán học của AI: Cortex đa ngành, ô thần kinh điều biến, tin cậy và conformal (MOD-CORTEX; P7, mở rộng P13)

**Phạm vi.** `MOD-CORTEX` (svc-cortex, từ P7) là bộ điều khiển **đề xuất**: không ghi World State, không bỏ qua shield, chỉ chạy khi `autonomy ≠ off` ([01 §10.2]). `MOD-LLM` nằm ngoài vòng điều khiển nên không có toán ở đây. Mục này là **nơi duy nhất** đặt công thức cho: bài toán quyết định có ràng buộc (§14.1), mã hóa trạng thái dị thể (§14.2), baseline bandit (§14.3), RL có ràng buộc (§14.4), shield và fallback (§14.5), ô thần kinh điều biến — *giả thuyết* (§14.6), giao thức ablation (§14.7), dự báo conformal (§14.8), điểm tin cậy–OOD–đổi chế độ (§14.9), mô hình thay thế học được (§14.10), phối hợp đa ngành (§14.11). **Yêu cầu:** REQ-F-33, REQ-F-34, REQ-F-36, REQ-N-21, REQ-N-23. **Quyết định:** ADR-020, ADR-021, ADR-022, ADR-024, ADR-040, ADR-049, ADR-052. **Giao diện:** API-CRT-01; EVT-CRT-01, EVT-CRT-02, EVT-CRT-03, EVT-INT-02, EVT-VAL-02. **Dữ liệu:** DAT-VAL-02 (thành phần và điểm tin cậy). Ngưỡng tin cậy, phát hiện và conformal nằm ở `DAT-PRM-16` (định nghĩa ở [08]; **không** phải `DAT-PRM-14`, vốn là bảng σ theo lớp nguồn [01 §6]); siêu tham số mô hình học được nằm trong *model manifest* (`manifests/models/*.json`, SHA-256, [01 §6]), không phải DAT-PRM. **Móc kiểm thử:** TST-UNIT-15, TST-AI-01…03, TST-AI-07…09, TST-VAL-07 (§14.12).

**Ba nguyên tắc đọc.** (i) **An toàn cứng đến từ shield tất định, không đến từ việc học**: ràng buộc kỳ vọng của CMDP (§14.4) chỉ là tín hiệu học, không phải bảo đảm. (ii) **Cái “mới” phải thắng cái cũ**: ô thần kinh điều biến chỉ được giữ nếu qua ablation có khoảng tin cậy (§14.7); nếu không thì gỡ (ADR-022). (iii) **Mọi số trong ví dụ là đầu ra script** `calc12_ai_math.py` (nhãn **C**); công thức giáo trình/bài báo kinh điển nhãn **T**; lựa chọn tham số chưa đo nhãn **U**.

### 14.1 Cortex như bài toán quyết định có ràng buộc (đa ngành)

#### 14.1.1 Phát biểu

Sau mỗi lần commit (slot 18), `svc-sim` gọi API-CRT-01 với quan sát tóm tắt $o_k=\Phi(\mathcal S_k)$ (≤ 64 KB, §14.2). Cortex trả **đề xuất** $a_k$; đề xuất vào hàng đợi `MOD-INT` và, nếu qua shield, được áp dụng ở slot 1 của bước $k+1$ (ADR-041: trễ đúng một bước). Bài toán là một **CMDP** (T: Altman 1999) thời gian rời rạc, hữu hạn bước:

$$\max_{\pi}\ J_r(\pi)=\mathbb E_\pi\Big[\sum_{k=0}^{K-1}\gamma^{k}\,r(o_k,a_k)\Big]\quad\text{s.t.}\quad J_{c_j}(\pi)=\mathbb E_\pi\Big[\sum_{k=0}^{K-1}\gamma^{k}\,c_j(o_k,a_k)\Big]\le d_j\ \ (j=1,\dots,J),\qquad a_k\in\mathcal A_{\text{safe}}(o_k).$$

| Ký hiệu | Ý nghĩa | Mục |
|---|---|---|
| $K,\ \gamma$ | số bước quyết định của một kịch bản; $\gamma\in(0,1]$, mặc định $1$ (**U**) | – |
| $o_k$ | quan sát tóm tắt: đồ thị dị thể $\mathcal G_k$ + vector toàn cục | §14.2 |
| $a_k=(\kappa,\vartheta)$ | loại đòn bẩy $\kappa$ và tham số $\vartheta$ (bị chặn) | §14.1.3 |
| $r$ | phần thưởng đa ngành $-\sum_sw_s\,\Delta J_s/J_s^{\mathrm{ref}}$ | §14.1.2 |
| $c_j,\ d_j$ | chi phí phụ và ngân sách kỳ vọng (ngân sách can thiệp, số lần đổi kế hoạch, sàn dịch vụ *mềm*) | §14.1.2 |
| $\mathcal A_{\text{safe}}(o)$ | tập an toàn do shield định nghĩa | §14.5 |

#### 14.1.2 Phần thưởng đa ngành và giới hạn của scalarization

$$r_k=-\sum_{s\in\mathcal S}w_s\,\frac{\Delta J_s(k)}{J_s^{\mathrm{ref}}},\qquad w_s\ge0,\ \ \sum_sw_s=1,$$

với $\Delta J_s(k)$ là gia số chi phí ngành $s$ trong bước $k$, $J_s^{\mathrm{ref}}$ là thang tham chiếu lấy từ **run cơ sở cùng kịch bản** (để các số hạng vô thứ nguyên, INV-10).

| Ngành $s$ | Chi phí $J_s$ (KPI nguồn) | Gói · phase |
|---|---|---|
| Giao thông | tổng trễ, VHT (KPI-01, KPI-05) | MOD-TRF · P2 |
| Ngập | chiều dài đường ngập (KPI-07) | MOD-HYD · P3 |
| Metro | hành khách bị trễ/quá tải sân ga (KPI-14) | MOD-MTR · P6 |
| Điện | khách-phút bị gián đoạn (KPI-17) | MOD-PWR · P10–P11 |
| Nước · viễn thông | dân-giờ không có dịch vụ (KPI-19) | MOD-WTR, MOD-TEL · P11 |
| Y tế · cứu hộ | đỉnh chiếm dụng giường (KPI-21), độ phủ đáp ứng (KPI-20), tiếp cận bệnh viện (KPI-09), thời gian giải tỏa sơ tán (KPI-23) | MOD-HLT, MOD-EMG · P12 |
| Hàng thiết yếu | số ngày dự trữ tối thiểu (KPI-22) | MOD-SUP · P12 |
| Kinh tế | tổn thất kinh tế (KPI-18) | MOD-ECO · P12 |
| Tổng hợp | quy mô cascade và $R_c(t)$ (KPI-24), chỉ số phục hồi tổng hợp (KPI-25) | P13 |

Hệ số $w_s$ là **tham số chính sách** do ROLE-PLANNER đặt, không phải đạo đức cố định trong mã (ADR-049); báo cáo luôn kèm **vector thành phần** chứ không chỉ vô hướng. Scalarization tuyến tính chỉ tìm được điểm Pareto *được hỗ trợ* (phần lồi); mặt Pareto không lồi cần ε-constraint (§11.5) — khi đó mục tiêu cứng chuyển thành $c_j,d_j$ (T).

#### 14.1.3 Không gian hành động đa ngành

Danh mục thực tế là API-INT-01 (nguồn duy nhất). Bảng dưới chỉ minh họa **loại** đòn bẩy và ràng buộc điển hình; đòn bẩy của gói ngành chỉ xuất hiện khi gói tương ứng được bật (mask, bên dưới).

| Ngành | Đòn bẩy $\kappa$ (ví dụ) | Tham số $\vartheta$ | Ràng buộc điển hình | Gói |
|---|---|---|---|---|
| Đèn tín hiệu | đổi kế hoạch (cố định ↔ max-pressure), lệch pha | mã kế hoạch, thời lượng | cooldown ≥ vài chu kỳ | MOD-SIG |
| Mạng đường | đóng/mở đoạn, đảo chiều làn, hạn chế loại xe | tập cạnh, thời gian | không đóng cạnh duy nhất tới bệnh viện | MOD-NET |
| Metro/bus | đổi giãn cách, thêm chuyến | tuyến, Δ giãn cách | giãn cách tối thiểu | MOD-MTR |
| Thoát nước | xả trước cơn bão, điều bơm | mã bơm, lưu lượng | công suất bơm, nguồn điện (phụ thuộc PWR) | MOD-HYD |
| Điện | cắt tải luân phiên theo ưu tiên, gọi phản hồi phụ tải, cấu hình lại đảo, điều đội sửa chữa | mã feeder, mức cắt | tầng ưu tiên (ADR-049), sàn phụ tải trọng yếu | MOD-PWR |
| Nước | lịch bơm, đóng van, nạp bể trước, giảm áp có kiểm soát | mã bơm/van/bể | áp lực tối thiểu $P_{\min}$ | MOD-WTR |
| Viễn thông | ưu tiên truy cập khẩn cấp, triển khai trạm lưu động | mã trạm | – | MOD-TEL |
| Y tế · cứu hộ | mở giường dự phòng, chuyển hướng cấp cứu, đặt lại vị trí xe, lệnh sơ tán, mở nơi trú ẩn | mã bệnh viện/vùng/tuyến | thời gian báo trước tối thiểu, sức chứa | MOD-HLT, MOD-EMG |
| Hàng thiết yếu | xả kho, kích hoạt hạn mức mua, tuyến tiếp tế | loại hàng, hạn mức | cần ROLE-PLANNER (ADR-049) | MOD-SUP |
| Kinh tế · thông tin | hỗ trợ có mục tiêu (hạch toán chi phí), khuyến nghị làm việc từ xa, phát cảnh báo công cộng | ngành, tỉ lệ, kênh, vùng | ngân sách, giới hạn tần suất cảnh báo | MOD-ECO, MOD-POP |

**Tham số hóa.** $a=(\kappa,\vartheta)$ với $\kappa$ thuộc tập hữu hạn $\mathcal K$ (phân loại) và $\vartheta\in\Theta_\kappa$ (hộp bị chặn). Ở MVP, $\vartheta$ được **rời rạc hóa thành thực đơn** (≤ 64 mục, **U**) để mỗi mục là một cánh tay bandit (§14.3); giai đoạn C dùng hành động tham số hóa (T: Masson et al. 2016). **Mặt nạ** $m_\kappa(o)\in\{0,1\}$ tắt đòn bẩy không áp dụng được (gói chưa bật, đang cooldown, hết số lượng đồng thời): logit của $\kappa$ bị đặt $-\infty$ trước softmax (T). Mặt nạ chỉ xử lý **khả dụng tĩnh**; an toàn động là việc của shield (§14.5).

#### 14.1.4 Nhịp quyết định, trễ và ranh giới “không thăm dò trên thành phố thật”

| Đại lượng | Giá trị khởi điểm | Ý nghĩa | Nhãn |
|---|---|---|---|
| $\Delta\tau_{\mathrm{dec}}=n_{\mathrm{dec}}\,\Delta\tau$ | $n_{\mathrm{dec}}=5$ (5 phút) | khoảng cách hai lần gọi; đòn bẩy của ngành chậm (HLT 900 s, ECO/SUP 3600 s — ADR-051) có thể dùng $n_{\mathrm{dec}}$ lớn hơn | **U** |
| trễ áp dụng | đúng 1 bước đồng bộ | đề xuất slot 18 bước $k$ → slot 1 bước $k+1$ | ADR-041 |
| thời hạn gọi | 2 s | quá hạn ⇒ fallback (§14.5) | **U** (BM-SIM-02) |
| tầm nhìn tín dụng $H$ | 30–120 phút mô phỏng | đủ để hiệu ứng đòn bẩy hiện ra | **U** |

**Quy tắc.** Mọi **thăm dò** (cận UCB, lấy mẫu Thompson, ε-ngẫu nhiên, vi phạm ràng buộc khi học) chỉ xảy ra trong **nhánh mô phỏng** (REQ-F-22). Đầu ra hướng người dùng là *tư vấn* — không tác động tài sản thật, không quyết định tự động (NB-02, NB-15, NB-20). “auto-with-shield” nghĩa là tự áp dụng **trong run mô phỏng**.

### 14.2 Mã hóa trạng thái dị thể và truyền thông điệp (ADR-052)

#### 14.2.1 Đồ thị tóm tắt

Cortex **không** nhận toàn bộ mạng (hàng chục nghìn cạnh) mà nhận đồ thị tóm tắt $\mathcal G_k=(\mathcal V,\mathcal E,\tau_V,\tau_E)$ cỡ vài trăm nút (≤ 64 KB), kiểu nút $\tau_V$ = ngành, kiểu cạnh $\tau_E$ = quan hệ. Đặc trưng nút được **chuẩn hóa theo thang tham chiếu có nhãn đơn vị** (INV-10); thang nằm trong model manifest.

| Kiểu nút | Thực thể (gói) | Đặc trưng (ví dụ) |
|---|---|---|
| `road` | cụm đoạn đường/nút (TRF) | mật độ/sức chứa, hàng đợi/độ dài ô, $\phi_q,\phi_v$ (IMP) |
| `hydro` | cụm ô thủy văn (HYD) | độ sâu, kho chứa/sức chứa, mưa hiệu dụng, bơm đang chạy |
| `power` | trạm, feeder, đảo điện (PWR) | tải/định mức, SoC, $\phi_{pwr}$, mức cắt tải |
| `water` | trạm bơm, bể, nút áp lực (WTR) | áp lực/áp yêu cầu, mức bể, $\phi_{wtr}$ |
| `tele` | trạm gốc, trung tâm (TEL) | $\phi_{tel}$, pin còn lại, xác suất nghẽn |
| `health` | bệnh viện (HLT) | chiếm dụng giường/ICU, $\phi$ của dịch vụ phụ thuộc |
| `emerg` | trạm cứu hỏa, xe cấp cứu, nơi trú ẩn (EMG) | khả dụng, thời gian đáp ứng, chiếm dụng |
| `supply` | chợ, kho, trạm xăng (SUP) | số ngày dự trữ, chỉ số giá |
| `zone` | vùng phân tích TAZ (POP, ECO, DEM) | dân số hiện diện, thông tin đã biết $I_c$, bất khả dụng $q_s$ (ECO) |
| `global` | một nút toàn cục | giờ trong ngày, lớp kịch bản, mức cảnh báo hiểm họa (HAZ), điểm tin cậy $T_k$ |

Quan hệ $r\in\mathcal R$ ($\lvert\mathcal R\rvert\le8$, **U**) khớp phân loại phụ thuộc của ADR-044 (vật lý, mạng/thông tin, địa lý, logic):

| Quan hệ | Hướng $u\to v$ | Ý nghĩa | Loại phụ thuộc |
|---|---|---|---|
| `flow` | theo dòng chảy/đường truyền | giao thông, thoát nước, đường ống, đường dây | vật lý |
| `supplies[σ]` | nhà cung cấp → khách hàng | dịch vụ $\sigma\in\{$điện, nước, nhiên liệu, hàng thiết yếu$\}$ (mỗi $\sigma$ là một quan hệ riêng) | vật lý/logic |
| `covers` | trạm → vùng/tài sản | độ phủ viễn thông/thông tin | mạng/thông tin |
| `access` | vùng ↔ cơ sở | thời gian di chuyển (từ TRF/ASG) | địa lý/logic |
| `exposed` | vùng hiểm họa → tài sản | phơi nhiễm HAZ/HYD → VUL | địa lý |
| `shares` | kho tài nguyên chung → đơn vị dùng | đội sửa chữa, nhiên liệu, ngân sách | logic |

#### 14.2.2 Tầng truyền thông điệp quan hệ (R-GCN)

$$h_v^{(\ell+1)}=\operatorname{ReLU}\Big(W_0^{(\ell)}h_v^{(\ell)}+\sum_{r\in\mathcal R}\frac{1}{\lvert\mathcal N_r(v)\rvert}\sum_{u\in\mathcal N_r(v)}W_r^{(\ell)}\,h_u^{(\ell)}\Big),\qquad \mathcal N_r(v)=\{u:\ (u\xrightarrow{r}v)\in\mathcal E\}\quad(\mathbf T:\ \text{Schlichtkrull et al. 2018}),$$

số hạng quan hệ $r$ bị bỏ khi $\mathcal N_r(v)=\varnothing$; $W_0$ có thể tách theo kiểu nút. Biến thể **HGT** (T: Hu et al. 2020) thay trung bình bằng attention theo bộ ba (kiểu nguồn, quan hệ, kiểu đích) và là phương án khi số quan hệ tăng. Số tầng $L\le3$ (**U**): chuỗi phụ thuộc điển hình (điện → bơm → bệnh viện) chỉ dài 2 bước; nhiều tầng hơn gây làm mượt quá mức. Chi phí $O(L\,\lvert\mathcal E\rvert\,d^2)$; với $\lvert\mathcal E\rvert=2000$, $d=32$, $L=3$ khoảng $6\cdot10^{6}$ phép nhân-cộng (ước lượng thủ công, **U**; đo ở BM-SIM-02).

**Ví dụ tay (C; `calc12_ai_math.py` mục D).** Ba nút: A = nguồn điện, B = trạm bơm, C = bệnh viện; $h^{0}_A=(1.0,0.2)$, $h^{0}_B=(0.9,0.5)$, $h^{0}_C=(0.8,0.9)$; $W_0=I$; quan hệ $r_1$ = “được cấp điện” ($A\to B$, $A\to C$) với $W_1=\begin{pmatrix}0.5&0.1\\0&0.5\end{pmatrix}$; quan hệ $r_2$ = “được cấp nước” ($B\to C$) với $W_2=\begin{pmatrix}0.3&0\\0.1&0.3\end{pmatrix}$. Khi đó:

$$h^{1}_A=\operatorname{ReLU}(h^0_A)=(1.0,\ 0.2),\qquad h^{1}_B=\operatorname{ReLU}\big(h^0_B+W_1h^0_A\big)=\big((0.9,0.5)+(0.52,0.10)\big)=(1.42,\ 0.60),$$

$$h^{1}_C=\operatorname{ReLU}\big(h^0_C+W_1h^0_A+W_2h^0_B\big)=(0.8,0.9)+(0.52,0.10)+(0.27,0.24)=(1.59,\ 1.24).$$

Bệnh viện C nhận thông tin của **cả hai** nhà cung cấp (điện và nước) chỉ sau một tầng; hai tầng cho phép C “thấy” cả cú sốc điện lan qua bơm. Test: TST-AI-09 (§14.12).

#### 14.2.3 Đọc ra và chấm điểm hành động

Đọc toàn cục $g_k=\mathrm{Readout}\big(\{h_v^{(L)}\}\big)$ (trung bình + cực đại, hoặc attention). Điểm cho mỗi ứng viên $(\kappa,\vartheta)$: $\ell(\kappa,\vartheta)=\mathrm{MLP}\big([\,h_{\mathrm{target}(\kappa,\vartheta)};\ g_k;\ e_\kappa;\ \vartheta\,]\big)$, trong đó $e_\kappa$ là embedding loại đòn bẩy và $h_{\mathrm{target}}$ là embedding của nút/tập nút bị tác động. Chính sách $\pi(\kappa,\vartheta\mid o)\propto\exp(\ell)\cdot m_\kappa(o)$ (mask, §14.1.3). **Bất biến cần giữ:** (a) hoán vị nhãn nút không đổi đầu ra (đẳng biến); (b) gói vắng mặt ⇒ nút/cạnh/đòn bẩy tương ứng vắng, mô hình vẫn chạy (mask); (c) kiểu nút/quan hệ lạ ⇒ lỗi hợp đồng ([10]), không suy diễn ngầm.

### 14.3 Baseline bắt buộc: bandit ngữ cảnh (LinUCB, Thompson)

Giai đoạn A của ADR-021 là baseline mà mọi thứ “mới” phải thắng. Ngữ cảnh $x_k\in\mathbb R^d$ ($d\le32$, **U**) là đặc trưng tóm tắt (KPI chuẩn hóa, $\phi$ trung bình theo ngành, mức cảnh báo); cánh tay = mục trong thực đơn hành động đã qua mask. Mô hình thưởng tuyến tính theo cánh tay: $\mathbb E[r\mid x,a]=\theta_a^\top x$.

$$A_a=I_d+\sum_{t\in\mathcal T_a}x_tx_t^\top,\quad b_a=\sum_{t\in\mathcal T_a}r_tx_t,\quad \hat\theta_a=A_a^{-1}b_a,\quad \mathrm{UCB}_a(x)=\hat\theta_a^\top x+\alpha\sqrt{x^\top A_a^{-1}x}\quad(\mathbf T:\ \text{Li et al. 2010}),$$

$$\text{Thompson: }\ \tilde\theta_a\sim\mathcal N\big(\hat\theta_a,\ v^2A_a^{-1}\big),\quad a^\ast=\arg\max_a\tilde\theta_a^\top x\quad(\mathbf T:\ \text{Agrawal–Goyal 2013}).$$

```text
procedure BANDIT_STEP(x, arms allowed by MASK(o)):
   for a in arms:  θ̂_a ← A_a⁻¹ b_a ;  q_a ← xᵀ A_a⁻¹ x
   LinUCB:    score_a ← θ̂_aᵀ x + α·√q_a
   Thompson:  θ̃_a ← sample N(θ̂_a, v²·A_a⁻¹) ;  score_a ← θ̃_aᵀ x       # luồng RNG khóa theo (cortex, arm, step)
   a* ← argmax_a score_a   (hòa → chỉ số nhỏ nhất)  ;  propose a*
   after the reward r is observed:  A_a* += x xᵀ ;  b_a* += r x           # Sherman–Morrison, O(d²) mỗi bước
```

**Ví dụ tay (C; mục A).** Ngữ cảnh $x=(1,0.5)$, $\alpha=1$, $v=0.5$:

| Cánh tay | Dữ liệu $(x_t,r_t)$ | $A$ | $b$ | $\hat\theta$ | $\hat\theta^\top x$ | $x^\top A^{-1}x$ | UCB |
|---|---|---|---|---|---|---|---|
| 1 | $((1,0),1),\ ((0,1),0),\ ((1,1),1)$ | $\begin{pmatrix}3&1\\1&3\end{pmatrix}$ | $(2,1)$ | $(0.625,\ 0.125)$ | 0.6875 | 0.34375 | **1.2738** |
| 2 | $((1,0),0.2),\ ((0,1),0.8)$ | $2I$ | $(0.2,\ 0.8)$ | $(0.1,\ 0.4)$ | 0.3000 | 0.62500 | 1.0906 |

LinUCB chọn cánh tay 1. Với Thompson, $\tilde r_a\sim\mathcal N(\hat\theta_a^\top x,\ v^2x^\top A_a^{-1}x)$ độc lập nên $P(\tilde r_1>\tilde r_2)=\Phi\!\Big(\dfrac{0.6875-0.3}{v\sqrt{0.34375+0.625}}\Big)=\Phi(0.7874)=0.7845$.

**Mô phỏng hối tiếc (C; mục B).** $K=5$ cánh tay, $d=5$, tham số và ngữ cảnh chuẩn đơn vị, nhiễu $\sigma=0.1$, $T=2000$, 100 seed, **common random numbers** (cùng $\theta$, $x_t$, nhiễu cho mọi thuật toán); hối tiếc giả (pseudo-regret) tích lũy, trung bình ± sai số chuẩn:

| Thuật toán | $t=250$ | $t=500$ | $t=1000$ | $t=2000$ |
|---|---|---|---|---|
| LinUCB ($\alpha=1$) | 10.9 ± 0.2 | 11.6 ± 0.2 | 12.2 ± 0.2 | 12.9 ± 0.2 |
| Thompson ($v=0.5$) | 32.9 ± 0.4 | 39.6 ± 0.4 | 46.2 ± 0.4 | 53.1 ± 0.5 |
| ε-greedy ($\varepsilon=0.1$) | 26.1 ± 0.5 | 40.4 ± 0.7 | 67.0 ± 0.9 | 120.0 ± 1.2 |
| ngẫu nhiên | 130.1 ± 1.2 | 261.7 ± 2.3 | 523.5 ± 4.5 | 1045.6 ± 9.0 |

Tỉ số hối tiếc $t=2000$ so với $t=500$: LinUCB **1.11**, Thompson **1.34** (tăng theo $\sqrt T$ cho 2.0; tuyến tính cho 4.0) — tức hối tiếc *dưới tuyến tính* và gần như dừng tăng vì môi trường tĩnh với khoảng cách giữa các cánh tay cố định. **Cách đọc đúng:** (a) môi trường này là vùng thuận lợi cho LinUCB (tuyến tính, tĩnh, nhiễu nhỏ); (b) hối tiếc Thompson cao hơn là do $v=0.5$ chưa tinh chỉnh (**U**), không phải kết luận chung; (c) lý thuyết cho $\tilde O(d\sqrt T)$ trường hợp xấu nhất (T: Abbasi-Yadkori et al. 2011) và $\alpha=1+\sqrt{\ln(2/\delta)/2}=2.358$ cho $\delta=0.05$ (C, mục O) — $\alpha=1$ ở trên là lựa chọn thực dụng, không phải cận có bảo đảm.

**Không dừng (non-stationary).** Thành phố trôi (mùa, thời tiết, hiểm họa) nên baseline dùng **LinUCB chiết khấu** $A\leftarrow\gamma_dA+xx^\top+(1-\gamma_d)I$, $b\leftarrow\gamma_db+rx$ (T: Russac et al. 2019), $\gamma_d=0.995$ (**U**), và đặt lại cánh tay khi CUSUM báo đổi chế độ (§14.9). **Phản hồi đầy đủ trong mô phỏng:** vì simulator tất định và có nhánh (REQ-F-22), có thể tính thưởng **phản thực** của mọi cánh tay từ cùng checkpoint; khi đó bài toán “học tới ngưỡng” thu về hồi quy có giám sát — bandit chỉ cần cho vận hành trực tuyến.

### 14.4 RL có ràng buộc: CMDP, đối ngẫu Lagrange, CPO (giai đoạn C)

Chỉ vào được khi A và B qua TST-AI-03 (ADR-021). Với CMDP hữu hạn, nghiệm tối ưu là **chính sách ngẫu nhiên** được tìm bằng quy hoạch tuyến tính trên độ đo chiếm dụng (T: Altman 1999); Lagrangian $\mathcal L(\pi,\lambda)=J_r(\pi)-\sum_j\lambda_j\big(J_{c_j}(\pi)-d_j\big)$, $\lambda\ge0$; đối ngẫu mạnh đúng dưới điều kiện Slater (tồn tại chính sách khả thi chặt).

**Ví dụ nhỏ (C; mục C).** Một trạng thái, ba hành động, ngân sách chi phí $d=1.2$:

| Hành động | Thưởng $r$ | Chi phí $c$ | $L(a;\lambda^\ast)=r-\lambda^\ast(c-d)$ |
|---|---|---|---|
| $a_0$ | 10 | 2.0 | 6.2667 |
| $a_1$ | 5 | 1.0 | 5.9333 |
| $a_2$ | 3 | 0.5 | 6.2667 |

LP cho $p^\ast=(7/15,\ 0,\ 8/15)$, thưởng $94/15=6.2667$, chi phí $=1.2$ (ràng buộc **chặt**), $\lambda^\ast=14/3=4.6667$. $a_0$ và $a_2$ hòa nhau ở $L$ nên là giá đỡ của nghiệm; $a_1$ kém ngặt. Chính sách tất định khả thi tốt nhất là $a_1$ (thưởng 5.0); **trộn** thêm $1.2667$. Với bài toán thành phố, điều này nghĩa là chính sách tốt nhất dưới ràng buộc kỳ vọng có thể **cần ngẫu nhiên hóa** — mâu thuẫn với yêu cầu tái lập, nên ngẫu nhiên hóa chỉ dùng luồng RNG khóa theo (cortex, step) và quyết định được ghi lại (ADR-040).

```text
procedure PRIMAL_DUAL(r, c, d, η):
   λ ← 0
   for t = 1..T :
      a_t ← argmax_a [ r(a) − λ·c(a) ]                      # hoặc một bước PPO với phần thưởng đã phạt r − λ·c
      λ   ← max(0, λ + η·(c(a_t) − d))                     # dual ascent
      count[a_t] += 1
   return p̄ = count / T                                     # chính sách TRUNG BÌNH; KHÔNG trả last iterate
```

| Vòng $t$ | chính sách trung bình | thưởng TB | chi phí TB | $\lambda_t$ |
|---|---|---|---|---|
| 100 | (0.530, 0, 0.470) | 6.7100 | 1.2950 | 4.750 |
| 1000 | (0.473, 0, 0.527) | 6.3110 | 1.2095 | 4.750 |
| 5000 | (0.468, 0, 0.532) | 6.2760 | 1.2020 | 5.000 |

Chính sách **vòng cuối** là tất định và dao động $a_0\leftrightarrow a_2$; chỉ **trung bình** là khả thi và tối ưu — bẫy kinh điển của dual ascent (T). Quy tắc: không triển khai last iterate; dùng chính sách trung bình/hỗn hợp hoặc phương pháp có hội tụ vòng cuối (**U**). **CPO** (T: Achiam et al. 2017) cập nhật trong vùng tin cậy với xấp xỉ ràng buộc chi phí; bảo đảm thỏa ràng buộc chỉ **xấp xỉ** và **trong kỳ vọng**, nên *không* thay shield (§14.5). Lagrangian-PPO là phương án đơn giản hơn (**U**).

**Chỗ đứng hợp lý của RL ở đây.** Khi simulator dùng làm mô hình được (MPC, §11.4; ε-constraint/NSGA-II, §11.5), RL chỉ có ích để **khấu hao chi phí tìm kiếm** (đưa kết quả tối ưu hóa vào chính sách nhanh trong ngân sách 2 s). Do đó trước RL luôn có giai đoạn B: **bắt chước** (cross-entropy theo hành động tối ưu của MPC/NSGA-II) bằng cổng GBDT/MLP. **Goodhart:** KPI là đầu ra mô hình nên chính sách có thể khai thác tạo tác của simulator (ví dụ đóng đường để giảm VKT nhưng phá tiếp cận bệnh viện); biện pháp: ràng buộc sàn dịch vụ (KPI-16), tập mô phỏng giữ lại với tham số/cấu trúc nhiễu động (§14.7), và cờ OOD/tin cậy (§14.9).

### 14.5 Shield, tập hành động an toàn và fallback (REQ-F-33, REQ-N-21)

$\mathcal A_{\text{safe}}(o)=\{a\in\mathcal A:\ \chi_i(a,o)=1,\ i=1,\dots,7\}$, với $\chi_i$ là các kiểm tra tất định đặt tại `MOD-INT` (slot 1) — mở rộng danh sách năm kiểm tra ở [01 §10.2] cho đa ngành:

| $i$ | Kiểm tra | Dựa vào | Chi phí |
|---|---|---|---|
| 1 | schema, biên tham số, mask | API-INT-01 | $O(1)$ |
| 2 | khả thi vật lý/topology (không cô lập hết nút sinh/đến; không đóng cạnh duy nhất tới bệnh viện; không cắt nguồn của cơ sở không có dự phòng) | NET, đồ thị phụ thuộc [20 §1] | $O(\lvert\mathcal E_{\mathrm{local}}\rvert)$ |
| 3 | ngân sách can thiệp/giờ; xung đột giữa các đòn bẩy đang hiệu lực | nhật ký can thiệp | $O(1)$ |
| 4 | chính sách người duyệt, mức tự chủ, **tầng ưu tiên** (ADR-049) | ROLE, cấu hình | $O(1)$ |
| 5 | **sàn dịch vụ**: sau khi áp dụng, $\hat\phi_{s,n}\ge\phi^{\min}_{s,n}$ cho nút thiết yếu (dry-run ≤ 1 bước hoặc cận bảo thủ) | mô-đun ngành | dry-run |
| 6 | dry-run kiểm bất biến một bước (INV-01…05, INV-15…20 khi có) | `MOD-VAL` | dry-run |
| 7 | cooldown, đồng thời tối đa, đảo chiều quá nhanh | nhật ký can thiệp | $O(1)$ |

**Mệnh đề (phạm vi bảo đảm).** Nếu $\chi_5$ được đánh giá bằng dry-run **chính xác** trên trạng thái đã commit $\mathcal S_k$ với cùng mã tất định (INV-13) và hàng đợi sự kiện đã biết, thì sau khi áp dụng $a$ các sàn dịch vụ **được thỏa ở bước $k+1$ trong simulator**. Bảo đảm là **tương đối với simulator**: không bao trùm (a) chân trời ngoài $H_{\mathrm{dr}}$, (b) sai số mô hình, (c) sự kiện ngoại sinh chưa lên lịch. Cho (b) và (c), điểm tin cậy (§14.9) hạ mức tự chủ; shield không “chứng minh an toàn ngoài đời” (T/định nghĩa).

**Thang fallback.**

| Bậc | Kích hoạt | Hành động | Sự kiện | Phục hồi |
|---|---|---|---|---|
| F1 | hết thời hạn/lỗi gọi (> 2 s, **U**) hoặc không có ứng viên | giữ kế hoạch an toàn gần nhất; hết hạn kế hoạch ⇒ chính sách cơ sở tất định $\pi_0$ của từng đòn bẩy; trong ≤ 1 bước (REQ-N-21) | EVT-CRT-03 | tự động ở lần gọi sau |
| F2 | shield từ chối | bỏ đề xuất, ghi lý do $i$; thử ứng viên xếp hạng kế tiếp, tối đa $n_{\mathrm{try}}=3$ (**U**) | EVT-INT-02, EVT-CRT-02 | – |
| F3 | tỉ lệ từ chối trong cửa sổ $W_v$ vượt $\rho_{\mathrm{veto}}$ (**U**) | hạ mức tự chủ `auto-with-shield → suggest` | cảnh báo ở [13] | người duyệt nâng lại |
| F4 | điểm tin cậy $T<\theta_{\mathrm{low}}$ (§14.9) | như F3; nếu $T<\theta_{\mathrm{crit}}$: `off` cho đòn bẩy rủi ro cao | EVT-VAL-02, E-VAL-006 | khi $T\ge\theta_{\mathrm{up}}$ liên tục $W_{\mathrm{up}}$ bước (trễ chống chập chờn) |

“Không làm gì” **không** luôn an toàn (ví dụ lũ đang dâng cần bơm); vì vậy fallback dùng $\pi_0$ đã kiểm ngoại tuyến cho mỗi đòn bẩy (ví dụ kế hoạch đèn cố định, quy tắc bơm thường trực, thứ tự cắt tải luân phiên theo ưu tiên), chứ không mặc định no-op. **Tái lập:** shield là hàm tất định của (trạng thái commit, đề xuất); replay dùng quyết định đã ghi (ADR-040).

```text
procedure CORTEX_DECIDE(o_k):                                    # slot 18, bước k (post-commit)
   mask  ← MASK(o_k)                                             # §14.1.3
   cands ← POLICY_TOPN(o_k, mask, n = n_try)                     # xếp hạng + lý do + bằng chứng (REQ-F-34)
   if timeout or error or cands = ∅ :  emit EVT-CRT-03 ;  return FALLBACK(π0, last_safe_plan)
   log cortex_decisions(decision_id, H(o_k), model_version, cands, rationale, evidence_refs)    # ADR-040
   enqueue cands to MOD-INT (EVT-CRT-01)

procedure MOD_INT_SHIELD(a, S_k):                                # slot 1, bước k+1
   for i in 1..7 :  if χ_i(a, S_k) = 0 :  emit EVT-INT-02(reason = i) ; emit EVT-CRT-02 ; return REJECT
   return ACCEPT                                                 # áp dụng và ghi nhật ký can thiệp
```

### 14.6 Ô thần kinh điều biến có cổng và dẻo ba yếu tố — **giả thuyết** (ADR-022)

**Tuyên bố trung thực.** GNC = ô có cổng kiểu LSTM (T: Hochreiter–Schmidhuber 1997) + **độ lợi điều biến toàn cục** + **trọng số nhanh học theo quy tắc ba yếu tố** trên đồ thị dị thể. Từng mảnh đều đã có; *giả thuyết* là gắn độ lợi với độ bất định/tin cậy đã hiệu chuẩn (§14.9) giúp thích nghi an toàn khi đổi chế độ tốt hơn baseline. Nó **chỉ được giữ** nếu qua §14.7.

| Khái niệm sinh học (tương tự để thiết kế, **không** khẳng định tương đồng sinh học) | Thành phần toán | Vai trò |
|---|---|---|
| Các vùng vỏ não nối nhau | đồ thị dị thể các ngành (§14.2) | cấu trúc kết nối |
| Bộ nhớ làm việc, mạch lặp | trạng thái ô $c_{v,k}$ + cổng quên/vào | nhớ ngữ cảnh nhiều bước |
| Điều biến theo bất định (kiểu acetylcholine/noradrenaline; T: Yu–Dayan 2005) | độ lợi $m_k$ | thích nghi khi đổi chế độ |
| Tín hiệu thưởng (kiểu dopamine) | nhân tố thứ ba $M_k$ | củng cố cạnh nào |
| Vết đủ điều kiện, dẻo ba yếu tố (T: Frémaux–Gerstner 2016) | $e_{vu,k},\ \omega_{vu,k}$ | học nhanh trong run |
| Trọng số nhanh/chậm (T: Ba et al. 2016) | $\omega$ (nhanh, đặt lại mỗi run) so với $W$ (chậm, học ngoại tuyến) | thích nghi không phá tri thức nền |

**Ô tại nút $v$, bước quyết định $k$** (kích thước ẩn $d_h$):

$$a_{v,k}=\sum_{r\in\mathcal R}\frac{1}{\lvert\mathcal N_r(v)\rvert}\sum_{u\in\mathcal N_r(v)}\big(1+\omega_{vu,k}\big)\,W_r\,h_{u,k-1},\qquad z_{v,k}=[\,x_{v,k};\ a_{v,k};\ h_{v,k-1}\,],$$

$$f=f_{\max}\,\sigma(U_fz+b_f),\quad i=\sigma(U_iz+b_i),\quad o=\sigma(U_oz+b_o),\quad \tilde c=\tanh(U_cz+b_c),$$

$$c_{v,k}=f\odot c_{v,k-1}+m_k\,(i\odot\tilde c),\qquad h_{v,k}=o\odot\tanh(c_{v,k}),\qquad f_{\max}=0.9\ (\mathbf U).$$

**Độ lợi điều biến** (toàn cục, một vô hướng phát cho mọi ô): $m_k=m_{\min}+(m_{\max}-m_{\min})\,\sigma\big(w_m^\top\zeta_k+b_m\big)$, $\zeta_k=[\,u_k,\ 1-T_k,\ \rho_k\,]$ chuẩn hóa, trong đó $u_k$ = “bất ngờ” (sai số dự báo KPI chuẩn hóa, §14.9), $T_k$ = điểm tin cậy, $\rho_k$ = mức cảnh báo hiểm họa (HAZ); $m_{\min}=0.5$, $m_{\max}=1.5$ (**U**). **Nhân tố thứ ba:** $M_k=\mathrm{clip}\big(\delta_k/\sigma_\delta,\ -1,\ 1\big)$ với $\delta_k$ là sai số TD $r_k+\gamma V(o_{k+1})-V(o_k)$ khi có critic (giai đoạn C), hoặc $r_k-\bar r_k$ (so với đường nền chạy) khi chưa có.

**Quy tắc dẻo ba yếu tố trên cạnh phụ thuộc:**

$$e_{vu,k}=\gamma_e\,e_{vu,k-1}+\mathrm{pre}_{u,k}\,\mathrm{post}_{v,k},\qquad \omega_{vu,k+1}=\mathrm{clip}\big((1-\lambda_\omega)\,\omega_{vu,k}+\eta\,M_k\,e_{vu,k},\ -\omega_{\max},\ \omega_{\max}\big),$$

$\mathrm{pre}_{u,k}=\overline{\lvert h_{u,k}\rvert}$, $\mathrm{post}_{v,k}=\overline{\lvert h_{v,k}\rvert}\in[0,1)$ (trung bình theo chiều ẩn), $\omega_{\max}<1$ (**U**: 0.5). Trọng số nhanh $\omega$ **đặt lại về 0 ở đầu mỗi run** (không rò rỉ trạng thái giữa các run; tái lập). Trạng thái Cortex (gồm $c$, $\omega$) **không** thuộc checkpoint World State; nhánh từ checkpoint bắt đầu với trạng thái Cortex mới hoặc ảnh chụp có băm (hợp đồng ở [10], **U**).

**Ví dụ tay (C; mục E).**

| $t$ | pre | post | $M_t$ | $e_t$ | $\Delta\omega_t=\eta M_te_t$ | $\omega_t$ |
|---|---|---|---|---|---|---|
| 0 | 1 | 1 | 0.0 | 1.0000 | 0.0000 | 0.0000 |
| 1 | 0 | 1 | 0.5 | 0.9000 | 0.0450 | 0.0450 |
| 2 | 1 | 0 | 1.0 | 0.8100 | 0.0810 | 0.1260 |

($\gamma_e=0.9$, $\eta=0.1$, $\lambda_\omega=0$.) Chú ý bước 2: tương quan đồng thời bằng 0 nhưng **vết** 0.81 vẫn cho phép tín hiệu thưởng muộn ($M=1$) củng cố cạnh — đây là điểm khác của quy tắc ba yếu tố so với Hebb thuần. Ô vô hướng: $f=\sigma(0.4)=0.5987$, $i=\sigma(-0.2)=0.4502$, $\tilde c=\tanh(0.8)=0.6640$, $m=0.8$, $c_{k-1}=0.5$ ⇒ $c_k=0.5987\cdot0.5+0.8\cdot0.4502\cdot0.6640=0.5385$.

**Tính bị chặn (BIBO; T, chứng minh một dòng).** Với $f\le f_{\max}<1$, $m\le m_{\max}$, $\lvert i\rvert<1$, $\lvert\tilde c\rvert<1$: $\lvert c_k\rvert\le f_{\max}\lvert c_{k-1}\rvert+m_{\max}$ nên $\lvert c_k\rvert\le m_{\max}/(1-f_{\max})=1.5/0.1=15$ khi $c_0=0$, và $h\in(-1,1)$; $\omega$ bị chặn theo cấu trúc. Đây là **tính bị chặn của trạng thái ô**, *không* phải tính co của cả đồ thị hồi quy và *không* phải bảo đảm an toàn (an toàn là shield). **Số tham số** mỗi kiểu nút: $4\,d_h(d_x+d_a+d_h)$ (bốn khối $U_\ast$) cộng thiên lệch; ví dụ $d_h=d_x=d_a=32$: $12\,288$ trọng số (cộng 128 thiên lệch).

### 14.7 Giao thức ablation và quy tắc quyết định (TST-AI-03)

**Nhánh so sánh.** Mỗi nhánh dùng cùng mặt nạ, cùng shield, cùng ngân sách thời gian.

| Nhánh | Mô tả | So sánh để biết điều gì |
|---|---|---|
| $\pi_0$ | chính sách cơ sở tất định | sàn không-AI |
| $A_0$ | LinUCB (§14.3) | baseline bắt buộc |
| $A_1$ | cổng GBDT/MLP học từ nhật ký (giai đoạn B) | giá trị của học có giám sát |
| $A_2$ | mạng đồ thị + ô có cổng **không** điều biến, **không** dẻo | giá trị của đồ thị + hồi quy |
| $A_3$ | GNC với $m\equiv1$ | đóng góp của điều biến |
| $A_4$ | GNC với $\eta=0$ | đóng góp của dẻo ba yếu tố |
| $A_5$ | GNC đầy đủ | giả thuyết ADR-022 |

**Thiết kế ghép cặp.** Đơn vị là cặp (kịch bản, seed). Vì mô phỏng tất định và luồng RNG khóa theo (module, thực thể, id) (INV-13; DAT-PRM-15) nên các nhánh thấy **cùng** nhiễu ngoại sinh (common random numbers); hiệu theo cặp $D_i=J_i^{A}-J_i^{A_5}$ (dương ⇒ $A_5$ tốt hơn) có phương sai thấp. Điểm cuối chính là chi phí tổng hợp $J=\sum_sw_sJ_s/J_s^{\mathrm{ref}}$ (cùng $w_s$ với phần thưởng); điểm cuối phụ: tỉ lệ vi phạm sàn dịch vụ, tỉ lệ shield từ chối, thời gian phục hồi (KPI-12), quy mô cascade (KPI-24). Thống kê: $\bar D$, $s_D$, cỡ hiệu ứng $d_z=\bar D/s_D$; kiểm định t ghép cặp với hiệu chỉnh Bonferroni cho 5 so sánh ($\alpha=0.05/5=0.01$) cộng khoảng bootstrap phần trăm ($B=10^4$) (T).

**Cỡ mẫu (C; mục J).** Số cặp nhỏ nhất để đạt công suất (kiểm định t hai phía):

| $d_z$ | $\alpha=0.05$, công suất 0.80 | $\alpha=0.05$, công suất 0.90 | $\alpha=0.01$, công suất 0.80 |
|---|---|---|---|
| 0.2 | 199 | 265 | 296 |
| 0.3 | 90 | 119 | 134 |
| 0.5 | 34 | 44 | 51 |
| 0.8 | 15 | 19 | 22 |

(Xấp xỉ chuẩn $n=((z_{0.975}+z_{0.80})/d_z)^2=31.4$ cho $d_z=0.5$ so với đúng 34 — xấp xỉ chuẩn **thấp hơn** thực tế, dùng bảng.) Trong §14.3, ε-greedy so với LinUCB cho $d_z=8.46$ (C) — khoảng cách giữa thuật toán quá lớn nên vài cặp đã đủ; khác biệt giữa hai bộ điều khiển *có năng lực* thường nhỏ ($d_z\approx0.2$–$0.5$, **U**).

**Ngân sách thời gian (C; mục M).** $\mathrm{RTF}=10$, $W=4$ worker, hiệu suất 0.7 (REQ-N-16), mỗi cặp = 2 run:

| Độ dài mô phỏng | $n=34$ | $n=90$ | $n=199$ |
|---|---|---|---|
| 2 h (run 0.20 h) | 68 run · 13.6 h CPU · **4.9 h** tường | 180 run · 36.0 h CPU · **12.9 h** | 398 run · 79.6 h CPU · **28.4 h** |
| 24 h (run 2.40 h) | 163.2 h CPU · **58.3 h** | 432.0 h CPU · **154.3 h** | 955.2 h CPU · **341.1 h** |

⇒ Tập kịch bản ablation dùng **kịch bản ngắn (≈ 2 h mô phỏng)** đại diện cho từng lớp; kịch bản 24 h chỉ để xác nhận cuối.

**Quy tắc quyết định (đăng ký trước khi chạy).** GNC ($A_5$) được giữ **khi và chỉ khi** đồng thời: (1) cận dưới tin cậy 99 % của $\bar D$ so với $A_0$ vượt biên thực dụng $\delta_{\min}=2\,\%$ của $J^{A_0}$ (**U**); (2) **không kém** về an toàn: cận trên của chênh lệch tỉ lệ vi phạm sàn dịch vụ ≤ biên $m_{ni}$ (**U**; kiểm định không-kém-hơn); (3) $\bar D>0$ trong ≥ 80 % **lớp kịch bản** (mưa, nóng, mất điện, kép, metro…), tránh Simpson; (4) **tổng quát hóa sang lớp lạ**: chạy “bỏ-một-lớp-hiểm-họa” (huấn luyện không có lớp ấy, đánh giá trên nó); $A_5$ không kém $A_0$ quá biên; (5) $A_5$ **thắng $A_2$** theo (1) — nếu không, “điều biến/dẻo” không có giá trị riêng. Nếu $A_5$ không qua mà $A_2$ qua, giữ $A_2$; nếu không nhánh nào thắng $A_0$, giữ $A_0$ (ADR-022: gỡ nơ-ron mới, giữ cái chạy tốt).

**Chia dữ liệu.** Theo **kịch bản** (không theo bước thời gian — tránh rò rỉ do tự tương quan) và theo **lớp hiểm họa**. **Tập giữ lại cho Goodhart:** đánh giá cuối cùng trên simulator *nhiễu động có kiểm soát* (tham số trong dải hiệu chuẩn; CTM so với vi mô ở vùng tập trung, ADR-036 làm bộ so khớp ngoài). Dấu hiệu khai thác tạo tác: lợi lớn đi kèm điểm tin cậy tụt hoặc shield từ chối tăng vọt (§14.9).


### 14.8 Dự báo conformal và ACI (REQ-F-36, REQ-N-23; TST-VAL-07; được §12.6 tham chiếu)

#### 14.8.1 Mục đích và nơi dùng

Conformal prediction cho **khoảng dự báo không giả định phân phối**, có bảo đảm độ phủ hữu hạn mẫu dưới điều kiện *trao đổi được* (exchangeability). Hệ thống dùng ở bốn nơi:

| Nơi dùng | Đại lượng được bọc | Mục đích |
|---|---|---|
| Dự báo/surrogate KPI | KPI, độ sâu ngập tại điểm kiểm, lượng khách metro | khoảng + miền hợp lệ hiển thị cùng kết quả (REQ-N-23) |
| So sánh mô phỏng–quan trắc (§12.3, §12.6) | phần dư $y_{\mathrm{obs}}-\hat y_{\mathrm{sim}}$ | định lượng sai số mô hình $\sigma_\delta$ không giả định Gauss |
| Điểm tin cậy (§14.9) | độ rộng khoảng, cờ “khoảng vô hạn” | một thành phần của $T_k$ |
| Cổng quyết định của Cortex (§14.8.6) | lợi ích dự báo của hành động | chỉ tự áp dụng khi *cận dưới* của lợi ích vượt biên |

#### 14.8.2 Conformal chia tách (split conformal)

Cho tập hiệu chuẩn $\{(x_i,y_i)\}_{i=1}^{n}$ trao đổi được với điểm kiểm, mô hình dự báo $\hat\mu$, điểm bất phù hợp $s_i=\lvert y_i-\hat\mu(x_i)\rvert/\hat\sigma(x_i)$ ($\hat\sigma\equiv1$ nếu không chuẩn hóa). Đặt $k=\lceil(n+1)(1-\alpha)\rceil$ và $\hat q=s_{(k)}$ ($k$-th nhỏ nhất; $+\infty$ nếu $k>n$). Khoảng $C(x)=[\hat\mu(x)-\hat q\,\hat\sigma(x),\ \hat\mu(x)+\hat q\,\hat\sigma(x)]$.

$$1-\alpha\ \le\ \mathbb P\big(Y_{n+1}\in C(X_{n+1})\big)\ \le\ 1-\alpha+\frac{1}{n+1}\quad(\text{cận trên: điểm số phân biệt}),\qquad \mathrm{Cov}\mid\text{tập hiệu chuẩn}\ \sim\ \mathrm{Beta}\big(n+1-l,\ l\big),\ \ l=\lfloor(n+1)\alpha\rfloor\quad(\mathbf T:\ \text{Vovk 2012; Lei et al. 2018}).$$

Bảo đảm là **biên (marginal)** trên cả tập hiệu chuẩn lẫn điểm kiểm; còn độ phủ *có điều kiện theo tập hiệu chuẩn đã cho* là biến ngẫu nhiên Beta — nghĩa là với $n$ nhỏ, “khoảng 90 %” thực tế có thể phủ ít hơn đáng kể.

**Kết quả (C; mục F, 40 000 lần mô phỏng mỗi hàng):**

| $n$ | $\alpha$ | $k$ | Beta | trung bình | độ lệch chuẩn | phân vị 5 % | phân vị 95 % |
|---|---|---|---|---|---|---|---|
| 99 | 0.10 | 90 | $\mathrm{Beta}(90,10)$ | 0.9000 | 0.0299 | 0.8467 | 0.9442 |
| 19 | 0.10 | 18 | $\mathrm{Beta}(18,2)$ | 0.9000 | 0.0655 | 0.7736 | 0.9810 |
| 49 | 0.05 | 48 | $\mathrm{Beta}(48,2)$ | 0.9600 | 0.0274 | 0.9068 | 0.9927 |

(Mô phỏng khớp Beta đến 3–4 chữ số, ví dụ $n=99$: trung bình 0.9000, độ lệch 0.0298.) Hàng cuối: $(n+1)(1-\alpha)=47.5$ làm tròn lên thành 48 nên độ phủ trung bình là $48/50=0.96>0.95$ — **rời rạc hóa làm khoảng bảo thủ**. **Cỡ mẫu tối thiểu để khoảng hữu hạn:** $n\ge\lceil1/\alpha-1\rceil$ = 9 ($\alpha=0.10$), 19 ($\alpha=0.05$), 99 ($\alpha=0.01$) (C).

```text
procedure CONFORMAL_FIT(scores s_1..s_n, α):
   k ← ceil((n+1)(1−α))
   return q̂ ← (k > n) ? +∞ : s_(k)                       # k-th smallest
procedure CONFORMAL_INTERVAL(x):   return [ μ̂(x) − q̂·σ̂(x) ,  μ̂(x) + q̂·σ̂(x) ]     # q̂ = ∞ ⇒ cờ INF (§14.8.5)
```

#### 14.8.3 Kiểm tra độ phủ (tiêu chí của TST-VAL-07)

Độ phủ thực nghiệm $\hat c$ trên $m$ điểm kiểm có **hai nguồn biến thiên độc lập**: tập hiệu chuẩn (Beta) và lấy mẫu điểm kiểm (nhị thức). Độ lệch chuẩn tổng:

$$\mathrm{sd}_{\mathrm{tot}}(n,m,\alpha)=\sqrt{\ \frac{(n+1-l)\,l}{(n+1)^2(n+2)}\ +\ \frac{\alpha(1-\alpha)}{m}\ },\qquad l=\lfloor(n+1)\alpha\rfloor\quad(\mathbf T,\ \text{xác nhận bằng Monte Carlo ở dưới}).$$

| $n$ | $m$ | $\alpha$ | $\mathrm{sd}_{\mathrm{beta}}$ | $\mathrm{sd}_{\mathrm{binom}}$ | $\mathrm{sd}_{\mathrm{tot}}$ | Monte Carlo | dải $\pm2\,\mathrm{sd}$ |
|---|---|---|---|---|---|---|---|
| 99 | 500 | 0.10 | 0.0299 | 0.0134 | 0.0327 | 0.0326 | [0.8345, 0.9655] |
| 499 | 2000 | 0.10 | 0.0134 | 0.0067 | 0.0150 | 0.0150 | [0.8700, 0.9300] |
| 49 | 200 | 0.05 | 0.0274 | 0.0154 | 0.0315 | 0.0312 | [0.8871, 1.0129] |

**Quy tắc đạt (đề xuất, **U** cho $z$):** $\hat c\ \ge\ 1-\alpha-z\cdot\mathrm{sd}_{\mathrm{tot}}$ với $z=2$ (một phía; thiếu phủ mới là lỗi, phủ thừa chỉ bị báo độ rộng — hàng 3 cho thấy cận trên của dải vượt 1 nên chỉ dùng cận dưới). Điều kiện kèm theo: (a) **độ phủ phân tầng** theo lớp chế độ (mưa, nghẽn, kịch bản kép…) đạt cùng tiêu chí với $n_b$ riêng của từng tầng và $n_b\ge\lceil1/\alpha-1\rceil$; (b) độ rộng không vô hạn quá $f_\infty$ (§14.8.5); (c) với dữ liệu mô phỏng–quan trắc, điểm hiệu chuẩn lấy **một phần dư cho mỗi (kịch bản, seed)** để bảo đảm trao đổi được (§14.8.4). Test tổng hợp (i.i.d.) kiểm cài đặt; test trên dữ liệu thật kiểm *giả thiết*.

#### 14.8.4 Khi giả thiết trao đổi được bị phá

| Nguyên nhân | Dấu hiệu | Biện pháp | Nhãn |
|---|---|---|---|
| Tự tương quan theo thời gian (các bước liên tiếp cùng run) | vi phạm thành cụm, độ phủ thực < danh nghĩa | một phần dư mỗi (kịch bản, seed), hoặc khối độc lập; hoặc ACI (§14.8.5) | T |
| Tương quan không gian (liên kết kề nhau) | tương tự | lấy một mẫu mỗi cụm vùng; điểm = max theo tọa độ đã chuẩn hóa | T |
| Dịch chuyển hiệp biến (hiệu chuẩn ngày thường, dùng khi bão) | thiếu phủ ở vùng hiếm | conformal có trọng số theo tỉ số mật độ (T: Tibshirani et al. 2019) hoặc hiệu chuẩn theo lớp chế độ (phân tầng) | T |
| Phương sai phụ thuộc $x$ | khoảng rộng đều, thiếu phủ ở vùng nhiễu | điểm chuẩn hóa với $\hat\sigma(x)$ | T |
| Chuỗi thời gian không trao đổi được | – | EnbPI (T: Xu–Xie 2021) hoặc ACI | T/**U** |
| Đầu ra vector | – | điểm max theo tọa độ chuẩn hóa; hoặc Bonferroni $\alpha/m$ (bảo thủ) | T |

**Cảnh báo cốt lõi cho thiên tai và black swan.** Độ phủ conformal là **biên**: có thể đạt 90 % *trung bình* trong khi ở lớp hiếm (bão cực đoan, kịch bản kép) thấp hơn nhiều. Vì vậy báo cáo luôn kèm độ phủ theo tầng, và khi $n_b$ của tầng quá nhỏ thì **không đưa ra khoảng** mà ghi “không đủ dữ liệu hiệu chuẩn cho lớp này” (REQ-N-23). Khoảng chỉ lượng hóa sai số *giữa đại lượng dự báo và quan sát*, không phủ sai cấu trúc ngoài miền hiệu chuẩn; chất lượng còn phụ thuộc $\sigma_{\mathrm{obs}}$ của quan trắc (`DAT-PRM-14`).

#### 14.8.5 Conformal thích nghi (ACI) khi có dịch chuyển phân phối

Gibbs–Candès (2021, **T**) cập nhật mức $\alpha_t$ trực tuyến:

$$\mathrm{err}_t=\mathbb 1\big[y_t\notin C_t(\alpha_t)\big],\qquad \alpha_{t+1}=\alpha_t+\gamma\big(\alpha-\mathrm{err}_t\big),$$

với quy ước $C_t(\alpha_t)=\mathbb R$ (khoảng vô hạn, cờ INF) khi $\alpha_t<1/(n+1)$ và $C_t=\varnothing$ khi $\alpha_t\ge1$. **Bảo đảm (mọi chuỗi, không giả định phân phối):**

$$\Big\lvert\frac1T\sum_{t=1}^{T}\mathrm{err}_t-\alpha\Big\rvert\ \le\ \frac{\max(\alpha_1,\,1-\alpha_1)+\gamma}{\gamma\,T}.$$

Với $\alpha=0.1$, $T=5000$: cận bằng 0.0362 ($\gamma=0.005$) và 0.0092 ($\gamma=0.02$) (C). **Thí nghiệm (C; mục G):** $T=5000$, $n_{\mathrm{cal}}=500$, $\alpha=0.1$, điểm số $\lvert N(0,\sigma_t^2)\rvert$ với $\sigma_t=1$ rồi **gấp đôi** từ $t=1000$; 100 seed.

| Phương án | miscoverage chung | trước đổi | sau đổi | độ rộng hữu hạn TB | số bước khoảng vô hạn | lệch lớn nhất so với 0.1 (qua seed) | cận bảo đảm |
|---|---|---|---|---|---|---|---|
| tĩnh (không thích nghi) | 0.3471 | 0.1009 | 0.4086 | 3.298 | 0 | 0.2906 | – |
| ACI $\gamma=0.005$, **không cắt** | 0.1039 | 0.0997 | 0.1049 | 5.138 | 1228.9 | 0.0040 | 0.0362 |
| ACI $\gamma=0.005$, **cắt** (cận trên = điểm hiệu chuẩn lớn nhất) | 0.1233 | 0.0997 | 0.1292 | 5.601 | 0 | **0.0906** | 0.0362 |
| ACI $\gamma=0.02$, không cắt | 0.1010 | 0.1000 | 0.1012 | 4.742 | 1804.2 | 0.0010 | 0.0092 |

Lý thuyết cho khoảng tĩnh sau đổi: độ phủ $=P(\lvert N(0,1)\rvert\le q_{90}/2)=0.5892$ ⇒ miscoverage 0.4108 (mô phỏng 0.4086, khớp). **Hai bài học quyết định:**

1. **Bảo đảm chỉ đúng khi cho phép khoảng vô hạn.** Biến thể “cắt” (cách làm phổ biến để tránh khoảng vô hạn) vi phạm cận (0.0906 > 0.0362) và thiếu phủ sau đổi. **KHÔNG ĐƯỢC** cắt khi dùng ACI cho cổng an toàn/tin cậy.
2. **Cái giá là khoảng vô hạn thường xuyên.** ACI giữ phủ dài hạn nhưng phát khoảng vô hạn ở 1228.9/5000 = 24.6 % bước ($\gamma=0.005$) và 1804.2/5000 = 36.1 % ($\gamma=0.02$). Lý do (C; mục O): sau khi phương sai gấp đôi, khoảng 90 % cần nửa rộng $2z_{0.95}=3.2897$ ⇒ mức hiệu chuẩn $P(\lvert N(0,1)\rvert\le3.2897)=0.99900$ ⇒ $\alpha_{\mathrm{cần}}=0.00100<1/(n+1)=0.00200$ — vượt khả năng biểu diễn của 500 điểm hiệu chuẩn. Khoảng vô hạn **là tín hiệu**: mô hình hiệu chuẩn không còn mô tả được sai số hiện tại.

**Quy tắc vận hành (đề xuất, U cho ngưỡng):** nếu tỉ lệ bước có cờ INF trong cửa sổ $W_\infty$ vượt $f_\infty=10\,\%$ ⇒ (a) thành phần “conformal” của $T_k$ đỏ (§14.9), (b) phát yêu cầu **hiệu chuẩn lại** bằng dữ liệu sau điểm đổi chế độ, (c) UI hiển thị “không thể định lượng — ngoài miền hiệu chuẩn”, **không** hiển thị “±∞” hay số cắt (REQ-N-23). $\gamma=0.005$ là mặc định (ít bước vô hạn hơn); $\gamma=0.02$ khi cần bám dịch chuyển nhanh (đánh đổi: khoảng thất thường).

```text
procedure ACI_STEP(t, y_t, C_t(α_t)):
   err_t   ← 1 if y_t ∉ C_t(α_t) else 0
   α_{t+1} ← α_t + γ·(α − err_t)                              # KHÔNG kẹp α_t vào [0,1]
   interval at next step:  α_{t+1} < 1/(n+1) ⇒ ℝ (cờ INF) ;  α_{t+1} ≥ 1 ⇒ ∅ ;  else CONFORMAL_INTERVAL at level α_{t+1}
```

#### 14.8.6 Cổng quyết định bảo thủ (conformalized decision gate)

Với hành động ứng viên $a$, lợi ích dự báo $\hat\Delta(a)=\hat J(\text{không làm gì})-\hat J(a)$ (từ dry-run hoặc surrogate) cùng khoảng conformal $[\hat\Delta-\hat q,\ \hat\Delta+\hat q]$: ở mức `auto-with-shield` chỉ tự áp dụng khi **cận dưới** $\hat\Delta-\hat q\ge\delta_{\mathrm{act}}$ (biên lợi ích, **U**); nếu không thì hạ xuống `suggest` kèm nhãn “lợi ích chưa chắc chắn” (E-VAL-006 khi do tin cậy thấp). Đây là chính sách **bảo thủ có cơ sở thống kê** (độ phủ của khoảng là T; lựa chọn $\delta_{\mathrm{act}}$ là U) và không thay shield.

### 14.9 Điểm tin cậy, OOD, NIS và phát hiện đổi chế độ (REQ-F-36; KPI-15; EVT-VAL-02)

**Vị trí.** Điểm tin cậy $T_k\in[0,1]$ là **chỉ báo heuristic, tư vấn** (ADR-020): không phải xác suất đúng, không phải bảo đảm. Nó **điều chỉnh mức tự chủ** (F3, F4 ở §14.5) và độ lợi $m_k$ (§14.6); **an toàn vẫn do shield**. `MOD-VAL` tính $T_k$ sau mỗi bước (cùng cổng INV), ghi `DAT-VAL-02`, phát EVT-VAL-02; dưới $\theta_{\mathrm{low}}$ ⇒ E-VAL-006 (tư vấn, không dừng run).

#### 14.9.1 Thành phần và cách gộp

| Thành phần | Đại lượng $x_k$ | Xanh $g_k$ → Đỏ $\rho_k$ (khởi điểm, **U**; lưu ở `DAT-PRM-16`) | Có sẵn khi |
|---|---|---|---|
| Phân tán tập hợp | hệ số biến thiên $\mathrm{CV}=s_{\mathrm{ens}}/(\lvert\bar y\rvert+\epsilon)$ của KPI dự báo (≥ 5 thành viên) | 0.05 → 0.15 | có ensemble (P5+) |
| Khoảng cách OOD | $d^2$ Mahalanobis của ngữ cảnh | $\chi^2_{d}(0.95)\to\chi^2_{d}(0.99)$ | luôn (sau hiệu chuẩn) |
| Nhất quán lọc (T2) | tỉ số NIS $=\overline{\mathrm{NIS}}/m$ | 1.0 → 2.0 | có `MOD-DA` (T2) |
| Bảo toàn | $\max_ir_i$ (§13, đã chuẩn theo dung sai) | 0.1 → 1.0 | luôn |
| Tỉ lệ shield từ chối | tỉ lệ trong cửa sổ $W_v$ | 0.01 → 0.10 | từ P7 |
| Conformal | tỉ lệ bước cờ INF trong $W_\infty$ | 0.02 → 0.10 | có ACI (§14.8.5) |
| Đổi chế độ | CUSUM đang báo động? (0/1) | 0 → 1 | luôn (§14.9.4) |

$$b_k=\operatorname{clip}\Big(\frac{x_k-g_k}{\rho_k-g_k},\ 0,\ 1\Big),\qquad T=\min_{k\in\text{có sẵn}}\big(1-b_k\big)\quad(\text{“mắt xích yếu nhất”}),$$

và thành phần **không có** bị *loại khỏi* phép min (không coi là 0) nhưng được liệt kê là vắng trong `DAT-VAL-02`. Chọn $\min$ vì **minh bạch, đơn điệu, không có trọng số ẩn**, và báo được thành phần chi phối; trung bình có trọng số che lỗi đơn lẻ, tích thì quá khắt khe (đều là lựa chọn thiết kế, **U**).

**Ví dụ (C; mục K):**

| Thành phần | $x$ | $g$ | $\rho$ | $b$ |
|---|---|---|---|---|
| CV tập hợp | 0.090 | 0.050 | 0.150 | 0.400 |
| $d^2$ Mahalanobis ($d=3$) | 9.000 | 7.815 | 11.345 | 0.336 |
| tỉ số NIS | 1.300 | 1.000 | 2.000 | 0.300 |
| phần dư/dung sai | 0.250 | 0.100 | 1.000 | 0.167 |
| tỉ lệ shield từ chối | 0.020 | 0.010 | 0.100 | 0.111 |

$T=\min(1-b)=0.600$, thành phần chi phối: **CV tập hợp**. Ngưỡng điều hành khởi điểm $\theta_{\mathrm{low}}=0.5$, $\theta_{\mathrm{crit}}=0.3$, $\theta_{\mathrm{up}}=0.6$ (trễ chống chập chờn) — **U**. KPI-15 = tỉ lệ bước có $T\ge\theta_{\mathrm{low}}$. UI hiển thị **đèn + thành phần chi phối**, không hiển thị “xác suất đúng %” (REQ-N-23).

#### 14.9.2 Khoảng cách Mahalanobis và phân vị $\chi^2$

Với ngữ cảnh $x\in\mathbb R^d$, tập hiệu chuẩn cho $\hat\mu,\hat\Sigma$: $d^2(x)=(x-\hat\mu)^\top\hat\Sigma^{-1}(x-\hat\mu)$. Nếu dữ liệu trong-phân-phối là Gauss và $\mu,\Sigma$ biết trước thì $d^2\sim\chi^2_d$ (T). **Phân vị (C; mục I):**

| $d$ | 0.90 | 0.95 | 0.99 | 0.999 |
|---|---|---|---|---|
| 2 | 4.605 | 5.991 | 9.210 | 13.816 |
| 3 | 6.251 | 7.815 | 11.345 | 16.266 |
| 5 | 9.236 | 11.070 | 15.086 | 20.515 |
| 10 | 15.987 | 18.307 | 23.209 | 29.588 |
| 20 | 28.412 | 31.410 | 37.566 | 45.315 |

**Công suất phát hiện (C):** $d=3$, dịch chuyển 2σ (tham số lệch $\lambda=4$) tại $\chi^2_{0.95}=7.815$: công suất **0.3585**; dịch chuyển 3σ ($\lambda=9$): **0.7113** — OOD vừa phải dễ bị bỏ sót, nên Mahalanobis chỉ là *một* thành phần.

**Hiệu chỉnh khi $\mu,\Sigma$ ước lượng từ $n$ mẫu** (điểm mới độc lập với mẫu): $\dfrac{n(n-d)}{d\,(n^2-1)}\,d^2\sim F_{d,\,n-d}$ (T: Hotelling). Ngưỡng 5 % đúng và tỉ lệ báo động giả khi dùng nhầm $\chi^2$ (C):

| $n$ | ngưỡng đúng 5 % ($d=3$) | tỉ lệ báo động giả nếu dùng $\chi^2_{0.95}=7.815$ |
|---|---|---|
| 50 | 8.940 | 0.0752 |
| 100 | 8.345 | 0.0619 |
| 200 | 8.072 | 0.0558 |
| 1000 | 7.865 | 0.0511 |

**Giới hạn:** đặc trưng ngữ cảnh thực tế không Gauss, đuôi nặng, tự tương quan ⇒ thay phân vị $\chi^2$ bằng **phân vị thực nghiệm có conformal** (điểm $=d^2$, §14.8.2); chiều cao ($d\gtrsim100$) làm Mahalanobis suy yếu ⇒ giảm chiều trước (PCA ≤ 10–20 thành phần, hoặc khoảng cách $k$-láng giềng) (T/**U**).

#### 14.9.3 NIS (T2, khi có đồng hóa dữ liệu)

Với bộ lọc kiểu Kalman có đổi mới $\nu_k$ và hiệp phương sai $S_k$: $\mathrm{NIS}_k=\nu_k^\top S_k^{-1}\nu_k\sim\chi^2_m$ ($m$ = chiều đo) nếu bộ lọc **nhất quán** (T: Bar-Shalom et al. 2001). Kiểm theo cửa sổ: $\sum_{j=1}^{N}\mathrm{NIS}_j\sim\chi^2_{mN}$; với $m=2$, $N=10$ (20 bậc tự do), vùng hai phía 95 % là **[9.591, 34.170]** (C; mục I). Tổng trên cận trên ⇒ bộ lọc **quá tự tin** ($R$ hoặc $Q$ quá nhỏ, sai mô hình); dưới cận dưới ⇒ quá thận trọng.

#### 14.9.4 CUSUM cho phát hiện đổi chế độ

Với phần dư chuẩn hóa $z_k$ (trung bình 0, phương sai 1 trong trạng thái kiểm soát): $S_k=\max(0,\ S_{k-1}+z_k-\kappa)$, báo động khi $S_k\ge h$ (T: Page 1954). Xấp xỉ Siegmund cho độ dài chạy trung bình (T):

$$\mathrm{ARL}(\delta)\approx\frac{e^{-2Db}+2Db-1}{2D^2},\qquad D=\delta-\kappa,\quad b=h+1.166,\qquad \mathrm{ARL}_0=\mathrm{ARL}(0)\approx\frac{e^{2\kappa b}-2\kappa b-1}{2\kappa^{2}}.$$

Ở đây $\delta$ là độ dịch trung bình của $z_k$ (đơn vị σ); trong kiểm soát $\delta=0$ nên $D=-\kappa$. (Giới hạn $D\to0$, tức dịch chuyển đúng bằng $\kappa$, cho $\mathrm{ARL}\to b^{2}$; đây **không** phải $\mathrm{ARL}_0$.) Bản trên là CUSUM một phía (phát hiện tăng); phát hiện giảm cần chạy thêm bản đối xứng với $-z_k$, và $\mathrm{ARL}_0$ hai phía xấp xỉ một nửa giá trị một phía.

**Kết quả (C; mục H; mô phỏng không kiểm duyệt dữ liệu, 6000–20000 lần chạy):**

| $(\kappa,h)$ | $\mathrm{ARL}_0$ mô phỏng | $\mathrm{ARL}_0$ Siegmund | $\mathrm{ARL}_1(\delta=1)$ mô phỏng / Siegmund | $\mathrm{ARL}_1(\delta=2)$ mô phỏng / Siegmund |
|---|---|---|---|---|
| (0.5, 5.0) | 934.7 ± 12.0 | 938.2 | 10.41 / 10.34 | 4.00 / 3.89 |
| (0.5, 4.0) | 331.8 ± 4.1 | 338.1 | 8.39 / 8.34 | 3.34 / 3.22 |
| (0.25, 8.0) | 733.3 ± 9.3 | 737.8 | 11.40 / 11.33 | 5.21 / 5.07 |

**Thiết kế ngưỡng (một phía, $\kappa=0.5$; muốn $\mathrm{ARL}_0$ hai phía bằng giá trị dưới đây thì thiết kế mỗi phía với $\mathrm{ARL}_0$ gấp đôi):** $h=5.424$ cho $\mathrm{ARL}_0=1440$ (≈ 1 báo động giả/ngày ở bước 60 s), khi đó $\mathrm{ARL}_1=11.18$ (dịch 1σ) và 4.17 (2σ); $h=7.361$ cho $\mathrm{ARL}_0=10080$ (≈ 1 báo động giả/tuần), $\mathrm{ARL}_1=15.05$ và 5.46 (C). **Điều kiện:** $z_k$ độc lập, chuẩn hóa; với phần dư **tự tương quan**, $\mathrm{ARL}_0$ thực nhỏ hơn nhiều (báo động giả vón cục) ⇒ làm trắng (AR(1)) hoặc lấy mẫu thưa trước khi áp dụng. **Đại lượng giám sát:** phần dư dự báo KPI chuẩn hóa (điểm conformal), sai số dự đoán thưởng của Cortex, cờ INF/độ trôi $\alpha_t$ của ACI, CV tập hợp. Khi báo động: trần điểm tin cậy, yêu cầu hiệu chuẩn lại, hạ mức tự chủ, đặt lại LinUCB chiết khấu (§14.3). Chỉ báo sớm kiểu *chậm hồi phục tới hạn* (phương sai và tự tương quan bậc 1 tăng): §15.

### 14.10 Mô hình thay thế học được và world model (cầu nối nghiên cứu)

**Mục đích.** Simulator tốn kém (BM-SIM-02); tìm kiếm “nếu… thì…” cho Cortex/MPC cần nhanh hơn. **Surrogate** $\hat f_\psi$: (trạng thái tóm tắt, chuỗi hành động) → quỹ đạo KPI. **Quy tắc:** surrogate **không bao giờ** thay simulator ở bước nghiệm thu; đề xuất của Cortex được **xác minh bằng dry-run của simulator** ở shield ($\chi_5,\chi_6$) khi khả thi.

| Họ mô hình | Dùng cho | Nguồn | Điều kiện nhận (admission) | Nhãn/Trạng thái |
|---|---|---|---|---|
| GNN kiểu MeshGraphNets | dòng chảy/phân phối trên đồ thị đường, lưới điện, ống nước | T: Pfaff et al. 2021 | sai số L2 tương đối trên *kịch bản giữ lại* ≤ $\varepsilon_s$ (**U**: 5 %); độ phủ conformal trong dải Beta (§14.8.3); phần dư bảo toàn trong dung sai | T/**U** — Watch |
| Toán tử thần kinh (FNO, DeepONet) | trường độ sâu ngập 2D (T2) | T: Li et al. 2021; Lu et al. 2021 | như trên + không vi phạm INV-08/INV-09 khi dùng làm đầu vào | T/**U** — Watch |
| Mô hình bậc thấp (POD/DMD/Koopman) | tối ưu hóa nhiều lần gọi, MPC | T | như trên | T — Watch |
| World model không gian ẩn (họ JEPA) | **mục tiêu phụ** cho bộ mã hóa §14.2: dự đoán nhúng bước kế thay vì tái tạo trường | EV-017 (V-JEPA 2) | chỉ nhận nếu cải thiện chất lượng quyết định trong ablation (§14.7) | **Watch**; không phụ thuộc bắt buộc (AP-10) |

**Bốn lớp bảo vệ khi dùng surrogate:** (1) khoảng conformal của phần dư surrogate nhập vào độ bất định (xem §12.6, sai số mô hình kiểu Kennedy–O’Hagan: surrogate là một nguồn thiên lệch $\delta_\psi$ cộng thêm vào $\delta$ của simulator); (2) cổng OOD/CV (§14.9): ngoài miền thì **gọi simulator**; (3) **bảo toàn**: surrogate dự báo *thông lượng* và cập nhật bằng sơ đồ bảo toàn, hoặc chiếu lên đa tạp ràng buộc (INV-01, INV-08, INV-15…16) (T); (4) **tăng tốc đo được** ≥ 10× (**U**), nếu không thì không đáng độ phức tạp.

**Danh sách theo dõi nghiên cứu** (khớp [01 §10.7]; bài báo là *gợi ý*, không phải bằng chứng): V-JEPA 2 (EV-017, arXiv 2506.09985) → mục tiêu phụ dự đoán ẩn; CWM (EV-017, 2510.02387) → hỗ trợ dev-time, **không** runtime; Coconut/LCM (EV-017, 2412.06769 / 2412.08821) → suy luận/tóm tắt cấp khái niệm, **không** điều khiển; mô hình byte (EV-014, EV-015) → mã hóa log/telemetry; openai/math (EV-016) → tài liệu tham khảo, không nguồn công thức chưa kiểm. Mọi mục chỉ vào sản phẩm sau khi vượt ablation có kiểm soát.

### 14.11 Phối hợp đa ngành và lý thuyết trò chơi (liên kết với §4 và [20])

**Kiến trúc điều phối.** Có ba cách đặt Cortex so với các bộ điều khiển ngành: (a) *tập trung* (một chính sách điều mọi đòn bẩy) — tối ưu lý thuyết nhưng không thực tế về thông tin và thẩm quyền, và không gian hành động bùng nổ; (b) *phân tán có giá* — mỗi ngành tối ưu cục bộ theo giá bóng của tài nguyên chung; (c) **phân cấp (mặc định, U)** — bộ điều khiển ngành (quy tắc/MPC, đã có $\pi_0$) chạy vi mô, Cortex là **bộ điều phối** chỉ đặt tham số chung (ưu tiên, ngân sách, mục tiêu). Cách (c) thu nhỏ không gian hành động và khớp cách vận hành đô thị thật.

**Phân rã đối ngẫu cho tài nguyên chung (C; mục L).** Hai ngành cần $a=(6,4)$ đơn vị đội sửa chữa nhưng chỉ có $B=8$; chi phí $\sum_i(x_i-a_i)^2$. Mỗi ngành đáp ứng giá $\lambda$: $x_i(\lambda)=\max(0,\,a_i-\lambda/2)$; bộ điều phối cập nhật $\lambda\leftarrow[\lambda+\eta(\sum_ix_i-B)]_+$, $\eta=0.5$:

| $k$ | $\lambda_k$ | $x=(x_1,x_2)$ | $\sum x$ | $\lambda_{k+1}$ |
|---|---|---|---|---|
| 1 | 0.0000 | (6.0000, 4.0000) | 10.0000 | 1.0000 |
| 2 | 1.0000 | (5.5000, 3.5000) | 9.0000 | 1.5000 |
| 3 | 1.5000 | (5.2500, 3.2500) | 8.5000 | 1.7500 |
| 4 | 1.7500 | (5.1250, 3.1250) | 8.2500 | 1.8750 |
| 8 | 1.9844 | (5.0078, 3.0078) | 8.0156 | 1.9922 |

Nghiệm đúng $\lambda^\ast=2$, $x^\ast=(5,3)$, chi phí 2; sai số $\lambda$ giảm một nửa mỗi vòng ($\lambda_{k}=2(1-2^{-k})$, vì $\lambda_{k+1}=(1-\eta)\lambda_k+\eta(\sum a-B)$). Giá bóng $\lambda^\ast$ còn là **giá trị biên** của một đơn vị tài nguyên — đầu vào cho phân tích chi phí–lợi ích ([20 §7]). Bài toán lồi tổng quát cần bước giảm dần (T).

**Công bằng.** Chỉ số Jain $J(x)=\dfrac{(\sum_ix_i)^2}{n\sum_ix_i^2}$ (T: Jain–Chiu–Hawe 1984). Với tỉ lệ dịch vụ ba vùng $x=(0.9,0.8,0.4)$: $\sum x=2.10$, $\sum x^2=1.61$, $J=0.9130$, nhưng **min-share = 0.40** (C) — $J$ cao che giấu vùng thiệt nhất, nên báo cáo **cả hai** (ADR-049). Quy tắc chia khi thiếu hụt (tỉ lệ, chia đều có chặn, chia thiệt đều có chặn) ở [20 §8].

**Trò chơi đầu tư dự phòng (mô hình cách điệu, U).** Hai nhà vận hành đối xứng chọn mức dự phòng $b_i$; lợi ích $B_i=\beta(b_i+\epsilon\,b_j)-\tfrac c2b_i^2$, trong đó $\epsilon\in[0,1]$ là *ngoại ứng dương* (dự phòng của $j$ giúp $i$ qua phụ thuộc chéo). Cân bằng Nash: $b^{\mathrm N}=\beta/c$; tối ưu xã hội: $b^{\mathrm S}=\beta(1+\epsilon)/c$; tỉ lệ $b^{\mathrm N}/b^{\mathrm S}=1/(1+\epsilon)$. Với $\beta=10$, $c=5$, $\epsilon=0.5$ (C; mục P): $b^{\mathrm N}=2$, $b^{\mathrm S}=3$, phúc lợi 40 so với 45 (**mất 11.11 %**); **trợ cấp Pigou** $s=\beta\epsilon=5$ đưa $b$ về 3. Ý nghĩa: các ngành *đầu tư dự phòng thấp hơn mức tối ưu xã hội* khi phụ thuộc chéo tạo ngoại ứng dương ⇒ công cụ chính sách (chuẩn bắt buộc, trợ cấp) và là một đòn bẩy mô phỏng được ở gói kinh tế ([20 §7]). Các khung khác: Stackelberg, Bayesian, Shapley, mean-field ở §4 và [01 §10.6]; MARL kiểu CTDE (huấn luyện tập trung, thực thi phân tán; T: QMIX) là mở rộng tùy chọn của giai đoạn C (**U**).

### 14.12 Móc kiểm thử, trạng thái kiểm chứng và điểm còn mở

| # | Test | Kiểm điều gì | Tiêu chí đạt | Mục |
|---|---|---|---|---|
| 1 | TST-UNIT-15 | không gian hành động và shield: mask, biên, bảy kiểm tra | mọi ca xanh qua, mọi ca đỏ bị chặn | §14.1.3, §14.5 |
| 2 | TST-AI-01 | shield chặn đề xuất vi phạm $\chi_1,\dots,\chi_7$ | 100 % ca đỏ bị chặn; 0 ca xanh bị chặn nhầm | §14.5 |
| 3 | TST-AI-02 | fallback khi chèn timeout/lỗi | $\pi_0$ được áp dụng ≤ 1 bước; run không dừng | §14.5 |
| 4 | TST-AI-03 | ablation so với bandit | quy tắc quyết định §14.7 (5 điều kiện) | §14.7 |
| 5 | TST-AI-07 | giải thích: lý do + tham chiếu bằng chứng cho mỗi đề xuất | LinUCB: phân rã $\hat\theta_a\odot x$ và cận; GNC: gán thuộc tính nhãn “hậu nghiệm”; mọi `evidence_ref` phân giải được | REQ-F-34 |
| 6 | TST-AI-08 | sàn dịch vụ đa ngành và mask đòn bẩy (ADR-052) | hành động hạ nút thiết yếu dưới sàn bị chặn ở $\chi_5$; gói tắt ⇒ đòn bẩy bị mask | §14.1.3, §14.5 |
| 7 | TST-AI-09 | bộ mã hóa đồ thị dị thể: schema, đẳng biến hoán vị, gói vắng mặt | hoán vị nhãn nút không đổi đầu ra (rtol $10^{-6}$); gói vắng không gây lỗi; kiểu lạ ⇒ lỗi hợp đồng | §14.2 |
| 8 | TST-VAL-07 | độ phủ conformal, ACI, tin cậy | $\hat c\ge1-\alpha-2\,\mathrm{sd}_{\mathrm{tot}}$; ACI trong cận bảo đảm; cờ INF ⇒ $T$ đỏ | §14.8–§14.9 |

**Trạng thái kiểm chứng của §14.**

| Mục | Công thức/khẳng định | Nhãn | Ghi chú |
|---|---|---|---|
| LinUCB, Thompson | cập nhật, UCB, xác suất vượt | T | số ví dụ: C (mục A) |
| Hối tiếc mô phỏng | bảng §14.3 | C | chỉ hiệu lực cho môi trường tuyến tính, tĩnh đã nêu |
| CMDP–LP, Lagrange, primal–dual | nghiệm $p^\ast$, $\lambda^\ast$, hội tụ trung bình | T; số: C | last iterate không hội tụ (C) |
| R-GCN | tầng truyền thông điệp | T; số: C | không thử trên dữ liệu thành phố |
| GNC, dẻo ba yếu tố | cấu trúc ô, quy tắc $\omega$ | **giả thuyết** (U) | số học: C; BIBO: T |
| Shield | định nghĩa $\mathcal A_{\mathrm{safe}}$, mệnh đề phạm vi | T/định nghĩa | an toàn *tương đối với simulator* |
| Conformal chia tách, Beta | bảo đảm, phân phối độ phủ | T; số: C | Monte Carlo khớp |
| $\mathrm{sd}_{\mathrm{tot}}$ | hai nguồn biến thiên | T; số: C | xác nhận Monte Carlo |
| ACI | cận bảo đảm, thí nghiệm dịch chuyển | T; số: C | “cắt” vi phạm cận (C) |
| Mahalanobis, Hotelling, NIS | phân vị, ngưỡng đúng, vùng hai phía | T; số: C | giả thiết Gauss là xấp xỉ |
| CUSUM–Siegmund | ARL | T; số: C | giả thiết phần dư độc lập |
| Điểm tin cậy $T=\min(1-b)$ | cách gộp, ngưỡng | **heuristic** (ADR-020) | ngưỡng U, lưu ở `DAT-PRM-16` |
| Surrogate (admission) | $\varepsilon_s$, tăng tốc ≥ 10× | **U** | đo ở P7 |
| Phân rã đối ngẫu, Jain | bảng §14.11 | T; số: C | – |
| Trò chơi đầu tư dự phòng | $b^{\mathrm N},b^{\mathrm S}$, phúc lợi | cách điệu; số: C | không hiệu chuẩn theo Hà Nội |

**Điểm còn mở (U) phải đóng trước G3:** $\alpha$ và $v$ tinh chỉnh (§14.3); $n_{\mathrm{dec}}$, thời hạn 2 s, $H$ (§14.1.4); $L$ tầng, $d$ (§14.2); $f_{\max}$, $m_{\min}/m_{\max}$, $\omega_{\max}$, $\gamma_e$, $\eta$ (§14.6); $\delta_{\min}$, $m_{ni}$, $z$ (§14.7–§14.8); $\gamma$ ACI, $W_\infty$, $f_\infty$ (§14.8); ngưỡng $g_k,\rho_k,\theta$ (§14.9); $\varepsilon_s$ (§14.10). Mọi giá trị chốt phải đi qua `DAT-PRM-16` hoặc model manifest, kèm nguồn đo (E-DAT-005 nếu thiếu).


---

## 15. Khả năng phục hồi và lý thuyết mạng (KPI-11/12/24/25 ở `MOD-MET`; phân tích ngoại tuyến; P4–P6, mở rộng P11–P13)

**Phạm vi.** Mục này là **nơi duy nhất** định nghĩa toán cho: đo khả năng phục hồi (§15.2) và chỉ số tổng hợp đa ngành (§15.3); xếp hạng độ trọng yếu bằng betweenness và mô phỏng cascade (§15.4); độ bền cấu trúc của mạng — thấm, k-core, mạng phụ thuộc lẫn nhau (§15.5–§15.7); khuếch tán trên mạng (§15.8); cảnh báo sớm chậm hồi phục tới hạn (§15.9); khả năng sống sót (§15.10). **Không** lặp lại: động lực cascade (Motter–Lai, $R_c(t)$) ở §8.4–§8.5 và §9.3; sai số mô hình, Monte Carlo, CRN ở §12; CUSUM và conformal ở §14.8–§14.9; mô hình phụ thuộc giữa các ngành (Sector Pack) ở [20 §1]. **Yêu cầu và quyết định:** REQ-F-19, REQ-N-23, ADR-041, ADR-043, ADR-047, ADR-049, ADR-050. **KPI:** KPI-08, KPI-11, KPI-12, KPI-24, KPI-25. **Bất biến liên quan:** INV-19, INV-20. **Bằng chứng kiểm chứng online:** EV-061…EV-069 (định nghĩa ở [14]).

**Ba nguyên tắc đọc.** (i) Lý thuyết mạng ở đây là **sàng lọc và đối chứng**, không thay cho mô phỏng cascade có tải, sức chứa và trễ: nó cho biết *cấu trúc* dễ vỡ ở đâu, không cho biết *Hà Nội* sẽ mất bao nhiêu. (ii) Công thức đóng chỉ đúng với mạng ngẫu nhiên không tương quan; **mạng đường là mạng không gian có nhiều chu trình ngắn** nên phải đo bằng mô phỏng trên chính đồ thị (§15.5 định lượng độ lệch). (iii) Số trong ví dụ là đầu ra `calc15_resilience.py` (nhãn **C**); công thức đã tra nguồn nhãn **W** (kèm EV); công thức giáo trình nhãn **T**; chọn tham số chưa đo nhãn **U**. **Dữ liệu và quyền xem:** xếp hạng trọng yếu của tài sản thật là *kết quả lỗ hổng*, chỉ ROLE-PLANNER trở lên xem (ADR-050); kho mã chỉ chứa dữ liệu tổng hợp hoặc nguồn mở.

| Chủ đề | Dùng để | Chủ sở hữu (đề xuất; chốt ở [10]) | Pha | Đầu ra |
|---|---|---|---|---|
| Tam giác phục hồi, $R$, TTR | so sánh can thiệp, báo cáo thiên tai | `MOD-MET` (pos 15) | P4 | KPI-11, KPI-12 |
| Chỉ số tổng hợp đa ngành và sàn dịch vụ | đánh giá kịch bản nhiều ngành | `MOD-MET` đọc $\varphi_s$ ([20 §1]) | P13 | KPI-25 |
| Betweenness, điểm rủi ro hệ thống | gợi ý điểm “đáng thử nhất” cho kịch bản N−1 | tác vụ ngoại tuyến của `MOD-NET` + `MOD-UQ` (**U**) | P5 | bảng xếp hạng |
| Thấm, k-core, mạng phụ thuộc | sàng lọc cấu trúc, đối chứng cascade | tác vụ ngoại tuyến (`tools/`; **U**) | P5, P11 | đường $S(f)$, $p_c$ |
| $R_c(t)$ và quy mô cascade | cảnh báo lan truyền | `MOD-IMP` (§8.5) | P3, P10, P11 | KPI-24 |
| SI/SIR trên mạng | đối chứng belief (§4.5.3) và dịch ([20 §6]) | `MOD-POP`, `MOD-HLT` | P6, P12 | – |
| Chậm hồi phục tới hạn | cờ cảnh báo sớm (cố vấn) | `MOD-VAL` / `MOD-STR` | P7, P13 | cờ EWS → §14.9 |
| Viability | thời hạn an toàn, cỡ dự trữ | công cụ ngoại tuyến (**U**) | P10+ | – |

### 15.1 Ký hiệu

$P(t)$ hiệu năng của hệ (hoặc ngành) tại thời điểm $t$; $P_b(t)$ hiệu năng của **run đối chứng cặp** cùng seed (§12.7); $\varphi_s(t)\in[0,1]$ mức dịch vụ ngành $s$ ([20 §1]); $[t_0,t_0+T]$ cửa sổ đánh giá; $G=(V,E)$ đồ thị, $n=\lvert V\rvert$, $m=\lvert E\rvert$; $\sigma_{st}$ số đường ngắn nhất từ $s$ đến $t$; $\langle k\rangle,\langle k^2\rangle$ mô-men bậc 1 và 2 của phân phối bậc; $\kappa=\langle k^2\rangle/\langle k\rangle$.

### 15.2 Phục hồi: tam giác Bruneau, $R$ và thời gian phục hồi (KPI-11, KPI-12)

**Khung (W; EV-066).** Bruneau và cs. (2003) định nghĩa suy giảm khả năng phục hồi của cộng đồng là $R_L=\int_{t_0}^{t_1}[100-Q(t)]\,dt$, với $Q(t)\in[0,100]$ là chất lượng hạ tầng (100 = không suy giảm, 0 = mất dịch vụ), thảm họa xảy ra tại $t_0$ và phục hồi hoàn toàn tại $t_1$; bốn thuộc tính **robustness, redundancy, resourcefulness, rapidity** và bốn chiều **kỹ thuật, tổ chức, xã hội, kinh tế (TOSE)**. Dự án chuẩn hóa $Q$ theo đường cơ sở cặp:

$$R=\frac{\int_{t_0}^{t_0+T}P(t)\,dt}{\int_{t_0}^{t_0+T}P_b(t)\,dt},\qquad \rho_{\min}=\min_{t\in[t_0,t_0+T]}\frac{P(t)}{P_b(t)},\qquad \mathrm{TTR}_\theta=\min\Big\{\tau\ge0:\ P(t)\ge\theta\,P_b(t)\ \ \forall t\in[t_0+\tau,\,t_0+T]\Big\}.$$

Khi $P_b\equiv P_0$ hằng, $R=\frac{1}{P_0T}\int P\,dt$ — đúng định nghĩa KPI-11 ($R=\int P/(P_0T)$); và $R=1-R_L/(100\,T)$ nếu $Q=100\,P/P_0$. **KPI-12** là $\mathrm{TTR}_\theta$ với $\theta=0.95$ (**U**), báo bằng phút, định nghĩa là *phục hồi bền vững* (không tính lần chạm ngưỡng thoáng qua). Nếu đến hết cửa sổ vẫn chưa phục hồi thì giá trị bị **kiểm duyệt** và phải ghi “$>T$”, không ghi $T$.

```text
procedure RESILIENCE_METRICS(P[0..n], Pb[0..n], dt, θ):
   R      ← trapezoid(P, dt) / trapezoid(Pb, dt)                   # cùng lưới thời gian, cùng cửa sổ
   ρ_min  ← min_i P[i] / Pb[i]
   bad    ← { i : P[i] < θ·Pb[i] }
   TTR    ← (bad = ∅) ? 0 : ( max(bad) = n ? CENSORED : (max(bad)+1)·dt )
   return (R, ρ_min, TTR)                                          # luôn báo cả bộ ba
```

**Ví dụ (C; mục A, $T=8$ h, hiệu năng rơi tức thì về 0.5 tại $t_0$):**

| Dạng phục hồi | $P/P_b$ theo $t$ | $R$ | $\rho_{\min}$ | $\mathrm{TTR}_{0.95}$ |
|---|---|---|---|---|
| tuyến tính trong 4 h | $0.5+0.5\,t/4$ với $t<4$ | 0.8750 | 0.50 | 3.600 h |
| mũ, $\tau=2$ h | $1-0.5\,e^{-t/\tau}$ | 0.8773 | 0.50 | 4.605 h |

Công thức đóng khớp số: $R_{\mathrm{lin}}=1-\frac{\tfrac12\cdot4\cdot0.5}{8}=0.875$, $R_{\exp}=1-\frac{0.5\,\tau\,(1-e^{-T/\tau})}{T}=0.87729$, $\mathrm{TTR}_{\exp}=\tau\ln10=4.6052$ h. **Bài học:** hai đường phục hồi cho $R$ chênh 0.3 % nhưng $\mathrm{TTR}$ chênh 28 % — $R$ là tích phân nên che độ sâu và độ chậm; luôn báo **bộ ba** $(R,\rho_{\min},\mathrm{TTR})$.

| Thuộc tính (EV-066) | Đo trong mô phỏng bằng | Nguồn |
|---|---|---|
| Robustness | $\rho_{\min}$ | độ sâu suy giảm: §8.2 (IMP), [20 §3] (fragility) |
| Redundancy | KPI-08 (tỉ lệ cặp OD còn nối), dự trữ công suất | §15.4–§15.5 |
| Resourcefulness | giới hạn nguồn lực sửa chữa (đội, vật tư) | [20 §3], [20 §9] |
| Rapidity | $\mathrm{TTR}_\theta$; tốc độ phục hồi $(\theta-\rho_{\min})/\mathrm{TTR}_\theta$ (**U**) | hysteresis §8.3 |
| TOSE | kỹ thuật = `HYD`/`IMP`/`PWR`; tổ chức = `INT`/Cortex/`EMG`; xã hội = `POP`/`HLT`; kinh tế = `ECO` | [01 §5] |

**Quy tắc báo cáo.** (1) Cửa sổ $T$ cố định theo kịch bản **trước** khi chạy, không chọn theo kết cục. (2) $P_b$ lấy từ run đối chứng cùng seed (CRN, §12.7), không dùng hằng số nếu đường cơ sở có chu kỳ ngày. (3) Ba số đều báo trung bình ensemble ± KTC (§12.4); hiệu so với đối chứng báo bằng KTC cặp. (4) $R$ **không** là xác suất; $R>1$ hợp lệ khi can thiệp tốt hơn đường cơ sở. (5) Run `degraded` (§13.3.5) không dùng làm đối chứng. (6) Số liệu phục hồi chỉ có nghĩa trong miền hợp lệ của từng module (REQ-N-23).

### 15.3 Chỉ số tổng hợp đa ngành và sàn dịch vụ (KPI-25)

$$R_{\mathrm{comp}}=\sum_{s}w_s R_s,\quad \sum_sw_s=1,\qquad P_{\mathrm{comp}}(t)=\sum_sw_s\,\varphi_s(t),$$

với trọng số $w_s$ là **chính sách của người lập kế hoạch** (ADR-049), luôn báo kèm thành phần. Ví dụ đồ chơi (C; mục A): điện hồi phục tuyến tính 0.5→1 trong 4 h; nước theo điện **trễ 1 h** (bể chứa); viễn thông theo điện sau **3 h** (ắc quy); $w=(0.5,\,0.3,\,0.2)$; $T=8$ h (các trễ là minh họa, giá trị thật lấy từ [20 §1], **U**).

| Ngành | $R_s$ | $\min\varphi_s$ | $\mathrm{TTR}_{0.95}$ |
|---|---|---|---|
| điện | 0.8750 | 0.500 | 3.600 h |
| nước | 0.8750 | 0.500 | 4.600 h |
| viễn thông | 0.9922 | 0.875 | 3.600 h |
| tổng hợp | 0.8984 | 0.6625 | 3.900 h |

$R_{\mathrm{comp}}=0.5\cdot0.875+0.3\cdot0.875+0.2\cdot0.99219=0.898437$ trong khi ngành yếu nhất có $R_{\min}=0.875$. **Cạm bẫy:** nếu sàn dịch vụ của nước là 0.6 (ví dụ cấp cho bệnh viện) thì nước vi phạm ($\min\varphi=0.50<0.60$) dù $R_{\mathrm{water}}=0.875$ trông ổn. Tích phân là **bù trừ được** (ngành tốt bù ngành xấu); sàn là **không bù trừ**. **Quy tắc:** KPI-25 luôn đi cùng (a) bảng thành phần $(R_s,\rho_{\min,s},\mathrm{TTR}_s)$, (b) cờ vi phạm sàn từng ngành — cùng ngưỡng với kiểm tra $\chi_5$ của shield (§14.5), (c) nguồn gốc trọng số; **không** xếp hạng phương án chỉ theo KPI-25 mà so sánh theo mặt Pareto các thành phần (§11.5).

### 15.4 Độ trọng yếu: betweenness (Brandes) và điểm rủi ro hệ thống

**Định nghĩa (T; Freeman 1977).** $g(v)=\sum_{s\ne v\ne t}\sigma_{st}(v)/\sigma_{st}$; với đồ thị vô hướng cộng theo cặp không có thứ tự (chia 2 so với cộng theo cặp có thứ tự) và chuẩn hóa bằng $(n-1)(n-2)/2$. Betweenness cạnh định nghĩa tương tự.

**Thuật toán Brandes (W; EV-065).** Dùng $O(n+m)$ bộ nhớ; thời gian $O(nm)$ (không trọng số) và $O(nm+n^2\log n)$ (có trọng số). Với nguồn $s$, phụ thuộc $\delta_s(v)=\sum_{w:\,v\in\mathrm{Pred}_s(w)}\frac{\sigma_{sv}}{\sigma_{sw}}\big(1+\delta_s(w)\big)$ và $g(v)=\sum_{s\ne v}\delta_s(v)$.

```text
procedure BRANDES(G):
   g[v] ← 0 for all v
   for each source s:
      S ← empty stack ; Pred[w] ← empty list ; σ[·] ← 0 ; σ[s] ← 1 ; d[·] ← −1 ; d[s] ← 0 ; Q ← queue(s)
      while Q not empty:
         v ← dequeue(Q) ; push v onto S
         for each neighbour w of v:
            if d[w] < 0 : d[w] ← d[v] + 1 ; enqueue(Q, w)
            if d[w] = d[v] + 1 : σ[w] ← σ[w] + σ[v] ; append v to Pred[w]
      δ[·] ← 0
      while S not empty:
         w ← pop(S)
         for v in Pred[w] : δ[v] ← δ[v] + (σ[v]/σ[w])·(1 + δ[w])
         if w ≠ s : g[w] ← g[w] + δ[w]
   if G undirected : g[·] ← g[·]/2
   return g
```

**Ví dụ (C; mục B).** Đồ thị 7 nút: hai tam giác $\{0,1,2\}$ và $\{4,5,6\}$ nối qua nút cầu 3 (cạnh $2$–$3$, $3$–$4$):

| Nút | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| $g$ (thô) | 0 | 0 | 8 | 9 | 8 | 0 | 0 |
| $g$ (chuẩn hóa, chia 15) | 0 | 0 | 0.5333 | 0.6000 | 0.5333 | 0 | 0 |

Nút 3 nằm trên 9 cặp ($3\times3$ giữa hai tam giác); nút 2 và 4 mỗi nút 8 cặp. Với nguồn $s=0$: $\sigma\equiv1$, khoảng cách $(0,1,1,2,3,4,4)$, phụ thuộc $\delta=(6,0,4,3,2,0,0)$ (nút 2 gánh 4 đích $\{3,4,5,6\}$). Cạnh $2$–$3$ và $3$–$4$ mỗi cạnh tách $3\times4=12$ cặp. Đồ thị vòng 4 nút có hai đường ngắn nhất cho cặp đối diện nên mỗi nút $g=0.5$. So với đếm vét cạn: sai khác lớn nhất **0.0** ở cả hai ví dụ.

**Biến thể có trọng số cầu OD (C; mục J).** Thay “1” bằng nhu cầu $D_{sw}$ trong đệ quy: $\delta_s(v)=\sum_{w}\frac{\sigma_{sv}}{\sigma_{sw}}\big(D_{sw}+\delta_s(w)\big)$ cho betweenness có trọng số cặp $\sum_{s,t}D_{st}\sigma_{st}(v)/\sigma_{st}$. Kiểm tra: trọng số OD ngẫu nhiên đối xứng trên đồ thị 7 nút (sai khác 0.0) và đồ thị ngẫu nhiên 40 nút, 70 cạnh (sai khác lớn nhất $3.6\times10^{-14}$); trọng số bằng 1 tái tạo đúng Brandes chuẩn. Đây là biến thể **đề xuất** cho xếp hạng theo dòng cầu (**U** về giá trị thực dụng; **C** về tính đúng).

**Chi phí và lấy mẫu.** Với đồ thị cỡ **giả định** $n=40\,000$, $m=100\,000$ (ASM, **không** phải dữ liệu Hà Nội): đúng $nm=4.0\times10^{9}$ lượt quét cạnh; ước lượng theo $k$ nguồn trụ (pivot) là $\hat g(v)=\frac nk\sum_{s\in\text{pivots}}\delta_s(v)$ (không chệch; phương sai giảm theo $1/k$ — T), chi phí $km$:

| $k$ (pivot) | $km$ | rẻ hơn đúng |
|---|---|---|
| 64 | $6.4\times10^{6}$ | 625 lần |
| 256 | $2.56\times10^{7}$ | 156.2 lần |
| 1024 | $1.02\times10^{8}$ | 39.1 lần |

**Giới hạn của betweenness.** Chỉ tính đường ngắn nhất (theo bước hoặc thời gian tự do), bỏ qua sức chứa, tắc nghẽn và tái định tuyến; không xét nhu cầu trừ biến thể trên; là thước đo **cấu trúc**. Dùng làm bộ lọc ban đầu, không làm kết luận.

**Điểm rủi ro hệ thống (v2 §10.5; cảm hứng DebtRank — T).** $\mathrm{CS}(v)=\mathbb E[\text{quy mô mất chức năng}\mid v\text{ hỏng đầu tiên}]$, ước lượng bằng Monte Carlo trên mô hình cascade của §8.4 hoặc [20 §1] với tham số bất định (hệ số dự phòng $\alpha$, độ trễ phản ứng…). Số chạy mỗi ứng viên theo §12.4; sai số chuẩn $\mathrm{SE}=s/\sqrt N$.

```text
procedure CRITICALITY_SCREEN(G, cascade_model, K, N, seed):
   C ← top-K nodes by g(v)  ∪  top-K nodes by load/capacity ratio          # tránh bỏ sót nút ít betweenness nhưng tải nặng (U)
   for v in C:
      for r in 1..N:
         θ_r ← sample uncertain parameters using RNG stream keyed ("crit", v, r)     # DAT-PRM-15, tất định
         L_r ← CASCADE(G, initial_failure = v, params = θ_r)                          # §8.4 hoặc [20 §1]
      CS[v] ← mean(L_r) ; SE[v] ← sd(L_r)/sqrt(N)
   return ranking by CS with intervals CS ± 1.96·SE                                    # chỉ ROLE-PLANNER+ (ADR-050)
```

Chi phí $=\lvert C\rvert\cdot N\cdot t_{\text{cascade}}$. Kết quả luôn gắn nhãn “mô hình cấu trúc, tham số **U**”, không phải dự báo (ADR-047).

### 15.5 Thấm (percolation): công thức, kiểm chứng và giới hạn với mạng đường

**Công thức (W; EV-063).** Mạng cấu hình có giant component khi $\kappa=\langle k^2\rangle/\langle k\rangle>2$ (Molloy–Reed). Khi loại ngẫu nhiên một tỉ lệ nút $f$, giant component biến mất tại

$$f_c=1-\frac{1}{\kappa_0-1},\qquad \kappa_0=\frac{\langle k^2\rangle_0}{\langle k\rangle_0}\ \text{(tính trên phân phối bậc ban đầu)}.$$

Với phân phối luật lũy thừa $2<\gamma<3$, $\kappa_0$ phân kỳ theo giới hạn bậc lớn nhất nên $f_c\to1$ (mạng vô hạn không có chuyển pha khi hỏng ngẫu nhiên). Kết quả kinh điển: mạng không thang đo bền với hỏng ngẫu nhiên nhưng mong manh với tấn công có chủ đích vào hub (T; Albert–Jeong–Barabási 2000; chưa tra lại trong phiên này).

| Đầu vào | $\kappa$ | $f_c$ |
|---|---|---|
| $\kappa=3$ | 3 | 0.5000 |
| $\kappa=4$ | 4 | 0.6667 |
| $\kappa=5$ (Poisson, $\langle k\rangle=4$) | 5 | 0.7500 |
| $\kappa=20$ | 20 | 0.9474 |
| Poisson $\langle k\rangle=z$ | $z+1$ | $1-1/z$ |
| luật lũy thừa $\gamma=2.5$, $k_{\min}=2$, $K=10^2$ | 12.45 | 0.9127 |
| nt., $K=10^3$ | 39.25 | 0.9739 |
| nt., $K=10^4$ | 124.06 | 0.9919 |
| nt., $K=10^5$ | 392.26 | 0.9974 |
| luật lũy thừa $\gamma=3.5$, $K=10^2$ | 4.15 | 0.6821 |
| nt., $K=10^5$ | 4.70 | 0.7300 |

**Kiểm chứng mô phỏng (C; mục C).** Đồ thị ER, $N=10^5$, $\langle k\rangle=4$ ($f_c=0.75$). Phần giant so với $N$ ban đầu, lý thuyết $S=(1-f)\,g$ với $g=1-e^{-z(1-f)g}$:

| $f$ | $S$ mô phỏng | $S$ lý thuyết |
|---|---|---|
| 0.50 | 0.3973 | 0.3984 |
| 0.60 | 0.2553 | 0.2568 |
| 0.70 | 0.0902 | 0.0941 |
| 0.75 | 0.0128 | 0 (hiệu ứng kích thước hữu hạn) |
| 0.80 | 0.0006 | 0 |

**Mạng đường không phải mạng cấu hình (C).** Với lưới vuông $128\times128$ (mỗi nút bậc 4), loại nút ngẫu nhiên là thấm nút (site percolation); xác suất tồn tại cụm nối đỉnh–đáy (400 lần mỗi mức):

| $p=1-f$ | 0.55 | 0.57 | 0.58 | 0.59 | 0.60 | 0.61 | 0.63 |
|---|---|---|---|---|---|---|---|
| $P(\text{nối})$ | 0.000 | 0.065 | 0.182 | 0.415 | 0.695 | 0.868 | 0.995 |

Nội suy $P=0.5$ tại $p=0.5930$ (giá trị số trong tài liệu: $p_c\approx0.5927$, T), tức tỉ lệ loại tới hạn $f_c\approx0.407$. Dự báo kiểu cây (cấu hình, $\kappa=4$) là $f_c=0.667$: **đánh giá quá cao độ bền khoảng 64 %** vì bỏ qua chu trình ngắn và tương quan không gian. Mạng đường còn có bậc bị chặn (hầu như $\le5$–6) nên không có hub kiểu luật lũy thừa. **Quy tắc:** công thức $f_c$ chỉ dùng để *sàng lọc nhanh và làm test đối chứng*; số báo cáo cho Hà Nội phải đến từ quét thấm trên đồ thị thật:

```text
procedure PERCOLATION_SCAN(G, strategy, f_grid, R, seed):
   for each f in f_grid:
      for r in 1..R:
         removed ← REMOVE(G, strategy, f, rng stream ("perc", strategy, f, r))   # strategy ∈ {random, flood_prone_first, betweenness_targeted}
         S[f][r]   ← |largest component| / n
         KPI08[f][r] ← share of OD pairs still connected
   return mean and CI per f over r (CRN: cùng chuỗi ngẫu nhiên giữa các chiến lược để so cặp)
```

### 15.6 k-core

**Định nghĩa.** $k$-core là đồ thị con cực đại có bậc nhỏ nhất $\ge k$; số lõi $c(v)$ là $k$ lớn nhất sao cho $v$ thuộc $k$-core. Tách lõi bằng cách bóc dần nút bậc nhỏ nhất, thời gian $O(m)$ (W; EV-069, thuật toán Batagelj–Zaveršnik). Ví dụ (C; mục D) — $K_4$ trên $\{0,1,2,3\}$, tam giác $\{4,5,6\}$ nối nút 3–4, hai nút treo 7 (nối 6) và 8 (nối 0):

| Nút | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| $c(v)$ | 3 | 3 | 3 | 3 | 2 | 2 | 2 | 1 | 1 |
| $c(v)$ sau khi loại nút 0 | – | 2 | 2 | 2 | 2 | 2 | 2 | 1 | 0 |

Loại **một** nút (11.1 % số nút) làm 3-core (4 nút) biến mất hoàn toàn. Hai ghi chú: (i) đồ thị phẳng có nút bậc $\le5$ nên độ suy biến $\le5$ (T), tức số lõi cực đại của mạng đường (gần phẳng) $\le5$ — $k$-core ít thông tin cho mạng đường, đáng dùng hơn cho đồ thị phụ thuộc/viễn thông có bậc phân tán; (ii) với đồ thị ngẫu nhiên, sụp đổ $k$-core ($k\ge3$) là gián đoạn (T; Dorogovtsev–Goltsev–Mendes 2006, chưa tra lại trong phiên này).

### 15.7 Mạng phụ thuộc lẫn nhau (Buldyrev) và nối với Sector Pack

**Mô hình (W; EV-061).** Hai mạng $A$, $B$, mỗi nút của $A$ phụ thuộc đúng một nút của $B$ và ngược lại; nút chỉ sống nếu thuộc giant component *của mạng mình* và nút phụ thuộc còn sống. Sau khi loại $1-p$ nút của $A$, cascade lặp tới điểm dừng; thành phần liên thông tương hỗ $x$ thỏa $x=p\,p_A\!\big(p\,p_B(x)\big)$ (Eq. 14 của bài báo). Với hai mạng ER cùng bậc trung bình $a=\langle k\rangle$ ta có phương trình điểm bất động

$$x=p\,\big(1-e^{-a x}\big)^{2}\quad(\text{đã đối chiếu với 3 con số công bố; C}),$$

có nghiệm khác không khi đường cong tiếp xúc: $e^{y}-1=2y$ với $y=ax$, cho $y_c=1.25643$, $p_c\,a=y_c/(1-e^{-y_c})^2=2.45541$, $f_c=e^{-y_c}=0.28467$, $x_c=1.2564/a$ — trùng với giá trị công bố $p_c=2.4554/a$, $f_c=0.28467$, $P_\infty=1.2564/a$. **Lưu ý nguồn:** phần tóm tắt của bản preprint ghi $\langle k\rangle_c=2.445$, lệch với thân bài (2.4554) và chú thích Hình 4; dùng giá trị thân bài (đã khớp tính toán).

| $\langle k\rangle$ | $p_c$ đơn lẻ | tối đa loại được | $p_c$ phụ thuộc | tối đa loại được | giant tương hỗ tại $p_c$ |
|---|---|---|---|---|---|
| 3 | 0.3333 | 0.667 | 0.8185 | 0.182 | 0.4188 |
| 4 | 0.2500 | 0.750 | 0.6139 | 0.386 | 0.3141 |
| 6 | 0.1667 | 0.833 | 0.4092 | 0.591 | 0.2094 |
| 10 | 0.1000 | 0.900 | 0.2455 | 0.754 | 0.1256 |

Hai mạng phụ thuộc chịu được ít hơn nhiều (ví dụ $\langle k\rangle=4$: 38.6 % so với 75 %) và chuyển pha là **gián đoạn**: giant tương hỗ nhảy từ 0.314 về 0. **Kiểm chứng mô phỏng (C; mục E)** — $N=50\,000$, $\langle k\rangle=4$, 3 lần chạy mỗi mức:

| $p$ | giant tương hỗ mô phỏng (nhỏ nhất–lớn nhất) | lý thuyết $x$ | số vòng lặp cascade |
|---|---|---|---|
| 0.55 | 0 | 0 | 5 |
| 0.60 | 0 | 0 | 9 |
| 0.62 | 0.340–0.368 | 0.3689 | 11–23 |
| 0.65 | 0.454–0.462 | 0.4598 | 7–9 |
| 0.70 | 0.551–0.563 | 0.5576 | 6–8 |
| 0.80 | 0.708–0.712 | 0.7088 | 4 |
| 1.00 | 0.958 | 0.9570 | 3 |

Số vòng lặp tăng mạnh ở gần $p_c$ (cascade chậm lại). **Hệ quả cho thiết kế:** mỗi “vòng” của cascade là một thế hệ phụ thuộc; trong mô phỏng, phụ thuộc vòng chỉ được phép qua **cạnh có trễ** (INV-20, ADR-041), nên một thế hệ tốn **ít nhất một bước đồng bộ** (60 s): 23 vòng ≈ 23 phút mô phỏng. Chênh lệch giữa mô hình tức thời của Buldyrev và mô hình có trễ phải được ghi nhận khi so sánh.

**Giới hạn của mô hình Buldyrev trong dự án.** Phụ thuộc một-một nhị phân, không có đệm, mạng ngẫu nhiên không tương quan; hạ tầng thật có phụ thuộc từng phần, đệm (bể chứa, ắc quy, nguồn dự phòng) và định vị địa lý. Vì vậy ngưỡng $p_c$ ở đây là **cận bi quan để đối chứng**: trong [20 §1] mức dịch vụ liên tục $\varphi\in[0,1]$ cùng “phụ thuộc có đệm” làm cascade mềm hơn. Các mở rộng (phụ thuộc từng phần: Parshani–Buldyrev–Havlin 2010; mạng của các mạng: Gao–Buldyrev–Stanley–Havlin 2012; phân loại phụ thuộc vật lý/mạng/địa lý/logic: Rinaldi–Peerenboom–Kelly 2001) là tài liệu tham khảo nhãn **T**, chưa tra lại trong phiên này.

**Cầu nối tuyến tính: mô hình inoperability input–output (IIM; chi tiết kinh tế ở [20 §7]).** Với vector bất khả vận hành $q\in[0,1]^S$, ma trận tương tác $A^\ast$ và nhiễu ban đầu $c^\ast$: $q=A^\ast q+c^\ast\ \Rightarrow\ q=(I-A^\ast)^{-1}c^\ast=\sum_{j\ge0}(A^\ast)^jc^\ast$, hội tụ khi $\rho(A^\ast)<1$ (INV-19) và $\lVert(I-A^\ast)^{-1}\rVert\le1/(1-\lVert A^\ast\rVert)$ (T), tức khuếch đại bùng nổ khi $\rho\to1$. Ví dụ 3 ngành (C; mục I), $A^\ast=\begin{pmatrix}0&0.2&0.1\\0.3&0&0.2\\0.1&0.1&0\end{pmatrix}$:

| Đại lượng | Giá trị |
|---|---|
| $\rho(A^\ast)$ | 0.33318 |
| $(I-A^\ast)^{-1}$ hàng 1 | (1.0853, 0.2326, 0.1550) |
| $(I-A^\ast)^{-1}$ hàng 2 | (0.3544, 1.0963, 0.2547) |
| $(I-A^\ast)^{-1}$ hàng 3 | (0.1440, 0.1329, 1.0410) |
| nhiễu $c^\ast=(0.20,0,0)$ ⇒ $q$ | (0.2171, 0.0709, 0.0288), hệ số khuếch đại ngành 1 = 1.0853, tổng 0.3167 |
| tổng cột (độ lan tỏa của ngành $j$) | (1.5836, 1.4618, 1.4507) |
| tổng hàng (độ nhạy của ngành $i$) | (1.4729, 1.7054, 1.3178) |
| chuỗi Neumann đến $A^5$ so với đúng | sai khác lớn nhất 0.00096 |

Diễn giải: ngành 1 lan tỏa mạnh nhất, ngành 2 nhạy nhất (tương ứng chỉ số liên kết ngược/xuôi của phân tích input–output, T). Ba đại lượng “số nhánh” phải phân biệt rõ:

| Đại lượng | Ma trận | Bản chất | Điều kiện | Dùng cho |
|---|---|---|---|---|
| $R_c(t)$ (§8.5) | $M_{lk}=\mathbb 1[\lvert f_l+\mathrm{LODF}_{lk}f_k\rvert>C_l]$ | ngưỡng 0/1, phụ thuộc trạng thái | $R_c<1$ ⇒ cascade tắt dần (heuristic) | KPI-24, `MOD-IMP` |
| $\rho(A^\ast)$ | $A^\ast$ (IIM) | tuyến tính, hệ số tương tác | $\rho<1$ (INV-19) | [20 §7] |
| $p_c\langle k\rangle$ (Buldyrev) | cấu trúc ngẫu nhiên | xác suất, một-một | $p>p_c$ | đối chứng, sàng lọc |

**KPI-24** báo hai số: quy mô cascade (tỉ lệ phần tử mất chức năng hoặc tỉ lệ tải không được cấp, §8.4) và $R_c(t)$.

### 15.8 Khuếch tán trên mạng: SI/SIR và ngưỡng truyền

**Công thức (W; EV-064).** Với SIR trên mạng, xác suất truyền qua một cạnh là $T=1-\mathbb E[e^{-r\tau}]$ ($r$: tốc độ tiếp xúc, $\tau$: thời gian lây); dịch bùng phát khi

$$T>T_c=\frac{\langle k\rangle}{\langle k^2\rangle-\langle k\rangle}=\frac1{\kappa'},\qquad R_0=T\,\kappa',\quad \kappa'=\frac{\langle k^2\rangle-\langle k\rangle}{\langle k\rangle}.$$

Với tốc độ tiếp xúc hằng $\beta$ và thời gian lây phân phối mũ tốc độ $\gamma$: $T=\beta/(\beta+\gamma)$ (suy ra trực tiếp từ định nghĩa; T). Kích thước dịch cuối cùng trên mạng Poisson $S=1-e^{-zTS}$ (T).

| Phân phối bậc | $\langle k\rangle$ | $\langle k^2\rangle$ | $T_c$ | $\beta/\gamma$ tới hạn |
|---|---|---|---|---|
| Poisson | 4 | 20 | 0.2500 | 0.3333 |
| luật lũy thừa $\gamma=2.5$, $k_{\min}=2$, $K=1000$ | 4.537 | 178.1 | 0.0261 | 0.0268 |

Tính dị thể (hub) hạ ngưỡng gần **10 lần**: tin đồn hoặc dịch lan được ở mức truyền rất thấp. Kích thước cuối cùng (C; mục F), Poisson $z=4$: $T=0.3\Rightarrow0.3137$; $T=0.5\Rightarrow0.7968$; $T=0.7\Rightarrow0.9250$; mô phỏng $N=10^5$, $T=0.5$ (ánh xạ thấm cạnh) cho cụm lớn nhất **0.7961**.

**Vai trò trong dự án.** (i) Belief của dân (ADR-043, §4.5.3) dùng đóng trung bình hai lớp ở mức cohort; cấu trúc mạng xã hội/kênh thông tin có hub sẽ hạ ngưỡng — là lý do báo cáo kịch bản hoảng loạn/tin đồn ([20 §8]) phải kèm miền hợp lệ. (ii) Mô hình dịch của HLT ([20 §6]) là metapopulation SEIR theo ma trận trộn, không theo mạng; công thức ở đây là **test đối chứng và cận kiểm tra**, không phải dự báo (ASM-031: tham số dịch là đầu vào kịch bản). (iii) Mạng tĩnh, không tương quan, không cụm: bỏ qua cộng đồng, hành vi thích nghi và điều trị.

### 15.9 Chậm hồi phục tới hạn: chỉ báo cảnh báo sớm (cố vấn)

**Lý thuyết (T).** Gần điểm rẽ nhánh, tốc độ hồi phục sau nhiễu giảm; với xấp xỉ AR(1) $x_{t+1}=\rho x_t+\epsilon_t$, $\mathrm{Var}(\epsilon)=\sigma^2$: $\mathrm{Var}(x)=\sigma^2/(1-\rho^2)$, tự tương quan bậc 1 bằng $\rho$, thang thời gian hồi phục $-1/\ln\rho$ (bước). Khi $\rho\uparrow1$: phương sai và tự tương quan cùng tăng.

| $\rho$ | hệ số phương sai $1/(1-\rho^2)$ | thang hồi phục (bước) |
|---|---|---|
| 0.50 | 1.333 | 1.44 |
| 0.80 | 2.778 | 4.48 |
| 0.90 | 5.263 | 9.49 |
| 0.95 | 10.256 | 19.50 |
| 0.99 | 50.251 | 99.50 |

**Ước lượng cuốn chiếu và kiểm định xu hướng.** Tính $\mathrm{AC1}_j$ và $\mathrm{Var}_j$ trên cửa sổ $w$ trượt bước $s$ sau khi khử xu hướng, rồi đo xu hướng bằng $\tau$ Kendall. **Không** dùng ngưỡng $\tau$ cố định: chuỗi cuốn chiếu tự tương quan mạnh nên phân phối $\tau$ dưới giả thuyết không phải do mô phỏng.

```text
procedure EWS_SCAN(x[0..n], w, s, B):
   x̃ ← detrend(x)                                          # lọc Gauss hoặc loess; mọi lựa chọn phải ghi vào báo cáo
   for j = 0, 1, … : window_j ← x̃[j·s : j·s + w] ; AC1_j ← lag-1 autocorrelation ; VAR_j ← variance
   τ_AC ← KendallTau(j, AC1_j) ; τ_VAR ← KendallTau(j, VAR_j)
   for b = 1..B:  x*_b ← AR(1) bootstrap fitted to x̃ ;  τ*_b ← same statistics on x*_b           # phân phối dưới giả thuyết không
   return flags: τ_AC > quantile_{0.95}(τ*) , τ_VAR > quantile_{0.95}(τ*)  together with τ values and null quantiles
```

**Thí nghiệm lý tưởng hóa (C; mục G).** $T=3000$ điểm, $w=200$, $s=10$ (281 cửa sổ), 200 lần lặp; hệ AR(1) với $\rho$ tăng tuyến tính 0.50 → 0.98:

| Chỉ báo | median $\tau$ khi $\rho$ tăng | median $\tau$ khi $\rho=0.5$ cố định | phân vị 95 % của $\tau$ (không) | tỉ lệ phát hiện ở ngưỡng đó |
|---|---|---|---|---|
| tự tương quan bậc 1 | 0.795 | 0.027 | 0.316 | 1.000 |
| phương sai | 0.759 | 0.025 | 0.330 | 1.000 |

Dưới giả thuyết không, không có lần nào $\tau>0.5$ (0.000 cho cả hai). Ước lượng AC1 trong cửa sổ 200 bị chệch nhỏ: trung bình 0.485 tại $\rho=0.5$. **Đây là điều kiện lý tưởng** (đúng AR(1), nhiễu đã biết, tham số trôi chậm và đều): trên dữ liệu thật tỉ lệ phát hiện thấp hơn nhiều.

**Giới hạn đã kiểm chứng (W; EV-068).** Tổng quan của Boettiger–Ross–Hastings nêu: chậm hồi phục tới hạn gây phương sai, tự tương quan và thời gian hồi phục tăng; nhưng “CSD alone cannot be used as evidence of regime shifts” — có thể xuất hiện khi không có chuyển pha và ngược lại; cơ chế yên ngựa–nút (saddle-node) phải được xác lập; kết quả nhạy với khử xu hướng và độ dài cửa sổ; ở mức nhiễu ngoài thực địa các chỉ báo thường thất bại; chưa có chỉ báo đơn lẻ nào luôn vượt trội. **Quy tắc dự án:** cờ EWS **chỉ là cố vấn**, luôn đi cùng chỉ báo dựa trên mô hình ($R_c(t)\to1$ ở §8.5; tỉ lệ khoảng vô hạn của ACI ở §14.8.5; CUSUM ở §14.9.4) và **không bao giờ** là lý do duy nhất để hạ mức tự chủ hoặc dừng run. Thiên tai cực đoan và black swan là kịch bản STRESS, không có xác suất (ADR-047): EWS không được diễn giải thành dự báo.

### 15.10 Khả năng sống sót (viability) và thời hạn an toàn

**Định nghĩa (T; Aubin; chưa tra lại trong phiên này).** Cho động lực $x_{k+1}=f(x_k,u_k)$, $u_k\in U(x_k)$ và tập ràng buộc $K$ (ví dụ mức dịch vụ trên sàn). Nhân viability $\mathrm{Viab}(K)$ gồm các trạng thái mà **tồn tại** điều khiển giữ quỹ đạo trong $K$ mãi; với chân trời hữu hạn: $K_0=K$, $K_{i+1}=\{x\in K:\exists u\in U(x),\ f(x,u)\in K_i\}$. Ví dụ (C; mục H): $x_{k+1}=x_k+u_k-d$, $u\in[0,0.10]$ (năng lực sửa tối đa), thiếu hụt $d=0.15$, $K=[0.3,1]$:

| Chân trời $N$ (bước) | trạng thái sống sót | công thức đóng $x_{\min}+N(d-u_{\max})$ |
|---|---|---|
| 0 | $x\ge0.300$ | 0.300 |
| 4 | $x\ge0.500$ | 0.500 |
| 8 | $x\ge0.700$ | 0.700 |
| 12 | $x\ge0.900$ | 0.900 |

Thời hạn an toàn từ $x_0$: $N^\ast=\lfloor(x_0-x_{\min})/(d-u_{\max})\rfloor$; với $x_0=0.90$: **12 bước** (C). Khi $u_{\max}<d$ nhân viability với chân trời vô hạn là **rỗng**: không dự trữ hữu hạn nào chịu được thiếu hụt dai dẳng — chỉ có thể mua thời gian. **Dùng trong dự án:** ước lượng độ dài “thời hạn an toàn” trước khi sàn dịch vụ bị vi phạm (đầu vào cho shield, §14.5) và cỡ dự trữ cần có. **Giới hạn:** tính nhân trên lưới có chi phí mũ theo số chiều (≤ 3–4 chiều); mô hình thật nhiều chiều cần xấp xỉ bảo thủ (MPC với ràng buộc, đạt-được-tập; T/**U**), và nhân chỉ đúng *tương đối với mô hình rút gọn* đã chọn.

### 15.11 Miền hợp lệ, hạn chế và móc kiểm thử (§15)

| Nội dung | Miền hợp lệ | Hạn chế chính | Kiểm thử |
|---|---|---|---|
| $R$, $\rho_{\min}$, TTR (KPI-11/12) | $P_b$ từ run đối chứng cặp; cửa sổ cố định trước | $R$ che độ sâu/độ chậm; TTR bị kiểm duyệt; $P$ phụ thuộc định nghĩa hiệu năng từng ngành | TST-UNIT-09: $R=0.8750$, TTR $=3.600$ h (tuyến tính); $0.8773$, $4.605$ h (mũ); dung sai tương đối $10^{-4}$ |
| KPI-25 và sàn | $\sum w_s=1$; sàn lấy từ cùng bảng với shield | bù trừ giữa ngành; trọng số là chính sách | TST-UNIT-09: $R_{\mathrm{comp}}=0.898437$ cho ví dụ §15.3; cờ sàn nước phải **bật** |
| Betweenness (Brandes) | đồ thị liên thông hoặc xử lý từng thành phần | chỉ đường ngắn nhất; không có sức chứa; lấy mẫu có sai số | TST-UNIT-02: đúng với đếm vét cạn (sai khác $\le10^{-12}$) trên ví dụ 7 nút và vòng 4 nút |
| Điểm rủi ro hệ thống | mô hình cascade hợp lệ (§8.4) | phụ thuộc tham số **U**; sàng lọc có thể bỏ sót | TST-UNIT-08: cascade tất định lặp lại bit-đúng (INV-13) |
| Thấm | mạng không tương quan; đồ thị lớn | mạng đường lệch ~64 % (§15.5); hiệu ứng kích thước hữu hạn gần $f_c$ | TST-CONV-04: lý thuyết ER nằm trong 3 SE của mô phỏng (trừ lân cận $f_c$) |
| $k$-core | đồ thị đơn, vô hướng | ít thông tin cho mạng gần phẳng | TST-UNIT-02: số lõi ví dụ 9 nút; sau loại nút 0 thì 3-core rỗng |
| Mạng phụ thuộc, IIM | ER hoặc cấu hình; $\rho(A^\ast)<1$ | một-một nhị phân, không đệm, không trễ | TST-INV-19 ($\rho<1$); TST-INV-20 (không chu trình không trễ); TST-UNIT-08: $p_c\langle k\rangle=2.4554\pm0.0005$ |
| SIR trên mạng | mạng tĩnh, không cụm | không điều trị, không hành vi thích nghi | TST-CONV-04: $S=0.7968$ (lý thuyết) so với mô phỏng trong 3 SE |
| EWS | chuỗi đã khử xu hướng, cửa sổ ≥ 100 điểm | dương tính/âm tính giả (EV-068); chỉ cố vấn | bộ test tổng hợp AR(1) đề xuất cho [09]: $\tau$ khi $\rho$ tăng ≥ 0.7; phân vị 95 % của $\tau$ dưới giả thuyết không ≈ 0.3 ± 0.05 |
| Viability | mô hình rút gọn ≤ 3–4 chiều | chi phí mũ; đúng tương đối với mô hình | TST-UNIT-09: $N^\ast=12$ cho ví dụ §15.10 |

**Điểm còn mở (U):** ngưỡng $\theta$ của TTR (0.95) và định nghĩa $P$ cho từng ngành; trọng số $w_s$ và sàn $\varphi_{\mathrm{floor},s}$ (chốt ở [20 §11] và các bảng tham số ngành `DAT-PRM-17…26`; mức sẵn sàng của cơ sở trọng yếu đo bằng KPI-16); số nguồn $k$ và $K$ ứng viên, $N$ lần chạy của §15.4; chủ sở hữu tác vụ ngoại tuyến (**U**; chốt ở [10]); cửa sổ $w$, bước $s$, số bootstrap $B$ của EWS.


---

## 16. Danh mục thuật toán, bài toán nghiên cứu mở và thang thuật toán (sổ cái nguồn → đặc tả)

**Phạm vi.** Mục này là **sổ cái nguồn → đặc tả** cho ba nhóm tài liệu nghiên cứu đã đưa vào dự án: (a) tệp “26 họ thuật toán, 20 bài toán, 12 vấn đề còn lại, 5 grand problems” (`attachment-6d18f793`); (b) tệp “thang thuật toán nâng cao → research” (`attachment-53750508`); (c) Phần XIV (Tier-3), Phụ lục độ phức tạp và bảng tham chiếu của v2. Mỗi mục nguồn có **đúng một** nơi định nghĩa trong §2–§15 hoặc [20], hoặc một nhãn Watch/NB; nhờ đó không mất kiến thức (kiểm bởi TST-DOC-03) mà cũng không có thuật toán “treo” không ai chịu trách nhiệm. Mục này **không** thêm công thức vận hành; các công thức nguồn chưa triển khai được lưu nguyên văn ở §16.5.3, và các phân loại độ phức tạp (§16.7) mang nhãn T. **Yêu cầu và quyết định:** NB-01, NB-04, NB-05, NB-06, NB-13, NB-18, ADR-020, ADR-021, ADR-022, ADR-034, ADR-042, ADR-047, AP-10, REQ-N-23.

**Ba nguyên tắc đọc.** (i) Mọi tỉ lệ phần trăm, số sao và con số bài báo trong nguồn (RODDA “tới 8000×”, PI-GNN “khoảng 0.3 % thời gian CFD”, “3 h xuống dưới 0.1 s”, “226 công trình”, “133 vấn đề trong 21 nhóm”…) là **tuyên bố của nguồn, nhãn U**: chưa được kiểm chứng ở đây, **không cộng được** (chính nguồn cảnh báo: 90 % bảo toàn + 80 % thích nghi không có nghĩa 170 %), và không bao giờ dùng làm tiêu chí chấp nhận (ADR-020, REQ-N-23). (ii) Một họ thuật toán chỉ được coi là “có trong sản phẩm” khi có nơi định nghĩa **và** móc kiểm thử; nếu không thì là **Watch**, và chỉ vào sản phẩm sau khi vượt ablation có kiểm soát (AP-10: bài báo là gợi ý, không phải bằng chứng). (iii) Nguồn tự nhắc rằng từng kỹ thuật đã có ứng dụng riêng lẻ và khoảng trống nằm ở việc kết hợp; vì vậy đặc tả **không tuyên bố tính mới** cho “City OS + black swan + cascade” — chỉ tuyên bố một kiến trúc ghép có kiểm chứng (ADR-034: không có “mô phỏng toàn năng/hoàn hảo”).

### 16.1 Mã trạng thái

| Mã | Nghĩa | Hệ quả cho người triển khai |
|---|---|---|
| Core | có định nghĩa đầy đủ trong đặc tả và móc kiểm thử; nằm trên đường găng của T0–T2 | phải xây theo đặc tả |
| Partial | chỉ có phiên bản đơn giản hoặc baseline trong đặc tả; phần còn lại hoãn có chủ đích | xây baseline, ghi rõ giới hạn trong miền hợp lệ |
| Watch | theo dõi nghiên cứu; không là phụ thuộc bắt buộc | không xây; chỉ thử sau G-cổng tương ứng (AP-10) |
| NB | phi mục tiêu có chủ đích (NB-xx, ADR-034) | cấm xây, cấm đưa vào phụ thuộc |
| Ref | chỉ để tham chiếu, đối chiếu, test oracle hoặc cận lý thuyết | dùng trong kiểm thử và tài liệu |

### 16.2 Hai mươi sáu họ thuật toán → đặc tả

Cột “Phương pháp” giữ nguyên danh mục của nguồn (không phải cam kết triển khai).

| # | Họ | Phương pháp (nguồn) | Nơi trong đặc tả | TT | Ghi chú |
|---|---|---|---|---|---|
| 1 | Đa thang micro↔meso↔macro | phân rã miền (Schwarz, mortar), HMM, equation-free, seamless/concurrent multiscale, phân rã micro–macro, khớp thông lượng/mô-men | §2.3, §2.4, §3.7.3 | Partial | hai tầng (CTM vĩ mô + IDM trong focus zone), khớp thông lượng ở §3.7.3; không có tầng meso và chuyển thang tự động (NB-05; mục tiêu A) |
| 2 | Agent + PDE | ABM, CA, tác tử ODE/DAE, ghép PDE–ABM, hệ lai, biên nhúng, particle-in-cell, tách toán tử, ghép bất đồng bộ | §2.1, §2.2, §3.7.3, §7.7 | Partial | tác tử cấp cohort/macro + trường ngập hydcell→cạnh (KPI-07); $10^6$–$10^8$ tác tử có bảo toàn = mục tiêu B (Watch) |
| 3 | Ghép đa vật lý | tách Lie/Strang, IMEX, đơn khối/phân vùng/so le, co-simulation, waveform relaxation; hạ tầng FMI, HLA, HELICS, mosaik | §2.2, §2.4, ADR-015, ADR-041 | Core · Watch | ghép phân vùng so le qua World State một người ghi, không có lời gọi module→module; bộ chuẩn co-sim chỉ là cầu nối tương lai |
| 4 | Bảo toàn | FVM, DG, sai phân bảo toàn, flux reconstruction, Godunov, Riemann, FE bảo toàn, tích phân hình học/symplectic; neural operator bảo toàn | §3.3, §7, §9.2, §13 (INV-01, 08, 11, 12) | Core | ba tầng bất biến (§13.1); golden 4-cell §3.3.4 |
| 5 | Nhân quả | SCM, SEM, causal BN, DBN, Granger, PCMCI, ICP, do-calculus, biểu diễn nhân quả | §12.7, §14.2, [20 §1] | Partial | can thiệp = đổi tham số kịch bản có CRN; đồ thị phụ thuộc có kiểu là **giả định mô hình**, không khám phá từ dữ liệu; khám phá nhân quả = Watch |
| 6 | Phản thực tế | SCM, potential outcomes, mô phỏng phản thực tế MC, causal BO, causal RL | §12.7, MOD-CLK (replay/branch) | Core · Watch | cặp run cùng seed (CRN); tách hiệu ứng can thiệp khỏi nhiễu bằng cách tái dùng cùng $\xi$; causal BO/RL = Watch |
| 7 | Bất định | MC, LHS, QMC, Sobol, MCMC, HMC, SMC, PF, EnKF, PCE, collocation, GP, probabilistic numerics | §12.4, §12.5, §12.6, §14.8 | Core · Partial · Watch | Core: MC, LHS, Sobol, EnKF; Partial: PF; Watch: PCE, HMC, probabilistic numerics; đầu ra là phân phối/KTC (ADR-020) |
| 8 | Sự kiện hiếm / black swan | importance sampling ($w=p/q$), splitting, subset simulation, cross-entropy, adaptive multilevel splitting | §12.4, §15.4, [20 §10] | Watch · Partial | black swan là kịch bản STRESS **không có xác suất** (ADR-047, NB-18): ước lượng sự kiện hiếm chỉ hợp lệ cho nguy cơ đã có mô hình xác suất; phễu sàng lọc (họ 24) là phần Partial |
| 9 | Điểm gãy | bifurcation, continuation (AUTO, MATCONT), mũ Lyapunov, center manifold, Poincaré; phổ đồ thị, liên thông đại số, thấm, k-core, cascade | §8.3, §15.5–§15.7, §15.9 | Partial | có: thấm, k-core, mạng phụ thuộc, hysteresis, EWS; thiếu: **bề mặt tới hạn** $F(x_1,\dots,x_n)=0$ theo nhiều biến (Watch) |
| 10 | Cascade | branching, thấm, ngưỡng, tái phân bố tải, lan truyền kiểu dịch, PGM; $R_c$ động | §8.4, §8.5, §9.3, §15.7, [20 §1] | Core | KPI-24; $R_c(t)=\rho(M)$ phụ thuộc trạng thái (nguồn: “Dynamic Cascade Reproduction Number”) |
| 11 | Ổn định | Lyapunov, ISS, ổn định ngẫu nhiên, contraction, dissipativity, passivity, robust, reachability, viability | §2.4, §3.3, §13, §14.5, §15.10 | Partial | ổn định số (CFL, thứ tự bước) và shield bất biến tập; chứng minh Lyapunov cho hệ lai ngẫu nhiên có mạng = mở |
| 12 | Phục hồi | phục hồi tối ưu, robust, điều khiển ngẫu nhiên, MPC, DP, reachability, viability, đa mục tiêu | §11.4, §14.4, §15.2, §15.3, §15.10 | Core | bộ ba $(R,\rho_{\min},\mathrm{TTR})$; $\max_uR(X,u)$ là bài toán điều khiển cho MPC/Cortex |
| 13 | Đa mục tiêu | NSGA-II/III, MOEA/D, SPEA2, ε-constraint, tổng trọng số, Pareto continuation, BO đa mục tiêu | §11.5, §14.1.2 | Core · Watch | Core: ε-constraint, NSGA-II; Pareto dưới bất định $\mathcal P_t(\xi)$ = tập Pareto theo ensemble; các thuật toán còn lại Watch |
| 14 | Độ phức tạp tính toán | POD, reduced basis, DEIM, DMD, Koopman, Krylov; surrogate, GP, NO, emulator; MPI, CUDA, GPU, phân rã miền, song song tác vụ | §2.5, §12.4, §14.10, ADR-042, [13] | Partial | song song **giữa các run** (ensemble); một run = một worker tất định (ADR-042); ROM/surrogate Watch với cổng nhận §14.10; MPI/GPU trong một run = không xây |
| 15 | Độ phân giải thích nghi | AMR, h/p/hp/r-adaptivity, wavelet, quadtree/octree; chỉ báo sai số (residual, gradient, adjoint, goal-oriented, DWR, entropy) | §3.7.3, §7.5, §13.3.5 | Partial | bước thời gian thích nghi (§7.5) và focus zone theo quy tắc; tinh chỉnh theo quyết định/rủi ro = mục tiêu C (Watch) |
| 16 | Sai số mô hình | Kennedy–O'Hagan, GP discrepancy, BMA, hiệu chuẩn ensemble, posterior predictive checks, system id, DA | §12.6, §14.8, §14.9 | Core | $y=f(x,\theta)+\delta(x)+\epsilon$ đã dùng; conformal bổ sung khoảng không giả định phân phối |
| 17 | Tự hiệu chuẩn | system id, hiệu chuẩn Bayes, KF/EKF/UKF/EnKF/PF, 4D-Var, adjoint, học trực tuyến; mức 2: cập nhật mô hình $M$ | §11.3, §12.6, §14.9.4 | Partial | cập nhật tham số có phiên bản (DAT-PRM) và cổng kiểm định; **không** tự sửa cấu trúc mô hình lúc chạy (NB-06) |
| 18 | Khám phá mô hình | SINDy (weak, implicit), PDE-FIND, hồi quy ký hiệu, sparse Bayesian | §14.10 | Watch | chỉ sinh giả thuyết ngoại tuyến; tương quan ≠ định luật (nguồn); không vào vòng chạy |
| 19 | AI vật lý | PINN, XPINN, cPINN, FBPINN, Deep Ritz, DeepONet, NO, GNN vật lý, mạng bảo toàn | §14.10 | Watch | nguồn: PINN yếu với PDE cứng, sốc, đa thang, chiều cao, tích phân dài, biên phức tạp ⇒ “không phải lời giải cho City OS” |
| 20 | Neural operator / surrogate | FNO, DeepONet, GNO, wavelet NO, MeshGraphNets, bộ giải PDE nơ-ron | §14.8, §14.10 | Watch | chấm theo Error + Conservation + Stability + Uncertainty + Generalization, không chỉ MAE; ngoài phân phối huấn luyện = đúng vùng của black swan |
| 21 | Chọn mô hình thích nghi $M^\ast_t$ | công thức ở §16.5.3 | §13.3.5, §14.1 | Partial | thang degrade có quy tắc cố định là $M^\ast$ thủ công; **không tự đổi mô hình** (bậc 3 dừng chờ người); chọn tự động = Watch (mục tiêu C) |
| 22 | Phân bổ fidelity thích nghi | tối ưu đa fidelity, OED, BO, VOI, active learning, lấy mẫu thích nghi; subset simulation đa fidelity (2026) | §12.4 | Watch | ngân sách ensemble tĩnh theo §12.4 |
| 23 | Giá trị thông tin (VOI) | VOI = cải thiện kỳ vọng − chi phí tính toán | §16.5.3 | Watch | chỉ công thức; thay ngưỡng thủ công bằng quyết định có nguyên tắc |
| 24 | Black swan + đa fidelity (phễu) | $S_0\to S_1\to S_2\to S_3$ với $10^6\to10^4\to10^2\to10$ ca | §15.4, [20 §10] | Partial | phễu: sàng lọc cấu trúc (§15) → mô hình rút gọn → mô phỏng đầy đủ; số ca mỗi tầng là **U** |
| 25 | Ổn định co-simulation | ghép ẩn, lặp điểm bất động, ghép Newton, waveform relaxation, phân vùng, ghép bảo toàn năng lượng/passivity, Jacobian giao diện, đồng bộ thích nghi | §2.4, §2.6, ADR-041, INV-20 | Partial | ghép hiển + phản hồi trễ + thang rollback R1/R2; ghép ẩn/Newton không xây; “grand challenge” của nguồn **chưa giải** |
| 26 | Đổi chế độ | change-point, HMM, switching SSM, BOCPD, hệ đổi chế độ, hybrid automata, mode Koopman, concept drift | §14.9, §14.9.4, §15.9 | Partial | CUSUM (ARL₀ thiết kế), điểm tin cậy, OOD, EWS cố vấn; HMM/BOCPD = Watch |

### 16.3 Mười ba hướng ứng viên và mười khoảng trống nghiên cứu

**Mười ba hướng ứng viên (nguồn).** “Mới/Code/Khớp” là số sao (1–5) nguồn chấm cho độ mới tiềm năng, khả năng lập trình và độ khớp City OS (U).

| # | Hướng | Nội dung nguồn | Mới/Code/Khớp | Xử lý trong đặc tả | TT |
|---|---|---|---|---|---|
| 1 | Multirate + multiscale | thang thời gian từ 0.001–0.1 s (vật lý xe) đến 1 năm (tăng trưởng đô thị); $\Delta t_i=f(\text{hệ}_i)$, chỉ đồng bộ khi tương tác | (gộp với hàng “thích nghi đa thang/đa fidelity”: 5/3/5) | §2.3 (bảng multirate), ADR-016, ADR-051 | Core |
| 2 | HMM | zoom macro → micro chỉ nơi có sự kiện, bất ổn, bất định cao, cascade, bất thường giao thông | (cùng hàng trên) | §3.7.3 (focus zone) | Partial |
| 3 | Đa fidelity | lũ mức 0–3 (xấp xỉ mưa → thủy lực thô → thủy lực mịn → CFD); $f^\ast=\arg\min_f\mathrm{Cost}(f)$ s.t. $\mathrm{Error}(f)<\epsilon$ | (cùng hàng trên) | §2.5, §7 | Partial |
| 4 | ROM + DA | POD+Galerkin+DEIM+mạng nơ-ron; RODDA (nguồn: tới 8000× CFD); chuỗi giao thông → phát thải → phát tán 3 h → <0.1 s; ROM tự đổi độ chính xác theo trạng thái thành phố | 4/3/5 | §10 (Gauss plume là baseline), §12.6, §14.10 | Watch |
| 5 | Koopman | DMD → EDMD → Deep Koopman cho giao thông, năng lượng, nước, dân số, ô nhiễm; ít bằng chứng quy mô thành phố hơn ROM/DA | 5/3/4 | §14.10 | Watch |
| 6 | MFG + vi mô | MFG chọn giờ khởi hành (mở rộng toàn vùng Lyon, dữ liệu thật); MFG bậc hai với fictitious play; MFG → vùng bất thường → tác tử vi mô | 5/2/5 | §4.5.4 | Watch (P10) |
| 7 | MFG giao thông giải tuyến tính | xấp xỉ trung bình trường ⇒ LS-MDP; cân bằng = hệ tuyến tính hữu hạn chiều | (không xếp riêng) | §4.5.4 (ghi chú) | Watch |
| 8 | Vận tải tối ưu + dòng thành phố | $\partial_t\rho+\nabla\!\cdot(\rho v)=0$ ghép PDE giao thông + ABM + mạng đường | 4/3/4 | – | Watch |
| 9 | Peridynamics + hạ tầng | PD+FV tương tác lỏng–rắn (metro Jinan); nứt lớp lót hầm (metro Bắc Kinh, 2026); hỏng kết cấu → giao thông → ứng cứu | 5/2/4 | [20 §3] (đường cong dễ tổn thương rút gọn) | NB (cơ học kết cấu chi tiết) |
| 10 | PI-GNO | gió đô thị: PI-GNN thay CFD ≈0.3 % thời gian (nguồn); không thay hoàn toàn vật lý | 5/2/4 | §14.10 | Watch |
| 11 | Co-simulation phân tán | Berlin 2025: microservice + nhắn tin sự kiện + quy tắc dịch; 9/2026: điều phối phân tán vi mô quy mô lớn (nhất quán biên còn mở) | 4/3/5 | [01 §3, §7] (World State, Event Bus; ADR-015) | Core · Watch |
| 12 | GNO + đa fidelity + DA | hợp nhất mô phỏng với đo thưa; chưa thành chuẩn | (không xếp riêng) | §14.10 | Watch |
| 13 | Mô phỏng đối kháng | $s^\ast=\arg\max_sD(s)$, rồi $u^\ast=\arg\min_uD(s^\ast,u)$ (“adversarial digital twin”) | 5/4/5 | §15.4 (sàng lọc từng nút), [20 §10] | Partial |

Nguồn còn xếp “level-set thích nghi cho vật lý” (4/3/4) mà không mô tả — Watch. **Kiến trúc nguồn khuyến nghị** = thích nghi đa thang + đa fidelity + đồng hóa dữ liệu + co-simulation + tìm kịch bản đối kháng, với ROM/GNO/Koopman làm bộ tăng tốc; trong đặc tả: multirate và focus zone (Partial), thang degrade (Partial), DA (T2, P10), ghép qua World State (Core), [20 §10] (Partial). Các thành phần nguồn đã nhận là **đã có riêng lẻ**: DT đô thị đa thang; hàng nghìn kịch bản khẩn cấp; DT lũ thời gian thực + EKF; mô phỏng cascade hạ tầng; cascade nước mưa–điện cấp thành phố; giao thông trung bình trường; giao thông vi mô phân tán cấp thành phố.

**Mười khoảng trống (nguồn) → đáp ứng của đặc tả.**

| # | Khoảng trống | Phát biểu nguồn | Đáp ứng của đặc tả | TT |
|---|---|---|---|---|
| 1 | Điều phối mô hình | $M^\ast=\arg\min[\mathrm{Cost}(M)+\lambda\,\mathrm{Error}(M)]$ s.t. $\mathrm{Error}<\epsilon$: chọn mô hình, độ phân giải, bước, fidelity, ngành bật | §2.2 (vòng chính cố định), §13.3.5 (degrade); Cortex chọn *hành động*, không chọn *mô hình* (§14.1.3) | Partial |
| 2 | Trạng thái hợp nhất | biểu diễn chuyển đổi được Agent↔Graph↔Field↔Distribution↔Geometry (không phải CSDL) | [01 §6] (World State), §14.2.1 (đồ thị tóm tắt), §3.7.3 (chuyển tác tử↔trường tại biên) | Core |
| 3 | Nhân quả đa miền | chuỗi Mưa → Ngập → Hỏng đường → Giao thông → Chậm cấp cứu → Tải bệnh viện → Nhu cầu điện → Căng lưới, có vòng phản hồi | [20 §1] (đồ thị phụ thuộc có kiểu, cạnh trễ INV-20), §14.2 | Core · Watch |
| 4 | Độ phân giải theo tầm quan trọng nhân quả | độ phân giải $=f(\text{không gian},\text{thời gian},\text{bất định},\text{tầm quan trọng nhân quả})$ | §3.7.3, §13.3.5 | Watch |
| 5 | Tìm chuỗi sự kiện đối kháng theo thời gian | $s^\ast$ là **chuỗi** $A\to B\to C\to\cdots$ với thời điểm $t_A,t_B,\dots$ | [20 §10] (kịch bản phức hợp do người định nghĩa; tìm kiếm trong tập tham số) | Partial |
| 6 | Mô phỏng biết bất định | dự đoán + độ tin cậy + “không biết” (epistemic/aleatoric) | §12, §14.8, §14.9, REQ-N-23 | Core |
| 7 | DA vượt hiệu chỉnh trạng thái | phân biệt dữ liệu sai / tham số sai / mô hình sai / chế độ mới | §12.6, §14.9.2–§14.9.4 (Mahalanobis, NIS, CUSUM) | Partial |
| 8 | Phát hiện hiện tượng trồi | micro → macro: DMD, Koopman, phân tích đồ thị, lý thuyết thông tin, tô-pô, clustering, khám phá nhân quả | §15.9, §14.9.4 | Watch |
| 9 | Mô hình tự tiến hóa | $M_{t+1}=\mathrm{Learn}(M_t,\mathrm{Error}_t)$ | §11.3 (chỉ tham số, có phiên bản), ADR-021, ADR-022; cấu trúc: NB-06 | Partial |
| 10 | Thành phố phản thực tế | $Y_{\mathrm{do}(A=a)}$ so với $Y_{\mathrm{do}(A=b)}$: nhân quả + mô phỏng + can thiệp | §12.7 | Core |

Công thức tích hợp của nguồn ($X_t=\{G,A,P,F,E,W,\dots\}$; $X_{t+1}=M_t^\ast(X_t,u_t,w_t)$; $w^\ast=\arg\max_{w\in\mathcal W}D(X_T)$; $u^\ast=\arg\min_uD(X_T)$; DA liên tục $P(X_t\mid Y_{1:t})$) được lưu ở §16.5.3; đặc tả **không** triển khai phần chọn $M^\ast_t$ tự động hay $w^\ast$ tự động theo chuỗi.

### 16.4 Mười hai vấn đề còn lại, năm “grand problems” và hai vòng phản hồi

Bảng này là **sổ cái trung thực**: cột 3 nói đặc tả làm gì, cột 4 nói **cái gì vẫn mở** — để agent không hứa hẹn quá mức trong UI hay báo cáo.

| # | Vấn đề (nguồn) | Đặc tả xử lý | Còn mở (không tuyên bố giải) |
|---|---|---|---|
| 1 | Không biết trạng thái thật: $Y=H(X)+\epsilon$, nhiều thành phần tiềm ẩn; có tồn tại trạng thái tối thiểu đủ mô tả? | quan trắc có phiên bản (DAT-OBS) và DA ở T2 (§12.6) | tính quan sát được và trạng thái tối thiểu chưa phân tích (U) |
| 2 | Không biết mô hình nào đúng (model-form uncertainty) | ensemble và discrepancy (§12.4, §12.6); báo cáo độ phân tán | không có cách tổng quát cho chế độ chưa gặp (nguồn cũng nói vậy) |
| 3 | Không biết khi nào mô phỏng *sắp* sai | điểm tin cậy, OOD, NIS, CUSUM (§14.9); hiển thị trên UI | heuristic (ADR-020), không có bảo đảm |
| 4 | Không có độ chính xác tuyệt đối (aleatoric/epistemic) | đầu ra là phân phối/KTC; cấm “100 %” (REQ-N-23, NB-04) | – |
| 5 | Ngân sách hữu hạn; ai chọn $\epsilon$? (bệnh viện 5 % có thể không chấp nhận được) | $\epsilon$ theo đại lượng (§12.3) + ngân sách sai số §2.5; degrade §13.3.5 | $\epsilon=\epsilon(x,t,\text{quyết định})$ chưa có; dùng ngưỡng cố định theo KPI (U) |
| 6 | Không biết nên mô phỏng cái gì (công sức $\propto$ độ nhạy quyết định) | Sobol toàn cục (§12.5) để biết biến quan trọng; focus zone theo quy tắc | VOI, adjoint, OED theo quyết định = Watch |
| 7 | Phản hồi của con người (nhận thức, niềm tin, thói quen, ảnh hưởng xã hội, duy lý có giới hạn) | cohort + belief hai lớp (ADR-043, §4.5.3), trò chơi Bayes | hành vi ngoài miền hiệu chuẩn bị gắn cờ “ngoài miền hợp lệ” |
| 8 | Ảo giác nhân quả (đường vắng mặt trong mô hình) | CRN và báo cáo can thiệp kèm **đường tác động đã mô hình hóa** (§12.7) | tính định danh nhân quả (identifiability) chưa được chứng minh |
| 9 | Cấu trúc thay đổi: $G=G(t)$, topology là biến trạng thái | đóng/mở cạnh là sự kiện (§8.3), kịch bản mở tuyến metro | tăng trưởng đô thị dài hạn nằm ngoài phạm vi |
| 10 | Hiện tượng trồi (sóng giao thông, tắc toàn thành) | kiểm thử hiện tượng đã biết (golden §3.3.4, MMS §12.2); EWS cố vấn (§15.9) | không dự báo trồi tổng quát |
| 11 | Độ phân giải đúng của thực tại: $\mathrm{Representation}(X\mid Q)$ | mỗi KPI/mô hình có “miền hợp lệ” (bảng cuối mỗi mục) | không có biểu diễn tối ưu theo câu hỏi |
| 12 | Không thể chứng minh mô phỏng đúng cho mọi tương lai ($D^\ast\notin D$) | mục tiêu = “mô phỏng biết khi nào mình không biết”: REQ-N-23, ADR-047 (STRESS ≠ dự báo), cổng G5 | giới hạn nguyên lý |

**Năm grand problems (nguồn):** ① Trạng thái (thành phố thật đang ở trạng thái nào?) · ② Mô hình (mô hình nào hợp lệ trong chế độ hiện tại?) · ③ Fidelity (bao nhiêu mô phỏng là đủ cho quyết định này?) · ④ Trồi (tương tác vi mô tạo hành vi vĩ mô ngoài dự kiến thế nào?) · ⑤ Tự nhận thức (mô phỏng có phát hiện được dự đoán của chính nó đang kém tin cậy?). Nguồn coi ⑤ là hướng thú vị nhất; trong đặc tả ⑤ được thực hiện ở mức **cố vấn có đo lường**: điểm tin cậy $T=\min_k(1-b_k)$, độ phủ conformal và CUSUM (§14.8–§14.9), cùng ràng buộc “chỉ đưa kết quả khi biết mức bất định” (REQ-N-23). ① ↔ §12.6; ② ↔ §12.4, §12.6; ③ ↔ §13.3.5; ④ ↔ §15.9.

**Hai vòng phản hồi của nguồn.** (a) Vòng nhận thức: thành phố thật → quan trắc → ước lượng trạng thái → mô hình thế giới → chọn mô hình → mô phỏng đa thang (vật lý, tác tử, mạng) → co-simulation → sai số/bảo toàn → bất định → [chế độ thường: mô hình thường | bất thường: fidelity cao → tìm sự kiện hiếm → cascade → phản thực tế → can thiệp] → thành phố thật. (b) Vòng tự tác động: mô phỏng → quyết định → con người → thành phố đổi → dữ liệu mới → mô phỏng, tức mô phỏng làm đổi hệ thống mà nó mô phỏng. Đặc tả **cắt vòng (b) có chủ đích**: chỉ hỗ trợ quyết định (NB-15), không điều khiển tài sản thật (NB-02, NB-20); mọi tác động quay lại dữ liệu thật đi qua con người và qua đường nạp dữ liệu có phiên bản.

### 16.5 Hai mươi bài toán, bảy bài toán lõi và bốn mục tiêu nghiên cứu

#### 16.5.1 Bảng 20 bài toán và “tỉ lệ giải quyết” của nguồn

**Cảnh báo (nguồn tự nêu, đặc tả giữ nguyên):** “tỉ lệ giải quyết hoàn hảo” **không** là con số được bài báo chứng minh; đó là đánh giá chủ quan cho kịch bản “chỉ ứng dụng thuật toán và bài báo hiện có, không tự nghiên cứu”; các phần trăm **không cộng được** vì sai số và kiểu hỏng của các thành phần tương tác; “100 %” chỉ dành cho bài toán trưởng thành và kiểm chứng rõ. Các số dưới đây chỉ để **xếp thứ tự ưu tiên rủi ro**, không bao giờ làm tiêu chí chấp nhận (ADR-020).

| # | Bài toán | Phương pháp hiện có (nguồn) | Khoảng nguồn | Lý do nguồn nêu (tóm tắt) | Đặc tả |
|---|---|---|---|---|---|
| 1 | Đa thang | HMM, micro–macro, phân rã miền | 60–75 % | micro↔macro khá tốt; micro↔meso↔macro với PDE+ABM+mạng+bước khác nhau còn xa “hoàn hảo” | §3.7.3, §2.3–§2.4 |
| 2 | Agent + PDE | ABM + PDE + hệ lai | 55–70 % | ghép $10^6$ tác tử với bảo toàn, ổn định, bước bất đồng bộ, bất định | §2.1–§2.2 |
| 3 | Ghép đa vật lý | tách toán tử, co-simulation, FMI/HLA | 50–65 % | $\Delta t_A\neq\Delta t_B\neq\Delta t_C$ mà vẫn $\mathrm{Error}\le\epsilon$ và ổn định | §2.4 |
| 4 | Bảo toàn | FVM, DG, lược đồ bảo toàn | 85–95 % | gần “giải xong” cho PDE; khó khi ghép với ABM+giao thông+điện+dân cư | §3, §7, §13 |
| 5 | Nhân quả | SCM, đồ thị nhân quả, can thiệp | 55–70 % | có phản hồi $A\to B\to C\to A$, biến ẩn; $P(Y\mid X)\neq P(Y\mid\mathrm{do}(X))$ | §12.7 |
| 6 | Phản thực tế | SCM + mô phỏng + tối ưu | 60–75 % | phải tách hiệu ứng can thiệp khỏi nhiễu ngẫu nhiên $\xi_t$ | §12.7 |
| 7 | Bất định | Bayes, EnKF, PF, UQ | 75–90 % | công cụ trưởng thành; chi phí tính với $10^6$ tác tử + $10^4$ biến + phản hồi phi tuyến | §12 |
| 8 | Sự kiện hiếm / black swan | IS, subset simulation, splitting | 50–70 % | không gian kịch bản cực lớn ($10^{10}$ với 10 biến × 10 mức); IS cần phân phối đề xuất tốt | §15.4, [20 §10] |
| 9 | Điểm gãy | bifurcation, continuation, thấm | 65–80 % | cần bề mặt tới hạn nhiều biến | §15.5–§15.9 |
| 10 | Cascade | cascade mạng, branching, thấm | 60–75 % | thành phố là mạng **đa lớp/phụ thuộc lẫn nhau** chứ không một đồ thị | §8.4–§8.5, §15.7 |
| 11 | Ổn định thành phố | Lyapunov, ổn định ngẫu nhiên, reachability | 55–70 % | hệ lai ngẫu nhiên có mạng, gián đoạn, sự kiện rời rạc, topology đổi | §13, §14.5 |
| 12 | Phục hồi | điều khiển ngẫu nhiên, MPC, viability | 70–85 % | tìm can thiệp làm $R$ lớn nhất, không chỉ đo sau thảm họa | §15.2, §11.4 |
| 13 | Đa mục tiêu | NSGA-II/III, MOEA/D, BO | 85–95 % | bộ tối ưu không phải vấn đề: hàm mục tiêu từ mô phỏng có đáng tin? (sai 20 % ⇒ tối ưu cho thế giới giả) | §11.5 |
| 14 | Mở rộng tính toán | GPU, MPI, ROM, surrogate | 65–85 % | mục tiêu thật: $\min$ chi phí s.t. sai số, bảo toàn, ổn định | §2.5, §12.4 |
| 15 | Độ phân giải thích nghi | AMR, hp-adaptivity, bộ ước lượng sai số | 70–85 % | AMR trả lời “sai ở đâu”, City OS cần “chi tiết ở đâu thì đổi quyết định” | §3.7.3, §7.5 |
| 16 | Sai số mô hình | hiệu chuẩn Bayes, GP discrepancy | 50–70 % | phân biệt sai tham số với sai cấu trúc; chỉ cập nhật tham số ⇒ quá tự tin | §12.6 |
| 17 | Tự hiệu chuẩn | DA, KF/PF/EnKF, system id | 65–80 % | nếu cấu trúc $F$ sai (Ngập→Metro→Bus→Giao thông chứ không Ngập→Giao thông) thì sửa $\theta$ không cứu được | §11.3, §12.6 |
| 18 | Khám phá mô hình | SINDy, hồi quy ký hiệu | 40–60 % | $x\in\mathbb R^{10^6+}$, biến ẩn, nhiễu, phản hồi, đổi chế độ; tương quan ≠ nhân quả | §14.10 (Watch) |
| 19 | AI vật lý | PINN, cPINN, XPINN… | 50–70 % | PINN khó với PDE cứng, sốc, đa thang, chiều cao | §14.10 (Watch) |
| 20 | Surrogate / neural operator | FNO, DeepONet, GNO | 60–80 % | **nhanh ≠ đúng**; tốt khi mưa 20–100 mm, hỏng khi 500 mm; black swan *là* ngoài phân phối | §14.8, §14.10 |

**Đánh giá tổng thể của nguồn (cùng chung cảnh báo).** Mô phỏng thành phố “thông thường” 70–85 % (khi dữ liệu tốt, miền giới hạn, kiểm định kỹ, không đòi dự đoán hoàn hảo); mô phỏng kịch bản 65–80 %; mô phỏng thảm họa 55–75 %; black swan / cascade cực đoan 40–60 %; mô phỏng “toàn năng” 35–55 %; “hoàn hảo” (đúng mọi thang, mọi hệ con, mọi kịch bản, có bảo đảm sai số, thời gian thực) dưới 30 %. Ba tầng theo nguồn: 🟢 80–95 % (bảo toàn, PDE số, giao thông và lũ cơ bản, tối ưu hóa, UQ chuẩn, AMR, ước lượng trạng thái); 🟡 60–80 % (ghép đa thang, ABM+PDE, đa vật lý, phục hồi, tự hiệu chuẩn, neural operator, cascade, phản thực tế); 🔴 35–60 % (ghép micro↔meso↔macro tổng quát, chọn mô hình tự động, chọn fidelity tự động, khám phá cấu trúc mô hình, động lực nhân quả thành phố, phát hiện black swan, dự báo cascade liên miền, bảo đảm ổn định/bảo toàn cho co-simulation dị thể). Nút cổ chai chung: **sai khớp mô hình + ghép liên thang + bất định**, tạo $e_{\text{total}}=f(e_{\text{data}},e_{\text{model}},e_{\text{scale}},e_{\text{coupling}},e_{\text{numerical}},e_{\text{surrogate}})$ không cộng tuyến tính. **Ý nghĩa cho dự án:** đặc tả nhắm vào tầng 🟢 và 🟡 trong miền hợp lệ đã nêu (khớp với đánh giá nguồn cho “mô phỏng thông thường” và “kịch bản”), và coi tầng 🔴 là **ngoài cam kết** (Watch/NB).

#### 16.5.2 Bảy bài toán lõi và bốn mục tiêu nghiên cứu

| # | Bài toán lõi (nguồn) | Thuật toán chủ đạo (nguồn) | Hạt giống trong đặc tả |
|---|---|---|---|
| 1 | Ghép đa thang | HMM, micro–macro, phân rã miền | §2.3, §3.7.3 |
| 2 | Nhất quán đa vật lý | tách toán tử, IMEX, co-simulation | §2.4, ADR-041 |
| 3 | Bảo toàn + ổn định | FV/DG, tích phân hình học, passivity | §3.3, §13 |
| 4 | Bất định + sự kiện hiếm | SMC, IS, splitting, subset simulation | §12, §15.4 |
| 5 | Fidelity thích nghi | AMR, ROM, BO đa fidelity, VOI | §13.3.5 (degrade), §16.5.3 |
| 6 | Nhân quả / khám phá mô hình | SCM, SINDy, system id | §12.7, §14.10 |
| 7 | Động lực thành phố tự thích nghi | đổi chế độ, đồng hóa trực tuyến, điều khiển | §14.9.4, §15.9, §11.4 |

Bảy bài toán này **tương tác** (nguồn). Nguồn đề xuất bốn mục tiêu để “tạo tiến bộ thật sự”; trong đặc tả chúng là **testbed nghiên cứu tùy chọn**, không nằm trên đường găng:

| Mục tiêu | Phát biểu (nguồn) | Hạt giống trong đặc tả | Quyết định |
|---|---|---|---|
| A. Ghép đa thang thích nghi phổ quát | micro↔meso↔macro có cận sai số, bảo toàn, ổn định, chuyển tự động | §2.3–§2.4, §3.7.3 (khớp thông lượng, focus zone) | Watch; cần ADR riêng |
| B. Lai tác tử–PDE bảo toàn | $10^6$–$10^8$ tác tử mà khối lượng/năng lượng/động lượng vẫn bảo toàn | §3.7.3 (không xe nào bị tạo/hủy), §13 (INV bảo toàn) | Watch |
| C. Bộ điều khiển fidelity/độ phân giải tự động | tự quyết “bao nhiêu mô phỏng là đủ” từ Error + Risk + Uncertainty + VOI + Cost (“nhân hệ điều hành” của City OS) | §13.3.5 (bậc degrade có quy tắc), §16.5.3 | Watch; không được tự đổi mô hình khi chưa có ADR (NB-06) |
| D. Khám phá cascade hiếm | tìm đường **ngắn nhất/xác suất nhất** tới hỏng hệ thống: large deviations + IS + subset simulation + điều khiển tối ưu + cascade đồ thị | §15.4 (CRITICALITY_SCREEN), [20 §10] | Watch; kết quả luôn là STRESS (ADR-047) |

**Kết luận của nguồn, giữ nguyên:** để *làm* một mô phỏng Hà Nội hữu ích **không cần giải** các bài toán trên; nếu mục tiêu là dùng Hà Nội làm testbed cho một lớp thuật toán mới thì đề tài là “mô phỏng lai thích nghi đa thang–đa fidelity” dưới bốn ràng buộc **Accuracy + Conservation + Stability + Computational Budget**, với Uncertainty + Rare Events + Causal Intervention là tầng trên. Đặc tả này chọn nhánh thứ nhất (xây hệ thống hữu ích, trung thực), và để nhánh thứ hai ở dạng cổng nghiên cứu.

#### 16.5.3 Công thức nguồn lưu nguyên (chưa triển khai; nhãn U)

$$M_t^\ast=\arg\min_{M}\Big[C_{\mathrm{compute}}(M)+\lambda_1E_{\mathrm{pred}}(M)+\lambda_2E_{\mathrm{cons}}(M)+\lambda_3U(M)\Big]\quad\text{s.t.}\quad\mathrm{Stable}(M)=1,\ \ \mathrm{PhysicalConstraints}(M)=1.$$

$$\mathrm{VOI}=\mathbb E[\text{cải thiện chất lượng quyết định}]-C_{\mathrm{compute}};\qquad \mathrm{VOI}>0\Rightarrow\text{tăng fidelity},\quad \mathrm{VOI}<0\Rightarrow\text{giữ nguyên}.$$

$$w^\ast=\arg\max_{w\in\mathcal W}D(X_T),\qquad u^\ast=\arg\min_uD(X_T\mid w^\ast),\qquad X_{t+1}=M_t^\ast(X_t,u_t,w_t),\qquad P(X_t\mid Y_{1:t})\ \text{(DA liên tục)}.$$

Ngân sách tính $B=\sum_kB_k$ (ví dụ $B=10^6$ GPU-giây chia cho lũ, giao thông, điện, dân cư, không khí, logistics) và mục tiêu $\max$ (chất lượng quyết định)/(chi phí tính) là bài toán “phân bổ fidelity thích nghi” (họ 22). **Đối chiếu trong đặc tả:** ba công thức trên chỉ tồn tại ở dạng *phát biểu*. Phần được triển khai là bản thủ công, tất định, có kiểm thử: thang degrade 0–4 (§13.3.5) với quy tắc “không tự đổi mô hình”; ngân sách ensemble §12.4; focus zone §3.7.3. Một bộ điều khiển học được chỉ được phép đề xuất **trong tập an toàn** và phải thắng baseline quy tắc trong ablation (ADR-022, TST-AI-03).


### 16.6 Phụ lục Tier-3 (v2 Phần XIV) sau khi NB-01 được thu hẹp

**Vai trò.** v2 Phần XIV là “phụ lục thuật toán” cho các hệ Tier 3 của tài liệu gốc: mục đích là chứng minh mỗi ý tưởng *có thể* được công thức hóa nghiêm túc, **không** đề xuất xây (v2 §II.1, §XIII). Sau khi mở rộng đa ngành (ADR-044…052) thu hẹp NB-01, hậu cần quốc gia (nay là cung ứng hàng thiết yếu, `MOD-SUP`) và bệnh viện (nay là `MOD-HLT`) **đã chuyển vào T2-SP** (P12; mô hình ở [20 §8] và [20 §6]); hàng không, cảng biển và vệ tinh **vẫn là T3: không xây, không phụ thuộc, không có ví dụ chạy trong CI**. Công thức được giữ để không mất kiến thức (TST-DOC-03). Số liệu dưới đây là đầu ra `calc16_tier3_catalogue.py` (**C**) trừ khi ghi khác; chúng chỉ trở thành ca golden nếu một ADR sau này mở T3.

| # | Hệ (v2 §XIV) | Mô hình / công thức (nguồn) | Lớp độ phức tạp (T) | Trạng thái sau mở rộng đa ngành | Nơi |
|---|---|---|---|---|---|
| 1 | Không lưu | thời điểm tiếp cận gần nhất (CPA) và Velocity Obstacle (Fiorini–Shiller 1998) | $O(1)$ mỗi cặp; mọi cặp $O(n^2)$ nếu không có chỉ mục không gian | T3, không xây | §16.6.1–§16.6.2 |
| 2 | Cảng — cần cẩu | lập lịch máy song song $P\parallel C_{\max}$ | NP-khó (mạnh); LPT có cận $4/3-1/(3m)$ | T3, không xây | §16.6.3 |
| 3 | Cảng — xe tự hành (AGV) | VRP (đã trình bày ở §11.6) | NP-khó | T3; VRP chỉ là tham chiếu | §11.6 |
| 4 | Cảng — bãi container | xếp/chuyển container với ràng buộc LIFO | NP-khó (T; chưa tra lại) | T3, không xây | – |
| 5 | Logistics | luồng chi phí nhỏ nhất | đa thức (đường ngắn liên tiếp, network simplex) | **chuyển** sang `MOD-SUP` (T2-SP, P12) | [20 §8], §16.6.5 |
| 6 | Bệnh viện | mạng hàng đợi Jackson (M/M/c nối tiếp) + hàng đợi ưu tiên theo điểm độ nặng | dạng tích (product form); heap $O(\log n)$ mỗi thao tác | **chuyển** sang `MOD-HLT` (T2-SP, P12) | [20 §6], §16.6.5 |
| 7 | Vệ tinh | Kepler hai vật + RK4 | ODE; RK4 bậc 4 | T3 (phần lạc đề rõ nhất, v2 Vấn đề 6), không xây | §16.6.4 |

**Quy tắc mở một mục T3.** Cần (i) ADR mới sửa NB-01; (ii) pha và cổng riêng; (iii) dữ liệu tổng hợp hoặc nguồn mở (ADR-050); (iv) đánh giá an toàn và pháp lý — không lưu và hàng hải là miền an toàn tính mạng nên đầu ra phải mang nhãn “không dùng cho vận hành”; (v) **không** tạo phụ thuộc ngược từ T0–T2 sang mục T3.

#### 16.6.1 CPA (không lưu, hàng hải)

$$t_{\mathrm{CPA}}=-\frac{(\mathbf r_1-\mathbf r_2)\cdot(\mathbf v_1-\mathbf v_2)}{\lVert\mathbf v_1-\mathbf v_2\rVert^{2}},\qquad d_{\mathrm{CPA}}=\big\lVert(\mathbf r_1-\mathbf r_2)+t_{\mathrm{CPA}}(\mathbf v_1-\mathbf v_2)\big\rVert .$$

Xung đột dự báo khi $t_{\mathrm{CPA}}>0$ và $d_{\mathrm{CPA}}<D_{\mathrm{sep}}$ (khoảng cách phân cách tối thiểu). Hai trường hợp suy biến phải xử lý riêng, vì công thức chia cho $\lVert\Delta\mathbf v\rVert^{2}$: (a) $t_{\mathrm{CPA}}\le0$ ⇒ điểm gần nhất nằm trong quá khứ, khoảng cách đang tăng, dùng khoảng cách hiện tại; (b) $\lVert\Delta\mathbf v\rVert^{2}<\epsilon$ ⇒ khoảng cách không đổi, vi phạm khi và chỉ khi $\lVert\Delta\mathbf r\rVert<D_{\mathrm{sep}}$. Các ca kiểm (C; đơn vị tùy ý, $\mathbf r_1=(0,0)$, $\mathbf v_1=(1,0)$):

| Ca | $\mathbf r_2,\ \mathbf v_2$ | $t_{\mathrm{CPA}}$ | $d_{\mathrm{CPA}}$ | $D_{\mathrm{sep}}$ | Kết luận |
|---|---|---|---|---|---|
| đối đầu lệch | $(10,5),\ (-1,0)$ | 5.0000 | 5.0000 | 4 | không xung đột |
| nt. | $(10,5),\ (-1,0)$ | 5.0000 | 5.0000 | 6 | xung đột |
| rời xa | $(-10,5),\ (-1,0)$ | −5.0000 | 11.1803 (hiện tại) | 4 | không |
| cắt ngang | $(5,-5),\ (0,1)$ | 5.0000 | 0.0000 | 2 | xung đột |
| cùng vận tốc | $(3,1),\ (1,0)$ | không xác định | 3.1623 (không đổi) | 4 | đã vi phạm tức thời |

#### 16.6.2 Velocity Obstacle (nón vận tốc cấm)

Với tác tử A và vật cản B, bán kính gộp $R=R_A+R_B$, vị trí tương đối $\mathbf p=\mathbf r_B-\mathbf r_A$, vận tốc tương đối $\mathbf u=\mathbf v_A-\mathbf v_B$:

$$\mathrm{VO}=\big\{\mathbf u:\ \exists\,t>0,\ \lVert t\,\mathbf u-\mathbf p\rVert<R\big\},$$

là hình nón (tổng Minkowski của đĩa cản với tia vận tốc) có nửa góc $\arcsin(R/\lVert\mathbf p\rVert)$ quanh hướng $\mathbf p$; bản “có chân trời” cắt cụt nón ở thời gian $\tau$. Vận tốc mới được chọn **ngoài** nón và gần vận tốc mong muốn nhất. Ví dụ (C): $\mathbf p=(10,0.5)$, $R=1$, tốc độ 2, B đứng yên ⇒ nửa góc $5.7320^\circ$ quanh trục $2.8624^\circ$, nón $[-2.8696^\circ,\ 8.5944^\circ]$. Hướng $0^\circ$ nằm trong nón (khoảng cách nhỏ nhất $0.5<R$ tại $t=5$); đổi hướng nhỏ nhất để thoát là $2.8696^\circ$. Kiểm trực tiếp khớp với phép thử nón: hướng $-2.0^\circ$ và $8.0^\circ$ vẫn va chạm (khoảng cách nhỏ nhất 0.8487 và 0.8966); hướng $-2.9^\circ$ và $8.7^\circ$ thoát (1.0053 và 1.0184).

#### 16.6.3 Lập lịch cần cẩu: $P\parallel C_{\max}$ và danh sách LPT

Phân công $n$ công việc có thời gian $p_j$ cho $m$ máy giống nhau để cực tiểu thời điểm hoàn thành $C_{\max}$: NP-khó (mạnh). Heuristic LPT (xếp công việc theo thời gian giảm dần, luôn giao cho máy đang ít tải nhất) có cận $C_{\max}^{\mathrm{LPT}}/C_{\max}^{\ast}\le4/3-1/(3m)$ (T; Graham 1969, chưa tra lại trong phiên này). Kiểm bằng liệt kê toàn bộ phép gán (C):

| $m$ | công việc | LPT | tối ưu | tỉ số | cận $4/3-1/(3m)$ |
|---|---|---|---|---|---|
| 2 | 3, 3, 2, 2, 2 | 7 | 6 | 1.1667 | 1.1667 |
| 3 | 5, 5, 4, 4, 3, 3, 3 | 11 | 9 | 1.2222 | 1.2222 |
| 4 | 7, 7, 6, 6, 5, 5, 4, 4, 4 | 15 | 12 | 1.2500 | 1.2500 |

Cận **đạt dấu bằng** ở cả ba ca (ca xấu nhất cổ điển). Cần cẩu thật còn có ràng buộc không giao nhau và thứ tự bốc dỡ, nên $P\parallel C_{\max}$ chỉ là bài toán nền.

#### 16.6.4 Kepler hai vật và RK4

$$\ddot{\mathbf r}=-\frac{GM}{r^{3}}\mathbf r,\qquad E=\tfrac12\lVert\mathbf v\rVert^{2}-\frac{GM}{r}\ \ (\text{bảo toàn}).$$

Kiểm tích phân (C; $GM=1$, 10 chu kỳ $T=2\pi$, đo $\max\lvert\Delta E\rvert$):

| Bước $\Delta t$ | quỹ đạo tròn | $e=0.5$ (khởi tại cận điểm) | tỉ số khi giảm đôi bước (tròn / $e=0.5$) |
|---|---|---|---|
| 0.100 | $8.74\times10^{-6}$ | $1.53\times10^{-3}$ | – |
| 0.050 | $2.73\times10^{-7}$ | $4.85\times10^{-5}$ | 32.0 / 31.6 |
| 0.025 | $8.52\times10^{-9}$ | $1.63\times10^{-6}$ | 32.0 / 29.7 |

Sai số năng lượng giảm khoảng 30 lần mỗi lần giảm đôi bước (đạt hoặc vượt bậc 4 mong đợi). Với quỹ đạo tròn có kiểm tra giải tích (T): hệ số khuếch đại của RK4 trên phép quay thuần là $\lvert R(i\theta)\rvert^{2}=1-\theta^{6}/72+\theta^{8}/576$, nên sau $20\pi/\theta$ bước biên độ bình phương mất $\approx0.8727\,\theta^{5}$; giá trị này là $8.73\times10^{-6}$, $2.73\times10^{-7}$, $8.52\times10^{-9}$ cho ba bước trên — khớp số đo trong 0.2 %. (Sai số vị trí cuối **không** dùng làm thước đo ở đây vì $10T$ không là bội của $\Delta t$.) RK4 không được đặc tả ở §2–§15 vì không module nào cần ODE bậc cao; ghi ở đây để nếu T3 được mở thì có sẵn phép thử bậc.

#### 16.6.5 Hai mục đã chuyển vào Sector Pack (công thức nguồn được giữ nguyên)

**Luồng chi phí nhỏ nhất (v2 §14.3; nay thuộc [20 §8]).**

$$\min\sum_{(i,j)\in E}c_{ij}x_{ij}\quad\text{s.t.}\quad\sum_jx_{ij}-\sum_jx_{ji}=b_i\ \ \forall i,\qquad 0\le x_{ij}\le u_{ij},$$

$b_i>0$ nguồn cung, $b_i<0$ nơi tiêu thụ, $c_{ij}$ chi phí đơn vị, $u_{ij}$ sức chứa cạnh. Ma trận liên thuộc đồ thị là toàn phần đơn mô-đun (T) nên $b,u$ nguyên cho nghiệm đỉnh nguyên; giải được trong thời gian đa thức bằng đường ngắn liên tiếp hoặc network simplex — bài toán *dễ nhất* trong nhóm “tham vọng” của tài liệu gốc.

**Mạng Jackson (v2 §14.4; nay thuộc [20 §6]).** Mạng mở với tốc độ đến ngoài $\boldsymbol\gamma$ và ma trận định tuyến $P$: phương trình lưu lượng $\boldsymbol\lambda=\boldsymbol\gamma+P^{\mathsf T}\boldsymbol\lambda$, tức $\boldsymbol\lambda=(I-P^{\mathsf T})^{-1}\boldsymbol\gamma$; ổn định khi $\rho_i=\lambda_i/(c_i\mu_i)<1$ với mọi trạm $i$; phân phối dừng là tích các phân phối biên M/M/$c_i$ (T; Jackson 1957). Thứ tự phục vụ tại trạm theo điểm độ nặng (heap nhị phân). Công thức Erlang-C cho một trạm M/M/$c$ đã có ở §6.3 (cổng soát vé); mô hình bệnh viện đầy đủ (giường, ICU, dịch) là việc của [20 §6].

### 16.7 Độ phức tạp tính toán (nhãn T)

Mục này giữ **Phụ lục “Bảng tổng hợp thuật toán” của v2** và bổ sung các thuật toán mà đặc tả đã thêm. Độ phức tạp là cận tiệm cận **lý thuyết** (T), dùng để *định cỡ và chọn thuật toán*; **không** thay cho đo thực tế (BM-SIM, ASM-24) và không tiêu chí chấp nhận nào dựa vào chúng.

#### 16.7.1 Bảng thuật toán → độ phức tạp → nơi trong đặc tả

| # | Hệ / bài toán | Thuật toán (loại bài toán) — nguồn | Độ phức tạp (nguồn) | Nơi và ghi chú của đặc tả |
|---|---|---|---|---|
| 1 | Giao thông vi mô | IDM + MOBIL (ODE) | $O(n)$/tick (có chỉ mục không gian) | §3.7; chỉ trong focus zone (P6); tìm lân cận theo làn ⇒ tuyến tính |
| 2 | Giao thông vĩ mô | LWR / CTM (PDE hyperbolic) | $O(\#\text{ô})$/tick | §3.3; vector hóa NumPy (ASM-24) |
| 3 | Định tuyến một xe | Dijkstra / A* (tìm kiếm đồ thị) | $O((V+E)\log V)$ | §4.3 (Dijkstra biên dịch, P2-SIM-02); A* là tùy chọn |
| 4 | Định tuyến quy mô lớn | Contraction Hierarchies (đồ thị + tiền xử lý) | $O(\log V)$/truy vấn sau tiền xử lý | **Watch**: chưa đặc tả; cân nhắc khi ngân sách ASG vượt (đo ở BM-SIM) |
| 5 | Phân bổ luồng | Frank–Wolfe / Beckmann (tối ưu lồi) | $O(\text{vòng lặp}\times\text{Dijkstra})$ | §4.3 |
| 6 | Tín hiệu cố định | công thức Webster (công thức đóng) | $O(1)$ | §5.2 |
| 7 | Tín hiệu thích nghi | max-pressure (điều khiển phân tán) | $O(\text{bậc nút})$/bước | §5.5 |
| 8 | Điều độ đoàn tàu | MILP (tuyến tính hóa nhị phân) | NP-khó tổng quát | §6.6 (phân bổ tàu cỡ nhỏ) |
| 9 | Điều phối xe cứu hộ | VRP + MTZ (MILP) | NP-khó | §11.6 (tham chiếu, Watch); điều phối cấp cứu: [20 §9] |
| 10 | Lưới điện thời gian thực | DC power flow (hệ tuyến tính) | $O(n)$–$O(n^3)$ tùy thưa/đặc | §9.2 (Cholesky thưa) |
| 11 | Lưới điện chi tiết | AC power flow, Newton–Raphson (phi tuyến) | $O(n^3)$/vòng lặp | §9.3 (đối chiếu) |
| 12 | Cascade điện | Motter–Lai (mô phỏng lặp) | $O(\lvert E\rvert)$/bước lan truyền | §8.4 |
| 13 | Ngập lụt | diffusive-wave cellular (PDE parabolic gần đúng) | $O(\#\text{ô})$/tick | §7.5 (bước thích nghi) |
| 14 | Chất lượng không khí | Gaussian plume (đại số) | $O(1)$/điểm truy vấn | §10.3 |
| 15 | Đa mục tiêu | ε-constraint / NSGA-II | tùy phương pháp con | §11.5 |
| 16 | Điều khiển động | MPC (điều khiển tối ưu) | $O(\text{một lần giải QP/MILP})$/bước | §11.4 |
| 17 | RL (demo, một nút giao) | DQN / PPO (học tăng cường) | hàng trăm nghìn+ episode | §14.3–§14.4: bandit trước, RL chỉ sau ablation §14.7 |
| 18 | Hạ tầng trọng yếu | betweenness Brandes (phân tích đồ thị) | $O(VE)$ | §15.4 |
| 19 | Độ nhạy tham số | chỉ số Sobol (phân rã phương sai) | $O(N(k+2))$ mẫu | §12.5 |
| 20 | Hợp nhất dữ liệu đa nguồn | trọng số nghịch đảo phương sai / Kalman (ước lượng Bayes) | $O(1)$/lần hợp nhất | §12.6; σ theo lớp nguồn ở [01 §6] |
| 21 | Thấm / thành phần liên thông | BFS hoặc DSU, quét $R\times\lvert f\text{-lưới}\rvert$ | $O(R\,\lvert f\rvert\,(n+m))$ | §15.5 |
| 22 | $k$-core | bóc đỉnh bậc nhỏ nhất (EV-069) | $O(m)$ | §15.6 |
| 23 | Cascade phụ thuộc lẫn nhau | lặp đến điểm dừng | $O(\text{vòng}\cdot(n+m))$; số vòng tăng khi $p\to p_c$ | §15.7 |
| 24 | Trạng thái Cortex | lan truyền thông điệp có kiểu | $O(L\,\lvert\mathcal E\rvert\,d^2)$ | §14.2 |
| 25 | LinUCB | cập nhật Sherman–Morrison | $O(d^2)$/cập nhật | §14.3 |
| 26 | Conformal chia tách; ACI | phân vị hiệu chỉnh; cập nhật $\alpha_t$ | $O(n\log n)$ một lần; $O(1)$/bước | §14.8 |
| 27 | CUSUM; Mahalanobis/NIS | cập nhật đệ quy; Cholesky | $O(1)$/bước; $O(d^2)$/bước sau $O(d^3)$ một lần | §14.9 |
| 28 | EWS cuốn chiếu | tổng chạy (chưa kể khử xu hướng); bootstrap $\times B$ | $O(T)$ cho thống kê; $O(BT)$ cho null | §15.9 |

Hàng 4 là **khoảng trống có chủ đích**: đặc tả không định nghĩa Contraction Hierarchies; nếu đo đạc ở P2 cho thấy phân bổ luồng vượt ngân sách ([01 §12.2]), mở ADR và ca đối chứng với Dijkstra (cùng đường đi, cùng chi phí) trước khi dùng.

#### 16.7.2 Lớp độ phức tạp của các bài toán trong dự án (T; chưa tra lại trong phiên này)

| # | Bài toán | Lớp (T) | Hệ quả thiết kế | Nơi |
|---|---|---|---|---|
| 1 | Đường ngắn nhất, trọng số không âm | P | giải đúng; chi phí là yếu tố duy nhất | §4.3 |
| 2 | Cân bằng người dùng với chi phí đơn điệu | bài toán lồi (Beckmann): giải tới dung sai trong thời gian đa thức | dừng theo khoảng cách tương đối, không theo số vòng | §4.1, §4.3 |
| 3 | Luồng cực đại / luồng chi phí nhỏ nhất / bài toán gán | P (cấu trúc đơn mô-đun) | dùng LP hoặc thuật toán chuyên biệt, nghiệm nguyên | [20 §8], [20 §9] |
| 4 | LP (OPF một chiều, LP bơm), QP lồi (MPC tuyến tính) | P (nội điểm); simplex tệ nhất mũ nhưng thường nhanh | giải đúng bằng bộ giải chuẩn | §9.5, §11.4 |
| 5 | AC-OPF | không lồi; độ khó tổng quát cao (kết quả NP-khó đã công bố; trích dẫn **U**) | dùng DC làm mặc định; AC chỉ đối chiếu | §9.3, §9.5 |
| 6 | VRP, lập lịch tàu (MILP), $P\parallel C_{\max}$, chuyển container | NP-khó | cỡ nhỏ hoặc heuristic có cận (§16.6.3) | §6.6, §11.6, §16.6 |
| 7 | Chọn $k$ nút/cạnh để loại sao cho phá liên thông nhiều nhất (“critical node problem”) | NP-khó | betweenness chỉ là heuristic sàng lọc, **không** bảo đảm tối ưu | §15.4 |
| 8 | Cân bằng Nash trò chơi hai người tổng quát | PPAD-đầy đủ | trò chơi nhỏ, giải tường minh; không tuyên bố giải trò chơi lớn | §4.5 |
| 9 | Bilevel / Stackelberg | NP-khó (ngay với LP–LP) | quét lưới + sàng lọc, không khẳng định tối ưu toàn cục | §4.5.2 |
| 10 | MDP hữu hạn chân trời / POMDP hữu hạn chân trời | P / PSPACE-đầy đủ | Cortex dùng bandit và CMDP xấp xỉ; không đòi tối ưu | §14.3–§14.4 |
| 11 | Đạt-được (reachability) của hệ lai tổng quát | không quyết định được | shield là bảo đảm **tương đối với simulator**, không phải chứng minh | §14.5 |
| 12 | Đếm đường ngắn nhất $\sigma_{st}$ / đếm mọi đường đi đơn | P (BFS) / #P-đầy đủ | Brandes chỉ cần $\sigma$ của đường ngắn nhất | §15.4 |
| 13 | Số kịch bản bảo phủ cả không gian tham số | $10^{10}$ cho 10 biến × 10 mức (nguồn) | lấy mẫu và phễu sàng lọc, không duyệt | §16.5.1, §15.4 |

#### 16.7.3 Định cỡ chi phí ở kích thước giả định (C; ASM, không phải dữ liệu Hà Nội)

Đồ thị $n=40\,000$ nút, $m=100\,000$ cạnh; ma trận $n_b=300$ nút điện; $k=12$ tham số, $N=1024$.

| Phép tính | Công thức | Giá trị |
|---|---|---|
| Dijkstra heap nhị phân, một gốc | $(m+n)\log_2n$ | $2.14\times10^{6}$ thao tác |
| Brandes đúng | $n\,m$ | $4.0\times10^{9}$ (một lượt BFS: $10^{5}$) |
| $k$-core | $m$ | $10^{5}$ |
| DC power flow, LU đặc ($n_b=300$) | $n_b^3/3$ | $9.0\times10^{6}$ flop |
| Sobol (Saltelli) | $N(k+2)$ | 14 336 lần chạy |

Thông điệp: Brandes đúng và phân bổ luồng (nhiều gốc × nhiều vòng) là hai chi phí lớn; mọi thứ còn lại nhỏ so với một run đầy đủ. Sobol quyết định bằng số lần chạy mô phỏng chứ không bằng độ phức tạp thuật toán — vì vậy §12.5 giới hạn số tham số $k$ trước khi quét.

### 16.8 Thang thuật toán nâng cao → research (sổ cái cho `attachment-53750508`)

**Nguồn.** Tệp xếp thuật toán thành bốn tầng — **Nâng cao**, **Rất nâng cao**, **Siêu nâng cao**, **Cực kỳ nâng cao / Research** — kèm “cây kỹ năng” và lộ trình học; tổng 197 mục trong 18 nhóm. Đây là bản đồ kiến thức thuật toán thi đấu và nghiên cứu, **không** là danh sách tính năng. Đặc tả dùng nó hai việc: (a) sổ cái không mất kiến thức (TST-DOC-03): mỗi mục có nơi dùng hoặc nhãn; (b) bản đồ kỹ năng cho agent triển khai (§16.8.2). Nhãn: Core / Partial / Watch như §16.1; **Ref** ở đây có nghĩa “không có chỗ dùng trong mô hình nào của đặc tả; giữ để biết là ngoài phạm vi, hoặc chỉ là chi tiết cài đặt/oracle kiểm thử”. Mệnh đề “(đề xuất, U)” đánh dấu *ý tưởng của đặc tả* chưa nằm trong nguồn.

#### 16.8.1 Sổ cái 18 nhóm

| # | Tầng · nhóm | Mục nguồn | Đặc tả dùng ở đâu | TT |
|---|---|---|---|---|
| 1.1 | Nâng cao · cấu trúc dữ liệu | Segment Tree; Lazy Segment Tree; Fenwick Tree nâng cao; Sparse Table; DSU; Trie; Persistent Segment Tree; Treap; Splay Tree; AVL/Red-Black; Heap nâng cao; Monotonic Stack/Queue; HLD; Centroid Decomposition; Link-Cut Tree | **Heap:** hàng đợi sự kiện khóa ghép `(sim_time, priority, seq)` (§2.2, `MOD-CLK`) và Dijkstra (§4.3) — Core. **DSU:** thành phần liên thông và KPI-08 trong quét thấm (§15.5) — Partial (cách cài đặt). **Persistent:** nhánh/replay rẻ cho `MOD-CLK` — Watch (hiện dùng checkpoint 600 s và replay). Còn lại: không có chỗ dùng (mạng đường không phải cây; cộng dồn mưa là tuần tự, §7.3) | Core · Partial · Watch · Ref |
| 1.2 | Nâng cao · đồ thị | Dijkstra; Bellman-Ford; Floyd-Warshall; 0-1 BFS; A*; Topological Sort; SCC (Tarjan/Kosaraju); Bridges & Articulation Points; Euler Path/Tour; MST (Kruskal/Prim); Max Flow (Dinic); Min-Cost Max-Flow; Bipartite Matching; Hungarian; 2-SAT | **Dijkstra:** §4.3 — Core. **Topological Sort, SCC:** kiểm INV-20 (đồ thị phụ thuộc không-trễ phải là DAG) và tìm thành phần liên thông mạnh chính của đồ thị đường có hướng — Partial (§13.8, [20 §1]). **Bridges/Articulation Points** (Tarjan, $O(n+m)$): bước sàng lọc 0 của §15.4 (nút cầu ở ví dụ §15.4) — Partial. **Min-Cost Max-Flow, Bipartite Matching, Hungarian:** phân phối hàng thiết yếu ([20 §8]), điều phối cấp cứu và đội sửa ([20 §9], [20 §3]) — Partial (cam kết cho [20]). **Floyd–Warshall:** oracle kiểm thử trên đồ thị nhỏ (TST-UNIT-02) — Ref. **A\*:** tùy chọn tăng tốc truy vấn đơn — Ref. Còn lại (Bellman–Ford, 0-1 BFS, Euler, MST, Dinic, 2-SAT): Ref | Core · Partial · Ref |
| 1.3 | Nâng cao · quy hoạch động | Knapsack nâng cao; Bitmask DP; Digit DP; Tree DP; Interval DP; DAG DP; DP trên trạng thái; DP tối ưu bằng Convex Hull Trick; Divide & Conquer Optimization; Knuth Optimization; Monotonic Queue Optimization | **DP lùi trên trạng thái:** đệ quy nhân viability $K_{i+1}=\{x\in K:\exists u,\ f(x,u)\in K_i\}$ (§15.10) và MDP/CMDP (§14.4) — Partial. **Bitmask DP:** chỉ để liệt kê đối chiếu ví dụ TSP 4 nút (§11.6) — Ref. **Knapsack:** chọn danh mục gia cố dưới ngân sách ([20 §3], [20 §7]; chưa đặc tả) — Watch. Còn lại: Ref | Partial · Watch · Ref |
| 1.4 | Nâng cao · chuỗi | KMP; Z Algorithm; Rolling Hash; Manacher; Aho–Corasick; Suffix Array; Suffix Automaton; Suffix Tree | Không mô hình nào dùng chuỗi; chuỗi băm INV-13 dùng hàm băm mật mã, không phải rolling hash. Khớp tên địa danh ở đường nạp dữ liệu (PIPE, [11]) có thể dùng Aho–Corasick hoặc KMP như chi tiết cài đặt | Ref |
| 1.5 | Nâng cao · toán/số học | Extended Euclid; Modular Inverse; CRT; Fast Power; Sieve nâng cao; Euler Totient; Möbius; Linear Sieve; Matrix Exponentiation; FFT | **Matrix Exponentiation, Fast Power:** chuỗi Neumann $\sum_j(A^\ast)^j$ (§15.7) và chuỗi Markov — Ref (gợi ý cài đặt). **FFT:** nền của FNO (§14.10) — Watch. Còn lại: Ref | Watch · Ref |
| 2.1 | Rất nâng cao · đồ thị | Dinic tối ưu; Push–Relabel; Blossom; General Matching; Min-Cost Flow nâng cao; Dominator Tree; Tree Contraction; Centroid Decomposition nâng cao; Link-Cut Tree; Euler Tour Tree; Dynamic Connectivity; Offline Dynamic Connectivity; DSU Rollback | **Offline Dynamic Connectivity + DSU Rollback:** tính KPI-08$(t)$ trên toàn dòng thời gian đóng/mở cạnh của một run trong một lượt hậu xử lý thay vì quét lại từng bước — Watch (đề xuất, U). **Dominator Tree:** tìm nút nằm trên *mọi* đường cấp từ nguồn tới cơ sở trọng yếu trong đồ thị phụ thuộc ([20 §1], [20 §10]) — Watch (đề xuất, U). **Min-Cost Flow:** xem 1.2. Còn lại: Ref | Watch · Ref |
| 2.2 | Rất nâng cao · cấu trúc dữ liệu | Persistent Data Structures; Persistent Segment Tree; Persistent Treap; Wavelet Tree; Wavelet Matrix; Range Tree; KD-Tree; Li Chao Tree; Link-Cut Tree; Dynamic Tree; Merge Sort Tree; Fractional Cascading | **Persistent:** như 1.1 — Watch. **KD-Tree, Range Tree:** truy vấn lân cận không gian (khớp bản đồ, cơ sở gần nhất theo khoảng cách Euclid); cơ sở gần nhất *theo thời gian di chuyển* dùng đồ thị (§4.3), chỉ mục không gian thật chọn ở [03] — Ref. Còn lại: Ref | Watch · Ref |
| 2.3 | Rất nâng cao · chuỗi | Suffix Automaton nâng cao; Suffix Tree; Generalized Suffix Automaton; Palindromic Tree/Eertree; Lyndon Factorization; Duval; String Matching nâng cao; Online String Algorithms | Không dùng | Ref |
| 2.4 | Rất nâng cao · tối ưu quy hoạch động | Convex Hull Trick; Li Chao Tree; Divide & Conquer DP; Knuth Optimization; SMAWK; Aliens Trick; Lagrangian Relaxation; Min-Plus Convolution | **Lagrangian Relaxation:** Lagrangian của CMDP (§14.4) và phân rã đối ngẫu giữa các ngành (§14.11) — Core. Còn lại (kể cả Aliens Trick, một kỹ thuật Lagrange cho ràng buộc đếm): Ref | Core · Ref |
| 3.1 | Siêu nâng cao · đồ thị/tổ hợp | Blossom; Matroid Intersection; Matroid Union; Generalized Matching; Minimum Cut nâng cao; Gomory–Hu Tree; Dynamic Graph Algorithms; Fully Dynamic Connectivity; Dynamic MST; Planar Graph Algorithms; Graph Minor Algorithms; Treewidth Algorithms | **Planar:** đồ thị phẳng có nút bậc ≤ 5 nên độ suy biến ≤ 5 (§15.6) — Partial (chỉ là tính chất). **Fully Dynamic Connectivity:** như 2.1 — Watch. **Treewidth:** độ rộng cây thấp của mạng đường lý giải tính hiệu quả của phân cấp co (T) — Ref. Còn lại: Ref | Partial · Watch · Ref |
| 3.2 | Siêu nâng cao · cấu trúc dữ liệu | Link-Cut Tree; Top Tree; Euler Tour Tree; Dynamic Tree; Fully Persistent DS; Retroactive DS; Range Tree; Wavelet Matrix; Succinct DS; van Emde Boas Tree; Fusion Tree; Skip List nâng cao | **Retroactive DS, Fully Persistent DS:** nhánh phản thực tế và chỉnh sửa quá khứ của nhật ký sự kiện (`MOD-CLK`, §12.7) — Watch (đề xuất, U). Còn lại: Ref | Watch · Ref |
| 3.3 | Siêu nâng cao · hình học tính toán | Convex Hull; Rotating Calipers; Line Sweep; Voronoi; Delaunay; Half-Plane Intersection; Minkowski Sum; Closest Pair; Computational Geometry 3D; 3D Convex Hull; Point Location | **Minkowski Sum:** nón VO (§16.6.2) — Ref (T3). **Line Sweep, Point Location:** giao cạnh × ô thủy văn và gán tài sản vào ô hoặc phường ở đường nạp dữ liệu (`DAT-GEO-04`, PIPE-02 ở [11]) — Ref (chi tiết cài đặt; thường dùng thư viện GIS). **Voronoi, Delaunay:** vùng Thiessen cho mưa trạm đo và TIN từ DEM — Ref (đặc tả nội suy mưa bằng IDW, §7.2, và dùng lưới DEM). Còn lại: Ref | Ref |
| 3.4 | Siêu nâng cao · lý thuyết số | Miller–Rabin; Pollard Rho; Baby-Step Giant-Step; Pohlig–Hellman; Discrete Logarithm; Quadratic Residue; Tonelli–Shanks; Fast Factorization; Multiplicative Number Theory; Prime Counting; Min_25 Sieve; Du Jiao Sieve | Không dùng trong mô hình. Liên quan mật mã của JWT/TLS/băm: **cấm tự cài đặt mật mã**, dùng thư viện đã kiểm chứng (đề xuất cho [AGENTS_RULES] và [03]) | Ref |
| 3.5 | Siêu nâng cao · đại số/đa thức | FFT; NTT; Polynomial Multiplication; Polynomial Inverse; Polynomial Division; Formal Power Series; Berlekamp–Massey; Linear Recurrence; Fast Multipoint Evaluation; Polynomial Interpolation; Number Theoretic Transform | **FFT:** như 1.5. **Polynomial Interpolation:** hồi quy đa thức hỗn loạn (PCE/collocation, §12) — Watch. **Linear Recurrence, Berlekamp–Massey:** nhận dạng hệ tuyến tính rời rạc; ước lượng AR(1) ở §15.9 dùng bình phương tối thiểu, không dùng BM — Ref. Còn lại: Ref | Watch · Ref |
| 4.1 | Research · thuật toán đồ thị | Fast Matrix Multiplication trên Graph; Spectral Graph Algorithms; Laplacian Solvers; Approximate Maximum Flow; Approximate Matching; Graph Sparsification; Spectral Sparsification; Dynamic Graph Algorithms; Distributed Graph Algorithms; Sublinear Graph Algorithms | **Spectral, Laplacian Solvers:** $B$ của DC power flow là Laplacian có trọng số của đồ thị lưới (thưa, đối xứng, nửa xác định dương); giải $B'\theta=P$ bằng Cholesky thưa hoặc PCG (§9.2); bộ giải gần-tuyến-tính kiểu Spielman–Teng chỉ là tham chiếu — Partial. **Distributed Graph Algorithms:** co-simulation phân tán (§16.3 hướng 11) — Watch. Còn lại: Ref | Partial · Watch · Ref |
| 4.2 | Research · tối ưu hóa | Linear Programming; Integer Programming; Mixed Integer Programming; Convex Optimization; Non-convex Optimization; Interior Point Methods; Simplex; Semidefinite Programming; Online Optimization; Robust Optimization; Stochastic Optimization; Approximation Algorithms | **LP:** OPF một chiều và LP bơm trước mưa (§9.5, §11.4) — Core. **MIP:** phân bổ tàu (§6.6); VRP (§11.6, Watch). **Convex:** UE/Beckmann (§4.1), QP của MPC (§11.4) — Core. **Non-convex:** AC-OPF (§9.3, đối chiếu), NSGA-II (§11.5), Nelder–Mead/SPSA (§11.3) — Partial. **Online Optimization:** bandit (§14.3). **Robust:** RDM/DMDU ([20 §10]). **Stochastic:** SPSA (§11.3). **Approximation:** LPT (§16.6.3). **Interior Point, Simplex:** bên trong bộ giải (HiGHS, §11.4) — Ref. **SDP:** nới lỏng OPF kiểu Lavaei–Low — Ref | Core · Partial · Watch · Ref |
| 4.3 | Research · thuật toán ngẫu nhiên | Monte Carlo; Las Vegas; Randomized Graph Algorithms; Randomized Divide & Conquer; LSH; Randomized Numerical Linear Algebra | **Monte Carlo:** §12.4 — Core. **Randomized Graph Algorithms:** ước lượng betweenness theo $k$ nguồn trụ (§15.4) — Partial. Còn lại: Ref | Core · Partial · Ref |
| 4.4 | Research · lý thuyết độ phức tạp | P/NP; NP-Completeness; co-NP; PSPACE; EXPTIME; Parameterized Complexity; Fixed-Parameter Tractability; Approximation Complexity; Communication Complexity; Circuit Complexity; Quantum Complexity | Phân loại các bài toán của dự án: §16.7.2 (P, NP-khó, PPAD, PSPACE, không quyết định được) và cận xấp xỉ LPT (§16.6.3). Parameterized/FPT, communication, circuit, quantum: không dùng | Ref |

#### 16.8.2 Cây kỹ năng, lộ trình và bản đồ kỹ năng cho agent triển khai

**Lộ trình học của nguồn (giữ nguyên thứ tự).** Cơ bản: Array → Linked List → Stack → Queue → Tree → Hash → Graph. Nền tảng: Sorting → Binary Search → Greedy → BFS/DFS → DP. Nâng cao: Segment Tree → DSU → Trie → Dijkstra → SCC → Flow → HLD. Rất nâng cao: Persistent DS → Link-Cut Tree → Centroid Decomposition → Suffix Automaton → FFT → Advanced DP. Siêu nâng cao: Blossom → Matroid → Dynamic Graph → Computational Geometry → Advanced Number Theory → Formal Power Series. Research: Approximation → Randomized Algorithms → Optimization → Complexity Theory → Spectral Algorithms → Distributed Algorithms. Nguồn lưu ý: HLD mới ở tầng “nâng cao”, chưa phải siêu nâng cao; còn Link-Cut Tree, Blossom, Matroid Intersection, Min_25 Sieve, Formal Power Series, Dynamic Graph và tối ưu hóa nâng cao mới bắt đầu vào vùng rất khó.

**Kết luận của nguồn cho mục tiêu AI/ML + Systems + Cybersecurity + nghiên cứu CS.** Không cần học hết lập trình thi đấu; quan trọng hơn là nắm chắc bảy trụ cột **Graph, DP, Cấu trúc dữ liệu, Tối ưu hóa, Xác suất, Đại số tuyến tính, Độ phức tạp**. Đây cũng chính là bảy trụ cột mà một agent triển khai đặc tả này phải thành thạo:

| # | Trụ cột (nguồn) | Thuật toán cần thành thạo trong T0–T2 | Nơi trong đặc tả | Oracle kiểm thử |
|---|---|---|---|---|
| 1 | Graph | BFS/DFS, Dijkstra (khởi động ấm), topological sort + SCC, cầu/khớp, DSU, Brandes, $k$-core | §3.8, §4.3, §15.4–§15.7, §13.8 | Floyd–Warshall và đếm vét cạn trên đồ thị nhỏ (TST-UNIT-02) |
| 2 | DP | đệ quy lùi viability, MDP hữu hạn chân trời | §15.10, §14.4 | công thức đóng $x_{\min}+N(d-u_{\max})$ (§15.10) |
| 3 | Cấu trúc dữ liệu | heap khóa ghép cho hàng đợi sự kiện, chỉ mục không gian cho lân cận | §2.2, [01 §3], [03] | lặp lại bit-đúng (INV-13) |
| 4 | Tối ưu hóa | LP/QP bằng bộ giải chuẩn, ε-constraint, NSGA-II, SPSA, Lagrange | §9.5, §11.3–§11.5, §14.4, §14.11 | nghiệm giải tích ca nhỏ (§11.7), đối ngẫu mạnh |
| 5 | Xác suất | RNG theo luồng khóa `DAT-PRM-15`, Monte Carlo + KTC, conformal, CUSUM | §12.4, §14.8–§14.9 | độ phủ và sai số chuẩn (TST-CONV-04, TST-VAL-07) |
| 6 | Đại số tuyến tính | Cholesky thưa/PCG, phân rã riêng, chuỗi Neumann, Newton | §9.2, §15.7, §8.5 | nghiệm so khớp $\le10^{-9}$ tương đối (§1.3) |
| 7 | Độ phức tạp | đọc cận tiệm cận, biết bài toán nào NP-khó để không đòi tối ưu | §16.7 | – |


### 16.9 Tài liệu tham khảo và công cụ của v2 → nơi dùng trong đặc tả

**Quy tắc.** Một tài liệu chỉ được coi là **đã dùng** khi có nơi định nghĩa mô hình tương ứng; nhãn ở cột cuối là mức kiểm chứng của *công thức đang dùng* (C đã tính lại bằng script; W đã tra online, kèm EV; T kiến thức giáo trình/bài báo kinh điển chưa đối chiếu lại; “Ref” = không dùng trong mô hình, chỉ để tra cứu). Không có tài liệu nào ở bảng dưới được dùng làm tiêu chí chấp nhận (ADR-020). Chuỗi trích dẫn (tạp chí, tập, trang) của các mục nhãn T **không** được sao chép vào mã hay tài liệu chấp nhận cho tới khi tra lại; bảng chỉ ghi tác giả và năm như nguồn.

#### 16.9.1 Bốn mươi mốt tài liệu gốc theo thuật toán/mô hình (v2 §XVI)

| # | Chủ đề (v2) | Tác giả, năm (v2) | Dùng ở | Nhãn · bằng chứng |
|---|---|---|---|---|
| 1 | IDM (theo xe) | Treiber, Hennecke, Helbing (2000) | §3.7.1 | T |
| 2 | MOBIL (đổi làn) | Kesting, Treiber, Helbing (2007) | §3.7.2 | T |
| 3 | PDE giao thông LWR | Lighthill & Whitham (1955); Richards (1956) | §3.2 | T |
| 4 | Biểu đồ cơ bản Greenshields | Greenshields (1935) | §3.2 | T |
| 5 | Cell Transmission Model | Daganzo (1994) | §3.3 | T · C (ca 4 ô §3.3.4) |
| 6 | Chu kỳ đèn Webster | Webster (1958) | §5.2 | T · C (calc5) |
| 7 | Điều khiển max-pressure | Varaiya (2013) | §5.5 | T |
| 8 | Phân bổ luồng (Beckmann) | Beckmann, McGuire, Winsten (1956) | §4.1 | T |
| 9 | Frank–Wolfe | Frank & Wolfe (1956); LeBlanc và cs. (1975) | §4.3 | T · C (ví dụ hai đường) |
| 10 | Nghịch lý Braess | Braess (1968) | §4.4 | T · C (calc4) |
| 11 | Price of Anarchy | Roughgarden & Tardos (2002) | §4.4 | T · C (calc4) |
| 12 | Bài toán tuyến chung (phân bổ hành khách) | Spiess & Florian (1989) | không đặc tả (§6 dùng nhu cầu theo ga và logit §6.5) | Ref |
| 13 | Logit lựa chọn rời rạc | McFadden (1974) | §6.5 | T |
| 14 | Contraction Hierarchies | Geisberger và cs. (2008) | §16.7.1 hàng 4 | Watch |
| 15 | VRP | Dantzig & Ramser (1959) | §11.6 (tham chiếu) | T |
| 16 | Khử chu trình con MTZ | Miller, Tucker, Zemlin (1960) | §11.6 | T · C (ví dụ 4 nút) |
| 17 | Velocity Obstacle | Fiorini & Shiller (1998) | §16.6.2 (T3) | T · C (nón) |
| 18 | Sự cố dây chuyền Motter–Lai | Motter & Lai (2002) | §8.4 | T · C (calc8) |
| 19 | Mạng phụ thuộc lẫn nhau | Buldyrev, Parshani, Paul, Stanley, Havlin (2010) | §15.7 | **W** (EV-061) · C |
| 20 | Độ bền mạng không thang đo | Albert, Jeong, Barabási (2000) | §15.5 | T (chưa tra lại) |
| 21 | Ngưỡng thấm mạng | Cohen và cs. (2000) | §15.5 | **W** (EV-063) · C |
| 22 | Betweenness | Freeman (1977); thuật toán Brandes (2001) | §15.4 | Freeman T; Brandes **W** (EV-065) · C |
| 23 | DebtRank (cảm hứng cho điểm rủi ro hệ thống) | Battiston và cs. (2012) | §15.4 | T (chưa tra lại) |
| 24 | Nới lỏng SDP của AC-OPF | Lavaei & Low (2012) | không đặc tả (§9.5 dùng DC-OPF; AC chỉ đối chiếu §9.3) | Ref |
| 25 | Định luật Peukert | Peukert (1897) | §9.6 | T |
| 26 | Streeter–Phelps (DO sag) | Streeter & Phelps (1925) | §7.8 | T |
| 27 | Trạng thái quang dừng Leighton | Leighton (1961) | §10.5 | T |
| 28 | Hóa học khí quyển (giáo trình nền) | Seinfeld & Pandis | §10 (nền) | T |
| 29 | SCS Curve Number | USDA NRCS | §7.3 | T |
| 30 | Phương trình Manning | Manning (1889) | §7.4, §7.6 | T |
| 31 | Sóng khuếch tán (lũ) | Bates & De Roo (2000); Hunter và cs. (2005) | §7.5 | T |
| 32 | Chỉ số Sobol | Sobol (1993, 2001) | §12.5 | T · C (Ishigami) |
| 33 | Phê phán phân tích độ nhạy OAT | Saltelli & Annoni (2010) | §12.5 | T |
| 34 | Bộ lọc Kalman | Kalman (1960) | §12.6, §14.9 | T · C (calc10, calc12) |
| 35 | Simulated Annealing | Kirkpatrick, Gelatt, Vecchi (1983) | không đặc tả (hiệu chuẩn dùng SPSA/Nelder–Mead §11.3) | Ref |
| 36 | NSGA-II | Deb và cs. (2002) | §11.5 | T |
| 37 | Phương pháp ε-constraint | Haimes, Lasdon, Wismer (1971) | §11.5 | T |
| 38 | DQN | Mnih và cs. (2015) | không đặc tả | Ref |
| 39 | PPO | Schulman và cs. (2017) | §14.4 (một bước PPO với phần thưởng phạt, sau ablation §14.7) | T |
| 40 | Mạng hàng đợi | Jackson (1957) | §16.6.5 → [20 §6] | T |
| 41 | Iterative Proportional Fitting | Deming & Stephan (1940) | §3.8.2 | T · C (Furness) |

Các tài liệu nhãn **W** (hàng 19, 21 và phần Brandes của hàng 22) và các tài liệu mới của §14–§15 (conformal/ACI EV-062, Siegmund EV-067, chậm hồi phục tới hạn EV-068, $k$-core EV-069, Bruneau EV-066, Newman EV-064) được định nghĩa ở [14]; chỗ khác chỉ tham chiếu.

#### 16.9.2 Công cụ và thư viện v2 khuyến nghị “dùng thay vì tự viết lại”

Quyết định cuối cùng về phiên bản và gói nằm ở [03] và khóa phụ thuộc (`uv.lock`, `package-lock`); bảng chỉ ghi **vai trò** trong đặc tả toán.

| # | Nhu cầu (v2) | Công cụ (v2) | Vai trò trong đặc tả | TT |
|---|---|---|---|---|
| 1 | Đồ thị đường từ OSM | `osmnx` | đường nạp ngoại tuyến (PIPE, [11]); giấy phép ODbL phải ghi công ([01 §11.2]) | Ref |
| 2 | Thuật toán đồ thị (Dijkstra, centrality…) | `networkx` | **oracle kiểm thử** (Brandes, $k$-core, đường ngắn nhất: TST-UNIT-02) và phân tích ngoại tuyến; **không** nằm trong vòng lặp mô phỏng (ASM-24) | Ref |
| 3 | Giải MILP/CP | OR-Tools `CP-SAT`, HiGHS | HiGHS là bộ giải LP/MILP của các ví dụ §9.5, §11.4 (C); `CP-SAT` tùy chọn cho MILP rời rạc nhỏ (§6.6) | Partial |
| 4 | Mô hình hóa LP/MILP/NLP | `Pyomo` | không bắt buộc; đặc tả viết công thức đại số, không phụ thuộc ngôn ngữ mô hình hóa | Ref |
| 5 | Mảng hiệu năng cao | `NumPy`/`SciPy` | **bắt buộc**: vector hóa CTM, Cholesky thưa (§9.2), LP qua HiGHS; tránh vòng lặp Python thuần ([01 §12]) | Core |
| 6 | Engine giao thông đã kiểm định | Eclipse SUMO + TraCI | **đối chứng** (ADR-017, ADR-036), không thay lõi CTM/IDM | Partial |
| 7 | 3D hiển thị | Cesium | ứng viên (c) cho P8, chưa chốt ([01 §9.4]) | Watch |
| 8 | Độ nhạy Sobol | `SALib` | oracle: chỉ số Sobol/Morris phải khớp ví dụ Ishigami (§12.5) trong dung sai | Ref |
| 9 | LLM cho “AI Prompt → kịch bản JSON” | mô hình cục bộ qua Ollama (Qwen3:8b) | `MOD-LLM` (ADR-021, API-SCN-08, [01 §10.4]): ưu tiên cục bộ; **nguyên tắc bắt buộc giữ nguyên:** LLM chỉ sinh *đặc tả* kịch bản (JSON), không bao giờ “đoán” kết quả mô phỏng; người xác nhận trước khi xuất bản; chọn mô hình cụ thể ở [03] | Partial |

### 16.10 Con trỏ sang các ngành, cam kết chuyển tiếp và kiểm kê giữ kiến thức

**Con trỏ.** Mô hình theo từng ngành nằm ở [20]; §16 chỉ ghi chỗ mỗi họ thuật toán của nguồn xuất hiện lại:

| Họ / chủ đề của nguồn | Nơi trong [20] | Ghi chú |
|---|---|---|
| Khung phụ thuộc, cascade, IIM, nhân quả có kiểu (họ 5, 9, 10, 25) | [20 §1], [20 §7] | cạnh trễ INV-20; $\rho(A^\ast)<1$ INV-19 |
| Nguy cơ và dây chuyền sự kiện (họ 8, 9) | [20 §2], [20 §10] | nguy cơ là bộ sinh cưỡng bức, ADR-046 |
| Tổn thương, sửa chữa (họ 12) | [20 §3] | đường cong fragility, lịch sửa |
| Nước, điện mở rộng, viễn thông (họ 3, 4) | [20 §4], [20 §5] | bảo toàn thủy lực INV-15, tồn kho INV-16 |
| Y tế, dịch (họ 7, 10) | [20 §6] | Jackson/Erlang, SEIR metapopulation |
| Kinh tế rút gọn (họ 12, 13) | [20 §7] | DIIM/ARIO-lite, ADR-048 |
| Cung ứng, hành vi, phân bổ (họ 13) | [20 §8] | luồng chi phí nhỏ nhất, ADR-049 |
| Khẩn cấp, sơ tán | [20 §9] | gán xe, contraflow trên CTM |
| Sự kiện kép, black swan, kiểm tra căng thẳng (họ 8, 22, 24; mục tiêu D) | [20 §10] | kịch bản STRESS không có xác suất, ADR-047 |
| Ma trận hợp lệ liên ngành | [20 §11] | dùng chung với §17 |

**Cam kết chuyển tiếp** (điều §16 đã hứa với [20]; kiểm bằng TST-DOC-03 khi viết [20]): (1) [20 §8] có bài toán luồng chi phí nhỏ nhất và quy tắc phân bổ (ADR-049); (2) [20 §9] có bài toán gán (Hungarian hoặc LP) cho điều phối cấp cứu và đội sửa, và sơ tán bằng contraflow trên CTM; (3) [20 §1] và §13.8 kiểm INV-20 bằng sắp xếp topo/SCC của các cạnh không trễ; (4) [20 §6] có mạng Jackson và Erlang-C; (5) [20 §10] ghi sàng lọc cây thống trị (dominator tree) như hướng Watch; (6) [20 §3] ghi bài toán chọn danh mục gia cố dưới ngân sách như hướng Watch. Mục chưa có chỗ ở trong [20] khi G5 đóng phải bị hạ về Watch hoặc xóa khỏi §16.

**Kiểm kê giữ kiến thức (đầu vào của TST-DOC-03).** Số hàng mong đợi của từng bảng nguồn trong §16; script kiểm đếm hàng và thuộc tính “mỗi hàng có mã TT hợp lệ”. Số lượng này là của *nguồn*, không phải của đặc tả: nếu nguồn đổi, kiểm kê và bảng cùng đổi.

| # | Bảng | Hàng mong đợi |
|---|---|---|
| 1 | §16.2 — họ thuật toán | 26 |
| 2 | §16.3 — hướng ứng viên / khoảng trống | 13 / 10 |
| 3 | §16.4 — vấn đề còn lại | 12 |
| 4 | §16.5.1 — bài toán | 20 |
| 5 | §16.5.2 — bài toán lõi / mục tiêu nghiên cứu | 7 / 4 |
| 6 | §16.6 — hệ Tier-3 | 7 |
| 7 | §16.7.1 — thuật toán → độ phức tạp | 28 (20 của v2 + 8 của đặc tả) |
| 8 | §16.8.1 — nhóm / mục của thang thuật toán | 18 / 197 |
| 9 | §16.9.1 — tài liệu gốc | 41 |
| 10 | §16.9.2 — công cụ | 9 |


---

## 17. Ma trận trạng thái kiểm chứng (công thức → bằng chứng → kiểm thử → điểm còn mở)

**Phạm vi.** Mục này là **sổ trạng thái kiểm chứng** của tài liệu 02: với mỗi họ mô hình ở §2–§16 nó ghi (i) nhãn của *công thức*, (ii) nhãn của *số ví dụ* và script sinh ra số, (iii) tình trạng *tham số và dữ liệu Hà Nội*, (iv) test đối chứng chính; đồng thời gom mọi giá trị **U** trọng yếu còn mở vào một sổ có cách đóng và pha đóng. Nó **không** thay thế test, không chứng minh mô hình đúng và **không định nghĩa ID mới**: mọi ID chỉ được tham chiếu, định nghĩa nằm ở tài liệu chủ. Ma trận của các gói ngành (HAZ, VUL, WTR, TEL, HLT, ECO, SUP, EMG, STR) nằm ở [20 §11] theo cùng khuôn; ở đây chỉ có hàng con trỏ (§17.8). **Móc kiểm thử:** TST-DOC-03 (kiểm kê giữ kiến thức) và các test nêu trong từng hàng.

### 17.1 Nhãn, cột và quy tắc đọc

| Nhãn | Nghĩa | Dùng trong mã sản xuất khi | Đổi nhãn |
|---|---|---|---|
| **C** | số ví dụ trong tài liệu là đầu ra của script độc lập (§17.3) | số là giá trị kỳ vọng của test vàng | giữ nguyên chừng nào script và bảng số còn khớp; script đổi mà bảng chưa đổi ⇒ hạ về U |
| **W** | đã tra cứu trực tuyến; có mã EV (§17.4) hoặc nguồn ghi tại chỗ | được dùng; nguồn thứ cấp và thông tin thư mục lấy từ trí nhớ phải ghi rõ | hạ về T nếu nguồn không còn truy cập được; **W không có nghĩa là đã tái tạo kết quả** |
| **T** | kiến thức giáo trình hoặc bài báo kinh điển, *chưa* đối chiếu lại ở đây | được dùng, nhưng phải có test đối chứng (nghiệm giải tích hoặc ca kinh điển) trước khi merge | lên W khi tra được nguồn; số ví dụ lên C khi có script |
| **U** | UNVERIFIED | **cấm** trong mã sản xuất trước khi đóng; chỉ là giá trị khởi điểm có cờ `VERIFY-BEFORE-USE` trong cấu hình | đóng theo §17.7 |
| giả thuyết, heuristic | ý tưởng nghiên cứu hoặc lựa chọn thiết kế chưa có bằng chứng (ô nơ-ron điều biến §14.6; điểm tin cậy §14.9, ADR-020) | chỉ vào quyết định qua ablation (§14.7) hoặc làm cờ cố vấn | thành T hoặc W chỉ khi có bằng chứng ngoài dự án |

**Ba câu hỏi** của tài liệu nghiên cứu gốc (v2, phần kết) được dùng làm khung cho mọi họ mô hình: (1) *công thức* đã chặt và có ví dụ số chưa — cột “Công thức” và “Số ví dụ”; (2) *độ phức tạp tính toán* là gì — §16.7, không lặp ở đây; (3) *hiệu chuẩn bằng dữ liệu thật* được chưa — cột “Tham số và dữ liệu Hà Nội”.

**Quy tắc đọc.** (1) Nhãn C ở số ví dụ chỉ nói rằng *số trong tài liệu tái tạo được từ công thức*; nó **không** nói rằng mô hình khớp Hà Nội — điều đó chỉ do hiệu chuẩn và kiểm định (§12.3, cổng G2) quyết định. (2) Nhãn U ở tham số **không** hạ nhãn công thức, nhưng kết quả mô phỏng chỉ mang tính định tính cho tới khi tham số được đóng (ADR-034, ADR-047). (3) Mô hình nhãn T cần test đối chứng trước khi merge; dấu “–” ở cột kiểm thử nghĩa là mô hình chỉ là tham chiếu hoặc được kiểm bằng ablation, không phải ngoại lệ. (4) Khi hai nguồn mâu thuẫn, dùng nguồn gốc và ghi chú rõ (ví dụ EV-061: thân bài 2.4554 thay vì tóm tắt 2.445).

### 17.2 Ma trận theo họ mô hình (§2–§16)

Tên script rút gọn: `calc3*` = `calc3`, `calc3b`, `calc3c` (§17.3). Cột “Kiểm thử chính” chỉ liệt kê test mà bảng miền hợp lệ của mục đó đã nêu.

| # | Họ mô hình | Mục | Công thức | Số ví dụ | Tham số và dữ liệu Hà Nội | Kiểm thử chính |
|---|---|---|---|---|---|---|
| 1 | Hệ lai, tách Lie, đa nhịp, thang rollback, nhân quả | §2.1–§2.7 | T (tách Lie bậc 1) | C ($\sqrt{5.5}=2.35\ \%$, §2.5) | bậc tách $p\approx1$ chưa đo (U, §12.2.4); nhịp ngành U đến BM-SIM-05 | TST-CONV-01, TST-INV-04 |
| 2 | LWR, biểu đồ cơ bản tam giác, CTM/Godunov, CFL | §3.2–§3.3 | T | C (`calc3*`): ca 4 ô, CFL, hội tụ | $v_f$, $q_{\max}$, $\rho_j$, $\Delta x^\ast=150$ m: U; thiếu số đếm Hà Nội (ASM-12) | TST-UNIT-03, TST-MMS-01/02, TST-CONV-01/02, TST-INV-01/02/06/07, TST-GOLD-02 |
| 3 | Nút giao (NM, FIFO), kiểu điều khiển, nạp luồng theo tuyến | §3.4 | T; quy tắc nút là thiết kế | C (`calc3*`) | $\pi_{\text{class}}$, $\kappa_{\text{stop}}$: U; giả định trộn tỉ lệ (U) | TST-UNIT-03, TST-INV-07 |
| 4 | Hệ số động từ IMP/NET, PCU, giới hạn với xe máy | §3.5–§3.6 | T; bảng PCE: W (EV-031, có lưu ý) | C (`calc3*`) | PCE xe máy 0.3, dải 0.2–0.35: U; bản trích TCVN 4054 có tiêu đề cột lỗi ⇒ đối chiếu bản chính; lách làn, non-FIFO, đỗ xe không mô hình hóa | TST-UNIT-03, TST-UNIT-08, TST-VAL-01/02 |
| 5 | IDM + MOBIL, giao diện macro↔micro | §3.7 | T (Treiber–Hennecke–Helbing 2000; Kesting–Treiber–Helbing 2007) | C (`calc3*`) | $v_0$, $T$, $a$, $b$, $s_0$, $\ell_{\text{veh}}$, $b_{\max}$, $p$, $a_{\mathrm{bias}}$, $T_{\mathrm{lc}}$, $\Delta t_\mu$: U (khởi điểm đô thị chưa hiệu chuẩn) | TST-UNIT-04, TST-INV-01 |
| 6 | Nhu cầu: cấu trúc, mô hình hấp dẫn, IPF, hệ số kịch bản | §3.8 | T | C (`calc3*`) | hồ sơ hai đỉnh giả lập (U, cờ `VERIFY-BEFORE-USE`); $m\in[0,3]$ (U); hiệu chuẩn chờ số đếm (ASM-12) | TST-UNIT-16, TST-UNIT-09 |
| 7 | Đại lượng dẫn xuất từ trạng thái giao thông | §3.9 | định nghĩa | C (`calc3*`) | $v_{\min}$, $\theta_{\mathrm{spill}}$: U; bảng phát thải theo nhóm vận tốc (DAT-PRM-11): U, chưa kiểm chứng cho xe máy | (§3.10) |
| 8 | Phân bổ: Wardrop, BPR, gần-động; AON, MSA, Frank–Wolfe | §4.1–§4.3 | T | C (`calc3*`, `calc4`) | BPR chỉ để khởi tạo và ca thử; $\eta$, $\delta_c$, $\theta_{\min}$, 200 vòng, chia ngân sách CTM/ASG: U | TST-UNIT-05, TST-MMS-09, TST-CONV-03, TST-INV-12, TST-DET-01 |
| 9 | Tối ưu hệ thống, giá biên, Price of Anarchy, Braess | §4.4 | T | C (`calc3*`, `calc4`) | cận PoA chỉ cho mô hình tĩnh, không suy ra cho CTM | TST-MMS-05, TST-MMS-06, TST-GOLD-01 |
| 10 | Trò chơi theo ADR-024: Stackelberg, Bayesian, chicken và QRE; MFG, Shapley tùy chọn | §4.5 | T; MFG, Shapley: nghiên cứu | C (ví dụ minh họa; `calc4`) | $\beta_c$, $s^{hab}$, lợi ích chicken: U, không có số liệu Hà Nội, hiệu chuẩn ở P6/G2; MFG, Shapley ngoài G1–G3 | – |
| 11 | Tín hiệu: Webster, trễ đều, làm tròn và chuyển kế hoạch, max-pressure, sóng xanh | §5.2–§5.6 | T | C (`calc4`, `calc5_signals`) | $C_{\min}$, $C_{\max}$, $a$, $r$, $l_i$, $s$, $g_{\min}$, $T_{\mathrm{plan}}$, $\delta$: U; băng thông sóng xanh với xe máy nhỏ hơn lý thuyết (U) | TST-MMS-08, TST-UNIT-06, TST-GOLD-02, TST-VAL-02 |
| 12 | Metro: dwell và hàng đợi lô, Erlang-C, KPI-14, logit phương thức, cascade và MILP tần suất | §6.2–§6.6 | T | C (`calc6_metro`) | $\kappa$, $\rho_{\mathrm{door}}$, $\tau_0$, $W_{\mathrm{thr}}$, $\omega$, $\theta$, $\varphi_\ell$: U; dữ liệu vận hành Hà Nội không có API công khai (EV-025) ⇒ số liệu minh họa đến PIPE-07 | TST-UNIT-17, TST-INV-11, TST-MMS-07/10, TST-VAL-04 |
| 13 | Cưỡng bức mưa (IDF, khối xen kẽ, IDW) và SCS-CN | §7.2–§7.3 | T (SCS-CN là thực nghiệm) | C (`calc7_flood`) | tham số IDF Hà Nội là giữ chỗ; $p=2$, $T_{\mathrm{reset}}=24$ h, $\lambda\in[0.05,0.3]$: U; dự báo và nowcast mưa không xây (NB-14) | TST-UNIT-07, TST-MMS-04 |
| 14 | Flood-lite: kho chứa, tràn, chuyển động học | §7.4 | T | C (`calc7_flood`) | $\Delta x_h=30$ m (khớp SRTM), $c_w$: U; không có nước dềnh ngược (U) | TST-INV-08, TST-INV-09, TST-GOLD-03, TST-UNIT-07, TST-VAL-03 |
| 15 | Ngập khuếch tán 2D, quán tính cục bộ, bước thích nghi (T2) | §7.5 | T | C (`calc7_flood`) | $h_{\mathrm{wet}}$, $S_{\min}$, $\Delta t_{\min}$: U | TST-VAL-08, TST-INV-08 |
| 16 | Thoát nước Manning, thoát gộp, trạm bơm | §7.6 | T | C (`calc7_flood`) | $n\in[0.01,0.15]$, hệ số quá tải và tắc nghẽn, $Q^{\mathrm{inlet}}$: U; chưa có dữ liệu mạng cống | TST-MMS-03, TST-VAL-03 |
| 17 | Chất lượng nước sau ngập (Streeter–Phelps; T2, tùy chọn) | §7.8 | T | C (`calc7_flood`) | một đoạn, bậc nhất; chưa có dữ liệu | TST-UNIT-07 |
| 18 | Ghép HYD → IMP → TRF; đường cong độ sâu–tác động; hysteresis | §7.7, §8.1–§8.3, §8.6 | T; thiết kế | C (`calc8_impact_power`) | ngưỡng độ sâu giữ chỗ (U); $T_{\mathrm{dwell}}$, $r_{\mathrm{rec}}$, $\phi_{\mathrm{close}}$, $\phi_{\mathrm{open}}$, $\delta_\phi$, $v^{f}_{\min}$, `edge_depth_mode`: U | TST-UNIT-08, TST-VAL-03, TST-INT-07, TST-INV-09 |
| 19 | Cascade Motter–Lai trên mạng có sức chứa; chỉ số $R_c$ | §8.4–§8.5 | T; $R_c$ là heuristic sàng lọc | C (`calc8_impact_power`) | $\alpha$: U (kết cục nhạy với $\alpha$: báo dải, không dùng như dự báo) | TST-VAL-08, TST-INV-13, TST-UNIT-08 |
| 20 | Dòng công suất DC, PTDF/LODF, an ninh N−1 | §9.2–§9.3 | T | C (`calc8_impact_power`) | chỉ lưới truyền tải; phân phối ngoài phạm vi (NB-07) | TST-VAL-08 |
| 21 | Nguồn phát, điều độ kinh tế, pin Thevenin, đảo và cắt tải ưu tiên | §9.4–§9.7 | T | C (`calc8_impact_power`) | hồ sơ phụ tải theo giờ, OCV pin, hiệu suất sạc: U; thứ tự cắt tải ưu tiên cần cơ quan vận hành xác nhận (U) | TST-INV-01, TST-INV-09, TST-UNIT-14, TST-VAL-08 |
| 22 | Plume Gauss, khuếch tán Briggs, lớp ổn định, hóa học Leighton | §10.3–§10.5 | T | C (`calc9_air_opt`) | lớp E–F: U (hệ số mâu thuẫn ⇒ cờ `stability_unverified`); mũ gió $p$, $j_{NO_2}$, hệ số phát thải theo nhóm vận tốc: U | TST-VAL-08, TST-INV-09 |
| 23 | AQI Việt Nam, NowCast, dữ liệu quan trắc | §10.1, §10.6 | W thứ cấp (EV-026); giấy phép: W (EV-027, EV-028) | C (`calc9_air_opt`) | bảng AQI phải đối chiếu quyết định đã ký (P10-AIR-01); dữ liệu quan trắc chỉ để đồng hóa và so sánh | TST-UNIT-14, P10-AIR-01 |
| 24 | PID, SPSA, Nelder–Mead, MPC và LP bơm, ε-constraint, NSGA-II | §11.2–§11.5 | T | C (`calc9_air_opt`) | $N_{\mathrm{pop}}=40$, $G=25$, $T_{\mathrm{solve}}\le1$ bước đồng bộ: U | TST-UNIT-18, TST-VAL-01/02, TST-DET-02, TST-INV-13, TST-INT-07 |
| 25 | VRP với ràng buộc MTZ | §11.6 | T | C (ví dụ 4 nút; `calc9_air_opt`) | tham chiếu (Watch); điều phối thực nằm ở phân công [20 §9] | – |
| 26 | Kiểm chứng mã: nghiệm chuẩn, $p_{\mathrm{fit}}$, GCI, hội tụ, tách bước | §12.2 | T | C (`calc10_uq`, `calc10b_uq`, `calc10c_uq`) | ngưỡng $p_{\mathrm{fit}}$ (0.8; 0.4): U, chốt ở P2; bậc tách Lie chưa đo (U) | TST-MMS-01…10, TST-CONV-01/02, TST-DET-01/02 |
| 27 | Kiểm định: GEH, RMSE, wMAPE, NSE/PBIAS/RSR, POD/FAR/CSI | §12.3 | W (EV-032 thứ cấp; EV-033) | C (`calc10_uq`) | ngưỡng đô thị: U; số đếm có sai số đo vài % đến hơn 10 % (U); thiếu dữ liệu Hà Nội (ASM-12) | TST-VAL-01…04 |
| 28 | Monte Carlo, ensemble, sai số chuẩn theo $N$, Morris và Sobol | §12.4–§12.5 | T | C (`calc10_uq`, `calc10c_uq`) | $R=30$, nửa độ rộng 5 %, độ dốc log–log của SE, Spearman ≥ 0.8: U | TST-CONV-04, TST-VAL-05 |
| 29 | Hợp nhất dữ liệu, sai số mô hình, dự báo hậu nghiệm; suy luận nhân quả | §12.6–§12.7 | T | C (`calc10_uq`) | xấp xỉ bằng ensemble hiệu chuẩn (U); giả thiết các nguồn độc lập (U) | TST-VAL-06, TST-VAL-07, TST-DET-04 |
| 30 | Bất biến INV-01…14 và cổng chấp nhận bước | §13.1–§13.7 | định nghĩa; CFL: T | C (`calc11_inv`: F1–F4) | dung sai (DAT-PRM-13) U đến khi đo ở P2; ngưỡng trôi U | TST-INV-01…14, TST-CONV-02/03, TST-PERF-02/03 |
| 31 | Bất biến đa ngành INV-15…20 | §13.8 | định nghĩa; Perron–Frobenius: T | C (`calc17_inv_sector`, `calc18_inv_sector_faults`) | dung sai bổ sung U (P11, P12); $\rho_{\max}=0.95$ là chính sách (U) | TST-INV-15…20, TST-GOLD-05/06 |
| 32 | Cortex như bài toán quyết định có ràng buộc; không gian hành động; shield và fallback | §14.1, §14.5 | định nghĩa; T | – (kiểm bằng test) | $n_{\mathrm{dec}}$, hạn gọi 2 s, $H$, thực đơn ≤ 64 mục, chiết khấu $\gamma$: U | TST-UNIT-15, TST-AI-01, TST-AI-02, TST-AI-08 |
| 33 | Mã hóa đồ thị dị thể, truyền thông điệp quan hệ (R-GCN) | §14.2 | T | C (`calc12_ai_math`) | $\lvert\mathcal R\rvert\le8$, $L\le3$: U; chưa thử trên dữ liệu thành phố | TST-AI-09 |
| 34 | Bandit: LinUCB, Thompson; hối tiếc mô phỏng | §14.3 | T | C (`calc12_ai_math`) | $\alpha$, $v$, $\gamma_d$, $d\le32$: U; hối tiếc chỉ hiệu lực cho môi trường tuyến tính, tĩnh | TST-AI-03 |
| 35 | RL ràng buộc: CMDP–LP, Lagrange, primal–dual, CPO | §14.4 | T | C (`calc12_ai_math`) | chưa có thực nghiệm trên thành phố; vòng cuối không hội tụ (C) | TST-AI-03 |
| 36 | Ô nơ-ron điều biến (GNC) và dẻo ba yếu tố | §14.6 | giả thuyết | C (số học; `calc12_ai_math`) | $f_{\max}$, $m_{\min}$, $m_{\max}$, $\omega_{\max}$, $\gamma_e$, $\eta$: U | TST-AI-03 (quy tắc §14.7) |
| 37 | Giao thức ablation và quy tắc quyết định | §14.7 | thiết kế | C (`calc12_ai_math`) | $\delta_{\min}=2\ \%$, $d_z$, $m_{\mathrm{ni}}$: U | TST-AI-03 |
| 38 | Conformal chia tách, phân phối Beta của độ phủ; ACI | §14.8 | T; ACI: W (EV-062) | C (`calc12_ai_math`) | $z$, $\gamma$ của ACI, $W_\infty$, $f_\infty$: U | TST-VAL-07 |
| 39 | Tin cậy, OOD (Mahalanobis, Hotelling), NIS, CUSUM–Siegmund | §14.9 | T; Siegmund: W thứ cấp (EV-067); điểm tin cậy: heuristic (ADR-020) | C (`calc12_ai_math`) | ngưỡng $g_k$, $\rho_k$, $\theta$ (`DAT-PRM-16`): U | TST-VAL-07 |
| 40 | Mô hình thay thế, world model (cầu nối nghiên cứu) | §14.10 | T/U (Watch) | – | $\varepsilon_s=5\ \%$ và tăng tốc ≥ 10×: U, đo ở P7; nguồn EV-014…EV-017 | ablation §14.7; INV-01, 08, 15, 16 |
| 41 | Phối hợp đa ngành: phân rã đối ngẫu, Jain, trò chơi đầu tư dự phòng | §14.11 | T; trò chơi cách điệu | C (`calc12_ai_math`) | không hiệu chuẩn theo Hà Nội | – |
| 42 | Phục hồi (tam giác Bruneau), $R$, TTR; KPI-25 và sàn dịch vụ | §15.2–§15.3 | W (EV-066) | C (`calc15_resilience`) | $\theta=0.95$ của TTR (KPI-12): U; trọng số ngành là chính sách | TST-UNIT-09 |
| 43 | Độ trọng yếu: betweenness (Brandes), điểm rủi ro hệ thống | §15.4 | W (EV-065) | C (`calc15_resilience`) | biến thể xếp hạng theo dòng cầu là đề xuất (U về giá trị thực dụng) | TST-UNIT-02, TST-UNIT-08 |
| 44 | Thấm (Cohen) và $k$-core | §15.5–§15.6 | W (EV-063; EV-069 một phần) | C (`calc15_resilience`) | dự báo kiểu cây đánh giá quá cao độ bền mạng đường khoảng 64 % (§15.5) | TST-CONV-04, TST-UNIT-02 |
| 45 | Mạng phụ thuộc lẫn nhau (Buldyrev) và cầu nối IIM | §15.7 | W (EV-061) | C ($p_c\langle k\rangle=2.4554$; `calc15_resilience`) | phụ thuộc một-một nhị phân, không đệm, không trễ; dữ liệu phụ thuộc: tổng hợp (ADR-050) | TST-UNIT-08, TST-INV-19, TST-INV-20 |
| 46 | SIR trên mạng và ngưỡng truyền (Newman) | §15.8 | W (EV-064; thư mục từ trí nhớ) | C (`calc15_resilience`) | không điều trị, không hành vi thích nghi | TST-CONV-04 |
| 47 | Chỉ báo cảnh báo sớm (chậm hồi phục tới hạn); viability | §15.9–§15.10 | W (EV-068); viability: T | C (`calc15_resilience`) | chỉ cố vấn (dương tính và âm tính giả); viability chỉ ≤ 3–4 chiều | TST-UNIT-09; bộ test AR(1) tổng hợp (đề xuất cho [09]) |
| 48 | Phụ lục Tier-3 (CPA, VO, LPT, Kepler RK4), độ phức tạp, thang 197 mục | §16.6–§16.8 | T; lớp độ phức tạp: T/U (chưa tra lại) | C (`calc16_tier3_catalogue`) | không xây (T3); mở một mục theo quy tắc §16.6 | TST-DOC-03 |
| 49 | Kiểm kê nguồn → đặc tả (26 họ, 13 hướng, 41 tài liệu, 9 công cụ) | §16.2–§16.5, §16.9 | số lượng do nguồn tuyên bố: U | – | không áp dụng | TST-DOC-03, `retention16` |

**Thống kê của chính bảng trên** (đếm bằng script đọc 49 hàng; đếm lại khi bảng đổi). Nhãn đầu tiên của cột “Công thức”: T = 34, W = 8, định nghĩa = 4, giả thuyết = 1, thiết kế = 1, U = 1 (hàng 49, số lượng do nguồn tự khai); 11 hàng có chữ W ở bất kỳ vị trí nào trong ô vì một hàng có thể gộp nhiều họ mô hình. Cột “Số ví dụ”: C = 46; dấu “–” ở 3 hàng (32, 40, 49: kiểm bằng test, mô hình tham chiếu, kiểm kê). Cột “Kiểm thử chính” có dấu “–” ở 3 hàng (10, 25, 41: trò chơi tùy chọn, VRP tham chiếu, phối hợp đa ngành cách điệu). Cột “Tham số và dữ liệu Hà Nội”: 36 hàng có nhãn U tường minh; 13 hàng còn lại (9, 17, 20, 23, 25, 35, 41, 44, 45, 46, 47, 48, 49) chỉ ghi giới hạn phạm vi, thiếu dữ liệu hoặc “không áp dụng” — **không có nhãn U không có nghĩa là đã kiểm chứng**. **Đọc đúng:** đa số công thức mang nhãn T (dùng được nhưng chưa đối chiếu lại ở đây) nên test đối chứng trước khi merge là bắt buộc (§17.1); nhãn C ở “Số ví dụ” chỉ nói rằng số tái tạo được từ công thức, không nói rằng mô hình khớp Hà Nội.

### 17.3 Sổ bằng chứng số (script)

Chạy lại bằng `python3 -I <script>.py`; số trong tài liệu là đầu ra đã lưu của script. Script đã bị thay thế (các bản đầu của `calc3` và `calc12`) **không** được trích. Script nằm ngoài kho đặc tả; đóng gói thành test vàng trong kho mã là hạng mục đề xuất cho [PLAN].

| # | Script | Mục | Kiểm gì |
|---|---|---|---|
| 1 | `calc3`, `calc3b`, `calc3c` (gọi chung `calc3*`) | §3, §4 | ca 4 ô CTM; minh họa vi phạm CFL; hội tụ theo lưới và theo bước thời gian (tham chiếu TST-CONV-02); Frank–Wolfe, cận PoA, logit, trôi |
| 2 | `calc4` | §4, §5 | ví dụ phân bổ, trò chơi, tín hiệu |
| 3 | `calc5_signals` | §5 | Webster và trễ đều (ví dụ $L=12$ s) |
| 4 | `calc6_metro` | §6 | logit phương thức ($\theta=0.1$/phút) và số học metro |
| 5 | `calc7_flood` | §7 | mưa, SCS-CN, flood-lite, ngập khuếch tán, Manning, Streeter–Phelps |
| 6 | `calc8_impact_power` | §8, §9 | đường cong tác động, hysteresis, cascade, $R_c$, DC/PTDF/LODF, điều độ, pin |
| 7 | `calc9_air_opt` | §10, §11 | plume, Leighton, AQI, PID, SPSA, MPC, NSGA-II, MTZ |
| 8 | `calc10_uq`, `calc10b_uq`, `calc10c_uq` | §12 | ví dụ VVUQ; chẩn đoán nghiệm gián đoạn và GCI; số học ngân sách chạy UQ, độ dốc Sobol có xáo trộn |
| 9 | `calc11_inv` | §13.5 | số đo ca lỗi F1–F4 (đoàn xe 100 ô) |
| 10 | `calc12_ai_math` | §14 | LinUCB, Thompson, CMDP–LP, R-GCN, conformal, ACI, Mahalanobis, NIS, CUSUM, Jain |
| 11 | `calc15_resilience` | §15 | tam giác phục hồi, thấm, $k$-core, cascade DC, betweenness, SIR trên mạng |
| 12 | `calc16_tier3_catalogue` | §16.6–§16.7 | CPA, nón VO, Kepler RK4, cận LPT, số học độ phức tạp |
| 13 | `calc17_inv_sector` | §13.8.3 | $\rho(A^\ast)$, độ khuếch đại $(I-A^\ast)^{-1}$, sắp xếp topo Kahn |
| 14 | `calc18_inv_sector_faults` | §13.8.6 | số đo ca lỗi F12–F16 |
| 15 | `retention16` | §16 | đếm hàng bảng §16 và 197 mục thang thuật toán so với kiểm kê (nguyên mẫu TST-DOC-03); thoát mã 1 nếu lệch |
| 16 | `mdcheck`, `idlint` | toàn tài liệu | cú pháp Markdown (số cột bảng, hàng rào mã, `$$`) và ID (dải đăng ký, định nghĩa trùng, `--defs`) |

### 17.4 Bằng chứng trực tuyến (EV) theo mục

Định nghĩa đầy đủ của mọi EV nằm ở [14]; tài liệu này chỉ tham chiếu. EV-036…EV-060 (sự kiện và hiểm họa ở Hà Nội) sẽ được bổ sung khi viết [20].

| # | EV | Nơi dùng | Nội dung | Nhãn và lưu ý |
|---|---|---|---|---|
| 1 | EV-012 | §6 | cảnh báo dữ liệu metro Hà Nội (cùng EV-025 và ASM-12) | W |
| 2 | EV-014…EV-017 | §14.10 | cầu nối nghiên cứu AI: mô hình cấp byte (EV-014, EV-015), tài liệu toán (EV-016), V-JEPA 2, Coconut/LCM (EV-017) | W (nguồn); chỉ vào quyết định qua ablation |
| 3 | EV-025 | §6 | dữ liệu vận hành metro không có API công khai | W |
| 4 | EV-026 | §10 | bảng AQI Việt Nam | W thứ cấp; đối chiếu quyết định đã ký (P10-AIR-01) |
| 5 | EV-027, EV-028 | §10.1 | giấy phép dữ liệu quan trắc: aqicn không tái phân phối; OpenAQ theo điều khoản bên thứ ba | W |
| 6 | EV-031 | §3.6 | TCVN 4054:2005, Bảng 2 (hệ số thiết kế đường, không phải PCE đã hiệu chuẩn cho đô thị) | W thứ cấp; bản trích có tiêu đề cột lỗi ⇒ **đối chiếu bản chính trước khi phát hành** |
| 7 | EV-032 | §12.3.5, §12.8 | GEH và tiêu chí hiệu chuẩn lưu lượng | W thứ cấp |
| 8 | EV-033 | §12.3.3, §12.3.5 | thang đánh giá mô hình thủy văn (NSE, PBIAS, RSR; Moriasi et al. 2007) | W |
| 9 | EV-061 | §15.7, §16.9 | Buldyrev et al., Nature 464 (2010); thân bài $p_c=2.4554/a$ (tóm tắt ghi 2.445, mâu thuẫn ⇒ dùng thân bài) | W |
| 10 | EV-062 | §16.9 (công thức ở §14.8) | Gibbs–Candès, Adaptive Conformal Inference, NeurIPS 2021 (arXiv:2106.00170) | W |
| 11 | EV-063 | §15.5, §16.9 | Cohen et al., Resilience of the Internet to random breakdowns, PRL 85 (2000) | W một phần: tập và trang lấy từ trí nhớ |
| 12 | EV-064 | §15.8, §16.9 | Newman, The spread of epidemic disease on networks, PRE 66 (2002) | W một phần: thư mục lấy từ trí nhớ |
| 13 | EV-065 | §15.4, §16.9 | Brandes, A faster algorithm for betweenness centrality (2001) | W |
| 14 | EV-066 | §15.2, §16.9 | Bruneau et al., Earthquake Spectra 19 (2003): tam giác phục hồi, $R=\int[100-Q]\,dt$ | W |
| 15 | EV-067 | §16.9 (công thức ở §14.9) | xấp xỉ ARL của Siegmund (1985) qua nguồn thứ cấp (arXiv:2409.04673) | W thứ cấp |
| 16 | EV-068 | §15.9, §16.9 | Boettiger–Ross–Hastings (2013): chỉ báo cảnh báo sớm một mình không là bằng chứng đổi chế độ | W một phần: Scheffer 2009 chưa tải |
| 17 | EV-069 | §15.6, §16.9 | Batagelj–Zaveršnik, thuật toán $O(m)$ cho phân rã lõi (arXiv:cs/0310049) | W một phần: tiêu đề và tóm tắt qua tìm kiếm |

### 17.5 Sổ giá trị U còn mở (đóng ở đâu, bằng gì)

Sổ gom nhóm theo mục; ví dụ minh họa riêng lẻ không được liệt kê. “Theo [PLAN]” nghĩa là pha đóng do [PLAN] gán; hạng mục đó **phải** có pha trước khi [PLAN] được duyệt.

| # | Mục | Giá trị U (khởi điểm) | Cách đóng | Pha hoặc cổng |
|---|---|---|---|---|
| 1 | §2.3, §2.5 | nhịp ngành HAZ/VUL/TEL 60 s, WTR và EMG 300 s, HLT 900 s, ECO và SUP 3600 s; bước vi mô $\Delta t_\mu=0.5$ s; chi phí shadow nửa-bước | đo | BM-SIM-02 (shadow), BM-SIM-05 (nhịp ngành) |
| 2 | §3.2–§3.3 | $v_f$, $q_{\max}$, $\rho_j$ theo lớp đường; $\Delta x^\ast=150$ m; ngưỡng lặp lại vận tốc đuôi hàng đợi và bậc hội tụ | hiệu chuẩn bằng số đếm (ASM-12); ngưỡng đo ở ca chuẩn | P2 (ngưỡng), P6/G2 (tham số) |
| 3 | §3.4, §3.6 | $\pi_{\text{class}}$, $\kappa_{\text{stop}}$, giả định trộn tỉ lệ; PCE xe máy 0.3 (dải 0.2–0.35); ngưỡng lệch PCE 15 %; bảng TCVN 4054 (EV-031) | hiệu chuẩn bằng số đếm phân loại; đối chiếu bản chính | P6/G2 |
| 4 | §3.7 | IDM: $v_0$, $T$, $a$, $b$, $s_0$, $\ell_{\text{veh}}$, $b_{\max}$; MOBIL: $p$, $a_{\mathrm{bias}}$, $T_{\mathrm{lc}}$ | hiệu chuẩn (SPSA, Nelder–Mead; §11.3) trên tập $A$, kiểm định trên $A'$ | P6 (focus zone) |
| 5 | §3.8–§3.9 | hồ sơ nhu cầu hai đỉnh giả lập, $m\in[0,3]$, $v_{\min}=0.5$ m/s, $\theta_{\mathrm{spill}}=0.95$, bảng phát thải theo nhóm vận tốc (DAT-PRM-11) | nạp số đếm thật (ASM-12); bảng phát thải có nguồn kiểm chứng, nhất là cho xe máy | khi có số đếm |
| 6 | §4.2–§4.5 | $\eta=0.5$, $\delta_c=10\ \%$, $\theta_{\min}=0.1$, tối đa 200 vòng, chia ngân sách CTM 1.0 % và ASG 0.5 %, ≤ 32 ứng viên Stackelberg; $\beta_c$, $s^{hab}$, lợi ích chicken | đo (ngân sách, vòng lặp); hiệu chuẩn bằng điều tra hành vi | P2 (ngân sách, vòng), P6/G2 (hành vi) |
| 7 | §5 | $C_{\min}$, $C_{\max}$, $a$, $r$, $l_i$, $s$, $g_{\min}$, $T_{\mathrm{plan}}=900$ s, $\delta=0.1$; băng thông sóng xanh cho xe máy; chưa đối chiếu quy chuẩn Việt Nam | đối chiếu quy chuẩn; hiệu chuẩn | P6 |
| 8 | §6 | sức chứa $\kappa$, $\rho_{\mathrm{door}}$, $\tau_0$, $W_{\mathrm{thr}}$, $\omega$, $\theta$, $\varphi_\ell$ | dữ liệu vận hành metro (không có API công khai, EV-025) | PIPE-07; đến khi đó chỉ định tính |
| 9 | §7 | $\Delta x_h$, IDW $p=2$, $T_{\mathrm{reset}}$, $CN$ và $\lambda$, $c_w$, $h_{\mathrm{wet}}$, $S_{\min}$, $\Delta t_{\min}$, $n$ Manning, hệ số quá tải, $Q^{\mathrm{inlet}}$, `edge_depth_mode`; tham số IDF Hà Nội | hiệu chuẩn bằng điểm ngập và cảm biến (TST-VAL-03); dữ liệu mạng cống | theo [PLAN] |
| 10 | §8 | ngưỡng độ sâu → hệ số tác động; $T_{\mathrm{dwell}}$, $r_{\mathrm{rec}}$, $\phi_{\mathrm{close}}$, $\phi_{\mathrm{open}}$, $\delta_\phi$, $v^{f}_{\min}$; $\alpha$ của cascade; $T_{\mathrm{ups}}$ | hiệu chuẩn; báo cáo dải theo $\alpha$ | theo [PLAN] |
| 11 | §9 | hồ sơ phụ tải theo giờ, OCV pin, hiệu suất sạc, thứ tự cắt tải ưu tiên | dữ liệu; cơ quan vận hành xác nhận | theo [PLAN] |
| 12 | §10 | lớp ổn định E–F, mũ gió $p$, $j_{NO_2}$, bán kính 2 km, bảng $\mathrm{EF}^{PM}$, nguồn ngoài giao thông | tra nguồn; đối chiếu quyết định đã ký | P10 (P10-AIR-01) |
| 13 | §11 | $N_{\mathrm{pop}}=40$, $G=25$, $T_{\mathrm{solve}}\le1$ bước đồng bộ | đo | theo [PLAN] |
| 14 | §12 | $R=30$, nửa độ rộng 5 %, tỉ lệ giữ lại $A'\ge20\ \%$, ngân sách tách bước 1 %, $p_{\mathrm{fit}}$ (0.8; 0.4), bậc tách Lie $p\approx1$, ngưỡng RMSE/wMAPE/NSE/POD, độ dốc SE, Spearman | đo; ngưỡng hiệu lực chốt sau khi có dữ liệu Hà Nội | P2 (nghiệm số), G2 (hiệu lực) |
| 15 | §13.4 | $\mathrm{tol}_{cons}$, $\varepsilon_\rho$, $\varepsilon_y$, $\mathrm{tol}_{neg}$, EWMA ($\lambda_{\mathrm{ewma}}$, $\vartheta_{\mathrm{drift}}$, $W_{\mathrm{drift}}$), $\kappa_{\mathrm{spike}}$, $n_{\mathrm{med}}$, rtol tất định khác nền tảng | đo biên độ thực của phần dư ở ca chuẩn | P2 |
| 16 | §13.8.5 | $\mathrm{tol}_{hyd}$, $\mathrm{tol}_H$, $\mathrm{tol}_{stock}$, $\epsilon_\varphi$, $\epsilon_q$, $\rho_{\max}$ | đo | P11 (INV-15, 18, 20 và INV-16 cho bể), P12 (INV-16 cho hàng hóa, INV-17, 19) |
| 17 | §14.1–§14.7 | $n_{\mathrm{dec}}$, hạn gọi 2 s, $H$, thực đơn ≤ 64 mục, chiết khấu $\gamma$, $\lvert\mathcal R\rvert$, $L$, $d$, $\alpha$, $v$, $\gamma_d$, $f_{\max}$, $m_{\min}$, $m_{\max}$, $\omega_{\max}$, $\gamma_e$, $\eta$, $\delta_{\min}$, $d_z$, $m_{\mathrm{ni}}$ | đo và ablation | trước G3 |
| 18 | §14.8–§14.10 | $z$, $\gamma$ của ACI, $W_\infty$, $f_\infty$, ngưỡng $g_k$, $\rho_k$, $\theta$ (`DAT-PRM-16`), $\varepsilon_s=5\ \%$, tăng tốc ≥ 10× | đo | trước G3; $\varepsilon_s$ ở P7 |
| 19 | §15 | $\theta=0.95$ của TTR (KPI-12); các trễ minh họa của KPI-25 (giá trị thật lấy từ [20 §1]); biến thể xếp hạng theo dòng cầu | quyết định chính sách và đo | theo [20] |
| 20 | §16 | số liệu do nguồn tuyên bố (26 công trình, 133 vấn đề…); các lớp độ phức tạp (ví dụ PPAD, PSPACE, NP-khó của AC-OPF và của nút trọng yếu) trích dẫn chưa tra lại | tra nguồn gốc | khi một mục được mở (§16.6) |

### 17.6 Chỉ mục kiểm thử mà tài liệu 02 yêu cầu (cho [09])

Bảng đếm id **được trích tường minh** trong tài liệu này (dải “01…05” đã được khai triển). Mọi id trích dẫn **phải** tồn tại trong [09] với đúng phạm vi mô tả ở bảng miền hợp lệ của mục chứa nó; id ngoài dải đăng ký là lỗi (idlint). Các họ theo ngành (SPF, HAZ, VUL, WTR, TEL, HLT, ECO, SUP, EMG, STR) do [20 §11] và [09] định nghĩa, tài liệu này không trích.

| # | Họ test | Dải đăng ký | Id được trích | Id chưa trích (do tài liệu khác định nghĩa) | Mục chính |
|---|---|---|---|---|---|
| 1 | TST-UNIT | 01–18 | 02–09, 14–18 | 01, 10–13 | §3 (03, 04, 16), §4 (05), §5 (06), §7 (07), §8 (08), §6 (17), §11 (18), §14 (15), §15 (02, 08, 09), §9, §10, §13 (14) |
| 2 | TST-INV | 01–20 | 01–20 | – | §13 |
| 3 | TST-CONV | 01–04 | 01–04 | – | §2.5, §3, §4 (03), §12, §15 (04) |
| 4 | TST-MMS | 01–10 | 01–10 | – | §3 (01, 02), §7 (03, 04), §4 (05, 06, 09), §6 (07, 10), §5 (08) |
| 5 | TST-DET | 01–05 | 01–05 | – | §4 (01), §11 (02), §12 (01, 02, 04), §13 (01–05) |
| 6 | TST-VAL | 01–14 | 01–08 | 09–14 | §3, §5 (01, 02), §7, §8 (03), §6 (04), §12 (01–06), §14.8 (07), §7–§10 (08) |
| 7 | TST-GOLD | 01–06 | 01, 02, 03, 05, 06 | 04 | §4 (01), §3 và §5 (02), §7 (03), §13.8 (05, 06) |
| 8 | TST-AI | 01–09 | 01, 02, 03, 07, 08, 09 | 04–06 | §14 |
| 9 | TST-INT | 01–14 | 07 | 01–06, 08–14 | §7, §8, §11 (ghép HYD → IMP → TRF, MPC bơm) |
| 10 | TST-PERF | 01–10 | 02, 03 | 01, 04–10 | §13.3.5 (INV-05) |
| 11 | TST-CON | 01–06 | 05 | 01–04, 06 | §13.2 (INV-10) |
| 12 | TST-DOC | 01–04 | 03 | 01, 02, 04 | §16.10, §17 |
| 13 | TST-E2E, TST-REG, TST-SEC, TST-CTX | 01–11; 01–03; 01–09; 01–08 | không trích | toàn bộ | không thuộc phạm vi toán và vật lý |

### 17.7 Quy trình đóng U và tiêu chí đóng tài liệu

```text
procedure CLOSE_U(item):                        # item = một hàng của §17.5 hoặc một ô U trong tài liệu
  loại ← classify(item) ∈ {THAM_SO, NGUONG, KHANG_DINH, NGUON}
  case THAM_SO:     hiệu chuẩn trên tập A (SPSA, Nelder–Mead; §11.3); kiểm định trên tập giữ lại A' (§12.3)
                    ghi dải bất định và phiên bản bộ hiệu chuẩn; thiếu dữ liệu ⇒ giữ U và cờ VERIFY-BEFORE-USE
  case NGUONG:      đo biên độ thực ở ca chuẩn; chọn ngưỡng có hệ số an toàn; ghi vào bảng DAT-PRM tương ứng
                    đổi sau khi chốt = đổi hợp đồng (contract_version mới, [12])
  case KHANG_DINH: (a) tra nguồn gốc và ghi mã EV ở [14]; (b) viết test đối chứng (nghiệm giải tích hoặc ca kinh điển)
                    (c) hai nguồn mâu thuẫn ⇒ dùng nguồn gốc và ghi chú mâu thuẫn (tiền lệ EV-061)
  case NGUON:       đối chiếu bản gốc; thông tin thư mục lấy từ trí nhớ ⇒ giữ nhãn "W một phần" cho tới khi đối chiếu
  cập nhật nhãn ở §17.2, xóa hoặc sửa hàng ở §17.5, ghi một dòng vào nhật ký tiến trình
  ID mới (nếu có) chỉ được định nghĩa ở tài liệu chủ
```

| # | Tiêu chí đóng tài liệu 02 (cổng G-doc) | Cách kiểm |
|---|---|---|
| 1 | Markdown hợp lệ (số cột bảng, hàng rào mã, `$$` cân bằng), không còn từ khóa giữ chỗ chờ điền | `mdcheck`: 0 lỗi, 0 cảnh báo |
| 2 | ID nằm trong dải đăng ký; mỗi ID chỉ được định nghĩa một lần, ở ô đầu hàng bảng của tài liệu chủ | `idlint --defs`: 0 vấn đề, 0 trùng |
| 3 | Kiểm kê giữ kiến thức §16 khớp | `retention16` thoát mã 0 (nguyên mẫu TST-DOC-03) |
| 4 | Mọi số nhãn C có script trong §17.3 | rà §17.2 và §17.3 |
| 5 | Mọi EV được trích có định nghĩa ở [14] | đối chiếu §17.4 và [14] |
| 6 | Mọi TST được trích có định nghĩa ở [09] | đối chiếu §17.6 và [09] |
| 7 | Mọi U trọng yếu có cách đóng và pha hoặc cổng | rà §17.5 |
| 8 | ADR, slot, KPI, NB khớp [01] (sau bản vá v1.1) và [14] | đối chiếu chéo |

### 17.8 Con trỏ tới các sổ khác

| # | Nội dung | Nơi | Ghi chú |
|---|---|---|---|
| 1 | Bảng miền hợp lệ: giao thông vĩ mô, vi mô, nhu cầu | §3.10 | cột “Khi vi phạm” nêu mã lỗi |
| 2 | Bảng miền hợp lệ: phân bổ và trò chơi | §4.6 | dạng hạn chế → hệ quả → xử lý |
| 3 | Bảng miền hợp lệ: tín hiệu | §5.7 | – |
| 4 | Bảng miền hợp lệ: metro | §6.7 | – |
| 5 | Bảng miền hợp lệ: mưa, thủy văn, ngập | §7.9 | – |
| 6 | Bảng miền hợp lệ: tác động, hysteresis, cascade | §8.7 | – |
| 7 | Bảng miền hợp lệ: lưới điện và pin | §9.8 | – |
| 8 | Bảng miền hợp lệ: không khí | §10.7 | – |
| 9 | Bảng miền hợp lệ: tối ưu và điều khiển | §11.7 | – |
| 10 | Tham số và móc kiểm thử: kiểm chứng và UQ | §12.8 | gồm bảng tham số |
| 11 | Bảng miền hợp lệ: bất biến INV-01…14 | §13.7 | – |
| 12 | Bảng miền hợp lệ: bất biến đa ngành INV-15…20 | §13.8.7 | – |
| 13 | Móc kiểm thử, trạng thái kiểm chứng, điểm còn mở: AI | §14.12 | có bảng trạng thái riêng của §14 |
| 14 | Bảng miền hợp lệ: phục hồi và lý thuyết mạng | §15.11 | – |
| 15 | Ma trận hợp lệ liên ngành, KPI-16…25, test theo ngành | [20 §11] | cùng khuôn với §17.2 |
| 16 | Bảng giữ kiến thức (retention) | [14] Phụ lục A | kiểm bằng TST-DOC-03 |
| 17 | Định nghĩa TST, DAT-PRM, EV | [09], [08], [14] | tài liệu này chỉ tham chiếu |

### 17.9 Miền hợp lệ, hạn chế và móc kiểm thử (§17)

| Nội dung | Miền hợp lệ | Hạn chế chính | Kiểm thử |
|---|---|---|---|
| Ma trận mô hình (§17.2) | một hàng cho mỗi họ mô hình của §2–§16; nhãn theo §0 | ghi *trạng thái*, không chứng minh đúng; nhãn lỗi thời nếu script hoặc nguồn đổi mà bảng không cập nhật | TST-DOC-03; `retention16` (nguyên mẫu) |
| Sổ script (§17.3) | script chạy bằng `python3 -I`, đầu vào cố định trong script | script nằm ngoài kho đặc tả; chưa đóng gói thành test vàng | cập nhật khi thêm số nhãn C mới |
| Sổ EV (§17.4) | mỗi EV có định nghĩa ở [14] | một số EV là nguồn thứ cấp hoặc thư mục lấy từ trí nhớ | đối chiếu với [14] ở bước cuối |
| Sổ U (§17.5) | mọi nhóm U trọng yếu của §2–§16 | không liệt kê U trong ví dụ minh họa riêng lẻ; pha “theo [PLAN]” chưa có ngày | rà theo §17.7 |
| Chỉ mục test (§17.6) | các id tài liệu 02 trích tường minh | [09] có thể định nghĩa thêm; id doc 02 trích mà [09] thiếu là lỗi | kiểm chéo khi viết [09] |


---

## 18. Hợp đồng trạng thái mô phỏng → trực quan hóa 3-D (CTM + Flood-lite + urban_flood2d)

### 18.1 Phạm vi và nguyên tắc

Mục này quy định cách **truyền trạng thái đã tính** từ bộ giải sang viewer. Nó không bổ sung một mô hình vật lý mới, không làm thay đổi phương trình CTM ở §3 hoặc Flood-lite ở §7, và không coi tọa độ hiển thị là tọa độ địa lý. Nguồn trạng thái là `backend/python/simulator.py`; API chỉ kiểm tra cấu trúc và chuyển dữ liệu; `frontend/web/src/pages/Globe3DPage.tsx` chỉ ánh xạ trạng thái sang mesh.

Quy tắc bắt buộc:

1. Không sinh xe, lưu lượng, độ sâu hay chuyển động độc lập trong renderer để thay cho trạng thái solver.
2. Dữ liệu hiển thị phải mang đúng chỉ số thời gian, ID link/cell và đơn vị từ solver.
3. Không được nội suy/ngoại suy để tạo ra một trạng thái vật lý chưa được tính. Marker xe là dấu hiệu trực quan đại diện cho occupancy, không phải danh tính hoặc quỹ đạo của từng phương tiện.
4. Nếu thiếu `cell_states` trong run được lưu từ phiên bản cũ, UI phải báo thiếu trạng thái chi tiết; không được âm thầm dựng dữ liệu thay thế.
5. Bố cục hiện tại là hành lang tổng hợp. Chỉ khi có phép biến đổi CRS/DEM và dữ liệu đường có nguồn mới được gắn nhãn bản đồ địa lý.

### 18.2 Lấy mẫu trạng thái CTM

Bộ giải hiện hành dùng $\Delta t_c=5\ \mathrm{s}$, $\Delta x_c=150\ \mathrm{m}$ và chốt snapshot mỗi $60\ \mathrm{s}$ (12 bước con); dữ liệu mạng mặc định có bốn link dài $600\ \mathrm{m}$, mỗi link hai làn, tương ứng 16 cell. Các con số này mô tả dataset demo hiện tại, không phải giới hạn cho dataset tương lai.

Với cell $j$ thuộc link $e$, số PCU tổng hai làn là $n_j$; số làn $m_j$; chiều dài cell $L_j$ [m]. API snapshot truyền:

$$
\rho_j=\frac{1000\,n_j}{m_jL_j}\quad[\mathrm{PCU/km/làn}],\qquad
\theta_j=\operatorname{clip}\!\left(\frac{n_j}{N_j},0,1\right),\qquad
N_j=m_j\frac{\rho_{jam,j}}{1000}L_j.
$$

Trong đó $\theta_j$ là tỷ lệ lấp đầy sức chứa, không phải xác suất; $N_j$ [PCU] là sức chứa cell từ đúng tham số CTM. $v_j$ [km/h] được tính bằng cùng hàm nhánh tự do/nhánh tắc tại `_cell_speed_kmh`, sử dụng hệ số năng lực $\phi_{q,j}$ và hệ số tốc độ $\phi_{v,j}$ đã áp dụng ở bước solver. Mật độ tới hạn và mật độ kẹt trong payload có đơn vị PCU/km/làn.

Mỗi phần tử `cell_states` phải có tối thiểu các trường:

| Trường | Đơn vị / miền | Định nghĩa |
|---|---|---|
| `id`, `link_id` | chuỗi định danh | ID ổn định, ví dụ `edge-01:01`; không dùng vị trí mảng thay ID |
| `cell_index` | số nguyên không âm | chỉ số 0-based trong link |
| `position_m`, `length_m` | m | tâm cell và chiều dài cell tính từ đầu link |
| `count_pcu`, `storage_pcu` | PCU | trạng thái và sức chứa cell |
| `density_pcu_per_km_per_lane` | PCU/km/làn | $\rho_j$ |
| `critical_density_pcu_per_km_per_lane`, `jam_density_pcu_per_km_per_lane` | PCU/km/làn | ngưỡng từ FD sau khi quy đổi đơn vị |
| `speed_kmh` | km/h | tốc độ tính từ FD và các hệ số IMP |
| `capacity_factor`, `speed_factor` | – | hệ số áp dụng tại snapshot |
| `occupancy_ratio` | [0, 1] | $\theta_j$ sau khi chặn sai số dấu phẩy động |

**Bất biến nối API:**

$$
\left|\sum_{j\in\mathrm{cells}} n_j-N_{network}\right|\le10^{-9}\max(1,N_{network}),
$$

trong đó `vehicles_in_network` là tổng PCU trong các cell; `origin_queue_pcu` nằm ngoài mạng và **không** cộng vào tổng trên. `minute` xác định snapshot; thứ tự cell là thứ tự link trong `network.json`, rồi chỉ số cell tăng dần. Payload được đưa vào kết quả run và do đó nằm trong digest tái lập.

### 18.3 Ánh xạ giao thông lên hình học 3-D

`network.json` hiện chưa khai báo tọa độ nút/link hoặc CRS. Viewer do đó dựng một hành lang cục bộ ổn định. Với $K$ cell và khoảng cách hiển thị $\ell_v$ (world units), tâm cell thứ $r$ trên trục hành lang là:

$$
x_r=-\frac{K\ell_v}{2}+\left(r+\frac12\right)\ell_v,\qquad r=0,\ldots,K-1.
$$

Cấu hình demo dùng $\ell_v=30$ world units cho cell 150 m; đây là tỷ lệ tạo hình, không phải phép đo không gian. Mỗi mesh cell nhận màu dựa trên tỷ lệ tốc độ hiện thời:

$$
\chi_j=\operatorname{clip}\!\left(1-\frac{v_j}{v_{f,j}},0,1\right),
$$

trong đó $v_j$ đã bao gồm hệ số tác động IMP; $v_{f,j}$ là tốc độ tự do cơ sở của link. Đây là chỉ báo tắc nghẽn trực quan, không thay cho mật độ hoặc KPI. Giá trị PCU và mật độ thật luôn lấy từ `cell_states`, không suy ngược từ màu.

Viewer tạo tối đa 6 marker/cell theo $\theta_j$. Số marker là phép mã hóa trực quan bị chặn, không bằng số xe chính xác; không dùng marker để tính KPI, tốc độ hay lưu lượng. Khi phát timeline, viewer thay trạng thái marker và màu cell bằng snapshot phút tiếp theo; không cho xe tự chạy theo đồng hồ độc lập với CTM.

### 18.4 Ánh xạ Flood-lite lên từng ô lưu vực

`depths_m[i]` ánh xạ theo **cùng thứ tự** `BASIN["cells"][i]`. Mỗi ô có diện tích, cao độ mặt đất và ID; viewer tạo một tile nền và một mesh nước riêng. Ô có độ sâu bằng 0 phải không hiện lớp nước; không vẽ một mặt nước phẳng toàn vùng từ `max_depth_m`.

Để dễ quan sát trong phối cảnh, bản dựng demo dùng hệ số phóng đại đứng $s_h=40$ world units/m:

$$
h_{display,i}=s_h\,h_i,\qquad y_{water,i}=y_{ground,i}+\frac{h_{display,i}}{2}.
$$

$s_h$ chỉ là hệ số trực quan, **không** tham gia phương trình thủy lực, không thay đổi `depths_m`, thể tích hoặc cân bằng khối lượng. Chênh cao độ giữa tile được biểu diễn tương đối theo dữ liệu `ground_elevation_m`; bố trí ngang là tổng hợp, chưa CRS/georeferencing. UI phải ghi rõ độ phóng đại đứng và trạng thái dữ liệu synthetic khi trình bày kết quả khoa học.

### 18.5 Bằng chứng, kiểm thử và giới hạn hiện tại

| Yêu cầu | Nơi triển khai | Bằng chứng kiểm thử |
|---|---|---|
| Snapshot lưu toàn bộ CTM cell | `simulator.py::_run_once`, `_cell_state_records` | `test_minute_snapshots_preserve_reconciled_ctm_cell_states` |
| Tái lập có chứa payload cell | digest `baseline.output_sha256` và `CODE_SHA256` | `test_same_version_triple_replays_bit_for_bit` |
| Snapshot đa tốc độ có cell và tốc độ thật | `multirate_coupling.py::run_two_rate_scenario` | `test_multirate_snapshots_expose_real_cell_state_and_nonzero_speed` |
| API từ chối cell state sai kiểu/ngoài miền | `backend/api/src/services/simulatorClient.ts` | typecheck/build API; chưa có test harness chuyên biệt cho validator nội bộ |
| Màu đường/marker lấy đúng snapshot | `Globe3DPage.tsx::applyTrafficSnapshot` | cần browser smoke sau khi API/MongoDB khởi động |
| Độ sâu nước theo từng cell | `Globe3DPage.tsx::buildBasinLayout` và hiệu ứng cập nhật snapshot | đối chiếu `depths_m[i]` với `basin.cells[i]` |

Giới hạn cần giữ nguyên trong báo cáo: lưu vực chỉ có ba ô tổng hợp; mạng chỉ có bốn link tổng hợp; không có tọa độ địa lý, địa hình DEM, bản đồ thoát nước, dữ liệu đếm xe, dữ liệu mưa thực đo hoặc hiệu chuẩn tham số. Hình khối thành phố procedural chỉ tạo khung không gian; không phải công trình thật. Mô hình CTM là mô hình vĩ mô PCU và không mô phỏng quỹ đạo phương tiện riêng lẻ.

**Tiêu chí chấp nhận:** snapshot phải qua kiểm tra bảo toàn; số cell trên 3D khớp số cell snapshot; mỗi tile nước nhận đúng chỉ số độ sâu; trạng thái thiếu dữ liệu phải nhìn thấy; không được dùng dữ liệu sinh ngẫu nhiên cho lớp mô phỏng. Chỉ sau khi có DEM, CRS, geometry đường/lưu vực và dữ liệu hiệu chuẩn có nguồn mới được nâng cấp thành digital twin địa lý.


### 18.6 Hợp đồng lưới ngập 2-D `urban_flood2d`

`urban_flood2d` là analysis module riêng, không thay thế Flood-lite trong run mặc định. Input/output dùng đơn vị SI; grid arrays được flatten theo row-major-yx: $k=j\,n_x+i$. API phải truyền và viewer phải kiểm tra đủ `nx`, `ny`, `dx_m`, `dy_m`, `cell_order`, `bed_elevation_m`; mỗi snapshot có `t_s` thật do solver tích lũy và `depths_m` có đúng $n_xn_y$ phần tử hữu hạn, không âm. Vận tốc `velocity_x_mps`, `velocity_y_mps` cùng thứ tự lưới; renderer không suy đoán CRS.

Viewer dựng một tile nền và một mesh nước trên mỗi cell. Tỷ lệ mặt bằng tuân theo `dx_m:dy_m`; cao độ nền chỉ được ánh xạ tương đối khi chưa có transform địa lý. `depths_m[k]` mới là độ sâu vật lý; hệ số phóng đại đứng chỉ tác động lên mesh. Không nội suy để lấp snapshot hoặc chuyển lưới tổng hợp thành tọa độ Hà Nội.

Bằng chứng tích hợp hiện tại: `analysis.py` expose `urban_flood2d`; `Globe3DPage.tsx` gọi analysis API, cho chọn local-inertial/diffusive-wave, dựng mesh theo từng cell và đổi trạng thái theo snapshot slider. Cần browser smoke test trên stack chạy đầy đủ trước khi xem tích hợp UI là nghiệm thu cuối. Điều kiện chấp nhận số vẫn gồm lake-at-rest, không âm, cân bằng thể tích và Froude dưới 1; `validity` phải giữ nhãn synthetic/unverified nếu chưa có DEM, biên và quan trắc.
