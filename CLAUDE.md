# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI-assisted system that takes a natural language research question and returns an auditable clinical code list. The validation ground truth is **DAAR_2025_004** (obesity and comorbidities). Primary deliverables are Jupyter notebooks. The supporting library `nice_coderec/` exists to be imported by those notebooks — it is not a standalone CLI or API.

---

## Hard Constraints

- **No PyTorch, no ChromaDB, no sentence-transformers.** Embeddings use `fastembed` (ONNX, CPU-only). Vector search uses `faiss-cpu` flat L2 index.
- **No Google Colab paths.** All notebooks use relative paths via `Path().resolve()` and `(Path() / '../../raw_datasets').resolve()`.
- **Mock mode must work without an API key.** When `ANTHROPIC_API_KEY` is absent or empty, the reasoning layer returns top-ranked codes in the same JSON schema as a real Claude response. Never make the LLM call required for the system to function.
- **Raw datasets are never modified.** Everything under `raw_datasets/` is read-only source material.

---

## Environment Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # then add your real ANTHROPIC_API_KEY
```

- Python 3.12
- No build step, no compilation
- `knowledge_base_store/` and `outputs/` are git-ignored — they are generated artefacts

---

## Repository Layout (the two-stage system)

```
NICE-Project/
├── raw_datasets/                  # Read-only source files (never modify)
├── data_preparation/              # Stage 1: EDA + cleaning → Parquet
│   ├── daar_data_prep/
│   ├── opcs_data_prep/
│   ├── pcd_data_prep/
│   ├── qof_data_prep/
│   ├── business_rules_data_prep/
│   └── snomed_code_usage_data_prep/
│       └── */processed/           # Output: *_clean.parquet, *_metadata.json, *_invalid_rows.csv
├── notebooks/                     # Stage 2: PRIMARY DELIVERABLE
│   ├── 01_data_ingestion.ipynb
│   ├── 02_knowledge_base.ipynb
│   ├── 03_retrieval_pipeline.ipynb
│   ├── 04_recommendations.ipynb
│   └── 05_validation_and_audit.ipynb
├── nice_coderec/                  # Library imported by notebooks
│   ├── ingestion/
│   ├── knowledge_base/
│   ├── retrieval/
│   ├── reasoning/
│   ├── audit/
│   └── output/
├── knowledge_base_store/          # git-ignored: nice_codes.db, faiss_index.bin, bm25_index.pkl
└── outputs/                       # git-ignored: CSVs, reports
```

**Stage 1** (data_preparation notebooks) cleans each raw source independently and saves versioned Parquet files. These are exploratory and can be re-run in isolation.

**Stage 2** (notebooks 01–05) must be run in order: ingest → build KB → retrieve → reason → validate.

---

## `nice_coderec/` Architecture

### The Central Type: `ClinicalCode` (`ingestion/schema.py`)

Every ingestor produces `list[ClinicalCode]`. Everything downstream consumes `ClinicalCode`. This Pydantic model is the single contract between all layers. Key fields:

| Field | Purpose |
|-------|---------|
| `code_id` | Raw code value (SNOMED concept ID, OPCS code, EMIS product code) |
| `code_system` | `SNOMED_CT` / `OPCS4` / `EMIS_PROD` |
| `code_type` | `diagnosis` / `procedure` / `medication` / `measurement` / `demographic` |
| `term` | Primary human-readable description |
| `cluster_id` / `cluster_desc` | PCD Refset cluster grouping |
| `domain` | Clinical domain string, e.g. `"bmi"`, `"t2dm"`, `"hypertension"` |
| `embedding_text` | Auto-built from term + domain + cluster + ruleset — used for both BM25 and FAISS |
| `vector_id` | Stable string key: `"{source}::{code_system}::{code_id}"` — used in SQLite lookup |

`embedding_text` is auto-built by a `@model_validator` if not explicitly set. The format is: `"{term}. Domain: {domain}. Cluster: {cluster_desc}. Ruleset: {ruleset}."`.

### Ingestion Layer (`ingestion/`)

Five ingestors, each with a single public entry point:

| Module | Entry point | Returns | Notes |
|--------|-------------|---------|-------|
| `daar_ingestor.py` | `ingest_all(daar_dir)` | `list[ClinicalCode]` | 13 files, 6 schema variants detected by header inspection |
| `opcs_ingestor.py` | `ingest_all(opcs_dir)` | `list[ClinicalCode]` | Parses CodesAndTitles XML; merges STATUS from Metadata XML |
| `pcd_ingestor.py` | `ingest_all(pcd_dir)` | `list[ClinicalCode]` | Uses Feb 2026 snapshot only: `20260212_PCD_Refset_Content.txt` |
| `snomed_usage_ingestor.py` | `load_usage_lookup(xlsx_path)` | `dict[str, int]` | **Not** a ClinicalCode ingestor — returns `{concept_id: usage_count}` used to enrich other records |
| `qof_ingestor.py` | `ingest_all(xlsm_path)` | `list[dict]` | Parses disease change-log sheets only (not Expanded Cluster List); feeds the `qof_rules` SQLite table for LLM context |

**DAAR 6 schema variants** (detected from column headers, not filename):

| Variant | Files | Primary ID col |
|---------|-------|---------------|
| `medcodeid_term` | ascvd, dyslipidemia, hdl, hypertension, ldl, osa, t2dm, triglycerides | `MedCodeId` |
| `emis_bmi` | BMI_codes | `MedCodeId` + SNOMED cols |
| `product_code` | all_prod_codes | `code` |
| `antihypertensive` | antihypertensive_codes | `ProdCodeId` |
| `llt_extended` | llt_codes | `code` + `medicine` |
| `ethnicity` | ethnicity_codes | `Code` + census cols |

### Knowledge Base (`knowledge_base/`)

Three parallel stores, all built by `build_kb.py`:

- **SQLite** (`nice_codes.db`) — ~90K rows; tables: `clinical_codes`, `qof_rules`, `audit_sessions`, `audit_records`. Indexes on `domain`, `cluster_id`, `code_system`, `ruleset`.
- **FAISS** (`faiss_index.bin` + `faiss_id_map.pkl`) — flat L2 index using FastEmbed (ONNX). `faiss_id` = integer row index in the flat index, mapped back to `vector_id` via the pkl file.
- **BM25** (`bm25_index.pkl` + `code_id_list.pkl`) — `BM25Okapi` built on `embedding_text` of all records.

Build order within `build_kb.py`: ingest all sources → enrich `usage_count` from SNOMED lookup → insert into SQLite → build FAISS index → build BM25 index.

### Retrieval (`retrieval/`)

Three-stage hybrid with Reciprocal Rank Fusion (RRF):

1. **Cluster lookup** (deterministic) — `condition_mapper.py` maps query terms to known cluster IDs; matching codes rank 1st
2. **BM25 keyword search** — top 150 results
3. **FAISS semantic search** — top 150 results

RRF formula: `score = sum(1 / (60 + rank_i))` across stages. Results deduplicated → top 300 returned.

**Quality target: recall >85% of DAAR ground-truth codes in the top 300.**

`condition_mapper.py` holds a static dict mapping condition strings (e.g. `"obesity"`, `"type 2 diabetes"`) to cluster ID lists and DAAR domain strings. This is the primary lever for improving recall on known conditions.

### Reasoning (`reasoning/`)

- `claude_client.py` — wraps Anthropic SDK; **mock mode** when no API key (returns top-ranked codes in same JSON schema)
- `prompt_templates.py` — the prompt sent to Claude; most impactful file for stakeholder output quality
- `response_parser.py` — parses Claude's JSON output; cross-references every `code_id` back to SQLite

Output schema per code: `{code_id, justification, evidence_sources[], confidence (0–1)}`.

### Confidence Scoring (`audit/`)

| Factor | Weight | Logic |
|--------|--------|-------|
| Source authority | 30% | DAAR=1.0, PCD=0.9, OPCS=0.85 |
| Cluster alignment | 25% | Direct=1.0, semantic only=0.5 |
| Usage prevalence | 20% | >1M=1.0, <10K=0.3 |
| Retrieval rank | 15% | Top 10%=1.0, bottom 50%=0.4 |
| LLM confidence | 10% | Claude's stated score |

---

## Data Preparation Parquet Convention

Every `*_clean.parquet` produced by Stage 1 notebooks must include these version control columns:

| Column | Description |
|--------|-------------|
| `row_id` | Sequential integer |
| `row_hash` | SHA256 of key row fields |
| `source_file` | Originating filename |
| `dataset_version` | e.g. `"DAAR_2025_004"`, `"PCD_20260212"` |
| `provenance` | Human-readable source description |
| `clean_timestamp` | UTC ISO timestamp |
| `code_type` | `"clinical_code"` / `"procedure_code"` / `"usage_record"` etc. |

Each notebook also saves a `*_metadata.json` (with `dataset_hash` SHA256) and `*_invalid_rows.csv` (audit trail of removed rows).

---

## Acceptance Criteria

- All 5 data sources ingest without errors
- Retrieval recall >85% of DAAR_2025_004 codes in top 300
- LLM output: valid JSON with >150 codes, all cross-referenced to SQLite
- Every recommended code has: `source_file`, `cluster_id`, `justification`, `confidence`, `retrieval_rank`
- Validation F1 >0.75 vs DAAR ground truth (notebook 05)
