import { useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import { countUp, drawLine, springIn } from "../lib/animate";

function parseViNumber(text: string): number | null {
  const cleaned = text.trim().replace(/\s/g, "");
  if (!/^-?[\d.,]+$/.test(cleaned)) return null;
  const normalized = cleaned.includes(",")
    ? cleaned.replace(/\./g, "").replace(",", ".")
    : cleaned;
  const value = Number(normalized);
  return Number.isFinite(value) ? value : null;
}

export function PageHeading({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow: string;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="page-heading">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {action && <div className="heading-action">{action}</div>}
    </div>
  );
}

export function MetricCard({
  label,
  value,
  unit,
  note,
  accent = "blue",
}: {
  label: string;
  value: string;
  unit?: string;
  note?: string;
  accent?: "blue" | "green" | "amber" | "red";
}) {
  const cardRef = useRef<HTMLElement>(null);
  const numRef = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    springIn(cardRef.current, 60);
    const target = parseViNumber(value);
    if (target !== null && numRef.current) {
      countUp(numRef.current, target);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <article ref={cardRef} className={`metric-card metric-${accent}`}>
      <div className="metric-label">{label}</div>
      <div className="metric-value">
        <span ref={numRef}>{value}</span>
        {unit && <span>{unit}</span>}
      </div>
      {note && <div className="metric-note">{note}</div>}
    </article>
  );
}

export function Notice({
  children,
  tone = "info",
}: {
  children: ReactNode;
  tone?: "info" | "error" | "success" | "warning";
}) {
  return <div className={`notice notice-${tone}`}>{children}</div>;
}

export function LoadingScreen({ label = "Đang tải dữ liệu…" }: { label?: string }) {
  return (
    <div className="loading-screen" role="status">
      <span className="spinner" />
      <span>{label}</span>
    </div>
  );
}

export function EmptyState({
  title,
  detail,
  action,
}: {
  title: string;
  detail: string;
  action?: ReactNode;
}) {
  return (
    <div className="empty-state">
      <div className="empty-icon">—</div>
      <h3>{title}</h3>
      <p>{detail}</p>
      {action}
    </div>
  );
}

export function DataState({
  loading,
  error,
  retry,
  children,
}: {
  loading: boolean;
  error?: string;
  retry?: () => void;
  children: ReactNode;
}) {
  if (loading) return <LoadingScreen />;
  if (error) {
    return (
      <Notice tone="error">
        <span>{error}</span>
        {retry && (
          <button className="button button-small button-outline" onClick={retry}>
            Thử lại
          </button>
        )}
      </Notice>
    );
  }
  return children;
}

export function LineChart<T extends { minute: number }>({
  points,
  valueKey,
  color = "#3557d5",
  label,
}: {
  points: T[];
  valueKey: keyof T & string;
  color?: string;
  label: string;
}) {
  const lineRef = useRef<SVGPolylineElement>(null);

  useEffect(() => {
    if (points.length > 0) drawLine(lineRef.current, 800);
  }, [points]);

  if (points.length === 0) {
    return <EmptyState title="Chưa có chuỗi thời gian" detail="Kết quả mô phỏng chưa trả dữ liệu biểu đồ." />;
  }
  const values = points.map((point) => {
    const value = point[valueKey];
    return typeof value === "number" && Number.isFinite(value) ? value : 0;
  });
  const max = Math.max(...values, 1);
  const width = 720;
  const height = 220;
  const padding = 18;
  const line = values
    .map((value, index) => {
      const x = padding + (index / Math.max(values.length - 1, 1)) * (width - 2 * padding);
      const y = height - padding - (value / max) * (height - 2 * padding);
      return `${x},${y}`;
    })
    .join(" ");

  return (
    <div className="chart-wrap">
      <div className="chart-caption">
        <span>{label}</span>
        <span>Cao nhất: {Math.max(...values).toFixed(2)}</span>
      </div>
      <svg className="line-chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={label}>
        <line x1={padding} y1={height - padding} x2={width - padding} y2={height - padding} className="chart-axis" />
        <line x1={padding} y1={padding} x2={padding} y2={height - padding} className="chart-axis" />
        <polyline ref={lineRef} points={line} fill="none" stroke={color} strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" />
      </svg>
      <div className="chart-range">
        <span>Phút {points[0]?.minute ?? 0}</span>
        <span>Phút {points.at(-1)?.minute ?? 0}</span>
      </div>
    </div>
  );
}

export function ThemeToggle() {
  const [theme, setTheme] = useState<"light" | "dark">(() =>
    document.documentElement.dataset.theme === "light" ? "light" : "dark",
  );

  function toggle() {
    const next = theme === "light" ? "dark" : "light";
    setTheme(next);
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem("hcos-theme", next);
    } catch {
      // storage unavailable (private mode) — theme still applies for session
    }
  }

  return (
    <button
      type="button"
      className="theme-toggle"
      onClick={toggle}
      aria-label={theme === "light" ? "Chuyển sang chế độ tối" : "Chuyển sang chế độ sáng"}
      title={theme === "light" ? "Chế độ tối" : "Chế độ sáng"}
    >
      {theme === "light" ? "☾" : "☀"}
    </button>
  );
}

export function formatNumber(value: number | undefined, digits = 2): string {
  return typeof value === "number" && Number.isFinite(value)
    ? new Intl.NumberFormat("vi-VN", { maximumFractionDigits: digits }).format(value)
    : "—";
}
