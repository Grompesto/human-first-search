import pytest
from pydantic import ValidationError

from app.semantic.schemas import RawCrawledDocument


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
    "fetched_at": "2026-11-15T12:00:00Z",
    "http_status": 200,
    "content_type": "text/html",
    "depth": 0,
    "requested_urls": [
        "https://example.com/article"
    ],
}


def test_valid_document_creation():
    document = RawCrawledDocument(**VALID_DOCUMENT)

    assert document.page_id == VALID_DOCUMENT["page_id"]
    assert document.url == VALID_DOCUMENT["url"]
    assert document.title == VALID_DOCUMENT["title"]
    assert document.text == VALID_DOCUMENT["text"]
    assert document.schema_version == 1


def test_document_accepts_nullable_fields():
    data = {
        **VALID_DOCUMENT,
        "language": None,
        "fetched_at": None,
    }

    document = RawCrawledDocument(**data)

    assert document.language is None
    assert document.fetched_at is None


def test_document_rejects_missing_required_field():
    data = VALID_DOCUMENT.copy()
    del data["page_id"]

    with pytest.raises(ValidationError):
        RawCrawledDocument(**data)


@pytest.mark.parametrize(
    "field",
    ["page_id", "text_hash"],
)
def test_document_rejects_invalid_hash(field):
    data = {
        **VALID_DOCUMENT,
        field: "invalid-hash",
    }

    with pytest.raises(ValidationError):
        RawCrawledDocument(**data)


def test_document_rejects_unsupported_schema_version():
    data = {
        **VALID_DOCUMENT,
        "schema_version": 2,
    }

    with pytest.raises(ValidationError):
        RawCrawledDocument(**data)


@pytest.mark.parametrize(
    "url",
    [
        "example.com",
        "ftp://example.com/article",
        "https://example.com/article#section",
    ],
)
def test_document_rejects_invalid_url(url):
    data = {
        **VALID_DOCUMENT,
        "url": url,
    }

    with pytest.raises(ValidationError):
        RawCrawledDocument(**data)


@pytest.mark.parametrize(
    "text_source",
    ["header", "footer", "unknown"],
)
def test_document_rejects_invalid_text_source(text_source):
    data = {
        **VALID_DOCUMENT,
        "text_source": text_source,
    }

    with pytest.raises(ValidationError):
        RawCrawledDocument(**data)


@pytest.mark.parametrize(
    "fetched_at",
    [
        "2026-11-15",
        "not-a-date",
        "2026-11-15T12:00:00+01:00",
    ],
)
def test_document_rejects_invalid_fetched_at(fetched_at):
    data = {
        **VALID_DOCUMENT,
        "fetched_at": fetched_at,
    }

    with pytest.raises(ValidationError):
        RawCrawledDocument(**data)


def test_document_rejects_invalid_http_status():
    data = {
        **VALID_DOCUMENT,
        "http_status": 99,
    }

    with pytest.raises(ValidationError):
        RawCrawledDocument(**data)


def test_document_rejects_negative_depth():
    data = {
        **VALID_DOCUMENT,
        "depth": -1,
    }

    with pytest.raises(ValidationError):
        RawCrawledDocument(**data)


def test_document_rejects_empty_requested_urls():
    data = {
        **VALID_DOCUMENT,
        "requested_urls": [],
    }

    with pytest.raises(ValidationError):
        RawCrawledDocument(**data)


def test_document_rejects_extra_fields():
    data = {
        **VALID_DOCUMENT,
        "unexpected_field": "unexpected",
    }

    with pytest.raises(ValidationError):
        RawCrawledDocument(**data)


def test_document_is_immutable():
    document = RawCrawledDocument(**VALID_DOCUMENT)

    with pytest.raises(ValidationError):
        document.title = "Changed title"