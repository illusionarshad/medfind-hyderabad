from datetime import datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from api.evidence_models import (
    NPPAPriceEvidence,
    PrintedPackMRPEvidence,
    RetailerListingEvidence,
)


NOW = datetime(2026, 12, 19, 10, 0, tzinfo=timezone.utc)


def test_printed_mrp_requires_exact_pack_identity_and_direct_evidence():
    item = PrintedPackMRPEvidence(
        evidence_id="mrp-1",
        pack_identity_id="pack-1",
        identity_match_status="exact",
        amount=Decimal("125.00"),
        source_name="Physical pack inspection",
        observed_at=NOW,
        evidence_reference="private-evidence://photo-record-1",
        verification_status="pack_checked",
    )
    assert item.evidence_type == "printed_pack_mrp"
    assert item.price_basis == "printed_pack_mrp"
    assert item.amount == Decimal("125.00")


def test_printed_mrp_rejects_partial_pack_match():
    with pytest.raises(ValidationError):
        PrintedPackMRPEvidence(
            evidence_id="mrp-2",
            pack_identity_id="pack-1",
            identity_match_status="partial",
            amount="125",
            source_name="Physical pack inspection",
            observed_at=NOW,
            evidence_reference="inspection-2",
        )


def test_nppa_ceiling_price_is_not_a_printed_mrp():
    item = NPPAPriceEvidence(
        evidence_id="nppa-1",
        identity_match_status="partial",
        amount="12.50",
        source_name="NPPA",
        source_reference="official document reference",
        source_url="https://example.gov.in/notice",
        observed_at=NOW,
        price_basis="ceiling_price",
        document_identifier="ORDER-REFERENCE",
        applicability_wording="Scope as stated in the referenced order",
    )
    assert item.evidence_type == "nppa_price"
    assert item.price_basis == "ceiling_price"
    assert not hasattr(item, "retailer_name")


def test_nppa_exact_match_requires_pack_reference():
    with pytest.raises(ValidationError):
        NPPAPriceEvidence(
            evidence_id="nppa-2",
            identity_match_status="exact",
            amount="12.50",
            source_name="NPPA",
            observed_at=NOW,
            price_basis="ceiling_price",
            document_identifier="ORDER-REFERENCE",
            applicability_wording="Scope as stated in the referenced order",
        )


def test_nppa_rejects_reversed_effective_window():
    with pytest.raises(ValidationError):
        NPPAPriceEvidence(
            evidence_id="nppa-3",
            identity_match_status="unresolved",
            amount="12.50",
            source_name="NPPA",
            observed_at=NOW,
            price_basis="ceiling_price",
            document_identifier="ORDER-REFERENCE",
            applicability_wording="Scope as stated in the referenced order",
            effective_from=datetime(2026, 12, 20, tzinfo=timezone.utc),
            effective_to=datetime(2026, 12, 1, tzinfo=timezone.utc),
        )


def test_retailer_listing_keeps_availability_separate():
    item = RetailerListingEvidence(
        evidence_id="retail-1",
        identity_match_status="unresolved",
        amount="99.99",
        source_name="Example retailer",
        observed_at=NOW,
        retailer_name="Example retailer",
        listing_url="https://example.com/product",
        pack_quantity_text="pack wording as listed",
        availability_status="not_stated",
    )
    assert item.evidence_type == "retailer_listing"
    assert item.price_basis == "retailer_listed_selling_price"
    assert item.availability_status == "not_stated"


@pytest.mark.parametrize("amount", ["0", "-1", "not-a-price"])
def test_all_evidence_types_reject_invalid_amounts(amount):
    with pytest.raises(ValidationError):
        RetailerListingEvidence(
            evidence_id="retail-invalid",
            identity_match_status="unresolved",
            amount=amount,
            source_name="Example retailer",
            observed_at=NOW,
            retailer_name="Example retailer",
            listing_url="https://example.com/product",
            pack_quantity_text="pack wording",
        )


def test_timestamps_must_be_timezone_aware():
    with pytest.raises(ValidationError):
        RetailerListingEvidence(
            evidence_id="retail-naive-time",
            identity_match_status="unresolved",
            amount="99.99",
            source_name="Example retailer",
            observed_at=datetime(2026, 12, 19, 10, 0),
            retailer_name="Example retailer",
            listing_url="https://example.com/product",
            pack_quantity_text="pack wording",
        )


def test_evidence_models_reject_unexpected_fields():
    with pytest.raises(ValidationError):
        RetailerListingEvidence(
            evidence_id="retail-mislabelled",
            identity_match_status="unresolved",
            amount="99.99",
            source_name="Example retailer",
            observed_at=NOW,
            retailer_name="Example retailer",
            listing_url="https://example.com/product",
            pack_quantity_text="pack wording",
            nppa_ceiling_price=True,
        )



def test_nppa_dates_must_be_timezone_aware():
    with pytest.raises(ValidationError):
        NPPAPriceEvidence(
            evidence_id="nppa-naive-date",
            identity_match_status="unresolved",
            amount="12.50",
            source_name="NPPA",
            observed_at=NOW,
            price_basis="ceiling_price",
            document_identifier="ORDER-REFERENCE",
            applicability_wording="Scope as stated in the referenced order",
            effective_from=datetime(2026, 12, 1),
        )


def test_exact_retailer_match_requires_pack_identity():
    with pytest.raises(ValidationError):
        RetailerListingEvidence(
            evidence_id="retail-exact-without-pack",
            identity_match_status="exact",
            amount="99.99",
            source_name="Example retailer",
            observed_at=NOW,
            retailer_name="Example retailer",
            listing_url="https://example.com/product",
            pack_quantity_text="pack wording",
        )
