from typing import Any

import numpy as np

from app.semantic.config import EmbeddingConfig
from app.semantic.schemas.chunks import SemanticChunk
from app.semantic.schemas.embeddings import (
    EmbeddingMetadata,
    EncodedSemanticChunk,
)


class EmbeddingService:
    def __init__(
        self,
        model: Any,
        config: EmbeddingConfig,
        config_version: str,
    ):
        self.model = model
        self.config = config
        self.config_version = config_version
        self.batch_size = config.batch_size

        self.metadata = EmbeddingMetadata(
            model_name=config.model_name,
            model_revision=config.model_revision,
            dimension=config.dimension,
            normalized=config.normalize_embeddings,
            config_version=config_version,
        )

    def _encode_texts(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty(
                (0, self.config.dimension),
                dtype=np.float32,
            )

        common_kwargs = {
            "batch_size": self.batch_size,
            "normalize_embeddings": self.config.normalize_embeddings,
            "convert_to_numpy": True,
            "show_progress_bar": False,
        }

        if self.config.document_instruction:
            embeddings = self.model.encode(
                texts,
                prompt=self.config.document_instruction,
                **common_kwargs,
            )
        elif hasattr(self.model, "encode_document"):
            embeddings = self.model.encode_document(
                texts,
                **common_kwargs,
            )
        else:
            embeddings = self.model.encode(
                texts,
                **common_kwargs,
            )

        embeddings = np.asarray(embeddings, dtype=np.float32)

        if embeddings.ndim != 2:
            raise ValueError(
                f"Expected 2D embeddings, got {embeddings.ndim}D"
            )

        if embeddings.shape[0] != len(texts):
            raise ValueError(
                "Number of embeddings does not match number of input texts"
            )

        if embeddings.shape[1] != self.config.dimension:
            raise ValueError(
                f"Expected embedding dimension "
                f"{self.config.dimension}, got {embeddings.shape[1]}"
            )

        if not np.isfinite(embeddings).all():
            raise ValueError("Embeddings contain NaN or Inf values")

        if self.config.normalize_embeddings:
            norms = np.linalg.norm(embeddings, axis=1)

            if not np.allclose(norms, 1.0, atol=1e-2):
                raise ValueError(
                    "Expected normalized embeddings with L2 norm close to 1"
                )

        return embeddings

    def encode_chunks(
        self,
        chunks: list[SemanticChunk],
    ) -> list[EncodedSemanticChunk]:

        if not chunks:
            return []

        texts = [chunk.embedding_text for chunk in chunks]
        embeddings = self._encode_texts(texts)

        encoded_chunks = []

        for chunk, vector in zip(chunks, embeddings, strict=True):
            encoded_chunks.append(
                EncodedSemanticChunk(
                    chunk=chunk,
                    dense_vector=vector.tolist(),
                    embedding_metadata=self.metadata,
                )
            )

        return encoded_chunks