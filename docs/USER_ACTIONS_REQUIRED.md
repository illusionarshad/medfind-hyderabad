# MedFind Hyderabad — actions requiring repository owner

The zero-cost local medicine-search implementation is ready for first Windows-device validation. No paid hosting or API subscription is required.

## 1. Run the local Windows app once

1. Download the repository ZIP: https://github.com/illusionarshad/medfind-hyderabad/archive/refs/heads/main.zip
2. Extract it to a normal folder (not inside the ZIP preview).
3. Keep the official `CommonDrugCodesForIndia_FlatFilePackage.zip` in Downloads. If it is elsewhere, the launcher will open a file picker.
4. Double-click `START_MEDFIND_WINDOWS.bat`.
5. Keep the command window open while testing. The browser should open to `http://127.0.0.1:8765/`.
6. Test a known brand query, for example `Safedox 200 mg`, and report any error or screenshot of the result.

The launcher creates the local Python environment and imports the CDCI database on first run. It may take several minutes. Later starts reuse the local database. Close the command window to stop the service.

## 2. What not to do

- Do not upload the CDCI ZIP, SQLite database, DISB JAR or index files to the public GitHub repository.
- Do not expose port 8765 to the internet or change the bind address from `127.0.0.1`.
- Do not share API keys, passwords, OTPs or patient information in chat.
- Do not treat source text matches as clinical substitution recommendations or supplier verification.

## Why this is the only current blocker

The code and CI checks can validate the application structure and local API behavior, but they cannot confirm Windows file selection, local dependency installation, antivirus behavior, browser opening or actual database import on the owner's device. That final check requires the owner's Windows computer.
