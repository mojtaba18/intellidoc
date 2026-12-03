"""End-to-end smoke test for synthetic JSONL generation and replay."""

import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]


def test_synthetic_jsonl_replay_cli(tmp_path: Path):
    demo_dir = tmp_path / "demo"
    results_path = tmp_path / "results.jsonl"

    create = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "create_synthetic_demo.py"),
            "--out-dir",
            str(demo_dir),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert create.returncode == 0, create.stdout + create.stderr

    run = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "run_extraction_pipeline.py"),
            "--chunks",
            str(demo_dir / "synthetic_chunks.jsonl"),
            "--predictions",
            str(demo_dir / "synthetic_predictions.jsonl"),
            "--out",
            str(results_path),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0, run.stdout + run.stderr

    results = [
        json.loads(line)
        for line in results_path.read_text(encoding="utf-8").splitlines()
    ]
    assert len(results) == 1

    result = results[0]
    assert result["contract_id"] == "synthetic-sme-agreement-001"
    assert result["categories"]["governing_law"]["status"] == "found"
    assert result["categories"]["governing_law"]["value"] == "New York"
    assert result["categories"]["termination_for_convenience"]["status"] == "found"
    assert result["categories"]["termination_for_convenience"]["value"] == "present"
    assert result["categories"]["audit_rights"]["status"] == "not_found"
    assert result["review_required"] is False
    assert "Contracts requiring review: 0" in run.stdout
