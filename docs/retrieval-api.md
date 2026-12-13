# Search HTTP adapter

`retrieval.api.create_app(database, model_dir)` provides a standalone FastAPI app
with real hybrid search at `POST /api/v1/search`, matching the current team
route/field names. The model loads once during each
application lifespan; importing the module loads neither weights nor ML runtimes.
It uses the same BM25/E5/RRF settings as [hybrid search](hybrid-search.md).

## Run locally

Use the prepared standard CPython [semantic environment](e5-encoder.md), verified
local E5 model and [indexed database](corpus-indexing.md). API packages are optional:

```powershell
./build/semantic-venv/Scripts/python.exe -m pip install -r retrieval/requirements-api.txt
$env:HFS_DATABASE = (Resolve-Path data/e5-corpus-500.sqlite3).Path
$env:HFS_E5_MODEL_DIR = (Resolve-Path build/models/e5-small-v2).Path
$env:HFS_CORS_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000"
./build/semantic-venv/Scripts/python.exe -m uvicorn retrieval.api:create_app_from_env --factory --host 127.0.0.1 --port 8000 --workers 1
```

From another PowerShell terminal:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/search -ContentType application/json -Body '{"query":"How do I enable foreign key constraints in SQLite?","ai_strictness":0,"limit":5}'
```

Interactive OpenAPI documentation is at `http://127.0.0.1:8000/docs`.
`GET /health` reports liveness after successful startup; it does not assess
whether every currently stored page has embeddings. Missing/unsupported databases
fail startup before loading the model. The adapter opens an existing current-schema
database; prepare/migrate it with the indexing tools first.

## Request and response

The current team `backend` and `integration` branches define `query`,
`ai_strictness` (default 50) and `limit` (default 100, range 1–100). The versioned
adapter uses these names/defaults and applies the limit. **Send `ai_strictness: 0`
explicitly**, as the current frontend does. Unsupported nonzero strictness,
including the backend's default 50, produces 422. The crawler's stable `page_id`
maps to `id`; the response echoes query/strictness and contains results/total.
See the [pinned branch audit and remaining schema gap](team-integration.md).

```json
{
  "query": "How do I enable foreign key constraints in SQLite?",
  "ai_strictness": 0,
  "results": [
    {"id":"sha256:<exact crawler page_id>","title":"SQLite Foreign Key Support","url":"https://www.sqlite.org/foreignkeys.html","snippet":"Plain extracted text...","ai_score":null,"relevance_score":0.03278688524590164,"final_score":0.03278688524590164}
  ],
  "total": 1
}
```

`total` counts returned Top-K pages, rather than all potentially matching pages.
`ai_score` is null: retrieval relevance does not estimate AI authorship. The team's
current backend float field and frontend number type need to accept null before
full integration. `relevance_score` is the actual RRF score, not a probability.
With strictness 0, `final_score` equals it. The AI slider's unsupported capability
must be clear when connecting it. Rank provenance remains available through
`SearchService.search_pages` and the lower-level Python hybrid API.

The earlier `/api/search` route remains available with its original
`top_k` (default 10, range 1–1000), `excerpt`, `aiScore`, results/total contract
and strictness default 0. Use the versioned route for the current team frontend.

`HFS_CORS_ORIGINS` is a comma-separated explicit browser-origin list. An empty
list adds no CORS middleware. Allowed origins can send GET/POST with Content-Type;
this matches the frontend's JSON search request. See
[FastAPI's CORS explanation](https://fastapi.tiangolo.com/tutorial/cors/).

The request rejects extra fields and coerced numbers/booleans. Query text must
contain a word, fit 4096 characters/64 distinct words and the actual E5 512-token
budget including its prefix/special tokens. Paths, model selection, candidate
windows and RRF constants are server configuration, not request-controlled fields.
Results/excerpts are plain text; render them with normal escaping in the frontend.

| Condition | HTTP response |
| --- | --- |
| Valid query, including an empty indexed corpus | 200 with results and total |
| Invalid JSON/fields, blank query, token limit, unsupported AI filter | 422 |
| Stored pages missing embeddings for this model/body hash | 503, `detail.code=index_not_ready`, indexed/total page counts |
| Database becomes unavailable | 503, `detail.code=search_unavailable` |
| Unexpected encoder/ranking failure | 500, `detail.code=search_failed` |

Internal exception details go to server logs. An unready index is never silently
replaced with keyword-only results. Body updates invalidate readiness until
reindexed; metadata-only updates and deletions become visible on later requests.
Writes remain ingestion/administration operations through `PageStore` and
`index-jsonl`.

## Resource ownership and team integration

`SearchService(database, encoder)` is a framework-independent synchronous boundary
in `retrieval.service`. It receives a loaded encoder and creates/closes a fresh
`PageStore(..., read_only=True)` inside each request's thread. SQLite enforces
read-only access, current schema validation uses a read transaction, and all
ranking reads within a request retain the hybrid snapshot contract. A lock
serializes the shared model and retrieval; this small CPU baseline handles one
search at a time per service, rather than promising parallel inference throughput.

FastAPI's [lifespan context](https://fastapi.tiangolo.com/advanced/lifespan/) loads
the service before requests and releases the application reference at shutdown.
Its [synchronous handlers](https://fastapi.tiangolo.com/async/) run in worker
threads; CPU inference is not called directly on the async event loop.
Multiple server processes each load their own model. Use one worker for the
measured local baseline. The schema/connection restriction follows
[Python's SQLite thread ownership](https://docs.python.org/3/library/sqlite3.html#sqlite3.connect).

The team's backend/frontend files are unchanged. During coordinated integration,
the backend can create one `SearchService` in its lifespan and call `search` from
a sync handler (or explicitly offload it from an async handler), retaining its
own schemas, routing and deployment configuration. `search_pages` returns the
scored `HybridPage` records needed for the current team's result fields. The
standalone app supplies the versioned contract and explicit CORS configuration;
the backend's live-crawler replacement and nullable authorship fields still need
coordinated integration, as detailed in the [branch audit](team-integration.md).

## Validation, 2026-12-13

Eight standard-library service tests cover thread ownership/serialization, read-only
files/schema/write locks, validation, error classification and the update →
invalidation → reindex → search → delete → service restart cycle and preservation
of actual RRF scores/source ranks. They join the
default CTest suite as `retrieval.service`, without HTTP/ML dependencies.

Twelve optional HTTP tests use real SQLite and explicit unit vectors; one more
test runs the public lifecycle demo with an explicit control-flow encoder:

```sh
python -m pip install -r retrieval/requirements-api-test.txt
python -B -m unittest discover -s retrieval/api_tests -v
```

They cover lifespan/model reuse, the team wire shape, validation, readiness,
internal errors, missing database behavior, versioned limits/score mapping,
CORS preflight and a health request during blocked inference. These tests are
separate from the default cross-platform CI.

A local Windows/CPython 3.14.2 Uvicorn process also served a consistent copy of the
real 500-page/3849-vector index with the pinned E5 model. Foreign-key, kernel-bug
and GNU-pronunciation Top-5 IDs exactly matched the previous Python hybrid baseline
(roughly 1.0–1.2 seconds/request in this small run, not a latency benchmark).
The genuine tokenizer limit returned 422. Updating one copied page caused 503
with 499/500 indexed pages. The original database bytes stayed unchanged and the
temporary server was stopped. Corpus/model/test receipts remain local.
The full local Debug and Release suites passed 199/199 CTest entries each
(120 core Python tests inside the retrieval groups); all 13 optional API/demo
tests also passed. `pip check`
reported no dependency conflicts in the project's semantic environment.

The versioned route and [public lifecycle demo](../retrieval/examples/lifecycle_demo.py)
were also checked with real E5 after matching FastAPI 0.165.0/Uvicorn 0.54.0 to
`team/backend`. The standalone `/api/v1/search` run matched the same three
full-corpus Top-5 rankings, including the actual RRF scores and allowed-origin
response headers. The demo creates two local example records, checks update
invalidation/reindex/cache reuse/deletion, and reopens the persisted database
through a fresh app lifespan. It is not a process-restart or relevance benchmark.

```powershell
./build/semantic-venv/Scripts/python.exe -B -m retrieval.examples.lifecycle_demo --model-dir build/models/e5-small-v2
```

Install `requirements-api-test.txt` alongside the semantic packages for the demo's
in-process HTTP client. It prints a JSON report for seven steps and removes its
temporary corpus/database. It uses no existing user corpus and makes no live-site requests.
