import json
import os
from typing import List, Dict

class CrawlerCorpusProvider:
    def __init__(self, jsonl_path: str = "../data/corpus.jsonl"):
        self.jsonl_path = jsonl_path

    async def fetch_documents(self, query: str) -> List[Dict]:
        if not os.path.exists(self.jsonl_path):
            return []

        documents = []
        query_terms = query.lower().split()

        if not query_terms:
            return []

        with open(self.jsonl_path, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                    
                    doc_id = record.get("page_id", "unknown_id")
                    title = record.get("title", "No Title")
                    url = record.get("url", "")
                    text = record.get("text", "")
                    
                    text_lower = text.lower()
                    title_lower = title.lower()
                    
                    matches = sum(1 for term in query_terms if term in title_lower or term in text_lower)
                    
                    if matches == 0:
                        continue

                    relevance = min(1.0, (matches / len(query_terms)) * 0.9 + 0.1)

                    snippet = text[:150] + "..." if len(text) > 150 else text
                    ai_score = 0.1 if "example" in url else 0.5

                    documents.append({
                        "id": doc_id,
                        "title": title,
                        "url": url,
                        "snippet": snippet,
                        "ai_score": ai_score,
                        "relevance_score": round(relevance, 2)
                    })
                except json.JSONDecodeError:
                    continue

        return documents