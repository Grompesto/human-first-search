import pytest
from pydantic import ValidationError

from app.semantic.config import (
    EmbeddingConfig,
    ChunkingConfig,
    SemanticConfig,
)


@pytest.fixture
def embedding_config():
    return EmbeddingConfig(
        model_name="Qwen/Qwen3-Embedding-0.6B",
        model_revision="test-revision",
        dimension=1024,
        normalize_embeddings=True,
        max_sequence_length=8192,
    )


@pytest.fixture
def chunking_config():
    return ChunkingConfig(
        chunk_size=450,
        chunk_overlap=60,
        min_chunk_size=80,
        short_document_threshold=350,
    )


def test_valid_embedding_config(embedding_config):
    assert embedding_config.dimension == 1024
    assert embedding_config.normalize_embeddings is True


def test_embedding_config_is_immutable(embedding_config):
    with pytest.raises(ValidationError):
        embedding_config.dimension = 768


def test_rejects_invalid_embedding_dimension():
    with pytest.raises(ValidationError):
        EmbeddingConfig(
            model_name="test-model",
            model_revision="test-revision",
            dimension=0,
            max_sequence_length=8192,
        )


def test_valid_chunking_config(chunking_config):
    assert chunking_config.chunk_size == 450
    assert chunking_config.chunk_overlap == 60


def test_rejects_overlap_equal_to_chunk_size():
    with pytest.raises(ValidationError):
        ChunkingConfig(
            chunk_size=450,
            chunk_overlap=450,
            min_chunk_size=80,
            short_document_threshold=350,
        )


def test_rejects_overlap_greater_than_chunk_size():
    with pytest.raises(ValidationError):
        ChunkingConfig(
            chunk_size=450,
            chunk_overlap=500,
            min_chunk_size=80,
            short_document_threshold=350,
        )


def test_rejects_min_chunk_size_greater_than_chunk_size():
    with pytest.raises(ValidationError):
        ChunkingConfig(
            chunk_size=450,
            chunk_overlap=60,
            min_chunk_size=500,
            short_document_threshold=550,
        )


def test_rejects_short_threshold_below_minimum():
    with pytest.raises(ValidationError):
        ChunkingConfig(
            chunk_size=450,
            chunk_overlap=60,
            min_chunk_size=100,
            short_document_threshold=50,
        )


def test_valid_semantic_config(
    embedding_config,
    chunking_config,
):
    config = SemanticConfig(
        config_version="v1",
        embedding=embedding_config,
        chunking=chunking_config,
    )

    assert config.config_version == "v1"
    assert config.embedding.dimension == 1024
    assert config.chunking.chunk_size == 450


def test_semantic_config_is_immutable(
    embedding_config,
    chunking_config,
):
    config = SemanticConfig(
        config_version="v1",
        embedding=embedding_config,
        chunking=chunking_config,
    )

    with pytest.raises(ValidationError):
        config.config_version = "v2"