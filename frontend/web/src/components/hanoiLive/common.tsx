import { useEffect, useState } from "react";

/** Re-render the calling component every `ms` milliseconds (the controller is a mutable object, the view polls it). */
export function useTick(ms = 250): number {
  const [n, setN] = useState(0);
  useEffect(() => {
    const id = window.setInterval(() => setN((x) => x + 1), ms);
    return () => window.clearInterval(id);
  }, [ms]);
  return n;
}

export function fmt(v: number | undefined | null, digits = 0): string {
  if (v === undefined || v === null || !Number.isFinite(v)) return "–";
  return v.toLocaleString("vi-VN", { maximumFractionDigits: digits, minimumFractionDigits: digits });
}

export function fmtClock(hour: number): string {
  const h = ((hour % 24) + 24) % 24;
  const hh = Math.floor(h);
  const mm = Math.floor((h - hh) * 60);
  return `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`;
}

export function fmtDur(s: number): string {
  const m = Math.floor(s / 60);
  const ss = Math.floor(s % 60);
  return `${String(m).padStart(2, "0")}:${String(ss).padStart(2, "0")}`;
}

/** Tiny inline line chart (SVG polyline) of the last values of a series. */
export function Spark({ values, color = "#22d3ee", min, max, height = 26, label }: { values: number[]; color?: string; min?: number; max?: number; height?: number; label: string }) {
  const W = 120;
  if (values.length < 2) return <svg className="hl-spark" width={W} height={height} role="img" aria-label={`${label}: chưa có dữ liệu`} />;
  const lo = min ?? Math.min(...values);
  const hi = max ?? Math.max(...values);
  const span = hi - lo || 1;
  const pts = values.map((v, i) => `${((i / (values.length - 1)) * W).toFixed(1)},${(height - 2 - ((Math.min(hi, Math.max(lo, v)) - lo) / span) * (height - 4)).toFixed(1)}`).join(" ");
  return (
    <svg className="hl-spark" width={W} height={height} viewBox={`0 0 ${W} ${height}`} role="img" aria-label={`${label}: ${fmt(values[values.length - 1], 2)}`}>
      <polyline points={pts} fill="none" stroke={color} strokeWidth="1.5" strokeLinejoin="round" />
    </svg>
  );
}

export const EVENT_COLOUR: Record<string, string> = {
  rain: "#4aa3ff", wind: "#8fd3d0", fog: "#b0bec5", heat: "#ff8a65", river_overflow: "#1f6fd1", blackout: "#f4b400", closure: "#ef5350", metro: "#b388ff",
  accident: "#ff7043", trees: "#6fbf73", fire: "#ff5722", surge: "#ffca28", crowd: "#ffd54f", ped: "#9aa5b1",
};

export function downloadJson(name: string, data: unknown): void {
  const blob = new Blob([JSON.stringify(data, null, 1)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  window.setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}
