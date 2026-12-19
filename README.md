# MedFind Hyderabad

A mobile-friendly medicine brand intelligence workspace for checking exact product identity and keeping price and Hyderabad supplier evidence separate.

**Live research workspace:** https://illusionarshad.github.io/medfind-hyderabad/

## Current status

- The public GitHub Pages app remains a research/evidence notebook. A separate local-only search app is now included for zero-cost use on one Windows computer; it reads the private local database and is not exposed publicly.
- The official NRCeS/C-DAC CDCI Flat Files package has been inspected. A reproducible SQLite importer is in `tools/import_cdci.py`.
- A read-only FastAPI reference-search service is in `api/medfind_api.py`. It supports a server-key mode for a future trusted gateway and a loopback-only mode for the zero-cost local Windows app. It is not deployed publicly.
- Search API v0.2 labels the reason for each text match, prioritises exact brand/product matches, preserves duplicate source records, and uses an optional FTS5 trigram index for fast substring candidate lookup.
- Typed price-evidence validation models now distinguish printed pack MRP, NPPA price references and retailer listing prices; they enforce separate required fields and pack-identity rules. They are validation building blocks only, not a persistence layer or live price service.
- Supplier evidence models keep public listings, legal identity, Telangana ODLS licence status, manufacturer authorisation, product-specific availability and adverse regulatory intelligence separate. A private SQLite schema prototype, deterministic review queue and transactional supplier-intake/evidence/review services now exist. Review status transitions require reviewer attribution, timestamp and reason; supplier profile updates use optimistic concurrency; profile/evidence/audit writes are atomic and evidence is append-only. No supplier database has been populated, no private reviewer interface or public supplier API has been deployed, and Hyderabad supplier contacts remain research leads only; no licence or authorisation has been independently verified.
- See [Hyderabad supplier evidence register](docs/HYDERABAD_SUPPLIER_EVIDENCE_REGISTER.md) for dated public-source leads, the official ODLS licence-check workflow and adverse regulatory intelligence.
- The API test suite most recently completed with 131 passing tests and 1 dependency deprecation warning, including importer validation, search-index behaviour, server-side API-key authentication, DISB client validation, CDCI-to-DISB enrichment safeguards, price-evidence validation, supplier-verification gates, private supplier persistence, review-queue generation and transactional review/evidence services.
- The official DISB v1.26 service was started locally and its substance, generic and medicine lookup endpoints were smoke-tested. Actual CDCI-to-DISB medicine/generic identifier cross-checks were completed for a sample record, including a multi-ingredient generic. A server-side enrichment route is implemented and tested with mocked DISB responses; the private API is not hosted or exposed publicly.
- No source ZIP, extracted source database, DISB JAR or DISB indexes are stored in this public repository.

## Architecture

1. **Reference identity:** CDCI flat files (brand, product, generic, substance, form, route and supplier masters).
2. **Optional reference service:** DISB v1.26, evaluated locally as a possible additional lookup source.
3. **Separate evidence layers:** pack MRP, NPPA price evidence, retailer listings, Hyderabad supplier contacts, stock confirmation and distributor authorisation are not inferred from CDCI/DISB.
4. **Public client:** GitHub Pages static app; a hosted API is a later decision after deployment, privacy, security and licensing review.

## Zero-cost local Windows app\n\nDownload and extract the repository ZIP, keep the official CDCI Flat Files ZIP in Downloads, then double-click `START_MEDFIND_WINDOWS.bat`. The launcher creates the local Python environment, imports the private database once and opens the local search interface. The app binds only to `127.0.0.1`; it is not a multi-user/network service. See [Zero-cost local install](docs/ZERO_COST_LOCAL_INSTALL.md).\n\n## Local API setup

Use Python 3.10+.

Install runtime dependencies:

```bash
python -m pip install -r requirements-api.txt
```

Import the official CDCI package to a private local folder (the ZIP is not included in this repository):

```bash
python tools/import_cdci.py --zip /path/to/CommonDrugCodesForIndia_FlatFilePackage.zip --output ./private-data/medfind_cdci.sqlite
```

Start the API:

```bash
MEDFIND_DB_PATH=./private-data/medfind_cdci.sqlite uvicorn api.medfind_api:app --host 127.0.0.1 --port 8000
```

On Windows PowerShell, set `$env:MEDFIND_DB_PATH=...` and a strong random `$env:MEDFIND_API_KEY=...` before starting Uvicorn. The key is required for search requests; never put it in public frontend code.

API routes:
- `GET /v1/health`
- `POST /v1/search` with JSON body such as `{"query":"Safedox 200 mg","limit":10}` and the `X-API-Key` header
- `POST /v1/search/enriched` with the same query body; returns a limited CDCI result set enriched through DISB medicine and generic lookups. The default limit is 5 and maximum is 10. Configure `MEDFIND_DISB_BASE_URL` only on the private API host to enable the upstream lookups.
- `GET /v1/disb/medicine/{sctid}`, `GET /v1/disb/generic/{sctid}` and `GET /v1/disb/substance/{sctid}` for authenticated direct reference lookups

See [Price and exact-pack evidence model](docs/PRICE_PACK_EVIDENCE_MODEL.md) for the required separation of printed pack MRP, NPPA price evidence and retailer listings. This is a design specification only; no price evidence API or live price feed is implemented.

See [Search API contract](docs/SEARCH_API_CONTRACT.md) for request/response fields, match-basis meanings, error behavior and safe frontend display rules.

The service is read-only and returns source identity/provenance fields. It does not return price, live stock, clinical recommendations, or proof of authorised distributorship.

## Data and safety limitations

- CDCI brand licence status is reproduced as supplied; the inspected release reports `UNKNOWN` for all BrandMaster records.
- Brand names are not unique; results must be disambiguated using source identifiers, composition, source wording for strength/form and separately verified exact-pack evidence. CDCI/DISB do not supply pack-size or MRP evidence.
- Ninety-six brand-to-generic references were unmatched in the inspected release. These remain unresolved; they are not repaired through fuzzy matching.
- Supplier Master is not proof of Hyderabad location, current contact details, stock or authorised distributorship.
- Missing source fields remain missing. No medicine identity or clinical detail is invented.
- Verify the physical pack and consult an appropriately qualified pharmacist for clinical questions. Alternatives are informational matches only, never substitution recommendations.
- Do not enter patient identifiers, prescriptions or other protected health information.

## Licensing

Review the source package's included `License.txt` before redistributing any source-derived data. The package includes separate conditions for SNOMED CT content and brand/trade names. This repository currently contains importer/API code and documentation only, not the source dataset.

See `docs/` for package inspection, data-quality, import and DISB validation reports. The [production gateway plan](docs/PRODUCTION_GATEWAY_PLAN.md) records the security and deployment gates that must be completed before hosting the API.


The importer also validates source row widths: short rows are padded, but unexpected non-empty extra columns fail the import rather than being silently discarded. If the local SQLite build lacks FTS5 trigram support, the importer records that condition and leaves the API on its legacy search path.
