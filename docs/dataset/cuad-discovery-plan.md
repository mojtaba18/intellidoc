# CUAD Dataset Discovery Plan

**Status:** In progress  
**Source:** The Atticus Project, CUAD v1  
**Purpose:** Determine whether and how CUAD can support IntelliDoc's initial contract-extraction benchmark.

## 1. Verified source facts

The CUAD v1 dataset card and datasheet describe:
- 510 commercial legal contracts.
- 41 manually annotated contract-review categories.
- More than 13,000 labels/annotations.
- A master clauses CSV with 83 columns and 511 rows (header plus 510 contracts).
- A SQuAD-style JSON representation.
- 28 Excel label-group files.
- 510 PDF files and 510 TXT files.

Sources:
- https://www.atticusprojectai.org/cuad/
- https://github.com/TheAtticusProject/cuad
- https://huggingface.co/datasets/theatticusproject/cuad

The Hugging Face dataset card declares CC BY 4.0. Dataset licensing does not establish that every underlying contract is suitable for unrestricted redistribution or customer-data use. Preserve attribution and review the source terms before redistribution.

## 2. What CUAD can and cannot validate

**Can support:**
- Text-based clause/field extraction experiments.
- Comparison of extraction strategies on a shared labeled corpus.
- Field-level evaluation against human annotations.
- Evidence-span matching experiments.

**Cannot, by itself, establish:**
- OCR quality on scanned contracts.
- Performance on all SME contract types or jurisdictions.
- Real-world customer demand or willingness to pay.
- Legal correctness or quality of legal advice.
- Production reliability on arbitrary customer uploads.

## 3. Discovery tasks

1. Obtain the official dataset files locally; do not commit raw data to this repository.
2. Verify archive/source identity and record retrieval date and checksum.
3. Inspect CSV header structure and all 41 category names.
4. Parse JSON schema, contract IDs, question/category mapping, answer spans, and unanswerable examples.
5. Compute category coverage: positive contracts, total answer spans, answer-length distribution, and missing/negative coverage.
6. Inspect representative examples for overlapping labels, long clauses, ambiguous boundaries, and annotation artifacts.
7. Map categories to common SME workflows (operations, procurement, finance, sales, vendor/customer management).
8. Select a small initial set only after reviewing prevalence, business utility, annotation quality, and evaluation feasibility.
9. Define contract-level train/validation/test splits; never split pages or chunks from one contract across partitions.
10. Record limitations and any transformation from source data.

## 4. Selection rubric

Score each candidate category on:
- SME business relevance (0–5).
- Expected frequency in target workflows (0–5; mark as hypothesis until supported).
- Financial/operational consequence of missing it (0–5).
- Annotation clarity and consistency (0–5).
- Sufficient positive examples for meaningful evaluation (0–5).
- Extraction feasibility with evidence (0–5).

Do not select categories by score alone. Document trade-offs and reject categories with insufficient or ambiguous ground truth.

## 5. Benchmark protocol requirements

- Keep all pages/sections from one contract in a single split.
- Freeze a test set before prompt/model iteration.
- Report per-category and macro metrics; do not report only a pooled score.
- Define matching rules for exact text, normalized text, and multiple valid answer spans.
- Score evidence separately from answer text.
- Track abstentions, false positives, and missing-answer behavior.
- Record model/provider/version, prompt version, parameters, run date, latency, and estimated cost.
- Do not tune against the final test set.

## 6. Next deliverable

A machine-readable category inventory (CSV/JSON) plus a short report containing category coverage, examples, limitations, and a justified shortlist for MVP consideration.
