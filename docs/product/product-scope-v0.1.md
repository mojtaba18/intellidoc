# Product Scope v0.1

**Status:** Proposed baseline  
**Product:** IntelliDoc  
**Target customer:** Small and medium-sized businesses with recurring commercial-contract review work

## 1. Target problem

SMEs may receive, renew, or negotiate commercial contracts without having a dedicated legal-operations team. Important information can be difficult to locate consistently, and first-pass review can consume staff time.

IntelliDoc will support a bounded first-pass workflow: identify selected contract information, show the exact supporting text, flag missing or ambiguous evidence, and prepare a review queue for a human.

This problem statement is a product hypothesis. It must be validated against real SME workflows before being represented as proven market demand.

## 2. Initial user and workflow

**Primary user:** An operations, procurement, finance, or business owner who needs to understand selected terms in a commercial contract.

**Initial workflow:**
1. User uploads one contract PDF.
2. System extracts text and records document/page provenance.
3. System identifies supported fields from the approved MVP taxonomy.
4. Every extracted value includes a source excerpt and location.
5. Validation checks schema, evidence, and cross-field consistency.
6. Uncertain or unsupported results are marked for human review.
7. User receives a structured review summary and can inspect the original evidence.

## 3. Product outcome

Reduce the effort required for a first-pass review of selected contract terms while preserving traceability and human control.

The product does not make legal decisions, determine enforceability, recommend whether a party should sign, or replace a lawyer.

## 4. MVP boundaries

### In scope
- English-language commercial contracts for the first benchmark.
- PDF ingestion.
- Text extraction and document-quality diagnostics.
- A small, justified set of contract fields/categories, selected after CUAD inventory and SME workflow analysis.
- Evidence-grounded structured extraction.
- Schema and evidence validation.
- Explicit states for complete, missing, ambiguous, conflicting, and review-required results.
- Human review of flagged results.
- Reproducible evaluation of extraction quality, latency, and cost.
- Local Docker-based demonstration and documented API boundary.

### Explicitly out of scope for MVP
- Legal advice or legal risk scoring presented as authoritative.
- Automated accept/reject/sign decisions.
- All document types and all contract categories.
- Multilingual support.
- Full contract lifecycle management, e-signature, negotiation, or repository replacement.
- Enterprise SSO, complex multi-tenant SaaS, and high-availability deployment.
- Custom model training unless baseline experiments prove it necessary.
- OCR and multimodal processing for every document by default; routing must be justified by measurable need.

## 5. SME constraints and design implications

- Keep deployment and operations simple.
- Avoid mandatory paid infrastructure where a reliable lower-cost option exists.
- Minimize per-document inference cost.
- Do not require a human to re-check every correctly supported field.
- Do not hide uncertainty behind a model-generated confidence score.
- Preserve customer data ownership and provide exportable results.
- Treat uploaded document text as untrusted input.

## 6. Success metrics to establish

No target values are claimed yet. Baselines and thresholds will be set after dataset inspection and initial experiments.

- Field-level precision, recall, and F1.
- Exact-match / normalized-match accuracy where appropriate.
- Evidence support rate and evidence-location accuracy.
- Unsupported assertion rate.
- Schema-valid output rate.
- Human-review rate and correction rate.
- End-to-end latency per document.
- Variable cost per document.
- Failure rate by document quality/type.

## 7. Product decision rule

A feature enters the MVP only when it:
1. addresses a recurring user problem,
2. has a measurable acceptance criterion,
3. can be delivered and operated within an SME-appropriate cost/complexity envelope, and
4. does not undermine evidence traceability or human oversight.

A technically impressive feature that fails these tests is deferred.
