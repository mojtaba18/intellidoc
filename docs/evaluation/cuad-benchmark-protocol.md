# CUAD Benchmark Protocol v0.2

## Purpose

Use CUAD v1 to measure extraction behavior on its annotated contract-review tasks. CUAD is a technical benchmark, not a representative sample of SME demand or contract types.

## Source and input

- Preferred starting file: `CUAD_v1/master_clauses.csv`
- Alternative format for span-level experiments: `CUAD_v1/CUAD_v1.json`
- Official source: https://huggingface.co/datasets/theatticusproject/cuad
- Keep the downloaded archive and raw contracts outside this Git repository.
- Do not publish raw contract text, extracted clause text, or source PDFs in this repository.

## First-pass dataset audit

Run:

```powershell
python scripts/inspect_cuad.py datasets/raw/master_clauses.csv
python scripts/inspect_cuad.py datasets/raw/CUAD_v1.json
```

Record aggregate results only. For each category, review:
- distinct contracts with a usable answer;
- positive Yes labels for binary categories;
- total clause-context items;
- span counts and mean answer length in JSON mode;
- missing, redacted, malformed, or ambiguous annotations.

The CSV's paired `Category` and `Category-Answer` columns are the normalized master view. The JSON view is paragraph-oriented and can contain multiple QA instances for the same contract/category. Do not treat QA-instance counts as contract prevalence.

## Verified official split

Local audit of the downloaded `cuad_data.zip` confirmed:
- `train_separate_questions.json`: 408 unique contracts;
- `test.json`: 102 unique contracts;
- zero duplicate titles in either file;
- zero contract overlap between Train and Test;
- all 510 titles are present in the main `CUAD_v1.json`.

This is a contract-level 80/20 split. Preserve the official 102-contract test set.

## Reproducible local split generation

The official 408-contract training partition is split again, by contract, into training and validation sets. The default is seed 42 and 10% validation (41 contracts):

```powershell
python scripts/create_cuad_splits.py
```

Expected output counts:
- Train: 367
- Validation: 41
- Test (official): 102

The script writes `train.json`, `validation.json`, `test.json`, and `manifest.json` under `datasets/processed/splits/`. The manifest records the seed and contract-title membership. The entire `datasets/` directory is gitignored; do not commit generated dataset files or contract titles.

## Contract-level benchmark preparation

After generating the splits, run:

```powershell
python scripts/prepare_cuad_benchmark.py
```

The script creates one record per contract and selected category (eight records per contract) in:
- `datasets/processed/benchmark/train.jsonl`
- `datasets/processed/benchmark/validation.jsonl`
- `datasets/processed/benchmark/test.jsonl`
- `datasets/processed/benchmark/summary.json`

Each answer span retains its text, paragraph context, paragraph index, and source offset. Labels describe CUAD annotations, not independently verified legal truth:

| Label | Meaning |
|---|---|
| `present` | One or more answer spans are annotated in CUAD for a binary category |
| `no_answer_annotated` | A binary-category QA exists but has no answer span; this does not prove the clause is absent |
| `value_found` | One or more value answer spans are annotated in CUAD |
| `no_value_annotated` | A text/value QA exists but has no answer span; this does not prove the value is absent |
| `unannotated` | No matching QA instance was found |

Do not relabel `no_answer_annotated` as `absent` unless the complete contract has been independently reviewed and the absence has been verified. A CUAD `is_impossible=true` flag is annotation metadata, not independent proof of legal absence.

The script also checks duplicate contract titles, answer-offset validity, record counts, and contract overlap. Review its diagnostics before using these records as evaluation ground truth. The script does not resolve annotation errors or establish legal correctness.

## Split policy

- Split by contract, never by paragraph, page, or clause.
- Keep every paragraph and annotation from one contract in exactly one split.
- Use a fixed, documented seed and persist the contract-title manifest locally.
- If an official CUAD split is used, verify its provenance and document it. Do not silently substitute a third-party split.
- No prompt tuning, threshold selection, or model selection on the final test set.

## Evaluation design

For CUAD-only evaluation, report annotation-detection performance rather than claiming verified legal clause presence/absence:
- contract-level precision, recall, and F1 against CUAD's annotated-answer labels;
- span-level exact match and token-overlap F1 where applicable;
- field-level accuracy for normalized dates, names, jurisdictions, and values;
- evidence accuracy: whether cited evidence actually supports the extracted value;
- schema validity and abstention/review rate;
- false-positive rate on contracts with no answer annotated by CUAD.

Do not describe these no-answer records as confirmed clause-absent negatives. For a true clause-presence/absence metric, create a separately human-reviewed gold set in which reviewers inspect the complete contract and record verified presence, verified absence, or uncertain. Report that evaluation separately from CUAD.

Report macro averages across categories as well as per-category values. Include confidence intervals where feasible; with only 510 contracts, avoid over-interpreting small differences.

## Operational measurements

On a fixed hardware/model configuration, record:
- latency per contract and per page;
- input/output tokens or equivalent provider usage;
- estimated cost per contract;
- OCR failure rate and extraction failure rate;
- percentage routed to human review.

Do not claim production-grade OCR performance from CUAD alone: its annotations are not an independent scanned-document OCR benchmark.

## Category selection gate

The eight-category MVP shortlist remains provisional until the audit is complete. Select categories using both:
1. SME workflow value and risk reduction;
2. sufficient annotation coverage and usable evidence in CUAD.

A high dataset frequency is not proof of SME demand. A commercially important but sparse category may need a separate manually curated evaluation set rather than being dropped automatically.

## Manual annotation spot-check

Before training a baseline, inspect representative answered and no-answer examples from the training split:

```powershell
python scripts/audit_cuad_annotations.py --per-label 2
```

The script samples contracts per category/label and writes local excerpts to `datasets/processed/benchmark/annotation_audit.txt`. It reports category QA instances, `is_impossible`, answer text, and paragraph context. It defaults to the training split so the official test set is not used for exploratory inspection. To inspect validation examples separately:

```powershell
python scripts/audit_cuad_annotations.py --split validation
```

The audit is a spot-check, not proof that all annotations are correct. A displayed context excerpt may be truncated; verifying absence requires review of the complete contract.
