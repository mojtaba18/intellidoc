# Gemini Provider

## Purpose

The Gemini adapter connects the provider-independent extraction pipeline to the
Gemini Interactions API. It requests structured JSON for the eight initial
categories and converts exact evidence quotes into chunk-relative offsets.

The adapter deliberately does not trust model-generated offsets. It searches
for the returned quote in the original chunk text. If a quote is missing or
cannot be matched exactly, that finding is changed to `uncertain`. The core
extraction validator then performs its normal validation and maps offsets back
to the source paragraph.

## Setup

Install the optional provider dependency:

```powershell
python -m pip install -e ".[gemini]"
```

Create an API key in Google AI Studio and set it in the current PowerShell
session. Never commit the key or place it in source code:

```powershell
$env:GEMINI_API_KEY = "YOUR_API_KEY"
```

The default model is `gemini-3.8-flash`. Override it with `GEMINI_MODEL` or
the runner's `--model` argument if model availability or account limits differ.

## First bounded run

Build the local validation chunks if they do not already exist:

```powershell
python scripts/build_contract_chunks.py --splits validation
```

Run one contract only. This default is intentional: a contract can contain
multiple chunks and therefore trigger multiple model requests.

```powershell
python scripts/run_gemini_extraction.py --chunks datasets/processed/chunks/validation_chunks.jsonl --out datasets/processed/predictions/gemini_validation_sample.jsonl
```

Increase the request scope explicitly with `--max-contracts N` only after
checking model access, request limits, output quality, and usage in AI Studio.

## Safety and evaluation

- The runner defaults to one contract and does not touch the official Test split.
- The API key is read from the environment; it is not written to output files.
- Interactions are created with `store=False` to request stateless processing.
- If an evidence quote appears more than once in a chunk, the adapter abstains
  rather than guessing which occurrence supports the finding.
- Contract text is sent to Google's Gemini API. Do not send confidential client
  contracts without an appropriate client-approved data-processing arrangement.
- Model output is treated as untrusted. Invalid JSON, missing categories,
  duplicate categories, invalid statuses, and malformed values fail validation.
- A found result without an exact source quote becomes uncertain.
- A chunk-level `not_found` is not a verified legal absence. Contract-level
  aggregation only reports `not_found` when every chunk has a valid response
  and none contains evidence.
- The synthetic demo is not a model-quality result. Run the annotation-aware
  evaluator on validation predictions before making any performance claim.

The first live run is an integration smoke test, not a benchmark result. Model
quality, evidence accuracy, latency, and cost still need to be measured.
