# Team branch integration checkpoint — 2026-12-13

The primary team repository is
[Grompesto/human-first-search](https://github.com/Grompesto/human-first-search).
The fetched branches contain more current application work than the earlier
`main` checkpoint used by the initial standalone adapter.

| Branch | Inspected commit | Role in this checkpoint |
| --- | --- | --- |
| `main` | `37612403d1f25757a37cd5d57e54640d14864e72` | Earlier example search endpoint |
| `backend` | `9d4cfa70f96ea12c407fc8d2d046d7c287e5e6db` | Versioned API, CORS, live-search service and dependency pins |
| `frontend` | `4579a28918e7edcc386224902dcdba354aec1f8c` | UI calling `/api/v1/search` with `limit: 50` |
| `integration` | `734a2a709cde7c29b096388c406b3137329cf39f` | Combined backend/UI plus the Qwen semantic module |
| `crawler` | This branch's history | C++ corpus producer and SQLite/BM25/E5/RRF retrieval |

These are reviewed snapshots, not a claim that remote branches will remain fixed.
No backend/frontend/integration branch was merged or modified during this checkpoint.
Ongoing crawler/retrieval commits continue to the existing mirror and team `crawler`.

## HTTP contract now supported

The [backend route](https://github.com/Grompesto/human-first-search/blob/9d4cfa70f96ea12c407fc8d2d046d7c287e5e6db/backend/app/api/v1/endpoints/search.py)
uses `POST /api/v1/search`. The [schema](https://github.com/Grompesto/human-first-search/blob/9d4cfa70f96ea12c407fc8d2d046d7c287e5e6db/backend/app/schemas/search.py)
defines query, strictness default 50, and limit default 100 (1–100).
The frontend explicitly starts strictness at 0 and sends limit 50.

The standalone retrieval adapter now accepts those fields/defaults, applies
`limit`, echoes query/strictness and returns the versioned result names:

| Field | Retrieval value |
| --- | --- |
| `id` | Exact stable crawler `page_id` |
| `title`, `url` | Stored page metadata |
| `snippet` | Plain-text excerpt of the retrieved page |
| `ai_score` | null, because authorship is unknown |
| `relevance_score` | Actual higher-is-better RRF score |
| `final_score` | The same RRF score while strictness is 0 |

RRF scores are not probabilities. Unsupported nonzero strictness returns 422,
including an omitted field taking the team's default 50. Send 0 explicitly for
the available retrieval-only mode. The earlier `/api/search` contract stays usable.
The optional API dependency file now matches the inspected backend's FastAPI
0.165.0/Uvicorn 0.54.0, alongside its Starlette/Pydantic/AnyIO versions.

## Concrete remaining backend/UI changes

The current [backend service](https://github.com/Grompesto/human-first-search/blob/9d4cfa70f96ea12c407fc8d2d046d7c287e5e6db/backend/app/services/search_service.py)
still invokes live crawling per query. Its crawler supplies fixed AI/relevance
values. The endpoint currently does not pass `payload.limit` into that service.
The Qwen module in `integration` is separate from this endpoint's call path.

For coordinated integration, replace that search provider with a shared
`retrieval.service.SearchService` created once in backend lifespan. In its async
endpoint, offload the synchronous call, preserving the actual limit:

```python
hits = await run_in_threadpool(
    request.app.state.corpus_search.search_pages,
    payload.query,
    top_k=payload.limit,
    ai_strictness=payload.ai_strictness,
)
```

Import `run_in_threadpool` from `starlette.concurrency`; inject/request the shared
service through the backend's chosen dependency/lifespan arrangement. Map each
`HybridPage` using the table above and retain the adapter's error handling.
When running a merged checkout from its root, `python -m uvicorn app.main:app
--app-dir backend` makes both `app` and the root-level `retrieval` package importable.

The backend's `SearchResultItem.ai_score: float` currently rejects null. A check
against both pinned backend/integration schemas confirmed that this is the only
validation failure for a representative versioned retrieval response. It needs
`ai_score: float | None = None`; the frontend result interface likewise needs
`number | null`. The existing indicator already renders null as Unknown, but
the `human_first` sort subtracts numeric scores directly: it must explicitly
handle unknowns instead of treating null as zero. AI filtering/scoring still
requires its actual implementation and an agreed score scale.

The standalone app can be tested by the existing frontend request after setting
`HFS_CORS_ORIGINS` to its exact development origin; see [run instructions](retrieval-api.md).
This checkpoint validates HTTP requests/headers, not a merged browser application.

## Semantic representation boundary

The [integration model configuration](https://github.com/Grompesto/human-first-search/blob/734a2a709cde7c29b096388c406b3137329cf39f/backend/app/semantic/model_config.py)
selects Qwen3-Embedding-0.6B, revision `main`, dimension 1024 and CUDA. Our measured
local index uses pinned E5-small-v2, dimension 384 and CPU. Both document and
query encoders must share the same model/profile. Qwen query vectors must not
be passed to the E5 index; choosing Qwen requires a separately identified,
rebuilt index and matching query adapter.

The [team input schema](https://github.com/Grompesto/human-first-search/blob/734a2a709cde7c29b096388c406b3137329cf39f/backend/app/semantic/schemas/documents.py)
expects `doc_id`, URL, title, text and metadata; crawler schema 1 uses `page_id`
and additional top-level fields. Its normalizer also changes title/text spacing.
A future bridge must map IDs/metadata deliberately, keep source hashes separate
from normalized embedding inputs and include the actual normalization/chunking
configuration in vector identity. A direct unvalidated JSONL/vector copy would
lose these distinctions. The existing E5 index remains independently usable.

## Reproducible handoff

Run the [public lifecycle example](../retrieval/examples/lifecycle_demo.py):

```powershell
./build/semantic-venv/Scripts/python.exe -B -m retrieval.examples.lifecycle_demo --model-dir build/models/e5-small-v2
```

It uses the actual versioned HTTP route in-process, prepared local E5 and a fresh
temporary SQLite database. Seven reported steps cover indexing two example
records, search, a body update producing 503, reindexing with a stable ID,
unchanged-vector reuse, deletion and a new application lifespan reading the
persisted deletion. The model stays loaded once; this checks application/store
restart, not a separate process restart or ranking quality. Temporary data is
cleaned up and the 500-page development corpus is not an input to this example.

The same flow passed with real E5 and with an explicit unit-vector control-flow
fixture. Versioned HTTP, score mapping, limit validation and CORS have dedicated
optional tests; core service tests remain in the cross-platform CTest suite.
