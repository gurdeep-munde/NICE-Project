# Employer Project Brief: National Institute for Health and Care Excellence (NICE)

> *'The challenge is not to answer the question of whether or not an LLM can list codes. It's to decipher whether a system can be designed to produce defensible, explainable, and reliable clinical code recommendations.'*
> - **Shaun Rowark**, Associate Director – Healthcare Data Analytics, NICE

## About NICE

The [National Institute for Health and Care Excellence (NICE)](https://www.nice.org.uk/) exists to improve outcomes for people using the NHS and other public health and social care services by providing evidence-based guidance and advice. Founded in 1999, with offices in London and Manchester, NICE is internationally recognised as a leading authority in health technology assessment and evidence-based decision-making.

NICE plays a central role in the English healthcare system by:

- Developing national guidance on the use of medicines, medical technologies, diagnostics, and clinical practices
- Assessing the clinical and cost effectiveness of treatments for NHS use
- Developing quality standards and performance indicators for continuous improvement across health and social care
- Maintaining an internal healthcare data analytics function that analyses healthcare data to develop real-world evidence for decision-making

To perform this analysis, different clinical terms need to be defined in the form of the relevant clinical codes, which is the focus of this project.

**Learn more:** [What NICE does](https://www.nice.org.uk/about/what-we-do)

## Scenario

To produce high-impact guidance, NICE relies heavily on healthcare data analysis, particularly when assessing disease prevalence, treatment eligibility, and population-level impact. A critical component of this analysis involves defining clinical code sets (such as SNOMED CT or other diagnostic codes) used to identify patient cohorts within healthcare datasets.

The process of defining accurate and comprehensive clinical code lists is particularly challenging for two reasons:

1. **Unstructured data sources:** The data sources are largely unstructured or semi-structured, often presented as spreadsheets, documents, or text-based repositories.
2. **Domain expertise required:** Clinical conditions, especially those involving co-morbidities, can require hundreds of codes that must be carefully validated and justified, which can be subjective.

This project aims to improve the efficiency and accuracy of clinical code definition to support the pre-analysis phase of NICE workflows by applying advanced data science techniques (NLP, LLMs) to these complex data sources.

## Business Questions

1. How can we reduce the time and effort required to define accurate clinical code lists before analysis begins?
2. How might AI and NLP techniques support the identification and validation of large, complex sets of clinical codes?
3. Can publicly available reference sources be used more effectively to standardise and justify code selection decisions?
4. How do we surface uncertainty and ambiguity in code lists for human review, rather than hiding it behind apparent precision?
5. What is the cost of poor code lists (missed patients, misclassified cohorts, rework, delayed guidance)?
6. How can we produce an auditable trail showing why each code was included/excluded (source + rationale)?
7. How is 'good' defined for a clinical code list (coverage, precision, clinical relevance, policy alignment)?
8. How should code lists be monitored for drift when SNOMED/QOF/reference sets update?
9. Who is accountable for errors introduced by AI-assisted code selection?
10. How can the system support building multi-condition cohorts without increasing complexity?
11. What level of evidence is required for a code recommendation to be considered defensible by NICE stakeholders?

## Project Objectives

1. **Develop and evaluate ML/AI-driven approaches**, including NLP and LLMs, to support the definition and validation of clinical code sets used in healthcare research and analysis at NICE.

2. **Apply techniques to publicly available data sources** (e.g. NHS England reference sets, QOF business rules, open clinical code repositories) to reduce the time and manual effort required to define comprehensive and accurate code lists.

3. **Design a scalable and reusable solution**, potentially incorporating Retrieval-Augmented Generation (RAG) or agentic workflows, that can assist analysts across multiple disease areas, including complex conditions with co-morbidities. For example, code lists where the primary clinical diagnosis is obesity but that also needs to capture comorbidities such as type 2 diabetes and hypertension (obesity + 1 comorbidity, obesity + 2 comorbidities, etc.).

4. **Improve consistency, transparency, and auditability** of clinical code definition processes, while ensuring outputs remain suitable for expert clinical review and final validation.

5. **Demonstrate and explain** how enhanced code definition capabilities can support NICE's high-impact guidance development and decision-making on medicines and interventions, ultimately contributing to more timely, evidence-based healthcare recommendations.

## Data Sources

### Initial Sources

| Source | Description | Format |
|--------|-------------|--------|
| [NHS England SNOMED Code Usage in Primary Care](https://digital.nhs.uk/data-and-information/publications/statistical/mi-snomed-code-usage-in-primary-care) | Statistical publications showing how often specific clinical codes are recorded in primary care | Tab-delimited text files |
| [OpenCodeCounts (Bennett Institute, University of Oxford)](https://github.com/bennettoxford/opencodecounts/) | Aggregated counts of how frequently SNOMED, ICD-10, and OPCS-4 codes are used, with supporting tools | R data files, web tools |
| [QOF Business Rules (2024–25)](https://digital.nhs.uk/data-and-information/data-collections-and-data-sets/data-collections/quality-and-outcomes-framework-qof) | Define the specific clinical codes required to meet QOF indicators across primary care | Excel workbooks |
| [NHS Data Dictionary](https://www.datadictionary.nhs.uk/) | Comprehensive reference for healthcare data items, definitions, and structures | Web-based documentation |
| [NHS England Reference Sets](https://isd.digital.nhs.uk/trud/users/guest/filters/0/categories/26) | Curated collections of clinical codes used for specific reporting and operational purposes | Various |

### NICE Example Code Lists (Gold Standard)

NICE provided 13 example clinical code lists from a recent obesity and comorbidities study (DAAR_2025_004). These illustrate the scale and complexity involved when individual conditions and co-morbidities require multiple, overlapping code sets:

| File | Domain |
|------|--------|
| `DAAR_2025_004_all_prod_codes.txt` | All product codes |
| `DAAR_2025_004_antihypertensive_codes.txt` | Antihypertensive medications |
| `DAAR_2025_004_ascvd_codes.txt` | Atherosclerotic cardiovascular disease |
| `DAAR_2025_004_BMI_codes.txt` | Body mass index measurements |
| `DAAR_2025_004_dyslipidemia_codes.txt` | Dyslipidemia |
| `DAAR_2025_004_ethnicity_codes.txt` | Ethnicity |
| `DAAR_2025_004_hdl_codes.txt` | HDL cholesterol |
| `DAAR_2025_004_hypertension_codes.txt` | Hypertension |
| `DAAR_2025_004_ldl_codes.txt` | LDL cholesterol |
| `DAAR_2025_004_llt_codes.txt` | Lipid-lowering therapy |
| `DAAR_2025_004_osa_codes.txt` | Obstructive sleep apnoea |
| `DAAR_2025_004_t2dm_codes.txt` | Type 2 diabetes mellitus |
| `DAAR_2025_004_triglycerides_codes.txt` | Triglycerides |

These code lists were part of a wider analysis to understand the patient population for people who were obese and had a relevant comorbidity, and give a sense of scale of how many individual codes build up each code list.

## Key Considerations

- **Defensibility:** Outputs must be explainable and justifiable to NICE stakeholders, not just technically accurate.
- **Human-in-the-loop:** The system supports code list authoring; final validation remains with clinical experts.
- **Transparency over automation:** Surfacing uncertainty and rationale is more valuable than hiding it behind apparent precision.
- **Publicly available data only:** All data sources used must be publicly accessible.
- **Governance:** AI-generated outputs used in NICE analyses carry compliance and accountability implications.
