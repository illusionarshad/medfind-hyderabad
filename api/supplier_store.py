"""Private SQLite persistence for supplier evidence.

This module creates an empty local database only when explicitly called by a
developer. It does not seed supplier records, expose an API, or configure hosting.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_VERSION = 1

_MIGRATION_1 = """
CREATE TABLE suppliers (
    supplier_id TEXT PRIMARY KEY,
    public_name TEXT NOT NULL CHECK(length(trim(public_name)) BETWEEN 1 AND 200),
    legal_name TEXT CHECK(legal_name IS NULL OR length(legal_name) <= 200),
    address TEXT CHECK(address IS NULL OR length(address) <= 500),
    public_phone TEXT CHECK(public_phone IS NULL OR length(public_phone) <= 40),
    public_email TEXT CHECK(public_email IS NULL OR length(public_email) <= 200),
    website TEXT,
    source_status TEXT NOT NULL DEFAULT 'not_checked'
        CHECK(source_status IN ('not_checked','publicly_listed','not_found')),
    current_review_status TEXT NOT NULL DEFAULT 'not_reviewed'
        CHECK(current_review_status IN ('not_reviewed','in_review','reviewed','on_hold')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(supplier_id, public_name)
);

CREATE TABLE evidence_artifacts (
    evidence_id TEXT PRIMARY KEY,
    supplier_id TEXT NOT NULL,
    evidence_type TEXT NOT NULL CHECK(evidence_type IN (
        'business_website','business_registry','odls_result',
        'manufacturer_confirmation','availability_confirmation',
        'regulatory_notice','invoice_or_transaction_document','other'
    )),
    source_name TEXT NOT NULL CHECK(length(trim(source_name)) BETWEEN 1 AND 200),
    source_url TEXT,
    source_reference TEXT,
    captured_at TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    checked_at TEXT NOT NULL,
    reviewer_id TEXT NOT NULL,
    exact_entity_match TEXT NOT NULL DEFAULT 'not_assessed'
        CHECK(exact_entity_match IN ('not_assessed','matched','mismatch')),
    evidence_summary TEXT NOT NULL,
    content_sha256 TEXT CHECK(content_sha256 IS NULL OR
        (length(content_sha256)=64 AND content_sha256 NOT GLOB '*[^0-9a-fA-F]*')),
    supersedes_evidence_id TEXT,
    UNIQUE(evidence_id, supplier_id),
    FOREIGN KEY(supplier_id) REFERENCES suppliers(supplier_id),
    FOREIGN KEY(supersedes_evidence_id, supplier_id)
        REFERENCES evidence_artifacts(evidence_id, supplier_id)
);
CREATE UNIQUE INDEX ux_evidence_supplier_hash
    ON evidence_artifacts(supplier_id, content_sha256)
    WHERE content_sha256 IS NOT NULL;

CREATE TABLE odls_licence_checks (
    check_id TEXT PRIMARY KEY,
    supplier_id TEXT NOT NULL,
    evidence_id TEXT NOT NULL,
    portal_name TEXT NOT NULL CHECK(portal_name='Telangana ODLS Third-Party Verification'),
    licence_type TEXT NOT NULL,
    licence_number TEXT NOT NULL,
    returned_legal_name TEXT NOT NULL,
    returned_premises_address TEXT NOT NULL,
    identity_match TEXT NOT NULL CHECK(identity_match IN ('matched','mismatch','inconclusive')),
    result_status TEXT NOT NULL CHECK(result_status IN ('active','expired','cancelled','not_found','other')),
    checked_at TEXT NOT NULL,
    valid_from TEXT,
    valid_until TEXT,
    reviewer_id TEXT NOT NULL,
    notes TEXT,
    FOREIGN KEY(supplier_id) REFERENCES suppliers(supplier_id),
    FOREIGN KEY(evidence_id, supplier_id)
        REFERENCES evidence_artifacts(evidence_id, supplier_id),
    CHECK(valid_from IS NULL OR valid_until IS NULL OR valid_until >= valid_from),
    CHECK(result_status != 'active' OR identity_match = 'matched')
);

CREATE TABLE manufacturer_authorisations (
    authorisation_id TEXT PRIMARY KEY,
    supplier_id TEXT NOT NULL,
    evidence_id TEXT NOT NULL,
    manufacturer_legal_name TEXT NOT NULL,
    supplier_legal_name TEXT NOT NULL,
    product_scope_json TEXT NOT NULL,
    territory TEXT NOT NULL,
    confirmation_channel TEXT NOT NULL CHECK(confirmation_channel IN (
        'manufacturer_official_email','manufacturer_official_portal','manufacturer_letter'
    )),
    status TEXT NOT NULL CHECK(status IN ('confirmed','not_confirmed','denied','expired')),
    confirmed_at TEXT NOT NULL,
    valid_from TEXT,
    valid_until TEXT,
    reviewer_id TEXT NOT NULL,
    FOREIGN KEY(supplier_id) REFERENCES suppliers(supplier_id),
    FOREIGN KEY(evidence_id, supplier_id)
        REFERENCES evidence_artifacts(evidence_id, supplier_id),
    CHECK(valid_from IS NULL OR valid_until IS NULL OR valid_until >= valid_from)
);

CREATE TABLE product_availability_checks (
    availability_id TEXT PRIMARY KEY,
    supplier_id TEXT NOT NULL,
    evidence_id TEXT NOT NULL,
    brand_name TEXT NOT NULL,
    strength TEXT NOT NULL,
    dosage_form TEXT NOT NULL,
    pack_size TEXT NOT NULL,
    quantity_confirmed TEXT NOT NULL,
    availability TEXT NOT NULL CHECK(availability IN ('available','not_available','back_order','unknown')),
    confirmed_at TEXT NOT NULL,
    confirmation_channel TEXT NOT NULL CHECK(confirmation_channel IN (
        'supplier_official_email','supplier_official_portal','supplier_document','recorded_business_call'
    )),
    reviewer_id TEXT NOT NULL,
    validity_minutes INTEGER NOT NULL DEFAULT 60 CHECK(validity_minutes BETWEEN 1 AND 10080),
    FOREIGN KEY(supplier_id) REFERENCES suppliers(supplier_id),
    FOREIGN KEY(evidence_id, supplier_id)
        REFERENCES evidence_artifacts(evidence_id, supplier_id)
);

CREATE TABLE regulatory_events (
    event_id TEXT PRIMARY KEY,
    supplier_id TEXT NOT NULL,
    evidence_id TEXT NOT NULL,
    issuing_authority TEXT NOT NULL,
    notice_reference TEXT NOT NULL,
    notice_date TEXT NOT NULL,
    event_type TEXT NOT NULL CHECK(event_type IN (
        'inspection','seizure','recall','suspension','prosecution','court_finding','other'
    )),
    factual_summary TEXT NOT NULL,
    legal_outcome TEXT NOT NULL DEFAULT 'not_stated'
        CHECK(legal_outcome IN ('not_stated','investigation_pending','proceedings_pending','final_finding','cleared')),
    checked_at TEXT NOT NULL,
    reviewer_id TEXT NOT NULL,
    supersedes_event_id TEXT,
    UNIQUE(event_id, supplier_id),
    FOREIGN KEY(supplier_id) REFERENCES suppliers(supplier_id),
    FOREIGN KEY(evidence_id, supplier_id)
        REFERENCES evidence_artifacts(evidence_id, supplier_id),
    FOREIGN KEY(supersedes_event_id, supplier_id)
        REFERENCES regulatory_events(event_id, supplier_id)
);

CREATE TABLE supplier_audit_events (
    audit_id TEXT PRIMARY KEY,
    supplier_id TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL CHECK(action IN (
        'supplier_created','supplier_updated','evidence_added','evidence_superseded',
        'licence_checked','authorisation_checked','availability_checked',
        'regulatory_flag_added','review_status_changed'
    )),
    record_type TEXT NOT NULL CHECK(record_type IN (
        'supplier','evidence','odls_check','authorisation','availability','regulatory_event'
    )),
    record_id TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    change_summary TEXT NOT NULL,
    previous_record_id TEXT,
    FOREIGN KEY(supplier_id) REFERENCES suppliers(supplier_id)
);

CREATE INDEX idx_evidence_supplier_checked
    ON evidence_artifacts(supplier_id, checked_at DESC);
CREATE INDEX idx_odls_supplier_checked
    ON odls_licence_checks(supplier_id, checked_at DESC);
CREATE INDEX idx_authorisation_supplier
    ON manufacturer_authorisations(supplier_id, status, valid_until);
CREATE INDEX idx_availability_supplier_time
    ON product_availability_checks(supplier_id, confirmed_at DESC);
CREATE INDEX idx_regulatory_supplier_date
    ON regulatory_events(supplier_id, notice_date DESC);
CREATE INDEX idx_audit_supplier_time
    ON supplier_audit_events(supplier_id, occurred_at DESC);

-- Evidence and audit records are append-only. Corrections use superseding rows.
CREATE TRIGGER evidence_no_update BEFORE UPDATE ON evidence_artifacts
BEGIN SELECT RAISE(ABORT, 'evidence artifacts are immutable; add a superseding record'); END;
CREATE TRIGGER evidence_no_delete BEFORE DELETE ON evidence_artifacts
BEGIN SELECT RAISE(ABORT, 'evidence artifacts are immutable'); END;
CREATE TRIGGER audit_no_update BEFORE UPDATE ON supplier_audit_events
BEGIN SELECT RAISE(ABORT, 'audit events are immutable'); END;
CREATE TRIGGER audit_no_delete BEFORE DELETE ON supplier_audit_events
BEGIN SELECT RAISE(ABORT, 'audit events are immutable'); END;
CREATE TRIGGER regulatory_no_update BEFORE UPDATE ON regulatory_events
BEGIN SELECT RAISE(ABORT, 'regulatory events are immutable; add a superseding event'); END;
CREATE TRIGGER regulatory_no_delete BEFORE DELETE ON regulatory_events
BEGIN SELECT RAISE(ABORT, 'regulatory events are immutable'); END;

INSERT INTO schema_migrations(version, applied_at)
VALUES (1, strftime('%Y-%m-%dT%H:%M:%fZ','now'));
"""


def connect_database(path: str | Path) -> sqlite3.Connection:
    """Open a private supplier DB with foreign-key enforcement enabled."""
    database_path = Path(path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    connection.execute("PRAGMA busy_timeout=5000")
    return connection


def migrate(connection: sqlite3.Connection) -> int:
    """Apply ordered schema migrations; safe to call repeatedly."""
    connection.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations "
        "(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)"
    )
    current = connection.execute(
        "SELECT COALESCE(MAX(version), 0) FROM schema_migrations"
    ).fetchone()[0]
    if current > SCHEMA_VERSION:
        raise RuntimeError(
            f"Database schema version {current} is newer than supported {SCHEMA_VERSION}"
        )
    if current < 1:
        try:
            connection.executescript("BEGIN IMMEDIATE;\n" + _MIGRATION_1 + "\nCOMMIT;")
        except Exception:
            if connection.in_transaction:
                connection.rollback()
            raise
    return SCHEMA_VERSION


def initialize_database(path: str | Path) -> None:
    """Create/migrate an empty private database; never import or seed supplier data."""
    connection = connect_database(path)
    try:
        migrate(connection)
        connection.commit()
    finally:
        connection.close()
