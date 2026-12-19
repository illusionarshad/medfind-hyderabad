# MedFind Reference API — Local Prototype Status

## Implemented

A read-only FastAPI service exists in `api/medfind_api.py`. It supports two explicit modes: server-side API-key authentication, and an optional local-only mode requiring both `MEDFIND_LOCAL_ONLY=1` and a literal loopback peer IP. The Windows launcher binds the local server to `127.0.0.1`.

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

The expanded API test suite most recently passed in GitHub Actions with **131 passed** and one non-blocking dependency deprecation warning. Coverage includes importer, search, authentication, local loopback mode, DISB validation/enrichment, price evidence, supplier validation, persistence and transactional review services.
- Coverage includes identity resolution, exact-match ranking, duplicate preservation, SQL wildcard handling, input bounds, HTTP response contracts, zero-result handling, missing-database health, invalid requests, CORS defaults and wildcard rejection, missing/incorrect API-key rejection, fail-closed behavior when no server key is configured, and successful authenticated search.
- One non-blocking Starlette/httpx test-client deprecation warning remains.

The API requires `MEDFIND_API_KEY` for search requests. The secret belongs only in server-side environment/secret storage. Never place it in GitHub Pages JavaScript or a mobile app bundle.

## Search behavior (API v0.2)

- Each result includes a `match_basis` label distinguishing exact brand/product matches, brand/product prefixes, generic prefixes, generic substring matches and broader brand/product text matches.
- Exact brand and product text matches rank ahead of prefix and contains matches.
- Duplicate brand names remain separate records, ordered deterministically by brand name and source identifier.
- SQL LIKE wildcard characters supplied by the user are escaped and treated literally.
- Results now explicitly mark `partial_source_identity`, with strength and pack-size gaps surfaced rather than inferred. Strength is not a separate structured field in this source; pack size is not supplied.
- Linked substance, route and dosage-form names are resolved once per result rather than re-queried while building identity-gap metadata.
- These are text-search categories only; they do not prove equivalent ingredients, strength, dosage form, route, pack or clinical interchangeability.
- See [SEARCH_API_CONTRACT.md](SEARCH_API_CONTRACT.md) for the client contract and display requirements.

## Zero-cost Windows local app\n\nUse `START_MEDFIND_WINDOWS.bat` after extracting the repository ZIP. The launcher creates `.venv`, installs runtime dependencies, imports the official CDCI ZIP into the ignored `private-data/` folder and starts Uvicorn bound to `127.0.0.1:8765`. The local search UI is served at `/` only to loopback clients. The public GitHub Pages app is not connected to this database. See [ZERO_COST_LOCAL_INSTALL.md](ZERO_COST_LOCAL_INSTALL.md).\n\n## Run locally

Install dependencies:

```bash
python -m pip install -r requirements-api.txt
```

Import the official flat files into a local, ignored folder:

```bash
python tools/import_cdci.py --zip /path/to/CommonDrugCodesForIndia_FlatFilePackage.zip --output ./private-data/medfind_cdci.sqlite
```

Set a strong random secret in the server environment variable `MEDFIND_API_KEY` before starting the service. Search requests must send it as `X-API-Key`. Do not commit the secret or expose it to a browser/mobile client.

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

Send it as JSON to `POST /v1/search` with the `X-API-Key` header.

## Production gateway and abuse controls

A deployment design is documented in [PRODUCTION_GATEWAY_PLAN.md](PRODUCTION_GATEWAY_PLAN.md). It specifies the required backend-for-frontend boundary, user authentication, shared/distributed rate limiting, trusted-proxy handling, query-log minimisation, monitoring, backup and deployment gates. These controls are **design requirements, not implemented protections** in the current prototype. No in-memory limiter is being presented as production-grade.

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


## Trigram search performance experiment

A local benchmark was run against the supplied full CDCI release (94,587 brands, 72,784 products, 10,429 generics). On this runtime, the existing escaped-LIKE search had median query times of approximately 342–372 ms for representative terms. The FTS5 trigram candidate lookup plus the same source joins/ranking measured approximately 0.6–7.0 ms for those terms. Sample candidate-ID comparisons for Safedox, Safedox 200 mg, Dolo, paracetamol, imatinib mesylate, and a no-match query produced the same sets as the legacy substring search.

This is a local engineering benchmark, not a production SLA. Timing depends on CPU, cache, storage, SQLite build and database size. The FTS index increased the working database from approximately 35 MB to 84.5 MB in the local build. See [SEARCH_PERFORMANCE_BENCHMARK.md](SEARCH_PERFORMANCE_BENCHMARK.md) for details. The API still uses the legacy path for queries shorter than three characters and for older databases without the FTS table.
