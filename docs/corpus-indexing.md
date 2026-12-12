# Resumable corpus indexing

`index_jsonl` combines strict JSONL reading, exact page validation, model inference
and transactional vector storage. Each record commits separately. Repeating the
command replays records but skips inference when exact body bytes, `text_hash`
and the complete encoder fingerprint already have a completion marker.

## Command

Use the optional semantic environment and a [prepared local E5 model](e5-encoder.md):

```sh
python -B -m retrieval index-jsonl data/corpus.jsonl --database data/search.sqlite3 --model-dir build/models/e5-small-v2
```

`--batch-size` sets the number of passages per inference batch (default 16).
`--max-records N` optionally bounds input records, including reused ones. It does
not inspect the following line or claim the rest of the file was indexed.
Source/database aliases, including hard links, are rejected.

Progress goes to stderr after each committed record; model startup may also log
there. On success stdout contains one JSON report with `fingerprint`,
`records_processed`, `indexed_records`, `reused_records`, `chunks_written`,
`total_pages` and the configured `max_records` (null when unlimited).
These are input-record counts, not distinct-page counts. Repeated IDs apply in
file order and the last record wins. Snapshot absence never deletes a page.

Rerun the same command after interruption. Ctrl+C exits 130; ordinary errors exit
1 with source/line and the number of committed records. Already committed pages
remain; the failing page does not partially replace an older complete version.
There is no success report after failure. Model files must be local and verified;
indexing never silently downloads or replaces the model.

This differs deliberately from `import-jsonl`, which commits or rolls back the
whole file and does not compute embeddings. Use `index-jsonl` for resumable model
work, and run the crawler's manifest/journal audit before accepting a handoff.

## Python API

```python
from retrieval import E5Encoder, PageStore, index_jsonl

encoder = E5Encoder("build/models/e5-small-v2")
with PageStore("data/search.sqlite3") as store:
    report = index_jsonl(store, "data/corpus.jsonl", encoder, batch_size=16)
```

An optional `on_progress(IndexReport)` callback runs after commit. Reports are
immutable and count only committed work. A callback failure stops processing
with an `IndexingError` carrying the committed `report`. The caller owns the
store and encoder; an encoder's configuration must remain fixed during the run.

`PageStore.reuse_indexed` validates the incoming record and checks matching body
bytes/hash/profile under the same write lock as metadata refresh. Thus a cached
decision cannot race with a page change. Title/timestamp-only changes update the
record and FTS without changing embeddings. A miss releases the lock before
splitting/inference; `upsert_indexed` then commits page/FTS/vectors atomically.
Different profiles cannot reuse each other's vectors. Empty completion markers
are reusable too. Each file reader closes on success, failure and a record limit.

## Validation

Eleven standard-library orchestration tests use an explicitly labeled unit-vector
encoder to check call counts, reopen/reuse, metadata/body/profile changes, partial
failure/resume, old-version preservation, progress ordering, limits and lock
lifetime. They do not measure semantic quality. The real-model suite additionally
runs the actual CLI twice on two pages: the first pass computes E5 embeddings,
the second reuses both after a process restart.

The [full-corpus acceptance](retrieval-acceptance-2026-12-12.md) additionally ran
the real CLI over all 500 saved pages, produced 3849 E5 vectors and then reused
all 500 records with zero new embeddings. Exact records, source hash, foreign
keys and FTS integrity were checked after reopening the database.
