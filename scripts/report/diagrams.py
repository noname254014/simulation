"""Mermaid sources of the hand-drawn diagrams of the Live City report (the dependency graph is generated from the code in build_report.py).

Every diagram is checked against the code it describes (names of classes / methods are the real ones).  Edit here, then run
`python3 scripts/report/build_report.py`.
"""

DIAGRAMS: list[tuple[str, str, str, str]] = []  # (id, title, caption, mermaid)


def add(i: str, title: str, caption: str, src: str) -> None:
    DIAGRAMS.append((i, title, caption, src.strip("\n")))


add(
    "D1",
    "Kiến trúc tổng thể",
    "Ba lớp: lõi mô phỏng thuần TypeScript (không DOM, tất định), lớp điều khiển/ứng dụng, lớp dựng hình + giao diện. "
    "Mạng nơ-ron và AI ngoài chỉ chạm vào lõi qua một cổng duy nhất: lá chắn an toàn → `LiveEngine.setControl`.",
    """
flowchart TB
  subgraph DATA["Dữ liệu"]
    CB["CityBundle<br/>city.json (tổng hợp: 880 nhà, 212 tuyến, 72 nút, 8 đèn, 1 tuyến metro)"]
    WJ["orchestrator_weights.json<br/>hanoi-orchestrator-weights/1"]
  end
  subgraph CORE["Lõi mô phỏng — src/lib/hanoiLive (TypeScript, tất định, chạy được bằng tsx)"]
    W["World<br/>đồ thị đường, vỉa hè, nhà, metro"]
    SIG["Signals<br/>đèn 2 pha thích ứng"]
    TR["Traffic<br/>IDM + xe máy lách làn"]
    PED["Pedestrians"]
    MET["Metro"]
    AG["Agents<br/>gravity + MNL + chuỗi chặng"]
    ENV["Environment<br/>Terrain · Weather · Flood · Structures<br/>Vegetation · Furniture · Debris · Surface"]
    ENG["LiveEngine.step(dt = 0.5 s)"]
  end
  subgraph CTRL["Điều khiển"]
    NN["NeuralOrchestrator<br/>MLP 16→32→16→8 + teacher + lá chắn"]
    SC["ScenarioRunner<br/>14 sự kiện, 11 preset"]
    AI["AiBridge<br/>OpenAI-compat · Anthropic · proxy · cục bộ"]
    APP["LiveApp<br/>tham số · giám sát · kết quả"]
  end
  subgraph UI["Dựng hình + giao diện"]
    LR["LiveRenderer + CityScene (Three.js)"]
    REACT["HanoiLiveViewer (React)<br/>6 tab + bảng giám sát"]
  end
  CB --> W
  W --> ENG
  SIG --> ENG
  TR --> ENG
  PED --> ENG
  MET --> ENG
  AG --> ENG
  ENV --> ENG
  WJ --> NN
  NN -->|"setControl (qua lá chắn)"| ENG
  SC -->|"engine.scn + env"| ENG
  AI -->|"Directive đã kiểm + người xác nhận"| APP
  APP --> NN
  APP --> SC
  APP --> LR
  ENG --> LR
  APP --> REACT
  LR --> REACT
""",
)

add(
    "D2",
    "Thứ tự một bước mô phỏng",
    "Một vòng lặp khung hình của `LiveRenderer`: móc `beforeStep` (kịch bản rồi mạng nơ-ron), `LiveEngine.step`, móc `afterStep` (giám sát). "
    "Thứ tự cố định để mọi benchmark tái lập được.",
    """
sequenceDiagram
  autonumber
  participant R as LiveRenderer
  participant S as ScenarioRunner.step
  participant O as NeuralOrchestrator.step
  participant E as LiveEngine.step
  participant V as Environment.step
  participant A as Agents / Traffic / Metro
  participant M as LiveApp.monitor
  R->>S: beforeStep[0]
  Note over S: các sự kiện đang chạy đóng góp vào Contribution (cộng/nhân/max/min), commit() một lần
  S-->>E: engine.scn (demandMult, metroUtil, attractors, capMul, power) + thời tiết mục tiêu
  R->>O: beforeStep[1]
  Note over O: mỗi 15 s mô phỏng: 16 đặc trưng → chính sách → trộn gợi ý AI → lá chắn → setControl
  R->>E: step(0.5)
  E->>V: environment.step (thời tiết → lũ → công trình, cây, đồ vật, rác, mặt đất)
  E->>E: env.rain/wind, speedMul[l] = speedFactor × ướt × surface × capMul[l]
  E->>A: signals.update → agents.step → traffic.step → metro.step
  E->>E: mỗi 2 s floodMetro (ga ngầm đóng khi sâu hơn 0,15 m)
  R->>M: afterStep: mỗi 5 s mô phỏng lấy một SeriesPoint (tối đa 360)
""",
)

add(
    "D3",
    "Vòng đời của một tác tử (người)",
    "Tác tử không bao giờ bị tạo/hủy: khi ở trong tòa nhà nó chỉ vô hình. Bão làm tăng xác suất ở nhà/trú, lũ làm đi bộ chậm lại và có thể kẹt (stranded).",
    """
stateDiagram-v2
  [*] --> Dwelling
  Dwelling: Ở trong nhà (vô hình)
  Dwelling --> Departing: hết thời gian ở ~ Exp(meanDwell / rate(giờ))
  Dwelling --> Dwelling: bão → ở nhà (stay-home), trì hoãn 60–180 s
  Departing --> ChooseDest: qua bộ lọc demandThrottle và scnDemand
  ChooseDest: Chọn đích — 40 nhà lấy mẫu theo trọng số, gravity w·exp(−d/1200), Gumbel-max
  ChooseDest --> ChooseMode
  ChooseMode: Chọn phương thức — MNL V = ASC + β·T + phạt mưa + metroBias
  ChooseMode --> Walk: đi bộ
  ChooseMode --> Drive: xe máy / ô tô (A* routeDrive)
  ChooseMode --> Platform: đi bộ → metro → đi bộ
  Walk --> Arrived: vỉa hè, chờ đèn, băng qua
  Drive --> Arrived: IDM, dừng đèn đỏ, nhường
  Platform --> Riding: lên tàu khi tàu dừng (sức chứa)
  Riding --> Walk: xuống ga đích
  Walk --> Shelter: mưa to / gió → trú (shelterBoost)
  Shelter --> Walk
  Drive --> Abandoned: kẹt hơn 900 s
  Arrived --> Dwelling
""",
)

add(
    "D4",
    "Chuỗi nhân-quả: bão → thành phố sau bão",
    "Mọi vật thể có trạng thái vật lý đơn điệu (cummax) nên sau bão thành phố mang dấu vết: kính vỡ, mái bay, cây đổ chắn đường, biển rơi, rác dạt, bùn, mặt đường hỏng. "
    "Các vòng phản hồi (rác bít cống, ga ngầm ngập) làm hậu quả kéo dài.",
    """
flowchart LR
  RAIN["Mưa"] --> FLOOD["Flood (LISFLOOD-FP)<br/>độ sâu h, vận tốc"]
  RIVER["Tràn sông"] --> FLOOD
  WIND["Gió TB + giật OU"] --> STR["Structures<br/>kính / mái / sập"]
  WIND --> VEG["Vegetation<br/>nghiêng → đổ"]
  WIND --> FUR["Furniture<br/>đèn, biển, thùng rác, biển QC"]
  WIND --> DEB["Debris<br/>giấy, lá, cành, kính, tôn, gạch"]
  FLOOD --> STR
  FLOOD --> DEB
  FLOOD --> SURF["Surface<br/>bùn, hư hại mặt đường"]
  FLOOD --> MET["Metro<br/>ga ngầm đóng khi h > 0,15 m"]
  FLOOD --> PEDS["Người đi bộ chậm / kẹt"]
  STR --> DEB
  VEG --> OBS["Vật cản trên tuyến"]
  FUR --> OBS
  STR -->|"nhà sập: gạch đá"| OBS
  DEB -->|"kẹt cống"| CLOG["clog ↑ → cống kém"]
  CLOG --> FLOOD
  OBS --> TRAF["Traffic: tuyến bị chặn → tìm đường vòng"]
  SURF -->|"speedFactor"| TRAF
  BLACK["Mất điện"] --> SIGS["Đèn tắt → nhường đường"]
  BLACK --> PUMP["Trạm bơm dừng"]
  PUMP --> FLOOD
  SIGS --> TRAF
  CREW["Đội dọn dẹp"] -->|"gió dưới 15 m/s"| OBS
  CREW --> DEB
""",
)

add(
    "D5",
    "Mạng nơ-ron điều phối: suy luận và huấn luyện",
    "Một nhóm là vòng điều khiển 15 s với lá chắn tĩnh; nhóm kia là quy trình huấn luyện ngoại tuyến — CEM chỉnh 10 hệ số của teacher, chưng cất bằng behaviour cloning (Python/numpy), DAgger lặp, "
    "rồi so với 'off' trong benchmark.",
    """
flowchart TB
  subgraph LOOP["Vòng điều khiển (mỗi 15 s mô phỏng)"]
    K["Kpi + EnvKpi"] --> F["features.ts<br/>16 số đã chuẩn hóa cố định"]
    F --> P{"mode"}
    P -->|"off"| N["NEUTRAL_CONTROL"]
    P -->|"teacher"| T["teacherControl(f, θ)"]
    P -->|"nn"| M["Mlp.forward<br/>16→32→16→8 tanh, tanh, sigmoid"]
    T --> U["fromU: [0,1] → khoảng thật"]
    M --> U
    U --> H["trộn gợi ý AI<br/>trọng số ≤ 0,8, hết hạn"]
    N --> SH
    H --> SH["shield: kẹp biên · giới hạn tốc độ đổi · luật cứng<br/>(mất điện: giữ nguyên đèn; trời quang: không bóp nhu cầu)"]
    SH --> SC["LiveEngine.setControl"]
  end
  subgraph TRAIN["Huấn luyện (ngoại tuyến)"]
    CEM["nn_tune.ts — CEM trên θ (10 hệ số)<br/>mục tiêu: J(θ) − J(off)"] --> TH["theta_best.json → DEFAULT_THETA"]
    TH --> ROLL["nn_job.ts: rollout teacher<br/>(đặc trưng, nhãn U)"]
    ROLL --> BC["neural_orchestrator.py train<br/>Adam, MSE, numpy"]
    BC --> WJ["orchestrator_weights.json"]
    WJ --> DAG["DAgger: chạy mode nn trộn β, gán nhãn teacher"]
    DAG --> BC
    WJ --> EVAL["nn_eval.ts: off / teacher / nn<br/>seed và tỉ lệ giữ ngoài"]
  end
  WJ -.-> M
  TH -.-> T
""",
)

add(
    "D6",
    "Cầu nối AI ngoài — đầu ra LLM là dữ liệu không tin cậy",
    "Khóa API không bao giờ vào mã trình duyệt khi dùng proxy; mọi đề xuất phải qua trích JSON chặt, kẹp biên (`validateDirective`) và xác nhận của người dùng trước khi áp dụng.",
    """
sequenceDiagram
  autonumber
  actor U as Người dùng
  participant T as AiTab (React)
  participant L as LiveApp.askAi
  participant B as AiBridge.ask
  participant P as Provider (OpenAI-compat / Anthropic / proxy / cục bộ)
  participant X as ai-proxy.mjs (giữ khóa)
  participant Q as LLM bên ngoài
  U->>T: prompt (hoặc tự động khi kịch bản bắt đầu / kết thúc)
  T->>L: askAi(phase, prompt, result?)
  L->>B: snapshot thành phố (CitySnapshot)
  B->>B: prompts.ts: dữ liệu trong thẻ city_data, yêu cầu trong user_request
  B->>P: call(AiRequest: system, user, maxTokens, temperature, signal)
  alt dùng proxy
    P->>X: POST 127.0.0.1:8787 (giới hạn 64 KB, CORS allow-list, rate-limit)
    X->>Q: gọi API kèm khóa trong biến môi trường
    Q-->>X: văn bản
    X-->>P: văn bản (không log khóa)
  else gọi trực tiếp
    P->>Q: gọi API bằng khóa người dùng nhập (chỉ ở bộ nhớ)
    Q-->>P: văn bản
  end
  P-->>B: văn bản
  B->>B: extractJson → validateDirective (kẹp biên, ≤12 tham số, ≤40 sự kiện, weight ≤ 0,8)
  B-->>L: AiOutcome (lời giải thích + Directive + cảnh báo + nhãn "không phải LLM" nếu cục bộ)
  L-->>T: AiEntry (decision = pending)
  U->>T: Áp dụng / Bỏ qua
  T->>L: applyProposal(entry, {control, params, events})
  L->>L: control → orch.setHint (qua lá chắn), params → draft, events → builder / kịch bản AI
""",
)

add(
    "D7",
    "Động cơ kịch bản (plugin) và kết quả",
    "Sự kiện là plugin đăng ký qua `registerEvent`; mỗi bước các sự kiện đang hoạt động chỉ *đóng góp* (không ghi trực tiếp), `commit()` hợp thành một lần nên chồng sự kiện không ghi đè nhau.",
    """
flowchart LR
  JSON["JSON người dùng / preset / AI"] --> PARSE["parseEvent<br/>kẹp biên · bí danh khóa · cảnh báo khóa lạ"]
  REG["registry: 14 plugin<br/>rain wind fog heat river_overflow blackout closure metro<br/>accident trees fire surge crowd ped"] --> PARSE
  PARSE --> DEF["ScenarioDef<br/>(tối thiểu 60 s, tối đa 60 sự kiện)"]
  DEF --> RUN["ScenarioRunner.start"]
  RUN --> STEP["step(dt): mỗi plugin onTick → Contribution"]
  STEP --> COM["commit()<br/>mưa: cộng · gió, sương: max · nhu cầu: nhân<br/>đóng đường: OR · sức chứa: min · điện: min · metro: max · điểm hút: danh sách"]
  COM --> ENGIN["engine.scn + weather target + metro + vật cản"]
  RUN --> SAMP["mỗi 10 s: takeSample → SeriesPoint"]
  RUN --> BEF["ảnh chụp trước"]
  RUN --> AFT["ảnh chụp sau"]
  SAMP --> RES["buildResult<br/>đỉnh · hồi phục · chuỗi"]
  BEF --> RES
  AFT --> RES
  RES --> CMP["buildComparison — 22 dòng trước/sau<br/>summarize · aiSeries"]
""",
)

add(
    "D8",
    "Cây thành phần giao diện",
    "`LiveApp` là bộ điều khiển không phụ thuộc React; `HanoiLiveViewer` chỉ là lớp trình bày mỏng, mỗi tab đọc trạng thái từ `LiveApp`.",
    """
flowchart TB
  PG["HanoiLivePage / liveMain.tsx"] --> V["HanoiLiveViewer"]
  V --> CV["canvas Three.js (CityScene + LiveRenderer)"]
  V --> TABS["Thanh tab"]
  V --> MON["MonitorPanel — 7 nhóm thông số thực tế, thời gian thực"]
  V --> HUD["HUD: giờ, tốc độ, fps"]
  TABS --> CT["CityTab<br/>chạy/dừng, tốc độ ×1…×64, camera, phóng đại nước"]
  TABS --> PT["ParamsTab<br/>sinh từ PARAM_SPECS; khóa khi kịch bản chạy"]
  TABS --> ST["ScenarioTab<br/>preset, trình dựng, nhập/xuất JSON"]
  TABS --> AT["AiTab<br/>nhà cung cấp, prompt, đề xuất, chế độ NN"]
  TABS --> RT["ResultTab<br/>trước/sau, tóm tắt, biểu đồ, lời AI"]
  CT --> APP["LiveApp"]
  PT --> APP
  ST --> APP
  AT --> APP
  RT --> APP
  MON --> APP
  APP --> ENGINE["LiveEngine · ScenarioRunner · NeuralOrchestrator · AiBridge"]
""",
)

add(
    "D9",
    "Thành phần của LiveEngine",
    "Quan hệ sở hữu giữa các lớp chính (thành phần, không phải kế thừa).",
    """
classDiagram
  class LiveEngine {
    +step(dt)
    +setControl(c)
    +kpi() Kpi
    +ctrl Control
    +scn ScenarioInputs
    +heldStations Set
  }
  class World
  class Router
  class Signals
  class Traffic
  class Metro
  class Agents
  class Environment
  class Terrain
  class Weather
  class Flood
  class Structures
  class Vegetation
  class Furniture
  class Debris
  class Surface
  LiveEngine *-- World
  LiveEngine *-- Router
  LiveEngine *-- Signals
  LiveEngine *-- Traffic
  LiveEngine *-- Metro
  LiveEngine *-- Agents
  LiveEngine *-- Environment
  Environment *-- Terrain
  Environment *-- Weather
  Environment *-- Flood
  Environment *-- Structures
  Environment *-- Vegetation
  Environment *-- Furniture
  Environment *-- Debris
  Environment *-- Surface
  Agents ..> Traffic : spawn xe
  Agents ..> Metro : enqueue
  Traffic ..> Signals : khung đèn
  Environment ..> Traffic : vật cản, speedFactor
""",
)
