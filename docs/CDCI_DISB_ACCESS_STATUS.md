# MedFind Hyderabad — CDCI/DISB access verification

**Checked:** 19 December 2026  
**Official source:** https://www.nrces.in/services/national-releases#drug_codes

## Result — download route identified, CAPTCHA-gated

The official NRCeS national-releases page exposes both package actions:
- “Get Common Drug Codes for India (Flat Files Package)”
- “Get Drug Information Service Bundle (DISB)”

Inspection of the page's actual HTML shows that both buttons open the same modal containing an embedded CAPTCHA form. The form posts to the official NRCeS CAPTCHA frame and requires a human-entered CAPTCHA before the download action. The page does not publish a direct archive URL in its static markup.

This explains why ordinary page/link extraction did not reveal package URLs. Do not guess the archive URLs or attempt to bypass the CAPTCHA. A person must complete the official verification in a browser to obtain the package. Once downloaded, the archives and their License.txt files can be inspected before any integration decision.

Official page: https://www.nrces.in/services/national-releases#drug_codes

## Official contact route

The C-DAC/NRCeS product page lists:
- Email: nrc-help@cdac.in
- Phone: 020-25503271
- Address: C-DAC Innovation Park, Panchavati, Pashan, Pune - 411008

Source: https://www.cdac.in/index.aspx?id=product_details&productId=NationalResourceCentreforEHRStandards%28NRCeS%29

If the CAPTCHA download is inaccessible or if commercial/public-facing use is unclear, request the package and written licence clarification from NRCeS.

## What remains unverified

The package archives have not yet been obtained or inspected. No License.txt, README, API specification, archive size, runtime requirements or endpoint contract has yet been verified.

Verified from official release notes:
- CDCI Flat Files is distributed as TSV text files covering substances, trade/brand names, suppliers, drug forms, generic medicines and branded medicines.
- The December 2026 CDCI release note reports 3,298 substances, 10,429 generic records, 94,587 brand records, 72,284 product-name records, 8,243 supplier records, 427 drug forms and 161 routes.
- DISB v1.26 is described as a ready-to-deploy bundle with an embedded application server and JSON REST APIs.
- DISB release note reports 3,298 substances, 10,427 generic drugs and 94,581 medicines. It describes generic composition/strength/unit/substance, dose form and route, and branded medicine name, generic link, excipient, license number/status and manufacturer name/country.

Release notes:
- CDCI: https://www.nrces.in/download/files/pdf/CommonDrugCodesForIndia_ReleaseNotes_20261215.pdf
- DISB: https://www.nrces.in/download/files/pdf/DISB_Release_Note_v1.26.pdf

## Next gate — obtain the official package and license

Use the NRCeS page in a normal browser, select each package button, and complete its CAPTCHA to download the archive. If the CAPTCHA route fails, contact NRCeS and request:
1. Direct official download links for the 15 December 2026 CDCI Flat Files Package and DISB v1.26.
2. The applicable License.txt terms or confirmation of permitted use for a public-facing, potentially commercial medicine-information application.
3. Whether redistribution of derived/searchable records is allowed, and any attribution, update, reporting or access restrictions.
4. DISB v1.26 README/configuration and API/OpenAPI documentation, including supported search endpoints and minimum deployment requirements.
5. Whether there is a supported hosted API or access route that avoids self-hosting.

Do not send credentials, patient information or private business data. Do not upload any package contents to the public GitHub repository before reviewing the license.

## Architecture decision remains blocked

Until the archives, license and runtime documentation are inspected:
- Do not integrate or redistribute CDCI/DISB data.
- Do not deploy a guessed DISB API.
- Keep the current static frontend and manual evidence workflow unchanged.
- Continue treating pack MRP, NPPA ceiling price, Hyderabad stock and authorised distributorship as separate evidence streams.
