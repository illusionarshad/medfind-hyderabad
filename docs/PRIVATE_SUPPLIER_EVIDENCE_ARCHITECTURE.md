# MedFind Hyderabad — private supplier evidence architecture

**Status:** Design and validation models only. No supplier evidence database, public API, upload endpoint or hosted service has been created.

## 1. Boundary

Supplier/compliance evidence is a separate domain from CDCI and DISB medicine reference identity.

- CDCI/DISB identify source medicine records; they do not establish a Hyderabad distributor, current price, authorisation or stock.
- A public supplier listing is not proof of legal identity or a valid Telangana drug licence.
- An ODLS licence result does not prove manufacturer authorisation or availability of a particular medicine.
- Manufacturer authorisation is scoped to the exact supplier legal entity, manufacturer, products, territory and validity period.
- Availability is a time-bound confirmation for an exact brand, strength, dosage form, pack size and quantity.
- Regulatory intelligence is a separate, source-backed timeline. An allegation, seizure or investigation must not be rewritten as a conviction or final finding.

No patient data, prescription information or PHI belongs in this store.

## 2. Normalized record groups

| Record group | Primary key | Purpose |
|---|---|---|
| Supplier entity | supplier_id | Public name, legal name, business address and public business contact details |
| Evidence artifact | evidence_id | Source URL/reference, capture/observation/check timestamps, reviewer, entity-match result, summary and optional SHA-256 |
| ODLS licence check | check_id | Licence type/number, returned legal name and premises, exact identity match, result and validity period |
| Manufacturer authorisation | authorisation_id | Manufacturer and supplier legal names, exact product scope, territory, channel and validity |
| Product availability | availability_id | Exact brand/strength/form/pack, quantity, availability status, confirmation time and channel |
| Regulatory event | event_id | Issuing authority, notice reference/date, event type, factual summary and legal-outcome status |
| Audit event | audit_id | Actor, action, affected record, timestamp and change summary |

The Pydantic models in `api/supplier_evidence_models.py` validate individual records. They are not a database or a complete relational integrity layer. Foreign-key checks, uniqueness, transactionality and immutable audit storage remain persistence-layer requirements.

## 3. Evidence lifecycle

1. **Lead capture:** Create supplier entity from a public business source. Status remains `not_reviewed` / `not_checked`.
2. **Entity resolution:** Compare public name, exact legal name and premises against official records. Record `matched`, `mismatch` or `inconclusive`; do not silently merge similar names.
3. **ODLS check:** A human reviewer uses Telangana ODLS Third-Party Verification, records the selected licence type, licence number, returned legal name/address, result, check timestamp and evidence artifact. If no result or no exact entity match, do not mark active/verified.
4. **Manufacturer authorisation:** Obtain confirmation from the manufacturer's official channel. Record supplier legal name, product scope, territory, confirmation channel and validity. A supplier's own claim is insufficient.
5. **Availability:** Record only a supplier confirmation for an exact brand, strength, dosage form, pack size and quantity. Apply an expiry/recheck window; do not display stale evidence as live stock.
6. **Regulatory review:** Add notices as dated events. Preserve the original source and distinguish investigation, proceedings, final finding and clearance.
7. **Audit:** Every status change or evidence supersession records actor, time, affected record and reason. Corrections supersede earlier evidence; they do not silently erase history.

## 4. Telangana ODLS operating rule

The Telangana DCA's Press Note No. 31/DCA/2025 (05 March 2025) states that retail pharmacies must verify the genuineness of a wholesaler/distributor licence on ODLS before purchase, and wholesalers must verify the receiving retail pharmacy's licence before supply.

- Official portal: https://odls.telangana.gov.in/ThirdPartypublicview.aspx
- Official DCA press note: https://dca.telangana.gov.in/openfile.php?f=330

The portal's Third Party Verification page currently presents a licence-type selector and name field. The application must not automate around CAPTCHA, authentication, or other access controls. If the human-accessible result cannot be obtained or interpreted, leave the check as pending/not checked and request a reviewer-provided result.

An ODLS result is evidence of the licence record returned by the portal at the recorded time. It is not a guarantee of product quality, manufacturer authorisation, current stock or future licence status.

## 5. Status presentation rules

Never collapse all dimensions into a single green “Verified” badge.

| Evidence dimension | Permitted user-facing wording |
|---|---|
| Public website/listing | Publicly listed; not independently verified |
| Legal entity | Matched to official record / mismatch / not checked |
| ODLS licence | Active on ODLS as checked at [timestamp] / expired / cancelled / not found / not checked |
| Manufacturer authorisation | Manufacturer-confirmed for [scope/territory] until [date] / not confirmed |
| Product availability | Supplier confirmed [quantity] at [timestamp] for exact pack / not available at that time / not checked |
| Regulatory intelligence | Notice found; investigation/proceedings/final finding as stated by source |
| Contact | Website checked / contact reached / unreachable |

“No flag found in checked sources” must include the sources and date range checked. It must not be described as a clean record.

## 6. Privacy and security controls before persistence

- Keep the supplier store separate from the public GitHub repository and public Pages app.
- Do not commit source screenshots, licence scans, invoices, private correspondence, API keys or a supplier database.
- Store only business contact information and compliance evidence necessary for the stated workflow.
- Restrict access by role; log reads/exports of sensitive evidence where appropriate.
- Encrypt storage and backups; define retention and deletion rules before collecting documents.
- Redact personal mobile numbers, personal email addresses, signatures and unrelated personal identifiers from uploaded evidence where they are not needed.
- Never accept patient identifiers, prescription data or PHI.
- Do not expose reviewer IDs publicly; use internal identifiers.
- No public write endpoint. Any later API must have authentication, authorisation, rate limits, validation, audit logging and a privacy review.

## 7. Persistence decision

Do not choose or provision a cloud database yet. For the next implementation stage, first review the normalized models and add persistence only after deciding:
- whether the store is single-user or multi-reviewer;
- whether evidence files must be retained or only source references and hashes;
- who can view, add, amend and export supplier records;
- retention, backup and deletion requirements.

A separate private SQLite database can support a single-reviewer prototype; a managed private PostgreSQL service is more appropriate if multi-user access, concurrent review or role-based permissions become necessary. Neither is provisioned by this change.

## 8. Test and acceptance gates

- Positive licence claims require an ODLS result and exact legal-entity match.
- Authorisation is scoped to manufacturer, legal supplier, product list, territory and dates.
- Availability requires exact pack identity, quantity and a timestamp.
- Regulatory event records preserve the distinction between investigation and final legal outcome.
- All evidence records have timezone-aware timestamps and reviewer attribution.
- Unknown fields are rejected; no implicit `verified=True` field exists.
- No patient/PHI fields are defined.
- No data is publicly deployed or persisted by these models.


## 9. SQLite schema prototype

A development-only schema implementation now exists in `api/supplier_store.py`. It creates a new private SQLite database only when explicitly invoked by application code or tests; it does not create a database at import time, seed public supplier leads, or expose an endpoint.

Schema version 1 contains supplier, evidence, ODLS check, manufacturer authorisation, product availability, regulatory event, audit event and migration tables. It enforces foreign keys, same-supplier evidence references, controlled status values, active-licence identity matching, and append-only evidence/audit/regulatory records. Evidence corrections use superseding records rather than rewriting history.

The schema stores product authorisation scope as JSON text at this stage; application-level validation remains responsible for the structure. A future production migration may normalize product scope into a child table if product-level query requirements justify it. Availability quantity is stored as decimal text to avoid binary floating-point loss.

Tests cover migration idempotency, foreign keys, cross-supplier reference rejection, duplicate evidence hashes, active ODLS identity matching, append-only records, controlled statuses, newer-schema rejection and the absence of seeded supplier contacts. These tests do not constitute a security audit or production readiness approval.


## 10. Deterministic internal review queue

A read-only queue builder is available in `api/supplier_review_queue.py`. It derives tasks for unreviewed/on-hold supplier profiles, missing or stale ODLS checks, mismatched/expired licence results, expiring manufacturer authorisations, stale exact-pack availability confirmations and overdue follow-up on pending regulatory events.

The queue requires an explicit timezone-aware `as_of` timestamp, making tests deterministic and preventing hidden dependence on a server clock. Its configurable ODLS review age and expiry horizon are internal operational settings only; they are not statutory renewal periods and do not alter evidence status. Queue generation never updates supplier records or converts missing evidence into a negative or positive claim.

The queue is currently a library function with tests, not a public endpoint or dashboard. It has no automated ODLS access and no scheduled polling.

## 11. Transactional evidence intake and review decisions

`api/supplier_review_service.py` adds two internal service functions; neither is exposed as an HTTP route.

- Evidence intake accepts a validated evidence model only when the supplier exists and at least one source URL/reference is supplied. It rejects cross-supplier or duplicate supersession, and stores metadata, summary and optional SHA-256 only. It does not store file blobs or screenshots.
- Evidence supersession appends a new evidence row and retains the earlier row unchanged. A previous evidence record can have only one direct successor in this prototype.
- Review-status changes enforce the explicit workflow: `not_reviewed -> in_review/on_hold`, `in_review -> reviewed/on_hold`, `reviewed -> in_review/on_hold`, and `on_hold -> in_review`.
- Every status change requires a nonblank reviewer, timezone-aware timestamp, nonblank reason and audit ID. The supplier update and audit insert occur in one SQLite transaction; failure of either rolls back both.
- Evidence insertion and its audit event are likewise atomic. The service changes only workflow status; it never infers ODLS validity, manufacturer authorisation, product availability or regulatory outcome.

Tests cover every allowed transition, rejected transitions, missing reviewer reason/source, timezone enforcement, same-supplier supersession, immutable history and rollback when audit insertion fails. These are service-level tests, not a security review or production-readiness sign-off.


## 12. Supplier lead intake service

`create_supplier()` in `api/supplier_review_service.py` now creates a validated supplier lead and its `supplier_created` audit event in one transaction. It preserves the supplied public-listing state and workflow status; creation does not infer legal identity, ODLS licence status, manufacturer authorisation or stock. Duplicate supplier IDs are rejected, and an audit-write failure rolls back the supplier row. The service remains internal, with no HTTP endpoint or populated live supplier database.

## 13. Supplier profile updates

`update_supplier()` now supports audited changes to public supplier profile fields. It requires the timestamp of the version the reviewer actually loaded and rejects stale updates using an optimistic compare-and-set guard. Profile changes and the `supplier_updated` audit record are committed atomically; an audit failure rolls the profile change back. The original creation timestamp is preserved. The operation does not change or imply licence, manufacturer-authorisation, product-availability or regulatory status. This remains an internal service function, not a public write endpoint.
