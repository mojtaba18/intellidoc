# CUAD Local Dataset Manifest

**Project:** IntelliDoc  
**Audit date:** 2026-12-03  
**Purpose:** Record exact local CUAD artifacts used during dataset discovery and benchmark preparation.

## Local artifacts

| Artifact | Local path | Size (bytes) | SHA-256 |
|---|---|---:|---|
| CUAD SQuAD-style JSON | `datasets/raw/CUAD_v1.json` | 40,128,638 | `ed0b77d85bdf4014d7495800e8e4a70565b48ee6f8a2e5dca9cf8655dbf10eae` |
| CUAD master clauses CSV | `datasets/raw/master_clauses.csv` | 3,955,428 | `4da237bec677bf5b02212d523857cd57a801adde60e8021de063c8cc06823720` |
| GitHub data archive | `datasets/raw/cuad_data.zip` | 18,309,308 | `f8161d18bea4e9c05e78fa6dda61c19c846fb8087ea969c172753bc2f45b999a` |

## JSON discovery audit

The local inspection script reported:

- 510 contract/article records.
- 41 distinct category questions.
- 510 QA instances per category.
- Answer-bearing contracts and answer-span counts vary by category.

The CSV and JSON aggregate answer counts differ for several categories. These differences are **not reconciled** in this manifest. Do not combine CSV and JSON labels or treat their counts as interchangeable until a contract/category-level comparison explains the discrepancies.

## Archive contents

The downloaded ZIP contains:

- `CUADv1.json`
- `test.json`
- `train_separate_questions.json`

The existence of official split files in the archive does not by itself establish that the main JSON file, train file, and test file have compatible contract membership or that there is no overlap. Their schema, title sets, and overlap must be audited before adopting them for evaluation.

## Handling

- Keep raw CUAD files and contract text outside the Git repository.
- Commit only aggregate statistics, manifests, code, and documentation.
- Recompute SHA-256 after any download or replacement; do not silently overwrite a source artifact.
- CUAD is a technical benchmark and must not be presented as representative of SME contract demand.
