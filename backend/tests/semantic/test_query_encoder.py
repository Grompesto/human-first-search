import numpy as np
import pytest
from unittest.mock import Mock

from app.semantic.config import EmbeddingConfig
from app.semantic.query_encoder import QueryEncoder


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
def mock_model():
    model = Mock()

    model.encode_query.return_value = np.array([
        [0.5, 0.5, 0.5, 0.5]
    ])

    model.encode.return_value = np.array([
        [0.5, 0.5, 0.5, 0.5]
    ])

    return model


@pytest.fixture
def query_encoder(embedding_config, mock_model):
    return QueryEncoder(
        model=mock_model,
        config=embedding_config,
        config_version="v1",
    )


def test_encode_query_success(query_encoder):
    result = query_encoder.encode("How does semantic search work?")

    assert result.raw_query == "How does semantic search work?"
    assert result.formatted_query == "How does semantic search work?"
    assert len(result.dense_vector) == 4
    assert result.embedding_metadata.model_name == (
        "Qwen/Qwen3-Embedding-0.6B"
    )


def test_encode_query_uses_encode_query_method(
    query_encoder,
    mock_model,
):
    query_encoder.encode("semantic search")

    mock_model.encode_query.assert_called_once()
    mock_model.encode.assert_not_called()


def test_encode_query_normalizes_whitespace(query_encoder):
    result = query_encoder.encode(
        "  semantic   search\n implementation  "
    )

    assert result.raw_query == "  semantic   search\n implementation  "
    assert result.formatted_query == "semantic search implementation"


def test_encode_query_rejects_empty_query(query_encoder):
    with pytest.raises(ValueError, match="Query cannot be empty"):
        query_encoder.encode("   ")


def test_encode_query_with_instruction(
    embedding_config,
    mock_model,
):
    config = embedding_config.model_copy(
        update={
            "query_instruction": (
                "Represent this query for retrieving relevant documents: "
            )
        }
    )

    encoder = QueryEncoder(
        model=mock_model,
        config=config,
        config_version="v1",
    )

    result = encoder.encode("semantic search")

    mock_model.encode.assert_called_once()
    mock_model.encode_query.assert_not_called()

    assert result.formatted_query == (
        "Represent this query for retrieving relevant documents: "
        "semantic search"
    )


def test_encode_query_rejects_multiple_embeddings(
    embedding_config,
    mock_model,
):
    mock_model.encode_query.return_value = np.array([
        [0.5, 0.5, 0.5, 0.5],
        [0.5, 0.5, 0.5, 0.5],
    ])

    encoder = QueryEncoder(
        model=mock_model,
        config=embedding_config,
        config_version="v1",
    )

    with pytest.raises(
        ValueError,
        match="Expected exactly one embedding",
    ):
        encoder.encode("semantic search")