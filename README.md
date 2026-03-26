# NICE Clinical Code Project — Data Cleaning, Processing & EDA Phase

This repository contains the first phase of the NICE Employer Project:  
**understanding, cleaning, and exploring publicly available healthcare datasets** used to define clinical code lists (SNOMED, Business_Rules, QOF, DAAR, OPCS, NHS reference sets).

The goal of this phase is to build a **clear, auditable understanding** of the raw datasets before moving into NLP, LLMs, or code‑recommendation workflows.

---

## Project Goals (Phase 1 Only)

1. Load all raw datasets safely and consistently  
2. Perform detailed **data cleaning**  
3. Standardise formats (CSV, Excel, text files, reference sets)  
4. Explore each dataset using **EDA**  
5. Produce summaries, schema documentation, and processed outputs  
6. Prepare the project for later modelling and RAG workflows  

This README covers **only these steps**.

---

## Project Structure
NICE-Project/
│
├── raw_datasets/               # All original files (never modified)
│   ├── DAAR/
│   ├── OPCS Datafiles/
│   ├── PCD_Refset_Content_text_files/
│   ├── QOF_2024_25_v49_tracked_changes_showing_business_rules/
│   ├── Business_Rules_Combined_Change_Log_QOF+2024-25_v49.1.xlsm
│   └── SNOMED_code_usage_2024-25.xlsx
│
├── processed_datasets/         # Cleaned, standardised outputs created during this phase
│
├── scripts/                    # Python scripts for cleaning, EDA, and utilities
│
├── main.py                     # Entry point for running cleaning/EDA pipelines
├── utils.py                    # Shared helper functions
├── requirements.txt            # Python dependencies
└── README.md                   # Project documentation (this file)


---

## Dataset Inventory

Below is a list of all datasets currently included in the project.

| Dataset / Folder | Description | Format |
|------------------|-------------|--------|
| **DAAR/** | Example clinical code lists used by NICE | `.txt` |
| **OPCS Datafiles/** | OPCS procedure codes | `.csv` / `.xlsx` |
| **PCD_Refset_Content_text_files/** | Primary Care Domain reference sets | `.txt` |
| **QOF_2024_25_v49_tracked_changes_showing_business_rules/** | QOF business rules | `.xlsx` |
| **Business_Rules_Combined_Change_Log_QOF+2024-25_v49.1.xlsm** | Combined QOF change log | `.xlsm` |
| **SNOMED_code_usage_2024-25.xlsx** | SNOMED usage statistics | `.xlsx` |

A more detailed description will be added after EDA.

---

## Environment Setup (Windows Only)

### 1. Create and activate a virtual environment
```bash
python -m venv venv
venv\Scripts\activate

### 2. Install dependencies
pip install -r requirements.txt
