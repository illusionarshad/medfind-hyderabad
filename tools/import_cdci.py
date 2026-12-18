#!/usr/bin/env python3
"""Build a local SQLite reference database from the NRCeS CDCI flat-file ZIP.

The source ZIP is not redistributed by this script. All source columns and IDs
are preserved verbatim; this is an import/indexing utility, not a clinical validator.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import sqlite3
import zipfile
from datetime import datetime, timezone
from pathlib import Path

FILES = {
    "substance": "SubstanceMaster.txt",
    "generic": "GenericMaster.txt",
    "brand": "BrandMaster.txt",
    "product": "ProductMaster.txt",
    "supplier": "SupplierMaster.txt",
    "drug_form": "DrugFormMaster.txt",
    "route": "RouteOfAdministrationMaster.txt",
}

SOURCE_HEADERS = {
    "substance": ["Identifier", "Substance Name", "CAS Number", "UNII", "Substance Description", "Molecular Weight", "Toxicity", "SMILE", "InChI", "IUPAC Name", "Molecular Formula", "last_updated_on"],
    "generic": ["Identifier", "Generic Name", "Substance Identifier", "Route of Administration", "Dose Form", "Therapeutic Role", "Indication", "Contra Indication", "Interaction with Drugs", "Classification of Drugs", "Source/ Regulatory", "last_updated_on"],
    "brand": ["Identifier", "Brand Name", "Product Identifier", "Supplier Identifier", "Generic Identifier", "License Number", "License Status", "Excipient", "last_updated_on"],
    "product": ["Identifier", "Product Name"],
    "supplier": ["Identifier", "Supplier Name", "Country"],
    "drug_form": ["Identifier", "Dose Form"],
    "route": ["Identifier", "RouteOfAdministration"],
}

SCHEMA = {
    "substance": ["identifier", "substance_name", "cas_number", "unii", "substance_description", "molecular_weight", "toxicity", "smile", "inchi", "iupac_name", "molecular_formula", "last_updated_on"],
    "generic": ["identifier", "generic_name", "substance_identifier", "route_of_administration", "dose_form", "therapeutic_role", "indication", "contra_indication", "interaction_with_drugs", "classification_of_drugs", "source_regulatory", "last_updated_on"],
    "brand": ["identifier", "brand_name", "product_identifier", "supplier_identifier", "generic_identifier", "license_number", "license_status", "excipient", "last_updated_on"],
    "product": ["identifier", "product_name"],
    "supplier": ["identifier", "supplier_name", "country"],
    "drug_form": ["identifier", "dose_form"],
    "route": ["identifier", "route_of_administration"],
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def create_indexes(connection: sqlite3.Connection) -> None:
    """Add unique identity indexes and lookup indexes to the imported masters.

    The source release was checked for duplicate identifiers. Unique indexes
    make that invariant enforceable and accelerate all ID-based joins/lookups.
    """
    identifier_tables = (
        "substance", "generic", "brand", "product",
        "supplier", "drug_form", "route",
    )
    for table in identifier_tables:
        connection.execute(
            f'CREATE UNIQUE INDEX "ux_{table}_identifier" '
            f'ON "{table}"("identifier")'
        )

    lookup_indexes = (
        ("idx_brand_name", "brand", "brand_name"),
        ("idx_brand_generic", "brand", "generic_identifier"),
        ("idx_brand_product", "brand", "product_identifier"),
        ("idx_brand_supplier", "brand", "supplier_identifier"),
        ("idx_generic_name", "generic", "generic_name"),
        ("idx_product_name", "product", "product_name"),
        ("idx_substance_name", "substance", "substance_name"),
        ("idx_supplier_name", "supplier", "supplier_name"),
    )
    for name, table, column in lookup_indexes:
        connection.execute(f'CREATE INDEX "{name}" ON "{table}"("{column}")')


def normalize_source_row(row: list[str], expected_length: int, filename: str, line_number: int) -> list[str]:
    """Pad short source rows, but never silently discard non-empty extra columns."""
    if len(row) > expected_length and any(value.strip() for value in row[expected_length:]):
        raise ValueError(
            f"{filename}: unexpected non-empty extra column at line {line_number}"
        )
    values = row[:expected_length]
    values.extend([""] * (expected_length - len(values)))
    return [value or "" for value in values]


def create_search_index(connection: sqlite3.Connection) -> bool:
    """Build a trigram FTS index; return False only when SQLite lacks FTS5/trigram."""
    try:
        connection.execute(
            "CREATE VIRTUAL TABLE brand_search USING fts5("
            "brand_id UNINDEXED, brand_name, product_name, generic_name, "
            "tokenize='trigram')"
        )
    except sqlite3.OperationalError as exc:
        message = str(exc).lower()
        if "no such module: fts5" in message or "no such tokenizer: trigram" in message:
            return False
        raise
    connection.execute(
        """
        INSERT INTO brand_search(brand_id, brand_name, product_name, generic_name)
        SELECT b.identifier, b.brand_name, COALESCE(p.product_name, ''),
               COALESCE(g.generic_name, '')
        FROM brand b
        LEFT JOIN product p ON p.identifier = b.product_identifier
        LEFT JOIN generic g ON g.identifier = b.generic_identifier
        """
    )
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", required=True, type=Path, help="Official CDCI flat-file ZIP")
    parser.add_argument("--output", required=True, type=Path, help="Output SQLite database path")
    args = parser.parse_args()
    if not args.zip.is_file():
        parser.error(f"ZIP not found: {args.zip}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.zip.resolve() == args.output.resolve():
        parser.error("Input ZIP and output database paths must be different")

    # Build beside the destination and replace the previous database only after
    # every table, index, metadata row, and relationship diagnostic succeeds.
    temporary_output = args.output.with_name(f".{args.output.name}.building")
    if temporary_output.exists():
        temporary_output.unlink()

    counts: dict[str, int] = {}
    hashes: dict[str, str] = {}
    con = sqlite3.connect(temporary_output)
    try:
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA synchronous=NORMAL")
        con.execute("PRAGMA foreign_keys=OFF")
        with zipfile.ZipFile(args.zip) as archive:
            names = archive.namelist()
            for table, basename in FILES.items():
                matches = [name for name in names if name.endswith("/" + basename)]
                if len(matches) != 1:
                    raise ValueError(f"Expected exactly one {basename}; found {len(matches)}")
                raw = archive.read(matches[0])
                hashes[basename] = sha256(raw)
                rows = csv.reader(io.StringIO(raw.decode("utf-8-sig")), delimiter="\t")
                headers = next(rows, [])
                # A few source files have a trailing tab; ignore unnamed trailing columns.
                while headers and headers[-1] == "":
                    headers.pop()
                expected = SCHEMA[table]
                expected_headers = SOURCE_HEADERS[table]
                if headers != expected_headers:
                    raise ValueError(
                        f"{basename}: source header changed. Expected {expected_headers}; got {headers}"
                    )

                columns = ", ".join(f'"{column}" TEXT' for column in expected)
                con.execute(f'CREATE TABLE "{table}" ({columns})')
                placeholders = ",".join("?" for _ in expected)
                insert_sql = f'INSERT INTO "{table}" VALUES ({placeholders})'
                batch = []
                count = 0
                for line_number, row in enumerate(rows, start=2):
                    batch.append(normalize_source_row(row, len(headers), basename, line_number))
                    if len(batch) >= 2000:
                        con.executemany(insert_sql, batch)
                        count += len(batch)
                        batch.clear()
                if batch:
                    con.executemany(insert_sql, batch)
                    count += len(batch)
                counts[table] = count

        create_indexes(con)
        search_index_created = create_search_index(con)

        con.execute("CREATE TABLE import_metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        metadata = {
            "source_package": args.zip.name,
            "source_zip_sha256": sha256(args.zip.read_bytes()),
            "imported_at_utc": datetime.now(timezone.utc).isoformat(),
            "source_file_sha256": json.dumps(hashes, sort_keys=True),
            "record_counts": json.dumps(counts, sort_keys=True),
            "search_index_status": "fts5_trigram_ready" if search_index_created else "fts5_trigram_unavailable_legacy_search_only",
            "source_notice": "NRCeS/C-DAC CDCI Flat Files; consult included License.txt; SNOMED CT and brand/trade-name conditions apply.",
        }
        con.executemany("INSERT INTO import_metadata VALUES (?,?)", metadata.items())
        con.commit()

        checks = {
            "brand_generic_missing": "SELECT COUNT(*) FROM brand b LEFT JOIN generic g ON b.generic_identifier=g.identifier WHERE g.identifier IS NULL",
            "brand_product_missing": "SELECT COUNT(*) FROM brand b LEFT JOIN product p ON b.product_identifier=p.identifier WHERE p.identifier IS NULL",
            "brand_supplier_missing": "SELECT COUNT(*) FROM brand b LEFT JOIN supplier s ON b.supplier_identifier=s.identifier WHERE s.identifier IS NULL",
        }
        diagnostics = {key: con.execute(query).fetchone()[0] for key, query in checks.items()}
        print(json.dumps({
            "output": str(args.output),
            "counts": counts,
            "relationship_diagnostics": diagnostics,
            "zip_sha256": metadata["source_zip_sha256"],
        }, indent=2))
    finally:
        con.close()
    os.replace(temporary_output, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
