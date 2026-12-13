from typing import List, Optional
import torch
from sentence_transformers import SentenceTransformer
from backend.app.semantic.schemas import SemanticChunk, EncodedQuery


DEFAULT_QUERY_INSTRUCTION = (
    "Given a web search query, retrieve relevant passages that answer the query"
)


class Qwen3Embedder:
    def __init__(
        self,
        model_name: str = "Qwen/Qwen3-Embedding-0.6B",
        device: Optional[str] = None,
        batch_size: int = 32,
        max_seq_length: int = 1024,
        truncate_dim: Optional[int] = None,
        query_instruction: str = DEFAULT_QUERY_INSTRUCTION,
    ):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.batch_size = batch_size
        self.query_instruction = query_instruction

        model_kwargs = {}
        if self.device == "cuda":
            model_kwargs["dtype"] = (
                torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
            )
        else:
            model_kwargs["dtype"] = torch.float32

        self.model = SentenceTransformer(
            model_name,
            device=self.device,
            truncate_dim=truncate_dim,
            model_kwargs=model_kwargs,
        )
        self.model.max_seq_length = max_seq_length

    def format_query(self, query: str) -> str:
        clean_q = " ".join(query.strip().split())
        return f"Instruct: {self.query_instruction}\nQuery: {clean_q}"

    def encode_query(self, query: str) -> EncodedQuery:
        formatted = self.format_query(query)
        vector = self.model.encode(
            formatted,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        return EncodedQuery(
            raw_query=query,
            formatted_query=formatted,
            dense_vector=vector.tolist(),
        )

    def encode_queries(self, queries: List[str]) -> List[EncodedQuery]:
        formatted_list = [self.format_query(q) for q in queries]
        vectors = self.model.encode(
            formatted_list,
            batch_size=self.batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return [
            EncodedQuery(
                raw_query=raw_q,
                formatted_query=fmt_q,
                dense_vector=vec.tolist(),
            )
            for raw_q, fmt_q, vec in zip(queries, formatted_list, vectors)
        ]

    def encode_chunks(self, chunks: List[SemanticChunk]) -> List[SemanticChunk]:
        if not chunks:
            return []

        texts = [c.embedding_text for c in chunks]
        vectors = self.model.encode(
            texts,
            batch_size=self.batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        for chunk, vec in zip(chunks, vectors):
            chunk.dense_vector = vec.tolist()
        return chunks