#!/usr/bin/env python3
"""Sample CUAD QA annotations to audit positive and no-answer labels."""
from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

CATEGORIES = [
    "Governing Law",
    "Termination For Convenience",
    "Anti-Assignment",
    "Cap On Liability",
    "Audit Rights",
    "Insurance",
    "Renewal Term",
    "Notice Period To Terminate Renewal",
]
QUESTION_CATEGORY = re.compile(r'"([^"]+)"')


def load_articles(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    data = payload.get("data")
    if not isinstance(data, list):
        raise ValueError(f"{path}: expected top-level data list")
    return data


def collect_examples(articles: list[dict[str, Any]]) -> dict[str, dict[str, list[dict[str, Any]]]]:
    examples: dict[str, dict[str, list[dict[str, Any]]]] = {
        category: {"positive": [], "no_answer": []} for category in CATEGORIES
    }
    for article in articles:
        title = str(article.get("title") or "<untitled>")
        by_category: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for paragraph_index, paragraph in enumerate(article.get("paragraphs", [])):
            context = str(paragraph.get("context") or "")
            for qa in paragraph.get("qas", []):
                question = str(qa.get("question") or "")
                match = QUESTION_CATEGORY.search(question)
                category = match.group(1).strip() if match else None
                if category not in examples:
                    continue
                answers = qa.get("answers") or []
                by_category[category].append({
                    "context": context,
                    "paragraph_index": paragraph_index,
                    "answers": answers,
                    "is_impossible": qa.get("is_impossible"),
                    "question": question,
                })

        for category, qas in by_category.items():
            answered = [qa for qa in qas if qa["answers"]]
            if answered:
                # Keep one representative positive QA per contract/category.
                examples[category]["positive"].append({
                    "contract": title,
                    "qa_count": len(qas),
                    "no_answer_qa_count": sum(not qa["answers"] for qa in qas),
                    "qa": answered[0],
                })
            elif qas:
                # No answer anywhere for this contract/category.
                examples[category]["no_answer"].append({
                    "contract": title,
                    "qa_count": len(qas),
                    "is_impossible_values": sorted({
                        str(qa["is_impossible"]) for qa in qas
                    }),
                    "qas": qas,
                })
    return examples


def excerpt_around(context: str, answer: dict[str, Any], limit: int) -> str:
    text = str(answer.get("text") or "")
    start = answer.get("answer_start")
    if isinstance(start, int) and start >= 0:
        left = max(0, start - limit // 2)
        right = min(len(context), start + len(text) + limit // 2)
        excerpt = context[left:right]
        if left:
            excerpt = "..." + excerpt
        if right < len(context):
            excerpt += "..."
        return excerpt
    return context[:limit] + ("..." if len(context) > limit else "")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("train", "validation"), default="train",
                        help="Use train by default; test is intentionally excluded from annotation inspection.")
    parser.add_argument("--splits-dir", type=Path, default=Path("datasets/processed/splits"))
    parser.add_argument("--per-label", type=int, default=2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--context-chars", type=int, default=700)
    parser.add_argument("--out", type=Path, default=Path("datasets/processed/benchmark/annotation_audit.txt"))
    args = parser.parse_args()
    if args.per_label < 1 or args.context_chars < 100:
        parser.error("--per-label must be >= 1 and --context-chars must be >= 100")

    articles = load_articles(args.splits_dir / f"{args.split}.json")
    examples = collect_examples(articles)
    rng = random.Random(args.seed)
    lines: list[str] = [
        f"CUAD annotation audit | split={args.split} | seed={args.seed}",
        f"Contracts in split: {len(articles)}",
        "IMPORTANT: no-answer annotation is not independently verified proof that a clause is absent.",
        "",
    ]

    for category in CATEGORIES:
        lines.append("=" * 88)
        lines.append(category)
        lines.append("=" * 88)
        for label, heading in (("positive", "ANSWERED / POSITIVE"),
                               ("no_answer", "NO ANSWER IN ANY QA")):
            pool = examples[category][label]
            lines.append(f"\n{heading}: {len(pool)} contracts")
            chosen = rng.sample(pool, min(args.per_label, len(pool))) if pool else []
            if not chosen:
                lines.append("  [no examples]")
                continue
            for index, item in enumerate(chosen, 1):
                lines.append(f"\n  Sample {index} | Contract: {item['contract']}")
                lines.append(f"  QA instances for category in contract: {item['qa_count']}")
                if label == "positive":
                    lines.append(f"  No-answer QA instances in same contract/category: {item['no_answer_qa_count']}")
                    qa = item["qa"]
                    lines.append(f"  is_impossible: {qa['is_impossible']}")
                    lines.append(f"  Paragraph index: {qa['paragraph_index']}")
                    for answer_index, answer in enumerate(qa["answers"][:3], 1):
                        lines.append(f"  Answer {answer_index}: {answer.get('text', '')!r}")
                        lines.append(f"  Context: {excerpt_around(qa['context'], answer, args.context_chars)}")
                else:
                    lines.append(f"  is_impossible values: {item['is_impossible_values']}")
                    # Show up to two no-answer contexts from the contract.
                    for qa_index, qa in enumerate(item["qas"][:2], 1):
                        lines.append(f"  No-answer QA {qa_index} | paragraph {qa['paragraph_index']} | is_impossible={qa['is_impossible']}")
                        context = qa["context"]
                        excerpt = context[:args.context_chars]
                        lines.append(f"  Context: {excerpt}{'...' if len(context) > len(excerpt) else ''}")
        lines.append("")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Annotation audit written to: {args.out.resolve()}")
    print(f"Split: {args.split} | contracts: {len(articles)}")
    for category in CATEGORIES:
        print(
            f"{category}: answered={len(examples[category]['positive'])}, "
            f"no_answer={len(examples[category]['no_answer'])}"
        )


if __name__ == "__main__":
    main()
