# Zero-cost local MedFind setup (Windows)

**Purpose:** Run the medicine reference search on one Windows computer without paid hosting, a public API, or a browser-embedded API key.

## What is included

- `START_MEDFIND_WINDOWS.bat` — double-click launcher.
- `tools/windows_setup.py` — creates a local Python environment, installs the open-source API dependencies, imports the CDCI ZIP into a private local database, starts the service and opens the browser.
- `local_app/index.html` — mobile-friendly search interface served from the local API.
- `api/medfind_api.py` — loopback-only mode. In this mode, unauthenticated search is accepted only from a literal loopback IP address and only when `MEDFIND_LOCAL_ONLY=1` is set. The launcher binds Uvicorn to `127.0.0.1`; it does not bind to the LAN or public internet.

## First-time setup

1. Download the repository ZIP from the green **Code** menu on the [GitHub repository](https://github.com/illusionarshad/medfind-hyderabad), then extract it to a normal folder such as Documents. Do not run the batch file from inside the ZIP preview.
2. Keep the official `CommonDrugCodesForIndia_FlatFilePackage.zip` in your Windows Downloads folder. If the launcher cannot find it, it opens a file picker.
3. Double-click `START_MEDFIND_WINDOWS.bat`.
4. The launcher creates a local Python virtual environment, installs dependencies, imports the source ZIP once, then opens the local app in your browser.
5. Keep the black command window open while using MedFind. Close it to stop the local service.

Python 3.11 is recommended. The launcher uses the Windows Python launcher command `py -3.11`. No terminal commands need to be typed manually.

## Where files are stored

- Private database: `private-data/medfind_cdci.sqlite`
- Local Python environment: `.venv/`
- Both paths are ignored by Git and must not be uploaded to the public repository.
- The source ZIP is read from Downloads or the location selected in the file picker. The setup script does not copy it into the public repository.

The importer is atomic: if an import fails, it does not replace a previously completed database. If a database already exists, the launcher reuses it rather than importing again. To refresh a dataset, stop MedFind, back up the private database, and remove the local database file before starting again with a newer official source package.

## Local security boundary

- The service binds only to `127.0.0.1:8765`.
- Local mode is explicitly enabled by the launcher. Search is allowed without a browser-visible API key only when the actual TCP peer address is a loopback IP.
- The local search page is also served only to loopback clients.
- The public GitHub Pages app does not gain access to this private local database.
- Do not change the bind address to `0.0.0.0`, expose port 8765 through router forwarding, or share the database file.
- The local mode is designed for one trusted computer, not multiple staff members or a networked pharmacy deployment.

## What search provides — and does not provide

The search returns CDCI brand/product/generic source names, linked substance names, dosage-form and route references, source supplier name, source licence status and source update dates. It preserves duplicate brand records and labels text-match basis.

It does not create structured strength or pack-size values where the source has none. It does not provide current MRP, NPPA price, retailer price, live stock, Hyderabad distributor contacts, or manufacturer-authorisation confirmation. Those need separate, dated evidence. A text match is not a clinical-equivalence or substitution recommendation.

## Licensing and responsible use

The official package has separate conditions for SNOMED CT content and brand/trade names. Review the included `License.txt` and applicable terms before using, sharing, copying, or redistributing source-derived content. This setup is intended to keep the working database local; it does not grant redistribution rights. Never upload the database or source ZIP to the public GitHub repository.

Do not enter patient names, contact details, prescriptions, diagnoses, or other protected health information. For clinical questions, refer to a qualified pharmacist.

## Troubleshooting

- **Python launcher not found:** install Python 3.11 for Windows and enable the Python Launcher, then run the batch file again.
- **Source ZIP not found:** choose the official CDCI Flat Files ZIP in the file picker; do not select the DISB ZIP.
- **Port 8765 is already in use:** close any older MedFind command window and retry.
- **Browser says the service is unavailable:** confirm the command window is still open; if startup failed, read the error shown there.
- **Dependency installation fails:** internet access is needed for the first dependency installation. No paid account is required.
- **Search returns no text matches:** try the generic name or another source spelling. Zero text matches do not prove that a product does not exist.
