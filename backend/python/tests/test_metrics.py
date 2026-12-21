import unittest

from metrics import (
    geh_link,
    geh_report,
    mape,
    mean_bias,
    nash_sutcliffe,
    rmse,
    sensitivity_analysis,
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


if __name__ == "__main__":
    unittest.main()
