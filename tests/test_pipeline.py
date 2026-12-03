from intellidoc.categories import CATEGORY_TYPES
from intellidoc.pipeline import run_extraction_pipeline


def make_chunk(chunk_id: str, contract_id: str) -> dict:
    text = "No matching clause in this sample."
    return {
        "chunk_id": chunk_id,
        "contract_id": contract_id,
        "context_index": 0,
        "start_char": 0,
        "end_char": len(text),
        "text": text,
    }


class AllNotFoundPredictor:
    """Deterministic test double; not a legal absence detector."""

    def __call__(self, chunk: dict) -> dict:
        return {
            "contract_id": chunk["contract_id"],
            "chunk_id": chunk["chunk_id"],
            "findings": [
                {
                    "category": category,
                    "status": "not_found",
                    "value": None,
                    "evidence_quote": None,
                    "evidence_start_char": None,
                    "evidence_end_char": None,
                }
                for category in CATEGORY_TYPES
            ],
        }


def test_pipeline_groups_chunks_and_returns_one_result_per_contract():
    chunks = [
        make_chunk("a-1", "contract-a"),
        make_chunk("b-1", "contract-b"),
        make_chunk("a-2", "contract-a"),
    ]

    results = run_extraction_pipeline(chunks, AllNotFoundPredictor())

    assert [item["contract_id"] for item in results] == ["contract-a", "contract-b"]
    assert all(len(item["categories"]) == len(CATEGORY_TYPES) for item in results)
    assert all(
        item["categories"]["governing_law"]["status"] == "not_found"
        for item in results
    )


def test_pipeline_marks_missing_prediction_uncertain():
    chunks = [
        make_chunk("a-1", "contract-a"),
        make_chunk("a-2", "contract-a"),
    ]

    class PartialPredictor(AllNotFoundPredictor):
        def __call__(self, chunk: dict) -> dict | None:
            if chunk["chunk_id"] == "a-2":
                return None
            return super().__call__(chunk)

    result = run_extraction_pipeline(chunks, PartialPredictor())[0]

    assert result["categories"]["governing_law"]["status"] == "uncertain"
    assert result["review_required"] is True


def test_pipeline_rejects_duplicate_chunk_ids():
    chunks = [
        make_chunk("same-id", "contract-a"),
        make_chunk("same-id", "contract-a"),
    ]

    try:
        run_extraction_pipeline(chunks, AllNotFoundPredictor())
    except ValueError as exc:
        assert "Duplicate chunk_id" in str(exc)
    else:
        raise AssertionError("Expected duplicate chunk IDs to be rejected")
