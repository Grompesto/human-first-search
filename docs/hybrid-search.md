# Query-to-pages hybrid search

`HybridSearch.search(query, top_k=10)` is the combined retrieval API. It encodes
the query once, retrieves BM25 and exact semantic candidates, fuses their ranks
with RRF and returns distinct hydrated pages. No AI-authorship classifier or
HTTP endpoint is included in this primitive. The separate optional
[FastAPI adapter](retrieval-api.md) supplies the HTTP boundary and model lifecycle.

```python
from retrieval import E5Encoder, HybridSearch, PageStore

encoder = E5Encoder("build/models/e5-small-v2")
with PageStore("data/search.sqlite3") as store:
    engine = HybridSearch(store, encoder)
    pages = engine.search("How can I undo a database transaction?", top_k=10)
```

Keep the encoder loaded for repeated queries. Store connections retain their
creating-thread rule. The lower-level `PageStore.search_hybrid` accepts an
already computed query vector and an explicit fingerprint.

## CLI

After [indexing the corpus](corpus-indexing.md), run in the semantic environment:

```sh
python -B -m retrieval search "sqlite transaction" --database data/search.sqlite3 --model-dir build/models/e5-small-v2 --top-k 5
```

Stdout is one JSON object with `mode: "hybrid"`, `fingerprint` and `results`.
Errors exit 1 without a success report. `search-keyword` remains an explicit
standalone option that needs no model. There is no silent fallback to it.

## Ranking contract

Each immutable `HybridPage` contains `page_id`, `url`, `title`, `excerpt`, fused
`score`, source `keyword_rank` / `semantic_rank` and diagnostic `keyword_score` /
`semantic_score`. Missing candidate ranks/scores are null. Raw scores are never
added together. The semantic winning passage supplies the excerpt when present;
lexical-only candidates retain their BM25 excerpt. Text has no inserted markup.

Both methods return best-first distinct pages. Equal-weight RRF uses 1-based
ranks and a default constant of 60; see the
[RRF reference](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion).
The candidate window defaults to `max(50, top_k)` per method. Override it with
`candidate_k` / `--candidate-k`, or `rank_constant` / `--rank-constant`. These
defaults have a [small pooled baseline](retrieval-evaluation.md); they are not
claimed optimal.

K must be a nonnegative integer at most 1000; candidate count must be between
`max(1, K)` and 1000. No result padding occurs. Empty/whitespace queries and K=0
return an empty list without query inference. Other queries inherit lexical
limits (4096 characters, 64 distinct words) and E5's actual 512-token input limit.
An empty stored corpus returns no results. Punctuation is ordinary input rather
than an exposed query language. Fused scores are not probabilities or `aiScore`.

## Readiness and consistency

Query inference occurs before opening a database read transaction. BM25,
semantic retrieval, RRF metadata and excerpts then use one snapshot. A concurrent
body update cannot mix old semantic vectors with a new lexical record/excerpt.

All currently stored pages must have a completion marker for this exact
fingerprint and body hash. Otherwise `IndexNotReady` reports ready/total counts;
build or resume `index-jsonl` before requesting hybrid results. A different
profile's vectors are never substituted. Completed zero-chunk pages are valid.
This check concerns the current database, not an external source file: a bounded
indexing run may contain only part of that file. Check the indexing report before
declaring a full snapshot ready. Title-only changes preserve readiness; changed
bodies become unready until reindexed, and deleted pages disappear from both methods.

## Validation and remaining work

Six standard-library tests combine the actual BM25, cosine and RRF functions
over explicit unit geometry. They check ranks, candidate limits, lexical-only
metadata, readiness, inference lock lifetime and concurrent WAL snapshot behavior.
The real-model suite additionally exercises the Python hybrid API and CLI over
actual persisted E5 vectors, including readiness after an update.

The [full-corpus functional check](retrieval-acceptance-2026-12-12.md) passed for
500 pages/3849 real vectors, including agreement between CLI and API. The
[pooled relevance evaluation](retrieval-evaluation.md) adds six ranking queries
and a separate coverage probe: hybrid improves some rankings and loses relevant
Top-5 pages on another query. Independent review, broader relevance assessment
remain quality tasks. The [team application](running-application.md) is now wired
to the same service and has passed a real-browser lifecycle check on a copied index.
