# NICE DAAR Code Lists: Raw Data

## Overview

Example clinical code lists from NICE Data Analytics and Research (DAAR), created for an obesity and comorbidities study using CPRD Aurum data. These serve as gold-standard evaluation data for the code list recommendation system.

Source: NICE employer project resources (DAAR_2025_004)

## Files

13 tab-delimited text files, each representing one clinical concept:

| File | Category | Codes | Description |
|------|----------|-------|-------------|
| `DAAR_2025_004_ascvd_codes.txt` | Condition | ~2,180 | Atherosclerotic cardiovascular disease |
| `DAAR_2025_004_t2dm_codes.txt` | Condition | ~221 | Type 2 diabetes mellitus |
| `DAAR_2025_004_hypertension_codes.txt` | Condition | ~143 | Hypertension |
| `DAAR_2025_004_dyslipidemia_codes.txt` | Condition | ~124 | Dyslipidaemia |
| `DAAR_2025_004_osa_codes.txt` | Condition | ~54 | Obstructive sleep apnoea |
| `DAAR_2025_004_antihypertensive_codes.txt` | Medication | ~1,192 | Antihypertensive drugs |
| `DAAR_2025_004_all_prod_codes.txt` | Medication | ~1,369 | All product/drug codes |
| `DAAR_2025_004_llt_codes.txt` | Medication | ~177 | Lipid-lowering therapy |
| `DAAR_2025_004_BMI_codes.txt` | Measurement | ~9 | Body mass index |
| `DAAR_2025_004_hdl_codes.txt` | Measurement | ~9 | HDL cholesterol |
| `DAAR_2025_004_ldl_codes.txt` | Measurement | ~10 | LDL cholesterol |
| `DAAR_2025_004_triglycerides_codes.txt` | Measurement | ~9 | Triglycerides |
| `DAAR_2025_004_ethnicity_codes.txt` | Demographic | ~285 | Ethnicity recording |

## Important Notes

- Code IDs are **CPRD Aurum identifiers** (MedCodeId / ProdCodeId), not raw SNOMED Concept IDs
- `MedCodeId` values correspond to SNOMED CT description-level IDs
- `ProdCodeId` / `code` values are dm+d product-level identifiers
- Only BMI and ethnicity files include explicit `SnomedCTConceptId` columns

## Processing

See `01 - Exploratory Data Analysis/nice_code_lists.ipynb` for the full loading and analysis pipeline. Unified output is in `00 - Data/02 - Conformed/nice_code_lists.parquet`.
