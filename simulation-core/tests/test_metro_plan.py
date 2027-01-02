"""The committed metro line 2 overlay is the one metro_plan.py builds from the committed map."""

import json
from pathlib import Path

from metro_plan import build_line

CITY = Path(__file__).resolve().parents[2] / "frontend" / "web" / "public" / "city"


def test_committed_line_is_reproducible():
    bundle = json.loads((CITY / "hanoi_real.json").read_text(encoding="utf-8"))
    committed = json.loads((CITY / "hanoi_metro_line2.json").read_text(encoding="utf-8"))
    assert committed["line"] == build_line(bundle)
    assert committed["status"] == "under_construction"
    assert [s["s_m"] for s in committed["line"]["stations"]] == sorted(s["s_m"] for s in committed["line"]["stations"])
