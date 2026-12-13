from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EmbeddingConfig(BaseModel):
    """
    Configuration for the embedding model.
    """

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )

    model_name: str = Field(min_length=1)
    model_revision: str = Field(min_length=1)

    dimension: int = Field(gt=0)

    normalize_embeddings: bool = True

    max_sequence_length: int = Field(gt=0)

    batch_size: int = Field(default=2, gt=0)

    device: Literal["auto", "cuda", "cpu"] = "auto"

    trust_remote_code: bool = False

    query_instruction: str | None = None
    document_instruction: str | None = None

    @model_validator(mode="after")
    def validate_model_config(self):
        if not self.model_name.strip():
            raise ValueError("Model name cannot be empty")

        if not self.model_revision.strip():
            raise ValueError("Model revision cannot be empty")

        return self


class ChunkingConfig(BaseModel):
    """
    Configuration for splitting documents into semantic chunks.
    """

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )

    chunk_size: int = Field(gt=0)
    chunk_overlap: int = Field(ge=0)

    min_chunk_size: int = Field(gt=0)

    short_document_threshold: int = Field(gt=0)

    @model_validator(mode="after")
    def validate_chunking_config(self):
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError(
                "Chunk overlap must be smaller than chunk size"
            )

        if self.min_chunk_size > self.chunk_size:
            raise ValueError(
                "Minimum chunk size cannot exceed chunk size"
            )

        if self.short_document_threshold < self.min_chunk_size:
            raise ValueError(
                "Short document threshold cannot be smaller "
                "than minimum chunk size"
            )

        return self


class SemanticConfig(BaseModel):
    """
    Main configuration for the semantic processing module.
    """

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )

    config_version: str = Field(min_length=1)

    embedding: EmbeddingConfig
    chunking: ChunkingConfig