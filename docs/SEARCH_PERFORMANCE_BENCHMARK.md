# Search Performance Benchmark — CDCI Full Dataset

**Purpose:** Compare the current substring-search implementation with an FTS5 trigram candidate index. This is an engineering experiment, not a production performance promise.

## Dataset

The supplied December 2026 NRCeS/C-DAC CDCI flat-file package was imported into a local SQLite database.

| Master | Rows |
|---|---:|
| Brand | 94,587 |
| Product | 72,784 |
| Generic | 10,429 |
| Supplier | 8,243 |
| Substance | 3,298 |
| Drug form | 427 |
| Route | 161 |

Runtime used for the experiment: Python 3.13.5, SQLite 3.46.1. The database used the same source tables, identifier indexes, and relationship/name indexes as the importer. FTS5 trigram was available.

## Method

- Legacy path: escaped `LIKE '%query%'` across brand, product and generic names, with the existing joins, deterministic ranking and result limit.
- Indexed path: FTS5 trigram phrase search across the same three name fields to select candidate brand IDs, followed by the same source-table joins and ranking.
- Seven repeated runs per query; median elapsed time reported.
- Result parity was checked by comparing candidate brand-ID sets from both search paths.

## Results

| Query | Legacy median | Trigram median | Matched IDs |
|---|---:|---:|---:|
| `Safedox` | 341.88 ms | 0.65 ms | 3 |
| `Safedox 200 mg` | 371.77 ms | 3.48 ms | 1 |
| `Dolo` | 367.15 ms | 2.51 ms | 140 |
| `paracetamol` | 343.98 ms | 3.43 ms | 18 |
| `imatinib mesylate` | 344.82 ms | 7.01 ms | 42 |
| `xyznotfound` | 352.26 ms | 0.08 ms | 0 |

The API returns up to the requested limit (20 by default in the benchmark query); the matched-ID count above is the full candidate set before the result limit.

## Storage trade-off

The SQLite file grew from approximately 35 MB without the trigram index to approximately 84.5 MB with it in this local build. The index therefore trades additional disk storage and import time for much faster substring candidate lookup.

## Interpretation and limitations

- The sample candidate-ID sets matched the legacy LIKE implementation for the tested terms, including a no-result term and common multi-word ingredient text.
- The API keeps its existing result ranking, match-basis labels, source identity gaps, and safety caveats.
- Queries shorter than three characters use the legacy LIKE path.
- Databases imported before the trigram-index change also use the legacy path until re-imported.
- These measurements are local and cache/runtime dependent. They do not establish a production SLA or predict latency on an unselected hosting provider.
- FTS5 indexes names only. It does not supply structured strength, pack size, current MRP, live stock, or authorised-distributor evidence.
- No source dataset or generated database was committed to the public repository.


## Additional substring parity check

A separate local check compared legacy escaped-LIKE candidate ID sets with FTS5 trigram candidate ID sets for the six representative benchmark queries plus 114 deterministic samples drawn from actual brand, product and generic source names. No candidate-set mismatches were observed in this 120-query sample. This is useful regression evidence, not a mathematical guarantee for every possible Unicode string or future source release; the API test suite continues to cover representative punctuation, apostrophes, duplicate names and the short-query fallback.
