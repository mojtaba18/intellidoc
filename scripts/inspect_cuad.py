"""Inspect CUAD v1 JSON or master clauses CSV without printing contract text.

CSV mode reports contract-level answer coverage for every category. JSON mode
reports contract-level answer coverage and span statistics. Raw CUAD files must
stay outside Git; this script emits aggregate counts only.
"""
from __future__ import annotations

import argparse
import ast
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any


def nonempty(value: str | None) -> bool:
    return value is not None and value.strip() not in {"", "[]", "None", "nan"}


def parse_list_count(value: str) -> int:
    """Count list-like clause contexts without evaluating arbitrary code."""
    try:
        parsed = ast.literal_eval(value)
    except (ValueError, SyntaxError):
        return 1 if nonempty(value) else 0
    if isinstance(parsed, list):
        return len([item for item in parsed if nonempty(str(item))])
    return 1 if nonempty(str(parsed)) else 0


def inspect_csv(path: Path) -> None:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("CSV is empty or has no header.")
        rows = list(reader)

    answer_columns = [name for name in reader.fieldnames if name.endswith("-Answer")]
    if not answer_columns:
        raise ValueError("No '*-Answer' columns found; expected the CUAD master clauses CSV.")

    print("Format: CUAD master clauses CSV")
    print(f"Contracts: {len(rows)}")
    print(f"Columns: {len(reader.fieldnames)}")
    print()
    print("Category | Answered contracts | Positive/usable contracts | Clause-context items")
    for answer_col in answer_columns:
        category = answer_col.removesuffix("-Answer").strip()
        context_col = next(
            (name for name in reader.fieldnames if name.strip().casefold() == category.casefold()),
            None,
        )
        answered = 0
        positives = 0
        context_items = 0
        for row in rows:
            answer = (row.get(answer_col) or "").strip()
            if nonempty(answer):
                answered += 1
                normalized = answer.strip().casefold()
                # Binary CUAD labels use Yes/No; entity/date/value fields are
                # treated as present when a normalized answer is supplied.
                if normalized == "yes" or normalized not in {"no", "false"}:
                    positives += 1
            if context_col:
                context_items += parse_list_count(row.get(context_col) or "")
        print(f"{category} | {answered} | {positives} | {context_items}")


def inspect_squad_json(path: Path) -> None:
    payload: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    data = payload.get("data")
    if not isinstance(data, list):
        raise ValueError("Expected a SQuAD-style JSON object with a top-level 'data' list.")

    qa_instances: Counter[str] = Counter()
    positive_contracts: Counter[str] = Counter()
    answer_spans: Counter[str] = Counter()
    answer_chars: Counter[str] = Counter()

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
                    answer_chars[label] += sum(len(str(a.get("text") or "")) for a in answers)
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
