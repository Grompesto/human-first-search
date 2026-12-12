"""Indexing control-flow tests; the small unit-vector encoder does not model semantics."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from retrieval import IndexingError, PageStore, TextChunk, index_jsonl
from retrieval.vectors import profile_signature
from test_store import make_page


class CountingEncoder:
    def __init__(self, model="control-flow-fixture"):
        self.profile = {"artifacts": {"dimension": 2, "max_tokens": 512},
                        "normalization": "L2", "model": model}
        self.fingerprint = profile_signature(self.profile)[0]
        self.calls = 0
        self.fail = False
        self.on_encode = None

    def split(self, text):
        return [TextChunk(0, 0, len(text), text, 1)]

    def encode_passages(self, texts, *, batch_size):
        self.calls += 1
        if self.fail:
            raise RuntimeError("planned encoder failure")
        if self.on_encode:
            self.on_encode()
        return [[1, 0] for _ in texts]


class IndexingTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.source = self.directory / "pages.jsonl"
        self.database = self.directory / "pages.sqlite3"

    def write(self, records):
        self.source.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", "-m", "retrieval", *map(str, args)],
                              cwd=Path(__file__).resolve().parents[2], capture_output=True,
                              encoding="utf-8", errors="replace", timeout=10)

    def test_cold_index_and_reopen_reuse_without_encoder_calls(self):
        records = [make_page(), make_page(url="https://example.com/b")]
        self.write(records)
        encoder = CountingEncoder()
        with PageStore(self.database) as store:
            first = index_jsonl(store, self.source, encoder)
            self.assertEqual((first.records_processed, first.indexed_records, first.chunks_written), (2, 2, 2))
        with PageStore(self.database) as store:
            second = index_jsonl(store, self.source, encoder)
            self.assertEqual((second.reused_records, second.indexed_records, second.chunks_written), (2, 0, 0))
            self.assertEqual(store.count(), 2)
        self.assertEqual(encoder.calls, 2)

    def test_metadata_refresh_and_body_change_are_distinguished(self):
        record = make_page()
        self.write([record])
        encoder = CountingEncoder()
        with PageStore(self.database) as store:
            index_jsonl(store, self.source, encoder)
            metadata = {**record, "title": "refreshed", "fetched_at": "2026-12-12T10:00:00Z"}
            self.write([metadata])
            self.assertEqual(index_jsonl(store, self.source, encoder).reused_records, 1)
            self.assertEqual(store.get(record["page_id"]), metadata)
            updated = make_page(text="changed body")
            self.write([updated])
            self.assertEqual(index_jsonl(store, self.source, encoder).indexed_records, 1)
            self.assertEqual(encoder.calls, 2)

    def test_changed_profile_does_not_reuse_another_vector_space(self):
        self.write([make_page()])
        with PageStore(self.database) as store:
            index_jsonl(store, self.source, CountingEncoder("first"))
            encoder = CountingEncoder("second")
            report = index_jsonl(store, self.source, encoder)
            self.assertEqual(report.indexed_records, 1)
            self.assertEqual(encoder.calls, 1)

    def test_later_parse_error_keeps_prior_commit_and_rerun_resumes(self):
        first, second = make_page(), make_page(url="https://example.com/b")
        self.write([first])
        with self.source.open("ab") as stream:
            stream.write(b"invalid\n")
        encoder = CountingEncoder()
        with PageStore(self.database) as store:
            with self.assertRaises(IndexingError) as raised:
                index_jsonl(store, self.source, encoder)
            self.assertEqual(raised.exception.line_number, 2)
            self.assertEqual(raised.exception.report.records_processed, 1)
            self.assertEqual(store.count(), 1)
            self.write([first, second])
            report = index_jsonl(store, self.source, encoder)
            self.assertEqual((report.indexed_records, report.reused_records), (1, 1))
            self.assertEqual(encoder.calls, 2)

    def test_encoder_failure_preserves_previous_complete_page(self):
        original = make_page()
        encoder = CountingEncoder()
        self.write([original])
        with PageStore(self.database) as store:
            index_jsonl(store, self.source, encoder)
            self.write([make_page(text="updated")])
            encoder.fail = True
            with self.assertRaises(IndexingError) as raised:
                index_jsonl(store, self.source, encoder)
            self.assertEqual(raised.exception.report.records_processed, 0)
            self.assertEqual(store.get(original["page_id"]), original)
            self.assertEqual(store.embedding_count(original["page_id"], encoder.fingerprint), 1)

    def test_invalid_fingerprint_record_is_rejected_before_encoding(self):
        self.write([{**make_page(), "text_hash": "wrong"}])
        encoder = CountingEncoder()
        with PageStore(self.database) as store:
            with self.assertRaises(IndexingError):
                index_jsonl(store, self.source, encoder)
            self.assertEqual(encoder.calls, 0)
            self.assertEqual(store.count(), 0)

    def test_limit_does_not_parse_next_line_and_always_closes_source(self):
        self.write([make_page()])
        with self.source.open("ab") as stream:
            stream.write(b"invalid\n")
        with PageStore(self.database) as store:
            report = index_jsonl(store, self.source, CountingEncoder(), max_records=1)
            self.assertEqual(report.records_processed, 1)
        self.source.unlink()

    def test_progress_runs_after_commit_and_failure_reports_committed_count(self):
        self.write([make_page()])
        encoder = CountingEncoder()

        def observer(state):
            with PageStore(self.database) as independent:
                self.assertEqual(independent.count(), state.records_processed)
            raise RuntimeError("observer failed")

        with PageStore(self.database) as store:
            with self.assertRaises(IndexingError) as raised:
                index_jsonl(store, self.source, encoder, on_progress=observer)
            self.assertEqual(raised.exception.report.records_processed, 1)
            self.assertEqual(index_jsonl(store, self.source, encoder).reused_records, 1)
            self.assertEqual(encoder.calls, 1)

    def test_encoding_does_not_hold_a_write_transaction(self):
        self.write([make_page()])
        encoder = CountingEncoder()

        def independent_write():
            with PageStore(self.database) as other:
                other.upsert(make_page(url="https://example.com/independent"))

        encoder.on_encode = independent_write
        with PageStore(self.database) as store:
            index_jsonl(store, self.source, encoder)
            self.assertEqual(store.count(), 2)

    def test_zero_chunk_completion_duplicate_ids_and_absence(self):
        record = make_page()
        encoder = CountingEncoder()
        encoder.split = lambda text: []
        self.write([record, {**record, "title": "last occurrence"}])
        with PageStore(self.database) as store:
            store.upsert(make_page(url="https://example.com/absent"))
            report = index_jsonl(store, self.source, encoder)
            self.assertEqual((report.indexed_records, report.reused_records, report.chunks_written), (1, 1, 0))
            self.assertEqual(store.get(record["page_id"])["title"], "last occurrence")
            self.assertEqual(store.count(), 2)

    def test_invalid_configuration_and_cli_arguments(self):
        self.write([make_page()])
        encoder = CountingEncoder()
        with PageStore(self.database) as store:
            for options in ({"batch_size": 0}, {"batch_size": True}, {"max_records": -1}):
                with self.subTest(options=options), self.assertRaises((ValueError, TypeError)):
                    index_jsonl(store, self.source, encoder, **options)
            encoder.fingerprint = "wrong"
            with self.assertRaises(ValueError):
                index_jsonl(store, self.source, encoder)
        self.assertIn("index-jsonl", self.cli("--help").stdout)
        self.assertEqual(self.cli("index-jsonl", self.source, "--database", self.database).returncode, 2)
        missing = self.cli("index-jsonl", self.source, "--database", self.database,
                           "--model-dir", self.directory / "missing")
        self.assertEqual(missing.returncode, 1)
        self.assertNotIn("Traceback", missing.stderr)


if __name__ == "__main__":
    unittest.main()
