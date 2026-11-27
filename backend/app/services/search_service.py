from app.integrations.crawler_client import CrawlerCorpusProvider

class SearchService:
    def __init__(self):
        self.provider = CrawlerCorpusProvider(jsonl_path="../data/corpus.jsonl")

    async def search(self, query: str, ai_strictness: int) -> list:
        raw_docs = await self.provider.fetch_documents(query)
        
        if not raw_docs:
            return []
        
        processed_results = []
        strictness_factor = ai_strictness / 100.0

        for doc in raw_docs:
            relevance = doc["relevance_score"]
            
            if relevance <= 0:
                continue

            ai_score = doc["ai_score"]
            
            penalty = ai_score * strictness_factor * 0.8
            final_score = max(0.0, relevance - penalty)

            doc_item = {
                **doc,
                "final_score": round(final_score, 4)
            }
            processed_results.append(doc_item)

        processed_results.sort(key=lambda x: x["final_score"], reverse=True)
        
        return processed_results