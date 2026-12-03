from intellidoc.categories import CATEGORY_TYPES
from intellidoc.extraction import aggregate_contract_predictions, validate_chunk_prediction


def make_chunk(chunk_id: str, text: str, start: int = 0) -> dict:
    return {
        "chunk_id": chunk_id,
        "contract_id": "contract-1",
        "context_index": 3,
        "start_char": start,
        "end_char": start + len(text),
        "text": text,
    }


def make_prediction(chunk: dict, overrides: dict | None = None) -> dict:
    findings = []
    for category, category_type in CATEGORY_TYPES.items():
        finding = {
            "category": category,
            "status": "not_found",
            "value": None,
            "evidence_quote": None,
            "evidence_start_char": None,
            "evidence_end_char": None,
        }
        if category_type == "text":
            finding["value"] = None
        findings.append(finding)

    for category, changes in (overrides or {}).items():
        finding = next(item for item in findings if item["category"] == category)
        finding.update(changes)

    return {
        "contract_id": chunk["contract_id"],
        "chunk_id": chunk["chunk_id"],
        "findings": findings,
    }


def test_found_evidence_offsets_are_mapped_to_original_context():
    chunk = make_chunk("chunk-1", "The governing law is New York.")
    prediction = make_prediction(
        chunk,
        {
            "governing_law": {
                "status": "found",
                "value": "New York",
                "evidence_quote": "governing law is New York",
                "evidence_start_char": 4,
                "evidence_end_char": 29,
            }
        },
    )

    result = validate_chunk_prediction(chunk, prediction)
    evidence = result["governing_law"]["evidence"]
    assert evidence["start_char"] == 4
    assert evidence["end_char"] == 29
    assert chunk["text"][4:29] == evidence["quote"]


def test_invalid_evidence_quote_is_rejected():
    chunk = make_chunk("chunk-1", "The governing law is New York.")
    prediction = make_prediction(
        chunk,
        {
            "governing_law": {
                "status": "found",
                "value": "New York",
                "evidence_quote": "California",
                "evidence_start_char": 4,
                "evidence_end_char": 14,
            }
        },
    )

    try:
        validate_chunk_prediction(chunk, prediction)
    except ValueError as exc:
        assert "does not match" in str(exc)
    else:
        raise AssertionError("Expected mismatched evidence to be rejected")


def test_contract_is_not_found_only_after_every_chunk_was_scanned():
    first = make_chunk("chunk-1", "No relevant clause here.")
    second = make_chunk("chunk-2", "Another part of the agreement.", start=100)
    result = aggregate_contract_predictions(
        [first, second],
        [make_prediction(first), make_prediction(second)],
    )

    assert result["categories"]["governing_law"]["status"] == "not_found"
    assert "not verified legal absence" in result["categories"]["governing_law"]["note"]


def test_missing_chunk_prediction_forces_uncertain_not_not_found():
    first = make_chunk("chunk-1", "First part.")
    second = make_chunk("chunk-2", "Second part.", start=100)
    result = aggregate_contract_predictions([first, second], [make_prediction(first)])

    assert result["categories"]["governing_law"]["status"] == "uncertain"
    assert result["review_required"] is True


def test_conflicting_text_values_require_human_review():
    first = make_chunk("chunk-1", "Governing law: New York.")
    second = make_chunk("chunk-2", "Governing law: California.", start=100)
    first_prediction = make_prediction(
        first,
        {
            "governing_law": {
                "status": "found",
                "value": "New York",
                "evidence_quote": "Governing law: New York",
                "evidence_start_char": 0,
                "evidence_end_char": 23,
            }
        },
    )
    second_prediction = make_prediction(
        second,
        {
            "governing_law": {
                "status": "found",
                "value": "California",
                "evidence_quote": "Governing law: California",
                "evidence_start_char": 0,
                "evidence_end_char": 25,
            }
        },
    )

    result = aggregate_contract_predictions(
        [first, second],
        [first_prediction, second_prediction],
    )
    field = result["categories"]["governing_law"]
    assert field["status"] == "uncertain"
    assert field["candidate_values"] == ["New York", "California"]
    assert result["review_required"] is True
