import unittest

from hydrology import (
    PumpStation,
    alternating_block_storm,
    full_pipe_manning_flow,
    golden_three_cell_storm,
    mixed_scs_cn_runoff_increment_mm,
    pump_power_w,
    run_flood_lite,
    scs_cn_runoff_increment_mm,
    scs_cn_runoff_mm,
    steady_state_excess_depth_m,
)


class SCSCNTests(unittest.TestCase):
    def test_reference_runoff_values(self):
        expected = {
            98: 94.04,
            90: 72.63,
            70: 32.71,
            55: 12.83,
        }
        for curve_number, runoff in expected.items():
            with self.subTest(curve_number=curve_number):
                self.assertAlmostEqual(
                    scs_cn_runoff_mm(100, curve_number), runoff, delta=0.01
                )
        self.assertAlmostEqual(scs_cn_runoff_mm(310, 95), 294.5, delta=0.1)

    def test_runoff_is_monotone_and_increment_never_exceeds_rain(self):
        previous_rain = 0.0
        previous_runoff = 0.0
        for rain in [0.0, 1.0, 5.64, 10.0, 25.0, 100.0, 310.0]:
            runoff = scs_cn_runoff_mm(rain, 90)
            increment = scs_cn_runoff_increment_mm(previous_rain, rain, 90)
            self.assertGreaterEqual(runoff, previous_runoff)
            self.assertGreaterEqual(increment, 0)
            self.assertLessEqual(increment, rain - previous_rain + 1e-10)
            previous_rain = rain
            previous_runoff = runoff

    def test_initial_abstraction_delays_runoff_until_the_cn_threshold(self):
        self.assertEqual(scs_cn_runoff_mm(5, 90), 0)
        self.assertGreater(scs_cn_runoff_mm(6, 90), 0)

    def test_mixed_surface_runoff_averages_runoff_not_curve_number(self):
        runoff = mixed_scs_cn_runoff_increment_mm(
            0, 100, 0.7, 98, 70
        )
        self.assertAlmostEqual(runoff, 75.64, delta=0.02)

    def test_scs_cn_rejects_out_of_domain_parameters(self):
        with self.assertRaisesRegex(ValueError, "curve_number"):
            scs_cn_runoff_mm(20, 101)
        with self.assertRaisesRegex(ValueError, "[Cc]umulative rainfall"):
            scs_cn_runoff_increment_mm(5, 4, 90)


class HydrologyTests(unittest.TestCase):
    def test_alternating_block_profile_preserves_total_depth(self):
        rainfall = alternating_block_storm(1500, 15, 0.75, 60, 10)

        self.assertEqual(len(rainfall), 60)
        self.assertAlmostEqual(sum(rainfall), 58.86, delta=0.01)
        block_depths = [sum(rainfall[index : index + 10]) for index in range(0, 60, 10)]
        for actual, expected in zip(
            block_depths, [5.09, 8.42, 22.36, 12.39, 6.35, 4.25]
        ):
            self.assertAlmostEqual(actual, expected, delta=0.01)

    def test_documented_three_cell_flood_golden_case(self):
        result = run_flood_lite(
            0,
            90,
            curve_number=90,
            rainfall_depths_mm_per_step=golden_three_cell_storm(),
        )

        self.assertAlmostEqual(result["cumulative_runoff_volume_m3"], 93.8810, delta=0.001)
        self.assertAlmostEqual(result["cumulative_drainage_volume_m3"], 34.8818, delta=0.00005)
        self.assertAlmostEqual(result["cumulative_boundary_outflow_m3"], 11.3274, delta=0.00005)
        self.assertAlmostEqual(result["final_storage_volume_m3"], 47.6718, delta=0.00005)
        self.assertAlmostEqual(result["series"][9]["storage_volume_m3"], 0.0, delta=0.001)
        self.assertAlmostEqual(result["peak_depths_by_cell_m"]["hyd-03"], 0.0533, delta=0.00005)
        checkpoints = {
            9: [0.0, 0.0, 0.0],
            29: [10.199, 11.279, 12.845],
            59: [8.573, 11.175, 47.964],
            89: [2.814, 3.986, 40.871],
        }
        for index, expected_volumes in checkpoints.items():
            actual_volumes = [
                depth * 900 for depth in result["series"][index]["depths_m"]
            ]
            for actual, expected in zip(actual_volumes, expected_volumes):
                self.assertAlmostEqual(actual, expected, delta=0.0005)
        self.assertLessEqual(abs(result["mass_balance_error_m3"]), 1e-9)

    def test_no_rain_produces_no_runoff_or_flooding(self):
        result = run_flood_lite(0, 30)

        self.assertEqual(result["cumulative_runoff_volume_m3"], 0)
        self.assertEqual(result["max_depth_m"], 0)
        self.assertEqual(result["final_storage_volume_m3"], 0)

    def test_manning_full_pipe_reference(self):
        velocity, discharge = full_pipe_manning_flow(1.0, 0.013, 0.002)

        self.assertAlmostEqual(velocity, 1.365, delta=0.001)
        self.assertAlmostEqual(discharge, 1.0722, delta=0.001)

    def test_pump_power_and_steady_state_manning_reference(self):
        # Section 7.6: q=0.5 m3/s, H=5 m, eta=0.6 -> ~40.9 kW
        power_kw = pump_power_w(0.5, 5.0, 0.6) / 1000.0
        self.assertAlmostEqual(power_kw, 40.875, delta=0.01)

        # Section 7.4: steady-state h_ex = (n*Q / (w*sqrt(S)))^(3/5)
        h_ex = steady_state_excess_depth_m(0.05, 30.0, 0.03, 0.001)
        self.assertAlmostEqual(
            (30.0 / 0.03) * (h_ex ** (5 / 3)) * (0.001 ** 0.5),
            0.05,
            delta=1e-9,
        )

    def test_pump_hysteresis_reduces_peak_depth_and_conserves_volume(self):
        no_pump = run_flood_lite(
            0,
            90,
            curve_number=90,
            rainfall_depths_mm_per_step=golden_three_cell_storm(),
            enable_pumps=False,
        )
        with_pump = run_flood_lite(
            0,
            90,
            curve_number=90,
            rainfall_depths_mm_per_step=golden_three_cell_storm(),
            enable_pumps=True,
        )

        self.assertFalse(no_pump["pumping_enabled"])
        self.assertTrue(with_pump["pumping_enabled"])
        self.assertGreater(with_pump["cumulative_pumped_volume_m3"], 0.0)
        self.assertGreater(with_pump["pump_energy_kwh"], 0.0)
        self.assertLess(with_pump["max_depth_m"], no_pump["max_depth_m"])
        self.assertLessEqual(abs(with_pump["mass_balance_error_m3"]), 1e-9)

        # Verify hysteresis rejects invalid thresholds (h_on <= h_off)
        with self.assertRaisesRegex(ValueError, "hysteresis"):
            run_flood_lite(
                60,
                15,
                pumps=[
                    PumpStation(
                        id="bad-pump",
                        cell_index=2,
                        max_flow_m3_per_s=0.005,
                        h_on_m=0.02,
                        h_off_m=0.03,
                    )
                ],
            )
        with self.assertRaisesRegex(ValueError, "initially_active"):
            run_flood_lite(
                60,
                15,
                pumps=[
                    PumpStation(
                        id="invalid-state",
                        cell_index=2,
                        max_flow_m3_per_s=0.005,
                        h_on_m=0.03,
                        h_off_m=0.01,
                        initially_active="false",
                    )
                ],
            )
        with self.assertRaisesRegex(ValueError, "enable_pumps"):
            run_flood_lite(60, 15, enable_pumps=1)


if __name__ == "__main__":
    unittest.main()
