"""City flood field: SCS-CN rain excess + river overflow on a depth grid solved by ``flood2d.simulate_diffusion_budgeted``, mapped to links.

Chain (DOC-02 §7): rain (mm, cumulative) -> per-cell SCS-CN runoff increment (``hydrology.scs_cn_runoff_increment_mm``) -> source term of the
budgeted 2-D diffusion step -> depth grid -> link depth (max over the cells the link crosses, §7.7 mode ``max``) ->
``impact.step_impact_filter`` (60 s sync step, hysteresis) -> phi_q, phi_v, passable for ``network_ctm``.

PROXY, stated everywhere it is used: there is no DEM for Hanoi in this repository, so the bed is flat and the water spreads by diffusion from
where it is produced (rain excess, higher on built-up cells) and from the river bank band during an overflow event.  Depths are therefore
*relative flood depths on a flat proxy bed*, not predictions for real streets.  When a DEM exists it replaces this class behind the same
interface.  The volume ledger closes: ``V_end - V_0 = rain_excess + overflow - drained`` (checked in the tests).
"""

from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import flood2d
import hydrology
import impact

__all__ = ["FloodField", "storm_minutes", "point_in_polygon"]

LABEL = "PROXY (no DEM): flat bed, diffusion from rain excess / river bank; relative depths only"


def storm_minutes(total_mm: float, duration_min: int, *, block_min: int = 10, a: float = 1500.0, b: float = 10.0, c: float = 0.75) -> list[float]:
    """Per-minute rain depth [mm]: the alternating-block IDF shape (``hydrology.alternating_block_storm``; the IDF coefficients are label U),
    rescaled so that the storm totals ``total_mm``."""
    if not (isinstance(total_mm, (int, float)) and math.isfinite(total_mm) and total_mm >= 0):
        raise ValueError("total_mm must be finite and >= 0")
    if total_mm == 0:
        return [0.0] * int(duration_min)
    if int(duration_min) < 1 or int(block_min) < 1:
        raise ValueError("duration_min and block_min must be >= 1")
    n_blocks = -(-int(duration_min) // int(block_min))  # the IDF construction needs whole blocks: build ceil(d/b) blocks, keep the first d minutes
    shape = hydrology.alternating_block_storm(a, b, c, n_blocks * int(block_min), int(block_min))[: int(duration_min)]
    s = math.fsum(shape)
    return [x * total_mm / s for x in shape]


def point_in_polygon(x: float, y: float, poly: Sequence[Sequence[float]]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


class FloodField:
    def __init__(self, bundle: Mapping[str, Any], *, cell_m: float = 50.0, margin_m: float = 100.0, diffusion_m2_s: float = 5.0,
                 drain_k_per_s: float = 5.0e-5, cn_pervious: float = 75.0, cn_impervious: float = 98.0, road_imperviousness: float = 0.15,
                 bank_m: float = 60.0, dt_s: float = 60.0) -> None:
        for name, v in (("cell_m", cell_m), ("diffusion_m2_s", diffusion_m2_s), ("dt_s", dt_s)):
            if not (isinstance(v, (int, float)) and math.isfinite(v) and v > 0):
                raise ValueError(f"{name} must be positive and finite")
        if not (30.0 <= cn_pervious <= 100.0 and 30.0 <= cn_impervious <= 100.0):
            raise ValueError("curve numbers must be in [30, 100]")
        x0, y0, x1, y1 = bundle["extent_m"]
        self.cell = float(cell_m)
        self.x0, self.y0 = x0 - margin_m, y0 - margin_m
        self.cols = max(1, int(math.ceil((x1 + margin_m - self.x0) / self.cell)))
        self.rows = max(1, int(math.ceil((y1 + margin_m - self.y0) / self.cell)))
        self.D, self.k_drain, self.dt = float(diffusion_m2_s), float(drain_k_per_s), float(dt_s)
        self.label = LABEL
        area = self.cell * self.cell
        # ---- land cover ------------------------------------------------------------------------------------------
        built = [[0.0] * self.cols for _ in range(self.rows)]
        for b in bundle["buildings"]:
            cx = math.fsum(p[0] for p in b["xy"]) / len(b["xy"])
            cy = math.fsum(p[1] for p in b["xy"]) / len(b["xy"])
            i, j = self.cell_of(cx, cy)
            if i is not None:
                built[i][j] += b["area_m2"]
        polys = [a["xy"] for a in bundle["water"]["areas"]]
        self.water = [[False] * self.cols for _ in range(self.rows)]
        self.bank = [[False] * self.cols for _ in range(self.rows)]
        bank_cells = max(1, int(round(bank_m / self.cell)))
        for i in range(self.rows):
            for j in range(self.cols):
                x, y = self.x0 + (j + 0.5) * self.cell, self.y0 + (i + 0.5) * self.cell
                self.water[i][j] = any(point_in_polygon(x, y, p) for p in polys)
        for i in range(self.rows):
            for j in range(self.cols):
                if self.water[i][j]:
                    continue
                for di in range(-bank_cells, bank_cells + 1):
                    for dj in range(-bank_cells, bank_cells + 1):
                        ii, jj = i + di, j + dj
                        if 0 <= ii < self.rows and 0 <= jj < self.cols and self.water[ii][jj]:
                            self.bank[i][j] = True
                            break
                    if self.bank[i][j]:
                        break
        self.cn = []
        for i in range(self.rows):
            row = []
            for j in range(self.cols):
                if self.water[i][j]:
                    row.append(100.0)
                    continue
                imp = min(1.0, built[i][j] / area + road_imperviousness)
                row.append(cn_pervious * (1.0 - imp) + cn_impervious * imp)
            self.cn.append(row)
        self.depth = [[0.0] * self.cols for _ in range(self.rows)]
        self.rain_cum_mm = 0.0
        self.t = 0.0
        self.ledger = {"rain_excess_m3": 0.0, "overflow_m3": 0.0, "drained_m3": 0.0, "closure_error_m3": 0.0}
        # ---- link and station sampling ----------------------------------------------------------------------------
        self.link_cells: dict[str, list[tuple[int, int]]] = {}
        for l in bundle["roads"]["links"]:
            cells: set[tuple[int, int]] = set()
            g = l["geometry"]
            for a, b in zip(g, g[1:]):
                n = max(1, int(math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / (self.cell / 2.0))))
                for k in range(n + 1):
                    ij = self.cell_of(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
                    if ij[0] is not None:
                        cells.add(ij)  # type: ignore[arg-type]
            self.link_cells[l["id"]] = sorted(cells)
        self.filters = {lid: impact.ImpactFilterState() for lid in self.link_cells}
        self.link_impact: dict[str, dict[str, Any]] = {}

    # ----------------------------------------------------------------------------------------------------- geometry
    def cell_of(self, x: float, y: float) -> tuple[int | None, int | None]:
        j, i = int(math.floor((x - self.x0) / self.cell)), int(math.floor((y - self.y0) / self.cell))
        return (i, j) if 0 <= i < self.rows and 0 <= j < self.cols else (None, None)

    def depth_at(self, x: float, y: float) -> float:
        i, j = self.cell_of(x, y)
        return 0.0 if i is None else self.depth[i][j]

    def volume_m3(self) -> float:
        return math.fsum(v for r in self.depth for v in r) * self.cell * self.cell

    # ------------------------------------------------------------------------------------------------------- step
    def step(self, rain_mm: float = 0.0, *, overflow_m3_s: float = 0.0, drain_on: bool = True) -> dict[str, Any]:
        """Advance one sync step (``dt_s``): ``rain_mm`` fell during the step, ``overflow_m3_s`` enters over the river-bank band."""
        if not (math.isfinite(rain_mm) and rain_mm >= 0 and math.isfinite(overflow_m3_s) and overflow_m3_s >= 0):
            raise ValueError("rain_mm and overflow_m3_s must be finite and >= 0")
        prev, cur = self.rain_cum_mm, self.rain_cum_mm + rain_mm
        bank_n = sum(1 for r in self.bank for v in r if v)
        ovf_rate = overflow_m3_s / (bank_n * self.cell * self.cell) if (bank_n and overflow_m3_s > 0) else 0.0
        src = []
        for i in range(self.rows):
            row = []
            for j in range(self.cols):
                excess_mm = hydrology.scs_cn_runoff_increment_mm(prev, cur, self.cn[i][j]) if rain_mm > 0 else 0.0
                row.append(excess_mm / 1000.0 / self.dt + (ovf_rate if self.bank[i][j] else 0.0))
            src.append(row)
        # stability of the explicit scheme: the budgeted solver rejects dt > dx^2/(4D), so sub-step it here
        dt_max = 0.9 * self.cell * self.cell / (4.0 * self.D)
        res = flood2d.simulate_diffusion_budgeted(self.depth, cell_size_m=self.cell, diffusion_m2_per_s=self.D, time_step_s=min(dt_max, self.dt),
                                                  duration_s=self.dt, rainfall_m_per_s=src, infiltration_m_per_s=0.0,
                                                  drainage_m_per_s=self.k_drain if drain_on else 0.0, record_every=10 ** 9)
        self.depth = res["snapshots"][-1]["grid"]
        self.rain_cum_mm, self.t = cur, self.t + self.dt
        b = res["budget"]
        ovf = overflow_m3_s * self.dt if bank_n else 0.0
        self.ledger["overflow_m3"] += ovf
        self.ledger["rain_excess_m3"] += b["rain_m3"] - ovf
        self.ledger["drained_m3"] += b["drainage_m3"]
        self.ledger["closure_error_m3"] += b["closure_error_m3"]
        return {"max_depth_m": max(max(r) for r in self.depth), "volume_m3": self.volume_m3(), "substeps": res["steps"], "budget": b}

    # --------------------------------------------------------------------------------------------------- mapping
    def link_depths(self) -> dict[str, float]:
        return {lid: max((self.depth[i][j] for i, j in cells), default=0.0) for lid, cells in self.link_cells.items()}

    def update_link_impacts(self) -> dict[str, dict[str, Any]]:
        """One 60 s sync step of the hysteresis filter for every link; returns ``{link: step_impact_filter result}``."""
        out = {}
        for lid, d in self.link_depths().items():
            out[lid] = impact.step_impact_filter(self.filters[lid], d)
        self.link_impact = out
        return out

    def frame_mm(self) -> list[int]:
        """Row-major depth in whole millimetres (viewer replay format), clipped to uint16."""
        return [min(65535, int(round(v * 1000.0))) for r in self.depth for v in r]
