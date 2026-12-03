# CUAD Annotation-Aware Evaluator

## Purpose

`scripts/evaluate_cuad_predictions.py` compares contract-level extraction results with the prepared CUAD benchmark records. It uses only the selected split and does not inspect raw contract files.

Example using validation:

```powershell
python scripts/evaluate_cuad_predictions.py --predictions datasets/processed/predictions/validation_results.jsonl --benchmark datasets/processed/benchmark/validation.jsonl --split validation --out datasets/processed/evaluation/validation_metrics.json
```

The prediction file must contain one contract-level JSON object per line, in the schema emitted by `run_extraction_pipeline.py`.

## Metric semantics

- Binary categories: report recall over contracts labeled `present` by CUAD.
- Text categories: report recall over contracts labeled `value_found`, exact-match accuracy, and best token-overlap F1 against the annotated answer spans.
- Missing predictions for annotated-positive contracts count as missed detections.
- `no_answer_annotated`, `no_value_annotated`, and `unannotated` are unknown labels, not verified negatives.
- Predictions on those unknown records are counted separately as `predictions_on_no_answer_or_unannotated`; they are not counted as false positives.
- Negative-class precision, specificity, and accuracy are intentionally not reported because CUAD no-answer labels do not establish true absence.

The macro metrics average category-level values. Text extraction metrics are macro-averaged over text categories only.

## Development policy

- Develop and tune on Train, then use Validation for model/prompt selection.
- Keep the official Test split untouched until the final evaluation.
- Report per-category metrics alongside macro averages.
- These results measure agreement with CUAD annotations, not legal correctness or verified clause presence/absence.
