"""Offline team-backend tests with actual SQLite and explicit unit vectors."""

from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

from fastapi.testclient import TestClient

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "backend"))
sys.path.insert(0, str(root / "retrieval/tests"))
from app.main import create_app
from retrieval import PageStore
from test_hybrid import QueryEncoder
from test_store import make_page
from test_vectors import PROFILE, whole


class IndexedBackendTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "pages.sqlite3"
        self.first = make_page(text="alpha")
        self.second = make_page(url="https://example.com/b", text="beta")
        with PageStore(self.path) as store:
            fingerprint = store.upsert_indexed(self.first, PROFILE, whole(self.first), [[1, 0]])
            store.upsert_indexed(self.second, PROFILE, whole(self.second), [[0, 1]])
        self.encoder = QueryEncoder(fingerprint)
        self.loads = 0

        def factory(_):
            self.loads += 1
            return self.encoder
        self.factory = factory
        self.app = create_app(self.path, "unused-model", encoder_factory=factory)

    def test_shared_provider_reads_index_obeys_limit_and_preserves_real_scores(self):
        self.assertEqual(self.loads, 0)
        with TestClient(self.app) as client:
            for limit in (1, 2):
                response = client.post("/api/v1/search", json={"query": "alpha", "limit": limit})
                self.assertEqual(response.status_code, 200)
                body = response.json()
                self.assertEqual((body["ai_strictness"], body["total"]), (0, limit))
                self.assertEqual(body["results"][0]["id"], self.first["page_id"])
                self.assertIsNone(body["results"][0]["ai_score"])
                self.assertAlmostEqual(body["results"][0]["relevance_score"], 2/61)
                self.assertEqual(body["results"][0]["final_score"], body["results"][0]["relevance_score"])
            self.assertEqual(self.loads, 1)
            self.assertNotIn("app.services.async_crawler", sys.modules)

    def test_invalid_requests_and_unavailable_ai_filter_do_not_run_encoder(self):
        with TestClient(self.app) as client:
            for body in ({"query": "alpha", "ai_strictness": 50}, {"query": "alpha", "limit": 101},
                         {"query": " "}, {"query": "alpha", "limit": True}):
                self.assertEqual(client.post("/api/v1/search", json=body).status_code, 422)
        self.assertEqual(self.encoder.calls, 0)

    def test_committed_body_change_returns_readiness_error_and_deletion_recovers(self):
        with TestClient(self.app) as client:
            with PageStore(self.path) as store:
                store.upsert(make_page(text="new alpha"))
            response = client.post("/api/v1/search", json={"query": "alpha"})
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json()["detail"], {"code": "index_not_ready", "indexed_pages": 1,
                                                         "total_pages": 2})
            with PageStore(self.path) as store:
                store.delete(self.first["page_id"])
            body = client.post("/api/v1/search", json={"query": "alpha"}).json()
            self.assertEqual([item["id"] for item in body["results"]], [self.second["page_id"]])

    def test_missing_database_fails_startup_before_model_loading(self):
        missing = self.path.with_name("missing.sqlite3")
        app = create_app(missing, "unused-model", encoder_factory=self.factory)
        with self.assertRaises(sqlite3.OperationalError):
            with TestClient(app):
                pass
        self.assertFalse(missing.exists())
        self.assertEqual(self.loads, 0)

    def test_team_frontend_origin_can_make_json_requests(self):
        with TestClient(self.app) as client:
            response = client.options("/api/v1/search", headers={"Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["access-control-allow-origin"], "http://localhost:3000")


if __name__ == "__main__":
    unittest.main()
