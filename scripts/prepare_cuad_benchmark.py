#!/usr/bin/env python3
"""Build contract-level, evidence-preserving benchmark records from CUAD splits."""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

CATEGORIES = {
    "Governing Law": "text",
    "Termination For Convenience": "binary",
    "Anti-Assignment": "binary",
    "Cap On Liability": "binary",
    "Audit Rights": "binary",
    "Insurance": "binary",
    "Renewal Term": "text",
    "Notice Period To Terminate Renewal": "text",
}

QUESTION_CATEGORY = re.compile(r'"([^"]+)"')


def category_from_question(question: str) -> str | None:
    match = QUESTION_CATEGORY.search(question)
    return match.group(1).strip() if match else None


def load_articles(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    articles = payload.get("data")
    if not isinstance(articles, list):
        raise ValueError(f"{path}: expected top-level data list")
    return articles


def collect_contract(article: dict[str, Any]) -> tuple[dict[str, list[dict[str, Any]]], Counter]:
    collected: dict[str, list[dict[str, Any]]] = {name: [] for name in CATEGORIES}
    diagnostics = Counter()

    for paragraph_index, paragraph in enumerate(article.get("paragraphs", [])):
        context = str(paragraph.get("context") or "")
        for qa in paragraph.get("qas", []):
            question = str(qa.get("question") or "")
            category = category_from_question(question)
            if category not in CATEGORIES:
                continue

            answers = qa.get("answers") or []
            diagnostics[f"{category}:qa_instances"] += 1
            if not answers:
                diagnostics[f"{category}:no_answer_qa"] += 1

            for answer in answers:
                text = str(answer.get("text") or "")
                start = answer.get("answer_start")
                valid = (
                    isinstance(start, int)
                    and start >= 0
                    and context[start:start + len(text)] == text
                )
                diagnostics[f"{category}:answer_spans"] += 1
                diagnostics[f"{category}:valid_offsets"] += int(valid)
                diagnostics[f"{category}:invalid_offsets"] += int(not valid)
                collected[category].append({
                    "text": text,
                    "answer_start": start,
                    "paragraph_index": paragraph_index,
                    "context": context,
                    "offset_valid": valid,
                })

    return collected, diagnostics


def build_records(articles: list[dict[str, Any]], split_name: str) -> tuple[list[dict[str, Any]], Counter]:
    records: list[dict[str, Any]] = []
    totals = Counter()
    seen_titles: set[str] = set()

    for article in articles:
        title = str(article.get("title") or "").strip()
        if not title:
            raise ValueError(f"{split_name}: article with empty title")
        if title in seen_titles:
            raise ValueError(f"{split_name}: duplicate contract title: {title}")
        seen_titles.add(title)

        annotations, diagnostics = collect_contract(article)
        totals.update(diagnostics)

        for category, answer_type in CATEGORIES.items():
            spans = annotations[category]
            qa_count = diagnostics[f"{category}:qa_instances"]
            if answer_type == "binary":
                # CUAD no-answer annotations are not independently verified
                # proof that the clause is absent from the complete contract.
                label = "present" if spans else ("no_answer_annotated" if qa_count else "unannotated")
            else:
                label = "value_found" if spans else ("no_value_annotated" if qa_count else "unannotated")

            records.append({
                "contract_id": title,
                "split": split_name,
                "category": category,
                "answer_type": answer_type,
                "label": label,
                "answers": spans,
                "qa_instances_in_contract": qa_count,
            })

    return records, totals


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--splits-dir", type=Path, default=Path("datasets/processed/splits"))
    parser.add_argument("--out", type=Path, default=Path("datasets/processed/benchmark"))
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {
        "categories": CATEGORIES,
        "record_granularity": "one record per contract and selected category",
        "evidence": "answer text, paragraph context, paragraph index, and source offset",
        "label_semantics": {
            "present": "one or more answer spans are annotated in CUAD",
            "no_answer_annotated": "QA exists but has no answer span; not proof of clause absence",
            "value_found": "one or more value answer spans are annotated in CUAD",
            "no_value_annotated": "QA exists but has no value answer span; not proof that the value is absent",
            "unannotated": "no matching QA instance was found",
        },
        "splits": {},
    }
    global_titles: dict[str, set[str]] = {}

    for split_name in ("train", "validation", "test"):
        source = args.splits_dir / f"{split_name}.json"
        if not source.is_file():
            raise FileNotFoundError(f"Missing split file: {source}")
        articles = load_articles(source)
        records, diagnostics = build_records(articles, split_name)
        titles = {record["contract_id"] for record in records}
        global_titles[split_name] = titles
        write_jsonl(args.out / f"{split_name}.jsonl", records)

        category_summary = {}
        for category in CATEGORIES:
            subset = [r for r in records if r["category"] == category]
            labels = Counter(r["label"] for r in subset)
            category_summary[category] = {
                "contracts": len(subset),
                "labels": dict(labels),
                "answer_spans": sum(len(r["answers"]) for r in subset),
            }

        summary["splits"][split_name] = {
            "contracts": len(articles),
            "records": len(records),
            "expected_records": len(articles) * len(CATEGORIES),
            "categories": category_summary,
            "diagnostics": dict(diagnostics),
        }

    overlaps = {
        "train_validation": len(global_titles["train"] & global_titles["validation"]),
        "train_test": len(global_titles["train"] & global_titles["test"]),
        "validation_test": len(global_titles["validation"] & global_titles["test"]),
    }
    if any(overlaps.values()):
        raise ValueError(f"Contract leakage detected: {overlaps}")
    summary["contract_overlap"] = overlaps

    summary_path = args.out / "summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("CUAD benchmark records prepared")
    for split_name, stats in summary["splits"].items():
        print(f"{split_name}: {stats['contracts']} contracts, {stats['records']} records")
    print("Categories per contract:", len(CATEGORIES))
    print("Expected records: 367*8 + 41*8 + 102*8 = 4,080")
    print("Contract overlap:", overlaps)
    print("Invalid answer offsets:", sum(
        stats["diagnostics"].get(f"{cat}:invalid_offsets", 0)
        for stats in summary["splits"].values()
        for cat in CATEGORIES
    ))
    print(f"Output: {args.out.resolve()}")


if __name__ == "__main__":
    main()
