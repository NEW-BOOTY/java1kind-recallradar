# RecallRadar™ — Phase 1 Feasibility Report

Copyright © 2026 Devin B. Royal. All Rights Reserved.
Date: 2026-10-27 · Owner: Devin B. Royal · Ecosystem: JAVA1KIND™

## Verdict: FEASIBLE — proceed. Phase 2 core engine is built and tested.

## 1. Data feasibility (the gating question)

**CPSC is a confirmed, live, integration-ready source.**
- Public Recalls REST API at saferproducts.gov, JSON, no authentication,
  data from 1973 forward, and CPSC expressly invites businesses and
  developers to build on it.
- Live verification in this session (2026-10-27): HTTP 200 retrieval of 31
  real recall records for October 2026; the built Python client then ingested
  live records end-to-end (see Release Qualification).
- Fields cover everything the canonical schema needs: title, product,
  manufacturer, category/type, model, UPC (when provided), hazard, remedy,
  dates, and the official notice URL.

**FDA openFDA** is also technically ready (documented limits, no-key trial),
but its enforcement-report cadence and food/drug/device scope make it a
second-phase source. **NHTSA** and **USDA FSIS** both expose official recall
data/APIs and are deferred as narrower verticals. Full per-source detail:
`docs/SOURCES.md`.

Residual risks on data:
- No published numeric CPSC rate limit was found — mitigated by daily-batch
  ingestion, local persistence, retry with backoff, and a VERIFY flag before
  any scaled scheduling.
- Model/UPC population in CPSC records is inconsistent (often empty), so
  confirmed-identifier matching will fire less often than keyword/brand
  matching. The product must keep the confirmed-vs-possible distinction
  prominent, exactly as specified.

## 2. Competitor positioning (honest read)

- Recalls.gov / agency sites: free, authoritative, but per-agency, no
  personalized watchlists, no seller-oriented alerting.
- Marketplace compliance tools bundled into large seller suites cover recall
  checks as one feature among many; a focused, low-price ($9/$19) monitor
  with plain-English explanations is a defensible niche, not a moat.
- Differentiation that is real: watchlist matching with explanations,
  confirmed-vs-possible labeling, alert history, monthly digest, and
  source-attributed public SEO pages that compound organic acquisition.
- Differentiation that is NOT real: the data itself (public), or any claim of
  faster-than-CPSC information. Marketing must not claim either.

## 3. Infrastructure cost expectation

- Cloudflare Pages + Workers + D1 free tiers plausibly cover launch scale
  (daily batch ingestion is tiny; the dataset grows by hundreds of records a
  month, not millions). Email is the first real variable cost and depends on
  the provider Devin authorizes in Phase 5.
- These are expectations, not quotes: no paid tier has been purchased and
  $0 has been spent.

## 4. Pricing hypothesis (unchanged from the directive, unvalidated)

Free / Seller $9/mo (25 rules) / Business $19/mo (100 rules) / Enterprise
custom. No customer has validated these prices; they remain hypotheses until
Phase 6 test-mode checkout + real demand signals exist. Live billing stays
owner-gated.

## 5. What Phase 1 did NOT do

No public deployment, no Stripe products (not even test mode yet — Phase 6),
no email provider, no external communication, no expenditure.

Copyright © 2026 Devin B. Royal. All Rights Reserved.
