from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class NormalizedDocument(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )

    page_id: str = Field(min_length=1)
    url: str = Field(min_length=1)
    title: str = ""
    text: str = Field(min_length=1)
    language: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)