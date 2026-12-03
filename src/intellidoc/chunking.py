"""Deterministic, offset-preserving text chunking for contract documents."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TextChunk:
    """A text slice whose offsets refer to the original source string."""

    index: int
    start_char: int
    end_char: int
    text: str


def chunk_text(
    text: str,
    *,
    max_chars: int = 12_000,
    overlap_chars: int = 1_200,
    min_boundary_ratio: float = 0.70,
) -> list[TextChunk]:
    """Split text into bounded overlapping chunks without losing source offsets.

    When possible, a chunk ends at a newline in the final 30% of its target
    window. If no such boundary exists, a hard character boundary is used.
    The returned text is never stripped or rewritten, so source offsets remain
    valid against the original input.
    """
    if max_chars < 1:
        raise ValueError("max_chars must be at least 1")
    if overlap_chars < 0 or overlap_chars >= max_chars:
        raise ValueError("overlap_chars must be >= 0 and < max_chars")
    if not 0 < min_boundary_ratio < 1:
        raise ValueError("min_boundary_ratio must be between 0 and 1")
    if not text:
        return []

    chunks: list[TextChunk] = []
    start = 0
    while start < len(text):
        target_end = min(start + max_chars, len(text))
        end = target_end

        if target_end < len(text):
            boundary_search_start = start + int(max_chars * min_boundary_ratio)
            newline = text.rfind("\\n", boundary_search_start, target_end)
            if newline >= boundary_search_start:
                end = newline + 1

        if end <= start:
            raise RuntimeError("Chunking failed to advance through the source text")

        chunks.append(
            TextChunk(
                index=len(chunks),
                start_char=start,
                end_char=end,
                text=text[start:end],
            )
        )

        if end == len(text):
            break
        start = end - overlap_chars

    return chunks
