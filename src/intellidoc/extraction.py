"""Validation and contract-level aggregation for chunk extraction results.

This module is provider-agnostic: model adapters produce one structured prediction
per chunk, and this module validates evidence and combines predictions safely.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from intellidoc.categories import CATEGORY_TYPES

_ALLOWED_STATUSES = {"found", "not_found", "uncertain"}


def validate_chunk_prediction(
    chunk: dict[str, Any],
    prediction: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    """Validate one model response and convert evidence offsets to context offsets.

    Evidence offsets in model output are relative to the chunk text. Returned
    offsets are relative to the original paragraph context.
    """
    required_chunk_fields = {
        "chunk_id",
        "contract_id",
        "context_index",
        "start_char",
        "end_char",
        "text",
    }
    missing_chunk_fields = required_chunk_fields - chunk.keys()
    if missing_chunk_fields:
        raise ValueError(f"Chunk is missing fields: {sorted(missing_chunk_fields)}")

    if prediction.get("chunk_id") != chunk["chunk_id"]:
        raise ValueError("Prediction chunk_id does not match the input chunk")
    if prediction.get("contract_id") != chunk["contract_id"]:
        raise ValueError("Prediction contract_id does not match the input chunk")

    findings = prediction.get("findings")
    if not isinstance(findings, list):
        raise TypeError("Prediction 'findings' must be a list")

    by_category: dict[str, dict[str, Any]] = {}
    chunk_text = chunk["text"]
    if not isinstance(chunk_text, str):
        raise TypeError("Chunk text must be a string")

    for finding in findings:
        if not isinstance(finding, dict):
            raise TypeError("Each finding must be an object")
        category = finding.get("category")
        if category not in CATEGORY_TYPES:
            raise ValueError(f"Unknown extraction category: {category!r}")
        if category in by_category:
            raise ValueError(f"Duplicate finding for category: {category}")

        status = finding.get("status")
        if status not in _ALLOWED_STATUSES:
            raise ValueError(f"Invalid status for {category}: {status!r}")

        item: dict[str, Any] = {
            "category": category,
            "status": status,
            "value": None,
            "evidence": None,
        }

        if status == "found":
            value = finding.get("value")
            quote = finding.get("evidence_quote")
            start = finding.get("evidence_start_char")
            end = finding.get("evidence_end_char")

            if CATEGORY_TYPES[category] == "text":
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"{category} requires a non-empty text value")
            elif value != "present":
                raise ValueError(f"{category} is binary and requires value='present'")

            if not isinstance(quote, str) or not quote:
                raise ValueError(f"{category} requires an exact evidence_quote")
            if not isinstance(start, int) or not isinstance(end, int):
                raise TypeError(f"{category} evidence offsets must be integers")
            if start < 0 or end <= start or end > len(chunk_text):
                raise ValueError(f"{category} evidence offsets are out of chunk bounds")
            if chunk_text[start:end] != quote:
                raise ValueError(f"{category} evidence quote does not match its offsets")

            item["value"] = value.strip() if isinstance(value, str) else value
            item["evidence"] = {
                "quote": quote,
                "context_index": chunk["context_index"],
                "start_char": chunk["start_char"] + start,
                "end_char": chunk["start_char"] + end,
                "chunk_id": chunk["chunk_id"],
            }

        elif status == "not_found":
            if any(
                finding.get(key) is not None
                for key in ("value", "evidence_quote", "evidence_start_char", "evidence_end_char")
            ):
                raise ValueError(f"{category} not_found result must not contain a value or evidence")

        by_category[category] = item

    missing_categories = set(CATEGORY_TYPES) - by_category.keys()
    if missing_categories:
        raise ValueError(f"Prediction is missing categories: {sorted(missing_categories)}")

    return by_category


def aggregate_contract_predictions(
    chunks: list[dict[str, Any]],
    predictions: list[dict[str, Any]],
) -> dict[str, Any]:
    """Combine all chunk predictions without treating partial scans as absence."""
    if not chunks:
        raise ValueError("Cannot aggregate a contract with no text chunks")

    contract_ids = {chunk.get("contract_id") for chunk in chunks}
    if len(contract_ids) != 1 or None in contract_ids:
        raise ValueError("All chunks must belong to exactly one contract")
    contract_id = next(iter(contract_ids))

    chunk_by_id = {chunk.get("chunk_id"): chunk for chunk in chunks}
    if None in chunk_by_id or len(chunk_by_id) != len(chunks):
        raise ValueError("Chunk IDs must be present and unique")

    prediction_by_id: dict[str, dict[str, Any]] = {}
    for prediction in predictions:
        chunk_id = prediction.get("chunk_id")
        if chunk_id not in chunk_by_id:
            raise ValueError(f"Prediction references an unknown chunk: {chunk_id!r}")
        if chunk_id in prediction_by_id:
            raise ValueError(f"Duplicate prediction for chunk: {chunk_id}")
        prediction_by_id[chunk_id] = prediction

    validated: dict[str, dict[str, dict[str, Any]]] = {}
    for chunk_id, chunk in chunk_by_id.items():
        prediction = prediction_by_id.get(chunk_id)
        if prediction is not None:
            validated[chunk_id] = validate_chunk_prediction(chunk, prediction)

    results: dict[str, Any] = {}
    for category, category_type in CATEGORY_TYPES.items():
        observed = [
            validated[chunk_id][category]
            for chunk_id in chunk_by_id
            if chunk_id in validated
        ]
        missing_prediction = len(validated) != len(chunk_by_id)
        statuses = {item["status"] for item in observed}
        found_items = [item for item in observed if item["status"] == "found"]

        evidence_by_key: dict[tuple[Any, ...], dict[str, Any]] = {}
        for item in found_items:
            evidence = item["evidence"]
            key = (
                evidence["context_index"],
                evidence["start_char"],
                evidence["end_char"],
                evidence["quote"],
            )
            evidence_by_key[key] = evidence
        evidence = list(evidence_by_key.values())

        distinct_values: dict[str, Any] = {}
        for item in found_items:
            value = item["value"]
            normalized = str(value).strip().casefold()
            distinct_values.setdefault(normalized, value)

        if missing_prediction or "uncertain" in statuses:
            status = "uncertain"
            value = None
        elif len(distinct_values) > 1:
            status = "uncertain"
            value = None
        elif found_items:
            status = "found"
            value = next(iter(distinct_values.values()))
        else:
            status = "not_found"
            value = None

        result: dict[str, Any] = {
            "status": status,
            "value": value,
            "evidence": evidence,
        }
        if status == "not_found":
            result["note"] = (
                "No supporting span was returned by the scan; this is not verified "
                "legal absence."
            )
        elif status == "uncertain":
            result["note"] = "Incomplete, ambiguous, or conflicting extraction; human review required."
            if len(distinct_values) > 1:
                result["candidate_values"] = list(distinct_values.values())
        results[category] = result

    return {
        "contract_id": contract_id,
        "schema_version": "1.0",
        "categories": results,
        "review_required": any(
            result["status"] == "uncertain" for result in results.values()
        ),
    }
