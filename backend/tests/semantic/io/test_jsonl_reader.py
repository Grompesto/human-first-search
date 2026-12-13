import json

import pytest

from pydantic import ValidationError

from app.semantic.io.jsonl_reader import (
    JsonlReader,
    JsonlReadError,
)


VALID_DOCUMENT = {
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
    "fetched_at": "2026-01-01T12:00:00Z",
    "http_status": 200,
    "content_type": "text/html",
    "depth": 0,
    "requested_urls": [
        "https://example.com/article"
    ],
}


def write_jsonl(path, records):
    with path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False))
            file.write("\n")


def test_read_single_document(tmp_path):
    file_path = tmp_path / "corpus.jsonl"

    write_jsonl(file_path, [VALID_DOCUMENT])

    reader = JsonlReader()

    documents = list(reader.read(file_path))

    assert len(documents) == 1
    assert documents[0].page_id == VALID_DOCUMENT["page_id"]


def test_read_multiple_documents(tmp_path):
    file_path = tmp_path / "corpus.jsonl"

    second_document = {
        **VALID_DOCUMENT,
        "page_id": "sha256:" + "c" * 64,
    }

    write_jsonl(
        file_path,
        [VALID_DOCUMENT, second_document],
    )

    reader = JsonlReader()

    documents = list(reader.read(file_path))

    assert len(documents) == 2


def test_skip_blank_lines(tmp_path):
    file_path = tmp_path / "corpus.jsonl"

    with file_path.open("w", encoding="utf-8") as file:
        file.write("\n")
        file.write(json.dumps(VALID_DOCUMENT) + "\n")
        file.write("   \n")

    reader = JsonlReader()

    documents = list(reader.read(file_path))

    assert len(documents) == 1
    assert reader.blank_lines_skipped == 2


def test_invalid_json_raises_error(tmp_path):
    file_path = tmp_path / "corpus.jsonl"

    with file_path.open("w", encoding="utf-8") as file:
        file.write('{"invalid": json}\n')

    reader = JsonlReader()

    with pytest.raises(JsonlReadError) as exc_info:
        list(reader.read(file_path))

    assert exc_info.value.line_number == 1


def test_invalid_document_schema_raises_error(tmp_path):
    file_path = tmp_path / "corpus.jsonl"

    invalid_document = {
        **VALID_DOCUMENT,
        "schema_version": 2,
    }

    write_jsonl(file_path, [invalid_document])

    reader = JsonlReader()

    with pytest.raises(JsonlReadError) as exc_info:
        list(reader.read(file_path))

    assert exc_info.value.line_number == 1


def test_error_reports_correct_line_number(tmp_path):
    file_path = tmp_path / "corpus.jsonl"

    with file_path.open("w", encoding="utf-8") as file:
        file.write(json.dumps(VALID_DOCUMENT) + "\n")
        file.write('{"invalid": json}\n')

    reader = JsonlReader()

    with pytest.raises(JsonlReadError) as exc_info:
        list(reader.read(file_path))

    assert exc_info.value.line_number == 2


def test_unicode_content_is_preserved(tmp_path):
    file_path = tmp_path / "corpus.jsonl"

    document = {
        **VALID_DOCUMENT,
        "title": "Тестова сторінка",
        "text": "Український текст. Polski tekst. English text.",
    }

    write_jsonl(file_path, [document])

    reader = JsonlReader()

    documents = list(reader.read(file_path))

    assert documents[0].title == "Тестова сторінка"
    assert documents[0].text == document["text"]


def test_reader_returns_iterator(tmp_path):
    file_path = tmp_path / "corpus.jsonl"

    write_jsonl(file_path, [VALID_DOCUMENT])

    reader = JsonlReader()

    result = reader.read(file_path)

    assert iter(result) is result


def test_missing_file_raises_error(tmp_path):
    file_path = tmp_path / "missing.jsonl"

    reader = JsonlReader()

    with pytest.raises(FileNotFoundError):
        list(reader.read(file_path))