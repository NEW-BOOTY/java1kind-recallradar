# RecallRadar

Created by Devin B. Royal

Copyright © 2026 Devin B. Royal. All Rights Reserved.

## Proprietary source snapshot

This repository contains proprietary JAVA1KIND™ source code created by Devin B. Royal. Publication of this source does not grant a licence to use, copy, modify, distribute, or create derivative works, except where a separate licence file in this repository expressly grants those rights.

Repository visibility at publication: **public**.

### Included source components

- `.` — source component `recallradar` (45 files)

Runtime state, credentials, private keys, environment files, dependency directories, databases, logs, backups, and generated build caches were excluded from this snapshot.

---

## Project README

# RecallRadar™

Copyright © 2026 Devin B. Royal. All Rights Reserved.

Automated product-recall intelligence for small online sellers, independent
retailers, e-commerce businesses, distributors, and manufacturers.
A JAVA1KIND™ commercial product.

**Status (2026-10-27): Phase 1 feasibility COMPLETE · Phase 2 core engine
BUILT AND TESTED (22/22 tests, live CPSC ingestion verified) · Phase 3
website BUILT (Astro, 45 static pages from real CPSC data, build verified,
not deployed).**
Phases 4–8 (subscriber platform, notifications, Stripe test mode,
production qualification, launch) are not built yet and are tracked in
`RELEASE_QUALIFICATION.md`. No live billing, no public deployment.

Website: `web/` — `npm install && npm run build` produces `web/dist/`.
Set `SITE_URL` at build time to the approved production domain; until then
canonical/sitemap URLs use a placeholder domain.

## What exists now

- **Ingestion** (`src/recallradar/ingest.py`) — CPSC Recalls API client with
  retry/backoff, format validation, malformed-record handling, audit runs.
- **Normalization** (`normalize.py`, `models.py`) — canonical recall schema;
  original publication dates preserved; content-hash versioning.
- **Store** (`store.py`) — SQLite persistence, deduplication by
  (agency, source ID), version history, source-health tracking.
- **Matching** (`matching.py`) — keyword / brand / category / model / UPC
  rules; exact model & UPC matches are `confirmed_identifier`, everything
  else is `possible` and is never presented as proof; every match explains
  itself.
- **Watchlists + alert queue** (`watchlist.py`) — tenant-isolated rules,
  plan limits (Seller 25 / Business 100), duplicate-alert suppression.
- **CLI** (`cli.py`) — ingest from file or live CPSC, search, source health.

## Run it (no Docker required)

```bash
cd recallradar
PYTHONPATH=src python3 -m unittest discover -s tests -v     # test suite
PYTHONPATH=src python3 -m recallradar.cli ingest-cpsc /tmp/rr.db 2026-10-20 2026-10-27
PYTHONPATH=src python3 -m recallradar.cli search /tmp/rr.db heater
```

Or `./scripts/start.sh` for the same demo flow. Docker is optional and not
provided in this phase; the no-Docker path above is the first-class path.

## Data sources

CPSC integrated; FDA openFDA, NHTSA, USDA FSIS researched and scoped.
See `docs/SOURCES.md`. Every record links to its official government notice.
RecallRadar is not affiliated with or endorsed by any government agency.

## Documents

- `PHASE1_FEASIBILITY.md` — source, competitor, cost, pricing assessment
- `docs/SOURCES.md` — official-source registry
- `docs/ARCHITECTURE.md` — component design (Ingestion / Intelligence /
  Notify / Commerce / Web / Operations)
- `docs/SECURITY.md` — security controls present and planned
- `docs/OPERATIONS.md` — scheduled operations design
- `RELEASE_QUALIFICATION.md` — what was actually tested, with evidence

Copyright © 2026 Devin B. Royal. All Rights Reserved.

---

Created by Devin B. Royal

Copyright © 2026 Devin B. Royal. All Rights Reserved.
