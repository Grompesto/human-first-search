"""Exercise the API boundary with real stores and explicit vector geometry."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
from threading import Event
import unittest

from retrieval import IndexNotReady, PageStore
from retrieval.e5 import EmbeddingInputTooLong
from retrieval.service import InvalidSearchRequest, SearchService
from test_hybrid import QueryEncoder
from test_store import make_page
from test_vectors import PROFILE, strip_to_v2, whole


class SearchServiceTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        # URI-sensitive characters must not change the path/SQLite URI options.
        self.path = Path(directory.name) / "pages #1.sqlite3"
        self.page = make_page(text="alpha")
        with PageStore(self.path) as store:
            self.fingerprint = store.upsert_indexed(self.page, PROFILE, whole(self.page), [[1, 0]])
        self.encoder = QueryEncoder(self.fingerprint)
        self.service = SearchService(self.path, self.encoder)

    def test_wire_shape_preserves_stable_id_and_does_not_invent_ai_scores(self):
        before = self.path.read_bytes()
        result = self.service.search("alpha", top_k=1)
        self.assertEqual(result, {"results": [{"id": self.page["page_id"], "title": self.page["title"],
            "url": self.page["url"], "excerpt": "alpha", "aiScore": None}], "total": 1})
        self.assertEqual(self.path.read_bytes(), before)

    def test_read_only_store_rejects_writes_missing_files_and_old_schemas(self):
        before = self.path.read_bytes()
        with PageStore(self.path, read_only=True) as store:
            self.assertEqual(store.search_keyword("alpha")[0].page_id, self.page["page_id"])
            for write in (lambda: store.upsert(self.page), lambda: store.delete(self.page["page_id"])):
                with self.assertRaises(sqlite3.OperationalError):
                    write()
        self.assertEqual(self.path.read_bytes(), before)
        missing = self.path.with_name("missing.sqlite3")
        with self.assertRaises(sqlite3.OperationalError):
            PageStore(missing, read_only=True)
        self.assertFalse(missing.exists())
        strip_to_v2(self.path)
        before = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "prepare the index"):
            PageStore(self.path, read_only=True)
        self.assertEqual(self.path.read_bytes(), before)

    def test_scored_pages_keep_actual_rrf_and_rank_provenance(self):
        hits = self.service.search_pages("alpha", top_k=1)
        self.assertEqual(hits[0].page_id, self.page["page_id"])
        self.assertAlmostEqual(hits[0].score, 2/61)
        self.assertEqual((hits[0].keyword_rank, hits[0].semantic_rank), (1, 1))
        self.assertIsNotNone(hits[0].keyword_score)
        self.assertEqual(hits[0].semantic_score, 1)

    def test_read_only_schema_validation_does_not_take_a_write_lock(self):
        with closing(sqlite3.connect(self.path)) as writer:
            writer.execute("BEGIN IMMEDIATE")
            with PageStore(self.path, read_only=True) as reader:
                self.assertEqual(reader.count(), 1)
            writer.rollback()

    def test_invalid_requests_fail_before_encoder_work(self):
        for query, options in [(None, {}), (" ", {}), ("!!!", {}), ("x" * 4097, {}),
            ("\ud800", {}), (" ".join(f"word{i}" for i in range(65)), {}),
            ("alpha", {"top_k": True}), ("alpha", {"top_k": 0}), ("alpha", {"top_k": 1001}),
            ("alpha", {"ai_strictness": True}), ("alpha", {"ai_strictness": 50})]:
            with self.subTest(query=repr(query), options=options), self.assertRaises(InvalidSearchRequest):
                self.service.search(query, **options)
        self.assertEqual(self.encoder.calls, 0)

    def test_token_budget_failure_is_a_request_error_but_internal_value_error_is_not(self):
        def too_long():
            raise EmbeddingInputTooLong("Tokenizer budget exceeded")
        self.encoder.on_query = too_long
        with self.assertRaises(InvalidSearchRequest):
            self.service.search("alpha")

        def broken_model():
            raise ValueError("Internal model configuration is broken")
        self.encoder.on_query = broken_model
        with self.assertRaisesRegex(ValueError, "Internal") as raised:
            self.service.search("alpha")
        self.assertNotIsInstance(raised.exception, InvalidSearchRequest)

    def test_concurrent_requests_use_thread_local_connections_and_serial_encoder(self):
        entered, release, second_started = Event(), Event(), Event()
        self.addCleanup(release.set)

        def block_first():
            if self.encoder.calls == 1:
                entered.set()
                if not release.wait(5):
                    raise TimeoutError("Test did not release first query")
        self.encoder.on_query = block_first

        def second_request():
            second_started.set()
            return self.service.search("alpha")

        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(self.service.search, "alpha")
            self.assertTrue(entered.wait(5))
            second = pool.submit(second_request)
            self.assertTrue(second_started.wait(5))
            self.assertFalse(second.done())
            self.assertEqual(self.encoder.calls, 1)
            release.set()
            self.assertEqual(first.result(timeout=5), second.result(timeout=5))
        self.assertEqual(self.encoder.calls, 2)

    def test_live_update_invalidation_reindex_delete_and_service_restart(self):
        with PageStore(self.path) as writer:
            updated = make_page(text="alpha updated", title="Updated")
            writer.upsert(updated)
        with self.assertRaises(IndexNotReady):
            self.service.search("alpha")
        with PageStore(self.path) as writer:
            writer.upsert_indexed(updated, PROFILE, whole(updated), [[1, 0]])
        self.assertEqual(self.service.search("alpha")["results"][0]["title"], "Updated")
        with PageStore(self.path) as writer:
            writer.delete(self.page["page_id"])
        restarted = SearchService(self.path, self.encoder)
        self.assertEqual(restarted.search("alpha"), {"results": [], "total": 0})


if __name__ == "__main__":
    unittest.main()
