# CUAD v1 Category Inventory

**Source:** The Atticus Project CUAD v1 readme/datasheet  
**Purpose:** Product-fit screening for IntelliDoc; this is not yet a final MVP taxonomy.

CUAD defines 41 categories. Thirty-three use Yes/No answers; eight use normalized entity/date/value answers. Some categories overlap or depend on one another (notably contract dates/renewal and license categories).

| # | CUAD category | Answer format | Initial SME relevance | Initial disposition |
|---:|---|---|---|---|
| 1 | Document Name | Contract name | Medium | Metadata |
| 2 | Parties | Entity names | High | Metadata candidate |
| 3 | Agreement Date | Date | Medium | Metadata |
| 4 | Effective Date | Date | High | Metadata candidate |
| 5 | Expiration Date | Date / perpetual | High | Candidate: term |
| 6 | Renewal Term | Years/months / perpetual | High | Candidate |
| 7 | Notice to Terminate Renewal | Days/months/years | High | Candidate |
| 8 | Governing Law | State/province/country | Medium | Candidate |
| 9 | Most Favored Nation | Yes/No | Low–Medium | Defer |
| 10 | Non-Compete | Yes/No | Medium | Defer; context-specific |
| 11 | Exclusivity | Yes/No | High | Candidate reserve |
| 12 | No-Solicit of Customers | Yes/No | Low–Medium | Defer |
| 13 | Competitive Restriction Exception | Yes/No | Low | Defer |
| 14 | No-Solicit of Employees | Yes/No | Low–Medium | Defer |
| 15 | Non-Disparagement | Yes/No | Low | Defer |
| 16 | Termination for Convenience | Yes/No | High | Candidate |
| 17 | Right of First Refusal, Offer or Negotiation (ROFR/ROFO/ROFN) | Yes/No | Low–Medium | Defer |
| 18 | Change of Control | Yes/No | Medium | Defer |
| 19 | Anti-Assignment | Yes/No | High | Candidate |
| 20 | Revenue/Profit Sharing | Yes/No | Medium | Defer |
| 21 | Price Restriction | Yes/No | High | Candidate reserve |
| 22 | Minimum Commitment | Yes/No | High | Candidate reserve |
| 23 | Volume Restriction | Yes/No | Medium | Defer |
| 24 | IP Ownership Assignment | Yes/No | High for IP/service deals | Defer; sector-specific |
| 25 | Joint IP Ownership | Yes/No | Medium | Defer |
| 26 | License Grant | Yes/No | High for software/IP deals | Defer; sector-specific |
| 27 | Non-Transferable License | Yes/No | Medium | Defer |
| 28 | Affiliate IP License-Licensor | Yes/No | Low–Medium | Defer |
| 29 | Affiliate IP License-Licensee | Yes/No | Low–Medium | Defer |
| 30 | Unlimited/All-You-Can-Eat License | Yes/No | Low | Defer |
| 31 | Irrevocable or Perpetual License | Yes/No | Medium | Defer |
| 32 | Source Code Escrow | Yes/No | Low for general SMEs | Defer |
| 33 | Post-Termination Services | Yes/No | High | Candidate reserve |
| 34 | Audit Rights | Yes/No | High | Candidate |
| 35 | Uncapped Liability | Yes/No | High | Candidate reserve; pair with cap |
| 36 | Cap on Liability | Yes/No | High | Candidate |
| 37 | Liquidated Damages | Yes/No | Medium–High | Candidate reserve |
| 38 | Warranty Duration | Months/years | Medium–High | Candidate reserve |
| 39 | Insurance | Yes/No | High in vendor/service contracts | Candidate |
| 40 | Covenant Not to Sue | Yes/No | Low | Defer |
| 41 | Third Party Beneficiary | Yes/No | Low–Medium | Defer |

## Provisional shortlist for quantitative validation

The following eight categories are the current **working shortlist**, not a final locked selection:

1. Governing Law
2. Termination for Convenience
3. Anti-Assignment
4. Cap on Liability
5. Audit Rights
6. Insurance
7. Renewal Term
8. Notice to Terminate Renewal

Why these eight: they cover governing framework, exit/renewal mechanics, transfer restrictions, financial exposure, oversight rights, and insurance obligations. These are plausible recurring concerns in vendor, service, supply, and commercial agreements. This is a product hypothesis, not a claim about all SMEs.

**Important:** Cap on Liability and Uncapped Liability are related and must be reviewed together during interpretation. The term/renewal categories overlap and may depend on effective/expiration-date context. The eight-category limit applies to the clause-review MVP; basic document metadata (document name, parties, dates) may be handled as a separate intake layer if the dataset supports it.

## Quantitative gate before final selection

For every category, calculate:
- number of distinct contracts with at least one positive annotation;
- total positive answer spans;
- distribution of spans per positive contract;
- answer length and annotation edge cases;
- contract-level train/test coverage.

Do not infer prevalence from the number of paragraph-level QA records. A category with few positive contracts may still be commercially important, but it may not support a reliable CUAD benchmark. Conversely, high CUAD prevalence does not prove SME demand.


## Local CSV discovery results (2026-12-03)

The downloaded `master_clauses.csv` was inspected locally with `scripts/inspect_cuad.py`.

- Contracts: 510
- Columns: 83
- Answer columns detected: 41
- The renewal-notice answer column is named `Notice Period To Terminate Renewal- Answer` (note the space after the hyphen). The inventory label `Notice to Terminate Renewal` is a normalized product-facing name.
- The counts below are dataset annotation counts, not measured SME market prevalence or model performance.
- For Yes/No categories, positive/negative counts are the number of contracts labelled Yes/No.
- For Text/value categories, the populated count means an answer value was present; it must not be interpreted as a positive clause classification.
- Clause-context items are counts parsed from the corresponding context-list columns. They are not guaranteed to be unique clauses or independent evaluation examples.

### Working shortlist: observed annotation coverage

| Product-facing category | CUAD CSV category | Answered/populated contracts | Positive Yes contracts | Negative No contracts | Clause-context items |
|---|---|---:|---:|---:|---:|
| Governing Law | Governing Law | 433 | N/A (text/value) | N/A | 457 |
| Anti-Assignment | Anti-Assignment | 510 | 374 | 136 | 612 |
| Cap on Liability | Cap On Liability | 510 | 275 | 235 | 632 |
| Audit Rights | Audit Rights | 510 | 214 | 296 | 613 |
| Termination for Convenience | Termination For Convenience | 510 | 183 | 327 | 223 |
| Insurance | Insurance | 510 | 167 | 343 | 531 |
| Renewal Term | Renewal Term | 163 | N/A (text/value) | N/A | 199 |
| Notice to Terminate Renewal | Notice Period To Terminate Renewal | 100 | N/A (text/value) | N/A | 117 |
| Uncapped Liability (paired interpretation) | Uncapped Liability | 510 | 111 | 399 | 151 |

### Current decision

Retain the eight categories in the shortlist above for the first benchmark iteration. Interpret `Cap On Liability` together with `Uncapped Liability`; do not present either field in isolation. Keep contract metadata (parties, dates, document name) in a separate intake layer rather than consuming the eight clause-review slots.

This is a benchmark shortlist, not a claim that CUAD represents SME contract demand. Before locking the MVP taxonomy, validate the shortlist against representative SME workflows and check annotation quality and contract-level train/test coverage. CUAD does not cover several potentially important SME review topics (for example payment terms, scope/deliverables, confidentiality, and data-protection obligations); those require a separate source/benchmark if included in the product.

## Source caveats

CUAD contracts were selected from SEC EDGAR and span 25 contract-type groups. The dataset authors explicitly state that the categories/contracts are not comprehensive or representative. The corpus was designed around lawyer review in corporate transactions, not around a representative sample of small-business purchasing workflows.

The dataset's CC BY 4.0 declaration applies to CUAD as released; the authors make no warranty about the license status of the underlying EDGAR contracts. Do not redistribute raw contracts or use them as customer documents without a separate rights review.

Source: [Official CUAD v1 readme/datasheet](https://huggingface.co/datasets/theatticusproject/cuad/blob/main/CUAD_v1/CUAD%20v1%20ReadMe%20_%20Datasheet/CUAD_v1_README.txt).
