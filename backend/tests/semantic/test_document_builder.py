import pytest
from unittest.mock import Mock

from app.semantic.document_builder import SemanticDocumentBuilder
from app.semantic.chunking.chunker import Chunker
from app.semantic.config import ChunkingConfig
from app.semantic.schemas.normalized import NormalizedDocument


@pytest.fixture
def normalized_document():
    return NormalizedDocument(
        page_id="page-123",
        url="https://example.com/article",
        title="Example Article",
        text="This is an example document. It contains several sentences.",
        language="en",
        text_source="main",
        text_hash="sha256:" + "a" * 64,
        extractor_version="semantic-text-v1",
        metadata={"depth": 1, "http_status": 200},
    )


@pytest.fixture
def chunking_config():
    return ChunkingConfig(
        chunk_size=10,
        chunk_overlap=2,
        min_chunk_size=3,
        short_document_threshold=5,
    )


@pytest.fixture
def mock_chunker():
    tokenizer = Mock()
    tokenizer.count_tokens.side_effect = lambda text: len(text.split())

    chunker = Mock(spec=Chunker)
    chunker.tokenizer = tokenizer

    chunker.iter_chunks.side_effect = lambda **kwargs: iter([
        "This is an example document.",
        "It contains several sentences.",
    ])

    return chunker


def test_build_returns_semantic_chunks(
    normalized_document,
    chunking_config,
    mock_chunker,
):
    builder = SemanticDocumentBuilder(
        mock_chunker,
        chunking_config,
    )

    result = builder.build(normalized_document)

    assert len(result) == 2
    assert all(chunk.page_id == "page-123" for chunk in result)

    assert result[0].chunk_index == 0
    assert result[1].chunk_index == 1

    assert all(chunk.total_chunks == 2 for chunk in result)

    assert mock_chunker.iter_chunks.call_count == 2


def test_build_preserves_document_metadata(
    normalized_document,
    chunking_config,
    mock_chunker,
):
    mock_chunker.iter_chunks.side_effect = lambda **kwargs: iter([
        "Example content",
    ])

    builder = SemanticDocumentBuilder(
        mock_chunker,
        chunking_config,
    )

    result = builder.build(normalized_document)

    metadata = result[0].metadata

    assert metadata["depth"] == 1
    assert metadata["http_status"] == 200
    assert metadata["text_source"] == "main"
    assert metadata["language"] == "en"
    assert metadata["text_hash"] == normalized_document.text_hash
    assert metadata["extractor_version"] == "semantic-text-v1"


def test_embedding_text_contains_title_and_chunk(
    normalized_document,
    chunking_config,
    mock_chunker,
):
    mock_chunker.iter_chunks.side_effect = lambda **kwargs: iter([
        "Example content",
    ])

    builder = SemanticDocumentBuilder(
        mock_chunker,
        chunking_config,
    )

    result = builder.build(normalized_document)

    assert "Example Article" in result[0].embedding_text
    assert "Example content" in result[0].embedding_text


def test_chunk_ids_are_deterministic(
    normalized_document,
    chunking_config,
    mock_chunker,
):
    mock_chunker.iter_chunks.side_effect = lambda **kwargs: iter([
        "Example content",
    ])

    builder = SemanticDocumentBuilder(
        mock_chunker,
        chunking_config,
    )

    first_result = builder.build(normalized_document)
    second_result = builder.build(normalized_document)

    assert first_result[0].chunk_id == second_result[0].chunk_id


def test_build_returns_empty_list_for_empty_chunks(
    normalized_document,
    chunking_config,
    mock_chunker,
):
    mock_chunker.iter_chunks.side_effect = lambda **kwargs: iter([])

    builder = SemanticDocumentBuilder(
        mock_chunker,
        chunking_config,
    )

    result = builder.build(normalized_document)

    assert result == []


def test_short_document_is_marked_correctly(
    normalized_document,
    chunking_config,
    mock_chunker,
):
    mock_chunker.tokenizer.count_tokens.side_effect = lambda text: 4

    mock_chunker.iter_chunks.side_effect = lambda **kwargs: iter([
        "Example content",
    ])

    builder = SemanticDocumentBuilder(
        mock_chunker,
        chunking_config,
    )

    result = builder.build(normalized_document)

    assert result[0].is_short_doc is True


def test_iter_build_preserves_total_chunks(
    normalized_document,
    chunking_config,
    mock_chunker,
):
    builder = SemanticDocumentBuilder(
        mock_chunker,
        chunking_config,
    )

    result = list(builder.iter_build(normalized_document))

    assert len(result) == 2

    for chunk in result:
        assert chunk.total_chunks == 2

    assert [chunk.chunk_index for chunk in result] == [0, 1]


def test_iter_build_does_not_materialize_all_chunks(
    normalized_document,
    chunking_config,
    mock_chunker,
):
    builder = SemanticDocumentBuilder(
        mock_chunker,
        chunking_config,
    )

    result = builder.iter_build(normalized_document)

    assert mock_chunker.iter_chunks.call_count == 0

    first_chunk = next(result)

    assert first_chunk.chunk_index == 0

    assert mock_chunker.iter_chunks.call_count == 2