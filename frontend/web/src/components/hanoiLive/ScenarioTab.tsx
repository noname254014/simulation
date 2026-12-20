import { useState } from "react";
import type { BuilderEvent, LiveApp } from "../../lib/hanoiLive/app/LiveApp";
import { PRESETS, getPlugin, listPlugins, makeScenario, parseEvents, type ScenarioDef } from "../../lib/hanoiLive/events";
import { EVENT_COLOUR, downloadJson, fmt } from "./common";

let uid = 1;

function EventBar({ def, t }: { def: ScenarioDef; t: number }) {
  const D = Math.max(1, def.durationS);
  return (
    <div className="hl-timeline" aria-label="Dòng thời gian kịch bản">
      {def.events.map((ev, i) => (
        <div key={i} className="hl-tl-ev" title={`${ev.label}: ${Math.round(ev.t0 / 60)}–${Math.round(ev.t1 / 60)} phút`} style={{ left: `${(ev.t0 / D) * 100}%`, width: `${Math.max(0.8, ((ev.t1 - ev.t0) / D) * 100)}%`, top: (i % 4) * 9, background: EVENT_COLOUR[ev.type] ?? "#9aa5b1" }} />
      ))}
      <div className="hl-tl-now" style={{ left: `${Math.min(100, (t / D) * 100)}%` }} />
    </div>
  );
}

function toRaw(b: BuilderEvent): Record<string, unknown> {
  return { type: b.type, startMin: b.startMin, durationMin: b.durationMin, ...b.vals };
}

export function ScenarioTab({ app }: { app: LiveApp }) {
  const [, force] = useState(0);
  const [warn, setWarn] = useState<string[]>([]);
  const [json, setJson] = useState("");
  const [addType, setAddType] = useState("rain");
  const rn = app.runner;
  const sel = app.selected;
  const running = rn.state === "running";
  const rerender = (): void => force((n) => n + 1);

  const addEvent = (): void => {
    const pl = getPlugin(addType);
    if (!pl) return;
    const vals: Record<string, number | string> = {};
    for (const f of pl.fields) vals[f.key] = f.def;
    for (const s of pl.selects) vals[s.key] = s.def;
    app.builder.push({ uid: uid++, type: addType, startMin: 5, durationMin: Math.round(pl.defaultDurationS / 60), vals });
    rerender();
  };

  const runBuilt = (): void => {
    const end = Math.max(30, ...app.builder.map((b) => b.startMin + b.durationMin + 15));
    const { def, warnings } = makeScenario(`user-${Date.now()}`, app.builderName || "Kịch bản của tôi", `${app.builder.length} sự kiện do người dùng tạo`, end * 60, app.builder.map(toRaw), "user");
    setWarn(warnings);
    app.selected = def;
    app.startScenario(def);
    rerender();
  };

  const importJson = (): void => {
    try {
      const j = JSON.parse(json) as unknown;
      const arr = Array.isArray(j) ? j : (j as { events?: unknown[] }).events;
      if (!Array.isArray(arr)) throw new Error("cần mảng sự kiện hoặc {events: [...]}");
      const { events, warnings } = parseEvents(arr);
      app.builder = events.map((e) => ({ uid: uid++, type: e.type, startMin: Math.round(e.t0 / 6) / 10, durationMin: Math.round((e.t1 - e.t0) / 6) / 10, vals: { ...e.p } }));
      setWarn(warnings);
      rerender();
    } catch (err) {
      setWarn([`JSON không hợp lệ: ${String((err as Error).message).slice(0, 160)}`]);
    }
  };

  return (
    <div>
      <p className="hc-note" style={{ marginTop: 0 }}>
        <b>Mô phỏng theo kịch bản</b>: thêm thiên tai / sự cố vào thành phố đang vận hành. Mỗi sự kiện có vật lý thật (nước LISFLOOD-FP, gió → cây / mái / kính, mất điện → đèn / bơm / metro…); sau kịch bản thành phố giữ nguyên hậu quả.
      </p>

      <div className="hc-h">Kịch bản mẫu</div>
      {PRESETS.map((p) => (
        <button key={p.id} type="button" className="hc-scn" aria-pressed={sel?.id === p.id} disabled={running} onClick={() => { app.selected = p; rerender(); }} title={p.description}>
          <b>{p.name}</b>
          <span>{p.description}</span>
        </button>
      ))}
      {app.aiScenario && (
        <button type="button" className="hc-scn" aria-pressed={sel?.id === app.aiScenario.id} disabled={running} onClick={() => { app.selected = app.aiScenario; rerender(); }}>
          <b>{app.aiScenario.name} (AI)</b>
          <span>{app.aiScenario.description}</span>
        </button>
      )}

      {sel && (
        <div className="hl-selected">
          <div className="hc-h" style={{ marginTop: 10 }}>Đang chọn: {sel.name}</div>
          <EventBar def={sel} t={running ? rn.t : 0} />
          <div>
            {sel.events.map((ev, i) => (
              <span key={i} className="hc-chip" style={{ borderColor: EVENT_COLOUR[ev.type], color: EVENT_COLOUR[ev.type] }} title={`${Math.round(ev.t0 / 60)}–${Math.round(ev.t1 / 60)} phút`}>{ev.label}</span>
            ))}
            {sel.events.length === 0 && <span className="hc-note">Không có sự kiện (ngày bình thường).</span>}
          </div>
          <div className="hc-row" style={{ marginTop: 6 }}>
            {!running ? (
              <button type="button" className="hc-btn hl-primary" onClick={() => { app.startScenario(sel); rerender(); }}>▶ Chạy kịch bản ({Math.round(sel.durationS / 60)} phút)</button>
            ) : (
              <button type="button" className="hc-btn hl-danger" onClick={() => { app.stopScenario(); rerender(); }}>■ Dừng & tổng kết</button>
            )}
          </div>
          {running && <div className="hl-progress" role="progressbar" aria-valuemin={0} aria-valuemax={sel.durationS} aria-valuenow={Math.round(rn.t)}><i style={{ width: `${Math.min(100, (rn.t / sel.durationS) * 100)}%` }} /></div>}
          {running && <div className="hc-note">Phút {fmt(rn.t / 60, 1)} / {fmt(sel.durationS / 60, 0)} — đang diễn ra: {rn.activeEvents().map((e) => e.label).join(", ") || "không"}</div>}
          {app.runner.log.length > 0 && (
            <ul className="hl-log" aria-label="Nhật ký kịch bản">
              {app.runner.log.slice(-6).map((l, i) => <li key={i}><time>{fmt(l.t / 60, 1)}′</time> {l.msg}</li>)}
            </ul>
          )}
        </div>
      )}

      <details>
        <summary className="hc-h" style={{ cursor: "pointer" }}>Tạo kịch bản của bạn ({app.builder.length} sự kiện)</summary>
        <div className="hl-field"><label htmlFor="hl-bn">Tên kịch bản</label><input id="hl-bn" type="text" value={app.builderName} maxLength={80} onChange={(e) => { app.builderName = e.target.value; rerender(); }} /></div>
        <div className="hc-row">
          <select aria-label="Loại sự kiện" value={addType} onChange={(e) => setAddType(e.target.value)}>
            {listPlugins().map((p) => <option key={p.type} value={p.type}>{p.title}</option>)}
          </select>
          <button type="button" className="hc-btn" onClick={addEvent}>+ Thêm sự kiện</button>
        </div>
        {app.builder.map((b) => {
          const pl = getPlugin(b.type);
          if (!pl) return null;
          return (
            <fieldset key={b.uid} className="hl-ev-form" style={{ borderColor: EVENT_COLOUR[b.type] }}>
              <legend style={{ color: EVENT_COLOUR[b.type] }}>{pl.title}</legend>
              <p className="hc-note" style={{ margin: "0 0 4px" }}>{pl.blurb}</p>
              <div className="hl-param"><label>Bắt đầu (phút)</label><span className="hl-val">{b.startMin}</span><input type="range" min={0} max={240} step={1} value={b.startMin} onChange={(e) => { b.startMin = Number(e.target.value); rerender(); }} aria-label="Bắt đầu (phút)" /></div>
              <div className="hl-param"><label>Thời lượng (phút)</label><span className="hl-val">{b.durationMin}</span><input type="range" min={1} max={240} step={1} value={b.durationMin} onChange={(e) => { b.durationMin = Number(e.target.value); rerender(); }} aria-label="Thời lượng (phút)" /></div>
              {pl.fields.map((f) => (
                <div key={f.key} className="hl-param">
                  <label>{f.label}</label>
                  <span className="hl-val">{fmt(Number(b.vals[f.key]), f.step < 1 ? 2 : 0)}{f.unit ? ` ${f.unit}` : ""}</span>
                  <input type="range" min={f.min} max={f.max} step={f.step} value={Number(b.vals[f.key])} onChange={(e) => { b.vals[f.key] = Number(e.target.value); rerender(); }} aria-label={f.label} />
                </div>
              ))}
              {pl.selects.map((s) => (
                <div key={s.key} className="hl-field">
                  <label>{s.label}</label>
                  <select value={String(b.vals[s.key])} onChange={(e) => { b.vals[s.key] = e.target.value; rerender(); }}>
                    {s.options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                  </select>
                </div>
              ))}
              <button type="button" className="hc-btn" onClick={() => { app.builder = app.builder.filter((x) => x.uid !== b.uid); rerender(); }}>Xóa</button>
            </fieldset>
          );
        })}
        <div className="hc-row" style={{ marginTop: 8 }}>
          <button type="button" className="hc-btn hl-primary" disabled={running || app.builder.length === 0} onClick={runBuilt}>▶ Chạy kịch bản này</button>
          <button type="button" className="hc-btn" disabled={app.builder.length === 0} onClick={() => downloadJson("kich_ban.json", { events: app.builder.map(toRaw) })}>Xuất JSON</button>
        </div>
        <div className="hl-field">
          <label htmlFor="hl-js">Nhập JSON sự kiện</label>
          <textarea id="hl-js" rows={3} value={json} onChange={(e) => setJson(e.target.value)} placeholder='[{"type":"rain","startMin":5,"durationMin":60,"totalMm":150}]' />
          <button type="button" className="hc-btn" onClick={importJson} disabled={!json.trim()}>Kiểm tra & nạp</button>
        </div>
        {warn.length > 0 && <ul className="hl-warn" role="status">{warn.slice(0, 8).map((w, i) => <li key={i}>{w}</li>)}</ul>}
      </details>
    </div>
  );
}
