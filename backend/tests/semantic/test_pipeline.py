from unittest.mock import Mock

import pytest

from app.semantic.pipeline import SemanticPipeline


@pytest.fixture
def pipeline():
    normalizer = Mock()
    document_builder = Mock()
    embedding_service = Mock()

    return SemanticPipeline(
        normalizer=normalizer,
        document_builder=document_builder,
        embedding_service=embedding_service,
    )


def test_process_document_calls_components_in_order(pipeline):
    raw_document = Mock()
    normalized_document = Mock()
    semantic_chunks = [Mock()]
    encoded_chunks = [Mock()]

    pipeline.normalizer.normalize.return_value = normalized_document
    pipeline.document_builder.build.return_value = semantic_chunks
    pipeline.embedding_service.encode_chunks.return_value = encoded_chunks

    result = pipeline.process_document(raw_document)

    pipeline.normalizer.normalize.assert_called_once_with(raw_document)
    pipeline.document_builder.build.assert_called_once_with(normalized_document)
    pipeline.embedding_service.encode_chunks.assert_called_once_with(semantic_chunks)

    assert result == encoded_chunks


def test_process_document_returns_empty_when_no_chunks(pipeline):
    pipeline.normalizer.normalize.return_value = Mock()
    pipeline.document_builder.build.return_value = []

    result = pipeline.process_document(Mock())

    assert result == []

    pipeline.embedding_service.encode_chunks.assert_not_called()


def test_iter_semantic_chunks_yields_chunks_from_all_documents(pipeline):
    documents = [Mock(), Mock()]

    normalized_documents = [Mock(), Mock()]

    chunks_a = [Mock(), Mock()]
    chunks_b = [Mock()]

    pipeline.normalizer.normalize.side_effect = normalized_documents

    pipeline.document_builder.iter_build.side_effect = [
        iter(chunks_a),
        iter(chunks_b),
    ]

    result = list(pipeline.iter_semantic_chunks(documents))

    assert result == [
        chunks_a[0],
        chunks_a[1],
        chunks_b[0],
    ]

    assert pipeline.normalizer.normalize.call_count == 2
    assert pipeline.document_builder.iter_build.call_count == 2


def test_iter_semantic_chunks_handles_empty_documents(pipeline):
    documents = [Mock(), Mock(), Mock()]

    pipeline.normalizer.normalize.side_effect = [
        Mock(),
        Mock(),
        Mock(),
    ]

    pipeline.document_builder.iter_build.side_effect = [
        iter([]),
        iter([Mock()]),
        iter([]),
    ]

    result = list(pipeline.iter_semantic_chunks(documents))

    assert len(result) == 1


def test_iter_semantic_chunks_handles_empty_input(pipeline):
    result = list(pipeline.iter_semantic_chunks([]))

    assert result == []

    pipeline.normalizer.normalize.assert_not_called()
    pipeline.document_builder.iter_build.assert_not_called()


def test_iter_process_documents_batches_chunks_across_documents():
    normalizer = Mock()
    document_builder = Mock()
    embedding_service = Mock()

    pipeline = SemanticPipeline(
        normalizer=normalizer,
        document_builder=document_builder,
        embedding_service=embedding_service,
        max_pending_chunks=3,
    )

    documents = [Mock(), Mock()]

    chunks_a = [Mock(), Mock()]
    chunks_b = [Mock(), Mock()]

    normalizer.normalize.side_effect = [
        Mock(),
        Mock(),
    ]

    document_builder.iter_build.side_effect = [
        iter(chunks_a),
        iter(chunks_b),
    ]

    embedding_service.encode_chunks.side_effect = [
        ["encoded_1", "encoded_2", "encoded_3"],
        ["encoded_4"],
    ]

    result = list(pipeline.iter_process_documents(documents))

    assert result == [
        "encoded_1",
        "encoded_2",
        "encoded_3",
        "encoded_4",
    ]

    assert embedding_service.encode_chunks.call_count == 2

    first_batch = embedding_service.encode_chunks.call_args_list[0].args[0]
    second_batch = embedding_service.encode_chunks.call_args_list[1].args[0]

    assert first_batch == [
        chunks_a[0],
        chunks_a[1],
        chunks_b[0],
    ]

    assert second_batch == [
        chunks_b[1],
    ]


def test_iter_process_documents_flushes_partial_batch(pipeline):
    documents = [Mock(), Mock()]

    chunks = [Mock(), Mock()]

    pipeline.max_pending_chunks = 3

    pipeline.normalizer.normalize.side_effect = [
        Mock(),
        Mock(),
    ]

    pipeline.document_builder.iter_build.side_effect = [
        iter([chunks[0]]),
        iter([chunks[1]]),
    ]

    pipeline.embedding_service.encode_chunks.return_value = [
        "encoded_1",
        "encoded_2",
    ]

    result = list(pipeline.iter_process_documents(documents))

    assert result == [
        "encoded_1",
        "encoded_2",
    ]

    pipeline.embedding_service.encode_chunks.assert_called_once_with(chunks)


def test_iter_process_documents_skips_empty_documents(pipeline):
    documents = [Mock(), Mock(), Mock()]

    chunks = [Mock()]

    pipeline.max_pending_chunks = 2

    pipeline.normalizer.normalize.side_effect = [
        Mock(),
        Mock(),
        Mock(),
    ]

    pipeline.document_builder.iter_build.side_effect = [
        iter([]),
        iter(chunks),
        iter([]),
    ]

    pipeline.embedding_service.encode_chunks.return_value = [
        "encoded_1",
    ]

    result = list(pipeline.iter_process_documents(documents))

    assert result == ["encoded_1"]

    pipeline.embedding_service.encode_chunks.assert_called_once_with(chunks)


def test_iter_process_documents_handles_empty_input(pipeline):
    result = list(pipeline.iter_process_documents([]))

    assert result == []

    pipeline.embedding_service.encode_chunks.assert_not_called()


def test_iter_process_documents_does_not_process_before_iteration(pipeline):
    documents = [Mock(), Mock()]

    pipeline.normalizer.normalize.side_effect = [
        Mock(),
        Mock(),
    ]

    pipeline.document_builder.iter_build.side_effect = [
        iter([Mock()]),
        iter([Mock()]),
    ]

    pipeline.max_pending_chunks = 32

    result = pipeline.iter_process_documents(documents)

    pipeline.normalizer.normalize.assert_not_called()
    pipeline.document_builder.iter_build.assert_not_called()
    pipeline.embedding_service.encode_chunks.assert_not_called()

    pipeline.embedding_service.encode_chunks.return_value = []

    assert list(result) == []

    assert pipeline.normalizer.normalize.call_count == 2
    assert pipeline.document_builder.iter_build.call_count == 2


def test_iter_process_documents_does_not_process_next_batch_ahead():
    normalizer = Mock()
    document_builder = Mock()
    embedding_service = Mock()

    pipeline = SemanticPipeline(
        normalizer=normalizer,
        document_builder=document_builder,
        embedding_service=embedding_service,
        max_pending_chunks=2,
    )

    documents = [Mock(), Mock(), Mock()]

    chunks_a = [Mock(), Mock()]
    chunks_b = [Mock()]
    chunks_c = [Mock()]

    normalizer.normalize.side_effect = [
        Mock(),
        Mock(),
        Mock(),
    ]

    document_builder.iter_build.side_effect = [
        iter(chunks_a),
        iter(chunks_b),
        iter(chunks_c),
    ]

    embedding_service.encode_chunks.side_effect = [
        ["encoded_1", "encoded_2"],
        ["encoded_3", "encoded_4"],
    ]

    result = pipeline.iter_process_documents(documents)

    assert normalizer.normalize.call_count == 0

    first = next(result)

    assert first == "encoded_1"

    assert normalizer.normalize.call_count == 1
    assert document_builder.iter_build.call_count == 1
    assert embedding_service.encode_chunks.call_count == 1

    second = next(result)

    assert second == "encoded_2"

    assert normalizer.normalize.call_count == 1

    third = next(result)

    assert third == "encoded_3"

    assert normalizer.normalize.call_count == 3
    assert embedding_service.encode_chunks.call_count == 2


def test_process_documents_processes_all_documents(pipeline):
    documents = [Mock(), Mock(), Mock()]

    pipeline.max_pending_chunks = 2

    chunks_a = [Mock()]
    chunks_b = [Mock(), Mock()]
    chunks_c = [Mock()]

    pipeline.normalizer.normalize.side_effect = [
        Mock(),
        Mock(),
        Mock(),
    ]

    pipeline.document_builder.iter_build.side_effect = [
        iter(chunks_a),
        iter(chunks_b),
        iter(chunks_c),
    ]

    pipeline.embedding_service.encode_chunks.side_effect = [
        ["encoded_1", "encoded_2"],
        ["encoded_3", "encoded_4"],
    ]

    result = pipeline.process_documents(documents)

    assert result == [
        "encoded_1",
        "encoded_2",
        "encoded_3",
        "encoded_4",
    ]

    assert pipeline.normalizer.normalize.call_count == 3
    assert pipeline.document_builder.iter_build.call_count == 3
    assert pipeline.embedding_service.encode_chunks.call_count == 2


def test_process_documents_returns_empty_for_empty_input(pipeline):
    result = pipeline.process_documents([])

    assert result == []

    pipeline.normalizer.normalize.assert_not_called()
    pipeline.document_builder.iter_build.assert_not_called()
    pipeline.embedding_service.encode_chunks.assert_not_called()


def test_process_documents_accepts_generator(pipeline):
    documents = (Mock() for _ in range(3))

    pipeline.normalizer.normalize.side_effect = [
        Mock(),
        Mock(),
        Mock(),
    ]

    pipeline.document_builder.iter_build.side_effect = [
        iter([Mock()]),
        iter([Mock()]),
        iter([Mock()]),
    ]

    pipeline.embedding_service.encode_chunks.side_effect = [
        ["encoded_1", "encoded_2", "encoded_3"],
    ]

    result = pipeline.process_documents(documents)

    assert len(result) == 3

    assert pipeline.normalizer.normalize.call_count == 3


def test_pipeline_rejects_zero_batch_size():
    with pytest.raises(ValueError):
        SemanticPipeline(
            normalizer=Mock(),
            document_builder=Mock(),
            embedding_service=Mock(),
            max_pending_chunks=0,
        )


def test_pipeline_rejects_negative_batch_size():
    with pytest.raises(ValueError):
        SemanticPipeline(
            normalizer=Mock(),
            document_builder=Mock(),
            embedding_service=Mock(),
            max_pending_chunks=-1,
        )