"""Cross-check: the TypeScript viewer mapping (frontend/web/src/lib/hanoiCity/contract.ts) reproduces
viz_contract.py (DOC-02 section 18) exactly.  The viewer must only map solver state, so its marker and
water-height formulas may not drift from the executable contract.  Skipped when node (>= 22.6, type
stripping) or the frontend sources are not available."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import viz_contract as v

CONTRACT_TS = Path(__file__).resolve().parents[2] / "frontend" / "web" / "src" / "lib" / "hanoiCity" / "contract.ts"

SCRIPT = """
import { readFileSync } from "node:fs";
import { markerCount, floodDisplayHeight } from %(ts)s;
const d = JSON.parse(readFileSync(%(data)s, "utf8"));
const bad = [];
for (const [th, c, m] of d.cases) {
  let js = null;
  try { js = markerCount(th, c); } catch (e) { js = null; }
  if (js !== m) bad.push(["marker", th, c, m, js]);
}
for (const [x, h] of d.flood) {
  if (Math.abs(floodDisplayHeight(x) - h) > 1e-12) bad.push(["flood", x, h, floodDisplayHeight(x)]);
}
const rejected = d.invalid.map(([th, c]) => { try { markerCount(th, c); return false; } catch (e) { return e instanceof RangeError; } });
console.log(JSON.stringify({ n: d.cases.length, bad, rejected }));
"""


def _node_ok() -> bool:
    node = shutil.which("node")
    if not node or not CONTRACT_TS.exists():
        return False
    out = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
    m = re.match(r"v(\d+)\.(\d+)", out)
    return bool(m) and (int(m.group(1)), int(m.group(2))) >= (22, 6)


@pytest.mark.skipif(not _node_ok(), reason="node >= 22.6 or the frontend sources are unavailable")
def test_typescript_marker_and_flood_mapping_match_the_python_contract(tmp_path):
    cases = []
    for i in range(0, 1001):
        th = i / 1000
        for cnt in (0.0, 1e-12, 0.3, 5.0):
            cases.append([th, cnt, v.marker_count(th, cnt)])
    # theta * 6 exactly on a half (rounding boundary): 1/12, 3/12, 5/12, 7/12, 9/12, 11/12
    for k in (1, 3, 5, 7, 9, 11):
        th = k / 12
        cases.append([th, 1.0, v.marker_count(th, 1.0)])
    flood = [[d, v.flood_display_height(d)] for d in (0.0, 0.01, 0.1, 0.5, 1.7)]
    invalid = [[-0.1, 1.0], [1.1, 1.0], [0.5, -1.0], [2.0, 0.0]]
    data = tmp_path / "cases.json"
    data.write_text(json.dumps({"cases": cases, "flood": flood, "invalid": invalid}))
    script = tmp_path / "check.mts"
    script.write_text(SCRIPT % {"ts": json.dumps(str(CONTRACT_TS)), "data": json.dumps(str(data))})
    run = subprocess.run(["node", str(script)], capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    res = json.loads(run.stdout.strip().splitlines()[-1])
    assert res["n"] == len(cases)
    assert res["bad"] == [], res["bad"][:5]
    assert all(res["rejected"])
