from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from api.supplier_models import SupplierEvidence, SupplierRecord


NOW = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)


def evidence(kind, url="https://example.gov.in/check"):
    return SupplierEvidence(
        evidence_type=kind,
        source_name="Example source",
        source_url=url,
        observed_at=NOW,
        checked_at=NOW,
    )


def test_public_listing_does_not_imply_licence_or_authorisation():
    supplier = SupplierRecord(
        supplier_id="supplier-1",
        public_name="Example Pharma",
        public_listing_status="publicly_listed",
        evidence=[evidence("business_website")],
    )
    assert supplier.drug_licence_status == "not_checked"
    assert supplier.manufacturer_authorisation_status == "not_checked"
    assert supplier.availability_status == "not_checked"


def test_active_licence_requires_odls_evidence_and_number():
    with pytest.raises(ValidationError):
        SupplierRecord(
            supplier_id="supplier-2",
            public_name="Example Pharma",
            drug_licence_status="verified_active",
            drug_licence_number="DL-123",
            drug_licence_checked_at=NOW,
        )


def test_active_licence_accepts_odls_evidence():
    supplier = SupplierRecord(
        supplier_id="supplier-3",
        public_name="Example Pharma",
        drug_licence_status="verified_active",
        drug_licence_number="DL-123",
        drug_licence_checked_at=NOW,
        evidence=[evidence("odls_result")],
    )
    assert supplier.drug_licence_status == "verified_active"


def test_authorised_status_requires_manufacturer_confirmation():
    with pytest.raises(ValidationError):
        SupplierRecord(
            supplier_id="supplier-4",
            public_name="Example Pharma",
            manufacturer_authorisation_status="manufacturer_confirmed",
            manufacturer_name="Example Manufacturer",
        )


def test_availability_requires_product_specific_confirmation():
    with pytest.raises(ValidationError):
        SupplierRecord(
            supplier_id="supplier-5",
            public_name="Example Pharma",
            availability_status="supplier_confirmed_at_time",
            availability_product_identity="Brand 10 mg tablet, pack 10",
            availability_confirmed_at=NOW,
        )


def test_adverse_regulatory_flag_requires_factual_summary():
    with pytest.raises(ValidationError):
        SupplierRecord(
            supplier_id="supplier-6",
            public_name="Example Pharma",
            regulatory_intelligence_status="adverse_report_found",
        )


def test_adverse_regulatory_flag_can_be_recorded_with_evidence():
    supplier = SupplierRecord(
        supplier_id="supplier-7",
        public_name="Example Pharma",
        regulatory_intelligence_status="adverse_report_found",
        regulatory_flag_summary="Regulator notice found; legal outcome not established by this record.",
        evidence=[evidence("regulatory_notice")],
    )
    assert supplier.regulatory_intelligence_status == "adverse_report_found"


def test_supplier_evidence_rejects_naive_timestamps():
    with pytest.raises(ValidationError):
        SupplierEvidence(
            evidence_type="business_website",
            source_name="Example source",
            observed_at=datetime(2026, 12, 19, 12, 0),
            checked_at=NOW,
        )


def test_unknown_fields_are_rejected():
    with pytest.raises(ValidationError):
        SupplierRecord(
            supplier_id="supplier-8",
            public_name="Example Pharma",
            verified=True,
        )
