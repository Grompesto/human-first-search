import math

import pytest
from pydantic import ValidationError

from app.semantic.schemas import (
    EmbeddingMetadata,
    SemanticChunk,
    EncodedSemanticChunk,
    EncodedQuery,
)


@pytest.fixture
def embedding_metadata():
    return EmbeddingMetadata(
        model_name="Qwen/Qwen3-Embedding-0.6B",
        model_revision="test-revision",
        dimension=3,
        normalized=True,
        config_version="v1",
    )


@pytest.fixture
def valid_chunk():
    return SemanticChunk(
        chunk_id="doc-001-chunk-0",
        page_id="doc-001",
        url="https://example.com/article",
        title="Example Article",
        chunk_index=0,
        total_chunks=1,
        clean_text="Example content.",
        embedding_text="Example Article\nExample content.",
        token_count=10,
    )


@pytest.fixture
def valid_vector():
    value = 1 / math.sqrt(3)
    return [value, value, value]


def test_valid_embedding_metadata(embedding_metadata):
    assert embedding_metadata.dimension == 3
    assert embedding_metadata.normalized is True


def test_metadata_is_immutable(embedding_metadata):
    with pytest.raises(ValidationError):
        embedding_metadata.dimension = 768


def test_valid_encoded_chunk(
    valid_chunk,
    embedding_metadata,
    valid_vector,
):
    encoded = EncodedSemanticChunk(
        chunk=valid_chunk,
        dense_vector=valid_vector,
        embedding_metadata=embedding_metadata,
    )

    assert encoded.chunk.page_id == "doc-001"
    assert len(encoded.dense_vector) == 3


def test_valid_encoded_query(
    embedding_metadata,
    valid_vector,
):
    encoded = EncodedQuery(
        raw_query="How does semantic search work?",
        formatted_query="How does semantic search work?",
        dense_vector=valid_vector,
        embedding_metadata=embedding_metadata,
    )

    assert encoded.raw_query == "How does semantic search work?"
    assert len(encoded.dense_vector) == 3


def test_rejects_wrong_vector_dimension(
    embedding_metadata,
):
    with pytest.raises(ValidationError):
        EncodedQuery(
            raw_query="Test query",
            formatted_query="Test query",
            dense_vector=[1.0, 0.0],
            embedding_metadata=embedding_metadata,
        )


@pytest.mark.parametrize(
    "invalid_value",
    [float("nan"), float("inf"), float("-inf")],
)
def test_rejects_non_finite_values(
    embedding_metadata,
    invalid_value,
):
    with pytest.raises(ValidationError):
        EncodedQuery(
            raw_query="Test query",
            formatted_query="Test query",
            dense_vector=[invalid_value, 0.0, 0.0],
            embedding_metadata=embedding_metadata,
        )


def test_rejects_non_normalized_vector(
    embedding_metadata,
):
    with pytest.raises(ValidationError):
        EncodedQuery(
            raw_query="Test query",
            formatted_query="Test query",
            dense_vector=[1.0, 1.0, 1.0],
            embedding_metadata=embedding_metadata,
        )


def test_rejects_zero_vector(
    embedding_metadata,
):
    with pytest.raises(ValidationError):
        EncodedQuery(
            raw_query="Test query",
            formatted_query="Test query",
            dense_vector=[0.0, 0.0, 0.0],
            embedding_metadata=embedding_metadata,
        )


def test_allows_non_normalized_vector():
    metadata = EmbeddingMetadata(
        model_name="test-model",
        model_revision="test-revision",
        dimension=3,
        normalized=False,
        config_version="v1",
    )

    encoded = EncodedQuery(
        raw_query="Test query",
        formatted_query="Test query",
        dense_vector=[2.0, 3.0, 4.0],
        embedding_metadata=metadata,
    )

    assert encoded.dense_vector == [2.0, 3.0, 4.0]


def test_rejects_empty_raw_query(
    embedding_metadata,
):
    with pytest.raises(ValidationError):
        EncodedQuery(
            raw_query="",
            formatted_query="Test query",
            dense_vector=[
                1 / math.sqrt(3),
                1 / math.sqrt(3),
                1 / math.sqrt(3),
            ],
            embedding_metadata=embedding_metadata,
        )


def test_rejects_empty_formatted_query(
    embedding_metadata,
):
    with pytest.raises(ValidationError):
        EncodedQuery(
            raw_query="Test query",
            formatted_query="",
            dense_vector=[
                1 / math.sqrt(3),
                1 / math.sqrt(3),
                1 / math.sqrt(3),
            ],
            embedding_metadata=embedding_metadata,
        )