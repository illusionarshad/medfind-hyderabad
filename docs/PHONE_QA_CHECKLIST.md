# MedFind Hyderabad — phone QA checklist

Use the public app: https://illusionarshad.github.io/medfind-hyderabad/

## Before store use
- [ ] Open the app on the store's intended phone/browser.
- [ ] Enter a test brand, strength, dosage form and pack size; confirm the research links include those exact details.
- [ ] Open NPPA and ABDM links and confirm they open separately.
- [ ] Enter a clearly fictional test product in **Capture verified findings**.
- [ ] Add a valid HTTPS source URL and a test price with its price type.
- [ ] Save and confirm the record appears in Saved local records.
- [ ] Refresh the page and confirm the record remains.
- [ ] Export CSV and confirm the file downloads and contains the test row.
- [ ] Delete the test row and confirm it disappears.
- [ ] Use Clear all local records only if you intend to erase every locally stored record.

## Important storage limitation
Evidence is saved in browser local storage on that specific device and browser profile. It is not a shared database, is not automatically backed up, and will not appear on another phone. Export CSV regularly if records need to be retained. Clearing browser site data may erase the records.

## Data quality rules
- Record the exact brand, strength, dosage form and pack basis.
- Enter only source-backed composition, manufacturer, price and supplier facts.
- Distinguish printed pack MRP from NPPA market price, NPPA ceiling price and retailer listing.
- A public stockist listing is not proof of manufacturer-authorised distributorship.
- Do not store patient identifiers, prescriptions or other patient information.
- Alternatives are informational matches only; do not use this app to recommend a medicine substitution.

## Known limitation
The current version prepares external research links and captures evidence manually. It does not yet query the ABDM Drug Registry or NPPA automatically, and it does not confirm live stock or supplier authorisation by itself.
