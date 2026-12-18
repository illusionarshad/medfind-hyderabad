"""Validation models for supplier provenance and independent verification states.

A public listing is not a licence check, manufacturer authorisation, or stock
confirmation. These models validate evidence payloads only; they do not query
ODLS or verify a supplier.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, field_validator, model_validator


PublicListingStatus = Literal["not_found", "publicly_listed"]
LegalIdentityStatus = Literal["not_checked", "matched_to_official_record", "identity_mismatch"]
DrugLicenceStatus = Literal[
    "not_checked", "verified_active", "expired_or_cancelled", "not_found", "identity_mismatch"
]
ManufacturerAuthorisationStatus = Literal[
    "not_checked", "manufacturer_confirmed", "not_confirmed", "manufacturer_denied", "expired"
]
AvailabilityStatus = Literal[
    "not_checked", "supplier_confirmed_at_time", "not_available_at_time"
]
RegulatoryIntelligenceStatus = Literal[
    "no_flag_found_in_checked_sources", "adverse_report_found", "under_review",
    "cleared_by_authoritative_update"
]
ContactVerificationStatus = Literal[
    "not_checked", "website_checked", "contact_reached", "contact_unreachable"
]


class SupplierEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_type: Literal[
        "business_website", "odls_result", "manufacturer_confirmation",
        "availability_confirmation", "regulatory_notice", "business_registry"
    ]
    source_name: str = Field(min_length=1, max_length=200)
    source_url: AnyHttpUrl | None = None
    source_reference: str | None = Field(default=None, max_length=500)
    observed_at: datetime
    checked_at: datetime
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("observed_at", "checked_at")
    @classmethod
    def timestamps_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamps must include a timezone offset")
        return value


class SupplierRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supplier_id: str = Field(min_length=1, max_length=128)
    public_name: str = Field(min_length=1, max_length=200)
    legal_name: str | None = Field(default=None, max_length=200)
    address: str | None = Field(default=None, max_length=500)
    public_phone: str | None = Field(default=None, max_length=40)
    public_email: str | None = Field(default=None, max_length=200)
    website: AnyHttpUrl | None = None

    public_listing_status: PublicListingStatus = "not_found"
    legal_identity_status: LegalIdentityStatus = "not_checked"
    drug_licence_status: DrugLicenceStatus = "not_checked"
    manufacturer_authorisation_status: ManufacturerAuthorisationStatus = "not_checked"
    availability_status: AvailabilityStatus = "not_checked"
    regulatory_intelligence_status: RegulatoryIntelligenceStatus = "no_flag_found_in_checked_sources"
    contact_verification_status: ContactVerificationStatus = "not_checked"

    drug_licence_number: str | None = Field(default=None, max_length=100)
    drug_licence_checked_at: datetime | None = None
    manufacturer_name: str | None = Field(default=None, max_length=200)
    authorised_products: list[str] = Field(default_factory=list, max_length=100)
    authorised_territory: str | None = Field(default=None, max_length=200)
    authorisation_valid_until: datetime | None = None
    availability_product_identity: str | None = Field(default=None, max_length=500)
    availability_confirmed_at: datetime | None = None
    regulatory_flag_summary: str | None = Field(default=None, max_length=2000)
    evidence: list[SupplierEvidence] = Field(default_factory=list, max_length=100)

    @field_validator("drug_licence_checked_at", "authorisation_valid_until", "availability_confirmed_at")
    @classmethod
    def optional_timestamps_must_be_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("timestamps must include a timezone offset")
        return value

    @model_validator(mode="after")
    def enforce_evidence_for_positive_claims(self):
        kinds = {item.evidence_type for item in self.evidence}
        if self.drug_licence_status == "verified_active":
            if "odls_result" not in kinds or not self.drug_licence_number or not self.drug_licence_checked_at:
                raise ValueError("verified_active requires ODLS evidence, licence number and checked timestamp")
        if self.manufacturer_authorisation_status == "manufacturer_confirmed":
            if "manufacturer_confirmation" not in kinds or not self.manufacturer_name:
                raise ValueError("manufacturer_confirmed requires manufacturer confirmation evidence")
        if self.availability_status == "supplier_confirmed_at_time":
            if "availability_confirmation" not in kinds or not self.availability_product_identity or not self.availability_confirmed_at:
                raise ValueError("availability confirmation requires product identity, evidence and timestamp")
        if self.regulatory_intelligence_status == "adverse_report_found" and not self.regulatory_flag_summary:
            raise ValueError("adverse regulatory report requires a factual summary")
        return self
