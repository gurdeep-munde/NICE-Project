"""
DAAR ingestor — parses all 13 DAAR_2025_004 TSV files into ClinicalCode records.

The 13 files split across 6 distinct schemas, detected by inspecting column headers:

  Schema               Files                              Key columns
  ─────────────────────────────────────────────────────────────────────
  medcodeid_term       ascvd, dyslipidemia, hdl,          MedCodeId | Term
                       hypertension, ldl, osa,
                       t2dm, triglycerides  (8 files)
  emis_bmi             BMI_codes                          MedCodeId | Term | SnomedCTConceptId | ...
  product_code         all_prod_codes                     code | term
  antihypertensive     antihypertensive_codes             ProdCodeId | TermfromEMIS | drugsubstancename
  llt_extended         llt_codes                          code | term | medicine
  ethnicity            ethnicity_codes                    Code | Description | SnomedCTConceptId | ...
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Optional

from nice_coderec.ingestion.schema import ClinicalCode, CodeSystem, CodeType


# ── Domain / code-type metadata derived from filename stem ──────────────────

_FILENAME_META: dict[str, dict] = {
    "bmi":              {"domain": "bmi",           "code_type": CodeType.MEASUREMENT},
    "all_prod_codes":   {"domain": "dyslipidemia",  "code_type": CodeType.MEDICATION},
    "antihypertensive": {"domain": "hypertension",  "code_type": CodeType.MEDICATION},
    "ascvd":            {"domain": "ascvd",          "code_type": CodeType.DIAGNOSIS},
    "dyslipidemia":     {"domain": "dyslipidemia",  "code_type": CodeType.DIAGNOSIS},
    "ethnicity":        {"domain": "demographic",    "code_type": CodeType.DEMOGRAPHIC},
    "hdl":              {"domain": "hdl",            "code_type": CodeType.MEASUREMENT},
    "hypertension":     {"domain": "hypertension",  "code_type": CodeType.DIAGNOSIS},
    "ldl":              {"domain": "ldl",            "code_type": CodeType.MEASUREMENT},
    "llt":              {"domain": "dyslipidemia",  "code_type": CodeType.MEDICATION},
    "osa":              {"domain": "osa",            "code_type": CodeType.DIAGNOSIS},
    "t2dm":             {"domain": "t2dm",           "code_type": CodeType.DIAGNOSIS},
    "triglycerides":    {"domain": "triglycerides",  "code_type": CodeType.MEASUREMENT},
}


def _domain_key(stem: str) -> str:
    """Extract the domain key from a DAAR filename stem.

    e.g. 'DAAR_2025_004_BMI_codes' → 'bmi'
         'DAAR_2025_004_antihypertensive_codes (2)' → 'antihypertensive'
    """
    stem = stem.lower()
    for key in _FILENAME_META:
        if key in stem:
            return key
    return "unknown"


# ── Schema detection ─────────────────────────────────────────────────────────

def _detect_schema(headers: list[str]) -> str:
    h = {c.lower().strip() for c in headers}
    if "prodcodeid" in h:
        return "antihypertensive"
    if "snomed_code" in h or "snomedctconceptid" in h and "observations" in h and "originalreadcode" in h:
        return "emis_bmi"
    if "snomedctconceptid" in h and "description" in h:
        return "ethnicity"
    if "medcodeid" in h:
        return "medcodeid_term"
    if "medicine" in h:
        return "llt_extended"
    if "code" in h and "term" in h:
        return "product_code"
    return "unknown"


# ── Per-schema parsers ────────────────────────────────────────────────────────

def _parse_medcodeid_term(row: dict, meta: dict, source_file: str) -> Optional[ClinicalCode]:
    code_id = row.get("MedCodeId", "").strip()
    term = row.get("Term", "").strip()
    if not code_id or not term:
        return None
    return ClinicalCode(
        code_id=code_id,
        code_system=CodeSystem.EMIS_PROD,
        code_type=meta["code_type"],
        term=term,
        domain=meta["domain"],
        source="DAAR",
        source_file=source_file,
    )


def _parse_emis_bmi(row: dict, meta: dict, source_file: str) -> Optional[ClinicalCode]:
    code_id = row.get("MedCodeId", "").strip()
    term = row.get("Term", "").strip()
    snomed = row.get("SnomedCTConceptId", "").strip()
    if not code_id or not term:
        return None
    alt_terms = [snomed] if snomed and snomed != code_id else []
    return ClinicalCode(
        code_id=code_id,
        code_system=CodeSystem.EMIS_PROD,
        code_type=meta["code_type"],
        term=term,
        alt_terms=alt_terms,
        domain=meta["domain"],
        source="DAAR",
        source_file=source_file,
    )


def _parse_product_code(row: dict, meta: dict, source_file: str) -> Optional[ClinicalCode]:
    code_id = row.get("code", "").strip()
    term = row.get("term", "").strip()
    if not code_id or not term:
        return None
    return ClinicalCode(
        code_id=code_id,
        code_system=CodeSystem.SNOMED_CT,
        code_type=meta["code_type"],
        term=term,
        domain=meta["domain"],
        source="DAAR",
        source_file=source_file,
    )


def _parse_antihypertensive(row: dict, meta: dict, source_file: str) -> Optional[ClinicalCode]:
    code_id = row.get("ProdCodeId", "").strip()
    term = row.get("TermfromEMIS", "").strip()
    substance = row.get("drugsubstancename", "").strip()
    if not code_id or not term:
        return None
    alt_terms = [substance] if substance else []
    return ClinicalCode(
        code_id=code_id,
        code_system=CodeSystem.EMIS_PROD,
        code_type=meta["code_type"],
        term=term,
        alt_terms=alt_terms,
        domain=meta["domain"],
        source="DAAR",
        source_file=source_file,
    )


def _parse_llt_extended(row: dict, meta: dict, source_file: str) -> Optional[ClinicalCode]:
    code_id = row.get("code", "").strip()
    term = row.get("term", "").strip()
    medicine = row.get("medicine", "").strip()
    if not code_id or not term:
        return None
    alt_terms = [medicine] if medicine else []
    return ClinicalCode(
        code_id=code_id,
        code_system=CodeSystem.SNOMED_CT,
        code_type=meta["code_type"],
        term=term,
        alt_terms=alt_terms,
        domain=meta["domain"],
        source="DAAR",
        source_file=source_file,
    )


def _parse_ethnicity(row: dict, meta: dict, source_file: str) -> Optional[ClinicalCode]:
    # Prefer SnomedCTConceptId as the canonical code; fall back to Code
    snomed = row.get("SnomedCTConceptId", "").strip()
    code_id = snomed if snomed else row.get("Code", "").strip()
    term = row.get("Description", "").strip()
    if not code_id or not term:
        return None
    census_16 = row.get("2001_census_16_grouping", "").strip()
    census_6 = row.get("2001_census_6_grouping", "").strip()
    alt_terms = [t for t in [census_16, census_6] if t]
    return ClinicalCode(
        code_id=code_id,
        code_system=CodeSystem.SNOMED_CT,
        code_type=meta["code_type"],
        term=term,
        alt_terms=alt_terms,
        domain=meta["domain"],
        source="DAAR",
        source_file=source_file,
    )


_SCHEMA_PARSERS = {
    "medcodeid_term":  _parse_medcodeid_term,
    "emis_bmi":        _parse_emis_bmi,
    "product_code":    _parse_product_code,
    "antihypertensive": _parse_antihypertensive,
    "llt_extended":    _parse_llt_extended,
    "ethnicity":       _parse_ethnicity,
}


# ── Public API ────────────────────────────────────────────────────────────────

def ingest_file(path: Path) -> tuple[list[ClinicalCode], dict]:
    """Parse a single DAAR TSV file.

    Returns:
        codes:  list of ClinicalCode records
        stats:  dict with keys: file, schema, rows_read, rows_parsed, rows_skipped
    """
    source_file = path.name
    domain_key = _domain_key(path.stem)
    meta = _FILENAME_META.get(domain_key, {"domain": domain_key, "code_type": CodeType.DIAGNOSIS})

    codes: list[ClinicalCode] = []
    rows_read = rows_skipped = 0

    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        headers = reader.fieldnames or []
        schema = _detect_schema(list(headers))
        parser = _SCHEMA_PARSERS.get(schema)

        for row in reader:
            rows_read += 1
            if parser is None:
                rows_skipped += 1
                continue
            record = parser(row, meta, source_file)
            if record is None:
                rows_skipped += 1
            else:
                codes.append(record)

    return codes, {
        "file": source_file,
        "schema": schema,
        "rows_read": rows_read,
        "rows_parsed": len(codes),
        "rows_skipped": rows_skipped,
    }


def ingest_all(daar_dir: Path) -> tuple[list[ClinicalCode], list[dict]]:
    """Parse all *.txt files in the DAAR directory.

    Returns:
        all_codes:  flat list of all ClinicalCode records
        all_stats:  one stats dict per file
    """
    all_codes: list[ClinicalCode] = []
    all_stats: list[dict] = []

    for path in sorted(daar_dir.glob("*.txt")):
        codes, stats = ingest_file(path)
        all_codes.extend(codes)
        all_stats.append(stats)

    return all_codes, all_stats
