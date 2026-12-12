"""Hand-calculated metrics and snapshot behavior; no model/network in default CI."""

from contextlib import closing, redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
import math
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from retrieval import PageStore
from retrieval.__main__ import main
from retrieval.evaluation import catalog_fingerprint, evaluate_database, load_suite, score_ranking
from test_hybrid import QueryEncoder
from test_store import make_page
from test_vectors import PROFILE, whole


class RankingMetricsTest(unittest.TestCase):
    def test_metrics_match_hand_calculated_values(self):
        grades = {"a": 2, "b": 1, "c": 2, "d": 0}
        result = score_ranking(["d", "b", "a", "c"], grades, top_k=3)
        self.assertEqual(result["pooled_recall"], 0.5)
        self.assertEqual(result["reciprocal_rank"], 1/3)
        self.assertAlmostEqual(result["ndcg"], (1/math.log2(3) + 3/2) /
                               (3 + 3/math.log2(3) + 1/2))
        perfect = score_ranking(["a", "c", "b"], grades, top_k=3)
        self.assertEqual(set(perfect.values()), {1.0})

    def test_empty_and_undefined_denominators_are_distinct(self):
        self.assertEqual(score_ranking([], {"a": 2}, top_k=5),
                         {"pooled_recall": 0, "reciprocal_rank": 0, "ndcg": 0})
        self.assertEqual(score_ranking(["a"], {"a": 0}, top_k=5),
                         {"pooled_recall": None, "reciprocal_rank": None, "ndcg": None})
        partial = score_ranking(["a"], {"a": 1}, top_k=5)
        self.assertIsNone(partial["pooled_recall"])
        self.assertIsNone(partial["reciprocal_rank"])
        self.assertEqual(partial["ndcg"], 1)

    def test_unjudged_results_and_duplicates_cannot_inflate_metrics(self):
        with self.assertRaisesRegex(ValueError, "Unjudged.*unknown"):
            score_ranking(["unknown"], {"a": 2}, top_k=1)
        with self.assertRaisesRegex(ValueError, "distinct"):
            score_ranking(["a", "a"], {"a": 2}, top_k=2)
        self.assertEqual(score_ranking(["a", "unknown"], {"a": 2}, top_k=1)["ndcg"], 1)

    def test_invalid_cutoffs_and_grades_fail(self):
        for value in (True, 1.0, 0, -1, 1001):
            with self.subTest(top_k=value), self.assertRaises(ValueError):
                score_ranking([], {"a": 2}, top_k=value)
        for value in (True, 1.0, -1, 3):
            with self.subTest(grade=value), self.assertRaises(ValueError):
                score_ranking([], {"a": value}, top_k=1)


class EvaluationTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "pages.sqlite3"
        self.suite_path = Path(directory.name) / "grades.json"
        self.first = make_page(text="alpha")
        self.second = make_page(url="https://example.com/b", text="beta")
        with PageStore(self.path) as store:
            self.fingerprint = store.upsert_indexed(self.first, PROFILE, whole(self.first), [[1, 0]])
            store.upsert_indexed(self.second, PROFILE, whole(self.second), [[0, 1]])
        with closing(sqlite3.connect(self.path)) as connection:
            corpus = catalog_fingerprint(connection.execute(
                "SELECT page_id, url, title, text_hash FROM pages"))
        judgments = [{"page_id": self.first["page_id"], "grade": 2, "reason": "Direct answer."},
                     {"page_id": self.second["page_id"], "grade": 0, "reason": "Unrelated."}]
        self.suite = {"schema_version": 1, "pool_depth": 2, "corpus_fingerprint": corpus,
                      "queries": [{"id": "alpha", "query": "alpha", "role": "ranking",
                                   "judgments": judgments}]}
        self.encoder = QueryEncoder(self.fingerprint)
        self.write_suite()

    def write_suite(self):
        self.suite_path.write_text(json.dumps(self.suite), encoding="utf-8")

    def evaluate(self, **options):
        return evaluate_database(self.path, self.suite_path, self.encoder, top_k=2, **options)

    def test_all_methods_and_cli_match_and_leave_source_unchanged(self):
        before = self.path.read_bytes()
        result = self.evaluate()
        self.assertEqual(self.encoder.calls, 1)
        for method in ("keyword", "semantic", "hybrid"):
            self.assertEqual(set(result["means"][method].values()), {1.0})
        output = io.StringIO()
        with patch("retrieval.__main__.E5Encoder", return_value=self.encoder), redirect_stdout(output):
            status = main(["evaluate", "--database", str(self.path), "--model-dir", "unused",
                           "--judgments", str(self.suite_path), "--top-k", "2"])
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(output.getvalue()), result)
        self.assertEqual(self.path.read_bytes(), before)

    def test_coverage_probes_are_visible_but_excluded_from_means(self):
        probe = deepcopy(self.suite["queries"][0])
        probe.update(id="no-answer", query="missing", role="coverage_probe")
        for item in probe["judgments"]:
            item["grade"] = 0
        self.suite["queries"].append(probe)
        self.write_suite()
        report = self.evaluate()
        self.assertEqual((report["ranking_queries"], report["coverage_probes"]), (1, 1))
        self.assertEqual(report["queries"][1]["judged_direct_answers"], 0)
        self.assertIsNone(report["queries"][1]["methods"]["hybrid"]["metrics"])
        self.assertEqual(report["means"]["hybrid"]["reciprocal_rank"], 1)

    def test_catalog_is_order_independent_but_title_changes_invalidate_grades(self):
        rows = [(p["page_id"], p["url"], p["title"], p["text_hash"])
                for p in (self.first, self.second)]
        self.assertEqual(catalog_fingerprint(rows), catalog_fingerprint(reversed(rows)))
        with PageStore(self.path) as store:
            store.upsert({**self.first, "fetched_at": "later"})
        self.evaluate()  # Crawl timestamps do not affect retrieval.
        with PageStore(self.path) as store:
            store.upsert({**self.first, "title": "Changed title"})
        with self.assertRaisesRegex(ValueError, "Corpus differs"):
            self.evaluate()

    def test_committed_wal_is_backed_up_before_concurrent_source_update(self):
        with closing(sqlite3.connect(self.path)) as writer:
            writer.execute("PRAGMA journal_mode=WAL")
            writer.execute("UPDATE pages SET title='WAL title' WHERE page_id=?", (self.first["page_id"],))
            writer.commit()
            rows = writer.execute("SELECT page_id, url, title, text_hash FROM pages").fetchall()
            self.suite["corpus_fingerprint"] = catalog_fingerprint(rows)
            self.write_suite()

            def change_source():
                with PageStore(self.path) as store:
                    store.delete(self.first["page_id"])

            self.encoder.on_query = change_source
            report = self.evaluate()
            self.assertEqual(report["corpus_pages"], 2)
            self.assertEqual(report["queries"][0]["methods"]["hybrid"]["ranking"][0]["page_id"],
                             self.first["page_id"])
            self.assertEqual(writer.execute("SELECT count(*) FROM pages").fetchone()[0], 1)

    def test_missing_database_and_unjudged_results_fail_without_success_json(self):
        missing = self.path.with_name("missing.sqlite3")
        with self.assertRaises(sqlite3.OperationalError):
            evaluate_database(missing, self.suite_path, self.encoder, top_k=2)
        self.assertFalse(missing.exists())
        self.suite["queries"][0]["judgments"].pop()
        self.write_suite()
        output, error = io.StringIO(), io.StringIO()
        with patch("retrieval.__main__.E5Encoder", return_value=self.encoder), \
                redirect_stdout(output), redirect_stderr(error):
            status = main(["evaluate", "--database", str(self.path), "--model-dir", "unused",
                           "--judgments", str(self.suite_path), "--top-k", "2"])
        self.assertEqual(status, 1)
        self.assertEqual(output.getvalue(), "")
        self.assertIn("alpha/semantic: Unjudged", error.getvalue())

    def test_invalid_suites_and_depth_are_rejected(self):
        valid = deepcopy(self.suite)
        for mutate in (
            lambda s: s.update(schema_version=True),
            lambda s: s["queries"].append(deepcopy(s["queries"][0])),
            lambda s: s["queries"][0]["judgments"].append(deepcopy(s["queries"][0]["judgments"][0])),
            lambda s: s["queries"][0]["judgments"][0].update(grade=1),
            lambda s: s["queries"][0].update(role="coverage_probe"),
        ):
            self.suite = deepcopy(valid)
            mutate(self.suite)
            self.write_suite()
            with self.assertRaises(ValueError):
                load_suite(self.suite_path)
        self.suite = valid
        self.write_suite()
        with self.assertRaises(ValueError):
            evaluate_database(self.path, self.suite_path, self.encoder, top_k=3)
        self.suite_path.write_text('{"schema_version":1,"schema_version":1}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            load_suite(self.suite_path)

    def test_frozen_corpus_fixture_has_explicit_assessment_provenance(self):
        suite = load_suite(Path(__file__).parents[1] / "fixtures/corpus-v6-smoke.json")
        self.assertEqual(len(suite["queries"]), 7)
        self.assertIn("no independent human review", suite["assessment"]["assessor"])


if __name__ == "__main__":
    unittest.main()
