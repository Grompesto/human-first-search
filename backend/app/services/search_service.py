"""Async team-facing adapter over the shared synchronous corpus retriever."""

from starlette.concurrency import run_in_threadpool
from retrieval.service import SearchService as CorpusSearchService


class SearchService:
    def __init__(self, corpus: CorpusSearchService):
        self.corpus = corpus

    async def search(self, query: str, ai_strictness: int, *, limit: int = 100) -> list[dict]:
        # Model inference and SQLite reads run in a worker, not on the event loop.
        pages = await run_in_threadpool(self.corpus.search_pages, query, top_k=limit,
                                        ai_strictness=ai_strictness)
        return [{"id": page.page_id, "title": page.title, "url": page.url, "snippet": page.excerpt,
                 "ai_score": None, "relevance_score": page.score, "final_score": page.score} for page in pages]
