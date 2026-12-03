#!/usr/bin/env python3
"""Evaluate contract-level extraction outputs against CUAD annotations.

CUAD no-answer and unannotated records are treated as unknown, never as verified
negative labels. Metrics therefore emphasize recall on annotated positives.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


POSITIVE_LABELS = {"binary": "present", "text": "value_found"}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON") from exc
            if not isinstance(record, dict):
                raise TypeError(f"{path}:{line_number}: expected a JSON object")
            records.append(record)
    return records


def normalize_tokens(value: str) -> list[str]:
    return re.findall(r"\w+", value.casefold())


def token_f1(predicted: str, reference: str) -> float:
    predicted_tokens = normalize_tokens(predicted)
    reference_tokens = normalize_tokens(reference)
    if not predicted_tokens or not reference_tokens:
        return float(predicted_tokens == reference_tokens)
    overlap = sum((Counter(predicted_tokens) & Counter(reference_tokens)).values())
    precision = overlap / len(predicted_tokens)
    recall = overlap / len(reference_tokens)
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def evaluate(
    predictions: list[dict[str, Any]],
    benchmark: list[dict[str, Any]],
    split: str,
) -> dict[str, Any]:
    prediction_by_contract: dict[str, dict[str, Any]] = {}
    for prediction in predictions:
        contract_id = prediction.get("contract_id")
        if not isinstance(contract_id, str) or not contract_id:
            raise ValueError("Every prediction must have a non-empty contract_id")
        if contract_id in prediction_by_contract:
            raise ValueError(f"Duplicate contract prediction: {contract_id}")
        prediction_by_contract[contract_id] = prediction

    benchmark_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    categories: dict[str, str] = {}
    for record in benchmark:
        if record.get("split") != split:
            raise ValueError(f"Benchmark record has split {record.get('split')!r}, expected {split!r}")
        contract_id = record.get("contract_id")
        category = record.get("category")
        answer_type = record.get("answer_type")
        if not isinstance(contract_id, str) or not isinstance(category, str):
            raise ValueError("Benchmark records require contract_id and category")
        if answer_type not in POSITIVE_LABELS:
            raise ValueError(f"Unsupported answer_type: {answer_type!r}")
        key = (contract_id, category)
        if key in benchmark_by_key:
            raise ValueError(f"Duplicate benchmark record: {key}")
        benchmark_by_key[key] = record
        previous_type = categories.setdefault(category, answer_type)
        if previous_type != answer_type:
            raise ValueError(f"Inconsistent answer_type for category {category}")

    stats: dict[str, dict[str, Any]] = {}
    for category, answer_type in sorted(categories.items()):
        positive_label = POSITIVE_LABELS[answer_type]
        positives = [
            record for record in benchmark
            if record["category"] == category and record["label"] == positive_label
        ]
        detected = 0
        exact_matches = 0
        token_scores: list[float] = []
        unverified_findings = 0
        uncertain_positives = 0

        for record in positives:
            contract_prediction = prediction_by_contract.get(record["contract_id"], {})
            field = contract_prediction.get("categories", {}).get(category, {})
            status = field.get("status")
            if status == "found":
                detected += 1
                if answer_type == "text":
                    value = field.get("value")
                    value = value if isinstance(value, str) else ""
                    references = [answer.get("text", "") for answer in record.get("answers", [])]
                    normalized_value = " ".join(normalize_tokens(value))
                    normalized_refs = {" ".join(normalize_tokens(item)) for item in references}
                    if normalized_value and normalized_value in normalized_refs:
                        exact_matches += 1
                    token_scores.append(max(
                        (token_f1(value, reference) for reference in references),
                        default=0.0,
                    ))
            elif status == "uncertain":
                uncertain_positives += 1

        unknown_records = [
            record for record in benchmark
            if record["category"] == category and record["label"] not in {positive_label}
        ]
        for record in unknown_records:
            contract_prediction = prediction_by_contract.get(record["contract_id"], {})
            field = contract_prediction.get("categories", {}).get(category, {})
            if field.get("status") == "found":
                unverified_findings += 1

        positive_count = len(positives)
        category_result: dict[str, Any] = {
            "answer_type": answer_type,
            "annotated_positive_contracts": positive_count,
            "detected_annotated_positives": detected,
            "annotated_positive_recall": detected / positive_count if positive_count else None,
            "uncertain_annotated_positives": uncertain_positives,
            "predictions_on_no_answer_or_unannotated": unverified_findings,
            "negative_metrics": None,
            "note": "CUAD no-answer and unannotated labels are unknown, not verified negatives.",
        }
        if answer_type == "text":
            category_result["exact_match_accuracy_on_annotated_positives"] = (
                exact_matches / positive_count if positive_count else None
            )
            category_result["mean_best_token_f1_on_annotated_positives"] = (
                sum(token_scores) / positive_count if positive_count else None
            )
        stats[category] = category_result

    recalls = [
        item["annotated_positive_recall"]
        for item in stats.values()
        if item["annotated_positive_recall"] is not None
    ]
    text_exact = [
        item["exact_match_accuracy_on_annotated_positives"]
        for item in stats.values()
        if "exact_match_accuracy_on_annotated_positives" in item
        and item["exact_match_accuracy_on_annotated_positives"] is not None
    ]
    text_f1 = [
        item["mean_best_token_f1_on_annotated_positives"]
        for item in stats.values()
        if "mean_best_token_f1_on_annotated_positives" in item
        and item["mean_best_token_f1_on_annotated_positives"] is not None
    ]
    return {
        "schema_version": "1.0",
        "split": split,
        "prediction_contracts": len(prediction_by_contract),
        "benchmark_contract_category_records": len(benchmark_by_key),
        "metrics": {
            "macro_annotated_positive_recall": sum(recalls) / len(recalls) if recalls else None,
            "macro_text_exact_match_accuracy": sum(text_exact) / len(text_exact) if text_exact else None,
            "macro_text_token_f1": sum(text_f1) / len(text_f1) if text_f1 else None,
        },
        "categories": stats,
        "interpretation": (
            "These are CUAD annotation-agreement metrics, not verified legal presence/absence "
            "or legal correctness. Predictions on no-answer/unannotated records are reported "
            "separately and are not counted as false positives."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--split", choices=("train", "validation", "test"), default="validation")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    result = evaluate(
        read_jsonl(args.predictions),
        read_jsonl(args.benchmark),
        args.split,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print("CUAD annotation evaluation completed")
    print(f"Split: {args.split}")
    print(f"Prediction contracts: {result['prediction_contracts']}")
    print(f"Benchmark records: {result['benchmark_contract_category_records']}")
    print("Macro annotated-positive recall:", result["metrics"]["macro_annotated_positive_recall"])
    print("Macro text exact match:", result["metrics"]["macro_text_exact_match_accuracy"])
    print("Macro text token F1:", result["metrics"]["macro_text_token_f1"])
    print(f"Output: {args.out.resolve()}")


if __name__ == "__main__":
    main()
