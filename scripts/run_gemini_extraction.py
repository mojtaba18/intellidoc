#!/usr/bin/env python3
"""Run Gemini extraction on a bounded number of contracts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from intellidoc.pipeline import run_extraction_pipeline
from intellidoc.providers.gemini import DEFAULT_MODEL, GeminiPredictor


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
                raise TypeError(f"{path}:{line_number}: expected a JSON object")
            records.append(record)
    return records


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--max-contracts", type=int, default=1)
    args = parser.parse_args()
    if args.max_contracts < 1:
        parser.error("--max-contracts must be at least 1")

    all_chunks = read_jsonl(args.chunks)
    selected_contracts = list(dict.fromkeys(
        chunk.get("contract_id") for chunk in all_chunks
    ))[:args.max_contracts]
    selected = [
        chunk for chunk in all_chunks if chunk.get("contract_id") in selected_contracts
    ]
    if not selected:
        raise ValueError("No chunks found in the input file")

    predictor = GeminiPredictor(model=args.model)
    results = run_extraction_pipeline(selected, predictor)
    write_jsonl(args.out, results)

    print("Gemini contract extraction completed")
    print(f"Model: {args.model}")
    print(f"Contracts: {len(results)}")
    print(f"Chunks sent: {len(selected)}")
    print(f"Contracts requiring review: {sum(item['review_required'] for item in results)}")
    print(f"Output: {args.out.resolve()}")


if __name__ == "__main__":
    main()
