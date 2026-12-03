#!/usr/bin/env python3
"""Create leakage-safe CUAD train/validation/test files from the official split."""
from __future__ import annotations

import argparse
import copy
import json
import random
import zipfile
from pathlib import Path


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def titles_from_member(archive: zipfile.ZipFile, member: str) -> set[str]:
    obj = json.loads(archive.read(member))
    titles = [item.get("title", "") for item in obj.get("data", [])]
    if not all(titles):
        raise ValueError(f"{member}: found an article with an empty title")
    if len(titles) != len(set(titles)):
        raise ValueError(f"{member}: duplicate contract titles found")
    return set(titles)


def write_subset(source: dict, titles: set[str], destination: Path) -> int:
    result = copy.deepcopy(source)
    result["data"] = [
        article for article in source.get("data", [])
        if article.get("title", "") in titles
    ]
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False)
    return len(result["data"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main", type=Path, default=Path("datasets/raw/CUAD_v1.json"))
    parser.add_argument("--zip", type=Path, default=Path("datasets/raw/cuad_data.zip"))
    parser.add_argument("--out", type=Path, default=Path("datasets/processed/splits"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--validation-ratio", type=float, default=0.10)
    args = parser.parse_args()

    if not 0 < args.validation_ratio < 1:
        raise ValueError("--validation-ratio must be between 0 and 1")

    main_data = load_json(args.main)
    main_articles = main_data.get("data", [])
    main_titles_list = [article.get("title", "") for article in main_articles]
    if not all(main_titles_list) or len(main_titles_list) != len(set(main_titles_list)):
        raise ValueError("Main JSON has empty or duplicate contract titles")
    main_titles = set(main_titles_list)

    with zipfile.ZipFile(args.zip) as archive:
        train_titles = titles_from_member(archive, "train_separate_questions.json")
        test_titles = titles_from_member(archive, "test.json")

    overlap = train_titles & test_titles
    if overlap:
        raise ValueError(f"Official train/test overlap: {len(overlap)} contracts")
    if train_titles | test_titles != main_titles:
        missing = main_titles - (train_titles | test_titles)
        unknown = (train_titles | test_titles) - main_titles
        raise ValueError(
            f"Official split does not match main JSON. Missing={len(missing)}, "
            f"unknown={len(unknown)}"
        )

    shuffled = sorted(train_titles)
    random.Random(args.seed).shuffle(shuffled)
    validation_count = max(1, round(len(shuffled) * args.validation_ratio))
    validation_titles = set(shuffled[:validation_count])
    final_train_titles = train_titles - validation_titles

    args.out.mkdir(parents=True, exist_ok=True)
    counts = {
        "train": write_subset(main_data, final_train_titles, args.out / "train.json"),
        "validation": write_subset(main_data, validation_titles, args.out / "validation.json"),
        "test": write_subset(main_data, test_titles, args.out / "test.json"),
    }

    manifest = {
        "source_main": str(args.main),
        "source_official_split": str(args.zip),
        "seed": args.seed,
        "validation_ratio": args.validation_ratio,
        "official_train_contracts": len(train_titles),
        "official_test_contracts": len(test_titles),
        "counts": counts,
        "contract_titles": {
            "train": sorted(final_train_titles),
            "validation": sorted(validation_titles),
            "test": sorted(test_titles),
        },
    }
    with (args.out / "manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)

    print("CUAD split created successfully")
    print(f"Seed: {args.seed}")
    print(f"Train: {counts['train']}")
    print(f"Validation: {counts['validation']}")
    print(f"Test (official): {counts['test']}")
    print(f"Output: {args.out.resolve()}")
    print("Leakage check: PASS (contract-level sets are disjoint)")


if __name__ == "__main__":
    main()
