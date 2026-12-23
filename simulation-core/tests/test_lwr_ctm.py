"""DOC-02 §3.2-§3.3 and §12.2.2: FD, Rankine-Hugoniot, Riemann, CTM golden case, CFL table, convergence of Godunov."""

from __future__ import annotations

import math
import random

import pytest

import lwr
import montecarlo as mc
import simulator

# --------------------------------------------------------------------------- helpers
FD_CALC = lwr.triangular_fd(13.9, 2000.0, 180.0)  # calc3b / calc10: rho_c = 39.97 PCU/km, w = 3.967 m/s
FD_DEFAULT = lwr.triangular_fd(13.9, 1800.0, 150.0)  # §3.2 default: rho_c = 35.97, w = 4.385


def _production_cells(fd, dt_s, dx_m, n):
    cell = {
        "count": 0.0, "lanes": 1, "critical_density": fd["rho_c"], "jam_density": fd["rho_j"],
        "capacity_per_step": fd["qmax"] * dt_s, "storage": fd["rho_j"] * dx_m, "lambda": fd["vf"] * dt_s / dx_m,
        "omega": fd["w"] * dt_s / dx_m, "capacity_factor": 1.0, "speed_factor": 1.0, "free_speed": fd["vf"],
        "backward_wave_speed": fd["w"],
    }
    return [dict(cell) for _ in range(n)]


# =========================================================================== §3.2 fundamental diagrams
def test_triangular_fd_default_values():
    fd = FD_DEFAULT
    assert fd["rho_c"] * 1000.0 == pytest.approx(35.97, abs=0.005)
    assert fd["w"] == pytest.approx(4.385, abs=5e-4)
    assert fd["w"] * 3.6 == pytest.approx(15.79, abs=0.005)
    assert fd["w_over_vf"] == pytest.approx(0.3155, abs=5e-5)


def test_triangular_fd_calc_parameters():
    assert FD_CALC["rho_c"] * 1000.0 == pytest.approx(39.97, abs=0.005)
    assert FD_CALC["w"] == pytest.approx(3.967, abs=5e-4)


def test_greenshields_examples():
    g = lwr.greenshields_fd(50.0 / 3.6, 144.0)
    assert g["qmax"] * 3600.0 == pytest.approx(1800.0, rel=1e-6) and g["rho_c"] * 1000.0 == pytest.approx(72.0)
    g2 = lwr.greenshields_fd(50.0 / 3.6, 180.0)
    assert g2["qmax"] * 3600.0 == pytest.approx(2250.0, rel=1e-6)  # TST-MMS-02: v_f rho_j / 4
    # Q' in [-vf, vf], zero at rho_c; Q is maximal at rho_c
    assert lwr.characteristic_speed(g2, 0.0) == pytest.approx(g2["vf"])
    assert lwr.characteristic_speed(g2, g2["rho_j"]) == pytest.approx(-g2["vf"])
    assert lwr.characteristic_speed(g2, g2["rho_c"]) == pytest.approx(0.0, abs=1e-12)
    assert lwr.flux(g2, g2["rho_c"]) == pytest.approx(g2["qmax"], rel=1e-12)


def test_fd_consistency_errors():
    with pytest.raises(ValueError, match="E-DAT-004"):
        lwr.triangular_fd(8.0, 1800.0, 100.0)  # rho_c = 62.5 > rho_j/2 -> w > vf
    with pytest.raises(ValueError, match="E-DAT-004"):
        lwr.triangular_fd(13.9, 1800.0, 150.0, w_mps=5.0)  # stored w inconsistent
    lwr.triangular_fd(13.9, 1800.0, 150.0, w_mps=FD_DEFAULT["w"])  # consistent to atol
    with pytest.raises(ValueError, match="E-DAT-004"):
        lwr.triangular_fd(45.0, 1800.0, 150.0, strict_domain=True)  # vf > 40 m/s
    with pytest.raises(ValueError):
        lwr.triangular_fd(13.9, -1.0, 150.0)
    with pytest.raises(ValueError):
        lwr.greenshields_fd(0.0, 150.0)


def test_flux_shape_demand_supply_godunov():
    fd = FD_DEFAULT
    assert lwr.flux(fd, 0.0) == 0.0 and lwr.flux(fd, fd["rho_j"]) == pytest.approx(0.0, abs=1e-15)
    assert lwr.flux(fd, fd["rho_c"]) == pytest.approx(fd["qmax"], rel=1e-12)
    assert lwr.demand(fd, 0.5 * fd["rho_c"]) == lwr.flux(fd, 0.5 * fd["rho_c"])
    assert lwr.demand(fd, 1.5 * fd["rho_c"]) == fd["qmax"]
    assert lwr.supply(fd, 0.5 * fd["rho_c"]) == fd["qmax"]
    assert lwr.supply(fd, 2.0 * fd["rho_c"]) == lwr.flux(fd, 2.0 * fd["rho_c"])
    # free -> free carries the upstream flow; a queue discharges at capacity; a full cell blocks entry
    assert lwr.godunov_flux(fd, 0.02, 0.01) == pytest.approx(lwr.flux(fd, 0.02))
    assert lwr.godunov_flux(fd, 0.12, 0.01) == pytest.approx(fd["qmax"])
    assert lwr.godunov_flux(fd, 0.02, fd["rho_j"]) == pytest.approx(0.0, abs=1e-15)
    for a, b in ((0.01, 0.12), (0.12, 0.05), (0.05, 0.05), (0.14, 0.14)):
        assert 0.0 <= lwr.godunov_flux(fd, a, b) <= fd["qmax"] + 1e-15  # INV-07 by construction
    with pytest.raises(ValueError):
        lwr.flux(fd, -0.1)
    with pytest.raises(ValueError):
        lwr.flux(fd, fd["rho_j"] * 1.1)


# =========================================================================== Riemann problems, Rankine-Hugoniot
def test_rankine_hugoniot_shock_30_to_140():
    s = lwr.shock_speed(FD_CALC, 0.030, 0.140)
    assert s == pytest.approx(-2.3482, abs=5e-5)  # §3.2/§12.2.2 shock case
    assert lwr.is_entropy_shock(0.030, 0.140) and not lwr.is_entropy_shock(0.140, 0.030)
    with pytest.raises(ValueError):
        lwr.shock_speed(FD_CALC, 0.03, 0.03)


def test_riemann_wave_table():
    fd = FD_CALC
    (w1,) = lwr.riemann_waves(fd, 0.030, 0.010)  # free -> free
    assert w1["type"] == "contact" and w1["speed"] == pytest.approx(fd["vf"])
    (w2,) = lwr.riemann_waves(fd, 0.100, 0.140)  # congested -> congested
    assert w2["type"] == "contact" and w2["speed"] == pytest.approx(-fd["w"])
    (w3,) = lwr.riemann_waves(fd, 0.030, 0.140)  # free -> congested
    assert w3["type"] == "shock" and w3["speed"] == pytest.approx(-2.3482, abs=5e-5)
    fan = lwr.riemann_waves(fd, 0.140, 0.030)  # congested -> free: queue discharge
    assert [w["type"] for w in fan] == ["contact", "contact"]
    assert fan[0]["speed"] == pytest.approx(-fd["w"]) and fan[1]["speed"] == pytest.approx(fd["vf"])
    assert fan[0]["right"] == fan[1]["left"] == fd["rho_c"]  # in between the flow equals qmax
    assert lwr.flux(fd, fan[0]["right"]) == pytest.approx(fd["qmax"])
    assert lwr.riemann_waves(fd, 0.05, 0.05) == []


def test_riemann_density_selector():
    fd = FD_CALC
    assert lwr.riemann_density(fd, 0.140, 0.030, -10.0) == 0.140
    assert lwr.riemann_density(fd, 0.140, 0.030, 0.0) == pytest.approx(fd["rho_c"])
    assert lwr.riemann_density(fd, 0.140, 0.030, 20.0) == 0.030
    assert lwr.riemann_density(fd, 0.030, 0.140, -3.0) == 0.030  # upstream of the shock (it moves at -2.3482)
    assert lwr.riemann_density(fd, 0.030, 0.140, -2.0) == 0.140  # downstream side = the queue


def test_bottleneck_queue_example():
    ex = lwr.queue_tail_example(FD_DEFAULT, 1600.0, 1200.0, 600.0)
    assert ex["rho_arrival_pcu_km"] == pytest.approx(31.97, abs=0.005)
    assert ex["rho_queue_pcu_km"] == pytest.approx(73.98, abs=0.005)
    assert ex["shock_speed_mps"] == pytest.approx(-2.645, abs=5e-4)
    assert ex["shock_speed_kmh"] == pytest.approx(-9.52, abs=0.005)
    assert ex["tail_displacement_m"] == pytest.approx(1587.0, abs=0.5)
    # the discharge wave runs backwards at -w and matches the chord slope rho_q -> rho_c
    assert ex["discharge_wave_speed_mps"] == pytest.approx(-4.385, abs=5e-4)
    assert ex["discharge_wave_speed_mps"] == pytest.approx(-FD_DEFAULT["w"], rel=1e-12)
    with pytest.raises(ValueError):
        lwr.queue_tail_example(FD_DEFAULT, 1000.0, 1200.0, 600.0)  # no bottleneck
    with pytest.raises(ValueError):
        lwr.queue_tail_example(lwr.greenshields_fd(13.9, 150.0), 1600.0, 1200.0, 600.0)


@pytest.mark.parametrize("rl, rr", [(0.030, 0.140), (0.140, 0.030), (0.030, 0.010), (0.100, 0.140), (0.0, 0.17)])
def test_riemann_cell_averages_conserve_mass_and_are_bounded(rl, rr):
    fd = FD_CALC
    edges = [i * 10.0 for i in range(401)]  # [0, 4000]
    x0, t = 2000.0, 60.0
    avg = lwr.riemann_cell_averages(fd, rl, rr, edges, t, x0)
    mass = sum(a * 10.0 for a in avg)
    # waves have not reached the ends; mass change = -(flux_right - flux_left) t = (Q(rl) - Q(rr)) t
    assert mass == pytest.approx(rl * 2000.0 + rr * 2000.0 + (lwr.flux(fd, rl) - lwr.flux(fd, rr)) * t, rel=1e-12)
    assert min(avg) >= min(rl, rr) - 1e-15 and max(avg) <= max(rl, rr) + 1e-15


def test_greenshields_rarefaction_fan_is_exact():
    g = lwr.greenshields_fd(13.9, 180.0)
    rl, rr = 0.150, 0.020
    waves = lwr.riemann_waves(g, rl, rr)
    assert len(waves) == 1 and waves[0]["type"] == "fan"
    assert waves[0]["speed_left"] < waves[0]["speed_right"]
    for xi in (waves[0]["speed_left"] + 1e-9, -3.0, 0.0, 5.0, waves[0]["speed_right"] - 1e-9):
        rho = lwr.riemann_density(g, rl, rr, xi)
        assert lwr.characteristic_speed(g, rho) == pytest.approx(xi, abs=1e-6)  # Q'(rho(xi)) = xi
    # cell averages from the closed-form fan integral equal a brute-force quadrature
    edges = [i * 25.0 for i in range(161)]
    x0, t = 2000.0, 50.0
    exact = lwr.riemann_cell_averages(g, rl, rr, edges, t, x0)
    for i in (0, 40, 70, 80, 90, 100, 159):
        n = 4000
        quad = sum(lwr.riemann_density(g, rl, rr, ((edges[i] + (k + 0.5) / n * 25.0) - x0) / t) for k in range(n)) / n
        assert exact[i] == pytest.approx(quad, abs=1e-6)
    shock = lwr.riemann_waves(g, 0.020, 0.150)
    assert shock[0]["type"] == "shock" and shock[0]["speed"] == pytest.approx(
        (lwr.flux(g, 0.150) - lwr.flux(g, 0.020)) / 0.130)


# =========================================================================== §3.3.4 golden mini-case (TST-UNIT-03)
def _golden_run(extra_steps=0):
    vf, qmax, rho_j, dt, length = 13.9, 1800.0, 150.0, 5.0, 100.0
    fd = lwr.triangular_fd(vf, qmax, rho_j)
    cells = _production_cells(fd, dt, length, 4)
    demand = [qmax * dt / 3600.0] * 30 + [0.0] * (30 + extra_steps)
    exit_cap = [1000.0 * dt / 3600.0] * 40 + [qmax * dt / 3600.0] * (20 + extra_steps)
    return simulator._simulate_ctm(cells, demand, exit_cap, dt, length, buffer_origin_demand=True), cells


def test_golden_four_cell_parameters():
    _, cells = _golden_run()
    c = cells[0]
    assert c["capacity_per_step"] == pytest.approx(2.5) and c["storage"] == pytest.approx(15.0)
    assert c["lambda"] == pytest.approx(0.6950, abs=5e-5) and c["omega"] == pytest.approx(0.21924, abs=5e-6)


_GOLDEN = {  # step -> (n1..n4, B, cumulative demand, cumulative outflow)
    10: ((3.5971, 3.6331, 4.1475, 6.1886), 0.0, 25.0, 7.4337),
    20: ((5.1460, 6.4341, 7.6995, 8.4566), 0.9411, 50.0, 21.3226),
    30: ((7.5066, 8.1868, 8.5345, 8.6475), 6.9131, 75.0, 35.2115),
    40: ((0.4290, 8.1571, 8.6499, 8.6636), 0.0, 75.0, 49.1004),
    60: ((0.0, 0.0, 0.0, 0.0), 0.0, 75.0, 75.0),
}


@pytest.mark.parametrize("step", sorted(_GOLDEN))
def test_golden_four_cell_table(step):
    run, _ = _golden_run()
    counts, queue, total_in, total_out = _GOLDEN[step]
    state = run["states"][step - 1]
    assert state["counts"] == pytest.approx(counts, abs=6e-5)  # the table prints 4 decimals
    assert state["origin_queue"] == pytest.approx(queue, abs=6e-5)
    assert state["cumulative_demand"] == pytest.approx(total_in, abs=1e-9)
    assert state["total_outflow"] == pytest.approx(total_out, abs=6e-5)
    # conservation residual: sum in - sum out - sum n - B, <= 7e-14 in the document
    residual = state["cumulative_demand"] - state["total_outflow"] - sum(state["counts"]) - state["origin_queue"]
    assert abs(residual) <= 1e-12


def test_golden_four_cell_derived_quantities():
    run, _ = _golden_run()
    assert run["total_system_time_pcu_seconds"] == pytest.approx(5453.46, abs=0.005)  # TTS_cell
    assert run["total_origin_queue_time_pcu_seconds"] == pytest.approx(259.71, abs=0.005)
    ttd = run["total_distance_pcu_m"]
    assert ttd == pytest.approx(30000.0, abs=0.01)  # 75 PCU x 400 m (a 4e-5 PCU tail is still in the cells at 300 s)
    mean_speed_kmh = ttd / run["total_system_time_pcu_seconds"] * 3.6
    assert mean_speed_kmh == pytest.approx(19.80, abs=0.005)
    delay_in_cells = run["total_system_time_pcu_seconds"] - ttd / 13.9
    assert delay_in_cells == pytest.approx(3295.19, abs=0.01)
    long_run, _ = _golden_run(extra_steps=100)  # once drained the distance is exactly 75 x 400 m
    assert long_run["total_distance_pcu_m"] == pytest.approx(30000.0, abs=1e-9)
    # saturated density = rho_j - 1000/(3600 w) = 86.65 PCU/km, i.e. ~8.66 PCU per 100 m cell
    fd = lwr.triangular_fd(13.9, 1800.0, 150.0)
    assert (fd["rho_j"] - (1000.0 / 3600.0) / fd["w"]) * 1000.0 == pytest.approx(86.65, abs=0.005)
    assert run["states"][39]["counts"][3] == pytest.approx(8.6636, abs=6e-5)


def test_golden_case_invariants_reported_by_production_code():
    run, _ = _golden_run()
    inv = run["invariants"]
    assert inv["all_passed"] and inv["inv_02_max_cfl"] == pytest.approx(0.695, abs=5e-4)
    assert inv["inv_01_max_relative_mass_error"] < 1e-12
    assert inv["inv_06_max_storage_excess_pcu"] <= 1e-12 and inv["inv_09_min_cell_count_pcu"] >= -1e-12


# =========================================================================== production CTM == standalone Godunov
def test_production_ctm_matches_standalone_godunov():
    fd, dt, dx, n = FD_CALC, 5.0, 100.0, 40
    rng = random.Random(11)
    rho0 = [0.0] * 5 + [rng.uniform(0.0, 0.17) for _ in range(30)] + [0.0] * 5
    run = simulator._simulate_ctm(
        _production_cells(fd, dt, dx, n), [0.0] * 60, [1e9] * 60, dt, dx, initial_counts=[r * dx for r in rho0]
    )
    ref = lwr.godunov_run(fd, rho0, dx, dt, 60, ghost_left=0.0, ghost_right=0.0)
    assert [c / dx for c in run["counts"]] == pytest.approx(ref["rho"], abs=1e-12)
    assert ref["rho_min"] >= -1e-15 and ref["rho_max"] <= fd["rho_j"] * (1 + 1e-12)


def test_structure_preservation_proposition():
    # (a) n+ >= (1 - lambda) n >= 0, (b) n+ <= (1 - omega) n + omega N <= N, (c) mass only changes at the boundary
    fd, dx = FD_CALC, 100.0
    rng = random.Random(5)
    for dt in (3.0, 5.0, 7.0):
        lam, om = fd["vf"] * dt / dx, fd["w"] * dt / dx
        rho = [rng.uniform(0.0, fd["rho_j"]) for _ in range(60)]
        for _ in range(40):
            new = lwr.godunov_step(fd, rho, dx, dt, 0.0, 0.0)
            assert all(n >= (1 - lam) * o - 1e-15 for n, o in zip(new, rho))
            assert all(n <= (1 - om) * o + om * fd["rho_j"] + 1e-15 for n, o in zip(new, rho))
            assert all(-1e-15 <= n <= fd["rho_j"] + 1e-15 for n in new)  # INV-06
            rho = new
    # closed ends: an empty ghost upstream (nothing enters) and a jammed ghost downstream (nothing leaves)
    closed = lwr.godunov_run(fd, [0.02] * 10 + [0.12] * 10, dx, 5.0, 200, ghost_left=0.0, ghost_right=fd["rho_j"])
    assert closed["mass_pcu"] == pytest.approx((0.02 * 10 + 0.12 * 10) * dx, rel=1e-12)


# =========================================================================== §3.3.5 CFL violation table (calc3b)
def _platoon_run(dt_s):
    rho0 = [0.030] * 10 + [0.0] * 90
    steps = round(300.0 / dt_s)
    return lwr.godunov_run(FD_CALC, rho0, 100.0, dt_s, steps, ghost_left=0.0, ghost_right=0.0, enforce_cfl=False)


def test_cfl_table_stable_rows():
    r5, r7 = _platoon_run(5.0), _platoon_run(7.0)
    assert r5["cfl"] == pytest.approx(0.695, abs=5e-4) and r7["cfl"] == pytest.approx(0.973, abs=5e-4)
    assert r5["rho_min"] == 0.0 and r5["rho_max"] * 1000.0 == pytest.approx(30.0, abs=1e-9)  # initial max kept
    assert max(r5["rho"]) * 1000.0 == pytest.approx(25.17, abs=0.005)  # final peak after numerical diffusion
    assert max(r7["rho"]) * 1000.0 == pytest.approx(30.00, abs=0.005)
    assert min(r7["rho"]) >= 0.0
    for r in (r5, r7):
        assert r["mass_pcu"] == pytest.approx(30.0, abs=1e-9)


def test_cfl_table_unstable_rows_and_the_lesson():
    r8 = _platoon_run(8.0)
    assert r8["cfl"] == pytest.approx(1.112, abs=5e-4)
    assert min(r8["rho"]) * 1000.0 == pytest.approx(-1664.5, abs=0.05)
    assert max(r8["rho"]) * 1000.0 == pytest.approx(211.7, abs=0.05)
    r10 = _platoon_run(10.0)
    assert r10["cfl"] == pytest.approx(1.390, abs=5e-4)
    assert min(r10["rho"]) * 1000.0 == pytest.approx(-5.84e5, rel=5e-3)
    assert max(r10["rho"]) * 1000.0 == pytest.approx(1.64e5, rel=5e-3)
    # the lesson: the total mass is still exactly right although the solution is garbage -> INV-01 alone is not enough
    for r in (r8, r10):
        assert r["mass_pcu"] == pytest.approx(30.0, abs=1e-6)
        assert r["rho_min"] < 0.0 and r["rho_max"] > FD_CALC["rho_j"]  # INV-06 catches it


def test_cfl_gate_blocks_unstable_runs():
    with pytest.raises(RuntimeError, match="E-SIM-004"):
        lwr.godunov_run(FD_CALC, [0.03] * 5, 100.0, 8.0, 3)
    with pytest.raises(RuntimeError):
        lwr.godunov_run(FD_CALC, [0.03] * 5, 100.0, 10.0, 3)
    assert lwr.cfl_number(FD_CALC, 8.0, 100.0) == pytest.approx(1.1120, abs=5e-5)
    assert lwr.cfl_number(FD_DEFAULT, 5.0, 100.0) == pytest.approx(0.695, abs=5e-4)
    # production CTM raises as well when CFL > 1
    cells = _production_cells(FD_CALC, 8.0, 100.0, 4)
    with pytest.raises(RuntimeError, match="CFL"):
        simulator._simulate_ctm(cells, [0.0] * 3, [1.0] * 3, 8.0, 100.0)


# =========================================================================== §3.3.1 sub-steps
def test_substep_selection_examples():
    a = lwr.ctm_substeps(60.0, [100.0], [20.0])
    assert a["dt_star_s"] == pytest.approx(4.5) and a["n_sub"] == 14 and a["dt_c_s"] == pytest.approx(4.2857, abs=5e-5)
    assert 13.9 * a["dt_c_s"] / 100.0 == pytest.approx(0.596, abs=5e-4)  # CFL of vf = 13.9
    b = lwr.ctm_substeps(37.0, [100.0], [20.0])
    assert b["n_sub"] == 9 and b["dt_c_s"] == pytest.approx(4.111, abs=5e-4)
    c = lwr.ctm_substeps(60.0, [150.0], [13.9])
    assert c["dt_star_s"] == 5.0 and c["n_sub"] == 12 and c["dt_c_s"] == 5.0
    assert 13.9 * c["dt_c_s"] / 150.0 == pytest.approx(0.463, abs=5e-4)
    d = lwr.ctm_substeps(60.0, [100.0], [20.0], rollbacks=3)  # R1 x 8
    assert d["n_sub"] == 112 and d["dt_c_s"] == pytest.approx(0.5357, abs=5e-5)
    # sub-steps divide h exactly and respect CFL <= 0.9 by construction
    for h in (60.0, 37.0, 15.0, 1.0):
        s = lwr.ctm_substeps(h, [100.0, 80.0], [20.0, 13.9])
        assert s["n_sub"] * s["dt_c_s"] == pytest.approx(h, rel=1e-14)
        assert 20.0 * s["dt_c_s"] / 100.0 <= 0.9 + 1e-12 and 13.9 * s["dt_c_s"] / 80.0 <= 0.9 + 1e-12


def test_substep_validation():
    with pytest.raises(ValueError):
        lwr.ctm_substeps(0.0, [100.0], [20.0])
    with pytest.raises(ValueError):
        lwr.ctm_substeps(60.0, [100.0], [20.0], rollbacks=4)
    with pytest.raises(ValueError):
        lwr.ctm_substeps(60.0, [100.0, 50.0], [20.0])
    with pytest.raises(ValueError):
        lwr.ctm_substeps(60.0, [0.0], [20.0])


# =========================================================================== §12.2.2 convergence of Godunov (TST-CONV-01)
_H = [100.0, 50.0, 25.0, 12.5, 6.25]


def _riemann_l1(rl, rr, t_end, dx, *, length=4000.0, x0=2000.0, cfl=0.9):
    n = int(round(length / dx))
    edges = [i * dx for i in range(n + 1)]
    rho0 = lwr.riemann_cell_averages(FD_CALC, rl, rr, edges, 1e-12, x0)
    n_steps = math.ceil(t_end / (cfl * dx / max(FD_CALC["vf"], FD_CALC["w"])))
    run = lwr.godunov_run(FD_CALC, rho0, dx, t_end / n_steps, n_steps)
    exact = lwr.riemann_cell_averages(FD_CALC, rl, rr, edges, t_end, x0)
    return math.fsum(abs(a - b) for a, b in zip(run["rho"], exact)) * dx


def _study(rl, rr, t_end):
    errors = [_riemann_l1(rl, rr, t_end, dx) for dx in _H]
    return errors, mc.observed_orders(errors), mc.p_fit(_H, errors)


def test_shock_aligned_converges_with_order_one():
    t_end = 400.0 / 2.348237137904908  # the shock moves exactly 400 m (a multiple of the coarsest dx)
    errors, p_obs, p_fit = _study(0.030, 0.140, t_end)
    assert all(a > b for a, b in zip(errors, errors[1:]))
    assert p_fit == pytest.approx(0.985, abs=0.01)  # same as the document table
    assert max(p_obs) - min(p_obs) < 0.1  # consecutive orders are stable once aligned
    assert mc.convergence_gate(_H, errors, 1.0)["passed"]  # |p_fit - 1| <= 0.15
    assert p_fit >= 0.8  # proposed threshold (U) for aligned shocks


def test_contact_aligned_converges_with_order_half():
    errors, p_obs, p_fit = _study(0.030, 0.010, 1300.0 / 13.9)  # contact moves 1300 m
    assert 0.4 <= p_fit <= 0.6  # Kuznetsov: 1/2 for contacts (threshold >= 0.4, U)
    assert all(0.4 < p < 0.8 for p in p_obs[1:])
    assert mc.convergence_gate(_H, errors, 0.5)["passed"]


def test_unaligned_discontinuities_have_wildly_varying_pairwise_orders():
    # §12.2.2 lesson: p_obs of consecutive pairs is meaningless for a shock that is not aligned with the cells,
    # the least-squares p_fit over >= 4 levels is the only admissible verdict (and is only *reported*, not a gate)
    errors, p_obs, p_fit = _study(0.030, 0.140, 150.0)
    assert max(p_obs) - min(p_obs) > 1.0
    assert min(p_obs) < 0.3 and max(p_obs) > 1.1
    assert 0.5 < p_fit < 1.2


def test_queue_discharge_fan_behaves_like_contacts():
    errors, p_obs, p_fit = _study(0.140, 0.030, 100.0)
    assert 0.4 <= p_fit <= 0.6 and all(a > b for a, b in zip(errors, errors[1:]))


def _gauss_hill_study(sigma=250.0, centre=1000.0, t_end=100.0, length=4000.0):
    def hill(x):
        return 0.030 * math.exp(-0.5 * ((x - centre) / sigma) ** 2)

    def averages(shift, dx):
        n = int(round(length / dx))
        m = 40
        return [sum(hill((i + (k + 0.5) / m) * dx - shift) for k in range(m)) / m for i in range(n)]

    errors, peaks = [], []
    for dx in _H:
        rho0 = averages(0.0, dx)
        n_steps = math.ceil(t_end / (0.9 * dx / FD_CALC["vf"]))
        run = lwr.godunov_run(FD_CALC, rho0, dx, t_end / n_steps, n_steps, ghost_left=0.0, ghost_right=0.0)
        exact = averages(FD_CALC["vf"] * t_end, dx)  # free flow (rho <= rho_c): pure translation at vf
        errors.append(math.fsum(abs(a - b) for a, b in zip(run["rho"], exact)) * dx)
        peaks.append(max(run["rho"]) * 1000.0)
    return errors, peaks


def test_gauss_hill_converges_with_order_one_and_richardson_recovers_the_peak():
    errors, peaks = _gauss_hill_study()
    p_fit = mc.p_fit(_H, errors)
    assert 0.9 <= p_fit <= 1.1  # first-order scheme, smooth solution
    assert mc.convergence_gate(_H, errors, 1.0)["passed"]
    assert all(a < b for a, b in zip(peaks, peaks[1:]))  # monotone in the grid: Richardson is legitimate
    r = mc.grid_convergence_index(*peaks[1:4])
    assert r["valid"] and 0.9 < r["observed_order"] < 1.15
    assert r["richardson_extrapolated"] == pytest.approx(30.0, rel=5e-3)
    true_error_pct = abs(peaks[3] - 30.0) / 30.0 * 100.0
    assert r["gci_fine"] * 100.0 > true_error_pct  # the GCI bound brackets the real error of the 12.5 m grid
    assert abs(r["richardson_extrapolated"] - 30.0) < abs(peaks[3] - 30.0)  # extrapolation improves the QoI


def test_capacity_limited_qoi_is_insensitive_to_the_grid():
    # §12.2.3 trap: total travel time of a capacity-limited bottleneck barely depends on dx, so p/GCI must not be
    # reported when the differences are at round-off level (document values)
    tts = [11438.33, 11448.81, 11448.29, 11448.29, 11448.42, 11448.42]
    r = mc.grid_convergence_index(tts[1], tts[2], tts[3])
    assert not r["valid"] and math.isnan(r["observed_order"])
    assert (max(tts[1:]) - min(tts[1:])) / tts[-1] * 100.0 <= 0.0046
