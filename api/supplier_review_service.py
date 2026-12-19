"""Transactional service functions for private supplier evidence review.

No HTTP routes, supplier certification, file storage, or external lookups.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime

from api.supplier_evidence_models import EvidenceArtifact, SupplierEntity

_ALLOWED_TRANSITIONS = {
    "not_reviewed": {"in_review", "on_hold"},
    "in_review": {"reviewed", "on_hold"},
    "reviewed": {"in_review", "on_hold"},
    "on_hold": {"in_review"},
}


def _timestamp(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamps must include a timezone offset")
    return value.isoformat()


def _required_text(value: str, field: str, maximum: int = 2000) -> str:
    cleaned = value.strip()
    if not cleaned or len(cleaned) > maximum:
        raise ValueError(f"{field} must be nonblank and at most {maximum} characters")
    return cleaned



def create_supplier(
    connection: sqlite3.Connection,
    supplier: SupplierEntity,
    *,
    actor_id: str,
    audit_id: str,
) -> str:
    """Create a private supplier lead and audit event atomically."""
    actor = _required_text(actor_id, "actor_id", 128)
    aid = _required_text(audit_id, "audit_id", 128)
    created = _timestamp(supplier.created_at)
    updated = _timestamp(supplier.updated_at)
    with connection:
        connection.execute(
            """INSERT INTO suppliers
            (supplier_id,public_name,legal_name,address,public_phone,public_email,website,
             source_status,current_review_status,created_at,updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                supplier.supplier_id, supplier.public_name.strip(),
                supplier.legal_name.strip() if supplier.legal_name else None,
                supplier.address.strip() if supplier.address else None,
                supplier.public_phone.strip() if supplier.public_phone else None,
                supplier.public_email.strip() if supplier.public_email else None,
                str(supplier.website) if supplier.website else None,
                supplier.source_status, supplier.current_review_status, created, updated,
            ),
        )
        connection.execute(
            """INSERT INTO supplier_audit_events
            (audit_id,supplier_id,actor_id,action,record_type,record_id,occurred_at,change_summary)
            VALUES (?,?,?,'supplier_created','supplier',?,?,?)""",
            (aid, supplier.supplier_id, actor, supplier.supplier_id, created,
             "Supplier lead created; no licence, authorisation or availability claim is implied."),
        )
    return supplier.supplier_id

def change_review_status(
    connection: sqlite3.Connection,
    *,
    supplier_id: str,
    new_status: str,
    reviewer_id: str,
    occurred_at: datetime,
    reason: str,
    audit_id: str,
) -> tuple[str, str]:
    """Change workflow status and append its audit event atomically."""
    reviewer = _required_text(reviewer_id, "reviewer_id", 128)
    why = _required_text(reason, "reason")
    aid = _required_text(audit_id, "audit_id", 128)
    timestamp = _timestamp(occurred_at)
    with connection:
        row = connection.execute(
            "SELECT current_review_status FROM suppliers WHERE supplier_id=?",
            (supplier_id,),
        ).fetchone()
        if row is None:
            raise ValueError("supplier does not exist")
        old_status = row["current_review_status"]
        if new_status not in _ALLOWED_TRANSITIONS.get(old_status, set()):
            raise ValueError(f"review status transition not allowed: {old_status} -> {new_status}")
        updated = connection.execute(
            """UPDATE suppliers SET current_review_status=?, updated_at=?
            WHERE supplier_id=? AND current_review_status=?""",
            (new_status, timestamp, supplier_id, old_status),
        )
        if updated.rowcount != 1:
            raise ValueError("supplier review status changed concurrently; reload before retrying")
        connection.execute(
            """INSERT INTO supplier_audit_events
            (audit_id,supplier_id,actor_id,action,record_type,record_id,occurred_at,change_summary)
            VALUES (?,?,?,'review_status_changed','supplier',?,?,?)""",
            (aid, supplier_id, reviewer, supplier_id, timestamp,
             f"Review status changed from {old_status} to {new_status}. Reason: {why}"),
        )
    return old_status, new_status


def add_evidence(
    connection: sqlite3.Connection,
    evidence: EvidenceArtifact,
    *,
    audit_id: str,
) -> str:
    """Append validated evidence metadata and its audit event atomically."""
    if evidence.source_url is None and not (evidence.source_reference or "").strip():
        raise ValueError("evidence requires a source_url or source_reference")
    aid = _required_text(audit_id, "audit_id", 128)
    if evidence.supersedes_evidence_id == evidence.evidence_id:
        raise ValueError("evidence cannot supersede itself")
    with connection:
        supplier = connection.execute(
            "SELECT supplier_id FROM suppliers WHERE supplier_id=?",
            (evidence.supplier_id,),
        ).fetchone()
        if supplier is None:
            raise ValueError("supplier does not exist")
        if evidence.supersedes_evidence_id:
            previous = connection.execute(
                "SELECT supplier_id FROM evidence_artifacts WHERE evidence_id=?",
                (evidence.supersedes_evidence_id,),
            ).fetchone()
            if previous is None or previous["supplier_id"] != evidence.supplier_id:
                raise ValueError("superseded evidence must exist for the same supplier")
            successor = connection.execute(
                "SELECT evidence_id FROM evidence_artifacts WHERE supersedes_evidence_id=?",
                (evidence.supersedes_evidence_id,),
            ).fetchone()
            if successor is not None:
                raise ValueError("evidence already has a superseding record")
        connection.execute(
            """INSERT INTO evidence_artifacts
            (evidence_id,supplier_id,evidence_type,source_name,source_url,source_reference,
             captured_at,observed_at,checked_at,reviewer_id,exact_entity_match,
             evidence_summary,content_sha256,supersedes_evidence_id)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                evidence.evidence_id, evidence.supplier_id, evidence.evidence_type,
                evidence.source_name, str(evidence.source_url) if evidence.source_url else None,
                evidence.source_reference, _timestamp(evidence.captured_at),
                _timestamp(evidence.observed_at), _timestamp(evidence.checked_at),
                evidence.reviewer_id, evidence.exact_entity_match, evidence.evidence_summary,
                evidence.content_sha256, evidence.supersedes_evidence_id,
            ),
        )
        action = "evidence_superseded" if evidence.supersedes_evidence_id else "evidence_added"
        summary = f"Evidence {evidence.evidence_id} added ({evidence.evidence_type})."
        if evidence.supersedes_evidence_id:
            summary += f" Supersedes {evidence.supersedes_evidence_id}."
        connection.execute(
            """INSERT INTO supplier_audit_events
            (audit_id,supplier_id,actor_id,action,record_type,record_id,occurred_at,
             change_summary,previous_record_id)
            VALUES (?,?,?,?,?,?,?,?,?)""",
            (aid, evidence.supplier_id, evidence.reviewer_id, action, "evidence",
             evidence.evidence_id, _timestamp(evidence.checked_at), summary,
             evidence.supersedes_evidence_id),
        )
    return evidence.evidence_id


def update_supplier(
    connection: sqlite3.Connection,
    supplier: SupplierEntity,
    *,
    expected_updated_at: datetime,
    actor_id: str,
    audit_id: str,
) -> tuple[str, str]:
    """Update a supplier profile with optimistic concurrency and an audit event.

    The caller must provide the timestamp from the profile version it reviewed.
    A stale edit is rejected instead of overwriting a newer reviewer change.
    """
    actor = _required_text(actor_id, "actor_id", 128)
    aid = _required_text(audit_id, "audit_id", 128)
    expected = _timestamp(expected_updated_at)
    updated = _timestamp(supplier.updated_at)
    if supplier.updated_at <= expected_updated_at:
        raise ValueError("updated_at must be later than expected_updated_at")

    with connection:
        row = connection.execute(
            "SELECT updated_at FROM suppliers WHERE supplier_id=?",
            (supplier.supplier_id,),
        ).fetchone()
        if row is None:
            raise ValueError("supplier does not exist")
        if row["updated_at"] != expected:
            raise ValueError("supplier profile changed concurrently; reload before retrying")

        result = connection.execute(
            """UPDATE suppliers SET
                public_name=?, legal_name=?, address=?, public_phone=?, public_email=?,
                website=?, source_status=?, updated_at=?
            WHERE supplier_id=? AND updated_at=?""",
            (
                supplier.public_name.strip(),
                supplier.legal_name.strip() if supplier.legal_name else None,
                supplier.address.strip() if supplier.address else None,
                supplier.public_phone.strip() if supplier.public_phone else None,
                supplier.public_email.strip() if supplier.public_email else None,
                str(supplier.website) if supplier.website else None,
                supplier.source_status,
                updated,
                supplier.supplier_id,
                expected,
            ),
        )
        if result.rowcount != 1:
            raise ValueError("supplier profile changed concurrently; reload before retrying")
        connection.execute(
            """INSERT INTO supplier_audit_events
            (audit_id,supplier_id,actor_id,action,record_type,record_id,occurred_at,change_summary)
            VALUES (?,?,?,'supplier_updated','supplier',?,?,?)""",
            (
                aid, supplier.supplier_id, actor, supplier.supplier_id, updated,
                "Supplier public profile fields updated; licence, authorisation and availability claims remain unchanged.",
            ),
        )
    return supplier.supplier_id, updated
