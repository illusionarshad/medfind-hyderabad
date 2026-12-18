# MedFind Hyderabad — project status

## Current state
The repository contains a mobile-friendly static research workspace. It accepts a medicine brand, strength, dosage form and pack size, then prepares focused links for composition, manufacturer, same-composition brand comparison, price and Hyderabad supplier research. It also includes a browser-local evidence notebook with structured capture and CSV export.

This is **not yet an automated medicine lookup service**. It does not independently retrieve, parse, reconcile, or verify medicine records, current MRP, or Hyderabad stockist availability. Evidence records are stored only in the current browser/device and are not synchronised to a server. The interface is deployed on GitHub Pages.

## Required product workflow
For each search, the production app should return:
- Exact brand, strength, dosage form, pack size, and generic composition.
- Manufacturer/marketer and source evidence.
- MRP/price with pack basis, source date, and any discrepancy.
- Hyderabad distributor/stockist details only when publicly evidenced.
- Supplier classification: manufacturer-confirmed authorised distributor, publicly listed stockist (authorisation unconfirmed), wholesale supplier (availability to confirm), or not identified.
- Source URLs, last-checked timestamp, and confidence per field.

## Verification policy
- Never infer composition from a similar brand or different strength.
- Never present a search result or directory listing as proof of authorised distributorship.
- Never invent prices, supplier contacts, or stock availability.
- Treat alternatives as same-composition informational matches, not substitution advice.
- Clearly flag missing or conflicting evidence for pharmacist confirmation.

## Data-source access findings

The official PIB release describes the ABDM Drug Registry as containing branded drugs, generic drugs and substances, and states that the registry offers open APIs. The official ABDM integration guidance says developers apply through the ABDM sandbox for access to its APIs and documentation; production API keys follow the applicable verification/certification process. The Drug Registry-specific API contract and access requirements still need to be confirmed before implementation. Do not assume that generic ABDM health-record APIs are the Drug Registry API.

Official references:
- https://www.pib.gov.in/PressReleasePage.aspx?PRID=2278991
- https://drugregistry.abdm.gov.in/
- https://sandbox.abdm.gov.in/docs/apis
- https://abdm.gov.in/strapicms/uploads/HIP_HIU_Guidelines_f85df336ec.pdf

The NPPA Pharma Sahi Daam portal is the primary government price-checking reference. Its public interface requires selecting a suggested brand/formulation and applying relevant strength/dosage/pack filters; do not treat a generic web search as an NPPA result.

## Deployment status
GitHub Pages is enabled with GitHub Actions. The public site is https://illusionarshad.github.io/medfind-hyderabad/. The deployment workflow succeeded for commit `3362fe0d975579c0b02ed1effec56eb7242e44bb` (run `50387422589`). The GitHub connection can create and update repository files; it does not expose the Pages site configuration operation.

## Latest implementation update\nThe search form now separates strength, dosage form and pack size; adds a same-composition brand research link; and includes explicit evidence/safety rules in the interface. Commit: `4b90f5fdbaea8e4dea5fcd2c7186cb97bb69444c`.\n\n## Next milestones
1. Verify the deployed evidence notebook on a phone and confirm save, reload, delete and CSV export behaviour.
2. Obtain the Drug Registry-specific API contract and approved sandbox access before writing an API adapter.
3. Investigate an approved NPPA data interface or permitted export; do not scrape private endpoints.
4. Add structured result cards, field-level confidence and provenance once trusted retrieval is available.
5. Test against known products and primary packaging/manufacturer evidence before store use.

## Deployment history
The initial Pages runs failed because the site had not yet been enabled. The owner later selected GitHub Actions as the publishing source. Run `50379698974` then completed successfully, and the new evidence notebook deployment `50387422589` also completed successfully. Current deployment is confirmed by GitHub Actions; the owner also confirmed the public site loads.
