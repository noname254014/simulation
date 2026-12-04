import unittest

from flood2d import simulate_diffusion, steady_state_excess_check


class Flood2DTests(unittest.TestCase):
    def test_diffusion_smooths_pulse_and_conserves_without_losses(self):
        grid = [[0.0] * 5 for _ in range(5)]
        grid[2][2] = 1.0
        result = simulate_diffusion(
            grid,
            cell_size_m=10.0,
            diffusion_m2_per_s=1.0,
            time_step_s=1.0,
            duration_s=10.0,
            record_every=5,
        )
        snaps = result["snapshots"]
        self.assertGreater(len(snaps), 1)
        # Diffusion spreads the pulse: max depth decreases, neighbours wet.
        self.assertLess(snaps[-1]["max_depth_m"], snaps[0]["max_depth_m"])
        # No rain/loss: volume is conserved up to float error.
        self.assertAlmostEqual(
            result["final_volume_m3"], result["initial_volume_m3"], places=6
        )

    def test_rain_adds_volume_and_infiltration_removes(self):
        grid = [[0.0] * 3 for _ in range(3)]
        wet = simulate_diffusion(
            grid,
            cell_size_m=10.0,
            diffusion_m2_per_s=0.0,
            time_step_s=1.0,
            duration_s=10.0,
            rainfall_m_per_s=0.001,
        )
        self.assertGreater(wet["final_volume_m3"], 0.0)
        dry = simulate_diffusion(
            grid,
            cell_size_m=10.0,
            diffusion_m2_per_s=0.0,
            time_step_s=1.0,
            duration_s=10.0,
            rainfall_m_per_s=0.001,
            infiltration_m_per_s=0.01,
        )
        # Infiltration (0.01 m/s) exceeds rain (0.001 m/s): no positive depth.
        self.assertEqual(dry["final_volume_m3"], 0.0)

    def test_unstable_step_rejected(self):
        with self.assertRaises(ValueError):
            simulate_diffusion(
                [[0.0]],
                cell_size_m=1.0,
                diffusion_m2_per_s=1.0,
                time_step_s=1.0,
                duration_s=1.0,
            )

    def test_steady_state_check(self):
        stats = steady_state_excess_check([[0.0, 0.5], [0.0, 0.0]])
        self.assertAlmostEqual(stats["wet_fraction"], 0.25)


if __name__ == "__main__":
    unittest.main()
