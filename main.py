#!/usr/bin/env python3
"""
main.py
-------
Entry point for the NICE Clinical Code Project — Phase 1 Pipeline.

Usage:
    python main.py --step load          # Load all raw datasets
    python main.py --step clean         # Load → Clean → Save
    python main.py --step eda           # Load → Clean → EDA → Reports
    python main.py --step all           # Run the full pipeline

Output directories:
    processed_datasets/                 # Cleaned CSVs
    processed_datasets/eda_reports/     # EDA plots and reports
"""

import argparse
import logging
import sys
import textwrap
from pathlib import Path

# ---------------------------------------------------------------------------
# Logging — set up once, before any imports from scripts/
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(Path(__file__).parent / "pipeline.log", mode="a", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT   = Path(__file__).parent
RAW_DATA_DIR   = PROJECT_ROOT / "raw_datasets"
PROCESSED_DIR  = PROJECT_ROOT / "processed_datasets"
EDA_REPORT_DIR = PROCESSED_DIR / "eda_reports"


# ---------------------------------------------------------------------------
# Pipeline steps
# ---------------------------------------------------------------------------

def step_load() -> dict:
    """Load all raw datasets and print metadata."""
    from scripts.load_data import load_all_datasets, print_metadata

    logger.info("=" * 60)
    logger.info("STEP: LOAD")
    logger.info("=" * 60)

    datasets = load_all_datasets(RAW_DATA_DIR)

    # Print metadata for every DataFrame
    for dataset_name, content in datasets.items():
        if isinstance(content, dict):
            for key, item in content.items():
                import pandas as pd
                if isinstance(item, pd.DataFrame) and not item.empty:
                    print_metadata(item, f"{dataset_name} / {key}")
        else:
            import pandas as pd
            if isinstance(content, pd.DataFrame) and not content.empty:
                print_metadata(content, dataset_name)

    logger.info("Load step complete.")
    return datasets


def step_clean(datasets: dict | None = None) -> dict:
    """Clean all datasets and save processed files."""
    from scripts.clean_data import clean_all_datasets

    logger.info("=" * 60)
    logger.info("STEP: CLEAN")
    logger.info("=" * 60)

    if datasets is None:
        datasets = step_load()

    # Make sure the processed output directory exists
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    cleaned = clean_all_datasets(datasets, project_root=PROJECT_ROOT)

    logger.info("Clean step complete.")
    return cleaned


def step_eda(cleaned: dict | None = None) -> None:
    """Run EDA on cleaned datasets and save plots + report."""
    from scripts.eda import run_eda

    logger.info("=" * 60)
    logger.info("STEP: EDA")
    logger.info("=" * 60)

    if cleaned is None:
        cleaned = step_clean()

    EDA_REPORT_DIR.mkdir(parents=True, exist_ok=True)

    run_eda(cleaned, EDA_REPORT_DIR)

    logger.info("EDA step complete.")
    logger.info(f"  Plots   → {EDA_REPORT_DIR}")
    logger.info(f"  Report  → {EDA_REPORT_DIR / 'snomed_summary.md'}")


def step_all() -> None:
    """Run the complete pipeline: load → clean → EDA."""
    logger.info("=" * 60)
    logger.info("RUNNING FULL PIPELINE")
    logger.info("=" * 60)

    datasets = step_load()
    cleaned  = step_clean(datasets)
    step_eda(cleaned)

    logger.info("=" * 60)
    logger.info("PIPELINE COMPLETE")
    logger.info(f"  Cleaned data  → {PROCESSED_DIR}")
    logger.info(f"  EDA reports   → {EDA_REPORT_DIR}")
    logger.info(f"  Pipeline log  → pipeline.log")
    logger.info("=" * 60)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="NICE Clinical Code Project — Phase 1 Data Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""
            Examples:
              python main.py --step load    # Load datasets + print metadata
              python main.py --step clean   # Load + clean + save CSVs
              python main.py --step eda     # Load + clean + EDA + reports
              python main.py --step all     # Full pipeline
        """),
    )
    parser.add_argument(
        "--step",
        choices=["load", "clean", "eda", "all"],
        default="all",
        help="Pipeline step to run (default: all)",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    STEP_MAP = {
        "load" : step_load,
        "clean": step_clean,
        "eda"  : step_eda,
        "all"  : step_all,
    }

    STEP_MAP[args.step]()
