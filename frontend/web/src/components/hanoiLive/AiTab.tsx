import { useState } from "react";
import { DEFAULT_PROVIDER, type AiEntry, type LiveApp, type ProviderConfig, type ProviderKind } from "../../lib/hanoiLive/app/LiveApp";
import { CONTROL_SPECS } from "../../lib/hanoiLive/nn/specs";
import type { OrchMode } from "../../lib/hanoiLive/nn/orchestrator";
import { fmt } from "./common";

const PHASE: Record<AiEntry["phase"], string> = { advanced: "Nâng cao", start: "Bắt đầu mô phỏng", end: "Kết thúc mô phỏng" };
const STORE = "hanoiLive.ai";

function loadCfg(): ProviderConfig {
  try {
    const raw = localStorage.getItem(STORE);
    if (raw) return { ...DEFAULT_PROVIDER, ...(JSON.parse(raw) as Partial<ProviderConfig>) };
  } catch {
    /* storage may be unavailable */
  }
  return { ...DEFAULT_PROVIDER };
}

function Entry({ app, e }: { app: LiveApp; e: AiEntry }) {
  const [parts, setParts] = useState({ control: true, params: true, events: true });
  const [, force] = useState(0);
  const o = e.outcome;
  const d = o?.directive ?? null;
  return (
    <article className="hl-ai" aria-label={`Trả lời AI #${e.id}`}>
      <header>
        <b>{PHASE[e.phase]}</b>
        <span className="hc-note"> · mô phỏng t={fmt(e.simT)} s</span>
        {o && <span className={`hl-tag ${o.isLLM ? "" : "hl-dirty"}`}>{o.isLLM ? `${o.providerLabel} · ${o.model}` : "bộ phân tích cục bộ — KHÔNG phải mô hình ngôn ngữ"}</span>}
      </header>
      {e.prompt && <p className="hl-q">“{e.prompt.slice(0, 400)}”</p>}
      {!o && <p className="hc-note">Đang chờ trả lời…</p>}
      {o && !o.ok && <p className="hl-err" role="alert">Lỗi: {o.error}</p>}
      {o?.ok && <p className="hl-narr">{o.narrative || "(không có lời giải thích)"}</p>}
      {o && o.warnings.length > 0 && <ul className="hl-warn">{o.warnings.slice(0, 6).map((w, i) => <li key={i}>{w}</li>)}</ul>}
      {d && e.decision !== "none" && (
        <div className="hl-dir">
          <div><b>Đề xuất</b> (đã qua kiểm tra lược đồ; trọng số ≤ 0,8; vẫn đi qua lá chắn an toàn): {d.summary || "—"}</div>
          {Object.keys(d.control).length > 0 && (
            <label className="hc-tog"><input type="checkbox" checked={parts.control} disabled={e.decision !== "pending"} onChange={(ev) => setParts({ ...parts, control: ev.target.checked })} />
              Điều khiển trong {d.durationMin} phút (w={d.weight.toFixed(2)}): {Object.entries(d.control).map(([k, v]) => `${k}=${Number(v).toFixed(2)}`).join(", ")}</label>
          )}
          {d.params.length > 0 && (
            <label className="hc-tog"><input type="checkbox" checked={parts.params} disabled={e.decision !== "pending"} onChange={(ev) => setParts({ ...parts, params: ev.target.checked })} />
              Thông số: {d.params.map((p) => `${p.path}=${p.value}`).join(", ")}</label>
          )}
          {d.events.length > 0 && (
            <label className="hc-tog"><input type="checkbox" checked={parts.events} disabled={e.decision !== "pending"} onChange={(ev) => setParts({ ...parts, events: ev.target.checked })} />
              {d.events.length} sự kiện kịch bản: {d.events.map((x) => x.type).join(", ")}</label>
          )}
          {e.decision === "pending" ? (
            <div className="hc-row">
              <button type="button" className="hc-btn hl-primary" onClick={() => { app.applyProposal(e, parts); force((n) => n + 1); }}>Áp dụng phần đã chọn</button>
              <button type="button" className="hc-btn" onClick={() => { app.dismissProposal(e); force((n) => n + 1); }}>Bỏ qua</button>
            </div>
          ) : (
            <p className="hc-note">{e.decision === "applied" ? `Đã áp dụng: ${(e.applied ?? []).join("; ") || "không có gì"}` : "Đã bỏ qua."}</p>
          )}
        </div>
      )}
    </article>
  );
}

export function AiTab({ app }: { app: LiveApp }) {
  const [cfg, setCfg] = useState<ProviderConfig>(loadCfg);
  const [remember, setRemember] = useState(false);
  const [prompt, setPrompt] = useState("");
  const [busy, setBusy] = useState(false);
  const [, force] = useState(0);
  const o = app.orch;
  const d = o.last;
  const apply = (): void => {
    app.configureProvider(cfg);
    try {
      if (remember) localStorage.setItem(STORE, JSON.stringify(cfg));
      else localStorage.setItem(STORE, JSON.stringify({ ...cfg, apiKey: "" }));
    } catch {
      /* ignore */
    }
    force((n) => n + 1);
  };
  const send = async (): Promise<void> => {
    if (!prompt.trim()) return;
    setBusy(true);
    try {
      await app.askAi("advanced", prompt.trim());
    } finally {
      setBusy(false);
      force((n) => n + 1);
    }
  };
  const MODES: { id: OrchMode; label: string }[] = [
    { id: "off", label: "Tắt" },
    { id: "teacher", label: "Quy tắc" },
    { id: "nn", label: "Mạng nơ-ron" },
  ];
  return (
    <div>
      <div className="hc-h" style={{ marginTop: 0 }}>Mạng nơ-ron điều phối (chạy ngầm)</div>
      <div className="hc-row" role="group" aria-label="Chế độ điều phối">
        {MODES.map((m) => (
          <button key={m.id} type="button" className="hc-btn" aria-pressed={o.mode === m.id} disabled={m.id === "nn" && !o.mlp} onClick={() => { app.setOrchMode(m.id); force((n) => n + 1); }}>{m.label}</button>
        ))}
      </div>
      <p className="hc-note">
        MLP 16→32→16→8 quan sát 16 chỉ số thành phố (mưa, gió, hàng đợi, ngập, mất điện…) và điều chỉnh 8 núm (chu kỳ đèn, tốc độ khuyến cáo, điều tiết nhu cầu, metro, mức trú ẩn…) mỗi 15 s qua lá chắn an toàn. {app.weightsInfo.note}.
        {app.weightsInfo.meta && <> Nguồn huấn luyện: {JSON.stringify(app.weightsInfo.meta).slice(0, 220)}</>}
      </p>
      {d && (
        <table className="hl-table" aria-label="Quyết định gần nhất">
          <thead><tr><th>Núm</th><th>Áp dụng</th><th>Đề xuất</th></tr></thead>
          <tbody>
            {CONTROL_SPECS.map((c) => (
              <tr key={c.key}>
                <td>{c.key}</td>
                <td>{d.applied[c.key].toFixed(2)}<span className="hl-bar"><i style={{ width: `${((d.applied[c.key] - c.lo) / (c.hi - c.lo)) * 100}%` }} /></span></td>
                <td>{d.proposed[c.key].toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {d && d.shield.length > 0 && <p className="hc-note">Lá chắn đã can thiệp: {d.shield.join(", ")}</p>}

      <div className="hc-h">AI ngoài — chế độ nâng cao</div>
      <div className="hl-field">
        <label htmlFor="hl-pk">Nhà cung cấp</label>
        <select id="hl-pk" value={cfg.kind} onChange={(e) => setCfg({ ...cfg, kind: e.target.value as ProviderKind })}>
          <option value="local">Bộ phân tích cục bộ (không cần khóa, không phải LLM)</option>
          <option value="proxy">Proxy cục bộ (khóa nằm ở máy chủ — khuyến nghị)</option>
          <option value="openai">API tương thích OpenAI (gọi trực tiếp từ trình duyệt)</option>
          <option value="anthropic">API Anthropic (gọi trực tiếp từ trình duyệt)</option>
        </select>
      </div>
      {cfg.kind === "proxy" && <div className="hl-field"><label htmlFor="hl-pu">Địa chỉ proxy</label><input id="hl-pu" type="text" value={cfg.proxyUrl} onChange={(e) => setCfg({ ...cfg, proxyUrl: e.target.value })} /><p className="hc-note">Chạy: <code>AI_API_KEY=… AI_KIND=openai|anthropic node scripts/ai-proxy.mjs</code></p></div>}
      {(cfg.kind === "openai" || cfg.kind === "anthropic") && (
        <>
          <div className="hl-field"><label htmlFor="hl-bu">Base URL</label><input id="hl-bu" type="text" value={cfg.baseUrl} onChange={(e) => setCfg({ ...cfg, baseUrl: e.target.value })} /></div>
          <div className="hl-field"><label htmlFor="hl-md">Model</label><input id="hl-md" type="text" value={cfg.model} onChange={(e) => setCfg({ ...cfg, model: e.target.value })} /></div>
          <div className="hl-field"><label htmlFor="hl-ak">Khóa API</label><input id="hl-ak" type="password" autoComplete="off" value={cfg.apiKey} onChange={(e) => setCfg({ ...cfg, apiKey: e.target.value })} /></div>
          <label className="hc-tog"><input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />Nhớ khóa trong trình duyệt này (localStorage — không khuyến nghị trên máy dùng chung)</label>
          <p className="hc-note">Khóa gửi thẳng từ trình duyệt tới nhà cung cấp, không đi qua máy chủ của dự án. Dùng proxy cục bộ nếu muốn giữ khóa ngoài trình duyệt.</p>
        </>
      )}
      <div className="hc-row">
        <button type="button" className="hc-btn" onClick={apply}>Áp dụng cấu hình</button>
      </div>
      <p className="hc-note">Đang dùng: <b>{app.bridge.provider.label}</b>{app.bridge.provider.isLLM ? "" : " — chỉ là quy tắc, không phải mô hình ngôn ngữ"}.</p>
      <label className="hc-tog"><input type="checkbox" checked={app.autoAi} onChange={(e) => { app.autoAi = e.target.checked; force((n) => n + 1); }} />Tự gọi AI khi bắt đầu và kết thúc kịch bản</label>

      <div className="hl-field">
        <label htmlFor="hl-pr">Prompt nâng cao</label>
        <textarea id="hl-pr" rows={3} value={prompt} maxLength={1200} onChange={(e) => setPrompt(e.target.value)} placeholder="VD: Trời sắp mưa lớn, hãy đề xuất cách điều phối giao thông và cho dân trú ẩn; tạo kịch bản mưa 150 mm kèm mất điện." />
        <button type="button" className="hc-btn hl-primary" disabled={busy || !prompt.trim()} onClick={() => void send()}>{busy ? "Đang hỏi…" : "Gửi cho AI"}</button>
      </div>
      <p className="hc-note">AI nhận ảnh chụp số liệu thành phố; kết quả chỉ là <b>đề xuất</b> — chỉ áp dụng sau khi bạn bấm xác nhận, luôn bị giới hạn bởi lược đồ và lá chắn an toàn.</p>
      {app.ai.map((e) => <Entry key={e.id} app={app} e={e} />)}
    </div>
  );
}
