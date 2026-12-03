import json
from types import SimpleNamespace

import pytest

from intellidoc.categories import CATEGORY_TYPES
from intellidoc.providers.gemini import GeminiPredictor


class FakeInteractions:
    def __init__(self, output_text):
        self.output_text = output_text
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(output_text=self.output_text)


class FakeClient:
    def __init__(self, output_text):
        self.interactions = FakeInteractions(output_text)


def make_response(quote="The laws of New York govern this Agreement."):
    findings = []
    for category in CATEGORY_TYPES:
        if category == "governing_law":
            findings.append({
                "category": category,
                "status": "found",
                "value": "New York",
                "evidence_quote": quote,
            })
        else:
            findings.append({
                "category": category,
                "status": "not_found",
                "value": "",
                "evidence_quote": "",
            })
    return json.dumps({"findings": findings})


def test_gemini_predictor_maps_exact_quote_to_chunk_offsets():
    text = "Preamble. The laws of New York govern this Agreement. End."
    client = FakeClient(make_response())
    result = GeminiPredictor(client=client)(
        {"contract_id": "c1", "chunk_id": "k1", "text": text}
    )
    finding = next(item for item in result["findings"] if item["category"] == "governing_law")
    start = text.index("The laws of New York govern this Agreement.")
    assert finding["status"] == "found"
    assert finding["evidence_start_char"] == start
    assert finding["evidence_end_char"] == start + len(finding["evidence_quote"])
    assert client.interactions.calls[0]["response_format"]["mime_type"] == "application/json"
    assert client.interactions.calls[0]["store"] is False


def test_gemini_predictor_abstains_when_quote_is_not_exact():
    text = "This agreement is governed by New York law."
    result = GeminiPredictor(client=FakeClient(make_response()))(
        {"contract_id": "c1", "chunk_id": "k1", "text": text}
    )
    finding = next(item for item in result["findings"] if item["category"] == "governing_law")
    assert finding["status"] == "uncertain"
    assert finding["value"] is None
    assert "evidence_start_char" not in finding


def test_gemini_predictor_rejects_missing_category():
    with pytest.raises(ValueError, match="missing categories"):
        GeminiPredictor(client=FakeClient(json.dumps({"findings": []})))(
            {"contract_id": "c1", "chunk_id": "k1", "text": "Text"}
        )



def test_gemini_predictor_abstains_when_quote_is_ambiguous():
    quote = "The laws of New York govern this Agreement."
    text = f"{quote} {quote}"
    result = GeminiPredictor(client=FakeClient(make_response(quote=quote)))(
        {"contract_id": "c1", "chunk_id": "k1", "text": text}
    )
    finding = next(item for item in result["findings"] if item["category"] == "governing_law")
    assert finding["status"] == "uncertain"
    assert finding["value"] is None
