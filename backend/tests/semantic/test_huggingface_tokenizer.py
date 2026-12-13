import pytest

from app.semantic.chunking.huggingface_tokenizer import HuggingFaceTokenizer


@pytest.fixture(scope="module")
def tokenizer():
    return HuggingFaceTokenizer(
        model_name="Qwen/Qwen3-Embedding-0.6B",
    )


def test_tokenizer_returns_token_spans(tokenizer):
    spans = tokenizer.encode_with_offsets("Semantic search")

    assert len(spans) > 0

    for span in spans:
        assert span.token_id >= 0
        assert span.start >= 0
        assert span.end > span.start


def test_token_offsets_are_within_text(tokenizer):
    text = "Human-first Search"
    spans = tokenizer.encode_with_offsets(text)

    for span in spans:
        assert span.end <= len(text)


def test_token_offsets_extract_text(tokenizer):
    text = "Semantic search"
    spans = tokenizer.encode_with_offsets(text)

    for span in spans:
        token_text = text[span.start:span.end]
        assert token_text


def test_empty_text_returns_empty_list(tokenizer):
    assert tokenizer.encode_with_offsets("") == []


def test_count_tokens(tokenizer):
    assert tokenizer.count_tokens("Semantic search") > 0


def test_unicode_text(tokenizer):
    text = "Wyszukiwanie semantyczne — пошук інформації"

    spans = tokenizer.encode_with_offsets(text)

    assert len(spans) > 0

    for span in spans:
        assert 0 <= span.start < span.end <= len(text)


def test_punctuation_and_numbers(tokenizer):
    text = "Search: 2026, AI, API integration!"

    spans = tokenizer.encode_with_offsets(text)

    assert len(spans) > 0

    for span in spans:
        assert text[span.start:span.end]