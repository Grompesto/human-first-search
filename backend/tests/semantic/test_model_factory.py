from unittest.mock import Mock, patch

import pytest

from app.semantic.config import EmbeddingConfig
from app.semantic.model_factory import EmbeddingModelFactory


@pytest.fixture
def config():
    return EmbeddingConfig(
        model_name="test/model",
        model_revision="test-revision",
        dimension=4,
        normalize_embeddings=True,
        max_sequence_length=128,
        trust_remote_code=False,
    )


def test_load_model_with_correct_configuration(config):
    model = Mock()
    model.get_embedding_dimension.return_value = 4
    model.max_seq_length = 512

    with patch(
        "sentence_transformers.SentenceTransformer",
        return_value=model,
    ) as model_loader:

        result = EmbeddingModelFactory.load(config)

    assert result is model

    model_loader.assert_called_once_with(
        "test/model",
        revision="test-revision",
        trust_remote_code=False,
        truncate_dim=4,
    )

    assert model.max_seq_length == 128


def test_load_model_with_custom_device(config):
    model = Mock()
    model.get_embedding_dimension.return_value = 4
    model.max_seq_length = 512

    with patch(
        "sentence_transformers.SentenceTransformer",
        return_value=model,
    ) as model_loader:

        EmbeddingModelFactory.load(
            config,
            device="cuda",
        )

    assert model_loader.call_args.kwargs["device"] == "cuda"


def test_rejects_wrong_embedding_dimension(config):
    model = Mock()
    model.get_embedding_dimension.return_value = 768
    model.max_seq_length = 512

    with pytest.raises(ValueError, match="dimension mismatch"):
        EmbeddingModelFactory._validate_model(model, config)


def test_rejects_excessive_sequence_length(config):
    model = Mock()
    model.get_embedding_dimension.return_value = 4
    model.max_seq_length = 64

    with pytest.raises(ValueError, match="exceeds"):
        EmbeddingModelFactory._validate_model(model, config)


def test_rejects_missing_max_sequence_length(config):
    model = Mock()
    model.get_embedding_dimension.return_value = 4
    model.max_seq_length = None

    with pytest.raises(ValueError, match="does not expose"):
        EmbeddingModelFactory._validate_model(model, config)