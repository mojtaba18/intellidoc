# IntelliDoc

**Affordable, evidence-grounded contract intelligence for small and medium-sized businesses.**

IntelliDoc is a focused document intelligence project. Its initial product scope is limited to helping SMEs perform faster first-pass reviews of commercial contracts by extracting selected information, linking every result to source evidence, validating outputs, and routing uncertain cases to a human reviewer.

It is not a legal-advice system and does not replace qualified legal review.

## Product principles

- Solve a narrow, recurring business problem before expanding scope.
- Prefer the simplest architecture that meets measurable quality requirements.
- Ground extracted values in source text and page/section evidence.
- Abstain or request human review when evidence is missing, ambiguous, or conflicting.
- Measure quality, latency, and cost on a fixed evaluation set.
- Keep customer documents, credentials, and private data out of the public repository.

## Current status

**Phase:** Dataset preparation and provider-independent extraction engine complete; Gemini adapter implemented; live model validation pending.

**MVP:** Commercial contract first-pass review.

**Benchmark:** CUAD v1, used as an annotated technical benchmark rather than proof of legal truth or SME-market representativeness.

**Initial extraction categories:**
1. Governing Law
2. Termination For Convenience
3. Anti-Assignment
4. Cap On Liability
5. Audit Rights
6. Insurance
7. Renewal Term
8. Notice Period To Terminate Renewal

The local benchmark currently contains 4,080 contract/category records across 367 train, 41 validation, and 102 official test contracts. The test split must remain untouched during prompt and model development.

## Repository map

- `docs/product/` — product scope and target workflow
- `docs/decisions/` — architecture decision records
- `docs/dataset/` — dataset provenance and inventory
- `docs/evaluation/` — benchmark protocol and evaluation rules
- `scripts/` — reproducible dataset, benchmark, and bounded inference utilities
- `src/` — provider-independent extraction engine and optional model adapters
- `tests/` — automated tests

## Local dataset workflow

The CUAD archive, contract text, split files, and generated benchmark files are local-only and must not be committed.

After the CUAD files have been downloaded and the splits prepared, run:

```powershell
python scripts/prepare_cuad_benchmark.py
python scripts/profile_cuad_contracts.py
python scripts/build_contract_chunks.py
```

The profiling script uses only paragraph context text. It excludes QA questions and answer annotations, and defaults to train and validation so the official test set is not used for exploratory analysis. The chunk builder creates overlapping 12,000-character chunks with 1,200-character overlap, preserves original context offsets, and writes annotation-free JSONL files under the ignored local `datasets/processed/chunks/` directory.

## Evaluation policy

No performance claim is valid until it is produced by a reproducible run on a documented split. CUAD-only evaluation measures agreement with CUAD annotations; it does not prove verified legal presence or absence, nor generalization to every SME contract or jurisdiction.

For binary categories, a CUAD no-answer annotation is not a verified negative. A separate human-reviewed gold set is required to measure true clause presence/absence.

## Data attribution

CUAD is curated by The Atticus Project. See the official [CUAD repository](https://github.com/TheAtticusProject/cuad), [dataset page](https://www.atticusprojectai.org/cuad/), and [Hugging Face dataset card](https://huggingface.co/datasets/theatticusproject/cuad). Preserve required attribution and review source terms before redistributing any dataset material.

## License

The IntelliDoc source-code license has not yet been selected. Do not assume the CUAD dataset license applies to this repository's code.

## Gemini baseline

The optional Gemini provider uses the Interactions API and structured JSON
output. It validates each model finding against an exact quote from the input
chunk and abstains when the quote cannot be matched.

Install and configure it in PowerShell:

```powershell
python -m pip install -e ".[gemini]"
$env:GEMINI_API_KEY = "YOUR_API_KEY"
```

The first live run is deliberately limited to one validation contract:

```powershell
python scripts/run_gemini_extraction.py --chunks datasets/processed/chunks/validation_chunks.jsonl --out datasets/processed/predictions/gemini_validation_sample.jsonl
```

See [Gemini provider setup and safety](docs/architecture/gemini-provider.md).
