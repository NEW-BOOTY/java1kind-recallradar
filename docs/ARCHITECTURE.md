# RecallRadar — Architecture

Copyright © 2026 Devin B. Royal. All Rights Reserved.

## Components (spec §17)

| Component | Responsibility | Status |
|---|---|---|
| RecallRadar Ingestion | Official-source acquisition + normalization | **Built (Phase 2)** — CPSC; FDA/NHTSA/FSIS adapters pending |
| RecallRadar Intelligence | Matching + classification | **Built (Phase 2)** |
| RecallRadar Notify | Alert generation + email delivery | Alert queue built (Phase 2); email delivery Phase 5 |
| RecallRadar Commerce | Stripe subscriptions + entitlements | Not built — Phase 6, test mode first |
| RecallRadar Web | Public site + customer portal | Not built — Phase 3/4 (Astro + Cloudflare Pages/D1 per directive) |
| RecallRadar Operations | Scheduling, monitoring, admin | Audit + source-health built (Phase 2); Cron Triggers Phase 5/7 |

## Data flow

Official API → fetcher (retry/backoff) → validate → per-source mapper →
canonical record → SQLite store (dedup by agency+source ID; content-hash
versioning) → matching engine vs active watch rules → alert queue
(unique per user/recall/rule) → (Phase 5) email provider.

## Key invariants

1. No record is public without an official source URL.
2. A `possible` match is never worded as proof of a specific product recall;
   only exact model/UPC matches are `confirmed_identifier`.
3. Re-ingestion never duplicates a record or an alert, and never silently
   overwrites: changes create versions.
4. Stale data is labeled with its retrieval timestamp, never presented as
   current.
5. Tenant isolation is enforced in the store layer, not just the UI.

## Stack note

The Phase 2 engine is dependency-free Python 3 (stdlib only) so it runs and
tests anywhere with zero install. The directive's production target
(Astro/TypeScript/Cloudflare) applies to the Web component in Phase 3; the
engine's interfaces (canonical schema, matching contract) are the versioned
boundary the web layer will consume, including a future D1-backed store
adapter behind the same `RecallStore` interface.

Copyright © 2026 Devin B. Royal. All Rights Reserved.
