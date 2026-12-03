# ADR-001: Focus the MVP on SME commercial-contract first-pass review

- **Status:** Accepted as initial product direction
- **Date:** 2026-12-03

## Context

A general-purpose document intelligence platform would expand the problem space, data requirements, integrations, and operating costs before the project has evidence of customer value. The initial target is a small or medium-sized business that needs help locating selected information in commercial contracts.

## Decision

Build a focused contract first-pass review assistant. It extracts only a limited set of commercially useful fields, cites source evidence, validates results, and routes uncertain cases to a human reviewer.

The initial benchmark will use CUAD v1 for contract clause extraction experiments. CUAD is not assumed to represent all SME contracts, industries, jurisdictions, or operational needs.

## Alternatives considered

1. **General document intelligence platform** — rejected for MVP because it broadens ingestion, taxonomy, evaluation, and support requirements.
2. **Full legal-review automation** — rejected because legal judgments and signing decisions require qualified human expertise and create unacceptable product claims.
3. **Contract Q&A chatbot only** — rejected because conversational answers alone do not guarantee structured extraction, evidence completeness, validation, or measurable field-level performance.

## Consequences

- The first release supports a narrow English-language PDF contract workflow.
- The initial field taxonomy remains undecided until category inventory and workflow relevance analysis are complete.
- OCR/multimodal processing is introduced only where document characteristics and evaluation justify it.
- Product claims must distinguish benchmark performance from real-world customer outcomes.
- Expansion requires new evidence and a separate scope decision.
