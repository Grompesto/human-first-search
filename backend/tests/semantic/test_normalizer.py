import pytest

from app.semantic.normalizer import DocumentNormalizer
from app.semantic.schemas.documents import RawCrawledDocument


@pytest.fixture
def raw_document():
    return RawCrawledDocument(
        schema_version=1,
        extractor_version="semantic-text-v1",
        url_normalization_version="lexbor-url-v1",
        page_id="sha256:" + "a" * 64,
        url="https://example.com/article",
        title="   Example     Article   ",
        text=(
            "Introduction.\r\n"
            "\r\n"
            "\r\n"
            "This    is    an example.\n"
            "\n"
            "Another paragraph."
        ),
        text_source="main",
        text_hash="sha256:" + "b" * 64,
        language="en",
        fetched_at="2026-11-15T12:00:00Z",
        http_status=200,
        content_type="text/html",
        depth=1,
        requested_urls=["https://example.com/article"],
    )


def test_normalize_title(raw_document):
    result = DocumentNormalizer.normalize_title(
        raw_document.title
    )

    assert result == "Example Article"


def test_normalize_text(raw_document):
    result = DocumentNormalizer.normalize_text(
        raw_document.text
    )

    assert result == (
        "Introduction.\n\n"
        "This is an example.\n\n"
        "Another paragraph."
    )


def test_normalize_document(raw_document):
    normalizer = DocumentNormalizer()

    result = normalizer.normalize(raw_document)

    assert result.page_id == raw_document.page_id
    assert result.url == raw_document.url
    assert result.title == "Example Article"
    assert result.language == "en"
    assert result.text_source == "main"


def test_original_text_hash_is_preserved(raw_document):
    normalizer = DocumentNormalizer()

    result = normalizer.normalize(raw_document)

    assert result.text_hash == raw_document.text_hash


def test_metadata_is_preserved(raw_document):
    normalizer = DocumentNormalizer()

    result = normalizer.normalize(raw_document)

    assert result.metadata["http_status"] == 200
    assert result.metadata["depth"] == 1
    assert result.metadata["fetched_at"] == raw_document.fetched_at


def test_normalization_does_not_modify_original_document(raw_document):
    original_text = raw_document.text
    original_title = raw_document.title

    normalizer = DocumentNormalizer()
    normalizer.normalize(raw_document)

    assert raw_document.text == original_text
    assert raw_document.title == original_title


def test_empty_text_after_normalization_is_rejected(raw_document):
    raw_document = raw_document.model_copy(
        update={"text": " \n \n "}
    )

    normalizer = DocumentNormalizer()

    with pytest.raises(ValueError):
        normalizer.normalize(raw_document)


def test_normalize_empty_title():
    result = DocumentNormalizer.normalize_title("   ")

    assert result == ""


def test_normalize_unicode_text():
    text = "  Привіт    світ! \n\n  Hello   world!  "

    result = DocumentNormalizer.normalize_text(text)

    assert result == "Привіт світ!\n\nHello world!"


def test_normalization_is_deterministic(raw_document):
    normalizer = DocumentNormalizer()

    first = normalizer.normalize(raw_document)
    second = normalizer.normalize(raw_document)

    assert first == second