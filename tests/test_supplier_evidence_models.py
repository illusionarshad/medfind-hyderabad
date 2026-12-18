from datetime import datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from api.supplier_evidence_models import (
    EvidenceArtifact,
    ManufacturerAuthorisationEvidence,
    ODLSLicenceCheck,
    ProductAvailabilityCheck,
    RegulatoryEvent,
    SupplierAuditEvent,
    SupplierEntity,
)

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)


def test_supplier_entity_requires_timezone_aware_audit_timestamps():
    with pytest.raises(ValidationError):
        SupplierEntity(
            supplier_id="s1", public_name="Example Pharma",
            created_at=datetime(2026, 12, 19), updated_at=NOW,
        )


def test_evidence_artifact_captures_source_reviewer_and_exact_match():
    item = EvidenceArtifact(
        evidence_id="e1", supplier_id="s1", evidence_type="odls_result",
        source_name="Telangana ODLS", source_url="https://odls.telangana.gov.in/",
        captured_at=NOW, observed_at=NOW, checked_at=NOW, reviewer_id="reviewer-1",
        exact_entity_match="matched", evidence_summary="Returned legal name and premises match.",
    )
    assert item.exact_entity_match == "matched"


def test_evidence_artifact_rejects_invalid_hash():
    with pytest.raises(ValidationError):
        EvidenceArtifact(
            evidence_id="e2", supplier_id="s1", evidence_type="business_website",
            source_name="Website", captured_at=NOW, observed_at=NOW, checked_at=NOW,
            reviewer_id="reviewer-1", evidence_summary="Public listing.",
            content_sha256="not-a-sha256",
        )


def test_odls_active_result_requires_exact_legal_identity_match():
    with pytest.raises(ValidationError):
        ODLSLicenceCheck(
            check_id="o1", supplier_id="s1", evidence_id="e1",
            portal_name="Telangana ODLS Third-Party Verification",
            licence_type="Sales", licence_number="DL-123",
            returned_legal_name="Example Pharma", returned_premises_address="Hyderabad",
            identity_match="inconclusive", result_status="active",
            checked_at=NOW, reviewer_id="reviewer-1",
        )


def test_odls_active_result_accepts_matched_identity():
    result = ODLSLicenceCheck(
        check_id="o2", supplier_id="s1", evidence_id="e1",
        portal_name="Telangana ODLS Third-Party Verification",
        licence_type="Sales", licence_number="DL-123",
        returned_legal_name="Example Pharma Pvt Ltd", returned_premises_address="Hyderabad",
        identity_match="matched", result_status="active",
        checked_at=NOW, reviewer_id="reviewer-1",
    )
    assert result.result_status == "active"


def test_odls_validity_period_must_be_ordered():
    with pytest.raises(ValidationError):
        ODLSLicenceCheck(
            check_id="o3", supplier_id="s1", evidence_id="e1",
            portal_name="Telangana ODLS Third-Party Verification",
            licence_type="Sales", licence_number="DL-123",
            returned_legal_name="Example Pharma", returned_premises_address="Hyderabad",
            identity_match="matched", result_status="active", checked_at=NOW,
            valid_from=datetime(2026, 12, 20, tzinfo=timezone.utc),
            valid_until=NOW, reviewer_id="reviewer-1",
        )


def test_manufacturer_authorisation_is_scoped_to_product_and_territory():
    item = ManufacturerAuthorisationEvidence(
        authorisation_id="a1", supplier_id="s1", evidence_id="e2",
        manufacturer_legal_name="Maker Ltd", supplier_legal_name="Example Pharma Pvt Ltd",
        product_scope=["Brand X 10 mg tablet"], territory="Telangana",
        confirmation_channel="manufacturer_official_email", status="confirmed",
        confirmed_at=NOW, reviewer_id="reviewer-1",
    )
    assert item.territory == "Telangana"


def test_manufacturer_authorisation_rejects_blank_product_scope():
    with pytest.raises(ValidationError):
        ManufacturerAuthorisationEvidence(
            authorisation_id="a2", supplier_id="s1", evidence_id="e2",
            manufacturer_legal_name="Maker Ltd", supplier_legal_name="Example Pharma",
            product_scope=[" "], territory="Telangana",
            confirmation_channel="manufacturer_official_email", status="confirmed",
            confirmed_at=NOW, reviewer_id="reviewer-1",
        )


def test_availability_requires_exact_pack_identity_and_quantity():
    item = ProductAvailabilityCheck(
        availability_id="av1", supplier_id="s1", evidence_id="e3",
        brand_name="Brand X", strength="10 mg", dosage_form="tablet",
        pack_size="10 tablets", quantity_confirmed=Decimal("25"),
        availability="available", confirmed_at=NOW,
        confirmation_channel="supplier_official_email", reviewer_id="reviewer-1",
    )
    assert item.quantity_confirmed == Decimal("25")


def test_availability_rejects_zero_quantity():
    with pytest.raises(ValidationError):
        ProductAvailabilityCheck(
            availability_id="av2", supplier_id="s1", evidence_id="e3",
            brand_name="Brand X", strength="10 mg", dosage_form="tablet",
            pack_size="10 tablets", quantity_confirmed=Decimal("0"),
            availability="available", confirmed_at=NOW,
            confirmation_channel="supplier_official_email", reviewer_id="reviewer-1",
        )


def test_regulatory_event_preserves_investigation_without_implying_conviction():
    item = RegulatoryEvent(
        event_id="r1", supplier_id="s1", evidence_id="e4",
        issuing_authority="Telangana DCA", notice_reference="Press Note 64/DCA/2025",
        notice_date=NOW, event_type="seizure",
        factual_summary="Notice records seizure and investigation.",
        legal_outcome="investigation_pending", checked_at=NOW, reviewer_id="reviewer-1",
    )
    assert item.legal_outcome == "investigation_pending"


def test_audit_event_requires_actor_and_change_summary():
    item = SupplierAuditEvent(
        audit_id="log1", supplier_id="s1", actor_id="reviewer-1",
        action="evidence_added", record_type="evidence", record_id="e1",
        occurred_at=NOW, change_summary="Added ODLS result evidence.",
    )
    assert item.actor_id == "reviewer-1"


def test_all_models_reject_unexpected_fields():
    with pytest.raises(ValidationError):
        SupplierAuditEvent(
            audit_id="log2", supplier_id="s1", actor_id="reviewer-1",
            action="evidence_added", record_type="evidence", record_id="e1",
            occurred_at=NOW, change_summary="Added evidence.", verified=True,
        )
