# MedFind Hyderabad — project status

## Current state
The repository contains a mobile-friendly static prototype. It accepts a medicine brand and optional strength/pack details, then prepares focused links to primary and web research sources.

This is **not yet an automated medicine lookup service**. It does not independently retrieve, parse, reconcile, or verify medicine records, current MRP, or Hyderabad stockist availability.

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

## Deployment status
A GitHub Pages workflow is present at `.github/workflows/pages.yml`. A live Pages URL has **not** yet been verified. The GitHub connection currently available to this project can create and update repository files but does not expose the Pages site configuration operation.

## Next milestones
1. Confirm GitHub Pages hosting and a working HTTPS URL.
2. Replace search-link-only behaviour with source-backed retrieval and evidence capture.
3. Add structured result cards, confidence labels, and verification timestamps.
4. Test against a small set of known brands and compare every field with primary packaging/manufacturer evidence.
5. Share with the Hyderabad store only after deployment and accuracy checks.
