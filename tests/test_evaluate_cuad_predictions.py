import importlib.util
from pathlib import Path


MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "evaluate_cuad_predictions.py"
SPEC = importlib.util.spec_from_file_location("evaluate_cuad_predictions", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_evaluator_reports_positive_recall_and_keeps_no_answer_unknown():
    benchmark = [
        {
            "contract_id": "binary-positive",
            "category": "audit_rights",
            "answer_type": "binary",
            "label": "present",
            "answers": [{"text": "Customer may audit the records."}],
            "split": "validation",
        },
        {
            "contract_id": "binary-no-answer",
            "category": "audit_rights",
            "answer_type": "binary",
            "label": "no_answer_annotated",
            "answers": [],
            "split": "validation",
        },
        {
            "contract_id": "binary-unannotated",
            "category": "audit_rights",
            "answer_type": "binary",
            "label": "unannotated",
            "answers": [],
            "split": "validation",
        },
        {
            "contract_id": "text-positive",
            "category": "governing_law",
            "answer_type": "text",
            "label": "value_found",
            "answers": [{"text": "New York"}],
            "split": "validation",
        },
        {
            "contract_id": "text-missed",
            "category": "governing_law",
            "answer_type": "text",
            "label": "value_found",
            "answers": [{"text": "California"}],
            "split": "validation",
        },
    ]
    predictions = [
        {
            "contract_id": "binary-positive",
            "categories": {"audit_rights": {"status": "found", "value": "present"}},
        },
        {
            "contract_id": "binary-no-answer",
            "categories": {"audit_rights": {"status": "found", "value": "present"}},
        },
        {
            "contract_id": "binary-unannotated",
            "categories": {"audit_rights": {"status": "found", "value": "present"}},
        },
        {
            "contract_id": "text-positive",
            "categories": {"governing_law": {"status": "found", "value": "New York"}},
        },
    ]

    result = MODULE.evaluate(predictions, benchmark, "validation")

    binary = result["categories"]["audit_rights"]
    assert binary["annotated_positive_recall"] == 1.0
    assert binary["predictions_on_no_answer_or_unannotated"] == 2
    assert binary["negative_metrics"] is None

    text = result["categories"]["governing_law"]
    assert text["annotated_positive_recall"] == 0.5
    assert text["exact_match_accuracy_on_annotated_positives"] == 0.5
    assert text["mean_best_token_f1_on_annotated_positives"] == 0.5


def test_evaluator_rejects_duplicate_contract_predictions():
    try:
        MODULE.evaluate(
            [
                {"contract_id": "same", "categories": {}},
                {"contract_id": "same", "categories": {}},
            ],
            [],
            "validation",
        )
    except ValueError as exc:
        assert "Duplicate contract prediction" in str(exc)
    else:
        raise AssertionError("Expected duplicate contract predictions to fail")
