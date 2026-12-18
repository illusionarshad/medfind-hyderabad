"""Typed validation models for MedFind price evidence.

These models validate evidence payloads only. They do not persist records,
verify source authenticity, or provide a live price service.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, field_validator, model_validator


IdentityMatch = Literal["exact", "partial", "conflicted", "unresolved"]
VerificationStatus = Literal[
    "unverified", "source_checked", "pack_checked", "issuer_confirmed",
    "conflicting", "expired_or_superseded",
]
AvailabilityStatus = Literal[
    "in_stock_as_listed", "out_of_stock_as_listed", "not_stated", "not_checked"
]


class PriceEvidenceBase(BaseModel):
    """Shared provenance envelope; subclasses define non-interchangeable bases."""

    model_config = ConfigDict(extra="forbid")

    evidence_id: str = Field(min_length=1, max_length=128)
    pack_identity_id: str | None = Field(default=None, min_length=1, max_length=128)
    identity_match_status: IdentityMatch
    amount: Decimal = Field(gt=Decimal("0"), max_digits=12, decimal_places=2)
    currency: Literal["INR"] = "INR"
    source_name: str = Field(min_length=1, max_length=200)
    source_reference: str | None = Field(default=None, max_length=500)
    source_url: AnyHttpUrl | None = None
    observed_at: datetime
    source_published_at: datetime | None = None
    checked_at: datetime | None = None
    verification_status: VerificationStatus = "unverified"
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("observed_at", "source_published_at", "checked_at")
    @classmethod
    def require_timezone_on_timestamps(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("timestamps must include a timezone offset")
        return value


class PrintedPackMRPEvidence(PriceEvidenceBase):
    evidence_type: Literal["printed_pack_mrp"] = "printed_pack_mrp"
    price_basis: Literal["printed_pack_mrp"] = "printed_pack_mrp"
    pack_identity_id: str = Field(min_length=1, max_length=128)
    identity_match_status: Literal["exact"] = "exact"
    evidence_reference: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def require_pack_checked_or_reviewable(self):
        if self.verification_status == "issuer_confirmed":
            raise ValueError("printed pack MRP cannot use issuer_confirmed; use pack_checked")
        return self


class NPPAPriceEvidence(PriceEvidenceBase):
    evidence_type: Literal["nppa_price"] = "nppa_price"
    price_basis: Literal[
        "ceiling_price", "retail_price_as_published", "notified_price",
        "other_source_wording"
    ]
    document_identifier: str = Field(min_length=1, max_length=200)
    document_date: datetime | None = None
    effective_from: datetime | None = None
    effective_to: datetime | None = None
    applicability_wording: str = Field(min_length=1, max_length=2000)

    @field_validator("document_date", "effective_from", "effective_to")
    @classmethod
    def require_timezone_on_nppa_dates(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("NPPA dates must include a timezone offset")
        return value

    @model_validator(mode="after")
    def validate_effective_window(self):
        if self.effective_from and self.effective_to and self.effective_to < self.effective_from:
            raise ValueError("effective_to cannot be earlier than effective_from")
        if self.identity_match_status == "exact" and not self.pack_identity_id:
            raise ValueError("exact NPPA identity requires pack_identity_id")
        return self


class RetailerListingEvidence(PriceEvidenceBase):
    evidence_type: Literal["retailer_listing"] = "retailer_listing"
    price_basis: Literal["retailer_listed_selling_price"] = "retailer_listed_selling_price"
    retailer_name: str = Field(min_length=1, max_length=200)
    listing_url: AnyHttpUrl
    pack_quantity_text: str = Field(min_length=1, max_length=200)
    availability_status: AvailabilityStatus = "not_checked"

    @model_validator(mode="after")
    def exact_identity_requires_pack_reference(self):
        if self.identity_match_status == "exact" and not self.pack_identity_id:
            raise ValueError("exact retailer identity requires pack_identity_id")
        return self


PriceEvidence = PrintedPackMRPEvidence | NPPAPriceEvidence | RetailerListingEvidence
