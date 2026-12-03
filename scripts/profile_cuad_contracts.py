#!/usr/bin/env python3
"""Profile CUAD contract text size and paragraph structure before model inference."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import median
from typing import Any


def percentile(values: list[int], fraction: float) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    index = round((len(ordered) - 1) * fraction)
    return ordered[index]


def load_articles(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    articles = payload.get("data")
    if not isinstance(articles, list):
        raise ValueError(f"{path}: expected top-level data list")
    return articles


def profile_split(path: Path) -> dict[str, Any]:
    articles = load_articles(path)
    paragraph_counts: list[int] = []
    char_counts: list[int] = []
    context_counts: list[int] = []
    duplicate_context_contracts = 0
    empty_context_contracts = 0
    total_contexts = 0
    total_duplicate_contexts = 0

    for article in articles:
        contexts = [
            str(paragraph.get("context") or "").strip()
            for paragraph in article.get("paragraphs", [])
        ]
        nonempty = [context for context in contexts if context]
        unique = set(nonempty)
        duplicates = len(nonempty) - len(unique)

        paragraph_counts.append(len(article.get("paragraphs", [])))
        context_counts.append(len(nonempty))
        char_counts.append(sum(len(context) for context in nonempty))
        total_contexts += len(nonempty)
        total_duplicate_contexts += duplicates
        if duplicates:
            duplicate_context_contracts += 1
        if not nonempty:
            empty_context_contracts += 1

    return {
        "contracts": len(articles),
        "total_nonempty_contexts": total_contexts,
        "duplicate_contexts": total_duplicate_contexts,
        "contracts_with_duplicate_contexts": duplicate_context_contracts,
        "contracts_without_text": empty_context_contracts,
        "paragraphs_per_contract": {
            "median": median(paragraph_counts) if paragraph_counts else 0,
            "p90": percentile(paragraph_counts, 0.90),
            "max": max(paragraph_counts, default=0),
        },
        "characters_per_contract": {
            "median": int(median(char_counts)) if char_counts else 0,
            "p90": percentile(char_counts, 0.90),
            "max": max(char_counts, default=0),
        },
        "nonempty_contexts_per_contract": {
            "median": median(context_counts) if context_counts else 0,
            "p90": percentile(context_counts, 0.90),
            "max": max(context_counts, default=0),
        },
        "estimated_tokens_char_div_4": {
            "median": int(median(char_counts) / 4) if char_counts else 0,
            "p90": round(percentile(char_counts, 0.90) / 4),
            "max": round(max(char_counts, default=0) / 4),
            "note": "Rough planning estimate only; actual tokenization varies by model and text.",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--splits-dir", type=Path, default=Path("datasets/processed/splits"))
    parser.add_argument(
        "--splits",
        nargs="+",
        choices=("train", "validation", "test"),
        default=("train", "validation"),
        help="Defaults to train and validation; test is excluded from exploratory profiling.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("datasets/processed/benchmark/contract_text_profile.json"),
    )
    args = parser.parse_args()

    result: dict[str, Any] = {
        "purpose": "Estimate contract text size and structure before selecting model chunking.",
        "text_source": "paragraph.context only; QA questions and answer annotations are excluded.",
        "splits": {},
    }
    for split_name in args.splits:
        path = args.splits_dir / f"{split_name}.json"
        if not path.is_file():
            raise FileNotFoundError(f"Missing split file: {path}")
        result["splits"][split_name] = profile_split(path)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print("CUAD contract text profile")
    for split_name, stats in result["splits"].items():
        chars = stats["characters_per_contract"]
        tokens = stats["estimated_tokens_char_div_4"]
        print(
            f"{split_name}: contracts={stats['contracts']}, "
            f"contexts={stats['total_nonempty_contexts']}, "
            f"median_chars={chars['median']}, p90_chars={chars['p90']}, "
            f"max_chars={chars['max']}, p90_est_tokens={tokens['p90']}, "
            f"duplicate_contexts={stats['duplicate_contexts']}"
        )
    print(f"Profile saved to: {args.out.resolve()}")


if __name__ == "__main__":
    main()
