"""Inspect a locally downloaded CUAD v1 JSON or master clauses CSV.

This utility reports dataset structure only. It does not upload data or print
contract text/answer contents. Keep source datasets outside the Git repository.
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

    category_questions: Counter[str] = Counter()
    answerable: Counter[str] = Counter()
    answer_spans: Counter[str] = Counter()
    total_questions = 0

    for article in data:
        for paragraph in article.get("paragraphs", []):
            for qa in paragraph.get("qas", []):
                question = str(qa.get("question") or "UNKNOWN")
                category_questions[question] += 1
                total_questions += 1
                answers = qa.get("answers") or []
                if answers:
                    answerable[question] += 1
                    answer_spans[question] += len(answers)

    print("Format: SQuAD-style JSON")
    print(f"Contracts/articles: {len(data)}")
    print(f"Questions/annotations: {total_questions}")
    print(f"Distinct question labels: {len(category_questions)}")
    print("\nCategory coverage (label | QA instances | answerable instances | answer spans):")
    for label in sorted(category_questions):
        print(
            f"{label} | {category_questions[label]} | "
            f"{answerable[label]} | {answer_spans[label]}"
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
