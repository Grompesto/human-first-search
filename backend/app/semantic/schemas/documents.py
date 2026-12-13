from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Any

class RawCrawledDocument(BaseModel):
    """
    Represents one record from crawler JSONL.
    """

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )

    doc_id: str = Field(min_length=1)
    url: str = Field(min_length=1)
    title: str = ""
    text: str = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        value = value.strip()

        if not value.startswith(("http://", "https://")):
            raise ValueError("URL must use HTTP or HTTPS")

        return value

    @field_validator("doc_id")
    @classmethod
    def validate_doc_id(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("doc_id cannot be empty")

        return value

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Document text cannot be empty")

        return value