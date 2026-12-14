from contextlib import asynccontextmanager
from pathlib import Path
import json
import os
from typing import List

import torch
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .modules.model import load_model, predict, predict_batch


MODEL_PATH = Path(
    os.getenv("DETECTOR_MODEL_PATH", Path(__file__).resolve().parent / "modules" / "checkpoint")
)
if torch.cuda.is_available():
    DEVICE = "cuda"
elif torch.backends.mps.is_available():
    DEVICE = "mps"
else:
    DEVICE = "cpu"


@asynccontextmanager
async def lifespan(app: FastAPI):
    with open(MODEL_PATH / "config.json") as f:
        config = json.load(f)

    model_type = config.get("detector_type") or config.get("head") or "linear"
    detector = load_model(
        MODEL_PATH,
        model_type=model_type
    )

    detector.to(DEVICE)
    detector.eval()

    app.state.detector = detector

    yield

    del app.state.detector


app = FastAPI(
    title="AI Detection API",
    lifespan=lifespan
)


class DetectionRequest(BaseModel):
    texts: List[str]


@app.post("/predict")
def detect(request: DetectionRequest):
    try:
        return predict_batch(app.state.detector, request.texts)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/health")
def health():
    return {
        "status": "ok",
        "device": DEVICE
    }