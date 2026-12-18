# DISB v1.26 — API Contract and Local Smoke Test

## Inspection environment

The supplied archive was extracted to a temporary isolated working directory and started locally. The server started successfully on port 9090 under OpenJDK 21.0.12 (the package README specifies Java 17). The service was stopped after testing. It was not exposed to the public internet.

The JAR manifest identifies:
- Spring Boot application
- Implementation version 3.1.1
- Build JDK 17
- Main class `in.cdac.medinfo.dis.DISStartupApplication`

The OpenAPI document was available at `GET /v3/api-docs`. It identifies the API as “Drug Information Service Bundle”, version 1.3, and documents these read endpoints:

| Method | Path | Path parameter |
|---|---|---|
| GET | `/dis/substance/{sctId}` | substance identifier |
| GET | `/dis/generic/{sctId}` | generic identifier |
| GET | `/dis/medicine/{sctId}` | medicine/product identifier |

The Swagger UI route `/swagger-ui.html` responds with a redirect. The root route `/` returns 404; this is not a service health endpoint.

## Local smoke-test results

The following IDs were taken from the supplied CDCI Flat Files package and successfully queried against the DISB indexes extracted from the supplied DISB archive:

| Resource | Test identifier | HTTP result | Response |
|---|---|---:|---|
| Generic | `325533008` | 200 | Generic detail with composition, dose form, route, last-updated date |
| Medicine | `1855811000189105` | 200 | Medicine name, brand, manufacturer, generic link, licence status |
| Substance | `129558005` | 200 | Substance information, toxicity text, chemical representation and descriptions |

Example observations from the actual responses:
- Generic `325533008` resolves to estradiol valerate 2 mg oral tablet; the composition response reports substance identifier `96350008`, unit `milligram/Tablet`, strength `2/1`.
- Medicine `1855811000189105` resolves to “Esval-Sure 2 mg oral tablet”, manufacturer “Fertilesure Pharma”, generic identifier `325533008`, and licence status `UNKNOWN`.
- Substance `129558005` returns Imatinib mesylate reference content. Its source update date is 2002-01-31, demonstrating that individual content can have an old update date.

These are technical smoke tests only. They do not validate clinical accuracy, current market status, pack price, local availability, or manufacturer authorisation.

## Response model highlights

The OpenAPI schemas include:
- Generic: composition (substance identifier/name, unit and strength), dose form, route, indications, contraindications, interactions, classification, source, last-updated date and active flag.
- Medicine: medicine name and identifier, brand, manufacturer name/country, excipient, licence number/status, last-updated date and generic link.
- Substance: substance information, toxicity, molecular weight, chemical representations, descriptions, identifiers, last-updated date and active flag.

The tested endpoints return JSON arrays, including for a single identifier. The client must handle an empty array, multiple entries, missing fields, and non-200 responses.

## Integration decision

DISB is technically runnable and its three lookup endpoints work against the supplied index files. This makes it a useful local reference service for the next integration prototype.

It is not yet suitable to be called directly from the public GitHub Pages app:
- The service is currently local-only and no hosted endpoint exists.
- No authentication, rate-limit, CORS, privacy, operational monitoring, or public deployment review has been completed.
- The data is reference content, not live price, stock, or verified local supplier information.
- The service's own license and SNOMED CT conditions still apply.

Next engineering step: build a private backend adapter that accepts a narrow search request, resolves exact source IDs, calls DISB, normalises only for display while preserving raw fields, and returns provenance/last-updated fields. Do not put the DISB JAR, indexes, or a public unauthenticated service into GitHub Pages.
