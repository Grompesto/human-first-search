import logging

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.translation.router import (
    router as translation_router,
    translation_service,
)

from app.api.v1.endpoints import search


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

for noisy in ("httpx", "httpcore", "primp"):
    logging.getLogger(noisy).setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await translation_service.initialize()

    logging.info("Translation cache initialized.")

    yield


app = FastAPI(
    title="Human-first Search API",
    version="0.1.0",
    description="Backend prototype with AI-content strictness ranking",
    lifespan=lifespan,
)


ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(
    translation_router,
    prefix="/api/v1"
)

app.include_router(
    search.router,
    prefix="/api/v1",
    tags=["Search"]
)


@app.get("/health")
def health_check():
    return {"status": "ok"}