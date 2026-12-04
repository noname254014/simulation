"""Batch-7 tests: deeper invariant checks + Li-ion battery model (§9, §13)."""

import unittest

import invariants
import powergrid
from simulator import run_scenario


def _scenario(**overrides):
    request = {
        "seed": 2026,
        "duration_minutes": 30,
        "demand_pcu_per_hour": 3600,
        "closed_link_id": None,
        "demand_reduction_percent": 15,
    }
    request.update(overrides)
    return request


class TestDemandPartition(unittest.TestCase):
    def test_partition_ok(self):
        r = invariants.check_demand_partition(100.0, 70.0, 30.0)
        self.assertTrue(r["ok"])

    def test_partition_fail(self):
        r = invariants.check_demand_partition(100.0, 70.0, 20.0)
        self.assertFalse(r["ok"])

    def test_run_metrics_partition(self):
        run = run_scenario(_scenario())
        m = run["baseline"]["metrics"]
        r = invariants.check_demand_partition(
            m["requested_pcu"], m["entered_pcu"], m["origin_queue_pcu"]
        )
        self.assertTrue(r["ok"], r)


class TestSeriesSpeedBounds(unittest.TestCase):
    def test_within_bounds(self):
        series = [
            {"minute": 1.0, "average_speed_kmh": 50.0},
            {"minute": 2.0, "average_speed_kmh": 0.0},
        ]
        r = invariants.check_series_speed_bounds(series, 120.0)
        self.assertTrue(r["ok"])

    def test_violation(self):
        series = [{"minute": 1.0, "average_speed_kmh": 500.0}]
        r = invariants.check_series_speed_bounds(series, 120.0)
        self.assertFalse(r["ok"])

    def test_run_series_ok(self):
        run = run_scenario(_scenario())
        extras = invariants.check_run_extras(run)
        self.assertIn("series_speed_bounds", extras["checks"])
        self.assertTrue(extras["checks"]["series_speed_bounds"]["ok"])
        self.assertIn("demand_partition", extras["checks"])
        self.assertTrue(extras["checks"]["demand_partition"]["ok"])


class TestFloodSeriesConsistency(unittest.TestCase):
    def test_storage_depth_area_consistency(self):
        run = run_scenario(
            _scenario(
                duration_minutes=30,
                rainfall_intensity_mm_per_hour=40,
                enable_pumps=True,
            )
        )
        flood = run["flood_lite"]
        r = invariants.check_flood_series_consistency(flood)
        self.assertTrue(r["ok"], r)
        self.assertTrue(r["areas_used"])

    def test_runoff_never_exceeds_rain(self):
        run = run_scenario(
            _scenario(
                duration_minutes=60,
                rainfall_profile="idf_alternating_block",
                idf_parameters={"a": 1500.0, "b": 15.0, "c": 0.75, "block_minutes": 10},
            )
        )
        r = invariants.check_flood_series_consistency(run["flood_lite"])
        self.assertTrue(r["ok"], r)
        self.assertIsNotNone(r["cumulative_rain_volume_m3"])
        self.assertLessEqual(
            r["cumulative_runoff_m3"], r["cumulative_rain_volume_m3"] + 1e-6
        )

    def test_bad_storage_detected(self):
        flood = {
            "series": [
                {
                    "minute": 1.0,
                    "rainfall_depth_mm": 1.0,
                    "runoff_volume_m3": 0.1,
                    "storage_volume_m3": 999.0,
                    "depths_m": [0.01, 0.01, 0.01],
                }
            ]
        }
        r = invariants.check_flood_series_consistency(flood, cell_areas_m2=[900.0] * 3)
        self.assertFalse(r["ok"])


class TestReplayIdentical(unittest.TestCase):
    def test_same_inputs_identical(self):
        a = run_scenario(_scenario())
        b = run_scenario(_scenario())
        r = invariants.check_replay_identical(a, b)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["sha_a"], r["sha_b"])

    def test_different_seed_differs(self):
        a = run_scenario(_scenario(seed=1))
        b = run_scenario(_scenario(seed=2))
        r = invariants.check_replay_identical(a, b)
        self.assertFalse(r["ok"])


class TestLiIonBattery(unittest.TestCase):
    def test_ocv_table_values(self):
        self.assertAlmostEqual(powergrid.liion_ocv_v(0.0), 3.00)
        self.assertAlmostEqual(powergrid.liion_ocv_v(0.4), 3.72)
        self.assertAlmostEqual(powergrid.liion_ocv_v(0.6), 3.78)
        self.assertAlmostEqual(powergrid.liion_ocv_v(1.0), 4.20)
        # clamp out-of-range
        self.assertAlmostEqual(powergrid.liion_ocv_v(1.5), 4.20)
        self.assertAlmostEqual(powergrid.liion_ocv_v(-0.5), 3.00)

    def test_ocv_interpolation(self):
        # midpoint between (0.4,3.72) and (0.6,3.78) -> 3.75
        self.assertAlmostEqual(powergrid.liion_ocv_v(0.5), 3.75, places=6)

    def test_discharge_1c_runtime(self):
        # 5 Ah cell, 5 A = 1C discharge for 60 steps of 1 min -> soc ~0
        sim = powergrid.liion_battery_simulate(
            [5.0] * 60,
            capacity_ah=5.0,
            r0_ohm=0.05,
            dt_h=1.0 / 60.0,
            soc0=1.0,
        )
        self.assertLessEqual(sim["final_soc"], 0.02)
        self.assertGreater(sim["discharge_energy_wh"], 0.0)
        # terminal voltage below OCV during discharge
        v_ok = [s for s in sim["steps"] if s["status"] == "ok"]
        self.assertTrue(all(s["v_terminal"] < s["v_ocv"] for s in v_ok))

    def test_charge_increases_soc(self):
        sim = powergrid.liion_battery_simulate(
            [-2.0] * 30,
            capacity_ah=5.0,
            soc0=0.5,
            dt_h=1.0 / 60.0,
        )
        self.assertGreater(sim["final_soc"], 0.5)
        # charge terminal voltage above OCV
        v_ok = [s for s in sim["steps"] if s["status"] == "ok"]
        self.assertTrue(all(s["v_terminal"] > s["v_ocv"] for s in v_ok))

    def test_c_rate_limit(self):
        # demand 100 A on a 5 Ah cell with c_rate_max=1 -> clipped to 5 A
        sim = powergrid.liion_battery_simulate(
            [100.0],
            capacity_ah=5.0,
            c_rate_max=1.0,
            dt_h=0.1,
        )
        self.assertAlmostEqual(sim["steps"][0]["current_a"], 5.0)

    def test_voltage_cutoff(self):
        # huge resistance forces terminal voltage below v_min quickly
        sim = powergrid.liion_battery_simulate(
            [1.0] * 10,
            capacity_ah=5.0,
            r0_ohm=10.0,
            v_min_v=2.5,
            dt_h=1.0,
        )
        self.assertIsNotNone(sim["cutoff_at"])
        self.assertEqual(sim["cutoff_reason"], "voltage")

    def test_roundtrip_cycle(self):
        # partial charge then discharge without hitting voltage/soc cutoffs
        sim = powergrid.liion_battery_simulate(
            [-1.0] * 10 + [1.0] * 10,
            capacity_ah=5.0,
            soc0=0.3,
            dt_h=0.2,
            eta_coulombic=0.99,
        )
        self.assertIsNotNone(sim["roundtrip_efficiency"])
        self.assertGreater(sim["roundtrip_efficiency"], 0.0)
        self.assertLessEqual(sim["final_soc"], 1.0)
        self.assertGreaterEqual(sim["final_soc"], 0.0)

    def test_thevenin_rc_matches_spec_example(self):
        # spec 9.6 (C): R0=0.010, R1=0.015, C1=2000 -> tau=30 s,
        # I=10 A: V1(t)=0.15*(1-exp(-t/30)) -> 10s:0.04252, 30s:0.09482,
        # 60s:0.12970, 300s:0.14999
        sim = powergrid.liion_thevenin_simulate(
            [10.0] * 30, q_n_ah=50.0, r0_ohm=0.010, r1_ohm=0.015,
            c1_f=2000.0, dt_s=10.0, soc0=0.9,
        )
        v1 = [s["v1_v"] for s in sim["steps"]]
        self.assertAlmostEqual(v1[0], 0.04252, places=4)    # t=10 s
        self.assertAlmostEqual(v1[2], 0.09482, places=4)    # t=30 s
        self.assertAlmostEqual(v1[5], 0.12970, places=4)    # t=60 s
        self.assertAlmostEqual(sim["tau_s"], 30.0, places=6)
        # coulomb: 10 A for 5 min from SoC 0.9 -> 0.9 - 10*300/(3600*50)
        self.assertAlmostEqual(sim["final_soc"], 0.883333, places=5)

    def test_thevenin_coulomb_30min(self):
        # spec: 10 A for 30 min from SoC=0.9 -> 0.8000
        sim = powergrid.liion_thevenin_simulate(
            [10.0] * 180, q_n_ah=50.0, r0_ohm=0.010, r1_ohm=0.015,
            c1_f=2000.0, dt_s=10.0, soc0=0.9,
        )
        self.assertAlmostEqual(sim["final_soc"], 0.8, places=6)


if __name__ == "__main__":
    unittest.main()
