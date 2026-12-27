# RecallRadar — Official Source Registry

Copyright © 2026 Devin B. Royal. All Rights Reserved.

Researched 2026-10-27. Every public recall record in RecallRadar must carry a
link to its authoritative source notice. No source is integrated until its
technical availability, terms, and data structure are confirmed here.

## 1. CPSC — U.S. Consumer Product Safety Commission — INTEGRATED (Phase 2)

| Field | Value |
|---|---|
| Official publisher | U.S. Consumer Product Safety Commission (cpsc.gov / saferproducts.gov) |
| Endpoint | `https://www.saferproducts.gov/RestWebServices/Recall?format=json` |
| Docs | CPSC Recalls API information page (cpsc.gov) + "CPSC Recalls Retrieval Web Services Programmer's Guide" (PDF, 2015-03-25); SaferProducts.gov FAQ, Developers section |
| Authentication | None for the Recalls REST service. (The separate SaferProducts incident-database OData API requires a free application key used as Basic-Auth username.) |
| Parameters | RecallNumber, RecallDateStart/End, LastPublishDateStart/End, RecallTitle, ProductName, ProductModel, ProductType, Hazard, Manufacturer, Remedy, Retailer, UPC |
| Returned fields | RecallID, RecallNumber, RecallDate, LastPublishDate, Title, Description, URL (official notice), ConsumerContact, Products[] (Name, Model, Type, CategoryID, NumberOfUnits), Manufacturers[], Hazards[], Remedies[], Retailers[], ProductUPCs[], Images[], Injuries[] |
| Formats | JSON and XML |
| Coverage | CPSC recalls from 1973 forward (per CPSC) |
| Rate limits | No published numeric rate limit found in the API docs as of 2026-10-27 — VERIFY before scaled/scheduled use. RecallRadar defaults to one daily retrieval window with retry/backoff and caching, which stays far below any reasonable fair-use level. |
| Permitted reuse | CPSC explicitly makes the data available "for use by businesses and software and application developers" and encourages developers to build applications on it (CPSC news release, 2010). U.S. federal government work is not copyright-protected (17 U.S.C. §105); firm-authored press-release text should be summarized/attributed rather than republished wholesale. RecallRadar stores source data for matching and displays source-attributed summaries with the official link. |
| Attribution | "Source: U.S. Consumer Product Safety Commission" + official notice URL on every record |
| Update frequency | New recalls published on CPSC business days; daily ingestion is sufficient |
| Identifiers | RecallNumber (primary), RecallID, UPC (when provided), model (when provided) |
| Last successful retrieval | 2026-10-27 — HTTP 200, 31 records for 2026-10-01→2026-10-27 window; live Python ingestion verified (5 records, 2026-10-20→2026-10-27 window) |
| Health status | HEALTHY at last check (see ingestion audit in the store) |

## 2. FDA — openFDA Enforcement — FEASIBLE, NOT YET INTEGRATED

| Field | Value |
|---|---|
| Official publisher | U.S. Food and Drug Administration (open.fda.gov) |
| Endpoints | `https://api.fda.gov/food/enforcement.json`, `/drug/enforcement.json`, `/device/enforcement.json` |
| Docs | open.fda.gov API documentation (endpoint "how to use" pages) |
| Authentication | No key required to try/use; free API key recommended for regular use |
| Rate limits | Without key: 240 requests/min per IP, 1,000 requests/day per IP. With key: 240 requests/min, 120,000 requests/day (per openFDA authentication docs) |
| Notes / gotchas | Zero matches returns HTTP 404 (`NOT_FOUND`) — clients must map that to an empty result, not an outage. `limit` max 1,000/call, use `skip` paging. Enforcement data is the weekly Enforcement Report classification; company announcements may precede formal classification. Records carry `recall_number`, `recalling_firm`, `product_description`, `reason_for_recall`, `classification` (Class I/II/III), `report_date`, `recall_initiation_date`, `code_info`. |
| Reuse | openFDA data is published for public use with attribution to FDA; see open.fda.gov terms. |
| Fit | Food/drug/device recalls are adjacent to the initial seller audience; integrate in a later phase after CPSC, mapped to the same canonical schema. |

## 3. NHTSA — Vehicle Recalls — FEASIBLE, DEFERRED

| Field | Value |
|---|---|
| Official publisher | National Highway Traffic Safety Administration (nhtsa.gov) |
| Endpoints | `https://api.nhtsa.gov/recalls/recallsByVehicle?make=&model=&modelYear=`; campaign lookup via safety-issues endpoints |
| Authentication | Keyless for the public recalls endpoints |
| Notes | Vehicle-specific domain (makes/models/model years, campaign numbers). A make/model/year result means a campaign *may* apply; VIN-specific status is the definitive check. Relevant to auto-parts sellers only — defer until a vehicle-parts category is justified by demand. |

## 4. USDA FSIS — Meat/Poultry Recalls — FEASIBLE, DEFERRED

| Field | Value |
|---|---|
| Official publisher | USDA Food Safety and Inspection Service (fsis.usda.gov) |
| Access | FSIS Recall API (launched for third-party developers; recall + public-health-alert data), plus RSS feed and recall pages at fsis.usda.gov/recalls |
| Notes | Establishment numbers (EST.), Class I/II/III, product lists/UPCs in linked PDFs. Food-retail audience is narrower than the CPSC seller audience — defer; document endpoint details fully before integration. |

## Source policy

- Start with CPSC only (done). Add a source only after this registry is
  completed for it.
- If a source is unavailable, keep serving the last successful retrieval with
  its retrieval timestamp and a freshness indicator — never present stale data
  as current.
- Never fabricate a recall, a government statement, or a source field.

Copyright © 2026 Devin B. Royal. All Rights Reserved.
