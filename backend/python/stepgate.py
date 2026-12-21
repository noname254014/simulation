"""MOD-VAL: cổng chấp nhận bước, bất biến INV-01…14 và thang rollback (02 §2.5–2.7, §13).

Phạm vi (đặc tả `02_MATH_AND_PHYSICS.md`):
- §13.1 phần dư chuẩn hóa  r = |residual| / (tol · max(1, scale))  — đỏ khi r > 1;
- §13.2 INV-01…14 (mỗi bất biến một hàm, tất định, thứ tự cộng cố định bằng `math.fsum`);
- §13.3.3 trôi sai số: EWMA(max_i r_i) → yêu cầu R2;
- §13.3.4 quy kết module offender;  §13.3.5 thang degrade (INV-05);
- §13.6 hợp đồng báo cáo vi phạm (EVT-VAL-01 / EVT-RUN-08, tối đa K=20 phần tử xấu nhất);
- §2.6 thang rollback R1 (nhân đôi số bước con, ≤ 3 lần) → R2 (khôi phục checkpoint, 1 lần/cửa sổ) → thất bại;
- §2.1 chuẩn trạng thái có trọng số và báo cáo "ổn định ≠ tốt".

Nhãn: mọi dung sai/ngưỡng là DAT-PRM-13 — nhãn **U** (chưa chốt ở P2) trừ khi ghi khác. Bất biến xanh là điều
kiện CẦN, không chứng minh mô phỏng đúng (§13.5: F3/F4 qua được INV-01). Module này không clip để che lỗi:
nó chỉ đo, quy kết và yêu cầu tinh chỉnh bước.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import statistics
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Sequence

CONTRACT_VERSION = "CV-0.1-prototype-synthetic"
R_CAP = 1.0e12  # trần báo cáo để JSON không chứa inf/NaN
K_WORST = 20  # §13.6: tối đa K phần tử vi phạm lớn nhất

# §2.2 thứ tự cập nhật; dùng để hòa offender "vị trí nhỏ nhất" (§13.3.4)
UPDATE_ORDER = (
    "INT", "SCN", "WX", "HAZ", "HYD", "VUL", "PWR", "WTR", "TEL", "IMP", "NET", "DEM",
    "ASG", "SIG", "TRF", "MTR", "EMG", "AIR", "POP", "HLT", "ECO", "SUP", "MET", "DA",
)

# Mã lỗi theo §13.2 (cột "Mã khi đỏ")
INV_CODES = {
    "INV-01": "E-VAL-001", "INV-02": "E-VAL-002", "INV-03": "E-VAL-003", "INV-04": "E-VAL-004",
    "INV-05": "E-VAL-005", "INV-06": "E-VAL-002", "INV-07": "E-VAL-002", "INV-08": "E-VAL-001",
    "INV-09": "E-VAL-002", "INV-10": "E-SIM-010", "INV-11": "E-VAL-001", "INV-12": "E-VAL-001",
    "INV-13": "E-SIM-009", "INV-14": "E-SIM-010",
}
FATAL_INVS = frozenset({"INV-10", "INV-14"})  # §13.1 lớp S: dừng run ngay


@dataclass(frozen=True)
class GateTolerances:
    """DAT-PRM-13 (nhãn U trừ khi ghi khác)."""

    tol_cons: float = 1e-9          # INV-01/08/11/12 (tương đối); cơ sở C: cộng float64 ~1e-14 ở N=1e6
    eps_rho: float = 1e-9           # INV-06
    eps_y: float = 1e-9             # INV-07
    cfl_max: float = 1.0            # INV-02 cứng (T)
    cfl_design: float = 0.9         # thiết kế (U)
    tol_neg: float = 1e-12          # INV-09 theo thang trường
    eps_components: Mapping[str, float] = field(
        default_factory=lambda: {"HYD": 0.010, "TRF": 0.015, "PWR": 0.005, "POP": 0.010, "COUPLING": 0.010}
    )
    eps_total: float = 0.05         # cộng tuyến tính, bảo thủ (§2.5)
    ewma_lambda: float = 0.2
    drift_threshold: float = 0.5
    drift_window: int = 10
    t_budget_s: float = 6.0         # RTF_min = 10, Δτ = 60 s (REQ-N-02)
    kappa_spike: float = 3.0
    n_med: int = 5
    rss_max_bytes: int = 4 * 2**30  # REQ-N-17


DEFAULT_TOL = GateTolerances()


# --------------------------------------------------------------------------- kết quả bất biến


@dataclass
class InvResult:
    inv: str
    r: float                      # phần dư chuẩn hóa lớn nhất (đỏ khi > 1)
    residual: float               # |phần dư| tuyệt đối của phần tử xấu nhất
    tol: float
    scale: float
    offender: str | None = None
    worst: list[dict[str, Any]] = field(default_factory=list)
    fatal: bool = False
    detail: dict[str, Any] = field(default_factory=dict)
    r_drift: float | None = None  # đo "gần đỏ" cho EWMA (§13.3.3); None ⇒ dùng r

    @property
    def drift_r(self) -> float:
        return self.r if self.r_drift is None else self.r_drift

    @property
    def code(self) -> str:
        return INV_CODES.get(self.inv, "E-VAL-000")

    @property
    def ok(self) -> bool:
        return self.r <= 1.0

    def as_dict(self) -> dict[str, Any]:
        return {
            "inv": self.inv, "code": self.code, "ok": self.ok, "r": self.r, "residual_abs": self.residual,
            "tolerance": self.tol, "scale": self.scale, "offender": self.offender, "fatal": self.fatal,
            "worst": self.worst, "detail": self.detail,
        }


def _cap(r: float) -> float:
    if r != r or r == math.inf:
        return R_CAP
    return min(float(r), R_CAP)


def norm_residual(residual: float, scale: float, tol: float) -> float:
    """r = |residual| / (tol · max(1, scale)) (§13.1). Không hữu hạn ⇒ R_CAP."""
    if not (math.isfinite(residual) and math.isfinite(scale)):
        return R_CAP
    if tol <= 0:
        return 0.0 if residual == 0 else R_CAP
    return _cap(abs(residual) / (tol * max(1.0, abs(scale))))


def _seq(x: Any) -> list[float]:
    if x is None:
        return []
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return [float(x)]
    return [float(v) for v in x]


def _from_items(
    inv: str,
    items: Sequence[tuple[Any, float, float]],
    tol: float,
    offender: str | None,
    *,
    fatal: bool = False,
    detail: dict[str, Any] | None = None,
) -> InvResult:
    """items = (khóa, |phần dư|, thang). Quy kết xấu nhất tất định: r giảm dần, rồi thứ tự xuất hiện."""
    scored = [(norm_residual(res, scale, tol), idx, key, res, scale) for idx, (key, res, scale) in enumerate(items)]
    scored.sort(key=lambda t: (-t[0], t[1]))
    worst = [
        {"key": key, "r": r, "residual_abs": res if math.isfinite(res) else None, "scale": scale}
        for r, _, key, res, scale in scored[:K_WORST]
        if r > 0.0
    ]
    top = scored[0] if scored else (0.0, 0, None, 0.0, 1.0)
    return InvResult(
        inv=inv, r=top[0], residual=top[3] if math.isfinite(top[3]) else R_CAP, tol=tol, scale=top[4],
        offender=offender if top[0] > 1.0 or fatal else offender, worst=worst, fatal=fatal and top[0] > 1.0,
        detail=detail or {},
    )


def _ratio_result(
    inv: str, ratios: Sequence[tuple[Any, float]], limit: float, offender: str | None, detail: dict[str, Any] | None = None
) -> InvResult:
    scored = sorted(
        ((_cap(v / limit if limit > 0 else R_CAP), i, k, v) for i, (k, v) in enumerate(ratios)),
        key=lambda t: (-t[0], t[1]),
    )
    top = scored[0] if scored else (0.0, 0, None, 0.0)
    worst = [{"key": k, "r": r, "value": v if math.isfinite(v) else None} for r, _, k, v in scored[:K_WORST] if r > 0]
    return InvResult(inv=inv, r=top[0], residual=top[3] if math.isfinite(top[3]) else R_CAP, tol=limit, scale=1.0,
                     offender=offender, worst=worst, detail=detail or {})


def _logic_result(inv: str, violations: Sequence[dict[str, Any]], offender: str | None, fatal: bool = False,
                  detail: dict[str, Any] | None = None) -> InvResult:
    n = len(violations)
    return InvResult(inv=inv, r=0.0 if n == 0 else R_CAP, residual=float(n), tol=0.0, scale=1.0, offender=offender,
                     worst=list(violations[:K_WORST]), fatal=fatal and n > 0, detail=detail or {})


# --------------------------------------------------------------------------- INV-01…14


def inv01_conservation(
    n_before: Sequence[float], n_after: Sequence[float], *, boundary_before: Sequence[float] = (),
    boundary_after: Sequence[float] = (), micro_before: float = 0.0, micro_after: float = 0.0,
    f_in: float = 0.0, f_out: float = 0.0, island_power_pu: Sequence[float] | None = None,
    tol: GateTolerances = DEFAULT_TOL,
) -> InvResult:
    """INV-01: [Σn' + ΣB' + Σ PCE'] − [Σn + ΣB + Σ PCE] − (F_in − F_out) = 0; T2: |Σ_{k∈đảo} P_k| = 0 (p.u.)."""
    before = math.fsum(_seq(n_before)) + math.fsum(_seq(boundary_before)) + micro_before
    after = math.fsum(_seq(n_after)) + math.fsum(_seq(boundary_after)) + micro_after
    residual = (after - before) - (f_in - f_out)
    scale = max(1.0, abs(before), abs(after))
    items: list[tuple[Any, float, float]] = [("vehicles", abs(residual) if math.isfinite(residual) else math.nan, scale)]
    for i, p in enumerate(_seq(island_power_pu) if island_power_pu is not None else []):
        items.append((f"island[{i}]", abs(p), 1.0))
    return _from_items("INV-01", items, tol.tol_cons, "MOD-TRF",
                       detail={"signed_residual": residual, "before": before, "after": after})


def inv02_cfl(vf: Any, w: Any, length: Any, dt: float, tol: GateTolerances = DEFAULT_TOL) -> InvResult:
    """INV-02: max_i{λ_i, ω_i} ≤ CFL_max, λ = v_f·Δt/L, ω = w·Δt/L (vf, w, L cùng đơn vị m, m/s, s)."""
    vfs, ws, ls = _seq(vf), _seq(w), _seq(length)
    n = max(len(vfs), len(ws), len(ls))
    if n == 0 or not all(len(a) in (1, n) for a in (vfs, ws, ls)) or any(x <= 0 for x in ls) or dt <= 0:
        raise ValueError("inv02_cfl: vf, w, length phải cùng chiều (hoặc vô hướng), L>0, dt>0.")
    pick = lambda a, i: a[0] if len(a) == 1 else a[i]  # noqa: E731
    ratios = []
    for i in range(n):
        lam = pick(vfs, i) * dt / pick(ls, i)
        om = pick(ws, i) * dt / pick(ls, i)
        ratios.append((("cell", i), max(lam, om)))
    res = _ratio_result("INV-02", ratios, tol.cfl_max * (1.0 + 1e-12), "MOD-TRF")
    obs = max(v for _, v in ratios)
    res.detail = {"cfl_max_observed": obs, "cfl_margin": tol.cfl_max - obs, "dt_s": dt, "design_limit": tol.cfl_design}
    span = tol.cfl_max - tol.cfl_design
    # CFL ≤ thiết kế (0.9) là vận hành bình thường: chỉ phần vượt biên thiết kế mới tính là "gần đỏ" cho EWMA
    res.r_drift = _cap(max(0.0, (obs - tol.cfl_design) / span)) if span > 0 else res.r
    return res


def richardson_error(q_h: float, q_h2: float, p: int = 1) -> float:
    """§2.5: E ≈ |q_h − q_{h/2}| / (|q_{h/2}| (2^p − 1)); p = 1 (CTM, tách Lie)."""
    if q_h2 == 0:
        raise ValueError("richardson_error: q_{h/2} = 0 (dùng sai số tuyệt đối thay thế, §4.7).")
    return abs(q_h - q_h2) / (abs(q_h2) * (2 ** p - 1))


def inv03_error_bound(
    errors: Mapping[str, float | None], modes: Mapping[str, str] | None = None, tol: GateTolerances = DEFAULT_TOL,
    mandatory_online: Sequence[str] = ("TRF",),
) -> InvResult:
    """INV-03: E_c ≤ ε_c và Σ E_c ≤ ε_tot. `modes[c]` ∈ {'offline','richardson','proxy','none'}.

    Chỉ cho phép tuyên bố "E < ε_tot" khi KHÔNG có thành phần nào chỉ có proxy (§13.3.2, REQ-N-23):
    HYD/POP chỉ có ước lượng ngoại tuyến nên `none/proxy` ở đó chỉ phát cảnh báo, không đỏ.
    """
    modes = dict(modes or {})
    ratios: list[tuple[Any, float]] = []
    warnings: list[str] = []
    total = 0.0
    known = 0
    for comp, eps in tol.eps_components.items():
        e = errors.get(comp)
        mode = modes.get(comp, "none" if e is None else "proxy")
        if e is None or not math.isfinite(e):
            if comp in mandatory_online:
                ratios.append((comp, R_CAP))
            else:
                warnings.append(f"{comp}: không có ước lượng (error_mode={mode})")
            continue
        total += abs(e)
        known += 1
        r_c = abs(e) / eps
        if mode == "proxy" and comp not in mandatory_online:
            warnings.append(f"{comp}: chỉ proxy — không phải cận")
            r_c = min(r_c, 1.0) if r_c <= 1.0 else r_c  # proxy xấu đi vẫn cảnh báo
        ratios.append((comp, r_c))
    ratios.append(("total", total / tol.eps_total))
    res = _ratio_result("INV-03", ratios, 1.0, "MOD-VAL")
    estimated = [c for c in tol.eps_components if modes.get(c) in ("offline", "richardson") and errors.get(c) is not None]
    res.detail = {
        "sum_E": total, "claim_E_below_total": bool(res.ok and len(estimated) == len(tol.eps_components)),
        "warnings": warnings, "rss_total": math.sqrt(math.fsum(abs(errors.get(c) or 0.0) ** 2 for c in tol.eps_components)),
        "note": "Proxy ≠ cận; chỉ 'offline/richardson' cho phép tuyên bố E < ε_tot.",
    }
    return res


def inv04_causality(
    processed_keys: Sequence[tuple], *, clock_s: float = 0.0, emitted_times: Sequence[float] = (),
    reads: Sequence[tuple[str, str, str]] = (), feedback: Sequence[tuple[str, str, int]] = (),
    t_prev: float | None = None, t_next: float | None = None, dtau: float | None = None,
    offender: str = "MOD-SCN",
) -> InvResult:
    """INV-04: (i) khóa (sim_time, priority, seq) tăng; (ii) không sự kiện quá khứ; (iii) đọc staged chỉ từ module
    ở vị trí nhỏ hơn; (iv) phản hồi ngược trễ đúng 1 bước; (v) t_{k+1} = t_k + Δτ."""
    v: list[dict[str, Any]] = []
    for i in range(1, len(processed_keys)):
        if tuple(processed_keys[i]) <= tuple(processed_keys[i - 1]):
            v.append({"rule": "i", "index": i, "prev": list(processed_keys[i - 1]), "key": list(processed_keys[i])})
    for i, t in enumerate(emitted_times):
        if t < clock_s:
            v.append({"rule": "ii", "index": i, "sim_time": t, "clock": clock_s})
    rank = {m: i for i, m in enumerate(UPDATE_ORDER)}
    for reader, source, kind in reads:
        if kind == "staged" and rank.get(source.removeprefix("MOD-"), -1) >= rank.get(reader.removeprefix("MOD-"), 10**6):
            v.append({"rule": "iii", "reader": reader, "source": source})
    for consumer, source, lag in feedback:
        if lag != 1:
            v.append({"rule": "iv", "consumer": consumer, "source": source, "lag_steps": lag})
    if t_prev is not None and t_next is not None and dtau is not None and abs(t_next - (t_prev + dtau)) > 1e-9:
        v.append({"rule": "v", "t_prev": t_prev, "t_next": t_next, "dtau": dtau})
    return _logic_result("INV-04", v, offender)


class WallBudget:
    """Chức năng thuần cho INV-05 (không đọc đồng hồ tường: caller truyền số đo, giữ INV-13)."""


def inv05_budget(
    wall_times_s: Sequence[float], *, rss_bytes: float | None = None, disk_ok: bool = True,
    tol: GateTolerances = DEFAULT_TOL,
) -> InvResult:
    """INV-05: med_5(t_wall) ≤ t_budget; max t_wall ≤ κ·t_budget; RSS ≤ M_max; đĩa còn hạn mức."""
    w = _seq(wall_times_s)
    if not w:
        raise ValueError("inv05_budget cần ít nhất một số đo thời gian tường.")
    window = w[-tol.n_med:]
    med = statistics.median(window)
    ratios = [("median", med / tol.t_budget_s), ("spike", max(w[-tol.n_med:]) / (tol.kappa_spike * tol.t_budget_s))]
    if rss_bytes is not None:
        ratios.append(("rss", rss_bytes / tol.rss_max_bytes))
    if not disk_ok:
        ratios.append(("disk", R_CAP))
    res = _ratio_result("INV-05", ratios, 1.0, "MOD-VAL")
    res.detail = {"median_s": med, "budget_s": tol.t_budget_s, "max_s": max(window),
                  "stop_clean": bool((rss_bytes is not None and rss_bytes > tol.rss_max_bytes) or not disk_ok)}
    return res


DEGRADE_ACTIONS = {
    0: "bình thường",
    1: "giảm nhịp ghi trường (300→600 s) và tắt đầu ra tùy chọn",
    2: "giảm vùng vi mô (micro_vehicle_cap); nâng ngưỡng gốc bẩn δ_c của ASG",
    3: "tạm dừng (paused) chờ người dùng quyết định; không tự đổi mô hình",
    4: "dừng sạch, giữ checkpoint (E-SIM-007)",
}


class DegradeLadder:
    """§13.3.5 thang degrade (INV-05). Mỗi bậc đổi kết quả ⇒ `degraded=True` dính (sticky) vào manifest."""

    def __init__(self, tol: GateTolerances = DEFAULT_TOL, patience: int = 10):
        self.tol, self.patience = tol, patience
        self.level, self.steps_at_level, self.degraded = 0, 0, False
        self._hist: list[float] = []

    def update(self, wall_s: float, rss_bytes: float | None = None, disk_ok: bool = True) -> dict[str, Any]:
        self._hist.append(float(wall_s))
        self._hist = self._hist[-self.tol.n_med:]
        med = statistics.median(self._hist)
        over = med > self.tol.t_budget_s or wall_s > self.tol.kappa_spike * self.tol.t_budget_s
        if (rss_bytes is not None and rss_bytes > self.tol.rss_max_bytes) or not disk_ok:
            self.level, self.steps_at_level = 4, 0
        elif self.level == 0:
            if over:
                self.level, self.steps_at_level = 1, 0
        elif self.level in (1, 2):
            if over:
                self.steps_at_level += 1
                if self.steps_at_level >= self.patience:
                    self.level, self.steps_at_level = self.level + 1, 0
            else:
                self.steps_at_level = 0
        self.degraded = self.degraded or self.level > 0
        return {"level": self.level, "action": DEGRADE_ACTIONS[self.level], "degraded": self.degraded,
                "median_s": med, "budget_s": self.tol.t_budget_s,
                "code": "E-SIM-007" if self.level == 4 else ("E-VAL-005" if self.level else None)}


def assert_comparable(manifest_a: Mapping[str, Any], manifest_b: Mapping[str, Any]) -> None:
    """§13.3.5: run `degraded` KHÔNG ĐƯỢC làm đối chứng với run không suy giảm (§12.7)."""
    if bool(manifest_a.get("degraded")) != bool(manifest_b.get("degraded")):
        raise ValueError("Run degraded không so sánh được với run không degraded (INV-05, §13.3.5).")


def inv06_density(n: Sequence[float], capacity: Sequence[float], boundary: Sequence[float] = (),
                  tol: GateTolerances = DEFAULT_TOL) -> InvResult:
    """INV-06: 0 ≤ n_i ≤ N_i = ρ_j,i·L_i; B_o ≥ 0 (không giới hạn trên)."""
    ns, caps = _seq(n), _seq(capacity)
    if len(ns) != len(caps):
        raise ValueError("inv06_density: n và capacity phải cùng chiều.")
    items: list[tuple[Any, float, float]] = []
    for i, (x, cap) in enumerate(zip(ns, caps)):
        viol = math.nan if not math.isfinite(x) else max(0.0, -x, x - cap)
        items.append((("cell", i), viol, cap))
    for o, b in enumerate(_seq(boundary)):
        items.append((("origin", o), math.nan if not math.isfinite(b) else max(0.0, -b), 1.0))
    return _from_items("INV-06", items, tol.eps_rho, "MOD-TRF")


def inv07_flux(
    y: Sequence[float], sending: Sequence[float], receiving: Sequence[float], *,
    q_dt: Sequence[float] | None = None, node_inflow_caps: Sequence[tuple[Sequence[int], float]] = (),
    tol: GateTolerances = DEFAULT_TOL,
) -> InvResult:
    """INV-07: 0 ≤ y_{i→j} ≤ min{S_i, R_j}; S_i ≤ Q_i·Δt; Σ_i y_{i→j} ≤ R_j tại nút (chỉ số theo `y`)."""
    ys, ss, rs = _seq(y), _seq(sending), _seq(receiving)
    if not (len(ys) == len(ss) == len(rs)):
        raise ValueError("inv07_flux: y, sending, receiving phải cùng chiều.")
    qs = _seq(q_dt) if q_dt is not None else None
    items: list[tuple[Any, float, float]] = []
    for i, (yy, s, r_) in enumerate(zip(ys, ss, rs)):
        scale = qs[i] if qs is not None else max(s, r_, 1.0)
        if not all(math.isfinite(v) for v in (yy, s)) or math.isnan(r_):
            items.append((("link", i), math.nan, scale))
            continue
        viol = max(0.0, -yy, yy - min(s, r_))
        if qs is not None:
            viol = max(viol, s - qs[i])
        items.append((("link", i), viol, scale))
    for g, (idx, cap) in enumerate(node_inflow_caps):
        tot = math.fsum(ys[i] for i in idx)
        items.append((("node", g), max(0.0, tot - cap), max(cap, 1.0)))
    return _from_items("INV-07", items, tol.eps_y, "MOD-TRF")


def inv08_water_volume(
    v_before: Sequence[float], v_after: Sequence[float], *, net_rain_m3: float = 0.0, outflow_m3: float = 0.0,
    pump_m3: float = 0.0, tol: GateTolerances = DEFAULT_TOL,
) -> InvResult:
    """INV-08: |ΣV' − ΣV − (Σ P_net·A − Φ_out − Φ_pump)| ≤ tol (m³; bơm và biên tính là dòng RA)."""
    b, a = math.fsum(_seq(v_before)), math.fsum(_seq(v_after))
    residual = (a - b) - (net_rain_m3 - outflow_m3 - pump_m3)
    scale = max(1.0, abs(b), abs(a), abs(net_rain_m3))
    return _from_items("INV-08", [("basin", abs(residual) if math.isfinite(residual) else math.nan, scale)],
                       tol.tol_cons, "MOD-HYD", detail={"signed_residual_m3": residual})


def inv09_finite_nonneg(
    fields: Mapping[str, Any], *, signed_fields: Sequence[str] = (), soc: tuple[Sequence[float], float, float] | None = None,
    tol_neg: float | None = None, tol: GateTolerances = DEFAULT_TOL,
) -> InvResult:
    """INV-09: mọi mảng hữu hạn (0 dung sai); đại lượng vật lý không âm (dung sai tol_neg theo thang trường;
    tol_neg=0 ⇒ chứng minh không âm theo cấu trúc: mọi giá trị âm đều đỏ); SoC ∈ [SoC_min, SoC_max]. KHÔNG clip."""
    tn = tol.tol_neg if tol_neg is None else tol_neg
    items: list[tuple[Any, float, float]] = []
    nonfinite = 0
    for name in sorted(fields):
        vals = _seq(fields[name])
        scale = max([1.0] + [abs(x) for x in vals if math.isfinite(x)])
        for i, x in enumerate(vals):
            if not math.isfinite(x):
                nonfinite += 1
                items.append(((name, i), math.nan, scale))
            elif name not in signed_fields and x < 0:
                items.append(((name, i), -x, scale))
    if soc is not None:
        vals, lo, hi = _seq(soc[0]), soc[1], soc[2]
        for i, x in enumerate(vals):
            items.append((("soc", i), math.nan if not math.isfinite(x) else max(0.0, lo - x, x - hi), max(1.0, hi)))
    res = _from_items("INV-09", items, max(tn, 0.0), None)
    if tn == 0.0 and any(it[1] > 0 for it in items):
        res.r = max(res.r, R_CAP if any(it[1] > 0 or it[1] != it[1] for it in items) else 0.0)
    res.detail = {"nonfinite_count": nonfinite, "note": "Cấm clip để che vi phạm (§13.5 F2)."}
    # quy kết: chủ ghi của trường đầu tiên vi phạm (caller đặt `offender` nếu biết)
    return res


# Bảng đơn vị tối giản cho INV-10: (chiều [L, M, T, N], hệ số quy đổi về SI). N = số đếm (PCU, xe, hành khách).
_UNITS: dict[str, tuple[tuple[int, int, int, int], float]] = {
    "1": ((0, 0, 0, 0), 1.0), "-": ((0, 0, 0, 0), 1.0), "p.u.": ((0, 0, 0, 0), 1.0), "%": ((0, 0, 0, 0), 0.01),
    "m": ((1, 0, 0, 0), 1.0), "km": ((1, 0, 0, 0), 1e3), "mm": ((1, 0, 0, 0), 1e-3),
    "s": ((0, 0, 1, 0), 1.0), "min": ((0, 0, 1, 0), 60.0), "h": ((0, 0, 1, 0), 3600.0),
    "m/s": ((1, 0, -1, 0), 1.0), "km/h": ((1, 0, -1, 0), 1 / 3.6), "mm/h": ((1, 0, -1, 0), 1e-3 / 3600),
    "m/s2": ((1, 0, -2, 0), 1.0),
    "m2": ((2, 0, 0, 0), 1.0), "ha": ((2, 0, 0, 0), 1e4), "km2": ((2, 0, 0, 0), 1e6),
    "m3": ((3, 0, 0, 0), 1.0), "m3/s": ((3, 0, -1, 0), 1.0), "m3/h": ((3, 0, -1, 0), 1 / 3600),
    "PCU": ((0, 0, 0, 1), 1.0), "veh": ((0, 0, 0, 1), 1.0), "pax": ((0, 0, 0, 1), 1.0),
    "PCU/s": ((0, 0, -1, 1), 1.0), "PCU/h": ((0, 0, -1, 1), 1 / 3600),
    "PCU/m": ((-1, 0, 0, 1), 1.0), "PCU/km": ((-1, 0, 0, 1), 1e-3), "PCU/km/lane": ((-1, 0, 0, 1), 1e-3),
    "kg": ((0, 1, 0, 0), 1.0), "kg/m3": ((-3, 1, 0, 0), 1.0), "ug/m3": ((-3, 1, 0, 0), 1e-9),
    "W": ((2, 1, -3, 0), 1.0), "kW": ((2, 1, -3, 0), 1e3), "MW": ((2, 1, -3, 0), 1e6),
    "J": ((2, 1, -2, 0), 1.0), "kWh": ((2, 1, -2, 0), 3.6e6), "Pa": ((-1, 1, -2, 0), 1.0),
}


def compare_units(a: str, b: str) -> dict[str, Any]:
    """So hai nhãn đơn vị: identical | convertible (kèm hệ số) | incompatible | unknown."""
    if a == b:
        return {"relation": "identical", "factor": 1.0}
    ua, ub = _UNITS.get(a), _UNITS.get(b)
    if ua is None or ub is None:
        return {"relation": "unknown", "factor": None}
    if ua[0] != ub[0]:
        return {"relation": "incompatible", "factor": None}
    f = ua[1] / ub[1]
    return {"relation": "convertible", "factor": f, "ratio_max_min": max(f, 1 / f)}


def inv10_units(labels: Mapping[str, str | None], dictionary: Mapping[str, str]) -> InvResult:
    """INV-10: nhãn của mỗi trường phải BẰNG nhãn trong từ điển; lõi không quy đổi ngầm (chỉ adapter được quy đổi).
    Vi phạm ⇒ fatal (E-SIM-010: dừng run, lỗi hợp đồng — rollback không sửa được)."""
    v: list[dict[str, Any]] = []
    for name in sorted(labels):
        lab = labels[name]
        want = dictionary.get(name)
        if want is None:
            v.append({"field": name, "reason": "không có trong từ điển [08]"})
        elif not lab:
            v.append({"field": name, "reason": "thiếu nhãn đơn vị", "expected": want})
        elif lab != want:
            v.append({"field": name, "label": lab, "expected": want, **compare_units(lab, want)})
    return _logic_result("INV-10", v, "MOD-ING", fatal=True)


def inv11_passengers(queued: Sequence[float], onboard: Sequence[float], exited: float, entered: float,
                     tol: GateTolerances = DEFAULT_TOL) -> InvResult:
    """INV-11: Σ_k Q_k + Σ_n B_n + E = A (sân ga + trên tàu + đã ra = đã vào)."""
    lhs = math.fsum(_seq(queued)) + math.fsum(_seq(onboard)) + exited
    return _from_items("INV-11", [("line", abs(lhs - entered), max(1.0, abs(entered)))], tol.tol_cons, "MOD-MTR",
                       detail={"lhs": lhs, "entered": entered})


def inv12_assignment(
    path_flows: Mapping[Any, Sequence[float]], demands: Mapping[Any, float], *,
    arcs: Sequence[tuple[Any, Any]] | None = None, x_by_origin: Mapping[Any, Sequence[float]] | None = None,
    origin_totals: Mapping[Any, float] | None = None, dest_demands: Mapping[Any, Mapping[Any, float]] | None = None,
    tol: GateTolerances = DEFAULT_TOL,
) -> InvResult:
    """INV-12: (a) Σ_p h_p = d_w; (b) Σ_{δ+} x^o − Σ_{δ−} x^o = D_o·1[v=o] − d^o_v; (c) h_p ≥ 0."""
    items: list[tuple[Any, float, float]] = []
    for w in sorted(demands, key=str):
        hs = _seq(path_flows.get(w, ()))
        items.append((("od", w), abs(math.fsum(hs) - demands[w]), max(1.0, demands[w])))
        for p, h in enumerate(hs):
            if h < 0:
                items.append((("h_nonneg", w, p), -h, max(1.0, demands[w])))
    if arcs is not None and x_by_origin is not None:
        nodes = sorted({u for u, _ in arcs} | {v for _, v in arcs}, key=str)
        for o in sorted(x_by_origin, key=str):
            xs = _seq(x_by_origin[o])
            d_o = (origin_totals or {}).get(o, 0.0)
            dd = (dest_demands or {}).get(o, {})
            for node in nodes:
                out_f = math.fsum(x for x, (u, _) in zip(xs, arcs) if u == node)
                in_f = math.fsum(x for x, (_, v) in zip(xs, arcs) if v == node)
                rhs = (d_o if node == o else 0.0) - dd.get(node, 0.0)
                items.append((("node", o, node), abs(out_f - in_f - rhs), max(1.0, d_o)))
    return _from_items("INV-12", items, tol.tol_cons, "MOD-ASG")


def chain_hashes(states: Sequence[Any], genesis: str = "") -> list[str]:
    """INV-13: h_k = H(h_{k−1} ‖ state_k) (SHA-256, JSON chuẩn hóa, không NaN). Không đọc đồng hồ tường."""
    h = hashlib.sha256(genesis.encode("utf-8")).hexdigest()
    out: list[str] = []
    for s in states:
        blob = json.dumps(s, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        h = hashlib.sha256((h + "|" + blob).encode("utf-8")).hexdigest()
        out.append(h)
    return out


def inv13_determinism(chain_a: Sequence[str], chain_b: Sequence[str]) -> InvResult:
    """INV-13: cùng (code, dataset, seed) ⇒ cùng chuỗi băm; báo bước phân kỳ đầu tiên."""
    v: list[dict[str, Any]] = []
    if len(chain_a) != len(chain_b):
        v.append({"reason": "độ dài khác nhau", "a": len(chain_a), "b": len(chain_b)})
    for k, (a, b) in enumerate(zip(chain_a, chain_b)):
        if a != b:
            v.append({"first_divergent_step": k})
            break
    return _logic_result("INV-13", v, "MOD-VAL", detail={"note": "run đánh dấu không tái lập"})


def inv14_single_writer(writes: Mapping[str, Sequence[str]], owners: Mapping[str, str]) -> InvResult:
    """INV-14: mỗi trường có đúng một chủ ghi và bằng owner(f) trong sổ sở hữu; fatal (E-SIM-010)."""
    v: list[dict[str, Any]] = []
    for f in sorted(set(writes) | set(owners)):
        w = sorted(set(writes.get(f, ())))
        own = owners.get(f)
        if own is None:
            v.append({"field": f, "reason": "trường không có trong sổ sở hữu", "writers": w})
        elif w and (w != [own]):
            v.append({"field": f, "owner": own, "writers": w})
    return _logic_result("INV-14", v, "MOD-VAL", fatal=True)


# --------------------------------------------------------------------------- cổng bước


@dataclass
class GateDecision:
    step: int
    accepted: bool
    fatal: bool
    r: dict[str, float]
    max_r: float
    dominant_inv: str | None
    offender: str | None
    reports: list[dict[str, Any]]
    ewma: float
    drift: bool


def _rank(offender: str | None) -> int:
    name = (offender or "").removeprefix("MOD-")
    return UPDATE_ORDER.index(name) if name in UPDATE_ORDER else len(UPDATE_ORDER)


class StepGate:
    """ACCEPT ⇔ mọi r_i ≤ 1 ∧ không fatal (§13.1). Giữ EWMA(max r) để phát hiện trôi (§13.3.3)."""

    def __init__(self, tol: GateTolerances = DEFAULT_TOL, contract_version: str = CONTRACT_VERSION):
        self.tol, self.contract_version = tol, contract_version
        self.ewma = 0.0
        self.steps_since_reset = 0
        self.max_r_by_inv: dict[str, float] = {}
        self.lead_offender: str | None = None

    def reset_window(self) -> None:
        self.ewma, self.steps_since_reset = 0.0, 0

    def evaluate(self, step: int, results: Sequence[InvResult], rollback_level: str = "none",
                 extra_drift: float = 0.0, extra_offender: str | None = None) -> GateDecision:
        r_vec: dict[str, float] = {}
        for res in results:
            r_vec[res.inv] = max(r_vec.get(res.inv, 0.0), res.r)
        reds = [x for x in results if not x.ok]
        fatal = any(x.fatal for x in reds)
        # offender: phần dư lớn nhất; hòa ⇒ vị trí nhỏ nhất trong thứ tự cập nhật (§13.3.4)
        reds_sorted = sorted(reds, key=lambda x: (-x.r, _rank(x.offender), x.inv))
        dominant = reds_sorted[0] if reds_sorted else None
        rho = max(r_vec.values(), default=0.0)
        rho_drift = max([x.drift_r for x in results] + [extra_drift], default=0.0)
        for res in results:
            self.max_r_by_inv[res.inv] = max(self.max_r_by_inv.get(res.inv, 0.0), res.r)
        accepted = not reds
        drift = False
        if accepted:
            self.ewma = self.tol.ewma_lambda * rho_drift + (1.0 - self.tol.ewma_lambda) * self.ewma
            self.steps_since_reset += 1
            drift = self.ewma > self.tol.drift_threshold and self.steps_since_reset >= self.tol.drift_window
            top = max(results, key=lambda x: (x.drift_r, -_rank(x.offender)), default=None)
            self.lead_offender = top.offender if top is not None else None
            if extra_drift > (top.drift_r if top is not None else 0.0) and extra_offender:
                self.lead_offender = extra_offender
        reports = [
            {"event": "EVT-VAL-01", "inv": x.inv, "code": x.code, "step": step, "offender": x.offender,
             "fields": x.worst, "residual_abs": x.residual, "residual_norm": x.r, "tolerance": x.tol,
             "rollback_level": rollback_level, "fatal": x.fatal, "contract_version": self.contract_version}
            for x in reds_sorted
        ]
        return GateDecision(step, accepted, fatal, r_vec, rho, dominant.inv if dominant else None,
                            dominant.offender if dominant else None, reports, self.ewma, drift)


# --------------------------------------------------------------------------- thang rollback


def ctm_substep_plan(dtau_s: float, dx_m: float, vf_max_mps: float, dt_cap_s: float = 5.0,
                     cfl_design: float = 0.9) -> dict[str, float]:
    """§2.6: Δt_c = min(5, 0.9·Δx/v_f,max); m = ⌈Δτ/Δt_c⌉; Δt' = Δτ/m (chia hết Δτ)."""
    if min(dtau_s, dx_m, vf_max_mps, dt_cap_s) <= 0:
        raise ValueError("ctm_substep_plan: mọi đầu vào phải dương.")
    dt_c = min(dt_cap_s, cfl_design * dx_m / vf_max_mps)
    m = math.ceil(dtau_s / dt_c - 1e-12)
    dt_p = dtau_s / m
    return {"dt_c_s": dt_c, "m": m, "dt_prime_s": dt_p, "cfl": vf_max_mps * dt_p / dx_m}


def r1_substep_sequence(dtau_s: float, m: int, max_r1: int = 3) -> list[dict[str, float]]:
    """Chuỗi bước con theo R1 (mỗi lần nhân đôi m): 5 → 2.5 → 1.25 → 0.625 s khi Δτ=60, m=12."""
    return [{"r1": j, "m": m * 2 ** j, "dt_prime_s": dtau_s / (m * 2 ** j)} for j in range(max_r1 + 1)]


# Offender → cách tinh chỉnh R1 (§13.3.4). None = lỗi logic, không tinh chỉnh được.
_R1_KEY = {"MOD-TRF": "TRF", "MOD-TRFM": "TRF", "MOD-HYD": "HYD", "MOD-ASG": "ASG", "MOD-MTR": "MTR"}
_R1_CAP = {"HYD": 16}  # m_h ≤ 16 (§7.4)


@dataclass
class Refinement:
    """Hệ số tinh chỉnh bước con theo module: nền (R2, dính) × bước (R1, chỉ cho lần thử lại)."""

    base: dict[str, int] = field(default_factory=dict)
    step: dict[str, int] = field(default_factory=dict)

    def mult(self, key: str) -> int:
        return self.base.get(key, 1) * self.step.get(key, 1)

    def as_dict(self) -> dict[str, int]:
        return {k: self.mult(k) for k in set(self.base) | set(self.step)}


class StepRejected(Exception):
    """Module chủ tự kiểm (lớp D) thất bại trong bước con — chuyển thành bất biến đỏ cho cổng."""

    def __init__(self, inv: str, offender: str, message: str, result: InvResult | None = None):
        super().__init__(message)
        self.inv, self.offender, self.message, self.result = inv, offender, message, result

    def to_result(self) -> InvResult:
        """Nếu caller đo được phần dư thật (ví dụ CFL) thì dùng nó; nếu không, r = R_CAP và `residual_known=False`."""
        if self.result is not None:
            self.result.detail = {**self.result.detail, "module_self_check": self.message}
            return self.result
        return InvResult(inv=self.inv, r=R_CAP, residual=R_CAP, tol=0.0, scale=1.0, offender=self.offender,
                         worst=[{"key": "module_self_check", "message": self.message, "residual_known": False}],
                         fatal=self.inv in FATAL_INVS)


def run_gated(
    step_fn: Callable[[Any, int, Mapping[str, int]], Any],
    evaluate_fn: Callable[[Any, Any, int, Mapping[str, int]], Sequence[InvResult]],
    state0: Any,
    n_steps: int,
    *,
    tol: GateTolerances = DEFAULT_TOL,
    checkpoint_every: int = 10,
    max_r1: int = 3,
    copy_state: Callable[[Any], Any] = copy.deepcopy,
    max_events: int = 200,
    on_commit: Callable[[int, Any], None] | None = None,
    r1_window_limit: int = 3,
) -> dict[str, Any]:
    """Vòng đồng bộ với cổng (§2.2 bước 3–4): staging → VAL → commit | R1 | R2 | thất bại.

    `step_fn(state, k, refine)` trả trạng thái STAGED (không sửa `state`); có thể ném `StepRejected`.
    `evaluate_fn(prev, staged, k, refine)` trả danh sách `InvResult` (quét độc lập của MOD-VAL).
    R1: nhân đôi hệ số bước con của offender (≤ max_r1 lần), thử lại CÙNG bước. R2: khôi phục checkpoint (mỗi
    `checkpoint_every` bước), nhân đôi hệ số nền của module dẫn đầu ϱ, chạy lại; tối đa 1 lần/cửa sổ. Hết R1/R2 mà
    vẫn vi phạm ⇒ `failed` (E-SIM-003; E-SIM-004 nếu INV-02 còn đỏ ở bước con nhỏ nhất).
    """
    gate = StepGate(tol)
    ref = Refinement()
    state = copy_state(state0)
    k = 0
    ck_step, ck_state = 0, copy_state(state)
    events: list[dict[str, Any]] = []
    counts = {"R1": 0, "R2": 0}
    r2_in_window: dict[int, int] = {}
    pending_r2 = False
    r1_log: list[tuple[int, str]] = []  # (bước, offender): proxy "số lần R1 trong cửa sổ" (§13.3.2, U)
    drift_flags = 0
    status, error = "completed", None
    truncated = False

    def emit(ev: dict[str, Any]) -> None:
        nonlocal truncated
        if len(events) < max_events:
            events.append(ev)
        else:
            truncated = True

    def do_r2(reason: str) -> bool:
        nonlocal state, k, pending_r2
        w = k // max(1, checkpoint_every)
        if r2_in_window.get(w, 0) >= 1:
            return False
        r2_in_window[w] = 1
        counts["R2"] += 1
        key = _R1_KEY.get(gate.lead_offender or "MOD-TRF", "TRF")
        ref.base[key] = min(ref.base.get(key, 1) * 2, _R1_CAP.get(key, 10**6))
        emit({"event": "EVT-RUN-08", "level": "R2", "reason": reason, "restored_step": ck_step, "from_step": k,
              "refine": ref.as_dict(), "contract_version": CONTRACT_VERSION})
        state, k = copy_state(ck_state), ck_step
        r1_log.clear()  # R2 xử lý toàn cục các R1 của cửa sổ: cửa sổ mới bắt đầu sạch (§13.3.3)
        gate.reset_window()
        pending_r2 = False
        return True

    while k < n_steps:
        if pending_r2 and do_r2("drift"):
            continue
        ref.step = {}
        r1_used = 0
        while True:
            level = "none" if r1_used == 0 else f"R1#{r1_used}"
            try:
                staged = step_fn(state, k, ref.as_dict())
                results = list(evaluate_fn(state, staged, k, ref.as_dict()))
            except StepRejected as exc:
                staged, results = None, [exc.to_result()]
            win = [o for (s_, o) in r1_log if s_ > k - tol.drift_window]
            lead = max(set(win), key=lambda o: (win.count(o), -_rank(o))) if win else None
            dec = gate.evaluate(k, results, rollback_level=level, extra_drift=len(win) / max(1, r1_window_limit),
                                extra_offender=lead)
            if dec.accepted:
                break
            for rep in dec.reports:
                emit(rep)
            if dec.fatal:
                status, error = "failed", "E-SIM-010"
                break
            key = _R1_KEY.get(dec.offender or "")
            if key is not None and r1_used < max_r1 and ref.mult(key) < _R1_CAP.get(key, 10**6):
                r1_used += 1
                counts["R1"] += 1
                r1_log.append((k, dec.offender or ""))
                ref.step[key] = ref.step.get(key, 1) * 2
                emit({"event": "EVT-RUN-08", "level": "R1", "step": k, "offender": dec.offender, "attempt": r1_used,
                      "refine": ref.as_dict(), "contract_version": CONTRACT_VERSION})
                continue
            # R1 hết (hoặc lỗi logic không tinh chỉnh được) ⇒ R2 một lần/cửa sổ, rồi thất bại
            if do_r2(f"R1 exhausted ({dec.dominant_inv})"):
                break
            status = "failed"
            error = "E-SIM-004" if dec.dominant_inv == "INV-02" else "E-SIM-003"
            break
        if status == "failed":
            break
        if staged is None or not dec.accepted:  # vừa R2 khôi phục: chạy lại từ checkpoint
            continue
        state = staged
        k += 1
        if on_commit is not None:
            on_commit(k, state)
        if dec.drift:
            drift_flags += 1
            pending_r2 = True
        if k % max(1, checkpoint_every) == 0:
            ck_step, ck_state = k, copy_state(state)

    manifest = {
        "contract_version": CONTRACT_VERSION, "rollbacks": dict(counts), "drift_flags": drift_flags,
        "clean_run": status == "completed" and counts["R1"] == 0 and counts["R2"] == 0,
        "max_residual_by_inv": {k_: v for k_, v in sorted(gate.max_r_by_inv.items())},
        "error_mode": "proxy",  # §13.3.2: không tuyên bố E < 5 % chỉ từ proxy
    }
    return {"status": status, "error_code": error, "steps_committed": k, "state": state, "manifest": manifest,
            "events": events, "events_truncated": truncated, "ewma": gate.ewma,
            "note": "Run có rollback KHÔNG được trình bày như run sạch (§13.6)."}


# --------------------------------------------------------------------------- §2.1 chuẩn trạng thái


def weighted_state_norm(delta: Sequence[float], sigma: Sequence[float], weights: Sequence[float] | None = None) -> float:
    """‖S_{t+1} − S_t‖_W = sqrt(Σ w_i (ΔS_i/σ_i)²) (§2.1); σ_i là biên độ dao động điển hình của thành phần i."""
    d, s = _seq(delta), _seq(sigma)
    w = _seq(weights) if weights is not None else [1.0] * len(d)
    if not (len(d) == len(s) == len(w)) or any(x <= 0 for x in s) or any(x < 0 for x in w):
        raise ValueError("weighted_state_norm: độ dài phải khớp, σ>0, w≥0.")
    return math.sqrt(math.fsum(wi * (di / si) ** 2 for di, si, wi in zip(d, s, w)))


def convergence_report(norm_history: Sequence[float], eps: float, j_final: float, j_baseline: float) -> dict[str, Any]:
    """§2.1/REQ-N-23: luôn báo song song (a) đã ổn định chưa và (b) J(S*) so với baseline — ổn định ≠ tốt."""
    settled = bool(norm_history) and all(x < eps for x in list(norm_history)[-3:])
    ratio = j_final / j_baseline if j_baseline else None
    return {"settled": settled, "last_norm": norm_history[-1] if norm_history else None, "eps": eps,
            "J": j_final, "J_baseline": j_baseline, "J_ratio": ratio,
            "better_than_baseline": (j_final < j_baseline) if j_baseline else None,
            "note": "Ổn định (settled) không có nghĩa là tốt: xem J_ratio (§2.1)."}
