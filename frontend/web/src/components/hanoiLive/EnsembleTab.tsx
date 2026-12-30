import { useEffect, useRef, useState } from "react";
import { animate, prefersReducedMotion, stagger } from "../../lib/animate";
import type { LiveApp } from "../../lib/hanoiLive/app/LiveApp";
import { THRESHOLDS_M, criticalRho, rankCorrelation, type ThresholdIndex } from "../../lib/hanoiLive/ensemble/aggregate";
import { RECESSION_MIN, deliveredMm, factorsFor, peakMmH, type Factor } from "../../lib/hanoiLive/ensemble/design";
import type { EnsembleRun } from "../../lib/hanoiLive/ensemble/runner";
import { downloadJson, fmt } from "./common";

const SIZES = [8, 16, 32] as const;
const LIMITS = THRESHOLDS_M.map((m) => `≥ ${Math.round(m * 100)} cm`);

/** A number that counts up to its value; React renders the span empty so the animation may own its text. */
function CountUp({ value, digits }: { value: number; digits: number }) {
  const ref = useRef<HTMLSpanElement>(null);
  const shown = useRef(0);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (prefersReducedMotion() || !Number.isFinite(value)) {
      el.textContent = fmt(value, digits);
      shown.current = value;
      return;
    }
    const proxy = { v: shown.current };
    const a = animate(proxy, {
      v: value,
      duration: 700,
      ease: "out(3)",
      onUpdate: () => {
        el.textContent = fmt(proxy.v, digits);
        shown.current = proxy.v;
      },
    });
    return () => {
      a.pause();
    };
  }, [value, digits]);
  return <span ref={ref} />;
}

/** One dot per member on a common area axis: the spread itself, not only its middle. */
function SpreadPlot({ run, t, median }: { run: EnsembleRun; t: ThresholdIndex; median: number }) {
  const ref = useRef<SVGSVGElement>(null);
  const done = run.status === "done";
  useEffect(() => {
    const dots = ref.current?.querySelectorAll(".hl-dot");
    if (!done || !dots?.length || prefersReducedMotion()) return;
    animate(dots, { opacity: [0, 1], translateY: [-10, 0], delay: stagger(28), duration: 420, ease: "out(3)" });
  }, [done, run]);

  const W = 300;
  const H = 64;
  const PAD = 8;
  const items = run.areaByMember[t].map((area, id) => ({ area, id })).filter((d) => Number.isFinite(d.area));
  const max = Math.max(...items.map((d) => d.area), 1e-6) * 1.08;
  const x = (v: number): number => PAD + (v / max) * (W - 2 * PAD);
  // stack dots that would overlap
  const placed: { px: number; row: number }[] = [];
  const dots = [...items]
    .sort((a, b) => a.area - b.area)
    .map((d) => {
      const px = x(d.area);
      let row = 0;
      while (placed.some((p) => p.row === row && Math.abs(p.px - px) < 7)) row++;
      placed.push({ px, row });
      return { ...d, px, py: H - 20 - row * 7 };
    });
  const describe = (id: number): string => {
    const m = run.members[id]!;
    const parts = run.factors.map((f) => `${f.label.toLowerCase()} ${factorValue(f, m[f.key])}`);
    return `Kịch bản ${id + 1}: ${fmt(run.areaByMember[t][id], 2)} km² · ${parts.join(", ")}`;
  };
  return (
    <svg ref={ref} className="hl-spread" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Diện tích ngập của ${items.length} kịch bản, trung vị ${fmt(median, 2)} km²`}>
      <line x1={PAD} x2={W - PAD} y1={H - 14} y2={H - 14} className="hl-axis" />
      {Number.isFinite(median) && <line x1={x(median)} x2={x(median)} y1={6} y2={H - 14} className="hl-median" />}
      {dots.map((d) => (
        <g key={d.id} className="hl-dot">
          <circle cx={d.px} cy={d.py} r={3.2} />
          <circle cx={d.px} cy={d.py} r={6} className="hl-hit">
            <title>{describe(d.id)}</title>
          </circle>
        </g>
      ))}
      <text x={PAD} y={H - 2}>0</text>
      <text x={W - PAD} y={H - 2} textAnchor="end">{fmt(max, 2)} km²</text>
      {Number.isFinite(median) && (
        <text x={Math.min(W - 60, Math.max(40, x(median)))} y={H - 2} textAnchor="middle" className="hl-medlabel">
          trung vị
        </text>
      )}
    </svg>
  );
}

/** Rank correlation of each factor with the flooded area: an exploratory screen, honest about small samples. */
function Drivers({ run, t }: { run: EnsembleRun; t: ThresholdIndex }) {
  const n = run.members.length;
  const crit = criticalRho(n);
  const rows = run.factors.map((f) => ({ f, rho: rankCorrelation(run.members.map((m) => m[f.key]), run.areaByMember[t]) })).sort((a, b) => Math.abs(b.rho) - Math.abs(a.rho));
  return (
    <>
      <div className="hc-h">Yếu tố chi phối diện tích ngập</div>
      <ul className="hl-drivers">
        {rows.map(({ f, rho }) => (
          <li key={f.key} className={Math.abs(rho) < crit ? "hl-weak" : ""}>
            <span>{f.label}</span>
            <i aria-hidden="true">
              <b style={{ width: `${Math.abs(rho) * 50}%`, left: rho < 0 ? `${50 - Math.abs(rho) * 50}%` : "50%" }} />
            </i>
            <em>{rho > 0.005 ? "+" : ""}{fmt(rho, 2)}</em>
          </li>
        ))}
      </ul>
      <p className="hc-note">
        Tương quan hạng (Spearman) trên {n} kịch bản: dương = yếu tố tăng thì ngập rộng hơn. Dòng mờ (|ρ| &lt; {fmt(crit, 2)}) chưa phân biệt được với ngẫu nhiên. Chỉ để thăm dò, không phải phân tích độ nhạy đầy đủ.
      </p>
    </>
  );
}

function factorValue(f: Factor, v: number): string {
  return f.kind === "x" ? `×${fmt(v, 2)}` : f.kind === "m" ? `${fmt(v, 2)} m` : `${fmt(v * 100)} %`;
}

function exportRun(run: EnsembleRun): void {
  downloadJson("to-hop-ngap.json", {
    kind: "hanoi-live flood ensemble",
    note: run.factors.some((f) => f.key === "relief")
      ? "OpenStreetMap geography, elevation assumed (no DEM), uncalibrated. Shares are over assumed scenarios, not real-world probabilities."
      : "Synthetic, uncalibrated city. Shares are over assumed scenarios, not real-world probabilities.",
    config: run.config,
    factors: run.factors,
    members: run.members.map((m, i) => ({ ...m, areaKm2Over10cm: run.areaByMember[0][i], areaKm2Over30cm: run.areaByMember[1][i] })),
    maxMassError: run.maxMassError,
    shareOver10cm: Array.from(run.aggregate.probability(0), (v) => Math.round(v * 1000) / 1000),
    shareOver30cm: Array.from(run.aggregate.probability(1), (v) => Math.round(v * 1000) / 1000),
  });
}

export function EnsembleTab({ app }: { app: LiveApp }) {
  const [, force] = useState(0);
  const redraw = (): void => force((n) => n + 1);
  const run = app.ensemble;
  const busy = run?.status === "running";
  const t = app.ensembleThreshold;
  const unknownRelief = Boolean(app.engine.environment.terrain.freeRelief);
  const storm = app.ensembleStorm;
  const delivered = deliveredMm(storm);
  const s = run && run.aggregate.members > 0 ? run.aggregate.summary(t) : null;

  return (
    <div>
      <p className="hc-note" style={{ marginTop: 0 }}>
        Cùng một trận mưa, mô hình lũ chạy nhiều lần, mỗi lần đổi những thứ ta không biết chắc (mưa, cống, đất, bơm…). Bản đồ tô những ô ngập theo tỉ lệ số lần chạy.
      </p>

      <div className="hc-h">Trận mưa thiết kế</div>
      <div className="hc-slider">
        <label htmlFor="hl-en-mm">Tổng lượng mưa</label>
        <span>{storm.totalMm} mm</span>
        <input id="hl-en-mm" type="range" min={20} max={300} step={10} value={storm.totalMm} disabled={busy} onChange={(e) => { storm.totalMm = Number(e.target.value); redraw(); }} />
        <span />
      </div>
      <div className="hc-slider">
        <label htmlFor="hl-en-dur">Thời gian mưa</label>
        <span>{storm.durationMin} phút</span>
        <input id="hl-en-dur" type="range" min={30} max={180} step={15} value={storm.durationMin} disabled={busy} onChange={(e) => { storm.durationMin = Number(e.target.value); redraw(); }} />
        <span />
      </div>
      <p className="hc-note">
        Đỉnh {fmt(peakMmH(storm))} mm/h; tính thêm {RECESSION_MIN} phút sau mưa.
        {delivered < storm.totalMm - 0.5 && <b> Đỉnh bị chặn ở 250 mm/h nên chỉ có {fmt(delivered)} mm.</b>}
      </p>

      <div className="hc-row" role="group" aria-label="Số kịch bản" style={{ marginTop: 6 }}>
        {SIZES.map((n) => (
          <button key={n} type="button" className="hc-btn" aria-pressed={app.ensembleSize === n} disabled={busy} onClick={() => { app.ensembleSize = n; redraw(); }}>
            {n} kịch bản
          </button>
        ))}
      </div>
      <div className="hc-row" style={{ marginTop: 8 }}>
        {busy ? (
          <button type="button" className="hc-btn hl-danger" onClick={() => { app.cancelEnsemble(); redraw(); }}>Hủy</button>
        ) : (
          <button type="button" className="hc-btn hl-primary" onClick={() => { app.runEnsemble(); redraw(); }}>▶ Chạy tổ hợp</button>
        )}
      </div>

      {run && (
        <div aria-live="polite">
          {busy && (
            <>
              <div className="hl-progress" role="progressbar" aria-label="Tiến độ tổ hợp" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(run.progress * 100)}>
                <i style={{ width: `${run.progress * 100}%` }} />
              </div>
              <p className="hc-note">
                {run.completed}/{run.members.length} kịch bản · {fmt(run.seconds)} s · {run.workers} luồng tính. Bản đồ cập nhật sau mỗi kịch bản.
              </p>
            </>
          )}
          {run.status === "error" && <p className="hl-err" role="alert">Lỗi khi tính: {run.error}</p>}
          {run.status === "cancelled" && <p className="hc-note">Đã hủy sau {run.completed}/{run.members.length} kịch bản.</p>}
          {app.ensembleStale() && <p className="hc-banner">Thông số thoát nước, thấm hoặc bơm đã đổi sau lần chạy này. Hãy chạy lại.</p>}

          {s && (
            <>
              <div className="hc-h">Kết quả ({s.members} kịch bản)</div>
              <div className="hc-row" role="group" aria-label="Ngưỡng ngập">
                {LIMITS.map((label, i) => (
                  <button key={label} type="button" className="hc-btn" aria-pressed={t === i} onClick={() => { app.setEnsembleView(app.ensembleShow, i as ThresholdIndex); redraw(); }}>
                    Ngập {label}
                  </button>
                ))}
              </div>
              <p className="hl-hero">
                <b><CountUp value={s.medianKm2} digits={2} /></b>
                <span>km² ngập (trung vị), từ {fmt(s.minKm2, 2)} đến {fmt(s.maxKm2, 2)} km²</span>
              </p>
              <SpreadPlot run={run} t={t} median={s.medianKm2} />
              <dl className="hl-mlist hl-monitor">
                <div className="hl-mrow"><dt>Ngập ở ≥ 90 % số kịch bản</dt><dd>{fmt(s.p90Km2, 2)}<em>km²</em></dd></div>
                <div className="hl-mrow"><dt>Ngập ở ≥ 50 %</dt><dd>{fmt(s.p50Km2, 2)}<em>km²</em></dd></div>
                <div className="hl-mrow"><dt>Ngập ở ≥ 10 %</dt><dd>{fmt(s.p10Km2, 2)}<em>km²</em></dd></div>
              </dl>
              <div className="hc-row" style={{ marginTop: 8 }}>
                <button type="button" className="hc-btn" aria-pressed={app.ensembleShow} onClick={() => { app.setEnsembleView(!app.ensembleShow); redraw(); }}>
                  Hiện trên bản đồ
                </button>
                <button type="button" className="hc-btn" onClick={() => app.renderer.setView("top")}>Nhìn từ trên</button>
                <button type="button" className="hc-btn" onClick={() => exportRun(run)} disabled={busy}>Tải JSON</button>
              </div>
              {run.status === "done" && run.members.length >= 16 && <Drivers run={run} t={t} />}
              {run.status === "done" && (
                <p className="hc-note">
                  Xong sau {fmt(run.seconds)} s. Sai số cân bằng khối lượng lớn nhất {run.maxMassError.toExponential(1).replace(".", ",")}. Hạt giống {run.config.seed}: chạy lại cho đúng kết quả này.
                </p>
              )}
            </>
          )}
        </div>
      )}

      <details className="hl-assume">
        <summary>Giả định của tổ hợp (chưa hiệu chỉnh)</summary>
        <ul>
          {factorsFor(unknownRelief).map((f) => (
            <li key={f.key}>
              {f.label}: {f.kind === "x" ? `×${fmt(f.lo, 2)} đến ×${fmt(f.hi, 2)} giá trị đang dùng` : `${factorValue(f, f.lo)} đến ${factorValue(f, f.hi)}`}
            </li>
          ))}
        </ul>
        <p>
          Lấy mẫu siêu khối Latin.{" "}
          {unknownRelief
            ? "Phố, nhà, hồ và sông lấy từ OpenStreetMap, nhưng không có dữ liệu độ cao: mỗi kịch bản dùng một mặt đất giả định khác nhau. Đây không phải xác suất ngập đã kiểm chứng của phố thật và không phải dự báo thời tiết."
            : "Địa hình và thành phố là tổng hợp, nên đây không phải xác suất ngập của phố thật và không phải dự báo thời tiết."}
        </p>
      </details>
    </div>
  );
}
