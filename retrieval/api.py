"""Optional standalone FastAPI adapter; importing it never loads a model."""

from contextlib import asynccontextmanager, contextmanager
import logging
import os
from pathlib import Path
import sqlite3

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool

from .e5 import E5Encoder
from .hybrid import IndexNotReady
from .service import InvalidSearchRequest, SearchService
from .store import PageStore

logger = logging.getLogger(__name__)


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(strict=True, min_length=1, max_length=4096)
    ai_strictness: int = Field(default=0, strict=True, ge=0, le=100)
    top_k: int = Field(default=10, strict=True, ge=1, le=1000)


class SearchResult(BaseModel):
    id: str
    title: str
    url: str
    excerpt: str
    aiScore: None = None


class SearchResponse(BaseModel):
    results: list[SearchResult]
    total: int


class V1SearchRequest(BaseModel):
    """The backend/integration branches' request names and defaults."""
    model_config = ConfigDict(extra="forbid")
    query: str = Field(strict=True, min_length=1, max_length=4096)
    ai_strictness: int = Field(default=0, strict=True, ge=0, le=100)
    limit: int = Field(default=100, strict=True, ge=1, le=100)


class V1SearchResult(BaseModel):
    id: str
    title: str
    url: str
    snippet: str
    # Unknown authorship needs a nullable field when integrating the team schema.
    ai_score: float | None = None
    relevance_score: float
    final_score: float


class V1SearchResponse(BaseModel):
    query: str
    ai_strictness: int
    total: int
    results: list[V1SearchResult]


@contextmanager
def search_errors():
    """Keep both HTTP contracts consistent without changing core exceptions."""
    try:
        yield
    except InvalidSearchRequest as error:
        raise HTTPException(422, detail={"code": "invalid_search_request", "message": str(error)}) from error
    except IndexNotReady as error:
        raise HTTPException(503, detail={"code": "index_not_ready", "indexed_pages": error.indexed_pages,
                                         "total_pages": error.total_pages}) from error
    except (sqlite3.Error, OSError) as error:
        logger.exception("Retrieval database unavailable")
        raise HTTPException(503, detail={"code": "search_unavailable"}) from error
    except Exception as error:
        logger.exception("Unexpected retrieval failure")
        raise HTTPException(500, detail={"code": "search_failed"}) from error


def load_search_service(database: str | Path, model_dir: str | Path, *, encoder_factory=E5Encoder) -> SearchService:
    """Shared startup path for standalone and team backend applications."""
    database, model_dir = Path(database).resolve(), Path(model_dir).resolve()
    with PageStore(database, read_only=True):
        pass
    return SearchService(database, encoder_factory(model_dir))


def create_app(database: str | Path, model_dir: str | Path, *, encoder_factory=E5Encoder,
               cors_origins: tuple[str, ...] = ()) -> FastAPI:
    """Load one verified local encoder per application lifespan/process."""
    database, model_dir = Path(database).resolve(), Path(model_dir).resolve()

    def load_service():
        return load_search_service(database, model_dir, encoder_factory=encoder_factory)

    @asynccontextmanager
    async def lifespan(app):
        app.state.search_service = await run_in_threadpool(load_service)
        try:
            yield
        finally:
            del app.state.search_service

    app = FastAPI(title="Human-first Search retrieval", lifespan=lifespan)
    if cors_origins:
        app.add_middleware(CORSMiddleware, allow_origins=list(cors_origins),
                           allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

    @app.get("/health")
    def health():
        # Liveness after startup, not a promise that every current page is indexed.
        return {"status": "ok"}

    @app.post("/api/search", response_model=SearchResponse)
    def search(request: SearchRequest):
        # FastAPI dispatches sync handlers to workers: CPU inference must not run
        # directly on the event loop, and each service call owns its connection.
        with search_errors():
            return app.state.search_service.search(request.query, top_k=request.top_k,
                                                    ai_strictness=request.ai_strictness)

    @app.post("/api/v1/search", response_model=V1SearchResponse)
    def search_v1(request: V1SearchRequest):
        with search_errors():
            hits = app.state.search_service.search_pages(request.query, top_k=request.limit,
                                                         ai_strictness=request.ai_strictness)
            # With authorship unknown and strictness=0, final ranking equals RRF.
            items = [V1SearchResult(id=hit.page_id, title=hit.title, url=hit.url,
                                    snippet=hit.excerpt, ai_score=None,
                                    relevance_score=hit.score, final_score=hit.score) for hit in hits]
            return V1SearchResponse(query=request.query, ai_strictness=request.ai_strictness,
                                     total=len(items), results=items)

    return app


def create_app_from_env() -> FastAPI:
    """Uvicorn --factory entry point; paths are server configuration, never request fields."""
    database, model_dir = os.environ.get("HFS_DATABASE"), os.environ.get("HFS_E5_MODEL_DIR")
    if not database or not model_dir:
        raise ValueError("Set HFS_DATABASE and HFS_E5_MODEL_DIR before starting the API")
    origins = tuple(origin.strip() for origin in os.environ.get("HFS_CORS_ORIGINS", "").split(",")
                    if origin.strip())
    return create_app(database, model_dir, cors_origins=origins)
