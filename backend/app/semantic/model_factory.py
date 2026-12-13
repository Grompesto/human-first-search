from typing import Any

import torch
from sentence_transformers import SentenceTransformer

from app.semantic.config import EmbeddingConfig


class EmbeddingModelFactory:

    @staticmethod
    def load(
        config: EmbeddingConfig,
        device: str | None = None,
    ) -> Any:

        selected_device = EmbeddingModelFactory._resolve_device(
            config=config,
            device=device,
        )

        model = SentenceTransformer(
            config.model_name,
            revision=config.model_revision,
            trust_remote_code=config.trust_remote_code,
            truncate_dim=config.dimension,
            device=selected_device,
        )

        EmbeddingModelFactory._validate_model(
            model=model,
            config=config,
        )

        actual_device = str(model.device)

        actual_device = str(model.device)

        if selected_device == "cuda":
            device_matches = actual_device.startswith("cuda")
        else:
            device_matches = actual_device == selected_device

        if not device_matches:
            raise RuntimeError(
                f"Expected model on {selected_device}, but got {actual_device}"
            )

        return model

    @staticmethod
    def _resolve_device(
        config: EmbeddingConfig,
        device: str | None,
    ) -> str:

        requested_device = device or config.device

        if requested_device == "auto":
            return "cuda" if torch.cuda.is_available() else "cpu"

        if requested_device == "cuda" and not torch.cuda.is_available():
            raise RuntimeError(
                "CUDA was requested but is not available"
            )

        if requested_device not in ("cuda", "cpu"):
            raise ValueError(
                f"Unsupported device: {requested_device}"
            )

        return requested_device

    @staticmethod
    def _validate_model(
        model: Any,
        config: EmbeddingConfig,
    ) -> None:

        actual_dimension = model.get_embedding_dimension()

        if actual_dimension != config.dimension:
            raise ValueError(
                f"Embedding dimension mismatch: "
                f"expected {config.dimension}, "
                f"got {actual_dimension}"
            )

        actual_max_length = model.max_seq_length

        if actual_max_length is None:
            raise ValueError(
                "Model does not expose max_seq_length"
            )

        model.max_seq_length = min(
            config.max_sequence_length,
            actual_max_length,
        )