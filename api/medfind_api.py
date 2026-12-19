"""Read-only MedFind API over a privately imported CDCI SQLite database.

This service intentionally exposes medicine identity/reference fields only. It
does not provide clinical advice, price, stock, or distributor authorisation.
"""
from __future__ import annotations

import ipaddress
import os
import secrets
import sqlite3
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from api import disb_client

DB_PATH = Path(os.getenv("MEDFIND_DB_PATH", "private-data/medfind_cdci.sqlite"))
SOURCE_RELEASE = os.getenv("MEDFIND_SOURCE_RELEASE", "NRCeS CDCI Flat Files (December 2026)")
API_KEY = os.getenv("MEDFIND_API_KEY", "").strip()
LOCAL_ONLY = os.getenv("MEDFIND_LOCAL_ONLY", "").strip().lower() in {"1", "true", "yes"}
LOCAL_APP_PATH = Path(__file__).resolve().parent.parent / "local_app" / "index.html"


def _is_loopback_host(host: str | None) -> bool:
    """Return true only for a literal loopback IP address."""
    if not host:
        return False
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _authorize_search(x_api_key: str | None, client_host: str | None) -> None:
    """Require a server key, or explicit local-only mode from loopback clients."""
    if API_KEY:
        if not x_api_key or not secrets.compare_digest(x_api_key, API_KEY):
            raise HTTPException(status_code=401, detail="Invalid or missing API key")
        return
    if LOCAL_ONLY and _is_loopback_host(client_host):
        return
    raise HTTPException(status_code=503, detail="Search API authentication is not configured")


def parse_cors_origins(raw: str | None) -> list[str]:
    """Parse an explicit browser-origin allow-list; wildcard origins are forbidden."""
    origins = [origin.strip().rstrip("/") for origin in (raw or "").split(",") if origin.strip()]
    if "*" in origins:
        raise ValueError("Wildcard CORS origins are not allowed; configure explicit origins.")
    return list(dict.fromkeys(origins))


CORS_ORIGINS = parse_cors_origins(os.getenv("MEDFIND_CORS_ORIGINS"))
app = FastAPI(
    title="MedFind Hyderabad Reference API",
    version="0.2.0",
    description="Read-only medicine identity search. Not a price, stock, or prescribing service.",
)

# Browser access is disabled by default. Configure MEDFIND_CORS_ORIGINS with
# comma-separated exact origins only when a reviewed frontend is ready.
if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-API-Key"],
        max_age=600,
    )


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=100, description="Brand, product, or generic name")
    limit: int = Field(default=20, ge=1, le=50)


class EnrichedSearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=100, description="Brand, product, or generic name")
    limit: int = Field(default=5, ge=1, le=10, description="Maximum CDCI matches to enrich; each can trigger DISB lookups")


def _connect() -> sqlite3.Connection:
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"Reference database not found at {DB_PATH}")
    connection = sqlite3.connect(f"file:{DB_PATH.resolve()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    return connection


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _like(value: str) -> str:
    return f"%{_escape_like(value)}%"


def _prefix(value: str) -> str:
    return f"{_escape_like(value)}%"


def _fts_query(value: str) -> str:
    """Build a literal FTS5 phrase query across the three searchable name fields."""
    phrase = '"' + value.replace('"', '""') + '"'
    return (
        f"brand_name : {phrase} OR "
        f"product_name : {phrase} OR "
        f"generic_name : {phrase}"
    )


def _match_basis(row: sqlite3.Row, query: str) -> str:
    """Explain the text match; this is not a clinical or substitution equivalence."""
    needle = query.casefold()
    brand = (row["brand_name"] or "").casefold()
    product = (row["product_name"] or "").casefold()
    generic = (row["generic_name"] or "").casefold()
    if brand == needle:
        return "exact_brand_name"
    if product == needle:
        return "exact_product_name"
    if brand.startswith(needle):
        return "brand_name_prefix"
    if product.startswith(needle):
        return "product_name_prefix"
    if generic.startswith(needle):
        return "generic_name_prefix"
    if needle in generic:
        return "generic_name_contains"
    return "brand_or_product_name_contains"


def _lookup_names(connection: sqlite3.Connection, table: str, id_column: str, name_column: str, ids: list[str]) -> list[str]:
    if not ids:
        return []
    # Preserve the order of identifiers supplied by the source generic record.
    names = []
    for identifier in ids:
        row = connection.execute(
            f"SELECT {name_column} FROM {table} WHERE {id_column} = ?",
            (identifier,),
        ).fetchone()
        if row and row[0] and row[0] not in names:
            names.append(row[0])
    return names


def search_reference(query: str, limit: int = 20) -> list[dict[str, Any]]:
    query = query.strip()
    if len(query) < 2:
        raise ValueError("Enter at least two characters.")
    if len(query) > 100:
        raise ValueError("Search query is too long.")
    if not 1 <= limit <= 50:
        raise ValueError("Limit must be between 1 and 50.")

    connection = _connect()
    try:
        pattern = _like(query)
        prefix = _prefix(query)
        has_fts = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'brand_search'"
        ).fetchone() is not None
        use_fts = has_fts and len(query) >= 3

        if use_fts:
            search_condition = (
                "b.identifier IN (SELECT brand_id FROM brand_search "
                "WHERE brand_search MATCH ?)"
            )
            search_params = (_fts_query(query),)
        else:
            search_condition = (
                "(b.brand_name LIKE ? ESCAPE '\\' "
                "OR p.product_name LIKE ? ESCAPE '\\' "
                "OR g.generic_name LIKE ? ESCAPE '\\')"
            )
            search_params = (pattern, pattern, pattern)

        sql = f"""
            SELECT
                b.identifier AS brand_id,
                b.brand_name,
                b.product_identifier,
                b.supplier_identifier,
                b.generic_identifier,
                b.license_number,
                b.license_status,
                b.last_updated_on AS brand_updated,
                p.product_name,
                s.supplier_name AS source_supplier_name,
                g.generic_name,
                g.substance_identifier,
                g.route_of_administration,
                g.dose_form,
                g.last_updated_on AS generic_updated
            FROM brand b
            LEFT JOIN product p ON p.identifier = b.product_identifier
            LEFT JOIN supplier s ON s.identifier = b.supplier_identifier
            LEFT JOIN generic g ON g.identifier = b.generic_identifier
            WHERE {search_condition}
            ORDER BY
                CASE
                    WHEN lower(b.brand_name) = lower(?) THEN 0
                    WHEN lower(p.product_name) = lower(?) THEN 1
                    WHEN lower(b.brand_name) LIKE lower(?) ESCAPE '\\' THEN 2
                    WHEN lower(p.product_name) LIKE lower(?) ESCAPE '\\' THEN 3
                    WHEN lower(g.generic_name) LIKE lower(?) ESCAPE '\\' THEN 4
                    ELSE 5
                END,
                b.brand_name COLLATE NOCASE,
                b.identifier
            LIMIT ?
        """
        rows = connection.execute(
            sql,
            (*search_params, query, query, prefix, prefix, prefix, limit),
        ).fetchall()

        results: list[dict[str, Any]] = []
        for row in rows:
            substance_ids = [x for x in (row["substance_identifier"] or "").split("+") if x]
            route_ids = [x for x in (row["route_of_administration"] or "").split("+") if x]
            dose_form_ids = [x for x in (row["dose_form"] or "").split("+") if x]
            composition_names = _lookup_names(connection, "substance", "identifier", "substance_name", substance_ids)
            route_names = _lookup_names(connection, "route", "identifier", "route_of_administration", route_ids)
            dose_forms = _lookup_names(connection, "drug_form", "identifier", "dose_form", dose_form_ids)
            identity_gaps = [
                "Strength is not supplied as a separate structured field; use the generic source wording verbatim and do not infer a normalized strength.",
                "Pack size is not supplied in this reference source; verify the exact physical pack separately.",
            ]
            if not dose_form_ids or len(dose_forms) != len(dose_form_ids):
                identity_gaps.append("One or more dosage-form links are missing or unresolved in the source.")
            if not substance_ids or len(composition_names) != len(substance_ids):
                identity_gaps.append("One or more ingredient links are missing or unresolved in the source.")

            results.append({
                "source": SOURCE_RELEASE,
                "match_basis": _match_basis(row, query),
                "source_identity_status": "partial_source_identity",
                "identity_gaps": identity_gaps,
                "strength": {"value": None, "status": "not_separately_structured_in_source"},
                "pack_size": {"value": None, "status": "not_supplied_in_source"},
                "brand_id": row["brand_id"],
                "brand_name": row["brand_name"],
                "product_id": row["product_identifier"],
                "product_name": row["product_name"],
                "generic_id": row["generic_identifier"],
                "generic_name": row["generic_name"],
                "composition_source_ids": substance_ids,
                "composition_source_names": composition_names,
                "route_source_ids": route_ids,
                "route_names": route_names,
                "dose_form_source_ids": dose_form_ids,
                "dose_forms": dose_forms,
                "source_supplier_id": row["supplier_identifier"],
                "source_supplier_name": row["source_supplier_name"],
                "license_number": row["license_number"] or None,
                "license_status": row["license_status"] or "NOT_SUPPLIED",
                "brand_source_updated": row["brand_updated"] or None,
                "generic_source_updated": row["generic_updated"] or None,
                "limitations": [
                    "Text match basis is not proof that two products are clinically equivalent.",
                    "Reference identity only; verify the exact physical pack, strength, dosage form, and pack size.",
                    "License status is reproduced from the source and is not independently verified.",
                    "Source supplier is not evidence of Hyderabad presence, stock, or authorised distributorship.",
                    "No current MRP, retail price, or live availability is provided.",
                ],
            })
        return results
    finally:
        connection.close()


@app.get("/", include_in_schema=False)
def local_app(request: Request):
    """Serve the local search UI only to loopback clients in explicit local mode."""
    if not LOCAL_ONLY or not request.client or not _is_loopback_host(request.client.host):
        raise HTTPException(status_code=404, detail="Not found")
    if not LOCAL_APP_PATH.is_file():
        raise HTTPException(status_code=503, detail="Local search interface is not installed")
    return FileResponse(LOCAL_APP_PATH, media_type="text/html")

@app.get("/v1/health")
def health() -> dict[str, str]:
    try:
        connection = _connect()
        try:
            connection.execute("SELECT 1").fetchone()
        finally:
            connection.close()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Reference database unavailable") from exc
    return {"status": "ok", "source": SOURCE_RELEASE, "mode": "read-only"}


@app.post("/v1/search")
def search(
    search_request: SearchRequest,
    request: Request,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> dict[str, Any]:
    _authorize_search(x_api_key, request.client.host if request.client else None)
    try:
        matches = search_reference(search_request.query, search_request.limit)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail="Reference database is not installed") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "query": search_request.query.strip(),
        "count": len(matches),
        "source": SOURCE_RELEASE,
        "results": matches,
        "disclaimer": "Reference search only. Not clinical advice, a price quote, stock confirmation, or distributor authorisation.",
    }



def _disb_lookup(resource: str, sctid: str, x_api_key: str | None) -> dict[str, Any]:
    if not API_KEY:
        raise HTTPException(status_code=503, detail="Search API authentication is not configured")
    if not x_api_key or not secrets.compare_digest(x_api_key, API_KEY):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    try:
        records = disb_client.fetch_disb_resource(resource, sctid)
    except disb_client.DisbNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail="DISB reference service is not configured") from exc
    except disb_client.DisbNotFoundError as exc:
        raise HTTPException(status_code=404, detail="No DISB record for this identifier") from exc
    except disb_client.DisbUpstreamError as exc:
        raise HTTPException(status_code=502, detail="DISB reference service is unavailable or returned invalid data") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        "source": "NRCeS DISB v1.26",
        "resource": resource,
        "sctid": sctid,
        "count": len(records),
        "results": records,
        "limitations": [
            "Reference content only; not clinical advice or a prescribing recommendation.",
            "Source fields and update dates are returned as supplied and are not independently validated.",
            "No pack-size, MRP, retail-price, live-stock, local-distributor, or authorisation confirmation is provided by this lookup.",
        ],
    }


@app.get("/v1/disb/medicine/{sctid}")
def disb_medicine(
    sctid: str,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> dict[str, Any]:
    return _disb_lookup("medicine", sctid, x_api_key)


@app.get("/v1/disb/generic/{sctid}")
def disb_generic(
    sctid: str,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> dict[str, Any]:
    return _disb_lookup("generic", sctid, x_api_key)


@app.get("/v1/disb/substance/{sctid}")
def disb_substance(
    sctid: str,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> dict[str, Any]:
    return _disb_lookup("substance", sctid, x_api_key)



def _enrich_cdci_match(match: dict[str, Any]) -> dict[str, Any]:
    """Attach DISB detail without replacing or silently reconciling CDCI identity."""
    item = dict(match)
    item["disb_enrichment"] = {
        "status": "not_attempted",
        "medicine_records": [],
        "limitations": [
            "CDCI and DISB values are preserved separately; no source value is silently overwritten.",
            "A matching generic identifier is a source cross-reference, not clinical equivalence or pack identity.",
            "Pack size, MRP, retail price, stock, local supplier and authorisation are not supplied by this enrichment.",
        ],
    }
    brand_id = str(match.get("brand_id") or "")
    if not brand_id.isdigit():
        item["disb_enrichment"]["status"] = "cdci_brand_identifier_not_usable_as_sctid"
        return item

    try:
        medicine_records = disb_client.fetch_disb_resource("medicine", brand_id)
    except disb_client.DisbNotFoundError:
        item["disb_enrichment"]["status"] = "medicine_not_found_in_disb"
        return item
    except disb_client.DisbNotConfiguredError:
        item["disb_enrichment"]["status"] = "disb_not_configured"
        return item
    except disb_client.DisbUpstreamError:
        item["disb_enrichment"]["status"] = "disb_unavailable"
        return item
    except ValueError:
        item["disb_enrichment"]["status"] = "disb_configuration_error"
        return item

    enriched_medicines = []
    for medicine in medicine_records:
        medicine_sctid = str(medicine.get("medicineSctid") or "")
        generic_ref = medicine.get("generic")
        generic_sctid = str(generic_ref.get("sctid") or "") if isinstance(generic_ref, dict) else ""
        record = {
            "medicine": medicine,
            "medicine_identifier_match": medicine_sctid == brand_id if medicine_sctid else False,
            "generic_identifier": generic_sctid or None,
            "cdci_generic_identifier_match": (
                generic_sctid == str(match.get("generic_id"))
                if generic_sctid and match.get("generic_id") is not None else None
            ),
            "generic_records": [],
            "generic_lookup_status": "not_attempted",
        }
        if not medicine_sctid or medicine_sctid != brand_id:
            record["generic_lookup_status"] = "medicine_identifier_mismatch_or_missing"
        elif not generic_sctid:
            record["generic_lookup_status"] = "generic_identifier_not_supplied_by_disb"
        else:
            try:
                record["generic_records"] = disb_client.fetch_disb_resource("generic", generic_sctid)
                record["generic_lookup_status"] = "found" if record["generic_records"] else "no_record_returned"
            except disb_client.DisbNotFoundError:
                record["generic_lookup_status"] = "generic_not_found_in_disb"
            except disb_client.DisbNotConfiguredError:
                record["generic_lookup_status"] = "disb_not_configured"
            except disb_client.DisbUpstreamError:
                record["generic_lookup_status"] = "disb_unavailable"
            except ValueError:
                record["generic_lookup_status"] = "disb_configuration_error"
        enriched_medicines.append(record)

    item["disb_enrichment"] = {
        "status": "found" if enriched_medicines else "no_medicine_record_returned",
        "medicine_records": enriched_medicines,
        "limitations": [
            "CDCI and DISB values are preserved separately; no source value is silently overwritten.",
            "A matching generic identifier is a source cross-reference, not clinical equivalence or pack identity.",
            "Pack size, MRP, retail price, stock, local supplier and authorisation are not supplied by this enrichment.",
        ],
    }
    return item


@app.post("/v1/search/enriched")
def search_enriched(
    request: EnrichedSearchRequest,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> dict[str, Any]:
    if not API_KEY:
        raise HTTPException(status_code=503, detail="Search API authentication is not configured")
    if not x_api_key or not secrets.compare_digest(x_api_key, API_KEY):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    try:
        matches = search_reference(request.query, request.limit)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail="Reference database is not installed") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    enriched = [_enrich_cdci_match(match) for match in matches]
    return {
        "query": request.query.strip(),
        "count": len(enriched),
        "source": SOURCE_RELEASE,
        "disb_source": "NRCeS DISB v1.26",
        "results": enriched,
        "disclaimer": "Reference identity enrichment only. Not clinical advice, a substitution recommendation, a price quote, stock confirmation, or distributor authorisation.",
    }
