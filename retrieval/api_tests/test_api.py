"""Optional HTTP contract tests over real SQLite and explicit unit vectors."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from threading import Event
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from retrieval import PageStore
from retrieval.api import create_app, create_app_from_env
from retrieval.e5 import EmbeddingInputTooLong

# Reuse the core tests' explicit geometry; no ML packages or model required.
sys.path.insert(0, str(Path(__file__).parents[1] / "tests"))
from test_hybrid import QueryEncoder
from test_store import make_page
from test_vectors import PROFILE, whole


class SearchAPITest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "pages.sqlite3"
        self.page = make_page(text="alpha")
        with PageStore(self.path) as store:
            fingerprint = store.upsert_indexed(self.page, PROFILE, whole(self.page), [[1, 0]])
        self.encoder = QueryEncoder(fingerprint)
        self.loads = 0

        def factory(directory):
            self.loads += 1
            return self.encoder
        self.factory = factory
        self.app = create_app(self.path, "unused-model", encoder_factory=factory)

    def test_startup_is_lazy_and_model_is_reused_with_legacy_response_shape(self):
        self.assertEqual(self.loads, 0)
        with TestClient(self.app) as client:
            for _ in range(2):
                response = client.post("/api/search", json={"query": "alpha", "ai_strictness": 0})
                self.assertEqual(response.status_code, 200)
                body = response.json()
                self.assertEqual(body["total"], 1)
                self.assertEqual(set(body), {"total", "results"})
                self.assertEqual(body["results"][0], {"id": self.page["page_id"],
                    "title": self.page["title"], "url": self.page["url"], "excerpt": "alpha", "aiScore": None})
            self.assertEqual(self.loads, 1)
        self.assertFalse(hasattr(self.app.state, "search_service"))

    def test_bad_requests_and_unsupported_ai_filter_return_422_without_inference(self):
        with TestClient(self.app) as client:
            for body in ({}, {"query": None}, {"query": " "}, {"query": "!!!"},
                {"query": "x"*4097}, {"query": "alpha", "top_k": True},
                {"query": "alpha", "top_k": "2"}, {"query": "alpha", "top_k": 1001},
                {"query": "alpha", "ai_strictness": 50}, {"query": "alpha", "database": "other.db"}):
                with self.subTest(body=body):
                    self.assertEqual(client.post("/api/search", json=body).status_code, 422)
            self.assertEqual(client.post("/api/search", content=b'{"query":').status_code, 422)
        self.assertEqual(self.encoder.calls, 0)

    def test_unready_index_is_503_and_reindexed_content_becomes_visible(self):
        with TestClient(self.app) as client:
            updated = make_page(text="alpha changed", title="Changed")
            with PageStore(self.path) as writer:
                writer.upsert(updated)
            response = client.post("/api/search", json={"query": "alpha"})
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json(), {"detail": {"code": "index_not_ready",
                                                          "indexed_pages": 0, "total_pages": 1}})
            with PageStore(self.path) as writer:
                writer.upsert_indexed(updated, PROFILE, whole(updated), [[1, 0]])
            response = client.post("/api/search", json={"query": "alpha"})
            self.assertEqual(response.json()["results"][0]["title"], "Changed")

    def test_token_limits_and_internal_failures_have_distinct_statuses(self):
        with TestClient(self.app) as client:
            def too_long():
                raise EmbeddingInputTooLong("Tokenizer budget exceeded")
            self.encoder.on_query = too_long
            self.assertEqual(client.post("/api/search", json={"query": "alpha"}).status_code, 422)

            def broken():
                raise ValueError("private internal model details")
            self.encoder.on_query = broken
            with self.assertLogs("retrieval.api", level="ERROR"):
                response = client.post("/api/search", json={"query": "alpha"})
            self.assertEqual(response.status_code, 500)
            self.assertEqual(response.json(), {"detail": {"code": "search_failed"}})

    def test_missing_database_does_not_get_created_and_startup_skips_model(self):
        missing = self.path.with_name("missing.sqlite3")
        app = create_app(missing, "unused-model", encoder_factory=self.factory)
        with self.assertRaises(sqlite3.OperationalError):
            with TestClient(app):
                pass
        self.assertEqual(self.loads, 0)
        self.assertFalse(missing.exists())
        with TestClient(self.app) as client:
            # Simulate the source disappearing after successful startup.
            with patch("retrieval.service.PageStore", side_effect=sqlite3.OperationalError("private path")), \
                    self.assertLogs("retrieval.api", level="ERROR"):
                response = client.post("/api/search", json={"query": "alpha"})
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json(), {"detail": {"code": "search_unavailable"}})

    def test_blocked_inference_does_not_block_health_request(self):
        entered, release = Event(), Event()

        def block():
            entered.set()
            if not release.wait(5):
                raise TimeoutError("Test did not release inference")
        self.encoder.on_query = block
        with TestClient(self.app) as client, ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(client.post, "/api/search", json={"query": "alpha"})
            try:
                self.assertTrue(entered.wait(5))
                self.assertEqual(client.get("/health").json(), {"status": "ok"})
            finally:
                release.set()
            self.assertEqual(future.result(timeout=5).status_code, 200)

    def test_environment_factory_requires_explicit_paths(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(ValueError, "Set HFS_DATABASE"):
            create_app_from_env()

    def test_v1_uses_limit_and_preserves_real_scores_with_current_frontend_fields(self):
        with PageStore(self.path) as store:
            for suffix, vector in (("b", [0.6, 0.8]), ("c", [0, 1])):
                page = make_page(url=f"https://example.com/{suffix}", text=f"alpha {suffix}")
                store.upsert_indexed(page, PROFILE, whole(page), [vector])
        with TestClient(self.app) as client:
            query = "alpha"
            response = client.post("/api/v1/search", json={"query": query, "ai_strictness": 0, "limit": 2})
            self.assertEqual(response.status_code, 200)
            body = response.json()
            self.assertEqual(set(body), {"query", "ai_strictness", "total", "results"})
            self.assertEqual((body["query"], body["ai_strictness"], body["total"]), (query, 0, 2))
            expected = self.app.state.search_service.search_pages(query, top_k=2)
            for item, hit in zip(body["results"], expected, strict=True):
                self.assertEqual(set(item), {"id", "title", "url", "snippet", "ai_score",
                                             "relevance_score", "final_score"})
                self.assertEqual(item["id"], hit.page_id)
                self.assertEqual(item["snippet"], hit.excerpt)
                self.assertEqual(item["relevance_score"], hit.score)
                self.assertEqual(item["final_score"], hit.score)
                self.assertIsNone(item["ai_score"])

    def test_v1_request_defaults_and_invalid_limits_do_not_silently_change_intent(self):
        with TestClient(self.app) as client:
            for body in ({"query": "alpha"},  # The team's default strictness is 50, unsupported here.
                {"query": "alpha", "ai_strictness": 100},
                {"query": "alpha", "ai_strictness": 0, "limit": 0},
                {"query": "alpha", "ai_strictness": 0, "limit": 101},
                {"query": "alpha", "ai_strictness": 0, "limit": "2"},
                {"query": "alpha", "ai_strictness": 0, "top_k": 2}):
                with self.subTest(body=body):
                    self.assertEqual(client.post("/api/v1/search", json=body).status_code, 422)
            self.assertEqual(self.encoder.calls, 0)
            response = client.post("/api/v1/search", json={"query": "alpha", "ai_strictness": 0})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["total"], 1)

    def test_v1_and_legacy_share_readiness_and_empty_corpus_behavior(self):
        with TestClient(self.app) as client:
            with PageStore(self.path) as writer:
                writer.upsert(make_page(text="changed alpha"))
            payload = {"query": "alpha", "ai_strictness": 0}
            old = client.post("/api/search", json=payload)
            new = client.post("/api/v1/search", json=payload)
            self.assertEqual((old.status_code, new.status_code), (503, 503))
            self.assertEqual(old.json(), new.json())
            with PageStore(self.path) as writer:
                writer.delete(self.page["page_id"])
            body = client.post("/api/v1/search", json=payload).json()
            self.assertEqual(body, {**payload, "total": 0, "results": []})

    def test_explicit_cors_origin_allows_frontend_preflight_and_rejects_other_origins(self):
        app = create_app(self.path, "unused-model", encoder_factory=self.factory,
                         cors_origins=("http://localhost:3000",))
        headers = {"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST",
                   "Access-Control-Request-Headers": "content-type"}
        with TestClient(app) as client:
            response = client.options("/api/v1/search", headers=headers)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["access-control-allow-origin"], "http://localhost:3000")
            response = client.post("/api/v1/search", json={"query": "alpha", "ai_strictness": 0},
                                   headers={"Origin": "http://localhost:3000"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["access-control-allow-origin"], "http://localhost:3000")
            response = client.options("/api/v1/search", headers={**headers, "Origin": "https://unlisted.example"})
            self.assertEqual(response.status_code, 400)
            self.assertNotIn("access-control-allow-origin", response.headers)

    def test_api_import_does_not_load_model_or_ml_runtimes(self):
        check = subprocess.run([sys.executable, "-B", "-c",
            "import retrieval.api, sys; assert not {'torch', 'numpy', 'sentence_transformers'} & sys.modules.keys()"],
            capture_output=True, timeout=15)
        self.assertEqual(check.returncode, 0, check.stderr.decode(errors="replace"))


if __name__ == "__main__":
    unittest.main()
