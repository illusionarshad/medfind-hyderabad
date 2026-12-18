# MedFind Hyderabad — Search API contract

**Contract version:** 0.2  
**Implementation:** `api/medfind_api.py`  
**Status:** Local prototype; not publicly hosted

This document defines the current read-only medicine-reference search response for the future mobile client. It does not authorize public deployment or redistribution of the source dataset.

## Authentication

`POST /v1/search` requires the `X-API-Key` request header. The service reads the expected value from the server-side `MEDFIND_API_KEY` environment variable and compares it using a constant-time comparison. If the server key is unset, search fails closed with HTTP 503; if the header is missing or incorrect, the response is HTTP 401. Never embed this key in GitHub Pages JavaScript, a mobile app bundle, or any other public client. A future public frontend must call a trusted server-side gateway that keeps the key private and applies user/session controls.

`GET /v1/health` remains a non-sensitive database-readiness check and does not require the key.

## Endpoint

`POST /v1/search`

Request JSON:

```json
{
  "query": "Safedox 200 mg",
  "limit": 10
}
```

- `query`: required string, 2–100 characters after trimming.
- `limit`: optional integer, defaults to 20; allowed range 1–50.
- Search text is matched against CDCI brand name, product name and generic name.
- SQL LIKE metacharacters `%` and `_` are escaped and treated as literal characters.

## Response envelope

```json
{
  "query": "Safedox 200 mg",
  "count": 1,
  "source": "NRCeS CDCI Flat Files (December 2026)",
  "results": [],
  "disclaimer": "Reference search only. Not clinical advice, a price quote, stock confirmation, or distributor authorisation."
}
```

Each result contains:

| Field | Meaning |
|---|---|
| `source` | Dataset/release label configured by the service |
| `match_basis` | Text match category described below |
| `source_identity_status`, `identity_gaps` | Explicit source limitations for exact product/pack identification |
| `strength` | Null with status `not_separately_structured_in_source`; strength is not parsed from generic wording |
| `pack_size` | Null with status `not_supplied_in_source`; pack size must be checked separately |
| `brand_id`, `brand_name` | CDCI brand identifier and source name |
| `product_id`, `product_name` | Linked CDCI product identifier and source name |
| `generic_id`, `generic_name` | Linked generic identifier and source wording |
| `composition_source_ids` | Source substance identifiers, preserving source order |
| `composition_source_names` | Resolved substance names; missing links remain absent |
| `route_source_ids`, `route_names` | Source route identifiers and resolved names |
| `dose_form_source_ids`, `dose_forms` | Source dosage-form identifiers and resolved names |
| `source_supplier_id`, `source_supplier_name` | CDCI supplier master link; not a local distributor claim |
| `license_number`, `license_status` | Source-provided values; not independently verified |
| `brand_source_updated`, `generic_source_updated` | Source update dates |
| `limitations` | Safety and interpretation caveats for the result |

### Match-basis values

- `exact_brand_name`
- `exact_product_name`
- `brand_name_prefix`
- `product_name_prefix`
- `generic_name_prefix`
- `generic_name_contains`
- `brand_or_product_name_contains`

Match basis explains why text was returned. It does **not** establish equivalence, clinical interchangeability, same strength, same dosage form or same pack.

## Ranking

The service ranks exact brand and exact product text matches first, then brand/product prefixes, then generic prefixes, then broader text matches. Ties are ordered by brand name and source identifier. Duplicate brand names remain separate records.

The service does not currently accept structured strength, dosage-form or pack-size filters. Strength is not exposed as a separate structured source field and pack size is not supplied in this reference source. The API returns explicit identity gaps; the generic name is returned as source wording and must not be parsed into authoritative strength/form fields by guessing. Every result is marked `partial_source_identity` until pack-level evidence is available.

## Error behavior

| HTTP status | Meaning |
|---|---|
| `200` | Search completed; `count: 0` means no text matches in this reference source, not proof that a medicine does not exist |
| `422` | Invalid query or limit |
| `503` | Private reference database is unavailable/not installed, or server-side API authentication is not configured |

The client must distinguish a valid zero-result response from a failed/unavailable request. It must never convert a timeout, network error or 503 into “medicine not found”.

## Required client behavior

1. Label the dataset and release on every result list.
2. Show the match basis in plain language (for example, “Brand name starts with your search” or “Generic-name text match”).
3. Present brand, product and generic source names separately.
4. Keep ingredient identifiers/names, route and dosage form linked to their source records.
5. Keep every duplicate brand record separate; disambiguate using source identity, composition, strength/form wording and pack evidence when available.
6. Never infer pack size, current MRP, retailer price, Hyderabad availability or authorised distributor status from this API.
7. Display `UNKNOWN` licence status as unknown; do not turn it into approved/valid.
8. If any required identity field is missing, show “Not supplied in source” rather than completing it through inference.
9. Do not show alternatives as recommendations. Any future candidate list requires exact ingredient, strength, dosage form and relevant route checks plus pharmacist confirmation.
10. Do not collect patient identifiers, prescriptions or other PHI.

## Price evidence boundary

Typed validation models are defined in `api/evidence_models.py` for printed pack MRP, NPPA price evidence and retailer listings. They deliberately use different required fields and price-basis values; printed pack MRP requires exact pack identity and direct pack evidence. These models are validation building blocks only: they do not persist evidence, verify source authenticity, expose price endpoints, or provide a live price feed.

See [Price and exact-pack evidence model](PRICE_PACK_EVIDENCE_MODEL.md) for the full provenance, matching, conflict, privacy and release-gate rules. Do not interpret the presence of these models as operational price functionality.

## Deployment gate

Before the client calls a hosted API, the project must complete source-license/attribution review, select an approved private-data hosting model, configure HTTPS, a server-side gateway for public clients, rate limits, monitoring, backups and a strict CORS allow-list. Keep `MEDFIND_API_KEY` in the hosting provider’s secret manager, never in frontend code. The source-derived SQLite database must remain outside the public GitHub repository.

Until those gates are complete, the public GitHub Pages app remains a research/evidence notebook and must not imply that live CDCI search is available.


## Search implementation note

When the imported database contains the `brand_search` FTS5 trigram table, queries of at least three characters use it for candidate selection. Two-character searches and older databases without that table use escaped SQL LIKE matching. The FTS index only accelerates name matching; the response fields and source limitations remain unchanged.


## CDCI-to-DISB enrichment

**Endpoint:** `POST /v1/search/enriched`

Request shape matches `POST /v1/search`, but `limit` defaults to 5 and is capped at 10 because each CDCI result can trigger a DISB medicine lookup and a second generic lookup. The endpoint requires the same server-side `X-API-Key`.

For each CDCI match, the adapter:
1. Uses the CDCI brand identifier as the candidate DISB medicine identifier only when it is numeric.
2. Calls the DISB medicine endpoint and checks that returned `medicineSctid` exactly matches the requested CDCI brand identifier.
3. Only after that exact medicine-ID check, follows the medicine record's own `generic.sctid` to the DISB generic endpoint.
4. Reports whether that DISB generic identifier equals the CDCI `generic_id`.
5. Preserves all original CDCI fields and raw DISB medicine/generic fields. It does not overwrite one source with another.

The response adds `disb_source` and a `disb_enrichment` object to each CDCI result. The enrichment status can indicate a found medicine record, no medicine record, an unconfigured/unavailable DISB service, or a non-usable CDCI brand identifier. Each medicine record separately reports medicine identifier match, generic identifier cross-reference result, generic lookup status, and raw DISB records.

An exact identifier cross-reference is not proof of clinical equivalence, pack identity, authorisation, current marketing status, price or stock. If identifiers do not match or are missing, the adapter does not follow the generic link. DISB failure does not erase or invalidate the underlying CDCI search result.
