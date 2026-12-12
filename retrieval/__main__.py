"""Command-line entry point for local import, indexing and keyword search."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sqlite3
import sys

from .ingest import import_jsonl
from .indexing import index_jsonl
from .e5 import E5Encoder
from .evaluation import evaluate_database
from .hybrid import HybridSearch
from .store import PageStore


def _positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("Value must be positive")
    return number


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m retrieval", description="Local page indexing tools")
    commands = parser.add_subparsers(dest="command", required=True)
    ingest = commands.add_parser("import-jsonl", help="Atomically import crawler pages")
    ingest.add_argument("source", type=Path, help="Crawler schema-1 UTF-8 JSONL file")
    ingest.add_argument("--database", type=Path, required=True, help="SQLite database path")
    index = commands.add_parser("index-jsonl", help="Index pages with local E5; reuse unchanged embeddings")
    index.add_argument("source", type=Path, help="Crawler schema-1 UTF-8 JSONL file")
    index.add_argument("--database", type=Path, required=True, help="SQLite database path")
    index.add_argument("--model-dir", type=Path, required=True, help="Prepared local E5 model directory")
    index.add_argument("--batch-size", type=_positive_int, default=16, help="Passages per inference batch")
    index.add_argument("--max-records", type=_positive_int, help="Process at most this many input records")
    search = commands.add_parser("search-keyword", help="Find Top-K pages with BM25")
    search.add_argument("query", help="Ordinary words; FTS operators are treated as words")
    search.add_argument("--database", type=Path, required=True, help="Existing SQLite database")
    search.add_argument("--top-k", type=int, default=10, help="Maximum results, 0 to 1000 (default 10)")
    hybrid = commands.add_parser("search", help="Hybrid BM25 + E5 search fused with RRF")
    hybrid.add_argument("query", help="English query text")
    hybrid.add_argument("--database", type=Path, required=True, help="Existing indexed SQLite database")
    hybrid.add_argument("--model-dir", type=Path, required=True, help="Prepared local E5 directory")
    hybrid.add_argument("--top-k", type=int, default=10)
    hybrid.add_argument("--candidate-k", type=int, help="Per-method candidate count (default max(50, top_k))")
    hybrid.add_argument("--rank-constant", type=_positive_int, default=60)
    evaluate = commands.add_parser("evaluate", help="Compare BM25, E5 and hybrid against reviewed grades")
    evaluate.add_argument("--database", type=Path, required=True)
    evaluate.add_argument("--model-dir", type=Path, required=True)
    evaluate.add_argument("--judgments", type=Path, required=True, help="Reviewed evaluation suite JSON")
    evaluate.add_argument("--top-k", type=_positive_int, default=5)
    evaluate.add_argument("--candidate-k", type=_positive_int, default=50)
    evaluate.add_argument("--rank-constant", type=_positive_int, default=60)
    args = parser.parse_args(argv)

    try:
        if str(args.database) == ":memory:":
            raise ValueError("An on-disk database path is required for this command")
        if args.command in ("import-jsonl", "index-jsonl"):
            # Also catch hard links: an empty source must never become its own DB.
            if args.source.resolve() == args.database.resolve() or (
                args.database.exists() and args.source.samefile(args.database)
            ):
                raise ValueError("Source and database must be different files")
            if not args.source.is_file():
                raise ValueError(f"Source is not a file: {args.source}")
            if args.command == "import-jsonl":
                with PageStore(args.database) as store:
                    imported = import_jsonl(store, args.source)
                    report = {"records_imported": imported, "total_pages": store.count()}
            else:
                encoder = E5Encoder(args.model_dir)
                with PageStore(args.database) as store:
                    progress = index_jsonl(store, args.source, encoder, batch_size=args.batch_size,
                                          max_records=args.max_records,
                                          on_progress=lambda state: print(json.dumps(asdict(state)),
                                              file=sys.stderr, flush=True))
                    report = {**asdict(progress), "total_pages": store.count(),
                              "max_records": args.max_records}
        elif args.command == "evaluate":
            encoder = E5Encoder(args.model_dir)
            report = evaluate_database(args.database, args.judgments, encoder, top_k=args.top_k,
                                       candidate_k=args.candidate_k, rank_constant=args.rank_constant)
        else:
            if not args.database.is_file():
                raise ValueError(f"Database is not a file: {args.database}")
            with PageStore(args.database) as store:
                if args.command == "search-keyword":
                    report = {"mode": "keyword", "results": [asdict(page) for page in
                              store.search_keyword(args.query, top_k=args.top_k)]}
                else:
                    encoder = E5Encoder(args.model_dir)
                    results = HybridSearch(store, encoder).search(args.query, top_k=args.top_k,
                                candidate_k=args.candidate_k, rank_constant=args.rank_constant)
                    report = {"mode": "hybrid", "fingerprint": encoder.fingerprint,
                              "results": [asdict(page) for page in results]}
    except KeyboardInterrupt:
        message = ("Interrupted; committed records remain. Rerun indexing to resume."
                   if args.command == "index-jsonl" else "Interrupted")
        print(message, file=sys.stderr)
        return 130
    except (OSError, sqlite3.Error, ValueError, TypeError, RuntimeError) as error:
        operation = {"import-jsonl": "Import", "index-jsonl": "Index",
                     "evaluate": "Evaluation"}.get(args.command, "Search")
        print(f"{operation} failed: {error}", file=sys.stderr)
        return 1

    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
