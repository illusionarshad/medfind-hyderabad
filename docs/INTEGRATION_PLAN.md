# MedFind Hyderabad — integration plan

## Latest research update — 19 December 2026

The Ministry of Health and Family Welfare's 14 December 2026 year-end review reports that ABDM Sandbox 2.0 has been launched. It describes an AI-assisted developer portal intended to help integrators understand ABDM APIs, implement workflows, validate requests, troubleshoot errors and conduct functional testing.

This is a useful new route for obtaining official integration guidance. However, the public announcement does not publish the Drug Registry-specific endpoint list, request/response schemas, authentication method, rate limits, usage terms or approval requirements. The Drug Registry sandbox remains a JavaScript application in the accessible research browser; its underlying API contract has not been independently verified.

Next research step: use the official ABDM Sandbox 2.0 developer portal to locate the Drug Registry integration category and its actual API reference, then confirm whether an independent medicine-information app is eligible to integrate. Do not start implementation until the Drug Registry-specific contract and access conditions are confirmed.

Official update: https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2349453

## Findings from source review

### ABDM Drug Registry
The Ministry of Health and Family Welfare / PIB release dated 29 June 2026 says the registry includes branded medicines, generic drugs and substances; supports search by generic name, brand, substance and manufacturer; and provides open APIs. The same release links to the production portal and a Drug Registry-specific sandbox.

C-DAC's official page confirms that the ABDM Drug Registry application and APIs are powered by Common Drug Codes for India (CDCI) and the Drug Information Authoring Tool (DIAT), developed by C-DAC Pune.

Important distinction: the Drug Registry is not the same API surface as ABDM's ABHA/HIE-CM health-record exchange APIs. Do not implement against generic ABHA gateway documentation and call it Drug Registry integration.

Current gate: obtain the Drug Registry-specific API contract, authentication requirements, permitted use, rate limits, attribution requirements and sandbox test access. The sandbox host could not be retrieved by our research browser, so no endpoint or request schema has been verified yet.

### NPPA Pharma Sahi Daam
The public portal supports Medicine Price searches by Brand or Formulation and Ceiling Price searches for scheduled formulations. Its documented interaction requires selecting an autocomplete suggestion, optionally narrowing by strength and dosage, then searching. It presents market-price/MRP details separately from ceiling-price details.

Current gate: no supported public API contract was identified in the reviewed portal material. Do not scrape private/internal endpoints or automate around access controls. Until an approved machine interface or permission is confirmed, provide a source link and human verification step.

## Proposed architecture

### Phase A — safe static frontend
- GitHub Pages hosts the mobile UI only.
- No API credentials, tokens, secrets, or private supplier data in frontend code.
- A search can show the source links and clearly mark data that needs manual verification.
- Never display placeholder values as actual medicine facts.

### Phase B — source adapter backend
Only after approved API contracts and credentials are available:
- A server-side adapter calls the ABDM Drug Registry API.
- A separate NPPA adapter is added only if an approved API/export or permitted integration method is confirmed.
- Credentials are stored in server-side secrets, never in GitHub Pages JavaScript or this public repository.
- Backend records the exact source URL/identifier, retrieved timestamp, response version where available, and field-level evidence.
- Apply rate limits, caching consistent with source terms, error handling, and request logging without patient data.

### Phase C — supplier evidence
Supplier discovery is a separate research layer:
- Public business listing can establish that a supplier is listed, not that it is authorised.
- Manufacturer confirmation is needed for the authorised-distributor label.
- Availability must be checked directly and dated; a directory listing is not stock confirmation.
- Phone/email are displayed only when publicly listed and attributed to a source.

## Acceptance tests
1. Same brand with different strengths produces separate records.
2. Tablet and suspension records are never merged.
3. Pack-size price is never shown without its pack basis.
4. NPPA ceiling price and pack MRP appear as distinct price types.
5. An absent supplier is labelled not identified, not fabricated.
6. An unconfirmed stockist is never labelled authorised.
7. Every factual output has a source and checked-at date.
8. Search failure is shown as unavailable, not as “no such medicine”.
9. Alternatives require exact composition, strength, form and route matching and carry a pharmacist-confirmation notice.
10. No patient identifiers or prescription data are collected in the MVP.

## Official references
- PIB / Ministry of Health and Family Welfare, ABDM initiatives and Sandbox 2.0 update (14 December 2026): https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2349453
- PIB / Ministry of Health and Family Welfare, Drug Registry launch (29 June 2026): https://www.pib.gov.in/PressReleasePage.aspx?PRID=2278991
- C-DAC, Strengthening Digital Health (Drug Registry / CDCI / DIAT): https://cdac.in/index.aspx?id=print_page&print=lu_SDH
- ABDM Drug Registry: https://drugregistry.abdm.gov.in/
- ABDM Drug Registry sandbox: https://drugregistrysbx.abdm.gov.in/dr/v3
- ABDM general developer sandbox documentation (not a substitute for the Drug Registry API contract): https://abdm-docs.dev.eka.care/docs/hiecm/v3/getting-started/sandbox
- NPPA Pharma Sahi Daam: https://nppaipdms.gov.in/NPPA/PharmaSahiDaam/searchMedicine
