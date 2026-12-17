"""Analysis registry: Python ↔ Express whitelist sync, every module runs, envelope validation."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import analysis

CORE = Path(__file__).resolve().parent.parent
EXPRESS_ROUTES = CORE.parent / "backend" / "api" / "src" / "routes" / "analysisRoutes.ts"
SCENARIO = {"seed": 3, "duration_minutes": 60, "demand_pcu_per_hour": 2200, "rainfall_intensity_mm_per_hour": 60}


def test_every_whitelisted_module_has_an_implementation() -> None:
    assert set(analysis.VALID_MODULES) == set(analysis._MODULE_FUNCS)
    assert len(analysis.VALID_MODULES) == len(set(analysis.VALID_MODULES))


@pytest.mark.skipif(not EXPRESS_ROUTES.exists(), reason="Express sources not present next to simulation-core")
def test_python_and_express_module_whitelists_are_identical() -> None:
    text = EXPRESS_ROUTES.read_text(encoding="utf-8")
    block = re.search(r"VALID_MODULES\s*=\s*new Set\(\[(.*?)\]\)", text, re.S)
    assert block, "VALID_MODULES set not found in analysisRoutes.ts"
    express = set(re.findall(r'"([a-z0-9_]+)"', block.group(1)))
    assert express == set(analysis.VALID_MODULES)


@pytest.mark.parametrize("module", sorted(analysis._MODULE_FUNCS))
def test_each_module_runs_with_default_parameters(module: str) -> None:
    out = analysis.run_analysis({"scenario": SCENARIO, "modules": [module], "params": {}})
    assert out["module_errors"] == {}, out["module_errors"]
    assert out["modules_run"] == [module]
    assert module in out["analyses"] and out["analyses"][module]


@pytest.mark.parametrize(
    "request_body",
    [
        {"scenario": SCENARIO, "modules": [], "params": {}},
        {"scenario": SCENARIO, "modules": ["not_a_module"], "params": {}},
        {"scenario": SCENARIO, "modules": ["sir", "sir"], "params": {}},
        {"scenario": SCENARIO, "modules": ["sir"], "params": []},
        {"scenario": SCENARIO, "modules": ["sir"], "params": {}, "extra": 1},
    ],
)
def test_invalid_envelopes_are_rejected(request_body: dict) -> None:
    with pytest.raises(ValueError):
        analysis.run_analysis(request_body)
