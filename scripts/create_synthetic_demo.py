#!/usr/bin/env python3
"""Create a tiny, annotation-free dataset for an offline pipeline smoke test."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

# isort: split
from intellidoc.categories import CATEGORY_TYPES


CONTRACT_ID = "synthetic-sme-agreement-001"


def make_chunk(chunk_id: str, context_index: int, text: str) -> dict[str, Any]:
    return {
        "chunk_id": chunk_id,
        "contract_id": CONTRACT_ID,
        "context_index": context_index,
        "start_char": 0,
        "end_char": len(text),
        "text": text,
    }


def make_prediction(
    chunk: dict[str, Any],
    found: dict[str, tuple[str, str]] | None = None,
) -> dict[str, Any]:
    found = found or {}
    findings = []
    for category in CATEGORY_TYPES:
        if category not in found:
            findings.append(
                {
                    "category": category,
                    "status": "not_found",
                    "value": None,
                    "evidence_quote": None,
                    "evidence_start_char": None,
                    "evidence_end_char": None,
                }
            )
            continue

        value, quote = found[category]
        start = chunk["text"].index(quote)
        findings.append(
            {
                "category": category,
                "status": "found",
                "value": value,
                "evidence_quote": quote,
                "evidence_start_char": start,
                "evidence_end_char": start + len(quote),
            }
        )

    return {
        "contract_id": chunk["contract_id"],
        "chunk_id": chunk["chunk_id"],
        "findings": findings,
    }


def build_demo_records() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    law_text = (
        "GENERAL TERMS. This Agreement is governed by the laws of New York. "
        "The parties will cooperate in good faith."
    )
    termination_text = (
        "TERMINATION. Either party may terminate this Agreement for convenience "
        "by giving the other party thirty days' written notice."
    )
    chunks = [
        make_chunk("synthetic-001-chunk-001", 0, law_text),
        make_chunk("synthetic-001-chunk-002", 1, termination_text),
    ]
    predictions = [
        make_prediction(
            chunks[0],
            {
                "governing_law": (
                    "New York",
                    "This Agreement is governed by the laws of New York.",
                )
            },
        ),
        make_prediction(
            chunks[1],
            {
                "termination_for_convenience": (
                    "present",
                    "Either party may terminate this Agreement for convenience",
                )
            },
        ),
    ]
    return chunks, predictions


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("datasets/processed/demo"),
        help="Directory for generated synthetic JSONL files",
    )
    args = parser.parse_args()

    chunks, predictions = build_demo_records()
    write_jsonl(args.out_dir / "synthetic_chunks.jsonl", chunks)
    write_jsonl(args.out_dir / "synthetic_predictions.jsonl", predictions)

    print("Synthetic pipeline demo files created")
    print(f"Chunks: {len(chunks)}")
    print(f"Prediction records: {len(predictions)}")
    print(f"Output directory: {args.out_dir.resolve()}")


if __name__ == "__main__":
    main()
