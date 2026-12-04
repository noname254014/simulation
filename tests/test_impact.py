import unittest

from impact import (
    ImpactFilterState,
    compute_link_impact_schedule,
    edge_depth_from_cells,
    raw_depth_impact_factors,
    step_impact_filter,
)


class ImpactModelTests(unittest.TestCase):
    def test_depth_impact_curves_match_documented_golden_table(self):
        # Section 8.2 verified table (C) with unverified placeholder parameters.
        expected = [
            (0.00, 1.0000, 1.0000),
            (0.05, 1.0000, 1.0000),
            (0.10, 0.8367, 0.8694),
            (0.15, 0.6122, 0.6898),
            (0.20, 0.3586, 0.4869),
            (0.30, 0.1778, 0.3423),
            (0.40, 0.0583, 0.2466),
            (0.50, 0.0000, 0.2000),
        ]
        for depth, exp_q, exp_v in expected:
            with self.subTest(depth=depth):
                phi_q, phi_v = raw_depth_impact_factors(depth)
                self.assertAlmostEqual(phi_q, exp_q, delta=0.0001)
                self.assertAlmostEqual(phi_v, exp_v, delta=0.0001)
                self.assertLessEqual(phi_q, phi_v)

    def test_raw_curves_are_monotone_and_bounded(self):
        prev_q, prev_v = 1.0, 1.0
        for millimeter in range(0, 701, 25):
            depth = millimeter / 1000.0
            phi_q, phi_v = raw_depth_impact_factors(depth)
            self.assertGreaterEqual(phi_q, 0.0)
            self.assertLessEqual(phi_q, phi_v)
            self.assertLessEqual(phi_v, 1.0)
            self.assertLessEqual(phi_q, prev_q)
            self.assertLessEqual(phi_v, prev_v)
            prev_q, prev_v = phi_q, phi_v

    def test_hysteresis_filter_matches_documented_sixteen_step_sequence(self):
        # Section 8.3 verified 16-step sequence (k = 0..15).
        depths = [
            0.00,
            0.10,
            0.25,
            0.40,
            0.45,
            0.30,
            0.20,
            0.12,
            0.08,
            0.04,
            0.02,
            0.00,
            0.00,
            0.00,
            0.00,
            0.00,
        ]
        expected = [
            (1.0000, True),
            (0.8367, True),
            (0.2682, True),
            (0.0583, True),
            (0.0292, False),
            (0.0292, False),
            (0.1292, False),
            (0.2292, True),
            (0.3292, True),
            (0.4292, True),
            (0.5292, True),
            (0.6292, True),
            (0.7292, True),
            (0.8292, True),
            (0.9292, True),
            (1.0000, True),
        ]
        state = ImpactFilterState()
        for step_index, (depth, (exp_phi, exp_passable)) in enumerate(
            zip(depths, expected)
        ):
            with self.subTest(step=step_index, depth=depth):
                step_out = step_impact_filter(state, depth)
                self.assertAlmostEqual(step_out["phi_q"], exp_phi, delta=0.0001)
                self.assertEqual(step_out["passable"], exp_passable)
                self.assertLessEqual(step_out["phi_q"], step_out["phi_v"])

    def test_schmitt_trigger_prevents_passable_flicker(self):
        state = ImpactFilterState()
        step_impact_filter(state, 0.45)  # closes link (phi_q ~ 0.0292 <= 0.05)
        self.assertFalse(state.passable)
        # Water recedes slightly so raw phi_q ~ 0.1778 (between phi_close=0.05 and phi_open=0.20)
        for _ in range(5):
            out = step_impact_filter(state, 0.30)
            self.assertFalse(out["passable"])

    def test_edge_depth_modes_and_unverified_validity_label(self):
        depths = {"hyd-01": 0.12, "hyd-02": 0.04}
        weights = (("hyd-01", 300.0), ("hyd-02", 300.0))
        self.assertAlmostEqual(
            edge_depth_from_cells(depths, weights, mode="max"), 0.12
        )
        self.assertAlmostEqual(
            edge_depth_from_cells(depths, weights, mode="length_weighted"), 0.08
        )

        schedule = compute_link_impact_schedule(
            [{"depths_m": [0.12, 0.04, 0.02]}],
            ("hyd-01", "hyd-02", "hyd-03"),
            ("edge-01", "edge-02", "edge-03", "edge-04"),
        )
        self.assertEqual(schedule["validity"]["status"], "unverified_placeholder")
        self.assertGreater(schedule["max_flooded_road_length_km"], 0.0)

    def test_edge_depth_ignores_cells_with_zero_overlap_and_rejects_bad_weights(self):
        depths = {"hyd-01": 0.01}
        self.assertAlmostEqual(
            edge_depth_from_cells(
                depths,
                (("hyd-01", 100.0), ("missing-zero-overlap-cell", 0.0)),
                mode="max",
            ),
            0.01,
        )
        with self.assertRaisesRegex(ValueError, "overlap_length"):
            edge_depth_from_cells(depths, (("hyd-01", -1.0),), mode="max")
        with self.assertRaisesRegex(ValueError, "Total overlap length"):
            edge_depth_from_cells(depths, (("hyd-01", 0.0),), mode="length_weighted")
        with self.assertRaisesRegex(ValueError, "Total overlap length"):
            edge_depth_from_cells(depths, (("hyd-01", 0.0),), mode="max")
        with self.assertRaisesRegex(ValueError, "overlap at least one"):
            edge_depth_from_cells(depths, (), mode="max")


if __name__ == "__main__":
    unittest.main()
