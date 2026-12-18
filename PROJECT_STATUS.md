# MedFind Hyderabad — project status

## Current state
The repository contains a mobile-friendly static research workspace. It accepts a medicine brand, strength, dosage form and pack size, then prepares focused links for composition, manufacturer, same-composition brand comparison, price and Hyderabad supplier research.

This is **not yet an automated medicine lookup service**. It does not independently retrieve, parse, reconcile, or verify medicine records, current MRP, or Hyderabad stockist availability. The updated interface is committed and re-read from GitHub, but it is still not a live automated lookup engine.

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
A GitHub Pages workflow is present at `.github/workflows/pages.yml`. A live Pages URL has **not** yet been verified. The GitHub connection currently available to this project can create and update repository files but does not expose the Pages site configuration operation.

## Latest implementation update\nThe search form now separates strength, dosage form and pack size; adds a same-composition brand research link; and includes explicit evidence/safety rules in the interface. Commit: `4b90f5fdbaea8e4dea5fcd2c7186cb97bb69444c`.\n\n## Next milestones
1. Confirm GitHub Pages hosting and a working HTTPS URL.
2. Replace search-link-only behaviour with source-backed retrieval and evidence capture.
3. Add structured result cards, confidence labels, and verification timestamps.
4. Test against a small set of known brands and compare every field with primary packaging/manufacturer evidence.
5. Share with the Hyderabad store only after deployment and accuracy checks.

## Deployment check — 19 December 2026
The latest Pages workflow run (`50379562800`) completed with failure at the `Configure Pages` step. Checkout succeeded; upload and deploy were skipped. The workflow permissions include `pages: write` and `id-token: write`. This is consistent with the Pages site not yet being enabled/configured for this repository. The repository owner must select **Settings → Pages → Build and deployment → Source: GitHub Actions** once. Official GitHub instructions: https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site

The Pages site has not been verified live. After the owner-side setting is saved, the next push/run can be checked for a successful deployment and its HTTPS URL.
