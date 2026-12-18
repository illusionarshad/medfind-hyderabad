"""Small, server-side client for the NRCeS DISB reference service.

The base URL is operator-configured. Never call this from browser code or expose
DISB directly to a public client.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

DISB_BASE_URL = os.getenv("MEDFIND_DISB_BASE_URL", "").strip().rstrip("/")
DISB_TIMEOUT_SECONDS = float(os.getenv("MEDFIND_DISB_TIMEOUT_SECONDS", "3"))
_ALLOWED_RESOURCES = {"medicine", "generic", "substance"}
_SCTID_PATTERN = re.compile(r"^[0-9]{1,20}$")


class DisbNotConfiguredError(RuntimeError):
    pass


class DisbNotFoundError(RuntimeError):
    pass


class DisbUpstreamError(RuntimeError):
    pass


def fetch_disb_resource(
    resource: str,
    sctid: str,
    *,
    base_url: str | None = None,
    timeout: float | None = None,
) -> list[dict[str, Any]]:
    """Fetch one DISB resource array, preserving source field names and values."""
    if resource not in _ALLOWED_RESOURCES:
        raise ValueError("Unsupported DISB resource.")
    if not _SCTID_PATTERN.fullmatch(str(sctid)):
        raise ValueError("Identifier must contain 1–20 digits.")

    configured_url = (DISB_BASE_URL if base_url is None else base_url).strip().rstrip("/")
    if not configured_url:
        raise DisbNotConfiguredError("DISB base URL is not configured.")

    parsed = urlsplit(configured_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("DISB base URL must be an absolute HTTP(S) URL.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("DISB base URL must not contain credentials, query, or fragment.")

    request = Request(
        f"{configured_url}/dis/{resource}/{sctid}",
        headers={"Accept": "application/json"},
        method="GET",
    )
    try:
        with urlopen(request, timeout=DISB_TIMEOUT_SECONDS if timeout is None else timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code == 404:
            raise DisbNotFoundError("DISB has no record for this identifier.") from exc
        raise DisbUpstreamError(f"DISB returned HTTP {exc.code}.") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise DisbUpstreamError("DISB could not be reached or timed out.") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DisbUpstreamError("DISB returned an invalid JSON response.") from exc

    if not isinstance(payload, list) or any(not isinstance(item, dict) for item in payload):
        raise DisbUpstreamError("DISB response did not match the expected array-of-objects contract.")
    return payload
