# NICE Clinical Code List Recommendation System

An AI-assisted approach for recommending and justifying clinical code lists in a transparent, explainable, and defensible manner.

## Background

Clinical guidelines published by NICE often require curated lists of clinical codes (SNOMED CT, ICD-10, OPCS-4) to define patient cohorts, conditions, and interventions. Building these code lists is currently a manual, expert-driven process that is time-consuming and difficult to reproduce.

This project develops a data-driven pipeline that combines real-world code usage evidence, clinical terminology structure, and phenotype libraries to support and accelerate code list authoring.

## Repository Structure

```
├── 00 - Data/
│   ├── 01 - Raw/                               # Source data (read-only inputs)
│   │   ├── snomed_code_usage/                  #   NHS England SNOMED CT primary care usage (2011–2025)
│   │   ├── opencodecounts/                     #   Bennett Institute aggregated code counts
│   │   ├── qof/                                #   QOF Business Rules cluster lists (v47–v50)
│   │   └── nice/                               #   NICE DAAR example clinical code lists
│   │
│   └── 02 - Conformed/                         # Derived feature tables (Parquet)
│       ├── snomed_code_usage_features.parquet
│       ├── opencodecounts_icd10_features.parquet
│       ├── opencodecounts_opcs4_features.parquet
│       ├── opencodecounts_snomed_features.parquet
│       ├── qof_cluster_members_all_versions.parquet
│       ├── qof_cluster_drift_summary.parquet
│       ├── qof_code_stability.parquet
│       ├── qof_cluster_features.parquet
│       └── nice_code_lists.parquet
│
├── 01 - Exploratory Data Analysis/             # EDA & feature engineering notebooks
│   ├── snomed_code_usage.ipynb
│   ├── opencodecounts_icd10_usage.ipynb
│   ├── opencodecounts_opcs4_usage.ipynb
│   ├── opencodecounts_snomed_usage.ipynb
│   ├── qof_business_rules.ipynb
│   └── nice_code_lists.ipynb
│
├── 02 - Model Building/                        # NLP modelling & recommendation pipeline
│   ├── 01_traditional_nlp_baseline.ipynb       #   TF-IDF clustering, LDA topics, keyword retrieval
│   ├── 02_embeddings_semantic_search.ipynb     #   Sentence-transformer embeddings, FAISS index, UMAP
│   ├── 03_llm_recommendation_pipeline.ipynb    #   LLM query expansion, re-ranking, rationale generation
│   ├── 04_results_comparison.ipynb             #   Three-way comparison and final evaluation
│   └── artefacts/                              #   Saved models, indices, metrics, recommendations
│       ├── snomed_embeddings.npy
│       ├── snomed_faiss.index
│       ├── tfidf_baseline_metrics.csv
│       ├── embedding_metrics.csv
│       ├── llm_pipeline_metrics.csv
│       └── recommendations/                    #   Per-condition recommended code lists with rationales
│
└── README.md
```

Numbered folders represent pipeline stages.

## Data Sources

### SNOMED Code Usage in Primary Care

Annual tab-delimited files published by **NHS England** reporting how frequently each SNOMED CT concept was recorded across GP systems in England.

| Column | Description |
|--------|-------------|
| `SNOMED_Concept_ID` | SNOMED CT Concept ID |
| `Description` | Human-readable term |
| `Usage` | Number of times recorded in the reporting period |
| `Active_at_Start` | Whether the concept was active at the start of the period |
| `Active_at_End` | Whether the concept was active at the end of the period |

**Coverage:** 14 annual releases from 2011-12 through 2024-25 (~120,000 unique codes per year).

Source: [MI SNOMED Code Usage in Primary Care](https://digital.nhs.uk/data-and-information/publications/statistical/mi-snomed-code-usage-in-primary-care)

### OpenCodeCounts (Bennett Institute, University of Oxford)

Aggregated clinical code usage counts covering three coding systems:

| System | Setting | Purpose | Files |
|--------|---------|---------|-------|
| **ICD-10** | Secondary care | Diagnosis codes | `icd10_usage.rda`, `icd10_usage_breakdowns.rda` |
| **OPCS-4** | Secondary care | Procedures / interventions | `opcs4_usage.rda`, `opcs4_usage_breakdowns.rda` |
| **SNOMED CT** | Primary care | Clinical terminology | `snomed_usage.rda` |

Source: [OpenCodeCounts](https://github.com/bennettoxford/opencodecounts/)

### QOF Business Rules (NHS England)

Quality and Outcomes Framework business rules define clinical code clusters used across primary care indicators. Data spans versions 47–50 (2022-23 to 2025-26).

Source: [QOF Business Rules](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-collections/quality-and-outcomes-framework-qof)

### NICE DAAR Code Lists

Example clinical code lists authored by NICE for an obesity and comorbidities study. 13 code lists covering conditions, medications, measurements, and demographics.

Source: NICE employer project resources (DAAR_2025_004)

## Modelling Approach

The project evaluates three progressively more sophisticated approaches to clinical code recommendation, each tested against the NICE gold standard code lists:

| Approach | Technique | Avg Recall@100 |
|----------|-----------|---------------|
| **TF-IDF Baseline** | Keyword matching on clinical descriptions | 43.8% |
| **Embedding Retrieval** | Sentence-transformer semantic search (all-MiniLM-L6-v2) | 58.2% |
| **LLM-Enhanced Pipeline** | LLM query expansion + multi-query retrieval + evidence re-ranking | Best for broad domains |

Key finding: the optimal strategy depends on concept breadth. Embedding retrieval is strongest for focused conditions (T2DM, hypertension), while LLM query expansion excels for broad, multi-domain conditions (ASCVD). See `02 - Model Building/04_results_comparison.ipynb` for the full analysis.

## Quick Start

```python
import pandas as pd

# Load raw SNOMED primary care usage
df = pd.read_csv("00 - Data/01 - Raw/snomed_code_usage/SNOMED_code_usage_2024-25.txt", sep="\t")

# Load derived features from Conformed layer
features = pd.read_parquet("00 - Data/02 - Conformed/snomed_code_usage_features.parquet")
qof = pd.read_parquet("00 - Data/02 - Conformed/qof_cluster_members_all_versions.parquet")
nice = pd.read_parquet("00 - Data/02 - Conformed/nice_code_lists.parquet")

# Load model outputs
import numpy as np
embeddings = np.load("02 - Model Building/artefacts/snomed_embeddings.npy")
recommendations = pd.read_csv("02 - Model Building/artefacts/recommendations/t2dm_recommendations.csv")
```

## Important Caveats

- **Usage counts reflect recording frequency, not disease prevalence.** A single patient may contribute multiple counts.
- **Rare codes may still be clinically critical.** Low frequency does not imply low importance.
- **The data follows a long-tail distribution.** A small number of codes account for the vast majority of recorded activity.
- **SNOMED IDs must be treated as strings** to avoid float precision loss on long numeric identifiers.

## Licensing

| Dataset | Publisher | Link |
|---------|-----------|------|
| SNOMED Code Usage in Primary Care | NHS England | [digital.nhs.uk](https://digital.nhs.uk/data-and-information/publications/statistical/mi-snomed-code-usage-in-primary-care) |
| OpenCodeCounts | Bennett Institute, University of Oxford | [bennettinstitute.ox.ac.uk](https://www.bennettinstitute.ox.ac.uk/) |
| QOF Business Rules | NHS England | [digital.nhs.uk](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-collections/quality-and-outcomes-framework-qof) |
| NICE DAAR Code Lists | NICE | Employer project resources |
