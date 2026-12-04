"""Batch-13 tests: probe_check analysis module (link_probe ingest consumer)."""

import tempfile
import unittest
from pathlib import Path

import analysis
import ingest
import simulator


def _scenario(**over):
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


def _probe_csv():
    rows = ["link_id,minute,speed_kmh"]
    for m in range(10):
        rows.append(f"edge-01,{m},30.0")
        rows.append(f"edge-02,{m},45.0")
    return "\n".join(rows) + "\n"


class TestProbeCheck(unittest.TestCase):
    def _run_analysis_with_probe(self, csv_text):
        rec = ingest.ingest_csv("link_probe", "probe.csv", csv_text)
        with tempfile.TemporaryDirectory() as td:
            inbox = Path(td)
            ingest.save_ingest(rec, inbox)
            orig = ingest.INBOX_DIR
            ingest.INBOX_DIR = inbox
            try:
                out = analysis.run_analysis(
                    {
                        "scenario": _scenario(),
                        "modules": ["probe_check"],
                        "params": {"probe": {"ingest_id": rec["ingest_id"]}},
                    }
                )
            finally:
                ingest.INBOX_DIR = orig
        return out, rec

    def test_probe_check_runs_and_reports(self):
        out, rec = self._run_analysis_with_probe(_probe_csv())
        self.assertEqual(out["module_errors"], {})
        res = out["analyses"]["probe_check"]
        self.assertEqual(res["ingest_id"], rec["ingest_id"])
        self.assertEqual(res["n_probe_points"], 20)
        self.assertEqual(res["n_links_compared"], 2)
        self.assertIsNotNone(res["mae_kmh"])
        self.assertIsNotNone(res["rmse_kmh"])
        by_link = {r["link_id"]: r for r in res["per_link"]}
        self.assertAlmostEqual(by_link["edge-01"]["probe_mean_speed_kmh"], 30.0)
        self.assertAlmostEqual(by_link["edge-02"]["probe_mean_speed_kmh"], 45.0)
        self.assertIn("unverified", res["note"])
        # batch-15: temporal comparison against per-minute link speeds
        self.assertIsNotNone(res["temporal"])
        self.assertEqual(res["temporal"]["n_matched"], 20)
        self.assertEqual(res["temporal"]["n_unmatched"], 0)

    def test_missing_ingest_is_module_error(self):
        out = analysis.run_analysis(
            {
                "scenario": _scenario(),
                "modules": ["probe_check"],
                "params": {"probe": {"ingest_id": "0" * 16}},
            }
        )
        self.assertIn("probe_check", out["module_errors"])

    def test_wrong_kind_rejected(self):
        rec = ingest.ingest_csv(
            "precipitation_series", "rain.csv", "minute,depth_mm\n0,1.0\n"
        )
        with tempfile.TemporaryDirectory() as td:
            inbox = Path(td)
            ingest.save_ingest(rec, inbox)
            orig = ingest.INBOX_DIR
            ingest.INBOX_DIR = inbox
            try:
                out = analysis.run_analysis(
                    {
                        "scenario": _scenario(),
                        "modules": ["probe_check"],
                        "params": {"probe": {"ingest_id": rec["ingest_id"]}},
                    }
                )
            finally:
                ingest.INBOX_DIR = orig
        self.assertIn("probe_check", out["module_errors"])
        self.assertIn("link_probe", out["module_errors"]["probe_check"])

    def test_out_of_range_minutes_excluded(self):
        csv_text = "link_id,minute,speed_kmh\nedge-01,0,30\nedge-01,99,80\n"
        out, _ = self._run_analysis_with_probe(csv_text)
        res = out["analyses"]["probe_check"]
        self.assertEqual(res["n_out_of_range"], 1)
        self.assertEqual(res["n_probe_points"], 2)

    def test_run_series_contains_link_speeds(self):
        r = simulator.run_scenario(_scenario())
        snaps = r["baseline"]["series"]
        self.assertTrue(snaps)
        for snap in snaps:
            self.assertIn("link_speeds_kmh", snap)
            self.assertEqual(
                set(snap["link_speeds_kmh"]), {"edge-01", "edge-02", "edge-03", "edge-04"}
            )
        # speeds are non-negative and bounded by free-flow-ish range
        for snap in snaps:
            for v in snap["link_speeds_kmh"].values():
                self.assertGreaterEqual(v, 0.0)
                self.assertLess(v, 200.0)

    def test_temporal_matches_probe_minutes(self):
        # probe minute m (0-based) matches end-of-minute snapshot m+1
        csv_text = "link_id,minute,speed_kmh\nedge-01,0,30\nedge-01,5,30\nedge-01,9,30\n"
        out, _ = self._run_analysis_with_probe(csv_text)
        res = out["analyses"]["probe_check"]
        self.assertIsNotNone(res["temporal"])
        self.assertEqual(res["temporal"]["n_matched"], 3)
        self.assertEqual(res["temporal"]["n_unmatched"], 0)

    def test_missing_params_skips_gracefully(self):
        out = analysis.run_analysis(
            {"scenario": _scenario(), "modules": ["probe_check"], "params": {}}
        )
        self.assertEqual(out["module_errors"], {})
        self.assertTrue(out["analyses"]["probe_check"]["skipped"])


if __name__ == "__main__":
    unittest.main()
