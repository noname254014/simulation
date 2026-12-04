"""Offline structural checks for the P0-DAT-01 source inventory."""

import json
import re
import unittest
from pathlib import Path


SIMULATOR_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[3]
INVENTORY_PATH = SIMULATOR_ROOT / "data" / "source_inventory.json"
MARKDOWN_PATH = REPO_ROOT / "docs" / "spec" / "data" / "source-inventory.md"
UNVERIFIED = "U / VERIFY-BEFORE-USE"
REQUIRED_FIELDS = (
    "source_candidate",
    "exact_url",
    "license",
    "refresh_frequency",
    "spatial_resolution",
    "temporal_resolution",
    "coverage",
    "constraints",
)
EXPECTED_IDS = {
    "OSM",
    "WEATHER",
    "DEM",
    "POPULATION",
    "DESIGN_RAINFALL",
    "OBSERVATIONS",
}


class SourceInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inventory = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
        cls.markdown = MARKDOWN_PATH.read_text(encoding="utf-8")

    def test_inventory_covers_exact_required_domains(self):
        records = self.inventory["records"]
        self.assertEqual({record["id"] for record in records}, EXPECTED_IDS)
        self.assertEqual(len(records), len(EXPECTED_IDS))

    def test_unverified_source_fields_are_marked_and_have_evidence(self):
        for record in self.inventory["records"]:
            with self.subTest(dataset=record["id"]):
                self.assertEqual(record["status"], UNVERIFIED)
                self.assertTrue(record.get("evidence_needed"))
                for field in REQUIRED_FIELDS:
                    self.assertTrue(
                        record[field].startswith(UNVERIFIED),
                        f"{record['id']}.{field} must be explicitly unverified",
                    )

    def test_inventory_is_offline_and_does_not_claim_a_real_data_download(self):
        self.assertIs(self.inventory["network_access_used"], False)
        self.assertIn("Synthetic local data only", self.inventory["data_policy"])
        self.assertIn("P0-DAT-01 inventory-recording acceptance is complete", self.markdown)
        self.assertIn("does not close P0 or any gate", self.markdown)
        self.assertIn("inventory-recording acceptance is complete", self.inventory["status"])
        self.assertNotRegex(
            self.markdown,
            r"https?://",
            "Unverified exact URLs must not be fabricated in this offline inventory",
        )

    def test_markdown_mentions_each_inventory_domain_and_unverified_status(self):
        self.assertIn(UNVERIFIED, self.markdown)
        for domain in ("OSM", "Weather", "DEM", "Population", "Design rainfall", "Observations"):
            with self.subTest(domain=domain):
                self.assertRegex(self.markdown, re.compile(re.escape(domain), re.IGNORECASE))


if __name__ == "__main__":
    unittest.main()
