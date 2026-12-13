import asyncio
import json
from pathlib import Path
from typing import Dict, List, Optional, Union

import httpx
import trafilatura
from bs4 import BeautifulSoup
from ddgs import DDGS


class AsyncLiveCrawler:
    def __init__(self, timeout: float = 10.0, max_results: int = 20):
        self.timeout = timeout
        self.max_results = max_results
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }

    async def fetch_and_parse(
        self, client: httpx.AsyncClient, url: str
    ) -> Optional[Dict]:
        try:
            response = await client.get(
                url,
                headers=self.headers,
                timeout=self.timeout,
                follow_redirects=True,
            )
            if response.status_code == 200:
                html_content = response.text

                soup = BeautifulSoup(html_content, "html.parser")
                page_title = ""
                if soup.title and soup.title.string:
                    page_title = soup.title.string.strip()
                    for suffix in [
                        " - Wikipedia",
                        " · GitHub",
                        " | Wikipedia",
                        " - YouTube",
                    ]:
                        if page_title.endswith(suffix):
                            page_title = page_title[: -len(suffix)].strip()

                extracted = trafilatura.bare_extraction(html_content, url=url)
                text = ""
                if extracted:
                    text = getattr(extracted, "text", None) or ""
                    if not page_title:
                        page_title = getattr(extracted, "title", None) or ""

                if not page_title:
                    page_title = "Web Result"

                paragraphs = [
                    p.strip() for p in text.split("\n") if len(p.strip()) > 30
                ]
                snippet = " ".join(paragraphs[:2]) if paragraphs else text[:180]

                if len(snippet) > 180:
                    snippet = snippet[:180] + "..."
                if not snippet:
                    snippet = "No description available for this external source."

                return {
                    "id": f"live_{abs(hash(url))}",
                    "title": page_title,
                    "url": url,
                    "snippet": snippet,
                    "full_text": text,
                    "ai_score": 0.4,
                    "relevance_score": 0.88,
                    "final_score": 0.88,
                }
        except Exception as e:
            print(f"[Crawler Warning] Error loading {url}: {e}")
        return None

    async def search_and_crawl(self, query: str) -> List[Dict]:
        urls = []
        try:
            with DDGS() as ddgs:
                results = [r for r in ddgs.text(query, max_results=self.max_results)]
                urls = [r["href"] for r in results if "href" in r]
        except Exception as e:
            print(f"[Search Discovery Error] Error getting url '{query}': {e}")
            return []

        if not urls:
            return []

        async with httpx.AsyncClient() as client:
            tasks = [self.fetch_and_parse(client, url) for url in urls]
            crawled_results = await asyncio.gather(*tasks)
            return [res for res in crawled_results if res is not None]

    @staticmethod
    def _to_semantic_record(item: Dict, index: int, query: str) -> Dict:
        """Map a crawled item to the RawCrawledDocument schema for JSONL export."""
        full_text = (item.get("full_text") or "").strip()
        fallback_text = full_text or (item.get("snippet") or "").strip()
        return {
            "doc_id": item.get("id") or f"crawl_{index:04d}",
            "url": item["url"],
            "title": item.get("title", ""),
            "text": fallback_text,
            "metadata": {
                "query": query,
                "source": "duckduckgo_live",
                "has_full_text": bool(full_text),
                "snippet": item.get("snippet", ""),
                "relevance_score": item.get("relevance_score", 0.0),
            },
        }

    async def crawl_to_jsonl(
        self, query: str, output_path: Union[str, Path]
    ) -> int:
        """Crawl pages for a query and write RawCrawledDocument records to JSONL."""
        items = await self.search_and_crawl(query)
        out_file = Path(output_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)

        written = 0
        with out_file.open("w", encoding="utf-8") as f:
            for idx, item in enumerate(items):
                record = self._to_semantic_record(item, idx, query)
                if record["text"]:
                    f.write(json.dumps(record, ensure_ascii=False) + "\n")
                    written += 1
        return written