from app.semantic.config import EmbeddingConfig

QWEN_CONFIG = EmbeddingConfig(
    model_name="Qwen/Qwen3-Embedding-0.6B",
    model_revision="main",
    dimension=1024,
    normalize_embeddings=True,
    max_sequence_length=512,
    batch_size=1,
    device="cuda",
    trust_remote_code=False,
)