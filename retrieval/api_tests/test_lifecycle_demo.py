"""Check the public demo's control flow without weights or network access."""

from pathlib import Path
import sys
import unittest

from retrieval.examples.lifecycle_demo import run_demo

sys.path.insert(0, str(Path(__file__).parents[1] / "tests"))
from test_indexing import CountingEncoder


class DemoEncoder(CountingEncoder):
    def encode_query(self, query):
        return [1, 0]


class LifecycleDemoTest(unittest.TestCase):
    def test_persisted_lifecycle_uses_public_indexing_and_http_contract(self):
        encoder = DemoEncoder()
        report = run_demo(encoder)
        self.assertEqual(report["status"], "ok")
        self.assertEqual([step["step"] for step in report["steps"]],
                         ["index", "search", "update", "reindex", "reuse", "delete", "app_restart"])
        self.assertEqual(encoder.calls, 3)  # Two initial documents and one changed document.


if __name__ == "__main__":
    unittest.main()
