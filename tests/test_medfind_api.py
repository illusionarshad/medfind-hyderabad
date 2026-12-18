import sqlite3

import pytest

from api import medfind_api


@pytest.fixture
def reference_db(tmp_path, monkeypatch):
    path = tmp_path / "test.sqlite"
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE brand (identifier TEXT, brand_name TEXT, product_identifier TEXT,
            supplier_identifier TEXT, generic_identifier TEXT, license_number TEXT,
            license_status TEXT, last_updated_on TEXT);
        CREATE TABLE product (identifier TEXT, product_name TEXT);
        CREATE TABLE supplier (identifier TEXT, supplier_name TEXT, country TEXT);
        CREATE TABLE generic (identifier TEXT, generic_name TEXT, substance_identifier TEXT,
            route_of_administration TEXT, dose_form TEXT, last_updated_on TEXT);
        CREATE TABLE substance (identifier TEXT, substance_name TEXT);
        CREATE TABLE route (identifier TEXT, route_of_administration TEXT);
        CREATE TABLE drug_form (identifier TEXT, dose_form TEXT);
        INSERT INTO brand VALUES ('b1','Example 500 mg tablet','p1','s1','g1','', 'UNKNOWN','20261214');
        INSERT INTO product VALUES ('p1','Example 500 mg tablet');
        INSERT INTO supplier VALUES ('s1','Example Source Supplier','IN');
        INSERT INTO generic VALUES ('g1','Example ingredient 500 mg tablet','sub1+sub2','r1','f1','20261211');
        INSERT INTO substance VALUES ('sub1','Ingredient A');
        INSERT INTO substance VALUES ('sub2','Ingredient B');
        INSERT INTO route VALUES ('r1','Oral route');
        INSERT INTO drug_form VALUES ('f1','Tablet');
    """)
    con.commit()
    con.close()
    monkeypatch.setattr(medfind_api, "DB_PATH", path)
    return path


def test_brand_search_returns_linked_identity_and_source_caveats(reference_db):
    results = medfind_api.search_reference("Example", 10)
    assert len(results) == 1
    item = results[0]
    assert item["brand_name"] == "Example 500 mg tablet"
    assert item["generic_name"] == "Example ingredient 500 mg tablet"
    assert item["composition_source_names"] == ["Ingredient A", "Ingredient B"]
    assert item["dose_forms"] == ["Tablet"]
    assert item["route_names"] == ["Oral route"]
    assert item["license_status"] == "UNKNOWN"
    assert item["match_basis"] == "brand_name_prefix"
    assert any("not evidence" in caveat for caveat in item["limitations"])
    assert "price" not in item


def test_exact_brand_is_ranked_first(reference_db):
    con = sqlite3.connect(reference_db)
    con.execute("INSERT INTO brand VALUES ('b2','Example Plus','p2','s1','g1','', 'UNKNOWN','20261214')")
    con.execute("INSERT INTO product VALUES ('p2','Example Plus')")
    con.commit()
    con.close()
    results = medfind_api.search_reference("Example 500 mg tablet", 10)
    assert results[0]["brand_id"] == "b1"
    assert results[0]["match_basis"] == "exact_brand_name"


def test_generic_search_is_labelled_as_contains_match(reference_db):
    results = medfind_api.search_reference("ingredient", 10)
    assert len(results) == 1
    assert results[0]["match_basis"] == "generic_name_contains"


def test_duplicate_brand_names_remain_separate_records(reference_db):
    con = sqlite3.connect(reference_db)
    con.execute("INSERT INTO brand VALUES ('b2','Example 500 mg tablet','p2','s1','g1','', 'UNKNOWN','20261214')")
    con.execute("INSERT INTO product VALUES ('p2','Example 500 mg tablet')")
    con.commit()
    con.close()
    results = medfind_api.search_reference("Example 500 mg tablet", 10)
    assert [item["brand_id"] for item in results] == ["b1", "b2"]


def test_like_wildcards_are_treated_as_literal_search_characters(reference_db):
    assert medfind_api._like("100%_test") == r"%100\%\_test%"


def test_short_search_is_rejected():
    with pytest.raises(ValueError):
        medfind_api.search_reference("x")


def test_limit_is_bounded():
    with pytest.raises(ValueError):
        medfind_api.search_reference("Example", 100)
