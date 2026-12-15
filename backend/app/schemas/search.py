from typing import List

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    ai_strictness: int = Field(50, ge=0, le=100)
    limit: int = Field(20, ge=1, le=100)


class SearchResultItem(BaseModel):
    id: str
    title: str
    url: str
    snippet: str
    ai_score: float
    relevance_score: float
    final_score: float = 0.0


class SearchResponse(BaseModel):
    query: str
    ai_strictness: int
    total: int
    results: List[SearchResultItem]