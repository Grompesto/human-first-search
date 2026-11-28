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
        query_lower = query.lower().strip()
        query_terms = query_lower.split()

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
                    
                    title_match = query_lower in title_lower
                    term_matches_in_title = sum(1 for term in query_terms if term in title_lower)
                    term_matches_in_text = sum(1 for term in query_terms if term in text_lower)
                    
                    if not title_match and term_matches_in_title == 0 and term_matches_in_text == 0:
                        continue

                    relevance = 0.3
                    if title_match:
                        relevance = 1.0
                    elif term_matches_in_title > 0:
                        relevance = 0.8
                    else:
                        relevance = min(0.6, (term_matches_in_text / len(query_terms)) * 0.5 + 0.1)

                    snippet = ""
                    paragraphs = text.split("\n")
                    for p in paragraphs:
                        if any(term in p.lower() for term in query_terms) and len(p.strip()) > 40:
                            snippet = p.strip()
                            break
                    
                    if not snippet:
                        clean_text = " ".join([p for p in paragraphs if len(p.strip()) > 30 and "languages" not in p.lower()])
                        snippet = clean_text[:180] + "..." if len(clean_text) > 180 else clean_text

                    if len(snippet) > 200:
                        snippet = snippet[:200] + "..."

                    ai_score = 0.1 if "example" in url else 0.5

                    documents.append({
                        "id": doc_id,
                        "title": title,
                        "url": url,
                        "snippet": snippet or "No description available.",
                        "ai_score": ai_score,
                        "relevance_score": round(relevance, 2)
                    })
                except json.JSONDecodeError:
                    continue

        documents.sort(key=lambda x: x["relevance_score"], reverse=True)
        return documents