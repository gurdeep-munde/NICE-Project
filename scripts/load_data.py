"""
load_data.py
------------
Loads all raw datasets for the NICE Clinical Code Project.

Handles:
  - DAAR        : tab-separated .txt files (13 files, varying schemas)
  - OPCS        : XML files (codes, metadata, ToCE)
  - PCD Refset  : tab-separated .txt files (3 dated versions — uses latest)
  - QOF         : .docx Word documents (26 condition files)
  - SNOMED      : .xlsx Excel workbook
  - Biz Rules   : .xlsm Excel macro workbook

Entry point: load_all_datasets(raw_dir) -> dict[str, dict | pd.DataFrame]
"""

import logging
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Generic helpers
# ---------------------------------------------------------------------------

def normalise_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Convert column names to lowercase snake_case."""
    def to_snake(name: str) -> str:
        name = str(name).strip()
        name = re.sub(r"[\s\-]+", "_", name)          # spaces / hyphens → _
        name = re.sub(r"[^\w]", "", name)              # remove non-word chars
        name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)  # ABCDef → ABC_Def
        name = re.sub(r"([a-z\d])([A-Z])", r"\1_\2", name)      # camelCase → snake
        return name.lower().strip("_")

    df.columns = [to_snake(c) for c in df.columns]
    return df


def print_metadata(df: pd.DataFrame, name: str) -> None:
    """Print shape, column dtypes, and missing-value counts for a DataFrame."""
    logger.info("=" * 60)
    logger.info(f"Dataset : {name}")
    logger.info(f"Shape   : {df.shape[0]:,} rows × {df.shape[1]} cols")
    logger.info("Columns / dtypes:")
    for col in df.columns:
        n_missing = df[col].isna().sum()
        pct = 100 * n_missing / len(df) if len(df) else 0
        logger.info(f"  {col:<40} {str(df[col].dtype):<12} missing={n_missing:,} ({pct:.1f}%)")
    logger.info("=" * 60)


def _detect_delimiter(path: Path) -> str:
    """Sniff the delimiter of the first non-empty line in a text file."""
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if line:
                tabs   = line.count("\t")
                commas = line.count(",")
                pipes  = line.count("|")
                return "\t" if tabs >= commas and tabs >= pipes else ("|" if pipes > commas else ",")
    return "\t"


def load_txt_file(path: Path) -> pd.DataFrame:
    """Load a delimited text file (auto-detects separator). Returns normalised DataFrame."""
    sep = _detect_delimiter(path)
    try:
        df = pd.read_csv(
            path,
            sep=sep,
            encoding="utf-8",
            errors="replace",
            low_memory=False,
            dtype=str,          # read everything as string to preserve code formats
        )
        df = normalise_column_names(df)
        df = df.loc[:, ~df.columns.str.startswith("unnamed")]  # drop unnamed index cols
        logger.info(f"  Loaded TXT  : {path.name}  →  {df.shape[0]:,} rows, {df.shape[1]} cols")
        return df
    except Exception as exc:
        logger.error(f"  FAILED to load {path.name}: {exc}")
        return pd.DataFrame()


def load_excel_file(path: Path) -> dict[str, pd.DataFrame]:
    """Load all sheets from an Excel or xlsm workbook. Returns {sheet_name: DataFrame}."""
    result = {}
    try:
        xl = pd.ExcelFile(path, engine="openpyxl")
        for sheet in xl.sheet_names:
            try:
                df = xl.parse(sheet, dtype=str)
                df = normalise_column_names(df)
                df = df.loc[:, ~df.columns.str.startswith("unnamed")]
                result[sheet] = df
                logger.info(f"  Loaded XLSX : {path.name}[{sheet}]  →  {df.shape[0]:,} rows, {df.shape[1]} cols")
            except Exception as exc:
                logger.warning(f"  Could not parse sheet '{sheet}' in {path.name}: {exc}")
    except Exception as exc:
        logger.error(f"  FAILED to load Excel {path.name}: {exc}")
    return result


# ---------------------------------------------------------------------------
# OPCS XML loaders
# ---------------------------------------------------------------------------

def load_opcs_codes_xml(path: Path) -> pd.DataFrame:
    """
    Parse OPCS CodesAndTitles XML.
    Schema: <dsv xmlns="https://www.digital.nhs.uk/opcs/codes">
              <code CODE="A01" TITLE="Major excision..."/>
            </dsv>
    """
    ns = "https://www.digital.nhs.uk/opcs/codes"
    try:
        tree = ET.parse(path)
        root = tree.getroot()
        records = [
            {"opcs_code": elem.get("CODE"), "title": elem.get("TITLE")}
            for elem in root.iter(f"{{{ns}}}code")
        ]
        df = pd.DataFrame(records)
        logger.info(f"  Loaded OPCS codes XML  : {len(df):,} records")
        return df
    except Exception as exc:
        logger.error(f"  FAILED to parse OPCS codes XML: {exc}")
        return pd.DataFrame()


def load_opcs_toce_xml(path: Path) -> pd.DataFrame:
    """
    Parse OPCS Table of Coding Equivalences XML.
    Schema: <dsv xmlns="https://www.digital.nhs.uk/opcs/toce">
              <toce OPCS_42="..." OPCS_43="..." ... OPCS_411="..."
                    DESCRIPTION="..." NOTES="..."/>
            </dsv>
    """
    ns = "https://www.digital.nhs.uk/opcs/toce"
    try:
        tree = ET.parse(path)
        root = tree.getroot()
        records = [elem.attrib for elem in root.iter(f"{{{ns}}}toce")]
        df = pd.DataFrame(records)
        df = normalise_column_names(df)
        logger.info(f"  Loaded OPCS ToCE XML   : {len(df):,} records")
        return df
    except Exception as exc:
        logger.error(f"  FAILED to parse OPCS ToCE XML: {exc}")
        return pd.DataFrame()


def load_opcs_metadata_xml(path: Path) -> pd.DataFrame:
    """
    Parse OPCS Metadata XML — flattens all leaf elements into rows.
    """
    try:
        tree = ET.parse(path)
        root = tree.getroot()
        records = []

        def _flatten(elem, prefix=""):
            tag = re.sub(r"\{[^}]+\}", "", elem.tag)  # strip namespace
            full_tag = f"{prefix}{tag}" if prefix else tag
            attribs  = {f"{full_tag}_{k}": v for k, v in elem.attrib.items()}
            if elem.text and elem.text.strip():
                attribs[full_tag] = elem.text.strip()
            children = list(elem)
            if children:
                for child in children:
                    _flatten(child, prefix=f"{full_tag}_")
            elif attribs:
                records.append(attribs)

        _flatten(root)
        df = pd.DataFrame(records).fillna("")
        df = normalise_column_names(df)
        logger.info(f"  Loaded OPCS metadata   : {len(df):,} records, {df.shape[1]} cols")
        return df
    except Exception as exc:
        logger.error(f"  FAILED to parse OPCS metadata XML: {exc}")
        return pd.DataFrame()


# ---------------------------------------------------------------------------
# Word document loader (QOF .docx files)
# ---------------------------------------------------------------------------

def load_docx_file(path: Path) -> dict:
    """
    Extract text and tables from a .docx Word document.
    Returns:
        {
          'filename'  : str,
          'condition' : str,    # inferred from filename
          'paragraphs': [str],
          'tables'    : [pd.DataFrame],
          'full_text' : str,
        }
    """
    try:
        from docx import Document  # python-docx
        doc = Document(str(path))

        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]

        tables = []
        for tbl in doc.tables:
            rows = [[cell.text.strip() for cell in row.cells] for row in tbl.rows]
            if rows:
                try:
                    df_tbl = pd.DataFrame(rows[1:], columns=rows[0])
                    df_tbl = normalise_column_names(df_tbl)
                    tables.append(df_tbl)
                except Exception:
                    pass  # malformed table — skip

        condition = path.stem.split("_v")[0].replace("_", " ").title()

        logger.info(
            f"  Loaded DOCX : {path.name}  →  {len(paragraphs)} paragraphs, {len(tables)} tables"
        )
        return {
            "filename"  : path.name,
            "condition" : condition,
            "paragraphs": paragraphs,
            "tables"    : tables,
            "full_text" : "\n".join(paragraphs),
        }
    except Exception as exc:
        logger.error(f"  FAILED to load DOCX {path.name}: {exc}")
        return {"filename": path.name, "condition": "", "paragraphs": [], "tables": [], "full_text": ""}


# ---------------------------------------------------------------------------
# Dataset-level loaders
# ---------------------------------------------------------------------------

def load_daar_dataset(daar_dir: Path) -> dict[str, pd.DataFrame]:
    """Load all 13 DAAR tab-separated .txt files."""
    logger.info("Loading DAAR dataset …")
    result = {}
    for txt_path in sorted(daar_dir.glob("*.txt")):
        key = txt_path.stem
        result[key] = load_txt_file(txt_path)
    logger.info(f"  DAAR: {len(result)} files loaded")
    return result


def load_pcd_dataset(pcd_dir: Path) -> dict[str, pd.DataFrame]:
    """
    Load PCD Refset text files — uses the LATEST dated version only (20260212).
    Loads:
      - PCD_Refset_Content.txt
      - PCD_Output_Descriptions.txt
      - PCD_Ruleset_Full_Name_Mappings.txt
      - PCD_Service_Full_Name_Mappings.txt
    Skips the very large *_by_Output.txt files (46 MB each) by default.
    """
    logger.info("Loading PCD Refset dataset …")

    all_files = sorted(pcd_dir.glob("*.txt"))

    # Group files by date prefix; pick the latest (highest) date
    dated: dict[str, list[Path]] = {}
    for fp in all_files:
        match = re.match(r"^(\d{8})_", fp.name)
        if match:
            dated.setdefault(match.group(1), []).append(fp)

    if not dated:
        logger.warning("  No dated PCD files found.")
        return {}

    latest_date = max(dated.keys())
    logger.info(f"  Using latest PCD version: {latest_date}")

    result = {}
    for fp in dated[latest_date]:
        # Skip the very large _by_Output files to keep memory manageable
        if "_by_Output" in fp.name:
            logger.info(f"  Skipping large file (use pandas chunking if needed): {fp.name}")
            continue
        key = re.sub(rf"^{latest_date}_PCD_", "", fp.stem)
        result[key] = load_txt_file(fp)

    logger.info(f"  PCD: {len(result)} files loaded (date={latest_date})")
    return result


def load_opcs_dataset(opcs_dir: Path) -> dict[str, pd.DataFrame]:
    """Load OPCS XML files (codes, metadata, ToCE)."""
    logger.info("Loading OPCS dataset …")
    result = {}

    for xml_path in sorted(opcs_dir.glob("*.xml")):
        name_lower = xml_path.name.lower()
        if "codesandtitles" in name_lower or "codes" in name_lower and "meta" not in name_lower and "toce" not in name_lower:
            result["opcs_codes"] = load_opcs_codes_xml(xml_path)
        elif "toce" in name_lower or "toc" in name_lower:
            result["opcs_toce"] = load_opcs_toce_xml(xml_path)
        elif "metadata" in name_lower or "meta" in name_lower:
            result["opcs_metadata"] = load_opcs_metadata_xml(xml_path)

    logger.info(f"  OPCS: {len(result)} XML datasets loaded")
    return result


def load_qof_dataset(qof_dir: Path) -> dict[str, dict]:
    """Load all 26 QOF .docx business-rule documents."""
    logger.info("Loading QOF dataset …")
    result = {}
    for docx_path in sorted(qof_dir.glob("*.docx")):
        condition_key = docx_path.stem.split("_v")[0].lower()
        result[condition_key] = load_docx_file(docx_path)
    logger.info(f"  QOF: {len(result)} condition documents loaded")
    return result


def load_snomed_excel(path: Path) -> dict[str, pd.DataFrame]:
    """Load SNOMED_code_usage_2024-25.xlsx — all sheets."""
    logger.info(f"Loading SNOMED Excel: {path.name} …")
    return load_excel_file(path)


def load_business_rules_excel(path: Path) -> dict[str, pd.DataFrame]:
    """Load Business_Rules_Combined_Change_Log .xlsm — all sheets."""
    logger.info(f"Loading Business Rules Excel: {path.name} …")
    return load_excel_file(path)


# ---------------------------------------------------------------------------
# Master loader
# ---------------------------------------------------------------------------

def load_all_datasets(raw_dir: str | Path) -> dict:
    """
    Load every dataset under raw_dir.

    Returns a nested dict:
        {
          'daar'           : {filename_stem: pd.DataFrame, ...},
          'pcd'            : {file_key: pd.DataFrame, ...},
          'opcs'           : {dataset_key: pd.DataFrame, ...},
          'qof'            : {condition_key: dict, ...},
          'snomed'         : {sheet_name: pd.DataFrame, ...},
          'business_rules' : {sheet_name: pd.DataFrame, ...},
        }
    """
    raw_dir = Path(raw_dir)
    logger.info(f"Loading all datasets from: {raw_dir}")

    datasets = {}

    # DAAR
    daar_dir = raw_dir / "DAAR"
    if daar_dir.exists():
        datasets["daar"] = load_daar_dataset(daar_dir)

    # PCD Refset
    pcd_dir = raw_dir / "PCD_Refset_Content_text_files"
    if pcd_dir.exists():
        datasets["pcd"] = load_pcd_dataset(pcd_dir)

    # OPCS
    opcs_dir = raw_dir / "OPCS Datafiles"
    if opcs_dir.exists():
        datasets["opcs"] = load_opcs_dataset(opcs_dir)

    # QOF — handle the slight typo in the folder name
    qof_candidates = [
        raw_dir / "QOF_2024_25_v49_tracked_chnages_showing_business_rules",
        raw_dir / "QOF_2024_25_v49_tracked_changes_showing_business_rules",
    ]
    for qof_dir in qof_candidates:
        if qof_dir.exists():
            datasets["qof"] = load_qof_dataset(qof_dir)
            break

    # SNOMED Excel
    snomed_path = raw_dir / "SNOMED_code_usage_2024-25.xlsx"
    if snomed_path.exists():
        datasets["snomed"] = load_snomed_excel(snomed_path)

    # Business Rules xlsm
    biz_path = raw_dir / "Business_Rules_Combined_Change_Log_QOF+2024-25_v49.1.xlsm"
    if biz_path.exists():
        datasets["business_rules"] = load_business_rules_excel(biz_path)

    logger.info("All datasets loaded.")
    return datasets
