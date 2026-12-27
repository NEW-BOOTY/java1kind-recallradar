# RecallRadar — Operations Manual (Core Engine)

Copyright © 2026 Devin B. Royal. All Rights Reserved.

## Daily (target design; scheduler wiring is Phase 5)

1. Retrieve the CPSC window since the last successful ingestion.
2. Validate + normalize; malformed records are counted in the audit run.
3. Match new/updated recalls against active watchlists.
4. Queue alerts (duplicates suppressed by the store's UNIQUE key).
5. Check source health: `python -m recallradar.cli health <db>`.

## Manual runs today

```bash
PYTHONPATH=src python3 -m recallradar.cli ingest-cpsc recallradar.db 2026-10-20 2026-10-27
PYTHONPATH=src python3 -m recallradar.cli ingest-file recallradar.db payload.json   # offline import
PYTHONPATH=src python3 -m recallradar.cli search recallradar.db "space heater"
```

## Failure handling

- Fetch failures retry 3× with exponential backoff, then the run is recorded
  as failed and `source_health.consecutive_failures` increments.
- A failed source never erases stored data; the last successful retrieval
  remains available with its `retrieved_at` timestamp.
- Weekly: review failed runs and broken official links. Monthly: digests,
  entitlement reconciliation, cost review (Phases 5–6).

## Production scheduling

Per the directive, recurring execution must live in deployed infrastructure
(Cloudflare Cron Triggers), not in Muse's session. That wiring is Phase 5
work and does not exist yet — this manual does not claim otherwise.

Copyright © 2026 Devin B. Royal. All Rights Reserved.
