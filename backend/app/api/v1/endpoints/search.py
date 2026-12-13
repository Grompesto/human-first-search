from fastapi import APIRouter, Depends
from app.schemas.search import SearchRequest, SearchResponse, SearchResultItem
from app.services.search_service import SearchService

router = APIRouter()

def get_search_service() -> SearchService:
    return SearchService()

@router.post("/search", response_model=SearchResponse)
async def search_documents(
    payload: SearchRequest,
    service: SearchService = Depends(get_search_service)
):
    results = await service.search(payload.query, payload.ai_strictness)
    
    items = [SearchResultItem(**res) for res in results]
    
    return SearchResponse(
        query=payload.query,
        ai_strictness=payload.ai_strictness,
        total=len(items),
        results=items
    )