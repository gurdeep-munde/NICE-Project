# SNOMED CT Primary Care Usage Data (England)

## Overview

This folder contains the **NHS England SNOMED Code Usage in Primary Care datasets**.

The data reports how frequently each **SNOMED CT clinical code** was recorded in GP primary care systems in England during a specific reporting period.

These datasets are published by **NHS England / NHS Digital** as part of the **Management Information (MI) SNOMED usage series**.

Source:
https://digital.nhs.uk/data-and-information/publications/statistical/mi-snomed-code-usage-in-primary-care

---

## Purpose in this Project

These datasets are used for **exploratory data analysis (EDA)** and to generate **ranking features** for the NICE clinical code list recommendation system.

The usage counts help answer questions such as:

- Which clinical codes are **commonly used in practice**
- Which codes are **rare or specialist**
- How **coding patterns change over time**
- Whether recommended codes appear **realistic in GP data**

This dataset **does NOT define clinical cohorts or phenotypes**.  
It should be used as **supporting evidence only**, not as ground truth.

---

## Important Caveat

The counts represent the **number of times a SNOMED code was recorded in a GP patient record**, not:

- number of patients
- disease prevalence
- number of diagnoses

A single patient may contribute multiple counts.

Therefore these counts should only be interpreted as **recording frequency**.

---

## Files in This Folder

14 annual files named `SNOMED_code_usage_YYYY-YY.txt` (2011-12 through 2024-25).

Each file contains aggregated national counts for that reporting year.

Derived features are output to `00 - Data/02 - Conformed/snomed_code_usage_features.parquet`.

---

## Typical File Structure

Files are tab-delimited text files (`.txt`).

Typical columns include:

| Column | Description |
|------|-------------|
| `code` | SNOMED CT Concept ID |
| `term` | Description associated with the concept |
| `count` | Number of times the code was recorded in primary care |
| `year` | Reporting year |

Exact column names may vary slightly between releases.

---

## How the Data Will Be Used

During the project the data will be used to derive features such as:

- `usage_count`
- `log_usage`
- `usage_rank`
- `frequency_percentile`
- `yearly_trend`
- `usage_volatility`

These features help rank candidate clinical codes when generating code lists.

Example:

| concept_id | preferred_term | usage_count | log_usage | usage_rank |
|-----------|----------------|------------|----------|-----------|
| 44054006 | Diabetes mellitus type 2 | 4,320,000 | 15.28 | 12 |

These features will be combined with:

- SNOMED CT hierarchy relationships
- phenotype libraries (OpenCodelists, HDR UK)
- NHS refsets
- ontology expansion features

---

## Processing

See `01 - Exploratory Data Analysis/snomed_code_usage.ipynb` for the full loading and analysis pipeline.

```python
import pandas as pd

df = pd.read_csv("00 - Data/01 - Raw/snomed_code_usage/SNOMED_code_usage_2024-25.txt", sep="\t")
features = pd.read_parquet("00 - Data/02 - Conformed/snomed_code_usage_features.parquet")
```

---

## Data Limitations

1. Aggregated at **England level only**
2. No patient-level information
3. No demographic breakdown
4. Counts reflect **recording practice**, not disease prevalence
5. Coding behaviour may change due to policy or system updates

---

## Related Data Sources Used in the Project

This dataset is used alongside:

| Dataset                         | Purpose                             |
| ------------------------------- | ----------------------------------- |
| SNOMED CT UK Edition (TRUD RF2) | terminology structure and hierarchy |
| NHS Refsets / QOF               | authoritative clinical code subsets |
| OpenCodelists                   | research phenotype libraries        |
| HDR UK Phenotype Library        | curated clinical phenotypes         |
| dm+d                            | medication terminology              |
| ICD-10 / OPCS-4 mappings        | cross-system code support           |

---

## Licence and Source

Data is published by **NHS England / NHS Digital** as part of the SNOMED primary care usage statistics.

See the official publication page for licensing and reuse terms:

[https://digital.nhs.uk/data-and-information/publications/statistical/mi-snomed-code-usage-in-primary-care](https://digital.nhs.uk/data-and-information/publications/statistical/mi-snomed-code-usage-in-primary-care)

---

## Notes

These datasets are **versioned annually**.
When used in analysis pipelines, the specific release year should always be recorded to ensure reproducibility.
