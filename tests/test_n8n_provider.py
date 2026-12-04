import json
from io import BytesIO
from unittest.mock import patch

import pytest

from intellidoc.categories import CATEGORY_TYPES
from intellidoc.providers.n8n import N8nGeminiPredictor


class FakeResponse:
    def __init__(self, payload):
        self.body = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.body


def make_response(contract_id="c1", chunk_id="k1", quote="The laws of New York govern this Agreement."):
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
    return {"contract_id": contract_id, "chunk_id": chunk_id, "findings": findings}


def test_n8n_predictor_posts_authenticated_chunk_and_maps_quote():
    text = "Preamble. The laws of New York govern this Agreement. End."
    with patch("intellidoc.providers.n8n.urlopen", return_value=FakeResponse(make_response())) as mocked:
        result = N8nGeminiPredictor("https://example.test/webhook", "secret")(
            {"contract_id": "c1", "chunk_id": "k1", "text": text}
        )

    request = mocked.call_args.args[0]
    assert request.get_header("X-intellidoc-token") == "secret"
    assert json.loads(request.data) == {
        "contract_id": "c1",
        "chunk_id": "k1",
        "text": text,
    }
    finding = next(item for item in result["findings"] if item["category"] == "governing_law")
    start = text.index("The laws of New York govern this Agreement.")
    assert finding["status"] == "found"
    assert finding["evidence_start_char"] == start
    assert finding["evidence_end_char"] == start + len(finding["evidence_quote"])


def test_n8n_predictor_abstains_when_quote_is_missing_or_ambiguous():
    quote = "The laws of New York govern this Agreement."
    text = f"{quote} {quote}"
    with patch("intellidoc.providers.n8n.urlopen", return_value=FakeResponse(
        make_response(quote=quote)
    )):
        result = N8nGeminiPredictor("https://example.test/webhook", "secret")(
            {"contract_id": "c1", "chunk_id": "k1", "text": text}
        )
    finding = next(item for item in result["findings"] if item["category"] == "governing_law")
    assert finding["status"] == "uncertain"
    assert finding["value"] is None


def test_n8n_predictor_rejects_mismatched_response_ids():
    with patch("intellidoc.providers.n8n.urlopen", return_value=FakeResponse(
        make_response(contract_id="other")
    )):
        with pytest.raises(ValueError, match="IDs do not match"):
            N8nGeminiPredictor("https://example.test/webhook", "secret")(
                {"contract_id": "c1", "chunk_id": "k1", "text": "Text"}
            )


def test_n8n_predictor_rejects_missing_categories():
    response = {"contract_id": "c1", "chunk_id": "k1", "findings": []}
    with patch("intellidoc.providers.n8n.urlopen", return_value=FakeResponse(response)):
        with pytest.raises(ValueError, match="missing categories"):
            N8nGeminiPredictor("https://example.test/webhook", "secret")(
                {"contract_id": "c1", "chunk_id": "k1", "text": "Text"}
            )


def test_n8n_predictor_requires_configuration():
    with patch.dict("os.environ", {}, clear=True):
        with pytest.raises(RuntimeError, match="INTELLIDOC_N8N_WEBHOOK_URL"):
            N8nGeminiPredictor()
