import { useState } from "react";
import { isOsmBundle } from "../../lib/hanoiCity/types";
import type { LiveApp } from "../../lib/hanoiLive/app/LiveApp";
import { LINES, nextDeparture, serviceOn, TIMETABLE_SOURCE, underWay, type Service, type ServiceLine } from "../../lib/hanoiLive/metroTimetable";
import { vietnamNow } from "../../lib/hanoiLive/realtime";
import { fmt, fmtClock } from "./common";

const W = 320;
const X0 = 12;
const X1 = W - 12;

/** One line of the schematic: stations evenly spaced, trains of both directions where the timetable puts them now. */
function Schematic({ line, service, minute }: { line: ServiceLine; service: Service; minute: number }) {
  const trains = underWay(service, line, minute);
  const next = nextDeparture(service, minute);
  const first = line.stations[0]!;
  const last = line.stations[line.stations.length - 1]!;
  const x = (share: number): number => X0 + share * (X1 - X0);
  return (
    <figure className="hl-metro-line">
      <figcaption>
        <i style={{ background: line.colour }} />
        <b>Tuyến {line.ref}</b>
        <span>
          {trains.length ? `${trains.length * 2} tàu đang chạy` : "không có tàu"}
          {next !== null ? ` · chuyến tới ${fmtClock(next / 60)}` : " · đã hết chuyến"}
        </span>
      </figcaption>
      <svg viewBox={`0 0 ${W} 34`} role="img" aria-label={`Sơ đồ tuyến ${line.ref} ${first} đến ${last}: ${trains.length} tàu mỗi chiều`}>
        <line x1={X0} y1={12} x2={X1} y2={12} stroke={line.colour} strokeWidth={3} />
        {line.stations.map((name, i) => (
          <circle key={name} cx={x(i / (line.stations.length - 1))} cy={12} r={3} fill="var(--hl-metro-stop, #f3e6c4)" stroke={line.colour} strokeWidth={1.5}>
            <title>{name}</title>
          </circle>
        ))}
        {trains.map((p) => (
          <g key={p}>
            <path d="M-6 -4h8l4 4-4 4h-8z" transform={`translate(${x(p)} 4)`} fill={line.colour} />
            <path d="M6 -4h-8l-4 4 4 4h8z" transform={`translate(${x(1 - p)} 20)`} fill={line.colour} />
          </g>
        ))}
        <text x={X0 - 8} y={33}>{first}</text>
        <text x={X1 + 8} y={33} textAnchor="end">{last}</text>
      </svg>
    </figure>
  );
}

/** Metro: what runs in Hanoi right now (timetable), and the line under construction through this map. */
export function MetroSection({ app }: { app: LiveApp }) {
  const [, force] = useState(0);
  const now = vietnamNow();
  const service = serviceOn(now);
  const plan = app.metroPlan;
  const load = app.engine.metro.load();
  return (
    <section aria-label="Metro">
      <div className="hc-h">Metro đang chạy lúc này ({fmtClock(now.hour)}, {service.label.toLowerCase()})</div>
      {LINES.map((l) => (
        <Schematic key={l.ref} line={l} service={service} minute={now.hour * 60} />
      ))}
      <p className="hc-note">
        Đọc theo <a href={TIMETABLE_SOURCE.url} target="_blank" rel="noreferrer">lịch công bố năm 2027</a>, không phải GPS; khoảng cách ga trên sơ đồ không theo tỉ lệ. Hai tuyến này nằm ngoài vùng bản đồ 3D.
      </p>
      {plan && isOsmBundle(app.engine.world.bundle) && (
        <>
          <div className="hc-h">Tuyến số 2 qua phố cổ</div>
          <p className="hc-note">
            Nam Thăng Long – Trần Hưng Đạo: <b>đang thi công</b> (khởi công 9/10/2025, dự kiến {plan.expected_opening}). {plan.geometry_note}{" "}
            {plan.sources.map((s, i) => (
              <a key={s.url} href={s.url} target="_blank" rel="noreferrer">
                [{i + 1}]{" "}
              </a>
            ))}
          </p>
          <div className="hc-row" role="group" aria-label="Chế độ tuyến 2">
            {([[false, "Hiện trạng"], [true, "Xem trước khi vận hành"]] as const).map(([on, label]) => (
              <button key={label} type="button" className="hc-btn" aria-pressed={app.metroPreview === on} disabled={app.locked} onClick={() => { app.setMetroPreview(on); force((n) => n + 1); }}>
                {label}
              </button>
            ))}
          </div>
          {app.metroPreview && (
            <p className="hc-banner">
              <b>Giả định:</b> tàu, tần suất và hành khách do mô hình tạo, chưa hiệu chỉnh. Lúc này: {fmt(load.trains, 0)} tàu, {fmt(load.riding, 0)} khách trên tàu, {fmt(load.waiting, 0)} người đang chờ ở ga.
            </p>
          )}
        </>
      )}
    </section>
  );
}
