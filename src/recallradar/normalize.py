# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""Text normalization + per-source field mapping (spec §5, §6).

Normalization rules used by both ingestion and matching:
- case-insensitive comparison
- punctuation is stripped / collapsed to single spaces
- model identifiers compare with separators removed (AB-123 == AB123)
"""
from __future__ import annotations

import re
import unicodedata

from .models import CanonicalRecall

_WS = re.compile(r"\s+")
_NON_ALNUM = re.compile(r"[^a-z0-9 ]+")


def normalize_text(value: str) -> str:
    text = unicodedata.normalize("NFKD", value or "")
    text = text.encode("ascii", "ignore").decode("ascii").lower()
    text = _NON_ALNUM.sub(" ", text)
    return _WS.sub(" ", text).strip()


def normalize_model(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (value or "").lower())


def _join_names(items, key="Name") -> str:
    return "; ".join(i.get(key, "") for i in (items or []) if i.get(key))


def map_cpsc_record(rec: dict) -> CanonicalRecall:
    """Map one CPSC Recalls API record (SaferProducts RestWebServices shape)
    into the canonical schema. Raises ValueError on malformed records."""
    if not isinstance(rec, dict):
        raise ValueError("record is not an object")
    recall_number = str(rec.get("RecallNumber") or "").strip()
    title = str(rec.get("Title") or "").strip()
    if not recall_number or not title:
        raise ValueError("missing RecallNumber or Title")
    products = rec.get("Products") or []
    first = products[0] if products else {}
    models: list[str] = []
    for p in products:
        model = str(p.get("Model") or "").strip()
        if model:
            models.append(model)
    upcs = [str(u.get("UPC")) for u in (rec.get("ProductUPCs") or []) if u.get("UPC")]
    return CanonicalRecall(
        source_agency="CPSC",
        source_id=recall_number,
        title=title,
        product_name=str(first.get("Name") or ""),
        brand=_join_names(rec.get("Retailers")) or "",
        manufacturer=_join_names(rec.get("Manufacturers")),
        category=str(first.get("Type") or ""),
        model_identifiers=models,
        upcs=upcs,
        publication_date=str(rec.get("RecallDate") or "")[:10],
        update_date=str(rec.get("LastPublishDate") or "")[:10],
        hazard=_join_names(rec.get("Hazards")),
        remedy=_join_names(rec.get("Remedies")),
        description=str(rec.get("Description") or ""),
        consumer_contact=str(rec.get("ConsumerContact") or ""),
        official_url=str(rec.get("URL") or ""),
        raw=rec,
    )


# Copyright © 2026 Devin B. Royal. All Rights Reserved.
