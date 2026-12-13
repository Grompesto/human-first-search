import numpy as np
import pytest
from unittest.mock import Mock

from app.semantic.config import EmbeddingConfig
from app.semantic.embedding_service import EmbeddingService
from app.semantic.schemas.chunks import SemanticChunk


@pytest.fixture
def embedding_config():
    return EmbeddingConfig(
        model_name="Qwen/Qwen3-Embedding-0.6B",
        model_revision="test-revision",
        dimension=4,
        normalize_embeddings=True,
        max_sequence_length=8192,
        trust_remote_code=False,
    )


@pytest.fixture
def semantic_chunk():
    return SemanticChunk(
        chunk_id="chunk-1",
        page_id="page-1",
        url="https://example.com",
        title="Example",
        heading_path=[],
        chunk_index=0,
        total_chunks=1,
        clean_text="Example content",
        embedding_text="Example\n\nExample content",
        token_count=4,
        is_short_doc=True,
        metadata={},
    )


@pytest.fixture
def mock_model():
    model = Mock()

    vector = np.array([0.5, 0.5, 0.5, 0.5])

    model.encode_document.return_value = np.array([
        vector
    ])

    return model
def test_encode_chunks_returns_encoded_chunks(
    embedding_config,
    semantic_chunk,
    mock_model,
):
    service = EmbeddingService(
        model=mock_model,
        config=embedding_config,
        config_version="v1",
    )

    result = service.encode_chunks([semantic_chunk])

    assert len(result) == 1
    assert result[0].chunk == semantic_chunk
    assert len(result[0].dense_vector) == 4
    assert result[0].embedding_metadata.model_name == (
        "Qwen/Qwen3-Embedding-0.6B"
    )

def test_encode_chunks_returns_normalized_vectors(
    embedding_config,
    semantic_chunk,
    mock_model,
):
    service = EmbeddingService(
        model=mock_model,
        config=embedding_config,
        config_version="v1",
    )

    result = service.encode_chunks([semantic_chunk])

    vector = result[0].dense_vector

    norm = sum(value ** 2 for value in vector) ** 0.5

    assert abs(norm - 1.0) < 1e-3

def test_encode_chunks_returns_empty_list(
    embedding_config,
    mock_model,
):
    service = EmbeddingService(
        model=mock_model,
        config=embedding_config,
        config_version="v1",
    )

    result = service.encode_chunks([])

    assert result == []
    mock_model.encode_document.assert_not_called()

def test_encode_chunks_raises_on_wrong_embedding_count(
    embedding_config,
    semantic_chunk,
    mock_model,
):
    mock_model.encode_document.return_value = np.array([])

    service = EmbeddingService(
        model=mock_model,
        config=embedding_config,
        config_version="v1",
    )

    with pytest.raises(ValueError):
        service.encode_chunks([semantic_chunk])

def test_encode_chunks_uses_document_instruction(
    embedding_config,
    semantic_chunk,
):
    model = Mock()

    model.encode.return_value = np.array([
        [0.5, 0.5, 0.5, 0.5]
    ])

    config = embedding_config.model_copy(
        update={"document_instruction": "Represent this document:"}
    )

    service = EmbeddingService(
        model=model,
        config=config,
        config_version="v1",
    )

    result = service.encode_chunks([semantic_chunk])

    model.encode.assert_called_once()
    model.encode_document.assert_not_called()

    assert len(result) == 1