# QOF Business Rules: Raw Data

## Overview

Quality and Outcomes Framework (QOF) business rules define the clinical code clusters used to calculate QOF indicators across English primary care. This folder contains the source files for versions 47–50.

Source: [QOF Business Rules](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-collections/quality-and-outcomes-framework-qof)

## Files

### XLSM Workbooks (v47–v49)

Each workbook contains an "Expanded Cluster List" sheet with all SNOMED codes grouped into clinical clusters.

| File | Version | QOF Year | Notes |
|------|---------|----------|-------|
| `Business_Rules_Combined_Change_Log_QOF_v47.xlsm` | v47 | 2022-23 | Header at row 1 |
| `Business_Rules_Combined_Change_Log_QOF_v48.xlsm` | v48 | 2023-24 | Slightly different column names |
| `Business_Rules_Combined_Change_Log_QOF_v49.xlsm` | v49 | 2024-25 | 14 preamble rows before header |
| `Business_Rules_Combined_Change_Log_QOF_v50.xlsm` | v50 | 2025-26 | No cluster data (redirects to portal) |

### Portal Download (v50)

The `Static_Expanded_cluster_lists_Ruleset-level_adhoc_20260213_14.33/` folder contains 26 per-ruleset XLSX files downloaded from the PCD Refset Portal, each with `QOF_` prefix. Header at row 18 in all files.

### Tracked Changes

`Tracked_Changes_Accepted_QOF_v*.0/` folders contain per-indicator DOCX change documents (not used in the pipeline).

## Processing

See `01 - Exploratory Data Analysis/qof_business_rules.ipynb` for the full loading, normalisation, and analysis pipeline. Derived outputs are in `00 - Data/02 - Conformed/`.
