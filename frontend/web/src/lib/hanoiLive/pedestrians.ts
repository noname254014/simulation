/**
 * Pedestrian kinematics: individuals walk along the right-hand sidewalk polylines of the directed links (see `World.links[].walk`),
 * keeping to the right of their direction of motion (lateral offset `side`, which separates opposing flows - a cheap stand-in for the
 * lane formation of Helbing & Molnar 1995 social-force models, without pairwise forces).  At a signalised node a pedestrian waits at the
 * corner until the traffic parallel to its own sidewalk has green (so the cross traffic is red); after 45 s it jaywalks (Hanoi behaviour).
 * Moving from one sidewalk to the next is a straight connector at walking speed.  Speed is constant per person (params.walkSpeed ~ N(mu, sd)),
 * reduced on flooded ground (see `speedFactor` argument).
 */
import type { Signals } from "./signals";
import type { WalkSeg } from "./routing";
import type { World } from "./world";

export interface Walker {
  segs: WalkSeg[];
  si: number; // current segment
  s: number; // arc length on the current segment's link walk polyline
  phase: 0 | 1 | 2; // 0 connector to the segment start, 1 along the segment, 2 waiting at a crossing
  x: number;
  y: number;
  hx: number; // heading (unit)
  hy: number;
  speed: number;
  side: number; // lateral offset to the right of the direction of motion (m)
  waitT: number;
  tx: number; // connector target
  ty: number;
  dist: number; // metres walked
}

const P = { x: 0, y: 0, dx: 0, dy: 0 };

export function makeWalker(world: World, segs: WalkSeg[], speed: number, side: number): Walker {
  const w: Walker = { segs, si: 0, s: 0, phase: 1, x: 0, y: 0, hx: 1, hy: 0, speed, side, waitT: 0, tx: 0, ty: 0, dist: 0 };
  const first = segs[0];
  if (first) {
    w.s = first.s0;
    place(world, w);
  }
  return w;
}

/** Position the walker on its current segment at arc length `s` (with the lateral offset to the right of the motion). */
function place(world: World, w: Walker): void {
  const seg = w.segs[w.si]!;
  const l = world.links[seg.link]!;
  l.walk.at(Math.min(Math.max(w.s, 0), l.walk.total), P);
  const sgn = seg.s1 >= seg.s0 ? 1 : -1;
  const tx = sgn * P.dx;
  const ty = sgn * P.dy;
  w.x = P.x + ty * w.side;
  w.y = P.y - tx * w.side;
  w.hx = tx;
  w.hy = ty;
}

function nodeOfEnd(world: World, seg: WalkSeg): { node: number; link: number } {
  const l = world.links[seg.link]!;
  if (seg.s1 >= seg.s0) return { node: l.to, link: seg.link }; // walking with the traffic: its own link approaches the node
  return { node: l.from, link: l.rev };
}

/** Advance a walker by dt seconds; returns true when its last segment is finished. `speedFactor` < 1 slows it (water, crowd). */
export function stepWalker(world: World, signals: Signals, w: Walker, t: number, dt: number, speedFactor = 1): boolean {
  let budget = w.speed * speedFactor * dt;
  let guard = 0;
  while (budget > 1e-6 && guard++ < 8) {
    const seg = w.segs[w.si];
    if (!seg) return true;
    if (w.phase === 0) {
      const dx = w.tx - w.x;
      const dy = w.ty - w.y;
      const d = Math.hypot(dx, dy);
      if (d <= budget) {
        budget -= d;
        w.dist += d;
        w.s = seg.s0;
        w.phase = 1;
        place(world, w);
      } else {
        w.x += (dx / d) * budget;
        w.y += (dy / d) * budget;
        w.hx = dx / d;
        w.hy = dy / d;
        w.dist += budget;
        budget = 0;
      }
    } else if (w.phase === 2) {
      const e = nodeOfEnd(world, seg);
      w.waitT += dt;
      if (e.link < 0 || signals.pedMayCross(e.node, e.link, t) || w.waitT > 45) {
        w.phase = 1;
        w.waitT = 0;
        advance(world, w);
        if (!w.segs[w.si]) return true;
      } else return false;
    } else {
      const dir = seg.s1 >= seg.s0 ? 1 : -1;
      const remain = Math.abs(seg.s1 - w.s);
      if (remain <= budget) {
        budget -= remain;
        w.dist += remain;
        w.s = seg.s1;
        place(world, w);
        const next = w.segs[w.si + 1];
        if (!next) {
          w.si++;
          return true;
        }
        const e = nodeOfEnd(world, seg);
        if (next.link !== seg.link && signals.isSignalised(e.node) && e.link >= 0 && !signals.pedMayCross(e.node, e.link, t)) {
          w.phase = 2;
          w.waitT = 0;
          return false;
        }
        advance(world, w);
      } else {
        w.s += dir * budget;
        w.dist += budget;
        budget = 0;
        place(world, w);
      }
    }
  }
  return false;
}

/** Move to the next segment: start a connector from the current position to the start of the next sidewalk. */
function advance(world: World, w: Walker): void {
  w.si++;
  const seg = w.segs[w.si];
  if (!seg) return;
  const l = world.links[seg.link]!;
  l.walk.at(seg.s0, P);
  const sgn = seg.s1 >= seg.s0 ? 1 : -1;
  w.tx = P.x + sgn * P.dy * w.side;
  w.ty = P.y - sgn * P.dx * w.side;
  w.phase = Math.hypot(w.tx - w.x, w.ty - w.y) < 0.3 ? 1 : 0;
  if (w.phase === 1) {
    w.s = seg.s0;
    place(world, w);
  }
}
