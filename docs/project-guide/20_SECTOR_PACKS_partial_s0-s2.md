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

## 2. Gói HAZ — bộ sinh hiểm họa (MOD-HAZ, slot 3.5, nhịp 60 s)

HAZ là **bộ cưỡng bức**: nó biến kịch bản (SCN) và thời tiết nền (WX) thành *cường độ hiểm họa* (IM) tại chân tài sản và thành điều kiện biên cho các module khác. HAZ **không** có nút dịch vụ φ, **không** có vòng phản hồi (module ngoài mọi vòng, §1.6) và **không** dự báo. Mục này đặc tả sáu việc: (1) mô hình sự kiện và đồng hồ (§2.2); (2) số ngẫu nhiên có khóa (§2.3); (3) mưa cực đoan (§2.4); (4) lũ sông Hồng (§2.5); (5) bão (§2.6); (6) các hiểm họa còn lại và dữ liệu, sự kiện, kiểm thử (§2.7–§2.15).

### 2.0 Đọc nhanh và đối chiếu SPT

- **Nhãn.** C = tái tạo bằng script (`calc20`, `calc20b`, `calc20c`); W = đã xác minh trực tuyến (mã EV ở [14]); T = kiến thức sách giáo khoa; U = **chưa xác minh** (VERIFY-BEFORE-USE). Mọi tham số *riêng của Hà Nội* trong §2 là **giữ chỗ (U)** trừ khi bảng ghi W, T hoặc C. Một run dùng ít nhất một tham số U phải ghi “chưa hiệu chuẩn” trong báo cáo (quy tắc nhãn, §0).
- **Bảng tham số.** Các bảng tham số của §2.4–§2.11 đánh số liên tục ở cột `#`; §2.4–§2.6 chiếm #1–#30; §2.7–§2.11 tiếp từ #31 tới #62; §2.13.4 thêm #63–#70; §2.12 tổng hợp thành `DAT-PRM-18` (70 dòng).
- **Không có mã.** Phương trình, giả mã, bảng khai báo; không có mã nguồn.

| # | Mục SPT (§1.10) | Nơi trong §2 |
|---|---|---|
| 1 | Phạm vi và loại trừ | §2.1 |
| 2 | Trạng thái và chủ ghi | §2.1 |
| 3 | Nút dịch vụ và φ | §2.1 (không có: HAZ là cưỡng bức) |
| 4 | Cạnh vào và ra | §2.2 |
| 5 | Phương trình | §2.4–§2.11 |
| 6 | Nhịp và slot | §2.2 |
| 7 | Tham số | §2.4–§2.11, tổng hợp §2.12 |
| 8 | Sự kiện | §2.13 |
| 9 | Bất biến và kiểm thử | §2.15 |
| 10 | Dữ liệu và nguồn gốc | §2.12 |
| 11 | Suy giảm và lỗi | §2.13, §2.14 |
| 12 | Giới hạn hợp lệ và mục U | §2.15 |
| 13 | Lưỡng dụng và quyền xem | §2.14 |
| 14 | Tích hợp | §2.14 |

### 2.1 Phạm vi, danh mục hiểm họa và trạng thái

**Tám nguyên tắc (quy phạm).**

| # | Nguyên tắc | Hệ quả |
|---|---|---|
| 1 | cưỡng bức thuần | HAZ chỉ có hai cạnh vào (6, 7); không đọc trạng thái đô thị; không nằm trong vòng nào |
| 2 | không dự báo | ADR-046: HAZ sinh *cưỡng bức theo kịch bản*; không công bố xác suất xảy ra của một sự kiện tương lai; “chu kỳ lặp” chỉ là nhãn của cường độ đã chọn |
| 3 | vượt miền hiệu chuẩn là STRESS | ADR-047, NB-18: sự kiện vượt miền hiệu chuẩn mang cờ `stress` và đi vào báo cáo STRESS (§10); không bao giờ mang nhãn dự báo |
| 4 | lịch chốt trước | mọi sự kiện được chốt vào bảng sự kiện lúc nạp (`DAT-HAZ-02`), băm SHA-256, ghi vào manifest chạy; phát lại dùng cùng bảng (ADR-042) |
| 5 | ngẫu nhiên có khóa | §1.7: mỗi lần lấy mẫu là hàm thuần của khóa; cấm rejection; lớp thực thể cố định (§2.3) |
| 6 | IM không phải hư hại | HAZ không biết tài sản bền hay yếu; chỉ VUL (§3) đổi IM thành hư hại |
| 7 | đơn vị | SI ([01 §1.4]); ngoại lệ có chuyển đổi: PGA theo g ($g=9.80665$ m/s²), mực nước sông theo m trên mốc trạm (mốc: U), độ sâu mưa theo mm |
| 8 | nhãn tham số | giá trị Hà Nội là giữ chỗ (U); không có giá trị mặc định nào được dùng cho quyết định khi chưa gỡ nhãn U |

**Danh mục hiểm họa.**

| # | Mã | Hiểm họa | IM chính | Đơn vị | Đầu ra (cạnh) | Sinh bởi | Mục |
|---|---|---|---|---|---|---|---|
| 1 | RAIN | mưa cực đoan | độ sâu $D$, thời lượng $d$ (đối tượng mưa) | mm, phút | hàm thuần cho WX (không có cạnh HAZ→WX) | SCN, GEN | §2.4 |
| 2 | RIV | lũ sông Hồng | mực nước $H(t)$ | m | 10 | SCN, GEN | §2.5 |
| 3 | TYP | bão | gió trung bình $V_{10}$, giật $V_g$; mưa bão | m/s; mm/h | 11 (gió); mưa qua WX | SCN, GEN | §2.6 |
| 4 | HEAT | nắng nóng | $T$, $T_w$, chỉ số nhiệt HI, phơi nhiễm $E_h$ | °C, °C·h | 12, 13, 16 | SCN, GEN | §2.7 |
| 5 | EQK | động đất | PGA | g | 11 | SCN, GEN | §2.8 |
| 6 | FIRE | cháy đô thị | $\dot Q(t)$, lớp tăng trưởng | kW | 14, 15 (và 11 cho tòa nhà) | SCN, GEN | §2.9 |
| 7 | HMT | rò rỉ hóa chất | tốc độ nguồn $\dot m_s$ | kg/s | 14, 15 | SCN | §2.9 |
| 8 | FLT | sự cố kỹ thuật, nguyên nhân chung | chỉ báo sự cố $\in\{0,1\}$ | – | 11 | GEN | §2.10 |

SCN = sự kiện tường minh trong kịch bản; GEN = khối sinh ngẫu nhiên có khóa (§2.2.2).

**Điều không mô hình (loại trừ).**

| # | Không mô hình | Lý do | Hướng xử lý |
|---|---|---|---|
| 1 | dự báo hiểm họa (nowcast, dự báo hạn ngắn) | ADR-046, NB-14, NB-18 | nếu có dữ liệu ngoài, nhập qua SCN hoặc WX như dữ liệu |
| 2 | sạt lở, đảo nhiệt đô thị chi tiết | chưa có dữ liệu; là gói ứng viên LND, UHI (§1.10) | mở rộng HAZ theo giao thức §1.10 |
| 3 | lún đất (EV-049: tới 68 mm/năm, ALOS 2007–2011) | hiểm họa chậm, không hợp bước 60 s | tham số tĩnh: cao độ nền hiệu chỉnh ở HYD và độ lún tích lũy của tài sản ở VUL (§3) |
| 4 | hiểm họa có chủ ý (phá hoại vật lý hoặc mạng) | lưỡng dụng: ADR-050, NB-17 | không sinh trong HAZ; phụ thuộc vận hành giữa TEL và các hạ tầng là cạnh lớp M (§1.3) |
| 5 | dịch bệnh | không phải IM vật lý | mầm bệnh nằm ở HLT (§6) |
| 6 | đối lưu cục bộ (giông, lốc, mưa đá) | chưa có dữ liệu và chưa cần ở T2 | có thể thêm như đối tượng mưa–gió ngắn qua giao thức §1.10 |

**Trạng thái và chủ ghi.** Chủ ghi duy nhất của mọi biến dưới đây là MOD-HAZ (INV-04; ADR-015). Đầu vào tĩnh (chỉ đọc): sổ đăng ký tài sản (§3), hình học sông, lưới.

| # | Biến | Kiểu và đơn vị | Chu kỳ ghi | Ghi chú |
|---|---|---|---|---|
| 1 | bảng sự kiện chốt (`DAT-HAZ-02`) | bảng; xem §2.2.1 | một lần lúc nạp | bất biến trong run; băm SHA-256 vào manifest |
| 2 | IM theo tài sản (`DAT-HAZ-03`) | $V_{10}$, $V_g$ (m/s); PGA (g); chỉ báo sự cố (0 hoặc 1); $T$ (°C) | mỗi 60 s | thưa: chỉ tài sản chịu tác động có bản ghi |
| 3 | mực nước sông $H$ | m (mốc trạm) | mỗi 60 s | điều kiện biên cho HYD (cạnh 10) |
| 4 | đối tượng bão đang hoạt động (`DAT-HAZ-04`) | tâm, $V_0$, $R_m$, $B$ | mỗi 60 s | hàm thuần của tham số và $t$ |
| 5 | chuỗi nhiệt: $T_{\mathrm{haz}}$, $T_w$, HI, $E_h$ | °C, °C, °C, °C·h | mỗi 60 s | $E_h$ là tích phân cộng dồn |
| 6 | danh sách sự cố đang mở | bảng (cháy, hóa chất) | khi có sự cố mới và mỗi 60 s | cạnh 14, 15 |
| 7 | bộ tích lũy cửa sổ | max, tổng, đếm | mỗi 60 s | cho bộ đọc nhịp chậm (§2.2.5) |

### 2.2 Mô hình sự kiện, đồng hồ và cạnh

#### 2.2.1 Bản ghi sự kiện (`DAT-HAZ-02`)

| # | Trường | Kiểu | Ý nghĩa | Kiểm khi nạp |
|---|---|---|---|---|
| 1 | event_id | số nguyên ≥ 0 | thứ tự trong loại, tính từ 0; với sự kiện GEN đây cũng là chỉ số $j$ của khóa RNG | duy nhất theo (type, event_id) |
| 2 | type | enum RAIN, RIV, TYP, HEAT, EQK, FIRE, HMT, FLT | loại hiểm họa | loại lạ ⇒ E-HAZ-002 |
| 3 | source | enum SCN, GEN | nguồn | — |
| 4 | t_start_s | số thực ≥ 0 | thời điểm bắt đầu (giây kể từ đầu run) | trong khoảng chạy, nếu không E-HAZ-002 |
| 5 | duration_s | số thực > 0 | thời lượng hoạt động | — |
| 6 | params | cấu trúc theo loại | tham số của loại (bảng §2.4–§2.10) | ngoài miền hợp lệ ⇒ E-HAZ-001 |
| 7 | t_eq_yr | số thực ≥ 1 hoặc null | chu kỳ lặp tương đương: **nhãn** của cường độ, không phải dự báo | — |
| 8 | stress | boolean | vượt miền hiệu chuẩn (ADR-047) | bắt buộc true nếu t_eq_yr > $T_{\mathrm{cal,max}}$ (E-HAZ-002) |
| 9 | key | (lớp, id, j) hoặc null | khóa RNG đã dùng (null với sự kiện SCN) | khớp bảng §2.3 (E-HAZ-004) |
| 10 | provenance | chuỗi | nguồn tham số và nhãn C, W, T, U | không rỗng |

#### 2.2.2 Hai nguồn sự kiện và lịch chốt

- **SCN (tường minh).** Kịch bản nêu loại, thời điểm, thời lượng và tham số (cạnh 6). Không dùng số ngẫu nhiên.
- **GEN (khối sinh).** Kịch bản nêu loại, số năm mô phỏng $Y$, tốc độ hoặc quy tắc năm, và phân bố tham số (§2.4–§2.10). HAZ rút **toàn bộ** lịch lúc nạp bằng số ngẫu nhiên có khóa (§2.3) rồi ghi vào bảng sự kiện; trong run HAZ chỉ *đọc* bảng. Vì mỗi lần rút là hàm thuần của khóa, lịch không phụ thuộc thứ tự thực hiện, nhịp hay số bước.
- **Quy tắc năm.** RAIN và HEAT là cực trị theo năm: mỗi năm mô phỏng đúng một sự kiện (chỉ số $j=$ thứ tự năm), thời điểm trong năm rút từ phân bố mùa (tam giác, §2.4). TYP, EQK, FIRE là quá trình Poisson: khoảng cách giữa hai sự kiện liên tiếp là mũ, rút bằng nghịch đảo hàm phân phối; tốc độ theo mùa (nếu dùng) làm bằng đổi thời gian $t=\Lambda^{-1}(\Lambda(t_{\mathrm{trước}})-\ln(1-u))$ với $\Lambda$ tuyến tính từng khúc, **không** dùng loại bỏ.
- **Chèn giữa run.** API-HAZ-03 (ROLE-PLANNER trở lên) chỉ chèn được sự kiện có `t_start_s` ≥ thời điểm bước kế tiếp; sự kiện chèn được ghi vào nhật ký sự kiện để phát lại (ADR-042).
- **Hai kịch bản chỉ khác một tham số dùng chung số ngẫu nhiên (CRN, §1.7):** cùng khóa nên các sự kiện còn lại giữ nguyên.

#### 2.2.3 Cạnh vào và ra

HAZ có 2 cạnh vào và 7 cạnh ra trong đồ thị mặc định 𝒢_def (§1.6). Mọi cạnh là lớp F (cưỡng bức), lag = 0: slot(HAZ) = 3.5 nhỏ hơn slot của mọi module nhận và lớn hơn slot của SCN (2) và WX (3) (INV-20).

| # | Cạnh | Từ → đến | Loại | Tải trọng (đơn vị) | Ánh xạ không gian |
|---|---|---|---|---|---|
| 1 | 6 | SCN → HAZ | L | đối tượng sự kiện: loại, thời điểm, tham số tường minh hoặc khối sinh | toàn đô thị; tọa độ theo hệ chiếu của [08] |
| 2 | 7 | WX → HAZ | P | mưa $R$ (mm/h), nhiệt độ $T$ (°C), độ ẩm tương đối RH (%), gió nền $V_{bg}$ (m/s) | theo ô WX → điểm tham chiếu tài sản |
| 3 | 10 | HAZ → HYD | P | mực nước sông $H(t)$ (m, mốc trạm) | các ô biên sông của HYD |
| 4 | 11 | HAZ → VUL | G | IM tại chân tài sản: $V_{10}$, $V_g$, PGA, chỉ báo sự cố | mỗi tài sản một điểm tham chiếu (tâm chân) |
| 5 | 12 | HAZ → PWR | P | $T$ và hệ số nhu cầu làm mát $m_P$ (§2.7) | theo vùng cấp điện |
| 6 | 13 | HAZ → WTR | P | hệ số nhu cầu nước $m_W$ (§2.7) | theo vùng đo DMA |
| 7 | 14 | HAZ → EMG | L | danh sách sự cố: id, loại, vị trí, thời điểm, lớp tăng trưởng, mức độ | điểm |
| 8 | 15 | HAZ → AIR | P | nguồn khói và hóa chất: vị trí, tốc độ nguồn (kg/s), loại chất | điểm |
| 9 | 16 | HAZ → HLT | P | phơi nhiễm nhiệt $E_h$ (°C·h), nhiệt độ trung bình vùng | theo vùng dịch vụ y tế |

*Mở rộng tải trọng cạnh 7:* ghi chú gốc của cạnh 7 là “mưa, nhiệt độ, gió nền”; HAZ cần thêm RH để tính $T_w$ và HI. Đây là **mở rộng tải trọng**, không thêm cạnh. Nếu WX không cung cấp RH, SCN cấp chuỗi RH ở cạnh 6; nếu cả hai thiếu thì $T_w$ và HI ở bậc L3 (§1.12; $T$ vẫn dùng được).

*Không có cạnh HAZ→WX.* Mưa của đối tượng mưa (§2.4) và mưa bão (§2.6) được tính bằng **hàm thuần** trong thư viện HAZ mà WX gọi; hàm chỉ đọc tham số bất biến của bảng sự kiện nên không cần cạnh và không tạo vòng.

```text
 SCN(2) ──6──┐
             ├─► HAZ(3.5) ──10──► HYD(4)      mực nước sông (biên)
 WX(3)  ──7──┘     │  ├────11──► VUL(4.5)     IM tại tài sản: gió, PGA, sự cố
                   │  ├────12──► PWR(5)       nắng nóng: nhu cầu
                   │  ├────13──► WTR(5.3)     nắng nóng: nhu cầu nước
                   │  ├────14──► EMG(12.5)    danh sách sự cố
                   │  ├────15──► AIR(13)      nguồn khói và hóa chất
                   │  └────16──► HLT(14.3)    phơi nhiễm nhiệt
   (WX gọi hàm thuần rain_profile, typhoon_rain của thư viện HAZ: không có cạnh)
```

#### 2.2.4 Bước cập nhật (quy phạm)

```text
HAZ_STEP(k):                               # slot 3.5, mỗi Δτ_sync = 60 s, t = t_k
  1  ĐỌC  WX_k (cạnh 7): R_bg, T_bg, RH_bg, V_bg        # lag 0; thiếu ⇒ thang §1.12
  2  ĐỌC  sự kiện chèn mới (cạnh 6, API-HAZ-03), nếu có   # chỉ hiệu lực từ bước k+1
  3  ACT ← { e trong DAT-HAZ-02 : t_start(e) ≤ t < t_start(e) + duration(e) }
  4  VỚI mỗi loại τ trong {RIV, TYP, HEAT, EQK, FIRE, HMT, FLT}:
        tính IM_τ(t) bằng hàm thuần của (params(e), t, WX_k)     # §2.5–§2.10
  5  H ← H_river(t)                             → cạnh 10; EVT-HAZ-02 khi vượt BĐ
  6  VỚI mỗi tài sản a trong sổ đăng ký:
        V10_a ← max(V_bg,a ; f_s · V_typ,a);  Vg_a ← G · V10_a
        PGA_a ← max_e PGA_a,e;  FLT_a ← OR_e FLT_a,e
  7  (T_haz, Tw, HI, E_h) ← chuỗi nhiệt (§2.7)    → cạnh 12, 13, 16
  8  INC ← sự cố mới sinh trong bước              → cạnh 14, 15
  9  KIỂM  mọi IM hữu hạn và ≥ 0                  # sai ⇒ E-HAZ-003, dừng bước
 10  GHI (commit) cùng thống kê cửa sổ (§2.2.5); phát EVT-HAZ-01 khi một sự kiện đổi pha
```

Quy ước tổng hợp tại tài sản (bước 6): các IM **khác loại không cộng với nhau**; cùng loại thì lấy cực đại (gió, PGA) hoặc phép OR (sự cố). Gió nền và gió bão lấy max, không cộng, để không đếm hai lần cùng một hệ thống thời tiết (quy ước thiết kế, U).

**Độ phức tạp (T).** Mỗi bước tốn $O(N_a\,N_{\mathrm{act}})$ phép tính hàm thuần; với $N_a=10^5$ tài sản và $N_{\mathrm{act}}\le 10$ sự kiện đang hoạt động là $10^6$ phép mỗi 60 s, vector hóa NumPy; chỉ tài sản nằm trong vùng ảnh hưởng của sự kiện mới có bản ghi IM.

#### 2.2.5 Thống kê cửa sổ cho bộ đọc nhịp chậm

Bổ sung hai loại đại lượng vào bảng §1.8 (loại **đỉnh** và loại **liều**): hư hại phụ thuộc đỉnh nên trung bình sẽ che đỉnh; phơi nhiễm là tích phân nên không được thay bằng trung bình.

| # | Đại lượng | Bộ đọc nhịp chậm | Thống kê trong cửa sổ | Lý do |
|---|---|---|---|---|
| 1 | $V_{10}$, $V_g$, PGA, $H$ (loại đỉnh) | bất kỳ bộ đọc chậm hơn 60 s | giá trị cực đại và thời điểm của cực đại | hư hại phụ thuộc đỉnh |
| 2 | $T$ làm đầu vào của $m_P$, $m_W$ (loại dòng) | WTR (300 s) | trung bình theo thời gian | nhu cầu là dòng |
| 3 | $E_h$ (loại liều) | HLT (900 s) | **tổng** tích phân trong cửa sổ | liều phơi nhiễm cộng dồn |
| 4 | danh sách sự cố | EMG (300 s) | mọi sự cố phát sinh trong cửa sổ, kèm thời điểm | không mất sự cố ngắn |
| 5 | $H(t)$ cho bước con của HYD | HYD (bước thích nghi ≤ 60 s) | HYD gọi hàm thuần $H(t)$ từ tham số mẫu (`DAT-HAZ-05`) | tránh nội suy |

#### 2.2.6 Quy ước không gian

1. Khoảng cách tính trong hệ tọa độ **chiếu** của dự án ([08]), đơn vị mét; không tính khoảng cách bằng độ.
2. Mỗi tài sản có một điểm tham chiếu (tâm chân); IM là giá trị tại điểm đó; không nội suy giữa tài sản.
3. Đối tượng bão, nguồn cháy và nguồn hóa chất có tọa độ trong cùng hệ.
4. Sự kiện tác động theo vùng (mưa, nhiệt) áp dụng cho mọi tài sản trong vùng; vùng nằm trong kịch bản.

### 2.3 Số ngẫu nhiên có khóa của HAZ

**Quy tắc.** Theo §1.7: khóa $=(\text{seed},\ \text{module}=\texttt{HAZ},\ \text{lớp thực thể},\ \text{id},\ j)$, $u$ là số thực đầu tiên của Philox nạp từ SeedSequence; biến đổi bằng nghịch đảo hàm phân phối (một $u$ cho một giá trị). Quy ước riêng của HAZ:

1. Biến vô hướng của sự kiện thứ $e$ dùng $(\text{id},j)=(0,e)$; biến theo tài sản $a$ dùng $(a,e)$; biến theo nhóm hoặc linh kiện dùng $(g,r)$ với $r$ là thứ tự lần hỏng (renewal); cặp copula dùng $(p,e)$.
2. **Kẹp** $u\in[2^{-53},\,1-2^{-53}]$ trước mọi nghịch đảo (tránh $\ln 0$).
3. Mỗi biến một lớp thực thể riêng (bảng dưới): hai biến độc lập không bao giờ dùng chung khóa.
4. Lúc nạp, HAZ tự kiểm 4 byte băm của mọi lớp trong bảng là **phân biệt đôi một** (tránh trùng băm 32 bit); trùng ⇒ E-HAZ-004. Với 29 lớp và 49 tên module của hệ thống, kiểm chứng (C) cho thấy không có trùng.

| # | Lớp thực thể | Biến | Biến đổi nghịch đảo | (id, j) | Mục |
|---|---|---|---|---|---|
| 1 | haz.rain.arrival | thời điểm cực trị mưa trong năm | tam giác ngược | (0, e) | §2.4 |
| 2 | haz.rain.u | phân vị cực trị năm của mưa | GEV ngược | (0, e) | §2.4 |
| 3 | haz.riv.crest | phân vị đỉnh lũ năm | GEV ngược (Gumbel khi ξ = 0) | (0, e) | §2.5 |
| 4 | haz.riv.timing | độ trễ đỉnh sông sau đỉnh mưa | đều | (0, e) | §2.5 |
| 5 | haz.typh.arrival | khoảng cách giữa hai bão | mũ ngược | (0, e) | §2.6 |
| 6 | haz.typh.dp | độ sâu áp tâm | lognormal cắt cụt ngược | (0, e) | §2.6 |
| 7 | haz.typh.rm | bán kính gió cực đại | lognormal cắt cụt ngược | (0, e) | §2.6 |
| 8 | haz.typh.b | hệ số dạng Holland | đều | (0, e) | §2.6 |
| 9 | haz.typh.head | hướng di chuyển | đều | (0, e) | §2.6 |
| 10 | haz.typh.speed | tốc độ tịnh tiến | đều | (0, e) | §2.6 |
| 11 | haz.typh.off | độ lệch tới gần nhất | đều | (0, e) | §2.6 |
| 12 | haz.heat.arrival | thời điểm đợt nóng trong năm | tam giác ngược | (0, e) | §2.7 |
| 13 | haz.heat.amp | biên độ nhiệt | đều | (0, e) | §2.7 |
| 14 | haz.heat.dur | thời lượng bình nguyên | đều | (0, e) | §2.7 |
| 15 | haz.eq.arrival | khoảng cách giữa hai trận | mũ ngược | (0, e) | §2.8 |
| 16 | haz.eq.mag | độ lớn (chế độ GMPE) | Gutenberg–Richter cắt cụt ngược | (0, e) | §2.8 |
| 17 | haz.eq.locx | tọa độ x chấn tâm | đều trong vùng nguồn | (0, e) | §2.8 |
| 18 | haz.eq.locy | tọa độ y chấn tâm | đều trong vùng nguồn | (0, e) | §2.8 |
| 19 | haz.eq.inter | phần dư liên sự kiện | chuẩn ngược | (0, e) | §2.8 |
| 20 | haz.eq.intra | phần dư nội sự kiện | chuẩn ngược | (a, e) | §2.8 |
| 21 | haz.fire.arrival | khoảng cách giữa hai vụ cháy | mũ ngược | (0, e) | §2.9 |
| 22 | haz.fire.site | tòa nhà bắt lửa | phân loại theo trọng số | (0, e) | §2.9 |
| 23 | haz.fire.cls | lớp tăng trưởng | phân loại theo trọng số | (0, e) | §2.9 |
| 24 | haz.ccf.c | thời gian tới sự cố nguyên nhân chung | mũ ngược | (g, r) | §2.10 |
| 25 | haz.ccf.i | thời gian tới sự cố riêng | mũ ngược | (c, r) | §2.10 |
| 26 | haz.cop.u0 | góc Φ của bộ lấy mẫu copula | Φ = π·u | (p, e) | §2.11 |
| 27 | haz.cop.u1 | biến W của bộ lấy mẫu copula | mũ ngược | (p, e) | §2.11 |
| 28 | haz.cop.u2 | biến E₁ của bộ lấy mẫu copula | mũ ngược | (p, e) | §2.11 |
| 29 | haz.cop.u3 | biến E₂ của bộ lấy mẫu copula | mũ ngược | (p, e) | §2.11 |

**Vectơ vàng của HAZ (C, NumPy 2.5.3, seed 20261026, module HAZ).** Đổi phiên bản NumPy ⇒ chạy lại TST-HAZ-06 và TST-SPF-05.

| # | Lớp, id | j = 0 | j = 1 | j = 2 | j = 3 | j = 4 |
|---|---|---|---|---|---|---|
| 1 | haz.typh.arrival, id 0 | 0.9674049036382405 | 0.1357639228251749 | 0.3264637591959276 | 0.36526432038585765 | 0.5374496905083253 |
| 2 | haz.eq.mag, id 0 | 0.4332933371027847 | 0.022352186811670727 | 0.7703429446356477 | — | — |
| 3 | haz.eq.intra, id 17 | 0.560087490075981 | 0.46015172624682654 | 0.8905464930069543 | — | — |

**Ví dụ chuỗi xử lý của bão (C; mọi tham số phân bố là U, bảng §2.6).** $\lambda_{\mathrm{typ}}=0.4$/năm; $\Delta p$ lognormal cắt cụt (trung vị 30 hPa, $s=0.35$, $[10,90]$); $R_m$ lognormal cắt cụt (40 km, 0.30, $[15,100]$); $B=1+1.5u$; $V_{\max,0}=\sqrt{B\,\Delta p/(\rho_a e)}$.

| # | e | khoảng cách tới bão này (năm) | $\Delta p$ (hPa) | $R_m$ (km) | $B$ | $V_{\max,0}$ (m/s) | hướng (độ) | tốc độ (km/h) | độ lệch (km) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 8.559 | 26.92 | 34.6 | 2.118 | 42.71 | 283.5 | 23.2 | −37.5 |
| 2 | 1 | 0.365 | 34.49 | 26.8 | 2.180 | 49.04 | 309.2 | 37.9 | 141.8 |
| 3 | 2 | 0.988 | 40.84 | 48.2 | 2.290 | 54.70 | 276.7 | 18.2 | −125.0 |

Lấy mẫu truncated lognormal: $u'=F(a)+u\,[F(b)-F(a)]$ với $F$ là CDF lognormal chưa cắt; $x=\exp\{\ln x_{50}+s\,\Phi^{-1}(u')\}$.

**Kiểm chứng luồng khóa (C).** 20 000 giá trị của $(\texttt{haz.eq.arrival},0,j)$: trung bình 0.50204; thống kê KS 0.00509 (p = 0.676); khoảng cách trung bình giữa hai trận $=477.8$ năm so với $1/\lambda=474.6$ năm (tỉ số 1.0069; sai số chuẩn 0.0071).

### 2.4 Mưa cực đoan (RAIN)

**Vai trò.** RAIN không phải IM của tài sản: HAZ giữ *đối tượng mưa* $(t_{\mathrm{start}},d,D,r_{\mathrm{peak}})$ và cung cấp hàm thuần `rain_profile(t)` cho WX; WX cộng vào mưa nền và đưa vào HYD ([02 §7.2]: đường IDF, khối xen kẽ, nội suy IDW). $D$ là độ sâu tổng (mm) trong thời lượng $d$ (phút); $r_{\mathrm{peak}}\in[0,1]$ là vị trí khối đỉnh của khối xen kẽ.

**Phân bố cực trị tổng quát (GEV, T).** Cực trị năm của mưa 24 h $X$ có

$$F(x)=\exp\Bigl\{-\Bigl[1+\xi\,\tfrac{x-\mu}{\sigma}\Bigr]^{-1/\xi}\Bigr\},\qquad 1+\xi\,\tfrac{x-\mu}{\sigma}>0,$$

mức lặp $T$ năm và lấy mẫu nghịch đảo ($u$ là xác suất không vượt):

$$x_T=\mu+\frac{\sigma}{\xi}\Bigl[\bigl(-\ln(1-1/T)\bigr)^{-\xi}-1\Bigr],\qquad x(u)=\mu+\frac{\sigma}{\xi}\Bigl[(-\ln u)^{-\xi}-1\Bigr],$$

với $\xi\to0$ (Gumbel): $x_T=\mu-\sigma\ln(-\ln(1-1/T))$. Chu kỳ lặp tương đương của một độ sâu $x$: $T_{\mathrm{eq}}(x)=1/(1-F(x))$.

**Ước lượng bằng L-moment (Hosking 1990, T).** Với mẫu sắp xếp $x_{(1)}\le\dots\le x_{(n)}$:
$b_0=\bar x$, $b_1=\frac1n\sum_i\frac{i-1}{n-1}x_{(i)}$, $b_2=\frac1n\sum_i\frac{(i-1)(i-2)}{(n-1)(n-2)}x_{(i)}$; $\lambda_1=b_0$, $\lambda_2=2b_1-b_0$, $\lambda_3=6b_2-6b_1+b_0$, $\tau_3=\lambda_3/\lambda_2$. Giải $k$ từ $\dfrac{2(1-3^{-k})}{1-2^{-k}}-3=\tau_3$ trên $[-0.9,0.9]$ (chia đôi); khi đó

$$\hat\xi=-k,\qquad \hat\sigma=\frac{\lambda_2\,k}{(1-2^{-k})\,\Gamma(1+k)},\qquad \hat\mu=\lambda_1-\hat\sigma\,\frac{1-\Gamma(1+k)}{k}.$$

Nếu hàm không đổi dấu trên khoảng (không có nghiệm) thì **lùi về Gumbel**: $\hat\sigma=\lambda_2/\ln 2$, $\hat\mu=\lambda_1-\gamma_E\hat\sigma$ với $\gamma_E=0.5772156649$ (T). Cần $n\ge30$ cực trị năm.

**Mức lặp của mẫu minh họa (C, `calc20`).** $(\mu,\sigma,\xi)=(100\ \text{mm},30\ \text{mm},0.10)$ — **minh họa, không phải số liệu Hà Nội**:

| # | $T$ (năm) | 2 | 5 | 10 | 25 | 50 | 100 | 200 | 500 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | $x_T$ (mm) | 111.2 | 148.5 | 175.7 | 213.1 | 243.2 | 275.2 | 309.5 | 358.4 |
| 2 | $z(T)=x_T/x_{10}$ | 0.633 | 0.845 | 1.000 | 1.213 | 1.384 | 1.566 | 1.761 | 2.040 |

Định danh $F(x_{100})=0.99$ đúng tới $10^{-12}$ (TST-HAZ-01).

**Chu kỳ lặp tương đương của bội số mức 10 năm (C).**

| # | độ sâu so với $x_{10}$ | độ sâu (mm) | $T_{\mathrm{eq}}$ (năm) |
|---|---|---|---|
| 1 | 1.2 × | 210.9 | 23.7 |
| 2 | 1.5 × | 263.6 | 78.1 |
| 3 | 1.7 × | 298.7 | 161.7 |
| 4 | 2.0 × | 351.4 | 440.7 |

**Neo Hà Nội (độ nhạy, không phải ước lượng).** Quy hoạch thoát nước năm 2012 dùng mưa thiết kế ≈ 310 mm/2 ngày, chu kỳ lặp 10 năm (EV-042, nhãn S: phát biểu của đại biểu, không phải văn bản quy hoạch). Trận ngày 30-9-2025: ≈ 527 mm tại Ô Chợ Dừa, 407 mm tại Hai Bà Trưng (EV-041, W1). Tỉ số $527/310=1.70$ (C). Với đường tăng trưởng minh họa ở trên, mức $1.7\,x_{10}$ ứng $T_{\mathrm{eq}}\approx162$ năm. Ba hạn chế khiến đây **không** phải ước lượng chu kỳ lặp của trận 30-9-2025: (i) 527 mm rơi trong gần một ngày, còn 310 mm là mưa 2 ngày; (ii) so sánh số đo điểm với mưa thiết kế; (iii) hình dạng đường tăng trưởng là giả định (U). Trận 2008 (EV-040) có mô tả “mạnh nhất 24 năm” nhưng không có số mm trong nguồn đã đọc ⇒ lượng mưa 2008 là U.

**Bất định của mức lặp: quy tắc bắt buộc.** Mức 100 năm ước lượng từ mẫu hữu hạn rất bất định. Mô phỏng (C, `calc20b`): với GEV minh họa ($x_{100}=275.2$ mm), R = 3000 mẫu độc lập mỗi cỡ $n$, ước lượng L-moment:

| # | $n$ | q2.5 (mm) | trung vị (mm) | q97.5 (mm) | độ rộng tương đối $(q_{97.5}-q_{2.5})/x_{100}$ | lệch trung vị |
|---|---|---|---|---|---|---|
| 1 | 30 | 184.2 | 265.5 | 431.2 | 0.90 | −3.5 % |
| 2 | 60 | 205.1 | 270.2 | 372.9 | 0.61 | −1.8 % |
| 3 | 120 | 222.2 | 272.4 | 345.1 | 0.45 | −1.0 % |
| 4 | 240 | 235.8 | 274.5 | 325.6 | 0.33 | −0.3 % |
| 5 | 1000 | 255.2 | 275.1 | 297.8 | 0.15 | 0.0 % |

Một mẫu $n=60$ đơn lẻ có thể lệch lớn: ở một mẫu, L-moment cho $x_{100}=338.6$ mm và cực đại hợp lý cho 347.6 mm (thật: 275.2); bootstrap 2000 lần trên một mẫu $n=60$ khác cho khoảng 95 % $[217,\ 479]$ mm quanh điểm 346 mm (độ rộng 0.76). Quy tắc: **HAZ không công bố một con số mức lặp trơ trọi.** Bảng mức lặp (`DAT-HAZ-06`) lưu $\hat x_T^{(q)}$ với $q\in\{0.025,0.5,0.975\}$; kịch bản chọn $q$ (mặc định 0.5); báo cáo STRESS (§10) chạy thêm $q=0.975$.

**Từ 24 h sang thời lượng khác.** Hình dạng đường IDF của [02 §7.2], $i(d)=a/(d+b)^c$ ($d$ phút), cho tỉ số độ sâu $D(d)/D(1440)=\dfrac{d/(d+b)^c}{1440/(1440+b)^c}$ (hằng số $a$ triệt tiêu). Với $b=15$, $c=0.75$ (minh họa của [02 §7.2], không phải số liệu Hà Nội; C):

| # | $d$ (phút) | 10 | 30 | 60 | 180 | 360 | 720 | 1440 |
|---|---|---|---|---|---|---|---|---|
| 1 | $D(d)/D(1440)$ | 0.146 | 0.282 | 0.385 | 0.564 | 0.691 | 0.834 | 1.000 |

Dạng $q=A(1+C\lg P)/(t+b)^n$ của TCVN 7957:2008 chỉ được *nhớ lại*, chưa kiểm (EV-059: trang đã đọc không nêu công thức hay hệ số Hà Nội) ⇒ **U**; dự án dùng dạng của [02 §7.2] cho tới khi có hệ số đã xác minh.

**Ba chế độ chọn độ sâu.** (i) tường minh: kịch bản cho $(D,d)$; (ii) theo mức lặp: kịch bản cho $(T,q,d)$ ⇒ $D(d)=\hat x_T^{(q)}\cdot D(d)/D(1440)$; (iii) GEN: $u$ khóa (`haz.rain.u`) ⇒ $D(1440)=x(u)$, thời điểm trong năm từ tam giác ngược (bảng tham số).

**Quy tắc STRESS.** `stress` = true nếu $T_{\mathrm{eq}}>T_{\mathrm{cal,max}}$ hoặc tham số ngoài miền hiệu chuẩn. Mặc định $T_{\mathrm{cal,max}}=2N_{\mathrm{rec}}$ (U; 120 năm với $N_{\mathrm{rec}}=60$).

**Lấy mẫu tam giác ngược (T).** Với $[a,c,b]$: $F_c=(c-a)/(b-a)$; $x=a+\sqrt{u\,(b-a)(c-a)}$ nếu $u<F_c$, ngược lại $x=b-\sqrt{(1-u)(b-a)(b-c)}$.

**Vectơ vàng RAIN (C).** Seed 20261026, module HAZ, tham số bảng dưới:

| # | e | $u$ (mưa) | $D$ (mm) | $T_{\mathrm{eq}}$ (năm) | $u$ (ngày) | ngày trong năm |
|---|---|---|---|---|---|---|
| 1 | 0 | 0.840911 | 157.48 | 6.29 | 0.741684 | 235.3 |
| 2 | 1 | 0.891356 | 172.43 | 9.20 | 0.145866 | 168.6 |
| 3 | 2 | 0.647448 | 126.06 | 2.84 | 0.543506 | 214.0 |

**Tham số RAIN (đóng góp vào `DAT-PRM-18`).**

| # | Ký hiệu | Ý nghĩa | Mặc định | Đơn vị | Nhãn |
|---|---|---|---|---|---|
| 1 | $\mu_{24}$ | vị trí GEV, cực trị năm 24 h | 100 | mm | U (minh họa) |
| 2 | $\sigma_{24}$ | thang GEV | 30 | mm | U (minh họa) |
| 3 | $\xi$ | dạng GEV | 0.10 | – | U (minh họa) |
| 4 | $N_{\mathrm{rec}}$ | số năm số liệu của mẫu hiệu chuẩn | 60 | năm | U |
| 5 | $T_{\mathrm{cal,max}}$ | giới hạn chu kỳ lặp của miền hiệu chuẩn | $2N_{\mathrm{rec}}$ | năm | U |
| 6 | $(d_a,d_c,d_b)$ | tam giác mùa của ngày cực trị (đầu, đỉnh, cuối) | (120, 210, 300) | ngày trong năm | U |
| 7 | $q$ | phân vị bất định được công bố | (0.025, 0.5, 0.975) | – | U |
| 8 | $(b,c)$ | hình dạng IDF của [02 §7.2] | (15, 0.75) | (phút, –) | U (minh họa của [02]) |
| 9 | $B_{\mathrm{boot}}$ | số mẫu bootstrap | 2000 | – | U |

### 2.5 Lũ sông Hồng (RIV)

**Neo đã xác minh.** Mức báo động tại Hà Nội (trạm Long Biên): BĐ1 = 9.5 m, BĐ2 = 10.5 m, BĐ3 = 11.5 m (EV-036, W2). Bão Yagi: 10.76 m lúc 06:00 ngày 11-9-2024; đỉnh 11.3 m ngày 11-9, được mô tả là “cao nhất 20 năm” (EV-037, W2; một số đọc đơn lẻ). Mốc cao độ của trạm và cao trình thiết kế đê **chưa xác minh** (U).

**Mẫu đường mực nước (T).** Mẫu hình Gamma chuẩn hóa một đỉnh:

$$H(t)=H_b+(H_p-H_b)\,s(t),\qquad s(t)=\Bigl(\frac{t}{t_p}\Bigr)^{\beta}\exp\Bigl[\beta\Bigl(1-\frac{t}{t_p}\Bigr)\Bigr],\quad t\ge0,$$

với $s(t_p)=1$, tăng ngặt trên $[0,t_p]$ và giảm ngặt sau đó. $H_b$ là mực nền, $H_p$ là đỉnh, $t_p$ là thời gian dâng. Với kịch bản, $t=0$ là thời điểm mực nước rời mực nền; `t_start_s` của sự kiện RIV là thời điểm đó.

**Nghiệm đóng cho thời gian vượt mức báo động.** Với mức $L\in(H_b,H_p)$ đặt $\sigma_L=(L-H_b)/(H_p-H_b)\in(0,1)$ và $y=\sigma_L^{1/\beta}/e$. Phương trình $s(x\,t_p)=\sigma_L$ tương đương $x\,e^{-x}=y$, nên hai nghiệm là

$$x_1=-W_0(-y),\qquad x_2=-W_{-1}(-y),\qquad t_1=x_1t_p,\ t_2=x_2t_p,\qquad \Delta_L=t_p\,(x_2-x_1),$$

với $W_0$ và $W_{-1}$ là hai nhánh thực của hàm Lambert (T). Thời gian dẫn từ khi vượt BĐ1 tới đỉnh là $t_p(1-x_1)$. **Lưu ý cài đặt:** do sai số làm tròn, $y$ có thể vượt $1/e$ một chút khi $\sigma_L\to1$; phải kẹp $y\le1/e$ (xem lỗi E-HAZ-001: yêu cầu $H_p>L$ nghiêm ngặt). Kiểm chứng (C, `calc20c`): nghiệm đóng so với dò nghiệm chia đôi sai khác tối đa $2.0\times10^{-13}$ giờ trên tám cặp (đỉnh, mức).

**Thời gian vượt các mức báo động (C; $H_b=8.0$ m, $t_p=36$ h, $\beta=3$: U).**

| # | đỉnh $H_p$ (m) | lớp cao nhất | giờ trên BĐ1 | giờ trên BĐ2 | giờ trên BĐ3 | dẫn BĐ1 → đỉnh (giờ) |
|---|---|---|---|---|---|---|
| 1 | 11.3 | BĐ2 | 53.0 | 31.1 | 0 | 20.2 |
| 2 | 12.0 | BĐ3 | 59.3 | 40.7 | 21.5 | 21.9 |
| 3 | 12.8 | BĐ3 | 64.8 | 48.1 | 33.2 | 23.2 |

Dòng 1 phù hợp về chất với EV-037: đỉnh 11.3 m dưới BĐ3 = 11.5 m. Lớp báo động là **nhãn** cho EMG và STR; vật lý chỉ dùng $H(t)$.

**Giao diện với HYD (cạnh 10).** $H(t)$ là điều kiện biên Dirichlet tại các ô biên sông. Thông lượng qua biên do HYD tính; trong cân bằng khối lượng INV-15 ([02 §13.8]) thông lượng này là số hạng **ngoại sinh** (HAZ không sở hữu nước). Khi $H$ cao hơn mực nước trong cống xả có van một chiều, cống đóng (HYD quyết định). Vỡ đê là *hư hại* nên do VUL (§3) quyết định từ $H$; HAZ chỉ cung cấp $H$. (EV-038 ghi nhận đê ở 11 quận, huyện có nguy cơ cao khi bão Yagi: nhãn S/W1, dùng làm bối cảnh.)

**Sinh GEN.** $H_p$ lấy từ Gumbel ngược (khóa `haz.riv.crest`); độ trễ đỉnh sông sau đỉnh mưa tính theo giờ: $\Delta=\Delta_{\min}+(\Delta_{\max}-\Delta_{\min})u$ (khóa `haz.riv.timing`). Tham số giữ chỗ của Gumbel được chọn để mức 20 năm $\approx 11.3$ m (neo thô theo EV-037; C):

| # | $T$ (năm) | 2 | 5 | 10 | 20 | 50 | 100 |
|---|---|---|---|---|---|---|---|
| 1 | $x_T$ (m) | 9.74 | 10.42 | 10.87 | 11.30 | 11.86 | 12.28 |

Hệ quả của giữ chỗ (C): chu kỳ lặp của BĐ1, BĐ2, BĐ3 lần lượt $1.55$, $5.64$, $27.62$ năm. Đây là hệ quả số học của tham số giữ chỗ, **không** phải thống kê Hà Nội. Hiệu chỉnh thật cần chuỗi cực trị năm tại trạm (≥ 30 năm) và ghi rõ mốc cao độ.

**Vectơ vàng RIV (C).** Seed 20261026:

| # | e | $u$ (đỉnh) | $H_p$ (m) | $T$ (năm) | $u$ (độ trễ) | độ trễ (giờ) |
|---|---|---|---|---|---|---|
| 1 | 0 | 0.393035 | 9.561 | 1.65 | 0.183555 | 32.8 |
| 2 | 1 | 0.393674 | 9.562 | 1.65 | 0.109605 | 29.3 |
| 3 | 2 | 0.540460 | 9.811 | 2.18 | 0.900872 | 67.2 |

**Tham số RIV (tiếp `DAT-PRM-18`).**

| # | Ký hiệu | Ý nghĩa | Mặc định | Đơn vị | Nhãn |
|---|---|---|---|---|---|
| 10 | $H_b$ | mực nền của mẫu | 8.0 | m (mốc trạm: U) | U |
| 11 | $t_p$ | thời gian dâng tới đỉnh | 36 | h | U |
| 12 | $\beta$ | số mũ dạng của mẫu | 3.0 | – | U |
| 13 | (BĐ1, BĐ2, BĐ3) | mức báo động tại Long Biên | (9.5, 10.5, 11.5) | m | W2 (EV-036) |
| 14 | $(\mu_H,\sigma_H,\xi_H)$ | GEV của đỉnh lũ năm; giữ chỗ neo EV-037 | (9.52, 0.60, 0) | (m, m, –) | U |
| 15 | $(\Delta_{\min},\Delta_{\max})$ | khoảng độ trễ đỉnh sông sau đỉnh mưa | (24, 72) | h | U |

### 2.6 Bão (TYP)

**Neo đã xác minh.** Bão Yagi đổ bộ ngày 7-9-2024 vào Quảng Ninh, Hải Phòng; gió duy trì tối đa 133–148 km/h (cấp 12–13), giật cấp 15 (EV-039, W1/S); ≈ 6.1 triệu khách hàng mất điện; hơn 20 000 cây đổ ở Hà Nội theo một nguồn (EV-038, S). Công thức Holland 1980 (EV-056, W1: sự tồn tại của bài báo; công thức là T và được kiểm bằng script).

**Đối tượng bão (`DAT-HAZ-04`).** Tham số: thời điểm tới gần nhất $t_{CA}$, độ lệch tới gần nhất $d_{\mathrm{off}}$ (dương nếu điểm tham chiếu ở bên phải hướng đi), hướng $\psi$ (độ, đo theo chiều kim đồng hồ từ bắc, hướng tới), tốc độ tịnh tiến $c$, $(\Delta p,R_m,B)$ tại thời điểm đổ bộ $t_L$, tham số suy yếu trên đất liền, tham số mưa. Trong GEN: $t_L=t_{CA}-L_{\mathrm{in}}/c$ với $L_{\mathrm{in}}$ là quãng đường từ bờ biển tới điểm tới gần nhất.

**Hình học đường đi thẳng.** Trong hệ bão (trục $\xi$ dọc hướng đi, trục $\eta$ sang phải), tâm bão ở $\xi_c(t)=c\,(t-t_{CA})$. Tài sản $a$ lệch $(\delta E_a,\delta N_a)$ (đông, bắc) so với điểm tham chiếu có tọa độ bão $(\delta\xi_a,\delta\eta_a)$ với $\delta\xi_a=\delta E_a\sin\psi+\delta N_a\cos\psi$ và $\delta\eta_a=\delta E_a\cos\psi-\delta N_a\sin\psi$. Khoảng cách tới tâm:

$$r_a(t)=\sqrt{\bigl(\delta\xi_a-c\,(t-t_{CA})\bigr)^{2}+\bigl(d_{\mathrm{off}}+\delta\eta_a\bigr)^{2}}.$$

Mỗi tài sản có $r_a(t)$ riêng vì thành phố rộng cỡ chục km so với $r\sim10^2$ km.

**Gió Holland (EV-056).** Với $f=2\Omega\sin\varphi_{\mathrm{lat}}$, $\Omega=7.292\times10^{-5}$ s⁻¹:

$$V(r)=\sqrt{\frac{B}{\rho_a}\,\Delta p\,\Bigl(\frac{R_m}{r}\Bigr)^{B}e^{-(R_m/r)^{B}}+\Bigl(\frac{rf}{2}\Bigr)^{2}}-\frac{rf}{2},\qquad B=\frac{\rho_a\,e\,V_{\max,0}^{2}}{\Delta p}.$$

Không có Coriolis, $V_{\max,0}=\sqrt{B\,\Delta p/(\rho_a e)}$ tại $r=R_m$; có Coriolis, đỉnh thực nhỏ hơn và dịch vào trong. Ví dụ (C, `calc20`): $\Delta p=60$ hPa, $R_m=40$ km, $B=1.055$ ($V_{\max,0}=45.00$ m/s) ⇒ đỉnh thực $43.99$ m/s tại $r=38.5$ km ($\varphi_{\mathrm{lat}}=21^\circ$, $f=5.226\times10^{-5}$ s⁻¹). $V\to0$ khi $r\to0$.

| # | $r$ (km) | 10 | 20 | 40 | 60 | 80 | 120 | 200 | 300 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | $V$ (m/s), $\Delta p=60$ hPa, $R_m=40$ km, $B=1.055$ | 17.54 | 37.32 | 43.97 | 41.70 | 38.43 | 32.53 | 24.21 | 17.55 |

**Cường độ cực đại không Coriolis $V_{\max,0}$ (m/s; C, `calc20b`; $\rho_a=1.15$ kg/m³).**

| # | $\Delta p$ (hPa) | $B=1.0$ | $B=1.5$ | $B=2.0$ |
|---|---|---|---|---|
| 1 | 30 | 30.98 | 37.94 | 43.81 |
| 2 | 45 | 37.94 | 46.47 | 53.66 |
| 3 | 60 | 43.81 | 53.66 | 61.96 |
| 4 | 90 | 53.66 | 65.72 | 75.88 |

**Hiệu chỉnh minh họa theo EV-039 (C).** Gió duy trì 133 km/h $=36.94$ m/s và 148 km/h $=41.11$ m/s; $\Delta p=\rho_a e V^2/B$:

| # | gió duy trì | $B=1.0$ | $B=1.5$ | $B=2.0$ |
|---|---|---|---|---|
| 1 | 36.94 m/s | 42.7 hPa | 28.4 hPa | 21.3 hPa |
| 2 | 41.11 m/s | 52.8 hPa | 35.2 hPa | 26.4 hPa |

Bộ $(\Delta p,B)=(30\text{ hPa},1.5)$ cho $V_{\max,0}=37.94$ m/s $=136.6$ km/h, nằm trong khoảng 133–148 km/h. Dùng làm **preset “giống Yagi” (U)** cho kiểm thử; không phải hiệu chỉnh.

**Suy yếu trên đất liền (Kaplan và DeMaria 1995, dạng hàm: T; tham số: U).** Với $t\ge t_L$ (giờ):

$$V_0(t)=V_b+\bigl(R\,V_0(t_L)-V_b\bigr)\,e^{-\alpha\,(t-t_L)} .$$

Ví dụ (C): $V_0(t_L)=45$ m/s, $R=0.9$, $V_b=14$ m/s, $\alpha=0.10$ /h:

| # | $t-t_L$ (giờ) | 0 | 3 | 6 | 12 | 24 |
|---|---|---|---|---|---|---|
| 1 | $V_0$ (m/s) | 40.5 | 33.6 | 28.5 | 22.0 | 16.4 |

Suy yếu thay $\Delta p$ bằng giá trị suy ra từ $V_0(t)$ ở $B$ không đổi: $\Delta p(t)=\rho_a e V_0(t)^2/B$.

**IM tại tài sản.** Gió trung bình mặt đất $V_{10,a}=\max\{V_{bg,a},\ f_s\,V_a(t)\}$, giật $V_{g,a}=G\,V_{10,a}$, với $f_s$ là hệ số quy từ gió gradient về mặt đất và $G$ là hệ số giật (cả hai U). Hướng gió không cần cho phân mảnh mặc định; nếu VUL cần, quy ước: xoáy thuận (ngược chiều kim đồng hồ ở Bắc bán cầu) cộng góc hút vào $\beta_{\mathrm{in}}$ (U).

**Ví dụ đường đi thẳng tại Hà Nội (C; không suy yếu).** $d_{\mathrm{off}}=100$ km, $c=20$ km/h, $\Delta p=30$ hPa, $R_m=40$ km, $B=1.5$ ($V_{\max,0}=37.94$ m/s), $f_s=0.85$, điểm tham chiếu (không lệch tài sản):

| # | trước lúc tới gần nhất (giờ) | $r$ (km) | $V$ (m/s) | $f_s V$ (m/s) |
|---|---|---|---|---|
| 1 | 0 | 100.0 | 25.23 | 21.45 |
| 2 | 2 | 107.7 | 23.91 | 20.32 |
| 3 | 4 | 128.1 | 20.84 | 17.71 |
| 4 | 6 | 156.2 | 17.41 | 14.80 |
| 5 | 10 | 223.6 | 11.72 | 9.97 |

**Mưa bão cho WX (hàm thuần, không có cạnh).** Cường độ mưa tại khoảng cách $r$: $R(r,t)=R_0\,e^{-r/r_R}\,\kappa_R(t)$ (mm/h), với $\kappa_R(t)=V_0(t)/V_0(t_L)$ khi $t\ge t_L$ và bằng 1 trước đó. Phần này là **quy ước thiết kế (U)**: mưa yếu đi cùng bão. WX cộng mưa bão vào mưa nền. Không mô hình nước dâng bão (Hà Nội ở sâu trong đất liền) và lốc xoáy (§2.1).

**Vectơ vàng chuỗi xử lý bão** nằm ở §2.3 (ba sự kiện $e=0,1,2$).

**Tham số TYP (tiếp `DAT-PRM-18`).**

| # | Ký hiệu | Ý nghĩa | Mặc định | Đơn vị | Nhãn |
|---|---|---|---|---|---|
| 16 | $\lambda_{\mathrm{typ}}$ | tốc độ bão ảnh hưởng đáng kể (Poisson thuần nhất) | 0.4 | 1/năm | U |
| 17 | $(\Delta p_{50},s,\Delta p_{\min},\Delta p_{\max})$ | độ sâu áp tâm: lognormal cắt cụt | (30, 0.35, 10, 90) | hPa | U |
| 18 | $(R_{m,50},s,R_{\min},R_{\max})$ | bán kính gió cực đại: lognormal cắt cụt | (40, 0.30, 15, 100) | km | U |
| 19 | $B$ | hệ số dạng Holland, phân bố đều | $[1.0,\ 2.5]$ | – | T (miền); phân bố đều: U |
| 20 | $\psi$ | hướng di chuyển, phân bố đều | $[250,\ 320]$ | độ | U |
| 21 | $c$ | tốc độ tịnh tiến, phân bố đều | $[15,\ 40]$ | km/h | U |
| 22 | $d_{\mathrm{off}}$ | độ lệch tới gần nhất, phân bố đều | $[-150,\ 150]$ | km | U |
| 23 | $\rho_a$ | khối lượng riêng không khí | 1.15 | kg/m³ | U |
| 24 | $\varphi_{\mathrm{lat}}$ | vĩ độ cho lực Coriolis | 21.0 | °B | T |
| 25 | $(R,V_b,\alpha)$ | suy yếu trên đất liền | (0.9, 14, 0.10) | (–, m/s, 1/h) | U |
| 26 | $f_s$ | hệ số gió gradient → gió mặt đất | 0.85 | – | U |
| 27 | $G$ | hệ số giật | 1.3 | – | U |
| 28 | $\beta_{\mathrm{in}}$ | góc hút vào | 20 | độ | U |
| 29 | $(R_0,r_R)$ | cường độ mưa tại tâm và hằng số suy giảm theo bán kính | (15, 80) | (mm/h, km) | U |
| 30 | $L_{\mathrm{in}}$ | quãng đường từ bờ biển tới điểm tới gần nhất (sinh GEN) | 100 | km | U |


### 2.7 Nắng nóng (HEAT)

**Đối tượng nắng nóng.** Tham số $(t_s,\ \rho_h,\ D,\ A)$: thời điểm bắt đầu, độ dài mỗi sườn, độ dài bình nguyên, biên độ. Thời lượng `duration_s` $=2\rho_h+D$. Hình dạng thời gian là bậc thang trơn (smoothstep) hai sườn:

$$w(t)=\mathrm{sm}\!\Bigl(\frac{t-t_s}{\rho_h}\Bigr)\Bigl[1-\mathrm{sm}\!\Bigl(\frac{t-t_s-\rho_h-D}{\rho_h}\Bigr)\Bigr],\qquad \mathrm{sm}(x)=x'^{2}(3-2x'),\ \ x'=\min\{1,\max\{0,x\}\}.$$

$w$ tăng từ 0 lên 1 trên $[t_s,\,t_s+\rho_h]$, bằng 1 trên bình nguyên dài $D$, rồi giảm về 0. Nhiệt độ và độ ẩm sau hiểm họa:

$$T_{\mathrm{haz}}(t)=T_{bg}(t)+\Delta T_{\mathrm{clim}}+\max_{e}\bigl\{A_e\,w_e(t)\bigr\},$$

lấy **max** (không cộng) các đợt chồng nhau để không đếm hai lần. Độ ẩm có hai chế độ (tham số `RH_mode`): `const` (mặc định): $RH_{\mathrm{haz}}=RH_{bg}$ — độ ẩm tuyệt đối tăng theo nhiệt độ nên cho kết quả *nặng hơn* (an toàn về nguy cơ); `q_const`: giữ áp suất hơi, $RH_{\mathrm{haz}}=RH_{bg}\,e_s(T_{bg})/e_s(T_{\mathrm{haz}})$, kẹp vào $[5,100]$ %. Cả hai chế độ là quy ước thiết kế (U).

**Nhiệt kế ướt (Stull 2011, T).** $T$ tính bằng °C, RH bằng %:

$$T_w=T\arctan\!\bigl[0.151977\,(RH+8.313659)^{1/2}\bigr]+\arctan(T+RH)-\arctan(RH-1.676331)+0.00391838\,RH^{3/2}\arctan(0.023101\,RH)-4.686035 .$$

**Đối chiếu tâm lý ẩm (C, `calc20`).** Chuẩn tham chiếu: áp suất hơi bão hòa $e_s(T)=6.1094\exp\{17.625\,T/(T+243.04)\}$ hPa; $T_w$ là nghiệm của $e_s(T_w)-6.6\times10^{-4}(1+1.15\times10^{-3}T_w)\,p\,(T-T_w)=\tfrac{RH}{100}\,e_s(T)$ với $p=1013.25$ hPa (T). Trên lưới $T\in[20,45]$ °C bước 1 và $RH\in[20,95]$ % bước 5, sai lệch Stull trừ tham chiếu nằm trong $[-0.34,\ +0.75]$ K, căn quân phương 0.27 K. Miền kiểm của dự án là lưới này; ngoài lưới, kiểm lại.

| # | $T$ (°C) | RH (%) | $T_w$ Stull (°C) | $T_w$ tham chiếu (°C) |
|---|---|---|---|---|
| 1 | 35 | 60 | 28.49 | 28.28 |
| 2 | 38 | 50 | 29.17 | 28.78 |
| 3 | 40 | 40 | 28.58 | 28.02 |
| 4 | 42 | 40 | 30.20 | 29.59 |

**Chỉ số nhiệt (hồi quy Rothfusz của NWS, T).** Với $T_F$ (°F) và RH (%): trước hết tính $HI_s=\tfrac12\{T_F+61.0+1.2\,(T_F-68.0)+0.094\,RH\}$. Nếu $\tfrac12(HI_s+T_F)<80$ thì $HI=HI_s$; ngược lại dùng hồi quy

$$\begin{aligned}HI={}&-42.379+2.04901523\,T_F+10.14333127\,RH-0.22475541\,T_F\,RH-6.83783\times10^{-3}T_F^{2}\\&-5.481717\times10^{-2}RH^{2}+1.22874\times10^{-3}T_F^{2}RH+8.5282\times10^{-4}T_F\,RH^{2}-1.99\times10^{-6}T_F^{2}RH^{2},\end{aligned}$$

kèm hai hiệu chỉnh: nếu $RH<13$ và $80\le T_F\le112$ thì trừ $\frac{13-RH}{4}\sqrt{\frac{17-\lvert T_F-95\rvert}{17}}$; nếu $RH>85$ và $80\le T_F\le87$ thì cộng $\frac{RH-85}{10}\cdot\frac{87-T_F}{5}$. Đổi đơn vị: $T_F=\tfrac95T+32$. Ví dụ (C): $HI(90^\circ\mathrm F,50\%)=94.6^\circ\mathrm F$; $HI(100^\circ\mathrm F,40\%)=109.3^\circ\mathrm F$; $HI(96^\circ\mathrm F,60\%)=116.1^\circ\mathrm F$; theo °C: $HI(35,60\%)=45.1$, $HI(38,50\%)=48.6$, $HI(42,40\%)=53.7$ °C. Các mức NWS (T): 39.4 °C (103 °F, “nguy hiểm”) và 51.7 °C (125 °F, “cực kỳ nguy hiểm”). Chỉ số này hiệu chỉnh cho điều kiện bóng râm, gió nhẹ ở Hoa Kỳ ⇒ độ phù hợp với Hà Nội là U.

**Phân loại đợt nóng (neo Việt Nam).** EV-058 (nhãn S: một trích dẫn báo chí của lãnh đạo Trung tâm Dự báo KTTV quốc gia): rủi ro thiên tai cấp 2 khi nhiệt độ cao nhất ngày “phổ biến 37–39 °C”, kéo dài “liên tục từ 2–3 ngày trở lên”, “trên diện rộng, thường từ 2 tỉnh trở lên”. HAZ chỉ có một thành phố nên dùng **hàm phân loại kiểu cấp 2**: số ngày liên tiếp có $T_{\max}\ge37$ °C; ngưỡng cấp 1 và Quyết định 18/2021/QĐ-TTg chưa đọc được ⇒ U. Kỷ lục đã xác minh (EV-051, W1): 3-6-2017 Hà Đông 42.0 °C, Láng 41.5 °C, độ ẩm ≈ 40 %; các kỷ lục sau 2017 là U. **Quy tắc STRESS:** `stress` = true nếu $\max T_{\mathrm{haz}}>T_{\mathrm{rec}}$ (mặc định 42.0 °C) hoặc $T_w\ge35$ °C (giới hạn sinh lý, Sherwood và Huber 2010: T).

**Phơi nhiễm (liều) cho HLT (cạnh 16).** $E_h(t)=\int_0^{t}\max\{0,\ HI(s)-\theta_{HI}\}\,ds$ (°C·h), $\theta_{HI}=39.4$ °C. Bộ đọc nhịp 900 s nhận **tổng** trong cửa sổ (§2.2.5). Ánh xạ liều → tử vong dôi ra là việc của HLT (§6).

**Ví dụ phơi nhiễm (C, `calc20b`; tham số giữ chỗ).** $T=31+5\sin\frac{2\pi(t-9)}{24}$ °C, $RH=62-18\sin\frac{2\pi(t-9)}{24}$ %, $\rho_h=12$ h, $D=120$ h (5 ngày), 8 ngày, bước 1 phút, $\theta_{HI}=39.4$ °C:

| # | $A$ (K) | $T_{\max}$ (°C) | $HI_{\max}$ (°C) | giờ có HI ≥ 39.4 | $E_h$ (°C·h) | số ngày liên tiếp dài nhất $T_{\max}\ge37$ | $T_w$ max Stull (°C) |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 36.0 | 40.6 | 46.8 | 38.2 | 0 | 26.2 |
| 2 | 2 | 38.0 | 45.3 | 85.4 | 284.2 | 5 | 27.9 |
| 3 | 4 | 40.0 | 50.7 | 121.3 | 761.6 | 5 | 29.5 |
| 4 | 6 | 42.0 | 56.7 | 147.6 | 1567.5 | 6 | 31.2 |

Phơi nhiễm tăng **phi tuyến** theo biên độ: so với dòng 1, dòng 2 gấp 7.4 lần, dòng 3 gấp 19.9 lần, dòng 4 gấp 41.0 lần (C). Đây là lý do đuôi nóng đáng ghi riêng trong STRESS.

**Ghép với điện và nước (cạnh 12, 13).** Hệ số nhân lên nhu cầu nền (nhu cầu nền của PWR: [02 §9.4]; của WTR: §4):

$$m_P=1+k_P\max\{0,\ T_{\mathrm{haz}}-T_{\mathrm{ref},P}\},\qquad m_W=1+k_W\max\{0,\ T_{\mathrm{haz}}-T_{\mathrm{ref},W}\},\qquad d_P=\max\{0,\ 1-k_d\max\{0,\ T_{\mathrm{haz}}-T_{\mathrm{ref},d}\}\},$$

với $d_P$ là hệ số giảm công suất do nhiệt (nhà máy nhiệt điện, máy biến áp). Neo đã xác minh: ngày 14-6-2024 Hà Nội đạt kỷ lục tiêu thụ 103.3 triệu kWh/ngày (EV-044, W1) ⇒ công suất trung bình $103.3\times10^{6}/24\approx4.304$ GW (C, **tự tính**, không phải số của nguồn; công suất đỉnh MW là U); mỗi 1 % nhu cầu ≈ 43.0 MW (C). Nước: nhu cầu đỉnh hè $>1.54$ triệu m³/ngày so với trung bình 2025 ≈ 1.42 và công suất thiết kế ≈ 1.69 (EV-046, W1): tỉ số đỉnh/trung bình $=1.0845$, công suất/đỉnh $=1.0974$ (C). Với $T_{\mathrm{ref},W}=28$ °C và $k_W=0.008$/K, ngày đỉnh hè tương ứng $T\approx38.6$ °C (C, số học; cả hai hệ số là giữ chỗ U và **chưa** hiệu chuẩn bằng dữ liệu nhiệt độ thật).

**Vectơ vàng HEAT (C).** Seed 20261026; tam giác mùa (120, 180, 240); $A=2+4u$ K; $D=72+120u$ h:

| # | e | $u$ (ngày) | ngày trong năm | $u$ (biên độ) | $A$ (K) | $u$ (thời lượng) | $D$ (h) |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.633551 | 188.6 | 0.657835 | 4.631 | 0.665105 | 151.8 |
| 2 | 1 | 0.536244 | 182.2 | 0.903131 | 5.613 | 0.292944 | 107.2 |
| 3 | 2 | 0.816137 | 203.6 | 0.319425 | 3.278 | 0.665461 | 151.9 |

**Tham số HEAT (tiếp `DAT-PRM-18`).**

| # | Ký hiệu | Ý nghĩa | Mặc định | Đơn vị | Nhãn |
|---|---|---|---|---|---|
| 31 | $(T_{\mathrm{ref},P},k_P)$ | nhu cầu điện làm mát | (28, 0.03) | (°C, 1/K) | U |
| 32 | $(T_{\mathrm{ref},d},k_d)$ | giảm công suất do nhiệt | (35, 0.005) | (°C, 1/K) | U |
| 33 | $(T_{\mathrm{ref},W},k_W)$ | nhu cầu nước | (28, 0.008) | (°C, 1/K) | U |
| 34 | $\theta_{HI}$ | ngưỡng chỉ số nhiệt cho liều $E_h$ | 39.4 | °C | T (NWS, 103 °F) |
| 35 | $\rho_h$ | độ dài mỗi sườn của đợt nóng | 12 | h | U |
| 36 | $(d_a,d_c,d_b)$ | tam giác mùa của ngày đợt nóng | (120, 180, 240) | ngày trong năm | U |
| 37 | $[A_{\min},A_{\max}]$ | biên độ nhiệt, phân bố đều | $[2,\ 6]$ | K | U |
| 38 | $[D_{\min},D_{\max}]$ | độ dài bình nguyên, phân bố đều | $[72,\ 192]$ | h | U |
| 39 | $T_{\mathrm{rec}}$ | kỷ lục nhiệt đã biết (ngưỡng STRESS) | 42.0 | °C | W1 (EV-051); sau 2017: U |
| 40 | `RH_mode` | chế độ độ ẩm khi nhiệt tăng | const | – | U |

### 2.8 Động đất (EQK)

**Neo đã xác minh.** Phân tích nguy cơ địa chấn xác suất (PSHA) cho Hà Nội (EV-048, W1 ở mức tóm tắt bài báo): PGA đá nền cực đại $\approx0.13$ g ứng 10 %/50 năm (“≈ 500 năm”), cường độ MSK-64 cấp VIII; Hà Đông với hiệu ứng nền địa phương $0.13$–$0.17$ g; chu kỳ trội 0.6–1.2 s; $V_{s30}$ 171–254 m/s; bề dày trầm tích 30–75 m. Một nghiên cứu khác dùng CRISIS2015 với các GMPE Campbell–Bozorgnia 2008 và Akkar và cs. 2014. PGA theo từng quận là U.

**Nhãn chu kỳ lặp.** 10 %/50 năm ⇒ tốc độ vượt $\lambda_{\mathrm{ref}}=-\ln(0.9)/50=2.107\times10^{-3}$/năm, $T=474.56$ năm (C).

**Ba chế độ (tham số `eqk_mode`).**

| # | Chế độ | Đầu vào | Trạng thái |
|---|---|---|---|
| 1 | DIRECT | kịch bản cho trực tiếp PGA tham chiếu $a_{\mathrm{ref}}$ (g) và hệ số nền theo vùng $F_a$ | **mặc định, bật** |
| 2 | CURVE | đường nguy cơ dạng lũy thừa cắt cụt neo vào EV-048; rút PGA tham chiếu bằng nghịch đảo hàm phân phối | bật cho GEN; độ dốc là U |
| 3 | GMPE | độ lớn $M$, khoảng cách $R$, $V_{s30}$ qua bảng hệ số GMPE đã xác minh | **tắt** tới khi nạp bảng hệ số lấy từ bài báo gốc; bật mà thiếu bảng ⇒ E-HAZ-001 |

Không được tự viết hệ số GMPE từ trí nhớ (nguyên tắc chống ảo giác của tài liệu này).

**PGA tại tài sản (mọi chế độ).**

$$\mathrm{PGA}_a=a_{\mathrm{ref}}\,F_a\,\exp\{\sigma_\eta\,\eta+\sigma_\varepsilon\,\varepsilon_a\},\qquad \eta=\Phi^{-1}(u_\eta),\ \ \varepsilon_a=\Phi^{-1}(u_{\varepsilon,a}),$$

với $\eta$ là phần dư liên sự kiện (một số cho cả trận; khóa `haz.eq.inter`), $\varepsilon_a$ là phần dư nội sự kiện theo tài sản (khóa `haz.eq.intra`, id = tài sản). Phần dư **tắt** ở chế độ SCN (kết quả tất định) và **bật** ở GEN (U). Mặc định các $\varepsilon_a$ độc lập giữa các tài sản: bỏ qua tương quan không gian nên *đánh giá thấp* khả năng nhiều tài sản cùng hỏng (T); đó là hạn chế đã ghi nhận (U). $F_a=1$ mặc định; $F_{\max}=0.17/0.13=1.308$ (C) cho vùng nền yếu kiểu Hà Đông (EV-048); phân vùng theo quận là U. $g=9.80665$ m/s².

**Chế độ CURVE.** Đường nguy cơ lũy thừa cắt cụt trên $[a_{\min},a_{\max}]$ với $r=a_{\max}/a_{\min}$:

$$\bar F(a)=\frac{(a/a_{\min})^{-k}-r^{-k}}{1-r^{-k}},\qquad \lambda(a)=\lambda_{\mathrm{tot}}\,\bar F(a),\qquad \lambda_{\mathrm{tot}}=\frac{\lambda_{\mathrm{ref}}}{\bar F(a_{\mathrm{ref}})},\qquad a(u)=a_{\min}\Bigl[1-u\,\bigl(1-r^{-k}\bigr)\Bigr]^{-1/k}.$$

Mỗi sự kiện có PGA tham chiếu rút bằng $a(u)$ (khóa `haz.eq.mag`; trong chế độ CURVE khóa này mang biến cường độ là PGA tham chiếu); khoảng cách giữa hai sự kiện là mũ với tốc độ $\lambda_{\mathrm{tot}}$. Nhãn $T_{\mathrm{eq}}(a)=1/\lambda(a)$. Tham số giữ chỗ: $a_{\min}=0.03$ g, $a_{\max}=0.5$ g, $k=2.5$ (U); neo $(a_{\mathrm{ref}},\lambda_{\mathrm{ref}})=(0.13\ \mathrm{g},\ 2.107\times10^{-3}/\text{năm})$ từ EV-048. Kết quả (C, `calc20d`): $\bar F(a_{\mathrm{ref}})=0.02472$; $\lambda_{\mathrm{tot}}=0.08523$/năm (một sự kiện mỗi 11.73 năm); $r^{-k}=8.818\times10^{-4}$.

| # | $a$ (g) | $\bar F(a)$ | $\lambda(a)$ (1/năm) | $T_{\mathrm{eq}}$ (năm) |
|---|---|---|---|---|
| 1 | 0.05 | 0.27822 | $2.3714\times10^{-2}$ | 42.2 |
| 2 | 0.10 | 0.04846 | $4.1301\times10^{-3}$ | 242.1 |
| 3 | 0.13 | 0.02472 | $2.1072\times10^{-3}$ | 474.6 |
| 4 | 0.20 | 0.00784 | $6.6818\times10^{-4}$ | 1496.6 |
| 5 | 0.30 | 0.00228 | $1.9454\times10^{-4}$ | 5140.2 |
| 6 | 0.40 | 0.00066 | $5.6189\times10^{-5}$ | 17797.0 |

Kiểm bộ lấy mẫu (C): $N=200\,000$, KS $=0.00289$ (ngưỡng 95 %: 0.00304); tỉ lệ $a\ge0.13$ g là 0.02464 so với $\bar F(a_{\mathrm{ref}})=0.02472$.

**Chế độ GMPE (tắt mặc định).** Độ lớn rút từ Gutenberg–Richter cắt cụt (T):

$$m(u)=m_{\min}-\frac{1}{\beta_e}\ln\Bigl[1-u\bigl(1-e^{-\beta_e(m_{\max}-m_{\min})}\bigr)\Bigr],\qquad \beta_e=b\ln10,$$

với $(b,m_{\min},m_{\max})=(1.0,\ 4.5,\ 7.5)$ (U). Kiểm (C, `calc20`): $N=200\,000$, KS $=0.0016$ (ngưỡng 0.0030); trung bình mẫu 4.9326 so với giải tích 4.9313. Vì chu kỳ trội của Hà Nội 0.6–1.2 s (EV-048), PGA không đủ cho nhà trung và cao tầng; mở rộng IM sang phổ gia tốc $S_a(T_1)$ là hướng đã ghi (U), chưa mô hình ở đây.

**Vectơ vàng EQK, chế độ CURVE (C).** Seed 20261026; tài sản 17; $\sigma_\eta=0.30$, $\sigma_\varepsilon=0.55$ (tổng 0.6265), $F=1$:

| # | e | $u$ | PGA tham chiếu (g) | $T_{\mathrm{eq}}$ (năm) | $\eta$ | $\varepsilon_{17}$ | PGA tại tài sản 17 (g) | độ lớn $m(u)$ (chế độ GMPE) |
|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.433293 | 0.0376 | 20.7 | −0.9418 | +0.1512 | 0.0308 | 4.746 |
| 2 | 1 | 0.022352 | 0.0303 | 12.0 | +0.9951 | −0.1001 | 0.0386 | 4.510 |
| 3 | 2 | 0.770343 | 0.0540 | 51.1 | −0.9545 | +1.2294 | 0.0797 | 5.137 |

**Tham số EQK (tiếp `DAT-PRM-18`).**

| # | Ký hiệu | Ý nghĩa | Mặc định | Đơn vị | Nhãn |
|---|---|---|---|---|---|
| 41 | `eqk_mode` | chế độ động đất | DIRECT | – | U |
| 42 | $(a_{\min},a_{\max})$ | khoảng PGA tham chiếu của CURVE | (0.03, 0.5) | g | U |
| 43 | $k$ | độ dốc đường nguy cơ | 2.5 | – | U |
| 44 | $(a_{\mathrm{ref}},T_{\mathrm{ref}})$ | neo PSHA: PGA đá nền ứng 10 %/50 năm | (0.13, 474.6) | (g, năm) | W1 (EV-048) |
| 45 | $(\sigma_\eta,\sigma_\varepsilon)$ | độ lệch chuẩn phần dư (đơn vị ln) | (0.30, 0.55) | – | U |
| 46 | $F_{\max}$ | hệ số nền lớn nhất (0.17/0.13 theo EV-048) | 1.31 | – | W1 (EV-048); tính C |
| 47 | $(b,m_{\min},m_{\max})$ | Gutenberg–Richter cho chế độ GMPE | (1.0, 4.5, 7.5) | – | U |
| 48 | `resid_mode` | phần dư: (SCN, GEN) | (tắt, bật) | – | U |
| 49 | `resid_corr` | tương quan không gian của phần dư | độc lập | – | U |

### 2.9 Cháy đô thị (FIRE) và rò rỉ hóa chất (HMT)

**Ca thúc đẩy.** Vụ cháy chung cư mini ở Khương Hạ (Thanh Xuân), 12-9-2023: 56 người chết, ≈ 150 cư dân, hẻm quá hẹp cho xe cứu hỏa (EV-047, W1/S). Bài học thiết kế: hiểm họa cháy phải mang theo (a) tốc độ tăng trưởng của đám cháy và (b) thông tin tiếp cận để EMG và POP quyết định.

**Quá trình bắt lửa.** Toàn thành phố là quá trình Poisson với tốc độ $\lambda_{\mathrm{fire}}=N_b\,p_{ig}$ (trên năm). Khoảng cách giữa hai vụ liên tiếp: $\Delta t=-\ln(1-u)/\lambda_{\mathrm{fire}}$ (khóa `haz.fire.arrival`). Với $N_b=10^{5}$ và $p_{ig}=2\times10^{-3}$/năm (U): $\lambda_{\mathrm{fire}}=0.5479$/ngày; kiểm (C, `calc20`): khoảng cách trung bình 1.8258 ngày so với $1/\lambda=1.8250$ ngày. **Chọn tòa nhà** (khóa `haz.fire.site`) và **chọn lớp tăng trưởng** (khóa `haz.fire.cls`) là phân loại rời rạc: lấy $u$, cộng dồn trọng số theo thứ tự cố định của sổ đăng ký, chọn phần tử đầu tiên có tổng tích lũy $>u$ (nghịch đảo CDF rời rạc; không dùng loại bỏ).

**Tăng trưởng $t^2$ (T; hệ số theo NFPA 72 và SFPE).**

$$\dot Q(t)=\min\bigl\{\alpha\,(t-t_0)^{2},\ \dot Q_{\max}\bigr\}\ \ (t\ge t_0),\qquad t_{1\mathrm{MW}}=\sqrt{\frac{1000\ \mathrm{kW}}{\alpha}} .$$

| # | lớp | $\alpha$ (kW/s²) | $t_{1\mathrm{MW}}$ (s) |
|---|---|---|---|
| 1 | slow | 0.00293 | 584.2 |
| 2 | medium | 0.01172 | 292.1 |
| 3 | fast | 0.0469 | 146.0 |
| 4 | ultrafast | 0.1876 | 73.0 |

($t_{1\mathrm{MW}}$ là C, từ $\alpha$.) Trọng số lớp mặc định (slow, medium, fast, ultrafast) = (0.10, 0.40, 0.40, 0.10) (U); trọng số tòa nhà $\propto$ diện tích sàn × hệ số nguy cơ công năng (U).

**An toàn thoát nạn (ASET và RSET, T).** Người trong nhà an toàn khi thời gian sẵn có $\mathrm{ASET}$ lớn hơn thời gian cần $\mathrm{RSET}=t_{\mathrm{phát\ hiện}}+t_{\mathrm{báo\ động}}+t_{\mathrm{chuẩn\ bị}}+t_{\mathrm{di\ chuyển}}$. HAZ chỉ cấp $\alpha$ và $t_{1\mathrm{MW}}$ trong bản ghi sự cố làm **chỉ báo sàng lọc** cho ASET; tính RSET, mật độ người và bảo toàn người (INV-17) là việc của POP và EMG. Sàng lọc này là U.

**Bản ghi sự cố gửi EMG (cạnh 14).**

| # | Trường | Ý nghĩa |
|---|---|---|
| 1 | incident_id | thứ tự toàn cục |
| 2 | kind | FIRE hoặc HMT |
| 3 | location | tọa độ trong hệ chiếu của dự án; building_id nếu là cháy tòa nhà |
| 4 | t_ign_s | thời điểm bắt lửa hoặc bắt đầu rò rỉ |
| 5 | growth_class, alpha, t_1MW_s | chỉ cho FIRE |
| 6 | access_flags | tiếp cận khó (hẻm hẹp…) lấy từ sổ đăng ký tài sản và mạng đường; do EMG dùng |
| 7 | material_class, release_rate_kg_s, inventory_kg, release_height_m | chỉ cho HMT |
| 8 | stress | cờ STRESS |

**Nguồn khói gửi AIR (cạnh 15).** Tốc độ khói $\dot m_{\mathrm{smoke}}=y_s\,\dot Q/\Delta H_c$ (kg/s). Với $y_s=0.02$ kg/kg và $\Delta H_c=20$ MJ/kg (U): $\dot Q=1$ MW ⇒ nhiên liệu cháy 0.05 kg/s, khói 0.001 kg/s (C, số học). **Hạn chế đã ghi (U):** HAZ chỉ biết đường cong cháy **tự do** (không dập); trạng thái dập tắt thuộc EMG và không có cạnh EMG→AIR, nên nguồn khói bị cắt ở $t_{\max}^{\mathrm{fire}}$ (mặc định 3600 s) chứ không giảm theo hoạt động chữa cháy.

**Rò rỉ hóa chất (HMT).** HAZ chỉ cung cấp **số hạng nguồn**: vị trí, độ cao, tốc độ rò rỉ $\dot m_s(t)$ (kg/s, hằng số từng khúc), thời lượng, lớp vật liệu, tồn lượng $M_0$. Ràng buộc: $\int\dot m_s\,dt\le M_0$ (kiểm khi nạp; sai ⇒ E-HAZ-001). Phát tán là việc của AIR; HMT chỉ sinh từ kịch bản (SCN).

**Vectơ vàng FIRE (C).** Seed 20261026; trọng số tòa nhà (0.40, 0.30, 0.15, 0.10, 0.05); trọng số lớp (0.10, 0.40, 0.40, 0.10):

| # | e | $u$ (khoảng cách) | khoảng cách (ngày) | $u$ (tòa nhà) | tòa nhà | $u$ (lớp) | lớp |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.699600 | 2.195 | 0.784405 | 2 | 0.225042 | medium |
| 2 | 1 | 0.145566 | 0.287 | 0.361477 | 0 | 0.971675 | ultrafast |
| 3 | 2 | 0.209852 | 0.430 | 0.712135 | 2 | 0.253029 | medium |

**Tham số FIRE (tiếp `DAT-PRM-18`).**

| # | Ký hiệu | Ý nghĩa | Mặc định | Đơn vị | Nhãn |
|---|---|---|---|---|---|
| 50 | $p_{ig}$ | xác suất bắt lửa mỗi tòa nhà mỗi năm | $2\times10^{-3}$ | 1/năm | U |
| 51 | $w_b$ | trọng số chọn tòa nhà | $\propto$ diện tích sàn × hệ số công năng | – | U |
| 52 | $w_{\mathrm{cls}}$ | trọng số lớp (slow, medium, fast, ultrafast) | (0.10, 0.40, 0.40, 0.10) | – | U |
| 53 | $\alpha$ | hệ số tăng trưởng $t^2$ (slow, medium, fast, ultrafast) | (0.00293, 0.01172, 0.0469, 0.1876) | kW/s² | T |
| 54 | $\dot Q_{\max}$ | trần công suất cháy | 5000 | kW | U |
| 55 | $(y_s,\Delta H_c)$ | hệ số sinh khói và nhiệt cháy | (0.02, 20) | (kg/kg, MJ/kg) | U |
| 56 | $t_{\max}^{\mathrm{fire}}$ | thời gian tối đa của nguồn khói tự do | 3600 | s | U |

### 2.10 Sự cố kỹ thuật và nguyên nhân chung (FLT)

**Vai trò.** FLT sinh *sự kiện hỏng hóc kỹ thuật trừu tượng* (máy biến áp, bơm, trạm gốc…) không do IM thời tiết: chỉ báo sự cố $\mathrm{FLT}_a\in\{0,1\}$ gửi VUL qua cạnh 11; VUL đổi thành hư hại (§3) bằng phân mảnh bậc thang (xác suất bằng 1 khi chỉ báo bằng 1). Mục đích chính là **nguyên nhân chung** (common-cause failure, CCF): thiết kế N−1 vẫn mất cả hai tuyến khi một nguyên nhân chung hạ cả hai.

**Mô hình tuổi thọ (T).** Mỗi linh kiện có tốc độ hỏng không đổi $\lambda$ (mũ); tùy chọn Weibull với $t=\eta\,(-\ln(1-u))^{1/k}$ ($k=1$ cho mũ). Sự kiện hỏng đến theo quá trình Poisson với tốc độ $\lambda$, **bất kể linh kiện đang sửa hay không**: HAZ không đọc trạng thái sửa chữa (không có cạnh VUL→HAZ); sự kiện đến khi linh kiện đang hỏng thì VUL bỏ qua. Với phân bố mũ (không nhớ) cách làm này **đúng chính xác**: thời gian từ lúc hoạt động lại tới lần hỏng kế tiếp vẫn là mũ $\lambda$.

**Mô hình hệ số $\beta$ (T).** Nhóm linh kiện cùng chịu nguyên nhân chung có tốc độ tổng $\lambda$; phần chung $\lambda_c=\beta\lambda$ hạ **mọi** thành viên cùng lúc, phần riêng $\lambda_i=(1-\beta)\lambda$ độc lập cho từng linh kiện. Với một cặp, xác suất cả hai hỏng trước $t$:

$$P_c=1-e^{-\lambda_c t},\quad P_i=1-e^{-\lambda_i t},\qquad P_{\mathrm{cả\ hai}}=P_c+(1-P_c)\,P_i^{2},\qquad P_{\mathrm{độc\ lập}}=\bigl(1-e^{-\lambda t}\bigr)^{2}.$$

**Ví dụ (C, `calc20`).** $\lambda=10^{-3}$/h, $t=24$ h, $\beta=0.10$: $P_{\mathrm{cả\ hai}}=2.8526\times10^{-3}$ (giải tích); Monte Carlo $N=4\times10^{6}$ cho $2.8805\times10^{-3}$ (lệch 1.05 sai số chuẩn $2.67\times10^{-5}$); giả định độc lập cho $5.6237\times10^{-4}$. Tỉ số **5.07**: bỏ qua nguyên nhân chung đánh giá thấp xác suất mất cả hai hơn năm lần.

**Khóa và vectơ vàng (C).** Nhóm $g=3$ gồm linh kiện 11 và 12; $\lambda_c=10^{-4}$/h, $\lambda_i=9\times10^{-4}$/h; $t=-\ln(1-u)/\lambda$. Khóa nguyên nhân chung $(\texttt{haz.ccf.c},\,g,\,r)$; khóa riêng $(\texttt{haz.ccf.i},\,c,\,r)$ với $r$ là thứ tự lần hỏng.

| # | r | $u_c$ | $t_c$ (h) | $u$ (lk 11) | $t_{11}$ (h) | $u$ (lk 12) | $t_{12}$ (h) |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.800322 | 16110.5 | 0.770294 | 1634.4 | 0.714383 | 1392.3 |
| 2 | 1 | 0.714885 | 12548.6 | 0.623040 | 1084.0 | 0.892089 | 2473.8 |

Lần nguyên nhân chung đầu tiên đến ở $t_c$ và hạ **cả hai** linh kiện tại đúng $t_c$.

**Tham số FLT (tiếp `DAT-PRM-18`).**

| # | Ký hiệu | Ý nghĩa | Mặc định | Đơn vị | Nhãn |
|---|---|---|---|---|---|
| 57 | $\lambda$ | tốc độ hỏng mỗi lớp thiết bị (cấu hình theo lớp) | $10^{-3}$ | 1/h | U (minh họa) |
| 58 | $\beta$ | hệ số nguyên nhân chung | 0.10 | – | U |
| 59 | $k_W$ (Weibull) | hình dạng; 1 = mũ | 1.0 | – | U |

### 2.11 Biến đổi khí hậu và hiểm họa phức hợp

**Hệ số dịch khí hậu (T).** Khi bật, nhân vị trí và thang của GEV mưa với $F(\Delta T)=(1+\gamma_{CC})^{\Delta T}$, $\gamma_{CC}=0.07$/K (Clausius–Clapeyron, ≈ 6–7 %/K ở nhiệt độ nhiệt đới: T), giữ nguyên $\xi$; do đó mọi mức lặp nhân với cùng $F$. Nhiệt độ nền cộng $\Delta T_{\mathrm{clim}}$ (§2.7). Mặc định **tắt** ($\Delta T_{\mathrm{clim}}=0$); độ lớn $\Delta T$ là tham số kịch bản (U). Ngoài $\Delta T\le4$ K là ngoại suy.

| # | $\Delta T$ (K) | 0.5 | 1 | 1.5 | 2 | 3 | 4 |
|---|---|---|---|---|---|---|---|
| 1 | $F$ | 1.0344 | 1.0700 | 1.1068 | 1.1449 | 1.2250 | 1.3108 |

Mức 100 năm của khí hậu hiện tại (275.2 mm, mẫu minh họa) trở thành sự kiện có chu kỳ lặp ngắn hơn (C, `calc20d`; $\mu,\sigma$ nhân $F$):

| # | $\Delta T$ (K) | $x_{100}/F$ (mm) | chu kỳ lặp mới của 275.2 mm (năm) | $x_{100}$ mới (mm) |
|---|---|---|---|---|
| 1 | 1 | 257.2 | 68.1 | 294.5 |
| 2 | 2 | 240.4 | 47.0 | 315.1 |
| 3 | 3 | 224.7 | 32.8 | 337.2 |
| 4 | 4 | 210.0 | 23.2 | 360.8 |

**Hiểm họa phức hợp bằng copula Gumbel (T).** Cực trị cùng đến (mưa lớn đồng thời đỉnh lũ sông, bão đồng thời mưa) thường **phụ thuộc dương ở đuôi**; giả định độc lập đánh giá thấp xác suất chung. Copula Gumbel với $\theta\ge1$:

$$C_\theta(u,v)=\exp\Bigl\{-\bigl[(-\ln u)^{\theta}+(-\ln v)^{\theta}\bigr]^{1/\theta}\Bigr\},\qquad \tau=1-\frac1\theta,\qquad \lambda_U=2-2^{1/\theta}.$$

Xác suất cả hai vượt: $P_{\mathrm{AND}}=1-u-v+C_\theta(u,v)$, $T_{\mathrm{AND}}=1/P_{\mathrm{AND}}$; xác suất ít nhất một vượt: $T_{\mathrm{OR}}=1/(1-C_\theta(u,v))$. Khi cả hai biên ở mức 100 năm ($u=v=0.99$) (C, `calc20`):

| # | $\theta$ | 1.0 (độc lập) | 1.5 | 2.0 | 3.0 | 5.0 |
|---|---|---|---|---|---|---|
| 1 | $T_{\mathrm{AND}}$ (năm) | 10000.0 | 239.7 | 169.9 | 134.8 | 117.3 |
| 2 | $T_{\mathrm{OR}}$ (năm) | 50.3 | 63.2 | 70.9 | 79.5 | 87.1 |

**Rủi ro mô hình.** Với cùng hệ số Kendall $\tau=0.5$ ($\theta=2$), copula Gauss ($\rho=\sin(\pi\tau/2)=0.7071$) cho $T_{\mathrm{AND}}=365.7$ năm so với 169.9 năm của Gumbel, **gấp 2.15 lần**: chọn họ copula (có hay không có phụ thuộc đuôi) làm đổi kết quả hơn gấp đôi. Vì vậy họ copula và $\theta$ là tham số kịch bản có khai báo, và báo cáo STRESS (§10) chạy cả hai họ.

**Bộ lấy mẫu (Marshall–Olkin 1988 với biến ổn định, dạng Kanter; T).** Với $\alpha=1/\theta$ và bốn số khóa $u_0,u_1,u_2,u_3$ (các lớp `haz.cop.u0`…`u3`, id = cặp $p$, $j=e$):

$$\Phi=\pi u_0,\quad W=-\ln(1-u_1),\quad E_1=-\ln(1-u_2),\quad E_2=-\ln(1-u_3),$$
$$S=\frac{\sin(\alpha\Phi)}{(\sin\Phi)^{1/\alpha}}\Bigl[\frac{\sin((1-\alpha)\Phi)}{W}\Bigr]^{(1-\alpha)/\alpha},\qquad U_i=\exp\bigl\{-(E_i/S)^{\alpha}\bigr\},\ i=1,2 .$$

Với $\theta=1$: $S=1$ và $U_i=e^{-E_i}$ độc lập. Mọi bước là biến đổi tất định của bốn số khóa nên **không có loại bỏ**; cùng bốn số cho mọi $\theta$ nên so sánh giữa các $\theta$ dùng số ngẫu nhiên chung (CRN, §1.7). Kiểm (C, `calc20`): $\theta=2$, $N=8\times10^{6}$: xác suất cả hai vượt mức 0.99 là 0.00588 so với giải tích 0.005887; $\tau$ mẫu 0.502 (lý thuyết 0.5).

**Dùng cho cặp (mưa, đỉnh lũ).** Cặp $p=0$ khai báo $(\texttt{haz.rain.u},\ \texttt{haz.riv.crest})$ bị thay bằng $(U_1,U_2)$ của bộ lấy mẫu: $D(1440)=x(U_1)$ (GEV, §2.4), $H_p$ từ Gumbel ngược của $U_2$ (§2.5). Khi cặp được khai báo, hai lớp `haz.rain.u` và `haz.riv.crest` **không** được dùng cho cùng sự kiện (dùng cả hai ⇒ E-HAZ-004). Vectơ vàng (C; $\theta=1.5$ và $\theta=3.0$; GEV mưa (100, 30, 0.10), đỉnh lũ Gumbel (9.52, 0.60)):

| # | e | $u_0,u_1,u_2,u_3$ | $\theta=1.5$: $(U_1,U_2)$ | $D$ (mm), $H_p$ (m) | $\theta=3.0$: $(U_1,U_2)$ | $D$ (mm), $H_p$ (m) |
|---|---|---|---|---|---|---|
| 1 | 0 | 0.112093, 0.717206, 0.180818, 0.823659 | (0.502695, 0.054505) | 111.44; 8.879 | (0.280145, 0.073013) | 92.86; 8.943 |
| 2 | 1 | 0.275791, 0.475974, 0.185352, 0.884435 | (0.593861, 0.081843) | 120.21; 8.970 | (0.465763, 0.187391) | 108.18; 9.211 |
| 3 | 2 | 0.469516, 0.599928, 0.990003, 0.430429 | (0.020567, 0.384216) | 61.93; 9.547 | (0.103591, 0.324595) | 76.42; 9.449 |

Vì đuôi dưới của Gumbel không bị chặn, $H_p$ phải qua kẹp bảo vệ $H_p\leftarrow\max\{H_p,\ H_b+0.05\ \mathrm{m}\}$ (tất định, không loại bỏ; hằng số kỹ thuật chứ không phải tham số hiệu chỉnh); tương tự $D\leftarrow\max\{D,0\}$.

**Tham số khí hậu và phức hợp (tiếp `DAT-PRM-18`).**

| # | Ký hiệu | Ý nghĩa | Mặc định | Đơn vị | Nhãn |
|---|---|---|---|---|---|
| 60 | $\Delta T_{\mathrm{clim}}$ | dịch nhiệt khí hậu (0 = tắt) | 0 | K | U |
| 61 | $\gamma_{CC}$ | tỉ lệ Clausius–Clapeyron cho cực trị mưa | 0.07 | 1/K | T |
| 62 | $\theta_{\mathrm{rain,riv}}$ | tham số Gumbel của cặp (mưa, đỉnh lũ); 1 = độc lập | 1.5 | – | U |


### 2.12 Dữ liệu, nguồn gốc và tham số

#### 2.12.1 Lược đồ dữ liệu của HAZ

Định nghĩa chính thức của các ID ở [08]; bảng sau là nội dung quy phạm. Mọi đại lượng lưu theo SI; đơn vị tiện dụng của bảng tham số (km, giờ, hPa, mm, g) do **bộ nạp đổi sang SI đúng một lần**, mã ngoài bộ nạp chỉ thấy SI (ngoại lệ có chuyển đổi: §2.1 nguyên tắc 7).

| # | ID | Tên | Nội dung | Chủ ghi và thời điểm | Tài liệu chủ |
|---|---|---|---|---|---|
| 1 | DAT-HAZ-01 | bộ tham số hiểm họa | giá trị, đơn vị, nhãn và chứng cứ của mọi dòng `DAT-PRM-18` | MOD-HAZ, lúc nạp | [08] |
| 2 | DAT-HAZ-02 | bảng sự kiện chốt | §2.2.1 | MOD-HAZ, lúc nạp; sự kiện chèn qua API-HAZ-03 | [08] |
| 3 | DAT-HAZ-03 | IM theo tài sản | bảng bên dưới | MOD-HAZ, mỗi bước 60 s | [08] |
| 4 | DAT-HAZ-04 | đối tượng bão | bảng bên dưới | MOD-HAZ, lúc nạp | [08] |
| 5 | DAT-HAZ-05 | mẫu mực nước sông | bảng bên dưới | MOD-HAZ, lúc nạp | [08] |
| 6 | DAT-HAZ-06 | bảng mức lặp kèm phân vị | bảng bên dưới | MOD-HAZ, lúc nạp hoặc lúc hiệu chỉnh | [08] |

**Bộ tham số hiểm họa (`DAT-HAZ-01`).**

| # | Trường | Kiểu | Ý nghĩa | Kiểm |
|---|---|---|---|---|
| 1 | param_no | số nguyên 1–70 | số dòng trong `DAT-PRM-18` | duy nhất |
| 2 | symbol | chuỗi | ký hiệu toán học của §2.4–§2.13 | — |
| 3 | value | số hoặc bộ số | giá trị, theo đơn vị tiện dụng của bảng | ngoài miền hợp lệ (§2.15.2) ⇒ E-HAZ-001 |
| 4 | unit | chuỗi | đơn vị tiện dụng | khớp bảng tham số |
| 5 | label | enum U, T, W, C hoặc tổ hợp (T/U, W/U) | nhãn nguồn | thiếu ⇒ E-HAZ-001 |
| 6 | evidence | mã EV hoặc rỗng | chứng cứ ở [14] | bắt buộc nếu nhãn chứa W |
| 7 | approved_by | định danh người hoặc AI | người duyệt khi giá trị khác mặc định của tài liệu | bắt buộc nếu khác mặc định (§2.12.4) |

**IM theo tài sản (`DAT-HAZ-03`).** Bản ghi *thưa*: chỉ tài sản có ít nhất một IM khác giá trị nền mới có bản ghi.

| # | Trường | Kiểu và đơn vị | Ý nghĩa | Kiểm |
|---|---|---|---|---|
| 1 | k | số nguyên ≥ 0 | bước | — |
| 2 | asset_id | số nguyên | tài sản trong sổ đăng ký (§3) | tồn tại |
| 3 | v10_ms | số thực ≥ 0 (m/s) | gió trung bình mặt đất | hữu hạn, ≥ 0 (E-HAZ-003) |
| 4 | vg_ms | số thực ≥ 0 (m/s) | gió giật | ≥ v10_ms |
| 5 | pga_g | số thực ≥ 0 (g) | gia tốc nền đỉnh | hữu hạn, ≥ 0 |
| 6 | flt | {0, 1} | chỉ báo sự cố kỹ thuật | — |
| 7 | t_air_c | số thực (°C) | nhiệt độ sau hiểm họa tại tài sản | trong $[-50,\ 70]$ |
| 8 | degraded | boolean | bậc suy giảm khác L0 (§2.14.1) | — |
| 9 | src_events | danh sách event_id | các sự kiện tạo ra giá trị lớn nhất | không rỗng khi IM khác nền |

**Đối tượng bão (`DAT-HAZ-04`).**

| # | Trường | Kiểu và đơn vị | Ý nghĩa |
|---|---|---|---|
| 1 | event_id | số nguyên | sự kiện TYP chứa đối tượng |
| 2 | t_ca_s | số thực (s) | thời điểm tới gần nhất |
| 3 | d_off_m | số thực (m) | độ lệch tới gần nhất; dương nếu điểm tham chiếu ở bên phải hướng đi |
| 4 | psi_deg | số thực $[0,\ 360)$ (độ) | hướng di chuyển (hướng tới), đo từ bắc theo chiều kim đồng hồ |
| 5 | c_ms | số thực > 0 (m/s) | tốc độ tịnh tiến |
| 6 | t_l_s | số thực (s) | thời điểm đổ bộ $t_L$ |
| 7 | dp_pa, rm_m, b | Pa > 0; m > 0; $[1,\ 2.5]$ | độ thiếu hụt áp, bán kính gió cực đại, hệ số dạng Holland tại $t_L$ |
| 8 | decay | $(R,\ V_b,\ \alpha)$ với $V_b$ (m/s), $\alpha$ (1/s) | suy yếu trên đất liền |
| 9 | fs, g | số thực > 0 | hệ số quy về gió mặt đất, hệ số giật |
| 10 | rain | $(R_0,\ r_R)$ với $R_0$ (mm/h), $r_R$ (m) | tham số mưa bão |
| 11 | lat_deg | số thực (độ) | vĩ độ cho lực Coriolis |

**Mẫu mực nước sông (`DAT-HAZ-05`).**

| # | Trường | Kiểu và đơn vị | Ý nghĩa |
|---|---|---|---|
| 1 | event_id | số nguyên | sự kiện RIV |
| 2 | t_start_s | số thực (s) | thời điểm mực rời mực nền |
| 3 | hb_m, hp_m | số thực (m) | mực nền và đỉnh; yêu cầu $H_p\ge H_b+0.05$ m (kẹp §2.11) |
| 4 | tp_s | số thực > 0 (s) | thời gian dâng |
| 5 | beta | số thực > 0 | số mũ dạng |
| 6 | levels_m | $(BĐ1,\ BĐ2,\ BĐ3)$ | mức báo động |
| 7 | datum_ref | chuỗi | mốc cao độ của trạm (U) |

**Bảng mức lặp (`DAT-HAZ-06`).**

| # | Trường | Kiểu | Ý nghĩa |
|---|---|---|---|
| 1 | hazard | enum RAIN, RIV | loại |
| 2 | duration_min | số thực hoặc null | thời lượng (RAIN); null với RIV |
| 3 | t_yr | số thực ≥ 1 | chu kỳ lặp |
| 4 | q | $\{0.025,\ 0.5,\ 0.975\}$ | phân vị bất định |
| 5 | value | số thực | mm (RAIN) hoặc m (RIV) |
| 6 | fit | $(\text{method},\ n_{\mathrm{rec}},\ B_{\mathrm{boot}})$ | phương pháp (LMOM), số năm số liệu, số mẫu bootstrap |
| 7 | label | enum | nhãn nguồn (mặc định U) |

#### 2.12.2 Độ phân giải, nguồn ứng viên và xử lý khi thiếu

HAZ **không bù dữ liệu thiếu bằng số bịa**: thiếu tham số lúc nạp ⇒ từ chối (E-HAZ-001); thiếu đầu vào WX lúc chạy ⇒ thang suy giảm (§2.14.1). Cột “nguồn ứng viên” chỉ là hướng tìm, **chưa kiểm** (U); chưa có tệp dữ liệu thật nào được nạp.

| # | Dữ liệu | Độ phân giải | Nguồn ứng viên (U) | Dùng cho | Khi thiếu |
|---|---|---|---|---|---|
| 1 | chuỗi cực trị năm của mưa 24 h | năm; điểm trạm | trạm khí tượng Hà Nội (EV-051 nêu hai trạm Láng và Hà Đông) | GEV (§2.4) | giữ chỗ minh họa #1–#3, nhãn U |
| 2 | mực nước sông Hồng tại Long Biên | giờ (U); điểm | số liệu thủy văn quốc gia | GEV đỉnh lũ và mẫu đường lũ (§2.5) | giữ chỗ Gumbel #14 và mẫu #10–#12 |
| 3 | quỹ đạo và cường độ bão | 3–6 giờ (U); điểm | kho quỹ đạo tốt nhất quốc tế (ví dụ IBTrACS: tồn tại, nội dung chưa kiểm) | phân bố tham số bão (§2.6) | giữ chỗ #16–#30 |
| 4 | nhiệt độ và độ ẩm | giờ; điểm | chuỗi nền do WX cấp | $T_{bg}$, $RH_{bg}$ (§2.7) | thang suy giảm (§2.14.1) |
| 5 | nguy cơ địa chấn | lưới hoặc điểm | PSHA đã công bố (EV-048) | neo CURVE (§2.8) | chế độ DIRECT |
| 6 | sổ đăng ký tòa nhà và công năng | tĩnh; điểm | tổng hợp hoặc nguồn mở (ADR-050) | chọn tòa nhà bắt lửa (§2.9) | trọng số đều |
| 7 | tốc độ hỏng thiết bị | tĩnh | tài liệu độ tin cậy đã công bố | FLT (§2.10) | giữ chỗ #57–#59 |

#### 2.12.3 Tổng hợp `DAT-PRM-18` và thống kê nhãn

Bảng tham số của §2.4–§2.11 và §2.13 đánh số liên tục #1–#70; `DAT-PRM-18` là hợp của chúng, mỗi dòng mang một nhãn. Thống kê nhãn (kiểm bằng script đọc các bảng, C):

| # | Mục | Dòng | Số dòng | U | T | W | hỗn hợp |
|---|---|---|---|---|---|---|---|
| 1 | RAIN §2.4 | 1–9 | 9 | 9 | 0 | 0 | 0 |
| 2 | RIV §2.5 | 10–15 | 6 | 5 | 0 | 1 | 0 |
| 3 | TYP §2.6 | 16–30 | 15 | 13 | 1 | 0 | 1 (dòng 19: T/U) |
| 4 | HEAT §2.7 | 31–40 | 10 | 8 | 1 | 0 | 1 (dòng 39: W/U) |
| 5 | EQK §2.8 | 41–49 | 9 | 7 | 0 | 2 | 0 |
| 6 | FIRE §2.9 | 50–56 | 7 | 6 | 1 | 0 | 0 |
| 7 | FLT §2.10 | 57–59 | 3 | 3 | 0 | 0 | 0 |
| 8 | khí hậu và phức hợp §2.11 | 60–62 | 3 | 2 | 1 | 0 | 0 |
| 9 | cảnh báo và STRESS §2.13 | 63–70 | 8 | 6 | 2 | 0 | 0 |
| 10 | tổng | 1–70 | 70 | 59 | 6 | 3 | 2 |

Không có dòng nào mang nhãn C: C là nhãn của *kết quả tính*, không phải của đầu vào. **59 trên 70 dòng (84.3 %) là U** và 2 dòng hỗn hợp có phần U; do đó mọi run mặc định của HAZ phải ghi “chưa hiệu chỉnh” (§2.0).

#### 2.12.4 Gỡ nhãn U

| # | Chuyển nhãn | Điều kiện bắt buộc |
|---|---|---|
| 1 | U → W | có nguồn công bố hoặc số liệu chính thức đã đọc được; ghi mã EV và cách trích ở [14] |
| 2 | U → T | công thức hoặc hằng số sách giáo khoa; ghi sách hoặc bài báo gốc; kiểm lại bằng script |
| 3 | U → C | giá trị là kết quả hiệu chỉnh từ dữ liệu đã nạp: đủ số mẫu tối thiểu, khoảng tin cậy, chẩn đoán khớp; ghi script và tệp kết quả |
| 4 | mọi chuyển nhãn | ADR mới (số kế tiếp), cập nhật `DAT-HAZ-01`, trường approved_by, chạy lại TST-HAZ-01…06; người hoặc AI duyệt theo AGENTS_RULES |

### 2.13 Sự kiện, API, lỗi và quy tắc STRESS

#### 2.13.1 Sự kiện (SPT mục 8)

HAZ **không nhận** EVT từ module khác (module ngoài mọi vòng, §1.6); đầu bước nó chỉ đọc nhật ký sự kiện chèn của API-HAZ-03. Hai EVT phát ra ở bước commit của slot 3.5; module ở slot sau thấy trong **cùng bước** (ADR-041).

| # | ID | Tên | Điều kiện phát | Tải trọng | Bên nhận |
|---|---|---|---|---|---|
| 1 | EVT-HAZ-01 | HAZARD_PHASE_CHANGED | một sự kiện hiểm họa đổi pha: STARTED, PEAK, ENDED | event_id, type, phase, t, stress, t_eq_yr | EMG, STR, REP |
| 2 | EVT-HAZ-02 | ALERT_LEVEL_CROSSED | một đại lượng vượt hoặc rời một mức cảnh báo (bảng dưới) | kind, level, direction (UP hoặc DOWN), value, t, n | EMG, STR, REP |

**Pha PEAK theo loại.** RAIN: $t_{\mathrm{start}}+r_{\mathrm{peak}}\,d$; RIV: $t_{\mathrm{start}}+t_p$; TYP: $t_{CA}$; HEAT: $t_s+\rho_h$ (đầu bình nguyên); EQK, FIRE, HMT, FLT: STARTED, PEAK và ENDED cùng một bước. **Tính duy nhất khi phát lại:** khóa phát là (event_id, phase) cho EVT-HAZ-01 và (kind, level, direction, n) cho EVT-HAZ-02, với $n$ đếm từ 0 các lần vượt của cùng (kind, level, direction); phát lại cùng bảng sự kiện cho cùng chuỗi khóa.

| # | kind | Mức | Giá trị | Nhãn | Trễ |
|---|---|---|---|---|---|
| 1 | RIV_BD | 1, 2, 3 | $H=9.5,\ 10.5,\ 11.5$ m | W2 (EV-036) | $h_H=0.05$ m (U) |
| 2 | HEAT_DAYS | 2, 3 | số ngày liên tiếp có $T_{\max}\ge T_{\mathrm{cls}}$ đạt 2, 3 | U (EV-058 chỉ nêu “2–3 ngày”) | không: rời mức khi chuỗi ngày đứt |
| 3 | HEAT_HI | 1, 2 | $HI=39.4$ và $51.7$ °C | T (NWS) | $h_{HI}=0.5$ °C (U) |

Quy tắc trễ: UP khi giá trị $\ge$ mức; DOWN khi giá trị $<$ mức $-$ trễ. Trễ chống rung quanh ngưỡng (một đường mực nước dao động ±0.02 m quanh BĐ2 chỉ phát một cặp UP, DOWN chứ không phát hàng chục).

#### 2.13.2 API (SPT mục 8)

Đường dẫn, phương thức HTTP và lược đồ lỗi do [01] sở hữu; bảng chỉ nêu ngữ nghĩa và quyền.

| # | ID | Mục đích | Loại | Quyền tối thiểu | Tải trọng chính |
|---|---|---|---|---|---|
| 1 | API-HAZ-01 | liệt kê bảng sự kiện chốt kèm băm SHA-256 và nhãn nguồn | đọc | ROLE-VIEWER | event_id, type, source, t_start_s, duration_s, t_eq_yr, stress, provenance, hash |
| 2 | API-HAZ-02 | truy vấn IM theo tài sản và khoảng thời gian; truy vấn bảng mức lặp `DAT-HAZ-06` | đọc | ROLE-ANALYST (IM theo tài sản); ROLE-VIEWER (bảng mức lặp) | asset_id hoặc điểm; khoảng $[t_a,\ t_b]$; bản ghi `DAT-HAZ-03` hoặc `DAT-HAZ-06` |
| 3 | API-HAZ-03 | chèn một sự kiện hiểm họa giữa run | ghi | ROLE-PLANNER | bản ghi `DAT-HAZ-02` không có event_id; trả event_id; `t_start_s` $\ge$ thời điểm bước kế tiếp |

Yêu cầu của API-HAZ-03 đi qua đúng các kiểm tra như lúc nạp (E-HAZ-001, E-HAZ-002, E-HAZ-004); mỗi lần chèn ghi nhật ký (người hoặc AI, vai trò, thời điểm đồng hồ, bản ghi), và phát lại dùng nhật ký này (ADR-042).

#### 2.13.3 Mã lỗi (SPT mục 11)

| # | ID | Điều kiện | Thời điểm | Hành động | Bí danh |
|---|---|---|---|---|---|
| 1 | E-HAZ-001 | tham số ngoài miền hợp lệ hoặc thiếu nhãn: $\xi\notin[-0.5,\ 0.5]$; $\sigma\le0$; $\Delta p\le0$; $B\notin[1,\ 2.5]$; $R_m\le0$; $H_p\le L$ khi tính thời gian vượt mức $L$ (§2.5); GMPE bật mà thiếu bảng (§2.8); $\int\dot m_s\,dt>M_0$ (§2.9); $\theta<1$; $\lambda\le0$; $\beta\notin[0,\ 1]$ | nạp; API-HAZ-03 | từ chối, trả danh sách tham số sai | E-VAL-002 khi gặp ở bước chạy |
| 2 | E-HAZ-002 | lịch sự kiện không hợp lệ: loại lạ; `t_start_s` ngoài khoảng chạy; `event_id` trùng; thiếu cờ `stress` bắt buộc; băm không khớp khi phát lại | nạp; phát lại | từ chối; không chạy | — |
| 3 | E-HAZ-003 | IM không hữu hạn, âm hoặc vi phạm điều kiện kiểm §2.15.1 | bước | dừng bước, giữ trạng thái cũ, ghi chẩn đoán (event_id, asset_id, giá trị) | E-VAL-002 |
| 4 | E-HAZ-004 | khóa số ngẫu nhiên sai: hai lớp trùng băm 4 byte; khóa không khớp bảng §2.3; dùng đồng thời lớp đơn và lớp cặp copula cho cùng một sự kiện | nạp | từ chối | — |

#### 2.13.4 Quy tắc STRESS tổng hợp và tham số cảnh báo

`stress` là **nhãn của cường độ**, không phải dự báo (ADR-047, NB-18). Với sự kiện SCN, tác giả kịch bản có thể đặt `stress` = true; **không** được đặt false khi quy tắc dưới cho true (E-HAZ-002).

| # | Loại | Điều kiện `stress` = true | Ví dụ (C, `calc20e`; tham số giữ chỗ) |
|---|---|---|---|
| 1 | RAIN | $T_{\mathrm{eq}}>T_{\mathrm{cal,max}}$ ($=2N_{\mathrm{rec}}=120$ năm) hoặc tham số ngoài miền hiệu chuẩn | $1.5\,x_{10}$: 78.1 năm ⇒ false; $1.7\,x_{10}$: 161.7 năm ⇒ true |
| 2 | RIV | $T_{\mathrm{eq}}(H_p)>2N_{\mathrm{rec},H}$ với Gumbel giữ chỗ (9.52, 0.60), tức $H_p>12.39$ m | 11.3 m: 19.9 năm ⇒ false; 12.0 m: 62.9 năm ⇒ false; 12.8 m: 237.2 năm ⇒ true |
| 3 | TYP | $V_{\max,0}>V_{\mathrm{stress}}$ hoặc $(\Delta p,\ R_m,\ B)$ ngoài khoảng #17–#19 | ba bão vàng của §2.3: 42.71, 49.04, 54.70 m/s ⇒ false, false, true |
| 4 | HEAT | $\max T_{\mathrm{haz}}>T_{\mathrm{rec}}$ hoặc $T_w\ge T_{w,\mathrm{lim}}$ | $A=6$ K: $T_{\max}=42.0$ °C không vượt $T_{\mathrm{rec}}=42.0$; $T_w=31.2$ °C ⇒ false |
| 5 | EQK | $T_{\mathrm{eq}}(a_{\mathrm{ref}})>T^{\mathrm{EQ}}_{\mathrm{cal,max}}$ | CURVE: $a(2475\ \text{năm})=0.238$ g, $a(9975\ \text{năm})=0.356$ g; $a_{\mathrm{ref}}=0.13$ g (474.6 năm) ⇒ false |
| 6 | FIRE, HMT, FLT | không có quy tắc cường độ: GEN không đặt cờ; SCN do tác giả đặt | — |
| 7 | phức hợp (copula) | $T_{\mathrm{AND}}>T_{\mathrm{cal,max}}$ của cặp | (mưa 100 năm, đỉnh lũ 100 năm), $\theta=2$: 169.9 năm ⇒ true |

**Tham số cảnh báo và STRESS (tiếp `DAT-PRM-18`).**

| # | Ký hiệu | Ý nghĩa | Mặc định | Đơn vị | Nhãn |
|---|---|---|---|---|---|
| 63 | $h_H$ | trễ của mức báo động sông | 0.05 | m | U |
| 64 | $h_{HI}$ | trễ của mức chỉ số nhiệt | 0.5 | °C | U |
| 65 | $\theta_{HI,2}$ | mức chỉ số nhiệt thứ hai (“cực kỳ nguy hiểm”, 125 °F) | 51.7 | °C | T (NWS) |
| 66 | $T_{\mathrm{cls}}$ | ngưỡng nhiệt cao nhất ngày của hàm phân loại kiểu cấp 2 | 37 | °C | U (EV-058) |
| 67 | $T_{w,\mathrm{lim}}$ | giới hạn sinh lý của nhiệt kế ướt | 35 | °C | T (Sherwood và Huber 2010) |
| 68 | $V_{\mathrm{stress}}$ | ngưỡng STRESS của gió cực đại không Coriolis; $\approx1.2\times41.11$ m/s $=49.3$ (C, từ cận trên 148 km/h của EV-039) | 50 | m/s | U |
| 69 | $T^{\mathrm{EQ}}_{\mathrm{cal,max}}$ | giới hạn chu kỳ lặp của miền hiệu chuẩn cho động đất (EV-048 liệt kê tới 9975 năm) | 2475 | năm | U |
| 70 | $N_{\mathrm{rec},H}$ | số năm số liệu đỉnh lũ (cho $T_{\mathrm{cal,max}}$ của RIV) | 60 | năm | U |

### 2.14 Suy giảm, lưỡng dụng và tích hợp

#### 2.14.1 Suy giảm (SPT mục 11)

HAZ không có nút φ nên không có φ để suy giảm. Thang §1.12 áp dụng cho **đầu vào WX** và cho nhãn `degraded` của đầu ra. Xuống bậc ngay; lên bậc sau $N_{\mathrm{hys}}=3$ bước khỏe liên tiếp.

| # | Bậc | Điều kiện | Hành vi của HAZ | Đầu ra bị ảnh hưởng |
|---|---|---|---|---|
| 1 | L0 | WX đủ ở bước $k$ | đầy đủ | — |
| 2 | L1 | WX thiếu không quá $N_{\mathrm{stale}}=5$ bước liên tiếp | giữ bậc không $R_{bg}$, $T_{bg}$, $RH_{bg}$, $V_{bg}$ của bước đủ gần nhất | cờ `degraded` ở `DAT-HAZ-03`; cạnh 11 (thành phần gió nền), 12, 13, 16 |
| 3 | L2 | thiếu quá $N_{\mathrm{stale}}$ bước, kịch bản có chuỗi nền `bg_series` | dùng `bg_series`; HAZ vẫn phát sự kiện tường minh và GEN; Cortex đóng băng học | như L1 |
| 4 | L3 | thiếu và không có chuỗi nền | đại lượng phụ thuộc WX ($HI$, $T_w$, $E_h$, $m_P$, $m_W$, $d_P$, gió nền) = null kèm lý do; cạnh 12, 13, 16 gắn INVALID_FOR_DECISION; Cortex bị chặn | các đại lượng chỉ phụ thuộc bảng sự kiện ($H$, PGA, FLT, gió bão $f_sV$) vẫn hợp lệ |

Không bao giờ thay đại lượng thiếu bằng giá trị mặc định “không có hiểm họa” mà không đánh dấu (nguyên tắc §1.12). Lỗi lúc nạp (E-HAZ-001, E-HAZ-002, E-HAZ-004) làm run **không khởi động**; không có chế độ suy giảm cho lỗi nạp.

#### 2.14.2 Lưỡng dụng và quyền xem (SPT mục 13)

| # | Nội dung | Quy tắc | Căn cứ |
|---|---|---|---|
| 1 | dữ liệu hạ tầng trọng yếu | HAZ chỉ nhận sổ đăng ký tài sản tổng hợp hoặc nguồn mở | ADR-050, NB-17 |
| 2 | IM theo tài sản | chỉ ROLE-ANALYST trở lên (API-HAZ-02); bảng mức lặp xem được ở ROLE-VIEWER | AGENTS_RULES |
| 3 | chèn sự kiện | chỉ ROLE-PLANNER trở lên; ghi nhật ký người hoặc AI, vai trò, thời điểm | ADR-050 |
| 4 | kịch bản tấn công có chủ ý | không sinh trong HAZ (§2.1, loại trừ 4) | ADR-050, NB-17 |
| 5 | rò rỉ hóa chất (HMT) | chỉ lớp vật liệu chung và tồn lượng giả định; không dùng tồn lượng thật của cơ sở có tên | ADR-050 |
| 6 | bất định của mức lặp | luôn công bố cùng $q=0.025$ và $q=0.975$ để tránh ngộ nhận độ chính xác | §2.4 |
| 7 | cờ STRESS | bắt buộc hiển thị trong mọi báo cáo; không bao giờ mang nhãn dự báo | ADR-047, NB-18 |

#### 2.14.3 Hợp đồng module và tích hợp (SPT mục 14)

Nội dung quy phạm chép lại cho [10] (tài liệu chủ).

| # | Trường | Giá trị |
|---|---|---|
| 1 | module | MOD-HAZ, chủ ghi duy nhất của `DAT-HAZ-03` đến `DAT-HAZ-06` và của mực nước $H$ (INV-04) |
| 2 | phiên bản hợp đồng | 1.0.0 (đổi cột tải trọng ⇒ tăng minor; đổi ngữ nghĩa ⇒ tăng major) |
| 3 | slot, nhịp, pha | 3.5; 60 s; P11 |
| 4 | trạng thái đầu vào | cạnh 6 (SCN), cạnh 7 (WX: $R$, $T$, $RH$, $V_{bg}$); tĩnh: sổ đăng ký tài sản, hình học sông, vùng phục vụ, hệ chiếu ([08]) |
| 5 | trạng thái đầu ra | cạnh 10–16 (§2.2.3); `DAT-HAZ-03`; thống kê cửa sổ (§2.2.5) |
| 6 | sự kiện phát và nhận | phát EVT-HAZ-01 và EVT-HAZ-02; không nhận EVT |
| 7 | thứ tự cập nhật | sau SCN (2) và WX (3); trước HYD (4), VUL (4.5), PWR (5), WTR (5.3), EMG (12.5), AIR (13), HLT (14.3); không tạo vòng (INV-20) |
| 8 | đơn vị | SI; ngoại lệ có chuyển đổi: PGA theo g, mực sông theo m (mốc trạm), độ sâu mưa theo mm |
| 9 | lỗi và suy giảm | E-HAZ-001 đến E-HAZ-004; thang §2.14.1 |
| 10 | số ngẫu nhiên | 29 lớp khóa (§2.3); seed là của run |
| 11 | tái lập | băm SHA-256 của bảng sự kiện ghi vào manifest chạy (ADR-042) |

**Việc PLAN phải có cho HAZ.** Mã tác vụ do PLAN cấp; cổng đóng pha P11 do PLAN gán khi PLAN được viết.

| # | Việc | Phụ thuộc | Nghiệm thu |
|---|---|---|---|
| 1 | thư viện hàm thuần: GEV, mức lặp, L-moment, Lambert, Holland, suy yếu, Stull, chỉ số nhiệt, $t^2$, hệ số $\beta$, copula | — | TST-HAZ-01…05 |
| 2 | mô-đun khóa số ngẫu nhiên của HAZ: 29 lớp, vectơ vàng, kiểm băm phân biệt | 1 | TST-HAZ-06 |
| 3 | bộ nạp và kiểm bảng sự kiện, băm, sinh `DAT-HAZ-01` | 2 | E-HAZ-001, E-HAZ-002, E-HAZ-004 |
| 4 | bộ sinh GEN (lịch chốt) cho tám loại và cặp copula | 2, 3 | TST-HAZ-05, TST-HAZ-06 |
| 5 | `HAZ_STEP`, IM theo tài sản (vector hóa), thống kê cửa sổ, kiểm hữu hạn | 1, 3 | E-HAZ-003; độ phức tạp §2.2.4 |
| 6 | bộ chuyển cạnh 6, 7, 10–16; EVT-HAZ-01, EVT-HAZ-02 | 5 | TST-SPF-02 |
| 7 | hàm `rain_profile` và `typhoon_rain` cho WX (không có cạnh); kiểm không tạo vòng | 1 | INV-20 |
| 8 | API-HAZ-01…03 và kiểm quyền | 3 | kiểm hợp đồng API ở [01] |

### 2.15 Kiểm thử, miền hợp lệ và mục U

#### 2.15.1 Điều kiện kiểm của HAZ

Bất biến mới chỉ được thêm ở [02 §13] (§1.10, bước 6). HAZ dùng INV-04 (chủ ghi duy nhất), INV-15 (thông lượng qua biên sông là số hạng ngoại sinh, §2.5) và INV-20 (đồ thị cùng bước là DAG, HAZ không tạo vòng), cộng tám điều kiện kiểm cục bộ:

| # | Điều kiện | Áp dụng | Khi sai |
|---|---|---|---|
| 1 | mọi IM hữu hạn và $\ge0$ | mỗi bước | E-HAZ-003 |
| 2 | $H(t)\ge H_b$ và đơn đỉnh | RIV, mỗi bước | E-HAZ-003 |
| 3 | $V(r)\ge0$ và $V(r)\to0$ khi $r\to0$ | TYP | E-HAZ-003 |
| 4 | $T_w-T\le0.8$ K (sai số Stull đo được tối đa +0.75 K) | HEAT | E-HAZ-003 |
| 5 | $E_h$ không giảm theo thời gian | HEAT | E-HAZ-003 |
| 6 | $\dot Q$ không giảm cho tới khi chạm $\dot Q_{\max}$ | FIRE | E-HAZ-003 |
| 7 | đơn điệu theo cường độ: $x_T$ tăng theo $T$; $E_h$ tăng theo $A$ (38.2, 284.2, 761.6, 1567.5 °C·h ứng $A=0,2,4,6$ K) | kiểm thử | TST-HAZ-01, TST-HAZ-04 |
| 8 | tất định: cùng seed, kịch bản và tham số cho cùng bảng sự kiện (băm bằng nhau) | nạp và phát lại | E-HAZ-002 |

#### 2.15.2 Bảng hợp lệ (SPT mục 12)

| # | Mô hình (mục) | Miền hợp lệ | Kết quả đã kiểm (C) | Hạn chế đã biết | Nhãn | Kiểm |
|---|---|---|---|---|---|---|
| 1 | GEV và mức lặp (§2.4) | $\xi\in[-0.5,\ 0.5]$; $\sigma>0$; $T\le T_{\mathrm{cal,max}}$ | $F(x_{100})=0.99$ tới $10^{-12}$ | mức lặp lớn từ mẫu nhỏ rất bất định: độ rộng tương đối 0.61 ở $n=60$ | T | TST-HAZ-01 |
| 2 | ước lượng L-moment (§2.4) | $n\ge30$ | lệch trung vị −3.5 % ($n=30$) đến 0.0 % ($n=1000$) | lùi về Gumbel khi không có nghiệm | T | TST-HAZ-01 |
| 3 | tỉ số độ sâu theo IDF (§2.4) | $d\in[10,\ 1440]$ phút | khớp bảng ±0.0005 | tham số minh họa; hệ số TCVN 7957:2008 chưa kiểm | U | TST-HAZ-01 |
| 4 | mẫu Gamma của mực nước (§2.5) | một đỉnh; $\beta>0$; $t_p>0$; $H_p>H_b$ | Lambert so với chia đôi: $2.0\times10^{-13}$ giờ | không mô tả lũ nhiều đỉnh | T | TST-HAZ-02 |
| 5 | Gumbel đỉnh lũ giữ chỗ (§2.5) | tham số (9.52, 0.60) | mức 20 năm ≈ 11.3 m (neo thô EV-037) | không phải thống kê Hà Nội | U | TST-HAZ-02 |
| 6 | gió Holland (§2.6) | $r>0$; $B\in[1,\ 2.5]$; $\Delta p>0$ | đỉnh 43.99 m/s tại 38.5 km (Coriolis) | đối xứng; không có bất đối xứng do tịnh tiến; quy gió mặt đất bằng $f_s$ (U) | T | TST-HAZ-03 |
| 7 | suy yếu Kaplan–DeMaria (§2.6) | $t\ge t_L$ | khớp bảng ±0.05 m/s | hằng số $(R,V_b,\alpha)$ là U | T và U | TST-HAZ-03 |
| 8 | nhiệt kế ướt Stull (§2.7) | $T\in[20,\ 45]$ °C, $RH\in[20,\ 95]$ % (lưới đã kiểm) | sai lệch $[-0.34,\ +0.75]$ K, rms 0.27 K | ngoài lưới phải kiểm lại | T | TST-HAZ-04 |
| 9 | chỉ số nhiệt NWS (§2.7) | nhánh hồi quy khi $\tfrac12(HI_s+T_F)\ge80$ | ba ví dụ °F và ba ví dụ °C khớp | hiệu chỉnh cho điều kiện Hoa Kỳ | T | TST-HAZ-04 |
| 10 | phơi nhiễm $E_h$ (§2.7) | $\theta_{HI}=39.4$ °C | tăng phi tuyến: gấp 7.4, 19.9, 41.0 lần | ánh xạ liều sang tử vong là việc của HLT | C | TST-HAZ-04 |
| 11 | đường nguy cơ CURVE (§2.8) | $a\in[0.03,\ 0.5]$ g | KS 0.00289 (ngưỡng 0.00304) | độ dốc $k$ là U | U | TST-HAZ-05 |
| 12 | Gutenberg–Richter cắt cụt (§2.8) | $m\in[4.5,\ 7.5]$ | KS 0.0016 (ngưỡng 0.0030) | chế độ GMPE tắt | T | TST-HAZ-05 |
| 13 | Poisson và tăng trưởng $t^2$ (§2.9) | $\dot Q\le\dot Q_{\max}$ | khoảng cách trung bình 1.8258 so với 1.8250 ngày | đường cháy tự do, không dập | T | TST-HAZ-05 |
| 14 | hệ số $\beta$ (§2.10) | cặp linh kiện; tốc độ không đổi | giải tích $2.8526\times10^{-3}$, Monte Carlo $2.8805\times10^{-3}$ | không xét kiểm thử xen kẽ và nhóm hơn hai | T | TST-HAZ-05 |
| 15 | copula Gumbel và bộ lấy mẫu (§2.11) | $\theta\ge1$; hai biên | xác suất vượt chung 0.00588 so với 0.005887; $\tau=0.502$ | chỉ có phụ thuộc đuôi trên; rủi ro mô hình ×2.15 | T | TST-HAZ-05 |
| 16 | dịch khí hậu Clausius–Clapeyron (§2.11) | $\Delta T\le4$ K | $F(1)=1.0700$ … $F(4)=1.3108$ | ngoài khoảng là ngoại suy; áp cho cực trị mưa là giả định | T | TST-HAZ-01 |
| 17 | khóa số ngẫu nhiên (§2.3) | 29 lớp | vectơ vàng khớp; băm phân biệt | phụ thuộc phiên bản NumPy | C | TST-HAZ-06 |

#### 2.15.3 Kiểm thử của HAZ (SPT mục 9)

Mọi dung sai thống kê lấy bằng 4 sai số chuẩn của chính phép kiểm (C, `calc20e`), không chọn tay.

| # | ID | Phạm vi | Nội dung kiểm | Dung sai | Nhãn |
|---|---|---|---|---|---|
| 1 | TST-HAZ-01 | RAIN, khí hậu | $F(x_T)=1-1/T$ với $T\in\{2,5,10,25,50,100,200,500\}$; bảng $x_T$, $z(T)$, $T_{\mathrm{eq}}$ của §2.4; tỉ số IDF; bảng $F(\Delta T)$ và bảng dịch khí hậu §2.11; nghiên cứu lấy mẫu L-moment (seed 20261028, R = 3000, SciPy 1.18.1) | định danh $10^{-12}$; $x_T$ ±0.05 mm; $T_{\mathrm{eq}}$ ±0.05 năm; tỉ số IDF ±0.0005; $F$ ±0.00005; độ rộng tương đối ở $n=60$ trong $[0.55,\ 0.67]$ (quan sát 0.61) | C |
| 2 | TST-HAZ-02 | RIV | $s(t_p)=1$; $s$ tăng ngặt trước $t_p$, giảm ngặt sau; nghiệm đóng Lambert so với chia đôi; bảng giờ vượt BĐ ba đỉnh; bảng Gumbel; chu kỳ lặp BĐ1, BĐ2, BĐ3 (1.55, 5.64, 27.62 năm); $x_{120}=12.39$ m | $s(t_p)=1$ tới $10^{-15}$; Lambert so với chia đôi $\le10^{-9}$ giờ; giờ ±0.05; $x_T$ ±0.005 m | C |
| 3 | TST-HAZ-03 | TYP | bảng $V(r)$; đỉnh thực 43.99 m/s tại 38.5 km; $V\to0$; bảng $V_{\max,0}(\Delta p,B)$; bảng hiệu chỉnh EV-039; bảng suy yếu; ví dụ đường đi thẳng; khứ hồi $B=\rho_a eV^2/\Delta p$ | $V$ ±0.01 m/s; vị trí đỉnh ±0.1 km; $\Delta p$ ±0.05 hPa; suy yếu ±0.05 m/s | C |
| 4 | TST-HAZ-04 | HEAT | lưới Stull so với tâm lý ẩm: sai lệch nhỏ nhất $\ge-0.40$, lớn nhất $\le+0.80$, rms $\le0.30$ K; bốn điểm $T_w$; ví dụ HI; bảng phơi nhiễm và chuỗi ngày (5, 5, 6); tỉ số 7.4, 19.9, 41.0; tỉ số nước 1.0845 và 1.0974; 4.304 GW và 43.0 MW | $T_w$ ±0.01 K; HI ±0.1; $E_h$ ±0.1 °C·h; chuỗi ngày chính xác; tỉ số ±0.05; tỉ số nước ±0.0001; GW và MW ±0.001 | C |
| 5 | TST-HAZ-05 | bộ sinh ngẫu nhiên | CURVE: KS và tỉ lệ vượt 0.13 g; Gutenberg–Richter: KS và trung bình; Poisson: khoảng cách trung bình; hệ số $\beta$: Monte Carlo so với giải tích; copula: xác suất vượt chung, $\tau$, bảng $T_{\mathrm{AND}}$ | KS $\le0.00304$ ($N=2\times10^5$); tỉ lệ vượt trong ±0.0014 quanh 0.02472; G–R KS $\le0.0030$, trung bình ±0.01 quanh 4.9313; Poisson ±0.9 %; $\beta$ trong $1.07\times10^{-4}$ quanh $2.8526\times10^{-3}$ ($N=4\times10^6$); copula trong $1.09\times10^{-4}$ quanh 0.005887 ($N=8\times10^6$); $\tau$ ±0.02; $T_{\mathrm{AND}}$ ±0.05 năm | C |
| 6 | TST-HAZ-06 | khóa và tái lập | vectơ vàng §2.3 và các bảng vàng §2.4–§2.11 (số đầu vào $u$ khớp $10^{-15}$, số đầu ra khớp chữ số đã in); 29 băm 4 byte của lớp phân biệt đôi một, 49 tên module phân biệt đôi một; thứ tự rút bất kỳ cho cùng kết quả; cùng seed cho cùng băm bảng sự kiện; đổi tham số loại A không đổi sự kiện loại B (CRN); lớp đơn và lớp cặp copula không dùng chung một sự kiện | khớp chính xác | C |

Đổi phiên bản NumPy hoặc SciPy ⇒ chạy lại TST-HAZ-01…06 và TST-SPF-05; vectơ vàng đổi chỉ qua change request (§1.7).

#### 2.15.4 Mục U của §2 (mục đóng của gói)

Mọi mục dưới đây là **VERIFY-BEFORE-USE**. Cột “dòng” là số dòng của `DAT-PRM-18`.

| # | Mục U | Dòng hoặc mục | Cần để đóng |
|---|---|---|---|
| 1 | hệ số IDF của TCVN 7957:2008 cho Hà Nội (EV-059) | §2.4, dòng 8 | văn bản tiêu chuẩn hoặc bảng hệ số đã công bố; kiểm bằng ví dụ tính tay |
| 2 | GEV mưa cực trị 24 h của Hà Nội | dòng 1–3 | chuỗi cực trị năm ≥ 30 năm tại trạm (EV-051 nêu Láng và Hà Đông); khớp L-moment; bootstrap |
| 3 | mốc cao độ trạm Long Biên và cao trình đê thiết kế | §2.5, dòng 10 | tài liệu quản lý đê điều và thủy văn |
| 4 | GEV đỉnh lũ sông Hồng | dòng 14 | chuỗi đỉnh lũ năm ≥ 30 năm |
| 5 | hình dạng đường lũ ($t_p$, $\beta$) | dòng 11–12 | các đợt lũ lịch sử có đường quá trình |
| 6 | phân bố tham số bão và tốc độ $\lambda_{\mathrm{typ}}$ | dòng 16–22, 30 | kho quỹ đạo tốt nhất quanh Hà Nội |
| 7 | hệ số gió mặt đất, giật, suy yếu | dòng 25–28 | số liệu gió trạm lúc bão Yagi và các bão khác |
| 8 | mưa bão | dòng 29 | chuỗi mưa trạm trong bão |
| 9 | ngưỡng nắng nóng cấp 1 và Quyết định 18/2021/QĐ-TTg (EV-058) | §2.7, dòng 66 | văn bản quyết định |
| 10 | kỷ lục nhiệt sau 2017 (EV-051) | dòng 39 | số liệu khí tượng thủy văn 2019–2024 |
| 11 | hệ số nhu cầu điện, nhu cầu nước và giảm công suất theo nhiệt | dòng 31–33 | chuỗi phụ tải và nhiệt theo giờ |
| 12 | độ phù hợp của chỉ số nhiệt NWS với Hà Nội | §2.7 | nghiên cứu chỉ số nhiệt vùng nhiệt đới hoặc hiệu chỉnh theo dữ liệu y tế |
| 13 | PGA theo quận, bảng GMPE đã xác minh, phổ $S_a(T_1)$ | §2.8, dòng 41–49 | bài báo gốc và bản đồ vi phân vùng |
| 14 | cháy: $p_{ig}$, trọng số tòa nhà, lớp tăng trưởng, khói, dập tắt | dòng 50–56 | thống kê cháy và sổ đăng ký tòa nhà |
| 15 | tốc độ hỏng thiết bị và hệ số $\beta$ | dòng 57–59 | số liệu độ tin cậy theo lớp thiết bị |
| 16 | họ copula và $\theta$ | dòng 62 | dữ liệu đồng thời mưa và mực sông; chạy cả hai họ (§2.11) |
| 17 | tốc độ Clausius–Clapeyron áp cho cực trị mưa Hà Nội | dòng 60–61 | nghiên cứu khí hậu khu vực |
| 18 | ngưỡng STRESS | dòng 5, 63–70 | quyết định của STR (§10) |
| 19 | tương quan không gian của phần dư động đất | dòng 49 | mô hình tương quan đã công bố |
| 20 | tam giác mùa của ngày cực trị | dòng 6, 36 | thống kê mùa của cực trị |

#### 2.15.5 Điều kiện hoàn thành §2

| # | Tiêu chí | Kết quả |
|---|---|---|
| 1 | mọi số nhãn C có script (`calc20`, `calc20b`, `calc20c`, `calc20d`, `calc20e`) và tệp kết quả | đạt |
| 2 | mọi tham số có nhãn; 70 dòng, không trùng, không thiếu số thứ tự | đạt (kiểm bằng script) |
| 3 | mọi cạnh 6, 7, 10–16 có tải trọng, ánh xạ không gian, lag = 0 và cờ suy giảm | đạt (§2.2.3, §2.14.1) |
| 4 | quy tắc STRESS cho mỗi loại | đạt (§2.13.4) |
| 5 | ID đúng khoảng: DAT-HAZ 1–6, EVT-HAZ 1–2, API-HAZ 1–3, E-HAZ 1–4, TST-HAZ 1–6; không định nghĩa ID ở tài liệu này | đạt (idlint) |
| 6 | không có mã nguồn; mdcheck 0 lỗi, 0 cảnh báo | đạt (kiểm cuối) |

**Hết §2.** Mục §3 (VUL) đọc IM của HAZ qua cạnh 11 (`DAT-HAZ-03`) và đổi chúng thành hư hại; các cạnh ra khác của HAZ do WTR (§4), PWR-X và TEL (§5), HLT (§6) và EMG (§9) nhận.
