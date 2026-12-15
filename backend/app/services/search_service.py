from typing import Dict, List, Optional

from app.services.async_crawler import AsyncLiveCrawler


class SearchService:
    def __init__(self, crawler: Optional[AsyncLiveCrawler] = None):
        self.crawler = crawler or AsyncLiveCrawler()

    async def search(self, query: str, ai_strictness: int, limit: int = 20) -> List[Dict]:
        results = await self.crawler.search_and_crawl(query, limit=limit)

        return sorted(results, key=lambda r: r["relevance_score"], reverse=True)