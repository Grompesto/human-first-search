from pydantic import BaseModel, Field

class SearchRequest(BaseModel):
    query: str
    ai_strictness: int = Field(ge=0, le=100)

class SearchResult(BaseModel):
    id: str
    title: str
    url: str
    excerpt: str
    aiScore: int | None = Field(default=None, ge=0, le=100)

class SearchResponse(BaseModel):
    results: list[SearchResult]
    total: int