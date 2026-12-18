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
