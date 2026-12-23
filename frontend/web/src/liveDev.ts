/**
 * Developer harness for the living city (no React): builds the engine from /city/city.json, mounts it on the existing CityScene and exposes
 * `window.__live` so a headless browser (Playwright) can drive weather, fast-forward time and take screenshots.  The full product UI
 * (parameter panel, scenarios, AI tab, monitoring) is a separate React component; this file stays as the smallest possible entry point.
 */
import { CityScene } from "./lib/hanoiCity/CityScene";
import type { CityBundle } from "./lib/hanoiCity/types";
import { LiveEngine } from "./lib/hanoiLive/engine";
import { DEFAULT_PARAMS, cloneParams } from "./lib/hanoiLive/params";
import { LiveRenderer } from "./lib/hanoiLive/render/LiveRenderer";

async function main(): Promise<void> {
  const hud = document.getElementById("hud")!;
  const canvas = document.getElementById("c") as HTMLCanvasElement;
  const base = new URLSearchParams(location.search).get("base") ?? "/city";
  const bundle = (await (await fetch(`${base}/city.json`)).json()) as CityBundle;
  const params = cloneParams(DEFAULT_PARAMS);
  const q = new URLSearchParams(location.search);
  if (q.has("hour")) params.clockStartH = Number(q.get("hour"));
  if (q.has("seed")) params.seed = Number(q.get("seed"));
  const engine = new LiveEngine(bundle, params);
  const scene = new CityScene(canvas, bundle);
  const r = new LiveRenderer(scene, engine);
  r.speed = Number(q.get("speed") ?? 1);
  scene.start();
  const resize = (): void => scene.resize(window.innerWidth, window.innerHeight);
  window.addEventListener("resize", resize);
  resize();
  r.onStats = (s): void => {
    hud.textContent = `t=${s.simTime.toFixed(0)}s  ${s.hour.toFixed(2)}h  fps=${s.fps.toFixed(0)}  x${s.achievedSpeed.toFixed(1)}\ncars=${s.drawn.cars} motos=${s.drawn.motos} buses=${s.drawn.buses} peds=${s.drawn.peds} trains=${s.drawn.trains}`;
  };
  (window as unknown as Record<string, unknown>).__live = { engine, scene, renderer: r };
  (window as unknown as Record<string, unknown>).__ready = true;
}

main().catch((e) => {
  document.getElementById("hud")!.textContent = `ERROR ${String(e)}`;
  console.error(e);
});
