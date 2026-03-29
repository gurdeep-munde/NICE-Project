# Conformed Data Layer

Derived feature tables in Parquet format, produced by the EDA notebooks from raw source data. These are the analysis-ready datasets consumed by downstream modelling and evaluation.

## Files

| File | Source | Notebook | Description |
|------|--------|----------|-------------|
| `snomed_code_usage_features.parquet` | NHS England SNOMED usage | `snomed_code_usage.ipynb` | Per-concept features: usage, trend, persistence, semantic type (228k concepts, 14 years) |
| `opencodecounts_icd10_features.parquet` | OpenCodeCounts | `opencodecounts_icd10.ipynb` | ICD-10 diagnosis code features from secondary care |
| `opencodecounts_opcs4_features.parquet` | OpenCodeCounts | `opencodecounts_opcs4.ipynb` | OPCS-4 procedure code features from secondary care |
| `opencodecounts_snomed_features.parquet` | OpenCodeCounts | `opencodecounts_snomed.ipynb` | Aggregated SNOMED CT usage features |
| `qof_cluster_members_all_versions.parquet` | QOF Business Rules | `qof_business_rules.ipynb` | Full cluster membership across v47–v50 (110k rows) |
| `qof_cluster_drift_summary.parquet` | QOF Business Rules | `qof_business_rules.ipynb` | Per-cluster code additions/removals between versions |
| `qof_code_stability.parquet` | QOF Business Rules | `qof_business_rules.ipynb` | Per-code stability and lifecycle features (29k codes) |
| `qof_cluster_features.parquet` | QOF Business Rules | `qof_business_rules.ipynb` | Per-cluster stability, size, and churn features (349 clusters) |
| `nice_code_lists.parquet` | NICE DAAR | `nice_code_lists.ipynb` | Unified NICE code lists with normalised schema (5.8k entries, 13 lists) |

## Usage

```python
import pandas as pd

# Load any conformed dataset
df = pd.read_parquet("00 - Data/02 - Conformed/qof_cluster_members_all_versions.parquet")
```

## Regeneration

Each file is produced by executing its corresponding notebook in `01 - Exploratory Data Analysis/`. To regenerate all conformed data, run all notebooks in sequence.
