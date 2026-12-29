"""Paths, immutable hashes and private run metadata."""

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


class Blocked(RuntimeError):
    """A prerequisite is missing; no results may be promoted."""


def roots():
    local_file = ROOT / "config/local_paths.json"
    local = json.loads(local_file.read_text(encoding="utf-8")) if local_file.exists() else {}
    return (
        Path(os.environ.get("MSL_DATA_ROOT", local.get("data_root", ROOT / "data"))).resolve(),
        Path(
            os.environ.get("MSL_ARTIFACT_ROOT", local.get("artifact_root", ROOT / "artifacts"))
        ).resolve(),
    )


def private_storage():
    """Do not place competition material under detected synchronized roots."""
    synced = [
        Path(os.environ[k]).resolve()
        for k in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial")
        if os.environ.get(k)
    ]
    for path in roots():
        if any(path.is_relative_to(folder) for folder in synced) or any(
            part.lower().startswith(("onedrive", "dropbox", "google drive")) for part in path.parts
        ):
            raise Blocked(
                "Set MSL_DATA_ROOT and MSL_ARTIFACT_ROOT to private local folders outside synchronized directories before accessing competition material. Copy only the access record to the new data root."
            )


def config():
    settings = yaml.safe_load((ROOT / "config/default.yml").read_text(encoding="utf-8"))
    private_config = roots()[0] / "analysis_config.json"
    if private_config.exists():
        override = json.loads(private_config.read_text(encoding="utf-8"))
        unexpected = set(override) - set(settings)
        if unexpected:
            raise Blocked("Private analysis configuration contains unsupported keys.")
        settings.update(override)
    return settings


def open_database(path, read_only=False, settings=None):
    import duckdb

    path = Path(path).resolve()
    settings = settings or config()
    return duckdb.connect(
        str(path),
        read_only=read_only,
        config={
            "threads": settings["threads"],
            "memory_limit": settings["memory_limit"],
            "temp_directory": str(path.parent / "temp"),
            "preserve_insertion_order": "false",
        },
    )


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, default=str), encoding="utf-8")
    os.replace(temporary, path)


def access():
    data, _ = roots()
    path = data / "access_record.json"
    if not path.exists():
        raise Blocked("G0: record personal rules acceptance in data/access_record.json.")
    record = json.loads(path.read_text(encoding="utf-8-sig"))
    required = ["owner_confirmed", "eligibility_confirmed", "private_educational_use"]
    if not all(record.get(k) is True for k in required) or not record.get("confirmed_at_utc"):
        raise Blocked("G0: personal acceptance, eligibility, purpose and date required.")
    if record.get("competition") != "kkbox-churn-prediction-challenge":
        raise Blocked("G0: unexpected competition.")
    return record


def current():
    _, artifacts = roots()
    pointer = artifacts / "latest.json"
    if not pointer.exists():
        raise Blocked("Data not loaded — no successful authorized run.")
    try:
        run = json.loads(pointer.read_text(encoding="utf-8"))
        folder = (artifacts / "runs" / run["run_id"]).resolve()
        required = {"as_of", "coverage_start", "coverage_end", "promoted_utc", "qa", "inputs"}
        if (
            run.get("status") != "PASS"
            or not required.issubset(run)
            or not folder.is_relative_to((artifacts / "runs").resolve())
            or not (folder / "warehouse.duckdb").is_file()
        ):
            raise ValueError("Invalid published run")
    except (ValueError, KeyError, TypeError, OSError):
        raise Blocked(
            "Data not loaded — successful run is unavailable; inspect private operational logs."
        ) from None
    return folder, run
