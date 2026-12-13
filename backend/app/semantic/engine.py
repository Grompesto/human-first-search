from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

from app.semantic.config import EmbeddingConfig, ChunkingConfig
from app.semantic.normalizer import DocumentNormalizer
from app.semantic.document_builder import SemanticDocumentBuilder
from app.semantic.embedding_service import EmbeddingService
from app.semantic.query_encoder import QueryEncoder
from app.semantic.model_factory import EmbeddingModelFactory
from app.semantic.pipeline import SemanticPipeline
from app.semantic.chunking.chunker import Chunker
from app.semantic.chunking.tokenizer import Tokenizer
from app.semantic.schemas.documents import RawCrawledDocument
from app.semantic.schemas.embeddings import (
    EncodedQuery,
    EncodedSemanticChunk,
)
from app.semantic.io.jsonl_reader import JsonlReader


class SemanticEngine:

    def __init__(
        self,
        model: Any,
        pipeline: SemanticPipeline,
        embedding_service: EmbeddingService,
        query_encoder: QueryEncoder,
    ):
        self.model = model
        self.pipeline = pipeline
        self.embedding_service = embedding_service
        self.query_encoder = query_encoder

    def validate_compatibility(self) -> None:
        document_metadata = self.embedding_service.metadata
        query_metadata = self.query_encoder.metadata

        if document_metadata != query_metadata:
            raise ValueError(
                "Query and document embedding configurations "
                "are incompatible"
            )

        if self.embedding_service.model is not self.query_encoder.model:
            raise ValueError(
                "Query and document encoders must use the same model instance"
            )

    @classmethod
    def from_config(
        cls,
        embedding_config: EmbeddingConfig,
        chunking_config: ChunkingConfig,
        tokenizer: Tokenizer,
        config_version: str,
        device: str | None = None,
    ) -> "SemanticEngine":

        if not config_version.strip():
            raise ValueError("config_version cannot be empty")

        # 1. Load embedding model
        model = EmbeddingModelFactory.load(
            config=embedding_config,
            device=device,
        )

        # 2. Initialize document processing components
        normalizer = DocumentNormalizer()

        chunker = Chunker(
            tokenizer=tokenizer,
        )

        document_builder = SemanticDocumentBuilder(
            chunker=chunker,
            config=chunking_config,
        )

        # 3. Initialize embedding components
        embedding_service = EmbeddingService(
            model=model,
            config=embedding_config,
            config_version=config_version,
        )

        query_encoder = QueryEncoder(
            model=model,
            config=embedding_config,
            config_version=config_version,
        )

        # 4. Assemble document pipeline
        pipeline = SemanticPipeline(
            normalizer=normalizer,
            document_builder=document_builder,
            embedding_service=embedding_service,
        )

        engine = cls(
            model=model,
            pipeline=pipeline,
            embedding_service=embedding_service,
            query_encoder=query_encoder,
        )

        engine.validate_compatibility()

        return engine

    def process_document(
        self,
        document: RawCrawledDocument,
    ) -> list[EncodedSemanticChunk]:
        return self.pipeline.process_document(document)

    def process_documents(
        self,
        documents: list[RawCrawledDocument],
    ) -> list[EncodedSemanticChunk]:
        return self.pipeline.process_documents(documents)

    def iter_process_documents(
        self,
        documents: Iterable[RawCrawledDocument],
    ) -> Iterator[EncodedSemanticChunk]:
        return self.pipeline.iter_process_documents(documents)

    def iter_process_jsonl(
        self,
        file_path: str | Path,
        reader: JsonlReader | None = None,
    ) -> Iterator[EncodedSemanticChunk]:

        jsonl_reader = reader or JsonlReader()

        documents = jsonl_reader.read(file_path)

        return self.iter_process_documents(documents)

    def encode_query(
        self,
        query: str,
    ) -> EncodedQuery:
        return self.query_encoder.encode(query)