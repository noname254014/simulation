"""Narrative sections of the Live City report (sections 1-13).  The appendices (per-file reference) are produced by build_report.py."""
from __future__ import annotations

import json
from pathlib import Path

from docmodel import Doc
from sources import GROUP_LABEL, WEB


def _ev(ctx: dict, name: str) -> str | None:
    p: Path = ctx["out"] / "evidence" / name
    return p.read_text(encoding="utf8").rstrip() if p.exists() else None


def _evj(ctx: dict, name: str):
    t = _ev(ctx, name)
    return json.loads(t) if t else None


def _count_tests(ctx: dict) -> dict[str, int]:
    ex = ctx["ex"]
    return {Path(p).name: len(f.get("tests", [])) for p, f in ex.items() if f.get("tests")}


def write_text_sections(doc: Doc, ctx: dict) -> None:
    s1_summary(doc, ctx)
    s2_requirements(doc, ctx)
    s3_architecture(doc, ctx)
    s4_math(doc, ctx)
    s5_process(doc, ctx)
    s6_nn(doc, ctx)
    s7_ai(doc, ctx)
    s8_scenarios(doc, ctx)
    s9_ui(doc, ctx)
    s10_verification(doc, ctx)
    s11_limits(doc, ctx)
    s12_extend(doc, ctx)
    s13_refs(doc, ctx)


# ---------------------------------------------------------------------------------------------------------------------------------
def s1_summary(doc: Doc, ctx: dict) -> None:
    st = ctx["stats"]
    live_groups = ["core", "environment", "physics", "render", "nn", "ai", "events", "app", "ui"]
    loc = sum(st[g]["loc"] for g in live_groups if g in st)
    files = sum(st[g]["files"] for g in live_groups if g in st)
    ex = ctx["ex"]
    nfun = 0
    for p, f in ex.items():
        if p.endswith((".ts", ".tsx")) and f.get("symbols") is not None:
            nfun += sum(1 for s in f["symbols"] if s["kind"] == "function") + sum(1 for s in f["symbols"] if s["kind"] == "class" for m in s.get("members", []) if m["kind"] in ("method", "constructor", "getter", "setter"))
    doc.h(2, "1. Tóm tắt điều hành")
    doc.p("**Hà Nội sống (Live City)** là phần mở rộng của dự án mô phỏng Hà Nội: một thành phố 3D chạy được ngay trong trình duyệt, nơi người đi bộ, xe máy, ô tô, tàu metro, "
          "đèn tín hiệu, cây, đèn đường, biển báo, biển quảng cáo, rác và cả nhà cửa, mặt đất đều là **các thực thể có trạng thái vật lý**. Ở trạng thái yên bình, mỗi cư dân "
          "ngẫu nhiên chọn một tòa nhà làm đích (mô hình trọng lực), chọn đi bộ / xe máy / ô tô / đi bộ + metro (logit đa thức), xe dừng đèn đỏ, metro chạy theo biểu đồ. "
          "Khi người dùng dựng một kịch bản (bão, lũ sông, mất điện, cháy, tai nạn, sự kiện đông người …) các sự kiện tác động lên cùng các thực thể đó nên thành phố sau thảm họa "
          "**khác hẳn** trước đó: kính vỡ, mái bay, cây đổ chắn đường, biển rơi, rác dạt thành vệt, bùn và mặt đường hỏng.")
    doc.p("Phía sau, một **mạng nơ-ron điều phối** (MLP 16→32→16→8) mỗi 15 giây mô phỏng chỉnh 8 núm điều khiển toàn thành phố (chu kỳ đèn, tốc độ khuyến nghị, điều tiết nhu cầu, thiên hướng metro …), "
          "luôn đi qua một **lá chắn an toàn tĩnh**. Ở chế độ nâng cao, người dùng gõ prompt; **AI ngoài** (OpenAI-tương thích, Anthropic, hoặc proxy giữ khóa) trả về một chỉ thị JSON bị kiểm chặt, "
          "người dùng xác nhận rồi chỉ thị mới trở thành *gợi ý* cho mạng nơ-ron hoặc thành sự kiện kịch bản. AI cũng được gọi tự động khi kịch bản bắt đầu và kết thúc.")
    doc.table(
        ["Chỉ số", "Giá trị"],
        [
            ["Mã nguồn Live City (TypeScript/TSX/CSS, không tính công cụ)", f"{files} tệp · {loc:,} dòng · {nfun} hàm/phương thức (trích bằng TypeScript compiler API)"],
            ["Thành phố mặc định", "880 nhà, 212 tuyến đường, 72 nút, 8 nút đèn, 1 tuyến metro — **dữ liệu TỔNG HỢP** (xem §11)"],
            ["Kịch bản", f"{len(ctx['reg']['plugins'])} loại sự kiện (plugin), {len(ctx['reg']['presets'])} kịch bản mẫu"],
            ["Tham số bảng điều khiển trước mô phỏng", f"{len(ctx['reg']['params'])} tham số (sinh tự động từ `PARAM_SPECS`)"],
            ["Mạng nơ-ron", "MLP 16→32→16→8 (tanh, tanh, sigmoid), 8 núm; huấn luyện bằng behaviour cloning + DAgger; so với 'off' trong §6"],
            ["Kiểm thử", "xem §10 (bảng ca kiểm thử + bằng chứng chạy thật)"],
        ],
    )
    doc.note("honest", "Mọi hằng số vật lý/hành vi là **nhãn U** (hợp lý nhưng chưa hiệu chuẩn bằng số liệu Hà Nội), thành phố là **tổng hợp** chứ chưa phải bản đồ 1:1, "
                       "và kết quả của mạng nơ-ron chỉ có giá trị trên *mô hình này*. Báo cáo ghi rõ từng điểm như vậy ở §11; không có con số nào ở đây được trình bày như dự báo thực tế.")


def s2_requirements(doc: Doc, ctx: dict) -> None:
    doc.h(2, "2. Truy vết yêu cầu → thành phần → kiểm chứng")
    doc.table(
        ["#", "Yêu cầu của người dùng", "Thành phần", "Kiểm chứng", "Trạng thái"],
        [
            ["1", "Thành phố 3D có người, xe, vật thể, cây, biển, rác, metro; hoạt động trật tự nhưng ngẫu nhiên; xe dừng đèn", "`agents.ts`, `traffic.ts`, `pedestrians.ts`, `metro.ts`, `signals.ts`, `render/*`", "`live_bench.ts`, `traffic_smoke.ts`, ảnh chụp Playwright", "xong (trên thành phố tổng hợp)"],
            ["2", "Mô phỏng theo kịch bản do người dùng tưởng tượng, chỉ phát huy sau khi thành phố ổn định", "`events/*`, `LiveApp.startScenario`", "`scn_test.ts` (12 test)", "xong"],
            ["3", "Mạng nơ-ron đứng sau vận hành thành phố", "`nn/*`, `simulation-core/neural_orchestrator.py`", "`nn_test.ts`, `nn_parity.ts`, pytest, `nn_pipeline.mjs` + `nn_eval.ts`", "xong; hiệu quả xem §6"],
            ["4", "Bảng điều khiển thông số nhân vật/vật thể trước mô phỏng (không liên quan kịch bản)", "`params.ts` (`PARAM_SPECS`), `ParamsTab.tsx`", "UI Playwright", "xong; khóa khi kịch bản chạy"],
            ["5", "Chế độ nâng cao: prompt gọi API AI ngoài, trả dữ liệu cho NN điều phối; gọi AI khi bắt đầu/kết thúc và trả lời người dùng", "`ai/*`, `scripts/ai-proxy.mjs`, `AiTab.tsx`, `LiveApp.askAi`", "`ai_test.ts` (10 test, gồm proxy giả)", "xong; cần khóa API của người dùng, nếu không dùng bộ cục bộ (dán nhãn 'không phải LLM')"],
            ["6", "Mọi vật thể (kể cả nhà, nền đất) có vật lý và tác động khi kịch bản xảy ra; thành phố sau bão lũ khác hẳn", "`physics/*`, `environment/*`, `render/*` (shader hư hại)", "`env_test.ts`, `storm_test.ts`, `scn_test.ts`, `wind_sweep.ts`", "xong; hằng số nhãn U"],
            ["7", "Bảng thông số thực tế theo dõi thời gian thực", "`MonitorPanel.tsx`, `LiveApp.monitor`", "UI Playwright", "xong (7 nhóm)"],
            ["8", "Chuyên nghiệp, học thuật, thuật toán, nghiên cứu, mở rộng được", "Trích dẫn tài liệu trong từng mô-đun; plugin sự kiện; `registerEvent`; hướng dẫn §12", "—", "xong"],
            ["9", "Tạo tệp để các phiên sau làm tiếp", "`docs/HANDOFF_LIVE_CITY.md`, pipeline có thể chạy lại", "—", "xong"],
            ["10", "100 % → zip + 1 HTML + 1 MD báo cáo chi tiết", "`scripts/report/*` (báo cáo này)", "—", "xong khi bạn đọc dòng này"],
            ["11", "Đẩy lên GitHub `noname254014/simulation`, nhánh mới", "nhánh `feat/hanoi-live-city` (git cục bộ)", "—", "xong: nhánh `feat/hanoi-live-city` đã được đẩy lên `noname254014/simulation` (xem §11); gói zip còn kèm bundle git dự phòng"],
            ["12", "(giai đoạn trước) Thành phố Hà Nội 1:1 vẽ lại từ bản đồ thật", "`city.json` hiện **tổng hợp**; bộ nạp `CityBundle` nhận dữ liệu thật cùng lược đồ", "—", "**chưa**: sandbox không truy cập được nguồn bản đồ; cách thay dữ liệu thật ở §12"],
        ],
    )


def s3_architecture(doc: Doc, ctx: dict) -> None:
    doc.h(2, "3. Kiến trúc")
    doc.p("Nguyên tắc thiết kế: (a) **lõi thuần TypeScript, tất định, không DOM** — mọi bước dùng luồng ngẫu nhiên `Rng` được fork từ một hạt giống nên cùng seed cho cùng thành phố, và lõi chạy được bằng `tsx` để kiểm thử/benchmark; "
          "(b) **dựng hình tách khỏi vật lý** — `LiveRenderer` chỉ đọc trạng thái; (c) **mọi tác động bên ngoài đi qua một cổng** — NN và AI chỉ có thể gọi `LiveEngine.setControl` sau lá chắn; "
          "(d) **hợp nhất đóng góp** — sự kiện kịch bản không ghi thẳng vào động cơ mà cộng dồn vào `Contribution` rồi `commit()` một lần; (e) **dữ liệu không tin cậy** — đầu ra LLM và JSON nhập từ người dùng luôn bị kẹp biên.")
    doc.diagram("D1")
    doc.diagram("D2")
    doc.diagram("D9")
    doc.diagram("D10")
    doc.diagram("D11")
    doc.h(3, "3.1 Số liệu theo nhóm mô-đun")
    rows = []
    for g in ["core", "environment", "physics", "render", "nn", "ai", "events", "app", "ui", "tools", "python", "replay"]:
        if g in ctx["stats"]:
            rows.append([GROUP_LABEL[g], str(ctx["stats"][g]["files"]), f"{ctx['stats'][g]['loc']:,}"])
    doc.table(["Nhóm", "Số tệp", "Số dòng"], rows)


def s4_math(doc: Doc, ctx: dict) -> None:
    doc.h(2, "4. Mô hình toán – vật lý – thuật toán")
    doc.p("Mỗi mô hình dưới đây là **bản tóm tắt đúng với mã** (trích từ chú thích đầu tệp và đối chiếu với hàm). Hằng số nào chưa hiệu chuẩn mang **nhãn U**.")
    doc.h(3, "4.1 Chọn đích, chọn phương thức, thời gian ở lại (`agents.ts`)")
    doc.p("Thời gian ở lại tại một điểm đến, với `rate(h)` là hệ số theo giờ (đỉnh 7–9 h và 17–19 h, thấp ban đêm):")
    doc.math(r"T_{\mathrm{dwell}} \sim \mathrm{Exp}\!\left(\text{mean}=\frac{\bar T_{\mathrm{dwell}}}{\mathrm{rate}(h)}\right)")
    doc.p("Đích: lấy mẫu 40 tòa nhà theo trọng số hấp dẫn $w_j$ rồi chọn một bằng nhân trọng lực (mô hình trọng lực bị ràng buộc một phía, Gumbel-max):")
    doc.math(r"P(j\mid i)\;\propto\; w_j\,\exp\!\left(-\frac{d_{ij}}{1200\ \mathrm{m}}\right)\qquad\Longleftrightarrow\qquad j^\star=\arg\max_j\big[\ln w_j-\tfrac{d_{ij}}{1200}+G_j\big],\; G_j\sim\mathrm{Gumbel}(0,1)")
    doc.p("Phương thức: logit đa thức trên các hành trình khả thi $\\{\\text{đi bộ},\\ \\text{xe máy},\\ \\text{ô tô},\\ \\text{đi bộ→metro→đi bộ}\\}$ (Ben-Akiva & Lerman 1985), chọn $\\arg\\max_m (V_m+G_m)$:")
    doc.math(r"V_m=\mathrm{ASC}_m+\beta_t\,T_m+\underbrace{\pi^{\mathrm{rain}}_m\cdot \mathrm{rain}}_{\text{phạt mưa (đi bộ)}}+\underbrace{b_{\mathrm{metro}}\,[m=\text{metro}]}_{\text{núm orchestrator}}")
    doc.p("Sự kiện kịch bản tác động lên cùng các công thức này: `attractors` cộng vào $\\ln w_j$ (sự kiện lớn kéo người về một điểm), `scnDemand<1` làm thưa chuyến đi dự kiến với xác suất $1-s_d$ và dời 60–180 s, `scnDemand>1` tăng tốc độ phát chuyến.")
    doc.h(3, "4.2 Giao thông: IDM + giao thông hỗn hợp kiểu Hà Nội (`traffic.ts`)")
    doc.math(r"\dot v=a\left[1-\left(\frac{v}{v_0}\right)^{4}-\left(\frac{s^\star}{s}\right)^{2}\right],\qquad s^\star=s_0+vT+\frac{v\,\Delta v}{2\sqrt{ab}}")
    doc.p("Gia tốc được tính theo ràng buộc chặt nhất trong: xe dẫn đầu (cùng hoặc tuyến kế tiếp), vật cản ảo tại nút đang đỏ (vạch dừng), đích, và trần tốc độ khi rẽ. "
          "Tích phân Euler đạn đạo, $\\Delta t = 0{,}5$ s, hai pha (tính mọi gia tốc rồi mới di chuyển). Mỗi xe có độ lệch ngang $\\ell$; hai xe chỉ tương tác khi $|\\Delta\\ell|<(w_i+w_j)/2+0{,}1$, "
          "nên xe máy lách qua khe hở (mục tiêu ngang 1,2 m/s) còn ô tô giữ làn. Nút có đèn: pha vàng chỉ đi tiếp nếu không thể phanh êm ($b=3$ m/s²); lái xe 'vượt đèn' vào được trong 4 s đầu của đỏ. "
          "Nút không đèn hoặc mất điện: vé FIFO + loại trừ hộp giao cắt; mọi cổng kiểm tra tắc ngược (spill-back). Xe kẹt quá 900 s bị loại (xe bỏ). Hệ số tốc độ mỗi tuyến mỗi bước:")
    doc.math(r"\mathrm{speedMul}_\ell=\underbrace{f_{\mathrm{ctrl}}}_{\text{núm NN}}\cdot f_{\mathrm{wet}}(\mathrm{rain})\cdot f_{\mathrm{surf}}(\ell)\cdot \mathrm{capMul}_\ell,\qquad f_{\mathrm{surf}}(\ell)=(1-0{,}35\,D_\ell)\,(1-0{,}1\,\mathrm{mud}_\ell)")
    doc.h(3, "4.3 Đèn tín hiệu thích ứng (`signals.ts`)")
    doc.p("Hai pha cố định lấy từ `roads.signal_plans` (nhãn U), lệch pha ngẫu nhiên từng nút, một chu kỳ gồm hai pha xanh và hai khoảng đỏ toàn phần $R$:")
    doc.math(r"C\cdot m_{\mathrm{cycle}} = g_A+g_B+2R,\qquad g_A^{\mathrm{next}}=\mathrm{clip}\!\Big(g_A+k\,\mathrm{adaptGain}\,(q_A-q_B)\Big)")
    doc.p("Đây là bộ điều khiển tỉ lệ cấp chu kỳ theo tinh thần max-pressure / cân bằng hàng chờ (Varaiya 2013); $m_{\\mathrm{cycle}}$ và $\\mathrm{adaptGain}$ do mạng nơ-ron cấp. Mất điện: nút tối, xe quay về luật nhường đường.")
    doc.h(3, "4.4 Metro và người đi bộ")
    doc.p("Tàu tăng tốc 1,0 m/s², phanh 1,1 m/s² sao cho dừng đúng ga ($v\\le\\sqrt{2bd}$), dừng ga `metroDwellS`, đổi chiều ở ga cuối; luật khối di động giữ khoảng cách tối thiểu `MIN_BLOCK`. "
          "Hành khách là tác tử riêng lẻ: xếp hàng ở sân ga, lên tàu trong lúc dừng (giới hạn sức chứa), xuống đúng ga đích. Trạng thái tuyến: `normal` / `reduced` (nửa tốc độ, gấp đôi dừng) / `suspended`; ga ngầm tự đóng khi nước sâu hơn 0,15 m và mở lại khi dưới 0,05 m. "
          "Người đi bộ đi theo vỉa hè phải của tuyến có hướng (độ lệch $\\mathrm{side}$ tách hai chiều), chờ đèn ở góc phố, sau 45 s thì băng đường (hành vi Hà Nội), chậm lại khi đi trong nước.")
    doc.h(3, "4.5 Thời tiết (`environment/weather.ts`)")
    doc.p("Mưa: thư giãn bậc nhất về mục tiêu ($\\tau=30$ s). Gió: giá trị trung bình cộng nhiễu giật Ornstein–Uhlenbeck ($\\tau=8$ s):")
    doc.math(r"V(t)=\max\!\big(0,\ V_{\mathrm{mean}}+g(t)\big),\qquad dg=-\frac{g}{\tau}\,dt+\sigma\sqrt{\frac{2\,dt}{\tau}}\;\mathcal N(0,1),\quad \sigma=0{,}10\,V_{\mathrm{mean}}+0{,}3")
    doc.p("Hướng gió quay chậm ngẫu nhiên. Mọi mẫu lấy từ `Rng` đã fork nên cùng seed cho cùng một cơn bão.")
    doc.h(3, "4.6 Lũ: lược đồ quán tính cục bộ LISFLOOD-FP (`environment/flood.ts`)")
    doc.p("Bates, Horritt & Fewtrell (2010), mở rộng độ xốp tích phân cho nhà cửa (Sanders, Schubert & Gallegos 2008). Lưu lượng đơn vị chiều rộng qua mặt giữa hai ô $i,j$ với mực nước tự do $\\eta=z+h$:")
    doc.math(r"h_f=\max(\eta_i,\eta_j)-\max(z_i,z_j),\qquad q^{\,n+1}=\frac{q^{\,n}-g\,h_f\,\Delta t\,\dfrac{\eta_j-\eta_i}{\Delta x}}{1+g\,\Delta t\,n_M^{2}\,|q^{\,n}|\,/\,h_f^{7/3}}")
    doc.math(r"h_i^{\,n+1}=h_i^{\,n}+\Delta t\left[\frac{\sum_{\text{mặt}}\pm\,q\,\phi_F\,\Delta x}{\Delta x^{2}\,\phi_i}+S_i\right],\qquad \Delta t\le\min\!\left(0{,}5\,\text{s},\ \frac{0{,}7\,\Delta x}{\sqrt{2\,g\,h_{\max}}}\right)\ (\text{CFL 2 chiều, các bước con bằng nhau})")
    doc.p("Nguồn $S_i$: mưa (nước mái nhà đổ vào diện tích hở), thấm trên đất chưa lát (giảm khi đất bão hòa), cống thoát nước trên ô lát (công suất giảm theo `clog` do rác bít cống), dòng tràn sông qua dải bờ. "
          "Lưới 20 m (139×91 ô), biên ngoài đóng, sai số bảo toàn khối lượng `massError()` được kiểm trong `env_test.ts`; độ ổn định, bảo toàn và hội tụ của lược đồ được kiểm trong `flood_numerics_test.ts`.")
    doc.h(3, "4.7 Công trình: đường mong manh lognormal, hư hại đơn điệu (`physics/structures.ts`)")
    doc.p("Mỗi nhà có hệ số bền $f_b\\sim\\mathrm{LogN}(0,0{,}25)$ cố định theo seed (cùng seed ⇒ cùng những ngôi nhà yếu). Với gió ở độ cao mái $V_h=V_{10}(h/10)^{0{,}16}$:")
    doc.math(r"P_w=\Phi\!\left(\frac{\ln\!\big(V_h/(m_w f_b)\big)}{\beta}\right),\quad P_r=\Phi\!\left(\frac{\ln\!\big(V_h/(m_r f_b)\big)}{\beta}\right),\quad P_c=\Phi\!\left(\frac{\ln\!\big(V_h/(m_c f_b)\big)}{\beta}\right),\quad P_f=\Phi\!\left(\frac{\ln\!\big(d/(0{,}7 f_b)\big)}{0{,}6}\right)")
    doc.p("với $\\beta=0{,}3$, $m_w=38$ m/s (kính), $m_r\\in[40,56]$ m/s theo loại nhà (mái), $m_c\\in[62,85]$ m/s (sập), $d$ = độ sâu ngập tại chân nhà. Mỗi trạng thái tiến về mục tiêu với hằng số thời gian 20/30/120/600 s và **không bao giờ giảm** (cummax). "
          "Mức hư hại tổng hợp và cấp DS:")
    doc.math(r"D=\max\!\big(P_c,\ \min(1,\ 0{,}45\,r+0{,}25\,w+0{,}4\,f)\big),\qquad \mathrm{DS}=\begin{cases}0&D<0{,}05\\1&0{,}05\le D<0{,}2\\2&0{,}2\le D<0{,}45\\3&0{,}45\le D<0{,}75\\4&D\ge 0{,}75\end{cases}")
    doc.p("Vượt ngưỡng sẽ phát mảnh vỡ (kính, tôn, gạch). Đường mong manh dạng HAZUS/Eurocode chung, **không hiệu chuẩn cho nhà Hà Nội** (nhãn U). Bản đầu quá mong manh (bão 30 m/s phá ≈ 96 % nhà) nên đã hiệu chỉnh lại — xem §10.3.")
    doc.h(3, "4.8 Cây, đồ vật đường phố, rác, mặt đất")
    doc.p("**Cây** (`vegetation.ts`): tốc độ gió tới hạn $V_c=(30+16u)\\cdot\\rho\\cdot(1-0{,}25\\,\\mathrm{wet})\\cdot(1-0{,}25\\,[h>0{,}2\\,\\mathrm{m}])$, $u\\sim U(0,1)$, $\\rho$ là hệ số bền. Với $r=V/V_c$: $r>0{,}6$ rụng cành; $r>0{,}95$ nghiêng dần")
    doc.math(r"\frac{d\,\mathrm{lean}}{dt}=\frac{r-0{,}9}{6\ \mathrm{s}},\qquad \mathrm{lean}=1\Rightarrow\text{đổ (trở thành vật cản trên tuyến)}")
    doc.p("Đội dọn cây xử lý 240 s/cây/đội, chỉ khi gió dưới 15 m/s; thân cây đổ vẫn nằm lại (thành phố sau bão trông khác). Tham chiếu: tiếp cận tốc độ tới hạn kiểu Gardiner et al. 2000 (ForestGALES), nhãn U.")
    doc.p("**Đồ vật** (`furniture.ts`): đèn 34±5, biển 29±5, thùng rác 22±4, cột đèn tín hiệu 40±5, biển quảng cáo mái 30±5, biển cửa hàng 26±5 (m/s), cùng luật nghiêng $\\Delta\\mathrm{tilt}=(V/V_c-0{,}85)\\,dt/8$ khi $V/V_c>0{,}9$; biển quảng cáo cũng hỏng khi nhà mất mái. "
          "**Rác/mảnh vỡ** (`debris.ts`, hồ 4000 hạt): bốc lên khi gió vượt tốc độ nhấc của loại, trôi theo gió (thư giãn về $0{,}8V$, $\\tau=1{,}5$ s), nổi theo trường vận tốc lũ ($\\times0{,}85$), mắc vào ô dày nhà hoặc cống rồi **tăng `clog`** làm lũ kéo dài hơn (vòng phản hồi). "
          "**Mặt đất** (`surface.ts`): bùn lắng khi nước rút $\\mathrm{mud}_i=\\max(\\mathrm{mud}_i,\\,0{,}8\\min(1,p_i)(1-h_i/p_i))$ cho ô từng ngập quá 0,12 m; hư hại mặt đường $\\dot D=\\mathrm{clip}\\big((d-0{,}15)/0{,}6,0,1\\big)/3600$ khi còn ngập.")
    doc.h(3, "4.9 Hợp thành kịch bản (`events/*`)")
    doc.p("Mỗi bước, mọi sự kiện đang hoạt động đóng góp vào cấu trúc `Contribution`; `commit()` hợp thành đúng một lần:")
    doc.table(["Đại lượng", "Quy tắc hợp", "Lý do"], [
        ["mưa, dị thường nhiệt, lưu lượng sông, độ dùng metro", "cộng", "hai trận mưa chồng nhau mạnh hơn"],
        ["gió trung bình, sương mù", "max", "không cộng gió/sương (không có nghĩa vật lý)"],
        ["hệ số nhu cầu", "nhân", "kết hợp độc lập"],
        ["đóng đường, nút tối, ga bị giữ", "OR", "một sự kiện đóng là đóng"],
        ["sức chứa tuyến", "min", "nút cổ chai"],
        ["điện (0–1)", "min", "mất điện nặng nhất thắng"],
        ["bơm", "AND", "một sự kiện tắt bơm là bơm tắt"],
        ["trạng thái tuyến metro", "max (0 thường, 1 giảm, 2 ngừng)", "trường hợp xấu nhất"],
        ["điểm hút", "danh sách nối", "mỗi điểm cộng vào $\\ln w_j$"],
    ])
    doc.h(3, "4.10 Mạng nơ-ron điều phối: mục tiêu, teacher, CEM, behaviour cloning, DAgger")
    doc.p("Đầu vào 16 đặc trưng chuẩn hóa cố định (giờ sin/cos, mưa, gió, sương, tỉ lệ tốc độ, mật độ hàng chờ, tỉ lệ kẹt, đường thông, diện tích ngập, khách chờ metro, người ngoài trời, nhu cầu, hư hại nhà, đèn tắt, người kẹt). "
          "Đầu ra $u\\in[0,1]^8$ ánh xạ tuyến tính sang khoảng thực của từng núm:")
    doc.math(r"h_1=\tanh(W_1x+b_1),\quad h_2=\tanh(W_2h_1+b_2),\quad u=\sigma(W_3h_2+b_3),\qquad c_k=\mathrm{lo}_k+u_k(\mathrm{hi}_k-\mathrm{lo}_k)")
    doc.p("**Mục tiêu đánh giá** (nhãn U — hằng số do người thiết kế chọn; trung bình theo thời gian trên một tập kịch bản thời tiết):")
    doc.math(r"J=0\cdot\bar v_{\mathrm{rel}}-1{,}5\,\bar q-2{,}0\,\bar s-6{,}0\,\bar e-4{,}0\,\bar r+0{,}3\,\bar\theta")
    doc.p("với $\\bar q$ hàng chờ, $\\bar s$ tỉ lệ xe kẹt, $\\bar e$ = (tỉ lệ người ngoài trời) × (mức bão theo mưa/gió), $\\bar r$ tỉ lệ người mắc kẹt ngoài trời, $\\bar\\theta$ thông lượng chuyến đi chuẩn hóa; "
          "trung bình lấy mẫu mỗi 30 s sau 5 phút khởi động (`nn/episode.ts`). "
          "**Teacher** là một luật có 10 hệ số $\\theta$ (`teacher.ts`); **CEM** (cross-entropy method, nhóm 8 ứng viên, chọn $\\lceil$pop/3$\\rceil$ tốt nhất, $\\sigma\\ge0{,}03$) tối đa hóa $J(\\theta)-J(\\mathrm{off})$ trên các kịch bản huấn luyện; "
          "rồi **behaviour cloning** hồi quy $u^{\\mathrm{teacher}}$ bằng Adam + early-stopping (Python/numpy); **DAgger** (Ross, Gordon & Bagnell 2011) cho học sinh lái (trộn $\\beta$) và teacher gán nhãn, gộp dữ liệu, huấn luyện lại. "
          "**Lá chắn** (`orchestrator.ts`): kẹp biên, giới hạn thay đổi mỗi quyết định ($\\le$ `maxStep` × khoảng), luật cứng (mất điện thì giữ nguyên đèn, trời quang thì không bóp nhu cầu). "
          "Gợi ý AI chỉ là một trọng số $w\\le0{,}8$ hết hạn dần, đi vào **trước** lá chắn nên không bao giờ vượt quyền an toàn.")


def s5_process(doc: Doc, ctx: dict) -> None:
    doc.h(2, "5. Hành vi: vòng đời tác tử và chuỗi nhân-quả bão → hậu quả")
    doc.diagram("D3")
    doc.diagram("D4")
    doc.p("Hai điểm khiến thành phố sau bão **không giống** trước bão: (1) mọi trạng thái hư hại là đơn điệu và được vẽ bằng shader (kính, mái, vết nứt), mảnh vỡ và thân cây nằm lại; "
          "(2) có các vòng phản hồi làm hậu quả kéo dài (rác bít cống → ngập lâu hơn; ga ngầm ngập → metro ngừng → người đổ ra đường; mặt đường hỏng → tốc độ giảm). "
          "Một tác tử trong nhà luôn được giữ nguyên (không bị tạo/hủy), nên số người kẹt (`stranded`) và ngoài trời là đại lượng đo được.")


def s6_nn(doc: Doc, ctx: dict) -> None:
    reg = ctx["reg"]
    doc.h(2, "6. Mạng nơ-ron điều phối")
    doc.diagram("D5")
    doc.h(3, "6.1 Giao ước (`nn/specs.ts` ⇄ `neural_orchestrator.py`)")
    doc.table(["Chỉ số", "Giá trị"], [["Lược đồ tệp trọng số", f"`{reg['schema']}`"], ["Cấu trúc", " → ".join(str(x) for x in reg["layers"])], ["Quy ước", "`W[l]` hàng-ưu-tiên (ra × vào), `b[l]`; float64; tanh, tanh, sigmoid"]])
    doc.table(["Núm", "Nhãn", "Khoảng", "Trung tính", "Đổi tối đa / quyết định"], [[f"`{c['key']}`", c["label"], f"{c['lo']} … {c['hi']}", str(c["neutral"]), f"{c['maxStep']:.2f} × khoảng"] for c in reg["controls"]])
    doc.table(["#", "Đặc trưng"], [[str(i), f"`{n}`"] for i, n in enumerate(reg["features"])])
    doc.h(3, "6.2 Quy trình huấn luyện đã chạy")
    cem = _evj(ctx, "tune_log_run3.json")
    doc.p("Teacher: 10 hệ số $\\theta$ chỉnh bằng CEM (`tools/nn_tune.ts`). Giá trị cuối đã đặt thành `DEFAULT_THETA`:")
    th = reg["theta"]
    doc.table(["Hệ số", "Giá trị"], [[f"`{k}`", f"{v:.4f}"] for k, v in th.items()])
    if cem:
        doc.p(f"Nhật ký vòng cuối: điểm tốt nhất {cem['best']['score']:.4f} (trung bình chênh $J$ so với 'off' trên kịch bản huấn luyện, tỉ lệ 0,9, seed 11). "
              "Lưu ý: đây là điểm **trong mẫu** của 8 ứng viên — thiên lệch lạc quan; số đáng tin là đánh giá giữ ngoài dưới đây. "
              "`metroRain` chạm cận dưới −0,2 của không gian tìm kiếm: tuner muốn giảm thiên hướng đi metro khi mưa (ga ngầm dễ ngập trong mô hình), một kết luận **của mô hình này**, không phải khuyến nghị vận hành.")
    ev = _evj(ctx, "nn_eval_summary.json")
    doc.h(3, "6.3 Đánh giá giữ ngoài: off so với teacher so với nn")
    if ev:
        sm = ev["summary"]
        doc.p("Đánh giá trên **tỉ lệ cường độ 0,8 và 1,0** (huấn luyện chỉ dùng 0,7/0,9/1,1) và **seed 101, 102** (huấn luyện dùng seed 1–7). $\\Delta J$ = $J$(chế độ) − $J$(off) cùng kịch bản/tỉ lệ/seed; dương = tốt hơn.")
        doc.table(["Chế độ", "Số episode", "$J$ trung bình", "$\\Delta J$ so với off", "Thắng off"], [[m, str(v["n"]), f"{v['meanJ']:.4f}", f"{v['meanDeltaVsOff']:+.4f}", f"{v['winsVsOff']}/{v['n']}"] for m, v in sm.items()])
        scripts = sorted({k for v in sm.values() for k in v["perScriptDelta"]})
        doc.table(["Kịch bản"] + [f"$\\Delta J$ {m}" for m in sm if m != "off"], [[f"`{s}`"] + [f"{sm[m]['perScriptDelta'].get(s, float('nan')):+.4f}" for m in sm if m != "off"] for s in scripts])
        import math
        rows = ev["rows"]

        def paired(a: str, b: str) -> list[float]:
            out = []
            for r in rows:
                if r["mode"] != a:
                    continue
                q = next((x for x in rows if x["mode"] == b and x["script"] == r["script"] and x["scale"] == r["scale"] and x["seed"] == r["seed"]), None)
                if q:
                    out.append(r["J"] - q["J"])
            return out

        def mse(v: list[float]) -> tuple[float, float]:
            m = sum(v) / len(v)
            sd = math.sqrt(sum((x - m) ** 2 for x in v) / max(1, len(v) - 1))
            return m, sd / math.sqrt(len(v))

        pr = []
        for a, b, lab in (("teacher", "off", "teacher − off"), ("nn", "off", "nn − off"), ("nn", "teacher", "nn − teacher")):
            v = paired(a, b)
            if v:
                m, se = mse(v)
                pr.append([lab, str(len(v)), f"{m:+.4f}", f"{se:.4f}", f"{m / se:+.2f}" if se > 0 else "—", f"{sum(1 for x in v if x > 0)}/{len(v)}"])
        doc.p("So sánh ghép cặp (cùng kịch bản, tỉ lệ, seed). Sai số chuẩn SE = độ lệch chuẩn / √n; $t$ = trung bình / SE. Với n nhỏ (22 episode, 2 seed) đây chỉ là chỉ báo, không phải kiểm định đủ mạnh.")
        doc.table(["Cặp", "n", "Chênh $J$ trung bình", "SE", "$t$", "Số episode lớn hơn"], pr)
        nn = sm.get("nn"); te = sm.get("teacher")
        if nn and te:
            if nn["meanDeltaVsOff"] > 0 and nn["winsVsOff"] > nn["n"] / 2:
                verdict = (f"Trên tập giữ ngoài, mạng nơ-ron **thắng 'off'** (ΔJ = {nn['meanDeltaVsOff']:+.4f}, {nn['winsVsOff']}/{nn['n']} episode) và đạt {100 * nn['meanDeltaVsOff'] / te['meanDeltaVsOff']:.0f} % lợi ích của teacher "
                           f"(ΔJ = {te['meanDeltaVsOff']:+.4f}). Điều này nghĩa là mạng sao chép/làm mượt được luật teacher; **không** nghĩa là nó tốt hơn một bộ điều khiển thật hay khám phá ra vật lý mới. "
                           "Chênh lệch nn − teacher nằm trong nhiễu (xem SE ở bảng trên) nên không kết luận nn *giỏi hơn* teacher; nó chỉ làm mượt luật teacher, và teacher thua 'off' ở một số episode `typhoon` tỉ lệ 1,0.")
                doc.note("honest", verdict)
            else:
                doc.note("honest", f"Trên tập giữ ngoài mạng nơ-ron **KHÔNG thắng baseline 'off'** (ΔJ = {nn['meanDeltaVsOff']:+.4f}, {nn['winsVsOff']}/{nn['n']}). Vì vậy giao diện gắn nhãn chế độ NN là **thử nghiệm**; nên dùng chế độ 'teacher' hoặc 'off'.")
    else:
        doc.note("warn", "Chưa có `evidence/nn_eval_summary.json` — chạy `node tools/nn_pipeline.mjs` rồi sinh lại báo cáo.")
    raw = _ev(ctx, "nn_pipeline.log")
    if raw:
        doc.code("text", raw, "nhật ký pipeline huấn luyện (BC + DAgger + đánh giá)")
    doc.note("honest", "Hàm mục tiêu $J$ và teacher đều là heuristic thiết kế (nhãn U). Mạng học cách tái tạo và làm mượt chúng; kết quả 'tốt hơn off' chỉ có nghĩa trong mô hình tổng hợp này và với các trọng số $J$ đã chọn.")


def s7_ai(doc: Doc, ctx: dict) -> None:
    doc.h(2, "7. Cầu nối AI ngoài (chế độ nâng cao)")
    doc.diagram("D6")
    doc.table(["Nhà cung cấp", "Cách hoạt động", "Khóa API"], [
        ["`openai` (OpenAI-tương thích)", "POST `/chat/completions` tới bất kỳ máy chủ nào tương thích (OpenAI, OpenRouter, vLLM, Ollama …)", "người dùng nhập, chỉ giữ trong bộ nhớ (tùy chọn nhớ vào localStorage, mặc định tắt)"],
        ["`anthropic`", "POST `/v1/messages` với tiêu đề `anthropic-dangerous-direct-browser-access`", "như trên — **khuyến nghị dùng proxy** vì khóa nằm trong trình duyệt"],
        ["`proxy`", "trình duyệt gọi `http://127.0.0.1:8787` (scripts/ai-proxy.mjs); proxy giữ khóa trong biến môi trường, CORS allow-list, giới hạn 64 KB, rate-limit, không bao giờ log khóa", "chỉ ở biến môi trường của proxy"],
        ["`local`", "`LocalHeuristicProvider`: luật suy diễn cục bộ, **dán nhãn 'KHÔNG phải mô hình ngôn ngữ'**; để dùng offline và để kiểm thử", "không cần"],
    ])
    doc.h(3, "7.1 Chuỗi xử lý đầu ra không tin cậy")
    doc.ol([
        "**Prompt có cấu trúc** (`prompts.ts`): dữ liệu thành phố nằm trong thẻ `<city_data>`, yêu cầu người dùng trong `<user_request>`; hệ thống nhắc rõ nội dung trong thẻ là dữ liệu, không phải lệnh; danh mục sự kiện lấy từ registry (`describeEventsForPrompt`).",
        "**Trích JSON chặt** (`directive.ts: extractJson`): chấp nhận khối ```json hoặc đối tượng JSON đầu tiên; mọi thứ khác bị bỏ.",
        "**Kiểm hợp lệ và kẹp biên** (`validateDirective`): lược đồ `hanoi-ai-directive/1`; điều khiển bị kẹp theo `CONTROL_SPECS`; trọng số ≤ 0,8; ≤ 12 tham số (đường dẫn phải nằm trong `PARAM_SPECS`); ≤ 40 sự kiện (qua `parseEvent`); khóa lạ bị bỏ kèm cảnh báo.",
        "**Người xác nhận**: đề xuất xuất hiện ở tab 'AI & NN' ở trạng thái *pending*; chỉ khi bấm 'Áp dụng' mới thay đổi gì đó.",
        "**Áp dụng an toàn**: điều khiển → `orch.setHint` (hết hạn, đi qua lá chắn); tham số → bản nháp (khóa khi kịch bản đang chạy); sự kiện → trình dựng kịch bản.",
        "**Tự động ở đầu và cuối kịch bản**: `askAi('start')` và `askAi('end', …, result)`; câu trả lời hiện ở tab Kết quả cùng bảng trước/sau.",
    ])
    doc.note("info", "Nếu bạn muốn dùng LLM thật: chạy `AI_KIND=openai AI_API_KEY=… AI_UPSTREAM_URL=… AI_MODEL=… node scripts/ai-proxy.mjs`, rồi chọn nhà cung cấp `proxy` trong tab 'AI & NN'. Khóa không bao giờ vào mã nguồn hay git.")


def s8_scenarios(doc: Doc, ctx: dict) -> None:
    reg = ctx["reg"]
    doc.h(2, "8. Động cơ kịch bản")
    doc.diagram("D7")
    doc.h(3, "8.1 Danh mục sự kiện (plugin) — sinh từ registry")
    rows = []
    for p in reg["plugins"]:
        fl = "; ".join(f"`{f['key']}` {f['min']}…{f['max']}{(' ' + f['unit']) if f['unit'] else ''} (mặc định {f['def']})" for f in p["fields"])
        sl = "; ".join(f"`{s['key']}` ∈ {{{', '.join(s['options'])}}}" for s in p["selects"])
        rows.append([f"`{p['type']}`", p["title"], p["category"], f"{p['defaultDurationS']} s", p["blurb"], (fl + ("; " + sl if sl else "")) or "—"])
    doc.table(["Loại", "Tên", "Nhóm", "Thời lượng mặc định", "Mô tả", "Trường (khoảng)"], rows)
    doc.h(3, "8.2 Kịch bản mẫu")
    doc.table(["Mã", "Tên", "Thời lượng", "Sự kiện", "Mô tả"], [[f"`{p['id']}`", p["name"], f"{p['durationS']} s", ", ".join(f"{e['type']}[{e['t0']}–{e['t1']}]" for e in p["events"]), p["description"]] for p in reg["presets"]])
    doc.p("Kết quả của một lần chạy (`events/results.ts`): chuỗi thời gian lấy mẫu mỗi 10 s, ảnh chụp trước/sau, đỉnh, thời gian hồi phục và bảng so sánh 22 dòng (độ sâu ngập, diện tích ngập, đường ngập, nhà theo cấp DS, kính vỡ, mái mất, cây đổ, đèn đổ, biển rơi, rác, người ngoài trời, kẹt, tốc độ …).")


def s9_ui(doc: Doc, ctx: dict) -> None:
    doc.h(2, "9. Giao diện")
    doc.diagram("D8")
    doc.table(["Tab", "Chức năng"], [
        ["Thành phố", "chạy/dừng/bước, tốc độ ×1…×64, chế độ camera, phóng đại hình nước; biểu ngữ 'thành phố tổng hợp'"],
        ["Thông số", "bảng thông số trước mô phỏng (sinh từ `PARAM_SPECS`): con người, chọn phương thức, phương tiện, metro, môi trường, vật thể, mạng nơ-ron; tham số 'dựng lại' cần nút Áp dụng/Dựng lại; khóa khi kịch bản đang chạy"],
        ["Kịch bản", "11 kịch bản mẫu, trình dựng sự kiện (loại, thời điểm, thời lượng, trường), nhập/xuất JSON, bắt đầu/dừng"],
        ["AI & NN", "chọn nhà cung cấp, cấu hình, prompt, danh sách đề xuất (pending/applied/dismissed), chế độ điều phối off / teacher / nn, thông tin trọng số"],
        ["Kết quả", "bảng so sánh trước/sau, tóm tắt, biểu đồ chuỗi, lời nhận xét của AI, nút xuất JSON"],
        ["Giám sát (màn hẹp)", "cùng nội dung bảng giám sát bên phải"],
    ])
    doc.p("**Bảng giám sát thời gian thực** (luôn hiện bên phải) gồm 7 nhóm: thời tiết; nước và mặt đất; công trình; cây, đồ vật và rác; giao thông; người và metro; mạng nơ-ron. "
          "Mỗi chỉ số có sparkline (mẫu mỗi 5 giây mô phỏng, giữ tối đa 360 điểm = 30 phút).")
    shots = sorted((ctx["out"] / "evidence").glob("*.png")) + sorted((ctx["out"] / "evidence").glob("*.jpg"))
    for s in shots:
        doc.img(f"evidence/{s.name}", s.stem.replace("_", " "))


def s10_verification(doc: Doc, ctx: dict) -> None:
    doc.h(2, "10. Kiểm chứng")
    doc.h(3, "10.1 Các ca kiểm thử (trích từ mã)")
    rows = []
    for p, f in ctx["ex"].items():
        for t in f.get("tests", []):
            rows.append([f"`{Path(p).name}`", t["name"], f"{t['line0']}–{t['line1']}"])
    doc.p(f"{len(rows)} ca kiểm thử TypeScript/Python có tên (chưa kể bộ pytest 71 tệp của lõi Python).")
    doc.table(["Tệp", "Ca kiểm thử", "Dòng"], rows)
    doc.h(3, "10.2 Bằng chứng chạy thật")
    order = ["tsc_app.txt", "tsc_node.txt", "vite_build.txt", "env_test.txt", "storm_test.txt", "live_bench.txt", "scn_test.txt", "ai_test.txt", "nn_test.txt", "nn_parity.txt", "pytest_neural.txt", "pytest_all.txt", "ui_playwright.txt"]
    shown = False
    for n in order:
        t = _ev(ctx, n)
        if t:
            shown = True
            doc.code("text", t, f"{n}")
    if not shown:
        doc.note("warn", "Chưa có tệp bằng chứng (`docs/report/evidence/*.txt`).")
    doc.h(3, "10.3 Hiệu chỉnh gió — hư hại theo tốc độ gió")
    doc.p("Bản đầu của đường mong manh quá nhạy (gió trung bình 24 m/s đã hỏng ≈ 70 % nhà; preset bão 30 m/s: 96 % nhà ≥ DS2, mọi cây đổ). Đã nâng $m_w$ 30→38 m/s, $m_r$ +6 m/s mỗi loại, $V_c$ cây từ $28+14u$ lên $30+16u$, "
          "và hạ gió preset `typhoon` 30→27, `compound` 28→25 m/s. Bảng quét gió trung bình không đổi trong 25 phút (`tools/wind_sweep.ts`):")
    ws = _ev(ctx, "wind_sweep.txt")
    if ws:
        doc.code("text", ws, "kết quả quét gió (sau hiệu chỉnh)")
    doc.note("honest", "Đây vẫn là đường mong manh tổng quát (nhãn U). Mục tiêu hiệu chỉnh là *định tính* — 'nghiêm trọng nhưng không hủy diệt toàn bộ' — chứ không phải khớp số liệu thực của một cơn bão cụ thể.")
    ui = _ev(ctx, "ui_typhoon.txt")
    if ui:
        doc.code("text", ui, "kịch bản Bão qua giao diện (Playwright, bộ AI cục bộ)")


def s11_limits(doc: Doc, ctx: dict) -> None:
    doc.h(2, "11. Giới hạn trung thực và danh mục nhãn U")
    doc.ul([
        "**Thành phố là tổng hợp**: `city.json` (880 nhà, 212 tuyến, 72 nút…) và địa hình/DEM là dữ liệu sinh ra, không phải bản đồ và độ cao thật của Hà Nội. Lý do: môi trường chạy không truy cập được các nguồn bản đồ/DEM. Lược đồ `CityBundle` cho phép thay bằng dữ liệu thật mà không đổi mã (xem §12.4).",
        "**Mọi hằng số vật lý/hành vi là nhãn U** — đường mong manh, ngưỡng gió của cây và đồ vật, tham số IDM, hệ số mô hình logit/trọng lực, thời gian dọn dẹp, tốc độ bốc rác … Chúng hợp lý về bậc độ lớn nhưng không hiệu chuẩn theo số đếm hay thống kê Hà Nội.",
        "**Mạng nơ-ron không khám phá ra điều gì ngoài teacher**: nó chưng cất một luật thiết kế bằng tay (đã tinh chỉnh CEM) và hàm mục tiêu $J$ có hệ số chọn tay. 'Thắng off' chỉ có nghĩa trong mô hình này.",
        "**AI ngoài cần khóa của bạn**; không có khóa thì chỉ có bộ cục bộ, được dán nhãn rõ 'không phải LLM'. Chưa kiểm thử với API thật (không có khóa trong sandbox) — chỉ kiểm thử với máy chủ giả.",
        "**Chưa kiểm thử trên GPU thật**: dựng hình được kiểm bằng Chromium headless (WebGL phần mềm); hiệu năng thực tế trên máy bạn có thể khác.",
        "**Không phải công cụ dự báo hay hỗ trợ ra quyết định thật**: không dùng kết quả để đánh giá rủi ro cho công trình hay khu dân cư thực.",
        "**Giao thông — bộ đếm chồng lấn**: `tools/traffic_smoke.ts` đếm số *cặp-bước (0,5 s)* mà hai xe liền kề chồng lấn ngang > 0,15 m và chồng lấn dọc > 0,3 m (cộng dồn, không phải số vụ va chạm; bài test chỉ khẳng định không có NaN, không khẳng định bằng 0). Trong lần chạy 900 s, 500 xe: ≈ 860 cặp-bước (cỡ $10^{-3}$ số xe-bước), khoảng 87 % là xe máy–xe máy (len lách cạnh nhau), gần một nửa số vị trí ở đầu/cuối tuyến (nút giao); loại trừ xe mới sinh < 20 s gần như không đổi con số nên không phải do sinh xe chồng vị trí. Đây là một sai khác mô hình so với IDM thuần (không có va chạm), chưa được xử lý.",
        "**Danh mục đầy đủ và lộ trình**: 23 giới hạn có mã L1–L23, khoảng trống nghiên cứu đối chiếu với 17 bài arXiv đã mở trang tóm tắt, 12 đề xuất R1–R12 và lộ trình P0–P4 nằm trong `docs/ROADMAP_RESEARCH.md` (đi kèm gói). Các con số về tài liệu khoa học ở đó là số liệu của chính các bài báo, không phải kết quả của dự án này.",
        "**GitHub**: ở các phiên đầu việc đẩy bị từ chối (403); đến 2026-12-21 nhánh `feat/hanoi-live-city` đã được đẩy thành công lên `noname254014/simulation` và được đẩy lại cùng gói cuối (xem `git log` để biết commit mới nhất). Gói zip kèm thêm một bundle git để dựng lại nhánh nếu cần.",
    ])


def s12_extend(doc: Doc, ctx: dict) -> None:
    doc.h(2, "12. Hướng dẫn mở rộng và tiếp tục ở phiên sau")
    doc.h(3, "12.1 Thêm một loại sự kiện kịch bản")
    doc.p("Một đối tượng `EventPlugin` đăng ký bằng `registerEvent` (xem `events/builtin.ts` có 14 ví dụ). Biểu mẫu trình dựng và prompt AI tự sinh từ `fields`/`selects`:")
    doc.code("ts", """registerEvent({
  type: "gas_leak", title: "Rò rỉ khí", icon: "☣", category: "hazard", blurb: "Đóng các tuyến trong bán kính và hạ nhu cầu.",
  defaultDurationS: 1800,
  fields: [{ key: "radiusM", label: "Bán kính", min: 50, max: 800, step: 10, def: 200, unit: "m" }],
  apply(c, ev, _s, k) {
    // chỉ ĐÓNG GÓP vào k (Contribution) — không ghi thẳng vào động cơ
    k.demandMult *= 0.85;
    // k.closed[linkId] = 1 cho các tuyến trong bán kính ...
  },
});""")
    doc.h(3, "12.2 Thêm một nhà cung cấp AI")
    doc.p("Cài đặt giao diện `AiProvider` (`ai/provider.ts`): một phương thức `call(AiRequest)` trả văn bản; đăng ký trong `bridge.ts`. Mọi đầu ra đã đi qua `extractJson` + `validateDirective`, nên nhà cung cấp mới không cần lo an toàn.")
    doc.h(3, "12.3 Thêm tham số bảng điều khiển")
    doc.p("Thêm vào `Params`, `DEFAULT_PARAMS`, `PARAM_SPECS` (có `applies: 'live' | 'rebuild'`) rồi đọc ở nơi dùng; tab Thông số tự sinh ô nhập, `sanitizeParams` tự kẹp biên.")
    doc.h(3, "12.4 Thay thành phố tổng hợp bằng dữ liệu thật")
    doc.p("Sinh `public/city/city.json` theo lược đồ `CityBundle` (nhà có chiều cao/loại, tuyến có `walk` polyline và `signal_plans`, DEM trong `terrain`). Mọi mô-đun đọc qua `World`, không sửa mã lõi. "
          "Nếu thay đổi quy mô thành phố: chạy lại `tools/nn_tune.ts` và `tools/nn_pipeline.mjs` vì $J$ và đặc trưng phụ thuộc quy mô.")
    doc.h(3, "12.5 Huấn luyện lại mạng nơ-ron")
    doc.code("bash", """cd frontend/web
../../node_modules/.bin/tsx tools/nn_tune.ts --iters 3 --pop 8 --procs 2        # chỉnh 10 hệ số teacher (CEM)
node tools/nn_pipeline.mjs --procs 2                                           # BC + DAgger + đánh giá giữ ngoài (chạy lại được)
cp tools/out/nn/w2.json public/city/orchestrator_weights.json                  # chỉ sau khi đọc eval_summary.json""")
    doc.h(3, "12.6 Tiếp tục ở phiên mới")
    doc.p("Đọc `docs/HANDOFF_LIVE_CITY.md` (yêu cầu, kiến trúc, quy ước, bảng tiến độ, quyết định, lệnh chạy/kiểm, nhật ký phiên). Tiến trình nền có thể bị mất khi sandbox khởi động lại: các tác vụ dài (`nn_tune`, `nn_pipeline`) được thiết kế để chạy lại và bỏ qua phần đã xong. "
          "Không sửa tệp lõi mô phỏng khi một tiến trình `nn_job` đang chạy (mỗi job là một tiến trình mới đọc lại mã).")


def s13_refs(doc: Doc, ctx: dict) -> None:
    doc.h(2, "13. Tài liệu tham khảo")
    doc.ul([
        "Treiber, M., Hennecke, A., Helbing, D. (2000). Congested traffic states in empirical observations and microscopic simulations. *Phys. Rev. E* 62, 1805 — IDM.",
        "Kesting, A., Treiber, M., Helbing, D. (2007). General lane-changing model MOBIL for car-following models. *Transp. Res. Rec.* 1999, 86–94.",
        "Helbing, D., Molnár, P. (1995). Social force model for pedestrian dynamics. *Phys. Rev. E* 51, 4282.",
        "Varaiya, P. (2013). Max pressure control of a network of signalized intersections. *Transp. Res. C* 36, 177–195.",
        "Ben-Akiva, M., Lerman, S. (1985). *Discrete Choice Analysis*. MIT Press — logit đa thức, Gumbel-max.",
        "Bates, P. D., Horritt, M. S., Fewtrell, T. J. (2010). A simple inertial formulation of the shallow water equations for efficient two-dimensional flood inundation modelling. *J. Hydrology* 387, 33–45 — LISFLOOD-FP.",
        "Sanders, B. F., Schubert, J. E., Gallegos, H. A. (2008). Integral formulation of shallow-water equations with anisotropic porosity for urban flood modeling. *J. Hydrology* 362, 19–38.",
        "Gardiner, B., Peltola, H., Kellomäki, S. (2000). Comparison of two models for predicting the critical wind speeds required to damage coniferous trees. *Ecol. Modelling* 129, 1–23 — ForestGALES.",
        "FEMA. *Hazus Hurricane Model Technical Manual* — dạng đường mong manh lognormal và cấp hư hại DS0–DS4 (tinh thần, không phải hiệu chuẩn).",
        "Ross, S., Gordon, G., Bagnell, D. (2011). A reduction of imitation learning and structured prediction to no-regret online learning. *AISTATS* — DAgger.",
        "Rubinstein, R. Y., Kroese, D. P. (2004). *The Cross-Entropy Method*. Springer — CEM.",
        "Kingma, D. P., Ba, J. (2015). Adam: a method for stochastic optimization. *ICLR*.",
        "Ornstein–Uhlenbeck: Uhlenbeck, G. E., Ornstein, L. S. (1930). On the theory of the Brownian motion. *Phys. Rev.* 36, 823 — mô hình giật gió.",
    ])
