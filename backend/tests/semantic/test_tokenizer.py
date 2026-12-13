import pytest

from app.semantic.chunking.tokenizer import TokenSpan, Tokenizer


class MockTokenizer(Tokenizer):

    def encode_with_offsets(self, text: str) -> list[TokenSpan]:
        if not text:
            return []

        return [
            TokenSpan(token_id=1, start=0, end=8),
            TokenSpan(token_id=2, start=9, end=15),
        ]


class StreamingMockTokenizer(Tokenizer):

    def encode_with_offsets(self, text: str) -> list[TokenSpan]:
        return list(self.iter_encode_with_offsets(text))

    def iter_encode_with_offsets(self, text: str):
        if not text:
            return

        yield TokenSpan(token_id=1, start=0, end=8)
        yield TokenSpan(token_id=2, start=9, end=15)


def test_token_span_creation():
    span = TokenSpan(
        token_id=1,
        start=0,
        end=8,
    )

    assert span.token_id == 1
    assert span.start == 0
    assert span.end == 8


def test_token_span_is_immutable():
    span = TokenSpan(
        token_id=1,
        start=0,
        end=8,
    )

    with pytest.raises(AttributeError):
        span.start = 5


def test_count_tokens():
    tokenizer = MockTokenizer()

    result = tokenizer.count_tokens("Semantic search")

    assert result == 2


def test_count_tokens_empty_text():
    tokenizer = MockTokenizer()

    assert tokenizer.count_tokens("") == 0


def test_tokenizer_is_abstract():
    with pytest.raises(TypeError):
        Tokenizer()


def test_iter_encode_with_offsets():
    tokenizer = MockTokenizer()

    result = list(
        tokenizer.iter_encode_with_offsets("Semantic search")
    )

    assert len(result) == 2
    assert result[0].token_id == 1
    assert result[1].token_id == 2


def test_streaming_tokenizer_yields_tokens_incrementally():
    tokenizer = StreamingMockTokenizer()

    result = tokenizer.iter_encode_with_offsets("Semantic search")

    assert iter(result) is result
    assert next(result).token_id == 1
    assert next(result).token_id == 2

    with pytest.raises(StopIteration):
        next(result)


def test_streaming_tokenizer_count_tokens():
    tokenizer = StreamingMockTokenizer()

    assert tokenizer.count_tokens("Semantic search") == 2
