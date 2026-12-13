import re

from app.semantic.schemas.documents import RawCrawledDocument
from app.semantic.schemas.normalized import NormalizedDocument


class DocumentNormalizer:

    @staticmethod
    def normalize_title(title: str) -> str:
        return re.sub(r"\s+", " ", title).strip()

    @staticmethod
    def normalize_text(text: str) -> str:
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        lines = [
            re.sub(r"[^\S\n]+", " ", line).strip()
            for line in text.split("\n")
        ]

        normalized_lines = []
        previous_empty = False

        for line in lines:
            if not line:
                if not previous_empty:
                    normalized_lines.append("")
                previous_empty = True
                continue

            normalized_lines.append(line)
            previous_empty = False

        return "\n".join(normalized_lines).strip()

    def normalize(self, document: RawCrawledDocument) -> NormalizedDocument:
        normalized_text = self.normalize_text(document.text)

        if not normalized_text:
            raise ValueError(
                f"Document {document.doc_id} has no text after normalization"
            )

        metadata = {
            **document.metadata,
            "doc_id": document.doc_id,
        }

        return NormalizedDocument(
            page_id=document.doc_id,
            url=document.url,
            title=self.normalize_title(document.title),
            text=normalized_text,
            language=None,
            metadata=metadata,
        )