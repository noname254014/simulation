"""Tests cho MOD-VAL: cổng bước INV-01…14, rollback R1/R2, EWMA, degrade (02 §2.5–2.7, §13) và
điều khiển nút giao/PTT (02 §3.4.2–3.4.3), cùng CTM thật chạy qua cổng (`gated_ctm`).

Mỗi bất biến có ca xanh và ca đỏ (TST-INV-nn một-một); ma trận lỗi chèn F1–F5 của §13.5 được kiểm bằng một kernel
CTM tham chiếu độc lập (số liệu tuyệt đối khác §13.5 vì điều kiện đầu khác, nhưng mẫu xanh/đỏ phải khớp).
"""

import json
import math
import unittest

import analysis
import gated_ctm
import junction_control as jc
import simulator as sim
import stepgate as sg


# ----------------------------------------------------------------------------- kernel CTM tham chiếu (§13.5)


def convoy(dt, steps, *, n=100, dx=100.0, vf=13.9, q_vph=2000.0, rho_j_km=180.0, leak=0.0, clip=False,
           platoon=(10, 30), rho0=0.10):
    """Đoàn xe trên đường kín 100 ô × 100 m (v_f=13.9 m/s, Q=2000 PCU/h, ρ_j=180 PCU/km): lược đồ Godunov/CTM."""
    q, rj = q_vph / 3600.0, rho_j_km / 1000.0
    w = q / (rj - q / vf)
    rho = [rho0 if platoon[0] <= i < platoon[1] else 0.0 for i in range(n)]
    n_before = [r * dx for r in rho]
    for _ in range(steps):
        s_ = [min(vf * r, q) for r in rho]
        r_ = [min(q, w * (rj - r)) for r in rho]
        y = [0.0] * (n + 1)
        for i in range(1, n):
            y[i] = min(s_[i - 1], r_[i])
        rho = [rho[i] + dt / dx * (y[i] * (1.0 - leak) - y[i + 1]) for i in range(n)]
        if clip:
            rho = [max(0.0, r) for r in rho]
    return {"before": n_before, "after": [r * dx for r in rho], "cap": [rj * dx] * n, "vf": vf, "w": w, "dx": dx,
            "dt": dt}


def scan(case):
    return {
        "INV-01": sg.inv01_conservation(case["before"], case["after"]),
        "INV-02": sg.inv02_cfl(case["vf"], case["w"], case["dx"], case["dt"]),
        "INV-06": sg.inv06_density(case["after"], case["cap"]),
        "INV-09": sg.inv09_finite_nonneg({"n": case["after"]}),
    }


def reds(case):
    return {k for k, v in scan(case).items() if not v.ok}


def scenario(**o):
    base = {"seed": 2026, "duration_minutes": 30, "demand_pcu_per_hour": 3600, "closed_link_id": None,
            "demand_reduction_percent": 0}
    base.update(o)
    return base


class TestResidualAndTolerances(unittest.TestCase):
    def test_normalised_residual_formula(self):
        self.assertAlmostEqual(sg.norm_residual(1e-9, 1.0, 1e-9), 1.0)
        self.assertAlmostEqual(sg.norm_residual(1e-4, 1e6, 1e-9), 0.1)  # tương đối theo thang
        self.assertEqual(sg.norm_residual(float("nan"), 1.0, 1e-9), sg.R_CAP)
        self.assertEqual(sg.norm_residual(1.0, 1.0, 0.0), sg.R_CAP)

    def test_error_budget_adds_to_five_percent_and_rss_is_2_35(self):
        tol = sg.DEFAULT_TOL
        self.assertAlmostEqual(sum(tol.eps_components.values()), tol.eps_total, places=12)
        rss = math.sqrt(sum((100 * e) ** 2 for e in tol.eps_components.values()))
        self.assertAlmostEqual(rss, math.sqrt(5.5), places=12)  # §2.5 (C): 2.35 %
        self.assertAlmostEqual(rss, 2.35, places=2)

    def test_pure_python_sums_are_order_fixed(self):
        a = sg.inv01_conservation([0.1] * 1000, [0.1] * 1000)
        b = sg.inv01_conservation([0.1] * 1000, [0.1] * 1000)
        self.assertEqual(a.residual, b.residual)


class TestInvariants(unittest.TestCase):
    def test_inv01_green_red_and_boundary_cells(self):
        ok = sg.inv01_conservation([10, 20], [12, 19], f_in=3, f_out=2)
        self.assertTrue(ok.ok)
        leak = sg.inv01_conservation([10, 20], [11.9, 19], f_in=3, f_out=2)
        self.assertFalse(leak.ok)
        self.assertAlmostEqual(leak.detail["signed_residual"], -0.1, places=12)
        # ô gốc ảo B_o và vùng vi mô cũng được đếm
        ok2 = sg.inv01_conservation([10], [10], boundary_before=[5], boundary_after=[4], micro_before=2, micro_after=3,
                                    f_in=0, f_out=0)
        self.assertTrue(ok2.ok)
        isl = sg.inv01_conservation([1], [1], island_power_pu=[0.0, 1e-3])
        self.assertFalse(isl.ok)
        self.assertEqual(isl.worst[0]["key"], "island[1]")

    def test_inv02_cfl_golden_values(self):
        # §2.6 (C): v_f=13.9, Δx=100, Δt=5 ⇒ CFL=0.695;  §3.3/§13.5: Δt=8 ⇒ 1.112 (đỏ)
        g = sg.inv02_cfl(13.9, 3.97, 100.0, 5.0)
        self.assertTrue(g.ok)
        self.assertAlmostEqual(g.detail["cfl_max_observed"], 0.695)
        self.assertEqual(g.r_drift, 0.0)  # ≤ 0.9 thiết kế: không tính "gần đỏ"
        bad = sg.inv02_cfl(13.9, 3.97, 100.0, 8.0)
        self.assertFalse(bad.ok)
        self.assertAlmostEqual(bad.detail["cfl_max_observed"], 1.112)
        self.assertGreater(sg.inv02_cfl(13.9, 3.97, 100.0, 6.8).r_drift, 0.0)  # CFL 0.945 > 0.9
        with self.assertRaises(ValueError):
            sg.inv02_cfl([1.0, 2.0], [1.0, 2.0, 3.0], 100.0, 5.0)

    def test_substep_plan_matches_documented_examples(self):
        a = sg.ctm_substep_plan(60.0, 100.0, 20.0)  # §2.6 (C)
        self.assertAlmostEqual(a["dt_c_s"], 4.5)
        self.assertEqual(a["m"], 14)
        self.assertAlmostEqual(a["dt_prime_s"], 4.2857142857, places=9)
        self.assertAlmostEqual(a["dt_prime_s"] / 8, 0.5357142857, places=9)  # sau 3 lần R1
        b = sg.ctm_substep_plan(60.0, 100.0, 13.9)
        self.assertEqual((b["dt_c_s"], b["m"], b["dt_prime_s"]), (5.0, 12, 5.0))
        self.assertAlmostEqual(b["cfl"], 0.695)
        seq = sg.r1_substep_sequence(60.0, 12)
        self.assertEqual([x["dt_prime_s"] for x in seq], [5.0, 2.5, 1.25, 0.625])
        with self.assertRaises(ValueError):
            sg.ctm_substep_plan(60.0, 100.0, 0.0)

    def test_inv03_richardson_and_honest_claims(self):
        self.assertAlmostEqual(sg.richardson_error(1.10, 1.05), 0.05 / 1.05)
        self.assertAlmostEqual(sg.richardson_error(1.10, 1.05, p=2), 0.05 / (1.05 * 3))
        with self.assertRaises(ValueError):
            sg.richardson_error(1.0, 0.0)
        ok = sg.inv03_error_bound({"TRF": 0.01}, {"TRF": "richardson"})
        self.assertTrue(ok.ok)
        self.assertFalse(ok.detail["claim_E_below_total"])  # HYD/PWR/POP/ghép chưa có ước lượng
        self.assertTrue(ok.detail["warnings"])
        bad = sg.inv03_error_bound({"TRF": 0.02}, {"TRF": "richardson"})
        self.assertFalse(bad.ok)
        full = sg.inv03_error_bound({"HYD": 0.005, "TRF": 0.01, "PWR": 0.002, "POP": 0.004, "COUPLING": 0.005},
                                    {c: "offline" for c in ("HYD", "TRF", "PWR", "POP", "COUPLING")})
        self.assertTrue(full.ok)
        self.assertTrue(full.detail["claim_E_below_total"])
        proxy = sg.inv03_error_bound({"HYD": 0.005, "TRF": 0.01, "PWR": 0.002, "POP": 0.004, "COUPLING": 0.005},
                                     {c: "proxy" for c in ("HYD", "TRF", "PWR", "POP", "COUPLING")})
        self.assertFalse(proxy.detail["claim_E_below_total"])  # proxy ≠ cận
        self.assertFalse(sg.inv03_error_bound({}, {}).ok)  # TRF bắt buộc có proxy trực tuyến

    def test_inv04_causality_rules(self):
        keys = [(0, 0, 0), (0, 0, 1), (60, 1, 0)]
        self.assertTrue(sg.inv04_causality(keys, clock_s=60.0, emitted_times=[60.0, 120.0],
                                           reads=[("MOD-TRF", "MOD-SIG", "staged"), ("MOD-ASG", "MOD-TRF", "committed")],
                                           feedback=[("MOD-ASG", "MOD-TRF", 1)], t_prev=0.0, t_next=60.0, dtau=60.0).ok)
        self.assertFalse(sg.inv04_causality([(1, 0, 0), (0, 0, 0)]).ok)
        past = sg.inv04_causality([], clock_s=60.0, emitted_times=[59.0])  # F8: sự kiện "quá khứ"
        self.assertFalse(past.ok)
        self.assertEqual(past.worst[0]["rule"], "ii")
        self.assertFalse(sg.inv04_causality([], reads=[("MOD-SIG", "MOD-TRF", "staged")]).ok)  # đọc staged của module sau
        self.assertFalse(sg.inv04_causality([], feedback=[("MOD-ASG", "MOD-TRF", 0)]).ok)  # phản hồi không trễ
        self.assertFalse(sg.inv04_causality([], t_prev=0.0, t_next=61.0, dtau=60.0).ok)

    def test_inv05_budget_golden_and_degrade_ladder(self):
        res = sg.inv05_budget([5.2, 5.8, 6.4, 6.9, 7.3])  # §13.3.5 (C)
        self.assertAlmostEqual(res.detail["median_s"], 6.4)
        self.assertFalse(res.ok)  # trung vị 6.4 > 6.0 ⇒ bậc 1
        self.assertLess(res.worst[-1]["r"] if len(res.worst) > 1 else 0.0, 1.0)  # ngưỡng đột biến 18 s chưa chạm
        self.assertTrue(sg.inv05_budget([5.0, 5.5, 5.9, 4.0, 5.0]).ok)
        self.assertFalse(sg.inv05_budget([5.0, 5.0, 5.0, 5.0, 19.0]).ok)  # đột biến > κ·t_budget = 18
        self.assertFalse(sg.inv05_budget([5.0], rss_bytes=5 * 2 ** 30).ok)
        self.assertTrue(sg.inv05_budget([5.0], rss_bytes=5 * 2 ** 30).detail["stop_clean"])
        lad = sg.DegradeLadder()
        for w in (5.2, 5.8, 6.4):
            info = lad.update(w)
        self.assertEqual(info["level"], 0)  # med(5.2, 5.8, 6.4) = 5.8
        info = lad.update(6.9)
        info = lad.update(7.3)
        self.assertEqual(info["level"], 1)
        self.assertTrue(info["degraded"])
        for _ in range(10):
            info = lad.update(7.0)
        self.assertEqual(info["level"], 2)
        for _ in range(10):
            info = lad.update(7.0)
        self.assertEqual(info["level"], 3)  # tạm dừng, chờ người dùng
        stop = lad.update(7.0, rss_bytes=5 * 2 ** 30)
        self.assertEqual((stop["level"], stop["code"]), (4, "E-SIM-007"))
        with self.assertRaises(ValueError):
            sg.assert_comparable({"degraded": True}, {"degraded": False})
        sg.assert_comparable({"degraded": True}, {"degraded": True})

    def test_inv06_density_bounds(self):
        self.assertTrue(sg.inv06_density([0.0, 5.0, 18.0], [18.0] * 3, [0.0, 7.0]).ok)
        self.assertFalse(sg.inv06_density([-0.001, 5.0], [18.0] * 2).ok)
        over = sg.inv06_density([5.0, 18.5], [18.0] * 2)
        self.assertFalse(over.ok)
        self.assertEqual(over.worst[0]["key"], ("cell", 1))
        self.assertFalse(sg.inv06_density([1.0], [18.0], [-1.0]).ok)  # B_o ≥ 0
        with self.assertRaises(ValueError):
            sg.inv06_density([1.0], [1.0, 2.0])

    def test_inv07_flux_bounds(self):
        self.assertTrue(sg.inv07_flux([1.0, 0.5], [2.0, 0.5], [1.5, 2.0], q_dt=[2.78, 2.78]).ok)
        self.assertFalse(sg.inv07_flux([1.6], [2.0], [1.5]).ok)  # y > min(S, R)
        self.assertFalse(sg.inv07_flux([-0.1], [2.0], [1.5]).ok)
        self.assertFalse(sg.inv07_flux([2.0], [3.0], [9.0], q_dt=[2.78]).ok)  # S > Q·Δt
        node = sg.inv07_flux([1.0, 1.0], [1.0, 1.0], [9.0, 9.0], node_inflow_caps=[([0, 1], 1.5)])
        self.assertFalse(node.ok)  # Σ y > R_j tại nút

    def test_inv08_water_volume_balance(self):
        ok = sg.inv08_water_volume([100.0, 50.0], [110.0, 52.0], net_rain_m3=14.0, outflow_m3=1.0, pump_m3=1.0)
        self.assertTrue(ok.ok)
        leak = sg.inv08_water_volume([100.0, 50.0], [108.0, 52.0], net_rain_m3=14.0, outflow_m3=1.0, pump_m3=1.0)  # F9
        self.assertFalse(leak.ok)
        self.assertAlmostEqual(leak.detail["signed_residual_m3"], -2.0, places=12)

    def test_inv09_finite_and_nonnegative_without_clipping(self):
        self.assertTrue(sg.inv09_finite_nonneg({"n": [0.0, 1.0], "h": [0.2]}).ok)
        nan = sg.inv09_finite_nonneg({"n": [1.0, float("nan")]})  # F5
        self.assertFalse(nan.ok)
        self.assertEqual(nan.detail["nonfinite_count"], 1)
        self.assertFalse(sg.inv09_finite_nonneg({"n": [1.0, float("inf")]}).ok)
        self.assertFalse(sg.inv09_finite_nonneg({"n": [-1e-3, 1.0]}).ok)
        self.assertTrue(sg.inv09_finite_nonneg({"n": [-1e-15, 100.0]}).ok)  # trong tol_neg theo thang
        self.assertFalse(sg.inv09_finite_nonneg({"n": [-1e-15, 100.0]}, tol_neg=0.0).ok)  # không âm theo cấu trúc
        self.assertTrue(sg.inv09_finite_nonneg({"bed": [-3.0, 2.0]}, signed_fields=["bed"]).ok)
        self.assertFalse(sg.inv09_finite_nonneg({}, soc=([0.5, 1.2], 0.1, 1.0)).ok)  # SoC ngoài khoảng
        self.assertTrue(sg.inv09_finite_nonneg({}, soc=([0.5, 0.9], 0.1, 1.0)).ok)

    def test_inv10_units_f4_self_consistent_error(self):
        # F4: v_f = 50 km/h đọc là 50 m/s, Δt = 0.9Δx/v_f ⇒ CFL vẫn 0.9 nhưng sai 3.6 lần
        vf_wrong = 50.0
        dt = 0.9 * 100.0 / vf_wrong
        self.assertTrue(sg.inv02_cfl(vf_wrong, 4.0, 100.0, dt).ok)
        self.assertAlmostEqual(1000.0 / vf_wrong, 20.0)
        self.assertAlmostEqual(1000.0 / (50.0 / 3.6), 72.0)
        res = sg.inv10_units({"vf": "m/s"}, {"vf": "km/h"})
        self.assertFalse(res.ok)
        self.assertTrue(res.fatal)  # E-SIM-010: dừng run
        self.assertEqual(res.worst[0]["relation"], "convertible")
        self.assertAlmostEqual(res.worst[0]["ratio_max_min"], 3.6)
        self.assertTrue(sg.inv10_units({"vf": "km/h", "q": "PCU/h"}, {"vf": "km/h", "q": "PCU/h"}).ok)
        self.assertEqual(sg.inv10_units({"x": "m"}, {"x": "s"}).worst[0]["relation"], "incompatible")
        self.assertFalse(sg.inv10_units({"x": None}, {"x": "m"}).ok)  # thiếu nhãn
        self.assertFalse(sg.inv10_units({"y": "m"}, {"x": "m"}).ok)  # ngoài từ điển
        self.assertEqual(sg.compare_units("PCU/km/lane", "PCU/km")["relation"], "convertible")

    def test_inv11_passenger_conservation(self):
        self.assertTrue(sg.inv11_passengers([10, 5], [20], 65, 100).ok)
        self.assertFalse(sg.inv11_passengers([10, 5], [20], 65, 90).ok)
        double = sg.inv11_passengers([10, 5], [20 + 7], 65, 100)  # F10: lên tàu mà không bị trừ khỏi sân ga
        self.assertFalse(double.ok)

    def test_inv12_assignment_conservation(self):
        self.assertTrue(sg.inv12_assignment({"w1": [60, 40]}, {"w1": 100.0}).ok)
        pruned = sg.inv12_assignment({"w1": [60, 30]}, {"w1": 100.0})  # F11
        self.assertFalse(pruned.ok)
        self.assertFalse(sg.inv12_assignment({"w1": [110, -10]}, {"w1": 100.0}).ok)  # h_p ≥ 0
        arcs = [("a", "b"), ("b", "c")]
        kw = dict(arcs=arcs, origin_totals={"a": 100.0}, dest_demands={"a": {"c": 100.0}})
        self.assertTrue(sg.inv12_assignment({}, {}, x_by_origin={"a": [100.0, 100.0]}, **kw).ok)
        self.assertFalse(sg.inv12_assignment({}, {}, x_by_origin={"a": [100.0, 90.0]}, **kw).ok)

    def test_inv13_hash_chain_determinism(self):
        states = [{"k": i, "x": [0.1 * i, 2.5]} for i in range(5)]
        a, b = sg.chain_hashes(states, "v1"), sg.chain_hashes(states, "v1")
        self.assertTrue(sg.inv13_determinism(a, b).ok)
        swapped = [dict(s) for s in states]
        swapped[3] = {"k": 3, "x": [0.30000000000000004 + 1e-12, 2.5]}
        res = sg.inv13_determinism(a, sg.chain_hashes(swapped, "v1"))
        self.assertFalse(res.ok)
        self.assertEqual(res.worst[0]["first_divergent_step"], 3)
        self.assertNotEqual(sg.chain_hashes(states, "v1")[0], sg.chain_hashes(states, "v2")[0])
        with self.assertRaises(ValueError):
            sg.chain_hashes([{"x": float("nan")}])
        self.assertFalse(sg.inv13_determinism(a, a[:-1]).ok)

    def test_inv14_single_writer(self):
        owners = {"edge.status": "MOD-NET", "link.phi_q": "MOD-IMP"}
        self.assertTrue(sg.inv14_single_writer({"edge.status": ["MOD-NET"], "link.phi_q": ["MOD-IMP"]}, owners).ok)
        f7 = sg.inv14_single_writer({"edge.status": ["MOD-IMP"], "link.phi_q": ["MOD-IMP"]}, owners)  # F7
        self.assertFalse(f7.ok)
        self.assertTrue(f7.fatal)
        self.assertFalse(sg.inv14_single_writer({"new.field": ["MOD-NET"]}, owners).ok)
        self.assertFalse(sg.inv14_single_writer({"edge.status": ["MOD-NET", "MOD-IMP"]}, owners).ok)


class TestFaultInjectionMatrix(unittest.TestCase):
    """§13.5: lỗi nào bị bất biến nào bắt (kernel tham chiếu; mẫu xanh/đỏ, không phải số tuyệt đối)."""

    def test_clean_convoy_is_all_green(self):
        self.assertEqual(reds(convoy(5.0, 60)), set())

    def test_f1_leak_is_caught_only_by_inv01(self):
        case = convoy(5.0, 60, leak=0.001)
        self.assertEqual(reds(case), {"INV-01"})
        self.assertLess(scan(case)["INV-01"].detail["signed_residual"], 0)
        self.assertGreater(scan(case)["INV-01"].r, 1e6)

    def test_f2_clipping_creates_mass_and_is_caught_by_inv01_and_inv02_not_by_inv06_inv09(self):
        case = convoy(8.0, 37, clip=True)
        r = reds(case)
        self.assertEqual(r, {"INV-01", "INV-02"})
        self.assertGreater(scan(case)["INV-01"].detail["signed_residual"], 0)  # khối lượng TĂNG
        self.assertAlmostEqual(scan(case)["INV-02"].detail["cfl_max_observed"], 1.112)

    def test_f3_cfl_violation_keeps_mass_but_breaks_density_bounds(self):
        case = convoy(8.0, 37)
        r = reds(case)
        self.assertEqual(r, {"INV-02", "INV-06", "INV-09"})
        self.assertTrue(scan(case)["INV-01"].ok)  # INV-01 xanh: bảo toàn không bảo đảm ổn định

    def test_f4_unit_error_is_caught_only_by_inv10(self):
        self.assertTrue(sg.inv02_cfl(50.0, 4.0, 100.0, 0.9 * 100.0 / 50.0).ok)
        self.assertFalse(sg.inv10_units({"vf": "m/s"}, {"vf": "km/h"}).ok)

    def test_f5_nan_root_cause_is_inv09(self):
        res = sg.inv09_finite_nonneg({"n": [1.0, float("nan"), 3.0]})
        self.assertFalse(res.ok)
        self.assertEqual(res.worst[0]["key"], ("n", 1))
        self.assertTrue(sg.inv10_units({"n": "PCU"}, {"n": "PCU"}).ok)  # INV-10 vẫn xanh

    def test_f6_unordered_traversal_only_visible_across_runs(self):
        run_a = sg.chain_hashes([{"order": ["a", "b", "c"]}])
        run_b = sg.chain_hashes([{"order": ["c", "a", "b"]}])
        self.assertFalse(sg.inv13_determinism(run_a, run_b).ok)
        self.assertEqual(reds(convoy(5.0, 10)), set())  # mọi INV trên một lần chạy đơn vẫn xanh


class TestStepGate(unittest.TestCase):
    def mk(self, inv="INV-01", r=0.1, offender="MOD-TRF", fatal=False):
        return sg.InvResult(inv=inv, r=r, residual=r, tol=1e-9, scale=1.0, offender=offender, fatal=fatal)

    def test_accept_and_reject_with_report_contract(self):
        gate = sg.StepGate()
        ok = gate.evaluate(0, [self.mk(r=0.3), self.mk("INV-06", 0.9)])
        self.assertTrue(ok.accepted)
        self.assertEqual(ok.r, {"INV-01": 0.3, "INV-06": 0.9})
        bad = gate.evaluate(1, [self.mk(r=0.3), self.mk("INV-06", 5.0, "MOD-HYD")], rollback_level="R1#1")
        self.assertFalse(bad.accepted)
        self.assertEqual((bad.dominant_inv, bad.offender), ("INV-06", "MOD-HYD"))
        rep = bad.reports[0]
        for key in ("event", "inv", "code", "step", "offender", "fields", "residual_abs", "residual_norm", "tolerance",
                    "rollback_level", "contract_version"):
            self.assertIn(key, rep)
        self.assertEqual((rep["event"], rep["code"], rep["rollback_level"]), ("EVT-VAL-01", "E-VAL-002", "R1#1"))

    def test_offender_ties_resolve_to_earliest_update_position(self):
        gate = sg.StepGate()
        d = gate.evaluate(0, [self.mk("INV-06", 3.0, "MOD-TRF"), self.mk("INV-08", 3.0, "MOD-HYD")])
        self.assertEqual(d.offender, "MOD-HYD")  # HYD đứng trước TRF trong §2.2
        self.assertLess(sg.UPDATE_ORDER.index("HYD"), sg.UPDATE_ORDER.index("TRF"))

    def test_fatal_invariants_are_flagged(self):
        d = sg.StepGate().evaluate(0, [sg.inv10_units({"vf": "m/s"}, {"vf": "km/h"})])
        self.assertFalse(d.accepted)
        self.assertTrue(d.fatal)

    def test_worst_elements_capped_at_k20_deterministically(self):
        res = sg.inv06_density([-float(i + 1) for i in range(50)], [10.0] * 50)
        self.assertEqual(len(res.worst), sg.K_WORST)
        self.assertEqual(res.worst[0]["key"], ("cell", 49))  # r lớn nhất trước
        self.assertEqual(res.worst, sg.inv06_density([-float(i + 1) for i in range(50)], [10.0] * 50).worst)

    def test_ewma_drift_golden_example(self):
        # §13.3.3 (C): ϱ_j = 0.05 j (mọi bước còn xanh) ⇒ EWMA vượt 0.5 lần đầu ở j = 14: ϱ_14 = 0.70, ϱ̄_14 = 0.5088
        gate = sg.StepGate()
        first = None
        for j in range(1, 20):
            d = gate.evaluate(j, [self.mk(r=0.05 * j)])
            self.assertTrue(d.accepted)
            if j == 13:
                self.assertAlmostEqual(d.ewma, 0.4610, places=4)
                self.assertFalse(d.drift)
            if d.drift and first is None:
                first = j
                self.assertAlmostEqual(d.max_r, 0.70)
                self.assertAlmostEqual(d.ewma, 0.5088, places=4)
        self.assertEqual(first, 14)

    def test_drift_needs_window_since_last_reset(self):
        gate = sg.StepGate()
        for _ in range(5):
            d = gate.evaluate(0, [self.mk(r=0.99)])
        self.assertFalse(d.drift)  # EWMA còn < 0.5 hoặc chưa đủ 10 bước
        gate.reset_window()
        self.assertEqual((gate.ewma, gate.steps_since_reset), (0.0, 0))

    def test_weighted_state_norm_and_convergence_report(self):
        self.assertAlmostEqual(sg.weighted_state_norm([2.0, 3.0], [1.0, 3.0]), math.sqrt(5.0))
        self.assertAlmostEqual(sg.weighted_state_norm([2.0, 3.0], [1.0, 3.0], [4.0, 0.0]), 4.0)
        with self.assertRaises(ValueError):
            sg.weighted_state_norm([1.0], [0.0])
        rep = sg.convergence_report([0.5, 0.01, 0.005, 0.001], 0.02, j_final=120.0, j_baseline=100.0)
        self.assertTrue(rep["settled"])
        self.assertFalse(rep["better_than_baseline"])  # ổn định ≠ tốt (§2.1)
        self.assertAlmostEqual(rep["J_ratio"], 1.2)


class TestRunGated(unittest.TestCase):
    """Vòng đồng bộ với cổng trên hàm bước tổng hợp (counter) để kiểm thang rollback."""

    @staticmethod
    def stepper(reject=None):
        def step(state, k, refine):
            if reject is not None:
                exc = reject(k, refine)
                if exc is not None:
                    raise exc
            return {"n": state["n"] + 1}
        return step

    @staticmethod
    def evaluator(r_fn=None):
        def ev(prev, staged, k, refine):
            r = r_fn(k, refine) if r_fn else 0.1
            return [sg.InvResult(inv="INV-01", r=r, residual=r, tol=1e-9, scale=1.0, offender="MOD-TRF")]
        return ev

    def test_clean_run_has_no_rollbacks(self):
        out = sg.run_gated(self.stepper(), self.evaluator(), {"n": 0}, 25)
        self.assertEqual((out["status"], out["steps_committed"], out["state"]["n"]), ("completed", 25, 25))
        self.assertTrue(out["manifest"]["clean_run"])
        self.assertEqual(out["manifest"]["rollbacks"], {"R1": 0, "R2": 0})

    def test_r1_halves_substep_and_retries_the_same_step(self):
        # bước 3 chỉ ổn khi hệ số bước con TRF ≥ 4 (hai lần R1)
        rej = lambda k, ref: sg.StepRejected("INV-02", "MOD-TRF", "CFL") if k == 3 and ref.get("TRF", 1) < 4 else None  # noqa: E731
        out = sg.run_gated(self.stepper(rej), self.evaluator(), {"n": 0}, 6)
        self.assertEqual(out["status"], "completed")
        self.assertEqual(out["manifest"]["rollbacks"], {"R1": 2, "R2": 0})
        self.assertFalse(out["manifest"]["clean_run"])  # run có rollback không được trình bày như run sạch
        r1 = [e for e in out["events"] if e["event"] == "EVT-RUN-08" and e["level"] == "R1"]
        self.assertEqual([e["refine"]["TRF"] for e in r1], [2, 4])
        self.assertEqual(out["state"]["n"], 6)

    def test_unrecoverable_cfl_ends_after_r1_r2_r1_with_e_sim_004(self):
        # Sau R2 hệ số nền nhân đôi và bộ đếm R1 tính lại từ 0 (cùng quy ước coupling.RollbackLadder):
        # 3 R1 → 1 R2 (khôi phục checkpoint) → 3 R1 nữa (trên nền ×2) → hết thang ⇒ E-SIM-004.
        rej = lambda k, ref: sg.StepRejected("INV-02", "MOD-TRF", "CFL") if k == 2 else None  # noqa: E731
        out = sg.run_gated(self.stepper(rej), self.evaluator(), {"n": 0}, 8)
        self.assertEqual((out["status"], out["error_code"]), ("failed", "E-SIM-004"))
        self.assertEqual(out["manifest"]["rollbacks"], {"R1": 6, "R2": 1})
        self.assertEqual(out["steps_committed"], 2)
        self.assertEqual([e["refine"]["TRF"] for e in out["events"] if e.get("level") == "R1"], [2, 4, 8, 4, 8, 16])

    def test_logic_error_cannot_be_rolled_back_away(self):
        rej = lambda k, ref: sg.StepRejected("INV-04", "MOD-SCN", "event in the past") if k == 4 else None  # noqa: E731
        out = sg.run_gated(self.stepper(rej), self.evaluator(), {"n": 0}, 9)
        self.assertEqual((out["status"], out["error_code"]), ("failed", "E-SIM-003"))
        self.assertEqual(out["manifest"]["rollbacks"]["R1"], 0)  # không có gì để tinh chỉnh
        self.assertEqual(out["steps_committed"], 4)

    def test_fatal_contract_error_stops_immediately(self):
        rej = lambda k, ref: sg.StepRejected("INV-14", "MOD-IMP", "writes edge.status") if k == 1 else None  # noqa: E731
        out = sg.run_gated(self.stepper(rej), self.evaluator(), {"n": 0}, 5)
        self.assertEqual((out["status"], out["error_code"]), ("failed", "E-SIM-010"))
        self.assertEqual(out["manifest"]["rollbacks"], {"R1": 0, "R2": 0})

    def test_drift_triggers_r2_before_any_step_turns_red(self):
        # r tăng 0.05·j; R2 nhân đôi hệ số nền của module dẫn đầu ⇒ r giảm một nửa
        ev = self.evaluator(lambda k, ref: 0.05 * (k + 1) / ref.get("TRF", 1))
        out = sg.run_gated(self.stepper(), ev, {"n": 0}, 25, checkpoint_every=10)
        self.assertEqual(out["status"], "completed")
        self.assertEqual(out["manifest"]["rollbacks"]["R1"], 0)
        self.assertGreaterEqual(out["manifest"]["rollbacks"]["R2"], 1)
        r2 = [e for e in out["events"] if e.get("level") == "R2"][0]
        self.assertEqual((r2["restored_step"], r2["from_step"], r2["reason"]), (10, 14, "drift"))
        self.assertEqual(out["state"]["n"], 25)
        self.assertFalse(out["manifest"]["clean_run"])

    def test_events_are_json_serialisable(self):
        rej = lambda k, ref: sg.StepRejected("INV-02", "MOD-TRF", "CFL") if k == 1 and ref.get("TRF", 1) < 2 else None  # noqa: E731
        out = sg.run_gated(self.stepper(rej), self.evaluator(), {"n": 0}, 3)
        json.dumps(out["events"])
        json.dumps(out["manifest"])


class TestGatedCTM(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cells = sim._build_cells()
        cls.topology = sim._network_ctm_topology(cls.cells)
        cls.sc = sim.validate_request(scenario())
        # staticmethod: một hàm thuần gán lên lớp sẽ bị Python gắn self khi truy cập qua self.rate
        cls.rate = staticmethod(gated_ctm.keyed_rate_fn(cls.sc["demand_pcu_per_hour"], cls.sc["seed"]))

    def test_gated_ctm_reproduces_baseline_run(self):
        base = sim.run_scenario(scenario())["baseline"]["series"]
        res = gated_ctm.run_gated_ctm(self.topology, self.rate, self.sc["duration_minutes"], base_m=12)
        self.assertEqual((res["status"], res["steps_committed"]), ("completed", 30))
        self.assertTrue(res["manifest"]["clean_run"])
        self.assertEqual(len(res["series"]), len(base))
        for got, want in zip(res["series"], base):
            self.assertAlmostEqual(got["vehicles_in_network"], want["vehicles_in_network"], places=9)
            self.assertAlmostEqual(got["origin_queue_pcu"], want["origin_queue_pcu"], places=9)
        worst = res["manifest"]["max_residual_by_inv"]
        self.assertLess(worst["INV-01"], 1e-3)  # phần dư làm tròn ≪ dung sai 1e-9
        self.assertAlmostEqual(worst["INV-02"], 13.9 * 5 / 150, places=9)
        self.assertLess(abs(res["final"]["run_inventory_error_pcu"]), 1e-9)

    def test_gated_ctm_is_deterministic(self):
        a = gated_ctm.run_gated_ctm(self.topology, self.rate, 10)
        b = gated_ctm.run_gated_ctm(self.topology, self.rate, 10)
        self.assertEqual(sg.chain_hashes([a["series"]]), sg.chain_hashes([b["series"]]))

    def test_unstable_substep_is_rejected_by_inv02_then_refined_by_r1_and_r2(self):
        # base_m = 5 ⇒ Δt' = 12 s ⇒ CFL = 13.9·12/150 = 1.112 (INV-02 đỏ)
        res = gated_ctm.run_gated_ctm(self.topology, self.rate, 30, base_m=5)
        self.assertEqual(res["status"], "completed")
        self.assertFalse(res["manifest"]["clean_run"])
        self.assertGreaterEqual(res["manifest"]["rollbacks"]["R1"], 1)
        self.assertGreaterEqual(res["manifest"]["rollbacks"]["R2"], 1)  # R1 lặp lại ⇒ trôi ⇒ R2 làm mịn toàn cục
        self.assertAlmostEqual(res["manifest"]["max_residual_by_inv"]["INV-02"], 1.112, places=9)
        first = res["events"][0]
        self.assertEqual((first["event"], first["inv"], first["offender"]), ("EVT-VAL-01", "INV-02", "MOD-TRF"))
        # mỗi bước sau R1 chạy với m = 10 (Δt' = 6 s) cho cùng kết quả như chạy thẳng base_m = 10
        direct = gated_ctm.run_gated_ctm(self.topology, self.rate, 30, base_m=10)
        self.assertEqual(direct["manifest"]["rollbacks"], {"R1": 0, "R2": 0})
        self.assertAlmostEqual(res["final"]["vehicles_in_network"], direct["final"]["vehicles_in_network"], places=9)

    def stage(self):
        g = gated_ctm.GatedCTM(self.topology, self.rate)
        s0 = g.initial_state()
        staged = g.step(s0, 3, {})
        return g, s0, staged

    def test_independent_scan_is_green_on_the_real_stage(self):
        g, s0, staged = self.stage()
        self.assertTrue(all(r.ok for r in g.evaluate(s0, staged, 3, {})))

    def test_independent_scan_catches_injected_faults_in_the_real_stage(self):
        g, s0, staged = self.stage()
        g._stage["raw"]["counts"][5] -= 0.7  # F1: mất xe
        by_inv = {r.inv: r for r in g.evaluate(s0, staged, 3, {})}
        self.assertFalse(by_inv["INV-01"].ok)
        g, s0, staged = self.stage()
        g._stage["raw"]["states"][0]["counts"][2] = -2.0  # âm
        by_inv = {r.inv: r for r in g.evaluate(s0, staged, 3, {})}
        self.assertFalse(by_inv["INV-06"].ok)
        self.assertFalse(by_inv["INV-09"].ok)
        g, s0, staged = self.stage()
        g._stage["raw"]["states"][1]["cell_inflows"][4] += 50.0  # thông lượng vượt cầu thu nhận
        by_inv = {r.inv: r for r in g.evaluate(s0, staged, 3, {})}
        self.assertFalse(by_inv["INV-07"].ok)
        g, s0, staged = self.stage()
        g._stage["raw"]["states"][2]["cell_outflows"][1] = g._stage["raw"]["states"][2]["sending"][1] + 1.0
        by_inv = {r.inv: r for r in g.evaluate(s0, staged, 3, {})}
        self.assertFalse(by_inv["INV-07"].ok)
        g, s0, staged = self.stage()
        g._stage["raw"]["counts"][0] = float("nan")
        by_inv = {r.inv: r for r in g.evaluate(s0, staged, 3, {})}
        self.assertFalse(by_inv["INV-09"].ok)
        g, s0, staged = self.stage()
        staged["t_s"] += 5.0  # t_{k+1} ≠ t_k + Δτ
        by_inv = {r.inv: r for r in g.evaluate(s0, staged, 3, {})}
        self.assertFalse(by_inv["INV-04"].ok)

    def test_closed_link_schedule_keeps_the_gate_green(self):
        open_row = [not (bool(c["is_link_entry"]) and sim._LINKS[int(c["link_index"])]["id"] == "edge-02")
                    for c in self.cells]
        res = gated_ctm.run_gated_ctm(self.topology, self.rate, 10,
                                      schedules_fn=lambda k, m, dt: {"receiving_enabled_schedule": [open_row] * m})
        base = sim.run_scenario(scenario(duration_minutes=10, closed_link_id="edge-02"))["baseline"]["series"]
        self.assertEqual(res["status"], "completed")
        self.assertAlmostEqual(res["series"][-1]["vehicles_in_network"], base[-1]["vehicles_in_network"], places=9)
        self.assertTrue(res["manifest"]["clean_run"])


class TestSendingGateSchedule(unittest.TestCase):
    def run_corridor(self, gate_rows, n_steps=20):
        cells = jc.synthetic_cells(5, vf_mps=13.9, q_pcu_per_h=1800.0, rho_j_pcu_per_km=150.0, length_m=100.0, dt_s=5.0)
        init = [0.8 * c["storage"] for c in cells[:3]] + [0.0, 0.0]
        return sim._simulate_ctm(cells, [6.0] * n_steps, [math.inf] * n_steps, 5.0, 100.0, buffer_origin_demand=True,
                                 initial_counts=init, topology=sim._linear_ctm_topology(5), collect_flows=True,
                                 sending_gate_schedule=gate_rows)

    def test_red_gate_blocks_discharge_but_cell_still_receives(self):
        red = [[1.0, 1.0, 0.0, 1.0, 1.0]] * 20
        out = self.run_corridor(red)
        self.assertEqual(sum(s["cell_outflows"][2] for s in out["states"]), 0.0)
        self.assertGreater(out["counts"][2], 0.8 * 15.0 - 1e-9)  # ô vạch dừng giữ xe (không mất)
        self.assertLess(abs(out["mass_balance_error"]), 1e-9)

    def test_gate_values_and_shape_are_validated(self):
        with self.assertRaises(ValueError):
            self.run_corridor([[1.0, 1.0, 1.5, 1.0, 1.0]] * 20)
        with self.assertRaises(ValueError):
            self.run_corridor([[1.0, 1.0]] * 20)
        with self.assertRaises(ValueError):
            self.run_corridor([[1.0] * 5] * 3)

    def test_no_gate_is_identical_to_unit_gate(self):
        unit = self.run_corridor([[1.0] * 5] * 20)
        none = self.run_corridor(None)
        self.assertEqual(unit["counts"], none["counts"])


class TestJunctionControl(unittest.TestCase):
    def test_explicit_green_fraction_golden(self):
        # §3.4.2 (C): C = 90, g = 27, [25, 30) chồng 2 s lên xanh [0, 27) ⇒ γ = 0.40
        self.assertAlmostEqual(jc.green_fraction_explicit(90.0, 27.0, 25.0, 5.0), 0.40)
        self.assertAlmostEqual(jc.green_fraction_average(27.0, 90.0), 0.30)
        self.assertEqual(jc.green_fraction_explicit(90.0, 27.0, 30.0, 5.0), 0.0)  # đỏ
        self.assertEqual(jc.green_fraction_explicit(90.0, 27.0, 0.0, 5.0), 1.0)  # xanh trọn bước
        # 1 chu kỳ 1800 PCU/h/làn ⇒ 540 PCU/h/làn trung bình (g/C = 0.3)
        self.assertAlmostEqual(1800.0 * jc.green_fraction_average(27.0, 90.0), 540.0)

    def test_explicit_gamma_integrates_to_green_time_for_any_offset(self):
        for offset in (0.0, 13.7, 40.0, 89.0):
            total = sum(jc.green_fraction_explicit(90.0, 27.0, k * 5.0, 5.0, offset_s=offset) * 5.0 for k in range(18))
            self.assertAlmostEqual(total, 27.0, places=9)
        # bước dài hơn chu kỳ vẫn đúng: 2 chu kỳ trong một bước
        self.assertAlmostEqual(jc.green_fraction_explicit(10.0, 3.0, 0.0, 20.0), 0.3)

    def test_control_types_and_validation(self):
        self.assertEqual(jc.control_gamma(None, 0.0, 5.0), 1.0)
        self.assertEqual(jc.control_gamma({"type": "none"}, 0.0, 5.0), 1.0)
        self.assertEqual(jc.control_gamma({"type": "stop"}, 0.0, 5.0), jc.KAPPA_STOP_DEFAULT)
        self.assertEqual(jc.control_gamma({"type": "stop", "kappa_stop": 0.6}, 0.0, 5.0), 0.6)
        for bad in ({"type": "roundabout"}, {"type": "stop", "kappa_stop": 0.0},
                    {"type": "signal", "mode": "x", "cycle_s": 90, "green_s": 27}):
            with self.assertRaises(ValueError):
                jc.control_gamma(bad, 0.0, 5.0)
        with self.assertRaises(ValueError):
            jc.green_fraction_average(100.0, 90.0)
        sched = jc.sending_gate_schedule({2: {"type": "signal", "mode": "explicit", "cycle_s": 90, "green_s": 27}}, 4, 6, 5.0)
        self.assertEqual(len(sched), 6)
        self.assertEqual([row[2] for row in sched][:6], [1.0, 1.0, 1.0, 1.0, 1.0, 0.4])
        self.assertTrue(all(row[0] == row[1] == row[3] == 1.0 for row in sched))
        with self.assertRaises(ValueError):
            jc.sending_gate_schedule({9: {"type": "stop"}}, 4, 6, 5.0)

    def test_average_matches_cycle_capacity_but_only_explicit_shows_phase(self):
        out = jc.run_signal_comparison()
        # năng lực chu kỳ: g·Q = 27 s · 1800/3600 = 13.5 PCU/chu kỳ; cả hai chế độ đúng tại biên chu kỳ
        self.assertAlmostEqual(out["theory"]["discharge_per_cycle_pcu"], 13.5)
        for mode in ("average", "explicit"):
            self.assertLess(out["phase_effect"]["max_cycle_end_abs_error_vs_theory_pcu"][mode], 1e-9)
        # giữa chu kỳ (45 s): explicit đã xả trọn pha xanh (13.5), average mới xả một nửa (6.75)
        half = out["phase_effect"]["discharge_at_half_cycle_pcu"]
        self.assertAlmostEqual(half["explicit"], 13.5)
        self.assertAlmostEqual(half["average"], 6.75)
        self.assertGreater(out["phase_effect"]["max_within_cycle_cum_difference_pcu"], 5.0)
        # none = Q·T = 45 PCU/chu kỳ; stop κ=0.55 ⇒ 24.75
        self.assertAlmostEqual(out["none"]["discharge_at_cycle_ends_pcu"][0], 45.0)
        self.assertAlmostEqual(out["stop"]["discharge_at_cycle_ends_pcu"][0], 24.75)
        for mode in ("none", "stop", "average", "explicit"):
            self.assertLess(abs(out[mode]["mass_balance_error"]), 1e-9)
        json.dumps(out)

    def test_signal_comparison_validates_inputs(self):
        with self.assertRaises(ValueError):
            jc.run_signal_comparison(cycle_s=92.0)  # không là bội của Δt
        with self.assertRaises(ValueError):
            jc.run_signal_comparison(stop_cell=5, n_cells=6)

    def test_path_to_turning_golden(self):
        paths = [{"edges": [1, 2, 4], "flow": 30.0}, {"edges": [1, 3, 4], "flow": 10.0}, {"edges": [1], "flow": 5.0}]
        ptt = jc.path_to_turning(paths)
        self.assertEqual(ptt["through_flow"], {1: 45.0, 2: 30.0, 3: 10.0, 4: 40.0})
        self.assertAlmostEqual(ptt["beta"][(1, 2)], 30 / 45)
        self.assertAlmostEqual(ptt["beta"][(1, 3)], 10 / 45)
        self.assertAlmostEqual(ptt["beta_sink"][1], 5 / 45)
        self.assertEqual(ptt["beta"][(2, 4)], 1.0)
        self.assertEqual(ptt["beta_sink"][4], 1.0)
        self.assertEqual(ptt["origin_demand"], {1: 45.0})  # D_o = Σ_d d_od
        self.assertAlmostEqual(sum(v for (a, _), v in ptt["beta"].items() if a == 1) + ptt["beta_sink"][1], 1.0)
        rows = jc.turning_rows(ptt, [1], [2, 3], include_sink=True)
        self.assertAlmostEqual(sum(rows[0]), 1.0)
        with self.assertRaises(ValueError):
            jc.turning_rows(ptt, [1], [2, 3])  # luồng thoát tại nút phải mô hình tường minh
        json.dumps(jc.ptt_to_json(ptt))

    def test_path_to_turning_rejects_invalid_paths_and_uses_capacity_fallback(self):
        for bad in ([{"edges": [], "flow": 1.0}], [{"edges": [1, 1], "flow": 1.0}], [{"edges": [1], "flow": -1.0}],
                    [{"edges": [1], "flow": float("nan")}], [{"edges": [1], "flow": True}]):
            with self.assertRaises(ValueError):
                jc.path_to_turning(bad)
        empty = jc.path_to_turning([])
        rows = jc.turning_rows(empty, ["a"], ["x", "y"], capacities={"x": 1.0, "y": 3.0})
        self.assertEqual(rows, [[0.25, 0.75]])
        self.assertEqual(jc.fallback_proportions([0.0, 0.0]), [0.5, 0.5])

    def test_ptt_rows_drive_the_documented_fifo_diverge(self):
        # §3.4.1 (C): S=2.5, β=(0.7, 0.3), R=(2.0, 0.6) ⇒ y = 2.0, ra (1.4, 0.6)
        ptt = jc.path_to_turning([{"edges": ["a", "b"], "flow": 70.0}, {"edges": ["a", "c"], "flow": 30.0}])
        rows = jc.turning_rows(ptt, ["a"], ["b", "c"])
        y, moves = sim._node_flows([2.5], [2.0, 0.6], rows, [1.0])
        self.assertAlmostEqual(y[0], 2.0)
        self.assertAlmostEqual(moves[0][0], 1.4)
        self.assertAlmostEqual(moves[0][1], 0.6)

    def test_node_model_documented_cases(self):
        f = sim._node_flows
        y, _ = f([2.0, 2.0], [2.5], [[1.0], [1.0]], [0.5, 0.5])
        self.assertEqual([round(v, 10) for v in y], [1.25, 1.25])
        y, _ = f([2.0, 2.0], [2.5], [[1.0], [1.0]], [0.7, 0.3])
        self.assertEqual([round(v, 10) for v in y], [1.75, 0.75])
        y, _ = f([0.6, 2.0], [2.5], [[1.0], [1.0]], [0.5, 0.5])
        self.assertEqual([round(v, 10) for v in y], [0.6, 1.9])
        y, moves = f([2.5, 2.0], [1.5, 2.0], [[0.6, 0.4], [0.3, 0.7]], [0.5, 0.5])  # nút 2 vào–2 ra
        self.assertAlmostEqual(y[0], 1.5, places=4)
        self.assertAlmostEqual(y[1], 1.4286, places=4)
        self.assertAlmostEqual(moves[0][0] + moves[1][0], 1.3286, places=4)
        self.assertAlmostEqual(moves[0][1] + moves[1][1], 1.6, places=4)


class TestAnalysisModules(unittest.TestCase):
    def run_module(self, name, params=None, **sc):
        out = analysis.run_analysis({"scenario": scenario(**sc), "modules": [name], "params": params or {}})
        self.assertEqual(out["module_errors"], {})
        json.dumps(out)  # phải serialize được (không inf/NaN)
        return out["analyses"][name]

    def test_step_gate_module_matches_baseline_and_reports_honestly(self):
        a = self.run_module("step_gate")
        self.assertEqual(a["status"], "completed")
        self.assertTrue(a["manifest"]["clean_run"])
        self.assertTrue(a["baseline_check"]["comparable"])
        self.assertLess(a["baseline_check"]["vehicles_abs_diff"], 1e-9)
        self.assertEqual(a["substeps"]["base_dt_prime_s"], 5.0)
        self.assertEqual([x["dt_prime_s"] for x in a["r1_sequence"]], [5.0, 2.5, 1.25, 0.625])
        conv = a["convergence_offline"]
        self.assertGreater(conv["E_TRF_richardson_p1"], 0.0)
        self.assertTrue(conv["inv03"]["ok"])
        self.assertFalse(conv["inv03"]["detail"]["claim_E_below_total"])  # chưa có HYD/PWR/POP/ghép

    def test_step_gate_module_flags_an_unstable_substep_choice(self):
        a = self.run_module("step_gate", {"step_gate": {"base_m": 5, "convergence": False}}, duration_minutes=20)
        self.assertFalse(a["manifest"]["clean_run"])
        self.assertGreaterEqual(a["manifest"]["rollbacks"]["R1"], 1)
        self.assertFalse(a["baseline_check"]["comparable"])
        self.assertAlmostEqual(a["manifest"]["max_residual_by_inv"]["INV-02"], 1.112, places=9)

    def test_step_gate_module_rejects_bad_parameters(self):
        out = analysis.run_analysis({"scenario": scenario(), "modules": ["step_gate"],
                                     "params": {"step_gate": {"base_m": 0}}})
        self.assertIn("step_gate", out["module_errors"])

    def test_junction_control_module(self):
        a = self.run_module("junction_control", {"junction_control": {"n_cycles": 4}})
        self.assertAlmostEqual(a["gamma_example_explicit_25_30"], 0.4)
        self.assertEqual(len(a["signal_comparison"]["average"]["discharge_at_cycle_ends_pcu"]), 4)
        self.assertAlmostEqual(
            sum(x["beta"] for x in a["ptt"]["beta"] if x["from"] == "a1") + a["ptt"]["beta_sink"][0]["beta"], 1.0)

    def test_modules_are_registered_everywhere(self):
        for name in ("step_gate", "junction_control"):
            self.assertIn(name, analysis.VALID_MODULES)
            self.assertIn(name, analysis._MODULE_FUNCS)


if __name__ == "__main__":
    unittest.main()
