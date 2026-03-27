"""
PCD Refset ingestor — parses the Feb 2026 snapshot of PCD_Refset_Content.txt.

File used:
  20260212_PCD_Refset_Content.txt  — 78,377 rows, one SNOMED code per cluster per row

Key fields:
  Cluster_ID             → cluster_id  (e.g. 'BMIOBESE_COD')
  Cluster_description    → cluster_desc
  SNOMED_code            → code_id
  SNOMED_code_description→ term
  Service_and_Ruleset    → ruleset  (pipe-joined string of all rulesets this code appears in)

code_type is inferred from the SNOMED semantic tag suffix in the description:
  (disorder) / (finding) / (situation) / (morphologic abnormality) / (event) → DIAGNOSIS
  (procedure)                                                                 → PROCEDURE
  (observable entity)                                                         → MEASUREMENT
  (ethnic group) / (racial group) / (population group)                       → DEMOGRAPHIC
  (substance) / (product)                                                     → MEDICATION
  anything else                                                               → DIAGNOSIS (safe default)
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

from nice_coderec.ingestion.schema import ClinicalCode, CodeSystem, CodeType

_SNAPSHOT_DATE = "Feb2026"
_FILENAME      = "20260212_PCD_Refset_Content.txt"

# SNOMED semantic tag → CodeType
_TAG_TO_TYPE: dict[str, CodeType] = {
    "disorder":               CodeType.DIAGNOSIS,
    "finding":                CodeType.DIAGNOSIS,
    "situation":              CodeType.DIAGNOSIS,
    "morphologic abnormality":CodeType.DIAGNOSIS,
    "event":                  CodeType.DIAGNOSIS,
    "procedure":              CodeType.PROCEDURE,
    "observable entity":      CodeType.MEASUREMENT,
    "ethnic group":           CodeType.DEMOGRAPHIC,
    "racial group":           CodeType.DEMOGRAPHIC,
    "population group":       CodeType.DEMOGRAPHIC,
    "substance":              CodeType.MEDICATION,
    "product":                CodeType.MEDICATION,
}

_SEMANTIC_TAG_RE = re.compile(r'\(([^)]+)\)\s*$')


def _infer_code_type(description: str) -> CodeType:
    m = _SEMANTIC_TAG_RE.search(description)
    if m:
        return _TAG_TO_TYPE.get(m.group(1).lower(), CodeType.DIAGNOSIS)
    return CodeType.DIAGNOSIS


def ingest_all(pcd_dir: Path) -> tuple[list[ClinicalCode], dict]:
    """Parse the Feb 2026 PCD Refset snapshot.

    Returns:
        codes:  list of ClinicalCode records (one per row)
        stats:  dict with rows_read, rows_parsed, rows_skipped, code_type_counts
    """
    path = pcd_dir / _FILENAME
    records: list[ClinicalCode] = []
    rows_read = rows_skipped = 0
    type_counts: dict[str, int] = {}

    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        for row in reader:
            rows_read += 1

            code_id     = row.get("SNOMED_code", "").strip()
            term        = row.get("SNOMED_code_description", "").strip()
            cluster_id  = row.get("Cluster_ID", "").strip()
            cluster_desc= row.get("Cluster_description", "").strip()
            ruleset     = row.get("Service_and_Ruleset", "").strip()

            if not code_id or not term:
                rows_skipped += 1
                continue

            code_type = _infer_code_type(term)
            type_counts[code_type.value] = type_counts.get(code_type.value, 0) + 1

            records.append(ClinicalCode(
                code_id=code_id,
                code_system=CodeSystem.SNOMED_CT,
                code_type=code_type,
                term=term,
                cluster_id=cluster_id or None,
                cluster_desc=cluster_desc or None,
                ruleset=ruleset or None,
                source="PCD_Refset",
                source_file=_FILENAME,
                pcd_snapshot_date=_SNAPSHOT_DATE,
            ))

    stats = {
        "rows_read":       rows_read,
        "rows_parsed":     len(records),
        "rows_skipped":    rows_skipped,
        "code_type_counts": type_counts,
    }
    return records, stats
