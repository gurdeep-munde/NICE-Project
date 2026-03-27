"""
OPCS-4.11 ingestor — parses CodesAndTitles and Metadata XML files.

Files used:
  CodesAndTitles  — CODE + TITLE for all 12K codes (category + subcodes)
  Metadata        — OPERATION_CODE + OPERATION_NAME_3 (chapter) + STATUS_OPERATION
                    STATUS_OPERATION: 01=active, 02=retired

ToCE Analysis (version history mapping) is skipped for MVP.

Strategy:
  1. Build a lookup from Metadata: code → {chapter, status}
  2. Parse every <code> in CodesAndTitles
  3. Enrich with chapter name (cluster_desc) from the lookup
"""

from __future__ import annotations

from pathlib import Path
import xml.etree.ElementTree as ET

from nice_coderec.ingestion.schema import ClinicalCode, CodeSystem, CodeType

_NS_CODES = "https://www.digital.nhs.uk/opcs/codes"
_NS_META  = "https://www.digital.nhs.uk/opcs/meta"

_CODES_FILENAME = "OPCS411 CodesAndTitles Nov 2025 V1.0.xml"
_META_FILENAME  = "OPCS411 Metadata Nov 2025 V1.0.xml"


def _build_meta_lookup(meta_path: Path) -> dict[str, dict]:
    """Parse Metadata XML → {operation_code: {chapter, status}}."""
    tree = ET.parse(meta_path)
    root = tree.getroot()
    lookup: dict[str, dict] = {}
    for elem in root.iter(f"{{{_NS_META}}}meta"):
        code = elem.get("OPERATION_CODE", "").strip()
        if code:
            lookup[code] = {
                "chapter": elem.get("OPERATION_NAME_3", "").strip().title(),
                "status":  elem.get("STATUS_OPERATION", "").strip(),
            }
    return lookup


def ingest_all(opcs_dir: Path) -> tuple[list[ClinicalCode], dict]:
    """Parse OPCS CodesAndTitles joined with Metadata.

    Returns:
        codes:  list of ClinicalCode records
        stats:  dict with keys: rows_read, rows_parsed, rows_skipped, retired_count
    """
    codes_path = opcs_dir / _CODES_FILENAME
    meta_path  = opcs_dir / _META_FILENAME

    meta = _build_meta_lookup(meta_path)

    tree = ET.parse(codes_path)
    root = tree.getroot()

    records: list[ClinicalCode] = []
    rows_read = rows_skipped = retired_count = 0

    for elem in root.iter(f"{{{_NS_CODES}}}code"):
        rows_read += 1
        code_val = elem.get("CODE", "").strip()
        title    = elem.get("TITLE", "").strip()

        if not code_val or not title:
            rows_skipped += 1
            continue

        meta_entry = meta.get(code_val, {})
        chapter    = meta_entry.get("chapter", "")
        status     = meta_entry.get("status", "01")

        if status == "02":
            retired_count += 1

        # Category-level codes (no dot, e.g. "A01") have no Metadata entry —
        # use their own title as the cluster description.
        is_category  = "." not in code_val
        cluster_desc = title if is_category else (chapter or None)

        records.append(ClinicalCode(
            code_id=code_val,
            code_system=CodeSystem.OPCS4,
            code_type=CodeType.PROCEDURE,
            term=title,
            domain=None,
            cluster_id=None,
            cluster_desc=cluster_desc,
            source="OPCS",
            source_file=_CODES_FILENAME,
        ))

    stats = {
        "rows_read":     rows_read,
        "rows_parsed":   len(records),
        "rows_skipped":  rows_skipped,
        "retired_count": retired_count,
    }
    return records, stats
