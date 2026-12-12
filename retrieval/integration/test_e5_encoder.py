"""Explicit real-model tests; require a prepared local model and semantic venv."""

import os
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from retrieval import E5Encoder, HybridSearch, IndexNotReady, PageStore, download_e5, index_jsonl


class E5EncoderIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = Path(os.environ["HFS_E5_MODEL_DIR"])
        cls.encoder = E5Encoder(cls.directory)

    def test_actual_vectors_are_float32_finite_and_normalized(self):
        vectors = self.encoder.encode_passages(["A database stores information.", "A distant star."],
                                               batch_size=2)
        query = self.encoder.encode_query("How is data stored?")
        self.assertEqual(vectors.shape, (2, 384))
        self.assertEqual(query.shape, (384,))
        self.assertEqual(vectors.dtype, np.dtype("float32"))
        self.assertTrue(np.isfinite(vectors).all())
        np.testing.assert_allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)
        np.testing.assert_allclose(np.linalg.norm(query), 1, atol=1e-5)
        self.assertEqual(self.encoder.encode_passages([]).shape, (0, 384))

    def test_small_semantic_contrast_ranks_the_database_passage_first(self):
        vectors = self.encoder.encode_passages([
            "A rollback reverses uncommitted database modifications.",
            "A telescope observes distant galaxies.",
            "Bread dough rises because yeast produces gas.",
        ])
        query = self.encoder.encode_query("How can I undo changes in a transaction?")
        self.assertEqual(int(np.argmax(vectors @ query)), 0)

    def test_query_and_passage_prefixes_produce_different_vectors(self):
        text = "A transaction changes data."
        query = self.encoder.encode_query(text)
        passage = self.encoder.encode_passages([text])[0]
        self.assertFalse(np.allclose(query, passage))

    def test_oversized_inputs_are_rejected_and_split_passages_fit(self):
        text = "transaction " * 600
        with self.assertRaisesRegex(ValueError, "512"):
            self.encoder.encode_query(text)
        with self.assertRaisesRegex(ValueError, "512"):
            self.encoder.encode_passages([text])
        chunks = self.encoder.split(text + "한국어 번역")
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(chunk.token_count <= 512 for chunk in chunks))
        self.assertEqual(self.encoder.encode_passages([c.text for c in chunks]).shape,
                         (len(chunks), 384))

    def test_invalid_inputs_and_batch_size(self):
        for value in ("", " \n", None):
            with self.subTest(value=value), self.assertRaises((ValueError, TypeError)):
                self.encoder.encode_query(value)
        with self.assertRaises(TypeError):
            self.encoder.encode_passages("bare string")
        for batch_size in (True, 1.5, 0):
            with self.subTest(batch_size=batch_size), self.assertRaises((TypeError, ValueError)):
                self.encoder.encode_passages(["passage"], batch_size=batch_size)

    def test_profile_is_detached_and_chunking_changes_fingerprint(self):
        profile = self.encoder.profile
        profile["overlap_tokens"] = -1
        self.assertEqual(self.encoder.profile["overlap_tokens"], 64)
        other = E5Encoder(self.directory, overlap_tokens=32)
        self.assertNotEqual(other.fingerprint, self.encoder.fingerprint)
        np.testing.assert_allclose(other.encode_query("query"),
                                   self.encoder.encode_query("query"), atol=1e-5)

    def test_prepared_model_is_reused_with_network_disabled(self):
        self.assertEqual(download_e5(self.directory), self.directory)

    def test_real_embeddings_survive_restart_and_follow_page_lifecycle(self):
        text = "A rollback reverses uncommitted database modifications."
        url = "https://example.com/transaction"
        record = {"schema_version": 1, "url": url, "title": "Transactions", "text": text,
                  "page_id": "sha256:" + hashlib.sha256(url.encode()).hexdigest(),
                  "text_hash": "sha256:" + hashlib.sha256(text.encode()).hexdigest()}
        chunks = self.encoder.split(text)
        vectors = self.encoder.encode_passages([chunk.text for chunk in chunks])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pages.sqlite3"
            with PageStore(path) as store:
                fingerprint = store.upsert_indexed(record, self.encoder.profile, chunks, vectors)
                self.assertEqual(fingerprint, self.encoder.fingerprint)
            with PageStore(path) as store:
                self.assertEqual(store.embedding_count(record["page_id"], fingerprint), len(chunks))
                store.upsert({**record, "title": "New title"})
                self.assertEqual(store.embedding_count(record["page_id"], fingerprint), len(chunks))
                changed = "A commit makes transaction updates durable."
                store.upsert({**record, "text": changed,
                              "text_hash": "sha256:" + hashlib.sha256(changed.encode()).hexdigest()})
                self.assertIsNone(store.embedding_count(record["page_id"], fingerprint))
                store.upsert_indexed(record, self.encoder.profile, chunks, vectors)
                store.delete(record["page_id"])
                self.assertIsNone(store.embedding_count(record["page_id"], fingerprint))

    def test_persisted_semantic_search_ranks_real_passages_after_reopen(self):
        bodies = ["A rollback reverses uncommitted database modifications.",
                  "A telescope observes distant galaxies.",
                  "Bread dough rises because yeast produces gas."]
        vectors = self.encoder.encode_passages(bodies)
        records = []
        for i, body in enumerate(bodies):
            url = f"https://example.com/doc/{i}"
            records.append({"schema_version": 1, "url": url, "title": f"Document {i}",
                            "text": body, "page_id": "sha256:" + hashlib.sha256(url.encode()).hexdigest(),
                            "text_hash": "sha256:" + hashlib.sha256(body.encode()).hexdigest()})
        query = self.encoder.encode_query("How can I undo changes in a transaction?")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pages.sqlite3"
            with PageStore(path) as store:
                for record, vector in zip(records, vectors):
                    store.upsert_indexed(record, self.encoder.profile,
                                         self.encoder.split(record["text"]), [vector])
            with PageStore(path) as store:
                hits = store.search_semantic(query, self.encoder.fingerprint, top_k=2)
                self.assertEqual(len(hits), 2)
                self.assertEqual(hits[0].page_id, records[0]["page_id"])
                self.assertIn("rollback", hits[0].excerpt)
                store.delete(records[0]["page_id"])
                self.assertNotIn(records[0]["page_id"], [hit.page_id for hit in
                                 store.search_semantic(query, self.encoder.fingerprint)])

    def test_indexing_cli_reuses_real_embeddings_after_restart(self):
        bodies = ["A rollback reverses uncommitted database modifications.",
                  "A telescope observes distant galaxies."]
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "corpus.jsonl"
            database = Path(directory) / "pages.sqlite3"
            records = []
            for i, body in enumerate(bodies):
                url = f"https://example.com/index/{i}"
                records.append({"schema_version": 1, "url": url, "title": str(i), "text": body,
                                "page_id": "sha256:" + hashlib.sha256(url.encode()).hexdigest(),
                                "text_hash": "sha256:" + hashlib.sha256(body.encode()).hexdigest()})
            source.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")
            command = [sys.executable, "-B", "-m", "retrieval", "index-jsonl", str(source),
                       "--database", str(database), "--model-dir", str(self.directory)]
            reports = []
            for _ in range(2):
                result = subprocess.run(command, cwd=Path(__file__).resolve().parents[2],
                                        capture_output=True, encoding="utf-8", timeout=60)
                self.assertEqual(result.returncode, 0, result.stderr)
                reports.append(json.loads(result.stdout))
            self.assertEqual((reports[0]["indexed_records"], reports[0]["reused_records"]), (2, 0))
            self.assertEqual((reports[1]["indexed_records"], reports[1]["reused_records"],
                              reports[1]["chunks_written"]), (0, 2, 0))
            with PageStore(database) as store:
                self.assertEqual(store.count(), 2)
                for record in records:
                    self.assertEqual(store.get(record["page_id"]), record)

    def test_real_hybrid_api_and_cli_return_shared_rank_provenance(self):
        bodies = ["A rollback reverses uncommitted database modifications.",
                  "A telescope observes distant galaxies."]
        records = []
        for i, body in enumerate(bodies):
            url = f"https://example.com/hybrid/{i}"
            records.append({"schema_version": 1, "url": url, "title": str(i), "text": body,
                            "page_id": "sha256:" + hashlib.sha256(url.encode()).hexdigest(),
                            "text_hash": "sha256:" + hashlib.sha256(body.encode()).hexdigest()})
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "corpus.jsonl"
            database = Path(directory) / "pages.sqlite3"
            source.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")
            with PageStore(database) as store:
                index_jsonl(store, source, self.encoder)
                hits = HybridSearch(store, self.encoder).search("rollback transaction", top_k=2)
                self.assertEqual(hits[0].page_id, records[0]["page_id"])
                self.assertEqual((hits[0].keyword_rank, hits[0].semantic_rank), (1, 1))
            result = subprocess.run([sys.executable, "-B", "-m", "retrieval", "search",
                                     "rollback transaction", "--database", str(database),
                                     "--model-dir", str(self.directory), "--top-k", "2"],
                                    cwd=Path(__file__).resolve().parents[2], capture_output=True,
                                    encoding="utf-8", timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["mode"], "hybrid")
            self.assertEqual(report["fingerprint"], self.encoder.fingerprint)
            self.assertEqual(report["results"][0]["page_id"], records[0]["page_id"])
            with PageStore(database) as store:
                changed = "Changed body"
                store.upsert({**records[0], "text": changed,
                              "text_hash": "sha256:" + hashlib.sha256(changed.encode()).hexdigest()})
                with self.assertRaises(IndexNotReady):
                    HybridSearch(store, self.encoder).search("rollback transaction")


if __name__ == "__main__":
    unittest.main()
