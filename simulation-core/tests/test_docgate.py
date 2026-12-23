"""DOC-02 section 17.6-17.7: id registry lint, markdown gate, CLOSE_U and the G-doc checklist (``docgate.py``)."""

from __future__ import annotations

import pathlib

import pytest

import docgate as d

ROOT = pathlib.Path(__file__).resolve().parents[2]
SPEC_FILES = [ROOT / "02_MATH_AND_PHYSICS.md", ROOT / "MATH_AND_PHYSICS.md"]


def test_registry_matches_the_section_17_6_table() -> None:
    assert d.ID_RANGES["UNIT"] == (1, 18) and d.ID_RANGES["INV"] == (1, 20) and d.ID_RANGES["VAL"] == (1, 14)
    assert d.ID_RANGES["E2E"] == (1, 11) and d.ID_RANGES["SEC"] == (1, 9) and d.ID_RANGES["CTX"] == (1, 8)
    assert len(d.ID_RANGES) == 16


def test_idlint_flags_out_of_range_unknown_family_and_duplicates() -> None:
    text = "Uses TST-INV-20, TST-INV-21, TST-UNIT-00, TST-VAL-14, TST-ABC-01 and TST-DOC-03."
    out = d.idlint(text, definitions=["TST-INV-01", "TST-INV-02", "TST-INV-01"])
    assert out["out_of_range"] == ["TST-INV-21", "TST-UNIT-00"]
    assert out["unknown_family"] == ["TST-ABC-01"]
    assert out["duplicate_definitions"] == ["TST-INV-01"] and out["ok"] is False
    assert d.idlint(text, allowed_families=["ABC"])["unknown_family"] == []
    assert d.idlint("TST-GOLD-06 TST-AI-09 TST-MMS-10")["ok"] is True
    assert d.cited_ids("TST-INV-1 TST-INV-001 xTST-INV-05") == set()  # malformed ids are not ids


def test_mdcheck_detects_each_structural_defect() -> None:
    ok = "| a | b |\n|---|---|\n| 1 | 2 |\n\n```text\nTODO inside a fence is allowed\n```\n\n$$\nx=1\n$$\n"
    assert d.mdcheck(ok)["ok"] is True
    bad_table = d.mdcheck("| a | b |\n|---|---|\n| 1 | 2 | 3 |\n")
    assert [e["code"] for e in bad_table["errors"]] == ["MD-TABLE"] and bad_table["errors"][0]["line"] == 3
    assert [e["code"] for e in d.mdcheck("```\ncode\n")["errors"]] == ["MD-FENCE"]
    assert [e["code"] for e in d.mdcheck("$$\nx\n")["errors"]] == ["MD-MATH"]
    assert [e["code"] for e in d.mdcheck("Phan nay con TODO can dien.")["errors"]] == ["MD-PLACEHOLDER"]
    assert d.mdcheck("Toddler and XXXL are fine.")["ok"] is True


def test_mdcheck_does_not_split_pipes_inside_code_math_or_escapes() -> None:
    row = "| `a|b` | $|x|+1$ | c\\|d |\n|---|---|---|\n| 1 | 2 | 3 |\n"
    assert d.mdcheck(row)["ok"] is True
    assert d._split_row("| `a|b` | $|x|+1$ | c\\|d |") == [" `a|b` ", " $|x|+1$ ", " c\\|d "]


@pytest.mark.parametrize("path", SPEC_FILES, ids=lambda p: p.name)
def test_the_specification_files_pass_the_gate(path: pathlib.Path) -> None:
    if not path.exists():
        pytest.skip(f"{path.name} is not in this checkout")
    text = path.read_text(encoding="utf-8")
    assert d.mdcheck(text)["errors"] == []
    lint = d.idlint(text)
    assert lint["out_of_range"] == [] and lint["unknown_family"] == []


@pytest.mark.parametrize(
    "cls,evidence",
    [
        ("THAM_SO", dict(calibration_set=True, holdout_validation=True, uncertainty_band=True, calibrator_version=True)),
        ("NGUONG", dict(measured_amplitude=True, safety_factor=True, dat_prm_entry=True)),
        ("KHANG_DINH", dict(source_traced_with_ev_code=True, reference_test=True)),
        ("NGUON", dict(cross_checked_with_original=True)),
    ],
)
def test_close_u_closes_only_with_complete_evidence(cls, evidence) -> None:
    done = dict(evidence, label_updated=True, log_line_written=True)
    assert d.close_u(cls, done) == {"closed": True, "missing": [], "flags": []}
    for key in list(done):
        partial = dict(done)
        partial.pop(key)
        out = d.close_u(cls, partial)
        assert out["closed"] is False and key in out["missing"]
    assert d.close_u(cls, dict(done, label_updated=1))["closed"] is False  # truthy is not True


def test_close_u_flags_and_special_cases() -> None:
    assert d.close_u("THAM_SO", {})["flags"] == ["VERIFY-BEFORE-USE"]
    assert d.close_u("NGUON", {})["flags"] == ["W-mot-phan"]
    thr = dict(measured_amplitude=True, safety_factor=True, dat_prm_entry=True, label_updated=True, log_line_written=True)
    assert d.close_u("NGUONG", dict(thr, threshold_changed_after_freeze=True))["missing"] == ["new_contract_version"]
    assert d.close_u("NGUONG", dict(thr, threshold_changed_after_freeze=True, new_contract_version=True))["closed"] is True
    claim = dict(source_traced_with_ev_code=True, reference_test=True, label_updated=True, log_line_written=True, sources_conflict=True)
    assert d.close_u("KHANG_DINH", claim)["missing"] == ["used_original_source", "conflict_note"]
    assert d.close_u("KHANG_DINH", dict(claim, used_original_source=True, conflict_note=True))["closed"] is True
    with pytest.raises(ValueError):
        d.close_u("OTHER", {})


def test_g_doc_gate_needs_all_eight_criteria() -> None:
    ok = {k: True for k in d.G_DOC_CRITERIA}
    assert len(d.G_DOC_CRITERIA) == 8 and d.g_doc_gate(ok) == {"passed": True, "failed": []}
    assert d.g_doc_gate(dict(ok, retention16_matches=False))["failed"] == ["retention16_matches"]
    assert d.g_doc_gate({})["passed"] is False and len(d.g_doc_gate({})["failed"]) == 8
    assert d.g_doc_gate(dict(ok, markdown_valid=1))["passed"] is False
    with pytest.raises(ValueError):
        d.g_doc_gate({"nope": True})


def test_mdcheck_ignores_dollar_signs_inside_inline_code():
    assert d.mdcheck("| a | b |\n|---|---|\n| the `$$` gate | x |\n")["ok"]
    assert not d.mdcheck("$$\nx = 1\n")["ok"]                      # a real unclosed display block is still caught
    assert d.mdcheck("$$\nx = 1\n$$\n")["ok"]
