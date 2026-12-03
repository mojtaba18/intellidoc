"""Inspect CUAD v1 JSON or master clauses CSV without printing contract text.

CSV mode reports contract-level answer coverage, binary label counts, and
clause-context span counts for every answer category. JSON mode reports
contract-level answer coverage and answer-span statistics. Raw CUAD files
must stay outside Git; this script emits aggregate counts only.
"""
from __future__ import annotations

import argparse
import ast
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any


EMPTY_VALUES = {"", "[]", "none", "nan", "null"}
YES_VALUES = {"yes", "true"}
NO_VALUES = {"no", "false"}


def nonempty(value: str | None) -> bool:
    return value is not None and value.strip().casefold() not in EMPTY_VALUES


def parse_list_count(value: str) -> int:
    """Count list-like clause contexts without evaluating arbitrary code."""
    if not nonempty(value):
        return 0
    try:
        parsed = ast.literal_eval(value)
    except (ValueError, SyntaxError):
        return 1
    if isinstance(parsed, list):
        return sum(1 for item in parsed if nonempty(str(item)))
    return 1


def inspect_csv(path: Path) -> None:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("CSV is empty or has no header.")
        rows = list(reader)
        fieldnames = reader.fieldnames

    answer_columns = [name for name in fieldnames if name.casefold().endswith(("-answer", "- answer"))]
    if not answer_columns:
        raise ValueError("No '*-Answer' columns found; expected the CUAD master clauses CSV.")

    print("Format: CUAD master clauses CSV")
    print(f"Contracts: {len(rows)}")
    print(f"Columns: {len(fieldnames)}")
    print(f"Answer categories in this file: {len(answer_columns)}")
    print()
    print(
        "Category | Answer type | Answered contracts | Positive/present contracts | "
        "Negative contracts | Other labels | Clause-context items"
    )

    for answer_col in answer_columns:
        category = answer_col.rsplit("-", 1)[0].strip()
        context_col = next(
            (name for name in fieldnames if name.strip().casefold() == category.casefold()),
            None,
        )
        values = [(row.get(answer_col) or "").strip() for row in rows]
        present_values = [value.casefold() for value in values if nonempty(value)]
        is_binary = bool(present_values) and all(
            value in YES_VALUES | NO_VALUES for value in present_values
        )

        answered = sum(1 for value in values if nonempty(value))
        if is_binary:
            positive = sum(1 for value in values if value.casefold() in YES_VALUES)
            negative = sum(1 for value in values if value.casefold() in NO_VALUES)
            other = 0
            answer_type = "Yes/No"
        else:
            positive = answered
            negative = 0
            other = 0
            answer_type = "Text/value"

        spans = (
            sum(parse_list_count(row.get(context_col) or "") for row in rows)
            if context_col
            else 0
        )
        print(
            f"{category} | {answer_type} | {answered} | {positive} | "
            f"{negative} | {other} | {spans}"
        )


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
    print("Category | QA instances | Contracts with answers | Answer spans | Mean answer chars")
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
        parser.error("Supported input formats are .csv and .json")


if __name__ == "__main__":
    main()
