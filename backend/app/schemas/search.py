from pydantic import BaseModel, Field, conint
from typing import List

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    ai_strictness: conint(ge=0, le=100) = Field(50)
    limit: int = Field(100, ge=1, le=100)

class SearchResultItem(BaseModel):
    id: str
    title: str
    url: str
    snippet: str
    ai_score: float = Field(...)
    relevance_score: float = Field(...)
    final_score: float = Field(0.0)

class SearchResponse(BaseModel):
    query: str
    ai_strictness: int
    total: int
    results: List[SearchResultItem]