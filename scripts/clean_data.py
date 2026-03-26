"""
clean_data.py
-------------
Data cleaning for the NICE Clinical Code Project.

Steps applied to every structured DataFrame:
  1. Normalise column names  (lowercase snake_case)
  2. Remove fully-empty rows
  3. Remove duplicate rows
  4. Handle missing values
  5. Standardise SNOMED CT concept IDs
  6. Validate expected schema (warn on mismatch)
  7. Dataset-specific cleaning

Entry point:
  clean_all_datasets(datasets)  -> dict  (same structure, cleaned)
  save_cleaned(df, path)        -> None
"""

import logging
import re
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.load_data import normalise_column_names

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Generic cleaning helpers
# ---------------------------------------------------------------------------

def remove_empty_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Drop rows where every column is NaN or empty string."""
    mask = df.replace("", np.nan).isna().all(axis=1)
    n_dropped = mask.sum()
    if n_dropped:
        logger.info(f"    Removed {n_dropped:,} fully-empty rows")
    return df[~mask].reset_index(drop=True)


def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Drop exact duplicate rows, keeping the first occurrence."""
    before = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    n_dropped = before - len(df)
    if n_dropped:
        logger.info(f"    Removed {n_dropped:,} duplicate rows")
    return df


def handle_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    """
    Replace common missing-value sentinels with NaN, then fill remaining
    string columns with empty string so downstream code handles them uniformly.
    """
    SENTINELS = ["N/A", "n/a", "NA", "na", "NULL", "null", "None", "none", "NaN", "-", "–"]
    df = df.replace(SENTINELS, np.nan)

    # For object (string) columns: fill NaN with ""
    str_cols = df.select_dtypes(include="object").columns
    df[str_cols] = df[str_cols].fillna("").astype(str).apply(lambda s: s.str.strip())

    return df


def validate_schema(df: pd.DataFrame, expected_cols: list[str], dataset_name: str) -> bool:
    """
    Warn if any expected column is absent from the DataFrame.
    Returns True if all columns present, False otherwise.
    """
    missing = [c for c in expected_cols if c not in df.columns]
    if missing:
        logger.warning(f"  [SCHEMA] {dataset_name} missing expected columns: {missing}")
        return False
    return True


# ---------------------------------------------------------------------------
# SNOMED code standardisation
# ---------------------------------------------------------------------------

def standardise_snomed_code(val) -> str:
    """
    Convert a raw SNOMED CT concept ID to a clean numeric string.
    - Strips whitespace
    - Handles float representation (e.g. 1.234e17 → '123400000000000000')
    - Returns empty string for missing / non-numeric values
    """
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return ""
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", ""):
        return ""
    # Remove any trailing .0 from float-like strings
    s = re.sub(r"\.0+$", "", s)
    # Remove non-digit characters (spaces, hyphens, etc.)
    digits_only = re.sub(r"\D", "", s)
    if digits_only:
        try:
            # Handles scientific notation like '1.23456789012345e17'
            return str(int(float(s)))
        except (ValueError, OverflowError):
            return digits_only
    return s


def standardise_snomed_column(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Apply standardise_snomed_code to every value in a column."""
    if col in df.columns:
        before_unique = df[col].nunique()
        df[col] = df[col].apply(standardise_snomed_code)
        after_unique  = df[col].nunique()
        logger.info(f"    SNOMED column '{col}': {before_unique:,} → {after_unique:,} unique values after standardisation")
    else:
        logger.warning(f"    SNOMED column '{col}' not found — skipping standardisation")
    return df


def _find_snomed_columns(df: pd.DataFrame) -> list[str]:
    """Auto-detect columns that likely contain SNOMED codes."""
    patterns = [
        r"snomed",
        r"snomedct",
        r"snomed_ct",
        r"concept_id",
        r"snomedctconceptid",
    ]
    matches = []
    for col in df.columns:
        if any(re.search(p, col, re.IGNORECASE) for p in patterns):
            matches.append(col)
    return matches


# ---------------------------------------------------------------------------
# Dataset-specific cleaning
# ---------------------------------------------------------------------------

def clean_generic(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """Apply the standard cleaning pipeline to any DataFrame."""
    logger.info(f"  Cleaning: {name}  ({df.shape[0]:,} rows)")
    df = normalise_column_names(df)
    df = remove_empty_rows(df)
    df = remove_duplicates(df)
    df = handle_missing_values(df)

    # Auto-standardise any detected SNOMED columns
    for col in _find_snomed_columns(df):
        df = standardise_snomed_column(df, col)

    return df


def clean_daar_files(daar_datasets: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Clean all DAAR code-list DataFrames."""
    logger.info("Cleaning DAAR files …")

    # Expected schemas per file (used for validation only)
    SCHEMAS = {
        "DAAR_2025_004_BMI_codes": [
            "med_code_id", "observations", "original_read_code",
            "cleansed_read_code", "term", "snomed_c_t_concept_id",
        ],
        "DAAR_2025_004_ethnicity_codes": [
            "code", "description", "snomed_c_t_concept_id",
        ],
    }

    cleaned = {}
    for name, df in daar_datasets.items():
        if df.empty:
            cleaned[name] = df
            continue
        df = clean_generic(df, name)
        if name in SCHEMAS:
            validate_schema(df, SCHEMAS[name], name)
        cleaned[name] = df

    return cleaned


def clean_pcd_refset(pcd_datasets: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Clean PCD Refset DataFrames."""
    logger.info("Cleaning PCD Refset files …")

    EXPECTED_REFSET_COLS = [
        "cluster_id", "cluster_description", "snomed_code",
        "snomed_code_description", "p_c_d_refset_i_d",
    ]

    cleaned = {}
    for name, df in pcd_datasets.items():
        if df.empty:
            cleaned[name] = df
            continue
        df = clean_generic(df, name)

        # Validate the main content file
        if "refset_content" in name.lower():
            validate_schema(df, EXPECTED_REFSET_COLS, name)
            # Standardise SNOMED code column specifically
            if "snomed_code" in df.columns:
                df = standardise_snomed_column(df, "snomed_code")

        cleaned[name] = df

    return cleaned


def clean_opcs_datasets(opcs_datasets: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Clean OPCS code DataFrames."""
    logger.info("Cleaning OPCS files …")

    cleaned = {}
    for name, df in opcs_datasets.items():
        if df.empty:
            cleaned[name] = df
            continue
        df = clean_generic(df, name)

        if name == "opcs_codes":
            validate_schema(df, ["opcs_code", "title"], name)
            # Validate OPCS code format: letter + 2 digits + optional .digit
            if "opcs_code" in df.columns:
                valid_mask = df["opcs_code"].str.match(r"^[A-Z]\d{2}(\.\d)?$", na=False)
                n_invalid = (~valid_mask).sum()
                if n_invalid:
                    logger.warning(f"    {n_invalid:,} OPCS codes don't match expected pattern")

        cleaned[name] = df

    return cleaned


def clean_snomed_excel(snomed_datasets: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """
    Clean SNOMED code usage Excel sheets.
    Main output: a single combined 'snomed_primary' DataFrame.
    """
    logger.info("Cleaning SNOMED Excel …")

    cleaned = {}
    combined_frames = []

    for sheet_name, df in snomed_datasets.items():
        if df.empty:
            cleaned[sheet_name] = df
            continue
        df = clean_generic(df, f"snomed[{sheet_name}]")

        # Auto-detect and standardise all SNOMED columns
        for col in _find_snomed_columns(df):
            df = standardise_snomed_column(df, col)

        cleaned[sheet_name] = df
        combined_frames.append(df)

    # Build a combined view if multiple sheets share similar structures
    if len(combined_frames) == 1:
        cleaned["_primary"] = combined_frames[0]
    elif len(combined_frames) > 1:
        try:
            combined = pd.concat(combined_frames, ignore_index=True)
            combined = remove_duplicates(combined)
            cleaned["_primary"] = combined
            logger.info(f"    Combined {len(combined_frames)} SNOMED sheets → {len(combined):,} rows")
        except Exception as exc:
            logger.warning(f"    Could not combine SNOMED sheets: {exc}")
            cleaned["_primary"] = combined_frames[0]

    return cleaned


def clean_business_rules(biz_datasets: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Clean Business Rules Excel sheets."""
    logger.info("Cleaning Business Rules Excel …")

    cleaned = {}
    for sheet_name, df in biz_datasets.items():
        if df.empty:
            cleaned[sheet_name] = df
            continue
        df = clean_generic(df, f"business_rules[{sheet_name}]")
        cleaned[sheet_name] = df

    return cleaned


def clean_qof_to_summary(qof_datasets: dict[str, dict]) -> pd.DataFrame:
    """
    Convert QOF Word document data to a summary DataFrame.
    Returns one row per condition with metadata.
    """
    logger.info("Building QOF summary table …")
    rows = []
    for condition_key, data in qof_datasets.items():
        rows.append({
            "condition_key"   : condition_key,
            "condition_name"  : data.get("condition", ""),
            "filename"        : data.get("filename", ""),
            "paragraph_count" : len(data.get("paragraphs", [])),
            "table_count"     : len(data.get("tables", [])),
            "text_length_chars": len(data.get("full_text", "")),
        })
    df = pd.DataFrame(rows).sort_values("condition_key").reset_index(drop=True)
    logger.info(f"  QOF summary: {len(df)} conditions")
    return df


# ---------------------------------------------------------------------------
# Save helper
# ---------------------------------------------------------------------------

def save_cleaned(df: pd.DataFrame, path: str | Path) -> None:
    """Save a cleaned DataFrame to CSV, creating parent directories as needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8")
    logger.info(f"  Saved → {path}  ({len(df):,} rows, {df.shape[1]} cols)")


# ---------------------------------------------------------------------------
# Master cleaning orchestrator
# ---------------------------------------------------------------------------

def clean_all_datasets(datasets: dict, project_root: Path | None = None) -> dict:
    """
    Clean every sub-dataset and return a cleaned copy.

    Also saves:
      processed_datasets/snomed_cleaned.csv   ← primary output
      processed_datasets/pcd_refset_cleaned.csv
      processed_datasets/opcs_codes_cleaned.csv
      processed_datasets/daar_combined_cleaned.csv
      processed_datasets/qof_conditions_summary.csv
    """
    # Resolve output directory against project root so paths are always absolute
    if project_root is None:
        project_root = Path(__file__).parent.parent
    out = project_root / "processed_datasets"

    cleaned = {}

    # --- DAAR ---
    if "daar" in datasets:
        cleaned["daar"] = clean_daar_files(datasets["daar"])
        frames = [df.assign(source_file=name) for name, df in cleaned["daar"].items() if not df.empty]
        if frames:
            combined_daar = pd.concat(frames, ignore_index=True)
            save_cleaned(combined_daar, out / "daar_combined_cleaned.csv")

    # --- PCD ---
    if "pcd" in datasets:
        cleaned["pcd"] = clean_pcd_refset(datasets["pcd"])
        main_refset = cleaned["pcd"].get("Refset_Content")
        if main_refset is not None and not main_refset.empty:
            save_cleaned(main_refset, out / "pcd_refset_cleaned.csv")

    # --- OPCS ---
    if "opcs" in datasets:
        cleaned["opcs"] = clean_opcs_datasets(datasets["opcs"])
        opcs_codes = cleaned["opcs"].get("opcs_codes")
        if opcs_codes is not None and not opcs_codes.empty:
            save_cleaned(opcs_codes, out / "opcs_codes_cleaned.csv")

    # --- SNOMED (primary output) ---
    if "snomed" in datasets:
        cleaned["snomed"] = clean_snomed_excel(datasets["snomed"])
        primary = cleaned["snomed"].get("_primary")
        if primary is not None and not primary.empty:
            save_cleaned(primary, out / "snomed_cleaned.csv")

    # --- Business Rules ---
    if "business_rules" in datasets:
        cleaned["business_rules"] = clean_business_rules(datasets["business_rules"])

    # --- QOF ---
    if "qof" in datasets:
        qof_summary = clean_qof_to_summary(datasets["qof"])
        cleaned["qof_summary"] = qof_summary
        save_cleaned(qof_summary, out / "qof_conditions_summary.csv")

    logger.info(f"Cleaning complete. All cleaned files saved to {out}")
    return cleaned
