from itertools import pairwise

from intellidoc.chunking import chunk_text


def test_empty_text_returns_no_chunks():
    assert chunk_text("") == []


def test_chunks_preserve_exact_source_slices():
    source = ("Alpha paragraph.\n" * 900) + "Final clause."
    chunks = chunk_text(source, max_chars=500, overlap_chars=80)

    assert chunks
    for chunk in chunks:
        assert chunk.text == source[chunk.start_char:chunk.end_char]
        assert len(chunk.text) <= 500


def test_chunks_cover_source_without_gaps():
    source = "0123456789" * 250
    chunks = chunk_text(source, max_chars=300, overlap_chars=50)

    assert chunks[0].start_char == 0
    assert chunks[-1].end_char == len(source)
    for previous, current in pairwise(chunks):
        assert current.start_char <= previous.end_char
        assert current.start_char > previous.start_char


def test_overlap_is_present_between_chunks():
    source = "x" * 1_000
    chunks = chunk_text(source, max_chars=300, overlap_chars=60)

    for previous, current in zip(chunks, chunks[1:]):
        assert previous.end_char - current.start_char == 60


def test_invalid_chunk_settings_are_rejected():
    try:
        chunk_text("abc", max_chars=10, overlap_chars=10)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError for overlap >= max_chars")
