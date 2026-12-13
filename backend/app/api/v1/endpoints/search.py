from fastapi import APIRouter, Depends, Request
from app.schemas.search import SearchRequest, SearchResponse, SearchResultItem
from app.services.search_service import SearchService
from retrieval.api import search_errors

router = APIRouter()

def get_search_service(request: Request) -> SearchService:
    return request.app.state.search_service

@router.post("/search", response_model=SearchResponse)
async def search_documents(
    payload: SearchRequest,
    service: SearchService = Depends(get_search_service)
):
    with search_errors():
        results = await service.search(payload.query, payload.ai_strictness, limit=payload.limit)
        return SearchResponse(query=payload.query, ai_strictness=payload.ai_strictness,
                              total=len(results), results=[SearchResultItem(**result) for result in results])
