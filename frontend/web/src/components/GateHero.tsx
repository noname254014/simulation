import { useEffect, useRef, type ReactNode } from "react";
import { animate, stagger, svg } from "animejs";
import { prefersReducedMotion } from "../lib/animate";

/**
 * Hero of the home page: an ink drawing of a city gate, wall, river and hills that draws itself once (anime.js), with drifting water.  The scene is
 * original artwork and purely decorative (no real monument, no simulation data); it stays still when the user prefers reduced motion.
 */
export function GateHero({ children }: { children: ReactNode }) {
  const ref = useRef<SVGSVGElement>(null);

  useEffect(() => {
    const root = ref.current;
    if (!root || prefersReducedMotion()) return;
    const lines = svg.createDrawable(root.querySelectorAll<SVGGeometryElement>(".ink"));
    const draw = animate(lines, { draw: ["0 0", "0 1"], duration: 1500, delay: stagger(70), ease: "inOut(2)" });
    const water = animate(root.querySelectorAll(".water"), { translateX: [0, -40], duration: 6000, delay: stagger(700), loop: true, ease: "linear" });
    return () => {
      draw.cancel();
      water.cancel();
    };
  }, []);

  return (
    <section className="gate-hero">
      <div className="gate-hero-copy">{children}</div>
      <svg ref={ref} className="gate-hero-art" viewBox="0 0 640 300" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        {/* drum sun */}
        <g className="gate-sun">
          <circle className="ink" cx="524" cy="62" r="36" />
          <circle cx="524" cy="62" r="28" strokeWidth="4" strokeDasharray="1.5 5.83" />
          <path className="ink" d={starPath(524, 62, 21, 9)} />
        </g>
        {/* hills, hidden where they would pass behind the gate tower */}
        <mask id="gate-behind-tower" maskUnits="userSpaceOnUse" x="0" y="0" width="640" height="300">
          <rect x="0" y="0" width="640" height="300" fill="#fff" stroke="none" />
          <path d={TOWER_SILHOUETTE} fill="#000" stroke="#000" strokeWidth="6" />
        </mask>
        <g mask="url(#gate-behind-tower)">
          <path className="ink" d="M0 172C50 160 90 102 126 112c20 6 30 28 54 18 24-12 44-52 70-40 18 8 24 34 50 36 30 2 46-24 70-16 32 10 52 50 104 54 50 4 100-2 166 6" />
        </g>
        {/* wall with crenels */}
        <path className="ink" d={wallPath(36, 222, 212)} />
        <path className="ink" d={wallPath(418, 606, 212)} />
        <path className="ink" d="M36 244h570M222 244V184h196v60" />
        <path className="ink" d="M298 244v-26a22 22 0 0 1 44 0v26M306 244v-24a14 14 0 0 1 28 0v24" />
        {/* lower roof with upturned tips */}
        <path className="ink" d="M204 158c14 16 28 20 52 20h128c24 0 38-4 52-20-4 14-14 18-26 12-8-6-12-12-14-18H244c-2 6-6 12-14 18-12 6-22 2-26-12z" />
        {/* upper storey and roof */}
        <path className="ink" d="M262 152v-24M290 152v-22M320 152v-22M350 152v-22M378 152v-24" />
        <path className="ink" d="M236 108c12 14 24 18 46 18h76c22 0 34-4 46-18-4 12-12 16-22 10-7-5-10-10-12-16H270c-2 6-5 11-12 16-10 6-18 2-22-10z" />
        <path className="ink" d="M270 102c30-6 70-6 100 0M320 97V84M310 88c2-10 18-10 20 0" />
        {/* flag */}
        <path className="ink" d="M470 212V118M470 120h38l-9 10 9 10h-38" />
        {/* boat */}
        <path className="ink" d="M96 258c24 14 62 14 86 0l-14-3H110zM142 255v-24M142 231l20 18h-20" />
        {/* river */}
        {[262, 276, 290].map((y, k) => (
          <path key={y} className="water" d={wavePath(-40 + k * 13, 700, y)} opacity={0.85 - k * 0.22} />
        ))}
      </svg>
    </section>
  );
}

/** Outline of the tower (upper roof, storey, lower roof, gate body), used to keep the hills behind it. */
const TOWER_SILHOUETTE = "M236 108L270 97H370L404 108 382 118 378 128V152H396L436 158 418 174V244H222V174L204 158 244 152H262V126z";

function starPath(cx: number, cy: number, r1: number, r2: number): string {
  const pts = Array.from({ length: 24 }, (_, i) => {
    const a = (i / 24) * Math.PI * 2 - Math.PI / 2;
    const r = i % 2 ? r2 : r1;
    return `${(cx + r * Math.cos(a)).toFixed(1)} ${(cy + r * Math.sin(a)).toFixed(1)}`;
  });
  return `M${pts.join("L")}Z`;
}

function wallPath(x0: number, x1: number, y: number): string {
  let d = `M${x0} 244V${y}`;
  for (let x = x0; x + 20 <= x1; x += 20) d += `v-8h11v8h9`;
  return d;
}

function wavePath(x0: number, x1: number, y: number): string {
  let d = `M${x0} ${y}q10-7 20 0`;
  for (let x = x0 + 20; x < x1; x += 20) d += "t20 0";
  return d;
}
