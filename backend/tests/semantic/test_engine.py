from unittest.mock import Mock, patch

import pytest

from app.semantic.engine import SemanticEngine
from app.semantic.config import EmbeddingConfig, ChunkingConfig
from app.semantic.io.jsonl_reader import JsonlReadError
import json
from app.semantic.io.jsonl_reader import JsonlReader

@pytest.fixture
def embedding_config():
    return EmbeddingConfig(
        model_name="test/model",
        model_revision="test-revision",
        dimension=4,
        normalize_embeddings=True,
        max_sequence_length=128,
        trust_remote_code=False,
    )


@pytest.fixture
def chunking_config():
    return ChunkingConfig(
        chunk_size=100,
        chunk_overlap=20,
        min_chunk_size=20,
        short_document_threshold=50,
    )


@pytest.fixture
def tokenizer():
    return Mock()


def test_engine_initializes_components(
    embedding_config,
    chunking_config,
    tokenizer,
):
    model = Mock()

    with patch(
        "app.semantic.engine.EmbeddingModelFactory.load",
        return_value=model,
    ):

        engine = SemanticEngine.from_config(
            embedding_config=embedding_config,
            chunking_config=chunking_config,
            tokenizer=tokenizer,
            config_version="v1",
        )

    assert isinstance(engine, SemanticEngine)
    assert engine.model is model
    assert engine.pipeline is not None
    assert engine.embedding_service is not None
    assert engine.query_encoder is not None


def test_engine_uses_shared_model(
    embedding_config,
    chunking_config,
    tokenizer,
):
    model = Mock()

    with patch(
        "app.semantic.engine.EmbeddingModelFactory.load",
        return_value=model,
    ):

        engine = SemanticEngine.from_config(
            embedding_config=embedding_config,
            chunking_config=chunking_config,
            tokenizer=tokenizer,
            config_version="v1",
        )

    assert engine.embedding_service.model is model
    assert engine.query_encoder.model is model


def test_engine_validates_embedding_compatibility(
    embedding_config,
    chunking_config,
    tokenizer,
):
    model = Mock()

    with patch(
        "app.semantic.engine.EmbeddingModelFactory.load",
        return_value=model,
    ):

        engine = SemanticEngine.from_config(
            embedding_config=embedding_config,
            chunking_config=chunking_config,
            tokenizer=tokenizer,
            config_version="v1",
        )

    engine.validate_compatibility()


def test_engine_rejects_empty_config_version(
    embedding_config,
    chunking_config,
    tokenizer,
):
    with pytest.raises(ValueError, match="config_version"):

        SemanticEngine.from_config(
            embedding_config=embedding_config,
            chunking_config=chunking_config,
            tokenizer=tokenizer,
            config_version=" ",
        )


def test_engine_encodes_query(
    embedding_config,
    chunking_config,
    tokenizer,
):
    model = Mock()

    with patch(
        "app.semantic.engine.EmbeddingModelFactory.load",
        return_value=model,
    ):

        engine = SemanticEngine.from_config(
            embedding_config=embedding_config,
            chunking_config=chunking_config,
            tokenizer=tokenizer,
            config_version="v1",
        )

    expected_result = Mock()
    engine.query_encoder.encode = Mock(return_value=expected_result)

    result = engine.encode_query("test query")

    assert result is expected_result
    engine.query_encoder.encode.assert_called_once_with("test query")


def test_engine_processes_document(
    embedding_config,
    chunking_config,
    tokenizer,
):
    model = Mock()

    with patch(
        "app.semantic.engine.EmbeddingModelFactory.load",
        return_value=model,
    ):

        engine = SemanticEngine.from_config(
            embedding_config=embedding_config,
            chunking_config=chunking_config,
            tokenizer=tokenizer,
            config_version="v1",
        )

    document = Mock()
    expected_result = [Mock()]

    engine.pipeline.process_document = Mock(
        return_value=expected_result
    )

    result = engine.process_document(document)

    assert result == expected_result

def test_engine_iter_processes_documents(
    embedding_config,
    chunking_config,
    tokenizer,
):
    model = Mock()

    with patch(
        "app.semantic.engine.EmbeddingModelFactory.load",
        return_value=model,
    ):
        engine = SemanticEngine.from_config(
            embedding_config=embedding_config,
            chunking_config=chunking_config,
            tokenizer=tokenizer,
            config_version="v1",
        )

    documents = [Mock(), Mock()]

    expected_results = [Mock(), Mock()]

    engine.pipeline.iter_process_documents = Mock(
        return_value=iter(expected_results)
    )

    result = list(engine.iter_process_documents(documents))

    assert result == expected_results

    engine.pipeline.iter_process_documents.assert_called_once_with(
        documents
    )

def test_engine_iter_processes_jsonl(
    embedding_config,
    chunking_config,
    tokenizer,
    tmp_path,
):

    document_data = {
        "schema_version": 1,
        "extractor_version": "semantic-text-v1",
        "url_normalization_version": "lexbor-url-v1",
        "page_id": "sha256:" + "a" * 64,
        "url": "https://example.com/article",
        "title": "Example Article",
        "text": "This is an example article.",
        "text_source": "main",
        "text_hash": "sha256:" + "b" * 64,
        "language": None,
        "fetched_at": None,
        "http_status": 200,
        "content_type": "text/html",
        "depth": 0,
        "requested_urls": [
            "https://example.com/article"
        ],
    }

    file_path = tmp_path / "corpus.jsonl"

    with file_path.open("w", encoding="utf-8") as file:
        file.write(json.dumps(document_data) + "\n")

    model = Mock()

    with patch(
        "app.semantic.engine.EmbeddingModelFactory.load",
        return_value=model,
    ):
        engine = SemanticEngine.from_config(
            embedding_config=embedding_config,
            chunking_config=chunking_config,
            tokenizer=tokenizer,
            config_version="v1",
        )

    expected_results = [Mock(), Mock()]

    engine.pipeline.iter_process_documents = Mock(
        return_value=iter(expected_results)
    )

    reader = JsonlReader()

    result = list(
        engine.iter_process_jsonl(
            file_path,
            reader=reader,
        )
    )

    assert result == expected_results

    engine.pipeline.iter_process_documents.assert_called_once()

    assert reader.blank_lines_skipped == 0

def test_engine_propagates_jsonl_read_errors(
    embedding_config,
    chunking_config,
    tokenizer,
    tmp_path,
):

    file_path = tmp_path / "invalid.jsonl"
    file_path.write_text('{"invalid": json}\n', encoding="utf-8")

    model = Mock()

    with patch(
        "app.semantic.engine.EmbeddingModelFactory.load",
        return_value=model,
    ):
        engine = SemanticEngine.from_config(
            embedding_config=embedding_config,
            chunking_config=chunking_config,
            tokenizer=tokenizer,
            config_version="v1",
        )

    with pytest.raises(JsonlReadError):
        list(engine.iter_process_jsonl(file_path))