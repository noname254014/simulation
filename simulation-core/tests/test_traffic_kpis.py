"""DOC-02 §3.9: derived traffic quantities -- doc numbers (VSP) and hand-computable identities (labels C/T)."""

from __future__ import annotations

import math

import pytest

import lwr
import traffic_kpis as kp


# ------------------------------------------------------------------------------------------------ VSP (doc, C)
@pytest.mark.parametrize(
    "v,a,grade,expected",
    [(10.0, 0.5, 0.0, 7.122), (10.0, 0.0, 0.0, 1.622), (10.0, -1.0, 0.0, -9.378), (20.0, 0.0, 0.02, 8.980)],
)
def test_vsp_examples_of_the_document(v: float, a: float, grade: float, expected: float) -> None:
    assert kp.vsp(v, a, grade) == pytest.approx(expected, abs=5e-4)


def test_vsp_rejects_non_finite_input() -> None:
    for bad in (float("nan"), float("inf")):
        with pytest.raises(ValueError):
            kp.vsp(10.0, bad)
    with pytest.raises(ValueError):
        kp.vsp(-1.0, 0.0)


# --------------------------------------------------------------------------------------- cell speed / density
VF, W, RJ = 20.0, 5.0, 0.12
RC = W * RJ / (VF + W)  # triangular FD critical density


def test_cell_speed_free_congested_and_floor() -> None:
    assert kp.cell_speed(0.01, RC, VF, W, RJ) == VF
    assert kp.cell_speed(RC, RC, VF, W, RJ) == VF  # boundary belongs to free flow
    assert kp.cell_speed(0.06, RC, VF, W, RJ) == pytest.approx(5.0)  # w (rho_j - rho)/rho = 5 * 0.06/0.06
    assert kp.cell_speed(RJ, RC, VF, W, RJ) == kp.V_MIN_MPS  # jam: floor v_min, no division by zero
    assert kp.cell_speed(0.119999, RC, VF, W, RJ, v_min=1.0) == 1.0


def test_cell_speed_matches_flow_over_density_on_the_fundamental_diagram() -> None:
    fd = lwr.triangular_fd(VF, VF * RC * 3600.0, RJ * 1000.0)  # same triangle (qmax in PCU/h, rho_j in PCU/km)
    for rho in (0.03, 0.05, 0.08, 0.11):
        assert kp.cell_speed(rho, RC, VF, W, RJ, v_min=1e-9) == pytest.approx(lwr.flux(fd, rho) / rho, rel=1e-9)  # floor off


def test_cell_speed_fail_closed() -> None:
    with pytest.raises(ValueError):
        kp.cell_speed(0.2, RC, VF, W, RJ)  # above jam density
    with pytest.raises(ValueError):
        kp.cell_speed(float("nan"), RC, VF, W, RJ)
    with pytest.raises(ValueError):
        kp.cell_speed(0.05, RJ, VF, W, RJ)  # rho_crit must be below rho_jam


def test_density_and_edge_travel_time() -> None:
    assert kp.cell_density(6.0, 2, 100.0) == pytest.approx(0.03)
    assert kp.edge_travel_time([100.0, 100.0], [20.0, 5.0]) == pytest.approx(25.0)
    with pytest.raises(ValueError):
        kp.edge_travel_time([100.0], [0.0])


# ------------------------------------------------------------------------------------ queue and spillback
def test_queue_length_counts_the_contiguous_run_from_the_edge_end() -> None:
    rc = [RC] * 5
    L = [100.0] * 5
    assert kp.queue_length([0.01, 0.01, 0.05, 0.06, 0.07], rc, L) == 300.0
    # a free cell between two congested ones breaks the run: only the downstream block counts
    assert kp.queue_length([0.05, 0.01, 0.05, 0.06, 0.07], rc, L) == 300.0
    assert kp.queue_length([0.05, 0.05, 0.05, 0.05, 0.01], rc, L) == 0.0  # congestion not at the end
    assert kp.queue_length([0.05] * 5, rc, L) == 500.0


def test_spillback_threshold_is_095_of_the_edge_length() -> None:
    assert not kp.spillback(474.9, 500.0)
    assert kp.spillback(475.0, 500.0)
    assert kp.spillback(500.0, 500.0)
    with pytest.raises(ValueError):
        kp.spillback(1.0, 500.0, theta=1.5)


# --------------------------------------------------------------------------------------- TTS/TTD/delay/speed
def _steady(rho: float, n_cells: int = 4, steps: int = 6, dt: float = 5.0, lanes: float = 1.0, L: float = 100.0):
    v = kp.cell_speed(rho, RC, VF, W, RJ)
    q = rho * v
    n = [[rho * lanes * L] * n_cells for _ in range(steps)]
    y = [[q * lanes * dt] * n_cells for _ in range(steps)]
    return n, y, [L] * n_cells, [VF] * n_cells, v, dt


def test_free_flow_has_zero_delay_and_free_speed() -> None:
    n, y, L, vf, v, dt = _steady(0.01)
    t = kp.tts(n, dt)["tts_cells_pcu_s"]
    d = kp.ttd(y, L)
    assert kp.cell_delay(t, y, L, vf) == pytest.approx(0.0, abs=1e-9)
    assert kp.mean_network_speed(d, t) == pytest.approx(VF)


def test_congested_steady_state_matches_hand_values() -> None:
    n, y, L, vf, v, dt = _steady(0.06, n_cells=1, steps=1)
    t = kp.tts(n, dt)["tts_cells_pcu_s"]
    assert t == pytest.approx(30.0)  # 6 PCU * 5 s
    assert kp.ttd(y, L) == pytest.approx(150.0)  # 1.5 PCU * 100 m
    assert kp.cell_delay(t, y, L, vf) == pytest.approx(22.5)  # 30 - 1.5*100/20
    assert kp.mean_network_speed(150.0, 30.0) == pytest.approx(v)  # = 5 m/s


def test_tts_unit_conversion_and_origin_wait_is_separate() -> None:
    out = kp.tts([[10.0, 20.0]], 5.0, origin_wait_pcu_s=7.0, mean_pce=1.5)
    assert out["tts_cells_pcu_s"] == 150.0 and out["origin_wait_pcu_s"] == 7.0
    assert out["tts_cells_veh_h"] == pytest.approx(150.0 / (3600.0 * 1.5))


def test_kpis_on_a_real_godunov_queue_discharge_run() -> None:
    """Production CTM output: a jammed block discharges downstream; the derived quantities must be mutually consistent."""
    fd = lwr.triangular_fd(VF, VF * RC * 3600.0, RJ * 1000.0)
    dx, dt, steps = 100.0, 4.0, 40
    rho = [0.01, 0.01, 0.10, 0.10, 0.10, 0.01]
    L = [dx] * 6
    n_hist, y_hist, v_last = [], [], []
    for _ in range(steps):
        gl, gr = rho[0], 0.01
        ext = [gl, *rho, gr]
        y_hist.append([lwr.godunov_flux(fd, ext[i + 1], ext[i + 2]) * dt for i in range(6)])  # PCU crossing cell i -> i+1
        n_hist.append([r * dx for r in rho])
        rho = lwr.godunov_step(fd, rho, dx, dt, gl, gr)
        v_last.append(kp.cell_speed(rho[2], RC, VF, W, RJ))
    t = kp.tts(n_hist, dt)["tts_cells_pcu_s"]
    d = kp.ttd(y_hist, L)
    delay = kp.cell_delay(t, y_hist, L, [VF] * 6)
    v_net = kp.mean_network_speed(d, t)
    assert delay > 0.0  # a jam produces delay
    assert W <= v_net < VF  # distance-weighted speed lies between the jam wave speed and free speed
    assert min(v_last) >= kp.V_MIN_MPS and max(v_last) <= VF
    # the congested block is a queue at the end of a 6-cell edge only while it sits in the last cells
    assert kp.queue_length([0.10] * 3 + [0.01] * 3, [RC] * 6, L) == 0.0


def test_shape_errors_are_rejected() -> None:
    with pytest.raises(ValueError):
        kp.ttd([[1.0, 2.0, 3.0]], [100.0, 100.0])
    with pytest.raises(ValueError):
        kp.cell_delay(1.0, [[1.0]], [100.0, 100.0], [20.0])
    with pytest.raises(ValueError):
        kp.tts([[-1.0]], 1.0)
    with pytest.raises(ValueError):
        kp.mean_network_speed(1.0, 0.0)


# ----------------------------------------------------------------------------------- experienced travel time
def test_experienced_time_follows_the_vehicle_through_changing_edge_times() -> None:
    # windows of 60 s: edge a is 50 s in window 0 and 90 s in window 1; edge b is 30 s in window 1, 10 s in window 2
    series = {"a": [50.0, 90.0, 90.0], "b": [20.0, 30.0, 10.0]}
    # leave at t = 30: tau_a(30) = 50 (window 0) -> arrive 80 (window 1) -> tau_b(80) = 30 -> arrive 110
    out = kp.experienced_time(series, ["a", "b"], 30.0, 60.0)
    assert out["time_s"] == pytest.approx(80.0)
    assert out["arrival_times_s"] == [30.0, 80.0, 110.0] and out["windows"] == [0, 1]
    # instantaneous (not experienced) time would be tau_a(30)+tau_b(30) = 70 s -- the difference is the point of the definition
    assert out["time_s"] != 50.0 + 20.0
    # leaving later enters a later window
    late = kp.experienced_time(series, ["a", "b"], 60.0, 60.0)
    assert late["time_s"] == pytest.approx(90.0 + 10.0)  # arrive 150 -> window 2 -> 10 s
    with pytest.raises(ValueError):
        kp.experienced_time(series, ["a", "b"], 170.0, 60.0)  # beyond the series: no silent extrapolation
    with pytest.raises(ValueError):
        kp.experienced_time(series, ["a"], -1.0, 60.0)


def test_tti_and_signal_delay_flag() -> None:
    assert kp.tti([100.0, 300.0], [600.0, 400.0], [300.0, 400.0]) == pytest.approx((100 * 600 + 300 * 400) / (100 * 300 + 300 * 400))
    assert kp.tti([5.0], [100.0], [100.0]) == 1.0
    assert kp.signal_delay_addition(12.0, 0.8) == 12.0
    assert kp.signal_delay_addition(12.0, 1.0) == 0.0  # the CTM queue already holds that delay
    with pytest.raises(ValueError):
        kp.tti([0.0], [1.0], [1.0])


# ---------------------------------------------------------------------------------------------- emissions
def test_macro_emissions_hand_value_and_label() -> None:
    table = [(8.0, 300.0), (16.0, 150.0), (40.0, 180.0)]  # test-only placeholder table (g/km by speed group)
    assert kp.speed_group_ef(table, 5.0) == 300.0 and kp.speed_group_ef(table, 16.0) == 150.0
    assert kp.speed_group_ef(table, 99.0) == 180.0  # above the last bound uses the last group
    classes = [{"share": 0.7, "ef": table}, {"share": 0.3, "ef": lambda v: 90.0}]
    out = kp.macro_emissions(classes, 12.0, 500.0, 30.0, 1.5)
    # veh = 30/1.5 = 20; km = 0.5: 0.7*150 + 0.3*90 = 132 g/km -> 132 * 0.5 * 20 = 1320 g
    assert out["grams"] == pytest.approx(1320.0) and out["label"] == "proxy"
    with pytest.raises(ValueError):
        kp.macro_emissions([{"share": 0.5, "ef": table}], 12.0, 500.0, 30.0, 1.5)  # shares must sum to 1
    with pytest.raises(ValueError):
        kp.speed_group_ef([(10.0, 1.0), (5.0, 1.0)], 3.0)
    with pytest.raises(ValueError):
        kp.speed_group_ef([], 3.0)


def test_speed_below_a_jam_gives_higher_emissions_in_a_u_shaped_table() -> None:
    table = [(5.0, 400.0), (15.0, 200.0), (40.0, 170.0)]
    slow = kp.macro_emissions([{"share": 1.0, "ef": table}], 3.0, 1000.0, 10.0, 1.0)["grams"]
    mid = kp.macro_emissions([{"share": 1.0, "ef": table}], 12.0, 1000.0, 10.0, 1.0)["grams"]
    assert slow > mid and math.isfinite(slow)
