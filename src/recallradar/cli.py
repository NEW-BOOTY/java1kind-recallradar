# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""RecallRadar CLI.

Usage:
  python -m recallradar.cli ingest-file <db> <payload.json>
  python -m recallradar.cli ingest-cpsc <db> <YYYY-MM-DD> <YYYY-MM-DD>
  python -m recallradar.cli search <db> <query>
  python -m recallradar.cli health <db>
"""
from __future__ import annotations

import json
import sys

from .ingest import ingest_cpsc_live, ingest_cpsc_payload
from .store import RecallStore


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, db_path = argv[0], argv[1]
    store = RecallStore(db_path)
    if cmd == "ingest-file":
        payload = open(argv[2], "rb").read()
        rep = ingest_cpsc_payload(store, payload)
        print(json.dumps({k: v for k, v in vars(rep).items() if k != "new_recalls"}, indent=1))
        print(f"new_or_updated={len(rep.new_recalls)} total_recalls={store.count()}")
        return 0 if rep.ok or rep.inserted or rep.duplicates else 1
    if cmd == "ingest-cpsc":
        rep = ingest_cpsc_live(store, argv[2], argv[3])
        print(json.dumps({k: v for k, v in vars(rep).items() if k != "new_recalls"}, indent=1))
        print(f"new_or_updated={len(rep.new_recalls)} total_recalls={store.count()}")
        return 0 if rep.ok else 1
    if cmd == "search":
        for r in store.search(argv[2] if len(argv) > 2 else ""):
            print(f"{r['publication_date']}  {r['internal_id']}  {r['title']}  -> {r['official_url']}")
        return 0
    if cmd == "health":
        print(json.dumps(store.health("CPSC"), indent=1))
        return 0
    print(f"unknown command: {cmd}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
