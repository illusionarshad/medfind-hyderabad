from datetime import datetime, timezone

import pytest

from api.supplier_evidence_models import EvidenceArtifact, SupplierEntity
from api.supplier_review_service import add_evidence, change_review_status, create_supplier, update_supplier
from api.supplier_store import connect_database, initialize_database


NOW = datetime(2026, 12, 19, 10, 0, tzinfo=timezone.utc)


def db(tmp_path):
    path = tmp_path / "private" / "supplier.sqlite"
    initialize_database(path)
    connection = connect_database(path)
    connection.execute(
        "INSERT INTO suppliers (supplier_id,public_name,created_at,updated_at) VALUES (?,?,?,?)",
        ("s1", "Example Pharma", NOW.isoformat(), NOW.isoformat()),
    )
    connection.commit()
    return connection


def evidence(evidence_id="e1", *, supersedes=None, supplier_id="s1", source_reference="ODLS result ref"):
    return EvidenceArtifact(
        evidence_id=evidence_id, supplier_id=supplier_id, evidence_type="odls_result",
        source_name="Telangana ODLS", source_reference=source_reference,
        captured_at=NOW, observed_at=NOW, checked_at=NOW, reviewer_id="reviewer-1",
        evidence_summary="Human-reviewed source result; no automated verification claim.",
        supersedes_evidence_id=supersedes,
    )


@pytest.mark.parametrize("old,new", [
    ("not_reviewed", "in_review"), ("not_reviewed", "on_hold"),
    ("in_review", "reviewed"), ("in_review", "on_hold"),
    ("reviewed", "in_review"), ("reviewed", "on_hold"),
    ("on_hold", "in_review"),
])
def test_allowed_review_transitions_are_audited(tmp_path, old, new):
    connection = db(tmp_path)
    try:
        connection.execute("UPDATE suppliers SET current_review_status=? WHERE supplier_id='s1'", (old,))
        connection.commit()
        assert change_review_status(
            connection, supplier_id="s1", new_status=new, reviewer_id="reviewer-2",
            occurred_at=NOW, reason="Evidence reviewed for next workflow step.", audit_id="a1",
        ) == (old, new)
        assert connection.execute("SELECT current_review_status FROM suppliers").fetchone()[0] == new
        audit = connection.execute("SELECT * FROM supplier_audit_events").fetchone()
        assert audit["action"] == "review_status_changed"
        assert old in audit["change_summary"] and new in audit["change_summary"]
        assert "Evidence reviewed" in audit["change_summary"]
    finally:
        connection.close()


def test_disallowed_transition_changes_nothing(tmp_path):
    connection = db(tmp_path)
    try:
        with pytest.raises(ValueError, match="not allowed"):
            change_review_status(
                connection, supplier_id="s1", new_status="reviewed", reviewer_id="r",
                occurred_at=NOW, reason="Trying to skip review.", audit_id="a1",
            )
        assert connection.execute("SELECT current_review_status FROM suppliers").fetchone()[0] == "not_reviewed"
        assert connection.execute("SELECT COUNT(*) FROM supplier_audit_events").fetchone()[0] == 0
    finally:
        connection.close()


def test_review_transition_requires_reviewer_reason_and_aware_timestamp(tmp_path):
    connection = db(tmp_path)
    try:
        with pytest.raises(ValueError, match="reason"):
            change_review_status(connection, supplier_id="s1", new_status="in_review",
                reviewer_id="r", occurred_at=NOW, reason="  ", audit_id="a1")
        with pytest.raises(ValueError, match="timezone"):
            change_review_status(connection, supplier_id="s1", new_status="in_review",
                reviewer_id="r", occurred_at=datetime(2026, 12, 19), reason="Valid reason", audit_id="a1")
    finally:
        connection.close()


def test_review_status_compare_and_set_rejects_stale_update(tmp_path):
    connection = db(tmp_path)
    try:
        connection.execute("""CREATE TRIGGER ignore_review_update BEFORE UPDATE OF current_review_status ON suppliers
            BEGIN SELECT RAISE(IGNORE); END""")
        connection.commit()
        with pytest.raises(ValueError, match="changed concurrently"):
            change_review_status(connection, supplier_id="s1", new_status="in_review",
                reviewer_id="r", occurred_at=NOW, reason="Review started.", audit_id="a1")
        assert connection.execute("SELECT current_review_status FROM suppliers").fetchone()[0] == "not_reviewed"
        assert connection.execute("SELECT COUNT(*) FROM supplier_audit_events").fetchone()[0] == 0
    finally:
        connection.close()


def test_review_status_and_audit_roll_back_together(tmp_path):
    connection = db(tmp_path)
    try:
        connection.execute("""CREATE TRIGGER reject_review_audit BEFORE INSERT ON supplier_audit_events
            WHEN NEW.action='review_status_changed'
            BEGIN SELECT RAISE(ABORT,'audit unavailable'); END""")
        connection.commit()
        with pytest.raises(Exception, match="audit unavailable"):
            change_review_status(connection, supplier_id="s1", new_status="in_review",
                reviewer_id="r", occurred_at=NOW, reason="Review started.", audit_id="a1")
        assert connection.execute("SELECT current_review_status FROM suppliers").fetchone()[0] == "not_reviewed"
        assert connection.execute("SELECT COUNT(*) FROM supplier_audit_events").fetchone()[0] == 0
    finally:
        connection.close()


def test_add_evidence_and_audit_are_atomic(tmp_path):
    connection = db(tmp_path)
    try:
        assert add_evidence(connection, evidence(), audit_id="a1") == "e1"
        row = connection.execute("SELECT * FROM evidence_artifacts WHERE evidence_id='e1'").fetchone()
        audit = connection.execute("SELECT * FROM supplier_audit_events").fetchone()
        assert row["supplier_id"] == "s1"
        assert audit["action"] == "evidence_added"
        assert audit["record_id"] == "e1"
    finally:
        connection.close()


def test_evidence_requires_source_and_existing_supplier(tmp_path):
    connection = db(tmp_path)
    try:
        with pytest.raises(ValueError, match="source_url or source_reference"):
            add_evidence(connection, evidence(source_reference=""), audit_id="a1")
        with pytest.raises(ValueError, match="supplier does not exist"):
            add_evidence(connection, evidence("e2", supplier_id="missing"), audit_id="a2")
    finally:
        connection.close()


def test_evidence_supersession_is_append_only_and_same_supplier(tmp_path):
    connection = db(tmp_path)
    try:
        add_evidence(connection, evidence(), audit_id="a1")
        add_evidence(connection, evidence("e2", supersedes="e1"), audit_id="a2")
        assert connection.execute("SELECT COUNT(*) FROM evidence_artifacts").fetchone()[0] == 2
        assert connection.execute("SELECT evidence_summary FROM evidence_artifacts WHERE evidence_id='e1'").fetchone()[0].startswith("Human-reviewed")
        event = connection.execute("SELECT action,previous_record_id FROM supplier_audit_events WHERE audit_id='a2'").fetchone()
        assert (event["action"], event["previous_record_id"]) == ("evidence_superseded", "e1")
        with pytest.raises(ValueError, match="already has"):
            add_evidence(connection, evidence("e3", supersedes="e1"), audit_id="a3")
    finally:
        connection.close()


def test_evidence_supersession_cannot_cross_suppliers(tmp_path):
    connection = db(tmp_path)
    try:
        connection.execute("INSERT INTO suppliers (supplier_id,public_name,created_at,updated_at) VALUES (?,?,?,?)",
            ("s2", "Other Pharma", NOW.isoformat(), NOW.isoformat()))
        connection.commit()
        add_evidence(connection, evidence(), audit_id="a1")
        with pytest.raises(ValueError, match="same supplier"):
            add_evidence(connection, evidence("e2", supersedes="e1", supplier_id="s2"), audit_id="a2")
    finally:
        connection.close()


def test_failed_evidence_audit_rolls_back_artifact(tmp_path):
    connection = db(tmp_path)
    try:
        connection.execute("""CREATE TRIGGER reject_evidence_audit BEFORE INSERT ON supplier_audit_events
            WHEN NEW.action='evidence_added'
            BEGIN SELECT RAISE(ABORT,'audit unavailable'); END""")
        connection.commit()
        with pytest.raises(Exception, match="audit unavailable"):
            add_evidence(connection, evidence(), audit_id="a1")
        assert connection.execute("SELECT COUNT(*) FROM evidence_artifacts").fetchone()[0] == 0
    finally:
        connection.close()


def supplier_entity(supplier_id="s1"):
    return SupplierEntity(
        supplier_id=supplier_id, public_name="Example Pharma",
        legal_name="Example Pharma Private Limited",
        address="Hyderabad, Telangana, India", public_phone="+91 90000 00000",
        website="https://example.org", source_status="publicly_listed",
        created_at=NOW, updated_at=NOW,
    )


def test_create_supplier_lead_and_audit_atomically(tmp_path):
    connection = db(tmp_path)
    try:
        connection.execute("DELETE FROM suppliers WHERE supplier_id='s1'")
        connection.commit()
        assert create_supplier(connection, supplier_entity(), actor_id="reviewer-1", audit_id="a-create") == "s1"
        row = connection.execute("SELECT * FROM suppliers WHERE supplier_id='s1'").fetchone()
        audit = connection.execute("SELECT * FROM supplier_audit_events WHERE audit_id='a-create'").fetchone()
        assert row["current_review_status"] == "not_reviewed"
        assert row["source_status"] == "publicly_listed"
        assert audit["action"] == "supplier_created"
        assert "no licence" in audit["change_summary"]
    finally:
        connection.close()


def test_duplicate_supplier_creation_is_rejected_without_extra_audit(tmp_path):
    connection = db(tmp_path)
    try:
        with pytest.raises(Exception):
            create_supplier(connection, supplier_entity(), actor_id="reviewer-1", audit_id="a-create")
        assert connection.execute("SELECT COUNT(*) FROM supplier_audit_events").fetchone()[0] == 0
    finally:
        connection.close()


def test_supplier_creation_rolls_back_when_audit_fails(tmp_path):
    connection = db(tmp_path)
    try:
        connection.execute("DELETE FROM suppliers WHERE supplier_id='s1'")
        connection.execute("""CREATE TRIGGER reject_supplier_audit BEFORE INSERT ON supplier_audit_events
            WHEN NEW.action='supplier_created'
            BEGIN SELECT RAISE(ABORT,'audit unavailable'); END""")
        connection.commit()
        with pytest.raises(Exception, match="audit unavailable"):
            create_supplier(connection, supplier_entity(), actor_id="reviewer-1", audit_id="a-create")
        assert connection.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0] == 0
    finally:
        connection.close()


def test_update_supplier_profile_and_audit_atomically(tmp_path):
    connection = db(tmp_path)
    try:
        updated = NOW.replace(minute=1)
        changed = supplier_entity()
        changed.public_name = "Example Pharma Updated"
        changed.updated_at = updated
        assert update_supplier(
            connection, changed, expected_updated_at=NOW,
            actor_id="reviewer-2", audit_id="a-update",
        ) == ("s1", updated.isoformat())
        row = connection.execute("SELECT * FROM suppliers WHERE supplier_id='s1'").fetchone()
        audit = connection.execute("SELECT * FROM supplier_audit_events WHERE audit_id='a-update'").fetchone()
        assert row["public_name"] == "Example Pharma Updated"
        assert row["created_at"] == NOW.isoformat()
        assert audit["action"] == "supplier_updated"
        assert "claims remain unchanged" in audit["change_summary"]
    finally:
        connection.close()


def test_update_supplier_rejects_stale_profile_version(tmp_path):
    connection = db(tmp_path)
    try:
        connection.execute("UPDATE suppliers SET updated_at=? WHERE supplier_id='s1'", (NOW.replace(minute=2).isoformat(),))
        connection.commit()
        changed = supplier_entity()
        changed.updated_at = NOW.replace(minute=3)
        with pytest.raises(ValueError, match="changed concurrently"):
            update_supplier(
                connection, changed, expected_updated_at=NOW,
                actor_id="reviewer-2", audit_id="a-update",
            )
        assert connection.execute("SELECT public_name FROM suppliers").fetchone()[0] == "Example Pharma"
        assert connection.execute("SELECT COUNT(*) FROM supplier_audit_events").fetchone()[0] == 0
    finally:
        connection.close()


def test_update_supplier_and_audit_roll_back_together(tmp_path):
    connection = db(tmp_path)
    try:
        connection.execute("""CREATE TRIGGER reject_supplier_update_audit BEFORE INSERT ON supplier_audit_events
            WHEN NEW.action='supplier_updated'
            BEGIN SELECT RAISE(ABORT,'audit unavailable'); END""")
        connection.commit()
        changed = supplier_entity()
        changed.public_name = "Changed Name"
        changed.updated_at = NOW.replace(minute=1)
        with pytest.raises(Exception, match="audit unavailable"):
            update_supplier(
                connection, changed, expected_updated_at=NOW,
                actor_id="reviewer-2", audit_id="a-update",
            )
        assert connection.execute("SELECT public_name FROM suppliers").fetchone()[0] == "Example Pharma"
        assert connection.execute("SELECT COUNT(*) FROM supplier_audit_events").fetchone()[0] == 0
    finally:
        connection.close()
