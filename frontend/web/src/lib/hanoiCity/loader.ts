import type { CityBundle, CityIndex, Replay, ReplayFrame } from "./types";

interface EncodedArray {
  dtype: string;
  shape: number[];
  b64: string;
}

function decode(a: EncodedArray): ArrayBuffer {
  const bin = atob(a.b64);
  const buf = new ArrayBuffer(bin.length);
  const view = new Uint8Array(buf);
  for (let i = 0; i < bin.length; i++) view[i] = bin.charCodeAt(i);
  return buf;
}

async function getJson<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url}: HTTP ${res.status}`);
  return (await res.json()) as T;
}

export function loadIndex(base: string): Promise<CityIndex> {
  return getJson<CityIndex>(`${base}/index.json`);
}

export function loadCity(base: string, file: string): Promise<CityBundle> {
  return getJson<CityBundle>(`${base}/${file}`);
}

/** Turn a parsed replay JSON object (arrays still base64) into a Replay with typed arrays (little endian, as written by city_sim.export_replay). */
export function parseReplay(raw: Record<string, unknown>): Replay {
  const arrays = raw.arrays as Record<string, EncodedArray> | undefined;
  const frames = raw.frames as ReplayFrame[] | undefined;
  if (raw.schema !== "hanoi-city-replay/1" || !arrays || !frames) throw new Error("not a hanoi-city-replay/1 file");
  const need = (k: string): EncodedArray => {
    const a = arrays[k];
    if (!a) throw new Error(`replay is missing array ${k}`);
    return a;
  };
  const cellN = new Uint16Array(decode(need("cell_n")));
  const cellV = new Uint16Array(decode(need("cell_v")));
  const floodMm = new Uint16Array(decode(need("flood_mm")));
  const peds = new Float32Array(decode(need("peds")));
  const nCells = (raw as unknown as Replay).static.n_cells;
  if (cellN.length !== frames.length * nCells || cellV.length !== frames.length * nCells) throw new Error("replay cell arrays do not match frames x cells");
  const rest: Record<string, unknown> = { ...raw };
  delete rest.arrays;
  return { ...(rest as unknown as Replay), cellN, cellV, floodMm, peds };
}

export async function loadReplay(base: string, file: string): Promise<Replay> {
  return parseReplay(await getJson<Record<string, unknown>>(`${base}/${file}`));
}
