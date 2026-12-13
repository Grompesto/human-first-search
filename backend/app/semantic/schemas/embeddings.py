import math

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from app.semantic.schemas.chunks import SemanticChunk


class EmbeddingMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    model_name: str = Field(min_length=1)
    model_revision: str = Field(min_length=1)
    dimension: int = Field(gt=0)
    normalized: bool
    config_version: str = Field(min_length=1)


def validate_dense_vector(
    vector: list[float],
    metadata: EmbeddingMetadata,
) -> None:

    if len(vector) != metadata.dimension:
        raise ValueError(
            "Embedding dimension does not match metadata"
        )

    if not all(math.isfinite(value) for value in vector):
        raise ValueError(
            "Embedding contains NaN or infinite values"
        )

    norm = math.hypot(*vector)

    if norm == 0:
        raise ValueError("Embedding vector cannot be zero")

    if metadata.normalized and not math.isclose(
        norm,
        1.0,
        rel_tol=1e-2,
        abs_tol=1e-2,
    ):
        raise ValueError("Embedding must have unit norm")


class EncodedSemanticChunk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk: SemanticChunk

    dense_vector: list[float] = Field(min_length=1)

    embedding_metadata: EmbeddingMetadata

    @model_validator(mode="after")
    def validate_embedding(self):
        validate_dense_vector(
            self.dense_vector,
            self.embedding_metadata,
        )
        return self


class EncodedQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    raw_query: str = Field(min_length=1)
    formatted_query: str = Field(min_length=1)

    dense_vector: list[float] = Field(min_length=1)

    embedding_metadata: EmbeddingMetadata

    @model_validator(mode="after")
    def validate_embedding(self):
        validate_dense_vector(
            self.dense_vector,
            self.embedding_metadata,
        )
        return self