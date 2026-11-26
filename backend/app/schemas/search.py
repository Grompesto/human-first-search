from pydantic import BaseModel, Field, conint
from typing import List

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Поисковый запрос")
    ai_strictness: conint(ge=0, le=100) = Field(50, description="Уровень строгости к AI-контенту (0-100)")
    limit: int = Field(10, ge=1, le=50, description="Количество результатов")

class SearchResultItem(BaseModel):
    id: str
    title: str
    url: str
    snippet: str
    ai_score: float = Field(..., description="Оценка того, насколько документ сгенерирован AI (0.0 - чистый человек, 1.0 - чистый AI)")
    relevance_score: float = Field(..., description="Базовое релевантное соответствие запросу")
    final_score: float = Field(..., description="Итоговый скор с учетом ai_strictness")

class SearchResponse(BaseModel):
    query: str
    ai_strictness: int
    total: int
    results: List[SearchResultItem]