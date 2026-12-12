"""Search primitives shared by the future indexer and API adapter."""

from .chunking import TextChunk, split_text
from .e5 import E5Encoder, download_e5
from .fusion import FusedPage, reciprocal_rank_fusion
from .hybrid import HybridPage, HybridSearch, IndexNotReady
from .ingest import CorpusImportError, import_jsonl
from .indexing import IndexingError, IndexReport, index_jsonl
from .keyword import KeywordPage
from .semantic import SemanticPage
from .store import PageStore

__all__ = ["CorpusImportError", "E5Encoder", "FusedPage", "HybridPage", "HybridSearch",
           "IndexNotReady", "IndexingError", "IndexReport",
           "KeywordPage", "PageStore", "SemanticPage", "TextChunk", "download_e5",
           "import_jsonl", "index_jsonl", "reciprocal_rank_fusion", "split_text"]
