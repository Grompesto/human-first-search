"""Team application using one prepared corpus search service per lifespan."""

from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

from app.api.v1.endpoints import search
from app.services.search_service import SearchService
from retrieval.api import load_search_service
from retrieval.e5 import E5Encoder


def create_app(database: str | Path | None = None, model_dir: str | Path | None = None,
               *, encoder_factory=E5Encoder) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app):
        configured_database = database or os.environ.get("HFS_DATABASE")
        configured_model = model_dir or os.environ.get("HFS_E5_MODEL_DIR")
        if not configured_database or not configured_model:
            raise ValueError("Set HFS_DATABASE and HFS_E5_MODEL_DIR before starting the backend")
        corpus = await run_in_threadpool(load_search_service, configured_database, configured_model,
                                         encoder_factory=encoder_factory)
        app.state.search_service = SearchService(corpus)
        try:
            yield
        finally:
            del app.state.search_service

    application = FastAPI(title="Human-first Search API", version="0.1.0",
                          description="Hybrid search over the prepared crawler corpus", lifespan=lifespan)
    origins = os.environ.get("HFS_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000,"
                             "http://localhost:3001,http://127.0.0.1:3001")
    application.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in origins.split(",") if x.strip()],
                               allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
    application.include_router(search.router, prefix="/api/v1", tags=["Search"])

    @application.get("/health")
    def health_check():
        return {"status": "ok"}

    return application


app = create_app()
