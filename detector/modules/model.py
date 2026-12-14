from pathlib import Path
import json
import sys
import types

import joblib
import torch
import torch.nn.functional as F
from transformers import AutoConfig, AutoTokenizer, AutoModel

try:
    from .extract_features import extract_linguistic_features
    from .tools import normalize
except ImportError:
    from modules.extract_features import extract_linguistic_features
    from modules.tools import normalize

try:
    from peft import LoraConfig, get_peft_model, PeftModel
except ImportError:
    LoraConfig = get_peft_model = PeftModel = None


def _ensure_xformers_swiglu():
    """Register a pure-PyTorch SwiGLU fallback when xformers is unavailable."""
    try:
        from xformers.ops import SwiGLU  # noqa: F401
        return
    except ImportError:
        pass

    class SwiGLU(torch.nn.Module):
        def __init__(
            self,
            in_features: int,
            hidden_features: int,
            out_features: int = None,
            bias: bool = True,
            *,
            _pack_weights: bool = True,
        ) -> None:
            super().__init__()
            out_features = out_features or in_features
            hidden_features = hidden_features or in_features
            if _pack_weights:
                self.w12 = torch.nn.Linear(in_features, 2 * hidden_features, bias=bias)
            else:
                self.w12 = None
                self.w1 = torch.nn.Linear(in_features, hidden_features, bias=bias)
                self.w2 = torch.nn.Linear(in_features, hidden_features, bias=bias)
            self.w3 = torch.nn.Linear(hidden_features, out_features, bias=bias)
            self.hidden_features = hidden_features
            self.out_features = out_features
            self.in_features = in_features

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            if self.w12 is not None:
                x1, x2 = self.w12(x).chunk(2, dim=-1)
            else:
                x1, x2 = self.w1(x), self.w2(x)
            return self.w3(F.silu(x1) * x2)

    xformers_mod = sys.modules.get("xformers")
    if xformers_mod is None:
        xformers_mod = types.ModuleType("xformers")
        sys.modules["xformers"] = xformers_mod

    ops_mod = getattr(xformers_mod, "ops", None) or sys.modules.get("xformers.ops")
    if ops_mod is None:
        ops_mod = types.ModuleType("xformers.ops")
        sys.modules["xformers.ops"] = ops_mod
        xformers_mod.ops = ops_mod

    ops_mod.SwiGLU = SwiGLU


def _build_backbone(model_path, model_options=None, load_pretrained=True):
    """Instantiate the transformer backbone from pretrained weights or config."""
    _ensure_xformers_swiglu()
    options = dict(model_options or {})
    if load_pretrained:
        return AutoModel.from_pretrained(model_path, dtype=torch.float32, **options)

    backbone_config = AutoConfig.from_pretrained(model_path, **options)
    from_config_kwargs = {}
    if "trust_remote_code" in options:
        from_config_kwargs["trust_remote_code"] = options["trust_remote_code"]
    if "revision" in options:
        from_config_kwargs["code_revision"] = options["revision"]
    model = AutoModel.from_config(backbone_config, **from_config_kwargs)
    for tensor in list(model.parameters()) + list(model.buffers()):
        if tensor.is_floating_point() and tensor.dtype != torch.float32:
            tensor.data = tensor.data.to(dtype=torch.float32)
    return model


def define_tokenizer(model_path):
    return AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)

class Detector(torch.nn.Module):
    def __init__(self, model_path, tokenizer, max_token_length, device=None, preprocessor=None, feature_columns=None, results=None,
                 use_lora=False, model_options=None, load_pretrained=True):
        super().__init__()
        # AMP keeps trainable weights in FP32 and casts operations through autocast.
        self.model = _build_backbone(model_path, model_options=model_options, load_pretrained=load_pretrained)
        self.model_path = model_path
        self.model_options = dict(model_options) if model_options else None
        self.tokenizer = tokenizer
        self.preprocessor = preprocessor
        self.results = results
        if device is None:
            if torch.cuda.is_available():
                self.device = "cuda"
            else:
                self.device = "cpu"
        else:
            self.device = device
        self.max_token_length = max_token_length
        if feature_columns is None:
            self.detection_layer = torch.nn.Linear(self.model.config.hidden_size, 2)
            self.feature_columns = feature_columns
        else:
            self.feature_columns = feature_columns
            self.detection_layer = torch.nn.Linear(self.model.config.hidden_size + len(feature_columns), 2)
        if use_lora:
            if LoraConfig is None or get_peft_model is None:
                raise ImportError("peft is required when use_lora=True")
            config_lora = LoraConfig(
                r=8,
                lora_alpha=32,
                target_modules=["query_proj", "value_proj"],
                lora_dropout=0.05,
                bias="none"
            )
            self.model = get_peft_model(self.model, config_lora)

    def forward(self, encoding, linguistic_features=None):

        if linguistic_features is None and self.feature_columns is not None:
            raise ValueError("Features are expected")
        elif linguistic_features is not None:
            if self.feature_columns is None:
                raise ValueError("No features expected")


        outputs = self.model(**encoding)

        hidden = outputs.last_hidden_state

        cls_embeddings = hidden[:, 0, :]

        if linguistic_features is None:
            logits = self.detection_layer(cls_embeddings)

        else:

            combined_features = torch.cat([cls_embeddings, linguistic_features], dim=1)
            logits = self.detection_layer(combined_features)

        return logits

class HybridDetector(torch.nn.Module):
    def __init__(self, model_path, tokenizer, max_token_length, feature_columns=None, preprocessor=None, device=None,
                 results=None, use_lora=False, model_options=None, load_pretrained=True):
        super().__init__()
        # AMP keeps trainable weights in FP32 and casts operations through autocast.
        self.model = _build_backbone(model_path, model_options=model_options, load_pretrained=load_pretrained)
        self.model_path = model_path
        self.model_options = dict(model_options) if model_options else None
        self.tokenizer = tokenizer
        self.preprocessor = preprocessor
        self.results = results
        if device is None:
            if torch.cuda.is_available():
                self.device = "cuda"
            else:
                self.device = "cpu"
        else:
            self.device = device

        self.max_token_length = max_token_length
        self.feature_columns = feature_columns

        combined_size = self.model.config.hidden_size + len(feature_columns)\
        if feature_columns is not None else self.model.config.hidden_size

        intermediate_size = combined_size // 2

        self.detection_layer = torch.nn.Sequential(
            torch.nn.Linear(combined_size, intermediate_size),
            torch.nn.LayerNorm(intermediate_size),
            torch.nn.GELU(),
            torch.nn.Dropout(0.1),
            torch.nn.Linear(intermediate_size, 2)
        )

        if use_lora:
            if LoraConfig is None or get_peft_model is None:
                raise ImportError("peft is required when use_lora=True")
            config_lora = LoraConfig(
                r=8,
                lora_alpha=32,
                target_modules=["query_proj", "value_proj"],
                lora_dropout=0.05,
                bias="none"
            )
            self.model = get_peft_model(self.model, config_lora)

    def forward(self, encoding, linguistic_features=None):

        outputs = self.model(**encoding)

        hidden = outputs.last_hidden_state

        cls_embeddings = hidden[:, 0, :]

        combined_features = torch.cat([cls_embeddings, linguistic_features], dim=1) \
        if linguistic_features is not None else cls_embeddings

        logits = self.detection_layer(combined_features)

        return logits


def load_model(saved_model_path, model_type=None):

    saved_model_path = Path(saved_model_path)

    saved_model = saved_model_path / "model.pt"

    with open(saved_model_path / "config.json", "r") as f:
        config = json.load(f)

    model_type = model_type or config.get("detector_type") or config.get("head") or "linear"
    if model_type not in ["hybrid", "linear"]:
        raise IOError("model_type must be either 'hybrid' or 'linear'")

    features = config["features"]
    model_path = config["model_path"]
    max_token_length = config["max_token_length"]
    model_options = config.get("model_options") or {}
    tokenizer = AutoTokenizer.from_pretrained(
        saved_model_path / "tokenizer",
        trust_remote_code=model_options.get("trust_remote_code", False),
    )
    try:
        preprocessor = joblib.load(saved_model_path / "preprocessor.joblib")
    except FileNotFoundError:
        if features is not None:
            raise IOError(f"Preprocessor file is missing for a model with linguistic features")
        preprocessor = None

    if model_type == "hybrid":
        detector = HybridDetector(
        model_path=model_path,
        feature_columns=features,
        tokenizer=tokenizer,
        preprocessor=preprocessor,
        max_token_length=max_token_length,
        model_options=model_options,
        load_pretrained=False)
    elif model_type == "linear":
        detector = Detector(
        model_path=model_path,
        feature_columns=features,
        tokenizer=tokenizer,
        preprocessor=preprocessor,
        max_token_length=max_token_length,
        model_options=model_options,
        load_pretrained=False)

    if config.get("use_lora", False):
        if LoraConfig is None or get_peft_model is None:
            raise ImportError("peft is required to load a LoRA checkpoint")
        lora_config = LoraConfig.from_pretrained(saved_model_path / "lora")
        detector.model = get_peft_model(detector.model, lora_config)

    state_dict = torch.load(
        saved_model,
        map_location="cpu",
        weights_only=True,
    )

    detector.load_state_dict(state_dict)
    detector.eval()
    return detector


@torch.inference_mode()
def predict_batch(detector, texts: list[str]):
    if not texts or any(
        not isinstance(t, str) or not t.strip()
        for t in texts
    ):
        raise ValueError("Expected non-empty texts")

    device = next(detector.parameters()).device
    feature_columns = detector.feature_columns

    encoding = detector.tokenizer(
        texts,
        padding=True,
        truncation=True,
        max_length=detector.max_token_length,
        return_tensors="pt",
    ).to(device)

    linguistic_features = None

    if feature_columns is not None:
        features = extract_linguistic_features(
            texts,
            feature_columns
        )

        features, _ = normalize(
            features,
            features=feature_columns,
            preprocessor=detector.preprocessor,
        )

        linguistic_features = torch.tensor(
            features[feature_columns].to_numpy(),
            dtype=torch.float32,
            device=device,
        )

    logits = detector(encoding, linguistic_features)
    probabilities = logits.softmax(dim=1).cpu()

    return [
        {
            "label": p.argmax().item(),
            "human_score": p[0].item(),
            "ai_score": p[1].item(),
        }
        for p in probabilities
    ]