from datetime import datetime, timedelta, timezone

from api.supplier_review_queue import build_review_queue
from api.supplier_store import connect_database, initialize_database


def seed_supplier(connection, status="not_reviewed"):
    connection.execute(
        """INSERT INTO suppliers
        (supplier_id, public_name, current_review_status, created_at, updated_at)
        VALUES ('s1','Example Pharma',?,'2026-12-01T00:00:00+00:00','2026-12-01T00:00:00+00:00')""",
        (status,),
    )


def test_queue_flags_unreviewed_supplier_and_missing_odls(tmp_path):
    path = tmp_path / "supplier.sqlite"
    initialize_database(path)
    with connect_database(path) as db:
        seed_supplier(db)
        items = build_review_queue(db, as_of=datetime(2026, 12, 19, tzinfo=timezone.utc))
    assert {item.review_type for item in items} == {"supplier_profile", "odls_licence"}


def test_queue_flags_expired_odls_as_high_priority(tmp_path):
    path = tmp_path / "supplier.sqlite"
    initialize_database(path)
    with connect_database(path) as db:
        seed_supplier(db, "reviewed")
        db.execute(
            """INSERT INTO evidence_artifacts
            (evidence_id,supplier_id,evidence_type,source_name,captured_at,observed_at,
             checked_at,reviewer_id,evidence_summary)
            VALUES ('e1','s1','odls_result','ODLS','2026-01-01T00:00:00+00:00',
            '2026-01-01T00:00:00+00:00','2026-01-01T00:00:00+00:00','r1','Result')"""
        )
        db.execute(
            """INSERT INTO odls_licence_checks
            (check_id,supplier_id,evidence_id,portal_name,licence_type,licence_number,
             returned_legal_name,returned_premises_address,identity_match,result_status,
             checked_at,valid_until,reviewer_id)
            VALUES ('o1','s1','e1','Telangana ODLS Third-Party Verification','Wholesale',
            'DL-1','Example Pharma','Hyderabad','matched','active',
            '2026-12-01T00:00:00+00:00','2026-12-10T00:00:00+00:00','r1')"""
        )
        items = build_review_queue(db, as_of=datetime(2026, 12, 19, tzinfo=timezone.utc))
    odls = [item for item in items if item.review_type == "odls_licence"]
    assert len(odls) == 1
    assert odls[0].priority == "high"


def test_queue_flags_stale_availability_and_expiring_authorisation(tmp_path):
    path = tmp_path / "supplier.sqlite"
    initialize_database(path)
    with connect_database(path) as db:
        seed_supplier(db, "reviewed")
        db.execute(
            """INSERT INTO evidence_artifacts
            (evidence_id,supplier_id,evidence_type,source_name,captured_at,observed_at,
             checked_at,reviewer_id,evidence_summary)
            VALUES ('e1','s1','availability_confirmation','Supplier','2026-12-18T00:00:00+00:00',
            '2026-12-18T00:00:00+00:00','2026-12-18T00:00:00+00:00','r1','Confirmation')"""
        )
        db.execute(
            """INSERT INTO product_availability_checks
            (availability_id,supplier_id,evidence_id,brand_name,strength,dosage_form,pack_size,
             quantity_confirmed,availability,confirmed_at,confirmation_channel,reviewer_id,validity_minutes)
            VALUES ('av1','s1','e1','Brand','10 mg','tablet','10 tablets','2','available',
            '2026-12-18T00:00:00+00:00','supplier_official_email','r1',60)"""
        )
        db.execute(
            """INSERT INTO evidence_artifacts
            (evidence_id,supplier_id,evidence_type,source_name,captured_at,observed_at,
             checked_at,reviewer_id,evidence_summary)
            VALUES ('e2','s1','manufacturer_confirmation','Maker','2026-12-18T00:00:00+00:00',
            '2026-12-18T00:00:00+00:00','2026-12-18T00:00:00+00:00','r1','Letter')"""
        )
        db.execute(
            """INSERT INTO manufacturer_authorisations
            (authorisation_id,supplier_id,evidence_id,manufacturer_legal_name,supplier_legal_name,
             product_scope_json,territory,confirmation_channel,status,confirmed_at,valid_until,reviewer_id)
            VALUES ('ma1','s1','e2','Maker Ltd','Example Pharma','["Brand"]','Telangana',
            'manufacturer_official_email','confirmed','2026-12-18T00:00:00+00:00',
            '2026-12-25T00:00:00+00:00','r1')"""
        )
        items = build_review_queue(db, as_of=datetime(2026, 12, 19, tzinfo=timezone.utc))
    assert {item.review_type for item in items} == {"odls_licence", "product_availability", "manufacturer_authorisation"}


def test_queue_is_read_only_and_does_not_change_review_status(tmp_path):
    path = tmp_path / "supplier.sqlite"
    initialize_database(path)
    with connect_database(path) as db:
        seed_supplier(db)
        before = db.execute("SELECT current_review_status FROM suppliers").fetchone()[0]
        build_review_queue(db, as_of=datetime(2026, 12, 19, tzinfo=timezone.utc))
        after = db.execute("SELECT current_review_status FROM suppliers").fetchone()[0]
    assert before == after == "not_reviewed"


def test_queue_rejects_naive_time_and_invalid_thresholds(tmp_path):
    path = tmp_path / "supplier.sqlite"
    initialize_database(path)
    with connect_database(path) as db:
        try:
            build_review_queue(db, as_of=datetime(2026, 12, 19))
            assert False, "expected naive timestamp rejection"
        except ValueError:
            pass
        try:
            build_review_queue(db, as_of=datetime(2026, 12, 19, tzinfo=timezone.utc), odls_max_age_days=0)
            assert False, "expected threshold rejection"
        except ValueError:
            pass
