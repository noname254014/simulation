import { animate, createSpring, createTimeline, stagger, utils } from "animejs";

export function prefersReducedMotion(): boolean {
  return (
    typeof window !== "undefined" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}

/** Choreographed route entrance: first blocks quick, the rest staggered
 *  with a soft blur-in — reads as one directed motion, not N fades. */
export function pageTimeline(container: HTMLElement | null) {
  if (!container || prefersReducedMotion()) return;
  const items = (Array.from(container.children) as HTMLElement[]).filter(
    (el) => !el.hasAttribute("data-no-animate")
  );
  if (items.length === 0) return;
  const tl = createTimeline({ defaults: { ease: "out(3)" } });
  const head = items.slice(0, 2);
  const rest = items.slice(2);
  if (head.length) {
    tl.add(head, {
      opacity: [0, 1],
      translateY: [16, 0],
      filter: ["blur(6px)", "blur(0px)"],
      duration: 480,
    }, 0);
  }
  if (rest.length) {
    tl.add(rest, {
      opacity: [0, 1],
      translateY: [26, 0],
      scale: [0.985, 1],
      filter: ["blur(6px)", "blur(0px)"],
      duration: 620,
      delay: stagger(80, { start: 60 }),
    }, 140);
  }
}

/** Scroll-triggered reveal for below-the-fold panels/cards.
 *  Uses IntersectionObserver; each element animates once. */
export function revealOnScroll(root: HTMLElement | null) {
  if (!root || prefersReducedMotion() || !("IntersectionObserver" in window)) return;
  const targets = root.querySelectorAll<HTMLElement>(
    ".panel, .table-panel, .chart-wrap, .scenario-card, .link-card"
  );
  if (targets.length === 0) return;
  const io = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        const el = entry.target as HTMLElement;
        io.unobserve(el);
        animate(el, {
          opacity: [0, 1],
          translateY: [22, 0],
          filter: ["blur(5px)", "blur(0px)"],
          duration: 560,
          ease: "out(3)",
        });
      }
    },
    { threshold: 0.12, rootMargin: "0px 0px -6% 0px" }
  );
  targets.forEach((el) => {
    // hide until revealed so there is no flash-then-animate
    el.style.opacity = "0";
    el.style.transform = "translateY(22px)";
    io.observe(el);
  });
}

/** Word-by-word masked reveal for the first page heading (h1).
 *  Each word rises from behind an overflow clip with a soft blur. */
export function headingReveal(root: HTMLElement | null) {
  if (!root || prefersReducedMotion()) return;
  const h1 = root.querySelector<HTMLElement>(".page-heading h1, h1");
  if (!h1 || h1.dataset.revealed === "1") return;
  const text = h1.textContent ?? "";
  if (!text.trim() || h1.children.length > 0) return;
  h1.dataset.revealed = "1";
  const words = text.split(/(\s+)/).filter((w) => w.trim().length > 0);
  h1.textContent = "";
  h1.style.overflow = "hidden";
  const spans = words.map((word, i) => {
    const mask = document.createElement("span");
    mask.style.display = "inline-block";
    mask.style.overflow = "hidden";
    mask.style.verticalAlign = "bottom";
    mask.style.paddingBottom = "0.08em";
    mask.style.marginBottom = "-0.08em";
    const inner = document.createElement("span");
    inner.style.display = "inline-block";
    inner.style.willChange = "transform, opacity, filter";
    inner.textContent = word;
    mask.appendChild(inner);
    h1.appendChild(mask);
    if (i < words.length - 1) h1.appendChild(document.createTextNode(" "));
    return inner;
  });
  animate(spans, {
    opacity: [0, 1],
    translateY: ["105%", "0%"],
    filter: ["blur(6px)", "blur(0px)"],
    duration: 700,
    delay: stagger(55, { start: 120 }),
    ease: "out(3)",
  });
}

/** Spring "settle" for the sidebar link that just became active. */
export function navSettle(el: HTMLElement | null) {
  if (!el || prefersReducedMotion()) return;
  animate(el, {
    translateX: [8, 0],
    opacity: [0.4, 1],
    duration: 480,
    ease: createSpring({ stiffness: 380, damping: 24 }),
  });
}

/** Thin accent progress bar tracking page scroll (call once per page). */
export function scrollProgress(bar: HTMLElement | null) {
  if (!bar || prefersReducedMotion()) return;
  const update = () => {
    const doc = document.documentElement;
    const max = doc.scrollHeight - doc.clientHeight;
    const p = max > 0 ? Math.min(1, window.scrollY / max) : 0;
    bar.style.transform = `scaleX(${p})`;
  };
  update();
  window.addEventListener("scroll", update, { passive: true });
  return () => window.removeEventListener("scroll", update);
}

/** Spring-physics pop for metric values/cards. */
export function springIn(el: HTMLElement | null, delay = 0) {
  if (!el || prefersReducedMotion()) return;
  animate(el, {
    opacity: [0, 1],
    scale: [0.9, 1],
    translateY: [10, 0],
    duration: 620,
    delay,
    ease: createSpring({ stiffness: 320, damping: 22 }),
  });
}

/** Draw-on animation for an SVG polyline/path (charts "sketch" themselves). */
export function drawLine(el: SVGGeometryElement | null, duration = 900) {
  if (!el || prefersReducedMotion()) return;
  const length = el.getTotalLength();
  el.style.strokeDasharray = `${length}`;
  el.style.strokeDashoffset = `${length}`;
  animate(el, {
    strokeDashoffset: [length, 0],
    duration,
    ease: "inOut(2)",
  });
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
  return animate(el, {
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
  return animate(el, {
    opacity: [0.55, 1],
    scale: [1, 1.06],
    duration,
    direction: "alternate",
    loop: true,
    ease: "inOut(2)",
  });
}

export { animate, stagger, utils };
