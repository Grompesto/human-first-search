# Full-corpus indexing and hybrid search acceptance, 2026-12-12

The saved v6 corpus now has a local searchable SQLite index:
`data/e5-corpus-500.sqlite3`. It contains 500 pages and 3849 actual E5 float32
chunk vectors. Corpus, database, model files and detailed execution receipts
remain local and are not included in Git.

## Inputs and identity

- Source: `v6-500-20261128T215127Z-corpus.jsonl`, SHA-256
  `240dd2cfb46be2ea6746c703624b0caddbdbe7c6c5748febe646edee7a2c81fa`.
- Encoder: `intfloat/e5-small-v2`, revision
  `ffb93f3bd4047442299a41ebb6fa998a38507c52`, dimension 384, overlap 64.
- Configuration fingerprint:
  `sha256:89743d25eceed555925e50a30f4d0fc0113628f792b70b5e053fe2a7ca05e065`.
- Runtime: Windows x64 CPython 3.14.2, Torch 2.15.0+cpu, Sentence Transformers
  6.3.0, Transformers 5.27.1, tokenizers 0.23.3. Model inference used two CPU
  threads; Hugging Face network access was disabled.

## Actual CLI runs

| Run | Input records | Newly indexed | Reused | Chunks written | Elapsed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bounded pilot | 20 | 20 | 0 | 63 | 31.7 s |
| Resume over full file | 500 | 480 | 20 | 3786 | 966.2 s |
| Repeat full file | 500 | 0 | 500 | 0 | 9.2 s |

These are observed local runs, including process/model startup, not timing
thresholds or general hardware estimates. The second run reused the pilot's
committed pages. The third did not recompute any passage embeddings.

After reopening the database, every page field matched the original source
record. All 500 profile completion markers were present and their chunk counts
summed to 3849. Every vector BLOB had 1536 bytes. SQLite foreign-key checks and
the FTS5 external-content integrity check passed. The input corpus was unchanged.

## Search checks

`sqlite transaction`, `python dictionary` and `postgresql index` each returned
five distinct hybrid pages with descending fused scores and source-rank
provenance. The actual CLI's five IDs matched the Python API for the SQLite
query. The loaded-encoder API calls took approximately 0.74–0.87 seconds each
in this single run; this is not a latency benchmark.

The SQLite query placed "SQLite Is Transactional" first. The Python dictionary
query still returned general Python site pages rather than a direct dictionary
explanation. Functional acceptance therefore does not establish a quality
improvement for all queries. Labeled BM25/semantic/hybrid evaluation and corpus
coverage review remain necessary; no Recall/MRR/nDCG claims are made here.

The standard-library suite has 101 Python tests inside the combined CTest suite
(197 CTest entries with the optional crawler benchmark). Debug and Release pass
locally. Eleven additional real-model integration tests pass offline and are
separate from the default CI suite.

## Run the prepared local index

From the `Search-Engine` checkout on the development machine:

```powershell
./build/semantic-venv/Scripts/python.exe -B -m retrieval search "sqlite transaction" --database data/e5-corpus-500.sqlite3 --model-dir build/models/e5-small-v2 --top-k 5
```

The verified model was copied into that standard local cache path. On a new
checkout, follow [model preparation](e5-encoder.md) and
[corpus indexing](corpus-indexing.md) first; these ignored artifacts are not
created by cloning Git. The HTTP backend adapter and labeled relevance
evaluation are the next acceptance steps.
