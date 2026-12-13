import json
from pathlib import Path
from collections.abc import Iterator

from pydantic import ValidationError

from app.semantic.schemas.documents import RawCrawledDocument


class JsonlReadError(Exception):
    def __init__(
        self,
        file_path: str,
        line_number: int,
        message: str,
    ):
        self.file_path = file_path
        self.line_number = line_number

        super().__init__(
            f"Error reading JSONL file '{file_path}' "
            f"at line {line_number}: {message}"
        )


class JsonlReader:

    def __init__(self):
        self.blank_lines_skipped = 0

    def read(
        self,
        file_path: str | Path,
    ) -> Iterator[RawCrawledDocument]:

        path = Path(file_path)
        self.blank_lines_skipped = 0

        with path.open(mode="r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):

                if not line.strip():
                    self.blank_lines_skipped += 1
                    continue

                try:
                    raw_data = json.loads(line)

                except json.JSONDecodeError as exc:
                    raise JsonlReadError(
                        str(path),
                        line_number,
                        "Invalid JSON",
                    ) from exc

                try:
                    document = RawCrawledDocument.model_validate(raw_data)

                except ValidationError as exc:
                    raise JsonlReadError(
                        str(path),
                        line_number,
                        f"Invalid document schema: {exc}",
                    ) from exc

                yield document