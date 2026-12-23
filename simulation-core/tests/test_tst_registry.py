"""The TST-id registry must stay in step with the specification and with the real test functions."""

from __future__ import annotations

import ast
import pathlib

import docgate
import tst_registry as R

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = ROOT.parent / "02_MATH_AND_PHYSICS.md"


def _test_names() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for f in (ROOT / "tests").glob("test_*.py"):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        out[f.stem[5:]] = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
    return out


def test_registry_ids_equal_the_ids_cited_by_the_specification():
    if not SPEC.exists():
        import pytest

        pytest.skip("specification md is only present in the repository checkout")
    cited = set(docgate.cited_ids(SPEC.read_text(encoding="utf-8")))
    assert set(R.TST_REGISTRY) == cited


def test_every_reference_resolves_to_a_real_test_function():
    names = _test_names()
    missing = []
    for tid, (_status, refs, _note) in R.TST_REGISTRY.items():
        assert refs, tid
        for stem, sub in refs:
            if stem not in names or not any(sub in n for n in names[stem]):
                missing.append((tid, stem, sub))
    assert not missing, missing


def test_status_values_and_reasons():
    for tid, (status, _refs, note) in R.TST_REGISTRY.items():
        assert status in {"covered", "partial", "gap"}, tid
        assert note.strip(), tid
        if status != "covered":
            assert len(note) > 20, f"{tid}: partial/gap needs an explicit reason"


def test_gaps_are_exactly_the_wall_clock_items():
    gaps = sorted(t for t, v in R.TST_REGISTRY.items() if v[0] == "gap")
    assert gaps == ["TST-PERF-02", "TST-PERF-03"]


def test_no_registered_test_is_vacuous():
    """a reference may not point at a file that has no test at all"""
    names = _test_names()
    for tid, (_s, refs, _n) in R.TST_REGISTRY.items():
        for stem, _sub in refs:
            assert names.get(stem), (tid, stem)
