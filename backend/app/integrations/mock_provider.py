from typing import List, Dict

class MockSearchProvider:
    def __init__(self):
        self._documents = [
        {
            "id": "doc_1",
            "title": "Python Guide",
            "url": "https://example.com/python-human",
            "snippet": "Detailed guide how to write clean code...",
            "ai_score": 0.05,
            "relevance_score": 0.90
        },
        {
            "id": "doc_2",
            "title": "FastAPI crash course",
            "url": "https://example.com/fastapi-ai",
            "snippet": "FastAPI is a modern, fast (high-performance), web framework for building APIs...",
            "ai_score": 0.95,
            "relevance_score": 0.95
        },
        {
            "id": "doc_3",
            "title": "freeCodeCamp",
            "url": "https://example.com/freeCodeCamp",
            "snippet": "Learn programming for free...",
            "ai_score": 0.30,
            "relevance_score": 0.85
        }
    ]

    async def fetch_documents(self, query: str) -> List[Dict]:
        return self._documents