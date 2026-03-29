# Talking Script: Preliminary Solution Pitch

**Presentation:** Clinical Code List Recommendation System
**Team:** 9 | **Duration:** ~15 minutes | **Date:** April 2026

---

## Slide 1: Title Slide
**Presenter:** Sarel | **Duration:** ~30 sec

Good morning/afternoon everyone. We're Team 9, and today we're presenting our preliminary solution for the NICE employer project. Our brief was to build an AI-assisted system that can recommend and justify clinical code lists, and importantly, do so in a way that's defensible, explainable, and reliable. I'll hand you over to the agenda in a moment, but the short version is: we built three progressively more sophisticated approaches, tested them against real NICE code lists, and came away with some clear findings about what works, what doesn't, and where this needs to go next.

---

## Slide 2: Overview
**Presenter:** Sarel | **Duration:** ~30 sec

Here's the roadmap for the next 15 minutes. I'll start with the business context, then Tian Hua will walk you through the data landscape and how we prepared it. After that, Akinyele and Gurdeep will each present one of our first two modelling approaches, Rory will cover the LLM-enhanced pipeline, and then I'll bring it all together with the results comparison, key insights, and next steps.

---

## Slide 3: Business Context
**Presenter:** Sarel | **Duration:** ~2 min

So, what's the problem? NICE produces clinical guidelines that rely on curated lists of clinical codes. These are SNOMED, ICD-10, OPCS-4 codes that define which patients fall into a particular cohort. Right now, building these lists is manual and expert-driven. An analyst might spend days or even weeks hand-picking codes from a vocabulary of over 200,000 SNOMED concepts. There's no standardised process, so two analysts working on the same condition could end up with different lists. And because the reasoning isn't captured systematically, it's hard to reproduce or audit.

What NICE asked us to explore is whether a data-driven pipeline could support this process. Not replace the clinical experts, but give them a better starting point. The idea is to combine real-world NHS usage evidence with semantic understanding and LLM-powered query expansion to generate candidate code lists that an analyst can then review and refine.

I'll now hand over to Tian Hua, who'll take us through the data we had to work with.

---

## Slide 4: Data Landscape
**Presenter:** Tian Hua | **Duration:** ~1.5 min

Thanks, Sarel. We worked with five publicly available NHS datasets, spanning primary care, secondary care, and policy frameworks.

The backbone is the NHS England SNOMED code usage data: 239,000 clinical codes recorded across 14 years of primary care activity, from 2011 to 2025. This tells us how frequently each code is actually used in GP systems.

We also brought in ICD-10 and OPCS-4 usage data from the Bennett Institute's OpenCodeCounts project, giving us about 12,600 diagnosis codes and 10,000 procedure codes from secondary care.

On the policy side, we have the QOF business rules, which define around 349 clinical code clusters tied to NHS quality indicators across four versions, from 2022 through to 2026.

And finally, NICE provided us with 13 gold-standard code lists from a recent obesity and comorbidities study. These are the benchmark we evaluate our models against. They range from just 9 codes for something narrow like triglycerides, all the way up to over 2,000 codes for ASCVD (Atherosclerotic Cardiovascular Disease), which covers heart disease, stroke, and peripheral artery disease.

---

## Slide 5: Data Preparation
**Presenter:** Tian Hua | **Duration:** ~1 min

The preparation pipeline had four stages. First, ingestion: loading 14 annual SNOMED files, the ICD-10 and OPCS-4 breakdowns, four versions of QOF rules, and the NICE code lists.

Then cleaning: type conversions, handling suppressed values, normalising column names across different formats and versions.

Feature engineering was the most involved step. We built 18 features per code system, covering usage intensity, demographic profiles, temporal stability, and semantic type. One useful finding here: the top 4% of ICD-10 codes capture 80% of all NHS hospital activity. That kind of concentration tells us frequency is a powerful signal, but it can't be the only one.

All of this feeds into nine conformed Parquet datasets that our models draw from. Over to Akinyele for our first modelling approach.

---

## Slide 6: TF-IDF Baseline
**Presenter:** Akinyele | **Duration:** ~2 min

Thanks, Tian Hua. Our first approach is a traditional NLP baseline using Term Frequency-Inverse Document Frequency or TF-IDF for short.

We took 170,000 SNOMED codes, vectorised their clinical descriptions using TF-IDF weighting, and applied K-Means clustering with 100 clusters alongside LDA topic modelling with 20 topics. The idea was straightforward: given a search query like "type 2 diabetes," find the codes whose descriptions are most similar based on term frequency.

At k equals 100, meaning the top 100 recommended codes, we achieved an average recall of 43.8% across the NICE conditions, with 10.7% precision and an F1 of 13.4%.

That's a reasonable starting point, but TF-IDF has a fundamental limitation: it only matches on word overlap. If a clinician searches for "type 2 diabetes" but the code description says "NIDDM" or "non-insulin dependent diabetes mellitus," TF-IDF won't find it. Synonyms, abbreviations, and alternative phrasings are invisible to this method, and in clinical terminology, that's a big gap.

This gave us a clear baseline to improve on. Gurdeep will now show what happens when we move to semantic understanding.

---

## Slide 7: Semantic Embeddings
**Presenter:** Gurdeep | **Duration:** ~2 min

Thanks, Akinyele. The limitation we just heard about, the synonym gap, is exactly what semantic embeddings address.

We encoded all 239,000 SNOMED codes using the all-MiniLM-L6-v2 sentence transformer, which produces 384-dimensional dense vectors. These vectors capture meaning, not just words. So "type 2 diabetes" and "NIDDM" end up close together in the embedding space even though they share no words. We built a FAISS index over these vectors for fast retrieval.

The results were a clear step up. Average recall at k=100 jumped to 58.2%, which is a 14-point improvement over TF-IDF. The biggest wins came exactly where you'd expect: conditions with lots of synonyms. Type 2 diabetes went from 24.6% to 59.4% recall, that's a 35-point gain. Dyslipidemia went from 11.4% to 45.7%.

We also ran UMAP dimensionality reduction on the embeddings and the visualisation confirmed that codes cluster by clinical meaning. Diabetes codes sit together, hypertension codes form their own group. This is exactly the property we need for code list recommendation: find one code, and its neighbours are likely relevant too.

Over to Rory for our third approach.

---

## Slide 8: LLM-Enhanced Pipeline
**Presenter:** Rory | **Duration:** ~2 min

Thanks, Gurdeep. Embeddings work well for focused conditions, but what about something broad like ASCVD, which covers coronary heart disease, cerebrovascular disease, peripheral artery disease, and more? A single search query can't capture all of that.

That's where the LLM-enhanced pipeline comes in. It has four stages. First, query expansion: we ask an LLM to generate synonyms, subtypes, and abbreviations for the condition. For ASCVD, it produced 33 distinct search terms. Second, multi-query retrieval: each of those terms is embedded and searched against our FAISS index, and results are fused using reciprocal rank fusion. Third, evidence re-ranking: we re-score the candidates using a composite of four signals: 40% retrieval score, 25% NHS usage frequency, 25% QOF membership, and 10% active status. This grounds the recommendations in real-world clinical practice. Finally, the LLM generates a one-to-two sentence rationale for each recommended code.

The headline result: for ASCVD, recall went from 0.2% with TF-IDF and 1.5% with plain embeddings, up to 6.4%. That's still modest in absolute terms given the list has over 2,000 codes, but it's a meaningful breakthrough for a condition that was essentially invisible to the other methods.

Back to Sarel for the full comparison.

---

## Slide 9: Results Comparison
**Presenter:** Sarel | **Duration:** ~1.5 min

Thanks, Rory. So here's how all three approaches stack up across nine NICE clinical conditions at k=100.

The main takeaway is that there's no universal winner. Embeddings lead overall with 58.2% average recall, winning on four of seven focused conditions. The LLM pipeline is strongest for broad, multi-domain conditions: it leads on dyslipidemia and ASCVD. And for the very narrowest lists, like BMI and triglycerides, all three methods achieve near-perfect recall because the lists are small enough that even basic matching works.

The interesting cases are in the middle. Type 2 diabetes is a clear win for embeddings at 59% versus 38% for the LLM pipeline. This is because the LLM's query expansion actually introduces noise for a well-defined condition. But for ASCVD, you genuinely need that expansion to cover the breadth of the domain.

---

## Slide 10: Key Insights
**Presenter:** Sarel | **Duration:** ~1 min

Five key takeaways from this work. First, embeddings bridge the synonym gap and that single change is the biggest driver of performance, a 14-point average improvement.

Second, LLM expansion is context-dependent. It's essential for broad concepts but can dilute focused searches. A production system would need to adapt its strategy based on the query.

Third, evidence grounding adds practical value. Re-ranking with NHS usage and QOF membership gives analysts confidence that recommendations reflect actual clinical practice.

Fourth, expert review remains essential. This system produces candidates, not final answers. The human-in-the-loop isn't a limitation, it's the design.

And fifth, the data itself shows a universal long-tail distribution across all coding systems. The top 4% of codes account for 80% of activity, which means frequency is a powerful signal but can't be relied on alone.

---

## Slide 11: Integration & Next Steps
**Presenter:** Sarel | **Duration:** ~1 min

So what would a production system look like? Our recommendation is embedding-based search as the default, with LLM expansion available on demand for broad or ambiguous concepts. The evidence layer re-ranks using usage and QOF signals, and the system generates rationales with source citations. Everything goes to the analyst as candidates for review, never as final outputs.

There are production gaps we still need to address. The most important is SNOMED RF2 integration, which would give us concept-level matching and hierarchy traversal instead of text matching. We also need cross-terminology mapping between SNOMED, ICD-10, and OPCS-4, and dm+d integration for medication codes, which we couldn't evaluate because the NICE medication lists use product-level identifiers.

And an important caveat: our evaluation is based on 13 code lists from a single NICE study. Broader benchmarking across disease areas is needed before this is production-ready.

---

## Slide 12: Thank You
**Presenter:** Sarel | **Duration:** ~15 sec

To wrap up: three approaches compared, 239,000 SNOMED codes analysed, 58.2% best average recall. Thank you for listening.