/**
 * Original line drawings for the "Thăng Long" interface: a Đông Sơn bronze-drum sun as the emblem and one small icon per chapter.
 * All are drawn here (no third-party artwork); icons use `currentColor` and are decorative (the label next to them carries the meaning).
 */
export type IconName = "gate" | "diorama" | "tower" | "globe" | "waves" | "scroll" | "book" | "scales" | "people";

const PATHS: Record<IconName, string> = {
  gate: "M3 21V11h18v10M2 11l3-4h14l3 4M6 7l2-3h8l2 3M9 21v-5a3 3 0 0 1 6 0v5M2 21h20",
  diorama: "M3 9l9-5 9 5-9 5-9-5zM3 9v6l9 5 9-5V9M12 14v6M8 8.5V6.5l2-1v3M14 9.5V7l2 1v2",
  tower: "M7 21V5l5-2 5 2v16M4 21h16M10 8h1M13 8h1M10 11h1M13 11h1M10 14h1M13 14h1M11 21v-3h2v3",
  globe: "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18",
  waves: "M2 8c2.5-2.5 4.5-2.5 7 0s4.5 2.5 7 0 4-2 6-1M2 13c2.5-2.5 4.5-2.5 7 0s4.5 2.5 7 0 4-2 6-1M2 18c2.5-2.5 4.5-2.5 7 0s4.5 2.5 7 0 4-2 6-1",
  scroll: "M6 4h11a2 2 0 0 1 2 2v1h-4M15 4a2 2 0 0 0-2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-1h10M6 4a2 2 0 0 0-2 2v11M7 8h3M7 11h3",
  book: "M12 6c-2-1.5-5-2-9-1.5V19c4-.5 7 0 9 1.5 2-1.5 5-2 9-1.5V4.5C17 4 14 4.5 12 6zM12 6v14.5",
  scales: "M12 3v18M7 21h10M4 7h16M7 7l-3 7h6l-3-7zM17 7l-3 7h6l-3-7z",
  people: "M9 11a3.5 3.5 0 1 0 0-7a3.5 3.5 0 0 0 0 7zM2.5 20c.6-3.8 3.2-6 6.5-6s5.9 2.2 6.5 6M16 11a3 3 0 1 0-1-5.8M17.5 14.3c2.2.7 3.6 2.6 4 5.7",
};

export function ChapterIcon({ name }: { name: IconName }) {
  return (
    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  );
}

/** Sun of a bronze drum: a twelve-pointed star inside concentric rings. */
export function DrumSun({ size = 36 }: { size?: number }) {
  const pts: string[] = [];
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * Math.PI * 2 - Math.PI / 2;
    const r = i % 2 === 0 ? 11 : 4.6;
    pts.push(`${(20 + r * Math.cos(a)).toFixed(2)},${(20 + r * Math.sin(a)).toFixed(2)}`);
  }
  return (
    <svg viewBox="0 0 40 40" width={size} height={size} aria-hidden="true" className="drum-sun">
      <circle cx="20" cy="20" r="18.5" fill="none" stroke="currentColor" strokeWidth="1.2" />
      <circle cx="20" cy="20" r="14" fill="none" stroke="currentColor" strokeWidth="2.4" strokeDasharray="1.2 2.45" />
      <polygon points={pts.join(" ")} fill="currentColor" />
      <circle cx="20" cy="20" r="2.2" fill="var(--bg-soft)" />
    </svg>
  );
}
