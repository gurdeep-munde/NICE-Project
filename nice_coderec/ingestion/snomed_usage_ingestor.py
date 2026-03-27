"""
SNOMED usage ingestor — builds a concept_id → usage_count lookup from the
SNOMED_code_usage_2024-25.xlsx file.

This is not an ingestor in the same sense as the others — it returns a plain
dict, not ClinicalCode objects. The KB builder uses this dict to enrich the
usage_count field on every record before inserting into SQLite.

Columns:
  SNOMED_Concept_ID  (str)  — concept ID, stored as string in the file
  Description        (str)  — human-readable term (not used here)
  Usage              (int)  — annual usage count across NHS England
  Active_at_Start    (int)  — 1 if concept was active at start of period
  Active_at_End      (int)  — 1 if concept is currently active

Only rows with Active_at_End=1 and a valid integer Usage are loaded.
"""

from __future__ import annotations

from pathlib import Path

import openpyxl


def load_usage_lookup(xlsx_path: Path) -> tuple[dict[str, int], dict]:
    """Load SNOMED usage data into a concept_id → usage_count dict.

    Returns:
        lookup:  {concept_id_str: usage_count}
        stats:   dict with rows_read, rows_loaded, rows_skipped_inactive,
                 rows_skipped_no_usage
    """
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    ws = wb.active

    lookup: dict[str, int] = {}
    rows_read = rows_skipped_inactive = rows_skipped_no_usage = 0

    first = True
    for row in ws.iter_rows(values_only=True):
        if first:          # skip header
            first = False
            continue

        concept_id, _desc, usage, _active_start, active_end = row
        rows_read += 1

        if active_end != 1:
            rows_skipped_inactive += 1
            continue

        if not isinstance(usage, int):
            rows_skipped_no_usage += 1
            continue

        lookup[str(concept_id).strip()] = usage

    wb.close()

    stats = {
        "rows_read":              rows_read,
        "rows_loaded":            len(lookup),
        "rows_skipped_inactive":  rows_skipped_inactive,
        "rows_skipped_no_usage":  rows_skipped_no_usage,
    }
    return lookup, stats
