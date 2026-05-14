# NICE Clinical Code Recommender

> Cambridge Data Science Career Accelerator — capstone project, sponsored by **NICE (UK National Institute for Health and Care Excellence)**. AI-assisted system that takes a natural-language clinical research question and returns an auditable shortlist of clinical codes (SNOMED CT, OPCS, EMIS) with provenance and confidence scoring.

## The problem

Building a code list for a clinical research question — say *"identify patients with obesity and its cardiometabolic comorbidities"* — is slow, manual, and inconsistent. A researcher has to scan multiple authoritative sources (DAAR studies, NHS PCD Refsets, OPCS procedures, QOF business rules, SNOMED usage data), reconcile overlaps, and produce a defensible list with full provenance for ethics and audit.

NICE asked: can an AI assistant do the first 80 % of that work, returning a ranked, justified shortlist that a clinician can sign off — without hallucinating codes that don't exist in the knowledge base?

## The approach

A two-stage retrieval-augmented system, validated against DAAR_2025_004 (obesity and comorbidities) as ground truth.

**Stage 1 — Data preparation.** Six EDA notebooks clean the raw NHS sources (DAAR, OPCS, PCD Refsets, QOF business rules, SNOMED usage) into versioned Parquet with provenance columns (`row_hash`, `source_file`, `dataset_version`, `clean_timestamp`).

**Stage 2 — Recommendation pipeline.** Five sequential notebooks: ingestion → knowledge base build → hybrid retrieval → LLM reasoning → validation & audit.

```
natural-language question
        │
        ▼
┌──────────────────────────┐
│ Hybrid retrieval         │  ← my contribution
│  • cluster lookup        │
│  • BM25 keyword search   │
│  • FAISS semantic search │
│  • Reciprocal Rank Fusion│
└──────────────┬───────────┘
               ▼  top-300 candidates
┌──────────────────────────┐
│ Claude reasoning layer   │
│  (mock mode if no key)   │
└──────────────┬───────────┘
               ▼  justified shortlist
┌──────────────────────────┐
│ Audit + confidence scoring│
└──────────────┬───────────┘
               ▼
   {code_id, justification, evidence_sources,
    confidence, retrieval_rank}
```

## Results

- **Retrieval recall ≈ 85 %** of DAAR_2025_004 ground-truth codes in the top-300, meeting the project's primary acceptance threshold.
- All five NHS data sources ingest cleanly into a unified `ClinicalCode` schema (~90 K rows in SQLite).
- Mock mode delivers the same JSON output schema without an API key, so the validation notebooks run in any environment.
- Every recommended code carries source attribution, cluster alignment, and a confidence score weighted by source authority (DAAR 1.0 / PCD 0.9 / OPCS 0.85), cluster alignment, usage prevalence, retrieval rank, and the LLM's stated confidence.

## My contribution

**Team project** (4–6 contributors). I owned the **knowledge base and retrieval pipeline** — the IR / RAG core of the system:

- Built the three parallel knowledge stores: SQLite (`nice_codes.db`, ~90 K clinical-code rows + QOF rules + audit tables), FAISS flat L2 vector index using FastEmbed (ONNX, CPU-only), and BM25 over each code's auto-generated `embedding_text` (term + domain + cluster + ruleset).
- Designed the three-stage hybrid retrieval — deterministic cluster lookup, BM25 keyword search, FAISS semantic search — and the **Reciprocal Rank Fusion** (RRF) layer that reconciles them into a deduplicated top-300.
- Maintained `condition_mapper.py`, the lookup that translates query terms into known cluster IDs and DAAR domains. This was the primary tuning lever for hitting the 85 % recall target.

Other team members owned ingestion, the Claude reasoning / prompt layer, and validation / audit.

## Tech stack

`Python 3.12` · `pandas` · `pydantic` · `sqlite3` · **`fastembed`** (ONNX, CPU-only) · **`faiss-cpu`** (flat L2) · **`rank-bm25`** · `anthropic` (Claude SDK, mock-mode fallback) · `pyarrow` (Parquet) · Jupyter

Deliberate constraints: no PyTorch, no ChromaDB, no sentence-transformers, no Colab paths — all chosen to keep the system lightweight, CPU-only, and reproducible on a clinician's laptop.

## What I'd do next in production

1. **Active learning loop.** Capture clinician sign-off / rejection per code and feed it back into the cluster mapper and retrieval scoring — turn the audit trail into training signal.
2. **Cross-encoder reranking** between RRF and the LLM stage (e.g. a small CPU-runnable reranker on the top-300) — would likely lift recall above 90 % without changing the LLM contract.
3. **Per-domain confidence calibration.** Current confidence weights are constants; in production they should be calibrated per clinical domain against historical sign-off data.
4. **Ethics & governance wrapper.** The mock-mode JSON schema is already audit-ready; the next step is a thin web UI for clinicians with sign-off, rationale capture, and IG-compliant logging.

## Repository layout

```
NICE-Project/
├── raw_datasets/                  # NHS source files (read-only)
├── data_preparation/              # Stage 1: 6 EDA notebooks → Parquet
├── notebooks/                     # Stage 2: 01 ingestion → 05 validation
├── nice_coderec/                  # Library: ingestion, knowledge_base,
│                                  #          retrieval, reasoning, audit, output
└── requirements.txt
```

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # add ANTHROPIC_API_KEY (optional — mock mode works without)
jupyter lab
```

Run the Stage 2 notebooks in order: `01_data_ingestion → 02_knowledge_base → 03_retrieval_pipeline → 04_recommendations → 05_validation_and_audit`.

---

**Author:** Gurdeep Munde · Manufacturing Engineer & Cambridge-trained Data Scientist · [LinkedIn](https://linkedin.com/in/gurdeepmunde) · [GitHub](https://github.com/gurdeep-munde)
