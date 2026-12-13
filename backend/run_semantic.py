from pathlib import Path

import numpy as np

from app.semantic.config import EmbeddingConfig, ChunkingConfig
from app.semantic.engine import SemanticEngine
from app.semantic.chunking.huggingface_tokenizer import HuggingFaceTokenizer


BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "data" / "crawled_live.jsonl"

TEST_QUERY = "How does semantic search work?"


def main():
    embedding_config = EmbeddingConfig(
        model_name="Qwen/Qwen3-Embedding-0.6B",
        model_revision="main",
        dimension=1024,
        normalize_embeddings=True,
        max_sequence_length=512,
        batch_size=1,
        device="cuda",
        trust_remote_code=False,
        query_instruction=(
            "Given a web search query, retrieve relevant passages "
            "that answer the query"
        ),
        document_instruction=None,
    )

    chunking_config = ChunkingConfig(
        chunk_size=400,
        chunk_overlap=60,
        min_chunk_size=100,
        short_document_threshold=350,
    )

    print("Initializing tokenizer...")

    tokenizer = HuggingFaceTokenizer(
        model_name=embedding_config.model_name,
        revision=embedding_config.model_revision,
    )

    print("Initializing Semantic Engine...")

    engine = SemanticEngine.from_config(
        embedding_config=embedding_config,
        chunking_config=chunking_config,
        tokenizer=tokenizer,
        config_version="semantic-v1",
    )

    print("Semantic Engine initialized successfully!")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"JSONL file not found: {INPUT_FILE}")

    print("\nProcessing documents...")

    total_chunks = 0
    processed_documents = set()
    embedding_dimension = None

    for encoded_chunk in engine.iter_process_jsonl(INPUT_FILE):
        chunk = encoded_chunk.chunk

        total_chunks += 1
        processed_documents.add(chunk.page_id)

        vector = np.asarray(
            encoded_chunk.dense_vector,
            dtype=np.float32,
        )

        embedding_dimension = len(vector)

        if total_chunks == 1:
            print("\nFirst chunk:")
            print(f"Page ID: {chunk.page_id}")
            print(f"URL: {chunk.url}")
            print(f"Chunk tokens: {chunk.token_count}")
            print(f"Embedding dimension: {len(vector)}")
            print(f"Embedding norm: {np.linalg.norm(vector):.6f}")

    print("\nDocument processing completed!")
    print(f"Documents with chunks: {len(processed_documents)}")
    print(f"Total chunks: {total_chunks}")
    print(f"Embedding dimension: {embedding_dimension}")

    print("\nEncoding test query...")

    encoded_query = engine.encode_query(TEST_QUERY)

    query_vector = np.asarray(
        encoded_query.dense_vector,
        dtype=np.float32,
    )

    print(f"Query: {encoded_query.raw_query}")
    print(f"Formatted query: {encoded_query.formatted_query}")
    print(f"Query dimension: {len(query_vector)}")
    print(f"Query norm: {np.linalg.norm(query_vector):.6f}")

    print("\nSemantic Pipeline completed successfully!")


if __name__ == "__main__":
    main()