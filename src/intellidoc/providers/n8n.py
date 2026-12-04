"""n8n webhook adapter for evidence-grounded contract clause extraction."""

from __future__ import annotations

import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from intellidoc.categories import CATEGORY_TYPES


class N8nGeminiPredictor:
    """Send chunks to the secured n8n webhook and normalize Gemini findings."""

    def __init__(
        self,
        webhook_url: str | None = None,
        token: str | None = None,
        timeout: float = 120.0,
    ) -> None:
        self.webhook_url = webhook_url or os.getenv("INTELLIDOC_N8N_WEBHOOK_URL")
        self.token = token or os.getenv("INTELLIDOC_N8N_TOKEN")
        self.timeout = timeout
        if not self.webhook_url:
            raise RuntimeError("Set INTELLIDOC_N8N_WEBHOOK_URL to the n8n production webhook URL.")
        if not self.token:
            raise RuntimeError("Set INTELLIDOC_N8N_TOKEN to the n8n webhook authentication token.")
        if timeout <= 0:
            raise ValueError("timeout must be greater than zero")

    def __call__(self, chunk: dict[str, Any]) -> dict[str, Any]:
        contract_id = chunk.get("contract_id")
        chunk_id = chunk.get("chunk_id")
        text = chunk.get("text")
        if not isinstance(contract_id, str) or not contract_id:
            raise ValueError("Chunk must contain a non-empty contract_id")
        if not isinstance(chunk_id, str) or not chunk_id:
            raise ValueError("Chunk must contain a non-empty chunk_id")
        if not isinstance(text, str) or not text:
            raise ValueError("Chunk must contain non-empty text")

        payload = json.dumps(
            {"contract_id": contract_id, "chunk_id": chunk_id, "text": text}
        ).encode("utf-8")
        request = Request(
            self.webhook_url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "X-Intellidoc-Token": self.token,
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw_response = response.read()
        except HTTPError as exc:
            raise RuntimeError(f"n8n webhook returned HTTP {exc.code}") from exc
        except URLError as exc:
            raise RuntimeError(f"Could not reach n8n webhook: {exc.reason}") from exc
        except TimeoutError as exc:
            raise RuntimeError("n8n webhook request timed out") from exc

        try:
            result = json.loads(raw_response.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("n8n webhook returned invalid JSON") from exc

        if not isinstance(result, dict):
            raise TypeError("n8n webhook response must be a JSON object")
        if result.get("contract_id") != contract_id or result.get("chunk_id") != chunk_id:
            raise ValueError("n8n webhook response IDs do not match the submitted chunk")
        findings = result.get("findings")
        if not isinstance(findings, list):
            raise TypeError("n8n webhook response must contain a findings array")

        normalized: list[dict[str, Any]] = []
        seen: set[str] = set()
        for item in findings:
            if not isinstance(item, dict):
                raise TypeError("n8n finding must be a JSON object")
            category = item.get("category")
            status = item.get("status")
            if category not in CATEGORY_TYPES or category in seen:
                raise ValueError(f"Unknown or duplicate n8n category: {category!r}")
            seen.add(category)
            if status not in {"found", "not_found", "uncertain"}:
                raise ValueError(f"Invalid n8n status for {category}: {status!r}")

            value = item.get("value", "")
            quote = item.get("evidence_quote", "")
            if not isinstance(value, str) or not isinstance(quote, str):
                raise TypeError(f"n8n value and evidence_quote must be strings for {category}")

            finding: dict[str, Any] = {"category": category, "status": status}
            if status == "found":
                start = text.find(quote) if quote else -1
                duplicate_start = text.find(quote, start + 1) if start >= 0 else -1
                valid_value = bool(value.strip()) and (
                    CATEGORY_TYPES[category] != "binary"
                    or value.strip().casefold() == "present"
                )
                if not valid_value or start < 0 or duplicate_start >= 0:
                    finding.update(status="uncertain", value=None)
                else:
                    finding.update(
                        value="present" if CATEGORY_TYPES[category] == "binary" else value.strip(),
                        evidence_quote=quote,
                        evidence_start_char=start,
                        evidence_end_char=start + len(quote),
                    )
            else:
                if value or quote:
                    raise ValueError(
                        f"n8n must return empty value and evidence_quote for {status}"
                    )
                finding["value"] = None
            normalized.append(finding)

        missing = set(CATEGORY_TYPES) - seen
        if missing:
            raise ValueError(f"n8n response is missing categories: {sorted(missing)}")

        return {
            "contract_id": contract_id,
            "chunk_id": chunk_id,
            "findings": normalized,
        }
