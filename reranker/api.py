from contextlib import asynccontextmanager

import torch
from fastapi import FastAPI, HTTPException
from sentence_transformers import CrossEncoder
from pydantic import BaseModel
from typing import List


if torch.cuda.is_available():
    DEVICE = "cuda"
elif torch.backends.mps.is_available():
    DEVICE = "mps"
else:
    DEVICE = "cpu"



@asynccontextmanager
async def lifespan(app: FastAPI):

    reranker = CrossEncoder("Qwen/Qwen3-Reranker-0.6B")

    reranker.to(DEVICE)
    reranker.eval()

    app.state.reranker = reranker

    yield

    del app.state.reranker


app = FastAPI(
    title="Rerank API",
    lifespan=lifespan
)

class RerankRequest(BaseModel):
    query: str
    documents: List[str]


@app.post("/predict")
def rerank(request: RerankRequest):
    try:
        pairs = [(request.query, doc) for doc in request.documents]
        return app.state.reranker.predict(pairs, activation_fn=torch.nn.Sigmoid()).tolist()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@app.get("/health")
def health():
    return {
        "status": "ok",
        "device": DEVICE
    }