export interface SearchRequest {
  query: string;
  ai_strictness: number;
  limit?: number;
}

export interface SearchResult {
  id: string;
  title: string;
  url: string;
  snippet: string;
  ai_score: number | null;
  relevance_score: number;
  final_score: number;
}

export interface SearchResponse {
  query: string;
  ai_strictness: number;
  total: number;
  results: SearchResult[];
}
