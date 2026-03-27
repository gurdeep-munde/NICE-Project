"""
QOF ingestor — extracts per-disease clinical code cluster change summaries from
Business_Rules_Combined_Change_Log_QOF+2024-25_v49.1.xlsm.

Purpose: populate the qof_rules SQLite table used for LLM context injection.
The LLM is told which clusters QOF associates with each disease area, helping
it reason about code relevance without hallucinating codes.

Each disease sheet contains a change log with columns:
  Location | Specific Item | Change | Further information

We extract rows where Location contains "Clinical Code", then group cluster IDs
by their change type (added / removed / changed / other) to produce a compact
natural-language rule_text per disease.

Sheets skipped: Lookup, Guidance, Title, Expanded Cluster List
Version suffixes stripped from sheet names: "Asthma v49.0" → "Asthma"
When multiple version sheets exist for the same disease, their cluster lists
are merged (deduplication by cluster_id + change_type).

Returns a list of dicts: [{disease_area, rule_text, clusters_added,
clusters_removed, clusters_changed}, ...]
"""

from __future__ import annotations

import re
import warnings
from collections import defaultdict
from pathlib import Path

import openpyxl

_SKIP_SHEETS = {"Lookup", "Guidance", "Title", "Expanded Cluster List"}
_VERSION_RE  = re.compile(r'\s+v\d+\.\d+$', re.IGNORECASE)


def _normalise_disease(sheet_name: str) -> str:
    """Strip version suffix: 'Asthma v49.0' → 'Asthma'."""
    return _VERSION_RE.sub("", sheet_name).strip()


def _is_clinical_code_row(location: str) -> bool:
    loc = location.lower()
    return "clinical code" in loc


def _classify_change(change: str) -> str:
    c = change.lower()
    if "added" in c or "addition" in c:
        return "added"
    if "removed" in c or "removal" in c or "deleted" in c:
        return "removed"
    if "changed" in c or "updated" in c or "modified" in c:
        return "changed"
    return "other"


def _build_rule_text(disease: str, by_change: dict[str, set[str]]) -> str:
    parts = [f"QOF disease area: {disease}."]
    for label, key in [("Clusters added", "added"),
                       ("Clusters removed", "removed"),
                       ("Clusters changed", "changed"),
                       ("Other cluster references", "other")]:
        clusters = sorted(by_change.get(key, set()))
        if clusters:
            parts.append(f"{label}: {', '.join(clusters)}.")
    return " ".join(parts)


def ingest_all(xlsm_path: Path) -> tuple[list[dict], dict]:
    """Parse the QOF xlsm change log.

    Returns:
        rules:  list of dicts with keys:
                  disease_area, rule_text,
                  clusters_added, clusters_removed, clusters_changed
        stats:  dict with sheets_processed, total_cluster_refs, diseases_found
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        wb = openpyxl.load_workbook(xlsm_path, read_only=True, data_only=True)

    # disease → change_type → set of cluster IDs
    disease_clusters: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))

    sheets_processed = 0
    total_cluster_refs = 0

    for sheet_name in wb.sheetnames:
        if sheet_name in _SKIP_SHEETS:
            continue
        disease = _normalise_disease(sheet_name)
        ws = wb[sheet_name]
        sheets_processed += 1

        for row in ws.iter_rows(min_row=6, values_only=True):
            location = str(row[0] or "")
            item     = str(row[1] or "").strip()
            change   = str(row[2] or "").strip()

            if not _is_clinical_code_row(location):
                continue
            if not item or item == "None" or item.startswith("="):
                continue

            change_type = _classify_change(change)
            disease_clusters[disease][change_type].add(item)
            total_cluster_refs += 1

    wb.close()

    rules: list[dict] = []
    for disease, by_change in sorted(disease_clusters.items()):
        rules.append({
            "disease_area":      disease,
            "rule_text":         _build_rule_text(disease, by_change),
            "clusters_added":    sorted(by_change.get("added",   set())),
            "clusters_removed":  sorted(by_change.get("removed", set())),
            "clusters_changed":  sorted(by_change.get("changed", set())),
        })

    stats = {
        "sheets_processed":  sheets_processed,
        "diseases_found":    len(rules),
        "total_cluster_refs": total_cluster_refs,
    }
    return rules, stats
