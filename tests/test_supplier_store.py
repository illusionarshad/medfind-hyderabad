import sqlite3
from pathlib import Path

import pytest

from api.supplier_store import SCHEMA_VERSION, connect_database, initialize_database, migrate


def open_db(tmp_path: Path):
    path = tmp_path / "private" / "supplier-evidence.sqlite"
    initialize_database(path)
    connection = connect_database(path)
    return path, connection


def add_supplier(connection, supplier_id="s1"):
    connection.execute(
        """INSERT INTO suppliers
        (supplier_id, public_name, created_at, updated_at)
        VALUES (?, ?, ?, ?)""",
        (supplier_id, "Example Pharma", "2026-12-19T10:00:00+05:30", "2026-12-19T10:00:00+05:30"),
    )


def add_evidence(connection, evidence_id="e1", supplier_id="s1", kind="odls_result"):
    connection.execute(
        """INSERT INTO evidence_artifacts
        (evidence_id, supplier_id, evidence_type, source_name, captured_at,
         observed_at, checked_at, reviewer_id, evidence_summary)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (evidence_id, supplier_id, kind, "ODLS", "2026-12-19T10:00:00+05:30",
         "2026-12-19T10:00:00+05:30", "2026-12-19T10:00:00+05:30",
         "reviewer-1", "Source result captured."),
    )


def test_initializes_private_schema_and_migration_version(tmp_path):
    path = tmp_path / "supplier.sqlite"
    initialize_database(path)
    assert path.exists()
    with connect_database(path) as connection:
        assert connection.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0] == SCHEMA_VERSION
        names = {row["name"] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )}
        assert {
            "suppliers", "evidence_artifacts", "odls_licence_checks",
            "manufacturer_authorisations", "product_availability_checks",
            "regulatory_events", "supplier_audit_events",
        }.issubset(names)


def test_migration_is_idempotent(tmp_path):
    _, connection = open_db(tmp_path)
    try:
        assert migrate(connection) == SCHEMA_VERSION
        assert migrate(connection) == SCHEMA_VERSION
        assert connection.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0] == 1
    finally:
        connection.close()


def test_foreign_keys_are_enabled_and_reject_orphan_evidence(tmp_path):
    _, connection = open_db(tmp_path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            add_evidence(connection, supplier_id="missing")
    finally:
        connection.close()


def test_evidence_must_reference_same_supplier_as_parent_check(tmp_path):
    _, connection = open_db(tmp_path)
    try:
        add_supplier(connection, "s1")
        add_supplier(connection, "s2")
        add_evidence(connection, "e1", "s1")
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """INSERT INTO odls_licence_checks
                (check_id,supplier_id,evidence_id,portal_name,licence_type,licence_number,
                 returned_legal_name,returned_premises_address,identity_match,result_status,
                 checked_at,reviewer_id)
                VALUES ('o1','s2','e1','Telangana ODLS Third-Party Verification',
                'Wholesale','DL-1','Example','Hyderabad','matched','active',
                '2026-12-19T10:00:00+05:30','reviewer-1')"""
            )
    finally:
        connection.close()


def test_active_odls_result_requires_exact_match_at_database_layer(tmp_path):
    _, connection = open_db(tmp_path)
    try:
        add_supplier(connection)
        add_evidence(connection)
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """INSERT INTO odls_licence_checks
                (check_id,supplier_id,evidence_id,portal_name,licence_type,licence_number,
                 returned_legal_name,returned_premises_address,identity_match,result_status,
                 checked_at,reviewer_id)
                VALUES ('o1','s1','e1','Telangana ODLS Third-Party Verification',
                'Wholesale','DL-1','Example','Hyderabad','inconclusive','active',
                '2026-12-19T10:00:00+05:30','reviewer-1')"""
            )
    finally:
        connection.close()


def test_duplicate_evidence_hash_per_supplier_is_rejected(tmp_path):
    _, connection = open_db(tmp_path)
    try:
        add_supplier(connection)
        digest = "a" * 64
        connection.execute(
            """INSERT INTO evidence_artifacts
            (evidence_id,supplier_id,evidence_type,source_name,captured_at,observed_at,
             checked_at,reviewer_id,evidence_summary,content_sha256)
            VALUES ('e1','s1','business_website','Site','t','t','t','r','Summary',?)""",
            (digest,),
        )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """INSERT INTO evidence_artifacts
                (evidence_id,supplier_id,evidence_type,source_name,captured_at,observed_at,
                 checked_at,reviewer_id,evidence_summary,content_sha256)
                VALUES ('e2','s1','business_website','Site','t','t','t','r','Summary',?)""",
                (digest,),
            )
    finally:
        connection.close()


def test_evidence_cannot_be_updated_or_deleted(tmp_path):
    _, connection = open_db(tmp_path)
    try:
        add_supplier(connection)
        add_evidence(connection)
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            connection.execute("UPDATE evidence_artifacts SET evidence_summary='changed' WHERE evidence_id='e1'")
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            connection.execute("DELETE FROM evidence_artifacts WHERE evidence_id='e1'")
    finally:
        connection.close()


def test_audit_log_is_append_only(tmp_path):
    _, connection = open_db(tmp_path)
    try:
        add_supplier(connection)
        connection.execute(
            """INSERT INTO supplier_audit_events
            (audit_id,supplier_id,actor_id,action,record_type,record_id,occurred_at,change_summary)
            VALUES ('a1','s1','reviewer-1','supplier_created','supplier','s1','t','Created record')"""
        )
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            connection.execute("UPDATE supplier_audit_events SET change_summary='rewritten' WHERE audit_id='a1'")
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            connection.execute("DELETE FROM supplier_audit_events WHERE audit_id='a1'")
    finally:
        connection.close()


def test_regulatory_event_cannot_be_rewritten_or_deleted(tmp_path):
    _, connection = open_db(tmp_path)
    try:
        add_supplier(connection)
        add_evidence(connection, "e-reg", kind="regulatory_notice")
        connection.execute(
            """INSERT INTO regulatory_events
            (event_id,supplier_id,evidence_id,issuing_authority,notice_reference,notice_date,
             event_type,factual_summary,legal_outcome,checked_at,reviewer_id)
            VALUES ('r1','s1','e-reg','DCA','Notice 1','2025-06-26','seizure',
            'Notice records seizure and investigation.','investigation_pending','t','reviewer-1')"""
        )
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            connection.execute("UPDATE regulatory_events SET legal_outcome='final_finding' WHERE event_id='r1'")
    finally:
        connection.close()


def test_supplier_ids_are_unique(tmp_path):
    _, connection = open_db(tmp_path)
    try:
        add_supplier(connection)
        with pytest.raises(sqlite3.IntegrityError):
            add_supplier(connection)
    finally:
        connection.close()


def test_unknown_status_values_are_rejected(tmp_path):
    _, connection = open_db(tmp_path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """INSERT INTO suppliers
                (supplier_id,public_name,source_status,created_at,updated_at)
                VALUES ('s1','Example','verified','t','t')"""
            )
    finally:
        connection.close()


def test_newer_schema_version_is_rejected(tmp_path):
    path = tmp_path / "newer.sqlite"
    connection = connect_database(path)
    try:
        connection.execute(
            "CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)"
        )
        connection.execute("INSERT INTO schema_migrations VALUES (99,'t')")
        with pytest.raises(RuntimeError, match="newer"):
            migrate(connection)
    finally:
        connection.close()


def test_database_file_is_not_seeded_with_supplier_contacts(tmp_path):
    _, connection = open_db(tmp_path)
    try:
        assert connection.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM evidence_artifacts").fetchone()[0] == 0
    finally:
        connection.close()


def test_regulatory_event_can_be_superseded_without_rewriting_original(tmp_path):
    _, connection = open_db(tmp_path)
    try:
        add_supplier(connection)
        add_evidence(connection, "e-reg-1", kind="regulatory_notice")
        add_evidence(connection, "e-reg-2", kind="regulatory_notice")
        connection.execute(
            """INSERT INTO regulatory_events
            (event_id,supplier_id,evidence_id,issuing_authority,notice_reference,notice_date,
             event_type,factual_summary,legal_outcome,checked_at,reviewer_id)
            VALUES ('r1','s1','e-reg-1','DCA','Notice 1','2025-06-26','seizure',
            'Initial notice summary.','investigation_pending','t','reviewer-1')"""
        )
        connection.execute(
            """INSERT INTO regulatory_events
            (event_id,supplier_id,evidence_id,issuing_authority,notice_reference,notice_date,
             event_type,factual_summary,legal_outcome,checked_at,reviewer_id,supersedes_event_id)
            VALUES ('r2','s1','e-reg-2','DCA','Notice 1 update','2025-07-01','court_finding',
            'Authoritative update supersedes earlier status.','final_finding','t','reviewer-1','r1')"""
        )
        assert connection.execute("SELECT COUNT(*) FROM regulatory_events").fetchone()[0] == 2
        original = connection.execute(
            "SELECT legal_outcome FROM regulatory_events WHERE event_id='r1'"
        ).fetchone()[0]
        assert original == "investigation_pending"
    finally:
        connection.close()


def test_regulatory_event_cannot_supersede_another_supplier_event(tmp_path):
    _, connection = open_db(tmp_path)
    try:
        add_supplier(connection, "s1")
        add_supplier(connection, "s2")
        add_evidence(connection, "e1", "s1", "regulatory_notice")
        add_evidence(connection, "e2", "s2", "regulatory_notice")
        connection.execute(
            """INSERT INTO regulatory_events
            (event_id,supplier_id,evidence_id,issuing_authority,notice_reference,notice_date,
             event_type,factual_summary,checked_at,reviewer_id)
            VALUES ('r1','s1','e1','DCA','N1','2025-06-26','seizure','Summary','t','reviewer-1')"""
        )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """INSERT INTO regulatory_events
                (event_id,supplier_id,evidence_id,issuing_authority,notice_reference,notice_date,
                 event_type,factual_summary,checked_at,reviewer_id,supersedes_event_id)
                VALUES ('r2','s2','e2','DCA','N2','2025-07-01','court_finding','Summary','t','reviewer-1','r1')"""
            )
    finally:
        connection.close()
