"""CTM thật (`simulator._simulate_ctm`) chạy qua cổng chấp nhận bước MOD-VAL (`stepgate`).

Theo 02 §2.2/§2.6/§13: mỗi bước đồng bộ Δτ gồm m bước con Δt' = Δτ/m. Module chủ (`_simulate_ctm`) tự kiểm lớp D;
MOD-VAL quét lại **độc lập** trên vùng staging (INV-01/02/04/06/07/09). Vi phạm ⇒ hủy staging, R1 nhân đôi m
(≤ 3 lần) thử lại cùng bước; hết R1 ⇒ R2 (khôi phục checkpoint) một lần/cửa sổ; hết cả hai ⇒ `failed`.

Với `base_m = Δτ/STEP_SECONDS` (=12) và không có sự cố, kết quả khớp `simulator.run_scenario` tới sai số làm tròn
(~1e-14, cùng nhân tử nhu cầu theo bước 5 s): xem test `test_gated_ctm_reproduces_baseline_run`.

Giới hạn: không ghép ngập→giao thông (`couple_flood_to_traffic` bị bỏ qua); INV-03 chỉ ở chế độ ngoại tuyến
Richardson cho TRF; INV-05 (thời gian tường) là hàm thuần riêng vì thời gian tường không tất định (INV-13).
"""

from __future__ import annotations

import math
from typing import Any, Callable, Mapping, Sequence

import simulator as sim
import stepgate as sg

# thông điệp tự kiểm của _simulate_ctm (lớp D) → bất biến mà cổng quy kết
_SELF_CHECKS = (
    ("CFL condition violated", "INV-02"),
    ("Negative vehicle count", "INV-09"),
    ("Non-finite vehicle count", "INV-09"),
    ("Cell storage exceeded", "INV-06"),
    ("Vehicle conservation invariant failed", "INV-01"),
)

RateFn = Callable[[int, int, int], float]  # (bước đồng bộ k, bước con j, tổng bước con m) → PCU/s


def keyed_rate_fn(demand_pcu_per_hour: float, seed: int, *, parent_step_s: int = sim.STEP_SECONDS,
                  dtau_s: float = 60.0) -> RateFn:
    """Nhu cầu theo nhân tử `_keyed_demand_factor` của bước cha 5 s (hằng số từng đoạn). Khi R1 chia nhỏ bước con,
    mọi bước con của cùng bước cha dùng cùng tốc độ nạp ⇒ tổng nhu cầu không đổi."""
    per = int(round(dtau_s / parent_step_s))
    if per < 1 or abs(per * parent_step_s - dtau_s) > 1e-9:
        raise ValueError("Δτ phải là bội nguyên của bước cha.")

    def rate(k: int, j: int, m: int) -> float:
        parent = k * per + min(per - 1, (j * per) // m)
        return demand_pcu_per_hour * sim._keyed_demand_factor(seed, parent) / 3600.0

    return rate


class GatedCTM:
    """Bộ chuyển `step`/`evaluate` cho `stepgate.run_gated` trên CTM thật."""

    def __init__(
        self,
        topology: dict[str, Any],
        rate_fn: RateFn,
        *,
        cell_factory: Callable[[float], list[dict[str, Any]]] | None = None,
        dtau_s: float = 60.0,
        base_m: int = 12,
        cell_length_m: float | None = None,
        tol: sg.GateTolerances = sg.DEFAULT_TOL,
        schedules_fn: Callable[[int, int, float], Mapping[str, Any]] | None = None,
    ):
        if base_m < 1 or dtau_s <= 0:
            raise ValueError("base_m ≥ 1 và Δτ > 0.")
        self.topology, self.rate_fn = topology, rate_fn
        self.cell_factory = cell_factory or (lambda dt: sim._build_cells(dt, check_cfl=False))
        self.dtau_s, self.base_m, self.tol = float(dtau_s), int(base_m), tol
        self.cell_length_m = float(sim.CELL_LENGTH_M if cell_length_m is None else cell_length_m)
        self.schedules_fn = schedules_fn
        self.max_mult = 1
        self._cells_cache: dict[float, list[dict[str, Any]]] = {}
        self._stage: dict[str, Any] | None = None

    def cells(self, dt: float) -> list[dict[str, Any]]:
        key = round(dt, 12)
        if key not in self._cells_cache:
            self._cells_cache[key] = self.cell_factory(dt)
        return self._cells_cache[key]

    def initial_state(self, counts: Sequence[float] | None = None, origin_queue: float = 0.0) -> dict[str, Any]:
        n = len(self.cells(self.dtau_s / self.base_m))
        return {"t_s": 0.0, "counts": list(counts) if counts is not None else [0.0] * n,
                "origin_queue": float(origin_queue), "cum_demand": 0.0, "cum_outflow": 0.0}

    def step(self, state: Mapping[str, Any], k: int, refine: Mapping[str, int]) -> dict[str, Any]:
        mult = int(refine.get("TRF", 1))
        m = self.base_m * mult
        self.max_mult = max(self.max_mult, mult)
        dt = self.dtau_s / m
        cells = self.cells(dt)
        demand = [self.rate_fn(k, j, m) * dt for j in range(m)]
        kwargs = dict(self.schedules_fn(k, m, dt)) if self.schedules_fn else {}
        try:
            raw = sim._simulate_ctm(
                cells, demand, [math.inf] * m, dt, self.cell_length_m, buffer_origin_demand=True,
                initial_counts=list(state["counts"]), initial_origin_queue=state["origin_queue"],
                topology=self.topology, collect_flows=True, **kwargs,
            )
        except RuntimeError as exc:
            self._stage = None
            for needle, inv in _SELF_CHECKS:
                if needle in str(exc):
                    measured = None
                    if inv == "INV-02":  # đo CFL thật từ tham số vật lý để báo phần dư, không chỉ trần R_CAP
                        measured = sg.inv02_cfl([c["free_speed"] for c in cells], [c["backward_wave_speed"] for c in cells],
                                                self.cell_length_m, dt, self.tol)
                    raise sg.StepRejected(inv, "MOD-TRF", str(exc), result=measured) from exc
            raise
        self._stage = {"raw": raw, "cells": cells, "dt": dt, "m": m, "kwargs": kwargs}
        return {"t_s": state["t_s"] + self.dtau_s, "counts": raw["counts"], "origin_queue": raw["origin_queue"],
                "cum_demand": state["cum_demand"] + raw["cumulative_demand"],
                "cum_outflow": state["cum_outflow"] + raw["total_outflow"], "m": m, "dt_prime_s": dt}

    def evaluate(self, prev: Mapping[str, Any], staged: Mapping[str, Any], k: int,
                 refine: Mapping[str, int]) -> list[sg.InvResult]:
        """Quét độc lập của MOD-VAL trên vùng staging (không dùng kết luận tự kiểm của module chủ)."""
        st = self._stage
        if st is None:
            raise RuntimeError("evaluate() được gọi khi không có vùng staging hợp lệ.")
        raw, cells, dt, kwargs = st["raw"], st["cells"], st["dt"], st["kwargs"]
        tol, n = self.tol, len(cells)
        states = raw["states"]
        out: list[sg.InvResult] = [
            sg.inv01_conservation(
                prev["counts"], raw["counts"], boundary_before=[prev["origin_queue"]],
                boundary_after=[raw["origin_queue"]], f_in=raw["cumulative_demand"], f_out=raw["total_outflow"], tol=tol),
            sg.inv02_cfl([c["free_speed"] for c in cells], [c["backward_wave_speed"] for c in cells],
                         self.cell_length_m, dt, tol),
            sg.inv04_causality([], t_prev=prev["t_s"], t_next=staged["t_s"], dtau=self.dtau_s),
        ]
        storage = [float(c["storage"]) for c in cells]
        out.append(sg.inv06_density([x for s in states for x in s["counts"]], storage * len(states),
                                    [s["origin_queue"] for s in states], tol))
        cap = [float(c["capacity_per_step"]) for c in cells]

        def factor(name: str, j: int) -> list[float]:
            sched = kwargs.get(name)
            return list(sched[j]) if sched is not None else [1.0] * n

        y_out: list[float] = []
        s_out: list[float] = []
        q_out: list[float] = []
        y_in: list[float] = []
        r_in: list[float] = []
        for j, s in enumerate(states):
            cf, gate = factor("capacity_factor_schedule", j), factor("sending_gate_schedule", j)
            y_out += s["cell_outflows"]
            s_out += s["sending"]
            q_out += [cap[i] * cf[i] * gate[i] for i in range(n)]
            y_in += s["cell_inflows"]
            r_in += s["receiving"]
        out.append(sg.inv07_flux(y_out, s_out, [math.inf] * len(y_out), q_dt=q_out, tol=tol))
        out[-1].detail["side"] = "outflow ≤ S ≤ Q·Δt·φ_q·γ"
        inflow = sg.inv07_flux(y_in, y_in, r_in, tol=tol)
        if inflow.r > out[-1].r:
            inflow.detail["side"] = "inflow ≤ R"
            out[-1] = inflow
        # quét cả các bước con lẫn vectơ SẼ ĐƯỢC COMMIT (raw["counts"], raw["origin_queue"]): giá trị sai nằm ở bản commit
        # nhưng không nằm ở bước con nào vẫn phải bị chặn
        out.append(sg.inv09_finite_nonneg(
            {"counts": [x for s in states for x in s["counts"]] + list(raw["counts"]),
             "origin_queue": [s["origin_queue"] for s in states] + [raw["origin_queue"]]},
            tol=tol))
        out[-1].offender = "MOD-TRF"
        return out


def run_gated_ctm(
    topology: dict[str, Any],
    rate_fn: RateFn,
    n_steps: int,
    *,
    cell_factory: Callable[[float], list[dict[str, Any]]] | None = None,
    dtau_s: float = 60.0,
    base_m: int = 12,
    cell_length_m: float | None = None,
    tol: sg.GateTolerances = sg.DEFAULT_TOL,
    checkpoint_every: int = 10,
    initial_counts: Sequence[float] | None = None,
    initial_origin_queue: float = 0.0,
    schedules_fn: Callable[[int, int, float], Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Chạy `n_steps` bước đồng bộ qua cổng; trả trạng thái cuối, chuỗi theo bước đồng bộ, manifest và sự kiện."""
    g = GatedCTM(topology, rate_fn, cell_factory=cell_factory, dtau_s=dtau_s, base_m=base_m,
                 cell_length_m=cell_length_m, tol=tol, schedules_fn=schedules_fn)
    state0 = g.initial_state(initial_counts, initial_origin_queue)
    series: dict[int, dict[str, float]] = {}

    def on_commit(k: int, st: Mapping[str, Any]) -> None:  # ghi đè theo chỉ số ⇒ an toàn khi R2 chạy lại
        series[k] = {"minute": st["t_s"] / 60.0, "vehicles_in_network": math.fsum(st["counts"]),
                     "origin_queue_pcu": st["origin_queue"], "m": st["m"]}

    res = sg.run_gated(g.step, g.evaluate, state0, n_steps, tol=tol, checkpoint_every=checkpoint_every,
                       on_commit=on_commit)
    st = res["state"]
    in_net = math.fsum(st["counts"])
    inventory_error = (state0["origin_queue"] + math.fsum(state0["counts"]) + st["cum_demand"]
                       - st["cum_outflow"] - in_net - st["origin_queue"])
    return {
        "status": res["status"], "error_code": res["error_code"], "steps_committed": res["steps_committed"],
        "sync_step_s": dtau_s,
        "substeps": {"base_m": base_m, "base_dt_prime_s": dtau_s / base_m, "max_m_used": base_m * g.max_mult},
        "final": {"t_s": st["t_s"], "vehicles_in_network": in_net, "origin_queue_pcu": st["origin_queue"],
                  "cumulative_demand_pcu": st["cum_demand"], "cumulative_outflow_pcu": st["cum_outflow"],
                  "run_inventory_error_pcu": inventory_error, "counts": st["counts"]},
        "series": [series[i] for i in sorted(series)],
        "manifest": res["manifest"], "events": res["events"], "events_truncated": res["events_truncated"],
        "ewma": res["ewma"], "note": res["note"],
    }
