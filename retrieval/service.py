"""Thread-safe API boundary: one encoder, a fresh read-only store per request."""

from pathlib import Path
from threading import Lock

from .e5 import EmbeddingInputTooLong
from .hybrid import HybridPage, HybridSearch, QueryEncoder, hybrid_options
from .keyword import keyword_expression
from .store import PageStore


class InvalidSearchRequest(ValueError):
    """Invalid user input, distinct from an internal ranking/model failure."""


class SearchService:
    """Serialize use of the shared encoder; never share SQLite connections.

    Call from a synchronous HTTP handler/worker, not an async event loop.
    The encoder is supplied already loaded; this class does not download assets.
    """

    def __init__(self, database: str | Path, encoder: QueryEncoder):
        self.database = Path(database).resolve()
        with PageStore(self.database, read_only=True):
            pass
        self.encoder = encoder
        self._lock = Lock()

    def search(self, query: str, *, top_k: int = 10, ai_strictness: int = 0) -> dict:
        hits = self.search_pages(query, top_k=top_k, ai_strictness=ai_strictness)
        results = [{"id": hit.page_id, "title": hit.title, "url": hit.url,
                    "excerpt": hit.excerpt, "aiScore": None} for hit in hits]
        # total describes this returned Top-K, not an exhaustive match count.
        return {"results": results, "total": len(results)}

    def search_pages(self, query: str, *, top_k: int = 10,
                     ai_strictness: int = 0) -> list[HybridPage]:
        """Preserve actual ranking scores for backend adapters and reranking."""
        try:
            expression = keyword_expression(query)
            query.encode("utf-8")  # JSON escapes can otherwise introduce lone surrogates.
            if not expression:
                raise ValueError("query must contain at least one word")
            hybrid_options(top_k, None, 60)
            if top_k == 0:
                raise ValueError("top_k must be between 1 and 1000")
            if type(ai_strictness) is not int or not 0 <= ai_strictness <= 100:
                raise ValueError("ai_strictness must be an integer from 0 to 100")
            if ai_strictness:
                raise ValueError("AI-authorship filtering is unavailable; use ai_strictness=0")
        except (ValueError, TypeError) as error:
            raise InvalidSearchRequest(str(error)) from error
        # Holding the lock through retrieval bounds CPU use and avoids assumptions
        # about the encoder/tokenizer's thread safety. SQLite keeps its own rules.
        with self._lock, PageStore(self.database, read_only=True) as store:
            try:
                return HybridSearch(store, self.encoder).search(query, top_k=top_k)
            except EmbeddingInputTooLong as error:
                raise InvalidSearchRequest(str(error)) from error
