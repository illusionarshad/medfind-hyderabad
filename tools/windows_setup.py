"""One-click Windows setup for a zero-cost, loopback-only MedFind instance."""
from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
PYTHON = VENV / "Scripts" / "python.exe"
DATABASE = ROOT / "private-data" / "medfind_cdci.sqlite"
ZIP_PREFIX = "CommonDrugCodesForIndia_FlatFilePackage"


def run(args: list[str]) -> None:
    subprocess.run(args, cwd=ROOT, check=True)


def choose_source_zip() -> Path:
    downloads = Path.home() / "Downloads"
    matches = sorted(
        downloads.glob(ZIP_PREFIX + "*.zip"),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    ) if downloads.is_dir() else []
    if matches:
        print(f"Using source package: {matches[0]}")
        return matches[0]

    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        selected = filedialog.askopenfilename(
            title="Select the official CDCI Flat Files ZIP package",
            filetypes=[("ZIP package", "*.zip")],
        )
        root.destroy()
    except Exception as exc:
        raise RuntimeError(
            "Could not open the file picker. Place the official CDCI ZIP in your Downloads folder and run this again."
        ) from exc
    if not selected:
        raise RuntimeError("No CDCI source ZIP selected. Setup stopped without changing the source package.")
    path = Path(selected)
    if ZIP_PREFIX.lower() not in path.name.lower():
        raise RuntimeError("The selected file name does not look like the official CDCI Flat Files package.")
    return path


def prepare_database() -> None:
    if DATABASE.is_file():
        print(f"Private local database already exists: {DATABASE}")
        return
    source_zip = choose_source_zip()
    (ROOT / "private-data").mkdir(parents=True, exist_ok=True)
    print("Importing the source package into a private local SQLite database. This can take a few minutes.")
    run([
        str(PYTHON), "tools/import_cdci.py",
        "--zip", str(source_zip),
        "--output", str(DATABASE),
    ])


def main() -> int:
    if sys.platform != "win32":
        print("This one-click launcher is for Windows 10/11.")
        return 2
    if sys.version_info < (3, 10):
        print("Python 3.10 or later is required. Python 3.11 is recommended.")
        return 2

    print("MedFind Hyderabad — zero-cost local setup")
    print("The service will listen only on 127.0.0.1 (this computer).")
    print("No public database, cloud hosting, API key, or paid service is used.")

    if not PYTHON.exists():
        print("Creating the private Python environment…")
        run([sys.executable, "-m", "venv", str(VENV)])
    print("Checking local dependencies…")
    run([str(PYTHON), "-m", "pip", "install", "--disable-pip-version-check", "-r", "requirements-api.txt"])
    prepare_database()

    env = os.environ.copy()
    env["MEDFIND_DB_PATH"] = str(DATABASE)
    env["MEDFIND_LOCAL_ONLY"] = "1"
    env.pop("MEDFIND_API_KEY", None)
    env.pop("MEDFIND_CORS_ORIGINS", None)

    url = "http://127.0.0.1:8765/"
    print("\nStarting MedFind locally. Keep this window open while using the app.")
    print("Your medicine database stays on this computer.")
    process = subprocess.Popen(
        [str(PYTHON), "-m", "uvicorn", "api.medfind_api:app", "--host", "127.0.0.1", "--port", "8765"],
        cwd=ROOT,
        env=env,
    )
    try:
        ready = False
        for _ in range(60):
            if process.poll() is not None:
                raise RuntimeError("The local API stopped during startup. Review the error shown above.")
            try:
                with urllib.request.urlopen(url + "v1/health", timeout=1) as response:
                    ready = response.status == 200
                    if ready:
                        break
            except (urllib.error.URLError, TimeoutError):
                time.sleep(0.5)
        if not ready:
            raise RuntimeError("MedFind did not become ready. Check whether port 8765 is already in use.")
        webbrowser.open(url)
        print("\nMedFind is ready in your browser.")
        print("To stop it, close this window. Do not share the local database file.")
        process.wait()
    except KeyboardInterrupt:
        print("\nStopping MedFind…")
        process.terminate()
        process.wait(timeout=10)
    except Exception:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
        raise
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError as exc:
        print(f"Setup command failed with exit code {exc.returncode}.")
        raise SystemExit(exc.returncode)
    except Exception as exc:
        print(f"\nMedFind setup could not continue: {exc}")
        input("Press Enter to close this window…")
        raise SystemExit(1)
