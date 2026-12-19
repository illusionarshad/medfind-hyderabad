# MedFind Hyderabad — project status

**Last implementation review:** 19 December 2026

## Current state

The project now has two distinct experiences:

1. **Public GitHub Pages research workspace:** a static evidence notebook with research-link preparation and browser-local evidence capture/export. It does not access the private medicine database.
2. **Zero-cost local medicine search:** a separate FastAPI + SQLite application for one Windows computer. It is designed to run on loopback only, with a local UI at `http://127.0.0.1:8765/`. The source database stays in an ignored private folder and is never uploaded to GitHub Pages.

A double-click Windows launcher, `START_MEDFIND_WINDOWS.bat`, creates a Python virtual environment, installs the API dependencies, imports the official CDCI package into a private local database and starts the local search UI. Python 3.11 is expected. The first setup requires internet access to install dependencies and a copy of the official CDCI ZIP.

## Completed technical work

- Official CDCI Flat Files and DISB v1.26 archives were obtained and inspected locally.
- CDCI import pipeline validated all seven masters, row widths, headers, identifier uniqueness and source relationship diagnostics.
- Full CDCI dataset imported into a local SQLite database and benchmarked; the database and archives were not committed to GitHub.
- Read-only FastAPI reference search supports FTS5 trigram acceleration with legacy LIKE fallback.
- DISB v1.26 endpoints were smoke-tested locally. CDCI-to-DISB medicine/generic identifier cross-reference logic is implemented and tested with mocked upstream responses.
- Price evidence validation distinguishes printed pack MRP, NPPA price evidence and retailer listing prices.
- Private supplier evidence schema, validation models, immutable evidence/audit storage, transactional lead creation, audited profile updates, review status transitions and deterministic review queue are implemented as internal service building blocks.
- Supplier leads and their licence, authorisation, availability and regulatory status are not populated or certified by these code modules. Public supplier research leads remain separate from verification claims.
- Local-only search mode accepts requests only when explicitly enabled and the actual peer IP is loopback. The Windows launcher binds the service to `127.0.0.1`.
- Automated GitHub Actions validation: **131 passing tests**, one non-blocking dependency deprecation warning. The Windows setup script is also compiled in CI.

## Important limitations

- The CDCI reference source does not provide a separately structured strength field or pack size for every record; MedFind does not infer them.
- The inspected release reports `UNKNOWN` for all BrandMaster licence statuses.
- No current MRP, retailer price, live stock, Hyderabad distributor availability or manufacturer-authorisation proof is returned by CDCI/DISB.
- The local app currently implements medicine-reference search. It is not a complete private supplier-review interface.
- The public GitHub Pages app is not connected to the local database and cannot search it remotely.
- No public API or cloud hosting has been deployed.
- SNOMED CT Affiliate License and attribution conditions must be reviewed before redistributing any source-derived content. The private database must remain outside the public repository.

## Owner action needed for real-device validation

The only remaining immediate user action is to download/extract the repository ZIP, keep the official CDCI ZIP in Downloads (or select it when prompted), and double-click `START_MEDFIND_WINDOWS.bat`. This is required to validate Windows-specific installation and browser behavior on the owner's actual computer. No terminal commands are required.

See [zero-cost local install guide](docs/ZERO_COST_LOCAL_INSTALL.md).

## Live links

- Public research workspace: https://illusionarshad.github.io/medfind-hyderabad/
- GitHub repository: https://github.com/illusionarshad/medfind-hyderabad
