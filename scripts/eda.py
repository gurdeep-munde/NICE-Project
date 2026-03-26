"""
eda.py
------
Exploratory Data Analysis for the NICE Clinical Code Project.

Produces for each dataset:
  - Summary statistics (logged to console)
  - Missingness heatmap
  - Top-N value frequency bar charts
  - SNOMED code frequency chart
  - Anomaly detection report (logged)
  - Correlation heatmap (numeric columns only)

All plots saved to:   processed_datasets/eda_reports/<dataset_name>/
Written EDA report:   processed_datasets/eda_reports/snomed_summary.md

Entry point:
  run_eda(datasets, output_dir)
"""

import logging
import textwrap
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")   # non-interactive backend — safe for scripts
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------
sns.set_theme(style="whitegrid", palette="muted", font_scale=1.1)
FIGURE_DPI = 150

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def _safe_save(fig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=FIGURE_DPI, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"    Saved plot → {path.name}")


def _sample_for_plot(df: pd.DataFrame, max_rows: int = 5000) -> pd.DataFrame:
    """Sample large DataFrames to keep plots readable."""
    if len(df) > max_rows:
        return df.sample(max_rows, random_state=42)
    return df


# ---------------------------------------------------------------------------
# Individual plot functions
# ---------------------------------------------------------------------------

def plot_missingness(df: pd.DataFrame, name: str, output_dir: Path) -> None:
    """
    Missingness heatmap using missingno (falls back to seaborn if unavailable).
    Skips columns with zero missing values.
    """
    cols_with_missing = [c for c in df.columns if df[c].replace("", np.nan).isna().any()]
    if not cols_with_missing:
        logger.info(f"    [{name}] No missing values — skipping missingness plot")
        return

    sample = _sample_for_plot(df[cols_with_missing], max_rows=3000)

    try:
        import missingno as msno
        fig, ax = plt.subplots(figsize=(max(10, len(cols_with_missing) * 0.6), 6))
        msno.matrix(sample, ax=ax, sparkline=False, color=(0.25, 0.45, 0.70))
        ax.set_title(f"Missingness Matrix — {name}", pad=12)
        _safe_save(fig, output_dir / "missingness_heatmap.png")
    except ImportError:
        # Fallback: seaborn heatmap
        numeric = sample.replace("", np.nan).isna().astype(int)
        fig, ax = plt.subplots(figsize=(max(10, len(cols_with_missing) * 0.6), 6))
        sns.heatmap(numeric.T, ax=ax, cmap="Blues", cbar=False, yticklabels=True)
        ax.set_title(f"Missingness Heatmap — {name}", pad=12)
        ax.set_xlabel("Row index (sample)")
        _safe_save(fig, output_dir / "missingness_heatmap.png")


def plot_top_n_values(
    df: pd.DataFrame,
    col: str,
    name: str,
    output_dir: Path,
    n: int = 20,
) -> None:
    """Bar chart of the top-N most frequent values in a column."""
    series = df[col].replace("", np.nan).dropna()
    if series.empty:
        return

    counts = series.value_counts().head(n)
    fig, ax = plt.subplots(figsize=(12, max(5, n * 0.35)))
    bars = ax.barh(counts.index[::-1].astype(str), counts.values[::-1], color="#4C72B0")
    ax.set_xlabel("Count")
    ax.set_title(f"Top {n} values — {name} / {col}", pad=10)

    # Add count labels on bars
    for bar, val in zip(bars, counts.values[::-1]):
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                f"{val:,}", va="center", fontsize=9)

    plt.tight_layout()
    safe_col = re.sub(r"[^\w]", "_", col)
    _safe_save(fig, output_dir / f"top_{n}_{safe_col}.png")


def plot_snomed_frequency(
    df: pd.DataFrame,
    snomed_col: str,
    output_dir: Path,
    top_n: int = 30,
) -> None:
    """Horizontal bar chart of SNOMED code occurrence frequency."""
    series = df[snomed_col].replace("", np.nan).dropna()
    if series.empty:
        logger.warning(f"    SNOMED column '{snomed_col}' is empty — skipping frequency plot")
        return

    counts = series.value_counts().head(top_n)
    fig, ax = plt.subplots(figsize=(14, max(6, top_n * 0.4)))
    palette = sns.color_palette("Blues_r", len(counts))
    bars = ax.barh(counts.index[::-1].astype(str), counts.values[::-1], color=palette[::-1])
    ax.set_xlabel("Frequency")
    ax.set_title(f"Top {top_n} SNOMED Code Frequencies — {snomed_col}", pad=10)

    for bar, val in zip(bars, counts.values[::-1]):
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                f"{val:,}", va="center", fontsize=8)

    plt.tight_layout()
    _safe_save(fig, output_dir / "snomed_code_frequency.png")


def plot_numeric_distributions(df: pd.DataFrame, name: str, output_dir: Path) -> None:
    """Histogram for each numeric column."""
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not num_cols:
        return

    for col in num_cols[:8]:   # cap at 8 to avoid excessive plots
        series = df[col].dropna()
        if series.nunique() < 2:
            continue
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.hist(series, bins=40, color="#4C72B0", edgecolor="white", linewidth=0.5)
        ax.set_title(f"Distribution — {name} / {col}", pad=10)
        ax.set_xlabel(col)
        ax.set_ylabel("Count")
        safe_col = re.sub(r"[^\w]", "_", col)
        _safe_save(fig, output_dir / f"dist_{safe_col}.png")


def plot_correlations(df: pd.DataFrame, name: str, output_dir: Path) -> None:
    """Correlation heatmap for numeric columns (only if >= 2 numeric cols)."""
    num_df = df.select_dtypes(include=[np.number])
    if num_df.shape[1] < 2:
        return

    corr = num_df.corr()
    fig, ax = plt.subplots(figsize=(max(6, num_df.shape[1]), max(5, num_df.shape[1] - 1)))
    sns.heatmap(corr, ax=ax, annot=True, fmt=".2f", cmap="coolwarm",
                center=0, linewidths=0.5, square=True)
    ax.set_title(f"Correlation Heatmap — {name}", pad=12)
    plt.tight_layout()
    _safe_save(fig, output_dir / "correlation_heatmap.png")


# ---------------------------------------------------------------------------
# Summary statistics
# ---------------------------------------------------------------------------

def summary_stats(df: pd.DataFrame, name: str) -> dict:
    """
    Compute and log summary statistics. Returns a dict of key metrics.
    """
    logger.info(f"  Summary stats: {name}  ({df.shape[0]:,} rows × {df.shape[1]} cols)")

    info = {
        "name"       : name,
        "rows"       : df.shape[0],
        "cols"       : df.shape[1],
        "columns"    : list(df.columns),
        "dtypes"     : df.dtypes.astype(str).to_dict(),
        "missing"    : {},
        "top_values" : {},
        "unique_counts": {},
    }

    for col in df.columns:
        n_miss = df[col].replace("", np.nan).isna().sum()
        pct_miss = 100 * n_miss / len(df) if len(df) else 0
        info["missing"][col] = {"count": int(n_miss), "pct": round(pct_miss, 2)}
        info["unique_counts"][col] = int(df[col].nunique())

        # Top 5 values for string columns
        if df[col].dtype == object:
            top5 = df[col].replace("", np.nan).dropna().value_counts().head(5)
            info["top_values"][col] = top5.to_dict()

    return info


def detect_anomalies(df: pd.DataFrame, name: str) -> list[str]:
    """
    Detect and log anomalies. Returns a list of anomaly descriptions.
    """
    anomalies = []

    # High missingness columns (> 50%)
    for col in df.columns:
        n_miss = df[col].replace("", np.nan).isna().sum()
        pct = 100 * n_miss / len(df) if len(df) else 0
        if pct > 50:
            msg = f"Column '{col}' has {pct:.1f}% missing values"
            anomalies.append(msg)
            logger.warning(f"    [ANOMALY] {name}: {msg}")

    # Near-duplicate columns (same values)
    cols = df.columns.tolist()
    for i, c1 in enumerate(cols):
        for c2 in cols[i+1:]:
            if df[c1].equals(df[c2]):
                msg = f"Columns '{c1}' and '{c2}' are identical"
                anomalies.append(msg)
                logger.warning(f"    [ANOMALY] {name}: {msg}")

    # Constant columns
    for col in df.columns:
        if df[col].nunique() <= 1:
            msg = f"Column '{col}' is constant (only 1 unique value)"
            anomalies.append(msg)
            logger.warning(f"    [ANOMALY] {name}: {msg}")

    # SNOMED code length anomalies (valid range: 6–18 digits)
    for col in df.columns:
        if "snomed" in col.lower() and "code" in col.lower():
            codes = df[col].replace("", np.nan).dropna().astype(str)
            invalid = codes[~codes.str.match(r"^\d{6,18}$")]
            if len(invalid) > 0:
                msg = f"Column '{col}' has {len(invalid):,} values outside valid SNOMED range (6–18 digits)"
                anomalies.append(msg)
                logger.warning(f"    [ANOMALY] {name}: {msg}")

    if not anomalies:
        logger.info(f"    [{name}] No anomalies detected")

    return anomalies


# ---------------------------------------------------------------------------
# Dataset-level EDA runners
# ---------------------------------------------------------------------------

import re   # needed for safe_col filename generation


def _run_eda_on_dataframe(df: pd.DataFrame, name: str, output_dir: Path) -> dict:
    """Run the full EDA suite on a single DataFrame."""
    if df is None or df.empty:
        logger.info(f"  Skipping empty DataFrame: {name}")
        return {}

    _ensure_dir(output_dir)
    logger.info(f"  Running EDA: {name}")

    stats     = summary_stats(df, name)
    anomalies = detect_anomalies(df, name)
    stats["anomalies"] = anomalies

    plot_missingness(df, name, output_dir)
    plot_numeric_distributions(df, name, output_dir)
    plot_correlations(df, name, output_dir)

    # Plot top-20 values for key string columns (limit to first 4 cols)
    str_cols = df.select_dtypes(include="object").columns.tolist()
    for col in str_cols[:4]:
        if df[col].nunique() > 1:
            plot_top_n_values(df, col, name, output_dir)

    # SNOMED frequency plot
    snomed_cols = [c for c in df.columns if "snomed" in c.lower() and "code" in c.lower()]
    for sc in snomed_cols[:1]:
        plot_snomed_frequency(df, sc, output_dir)

    return stats


def run_eda(datasets: dict, output_root: str | Path) -> dict:
    """
    Run EDA on all cleaned datasets.

    Args:
        datasets   : cleaned datasets dict from clean_all_datasets()
        output_root: directory where reports/plots are saved

    Returns:
        all_stats dict used by generate_snomed_report()
    """
    output_root = Path(output_root)
    all_stats   = {}

    # --- SNOMED (primary EDA target) ---
    snomed_dir = output_root / "snomed"
    snomed_datasets = datasets.get("snomed", {})
    for sheet, df in snomed_datasets.items():
        if sheet.startswith("_"):
            key = "snomed_primary"
        else:
            key = f"snomed_{sheet}"
        stats = _run_eda_on_dataframe(df, key, snomed_dir)
        all_stats[key] = stats

    # --- DAAR ---
    for fname, df in datasets.get("daar", {}).items():
        stats = _run_eda_on_dataframe(df, fname, output_root / "daar" / fname)
        all_stats[f"daar_{fname}"] = stats

    # --- PCD ---
    for fname, df in datasets.get("pcd", {}).items():
        stats = _run_eda_on_dataframe(df, fname, output_root / "pcd" / fname)
        all_stats[f"pcd_{fname}"] = stats

    # --- OPCS ---
    for key, df in datasets.get("opcs", {}).items():
        stats = _run_eda_on_dataframe(df, key, output_root / "opcs" / key)
        all_stats[f"opcs_{key}"] = stats

    # --- QOF summary table ---
    qof_summary = datasets.get("qof_summary")
    if qof_summary is not None and not qof_summary.empty:
        stats = _run_eda_on_dataframe(qof_summary, "qof_summary", output_root / "qof")
        all_stats["qof_summary"] = stats

    # --- Business Rules ---
    for sheet, df in datasets.get("business_rules", {}).items():
        stats = _run_eda_on_dataframe(df, f"biz_rules_{sheet}", output_root / "business_rules" / sheet)
        all_stats[f"biz_rules_{sheet}"] = stats

    # Generate written report
    generate_snomed_report(datasets, all_stats, output_root / "snomed_summary.md")

    logger.info(f"EDA complete. Reports saved to: {output_root}")
    return all_stats


# ---------------------------------------------------------------------------
# Written EDA report
# ---------------------------------------------------------------------------

def generate_snomed_report(
    datasets: dict,
    all_stats: dict,
    output_path: Path,
) -> None:
    """
    Generate a Markdown EDA summary report covering all datasets,
    with a focus on SNOMED CT codes.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    lines = [
        f"# NICE Clinical Code Project — EDA Summary Report",
        f"",
        f"**Generated:** {now}",
        f"",
        f"---",
        f"",
        f"## 1. Overview",
        f"",
        f"This report summarises the Exploratory Data Analysis (EDA) performed on all",
        f"raw datasets provided for the NICE Clinical Code Project (Phase 1).",
        f"The primary focus is on SNOMED CT code usage, but all datasets are covered.",
        f"",
        f"### Datasets Included",
        f"",
        f"| Dataset | Description | File Type |",
        f"|---------|-------------|-----------|",
        f"| **SNOMED** | SNOMED CT code usage statistics 2024–25 | .xlsx |",
        f"| **DAAR** | Clinical code lists (ASCVD, hypertension, diabetes, etc.) | .txt (13 files) |",
        f"| **PCD Refset** | Primary Care Domain reference sets (latest: 20260212) | .txt |",
        f"| **OPCS** | Surgical procedure codes v4.11 (November 2025) | .xml |",
        f"| **QOF** | Quality & Outcomes Framework 2024–25 business rules | .docx (26 files) |",
        f"| **Business Rules** | Combined QOF change log v49.1 | .xlsm |",
        f"",
        f"---",
        f"",
    ]

    # --- Per-dataset sections ---
    def _section(title: str, key_prefix: str) -> list[str]:
        section = [f"## {title}", f""]
        relevant = {k: v for k, v in all_stats.items() if k.startswith(key_prefix) and v}
        if not relevant:
            section += ["*No data loaded for this dataset.*", ""]
            return section

        for key, stats in relevant.items():
            section += [
                f"### {key}",
                f"",
                f"- **Rows:** {stats.get('rows', 'N/A'):,}" if isinstance(stats.get('rows'), int) else f"- **Rows:** N/A",
                f"- **Columns:** {stats.get('cols', 'N/A')}",
                f"",
                f"**Column inventory:**",
                f"",
                f"| Column | Unique Values | Missing % |",
                f"|--------|--------------|-----------|",
            ]
            for col in stats.get("columns", []):
                uniq = stats.get("unique_counts", {}).get(col, "?")
                miss = stats.get("missing", {}).get(col, {})
                miss_pct = miss.get("pct", 0) if isinstance(miss, dict) else 0
                section.append(f"| `{col}` | {uniq:,} | {miss_pct:.1f}% |")

            anomalies = stats.get("anomalies", [])
            if anomalies:
                section += [
                    f"",
                    f"**Data Quality Issues:**",
                    f"",
                ]
                for a in anomalies:
                    section.append(f"- {a}")

            section.append("")

        return section

    lines += _section("2. SNOMED CT Code Usage", "snomed")
    lines += _section("3. DAAR Clinical Code Lists", "daar")
    lines += _section("4. PCD Refset Content", "pcd")
    lines += _section("5. OPCS Procedure Codes", "opcs")
    lines += _section("6. QOF Business Rules", "qof")
    lines += _section("7. Business Rules Change Log", "biz_rules")

    # --- Key insights section ---
    total_rows = sum(
        s.get("rows", 0)
        for s in all_stats.values()
        if isinstance(s, dict) and isinstance(s.get("rows"), int)
    )
    lines += [
        f"---",
        f"",
        f"## 8. Key Insights",
        f"",
        f"- **Total records processed across all structured datasets:** {total_rows:,}",
        f"",
        f"### SNOMED CT",
        f"- SNOMED CT concept IDs have been standardised to clean numeric strings (6–18 digits).",
        f"- Float representations (e.g. `1.23e17`) were converted to full integer strings.",
        f"- Codes outside the 6–18 digit range are flagged as anomalies for review.",
        f"",
        f"### DAAR",
        f"- 13 code-list files covering conditions: antihypertensives, ASCVD, BMI, dyslipidaemia,",
        f"  ethnicity, HDL/LDL/triglycerides, hypertension, OSA, LLT, type 2 diabetes.",
        f"- Files have varying schemas — some contain product codes, others medical codes with SNOMED mappings.",
        f"",
        f"### PCD Refset",
        f"- Three dated versions available (20250912, 20251211, 20260212). Latest used.",
        f"- The main `Refset_Content` file maps clinical clusters to SNOMED codes and service rulesets.",
        f"- The `_by_Output` files (46 MB each) were excluded from initial loading — load with chunking if needed.",
        f"",
        f"### OPCS",
        f"- Version 4.11 (November 2025). Code format: `[A-Z]\\d{{2}}(\\.\\d)?`",
        f"- Includes codes, metadata, and Table of Coding Equivalences (v4.2 → v4.11 mappings).",
        f"",
        f"### QOF",
        f"- 26 Word documents with tracked changes for conditions including Asthma, Diabetes, Stroke, etc.",
        f"- Two files are v49.1 (Asthma, Cholesterol); remainder are v49.0.",
        f"- Raw text and tables extracted — structured rule parsing recommended for Phase 2.",
        f"",
        f"---",
        f"",
        f"## 9. Recommended Transformations for Phase 2",
        f"",
        f"1. **SNOMED enrichment**: Join SNOMED usage data with PCD Refset to map codes → clinical clusters.",
        f"2. **DAAR integration**: Normalise all DAAR files to a unified schema `(code, term, snomed_id, condition)`.",
        f"3. **OPCS ↔ SNOMED crosswalk**: Use ToCE data to build versioned OPCS code equivalence tables.",
        f"4. **QOF rule extraction**: Parse Word document tables to extract structured `(indicator, rule, code_list)` triples.",
        f"5. **PCD _by_Output loading**: Load with `pd.read_csv(..., chunksize=50000)` for full analysis.",
        f"6. **Versioning**: Keep dated PCD snapshots to track code list changes over time.",
        f"",
        f"---",
        f"",
        f"*Report generated by NICE Clinical Code Project — Phase 1 EDA Pipeline*",
    ]

    output_path.write_text("\n".join(lines), encoding="utf-8")
    logger.info(f"  Written EDA report → {output_path}")
