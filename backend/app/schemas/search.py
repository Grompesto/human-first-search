"""Share the versioned wire contract with the standalone retrieval adapter."""

from retrieval.api import V1SearchRequest as SearchRequest
from retrieval.api import V1SearchResponse as SearchResponse
from retrieval.api import V1SearchResult as SearchResultItem

__all__ = ["SearchRequest", "SearchResponse", "SearchResultItem"]
