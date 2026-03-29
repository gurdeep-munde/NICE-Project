# Data

This directory contains all data assets for the NICE Clinical Code List Recommendation project, organised into two layers.

## Structure

```
00 - Data/
├── 01 - Raw/          # Source data: read-only inputs, never modified by code
│   ├── snomed_code_usage/    NHS England SNOMED CT primary care usage (14 annual files)
│   ├── opencodecounts/       Bennett Institute code counts (ICD-10, OPCS-4, SNOMED)
│   ├── qof/                  QOF Business Rules cluster lists (v47–v50)
│   └── nice/                 NICE DAAR example clinical code lists (13 lists)
│
└── 02 - Conformed/    # Derived features: Parquet files produced by EDA notebooks
    ├── snomed_code_usage_features.parquet
    ├── opencodecounts_*.parquet          (3 files: ICD-10, OPCS-4, SNOMED)
    ├── qof_*.parquet                     (4 files: members, drift, stability, cluster features)
    └── nice_code_lists.parquet
```

## Conventions

- **Raw data is immutable.** Notebooks read from `01 - Raw/` but never write to it.
- **All derived outputs are Parquet.** Stored in `02 - Conformed/` with consistent naming.
- **Parquet filenames are prefixed by source** (e.g. `opencodecounts_icd10_features.parquet`) so they are self-describing when referenced outside this directory.
- **SNOMED IDs are always stored as strings** to avoid float precision loss on long numeric identifiers.

## Regeneration

All conformed files are produced by notebooks in `01 - Exploratory Data Analysis/`. To regenerate, execute the notebooks in any order (they are independent except `nice_code_lists.ipynb` which reads the QOF conformed parquet).
