from unittest.mock import Mock

import pytest
import re

from app.semantic.chunking.chunker import Chunker
from app.semantic.chunking.tokenizer import TokenSpan
from unittest.mock import Mock
from app.semantic.chunking.tokenizer import TokenSpan, Tokenizer

@pytest.fixture
def mock_tokenizer():
    tokenizer = Mock(spec=Tokenizer)

    tokenizer.encode_with_offsets.return_value = [
        TokenSpan(token_id=1, start=0, end=5),
        TokenSpan(token_id=2, start=6, end=11),
    ]

    tokenizer.iter_encode_with_offsets.side_effect = (
        lambda text: iter(
            tokenizer.encode_with_offsets(text)
        )
    )

    return tokenizer

@pytest.mark.parametrize("max_tokens", [0, -1])
def test_split_long_segments_rejects_invalid_limit(
    mock_tokenizer,
    max_tokens,
):
    chunker = Chunker(mock_tokenizer)

    with pytest.raises(ValueError):
        chunker.split_long_segments(
            ["one two"],
            max_tokens=max_tokens,
        )

def test_split_by_tokens(mock_tokenizer):
    text = "one two three four five"

    mock_tokenizer.encode_with_offsets.return_value = [
        TokenSpan(1, 0, 3),
        TokenSpan(2, 4, 7),
        TokenSpan(3, 8, 13),
        TokenSpan(4, 14, 18),
        TokenSpan(5, 19, 23),
    ]

    chunker = Chunker(mock_tokenizer)

    result = chunker.split_by_tokens(text, max_tokens=2)

    assert result == [
        "one two",
        "three four",
        "five",
    ]


def test_split_by_tokens_returns_empty_for_empty_text(mock_tokenizer):
    mock_tokenizer.encode_with_offsets.return_value = []

    chunker = Chunker(mock_tokenizer)

    assert chunker.split_by_tokens("", max_tokens=10) == []


def test_split_by_tokens_rejects_zero_limit(mock_tokenizer):
    chunker = Chunker(mock_tokenizer)

    with pytest.raises(ValueError):
        chunker.split_by_tokens("some text", max_tokens=0)

def test_merge_segments_combines_small_segments(mock_tokenizer):
    mock_tokenizer.count_tokens.side_effect = lambda text: len(text.split())

    chunker = Chunker(mock_tokenizer)

    result = chunker.merge_segments(
        ["one two", "three four", "five six"],
        max_tokens=5,
    )

    assert result == [
        "one two three four",
        "five six",
    ]


def test_merge_segments_keeps_large_segments_separate(mock_tokenizer):
    mock_tokenizer.count_tokens.side_effect = lambda text: len(text.split())

    chunker = Chunker(mock_tokenizer)

    result = chunker.merge_segments(
        ["one two three", "four five six"],
        max_tokens=3,
    )

    assert result == [
        "one two three",
        "four five six",
    ]


def test_merge_segments_handles_empty_input(mock_tokenizer):
    chunker = Chunker(mock_tokenizer)

    assert chunker.merge_segments([], max_tokens=100) == []

def test_split_long_segments_skips_empty_segments(mock_tokenizer):
    mock_tokenizer.count_tokens.return_value = 2

    chunker = Chunker(mock_tokenizer)

    result = chunker.split_long_segments(
        ["", "   ", "one two"],
        max_tokens=3,
    )

    assert result == ["one two"]

def test_split_long_segments_splits_long_segment(mock_tokenizer):
    mock_tokenizer.count_tokens.side_effect = lambda text: len(text.split())

    mock_tokenizer.encode_with_offsets.return_value = [
        TokenSpan(i, i * 4, i * 4 + 3)
        for i in range(7)
    ]

    chunker = Chunker(mock_tokenizer)

    text = "one two three four five six seven"

    result = chunker.split_long_segments(
        [text],
        max_tokens=3,
    )

    assert len(result) == 3

def test_add_overlap(mock_tokenizer):
    text = "one two three four five six seven eight"

    mock_tokenizer.encode_with_offsets.return_value = [
        TokenSpan(1, 0, 3),
        TokenSpan(2, 4, 7),
        TokenSpan(3, 8, 13),
        TokenSpan(4, 14, 18),
        TokenSpan(5, 19, 23),
        TokenSpan(6, 24, 27),
        TokenSpan(7, 28, 33),
        TokenSpan(8, 34, 39),
    ]

    chunker = Chunker(mock_tokenizer)

    result = chunker.add_overlap(
        text,
        max_tokens=4,
        overlap_tokens=2,
    )

    assert result == [
        "one two three four",
        "three four five six",
        "five six seven eight",
    ]

def test_add_overlap_without_overlap(mock_tokenizer):
    text = "one two three four"

    mock_tokenizer.encode_with_offsets.return_value = [
        TokenSpan(1, 0, 3),
        TokenSpan(2, 4, 7),
        TokenSpan(3, 8, 13),
        TokenSpan(4, 14, 18),
    ]

    chunker = Chunker(mock_tokenizer)

    result = chunker.add_overlap(
        text,
        max_tokens=2,
        overlap_tokens=0,
    )

    assert result == [
        "one two",
        "three four",
    ]

def test_add_overlap_returns_empty_for_empty_text(mock_tokenizer):
    mock_tokenizer.encode_with_offsets.return_value = []

    chunker = Chunker(mock_tokenizer)

    result = chunker.add_overlap(
        "",
        max_tokens=10,
        overlap_tokens=2,
    )

    assert result == []

@pytest.mark.parametrize(
    ("max_tokens", "overlap_tokens"),
    [
        (0, 0),
        (-1, 0),
        (5, -1),
        (5, 5),
        (5, 6),
    ],
)
def test_add_overlap_rejects_invalid_parameters(
    mock_tokenizer,
    max_tokens,
    overlap_tokens,
):
    chunker = Chunker(mock_tokenizer)

    with pytest.raises(ValueError):
        chunker.add_overlap(
            "one two three",
            max_tokens=max_tokens,
            overlap_tokens=overlap_tokens,
        )

def test_add_overlap_when_text_fits_single_chunk(mock_tokenizer):
    text = "one two three"

    mock_tokenizer.encode_with_offsets.return_value = [
        TokenSpan(1, 0, 3),
        TokenSpan(2, 4, 7),
        TokenSpan(3, 8, 13),
    ]

    chunker = Chunker(mock_tokenizer)

    result = chunker.add_overlap(
        text,
        max_tokens=5,
        overlap_tokens=2,
    )

    assert result == ["one two three"]

def test_add_overlap_when_token_count_equals_chunk_size(mock_tokenizer):
    text = "one two three four"

    mock_tokenizer.encode_with_offsets.return_value = [
        TokenSpan(1, 0, 3),
        TokenSpan(2, 4, 7),
        TokenSpan(3, 8, 13),
        TokenSpan(4, 14, 18),
    ]

    chunker = Chunker(mock_tokenizer)

    result = chunker.add_overlap(
        text,
        max_tokens=4,
        overlap_tokens=2,
    )

    assert result == ["one two three four"]

def test_add_overlap_does_not_create_unnecessary_final_chunk(mock_tokenizer):
    text = "one two three four five six"

    mock_tokenizer.encode_with_offsets.return_value = [
        TokenSpan(1, 0, 3),
        TokenSpan(2, 4, 7),
        TokenSpan(3, 8, 13),
        TokenSpan(4, 14, 18),
        TokenSpan(5, 19, 23),
        TokenSpan(6, 24, 27),
    ]

    chunker = Chunker(mock_tokenizer)

    result = chunker.add_overlap(
        text,
        max_tokens=4,
        overlap_tokens=2,
    )

    assert result == [
        "one two three four",
        "three four five six",
    ]

def make_word_spans(text: str) -> list[TokenSpan]:
    return [
        TokenSpan(
            token_id=index,
            start=match.start(),
            end=match.end(),
        )
        for index, match in enumerate(re.finditer(r"\S+", text))
    ]

def test_build_chunks_keeps_short_document_as_single_chunk(mock_tokenizer):
    text = "one two three"

    mock_tokenizer.count_tokens.side_effect = lambda value: len(value.split())

    chunker = Chunker(mock_tokenizer)

    result = chunker.build_chunks(
        text=text,
        chunk_size=5,
        chunk_overlap=1,
        min_chunk_size=2,
        short_document_threshold=4,
    )

    assert result == [text]


def test_build_chunks_respects_chunk_size_when_short_threshold_is_larger(
    mock_tokenizer,
):
    text = "one two three four five six"

    mock_tokenizer.count_tokens.side_effect = lambda value: len(value.split())
    mock_tokenizer.encode_with_offsets.side_effect = make_word_spans

    chunker = Chunker(mock_tokenizer)

    result = chunker.build_chunks(
        text=text,
        chunk_size=4,
        chunk_overlap=1,
        min_chunk_size=2,
        short_document_threshold=10,
    )

    assert len(result) > 1
    assert all(
        mock_tokenizer.count_tokens(chunk) <= 4
        for chunk in result
    )

def test_merge_small_chunks_merges_small_last_chunk(mock_tokenizer):
    mock_tokenizer.count_tokens.side_effect = lambda text: len(text.split())

    chunker = Chunker(mock_tokenizer)

    chunks = [
        "one two three",
        "four five",
    ]

    result = chunker.merge_small_chunks(
        chunks=chunks,
        min_chunk_size=3,
        max_chunk_size=5,
    )

    assert result == ["one two three four five"]


def test_merge_small_chunks_keeps_chunk_when_merge_exceeds_max_size(
    mock_tokenizer,
):
    mock_tokenizer.count_tokens.side_effect = lambda text: len(text.split())

    chunker = Chunker(mock_tokenizer)

    chunks = [
        "one two three",
        "four five",
    ]

    result = chunker.merge_small_chunks(
        chunks=chunks,
        min_chunk_size=3,
        max_chunk_size=4,
    )

    assert result == chunks


def test_merge_small_chunks_does_not_change_valid_last_chunk(mock_tokenizer):
    mock_tokenizer.count_tokens.side_effect = lambda text: len(text.split())

    chunker = Chunker(mock_tokenizer)

    chunks = [
        "one two three",
        "four five six",
    ]

    result = chunker.merge_small_chunks(
        chunks=chunks,
        min_chunk_size=3,
        max_chunk_size=5,
    )

    assert result == chunks


def test_merge_small_chunks_handles_single_chunk(mock_tokenizer):
    chunker = Chunker(mock_tokenizer)

    chunks = ["one two"]

    result = chunker.merge_small_chunks(
        chunks=chunks,
        min_chunk_size=3,
        max_chunk_size=5,
    )

    assert result == chunks

def test_build_chunks_applies_overlap_across_segments(mock_tokenizer):
    text = "one two three four five six seven eight"

    mock_tokenizer.count_tokens.side_effect = lambda value: len(value.split())
    mock_tokenizer.encode_with_offsets.side_effect = make_word_spans

    chunker = Chunker(mock_tokenizer)

    result = chunker.build_chunks(
        text=text,
        chunk_size=4,
        chunk_overlap=2,
        min_chunk_size=1,
        short_document_threshold=2,
    )

    assert result == [
        "one two three four",
        "three four five six",
        "five six seven eight",
    ]

def test_merge_small_chunks_merges_last_chunk(mock_tokenizer):
    mock_tokenizer.count_tokens.side_effect = lambda value: len(value.split())

    chunker = Chunker(mock_tokenizer)

    result = chunker.merge_small_chunks(
        chunks=[
            "one two three",
            "four",
        ],
        min_chunk_size=2,
        max_chunk_size=4,
    )

    assert result == ["one two three four"]

def test_merge_small_chunks_keeps_last_chunk_when_limit_exceeded(mock_tokenizer):
    mock_tokenizer.count_tokens.side_effect = lambda value: len(value.split())

    chunker = Chunker(mock_tokenizer)

    result = chunker.merge_small_chunks(
        chunks=[
            "one two three",
            "four five",
        ],
        min_chunk_size=3,
        max_chunk_size=4,
    )

    assert result == [
        "one two three",
        "four five",
    ]

def test_build_chunks_does_not_duplicate_overlap_inside_chunk(mock_tokenizer):
    text = "one two three four five six seven eight"

    mock_tokenizer.count_tokens.side_effect = lambda value: len(value.split())
    mock_tokenizer.encode_with_offsets.side_effect = make_word_spans

    chunker = Chunker(mock_tokenizer)

    result = chunker.build_chunks(
        text=text,
        chunk_size=4,
        chunk_overlap=2,
        min_chunk_size=1,
        short_document_threshold=2,
    )

    assert result == [
        "one two three four",
        "three four five six",
        "five six seven eight",
    ]

    assert len(result[1].split()) == 4

def test_build_chunks_preserves_paragraph_content(mock_tokenizer):
    text = (
        "First paragraph has several words.\n\n"
        "Second paragraph has several words."
    )

    mock_tokenizer.encode_with_offsets.side_effect = make_word_spans

    chunker = Chunker(mock_tokenizer)

    result = chunker.build_chunks(
        text=text,
        chunk_size=4,
        chunk_overlap=0,
        min_chunk_size=1,
        short_document_threshold=2,
    )

    combined = " ".join(result)

    assert "First paragraph" in combined
    assert "Second paragraph" in combined


def test_build_chunks_respects_maximum_token_count(mock_tokenizer):
    text = "one two three four five six seven eight nine ten"

    mock_tokenizer.encode_with_offsets.side_effect = make_word_spans

    chunker = Chunker(mock_tokenizer)

    result = chunker.build_chunks(
        text=text,
        chunk_size=4,
        chunk_overlap=1,
        min_chunk_size=1,
        short_document_threshold=2,
    )

    assert all(
        len(chunk.split()) <= 4
        for chunk in result
    )


def test_build_chunks_preserves_sentence_boundaries(mock_tokenizer):
    text = (
        "First sentence has four words. "
        "Second sentence has four words."
    )

    mock_tokenizer.encode_with_offsets.side_effect = make_word_spans

    chunker = Chunker(mock_tokenizer)

    result = chunker.build_chunks(
        text=text,
        chunk_size=5,
        chunk_overlap=0,
        min_chunk_size=1,
        short_document_threshold=2,
    )

    assert result[0] == "First sentence has four words."
    assert result[1] == "Second sentence has four words."