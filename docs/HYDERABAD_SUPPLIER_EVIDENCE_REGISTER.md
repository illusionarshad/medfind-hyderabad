# MedFind Hyderabad — Hyderabad supplier evidence register

**Research snapshot:** 2026-12-19  
**Status:** Public-source leads only. No supplier in this register is marked as licence-verified, manufacturer-authorised, or confirmed in stock.

## 1. Mandatory Telangana licence check

The Telangana Drugs Control Administration (DCA) states that retail pharmacies must verify the genuineness of a wholesaler/distributor drug licence through its ODLS Third-Party Verification portal before purchasing medicines. It also says wholesalers must verify the receiving pharmacy's licence before supplying. The official portal named by DCA is:

https://odls.telangana.gov.in/ThirdPartypublicview.aspx

Official DCA press note (05 March 2025):
https://dca.telangana.gov.in/openfile.php?f=330

**Operational rule:** MedFind must not mark a supplier as licence-verified merely because the supplier website says “licensed”, displays a GSTIN, has a directory listing, or appears in map search. Record the actual ODLS verification result, checked date/time, exact legal name, address and licence number. If the ODLS result cannot be obtained or matched, keep the status as not_checked or identity_mismatch.

Before ordering, the medical store should also independently verify its own current retail drug licence in the ODLS portal, as DCA says wholesalers must check the recipient's licence.

## 2. Public-source supplier leads

These are candidate contacts for the store to investigate. Details below are transcribed from public business websites or structured business listings and are not a recommendation or proof of compliance.

| Supplier | Publicly stated activity | Public contact / location | Evidence and current MedFind status |
|---|---|---|---|
| Pharma Angle | Website describes Hyderabad wholesale distribution and super-stockist services for hospitals/clinics; product catalogue lists IV fluids, injectables, medical/surgical supplies and partner brands. | +91 93463 42075; +91 95504 11174; +91 84990 75016; pharmaangle@hotmail.com. H.No. 11-6-862/1, Red Hills Road, Hari Nagar, Lakdikapul, Hyderabad, Telangana 500004, India. | Official site: https://www.pharmaangle.com/ . Publicly listed—licence and manufacturer authorisation not independently verified. Website says to confirm availability, pricing and specifications before ordering. |
| Gaudev & Co | Website describes pharmaceutical wholesale and medical-device distribution, including specialty medicines and hospital/chemist supply; names partner brands. | +91 9100 430 043; +91 9030 999 407; +91 9030 999 408; info@gaudevindia.com. #6-3-665/P, 1st & 2nd floor, opposite Urvasi Hotel, Panjagutta, Hyderabad, Telangana 500082, India. | Official contact page: https://gaudevindia.com/contact.html . Website claims government-licensed status and authorised relationships with pharma companies; neither claim has been independently checked in ODLS or confirmed by each manufacturer. |
| Divya Pharma Distributors | Website describes direct-from-manufacturer wholesale supply to licensed pharmacies and hospitals; claims broad brand/product coverage. | +91 98490 21150; +91 97035 52666. 4-4-220, 1st floor, Sri Raghavendra Building, Inderbagh, Sultan Bazar, Hyderabad, Telangana 500095, India. | Official site: https://divyapharma.in/ . Publicly listed—licence, legal entity match and direct-sourcing claims require independent confirmation. |
| Patwari Pharma / JP Logistics | Website describes wholesale/distribution of brand and generic medicines, surgicals, vaccines, Ayurveda and household products. | +91 98499 99862. 4, M.I.G.H. Colony, New Bhoiguda, Bhoiguda, Secunderabad, Telangana 500062, India. Email is not reproduced because the public page masks it. | Official site: https://patwaripharma.com/ . Publicly listed—licence and manufacturer authorisation not independently verified. |
| Swathi Pharma | Website describes bulk/wholesale distribution to pharmacies, hospitals and clinics from Chikkadpally; claims Hyderabad/Telangana service coverage. | +91 98483 04469; +91 77805 84254. D.No. 1-8-59/1 to 4, A & B, Street No. 10, Chikkadpally, Hyderabad, Telangana 500020, India. | Official site: https://swathipharmahyd.com/ . Publicly listed—licence and authorisation not independently verified. Important quality note: the website labels its testimonials “Sample testimonials for demonstration purposes”; do not treat them as real customer references. |
| 100 Years Pharmacy | Website describes pharmacy distribution and an online product catalogue/order facility for pharmacies. | +91 89786 77588; office +91 89786 77522. Flat 401, Vijaya Sai Residency, Sardar Patel Nagar, Kukatpally, Hyderabad, Telangana 500081, India. | Official site: https://100yearspharmacy.com/ . Publicly listed—licence and wholesale eligibility not independently verified. |

### Interpretation

- “Publicly listed” means only that a public website or business listing advertises the business and contact details.
- “Wholesale/distributor” is the business's public description, not MedFind's endorsement.
- No listed company has an ODLS result attached in this research snapshot.
- No supplier is marked as an authorised distributor for any named manufacturer. Such authorisation must be confirmed for the exact company/legal entity, territory, product portfolio and validity period by the manufacturer or its official channel.
- No stock, delivery promise, price, credit term or minimum order is confirmed by MedFind.
- Supplier contacts can change. Recheck the official source before use.

## 3. Adverse regulatory intelligence — keep separate from supplier leads

### Ganga Pharma Distributors and Sri Nandini Pharma

The Telangana DCA's Press Note No. 64/DCA/2025, dated 26 June 2025, states that officials seized counterfeit versions of Rosuvas F 20 and Rosuvas F 10 tablets from the two named dealers in Inderbagh/Koti and arrested two individuals in connection with the matter. The note states that the suspected batches were confirmed counterfeit by the manufacturer and that further investigation was in progress at the time of the press note.

Official source:
https://dca.telangana.gov.in/openfile.php?f=367

**MedFind treatment:** Create an adverse-regulatory flag for both names, with the source date and exact source reference. Do not surface them as recommended or vetted suppliers. Do not state that a person or business was convicted; the cited press note records arrests, seizure and investigation, not a final court finding. Any later legal outcome must be researched from an authoritative source before updating the status.

This is why supplier ranking cannot be based on star ratings, proximity, or catalogue breadth alone.

## 4. Supplier record statuses

Use independent status fields rather than one vague “verified” badge:

| Dimension | Allowed values |
|---|---|
| Public listing | not_found, publicly_listed |
| Legal identity | not_checked, matched_to_official_record, identity_mismatch |
| Telangana drug licence | not_checked, verified_active, expired_or_cancelled, not_found, identity_mismatch |
| Manufacturer authorisation | not_checked, manufacturer_confirmed, not_confirmed, manufacturer_denied, expired |
| Product availability | not_checked, supplier_confirmed_at_time, not_available_at_time |
| Regulatory intelligence | no_flag_found_in_checked_sources, adverse_report_found, under_review, cleared_by_authoritative_update |
| Contact verification | not_checked, website_checked, contact_reached, contact_unreachable |

no_flag_found_in_checked_sources must never be presented as “clean record”; it only describes the limited sources and date range actually checked.

## 5. Minimum evidence required before supplier can be called verified

1. Exact legal name and business address matched to the supplier's official identity documents.
2. ODLS third-party licence verification result for the wholesaler/distributor, including licence number, status, premises and verification timestamp.
3. Recipient pharmacy's own valid licence checked where relevant to a transaction.
4. Manufacturer confirmation of authorisation for any claim that a supplier is an authorised distributor. Confirm company name, territory, product scope and validity.
5. Product-specific written availability confirmation with exact brand, strength, dosage form, pack size, quantity and timestamp.
6. Invoice / batch / expiry / storage and cold-chain documentation as applicable at transaction stage.
7. Adverse regulatory-source review and documented resolution where a flag exists.

A GST registration, website, map listing, customer review or telephone confirmation alone is not sufficient.

## 6. Data and privacy rules

- Store only public business contact information and business/compliance evidence.
- Do not collect patient names, phone numbers, prescriptions, diagnoses or other PHI.
- Do not upload invoices containing patient details or personal identifiers.
- Keep evidence URLs, source capture date, checked date, exact quoted claims and reviewer identity.
- Keep adverse regulatory flags separate from ordinary supplier contact cards.
- Preserve source history; corrections must not silently erase a previous regulatory flag.
- Do not publish personal data of individual employees or accused persons beyond what is necessary to accurately identify the named business in an official regulatory notice.

## 7. Immediate implementation sequence

1. Add supplier validation models with independent licence, authorisation, availability and regulatory statuses.
2. Add tests preventing a public listing from being promoted automatically to verified/authorised.
3. Add a private supplier evidence store and reviewer audit trail.
4. Add the ODLS verification workflow and capture only the minimum verification result.
5. Add product-specific availability confirmation, never generic “in stock”.
6. Only then build supplier search/display in the mobile app.
