import logging
from functools import lru_cache
from typing import Dict, List

from fastapi import APIRouter, Depends
from pydantic import ValidationError

from app.schemas.search import SearchRequest, SearchResponse, SearchResultItem
from app.services.search_service import SearchService

logger = logging.getLogger(__name__)
router = APIRouter()


@lru_cache
def get_search_service() -> SearchService:
    return SearchService()


def to_items(results: List[Dict]) -> List[SearchResultItem]:
    """Validate results one by one: a single bad item must not break the response."""
    items: List[SearchResultItem] = []
    for res in results:
        try:
            items.append(SearchResultItem(**res))
        except (ValidationError, TypeError) as exc:
            logger.warning("Skipping invalid result %s: %s", res.get("url"), exc)
    return items


@router.post("/search", response_model=SearchResponse)
async def search_documents(
    payload: SearchRequest,
    service: SearchService = Depends(get_search_service),
):
    results = await service.search(payload.query, payload.ai_strictness, payload.limit)
    items = to_items(results)[: payload.limit]

    return SearchResponse(
        query=payload.query,
        ai_strictness=payload.ai_strictness,
        total=len(items),
        results=items,
    )