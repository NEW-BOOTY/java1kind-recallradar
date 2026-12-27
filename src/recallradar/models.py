# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""Canonical recall record for RecallRadar.

One normalized schema for every official source (spec §5). Source-specific
fields are mapped into this shape by per-source normalizers; the original
payload is preserved verbatim in ``raw`` where the source terms permit it.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class CanonicalRecall:
    source_agency: str                      # e.g. "CPSC"
    source_id: str                          # official identifier, e.g. CPSC RecallNumber
    title: str
    product_name: str = ""
    brand: str = ""
    manufacturer: str = ""
    category: str = ""
    model_identifiers: list[str] = field(default_factory=list)
    upcs: list[str] = field(default_factory=list)
    publication_date: str = ""              # ISO date from the source, preserved
    update_date: str = ""                   # source LastPublishDate where provided
    hazard: str = ""
    remedy: str = ""
    description: str = ""
    consumer_contact: str = ""
    official_url: str = ""                  # link to the authoritative notice
    retrieved_at: str = ""                  # ingestion timestamp (UTC ISO)
    raw: dict = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        if not self.retrieved_at:
            self.retrieved_at = utcnow_iso()

    @property
    def internal_id(self) -> str:
        return f"{self.source_agency}:{self.source_id}"

    def content_hash(self) -> str:
        """Hash of the substantive fields; a change means a new version."""
        payload = {
            k: v for k, v in asdict(self).items()
            if k not in ("raw", "retrieved_at")
        }
        return hashlib.sha256(
            json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest()

    def completeness(self) -> tuple[float, str]:
        """Data confidence / completeness status (spec §5)."""
        checks = [
            bool(self.title), bool(self.product_name), bool(self.manufacturer),
            bool(self.category), bool(self.publication_date),
            bool(self.hazard), bool(self.remedy), bool(self.official_url),
            bool(self.model_identifiers or self.upcs),
        ]
        score = sum(checks) / len(checks)
        status = "complete" if score >= 0.85 else ("partial" if score >= 0.5 else "sparse")
        return round(score, 3), status

    def to_dict(self) -> dict:
        d = asdict(self)
        d["internal_id"] = self.internal_id
        score, status = self.completeness()
        d["completeness_score"] = score
        d["completeness_status"] = status
        return d


# Copyright © 2026 Devin B. Royal. All Rights Reserved.
