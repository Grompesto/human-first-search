import torch

from app.semantic.config import EmbeddingConfig
from app.semantic.model_factory import EmbeddingModelFactory


def main():
    config = EmbeddingConfig(
        model_name="Qwen/Qwen3-Embedding-0.6B",
        model_revision="main",
        dimension=1024,
        normalize_embeddings=True,
        max_sequence_length=512,
        batch_size=1,
        device="cuda",
        trust_remote_code=False,
    )

    print("Loading embedding model...")

    model = EmbeddingModelFactory.load(config)

    print("Model loaded successfully!")
    print("Embedding dimension:", model.get_embedding_dimension())
    print("Maximum sequence length:", model.max_seq_length)

    texts = [
        "Human-first search helps users find relevant information."
    ]

    embeddings = model.encode(
        texts,
        batch_size=1,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )

    print("Embedding shape:", embeddings.shape)
    print("Embedding norm:", torch.linalg.vector_norm(
        torch.tensor(embeddings[0])
    ).item())

    print("GPU:", torch.cuda.get_device_name(0))
    print("GPU memory allocated:",
          round(torch.cuda.memory_allocated(0) / 1024**2, 2), "MB")


if __name__ == "__main__":
    main()