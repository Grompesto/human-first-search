# Run the integrated application

The `crawler` branch contains the team's backend/frontend history and serves the
prepared SQLite corpus through the real application. The original source-branch
commits remain unchanged. Publishing is restricted to `team/crawler`.

## Prepared local checkout

Run from the `Search-Engine` repository root. The current local semantic
environment, E5 model and 500-page database are already prepared. For a fresh
clone, follow [model setup](e5-encoder.md) and [corpus indexing](corpus-indexing.md).
`backend/requirements.txt` reuses the shared API/semantic dependency files.

Start the backend in one PowerShell terminal:

```powershell
$env:HFS_DATABASE = (Resolve-Path data/e5-corpus-500.sqlite3).Path
$env:HFS_E5_MODEL_DIR = (Resolve-Path build/models/e5-small-v2).Path
./build/semantic-venv/Scripts/python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Start the frontend in another terminal:

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev -- --hostname 127.0.0.1 --port 3000
```

Open `http://127.0.0.1:3000`. Try **How do I enable foreign key constraints in SQLite?**
The first result in the current snapshot is SQLite Foreign Key Support.
Backend documentation is at `http://127.0.0.1:8000/docs`.

For a production frontend, run `npm --prefix frontend run build`, then
`npm --prefix frontend run start -- --hostname 127.0.0.1 --port 3000`.
`NEXT_PUBLIC_API_BASE_URL` defaults to `http://127.0.0.1:8000`; set it before
building for another backend address. See [Next.js environment variables](https://nextjs.org/docs/app/guides/environment-variables).
`frontend/.env.example` contains the default. Backend CORS permits localhost and
127.0.0.1 on ports 3000/3001; `HFS_CORS_ORIGINS` overrides that list.

## Search behavior

`POST /api/v1/search` uses one `retrieval.service.SearchService` loaded in backend
lifespan. Async handlers offload CPU work to a worker; each request opens a
read-only connection. `limit` (1–100) applies to actual indexed results.

Strictness defaults to 0; nonzero values return 422. Backend/frontend accept
`ai_score: null`, the indicator displays Unknown, and unavailable AI controls are
disabled. Relevance and final scores are actual RRF values. The UI's Relevance
sort uses that hybrid score, rather than a keyword-only score.

Body updates require reindexing and produce HTTP 503 until ready; successful
deletion removes a page from later results. The E5 profile remains active. The
merged experimental Qwen module retains its source and requires a separately
compatible index/query adapter before being selected.

## Validation — 2026-12-13

The [Application workflow](application-ci.md) now defines automated API checks
across three operating systems and a frontend production build. Real-model and
browser checks remain separate from that lightweight workflow.

- Debug/Release: 199/199 CTest entries each, including 120 core Python tests.
- Standalone API/demo: 13 tests; actual team backend: 5 offline SQLite tests.
- Frontend production build, TypeScript compilation, ESLint and the Unknown/zero
  sorting unit test passed. Run the latter with Node 22:
  `npm --prefix frontend run test:unit`.
- Headless Edge ran the production frontend against the actual backend and E5
  on a copy of the 500-page/3849-vector index. The UI requested 50 results; its
  first five IDs matched the frozen hybrid baseline. Unknown labels and disabled
  AI controls were checked.
- The browser found an added example page, displayed the readiness error after
  a body update, found its reindexed title with the same ID, and stopped returning
  it after deletion. There were no JavaScript page errors. The source database
  stayed byte-identical; temporary servers stopped after the test.

Next.js 16.4.3 stopped the imported build on known advisories. This branch uses
patched 16.4.6 and matching ESLint configuration with compatible lockfile fixes;
`npm audit` reported zero known vulnerabilities at this checkpoint. The
[Next.js advisory](https://github.com/advisories/GHSA-pc58-hwjq-p385) identifies
16.4.5 as the first patched release for one reported issue. These checks describe
the tested local setup, not general relevance or throughput guarantees.
