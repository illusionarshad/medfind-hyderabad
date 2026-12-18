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

## CDCI-to-DISB adapter prototype

A server-side enrichment route is now implemented:

- `POST /v1/search/enriched`
- Authenticated with the existing server-side `X-API-Key`
- Accepts the same search query shape as CDCI search; result limit defaults to 5 and is capped at 10 to bound upstream requests.
- Uses each CDCI brand identifier as a candidate DISB medicine identifier only when numeric.
- Requires returned `medicineSctid` to exactly match the CDCI brand identifier before following the medicine's `generic.sctid`.
- Compares the DISB generic identifier with the CDCI generic identifier and reports the result without reconciling or overwriting either source.
- Preserves raw CDCI and DISB fields, and reports missing, unavailable, unconfigured and mismatched lookup states per result.

This is an integration-code prototype, not yet a live end-to-end data validation: the GitHub Actions tests mock DISB responses, and the deployed public Pages site does not host or call this API. The local DISB service must be configured through the private server-side `MEDFIND_DISB_BASE_URL` setting before a real enrichment request can succeed. Do not configure that URL to a public unauthenticated service.

Keep pack/price/local-supplier verification as separate evidence layers. Do not put the DISB JAR, indexes, or a public unauthenticated service into GitHub Pages.

## Remaining engineering gates

1. Run an end-to-end private test against the supplied DISB v1.26 service and the private CDCI SQLite import, including a sample with multiple ingredients and one missing or mismatched cross-reference.
2. Inspect actual multi-component composition responses and ensure every original strength/unit string is retained.
3. Add operational protections for a hosted gateway (rate limits, request caps, HTTPS, monitoring, backups, and strict origin controls).
4. Complete source licence, attribution and SNOMED CT review before distributing source-derived records.
5. Keep exact pack identity, MRP, retailer price, Hyderabad supplier, stock and authorisation evidence separate from CDCI/DISB reference identity.


## Cross-source checks against the supplied data

A local, read-only cross-check was run against the supplied CDCI-derived SQLite database and the locally started DISB v1.26 service. These checks were performed against the actual source indexes, not mocked API fixtures.

### Exact medicine-to-generic link

- CDCI brand identifier: `1855811000189105`
- CDCI brand: “Esval-Sure 2 mg oral tablet”
- CDCI generic identifier: `325533008`
- DISB medicine response `medicineSctid`: `1855811000189105`
- DISB medicine response `generic.sctid`: `325533008`
- Result: both identifiers matched exactly across the two sources.
- DISB medicine response reports manufacturer “Fertilesure Pharma” and licence status `UNKNOWN`.
- DISB generic response reports estradiol valerate, strength `2/1`, unit `milligram/Tablet`, dose form “Oral tablet” and route “Oral route”.

This validates the identifier-following pattern for this one actual source record. It does not validate every CDCI/DISB cross-reference.

### Multi-component generic composition

A separate actual DISB generic record was checked:

- Generic identifier: `784977002`
- Source wording: epinephrine 10 microgram/mL and mepivacaine hydrochloride 20 mg/mL solution for injection.
- CDCI substance identifiers: `387362001+65741009`
- DISB returned two separate composition entries:
  - Epinephrine — strength `10/1`, unit `microgram/Milliliter`
  - Mepivacaine hydrochloride — strength `20/1`, unit `milligram/Milliliter`

This confirms that the composition field can contain multiple ingredient/strength entries. The adapter preserves the complete DISB response array rather than flattening it into a single ingredient or strength.

### Scope of this validation

These checks establish that the selected records exist in both supplied sources and that their identifiers/fields cross-reference as described. They are not a complete reconciliation of all 94,587 CDCI brand records, not clinical validation, and not proof of current licensing, marketing, pack configuration, MRP or availability. The automated GitHub tests still use mocked DISB responses; a private end-to-end API test using the deployed adapter and the local service remains a separate validation item.
