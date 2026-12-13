import pytest
from pydantic import ValidationError

from app.semantic.schemas import SemanticChunk


def test_valid_chunk_creation():
    chunk = SemanticChunk(
        chunk_id="doc-001-chunk-0",
        page_id="doc-001",
        url="https://example.com/article",
        title="Example Article",
        heading_path=["Introduction", "Background"],
        chunk_index=0,
        total_chunks=2,
        clean_text="This is the content of the chunk.",
        embedding_text="Example Article\nIntroduction\nThis is the content.",
        token_count=120,
        is_short_doc=False,
        metadata={"source": "test"},
    )

    assert chunk.chunk_id == "doc-001-chunk-0"
    assert chunk.page_id == "doc-001"
    assert chunk.chunk_index == 0
    assert chunk.total_chunks == 2
    assert chunk.token_count == 120
    assert chunk.heading_path == ["Introduction", "Background"]


def test_chunk_default_values():
    chunk = SemanticChunk(
        chunk_id="doc-002-chunk-0",
        page_id="doc-002",
        url="https://example.com",
        title="Short article",
        chunk_index=0,
        total_chunks=1,
        clean_text="Short text.",
        embedding_text="Short article\nShort text.",
        token_count=10,
    )

    assert chunk.heading_path == []
    assert chunk.is_short_doc is False
    assert chunk.metadata == {}


def test_chunk_rejects_empty_clean_text():
    with pytest.raises(ValidationError):
        SemanticChunk(
            chunk_id="doc-003-chunk-0",
            page_id="doc-003",
            url="https://example.com",
            title="Example",
            chunk_index=0,
            total_chunks=1,
            clean_text="",
            embedding_text="Example",
            token_count=10,
        )


def test_chunk_rejects_empty_embedding_text():
    with pytest.raises(ValidationError):
        SemanticChunk(
            chunk_id="doc-004-chunk-0",
            page_id="doc-004",
            url="https://example.com",
            title="Example",
            chunk_index=0,
            total_chunks=1,
            clean_text="Some content.",
            embedding_text="",
            token_count=10,
        )


def test_chunk_rejects_negative_index():
    with pytest.raises(ValidationError):
        SemanticChunk(
            chunk_id="doc-005-chunk-0",
            page_id="doc-005",
            url="https://example.com",
            title="Example",
            chunk_index=-1,
            total_chunks=1,
            clean_text="Some content.",
            embedding_text="Example\nSome content.",
            token_count=10,
        )


def test_chunk_rejects_zero_total_chunks():
    with pytest.raises(ValidationError):
        SemanticChunk(
            chunk_id="doc-006-chunk-0",
            page_id="doc-006",
            url="https://example.com",
            title="Example",
            chunk_index=0,
            total_chunks=0,
            clean_text="Some content.",
            embedding_text="Example\nSome content.",
            token_count=10,
        )


def test_chunk_rejects_zero_token_count():
    with pytest.raises(ValidationError):
        SemanticChunk(
            chunk_id="doc-007-chunk-0",
            page_id="doc-007",
            url="https://example.com",
            title="Example",
            chunk_index=0,
            total_chunks=1,
            clean_text="Some content.",
            embedding_text="Example\nSome content.",
            token_count=0,
        )


def test_chunk_rejects_index_greater_than_total():
    with pytest.raises(ValidationError):
        SemanticChunk(
            chunk_id="doc-008-chunk-5",
            page_id="doc-008",
            url="https://example.com",
            title="Example",
            chunk_index=5,
            total_chunks=2,
            clean_text="Some content.",
            embedding_text="Example\nSome content.",
            token_count=10,
        )