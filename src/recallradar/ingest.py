# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""Ingestion pipeline (spec §5): fetch -> validate -> normalize -> store.

- Fetcher is injectable so tests run fully offline with mocked responses.
- Transient failures are retried with exponential backoff.
- Malformed records are counted and skipped, never stored, never alerted on.
- Every run is written to the ingestion audit history.
"""
from __future__ import annotations

import json
import time
import urllib.request
from dataclasses import dataclass, field
from typing import Callable

from .normalize import map_cpsc_record
from .store import IngestOutcome, RecallStore

CPSC_RECALL_ENDPOINT = "https://www.saferproducts.gov/RestWebServices/Recall"


@dataclass
class IngestReport:
    source_agency: str
    fetched: int = 0
    inserted: int = 0
    duplicates: int = 0
    updated: int = 0
    malformed: int = 0
    errors: list[str] = field(default_factory=list)
    new_recalls: list = field(default_factory=list)  # inserted/updated canonical records

    @property
    def ok(self) -> bool:
        return not self.errors


def http_fetch(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "RecallRadar/0.1 (+JAVA1KIND)"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - fixed official host
        return resp.read()


def fetch_with_retry(fetcher: Callable[[str], bytes], url: str,
                     attempts: int = 3, backoff_s: float = 0.5) -> bytes:
    last: Exception | None = None
    for i in range(attempts):
        try:
            return fetcher(url)
        except Exception as exc:  # transient network / 5xx
            last = exc
            if i < attempts - 1:
                time.sleep(backoff_s * (2 ** i))
    raise RuntimeError(f"fetch failed after {attempts} attempts: {last}")


def build_cpsc_url(date_start: str = "", date_end: str = "", recall_number: str = "") -> str:
    params = ["format=json"]
    if recall_number:
        params.append(f"RecallNumber={recall_number}")
    if date_start:
        params.append(f"RecallDateStart={date_start}")
    if date_end:
        params.append(f"RecallDateEnd={date_end}")
    return CPSC_RECALL_ENDPOINT + "?" + "&".join(params)


def ingest_cpsc_payload(store: RecallStore, payload: bytes | str | list,
                        run_source: str = "CPSC") -> IngestReport:
    """Ingest an already-fetched CPSC payload (used by tests and file import)."""
    report = IngestReport(source_agency=run_source)
    run_id = store.start_run(run_source)
    try:
        if isinstance(payload, (bytes, str)):
            data = json.loads(payload)
        else:
            data = payload
        if not isinstance(data, list):
            raise ValueError("CPSC payload is not a JSON array")
    except Exception as exc:
        report.errors.append(str(exc))
        store.finish_run(run_id, status="failed", fetched=0, inserted=0,
                         duplicates=0, updated=0, malformed=0, error=str(exc))
        return report
    report.fetched = len(data)
    for rec in data:
        try:
            canonical = map_cpsc_record(rec)
        except ValueError as exc:
            report.malformed += 1
            report.errors.append(f"malformed record skipped: {exc}")
            continue
        outcome = store.upsert(canonical)
        if outcome is IngestOutcome.INSERTED:
            report.inserted += 1
            report.new_recalls.append(canonical)
        elif outcome is IngestOutcome.UPDATED:
            report.updated += 1
            report.new_recalls.append(canonical)
        else:
            report.duplicates += 1
    # Malformed-record notes are diagnostics, not run failures.
    run_errors = [e for e in report.errors if not e.startswith("malformed record")]
    store.finish_run(run_id, status="ok" if not run_errors else "failed",
                     fetched=report.fetched, inserted=report.inserted,
                     duplicates=report.duplicates, updated=report.updated,
                     malformed=report.malformed,
                     error="; ".join(run_errors))
    return report


def ingest_cpsc_live(store: RecallStore, date_start: str = "", date_end: str = "",
                     fetcher: Callable[[str], bytes] = http_fetch) -> IngestReport:
    url = build_cpsc_url(date_start, date_end)
    try:
        payload = fetch_with_retry(fetcher, url)
    except Exception as exc:
        report = IngestReport(source_agency="CPSC")
        report.errors.append(str(exc))
        run_id = store.start_run("CPSC")
        store.finish_run(run_id, status="failed", fetched=0, inserted=0,
                         duplicates=0, updated=0, malformed=0, error=str(exc))
        return report
    return ingest_cpsc_payload(store, payload)


# Copyright © 2026 Devin B. Royal. All Rights Reserved.
