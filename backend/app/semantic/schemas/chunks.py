from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SemanticChunk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk_id: str = Field(min_length=1)
    page_id: str = Field(min_length=1)

    url: str
    title: str

    heading_path: list[str] = Field(default_factory=list)

    chunk_index: int = Field(ge=0)
    total_chunks: int = Field(ge=1)

    clean_text: str = Field(min_length=1)
    embedding_text: str = Field(min_length=1)

    token_count: int = Field(ge=1)

    is_short_doc: bool = False

    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_chunk_index(self):
        if self.chunk_index >= self.total_chunks:
            raise ValueError(
                "chunk_index must be less than total_chunks"
            )

        return self