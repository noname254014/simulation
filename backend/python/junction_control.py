"""Điều khiển nút giao và nạp luồng theo tuyến cho lõi CTM (02 §3.4.2–§3.4.3).

§3.4.1 (NODE_FLOWS: hợp lưu/phân lưu FIFO, WATERFILL) đã có ở `simulator._node_flows`. Module này bổ sung:
- `node.control` ∈ {none, stop, signal-average, signal-explicit}: hệ số xả γ_i ∈ [0, 1] nhân vào Q_i **phía gửi**
  của ô vạch dừng (`simulator._simulate_ctm(sending_gate_schedule=...)`), ô vẫn nhận tới năng lực của nó khi đèn đỏ;
- PTT (path-to-turning): β_ab = Σ_{p∋(a,b)} f_p / Σ_{p∋a} f_p, β_a,sink, D_o từ luồng theo tuyến của ASG;
- `run_signal_comparison`: so average với explicit trên hành lang tổng hợp (nhãn synthetic / U).

Giới hạn (§3.4.2): average cho năng lực trung bình đúng (g/C) nhưng KHÔNG cho hiệu ứng pha/offset — kịch bản có làn
sóng xanh phải dùng explicit. PTT là xấp xỉ "tỉ lệ rẽ chuẩn-tĩnh theo kỷ nguyên": giả định trộn tỉ lệ trong ô, không
theo dõi riêng từng tuyến; β cập nhật theo kỷ nguyên phân bổ (300 s) nên phản ứng tuyến mới trễ cỡ một kỷ nguyên.
"""

from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import simulator as sim

KAPPA_STOP_DEFAULT = 0.55  # 0.5–0.6, nhãn U (§3.4.2)


def green_fraction_average(green_s: float, cycle_s: float) -> float:
    """Chế độ average: γ = g/C (DAT-SIG-03), nhãn T cho năng lực trung bình."""
    if not (cycle_s > 0 and 0 <= green_s <= cycle_s):
        raise ValueError("Cần chu kỳ C > 0 và 0 ≤ g ≤ C.")
    return green_s / cycle_s


def green_fraction_explicit(
    cycle_s: float, green_s: float, t0_s: float, dt_s: float, *, green_start_s: float = 0.0, offset_s: float = 0.0
) -> float:
    """Chế độ explicit: γ(t_k) = |G ∩ [t_k, t_k+Δt)| / Δt, G = ⋃_n [offset + green_start + nC, … + g).

    Ví dụ (C) §3.4.2: C=90, g=27, bước con [25, 30) chồng 2 s lên xanh [0, 27) ⇒ γ = 0.40.
    """
    if not (cycle_s > 0 and dt_s > 0 and 0 <= green_s <= cycle_s):
        raise ValueError("Cần C > 0, Δt > 0 và 0 ≤ g ≤ C.")
    a = t0_s - offset_s - green_start_s
    b = a + dt_s
    n = math.floor(a / cycle_s)
    total = 0.0
    while n * cycle_s < b:
        lo, hi = max(a, n * cycle_s), min(b, n * cycle_s + green_s)
        if hi > lo:
            total += hi - lo
        n += 1
    return min(1.0, total / dt_s)


def control_gamma(control: Mapping[str, Any] | None, t0_s: float, dt_s: float) -> float:
    """γ cho một nút theo `node.control` (DAT-NET-12)."""
    kind = (control or {}).get("type", "none")
    if kind == "none":
        return 1.0
    if kind == "stop":
        kappa = float(control.get("kappa_stop", KAPPA_STOP_DEFAULT))  # type: ignore[union-attr]
        if not 0.0 < kappa <= 1.0:
            raise ValueError("kappa_stop phải thuộc (0, 1].")
        return kappa
    if kind == "signal":
        c = control  # type: ignore[assignment]
        mode = c.get("mode", "average")
        cycle, green = float(c["cycle_s"]), float(c["green_s"])
        if mode == "average":
            return green_fraction_average(green, cycle)
        if mode == "explicit":
            return green_fraction_explicit(cycle, green, t0_s, dt_s, green_start_s=float(c.get("green_start_s", 0.0)),
                                           offset_s=float(c.get("offset_s", 0.0)))
        raise ValueError("signal.mode phải là 'average' hoặc 'explicit'.")
    raise ValueError(f"node.control không hợp lệ: {kind!r}.")


def sending_gate_schedule(
    controls: Mapping[int, Mapping[str, Any]], n_cells: int, n_steps: int, dt_s: float, t_start_s: float = 0.0
) -> list[list[float]]:
    """Lịch γ theo (bước, ô) cho `_simulate_ctm(sending_gate_schedule=…)`; ô không điều khiển có γ = 1."""
    if n_cells < 1 or n_steps < 1 or dt_s <= 0:
        raise ValueError("n_cells, n_steps ≥ 1 và Δt > 0.")
    if any(not 0 <= cell < n_cells for cell in controls):
        raise ValueError("Chỉ số ô điều khiển nằm ngoài miền.")
    rows = []
    for step in range(n_steps):
        row = [1.0] * n_cells
        for cell, control in controls.items():
            row[cell] = control_gamma(control, t_start_s + step * dt_s, dt_s)
        rows.append(row)
    return rows


# --------------------------------------------------------------------------- PTT (§3.4.3)


def path_to_turning(paths: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """β_ab, β_a,sink, D_o từ luồng theo tuyến f_p = d_od·s_p. `paths = [{"edges": [...], "flow": f}, …]`.

    Mẫu số 0 ⇒ cạnh không có luồng, không có β (người gọi dùng `fallback_proportions`).
    Tuyến phải là đường đơn (không lặp cạnh) và f ≥ 0 hữu hạn.
    """
    through: dict[Any, float] = {}
    trans: dict[tuple[Any, Any], float] = {}
    ends: dict[Any, float] = {}
    origin: dict[Any, float] = {}
    for p in paths:
        edges, f = list(p["edges"]), p["flow"]
        if isinstance(f, bool) or not isinstance(f, (int, float)) or not math.isfinite(f) or f < 0:
            raise ValueError("Luồng tuyến phải là số hữu hạn không âm.")
        if not edges or len(set(edges)) != len(edges):
            raise ValueError("Tuyến phải khác rỗng và không lặp cạnh.")
        origin[edges[0]] = origin.get(edges[0], 0.0) + f
        for a in edges:
            through[a] = through.get(a, 0.0) + f
        for a, b in zip(edges, edges[1:]):
            trans[(a, b)] = trans.get((a, b), 0.0) + f
        ends[edges[-1]] = ends.get(edges[-1], 0.0) + f
    key = lambda x: str(x)  # noqa: E731
    return {
        "through_flow": {a: through[a] for a in sorted(through, key=key)},
        "beta": {ab: trans[ab] / through[ab[0]] for ab in sorted(trans, key=lambda t: (key(t[0]), key(t[1])))
                 if through[ab[0]] > 0},
        "beta_sink": {a: ends[a] / through[a] for a in sorted(ends, key=key) if through[a] > 0},
        "origin_demand": {o: origin[o] for o in sorted(origin, key=key)},
    }


def ptt_to_json(ptt: Mapping[str, Any]) -> dict[str, Any]:
    """Dạng an toàn cho JSON (khóa cặp (a, b) không serialize được)."""
    return {
        "through_flow": [{"edge": a, "flow": f} for a, f in ptt["through_flow"].items()],
        "beta": [{"from": a, "to": b, "beta": v} for (a, b), v in ptt["beta"].items()],
        "beta_sink": [{"edge": a, "beta": v} for a, v in ptt["beta_sink"].items()],
        "origin_demand": [{"edge": o, "demand": d} for o, d in ptt["origin_demand"].items()],
    }


def fallback_proportions(capacities: Sequence[float]) -> list[float]:
    """β mặc định khi cạnh không có luồng: chia theo năng lực (đều nếu toàn 0)."""
    caps = [float(c) for c in capacities]
    if not caps or any(not math.isfinite(c) or c < 0 for c in caps):
        raise ValueError("Năng lực phải hữu hạn, không âm.")
    total = math.fsum(caps)
    return [1.0 / len(caps)] * len(caps) if total == 0 else [c / total for c in caps]


def turning_rows(
    ptt: Mapping[str, Any], incoming: Sequence[Any], outgoing: Sequence[Any], *,
    capacities: Mapping[Any, float] | None = None, include_sink: bool = False,
) -> list[list[float]]:
    """Ma trận rẽ cho `simulator._node_flows` (mỗi hàng tổng 1). `include_sink=True` thêm cột "thoát"
    (CTM cần ô/cạnh thoát tường minh); nếu không, luồng thoát tại nút là lỗi (sẽ làm mất khối lượng)."""
    rows = []
    for a in incoming:
        through = ptt["through_flow"].get(a, 0.0)
        sink = ptt["beta_sink"].get(a, 0.0)
        if through <= 0:
            row = fallback_proportions([(capacities or {}).get(b, 1.0) for b in outgoing])
            sink = 0.0
        else:
            row = [ptt["beta"].get((a, b), 0.0) for b in outgoing]
            if abs(math.fsum(row) + sink - 1.0) > 1e-9:
                raise ValueError(f"Cạnh {a!r}: có luồng rẽ sang cạnh không thuộc `outgoing`.")
        if include_sink:
            row = row + [sink]
        elif sink > 1e-12:
            raise ValueError(f"Cạnh {a!r} có tuyến kết thúc tại nút; dùng include_sink=True.")
        s = math.fsum(row)
        rows.append([x / s for x in row])
    return rows


# --------------------------------------------------------------------------- hành lang tổng hợp


def synthetic_cells(
    n: int, *, vf_mps: float, q_pcu_per_h: float, rho_j_pcu_per_km: float, length_m: float, dt_s: float, lanes: int = 1
) -> list[dict[str, Any]]:
    """Ô CTM tam giác thuần (nhãn synthetic): critical = q/(3600 v_f), w = q/(3600 (ρ_j − ρ_c))."""
    rho_j = rho_j_pcu_per_km / 1000.0
    rho_c = (q_pcu_per_h / 3600.0) / vf_mps
    if not 0 < rho_c < rho_j:
        raise ValueError("Cần 0 < ρ_c < ρ_j.")
    w = (q_pcu_per_h / 3600.0) / (rho_j - rho_c)
    return [
        {"link_index": 0, "is_link_entry": i == 0, "count": 0.0, "lanes": lanes, "critical_density": rho_c,
         "jam_density": rho_j, "capacity_per_step": q_pcu_per_h * lanes * dt_s / 3600.0, "storage": rho_j * length_m * lanes,
         "lambda": vf_mps * dt_s / length_m, "omega": w * dt_s / length_m, "capacity_factor": 1.0,
         "speed_factor": 1.0, "free_speed": vf_mps, "backward_wave_speed": w}
        for i in range(n)
    ]


def run_signal_comparison(
    *, cycle_s: float = 90.0, green_s: float = 27.0, dt_s: float = 5.0, n_cycles: int = 10, n_cells: int = 6,
    stop_cell: int = 3, vf_mps: float = 13.9, q_pcu_per_h: float = 1800.0, rho_j_pcu_per_km: float = 150.0,
    length_m: float = 100.0, kappa_stop: float = KAPPA_STOP_DEFAULT, queue_fill: float = 0.8,
) -> dict[str, Any]:
    """Hàng đợi bão hòa trước một vạch dừng: none / stop / signal-average / signal-explicit.

    Với hàng đợi không cạn, mọi chế độ có tín hiệu xả đúng γ·Q·T sau mỗi chu kỳ trọn; chỉ explicit tái hiện việc
    xả dồn trong pha xanh (hiệu ứng pha). Tham số tổng hợp, nhãn U.
    """
    if not (0 <= stop_cell < n_cells - 1) or n_cycles < 1 or dt_s <= 0:
        raise ValueError("Cần 0 ≤ stop_cell < n_cells − 1, n_cycles ≥ 1, Δt > 0.")
    steps_per_cycle = cycle_s / dt_s
    if abs(steps_per_cycle - round(steps_per_cycle)) > 1e-9:
        raise ValueError("Chu kỳ phải là bội nguyên của Δt để so sánh tại biên chu kỳ.")
    n_steps = int(round(n_cycles * steps_per_cycle))
    cells = synthetic_cells(n_cells, vf_mps=vf_mps, q_pcu_per_h=q_pcu_per_h, rho_j_pcu_per_km=rho_j_pcu_per_km,
                            length_m=length_m, dt_s=dt_s)
    q_step = cells[0]["capacity_per_step"]
    init = [queue_fill * cells[i]["storage"] if i <= stop_cell else 0.0 for i in range(n_cells)]
    topo = sim._linear_ctm_topology(n_cells)
    controls: dict[str, dict[str, Any] | None] = {
        "none": None,
        "stop": {"type": "stop", "kappa_stop": kappa_stop},
        "average": {"type": "signal", "mode": "average", "cycle_s": cycle_s, "green_s": green_s},
        "explicit": {"type": "signal", "mode": "explicit", "cycle_s": cycle_s, "green_s": green_s},
    }
    theory_cycle = green_s * q_pcu_per_h / 3600.0  # γ·Q·C = g·Q (PCU/chu kỳ)
    out: dict[str, Any] = {}
    cum_by_mode: dict[str, list[float]] = {}
    for name, control in controls.items():
        sched = sending_gate_schedule({stop_cell: control}, n_cells, n_steps, dt_s) if control else None
        raw = sim._simulate_ctm(
            cells, [2.0 * q_step] * n_steps, [math.inf] * n_steps, dt_s, length_m, buffer_origin_demand=True,
            initial_counts=init, topology=topo, collect_flows=True, sending_gate_schedule=sched)
        cum, acc = [], 0.0
        for s in raw["states"]:
            acc += s["cell_outflows"][stop_cell]
            cum.append(acc)
        cum_by_mode[name] = cum
        ends = [cum[int(round((c + 1) * steps_per_cycle)) - 1] for c in range(n_cycles)]
        out[name] = {
            "discharge_at_cycle_ends_pcu": ends,
            "max_stopline_cell_count_pcu": max(s["counts"][stop_cell] for s in raw["states"]),
            "origin_queue_final_pcu": raw["origin_queue"],
            "mass_balance_error": raw["mass_balance_error"],
        }
    half = int(round(0.5 * steps_per_cycle)) - 1
    out["theory"] = {"gamma": green_s / cycle_s, "discharge_per_cycle_pcu": theory_cycle,
                     "kappa_stop": kappa_stop, "cycle_s": cycle_s, "green_s": green_s}
    out["phase_effect"] = {
        "discharge_at_half_cycle_pcu": {k: cum_by_mode[k][half] for k in ("average", "explicit")},
        "max_within_cycle_cum_difference_pcu": max(abs(a - b) for a, b in zip(cum_by_mode["average"], cum_by_mode["explicit"])),
        "max_cycle_end_abs_error_vs_theory_pcu": {
            k: max(abs(v - (i + 1) * theory_cycle) for i, v in enumerate(out[k]["discharge_at_cycle_ends_pcu"]))
            for k in ("average", "explicit")},
    }
    out["label"] = "synthetic corridor; parameters U; average ≠ explicit trong chu kỳ (02 §3.4.2)"
    return out
