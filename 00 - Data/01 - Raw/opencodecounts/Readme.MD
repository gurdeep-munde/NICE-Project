# Data Folder – OpenCodeCounts

## Overview

This folder contains publicly available datasets used to support exploratory data analysis (EDA) and model development for the NICE Employer Project.

The objective of this project is to design an AI-assisted approach for recommending and justifying clinical code lists in a transparent, explainable, and defensible manner. The datasets included here provide real-world evidence of clinical code usage across multiple coding systems.

---

## Data Sources

### OpenCodeCounts (Bennett Institute, University of Oxford)

These datasets provide aggregated counts of how frequently clinical codes are recorded in NHS primary care.

They are used to:

* Understand real-world usage patterns
* Prioritise high-impact codes
* Identify long-tail (rare) codes
* Support explainable code selection

---

## Files in This Folder

### 1. ICD-10 (Diagnosis Codes)

* `icd10_usage.rda`
  Aggregated usage counts for ICD-10 diagnosis codes.

* `icd10_usage_breakdowns.rda`
  Usage counts broken down by additional dimensions (e.g. demographic or temporal splits).

---

### 2. OPCS-4 (Procedures / Interventions)

* `opcs4_usage.rda`
  Usage counts for OPCS-4 procedure codes.

* `opcs4_usage_breakdowns.rda`
  Breakdown of procedure code usage across subgroups.

---

### 3. SNOMED CT (Clinical Terminology)

* `snomed_usage.rda`
  Usage counts for SNOMED CT codes, which are the primary coding system used in NHS primary care.

---

## Data Structure (Typical)

| Column                     | Description                 |
| -------------------------- | --------------------------- |
| `start_date`               | Start of observation period |
| `end_date`                 | End of observation period   |
| `code` (e.g. `icd10_code`) | Clinical code               |
| `description`              | Human-readable description  |
| `usage`                    | Number of times recorded    |

---

## Important Data Characteristics

### 1. Multiple Rows per Code

Datasets may contain multiple entries per code due to breakdown dimensions (e.g. time, demographics).

For most analyses, codes are aggregated:

```python
df.groupby(["code", "description"])["usage"].sum()
```

---

### 2. Long-Tail Distribution

* A small number of codes account for the majority of usage
* A large number of codes are rarely used

---

### 3. Coding System Differences

| System    | Purpose                            |
| --------- | ---------------------------------- |
| ICD-10    | Diagnoses                          |
| OPCS-4    | Procedures / interventions         |
| SNOMED CT | Comprehensive clinical terminology |

SNOMED CT is the most relevant system for NICE workflows, but ICD-10 and OPCS-4 provide useful complementary perspectives.

---

## Role in Project

These datasets support:

* Exploratory data analysis of clinical code distributions
* Identification of high-impact vs low-impact codes
* Development of ranking and prioritisation features
* Design of explainable AI-assisted code recommendation systems

---

## Limitations

* Usage frequency does not directly imply clinical importance
* Rare codes may still be clinically critical
* Breakdown dimensions may not be fully documented
* Different coding systems may not map directly without transformation

---

## Processing

See the following notebooks in `01 - Exploratory Data Analysis/`:
- `opencodecounts_icd10_usage.ipynb` - ICD-10 analysis
- `opencodecounts_opcs4_usage.ipynb` - OPCS-4 analysis
- `opencodecounts_snomed_usage.ipynb` - SNOMED CT analysis

Derived features are output to `00 - Data/02 - Conformed/`:
- `opencodecounts_icd10_features.parquet`
- `opencodecounts_opcs4_features.parquet`
- `opencodecounts_snomed_features.parquet`

## Reproducibility

All datasets are publicly available.
Processing steps are documented in notebooks to ensure transparency and reproducibility.

---

## Key Insight for This Project

The combination of:

* Usage data (frequency)
* Coding systems (structure)
* Breakdown data (context)

enables the development of a hybrid approach that balances:

* Coverage
* Precision
* Explainability

which is central to NICE’s requirements.

---
