import sqlite3

import pytest

from fastapi.testclient import TestClient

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
        CREATE VIRTUAL TABLE brand_search USING fts5(
            brand_id UNINDEXED, brand_name, product_name, generic_name, tokenize='trigram'
        );
        INSERT INTO brand_search VALUES (
            'b1', 'Example 500 mg tablet', 'Example 500 mg tablet',
            'Example ingredient 500 mg tablet'
        );
    """)
    con.commit()
    con.close()
    monkeypatch.setattr(medfind_api, "DB_PATH", path)
    monkeypatch.setattr(medfind_api, "API_KEY", "test-only-key")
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
    assert item["source_identity_status"] == "partial_source_identity"
    assert item["strength"] == {"value": None, "status": "not_separately_structured_in_source"}
    assert item["pack_size"] == {"value": None, "status": "not_supplied_in_source"}
    assert any("Strength is not supplied" in gap for gap in item["identity_gaps"])
    assert any("Pack size is not supplied" in gap for gap in item["identity_gaps"])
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
    con.execute(
        "INSERT INTO brand_search VALUES ('b2', ?, ?, ?)",
        ("Example 500 mg tablet", "Example 500 mg tablet", "Example ingredient 500 mg tablet"),
    )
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



def test_search_http_endpoint_returns_contract_envelope(reference_db):
    client = TestClient(medfind_api.app)
    response = client.post("/v1/search", json={"query": "Example", "limit": 5}, headers={"X-API-Key": "test-only-key"})
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["results"][0]["match_basis"] == "brand_name_prefix"
    assert "disclaimer" in body


def test_search_http_endpoint_distinguishes_zero_matches(reference_db):
    client = TestClient(medfind_api.app)
    response = client.post("/v1/search", json={"query": "NoSuchMedicine", "limit": 5}, headers={"X-API-Key": "test-only-key"})
    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_health_endpoint_reports_missing_database_as_unavailable(tmp_path, monkeypatch):
    monkeypatch.setattr(medfind_api, "DB_PATH", tmp_path / "missing.sqlite")
    client = TestClient(medfind_api.app)
    response = client.get("/v1/health")
    assert response.status_code == 503


def test_search_http_endpoint_validates_request():
    client = TestClient(medfind_api.app)
    response = client.post("/v1/search", json={"query": "x", "limit": 5}, headers={"X-API-Key": "test-only-key"})
    assert response.status_code == 422


def test_cors_origin_parser_defaults_to_no_browser_origins():
    assert medfind_api.parse_cors_origins(None) == []
    assert medfind_api.parse_cors_origins("  https://example.com/ ,https://app.example.com ") == [
        "https://example.com",
        "https://app.example.com",
    ]


def test_cors_origin_parser_rejects_wildcard():
    with pytest.raises(ValueError, match="Wildcard CORS origins"):
        medfind_api.parse_cors_origins("*")


def test_search_endpoint_fails_closed_when_api_key_is_not_configured(reference_db, monkeypatch):
    monkeypatch.setattr(medfind_api, "API_KEY", "")
    response = TestClient(medfind_api.app).post("/v1/search", json={"query": "Example"})
    assert response.status_code == 503


def test_search_endpoint_rejects_missing_or_invalid_api_key(reference_db):
    client = TestClient(medfind_api.app)
    payload = {"query": "Example"}
    assert client.post("/v1/search", json=payload).status_code == 401
    assert client.post("/v1/search", json=payload, headers={"X-API-Key": "wrong"}).status_code == 401


def test_search_endpoint_accepts_configured_server_side_api_key(reference_db):
    response = TestClient(medfind_api.app).post(
        "/v1/search", json={"query": "Example"}, headers={"X-API-Key": "test-only-key"}
    )
    assert response.status_code == 200



def test_trigram_search_handles_literal_quotes_and_matches_same_record(reference_db):
    con = sqlite3.connect(reference_db)
    con.execute(
        "INSERT INTO brand VALUES (?,?,?,?,?,?,?,?)",
        ("b2", "O'Brien 250 mg", "p2", "s1", "g1", "", "UNKNOWN", "20261214"),
    )
    con.execute("INSERT INTO product VALUES ('p2',\"O'Brien 250 mg tablet\")")
    con.execute(
        "INSERT INTO brand_search VALUES ('b2', ?, ?, ?)",
        ("O'Brien 250 mg", "O'Brien 250 mg tablet", "Example ingredient 500 mg tablet"),
    )
    con.commit()
    con.close()

    results = medfind_api.search_reference("O'Brien", 10)
    assert [item["brand_id"] for item in results] == ["b2"]


def test_two_character_query_uses_legacy_search_path(reference_db):
    results = medfind_api.search_reference("Ex", 10)
    assert len(results) == 1
    assert results[0]["brand_id"] == "b1"



def test_disb_medicine_endpoint_returns_source_payload(reference_db, monkeypatch):
    monkeypatch.setattr(
        medfind_api.disb_client,
        "fetch_disb_resource",
        lambda resource, sctid: [{"medicineName": "Example 500 mg tablet", "licenseStatus": "UNKNOWN"}],
    )
    response = TestClient(medfind_api.app).get(
        "/v1/disb/medicine/123", headers={"X-API-Key": "test-only-key"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "NRCeS DISB v1.26"
    assert body["results"][0]["licenseStatus"] == "UNKNOWN"
    assert any("No pack-size" in item for item in body["limitations"])


def test_disb_endpoint_requires_api_key(reference_db):
    response = TestClient(medfind_api.app).get("/v1/disb/generic/123")
    assert response.status_code == 401


def test_disb_endpoint_fails_closed_without_server_key(reference_db, monkeypatch):
    monkeypatch.setattr(medfind_api, "API_KEY", "")
    response = TestClient(medfind_api.app).get(
        "/v1/disb/generic/123", headers={"X-API-Key": "anything"}
    )
    assert response.status_code == 503


def test_disb_endpoint_reports_unconfigured_service(reference_db, monkeypatch):
    def not_configured(*args, **kwargs):
        raise medfind_api.disb_client.DisbNotConfiguredError("not configured")

    monkeypatch.setattr(medfind_api.disb_client, "fetch_disb_resource", not_configured)
    response = TestClient(medfind_api.app).get(
        "/v1/disb/generic/123", headers={"X-API-Key": "test-only-key"}
    )
    assert response.status_code == 503


def test_disb_endpoint_rejects_invalid_identifier(reference_db):
    response = TestClient(medfind_api.app).get(
        "/v1/disb/medicine/not-a-number", headers={"X-API-Key": "test-only-key"}
    )
    assert response.status_code == 422


def test_disb_endpoint_maps_upstream_failure(reference_db, monkeypatch):
    def unavailable(*args, **kwargs):
        raise medfind_api.disb_client.DisbUpstreamError("offline")

    monkeypatch.setattr(medfind_api.disb_client, "fetch_disb_resource", unavailable)
    response = TestClient(medfind_api.app).get(
        "/v1/disb/substance/123", headers={"X-API-Key": "test-only-key"}
    )
    assert response.status_code == 502



def test_enriched_search_links_exact_medicine_and_generic_identifiers(reference_db, monkeypatch):
    monkeypatch.setattr(
        medfind_api,
        "search_reference",
        lambda query, limit: [{
            "brand_id": "1855811000189105",
            "brand_name": "Esval-Sure",
            "generic_id": "325533008",
            "generic_name": "estradiol valerate 2 mg oral tablet",
        }],
    )

    def fake_disb(resource, sctid):
        if resource == "medicine":
            assert sctid == "1855811000189105"
            return [{
                "medicineSctid": "1855811000189105",
                "medicineName": "Esval-Sure 2 mg oral tablet",
                "generic": {"sctid": "325533008", "genericName": "estradiol valerate 2 mg oral tablet"},
                "manufacturer": {"manufacturerName": "Fertilesure Pharma"},
                "licenseStatus": "UNKNOWN",
            }]
        assert resource == "generic"
        assert sctid == "325533008"
        return [{
            "genericSctid": "325533008",
            "composition": [{"substanceSctid": "96350008", "substanceName": "estradiol valerate", "unit": "milligram/Tablet", "strength": "2/1"}],
            "doseForm": "Oral tablet",
            "routeOfAdministration": "Oral route",
        }]

    monkeypatch.setattr(medfind_api.disb_client, "fetch_disb_resource", fake_disb)
    response = TestClient(medfind_api.app).post(
        "/v1/search/enriched",
        json={"query": "Esval-Sure", "limit": 1},
        headers={"X-API-Key": "test-only-key"},
    )
    assert response.status_code == 200
    item = response.json()["results"][0]
    detail = item["disb_enrichment"]["medicine_records"][0]
    assert item["brand_id"] == "1855811000189105"
    assert detail["medicine_identifier_match"] is True
    assert detail["cdci_generic_identifier_match"] is True
    assert detail["generic_records"][0]["composition"][0]["strength"] == "2/1"
    assert detail["medicine"]["licenseStatus"] == "UNKNOWN"


def test_enriched_search_does_not_follow_mismatched_medicine_identifier(reference_db, monkeypatch):
    monkeypatch.setattr(
        medfind_api,
        "search_reference",
        lambda query, limit: [{"brand_id": "1855811000189105", "generic_id": "325533008"}],
    )
    calls = []

    def fake_disb(resource, sctid):
        calls.append((resource, sctid))
        return [{"medicineSctid": "999999999", "generic": {"sctid": "325533008"}}]

    monkeypatch.setattr(medfind_api.disb_client, "fetch_disb_resource", fake_disb)
    response = TestClient(medfind_api.app).post(
        "/v1/search/enriched", json={"query": "Esval-Sure"},
        headers={"X-API-Key": "test-only-key"},
    )
    detail = response.json()["results"][0]["disb_enrichment"]["medicine_records"][0]
    assert detail["medicine_identifier_match"] is False
    assert detail["generic_lookup_status"] == "medicine_identifier_mismatch_or_missing"
    assert calls == [("medicine", "1855811000189105")]


def test_enriched_search_labels_missing_disb_record(reference_db, monkeypatch):
    monkeypatch.setattr(
        medfind_api,
        "search_reference",
        lambda query, limit: [{"brand_id": "1855811000189105", "generic_id": "325533008"}],
    )

    def missing(resource, sctid):
        raise medfind_api.disb_client.DisbNotFoundError("missing")

    monkeypatch.setattr(medfind_api.disb_client, "fetch_disb_resource", missing)
    response = TestClient(medfind_api.app).post(
        "/v1/search/enriched", json={"query": "Esval-Sure"},
        headers={"X-API-Key": "test-only-key"},
    )
    assert response.status_code == 200
    assert response.json()["results"][0]["disb_enrichment"]["status"] == "medicine_not_found_in_disb"


def test_enriched_search_requires_authentication(reference_db):
    response = TestClient(medfind_api.app).post(
        "/v1/search/enriched", json={"query": "Example"}
    )
    assert response.status_code == 401


def test_enriched_search_limits_disb_fanout_to_ten_results(reference_db):
    response = TestClient(medfind_api.app).post(
        "/v1/search/enriched", json={"query": "Example", "limit": 11},
        headers={"X-API-Key": "test-only-key"},
    )
    assert response.status_code == 422


def test_local_only_mode_allows_loopback_search_without_browser_key(reference_db, monkeypatch):
    monkeypatch.setattr(medfind_api, "API_KEY", "")
    monkeypatch.setattr(medfind_api, "LOCAL_ONLY", True)
    client = TestClient(medfind_api.app, client=("127.0.0.1", 54321))
    response = client.post("/v1/search", json={"query": "Example"})
    assert response.status_code == 200
    assert response.json()["count"] == 1


def test_local_only_mode_rejects_non_loopback_clients(reference_db, monkeypatch):
    monkeypatch.setattr(medfind_api, "API_KEY", "")
    monkeypatch.setattr(medfind_api, "LOCAL_ONLY", True)
    client = TestClient(medfind_api.app, client=("192.0.2.10", 54321))
    response = client.post("/v1/search", json={"query": "Example"})
    assert response.status_code == 503


def test_local_app_is_only_served_to_loopback_clients(reference_db, monkeypatch, tmp_path):
    app_file = tmp_path / "index.html"
    app_file.write_text("<h1>Local MedFind</h1>", encoding="utf-8")
    monkeypatch.setattr(medfind_api, "LOCAL_APP_PATH", app_file)
    monkeypatch.setattr(medfind_api, "LOCAL_ONLY", True)
    local = TestClient(medfind_api.app, client=("127.0.0.1", 54321))
    remote = TestClient(medfind_api.app, client=("192.0.2.10", 54321))
    assert local.get("/").status_code == 200
    assert remote.get("/").status_code == 404


def test_loopback_host_validation_rejects_hostnames_and_forwarded_ip():
    assert medfind_api._is_loopback_host("127.0.0.1")
    assert medfind_api._is_loopback_host("::1")
    assert not medfind_api._is_loopback_host("localhost")
    assert not medfind_api._is_loopback_host("192.0.2.1")
    assert not medfind_api._is_loopback_host(None)
