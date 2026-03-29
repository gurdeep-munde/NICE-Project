# Raw Data

Source datasets in their original formats. These files are read-only inputs to the EDA notebooks and are never modified by code.

## Data Sources

| Folder | Source | Format | Coverage |
|--------|--------|--------|----------|
| `snomed_code_usage/` | NHS England | Tab-delimited `.txt` | 14 annual files (2011-12 to 2024-25), ~120k codes/year |
| `opencodecounts/` | Bennett Institute, Oxford | R data `.rda` | ICD-10, OPCS-4, SNOMED CT usage counts |
| `qof/` | NHS England | `.xlsm` workbooks + `.xlsx` portal files | QOF v47–v50 (2022-23 to 2025-26), ~350 clusters |
| `nice/` | NICE DAAR | Tab-delimited `.txt` | 13 clinical code lists, ~5,800 codes |

Each subfolder contains its own README with detailed file descriptions and schema information.
