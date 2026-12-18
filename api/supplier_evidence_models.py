"""Normalized validation models for a private supplier-evidence register.

These models describe independent evidence records. They do not persist data,
query ODLS, certify suppliers, or make stock/authorisation claims.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _aware(value: datetime | None) -> datetime | None:
    if value is not None and (value.tzinfo is None or value.utcoffset() is None):
        raise ValueError("timestamps must include a timezone offset")
    return value


class SupplierEntity(StrictRecord):
    supplier_id: str = Field(min_length=1, max_length=128)
    public_name: str = Field(min_length=1, max_length=200)
    legal_name: str | None = Field(default=None, max_length=200)
    address: str | None = Field(default=None, max_length=500)
    public_phone: str | None = Field(default=None, max_length=40)
    public_email: str | None = Field(default=None, max_length=200)
    website: AnyHttpUrl | None = None
    source_status: Literal["not_checked", "publicly_listed", "not_found"] = "not_checked"
    created_at: datetime
    updated_at: datetime
    current_review_status: Literal["not_reviewed", "in_review", "reviewed", "on_hold"] = "not_reviewed"

    @field_validator("created_at", "updated_at")
    @classmethod
    def timestamps_are_aware(cls, value: datetime) -> datetime:
        return _aware(value)  # type: ignore[return-value]


class EvidenceArtifact(StrictRecord):
    evidence_id: str = Field(min_length=1, max_length=128)
    supplier_id: str = Field(min_length=1, max_length=128)
    evidence_type: Literal[
        "business_website", "business_registry", "odls_result",
        "manufacturer_confirmation", "availability_confirmation",
        "regulatory_notice", "invoice_or_transaction_document", "other"
    ]
    source_name: str = Field(min_length=1, max_length=200)
    source_url: AnyHttpUrl | None = None
    source_reference: str | None = Field(default=None, max_length=500)
    captured_at: datetime
    observed_at: datetime
    checked_at: datetime
    reviewer_id: str = Field(min_length=1, max_length=128)
    exact_entity_match: Literal["not_assessed", "matched", "mismatch"] = "not_assessed"
    evidence_summary: str = Field(min_length=1, max_length=2000)
    content_sha256: str | None = Field(default=None, pattern=r"^[a-fA-F0-9]{64}$")
    supersedes_evidence_id: str | None = Field(default=None, max_length=128)

    @field_validator("captured_at", "observed_at", "checked_at")
    @classmethod
    def timestamps_are_aware(cls, value: datetime) -> datetime:
        return _aware(value)  # type: ignore[return-value]


class ODLSLicenceCheck(StrictRecord):
    check_id: str = Field(min_length=1, max_length=128)
    supplier_id: str = Field(min_length=1, max_length=128)
    evidence_id: str = Field(min_length=1, max_length=128)
    portal_name: Literal["Telangana ODLS Third-Party Verification"]
    licence_type: str = Field(min_length=1, max_length=100)
    licence_number: str = Field(min_length=1, max_length=100)
    returned_legal_name: str = Field(min_length=1, max_length=200)
    returned_premises_address: str = Field(min_length=1, max_length=500)
    identity_match: Literal["matched", "mismatch", "inconclusive"]
    result_status: Literal["active", "expired", "cancelled", "not_found", "other"]
    checked_at: datetime
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    reviewer_id: str = Field(min_length=1, max_length=128)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("checked_at", "valid_from", "valid_until")
    @classmethod
    def timestamps_are_aware(cls, value: datetime | None) -> datetime | None:
        return _aware(value)

    @model_validator(mode="after")
    def validate_claim(self):
        if self.valid_from and self.valid_until and self.valid_until < self.valid_from:
            raise ValueError("licence validity end cannot precede start")
        if self.result_status == "active" and self.identity_match != "matched":
            raise ValueError("an active licence claim requires an exact matched legal identity")
        return self


class ManufacturerAuthorisationEvidence(StrictRecord):
    authorisation_id: str = Field(min_length=1, max_length=128)
    supplier_id: str = Field(min_length=1, max_length=128)
    evidence_id: str = Field(min_length=1, max_length=128)
    manufacturer_legal_name: str = Field(min_length=1, max_length=200)
    supplier_legal_name: str = Field(min_length=1, max_length=200)
    product_scope: list[str] = Field(min_length=1, max_length=100)
    territory: str = Field(min_length=1, max_length=200)
    confirmation_channel: Literal["manufacturer_official_email", "manufacturer_official_portal", "manufacturer_letter"]
    status: Literal["confirmed", "not_confirmed", "denied", "expired"]
    confirmed_at: datetime
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    reviewer_id: str = Field(min_length=1, max_length=128)

    @field_validator("confirmed_at", "valid_from", "valid_until")
    @classmethod
    def timestamps_are_aware(cls, value: datetime | None) -> datetime | None:
        return _aware(value)

    @model_validator(mode="after")
    def validate_scope_and_dates(self):
        if any(not item.strip() for item in self.product_scope):
            raise ValueError("product scope entries cannot be blank")
        if self.valid_from and self.valid_until and self.valid_until < self.valid_from:
            raise ValueError("authorisation validity end cannot precede start")
        if self.status == "confirmed" and not self.evidence_id:
            raise ValueError("confirmed authorisation requires evidence")
        return self


class ProductAvailabilityCheck(StrictRecord):
    availability_id: str = Field(min_length=1, max_length=128)
    supplier_id: str = Field(min_length=1, max_length=128)
    evidence_id: str = Field(min_length=1, max_length=128)
    brand_name: str = Field(min_length=1, max_length=200)
    strength: str = Field(min_length=1, max_length=100)
    dosage_form: str = Field(min_length=1, max_length=100)
    pack_size: str = Field(min_length=1, max_length=100)
    quantity_confirmed: Decimal = Field(gt=0)
    availability: Literal["available", "not_available", "back_order", "unknown"]
    confirmed_at: datetime
    confirmation_channel: Literal["supplier_official_email", "supplier_official_portal", "supplier_document", "recorded_business_call"]
    reviewer_id: str = Field(min_length=1, max_length=128)
    validity_minutes: int = Field(default=60, ge=1, le=10080)

    @field_validator("confirmed_at")
    @classmethod
    def timestamp_is_aware(cls, value: datetime) -> datetime:
        return _aware(value)  # type: ignore[return-value]


class RegulatoryEvent(StrictRecord):
    event_id: str = Field(min_length=1, max_length=128)
    supplier_id: str = Field(min_length=1, max_length=128)
    evidence_id: str = Field(min_length=1, max_length=128)
    issuing_authority: str = Field(min_length=1, max_length=200)
    notice_reference: str = Field(min_length=1, max_length=200)
    notice_date: datetime
    event_type: Literal["inspection", "seizure", "recall", "suspension", "prosecution", "court_finding", "other"]
    factual_summary: str = Field(min_length=1, max_length=3000)
    legal_outcome: Literal["not_stated", "investigation_pending", "proceedings_pending", "final_finding", "cleared"] = "not_stated"
    checked_at: datetime
    reviewer_id: str = Field(min_length=1, max_length=128)
    supersedes_event_id: str | None = Field(default=None, max_length=128)

    @field_validator("notice_date", "checked_at")
    @classmethod
    def timestamps_are_aware(cls, value: datetime) -> datetime:
        return _aware(value)  # type: ignore[return-value]


class SupplierAuditEvent(StrictRecord):
    audit_id: str = Field(min_length=1, max_length=128)
    supplier_id: str = Field(min_length=1, max_length=128)
    actor_id: str = Field(min_length=1, max_length=128)
    action: Literal[
        "supplier_created", "supplier_updated", "evidence_added", "evidence_superseded",
        "licence_checked", "authorisation_checked", "availability_checked",
        "regulatory_flag_added", "review_status_changed"
    ]
    record_type: Literal["supplier", "evidence", "odls_check", "authorisation", "availability", "regulatory_event"]
    record_id: str = Field(min_length=1, max_length=128)
    occurred_at: datetime
    change_summary: str = Field(min_length=1, max_length=2000)
    previous_record_id: str | None = Field(default=None, max_length=128)

    @field_validator("occurred_at")
    @classmethod
    def timestamp_is_aware(cls, value: datetime) -> datetime:
        return _aware(value)  # type: ignore[return-value]
