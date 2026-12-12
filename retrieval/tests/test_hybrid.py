"""Real retriever/RRF composition over explicit unit geometry, not model relevance."""

from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from retrieval import HybridSearch, IndexNotReady, PageStore
from test_store import make_page
from test_vectors import PROFILE, whole


class QueryEncoder:
    def __init__(self, fingerprint):
        self.fingerprint = fingerprint
        self.calls = 0
        self.on_query = None

    def encode_query(self, query):
        self.calls += 1
        if self.on_query:
            self.on_query()
        return [1, 0]


class HybridSearchTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "pages.sqlite3"
        self.first = make_page(text="alpha")
        self.second = make_page(url="https://example.com/b", text="beta")
        self.third = make_page(url="https://example.com/c", text="alpha alpha")

    def populate(self, store):
        fingerprint = store.upsert_indexed(self.first, PROFILE, whole(self.first), [[1, 0]])
        store.upsert_indexed(self.second, PROFILE, whole(self.second), [[0.6, 0.8]])
        store.upsert_indexed(self.third, PROFILE, whole(self.third), [[0, 1]])
        return fingerprint

    def test_rrf_combines_actual_rankings_and_preserves_provenance(self):
        with PageStore(self.path) as store:
            fingerprint = self.populate(store)
            results = HybridSearch(store, QueryEncoder(fingerprint)).search("alpha", top_k=3)
            self.assertEqual([hit.page_id for hit in results],
                             [self.first["page_id"], self.third["page_id"], self.second["page_id"]])
            self.assertEqual((results[0].keyword_rank, results[0].semantic_rank), (2, 1))
            self.assertIsNotNone(results[0].keyword_score)
            self.assertEqual(results[0].semantic_score, 1)
            self.assertIsNone(results[2].keyword_rank)
            self.assertEqual(results[0].excerpt, "alpha")

    def test_candidate_window_keeps_lexical_only_metadata_and_top_k_bounds(self):
        with PageStore(self.path) as store:
            fingerprint = self.populate(store)
            results = HybridSearch(store, QueryEncoder(fingerprint)).search("alpha", top_k=2, candidate_k=2)
            self.assertEqual(len(results), 2)
            self.assertEqual(results[1].page_id, self.third["page_id"])
            self.assertIsNone(results[1].semantic_rank)
            self.assertIsNone(results[1].semantic_score)
            self.assertEqual(results[1].excerpt, "alpha alpha")

    def test_partial_or_wrong_profile_fails_without_lexical_fallback(self):
        with PageStore(self.path) as store:
            fingerprint = store.upsert_indexed(self.first, PROFILE, whole(self.first), [[1, 0]])
            store.upsert(self.second)
            with self.assertRaises(IndexNotReady) as raised:
                HybridSearch(store, QueryEncoder(fingerprint)).search("alpha")
            self.assertEqual((raised.exception.indexed_pages, raised.exception.total_pages), (1, 2))
            with self.assertRaises(IndexNotReady):
                HybridSearch(store, QueryEncoder("other-profile")).search("alpha")

    def test_model_work_precedes_read_snapshot_and_blank_queries_skip_it(self):
        with PageStore(self.path) as store:
            fingerprint = self.populate(store)
            encoder = QueryEncoder(fingerprint)
            engine = HybridSearch(store, encoder)
            self.assertEqual(engine.search(" \n"), [])
            self.assertEqual(engine.search("alpha", top_k=0), [])
            self.assertEqual(encoder.calls, 0)

            def update_metadata():
                with PageStore(self.path) as independent:
                    independent.upsert({**self.first, "title": "refreshed"})

            encoder.on_query = update_metadata
            self.assertEqual(engine.search("alpha")[0].title, "refreshed")

    def test_both_sources_share_one_snapshot_during_concurrent_body_update(self):
        with PageStore(self.path) as store:
            fingerprint = self.populate(store)
        with closing(sqlite3.connect(self.path)) as connection:
            connection.execute("PRAGMA journal_mode = WAL")
        with PageStore(self.path) as store:
            original_keyword = store.search_keyword

            def keyword_then_update(query, *, top_k):
                hits = original_keyword(query, top_k=top_k)
                with PageStore(self.path) as writer:
                    writer.upsert(make_page(text="newbody"))
                return hits

            with patch.object(store, "search_keyword", side_effect=keyword_then_update):
                hits = store.search_hybrid("alpha", [1, 0], fingerprint)
                self.assertEqual(hits[0].page_id, self.first["page_id"])
                self.assertEqual(hits[0].excerpt, "alpha")
            with self.assertRaises(IndexNotReady):
                store.search_hybrid("alpha", [1, 0], fingerprint)
            store.delete(self.first["page_id"])
            self.assertNotIn(self.first["page_id"], [hit.page_id for hit in
                             store.search_hybrid("alpha", [1, 0], fingerprint)])

    def test_empty_store_and_invalid_options(self):
        with PageStore(self.path) as store:
            encoder = QueryEncoder("unused")
            engine = HybridSearch(store, encoder)
            self.assertEqual(engine.search("alpha"), [])
            for options in ({"top_k": -1}, {"top_k": True}, {"top_k": 1001},
                            {"candidate_k": 0}, {"candidate_k": 1, "top_k": 2},
                            {"candidate_k": 1.5}, {"rank_constant": 0}):
                with self.subTest(options=options), self.assertRaises((ValueError, TypeError)):
                    engine.search("alpha", **options)
            with self.assertRaises(TypeError):
                engine.search(None)
            with self.assertRaises(ValueError):
                engine.search("x" * 4097)


if __name__ == "__main__":
    unittest.main()
