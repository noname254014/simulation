/**
 * LiveApp: the framework-free controller of the living city.  It owns the engine, the 3D renderer, the neural orchestrator, the scenario runner,
 * the external-AI bridge and the real-time monitor, and exposes plain methods / readable state for the React view (components/HanoiLiveViewer.tsx).
 *
 *   per engine step (renderer hooks):   runner.step(dt)  ->  orchestrator.step(engine)  ->  engine.step(dt)  ->  monitor sample (every 5 sim-s)
 *
 * Rules enforced here (not in the UI):
 *   - the parameter panel only edits the calm city; it is rejected while a scenario is running (scenario != parameters),
 *   - AI output is never applied automatically: `proposeFromAi` stores a pending proposal, `applyProposal` is the human confirmation,
 *   - scenario events proposed by the AI go through `makeScenario` (registry validation) like any other event record.
 */
import { CityScene } from "../../hanoiCity/CityScene";
import type { CityBundle } from "../../hanoiCity/types";
import { AiBridge, type AiOutcome } from "../ai/bridge";
import { MAX_AI_WEIGHT, type Directive } from "../ai/directive";
import type { ThresholdIndex } from "../ensemble/aggregate";
import type { Storm } from "../ensemble/design";
import type { Baseline } from "../ensemble/member";
import { startEnsemble, type EnsembleRun } from "../ensemble/runner";
import { LocalHeuristicProvider } from "../ai/local";
import { AnthropicProvider } from "../ai/anthropic";
import { OpenAiCompatProvider } from "../ai/openaiCompat";
import type { AiProvider } from "../ai/provider";
import { ProxyProvider } from "../ai/proxy";
import { buildSnapshot, type AiPhase, type ScenarioInfo } from "../ai/prompts";
import { LiveEngine } from "../engine";
import { aiSeries, makeScenario, ScenarioRunner, summarize, takeSample, type ScenarioDef, type ScenarioResult, type SeriesPoint } from "../events";
import type { WeightsFile } from "../nn/mlp";
import { NeuralOrchestrator, type OrchMode } from "../nn/orchestrator";
import { DEFAULT_PARAMS, PARAM_SPECS, cloneParams, getPath, sanitizeParams, setPath, type Params } from "../params";
import { LiveRenderer, STEP_DT } from "../render/LiveRenderer";
import type { MetroPlan } from "../render/metroPlan";
import { followsRealTime, vietnamNow } from "../realtime";
import { World } from "../world";

export type ProviderKind = "local" | "openai" | "anthropic" | "proxy";

export interface ProviderConfig {
  kind: ProviderKind;
  baseUrl: string;
  apiKey: string;
  model: string;
  proxyUrl: string;
}

export const DEFAULT_PROVIDER: ProviderConfig = { kind: "local", baseUrl: "https://api.openai.com/v1", apiKey: "", model: "gpt-4o-mini", proxyUrl: "http://127.0.0.1:8787/chat" };

export interface BuilderEvent {
  uid: number;
  type: string;
  startMin: number;
  durationMin: number;
  vals: Record<string, number | string>;
}

export interface AiEntry {
  id: number;
  phase: AiPhase;
  prompt: string;
  outcome: AiOutcome | null; // null while pending
  /** human decision on the directive: pending / applied / dismissed / none (no directive) */
  decision: "pending" | "applied" | "dismissed" | "none";
  applied?: string[];
  simT: number;
}

export interface ControllerView {
  /** engine / scene state used by the HUD */
  fps: number;
  achievedSpeed: number;
  simTime: number;
  hour: number;
}

export function providerFrom(cfg: ProviderConfig): AiProvider {
  switch (cfg.kind) {
    case "openai":
      return new OpenAiCompatProvider({ baseUrl: cfg.baseUrl, apiKey: cfg.apiKey, model: cfg.model });
    case "anthropic":
      return new AnthropicProvider({ baseUrl: cfg.baseUrl.includes("openai.com") ? "https://api.anthropic.com" : cfg.baseUrl, apiKey: cfg.apiKey, model: cfg.model });
    case "proxy":
      return new ProxyProvider(cfg.proxyUrl);
    default:
      return new LocalHeuristicProvider();
  }
}

const MONITOR_PERIOD_S = 5;
const MONITOR_MAX = 360;

export class LiveApp {
  engine: LiveEngine;
  readonly scene: CityScene;
  readonly renderer: LiveRenderer;
  readonly orch = new NeuralOrchestrator();
  runner: ScenarioRunner;
  bridge: AiBridge;
  providerCfg: ProviderConfig = { ...DEFAULT_PROVIDER };
  /** parameters as edited in the panel (draft) and as applied to the running city */
  draft: Params;
  applied: Params;
  /** rolling real-time series (every 5 simulated seconds) for the monitoring panel */
  readonly monitor: SeriesPoint[] = [];
  readonly ai: AiEntry[] = [];
  lastResult: ScenarioResult | null = null;
  /** events proposed by the AI, waiting to be run as a scenario by the human */
  aiScenario: ScenarioDef | null = null;
  /** scenario currently loaded in the "Kịch bản" tab (preset / user built / AI) */
  selected: ScenarioDef | null = null;
  autoAi = true;
  /** events of the scenario builder (kept here so the tab can unmount without losing them) */
  builder: BuilderEvent[] = [];
  builderName = "Kịch bản của tôi";
  /** flood ensemble: settings of the next run, the latest run, and what the map shows of it */
  ensembleStorm: Storm = { totalMm: 100, durationMin: 60 };
  ensembleSize = 16;
  ensembleThreshold: ThresholdIndex = 0;
  ensembleShow = true;
  ensemble: EnsembleRun | null = null;
  private shownMembers = 0;
  weightsInfo: { loaded: boolean; meta: Record<string, unknown> | null; note: string } = { loaded: false, meta: null, note: "chưa tải" };
  stats: ControllerView = { fps: 0, achievedSpeed: 0, simTime: 0, hour: 0 };
  notice = "";
  private nextAiId = 1;
  private readonly bundle: CityBundle;
  private readonly world: World;
  /** the metro line under construction, and the city with it in service (built on first use) */
  metroPlan: MetroPlan | null = null;
  metroPreview = false;
  private previewWorld: World | null = null;
  private sinceMon = 0;

  constructor(canvas: HTMLCanvasElement, bundle: CityBundle, params: Params = DEFAULT_PARAMS) {
    this.bundle = bundle;
    this.world = new World(bundle);
    this.draft = cloneParams(params);
    this.applied = cloneParams(params);
    this.engine = new LiveEngine(bundle, this.applied, this.world);
    this.scene = new CityScene(canvas, bundle);
    this.renderer = new LiveRenderer(this.scene, this.engine);
    this.runner = this.makeRunner();
    this.bridge = new AiBridge(providerFrom(this.providerCfg));
    this.orch.mode = "teacher";
    this.renderer.beforeStep.push((e) => {
      this.runner.step(STEP_DT);
      if (this.applied.nn.enabled < 0.5) this.orch.mode = "off";
      this.orch.step(e);
    });
    this.renderer.afterStep.push((e) => this.afterStep(e));
    this.renderer.onStats = (s) => {
      this.stats = { fps: s.fps, achievedSpeed: s.achievedSpeed, simTime: s.simTime, hour: s.hour };
    };
    this.scene.start();
    this.sample();
  }

  /* ------------------------------------------------------------------------------------------------ orchestrator */

  /** Load trained weights (JSON of schema hanoi-orchestrator-weights/1) from a URL; falls back to the rule teacher if missing. */
  async loadWeights(url: string): Promise<void> {
    try {
      const r = await fetch(url);
      if (!r.ok || !(r.headers.get("content-type") ?? "").includes("json")) throw new Error(r.ok ? "không có tệp trọng số" : `HTTP ${r.status}`);
      const j = (await r.json()) as WeightsFile;
      this.orch.loadWeights(j);
      this.weightsInfo = { loaded: true, meta: j.meta ?? null, note: "đã tải trọng số mạng nơ-ron" };
      this.orch.mode = "nn";
    } catch (e) {
      this.weightsInfo = { loaded: false, meta: null, note: `chưa có trọng số (${String((e as Error).message)}): dùng bộ giáo viên theo quy tắc` };
      this.orch.mode = "teacher";
    }
  }

  setOrchMode(m: OrchMode): void {
    if (m === "nn" && !this.orch.mlp) m = "teacher";
    this.orch.mode = m;
    this.applied.nn.enabled = m === "off" ? 0 : 1;
    this.engine.params.nn.enabled = this.applied.nn.enabled;
    this.draft.nn.enabled = this.applied.nn.enabled;
    if (m === "off") this.engine.setControl({ cycleMult: 1, adaptGain: 1, speedFactor: 1, demandThrottle: 1, metroBias: 0, metroDwellMult: 1, riskAversion: 1, shelterBoost: 1 });
  }

  /* ------------------------------------------------------------------------------------------------ parameters */

  get locked(): boolean {
    return this.runner.state === "running";
  }

  /** Edit one parameter of the draft.  "live" ones also take effect immediately in the running city. Rejected while a scenario runs. */
  setParam(path: string, value: number): boolean {
    if (this.locked) {
      this.notice = "Đang chạy kịch bản: bảng thông số bị khóa (thông số chỉ chỉnh thành phố trước mô phỏng).";
      return false;
    }
    const spec = PARAM_SPECS.find((s) => s.path === path);
    if (!spec || !Number.isFinite(value)) return false;
    const v = Math.min(spec.max, Math.max(spec.min, value));
    setPath(this.draft, path, v);
    if (spec.applies === "live") {
      setPath(this.applied, path, v);
      setPath(this.engine.params, path, v);
      if (path === "nn.enabled") this.setOrchMode(v >= 0.5 ? (this.orch.mlp ? "nn" : "teacher") : "off");
    }
    return true;
  }

  /** Parameters whose draft value differs from the applied one and need a city rebuild. */
  pendingRebuild(): string[] {
    return PARAM_SPECS.filter((s) => s.applies === "rebuild" && getPath(this.draft, s.path) !== getPath(this.applied, s.path)).map((s) => s.path);
  }

  /** (Re)create the city with the draft parameters (people and objects are re-generated; the camera stays). */
  rebuild(params?: Params): void {
    if (this.runner.state === "running") this.runner.stop();
    this.clearEnsemble(); // the map belongs to the city it was computed on
    this.applied = sanitizeParams(params ?? this.draft);
    this.draft = cloneParams(this.applied);
    const world = this.metroPreview && this.previewWorld ? this.previewWorld : this.world;
    this.engine = new LiveEngine(this.bundle, this.applied, world);
    this.renderer.setEngine(this.engine);
    this.runner = this.makeRunner();
    this.orch.reset();
    this.orch.hint = null;
    this.monitor.length = 0;
    this.lastResult = null;
    this.sinceMon = 0;
    this.sample();
    this.notice = "Đã khởi tạo lại thành phố với thông số mới.";
  }

  resetDefaults(): void {
    // the defaults describe the city, not the moment: keep the time of day if it is the real one
    this.rebuild(this.followingRealTime() ? { ...DEFAULT_PARAMS, clockStartH: vietnamNow().hour } : DEFAULT_PARAMS);
  }

  /* ------------------------------------------------------------------------------------------------ real time, planned metro */

  followingRealTime(): boolean {
    return followsRealTime(this.engine.hour(), vietnamNow().hour);
  }

  /** Restart the city at the current time in Hanoi. */
  syncClock(): void {
    const keep = cloneParams(this.applied);
    keep.clockStartH = vietnamNow().hour;
    this.renderer.speed = 1;
    this.renderer.playing = true;
    this.rebuild(keep);
    this.notice = "Đã đồng bộ với giờ Hà Nội.";
  }

  setMetroPlan(plan: MetroPlan): void {
    this.metroPlan = plan;
    this.renderer.setMetroPlan(plan);
  }

  /** Preview of the line in service: the city is rebuilt with the line, and people use it.  Everything about its operation is assumed. */
  setMetroPreview(on: boolean): void {
    const plan = this.metroPlan;
    if (!plan || on === this.metroPreview) return;
    if (on) this.previewWorld ??= new World({ ...this.bundle, metro: [...this.bundle.metro, plan.line] });
    this.metroPreview = on;
    this.renderer.setMetroPreview(on);
    const keep = cloneParams(this.applied);
    keep.clockStartH = this.engine.hour();
    this.rebuild(keep);
    this.notice = on ? "Xem trước tuyến 2: thành phố giả định đã có metro (tàu và hành khách do mô hình tạo)." : "Đã trở lại hiện trạng: tuyến 2 đang thi công, chưa có tàu.";
  }

  /* ------------------------------------------------------------------------------------------------ scenarios */

  private makeRunner(): ScenarioRunner {
    const r = new ScenarioRunner(this.engine);
    r.onFinish = (res, aborted) => {
      this.lastResult = res;
      if (!aborted && this.autoAi) void this.askAi("end", "", res);
    };
    return r;
  }

  startScenario(def: ScenarioDef): void {
    if (this.runner.state === "running") this.runner.stop();
    this.runner.start(def);
    this.selected = def;
    this.lastResult = null;
    this.renderer.playing = true;
    if (this.autoAi) void this.askAi("start", "");
  }

  stopScenario(): void {
    this.runner.stop();
  }

  private scenarioInfo(): ScenarioInfo | null {
    const d = this.runner.def ?? this.selected;
    if (!d) return null;
    return {
      name: d.name,
      description: d.description,
      durationMin: Math.round(d.durationS / 60),
      elapsedMin: Math.round(this.runner.t / 60),
      events: d.events.map((e) => ({ type: e.type, atMin: Math.round(e.t0 / 6) / 10, summary: `${e.label} (${Math.round((e.t1 - e.t0) / 60)} phút)` })),
    };
  }

  /* ------------------------------------------------------------------------------------------------ external AI */

  configureProvider(cfg: ProviderConfig): void {
    this.providerCfg = { ...cfg };
    this.bridge.provider = providerFrom(cfg);
  }

  /** Ask the AI (phase "start" | "advanced" | "end").  Never applies anything: the directive waits for the human. */
  async askAi(phase: AiPhase, prompt: string, result?: ScenarioResult): Promise<AiEntry> {
    const text = phase === "end" && result ? `${prompt}\n${summarize(result).join("\n")}`.trim() : prompt;
    const entry: AiEntry = { id: this.nextAiId++, phase, prompt: text, outcome: null, decision: "pending", simT: Math.round(this.engine.t) };
    this.ai.unshift(entry);
    if (this.ai.length > 40) this.ai.pop();
    const snap = buildSnapshot(this.engine, this.orch, this.scenarioInfo(), result ? aiSeries(result) : undefined);
    const out = await this.bridge.ask(phase, text, snap);
    entry.outcome = out;
    entry.decision = out.ok && out.directive && (Object.keys(out.directive.control).length || out.directive.params.length || out.directive.events.length) ? "pending" : "none";
    return entry;
  }

  /**
   * Human confirmation of an AI directive.  `parts` selects what to apply.  Control hints become an expiring, weight-capped hint of the orchestrator
   * (still passing through the safety shield); live parameters are applied to the running city (not while a scenario runs); rebuild parameters
   * are written to the draft (the user rebuilds); events become a scenario the user can run.
   */
  applyProposal(entry: AiEntry, parts: { control: boolean; params: boolean; events: boolean }): string[] {
    const d: Directive | null | undefined = entry.outcome?.directive;
    if (!d || entry.decision !== "pending") return [];
    const done: string[] = [];
    if (parts.control && Object.keys(d.control).length && this.orch.mode !== "off") {
      this.orch.setHint({ control: d.control, weight: Math.min(MAX_AI_WEIGHT, d.weight), until: this.engine.t + d.durationMin * 60, source: `AI#${entry.id}` });
      done.push(`gợi ý điều khiển (${Object.keys(d.control).join(", ")}) trọng số ${Math.min(MAX_AI_WEIGHT, d.weight).toFixed(2)} trong ${d.durationMin} phút`);
    }
    if (parts.params && d.params.length) {
      if (this.locked) done.push("bỏ qua thông số: đang chạy kịch bản");
      else {
        let need = false;
        for (const p of d.params) {
          if (this.setParam(p.path, p.value)) {
            done.push(`${p.path} = ${p.value}`);
            if (PARAM_SPECS.find((s) => s.path === p.path)?.applies === "rebuild") need = true;
          }
        }
        if (need) done.push("một số thông số cần bấm “Khởi tạo lại thành phố”");
      }
    }
    if (parts.events && d.events.length) {
      const dur = Math.max(600, ...d.events.map((e) => (Number(e.startMin ?? 0) + Number(e.durationMin ?? 10)) * 60 + 600));
      const { def, warnings } = makeScenario(`ai-${entry.id}`, `AI đề xuất #${entry.id}`, d.summary || "Kịch bản do AI đề xuất", dur, d.events, "ai");
      this.aiScenario = def;
      this.selected = def;
      done.push(`kịch bản ${def.events.length} sự kiện đã được kiểm tra${warnings.length ? ` (${warnings.length} cảnh báo)` : ""} — mở tab Kịch bản để chạy`);
    }
    entry.decision = "applied";
    entry.applied = done;
    return done;
  }

  dismissProposal(entry: AiEntry): void {
    if (entry.decision === "pending") entry.decision = "dismissed";
  }

  /* ------------------------------------------------------------------------------------------------ flood ensemble */

  private baseline(): Baseline {
    const w = this.applied.world;
    return { drainMmH: w.drainMmH, infiltrationMmH: w.infiltrationMmH, pumpM3s: w.pumpM3s };
  }

  /** Run the design storm many times on the city's terrain, in background workers. */
  runEnsemble(): void {
    this.clearEnsemble();
    try {
      this.ensemble = startEnsemble(
        this.engine.environment.terrain,
        { storm: { ...this.ensembleStorm }, members: this.ensembleSize, seed: this.applied.seed, base: this.baseline() },
        () => this.refreshEnsembleView(),
      );
      this.ensembleShow = true;
    } catch (e) {
      this.notice = `Không chạy được tổ hợp: ${(e as Error).message}`;
    }
  }

  cancelEnsemble(): void {
    this.ensemble?.cancel();
  }

  clearEnsemble(): void {
    this.ensemble?.cancel();
    this.ensemble = null;
    this.shownMembers = 0;
    this.renderer.setAnalysis(null);
  }

  /** True when drainage or pumping changed since the run, so the map no longer describes the city as configured. */
  ensembleStale(): boolean {
    const r = this.ensemble;
    if (!r) return false;
    const now = this.baseline();
    return (Object.keys(now) as (keyof Baseline)[]).some((k) => now[k] !== r.config.base[k]);
  }

  setEnsembleView(show: boolean, threshold: ThresholdIndex = this.ensembleThreshold): void {
    this.ensembleShow = show;
    this.ensembleThreshold = threshold;
    this.shownMembers = 0;
    this.refreshEnsembleView();
  }

  private refreshEnsembleView(): void {
    const r = this.ensemble;
    if (!r || !this.ensembleShow || r.aggregate.members === 0) {
      this.shownMembers = 0;
      this.renderer.setAnalysis(null);
      return;
    }
    if (r.aggregate.members === this.shownMembers) return; // progress messages do not change the map
    this.shownMembers = r.aggregate.members;
    this.renderer.setAnalysis(r.aggregate.probability(this.ensembleThreshold));
  }

  /* ------------------------------------------------------------------------------------------------ monitor */

  private afterStep(e: LiveEngine): void {
    this.sinceMon += STEP_DT;
    if (this.sinceMon >= MONITOR_PERIOD_S) {
      this.sinceMon = 0;
      this.sample();
    }
    void e;
  }

  private sample(): void {
    const p = takeSample(this.engine, this.engine.t).point;
    this.monitor.push(p);
    if (this.monitor.length > MONITOR_MAX) this.monitor.shift();
  }

  dispose(): void {
    this.ensemble?.cancel();
    this.runner.stop();
    this.renderer.dispose();
    this.scene.dispose();
  }
}
