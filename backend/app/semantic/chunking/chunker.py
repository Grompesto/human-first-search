import re
from bisect import bisect_left
from app.semantic.chunking.tokenizer import Tokenizer, TokenSpan
from collections.abc import Iterator
from collections import deque

class Chunker:
    def __init__(self, tokenizer: Tokenizer):
        self.tokenizer = tokenizer

    @staticmethod
    def _extract_chunk(
        text: str,
        spans: list[TokenSpan],
        start_index: int,
        end_index: int,
    ) -> str:
        if start_index >= end_index:
            return ""

        start_char = spans[start_index].start
        end_char = spans[end_index - 1].end

        return text[start_char:end_char].strip()

    @staticmethod
    def split_into_paragraphs(text: str) -> list[str]:
        return [
            paragraph.strip()
            for paragraph in re.split(r"\n\s*\n", text)
            if paragraph.strip()
        ]

    @staticmethod
    def split_into_sentences(text: str) -> list[str]:
        return [
            sentence.strip()
            for sentence in re.split(r"(?<=[.!?])\s+", text.strip())
            if sentence.strip()
        ]

    def merge_segments(
        self,
        segments: list[str],
        max_tokens: int,
    ) -> list[str]:
        if max_tokens <= 0:
            raise ValueError("max_tokens must be greater than zero")

        merged = []
        current_segments = []

        for segment in segments:
            segment = segment.strip()

            if not segment:
                continue

            candidate = " ".join(current_segments + [segment])

            if (
                current_segments
                and self.tokenizer.count_tokens(candidate) > max_tokens
            ):
                merged.append(" ".join(current_segments))
                current_segments = [segment]
            else:
                current_segments.append(segment)

        if current_segments:
            merged.append(" ".join(current_segments))

        return merged

    def split_by_tokens(
        self,
        text: str,
        max_tokens: int,
    ) -> list[str]:
        if max_tokens <= 0:
            raise ValueError("max_tokens must be greater than zero")

        spans = self.tokenizer.encode_with_offsets(text)

        if not spans:
            return []

        chunks = []

        for start in range(0, len(spans), max_tokens):
            end = min(start + max_tokens, len(spans))

            chunk = self._extract_chunk(
                text,
                spans,
                start,
                end,
            )

            if chunk:
                chunks.append(chunk)

        return chunks

    def split_long_segments(
        self,
        segments: list[str],
        max_tokens: int,
    ) -> list[str]:
        if max_tokens <= 0:
            raise ValueError("max_tokens must be greater than zero")

        result = []

        for segment in segments:
            segment = segment.strip()

            if not segment:
                continue

            if self.tokenizer.count_tokens(segment) <= max_tokens:
                result.append(segment)
            else:
                result.extend(
                    self.split_by_tokens(segment, max_tokens)
                )

        return result

    def add_overlap(
        self,
        text: str,
        max_tokens: int,
        overlap_tokens: int,
    ) -> list[str]:
        if max_tokens <= 0:
            raise ValueError("max_tokens must be greater than zero")

        if overlap_tokens < 0 or overlap_tokens >= max_tokens:
            raise ValueError(
                "overlap_tokens must be between zero and max_tokens"
            )

        spans = self.tokenizer.encode_with_offsets(text)

        if not spans:
            return []

        chunks = []
        step = max_tokens - overlap_tokens

        for start in range(0, len(spans), step):
            end = min(start + max_tokens, len(spans))

            chunk = self._extract_chunk(
                text,
                spans,
                start,
                end,
            )

            if chunk:
                chunks.append(chunk)

            if end == len(spans):
                break

        return chunks

    def merge_small_chunks(
        self,
        chunks: list[str],
        min_chunk_size: int,
        max_chunk_size: int,
    ) -> list[str]:
        if min_chunk_size <= 0 or max_chunk_size <= 0:
            raise ValueError("Chunk sizes must be greater than zero")

        if min_chunk_size > max_chunk_size:
            raise ValueError(
                "min_chunk_size cannot exceed max_chunk_size"
            )

        if len(chunks) < 2:
            return chunks.copy()

        result = chunks.copy()

        if self.tokenizer.count_tokens(result[-1]) >= min_chunk_size:
            return result

        candidate = f"{result[-2]} {result[-1]}"

        if self.tokenizer.count_tokens(candidate) <= max_chunk_size:
            result[-2] = candidate
            result.pop()

        return result

    @staticmethod
    def _get_preferred_boundaries(
        text: str,
        spans: list[TokenSpan],
    ) -> set[int]:
        boundaries = {len(spans)}

        token_starts = [span.start for span in spans]

        def add_boundary(char_position: int):
            index = bisect_left(token_starts, char_position)

            if index < len(spans):
                boundaries.add(index)

        for match in re.finditer(r"(?<=[.!?])[ \t]+", text):
            add_boundary(match.end())

        for match in re.finditer(r"\n[ \t]*\n+", text):
            add_boundary(match.end())

        return boundaries

    def iter_chunks(
        self,
        text: str,
        chunk_size: int,
        chunk_overlap: int,
        min_chunk_size: int,
        short_document_threshold: int = 350,
    ) -> Iterator[str]:

        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero")

        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError(
                "chunk_overlap must be between zero and chunk_size"
            )

        if min_chunk_size <= 0 or min_chunk_size > chunk_size:
            raise ValueError(
                "min_chunk_size must be between zero and chunk_size"
            )

        if short_document_threshold <= 0:
            raise ValueError(
                "short_document_threshold must be greater than zero"
            )

        text = text.strip()

        if not text:
            return

        token_iterator = iter(
            self.tokenizer.iter_encode_with_offsets(text)
        )

        buffer = deque()
        exhausted = False

        buffer_limit = chunk_size + 1

        def fill_buffer():
            nonlocal exhausted

            while len(buffer) < buffer_limit and not exhausted:
                try:
                    buffer.append(next(token_iterator))
                except StopIteration:
                    exhausted = True

        fill_buffer()

        if not buffer:
            return

        effective_short_threshold = min(
            short_document_threshold,
            chunk_size,
        )

        if exhausted and len(buffer) <= effective_short_threshold:
            yield text
            return

        while True:
            fill_buffer()

            if not buffer:
                break

            spans = list(buffer)


            max_end = min(chunk_size, len(spans))

            preferred_boundaries = [
                index
                for index in range(1, max_end + 1)
                if index < len(spans)
                and self._is_preferred_boundary(
                    text,
                    spans[index - 1],
                    spans[index],
                )
            ]

            if preferred_boundaries:
                end = preferred_boundaries[-1]
            else:
                end = max_end

            start_char = spans[0].start
            end_char = spans[end - 1].end

            chunk = text[start_char:end_char].strip()

            if chunk:
                yield chunk

            if exhausted and end == len(spans):
                break

            next_start = max(end - chunk_overlap, 1)

            for _ in range(next_start):
                if buffer:
                    buffer.popleft()


    def build_chunks(
        self,
        text: str,
        chunk_size: int,
        chunk_overlap: int,
        min_chunk_size: int,
        short_document_threshold: int = 350,
    ) -> list[str]:

        return list(
            self.iter_chunks(
                text=text,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                min_chunk_size=min_chunk_size,
                short_document_threshold=short_document_threshold,
            )
        )
    
    @staticmethod
    def _is_preferred_boundary(
        text: str,
        previous_span: TokenSpan,
        current_span: TokenSpan,
    ) -> bool:
        """
        Checks whether the text between two tokens contains
        a sentence or paragraph boundary.
        """
        gap = text[previous_span.end:current_span.start]

        if re.search(r"\n[ \t]*\n+", gap):
            return True

        if re.search(r"[.!?][ \t]+", gap):
            return True

        return False