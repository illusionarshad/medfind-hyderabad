"""Deterministic, read-only supplier evidence review queue."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
import sqlite3


class ReviewQueueItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supplier_id: str
    supplier_name: str
    review_type: Literal[
        "supplier_profile", "odls_licence", "manufacturer_authorisation",
        "product_availability", "regulatory_follow_up"
    ]
    priority: Literal["high", "normal"]
    reason: str = Field(min_length=1, max_length=500)
    recommended_action: str = Field(min_length=1, max_length=500)
    due_at: datetime | None = None
    evidence_record_id: str | None = None


def _dt(value: str | None) -> datetime | None:
    if not value:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def build_review_queue(
    connection: sqlite3.Connection,
    *,
    as_of: datetime,
    odls_max_age_days: int = 30,
    expiry_horizon_days: int = 30,
) -> list[ReviewQueueItem]:
    """Build review tasks from stored evidence; does not change statuses or data.

    Age and expiry horizons are operational queue defaults, not statutory
    licence-renewal periods or guarantees of legal validity.
    """
    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("as_of must be timezone-aware")
    if not 1 <= odls_max_age_days <= 3650:
        raise ValueError("odls_max_age_days must be between 1 and 3650")
    if not 0 <= expiry_horizon_days <= 3650:
        raise ValueError("expiry_horizon_days must be between 0 and 3650")

    now = as_of.astimezone(timezone.utc)
    expiry_limit = now + timedelta(days=expiry_horizon_days)
    age_limit = now - timedelta(days=odls_max_age_days)
    items: list[ReviewQueueItem] = []

    suppliers = connection.execute(
        "SELECT supplier_id, public_name, current_review_status FROM suppliers"
    ).fetchall()

    for supplier in suppliers:
        sid, name = supplier["supplier_id"], supplier["public_name"]
        if supplier["current_review_status"] in ("not_reviewed", "on_hold"):
            items.append(ReviewQueueItem(
                supplier_id=sid, supplier_name=name, review_type="supplier_profile",
                priority="normal", reason=f"Supplier profile status is {supplier['current_review_status']}.",
                recommended_action="Review public identity, address and source evidence; retain an explicit unresolved status where needed.",
            ))

        odls = connection.execute(
            """SELECT check_id, identity_match, result_status, checked_at, valid_until
            FROM odls_licence_checks WHERE supplier_id=?""", (sid,)
        ).fetchall()
        latest_odls = max(odls, key=lambda row: _dt(row["checked_at"]) or datetime.min.replace(tzinfo=timezone.utc), default=None)
        if latest_odls is None:
            items.append(ReviewQueueItem(
                supplier_id=sid, supplier_name=name, review_type="odls_licence",
                priority="normal", reason="No ODLS evidence check is recorded.",
                recommended_action="A human reviewer should use the official Telangana ODLS third-party verification process and record the returned legal entity and premises.",
            ))
        else:
            checked = _dt(latest_odls["checked_at"])
            valid_until = _dt(latest_odls["valid_until"])
            if latest_odls["result_status"] in ("expired", "cancelled", "not_found") or latest_odls["identity_match"] != "matched":
                items.append(ReviewQueueItem(
                    supplier_id=sid, supplier_name=name, review_type="odls_licence",
                    priority="high", reason=f"Latest ODLS result is {latest_odls['result_status']} with identity match {latest_odls['identity_match']}.",
                    recommended_action="Resolve the identity/licence discrepancy using a fresh official ODLS result; do not label the supplier licence-active.",
                    evidence_record_id=latest_odls["check_id"],
                ))
            elif valid_until and valid_until <= expiry_limit:
                items.append(ReviewQueueItem(
                    supplier_id=sid, supplier_name=name, review_type="odls_licence",
                    priority="high" if valid_until <= now else "normal",
                    reason="Recorded licence validity has expired or is approaching its recorded end date.",
                    recommended_action="Recheck the current ODLS record and capture a new result; do not infer renewal.",
                    due_at=valid_until, evidence_record_id=latest_odls["check_id"],
                ))
            elif checked and checked <= age_limit:
                items.append(ReviewQueueItem(
                    supplier_id=sid, supplier_name=name, review_type="odls_licence",
                    priority="normal", reason=f"ODLS evidence is older than the configured {odls_max_age_days}-day review interval.",
                    recommended_action="Perform a fresh human ODLS check. The interval is an internal review setting, not a statutory validity rule.",
                    evidence_record_id=latest_odls["check_id"],
                ))

        authorisations = connection.execute(
            """SELECT authorisation_id, status, valid_until FROM manufacturer_authorisations
            WHERE supplier_id=? AND status='confirmed'""", (sid,)
        ).fetchall()
        for auth in authorisations:
            valid_until = _dt(auth["valid_until"])
            if valid_until and valid_until <= expiry_limit:
                items.append(ReviewQueueItem(
                    supplier_id=sid, supplier_name=name, review_type="manufacturer_authorisation",
                    priority="high" if valid_until <= now else "normal",
                    reason="Manufacturer-confirmed authorisation is expired or approaching its recorded end date.",
                    recommended_action="Seek fresh confirmation from the manufacturer's official channel for the exact supplier, product scope and territory.",
                    due_at=valid_until, evidence_record_id=auth["authorisation_id"],
                ))

        availability = connection.execute(
            """SELECT availability_id, confirmed_at, validity_minutes, availability
            FROM product_availability_checks WHERE supplier_id=?""", (sid,)
        ).fetchall()
        for check in availability:
            confirmed = _dt(check["confirmed_at"])
            if confirmed and confirmed + timedelta(minutes=check["validity_minutes"]) <= now:
                items.append(ReviewQueueItem(
                    supplier_id=sid, supplier_name=name, review_type="product_availability",
                    priority="normal", reason=f"Availability confirmation ({check['availability']}) has passed its configured evidence window.",
                    recommended_action="Request a fresh confirmation for the exact brand, strength, dosage form, pack size and quantity before displaying availability.",
                    due_at=confirmed + timedelta(minutes=check["validity_minutes"]),
                    evidence_record_id=check["availability_id"],
                ))

        regulatory = connection.execute(
            """SELECT event_id, legal_outcome, checked_at FROM regulatory_events
            WHERE supplier_id=? AND legal_outcome IN ('investigation_pending','proceedings_pending')""",
            (sid,),
        ).fetchall()
        for event in regulatory:
            checked = _dt(event["checked_at"])
            if checked and checked <= age_limit:
                items.append(ReviewQueueItem(
                    supplier_id=sid, supplier_name=name, review_type="regulatory_follow_up",
                    priority="normal", reason=f"Regulatory event remains recorded as {event['legal_outcome']} and its source status has not been reviewed within the configured interval.",
                    recommended_action="Check for an authoritative update and append a superseding event if the legal status has changed; do not infer an outcome.",
                    evidence_record_id=event["event_id"],
                ))

    rank = {"high": 0, "normal": 1}
    return sorted(items, key=lambda item: (
        rank[item.priority],
        item.due_at or datetime.max.replace(tzinfo=timezone.utc),
        item.supplier_name.casefold(),
        item.review_type,
    ))
