import json
from urllib.error import HTTPError, URLError
from io import BytesIO

import pytest

from api import disb_client


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


def test_fetch_disb_generic_preserves_raw_source_fields(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        seen["timeout"] = timeout
        seen["accept"] = request.get_header("Accept")
        return FakeResponse(json.dumps([{"genericSctid": "123", "composition": [{"strength": "2/1"}]}]).encode())

    monkeypatch.setattr(disb_client, "urlopen", fake_urlopen)
    result = disb_client.fetch_disb_resource("generic", "123", base_url="http://127.0.0.1:9090", timeout=2)
    assert result[0]["composition"][0]["strength"] == "2/1"
    assert seen == {
        "url": "http://127.0.0.1:9090/dis/generic/123",
        "timeout": 2,
        "accept": "application/json",
    }


@pytest.mark.parametrize("resource,sctid", [
    ("../../etc/passwd", "123"),
    ("medicine", "../123"),
    ("medicine", "123?x=1"),
    ("medicine", ""),
])
def test_fetch_disb_rejects_untrusted_path_parts(resource, sctid):
    with pytest.raises(ValueError):
        disb_client.fetch_disb_resource(resource, sctid, base_url="http://localhost:9090")


@pytest.mark.parametrize("base_url", [
    "localhost:9090",
    "ftp://localhost:9090",
    "http://user:pass@localhost:9090",
    "http://localhost:9090?x=1",
])
def test_fetch_disb_rejects_unsafe_base_url(base_url):
    with pytest.raises(ValueError):
        disb_client.fetch_disb_resource("medicine", "123", base_url=base_url)


def test_fetch_disb_requires_configuration():
    with pytest.raises(disb_client.DisbNotConfiguredError):
        disb_client.fetch_disb_resource("medicine", "123", base_url="")


def test_fetch_disb_maps_not_found(monkeypatch):
    def fail(*args, **kwargs):
        raise HTTPError("url", 404, "not found", {}, None)

    monkeypatch.setattr(disb_client, "urlopen", fail)
    with pytest.raises(disb_client.DisbNotFoundError):
        disb_client.fetch_disb_resource("medicine", "123", base_url="http://localhost:9090")


def test_fetch_disb_maps_network_failure(monkeypatch):
    def fail(*args, **kwargs):
        raise URLError("offline")

    monkeypatch.setattr(disb_client, "urlopen", fail)
    with pytest.raises(disb_client.DisbUpstreamError, match="timed out"):
        disb_client.fetch_disb_resource("medicine", "123", base_url="http://localhost:9090")


@pytest.mark.parametrize("payload", [b"not-json", b'{"unexpected":"object"}', b"[1,2]"])
def test_fetch_disb_rejects_invalid_payloads(monkeypatch, payload):
    monkeypatch.setattr(disb_client, "urlopen", lambda *args, **kwargs: FakeResponse(payload))
    with pytest.raises(disb_client.DisbUpstreamError):
        disb_client.fetch_disb_resource("medicine", "123", base_url="http://localhost:9090")
