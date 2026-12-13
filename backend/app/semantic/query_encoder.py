from typing import Any

import numpy as np

from app.semantic.config import EmbeddingConfig
from app.semantic.schemas.embeddings import (
    EmbeddingMetadata,
    EncodedQuery,
)


class QueryEncoder:
    def __init__(
        self,
        model: Any,
        config: EmbeddingConfig,
        config_version: str,
    ):
        self.model = model
        self.config = config
        self.config_version = config_version

        self.metadata = EmbeddingMetadata(
            model_name=config.model_name,
            model_revision=config.model_revision,
            dimension=config.dimension,
            normalized=config.normalize_embeddings,
            config_version=config_version,
        )

    def encode(self, query: str) -> EncodedQuery:
        normalized_query = " ".join(query.split())

        if not normalized_query:
            raise ValueError("Query cannot be empty")

        instruction = self.config.query_instruction

        if instruction:
            prompt = instruction.strip()

            embeddings = self.model.encode(
                [normalized_query],
                prompt=prompt,
                normalize_embeddings=self.config.normalize_embeddings,
                convert_to_numpy=True,
                show_progress_bar=False,
            )

            formatted_query = f"{prompt}\nQuery: {normalized_query}"

        elif hasattr(self.model, "prompts") and "query" in self.model.prompts:
            embeddings = self.model.encode(
                [normalized_query],
                prompt_name="query",
                normalize_embeddings=self.config.normalize_embeddings,
                convert_to_numpy=True,
                show_progress_bar=False,
            )

            formatted_query = normalized_query

        elif hasattr(self.model, "encode_query"):
            embeddings = self.model.encode_query(
                [normalized_query],
                normalize_embeddings=self.config.normalize_embeddings,
                convert_to_numpy=True,
                show_progress_bar=False,
            )

            formatted_query = normalized_query

        else:
            embeddings = self.model.encode(
                [normalized_query],
                normalize_embeddings=self.config.normalize_embeddings,
                convert_to_numpy=True,
                show_progress_bar=False,
            )

            formatted_query = normalized_query

        embeddings = np.asarray(embeddings, dtype=np.float32)

        expected_shape = (1, self.config.dimension)

        if embeddings.shape != expected_shape:
            raise ValueError(
                f"Expected embedding shape {expected_shape}, "
                f"got {embeddings.shape}"
            )

        if not np.isfinite(embeddings).all():
            raise ValueError(
                "Query embedding contains NaN or Inf values"
            )

        if self.config.normalize_embeddings:
            norm = np.linalg.norm(embeddings[0])

            if not np.isclose(norm, 1.0, atol=1e-2):
                raise ValueError(
                    f"Expected normalized query embedding, got norm {norm}"
                )

        return EncodedQuery(
            raw_query=query,
            formatted_query=formatted_query,
            dense_vector=embeddings[0].tolist(),
            embedding_metadata=self.metadata,
        )