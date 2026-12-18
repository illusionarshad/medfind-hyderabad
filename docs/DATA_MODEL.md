# MedFind Hyderabad — evidence-first data model

Every search is a research record, not a clinical recommendation.

## Search identity
- query_brand: exact user-entered brand
- query_strength: optional exact strength
- query_pack: optional pack size
- searched_at: ISO-8601 timestamp
- search_location: Hyderabad, Telangana, India

## Product identity (must be exact)
- brand_name
- generic_composition: array of {ingredient, strength, unit}
- dosage_form
- route (only when sourced)
- pack_size
- manufacturer
- marketer
- identifiers: registry IDs / product codes / barcode when available

Do not merge records when strength, formulation, route, or pack differ. Similar spellings are candidates for review, not automatic matches.

## Price evidence
- mrp_amount
- currency (INR)
- pack_basis
- unit_price (calculated only when pack basis is unambiguous)
- price_type: printed_mrp | NPPA_market_price | NPPA_ceiling_price | retailer_listing
- source_name
- source_url
- checked_at
- evidence_note

A retailer price is not the same as printed MRP. NPPA ceiling price is not necessarily the pack's printed MRP. Display them separately.

## Supplier evidence
- supplier_name
- supplier_type: distributor | stockist | wholesaler | retailer
- address
- city / service_area
- phone / email / website (only if publicly listed)
- source_url
- checked_at
- verification_status:
  - manufacturer_confirmed_authorised
  - publicly_listed_authorisation_unconfirmed
  - wholesale_supplier_availability_to_confirm
  - not_identified
- verification_note

Never infer authorisation from a directory listing or a supplier's own uncorroborated claim. Availability is not confirmed unless a current source explicitly says so.

## Field-level provenance
Every factual field must carry:
- value
- source_name
- source_url
- retrieved_at
- confidence: high | medium | low
- verification_state: verified | cross_checked | unverified | conflicting | not_found

A record may contain mixed confidence. Never assign one high-confidence badge to the entire result if key fields remain unverified.

## Alternative brands
An alternative candidate is informational only and requires an exact match on all active ingredients, strength per unit, dosage form, and route where relevant. Display a clear notice that a pharmacist must confirm suitability. Do not rank or recommend substitutions.

## Safety boundary
No dosage instructions, treatment advice, or prescription substitution. The app is a product-information research aid for pharmacy staff. Clinical decisions remain with the pharmacist/prescriber.
