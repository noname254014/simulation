/** Messages between the page and the ensemble workers, and the terrain in a form that survives `postMessage`. */
import { Grid, type Terrain } from "../environment/terrain";
import type { Member, Storm } from "./design";
import type { Baseline } from "./member";

export type TerrainData = Omit<Terrain, "grid"> & { grid: { nx: number; ny: number; x0: number; y0: number; dx: number } };

export function packTerrain(t: Terrain): TerrainData {
  const { nx, ny, x0, y0, dx } = t.grid;
  return { ...t, grid: { nx, ny, x0, y0, dx } };
}

/** Structured cloning drops class methods; give the grid its prototype back (no recomputation of nx / ny). */
export function reviveTerrain(d: TerrainData): Terrain {
  return { ...d, grid: Object.assign(Object.create(Grid.prototype) as Grid, d.grid) };
}

export type ToWorker = { type: "init"; terrain: TerrainData; base: Baseline; storm: Storm } | { type: "run"; id: number; member: Member };

export type FromWorker =
  | { type: "progress"; id: number; fraction: number }
  | { type: "done"; id: number; peak: Float32Array; massError: number }
  | { type: "error"; id: number; message: string };
