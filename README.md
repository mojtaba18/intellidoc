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

**Phase:** Project setup and dataset discovery  
**MVP:** Commercial contract first-pass review  
**Benchmark candidate:** Contract Understanding Atticus Dataset (CUAD v1)  
**Initial extraction categories:** Not selected yet; selection follows dataset and SME-workflow analysis.

## Repository map

- `docs/product/` — product scope and target workflow
- `docs/decisions/` — architecture decision records (ADRs)
- `docs/dataset/` — dataset provenance, inventory, and benchmark protocol
- `scripts/` — reproducible project utilities
- `src/` — application source (to be added after baseline requirements)
- `tests/` — automated tests

## Quick start

Python 3.11 or newer is recommended.

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate
pip install -e ".[dev]"
```

Dataset inspection commands and download instructions will be documented in `docs/dataset/` after source-file layout is verified. Do not commit the CUAD archive or contract files to this repository.

## Evaluation policy

No performance claim is valid until it is produced by a reproducible run on a documented split. CUAD is a research benchmark, not proof that the product generalizes to every SME contract or jurisdiction.

## Data attribution

CUAD is curated by The Atticus Project. See the official [CUAD repository](https://github.com/TheAtticusProject/cuad), [dataset page](https://www.atticusprojectai.org/cuad/), and [Hugging Face dataset card](https://huggingface.co/datasets/theatticusproject/cuad). Preserve required attribution and review source terms before redistributing any dataset material.

## License

The IntelliDoc source-code license has not yet been selected. Do not assume the CUAD dataset license applies to this repository's code.
