import unittest

import metrics
from metrics import (
    geh_link,
    geh_report,
    harmonic_mean_speed,
    inundation_scores,
    kge,
    mape,
    mean_bias,
    nash_sutcliffe,
    pbias,
    peak_errors,
    rmse,
    rsr,
    sensitivity_analysis,
    wmape,
)


class MetricsTests(unittest.TestCase):
    def test_rmse_and_bias(self):
        self.assertAlmostEqual(rmse([1, 2, 3], [1, 2, 4]), (0 + 0 + 1) ** 0.5 / (3 ** 0.5))
        self.assertAlmostEqual(mean_bias([1, 2, 3], [2, 2, 4]), (1 + 0 + 1) / 3)

    def test_mape_skips_near_zero_reference(self):
        self.assertAlmostEqual(mape([10, 0.0, 20], [11, 5.0, 18]), (0.1 + 0.1) / 2)

    def test_nash_sutcliffe_perfect_and_constant(self):
        self.assertAlmostEqual(nash_sutcliffe([1, 2, 3], [1, 2, 3]), 1.0)
        with self.assertRaises(ValueError):
            nash_sutcliffe([2, 2, 2], [1, 2, 3])

    def test_geh_link_values(self):
        self.assertEqual(geh_link(0, 0), 0.0)
        self.assertAlmostEqual(geh_link(100, 100), 0.0)
        self.assertGreater(geh_link(100, 200), 5.0)

    def test_geh_report_acceptance_rule(self):
        obs = [100.0] * 20
        sim = [100.0] * 18 + [200.0, 200.0]
        report = geh_report(obs, sim)
        self.assertTrue(report["meets_85_percent_rule"])
        self.assertAlmostEqual(report["passing_fraction"], 0.9)

    def test_sensitivity_analysis_ranking(self):
        def evaluate(params):
            return params["a"] * 2.0 + params["b"]

        rows = sensitivity_analysis({"a": 1.0, "b": 10.0}, evaluate)
        self.assertEqual(rows[0]["parameter"], "a")
        self.assertGreater(rows[0]["absolute_sensitivity"], rows[1]["absolute_sensitivity"])

    def test_mismatched_lengths_rejected(self):
        with self.assertRaises(ValueError):
            rmse([1, 2], [1])

    def test_wmape_spec_example(self):
        obs = [10.0, 12.0, 15.0, 20.0]
        sim = [11.0, 11.0, 17.0, 18.0]
        self.assertAlmostEqual(wmape(obs, sim), 100.0 * (1 + 1 + 2 + 2) / 57.0, places=6)

    def test_pbias_rs_rsr_kge_spec_depth_series(self):
        y = [0.12, 0.30, 0.45, 0.20, 0.55, 0.08, 0.38, 0.25]
        yh = [0.15, 0.26, 0.50, 0.22, 0.42, 0.10, 0.35, 0.31]
        self.assertAlmostEqual(pbias(y, yh), 0.86, places=2)
        self.assertAlmostEqual(rsr(y, yh), 0.3844, places=4)
        self.assertAlmostEqual(kge(y, y), 1.0, places=9)

    def test_peak_errors(self):
        obs = [0.1, 0.5, 0.3]
        sim = [0.2, 0.4, 0.6]
        r = peak_errors(obs, sim, dt=60.0)
        self.assertAlmostEqual(r["dh_peak"], 0.1, places=6)
        self.assertAlmostEqual(r["dt_peak_s"], 60.0, places=6)

    def test_inundation_scores_spec_example(self):
        obs = [1] * 12 + [0] * 4
        sim = [1] * 9 + [0] * 3 + [1] * 4
        r = inundation_scores(obs, sim)
        self.assertEqual(r["hits"], 9)
        self.assertEqual(r["misses"], 3)
        self.assertEqual(r["false_alarms"], 4)
        self.assertAlmostEqual(r["pod"], 0.75, places=6)
        self.assertAlmostEqual(r["far"], 0.3077, places=4)
        self.assertAlmostEqual(r["csi"], 0.5625, places=6)

    def test_harmonic_mean_speed(self):
        # n=3, speeds 10/20/40 -> 3/(0.1+0.05+0.025)=17.142857
        self.assertAlmostEqual(harmonic_mean_speed([10.0, 20.0, 40.0]), 120.0 / 7.0, places=6)


if __name__ == "__main__":
    unittest.main()
