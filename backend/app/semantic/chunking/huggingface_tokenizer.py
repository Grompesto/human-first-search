from transformers import AutoTokenizer

from app.semantic.chunking.tokenizer import TokenSpan, Tokenizer


class HuggingFaceTokenizer(Tokenizer):
    """
    Tokenizer adapter based on Hugging Face fast tokenizers.
    """

    def __init__(
        self,
        model_name: str,
        revision: str | None = None,
    ):
        self._tokenizer = AutoTokenizer.from_pretrained(
            model_name,
            revision=revision,
            use_fast=True,
            trust_remote_code=False,
        )

        if not self._tokenizer.is_fast:
            raise ValueError(
                f"Model '{model_name}' does not provide a fast tokenizer"
            )

    def encode_with_offsets(self, text: str) -> list[TokenSpan]:
        if not text:
            return []

        encoded = self._tokenizer(
            text,
            add_special_tokens=False,
            return_offsets_mapping=True,
            truncation=False,
        )

        token_ids = encoded["input_ids"]
        offsets = encoded["offset_mapping"]

        return [
            TokenSpan(
                token_id=token_id,
                start=start,
                end=end,
            )
            for token_id, (start, end) in zip(token_ids, offsets)
            if start != end
        ]