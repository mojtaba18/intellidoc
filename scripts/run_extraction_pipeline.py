#!/usr/bin/env python3
"""Validate chunk predictions and aggregate them into contract-level results."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from intellidoc.pipeline import run_extraction_pipeline


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    records = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON") from exc
            if not isinstance(record, dict):
                raise TypeError(f"{path}:{line_number}: each JSONL record must be an object")
            records.append(record)
    return records


class ReplayPredictor:
    """Offline adapter that replays saved provider responses by chunk_id."""

    def __init__(self, predictions: list[dict[str, Any]]) -> None:
        self._predictions: dict[str, dict[str, Any]] = {}
        for prediction in predictions:
            chunk_id = prediction.get("chunk_id")
            if not isinstance(chunk_id, str) or not chunk_id:
                raise ValueError("Every prediction must have a non-empty chunk_id")
            if chunk_id in self._predictions:
                raise ValueError(f"Duplicate prediction for chunk_id: {chunk_id}")
            self._predictions[chunk_id] = prediction
        self._used: set[str] = set()

    def __call__(self, chunk: dict[str, Any]) -> dict[str, Any] | None:
        chunk_id = chunk["chunk_id"]
        prediction = self._predictions.get(chunk_id)
        if prediction is not None:
            self._used.add(chunk_id)
        return prediction

    def unused_prediction_ids(self) -> set[str]:
        return self._predictions.keys() - self._used


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    chunks = read_jsonl(args.chunks)
    predictions = read_jsonl(args.predictions)
    replay = ReplayPredictor(predictions)
    results = run_extraction_pipeline(chunks, replay)

    unused = replay.unused_prediction_ids()
    if unused:
        raise ValueError(
            f"Prediction file contains {len(unused)} chunk IDs not present in the input"
        )

    write_jsonl(args.out, results)
    print("Contract extraction pipeline completed")
    print(f"Input chunks: {len(chunks)}")
    print(f"Prediction records: {len(predictions)}")
    print(f"Contracts: {len(results)}")
    print(f"Contracts requiring review: {sum(item['review_required'] for item in results)}")
    print(f"Output: {args.out.resolve()}")


if __name__ == "__main__":
    main()
