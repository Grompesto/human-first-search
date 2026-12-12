"""Resumable JSONL indexing: compute outside transactions, commit one page at a time."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from itertools import islice
import json
from pathlib import Path
from typing import Protocol

from .chunking import TextChunk
from .ingest import CorpusImportError, read_jsonl
from .store import PageStore
from .vectors import profile_signature


class PageEncoder(Protocol):
    @property
    def profile(self) -> dict: ...

    @property
    def fingerprint(self) -> str: ...

    def split(self, text: str) -> list[TextChunk]: ...
    def encode_passages(self, texts: list[str], *, batch_size: int): ...


@dataclass(frozen=True, slots=True)
class IndexReport:
    fingerprint: str
    records_processed: int = 0
    indexed_records: int = 0
    reused_records: int = 0
    chunks_written: int = 0


class IndexingError(CorpusImportError):
    def __init__(self, source: Path, line_number: int, reason: str, report: IndexReport):
        self.report = report
        super().__init__(source, line_number, f"{reason} (committed records: {report.records_processed})")


def index_jsonl(store: PageStore, source: str | Path, encoder: PageEncoder, *,
                batch_size: int = 16, max_records: int | None = None,
                on_progress: Callable[[IndexReport], None] | None = None) -> IndexReport:
    """Apply file records in order, preserving earlier commits after a later failure.

    Reuse requires exact body bytes and the same profile. Metadata is still
    replaced. Duplicate IDs use last-record-wins; absence never deletes a page.
    Progress callbacks run after commit and receive only committed counters.
    """
    for name, value in (("batch_size", batch_size), ("max_records", max_records)):
        if value is None and name == "max_records":
            continue
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be an integer")
        if value < 1:
            raise ValueError(f"{name} must be positive")
    source = Path(source)
    fingerprint, _, profile_json = profile_signature(encoder.profile)
    profile = json.loads(profile_json)
    if fingerprint != encoder.fingerprint:
        raise ValueError("Encoder fingerprint differs from its profile")
    report = IndexReport(fingerprint)
    line_number = 0
    records = read_jsonl(source)
    try:
        for line_number, record in islice(records, max_records):
            try:
                cached = store.reuse_indexed(record, fingerprint)
                if cached is not None:
                    report = replace(report, records_processed=report.records_processed + 1,
                                     reused_records=report.reused_records + 1)
                else:
                    chunks = encoder.split(record["text"])
                    vectors = encoder.encode_passages([chunk.text for chunk in chunks], batch_size=batch_size)
                    store.upsert_indexed(record, profile, chunks, vectors)
                    report = replace(report, records_processed=report.records_processed + 1,
                                     indexed_records=report.indexed_records + 1,
                                     chunks_written=report.chunks_written + len(chunks))
                if on_progress is not None:
                    on_progress(report)
            except Exception as error:
                raise IndexingError(source, line_number, str(error), report) from error
    except IndexingError:
        raise
    except CorpusImportError as error:
        raise IndexingError(source, error.line_number, error.reason, report) from error
    except OSError as error:
        raise IndexingError(source, line_number + 1, str(error), report) from error
    finally:
        records.close()
    return report
