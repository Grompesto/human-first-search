# Search HTTP adapter

`retrieval.api.create_app(database, model_dir)` provides a standalone FastAPI app
with real hybrid search at `POST /api/search`. The model loads once during each
application lifespan; importing the module loads neither weights nor ML runtimes.
It uses the same BM25/E5/RRF settings as [hybrid search](hybrid-search.md).

## Run locally

Use the prepared standard CPython [semantic environment](e5-encoder.md), verified
local E5 model and [indexed database](corpus-indexing.md). API packages are optional:

```powershell
./build/semantic-venv/Scripts/python.exe -m pip install -r retrieval/requirements-api.txt
$env:HFS_DATABASE = (Resolve-Path data/e5-corpus-500.sqlite3).Path
$env:HFS_E5_MODEL_DIR = (Resolve-Path build/models/e5-small-v2).Path
./build/semantic-venv/Scripts/python.exe -m uvicorn retrieval.api:create_app_from_env --factory --host 127.0.0.1 --port 8000 --workers 1
```

From another PowerShell terminal:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/search -ContentType application/json -Body '{"query":"How do I enable foreign key constraints in SQLite?","ai_strictness":0,"top_k":5}'
```

Interactive OpenAPI documentation is at `http://127.0.0.1:8000/docs`.
`GET /health` reports liveness after successful startup; it does not assess
whether every currently stored page has embeddings. Missing/unsupported databases
fail startup before loading the model. The adapter opens an existing current-schema
database; prepare/migrate it with the indexing tools first.

## Request and response

The inspected team backend at commit
[`3761240`](https://github.com/Grompesto/human-first-search/blob/37612403d1f25757a37cd5d57e54640d14864e72/backend/app/schemas/search.py)
defines `query`/`ai_strictness` and a response containing `results`/`total`. This
adapter preserves that response shape, maps the crawler's stable `page_id` to
`id`, and adds an optional request `top_k` (default 10, range 1–1000).

```json
{
  "results": [
    {"id":"sha256:<exact crawler page_id>","title":"SQLite Foreign Key Support","url":"https://www.sqlite.org/foreignkeys.html","excerpt":"Plain extracted text...","aiScore":null}
  ],
  "total": 1
}
```

`total` counts returned Top-K pages, rather than all potentially matching pages.
`aiScore` is always null: retrieval relevance does not estimate AI authorship.
`ai_strictness` defaults to 0; nonzero values receive 422 because this adapter
cannot apply that filter. Integrators must make that unsupported capability clear
when connecting the existing AI slider. Rank diagnostics remain available through
the lower-level Python hybrid API.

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
own schemas, routing and deployment configuration. The standalone app offers a
working HTTP contract/demo; frontend wiring and shared CORS/deployment settings
still need agreement with the backend owner.

## Validation, 2026-12-13

Seven new standard-library tests cover thread ownership/serialization, read-only
files/schema/write locks, validation, error classification and the update →
invalidation → reindex → search → delete → service restart cycle. They join the
default CTest suite as `retrieval.service`, without HTTP/ML dependencies.

Eight optional HTTP tests use real SQLite and explicit unit vectors:

```sh
python -m pip install -r retrieval/requirements-api-test.txt
python -B -m unittest discover -s retrieval/api_tests -v
```

They cover lifespan/model reuse, the team wire shape, validation, readiness,
internal errors, missing database behavior and a health request during blocked
inference. These HTTP tests are separate from the default cross-platform CI.

A local Windows/CPython 3.14.2 Uvicorn process also served a consistent copy of the
real 500-page/3849-vector index with the pinned E5 model. Foreign-key, kernel-bug
and GNU-pronunciation Top-5 IDs exactly matched the previous Python hybrid baseline
(roughly 1.0–1.2 seconds/request in this small run, not a latency benchmark).
The genuine tokenizer limit returned 422. Updating one copied page caused 503
with 499/500 indexed pages. The original database bytes stayed unchanged and the
temporary server was stopped. Corpus/model/test receipts remain local.
The full local Debug and Release suites passed 199/199 CTest entries each
(119 core Python tests inside the retrieval groups); all 11 offline real-E5
integration tests and the eight optional HTTP tests also passed. `pip check`
reported no dependency conflicts in the project's semantic environment.
