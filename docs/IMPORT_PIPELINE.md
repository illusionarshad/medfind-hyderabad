# CDCI Flat-File Import Pipeline

## Purpose

Build a local SQLite reference database from the official NRCeS/C-DAC Common Drug Codes for India Flat Files Package. The importer preserves source identifiers and source values; it does not clinically validate, infer missing data, or publish the source dataset.

## Run

Requires Python 3.10+ and uses only the Python standard library:

```bash
python tools/import_cdci.py --zip /path/to/CommonDrugCodesForIndia_FlatFilePackage.zip --output ./private-data/medfind_cdci.sqlite
```

The output database is a local artifact. The importer builds into a temporary sibling file and replaces the destination only after all tables, indexes, metadata and relationship diagnostics complete successfully; a malformed package therefore does not delete the previous database. The input ZIP and output database paths must be different. Do not commit the source ZIP or generated database to this public repository.

## Tables and relationships

The importer creates seven source-aligned tables: `brand`, `generic`, `product`, `supplier`, `substance`, `drug_form`, and `route`. It preserves source IDs as text, enforces unique identifier indexes across all seven masters, and creates lookup indexes for common name and relationship lookups. It also builds a SQLite FTS5 trigram index (`brand_search`) over brand, product and generic names for fast substring search. The identifier indexes accelerate linked-table joins and fail the import if a future release contains duplicate IDs. It records ZIP/file SHA-256 hashes, import time, and row counts in `import_metadata`.

Brand relationships:
- `brand.generic_identifier` → `generic.identifier`
- `brand.product_identifier` → `product.identifier`
- `brand.supplier_identifier` → `supplier.identifier`

Orphan relationship counts are reported rather than silently discarded. A source release may contain unmatched references; the application must preserve that uncertainty.

## Validation performed against the supplied December 2026 package

| Table | Imported rows |
|---|---:|
| Substance | 3,298 |
| Generic | 10,429 |
| Brand | 94,587 |
| Product | 72,784 |
| Supplier | 8,243 |
| Drug form | 427 |
| Route | 161 |

Relationship diagnostics:
- Brand → Generic unmatched: 96
- Brand → Product unmatched: 0
- Brand → Supplier unmatched: 0
- Generic → Substance unmatched: 0 (all component IDs checked, including multi-substance rows)
- Generic → Drug Form unmatched: 0
- Generic → Route unmatched: 0

Additional source-quality observations:
- All 94,587 BrandMaster rows have licence status `UNKNOWN`.
- 1,107 case-insensitive trimmed brand-name groups have duplicate names; brand-name search must therefore return disambiguating product/generic details rather than assume a name is unique.
- Source last-updated values span 2024-04-18 through 2026-12-14 for brands and 2018-01-31 through 2026-12-11 for generics.
- All brand, generic and supplier names were nonblank in the inspected release.

The 96 unmatched generic references must be surfaced as unresolved source links, not repaired by name matching without a separately reviewed process.

## Important safeguards

- The import is reference data, not a live stock or price feed.
- SupplierMaster does not prove local presence, current contact details, stock, or authorised distributorship.
- Brand license status must be shown exactly as supplied; `UNKNOWN` is not a confirmed licence.
- Do not infer strength, pack size, dosage, prescribing advice, or clinical equivalence from a brand name alone.
- Keep price, MRP, pack size, retailer availability, and local supplier verification in separately sourced evidence records.
- Empty source fields must remain empty / be displayed as “not supplied in source”.
- Do not publish derived source records until attribution and SNOMED CT Affiliate License conditions have been reviewed for the intended deployment.

## Licensing and attribution

See the source package's `License.txt`. The package states CC BY 4.0 terms for the flat-file package, allows redistribution and derivative implementation-related products/services within India, and separately subjects SNOMED CT International Release content to applicable SNOMED CT Affiliate License terms. Brand and trade names remain the property of their respective owners. C-DAC disclaims warranties of accuracy, completeness, and currency.

This repository contains the importer only; it does not contain the source archive or imported database.


## Search index implementation

For queries of three or more characters, the API uses the FTS5 trigram index to identify candidate brand IDs, then joins back to the source tables and retains the existing ranking and identity response. Queries shorter than three characters use the legacy escaped-LIKE path because a trigram index cannot reliably serve them. Existing databases without the FTS table also continue to use the legacy path; re-import the source package to build the new index.

The FTS index is a derived local search structure, not an additional source of medicine facts. It does not normalize strength, pack size, or clinical equivalence. It increases local database storage and should be benchmarked on the intended hosting platform.


The importer pads short source rows to the declared width. It rejects a row containing any non-empty values beyond the declared source header instead of silently truncating unexpected data. FTS5 trigram is optional at import time: if the SQLite build lacks FTS5 or the trigram tokenizer, import completes with `search_index_status=fts5_trigram_unavailable_legacy_search_only`; the API detects the missing table and uses escaped LIKE matching.
