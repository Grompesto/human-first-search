# Retrieval relevance: pooled smoke evaluation

## Local baseline, 2026-12-12

The existing 500-page, 3849-vector E5 index was evaluated with six English
technical queries and one separate coverage probe. The
[reviewed fixture](../retrieval/fixtures/corpus-v6-smoke.json) contains 52
query/page judgments, reasons and character offsets into the archived text for
positive judgments. Codex assessed the content; **there has been no independent
human review**. These are reviewable smoke checks, not a representative benchmark.

Queries were chosen before examining their rankings. For each query, the union
of BM25, semantic and hybrid Top-5 was assessed. A navigation link or keyword
mention alone gets grade 0; a useful incomplete/specialized answer gets 1; a direct
answer gets 2. Existing settings were retained: title/body BM25 weights 2/1,
max-chunk cosine per page and equal-weight RRF with 50 candidates/method and
constant 60. No weights or queries were tuned after seeing the results.
During final label review, the crash-query FAQ grade was corrected from 2 to 1:
its disk-flushing explanation concerns durability rather than atomic recovery.

| Method | Pooled Recall@5 | MRR@5 | nDCG@5 |
| --- | ---: | ---: | ---: |
| BM25 | 1.0000 | 0.7417 | 0.8960 |
| E5 cosine | 0.7750 | 0.8667 | 0.7765 |
| Hybrid RRF | 0.9667 | 0.8750 | 0.9129 |

These are macro means over the six ranking queries. Binary metrics require
grade 2; nDCG uses all grades. The per-query first direct-answer ranks expose
both improvements and remaining limits:

| Query intent | BM25 | E5 | Hybrid | Hybrid nDCG@5 |
| --- | ---: | ---: | ---: | ---: |
| SQLite crash-safe transaction mechanism | 5 | 5 | 4 | 0.7699 |
| Enable SQLite foreign keys | 1 | 1 | 1 | 1.0000 |
| SQLite `json_extract` | 1 | 1 | 1 | 1.0000 |
| Report a Linux kernel bug | 4 | 1 | 1 | 0.8990 |
| Pronounce GNU | 1 | 1 | 1 | 0.8688 |
| Load a SQLite extension at runtime | 1 | 1 | 1 | 0.9395 |

Hybrid moved the general kernel reporting guide from rank 4 to 1. For the SQLite
crash query, the short transactional guarantee page remains first, but material
explaining the mechanism moves from rank 5 to 4. It also loses a relevant GNU
answer from Top-5 compared with BM25. GNU home-page variants contain near-duplicate
answers and count as separate stored pages, which affects the pooled denominator.
Hybrid's higher mean nDCG here does not establish a general advantage.

The `python dictionary` probe intends the built-in mapping type. None of its 12
pooled pages explains dictionary operations: the pool includes Python directories,
success stories and unrelated word dictionaries. Its metrics are null and it is
excluded from ranking means. This identifies a problem in observed results; it
does not prove there is no relevant page anywhere among the other corpus pages.

## Reproduce

Use the [prepared semantic environment/model](e5-encoder.md) and
[indexed corpus](corpus-indexing.md). From the repository root:

```sh
python -B -m retrieval evaluate --database data/e5-corpus-500.sqlite3 --model-dir build/models/e5-small-v2 --judgments retrieval/fixtures/corpus-v6-smoke.json --top-k 5
```

The Python API is `retrieval.evaluation.evaluate_database(database, suite_path,
encoder, top_k=5, candidate_k=50, rank_constant=60)`. Reuse an already loaded
encoder. It returns configuration/fingerprints, macro means, per-query metrics
and page IDs/URLs/grades for all three methods. CLI stdout is one JSON object;
failures exit 1 without a success report. Inference uses only prepared local
model files; evaluation does not download the corpus or model.

The evaluator opens the source database read-only and uses SQLite's backup API
to obtain a temporary consistent copy, including committed WAL data. All methods
and queries then use that fixed copy; the source is neither migrated nor updated.
Query embeddings are computed once per query and shared by semantic and hybrid
retrieval. Full index readiness remains mandatory.

The corpus identity hashes sorted `(page_id, url, title, text_hash)` tuples,
encoded as compact UTF-8 JSON with Unicode preserved. Crawl timestamps are
irrelevant, while title changes affect BM25 and invalidate this identity. The
suite must match exactly; every judged ID must exist. The report also hashes the
canonical suite JSON, including assessment notes, so changed labels are identifiable.

Baseline identities:

- Corpus: `sha256:2cdb7c6c9ad389ff9241d593030a2456d569b438128ef8de49408a623dbd57a4`.
- Judgments: `sha256:e66f89258be34fd8c5a3d4c434e04ae688565c30a2afd3fbc6c133140dfc72d3`.
- Encoder: `sha256:89743d25eceed555925e50a30f4d0fc0113628f792b70b5e053fe2a7ca05e065`.

The corpus source hash and assessment details are in the fixture. The real-model
API and CLI reports matched exactly, as did their IDs against the frozen pool;
the source database bytes stayed unchanged. Raw reports/data/model files stay local.

## Metric contract and limits

Recall@K divides retrieved grade-2 pages by **all grade-2 pages in that query's
judged pool**. Reciprocal rank is `1 / first_grade_2_rank`, or zero when no direct
answer is retrieved. nDCG discounts gain `2**grade - 1` by `log2(rank + 1)` and
normalizes against the best ordering of all judged grades at K. Undefined
denominators are null. A ranking query must have a judged grade-2 answer; coverage
probes are always excluded from means, even if subsequently given positive grades.

Duplicate IDs are rejected. **Any unjudged Top-K result fails evaluation** with
its query, method and page IDs, rather than silently counting it as irrelevant.
K cannot exceed the reviewed pool depth (5 here). Changing candidates, model or
ranking can require additional assessment. Corpus changes require a newly
reviewed snapshot. Missing results are not padded. A relevance grade does not
measure authorship, freshness, latency or factual trustworthiness.

Top-result pooling is described in the
[Stanford IR textbook](https://nlp.stanford.edu/IR-book/html/htmledition/assessing-relevance-1.html).
The [ranked retrieval chapter](https://nlp.stanford.edu/IR-book/html/htmledition/evaluation-of-ranked-retrieval-results-1.html)
explains graded evaluation and the limits of incomplete relevance judgments.
Our exact gain and grade-2 threshold above are explicit project choices.

Eleven offline tests cover hand-calculated metrics, undefined denominators,
unjudged/duplicate IDs, invalid grades/suites, CLI/API agreement, unchanged source
bytes, corpus invalidation and WAL backup isolation during a concurrent source
update. The full local Debug and Release suites passed 198/198 CTest entries
each (112 Python tests inside the retrieval groups). The next quality step is
independent review and broader query/host coverage before tuning; backend
integration remains a separate task.
