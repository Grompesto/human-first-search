"""Query-to-pages hybrid search with explicit readiness and rank provenance."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from .fusion import reciprocal_rank_fusion
from .keyword import keyword_expression

if TYPE_CHECKING:
    from .store import PageStore


class QueryEncoder(Protocol):
    @property
    def fingerprint(self) -> str: ...

    def encode_query(self, query: str): ...


class IndexNotReady(ValueError):
    def __init__(self, indexed_pages: int, total_pages: int):
        self.indexed_pages = indexed_pages
        self.total_pages = total_pages
        super().__init__(f"Embedding index incomplete for this profile: {indexed_pages} of "
                         f"{total_pages} stored pages. Run index-jsonl before hybrid search.")


@dataclass(frozen=True, slots=True)
class HybridPage:
    page_id: str
    url: str
    title: str
    excerpt: str
    score: float
    keyword_rank: int | None
    semantic_rank: int | None
    keyword_score: float | None
    semantic_score: float | None


def hybrid_options(top_k: int, candidate_k: int | None, rank_constant: int) -> int:
    # Share the exact integer/rank-constant validation used by standalone RRF.
    reciprocal_rank_fusion([], [], top_k=top_k, rank_constant=rank_constant)
    if top_k > 1000:
        raise ValueError("top_k must be between 0 and 1000")
    if candidate_k is None:
        candidate_k = max(50, top_k)
    if isinstance(candidate_k, bool) or not isinstance(candidate_k, int):
        raise TypeError("candidate_k must be an integer")
    if not max(1, top_k) <= candidate_k <= 1000:
        raise ValueError("candidate_k must be at least top_k and between 1 and 1000")
    return candidate_k


def combine_rankings(keyword, semantic, top_k: int, rank_constant: int) -> list[HybridPage]:
    fused = reciprocal_rank_fusion([page.page_id for page in keyword],
                                   [page.page_id for page in semantic],
                                   top_k=top_k, rank_constant=rank_constant)
    lexical = {page.page_id: page for page in keyword}
    dense = {page.page_id: page for page in semantic}
    results = []
    for hit in fused:
        kw, sem = lexical.get(hit.page_id), dense.get(hit.page_id)
        # Prefer the winning semantic passage when this page has a dense candidate.
        page = sem if sem is not None else kw
        results.append(HybridPage(hit.page_id, page.url, page.title, page.excerpt,
                                  hit.score, hit.keyword_rank, hit.semantic_rank,
                                  None if kw is None else kw.score,
                                  None if sem is None else sem.score))
    return results


class HybridSearch:
    """Reuse a loaded encoder/store for repeated queries; no silent lexical fallback."""

    def __init__(self, store: PageStore, encoder: QueryEncoder):
        self.store = store
        self.encoder = encoder

    def search(self, query: str, *, top_k: int = 10, candidate_k: int | None = None,
               rank_constant: int = 60) -> list[HybridPage]:
        candidates = hybrid_options(top_k, candidate_k, rank_constant)
        keyword_expression(query)  # Reject invalid lexical inputs before model work.
        if not query.strip() or top_k == 0:
            return []
        # Inference precedes the read transaction; database locks cover only retrieval.
        vector = self.encoder.encode_query(query)
        return self.store.search_hybrid(query, vector, self.encoder.fingerprint,
                                        top_k=top_k, candidate_k=candidates, rank_constant=rank_constant)
