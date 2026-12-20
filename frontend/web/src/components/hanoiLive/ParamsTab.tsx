import { useMemo } from "react";
import type { LiveApp } from "../../lib/hanoiLive/app/LiveApp";
import { PARAM_SPECS, getPath } from "../../lib/hanoiLive/params";
import { fmt } from "./common";

export function ParamsTab({ app }: { app: LiveApp }) {
  const groups = useMemo(() => {
    const g = new Map<string, typeof PARAM_SPECS>();
    for (const s of PARAM_SPECS) g.set(s.group, [...(g.get(s.group) ?? []), s]);
    return [...g.entries()];
  }, []);
  const locked = app.locked;
  const pend = app.pendingRebuild();
  return (
    <div>
      <p className="hc-note" style={{ marginTop: 0 }}>
        Thông số của <b>thành phố bình thường</b> (người, xe, đèn, môi trường, mạng nơ-ron) — chỉ chỉnh được <b>trước</b> mô phỏng kịch bản; không liên quan tới kịch bản.
      </p>
      {locked && <div className="hc-banner" role="status">Đang chạy kịch bản: bảng thông số bị khóa. Dừng kịch bản để chỉnh.</div>}
      {app.notice && <div className="hc-banner hc-ok" role="status">{app.notice}</div>}
      <div className="hc-row" style={{ position: "sticky", top: 0, zIndex: 2, paddingBottom: 6 }}>
        <button type="button" className="hc-btn" disabled={locked || pend.length === 0} onClick={() => app.rebuild()} aria-label="Áp dụng và khởi tạo lại thành phố">
          Khởi tạo lại thành phố{pend.length ? ` (${pend.length} thay đổi)` : ""}
        </button>
        <button type="button" className="hc-btn" disabled={locked} onClick={() => app.resetDefaults()}>Mặc định</button>
      </div>
      {groups.map(([name, specs]) => (
        <details key={name} open={name === "Con người"}>
          <summary className="hc-h" style={{ cursor: "pointer" }}>{name}</summary>
          {specs.map((s) => {
            const v = getPath(app.draft, s.path);
            const applied = getPath(app.applied, s.path);
            const dirty = s.applies === "rebuild" && v !== applied;
            const id = `hl-p-${s.path}`;
            return (
              <div key={s.path} className="hl-param">
                <label htmlFor={id} title={s.help}>
                  {s.label}
                  {s.applies === "rebuild" && <i className="hl-tag" title="Cần khởi tạo lại thành phố (tạo lại tác tử / vật thể)">tạo lại</i>}
                  {dirty && <i className="hl-tag hl-dirty">chưa áp dụng</i>}
                </label>
                <span className="hl-val">{fmt(v, s.step < 0.1 ? 2 : s.step < 1 ? 1 : 0)}{s.unit ? ` ${s.unit}` : ""}</span>
                <input id={id} type="range" min={s.min} max={s.max} step={s.step} value={v} disabled={locked} onChange={(e) => { app.setParam(s.path, Number(e.target.value)); }} />
              </div>
            );
          })}
        </details>
      ))}
    </div>
  );
}
