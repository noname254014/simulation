"""Tests for ingest.py (svc-ingest-lite) and the internal ingest endpoint."""

import json
import tempfile
import unittest
from pathlib import Path

import ingest


PRECIP_CSV = "minute,depth_mm\n0,0.5\n1,1.2\n2,0.0\n3,2.5\n"
PROBE_CSV = "link_id,minute,speed_kmh\nedge-01,0,42.5\nedge-01,5,40.0\nedge-02,5,38.0\n"
GENERIC_CSV = "name,value\nalpha,1\nbeta,2\n"


class TestIngestCsv(unittest.TestCase):
    def test_precipitation_ok(self):
        r = ingest.ingest_csv("precipitation_series", "rain.csv", PRECIP_CSV, note="test")
        self.assertEqual(r["kind"], "precipitation_series")
        self.assertEqual(r["status"], "unverified_local")
        self.assertEqual(r["stats"]["n_points"], 4)
        self.assertAlmostEqual(r["stats"]["total_depth_mm"], 4.2)
        self.assertEqual(len(r["normalized"]["series"]), 4)
        self.assertIn("U / VERIFY-BEFORE-USE", r["license"])

    def test_deterministic_id(self):
        a = ingest.ingest_csv("precipitation_series", "rain.csv", PRECIP_CSV)
        b = ingest.ingest_csv("precipitation_series", "rain.csv", PRECIP_CSV)
        self.assertEqual(a["ingest_id"], b["ingest_id"])
        c = ingest.ingest_csv("precipitation_series", "rain.csv", PRECIP_CSV + "\n")
        self.assertNotEqual(a["ingest_id"], c["ingest_id"])  # content differs

    def test_bad_kind(self):
        with self.assertRaises(ValueError):
            ingest.ingest_csv("nope", "x.csv", PRECIP_CSV)

    def test_bad_filename(self):
        with self.assertRaises(ValueError):
            ingest.ingest_csv("generic_table", "a/b.csv", GENERIC_CSV)

    def test_empty_content(self):
        with self.assertRaises(ValueError):
            ingest.ingest_csv("generic_table", "x.csv", "   ")

    def test_ragged_rows(self):
        with self.assertRaises(ValueError):
            ingest.ingest_csv("generic_table", "x.csv", "a,b\n1,2,3\n")

    def test_precip_non_monotonic(self):
        bad = "minute,depth_mm\n5,1\n3,2\n"
        with self.assertRaises(ValueError):
            ingest.ingest_csv("precipitation_series", "x.csv", bad)

    def test_precip_negative_depth(self):
        bad = "minute,depth_mm\n0,-1\n"
        with self.assertRaises(ValueError):
            ingest.ingest_csv("precipitation_series", "x.csv", bad)

    def test_precip_missing_column(self):
        with self.assertRaises(ValueError):
            ingest.ingest_csv("precipitation_series", "x.csv", "minute,other\n0,1\n")

    def test_probe_unknown_link(self):
        bad = "link_id,minute,speed_kmh\nno-such-link,0,10\n"
        with self.assertRaises(ValueError):
            ingest.ingest_csv("link_probe", "x.csv", bad)

    def test_probe_ok(self):
        r = ingest.ingest_csv("link_probe", "probe.csv", PROBE_CSV)
        self.assertEqual(r["stats"]["n_links"], 2)

    def test_generic_ok(self):
        r = ingest.ingest_csv("generic_table", "t.csv", GENERIC_CSV)
        self.assertEqual(r["stats"]["n_rows"], 2)
        self.assertEqual(r["stats"]["n_columns"], 2)

    def test_content_too_large(self):
        big = "a\n" + "x\n" * (ingest.MAX_CONTENT_BYTES // 2)
        with self.assertRaises(ValueError):
            ingest.ingest_csv("generic_table", "big.csv", big)


class TestInbox(unittest.TestCase):
    def test_save_and_list(self):
        with tempfile.TemporaryDirectory() as td:
            inbox = Path(td)
            rec = ingest.ingest_csv("generic_table", "t.csv", GENERIC_CSV)
            path = ingest.save_ingest(rec, inbox)
            self.assertTrue(path.exists())
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved["ingest_id"], rec["ingest_id"])
            listing = ingest.list_ingests(inbox)
            self.assertEqual(len(listing), 1)
            self.assertEqual(listing[0]["kind"], "generic_table")

    def test_list_empty_dir(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(ingest.list_ingests(Path(td)), [])


if __name__ == "__main__":
    unittest.main()
