import re
from typing import List, Tuple
from urllib.parse import urlparse
from backend.app.semantic.schemas import RawCrawledDocument, SemanticChunk
from pydantic import BaseModel, ConfigDict, Field, model_validator

class WebPageChunker:
    def __init__(
        self,
        target_tokens: int = 400,
        max_tokens: int = 550,
        overlap_tokens: int = 60,
        short_doc_tokens: int = 180,
        min_doc_tokens: int = 25,
        max_chunks_per_doc: int = 30,
    ):
        self.target_tokens = target_tokens
        self.max_tokens = max_tokens
        self.overlap_tokens = overlap_tokens
        self.short_doc_tokens = short_doc_tokens
        self.min_doc_tokens = min_doc_tokens
        self.max_chunks_per_doc = max_chunks_per_doc

    @staticmethod
    def estimate_tokens(text: str) -> int:
        if not text:
            return 0
        return max(1, int(len(text) / 3.3))

    @staticmethod
    def normalize_text(text: str) -> str:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @staticmethod
    def _extract_domain(url: str) -> str:
        try:
            netloc = urlparse(url).netloc
            return netloc.removeprefix("www.")
        except Exception:
            return ""

    def _parse_sections(self, doc: RawCrawledDocument) -> List[Tuple[List[str], str]]:
        if doc.sections:
            parsed = []
            stack: List[Tuple[int, str]] = []
            for sec in doc.sections:
                level = int(sec.get("level", 1))
                heading = self.normalize_text(str(sec.get("heading", "")))
                body = self.normalize_text(str(sec.get("text", "")))
                if heading:
                    while stack and stack[-1][0] >= level:
                        stack.pop()
                    stack.append((level, heading))
                if body:
                    parsed.append(([h for _, h in stack], body))
            if parsed:
                return parsed

        lines = self.normalize_text(doc.text).split("\n")
        sections: List[Tuple[List[str], str]] = []
        heading_stack: List[Tuple[int, str]] = []
        buffer: List[str] = []

        heading_re = re.compile(r"^(#{1,4})\s+(.+)$")

        for line in lines:
            match = heading_re.match(line.strip())
            if match:
                if buffer:
                    sections.append(([h for _, h in heading_stack], "\n".join(buffer).strip()))
                    buffer = []
                level = len(match.group(1))
                title = match.group(2).strip()
                while heading_stack and heading_stack[-1][0] >= level:
                    heading_stack.pop()
                heading_stack.append((level, title))
            else:
                buffer.append(line)

        if buffer:
            sections.append(([h for _, h in heading_stack], "\n".join(buffer).strip()))

        return sections

    def _split_into_units(self, text: str) -> List[str]:
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        units: List[str] = []
        for p in paragraphs:
            if self.estimate_tokens(p) <= self.max_tokens:
                units.append(p)
            else:
                sentences = re.split(r"(?<=[.!?])\s+", p)
                for s in sentences:
                    s = s.strip()
                    if not s:
                        continue
                    if self.estimate_tokens(s) <= self.max_tokens:
                        units.append(s)
                    else:
                        char_limit = int(self.max_tokens * 3.3)
                        for i in range(0, len(s), char_limit):
                            units.append(s[i : i + char_limit])
        return units

    def _build_embedding_text(
        self, title: str, heading_path: List[str], domain: str, clean_text: str
    ) -> str:
        parts = []
        if title:
            parts.append(f"Title: {title}")
        if heading_path:
            parts.append(f"Section: {' > '.join(heading_path)}")
        if domain:
            parts.append(f"Source: {domain}")
        parts.append(f"Content: {clean_text}")
        return "\n".join(parts)

    def chunk_document(self, doc: RawCrawledDocument) -> List[SemanticChunk]:
        title = self.normalize_text(doc.title)
        full_text = self.normalize_text(doc.text)
        domain = self._extract_domain(doc.url)

        if not full_text and doc.sections:
            full_text = self.normalize_text(
                "\n\n".join(str(s.get("text", "")) for s in doc.sections)
            )

        total_tokens = self.estimate_tokens(full_text)

        if total_tokens < self.min_doc_tokens:
            return []

        if total_tokens <= self.short_doc_tokens:
            emb_text = self._build_embedding_text(title, [], domain, full_text)
            return [
                SemanticChunk(
                    chunk_id=f"{doc.doc_id}_c0000",
                    doc_id=doc.doc_id,
                    url=doc.url,
                    title=title,
                    heading_path=[],
                    chunk_index=0,
                    total_chunks=1,
                    clean_text=full_text,
                    embedding_text=emb_text,
                    token_count=self.estimate_tokens(emb_text),
                    is_short_doc=True,
                    is_truncated=False,
                    metadata=doc.metadata,
                )
            ]

        sections = self._parse_sections(doc)
        raw_chunks: List[Tuple[List[str], str]] = []

        for heading_path, sec_text in sections:
            units = self._split_into_units(sec_text)
            current_units: List[str] = []
            current_tokens = 0

            for unit in units:
                u_tokens = self.estimate_tokens(unit)
                if current_units and (current_tokens + u_tokens > self.target_tokens):
                    raw_chunks.append((heading_path, "\n\n".join(current_units)))

                    overlap_units: List[str] = []
                    overlap_acc = 0
                    for prev_u in reversed(current_units):
                        prev_t = self.estimate_tokens(prev_u)
                        if overlap_acc + prev_t <= self.overlap_tokens:
                            overlap_units.insert(0, prev_u)
                            overlap_acc += prev_t
                        else:
                            break

                    current_units = overlap_units + [unit]
                    current_tokens = overlap_acc + u_tokens
                else:
                    current_units.append(unit)
                    current_tokens += u_tokens

            if current_units:
                raw_chunks.append((heading_path, "\n\n".join(current_units)))

        is_truncated = False
        if len(raw_chunks) > self.max_chunks_per_doc:
            is_truncated = True
            head_keep = min(3, self.max_chunks_per_doc)
            tail_budget = self.max_chunks_per_doc - head_keep
            tail_pool = raw_chunks[head_keep:]
            step = len(tail_pool) / max(1, tail_budget)
            sampled_tail = [tail_pool[int(i * step)] for i in range(tail_budget)]
            raw_chunks = raw_chunks[:head_keep] + sampled_tail

        total_chunks = len(raw_chunks)
        result: List[SemanticChunk] = []

        for idx, (h_path, c_text) in enumerate(raw_chunks):
            emb_text = self._build_embedding_text(title, h_path, domain, c_text)
            result.append(
                SemanticChunk(
                    chunk_id=f"{doc.doc_id}_c{idx:04d}",
                    doc_id=doc.doc_id,
                    url=doc.url,
                    title=title,
                    heading_path=h_path,
                    chunk_index=idx,
                    total_chunks=total_chunks,
                    clean_text=c_text,
                    embedding_text=emb_text,
                    token_count=self.estimate_tokens(emb_text),
                    is_short_doc=False,
                    is_truncated=is_truncated,
                    metadata=doc.metadata,
                )
            )

        return result