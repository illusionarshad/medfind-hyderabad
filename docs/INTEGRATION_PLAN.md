# MedFind Hyderabad — integration plan

## Latest research update — 19 December 2026

A substantially better medicine-data integration route has been identified: the National Resource Centre for EHR Standards (NRCeS), under C-DAC, published a new **Common Drug Codes for India (CDCI) Flat Files Package and Drug Information Service Bundle (DISB) release on 15 December 2026**.

The CDCI flat-file package contains machine-readable masters for substances, generic medicines, branded medicines, product names, suppliers, drug forms and routes. The December 2026 release note reports 94,587 branded-medicine codes, 10,429 generic-medicine codes, 8,243 supplier records, 72,284 product-name records, 3,298 substance records, 427 drug forms and 161 routes. The exact license is in the package's License.txt and must be reviewed before incorporation.

The matching DISB v1.26 release is described as ready to deploy, with an embedded application server and REST APIs returning JSON. Its release note describes generic composition (strength, unit, substance), dose form, route, indications, contraindications and drug interactions; branded medicine name, generic link, excipient, license number, licensing status and manufacturer name/country. It reports 94,581 medicines, 10,427 generic drugs and 3,298 substances.

**This is now the preferred technical path to evaluate before trying to reverse-engineer the Drug Registry web application.** It may provide the medicine identity/composition layer MedFind needs without depending on undocumented endpoints. It does not solve live MRP/pack pricing, Hyderabad stock availability, public distributor contacts or confirmation of authorised local distributorship.

The CDCI flat-file and DISB packages each have a License.txt governing use. Do not assume commercial use, redistribution, public hosting or embedding in a public GitHub repository is permitted until those terms are reviewed. The actual package archives and their license files still need to be obtained and inspected.

Official sources:
- NRCeS National Releases: https://www.nrces.in/services/national-releases
- CDCI Flat Files release note (15 December 2026): https://www.nrces.in/download/files/pdf/CommonDrugCodesForIndia_ReleaseNotes_20261215.pdf
- DISB v1.26 release note (15 December 2026): https://www.nrces.in/download/files/pdf/DISB_Release_Note_v1.26.pdf
- NRCeS news: https://www.nrces.in/news
- ABDM Sandbox 2.0 announcement (14 December 2026): https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2349453

## ABDM Drug Registry and Sandbox 2.0

The Ministry of Health and Family Welfare's 14 December 2026 year-end review reports that ABDM Sandbox 2.0 has launched an AI-assisted developer portal intended to help integrators understand ABDM APIs, implement workflows, validate requests, troubleshoot errors and conduct functional testing.

The Ministry's 29 June 2026 Drug Registry launch release says the registry supports search by generic name, brand, substance and manufacturer and provides open APIs. It links to the production portal and a Drug Registry-specific sandbox.

Important distinction: the published ABDM Developer Portal material reviewed so far describes general ABHA/HIE-CM integration, including organisation registration, Health Tech Committee approval, client credentials, callback URLs, functional testing and security audit. It is **not** a verified Drug Registry API contract. Do not implement generic ABHA/HIE-CM endpoints and label them Drug Registry integration.

Current gate: confirm whether the Drug Registry APIs have their own documented access process and whether MedFind is eligible to use them. The CDCI/DISB route is being evaluated in parallel.

## NPPA Pharma Sahi Daam

The public portal supports Medicine Price searches by Brand or Formulation and Ceiling Price searches for scheduled formulations. Its documented interaction requires selecting an autocomplete suggestion, optionally narrowing by strength and dosage, then searching. It presents market-price/MRP details separately from ceiling-price details.

Current gate: no supported public API contract was identified in the reviewed portal material. Do not scrape private/internal endpoints or automate around access controls. Until an approved machine interface or permission is confirmed, provide a source link and human verification step.

## Proposed architecture

### Phase A — safe static frontend
- GitHub Pages hosts the mobile UI only.
- No API credentials, tokens, secrets, or private supplier data in frontend code.
- A search can show the source links and clearly mark data that needs manual verification.
- Never display placeholder values as actual medicine facts.

### Phase B — medicine identity and composition adapter
Preferred evaluation order:
1. Obtain the official December 2026 CDCI Flat Files and DISB v1.26 distribution archives from NRCeS.
2. Inspect both License.txt files and confirm permitted use, redistribution, commercial use, attribution and update obligations.
3. Inspect package README/configuration and DISB API/OpenAPI documentation; verify deployment requirements, endpoints, search semantics and resource footprint.
4. Build a local proof of concept against the official package, testing brand → generic → composition/strength → dosage form/route → manufacturer.
5. Only after the license and technical tests pass, select a server-side deployment model. Do not expose a DISB service or credentials directly from GitHub Pages.
6. Preserve dataset release/version, source code, exact product identity and checked-at date with every result.

If the DISB package cannot be deployed within a practical low-cost hosting budget, assess parsing the licensed flat-file package into a small server-side indexed database. Do not put the entire raw dataset in the public repository until the license explicitly permits redistribution.

### Phase C — price and supplier evidence
- NPPA price data remains a separate integration/research stream; ceiling price and pack MRP are different values.
- A printed pack MRP needs exact pack-size evidence and date.
- Supplier records in CDCI may identify supplier entities, but do not establish Hyderabad stock availability or authorised distributorship.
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
11. Every CDCI/DISB field shown in MedFind retains its source release and identifier.
12. No licensed package content is redistributed unless its license expressly permits it.

## Official references
- NRCeS National Releases (CDCI, DISB and package access): https://www.nrces.in/services/national-releases
- CDCI Flat Files release note (15 December 2026): https://www.nrces.in/download/files/pdf/CommonDrugCodesForIndia_ReleaseNotes_20261215.pdf
- DISB v1.26 release note (15 December 2026): https://www.nrces.in/download/files/pdf/DISB_Release_Note_v1.26.pdf
- NRCeS news: https://www.nrces.in/news
- PIB / Ministry of Health and Family Welfare, ABDM Sandbox 2.0 update (14 December 2026): https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2349453
- PIB / Ministry of Health and Family Welfare, Drug Registry launch (29 June 2026): https://www.pib.gov.in/PressReleasePage.aspx?PRID=2278991
- ABDM Drug Registry: https://drugregistry.abdm.gov.in/
- ABDM Drug Registry sandbox: https://drugregistrysbx.abdm.gov.in/dr/v3
- ABDM general developer sandbox documentation (not a substitute for the Drug Registry API contract): https://abdm-docs.dev.eka.care/docs/hiecm/v3/getting-started/sandbox
- NPPA Pharma Sahi Daam: https://nppaipdms.gov.in/NPPA/PharmaSahiDaam/searchMedicine
