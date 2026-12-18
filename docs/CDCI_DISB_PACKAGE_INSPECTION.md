# CDCI / DISB Package Inspection — 19 December 2026

## Status

Both official NRCeS/C-DAC packages supplied for MedFind Hyderabad have been opened and inspected locally. The archives were not copied into this public repository.

## 1. Common Drug Codes for India — Flat Files Package

Archive: `CommonDrugCodesForIndia_FlatFilePackage.zip`

The package contains seven tab-separated master files and a README/License:

| Master | Parsed records (excluding header) |
|---|---:|
| BrandMaster | 94,587 |
| GenericMaster | 10,429 |
| ProductMaster | 72,784 |
| SupplierMaster | 8,243 |
| SubstanceMaster | 3,298 |
| DrugFormMaster | 427 |
| RouteOfAdministrationMaster | 161 |

The records have identifiers suitable for relational joins. Initial integrity checks found:
- 94,491 of 94,587 brand records reference a Generic Identifier present in GenericMaster.
- All 94,587 brand records reference a Product Identifier found in ProductMaster.
- All 94,587 brand records reference a Supplier Identifier found in SupplierMaster.
- All 94,587 BrandMaster records currently have License Status = `UNKNOWN`.

Important fields include brand name, generic identifier, supplier identifier, license number/status, excipient, generic name, substance identifier(s), route, dose form, indications, contraindications, interactions, product name and supplier name/country.

**Important data-quality limitation:** GenericMaster's clinical/knowledge fields are not comprehensively populated in this release. For example, only 2,409 of 10,429 generic records have an indication, 2,377 have a contraindication, 321 have drug-interaction content, and 2,352 have a therapeutic role. Empty fields must be displayed as “not supplied in source”, not inferred or filled in.

The flat-file License states that the package is under Creative Commons Attribution 4.0, permits redistribution within India and permits derivatives/implementation-related products and services within India. It also says some SNOMED CT International Release identifiers/terms are subject to the SNOMED CT Affiliate License, and brand/trade names remain the property of their respective owners. C-DAC disclaims guarantees of accuracy, completeness and currency.

**Implementation implication:** The license text supports an India-based implementation, subject to attribution and the SNOMED CT and trademark/brand-name conditions. Before public redistribution of a derived dataset, isolate and review SNOMED-derived fields and retain required notices/attribution. Do not treat the package as a verified current price list or stockist directory.

## 2. Drug Information Service Bundle v1.26 (DISB)

Archive: `DrugInfromationServiceBundle_v1.26.zip`

Contents include:
- `disb-1.26.jar` (approximately 71 MB)
- prebuilt Lucene indexes for generic, medicine and substance data
- `README.txt`, `License.txt`, and Windows/Unix launch scripts.

The README specifies OpenJDK/JRE 17 and says the service runs on port 9090 by default. It documents Swagger UI at `http://<hostname>:<portno>/swagger-ui.html`. The bundle is intended to provide REST services for substances, generics and branded medicines. The service has **not** been executed or security-tested as part of this inspection.

The DISB license grants use of non-SNOMED content under CC BY 4.0. It includes a software permission allowing use, copying, modification, distribution and sublicensing of the software within India, subject to preserving copyright and permission notices. SNOMED CT content remains subject to the applicable SNOMED CT Affiliate License; brand/trade names remain the property of their owners. The license also disclaims accuracy and currency warranties.

## 3. What these packages do and do not establish

They are a substantial foundation for medicine identity and reference information:
- brand ↔ generic ↔ product ↔ supplier relationships;
- generic names, ingredient/substance identifiers, dose forms and routes;
- some additional drug reference information through DISB.

They do **not** establish:
- current printed MRP, retailer selling price or pack-level price;
- live inventory or availability at a Hyderabad pharmacy/wholesaler;
- that a supplier is an authorised local distributor;
- that every brand's license status is confirmed (all BrandMaster statuses in this extract are UNKNOWN).

SupplierMaster is a national reference master, not proof of Hyderabad presence, current contact details, stock or authorisation.

## 4. Recommended MedFind implementation sequence

1. Build a private, reproducible import/normalisation pipeline for the seven TSV files. Keep original source identifiers and source update dates.
2. Create linked search indexes for brand, product, generic, ingredient/substance, strength and dose form. Parse strength/form for search convenience, but preserve the original source term and never silently normalise away differences.
3. Add provenance and visible source caveats to every result. Show unknown license status explicitly.
4. Keep prices and local supplier evidence as separate, independently sourced records with their own evidence type, source URL and verification date.
5. Evaluate DISB in an isolated local environment before deciding whether it adds enough value over the flat files. Do not expose its local Swagger/API service publicly without a separate security and deployment review.
6. Do not commit either original archive or extracted source dataset to this public repository until the data handling, SNOMED conditions and attribution approach are reviewed and implemented.

## 5. Current decision

Proceed with the **Flat Files as the primary data-import source** and treat DISB as an optional local reference service to evaluate next. No public data import or live API integration has been deployed yet. The existing app remains a research/evidence workflow until the import pipeline and user-facing safeguards are implemented and tested.

## Source notices

- Source packages: NRCeS/C-DAC Common Drug Codes for India Flat Files Package and Drug Information Service Bundle v1.26, both supplied for this project.
- Preserve the complete package License files and attribution in any redistribution or derivative implementation, and review SNOMED CT Affiliate License obligations for applicable content.
