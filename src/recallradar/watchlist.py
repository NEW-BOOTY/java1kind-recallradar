# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""Watchlist store + alert queue with tenant isolation (spec §9, §10).

- Every rule and alert belongs to exactly one user_id.
- Reads/writes are always scoped by user_id; a customer can never see or
  modify another customer's rules (tested).
- Alert queue enforces a unique (user_id, recall_id, rule_id) key so a
  recall can never generate duplicate notifications for the same rule.
- Plan limits are enforced at rule creation (Free 0 / Seller 25 / Business 100).
"""
from __future__ import annotations

import sqlite3

from .matching import MatchResult, WatchRule
from .models import utcnow_iso

PLAN_RULE_LIMITS = {"free": 0, "seller": 25, "business": 100, "enterprise": 1_000_000}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS watch_rules (
    rule_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    rule_type TEXT NOT NULL,
    value TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    recall_id TEXT NOT NULL,
    rule_id TEXT NOT NULL,
    classification TEXT NOT NULL,
    confidence REAL NOT NULL,
    explanation TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued',
    created_at TEXT NOT NULL,
    UNIQUE(user_id, recall_id, rule_id)
);
"""


class LimitExceeded(Exception):
    pass


class WatchlistStore:
    def __init__(self, path: str = ":memory:"):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(_SCHEMA)
        self.conn.commit()

    def add_rule(self, rule: WatchRule, plan: str = "seller") -> WatchRule:
        limit = PLAN_RULE_LIMITS[plan]
        count = self.conn.execute(
            "SELECT COUNT(*) c FROM watch_rules WHERE user_id=?", (rule.user_id,)
        ).fetchone()["c"]
        if count >= limit:
            raise LimitExceeded(f"plan '{plan}' allows {limit} monitoring rules")
        self.conn.execute(
            "INSERT INTO watch_rules (rule_id, user_id, rule_type, value, active) VALUES (?,?,?,?,?)",
            (rule.rule_id, rule.user_id, rule.rule_type, rule.value, int(rule.active)),
        )
        self.conn.commit()
        return rule

    def list_rules(self, user_id: str) -> list[WatchRule]:
        rows = self.conn.execute(
            "SELECT * FROM watch_rules WHERE user_id=? ORDER BY rule_id", (user_id,)
        ).fetchall()
        return [WatchRule(r["rule_id"], r["user_id"], r["rule_type"], r["value"], bool(r["active"])) for r in rows]

    def remove_rule(self, user_id: str, rule_id: str) -> bool:
        cur = self.conn.execute(
            "DELETE FROM watch_rules WHERE user_id=? AND rule_id=?", (user_id, rule_id)
        )
        self.conn.commit()
        return cur.rowcount > 0

    def queue_alerts(self, matches: list[MatchResult]) -> int:
        """Insert alerts; duplicates are suppressed by the UNIQUE key.
        Returns the number of newly queued alerts."""
        queued = 0
        for m in matches:
            cur = self.conn.execute(
                """INSERT OR IGNORE INTO alerts
                   (user_id, recall_id, rule_id, classification, confidence, explanation, created_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (m.user_id, m.recall_id, m.rule_id, m.classification,
                 m.confidence, m.explanation, utcnow_iso()),
            )
            queued += cur.rowcount
        self.conn.commit()
        return queued

    def list_alerts(self, user_id: str) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM alerts WHERE user_id=? ORDER BY id", (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]


# Copyright © 2026 Devin B. Royal. All Rights Reserved.
