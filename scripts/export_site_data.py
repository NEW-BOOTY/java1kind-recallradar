# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""Export the recall store to the website's static data files.

Category pages are generated only for product types with at least
MIN_CATEGORY_RECORDS records in the dataset (spec section 8: do not create
thin pages just for coverage).
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from recallradar.store import RecallStore  # noqa: E402

MIN_CATEGORY_RECORDS = 2


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (value or "").lower()).strip("-")
    return slug or "uncategorized"


def export(db_path: str, out_dir: str) -> dict:
    store = RecallStore(db_path)
    rows = store.search("", limit=100000)
    recalls = []
    for r in rows:
        recalls.append({
            "id": r["internal_id"].split(":", 1)[1],
            "internal_id": r["internal_id"],
            "source_agency": r["source_agency"],
            "title": r["title"],
            "product_name": r["product_name"],
            "manufacturer": r["manufacturer"],
            "category": r["category"],
            "category_slug": slugify(r["category"]),
            "models": r["model_identifiers"],
            "upcs": r["upcs"],
            "publication_date": r["publication_date"],
            "update_date": r["update_date"],
            "hazard": r["hazard"],
            "remedy": r["remedy"],
            "description": r["description"],
            "official_url": r["official_url"],
            "retrieved_at": r["retrieved_at"],
        })
    recalls.sort(key=lambda x: x["publication_date"], reverse=True)
    counts = Counter(r["category"] for r in recalls if r["category"])
    grouped: dict[str, list] = defaultdict(list)
    for r in recalls:
        if counts.get(r["category"], 0) >= MIN_CATEGORY_RECORDS:
            grouped[r["category"]].append(r["id"])
    categories = [
        {"name": name, "slug": slugify(name), "count": len(ids), "recall_ids": ids}
        for name, ids in sorted(grouped.items())
    ]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "recalls.json").write_text(json.dumps(recalls, indent=1), encoding="utf-8")
    (out / "categories.json").write_text(json.dumps(categories, indent=1), encoding="utf-8")
    return {"recalls": len(recalls), "categories": len(categories)}


if __name__ == "__main__":
    print(export(sys.argv[1], sys.argv[2]))
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
