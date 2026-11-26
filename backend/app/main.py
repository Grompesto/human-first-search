from fastapi import FastAPI
from app.schemas.search import SearchRequest, SearchResponse

app = FastAPI()

@app.get("/")
async def output():
    return {
        "message": "Human-first Search API"
    }

@app.post("/api/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    return {
        "results": [
            {"id": "1", "title": "Example Result 1", "url": "https://example.com/1", "excerpt": "This is an example search result.", "aiScore": 10},
            {"id": "2", "title": "Example Result 2", "url": "https://example.com/2", "excerpt": "This is an example search result.", "aiScore": None}
        ],
        "total": 2
    }