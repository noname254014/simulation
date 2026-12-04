import { animate, stagger, utils } from "animejs";

export function prefersReducedMotion(): boolean {
  return (
    typeof window !== "undefined" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}

/** Fade + rise entrance for direct children of a container. */
export function staggerEntrance(container: HTMLElement, delay = 60) {
  if (prefersReducedMotion()) return;
  const items = (Array.from(container.children) as HTMLElement[]).filter(
    (el) => !el.hasAttribute("data-no-animate")
  );
  if (items.length === 0) return;
  animate(items, {
    opacity: [0, 1],
    translateY: [18, 0],
    scale: [0.985, 1],
    duration: 520,
    delay: stagger(delay, { start: 40 }),
    ease: "out(3)",
  });
}

/** Subtle pop for a single element (metric cards, badges). */
export function popIn(el: HTMLElement | null, delay = 0) {
  if (!el || prefersReducedMotion()) return;
  animate(el, {
    opacity: [0, 1],
    scale: [0.92, 1],
    duration: 420,
    delay,
    ease: "out(4)",
  });
}

/** Count-up animation for numeric text content. */
export function countUp(el: HTMLElement | null, target: number, decimals = 2, duration = 900) {
  if (!el || prefersReducedMotion() || !Number.isFinite(target)) return;
  const formatter = new Intl.NumberFormat("vi-VN", {
    maximumFractionDigits: decimals,
    minimumFractionDigits: 0,
  });
  const proxy = { v: 0 };
  animate(proxy, {
    v: target,
    duration,
    ease: "out(3)",
    onUpdate: () => {
      el.textContent = formatter.format(proxy.v);
    },
  });
}

/** Infinite floating drift for decorative orbs. */
export function floatLoop(el: HTMLElement | null, amplitude = 24, duration = 6000) {
  if (!el || prefersReducedMotion()) return;
  animate(el, {
    translateY: [-amplitude, amplitude],
    translateX: [amplitude * 0.5, -amplitude * 0.5],
    duration,
    direction: "alternate",
    loop: true,
    ease: "inOut(2)",
  });
}

/** Pulse/glow loop for accent elements. */
export function pulseLoop(el: HTMLElement | null, duration = 2400) {
  if (!el || prefersReducedMotion()) return;
  animate(el, {
    opacity: [0.55, 1],
    scale: [1, 1.06],
    duration,
    direction: "alternate",
    loop: true,
    ease: "inOut(2)",
  });
}

export { animate, stagger, utils };
