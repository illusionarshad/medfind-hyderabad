# MedFind Reference API — Local Prototype Status

## Implemented

A read-only FastAPI service now exists in `api/medfind_api.py`.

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

## Local validation completed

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

A separate fixture-based test suite has three tests covering linked identity resolution, exact-match ranking, and input bounds. The same tests passed locally (3 passed). GitHub Actions CI has been added to run these tests on relevant pushes and pull requests.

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
- HTTPS, authentication or abuse controls, rate limits, monitoring and backup;
- explicit CORS allow-listing for the production client;
- frontend integration and end-to-end testing.

The public Pages app therefore remains a research/evidence workspace until those gates are met. No public API endpoint or live database search should be advertised yet.
