# MedFind Reference API — Local Prototype Status

## Implemented

A read-only FastAPI service exists in `api/medfind_api.py`.

Routes:
- `GET /v1/health` — confirms the private SQLite reference database is readable.
- `POST /v1/search` — accepts a brand, product or generic-name query and returns linked CDCI identity records.

Search output preserves source IDs and includes:
- brand and product name;
- generic name (the source's full composition/strength wording);
- source substance IDs and resolved substance names;
- source dose-form and route IDs with resolved names;
- national source supplier name/ID, explicitly not described as a local distributor;
- source licence status and source update dates;
- explicit caveats that there is no current price, local stock or distributor-authorisation proof.

The API is read-only and does not accept or store patient information. It does not expose clinical indications, contraindications or interaction fields as advice.

Browser-origin controls are implemented using an explicit CORS allow-list. Browser access is disabled when `MEDFIND_CORS_ORIGINS` is unset; configure only comma-separated exact origins when the production client is approved. Wildcard origins are rejected, credentials are disabled, and only GET/POST methods plus Content-Type/X-API-Key headers are allowed. CORS is not authentication and does not stop direct non-browser API clients.

Search now requires the `X-API-Key` header and a server-side `MEDFIND_API_KEY` environment secret. An unset server key fails closed with 503; missing or incorrect request keys receive 401. The comparison uses `secrets.compare_digest`. The key must never be shipped in GitHub Pages JavaScript or another public client; a future public app needs a trusted backend gateway that keeps this key private. The health endpoint remains unauthenticated and reveals only database readiness.

## Local data validation

The importer was run against the uploaded official CDCI ZIP in a local working environment and created a SQLite database outside the repository.

Imported row counts:
- Substance: 3,298
- Generic: 10,429
- Brand: 94,587
- Product: 72,784
- Supplier: 8,243
- Drug form: 427
- Route: 161

Relationship checks:
- Brand → Generic unmatched: 96
- Brand → Product unmatched: 0
- Brand → Supplier unmatched: 0

The API search logic was exercised against that imported database with sample searches including `Safedox`, `Safedox 200 mg`, `Imatinib mesylate`, and `Dolo`. Returned records included linked generic wording, ingredient names, dose forms, and the source's `UNKNOWN` licence status. These were technical reference lookups, not clinical validation.

## Automated tests

The expanded API test suite passed in GitHub Actions on commit `f6591cba19a889fbf95a8b0af3ceaee0dea43473`:
- **13 passed**
- Coverage includes linked identity resolution, exact-match ranking, explicit match-basis labels, duplicate brand-name preservation, literal SQL wildcard handling, input bounds, HTTP response contract, zero-result response, missing-database health response, invalid HTTP request handling, default-disabled CORS and explicit-origin parsing/rejection of wildcards.
- One dependency deprecation warning was reported by Starlette about using `httpx` with its test client. It did not fail the suite and should be reviewed during dependency maintenance.
- Coverage includes linked identity resolution, exact-match ranking, explicit match-basis labels, duplicate brand-name preservation, literal SQL wildcard handling, input bounds, HTTP response contract, zero-result response, missing-database health response and invalid HTTP request handling.
- One dependency deprecation warning was reported by Starlette about using `httpx` with its test client. It did not fail the suite and should be reviewed during dependency maintenance.

## Search behavior (API v0.2)

- Each result includes a `match_basis` label distinguishing exact brand/product matches, brand/product prefixes, generic prefixes, generic substring matches and broader brand/product text matches.
- Exact brand and product text matches rank ahead of prefix and contains matches.
- Duplicate brand names remain separate records, ordered deterministically by brand name and source identifier.
- SQL LIKE wildcard characters supplied by the user are escaped and treated literally.
- These are text-search categories only; they do not prove equivalent ingredients, strength, dosage form, route, pack or clinical interchangeability.
- See [SEARCH_API_CONTRACT.md](SEARCH_API_CONTRACT.md) for the client contract and display requirements.

## Run locally

Install dependencies:

```bash
python -m pip install -r requirements-api.txt
```

Import the official flat files into a local, ignored folder:

```bash
python tools/import_cdci.py --zip /path/to/CommonDrugCodesForIndia_FlatFilePackage.zip --output ./private-data/medfind_cdci.sqlite
```

Start the service:

```bash
MEDFIND_DB_PATH=./private-data/medfind_cdci.sqlite uvicorn api.medfind_api:app --host 127.0.0.1 --port 8000
```

Windows PowerShell:

```powershell
$env:MEDFIND_DB_PATH = ".\\private-data\\medfind_cdci.sqlite"
python -m uvicorn api.medfind_api:app --host 127.0.0.1 --port 8000
```

Example request body:

```json
{"query":"Safedox 200 mg","limit":10}
```

Send it as JSON to `POST /v1/search`.

## Not yet deployed

This API is not connected to the public GitHub Pages app and is not hosted on the internet. That is deliberate. Before public deployment, the project still needs:
- a hosting decision and cost approval;
- secure handling and installation of the private source-derived SQLite database;
- a review of the applicable SNOMED CT Affiliate License conditions and attribution;
- rate limiting, monitoring, backup and a production gateway that protects the server-side API key;
- production CORS origin selection and browser integration testing (the configurable allow-list middleware is implemented);
- frontend integration and end-to-end testing;
- a production security review.

The public Pages app therefore remains a research/evidence workspace until those gates are met. No public API endpoint or live database search should be advertised yet.
