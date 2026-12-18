# MedFind Hyderabad — CDCI/DISB access verification

**Checked:** 19 December 2026  
**Official source:** https://nrces.in/services/national-releases#drug_codes

## Result

NRCeS confirms that the 15 December 2026 CDCI Flat Files Package and DISB v1.26 are available and governed by a `License.txt` included in each package.

The official national-releases page exposes the named package actions (“Get Common Drug Codes for India (Flat Files Package)” and “Get Drug Information Service Bundle (DISB)”) in its page content, but the current publicly retrievable HTML does not expose a direct archive URL for either package. The only explicit file links in the relevant section are the release-note PDFs:

- CDCI Flat Files release note: https://nrces.in/download/files/pdf/CommonDrugCodesForIndia_ReleaseNotes_20261215.pdf
- DISB v1.26 release note: https://nrces.in/download/files/pdf/DISB_Release_Note_v1.26.pdf

The package archives have therefore **not** been obtained or inspected. No License.txt, README, API specification, archive size, runtime requirements or endpoint contract has yet been verified. Do not infer an archive URL from the release-note filename or older releases.

## Verified from official release notes

- CDCI Flat Files is distributed as TSV text files covering substances, trade/brand names, suppliers, drug forms, generic medicines and branded medicines.
- The December 2026 CDCI release note reports 3,298 substances, 10,429 generic records, 94,587 brand records, 72,284 product-name records, 8,243 supplier records, 427 drug forms and 161 routes.
- DISB v1.26 is described as a ready-to-deploy bundle with an embedded application server and JSON REST APIs.
- DISB release note reports 3,298 substances, 10,427 generic drugs and 94,581 medicines. It describes generic composition/strength/unit/substance, dose form and route, and branded medicine name, generic link, excipient, license number/status and manufacturer name/country.

## Next gate — obtain the official package and license

Contact NRCeS/C-DAC at **nrc-help@cdac.in** (address printed in NRCeS release notes) and request:

1. Direct official download links for the 15 December 2026 CDCI Flat Files Package and DISB v1.26.
2. The applicable License.txt terms or confirmation of permitted use for a public-facing, potentially commercial medicine-information application.
3. Whether redistribution of derived/searchable records is allowed, and any attribution, update, reporting or access restrictions.
4. DISB v1.26 README/configuration and API/OpenAPI documentation, including supported search endpoints and minimum deployment requirements.
5. Whether there is a supported hosted API or access route that avoids self-hosting DISB.

Do not send credentials, patient information or private business data. Do not upload any package contents to the public GitHub repository before reviewing the license.

## Architecture decision remains blocked

Until the archives, license and runtime documentation are inspected:
- Do not integrate or redistribute CDCI/DISB data.
- Do not deploy a guessed DISB API.
- Keep the current static frontend and manual evidence workflow unchanged.
- Continue treating pack MRP, NPPA ceiling price, Hyderabad stock and authorised distributorship as separate evidence streams.
