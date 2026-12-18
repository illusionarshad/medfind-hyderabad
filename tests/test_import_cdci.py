import importlib.util
import sqlite3
import subprocess
import sys
import zipfile
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
IMPORTER = REPO_ROOT / "tools" / "import_cdci.py"


def test_failed_import_preserves_existing_database(tmp_path):
    source_zip = tmp_path / "bad-source.zip"
    output_db = tmp_path / "reference.sqlite"
    output_db.write_bytes(b"previous-good-database")

    with zipfile.ZipFile(source_zip, "w") as archive:
        # The first required table is present, but its header is deliberately invalid.
        archive.writestr("package/SubstanceMaster.txt", "wrong\theader\nvalue\tvalue\n")

    result = subprocess.run(
        [
            sys.executable,
            str(IMPORTER),
            "--zip",
            str(source_zip),
            "--output",
            str(output_db),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert "source header changed" in result.stderr
    assert output_db.read_bytes() == b"previous-good-database"


def test_importer_rejects_same_input_and_output_path_without_deleting_zip(tmp_path):
    source_zip = tmp_path / "source.zip"
    with zipfile.ZipFile(source_zip, "w") as archive:
        archive.writestr("package/placeholder.txt", "keep this archive")

    original_bytes = source_zip.read_bytes()
    result = subprocess.run(
        [
            sys.executable,
            str(IMPORTER),
            "--zip",
            str(source_zip),
            "--output",
            str(source_zip),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert "paths must be different" in result.stderr
    assert source_zip.read_bytes() == original_bytes



def test_importer_creates_unique_identifier_indexes_for_every_master():
    spec = importlib.util.spec_from_file_location("import_cdci", IMPORTER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    connection = sqlite3.connect(":memory:")
    tables = ("substance", "generic", "brand", "product", "supplier", "drug_form", "route")
    for table in tables:
        connection.execute(f'CREATE TABLE "{table}" (identifier TEXT, name TEXT)')
        connection.execute(f'INSERT INTO "{table}" VALUES (?, ?)', ("id-1", "first"))

    module.create_indexes(connection)

    index_names = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'index'"
        ).fetchall()
    }
    assert all(f"ux_{table}_identifier" in index_names for table in tables)
    assert "idx_brand_name" in index_names
    assert "idx_generic_name" in index_names

    for table in tables:
        try:
            connection.execute(f'INSERT INTO "{table}" VALUES (?, ?)', ("id-1", "duplicate"))
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError(f"Duplicate identifier was accepted in {table}")
    connection.close()



def test_search_index_builds_trigram_name_lookup():
    spec = importlib.util.spec_from_file_location("import_cdci", IMPORTER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    connection = sqlite3.connect(":memory:")
    connection.executescript("""
        CREATE TABLE brand (identifier TEXT, brand_name TEXT, product_identifier TEXT, generic_identifier TEXT);
        CREATE TABLE product (identifier TEXT, product_name TEXT);
        CREATE TABLE generic (identifier TEXT, generic_name TEXT);
        INSERT INTO brand VALUES ('b1', 'Safedox 200 mg', 'p1', 'g1');
        INSERT INTO product VALUES ('p1', 'Safedox 200 mg tablet');
        INSERT INTO generic VALUES ('g1', 'Cefpodoxime 200 mg tablet');
    """)
    module.create_search_index(connection)
    matches = connection.execute(
        "SELECT brand_id FROM brand_search WHERE brand_search MATCH ?",
        ('brand_name : "Safedox" OR product_name : "Safedox" OR generic_name : "Safedox"',),
    ).fetchall()
    assert matches == [("b1",)]
    connection.close()



def test_normalize_source_row_rejects_nonempty_extra_columns():
    spec = importlib.util.spec_from_file_location("import_cdci", IMPORTER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    assert module.normalize_source_row(["a", "b"], 3, "sample.txt", 2) == ["a", "b", ""]
    assert module.normalize_source_row(["a", "b", "", ""], 2, "sample.txt", 3) == ["a", "b"]
    try:
        module.normalize_source_row(["a", "b", "unexpected"], 2, "sample.txt", 4)
    except ValueError as exc:
        assert "unexpected non-empty extra column" in str(exc)
    else:
        raise AssertionError("Unexpected non-empty source column was silently discarded")


def test_search_index_reports_missing_fts5_without_blocking_import():
    spec = importlib.util.spec_from_file_location("import_cdci", IMPORTER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE brand (identifier TEXT, brand_name TEXT, product_identifier TEXT, generic_identifier TEXT)")
    connection.execute("CREATE TABLE product (identifier TEXT, product_name TEXT)")
    connection.execute("CREATE TABLE generic (identifier TEXT, generic_name TEXT)")
    original = connection.execute

    class NoFtsConnection:
        def execute(self, sql, parameters=()):
            if "CREATE VIRTUAL TABLE brand_search" in sql:
                raise sqlite3.OperationalError("no such module: fts5")
            return original(sql, parameters)

    assert module.create_search_index(NoFtsConnection()) is False
    connection.close()
