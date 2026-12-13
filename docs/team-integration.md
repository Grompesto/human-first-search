# Team branch integration checkpoint — 2026-12-13

**Current `crawler` result:** the team application is merged and wired to the E5
index. See [running the application and browser validation](running-application.md).
The immutable source snapshots below explain what was integrated and changed.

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
Merge commit `084108f` makes the original integration/backend/frontend commits
ancestors of `crawler`; their source-branch heads remain unchanged. Current
crawler code was retained in conflicts and generated caches/data were excluded
from the merge snapshot. Publishing is restricted to team `crawler` only.

## HTTP contract now supported

The [backend route](https://github.com/Grompesto/human-first-search/blob/9d4cfa70f96ea12c407fc8d2d046d7c287e5e6db/backend/app/api/v1/endpoints/search.py)
uses `POST /api/v1/search`. The [schema](https://github.com/Grompesto/human-first-search/blob/9d4cfa70f96ea12c407fc8d2d046d7c287e5e6db/backend/app/schemas/search.py)
defines query, strictness default 50, and limit default 100 (1–100).
The frontend explicitly starts strictness at 0 and sends limit 50.

The integrated backend and adapter use those fields, with strictness default 0, and apply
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
including an explicit value 50. The default 0 selects the available retrieval-only
mode. The earlier standalone `/api/search` contract stays usable.
The optional API dependency file now matches the inspected backend's FastAPI
0.165.0/Uvicorn 0.54.0, alongside its Starlette/Pydantic/AnyIO versions.

## Source checkpoint and completed backend/UI wiring

The current [backend service](https://github.com/Grompesto/human-first-search/blob/9d4cfa70f96ea12c407fc8d2d046d7c287e5e6db/backend/app/services/search_service.py)
at the pinned source commit invokes live crawling per query. Its crawler supplies fixed AI/relevance
values. The endpoint currently does not pass `payload.limit` into that service.
The Qwen module in `integration` is separate from this endpoint's call path.

In `crawler`, that provider is now replaced with a shared
`retrieval.service.SearchService` created once in backend lifespan. The async
endpoint passes the actual limit to its backend adapter:

```python
results = await service.search(payload.query, payload.ai_strictness, limit=payload.limit)
```

The backend adapter offloads `search_pages` with `run_in_threadpool`, maps each
`HybridPage` using the table above and shares HTTP error handling with the
standalone adapter. Requests reuse the lifespan service through a dependency.
When running a merged checkout from its root, `python -m uvicorn app.main:app
--app-dir backend` makes both `app` and the root-level `retrieval` package importable.

The source backend's `SearchResultItem.ai_score: float` rejected null. A check
against both pinned backend/integration schemas confirmed that this is the only
validation failure for a representative versioned retrieval response. In this
branch, the backend shares the nullable versioned schema and the frontend uses
`number | null`. Unknown labels render correctly and unavailable AI controls are
disabled. The sorting helper explicitly distinguishes unknown from measured zero.
AI filtering/scoring still requires an implementation and agreed score scale.

The standalone app can be tested by the existing frontend request after setting
`HFS_CORS_ORIGINS` to its exact development origin; see [run instructions](retrieval-api.md).
The merged browser application has now also passed real E5 search and a copied-index
add/update/reindex/delete scenario; see the linked validation report.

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
