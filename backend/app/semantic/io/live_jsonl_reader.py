import hashlib
import json

from collections.abc import Iterator
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.semantic.schemas.documents import RawCrawledDocument
from app.semantic.io.jsonl_reader import JsonlReadError


class LiveCrawledDocument(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    doc_id: str = Field(min_length=1)
    url: str = Field(min_length=1)
    title: str = ""
    text: str = Field(min_length=1)
    metadata: dict = Field(default_factory=dict)


class LiveJsonlReader:

    def __init__(self):
        self.blank_lines_skipped = 0

    def read(
        self,
        file_path: str | Path,
    ) -> Iterator[RawCrawledDocument]:

        path = Path(file_path)
        self.blank_lines_skipped = 0

        with path.open("r", encoding="utf-8") as file:

            for line_number, line in enumerate(file, start=1):

                if not line.strip():
                    self.blank_lines_skipped += 1
                    continue

                try:
                    raw_data = json.loads(line)

                    live_document = LiveCrawledDocument.model_validate(
                        raw_data
                    )

                    text_hash = hashlib.sha256(
                        live_document.text.encode("utf-8")
                    ).hexdigest()

                    document = RawCrawledDocument(
                        schema_version=1,
                        extractor_version="live-adapter-v1",
                        url_normalization_version="live-adapter-v1",
                        page_id=f"sha256:{hashlib.sha256(live_document.doc_id.encode('utf-8')).hexdigest()}",
                        url=live_document.url,
                        title=live_document.title,
                        text=live_document.text,
                        text_source="body",
                        text_hash=f"sha256:{text_hash}",
                        language=None,
                        fetched_at=None,
                        http_status=200,
                        content_type="text/html",
                        depth=0,
                        requested_urls=[live_document.url],
                    )

                except (json.JSONDecodeError, ValidationError, ValueError) as exc:
                    raise JsonlReadError(
                        str(path),
                        line_number,
                        str(exc),
                    ) from exc

                yield document
