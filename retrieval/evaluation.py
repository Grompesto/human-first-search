"""Pooled relevance evaluation against an unchanged, explicitly identified corpus."""

from contextlib import closing
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
import tempfile

from .hybrid import QueryEncoder, hybrid_options
from .ingest import _reject_constant, _unique_object
from .keyword import keyword_expression
from .store import PageStore


def _integer(value, name: str, minimum: int, maximum: int) -> None:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer from {minimum} to {maximum}")


def score_ranking(ranking: list[str], judgments: dict[str, int], *, top_k: int) -> dict:
    """Use grade 2 for binary relevance and gains 2**grade-1 for graded nDCG.

    Recall's denominator is the judged pool, not all relevant corpus pages.
    Missing judgments are errors. Undefined denominators produce None, not zero.
    """
    _integer(top_k, "top_k", 1, 1000)
    for page_id, grade in judgments.items():
        if not isinstance(page_id, str) or not page_id:
            raise ValueError("Judgment page IDs must be nonempty strings")
        _integer(grade, "relevance grade", 0, 2)
    if any(not isinstance(page_id, str) or not page_id for page_id in ranking):
        raise ValueError("Ranking page IDs must be nonempty strings")
    if len(set(ranking)) != len(ranking):
        raise ValueError("A ranking must contain distinct page IDs")
    ranked = ranking[:top_k]
    missing = sorted(set(ranked) - judgments.keys())
    if missing:
        raise ValueError(f"Unjudged Top-K pages require review: {', '.join(missing)}")
    grades = [judgments[page_id] for page_id in ranked]
    direct = sum(grade == 2 for grade in judgments.values())

    def dcg(values):
        return math.fsum((2**grade - 1) / math.log2(rank + 1)
                         for rank, grade in enumerate(values, start=1))

    ideal = dcg(sorted(judgments.values(), reverse=True)[:top_k])
    return {
        "pooled_recall": None if not direct else sum(g == 2 for g in grades) / direct,
        "reciprocal_rank": None if not direct else next(
            (1 / rank for rank, grade in enumerate(grades, start=1) if grade == 2), 0.0),
        "ndcg": None if not ideal else dcg(grades) / ideal,
    }


def catalog_fingerprint(rows) -> str:
    """Hash sorted (page_id, url, title, text_hash) tuples; ignore crawl timestamps."""
    encoded = json.dumps(sorted(tuple(row) for row in rows), ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def load_suite(path: str | Path) -> dict:
    """Load reviewed grades; retain reasons/provenance for inspection in the file."""
    suite = json.loads(Path(path).read_text(encoding="utf-8"),
                       object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    if not isinstance(suite, dict):
        raise ValueError("Evaluation suite must be an object")
    _integer(suite.get("schema_version"), "schema_version", 1, 1)
    _integer(suite.get("pool_depth"), "pool_depth", 1, 1000)
    fingerprint = suite.get("corpus_fingerprint")
    if not isinstance(fingerprint, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", fingerprint):
        raise ValueError("A SHA-256 corpus_fingerprint is required")
    queries = suite.get("queries")
    if not isinstance(queries, list) or not queries:
        raise ValueError("At least one evaluated query is required")
    seen = set()
    for query in queries:
        if not isinstance(query, dict):
            raise ValueError("Each query must be an object")
        query_id = query.get("id")
        if not isinstance(query_id, str) or not query_id or query_id in seen:
            raise ValueError("Query IDs must be unique nonempty strings")
        seen.add(query_id)
        text = query.get("query")
        keyword_expression(text)
        if not text.strip():
            raise ValueError(f"Empty query: {query_id}")
        if query.get("role") not in ("ranking", "coverage_probe"):
            raise ValueError(f"Invalid query role: {query_id}")
        judgments = query.get("judgments")
        if not isinstance(judgments, list) or not judgments:
            raise ValueError(f"Judgments required: {query_id}")
        grades = {}
        for item in judgments:
            if not isinstance(item, dict):
                raise ValueError("Each judgment must be an object")
            page_id, grade = item.get("page_id"), item.get("grade")
            if not isinstance(page_id, str) or not page_id or page_id in grades:
                raise ValueError(f"Judgment page IDs must be unique: {query_id}")
            _integer(grade, "relevance grade", 0, 2)
            if not isinstance(item.get("reason"), str) or not item["reason"].strip():
                raise ValueError(f"A judgment reason is required: {query_id}/{page_id}")
            grades[page_id] = grade
        if query["role"] == "ranking" and 2 not in grades.values():
            raise ValueError(f"Ranking query needs a judged direct answer: {query_id}")
    if not any(query["role"] == "ranking" for query in queries):
        raise ValueError("At least one ranking query is required")
    return suite


def evaluate_database(database: str | Path, suite_path: str | Path, encoder: QueryEncoder,
                      *, top_k: int = 5, candidate_k: int = 50,
                      rank_constant: int = 60) -> dict:
    """Compare three methods on a SQLite backup; never migrate/write the source DB.

    The backup includes committed WAL data. A stable copy prevents concurrent page
    updates from changing the corpus between methods or between evaluated queries.
    """
    suite = load_suite(suite_path)
    _integer(top_k, "top_k", 1, suite["pool_depth"])
    hybrid_options(top_k, candidate_k, rank_constant)
    database = Path(database).resolve()
    # mode=ro fails for missing paths instead of creating an empty evaluation DB.
    with tempfile.TemporaryDirectory(prefix="hfs-evaluation-") as directory:
        snapshot = Path(directory) / "snapshot.sqlite3"
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as source:
            with closing(sqlite3.connect(snapshot)) as destination:
                source.backup(destination)
                rows = destination.execute(
                    "SELECT page_id, url, title, text_hash FROM pages ORDER BY page_id").fetchall()
        fingerprint = catalog_fingerprint(rows)
        if fingerprint != suite["corpus_fingerprint"]:
            raise ValueError("Corpus differs from reviewed snapshot; review judgments before evaluation")
        page_ids = {row[0] for row in rows}
        for query in suite["queries"]:
            if any(item["page_id"] not in page_ids for item in query["judgments"]):
                raise ValueError(f"Judgment references absent corpus pages: {query['id']}")
        with PageStore(snapshot) as store:
            queries = _evaluate_queries(store, suite, encoder, top_k, candidate_k, rank_constant)
    methods = ("keyword", "semantic", "hybrid")
    ranked = [query for query in queries if query["role"] == "ranking"]
    means = {method: {name: math.fsum(query["methods"][method]["metrics"][name]
                                    for query in ranked) / len(ranked)
                      for name in ("pooled_recall", "reciprocal_rank", "ndcg")}
             for method in methods}
    judgments_fingerprint = "sha256:" + hashlib.sha256(json.dumps(
        suite, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()
    return {"schema_version": 1, "corpus_fingerprint": fingerprint, "corpus_pages": len(rows),
            "judgments_fingerprint": judgments_fingerprint,
            "encoder_fingerprint": encoder.fingerprint, "top_k": top_k,
            "candidate_k": candidate_k, "rank_constant": rank_constant,
            "ranking_queries": len(ranked), "coverage_probes": len(queries) - len(ranked),
            "means": means, "queries": queries}


def _evaluate_queries(store, suite, encoder, top_k, candidate_k, rank_constant):
    report = []
    for query in suite["queries"]:
        vector = encoder.encode_query(query["query"])
        # Use the same query embedding for semantic and hybrid retrieval.
        hybrid = store.search_hybrid(query["query"], vector, encoder.fingerprint,
                                     top_k=top_k, candidate_k=candidate_k, rank_constant=rank_constant)
        rankings = {"keyword": store.search_keyword(query["query"], top_k=top_k),
                    "semantic": store.search_semantic(vector, encoder.fingerprint, top_k=top_k),
                    "hybrid": hybrid}
        grades = {item["page_id"]: item["grade"] for item in query["judgments"]}
        methods = {}
        for method, hits in rankings.items():
            try:
                metrics = score_ranking([hit.page_id for hit in hits], grades, top_k=top_k)
            except ValueError as error:
                raise ValueError(f"{query['id']}/{method}: {error}") from error
            methods[method] = {
                "metrics": metrics if query["role"] == "ranking" else None,
                "ranking": [{"page_id": hit.page_id, "url": hit.url, "grade": grades[hit.page_id]}
                            for hit in hits]}
        report.append({"id": query["id"], "query": query["query"], "role": query["role"],
                       "judged_pages": len(grades), "judged_direct_answers": sum(
                           grade == 2 for grade in grades.values()), "methods": methods})
    return report
