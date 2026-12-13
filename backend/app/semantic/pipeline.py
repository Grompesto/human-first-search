from collections.abc import Iterable, Iterator

from app.semantic.normalizer import DocumentNormalizer
from app.semantic.document_builder import SemanticDocumentBuilder
from app.semantic.embedding_service import EmbeddingService
from app.semantic.schemas.documents import RawCrawledDocument
from app.semantic.schemas.chunks import SemanticChunk
from app.semantic.schemas.embeddings import EncodedSemanticChunk


class SemanticPipeline:

    def __init__(
        self,
        normalizer: DocumentNormalizer,
        document_builder: SemanticDocumentBuilder,
        embedding_service: EmbeddingService,
        max_pending_chunks: int = 4,
    ):
        if max_pending_chunks <= 0:
            raise ValueError(
                "max_pending_chunks must be greater than zero"
            )

        self.normalizer = normalizer
        self.document_builder = document_builder
        self.embedding_service = embedding_service
        self.max_pending_chunks = max_pending_chunks

    def process_document(
        self,
        raw_document: RawCrawledDocument,
    ) -> list[EncodedSemanticChunk]:

        normalized_document = self.normalizer.normalize(raw_document)

        semantic_chunks = self.document_builder.build(
            normalized_document
        )

        if not semantic_chunks:
            return []

        return self.embedding_service.encode_chunks(semantic_chunks)

    def iter_semantic_chunks(
        self,
        documents: Iterable[RawCrawledDocument],
    ) -> Iterator[SemanticChunk]:

        for document in documents:
            normalized_document = self.normalizer.normalize(document)

            yield from self.document_builder.iter_build(
                normalized_document
            )

    def iter_process_documents(
        self,
        documents: Iterable[RawCrawledDocument],
    ) -> Iterator[EncodedSemanticChunk]:

        pending_chunks: list[SemanticChunk] = []

        for chunk in self.iter_semantic_chunks(documents):
            pending_chunks.append(chunk)

            if len(pending_chunks) >= self.max_pending_chunks:
                yield from self.embedding_service.encode_chunks(
                    pending_chunks
                )

                pending_chunks = []

        if pending_chunks:
            yield from self.embedding_service.encode_chunks(
                pending_chunks
            )

    def process_documents(
        self,
        documents: Iterable[RawCrawledDocument],
    ) -> list[EncodedSemanticChunk]:

        return list(self.iter_process_documents(documents))