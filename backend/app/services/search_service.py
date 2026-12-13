from typing import List, Dict
from app.services.async_crawler import AsyncLiveCrawler

class SearchService:
    def __init__(self):
        self.live_crawler = AsyncLiveCrawler()

    async def search(self, query: str, ai_strictness: int) -> List[Dict]:
        live_results = await self.live_crawler.search_and_crawl(query)
        
        live_results.sort(key=lambda x: x["relevance_score"], reverse=True)
        
        return live_results