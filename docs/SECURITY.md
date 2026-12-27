# RecallRadar — Security Notes

Copyright © 2026 Devin B. Royal. All Rights Reserved.

## Implemented in Phase 2

- Tenant isolation in `WatchlistStore`: all rule/alert queries are scoped by
  `user_id`; cross-tenant delete is impossible (tested).
- Input handling: rule types are whitelisted; plan limits enforced
  server-side; malformed source records are rejected, never stored.
- No secrets in the repository; the CPSC endpoint needs no credentials.
- Alert deduplication prevents duplicate-notification billing/fulfillment
  style errors at the queue layer (UNIQUE constraint).
- Ingestion audit log + source health table for operational visibility.

## Required before any production launch (Phases 4–7, not yet built)

- Authenticated accounts with secure session handling and account recovery.
- Stripe webhook signature verification + idempotent event processing;
  entitlement granted only from verified server-side subscription state,
  never from a checkout success URL.
- Rate limiting on public search and auth endpoints.
- Dependency scanning and security testing in CI.
- Data-retention and account-deletion workflows.
- Secrets via platform secret management only.

This document lists controls honestly by state: implemented vs planned.
Nothing here certifies the future web/billing layers, which do not exist yet.

Copyright © 2026 Devin B. Royal. All Rights Reserved.
