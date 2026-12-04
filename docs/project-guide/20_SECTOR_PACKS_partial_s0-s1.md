# 20 — SECTOR PACKS · Hanoi City OS

## 0. Điều khiển tài liệu

| Trường | Giá trị |
|---|---|
| doc_id | DOC-20 |
| file | 20_SECTOR_PACKS.md |
| version | 1.0.0 |
| status | Draft-for-approval (người duyệt: R-HUM = Hiếu) |
| date | 2026-10-27 |
| depends_on | 14_DECISIONS_AND_ASSUMPTIONS (ADR-001…052, ASM, EV, RISK) · 01_SYSTEM_ARCHITECTURE (§1.4, §3.3) · 02_MATH_AND_PHYSICS (§2, §8, §9, §13, §15) |
| contract_version | CV-1 |
| owner_role | R-SIM |
| audience | R-SIM, R-DATA, R-QA, R-AI (và R-REV khi rà soát công thức) |
| reads_next | 03_TECHNICAL_SPECS |

### Sứ mệnh (nguyên văn chỉ thị)

> tiếp tục công việc đồng thời sau này mỗi lần làm ghi tiến trình vào progcess.md và mở rộng cải tiến mở rộng vấn đề thay vì tập trung vào 1 mặt như giao thông mà mở rộng ra các mặt khác ví dụ thiên tai, black swan, điện, nước, kinh tế, (bạn hãy mở rộng thêm)

(Chỉ thị ngày 22/10/2026; tệp tiến trình của dự án là `process.md`.) Tài liệu này đáp ứng chỉ thị như sau:

| Vế của chỉ thị | Tài liệu đáp ứng bằng | Ở đâu |
|---|---|---|
| “mở rộng … thay vì tập trung vào 1 mặt như giao thông” | **khung gói ngành**: mỗi ngành là một plug-in ghép với phần còn lại chỉ qua mức dịch vụ φ và đồ thị phụ thuộc có kiểu | §1 |
| “thiên tai” | thư viện hiểm họa (mưa cực đoan, lũ sông, bão, nóng ẩm, động đất, cháy, hóa chất, sự cố hệ thống) và mô hình tổn thương–sửa chữa | §2, §3 |
| “black swan” | lớp kịch bản STRESS (không phải dự báo): đuôi cực trị, sự kiện kép, reverse stress, ra quyết định dưới bất định sâu, cảnh báo sớm | §10 |
| “điện” | lưới điện mở rộng: phân phối, cắt tải luân phiên, SAIDI/SAIFI (toán nền DC ở [02 §9]) | §5 |
| “nước” | mạng cấp nước thủy lực có áp, bể, rò rỉ, clo và ô nhiễm | §4 |
| “kinh tế” | kinh tế rút gọn (DIIM, ARIO-lite) và phân tích chi phí–lợi ích; hàng thiết yếu và khẩu phần | §7, §8 |
| “(bạn hãy mở rộng thêm)” | viễn thông, y tế và dịch bệnh, cứu hộ và sơ tán; danh sách gói ứng viên và giao thức thêm gói mới | §5, §6, §9, §1.10 |
| “ghi tiến trình vào progcess.md mỗi lần làm” | quy tắc làm việc của mọi AI (không nằm trong tài liệu này) | [12], PLAN, AGENTS_RULES |

**Cách đọc (dành cho AI agent).** Tài liệu này là đặc tả **quy phạm** của các gói ngành (Sector Pack, SP) và của **khung** nối chúng (§1). Mã nguồn **PHẢI** khớp công thức, đơn vị, miền hợp lệ và dung sai ở đây; mọi sai khác ⇒ change request theo [12]. Không có mã triển khai (ADR-027) — chỉ công thức, giả mã, bảng và cấu hình khai báo. Toán nền (giao thông, thủy văn, điện DC, cascade, bất biến, Cortex) nằm ở [02]; tài liệu này chỉ thêm phần riêng của từng ngành và con trỏ.

**Nhãn kiểm chứng.** **C** = đã tính lại bằng script độc lập (ví dụ số trong văn bản là đầu ra script; tên script ở bảng kiểm chứng §1.13 và §11); **W** = đã tra cứu online (kèm mã EV); **T** = kiến thức giáo trình hoặc bài báo kinh điển, chưa tra lại trong dự án; **U** = **chưa xác minh** — mọi giá trị U mang cờ VERIFY-BEFORE-USE và không được dùng làm kết luận. Giá trị minh họa do tác giả chọn (không phải số liệu Hà Nội) luôn ghi U.

**Quy tắc dùng ID.** Mỗi ID chỉ được **định nghĩa** ở ô đầu của một hàng bảng trong tài liệu chủ: DAT → [08]; EVT → [10]; API → [01]; mã lỗi E-… → [03]; TST → [09]; INV → [02 §13]; ADR, ASM, EV, RISK → [14]. Tài liệu này **không** định nghĩa lại: các bảng ngữ nghĩa (§1.11, §1.13) dùng cột `#` ở đầu và ghi ID ở cột sau; ngữ nghĩa trong các bảng đó là điều tài liệu chủ phải chép lại.

**Bản đồ đọc theo việc cần làm.** Đọc đúng mục cần dùng; §1 luôn đọc trước.

| Việc cần làm | Đọc theo thứ tự | Ghi chú |
|---|---|---|
| Hiểu khung: mức dịch vụ, đồ thị phụ thuộc, đệm, cascade mềm | §1.1–§1.5 | nền của mọi gói |
| Nạp và kiểm đồ thị phụ thuộc; quy tắc trễ theo slot | §1.6, rồi [02 §13.8] | lỗi E-SIM-010 |
| Cài số ngẫu nhiên có khóa; đọc chéo nhịp | §1.7, §1.8 | dùng chung mọi gói |
| Xử lý vòng phụ thuộc tương hỗ và khởi động đen | §1.9 | |
| Thêm một ngành mới; viết manifest | §1.10, §1.11 | giao thức thêm gói |
| Xử lý thiếu dữ liệu, gói lỗi hoặc bị tắt | §1.12 | không bao giờ mặc định φ = 1 |
| Cài MOD-HAZ | §2 | bộ sinh cưỡng bức (ADR-046) |
| Cài MOD-VUL và sửa chữa | §3 | hư hại đơn điệu (INV-18) |
| Cài MOD-WTR | §4 | thủy lực có áp (INV-15) |
| Cài điện mở rộng và viễn thông | §5, nền ở [02 §9] | cắt tải luân phiên, SAIDI/SAIFI |
| Cài y tế và dịch bệnh | §6 | INV-17 |
| Cài kinh tế rút gọn | §7 | INV-19, ADR-048 |
| Cài hàng thiết yếu | §8 | INV-16, ADR-049 |
| Cài cứu hộ và sơ tán | §9 | INV-17 (điều khoản c) |
| Cài stress, black swan, sự kiện kép | §10 | ADR-047 |
| Kiểm ma trận hợp lệ liên ngành, KPI-16…25, tham số, kiểm thử | §11 | dùng chung với [02 §17] |

---

## 1. Khung Sector Pack (SPF)

### 1.1 Phạm vi và nguyên tắc

Đô thị là **hệ thống của các hệ thống**. Giao thông ([02 §3]–[02 §6]), thủy văn ([02 §7]) và lưới điện ([02 §9]) đã có mô hình ở [02]. Mở rộng đa ngành (ADR-044…052) thêm các **gói ngành** — mỗi gói là một plug-in mô hình **rút gọn, hiệu chuẩn riêng theo ngành** — ghép với phần còn lại **chỉ qua Thế giới trạng thái** (ADR-015) bằng hai thứ:

1. **mức dịch vụ** $\varphi\in[0,1]$ của từng nút dịch vụ (§1.2);
2. **đồ thị phụ thuộc có kiểu**: vật lý (P), mạng–điều khiển (C), địa lý (G), logic (L), theo phân loại của Rinaldi, Peerenboom và Kelly (2001) (W; EV-055 — đã xác nhận tồn tại; các công thức trong tài liệu này là của dự án, không trích từ bài báo) (§1.3).

Không gói nào gọi trực tiếp gói khác; không biến trạng thái nào có hai bên ghi. **Khung SPF** không phải một module mô phỏng (không có slot): nó gồm (a) lược đồ khai báo gói và đồ thị (§1.10–§1.11), (b) bộ nạp–kiểm hợp lệ chạy khi nạp kịch bản (đồ thị, manifest, đệm), và (c) các quy tắc kết hợp chung của §1.2–§1.9, mà mọi gói dùng lại.

Mười gói và khung được chốt: HAZ (thư viện hiểm họa), VUL (tổn thương tài sản), WTR (cấp nước), TEL (viễn thông), PWR-X (điện mở rộng trên nền [02 §9]), HLT (y tế và dịch bệnh), ECO (kinh tế rút gọn), SUP (hàng thiết yếu), EMG (cứu hộ và sơ tán), STR (stress và black swan). Bảng gói (slot, nhịp, pha) ở §1.10.

| # | Nguyên tắc | Nội dung bắt buộc | Thực thi và kiểm |
|---|---|---|---|
| 1 | Ghép chỉ qua Thế giới trạng thái | gói đọc φ và trạng thái đã công bố của gói khác; mỗi biến có đúng một module ghi | INV-04, INV-20; §1.6 |
| 2 | Hiểm họa là bộ sinh cưỡng bức | HAZ chỉ phát cường độ; không ghi trạng thái ngành; chỉ VUL đổi cường độ thành hư hại (ADR-046) | §2, §3 |
| 3 | Hư hại đơn điệu, sửa chữa tường minh | $d_a$ không giảm trừ khi có sự kiện sửa chữa được ghi nhật ký (INV-18) | §3 |
| 4 | Bảo toàn theo ngành | thủy lực (INV-15), tồn kho (INV-16), ngăn dân cư và người (INV-17) | [02 §13.8] |
| 5 | Thứ tự slot thập phân | đọc cùng bước chỉ từ slot nhỏ hơn; phản hồi từ slot lớn hơn trễ một bước (ADR-045, ADR-041) | §1.3, §1.6 |
| 6 | Đa nhịp có thống kê cửa sổ | nhịp ngành là bội nguyên của 60 s (ADR-051); đọc chéo nhịp bằng thống kê cửa sổ | §1.8 |
| 7 | Tất định và tái lập | một run là một worker tất định (ADR-042); ngẫu nhiên là hàm thuần của khóa | §1.7 |
| 8 | Không mặc định thầm lặng | thiếu dữ liệu không bao giờ thành φ = 1; thang suy giảm L0–L3 | §1.12 |
| 9 | Trung thực về bất định | black swan là STRESS, không phải dự báo (ADR-047, NB-18); kinh tế chỉ tư vấn (ADR-048, NB-15); giá trị U gắn cờ | §10, §1.13 |
| 10 | Dữ liệu hạ tầng trọng yếu và lưỡng dụng | chỉ dữ liệu tổng hợp hoặc nguồn mở; kết quả lỗ hổng chỉ ROLE-PLANNER trở lên (ADR-050, NB-17) | AGENTS_RULES |

**Vị trí trong kiến trúc.** Tầng T2-SP; pha P11 (lõi ngành: SPF, HAZ, VUL, PWR-X, WTR, TEL), P12 (xã hội và kinh tế: HLT, ECO, SUP, EMG), P13 (sự kiện kép và black swan: STR); cổng G5 đóng ở cuối P13.

### 1.2 Mức dịch vụ φ và tổng hợp

**Định nghĩa.** *Nút dịch vụ* $v$ là một điểm cung cấp hoặc tiêu thụ dịch vụ gắn với một thực thể không gian (trạm hạ áp, vùng đo nước DMA, ô phủ sóng, bệnh viện, khu dân cư…). Gọi $r_v(t)\ge0$ là tốc độ **yêu cầu** ở mức dịch vụ đầy đủ và $x_v(t)\ge0$ là tốc độ **thực cấp**. Mức dịch vụ trung bình trong bước $[t_k,t_k+\Delta]$:

$$\varphi_v(k)=\frac{\int_{t_k}^{t_k+\Delta}x_v\,dt}{\int_{t_k}^{t_k+\Delta}r_v\,dt}\in[0,1],\qquad \varphi_v(k)=1\ \text{nếu mẫu số}=0\ (\text{ghi cờ}\ \texttt{no\_demand}).$$

Quy tắc: (i) $\varphi_v$ do **module sở hữu** nút ghi (một người ghi); (ii) $\varphi_v\in[0,1]$ với dung sai $\epsilon_\varphi=10^{-12}$ và **không bị cắt** để che lỗi — vượt biên ⇒ E-VAL-002 (INV-18); (iii) ngoài giá trị trung bình bước, mỗi nút công bố **thống kê cửa sổ** (trung bình, nhỏ nhất) cho bộ đọc chậm (§1.8); (iv) “không có nhu cầu” là một cờ, không phải bằng chứng của dịch vụ tốt.

| Gói | Nút dịch vụ | $\varphi$ là | Mẫu số | Chi tiết |
|---|---|---|---|---|
| PWR | trạm hạ áp hoặc phát tuyến nuôi một cụm phụ tải | năng lượng cấp / năng lượng yêu cầu trong bước | kWh yêu cầu (đã nhân hệ số ưu tiên) | [02 §9], §5 |
| WTR | nút nhu cầu (vùng đo DMA) | lưu lượng thực cấp / lưu lượng yêu cầu (nhu cầu phụ thuộc áp) | m³ yêu cầu | §4 |
| TEL | ô phủ sóng | tỉ lệ yêu cầu được phục vụ = độ phủ × (1 − xác suất chặn) | yêu cầu mỗi giờ | §5 |
| HLT | cơ sở y tế hoặc khu vực | tỉ lệ ca đến được tiếp nhận (không bị chặn hoặc từ chối) | ca mỗi giờ | §6 |
| EMG | vùng phủ cứu hộ | tỉ lệ yêu cầu được phản hồi trong ngưỡng thời gian | yêu cầu | §9 |
| SUP | nút nhu cầu hàng thiết yếu (nhóm hàng × khu) | lượng giao / lượng cần | đơn vị hàng | §8 |
| ECO | ngành kinh tế $s$ | $1-q_s$, với $q_s$ là mức bất khả vận hành (INV-19) | sản lượng danh định | §7 |
| VUL | tài sản $a$ | cờ hoạt động $f_a=F(d_a)$ (INV-18) | không có (trạng thái, không phải dòng) | §3 |
| IMP, NET | cạnh đường, ga, tín hiệu | hệ số năng lực $\varphi_q$ và hệ số tốc độ $\varphi_v$ | năng lực danh định | [02 §8] |
| HAZ | — | không có φ: chỉ phát cường độ cưỡng bức | — | §2 |

**Tổng hợp trên tập nút $\mathcal V$** (trọng số $D_v$ = nhu cầu danh định của nút):

$$\Phi=\frac{\sum_v D_v\varphi_v}{\sum_v D_v},\qquad \varphi^{\min}=\min_v\varphi_v,\qquad S_{0.95}=\frac{\lvert\{v:\varphi_v\ge0.95\}\rvert}{\lvert\mathcal V\rvert},\qquad J=\frac{\bigl(\sum_v\varphi_v\bigr)^2}{n\sum_v\varphi_v^2}.$$

$\Phi$ là mức dịch vụ có trọng số nhu cầu; $\varphi^{\min}$ (min-share) và $S_{0.95}$ cho biết **nút tệ nhất** và **tỉ lệ nút đạt chuẩn**; $J$ là chỉ số Jain về công bằng. **Luôn báo $\Phi$ cùng với $\varphi^{\min}$ và $J$** (ADR-049): trung bình che mất nút bị bỏ rơi. Ví dụ (C): $D=(5,3,2)$, $\varphi=(0.9,0.5,0)$ cho $\Phi=0.6000$, $\varphi^{\min}=0$, $S_{0.95}=0$, $J=0.6164$ — trung bình trông “vừa phải” trong khi một nút hoàn toàn mất dịch vụ.

**Sàn dịch vụ.** Mỗi ngành $s$ có sàn $\varphi_{\mathrm{floor},s}$ (bảng tham số ngành `DAT-PRM-17…26`) mà Cortex coi là **ràng buộc cứng** của lớp chắn an toàn (ADR-052); vi phạm sàn là sự kiện báo cáo, không phải điều chỉnh âm thầm. Chỉ số tổng hợp đa ngành $P_{\mathrm{comp}}=\sum_s w_s\varphi_s$ với trọng số chính sách $w_s$ định nghĩa ở [02 §15].

### 1.3 Đồ thị phụ thuộc có kiểu và quy tắc kết hợp

Đồ thị $\mathcal G=(\mathcal V,E)$: $\mathcal V$ gồm các nút dịch vụ (§1.2) và các nút trạng thái tài sản của VUL; cạnh $e=(u\to v)$ nghĩa là *trạng thái của $u$ ảnh hưởng $v$*. Thuộc tính của cạnh:

| Thuộc tính | Miền giá trị | Ý nghĩa |
|---|---|---|
| loại (type) | P · C · G · L | P: dòng vật chất hoặc năng lượng; C: thông tin, điều khiển; G: chung vị trí địa lý (nguy cơ chung); L: chính sách, tổ chức, hành vi |
| lớp tác động (effect) | S · D · M · F · I | bảng bên dưới |
| kind | ESS · PART:w · SUB:ω · – | chỉ cho cạnh S; “–” là cạnh S mà module nhận tự xử lý (năng lực mạng đường) |
| lag | 0 · 1 | 1 = đọc giá trị đã commit của bước trước; **suy ra từ slot** (quy tắc bên dưới) |
| buffer | “–” hoặc (loại, $B_{\max}$, $\kappa$) | đệm phía nhận (§1.4) |
| map | khóa bảng ghép không gian | ánh xạ nút nguồn → nút nhận kèm trọng số tổng hợp (§1.2); lược đồ ở §1.11 |

| Lớp | Tên | Đi vào đâu | Quy tắc |
|---|---|---|---|
| S | cung cấp, năng lực | mức dịch vụ của nút nhận | công thức kết hợp bên dưới |
| D | nhu cầu, tải | nhu cầu $r_v$ của nút nhận | $r_v=r_v^{0}+\sum_{e\in D(v)}\gamma_e\,y_{u(e)}$, $y_u$ là đại lượng nguồn (dòng, số ca, trạng thái hoảng loạn…) |
| M | điều biến | tốc độ hoặc độ trễ của quá trình ở nút nhận (tốc độ sửa chữa, trễ điều phối, chế độ dự phòng) | $\mu_v=\mu_v^{0}\prod_{e\in M(v)}\bigl(1-w_e(1-\tilde a_e)\bigr)$ |
| F | cưỡng bức, lệnh | đầu vào ngoại sinh hoặc lệnh điều khiển | không đi qua φ; module nhận mô tả trong hợp đồng [10] |
| I | thông tin | quan sát và quyết định của nút nhận | không đổi vật lý; dùng bởi gán luồng, DA và Cortex |

**Quy tắc kết hợp cho cạnh S.** Với nút $v$, gọi $\tilde a_e\in[0,1]$ là **khả dụng hiệu dụng** của nhà cung cấp trên cạnh $e$ sau đệm và sau quy tắc trễ (§1.4), và $\varphi^{\mathrm{cap}}_v\in[0,1]$ là **trần năng lực nội tại** của $v$ (phần năng lực danh định còn dùng được, ví dụ công suất bơm còn lại sau khi hỏng một tổ máy hoặc giảm công suất do nóng). Khi đó

$$\varphi_v=\min\Bigl(\varphi^{\mathrm{cap}}_v,\ \min_{e\in\mathrm{ESS}(v)}\tilde a_e,\ \min_{g\in\mathrm{SUB}(v)}\sum_{e\in g}\omega_e\tilde a_e\Bigr)\cdot\prod_{e\in\mathrm{PART}(v)}\bigl(1-w_e(1-\tilde a_e)\bigr),\qquad w_e\in[0,1],\ \sum_{e\in g}\omega_e=1,$$

với quy ước min rỗng và tích rỗng bằng 1. Ý nghĩa: **ESS** (thiết yếu) — đầu vào bổ sung cho nhau (kiểu Leontief), đầu vào yếu nhất giới hạn đầu ra; **PART:w** (từng phần) — mất hoàn toàn nhà cung cấp chỉ làm mất phần $w$ của dịch vụ; **SUB** (thay thế) — nhiều nguồn thay thế nhau với tỉ trọng $\omega_e$ (ví dụ lưới và máy phát). Trần năng lực, đầu vào ESS và nhóm SUB đều tính theo **tỉ lệ so với nhu cầu đầy đủ** nên cùng đi vào một phép min — **không nhân** để tránh đếm kép (trạm bơm còn 50% công suất được cấp 50% điện vẫn chạy được 50%, không phải 25%); các cạnh PART là những kênh mất mát độc lập nên nhân. Tính chất (T): (i) $\varphi_v\in[0,1]$; (ii) $\varphi_v$ **không giảm** theo mỗi $\tilde a_e$ và theo $\varphi^{\mathrm{cap}}_v$ (đơn điệu — nền của các phép thử đơn điệu ở §1.13); (iii) khi mọi $\tilde a_e\in\{0,1\}$ và $\varphi^{\mathrm{cap}}_v\in\{0,1\}$, công thức thu về phép AND nhị phân của các mô hình cascade cổ điển; (iv) PART với $w_e=1$ và là đầu vào duy nhất trùng ESS.

**Ví dụ (C).** Bệnh viện $H$: điện (ESS, đệm nhiên liệu), nước (ESS, đệm bể), viễn thông (PART:0.3). Khi viễn thông mất ($\tilde a_T=0$) và điện, nước còn: $\varphi_H=\min(1,1)\cdot\bigl(1-0.3\cdot(1-0)\bigr)=0.7$ — khớp giá trị 0.700 trong §1.5.

**Quy tắc cạnh mạng–điều khiển.** Cạnh loại C là **S** khi nút nhận *dùng dịch vụ thông tin làm đầu vào của đầu ra của chính nó* (liên lạc lâm sàng, hoạt động kinh doanh); là **M** khi nó chỉ là kênh *điều khiển hoặc giám sát* của một quá trình vật lý vẫn chạy khi mất kênh (SCADA của lưới điện và bơm nước). Vì vậy TEL→PWR và TEL→WTR là M — mất viễn thông làm **chậm khôi phục** và mất điều khiển từ xa, không cắt dòng điện hay dòng nước ngay — còn TEL→HLT và TEL→ECO là S từng phần.

**Quy tắc trễ (suy ra, không do người dùng chọn).** Gọi $\mathrm{own}(u)$ là module ghi nút $u$ và $\mathrm{slot}(\cdot)$ là slot thập phân của module ([01 §3.3], ADR-045). Khi đó

$$\mathrm{lag}(u\to v)=1\ \ \text{bắt buộc nếu}\ \ \mathrm{slot}(\mathrm{own}(u))\ge\mathrm{slot}(\mathrm{own}(v));\qquad \text{nếu}\ \ \mathrm{slot}(\mathrm{own}(u))<\mathrm{slot}(\mathrm{own}(v))\ \ \text{thì mặc định }0,\ \text{được phép khai báo }1.$$

Cạnh $\mathrm{lag}=1$ đọc giá trị **đã commit của bước $k-1$** (ADR-041). Đây chính là điều khoản (ii) của INV-20 ([02 §13.8]); §1.6 là cách kiểm khi nạp.

### 1.4 Phụ thuộc có đệm (bể chứa, ắc quy, nhiên liệu)

Nhiều phụ thuộc “thiết yếu” thật ra có **đệm**: bể nước cầm cự vài giờ khi trạm bơm mất điện, ắc quy trạm gốc viễn thông cầm cự khoảng ba giờ, nhiên liệu máy phát nuôi bệnh viện. Bỏ qua đệm làm mô hình cascade quá bi quan (§1.5); xử lý đệm theo bước thời gian rời rạc mà không tính **thời điểm cạn bên trong bước** lại làm sai năng lượng và sai thời gian cạn. Khung SPF vì vậy dùng **dạng đóng chính xác** cho mỗi bước.

**Trạng thái và đại lượng.** $B\in[0,B_{\max}]$ là tồn đệm (kWh, m³, lít); $r\ge0$ là tốc độ yêu cầu của nút nhận ở mức đầy đủ; $a=\varphi_u$ là khả dụng của nhà cung cấp (đã áp quy tắc trễ); tốc độ nạp $s=\kappa\,a\,r$ với $\kappa\ge1$ là *tỉ số công suất nạp / tải* ($\kappa=1$: nguồn vừa đủ nuôi tải, không nạp lại được đệm; $\kappa>1$: có dư để nạp lại). Với $s$ và $r$ **hằng số từng đoạn** trong bước $\Delta$:

$$\mathrm{delivered}=\min\bigl(r\Delta,\ B+s\Delta\bigr),\qquad B'=\min\bigl(B_{\max},\ \max(0,\ B+(s-r)\Delta)\bigr),\qquad \mathrm{spill}=\max\bigl(0,\ B+(s-r)\Delta-B_{\max}\bigr),$$

$$\tilde a=\varphi^{\mathrm{avg}}=\frac{\mathrm{delivered}}{r\Delta}\ \ (=1\ \text{nếu}\ r=0),\qquad B'-B=s\Delta-\mathrm{delivered}-\mathrm{spill}\quad(\text{bảo toàn, INV-16}).$$

Thời gian tự cầm cự và thời điểm cạn: $T_{\mathrm{aut}}=B/(r-s)$ khi $r>s$ (vô hạn nếu $s\ge r$); nếu $B<(r-s)\Delta$ thì đệm cạn tại $t_d=t_k+B/(r-s)$ **bên trong** bước — thời điểm này là mốc chính xác của sự kiện BUFFER_DEPLETED để bộ lập lịch sự kiện kế tiếp dùng, và $\tilde a<1$ phản ánh đúng phần bước còn lại thiếu cung cấp.

```text
procedure BUFFER_STEP(B, Bmax, s, r, Δ):          # B, Bmax ≥ 0 ; s, r ≥ 0 (đơn vị/s) ; Δ > 0 (s)
    need      ← r · Δ
    delivered ← min(need, B + s · Δ)
    raw       ← B + (s − r) · Δ
    Bnext     ← min(Bmax, max(0, raw))
    spill     ← max(0, raw − Bmax)
    phi_avg   ← 1 nếu need = 0, ngược lại delivered / need
    return (Bnext, phi_avg, delivered, spill)
```

**Kiểm chứng (C).** (a) Dạng đóng trùng dạng rẽ nhánh (nếu–thì) trên 200 000 ca ngẫu nhiên gồm cả nạp lại và tràn: sai lệch lớn nhất của $(B',\varphi,\mathrm{spill},\mathrm{delivered})$ là $8.9\times10^{-16}$; dư bảo toàn lớn nhất $1.8\times10^{-15}$; **0** vi phạm tính không giảm của $\varphi$ theo $(B,s)$. (b) Độc lập bước: pin 3.6 kWh, tải 1.2 kW, mất nguồn 5 h cấp đúng $3.600000000000$ kWh với $\Delta=60,300,900,3600$ s, tồn cuối bằng 0; $T_{\mathrm{aut}}=3.0$ h (nguồn cấp 50% tải thì $6.0$ h). (c) Ngược lại, cách “cấp đủ cả bước nếu $B>0$ ở đầu bước” cấp **thừa** tối đa một bước năng lượng $r\Delta$:

| Kịch bản | Δ (s) | Năng lượng cấp đúng (kWh) | Cách ngây thơ (kWh) | Sai lệch (kWh) |
|---|---|---|---|---|
| pin 3.55 kWh, tải 1.2 kW, mất nguồn 5 h | 60 | 3.55000 | 3.56000 | +0.01 |
| pin 3.55 kWh, tải 1.2 kW, mất nguồn 5 h | 300 | 3.55000 | 3.60000 | +0.05 |
| pin 3.55 kWh, tải 1.2 kW, mất nguồn 5 h | 900 | 3.55000 | 3.60000 | +0.05 |
| pin 3.6 kWh, tải 1.2 kW, nguồn cấp 50% tải, 8 h | 60 | 8.40000 | 8.41000 | +0.01 |
| pin 3.6 kWh, tải 1.2 kW, nguồn cấp 50% tải, 8 h | 300 | 8.40000 | 8.45000 | +0.05 |
| pin 3.6 kWh, tải 1.2 kW, nguồn cấp 50% tải, 8 h | 900 | 8.40000 | 8.55000 | +0.15 |

Với ắc quy 3 giờ của trạm gốc, $\varphi_{\mathrm{TEL}}$ ở phút 179 bằng $0.99999999999986$ (vừa đủ), ở phút 181 bằng $0$; trung bình 5 giờ là $0.6$ và chỉ số phút đầu tiên có $\varphi=0$ là 180 (C).

**Phạm vi đúng của dạng đóng.** Chỉ chính xác khi $s$ và $r$ hằng số từng đoạn trong bước. Nếu nhà cung cấp chạy **nhanh hơn** bước của đệm, đệm được tiến ở nhịp của phía nhanh (không chậm hơn 60 s) và phía chậm đọc thống kê cửa sổ (§1.8). Giá trị mặc định minh họa của đệm — bể nước cấp 1 giờ, ắc quy trạm gốc 3 giờ, nhiên liệu máy phát bệnh viện 12 giờ, bể nước nội viện 8 giờ — đều là **U**; giá trị thật lấy từ dữ liệu tài sản và bảng `DAT-PRM-17`.

### 1.5 Mô hình mức dịch vụ rút gọn (RSM) và cascade mềm

**RSM** là mô hình **mức S1** của phễu sàng lọc S0 → S1 → S2 → S3 ([02 §15], [02 §16]): trạng thái chỉ gồm $\varphi$ và tồn đệm $B$ trên đồ thị phụ thuộc, không có vật lý mạng. Mỗi bước duyệt module theo thứ tự slot tăng dần, tính $\tilde a_e$ (đọc theo quy tắc trễ, qua BUFFER_STEP nếu cạnh có đệm) rồi $\varphi_v$ bằng quy tắc kết hợp §1.3; chi phí $O(\lvert E\rvert)$ mỗi bước (đồ thị mặc định 71 cạnh × 480 bước cho một kịch bản 8 giờ ≈ $3.4\times10^{4}$ phép tính cạnh). Dùng RSM cho: (i) sàng lọc hàng nghìn kịch bản (reverse stress, RDM — §10); (ii) kiểm chéo thô các gói chi tiết (§1.13); (iii) mức dự phòng L2 của thang suy giảm (§1.12). RSM **không thay thế** mô hình chi tiết của từng gói.

**Cascade mềm khác nhị phân đến mức nào (C).** Thí nghiệm: lưới điện mất 6 giờ (ví dụ tám giờ mô phỏng); mọi tồn đệm tính theo “giờ dịch vụ đầy đủ”; trọng số tổn thất chính sách $w=(1,1,3)$ cho (nước $W$, viễn thông $T$, bệnh viện $H$) — **toàn bộ tham số là minh họa, nhãn U**.

| Nút | Phụ thuộc | Đệm (minh họa) |
|---|---|---|
| $W$ cấp nước | điện lưới (ESS) | bể chứa 1 giờ |
| $T$ viễn thông | điện lưới (ESS) | ắc quy 3 giờ |
| $H$ bệnh viện | điện lưới (ESS) · nước (ESS) · viễn thông (PART:0.3) | nhiên liệu máy phát 12 giờ; bể nước nội viện 8 giờ |

Mô hình **nhị phân không đệm** coi mỗi nút hỏng ngay khi nhà cung cấp hỏng; mô hình **liên tục có đệm** dùng §1.3–§1.4:

| Nút | Tổn thất nhị phân (giờ) | Tổn thất mềm (giờ) |
|---|---|---|
| $W$ | 6.0 | 5.0 |
| $T$ | 6.0 | 3.0 |
| $H$ | 6.0 | 0.9 |
| $L=\sum w\cdot$tổn thất | 30.0 | 10.7 |

Tỉ số mềm / nhị phân bằng $0.3567$: bỏ qua đệm và phụ thuộc từng phần **làm tổn thất bị ước lượng gấp khoảng 2.8 lần** và đưa đến quyết định đầu tư sai (không thấy giá trị của nhiên liệu, ắc quy, bể chứa). Diễn biến mức dịch vụ (C): ở $t=0.5$ giờ $(\varphi_W,\varphi_T,\varphi_H)=(1,1,1)$; $t=1.5$ và $2.5$ giờ: $(0,1,1)$ — bể nước cạn sau 1 giờ; $t=3.5$ và $5.5$ giờ: $(0,0,0.7)$ — ắc quy cạn, bệnh viện chỉ mất phần liên lạc; $t=6.5$ giờ: $(1,1,1)$ khi lưới trở lại (đệm rỗng nhưng nguồn đủ nuôi tải).

**Giá trị biên của nhiên liệu dự trữ (C).** Với cùng sự cố 6 giờ, tổn thất của bệnh viện theo thời lượng nhiên liệu $F$ của máy phát:

| $F$ (giờ) | 0 | 2 | 4 | 6 | 12 |
|---|---|---|---|---|---|
| Tổn thất bệnh viện (giờ) | 6.0 | 4.0 | 2.3 | 0.9 | 0.9 |

Mỗi giờ nhiên liệu thêm giảm tổn thất cho tới khi $F\ge$ thời lượng mất lưới; phần 0.9 giờ còn lại ($0.3\times3$ giờ) là hệ quả của mất viễn thông, không phải mất điện — nên bài toán đầu tư tiếp theo là liên lạc dự phòng, không phải thêm nhiên liệu.

**Chỉ số trọng yếu động.** Với chân trời $H$ và thời gian cầm cự $T^{\mathrm{aut}}_e$ của cạnh $e$ (vô hạn nếu không có đệm), định nghĩa ma trận $M_{uv}=\omega_e\,\mathbf 1\!\left[T^{\mathrm{aut}}_e\le H\right]$ với $\omega_e=1$ cho ESS và $\omega_e=w_e$ cho PART; $R_c=\rho(M)$ (bán kính phổ) là số tái sinh cascade động (T; cùng họ với $R_c$ của [02 §8] và [02 §15]). $R_c<1$ nghĩa là sự cố không tự lan rộng trong chân trời $H$. Ví dụ (C): vòng ba phụ thuộc thiết yếu không đệm có $\rho(M)=1$ (tới hạn); chỉ cần **một** cạnh của vòng có đệm với $T^{\mathrm{aut}}>H$ thì $\rho(M)=0$ — đệm cắt vòng.


### 1.6 Đồ thị phụ thuộc mặc định (71 cạnh) và kiểm INV-20

Đồ thị mặc định $\mathcal G_{\mathrm{def}}=(\mathcal M,E)$ là phiên bản **cấp module** của đồ thị §1.3: $\mathcal M$ gồm 22 module vật lý–xã hội ở slot 1 … 14.8. Các slot 15 … 20 (MET, DA, VAL, CORTEX, REP, BUS) chỉ đọc ở cuối bước (INV-04) nên không thuộc đồ thị. Mỗi gói có thể **tinh chỉnh** ở cấp tài sản (lưới điện, mạng nước…); phép chiếu sang cấp module và phép kiểm INV-20 do PROJECT_AND_CHECK bên dưới thực hiện. Ký hiệu: $E_0\subseteq E$ là tập cạnh **không trễ** (55 cạnh); $E_1=E\setminus E_0$ là tập cạnh **có trễ** (16 cạnh); $G_0=(\mathcal M,E_0)$ là đồ thị đọc-cùng-bước của INV-20 ([02 §13.8]). Cột “trễ” của bảng **suy ra** từ slot theo quy tắc §1.3; cột “kind” và các trọng số PART:w, loại đệm là **giá trị mặc định minh họa (U)**, thay bằng `DAT-PRM-17` và bảng tham số ngành.

| # | u (slot) | v (slot) | loại | tác động | trễ | kind | đệm | ghi chú |
|---|---|---|---|---|---|---|---|---|
| 1 | INT (1) | PWR (5) | L | F | 0 | – | – | lệnh cắt tải, khôi phục |
| 2 | INT (1) | WTR (5.3) | L | F | 0 | – | – | lệnh van, bơm |
| 3 | INT (1) | SIG (10) | L | F | 0 | – | – | kế hoạch tín hiệu |
| 4 | INT (1) | EMG (12.5) | L | F | 0 | – | – | lệnh điều phối, sơ tán |
| 5 | INT (1) | SUP (14.8) | L | F | 0 | – | – | lệnh khẩu phần, giá |
| 6 | SCN (2) | HAZ (3.5) | L | F | 0 | – | – | đối tượng bão và sự kiện của kịch bản |
| 7 | WX (3) | HAZ (3.5) | P | F | 0 | – | – | mưa, nhiệt độ, gió nền |
| 8 | WX (3) | HYD (4) | P | F | 0 | – | – | cưỡng bức mưa (lõi) |
| 9 | WX (3) | AIR (13) | P | F | 0 | – | – | gió và ổn định khí quyển cho khuếch tán |
| 10 | HAZ (3.5) | HYD (4) | P | F | 0 | – | – | mực nước sông, điều kiện biên |
| 11 | HAZ (3.5) | VUL (4.5) | G | F | 0 | – | – | cường độ hiểm họa tại chân tài sản (nguy cơ chung theo địa lý) |
| 12 | HAZ (3.5) | PWR (5) | P | F | 0 | – | – | nắng nóng: tăng nhu cầu, giảm công suất |
| 13 | HAZ (3.5) | WTR (5.3) | P | F | 0 | – | – | nắng nóng: tăng nhu cầu nước |
| 14 | HAZ (3.5) | EMG (12.5) | L | F | 0 | – | – | danh sách sự cố (cháy, hóa chất) |
| 15 | HAZ (3.5) | AIR (13) | P | F | 0 | – | – | nguồn khói, hóa chất |
| 16 | HAZ (3.5) | HLT (14.3) | P | F | 0 | – | – | phơi nhiễm nhiệt |
| 17 | HYD (4) | VUL (4.5) | P | F | 0 | – | – | độ sâu ngập tại tài sản |
| 18 | HYD (4) | IMP (6) | P | F | 0 | – | – | độ sâu ngập: tốc độ đường, tín hiệu, cơ sở |
| 19 | VUL (4.5) | PWR (5) | P | S | 0 | ESS | – | cờ hoạt động của tài sản |
| 20 | VUL (4.5) | WTR (5.3) | P | S | 0 | ESS | – | cờ hoạt động của tài sản |
| 21 | VUL (4.5) | TEL (5.6) | P | S | 0 | ESS | – | cờ hoạt động của tài sản |
| 22 | VUL (4.5) | IMP (6) | P | S | 0 | ESS | – | hư hại đường, cầu, hầm |
| 23 | VUL (4.5) | MTR (12) | P | S | 0 | ESS | – | hư hại hầm và ga |
| 24 | VUL (4.5) | HLT (14.3) | P | S | 0 | ESS | – | hư hại tòa nhà bệnh viện |
| 25 | VUL (4.5) | SUP (14.8) | P | S | 0 | ESS | – | hư hại kho, điểm tập kết |
| 26 | PWR (5) | HYD (4) | P | S | 1 | ESS | – | điện trạm bơm thoát nước (trễ 1 bước) |
| 27 | PWR (5) | WTR (5.3) | P | S | 0 | ESS | tank | điện trạm bơm (đệm: bể chứa) |
| 28 | PWR (5) | TEL (5.6) | P | S | 0 | ESS | battery | điện trạm gốc (đệm: ắc quy, máy phát) |
| 29 | PWR (5) | IMP (6) | P | S | 0 | PART:0.5 | – | điện tín hiệu và cơ sở |
| 30 | PWR (5) | MTR (12) | P | S | 0 | ESS | – | điện kéo và ga |
| 31 | PWR (5) | HLT (14.3) | P | S | 0 | ESS | fuel | điện bệnh viện (đệm: nhiên liệu máy phát) |
| 32 | PWR (5) | ECO (14.6) | P | S | 0 | PART:0.5 | – | mức dịch vụ ngành |
| 33 | WTR (5.3) | EMG (12.5) | P | S | 0 | PART:0.5 | – | nước chữa cháy |
| 34 | WTR (5.3) | HLT (14.3) | P | S | 0 | ESS | tank | nước bệnh viện (đệm: bể chứa) |
| 35 | WTR (5.3) | ECO (14.6) | P | S | 0 | PART:0.3 | – | mức dịch vụ ngành |
| 36 | TEL (5.6) | PWR (5) | C | M | 1 | – | – | SCADA, điều khiển từ xa (điều biến tốc độ khôi phục) |
| 37 | TEL (5.6) | WTR (5.3) | C | M | 1 | – | – | SCADA bơm (điều biến tốc độ khôi phục) |
| 38 | TEL (5.6) | IMP (6) | C | M | 0 | – | – | điều khiển tín hiệu (về chế độ dự phòng) |
| 39 | TEL (5.6) | EMG (12.5) | C | M | 0 | – | – | liên lạc điều phối (trễ điều phối) |
| 40 | TEL (5.6) | HLT (14.3) | C | S | 0 | PART:0.3 | – | liên lạc lâm sàng |
| 41 | TEL (5.6) | ECO (14.6) | C | S | 0 | PART:0.2 | – | mức dịch vụ ngành |
| 42 | IMP (6) | NET (7) | P | S | 0 | – | – | hệ số năng lực và tốc độ cạnh |
| 43 | IMP (6) | SIG (10) | P | M | 0 | – | – | chế độ tín hiệu |
| 44 | NET (7) | ASG (9) | P | I | 0 | – | – | trạng thái đồ thị |
| 45 | NET (7) | TRF (11) | P | S | 0 | – | – | năng lực và tốc độ cạnh |
| 46 | DEM (8) | ASG (9) | L | D | 0 | – | – | cầu OD |
| 47 | ASG (9) | TRF (11) | P | D | 0 | – | – | luồng |
| 48 | SIG (10) | TRF (11) | P | S | 0 | – | – | trạng thái tín hiệu |
| 49 | TRF (11) | ASG (9) | P | I | 1 | – | – | thời gian di chuyển cho phân bổ bước sau |
| 50 | TRF (11) | EMG (12.5) | P | I | 0 | – | – | thời gian di chuyển |
| 51 | TRF (11) | AIR (13) | P | F | 0 | – | – | trường phát thải giao thông |
| 52 | TRF (11) | SUP (14.8) | P | I | 0 | – | – | thời gian giao hàng |
| 53 | MTR (12) | DEM (8) | L | D | 1 | – | – | chọn phương thức: mức dịch vụ metro: cầu đường bộ |
| 54 | EMG (12.5) | VUL (4.5) | L | M | 1 | – | – | đội sửa chữa, cứu hộ (điều biến tốc độ sửa) |
| 55 | EMG (12.5) | NET (7) | L | F | 1 | – | – | đảo chiều làn, lớp phủ sơ tán (áp dụng bước sau) |
| 56 | EMG (12.5) | POP (14) | L | D | 0 | – | – | trạng thái sơ tán |
| 57 | EMG (12.5) | HLT (14.3) | L | D | 0 | – | – | bệnh nhân đến |
| 58 | AIR (13) | HLT (14.3) | P | D | 0 | – | – | gánh nặng chất lượng không khí |
| 59 | POP (14) | DEM (8) | L | D | 1 | – | – | lịch hoạt động, niềm tin: cầu OD bước sau |
| 60 | POP (14) | HLT (14.3) | P | D | 0 | – | – | nhóm dân cư phơi nhiễm |
| 61 | POP (14) | SUP (14.8) | L | D | 0 | – | – | trạng thái thông tin, mua hoảng loạn |
| 62 | HLT (14.3) | EMG (12.5) | L | I | 1 | – | – | trạng thái bệnh viện để chọn nơi chuyển |
| 63 | HLT (14.3) | POP (14) | L | D | 1 | – | – | hồi phục, thương vong |
| 64 | HLT (14.3) | ECO (14.6) | L | S | 0 | PART:0.3 | – | lao động khả dụng |
| 65 | ECO (14.6) | DEM (8) | L | D | 1 | – | – | lao động, sản lượng: cầu bước sau |
| 66 | ECO (14.6) | SUP (14.8) | L | D | 0 | – | – | cầu hàng hóa |
| 67 | SUP (14.8) | PWR (5) | P | S | 1 | PART:0.2 | – | nhiên liệu cho máy phát, nạp lại bộ đệm |
| 68 | SUP (14.8) | WTR (5.3) | P | S | 1 | PART:0.3 | – | hóa chất xử lý nước |
| 69 | SUP (14.8) | TEL (5.6) | P | S | 1 | PART:0.2 | – | nhiên liệu cho máy phát, nạp lại bộ đệm |
| 70 | SUP (14.8) | HLT (14.3) | P | S | 1 | PART:0.4 | – | vật tư y tế |
| 71 | SUP (14.8) | ECO (14.6) | P | S | 1 | PART:0.4 | – | đầu vào sản xuất |

**Thống kê của đồ thị mặc định (C).**

| Chỉ tiêu | Giá trị |
|---|---|
| module · cạnh | 22 · 71 |
| theo loại | L 20 · P 44 · G 1 · C 6 |
| theo lớp tác động | S 28 · F 20 · D 12 · M 6 · I 5 |
| theo kind (28 cạnh S) | ESS 13 · PART 12 · “–” 3 (năng lực mạng đường: IMP→NET, NET→TRF, SIG→TRF) |
| cạnh có đệm | 4: PWR→WTR (bể chứa), PWR→TEL (ắc quy), PWR→HLT (nhiên liệu), WTR→HLT (bể chứa) |
| cạnh không trễ · có trễ | 55 · 16 |
| cạnh có trễ theo lớp | S 6 · D 4 · M 3 · I 2 · F 1 |
| cạnh có trễ khai báo khác trễ bắt buộc | 0 (trên cả 71 cạnh: lag = 1 khi và chỉ khi slot(u) ≥ slot(v)) |
| sắp xếp tô-pô (Kahn) của $E_0$ | trùng thứ tự slot; không chu trình (DAG) |
| thành phần liên thông mạnh của $G_0$ | 22 thành phần, đều cỡ 1 |
| chuỗi cùng bước dài nhất | 14 bước nhảy: SCN → HAZ → HYD → VUL → PWR → TEL → IMP → NET → ASG → TRF → EMG → POP → HLT → ECO → SUP |
| thành phần liên thông mạnh của $\mathcal G_{\mathrm{def}}$ (kể cả cạnh trễ) | 1 thành phần cỡ 18 (“lõi phản hồi”): HYD, VUL, PWR, WTR, TEL, IMP, NET, DEM, ASG, SIG, TRF, MTR, EMG, AIR, POP, HLT, ECO, SUP |
| module ngoài mọi vòng | INT, SCN, WX, HAZ |
| chu trình cạnh thiết yếu (ESS) | không có |

Ý nghĩa: toàn bộ nhân quả cùng bước đi theo một chuỗi tối đa 14 bước nhảy theo thứ tự slot; mọi vòng phản hồi (điện–nước–viễn thông–y tế–kinh tế–hàng hóa quay lại điện, nước) đều đi qua **ít nhất một cạnh trễ** (INV-20, điều khoản iii). Bậc vào và bậc ra của từng module (C):

| Module | Slot | Cạnh ra | Cạnh vào | Module | Slot | Cạnh ra | Cạnh vào |
|---|---|---|---|---|---|---|---|
| INT | 1 | 5 | 0 | TRF | 11 | 4 | 3 |
| SCN | 2 | 1 | 0 | MTR | 12 | 1 | 2 |
| WX | 3 | 3 | 0 | EMG | 12.5 | 4 | 6 |
| HAZ | 3.5 | 7 | 2 | AIR | 13 | 1 | 3 |
| HYD | 4 | 2 | 3 | POP | 14 | 3 | 2 |
| VUL | 4.5 | 7 | 3 | HLT | 14.3 | 3 | 9 |
| PWR | 5 | 7 | 5 | ECO | 14.6 | 2 | 5 |
| WTR | 5.3 | 3 | 6 | SUP | 14.8 | 5 | 5 |
| TEL | 5.6 | 6 | 3 | NET | 7 | 2 | 2 |
| IMP | 6 | 2 | 4 | DEM | 8 | 1 | 3 |
| ASG | 9 | 1 | 3 | SIG | 10 | 1 | 2 |

Tổng cạnh ra và tổng cạnh vào đều bằng 71. Bệnh viện (HLT) là nút **phụ thuộc nhiều nhất** (9 cạnh vào); HAZ, VUL và PWR là nút **lan tỏa nhiều nhất** (7 cạnh ra) — đây là nơi ưu tiên theo dõi và gia cố (§3, §10).

**PROJECT_AND_CHECK — chiếu đồ thị cấp tài sản lên cấp module và kiểm INV-20** (chạy khi nạp kịch bản; $O(\lvert\mathcal M\rvert+\lvert E\rvert)$):

```text
procedure PROJECT_AND_CHECK(E_asset, own, slot):
    E0 ← ∅ ; E1 ← ∅ ; violations ← ∅
    for each edge e = (a → b, lag) in E_asset:            # cạnh cấp tài sản hoặc dịch vụ
        mu ← own(a) ; mv ← own(b)
        if mu = mv: continue                              # phụ thuộc nội module: module tự giải
        if slot(mu) ≥ slot(mv) and lag = 0:
            violations ← violations ∪ {(e, "cạnh ngược slot phải có lag = 1")}
        if lag = 0: E0 ← E0 ∪ {(mu → mv)} else E1 ← E1 ∪ {(mu → mv)}
    order ← KAHN(E0)                                      # sắp xếp tô-pô các cạnh không trễ
    if |order| < |M|:                                     # còn chu trình
        for each SCC S of E0 with |S| > 1 (TARJAN): violations ← violations ∪ {(S, "chu trình không trễ")}
    for each (mu → mv) in E0: if slot(mu) ≥ slot(mv): violations ← violations ∪ {((mu, mv), "điều khoản (i)")}
    ess ← cạnh ESS của E_asset (kể cả cạnh trễ)
    for each SCC S of ess with |S| > 1 or có vòng tự thân:
        if S không có nguồn khởi động khai báo (§1.9): violations ← violations ∪ {(S, "thiếu nguồn khởi động")}
    if violations ≠ ∅: dừng nạp; mã E-SIM-010 (bí danh E-SPF-002) cho vi phạm trễ và chu trình,
                       E-SPF-001 cho thiếu nguồn khởi động; liệt kê SCC và cạnh ngược slot
    return (E0, E1, order)
```

**Vectơ kiểm âm (C).** Khai báo cạnh sau là không trễ ⇒ vi phạm (E-SIM-010, không khởi động):

| # | Cạnh | slot(u) ≥ slot(v)? | Kết quả |
|---|---|---|---|
| 1 | TEL→PWR (mạng–điều khiển, điều biến) | 5.6 ≥ 5 | vi phạm |
| 2 | HLT→EMG (trạng thái bệnh viện để chọn nơi chuyển) | 14.3 ≥ 12.5 | vi phạm |
| 3 | SUP→ECO (đầu vào sản xuất) | 14.8 ≥ 14.6 | vi phạm |
| 4 | ECO→DEM (lao động, sản lượng → cầu bước sau) | 14.6 ≥ 8 | vi phạm |
| 5 | EMG→VUL (đội sửa chữa điều biến tốc độ sửa) | 12.5 ≥ 4.5 | vi phạm |

Đồ thị mặc định đúng (có lag = 1 ở cả năm cạnh trên) không có vi phạm nào.

### 1.7 Số ngẫu nhiên có khóa

Các gói cần ngẫu nhiên (độ bền tài sản, thời gian sửa chữa, thời điểm cháy…). Dùng **một luồng tuần tự** thì thêm hoặc bớt một lần lấy mẫu ở đâu đó (đổi nhịp, bật gói khác, bỏ một sự kiện) làm lệch mọi số về sau — phá tái lập (ADR-042) và phá phép so sánh cặp bằng số ngẫu nhiên chung (CRN, [02 §12.7]). Quy tắc của khung: **mỗi lần lấy mẫu là hàm thuần của một khóa**.

**Khóa và bộ sinh (quy phạm).** Khóa $=(\text{seed},\ \text{module},\ \text{lớp thực thể},\ \text{id thực thể},\ j)$:

- $\text{entropy}=\text{seed}$; $\text{spawn\_key}=\bigl(h_{32}(\text{module}),\ h_{32}(\text{lớp thực thể}),\ \text{id thực thể},\ j\bigr)$, với $h_{32}(x)$ là 4 byte đầu (big-endian) của SHA-256 của chuỗi UTF-8 $x$;
- bộ sinh bit **Philox** (bộ sinh dựa trên bộ đếm; Salmon và cs. 2011 — T) nạp từ SeedSequence ở trên; $u$ là số thực $[0,1)$ đầu tiên rút ra;
- **cấm** dùng hàm băm tích hợp của ngôn ngữ (Python đổi muối băm theo tiến trình) và cấm khóa bằng địa chỉ bộ nhớ hoặc thứ tự duyệt;
- biến đổi sang phân phối khác **chỉ bằng nghịch đảo hàm phân phối** (một $u$ cho một giá trị); **cấm** thuật toán loại bỏ (rejection) vì số lần lấy mẫu thay đổi;
- “lớp thực thể” mang cả **mục đích** (ví dụ `asset.cap.flood`, `asset.cap.wind`, `asset.repair`) để hai đại lượng độc lập của cùng một tài sản có khóa khác nhau; $j$ là thứ tự của sự kiện trong lớp đó với thực thể đó, không phải số lần gọi hàm.

**Hệ quả.** (1) Kết quả không phụ thuộc thứ tự thực hiện hay nhịp; (2) kéo dài hoặc rút ngắn một run không đổi các số đã rút; (3) hai kịch bản chỉ khác một tham số dùng chung số ngẫu nhiên (CRN) nên so sánh cặp có phương sai thấp; (4) hư hại **đơn điệu theo cấu tạo**: độ bền ngẫu nhiên $C_a$ của tài sản được rút **một lần** cho mỗi (tài sản, loại hiểm họa); hư hại là hàm không giảm của cường độ so với $C_a$ (§3), nên cường độ tăng không bao giờ làm hư hại giảm (INV-18).

**Kiểm chứng (C).** Khóa $(20261026,\ \text{VUL},\ \text{asset},\ 17,\ j)$: run đánh giá $j=0,\dots,4$ và run chỉ đánh giá $j=0,2,4$ cho **cùng** giá trị ở $j=0,2,4$ (đúng); với luồng tuần tự, ba giá trị đầu của run ngắn **khác** các giá trị $j=0,2,4$ của run dài (đúng là khác). Vectơ vàng (NumPy 2.5.3, phiên bản chạy kiểm chứng):

| j | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| $u$ | 0.18905439465051677 | 0.6594109339318808 | 0.5630581190744581 | 0.4572222519028466 | 0.5999544371785145 |

Đổi phiên bản NumPy hoặc thư viện sinh số ⇒ chạy lại TST-SPF-05; nếu lệch thì phải qua change request (vectơ vàng đổi kéo theo mọi kết quả đã công bố).

### 1.8 Module chậm đọc module nhanh: thống kê cửa sổ

Nhịp ngành là bội nguyên của $\Delta\tau_{\mathrm{sync}}=60$ s (ADR-051). Khi bộ đọc nhịp $\Delta_s$ đọc bộ ghi nhịp $\Delta_f$ ($n=\Delta_s/\Delta_f\in\mathbb N$), **không** lấy mẫu một giá trị cuối cửa sổ — mẫu cuối che mất sự cố ngắn. Bộ ghi nhanh công bố, cho mỗi cửa sổ, thống kê tùy loại đại lượng:

| Loại đại lượng | Thống kê cửa sổ | Công thức | Ví dụ |
|---|---|---|---|
| dòng, năng lượng, thể tích (flow-like) | trung bình theo thời gian | $\bar\varphi=\frac1n\sum_{i=1}^{n}\varphi_i$ | $\varphi_{\mathrm{PWR}}$, lượng nước giao |
| ngưỡng, khả dụng liên tục (threshold-like) | nhỏ nhất và thời lượng gián đoạn | $\varphi^{\min}=\min_i\varphi_i$; $\tau_{\mathrm{out}}=\Delta_f\lvert\{i:\varphi_i<\varphi_{\mathrm{thr}}\}\rvert$ | khởi động máy phát, liên lạc cứu hộ |
| tồn kho, trạng thái (stock) | giá trị cuối cửa sổ | $B_n$ | mực bể, SoC, tồn kho hàng |
| sự kiện | đếm và thời điểm | — | EVT-SPF-02 |

Chiều ngược lại — **bộ đọc nhanh đọc bộ ghi chậm** — giữ giá trị đã commit gần nhất tới lần cập nhật kế tiếp (giữ bậc không).

**Ví dụ (C).** Điện mất 420 s (từ giây thứ 300) trong cửa sổ 900 s, $\varphi_{\mathrm{PWR}}$ theo từng bước 60 s: $(1,1,1,1,1,0,0,0,0,0,0,0,1,1,1)$. **Mẫu cuối cửa sổ** $=1.0000$ (bỏ lỡ hoàn toàn sự cố); **trung bình** $=0.5333$ (thiếu năng lượng); **nhỏ nhất** $=0.0000$ với $\tau_{\mathrm{out}}=420$ s. Bệnh viện có máy phát cần 600 s để khởi động: vì $420<600$ s, máy phát **không bao giờ khởi động** — UPS hoặc ắc quy phải cầm cự trọn 420 s; chỉ thống kê nhỏ nhất kèm thời lượng mới lộ ra điều này, còn trung bình hay mẫu cuối đều không.

### 1.9 Phụ thuộc tương hỗ và khởi động đen

Hai nút $A,B$ phụ thuộc thiết yếu lẫn nhau ($A\leftarrow B$, $B\leftarrow A$) tạo ánh xạ đổi chỗ $T(a,b)=(b,a)$. Hệ quả: **mọi** điểm $(x,x)$ đều là điểm bất động (T; nghiệm không duy nhất); cập nhật đồng bộ từ $(0,1)$ dao động chu kỳ 2: $(0,1)\to(1,0)\to(0,1)$ (C). Đặt trễ đúng **một** cạnh ($A$ đọc $B$ bước trước, $B$ đọc $A$ cùng bước) cho quỹ đạo tất định không dao động — chính là điều INV-20 buộc. Nhưng vòng thiết yếu còn có một tính chất nguy hiểm nữa: **sụp đổ là hấp thụ**.

| # | Tình huống ($A$ đọc $B$ có trễ; $B$ đọc $A$ cùng bước) | Quỹ đạo $(\varphi_A,\varphi_B)$ theo bước |
|---|---|---|
| a | khởi đầu $(0,0)$, không có nguồn khởi động | $(0,0)$ mãi mãi |
| b | khởi đầu $(0,0)$, xung khởi động $\varepsilon=1$ ở bước 2 | $(0,0)\to(1,1)$ ở bước 2 và **giữ** $(1,1)$ sau khi rút $\varepsilon$ |
| c | khởi đầu $(1,1)$, trần năng lực của $B$ tụt về 0.5 ở bước 2–3 rồi trở lại 1 | $(1,0.5)\to(0.5,0.5)$ và **kẹt** ở $(0.5,0.5)$ dù năng lực đã phục hồi |
| d | như c, thêm xung khởi động ở bước 6 | trở về $(1,1)$ |
| e | khởi đầu $(1,1)$, trần của $B$ bằng 0 trong một bước | $(1,0)\to(0,0)$ mãi mãi |
| f | vòng ba nút, chỉ cạnh ngược có trễ, xung 1 bước | $(1,1,1)$ ngay và giữ |
| g | vòng ba nút, **mọi** cạnh có trễ, xung 1 bước | xung quay vòng $(1,0,0)\to(0,1,0)\to(0,0,1)\to(1,0,0)\dots$, không tự duy trì |

**Quy tắc.**

1. Mọi vòng phụ thuộc **thiết yếu** (SCC của các cạnh ESS, kể cả cạnh trễ) **phải khai báo ít nhất một nguồn khởi động ngoại sinh** (máy phát khởi động đen, nguồn di động, ắc quy) cùng điều kiện kích hoạt và thời lượng; thiếu ⇒ manifest không hợp lệ, E-SPF-001.
2. Nguồn khởi động $\varepsilon_v(k)\in[0,1]$ vào nút $v$ của vòng như một phương án thay thế ngoại sinh của các đầu vào ESS: $\varphi_v=\min\bigl(\varphi^{\mathrm{cap}}_v,\ \max(\varepsilon_v,\ \min_{e\in\mathrm{ESS}(v)}\tilde a_e),\dots\bigr)$, các số hạng còn lại như §1.3 — đúng quy tắc đã dùng trong các tình huống b, d, f, g.
3. Vòng đơn có $L$ cạnh trễ cần xung khởi động giữ **ít nhất $L$ bước** mới tự duy trì (C: vòng khép kín mà mọi cạnh đều trễ, $L=1,2,3,4$ — bền khi và chỉ khi giữ $h\ge L$ bước, còn $h<L$ chỉ tạo sóng quay vòng; tình huống b và f là $L=1$, tình huống g là $L=3$).
4. **Phục hồi sau sụp đổ hoặc kẹt một phần là sự kiện tường minh** (khởi động đen, sửa chữa), giống mọi sửa chữa khác (INV-18): không có phục hồi “tự nhiên” chỉ vì nguyên nhân đã hết (tình huống c, e).

### 1.10 Khuôn gói ngành (SPT), bảng gói và giao thức thêm gói

**Khuôn gói ngành (SPT).** Mỗi gói **phải** có đủ 14 mục sau trong mục tài liệu của nó:

| # | Mục SPT | Nội dung bắt buộc | Kiểm bằng |
|---|---|---|---|
| 1 | Phạm vi và loại trừ | mục đích, giới hạn, điều **không** mô hình (liên hệ NB-…) | rà soát |
| 2 | Trạng thái và chủ ghi | biến trạng thái, đơn vị SI ([01 §1.4]), module ghi duy nhất | idlint, INV-04 |
| 3 | Nút dịch vụ và φ | định nghĩa φ, mẫu số, đơn vị (bổ sung bảng §1.2) | TST-SPF-04 |
| 4 | Cạnh vào và ra | loại, lớp, kind, trễ (suy ra), đệm, ánh xạ không gian | TST-SPF-02 |
| 5 | Phương trình | công thức, miền hợp lệ, dung sai, nhãn C/W/T/U | bảng hợp lệ của gói |
| 6 | Nhịp và slot | slot thập phân; nhịp là bội của 60 s | INV-20 |
| 7 | Tham số | bảng `DAT-PRM`: mặc định, đơn vị, nhãn, nguồn | [08] |
| 8 | Sự kiện | EVT phát và nhận, điều kiện, tải trọng | [10] |
| 9 | Bất biến và kiểm thử | INV áp dụng, TST của ngành, vectơ vàng | [09] |
| 10 | Dữ liệu và nguồn gốc | DAT của ngành: lược đồ, độ phân giải, dữ liệu thiếu, nhãn tổng hợp hay nguồn mở | [08] |
| 11 | Suy giảm và lỗi | hành vi ở L0–L3 (§1.12), mã lỗi | [03] |
| 12 | Giới hạn hợp lệ và mục U | điều kiện dùng, mục chưa xác minh | §1.13, [02 §17] |
| 13 | Lưỡng dụng và quyền xem | kết quả lỗ hổng chỉ ROLE-PLANNER trở lên (ADR-050) | AGENTS_RULES |
| 14 | Tích hợp | module, slot, pha và cổng trong PLAN, hợp đồng module | [01 §5], PLAN, [10] |

**Bảng gói** (slot và nhịp theo ADR-045 và ADR-051; nhịp của HLT, ECO, SUP, WTR, EMG là **U** cho tới khi benchmark BM-SIM-05 xác nhận):

| Gói | Module | Slot | Nhịp | Pha | Mục | Trạng thái ghi | Nút dịch vụ chính |
|---|---|---|---|---|---|---|---|
| HAZ | MOD-HAZ | 3.5 | 60 s | P11 | §2 | cường độ hiểm họa tại tài sản; danh sách sự cố | không có (cưỡng bức) |
| VUL | MOD-VUL | 4.5 | 60 s | P11 | §3 | hư hại $d_a$, cờ hoạt động $f_a$, hàng đợi sửa chữa | tài sản |
| PWR-X | MOD-PWR | 5 | 60 s | P10–P11 | §5 (nền [02 §9]) | luồng công suất, SoC, cắt tải luân phiên | phát tuyến |
| WTR | MOD-WTR | 5.3 | 300 s và theo sự kiện | P11 | §4 | áp, lưu lượng, mực bể, chất lượng nước | vùng đo DMA |
| TEL | MOD-TEL | 5.6 | 60 s | P11 | §5 | độ phủ, tải, ắc quy | ô phủ sóng |
| EMG | MOD-EMG | 12.5 | 300 s và theo sự kiện | P12 | §9 | đội cứu hộ, sơ tán, nơi trú ẩn | vùng phủ cứu hộ |
| HLT | MOD-HLT | 14.3 | 900 s | P12 | §6 | giường, hàng đợi, ngăn dịch tễ | cơ sở y tế |
| ECO | MOD-ECO | 14.6 | 3600 s | P12 | §7 | mức bất khả vận hành $q_s$ | ngành kinh tế |
| SUP | MOD-SUP | 14.8 | 3600 s | P12 | §8 | tồn kho, luồng hàng, giá | nút hàng thiết yếu |
| STR | MOD-STR | vòng ngoài | ngoài vòng mô phỏng | P13 | §10 | bộ sinh kịch bản và báo cáo STRESS | không có |
| SPF | khung (không có module) | — | — | P11 | §1 | — | — |

**Giao thức thêm một gói mới** (ví dụ: gói ứng viên bên dưới):

| Bước | Việc | Điều kiện qua bước |
|---|---|---|
| 1 | đề xuất bằng ADR mới (số kế tiếp sau ADR-052) kèm chấm rubric: giá trị + ghép nối + dữ liệu + độ chín − lưỡng dụng, mỗi thành phần 0–3 | tổng ≥ 7 (U) |
| 2 | viết manifest (§1.11) và danh sách nút, cạnh; chạy PROJECT_AND_CHECK (§1.6) trên đồ thị đã thêm | không vi phạm |
| 3 | chọn slot thập phân không trùng; cạnh không trễ thỏa slot(u) < slot(v); nhịp là bội của 60 s | INV-20 |
| 4 | viết đủ 14 mục SPT; mọi giá trị chưa xác minh gắn U | rà soát |
| 5 | đăng ký ID mới ở tài liệu chủ ([08], [09], [10], [01], [03], [14]) | idlint |
| 6 | thêm bất biến (nếu có) vào [02 §13], không thêm ở tài liệu này | INV mới có kiểm thử |
| 7 | thêm tác vụ vào PLAN (pha, cổng) và hợp đồng module ở [10] | PLAN cập nhật |
| 8 | chạy TST-SPF-01…06 và kiểm thử riêng của gói | xanh |

**Gói ứng viên chưa xây** (chỉ là hướng mở rộng; chưa chấm rubric — chấm khi có ADR):

| Ứng viên | Nội dung | Hình thức |
|---|---|---|
| WST | rác thải và chất thải (thu gom, ứ đọng sau ngập, bão) | gói mới |
| EDU | giáo dục (đóng cửa trường, ảnh hưởng cầu đi lại) | gói mới |
| CRD | đám đông, sự kiện đông người | gói mới |
| AGR | nông nghiệp ven đô, chuỗi cung ứng thực phẩm đầu nguồn | gói mới |
| FIN | tài chính (thanh khoản, thanh toán) | gói mới |
| FUEL | nhiên liệu (kho, phân phối) | mở rộng của SUP |
| UHI | đảo nhiệt đô thị | mở rộng của HAZ |
| SWR | thoát nước thải và nước mưa | mở rộng của HYD và WTR |
| BLD | kho nhà (kết cấu, tuổi) | mở rộng của VUL |
| COM | thông tin liên lạc khẩn cấp | mở rộng của EMG |
| LND | sạt lở | mở rộng của HAZ |

### 1.11 Lược đồ khai báo và ID của khung

Bốn lược đồ dữ liệu của khung (định nghĩa chính thức ở [08]; bảng dưới là nội dung quy phạm):

**Bản kê khai gói (manifest, DAT-SPF-01).**

| Trường | Kiểu | Ý nghĩa | Kiểm khi nạp |
|---|---|---|---|
| pack_id | enum HAZ, VUL, PWR, WTR, TEL, HLT, ECO, SUP, EMG, STR | định danh gói | duy nhất |
| version | semver | phiên bản manifest | tăng khi đổi |
| module | token MOD-… | module ghi duy nhất | tồn tại trong danh mục [01 §5] |
| slot | số thập phân | vị trí cập nhật | không trùng; theo ADR-045 |
| cadence_s | số nguyên (s) | nhịp cập nhật | bội nguyên của 60 |
| requires | danh sách pack_id | gói bắt buộc | gói bắt buộc bị tắt ⇒ E-SPF-006 |
| nodes | danh sách (node_id, định nghĩa φ, mẫu số, đơn vị) | nút dịch vụ của gói | node_id duy nhất |
| edges_ref | khóa DAT-SPF-02 | cạnh vào và ra | nút tồn tại (E-SPF-003) |
| params_ref | khóa `DAT-PRM` | bảng tham số của gói | tồn tại |
| restart_sources | danh sách (node_id, nguồn, điều kiện kích hoạt, thời lượng) | nguồn khởi động đen (§1.9) | bắt buộc nếu có vòng ESS (E-SPF-001) |
| degrade_policy | cấu trúc | tham số L1–L3 (§1.12) | trong miền cho phép |
| visibility_role | ROLE-… | quyền xem kết quả lỗ hổng | không thấp hơn ROLE-PLANNER với VUL và STR (ADR-050) |
| status | Draft, Active, Disabled | trạng thái gói | — |

**Bảng cạnh phụ thuộc (DAT-SPF-02).**

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| edge_id | số nguyên | định danh cạnh |
| src_node, dst_node | node_id | nút nguồn và nút nhận |
| type | P, C, G, L | loại (§1.3) |
| effect | S, D, M, F, I | lớp tác động |
| kind | ESS, PART, SUB, – | chỉ cho cạnh S |
| w_or_omega | số trong $[0,1]$ | $w_e$ (PART) hoặc $\omega_e$ (SUB; tổng nhóm bằng 1) |
| sub_group | định danh | nhóm thay thế (SUB) |
| lag | 0 hoặc 1 | phải thỏa quy tắc §1.3 |
| gain | số | hệ số $\gamma_e$ (lớp D) hoặc $w_e$ (lớp M) |
| buffer_ref | khóa DAT-SPF-04 hoặc rỗng | đệm của cạnh |
| map_ref | khóa bảng ghép không gian | ánh xạ nút nguồn → nút nhận và trọng số tổng hợp |
| note | chuỗi | mô tả payload |

**Trạng thái mức dịch vụ (DAT-SPF-03).**

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| node_id, k | khóa | nút và bước |
| phi_mean | số trong $[0,1]$ | trung bình bước (§1.2) |
| phi_min | số trong $[0,1]$ | nhỏ nhất trong cửa sổ (§1.8) |
| tau_out_s | số ≥ 0 | thời lượng gián đoạn trong cửa sổ |
| no_demand | boolean | mẫu số bằng 0 |
| ladder_level | L0, L1, L2, L3 | bậc suy giảm (§1.12) |
| reason | mã | lý do khi không phải L0; φ không xác định ở L3 |

**Trạng thái đệm (DAT-SPF-04).**

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| buffer_id, edge_id | khóa | đệm và cạnh |
| B, B_max | số ≥ 0 | tồn và dung lượng (đơn vị gốc) |
| kappa | số ≥ 1 | tỉ số công suất nạp / tải (§1.4) |
| t_aut_s | số ≥ 0 hoặc vô hạn | thời gian tự cầm cự hiện tại |
| spill_cum | số ≥ 0 | tràn tích lũy |
| state | OK, DEPLETED | trạng thái |
| last_event_t | thời điểm | lần BUFFER_DEPLETED hoặc BUFFER_RESTORED gần nhất |

**ID của khung — ngữ nghĩa quy phạm** (tài liệu chủ chép lại; ID chỉ được *định nghĩa* ở tài liệu chủ):

| # | ID | Ngữ nghĩa | Tài liệu chủ |
|---|---|---|---|
| 1 | EVT-SPF-01 | SERVICE_LEVEL_CHANGED: phi_mean của nút vượt một ngưỡng dải (`DAT-PRM-17`), vượt sàn $\varphi_{\mathrm{floor},s}$ hoặc đổi bậc suy giảm; tải trọng: node_id, k, φ cũ, φ mới, bậc | [10] |
| 2 | EVT-SPF-02 | BUFFER_DEPLETED (thời điểm cạn chính xác $t_d$, §1.4) và BUFFER_RESTORED (tồn trở lại ≥ ngưỡng) | [10] |
| 3 | E-SPF-001 | manifest không hợp lệ: lược đồ sai, gói lạ, **vòng thiết yếu không có nguồn khởi động**; lúc nạp; không khởi động | [03] |
| 4 | E-SPF-002 | chu trình không trễ hoặc cạnh ngược slot có lag = 0; lúc nạp; bí danh E-SIM-010; liệt kê SCC và cạnh ngược | [03] |
| 5 | E-SPF-003 | cạnh tham chiếu nút dịch vụ không tồn tại; lúc nạp | [03] |
| 6 | E-SPF-004 | đệm không nhất quán ($B<0$, $B>B_{\max}$, $\kappa<1$, vi phạm bảo toàn); bí danh E-VAL-001 (bảo toàn) hoặc E-VAL-002 (biên); dừng bước | [03] |
| 7 | E-SPF-005 | φ ngoài $[0,1]$ hoặc không phải số; bí danh E-VAL-002; dừng bước | [03] |
| 8 | E-SPF-006 | gói bắt buộc bị tắt hoặc phiên bản không tương thích; lúc nạp | [03] |
| 9 | API-SPK-01 | liệt kê gói và trạng thái (manifest tóm tắt, bậc suy giảm hiện tại) | [01] |
| 10 | API-SPK-02 | đồ thị phụ thuộc kèm chẩn đoán SCC và cạnh ngược slot | [01] |
| 11 | API-SPK-03 | mức dịch vụ φ và đệm theo thời gian; kết quả lỗ hổng chỉ ROLE-PLANNER trở lên (ADR-050) | [01] |
| 12 | DAT-PRM-17 | bảng tham số của khung (bảng bên dưới) | [08] |

**Tham số khung (nội dung của DAT-PRM-17).** Mọi giá trị do tác giả chọn là **U**.

| # | Tham số | Ký hiệu | Mặc định | Nhãn |
|---|---|---|---|---|
| 1 | dung sai biên φ | $\epsilon_\varphi$ | $10^{-12}$ | C (INV-18) |
| 2 | ngưỡng dải của EVT-SPF-01 | $\theta_{\mathrm{band}}$ | (0.95, 0.5, 0.05) | U |
| 3 | số bước giữ giá trị cũ tối đa ở L1 | $N_{\mathrm{stale}}$ | 5 | U |
| 4 | số bước khỏe liên tiếp để lên một bậc | $N_{\mathrm{hys}}$ | 3 | U |
| 5 | tỉ số công suất nạp / tải mặc định | $\kappa$ | 1.0 (không nạp lại) | U |
| 6 | trần năng lực nội tại mặc định | $\varphi^{\mathrm{cap}}$ | 1 | — |
| 7 | thời gian cầm cự minh họa | bể nước cấp 1 giờ · ắc quy trạm gốc 3 giờ · nhiên liệu bệnh viện 12 giờ · bể nước nội viện 8 giờ | theo ví dụ §1.5 | U |
| 8 | trọng số PART mặc định | $w_e$ | theo bảng §1.6 | U |
| 9 | khóa số ngẫu nhiên | SHA-256 (4 byte đầu), SeedSequence, Philox | §1.7 | C |
| 10 | phiên bản NumPy của vectơ vàng | — | 2.5.3 | C |

### 1.12 Thang suy giảm (degrade ladder)

Quy tắc nền: **không có giá trị mặc định thầm lặng** — thiếu dữ liệu, thiếu đầu vào hoặc lỗi mô hình **không bao giờ** biến thành $\varphi=1$ (hay 0) mà không để lại dấu vết. Mỗi chuyển bậc là sự kiện (EVT-SPF-01 kèm mã bậc); xuống bậc xảy ra ngay, lên bậc cần $N_{\mathrm{hys}}$ bước khỏe liên tiếp.

| Bậc | Điều kiện kích hoạt | Hành vi | Nhãn đầu ra |
|---|---|---|---|
| L0 đầy đủ | đủ đầu vào mới; gói bật; đồ thị hợp lệ | mô hình chi tiết của gói | `L0` |
| L1 đầu vào cũ | thiếu hoặc quá hạn một số đầu vào, không quá $N_{\mathrm{stale}}$ bước | giữ giá trị đã commit gần nhất (giữ bậc không) cho đầu vào thiếu, vẫn chạy mô hình chi tiết | `L1`; cờ stale ở DAT-SPF-03; KPI ghi kèm |
| L2 dự phòng RSM | mô hình chi tiết lỗi, quá hạn hoặc không hội tụ; hoặc đầu vào cũ quá $N_{\mathrm{stale}}$; hoặc gói bị tắt khi kịch bản cho phép | RSM (§1.5) tính φ từ đồ thị với tham số bảo thủ (đầu vào thiếu coi là khả dụng 0); **đóng băng** cập nhật học của Cortex từ dữ liệu bậc này | `L2`; KPI tách riêng; báo cáo gắn nhãn “dự phòng” |
| L3 không an toàn | manifest hoặc đồ thị hỏng giữa chừng; φ không tính được kể cả bằng RSM | φ công bố là **không xác định** (giá trị rỗng kèm mã lý do), không phải một số; bộ đọc vật lý coi đầu vào ESS không xác định là 0 (phía an toàn) và ghi cờ; KPI loại nút đó và đếm số bị loại; Cortex không được hành động trên ngành đó (lớp chắn đóng); run đánh dấu INVALID_FOR_DECISION | `L3`; cần can thiệp: sửa manifest, nạp lại hoặc dừng run |

Mọi KPI trong cửa sổ đánh giá ghi **bậc thấp nhất** đã xảy ra, để một kết quả tính từ dữ liệu suy giảm không bị đọc như kết quả L0. Tham số $N_{\mathrm{stale}}$ và $N_{\mathrm{hys}}$ ở `DAT-PRM-17` (U).

### 1.13 Miền hợp lệ, móc kiểm thử và mục còn mở

| # | Mục | Miền hợp lệ | Dung sai | Nhãn | Script · kiểm bằng |
|---|---|---|---|---|---|
| 1 | Quy tắc kết hợp §1.3 | $\tilde a,w,\omega,\varphi^{\mathrm{cap}}\in[0,1]$; $\sum\omega=1$ | so sánh chính xác (logic) | T · C (ví dụ bệnh viện) | calc19 · TST-SPF-04 |
| 2 | Đệm dạng đóng §1.4 | $s,r$ hằng từng đoạn; $B\in[0,B_{\max}]$; $\Delta>0$ | $10^{-12}$ (C: $8.9\times10^{-16}$) | C | calc19b · TST-SPF-03 |
| 3 | Bảo toàn đệm | như trên | $10^{-12}$ (C: $1.8\times10^{-15}$) | C | calc19b · TST-INV-16 |
| 4 | Đơn điệu của φ theo $(B,s)$ | như trên | không dung sai (0 vi phạm trên 200 000 ca) | C | calc19b · TST-SPF-03 |
| 5 | Cascade mềm và nhị phân §1.5 | ví dụ ba nút; mọi tham số là U | — | C (số) · U (tham số) | calc19 |
| 6 | Trọng yếu động $R_c=\rho(M)$ | chân trời $H$ cố định | — | T · C (vòng ba nút) | calc19 |
| 7 | Chiếu và kiểm INV-20 §1.6 | mọi đồ thị có thuộc tính slot | logic | C (5 vectơ âm) | calc19 · TST-SPF-02 |
| 8 | Khóa ngẫu nhiên §1.7 | khóa cố định; NumPy 2.5.3 | bằng chính xác | C | calc19 · TST-SPF-05 |
| 9 | Thống kê cửa sổ §1.8 | $n=\Delta_s/\Delta_f\in\mathbb N$ | bằng chính xác | C | calc19 · TST-SPF-06 |
| 10 | Ngữ nghĩa khởi động đen §1.9 | vòng thiết yếu; xung giữ ≥ $L$ bước | bằng chính xác | C (7 tình huống; vòng $L=1,\dots,4$) | calc19c · TST-SPF-01 |
| 11 | Tổng hợp và Jain §1.2 | $D_v>0$; $\varphi\ge0$ không toàn 0 | $5\times10^{-5}$ | C · T | calc19 · TST-SPF-04 |

**Móc kiểm thử của khung** (tài liệu chủ [09] chép lại; ID chỉ được định nghĩa ở đó):

| # | ID | Đầu vào | Kết quả kỳ vọng |
|---|---|---|---|
| 1 | TST-SPF-01 | manifest hợp lệ của 10 gói; 6 manifest sai: gói lạ, vòng thiết yếu không nguồn khởi động, cạnh tới nút lạ, lag = 0 trên cạnh ngược, $B>B_{\max}$, φ ngoài $[0,1]$; bảy tình huống §1.9 | hợp lệ qua; sáu manifest sai trả E-SPF-001, 001, 003, 002, 004, 005; quỹ đạo §1.9 khớp |
| 2 | TST-SPF-02 | đồ thị mặc định §1.6; 5 vectơ âm | 71 cạnh; 16 cạnh trễ; $G_0$ là DAG; chuỗi dài nhất 14; lõi phản hồi 18 module; 5 vectơ âm trả E-SIM-010 kèm SCC hoặc cạnh ngược |
| 3 | TST-SPF-03 | $B=3.6$ kWh, $r=1.2$ kW, $s=0$; $B=3.55$; nguồn 50% trong 8 giờ; 200 000 ca ngẫu nhiên | $T_{\mathrm{aut}}=3.0$ h; cấp 3.6, 3.55 và 8.4 kWh với mọi $\Delta\in\{60,300,900,3600\}$ s (sai số ≤ $10^{-12}$); khớp dạng rẽ nhánh; bảo toàn; đơn điệu |
| 4 | TST-SPF-04 | $D=(5,3,2)$, $\varphi=(0.9,0.5,0)$ | $\Phi=0.6000$; $\varphi^{\min}=0$; $S_{0.95}=0$; $J=0.6164$ (sai số $5\times10^{-5}$); ví dụ bệnh viện $\varphi_H=0.7$ |
| 5 | TST-SPF-05 | khóa $(20261026,\text{VUL},\text{asset},17,j)$ | $j=0,2,4$ trùng giữa hai run; năm giá trị khớp vectơ vàng; luồng tuần tự không khớp |
| 6 | TST-SPF-06 | chuỗi 15 bước của §1.8 | mẫu cuối 1.0000; trung bình 0.5333; nhỏ nhất 0; $\tau_{\mathrm{out}}=420$ s; máy phát khởi động 600 s không khởi động |

**Mục còn mở (U) của §1.** (1) Trọng số PART mặc định và loại đệm của §1.6; (2) thời gian cầm cự mặc định (1, 3, 12, 8 giờ) — thay bằng dữ liệu tài sản; (3) ngưỡng dải EVT-SPF-01 và tham số thang suy giảm; (4) nhịp ngành của ADR-051 cho tới khi BM-SIM-05; (5) rubric thêm gói (tổng ≥ 7); (6) quy tắc “xung giữ ≥ $L$ bước” được kiểm trên vòng đơn $L=1,\dots,4$ (mọi cạnh trễ) và hai ví dụ có cạnh không trễ, chưa chứng minh cho đồ thị tổng quát (nhiều vòng chung cạnh); (7) dạng đóng của đệm giả định $s$, $r$ hằng từng đoạn trong bước; (8) hệ số $\gamma_e$ (lớp D) và $w_e$ (lớp M) của cạnh — hiệu chuẩn theo từng ngành ở §4–§9.
