"""Run the versioned HTTP lifecycle locally with real E5 and a temporary corpus."""

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import tempfile

from fastapi.testclient import TestClient

from retrieval import E5Encoder, PageStore, index_jsonl
from retrieval.api import create_app


def _page(text: str, *, name: str, title: str) -> dict:
    # These are explicit example records; the demo never crawls their URLs.
    url = f"https://example.com/retrieval-demo/{name}"
    return {"schema_version": 1, "url": url, "title": title, "text": text, "language": "en",
            "page_id": "sha256:" + hashlib.sha256(url.encode("utf-8")).hexdigest(),
            "text_hash": "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(f"Lifecycle demo failed: {message}")


def run_demo(encoder) -> dict:
    """Use a supplied encoder once; check persistence across fresh app lifespans.

    This is a functional example, not a relevance benchmark. Both demo pages
    fit the requested Top-2; no assumption about their relative ranks is needed.
    Indexing and HTTP requests are sequential, sharing one model instance.
    """
    first = _page("A rollback reverses uncommitted database modifications. Use ROLLBACK before "
                  "COMMIT to undo changes in a transaction.", name="database", title="Rollback guide")
    second = _page("A telescope observes distant stars and galaxies in the night sky.",
                   name="astronomy", title="Telescope guide")
    updated = _page("A database transaction can be rolled back before commit. ROLLBACK cancels "
                    "all uncommitted changes made inside that transaction.",
                    name="database", title="Updated rollback guide")
    payload = {"query": "How can I undo database modifications?", "ai_strictness": 0, "limit": 2}
    steps = []
    with tempfile.TemporaryDirectory(prefix="hfs-lifecycle-") as directory:
        database, source = Path(directory) / "pages.sqlite3", Path(directory) / "pages.jsonl"

        def index(records):
            source.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")
            with PageStore(database) as store:
                return index_jsonl(store, source, encoder)

        initial = index([first, second])
        _require(initial.indexed_records == 2, "both initial records must be indexed")
        steps.append({"step": "index", "report": asdict(initial)})

        def app():
            return create_app(database, "unused-model-path", encoder_factory=lambda _: encoder)

        with TestClient(app()) as client:
            response = client.post("/api/v1/search", json=payload)
            _require(response.status_code == 200 and response.json()["total"] == 2, "initial HTTP search")
            _require({item["id"] for item in response.json()["results"]} ==
                     {first["page_id"], second["page_id"]}, "initial stable page IDs")
            steps.append({"step": "search", "total": 2})

            with PageStore(database) as store:
                store.upsert(updated)
            response = client.post("/api/v1/search", json=payload)
            _require(response.status_code == 503 and response.json()["detail"] == {
                "code": "index_not_ready", "indexed_pages": 1, "total_pages": 2}, "body-update invalidation")
            steps.append({"step": "update", "http_status": 503, "indexed_pages": 1, "total_pages": 2})

            reindexed = index([updated])
            _require(reindexed.indexed_records == 1, "changed page must be re-encoded")
            response = client.post("/api/v1/search", json=payload)
            _require(response.status_code == 200, "search after reindexing")
            item = next((item for item in response.json()["results"] if item["id"] == first["page_id"]), None)
            _require(item is not None and item["title"] == updated["title"], "updated title and stable page ID")
            steps.append({"step": "reindex", "report": asdict(reindexed), "stable_page_id": first["page_id"]})

            reused = index([updated])
            _require(reused.reused_records == 1 and reused.chunks_written == 0, "unchanged embedding reuse")
            steps.append({"step": "reuse", "report": asdict(reused)})

            with PageStore(database) as store:
                _require(store.delete(first["page_id"]), "delete indexed page")
                _require(store.embedding_count(first["page_id"], encoder.fingerprint) is None,
                         "delete must remove the embedding completion marker")
            response = client.post("/api/v1/search", json=payload)
            _require(response.status_code == 200 and [item["id"] for item in response.json()["results"]] ==
                     [second["page_id"]], "deleted page must disappear from HTTP search")
            steps.append({"step": "delete", "total": 1})

        # A fresh app/store reads persisted state. The supplied model remains loaded.
        with TestClient(app()) as restarted:
            response = restarted.post("/api/v1/search", json=payload)
            _require(response.status_code == 200 and [item["id"] for item in response.json()["results"]] ==
                     [second["page_id"]], "fresh application must preserve deletion")
            steps.append({"step": "app_restart", "total": 1})
    return {"status": "ok", "encoder_fingerprint": encoder.fingerprint, "steps": steps}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True, help="Prepared local E5 directory")
    args = parser.parse_args(argv)
    report = run_demo(E5Encoder(args.model_dir))
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
