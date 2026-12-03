"""Inspect CUAD v1 JSON or master clauses CSV without printing contract text.

For SQuAD-style JSON, counts are aggregated by QA question/category and by
distinct contract title. A positive contract has at least one annotated answer
for that category anywhere in that contract. Keep source data outside Git.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any


def inspect_squad_json(path: Path) -> None:
    payload: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    data = payload.get("data")
    if not isinstance(data, list):
        raise ValueError("Expected a SQuAD-style JSON object with a top-level 'data' list.")

    qa_instances: Counter[str] = Counter()
    positive_contracts: Counter[str] = Counter()
    answer_spans: Counter[str] = Counter()
    answer_chars: Counter[str] = Counter()
    answer_lengths: Counter[str] = Counter()

    for article in data:
        title = str(article.get("title") or "UNKNOWN_CONTRACT")
        contract_has_answer: set[str] = set()
        for paragraph in article.get("paragraphs", []):
            for qa in paragraph.get("qas", []):
                label = str(qa.get("question") or "UNKNOWN_CATEGORY")
                qa_instances[label] += 1
                answers = qa.get("answers") or []
                if answers:
                    contract_has_answer.add(label)
                    answer_spans[label] += len(answers)
                    for answer in answers:
                        answer_text = str(answer.get("text") or "")
                        answer_chars[label] += len(answer_text)
                        answer_lengths[label] += 1
        for label in contract_has_answer:
            positive_contracts[label] += 1

    print("Format: SQuAD-style JSON")
    print(f"Contracts/articles: {len(data)}")
    print(f"Distinct category questions: {len(qa_instances)}")
    print()
    print("Category | QA instances | Positive contracts | Answer spans | Mean answer chars")
    for label in sorted(qa_instances):
        spans = answer_spans[label]
        mean_chars = answer_chars[label] / spans if spans else 0
        print(
            f"{label} | {qa_instances[label]} | {positive_contracts[label]} | "
            f"{spans} | {mean_chars:.1f}"
        )


def inspect_csv(path: Path) -> None:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if not header:
            raise ValueError("CSV is empty.")
        row_count = sum(1 for _ in reader)

    print("Format: CSV")
    print(f"Data rows: {row_count}")
    print(f"Columns: {len(header)}")
    print("Column names:")
    for index, name in enumerate(header, start=1):
        print(f"{index:02d}. {name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Path to CUAD JSON or master clauses CSV")
    args = parser.parse_args()

    if not args.path.is_file():
        parser.error(f"File not found: {args.path}")
    suffix = args.path.suffix.lower()
    if suffix == ".json":
        inspect_squad_json(args.path)
    elif suffix == ".csv":
        inspect_csv(args.path)
    else:
        parser.error("Supported input formats are .json and .csv")


if __name__ == "__main__":
    main()
