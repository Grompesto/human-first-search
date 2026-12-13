import pytest

from pydantic import ValidationError

from app.semantic.schemas.normalized import NormalizedDocument


VALID_DOCUMENT = {
    "page_id": "sha256:" + "a" * 64,
    "url": "https://example.com/article",
    "title": "Example Article",
    "text": "This is normalized text.",
    "language": "en",
    "text_source": "main",
    "text_hash": "sha256:" + "b" * 64,
    "extractor_version": "semantic-text-v1",
}


def test_valid_normalized_document():
    document = NormalizedDocument(**VALID_DOCUMENT)

    assert document.page_id == VALID_DOCUMENT["page_id"]
    assert document.title == "Example Article"
    assert document.text == "This is normalized text."


def test_metadata_defaults_to_empty_dict():
    document = NormalizedDocument(**VALID_DOCUMENT)

    assert document.metadata == {}


def test_nullable_language():
    data = VALID_DOCUMENT.copy()
    data["language"] = None

    document = NormalizedDocument(**data)

    assert document.language is None


def test_empty_title_is_allowed():
    data = VALID_DOCUMENT.copy()
    data["title"] = ""

    document = NormalizedDocument(**data)

    assert document.title == ""


def test_empty_text_is_rejected():
    data = VALID_DOCUMENT.copy()
    data["text"] = ""

    with pytest.raises(ValidationError):
        NormalizedDocument(**data)


def test_invalid_text_source_is_rejected():
    data = VALID_DOCUMENT.copy()
    data["text_source"] = "header"

    with pytest.raises(ValidationError):
        NormalizedDocument(**data)


def test_extra_fields_are_rejected():
    data = VALID_DOCUMENT.copy()
    data["unknown_field"] = "unexpected"

    with pytest.raises(ValidationError):
        NormalizedDocument(**data)


def test_document_is_immutable():
    document = NormalizedDocument(**VALID_DOCUMENT)

    with pytest.raises(ValidationError):
        document.title = "Changed title"