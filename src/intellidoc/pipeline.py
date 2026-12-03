"""Provider-agnostic orchestration for chunk-level contract extraction."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from typing import Any

from intellidoc.extraction import aggregate_contract_predictions

Predictor = Callable[[dict[str, Any]], dict[str, Any] | None]


def run_extraction_pipeline(
    chunks: list[dict[str, Any]],
    predictor: Predictor,
) -> list[dict[str, Any]]:
    """Predict each chunk and aggregate validated results by contract.

    A predictor may return None when a chunk could not be processed. The
    aggregator then marks affected categories uncertain rather than treating
    the missing response as evidence of absence.
    """
    if not chunks:
        raise ValueError("No chunks were provided")

    chunks_by_contract: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen_chunk_ids: set[str] = set()

    for chunk in chunks:
        chunk_id = chunk.get("chunk_id")
        contract_id = chunk.get("contract_id")
        if not isinstance(chunk_id, str) or not chunk_id:
            raise ValueError("Every chunk must have a non-empty chunk_id")
        if chunk_id in seen_chunk_ids:
            raise ValueError(f"Duplicate chunk_id: {chunk_id}")
        if not isinstance(contract_id, str) or not contract_id:
            raise ValueError(f"Chunk {chunk_id} has no valid contract_id")
        seen_chunk_ids.add(chunk_id)
        chunks_by_contract[contract_id].append(chunk)

    predictions_by_contract: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for chunk in chunks:
        prediction = predictor(chunk)
        if prediction is None:
            continue
        if not isinstance(prediction, dict):
            raise TypeError(f"Predictor returned a non-object for chunk {chunk['chunk_id']}")
        prediction_contract_id = prediction.get("contract_id")
        if prediction_contract_id not in chunks_by_contract:
            raise ValueError(
                f"Prediction references an unknown contract: {prediction_contract_id!r}"
            )
        predictions_by_contract[prediction_contract_id].append(prediction)

    results = []
    for contract_id, contract_chunks in chunks_by_contract.items():
        results.append(
            aggregate_contract_predictions(
                contract_chunks,
                predictions_by_contract.get(contract_id, []),
            )
        )

    return results
