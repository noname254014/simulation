export const SWE_OVERLAY_STORAGE_KEY = "hanoios:swe2d-overlay:v1";

export interface Swe2DOverlay {
  grid: {
    nx: number;
    ny: number;
    dx_m: number;
    dy_m: number;
    cell_order: "row_major_y_then_x";
    coordinate_reference: string;
  };
  snapshots: Array<{ t: number; depths_m: number[] }>;
}

export function parseSwe2DOverlay(value: unknown): Swe2DOverlay | null {
  if (!value || typeof value !== "object" || Array.isArray(value)) return null;
  const candidate = value as Partial<Swe2DOverlay>;
  const grid = candidate.grid;
  if (
    !grid ||
    !Number.isInteger(grid.nx) ||
    !Number.isInteger(grid.ny) ||
    grid.nx < 4 ||
    grid.ny < 4 ||
    grid.nx * grid.ny > 40_000 ||
    !Number.isFinite(grid.dx_m) ||
    grid.dx_m <= 0 ||
    !Number.isFinite(grid.dy_m) ||
    grid.dy_m <= 0 ||
    grid.cell_order !== "row_major_y_then_x" ||
    typeof grid.coordinate_reference !== "string" ||
    !grid.coordinate_reference.includes("local_cartesian")
  ) {
    return null;
  }
  const snapshots = candidate.snapshots;
  if (!Array.isArray(snapshots) || snapshots.length === 0) return null;
  const cellCount = grid.nx * grid.ny;
  if (cellCount * snapshots.length > 250_000) return null;
  for (const snapshot of snapshots) {
    if (
      !snapshot ||
      !Number.isFinite(snapshot.t) ||
      !Array.isArray(snapshot.depths_m) ||
      snapshot.depths_m.length !== cellCount ||
      snapshot.depths_m.some((depth) => !Number.isFinite(depth) || depth < 0)
    ) {
      return null;
    }
  }
  return { grid, snapshots } as Swe2DOverlay;
}

export function readSwe2DOverlay(): Swe2DOverlay | null {
  try {
    const raw = sessionStorage.getItem(SWE_OVERLAY_STORAGE_KEY);
    return raw ? parseSwe2DOverlay(JSON.parse(raw) as unknown) : null;
  } catch {
    return null;
  }
}
