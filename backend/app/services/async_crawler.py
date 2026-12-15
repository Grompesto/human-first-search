"""Live web discovery (DuckDuckGo) and page crawling.

Pipeline: discover URLs -> fetch pages concurrently -> extract text.
A page that cannot be fetched or parsed is NOT dropped: the result falls back
to the title/snippet that DuckDuckGo already returned.
"""
import asyncio
import hashlib
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union, Sequence
from urllib.parse import parse_qs, unquote, urlparse

import httpx
import trafilatura
from ddgs import DDGS

logger = logging.getLogger(__name__)

Result = Dict[str, Any]

REDIRECT_PARAMS = ("uddg", "url", "u", "target")
SNIPPET_MAX_LEN = 180
MIN_PARAGRAPH_LEN = 30
EMPTY_SNIPPET = "No description available for this external source."
DEFAULT_BACKENDS: Tuple[str, ...] = ("yahoo", "auto")
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,pl;q=0.8,uk;q=0.7,ru;q=0.6",
}

# Wikimedia blocks browser-like clients and asks for a descriptive UA with contact info.
WIKIMEDIA_HEADERS = {
    "User-Agent": "HumanFirstSearchBot/0.1 (university project; contact: zlayavaflya2020@gmail.com)"
}

# Placeholders until semantic scoring / AI-content detection / reranking exist.
PLACEHOLDER_AI_SCORE = 0.4


@dataclass(frozen=True)
class SearchHit:
    """One result as returned by the search engine."""

    url: str
    title: str
    body: str


def normalize_search_url(raw_url: Optional[str]) -> Optional[str]:
    """Return a clean http(s) URL, unwrapping redirect links when possible."""
    candidate = (raw_url or "").strip()
    if not candidate:
        return None

    if candidate.startswith("//"):
        candidate = f"https:{candidate}"
    elif candidate.startswith("/"):
        query = parse_qs(urlparse(candidate).query)
        target = next(
            (query[key][0] for key in REDIRECT_PARAMS if query.get(key)), None
        )
        if not target:
            return None  # relative tracker path without a direct target
        candidate = unquote(target).strip()

    parsed = urlparse(candidate)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None
    return candidate


def stable_id(url: str) -> str:
    """Deterministic id (built-in hash() changes between process runs)."""
    return "live_" + hashlib.md5(url.encode("utf-8")).hexdigest()[:16]


def headers_for(url: str) -> Optional[Dict[str, str]]:
    """Per-site header overrides (merged over the client defaults)."""
    host = urlparse(url).hostname or ""
    if host.endswith((".wikipedia.org", ".wikimedia.org")):
        return WIKIMEDIA_HEADERS
    return None


def rank_score(rank: int) -> float:
    """Temporary relevance: keep the search engine's own ordering."""
    return round(max(0.1, 1.0 - rank * 0.02), 3)


def extract_text_and_title(html: str, url: str) -> Tuple[str, str]:
    """Extract main text and title; works with old (dict) and new (object) trafilatura."""
    extracted = trafilatura.bare_extraction(html, url=url)
    if not extracted:
        return "", ""

    if isinstance(extracted, dict):
        text, title = extracted.get("text"), extracted.get("title")
    else:
        text, title = getattr(extracted, "text", None), getattr(extracted, "title", None)
    return (text or "").strip(), (title or "").strip()


def make_snippet(text: str) -> str:
    paragraphs = [p.strip() for p in text.split("\n") if len(p.strip()) > MIN_PARAGRAPH_LEN]
    snippet = " ".join(paragraphs[:2]) if paragraphs else text.strip()
    if len(snippet) > SNIPPET_MAX_LEN:
        snippet = snippet[:SNIPPET_MAX_LEN] + "..."
    return snippet or EMPTY_SNIPPET


class AsyncLiveCrawler:
    def __init__(
        self,
        timeout: float = 5.0,
        max_results: int = 30,
        concurrency: int = 10,
        region: str = "us-en",
        backends: Sequence[str] = DEFAULT_BACKENDS,
    ):
        self.timeout = timeout
        self.max_results = max_results
        self.concurrency = concurrency
        self.region = region
        self.backends = tuple(backends) if backends else ("auto",)

    # ------------------------------------------------------------------ discovery

    def _ddg_text(
        self, query: str, limit: int, backend: str
    ) -> List[Dict[str, Any]]:
        with DDGS() as ddgs:
            return list(
                ddgs.text(
                    query,
                    region=self.region,
                    backend=backend,
                    max_results=limit,
                )
            )

    async def _discover(self, query: str, limit: int) -> List[SearchHit]:
        discovery_limit = max(limit * 2, 30)
        hits: List[SearchHit] = []
        seen = set()
        raw_total = 0
        invalid = duplicates = 0
        invalid_samples: List[Dict[str, Any]] = []

        for backend in self.backends:
            if len(hits) >= limit:
                break
            try:
                raw = await asyncio.to_thread(
                    self._ddg_text, query, discovery_limit, backend
                )
            except Exception as exc:
                logger.warning(
                    "Discovery backend=%r failed for query=%r: %s",
                    backend,
                    query,
                    exc,
                )
                continue

            raw_total += len(raw)
            for item in raw:
                url = normalize_search_url(item.get("href"))
                if not url:
                    invalid += 1
                    if len(invalid_samples) < 5:
                        invalid_samples.append(item)
                elif url in seen:
                    duplicates += 1
                else:
                    seen.add(url)
                    hits.append(
                        SearchHit(
                            url=url,
                            title=(item.get("title") or "").strip(),
                            body=(item.get("body") or "").strip(),
                        )
                    )
                    if len(hits) >= limit:
                        break

        logger.info(
            "Discovery query=%r backends=%s raw=%d valid_unique=%d invalid=%d duplicates=%d",
            query,
            self.backends,
            raw_total,
            len(hits),
            invalid,
            duplicates,
        )
        if invalid_samples:
            logger.info("Invalid result samples (first 5): %s", invalid_samples)
        return hits
    # ------------------------------------------------------------------- crawling

    async def _fetch_html(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        try:
            response = await client.get(url, headers=headers_for(url))
        except httpx.TimeoutException:
            logger.info("Timeout (%.0fs): %s", self.timeout, url)
            return None
        except httpx.HTTPError as exc:
            logger.info("Fetch error for %s: %s", url, exc)
            return None

        if response.status_code != 200:
            logger.info("Non-200 (%d): %s", response.status_code, url)
            return None
        if "html" not in response.headers.get("content-type", "").lower():
            logger.info("Not HTML: %s", url)
            return None
        return response.text or None

    @staticmethod
    def _build_result(hit: SearchHit, rank: int, text: str, page_title: str) -> Result:
        """Build a result; `text` is empty when the page could not be crawled."""
        crawled = bool(text)
        full_text = text or hit.body
        return {
            "id": stable_id(hit.url),
            "title": hit.title or page_title or "Web Result",
            "url": hit.url,
            "snippet": make_snippet(full_text),
            "full_text": full_text,
            "crawled": crawled,
            "ai_score": PLACEHOLDER_AI_SCORE,
            "relevance_score": rank_score(rank),
            "final_score": rank_score(rank),
        }

    async def _process_hit(
        self,
        client: httpx.AsyncClient,
        semaphore: asyncio.Semaphore,
        hit: SearchHit,
        rank: int,
    ) -> Result:
        """Never raises: any failure falls back to the search-engine snippet."""
        text = page_title = ""
        try:
            async with semaphore:
                html = await self._fetch_html(client, hit.url)
            if html:
                text, page_title = await asyncio.to_thread(
                    extract_text_and_title, html, hit.url
                )
        except Exception:
            logger.exception("Unexpected crawl error: %s", hit.url)
        return self._build_result(hit, rank, text, page_title)

    async def search_and_crawl(self, query: str, limit: Optional[int] = None) -> List[Result]:
        limit = min(limit or self.max_results, self.max_results)
        hits = await self._discover(query, limit)
        if not hits:
            return []

        semaphore = asyncio.Semaphore(self.concurrency)
        async with httpx.AsyncClient(
            headers=DEFAULT_HEADERS,
            timeout=self.timeout,
            follow_redirects=True,
        ) as client:
            results = await asyncio.gather(
                *(self._process_hit(client, semaphore, hit, rank) for rank, hit in enumerate(hits))
            )

        crawled = sum(1 for r in results if r["crawled"])
        logger.info(
            "Crawl query=%r results=%d crawled=%d snippet_only=%d",
            query, len(results), crawled, len(results) - crawled,
        )
        return list(results)

    # --------------------------------------------------------------- JSONL export

    @staticmethod
    def _to_semantic_record(item: Result, index: int, query: str) -> Result:
        """Map a result to the RawCrawledDocument schema."""
        full_text = (item.get("full_text") or "").strip()
        return {
            "doc_id": item.get("id") or f"crawl_{index:04d}",
            "url": item["url"],
            "title": item.get("title", ""),
            "text": full_text or (item.get("snippet") or "").strip(),
            "metadata": {
                "query": query,
                "source": "duckduckgo_live",
                "has_full_text": bool(item.get("crawled")),
                "snippet": item.get("snippet", ""),
                "relevance_score": item.get("relevance_score", 0.0),
            },
        }

    async def crawl_to_jsonl(self, query: str, output_path: Union[str, Path]) -> int:
        """Crawl a query and write RawCrawledDocument records to a JSONL file."""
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

        logger.info("JSONL export wrote=%d file=%s", written, out_file)
        return written