# DISB v1.26 — API Contract and Local Smoke Test

## Inspection environment

The supplied archive was extracted to a temporary isolated working directory and started locally. The server started successfully on port 9090 under OpenJDK 21.0.12 (the package README specifies Java 17). The service was stopped after testing. It was not exposed to the public internet.

The JAR manifest identifies:
- Spring Boot application
- Implementation version 3.1.1
- Build JDK 17
- Main class `in.cdac.medinfo.dis.DISStartupApplication`

The OpenAPI document was available at `GET /v3/api-docs`. It identifies the API as “Drug Information Service Bundle”, OpenAPI 3.1.0, API document version 1.3. This API document version is distinct from the supplied archive version v1.26. It documents these read endpoints:

| Method | Path | Path parameter |
|---|---|---|
| GET | `/dis/substance/{sctId}` | substance identifier |
| GET | `/dis/generic/{sctId}` | generic identifier |
| GET | `/dis/medicine/{sctId}` | medicine/product identifier |

All three documented 200 responses are JSON arrays of the corresponding detail object. The Swagger UI route `/swagger-ui.html` responds with a redirect. The root route `/` returns 404; this is not a service health endpoint.

## OpenAPI schema inspection

The OpenAPI component schemas were inspected directly. The following fields are explicitly present in the contract.

### GenericDrug

- `genericSctid`
- `composition[]`: `substanceSctid`, `substanceName`, `unit`, `strength`
- `doseForm`
- `routeOfAdministration`
- `indications`, `contraIndications`, `interaction_with_drugs`
- `classification_of_drug`, `source`
- `drugTypes[]`: `sctid`, `typeName`
- `genericDescriptions[]`: `genericName`, `langDialect`, `acceptability`
- `lastUpdatedOn`, `active`

This provides structured composition and strength at generic level. Strength is represented as a string alongside a unit string; the sample below reports `2/1` and `milligram/Tablet`. Do not assume that every generic uses a single-component composition or that strength/unit strings can safely be converted without preserving the original values.

### MedicineDetail

- `medicineName`, `medicineSctid`
- `brand`: `sctid`, `name`
- `manufacturer`: `manufacturerName`, `sctid`, `country`
- `generic`: `sctid`, `genericName`
- `excipient`
- `licenseNumber`, `licenseStatus`
- `lastUpdatedOn`

Manufacturer identity is present in the schema, but the contract does not establish that the manufacturer is currently active, authorised for a particular product, or the current marketer. Licence status must be displayed as supplied; do not treat `UNKNOWN` as approved.

No pack-size, pack-configuration, MRP, retail-price, stock, distributor, or Hyderabad supplier fields appear in the inspected MedicineDetail schema.

### SubstanceDetail

- `molecularWeight`, `substanceInfo`, `toxicity`
- `chemicalRepresentations[]`: `value`, `chemicalRepresentationSystem`
- `descriptions[]`: `substanceName`, `langDialect`, `acceptability`
- `substanceIdentifiers[]`: `value`, `codingSystemName`
- `lastUpdatedOn`, `active`

Substance-level descriptive and chemical data should remain distinct from product-level commercial information.

## Local smoke-test results

The following IDs were taken from the supplied CDCI Flat Files package and successfully queried against the DISB indexes extracted from the supplied DISB archive:

| Resource | Test identifier | HTTP result | Response |
|---|---|---:|---|
| Generic | `325533008` | 200 | Generic detail with composition, dose form, route, last-updated date |
| Medicine | `1855811000189105` | 200 | Medicine name, brand, manufacturer, generic link, licence status |
| Substance | `129558005` | 200 | Substance information, toxicity text, chemical representation and descriptions |

Example observations from the actual responses:
- Generic `325533008` resolves to estradiol valerate 2 mg oral tablet; the composition response reports substance identifier `96350008`, unit `milligram/Tablet`, strength `2/1`, dose form `Oral tablet`, and route `Oral route`.
- Medicine `1855811000189105` resolves to “Esval-Sure 2 mg oral tablet”, brand “Esval-Sure”, manufacturer “Fertilesure Pharma”, generic identifier `325533008`, and licence status `UNKNOWN`. Manufacturer country, licence number and excipient are empty in this response.
- Substance `129558005` returns Imatinib mesylate reference content. Its source update date is 2002-01-31, demonstrating that individual content can have an old update date.

These are technical smoke tests only. They do not validate clinical accuracy, current market status, pack price, local availability, or manufacturer authorisation.

## Integration implications

DISB can support a richer identity view than the CDCI flat-file search alone:
1. Resolve the matched medicine record and retain its medicine/brand identifiers.
2. Follow the medicine's generic identifier to the GenericDrug endpoint.
3. Display structured composition, strength string, unit, dose form and route exactly as returned.
4. Display manufacturer name/country and licence fields exactly as returned, with missing values explicit.
5. Preserve source identifiers, source update dates and the original response values.

The adapter must not infer pack size, MRP, current price, distributor, stock or authorisation from these responses. Exact pack identity remains unresolved where the source does not provide pack configuration. The client must handle empty arrays, multiple entries, missing/empty fields, stale update dates and non-200 responses.

## Integration decision

DISB is technically runnable and its three lookup endpoints work against the supplied index files. The inspected contract confirms structured generic composition/strength and a manufacturer object, but does not provide pack-size or price evidence.

It is not yet suitable to be called directly from the public GitHub Pages app:
- The service is currently local-only and no hosted endpoint exists.
- No authentication, rate-limit, CORS, privacy, operational monitoring, or public deployment review has been completed.
- The data is reference content, not live price, stock, or verified local supplier information.
- The service's own license and SNOMED CT conditions still apply.

Next engineering step: build a private backend adapter that accepts a narrow search request, resolves exact source IDs, calls DISB, normalises only for display while preserving raw fields, and returns provenance/last-updated fields. Keep pack/price/local-supplier verification as separate evidence layers. Do not put the DISB JAR, indexes, or a public unauthenticated service into GitHub Pages.
