# RecallRadar — Release Qualification Report (Phases 1–3)

Copyright © 2026 Devin B. Royal. All Rights Reserved.
Date: 2026-10-27 · Scope: Phase 1 research, Phase 2 core engine, Phase 3 website.

## Phase 3 website evidence (executed 2026-10-27)

- Astro 4 static build: **45 pages built successfully** (`npm run build`,
  "Complete!") from data exported out of the Phase 2 store.
- Dataset: 31 real CPSC recalls (October 2026 retrieval). Category pages
  generated only for product types with ≥2 records (3 categories) — the
  anti-thin-page rule from the directive, applied as written.
- Verified in the built output: per-recall detail page carries the official
  cpsc.gov notice URL, CPSC source attribution, JSON-LD structured data and
  retrieved-at timestamp; sitemap.xml lists 45 URLs; robots.txt present;
  canonical URLs present. NOTE: canonical/sitemap use the placeholder
  `recallradar.example.com` until the owner approves a production domain
  (set via SITE_URL at build time).
- One failed experiment, recorded: a single wide live query
  (2026-08-01→2026-10-27) returned one malformed record and inserted 0 —
  the pipeline counted and skipped it correctly, and the site dataset was
  built from the verified October retrieval instead. Wider backfill needs
  month-by-month windows, which is an ingestion-hardening item for Phase 5.

## Test evidence (actually executed in-session)

- Unit/integration suite: **22 tests, all passing**
  (`PYTHONPATH=src python3 -m unittest discover -s tests` → `OK`).
  Coverage of spec §15 items for this phase: source ingestion (1), invalid
  source responses (2), source downtime/retry (3), duplicate detection (4),
  updated-recall handling (5), keyword matching (6), brand matching (7),
  model-number matching (8), false-positive handling (9), watchlist creation
  (10), watchlist deletion (11), tenant isolation (12), alert deduplication
  (13). Items 14–25 (email delivery, Stripe, SEO, migrations, auth, admin,
  deployment) belong to later phases and are **not** claimed.
- Live CPSC retrieval: HTTP 200, 31 records (2026-10-01→2026-10-27),
  including RecallNumbers 27042/27040/27038/27041/27039.
- Live end-to-end CLI ingestion from the real API: 5 records fetched and
  inserted (2026-10-20→2026-10-27 window); file-based ingestion of the
  31-record live sample inserted 31, and a second identical run inserted 0
  (deduplication verified against real data, not only fixtures).
- Search + source-health CLI verified against the live-ingested database.

## Defect found and fixed during qualification

Store INSERT column/value misalignment (payload landed in the version
column) — caught by the fixture test, fixed, suite re-run green. Recorded
here because qualification means reporting what the tests actually caught.

## Not qualified / not built

Accounts/auth and subscriber dashboards (Phase 4), email sending and
scheduled infrastructure (Phase 5), Stripe in any mode (Phase 6), admin
dashboard, Search Console/Bing verification (owner accounts). The public
SEO surface (sitemap, robots, canonicals, structured data, category
generator) IS built in Phase 3. No production metrics exist; none are
displayed anywhere in this deliverable.

## Release statement

Phases 1–3 are qualified for continued development. RecallRadar as a whole
is **not** production-ready and must not be represented as such until
Phases 4–7 complete and are separately qualified.

Copyright © 2026 Devin B. Royal. All Rights Reserved.
