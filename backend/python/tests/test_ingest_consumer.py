"""Batch-11 tests: custom_series rainfall profile + ingest->simulator consumer."""

import tempfile
import unittest
from pathlib import Path

import ingest
import simulator
from contracts import validate_scenario_request


def _base(**over):
    sc = {
        "seed": 7,
        "duration_minutes": 10,
        "demand_pcu_per_hour": 1200,
        "rainfall_intensity_mm_per_hour": 0,
        "curve_number": 88,
        "rainfall_profile": "uniform",
        "enable_pumps": False,
        "couple_flood_to_traffic": False,
        "demand_reduction_percent": 0,
    }
    sc.update(over)
    return sc


class TestCustomSeriesContract(unittest.TestCase):
    def test_inline_series_accepted(self):
        out = validate_scenario_request(
            _base(rainfall_profile="custom_series", rainfall_series=[1.0] * 10),
            {"edge-01"},
        )
        self.assertEqual(out["rainfall_series"], [1.0] * 10)
        self.assertIsNone(out["rainfall_ingest_id"])

    def test_ingest_id_accepted(self):
        out = validate_scenario_request(
            _base(rainfall_profile="custom_series", rainfall_ingest_id="a" * 16),
            {"edge-01"},
        )
        self.assertEqual(out["rainfall_ingest_id"], "a" * 16)

    def test_both_sources_rejected(self):
        with self.assertRaises(ValueError):
            validate_scenario_request(
                _base(
                    rainfall_profile="custom_series",
                    rainfall_series=[0.0] * 10,
                    rainfall_ingest_id="a" * 16,
                ),
                {"edge-01"},
            )

    def test_no_source_rejected(self):
        with self.assertRaises(ValueError):
            validate_scenario_request(
                _base(rainfall_profile="custom_series"), {"edge-01"}
            )

    def test_wrong_length_rejected(self):
        with self.assertRaises(ValueError):
            validate_scenario_request(
                _base(rainfall_profile="custom_series", rainfall_series=[1.0] * 9),
                {"edge-01"},
            )

    def test_negative_depth_rejected(self):
        with self.assertRaises(ValueError):
            validate_scenario_request(
                _base(
                    rainfall_profile="custom_series",
                    rainfall_series=[0.0] * 9 + [-0.5],
                ),
                {"edge-01"},
            )

    def test_series_on_uniform_rejected(self):
        with self.assertRaises(ValueError):
            validate_scenario_request(
                _base(rainfall_series=[1.0] * 10), {"edge-01"}
            )

    def test_idf_params_on_custom_rejected(self):
        with self.assertRaises(ValueError):
            validate_scenario_request(
                _base(
                    rainfall_profile="custom_series",
                    rainfall_series=[0.0] * 10,
                    idf_parameters={"a": 1, "b": 1, "c": 1, "block_minutes": 5},
                ),
                {"edge-01"},
            )


class TestMinuteDepths(unittest.TestCase):
    def _record(self, csv_text):
        return ingest.ingest_csv("precipitation_series", "s.csv", csv_text)

    def test_interpolation_and_zero_padding(self):
        rec = self._record("minute,depth_mm\n2,1.0\n4,3.0\n")
        depths = ingest.precipitation_to_minute_depths(rec, 6)
        self.assertEqual(len(depths), 6)
        self.assertEqual(depths[0], 0.0)  # before first sample
        self.assertAlmostEqual(depths[2], 1.0)
        self.assertAlmostEqual(depths[3], 2.0)  # midpoint interp
        self.assertAlmostEqual(depths[4], 3.0)
        self.assertEqual(depths[5], 0.0)  # after last sample

    def test_wrong_kind_rejected(self):
        rec = ingest.ingest_csv("generic_table", "t.csv", "a,b\n1,2\n")
        with self.assertRaises(ValueError):
            ingest.precipitation_to_minute_depths(rec, 5)


class TestSimulatorConsumer(unittest.TestCase):
    def test_inline_run(self):
        r = simulator.run_scenario(
            _base(
                rainfall_profile="custom_series",
                rainfall_series=[0.0] * 5 + [2.0] * 5,
            )
        )
        self.assertEqual(r["flood_lite"]["rainfall_profile"], "custom_series")
        self.assertEqual(r["flood_lite"]["rainfall_series_source"], "inline")
        self.assertAlmostEqual(r["flood_lite"]["total_rainfall_mm"], 10.0)
        depths = [p["rainfall_depth_mm"] for p in r["flood_lite"]["series"]]
        self.assertEqual(depths[:5], [0.0] * 5)
        self.assertTrue(all(d == 2.0 for d in depths[5:]))

    def test_ingest_id_run(self):
        csv_text = "minute,depth_mm\n0,0\n2,1.0\n4,3.0\n6,1.0\n8,0.5\n"
        rec = ingest.ingest_csv("precipitation_series", "storm.csv", csv_text)
        with tempfile.TemporaryDirectory() as td:
            inbox = Path(td)
            ingest.save_ingest(rec, inbox)
            orig = ingest.INBOX_DIR
            ingest.INBOX_DIR = inbox
            try:
                r = simulator.run_scenario(
                    _base(
                        rainfall_profile="custom_series",
                        rainfall_ingest_id=rec["ingest_id"],
                    )
                )
            finally:
                ingest.INBOX_DIR = orig
        self.assertEqual(
            r["flood_lite"]["rainfall_series_source"], f"ingest:{rec['ingest_id']}"
        )
        self.assertAlmostEqual(r["flood_lite"]["total_rainfall_mm"], 10.75)

    def test_missing_ingest_raises(self):
        with self.assertRaises(ValueError) as ctx:
            simulator.run_scenario(
                _base(
                    rainfall_profile="custom_series",
                    rainfall_ingest_id="0" * 16,
                )
            )
        self.assertIn("not found", str(ctx.exception))

    def test_wrong_kind_ingest_raises(self):
        rec = ingest.ingest_csv("generic_table", "t.csv", "a,b\n1,2\n")
        with tempfile.TemporaryDirectory() as td:
            inbox = Path(td)
            ingest.save_ingest(rec, inbox)
            orig = ingest.INBOX_DIR
            ingest.INBOX_DIR = inbox
            try:
                with self.assertRaises(ValueError) as ctx:
                    simulator.run_scenario(
                        _base(
                            rainfall_profile="custom_series",
                            rainfall_ingest_id=rec["ingest_id"],
                        )
                    )
            finally:
                ingest.INBOX_DIR = orig
        self.assertIn("unusable", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
