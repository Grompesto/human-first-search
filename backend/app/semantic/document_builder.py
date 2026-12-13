import hashlib
from collections.abc import Iterator
from typing import Any

from app.semantic.chunking.chunker import Chunker
from app.semantic.config import ChunkingConfig
from app.semantic.schemas.chunks import SemanticChunk
from app.semantic.schemas.normalized import NormalizedDocument


class SemanticDocumentBuilder:
    def __init__(
        self,
        chunker: Chunker,
        config: ChunkingConfig,
        max_chunks_per_doc: int | None = 64,
    ):
        if max_chunks_per_doc is not None and max_chunks_per_doc <= 0:
            raise ValueError("max_chunks_per_doc must be greater than zero")

        self.chunker = chunker
        self.config = config
        self.max_chunks_per_doc = max_chunks_per_doc

    @staticmethod
    def _generate_chunk_id(
        page_id: str,
        chunk_index: int,
        clean_text: str,
    ) -> str:
        content = f"{page_id}\0{chunk_index}\0{clean_text}"
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        return f"sha256:{digest}"

    @staticmethod
    def _build_embedding_text(
        title: str,
        heading_path: list[str],
        clean_text: str,
        language: str | None = None,
    ) -> str:
        parts: list[str] = []

        if title.strip():
            parts.append(f"Title: {title.strip()}")

        if heading_path:
            parts.append(
                f"Section: {' > '.join(h.strip() for h in heading_path if h.strip())}"
            )

        if language:
            parts.append(f"Language: {language}")

        parts.append(clean_text.strip())

        return "\n".join(parts)

    def iter_build(
        self,
        document: NormalizedDocument,
    ) -> Iterator[SemanticChunk]:

        document_token_count = self.chunker.tokenizer.count_tokens(
            document.text
        )

        if document_token_count == 0:
            return

        raw_chunks = list(
            self.chunker.iter_chunks(
                text=document.text,
                chunk_size=self.config.chunk_size,
                chunk_overlap=self.config.chunk_overlap,
                min_chunk_size=self.config.min_chunk_size,
                short_document_threshold=self.config.short_document_threshold,
            )
        )

        raw_chunks = [
            chunk.strip()
            for chunk in raw_chunks
            if chunk and chunk.strip()
        ]

        if not raw_chunks:
            return

        is_truncated = False

        if (
            self.max_chunks_per_doc is not None
            and len(raw_chunks) > self.max_chunks_per_doc
        ):
            raw_chunks = raw_chunks[:self.max_chunks_per_doc]
            is_truncated = True

        total_chunks = len(raw_chunks)

        is_short_doc = (
            total_chunks == 1
            and document_token_count <= self.config.short_document_threshold
        )

        raw_headings = document.metadata.get("heading_path")

        heading_path: list[str] = (
            [str(h) for h in raw_headings if str(h).strip()]
            if isinstance(raw_headings, list)
            else []
        )

        base_metadata: dict[str, Any] = {
            **document.metadata,
            "url": document.url,
            "title": document.title,
            "language": document.language,
            "document_token_count": document_token_count,
            "is_truncated": is_truncated,
        }

        for chunk_index, clean_text in enumerate(raw_chunks):

            token_count = self.chunker.tokenizer.count_tokens(clean_text)

            embedding_text = self._build_embedding_text(
                title=document.title,
                heading_path=heading_path,
                clean_text=clean_text,
                language=document.language,
            )

            chunk_metadata = {
                **base_metadata,
                "chunk_index": chunk_index,
                "total_chunks": total_chunks,
            }

            yield SemanticChunk(
                chunk_id=self._generate_chunk_id(
                    page_id=document.page_id,
                    chunk_index=chunk_index,
                    clean_text=clean_text,
                ),
                page_id=document.page_id,
                url=document.url,
                title=document.title,
                heading_path=heading_path.copy(),
                chunk_index=chunk_index,
                total_chunks=total_chunks,
                clean_text=clean_text,
                embedding_text=embedding_text,
                token_count=token_count,
                is_short_doc=is_short_doc,
                metadata=chunk_metadata,
            )

    def build(
        self,
        document: NormalizedDocument,
    ) -> list[SemanticChunk]:
        return list(self.iter_build(document))