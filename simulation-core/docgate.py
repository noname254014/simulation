"""DOC-02 section 17.6-17.7: test-id registry lint, markdown gate and the CLOSE_U procedure.

* ``ID_RANGES``     registered TST families and ranges (section 17.6 column "Dai dang ky").
* ``idlint``        ids outside a registered range are errors; definitions must be unique (one per id).
* ``mdcheck``       table column counts, balanced code fences, balanced ``$$``, no placeholder keywords.
* ``close_u``       the four U classes of CLOSE_U and what each needs before the U may be closed.
* ``g_doc_gate``    the eight closing criteria of document 02 as a checklist (booleans in, failures out).

Pure text/logic helpers: they never write files and never touch the simulator.  ``retention16`` (criterion 3)
needs appendix A of document [14], which is not in this repository, so it is only represented as an input flag.
"""

from __future__ import annotations

import re
from typing import Any, Iterable, Mapping

ID_RANGES: dict[str, tuple[int, int]] = {
    "UNIT": (1, 18), "INV": (1, 20), "CONV": (1, 4), "MMS": (1, 10), "DET": (1, 5), "VAL": (1, 14),
    "GOLD": (1, 6), "AI": (1, 9), "INT": (1, 14), "PERF": (1, 10), "CON": (1, 6), "DOC": (1, 4),
    "E2E": (1, 11), "REG": (1, 3), "SEC": (1, 9), "CTX": (1, 8),
}
_ID = re.compile(r"\bTST-([A-Z0-9]+)-(\d{2})\b")
PLACEHOLDERS = ("TODO", "TBD", "FIXME", "XXX", "???")


def cited_ids(text: str) -> set[str]:
    """All ``TST-FAM-NN`` ids that appear in ``text``."""
    return {f"TST-{m.group(1)}-{m.group(2)}" for m in _ID.finditer(text)}


def idlint(text: str, *, allowed_families: Iterable[str] = (), definitions: Iterable[str] | None = None) -> dict[str, Any]:
    """Lint test ids.

    ``out_of_range``: id in a registered family whose number is outside the range; ``unknown_family``: family
    neither registered nor in ``allowed_families`` (sector families are defined in other documents);
    ``duplicate_definitions``: ids that occur more than once in ``definitions`` (one definition per id).
    """
    allowed = set(allowed_families)
    out_of_range: list[str] = []
    unknown: list[str] = []
    for ident in sorted(cited_ids(text)):
        _, fam, num = ident.split("-")
        if fam in ID_RANGES:
            lo, hi = ID_RANGES[fam]
            if not lo <= int(num) <= hi:
                out_of_range.append(ident)
        elif fam not in allowed:
            unknown.append(ident)
    dupes: list[str] = []
    if definitions is not None:
        seen: set[str] = set()
        for d in definitions:
            if d in seen and d not in dupes:
                dupes.append(d)
            seen.add(d)
    return {"out_of_range": out_of_range, "unknown_family": unknown, "duplicate_definitions": sorted(dupes),
            "ok": not (out_of_range or unknown or dupes)}


def _split_row(line: str) -> list[str]:
    """Split a markdown table row on unescaped pipes outside backticks and ``$...$``."""
    cells: list[str] = []
    cur: list[str] = []
    in_code = in_math = False
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and i + 1 < len(line):
            cur.append(line[i:i + 2])
            i += 2
            continue
        if ch == "`" and not in_math:
            in_code = not in_code
        elif ch == "$" and not in_code:
            in_math = not in_math
        if ch == "|" and not in_code and not in_math:
            cells.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    cells.append("".join(cur))
    if cells and cells[0].strip() == "":
        cells = cells[1:]
    if cells and cells[-1].strip() == "":
        cells = cells[:-1]
    return cells


def mdcheck(text: str) -> dict[str, Any]:
    """Structural markdown gate: returns ``errors`` (list of ``{line, code, message}``) and ``ok``."""
    errors: list[dict[str, Any]] = []
    lines = text.split("\n")
    in_fence = False
    fence_open = 0
    dollars_open: int | None = None
    table_cols: int | None = None
    for no, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            fence_open = no if in_fence else 0
            table_cols = None
            continue
        if in_fence:
            continue
        for _ in range(re.sub(r"`[^`]*`", "", line).count("$$")):   # `$$` inside an inline code span is not a math delimiter
            dollars_open = None if dollars_open is not None else no
        if stripped.startswith("|"):
            if dollars_open is None:
                n = len(_split_row(stripped))
                if table_cols is None:
                    table_cols = n
                elif n != table_cols:
                    errors.append({"line": no, "code": "MD-TABLE", "message": f"table row has {n} cells, header has {table_cols}."})
        else:
            table_cols = None
    if in_fence:
        errors.append({"line": fence_open, "code": "MD-FENCE", "message": "unclosed code fence."})
    if dollars_open is not None:
        errors.append({"line": dollars_open, "code": "MD-MATH", "message": "unbalanced $$ block."})
    in_fence = False
    for no, line in enumerate(lines, start=1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for word in PLACEHOLDERS:
            if re.search(rf"(?<![A-Za-z0-9]){re.escape(word)}(?![A-Za-z0-9])", line):
                errors.append({"line": no, "code": "MD-PLACEHOLDER", "message": f"placeholder keyword {word!r}."})
    return {"errors": errors, "ok": not errors}


CLOSE_U_CLASSES = ("THAM_SO", "NGUONG", "KHANG_DINH", "NGUON")
_REQUIRED: dict[str, tuple[str, ...]] = {
    "THAM_SO": ("calibration_set", "holdout_validation", "uncertainty_band", "calibrator_version"),
    "NGUONG": ("measured_amplitude", "safety_factor", "dat_prm_entry"),
    "KHANG_DINH": ("source_traced_with_ev_code", "reference_test"),
    "NGUON": ("cross_checked_with_original",),
}


def close_u(item_class: str, evidence: Mapping[str, Any]) -> dict[str, Any]:
    """CLOSE_U(item) of section 17.7.  A U closes only when every required piece of evidence is exactly True.

    * THAM_SO: missing data keeps the U and sets the flag ``VERIFY-BEFORE-USE``.
    * NGUONG: changing a frozen threshold needs a new ``contract_version`` (``threshold_changed_after_freeze``).
    * KHANG_DINH: two conflicting sources => use the original source and a ``conflict_note`` is mandatory.
    * NGUON: bibliographic data from memory keeps the label ``W mot phan`` until cross-checked.
    Closing also needs the label update and the progress-log line (``label_updated``, ``log_line_written``).
    """
    if item_class not in CLOSE_U_CLASSES:
        raise ValueError(f"item_class must be one of {', '.join(CLOSE_U_CLASSES)}.")
    missing = [k for k in _REQUIRED[item_class] if evidence.get(k) is not True]
    flags: list[str] = []
    if item_class == "THAM_SO" and missing:
        flags.append("VERIFY-BEFORE-USE")
    if item_class == "NGUONG" and evidence.get("threshold_changed_after_freeze") is True and evidence.get("new_contract_version") is not True:
        missing.append("new_contract_version")
    if item_class == "KHANG_DINH" and evidence.get("sources_conflict") is True:
        if evidence.get("used_original_source") is not True:
            missing.append("used_original_source")
        if evidence.get("conflict_note") is not True:
            missing.append("conflict_note")
    if item_class == "NGUON" and missing:
        flags.append("W-mot-phan")
    for k in ("label_updated", "log_line_written"):
        if evidence.get(k) is not True:
            missing.append(k)
    return {"closed": not missing, "missing": missing, "flags": flags}


G_DOC_CRITERIA = (
    "markdown_valid", "ids_in_range_and_unique", "retention16_matches", "every_c_number_has_script",
    "every_ev_defined_in_14", "every_tst_defined_in_09", "every_critical_u_has_closure_path", "adr_slot_kpi_nb_match",
)


def g_doc_gate(results: Mapping[str, bool]) -> dict[str, Any]:
    """The eight closing criteria of document 02: all must be exactly True; unknown keys are rejected."""
    unknown = sorted(set(results) - set(G_DOC_CRITERIA))
    if unknown:
        raise ValueError(f"Unknown criterion/criteria: {', '.join(unknown)}.")
    failed = [c for c in G_DOC_CRITERIA if results.get(c) is not True]
    return {"passed": not failed, "failed": failed}
