#!/usr/bin/env python3
"""Build local, annotation-free CUAD text chunks for baseline inference."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from statistics import median
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from intellidoc.chunking import chunk_text  # noqa: E402


def load_articles(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    articles = payload.get("data")
    if not isinstance(articles, list):
        raise ValueError(f"{path}: expected top-level data list")
    return articles


def stable_chunk_id(contract_id: str, context_index: int, start: int, end: int) -> str:
    raw = f"{contract_id}|{context_index}|{start}|{end}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:20]


def build_split(
    source: Path,
    split_name: str,
    output: Path,
    max_chars: int,
    overlap_chars: int,
) -> dict[str, Any]:
    articles = load_articles(source)
    output.parent.mkdir(parents=True, exist_ok=True)
    counts: list[int] = []
    total_contexts = 0
    total_chunks = 0
    total_chars = 0
    empty_contracts = 0

    with output.open("w", encoding="utf-8") as handle:
        for article in articles:
            contract_id = str(article.get("title") or "").strip()
            if not contract_id:
                raise ValueError(f"{source}: found a contract with an empty title")

            contract_chunk_count = 0
            nonempty_contexts = 0
            for context_index, paragraph in enumerate(article.get("paragraphs", [])):
                context = str(paragraph.get("context") or "")
                if not context.strip():
                    continue
                nonempty_contexts += 1
                total_contexts += 1
                total_chars += len(context)

                for chunk in chunk_text(
                    context,
                    max_chars=max_chars,
                    overlap_chars=overlap_chars,
                ):
                    record = {
                        "chunk_id": stable_chunk_id(
                            contract_id, context_index, chunk.start_char, chunk.end_char
                        ),
                        "contract_id": contract_id,
                        "split": split_name,
                        "context_index": context_index,
                        "chunk_index": chunk.index,
                        "start_char": chunk.start_char,
                        "end_char": chunk.end_char,
                        "char_count": len(chunk.text),
                        "estimated_tokens_char_div_4": round(len(chunk.text) / 4),
                        "text": chunk.text,
                    }
                    handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                    contract_chunk_count += 1
                    total_chunks += 1

            if nonempty_contexts == 0:
                empty_contracts += 1
            counts.append(contract_chunk_count)

    return {
        "contracts": len(articles),
        "contracts_without_text": empty_contracts,
        "nonempty_contexts": total_contexts,
        "chunks": total_chunks,
        "chunks_per_contract": {
            "median": median(counts) if counts else 0,
            "max": max(counts, default=0),
        },
        "source_characters": total_chars,
        "max_chars_per_chunk": max_chars,
        "overlap_chars": overlap_chars,
        "output": str(output),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--splits-dir", type=Path, default=Path("datasets/processed/splits"))
    parser.add_argument(
        "--splits",
        nargs="+",
        choices=("train", "validation"),
        default=("train", "validation"),
        help="Test is intentionally excluded from exploratory baseline preparation.",
    )
    parser.add_argument("--out", type=Path, default=Path("datasets/processed/chunks"))
    parser.add_argument("--max-chars", type=int, default=12_000)
    parser.add_argument("--overlap-chars", type=int, default=1_200)
    args = parser.parse_args()

    if args.max_chars < 1 or args.overlap_chars < 0 or args.overlap_chars >= args.max_chars:
        parser.error("Require max-chars >= 1 and 0 <= overlap-chars < max-chars")

    summary: dict[str, Any] = {
        "purpose": "Annotation-free contract chunks for model baseline inference.",
        "input_fields_used": ["article.title", "paragraphs[].context"],
        "qa_questions_and_answers_used": False,
        "offset_policy": "start_char/end_char refer to the original context string; text is not normalized.",
        "chunking": {
            "max_chars": args.max_chars,
            "overlap_chars": args.overlap_chars,
            "newline_preference": "Use a newline in the final 30% of the target window when available; otherwise hard split.",
        },
        "splits": {},
    }

    for split_name in args.splits:
        source = args.splits_dir / f"{split_name}.json"
        if not source.is_file():
            raise FileNotFoundError(f"Missing split file: {source}")
        output = args.out / f"{split_name}_chunks.jsonl"
        summary["splits"][split_name] = build_split(
            source, split_name, output, args.max_chars, args.overlap_chars
        )

    args.out.mkdir(parents=True, exist_ok=True)
    summary_path = args.out / "summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("CUAD contract chunks built")
    for split_name, stats in summary["splits"].items():
        print(
            f"{split_name}: contracts={stats['contracts']}, chunks={stats['chunks']}, "
            f"median_chunks_per_contract={stats['chunks_per_contract']['median']}, "
            f"max_chunks_per_contract={stats['chunks_per_contract']['max']}, "
            f"contracts_without_text={stats['contracts_without_text']}"
        )
    print("QA annotations included: no")
    print(f"Summary: {summary_path.resolve()}")


if __name__ == "__main__":
    main()
