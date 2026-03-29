# Experiments

This folder contains five targeted experiments we ran to explore how we could improve on the initial modelling results from `02 - Model Building/`. The modelling notebooks in that folder are frozen for the solution pitch, so everything here is exploratory work that builds on top of those baselines.

Our starting point was the embedding retrieval approach from Notebook 02, which achieved 58.2% average recall at k=100 across the NICE gold-standard code lists. We wanted to see if we could push that number higher by trying different embedding models, fixing our evaluation, combining methods, and exploring SNOMED hierarchy data.

Spoiler: some of these experiments produced negative results, and that is actually useful information. Knowing what does not work is just as valuable as knowing what does, especially when it saves future effort.

## Results at a Glance

| # | Experiment | What We Tested | Outcome | Key Number |
|---|-----------|---------------|---------|------------|
| 01 | Obesity Context Framing | Adding "in obese patients" to queries | Hurts performance | -35 gold codes lost overall |
| 02 | Biomedical Embeddings | SapBERT (clinical NLP model) vs MiniLM | Does not beat MiniLM overall | 53.8% vs 58.2% avg recall |
| 03 | Evaluation Fix | Better gold-standard matching | Significant improvement | Match rate 52.5% to 73.8% |
| 04 | Condition-Adaptive Ensemble | Combining multiple methods | No ensemble beats baseline | Oracle ceiling only 61.2% |
| 05 | SNOMED Hierarchy Expansion | Using concept hierarchies for ASCVD | Modest gains, limited by API access | ASCVD 13.2% at k=500 |

## Experiment 1: Obesity Context Framing

**The question:** Our NICE gold-standard code lists come from an obesity with comorbidities study. Should we be searching for "type 2 diabetes in obese patients" rather than just "type 2 diabetes mellitus"?

**What we did:** For each of the 9 conditions, we defined paired queries (one baseline, one with obesity context) and ran both through the same FAISS index. We compared the retrieved code sets and measured how many gold-standard codes each version found.

**What we found:** Obesity framing actively hurts retrieval. It does not just fail to help, it makes things worse:

| Condition | Baseline Recall | Obesity-Framed Recall | Gold Codes Lost |
|-----------|----------------|----------------------|-----------------|
| Hypertension | 48.2% | 28.9% | 16 |
| T2DM | 59.4% | 47.8% | 8 |
| ASCVD | 1.5% | 0.8% | 7 |
| Dyslipidemia | 45.7% | 34.3% | 4 |

Across all conditions, the obesity framing caused a net loss of 35 gold-standard codes. Not a single condition showed a meaningful benefit.

**Why this happens:** The NICE code lists define clinical conditions comprehensively regardless of patient population. A hypertension code list includes all the ways hypertension gets recorded, whether the patient is obese or not. When we add "associated with obesity" to the query, we steer the embedding search towards obesity-related codes (metabolic syndrome, obesity hypoventilation) and away from the standard hypertension codes that NICE actually curated.

**What this means for the project:** Our original query design was correct. Search for each condition independently and leave the population-level logic (finding patients who have obesity AND one of these conditions) to the downstream data extraction step.

## Experiment 2: Biomedical Embeddings (SapBERT)

**The question:** Our current approach uses all-MiniLM-L6-v2, a general-purpose sentence transformer. Would a model specifically trained on clinical terminology do better?

**What we did:** We tested SapBERT, which was trained on UMLS concept synonym pairs, meaning it was specifically taught that "NIDDM" and "type 2 diabetes mellitus" are the same thing. We encoded all 239,000 SNOMED descriptions with SapBERT (768-dim, compared to MiniLM's 384-dim) and built a new FAISS index. We tested both single-query and multi-query retrieval.

**What we found:** SapBERT does not beat MiniLM on average (53.8% vs 58.2% recall at k=100), but the per-condition picture is more nuanced:

| Condition | MiniLM | SapBERT | Difference |
|-----------|--------|---------|-----------|
| T2DM | 59.4% | 24.6% | -34.8pp (much worse) |
| Hypertension | 48.2% | 48.2% | 0.0pp (identical) |
| OSA | 52.9% | 58.8% | +5.9pp (better) |
| Dyslipidemia (multi-query) | 45.7% | 60.0% | +14.3pp (much better) |

SapBERT's strength is handling clinical abbreviations and synonyms. When we searched for "NIDDM", MiniLM returned nonsense (it has no idea what that abbreviation means), while SapBERT correctly returned diabetes-related codes. But SapBERT seems to struggle with broader description matching, which is why T2DM dropped so dramatically.

**What this means:** SapBERT is not a drop-in replacement for MiniLM, but the two models have complementary strengths. This motivated us to try combining them in Experiment 4.

## Experiment 3: Evaluation Fix

**The question:** Are we measuring our performance correctly? The current evaluation matches NICE terms to SNOMED descriptions by exact text overlap, but many valid matches might be missed because different phrasing is used for the same clinical concept.

**What we did:** We found that NICE entries use CPRD Aurum MedCodeIds (SNOMED description IDs, typically 15-16 digits), while our dataset uses SNOMED concept IDs (9-10 digits). These are different identifier types, so there are zero direct ID matches. We improved the matching in two ways:

1. **Concept ID matching** for the 294 NICE entries that have a `snomed_concept_id` field populated
2. **Embedding similarity matching** for unmatched clinical entries: we encoded each NICE term, found the most similar SNOMED description, and accepted matches with similarity >= 0.90

**What we found:** This made a big difference to our gold standard coverage:

| List | Original Match Rate | Improved Match Rate | New Codes Found |
|------|-------------------|--------------------|-----------------|
| T2DM | 35% | 84% | +39 codes |
| Dyslipidemia | 28% | 73% | +30 codes |
| ASCVD | 51% | 70% | +181 codes |
| Overall clinical | 52.5% | 73.8% | +622 codes |

The embedding matches are high quality (mean similarity 0.95), matching things like "ischaemic heart disease" to "Suspected ischaemic heart disease" which are clearly the same concept.

**What this means:** Our original evaluation was artificially pessimistic for some conditions. T2DM was being measured against only 69 gold codes when there were actually 108 matchable ones. This does not change the retrieval quality, but it gives us a more honest picture of how well our system is actually performing. The improved gold standard (3,274 entries) was used for Experiments 4 and 5.

## Experiment 4: Condition-Adaptive Ensemble

**The question:** Since MiniLM is best for some conditions (T2DM, hypertension) and SapBERT or multi-query approaches are best for others (OSA, dyslipidemia), can we build a smart ensemble that picks the right method for each condition?

**What we did:** We generated ranked code lists from three methods (MiniLM single-query, MiniLM multi-query with LLM-expanded terms, and SapBERT single-query) and tried three ensemble strategies:

- **Strategy A (breadth-based selection):** Automatically pick the method based on condition complexity
- **Strategy B (cross-method RRF):** Merge all ranked lists using Reciprocal Rank Fusion
- **Strategy C (union + frequency):** Codes appearing in multiple methods get ranked higher

**What we found:** This was a negative result. No ensemble strategy beat the MiniLM single-query baseline:

| Strategy | Average Recall at k=100 |
|----------|------------------------|
| MiniLM single-query (baseline) | 59.0% |
| Cross-method RRF | 58.8% |
| Union + frequency | 58.2% |
| Oracle (theoretical ceiling) | 61.2% |

The oracle ceiling (picking the best method per condition) is only 61.2%, just 2.2 percentage points above the baseline. That tells us there is very little room for an ensemble to improve things. The problem is that when you merge ranked lists, the weaker methods dilute the stronger one. For T2DM, MiniLM gets 48.1% on its own, but cross-method RRF drops to 36.1% because SapBERT's poor T2DM results pull the combined ranking down.

**What this means:** For this particular task, a simple single-query embedding search is hard to beat with ensembling. The complementary strengths of different models exist but are not large enough to overcome the dilution effect of merging. If we want to improve, we need to make the individual methods better rather than combining weak signals.

## Experiment 5: SNOMED Hierarchy Expansion

**The question:** ASCVD is our hardest condition (only 1.5% recall at k=100 with 1,266 gold codes). Can we use the SNOMED CT concept hierarchy to systematically find descendant codes? This is how clinical terminologists actually build code lists: start from a top-level concept like "cardiovascular disease" and include all its children and grandchildren.

**What we did:** We defined seed concepts for each condition (e.g. "Coronary arteriosclerosis", "Myocardial infarction", "Cerebrovascular accident" for ASCVD) and tried to expand them using the SNOMED hierarchy. We first attempted the NHS FHIR API and the Snowstorm browser API, but both were inaccessible (authentication required). We fell back to an embedding-based pseudo-hierarchy: for each seed concept, we found all codes with cosine similarity >= 0.65 as a rough approximation of "descendant" codes.

**What we found:**

| Condition | Gold Size | Hierarchy Candidates | True Positives | Recall |
|-----------|-----------|---------------------|----------------|--------|
| ASCVD | 1,266 | 495 | 167 | 13.2% |
| T2DM | 108 | 238 | 59 | 54.6% |
| OSA | 21 | 55 | 12 | 57.1% |

For ASCVD at k=500, the pseudo-hierarchy reached 13.2% recall compared to 6.4% from pure embedding search. That is roughly a 2x improvement, which is encouraging. But the gains are modest because our pseudo-hierarchy is really just multi-seed embedding similarity, which overlaps a lot with what single-query FAISS already finds.

**What this means:** The real SNOMED concept hierarchy (with proper is-a relationship traversal) would likely perform much better than our embedding approximation. Getting access to the SNOMED CT RF2 distribution files or a working terminology server API is probably the single highest-impact next step for improving ASCVD recall.

## Next Steps

Based on what we learned from these experiments, here are the most promising directions for improving the modelling results:

### High priority

1. **Get access to SNOMED CT RF2 data.** This is the biggest potential win. The RF2 distribution includes the `sct2_Relationship` file which has all the is-a parent-child relationships. With that we could do proper hierarchy traversal for ASCVD, which our experiment showed is fundamentally a breadth problem that embedding search alone cannot solve. We could register for a TRUD account (NHS Technology Reference data Update Distribution) to download the UK SNOMED CT release.

2. **Concept-ID based evaluation everywhere.** Experiment 3 showed that our text-matching evaluation was missing nearly half of all matchable codes. Going forward, all experiments and any updated modelling should use the improved gold standard from `artefacts/exp03_improved_gold_standard.csv`.

3. **Adaptive k per condition.** Right now we evaluate at fixed k values (10, 20, 50, 100, 200). But ASCVD has 1,266 gold codes while BMI has only 3. It does not make sense to compare recall at k=100 for both. A smarter approach would set k proportional to the expected list size.

### Medium priority

4. **Condition-specific query strategies.** The ensemble experiment showed that different conditions genuinely respond better to different methods: multi-query for dyslipidemia (+9.2pp), SapBERT for OSA (+4.8pp). Rather than a one-size-fits-all approach, we could build a simple classifier that predicts the best retrieval strategy based on the query.

5. **Fine-tune embeddings on clinical synonym pairs.** SapBERT showed that training on UMLS pairs helps with abbreviations but hurts general matching. A lighter approach would be to fine-tune MiniLM on a small set of clinical synonym pairs (maybe from QOF cluster data) to get the best of both worlds.

6. **Evaluate on more NICE code lists.** We are currently testing on 13 lists from a single study. Getting hold of additional NICE code lists from other disease areas would help us understand how well our approach generalises.

### Lower priority

7. **Interactive feedback loop.** Build a simple interface where an analyst can review the top-k recommendations, accept or reject codes, and have the system learn from those decisions. This would be valuable for a production system but is more engineering than modelling work.

8. **Cross-terminology mapping.** Our current work is SNOMED-only. Mapping to ICD-10 (for hospital data) and dm+d (for medication lists) would extend coverage to the three NICE medication lists we currently cannot evaluate.

## Folder Structure

```
04 - Experiments/
    README.md                                  # This file
    01_obesity_context_framing.ipynb           # Does adding obesity context help?
    02_biomedical_embeddings.ipynb             # SapBERT vs MiniLM comparison
    03_evaluation_concept_matching.ipynb       # Fixing the gold-standard matching
    04_condition_adaptive_ensemble.ipynb       # Combining multiple methods
    05_snomed_hierarchy_expansion.ipynb        # Using SNOMED hierarchy for ASCVD
    artefacts/
        exp01_*.csv                            # Obesity framing metrics
        exp02_*.csv                            # SapBERT metrics and comparison
        exp03_*.csv                            # Improved gold standard and revised metrics
        exp04_*.csv                            # Ensemble strategy metrics
        exp05_*.csv                            # Hierarchy expansion metrics
        sapbert_embeddings.npy                 # SapBERT embeddings (239k x 768)
        sapbert_faiss.index                    # SapBERT FAISS index
        *.png                                  # Comparison charts
```

Each notebook is self-contained and can be run independently. Notebooks 04 and 05 will use the improved gold standard from Notebook 03 if it is available, but they also work fine without it by falling back to the original text-matched gold standard.
