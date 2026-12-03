# Baseline Extraction Engine

## Objective

The first engine is a provider-independent, evidence-first pipeline for the eight
initial CUAD categories. It validates model output and aggregates chunk-level
findings into one contract-level result. Model selection and API integration are
separate adapters; provider-specific code must not enter the core aggregation layer.

## Input boundary

Each input chunk is one record from the local annotation-free chunk JSONL:
- `contract_id`, `chunk_id`, `context_index`;
- `start_char` and `end_char`, relative to the original paragraph context;
- `text`, the exact chunk text.

No CUAD question, answer, answer span, or label may be sent to an inference provider.

## Chunk-level model response

The adapter must return one response per chunk with the same `contract_id` and
`chunk_id`. Its `findings` array must contain exactly one entry for each category
in `src/intellidoc/categories.py`.

Each entry has:
- `category`: stable snake_case category key;
- `status`: `found`, `not_found`, or `uncertain`;
- `value`: extracted text for text categories, or `present` for binary categories;
- `evidence_quote`: exact contiguous substring from this chunk;
- `evidence_start_char` and `evidence_end_char`: zero-based, end-exclusive offsets
  relative to this chunk.

For `not_found`, value and evidence fields must be null. The model's chunk-level
`not_found` means only that it did not identify supporting text in that chunk.

## Contract-level aggregation

- A missing chunk response makes every category uncertain; an incomplete scan must
  never become a negative result.
- A found result must have an exact evidence quote whose offsets validate against
  the original chunk.
- Identical values across chunks are deduplicated by source location.
- Conflicting text values become uncertain and retain candidate values for review.
- Any explicit uncertain result remains uncertain.
- A category becomes `not_found` only when every chunk has a valid response and
  every chunk reports `not_found`.
- Contract-level `not_found` means no evidence was located by this scan. It is not
  verified legal absence and must not be presented as a legal conclusion.

## Human review

The contract result sets `review_required` when any category is uncertain.
Production workflow must also route low-quality OCR, malformed documents, and
provider/schema failures to review rather than silently dropping them.

## Test and data-leakage policy

Core validation and aggregation use only chunk text and model predictions. The
CUAD answer annotations remain in the evaluation pipeline and are never included
in model prompts. Develop against train and validation only; keep the official
test split untouched until the baseline and evaluation protocol are frozen.
