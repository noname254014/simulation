"""svc-ingest-lite: local CSV ingestion with provenance records (P1-ING seed).

Accepts a small set of tabular kinds, validates schema/values, computes a
content hash, normalizes to JSON, and stores an immutable provenance record
under ``data/inbox/``. This is deliberately *not* the production ingest
service: no network fetch, no license verification, no Docker — every record
is labelled ``unverified_local`` and must not be treated as calibrated or
redistribution-cleared data (ASM/data-policy U).

Supported kinds:
- ``precipitation_series``: columns ``minute,depth_mm`` — cumulative or
  per-step rainfall depth per minute; normalized to a minute series.
- ``link_probe``: columns ``link_id,minute,speed_kmh`` — spot speed probes;
  link ids must exist in the shipped synthetic network.
- ``generic_table``: any rectangular CSV; only shape statistics recorded.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
INBOX_DIR = ROOT / "data" / "inbox"
NETWORK_PATH = ROOT / "data" / "network.json"

MAX_CONTENT_BYTES = 512 * 1024
MAX_ROWS = 100_000
INGEST_KINDS = ("precipitation_series", "link_probe", "generic_table")

_LINK_IDS: set[str] | None = None


def _link_ids() -> set[str]:
    global _LINK_IDS
    if _LINK_IDS is None:
        try:
            payload = json.loads(NETWORK_PATH.read_text(encoding="utf-8"))
            _LINK_IDS = {str(l["id"]) for l in payload.get("links", [])}
        except (OSError, KeyError, TypeError, json.JSONDecodeError):
            _LINK_IDS = set()
    return _LINK_IDS


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _parse_csv(content: str) -> tuple[list[str], list[list[str]]]:
    """Parse CSV text into (header, rows); rejects ragged/empty input."""
    if not content or not content.strip():
        raise ValueError("CSV content is empty.")
    reader = csv.reader(io.StringIO(content))
    try:
        header = next(reader)
    except StopIteration as exc:
        raise ValueError("CSV has no header row.") from exc
    header = [h.strip() for h in header]
    if not header or any(not h for h in header):
        raise ValueError("CSV header contains empty column names.")
    rows: list[list[str]] = []
    for row in reader:
        if not row or all(not c.strip() for c in row):
            continue
        if len(row) != len(header):
            raise ValueError(
                f"Ragged row {len(rows) + 2}: expected {len(header)} columns, got {len(row)}."
            )
        rows.append([c.strip() for c in row])
    if not rows:
        raise ValueError("CSV has a header but no data rows.")
    if len(rows) > MAX_ROWS:
        raise ValueError(f"CSV exceeds {MAX_ROWS} data rows.")
    return header, rows


def _f(value: str, column: str, row_no: int) -> float:
    try:
        out = float(value)
    except ValueError as exc:
        raise ValueError(f"Row {row_no}: column '{column}' is not numeric: {value!r}.") from exc
    if not math.isfinite(out):
        raise ValueError(f"Row {row_no}: column '{column}' is not finite: {value!r}.")
    return out


def _validate_precipitation(header: list[str], rows: list[list[str]]) -> dict[str, Any]:
    cols = {name: i for i, name in enumerate(header)}
    missing = {"minute", "depth_mm"} - set(cols)
    if missing:
        raise ValueError(f"precipitation_series requires columns {sorted(missing)} (have {header}).")
    mi, di = cols["minute"], cols["depth_mm"]
    series = []
    prev_minute = -1.0
    for n, row in enumerate(rows, start=2):
        minute = _f(row[mi], "minute", n)
        depth = _f(row[di], "depth_mm", n)
        if minute <= prev_minute:
            raise ValueError(f"Row {n}: minute must be strictly increasing ({minute} <= {prev_minute}).")
        if depth < 0:
            raise ValueError(f"Row {n}: depth_mm must be non-negative.")
        prev_minute = minute
        series.append({"minute": minute, "depth_mm": depth})
    return {
        "normalized": {"kind": "precipitation_series", "series": series},
        "stats": {
            "n_points": len(series),
            "total_depth_mm": round(sum(p["depth_mm"] for p in series), 6),
            "max_depth_mm": max(p["depth_mm"] for p in series),
            "t_first_min": series[0]["minute"],
            "t_last_min": series[-1]["minute"],
        },
    }


def _validate_link_probe(header: list[str], rows: list[list[str]]) -> dict[str, Any]:
    cols = {name: i for i, name in enumerate(header)}
    required = {"link_id", "minute", "speed_kmh"}
    missing = required - set(cols)
    if missing:
        raise ValueError(f"link_probe requires columns {sorted(missing)} (have {header}).")
    li, mi, si = cols["link_id"], cols["minute"], cols["speed_kmh"]
    known = _link_ids()
    series = []
    for n, row in enumerate(rows, start=2):
        link_id = row[li]
        if known and link_id not in known:
            raise ValueError(f"Row {n}: unknown link_id {link_id!r} (not in network.json).")
        minute = _f(row[mi], "minute", n)
        speed = _f(row[si], "speed_kmh", n)
        if minute < 0 or speed < 0:
            raise ValueError(f"Row {n}: minute and speed_kmh must be non-negative.")
        series.append({"link_id": link_id, "minute": minute, "speed_kmh": speed})
    return {
        "normalized": {"kind": "link_probe", "series": series},
        "stats": {
            "n_points": len(series),
            "n_links": len({p["link_id"] for p in series}),
            "max_speed_kmh": max(p["speed_kmh"] for p in series),
            "t_first_min": min(p["minute"] for p in series),
            "t_last_min": max(p["minute"] for p in series),
        },
    }


def _validate_generic(header: list[str], rows: list[list[str]]) -> dict[str, Any]:
    return {
        "normalized": {"kind": "generic_table", "header": header},
        "stats": {"n_rows": len(rows), "n_columns": len(header)},
    }


def ingest_csv(
    kind: str,
    filename: str,
    content: str,
    note: str | None = None,
) -> dict[str, Any]:
    """Validate and normalize an ingested CSV; returns a provenance record.

    The record is deterministic for identical inputs (ingest_id derives from
    kind+filename+content hash), so re-ingesting the same file dedupes.
    """
    if kind not in INGEST_KINDS:
        raise ValueError(f"kind must be one of {list(INGEST_KINDS)}.")
    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("filename must be a non-empty string.")
    if not re.fullmatch(r"[\w.\- ()]+", filename.strip()):
        raise ValueError("filename contains unsupported characters.")
    if not isinstance(content, str):
        raise ValueError("content must be a CSV string.")
    if len(content.encode("utf-8")) > MAX_CONTENT_BYTES:
        raise ValueError(f"CSV content exceeds {MAX_CONTENT_BYTES} bytes.")
    if note is not None and (not isinstance(note, str) or len(note) > 500):
        raise ValueError("note must be a string of at most 500 characters.")

    raw = content.encode("utf-8")
    digest = hashlib.sha256(f"{kind}|{filename}|".encode() + raw).hexdigest()
    header, rows = _parse_csv(content)
    if kind == "precipitation_series":
        body = _validate_precipitation(header, rows)
    elif kind == "link_probe":
        body = _validate_link_probe(header, rows)
    else:
        body = _validate_generic(header, rows)

    return {
        "ingest_id": digest[:16],
        "kind": kind,
        "filename": filename.strip(),
        "sha256": digest,
        "content_bytes": len(raw),
        "created_utc": _utc_now(),
        "note": note,
        "status": "unverified_local",
        "license": "U / VERIFY-BEFORE-USE — user-supplied local file; provenance "
        "and redistribution rights unknown until documented in source_inventory.",
        "stats": body["stats"],
        "normalized": body["normalized"],
        "service": "svc-ingest-lite (local prototype; no network fetch)",
    }


def save_ingest(record: dict[str, Any], inbox_dir: Path | None = None) -> Path:
    """Persist an ingest record as JSON under data/inbox/ (idempotent)."""
    directory = Path(inbox_dir) if inbox_dir else INBOX_DIR
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{record['ingest_id']}.json"
    path.write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return path


def load_ingest(ingest_id: str, inbox_dir: Path | None = None) -> dict[str, Any] | None:
    """Load a stored ingest record by id; None if absent/corrupt."""
    if not isinstance(ingest_id, str) or not re.fullmatch(r"[0-9a-f]{16}", ingest_id):
        return None
    directory = Path(inbox_dir) if inbox_dir else INBOX_DIR
    path = directory / f"{ingest_id}.json"
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return record if isinstance(record, dict) else None


def precipitation_to_minute_depths(
    record: dict[str, Any], duration_minutes: int
) -> list[float]:
    """Resample an ingested precipitation_series to per-minute depths.

    `depth_mm` values are treated as depth during the minute marked by
    `minute` (U semantics — documented in ingest.py). Linear interpolation
    between samples; zero outside the observed range. Deterministic.
    """
    if record.get("kind") != "precipitation_series":
        raise ValueError("ingest record is not a precipitation_series.")
    series = (record.get("normalized") or {}).get("series") or []
    points = sorted(
        (float(p["minute"]), float(p["depth_mm"])) for p in series
    )
    if not points:
        raise ValueError("precipitation_series has no points.")
    out: list[float] = []
    j = 0
    for t in range(duration_minutes):
        if t < points[0][0] or t > points[-1][0]:
            out.append(0.0)
            continue
        while j + 1 < len(points) and points[j + 1][0] < t:
            j += 1
        m0, d0 = points[j]
        if j + 1 >= len(points) or points[j + 1][0] == m0:
            out.append(d0 if abs(t - m0) < 1e-9 else 0.0)
            continue
        m1, d1 = points[j + 1]
        if t <= m1:
            frac = (t - m0) / (m1 - m0)
            out.append(d0 + frac * (d1 - d0))
        else:
            out.append(d1)
    return out


def list_ingests(inbox_dir: Path | None = None) -> list[dict[str, Any]]:
    """List stored ingest records (metadata only, sorted by ingest_id)."""
    directory = Path(inbox_dir) if inbox_dir else INBOX_DIR
    if not directory.is_dir():
        return []
    out = []
    for path in sorted(directory.glob("*.json")):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        out.append(
            {
                "ingest_id": record.get("ingest_id"),
                "kind": record.get("kind"),
                "filename": record.get("filename"),
                "sha256": record.get("sha256"),
                "created_utc": record.get("created_utc"),
                "status": record.get("status"),
            }
        )
    return out
