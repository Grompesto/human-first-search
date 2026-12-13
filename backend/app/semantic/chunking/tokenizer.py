from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TokenSpan:
    token_id: int
    start: int
    end: int


class Tokenizer(ABC):

    @abstractmethod
    def encode_with_offsets(self, text: str) -> list[TokenSpan]:
        """
        Tokenizes text and returns token IDs with character offsets.
        """
        raise NotImplementedError

    def iter_encode_with_offsets(
        self,
        text: str,
    ) -> Iterator[TokenSpan]:
        """
        Yields token spans incrementally.

        Default implementation preserves compatibility with
        existing tokenizers, but materializes all token spans.
        Concrete tokenizers should override this method to provide
        true streaming tokenization.
        """
        yield from self.encode_with_offsets(text)

    def count_tokens(self, text: str) -> int:
        """
        Returns the number of tokens in the text.
        """
        return sum(
            1
            for _ in self.iter_encode_with_offsets(text)
        )