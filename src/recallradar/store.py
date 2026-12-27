# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""SQLite persistence: recalls, version history, ingestion audit, source health.

Deduplication key is (source_agency, source_id). Re-ingesting an unchanged
record is a duplicate; a changed record creates a new row in
``recall_versions`` and updates the current record — history is never
overwritten silently (spec §5).
"""
from __future__ import annotations

import json
import sqlite3
from enum import Enum

from .models import CanonicalRecall, utcnow_iso


class IngestOutcome(str, Enum):
    INSERTED = "inserted"
    DUPLICATE = "duplicate"
    UPDATED = "updated"


_SCHEMA = """
CREATE TABLE IF NOT EXISTS recalls (
    internal_id TEXT PRIMARY KEY,
    source_agency TEXT NOT NULL,
    source_id TEXT NOT NULL,
    title TEXT NOT NULL,
    product_name TEXT, brand TEXT, manufacturer TEXT, category TEXT,
    model_identifiers TEXT, upcs TEXT,
    publication_date TEXT, update_date TEXT,
    hazard TEXT, remedy TEXT, description TEXT, consumer_contact TEXT,
    official_url TEXT, retrieved_at TEXT,
    content_hash TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS recall_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    internal_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    content_hash TEXT NOT NULL,
    retrieved_at TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ingestion_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_agency TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    fetched INTEGER DEFAULT 0,
    inserted INTEGER DEFAULT 0,
    duplicates INTEGER DEFAULT 0,
    updated INTEGER DEFAULT 0,
    malformed INTEGER DEFAULT 0,
    error TEXT
);
CREATE TABLE IF NOT EXISTS source_health (
    source_agency TEXT PRIMARY KEY,
    last_success_at TEXT,
    last_failure_at TEXT,
    last_error TEXT,
    consecutive_failures INTEGER NOT NULL DEFAULT 0
);
"""


class RecallStore:
    def __init__(self, path: str = ":memory:"):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(_SCHEMA)
        self.conn.commit()

    # -- recalls ---------------------------------------------------------
    def upsert(self, recall: CanonicalRecall) -> IngestOutcome:
        h = recall.content_hash()
        row = self.conn.execute(
            "SELECT content_hash, version FROM recalls WHERE internal_id=?",
            (recall.internal_id,),
        ).fetchone()
        payload = json.dumps(recall.to_dict(), ensure_ascii=False)
        if row is None:
            self.conn.execute(
                """INSERT INTO recalls (internal_id, source_agency, source_id, title,
                   product_name, brand, manufacturer, category, model_identifiers,
                   upcs, publication_date, update_date, hazard, remedy, description,
                   consumer_contact, official_url, retrieved_at, content_hash,
                   version, payload)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,?)""",
                (recall.internal_id, recall.source_agency, recall.source_id,
                 recall.title, recall.product_name, recall.brand,
                 recall.manufacturer, recall.category,
                 json.dumps(recall.model_identifiers), json.dumps(recall.upcs),
                 recall.publication_date, recall.update_date, recall.hazard,
                 recall.remedy, recall.description, recall.consumer_contact,
                 recall.official_url, recall.retrieved_at, h, payload),
            )
            self._add_version(recall, 1, h, payload)
            self.conn.commit()
            return IngestOutcome.INSERTED
        if row["content_hash"] == h:
            return IngestOutcome.DUPLICATE
        version = row["version"] + 1
        self.conn.execute(
            """UPDATE recalls SET title=?, product_name=?, brand=?, manufacturer=?,
               category=?, model_identifiers=?, upcs=?, publication_date=?,
               update_date=?, hazard=?, remedy=?, description=?, consumer_contact=?,
               official_url=?, retrieved_at=?, content_hash=?, version=?, payload=?
               WHERE internal_id=?""",
            (recall.title, recall.product_name, recall.brand, recall.manufacturer,
             recall.category, json.dumps(recall.model_identifiers),
             json.dumps(recall.upcs), recall.publication_date, recall.update_date,
             recall.hazard, recall.remedy, recall.description,
             recall.consumer_contact, recall.official_url, recall.retrieved_at,
             h, version, payload, recall.internal_id),
        )
        self._add_version(recall, version, h, payload)
        self.conn.commit()
        return IngestOutcome.UPDATED

    def _add_version(self, recall: CanonicalRecall, version: int, h: str, payload: str) -> None:
        self.conn.execute(
            "INSERT INTO recall_versions (internal_id, version, content_hash, retrieved_at, payload) VALUES (?,?,?,?,?)",
            (recall.internal_id, version, h, recall.retrieved_at, payload),
        )

    def get(self, internal_id: str) -> dict | None:
        row = self.conn.execute(
            "SELECT payload FROM recalls WHERE internal_id=?", (internal_id,)
        ).fetchone()
        return json.loads(row["payload"]) if row else None

    def search(self, query: str = "", category: str = "", limit: int = 50) -> list[dict]:
        sql = "SELECT payload FROM recalls WHERE 1=1"
        args: list = []
        if query:
            sql += " AND (title LIKE ? OR product_name LIKE ? OR manufacturer LIKE ?)"
            like = f"%{query}%"
            args += [like, like, like]
        if category:
            sql += " AND category LIKE ?"
            args.append(f"%{category}%")
        sql += " ORDER BY publication_date DESC LIMIT ?"
        args.append(limit)
        return [json.loads(r["payload"]) for r in self.conn.execute(sql, args)]

    def count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) c FROM recalls").fetchone()["c"]

    def version_count(self, internal_id: str) -> int:
        return self.conn.execute(
            "SELECT COUNT(*) c FROM recall_versions WHERE internal_id=?",
            (internal_id,),
        ).fetchone()["c"]

    # -- audit / health ----------------------------------------------------
    def start_run(self, source_agency: str) -> int:
        cur = self.conn.execute(
            "INSERT INTO ingestion_runs (source_agency, started_at, status) VALUES (?,?, 'running')",
            (source_agency, utcnow_iso()),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def finish_run(self, run_id: int, *, status: str, fetched: int, inserted: int,
                   duplicates: int, updated: int, malformed: int, error: str = "") -> None:
        self.conn.execute(
            """UPDATE ingestion_runs SET finished_at=?, status=?, fetched=?,
               inserted=?, duplicates=?, updated=?, malformed=?, error=?
               WHERE id=?""",
            (utcnow_iso(), status, fetched, inserted, duplicates, updated,
             malformed, error or None, run_id),
        )
        now = utcnow_iso()
        if status == "ok":
            self.conn.execute(
                """INSERT INTO source_health (source_agency, last_success_at, consecutive_failures)
                   VALUES ((SELECT source_agency FROM ingestion_runs WHERE id=?), ?, 0)
                   ON CONFLICT(source_agency) DO UPDATE SET
                     last_success_at=excluded.last_success_at, consecutive_failures=0""",
                (run_id, now),
            )
        else:
            self.conn.execute(
                """INSERT INTO source_health (source_agency, last_failure_at, last_error, consecutive_failures)
                   VALUES ((SELECT source_agency FROM ingestion_runs WHERE id=?), ?, ?, 1)
                   ON CONFLICT(source_agency) DO UPDATE SET
                     last_failure_at=excluded.last_failure_at,
                     last_error=excluded.last_error,
                     consecutive_failures=source_health.consecutive_failures+1""",
                (run_id, now, error),
            )
        self.conn.commit()

    def health(self, source_agency: str) -> dict | None:
        row = self.conn.execute(
            "SELECT * FROM source_health WHERE source_agency=?", (source_agency,)
        ).fetchone()
        return dict(row) if row else None


# Copyright © 2026 Devin B. Royal. All Rights Reserved.
