"""Explicit authorized Kaggle access. Never accepts rules or prints credentials."""

import importlib.metadata
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

import psutil

from monetization.runtime import Blocked, access, private_storage, roots, sha256, utc, write_json

SLUG = "kkbox-churn-prediction-challenge"
ALLOWED = {"transactions.csv", "transactions_v2.csv", "members_v3.csv", "train.csv", "train_v2.csv"}


def credentials_present():
    directory = Path(os.environ.get("KAGGLE_CONFIG_DIR", Path.home() / ".kaggle"))
    return bool(
        (directory / "kaggle.json").is_file()
        or os.environ.get("KAGGLE_API_TOKEN")
        or (os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY"))
    )


def preflight():
    data, _ = roots()
    free = shutil.disk_usage(data if data.exists() else data.parent).free
    result = {
        "python": sys.version.split()[0],
        "disk_free_bytes": free,
        "memory_bytes": psutil.virtual_memory().total,
        "credentials_present": credentials_present(),
        "timestamp_utc": utc(),
        "packages": {
            k: importlib.metadata.version(k)
            for k in [
                "duckdb",
                "dbt-core",
                "dbt-duckdb",
                "polars",
                "pyarrow",
                "numpy",
                "pandas",
                "statsmodels",
                "streamlit",
                "plotly",
                "kaggle",
                "py7zr",
            ]
        },
    }
    result["disk_gate"] = "PASS" if free >= 20 * 1024**3 else "BLOCKED"
    try:
        private_storage()
        result["private_storage_gate"] = "PASS"
    except Blocked:
        result["private_storage_gate"] = "BLOCKED: set private roots outside sync folders"
    try:
        access()
        result["G0"] = "PASS"
    except Blocked:
        result["G0"] = "BLOCKED"
    result["local_input_gate"] = "NOT PRESENT"
    if (data / "source_selection.json").exists():
        try:
            selections()
            result["local_input_gate"] = "PASS"
        except (Blocked, ValueError, KeyError, OSError):
            result["local_input_gate"] = "BLOCKED: local source selection requires validation"
    write_json(data / "manifests/preflight.json", result)
    return result


def kaggle(*args):
    access()
    if not credentials_present():
        raise Blocked(
            "Kaggle credentials absent. Configure credentials outside the repository using Kaggle account settings; retry preflight. Never send tokens in chat."
        )
    executable = Path(sys.executable).parent / ("kaggle.exe" if os.name == "nt" else "kaggle")
    result = subprocess.run([str(executable), *args], capture_output=True, text=True)
    if result.returncode:
        # Deliberately suppress provider output: it may contain account details or URLs.
        raise Blocked(
            "Kaggle request failed. Check local authentication, rules acceptance, competition availability and free disk. No bypass attempted."
        )
    return result.stdout


def acquire(manifest_only=False, filenames=()):
    data, _ = roots()
    access()
    if not manifest_only:
        private_storage()
    if preflight()["disk_gate"] != "PASS":
        raise Blocked(
            "At least 20 GB free required; reassess actual archive sizes before download."
        )
    listing = kaggle("competitions", "files", SLUG, "--csv", "--page-size", "200")
    path = data / "manifests" / ("kaggle-files-" + utc().replace(":", "-") + ".csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(listing, encoding="utf-8")
    if manifest_only:
        return {"status": "PASS", "manifest_saved": True}
    if not filenames:
        raise Blocked(
            "Select exact authorized filenames with repeated --file after reviewing the private manifest. No bulk download."
        )
    import csv

    listed = {row["name"] for row in csv.DictReader(listing.splitlines())}
    for name in filenames:
        if name not in listed or Path(name).name != name:
            raise Blocked("Filename absent from authenticated manifest or unsafe.")
        if not any(name == x or name in (x + ".7z", x + ".zip") for x in ALLOWED):
            raise Blocked("Only transaction/member/label MVP files permitted; logs deferred.")
        raw = data / "raw"
        raw.mkdir(parents=True, exist_ok=True)
        if (raw / name).exists() or (raw / (name + ".zip")).exists():
            raise Blocked(
                "Archive already exists; verify its hash; automatic overwrite prohibited."
            )
        kaggle("competitions", "download", SLUG, "-f", name, "-p", str(raw))
    return {"status": "downloaded", "files": len(filenames)}


def safe_member(name, destination):
    normalized = name.replace("\\", "/")
    p = PurePosixPath(normalized)
    if p.is_absolute() or ".." in p.parts or ":" in normalized or p.name not in ALLOWED:
        raise Blocked("Unsafe or unexpected archive member.")
    target = (destination / p).resolve()
    if not target.is_relative_to(destination.resolve()) or target.exists():
        raise Blocked("Archive traversal or overwrite rejected.")
    return target


def extract_archive(archive, destination):
    """Allowlisted CSV only; no nested archives; caller budgets uncompressed bytes."""
    archive, destination = Path(archive), Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z:
            infos = z.infolist()
            for i in infos:
                safe_member(i.filename, destination)
                if i.is_dir() or (i.external_attr >> 16) & 0o170000 == 0o120000:
                    raise Blocked("Directory or symlink rejected.")
            if sum(i.file_size for i in infos) * 2 > shutil.disk_usage(destination).free:
                raise Blocked("Insufficient extraction space.")
            if z.testzip():
                raise Blocked("ZIP integrity failed.")
            for i in infos:
                target = safe_member(i.filename, destination)
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(i) as src, target.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
    elif archive.suffix == ".7z":
        import py7zr

        with py7zr.SevenZipFile(archive) as z:
            for i in z.list():
                safe_member(i.filename, destination)
                if not i.is_file or i.is_symlink:
                    raise Blocked("Nonregular 7z member rejected.")
            if z.archiveinfo().uncompressed * 2 > shutil.disk_usage(destination).free:
                raise Blocked("Insufficient extraction space.")
            if z.test() is False:
                raise Blocked("7z integrity failed.")
            z.extractall(destination)
    else:
        raise Blocked(
            "Only ZIP/7z archives supported; manually unwrap official nested layers separately."
        )
    return {"archive_sha256": sha256(archive), "status": "extracted"}


def selections():
    data, _ = roots()
    access()
    private_storage()
    p = data / "source_selection.json"
    if not p.exists():
        raise Blocked(
            "No official source selection. See docs/runbook.md for manual/import contract."
        )
    items = json.loads(p.read_text(encoding="utf-8"))
    for item in items:
        if item.get("official_origin_confirmed") is not True:
            raise Blocked("Manual input requires confirmed official origin.")
        if item.get("source_url") != f"https://www.kaggle.com/competitions/{SLUG}/data":
            raise Blocked("Only official unsigned competition data URL permitted.")
        path = (data / "raw" / item["filename"]).resolve()
        if path.name not in ALLOWED or not path.is_relative_to((data / "raw").resolve()):
            raise Blocked("Unexpected source or path.")
        if not path.is_file() or sha256(path) != item.get("sha256"):
            raise Blocked("Source missing or hash changed.")
        expected_kind = (
            "transactions"
            if path.name.startswith("transactions")
            else "members"
            if path.name.startswith("members")
            else "labels"
        )
        if (
            item.get("logical_source") != expected_kind
            or not item.get("version")
            or not item.get("retrieved_at_utc")
        ):
            raise Blocked("Logical source, release version and retrieval timestamp required.")
        if item.get("archive_sha256"):
            archive = (data / "raw" / item.get("archive_filename", "")).resolve()
            if (
                not archive.is_relative_to((data / "raw").resolve())
                or not archive.is_file()
                or sha256(archive) != item["archive_sha256"]
            ):
                raise Blocked("Original archive provenance/hash mismatch.")
    if not any(
        i.get("logical_source") == "transactions" and i.get("filename") == "transactions.csv"
        for i in items
    ):
        raise Blocked("Base transactions required.")
    return items
