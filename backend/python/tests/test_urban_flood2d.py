import math
import unittest

import analysis
import hydrology
import shallowwater
from urban_flood2d import simulate_urban_flood_2d


class UrbanFlood2DTests(unittest.TestCase):
    def test_local_inertial_lake_at_rest_over_variable_bed(self):
        nx, ny = 6, 5
        bed = [0.04 * i + 0.015 * j for j in range(ny) for i in range(nx)]
        initial = [1.2 - z for z in bed]
        out = simulate_urban_flood_2d(
            nx=nx, ny=ny, dx_m=10.0, dy_m=12.0,
            bed_elevation_m=bed, initial_depth_m=initial,
            t_end_s=30.0, sample_every_steps=2,
        )
        self.assertEqual(out["time"]["actual_end_s"], 30.0)
        for actual, expected in zip(out["final_depths_m"], initial):
            self.assertAlmostEqual(actual, expected, places=7)
        self.assertLess(max(abs(v) for v in out["velocity_mps"]), 1e-10)
        self.assertAlmostEqual(out["mass_balance_error_m3"], 0.0, delta=1e-9)

    def test_diffusive_wave_lake_at_rest_over_variable_bed_is_stationary(self):
        nx, ny = 6, 5
        bed = [0.04 * i + 0.015 * j for j in range(ny) for i in range(nx)]
        initial = [1.2 - z for z in bed]
        out = simulate_urban_flood_2d(
            nx=nx, ny=ny, dx_m=10.0, dy_m=12.0,
            bed_elevation_m=bed, initial_depth_m=initial,
            method="diffusive_wave", t_end_s=30.0, sample_every_steps=2,
        )
        for actual, expected in zip(out["final_depths_m"], initial):
            self.assertAlmostEqual(actual, expected, places=7)
        self.assertLess(max(out["velocity_mps"]), 1e-10)
        self.assertAlmostEqual(out["mass_balance_error_m3"], 0.0, delta=1e-9)

    def test_supercritical_state_is_flagged_outside_model_validity(self):
        out = simulate_urban_flood_2d(
            nx=3, ny=3, dx_m=2.0, dy_m=2.0,
            initial_depth_m=[0.1, 0.001, 0.001, 0.1, 0.001, 0.001, 0.1, 0.001, 0.001],
            t_end_s=0.5, sample_every_steps=1,
        )
        self.assertGreaterEqual(out["max_froude_observed"], 1.0)
        self.assertEqual(out["validity"]["status"], "outside_model_validity")
        self.assertFalse(out["validity"]["subcritical_check"])

    def test_scs_cn_runoff_source_and_mass_balance(self):
        nx, ny, dx, dy = 4, 3, 20.0, 15.0
        area = dx * dy
        out = simulate_urban_flood_2d(
            nx=nx, ny=ny, dx_m=dx, dy_m=dy,
            rainfall_mm_per_hour=100.0, curve_number=90.0,
            t_end_s=3600.0, sample_every_steps=20,
        )
        expected_runoff_mm = hydrology.scs_cn_runoff_mm(100.0, 90.0)
        expected_volume = nx * ny * area * expected_runoff_mm / 1000.0
        self.assertAlmostEqual(out["cumulative_runoff_m3"], expected_volume, delta=1e-7)
        self.assertAlmostEqual(out["final_volume_m3"], expected_volume, delta=1e-7)
        self.assertLess(abs(out["mass_balance_error_m3"]), 1e-8)

    def test_drainage_and_post_rain_infiltration_are_accounted_as_sinks(self):
        out = simulate_urban_flood_2d(
            nx=3, ny=3, dx_m=10.0, dy_m=10.0,
            initial_depth_m=0.05,
            drainage_capacity_m3_s=0.01,
            post_rain_infiltration_mm_per_hour=1.0,
            t_end_s=10.0,
        )
        self.assertGreater(out["cumulative_drainage_m3"], 0.0)
        self.assertGreater(out["cumulative_infiltration_m3"], 0.0)
        self.assertLess(out["final_volume_m3"], out["initial_volume_m3"])
        self.assertLess(abs(out["mass_balance_error_m3"]), 1e-8)

    def test_pump_hysteresis_and_pump_volume(self):
        out = simulate_urban_flood_2d(
            nx=2, ny=2, dx_m=10.0, dy_m=10.0,
            initial_depth_m=0.05,
            pump_stations=[{
                "id": "p1", "cell_index": 0, "max_flow_m3_s": 0.01,
                "h_on_m": 0.03, "h_off_m": 0.01,
            }],
            t_end_s=5.0,
        )
        self.assertGreater(out["cumulative_pumped_m3"], 0.0)
        self.assertTrue(out["pump_states"][0]["active"])
        self.assertLess(abs(out["mass_balance_error_m3"]), 1e-8)

    def test_diffusive_wave_conserves_and_smooths_a_pulse(self):
        initial = [0.0] * 49
        initial[24] = 0.3
        out = simulate_urban_flood_2d(
            nx=7, ny=7, dx_m=10.0, dy_m=10.0,
            initial_depth_m=initial,
            method="diffusive_wave", t_end_s=2.0,
            sample_every_steps=1,
        )
        self.assertLess(out["max_depth_final_m"], 0.3)
        self.assertAlmostEqual(out["final_volume_m3"], out["initial_volume_m3"], delta=1e-8)
        self.assertGreater(out["time"]["steps"], 1)

    def test_grid_order_and_snapshot_time_contract(self):
        out = simulate_urban_flood_2d(
            nx=3, ny=2, dx_m=4.0, dy_m=5.0,
            bed_elevation_m=[0, 1, 2, 3, 4, 5],
            initial_depth_m=[0, 0, 0, 0, 0, 0],
            t_end_s=3.7, sample_every_steps=1,
        )
        self.assertEqual(out["grid"]["cell_order"], "row-major-yx")
        self.assertEqual(len(out["final_depths_m"]), 6)
        self.assertEqual(out["snapshots"][-1]["t_s"], 3.7)
        self.assertEqual(len(out["snapshots"][-1]["depths_m"]), 6)


    def test_time_varying_rainfall_is_applied_at_minute_boundaries(self):
        out = simulate_urban_flood_2d(
            nx=2, ny=2, dx_m=10.0, dy_m=10.0,
            rainfall_mm_per_hour=0.0,
            rainfall_time_series_mm_per_hour=[60.0, 0.0],
            curve_number=100.0,
            t_end_s=120.0,
            method="diffusive_wave",
            sample_every_steps=1,
        )
        expected = 4 * 100.0 * hydrology.scs_cn_runoff_mm(1.0, 100.0) / 1000.0
        self.assertAlmostEqual(out["cumulative_runoff_m3"], expected, delta=1e-8)
        self.assertEqual(out["time"]["actual_end_s"], 120.0)

    def test_manning_drainage_pipe_capacity_and_mass_balance(self):
        out = simulate_urban_flood_2d(
            nx=2, ny=2, dx_m=10.0, dy_m=10.0,
            initial_depth_m=0.1,
            drainage_pipes=[{
                "id": "pipe-a", "cell_index": 0,
                "diameter_m": 0.2, "manning_n": 0.013, "slope": 0.002,
                "capacity_factor": 0.5,
            }],
            t_end_s=1.0,
        )
        self.assertGreater(out["drainage_pipes"][0]["effective_capacity_m3_s"], 0.0)
        self.assertGreater(out["cumulative_drainage_m3"], 0.0)
        self.assertLess(abs(out["mass_balance_error_m3"]), 1e-8)

    def test_pump_power_and_energy_use_hydraulic_power_equation(self):
        out = simulate_urban_flood_2d(
            nx=2, ny=2, dx_m=10.0, dy_m=10.0,
            initial_depth_m=0.05,
            pump_stations=[{
                "id": "p-power", "cell_index": 0, "max_flow_m3_s": 0.01,
                "h_on_m": 0.03, "h_off_m": 0.01,
                "head_m": 5.0, "efficiency": 0.6,
            }],
            t_end_s=2.0,
        )
        pump = out["pump_states"][0]
        self.assertGreater(pump["cumulative_energy_j"], 0.0)
        self.assertAlmostEqual(out["pump_energy_j"]["p-power"], pump["cumulative_energy_j"])

    def test_local_inertial_reports_subcritical_validity(self):
        out = simulate_urban_flood_2d(
            nx=3, ny=3, dx_m=10.0, dy_m=10.0,
            initial_depth_m=[0.01, 0.01, 0.01, 0.01, 0.1, 0.01, 0.01, 0.01, 0.01],
            t_end_s=0.1,
        )
        self.assertIn("max_froude_final", out["validity"])
        self.assertGreaterEqual(out["validity"]["max_froude_final"], 0.0)


    def test_analysis_urban_flood2d_inherits_idf_alternating_block_rainfall(self):
        scenario = {
            "seed": 1,
            "duration_minutes": 5,
            "demand_pcu_per_hour": 500,
            "closed_link_id": None,
            "demand_reduction_percent": 0,
            "rainfall_intensity_mm_per_hour": 0,
            "curve_number": 100,
            "rainfall_profile": "idf_alternating_block",
            "idf_parameters": {"a": 300.0, "b": 0.2, "c": 0.9, "block_minutes": 1},
            "couple_flood_to_traffic": False,
            "edge_depth_mode": "max",
            "enable_pumps": False,
        }
        request = {
            "scenario": scenario,
            "modules": ["urban_flood2d"],
            "params": {"urban_flood2d": {"nx": 2, "ny": 2, "sample_every_steps": 20}},
        }
        result = analysis.run_analysis(request)
        model = result["analyses"]["urban_flood2d"]
        expected_depths = hydrology.alternating_block_storm(300.0, 0.2, 0.9, 5, 1)
        expected_rates = [depth * 60.0 for depth in expected_depths]
        self.assertEqual(model["rainfall_forcing"]["mode"], "per_minute_series")
        self.assertEqual(model["rainfall_forcing"]["rate_mm_per_hour"], expected_rates)
        self.assertAlmostEqual(
            model["cumulative_runoff_m3"],
            4 * 30.0 * 30.0 * hydrology.scs_cn_runoff_mm(math.fsum(expected_depths), 100.0) / 1000.0,
            delta=1e-6,
        )

    def test_invalid_grid_and_physical_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            simulate_urban_flood_2d(nx=2, ny=2, bed_elevation_m=[0, 1])
        with self.assertRaises(ValueError):
            simulate_urban_flood_2d(nx=2, ny=2, curve_number=101)
        with self.assertRaises(ValueError):
            simulate_urban_flood_2d(nx=2, ny=2, manning_n=0)
        with self.assertRaises(ValueError):
            simulate_urban_flood_2d(nx=2, ny=2, method="full-navier-stokes")

    def test_analysis_endpoint_exposes_urban_flood_solver(self):
        scenario = {
            "seed": 1,
            "duration_minutes": 5,
            "demand_pcu_per_hour": 500,
            "closed_link_id": None,
            "demand_reduction_percent": 0,
            "rainfall_intensity_mm_per_hour": 80,
            "curve_number": 90,
            "rainfall_profile": "uniform",
            "idf_parameters": None,
            "couple_flood_to_traffic": False,
            "edge_depth_mode": "max",
            "enable_pumps": False,
        }
        request = {
            "scenario": scenario,
            "modules": ["urban_flood2d"],
            "params": {"urban_flood2d": {"nx": 4, "ny": 4, "t_end_s": 5.0}},
        }
        result = analysis.run_analysis(request)
        model = result["analyses"]["urban_flood2d"]
        self.assertEqual(model["grid"]["nx"], 4)
        self.assertIn("depths_m", model["snapshots"][-1])
        self.assertNotIn("urban_flood2d", result["module_errors"])


class ShallowWater1DWellBalancedTests(unittest.TestCase):
    def test_lake_at_rest_over_nonflat_bed_is_stationary(self):
        bed = [0.0, 0.1, 0.25, 0.15, 0.05, 0.0]
        depth = [1.0 - z for z in bed]
        next_h, next_q = shallowwater.rusanov_step(
            depth, [0.0] * len(depth), dx=10.0, dt=0.5, bed=bed
        )
        for actual, expected in zip(next_h, depth):
            self.assertAlmostEqual(actual, expected, places=12)
        self.assertTrue(all(abs(v) < 1e-12 for v in next_q))

    def test_dam_break_uses_adaptive_step_and_conserves(self):
        out = shallowwater.simulate_dam_break(nx=48, t_end=7.3, sample_every=3)
        self.assertEqual(out["time"]["actual_end_s"], 7.3)
        self.assertLess(out["mass_error_rel"], 1e-10)
        self.assertGreater(out["time"]["steps"], 1)
        self.assertTrue(all(v >= 0 for v in out["final_depths_m"]))


if __name__ == "__main__":
    unittest.main()
